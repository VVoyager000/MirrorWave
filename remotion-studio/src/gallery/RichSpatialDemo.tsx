import React from "react";
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const EXPO_OUT = Easing.bezier(0.16, 1, 0.3, 1);
const FONT_SANS = '"Noto Sans SC", "DengXian", "Segoe UI", sans-serif';
const FONT_NUM = '"DIN Next LT Pro", "Bahnschrift", "Consolas", sans-serif';
const FONT_SERIF = '"Georgia", "STSong", "Noto Sans SC", serif';
const FONT_MONO = '"Consolas", "DIN Next LT Pro", monospace';

/**
 * 电影级三层景深外壳：
 * - Layer 0：深炭黑底 + 左上角体积光束 + 微妙暗角 + 真实 SVG 胶片颗粒（彻底消除干瘪扁平感）
 * - Layer 1：倾斜 3D 景深虚化的真实产品/演讲底图（视差缓动，让画面充满真实厚度）
 */
const SpatialDepthShell: React.FC<{
  bgImage: string;
  localFrame: number;
  durationFrames: number;
  accentColor?: string;
  children: React.ReactNode;
}> = ({ bgImage, localFrame, durationFrames, accentColor = "#E2B974", children }) => {
  const fade = interpolate(localFrame, [0, 12], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const bgParallaxX = interpolate(localFrame, [0, durationFrames], [-16, 16]);
  const bgScale = interpolate(localFrame, [0, durationFrames], [1.14, 1.22]);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#07080D",
        fontFamily: FONT_SANS,
        overflow: "hidden",
        opacity: fade,
      }}
    >
      {/* Layer 1：3D 景深虚化真实底图（提供丰富视觉纹理，绝不抢戏） */}
      <div
        style={{
          position: "absolute",
          inset: -60,
          perspective: 1200,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          opacity: 0.24,
        }}
      >
        <Img
          src={staticFile(bgImage)}
          style={{
            width: "115%",
            height: "115%",
            objectFit: "cover",
            filter: "blur(10px) saturate(0.55) contrast(1.1) brightness(0.65)",
            transform: `translateX(${bgParallaxX}px) scale(${bgScale}) rotateX(10deg) rotateY(-8deg)`,
          }}
        />
      </div>

      {/* 体积光束与电影暗角 */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: `radial-gradient(ellipse 85% 65% at 18% 12%, ${accentColor}20 0%, transparent 60%), radial-gradient(ellipse 90% 85% at 50% 50%, transparent 45%, rgba(4,5,9,0.88) 100%)`,
        }}
      />

      {/* 极细建筑坐标网格 + 胶片微颗粒 */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage:
            "linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px)",
          backgroundSize: "48px 48px",
        }}
      />
      <svg
        style={{
          position: "absolute",
          inset: 0,
          width: "100%",
          height: "100%",
          opacity: 0.055,
          pointerEvents: "none",
        }}
      >
        <filter id="cinemaGrain">
          <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" stitchTiles="stitch" />
        </filter>
        <rect width="100%" height="100%" filter="url(#cinemaGrain)" />
      </svg>

      {/* 前景主体内容 */}
      <div style={{ position: "relative", width: "100%", height: "100%" }}>{children}</div>
    </AbsoluteFill>
  );
};

/**
 * Beat 1 (0–4s)：Mixed-Media 纪录片现场定锚
 * 左：3D 倾斜暗调玻璃人物肖像卡（真实 Emir + 档案参数）
 * 右：3D 悬浮真实演讲原页（slide_approve_buttons.jpg）+ 真实手绘红笔动态圈住 3 个 Approve 按钮 + 精密引线标注
 */
