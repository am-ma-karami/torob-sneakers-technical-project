import { BuyingPilot, type Pilot } from "./BuyingPilot";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Database, RefreshCw } from "lucide-react";
import { adminApi } from "../../lib/admin";
import { formatNumber as n } from "../../lib/format";
import "./dataset-quality.css";
import { DatasetHealth, type CatalogHealth } from "./DatasetHealth";

type Source = {
  source: string;
  retailer_id: string;
  retailer_name: string;
  listings: number;
  eligible_snapshots: number;
  refresh_snapshot: number;
  review_exact_identity: number;
  verify_price_currency: number;
  unknown_quality: number;
  stale_quality?: number;
  unapproved_url: number;
};
type DatasetReport = {
  version: string;
  generated_at: string;
  totals: {
    catalog_models: number;
    domestic_listings: number;
    linked_models: number;
    eligible_snapshot_models: number;
    missing_domestic_models: number;
  };
  sources: Source[];
  missing_examples: { id: number; name: string; slug: string }[];
  stored_vectors: { e5_text: number; clip_text: number; clip_image: number };
  model_roles: {
    intent_and_language: { model: string };
    semantic_text: { model: string };
    appearance_and_text_fallback: { model: string };
  };
  buying_health?: {
    priority_models: number;
    priority_fresh: number;
    target_ratio: number;
    alerts: { code: string; severity: string; message: string }[];
  };
  maintenance?: {
    status: string;
    backup_status: string;
    backup_verified_at?: string;
    updated_observations?: number;
  };
  buying_pilot?: Pilot;
  catalog_health?: CatalogHealth;
};

