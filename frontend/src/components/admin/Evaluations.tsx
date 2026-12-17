import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  FlaskConical,
  Play,
  RefreshCw,
  Square,
  CheckCircle2,
  AlertTriangle,
} from "lucide-react";
import { AdminError, adminApi, type AdminSession } from "../../lib/admin";
import { formatNumber } from "../../lib/format";
import type {
  EvalCase,
  EvalDetail,
  EvalResult,
  EvalRun,
  EvalSuite,
} from "../../lib/evaluations";
import "./evaluations.css";
import { EvalDatasetCard } from "./EvalDatasetCard";

const active = (run?: EvalRun) =>
  run && ["queued", "running"].includes(run.status);
const names: Record<string, string> = {
  queued: "در صف",
  running: "در حال اجرا",
  completed: "پایان‌یافته",
  failed: "خطای اجرا",
  interrupted: "قطع‌شده",
  cancelled: "لغوشده",
  pass: "پاس",
  fail: "ناموفق",
  error: "خطا",
  skipped: "اجرانشده",
  incomplete: "ناقص",
  intent: "استخراج نیاز",
  intent_guard: "اعتبارسنجی نیاز",
  merge: "حفظ محدودیت‌ها",
  reference: "ارجاع به کفش",
  route: "مسیریابی گفتگو",
  grounding: "پاسخ مدل و شواهد",
  grounding_guard: "حفاظت از شواهد",
  retrieval: "بازیابی",
  conversation: "گفتگوی چندمرحله‌ای",
  fault: "خطاهای عمدی",
  pipeline: "مسیر کامل پیشنهاد",
  source: "اعتبار شواهد فروشگاه ایرانی",
  guidance: "سقف سؤال و رفتار مشاور",
  price_context: "مقایسهٔ آماری قیمت",
  quality_evidence: "شواهد کیفیت هر درگاه",
  quality_hypothesis: "امتناع AI از تشخیص کیفیت با قیمت",
  all: "همهٔ مراحل",
  rag: "پاسخ مستند و ایمنی RAG",
};
const reasons: Record<string, string> = {
  score_version: "فرمول امتیاز تغییر کرده؛ مبنای جدید لازم است.",
  reference_snapshot: "خروجی مرجع منجمدِ دو اجرا یکسان نیست.",
  no_compatible_baseline: "هنوز اجرای مبنای سازگاری نداریم.",
  mode: "نوع اجرای دو ارزیابی متفاوت است.",
  suite_hash: "دیتاست عوض شده است.",
  evaluator_hash: "معیار یا کد ارزیابی عوض شده است.",
  corpus_hash: "کاتالوگ یا بردارها تغییر کرده‌اند.",
  repetitions: "تعداد تکرار یکسان نیست.",
  case_selection: "نمونه‌های انتخاب‌شده متفاوت‌اند.",
  baseline_incomplete: "اجرای مبنا کامل نیست.",
  current_incomplete: "اجرای فعلی کامل نیست.",
};
const percent = (n?: number | null) =>
  n == null ? "—" : `${formatNumber(n * 100)}%`;
const date = (s: string) =>
  new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Tehran",
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(s));

