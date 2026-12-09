#!/usr/bin/env python3
"""Executable regression tests for mechanical edit-plan validation only."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from validate_edit_plan import validate_plan


def sample_plan():
    return {
        "schemaVersion": 1,
        "projectKey": "documentary-example",
        "cutRevision": "cut-2",
        "basedOnRevision": "cut-1",
        "timeline": {"fpsNumerator": 30, "fpsDenominator": 1, "durationFrames": 60},
        "assets": [{"id": "original", "kind": "video", "locator": "asset:original",
                    "durationUs": 5_000_000}],
        "placements": [{"id": "p1", "assetId": "original", "track": "V1",
                        "fromFrame": 0, "toFrame": 60,
                        "sourceInUs": 1_000_000, "sourceOutUs": 3_000_000}],
    }


def error_codes(report):
    return {issue["code"] for issue in report["errors"]}


def warning_codes(report):
    return {issue["code"] for issue in report["warnings"]}


class PlanTests(unittest.TestCase):
    def test_valid_plan_and_no_mutation(self):
        plan = sample_plan()
        before = deepcopy(plan)
        report = validate_plan(plan, current_revision="cut-1")
        self.assertTrue(report["valid"], report)
        self.assertEqual(report["checked"]["constantMappingsCompared"], 1)
        self.assertTrue(report["checked"]["baselineCompared"])
        self.assertEqual(plan, before)

    def test_same_length_clean_replacement_can_still_exceed_source(self):
        plan = sample_plan()
        plan["assets"][0]["durationUs"] = 2_000_000
        # Its selected span is still exactly two seconds, but [1s, 3s)
        # cannot come from a two-second replacement file.
        report = validate_plan(plan)
        self.assertIn("SOURCE_RANGE_EXCEEDS_ASSET", error_codes(report))
        self.assertFalse(report["valid"])

    def test_stale_baseline(self):
        report = validate_plan(sample_plan(), current_revision="cut-3")
        self.assertIn("STALE_BASELINE", error_codes(report))

    def test_duplicate_asset_ids(self):
        plan = sample_plan()
        plan["assets"].append(deepcopy(plan["assets"][0]))
        self.assertIn("DUPLICATE_ASSET_ID", error_codes(validate_plan(plan)))

    def test_duplicate_placement_ids(self):
        plan = sample_plan()
        plan["placements"].append(deepcopy(plan["placements"][0]))
        self.assertIn("DUPLICATE_PLACEMENT_ID", error_codes(validate_plan(plan)))

    def test_missing_source_reference(self):
        plan = sample_plan()
        plan["placements"][0]["assetId"] = "missing"
        self.assertIn("UNKNOWN_ASSET", error_codes(validate_plan(plan)))

    def test_rational_2997_rate_and_fractional_playback_are_exact(self):
        plan = sample_plan()
        plan["timeline"].update(fpsNumerator=30_000, fpsDenominator=1001)
        plan["placements"][0].update(sourceInUs=0, sourceOutUs=2_502_500,
                                      playbackRate=1.25)
        self.assertTrue(validate_plan(plan)["valid"])

    def test_one_frame_tolerance_is_inclusive_and_no_larger(self):
        plan = sample_plan()
        plan["timeline"].update(fpsNumerator=25, durationFrames=25)
        plan["placements"][0].update(fromFrame=0, toFrame=25,
                                      sourceInUs=0, sourceOutUs=1_040_000)
        self.assertTrue(validate_plan(plan)["valid"])
        plan["placements"][0]["sourceOutUs"] += 1
        self.assertIn("CONSTANT_MAPPING_DURATION_MISMATCH",
                      error_codes(validate_plan(plan)))

    def test_still_needs_no_source_range_or_duration(self):
        plan = sample_plan()
        plan["assets"][0] = {"id": "original", "kind": "image", "locator": "asset:still"}
        del plan["placements"][0]["sourceInUs"]
        del plan["placements"][0]["sourceOutUs"]
        report = validate_plan(plan)
        self.assertTrue(report["valid"], report)
        self.assertEqual(report["checked"]["constantMappingsCompared"], 0)

    def test_still_optional_source_values_are_not_exempt_from_types(self):
        plan = sample_plan()
        plan["assets"][0]["kind"] = "image"
        plan["placements"][0]["sourceInUs"] = False
        self.assertIn("INVALID_INTEGER", error_codes(validate_plan(plan)))

    def test_variable_mapping_warns_without_claiming_speed_validation(self):
        plan = sample_plan()
        plan["placements"][0].update(mapping="variable", sourceOutUs=4_000_000)
        report = validate_plan(plan)
        self.assertTrue(report["valid"], report)
        self.assertIn("VARIABLE_MAPPING_REQUIRES_EDITOR_CHECK", warning_codes(report))
        self.assertEqual(report["checked"]["constantMappingsCompared"], 0)

    def test_variable_mapping_still_requires_valid_source_bounds(self):
        plan = sample_plan()
        plan["placements"][0].update(mapping="variable", sourceOutUs=6_000_000)
        self.assertIn("SOURCE_RANGE_EXCEEDS_ASSET", error_codes(validate_plan(plan)))

    def test_negative_integers_and_boolean_pseudo_integers_are_rejected(self):
        cases = [
            ("timeline", "fpsNumerator"), ("timeline", "fpsDenominator"),
            ("timeline", "durationFrames"), ("asset", "durationUs"),
            ("placement", "fromFrame"), ("placement", "toFrame"),
            ("placement", "sourceInUs"), ("placement", "sourceOutUs"),
        ]
        for group, field in cases:
            for value in (-1, True, False, float("nan"), 1.5):
                with self.subTest(group=group, field=field, value=value):
                    plan = sample_plan()
                    target = (plan["timeline"] if group == "timeline" else
                              plan["assets"][0] if group == "asset" else
                              plan["placements"][0])
                    target[field] = value
                    self.assertIn("INVALID_INTEGER", error_codes(validate_plan(plan)))

    def test_nonfinite_negative_zero_boolean_and_text_playback_rates_rejected(self):
        for value in (-1, 0, float("nan"), float("inf"), -float("inf"), True, False, "1"):
            with self.subTest(value=value):
                plan = sample_plan()
                plan["placements"][0]["playbackRate"] = value
                self.assertIn("INVALID_PLAYBACK_RATE", error_codes(validate_plan(plan)))

    def test_schema_boolean_is_not_version_one(self):
        plan = sample_plan()
        plan["schemaVersion"] = True
        self.assertIn("UNSUPPORTED_SCHEMA_VERSION", error_codes(validate_plan(plan)))

    def test_sequence_end_and_empty_or_reversed_ranges(self):
        for changes, code in [
            ({"toFrame": 61}, "TIMELINE_RANGE_EXCEEDS_SEQUENCE"),
            ({"toFrame": 0}, "EMPTY_OR_REVERSED_TIMELINE_RANGE"),
            ({"sourceOutUs": 1_000_000}, "EMPTY_OR_REVERSED_SOURCE_RANGE"),
            ({"sourceOutUs": 500_000}, "EMPTY_OR_REVERSED_SOURCE_RANGE"),
        ]:
            with self.subTest(changes=changes):
                plan = sample_plan()
                plan["placements"][0].update(changes)
                self.assertIn(code, error_codes(validate_plan(plan)))

    def test_zero_fps_denominator_rejected_and_empty_zero_frame_timeline_allowed(self):
        plan = sample_plan()
        plan["timeline"]["fpsDenominator"] = 0
        self.assertIn("INVALID_INTEGER", error_codes(validate_plan(plan)))
        plan = sample_plan()
        plan["timeline"]["durationFrames"] = 0
        plan["placements"] = []
        self.assertTrue(validate_plan(plan)["valid"])

    def test_audio_uses_same_source_bounds_and_mapping_checks(self):
        plan = sample_plan()
        plan["assets"][0]["kind"] = "audio"
        self.assertTrue(validate_plan(plan)["valid"])
        del plan["placements"][0]["sourceInUs"]
        self.assertIn("INVALID_INTEGER", error_codes(validate_plan(plan)))

    def test_invalid_structures_report_errors_without_crashing(self):
        for data in (None, [], 1, {"schemaVersion": 1}):
            with self.subTest(data=data):
                self.assertFalse(validate_plan(data)["valid"])
        for field, value in (("timeline", []), ("assets", [None]),
                             ("placements", [None]), ("assets", None)):
            with self.subTest(field=field, value=value):
                plan = sample_plan()
                plan[field] = value
                self.assertFalse(validate_plan(plan)["valid"])

    def test_gap_and_overlapping_tracks_are_not_guessed(self):
        plan = sample_plan()
        plan["timeline"]["durationFrames"] = 120
        duplicate = deepcopy(plan["placements"][0])
        duplicate.update(id="p2", track="V2")
        plan["placements"].append(duplicate)
        self.assertTrue(validate_plan(plan)["valid"])

    def test_optional_file_check_and_nonfile_warning(self):
        report = validate_plan(sample_plan(), check_files=True)
        self.assertTrue(report["valid"])
        self.assertIn("NON_FILE_LOCATOR_NOT_CHECKED", warning_codes(report))
        self.assertEqual(report["checked"]["localFilesOpened"], 0)

    def test_absolute_missing_file_checked_only_when_requested(self):
        with tempfile.TemporaryDirectory() as directory:
            plan = sample_plan()
            plan["assets"][0]["locator"] = str(Path(directory) / "missing.mov")
            self.assertTrue(validate_plan(plan)["valid"])
            self.assertIn("FILE_NOT_READABLE", error_codes(validate_plan(plan, check_files=True)))

    def test_absolute_directory_is_not_a_media_file(self):
        with tempfile.TemporaryDirectory() as directory:
            plan = sample_plan()
            plan["assets"][0]["locator"] = directory
            self.assertIn("FILE_NOT_READABLE", error_codes(validate_plan(plan, check_files=True)))

    def test_untrusted_path_is_literal_and_never_executed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            literal = root / "$(touch SHOULD_NOT_EXIST);`echo injected`.mov"
            literal.write_bytes(b"local test fixture")
            plan = sample_plan()
            plan["assets"][0]["locator"] = str(literal)
            report = validate_plan(plan, check_files=True)
            self.assertTrue(report["valid"], report)
            self.assertEqual(report["checked"]["localFilesOpened"], 1)
            self.assertEqual(list(root.iterdir()), [literal])
            plan["assets"][0]["locator"] = "$(touch SHOULD_NOT_EXIST)"
            self.assertTrue(validate_plan(plan, check_files=True)["valid"])
            self.assertEqual(list(root.iterdir()), [literal])

    def test_report_explicitly_limits_quality_claims(self):
        text = " ".join(validate_plan(sample_plan())["limitations"])
        for term in ("clean-source action alignment", "semantic truth", "picture quality",
                     "listening quality", "not evidence of viewing or listening"):
            self.assertIn(term, text)


class CLITests(unittest.TestCase):
    script = Path(__file__).with_name("validate_edit_plan.py")

    def run_cli(self, *arguments, stdin=None):
        result = subprocess.run([sys.executable, "-B", str(self.script), *arguments],
                                input=stdin, text=True, capture_output=True, check=False)
        self.assertEqual(result.stderr, "", result.stderr)
        return result.returncode, json.loads(result.stdout)

    def test_valid_stdin_and_baseline_mismatch_exit_codes(self):
        source = json.dumps(sample_plan())
        code, report = self.run_cli("-", "--current-revision", "cut-1", stdin=source)
        self.assertEqual(code, 0)
        self.assertTrue(report["valid"])
        code, report = self.run_cli("-", "--current-revision", "cut-3", stdin=source)
        self.assertEqual(code, 1)
        self.assertIn("STALE_BASELINE", error_codes(report))

    def test_bad_usage_and_bad_json_are_machine_readable_exit_two(self):
        code, report = self.run_cli()
        self.assertEqual(code, 2)
        self.assertIn("USAGE_ERROR", error_codes(report))
        code, report = self.run_cli("-", stdin="{incomplete")
        self.assertEqual(code, 2)
        self.assertIn("INPUT_ERROR", error_codes(report))

    def test_missing_input_file_is_io_exit_two(self):
        with tempfile.TemporaryDirectory() as directory:
            code, report = self.run_cli(str(Path(directory) / "missing.json"))
            self.assertEqual(code, 2)
            self.assertIn("INPUT_ERROR", error_codes(report))

    def test_nan_in_numeric_plan_is_invalid_and_report_is_valid_json(self):
        plan = sample_plan()
        plan["placements"][0]["playbackRate"] = float("nan")
        code, report = self.run_cli("-", stdin=json.dumps(plan))
        self.assertEqual(code, 1)
        self.assertIn("INVALID_PLAYBACK_RATE", error_codes(report))

    def test_input_filename_with_shell_syntax_is_literal(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "plan $(touch NO_EXECUTION).json"
            source.write_text(json.dumps(sample_plan()), encoding="utf-8")
            code, report = self.run_cli(str(source))
            self.assertEqual(code, 0)
            self.assertTrue(report["valid"])
            self.assertEqual(list(Path(directory).iterdir()), [source])


if __name__ == "__main__":
    unittest.main()
