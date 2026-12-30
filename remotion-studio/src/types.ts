export interface CardAnchorPoint {
  label: string;
  reveal_at_ms: number;
  highlight_metric?: string;
}

export interface DualScreenScene {
  scene_id: string;
  start_ms: number;
  end_ms: number;
  component:
    | "SpatialModalCascade"
    | "SpatialProtocolChip"
    | "EditorialDataBenchmark"
    | "SpatialParadigmDuel"
    | "HeroChapterCard"
    | "ProgressiveListCard"
    | "MetricCompareCard"
    | "KineticQuoteCard"
    | "PopupStormVisual"
    | "AnimatedFlowDiagram"
    | "SplitContrastStage"
    | "KineticMagazineStage"
    | "AnimatedChartStage"
    | "TimelineEvolutionStage";
  visual_payload?: Record<string, unknown>;
  eyebrow?: string;
  main_title: string;
  anchor_points: CardAnchorPoint[];
  lower_video_start_ms?: number;
  sfx_in?: boolean;
}

export interface OriginalClipHighlight {
  source_video_path: string;
  source_start_ms: number;
  source_end_ms: number;
  timeline_insert_ms: number;
  speaker_name: string;
  english_quote: string;
  chinese_translation: string;
  zoom_scale?: number;
}

export interface SubtitleLine {
  index: number;
  start_ms: number;
  end_ms: number;
  text: string;
  highlight_terms?: string[];
}

export type BrandThemeKey =
  | "swiss_editorial_paper"
  | "bloomberg_amber_terminal"
  | "nordic_slate_blue"
  | "documentary_warm_film"
  | "emerald_clean_minimal"
  | "monochrome_ink_blueprint"
  | "tech_deep_blue"
  | "investment_slate_green"
  | "cognition_dark_gray";

export interface DualScreenRenderProps {
  [key: string]: unknown;
  episode_id: string;
  brand_theme: BrandThemeKey;
  duration_ms: number;
  fps: number;
  header_title: string;
  header_subtitle: string;
  header_intro_sec: number;
  speaker_credit: string;
  cta_text: string;
  transparent_lecture_hole?: boolean;
  scenes: DualScreenScene[];
  original_highlights: OriginalClipHighlight[];
  subtitles: SubtitleLine[];
}
