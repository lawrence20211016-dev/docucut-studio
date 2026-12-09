# 从剪辑决定到真实时间线

本页供 E 执行 S、P、M 已确定的剪法。先读当前工具 schema 与任务对应技能；下列字段依据本轮可见 ChatCut Desktop 工具核对，调用时以当次返回为准。示例变量表示实际读到或已经确定的值，不是可直接提交的占位 ID，不需要把整页顺序跑一遍。

## 从当前问题切入

| 本轮任务 | 从哪里开始 | 本轮写入后要回查 |
| --- | --- | --- |
| 新建粗剪、整体重排采访 | 接管基线 → 原声脚本 → 画面与声音 | 源话上下文、实际排列、所有受位移影响的层 |
| 保持原声，只替换局部画面或 clean 源 | 接管基线 → 画面配方 | 被换画面、前后接缝、原音频未动、最终合成 |
| 调音乐、现场声或声音入出 | 接管基线 → 声音配方 | 实际混音、对白可懂度、音乐乐句与结尾 |
| 修现有字幕、包装或稳定效果 | 接管基线 → 对应局部分支 | 修改对象、依赖关系和实际像素；不重做整库转录 |
| 已有冻结剪辑，只交成片／PR 工程 | 核实冻结版本 → 导出 | 实际产物、媒体引用与目标软件兼容性 |

## 接管基线，把交接变成可执行对象

1. 用任务给定的 `projectId` 定位；未知时 `list_projects` 或 `get_active_project` 发现，再以 `read_project` 和 `manage_timelines(action:"list")` 核对。外部调用都显式带 `projectId`；时间线工具都带已核对的 `timelineId`。发现当前窗口不会替后续调用绑定目标。
2. `preview_timeline(views:["timeline","transcript"])` 读取影响区及接缝；大范围按返回的 `more` 分页，保持相同范围和过滤条件。`edit_track(action:"list")` 核轨道稳定 ID、顺序、隐藏／静音／锁定、`autoSelect`、`syncLock`。用 `inspect_item` 读将改对象及其关联音频、组、效果、源入点、速度、淡化；Script 行号不是 item ID。
3. 在现有入口中记下目标、工程帧率／画幅、当前剪辑版本、唯一写入者 E、用户锁定范围、计划变动段及读取结果。S/P/M/Q 可并行读和提案，正式写入按依赖顺序交给 E。别的写入者或用户改了同一范围，先重新对账。
4. 重要返工可用 `manage_timelines(action:"duplicate", timelineId, activate:false)` 保留基线，记录返回的新 ID 后选定本轮工作目标；小改不必逐次复制。普通项目副本不能代替媒体备份。

本地的 `cutRevision` 是剪辑版本标签，不是假设所有工具都支持的全局 API 锁。Script 的 stamp、字幕的 `revision`、素材的 revision 各管自己的对象。没有原生全局 revision 时，保留实际读出的对象 ID、源映射、轨道、时长和关键属性作为基线，提交前核对受影响对象；不要杜撰 `expectedRevision` 字段。

| 交接来源 | E 必须能定位的决定 | 缺少时怎么做 |
| --- | --- | --- |
| S | beat 顺序、真实原话／行动与来源、保留限定、保留或删除范围、接续理由 | 可从证据索引追回的先追回；语义取舍不明交回 S/D，不用机械空隙规则替其决定 |
| P | 服务哪个 beat、实际 asset 与源入出、放置区间、只取画面还是使用现场声、前后关系 | 先核源内容和可用时长；不够就回候选或缺镜方案，不自动拉长、变速或挪原声 |
| M | 现场声与对白主次、音乐 asset／源乐句、入出锚点、强弱和淡化意图 | 用当前时间线试配定位；不能只凭曲名填时间或使用统一音量 |

源入出用相对媒体起点的微秒，时间线位置／时长用当前工程整数帧，区间是 `[in,out)`。正向恒速才能直接按时长和速率换算；速度曲线、倒放与转场把手按 `inspect_item` 的真实映射核查。导入或修改工程 fps 后重读帧坐标；ChatCut 的 fps 修改会影响项目内所有时间线。