export function Evaluations({ session }: { session: AdminSession }) {
  const cache = useQueryClient();
  const [mode, setMode] = useState<"contract" | "live">("live");
  const [profile, setProfile] = useState("regression");
  const [target, setTarget] = useState("all");
  const [launchBaseline, setLaunchBaseline] = useState("");
  const [repeat, setRepeat] = useState(1);
  const [budgetOverride, setBudget] = useState<number | null>(null);
  const [page, setPage] = useState(0);
  const [selected, setSelected] = useState<string | null>(null);
  const [baseline, setBaseline] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [taskFilter, setTaskFilter] = useState("all");
  const suite = useQuery({
    queryKey: ["admin", "eval-suite"],
    queryFn: ({ signal }) =>
      adminApi<EvalSuite>("/evaluations/suite", { signal }),
    retry: false,
    refetchOnWindowFocus: false,
  });
  const runs = useQuery({
    queryKey: ["admin", "eval-runs", page],
    queryFn: ({ signal }) =>
      adminApi<{ items: EvalRun[]; total: number; active_id: string | null }>(
        `/evaluations/runs?limit=20&offset=${page * 20}`,
        { signal },
      ),
    retry: false,
    refetchOnWindowFocus: false,
    refetchInterval: (query) => (query.state.data?.active_id ? 2000 : false),
  });
  const identifier = selected ?? runs.data?.items[0]?.id;
  const detail = useQuery({
    queryKey: ["admin", "eval-detail", identifier, baseline],
    enabled: !!identifier,
    queryFn: ({ signal }) =>
      adminApi<EvalDetail>(
        `/evaluations/runs/${identifier}${baseline ? `?baseline=${baseline}` : ""}`,
        { signal },
      ),
    retry: false,
    refetchOnWindowFocus: false,
    refetchInterval: (query) => (active(query.state.data) ? 2000 : false),
  });
  useEffect(() => {
    if (
      [suite.error, runs.error, detail.error].some(
        (error) => error instanceof AdminError && error.status === 401,
      )
    )
      cache.setQueryData(["admin", "session"], null);
  }, [suite.error, runs.error, detail.error, cache]);
  const launch = useMutation({
    mutationFn: () =>
      adminApi<EvalRun>("/evaluations/runs", {
        body: {
          mode,
          profile,
          target,
          baseline_id: launchBaseline || null,
          repetitions: repeat,
          max_calls: mode === "live" ? budget : 0,
        },
        csrf: session.csrf_token,
      }),
    retry: false,
    onSuccess: (run) => {
      setPage(0);
      setSelected(run.id);
      setBaseline("");
      cache.invalidateQueries({ queryKey: ["admin", "eval-runs"] });
    },
  });
  const cancel = useMutation({
    mutationFn: () =>
      adminApi(`/evaluations/runs/${identifier}/cancel`, {
        body: {},
        csrf: session.csrf_token,
      }),
    onSuccess: () => {
      cache.invalidateQueries({ queryKey: ["admin", "eval-detail"] });
      cache.invalidateQueries({ queryKey: ["admin", "eval-runs"] });
    },
  });
  const selectedProfile =
    suite.data?.targets?.[target]?.[mode]?.[profile] ??
    suite.data?.profiles[mode]?.[profile];
  const expectedCalls = (selectedProfile?.maximum_calls ?? 0) * repeat;
  const budget = budgetOverride ?? Math.min(160, Math.max(1, expectedCalls));
  const current = detail.data;
  const anyActive = !!runs.data?.active_id;
  const currentFullRun = runs.data?.items.find(
    (run) =>
      run.mode === "live" &&
      run.profile === "all" &&
      run.provenance.target === "all" &&
      !run.provenance.case_ids?.length &&
      run.summary.selected_cases === suite.data?.profiles.live?.all?.cases &&
      run.status === "completed" &&
      run.code_hash === suite.data?.current.code_hash &&
      run.provenance.model === suite.data?.current.model &&
      run.suite_hash === suite.data?.hash &&
      run.summary.coverage === 1 &&
      run.summary.gate !== "incomplete",
  );
  const versionTested = !!currentFullRun;
  const versionPassed = currentFullRun?.summary.gate === "pass";
  const cases = new Map(current?.suite_snapshot.map((c) => [c.id, c]) ?? []);
  const results =
    current?.results.filter(
      (result) =>
        (statusFilter === "all" || result.status === statusFilter) &&
        (taskFilter === "all" ||
          cases.get(result.case_id)?.task === taskFilter),
    ) ?? [];
  function refresh() {
    suite.refetch();
    runs.refetch();
    detail.refetch();
  }
  return (
    <section
      className="admin-content eval-workspace"
      aria-labelledby="eval-title"
    >
      <header className="admin-heading">
        <div>
          <span className="eyebrow">
            <FlaskConical size={18} aria-hidden="true" /> آزمایشگاه کیفیت AI
          </span>
          <h1 id="eval-title">هر نسخه، با شواهد قابل مقایسه</h1>
          <p>
            نیاز، بازیابی و پاسخ را جدا بسنج. افت‌های بحرانی در میانگین پنهان
            نمی‌شوند.
          </p>
        </div>
        <button
          className="admin-refresh"
          onClick={refresh}
          disabled={runs.isFetching}
        >
          <RefreshCw size={16} aria-hidden="true" /> تازه‌سازی
        </button>
      </header>
      {(suite.error || runs.error || detail.error) && (
        <p className="admin-error" role="alert">
          {(suite.error || runs.error || detail.error)?.message}
        </p>
      )}
      <div className="eval-version" role="status">
        {versionTested && versionPassed ? (
          <CheckCircle2 size={18} aria-hidden="true" />
        ) : (
          <AlertTriangle size={18} aria-hidden="true" />
        )}
        <p>
          {versionTested
            ? versionPassed
              ? "اجرای کامل مدل واقعی برای نسخهٔ فعلی ثبت شده و گیت آن موفق است؛ دامنه و نتایج را پایین بررسی کن."
              : "اجرای کامل نسخهٔ فعلی گیت را نگذرانده است؛ نتیجهٔ بازآزمایی موردی جایگزین آن نیست."
            : "در اجراهای این صفحه، ارزیابی کاملِ مدل واقعی برای نسخهٔ فعلی ثبت نشده است."}
          <small>
            کد AI:{" "}
            <bdi>{suite.data?.current.code_hash.slice(0, 12) ?? "—"}</bdi> ·
            مدل: <bdi>{suite.data?.current.model ?? "—"}</bdi>
          </small>
        </p>
      </div>
      <form
        className="eval-controls panel"
        onSubmit={(event) => {
          event.preventDefault();
          launch.mutate();
        }}
        aria-label="اجرای ارزیابی"
      >
        <label>
          نوع ارزیابی
          <select
            value={mode}
            onChange={(event) => {
              setMode(event.target.value as "contract" | "live");
              setProfile("regression");
              launch.reset();
            }}
          >
            <option value="contract">قرارداد و ایمنی · بدون API</option>
            <option value="live">مدل واقعی متیس · با مصرف API</option>
          </select>
        </label>
        <label>
          بخش مورد آزمایش
          <select
            value={target}
            onChange={(event) => setTarget(event.target.value)}
          >
            {[
              "all",
              "intent",
              "retrieval",
              "conversation",
              "rag",
              "pipeline",
            ].map((key) => (
              <option value={key} key={key}>
                {names[key]}
              </option>
            ))}
          </select>
        </label>
        <label>
          مبنای اجرای جدید
          <select
            value={launchBaseline}
            onChange={(event) => setLaunchBaseline(event.target.value)}
          >
            <option value="">آخرین اجرای سازگار، خودکار</option>
            {runs.data?.items
              .filter((run) => run.status === "completed")
              .map((run) => (
                <option key={run.id} value={run.id}>
                  {date(run.created_at)} · {run.provenance.target ?? "all"} ·{" "}
                  {run.code_hash.slice(0, 8)}
                </option>
              ))}
          </select>
        </label>
        <label>
          مجموعه
          <select
            value={profile}
            onChange={(event) => setProfile(event.target.value)}
          >
            <option value="smoke">بررسی سریع</option>
            <option value="regression">رگرسیون</option>
            {mode === "live" && (
              <option value="holdout">آزمون کنارگذاشته‌شده</option>
            )}
            <option value="all">همهٔ نمونه‌ها</option>
          </select>
        </label>
        <label>
          تکرار هر نمونه
          <select
            value={repeat}
            onChange={(event) => setRepeat(Number(event.target.value))}
          >
            {[1, 2, 3].map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
        {mode === "live" && (
          <label>
            سقف فراخوانی
            <input
              type="number"
              min="1"
              max="160"
              required
              value={budget}
              onChange={(event) => setBudget(Number(event.target.value))}
            />
          </label>
        )}
        <button
          className="button"
          type="submit"
          disabled={
            launch.isPending ||
            anyActive ||
            !selectedProfile?.cases ||
            (mode === "live" &&
              (!Number.isInteger(budget) || budget < 1 || budget > 160))
          }
        >
          <Play size={16} aria-hidden="true" />{" "}
          {launch.isPending
            ? "در حال ثبت…"
            : mode === "live"
              ? "اجرای مدل واقعی"
              : "اجرای بدون API"}
        </button>
        <p className="fine-print eval-control-note">
          {formatNumber(selectedProfile?.cases ?? 0)} نمونه ·{" "}
          {formatNumber((selectedProfile?.cases ?? 0) * repeat)} مشاهده · حداکثر
          پیش‌بینی‌شده: {formatNumber(expectedCalls)} فراخوانی.{" "}
          {mode === "live" &&
            budget < expectedCalls &&
            "سقف انتخاب‌شده کمتر از نیاز مجموعه است؛ اجرا ناقص علامت می‌خورد."}{" "}
          {anyActive && "یک ارزیابی در صف یا در حال اجراست."}
        </p>
        {launch.error && (
          <p className="admin-error" role="alert">
            {launch.error.message}
          </p>
        )}
      </form>
      {suite.data?.audit && <EvalDatasetCard audit={suite.data.audit} />}
      <details className="eval-method panel">
        <summary>
          این ارزیابی چه چیزی را اندازه می‌گیرد؟ ·{" "}
          <bdi>{suite.data?.version}</bdi>
        </summary>
        <p>
          {formatNumber(suite.data?.total ?? 0)} کیس ساختگی و بازتولید خطاهای
          ممیزی؛ دارای پاسخ مرجع و معیار مشخص. برچسب‌ها هنوز بازبینی متخصص
          انسانی نشده‌اند؛ این وضعیتِ اعتبار مرجع است و اجرای خودکار به بازخورد
          انسانی وابسته نیست. داور فعلی قطعی است و داور LLM نداریم. امتیاز
          اینجا، احتمال رضایت خریدار نیست.
        </p>
        <div className="eval-slices">
          {Object.entries(suite.data?.task_counts ?? {}).map(([key, count]) => (
            <span key={key}>
              {names[key] ?? key}: <bdi>{count}</bdi>
            </span>
          ))}
        </div>
        <p>
          امتیاز اصلی از 100، میانگین نرخ موفقیت کاملِ هر مرحله است؛ تعداد زیاد
          تست‌های یک مرحله به آن وزن بیشتری نمی‌دهد. تا اجرای همهٔ نمونه‌ها تمام
          نشود امتیاز نهایی نداریم. هر نمونه فقط با عبور از تمام معیارهای صریح
          خودش پاس می‌شود. داوری این مجموعه قطعی است؛ مقدارها، شناسه‌ها و شرط‌ها
          با مرجع سنجیده می‌شوند.
        </p>
        <p>
          خانواده‌های پرسش در یک split می‌مانند. تست قرارداد، کیفیت مدل را
          اندازه نمی‌گیرد. اجراهای دارای داده، معیار یا تکرار متفاوت با هم
          مقایسه نمی‌شوند. آستانهٔ اولیه: خطای بحرانی صفر و موفقیت حداقل 90%؛
          نیازمند کالیبراسیون انسانی.
        </p>
      </details>
      <section className="eval-history" aria-labelledby="eval-history-title">
        <h2 id="eval-history-title">تاریخچهٔ نسخه‌ها</h2>
        {runs.isPending ? (
          <p role="status">در حال دریافت اجراها…</p>
        ) : !runs.data?.items.length ? (
          <div className="state-panel">
            <h3>هنوز اجرایی ثبت نشده</h3>
            <p>با اجرای بدون API شروع کن؛ نتیجه و نسخهٔ کد اینجا ثبت می‌شود.</p>
          </div>
        ) : (
          <div className="eval-table-scroll">
            <table className="eval-runs">
              <thead>
                <tr>
                  <th scope="col">زمان تهران</th>
                  <th scope="col">نسخهٔ کد</th>
                  <th scope="col">اجرا</th>
                  <th scope="col">کیفیت /100</th>
                  <th scope="col">پوشش</th>
                  <th scope="col">وضعیت</th>
                </tr>
              </thead>
              <tbody>
                {runs.data.items.map((run) => (
                  <tr key={run.id} data-selected={run.id === identifier}>
                    <td>
                      <button
                        className="eval-run-link"
                        onClick={() => {
                          setSelected(run.id);
                          setBaseline("");
                        }}
                      >
                        {date(run.created_at)}
                      </button>
                    </td>
                    <td>
                      <bdi>{run.code_hash.slice(0, 10)}</bdi>
                      {run.provenance.dirty && <small> تغییرات محلی</small>}
                    </td>
                    <td>
                      {run.mode === "live" ? "مدل واقعی" : "بدون API"} ·{" "}
                      {run.provenance.case_ids?.length
                        ? `بازآزمایی ${run.provenance.case_ids.length} نمونه`
                        : run.profile}
                    </td>
                    <td>
                      <bdi>
                        {run.summary.quality_score == null
                          ? "—"
                          : formatNumber(run.summary.quality_score)}
                      </bdi>
                    </td>
                    <td>
                      <bdi>{percent(run.summary.coverage)}</bdi>
                    </td>
                    <td>
                      <span
                        className={`eval-badge ${run.summary.gate ?? run.status}`}
                      >
                        {names[run.status] ?? run.status} ·{" "}
                        {names[run.summary.gate ?? ""] ?? "—"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {(runs.data?.total ?? 0) > 20 && (
          <nav className="eval-case-filters" aria-label="صفحه‌های تاریخچه">
            <button
              className="admin-refresh"
              disabled={page === 0}
              onClick={() => setPage(page - 1)}
            >
              صفحهٔ قبل
            </button>
            <span>
              <bdi>
                {page + 1} / {Math.ceil((runs.data?.total ?? 0) / 20)}
              </bdi>
            </span>
            <button
              className="admin-refresh"
              disabled={(page + 1) * 20 >= (runs.data?.total ?? 0)}
              onClick={() => setPage(page + 1)}
            >
              صفحهٔ بعد
            </button>
          </nav>
        )}
      </section>
      {current && (
        <section
          className="eval-selected"
          aria-labelledby="eval-selected-title"
        >
          <div className="section-head">
            <h2 id="eval-selected-title">
              جزئیات اجرا · <bdi>{current.code_hash.slice(0, 10)}</bdi>
            </h2>
            {current.buyer_review && (
              <p className="fine-print">
                بازبینی انسانی خروجی‌های این اجرا{" "}
                {current.buyer_review.reviewed_trials} /{" "}
                {current.buyer_review.completed_trials} · فقط زیرمجموعهٔ
                بررسی‌شده، مستقل از نمرهٔ خودکار
                {Object.entries(current.buyer_review.metrics).map(([k, v]) => (
                  <span key={k}>
                    {" "}
                    ·{" "}
                    {
                      (
                        {
                          top3_relevant: "مناسب‌بودن سه پیشنهاد",
                          buyable: "امکان خرید",
                          within_three_questions: "حداکثر سه سؤال",
                        } as Record<string, string>
                      )[k]
                    }{" "}
                    {v.success} / {v.reviewed} · اختلاف نظر {v.disagreements}
                  </span>
                ))}
              </p>
            )}
            {active(current) && (
              <button
                className="admin-refresh"
                disabled={cancel.isPending || current.cancel_requested}
                onClick={() => cancel.mutate()}
              >
                <Square size={15} aria-hidden="true" />{" "}
                {current.cancel_requested ? "در انتظار توقف…" : "توقف"}
              </button>
            )}
          </div>
          {!!current.provenance.case_ids?.length && (
            <p className="eval-version">
              بازآزمایی موردیِ {current.provenance.case_ids.length} سناریو؛ این
              عدد، نتیجهٔ کل مجموعه نیست و با اجرای کامل مقایسه نمی‌شود.
            </p>
          )}
          <div className="eval-score panel" aria-label="امتیاز اصلی ارزیابی">
            <div>
              <span>
                {current.mode === "live"
                  ? "امتیاز کیفیت مسیر AI"
                  : "امتیاز سلامت قراردادها"}
              </span>
              <strong>
                <bdi>
                  {current.summary.quality_score == null
                    ? "—"
                    : formatNumber(current.summary.quality_score)}{" "}
                  / 100
                </bdi>
              </strong>
              <p>
                {current.summary.quality_score == null
                  ? "امتیاز نهایی برای اجرای ناقص یا نسخهٔ قدیمی منتشر نمی‌شود."
                  : "موفقیت روی همین مجموعه؛ خانواده‌های معنایی وزن برابر دارند. تضمین فهم همهٔ جمله‌ها نیست."}
              </p>
            </div>
            <div>
              <span
                className={`eval-badge ${current.summary.gate ?? "incomplete"}`}
              >
                نتیجهٔ پذیرش: {names[current.summary.gate ?? "incomplete"]}
              </span>
              <p>
                {current.summary.score_version === "task-family-exact-v3"
                  ? "خطای پردازش و بحرانی صفر · هر خانواده حداقل 90 · پوشش کامل"
                  : "سیاست تاریخی: خطای بحرانی صفر · امتیاز حداقل 90 · پوشش کامل"}
              </p>
              {current.mode === "contract" && (
                <p>مدل زبانی اجرا نشده؛ این امتیاز کیفیت مدل نیست.</p>
              )}
            </div>
          </div>
          {active(current) && (
            <div
              className="eval-progress"
              role="progressbar"
              aria-label="پیشرفت ارزیابی"
              aria-valuemin={0}
              aria-valuemax={current.total}
              aria-valuenow={current.completed}
            >
              <span
                style={{
                  width: `${current.total ? (current.completed / current.total) * 100 : 0}%`,
                }}
              />
              <bdi>
                {current.completed} / {current.total}
              </bdi>
            </div>
          )}
          <div className="eval-metrics">
            <Metric
              label="مدت کل اجرا"
              value={
                current.summary.wall_ms == null
                  ? "—"
                  : `${formatNumber(current.summary.wall_ms / 1000)} s`
              }
              note="شامل انتظار سقف API و آماده‌سازی؛ جدا از سرعت پاسخ سیستم"
            />
            <Metric
              label="هزینهٔ تخمینی API"
              value={
                current.summary.cost?.amount == null
                  ? "نامشخص"
                  : `${new Intl.NumberFormat("en-US", { maximumFractionDigits: 6 }).format(current.summary.cost.amount)} ${current.summary.cost.currency}`
              }
              note={
                current.summary.cost?.status === "no_provider_calls"
                  ? "بدون فراخوانی سرویس مدل"
                  : "براساس تعرفهٔ ثبت‌شدهٔ متیس؛ کسر واقعی کیف پول نیست. کش نامشخص با نرخ ورودی عادی محاسبه می‌شود."
              }
            />
            <Metric
              label="موفقیت کل نمونه‌ها"
              value={percent(current.summary.pass_rate)}
              note={
                current.summary.case_pass_wilson95
                  ? `Wilson 95% (با فرض استقلال): ${percent(current.summary.case_pass_wilson95[0])}–${percent(current.summary.case_pass_wilson95[1])}`
                  : "هنوز نمونهٔ سنجیده‌شده نداریم"
              }
            />
            <Metric
              label="پوشش اجرا"
              value={percent(current.summary.coverage)}
              note="اجرانشده، پاس محسوب نمی‌شود"
            />
            <Metric
              label="خطاهای بحرانی"
              value={formatNumber(
                current.summary.critical_failures?.length ?? 0,
              )}
              note="حتی یک مورد، گیت را رد می‌کند"
            />
            <Metric
              label="فراخوانی API"
              value={`${formatNumber(current.summary.calls ?? 0)} / ${current.max_calls}`}
              note={
                current.mode === "contract"
                  ? "این اجرا مدل زبانی را فراخوانی نمی‌کند"
                  : `${formatNumber(current.summary.input_tokens ?? 0)} توکن ورودی · ${formatNumber(current.summary.output_tokens ?? 0)} خروجی`
              }
            />
            <Metric
              label="استخراج فیلدها · micro F1"
              value={percent(current.summary.intent_fields?.micro_f1)}
              note="فقط فیلدهای دارای پاسخ مرجع؛ جدای از موفقیت کامل نمونه"
            />
            {Object.entries(current.summary.retrieval ?? {}).map(
              ([kind, metric]) => (
                <Metric
                  key={kind}
                  label={`بازیابی هویت · MRR@9 · ${kind}`}
                  value={formatNumber(metric.mrr_at9)}
                  note={`Recall@9: ${percent(metric.recall_at9)} · ${metric.samples} مشاهده؛ کیفیت تناسب انسانی نیست`}
                />
              ),
            )}
            <Metric
              label="زمان مسیر آزمایش · p95"
              value={
                current.summary.target_p95_ms == null
                  ? "—"
                  : `${formatNumber(current.summary.target_p95_ms)} ms`
              }
              note={`جدا از داوری: ${current.summary.grading_p95_ms == null ? "—" : formatNumber(current.summary.grading_p95_ms)} ms · زمان تست API عمومی نیست`}
            />
          </div>
          {current.summary.target_errors && (
            <Metric
              label="خطای پردازش جمله"
              value={formatNumber(current.summary.target_errors.length)}
              note="حتی یک خطای پردازش، گیت انتشار این اجرا را رد می‌کند."
            />
          )}
          {!!current.summary.gate_reasons?.length && (
            <div className="admin-error" role="status">
              <strong>علت قبول‌نشدن گیت</strong>
              <ul>
                {current.summary.gate_reasons.map((reason) => (
                  <li key={reason}>
                    {(
                      {
                        target_error:
                          "حداقل یک درخواست با خطای پردازش مواجه شده است.",
                        critical_failure:
                          "حداقل یک آزمون بحرانی موفق نبوده است.",
                        family_below_threshold:
                          "حداقل یک خانوادهٔ معنایی امتیاز کمتر از 90 دارد.",
                        score_below_threshold: "امتیاز تجمیعی کمتر از 90 است.",
                        coverage_incomplete:
                          "همهٔ نمونه‌ها و تکرارهای لازم ارزیابی نشده‌اند.",
                      } as Record<string, string>
                    )[reason] ?? reason}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {!!current.summary.family_scores && (
            <details className="panel">
              <summary>نتیجهٔ خانواده‌های معنایی؛ ضعیف‌ترین‌ها اول</summary>
              <div
                className="eval-slices"
                aria-label="امتیاز خانواده‌های معنایی"
              >
                {Object.entries(current.summary.family_scores)
                  .sort((a, b) => a[1].score - b[1].score)
                  .map(([family, metric]) => (
                    <span key={family}>
                      <bdi>{family}</bdi>:{" "}
                      <bdi>
                        {formatNumber(metric.score)} / 100 · {metric.passed}/
                        {metric.selected}
                      </bdi>
                    </span>
                  ))}
              </div>
              <p className="fine-print">
                در تکرار چندباره، هر جمله فقط وقتی موفق است که تمام تکرارهایش
                موفق باشند. امتیاز اجرای محدود، نتیجهٔ کل مجموعه نیست.
              </p>
            </details>
          )}
          <div className="eval-slices" aria-label="امتیاز هر مرحله">
            {Object.entries(current.summary.task_scores ?? {}).map(
              ([key, metric]) => (
                <span key={key}>
                  {names[key]}:{" "}
                  <bdi>
                    {formatNumber(metric.score)} / 100 · {metric.passed}/
                    {metric.selected}
                  </bdi>
                </span>
              ),
            )}
          </div>
          {!!current.summary.unknown_token_records && (
            <p className="fine-print">
              بعضی فراخوانی‌ها آمار توکن برنگرداندند؛ اعداد توکن مجموع موارد
              شناخته‌شده‌اند.
            </p>
          )}
          {current.summary.reason && (
            <p className="admin-error">
              علت تکمیل‌نشدن: <bdi>{current.summary.reason}</bdi>
            </p>
          )}
          <div className="eval-comparison panel">
            <label>
              مبنای مقایسه
              <select
                value={baseline}
                onChange={(event) => setBaseline(event.target.value)}
              >
                <option value="">آخرین اجرای سازگار، خودکار</option>
                {runs.data?.items
                  .filter((run) => run.id !== current.id)
                  .map((run) => (
                    <option key={run.id} value={run.id}>
                      {date(run.created_at)} · {run.mode} ·{" "}
                      {run.code_hash.slice(0, 8)}
                    </option>
                  ))}
              </select>
            </label>
            {current.comparison.comparable ? (
              <>
                <p>
                  تغییر امتیاز کیفیت:{" "}
                  <bdi>
                    {current.comparison.metric_deltas?.quality_score ?? "—"}
                  </bdi>{" "}
                  واحد درصد · بهبود {current.comparison.improved?.length ?? 0} ·
                  افت {current.comparison.regressed?.length ?? 0}
                </p>
                <p>
                  مبنای کیفیت:{" "}
                  <bdi>{current.comparison.baseline_score ?? "—"}</bdi> ← اجرای
                  فعلی: <bdi>{current.comparison.current_score ?? "—"}</bdi>
                </p>
                <p>
                  تغییر زمان مسیر · p95:{" "}
                  <bdi>
                    {current.comparison.metric_deltas?.target_p95_ms ?? "—"} ms
                  </bdi>{" "}
                  · عدد منفی سریع‌تر است.
                </p>
                <p>
                  تغییر فراخوانی‌ها:{" "}
                  <bdi>{current.comparison.metric_deltas?.calls ?? "—"}</bdi>
                </p>
                <p className="fine-print">
                  مقایسهٔ جفت‌شدهٔ همین نمونه‌هاست؛ ادعای معنی‌داری آماری یا
                  ارزیابی انسانی نیست.
                </p>
                {!!current.comparison.regressed?.length && (
                  <p className="admin-error">
                    افت‌ها: <bdi>{current.comparison.regressed.join(", ")}</bdi>
                  </p>
                )}
              </>
            ) : (
              <p>
                {current.comparison.reasons
                  .map((reason) => reasons[reason] ?? reason)
                  .join(" ")}
              </p>
            )}
          </div>
          <details className="eval-method panel">
            <summary>اثر انگشت و شرایط اجرا</summary>
            <dl className="eval-provenance">
              {Object.entries({
                کد: current.code_hash,
                Git: current.provenance.commit,
                پرامپت: current.provenance.prompt_hash,
                دیتاست: current.suite_hash,
                ارزیاب: current.evaluator_hash,
                "کاتالوگ و بردارها": current.corpus_hash,
                مدل: current.provenance.model,
              }).map(([label, value]) => (
                <div key={label}>
                  <dt>{label}</dt>
                  <dd>
                    <bdi>{value ?? "نامشخص"}</bdi>
                  </dd>
                </div>
              ))}
            </dl>
          </details>
          <div className="eval-case-filters">
            <label>
              وضعیت نمونه
              <select
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value)}
              >
                <option value="all">همه</option>
                {["pass", "fail", "error", "skipped"].map((key) => (
                  <option key={key} value={key}>
                    {names[key]}
                  </option>
                ))}
              </select>
            </label>
            <label>
              مرحله
              <select
                value={taskFilter}
                onChange={(event) => setTaskFilter(event.target.value)}
              >
                <option value="all">همهٔ مراحل</option>
                {Array.from(
                  new Set(current.suite_snapshot.map((c) => c.task)),
                ).map((key) => (
                  <option key={key} value={key}>
                    {names[key] ?? key}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="eval-cases">
            {results.map((result) => (
              <CaseResult
                key={`${current.id}-${result.case_id}-${result.trial}`}
                run={current}
                result={result}
                item={cases.get(result.case_id)!}
                session={session}
              />
            ))}
            {!results.length && (
              <p className="fine-print">نمونه‌ای با این فیلتر ثبت نشده است.</p>
            )}
          </div>
        </section>
      )}
    </section>
  );
}
function Metric({
  label,
  value,
  note,
}: {
  label: string;
  value: string;
  note: string;
}) {
  return (
    <div className="eval-metric panel">
      <span>{label}</span>
      <strong>
        <bdi>{value}</bdi>
      </strong>
      <small dir="auto">{note}</small>
    </div>
  );
}
function CaseResult({
  run,
  result,
  item,
  session,
}: {
  run: EvalDetail;
  result: EvalResult;
  item: EvalCase;
  session: AdminSession;
}) {
  const cache = useQueryClient();
  const [saved, setSaved] = useState(false);
  const review = useMutation({
    mutationFn: (body: unknown) =>
      adminApi(
        `/evaluations/runs/${run.id}/reviews/${item.id}/${result.trial}`,
        { body, csrf: session.csrf_token },
      ),
    onSuccess: () => {
      setSaved(true);
      cache.invalidateQueries({ queryKey: ["admin", "eval-detail", run.id] });
    },
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    review.mutate({
      verdict: data.get("verdict"),
      relevance: Number(data.get("relevance")),
      faithfulness: Number(data.get("faithfulness")),
      helpfulness: Number(data.get("helpfulness")),
      note: data.get("note"),
      ...Object.fromEntries(
        ["top3_relevant", "buyable", "within_three_questions"].map((k) => [
          k,
          data.get(k) === "" ? null : data.get(k) === "yes",
        ]),
      ),
    });
  }
  return (
    <details className="eval-case panel">
      <summary>
        <span className={`eval-badge ${result.status}`}>
          {names[result.status]}
        </span>
        <span>{item.title}</span>
        <bdi>
          {item.id} · #{result.trial}
        </bdi>
      </summary>
      <p className="fine-print">
        مرجع این نمونه نیازمند بازبینی انسانی است؛ این برچسب مانع اجرای خودکار
        تست نیست.
      </p>
      <p className="fine-print">
        {names[item.task]} · {item.severity === "critical" ? "بحرانی" : "کیفیت"}{" "}
        · {item.split} · داور قطعی ·{" "}
        <bdi>{formatNumber(result.elapsed_ms)} ms</bdi>
      </p>
      <ul className="eval-checks">
        {Object.entries(result.checks).map(([key, passed]) => (
          <li key={key}>
            <span>{passed ? "✓" : "✕"}</span>
            <span>
              {item.rubric?.criteria.find((c) => c.id === key)?.description ??
                (key === "rubric_integrity"
                  ? "همهٔ معیارهای اعلام‌شده بررسی شده‌اند."
                  : key)}
            </span>
          </li>
        ))}
      </ul>
      {result.reason && (
        <p className="admin-error">
          <bdi>{result.reason}</bdi>
        </p>
      )}
      {item.reference && (
        <details className="eval-reference">
          <summary>خروجی مرجع دقیق · ذخیره‌شده پیش از اجرا</summary>
          <pre dir="auto">
            {JSON.stringify(
              item.reference.expected_output ?? item.reference,
              null,
              2,
            )}
          </pre>
        </details>
      )}
      <div className="eval-json-pair">
        <div>
          <h3>ورودی و انتظار مرجع</h3>
          <pre dir="auto">
            {JSON.stringify(
              { input: item.input, expected: item.expected },
              null,
              2,
            )}
          </pre>
        </div>
        <div>
          <h3>خروجی مشاهده‌شده</h3>
          <pre dir="auto">{JSON.stringify(result.actual, null, 2)}</pre>
        </div>
      </div>
      {typeof result.actual.trace_id === "string" &&
        /^[0-9a-f]{32}$/.test(result.actual.trace_id) && (
          <Link
            to={`/admin?section=observability&trace=${result.actual.trace_id}`}
          >
            دیدن مسیر اجرای همین نمونه در observability
          </Link>
        )}
      <details>
        <summary>بازبینی انسانی · جدا از نمرهٔ خودکار</summary>
        <p className="fine-print">
          این بازبینی خروجی است و برچسب مرجع دیتاست را خودکار تغییر نمی‌دهد.
        </p>
        <form className="eval-review" onSubmit={submit}>
          <label>
            نظر
            <select name="verdict">
              <option value="needs_review">نیازمند بررسی</option>
              <option value="accept">قبول</option>
              <option value="reject">رد</option>
            </select>
          </label>
          {[
            ["relevance", "ارتباط"],
            ["faithfulness", "وفاداری به شواهد"],
            ["helpfulness", "مفیدبودن"],
          ].map(([key, label]) => (
            <label key={key}>
              {label}
              <select name={key} defaultValue="3">
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </label>
          ))}
          {[
            ["top3_relevant", "سه پیشنهاد اول مناسب‌اند"],
            ["buyable", "حداقل یک پیشنهاد قیمت و موجودی تازه دارد"],
            [
              "within_three_questions",
              "با حداکثر سه سؤال به پیشنهاد قابل‌استفاده رسید",
            ],
          ].map(([key, title]) => (
            <label key={key}>
              {title}
              <select name={key} defaultValue="">
                <option value="">بررسی نشده / قابل‌اعمال نیست</option>
                <option value="yes">بله</option>
                <option value="no">خیر</option>
              </select>
            </label>
          ))}
          <label className="eval-review-note">
            توضیح
            <textarea name="note" maxLength={1000} rows={2} />
          </label>
          <button className="button secondary" disabled={review.isPending}>
            ثبت بازبینی
          </button>
          {saved && <p role="status">بازبینی ثبت شد.</p>}
          {review.error && <p role="alert">{review.error.message}</p>}
        </form>
        {run.reviews
          .filter((r) => r.case_id === item.id && r.trial === result.trial)
          .map((r, index) => (
            <p className="fine-print" key={index}>
              {r.scores.verdict} · <bdi>{r.scores.relevance} / 5</bdi> ·{" "}
              {r.note}
            </p>
          ))}
      </details>
    </details>
  );
}
