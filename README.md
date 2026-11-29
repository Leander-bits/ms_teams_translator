# Teams 实时字幕翻译工具

简体中文 | [English](README.en.md)

## 介绍

**支持范围仅限 Windows 上的 Microsoft Teams 桌面版。** 可以在终端读取实时字幕，也可以在桌面窗口查看发言人、原文和本地生成的中文译文。桌面录制结束后将双语字幕保存为 TXT。

终端程序已在真实 Teams 测试会议中读取实时字幕。当前验收见 [开发说明](docs/DEVELOPMENT.md#本轮验证结果)，后续设计见 [架构文档](docs/ARCHITECTURE.md)。

## 运行双语桌面版

按[开发说明](docs/DEVELOPMENT.md#桌面版安装与启动)安装桌面依赖并准备一次离线模型。然后用以下命令启动。

```powershell
.\.venv\Scripts\python.exe teams_captions.py --desktop
```

在左侧选择英语或德语和保存目录。工具识别到会议后自动开始录制，并在右侧依次显示发言人、原文和中文。可以手动开始或停止，停止或退出会议后自动保存 TXT。默认目录为 `transcripts/`。

## 运行终端版

在项目根目录打开 PowerShell，使用 Python 3.13 执行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe teams_captions.py
```

进入 Teams 桌面测试会议，保持会议窗口可见并手动开启实时字幕。终端显示原文，按 `Ctrl+C` 结束。添加 `--probe` 可查看字幕编号和发言人字段是否可用。详细操作和当前验证结果见 [开发说明](docs/DEVELOPMENT.md)。

项目沿用 Codex 与 GitHub Copilot 共用的开发规则，覆盖代码组织、验证和授权边界。你用对话提出需求和确认方案，AI 维护代码及相关文档。

通用规则适用于不同技术栈；Python 项目额外遵循流程函数、禁止嵌套函数、`main()` 入口及按复杂度拆文件的约定。两种工具使用同一份核心规则，由脚本生成 Copilot 副本。

开始项目及后续改动，按 [分步提示词](docs/PROMPTS.md) 操作。上传与复用见 [GitHub 指南](docs/GITHUB.md)，设计依据见 [参考资料](docs/REFERENCES.md)。模板采用 [MIT 许可证](LICENSE)。规则是工作约定，不能替代客户端权限、沙箱和 CI。

## 结构

```text
.
├── AGENTS.md                         # 核心规则的唯一维护源
├── README.md / README.en.md          # 中文 / 英文介绍，链接切换
├── LICENSE                          # MIT
├── .editorconfig                    # 编码、缩进和换行
├── .gitattributes                   # Git 文本换行
├── .gitignore                       # 本地秘密和生成文件
├── .github/
│   ├── copilot-instructions.md      # AI 从 AGENTS.md 生成
│   ├── pull_request_template.md     # PR 目的、验证和风险
│   └── workflows/template-checks.yml # 检查两份规则一致
├── scripts/sync_instructions.py     # 改规则时由 AI 执行
└── docs/
    ├── PROMPTS.md                   # 新项目、测试、修复和迭代提示词
    ├── PROJECT.md                   # 项目目标、范围和约束
    ├── DEVELOPMENT.md               # 实际命令、环境和验证
    ├── ARCHITECTURE.md              # 入口、结构和重要决策
    ├── TASK_TEMPLATE.md             # 复杂任务记录模板
    ├── GITHUB.md                    # 上传与创建新项目
    └── REFERENCES.md                # 来源与设计取舍
```

`teams_captions.py` 是第一版入口，依赖见 `requirements.txt`，测试见 `tests/`。开发任务的执行与验证结果记录在 [任务文档](docs/tasks/teams-caption-cli.md)。
