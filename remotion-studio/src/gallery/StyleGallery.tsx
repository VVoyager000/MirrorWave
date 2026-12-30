import React from "react";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  Sequence,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

// Apple / Stripe 招牌指数减速缓动：干脆起步、丝滑刹停，绝无廉价橡胶球弹跳
const EXPO_OUT = Easing.bezier(0.16, 1, 0.3, 1);

const FONT_SANS = '"Noto Sans SC", "DengXian", "Segoe UI", sans-serif';
const FONT_NUM = '"DIN Next LT Pro", "Bahnschrift", "Consolas", sans-serif';
const FONT_SERIF = '"Georgia", "STSong", "Noto Sans SC", serif';
const FONT_MONO = '"Consolas", "DIN Next LT Pro", monospace';

/**
 * 方案 A · Linear / Apple 暗黑精密折线面积图
 * 特点：无套娃边框、纯深炭黑 #08090C、1px 极细刻度、真实 SVG 路径描边绘制、单色克制强调、等宽 DIN 数字
 */
export const StyleA_LinearDarkCurve: React.FC = () => {
  const frame = useCurrentFrame();
  const drawProg = interpolate(frame, [6, 52], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const calloutOp = interpolate(frame, [38, 56], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const numVal = Math.round(
    interpolate(frame, [8, 52], [0, 433], {
      easing: EXPO_OUT,
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    })
  );

  // 平滑增长贝塞尔曲线（从 18% -> 34% -> 96%）
  const pathD = "M 90 365 C 260 355, 360 315, 480 285 C 620 250, 720 115, 890 88";
  const areaD = `${pathD} L 890 420 L 90 420 Z`;
  const pathLen = 960;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#08090C",
        fontFamily: FONT_SANS,
        padding: "46px 56px 40px",
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      {/* 极简编辑部顶栏：左标题 + 右巨型轻量等宽数字（零边框、零霓虹） */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <div
            style={{
              fontFamily: FONT_MONO,
              fontSize: 15,
              letterSpacing: 3,
              color: "#71717A",
              marginBottom: 10,
            }}
          >
            STYLE A · LINEAR PRECISION · COMPLETION RATE
          </div>
          <div
            style={{
              fontSize: 42,
              fontWeight: 600,
              color: "#F4F4F5",
              letterSpacing: -0.5,
              lineHeight: 1.15,
            }}
          >
            协议锁定后的端到端自动完成率
          </div>
        </div>

        <div style={{ textAlign: "right" }}>
          <div
            style={{
              fontFamily: FONT_NUM,
              fontSize: 72,
              fontWeight: 300,
              color: "#818CF8",
              lineHeight: 0.92,
              fontVariantNumeric: "tabular-nums",
            }}
          >
            +{numVal}%
          </div>
          <div style={{ fontSize: 16, color: "#71717A", marginTop: 6, fontWeight: 500 }}>
            相对传统人工流程跃升幅度
          </div>
        </div>
      </div>

      {/* 精密 1px SVG 折线面积图 */}
      <div style={{ flex: 1, position: "relative", marginTop: 18 }}>
        <svg viewBox="0 0 968 470" style={{ width: "100%", height: "100%" }}>
          <defs>
            <linearGradient id="linearAreaFade" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#818CF8" stopOpacity="0.22" />
              <stop offset="100%" stopColor="#818CF8" stopOpacity="0.0" />
            </linearGradient>
            <clipPath id="revealClipA">
              <rect x="0" y="0" width={90 + 820 * drawProg} height="470" />
            </clipPath>
          </defs>

          {/* 1px 极细水平基准刻度线 */}
          {[
            { y: 80, label: "100%" },
            { y: 250, label: "50%" },
            { y: 420, label: "0%" },
          ].map((g) => (
            <g key={g.label}>
              <line
                x1="90"
                y1={g.y}
                x2="920"
                y2={g.y}
                stroke="rgba(255,255,255,0.08)"
                strokeWidth="1"
              />
              <text
                x="72"
                y={g.y + 5}
                textAnchor="end"
                fill="#52525B"
                fontFamily={FONT_NUM}
                fontSize="16"
              >
                {g.label}
              </text>
            </g>
          ))}

          {/* 克制单色雾面填充 */}
          <path d={areaD} fill="url(#linearAreaFade)" clipPath="url(#revealClipA)" />

          {/* 实时描边绘制的丝滑主曲线 */}
          <path
            d={pathD}
            fill="none"
            stroke="#818CF8"
            strokeWidth="3"
            strokeLinecap="round"
            strokeDasharray={pathLen}
            strokeDashoffset={pathLen * (1 - drawProg)}
          />

          {/* 3 个极简基准数据节点 */}
          {[
            { x: 90, y: 365, val: "18%", tag: "纯人工核对" },
            { x: 480, y: 285, val: "34%", tag: "步步弹窗 AI" },
            { x: 890, y: 88, val: "96%", tag: "不可变协议锁定", hero: true },
          ].map((pt, idx) => {
            const ptOp = interpolate(drawProg, [idx * 0.32, idx * 0.32 + 0.2], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            });
            return (
              <g key={pt.tag} opacity={ptOp}>
                <line
                  x1={pt.x}
                  y1={pt.y}
                  x2={pt.x}
                  y2={420}
                  stroke={pt.hero ? "rgba(129,140,248,0.45)" : "rgba(255,255,255,0.08)"}
                  strokeWidth="1"
                  strokeDasharray="3 4"
                />
                <circle
                  cx={pt.x}
                  cy={pt.y}
                  r={pt.hero ? 6 : 4}
                  fill={pt.hero ? "#F4F4F5" : "#71717A"}
                  stroke={pt.hero ? "#818CF8" : "#08090C"}
                  strokeWidth="2.5"
                />
                <text
                  x={pt.x}
                  y={452}
                  textAnchor={idx === 0 ? "start" : idx === 2 ? "end" : "middle"}
                  fill={pt.hero ? "#E4E4E7" : "#71717A"}
                  fontSize="18"
                  fontWeight={pt.hero ? "600" : "400"}
                >
                  {pt.tag}
                </text>
              </g>
            );
          })}

          {/* 峰值精准标注引线（无粗框） */}
          <g opacity={calloutOp}>
            <line x1="890" y1="88" x2="820" y2="42" stroke="#818CF8" strokeWidth="1" />
            <line x1="820" y1="42" x2="620" y2="42" stroke="#818CF8" strokeWidth="1" />
            <text
              x="612"
              y="47"
              textAnchor="end"
              fill="#F4F4F5"
              fontFamily={FONT_NUM}
              fontSize="24"
              fontWeight="600"
            >
              96.0% · 零人工中断闭环
            </text>
          </g>
        </svg>
      </div>
    </AbsoluteFill>
  );
};

/**
 * 方案 B · Financial Times / Bloomberg 顶级财经编辑部暖纸柱图
 * 特点：FT 经典暖象牙纸底 #F6EFE6、顶部 3px 深墨线、衬线标题、纤细修长柱体、精准增幅标尺弧线
 */
export const StyleB_FTEditorialBar: React.FC = () => {
  const frame = useCurrentFrame();
  const barProg = interpolate(frame, [6, 46], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const bracketProg = interpolate(frame, [34, 62], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const bars = [
    { x: 180, val: 18, label: "传统人工", sub: "18%", color: "#C9C0B3" },
    { x: 460, val: 34, label: "步步弹窗 AI", sub: "34%", color: "#B8AEA0" },
    { x: 740, val: 96, label: "不可变协议 AI", sub: "96%", color: "#0D7680", hero: true },
  ];

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#F6EFE6",
        fontFamily: FONT_SANS,
        padding: "36px 56px 32px",
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
        color: "#1C1917",
      }}
    >
      {/* 经典财经报刊 3px 顶线 */}
      <div style={{ width: "100%", height: 3, backgroundColor: "#1C1917", marginBottom: 16 }} />

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
        <div
          style={{
            fontFamily: FONT_NUM,
            fontSize: 15,
            fontWeight: 700,
            letterSpacing: 2.5,
            color: "#990F3D",
          }}
        >
          STYLE B · FINANCIAL PRESS · PAYMENT ARCHITECTURE
        </div>
        <div style={{ fontFamily: FONT_MONO, fontSize: 14, color: "#78716C" }}>FIG. 01</div>
      </div>

      <div
        style={{
          fontFamily: FONT_SERIF,
          fontSize: 44,
          fontWeight: 700,
          color: "#1C1917",
          marginTop: 8,
          lineHeight: 1.15,
        }}
      >
        取消事中审批后，自动化完成率跃升 5.3 倍
      </div>
      <div style={{ fontSize: 19, color: "#57534E", marginTop: 6 }}>
        金融多步任务在三种授权范式下的端到端无中断比率（%）
      </div>

      {/* 纤细修长柱体 + 精准增幅标尺 */}
      <div style={{ flex: 1, marginTop: 14 }}>
        <svg viewBox="0 0 968 440" style={{ width: "100%", height: "100%" }}>
          {[0, 50, 100].map((v) => {
            const y = 370 - (v / 100) * 280;
            return (
              <g key={v}>
                <line
                  x1="70"
                  y1={y}
                  x2="920"
                  y2={y}
                  stroke={v === 0 ? "#1C1917" : "rgba(28,25,23,0.12)"}
                  strokeWidth={v === 0 ? "1.5" : "1"}
                />
                <text
                  x="56"
                  y={y + 5}
                  textAnchor="end"
                  fill="#78716C"
                  fontFamily={FONT_NUM}
                  fontSize="16"
                >
                  {v}
                </text>
              </g>
            );
          })}

          {bars.map((b, i) => {
            const delayP = interpolate(frame, [6 + i * 7, 44 + i * 7], [0, 1], {
              easing: EXPO_OUT,
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            });
            const h = (b.val / 100) * 280 * delayP;
            const y = 370 - h;
            return (
              <g key={b.label}>
                {/* 纤细修长柱体（宽度仅 62px，彻底告别肥皂柱与外发光） */}
                <rect x={b.x - 31} y={y} width="62" height={h} rx="2" fill={b.color} />
                <text
                  x={b.x}
                  y={y - 12}
                  textAnchor="middle"
                  fill={b.hero ? "#0D7680" : "#57534E"}
                  fontFamily={FONT_NUM}
                  fontSize={b.hero ? "32" : "24"}
                  fontWeight="700"
                >
                  {b.sub}
                </text>
                <text
                  x={b.x}
                  y="406"
                  textAnchor="middle"
                  fill={b.hero ? "#1C1917" : "#57534E"}
                  fontSize="20"
                  fontWeight={b.hero ? "700" : "500"}
                >
                  {b.label}
                </text>
              </g>
            );
          })}

          {/* 增幅标尺弧线（18% -> 96% 动态描边绘制） */}
          <path
            d="M 180 285 Q 430 60 700 95"
            fill="none"
            stroke="#990F3D"
            strokeWidth="2"
            strokeDasharray="620"
            strokeDashoffset={620 * (1 - bracketProg)}
          />
          <g opacity={bracketProg}>
            <rect x="372" y="102" width="168" height="36" rx="3" fill="#990F3D" />
            <text
              x="456"
              y="126"
              textAnchor="middle"
              fill="#F6EFE6"
              fontFamily={FONT_NUM}
              fontSize="20"
              fontWeight="700"
            >
              ×5.3 效率跃升 ↑
            </text>
          </g>
        </svg>
      </div>

      <div
        style={{
          borderTop: "1px solid rgba(28,25,23,0.18)",
          paddingTop: 10,
          display: "flex",
          justifyContent: "space-between",
          fontFamily: FONT_MONO,
          fontSize: 13,
          color: "#78716C",
        }}
      >
        <span>SOURCE: WISE ENGINEERING · AIE CODE BENCHMARK</span>
        <span>EDITORIAL STANDARD</span>
      </div>
    </AbsoluteFill>
  );
};

