import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BrandTheme, FONT_STACK } from "../themes";
import { DualScreenScene } from "../types";
import { DynamicCard } from "./DynamicCards";

interface StageProps {
  scene: DualScreenScene;
  theme: BrandTheme;
  compact?: boolean;
}

/**
 * 科技架构动态图解风统一舞台外壳：
 * - 缓慢流动的紫青极光径向光晕（告别死黑纯色方块）
 * - 极克制建筑点阵微网格 + 轻微推镜头呼吸感
 * - 底部微妙律动声波条
 */
const AmbientTechFrame: React.FC<{
  theme: BrandTheme;
  eyebrow?: string;
  title: string;
  localFrame: number;
  durationFrames: number;
  compact?: boolean;
  children: React.ReactNode;
}> = ({ theme, eyebrow, title, localFrame, durationFrames, compact, children }) => {
  const { fps } = useVideoConfig();
  const enter = spring({
    frame: localFrame,
    fps,
    config: { damping: 16, stiffness: 110 },
  });
  const fade = interpolate(localFrame, [0, 10], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const camScale = interpolate(
    localFrame,
    [0, Math.max(30, durationFrames)],
    [1.0, 1.028],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const orbX = 20 + Math.sin(localFrame / 35) * 18;
  const orbY = 18 + Math.cos(localFrame / 42) * 14;

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        borderRadius: 28,
        background: "#0B0E1A",
        border: `2px solid ${theme.cardBorder}`,
        boxShadow: "0 24px 64px rgba(0, 0, 0, 0.65)",
        position: "relative",
        overflow: "hidden",
        fontFamily: FONT_STACK,
        opacity: fade,
      }}
    >
      {/* 动态紫青极光呼吸层 */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: `radial-gradient(circle at ${orbX}% ${orbY}%, rgba(168,130,255,0.22), transparent 52%), radial-gradient(circle at ${100 - orbX}% ${100 - orbY}%, rgba(94,234,212,0.16), transparent 50%)`,
        }}
      />
      {/* 科技建筑微点阵网格 */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage:
            "radial-gradient(rgba(255,255,255,0.09) 1.2px, transparent 1.2px)",
          backgroundSize: "28px 28px",
          opacity: 0.55,
        }}
      />
      {/* 顶部发光微条 */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 4,
          background: `linear-gradient(90deg, ${theme.accentPrimary}, ${theme.accentSecondary})`,
        }}
      />

      {/* 内部微推镜头内容层 */}
      <div
        style={{
          position: "relative",
          width: "100%",
          height: "100%",
          padding: compact ? "28px 30px 24px" : "34px 40px 26px",
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          transform: `scale(${camScale}) translateY(${interpolate(enter, [0, 1], [14, 0])}px)`,
        }}
      >
        {/* 顶栏 Eyebrow + 标题 */}
        <div
          style={{
            display: "flex",
            alignItems: "baseline",
            justifyContent: "space-between",
            marginBottom: compact ? 16 : 20,
          }}
        >
          <div>
            {eyebrow ? (
              <div
                style={{
                  fontSize: compact ? 17 : 19,
                  fontWeight: 800,
                  letterSpacing: 3,
                  color: theme.accentSecondary,
                  textTransform: "uppercase",
                  marginBottom: 6,
                }}
              >
                {eyebrow}
              </div>
            ) : null}
            <div
              style={{
                fontSize: compact ? 40 : 48,
                fontWeight: 900,
                color: "#FFFFFF",
                lineHeight: 1.15,
              }}
            >
              {title}
            </div>
          </div>

          {/* 右上角微妙声波律动装饰 */}
          <div style={{ display: "flex", alignItems: "flex-end", gap: 4, height: 28 }}>
            {[0, 1, 2, 3, 4].map((b) => {
              const h = 8 + Math.abs(Math.sin(localFrame * 0.22 + b * 1.15)) * 20;
              return (
                <div
                  key={b}
                  style={{
                    width: 4,
                    height: h,
                    borderRadius: 99,
                    background: b % 2 === 0 ? theme.accentPrimary : theme.accentSecondary,
                    opacity: 0.8,
                  }}
                />
              );
            })}
          </div>
        </div>

        {/* 主视觉图形舞台 */}
        <div style={{ flex: 1, position: "relative", minHeight: 0 }}>{children}</div>
      </div>
    </div>
  );
};

/**
 * 1. PopupStormVisual：痛点具象隐喻演出（弹窗轰炸 + 审批疲劳仪表飙红）
 */