export function DatasetQuality() {
  const query = useQuery({
    queryKey: ["admin", "dataset"],
    staleTime: 30_000,
    queryFn: ({ signal }) => adminApi<DatasetReport>("/dataset", { signal }),
    retry: false,
  });
  const data = query.data;
  return (
    <section
      className="admin-content dataset-content"
      aria-labelledby="dataset-heading"
    >
      <header className="admin-heading">
        <div>
          <span className="eyebrow">داده و شواهد</span>
          <h1 id="dataset-heading">کیفیت منابع ایرانی</h1>
          <p>پوشش لینک‌ها، تازگی اطلاعات و اولویت بازبینی هر فروشگاه.</p>
        </div>
        <button onClick={() => query.refetch()} disabled={query.isFetching}>
          <RefreshCw size={17} aria-hidden="true" />{" "}
          {query.isFetching ? "در حال بررسی…" : "به‌روزرسانی گزارش"}
        </button>
      </header>
      {query.isPending ? (
        <p role="status">در حال خواندن کیفیت داده‌ها…</p>
      ) : query.isError ? (
        <div role="alert" className="admin-error">
          <p>{query.error.message}</p>
          <button onClick={() => query.refetch()}>تلاش دوباره</button>
        </div>
      ) : (
        data && (
          <>
            {data.buying_health && (
              <div className="admin-definition">
                <strong>
                  مدل‌های اولویت‌دار با مشاهدهٔ تازه{" "}
                  {n(data.buying_health.priority_fresh)} /{" "}
                  {n(data.buying_health.priority_models)}
                </strong>
                <p>
                  هدف عملیاتی اولیه، پوشش 80 درصد از 20 مدل دارای بالاترین
                  امتیاز کاتالوگ است. این انتخاب، آمار تقاضای واقعی نیست.
                </p>
                {data.buying_health.alerts.map((a) => (
                  <p role="alert" key={a.code}>
                    {a.message}
                  </p>
                ))}
              </div>
            )}
            {data.buying_pilot && <BuyingPilot pilot={data.buying_pilot} />}
            <div className="admin-stats" aria-label="پوشش مدل‌ها">
              {[
                ["مدل‌های کاتالوگ", data.totals.catalog_models],
                ["مدل دارای لینک ایرانی", data.totals.linked_models],
                [
                  "مدل با مشاهدهٔ معتبر خرید",
                  data.totals.eligible_snapshot_models,
                ],
                ["مدل بدون لینک ایرانی", data.totals.missing_domestic_models],
              ].map(([label, count]) => (
                <div className="admin-stat" key={label}>
                  <Database size={18} aria-hidden="true" />
                  <span>{label}</span>
                  <strong dir="ltr">{n(Number(count))}</strong>
                </div>
              ))}
            </div>
            {data.maintenance && (
              <p className="admin-definition">
                نگهداری محلی{" "}
                {(
                  {
                    completed: "موفق",
                    degraded: "نیازمند بررسی",
                    overdue: "عقب‌افتاده",
                    not_run: "هنوز اجرا نشده",
                    invalid_status: "وضعیت قابل خواندن نیست",
                  } as Record<string, string>
                )[data.maintenance.status] ?? "در حال بررسی"}{" "}
                · بررسی بکاپ{" "}
                {(
                  {
                    fresh: "تازه",
                    stale: "قدیمی",
                    unknown: "نامشخص",
                  } as Record<string, string>
                )[data.maintenance.backup_status] ?? "نامشخص"}{" "}
                · این وضعیت فقط متعلق به همین میزبان است.
              </p>
            )}
            <p className="admin-definition">
              «مشاهدهٔ معتبر خرید» یعنی لینک مجازِ محصول مشخص، هویت بررسی‌شده،
              قیمت مثبت به ریال یا تومان و گزارش موجودیِ منقضی‌نشده. این عدد
              تأیید لحظه‌ای موجودی، سایز یا اصالت نیست. نداشتن لینک هم به معنی
              نبودن فروشنده در ایران نیست.
            </p>
            <div className="admin-table-panel">
              <div className="admin-table-heading">
                <h2>اولویت بازبینی فروشگاه‌ها</h2>
                <span>{n(data.totals.domestic_listings)} لینک ثبت‌شده</span>
              </div>
              {data.sources.length ? (
                <div
                  className="admin-table-scroll"
                  role="region"
                  aria-label="کیفیت دادهٔ هر فروشگاه"
                  tabIndex={0}
                >
                  <table>
                    <thead>
                      <tr>
                        {[
                          "فروشگاه",
                          "لینک‌ها",
                          "مشاهدهٔ معتبر",
                          "نیازمند تازه‌سازی",
                          "بررسی هویت / قیمت",
                          "کیفیت نامشخص",
                        ].map((label) => (
                          <th key={label} scope="col">
                            {label}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {data.sources.map((source) => (
                        <tr key={`${source.source}:${source.retailer_id}`}>
                          <td>
                            <span dir="auto">{source.retailer_name}</span>
                            <small dir="auto">{source.retailer_id}</small>
                          </td>
                          <td data-label="لینک‌ها" className="admin-number">
                            {n(source.listings)}
                          </td>
                          <td
                            data-label="مشاهدهٔ معتبر"
                            className="admin-number"
                          >
                            {n(source.eligible_snapshots)}
                          </td>
                          <td
                            data-label="نیازمند تازه‌سازی"
                            className="admin-number"
                          >
                            {n(source.refresh_snapshot)}
                          </td>
                          <td
                            data-label="بررسی هویت / قیمت"
                            className="admin-number"
                          >
                            <bdi>
                              {n(source.review_exact_identity)} /{" "}
                              {n(source.verify_price_currency)}
                            </bdi>
                            {source.unapproved_url > 0 && (
                              <small>
                                {n(source.unapproved_url)} لینک خارج از فهرست
                                مجاز
                              </small>
                            )}
                          </td>
                          <td
                            data-label="کیفیت نامشخص"
                            className="admin-number"
                          >
                            {n(source.unknown_quality)}
                            {!!source.stale_quality && (
                              <small>
                                {n(source.stale_quality)} اظهار قدیمیِ فروشنده
                              </small>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="admin-empty">
                  هنوز لینک ایرانی ثبت نشده است؛ بستهٔ منابع بررسی‌شده را از مسیر
                  واردکردن داده اضافه کنید.
                </p>
              )}
            </div>
            <p className="admin-definition">
              ابتدا منابعی نمایش داده می‌شوند که بیشتر به تازه‌سازی نیاز دارند.
              هر لینک ممکن است چند ایراد داشته باشد؛ ستون‌ها جمع‌پذیر نیستند.
              «کیفیت» گفتهٔ فروشنده است و از عکس یا قیمت تأیید نمی‌شود.
            </p>
            <div className="admin-table-panel">
              <div className="admin-table-heading">
                <h2>نقش مدل‌ها و پوشش بردارها</h2>
              </div>
              <p>
                متن فارسی و مشخصات:{" "}
                <bdi>{data.model_roles.semantic_text.model}</bdi> —{" "}
                {n(data.stored_vectors.e5_text)} بردار.
              </p>
              <p>
                ظاهر کفش و مسیر جایگزین متن:{" "}
                <bdi>{data.model_roles.appearance_and_text_fallback.model}</bdi>{" "}
                — {n(data.stored_vectors.clip_image)} تصویر و{" "}
                {n(data.stored_vectors.clip_text)} متن.
              </p>
              <p>
                برداشت و بیان:{" "}
                <bdi>{data.model_roles.intent_and_language.model}</bdi>. شرایط
                قطعی با SQL و رتبه‌بندی با قواعد برنامه انجام می‌شود.
              </p>
              <p className="admin-definition">
                این‌ها شمار بردارهای ذخیره‌شده‌اند، نه سنجش دقت یا تأیید
                تازه‌بودن عکس خارجی. این گزارش مدل پولی را فراخوانی نمی‌کند.
              </p>
            </div>
            {data.catalog_health && (
              <DatasetHealth data={data.catalog_health} />
            )}
            <div className="admin-table-panel">
              <div className="admin-table-heading">
                <h2>نمونه‌های نیازمند پیدا کردن منبع داخلی</h2>
                <span>حداکثر 30 مدل</span>
              </div>
              {data.missing_examples.length ? (
                <ul>
                  {data.missing_examples.map((product) => (
                    <li key={product.id}>
                      <Link to={`/shoes/${product.slug}#stores`} dir="auto">
                        {product.name}
                      </Link>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="admin-empty">
                  همهٔ مدل‌ها دست‌کم یک لینک ایرانی مجاز دارند؛ تازگی را جدا
                  بررسی کنید.
                </p>
              )}
            </div>
            <p className="admin-definition">
              زمان گزارش:{" "}
              <bdi>
                {new Intl.DateTimeFormat("en-GB", {
                  dateStyle: "medium",
                  timeStyle: "short",
                  timeZone: "Asia/Tehran",
                }).format(new Date(data.generated_at))}
              </bdi>{" "}
              — به وقت ایران. <bdi>{data.version}</bdi>
            </p>
          </>
        )
      )}
    </section>
  );
}
