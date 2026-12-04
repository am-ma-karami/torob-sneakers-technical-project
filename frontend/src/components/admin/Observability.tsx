import { useState, useEffect } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  RefreshCw,
  Play,
  ChevronLeft,
  ChevronRight,
  GitBranch,
  ShieldCheck,
} from "lucide-react";
import { adminApi, AdminError, type AdminSession } from "../../lib/admin";
import type {
  CheckRun,
  ObservabilityData,
  Trace,
  Ratio,
  Span,
} from "../../lib/observability";
import { formatNumber as n } from "../../lib/format";
import "./observability.css";
import { ObservabilityDiagnostics } from "./ObservabilityDiagnostics";
const op: Record<string, string> = {
  advisor: "گفتگو با مشاور",
  search: "پیدا کردن کفش",
  explanation: "درخواست توضیح / polling",
  evaluation: "اجرای eval",
};
const outcome: Record<string, string> = {
  ok: "نتیجه پیدا شد",
  no_matches: "بدون نتیجه",
  clarifying: "سؤال تکمیلی",
  review: "مرور نیازها",
  results: "نمایش پیشنهادها",
  processed: "پردازش شد",
  cancelled: "لغوشده",
  evaluated: "ارزیابی شد",
  server_error: "خطای سرور",
  validation_rejected: "رد اعتبارسنجی",
  blocked_sensitive_input: "رد اطلاعات حساس",
  rate_limited: "سقف پردازش",
  conflict: "تعارض شرط‌ها",
  unsupported_requirements: "نیاز غیرقابل‌بررسی",
  intent_unavailable: "برداشت ناموفق",
  manual_filter_only: "ادامه فقط با فیلتر دستی",
};
const value = (v: number | null | undefined, unit = "") =>
  v == null
    ? "—"
    : `${new Intl.NumberFormat("en-US", { maximumFractionDigits: 4 }).format(v)}${unit}`;
const costValue = (v: number | null | undefined) =>
  v == null
    ? "—"
    : new Intl.NumberFormat("en-US", { maximumFractionDigits: 10 }).format(v);
function depth(span: Span, spans: Span[]) {
  const seen = new Set([span.span_id]);
  let parent = spans.find((s) => s.span_id === span.parent_span_id);
  let count = 0;
  while (parent && !seen.has(parent.span_id) && count < 5) {
    seen.add(parent.span_id);
    count += 1;
    parent = spans.find((s) => s.span_id === parent?.parent_span_id);
  }
  return count;
}
const date = (v: string) =>
  new Date(v).toLocaleString("fa-IR-u-nu-latn", {
    timeZone: "Asia/Tehran",
    dateStyle: "short",
    timeStyle: "short",
  });
