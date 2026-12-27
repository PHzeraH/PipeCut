---
name: motion
description: Movement for vertical videos rendered with Remotion - easing that enters fast and brakes, word-by-word captions that come from behind, the split-screen/full-camera switch with sound, the slow replay of the main moment and the clip-reaction footer. Use when captions, transitions, replays or that layout are added to a cut.
---

# motion

Status: **components implemented** (0.2 in progress). They are React components for
[Remotion](https://www.remotion.dev): you compose them over an edited base video. Choosing the moment,
cutting and transcribing are not part of this skill yet (see `docs/roadmap.md`).

Principles: subtle, nothing flashy. No flash, spin, shake, glitch or strong zoom. Nothing moves at
constant speed: it enters fast and brakes.

## Install (inside this folder only)

Read the Remotion notice to the person first (`LICENCAS.md`): it is not open source, and companies with more
than 3 people need a Company License. After an explicit "yes", with Node.js 20 or newer:

```sh
cd skills/motion
npm ci --ignore-scripts --no-audit --no-fund    # exact versions and hashes from package-lock.json
npm run typecheck
```

On the first render, Remotion downloads its own headless Chrome into `node_modules`.
To undo, delete `skills/motion/node_modules`, `public` and `out` (the bootstrap's `uninstall` does not touch them).

The two sounds are optional. They are CC0 and pinned by sha256 in `manifest.lock.json`:

```sh
sh bootstrap.sh --with sfx        # Windows: .\bootstrap.ps1 --with sfx
```

They are saved in `.pipecut/models/sfx/`. Copy them to `skills/motion/public/sfx/` to use them in a render.

## Try it (synthetic media)

```sh
python skills/motion/example/make_media.py       # writes public/base.mp4 and public/slow.mp4 with ffmpeg
cd skills/motion && npm run example              # writes out/example.mp4, 9 s, no sound
```

With the sounds in `public/sfx/`: `npx remotion render example/index.tsx Example out/example.mp4 --props='{"sound":true}'`.

## Components

| Component | File | What it does |
|---|---|---|
| `ease`, `BRAKE`, `SOFT_BRAKE`, `SMOOTH` | `src/motion.tsx` | The curves. `BRAKE` for anything that enters, 0.25 to 0.45 s; `SMOOTH` for zooms and exits. |
| `MotionBlur` | `src/motion.tsx` | Blur along the direction of the movement; gone when the element stops. |
| `WordCaptions` | `src/motion.tsx` | Each word appears when it is spoken, growing from 50% to 100% in place, in 0.33 s. |
| `LayoutSwitch` | `src/motion.tsx` | Split screen to full camera and back, 0.4 s, as a layer over the new scene. |
| `SlowReplay` | `src/motion.tsx` | Repeats the main moment at 50% in the lower panel while camera and voice go on. |
| `SplitFooter` | `src/SplitFooter.tsx` | Footer of the [clip-reaction layout](../../docs/layouts/clip-reaction.md). |

## Rules

**Captions**
- One component and one entrance for every kind of video. The style comes from `captions` in the style guide.
- The caption stays at the default height (`centre_y_px`) in every layout. The only exception is
  `CaptionPage.centerY`, for a layout that says so, and the caption returns to the default on the frame of the cut.
- A page never crosses a layout switch: split it at the cut. No word appears before it is spoken. No sound.

**Layout switch**
- The base video keeps its hard cut on the same frame. The switch covers the first 0.4 s of the new scene, so
  the duration, the voice, the lip sync and a reacted video do not change.
- An element that sits across the divider (a logo, a footer) stays out of the base and goes in `overlay`, so it
  travels whole with the panel.

**Slow replay**
- Cuts only, never reactions. One per video, on the moment that gives the video its title, and only after that
  moment has been shown at normal speed.
- 1.5 to 2.5 s of the recording, 3 to 5 s on screen. Slow down the 60 fps recording (`setpts=2*PTS`), never a
  30 fps export.
- Only where the lower panel shows nothing else that matters.
- If the host plays the moment back in the recording itself, only its entrance and exit get the sideways move and
  the sounds; do not add a second replay.

**Sounds**
- Only on switches and replays: `whoosh-medium-soft` at volume 0.8, `swish-soft` at 0.6. Never on captions.
- Start = fastest moment of the move − sync point of the sound (0.229 s and 0.085 s). For `LayoutSwitch` the
  move is fastest about 0.1 s after the cut.
- About 12 dB below the voice. If one falls on an important word, drop the sound and keep the movement.
  Two switches less than 6 s apart: the second one is silent.
- The voice is never processed because of them. Final loudness stays at the style guide's target.

**Before delivery**
- Render one frame of each layout and compare it with the approved reference before the full render.
- Run `quality-gate` on the finished video, and look at each transition frame by frame.

## Limits

- Sounds were chosen by level and sync data and approved on one demo; check them by ear in every video.
- `SplitFooter` measures text when it renders: load Anton and Figtree (or your own fonts) before the first frame.
  The example uses fallback fonts.
- The bootstrap's `--with motion` is still a preview with unpinned hashes; use the `npm ci` command above.