## 原声配方：S 的决定进入 Script

先用 `inspect_asset` 查看相关源转录是否可用。已有可靠转录就复用；缺词级边界时回转录工作流，不能拿 SRT cue 边界伪造词时码。这里只改变保留哪些原话和顺序，不负责改录音里说过的词。

```js
// track 仅在已确认要编辑某条语音轨时传；停顿需要手动处理才传 showSilence。
read_script({projectId, timelineId, track: speechTrackId, showSilence: true})
// 按返回的传输方式修改 timeline.md 后：
apply_script({projectId, timelineId, track: speechTrackId, preview: true})
// preview 与决定相符且期间基线未变，再提交同一份内容：
apply_script({projectId, timelineId, track: speechTrackId})
```

- `read_script` 返回工作区文件时，在返回路径编辑 `timeline.md`，`apply_script` 不带 `timelineMd`；返回 inline 文本时，preview 和正式提交都带完整的已编辑 `timelineMd`。两种传输不混用。
- 保留 `# Timeline`、stamp／timeline／track 标记、body 标记和源文件 H3 原文。现有 `[sN@M]` 的 occurrence 标识保留；移动、删减、重复时也不改成裸 `[sN]`。从 library 加入原话才将其裸 `[sN]` 放在匹配源区域内。
- 按批准范围划掉词或整行、移动行，相关结构一次编完再 apply。正文保持源话的连续子串，不能改词来“修顺”。删除中段产生多个 clip 是正常结果；复制的钩子与正文出现是不同实例，不能连正文一起删。
- preview 是内部变更检查，不是新增用户审批。核对将保留的字句、删除范围、排列和预计位置，特别是条件、否定、指代及开头／结尾。停顿按内容作用保留或删短，不能用主画面裸 gap 制造呼吸，造成黑场。
- 转录本身错字且本轮明确要修源转录时，先 `manage_transcript(action:"fix", preview:true)` 检查，再修源；之后 `read_script(refreshCache:true)` 重新取得地址。只修字幕显示则进入字幕配方，不改共享源转录。
- 任一行错误会使本次 apply 全部回滚；修本次诊断后重预览。stale-script 表示工程变了：重新 `read_script`，在新文件上重做仍有效的决定，不搬回旧 stamp。

提交后立刻读取新排列和映射；先完成此处的原声修剪，再将依赖它的 P/M 精确落点写入。之前可做候选和试配，但不能继续拿旧时码直接提交。

## 画面配方：P 的选镜进入画面轨

先以 `inspect_asset` 核实际使用源段，再读目标 `inspect_item`。上层视频轨才会覆盖下层；创建或重排轨道后 alias 会变，后续用返回的稳定 track ID。只换画面时检查前后的原声 item、源范围、速度和位置。

**同时间映射的 clean／高质量源替换。** 只有已核动作、内部切点和源时码对应时，才保留旧 `sourceIn` 和速度等属性直接换源：

```js
edit_item({
  projectId, timelineId, includeLinked: false, includeGrouped: false,
  updates: [{id: pictureItemId, replaceAssetId: verifiedReplacementAssetId}],
  validateOnly: true
})
// 校验结果的对象与范围正确后，用同一请求去掉 validateOnly 正式写入。
```

`includeLinked` 与 `includeGrouped` 默认都为 true，互相独立；只针对指定画面必须都为 false。这不会解除已有链接或分组。否则替换视频可同时替换其原有同步音频，违背“只换画面”。替换源还须覆盖保留的实际源范围和转场把手；文件同长不是此条件的证据。

**不同源入点的恒速替换。** P 已指定新源段时，可在同一 update 中同时给 `replaceAssetId`、`sourceIn`、`durationFrames`、`playbackRate`，用真实映射核对目标时长；保留已核的 `startFrame` 和轨道。速度曲线／倒放不照套恒速配方，先读完整映射再选择编辑器支持的重映射操作。

