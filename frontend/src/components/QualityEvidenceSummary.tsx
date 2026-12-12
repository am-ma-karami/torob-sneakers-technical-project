import { Link } from "react-router-dom";
import type { QualitySummary } from "../lib/types";
import { qualityLabels, priceSignalLabel } from "../lib/quality";

export function QualityEvidenceSummary({
  summary,
  compact = false,
  href = "#stores",
}: {
  summary?: QualitySummary;
  compact?: boolean;
  href?: string;
}) {
  const categories = summary?.categories ?? [];
  const signals = summary?.price_signals ?? [];
  const text = categories.length
    ? `${categories.map(({ category }) => qualityLabels[category]).join(" / ")} · به گفتهٔ فروشنده`
    : signals.length === 1
      ? `تحلیل قیمت: ${priceSignalLabel(signals[0])}`
      : signals.length > 1
        ? "تحلیل قیمت: بازه‌های متفاوت در فروشگاه‌ها"
        : null;
  return (
    <div
      className={`quality-summary quality-inline ${compact ? "compact" : ""}`}
    >
      {text && <span className="quality-inline-text">{text}</span>}
      <Link to={href}>شواهد و جزئیات</Link>
    </div>
  );
}