const PopupStormVisual: React.FC<StageProps> = ({ scene, theme, compact }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const startFrame = Math.round((scene.start_ms / 1000) * fps);
  const durFrames = Math.max(30, Math.round(((scene.end_ms - scene.start_ms) / 1000) * fps));
  const localFrame = Math.max(0, frame - startFrame);

  const payload = scene.visual_payload || {};
  const popups = (payload.popups as string[]) || [
    "批准读取银行账户余额？",
    "批准扫描供应商发票？",
    "批准核对收款人 IBAN？",
    "批准调用外部支付 API？",
    "批准发起跨境汇款？",
    "批准二次身份验证？",
    "批准覆盖风控提示？",
    "最终人工点击确认？",
  ];

  // 弹窗随时间连续爆发叠加
  const interval = Math.max(8, Math.floor((durFrames * 0.72) / popups.length));
  const visibleCount = Math.min(popups.length, Math.floor(localFrame / interval) + 1);
  const fatiguePct = Math.min(
    99,
    Math.round(interpolate(localFrame, [0, durFrames * 0.78], [14, 98], { extrapolateRight: "clamp" }))
  );

  // 预设错落坐标，营造真实弹窗层层叠爆压迫感
  const coords = [
    { x: 4, y: 4, rot: -2.2 },
    { x: 42, y: 10, rot: 1.8 },
    { x: 14, y: 24, rot: -1.4 },
    { x: 46, y: 31, rot: 2.3 },
    { x: 8, y: 45, rot: -2.0 },
    { x: 40, y: 50, rot: 1.5 },
    { x: 18, y: 63, rot: -1.1 },
    { x: 32, y: 34, rot: 0.0 }, // 最终压轴红警大窗居中
  ];

  return (
    <AmbientTechFrame
      theme={theme}
      eyebrow={scene.eyebrow || "APPROVAL OVERLOAD"}
      title={scene.main_title}
      localFrame={localFrame}
      durationFrames={durFrames}
      compact={compact}
    >
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column" }}>
        {/* 弹窗轰炸舞台 */}
        <div style={{ flex: 1, position: "relative" }}>
          {popups.slice(0, visibleCount).map((label, idx) => {
            const spawnF = idx * interval;
            const s = spring({
              frame: localFrame - spawnF,
              fps,
              config: { damping: 12, stiffness: 190, mass: 0.6 },
            });
            const pos = coords[idx % coords.length];
            const isCritical = idx >= popups.length - 2;
            const isLatest = idx === visibleCount - 1;

            return (
              <div
                key={idx}
                style={{
                  position: "absolute",
                  left: `${pos.x}%`,
                  top: `${pos.y}%`,
                  width: compact ? "54%" : "52%",
                  borderRadius: 16,
                  background: isCritical
                    ? "linear-gradient(135deg, rgba(127,29,29,0.96), rgba(30,15,24,0.98))"
                    : "rgba(22, 27, 46, 0.96)",
                  border: `2px solid ${
                    isCritical
                      ? "#F87171"
                      : isLatest
                      ? theme.accentPrimary
                      : "rgba(148,163,184,0.35)"
                  }`,
                  boxShadow: isLatest
                    ? "0 18px 42px rgba(239,68,68,0.35)"
                    : "0 12px 28px rgba(0,0,0,0.5)",
                  padding: compact ? "14px 18px" : "16px 20px",
                  transform: `scale(${interpolate(s, [0, 1], [0.7, 1])}) rotate(${pos.rot}deg)`,
                  zIndex: idx + 1,
                }}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    marginBottom: 8,
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <div
                      style={{
                        width: 10,
                        height: 10,
                        borderRadius: 99,
                        background: isCritical ? "#EF4444" : "#F59E0B",
                      }}
                    />
                    <span
                      style={{
                        fontSize: compact ? 15 : 17,
                        fontWeight: 800,
                        color: isCritical ? "#FCA5A5" : "#FCD34D",
                        letterSpacing: 1,
                      }}
                    >
                      STEP 0{idx + 1} · ACTION REQUIRED
                    </span>
                  </div>
                  <span
                    style={{
                      fontSize: compact ? 14 : 16,
                      fontWeight: 900,
                      color: "#0B0E1A",
                      background: isCritical ? "#F87171" : "#4ADE80",
                      padding: "3px 12px",
                      borderRadius: 99,
                    }}
                  >
                    Approve ✓
                  </span>
                </div>
                <div
                  style={{
                    fontSize: compact ? 22 : 26,
                    fontWeight: 800,
                    color: "#FFFFFF",
                    lineHeight: 1.25,
                  }}
                >
                  {label}
                </div>
              </div>
            );
          })}
        </div>

        {/* 底部实时疲劳度仪表条 */}
        <div
          style={{
            marginTop: 12,
            background: "rgba(15, 23, 42, 0.88)",
            border: "1.5px solid rgba(248, 113, 113, 0.45)",
            borderRadius: 16,
            padding: compact ? "12px 18px" : "14px 22px",
            display: "flex",
            alignItems: "center",
            gap: 18,
          }}
        >
          <div style={{ minWidth: compact ? 150 : 180 }}>
            <div style={{ fontSize: 15, fontWeight: 700, color: "#FCA5A5", letterSpacing: 1 }}>
              APPROVAL FATIGUE
            </div>
            <div style={{ fontSize: compact ? 24 : 28, fontWeight: 900, color: "#FFFFFF" }}>
              已拦截 <span style={{ color: "#F87171" }}>{visibleCount}</span> 次人肉审批
            </div>
          </div>
          <div
            style={{
              flex: 1,
              height: 18,
              borderRadius: 99,
              background: "rgba(255,255,255,0.1)",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                width: `${fatiguePct}%`,
                height: "100%",
                borderRadius: 99,
                background:
                  fatiguePct > 70
                    ? "linear-gradient(90deg, #F59E0B, #EF4444)"
                    : "linear-gradient(90deg, #A882FF, #F59E0B)",
              }}
            />
          </div>
          <div
            style={{
              fontSize: compact ? 30 : 36,
              fontWeight: 900,
              color: fatiguePct > 70 ? "#F87171" : "#FCD34D",
              minWidth: 82,
              textAlign: "right",
            }}
          >
            {fatiguePct}%
          </div>
        </div>
      </div>
    </AmbientTechFrame>
  );
};