/**
 * 方案 C · 精密建筑蓝图细线拓扑流（彻底取消厚重色块方框）
 * 特点：极细 1px 建筑制图坐标、开放留白、上下双贝塞尔弧线、旧路径优雅退暗(Dim & Focus)
 */
export const StyleC_BlueprintTopology: React.FC = () => {
  const frame = useCurrentFrame();
  const lockEngaged = interpolate(frame, [30, 56], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const oldOpacity = interpolate(lockEngaged, [0, 1], [0.85, 0.2]);
  const packetT = ((frame % 48) / 48);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#0A0D12",
        fontFamily: FONT_SANS,
        padding: "42px 52px",
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
      }}
    >
      {/* 建筑坐标顶栏 */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          borderBottom: "1px solid rgba(255,255,255,0.1)",
          paddingBottom: 18,
        }}
      >
        <div>
          <div style={{ fontFamily: FONT_MONO, fontSize: 14, color: "#64748B", letterSpacing: 2.5 }}>
            STYLE C · ARCHITECTURAL BLUEPRINT · TOPOLOGY
          </div>
          <div style={{ fontSize: 38, fontWeight: 600, color: "#F8FAFC", marginTop: 6 }}>
            从「人肉阻塞节点」切换到「不可变协议直通」
          </div>
        </div>
        <div
          style={{
            fontFamily: FONT_MONO,
            fontSize: 15,
            color: lockEngaged > 0.5 ? "#38BDF8" : "#F87171",
            border: `1px solid ${lockEngaged > 0.5 ? "rgba(56,189,248,0.45)" : "rgba(248,113,113,0.45)"}`,
            padding: "6px 14px",
            borderRadius: 4,
          }}
        >
          {lockEngaged > 0.5 ? "STATE: PROTOCOL_LOCKED" : "STATE: HUMAN_QUEUE"}
        </div>
      </div>

      {/* 超宽敞细线矢量拓扑画布 */}
      <div style={{ flex: 1, position: "relative", marginTop: 12 }}>
        <svg viewBox="0 0 976 520" style={{ width: "100%", height: "100%" }}>
          {/* 四角建筑十字准星 */}
          {[
            [16, 20],
            [960, 20],
            [16, 495],
            [960, 495],
          ].map(([cx, cy], idx) => (
            <g key={idx} stroke="rgba(255,255,255,0.2)" strokeWidth="1">
              <line x1={cx - 7} y1={cy} x2={cx + 7} y2={cy} />
              <line x1={cx} y1={cy - 7} x2={cx} y2={cy + 7} />
            </g>
          ))}

          {/* 上方旧路径（人肉审批死路，切换后优雅退暗至 20%） */}
          <g opacity={oldOpacity}>
            <path
              d="M 155 260 C 270 260, 310 120, 488 120 C 665 120, 705 260, 820 260"
              fill="none"
              stroke="#EF4444"
              strokeWidth="1.5"
              strokeDasharray="6 6"
            />
            <circle cx="488" cy="120" r="42" fill="#0A0D12" stroke="#EF4444" strokeWidth="1.5" />
            <text x="488" y="116" textAnchor="middle" fill="#FCA5A5" fontFamily={FONT_NUM} fontSize="22" fontWeight="700">
              8×
            </text>
            <text x="488" y="138" textAnchor="middle" fill="#FCA5A5" fontSize="13">
              人工阻塞
            </text>
            <text x="488" y="58" textAnchor="middle" fill="#EF4444" fontFamily={FONT_MONO} fontSize="14">
              LEGACY · APPROVAL BOTTLENECK
            </text>
          </g>

          {/* 下方新路径（协议锁直通高速路，stroke-dashoffset 丝滑描边） */}
          <path
            d="M 155 260 C 270 260, 310 385, 488 385 C 665 385, 705 260, 820 260"
            fill="none"
            stroke="#38BDF8"
            strokeWidth="2.5"
            strokeDasharray="860"
            strokeDashoffset={860 * (1 - lockEngaged)}
          />

          {/* 细线精密中枢圆环（无厚重方块） */}
          <g opacity={lockEngaged}>
            <circle cx="488" cy="385" r="54" fill="#0A0D12" stroke="#38BDF8" strokeWidth="2" />
            <circle
              cx="488"
              cy="385"
              r="66"
              fill="none"
              stroke="rgba(56,189,248,0.28)"
              strokeWidth="1"
              strokeDasharray="4 6"
            />
            {/* 极简线性锁图标 SVG */}
            <rect x="476" y="378" width="24" height="18" rx="3" fill="none" stroke="#38BDF8" strokeWidth="2" />
            <path d="M 481 378 V 371 A 7 7 0 0 1 495 371 V 378" fill="none" stroke="#38BDF8" strokeWidth="2" />
            <text x="488" y="476" textAnchor="middle" fill="#F8FAFC" fontSize="22" fontWeight="600">
              不可变锁定协议
            </text>
            <text x="488" y="502" textAnchor="middle" fill="#38BDF8" fontFamily={FONT_MONO} fontSize="14">
              LIMIT + WHITELIST · 0ms HUMAN LATENCY
            </text>
          </g>

          {/* 左起点圆环节点：AI AGENT */}
          <circle cx="110" cy="260" r="45" fill="#0A0D12" stroke="#E2E8F0" strokeWidth="1.5" />
          <text x="110" y="257" textAnchor="middle" fill="#FFFFFF" fontFamily={FONT_NUM} fontSize="22" fontWeight="700">
            AI
          </text>
          <text x="110" y="278" textAnchor="middle" fill="#94A3B8" fontFamily={FONT_MONO} fontSize="12">
            AGENT
          </text>

          {/* 右终点圆环节点：WISE LEDGER */}
          <circle
            cx="865"
            cy="260"
            r="45"
            fill="#0A0D12"
            stroke={lockEngaged > 0.5 ? "#38BDF8" : "#475569"}
            strokeWidth="1.5"
          />
          <text x="865" y="257" textAnchor="middle" fill="#FFFFFF" fontFamily={FONT_NUM} fontSize="22" fontWeight="700">
            WISE
          </text>
          <text x="865" y="278" textAnchor="middle" fill="#94A3B8" fontFamily={FONT_MONO} fontSize="12">
            EXECUTE
          </text>

          {/* 极细 pinpoint 光点（不再是巨大发光球） */}
          {lockEngaged > 0.7 ? (
            <circle
              cx={155 + packetT * 665}
              cy={260 + Math.sin(packetT * Math.PI) * 125}
              r="5"
              fill="#FFFFFF"
            />
          ) : null}
        </svg>
      </div>
    </AbsoluteFill>
  );
};