export function Observability({ session }: { session: AdminSession }) {
  const cache = useQueryClient();
  const [params, setParams] = useSearchParams();
  const [hours, setHours] = useState(24),
    [operation, setOperation] = useState(""),
    [filter, setFilter] = useState(""),
    [offset, setOffset] = useState(0),
    [versionScope, setVersionScope] = useState("current"),
    [demo, setDemo] = useState(false);
  const traceId = params.get("trace");
  const url = demo
    ? "/observability/demo"
    : `/observability?hours=${hours}&offset=${offset}&version_scope=${versionScope}&${new URLSearchParams({ ...(operation ? { operation } : {}), ...(filter ? { outcome: filter } : {}) })}`;
  const query = useQuery({
    queryKey: ["admin", "observability", url],
    queryFn: ({ signal }) => adminApi<ObservabilityData>(url, { signal }),
    retry: false,
    refetchOnWindowFocus: false,
  });
  const gold = useQuery({
    queryKey: ["admin", "observability-gold"],
    queryFn: () =>
      adminApi<{ suite: CheckRun["snapshot"]; latest: CheckRun | null }>(
        "/observability/contracts",
      ),
    retry: false,
  });
  const history = useQuery({
    queryKey: ["admin", "observability-history"],
    queryFn: () =>
      adminApi<{ items: CheckRun[] }>("/observability/evaluations"),
    retry: false,
  });
  const [selectedRun, setSelectedRun] = useState<CheckRun | null>(null);
  const launch = useMutation({
    mutationFn: () =>
      adminApi<CheckRun>("/observability/evaluations", {
        body: {},
        csrf: session.csrf_token,
      }),
    onSuccess: (r) => {
      setSelectedRun(r);
      void cache.invalidateQueries({
        queryKey: ["admin", "observability-gold"],
      });
      void cache.invalidateQueries({
        queryKey: ["admin", "observability-history"],
      });
    },
  });
  const detail = useQuery({
    queryKey: ["admin", "observability-trace", traceId],
    queryFn: ({ signal }) =>
      adminApi<{ trace: Trace; children: Trace[] }>(
        `/observability/traces/${traceId}`,
        { signal },
      ),
    enabled: !!traceId && !demo,
    retry: false,
  });
  useEffect(() => {
    if (query.error instanceof AdminError && query.error.status === 401) {
      cache.removeQueries({ queryKey: ["admin", "observability"] });
      cache.setQueryData(["admin", "session"], null);
    }
  }, [query.error, cache]);
  const data = query.data;
  const stats = data?.summary;
  const run = selectedRun ?? gold.data?.latest;
  const selected = demo
    ? data?.demo_traces?.find((r) => r.id === traceId)
    : detail.data?.trace;
  const select = (id: string | null) => {
    const next = new URLSearchParams(params);
    if (id) next.set("trace", id);
    else next.delete("trace");
    setParams(next, { replace: true });
  };
  function mode(next: boolean) {
    setDemo(next);
    setOffset(0);
    select(null);
  }
  return (
    <section className="admin-content obs-content" aria-labelledby="obs-title">
      <header className="admin-heading">
        <div>
          <span className="eyebrow">AGENT OBSERVABILITY</span>
          <h1 id="obs-title">از درخواست تا تصمیم مشاور</h1>
          <p>
            مسیر اجرا، هزینه و کیفیت را با مخرج مشخص بررسی کن؛ دسترس‌پذیری فنی
            معادل درستی پیشنهاد نیست.
          </p>
        </div>
        <button
          className="admin-refresh"
          onClick={() => void query.refetch()}
          disabled={query.isFetching}
        >
          <RefreshCw size={17} aria-hidden="true" /> تازه‌سازی
        </button>
      </header>
      <div className="obs-toolbar">
        <label>
          نسخهٔ اجرا
          <select
            aria-label="نسخهٔ اجرا"
            value={versionScope}
            disabled={demo}
            onChange={(e) => {
              setVersionScope(e.target.value);
              setOffset(0);
              select(null);
            }}
          >
            <option value="current">فقط نسخهٔ فعلی</option>
            <option value="all">تمام نسخه‌ها · آمار تجمیعی</option>
          </select>
        </label>
        <div className="obs-mode" aria-label="منبع داده">
          <button aria-pressed={!demo} onClick={() => mode(false)}>
            دادهٔ واقعی
          </button>
          <button aria-pressed={demo} onClick={() => mode(true)}>
            پیش‌نمایش با دادهٔ نمایشی
          </button>
        </div>
        <label>
          بازهٔ زمانی
          <select
            disabled={demo}
            value={hours}
            onChange={(e) => {
              setHours(Number(e.target.value));
              setOffset(0);
            }}
          >
            <option value={1}>1 ساعت</option>
            <option value={24}>24 ساعت</option>
            <option value={168}>7 روز</option>
          </select>
        </label>
      </div>
      {demo && (
        <p className="obs-notice" role="status">
          دادهٔ نمایشی و ساختگی؛ در آمار واقعی، هزینه یا eval مدل وارد نمی‌شود.
        </p>
      )}
      {!demo && data && !data.policy.enabled && (
        <p className="obs-notice">
          جمع‌آوری trace خاموش است؛ فقط داده‌های ذخیره‌شدهٔ قبلی دیده می‌شوند.
        </p>
      )}
      {query.isPending && <p role="status">در حال دریافت آمار مسیرها…</p>}
      {query.isError && (
        <p className="admin-error" role="alert">
          دریافت آمار انجام نشد. دوباره تازه‌سازی کن.
        </p>
      )}
      {data && !data.population_complete && (
        <p className="admin-error">
          این پنجره بیش از5000 trace دارد؛ برای محاسبهٔ کامل KPI، بازه یا فیلتر
          را محدود کن. امتیازی از زیرمجموعه ساخته نشده است.
        </p>
      )}
      {data && (
        <>
          {!demo && (
            <p className="obs-scope-note">
              {data.version_scope === "all"
                ? "آمار چند نسخه با هم نمایش داده می‌شود؛ برای بررسی تغییر جدید، نسخهٔ فعلی را انتخاب کن."
                : "آمار فقط مربوط به کد، مدل، پرامپت و تنظیمات در حال اجرای این سرور است؛ دادهٔ نسخه‌های قدیمی حذف نشده است."}{" "}
              <bdi>{data.current.code_hash.slice(0, 12)}</bdi>
            </p>
          )}
          <div className="obs-signal-strip">
            <span>
              <Activity size={17} aria-hidden="true" />{" "}
              {value(stats?.request_count)} درخواست اصلی
            </span>
            <span>{value(stats?.trace_count)} trace</span>
            <span>{value(stats?.cancelled_requests)} لغوشده</span>
            <span>{value(stats?.provider_admissions)} پذیرش مدل</span>
            <span>
              <bdi>{stats ? stats.requests_per_second.toFixed(6) : "—"}</bdi>{" "}
              درخواست / ثانیه
            </span>
          </div>
          <ObservabilityDiagnostics data={data} selectTrace={select} />
          <div className="obs-kpis">
            {data.definitions.map((d) => {
              const metric = stats?.[d.key as keyof typeof stats] as
                Ratio | undefined;
              const enough =
                !!metric?.denominator && metric.denominator >= (d.minimum ?? 1);
              const good =
                metric?.value != null &&
                d.target != null &&
                (d.direction === "lte"
                  ? metric.value <= d.target
                  : metric.value >= d.target);
              return (
                <article className="obs-kpi" key={d.key}>
                  <span>{d.title}</span>
                  <strong dir="ltr">{value(metric?.value, " %")}</strong>
                  <small>
                    {metric?.denominator
                      ? `${n(metric.numerator)} از ${n(metric.denominator)} نمونه`
                      : "مخرجی برای محاسبه نداریم"}
                  </small>
                  <span
                    className={`obs-badge ${enough && d.target != null ? (good ? "good" : "warn") : ""}`}
                  >
                    {!metric?.denominator
                      ? "بدون داده"
                      : d.target == null
                        ? "شاخص تشخیصی"
                        : !enough
                          ? "نمونه ناکافی برای قضاوت"
                          : good
                            ? "در محدودهٔ هدف اولیه"
                            : "خارج از هدف اولیه"}
                  </span>
                  <details>
                    <summary>تعریف و معیار</summary>
                    <p>{d.formula}</p>
                    <p>{d.note}</p>
                    {d.target != null && (
                      <p>
                        هدف مهندسی اولیه:{" "}
                        {d.direction === "lte" ? "حداکثر" : "حداقل"} {d.target}
                        %؛ حداقل {d.minimum} نمونه. این عدد استاندارد عمومی صنعت
                        یا SLA نیست.
                      </p>
                    )}
                  </details>
                </article>
              );
            })}
          </div>
          <section className="obs-panel">
            <h2>رفتار ایجنت</h2>
            <p>
              تعداد اجرای nodeهای graph در درخواست مشاور؛ درخواست بدون graph و
              polling در مخرج نیست. اجرای چند node به معنی چند ایجنت یا چند تماس
              مدل نیست.
            </p>
            <dl>
              <div>
                <dt>درخواست دارای graph</dt>
                <dd>{value(stats?.graph_steps.n)}</dd>
              </div>
              <div>
                <dt>میانگین مراحل</dt>
                <dd>{value(stats?.graph_steps.mean)}</dd>
              </div>
              <div>
                <dt>p95 تعداد مراحل</dt>
                <dd>{value(stats?.graph_steps.p95)}</dd>
              </div>
            </dl>
            <h3>نتیجهٔ مسیرهای اصلی</h3>
            <div className="obs-mode">
              {Object.entries(stats?.outcome_counts ?? {}).map(
                ([key, count]) => (
                  <span className="obs-badge" key={key}>
                    {outcome[key] ?? key}: <bdi>{count}</bdi>
                  </span>
                ),
              )}
            </div>
            <p>
              موفقیت هدف کاربر، رضایت و تناسب واقعی کفش از وضعیت HTTP یا تعداد
              مراحل استنتاج نمی‌شود؛ این موارد به eval مرجع و بازخورد مستقل نیاز
              دارند.
            </p>
          </section>
          <div className="obs-two">
            <article className="obs-panel">
              <h2>زمان پاسخ‌های موفق</h2>
              <p>
                صدک‌ها با درون‌یابی خطی؛ گروه‌ها جدا و خطاها خارج از زمان
                موفق‌اند. حداقل30 نمونه برای قضاوت هدف اولیهٔ p95 ≤ 10000 ms.
              </p>
              <div className="obs-table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>مسیر</th>
                      <th>نمونه</th>
                      <th>p50</th>
                      <th>p95</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(stats?.latency ?? {}).map(([k, v]) => (
                      <tr key={k}>
                        <td>
                          {op[k] ?? k}
                          <small>
                            {v.n < 30
                              ? "نمونهٔ کم؛ نتیجه‌گیری نکن"
                              : "هدف اولیه؛ بر اساس ترافیک واقعی بازبینی شود"}
                          </small>
                        </td>
                        <td>{v.n}</td>
                        <td>
                          <bdi>{value(v.p50_ms, " ms")}</bdi>
                        </td>
                        <td>
                          <bdi>{value(v.p95_ms, " ms")}</bdi>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <small>
                مسیر توضیح شامل polling است؛ برای زمان واقعی تولید، span مربوط
                به rag_answer را در جزئیات trace ببین. زمان اولین توکن
                اندازه‌گیری نمی‌شود.
              </small>
            </article>
            <article className="obs-panel">
              <h2>توکن و هزینه</h2>
              <strong className="obs-cost" dir="ltr">
                {costValue(data.cost?.amount)} {data.cost?.currency ?? ""}
              </strong>
              <p>
                {data.cost?.status === "no_provider_calls"
                  ? "در این پنجره هیچ پذیرش مدل ثبت نشده است."
                  : "برآورد تعرفه‌ای؛ برداشت تأییدشدهٔ کیف پول نیست. مقدار نامعلوم صفر فرض نشده است."}
              </p>
              <dl>
                <div>
                  <dt>توکن ورودی</dt>
                  <dd>{value(stats?.input_tokens)}</dd>
                </div>
                <div>
                  <dt>توکن خروجی</dt>
                  <dd>{value(stats?.output_tokens)}</dd>
                </div>
                <div>
                  <dt>فراخوانی با هزینهٔ نامعلوم</dt>
                  <dd>{value(data.cost?.unknown_calls)}</dd>
                </div>
                <div>
                  <dt>فرض ورودی بدون cache</dt>
                  <dd>{value(data.cost?.uncached_assumption_calls)}</dd>
                </div>
              </dl>
              {data.cost?.observed_at && (
                <p>
                  زمان تعرفه: <bdi>{date(data.cost.observed_at)}</bdi>
                  {data.cost.source && (
                    <>
                      {" "}
                      ·{" "}
                      <a
                        href={data.cost.source}
                        target="_blank"
                        rel="noreferrer"
                      >
                        منبع تعرفه
                      </a>
                    </>
                  )}
                </p>
              )}
            </article>
          </div>
          <div className="obs-two">
            <article className="obs-panel">
              <h2>کیفیت نسخهٔ مدل</h2>
              <p>کیفیت از eval می‌آید، نه از HTTP200 یا سالم‌بودن trace.</p>
              {["live", "contract"].map((k) => {
                const q = data.quality[k];
                return (
                  <div className="obs-quality" key={k}>
                    <span>
                      {k === "live"
                        ? "ارزیابی با مدل واقعی"
                        : "قراردادهای بدون مدل"}
                    </span>
                    <strong>
                      {q?.current_version
                        ? value(q.score, " / 100")
                        : "برای این نسخه تأیید نشده"}
                    </strong>
                    {q && (
                      <small>
                        آخرین اجرا: {value(q.score)} · {q.gate} · {q.completed}/
                        {q.total} ·{" "}
                        {q.current_version
                          ? "نسخهٔ فعلی"
                          : "نسخهٔ متفاوت؛ نمرهٔ فعلی نیست"}
                      </small>
                    )}
                  </div>
                );
              })}
              <Link to="/admin?section=evals">
                اجرای eval مدل با سقف مشخص و دیدن ورودی/جواب مرجع
              </Link>
            </article>
            <article className="obs-panel">
              <h2>سلامت ثبت داده و حریم خصوصی</h2>
              <p>
                <ShieldCheck size={17} aria-hidden="true" /> متن خام، کوکی و
                شناسهٔ بازدیدکننده ثبت نمی‌شود. دورهٔ نگهداری:{" "}
                {data.policy.retention_days} روز.
              </p>
              <dl>
                <div>
                  <dt>تلاش ذخیره</dt>
                  <dd>{data.persistence.attempted}</dd>
                </div>
                <div>
                  <dt>ذخیره‌شده</dt>
                  <dd>{data.persistence.stored}</dd>
                </div>
                <div>
                  <dt>خطای ذخیره</dt>
                  <dd>{data.persistence.failed}</dd>
                </div>
              </dl>
              <small>
                شمارنده‌های ذخیره مربوط به همین فرایند از زمان راه‌اندازی‌اند؛
                پوشش کل سرویس یا همهٔ workerها نیستند. خطای telemetry پاسخ کاربر
                را خراب نمی‌کند.
              </small>
              <details>
                <summary>نسخهٔ کد و پرامپت</summary>
                <code>{data.current.code_hash}</code>
                <code>{data.current.prompt_hash}</code>
                <p>
                  مدل: <bdi>{data.current.model}</bdi>
                </p>
              </details>
            </article>
          </div>
          <section className="obs-panel" aria-labelledby="obs-traces-title">
            <div className="obs-section-head">
              <h2 id="obs-traces-title">مسیر درخواست‌ها</h2>
              <div className="obs-filters">
                <label>
                  نوع مسیر
                  <select
                    value={operation}
                    disabled={demo}
                    onChange={(e) => {
                      setOperation(e.target.value);
                      setOffset(0);
                    }}
                  >
                    <option value="">همه</option>
                    {Object.entries(op)
                      .filter(([k]) => k !== "evaluation")
                      .map(([k, v]) => (
                        <option key={k} value={k}>
                          {v}
                        </option>
                      ))}
                  </select>
                </label>
                <label>
                  نتیجه
                  <select
                    value={filter}
                    disabled={demo}
                    onChange={(e) => {
                      setFilter(e.target.value);
                      setOffset(0);
                    }}
                  >
                    <option value="">همه</option>
                    {Object.entries(outcome).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            </div>
            {!data.items.length ? (
              <p className="obs-empty">
                هنوز traceای در این بازه ثبت نشده. یک درخواست در مشاور یا
                جست‌وجو بفرست، سپس تازه‌سازی کن؛ پیش‌نمایش هم بدون API مدل در
                دسترس است.
              </p>
            ) : (
              <div className="obs-table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>زمان / شناسه</th>
                      <th>مسیر</th>
                      <th>نتیجه</th>
                      <th>زمان کل</th>
                      <th>بررسی</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.items.map((r) => (
                      <tr key={r.id}>
                        <td>
                          <bdi>{date(r.started_at)}</bdi>
                          <code>{r.id.slice(0, 12)}</code>
                        </td>
                        <td>{op[r.operation] ?? r.operation}</td>
                        <td>
                          {outcome[r.outcome] ?? r.outcome}
                          <small>
                            {r.http_status
                              ? `HTTP ${r.http_status}`
                              : "پاسخ HTTP ارسال نشده"}
                          </small>
                        </td>
                        <td>
                          <bdi>{value(r.elapsed_ms, " ms")}</bdi>
                        </td>
                        <td>
                          <button
                            className="obs-trace-open"
                            onClick={() => select(r.id)}
                            aria-label={`جزئیات مسیر ${r.id.slice(0, 12)}`}
                          >
                            جزئیات مسیر{" "}
                            <GitBranch size={16} aria-hidden="true" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <div className="obs-pagination">
              <span>
                {data.total} مسیر · صفحه {Math.floor(offset / 20) + 1}
              </span>
              <button
                disabled={offset === 0 || demo}
                onClick={() => setOffset(Math.max(0, offset - 20))}
              >
                <ChevronRight size={17} aria-hidden="true" /> قبلی
              </button>
              <button
                disabled={offset + 20 >= data.total || demo}
                onClick={() => setOffset(offset + 20)}
              >
                بعدی <ChevronLeft size={17} aria-hidden="true" />
              </button>
            </div>
          </section>
        </>
      )}
      {traceId && (
        <section
          className="obs-panel obs-detail"
          aria-labelledby="obs-detail-title"
        >
          <div className="obs-section-head">
            <h2 id="obs-detail-title">جزئیات مسیر</h2>
            <button className="finder-text-action" onClick={() => select(null)}>
              بستن جزئیات
            </button>
          </div>
          {!demo && detail.isPending && (
            <p role="status">در حال دریافت مسیر…</p>
          )}
          {!demo && detail.isError && (
            <p role="alert">مسیر در دسترس نیست یا دورهٔ نگهداری آن تمام شده.</p>
          )}
          {selected && (
            <>
              <code>{selected.id}</code>
              <p>
                نسخهٔ این مسیر:{" "}
                <bdi>{selected.provenance.code_hash.slice(0, 12)}</bdi> · مدل:{" "}
                <bdi>{selected.provenance.model}</bdi>
              </p>
              <p>
                {op[selected.operation]} ·{" "}
                {outcome[selected.outcome] ?? selected.outcome} ·{" "}
                {selected.source === "demo"
                  ? "دادهٔ نمایشی"
                  : selected.source === "evaluation"
                    ? "eval؛ خارج از آمار ترافیک عمومی"
                    : "ترافیک عمومی"}
              </p>
              {selected.parent_trace_id && (
                <p>
                  مرتبط با درخواست اصلی:{" "}
                  <button onClick={() => select(selected.parent_trace_id)}>
                    <bdi>{selected.parent_trace_id.slice(0, 12)}</bdi>
                  </button>
                </p>
              )}
              <ol className="obs-waterfall">
                {selected.spans?.map((s) => (
                  <li
                    key={s.span_id}
                    className={s.status === "error" ? "error" : ""}
                    style={{
                      paddingInlineStart:
                        12 + depth(s, selected.spans ?? []) * 16,
                    }}
                  >
                    <div>
                      <code>{s.name}</code>
                      <span>
                        {s.status === "error"
                          ? `خطا: ${s.error_category}`
                          : s.status === "cancelled"
                            ? "لغوشده"
                            : s.status === "running"
                              ? "اتمام ثبت نشده"
                              : "پایان موفق"}
                      </span>
                      <bdi>{value(s.elapsed_ms, " ms")}</bdi>
                    </div>
                    <div className="obs-time-track">
                      <span
                        style={{
                          marginInlineStart: `${Math.min(95, (100 * s.offset_ms) / Math.max(1, selected.elapsed_ms))}%`,
                          width: `${Math.max(1, Math.min(100, (100 * s.elapsed_ms) / Math.max(1, selected.elapsed_ms)))}%`,
                        }}
                      />
                    </div>
                  </li>
                ))}
              </ol>
              <details>
                <summary>رویدادها و اطلاعات تصمیم مجاز</summary>
                <pre dir="ltr">{JSON.stringify(selected.records, null, 2)}</pre>
              </details>
              {detail.data?.children?.map((c) => (
                <button key={c.id} onClick={() => select(c.id)}>
                  توضیح مرتبط · <bdi>{c.id.slice(0, 12)}</bdi>
                </button>
              ))}
            </>
          )}
        </section>
      )}
      <section className="obs-panel" aria-labelledby="obs-gold-title">
        <div className="obs-section-head">
          <div>
            <h2 id="obs-gold-title">آزمون صحت معیارها با جواب مرجع دستی</h2>
            <p>
              این نمره صحت محاسبهٔ observability است؛ دقت مدل یا تضمین کیفیت
              پیشنهاد نیست. داور قطعی است و هیچ فراخوانی مدل ندارد.
            </p>
          </div>
          <button
            className="button"
            disabled={launch.isPending || !gold.data}
            onClick={() => launch.mutate()}
          >
            <Play size={16} aria-hidden="true" />
            {launch.isPending ? "در حال بررسی…" : "اجرای قراردادهای معیارها"}
          </button>
        </div>
        {gold.isError && <p role="alert">مجموعهٔ مرجع دریافت نشد.</p>}
        {launch.isError && (
          <p className="admin-error" role="alert">
            اجرای آزمون انجام نشد؛ دوباره تلاش کن.
          </p>
        )}
        {run && (
          <div className="obs-contract-score" role="status">
            <strong dir="ltr">{run.summary.score} / 100</strong>
            <span>
              {run.summary.passed} از {run.summary.total} · {run.summary.gate} ·{" "}
              {run.summary.calls} فراخوانی مدل
            </span>
            <span>
              {run.current
                ? "همین نسخهٔ کد و gold"
                : "اجرای تاریخی؛ برای این نسخه دوباره تست کن"}
            </span>
          </div>
        )}
        <p className="fine-print">
          ورودی و انتظارها پیش از اجرا دستی نوشته شده‌اند. بازبینی مهندسی با
          تأیید مستقل انسانی فرق دارد؛ تأیید انسانی این مجموعه هنوز انجام نشده
          است.
        </p>
        {(run?.snapshot.cases ?? gold.data?.suite.cases)?.map((c) => {
          const r = run?.results.find((x) => x.id === c.id);
          return (
            <details className="obs-gold-case" key={c.id}>
              <summary>
                <span>{c.title}</span>
                <span>{r ? (r.passed ? "قبول" : "رد") : "اجرا نشده"}</span>
              </summary>
              <p>{c.rationale}</p>
              <div className="obs-gold-pair">
                <div>
                  <h3>ورودی ثابت</h3>
                  <pre dir="ltr">{JSON.stringify(c.input, null, 2)}</pre>
                </div>
                <div>
                  <h3>خروجی مورد انتظار · دستی</h3>
                  <pre dir="ltr">{JSON.stringify(c.expected, null, 2)}</pre>
                </div>
              </div>
              {r && (
                <details>
                  <summary>خروجی واقعی و نتیجهٔ داوری</summary>
                  <pre dir="ltr">
                    {JSON.stringify(
                      { checks: r.checks, actual: r.actual },
                      null,
                      2,
                    )}
                  </pre>
                </details>
              )}
            </details>
          );
        })}
        {!!history.data?.items.length && (
          <details>
            <summary>تاریخچهٔ آزمون‌ها · بدون بازنویسی نتایج</summary>
            {history.data.items.map((r) => (
              <button
                className="obs-history"
                key={r.id}
                onClick={() => setSelectedRun(r)}
              >
                {date(r.created_at)} · {r.summary.passed}/{r.summary.total} ·{" "}
                {r.summary.gate}
              </button>
            ))}
          </details>
        )}
      </section>
      <footer className="obs-panel">
        <p>
          مبنای تعریف معیارها: چهار سیگنال پایش SRE و تفکیک SLI از هدف SLO.
          حدهای عددی این پنل سیاست اولیهٔ پروژه‌اند و استاندارد عمومی دقت مدل
          نیستند.
        </p>
        <p>
          <a
            href="https://sre.google/sre-book/monitoring-distributed-systems/"
            target="_blank"
            rel="noreferrer"
          >
            Google SRE: پایش سرویس
          </a>
          {" · "}
          <a
            href="https://sre.google/workbook/implementing-slos/"
            target="_blank"
            rel="noreferrer"
          >
            تعریف SLI و SLO
          </a>
        </p>
        <p>
          traceها فعلاً در PostgreSQL همین پروژه ذخیره می‌شوند. صادرکنندهٔ
          OpenTelemetry یا سرویس خارجی فعال نشده است؛ متن خام گفتگو و استدلال
          خصوصی مدل ثبت نمی‌شود.
        </p>
      </footer>
    </section>
  );
}
