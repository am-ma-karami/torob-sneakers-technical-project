import { ProductFeedback } from "./ProductFeedback";
import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpLeft, Globe2, Store } from "lucide-react";
import { useStoreImpressions } from "../lib/storeTracking";
import { api } from "../lib/api";
import { formatNumber, latinDigits } from "../lib/format";
import type { QualitySummary, StoreOffersResult } from "../lib/types";
import { OfferQuality } from "./OfferQuality";
import { OfferQualityPreview } from "./OfferQualityPreview";
import { QualityEvidenceSummary } from "./QualityEvidenceSummary";

const originalPrice = new Intl.NumberFormat("en-US", {
  maximumFractionDigits: 2,
});
const currencies: Record<string, string> = {
  USD: "دلار آمریکا",
  EUR: "یورو",
  GBP: "پوند",
  AUD: "دلار استرالیا",
  IRT: "تومان",
  IRR: "ریال",
};
const dateFormatter = new Intl.DateTimeFormat("fa-IR-u-nu-latn", {
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "Asia/Tehran",
});
export function storeDate(value: string | null | undefined) {
  if (!value || Number.isNaN(new Date(value).getTime())) return "نامشخص";
  return dateFormatter.format(new Date(value));
}

export function StoreOffers({
  slug,
  qualitySummary,
  evidence = false,
  initialMarket = "all",
  initialPage = 1,
  focusOfferKey,
  variants = [],
}: {
  slug: string;
  qualitySummary?: QualitySummary;
  evidence?: boolean;
  initialMarket?: "all" | "iran" | "foreign";
  initialPage?: number;
  focusOfferKey?: string;
  variants?: { key: string; name: string }[];
}) {
  const [market, setMarket] = useState<"all" | "iran" | "foreign">(
    initialMarket,
  );
  const [quality, setQuality] = useState("");
  const [size, setSize] = useState("");
  const [variant, setVariant] = useState("");
  const [onlyFresh, setOnlyFresh] = useState(false);
  const [page, setPage] = useState(initialPage);
  const query = useQuery({
    queryKey: [
      "store-offers",
      slug,
      market,
      page,
      size,
      variant,
      onlyFresh,
      quality,
    ],
    queryFn: ({ signal }) => {
      const params = new URLSearchParams({
        source: "ShoeStoreLinks",
        sort: "buying",
        page_size: "6",
        page: String(page),
      });
      if (market !== "all") params.set("market", market);
      if (size) {
        params.set("size", size);
        params.set("size_system", "EU");
      }
      if (variant) params.set("variant_key", variant);
      if (quality) params.set("seller_quality", quality);
      if (onlyFresh) {
        params.set("fresh_only", "true");
        params.set("availability", "in_stock");
      }
      return api<StoreOffersResult>(`/shoes/${slug}/offers?${params}`, signal);
    },
  });
  const data = query.data;
  const root = useRef<HTMLElement>(null);
  useEffect(() => {
    if (!focusOfferKey || !/^[a-f0-9]{64}$/.test(focusOfferKey)) return;
    const target = root.current?.querySelector<HTMLElement>(
      `[data-offer-key="${focusOfferKey}"]`,
    );
    target?.scrollIntoView({ block: "start" });
  }, [focusOfferKey, data]);
  useStoreImpressions(
    root,
    data?.shoe_id,
    (data?.items || []).map((offer) => offer.key).join(":"),
  );
  const rateEntries = new Map(
    (data?.items || [])
      .filter((offer) => offer.conversion?.kind === "free_market")
      .map((offer) => [offer.currency!, offer.conversion!]),
  );
  return (
    <section
      ref={root}
      id="stores"
      className={`panel store-offers ${evidence ? "evidence-view" : "compact-stores"}`}
      aria-labelledby="stores-title"
      aria-busy={query.isFetching}
    >
      <div className="store-offers-heading">
        <div>
          <span className="eyebrow">
            <Store size={15} aria-hidden="true" /> پیدا کردن فروشگاه
          </span>
          <h2 id="stores-title">قیمت و فروشگاه‌ها</h2>
          <p className="fine-print">
            قیمت‌ها به تومان و بدون هزینهٔ ارسال‌اند، مگر جمع با ارسال صریحاً
            نوشته شده باشد. رنگ و سایز را با فروشگاه تطبیق بده.
          </p>
          <p className="fine-print">
            در ترتیب خرید، تازگی اطلاعات و قیمت ملاک‌اند؛ جایگاه پولی در این
            فهرست تعریف نشده است.
          </p>
        </div>
        <span className="store-price-unit">تومان</span>
      </div>
      <p className="fine-print">
        اندازه‌ها و آزمایش‌های فنی مربوط به مدل مرجع‌اند؛ عملکرد نسخهٔ مستر یا
        های‌کپی همان فروشگاه تأیید نشده است.
      </p>
      <div className="store-purchase-filters">
        <label>
          کیفیت به گفتهٔ فروشنده
          <select
            value={quality}
            onChange={(e) => {
              setQuality(e.target.value);
              setPage(1);
            }}
          >
            <option value="">همه</option>
            <option value="original">اصل، به گفتهٔ فروشنده</option>
            <option value="master_quality">مستر، به گفتهٔ فروشنده</option>
            <option value="high_copy">های‌کپی، به گفتهٔ فروشنده</option>
            <option value="unknown">نامشخص</option>
          </select>
        </label>
        <label>
          سایز اروپایی
          <input
            aria-label="سایز اروپایی"
            value={size}
            maxLength={8}
            placeholder="مثلاً 42"
            onChange={(e) => {
              setSize(latinDigits(e.target.value.trim()));
              setPage(1);
            }}
          />
        </label>
        {variants.length > 0 && (
          <label>
            رنگ و نسخه
            <select
              value={variant}
              onChange={(e) => {
                setVariant(e.target.value);
                setPage(1);
              }}
            >
              <option value="">همهٔ نسخه‌ها</option>
              {variants.map((v) => (
                <option key={v.key} value={v.key}>
                  {v.name}
                </option>
              ))}
            </select>
          </label>
        )}
        <label>
          <input
            type="checkbox"
            checked={onlyFresh}
            onChange={(e) => {
              setOnlyFresh(e.target.checked);
              setPage(1);
            }}
          />
          فقط موجودی تازه
        </label>
      </div>
      {!evidence && qualitySummary && (
        <QualityEvidenceSummary
          summary={qualitySummary}
          href={`/shoes/${slug}/evidence`}
        />
      )}
      <div className="store-markets" role="group" aria-label="بازار فروشگاه">
        {(
          [
            ["all", "همه"],
            ["iran", "ایران"],
            ["foreign", "خارج از ایران"],
          ] as const
        ).map(([key, title]) => {
          const counts = data?.market_counts;
          const count =
            key === "all"
              ? (counts?.iran || 0) + (counts?.foreign || 0)
              : counts?.[key] || 0;
          return (
            <button
              key={key}
              type="button"
              aria-pressed={market === key}
              onClick={() => {
                setMarket(key);
                setPage(1);
              }}
            >
              {title} {data && <span>{formatNumber(count)}</span>}
            </button>
          );
        })}
      </div>
      {data && !query.isError && (data.market_counts.iran || 0) === 0 && (
        <div className="store-domestic-fallback" role="status">
          <Store size={22} aria-hidden="true" />
          <div>
            <h3>گزینهٔ داخلی پیدا نشد</h3>
            <p>
              برای این مدل هنوز فروشگاه داخلی پیدا نکرده‌ایم.
              {(data.market_counts.foreign || 0) > 0
                ? " لینک‌های خارجی با وضعیت موجودی خودشان در دسترس‌اند؛ ارسال به ایران را با فروشگاه بررسی کن."
                : " فعلاً لینک فروشگاه خارجی هم در دسترس نیست."}
            </p>
          </div>
          {market !== "foreign" && (data.market_counts.foreign || 0) > 0 && (
            <button
              type="button"
              className="button secondary"
              onClick={() => {
                setMarket("foreign");
                setPage(1);
              }}
            >
              دیدن فروشگاه‌های خارجی
            </button>
          )}
        </div>
      )}
      {query.isPending ? (
        <p role="status" className="store-loading">
          در حال دریافت فروشگاه‌ها…
        </p>
      ) : query.isError ? (
        <div role="alert" className="store-empty">
          <p>فهرست فروشگاه‌ها دریافت نشد.</p>
          <button onClick={() => query.refetch()}>تلاش دوباره</button>
        </div>
      ) : data && data.total > 0 ? (
        <>
          <ul className="store-offer-list">
            {data.items.map((offer) => (
              <li
                key={offer.key}
                id={`offer-${offer.key}`}
                className="store-offer"
                data-offer-key={offer.key}
              >
                <div className="store-offer-identity">
                  <span className="store-market-icon" aria-hidden="true">
                    {offer.market === "iran" ? (
                      <Store size={20} />
                    ) : (
                      <Globe2 size={20} />
                    )}
                  </span>
                  <div>
                    <h3 dir="auto">{offer.retailer}</h3>
                    <small>
                      {offer.market === "iran"
                        ? "فروشگاه داخلی"
                        : "فروشگاه خارجی"}
                    </small>
                    {evidence && offer.store_product_title && (
                      <small className="store-product-title" dir="auto">
                        {offer.store_product_title}
                      </small>
                    )}
                  </div>
                </div>
                <div className="store-offer-price">
                  <strong>
                    {offer.price_toman != null ? (
                      <>
                        <bdi>{formatNumber(offer.price_toman)}</bdi>{" "}
                        <small>تومان</small>
                      </>
                    ) : (
                      "قیمت نامشخص"
                    )}
                  </strong>
                  {offer.price != null &&
                    offer.currency &&
                    offer.market === "foreign" && (
                      <small>
                        قیمت اصلی:{" "}
                        <bdi>
                          {originalPrice.format(offer.price)}{" "}
                          {currencies[offer.currency] || offer.currency}
                        </bdi>
                      </small>
                    )}
                  {offer.market === "foreign" && offer.price_toman != null && (
                    <small>برآورد با نرخ بازار آزاد</small>
                  )}
                  {offer.price != null && offer.price_toman == null && (
                    <small>نرخ تبدیل در دسترس نیست</small>
                  )}
                </div>
                <div className="store-offer-meta">
                  {offer.freshness === "expired" && (
                    <small className="store-stale-warning">
                      قیمت ثبت‌شده قدیمی است؛ پیش از خرید دوباره بررسی کن.
                    </small>
                  )}
                  <span>
                    {offer.availability === "in_stock"
                      ? "موجود در آخرین بررسی"
                      : offer.availability === "out_of_stock"
                        ? "ناموجود در آخرین بررسی"
                        : "موجودی را در فروشگاه بررسی کن"}
                  </span>
                  <small>
                    ثبت اطلاعات:{" "}
                    <bdi>{storeDate(offer.checked_at || offer.snapshot)}</bdi>
                  </small>
                </div>
                <a
                  href={
                    data.shoe_id
                      ? `/api/out/${data.shoe_id}/${offer.key}`
                      : offer.url
                  }
                  target="_blank"
                  rel="noopener noreferrer nofollow"
                  className="button secondary store-visit"
                  aria-label={`مشاهده در ${offer.retailer}`}
                >
                  {offer.url_type === "model_listing"
                    ? "مشاهدهٔ مدل"
                    : "مشاهده در فروشگاه"}
                  <ArrowUpLeft size={16} aria-hidden="true" />
                </a>
                {offer.total_price_toman != null && (
                  <p className="fine-print">
                    قیمت با ارسال سراسری {formatNumber(offer.total_price_toman)}{" "}
                    تومان
                  </p>
                )}
                <ProductFeedback
                  shoeId={data.shoe_id ?? undefined}
                  offerKey={offer.key}
                />
                {evidence ? (
                  <OfferQuality
                    key={`${offer.key}:${offer.checked_at || ""}`}
                    offer={offer}
                    slug={slug}
                  />
                ) : (
                  <OfferQualityPreview
                    offer={offer}
                    href={`/shoes/${slug}/evidence?market=${market}&page=${page}&offer=${offer.key}#offer-${offer.key}`}
                  />
                )}
              </li>
            ))}
          </ul>
          {data.pages > 1 && (
            <nav className="store-pagination" aria-label="صفحه‌های فروشگاه">
              <button
                onClick={() => setPage((p) => p - 1)}
                disabled={page <= 1 || query.isFetching}
              >
                قبلی
              </button>
              <span role="status">
                صفحهٔ {formatNumber(page)} از {formatNumber(data.pages)}
              </span>
              <button
                onClick={() => setPage((p) => p + 1)}
                disabled={page >= data.pages || query.isFetching}
              >
                بعدی
              </button>
            </nav>
          )}
          {evidence && rateEntries.size > 0 && (
            <div className="store-rate-basis">
              <h3>مبنای تبدیل قیمت خارجی</h3>
              {[...rateEntries].map(([currency, conversion]) => (
                <p key={currency}>
                  هر {currencies[currency] || currency}:{" "}
                  <bdi>
                    {formatNumber(Number(conversion.rate_toman_per_unit))}
                  </bdi>{" "}
                  تومان ·{" "}
                  <a
                    href={conversion.source_url || undefined}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    {conversion.source}
                  </a>
                  <small>
                    دریافت نرخ: <bdi>{storeDate(conversion.fetched_at)}</bdi> ·
                    زمان اعلام منبع:{" "}
                    {latinDigits(conversion.source_time_label || "نامشخص")}
                    {conversion.stale
                      ? " · نرخ ذخیره‌شده؛ نیازمند به‌روزرسانی"
                      : ""}
                  </small>
                </p>
              ))}
              <p className="fine-print">
                این مبلغ فقط تبدیل قیمت کالاست؛ هزینهٔ ارسال، مالیات و گمرک در آن
                محاسبه نشده است.
              </p>
            </div>
          )}
        </>
      ) : data && (data.market_counts.iran || 0) === 0 ? null : (
        <p className="store-empty">
          برای این مدل در این بازار فروشگاهی پیدا نشد.
        </p>
      )}
    </section>
  );
}
