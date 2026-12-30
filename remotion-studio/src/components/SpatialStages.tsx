import React from "react";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { BrandTheme } from "../themes";
import { DualScreenScene } from "../types";

const EXPO_OUT = Easing.bezier(0.16, 1, 0.3, 1);
const FONT_SANS = '"Noto Sans SC", "DengXian", "Segoe UI", sans-serif';
const FONT_NUM = '"DIN Next LT Pro", "Bahnschrift", "Consolas", sans-serif';
const FONT_MONO = '"Consolas", "DIN Next LT Pro", monospace';

function useSceneTimeline(scene: DualScreenScene) {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const startFrame = Math.round((scene.start_ms / 1000) * fps);
  const durFrames = Math.max(
    1,
    Math.round(((scene.end_ms - scene.start_ms) / 1000) * fps)
  );
  const localFrame = Math.max(0, frame - startFrame);
  return { localFrame, durFrames, fps };
}

/**
 * 纯原生电影级空间暗场舞台（100% 零原视频截图，杜绝上下屏重复）：
 * 适用于 1080x760 标准上屏，以及横屏右窗等比缩放承载。
 */
const AtmosphericSpatialStage: React.FC<{
  localFrame: number;
  durationFrames: number;
  primaryGlow?: string;
  secondaryGlow?: string;
  children: React.ReactNode;
}> = ({
  localFrame,
  durationFrames,
  primaryGlow = "#818CF8",
  secondaryGlow = "#E2B974",
  children,
}) => {
  const fade = interpolate(localFrame, [0, 12], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  // 连续循环缓动，保证 40 秒长场景也始终富有呼吸生命力
  const breathe = Math.sin(localFrame * 0.025);
  const glowDriftX = breathe * 42;
  const sweepCycle = (localFrame % 150) / 150;
  const sweepX = interpolate(sweepCycle, [0, 1], [-320, 1380]);
  const gridShiftY = (localFrame * 0.35) % 52;

  const particles = [
    { x: 110, y: 140, r: 2.2, speed: 0.35, alpha: 0.36 },
    { x: 280, y: 560, r: 3.0, speed: 0.22, alpha: 0.22 },
    { x: 460, y: 210, r: 1.8, speed: 0.48, alpha: 0.4 },
    { x: 640, y: 620, r: 2.6, speed: 0.28, alpha: 0.24 },
    { x: 830, y: 170, r: 2.0, speed: 0.42, alpha: 0.34 },
    { x: 960, y: 490, r: 3.2, speed: 0.2, alpha: 0.2 },
    { x: 190, y: 380, r: 1.6, speed: 0.52, alpha: 0.28 },
    { x: 740, y: 330, r: 2.4, speed: 0.32, alpha: 0.26 },
  ];

  const grainId = `spatialGrain_${primaryGlow.replace("#", "")}`;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#06080E",
        fontFamily: FONT_SANS,
        overflow: "hidden",
        opacity: fade,
      }}
    >
      {/* 双极体积光场 */}
      <div
        style={{
          position: "absolute",
          inset: -80,
          background: `radial-gradient(ellipse 68% 58% at ${24 + glowDriftX * 0.14}% 14%, ${primaryGlow}2B 0%, transparent 62%), radial-gradient(ellipse 60% 52% at ${82 - glowDriftX * 0.12}% 86%, ${secondaryGlow}22 0%, transparent 60%)`,
        }}
      />

      {/* 斜向棚拍体积光束慢扫 */}
      <div
        style={{
          position: "absolute",
          top: -120,
          left: sweepX,
          width: 240,
          height: 1020,
          background:
            "linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.03) 50%, transparent 100%)",
          transform: "rotate(18deg)",
          pointerEvents: "none",
        }}
      />

      {/* 3D 透视建筑地平面网格 */}
      <div
        style={{
          position: "absolute",
          left: -180,
          right: -180,
          bottom: -140,
          height: 460,
          perspective: 680,
          pointerEvents: "none",
          WebkitMaskImage:
            "radial-gradient(ellipse 78% 72% at 50% 62%, rgba(0,0,0,0.85) 0%, transparent 78%)",
          maskImage:
            "radial-gradient(ellipse 78% 72% at 50% 62%, rgba(0,0,0,0.85) 0%, transparent 78%)",
        }}
      >
        <div
          style={{
            width: "100%",
            height: "100%",
            transform: `rotateX(66deg) translateY(${gridShiftY}px)`,
            transformOrigin: "center bottom",
            backgroundImage: `linear-gradient(${primaryGlow}22 1px, transparent 1px), linear-gradient(90deg, ${primaryGlow}22 1px, transparent 1px)`,
            backgroundSize: "52px 52px",
          }}
        />
      </div>

      {/* 微细坐标点阵 */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage:
            "radial-gradient(rgba(255,255,255,0.09) 1px, transparent 1px)",
          backgroundSize: "36px 36px",
          opacity: 0.26,
          WebkitMaskImage:
            "radial-gradient(ellipse 85% 75% at 50% 45%, rgba(0,0,0,1) 20%, transparent 90%)",
          maskImage:
            "radial-gradient(ellipse 85% 75% at 50% 45%, rgba(0,0,0,1) 20%, transparent 90%)",
        }}
      />

      {/* 景深微光尘埃 */}
      <svg
        viewBox="0 0 1080 760"
        style={{
          position: "absolute",
          inset: 0,
          width: "100%",
          height: "100%",
          pointerEvents: "none",
        }}
      >
        {particles.map((p, idx) => {
          const cy = ((p.y - localFrame * p.speed) % 760 + 760) % 760;
          return (
            <circle
              key={idx}
              cx={p.x + Math.sin(localFrame * 0.025 + idx) * 14}
              cy={cy}
              r={p.r}
              fill={idx % 2 === 0 ? primaryGlow : secondaryGlow}
              opacity={p.alpha}
            />
          );
        })}
      </svg>

      {/* 电影胶片颗粒 */}
      <svg
        style={{
          position: "absolute",
          inset: 0,
          width: "100%",
          height: "100%",
          opacity: 0.045,
          pointerEvents: "none",
        }}
      >
        <filter id={grainId}>
          <feTurbulence
            type="fractalNoise"
            baseFrequency="0.82"
            numOctaves="2"
            stitchTiles="stitch"
          />
        </filter>
        <rect width="100%" height="100%" filter={`url(#${grainId})`} />
      </svg>

      {/* 边缘暗角 */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse 92% 88% at 50% 48%, transparent 54%, rgba(3,4,8,0.82) 100%)",
          pointerEvents: "none",
        }}
      />

      {/* 底部极细场景时间进度条 */}
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          bottom: 0,
          height: 3,
          background: "rgba(255,255,255,0.06)",
        }}
      >
        <div
          style={{
            width: `${Math.min(100, (localFrame / Math.max(1, durationFrames)) * 100)}%`,
            height: "100%",
            background: `linear-gradient(90deg, ${primaryGlow}, ${secondaryGlow})`,
          }}
        />
      </div>

      <div style={{ position: "relative", width: "100%", height: "100%" }}>
        {children}
      </div>
    </AbsoluteFill>
  );
};