**在既有声音上加 B-roll。** 在已确定的画面轨添加并明确 `media:"video"`，否则含音视频源默认会新增关联声音：

```js
edit_item({
  projectId, timelineId,
  adds: [{type: "video", assetId: selectedAssetId, media: "video",
    trackId: pictureTrackId, startFrame: targetInFrame,
    durationFrames: targetOutFrame - targetInFrame,
    sourceIn: selectedSourceInUs, playbackRate: selectedRate}],
  validateOnly: true
})
```

需要保留该镜头现场声时，由 P/M 明确后单独安排音频及混音。确需删旧加新时，在 `edit_item` 一个原子批次完成；新 item 不会自动继承被删对象的全部处理，先记录并重新应用仍需要的构图、效果和转场。不要为了绕过来源范围错误把出点改到“刚好能过”。

**稳定、构图与效果的局部修正。** 先 `inspect_item({projectId,timelineId,itemId,module:"stabilization"})` 或相应模块，照返回的字段、单位和示例写入，避免凭记忆造参数。先在有代表性的受影响区间试调；回看起、转向、止的连续运动，检查裁切、边缘露底、扭曲和必要细节是否丢失。保存成功或处理完成不是效果通过。若处理改变画面位置，连同字幕、名条、遮罩一起复看。只要当前作用已经成立，不强制所有镜头上稳定。

完成后进入回读配方；警告出现空隙、自动放置或源范围调整时，用实际状态判断，不按原请求猜结果。

## 声音配方：M 的入出与强弱进入混音

素材已在项目中就用其真实 asset ID；确需把现成音乐／现场声文件导入时用 `push_asset(filePath, skipTranscription:true)`，避免无关音乐导入自动触发 ASR。来源和使用限制沿用 M 的记录，音频可用性先核实。

**音乐库的特例：** 当前`library:music:<id>`等库媒体首次添加不支持`validateOnly`。按`browse_library`当次返回的`use`指令，在已授权的试听副本或确定的目标位置添加并读回本地资产/实例；不能把下面针对已有本地asset的预校验配方原封不动用于库导入。先核范围与来源，再执行这类不能预校验的可逆操作，避免反复重发失败请求。

```js
// 放入已选源乐句，所有时码由当前版试配决定。
edit_item({projectId, timelineId, adds: [{type: "audio", assetId: soundAssetId,
  trackId: soundTrackId, startFrame: cueInFrame,
  durationFrames: cueOutFrame - cueInFrame, sourceIn: sourcePhraseInUs,
  decibelAdjustment: chosenGainDb,
  fadeInDurationFrames: chosenFadeInFrames,
  fadeOutDurationFrames: chosenFadeOutFrames}], validateOnly: true})

// 改已有声音实例：读实际 audio item ID；只针对它，避免带动其视频／组。
edit_item({projectId, timelineId, includeLinked: false, includeGrouped: false,
  updates: [{id: audioItemId, decibelAdjustment: revisedGainDb,
    fadeInDurationFrames: revisedFadeInFrames,
    fadeOutDurationFrames: revisedFadeOutFrames}], validateOnly: true})
```

检查对象、范围和单位后以同一请求正式写入。`decibelAdjustment` 是 dB，`volume/audioVolume` 是线性增益，不能交换数值；淡入淡出是工程帧。音量起点、淡化长度随对白、源动态和乐句确定，不预设全片通用数值。要做段内压低或抬起，先读 `inspect_item(module:"audio")` 及可编辑 keyframe path，再按它的绝对时间线帧写点；不把 clip 内相对帧误当绝对帧。

轨道自动压低只在合适时启用：`edit_track(action:"update", audioDucking:{role:"anchor"})` 指对白轨，另一音轨为 `role:"follower"`，其深度与响应时间按当前 schema 和试听选择。不要把自动压低当作已听过的混音，也不要改锁定轨道来强行通过。

