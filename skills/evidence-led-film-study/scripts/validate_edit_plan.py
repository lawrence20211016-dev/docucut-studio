#!/usr/bin/env python3
"""Validate mechanical handoff consistency, never editorial or audiovisual quality.

All ranges are half-open. Constant-rate comparisons use exact rational arithmetic
and allow at most one timeline frame of difference. This does not establish that
a clean replacement contains the same action, that speech is truthful in context,
or that anyone has watched or listened to the result.
"""

from __future__ import annotations

import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import stat
import sys
from typing import Any


LIMITATIONS = [
    "Mechanical checks only: source references, revisions and numeric ranges.",
    "Cannot verify clean-source action alignment, semantic truth, picture quality "
    "or listening quality; this report is not evidence of viewing or listening.",
    "Cannot infer track gaps, overlay visibility or variable speed curves.",
    "File checks only open local absolute regular files; they do not inspect "
    "media contents or verify declared duration, frame rate or identity.",
    "The actual editor baseline is compared only when current_revision is supplied.",
]


def _report() -> dict[str, Any]:
    return {
        "valid": False,
        "errors": [],
        "warnings": [],
        "checked": {
            "assetsInspected": 0,
            "placementsInspected": 0,
            "constantMappingsCompared": 0,
            "variableMappingsFlagged": 0,
            "localFilesOpened": 0,
            "baselineCompared": False,
        },
        "limitations": list(LIMITATIONS),
    }


def _issue(report: dict[str, Any], level: str, code: str, path: str,
           message: str) -> None:
    report[level].append({"code": code, "path": path, "message": message})


def _integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _text(obj: dict[str, Any], key: str, path: str,
          report: dict[str, Any]) -> str | None:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        _issue(report, "errors", "INVALID_STRING", f"{path}.{key}",
               "Expected a non-empty string.")
        return None
    return value


def _int_field(obj: dict[str, Any], key: str, path: str,
               report: dict[str, Any], minimum: int = 0) -> int | None:
    value = obj.get(key)
    if not _integer(value) or value < minimum:
        _issue(report, "errors", "INVALID_INTEGER", f"{path}.{key}",
               f"Expected an integer >= {minimum}; booleans are not integers.")
        return None
    return value


def _rate(value: Any, path: str, report: dict[str, Any]) -> Fraction | None:
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or (isinstance(value, float) and not math.isfinite(value))
            or value <= 0):
        _issue(report, "errors", "INVALID_PLAYBACK_RATE", path,
               "Expected a finite positive number; booleans are not numbers.")
        return None
    return Fraction(str(value))


def _check_file(locator: str, path: str, report: dict[str, Any]) -> None:
    # Never expand shell syntax, execute a command, fetch a URL, or resolve an
    # editor asset locator. Relative paths cannot be interpreted unambiguously.
    candidate = Path(locator)
    if not candidate.is_absolute():
        _issue(report, "warnings", "NON_FILE_LOCATOR_NOT_CHECKED", path,
               "Only local absolute file paths are checked; locator left unresolved.")
        return
    try:
        if not stat.S_ISREG(candidate.stat().st_mode):
            raise OSError("Locator is not a regular file")
        with candidate.open("rb") as source:
            source.read(1)
    except (OSError, ValueError) as exc:
        _issue(report, "errors", "FILE_NOT_READABLE", path,
               f"Cannot read local regular file: {exc}")
    else:
        report["checked"]["localFilesOpened"] += 1


