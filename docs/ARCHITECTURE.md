# 结构与重要决策

**终端入口已在真实 Teams 测试会议中读取实时字幕。支持范围仅限 Windows 上的 Microsoft Teams 桌面版。** 本机环境和验收情况见 [DEVELOPMENT.md](DEVELOPMENT.md)。

## 当前模板

- `AGENTS.md` 是核心规则源，`scripts/sync_instructions.py` 生成 `.github/copilot-instructions.md`，CI 只比较两份内容。
- `docs/PROJECT.md` 保存需求，`docs/DEVELOPMENT.md` 保存环境和实际命令，`docs/PROMPTS.md` 提供分步提示词。
- 复杂任务按 `docs/TASK_TEMPLATE.md` 在 `docs/tasks/` 建记录；不要求为每个小改动建文件。

## 当前终端实现

`teams_captions.py` 是单文件入口，`main()` 处理启动参数。`TeamsUia` 通过 `comtypes` 在 Windows UI Automation（UIA）桌面根节点的直接子元素中查找 `TeamsWebView` 窗口，批量读取所选窗口的可访问性树属性。`classify_window()` 从树中判定会议和字幕状态，按字幕区域结构提取原文、运行时 ID 和可用的发言人。`CaptionStream` 按窗口和字幕运行时 ID 保留已接收结果，`run()` 将新增和修订写到终端。依赖固定在 `requirements.txt`，`tests/test_teams_captions.py` 验证解析和输出。

终端约每 200 毫秒读取一次字幕窗口快照，等待会议时约每秒发现一次候选窗口。实测的中文 Teams 界面在开启时暴露「实时字幕」组，静默期间该组保持可见。已知布局中，会议工具栏有 `closed-captions-button` 且窗格未显示时，终端报告关闭。真实窗格内的 `fui-ChatMessageCompact__body` 行按 UIA 顺序提供发言人和原文，解析只在已识别的字幕窗格内使用这个类名。行的运行时 ID 用于归并修订和区分独立重复。UIA 树还可能保留已滚出可见区域的字幕行。[Microsoft UIA 获取元素](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-obtainingelements) · [UIA 缓存说明](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-cachingforclients)

## 当前桌面实现

