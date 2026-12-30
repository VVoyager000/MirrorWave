import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { BrandTheme, FONT_STACK } from "../themes";
import { SubtitleLine } from "../types";

interface DualLayerSubtitleProps {
  subtitles: SubtitleLine[];
  theme: BrandTheme;
  fontSize?: number;
}

function renderHighlightedText(
  text: string,
  highlights: string[],
  highlightColor: string
): React.ReactNode {
  if (!highlights || highlights.length === 0) {
    return text;
  }
  const escaped = highlights
    .filter((h) => h.trim().length > 0)
    .sort((a, b) => b.length - a.length)
    .map((h) => h.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (escaped.length === 0) return text;

  const regex = new RegExp(`(${escaped.join("|")})`, "g");
  const parts = text.split(regex);
  return parts.map((part, idx) =>
    highlights.includes(part) ? (
      <span key={idx} style={{ color: highlightColor, fontWeight: 900 }}>
        {part}
      </span>
    ) : (
      <React.Fragment key={idx}>{part}</React.Fragment>
    )
  );
}

export const DualLayerSubtitle: React.FC<DualLayerSubtitleProps> = ({
  subtitles,
  theme,
  fontSize = 46,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowMs = (frame / fps) * 1000;

  const current = subtitles.find(
    (line) => nowMs >= line.start_ms && nowMs < line.end_ms
  );
  if (!current) return null;

  const adaptiveFontSize =
    current.text.length > 16
      ? Math.round(fontSize * 0.84)
      : current.text.length > 14
      ? Math.round(fontSize * 0.92)
      : fontSize;

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: FONT_STACK,
      }}
    >
      <div
        style={{
          background: theme.subtitleBarBg,
          color: theme.subtitleText,
          fontSize: adaptiveFontSize,
          fontWeight: 800,
          padding: "14px 34px",
          borderRadius: 16,
          letterSpacing: 1.5,
          lineHeight: 1.25,
          boxShadow: "0 10px 30px rgba(0, 0, 0, 0.45)",
          border: "1px solid rgba(255, 255, 255, 0.16)",
          maxWidth: "94%",
          textAlign: "center",
          whiteSpace: "nowrap",
        }}
      >
        {renderHighlightedText(
          current.text,
          current.highlight_terms || [],
          theme.highlightWord
        )}
      </div>
    </div>
  );
};
