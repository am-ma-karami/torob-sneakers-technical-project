import { useState } from "react";
import { Sparkles } from "lucide-react";
import { api } from "../lib/api";
import { formatNumber } from "../lib/format";
import type { Offer, QualityCategory, QualityEstimate } from "../lib/types";
import { qualityLabels } from "../lib/quality";

const labels: Record<QualityCategory, string> = qualityLabels;
const countries: Record<string, string> = {
  VN: "ویتنام",
  CN: "چین",
  IR: "ایران",
  TR: "ترکیه",
  ID: "اندونزی",
  US: "آمریکا",
  TH: "تایلند",
  KH: "کامبوج",
  IN: "هند",
  BD: "بنگلادش",
  MY: "مالزی",
  TW: "تایوان",
  IT: "ایتالیا",
  DE: "آلمان",
};

export function OfferQuality({ offer, slug }: { offer: Offer; slug: string }) {
  const [estimate, setEstimate] = useState<QualityEstimate | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState(false);
  const quality = offer.quality;
  const category = quality?.category || "unknown";
  async function guess() {
    setPending(true);
    setError(false);
    try {
      setEstimate(
        await api<QualityEstimate>(
          `/shoes/${slug}/offers/${offer.key}/quality-estimate`,
          undefined,
          {},
        ),
      );
    } catch {
      setError(true);
    } finally {
      setPending(false);
    }
  }
  return (
    <div className="offer-quality">
      <strong className="quality-evidence-title">
        شواهد کیفیت و اصالت این درگاه
      </strong>
      <p className="quality-authentication">
        اصالت مستقل: <b>نامشخص</b>؛ مدرک تأیید مستقل ثبت نشده است.
      </p>
      {offer.market === "foreign" &&
        offer.source_quality?.category === "original" && (
          <section
            className="quality-evidence-section"
            aria-label="برآورد کیفیت منبع"
          >
            <span className="quality-section-label">
              برآورد منبع · جدا از گفتهٔ فروشنده و تحلیل قیمت
            </span>
            <p>{offer.source_quality.message}</p>
            <p className="fine-print">
              برآورد بر اساس منبع فروش است؛ اصالت این جفت کفش مستقلاً تأیید نشده
              است.
            </p>
            <a
              href={offer.source_quality.source_url || undefined}
              target="_blank"
              rel="noopener noreferrer nofollow"
            >
              منبع مبنای برآورد
            </a>
            <small>
              بازبینی منبع: <bdi>{offer.source_quality.reviewed_on}</bdi>
            </small>
          </section>
        )}
      <section className="quality-evidence-section" aria-label="گفتهٔ فروشنده">
        <span className="quality-section-label">گفتهٔ فروشنده</span>
        <div className="offer-quality-heading">
          <strong>کیفیت: {labels[category]}</strong>
          <span>
            {category === "unknown"
              ? "ادعای مشخصی ثبت نشده"
              : "به گفتهٔ فروشنده"}
          </span>
          {quality?.stale && (
            <span className="quality-stale">
              گفتهٔ قدیمی؛ نیازمند بررسی دوباره
            </span>
          )}
          {quality?.country && (
            <span>
              کشورِ ذکرشده: {countries[quality.country] || quality.country}
            </span>
          )}
        </div>
        {(category !== "unknown" || !!quality?.evidence.length) && (
          <details>
            <summary>متن و منبع ادعای فروشنده</summary>
            {quality?.evidence.map((text, i) => (
              <blockquote key={i} dir="auto">
                {text}
              </blockquote>
            ))}
            <p>{quality?.disclaimer}</p>
            <p>
              این برچسب مربوط به همین پیشنهاد فروشگاه است. مشخصات آزمایشگاهی
              صفحه مربوط به مدل مرجع اصلی است.
            </p>
            {quality?.captured_at && (
              <time dateTime={quality.captured_at}>
                {new Date(quality.captured_at).toISOString().slice(0, 10)}
              </time>
            )}
            {quality?.stale && (
              <span> — اطلاعات قدیمی؛ پیش از خرید دوباره بررسی کن.</span>
            )}
            {quality?.source_url && (
              <a
                href={quality.source_url}
                target="_blank"
                rel="noopener noreferrer nofollow"
              >
                {" "}
                صفحهٔ منبع
              </a>
            )}
          </details>
        )}
      </section>
      <section className="quality-evidence-section" aria-label="تحلیل قیمت">
        <span className="quality-section-label">
          تحلیل قیمت · بدون داوری اصالت
        </span>
        {offer.price_comparison ? (
          <div className="quality-estimate" aria-label="مقایسهٔ آماری قیمت">
            <strong>مقایسه با قیمت فروشگاه‌های خارجی</strong>
            <p>{offer.price_comparison.message}</p>
            {offer.price_comparison.quality_hypothesis && (
              <section className="quality-estimate" aria-label="حدس کیفیت از قیمت">
                <strong>
                  {offer.price_comparison.quality_hypothesis.label} · برآورد
                  احتمالی قیمت
                </strong>
                <p>{offer.price_comparison.quality_hypothesis.message}</p>
                <small>
                  این برآورد از گفتهٔ فروشنده جداست؛ احتمال عددی یا تأیید اصالت
                  نیست.
                </small>
              </section>
            )}
            {offer.price_comparison.status === "available" && (
              <p>
                میانهٔ قیمت {formatNumber(offer.price_comparison.retailers)}{" "}
                فروشگاه:{" "}
                {formatNumber(offer.price_comparison.reference_median_toman!)}{" "}
                تومان؛ نسبت قیمت این پیشنهاد به مرجع:{" "}
                <bdi>{offer.price_comparison.ratio}</bdi>.
              </p>
            )}
            <small>
              {offer.price_comparison.caveat ||
                "دادهٔ ناکافی، به معنی تقلبی بودن نیست؛ کیفیت اعلام‌شدهٔ فروشنده جداگانه نمایش داده می‌شود."}
            </small>
            {!!offer.price_comparison.fx?.length && (
              <details>
                <summary>منبع و زمان نرخ تبدیل</summary>
                {offer.price_comparison.fx.map((fx) => (
                  <p key={fx.currency}>
                    <bdi>
                      {fx.currency}:{" "}
                      {formatNumber(Number(fx.rate_toman_per_unit))}
                    </bdi>{" "}
                    تومان ·{" "}
                    <a
                      href={fx.source_url}
                      target="_blank"
                      rel="noopener noreferrer nofollow"
                    >
                      {fx.source}
                    </a>{" "}
                    ·{" "}
                    <time dateTime={fx.fetched_at}>
                      {new Date(fx.fetched_at).toISOString()}
                    </time>
                  </p>
                ))}
              </details>
            )}
            {offer.price_comparison.comparison_scope ===
              "model_level_size_color_unverified" && (
              <p className="fine-print">
                مرجع در سطح مدل است؛ یکسان‌بودن دقیق سایز و رنگ تأیید نشده است.
              </p>
            )}
            {!!offer.price_comparison.references?.length && (
              <details>
                <summary>قیمت‌ها و فروشگاه‌های مبنای مقایسه</summary>
                <ul>
                  {offer.price_comparison.references.map((reference, index) => (
                    <li key={`${reference.source_url}-${index}`}>
                      {reference.source_url ? (
                        <a
                          href={reference.source_url}
                          target="_blank"
                          rel="noopener noreferrer nofollow"
                        >
                          {reference.retailer}
                        </a>
                      ) : (
                        reference.retailer
                      )}
                      {" · "}
                      <bdi>
                        {reference.price_amount} {reference.currency}
                      </bdi>
                      {" · "}
                      {formatNumber(reference.price_toman)} تومان
                      {" · بررسی در "}
                      <time dateTime={reference.checked_at}>
                        {new Date(reference.checked_at).toISOString()}
                      </time>
                    </li>
                  ))}
                </ul>
                <p className="fine-print">
                  شناسه‌های متعلق به یک دامنه یک فروشگاه حساب می‌شوند؛ مالکیت
                  مستقل فروشگاه‌ها تأیید نشده است.
                </p>
                {offer.price_comparison.references_truncated && (
                  <p>فقط بخشی از شواهد در این فهرست نمایش داده شده است.</p>
                )}
              </details>
            )}
          </div>
        ) : (
          <p>نامشخص؛ قیمت‌های تازه و قابل‌مقایسهٔ کافی ثبت نشده‌اند.</p>
        )}
      </section>
      <section
        className="quality-evidence-section"
        aria-label="تحلیل هوش مصنوعی"
      >
        <span className="quality-section-label">
          تحلیل هوش مصنوعی · جدا از گفتهٔ فروشنده
        </span>
        {!estimate && !pending && (
          <p>نوع کیفیت: نامشخص؛ بررسی هوش مصنوعی انجام نشده است.</p>
        )}
        {offer.market === "iran" && (
          <div>
            <p className="fine-print">
              قیمت به‌تنهایی اصالت را مشخص نمی‌کند؛ کشور از قیمت حدس زده
              نمی‌شود.
            </p>
            {!estimate && (
              <button
                className="button secondary quality-guess"
                disabled={pending}
                onClick={guess}
                type="button"
              >
                <Sparkles size={15} aria-hidden="true" />
                {pending ? "در حال بررسی…" : "حدس هوش مصنوعی از قیمت"}
              </button>
            )}
            <div role="status" aria-live="polite">
              {error && <p>ارتباط برقرار نشد؛ دوباره تلاش کن.</p>}
              {estimate && (
                <div className="quality-estimate">
                  {estimate.status === "estimated" && (
                    <strong>حدس کم‌اطمینان: {labels[estimate.category]}</strong>
                  )}
                  {estimate.status !== "estimated" && (
                    <strong>نوع کیفیت: نامشخص</strong>
                  )}
                  <p>{estimate.message}</p>
                  {estimate.inputs.reference_median_toman != null && (
                    <small>
                      قیمت این پیشنهاد:{" "}
                      {formatNumber(estimate.inputs.listing_price_toman!)}{" "}
                      تومان؛ میانهٔ قیمت‌های مشاهده‌شدهٔ خارجی:{" "}
                      {formatNumber(estimate.inputs.reference_median_toman)}{" "}
                      تومان. این اختلاف قیمت تأیید اصالت نیست.
                    </small>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
        {offer.market !== "iran" && (
          <p className="fine-print">
            مقایسهٔ قیمت و حدس AI برای درگاه‌های داخلی ارائه می‌شود؛ خارجی بودن
            فروشگاه مدرک اصالت نیست.
          </p>
        )}
      </section>
    </div>
  );
}
