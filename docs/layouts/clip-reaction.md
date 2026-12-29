# Layout: clip reaction

A host reacts to a clip that was playing in a browser. Camera on top, the **whole** clip below, and a fixed
footer that says what the series is and whose clip it is. Drawn for 1080x1920. Component: `SplitFooter` in
[`skills/motion`](../../skills/motion/SKILL.md).

## Frame

| Band | y | Content |
|---|---|---|
| Camera | 0–768 | as recorded: no zoom out, no reframing |
| Clip | 768–1370 | the whole frame of the clip at full width (16:9 is 1080x602 after rounding) |
| Footer | 1370–1920 | headline and channel between y 1418 and 1540; only the background below that |

## Crop

- Cut only what belongs to the browser and the site: tabs, address bar, menus, side and top bars, title, taskbar.
- Never cut the clip and never enlarge it to fill the lower half. Its webcam, chat and HUD appear whole.
- Measure the clip's box again in every recording; use one fixed box per clip.
- If the clip is not 16:9, keep its proportion, place it against the camera and centre it over the footer background.
- Player controls or a cursor over the clip are not erased: note them in the report.

## Footer

| Element | Position and style |
|---|---|
| Headline | x 148–504, two lines of the same width (356 px), Anton; baselines at y 1465 and 1540 |
| Divider | centre of the screen (x 538–542), y 1418–1540, the same for every channel |
| Platform logo | from x 576, centred at y 1479, solid, one colour |
| Site | 24 px after the logo, Figtree 400, 27 px, y 1467 |
| Channel | under the site, Figtree 900, up to 38 px, y 1509; shrinks to end before x 1000 |
| Background | black behind the text, accent colour only near the bottom edge |

- Leave 48 px of air between the clip and the headline. No line between them.
- The contrast is in the weight: site thin, channel heavy.
- Read the channel in the browser's address bar **before** cropping, letter by letter. If it cannot be read,
  ask the person. Never guess.
- With several clips in one video, only the channel changes, on the frame where the clip changes.

### Platform logos

Download them from the platform's own brand page; they are not in this repository. Do not redraw, outline,
stretch or recolour them outside the versions provided. Checked on 2026-12-27:

| Platform | Brand page | Minimum clear space at the sides |
|---|---|---|
| Twitch | https://brand.twitch.com | one third of the glyph's width |
| YouTube | https://brand.youtube/youtube-icon | the width of the triangle inside the icon (about 26% of its width) |

The same gap on every platform keeps the text from looking shifted from one video to the next. 24 px covers both
at these sizes (Twitch 58x68, YouTube 84x59). YouTube also asks for at least 100 px of height in digital use,
which this small, informative footer does not meet: decide it with the person.

## Caption, logo and switches

- Split screen: caption centred at y **1256**, over the lower part of the clip. Full camera: back to the default
  (y **1580**) on the frame of the cut. This is the only layout with an exception.
- A channel logo sits centred on the divider between camera and clip (y 768).
- Every switch uses `LayoutSwitch` with `splitY={768}`. Clip, footer and logo move together: pass the footer and the
  logo as `overlay`. The footer is always visible in split screen and leaves in full camera.
- Sound, speed and continuity of the reacted clip follow the reaction rules in [`CLAUDE.md`](../../CLAUDE.md).

## Safe area

The text ends at y 1540, 380 px above the bottom, and stays at least 80 px from the sides. Apps change their
interface: check the current overlay before reusing these numbers.