先用 `preview_timeline(views:["sound"], fromFrame, toFrame)` 检查实际声音何时响起、相邻切点、静音、峰值、响度和混音音频；需要定位干扰时再按 `tracks` 单独听，最后回到整体混音。工具量测与真正试听分别记覆盖。有音频感知能力才写听感判断；只读到波形或数字时，把对白可懂度、音乐情绪和音色判断交为待核。

## 回读配方：建立新映射，同步依赖层

每个相互依赖的提交完成后，先读再继续；不要让下一个操作只依赖“预计移动量”。

1. 用 `preview_timeline(views:["timeline","transcript"])` 读新结果，`inspect_item` 核变化对象的真实源入点、时长、速率、轨道、链接及处理。源被分成多个实例时，beat 保持不变，逐一记录实际 clip ID；不要把旧 ID 猜给新实例。
2. 在当前决定记录补一行或更新对应行：`beat／决定 → 实际 asset 与源范围 → clip ID／track ID → [timeline in,out) → 本版 → 核验范围`。计划值和回读值不相符，先判定是工具合法调整还是剪法偏离，再决定接受或修正。
3. 检查被编辑轨及有依赖的轨道。`syncLock`、手动组和 A/V link 各有不同作用；ripple 不等于所有字幕、独立音乐和包装一定按意图移动。只移动画面时保留原声核验；插删／重排使时码改变时重算所有受影响下游。
4. 字幕按下述分支同步；名条、PNG、MG、覆盖层与音乐按新 beat 区间定位。动作对应发生变化的选镜／混音决定标 stale，已经核过且未变的源事实继续可用。

**字幕同步的实际分支：**

- 用 `read_captions` 读受影响范围、源绑定、轨道角色、隐藏／锁定状态和 `revision`；分页使用返回的 `page.nextOffset` 与该 revision。源转录／clip 改变会更新关联字幕，但依然核对当前 Cards，尤其被删除文字、复制出现和句首句尾。
- 有源绑定的未锁定字幕需要刷新时，用 `edit_captions(action:"refresh")` 对相应轨道重建；它不转录、不翻译、不恢复用户删除。然后重读新的 Cards，不能继续提交旧 card ID／revision。
- 导入 SRT 和手工独立字幕没有可依赖的自动源映射。依新原声逐条匹配：整段平移才能统一偏移；删除、移段或变速须分别重定时，跨切点的字幕按内容拆分。`set_card_timing` 的 `startFrame/durationFrames` 是工程帧；文字、时序和结构写入带本次 `read_captions` 的 revision。示例：`edit_captions({projectId,timelineId,action:"set_card_timing",revision,json:JSON.stringify({cardId,startFrame,durationFrames})})`。
- 先做源与 clip 改动，再做最终 Card 措辞／分句；由源重建可能覆盖未理解的显示层改动。已删除／隐藏的 Cards 保留其意图，不自动 restore。翻译源失效时标明并进入已授权的翻译任务，不为解决显示或同步问题调用 translate。
- 最后用 `preview_timeline(viewerFrames:[...])` 看句首、切点和句尾的真实合成，再播放含这些点的片段；`read_captions` 数量、模板绑定和文字正确不能证明像素显示正确。

`validate_edit_plan.py` 可辅助核 ID、源界、恒速时长和传入基线；通过不代表上述操作已发生，也不代表字幕可见、声音成立或画面选得对。

## 可播放预览、冻结与输出

