# Project goals and constraints

Both the terminal and the Python companion window are implemented. See the [verification results](DEVELOPMENT.md#verification-results) for observed behavior and any remaining coverage.

## Confirmed requirements

**Supported target: the Microsoft Teams desktop client on Windows.** Meeting participants can read the live original and its Chinese translation during the meeting and open a local record afterward. Teams live captions supply the source text.

| Stage | Expected behavior | Acceptance criteria |
| --- | --- | --- |
| Feasibility: caption state | Detect whether live captions are on from the terminal. | In a test meeting, turn captions on, off, and on again. Check that the terminal distinguishes the states. Silence with captions on should leave the state on. |
| Feasibility: source text | Read new captions as the meeting continues. | Say a few distinct test sentences. Compare the received text and order with Teams. Check state and text capture separately. |
| First version: terminal output | Continuously show the original captions produced by Teams while live captions are on. | Compare lines in order during a test with multiple speakers, short phrases, and older captions scrolling out of view. |
| Meeting detection and window recovery | The companion can wait minimized. On join, restore the window and turn on live captions if they are off. | Minimize the companion, join a test meeting, and check window restoration. Exercise captions starting on and off. |
| Recording controls | The left panel offers English or German, a save folder, manual start and stop, and a recording status. The right panel shows the speaker, Teams original, and Chinese on the next line. | Change the language and save folder and check that the settings apply. Restart manually in the same meeting after stopping. |
| Live translation | Translate English or German into Chinese on-device. Show the translation under the correct original with as little latency as practical. | Check English and German samples during use and verify inference with Hub networking disabled. Track capture and translation timing separately. |
| Pause and resume | Stop reading while Teams captions are off. Keep earlier captions and continue in a new segment once new captions arrive after re-enable. | Use different test phrases before, during, and after the pause. The archive keeps both enabled periods and omits the phrase said while captions were off. |
| Local archive | Save one TXT file per recording when it ends. Keep the speaker, original, translation, and recording start and end times. | Check order, first and last rows, segment boundaries, timestamp headings, and the marker for an unavailable speaker. |

The first version covered terminal capture. The companion window adds automatic meeting detection, translation, recording controls, and saving. The selected everyday launch method is a Windows desktop shortcut that runs the Python source. Packaging is deferred. See [Windows desktop shortcut](DEVELOPMENT.md#windows-desktop-shortcut) for setup and recovery.

Cloud translation may be considered if local model quality is insufficient. The current workflow uses an offline model.

## Open items

- Product name and supported Windows and Teams build ranges beyond the tested installation.
- Quantitative capture and translation latency targets, plus the required behavior when the Teams meeting itself is in the background or minimized.
- A choice between simplified and traditional Chinese output. Changing the source language affects later new captions.
- Archive retention and extended network reconnection behavior. The default save folder is `transcripts/` in the repository, and the user can choose another folder.

The repository and the tool's own text use English. User prompts can be Chinese or English. [PROMPTS.md](PROMPTS.md) keeps both languages. Caption text and Chinese translations retain their original characters.

[Architecture](ARCHITECTURE.md) records the design. [Development](DEVELOPMENT.md) records commands and results. Temporary authorization for one task stays within that task.
