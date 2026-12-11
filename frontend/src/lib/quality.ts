import type { QualityCategory } from "./types";

export const qualityLabels: Record<QualityCategory, string> = {
  original: "اصل",
  master_quality: "مستر کوالیتی",
  high_copy: "های‌کپی",
  other: "تولید داخل / سایر",
  unknown: "نامشخص",
  conflicting: "گفته‌های متناقض",
};
