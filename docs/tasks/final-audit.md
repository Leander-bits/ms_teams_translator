# Task: Final workflow audit and English migration

Status: Core workflow verified. The selected Windows desktop shortcut is configured and tested.

## Goal and acceptance

- [x] Compare the implemented workflow with the original requirements and previous real Teams results.
- [x] Restore the caption window on meeting join, including when recording was armed manually. Check pause, resume, and archive behavior.
- [x] Provide detailed first-run instructions and translate all maintained text into English. Preserve the Chinese prompt blocks in `docs/PROMPTS.md` and Chinese caption translations.
- [x] Compare ways to launch the tool around a meeting and verify the selected shortcut.

## Plan and authorization

| Part | Acceptance | Status | Findings or blockers |
| --- | --- | --- | --- |
| Audit | Review the workflow and current checks. | Complete | The initial 13 local tests passed. The window stayed minimized after a manual start, and empty caption intervals could skip segment numbers. |
| Fix and verify | Exercise the normal entry points and checked workflows. | Complete | Two regression tests passed. A real Teams meeting verified restore, activation, pause, resume, and automatic save. |
| English and first-run guide | English maintained text, one bilingual prompt file, and runnable setup and recovery steps. | Complete | Clean dependency install and both offline language paths passed. A full fresh download of the published model was blocked by a connection reset. |
| Launch choices | Compare launch methods and check the selected entry point. | Complete | The user chose a Windows desktop shortcut. It runs the project virtual environment's `pythonw.exe` with `teams_captions.py --desktop`. See [shortcut setup](../DEVELOPMENT.md#windows-desktop-shortcut). |

## Verification and handoff

| Check | Input and observed result |
| --- | --- |
| Real Windows Teams workflow | Started the desktop entry point, selected **Start recording**, and minimized the companion before joining. Join restored it and enabled Teams captions. “The blue folder is ready.” appeared in segment 1. With captions off, “The closed window has no captions.” did not appear. Re-enabling captions captured “The red notebook is ready.” in segment 2. Leaving produced one UTF-8 TXT with **Start**, **End**, and three matched groups containing a speaker, original, and Chinese translation. |
| Terminal entry points | With no meeting open, `--once` and `--probe --once` both reported that they were waiting for a Teams meeting. [Earlier live terminal checks](teams-caption-cli.md) compared the text against Teams. |
| Windows desktop shortcut | Read back the saved shortcut target, arguments, and working directory. Opened the desktop link with `Start-Process` and observed a visible window titled **Teams Caption Translator**. Closed the test window normally. This check only exercised launch. |
| Fresh dependencies and local model | Installed `requirements-desktop.txt` in a new Python 3.13 virtual environment and ran `pip check`. English and German samples produced Chinese with Hub networking disabled and without PyTorch installed. The model importer rejected a wrong checksum and imported a test ZIP made from the verified model files. Running it again detected the completed model. |
| Published model download | An isolated attempt to download the pinned INT8 ZIP stalled before the first byte. An independent `curl.exe` range request reported `Connection was reset`, HTTP `000`, and zero bytes. A connection that can download the release is needed to recheck clean online setup. The temporary verification directories were removed. |
| Local regression and documentation | All 15 tests passed. `compileall`, `pip check`, the instruction sync check, and `git diff --check` passed. Checked maintained files and local Markdown links. The six English and Chinese prompt pairs are the only authored Han text. The previously ignored `tests/` directory stays outside Git. |

Multiple real speakers repeating identical speech, preview and lobby layouts, and long network interruptions remain separate checks. The earlier full upstream download ended before conversion. The optional conversion path was not repeated.
