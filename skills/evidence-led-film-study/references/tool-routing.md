# 工具路由与能力确认

这是能力地图，不是冻结API。先发现工具并读当前schema，再调用；保留项目、时间线和源版本。用户指定编辑器、服务、格式或存储位置时遵循选择。

音乐检索的具体查询、渠道切换和失败处理见 [音乐寻找与筛选](music-search.md)，不能只读工具表便宣称已经完成选曲。

把选句、选镜与声音决定落实为具体写入时，读 [时间线执行配方](timeline-execution.md)，其中包含当前字段示例、只换画面的关联保护、字幕同步、回读、超时恢复及导出跟踪。实际调用继续以当次schema为准。

| 工作 | 可用路线及边界 |
| --- | --- |
| 岗位调度 | 使用宿主实际提供的多agent工具（当前如`collaboration.spawn_agent`、消息与等待工具），按可用槽位下发限定任务和产物路径。内部岗位协作不需要另建用户聊天。没有调度工具时由当前agent分阶段执行，明确独立审看未由另一agent完成，不能只换角色称呼就声称并行或独立 |
| 原库盘点 | 宿主文件工具优先`rg --files`，媒体用`ffprobe`或`inspect_asset(sources)`。NAS用已挂载路径或授权连接；核可读性、原片/代理关系，派生物遵守目录约定 |
| 工程与素材 | ChatCut `get_active_project`／`list_projects`定位，再用`manage_timelines`、`browse_assets`、`preview_timeline`读取；显式传目标project/timeline，窗口不代表绑定 |
| 转录与修订 | 读`chatcut-transcription`；`inspect_asset`查状态，必要时`trigger_transcript`＋`track_progress`。云ASR上传源音轨，遵守当前授权和拒绝；本地恢复按实际能力。`manage_transcript`校正转录，SRT不直接替代词级边界 |
| 画面观察 | 读`chatcut-visual-analysis`；`inspect_asset`取源帧/转录，`preview_timeline`取合成viewer/clip。宿主播放器、`ffmpeg`抽帧/片段和场景切点可辅助；不把抽帧当连续视听 |
| 多机位同步 | 确有需要才读`chatcut-multicam-sync`并用同步能力，先解决源时基再按内容剪；SRT编号不是同步依据 |
| 原声语义剪辑 | 讲话任务读`chatcut-talking-head-guide`；`read_script`→按当次返回方式改脚本→`apply_script`，可先preview。过期则重新读取，不改内部工程数据库；正式提交归E |
| 画面轨道与处理 | E用`edit_item`、`edit_track`等落实；特效/稳定/转场读`chatcut-create-pixel-processor`。布局和混音不强行用语义脚本完成 |
| 音乐与现场声 | 已有素材用`browse_assets`／`inspect_asset`，音乐库用`browse_library`的music类别；外部素材`search_stock_media`核来源和使用说明。`detect_beats`辅助节拍；`preview_timeline(sound/clip)`给实际混音与量测，真实音频感知能力另行确认 |
| 声音生成/修复 | 按任务读`chatcut-audio`或用户指定服务技能，报价、授权、提交、跟踪依当期能力。不默认重配采访，不把music生成当音轨分离 |
| 包装与补镜 | 有需要时读对应动态图形/图片/视频技能；精确文字关系用可控图形。指定LibTV时读`libtv-cli`并用官方CLI；选镜不默认触发生成 |
| 字幕与多语言 | 原声结构稳定后处理，读`chatcut-transcription`；项目专用翻译按需使用对应术语与翻译技能。字幕、包装翻译和译制配音独立确定范围 |
| 导出工程 | `export`＋`track_progress(target=export)`取实际完成路径；`ffprobe/ffmpeg`核规格、帧数、解码、黑场和音频。Premiere等目标依当前原生导出/转换能力，再核打开与引用；未验证兼容性如实记录 |

只检查当前需要的能力：能读原库和工程吗，能取原声/帧/可播放片段吗，能真正听音频吗，能原生写入并导出吗？不足时选满足目标的可用路线，不能偷偷换服务、伪称试听或声称恢复了不存在的工程。

连接失败依对应恢复技能处理，独立研究可继续。生成、上传、安装、外部发布各依实际授权，角色分工不扩大权限；已有授权覆盖的可逆剪辑和正常恢复继续，不重复审批。

模型、价格、参数符号、格式兼容和预览/等待限制以当次工具说明或官方文档为准。参数含义不明时做有界小样验返回结果；未知任务状态先查原任务，避免重复提交。

交接保留真实回执ID、产物、版本、源/时间线范围和状态。需要后续复核的临时缓存保存到约定目录，不为留档复制整库。截图、量测和转录各注明证据类型，不能互相冒充。