def validate_plan(data: Any, current_revision: str | None = None,
                  check_files: bool = False) -> dict[str, Any]:
    """Return JSON-compatible errors, warnings, checked counts and limitations.

    Asset IDs and placement IDs must each be unique within their own list.
    Optional still-image source fields are checked if present, but a still has
    no temporal source-span comparison. No files are opened unless requested.
    """
    report = _report()
    if not isinstance(data, dict):
        _issue(report, "errors", "INVALID_OBJECT", "$", "Expected a JSON object.")
        return report

    version = data.get("schemaVersion")
    if not _integer(version) or version != 1:
        _issue(report, "errors", "UNSUPPORTED_SCHEMA_VERSION", "$.schemaVersion",
               "Expected integer schemaVersion 1.")
    _text(data, "projectKey", "$", report)
    _text(data, "cutRevision", "$", report)
    baseline = _text(data, "basedOnRevision", "$", report)
    if current_revision is not None and baseline is not None:
        report["checked"]["baselineCompared"] = True
        if baseline != current_revision:
            _issue(report, "errors", "STALE_BASELINE", "$.basedOnRevision",
                   "basedOnRevision does not match the supplied actual baseline.")

    timeline = data.get("timeline")
    fps_n = fps_d = duration_frames = None
    if not isinstance(timeline, dict):
        _issue(report, "errors", "INVALID_OBJECT", "$.timeline",
               "Expected a timeline object.")
    else:
        fps_n = _int_field(timeline, "fpsNumerator", "$.timeline", report, 1)
        fps_d = _int_field(timeline, "fpsDenominator", "$.timeline", report, 1)
        duration_frames = _int_field(timeline, "durationFrames", "$.timeline", report)

    assets = data.get("assets")
    if not isinstance(assets, list):
        _issue(report, "errors", "INVALID_ARRAY", "$.assets", "Expected an array.")
        assets = []
    asset_map: dict[str, dict[str, Any]] = {}
    for index, asset in enumerate(assets):
        report["checked"]["assetsInspected"] += 1
        path = f"$.assets[{index}]"
        if not isinstance(asset, dict):
            _issue(report, "errors", "INVALID_OBJECT", path, "Expected an asset object.")
            continue
        asset_id = _text(asset, "id", path, report)
        locator = _text(asset, "locator", path, report)
        kind = asset.get("kind")
        if kind not in ("video", "audio", "image"):
            _issue(report, "errors", "INVALID_ASSET_KIND", f"{path}.kind",
                   "Expected video, audio or image.")
            kind = None
        duration_us = None
        if kind in ("video", "audio") or "durationUs" in asset:
            duration_us = _int_field(asset, "durationUs", path, report, 1)
        if asset_id is not None:
            if asset_id in asset_map:
                _issue(report, "errors", "DUPLICATE_ASSET_ID", f"{path}.id",
                       "Asset IDs must be unique.")
            else:
                asset_map[asset_id] = {"kind": kind, "durationUs": duration_us}
        if check_files and locator is not None:
            _check_file(locator, f"{path}.locator", report)

    placements = data.get("placements")
    if not isinstance(placements, list):
        _issue(report, "errors", "INVALID_ARRAY", "$.placements", "Expected an array.")
        placements = []
    placement_ids: set[str] = set()
    for index, placement in enumerate(placements):
        report["checked"]["placementsInspected"] += 1
        path = f"$.placements[{index}]"
        if not isinstance(placement, dict):
            _issue(report, "errors", "INVALID_OBJECT", path,
                   "Expected a placement object.")
            continue
        placement_id = _text(placement, "id", path, report)
        if placement_id is not None:
            if placement_id in placement_ids:
                _issue(report, "errors", "DUPLICATE_PLACEMENT_ID", f"{path}.id",
                       "Placement IDs must be unique.")
            placement_ids.add(placement_id)
        asset_id = _text(placement, "assetId", path, report)
        _text(placement, "track", path, report)
        if "beatId" in placement:
            _text(placement, "beatId", path, report)
        asset = asset_map.get(asset_id) if asset_id is not None else None
        if asset_id is not None and asset is None:
            _issue(report, "errors", "UNKNOWN_ASSET", f"{path}.assetId",
                   "Referenced asset ID does not exist in assets.")
        start = _int_field(placement, "fromFrame", path, report)
        end = _int_field(placement, "toFrame", path, report)
        frame_bounds_ok = start is not None and end is not None
        if frame_bounds_ok and end <= start:
            _issue(report, "errors", "EMPTY_OR_REVERSED_TIMELINE_RANGE", path,
                   "Half-open timeline range requires toFrame > fromFrame.")
            frame_bounds_ok = False
        if end is not None and duration_frames is not None and end > duration_frames:
            _issue(report, "errors", "TIMELINE_RANGE_EXCEEDS_SEQUENCE", f"{path}.toFrame",
                   "toFrame exceeds timeline.durationFrames.")
            frame_bounds_ok = False
        rate = _rate(placement.get("playbackRate", 1), f"{path}.playbackRate", report)
        mapping = placement.get("mapping", "constant")
        if mapping not in ("constant", "variable"):
            _issue(report, "errors", "INVALID_MAPPING", f"{path}.mapping",
                   "Expected constant or variable.")
        if mapping == "variable":
            report["checked"]["variableMappingsFlagged"] += 1
            _issue(report, "warnings", "VARIABLE_MAPPING_REQUIRES_EDITOR_CHECK", path,
                   "Source bounds are checked where available; the speed curve and "
                   "its timeline mapping require editor verification.")

        temporal = asset is not None and asset["kind"] in ("video", "audio")
        source_in = source_out = None
        # Missing/invalid asset references already invalidate the plan. Fields
        # that are supplied are still type-checked to avoid hiding bad values.
        if temporal or "sourceInUs" in placement:
            source_in = _int_field(placement, "sourceInUs", path, report)
        if temporal or "sourceOutUs" in placement:
            source_out = _int_field(placement, "sourceOutUs", path, report)
        source_bounds_ok = source_in is not None and source_out is not None
        if source_bounds_ok and source_out <= source_in:
            _issue(report, "errors", "EMPTY_OR_REVERSED_SOURCE_RANGE", path,
                   "Half-open source range requires sourceOutUs > sourceInUs.")
            source_bounds_ok = False
        duration_us = asset["durationUs"] if asset is not None else None
        if source_out is not None and duration_us is not None and source_out > duration_us:
            _issue(report, "errors", "SOURCE_RANGE_EXCEEDS_ASSET", f"{path}.sourceOutUs",
                   "sourceOutUs exceeds the declared asset durationUs.")
            source_bounds_ok = False
        if (temporal and mapping == "constant" and frame_bounds_ok
                and source_bounds_ok and rate is not None
                and fps_n is not None and fps_d is not None):
            source_frames = Fraction((source_out - source_in) * fps_n,
                                     1_000_000 * fps_d) / rate
            difference = abs(source_frames - (end - start))
            report["checked"]["constantMappingsCompared"] += 1
            if difference > 1:
                _issue(report, "errors", "CONSTANT_MAPPING_DURATION_MISMATCH", path,
                       "Source span / playbackRate and timeline span differ by "
                       "more than one timeline frame.")

    report["valid"] = not report["errors"]
    return report


class _UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise _UsageError(message)


def _failure(code: str, message: str) -> dict[str, Any]:
    report = _report()
    _issue(report, "errors", code, "$", message)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = _Parser(description=__doc__)
    parser.add_argument("plan", help="JSON plan path, or - to read standard input")
    parser.add_argument("--current-revision", help="Actual editor baseline revision")
    parser.add_argument("--check-files", action="store_true",
                        help="Check readability of local absolute regular file locators")
    try:
        args = parser.parse_args(argv)
    except _UsageError as exc:
        report = _failure("USAGE_ERROR", str(exc))
        exit_code = 2
    else:
        try:
            if args.plan == "-":
                data = json.load(sys.stdin)
            else:
                with Path(args.plan).open("r", encoding="utf-8") as source:
                    data = json.load(source)
        except (OSError, UnicodeError, ValueError, RecursionError) as exc:
            report = _failure("INPUT_ERROR", str(exc))
            exit_code = 2
        else:
            report = validate_plan(data, args.current_revision, args.check_files)
            exit_code = 0 if report["valid"] else 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