1. 修改段先取 `preview_timeline(views:["clip"], fromFrame, toFrame)`，范围包含修改点的上下文与接缝；它返回有声音的小视频。当前工具的 clip／sound 有范围上限，按当次 schema 分段并保留覆盖记录。viewer 取样只是静帧检查，不能替代连续审看。
2. 播放回读结果，按本轮范围确认原声句意、镜头相接、音乐入出和字幕／包装同步；将实际看过、听过、只量测过的范围分开。预览有问题就回最小影响分支，已无关的研究不重做。预览文件是校验材料，不能冒充用户要求的最终导出。
3. E 宣布本轮写入结束，记录将交付的 project／timeline／cutRevision、总帧数、规格和待核项。D/Q 审同一版本；“freeze”是协作状态，不是假设存在 `freeze` API，也不靠偷偷锁住用户轨道实现。导出期间要改片就另记新版本，旧任务仍只属于旧版本。
4. 按约定路径和当前规格调用 `export`；正常全片导出不传局部起止帧，保留显式 `timelineId`。需要改变帧率、分辨率或通道时依交付要求传，不为输出方便修改工程 fps。

```js
export({projectId, timelineId, format: "video", outputPath: approvedOutputPath})
// 将上一步真实 taskId 填入；直到终态，沿用返回的等待配方。
track_progress({projectId, target: "export", action: "wait", exportTaskIds: [exportTaskId]})
```

queued、99%、文件名出现都不等于导出完成。记录终态与最终路径，重名时采用工具实际返回的 `-v2/-v3` 名称；不要拿请求路径当交付路径。导出失败先看原任务原因，不在状态不明时重交。

5. 对真实返回文件核可读、非空、规格、音视频流、时长和实际帧数，并完整解码。可用宿主已安装工具，例如：

```sh
ffprobe -v error -count_frames -show_streams -show_format -of json "/abs/returned-final.mp4"
ffmpeg -v error -xerror -i "/abs/returned-final.mp4" -f null -
```

路径必须替换为实际回执并正确引用。完整解码证明媒体可解，不证明全片无黑场、字幕正确或听感好；黑场／静音量测须联系预期淡黑、停顿和尾声解释，不能机械删除。文件规格与冻结版、内容与审看版本对照，不能只和文件自身声明比较。成片与工程交接的后续检查见 [工程与交付检查](editing-delivery-checks.md)。

## 写入失败或中断后从哪里恢复

| 现象 | 恢复动作 | 不能声称／不能做 |
| --- | --- | --- |
| `apply_script` 行错误、`edit_item` 原子批次拒绝 | 按诊断修计划／参数，必要时重读，再校验提交 | 不把部分行记为已写入，不逐项强行重发绕过原子约束 |
| Script stale、字幕 revision 冲突 | 读当前脚本／Cards，对比新变化，在新基线上重做仍有效决定 | 不恢复旧 stamp，不把旧 revision 改成最新数字后盲交 |
| 编辑调用超时且返回 `callId` | `track_progress({projectId,target:"project-edit",action:"wait",callId})` 跟原调用；in_flight 继续按原 ID 查 | 未知不等于失败，不能重复执行删除／添加 |
| 原调用状态 unavailable 或无可追踪 ID | 先回读实际工程与对象，与基线和计划对账；确认缺失的动作才补做 | 不按上次文字计划假定已经成功或全部失败 |
| 范围／碰撞／转场把手不足 | 核来源、当前对象、相邻区间和决定；改为有证据的范围或回 P/M 选候选 | 不自动加速、裁掉关键词、挪原声或解除用户锁定 |
| 修改已成功但效果不对 | 对稳定 ID 施加基于已保存属性的最小反向修改，或从认可副本继续；先核后续有没有他人改动 | 不盲用全局 undo 撤掉用户新操作，不手改内部工程数据绕过编辑器 |
| 导出失败／状态未知 | 追原 `exportTaskIds`，确定失败原因、文件状态与冻结版本；修原因后再起新导出 | 不把任务 ID、未完成文件或旧版输出交成新版 |
| NAS／素材离线 | 保留引用和原路径记录，按工程检查完成挂载／重连后复核对应片段 | 不删被引用媒体，不用不同源同名文件冒充恢复 |

恢复完成后把最后成功操作、实际对象／任务 ID、当前版本与下一步写回入口。已有授权下的可逆编辑、内部 preview 和正常恢复继续执行，不由本页增加审批阶段。
