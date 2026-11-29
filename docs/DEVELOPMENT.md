# Setup, operation, and verification

Run the PowerShell commands from the repository root. The supported target is the Windows Teams desktop client in the same Windows login session as this tool.

## First-run setup

### 1. Check the prerequisites

- Use Windows x64 and install the Microsoft Teams desktop client if it is missing. Sign in and check that you can join a small test meeting and use live captions. [Microsoft Teams download](https://www.microsoft.com/en-us/microsoft-teams/download-app)
- Install 64-bit Python 3.13 with pip and Tcl/Tk. Reopen PowerShell after installing Python so it finds the right executable. [Python for Windows](https://www.python.org/downloads/windows/)
- Install the Microsoft Visual C++ x64 Redistributable if it is missing. CTranslate2 uses this runtime. [Microsoft runtime downloads](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/) · [CTranslate2 installation](https://opennmt.net/CTranslate2/installation.html)
- Have internet access for the first package installation and model download. Allow several GB for the Python environment, downloads, model, and temporary conversion files. Meeting translation then reads the model from disk.

Get a local copy of the project. If the source is already on your computer, open that folder. Otherwise, download and extract the repository ZIP, or clone it with Git. Replace the placeholder with the repository's clone URL if you use Git.

```powershell
git clone 'REPLACE_WITH_REPOSITORY_URL' ms_teams_translator
```

Open PowerShell in the project folder or use `Set-Location` with its actual path. Check that you can see the entry script and that Python can load Tcl/Tk.

```powershell
Set-Location -LiteralPath 'C:\path\to\ms_teams_translator'
Test-Path -LiteralPath '.\teams_captions.py'
python --version
python -c "import platform, tkinter; print(platform.machine()); print(tkinter.Tcl().eval('info patchlevel'))"
```

Look for `True`, Python `3.13.x`, `AMD64`, and a Tcl version. If `python` selects another installation, use the full path to the 64-bit Python 3.13 executable for the next step. A missing `tkinter` module means you need a Python installation with Tcl/Tk.

### 2. Create the project environment

Run these commands once. Use the existing `.venv` if this project already has one with the correct Python version.

```powershell
python -m venv .venv
$python = (Resolve-Path -LiteralPath '.\.venv\Scripts\python.exe').Path
& $python --version
& $python -m pip install -r requirements-desktop.txt
& $python -m pip check
```

Using the environment's Python directly also works when script activation is disabled. In a new PowerShell tab, set `$python` again from the repository root, or use `.\.venv\Scripts\python.exe` directly.

| Package | When to install | Purpose |
| --- | --- | --- |
| `comtypes==1.5.0` | Both modes | Read the Teams meeting window through Windows UI Automation. |
| `ctranslate2==4.9.1` | Companion | Run the INT8 model on the CPU. |
| `transformers==4.57.6` and `sentencepiece==0.2.3` | Companion | Read the M2M100 tokenizer and encode and decode captions. |
| `torch==2.11.0+cpu` | Upstream checkpoint conversion only | Read the original PyTorch weights for the converter. |

`requirements-desktop.txt` includes the base requirements. For terminal-only use, install `requirements.txt` in place of the companion requirements and continue to [terminal mode](#terminal-mode).

### 3. Prepare the translation model

The runtime reads `.local/models/m2m100_418m-int8/`. If this repository already has a prepared model there, run the model check in step 4. For an empty setup, choose one of these two paths.

**Path A: Import the verified INT8 archive**

1. Download `tabview-m2m100-418m-ct2-int8-v1.zip` from the pinned [converted model release](https://huggingface.co/huvle-m-biz/tabview-m2m100-418m-ct2-int8/blob/0ac39f7596b11ad4be0cf1d27bc8f5ffe34a9457/tabview-m2m100-418m-ct2-int8-v1.zip). It is about 493 MB. The publisher records the original M2M100 revision `55c2e61b` and its INT8 conversion. [Release manifest](https://huggingface.co/huvle-m-biz/tabview-m2m100-418m-ct2-int8/blob/0ac39f7596b11ad4be0cf1d27bc8f5ffe34a9457/manifest.json)
2. Use the downloaded ZIP path. The command below assumes it is in Downloads. Check that the SHA-256 is `b22f95d9cb3a68a8b28b9425121ba07571ea02e993cf5d088bf69048038e9fe9`.
3. Run the import. It checks the same hash, extracts the required files, obtains the remaining tokenizer files from the pinned upstream model, and moves the completed model into place.

```powershell
$zip = Join-Path $env:USERPROFILE 'Downloads\tabview-m2m100-418m-ct2-int8-v1.zip'
Get-FileHash -LiteralPath $zip -Algorithm SHA256
& $python scripts/prepare_translation_model.py --converted-archive $zip
```

**Path B: Convert the original weights locally**

Run the commands below to install CPU PyTorch, download the roughly 1.94 GB official checkpoint, verify its hash, and convert it to INT8. [M2M100 upstream files](https://huggingface.co/facebook/m2m100_418M/tree/main) · [PyTorch CPU wheels](https://download.pytorch.org/whl/cpu/torch/)

```powershell
& $python -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.11.0+cpu'
& $python scripts/prepare_translation_model.py
```

Expect `Local model prepared` or `Local model already prepared`. If a download breaks, retry with a stable connection or use the archive path. If the script reports an incomplete model folder, move that folder aside before running setup again. Keep any working copy until the model check succeeds.

### 4. Check the model and start

This command sends two sample strings to the local model. Expect two lines of Chinese output. Both describe a meeting or appointment starting at nine.

```powershell
& $python -c "from translation import LocalTranslator; t=LocalTranslator(); print(t.translate('The meeting starts at nine.', 'en')); print(t.translate('Der Termin beginnt um neun Uhr.', 'de'))"
& $python teams_captions.py --desktop
```

The app shows **Local model ready** when loading finishes. The path to the model and the CPU mode are set in the project. For an explicit offline check, set `$env:HF_HUB_OFFLINE = '1'` before the model command. Use a separate PowerShell tab for downloads.

## Use the companion during a meeting

1. Start the companion before the meeting. Select **English** or **German** and use **Choose folder** if you want a different save location. The default is `transcripts/` under the repository. Match the spoken language setting in Teams to the actual speech. The companion language setting controls translation for future captions.
2. Minimize the companion if you want it out of the way. On join, the companion restores and starts recording. It attempts to turn on Teams live captions if they are off. If it shows an activation error, open the Teams meeting caption controls and turn on live captions there. Keep the Teams window restored and use its in-meeting caption pane. [Use live captions in Teams](https://support.microsoft.com/en-us/teams/meetings/use-live-captions-in-microsoft-teams-meetings)
3. The right panel shows speaker, original, and Chinese translation under the same row. **Start recording** can arm the recorder before the meeting or restart it after a manual stop. You can change the save folder during recording.
4. To test a pause, say a distinct first phrase, hide Teams live captions, say another phrase, then re-enable live captions and say a new phrase. The recording status should change to **Paused · Captions are off** and return to **Recording**. The first new caption after the pause starts the next segment.
5. Select **Stop recording** or leave the meeting. Wait briefly for the app to confirm that the window is gone and finish current translations. **Saved** shows the filename. Open the selected folder and read the TXT in a UTF-8 editor. It has **Start**, **End**, one or more **Segment** headings, and a speaker, original, and translation for each row.

For everyday use, double-click the [Windows desktop shortcut](#windows-desktop-shortcut). To launch from PowerShell or see startup errors, run this command from the repository root.

```powershell
.\.venv\Scripts\python.exe teams_captions.py --desktop
```

## Terminal mode

Open PowerShell at the repository root. On a first terminal-only setup, create the environment from [step 2](#2-create-the-project-environment) and install the base requirements. Then, in a test meeting, open Teams live captions manually.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe teams_captions.py
.\.venv\Scripts\python.exe teams_captions.py --probe
.\.venv\Scripts\python.exe teams_captions.py --probe --once
```

Use one of the last three commands at a time. The terminal prints original captions to stdout. Revisions include `[update <number>]`. State messages go to stderr. `--probe` adds the row number and speaker availability. `--once` takes a snapshot. Press `Ctrl+C` to stop continuous capture. Open the Teams caption menu to expose the state control if state detection is unknown.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `python` or pip cannot be found | Reopen PowerShell after installing Python. Check `python --version`. Use the full path to Python 3.13 to create the environment. |
| A package cannot load a DLL | Check that the environment uses x64 Python and that the Visual C++ x64 Redistributable is installed. Run `pip check` through the environment's Python. |
| The model is missing or loading fails | Confirm that the chosen model setup finished. Check for `model.bin`, `config.json`, `shared_vocabulary.json`, and tokenizer files in the model folder. Close and reopen the companion after preparing the model. |
| The app is waiting for captions | Restore the Teams meeting window and check that you joined the meeting. Turn on Teams live captions manually if needed. Check the spoken language settings in Teams and the source language in the companion. |
| More than one meeting is open | Keep one active Teams meeting window for the reader. |
| The original appears before the translation | The model fills the translation after capture. Check **Local model ready** and wait for **Saved** after stopping. A failed translation keeps the original and shows **[Translation unavailable]**. |
| The file did not save | Check the selected folder, free space, and permissions. Choose a writable folder and select **Retry save**. A recording with no captions produces no TXT. |
| A folder or model appears to be missing in Git | Git ignores `.venv/`, `.local/`, and the default `transcripts/` folder. Set up a new environment and model per checkout. |

## Launch options

The Windows desktop shortcut is the selected everyday launch method. PowerShell remains available for diagnostics.

| Option | What you would do during a meeting | Setup and trade-off |
| --- | --- | --- |
| PowerShell on demand | Run the existing command and return to Teams. | Uses the current repo and environment. Useful for occasional use and diagnostics. |
| Windows desktop shortcut | Double-click **Teams Caption Translator** before a meeting. The companion can wait minimized and restore on join. | The shortcut uses the project virtual environment and opens the companion without a console window. See [setup and repair](#windows-desktop-shortcut). |
| VS Code task | Run a named task from the open workspace. | A workspace task can use the project environment. Best when VS Code is already open. [VS Code tasks](https://code.visualstudio.com/docs/debugtest/tasks) |
| Start at Windows sign-in | Sign in once and let the companion wait for meetings. | Needs a per-user Startup shortcut and approval before changing Windows startup behavior. The companion process stays active while waiting. [Windows startup apps](https://support.microsoft.com/en-gb/windows/experience/startup-boot/configure-startup-applications-in-windows) |
| Teams meeting side panel | Open a custom tab from the meeting toolbar. | A separate integration needs a Teams app manifest, an HTTPS web tab, and tenant permission. A caption source still needs to be designed for that path. [Teams meeting tabs](https://learn.microsoft.com/en-us/microsoftteams/platform/apps-in-teams-meetings/create-apps-for-teams-meetings) · [Teams meeting app roles](https://learn.microsoft.com/en-us/microsoftteams/platform/apps-in-teams-meetings/teams-apps-in-meetings) |

### Windows desktop shortcut

On the configured machine, double-click **Teams Caption Translator** on the Windows desktop. The companion window opens so you can select the source language and save folder before minimizing it. Use the PowerShell command above if the shortcut opens no window and you need to see the error.

To create the shortcut on another Windows machine, first finish [first-run setup](#first-run-setup). Then follow these steps.

1. Right-click an empty area of the desktop and select **New > Shortcut**.
2. In the location field, enter this line. Replace both example paths with the actual repository path and leave both sets of quotes in place.

   ```text
   "C:\path\to\ms_teams_translator\.venv\Scripts\pythonw.exe" "C:\path\to\ms_teams_translator\teams_captions.py" --desktop
   ```

3. Name the shortcut **Teams Caption Translator**. Open its **Properties** and set **Start in** to the absolute repository directory.
4. Double-click the shortcut and check that the companion window opens. If you move the repository, recreate its virtual environment if needed and update both paths in **Target** and the directory in **Start in**. [Microsoft shortcut fields](https://learn.microsoft.com/en-us/troubleshoot/windows-client/admin-development/create-desktop-shortcut-with-wsh)

## Verification results

### Desktop workflow

| Scenario | Observed result |
| --- | --- |
| Installed model and CPU | The Windows companion ran the verified INT8 M2M100 payload. The publisher identifies the upstream revision as `55c2e61b`. Its archive hash and runtime files were checked. The original checkpoint download previously lost its connection before conversion. |
| Clean-download check | The ZIP importer passed with a test archive of the previously verified model files in a clean environment. A fresh download of the published ZIP from this machine was reset before any bytes arrived, so a complete online setup from scratch could not be repeated. |
| Offline English and German | In a fresh environment installed from `requirements-desktop.txt`, the model translated English and German while Hub networking was disabled. “The meeting starts at nine.” and “Der Termin beginnt um neun Uhr.” produced Chinese lines describing a meeting and an appointment at 9. An earlier sample took about 5.25 seconds to load the model and 0.35 and 0.21 seconds for two short inferences on this machine. |
| Desktop settings, manual control, save | A local fixture with the real model checked language selection and bilingual placement in the Tkinter window. A real test with already-on captions entered recording, translated one row, and saved matching original and translation on manual stop. |
| Real auto-enable and leave | One real test started with captions off and captured 11 translated rows after automatic activation. A separate real leave test wrote a TXT that matched six speaker, original, and translation groups. The first observer ended early. On retry, PowerShell mangled Chinese title literals in the test command. The title was checked separately in the archive test. |
| Final real workflow after the window and resume fixes | Starting with the app manually armed and minimized, join restored the window and enabled captions. “The blue folder is ready.” appeared in segment 1. “The red notebook is ready.” appeared in segment 2. The phrase with “closed window” did not appear. Leaving created a single TXT with English timestamp and segment headings and three matched bilingual rows. |
| Remaining coverage | Multiple real speakers repeating an identical line, Teams preview and lobby layouts, and long network interruptions remain separate checks. |

### Terminal history

- Both terminal entry points matched 19 original rows in a real meeting, including 15 outside the visible caption viewport. Probe mode reported a speaker on each of the 19 rows.
- After reopening live captions, both entry points matched four current rows. Probe mode included `[2; speaker available] The test is ready.`. An earlier continuous terminal-only test saw no new toggle or second identical utterance during 200 seconds.
- With a local Windows WPF fixture, the state went off, on, off, and on. Silence kept the state on. A revision kept its row number, identical independent utterances used different numbers, and scrolling did not output an old row again.

The WPF fixture's terminal output was:

```text
Please move the review
[update 1] Please move the review to Friday.
Please move the review to Friday.
The next test begins now.
```

### Development checks

In a workspace with the local test files, run the commands below. The project keeps its local test directory out of Git. A clean checkout can use the model smoke check in [step 4](#4-check-the-model-and-start) and the meeting procedures above.

```powershell
& $python -m unittest discover -s tests -v
& $python -m compileall -q teams_captions.py desktop.py meeting_session.py translation.py archive.py scripts tests
& $python -m pip check
git diff --check
```

The first terminal run passed 10 tests. Adding the companion brought the local suite to 13. The new tests check restoration after a manual start and prevent empty intervals from skipping segment numbers. See the [audit record](tasks/final-audit.md) for this round's test count and separate fresh-environment checks.

### Earlier Windows preflight

The earlier preflight found Python 3.13.2 x64, Tcl 8.6.14, and the installed Visual C++ x64 runtime. `Get-Process -Name 'ms-teams','Teams' -ErrorAction SilentlyContinue` found two Teams processes, one with a main window. `Get-AppxPackage -Name MSTeams` reported Teams `26304.1207.5384.858`. UIA found 139 nodes in the main window and each exposed a runtime ID. Later meeting checks establish the actual caption results.

## Shared rule maintenance

`AGENTS.md` is the shared rule source. The generator uses Python 3.11 or later and its standard library. If the shared rules change, run both commands. Run only the second command for a read-only consistency check. Ordinary feature and documentation changes can leave the generated copy alone.

```powershell
python scripts/sync_instructions.py
python scripts/sync_instructions.py --check
```

The workflow at `.github/workflows/template-checks.yml` checks rule consistency. It does not run the application. Use local or explicitly approved test data and environments for feature checks. Report actual commands, outcomes, and anything skipped. Add or verify remote merge rules separately when authorized.
