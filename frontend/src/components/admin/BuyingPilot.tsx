import { useQuery } from "@tanstack/react-query";
import { adminApi } from "../../lib/admin";
import { formatNumber as n } from "../../lib/format";

export type Pilot = {
  title: string;
  models: number;
  fresh_models: number;
  target_fresh_ratio: number;
  target_fresh_retailers: number;
  sufficient_retailer_models: number;
  price_sample_models: number;
  economical_price_ceiling_toman: number | null;
  rows: {
    shoe_id: number;
    name: string | null;
    fresh_retailers: number;
    minimum_toman: number | null;
    verified_size_listings: number;
    action: string;
  }[];
};
type Funnel = {
  helpful_rate: number | null;
  feedback_sample: number;
  feedback: Record<string, number>;
  channels: {
    kind: string;
    final_responses: number;
    buyable_responses: number;
    buyable_response_rate: number | null;
    empty_responses: number;
    events: number;
    fresh_offer_clicks: number;
    p50_ms: number;
    p95_ms: number;
  }[];
};
export function BuyingPilot({ pilot }: { pilot: Pilot }) {
  const metrics = useQuery({
    queryKey: ["admin", "product-funnel"],
    queryFn: ({ signal }) => adminApi<Funnel>("/analytics/product", { signal }),
    retry: false,
    staleTime: 30000,
  });
  return (
    <section
      className="admin-table-panel buying-pilot"
      aria-labelledby="pilot-title"
    >
      <h2 id="pilot-title">{pilot.title}</h2>
      <p className="admin-definition">
        فرضیهٔ اولیهٔ بازار هدف؛ هنوز با تقاضای واقعی و مصاحبه اعتبارسنجی نشده
        است. اقتصادی‌بودن از روی نام برند نتیجه‌گیری نمی‌شود.
      </p>
      <p>
        پوشش قیمت و موجودی تازه{" "}
        <bdi dir="ltr">
          {n(pilot.fresh_models)} / {n(pilot.models)}
        </bdi>{" "}
        · هدف {n(pilot.target_fresh_ratio * 100)} درصد · پوشش حداقل{" "}
        {n(pilot.target_fresh_retailers)} فروشنده{" "}
        {n(pilot.sufficient_retailer_models)} مدل
      </p>
      <p>
        نمونهٔ قیمت تازه {n(pilot.price_sample_models)} مدل ·{" "}
        {pilot.economical_price_ceiling_toman == null
          ? "دادهٔ کافی برای تعیین بازهٔ اقتصادی نداریم"
          : `سقف یک‌سوم ارزان‌تر همین نمونه ${n(pilot.economical_price_ceiling_toman)} تومان؛ نمایندهٔ کل بازار نیست`}
      </p>
      <details>
        <summary>صف تکمیل 30 مدل پایلوت</summary>
        <div className="admin-table-scroll">
          <table>
            <thead>
              <tr>
                <th>مدل</th>
                <th>فروشندهٔ تازه</th>
                <th>کمترین قیمت مشاهده‌شده</th>
                <th>دارای سایز موجود</th>
                <th>اقدام بعدی</th>
              </tr>
            </thead>
            <tbody>
              {pilot.rows.map((r) => (
                <tr key={r.shoe_id}>
                  <td dir="auto">{r.name ?? "هویت نیازمند بررسی"}</td>
                  <td>{n(r.fresh_retailers)}</td>
                  <td>
                    {r.minimum_toman == null
                      ? "نامشخص"
                      : `${n(r.minimum_toman)} تومان`}
                  </td>
                  <td>{n(r.verified_size_listings)}</td>
                  <td>
                    {
                      (
                        {
                          review_identity: "بررسی هویت",
                          find_source: "یافتن فروشگاه",
                          refresh_source: "تازه‌سازی",
                          add_retailers: "افزودن فروشنده",
                          maintain: "نگهداری",
                        } as Record<string, string>
                      )[r.action]
                    }
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
      <h3>مسیر تصمیم تا خرید · 30 روز اخیر</h3>
      <p className="admin-definition">
        وجود گزینهٔ خرید تازه با مناسب‌بودن انسانی یا خرید نهایی متفاوت است.
        رضایت و فروش تأییدشده هنوز اندازه‌گیری نمی‌شوند.
      </p>
      {metrics.data && (
        <p>
          بازخورد داوطلبانه {n(metrics.data.feedback_sample)} رأی · مفیدبودن{" "}
          {metrics.data.helpful_rate == null
            ? "نامشخص"
            : `${n(Math.round(metrics.data.helpful_rate * 100))} درصد`}{" "}
          · این نمونه نمایندهٔ همهٔ کاربران نیست. گزارش قیمت اشتباه{" "}
          {n(metrics.data.feedback.price_wrong ?? 0)} · ناموجودی{" "}
          {n(metrics.data.feedback.out_of_stock ?? 0)} · کالای متفاوت{" "}
          {n(metrics.data.feedback.wrong_product ?? 0)}
        </p>
      )}
      {metrics.isError ? (
        <p role="alert">دریافت آمار محصول موفق نبود.</p>
      ) : metrics.isPending ? (
        <p role="status">در حال دریافت آمار…</p>
      ) : !metrics.data.channels.length ? (
        <p>هنوز رویداد واقعی قابل گزارش نداریم.</p>
      ) : (
        metrics.data.channels.map((c) => (
          <p key={c.kind}>
            {
              (
                {
                  search: "جست‌وجو",
                  advisor: "مشاور",
                  click: "کلیک فروشگاه",
                } as Record<string, string>
              )[c.kind]
            }{" "}
            · پاسخ نهایی {n(c.final_responses)} · دارای گزینهٔ خرید تازه{" "}
            {n(c.buyable_responses)} · نرخ{" "}
            {c.buyable_response_rate == null
              ? "نامشخص"
              : `${n(Math.round(c.buyable_response_rate * 100))} درصد`}{" "}
            · بدون پیشنهاد {n(c.empty_responses)} · کلیک روی پیشنهاد تازه{" "}
            {n(c.fresh_offer_clicks)} · زمان پاسخ میانه{" "}
            {n(Math.round(c.p50_ms))} میلی‌ثانیه
          </p>
        ))
      )}
    </section>
  );
}
