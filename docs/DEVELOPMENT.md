# 环境、命令与验证

由 AI 根据真实配置和执行结果维护。命令默认从仓库根目录执行；不得把建议、示例或未运行的命令写成已验证。

## 模板维护

保留同步脚本是为了防止 Codex 与 Copilot 的核心规则不一致。仅需 Python 3.11+ 标准库，不决定应用技术栈。

| 场景 | 由谁执行 | 命令 |
| --- | --- | --- |
| 修改 AGENTS.md 后生成 Copilot 副本 | AI | `python scripts/sync_instructions.py` |
| 生成后核对，或 CI 检查一致性 | AI / CI | `python scripts/sync_instructions.py --check` |

普通功能需求、代码和项目文档变更不需要运行生成命令；用户无需手动同步。`--check` 不写文件。若本机命令名为 `python3`，相应替换。

现有工作流 `.github/workflows/template-checks.yml` 仅检查规则一致性，不检查应用行为、秘密或授权。应用的检查与 CI 在确定技术栈后由 AI 补充。

## 应用环境与命令

应用支持范围仅限 Windows 上的 Microsoft Teams 桌面版。第一版的终端程序位于 `teams_captions.py`。当前开发环境为 Windows x64、Python 3.13.2 和 Teams `26304.1207.5384.858`。

### 桌面版安装与启动

在 PowerShell 中从仓库根目录运行。已有 `.venv` 时可直接安装桌面依赖。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
```

模型目录为 `.local/models/m2m100_418m-int8/`。首次从官方权重准备模型需要 CPU 版 PyTorch，并需下载约 1.94 GB。已经准备模型时可直接运行桌面入口。

```powershell
.\.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.11.0+cpu'
.\.venv\Scripts\python.exe scripts/prepare_translation_model.py
.\.venv\Scripts\python.exe teams_captions.py --desktop
```

1. 选择英语或德语和保存目录，开发版默认 `transcripts/`。Teams 的会议口语需与实际发言语言匹配。语言切换用于后续新字幕。
2. 保持 Teams 桌面会议窗口可读。应用识别到会议后自动开始录制并尝试开启 Teams 实时字幕。也可以用左侧按钮手动开始或停止。
3. 右侧按发言人、原文、中文排列。原文先到，译文随后补入。录制中可修改当前会话的保存目录。
4. 停止录制或离开会议后，等词句翻译处理完成。左栏显示保存结果。TXT 含起止时间、分段和双语字幕。Teams 字幕关闭期间暂停收集，重新开启后另起一段。
5. 如果模型未加载，原文仍可读，译文显示失败提示。保存失败时允许选择另一个目录并重试。

下面的样例命令用于检查已准备好的模型能否在 Hugging Face 离线模式运行。

```powershell
$env:HF_HUB_OFFLINE = '1'
.\.venv\Scripts\python.exe -c "from translation import LocalTranslator; t=LocalTranslator(); print(t.translate('Please move the review to Friday.', 'en')); print(t.translate('Der Termin beginnt um neun Uhr.', 'de'))"
```

### 桌面版联调结果

| 场景 | 实际结果 |
| --- | --- |
| 本地模型文件 | 官方权重的完整下载连接被重置。本机使用声明来自相同上游修订 `55c2e61b` 的 CTranslate2 INT8 预转换数据。已校验发布压缩包 SHA-256、清单中的运行文件和官方 tokenizer。[转换产物清单](https://huggingface.co/huvle-m-biz/tabview-m2m100-418m-ct2-int8/blob/0ac39f7596b11ad4be0cf1d27bc8f5ffe34a9457/manifest.json) |
| CPU 离线英德翻译 | 关闭 Hub 联网后加载约 5.25 秒。`Please move the review to Friday.` 得到 `请将评论转移到周五。`（0.35 秒）。`Der Termin beginnt um neun Uhr.` 得到 `约会开始于9点。`（0.21 秒）。这里的词汇选择来自模型，原文独立保留。 |
| 桌面双栏、语言和目录 | 用虚构发言人和字幕配合真实离线模型运行。右栏显示发言人、原文和下一行中文。语言切到德语后，下一条使用德译中。选择测试目录，停止后生成 TXT。手动开始、停止也通过。 |
| 桌面入口连接真实 Teams 测试会议 | 启动时 Teams 字幕已开启。桌面入口自动进入「正在录制」，读取到一条真实测试字幕，完成本地翻译并更新右栏。触发「停止录制」后，UTF-8 TXT 与界面记录一致，包含开始、结束、发言人、原文和中文。 |
| 真实会议字幕关闭时启动桌面版 | 启动前独立探测得到字幕关闭、零条字幕。桌面版的状态依次为等待会议、等待实时字幕、正在录制。应用自动开启 Teams 字幕，并取得 11 条原文和对应中文。 |
| 真实离会保存 | 第一次观察器在离会确认期内到时退出。调整后复测，从 `--desktop` 启动后重新入会、发言并离开，应用自动停止并写出 UTF-8 TXT。文件逐条匹配了 6 组发言人、原文和译文。测试命令中的中文标题字面量经 PowerShell 管道变为问号，中文标题由归档回归测试另行核对。 |

`python -m unittest discover -s tests -v` 共 13 项测试通过，其中 10 项覆盖已有终端流程，3 项覆盖桌面会话与归档。首次官方权重的完整下载和本地转换尚未跑通。本机已经准备好的模型目录可直接启动。

### 安装和启动

在项目根目录打开 PowerShell。第一次运行创建虚拟环境并安装 `requirements.txt` 固定的 `comtypes`。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe teams_captions.py
```

