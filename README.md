# DocuCut Studio · 纪录片导演剪辑组

**Documentary Directing & Editing Team**

An agent skill for evidence-grounded documentary editing: research source material, connect story beats, select footage and music, execute a native edit, review the result, and deliver the agreed files.

从原始素材到成片的多岗位剪辑工作流。它组织创作判断、源素材依据、时间线执行和独立审看；实际剪辑需要宿主提供可用的媒体、编辑器及视听工具。

## 工作流程

接管盘点 → 原声/画面/资料研究 → 故事编辑 → 导演结构检查 → 原生粗剪 → 画面与声音精剪 → 导演复看与独立审看 → 返工 → 冻结交付。

| 岗位 | 负责什么 |
| --- | --- |
| D 总导演 | 观看目标、结构取舍、版本和最终交付 |
| R 素材研究 | 原声语境、动作、档案与来源，已审和未审范围 |
| S 故事编辑 | 带真实源段的段落、原话与行动排列 |
| P 画面编辑 | 候选比较、源入出点、声画关系和缺镜处理 |
| M 音乐与声音 | 音乐搜索、实际试听、乐句、现场声与混音 |
| E 剪辑执行 | 正式时间线唯一写入、回读、同步、恢复和导出 |
| Q 独立审看 | 针对冻结版本的具体问题、证据与复核 |

角色按任务合并和分波次调度；局部修改可以直接进入相应环节。

## 技能入口

技能目录：[skills/evidence-led-film-study](skills/evidence-led-film-study/)。

主文件：[SKILL.md](skills/evidence-led-film-study/SKILL.md)。当前技术调用名保留为 `evidence-led-film-study`，兼容已有工作流。

将整个技能目录交给支持`SKILL.md`的宿主加载，参考文件和scripts目录一起保留。更新已有同名技能前先备份。可用请求示例：

> 请用 $evidence-led-film-study，根据这批素材组织素材研究、故事串联、画面和声音剪辑，完成可播放审看片。保留真实语境，说明实际审看范围。

## 具体操作指南

- [素材盘点、SRT核对与内容研究](skills/evidence-led-film-study/references/material-review.md)
- [故事编辑与带源段纸上剪辑](skills/evidence-led-film-study/references/story-editing.md)
- [画面筛选、候选比较与切点](skills/evidence-led-film-study/references/picture-editing.md)
- [音乐去哪里找、怎么搜和筛选](skills/evidence-led-film-study/references/music-search.md)
- [音乐试配、现场声与混音](skills/evidence-led-film-study/references/music-and-rhythm.md)
- [原生时间线执行与失败恢复](skills/evidence-led-film-study/references/timeline-execution.md)
- [导演审看与独立复核](skills/evidence-led-film-study/references/director-review.md)
- [岗位交接与共享状态](skills/evidence-led-film-study/references/roles-and-handoffs.md)
- [工具路由与能力边界](skills/evidence-led-film-study/references/tool-routing.md)

## 工具与依赖

Python辅助脚本只使用标准库，建议Python 3.10或更新版本。编辑工作流含ChatCut Desktop工具配方，也允许用户指定其他编辑器；每次调用以宿主当前工具schema为准。仓库不附带编辑器、媒体服务、账号、第三方技能包或付费模型。

工作流会按需引用宿主的转录、视觉分析、讲话剪辑、音频、图像/视频生成等技能；缺少相应能力时保留未完成状态。没有实际听到音频或连续观看影片时，不把元数据、静帧和技术量测写成全面艺术验收。

## 可选工程计划校验

输入格式见[工作记录](skills/evidence-led-film-study/references/work-records.md)。

```sh
python3 skills/evidence-led-film-study/scripts/validate_edit_plan.py /path/to/edit-plan.json --current-revision r001
python3 -m unittest discover -s skills/evidence-led-film-study/scripts -p 'test_validate_edit_plan.py' -v
```

校验器检查ID、源界、恒速时长、有理帧率和传入的基准版本；`--check-files`可检查绝对本地定位的可读性。它不证明语义真实性、clean动作一致、实际已写入、画面可见或声音听感。

## 数据与发布范围

此仓库只含技能说明和通用校验代码。案例已匿名化，不包含客户原片、采访音频、私人路径、真实项目ID、工程文件或访问凭证。参考的第三方方法与工具归其各自作者/提供方；相应来源保留在文档中。

文档完整与机械测试通过不能替代实际影片的视听审查。项目执行时，以真实素材、当前工具能力和可播放交付验收。
