import { BrandThemeKey } from "./types";

export interface BrandTheme {
  bgTop: string;
  bgBottom: string;
  cardBg: string;
  cardBorder: string;
  accentPrimary: string;
  accentSecondary: string;
  textPrimary: string;
  textSecondary: string;
  subtitleBarBg: string;
  subtitleText: string;
  highlightWord: string;
}

const SWISS_EDITORIAL_PAPER: BrandTheme = {
  bgTop: "#F6F3EC",
  bgBottom: "#EAE4D7",
  cardBg: "rgba(255, 253, 248, 0.96)",
  cardBorder: "rgba(28, 25, 23, 0.28)",
  accentPrimary: "#D9381E",
  accentSecondary: "#0F766E",
  textPrimary: "#18181B",
  textSecondary: "#52525B",
  subtitleBarBg: "rgba(24, 24, 27, 0.95)",
  subtitleText: "#FAF7F2",
  highlightWord: "#F59E0B",
};

const BLOOMBERG_AMBER_TERMINAL: BrandTheme = {
  bgTop: "#0A0D12",
  bgBottom: "#05070A",
  cardBg: "rgba(17, 22, 31, 0.96)",
  cardBorder: "rgba(245, 158, 11, 0.42)",
  accentPrimary: "#F59E0B",
  accentSecondary: "#10B981",
  textPrimary: "#F8FAFC",
  textSecondary: "#94A3B8",
  subtitleBarBg: "rgba(180, 83, 9, 0.95)",
  subtitleText: "#FFFFFF",
  highlightWord: "#FEF08A",
};

const NORDIC_SLATE_BLUE: BrandTheme = {
  bgTop: "#0F172A",
  bgBottom: "#070D19",
  cardBg: "rgba(22, 34, 56, 0.96)",
  cardBorder: "rgba(56, 189, 248, 0.40)",
  accentPrimary: "#38BDF8",
  accentSecondary: "#94A3B8",
  textPrimary: "#F1F5F9",
  textSecondary: "#94A3B8",
  subtitleBarBg: "rgba(3, 105, 161, 0.95)",
  subtitleText: "#FFFFFF",
  highlightWord: "#BAE6FD",
};

const DOCUMENTARY_WARM_FILM: BrandTheme = {
  bgTop: "#171311",
  bgBottom: "#0C0908",
  cardBg: "rgba(33, 27, 24, 0.96)",
  cardBorder: "rgba(229, 184, 105, 0.40)",
  accentPrimary: "#E5B869",
  accentSecondary: "#D97757",
  textPrimary: "#F7F2EA",
  textSecondary: "#B6A99A",
  subtitleBarBg: "rgba(120, 53, 15, 0.95)",
  subtitleText: "#FEF3C7",
  highlightWord: "#FDE68A",
};

const EMERALD_CLEAN_MINIMAL: BrandTheme = {
  bgTop: "#091916",
  bgBottom: "#040D0B",
  cardBg: "rgba(15, 38, 33, 0.96)",
  cardBorder: "rgba(45, 212, 191, 0.38)",
  accentPrimary: "#2DD4BF",
  accentSecondary: "#86EFAC",
  textPrimary: "#ECFDF5",
  textSecondary: "#8FB3AA",
  subtitleBarBg: "rgba(15, 118, 110, 0.95)",
  subtitleText: "#FFFFFF",
  highlightWord: "#A7F3D0",
};

const MONOCHROME_INK_BLUEPRINT: BrandTheme = {
  bgTop: "#0A1D37",
  bgBottom: "#051020",
  cardBg: "rgba(14, 39, 74, 0.96)",
  cardBorder: "rgba(226, 232, 240, 0.42)",
  accentPrimary: "#22D3EE",
  accentSecondary: "#FFFFFF",
  textPrimary: "#FFFFFF",
  textSecondary: "#93C5FD",
  subtitleBarBg: "rgba(29, 78, 216, 0.95)",
  subtitleText: "#FFFFFF",
  highlightWord: "#67E8F9",
};

export const BRAND_THEMES: Record<BrandThemeKey, BrandTheme> = {
  swiss_editorial_paper: SWISS_EDITORIAL_PAPER,
  bloomberg_amber_terminal: BLOOMBERG_AMBER_TERMINAL,
  nordic_slate_blue: NORDIC_SLATE_BLUE,
  documentary_warm_film: DOCUMENTARY_WARM_FILM,
  emerald_clean_minimal: EMERALD_CLEAN_MINIMAL,
  monochrome_ink_blueprint: MONOCHROME_INK_BLUEPRINT,
  // Backward-compatible keys mapped strictly to public non-purple themes
  tech_deep_blue: NORDIC_SLATE_BLUE,
  investment_slate_green: EMERALD_CLEAN_MINIMAL,
  cognition_dark_gray: DOCUMENTARY_WARM_FILM,
};

export const FONT_STACK =
  '"Microsoft YaHei", "PingFang SC", "Noto Sans SC", "Segoe UI", sans-serif';
