import type { ObservabilityData } from "../../lib/observability";

const number = (value: number | null) =>
  value == null
    ? "—"
    : new Intl.NumberFormat("en-US", { maximumFractionDigits: 3 }).format(
        value,
      );
const states = {
  breach: "خارج از هدف اولیه",
  ok: "در محدودهٔ هدف اولیه",
  insufficient_data: "نمونهٔ ناکافی",
  unavailable: "پنجرهٔ ناقص یا ناموجود",
};
export function ObservabilityDiagnostics({
  data,
  selectTrace,
}: {
  data: ObservabilityData;
  selectTrace: (id: string) => void;
}) {
  const alert = data.alerts;
  const checks = Object.values(alert?.checks ?? {});
  const active = checks.filter((c) => c.status === "breach");
  const stages = Object.entries(data.summary?.stages ?? {}).sort(
    ([, a], [, b]) => b.errors - a.errors || (b.p95_ms ?? 0) - (a.p95_ms ?? 0),
  );
  return (
    <>
      {alert && (
        <section
          className="obs-panel obs-assessment"
          aria-labelledby="obs-assessment-title"
        >
          <div className="obs-section-head">
            <div>
              <span className="eyebrow">POLICY CHECK</span>
              <h2 id="obs-assessment-title">
                الان چه چیزی نیاز به بررسی دارد؟
              </h2>
            </div>
            <span
              className={`obs-badge ${alert.overall === "attention" ? "warn" : alert.overall === "ok" ? "good" : ""}`}
            >
              {alert.overall === "attention"
                ? `${alert.active_count} مورد نیازمند بررسی`
                : alert.overall === "ok"
                  ? "در محدودهٔ هدف‌های اولیه"
                  : "داده برای قضاوت کامل کافی نیست"}
            </span>
          </div>
          <p>
            هشدارهای داخل همین پنل، بر اساس سیاست اولیهٔ پروژه‌اند؛ اعلان بیرونی
            ارسال نمی‌شود. کمبود داده به معنی سالم بودن نیست. نسبت‌ها با
            شمارنده‌های خام مقایسه می‌شوند، نه درصد گرد‌شده.
          </p>
          {active.map((c) => (
            <article className="obs-incident" key={c.key}>
              <h3>{c.title}</h3>
              <span>
                {states[c.status]} · مقدار{" "}
                <bdi>
                  {number(c.value)}{" "}
                  {c.key.startsWith("latency_")
                    ? "ms"
                    : c.key === "persistence"
                      ? "خطا"
                      : "%"}
                </bdi>{" "}
                · هدف{" "}
                <bdi>
                  {c.direction === "lte" ? "≤" : "≥"} {c.threshold}
                </bdi>
              </span>
              <p>
                {c.numerator != null ? (
                  <>
                    <bdi>
                      {c.numerator} / {c.denominator}
                    </bdi>{" "}
                    ·{" "}
                  </>
                ) : (
                  <>
                    تعداد زمان‌های موفق: <bdi>{c.denominator}</bdi> ·{" "}
                  </>
                )}
                {c.scope === "current_process_since_restart"
                  ? "همین فرایند از زمان راه‌اندازی، مستقل از فیلتر پنجره"
                  : "پنجره و فیلتر انتخاب‌شده"}
              </p>
              <p>{c.action}</p>
            </article>
          ))}
          <details>
            <summary>
              نتیجهٔ همهٔ بررسی‌ها · {checks.length} بررسی ·{" "}
              {alert.uncertain_count} مورد نامشخص
            </summary>
            <div className="obs-assessment-list">
              {checks.map((c) => (
                <div key={c.key}>
                  <strong>{c.title}</strong>
                  <span>{states[c.status]}</span>
                  <small>
                    نمونه: {c.denominator} · حداقل: {c.minimum} · آستانه:{" "}
                    <bdi>
                      {c.direction === "lte" ? "≤" : "≥"} {c.threshold}
                    </bdi>
                  </small>
                  <small>
                    {c.scope === "current_process_since_restart"
                      ? "فرایند فعلی؛ پوشش همهٔ workerها نیست"
                      : c.scope ===
                          "successful_http_operation_including_cached_polls"
                        ? "توضیح شامل polling؛ زمان تولید واقعی نیست"
                        : "فقط جمعیت تعریف‌شدهٔ همین معیار"}
                  </small>
                </div>
              ))}
            </div>
          </details>
        </section>
      )}
      <section className="obs-panel" aria-labelledby="obs-stage-title">
        <h2 id="obs-stage-title">کندی و خطا در کدام مرحله دیده می‌شود؟</h2>
        <p>
          هر سطر اجرای همان stage است؛ زمان والد و فرزند جمع نمی‌شود. صدک‌ها
          شامل پایان موفق، خطا و لغو هستند؛ span ناتمام زمان نهایی ندارد. این
          جدول محل مشاهدهٔ خطاست، نه اثبات علت اصلی.
        </p>
        {!stages.length ? (
          <p>
            هنوز stageای در این پنجره ثبت نشده؛ یک جست‌وجو انجام بده و آمار را
            تازه‌سازی کن.
          </p>
        ) : (
          <div className="obs-table-wrap">
            <table className="obs-stage-table">
              <thead>
                <tr>
                  <th>مرحله</th>
                  <th>اجرا / خطا</th>
                  <th>لغو / ناتمام</th>
                  <th>p50 / p95</th>
                  <th>شواهد</th>
                </tr>
              </thead>
              <tbody>
                {stages.map(([name, s]) => (
                  <tr key={name}>
                    <td>
                      <code>{name}</code>
                      {Object.entries(s.error_categories).map(
                        ([error, count]) => (
                          <small key={error}>
                            <bdi>
                              {error}: {count}
                            </bdi>
                          </small>
                        ),
                      )}
                    </td>
                    <td>
                      <bdi>
                        {s.count} / {s.errors}
                      </bdi>
                      <small>{s.ok} پایان موفق</small>
                    </td>
                    <td>
                      <bdi>
                        {s.cancelled} / {s.unfinished}
                      </bdi>
                    </td>
                    <td>
                      <bdi>
                        {number(s.p50_ms)} / {number(s.p95_ms)} ms
                      </bdi>
                      <small>
                        {s.timed} زمان ثبت‌شده{s.timed < 30 ? "؛ نمونهٔ کم" : ""}
                      </small>
                    </td>
                    <td>
                      <button
                        className="obs-trace-open"
                        disabled={!s.example_trace_id}
                        onClick={() =>
                          s.example_trace_id && selectTrace(s.example_trace_id)
                        }
                        aria-label={`trace نمونهٔ ${name}`}
                      >
                        بازکردن trace نمونه
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
