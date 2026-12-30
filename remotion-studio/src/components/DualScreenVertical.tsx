import React from "react";
import {
  AbsoluteFill,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { BRAND_THEMES, FONT_STACK } from "../themes";
import { DualScreenRenderProps } from "../types";
import { DualLayerSubtitle } from "./DualLayerSubtitle";
import { SpatialStageRouter } from "./SpatialStages";

const FONT_MONO = '"Consolas", "DIN Next LT Pro", monospace';

/**
 * 1080x1920 竖屏双屏结构化伴读（v2.1 极速 H.264 零截图空间版）：
 * - 全画幅不透明深曜石底（#06080E），彻底淘汰慢 8 倍的 ProRes Alpha 透明通道
 * - 前 3 秒大字视觉锤入场，3 秒后平滑收起为顶部极简角标
 * - 上屏 y=144..904 (1080×760 全幅)：定版 4 套纯原生 Spatial 3D 动态图解（零原片截图、零上下重复）
 * - 中线 y=916..1026 (110px)：独立零劈词字幕安全带
 * - 下屏 y=1040..1648 (1080×608 精确 16:9)：FFmpeg NVENC 硬件叠加口型同步一手演讲现场
 * - 底部 y=1662..1836 (174px)：原声高光时刻显示醒目双语金句坞（绝不遮挡演讲者或原版 PPT）；常态显示信源与柔和 CTA
 */
export const DualScreenVertical: React.FC<DualScreenRenderProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const nowMs = (frame / fps) * 1000;
  const theme = BRAND_THEMES[props.brand_theme] || BRAND_THEMES.tech_deep_blue;

  const introEndFrame = Math.round((props.header_intro_sec || 3.0) * fps);
  const collapseProgress = interpolate(
    frame,
    [introEndFrame - 12, introEndFrame + 12],
    [0, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  const activeScene =
    props.scenes.find((s) => nowMs >= s.start_ms && nowMs < s.end_ms) ||
    props.scenes[props.scenes.length - 1];

  const activeHighlight = props.original_highlights.find((h) => {
    const dur = h.source_end_ms - h.source_start_ms;
    return (
      nowMs >= h.timeline_insert_ms && nowMs < h.timeline_insert_ms + dur
    );
  });

  // 底部 CTA 仅在片头(6-10s)、中段(50%处4s)、片尾(最后6s)柔和出现
  const midStart = Math.round(durationInFrames * 0.5);
  const showCta =
    (frame >= 6 * fps && frame <= 10 * fps) ||
    (frame >= midStart && frame <= midStart + 4 * fps) ||
    frame >= durationInFrames - 6 * fps;

  // 精确 16:9 偶数尺寸下屏窗口（供 FFmpeg NVENC 顶层精确叠加，无需透明通道）
  const lectureTop = 1040;
  const lectureHeight = 608;
  const railColor = activeHighlight ? "#E2B974" : "rgba(129,140,248,0.35)";

  return (
    <AbsoluteFill style={{ fontFamily: FONT_STACK, backgroundColor: "#06080E" }}>
      {/* 顶部极简角标（3 秒大字入场收起后常驻） */}
      <div
        style={{
          position: "absolute",
          top: 38,
          left: 44,
          right: 44,
          height: 82,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          opacity: collapseProgress,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 14, minWidth: 0 }}>
          <div
            style={{
              width: 8,
              height: 34,
              borderRadius: 4,
              background: "linear-gradient(180deg, #E2B974, #818CF8)",
              flexShrink: 0,
            }}
          />
          <div
            style={{
              fontSize: 33,
              fontWeight: 900,
              color: "#F8FAFC",
              letterSpacing: 0.8,
              whiteSpace: "nowrap",
              overflow: "hidden",
              textOverflow: "ellipsis",
            }}
          >
            {props.header_title}
          </div>
        </div>
        <div
          style={{
            fontFamily: FONT_MONO,
            fontSize: 18,
            fontWeight: 700,
            color: "#E2B974",
            background: "rgba(226, 185, 116, 0.1)",
            border: "1px solid rgba(226, 185, 116, 0.36)",
            padding: "6px 16px",
            borderRadius: 99,
            whiteSpace: "nowrap",
          }}
        >
          深度伴读
        </div>
      </div>

      {/* 上屏全幅 Spatial 3D 舞台 (1080×760, y=144..904) */}
      <div
        style={{
          position: "absolute",
          top: 144,
          left: 0,
          width: 1080,
          height: 760,
          overflow: "hidden",
          borderTop: "1px solid rgba(255,255,255,0.08)",
          borderBottom: "1px solid rgba(255,255,255,0.08)",
          opacity: interpolate(collapseProgress, [0, 0.35, 1], [0.25, 0.85, 1]),
        }}
      >
        {activeScene ? (
          <SpatialStageRouter scene={activeScene} theme={theme} />
        ) : null}
      </div>

      {/* 前 3 秒大字视觉锤入场遮罩（仅覆盖上屏区域，不挡下屏演讲） */}
      {collapseProgress < 0.99 ? (
        <div
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            right: 0,
            height: 912,
            background:
              "radial-gradient(ellipse 80% 70% at 50% 42%, rgba(129,140,248,0.2) 0%, #06080EF5 72%)",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            padding: "0 64px",
            textAlign: "center",
            opacity: 1 - collapseProgress,
            transform: `translateY(${interpolate(collapseProgress, [0, 1], [0, -120])}px) scale(${interpolate(collapseProgress, [0, 1], [1, 0.88])})`,
          }}
        >
          <div
            style={{
              fontFamily: FONT_MONO,
              fontSize: 22,
              fontWeight: 700,
              color: "#E2B974",
              letterSpacing: 5,
              marginBottom: 24,
            }}
          >
            FIRST-HAND KEYNOTE · 深度伴读
          </div>
          <div
            style={{
              fontSize: 74,
              fontWeight: 900,
              color: "#FFFFFF",
              lineHeight: 1.18,
              marginBottom: 26,
              textShadow: "0 12px 36px rgba(0,0,0,0.7)",
            }}
          >
            {props.header_title}
          </div>
          <div
            style={{
              fontSize: 34,
              fontWeight: 700,
              color: "#A5B4FC",
              lineHeight: 1.38,
            }}
          >
            {props.header_subtitle}
          </div>
        </div>
      ) : null}

      {/* 中线独立零劈词字幕安全带 (y=916..1026) */}
      <div
        style={{
          position: "absolute",
          top: 916,
          left: 20,
          right: 20,
          height: 110,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {!activeHighlight ? (
          <DualLayerSubtitle
            subtitles={props.subtitles}
            theme={theme}
            fontSize={45}
          />
        ) : (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 12,
              background: "rgba(226, 185, 116, 0.14)",
              border: "1.5px solid rgba(226, 185, 116, 0.72)",
              borderRadius: 99,
              padding: "10px 26px",
            }}
          >
            <div
              style={{
                width: 12,
                height: 12,
                borderRadius: 99,
                background: "#EF4444",
                boxShadow: "0 0 12px #EF4444",
              }}
            />
            <span
              style={{
                color: "#FDE68A",
                fontSize: 26,
                fontWeight: 800,
                letterSpacing: 1.2,
              }}
            >
              原声高光 · {activeHighlight.speaker_name}
            </span>
          </div>
        )}
      </div>

      {/* 下屏 16:9 演讲窗口上下发光轨道（位于叠加视频外沿，永不被遮挡） */}
      <div
        style={{
          position: "absolute",
          top: lectureTop - 4,
          left: 0,
          right: 0,
          height: 4,
          background: railColor,
        }}
      />
      <div
        style={{
          position: "absolute",
          top: lectureTop,
          left: 0,
          right: 0,
          height: lectureHeight,
          background: "#090D16",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {!props.transparent_lecture_hole ? (
          <div style={{ color: "#475569", fontSize: 26, fontWeight: 700 }}>
            下屏一手演讲原画合成槽（1080×608 · NVENC 硬件叠加）
          </div>
        ) : null}
      </div>
      <div
        style={{
          position: "absolute",
          top: lectureTop + lectureHeight,
          left: 0,
          right: 0,
          height: 4,
          background: railColor,
        }}
      />

      {/* 底部 1662..1860：原声高光双语金句坞（绝不压原演讲画面）或常态信源/CTA */}
      <div
        style={{
          position: "absolute",
          top: lectureTop + lectureHeight + 18,
          left: 36,
          right: 36,
          height: 184,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
        }}
      >
        {activeHighlight ? (
          <div
            style={{
              background:
                "linear-gradient(135deg, rgba(226,185,116,0.14), rgba(14,18,30,0.96))",
              border: "1px solid rgba(226,185,116,0.5)",
              borderLeft: "6px solid #E2B974",
              borderRadius: 14,
              padding: "18px 24px",
            }}
          >
            <div
              style={{
                color: "#FDE68A",
                fontSize: 27,
                fontWeight: 800,
                lineHeight: 1.28,
                marginBottom: 8,
              }}
            >
              “{activeHighlight.english_quote}”
            </div>
            <div
              style={{
                color: "#FFFFFF",
                fontSize: 30,
                fontWeight: 700,
                lineHeight: 1.28,
              }}
            >
              {activeHighlight.chinese_translation}
            </div>
          </div>
        ) : (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              padding: "0 6px",
            }}
          >
            <div
              style={{
                fontSize: 25,
                fontWeight: 700,
                color: "#94A3B8",
              }}
            >
              {props.speaker_credit}
            </div>
            <div
              style={{
                fontSize: 24,
                fontWeight: 700,
                color: "#E2B974",
                opacity: showCta ? 1 : 0,
              }}
            >
              {props.cta_text}
            </div>
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};