/**
 * 2. AnimatedFlowDiagram：动态 SVG 架构拓扑流（前半红闪阻塞 → 后半青紫协议锁落闸全自动直通）
 */
const AnimatedFlowDiagram: React.FC<StageProps> = ({ scene, theme, compact }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const startFrame = Math.round((scene.start_ms / 1000) * fps);
  const durFrames = Math.max(30, Math.round(((scene.end_ms - scene.start_ms) / 1000) * fps));
  const localFrame = Math.max(0, frame - startFrame);

  // 前 45% 演示旧架构红色卡顿，后 55% 切换不可变协议锁落闸高速直通
  const switchFrame = Math.round(durFrames * 0.45);
  const isLockedMode = localFrame >= switchFrame;
  const lockSpring = isLockedMode
    ? spring({
        frame: localFrame - switchFrame,
        fps,
        config: { damping: 13, stiffness: 150 },
      })
    : 0;

  // 光脉冲位置（0 -> 1 循环流动）
  const pulse1 = ((localFrame % 36) / 36);
  const pulse2 = (((localFrame + 18) % 36) / 36);

  const payload = scene.visual_payload || {};
  const leftNode = (payload.left_node as string) || "AI Agent";
  const rightNode = (payload.right_node as string) || "Wise 支付执行";
  const oldMid = (payload.old_mid as string) || "人类反复审批";
  const newMid = (payload.new_mid as string) || "不可变锁定协议";

  return (
    <AmbientTechFrame
      theme={theme}
      eyebrow={scene.eyebrow || "ARCHITECTURE TOPOLOGY"}
      title={scene.main_title}
      localFrame={localFrame}
      durationFrames={durFrames}
      compact={compact}
    >
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column" }}>
        {/* 状态切换提示灯 */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            marginBottom: 10,
          }}
        >
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 10,
              padding: "8px 18px",
              borderRadius: 99,
              background: isLockedMode
                ? "rgba(94, 234, 212, 0.14)"
                : "rgba(239, 68, 68, 0.16)",
              border: `1.5px solid ${isLockedMode ? "#5EEAD4" : "#F87171"}`,
              color: isLockedMode ? "#5EEAD4" : "#FCA5A5",
              fontSize: compact ? 18 : 22,
              fontWeight: 800,
            }}
          >
            <span
              style={{
                width: 10,
                height: 10,
                borderRadius: 99,
                background: isLockedMode ? "#5EEAD4" : "#EF4444",
              }}
            />
            {isLockedMode
              ? "新范式 · 协议锁死边界 → 全自动直通"
              : "旧范式 · 步步卡在人类节点 → 队列阻塞"}
          </div>
          <div style={{ fontSize: 18, fontWeight: 700, color: theme.textSecondary }}>
            {isLockedMode ? "LATENCY: 0 人工打断" : "STATUS: BLOCKED ×"}
          </div>
        </div>

        {/* 核心 SVG 拓扑图 */}
        <div style={{ flex: 1, position: "relative" }}>
          <svg
            viewBox="0 0 920 390"
            style={{ width: "100%", height: "100%", overflow: "visible" }}
          >
            <defs>
              <linearGradient id="flowCyan" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#A882FF" />
                <stop offset="100%" stopColor="#5EEAD4" />
              </linearGradient>
              <linearGradient id="flowRed" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#F59E0B" />
                <stop offset="100%" stopColor="#EF4444" />
              </linearGradient>
              <filter id="glowSoft" x="-30%" y="-30%" width="160%" height="160%">
                <feGaussianBlur stdDeviation="6" result="blur" />
                <feMerge>
                  <feMergeNode in="blur" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
            </defs>

            {/* 连接主轨：左 -> 中 -> 右 */}
            <path
              d="M 215 195 L 345 195"
              stroke={isLockedMode ? "url(#flowCyan)" : "url(#flowRed)"}
              strokeWidth="6"
              strokeDasharray={isLockedMode ? "none" : "14 10"}
              fill="none"
            />
            <path
              d="M 575 195 L 705 195"
              stroke={isLockedMode ? "url(#flowCyan)" : "rgba(255,255,255,0.16)"}
              strokeWidth="6"
              strokeDasharray={isLockedMode ? "none" : "10 12"}
              fill="none"
            />

            {/* 流动光脉冲球 */}
            {!isLockedMode ? (
              <>
                {/* 阻塞态：光球卡在中间节点左侧反复撞墙 */}
                <circle
                  cx={215 + pulse1 * 115}
                  cy={195}
                  r={10}
                  fill="#F87171"
                  filter="url(#glowSoft)"
                />
                <circle
                  cx={215 + pulse2 * 115}
                  cy={195}
                  r={7}
                  fill="#FCD34D"
                  opacity={0.8}
                />
              </>
            ) : (
              <>
                {/* 直通态：光脉冲高速穿梭全链路 */}
                <circle
                  cx={215 + pulse1 * 490}
                  cy={195}
                  r={11}
                  fill="#5EEAD4"
                  filter="url(#glowSoft)"
                />
                <circle
                  cx={215 + pulse2 * 490}
                  cy={195}
                  r={8}
                  fill="#A882FF"
                  filter="url(#glowSoft)"
                />
              </>
            )}

            {/* 左侧节点：AI Agent */}
            <g transform="translate(25, 115)">
              <rect
                width="190"
                height="160"
                rx="22"
                fill="#14192D"
                stroke="#A882FF"
                strokeWidth="3"
              />
              <text
                x="95"
                y="56"
                textAnchor="middle"
                fill="#A882FF"
                fontSize="18"
                fontWeight="800"
              >
                AUTONOMOUS
              </text>
              <text
                x="95"
                y="102"
                textAnchor="middle"
                fill="#FFFFFF"
                fontSize="32"
                fontWeight="900"
              >
                {leftNode}
              </text>
              <text
                x="95"
                y="138"
                textAnchor="middle"
                fill="#94A3B8"
                fontSize="18"
                fontWeight="600"
              >
                高频调用发起端
              </text>
            </g>

            {/* 中央枢纽节点：旧(红色阻塞人肉审批) -> 新(青紫落闸不可变协议) */}
            <g
              transform={`translate(345, ${
                isLockedMode ? interpolate(lockSpring, [0, 1], [40, 88]) : 105
              })`}
            >
              <rect
                width="230"
                height={isLockedMode ? 214 : 180}
                rx="24"
                fill={isLockedMode ? "#0F2429" : "#2A1219"}
                stroke={isLockedMode ? "#5EEAD4" : "#EF4444"}
                strokeWidth="4"
                filter="url(#glowSoft)"
              />
              <text
                x="115"
                y="46"
                textAnchor="middle"
                fill={isLockedMode ? "#5EEAD4" : "#F87171"}
                fontSize="18"
                fontWeight="900"
              >
                {isLockedMode ? "IMMUTABLE CONTRACT" : "HUMAN BOTTLENECK"}
              </text>
              <text
                x="115"
                y="98"
                textAnchor="middle"
                fill="#FFFFFF"
                fontSize="30"
                fontWeight="900"
              >
                {isLockedMode ? newMid : oldMid}
              </text>
              {isLockedMode ? (
                <>
                  <rect x="24" y="122" width="182" height="34" rx="10" fill="rgba(94,234,212,0.16)" />
                  <text x="115" y="145" textAnchor="middle" fill="#5EEAD4" fontSize="18" fontWeight="800">
                    ✓ 金额上限 + 白名单锁死
                  </text>
                  <rect x="24" y="164" width="182" height="34" rx="10" fill="rgba(168,130,255,0.18)" />
                  <text x="115" y="187" textAnchor="middle" fill="#E9D5FF" fontSize="18" fontWeight="800">
                    ✓ 事中零弹窗全自动放行
                  </text>
                </>
              ) : (
                <>
                  <rect x="28" y="122" width="174" height="38" rx="10" fill="rgba(239,68,68,0.22)" />
                  <text x="115" y="147" textAnchor="middle" fill="#FCA5A5" fontSize="20" fontWeight="800">
                    × 8 步弹窗排队卡死
                  </text>
                </>
              )}
            </g>

            {/* 右侧节点：支付执行端 */}
            <g transform="translate(705, 115)">
              <rect
                width="190"
                height="160"
                rx="22"
                fill={isLockedMode ? "#102424" : "#141824"}
                stroke={isLockedMode ? "#5EEAD4" : "rgba(148,163,184,0.3)"}
                strokeWidth="3"
              />
              <text
                x="95"
                y="56"
                textAnchor="middle"
                fill={isLockedMode ? "#5EEAD4" : "#64748B"}
                fontSize="18"
                fontWeight="800"
              >
                EXECUTION
              </text>
              <text
                x="95"
                y="102"
                textAnchor="middle"
                fill={isLockedMode ? "#FFFFFF" : "#94A3B8"}
                fontSize="28"
                fontWeight="900"
              >
                {rightNode}
              </text>
              <text
                x="95"
                y="138"
                textAnchor="middle"
                fill={isLockedMode ? "#5EEAD4" : "#64748B"}
                fontSize="18"
                fontWeight="700"
              >
                {isLockedMode ? "安全自动完成 ✓" : "等待人工放行…"}
              </text>
            </g>
          </svg>
        </div>

        {/* 底部一句高浓缩机制结论 */}
        <div
          style={{
            textAlign: "center",
            fontSize: compact ? 22 : 26,
            fontWeight: 800,
            color: isLockedMode ? "#5EEAD4" : "#FCA5A5",
            padding: "10px 18px",
            borderRadius: 14,
            background: "rgba(255,255,255,0.04)",
          }}
        >
          {isLockedMode
            ? "把人类从「事中每步点确定」解放为「事前一次定规则」"
            : "把人类当成 AI Agent 的人肉 API，必然引发审批灾难"}
        </div>
      </div>
    </AmbientTechFrame>
  );
};