const EditorialHeader: React.FC<{
  badge: string;
  badgeBg: string;
  title: string;
  rightMeta: string;
  rightColor?: string;
}> = ({ badge, badgeBg, title, rightMeta, rightColor = "#71717A" }) => {
  const titleSize = title.length > 22 ? 24 : 27;
  return (
    <div
      style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        borderBottom: "1px solid rgba(255,255,255,0.12)",
        paddingBottom: 14,
        gap: 16,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 14, minWidth: 0 }}>
        <span
          style={{
            fontFamily: FONT_MONO,
            fontSize: 12,
            fontWeight: 700,
            color: "#06080E",
            backgroundColor: badgeBg,
            padding: "4px 10px",
            borderRadius: 3,
            letterSpacing: 1.4,
            whiteSpace: "nowrap",
          }}
        >
          {badge}
        </span>
        <span
          style={{
            fontSize: titleSize,
            fontWeight: 700,
            color: "#F8FAFC",
            letterSpacing: 0.3,
            whiteSpace: "nowrap",
            overflow: "hidden",
            textOverflow: "ellipsis",
          }}
        >
          {title}
        </span>
      </div>
      <span
        style={{
          fontFamily: FONT_MONO,
          fontSize: 13,
          color: rightColor,
          letterSpacing: 1,
          whiteSpace: "nowrap",
        }}
      >
        {rightMeta}
      </span>
    </div>
  );
};

/* ============================================================================
 * 1. SpatialModalCascade（3D 拟物弹窗雪崩 + 遥测过载面板）
 *    已修齐：后排弹窗实色暗底 + brightness 景深（零透字）；右下角标题防孤字。
 * ============================================================================ */
interface ModalCardSpec {
  id: string;
  action: string;
  amount: string;
}

