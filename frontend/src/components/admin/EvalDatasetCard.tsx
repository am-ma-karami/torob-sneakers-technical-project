import { formatNumber as n } from "../../lib/format";
import type { SuiteAudit } from "../../lib/evaluations";
export function EvalDatasetCard({ audit }: { audit: SuiteAudit }) {
  return (
    <section
      className="eval-method panel eval-dataset-card"
      aria-labelledby="eval-dataset-heading"
    >
      <h2 id="eval-dataset-heading">شناسنامهٔ دیتاست ارزیابی</h2>
      <p>
        {n(audit.cases)} نمونه در {n(audit.families)} خانواده؛{" "}
        {n(audit.rubric_criteria)} معیار صریح و{" "}
        {n(audit.normalized_outcome_cases)} تست نتیجهٔ اصلاح‌شدهٔ اعتبارسنج.
      </p>
      <p>
        مرجع‌ها از پیش نوشته شده‌اند؛ از پاسخ همان مدل ساخته نمی‌شوند. داوری
        قطعی هم خروجی مدل واقعی را بررسی می‌کند. «قبول شدن ورودی» به‌تنهایی کافی
        نیست؛ شرط‌ها، ترجیح‌ها و عبارت‌های پشتیبانی‌نشدهٔ باقی‌مانده هم باید با
        مرجع برابر باشند.
      </p>
      <p className="admin-definition">
        بازبینی مستقل انسانی: {n(audit.independent_human_reviewed)} · نیازمند
        بازبینی: {n(audit.human_review_pending)}. پوشش ساختاری، دقت مدل یا رضایت
        خریدار نیست. برای رتبه‌بندی سلیقه‌ای و ظاهر، کالیبراسیون انسانی هنوز
        لازم است.
      </p>
      <details>
        <summary>نمونهٔ ورودی، خروجی مورد انتظار و معیارها</summary>
        {audit.examples.map((c) => (
          <details key={c.id}>
            <summary>{c.title}</summary>
            <pre dir="ltr">
              {JSON.stringify(
                { input: c.input, expected: c.expected, criteria: c.criteria },
                null,
                2,
              )}
            </pre>
          </details>
        ))}
      </details>
    </section>
  );
}
