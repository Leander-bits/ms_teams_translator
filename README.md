# Teams Live Caption Translator

Use the Windows Teams desktop client as the source of meeting captions. The Python companion window shows the speaker, original English or German caption, and an offline Chinese translation. It can start when a meeting is detected and save bilingual transcripts as local UTF-8 text files.

## First use

Follow the [first-run guide](docs/DEVELOPMENT.md#first-run-setup) to install Python dependencies, prepare the model, and verify the setup. The full guide includes prerequisites, two model setup paths, expected status messages, and troubleshooting.

After setup, double-click **Teams Caption Translator** on the Windows desktop. See [Windows desktop shortcut](docs/DEVELOPMENT.md#windows-desktop-shortcut) to create it on another machine or repair it after moving the repository. You can also open PowerShell in the repository and run this command.

```powershell
.\.venv\Scripts\python.exe teams_captions.py --desktop
```

1. Select **English** or **German** and a **Save folder**.
2. Join in the Windows Teams desktop client. Keep the Teams meeting window restored. The companion will open when it detects the meeting and try to enable live captions.
3. Select **Stop recording** or leave the meeting. Wait for **Saved** before closing the companion. The default save folder is `transcripts/` under this repository.

The companion runs directly from Python. See [launch options](docs/DEVELOPMENT.md#launch-options) for other ways to start it.

## Terminal mode

Use this mode for original captions and capture diagnostics. It needs only the packages in `requirements.txt`.

```powershell
.\.venv\Scripts\python.exe teams_captions.py
.\.venv\Scripts\python.exe teams_captions.py --probe --once
```

Turn on live captions manually in Teams for terminal mode. Press `Ctrl+C` to stop continuous reading. `--probe` includes a row number and speaker availability. `--once` reads a single snapshot.

## Project information

- [Requirements and scope](docs/PROJECT.md)
- [Architecture and acceptance checks](docs/ARCHITECTURE.md)
- [First-run setup, operation, and test results](docs/DEVELOPMENT.md)
- [English and Chinese prompts](docs/PROMPTS.md)
- [Task history](docs/tasks/final-audit.md)
- [Development rules](AGENTS.md), [GitHub guide](docs/GITHUB.md), and [design references](docs/REFERENCES.md)

User prompts can be in Chinese or English. Maintained files and interface labels use English. The single prompt guide contains both languages. Chinese is the translation output and is written to transcripts as UTF-8.

The project uses the [MIT license](LICENSE).