桌面用 Python 自带的 Tkinter，翻译首选 `facebook/m2m100_418M`，由 CTranslate2 在本机 CPU 上以 INT8 推理。M2M100 支持英语和德语分别直接译为中文，可共用一套模型。模型效果和本机延迟以测试结果为准。[M2M100 模型卡](https://huggingface.co/facebook/m2m100_418M) · [CTranslate2 模型支持](https://opennmt.net/CTranslate2/guides/transformers.html)

### 使用流程与数据流

1. **验证和第一版。** 已提供 `python teams_captions.py --probe` 探测模式和 `python teams_captions.py` 终端模式。实际环境与操作见 [开发说明](DEVELOPMENT.md)。
2. **定位和采集。** 桌面版复用终端解析逻辑。独立 UIA 线程读取目标 Teams 窗口，并把普通 Python 快照放入队列。Tkinter 主线程更新录制状态和视图。
3. **桌面启动和自动开启。** `python teams_captions.py --desktop` 启动窗口。工具确认会议后自动录制并恢复窗口。发现字幕关闭时，采集线程尝试调用字幕工具栏或显示字幕控件，并读回状态。界面失败时提示手动开启。用户手动停止后，当前会议不会立刻重新开始。可用按钮再次手动开始，也可等待新会议自动开始。源语言选择用于翻译，Teams 的会议口语需与发言匹配。[UIA 控件模式](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-controlpatternsoverview) · [Teams 实时字幕和会议口语](https://support.microsoft.com/en-us/teams/meetings/use-live-captions-in-microsoft-teams-meetings)
4. **先显示原文，再补中文。** 翻译线程在应用启动时载入本地模型。待翻译任务按记录、字幕行和版本关联，同一行排队中的任务保留最新版本。迟到的旧译文不会覆盖新版本。模型缺失或翻译出错时，原文仍保留并显示相应状态。[Microsoft UIA 线程建议](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-threading) · [Tkinter 线程模型](https://docs.python.org/3.13/library/tkinter.html#threading-model)
5. **暂停和续录。** 关闭字幕时暂停。重新开启后新行另起一段，已见过的旧行仍用同一个字幕流去重。捕获出错或会议窗口最小化时保留会话。连续约两秒找不到原会议时结束录制，以减小短暂丢窗导致误保存的概率。
6. **保存。** 每段录制输出一份 UTF-8 TXT，默认放进仓库根目录下的 `transcripts/`，录制中可修改目标目录。起止时间使用本地录制开始和结束时间。每条保留发言人、原文和中文。发言人缺失记为「未提供」。结束时等待当前版本的译文就绪。先写同目录临时文件，再原子更名。失败时记录保留在内存，用户可更换目录重试。打包版默认路径另定。[Teams 字幕身份说明](https://support.microsoft.com/en-us/teams/meetings/use-live-captions-in-microsoft-teams-meetings)

以下为 TXT 内容示例，使用虚构数据。

```text
开始 2026-11-28T14:00:00+01:00
结束 2026-11-28T14:03:00+01:00

第 1 段

测试发言人 A
Please move the review to Friday.
请把评审改到星期五。

第 2 段

测试发言人 B
Please send the updated agenda.
请发送更新后的议程。
```

### 依赖与工具

| 阶段 | 需准备的依赖或资源 | 用途 |
| --- | --- | --- |
| 可行性和第一版 | `comtypes==1.5.0` | 调用 Windows UIA COM 接口。已安装到项目虚拟环境。 |
| 桌面界面 | 本机 Python 的 `tkinter` | 显示滚动字幕、语言选择及状态，支持最小化。当前已确认模块可导入。 |
| 桌面翻译 | `ctranslate2`、`transformers`、`sentencepiece` | CTranslate2 负责 CPU 推理，Transformers 的 M2M100 tokenizer 与 SentencePiece 负责分词、语言令牌和解码。使用本地路径和 `local_files_only=True` 加载 tokenizer。 |
| 首次模型准备 | CPU 版 `torch` 和官方 `facebook/m2m100_418M` 模型文件 | 先固定模型修订版本，下载所需模型与 tokenizer 文件，再用 `ct2-transformers-converter` 转换为 INT8。PyTorch 只用于模型转换。推理读取转换后的本地模型。上游 PyTorch 权重约 1.94 GB。 |
| 翻译环境 | Visual C++ x64 运行库 | CTranslate2 的 Windows 前置条件，本机注册表已显示安装。 |

可用 PowerShell 运行探测脚本。Microsoft Accessibility Insights for Windows 可选，用于交互检查 UIA 树和控件属性，终端探测可独立完成。第三方 Python 包及其传递依赖在实测兼容后固定版本。模型文件、项目虚拟环境和归档均在本地保管，拟忽略 Git 中的模型缓存和 `transcripts/`。[comtypes 包兼容性](https://pypi.org/project/comtypes/) · [CTranslate2 安装](https://opennmt.net/CTranslate2/installation.html) · [CTranslate2 Windows wheel](https://pypi.org/project/ctranslate2/) · [SentencePiece Windows wheel](https://pypi.org/project/sentencepiece/) · [PyTorch CPU wheels](https://download.pytorch.org/whl/cpu/torch/) · [官方模型文件](https://huggingface.co/facebook/m2m100_418M/tree/main) · [Transformers 离线加载](https://huggingface.co/docs/transformers/installation#offline-mode) · [Accessibility Insights 检查工具](https://accessibilityinsights.io/docs/windows/getstarted/inspect/)

### 文件分工与依赖方向

终端的原有入口和采集逻辑保留在 `teams_captions.py`。桌面、会话、模型和输出按职责拆分，便于分别验证状态、翻译和文件写入。

| 文件 | 职责 |
| --- | --- |
| `teams_captions.py` | 应用入口、Teams 自动化适配、快照解析、原文流归并和终端输出。 |
| `meeting_session.py` | 跟踪入会、暂停、续录和结束，管理字幕次序、版本、分段及翻译关联。 |
| `translation.py` | 加载本地模型、选择源语言并返回译文。更换模型时从这里调整。 |
| `desktop.py` | Tkinter 界面和用户设置，从会话取得字幕与状态并更新对应行。 |
| `archive.py` | 负责 TXT 格式化、保存目录、文件命名和写入失败处理。 |
| `scripts/prepare_translation_model.py` | 下载固定修订的官方模型，校验权重并在本地转换为 INT8。 |

入口根据模式组装采集、会话、显示及归档。会话负责业务状态，桌面读取会话更新，翻译与归档处理普通 Python 数据。UIA 对象留在采集线程，Tkinter 控件留在主线程，模型留在翻译线程。终端模式可以独立使用采集功能。

### 关键取舍

- UIA 以本机 Teams 实时显示的结构化文字为来源，目标是同时读取字幕和发言人。Teams 更新、界面语言及窗口状态可能改变控件或事件，实际支持范围以回归验证为准。若 UIA 暴露不足，先记录具体缺口，再单独评估 OCR 能否达到完整率和发言人要求。Microsoft Graph 的会后转录流程对应另一种数据来源。[Microsoft UIA 提供者说明](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-providersoverview) · [Microsoft Graph 会后转录](https://learn.microsoft.com/en-us/microsoftteams/platform/graph-api/meeting-transcripts/overview-transcripts)
- CPU INT8 是优先测试的低延迟方案，应用可在目标机上按实测调整模型。转换工具单独准备，会议文本在本机处理。验收时同时统计英译中、德译中的延迟和语义准确性，再决定是否需另选模型。[CTranslate2 量化说明](https://opennmt.net/CTranslate2/quantization.html)
- 一场一份 TXT 和独立分段便于阅读和核对关闭期间的缺口。按本机会话确认起止，待测试会议验证离会、会议结束、断线和窗口消失信号的区别。

## 按需求核对方案

| 需求 | 用例与预期结果 | 还缺什么 |
| --- | --- | --- |
| 字幕开关检测 | 在测试会议手动开启、静默、关闭、重新开启。终端依次识别正确状态，静默期间继续显示已开启。 | 开启、静默和重开后读取已实测。同一持续进程中的关闭和重开仍待观察。 |
| 连续读取字幕 | 说出 `Please move the review to Friday.` 等可辨认短句，会议中按顺序收到 Teams 实际显示的字句。 | 本次测试会议已用两种终端入口读取连续字幕，并确认发言人字段可用。 |
| 第一版完整输出 | 用两位测试发言者、快速连续短句、重复说同一句和字幕滚动场景，逐条对照终端与 Teams 实际显示。 | 稳定快照的 19 条已逐条比对，其中 15 条滚出可见范围。多人和指定短句的独立重复仍需实测。 |
| 入会自动弹出和开启 | 最小化本工具后加入会议，分别从 Teams 字幕已开启和关闭开始，核对窗口自动弹出、字幕开启并连续采集。 | 真实会议在字幕已开启时自动录制通过。在字幕关闭时启动桌面版，已实测自动开启并进入录制。预览和等候边界仍需实测。 |
| 英语、德语译为中文 | 分别测试 `Please move the review to Friday.` 和 `Der Termin beginnt um neun Uhr.`，在各自原文下输出中文。 | 使用实际 CPU INT8 模型和离线模式验证两个样例，结果见[开发记录](DEVELOPMENT.md#桌面版联调结果)。 |
| 关闭后重开与会后归档 | 三个时段说不同句子。关闭期间的句子不入档，重开后另起一段。会议结束后目录生成 TXT，核对两段发言人、原文、中文及两个时间字段。 | 本地已通过分段和匿名发言人等归档测试。真实会议离会自动生成 TXT，逐条匹配了 6 组双语字幕。关开后的真实会议分段仍可补测。 |

两种终端入口均已在本机 Teams 测试会议中连续读到实时字幕。具体的开关、内容和完整率验收结果见 [DEVELOPMENT.md](DEVELOPMENT.md) 和 [任务记录](tasks/teams-caption-cli.md)。
