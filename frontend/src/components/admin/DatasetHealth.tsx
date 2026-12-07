import { Link } from "react-router-dom";
import { formatNumber as n } from "../../lib/format";

export type CatalogHealth = {
  models: number;
  measurements: {
    key: string;
    label: string;
    unit: string;
    valid: number;
    invalid: number;
    missing: number;
  }[];
  categories: {
    category: string;
    label: string;
    models: number;
    domestic_links: number;
    eligible_snapshots: number;
    weight: number;
    drop: number;
  }[];
  research_queue: { id: number; name: string; slug: string; action: string }[];
  research_queue_total: number;
};
export function DatasetHealth({ data }: { data: CatalogHealth }) {
  return (
    <section
      className="admin-table-panel"
      aria-labelledby="catalog-health-heading"
    >
      <div className="admin-table-heading">
        <h2 id="catalog-health-heading">
          کامل‌بودن مشخصات و برنامهٔ تکمیل داده
        </h2>
        <span>{n(data.models)} مدل</span>
      </div>
      <p>
        مخرج هر ردیف، همهٔ مدل‌های کاتالوگ است. «قابل استناد» یعنی مقدار با واحد
        و منشأ معتبر؛ وزن و دراپ باید با مشخصات اصلی هم سازگار باشند. دادهٔ
        ناشناخته با صفر جایگزین نمی‌شود.
      </p>
      <div
        className="admin-table-scroll"
        role="region"
        aria-label="پوشش مشخصات کاتالوگ"
        tabIndex={0}
      >
        <table>
          <thead>
            <tr>
              {["مشخصه", "قابل استناد", "نیازمند بازبینی", "ثبت نشده"].map(
                (s) => (
                  <th key={s} scope="col">
                    {s}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {data.measurements.map((m) => (
              <tr key={m.key}>
                <th scope="row">
                  {m.label} <bdi>({m.unit})</bdi>
                </th>
                <td>{n(m.valid)}</td>
                <td>{n(m.invalid)}</td>
                <td>{n(m.missing)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="admin-definition">
        دو مقیاس Asker C و Shore A مستقل‌اند. ردیفِ نیازمند بازبینی ممکن است
        واحد، منشأ یا سازگاری تأییدنشده داشته باشد؛ این گزارش داده را تغییر
        نمی‌دهد.
      </p>
      <details>
        <summary>پوشش هر دسته‌بندی</summary>
        <div
          className="admin-table-scroll"
          role="region"
          aria-label="پوشش هر دسته"
          tabIndex={0}
        >
          <table>
            <thead>
              <tr>
                {[
                  "دسته",
                  "مدل‌ها",
                  "لینک ایرانی",
                  "مشاهدهٔ معتبر",
                  "وزن",
                  "دراپ",
                ].map((s) => (
                  <th key={s} scope="col">
                    {s}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.categories.map((c) => (
                <tr key={c.category}>
                  <th scope="row">{c.label}</th>
                  <td>{n(c.models)}</td>
                  <td>{n(c.domestic_links)}</td>
                  <td>{n(c.eligible_snapshots)}</td>
                  <td>{n(c.weight)}</td>
                  <td>{n(c.drop)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="admin-definition">
          دسته‌ها هم‌پوشانی دارند؛ تعداد ردیف‌ها را با هم جمع نکنید.
        </p>
      </details>
      <details>
        <summary>
          اقدام بعدی برای تکمیل منابع · {n(data.research_queue_total)} مدل
        </summary>
        <p>
          ابتدا لینک‌های فعلی نیازمند بررسی، سپس مدل‌های بدون منبع داخلی؛ در هر
          گروه بر اساس امتیاز ثبت‌شدهٔ کاتالوگ. این اولویت‌بندی، حدس موجودی یا
          قیمت نیست. حداکثر 20 مورد نمایش داده می‌شود.
        </p>
        <ul>
          {data.research_queue.map((p) => (
            <li key={p.id}>
              <Link to={`/shoes/${p.slug}#stores`} dir="auto">
                {p.name}
              </Link>{" "}
              —{" "}
              {p.action === "refresh_domestic_snapshot"
                ? "بررسی دوبارهٔ فروشگاه فعلی"
                : "پیدا کردن منبع داخلی"}
            </li>
          ))}
        </ul>
      </details>
    </section>
  );
}
