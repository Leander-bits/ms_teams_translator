# Structure and design decisions

The supported target is the Windows Teams desktop client. The command-line and desktop entry points share a Windows UI Automation (UIA) reader. See the [development guide](DEVELOPMENT.md) for setup and verified results.

## Repository structure

- [AGENTS.md](../AGENTS.md) is the source for the generated Copilot rules. The sync script updates the copy, and CI compares the two.
- [PROJECT.md](PROJECT.md) defines the requirements. [DEVELOPMENT.md](DEVELOPMENT.md) records commands and checks. [PROMPTS.md](PROMPTS.md) provides one bilingual prompt guide.
- For complex tasks, use [TASK_TEMPLATE.md](TASK_TEMPLATE.md) to create a record in `docs/tasks/`.

## Application modules

| File | Responsibility |
| --- | --- |
| `teams_captions.py` | Entry point, Teams UIA adapter, snapshot parsing, raw caption stream, and terminal output. |
| `desktop.py` | Tkinter companion window, settings and status, worker coordination, and save orchestration. |
| `meeting_session.py` | Join, pause, resume, stop, leave, row versions, and archive boundaries. |
| `translation.py` | Offline M2M100 inference and the worker queue. |
| `archive.py` | UTF-8 text formatting, default folder, and atomic file writes. |
| `scripts/prepare_translation_model.py` | Verify and import the pinned INT8 archive or convert the pinned upstream checkpoint. |

The initial terminal reader remains a single module. The companion code is split by responsibility because capture, translation, interface state, and saving have different lifecycles. The entry point wires them together. UIA stays on the capture thread, Tkinter stays on the main thread, and the model stays on the translation thread. Workers pass ordinary Python data through queues.

## Source capture

`TeamsUia` finds top-level `TeamsWebView` windows and reads cached UIA properties. It looks for a meeting control, then identifies the live caption pane and its state. A recognized toolbar with captions hidden reports **off**. With captions on, the pane remains available through silence. The code preserves escaped names for Chinese Teams controls, along with English and German names.

The reader polls approximately every 200 milliseconds for an active window and discovers candidate windows approximately once per second while waiting. Inside a recognized caption pane, compact message rows expose speaker and original text in display order. The stream uses their UIA runtime IDs to handle revisions, repeated phrases, and retained rows that have scrolled out of view. [Microsoft UIA element discovery](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-obtainingelements) · [UIA caching](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-cachingforclients)

Teams layouts, language settings, and accessibility data can change. If UIA coverage becomes insufficient, evaluate whether OCR can meet text completeness and speaker requirements. The Microsoft Graph transcript flow provides a different source with different timing and permissions. [UIA providers](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-providersoverview) · [Graph meeting transcripts](https://learn.microsoft.com/en-us/microsoftteams/platform/graph-api/meeting-transcripts/overview-transcripts)

## Companion recording and translation

1. Start `teams_captions.py --desktop`. Select the source language and save folder. Press **Start recording** to arm recording manually, or wait for automatic detection.
2. A new meeting restores the companion even when recording was already armed. The recorder requests caption activation once when appropriate and checks the result. If activation fails, the UI tells the user how to turn captions on in Teams.
3. The original appears first. A worker loads the local M2M100 model and fills the Chinese translation below it. Pending jobs for the same row are coalesced. A late result for an older revision cannot replace the current result. [Microsoft UIA threading](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-threading) · [Tkinter threading](https://docs.python.org/3.13/library/tkinter.html#threading-model)
4. Turning captions off pauses capture. When they return, retained rows keep their identity. The first new row starts the next segment. A silent pause and resume adds no empty segment. A temporary read error or minimized Teams window keeps the recording open.
5. Stop from the companion or leave Teams. A loss of the meeting window for about two seconds ends the recording. The app waits for current translations, then saves the file. A manual stop suppresses automatic restart in that same meeting until the user starts again.
6. Write UTF-8 to a temporary file in the selected folder, then replace the final TXT with the completed content. Save errors keep the data in memory and make **Retry save** available. The default folder is relative to the repository. Source text, generated Chinese, and speaker values retain their characters.

The archive uses English headings and placeholders. It includes one local start and end timestamp, numbered segments, the speaker (or **Speaker unavailable**), the original, and its Chinese translation (or **[Translation unavailable]**).

## Local model and dependency choices

- `comtypes` connects to built-in Windows UIA through COM.
- Tkinter comes with the supported Windows Python installation and provides the local window.
- `ctranslate2` runs the `facebook/m2m100_418M` model on CPU in INT8. `transformers` and `sentencepiece` handle input and output tokens, with English or German as the source and Chinese as the target. All inference files come from a local folder. [M2M100 model card](https://huggingface.co/facebook/m2m100_418M) · [CTranslate2 model support](https://opennmt.net/CTranslate2/guides/transformers.html) · [Quantization](https://opennmt.net/CTranslate2/quantization.html)
- CPU PyTorch is required for optional conversion of the roughly 1.94 GB original checkpoint. Importing the pinned converted ZIP uses the checked upstream model revision and downloads the missing tokenizer files. The Windows Visual C++ x64 runtime supports CTranslate2. [CTranslate2 installation](https://opennmt.net/CTranslate2/installation.html) · [Original files](https://huggingface.co/facebook/m2m100_418M/tree/main)
- Optional tools for capture investigation include PowerShell and [Accessibility Insights](https://accessibilityinsights.io/docs/windows/getstarted/inspect/). Model files, virtual environments, and default transcripts stay out of Git.

## Verification coverage

| Workflow | Evidence |
| --- | --- |
| Terminal caption state, capture, and order | Real Teams output was matched against 19 source rows, including 15 outside the visible viewport. Reopen capture succeeded. Local tests cover silence, independent repeats, and revisions. Real multiparty repetition is still pending. |
| Automatic join and caption activation | A minimized, manually armed companion restored on real join. An initially disabled caption pane was activated and capture began. Teams preview and lobby layouts still lack independent real tests. |
| English and German to Chinese | The actual CPU INT8 model translated samples from both languages with Hub networking disabled. |
| Pause, resume, and leave-to-save | A real Teams test put the first phrase in segment 1 and the second in segment 2. The phrase spoken during the pause was absent. On leave, the app saved one TXT with three caption rows, all with Chinese translations. |
| Save failures, missed windows, and empty resume intervals | Local tests cover save retry, grace time, stale translation, and repeated silent caption toggles. |

See [verification results](DEVELOPMENT.md#verification-results) and the [final audit record](tasks/final-audit.md).
