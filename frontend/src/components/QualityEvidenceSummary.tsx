import { Info } from "lucide-react";
import type { QualitySummary } from "../lib/types";
import { qualityLabels } from "../lib/quality";
import { formatNumber } from "../lib/format";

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
  return (
    <div
      className={`quality-summary ${compact ? "compact" : "expanded"}`}
      data-status={summary?.status ?? "unknown"}
    >
      <div className="quality-summary-title">
        <Info size={16} aria-hidden="true" />
        <span>کیفیت درگاه‌های داخلی</span>
      </div>
      <div className="quality-summary-badges">
        {categories.length ? (
          categories.map(({ category, listings }) => (
            <span className="quality-claim" key={category}>
              <b>{qualityLabels[category]}</b>
              <span>به گفتهٔ فروشنده</span>
              {!compact && <small>{formatNumber(listings)} درگاه</small>}
            </span>
          ))
        ) : (
          <strong>نامشخص؛ مدرک کافی ثبت نشده</strong>
        )}
      </div>
      {compact ? (
        <small>
          {!!summary?.unknown_listings && (
            <span>
              {formatNumber(summary.unknown_listings)} درگاه نامشخص ·{" "}
            </span>
          )}
          {!!summary?.conflicting_listings && <span>گفته‌های متناقض · </span>}
          اصالت مستقل: نامشخص · <a href={href}>شواهد هر درگاه</a>
        </small>
      ) : (
        <>
          <p>
            اصالت مستقل: <b>نامشخص</b>؛ برچسب‌ها گفتهٔ فروشنده‌اند.
          </p>
          <details>
            <summary>جزئیات شواهد و محدودیت‌ها</summary>
            <p>
              این مدل ممکن است با کیفیت‌های متفاوت عرضه شود؛ گفتهٔ هر فروشنده فقط
              مربوط به همان درگاه است.
            </p>
            <p className="fine-print">
              اندازه‌های صفحه مربوط به مدل مرجع اصلی‌اند؛ عملکرد نسخهٔ مستر یا
              های‌کپی را تأیید نمی‌کنند. کیفیت سایز و رنگ انتخابی را در همان
              درگاه بررسی کن.
            </p>
            {!!summary?.unknown_listings && (
              <p className="fine-print">
                {formatNumber(summary.unknown_listings)} درگاه با کیفیت نامشخص
                یا شواهد قدیمی.
              </p>
            )}
            {!!summary?.conflicting_listings && (
              <p className="fine-print">
                {formatNumber(summary.conflicting_listings)} درگاه با گفته‌های
                متناقض.
              </p>
            )}
            {!!summary?.stale_listings && (
              <p className="fine-print">
                ادعاهای قدیمی در برچسب فعلی حساب نشده‌اند؛ متن و تاریخ آن‌ها در
                هر درگاه باقی است.
              </p>
            )}
          </details>
          <a className="text-link" href={href}>
            دیدن شواهد کیفیت و اصالت هر درگاه
          </a>
        </>
      )}
    </div>
  );
}