/**
 * 3. SplitContrastStage：红/青撕裂对冲舞台（巨型数字冲突 + 强烈视觉对比）
 */
const SplitContrastStage: React.FC<StageProps> = ({ scene, theme, compact }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const startFrame = Math.round((scene.start_ms / 1000) * fps);
  const durFrames = Math.max(30, Math.round(((scene.end_ms - scene.start_ms) / 1000) * fps));
  const localFrame = Math.max(0, frame - startFrame);

  const leftEnter = spring({ frame: localFrame, fps, config: { damping: 14, stiffness: 130 } });
  const rightEnter = spring({
    frame: Math.max(0, localFrame - 14),
    fps,
    config: { damping: 14, stiffness: 130 },
  });

  const payload = scene.visual_payload || {};
  const leftMetric = (payload.left_metric as string) || "8×";
  const leftUnit = (payload.left_unit as string) || "步人肉审批打断";
  const leftTitle = (payload.left_title as string) || "旧模式 · 弹窗地狱";
  const leftDesc = (payload.left_desc as string) || "查账户 · 扫发票 · 步步弹窗，老板沦为点击机器";

  const rightMetric = (payload.right_metric as string) || "1×";
  const rightUnit = (payload.right_unit as string) || "次不可变协议锁定";
  const rightTitle = (payload.right_title as string) || "Wise 范式 · 合约护栏";
  const rightDesc = (payload.right_desc as string) || "事前锁死额度与白名单，系统在边界内高速直通";

  return (
    <AmbientTechFrame
      theme={theme}
      eyebrow={scene.eyebrow || "PARADIGM CONTRAST"}
      title={scene.main_title}
      localFrame={localFrame}
      durationFrames={durFrames}
      compact={compact}
    >
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          gap: 24,
          position: "relative",
          alignItems: "stretch",
        }}
      >
        {/* 左侧暗红警报对比区 */}
        <div
          style={{
            flex: 1,
            borderRadius: 22,
            background: "linear-gradient(160deg, rgba(127,29,29,0.42), rgba(20,12,18,0.92))",
            border: "2px solid rgba(248, 113, 113, 0.55)",
            padding: compact ? "24px 22px" : "30px 28px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            transform: `translateX(${interpolate(leftEnter, [0, 1], [-30, 0])}px)`,
            opacity: interpolate(leftEnter, [0, 1], [0, 1]),
          }}
        >
          <div
            style={{
              fontSize: compact ? 20 : 24,
              fontWeight: 900,
              color: "#FCA5A5",
            }}
          >
            × {leftTitle}
          </div>
          <div>
            <div
              style={{
                fontSize: compact ? 84 : 112,
                fontWeight: 900,
                color: "#F87171",
                lineHeight: 0.95,
              }}
            >
              {leftMetric}
            </div>
            <div
              style={{
                fontSize: compact ? 24 : 28,
                fontWeight: 800,
                color: "#FFFFFF",
                marginTop: 10,
              }}
            >
              {leftUnit}
            </div>
          </div>
          {/* 红色阻塞条动画 */}
          <div style={{ display: "flex", gap: 6 }}>
            {Array.from({ length: 8 }).map((_, i) => (
              <div
                key={i}
                style={{
                  flex: 1,
                  height: 12,
                  borderRadius: 4,
                  background: "#EF4444",
                  opacity: 0.4 + 0.6 * Math.abs(Math.sin(localFrame * 0.14 + i * 0.5)),
                }}
              />
            ))}
          </div>
          <div style={{ fontSize: compact ? 20 : 24, fontWeight: 600, color: "#E2E8F0", lineHeight: 1.4 }}>
            {leftDesc}
          </div>
        </div>

        {/* 中央发光转换徽标 */}
        <div
          style={{
            position: "absolute",
            left: "50%",
            top: "50%",
            transform: "translate(-50%, -50%)",
            width: 68,
            height: 68,
            borderRadius: 99,
            background: "#0B0E1A",
            border: `3px solid ${theme.accentSecondary}`,
            boxShadow: "0 0 28px rgba(94, 234, 212, 0.45)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 28,
            fontWeight: 900,
            color: theme.accentSecondary,
            zIndex: 5,
          }}
        >
          VS
        </div>

        {/* 右侧青紫发光优势区 */}
        <div
          style={{
            flex: 1,
            borderRadius: 22,
            background: "linear-gradient(160deg, rgba(16,94,88,0.45), rgba(19,20,38,0.95))",
            border: `2px solid ${theme.accentSecondary}`,
            padding: compact ? "24px 22px" : "30px 28px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            transform: `translateX(${interpolate(rightEnter, [0, 1], [30, 0])}px)`,
            opacity: interpolate(rightEnter, [0, 1], [0, 1]),
          }}
        >
          <div
            style={{
              fontSize: compact ? 20 : 24,
              fontWeight: 900,
              color: theme.accentSecondary,
            }}
          >
            ✓ {rightTitle}
          </div>
          <div>
            <div
              style={{
                fontSize: compact ? 84 : 112,
                fontWeight: 900,
                color: theme.accentSecondary,
                lineHeight: 0.95,
              }}
            >
              {rightMetric}
            </div>
            <div
              style={{
                fontSize: compact ? 24 : 28,
                fontWeight: 800,
                color: "#FFFFFF",
                marginTop: 10,
              }}
            >
              {rightUnit}
            </div>
          </div>
          {/* 单一连续青光高速通道 */}
          <div
            style={{
              height: 12,
              borderRadius: 99,
              background: `linear-gradient(90deg, ${theme.accentPrimary}, ${theme.accentSecondary})`,
              boxShadow: "0 0 18px rgba(94,234,212,0.5)",
            }}
          />
          <div style={{ fontSize: compact ? 20 : 24, fontWeight: 600, color: "#FFFFFF", lineHeight: 1.4 }}>
            {rightDesc}
          </div>
        </div>
      </div>
    </AmbientTechFrame>
  );
};

