// Movement for vertical videos: easing curves, word-by-word captions, layout switch and slow replay.
// All times are in seconds, so the same code works at 30 and 60 fps.
import React from "react";
import {
  AbsoluteFill,
  Easing,
  Freeze,
  OffthreadVideo,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

// Enters fast and brakes. Nothing on screen moves at constant speed.
export const BRAKE = Easing.bezier(0.16, 1, 0.3, 1);
// Same idea, a little softer: for one caption word, whose move would otherwise be over before it is seen.
export const SOFT_BRAKE = Easing.bezier(0.16, 0.8, 0.3, 1);
// Leaves and arrives smoothly: for zooms and exits.
export const SMOOTH = Easing.bezier(0.65, 0, 0.35, 1);

export const ease = (t: number, start: number, duration: number, from = 0, to = 1, easing = BRAKE): number =>
  interpolate(t, [start, start + duration], [from, to], {
    easing,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

// Directional motion blur (x and y are independent), gone as soon as the element stops.
export const MotionBlur: React.FC<{ id: string; x?: number; y?: number }> = ({ id, x = 0, y = 0 }) => (
  <svg width={0} height={0} style={{ position: "absolute" }}>
    <filter id={id} x="-30%" y="-60%" width="160%" height="220%">
      <feGaussianBlur stdDeviation={`${x.toFixed(2)} ${y.toFixed(2)}`} />
    </filter>
  </svg>
);

// 180-degree shutter: the trail is half of what the element travels in one frame.
const trail = (position: (t: number) => number, t: number, fps: number, max = 40): number =>
  Math.min(max, Math.abs(position(t) - position(t - 1 / fps)) * 0.145);

export type Word = { text: string; start: number };
// centerY: only for a layout whose caption does not sit at the default height.
export type CaptionPage = { start: number; end: number; lines: Word[][]; centerY?: number };

export type WordCaptionsProps = {
  pages: CaptionPage[];
  centerY?: number;
  duration?: number;
  lead?: number;
  fontFamily?: string;
  fontSize?: number;
  maxWidth?: number;
  activeColor?: string;
};

// Each word appears when it is spoken and comes from behind: it grows in place, fast, and brakes at its
// final size. It never rises, drops or overshoots. The space of every word is reserved from the start of
// the page, so the line does not shift. A page must never cross a layout switch.
export const WordCaptions: React.FC<WordCaptionsProps> = ({
  pages,
  centerY = 1580,
  duration = 0.33,
  lead = 0.03,
  fontFamily = "Figtree, sans-serif",
  fontSize = 66,
  maxWidth = 680,
  activeColor = "#FCD200",
}) => {
  const { fps, width } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const page = pages.find((p) => t >= p.start && t < p.end);
  if (!page) return null;
  const active = page.lines.flat().filter((w) => w.start <= t + lead).length - 1;
  let count = 0;
  return (
    <div
      style={{
        position: "absolute",
        left: (width - maxWidth) / 2,
        width: maxWidth,
        top: page.centerY ?? centerY,
        transform: "translateY(-50%)",
        textAlign: "center",
        fontFamily,
        fontWeight: 900,
        fontSize,
        lineHeight: 1.05,
        letterSpacing: "-0.01em",
      }}
    >
      {page.lines.map((line, li) => (
        <div key={li} style={{ whiteSpace: "nowrap" }}>
          {line.map((word, wi) => {
            const i = count++;
            const k = ease(t, word.start - lead, duration, 0, 1, SOFT_BRAKE);
            const blur = (1 - k) * 5;
            const id = `caption-${Math.round(page.start * 1000)}-${i}`;
            return (
              <React.Fragment key={wi}>
                {wi > 0 ? " " : null}
                <span
                  style={{
                    display: "inline-block",
                    opacity: Math.min(1, k * 1.6),
                    transform: `scale(${0.5 + k * 0.5})`,
                    filter: blur > 0.15 ? `url(#${id})` : undefined,
                    color: i === active ? activeColor : "#FFFFFF",
                    WebkitTextStroke: "7px #000",
                    paintOrder: "stroke fill",
                    textShadow: "0 2px 0 #000",
                  }}
                >
                  {blur > 0.15 ? <MotionBlur id={id} x={blur} y={blur} /> : null}
                  {word.text}
                </span>
              </React.Fragment>
            );
          })}
        </div>
      ))}
    </div>
  );
};

export type LayoutSwitchProps = {
  base: string;
  cutFrame: number;
  to: "full" | "split";
  splitY: number;
  duration?: number;
  overlay?: React.ReactNode;
};

// Split screen <-> full camera. The base video keeps its hard cut on the same frame: this is only a layer
// over the first 0.4 s of the new scene, so the length, the voice and the lip sync do not change.
// overlay: an element that sits across the divider (a logo). Keep it out of the base video and draw it here
// during the switch, so it travels whole with the lower panel instead of being cut in half.
export const LayoutSwitch: React.FC<LayoutSwitchProps> = ({
  base,
  cutFrame,
  to,
  splitY,
  duration = 0.4,
  overlay,
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  if (frame < cutFrame || frame >= cutFrame + Math.round(duration * fps)) return null;
  const t = (frame - cutFrame + 1) / fps;
  const panelHeight = height - splitY;
  const position = (x: number) =>
    to === "full" ? ease(x, 0, duration, 0, panelHeight) : ease(x, 0, duration, panelHeight, 0);
  const y = position(t);
  const fade = ease(t, 0, duration * 0.4, 1, 0);
  const id = `switch-${cutFrame}`;
  const video = <OffthreadVideo muted src={staticFile(base)} style={{ width, height }} />;
  const before = <Freeze frame={cutFrame - 1}>{video}</Freeze>;
  const moving = { transform: `translateY(${y}px)`, filter: `url(#${id})` };
  const panel = (content: React.ReactNode) => (
    <div style={{ position: "absolute", top: splitY, left: 0, width, height: panelHeight, overflow: "hidden", ...moving }}>
      <div style={{ position: "absolute", top: -splitY }}>{content}</div>
    </div>
  );
  const upperFade = (
    <AbsoluteFill style={{ opacity: fade, clipPath: `inset(0 0 ${panelHeight}px 0)` }}>{before}</AbsoluteFill>
  );
  return (
    <AbsoluteFill>
      <MotionBlur id={id} y={trail(position, t, fps)} />
      {to === "split" ? (
        <AbsoluteFill style={{ clipPath: `inset(${splitY}px 0 0 0)` }}>{before}</AbsoluteFill>
      ) : null}
      {upperFade}
      {panel(to === "full" ? before : video)}
      {overlay ? <AbsoluteFill style={moving}>{overlay}</AbsoluteFill> : null}
    </AbsoluteFill>
  );
};

export type SlowReplayProps = {
  src: string;
  from: number;
  frames: number;
  top: number;
  duration?: number;
};

// Slow replay of the main moment, only in the lower panel: camera and voice go on live above it.
// src is already slowed down (setpts=2*PTS from a 60 fps recording). It slides in and out sideways.
export const SlowReplay: React.FC<SlowReplayProps> = ({ src, from, frames, top, duration = 0.35 }) => {
  const frame = useCurrentFrame() - from;
  const { fps, width, height } = useVideoConfig();
  if (frame < 0 || frame >= frames) return null;
  const t = (frame + 1) / fps;
  const end = frames / fps;
  const position = (x: number) =>
    ease(x, 0, duration, width, 0) + ease(x, end - duration, duration, 0, -width, SMOOTH);
  const blur = trail(position, t, fps);
  const id = `replay-${from}`;
  return (
    <AbsoluteFill style={{ clipPath: `inset(${top}px 0 0 0)` }}>
      <MotionBlur id={id} x={blur} />
      <AbsoluteFill
        style={{ transform: `translateX(${position(t)}px)`, filter: blur > 0.2 ? `url(#${id})` : undefined }}
      >
        <Sequence from={from} layout="none">
          <OffthreadVideo muted src={staticFile(src)} style={{ width, height }} />
        </Sequence>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