在同一个 Windows 登录会话中进入 Teams 桌面测试会议，保持会议窗口处于还原或最大化状态，在会议控件中手动打开实时字幕。已实测的布局是会议窗口内嵌字幕。终端持续在标准输出打印原文，原字幕在同一行被修订时加上 `[update 编号]`。状态在标准错误输出中显示。按 `Ctrl+C` 停止。[Teams 实时字幕操作](https://support.microsoft.com/en-us/teams/meetings/use-live-captions-in-microsoft-teams-meetings)

### 字幕探测和测试

```powershell
.\.venv\Scripts\python.exe teams_captions.py --probe
.\.venv\Scripts\python.exe teams_captions.py --probe --once
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q teams_captions.py tests
.\.venv\Scripts\python.exe -m pip check
```

`--probe` 额外输出字幕编号和发言人字段是否可用。`--once` 在取一次样本后退出，持续验证字幕需使用不带 `--once` 的命令。若字幕窗格和开关都未暴露可识别的状态，工具报告 `Live captions state is unknown.`。打开 Teams 中的字幕菜单后，可再观察是否出现可识别的打开或关闭控件。

测试会议中先保持字幕关闭，再打开并静默数秒。依次说出 `Please move the review to Friday.` 和 `The next test begins now.` 等虚构句子，重复其中一句，再继续说到旧字幕滚出原区域。样例语言应与 Teams 的会议口语设置一致。中途关闭、重新开启字幕也各测试一次。逐条以 Teams 实际生成的字幕为准，核对原文、顺序、独立重复和修订是否对应。

### 本轮验证结果

| 检查 | 结果 |
| --- | --- |
| 真实 Teams 测试会议，持续运行终端和探测入口 | 两种入口都报告 `Live captions are on.` 并持续读到新字幕。探测入口同时报告发言人字段是否可用。首次开启后暂停说话时，字幕窗格保持可访问。 |
| 真实 Teams 测试会议，两种入口使用 `--once` 顺序核查 | 在输入稳定时单独读取 Teams 的可访问性树，两种入口均按顺序匹配其 19 条原文。其中 15 条已滚出窗格可见区域。19 条拥有不同的行 ID，探测入口均报告发言人字段可用。 |
| 真实 Teams 测试会议，用户重开实时字幕后复跑 | 两种入口报告 `Live captions are on.`，并按顺序匹配当前快照的 4 条字幕。指定样例 `The test is ready.` 出现一次，探测入口输出 `[2; speaker available] The test is ready.`。 |
| 同一次持续运行中的关闭到重开、指定句子的独立重复 | 本次未观察到。两种入口连续监听 200 秒，窗口维持开启状态，没有收到新的切换或第二条相同样例。 |
| Windows UIA 本地 WPF 测试窗体 | 将两种入口的窗口定位指向本地测试窗体后，实测状态依次为关闭、开启、关闭、开启。静默时保持开启，修订保留行号，相同原文的独立发言有新行号，滚动不重复输出，重新开启后读到新句子。 |
| `unittest`、`compileall` 和 `pip check` | 10 项测试通过，编译和依赖检查通过。新增实测布局的工具栏状态和字幕行回归测试。 |

本地 WPF 测试窗体在终端模式的实际标准输出如下。

```text
Please move the review
[update 1] Please move the review to Friday.
Please move the review to Friday.
The next test begins now.
```

## Teams 桌面客户端环境预检

在当前 Windows 用户会话的 PowerShell 中运行以下只读检查。

```powershell
$teams = @(Get-Process -Name 'ms-teams','Teams' -ErrorAction SilentlyContinue)
$packages = @(Get-AppxPackage -Name MSTeams)
[pscustomobject]@{
  TeamsProcesses = $teams.Count
  TeamsProcessesWithMainWindow = @($teams | Where-Object { $_.MainWindowHandle -ne 0 }).Count
  TeamsDesktopPackageVersions = ($packages.Version -join ', ')
} | Format-List
```

预检时实际输出为 `TeamsProcesses = 2`、`TeamsProcessesWithMainWindow = 1`、`TeamsDesktopPackageVersions = 26304.1207.5384.858`。UIA 客户端从主窗口取到 139 个可访问性节点，均提供了运行时 ID。会议内结果见[本轮验证结果](#本轮验证结果)。

## 本机 Python 与翻译前置环境预检

| 已执行的只读命令 | 本机实际结果 |
| --- | --- |
| `python -c "import platform,sys,tkinter; print(sys.version.split()[0]); print(platform.machine()); print(tkinter.Tcl().eval('info patchlevel'))"` | Python `3.13.2`，架构 `AMD64`，`tkinter` 可导入并启动 Tcl `8.6.14` 解释器。 |
| `python -m pip --version` | pip `25.0`，使用 Python `3.13`。 |
| `Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64' -ErrorAction SilentlyContinue` | Visual C++ x64 运行库的注册表记录显示 `Installed = 1`，版本 `v14.50.35719.00`。 |

桌面版使用 Tkinter 和 CTranslate2 CPU INT8。实际联调记录见[桌面任务](tasks/teams-desktop.md)。

## 验证要求

- 改动前按风险获取基线，改动后运行受影响的检查；正常、边界和失败路径按需覆盖。
- 最小功能交付前，从用户实际使用的入口运行每条约定的核心流程。记录前提、运行步骤、样例输入和实际输出，并核对结果结构与内容。未运行或未通过的核心流程应标为未完成。
- 缺陷尽量先复现再修复，回归测试应能捕捉原问题；不降低有效检查来制造通过。
- 文档变更核对事实、链接和差异；界面变更检查实际页面与必要状态。
- 报告实际命令、结果、既存失败和未验证项。涉及真实服务、费用或生产数据时先确认范围。

应用 CI 应使用测试资源和最小权限。需要合并门禁时另行配置远端保护，工作流文件本身不等于门禁。