/**
 * 4. KineticMagazineStage：杂志级巨型排印 + 动态荧光笔划词（零清单感）
 */
const KineticMagazineStage: React.FC<StageProps> = ({ scene, theme, compact }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const startFrame = Math.round((scene.start_ms / 1000) * fps);
  const durFrames = Math.max(30, Math.round(((scene.end_ms - scene.start_ms) / 1000) * fps));
  const localFrame = Math.max(0, frame - startFrame);

  const swipePct = interpolate(localFrame, [16, 42], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const pillSpring = spring({
    frame: Math.max(0, localFrame - 28),
    fps,
    config: { damping: 14, stiffness: 120 },
  });

  const payload = scene.visual_payload || {};
  const line1 = (payload.line1 as string) || "协议大于智能";
  const line2 = (payload.line2 as string) || "把控制权还给人类，把自由度赋予机器";
  const highlightWord = (payload.highlight_word as string) || "事前锁死边界";
  const pills = (payload.pills as string[]) || ["零审批疲劳", "密码学合约边界", "下一代人机交互"];

  return (
    <AmbientTechFrame
      theme={theme}
      eyebrow={scene.eyebrow || "KEY INSIGHT"}
      title={scene.main_title}
      localFrame={localFrame}
      durationFrames={durFrames}
      compact={compact}
    >
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          textAlign: "center",
          gap: compact ? 20 : 28,
          padding: "0 16px",
        }}
      >
        {/* 巨型主题冲击词 */}
        <div
          style={{
            fontSize: compact ? 64 : 82,
            fontWeight: 900,
            background: `linear-gradient(90deg, #FFFFFF 0%, ${theme.accentPrimary} 55%, ${theme.accentSecondary} 100%)`,
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
            lineHeight: 1.1,
            letterSpacing: 2,
          }}
        >
          “{line1}”
        </div>

        {/* 动态荧光笔划词核心句 */}
        <div
          style={{
            position: "relative",
            display: "inline-block",
            padding: "10px 26px",
          }}
        >
          <div
            style={{
              position: "absolute",
              left: 0,
              bottom: 4,
              height: "46%",
              width: `${swipePct}%`,
              borderRadius: 10,
              background: "linear-gradient(90deg, rgba(168,130,255,0.52), rgba(94,234,212,0.52))",
              zIndex: 0,
            }}
          />
          <span
            style={{
              position: "relative",
              zIndex: 1,
              fontSize: compact ? 34 : 42,
              fontWeight: 900,
              color: theme.highlightWord,
              letterSpacing: 1,
            }}
          >
            核心原则：{highlightWord}
          </span>
        </div>

        {/* 杂志副金句 */}
        <div
          style={{
            fontSize: compact ? 28 : 34,
            fontWeight: 700,
            color: "#E2E8F0",
            lineHeight: 1.45,
            maxWidth: "90%",
          }}
        >
          {line2}
        </div>

        {/* 漂浮玻璃胶囊标签 */}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: 14,
            marginTop: 6,
            opacity: interpolate(pillSpring, [0, 1], [0, 1]),
            transform: `translateY(${interpolate(pillSpring, [0, 1], [18, 0])}px)`,
          }}
        >
          {pills.map((p, idx) => (
            <div
              key={idx}
              style={{
                padding: compact ? "10px 20px" : "12px 24px",
                borderRadius: 99,
                background: "rgba(168, 130, 255, 0.14)",
                border: `1.5px solid ${idx === 1 ? theme.accentSecondary : theme.cardBorder}`,
                color: idx === 1 ? theme.accentSecondary : "#FFFFFF",
                fontSize: compact ? 20 : 24,
                fontWeight: 800,
              }}
            >
              {p}
            </div>
          ))}
        </div>
      </div>
    </AmbientTechFrame>
  );
};