const Beat1_MixedMediaAnchor: React.FC = () => {
  const frame = useCurrentFrame();
  const dur = 120;
  const enter = interpolate(frame, [0, 28], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const circleProg = interpolate(frame, [26, 62], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const calloutProg = interpolate(frame, [52, 76], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const camScale = interpolate(frame, [0, dur], [1.0, 1.045]);

  return (
    <SpatialDepthShell
      bgImage="wise_assets/slide_approve_buttons.jpg"
      localFrame={frame}
      durationFrames={dur}
      accentColor="#E2B974"
    >
      <div
        style={{
          width: "100%",
          height: "100%",
          padding: "36px 46px 32px",
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          transform: `scale(${camScale})`,
        }}
      >
        {/* 顶部极简纪实报头 */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderBottom: "1px solid rgba(255,255,255,0.12)",
            paddingBottom: 14,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 13,
                fontWeight: 700,
                color: "#07080D",
                backgroundColor: "#E2B974",
                padding: "4px 10px",
                borderRadius: 2,
                letterSpacing: 1.5,
              }}
            >
              BEAT 01 · EVIDENCE
            </span>
            <span style={{ fontSize: 28, fontWeight: 700, color: "#F8FAFC" }}>
              为什么让用户反复点「Approve」正在毁掉 AI Agent？
            </span>
          </div>
          <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#71717A" }}>
            AIE CODE · NY
          </span>
        </div>

        {/* 中央双层 3D 视差混合媒介主舞台 */}
        <div
          style={{
            flex: 1,
            display: "flex",
            gap: 28,
            alignItems: "center",
            perspective: 1200,
            marginTop: 18,
          }}
        >
          {/* 左侧：人物肖像 + 威望档案玻璃卡（具象世界锚点） */}
          <div
            style={{
              width: 320,
              height: 490,
              borderRadius: 16,
              background: "linear-gradient(165deg, rgba(255,255,255,0.08), rgba(14,17,26,0.92))",
              border: "1px solid rgba(255,255,255,0.18)",
              boxShadow: "0 28px 60px rgba(0,0,0,0.65)",
              overflow: "hidden",
              display: "flex",
              flexDirection: "column",
              transform: `translateY(${interpolate(enter, [0, 1], [34, 0])}px) rotateY(7deg)`,
            }}
          >
            <div style={{ height: 280, position: "relative", overflow: "hidden" }}>
              <Img
                src={staticFile("wise_assets/wise_cover_art.png")}
                style={{
                  width: "100%",
                  height: "100%",
                  objectFit: "cover",
                  filter: "contrast(1.12) saturate(0.75)",
                }}
              />
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  background:
                    "linear-gradient(180deg, transparent 48%, rgba(12,14,22,0.96) 100%)",
                }}
              />
              <div
                style={{
                  position: "absolute",
                  bottom: 14,
                  left: 18,
                  right: 18,
                }}
              >
                <div
                  style={{
                    fontFamily: FONT_NUM,
                    fontSize: 13,
                    letterSpacing: 2,
                    color: "#E2B974",
                    fontWeight: 700,
                  }}
                >
                  KEYNOTE SPEAKER
                </div>
                <div style={{ fontSize: 28, fontWeight: 700, color: "#FFFFFF", marginTop: 2 }}>
                  Emir Chetty
                </div>
              </div>
            </div>

            <div
              style={{
                flex: 1,
                padding: "16px 20px 20px",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
              }}
            >
              <div style={{ fontSize: 18, color: "#CBD5E1", lineHeight: 1.5 }}>
                Wise 数据与 AI 产品负责人
                <br />
                <span style={{ color: "#94A3B8", fontSize: 15 }}>
                  跨境金融系统 · 零容错实战架构
                </span>
              </div>
              <div
                style={{
                  borderTop: "1px solid rgba(255,255,255,0.1)",
                  paddingTop: 14,
                  display: "flex",
                  justifyContent: "space-between",
                }}
              >
                <div>
                  <div style={{ fontFamily: FONT_NUM, fontSize: 30, fontWeight: 700, color: "#E2B974" }}>
                    $150B+
                  </div>
                  <div style={{ fontSize: 13, color: "#71717A" }}>年跨境支付体量</div>
                </div>
                <div style={{ textAlign: "right" }}>
                  <div style={{ fontFamily: FONT_NUM, fontSize: 30, fontWeight: 700, color: "#F87171" }}>
                    8 步
                  </div>
                  <div style={{ fontSize: 13, color: "#71717A" }}>传统单笔审批链</div>
                </div>
              </div>
            </div>
          </div>

          {/* 右侧：3D 悬浮真实 Wise 演讲页特写 + 手绘红笔动态圈画 + 引线标注 */}
          <div
            style={{
              flex: 1,
              height: 490,
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              transform: `translateY(${interpolate(enter, [0, 1], [46, 0])}px) rotateY(-5deg)`,
            }}
          >
            <div
              style={{
                position: "relative",
                height: 360,
                borderRadius: 14,
                overflow: "hidden",
                border: "1px solid rgba(255,255,255,0.22)",
                boxShadow: "0 30px 70px rgba(0,0,0,0.7)",
              }}
            >
              <Img
                src={staticFile("wise_assets/slide_approve_buttons.jpg")}
                style={{
                  width: "100%",
                  height: "100%",
                  objectFit: "cover",
                  transform: `scale(${interpolate(frame, [0, dur], [1.02, 1.08])})`,
                }}
              />
              {/* 玻璃反光斜带 */}
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  background:
                    "linear-gradient(125deg, rgba(255,255,255,0.14) 0%, transparent 32%, transparent 100%)",
                  pointerEvents: "none",
                }}
              />

              {/* 精准定位到右侧 3 个 Approve 按钮的动态手绘红笔圆圈 + 警示引线 */}
              <svg
                viewBox="0 0 640 360"
                style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
              >
                {/* 手绘红笔椭圆圈住右侧 Approve 按钮组 */}
                <path
                  d="M 465 92 C 455 58, 622 52, 624 128 C 626 204, 456 206, 462 126 C 464 102, 470 90, 480 86"
                  fill="none"
                  stroke="#EF4444"
                  strokeWidth="5"
                  strokeLinecap="round"
                  strokeDasharray="580"
                  strokeDashoffset={580 * (1 - circleProg)}
                />
                {/* 精密标注引线 */}
                <g opacity={calloutProg}>
                  <line x1="464" y1="158" x2="392" y2="236" stroke="#F87171" strokeWidth="1.5" />
                  <line x1="392" y1="236" x2="112" y2="236" stroke="#F87171" strokeWidth="1.5" />
                  <rect
                    x="112"
                    y="244"
                    width="302"
                    height="58"
                    rx="6"
                    fill="rgba(10,12,18,0.92)"
                    stroke="rgba(248,113,113,0.6)"
                    strokeWidth="1"
                  />
                  <text x="128" y="270" fill="#FCA5A5" fontFamily={FONT_MONO} fontSize="13" fontWeight="700">
                    BOTTLENECK · 审批疲劳死循环
                  </text>
                  <text x="128" y="293" fill="#FFFFFF" fontSize="19" fontWeight="700">
                    每步弹框确认 → 人类沦为人肉 API
                  </text>
                </g>
              </svg>
            </div>

            {/* 底部新闻引文注脚卡（饱满信息层次） */}
            <div
              style={{
                height: 108,
                borderRadius: 12,
                background: "rgba(255,255,255,0.04)",
                border: "1px solid rgba(255,255,255,0.1)",
                borderLeft: "4px solid #E2B974",
                padding: "16px 22px",
                boxSizing: "border-box",
                display: "flex",
                flexDirection: "column",
                justifyContent: "center",
              }}
            >
              <div style={{ fontFamily: FONT_SERIF, fontStyle: "italic", fontSize: 18, color: "#E2B974" }}>
                “We ended up giving them a queue of approvals — turning humans into an API.”
              </div>
              <div style={{ fontSize: 21, fontWeight: 700, color: "#F8FAFC", marginTop: 6 }}>
                本该帮人类省心的自动化，反而把人绑死在了审批队列里
              </div>
            </div>
          </div>
        </div>
      </div>
    </SpatialDepthShell>
  );
};

