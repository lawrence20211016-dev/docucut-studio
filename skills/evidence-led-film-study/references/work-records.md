# 工作记录与可选工程计划

只记录能恢复工作、执行剪法和复核结论的信息。可复用已有文件或合成一页，不强制创建全部文件、补齐全部字段或重新抄录所有素材。

## 常驻轻量入口

入口保留：目标项目/时间线、当前 revision、最后成功操作、现用成片与工程路径、当前写入者、保留要求、未解决问题和下一步。多会话工作从入口恢复，先读取实际工程与后台任务状态，避免重复删除、提交或导出。

按需链接四类记录：

- **素材索引**：稳定 ID、真实定位、来源/日期/事件、媒体时基、可用与禁用范围、核看覆盖。SRT cue 号只作辅助索引。
- **故事、选镜、声音决定**：beat ID、原话/行动依据、排列与作用、源区间、候选取舍、必要限定、责任人及依赖 revision；执行后补 clip ID、实际轨道和时间线区间。
- **问题列表**：issue ID、被审版本、时码或 beat ID、观察与依据、影响、严重程度、修法、验收条件、责任人、复核结果。
- **产物记录**：路径、所属版本、生成/导出任务 ID、实际状态与验证覆盖。任务提交、运行、成功、失败、文件就绪各自记录，不与剪法状态混用。

## 证据、坐标与状态

素材 `asset_id`、证据 `evidence_id`、叙事段 `beat_id`、时间线实例 `clip_id`、问题 `issue_id` 不随排序重编号；同一素材每次入片有独立实例。

原始 `speech` 保留逐字内容及理解所需的提问、前后句、对象、时期、条件/否定、核听状态与源区间。`source_record` 仅说明资料记载；`observations` 说明实际看到、听到、量到什么及覆盖；`inference` 关联证据并注明不确定性；`proposal` 记录尚未执行的剪法。不能把推断写成原话，或把方案写成已看见的效果。

源坐标与 `timelineFrames` 分开命名：源使用相对媒体起点的微秒，工程使用整数帧，记录有理帧率；内嵌时码另存偏移。所有区间为 `[in,out)`。变速等读取真实映射；转录粗时码不能直接视为帧准切点。

剪法/检查状态用 `proposed`、`applied`、`verified`、`stale`、`block`，并注明证据和范围。已写入不等于已通过；脚本通过也不能把整片标 verified。

## 版本失效与断点

产物标明读取的 revision 和依赖 ID。新增源或源内容改变时补查该源的转录与观察；仅重排已核原声无需重做源转录，但纸上排列、时间线映射及相关语义审看需更新。结构 revision 改变时使受影响的选镜/配乐决定、执行映射、导演与 Q 报告失效。插删导致后续位移，还须重算后续字幕、音乐、覆盖层与时码引用。仅换局部画面时，声音语义核验可保留，但局部画面、声画关系和接缝须复核。

原记录保留为历史，受影响结论标 stale；不因无关变化废弃已核源事实。旧导出仍属于旧 revision，不能作为新成片入口。返工记录“问题→最小修改→实际返回 ID/区间→复核范围→关闭或保留”；恢复时以工程实际状态对账，不能仅凭上次计划继续执行。

## 可选 JSON 工程交接

需批量交接或机械校验时，从真实编辑计划映射关键字段，供 `scripts/validate_edit_plan.py` 检查；JSON 不替代原生工程或语义记录。

顶层字段：`schemaVersion: 1`、`projectKey`、`cutRevision`、`basedOnRevision`、`timeline`、`assets`、`placements`。`timeline` 含 `fpsNumerator`、`fpsDenominator`、`durationFrames`。素材含 `id`、`kind`（video/audio/image）、`locator`；video/audio 必有 `durationUs`。片段含 `id`、`assetId`、`track`、`fromFrame`、`toFrame`；音视频还需 `sourceInUs`、`sourceOutUs`。`playbackRate` 默认 1，`mapping` 为 constant/variable，默认 constant，`beatId` 可选。静态图像无需源入出或源时长；若填写可选数值，仍须满足其类型和合法性要求。

```json
{
  "schemaVersion": 1,
  "projectKey": "doc-001",
  "cutRevision": "r002",
  "basedOnRevision": "r001",
  "timeline": {"fpsNumerator": 25, "fpsDenominator": 1, "durationFrames": 50},
  "assets": [{"id": "A001", "kind": "video", "locator": "media/interview.mp4", "durationUs": 10000000}],
  "placements": [{"id": "C001", "assetId": "A001", "track": "V1", "fromFrame": 0, "toFrame": 50, "sourceInUs": 2000000, "sourceOutUs": 4000000}]
}
```

运行方式（将路径与实际读到的当前版本替换）：

```sh
python3 <skill-dir>/scripts/validate_edit_plan.py /abs/path/edit-plan.json --current-revision r001
```

默认只校验已提供数据的ID、源界与恒速时长；`--current-revision`核对计划的基准。加`--check-files`可核绝对本地定位是否可读，非本地或相对定位只提示待核。退出0为机械校验无错误，1为计划错误，2为调用/读取错误；变速映射等warning仍须另查真实工程。

它不证明语义、clean源逐动作一致、艺术效果、听觉质量或剪法已执行，也不检查画面覆盖是否实际可见。版本核验须与入口及实际工程对照，不能拿计划自身声明互相证明。