/**
 * 方案 D · Vox / Johnny Harris 纪录片纸面拼贴风
 * 特点：档案纸底 + 倾斜报刊摘录卡 + 真实 SVG 手绘红笔动态圈画 + 半透明黄荧光笔划词
 */
export const StyleD_VoxPaperDocumentary: React.FC = () => {
  const frame = useCurrentFrame();
  const swipePct = interpolate(frame, [10, 38], [0, 100], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const circleProg = interpolate(frame, [28, 56], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#F2ECE1",
        fontFamily: FONT_SANS,
        padding: "46px 54px",
        boxSizing: "border-box",
        position: "relative",
        overflow: "hidden",
      }}
    >
      {/* 档案网格纸淡纹 */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage:
            "linear-gradient(rgba(28,25,23,0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(28,25,23,0.05) 1px, transparent 1px)",
          backgroundSize: "36px 36px",
        }}
      />

      {/* 顶栏档案印章 */}
      <div
        style={{
          position: "relative",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 28,
        }}
      >
        <div
          style={{
            fontFamily: FONT_MONO,
            fontSize: 15,
            fontWeight: 700,
            color: "#FFFFFF",
            backgroundColor: "#1C1917",
            padding: "6px 14px",
            letterSpacing: 2,
          }}
        >
          STYLE D · DOCUMENTARY CASE FILE #042
        </div>
        <div style={{ fontFamily: FONT_MONO, fontSize: 15, color: "#78716C" }}>
          NEW YORK · AIE CODE · WISE
        </div>
      </div>

      {/* 倾斜剪报引文卡（真实纸张微投影） */}
      <div
        style={{
          position: "relative",
          backgroundColor: "#FFFDF9",
          border: "1.5px solid #292524",
          boxShadow: "10px 12px 0px rgba(28, 25, 23, 0.14)",
          padding: "42px 46px",
          transform: "rotate(-0.9deg)",
        }}
      >
        <div
          style={{
            fontFamily: FONT_SERIF,
            fontStyle: "italic",
            fontSize: 34,
            color: "#57534E",
            marginBottom: 24,
            lineHeight: 1.3,
          }}
        >
          “Stop making humans your agent&apos;s API.”
        </div>

        {/* 动态亮黄荧光笔划词核心论断 */}
        <div style={{ fontSize: 48, fontWeight: 900, color: "#1C1917", lineHeight: 1.35 }}>
          当一笔常规付款需要{" "}
          <span style={{ position: "relative", display: "inline-block", padding: "0 14px" }}>
            <span style={{ fontFamily: FONT_NUM, fontSize: 58, color: "#B91C1C" }}>8 步</span>
            {/* 真实手绘红笔椭圆动态圈画 SVG */}
            <svg
              viewBox="0 0 180 96"
              style={{
                position: "absolute",
                left: -18,
                top: -12,
                width: "126%",
                height: "130%",
                overflow: "visible",
              }}
            >
              <path
                d="M 18 46 C 12 12, 165 6, 168 48 C 170 86, 16 90, 22 44"
                fill="none"
                stroke="#DC2626"
                strokeWidth="4.5"
                strokeLinecap="round"
                strokeDasharray="460"
                strokeDashoffset={460 * (1 - circleProg)}
              />
            </svg>
          </span>{" "}
          人工审批，
          <br />
          <span style={{ position: "relative", display: "inline-block", marginTop: 10 }}>
            <span
              style={{
                position: "absolute",
                left: -6,
                bottom: 4,
                height: "44%",
                width: `${swipePct}%`,
                backgroundColor: "rgba(250, 204, 21, 0.62)",
                zIndex: 0,
              }}
            />
            <span style={{ position: "relative", zIndex: 1 }}>
              人类就沦为了机器的「人肉接口」
            </span>
          </span>
        </div>

        <div
          style={{
            marginTop: 34,
            paddingTop: 20,
            borderTop: "1px dashed #A8A29E",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            fontSize: 22,
            fontWeight: 700,
            color: "#44403C",
          }}
        >
          <span>破局解药：事前签死不可变合约，事中 0 弹窗执行</span>
          <span style={{ fontFamily: FONT_MONO, color: "#DC2626" }}>→ VERIFIED</span>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/**
 * 方案 E · Apple Keynote 哑光黑板 + 香槟金精密表盘仪表
 * 特点：极高留白、仅 1 抹奢华香槟金 #E2B974、60 刻度腕表级极细圆弧、极致克制高级
 */