/**
 * Beat 2 (4–8s)：Spatial 3D 玻璃协议架构流（背景叠加真实 Wise 产品三联界面景深）
 */
const Beat2_Spatial3DProtocol: React.FC = () => {
  const frame = useCurrentFrame();
  const dur = 120;
  const lockProg = interpolate(frame, [16, 56], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const camTilt = interpolate(frame, [0, dur], [-4, 2]);
  const comet = (frame % 42) / 42;

  return (
    <SpatialDepthShell
      bgImage="wise_assets/slide_wise_ui.jpg"
      localFrame={frame}
      durationFrames={dur}
      accentColor="#818CF8"
    >
      <div
        style={{
          width: "100%",
          height: "100%",
          padding: "36px 46px 32px",
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
        }}
      >
        {/* 顶栏 */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderBottom: "1px solid rgba(255,255,255,0.12)",
            paddingBottom: 14,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 13,
                fontWeight: 700,
                color: "#07080D",
                backgroundColor: "#818CF8",
                padding: "4px 10px",
                borderRadius: 2,
                letterSpacing: 1.5,
              }}
            >
              BEAT 02 · ARCHITECTURE
            </span>
            <span style={{ fontSize: 30, fontWeight: 700, color: "#F8FAFC" }}>
              Wise 破局架构：用「不可变锁定协议」取代事中弹窗
            </span>
          </div>
          <span style={{ fontFamily: FONT_MONO, fontSize: 14, color: "#5EEAD4" }}>
            0ms HUMAN LATENCY
          </span>
        </div>

        {/* 3D 悬浮玻璃三节点架构舞台（带中景真实 Wise UI 卡片叠层） */}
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
            {/* 精密 SVG 双轨连接层 */}
            <svg
              viewBox="0 0 988 430"
              style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
            >
              {/* 上方已被废弃的红色人肉审批虚线（优雅退暗） */}
              <path
                d="M 225 215 C 320 110, 390 72, 494 72 C 598 72, 668 110, 763 215"
                fill="none"
                stroke="rgba(248,113,113,0.34)"
                strokeWidth="1.5"
                strokeDasharray="6 6"
              />
              <text
                x="494"
                y="56"
                textAnchor="middle"
                fill="rgba(252,165,165,0.65)"
                fontFamily={FONT_MONO}
                fontSize="14"
              >
                × LEGACY 8-STEP MANUAL APPROVAL (REMOVED)
              </text>

              {/* 主通路：精密银靛高速连线 */}
              <line
                x1="225"
                y1="225"
                x2="763"
                y2="225"
                stroke="rgba(129,140,248,0.22)"
                strokeWidth="2"
              />
              <line
                x1="225"
                y1="225"
                x2={225 + 538 * lockProg}
                y2="225"
                stroke="#818CF8"
                strokeWidth="3"
              />
              {/* 极细白色光束点沿通道高速穿梭 */}
              {lockProg > 0.65 ? (
                <circle cx={225 + comet * 538} cy={225} r="5.5" fill="#FFFFFF" />
              ) : null}
            </svg>

            {/* 节点 1：AI Agent（磨砂玻璃卡） */}
            <div
              style={{
                position: "absolute",
                left: 10,
                top: 120,
                width: 225,
                height: 210,
                borderRadius: 16,
                background: "linear-gradient(155deg, rgba(255,255,255,0.09), rgba(13,16,26,0.92))",
                border: "1px solid rgba(255,255,255,0.18)",
                boxShadow: "0 24px 50px rgba(0,0,0,0.6)",
                padding: "22px 20px",
                boxSizing: "border-box",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
              }}
            >
              <div style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#94A3B8" }}>01 // CALLER</div>
              <div style={{ fontFamily: FONT_NUM, fontSize: 34, fontWeight: 700, color: "#FFFFFF" }}>
                AI Agent
              </div>
              <div style={{ fontSize: 16, color: "#94A3B8", lineHeight: 1.4 }}>
                自主规划付款、查账与发票核验
              </div>
            </div>

            {/* 节点 2（核心 Z 轴抬升）：不可变锁定协议（香槟金 + 银靛双高光） */}
            <div
              style={{
                position: "absolute",
                left: 332,
                top: 90,
                width: 324,
                height: 270,
                borderRadius: 20,
                background:
                  "linear-gradient(160deg, rgba(129,140,248,0.22) 0%, rgba(16,19,32,0.95) 60%, rgba(226,185,116,0.14) 100%)",
                border: "1.5px solid rgba(226,185,116,0.65)",
                boxShadow: "0 34px 80px rgba(0,0,0,0.78)",
                padding: "24px 26px",
                boxSizing: "border-box",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                transform: `scale(${interpolate(lockProg, [0, 1], [0.94, 1.03])})`,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#E2B974", fontWeight: 700 }}>
                  02 // IMMUTABLE PROTOCOL
                </span>
                {/* 极细线性锁矢量图标 */}
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#E2B974" strokeWidth="2">
                  <rect x="4" y="11" width="16" height="10" rx="2" />
                  <path d="M8 11V7a4 4 0 0 1 8 0v4" />
                </svg>
              </div>
              <div>
                <div style={{ fontSize: 32, fontWeight: 800, color: "#FFFFFF" }}>不可变锁定协议</div>
                <div style={{ fontSize: 16, color: "#CBD5E1", marginTop: 6 }}>
                  用户事前一次签死密码学合约边界
                </div>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {["单笔金额硬上限 ≤ $50,000", "收款人白名单密码学验签", "护栏内执行 0 弹窗全自动"].map(
                  (rule, i) => (
                    <div
                      key={i}
                      style={{
                        fontSize: 15,
                        fontWeight: 600,
                        color: "#F8FAFC",
                        background: "rgba(255,255,255,0.06)",
                        borderLeft: "2.5px solid #5EEAD4",
                        padding: "6px 12px",
                        borderRadius: "0 6px 6px 0",
                      }}
                    >
                      {rule}
                    </div>
                  )
                )}
              </div>
            </div>

            {/* 节点 3：真实 Wise 产品执行端（内置真实产品 UI 缩略切片！） */}
            <div
              style={{
                position: "absolute",
                right: 10,
                top: 112,
                width: 225,
                height: 226,
                borderRadius: 16,
                background: "linear-gradient(155deg, rgba(255,255,255,0.09), rgba(13,16,26,0.94))",
                border: "1px solid rgba(94,234,212,0.45)",
                boxShadow: "0 24px 50px rgba(0,0,0,0.6)",
                overflow: "hidden",
                display: "flex",
                flexDirection: "column",
              }}
            >
              <div style={{ height: 110, overflow: "hidden", position: "relative" }}>
                <Img
                  src={staticFile("wise_assets/slide_wise_ui.jpg")}
                  style={{ width: "100%", height: "100%", objectFit: "cover" }}
                />
                <div
                  style={{
                    position: "absolute",
                    inset: 0,
                    background: "linear-gradient(180deg, transparent 35%, rgba(13,16,26,0.95) 100%)",
                  }}
                />
              </div>
              <div style={{ padding: "12px 18px 18px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
                <div style={{ fontFamily: FONT_NUM, fontSize: 28, fontWeight: 700, color: "#5EEAD4" }}>
                  Wise 执行层
                </div>
                <div style={{ fontSize: 15, color: "#CBD5E1" }}>跨境清算自动闭环</div>
              </div>
            </div>
          </div>
        </div>

        {/* 底部遥测数据带（饱满的商业研报收底） */}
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
    </SpatialDepthShell>
  );
};

/**
 * Beat 3 (8–12s)：复合精密数据图 + 右侧双层证据摘要栏（丰满不发空！）
 */
const Beat3_RichDataAndEvidence: React.FC = () => {
  const frame = useCurrentFrame();
  const dur = 120;
  const drawProg = interpolate(frame, [4, 54], [0, 1], {
    easing: EXPO_OUT,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const camZoom = interpolate(frame, [0, dur], [1.0, 1.04]);
  const pctVal = (96.0 * drawProg).toFixed(1);

  const pathD = "M 55 315 C 165 305, 240 265, 315 235 C 405 198, 465 82, 560 58";
  const areaD = `${pathD} L 560 365 L 55 365 Z`;

  return (
    <SpatialDepthShell
      bgImage="wise_assets/slide_wise_ui.jpg"
      localFrame={frame}
      durationFrames={dur}
      accentColor="#E2B974"
    >
      <div
        style={{
          width: "100%",
          height: "100%",
          padding: "36px 46px 32px",
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          transform: `scale(${camZoom})`,
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderBottom: "1px solid rgba(255,255,255,0.12)",
            paddingBottom: 14,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 13,
                fontWeight: 700,
                color: "#07080D",
                backgroundColor: "#5EEAD4",
                padding: "4px 10px",
                borderRadius: 2,
                letterSpacing: 1.5,
              }}
            >
              BEAT 03 · BENCHMARK
            </span>
            <span style={{ fontSize: 30, fontWeight: 700, color: "#F8FAFC" }}>
              协议锁定范式带来的效率与安全双重跃升
            </span>
          </div>
          <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: "#71717A" }}>FIG. 03</span>
        </div>

        {/* 左 62% 精密面积折线图 + 右 38% 复合证据指标栏（视觉饱满平衡） */}
        <div style={{ flex: 1, display: "flex", gap: 26, marginTop: 20, alignItems: "stretch" }}>
          {/* 左侧：玻璃框内的精密折线面积图 */}
          <div
            style={{
              flex: 1.6,
              borderRadius: 16,
              background: "rgba(12, 15, 24, 0.78)",
              border: "1px solid rgba(255,255,255,0.12)",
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
                  <linearGradient id="richArea" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#818CF8" stopOpacity="0.34" />
                    <stop offset="100%" stopColor="#818CF8" stopOpacity="0.02" />
                  </linearGradient>
                  <clipPath id="richClip">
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

                <path d={areaD} fill="url(#richArea)" clipPath="url(#richClip)" />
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
                      stroke={pt.hero ? "rgba(226,185,116,0.5)" : "rgba(255,255,255,0.08)"}
                      strokeDasharray="3 4"
                    />
                    <circle
                      cx={pt.x}
                      cy={pt.y}
                      r={pt.hero ? 7 : 4.5}
                      fill={pt.hero ? "#E2B974" : "#94A3B8"}
                      stroke="#07080D"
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

          {/* 右侧：双层复合数据指标 + 终极法则卡（彻底消除右半边空旷单薄） */}
          <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 18 }}>
            <div
              style={{
                flex: 1,
                borderRadius: 16,
                background:
                  "linear-gradient(155deg, rgba(226,185,116,0.16), rgba(14,17,26,0.92))",
                border: "1px solid rgba(226,185,116,0.45)",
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
                    color: "#07080D",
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
              <div style={{ fontSize: 16, color: "#CBD5E1", lineHeight: 1.45 }}>
                多步金融任务零弹窗自动闭环率，彻底消除人工审批疲劳
              </div>
            </div>

            <div
              style={{
                borderRadius: 16,
                background: "rgba(255,255,255,0.04)",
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
              <div style={{ fontSize: 17, color: "#94A3B8", marginTop: 8, lineHeight: 1.5 }}>
                把控制权还给人类，把自由度赋予机器。
              </div>
            </div>
          </div>
        </div>
      </div>
    </SpatialDepthShell>
  );
};

export const RichSpatial12sReel: React.FC = () => {
  const { fps } = useVideoConfig();
  const beat = 4 * fps; // 4s per beat = 120 frames
  return (
    <AbsoluteFill style={{ backgroundColor: "#07080D" }}>
      <Sequence from={0} durationInFrames={beat}>
        <Beat1_MixedMediaAnchor />
      </Sequence>
      <Sequence from={beat} durationInFrames={beat}>
        <Beat2_Spatial3DProtocol />
      </Sequence>
      <Sequence from={beat * 2} durationInFrames={beat}>
        <Beat3_RichDataAndEvidence />
      </Sequence>
    </AbsoluteFill>
  );
};
