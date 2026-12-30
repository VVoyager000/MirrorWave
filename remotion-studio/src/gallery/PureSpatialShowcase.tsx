import React from "react";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  Sequence,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const EXPO_OUT = Easing.bezier(0.16, 1, 0.3, 1);
const FONT_SANS = '"Noto Sans SC", "DengXian", "Segoe UI", sans-serif';
const FONT_NUM = '"DIN Next LT Pro", "Bahnschrift", "Consolas", sans-serif';
const FONT_MONO = '"Consolas", "DIN Next LT Pro", monospace';

/**
 * 纯原生电影级空间暗场舞台（100% 零原视频截图，杜绝上下屏重复）：
 * - Layer 0：深黑曜石底 + 动态双极体积光束 + 缓慢扫过的斜向棚拍轮廓光
 * - Layer 1：3D 透视建筑地平面网格（带径向渐隐，赋予前景卡片真实悬浮空间感）
 * - Layer 2：多景深微光散景粒子 + SVG 电影胶片细颗粒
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
  const fade = interpolate(localFrame, [0, 10], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const glowDriftX = interpolate(localFrame, [0, durationFrames], [-45, 55]);
  const sweepX = interpolate(localFrame, [0, durationFrames], [-320, 1380]);
  const gridShiftY = interpolate(localFrame, [0, durationFrames], [0, 36]);

  const particles = [
    { x: 110, y: 120, r: 2.2, speed: 0.45, alpha: 0.38 },
    { x: 280, y: 540, r: 3.1, speed: 0.3, alpha: 0.22 },
    { x: 460, y: 190, r: 1.8, speed: 0.6, alpha: 0.42 },
    { x: 640, y: 610, r: 2.8, speed: 0.35, alpha: 0.25 },
    { x: 830, y: 160, r: 2.0, speed: 0.55, alpha: 0.35 },
    { x: 960, y: 480, r: 3.5, speed: 0.25, alpha: 0.2 },
    { x: 190, y: 360, r: 1.6, speed: 0.7, alpha: 0.3 },
    { x: 740, y: 310, r: 2.4, speed: 0.4, alpha: 0.28 },
  ];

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
          background: `radial-gradient(ellipse 68% 58% at ${24 + glowDriftX * 0.08}% 14%, ${primaryGlow}2B 0%, transparent 62%), radial-gradient(ellipse 60% 52% at ${82 - glowDriftX * 0.06}% 86%, ${secondaryGlow}22 0%, transparent 60%)`,
        }}
      />

      {/* 斜向棚拍体积光束慢扫 */}
      <div
        style={{
          position: "absolute",
          top: -120,
          left: sweepX,
          width: 260,
          height: 1020,
          background:
            "linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.032) 50%, transparent 100%)",
          transform: "rotate(18deg)",
          pointerEvents: "none",
        }}
      />

      {/* 3D 透视建筑地平面网格（消除纯黑平底的单薄感） */}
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

      {/* 顶层微细坐标点阵 */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage:
            "radial-gradient(rgba(255,255,255,0.09) 1px, transparent 1px)",
          backgroundSize: "36px 36px",
          opacity: 0.28,
          WebkitMaskImage:
            "radial-gradient(ellipse 85% 75% at 50% 45%, rgba(0,0,0,1) 20%, transparent 90%)",
          maskImage:
            "radial-gradient(ellipse 85% 75% at 50% 45%, rgba(0,0,0,1) 20%, transparent 90%)",
        }}
      />

      {/* 景深散景尘埃光粒 */}
      <svg
        viewBox="0 0 1080 760"
        style={{ position: "absolute", inset: 0, width: "100%", height: "100%", pointerEvents: "none" }}
      >
        {particles.map((p, idx) => (
          <circle
            key={idx}
            cx={p.x + Math.sin(localFrame * 0.03 + idx) * 14}
            cy={p.y - localFrame * p.speed}
            r={p.r}
            fill={idx % 2 === 0 ? primaryGlow : secondaryGlow}
            opacity={p.alpha}
          />
        ))}
      </svg>

      {/* 极细胶片颗粒 */}
      <svg
        style={{
          position: "absolute",
          inset: 0,
          width: "100%",
          height: "100%",
          opacity: 0.048,
          pointerEvents: "none",
        }}
      >
        <filter id="pureSpatialGrain">
          <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="2" stitchTiles="stitch" />
        </filter>
        <rect width="100%" height="100%" filter="url(#pureSpatialGrain)" />
      </svg>

      {/* 边缘电影暗角 */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse 92% 88% at 50% 48%, transparent 54%, rgba(3,4,8,0.82) 100%)",
          pointerEvents: "none",
        }}
      />

      <div style={{ position: "relative", width: "100%", height: "100%" }}>{children}</div>
    </AbsoluteFill>
  );
};

