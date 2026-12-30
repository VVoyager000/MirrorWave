import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BrandTheme, FONT_STACK } from "../themes";
import { DualScreenScene } from "../types";

interface DynamicCardProps {
  scene: DualScreenScene;
  theme: BrandTheme;
  compact?: boolean;
}

export const DynamicCard: React.FC<DynamicCardProps> = ({
  scene,
  theme,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowMs = (frame / fps) * 1000;
  const localFrame = Math.max(0, frame - Math.round((scene.start_ms / 1000) * fps));

  const cardEnter = spring({
    frame: localFrame,
    fps,
    config: { damping: 16, stiffness: 120, mass: 0.7 },
  });
  const cardOpacity = interpolate(localFrame, [0, 10], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // 正在讲解的当前高亮锚点索引（最后一个已触发的 anchor_point）
  let activeIndex = -1;
  scene.anchor_points.forEach((pt, idx) => {
    if (nowMs >= pt.reveal_at_ms) {
      activeIndex = idx;
    }
  });

  const titleSize = compact ? 48 : 58;
  const anchorFontSize = compact ? 31 : 38;

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        borderRadius: 28,
        background: theme.cardBg,
        border: `2px solid ${theme.cardBorder}`,
        boxShadow: "0 24px 60px rgba(0, 0, 0, 0.55)",
        padding: compact ? "38px 36px" : "44px 48px",
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        fontFamily: FONT_STACK,
        opacity: cardOpacity,
        transform: `translateY(${interpolate(cardEnter, [0, 1], [22, 0])}px) scale(${interpolate(cardEnter, [0, 1], [0.985, 1])})`,
        overflow: "hidden",
        position: "relative",
      }}
    >
      {/* 顶部微光强调条 */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 5,
          background: `linear-gradient(90deg, ${theme.accentPrimary}, ${theme.accentSecondary})`,
        }}
      />

      {/* 顶部 Eyebrow + 超大主标题 */}
      <div>
        {scene.eyebrow ? (
          <div
            style={{
              fontSize: compact ? 20 : 22,
              fontWeight: 700,
              letterSpacing: 3,
              color: theme.accentSecondary,
              textTransform: "uppercase",
              marginBottom: 12,
            }}
          >
            {scene.eyebrow}
          </div>
        ) : null}

        <div
          style={{
            fontSize: titleSize,
            fontWeight: 800,
            color: theme.textPrimary,
            lineHeight: 1.2,
            letterSpacing: 1,
            marginBottom: compact ? 24 : 30,
          }}
        >
          {scene.main_title}
        </div>
      </div>

      {/* 核心内容区：按组件类型差异化布局（严禁 8 格蚂蚁字，硬限 <=4 大字锚点） */}
      {scene.component === "KineticQuoteCard" ? (
        <div
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            gap: 24,
          }}
        >
          {scene.anchor_points.slice(0, 4).map((pt, idx) => {
            const revealFrame = Math.round((pt.reveal_at_ms / 1000) * fps);
            const relFrame = frame - revealFrame;
            const revealed = relFrame >= 0;
            const isActive = idx === activeIndex;
            const prog = revealed
              ? spring({
                  frame: relFrame,
                  fps,
                  config: { damping: 14, stiffness: 130 },
                })
              : 0;

            return (
              <div
                key={idx}
                style={{
                  borderLeft: `6px solid ${isActive ? theme.accentSecondary : theme.accentPrimary}`,
                  padding: "16px 26px",
                  borderRadius: "0 16px 16px 0",
                  background: isActive
                    ? "rgba(168, 130, 255, 0.16)"
                    : "rgba(255, 255, 255, 0.04)",
                  opacity: revealed ? interpolate(prog, [0, 1], [0.2, 1]) : 0.18,
                  transform: `translateX(${interpolate(prog, [0, 1], [-18, 0])}px)`,
                }}
              >
                <div
                  style={{
                    fontSize: anchorFontSize,
                    fontWeight: isActive ? 800 : 600,
                    color: isActive ? "#FFFFFF" : theme.textSecondary,
                    lineHeight: 1.38,
                  }}
                >
                  {pt.label}
                </div>
              </div>
            );
          })}
        </div>
      ) : scene.component === "MetricCompareCard" ? (
        <div
          style={{
            flex: 1,
            display: "grid",
            gridTemplateColumns:
              scene.anchor_points.length <= 2 ? "1fr" : "1fr 1fr",
            gap: 20,
            alignContent: "center",
          }}
        >
          {scene.anchor_points.slice(0, 4).map((pt, idx) => {
            const revealFrame = Math.round((pt.reveal_at_ms / 1000) * fps);
            const relFrame = frame - revealFrame;
            const revealed = relFrame >= 0;
            const isActive = idx === activeIndex;
            const prog = revealed
              ? spring({
                  frame: relFrame,
                  fps,
                  config: { damping: 15, stiffness: 140 },
                })
              : 0;

            return (
              <div
                key={idx}
                style={{
                  background: isActive
                    ? "rgba(168, 130, 255, 0.18)"
                    : "rgba(255, 255, 255, 0.05)",
                  border: `2px solid ${isActive ? theme.accentPrimary : "rgba(255,255,255,0.08)"}`,
                  borderRadius: 20,
                  padding: "24px 26px",
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "center",
                  gap: 10,
                  opacity: revealed ? 1 : 0.34,
                  transform: `scale(${interpolate(prog, [0, 1], [0.92, 1])})`,
                }}
              >
                {pt.highlight_metric ? (
                  <div
                    style={{
                      fontSize: compact ? 44 : 54,
                      fontWeight: 900,
                      color: isActive ? theme.highlightWord : theme.accentPrimary,
                      lineHeight: 1.05,
                    }}
                  >
                    {pt.highlight_metric}
                  </div>
                ) : null}
                <div
                  style={{
                    fontSize: compact ? 28 : 34,
                    fontWeight: 700,
                    color: isActive ? "#FFFFFF" : theme.textSecondary,
                    lineHeight: 1.3,
                  }}
                >
                  {pt.label}
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        /* ProgressiveListCard & HeroChapterCard：手机 6 寸屏高可读逐点亮起列表 */
        <div
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            gap: compact ? 18 : 22,
          }}
        >
          {scene.anchor_points.slice(0, 4).map((pt, idx) => {
            const revealFrame = Math.round((pt.reveal_at_ms / 1000) * fps);
            const relFrame = frame - revealFrame;
            const revealed = relFrame >= 0;
            const isActive = idx === activeIndex;
            const prog = revealed
              ? spring({
                  frame: relFrame,
                  fps,
                  config: { damping: 14, stiffness: 130 },
                })
              : 0;

            return (
              <div
                key={idx}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 20,
                  padding: compact ? "16px 22px" : "20px 26px",
                  borderRadius: 18,
                  background: isActive
                    ? "rgba(168, 130, 255, 0.2)"
                    : revealed
                    ? "rgba(255, 255, 255, 0.05)"
                    : "rgba(255, 255, 255, 0.02)",
                  border: `2px solid ${isActive ? theme.accentPrimary : "rgba(255, 255, 255, 0.07)"}`,
                  opacity: revealed ? 1 : 0.34,
                  transform: `translateX(${interpolate(prog, [0, 1], [24, 0])}px)`,
                }}
              >
                <div
                  style={{
                    minWidth: 46,
                    height: 46,
                    borderRadius: 12,
                    background: isActive ? theme.accentPrimary : "rgba(168,130,255,0.22)",
                    color: isActive ? "#0B0E17" : theme.accentPrimary,
                    fontSize: 24,
                    fontWeight: 900,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  0{idx + 1}
                </div>
                <div
                  style={{
                    flex: 1,
                    fontSize: anchorFontSize,
                    fontWeight: isActive ? 800 : 600,
                    color: isActive ? "#FFFFFF" : theme.textSecondary,
                    lineHeight: 1.3,
                  }}
                >
                  {pt.label}
                </div>
                {pt.highlight_metric ? (
                  <div
                    style={{
                      padding: "6px 14px",
                      borderRadius: 10,
                      background: "rgba(255, 224, 102, 0.14)",
                      color: theme.highlightWord,
                      fontSize: compact ? 24 : 28,
                      fontWeight: 800,
                      whiteSpace: "nowrap",
                    }}
                  >
                    {pt.highlight_metric}
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      )}

      {/* 底部极简进度点（绝不放易被字幕遮挡的灰色小字） */}
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 18 }}>
        {scene.anchor_points.slice(0, 4).map((pt, idx) => {
          const isLit = nowMs >= pt.reveal_at_ms;
          return (
            <div
              key={idx}
              style={{
                flex: 1,
                height: 6,
                borderRadius: 99,
                background: isLit ? theme.accentPrimary : "rgba(255,255,255,0.12)",
              }}
            />
          );
        })}
      </div>
    </div>
  );
};
