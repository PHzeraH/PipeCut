# Examples

## `synthetic/`: from a raw recording to a checked vertical video

```powershell
# Windows, after the bootstrap
.\.venv\Scripts\python examples\synthetic\run_example.py
```
```sh
# macOS / Linux, after the bootstrap
.venv/bin/python examples/synthetic/run_example.py
```

What it does (about 1–3 minutes on a laptop CPU; nothing is downloaded):

| Step | Output (in `examples/synthetic/outputs/`, ignored by git) |
|---|---|
| 1. Generates a 150 s landscape "raw recording" (1920x1080): a moving test pattern and a tone that stands in for speech, at a low level, as a capture straight from a stream would be. | `raw_recording.mp4` |
| 2. **Before:** a naive vertical cut, cropping the centre only. | `before_naive_cut.mp4`, `before_frame.png` |
| 3. **After:** the same 100 s done right: scaled to 1080x1920, yuv420p, BT.709 tags, two-pass **linear** loudness normalisation to -14 LUFS (true peak ≤ -1 dBTP), and 1 s of picture after the last sound. | `after_pipecut.mp4`, `after_frame.png` |
| 4. Runs the quality gate on both. | `before_qc/report.md`, `after_qc/report.md` (+ `.json`) |

Expected result (the script exits with 0 only if both match):

```
BEFORE: FAIL (expected FAIL)   AFTER: PASS (expected PASS)
```

The *before* fails three checks: **format** (608x1080, yuv444p, no colour tags), **ending_breath**
(the sound runs to the last frame) and **loudness** (about -29 LUFS). The *after* passes every measured check;
the items that need metadata or a human look are reported as NOT_APPLICABLE with the reason.

The media is synthetic on purpose: no download, no third-party license, no recording of a real person.
