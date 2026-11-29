# Task: Teams live caption terminal reader

Real meeting capture, scrolling, and capture after reopening were checked. Capturing multiple speakers with independent, identical phrases in the terminal remains a separate real-meeting check.

## Goal and acceptance

- Support the Windows Teams desktop client. The user turns on captions manually. The terminal continuously shows the original.
- [x] Read live captions from a real meeting and compare both entry points with a Teams snapshot.
- [x] Capture text again after the user reopens Teams live captions.
- [ ] In the same terminal process, check on, off, reopen, silence, and continuous text in a real meeting.
- [ ] Check multiple real speakers and independent repeated phrases. Local tests cover ordering, revisions, repeats, and scrolling.
- [x] Run relevant checks and update the documentation.

## Plan and authorization

| Part | Acceptance | Status | Result or blocker |
| --- | --- | --- | --- |
| Baseline and setup | Inspect the workspace and connect to UIA through `comtypes`. | Complete | Python 3.13.2 x64, `comtypes 1.5.0`, and the same Windows login session as Teams. UIA could read the desktop root. |
| Feasibility | Check caption state, silence, and continuous text. | Complete for observed cases | On, silence, and text after reopen worked. The terminal-only 200-second run saw no fresh off-to-on transition. The later [desktop audit](final-audit.md) exercised the same reader through a full transition. |
| Terminal implementation | Handle revisions, repeats, scrolling, and read errors. | Complete | Adapted the real meeting toolbar and compact caption messages. The initial 10 local tests passed. |
| Delivery verification | Run both entry points and update the docs. | Complete for observed cases | Both matched the same four rows after reopen. The specified sentence appeared once during that test. Multiple real speakers and independent repeats were not exercised. |

The user approved the named local dependencies, local development, and tests. The terminal uses `comtypes`.

## Verification and handoff

| Check | Actual result |
| --- | --- |
| `teams_captions.py` and `teams_captions.py --probe`, including `--once` | Initial preflight found the main Teams window minimized. After joining a real meeting, both entry points captured live text. A stable snapshot had 19 distinct row IDs. Probe mode found speaker data on each row. |
| User reopens Teams live captions | Both entry points reported on and matched four caption rows. Probe mode printed `[2; speaker available] The test is ready.`. |
| Local Windows WPF test window | Both entry points read the fixture through UIA. Hidden caption nodes stayed in the tree, so the code uses visibility to distinguish off from silence. The test revised a sentence, said it again as a new row, scrolled, and toggled captions. The revision kept its row number. The independent repeat got a new row number. Reopen captured `The next test begins now.`. |
| Tests, compilation, and dependencies | 10 tests, `compileall`, and `pip check` passed at the time. |

The Computer Use accessibility tree for the live meeting window was empty during the earlier terminal test. The user handled the caption controls. See [verification results](../DEVELOPMENT.md#verification-results).
