# Roadmap

PipeCut grows in small releases. A part only enters the repository when it works and has tests;
until then it is listed here.

## 0.1.0 (released)

- Bootstrap for Windows, macOS and Linux: project-folder installs, plan and licenses shown first,
  pinned versions, sha256 checked, `--dry-run`, `doctor`, `uninstall`.
- Quality gate (`pipecut_qc`): 12 measured checks + 4 human-judgment items, Markdown and JSON reports.
- Worked example with synthetic media (`examples/synthetic`).
- Agent rules (`CLAUDE.md`), license and policy documents, tests and CI on the three systems.

## 0.2.0 (in progress)

Already in the repository:

- **`motion` components** (`skills/motion`): word-by-word captions that come from behind, the split-screen/full-camera
  switch, the slow replay of the main moment, and the easing curves. Type-checked in CI, with a synthetic example.
- **Clip-reaction layout** (`docs/layouts/clip-reaction.md`) and its footer component.
- **`sfx` component** in the bootstrap: two CC0 transition sounds, pinned by sha256.

Still planned:

| Skill | Scope |
|---|---|
| `record-check` | Check a raw recording **before** editing: readable file, streams, duration, resolution, frame rate (including variable frame rate), audio present, peak and loudness range, long silences, clipping, black or frozen stretches. **Stops the work** when a source that should carry sound is silent (see "Lessons" below). Never modifies the recording. |
| `transcribe` | Local transcription with faster-whisper; word timings saved as JSON; models in `.pipecut/models`; CPU or GPU. Nothing is sent anywhere. |
| `select-moments` | Split the transcript into topic blocks; one topic per video; a written plan (start, end, what was left out and why) before any rendering. |
| `cut` | Cut on sentence boundaries, in silence, picture and sound from the same source segment, frame-aligned; never overwrite outputs. |
| `captions` | Build the caption pages from the word timings (the component that draws them is ready); boxes written to the metadata so the gate can check them. |
| `motion` | Titles and end cards; a HyperFrames version for people who cannot use Remotion; hashes pinned in the bootstrap. |
| `results` | Export only after the gate passes; versioned output folders; local, private log of what was produced and how it performed. |
| Templates | Complete split-screen and presenter templates, with neutral branding. |
| Dashboard | A local, read-only dashboard (overview and per-video screens) fed by an append-only event log. |

The components these skills need (faster-whisper, Remotion/HyperFrames, rembg with `isnet-general-use`, fonts...)
are already described in `manifest.lock.json` with status `planned`. Their hashes will be pinned when each skill ships;
until then the bootstrap only shows them in `--dry-run`.

## Lessons that shape 0.2

These came from real use and are already decided:

1. **Check the source before editing.** A screen recording can be captured without one of its audio sources
   (for example the sound of a video being reacted to). `record-check` must flag "picture moving, audio below
   -40 dB for more than 3 s, repeatedly, with sound only when the host speaks" and stop before any editing.
2. **Diagnose before correcting.** When a result sounds or looks wrong, compare the cut with the source,
   second by second, before changing the process. The source may already be the cause.
3. **Reaction videos ("react") have their own rules**, which will become gate checks:
   - audio goes out as recorded; the only treatment allowed is one final **linear** loudness normalisation
     (no noise reduction, gate, voice isolation, source separation, ducking or dynamic compression);
   - the reacted video is never sped up and runs continuously from its first frame;
   - its crop is anchored at the centre and only moves, by the minimum needed, when the subject is off-centre;
     the main subject is never cut (heads, a steering wheel...);
   - planned checks: audio level of the reacted video vs. the source in the same stretch (≤ 3 dB lower),
     subject complete in 5 sample frames, and ≥ 90 % of the reacted video's duration kept.