export const StyleE_CinematicChampagneRing: React.FC = () => {
  const frame = useCurrentFrame();
  const prog = interpolate(frame, [6, 56], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const pct = (96.0 * prog).toFixed(1);
  const radius = 158;
  const circ = 2 * Math.PI * radius;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#0B0C0F",
        fontFamily: FONT_SANS,
        padding: "46px 64px",
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      <div
        style={{
          fontFamily: FONT_MONO,
          fontSize: 14,
          letterSpacing: 3.5,
          color: "#71717A",
        }}
      >
        STYLE E · CINEMATIC KEYNOTE · LUXURY MINIMAL
      </div>

      <div style={{ flex: 1, display: "flex", alignItems: "center", gap: 64 }}>
        {/* 左侧腕表级极细精密圆环（无粗笨环、无杂色） */}
        <div style={{ width: 380, height: 380, position: "relative" }}>
          <svg viewBox="0 0 380 380" style={{ width: "100%", height: "100%" }}>
            {/* 60 根极细腕表外圈刻度 */}
            {Array.from({ length: 60 }).map((_, i) => {
              const ang = (i * 6 * Math.PI) / 180;
              const isMajor = i % 5 === 0;
              const r1 = 176;
              const r2 = isMajor ? 166 : 171;
              return (
                <line
                  key={i}
                  x1={190 + r1 * Math.cos(ang)}
                  y1={190 + r1 * Math.sin(ang)}
                  x2={190 + r2 * Math.cos(ang)}
                  y2={190 + r2 * Math.sin(ang)}
                  stroke={isMajor ? "rgba(226,185,116,0.45)" : "rgba(255,255,255,0.12)"}
                  strokeWidth={isMajor ? 1.5 : 1}
                />
              );
            })}
            {/* 底轨极细灰环 */}
            <circle
              cx="190"
              cy="190"
              r={radius}
              fill="none"
              stroke="rgba(255,255,255,0.08)"
              strokeWidth="3"
            />
            {/* 香槟金精密扫过弧线 */}
            <circle
              cx="190"
              cy="190"
              r={radius}
              fill="none"
              stroke="#E2B974"
              strokeWidth="4"
              strokeLinecap="round"
              strokeDasharray={circ}
              strokeDashoffset={circ * (1 - 0.96 * prog)}
              transform="rotate(-90 190 190)"
            />
            <text
              x="190"
              y="182"
              textAnchor="middle"
              fill="#F8FAFC"
              fontFamily={FONT_NUM}
              fontSize="68"
              fontWeight="300"
            >
              {pct}%
            </text>
            <text
              x="190"
              y="220"
              textAnchor="middle"
              fill="#E2B974"
              fontFamily={FONT_MONO}
              fontSize="14"
              letterSpacing="2.5"
            >
              ZERO-FRICTION LOOP
            </text>
          </svg>
        </div>

        {/* 右侧极简 3 行大反差排印 */}
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 52, fontWeight: 600, color: "#F8FAFC", lineHeight: 1.2 }}>
            事前签协议，
            <br />
            <span style={{ color: "#E2B974" }}>事中零打断。</span>
          </div>
          <div
            style={{
              width: 56,
              height: 2,
              backgroundColor: "#E2B974",
              margin: "28px 0",
            }}
          />
          <div style={{ fontSize: 22, color: "#A1A1AA", lineHeight: 1.65, fontWeight: 400 }}>
            把控制权提前写进不可变合约，
            <br />
            让 AI Agent 在安全护栏内全自动完成闭环。
          </div>
        </div>
      </div>

      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          fontFamily: FONT_MONO,
          fontSize: 13,
          color: "#52525B",
        }}
      >
        <span>WISE · EMIR CHETTY</span>
        <span>EXPONENTIAL EASING · 1PX PRECISION</span>
      </div>
    </AbsoluteFill>
  );
};

/**
 * 15 秒 5 风格丝滑纯动效合集（每种风格 3 秒 = 90 帧 @ 30fps）
 */
export const StyleGalleryReel: React.FC = () => {
  const { fps } = useVideoConfig();
  const slot = 3 * fps; // 90 frames each
  return (
    <AbsoluteFill style={{ backgroundColor: "#08090C" }}>
      <Sequence from={0} durationInFrames={slot}>
        <StyleA_LinearDarkCurve />
      </Sequence>
      <Sequence from={slot} durationInFrames={slot}>
        <StyleB_FTEditorialBar />
      </Sequence>
      <Sequence from={slot * 2} durationInFrames={slot}>
        <StyleC_BlueprintTopology />
      </Sequence>
      <Sequence from={slot * 3} durationInFrames={slot}>
        <StyleD_VoxPaperDocumentary />
      </Sequence>
      <Sequence from={slot * 4} durationInFrames={slot}>
        <StyleE_CinematicChampagneRing />
      </Sequence>
    </AbsoluteFill>
  );
};
