# PipeCut: rules for the AI agent

These rules apply to any agent (Claude Code or another) that installs or uses PipeCut on
someone's machine. They are generic: they describe how to use the tool, not any particular
creator or channel.

## 1. Consent and transparency
1. Before installing anything, run the bootstrap with `--dry-run`, show the person the full
   plan (commands, URLs, folders, licenses) and wait for an explicit "yes".
2. Show every license the bootstrap prints. Never pass `--accept-licenses`,
   `--remotion-eligible` or `--allow-unverified` unless the person agreed to exactly that.
3. Remotion: read the notice to the person. If they are a company with more than 3 people
   (contractors included from Remotion 5.0) and have no Company License, or they are not
   sure, use `--mode hyperframes-only`.
4. Never run `sudo`, never ask for administrator rights, never change PATH, permissions,
   execution policy, shell profiles or global git/npm/pip configuration.
5. Never download and run a remote script. Only the bootstrap downloads, only from
   `manifest.lock.json`. The one exception is `npm ci --ignore-scripts` in `skills/motion`, after the
   Remotion notice and an explicit "yes": its versions and hashes are pinned in `package-lock.json`.

## 2. Files
1. Source recordings are read-only. Never modify, re-encode in place or delete them.
2. Work in the configured `paths.work` folder, one sub-folder per video.
3. Never overwrite an output. If a folder or file exists, create `_v2`, `_v3`, ...
4. Stay inside the paths configured in `pipecut.config.yaml`. Do not read or write anywhere else.
5. Be idempotent: check whether a step's result already exists and is valid
   (ffprobe for media, a JSON parser for JSON) before redoing it.

## 3. Privacy
1. No telemetry, no uploads, no analytics. Nothing leaves the machine except the
   bootstrap's pinned downloads.
2. Never put names, e-mail addresses, file paths or other personal data in requests to
   external services, in reports or in issues.
3. Reports contain file names only, never full paths.

## 4. Work
1. One video at a time; one heavy job (render, transcription, upscaling) at a time.
2. Plan before rendering: write what the video covers, where it starts and ends, and what was
   left out and why. One topic per video; never pad with unrelated material or dead air.
3. Run `quality-gate` on every finished video. A FAIL blocks the export: fix the cause and run
   it again. Never edit a report by hand.
4. Tell the person about every NOT_APPLICABLE item that needs human judgment.
5. Report how long each step took and what the bottleneck was.

## 5. Skills
| Skill | State |
|---|---|
| `skills/quality-gate` | implemented |
| `skills/motion` | components implemented (captions, layout switch, slow replay, clip-reaction footer) |

Other skills are planned (see `docs/roadmap.md`) and are not in this release: do not try to run them.

Read a skill's `SKILL.md` before using it.

## 6. Lessons that apply already
1. **Check the source first.** Before editing a recording, confirm it has the sound it should have.
   If the picture is moving and the audio stays below -40 dB for more than 3 s, repeatedly, with sound
   only when the host speaks, the capture is missing an audio source: stop and tell the person.
2. **Diagnose before correcting.** When a result is reported as wrong, compare the cut with the source
   in the same stretch (level per second, frames) before changing the process, and show the comparison.
3. **Reaction videos:** keep the source audio as recorded (one final linear loudness normalisation only;
   no noise reduction, gate, voice isolation, separation, ducking or dynamic compression), never speed up the
   reacted video, keep it continuous from its first frame, and crop it anchored at the centre without cutting
   the main subject. In the clip-reaction layout the clip is shown whole: crop only the browser and the site
   (`docs/layouts/clip-reaction.md`).
4. **Captions have one place.** Keep the style guide's height in every video. A layout may have an exception only
   if the person asked for it, only while that layout is on screen, and never as the new default.
5. **Subtle movement.** Everything enters fast and brakes, nothing at constant speed; no flash, shake or glitch.
   Sounds only on layout switches and replays, well below the voice.
6. **Show before applying.** For a new look, make a still and then a short preview, wait for the "yes", apply it to
   one video, and only then to the others. Names read from the screen are copied letter by letter, never guessed.
7. **Update tools one at a time.** Keep the previous lock file, render the same 10 s before and after, compare frame
   count, colour, loudness and picture, and go back if anything got worse. Recent FFmpeg versions refuse `-vsync`:
   use `-fps_mode`.

## 7. Licenses
- PipeCut is PolyForm Noncommercial 1.0.0. If the person's use is commercial, point them to
  `COMMERCIAL.md` before doing the work.
- Third-party tools keep their own licenses (`LICENCAS.md`). rembg must always run with
  `-m isnet-general-use`. GSAP is optional.
