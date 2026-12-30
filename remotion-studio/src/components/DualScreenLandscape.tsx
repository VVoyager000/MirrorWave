import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { BRAND_THEMES, FONT_STACK } from "../themes";
import { DualScreenRenderProps } from "../types";
import { DualLayerSubtitle } from "./DualLayerSubtitle";
import { SpatialStageRouter } from "./SpatialStages";

const FONT_MONO = '"Consolas", "DIN Next LT Pro", monospace';

/**
 * 1920x1080 横屏左右双屏深度伴读（YouTube / B站 · v2.1 极速 H.264 空间版）：
 * - 全画幅不透明暗场（#06080E），无需 ProRes Alpha
 * - 左窗 (x=36, y=184, 960×540 精确 16:9 偶数尺寸)：FFmpeg NVENC 硬件叠加口型同步原版演讲
 * - 左窗下方 (x=36..996, y=742..896)：原声高光双语金句坞（绝不遮挡演讲 PPT）或原片信源条
 * - 右窗 (x=1024, y=152, 860×605)：1080×760 定版 Spatial 3D 舞台精确 0.796× 等比映射，零排版错位
 * - 底部 (y=924..1046)：居中零劈词双层字幕带
 */
export const DualScreenLandscape: React.FC<DualScreenRenderProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowMs = (frame / fps) * 1000;
  const theme = BRAND_THEMES[props.brand_theme] || BRAND_THEMES.tech_deep_blue;

  const activeScene =
    props.scenes.find((s) => nowMs >= s.start_ms && nowMs < s.end_ms) ||
    props.scenes[props.scenes.length - 1];
  const activeIdx = Math.max(
    0,
    props.scenes.findIndex((s) => s.scene_id === activeScene?.scene_id)
  );

  const activeHighlight = props.original_highlights.find((h) => {
    const dur = h.source_end_ms - h.source_start_ms;
    return (
      nowMs >= h.timeline_insert_ms && nowMs < h.timeline_insert_ms + dur
    );
  });

  // 左侧精确 16:9 偶数窗口坐标（FFmpeg NVENC 直接 overlay 到此位置）
  const leftX = 36;
  const leftY = 184;
  const leftW = 960;
  const leftH = 540;

  // 右侧精确等比映射 1080x760 -> 860x605 (scale = 0.796296)
  const rightScale = 860 / 1080;

  return (
    <AbsoluteFill style={{ fontFamily: FONT_STACK, backgroundColor: "#06080E" }}>
      {/* 顶部极简报头栏 */}
      <div
        style={{
          position: "absolute",
          top: 28,
          left: 36,
          right: 36,
          height: 72,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          borderBottom: "1px solid rgba(255,255,255,0.1)",
          paddingBottom: 14,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <div
            style={{
              width: 8,
              height: 40,
              borderRadius: 4,
              background: "linear-gradient(180deg, #E2B974, #818CF8)",
            }}
          />
          <div style={{ fontSize: 36, fontWeight: 900, color: "#F8FAFC" }}>
            {props.header_title}
          </div>
          <div style={{ fontSize: 22, fontWeight: 600, color: "#A5B4FC" }}>
            {props.header_subtitle}
          </div>
        </div>
        <div style={{ fontSize: 20, fontWeight: 700, color: "#94A3B8" }}>
          {props.speaker_credit}
        </div>
      </div>

      {/* 左侧一手演讲外沿发光框（略大于叠加区，4px 边框永不被视频盖住） */}
      <div
        style={{
          position: "absolute",
          top: leftY - 4,
          left: leftX - 4,
          width: leftW + 8,
          height: leftH + 8,
          borderRadius: 8,
          background: activeHighlight
            ? "linear-gradient(135deg, #E2B974, #F59E0B)"
            : "rgba(129,140,248,0.34)",
          boxShadow: activeHighlight
            ? "0 0 32px rgba(226,185,116,0.35)"
            : "0 20px 50px rgba(0,0,0,0.65)",
        }}
      />
      <div
        style={{
          position: "absolute",
          top: leftY,
          left: leftX,
          width: leftW,
          height: leftH,
          background: "#090D16",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {!props.transparent_lecture_hole ? (
          <div style={{ color: "#475569", fontSize: 24, fontWeight: 700 }}>
            左窗一手演讲原画合成槽（960×540 · 16:9 NVENC 叠加）
          </div>
        ) : null}
      </div>

      {/* 左窗下方：原声高光双语金句坞 或 常态出处栏 */}
      <div
        style={{
          position: "absolute",
          top: leftY + leftH + 18,
          left: leftX,
          width: leftW,
          height: 152,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
        }}
      >
        {activeHighlight ? (
          <div
            style={{
              background:
                "linear-gradient(135deg, rgba(226,185,116,0.16), rgba(14,18,30,0.96))",
              border: "1px solid rgba(226,185,116,0.52)",
              borderLeft: "6px solid #E2B974",
              borderRadius: 12,
              padding: "16px 22px",
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 10,
                marginBottom: 6,
              }}
            >
              <span
                style={{
                  width: 10,
                  height: 10,
                  borderRadius: 99,
                  background: "#EF4444",
                }}
              />
              <span
                style={{
                  color: "#FDE68A",
                  fontSize: 22,
                  fontWeight: 800,
                }}
              >
                原声高光 · “{activeHighlight.english_quote}”
              </span>
            </div>
            <div style={{ color: "#FFFFFF", fontSize: 25, fontWeight: 700 }}>
              {activeHighlight.chinese_translation}
            </div>
          </div>
        ) : (
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              padding: "14px 18px",
              borderRadius: 10,
              background: "rgba(255,255,255,0.03)",
              border: "1px solid rgba(255,255,255,0.08)",
              color: "#94A3B8",
              fontSize: 20,
              fontWeight: 600,
            }}
          >
            <span style={{ fontFamily: FONT_MONO, fontSize: 16, letterSpacing: 1 }}>
              ORIGINAL LECTURE · 16:9 FULL FRAME
            </span>
            <span style={{ color: "#E2B974" }}>{props.cta_text}</span>
          </div>
        )}
      </div>

      {/* 右侧 Spatial 3D 信息舞台（1080x760 等比映射至 860x605，像素级无损对齐） */}
      <div
        style={{
          position: "absolute",
          top: 152,
          left: 1024,
          width: 860,
          height: 605,
          borderRadius: 16,
          overflow: "hidden",
          border: "1px solid rgba(255,255,255,0.14)",
          boxShadow: "0 28px 70px rgba(0,0,0,0.72)",
        }}
      >
        <div
          style={{
            width: 1080,
            height: 760,
            transform: `scale(${rightScale})`,
            transformOrigin: "top left",
          }}
        >
          {activeScene ? (
            <SpatialStageRouter scene={activeScene} theme={theme} />
          ) : null}
        </div>
      </div>

      {/* 右窗下方：章节进度导航条 */}
      <div
        style={{
          position: "absolute",
          top: 778,
          left: 1024,
          width: 860,
          display: "flex",
          gap: 10,
        }}
      >
        {props.scenes.map((sc, idx) => {
          const isActive = idx === activeIdx;
          return (
            <div
              key={sc.scene_id}
              style={{
                flex: 1,
                minWidth: 0,
                padding: "10px 12px",
                borderRadius: 8,
                background: isActive
                  ? "rgba(129,140,248,0.18)"
                  : "rgba(255,255,255,0.03)",
                border: isActive
                  ? "1px solid rgba(129,140,248,0.65)"
                  : "1px solid rgba(255,255,255,0.08)",
              }}
            >
              <div
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 11,
                  color: isActive ? "#E2B974" : "#64748B",
                  fontWeight: 700,
                }}
              >
                0{idx + 1}
              </div>
              <div
                style={{
                  fontSize: 14,
                  fontWeight: isActive ? 700 : 500,
                  color: isActive ? "#FFFFFF" : "#94A3B8",
                  marginTop: 2,
                  whiteSpace: "nowrap",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                }}
              >
                {sc.main_title}
              </div>
            </div>
          );
        })}
      </div>

      {/* 底部居中零劈词字幕带 */}
      <div
        style={{
          position: "absolute",
          bottom: 32,
          left: 120,
          right: 120,
          height: 112,
        }}
      >
        {!activeHighlight ? (
          <DualLayerSubtitle
            subtitles={props.subtitles}
            theme={theme}
            fontSize={44}
          />
        ) : null}
      </div>
    </AbsoluteFill>
  );
};