/**
 * 5. AnimatedChartStage：动态 SVG 数据柱状对比图 + 滚动数字计数 + 数据出处角标
 *    适用于算力对比、财报增速、步骤摩擦成本、ROI 等硬核数据段落
 */
const AnimatedChartStage: React.FC<StageProps> = ({ scene, theme, compact }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const startFrame = Math.round((scene.start_ms / 1000) * fps);
  const durFrames = Math.max(30, Math.round(((scene.end_ms - scene.start_ms) / 1000) * fps));
  const localFrame = Math.max(0, frame - startFrame);

  const payload = scene.visual_payload || {};
  const bars = (payload.bars as Array<{
    label: string;
    value: number;
    display: string;
    tone?: "danger" | "accent" | "cyan" | "muted";
  }>) || [
    { label: "传统人工操作", value: 18, display: "18%", tone: "muted" },
    { label: "步步弹窗 AI", value: 34, display: "34%", tone: "danger" },
    { label: "协议锁定 AI", value: 96, display: "96%", tone: "cyan" },
  ];
  const metricCaption = (payload.metric_caption as string) || "端到端自动化任务无中断完成率对比";
  const sourceNote = (payload.source_note as string) || "Architecture Benchmark · Wise Agent Payment Model";
  const maxVal = Math.max(1, ...bars.map((b) => b.value));

  const toneFill = (tone?: string) => {
    if (tone === "danger") return "linear-gradient(180deg, #F87171, #991B1B)";
    if (tone === "cyan") return `linear-gradient(180deg, ${theme.accentSecondary}, #0F766E)`;
    if (tone === "accent") return `linear-gradient(180deg, ${theme.accentPrimary}, #4C1D95)`;
    return "linear-gradient(180deg, #64748B, #334155)";
  };

  return (
    <AmbientTechFrame
      theme={theme}
      eyebrow={scene.eyebrow || "DATA VISUALIZATION"}
      title={scene.main_title}
      localFrame={localFrame}
      durationFrames={durFrames}
      compact={compact}
    >
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column" }}>
        <div
          style={{
            fontSize: compact ? 20 : 24,
            fontWeight: 700,
            color: theme.textSecondary,
            marginBottom: 16,
          }}
        >
          {metricCaption}
        </div>

        {/* 动态柱状图舞台 */}
        <div
          style={{
            flex: 1,
            display: "flex",
            alignItems: "flex-end",
            justifyContent: "space-around",
            gap: compact ? 18 : 28,
            padding: "16px 12px 10px",
            borderBottom: "2px solid rgba(255,255,255,0.16)",
            position: "relative",
          }}
        >
          {/* 水平参考刻度线 */}
          {[25, 50, 75].map((pct) => (
            <div
              key={pct}
              style={{
                position: "absolute",
                left: 0,
                right: 0,
                bottom: `${pct}%`,
                borderTop: "1px dashed rgba(255,255,255,0.1)",
                pointerEvents: "none",
              }}
            />
          ))}

          {bars.slice(0, 4).map((bar, idx) => {
            const delay = idx * 10;
            const grow = spring({
              frame: Math.max(0, localFrame - delay),
              fps,
              config: { damping: 14, stiffness: 110 },
            });
            const heightPct = Math.max(8, (bar.value / maxVal) * 86 * grow);
            const curNum = Math.round(bar.value * grow);
            const isHero = bar.tone === "cyan" || bar.tone === "accent";

            return (
              <div
                key={idx}
                style={{
                  flex: 1,
                  height: "100%",
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "flex-end",
                  alignItems: "center",
                  zIndex: 2,
                }}
              >
                <div
                  style={{
                    fontSize: compact ? 34 : 44,
                    fontWeight: 900,
                    color: isHero ? theme.highlightWord : "#E2E8F0",
                    marginBottom: 10,
                    lineHeight: 1,
                  }}
                >
                  {grow > 0.96 ? bar.display : `${curNum}`}
                </div>
                <div
                  style={{
                    width: "72%",
                    height: `${heightPct}%`,
                    borderRadius: "16px 16px 4px 4px",
                    background: toneFill(bar.tone),
                    boxShadow: isHero
                      ? "0 0 32px rgba(94, 234, 212, 0.35)"
                      : "0 8px 20px rgba(0,0,0,0.4)",
                    border: isHero ? `2px solid ${theme.accentSecondary}` : "none",
                  }}
                />
              </div>
            );
          })}
        </div>

        {/* X 轴标签 */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-around",
            gap: compact ? 18 : 28,
            padding: "14px 12px 6px",
          }}
        >
          {bars.slice(0, 4).map((bar, idx) => (
            <div
              key={idx}
              style={{
                flex: 1,
                textAlign: "center",
                fontSize: compact ? 20 : 25,
                fontWeight: 800,
                color: bar.tone === "cyan" ? theme.accentSecondary : "#FFFFFF",
              }}
            >
              {bar.label}
            </div>
          ))}
        </div>

        <div
          style={{
            marginTop: 8,
            textAlign: "right",
            fontSize: 16,
            fontWeight: 600,
            color: theme.textSecondary,
          }}
        >
          {sourceNote}
        </div>
      </div>
    </AmbientTechFrame>
  );
};

