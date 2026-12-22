# WordLens project context

WordLens projects word paths onto planar English or Arabic word searches. Both engines process images locally. The alphabet and a UTF-8 word list are inputs. Arabic uses 28 isolated basic letters in logical order. English uses A–Z. The original course implementation is Python, OpenCV and NumPy. Keep it available for evaluation alongside the independent Android port.

## Scope at revision 9d1b5b3

| Area | Available | Boundary |
|---|---|---|
| Desktop | Camera, stills, folder, video, capture, CSV, MP4, JSON | GUI needs a display. The camera requests 1280×720. |
| Mobile | Android 8+, local WebView, camera, sample/photo and list import, freeze, export, lab | No external video playback, recording or desktop numerical runner. |
| Vision | Framed 8–16 rows and columns, including rectangular geometry, four orientations | Automatic 5–20 coverage and frameless acquisition remain goals. |
| Search | Straight rays, tentative alternatives and exact free paths | Mobile guards DFS at 450,000 visits. Desktop enumerates all simple paths. |
| Diagnostics | Desktop geometry, points, timings, raw and annotated frames and JSON. Mobile offers 13 lab views and an inspector. | No full export of the actual intermediate stages, especially rejected candidates. |

The READMEs and AI logs are the available course guidance. The repository has an A4 test pack and two demonstration images. No separate assignment rubric, final course report, team contribution sheet, raw live captures or continuous physical camera recording was found among the 200 tracked files. The desktop guide calls for about ten real snapshots and a continuous 2–4 minute recording. Keep these separate from synthetic evidence. Review authorship and update the AI assistance record before submission.

## Evaluation principles

Protect all original datasets. Use truth exclusively for scoring or isolated search tests. Treat similarity as a ranking score. A tentative path never establishes an exact character read. Keep paired cases in the same split because only 32 layouts are distinct. Reserve unseen layouts and fonts for later validation.

See [architecture](ARCHITECTURE.md), [baseline](BASELINE_RESULTS.md) and [progress](PROGRESS.md).
