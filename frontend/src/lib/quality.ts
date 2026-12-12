import type { QualityCategory } from "./types";

export const qualityLabels: Record<QualityCategory, string> = {
  original: "اصل",
  master_quality: "مستر کوالیتی",
  high_copy: "های‌کپی",
  other: "تولید داخل / سایر",
  unknown: "نامشخص",
  conflicting: "گفته‌های متناقض",
};

export function priceSignalLabel(signal: string): string {
  return (
    (
      {
        far_below_reference: "بسیار پایین‌تر از مرجع",
        above_reference_range: "بالاتر از مرجع",
        within_reference_range: "در بازهٔ مرجع",
      } as Record<string, string>
    )[signal] ?? ""
  );
}

export function offerQualityLine(
  offer: import("./types").Offer,
): string | null {
  const quality = offer.quality;
  if (quality?.category === "conflicting") return "گفته‌های متناقض فروشنده";
  if (quality && quality.category !== "unknown") {
    return `${qualityLabels[quality.category]} · ${quality.stale ? "گفتهٔ قدیمی فروشنده" : "به گفتهٔ فروشنده"}`;
  }
  if (offer.market === "foreign" && offer.source_quality?.category === "original")
    return offer.source_quality.message;
  const comparison = offer.price_comparison;
  if (
    comparison?.status === "available" &&
    comparison.signal &&
    priceSignalLabel(comparison.signal)
  )
    return `تحلیل قیمت: ${priceSignalLabel(comparison.signal)}`;
  return offer.market === "foreign" ? "نوع کیفیت تأیید نشده" : null;
}