/** 统一精炼顶栏（严格单行防换行） */
const EditorialHeader: React.FC<{
  badge: string;
  badgeBg: string;
  title: string;
  rightMeta: string;
  rightColor?: string;
}> = ({ badge, badgeBg, title, rightMeta, rightColor = "#71717A" }) => (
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
          fontSize: 27,
          fontWeight: 700,
          color: "#F8FAFC",
          letterSpacing: 0.3,
          whiteSpace: "nowrap",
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

/**
 * Beat 1 (0–4s)：3D 空间拟物弹窗雪崩（痛点具象化）
 * 彻底告别原视频截图，用 Apple / Stripe 级 3D 磨砂审批弹窗堆叠 + 右侧拥堵遥测面板，
 * 一秒讲清“步步弹窗确认 → 人类沦为人肉 API”。
 */
export const Beat1_SpatialModalCascade: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const dur = 120;

  const modals = [
    { id: "#01", action: "汇款审批 · Supplier UK", amount: "$4,200.00", delay: 4 },
    { id: "#02", action: "汇率锁单 · EUR → GBP", amount: "$12,850.00", delay: 14 },
    { id: "#03", action: "跨境结算 · Invoice #884", amount: "$6,490.00", delay: 24 },
    { id: "#04", action: "权限续签 · Payment Scope", amount: "$18,300.00", delay: 34 },
  ];

  const countVal = Math.round(
    interpolate(frame, [10, 82], [4, 37], {
      easing: EXPO_OUT,
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    })
  );
  const pulse = 0.55 + 0.45 * Math.sin(frame * 0.22);
  const camScale = interpolate(frame, [0, dur], [1.0, 1.035]);

  return (
    <AtmosphericSpatialStage
      localFrame={frame}
      durationFrames={dur}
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
          badge="01 · BOTTLENECK"
          badgeBg="#F87171"
          title="步步弹窗确认，正在把人类变成 Agent 的人肉 API"
          rightMeta="APPROVAL QUEUE"
          rightColor="#FCA5A5"
        />

        <div style={{ flex: 1, display: "flex", gap: 28, alignItems: "center", marginTop: 18 }}>
          {/* 左侧 60%：3D 景深层叠拟物弹窗雪崩舞台 */}
          <div
            style={{
              flex: 1.42,
              height: 500,
              position: "relative",
              perspective: 1100,
            }}
          >
            {/* 底部被堵死的 AI Agent 管道指示轨 */}
            <div
              style={{
                position: "absolute",
                left: 10,
                right: 26,
                bottom: 10,
                height: 54,
                borderRadius: 12,
                background: "rgba(239,68,68,0.08)",
                border: "1px solid rgba(248,113,113,0.32)",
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
                <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#FCA5A5", fontWeight: 700 }}>
                  AGENT PIPELINE BLOCKED · WAITING FOR HUMAN CLICK
                </span>
              </div>
              <span style={{ fontFamily: FONT_NUM, fontSize: 18, fontWeight: 700, color: "#F87171" }}>
                QUEUE FULL
              </span>
            </div>

            {/* 4 张依次弹出的 3D 玻璃审批弹窗 */}
            {modals.map((m, i) => {
              const sp = spring({
                frame: Math.max(0, frame - m.delay),
                fps,
                config: { damping: 16, stiffness: 135, mass: 0.85 },
              });
              const isFront = i === modals.length - 1;
              const offsetX = 12 + i * 32;
              const offsetY = 12 + i * 62;
              const scale = 0.88 + i * 0.04;
              const depthDim = isFront ? 1 : 0.62 + i * 0.1;

              return (
                <div
                  key={m.id}
                  style={{
                    position: "absolute",
                    left: offsetX,
                    top: offsetY,
                    width: 455,
                    borderRadius: 16,
                    background: isFront
                      ? "linear-gradient(160deg, rgba(30,34,48,0.96) 0%, rgba(13,16,24,0.98) 100%)"
                      : "linear-gradient(160deg, rgba(22,26,38,0.92) 0%, rgba(11,13,20,0.95) 100%)",
                    border: isFront
                      ? "1.5px solid rgba(248,113,113,0.72)"
                      : "1px solid rgba(255,255,255,0.16)",
                    boxShadow: isFront
                      ? "0 30px 70px rgba(0,0,0,0.78), 0 0 32px rgba(239,68,68,0.18)"
                      : "0 18px 40px rgba(0,0,0,0.55)",
                    padding: "18px 22px",
                    boxSizing: "border-box",
                    opacity: sp * depthDim,
                    transform: `translateY(${interpolate(sp, [0, 1], [-36, 0])}px) scale(${scale}) rotateY(7deg) rotateX(-2deg)`,
                  }}
                >
                  {/* 窗口顶栏点 + 请求编号 */}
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
                        APPROVAL REQUEST {m.id}
                      </span>
                    </div>
                    <span style={{ fontFamily: FONT_MONO, fontSize: 12, color: "#64748B" }}>
                      JUST NOW
                    </span>
                  </div>

                  {/* 操作内容与金额 */}
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "baseline",
                      marginTop: 14,
                    }}
                  >
                    <div style={{ fontSize: 20, fontWeight: 700, color: "#F8FAFC" }}>{m.action}</div>
                    <div
                      style={{
                        fontFamily: FONT_NUM,
                        fontSize: 24,
                        fontWeight: 700,
                        color: "#E2B974",
                      }}
                    >
                      {m.amount}
                    </div>
                  </div>

                  {/* 底部操作按钮条 */}
                  <div style={{ display: "flex", gap: 12, marginTop: 16 }}>
                    <div
                      style={{
                        flex: 1,
                        height: 36,
                        borderRadius: 8,
                        background: "rgba(255,255,255,0.05)",
                        border: "1px solid rgba(255,255,255,0.12)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontSize: 14,
                        color: "#94A3B8",
                        fontWeight: 600,
                      }}
                    >
                      Reject 拒绝
                    </div>
                    <div
                      style={{
                        flex: 1.35,
                        height: 36,
                        borderRadius: 8,
                        background: isFront
                          ? "linear-gradient(90deg, #DC2626, #EF4444)"
                          : "rgba(239,68,68,0.28)",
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
                      ✓ Approve 人工批准
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* 右侧 40%：高反差遥测数据 + 核心论断卡 */}
          <div style={{ flex: 1, height: 500, display: "flex", flexDirection: "column", gap: 18 }}>
            <div
              style={{
                flex: 1.15,
                borderRadius: 18,
                background:
                  "linear-gradient(160deg, rgba(239,68,68,0.16) 0%, rgba(14,17,26,0.94) 68%)",
                border: "1px solid rgba(248,113,113,0.42)",
                boxShadow: "0 24px 55px rgba(0,0,0,0.62)",
                padding: "24px 26px",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontFamily: FONT_MONO, fontSize: 12, color: "#FCA5A5", letterSpacing: 1.5 }}>
                  FATIGUE TELEMETRY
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
                  CRITICAL
                </span>
              </div>

              <div>
                <div style={{ display: "flex", alignItems: "baseline", gap: 10 }}>
                  <span
                    style={{
                      fontFamily: FONT_NUM,
                      fontSize: 82,
                      fontWeight: 300,
                      color: "#FFFFFF",
                      lineHeight: 0.95,
                      fontVariantNumeric: "tabular-nums",
                    }}
                  >
                    {countVal}
                  </span>
                  <span style={{ fontSize: 22, color: "#FCA5A5", fontWeight: 700 }}>次 / 小时</span>
                </div>
                <div style={{ fontSize: 16, color: "#CBD5E1", marginTop: 10 }}>
                  高频人工二次确认直接触发“盲点审批”
                </div>
              </div>

              {/* 拥堵负载刻度条 */}
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, color: "#94A3B8", marginBottom: 6 }}>
                  <span>用户注意力过载指数</span>
                  <span style={{ fontFamily: FONT_NUM, color: "#F87171", fontWeight: 700 }}>92%</span>
                </div>
                <div style={{ height: 8, borderRadius: 99, background: "rgba(255,255,255,0.08)", overflow: "hidden" }}>
                  <div
                    style={{
                      width: `${interpolate(frame, [8, 70], [18, 92], { easing: EXPO_OUT, extrapolateRight: "clamp" })}%`,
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
              <div style={{ fontFamily: FONT_MONO, fontSize: 12, color: "#E2B974", letterSpacing: 1.8 }}>
                KEY DIAGNOSIS
              </div>
              <div style={{ fontSize: 25, fontWeight: 800, color: "#FFFFFF", marginTop: 6, lineHeight: 1.32 }}>
                省心自动化沦为“点同意流水线”
              </div>
              <div style={{ fontSize: 16, color: "#94A3B8", marginTop: 8, lineHeight: 1.5 }}>
                当弹窗频率超过认知阈值，确认按钮不再保护安全，只剩形式主义。
              </div>
            </div>
          </div>
        </div>
      </div>
    </AtmosphericSpatialStage>
  );
};

/**
 * Beat 2 (4–8s)：3D 实体契约芯片与光流管线（机制拆解 · 100% 原生图形零截图）
 */
export const Beat2_SpatialProtocolChip: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const dur = 120;

  const lockProg = interpolate(frame, [14, 54], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const camTilt = interpolate(frame, [0, dur], [-3.5, 2.5]);
  const comet = (frame % 38) / 38;

  const rules = [
    { text: "单笔硬上限 ≤ $50,000", delay: 20 },
    { text: "收款人密码学白名单验签", delay: 30 },
    { text: "护栏内执行 0 弹窗全自动", delay: 40 },
  ];

  return (
    <AtmosphericSpatialStage
      localFrame={frame}
      durationFrames={dur}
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
          badge="02 · ARCHITECTURE"
          badgeBg="#818CF8"
          title="破局架构：用「不可变锁定协议」取代事中弹窗"
          rightMeta="0ms HUMAN LATENCY"
          rightColor="#5EEAD4"
        />

        {/* 中央 3D 透视三节点光流架构 */}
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
            {/* 双轨光流 SVG */}
            <svg
              viewBox="0 0 992 430"
              style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
            >
              <defs>
                <linearGradient id="fiberStream" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%" stopColor="#818CF8" />
                  <stop offset="50%" stopColor="#E2B974" />
                  <stop offset="100%" stopColor="#5EEAD4" />
                </linearGradient>
              </defs>

              {/* 已废除的旧审批弧线 */}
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
                × LEGACY 8-STEP MANUAL APPROVAL (DEPRECATED)
              </text>

              {/* 主光流总线 */}
              <line x1="228" y1="225" x2="764" y2="225" stroke="rgba(129,140,248,0.22)" strokeWidth="2.5" />
              <line
                x1="228"
                y1="225"
                x2={228 + 536 * lockProg}
                y2="225"
                stroke="url(#fiberStream)"
                strokeWidth="3.5"
              />
              {lockProg > 0.6 ? (
                <>
                  <circle cx={228 + comet * 536} cy={225} r="10" fill="rgba(94,234,212,0.22)" />
                  <circle cx={228 + comet * 536} cy={225} r="4.5" fill="#FFFFFF" />
                </>
              ) : null}
            </svg>

            {/* 节点 1：AI Agent 规划端 */}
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
                  01 // CALLER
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
                <div style={{ fontFamily: FONT_NUM, fontSize: 34, fontWeight: 700, color: "#FFFFFF" }}>
                  AI Agent
                </div>
                <div style={{ fontSize: 15, color: "#94A3B8", marginTop: 6, lineHeight: 1.45 }}>
                  自主拆解任务、核对账单并组装付款意图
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
                STATUS · INTENT READY
              </div>
            </div>

            {/* 节点 2（核心 Z 轴抬升）：实体不可变契约芯片 */}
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
                  02 // IMMUTABLE PROTOCOL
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
                  LOCKED ✓
                </div>
              </div>

              <div>
                <div style={{ fontSize: 31, fontWeight: 800, color: "#FFFFFF" }}>不可变锁定协议</div>
                <div style={{ fontFamily: FONT_MONO, fontSize: 12, color: "#94A3B8", marginTop: 4 }}>
                  HASH 0x9F4A···E2C1 · USER PRE-SIGNED
                </div>
              </div>

              {/* 3 条带实体状态拨片的护栏规则 */}
              <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
                {rules.map((r, i) => {
                  const toggleSp = spring({
                    frame: Math.max(0, frame - r.delay),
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
                      <span style={{ fontSize: 15, fontWeight: 600, color: "#F8FAFC" }}>{r.text}</span>
                      <div
                        style={{
                          width: 30,
                          height: 16,
                          borderRadius: 99,
                          background: "#14B8A6",
                          padding: 2,
                          boxSizing: "border-box",
                          display: "flex",
                          justifyContent: "flex-end",
                        }}
                      >
                        <div style={{ width: 12, height: 12, borderRadius: 99, background: "#FFFFFF" }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* 节点 3：纯原生金融清算微终端（彻底移除 Wise 截图） */}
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
                  03 // SETTLEMENT
                </span>
                <span style={{ fontFamily: FONT_MONO, fontSize: 11, color: "#5EEAD4" }}>LIVE</span>
              </div>

              <div>
                <div style={{ fontSize: 27, fontWeight: 800, color: "#FFFFFF" }}>清算执行层</div>
                <div style={{ fontSize: 15, color: "#94A3B8", marginTop: 6 }}>
                  护栏校验通过后毫秒级自动划转
                </div>
              </div>

              {/* 原生极简结算凭条微件 */}
              <div
                style={{
                  borderRadius: 10,
                  background: "rgba(94,234,212,0.08)",
                  border: "1px solid rgba(94,234,212,0.3)",
                  padding: "10px 12px",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", fontFamily: FONT_MONO, fontSize: 12, color: "#99F6E4" }}>
                  <span>EUR → GBP</span>
                  <span>SETTLED ✓</span>
                </div>
                <div style={{ fontFamily: FONT_NUM, fontSize: 22, fontWeight: 700, color: "#FFFFFF", marginTop: 2 }}>
                  €12,850.00
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* 底部四联遥测指标带 */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(4, 1fr)",
            gap: 14,
            borderTop: "1px solid rgba(255,255,255,0.1)",
            paddingTop: 14,
          }}
        >
          {[
            { k: "人工打断次数", v: "8 → 1 次" },
            { k: "审批等待延迟", v: "0 ms" },
            { k: "风控执行层级", v: "底层合约强制" },
            { k: "权限越界概率", v: "结构性归零" },
          ].map((m) => (
            <div key={m.k}>
              <div style={{ fontSize: 13, color: "#71717A" }}>{m.k}</div>
              <div style={{ fontFamily: FONT_NUM, fontSize: 22, fontWeight: 700, color: "#F8FAFC", marginTop: 2 }}>
                {m.v}
              </div>
            </div>
          ))}
        </div>
      </div>
    </AtmosphericSpatialStage>
  );
};

/**
 * Beat 3 (8–12s)：彭博 / Stripe 级双栏复合数据舞台（已修齐所有排版细节）
 */
export const Beat3_EditorialDataBenchmark: React.FC = () => {
  const frame = useCurrentFrame();
  const dur = 120;
  const drawProg = interpolate(frame, [4, 54], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const camZoom = interpolate(frame, [0, dur], [1.0, 1.035]);
  const pctVal = (96.0 * drawProg).toFixed(1);

  const pathD = "M 55 315 C 165 305, 240 265, 315 235 C 405 198, 465 82, 560 58";
  const areaD = `${pathD} L 560 365 L 55 365 Z`;

  return (
    <AtmosphericSpatialStage
      localFrame={frame}
      durationFrames={dur}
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
          badge="03 · BENCHMARK"
          badgeBg="#5EEAD4"
          title="协议锁定范式带来的效率与安全双重跃升"
          rightMeta="FIG. 03"
        />

        <div style={{ flex: 1, display: "flex", gap: 26, marginTop: 20, alignItems: "stretch" }}>
          {/* 左侧 62%：精密面积折线图 */}
          <div
            style={{
              flex: 1.6,
              borderRadius: 18,
              background: "rgba(12, 16, 26, 0.82)",
              border: "1px solid rgba(255,255,255,0.12)",
              boxShadow: "0 24px 60px rgba(0,0,0,0.55)",
              padding: "20px 22px 14px",
              display: "flex",
              flexDirection: "column",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
              <span style={{ fontSize: 16, color: "#CBD5E1", fontWeight: 600 }}>
                端到端自动化无中断完成率曲线（%）
              </span>
              <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#818CF8" }}>
                ● PROTOCOL LOCKED
              </span>
            </div>

            <div style={{ flex: 1 }}>
              <svg viewBox="0 0 600 400" style={{ width: "100%", height: "100%" }}>
                <defs>
                  <linearGradient id="pureAreaGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#818CF8" stopOpacity="0.38" />
                    <stop offset="100%" stopColor="#818CF8" stopOpacity="0.02" />
                  </linearGradient>
                  <clipPath id="pureAreaClip">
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

                {/* 极轻底部柱影增强层次感 */}
                {[
                  { x: 55, h: 50 },
                  { x: 315, h: 130 },
                  { x: 560, h: 307 },
                ].map((b, idx) => (
                  <rect
                    key={idx}
                    x={b.x - 18}
                    y={365 - b.h * drawProg}
                    width={36}
                    height={b.h * drawProg}
                    rx={4}
                    fill={idx === 2 ? "rgba(226,185,116,0.14)" : "rgba(255,255,255,0.035)"}
                  />
                ))}

                <path d={areaD} fill="url(#pureAreaGrad)" clipPath="url(#pureAreaClip)" />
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
                  { x: 55, y: 315, v: "18%", lbl: "传统人工" },
                  { x: 315, y: 235, v: "34%", lbl: "弹窗 AI" },
                  { x: 560, y: 58, v: "96%", lbl: "协议锁定", hero: true },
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
                      fontSize="16"
                      fontWeight={pt.hero ? "700" : "500"}
                    >
                      {pt.lbl}
                    </text>
                  </g>
                ))}
              </svg>
            </div>
          </div>

          {/* 右侧 38%：复合数据指标 + 终极法则卡 */}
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
                  PEAK EFFICIENCY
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
                  ×5.3 ↑
                </span>
              </div>
              <div
                style={{
                  fontFamily: FONT_NUM,
                  fontSize: 74,
                  fontWeight: 300,
                  color: "#FFFFFF",
                  lineHeight: 0.95,
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                {pctVal}%
              </div>
              <div style={{ fontSize: 16, color: "#CBD5E1", lineHeight: 1.48 }}>
                多步金融任务零弹窗自动闭环率，彻底消除人工审批疲劳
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
                CORE PRINCIPLE
              </div>
              <div style={{ fontSize: 32, fontWeight: 800, color: "#FFFFFF", marginTop: 6 }}>
                协议大于智能
              </div>
              <div style={{ fontSize: 17, color: "#CBD5E1", marginTop: 8, lineHeight: 1.55 }}>
                把控制权还给人类，
                <br />
                把自由度赋予机器。
              </div>
            </div>
          </div>
        </div>
      </div>
    </AtmosphericSpatialStage>
  );
};

/**
 * Beat 4 (12–16s)：3D 双舱范式对决（新旧方案高对比视觉升华）
 */
export const Beat4_SpatialParadigmDuel: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const dur = 120;

  const leftEnter = spring({ frame, fps, config: { damping: 18, stiffness: 120 } });
  const rightEnter = spring({ frame: Math.max(0, frame - 10), fps, config: { damping: 18, stiffness: 120 } });
  const beamSweep = interpolate(frame, [22, 95], [-180, 520], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AtmosphericSpatialStage
      localFrame={frame}
      durationFrames={dur}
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
          badge="04 · PARADIGM SHIFT"
          badgeBg="#E2B974"
          title="金融级 AI 产品分水岭：事中审批 vs 事前契约"
          rightMeta="COMPARISON"
          rightColor="#E2B974"
        />

        {/* 3D 相对倾斜双舱舞台 */}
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
          {/* 左舱：旧范式（冷暗低饱和） */}
          <div
            style={{
              flex: 1,
              height: 492,
              borderRadius: 20,
              background: "linear-gradient(165deg, rgba(30,33,44,0.86), rgba(10,12,18,0.95))",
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
                  OLD · HUMAN-IN-THE-LOOP
                </span>
                <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#F87171" }}>× HIGH FRICTION</span>
              </div>
              <div style={{ fontSize: 34, fontWeight: 800, color: "#CBD5E1", marginTop: 10 }}>
                事中步步审批
              </div>
              <div style={{ fontSize: 16, color: "#94A3B8", marginTop: 6 }}>
                把风控压力全部转嫁给终端用户的点击确认
              </div>
            </div>

            {/* 视觉示意：4 节点阻塞链路 */}
            <div
              style={{
                borderRadius: 14,
                background: "rgba(239,68,68,0.06)",
                border: "1px solid rgba(248,113,113,0.2)",
                padding: "22px 18px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                {["发起", "弹窗", "等待", "卡死"].map((step, i) => (
                  <React.Fragment key={step}>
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
                      <span style={{ fontSize: 14, color: "#94A3B8" }}>{step}</span>
                    </div>
                    {i < 3 ? (
                      <div style={{ flex: 1, height: 1.5, background: "rgba(248,113,113,0.35)", marginBottom: 24 }} />
                    ) : null}
                  </React.Fragment>
                ))}
              </div>
            </div>

            {/* 底部三标签 */}
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {[
                "单任务平均打断 8 次，体验支离破碎",
                "盲目点击“同意”，真实风险反而被掩盖",
              ].map((line, i) => (
                <div
                  key={i}
                  style={{
                    fontSize: 16,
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

          {/* 中央金属感 VS 分割徽章 */}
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

          {/* 右舱：新范式（香槟金 + 翠青高光主舱） */}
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
            {/* 玻璃扫光 */}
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
                <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#E2B974", letterSpacing: 1.4, fontWeight: 700 }}>
                  NEW · POLICY-AS-CODE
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
                  AUTONOMOUS ✓
                </span>
              </div>
              <div style={{ fontSize: 36, fontWeight: 800, color: "#FFFFFF", marginTop: 10 }}>
                事前不可变契约
              </div>
              <div style={{ fontSize: 16, color: "#CBD5E1", marginTop: 6 }}>
                先在底层签死硬性边界，护栏内彻底放手给 AI 全速执行
              </div>
            </div>

            {/* 视觉示意：单次签约直通高速轨道 */}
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
                  一次签死护栏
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
                  0 弹窗高速闭环 ✓
                </div>
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {[
                "密码学边界兜底，AI 越权在系统层根本无法发生",
                "从“伺候 AI 点按钮”跃迁为“规模化自治代理”",
              ].map((line, i) => (
                <div
                  key={i}
                  style={{
                    fontSize: 16,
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

export const PureSpatial16sReel: React.FC = () => {
  const { fps } = useVideoConfig();
  const beat = 4 * fps; // 4s per beat = 120 frames
  return (
    <AbsoluteFill style={{ backgroundColor: "#06080E" }}>
      <Sequence from={0} durationInFrames={beat}>
        <Beat1_SpatialModalCascade />
      </Sequence>
      <Sequence from={beat} durationInFrames={beat}>
        <Beat2_SpatialProtocolChip />
      </Sequence>
      <Sequence from={beat * 2} durationInFrames={beat}>
        <Beat3_EditorialDataBenchmark />
      </Sequence>
      <Sequence from={beat * 3} durationInFrames={beat}>
        <Beat4_SpatialParadigmDuel />
      </Sequence>
    </AbsoluteFill>
  );
};
