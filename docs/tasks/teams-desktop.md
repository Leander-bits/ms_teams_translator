# Task: Teams bilingual companion window

The real Teams test covered automatic caption activation, recording, offline translation, and saving on leave.

## Goal and acceptance

- Automatic recording for the Windows Teams desktop client, with manual start and stop, and a visible recording state.
- English or German and save folder on the left. Speaker, original, and Chinese below it on the right.
- [x] Run English and German through the same offline model.
- [x] Read captions through the desktop entry point and check revisions, stopping, and both languages in a UTF-8 TXT.
- [x] Run the terminal tests and check the interface and real Teams workflow.
- [x] Start from a real meeting with captions off. Verify that the companion turns them on and starts recording.
- [x] Leave a real test meeting and check the automatically saved bilingual rows.

## Plan and authorization

| Part | Acceptance | Status | Result |
| --- | --- | --- | --- |
| Capture and model environment | Check the terminal baseline, approved model, and local dependencies. | Complete | The base checks and CPU INT8 support passed. The preconverted weights and official tokenizer were checked. |
| Session and archive | Match speakers, originals, and translations. Handle revisions, resume, exit, and save failures. | Complete | Session logic, the model worker, and the TXT writer were implemented. The local suite had 13 passing tests at this stage. |
| Desktop interface | Language, folder, manual control, recording state, and scrolling bilingual captions. | Complete | A synthetic caption fixture checked layout, automatic and manual recording, language and folder selection, and TXT output. |
| Integration and docs | Run the real model and desktop entry point, check output, and update the docs. | Complete | English and German inference, real auto-enable, manual save, and automatic save on leave passed. |

The user approved the Windows, Tkinter, CTranslate2, and local M2M100 plan. The project keeps dependencies in `.venv` and model data in `.local`.

## Verification and handoff

| Check | Environment and prerequisites | Actual result |
| --- | --- | --- |
| `teams_captions.py --desktop` recording | Windows Teams test meeting with captions already on and the local model present | The app entered recording, translated one real row, and saved the original and Chinese in the same TXT on stop. |
| Automated caption activation | The user hid captions in the real test meeting, then state was probed independently | The app entered recording after enabling captions. All 11 rows captured before leaving had translations. |
| Real leave after joining again | Normal desktop entry point. The user joined, spoke, and left. | The app enabled captions, stopped after leave, and wrote a TXT with six matching speaker, original, and translation groups. |
| Offline model and desktop fixture | Real model in a Tkinter window with synthetic English and German input | Each Chinese line matched its row. Folder selection, manual start and stop, and the saved structure passed. |
| Local checks | Project virtual environment | 13 tests, compilation, and dependency checks passed. |

The initial observer ended during the grace period after leave. A repeat verified actual auto-save. PowerShell replaced Chinese title literals in the test command with question marks. The archive test checked the titles separately. The [final audit](final-audit.md) later verified English headings and real pause/resume. See the [development guide](../DEVELOPMENT.md#verification-results) for setup, model sources, and results.
