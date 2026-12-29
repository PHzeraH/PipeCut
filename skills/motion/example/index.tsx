// Example with synthetic media: python skills/motion/example/make_media.py, then npm run example.
import React from "react";
import { AbsoluteFill, Audio, Composition, OffthreadVideo, Sequence, registerRoot, staticFile } from "remotion";
import { SplitFooter } from "../src/SplitFooter";
import { LayoutSwitch, SlowReplay, WordCaptions, type CaptionPage } from "../src/motion";

const SPLIT_Y = 768;
const CAPTION_OVER_CLIP = 1256;
// The two hard cuts of base.mp4, in frames (30 fps).
const TO_FULL = 120;
const TO_SPLIT = 210;
const SWITCH_FRAMES = 12; // 0.4 s

const word = (text: string, start: number) => ({ text, start });
const pages: CaptionPage[] = [
  {
    start: 0.2,
    end: 4,
    centerY: CAPTION_OVER_CLIP,
    lines: [
      [word("each", 0.3), word("word", 0.55)],
      [word("comes", 0.95), word("from", 1.2), word("behind", 1.4)],
    ],
  },
  { start: 4, end: 7, lines: [[word("back", 4.2), word("to", 4.45), word("default", 4.6)]] },
  { start: 7, end: 9, centerY: CAPTION_OVER_CLIP, lines: [[word("and", 7.3), word("up", 7.5), word("again", 7.7)]] },
];

// A sound starts at (fastest moment of the move) - (sync point of the sound). 0.229 s is the sync point of
// "whoosh-medium-soft"; the move is fastest about 0.1 s after the cut.
const Whoosh: React.FC<{ cut: number }> = ({ cut }) => (
  <Sequence from={Math.round(cut + (0.1 - 0.229) * 30)}>
    <Audio src={staticFile("sfx/whoosh-medium-soft.wav")} volume={0.8} />
  </Sequence>
);

const Example: React.FC<{ sound: boolean }> = ({ sound }) => {
  const footer = <SplitFooter headline={["BEST CLIPS", "OF THE YEAR"]} site="example.com/" channel="channel_name" />;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <OffthreadVideo muted src={staticFile("base.mp4")} />
      <SlowReplay src="slow.mp4" from={54} frames={54} top={SPLIT_Y} />
      {/* The footer is not in the base video: during a switch it travels with the panel, as its overlay. */}
      <Sequence durationInFrames={TO_FULL}>{footer}</Sequence>
      <Sequence from={TO_SPLIT + SWITCH_FRAMES}>{footer}</Sequence>
      <LayoutSwitch base="base.mp4" cutFrame={TO_FULL} to="full" splitY={SPLIT_Y} overlay={footer} />
      <LayoutSwitch base="base.mp4" cutFrame={TO_SPLIT} to="split" splitY={SPLIT_Y} overlay={footer} />
      <WordCaptions pages={pages} />
      {sound ? <Whoosh cut={TO_FULL} /> : null}
      {sound ? <Whoosh cut={TO_SPLIT} /> : null}
    </AbsoluteFill>
  );
};

registerRoot(() => (
  <Composition
    id="Example"
    component={Example}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={270}
    defaultProps={{ sound: false }}
  />
));