export const SpatialModalCascadeStage: React.FC<{ scene: DualScreenScene }> = ({
  scene,
}) => {
  const { localFrame, durFrames, fps } = useSceneTimeline(scene);
  const p = (scene.visual_payload || {}) as Record<string, unknown>;

  const rawModals = p.modals as ModalCardSpec[] | undefined;
  const fallbackPopups = (p.popups as string[] | undefined) || [];
  const modals: ModalCardSpec[] =
    rawModals && rawModals.length > 0
      ? rawModals.slice(0, 4)
      : fallbackPopups.length > 0
        ? fallbackPopups.slice(0, 4).map((txt, idx) => ({
            id: `#0${idx + 1}`,
            action: txt.replace(/[？?!！]$/, ""),
            amount: ["$4,200.00", "$12,850.00", "$6,490.00", "$18,300.00"][idx] || "PENDING",
          }))
        : [
            { id: "#01", action: "核心压力信号 01", amount: "STAGE 1" },
            { id: "#02", action: "核心压力信号 02", amount: "STAGE 2" },
            { id: "#03", action: "核心压力信号 03", amount: "STAGE 3" },
          ];

  const rawMetric = p.metric_value ?? 85;
  const numericMetric = typeof rawMetric === "number" ? rawMetric : parseFloat(String(rawMetric));
  const isPureNumber = typeof rawMetric === "number" || /^\d+(\.\d+)?$/.test(String(rawMetric).trim());
  const metricUnit = String(p.metric_unit ?? "核心指标");
  const metricLabel = String(p.metric_label ?? "KEY TELEMETRY");
  const metricStatus = String(p.metric_status ?? "HIGH IMPACT");
  const metricDesc = String(p.metric_desc ?? "多重结构性约束叠加触发拐点");
  const barLabel = String(p.bar_label ?? "系统压力指数");
  const barPct = Number(p.bar_pct ?? 88);
  const diagEyebrow = String(p.diagnosis_eyebrow ?? "KEY DIAGNOSIS");
  const diagTitle = String(p.diagnosis_title ?? scene.main_title.slice(0, 14));
  const diagDesc = String(p.diagnosis_desc ?? "底层结构变化正在重塑行业游戏规则。");
  const pipelineStatus = String(
    p.pipeline_status ?? "SYSTEM BOTTLENECK · PRESSURE BUILDING"
  );
  const queueBadge = String(p.queue_badge ?? "OVERLOAD");
  const rightMeta = String(p.right_meta ?? "PRESSURE STACK");
  const cardPrefix = String(p.card_prefix ?? "SIGNAL");
  const btnLeft = String(p.btn_left ?? "旧约束");
  const btnRight = String(p.btn_right ?? "核心瓶颈");

  const displayMetric = isPureNumber && !Number.isNaN(numericMetric)
    ? String(
        Math.round(
          interpolate(
            localFrame,
            [10, 75],
            [Math.max(1, Math.floor(numericMetric * 0.15)), numericMetric],
            { easing: EXPO_OUT, extrapolateLeft: "clamp", extrapolateRight: "clamp" }
          )
        )
      )
    : String(rawMetric);
  const metricFontSize = displayMetric.length > 4 ? 54 : displayMetric.length > 3 ? 66 : 80;
  const pulse = 0.55 + 0.45 * Math.sin(localFrame * 0.18);
  const camScale = interpolate(localFrame, [0, durFrames], [1.0, 1.03]);

  return (
    <AtmosphericSpatialStage
      localFrame={localFrame}
      durationFrames={durFrames}
      primaryGlow="#EF4444"
      secondaryGlow="#E2B974"
    >
      <div
        style={{
          width: "100%",
          height: "100%",
          padding: "34px 44px 30px",
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          transform: `scale(${camScale})`,
        }}
      >
        <EditorialHeader
          badge={scene.eyebrow || "01 · BOTTLENECK"}
          badgeBg="#F87171"
          title={scene.main_title}
          rightMeta={rightMeta}
          rightColor="#FCA5A5"
        />

        <div style={{ flex: 1, display: "flex", gap: 28, alignItems: "center", marginTop: 18 }}>
          {/* 左侧 60%：实色深玻璃 3D 弹窗雪崩（杜绝透字） */}
          <div style={{ flex: 1.42, height: 500, position: "relative", perspective: 1100 }}>
            <div
              style={{
                position: "absolute",
                left: 10,
                right: 26,
                bottom: 10,
                height: 54,
                borderRadius: 12,
                background: "rgba(239,68,68,0.1)",
                border: "1px solid rgba(248,113,113,0.34)",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                padding: "0 18px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <div
                  style={{
                    width: 10,
                    height: 10,
                    borderRadius: 99,
                    backgroundColor: "#EF4444",
                    boxShadow: `0 0 ${12 * pulse}px #EF4444`,
                  }}
                />
                <span
                  style={{
                    fontFamily: FONT_MONO,
                    fontSize: 13,
                    color: "#FCA5A5",
                    fontWeight: 700,
                  }}
                >
                  {pipelineStatus}
                </span>
              </div>
              <span
                style={{
                  fontFamily: FONT_NUM,
                  fontSize: 18,
                  fontWeight: 700,
                  color: "#F87171",
                }}
              >
                {queueBadge}
              </span>
            </div>

            {modals.map((m, i) => {
              const delay = 6 + i * 16;
              const sp = spring({
                frame: Math.max(0, localFrame - delay),
                fps,
                config: { damping: 16, stiffness: 130, mass: 0.85 },
              });
              const isFront = i === modals.length - 1;
              const offsetX = 12 + i * 32;
              const offsetY = 12 + i * 62;
              const scale = 0.88 + i * 0.04;
              // 改用 brightness 控景深而非半透明 opacity，彻底根除后排按钮透字
              const brightness = isFront ? 1.0 : 0.62 + i * 0.11;

              return (
                <div
                  key={`${m.id}_${i}`}
                  style={{
                    position: "absolute",
                    left: offsetX,
                    top: offsetY,
                    width: 458,
                    borderRadius: 16,
                    background: isFront
                      ? "linear-gradient(160deg, #1E2231 0%, #0D1018 100%)"
                      : "linear-gradient(160deg, #171B27 0%, #0B0E16 100%)",
                    border: isFront
                      ? "1.5px solid rgba(248,113,113,0.75)"
                      : "1px solid rgba(255,255,255,0.16)",
                    boxShadow: isFront
                      ? "0 30px 70px rgba(0,0,0,0.82), 0 0 32px rgba(239,68,68,0.18)"
                      : "0 18px 40px rgba(0,0,0,0.7)",
                    padding: "18px 22px",
                    boxSizing: "border-box",
                    opacity: sp,
                    filter: `brightness(${brightness})`,
                    transform: `translateY(${interpolate(sp, [0, 1], [-36, 0])}px) scale(${scale}) rotateY(7deg) rotateX(-2deg)`,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 7 }}>
                      <span style={{ width: 9, height: 9, borderRadius: 99, background: "#EF4444" }} />
                      <span style={{ width: 9, height: 9, borderRadius: 99, background: "#F59E0B" }} />
                      <span style={{ width: 9, height: 9, borderRadius: 99, background: "#334155" }} />
                      <span
                        style={{
                          fontFamily: FONT_MONO,
                          fontSize: 12,
                          color: isFront ? "#FCA5A5" : "#94A3B8",
                          marginLeft: 8,
                          fontWeight: 700,
                        }}
                      >
                        {cardPrefix} {m.id}
                      </span>
                    </div>
                    <span style={{ fontFamily: FONT_MONO, fontSize: 12, color: "#64748B" }}>
                      LIVE
                    </span>
                  </div>

                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "baseline",
                      marginTop: 14,
                      gap: 10,
                    }}
                  >
                    <div
                      style={{
                        fontSize: 19,
                        fontWeight: 700,
                        color: "#F8FAFC",
                        whiteSpace: "nowrap",
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                      }}
                    >
                      {m.action}
                    </div>
                    <div
                      style={{
                        fontFamily: FONT_NUM,
                        fontSize: 22,
                        fontWeight: 700,
                        color: "#E2B974",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {m.amount}
                    </div>
                  </div>

                  <div style={{ display: "flex", gap: 12, marginTop: 16 }}>
                    <div
                      style={{
                        flex: 1,
                        height: 36,
                        borderRadius: 8,
                        background: "rgba(255,255,255,0.06)",
                        border: "1px solid rgba(255,255,255,0.12)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontSize: 14,
                        color: "#94A3B8",
                        fontWeight: 600,
                      }}
                    >
                      {btnLeft}
                    </div>
                    <div
                      style={{
                        flex: 1.35,
                        height: 36,
                        borderRadius: 8,
                        background: isFront
                          ? "linear-gradient(90deg, #DC2626, #EF4444)"
                          : "rgba(239,68,68,0.32)",
                        border: "1px solid rgba(252,165,165,0.5)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontSize: 15,
                        color: "#FFFFFF",
                        fontWeight: 700,
                        boxShadow: isFront ? `0 0 ${18 * pulse}px rgba(239,68,68,0.45)` : "none",
                      }}
                    >
                      {btnRight}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* 右侧 40%：高反差遥测数据 + 防孤字论断卡 */}
          <div style={{ flex: 1, height: 500, display: "flex", flexDirection: "column", gap: 18 }}>
            <div
              style={{
                flex: 1.15,
                borderRadius: 18,
                background:
                  "linear-gradient(160deg, rgba(239,68,68,0.16) 0%, rgba(14,17,26,0.95) 68%)",
                border: "1px solid rgba(248,113,113,0.42)",
                boxShadow: "0 24px 55px rgba(0,0,0,0.62)",
                padding: "24px 26px",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span
                  style={{
                    fontFamily: FONT_MONO,
                    fontSize: 12,
                    color: "#FCA5A5",
                    letterSpacing: 1.5,
                  }}
                >
                  {metricLabel}
                </span>
                <span
                  style={{
                    fontFamily: FONT_MONO,
                    fontSize: 12,
                    color: "#06080E",
                    backgroundColor: "#F87171",
                    padding: "2px 9px",
                    borderRadius: 99,
                    fontWeight: 700,
                  }}
                >
                  {metricStatus}
                </span>
              </div>

              <div>
                <div style={{ display: "flex", alignItems: "baseline", gap: 10 }}>
                  <span
                    style={{
                      fontFamily: FONT_NUM,
                      fontSize: metricFontSize,
                      fontWeight: 300,
                      color: "#FFFFFF",
                      lineHeight: 0.95,
                      fontVariantNumeric: "tabular-nums",
                    }}
                  >
                    {displayMetric}
                  </span>
                  <span style={{ fontSize: 22, color: "#FCA5A5", fontWeight: 700 }}>
                    {metricUnit}
                  </span>
                </div>
                <div style={{ fontSize: 16, color: "#CBD5E1", marginTop: 10 }}>
                  {metricDesc}
                </div>
              </div>

              <div>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    fontSize: 13,
                    color: "#94A3B8",
                    marginBottom: 6,
                  }}
                >
                  <span>{barLabel}</span>
                  <span style={{ fontFamily: FONT_NUM, color: "#F87171", fontWeight: 700 }}>
                    {barPct}%
                  </span>
                </div>
                <div
                  style={{
                    height: 8,
                    borderRadius: 99,
                    background: "rgba(255,255,255,0.08)",
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      width: `${interpolate(localFrame, [8, 70], [18, barPct], {
                        easing: EXPO_OUT,
                        extrapolateRight: "clamp",
                      })}%`,
                      height: "100%",
                      borderRadius: 99,
                      background: "linear-gradient(90deg, #F59E0B, #EF4444)",
                    }}
                  />
                </div>
              </div>
            </div>

            <div
              style={{
                borderRadius: 16,
                background: "rgba(255,255,255,0.04)",
                border: "1px solid rgba(255,255,255,0.14)",
                borderLeft: "4px solid #E2B974",
                padding: "20px 24px",
              }}
            >
              <div
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 12,
                  color: "#E2B974",
                  letterSpacing: 1.8,
                }}
              >
                {diagEyebrow}
              </div>
              <div
                style={{
                  fontSize: 22,
                  fontWeight: 800,
                  color: "#FFFFFF",
                  marginTop: 6,
                  lineHeight: 1.32,
                  whiteSpace: "nowrap",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                }}
              >
                {diagTitle}
              </div>
              <div style={{ fontSize: 15.5, color: "#94A3B8", marginTop: 8, lineHeight: 1.52 }}>
                {diagDesc}
              </div>
            </div>
          </div>
        </div>
      </div>
    </AtmosphericSpatialStage>
  );
};

/* ============================================================================
 * 2. SpatialProtocolChip（3D 实体契约芯片 + 实体开关拨片 + 光流管线）
 * ============================================================================ */
export const SpatialProtocolChipStage: React.FC<{ scene: DualScreenScene }> = ({
  scene,
}) => {
  const { localFrame, durFrames, fps } = useSceneTimeline(scene);
  const p = (scene.visual_payload || {}) as Record<string, unknown>;

  const leftObj =
    typeof p.left_node === "object" && p.left_node
      ? (p.left_node as Record<string, string>)
      : {
          tag: "01 // INPUT",
          title: String(p.left_node || "核心驱动力"),
          desc: "触发本轮结构跃迁的上游输入条件",
          status: "STATUS · ACTIVE",
        };
  const centerObj =
    typeof p.center_chip === "object" && p.center_chip
      ? (p.center_chip as Record<string, unknown>)
      : {
          tag: "02 // CORE MECHANISM",
          badge: "LOCKED ✓",
          title: String(p.new_mid || scene.main_title.slice(0, 12)),
          hash: "STRUCTURAL ENGINE · VERIFIED",
          rules: ["核心机制条件 01", "核心机制条件 02", "核心机制条件 03"],
        };
  const rightObj =
    typeof p.right_node === "object" && p.right_node
      ? (p.right_node as Record<string, string>)
      : {
          tag: "03 // OUTCOME",
          live_badge: "LIVE",
          title: String(p.right_node || "最终格局结果"),
          desc: "机制生效后带来的确定性结果",
          ticket_pair: "RESULT",
          ticket_status: "VERIFIED ✓",
          ticket_value: "结构性跃升",
        };

  const rules = (centerObj.rules as string[]) || [
    "核心机制条件 01",
    "核心机制条件 02",
    "核心机制条件 03",
  ];
  const bottomMetrics = (p.bottom_metrics as { k: string; v: string }[]) || [
    { k: "驱动源头", v: "底层重构" },
    { k: "响应方式", v: "系统直通" },
    { k: "核心壁垒", v: "结构性锁定" },
    { k: "终局形态", v: "新范式确立" },
  ];
  const legacyArcLabel = String(
    p.legacy_arc_label ?? "× LEGACY PATH (BYPASSED)"
  );
  const rightMeta = String(p.right_meta ?? "ARCHITECTURE");

  const lockProg = interpolate(localFrame, [14, 56], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const camTilt = Math.sin(localFrame * 0.018) * 3.0;
  const comet = (localFrame % 40) / 40;

  return (
    <AtmosphericSpatialStage
      localFrame={localFrame}
      durationFrames={durFrames}
      primaryGlow="#818CF8"
      secondaryGlow="#5EEAD4"
    >
      <div
        style={{
          width: "100%",
          height: "100%",
          padding: "34px 44px 30px",
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
        }}
      >
        <EditorialHeader
          badge={scene.eyebrow || "02 · ARCHITECTURE"}
          badgeBg="#818CF8"
          title={scene.main_title}
          rightMeta={rightMeta}
          rightColor="#5EEAD4"
        />

        <div
          style={{
            flex: 1,
            position: "relative",
            perspective: 1400,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <div
            style={{
              width: "100%",
              height: 430,
              position: "relative",
              transform: `rotateY(${camTilt}deg)`,
            }}
          >
            <svg
              viewBox="0 0 992 430"
              style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
            >
              <defs>
                <linearGradient id="prodFiberStream" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%" stopColor="#818CF8" />
                  <stop offset="50%" stopColor="#E2B974" />
                  <stop offset="100%" stopColor="#5EEAD4" />
                </linearGradient>
              </defs>

              <path
                d="M 228 215 C 325 96, 396 64, 496 64 C 596 64, 667 96, 764 215"
                fill="none"
                stroke="rgba(248,113,113,0.34)"
                strokeWidth="1.5"
                strokeDasharray="6 6"
              />
              <text
                x="496"
                y="48"
                textAnchor="middle"
                fill="rgba(252,165,165,0.72)"
                fontFamily={FONT_MONO}
                fontSize="13"
              >
                {legacyArcLabel}
              </text>

              <line x1="228" y1="225" x2="764" y2="225" stroke="rgba(129,140,248,0.22)" strokeWidth="2.5" />
              <line
                x1="228"
                y1="225"
                x2={228 + 536 * lockProg}
                y2="225"
                stroke="url(#prodFiberStream)"
                strokeWidth="3.5"
              />
              {lockProg > 0.6 ? (
                <>
                  <circle cx={228 + comet * 536} cy={225} r="10" fill="rgba(94,234,212,0.22)" />
                  <circle cx={228 + comet * 536} cy={225} r="4.5" fill="#FFFFFF" />
                </>
              ) : null}
            </svg>

            {/* 节点 1 */}
            <div
              style={{
                position: "absolute",
                left: 6,
                top: 108,
                width: 230,
                height: 234,
                borderRadius: 18,
                background: "linear-gradient(155deg, rgba(255,255,255,0.09), rgba(13,16,26,0.95))",
                border: "1px solid rgba(129,140,248,0.42)",
                boxShadow: "0 24px 55px rgba(0,0,0,0.62)",
                padding: "20px 20px",
                boxSizing: "border-box",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                transform: "rotateY(9deg)",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontFamily: FONT_MONO, fontSize: 12, color: "#818CF8", fontWeight: 700 }}>
                  {leftObj.tag}
                </span>
                <span
                  style={{
                    width: 8,
                    height: 8,
                    borderRadius: 99,
                    background: "#818CF8",
                    boxShadow: "0 0 10px #818CF8",
                  }}
                />
              </div>
              <div>
                <div style={{ fontFamily: FONT_NUM, fontSize: 32, fontWeight: 700, color: "#FFFFFF" }}>
                  {leftObj.title}
                </div>
                <div style={{ fontSize: 15, color: "#94A3B8", marginTop: 6, lineHeight: 1.45 }}>
                  {leftObj.desc}
                </div>
              </div>
              <div
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 12,
                  color: "#C7D2FE",
                  background: "rgba(129,140,248,0.12)",
                  border: "1px solid rgba(129,140,248,0.3)",
                  borderRadius: 6,
                  padding: "6px 10px",
                }}
              >
                {leftObj.status}
              </div>
            </div>

            {/* 节点 2：核心契约芯片 */}
            <div
              style={{
                position: "absolute",
                left: 326,
                top: 78,
                width: 340,
                height: 294,
                borderRadius: 22,
                background:
                  "linear-gradient(155deg, rgba(129,140,248,0.22) 0%, rgba(14,18,30,0.97) 58%, rgba(226,185,116,0.16) 100%)",
                border: "1.5px solid rgba(226,185,116,0.7)",
                boxShadow: "0 36px 85px rgba(0,0,0,0.82), 0 0 40px rgba(226,185,116,0.12)",
                padding: "22px 24px",
                boxSizing: "border-box",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                transform: `scale(${interpolate(lockProg, [0, 1], [0.95, 1.03])})`,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontFamily: FONT_MONO, fontSize: 12, color: "#E2B974", fontWeight: 700 }}>
                  {String(centerObj.tag || "02 // IMMUTABLE PROTOCOL")}
                </span>
                <div
                  style={{
                    fontFamily: FONT_MONO,
                    fontSize: 11,
                    color: "#06080E",
                    background: "#E2B974",
                    padding: "2px 8px",
                    borderRadius: 4,
                    fontWeight: 700,
                  }}
                >
                  {String(centerObj.badge || "LOCKED ✓")}
                </div>
              </div>

              <div>
                <div style={{ fontSize: 30, fontWeight: 800, color: "#FFFFFF" }}>
                  {String(centerObj.title || "不可变锁定协议")}
                </div>
                <div style={{ fontFamily: FONT_MONO, fontSize: 12, color: "#94A3B8", marginTop: 4 }}>
                  {String(centerObj.hash || "HASH 0x9F4A···E2C1 · USER PRE-SIGNED")}
                </div>
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
                {rules.slice(0, 3).map((r, i) => {
                  const toggleSp = spring({
                    frame: Math.max(0, localFrame - (20 + i * 14)),
                    fps,
                    config: { damping: 18, stiffness: 160 },
                  });
                  return (
                    <div
                      key={i}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        background: "rgba(255,255,255,0.06)",
                        border: "1px solid rgba(94,234,212,0.28)",
                        borderRadius: 8,
                        padding: "7px 12px",
                        opacity: 0.35 + 0.65 * toggleSp,
                      }}
                    >
                      <span style={{ fontSize: 14.5, fontWeight: 600, color: "#F8FAFC" }}>{r}</span>
                      <div
                        style={{
                          width: 28,
                          height: 15,
                          borderRadius: 99,
                          background: "#14B8A6",
                          padding: 2,
                          boxSizing: "border-box",
                          display: "flex",
                          justifyContent: "flex-end",
                          flexShrink: 0,
                          marginLeft: 8,
                        }}
                      >
                        <div style={{ width: 11, height: 11, borderRadius: 99, background: "#FFFFFF" }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* 节点 3 */}
            <div
              style={{
                position: "absolute",
                right: 6,
                top: 108,
                width: 230,
                height: 234,
                borderRadius: 18,
                background: "linear-gradient(155deg, rgba(94,234,212,0.12), rgba(13,16,26,0.95))",
                border: "1px solid rgba(94,234,212,0.48)",
                boxShadow: "0 24px 55px rgba(0,0,0,0.62)",
                padding: "20px 20px",
                boxSizing: "border-box",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                transform: "rotateY(-9deg)",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontFamily: FONT_MONO, fontSize: 12, color: "#5EEAD4", fontWeight: 700 }}>
                  {rightObj.tag}
                </span>
                <span style={{ fontFamily: FONT_MONO, fontSize: 11, color: "#5EEAD4" }}>
                  {rightObj.live_badge}
                </span>
              </div>
              <div>
                <div style={{ fontSize: 27, fontWeight: 800, color: "#FFFFFF" }}>
                  {rightObj.title}
                </div>
                <div style={{ fontSize: 15, color: "#94A3B8", marginTop: 6 }}>
                  {rightObj.desc}
                </div>
              </div>
              <div
                style={{
                  borderRadius: 10,
                  background: "rgba(94,234,212,0.08)",
                  border: "1px solid rgba(94,234,212,0.3)",
                  padding: "10px 12px",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    fontFamily: FONT_MONO,
                    fontSize: 12,
                    color: "#99F6E4",
                  }}
                >
                  <span>{rightObj.ticket_pair}</span>
                  <span>{rightObj.ticket_status}</span>
                </div>
                <div
                  style={{
                    fontFamily: FONT_NUM,
                    fontSize: 22,
                    fontWeight: 700,
                    color: "#FFFFFF",
                    marginTop: 2,
                  }}
                >
                  {rightObj.ticket_value}
                </div>
              </div>
            </div>
          </div>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(4, 1fr)",
            gap: 14,
            borderTop: "1px solid rgba(255,255,255,0.1)",
            paddingTop: 14,
          }}
        >
          {bottomMetrics.slice(0, 4).map((m) => (
            <div key={m.k}>
              <div style={{ fontSize: 13, color: "#71717A" }}>{m.k}</div>
              <div
                style={{
                  fontFamily: FONT_NUM,
                  fontSize: 22,
                  fontWeight: 700,
                  color: "#F8FAFC",
                  marginTop: 2,
                }}
              >
                {m.v}
              </div>
            </div>
          ))}
        </div>
      </div>
    </AtmosphericSpatialStage>
  );
};

/* ============================================================================
 * 3. EditorialDataBenchmark（面积折线图 + 香槟金 KPI + 核心法则卡）
 * ============================================================================ */
export const EditorialDataBenchmarkStage: React.FC<{ scene: DualScreenScene }> = ({
  scene,
}) => {
  const { localFrame, durFrames } = useSceneTimeline(scene);
  const p = (scene.visual_payload || {}) as Record<string, unknown>;

  const chartTitle = String(p.chart_title ?? `${scene.main_title.slice(0, 16)} · 关键趋势对比`);
  const chartLegend = String(p.chart_legend ?? "● KEY TREND");
  const rightMeta = String(p.right_meta ?? "BENCHMARK");

  const rawPoints = p.points as { label: string; pct: number; display: string }[] | undefined;
  const pts =
    rawPoints && rawPoints.length >= 3
      ? rawPoints.slice(0, 3)
      : [
          { label: "阶段一", pct: 24, display: "24%" },
          { label: "阶段二", pct: 52, display: "52%" },
          { label: "关键拐点", pct: 92, display: "92%" },
        ];

  const kpiEyebrow = String(p.kpi_eyebrow ?? "HEADLINE METRIC");
  const kpiDelta = String(p.kpi_delta ?? "KEY SHIFT");
  const rawKpi = p.kpi_value ?? pts[2].display;
  const isNumKpi = typeof rawKpi === "number" || /^\d+(\.\d+)?$/.test(String(rawKpi).trim());
  const kpiSuffix = String(p.kpi_suffix ?? (isNumKpi ? "%" : ""));
  const kpiDesc = String(p.kpi_desc ?? "底层结构变化驱动的核心数量级跃迁");
  const principleEyebrow = String(p.principle_eyebrow ?? "CORE INSIGHT");
  const principleTitle = String(p.principle_title ?? scene.main_title.slice(0, 12));
  const principleLines = (p.principle_lines as string[]) || [
    "看透表层波动，",
    "抓住底层结构规律。",
  ];

  const drawProg = interpolate(localFrame, [6, 62], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const camZoom = interpolate(localFrame, [0, durFrames], [1.0, 1.03]);
  const displayKpi = isNumKpi
    ? `${(Number(rawKpi) * drawProg).toFixed(1)}${kpiSuffix}`
    : String(rawKpi);
  const kpiFontSize = displayKpi.length > 5 ? 54 : displayKpi.length > 4 ? 64 : 74;

  // 将 0..100% 映射为 SVG y 坐标 (365..50)
  const toY = (pct: number) => Math.round(365 - (Math.max(0, Math.min(100, pct)) / 100) * 315);
  const y0 = toY(pts[0].pct);
  const y1 = toY(pts[1].pct);
  const y2 = toY(pts[2].pct);
  const pathD = `M 55 ${y0} C 165 ${y0 - 8}, 240 ${y1 + 26}, 315 ${y1} C 405 ${y1 - 36}, 465 ${y2 + 24}, 560 ${y2}`;
  const areaD = `${pathD} L 560 365 L 55 365 Z`;

  return (
    <AtmosphericSpatialStage
      localFrame={localFrame}
      durationFrames={durFrames}
      primaryGlow="#818CF8"
      secondaryGlow="#E2B974"
    >
      <div
        style={{
          width: "100%",
          height: "100%",
          padding: "34px 44px 30px",
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          transform: `scale(${camZoom})`,
        }}
      >
        <EditorialHeader
          badge={scene.eyebrow || "04 · BENCHMARK"}
          badgeBg="#5EEAD4"
          title={scene.main_title}
          rightMeta={rightMeta}
        />

        <div style={{ flex: 1, display: "flex", gap: 26, marginTop: 20, alignItems: "stretch" }}>
          <div
            style={{
              flex: 1.6,
              borderRadius: 18,
              background: "rgba(12, 16, 26, 0.84)",
              border: "1px solid rgba(255,255,255,0.12)",
              boxShadow: "0 24px 60px rgba(0,0,0,0.55)",
              padding: "20px 22px 14px",
              display: "flex",
              flexDirection: "column",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
              <span style={{ fontSize: 16, color: "#CBD5E1", fontWeight: 600 }}>
                {chartTitle}
              </span>
              <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#818CF8" }}>
                {chartLegend}
              </span>
            </div>

            <div style={{ flex: 1 }}>
              <svg viewBox="0 0 600 400" style={{ width: "100%", height: "100%" }}>
                <defs>
                  <linearGradient id="prodAreaGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#818CF8" stopOpacity="0.38" />
                    <stop offset="100%" stopColor="#818CF8" stopOpacity="0.02" />
                  </linearGradient>
                  <clipPath id="prodAreaClip">
                    <rect x="0" y="0" width={55 + 520 * drawProg} height="400" />
                  </clipPath>
                </defs>

                {[
                  { y: 50, t: "100%" },
                  { y: 208, t: "50%" },
                  { y: 365, t: "0%" },
                ].map((g) => (
                  <g key={g.t}>
                    <line x1="55" y1={g.y} x2="575" y2={g.y} stroke="rgba(255,255,255,0.08)" strokeWidth="1" />
                    <text x="44" y={g.y + 5} textAnchor="end" fill="#64748B" fontFamily={FONT_NUM} fontSize="14">
                      {g.t}
                    </text>
                  </g>
                ))}

                {[
                  { x: 55, y: y0 },
                  { x: 315, y: y1 },
                  { x: 560, y: y2 },
                ].map((b, idx) => {
                  const h = (365 - b.y) * drawProg;
                  return (
                    <rect
                      key={idx}
                      x={b.x - 18}
                      y={365 - h}
                      width={36}
                      height={h}
                      rx={4}
                      fill={idx === 2 ? "rgba(226,185,116,0.15)" : "rgba(255,255,255,0.035)"}
                    />
                  );
                })}

                <path d={areaD} fill="url(#prodAreaGrad)" clipPath="url(#prodAreaClip)" />
                <path
                  d={pathD}
                  fill="none"
                  stroke="#818CF8"
                  strokeWidth="3.5"
                  strokeLinecap="round"
                  strokeDasharray="680"
                  strokeDashoffset={680 * (1 - drawProg)}
                />

                {[
                  { x: 55, y: y0, v: pts[0].display, lbl: pts[0].label, hero: false },
                  { x: 315, y: y1, v: pts[1].display, lbl: pts[1].label, hero: false },
                  { x: 560, y: y2, v: pts[2].display, lbl: pts[2].label, hero: true },
                ].map((pt, i) => (
                  <g key={pt.lbl}>
                    <line
                      x1={pt.x}
                      y1={pt.y}
                      x2={pt.x}
                      y2={365}
                      stroke={pt.hero ? "rgba(226,185,116,0.55)" : "rgba(255,255,255,0.08)"}
                      strokeDasharray="3 4"
                    />
                    <circle
                      cx={pt.x}
                      cy={pt.y}
                      r={pt.hero ? 7.5 : 4.5}
                      fill={pt.hero ? "#E2B974" : "#94A3B8"}
                      stroke="#06080E"
                      strokeWidth="2.5"
                    />
                    <text
                      x={pt.x}
                      y={pt.y - 14}
                      textAnchor={i === 2 ? "end" : "middle"}
                      fill={pt.hero ? "#E2B974" : "#94A3B8"}
                      fontFamily={FONT_NUM}
                      fontSize={pt.hero ? "26" : "18"}
                      fontWeight="700"
                    >
                      {pt.v}
                    </text>
                    <text
                      x={pt.x}
                      y={392}
                      textAnchor={i === 0 ? "start" : i === 2 ? "end" : "middle"}
                      fill={pt.hero ? "#FFFFFF" : "#71717A"}
                      fontSize="15"
                      fontWeight={pt.hero ? "700" : "500"}
                    >
                      {pt.lbl}
                    </text>
                  </g>
                ))}
              </svg>
            </div>
          </div>

          <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 18 }}>
            <div
              style={{
                flex: 1,
                borderRadius: 18,
                background:
                  "linear-gradient(155deg, rgba(226,185,116,0.18), rgba(14,17,26,0.94))",
                border: "1px solid rgba(226,185,116,0.48)",
                boxShadow: "0 24px 55px rgba(0,0,0,0.55)",
                padding: "24px 24px",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#E2B974" }}>
                  {kpiEyebrow}
                </span>
                <span
                  style={{
                    fontFamily: FONT_NUM,
                    fontSize: 16,
                    fontWeight: 700,
                    color: "#06080E",
                    backgroundColor: "#E2B974",
                    padding: "2px 10px",
                    borderRadius: 99,
                  }}
                >
                  {kpiDelta}
                </span>
              </div>
              <div
                style={{
                  fontFamily: FONT_NUM,
                  fontSize: kpiFontSize,
                  fontWeight: 300,
                  color: "#FFFFFF",
                  lineHeight: 0.95,
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                {displayKpi}
              </div>
              <div style={{ fontSize: 16, color: "#CBD5E1", lineHeight: 1.48 }}>
                {kpiDesc}
              </div>
            </div>

            <div
              style={{
                borderRadius: 18,
                background: "rgba(255,255,255,0.045)",
                border: "1px solid rgba(255,255,255,0.14)",
                borderLeft: "4px solid #818CF8",
                padding: "22px 24px",
              }}
            >
              <div style={{ fontFamily: FONT_MONO, fontSize: 12, color: "#818CF8", letterSpacing: 2 }}>
                {principleEyebrow}
              </div>
              <div style={{ fontSize: 31, fontWeight: 800, color: "#FFFFFF", marginTop: 6 }}>
                {principleTitle}
              </div>
              <div style={{ fontSize: 17, color: "#CBD5E1", marginTop: 8, lineHeight: 1.55 }}>
                {principleLines.map((ln, idx) => (
                  <React.Fragment key={idx}>
                    {ln}
                    {idx < principleLines.length - 1 ? <br /> : null}
                  </React.Fragment>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </AtmosphericSpatialStage>
  );
};

/* ============================================================================
 * 4. SpatialParadigmDuel（3D 相对倾斜双舱 VS 范式对决舞台）
 * ============================================================================ */
export const SpatialParadigmDuelStage: React.FC<{ scene: DualScreenScene }> = ({
  scene,
}) => {
  const { localFrame, durFrames, fps } = useSceneTimeline(scene);
  const p = (scene.visual_payload || {}) as Record<string, unknown>;

  const oldSide =
    typeof p.old_side === "object" && p.old_side
      ? (p.old_side as Record<string, unknown>)
      : {
          tag: "SIDE A · LEGACY",
          badge: "× CONSTRAINED",
          title: String(p.left_title || "旧路径模式"),
          desc: "受限于传统结构约束的既有玩法",
          steps: ["现状", "瓶颈", "摩擦", "受限"],
          bullets: ["传统模式效率边际递减", "难以承载新一轮跃迁"],
        };

  const newSide =
    typeof p.new_side === "object" && p.new_side
      ? (p.new_side as Record<string, unknown>)
      : {
          tag: "SIDE B · NEW PARADIGM",
          badge: "BREAKTHROUGH ✓",
          title: String(p.right_title || "新范式破局"),
          desc: "通过底层重构打开全新增长空间",
          flow_start: "重构起点",
          flow_end: "高效闭环 ✓",
          bullets: ["系统级释放新效率边界", "重新定义行业长期定价权"],
        };

  const oldSteps = (oldSide.steps as string[]) || ["发起", "弹窗", "等待", "卡死"];
  const oldBullets = (oldSide.bullets as string[]) || [];
  const newBullets = (newSide.bullets as string[]) || [];
  const rightMeta = String(p.right_meta ?? "COMPARISON");

  const leftEnter = spring({ frame: localFrame, fps, config: { damping: 18, stiffness: 120 } });
  const rightEnter = spring({
    frame: Math.max(0, localFrame - 10),
    fps,
    config: { damping: 18, stiffness: 120 },
  });
  // 每 4 秒柔和扫光一次，长场景始终富有质感
  const sweepPhase = (localFrame % 120) / 120;
  const beamSweep = interpolate(sweepPhase, [0.15, 0.85], [-180, 560], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AtmosphericSpatialStage
      localFrame={localFrame}
      durationFrames={durFrames}
      primaryGlow="#E2B974"
      secondaryGlow="#5EEAD4"
    >
      <div
        style={{
          width: "100%",
          height: "100%",
          padding: "34px 44px 30px",
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
        }}
      >
        <EditorialHeader
          badge={scene.eyebrow || "03 · PARADIGM SHIFT"}
          badgeBg="#E2B974"
          title={scene.main_title}
          rightMeta={rightMeta}
          rightColor="#E2B974"
        />

        <div
          style={{
            flex: 1,
            display: "flex",
            alignItems: "center",
            gap: 24,
            perspective: 1300,
            marginTop: 18,
            position: "relative",
          }}
        >
          {/* 左舱：旧范式 */}
          <div
            style={{
              flex: 1,
              height: 492,
              borderRadius: 20,
              background: "linear-gradient(165deg, rgba(30,33,44,0.88), rgba(10,12,18,0.96))",
              border: "1px solid rgba(248,113,113,0.32)",
              boxShadow: "0 26px 60px rgba(0,0,0,0.6)",
              padding: "28px 28px",
              boxSizing: "border-box",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              opacity: leftEnter,
              transform: `translateX(${interpolate(leftEnter, [0, 1], [-40, 0])}px) rotateY(5deg)`,
            }}
          >
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#FCA5A5", letterSpacing: 1.4 }}>
                  {String(oldSide.tag || "OLD · HUMAN-IN-THE-LOOP")}
                </span>
                <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#F87171" }}>
                  {String(oldSide.badge || "× HIGH FRICTION")}
                </span>
              </div>
              <div style={{ fontSize: 33, fontWeight: 800, color: "#CBD5E1", marginTop: 10 }}>
                {String(oldSide.title || "事中步步审批")}
              </div>
              <div style={{ fontSize: 15.5, color: "#94A3B8", marginTop: 6 }}>
                {String(oldSide.desc || "")}
              </div>
            </div>

            <div
              style={{
                borderRadius: 14,
                background: "rgba(239,68,68,0.06)",
                border: "1px solid rgba(248,113,113,0.2)",
                padding: "22px 16px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                {oldSteps.slice(0, 4).map((step, i) => (
                  <React.Fragment key={`${step}_${i}`}>
                    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
                      <div
                        style={{
                          width: 44,
                          height: 44,
                          borderRadius: 12,
                          background: i >= 1 ? "rgba(239,68,68,0.18)" : "rgba(255,255,255,0.06)",
                          border: i >= 1 ? "1.5px solid #F87171" : "1px solid rgba(255,255,255,0.18)",
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "center",
                          fontFamily: FONT_MONO,
                          fontSize: 15,
                          fontWeight: 700,
                          color: i >= 1 ? "#FCA5A5" : "#CBD5E1",
                        }}
                      >
                        {i >= 1 ? "!" : "01"}
                      </div>
                      <span style={{ fontSize: 13.5, color: "#94A3B8", whiteSpace: "nowrap" }}>
                        {step}
                      </span>
                    </div>
                    {i < Math.min(oldSteps.length, 4) - 1 ? (
                      <div
                        style={{
                          flex: 1,
                          height: 1.5,
                          background: "rgba(248,113,113,0.35)",
                          marginBottom: 24,
                        }}
                      />
                    ) : null}
                  </React.Fragment>
                ))}
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {oldBullets.slice(0, 2).map((line, i) => (
                <div
                  key={i}
                  style={{
                    fontSize: 15.5,
                    color: "#94A3B8",
                    padding: "10px 14px",
                    borderRadius: 10,
                    background: "rgba(255,255,255,0.03)",
                    borderLeft: "3px solid rgba(248,113,113,0.5)",
                  }}
                >
                  {line}
                </div>
              ))}
            </div>
          </div>

          {/* 中央 VS 徽章 */}
          <div
            style={{
              width: 54,
              height: 54,
              borderRadius: 99,
              background: "linear-gradient(145deg, #1E2436, #0B0E17)",
              border: "1.5px solid rgba(226,185,116,0.65)",
              boxShadow: "0 0 28px rgba(226,185,116,0.22)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontFamily: FONT_NUM,
              fontSize: 20,
              fontWeight: 700,
              color: "#E2B974",
              flexShrink: 0,
              zIndex: 4,
            }}
          >
            VS
          </div>

          {/* 右舱：新范式 */}
          <div
            style={{
              flex: 1.08,
              height: 504,
              borderRadius: 20,
              background:
                "linear-gradient(155deg, rgba(226,185,116,0.18) 0%, rgba(15,19,32,0.96) 55%, rgba(94,234,212,0.14) 100%)",
              border: "1.5px solid rgba(226,185,116,0.72)",
              boxShadow: "0 34px 80px rgba(0,0,0,0.78), 0 0 42px rgba(226,185,116,0.14)",
              padding: "28px 28px",
              boxSizing: "border-box",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              position: "relative",
              overflow: "hidden",
              opacity: rightEnter,
              transform: `translateX(${interpolate(rightEnter, [0, 1], [40, 0])}px) rotateY(-5deg)`,
            }}
          >
            <div
              style={{
                position: "absolute",
                top: -80,
                left: beamSweep,
                width: 110,
                height: 680,
                background:
                  "linear-gradient(90deg, transparent, rgba(255,255,255,0.09), transparent)",
                transform: "rotate(20deg)",
                pointerEvents: "none",
              }}
            />

            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span
                  style={{
                    fontFamily: FONT_MONO,
                    fontSize: 13,
                    color: "#E2B974",
                    letterSpacing: 1.4,
                    fontWeight: 700,
                  }}
                >
                  {String(newSide.tag || "NEW · POLICY-AS-CODE")}
                </span>
                <span
                  style={{
                    fontFamily: FONT_MONO,
                    fontSize: 12,
                    color: "#06080E",
                    background: "#5EEAD4",
                    padding: "2px 9px",
                    borderRadius: 99,
                    fontWeight: 700,
                  }}
                >
                  {String(newSide.badge || "AUTONOMOUS ✓")}
                </span>
              </div>
              <div style={{ fontSize: 35, fontWeight: 800, color: "#FFFFFF", marginTop: 10 }}>
                {String(newSide.title || "事前不可变契约")}
              </div>
              <div style={{ fontSize: 15.5, color: "#CBD5E1", marginTop: 6 }}>
                {String(newSide.desc || "")}
              </div>
            </div>

            <div
              style={{
                borderRadius: 14,
                background: "rgba(94,234,212,0.08)",
                border: "1px solid rgba(94,234,212,0.34)",
                padding: "22px 20px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12 }}>
                <div
                  style={{
                    padding: "10px 14px",
                    borderRadius: 10,
                    background: "rgba(226,185,116,0.2)",
                    border: "1.5px solid #E2B974",
                    fontSize: 15,
                    fontWeight: 700,
                    color: "#FDE68A",
                    whiteSpace: "nowrap",
                  }}
                >
                  {String(newSide.flow_start || "一次签死护栏")}
                </div>
                <div
                  style={{
                    flex: 1,
                    height: 3,
                    borderRadius: 99,
                    background: "linear-gradient(90deg, #E2B974, #5EEAD4)",
                  }}
                />
                <div
                  style={{
                    padding: "10px 14px",
                    borderRadius: 10,
                    background: "rgba(94,234,212,0.2)",
                    border: "1.5px solid #5EEAD4",
                    fontSize: 15,
                    fontWeight: 700,
                    color: "#CCFBF1",
                    whiteSpace: "nowrap",
                  }}
                >
                  {String(newSide.flow_end || "0 弹窗高速闭环 ✓")}
                </div>
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {newBullets.slice(0, 2).map((line, i) => (
                <div
                  key={i}
                  style={{
                    fontSize: 15.5,
                    fontWeight: 600,
                    color: "#F8FAFC",
                    padding: "10px 14px",
                    borderRadius: 10,
                    background: "rgba(255,255,255,0.06)",
                    borderLeft: "3px solid #5EEAD4",
                  }}
                >
                  {line}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </AtmosphericSpatialStage>
  );
};

/**
 * 统一生产路由：把 4 套定版 Spatial 3D 组件及历史别名全部映射到无截图高阶空间舞台。
 * 恒定渲染为 1080x760 精确画幅，横屏右窗通过外层等比缩放 100% 还原。
 */
export const SpatialStageRouter: React.FC<{
  scene: DualScreenScene;
  theme?: BrandTheme;
}> = ({ scene }) => {
  switch (scene.component) {
    case "SpatialModalCascade":
    case "PopupStormVisual":
      return <SpatialModalCascadeStage scene={scene} />;
    case "SpatialProtocolChip":
    case "AnimatedFlowDiagram":
    case "TimelineEvolutionStage":
      return <SpatialProtocolChipStage scene={scene} />;
    case "EditorialDataBenchmark":
    case "AnimatedChartStage":
      return <EditorialDataBenchmarkStage scene={scene} />;
    case "SpatialParadigmDuel":
    case "SplitContrastStage":
    case "MetricCompareCard":
    case "KineticMagazineStage":
    default:
      return <SpatialParadigmDuelStage scene={scene} />;
  }
};
