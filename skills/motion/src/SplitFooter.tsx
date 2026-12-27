// Footer for the "clip reaction" layout (camera on top, whole clip below, footer at the bottom).
// The numbers and the reasons are in docs/layouts/clip-reaction.md. Drawn for a 1080x1920 frame.
import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";

let context: CanvasRenderingContext2D | null = null;
// Text width in px. Load the fonts before rendering, or the measure uses the fallback font.
const textWidth = (text: string, weight: number, family: string, size: number): number => {
  context = context ?? document.createElement("canvas").getContext("2d");
  if (!context) return text.length * size * 0.6;
  context.font = `${weight} ${size}px ${family}`;
  return context.measureText(text).width;
};
const sizeForWidth = (text: string, weight: number, family: string, width: number): number =>
  (100 * width) / textWidth(text, weight, family, 100);

export type SplitFooterProps = {
  headline: [string, string];
  site: string;
  channel: string;
  // Platform logo in public/, from the platform's own brand page. Not included in this repository.
  icon?: { src: string; width: number; height: number };
  top?: number;
  headlineFont?: string;
  textFont?: string;
  background?: string;
  accent?: [string, string];
};

const LEFT = { x: 148, width: 356, baselines: [1465, 1540] as const };
const DIVIDER = { x: 538, width: 4, top: 1418, height: 122 };
const RIGHT = { x: 576, end: 1000, centerY: 1479, siteBaseline: 1467, channelBaseline: 1509 };
// Same gap for every platform; it must be at least the clear space each brand guide asks for.
const ICON_GAP = 24;

export const SplitFooter: React.FC<SplitFooterProps> = ({
  headline,
  site,
  channel,
  icon,
  top = 1370,
  headlineFont = "Anton, sans-serif",
  textFont = "Figtree, sans-serif",
  background = "linear-gradient(180deg, #000 0%, #000 48%, #12052A 64%, #32106E 80%, #5A1FBE 93%, #7A2FF0 100%)",
  accent = ["#C9A7FE", "#EBDDFF"],
}) => {
  const textX = RIGHT.x + (icon ? icon.width + ICON_GAP : 0);
  const channelSize = Math.min(38, sizeForWidth(channel, 900, textFont, RIGHT.end - textX));
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", top, left: 0, right: 0, bottom: 0, background }} />
      <svg width={1080} height={1920} style={{ position: "absolute" }}>
        <defs>
          <linearGradient id="footer-accent">
            <stop offset="0" stopColor={accent[0]} />
            <stop offset="1" stopColor={accent[1]} />
          </linearGradient>
        </defs>
        {headline.map((line, i) => (
          <text
            key={i}
            x={LEFT.x}
            y={LEFT.baselines[i]}
            fontFamily={headlineFont}
            fontSize={sizeForWidth(line, 400, headlineFont, LEFT.width)}
            fill={i === 0 ? "#FFFFFF" : "url(#footer-accent)"}
          >
            {line}
          </text>
        ))}
        <rect x={DIVIDER.x} y={DIVIDER.top} width={DIVIDER.width} height={DIVIDER.height} fill={accent[0]} />
        <text x={textX} y={RIGHT.siteBaseline} fontFamily={textFont} fontSize={27} letterSpacing={0.5} fill="#D9C4FF">
          {site}
        </text>
        <text
          x={textX}
          y={RIGHT.channelBaseline}
          fontFamily={textFont}
          fontWeight={900}
          fontSize={channelSize}
          fill="#FFFFFF"
        >
          {channel}
        </text>
      </svg>
      {icon ? (
        <Img
          src={staticFile(icon.src)}
          style={{
            position: "absolute",
            left: RIGHT.x,
            top: RIGHT.centerY - icon.height / 2,
            width: icon.width,
            height: icon.height,
          }}
        />
      ) : null}
    </AbsoluteFill>
  );
};