/**
 * 6. TimelineEvolutionStage：光点推进历史/技术代际演进轴
 *    适用于“历史的重演”、技术范式三代演进、产业拐点拆解
 */
const TimelineEvolutionStage: React.FC<StageProps> = ({ scene, theme, compact }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const startFrame = Math.round((scene.start_ms / 1000) * fps);
  const durFrames = Math.max(30, Math.round(((scene.end_ms - scene.start_ms) / 1000) * fps));
  const localFrame = Math.max(0, frame - startFrame);

  const payload = scene.visual_payload || {};
  const steps = (payload.steps as Array<{
    era: string;
    title: string;
    desc: string;
  }>) || [
    { era: "GEN 1.0", title: "纯人工点击时代", desc: "每一步操作由人手完成，效率低但风险可见" },
    { era: "GEN 2.0", title: "弹窗审批 AI 时代", desc: "AI 干活人类疯狂点 Approve，安全沦为盲点" },
    { era: "GEN 3.0", title: "不可变协议时代", desc: "事前写死合约边界，AI 护栏内高速自动闭环" },
  ];

  const progress = interpolate(localFrame, [10, Math.max(30, durFrames * 0.72)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AmbientTechFrame
      theme={theme}
      eyebrow={scene.eyebrow || "EVOLUTION TIMELINE"}
      title={scene.main_title}
      localFrame={localFrame}
      durationFrames={durFrames}
      compact={compact}
    >
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          position: "relative",
          paddingLeft: 18,
        }}
      >
        {/* 左侧发光演进主轨 */}
        <div
          style={{
            position: "absolute",
            left: 34,
            top: 38,
            bottom: 38,
            width: 6,
            borderRadius: 99,
            background: "rgba(255,255,255,0.12)",
          }}
        />
        <div
          style={{
            position: "absolute",
            left: 34,
            top: 38,
            height: `calc((100% - 76px) * ${progress})`,
            width: 6,
            borderRadius: 99,
            background: `linear-gradient(180deg, ${theme.accentPrimary}, ${theme.accentSecondary})`,
            boxShadow: "0 0 18px rgba(94,234,212,0.55)",
          }}
        />

        <div style={{ display: "flex", flexDirection: "column", gap: compact ? 20 : 26 }}>
          {steps.slice(0, 3).map((st, idx) => {
            const threshold = idx / Math.max(1, steps.length - 1);
            const isLit = progress >= threshold * 0.85;
            const isFinal = idx === steps.length - 1;
            const s = isLit
              ? spring({
                  frame: Math.max(0, localFrame - Math.round(durFrames * 0.22 * idx)),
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
                  gap: 24,
                  opacity: isLit ? 1 : 0.28,
                  transform: `translateX(${interpolate(s, [0, 1], [20, 0])}px)`,
                }}
              >
                {/* 演进发光节点 */}
                <div
                  style={{
                    width: 38,
                    height: 38,
                    minWidth: 38,
                    borderRadius: 99,
                    background: isLit
                      ? isFinal
                        ? theme.accentSecondary
                        : theme.accentPrimary
                      : "#1E293B",
                    border: `4px solid ${isLit ? "#FFFFFF" : "rgba(255,255,255,0.2)"}`,
                    boxShadow: isLit ? "0 0 24px rgba(168,130,255,0.65)" : "none",
                    zIndex: 3,
                  }}
                />
                {/* 阶段内容卡 */}
                <div
                  style={{
                    flex: 1,
                    borderRadius: 20,
                    padding: compact ? "18px 22px" : "22px 28px",
                    background:
                      isLit && isFinal
                        ? "linear-gradient(135deg, rgba(16,94,88,0.45), rgba(19,20,38,0.95))"
                        : "rgba(255,255,255,0.05)",
                    border: `2px solid ${
                      isLit && isFinal
                        ? theme.accentSecondary
                        : isLit
                        ? theme.cardBorder
                        : "rgba(255,255,255,0.08)"
                    }`,
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 6 }}>
                    <span
                      style={{
                        fontSize: 16,
                        fontWeight: 900,
                        color: isFinal ? "#0B0E1A" : theme.accentSecondary,
                        background: isFinal ? theme.accentSecondary : "rgba(94,234,212,0.14)",
                        padding: "3px 12px",
                        borderRadius: 99,
                      }}
                    >
                      {st.era}
                    </span>
                    <span
                      style={{
                        fontSize: compact ? 26 : 32,
                        fontWeight: 900,
                        color: "#FFFFFF",
                      }}
                    >
                      {st.title}
                    </span>
                  </div>
                  <div
                    style={{
                      fontSize: compact ? 20 : 24,
                      fontWeight: 600,
                      color: isFinal ? "#E2E8F0" : theme.textSecondary,
                      lineHeight: 1.35,
                    }}
                  >
                    {st.desc}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </AmbientTechFrame>
  );
};

export const VisualStageRouter: React.FC<StageProps> = (props) => {
  switch (props.scene.component) {
    case "PopupStormVisual":
      return <PopupStormVisual {...props} />;
    case "AnimatedFlowDiagram":
      return <AnimatedFlowDiagram {...props} />;
    case "SplitContrastStage":
      return <SplitContrastStage {...props} />;
    case "KineticMagazineStage":
      return <KineticMagazineStage {...props} />;
    case "AnimatedChartStage":
      return <AnimatedChartStage {...props} />;
    case "TimelineEvolutionStage":
      return <TimelineEvolutionStage {...props} />;
    default:
      return <DynamicCard {...props} />;
  }
};
