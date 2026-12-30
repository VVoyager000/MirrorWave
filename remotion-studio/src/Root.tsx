import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { DualScreenLandscape } from "./components/DualScreenLandscape";
import { DualScreenVertical } from "./components/DualScreenVertical";
import { PureSpatial16sReel } from "./gallery/PureSpatialShowcase";
import { RichSpatial12sReel } from "./gallery/RichSpatialDemo";
import {
  StyleA_LinearDarkCurve,
  StyleB_FTEditorialBar,
  StyleC_BlueprintTopology,
  StyleD_VoxPaperDocumentary,
  StyleE_CinematicChampagneRing,
  StyleGalleryReel,
} from "./gallery/StyleGallery";
import { DualScreenRenderProps } from "./types";

const DEFAULT_DEMO_PROPS: DualScreenRenderProps = {
  episode_id: "ep_20261118_wise",
  brand_theme: "tech_deep_blue",
  duration_ms: 15000,
  fps: 30,
  header_title: "停止让你的客户点击批准",
  header_subtitle: "Wise 架构师拆解 AI Agent 支付安全范式",
  header_intro_sec: 3.0,
  speaker_credit: "AIE CODE · Emir Chetty (Wise)",
  cta_text: "关注 · 开启逆熵之旅",
  transparent_lecture_hole: false,
  scenes: [
    {
      scene_id: "sc_demo_01",
      start_ms: 0,
      end_ms: 15000,
      component: "ProgressiveListCard",
      eyebrow: "PART 01 · APPROVAL HELL",
      main_title: "无尽的审批陷阱",
      anchor_points: [
        { label: "高风险金融操作步步弹窗", reveal_at_ms: 3500 },
        { label: "人类沦为 Agent 的人肉 API", reveal_at_ms: 6500, highlight_metric: "核心困境" },
        { label: "高频确认导致用户彻底麻木", reveal_at_ms: 10000 },
      ],
    },
  ],
  original_highlights: [],
  subtitles: [
    {
      index: 1,
      start_ms: 3500,
      end_ms: 7000,
      text: "我们最终让用户成为了人肉 API",
      highlight_terms: ["API"],
    },
  ],
};

const calcMetadata: CalculateMetadataFunction<DualScreenRenderProps> = ({
  props,
}) => {
  const fps = props.fps || 30;
  const durationInFrames = Math.max(
    fps,
    Math.ceil(((props.duration_ms || 15000) / 1000) * fps)
  );
  return { durationInFrames, fps };
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="DualScreenVertical"
        component={DualScreenVertical}
        durationInFrames={450}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={DEFAULT_DEMO_PROPS}
        calculateMetadata={calcMetadata}
      />
      <Composition
        id="DualScreenLandscape"
        component={DualScreenLandscape}
        durationInFrames={450}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={DEFAULT_DEMO_PROPS}
        calculateMetadata={calcMetadata}
      />
      {/* 5 套视觉总监级美学基准画廊（精确匹配上屏 1080x760 比例） */}
      <Composition id="StyleA-LinearDarkCurve" component={StyleA_LinearDarkCurve} durationInFrames={90} fps={30} width={1080} height={760} />
      <Composition id="StyleB-FTEditorialBar" component={StyleB_FTEditorialBar} durationInFrames={90} fps={30} width={1080} height={760} />
      <Composition id="StyleC-BlueprintTopology" component={StyleC_BlueprintTopology} durationInFrames={90} fps={30} width={1080} height={760} />
      <Composition id="StyleD-VoxPaperDocumentary" component={StyleD_VoxPaperDocumentary} durationInFrames={90} fps={30} width={1080} height={760} />
      <Composition id="StyleE-CinematicChampagneRing" component={StyleE_CinematicChampagneRing} durationInFrames={90} fps={30} width={1080} height={760} />
      <Composition id="StyleGalleryReel" component={StyleGalleryReel} durationInFrames={450} fps={30} width={1080} height={760} />
      <Composition id="RichSpatial12sReel" component={RichSpatial12sReel} durationInFrames={360} fps={30} width={1080} height={760} />
      <Composition id="PureSpatial16sReel" component={PureSpatial16sReel} durationInFrames={480} fps={30} width={1080} height={760} />
    </>
  );
};
