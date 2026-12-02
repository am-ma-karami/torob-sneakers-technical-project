import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowUpLeft, RotateCcw, Send, Sparkles, X } from "lucide-react";
import { advisorApi, AdvisorError, type AdvisorTurn } from "../../lib/advisor";
import { display, labels } from "../../lib/searchLabels";
import { formatNumber } from "../../lib/format";
import { FinderResults } from "./FinderResults";
import { GroundedAnswer } from "./GroundedAnswer";
import { DeferredExplanation } from "./DeferredExplanation";
import "./advisor.css";
const examples = [
  "برای پیاده‌روی کفش می‌خوام.",
  "برای دویدن روزانه روی آسفالت کفش سبک و نرم می‌خوام، حداکثر وزن 250 گرم.",
  "کفشی می‌خوام که فضای جلوی پای جاداری داشته باشه.",
];
export function AdvisorWorkspace({
  draft,
  onDraftChange,
  onManual,
}: {
  draft: string;
  onDraftChange: (value: string) => void;
  onManual: () => void;
}) {
  const cache = useQueryClient();
  const mounted = useRef(false);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const [retry, setRetry] = useState<AdvisorTurn | null>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const log = useRef<HTMLOListElement>(null);
  useLayoutEffect(() => {
    if (input.current) {
      input.current.style.height = "auto";
      input.current.style.height = `${Math.min(320, Math.max(120, input.current.scrollHeight))}px`;
    }
  }, [draft]);
  const session = useQuery({
    queryKey: ["advisor-session"],
    queryFn: ({ signal }) => advisorApi(undefined, signal),
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
    refetchOnMount: "always",
    retry: false,
  });
  const mutation = useMutation({
    mutationFn: (body: AdvisorTurn) => advisorApi(body),
    retry: false,
    onSuccess: (data, body) => {
      if (!mounted.current) return;
      cache.setQueryData(["advisor-session"], data);
      setRetry(null);
      if (body.action === "message" || body.action === "reset")
        onDraftChange("");
      requestAnimationFrame(() =>
        document
          .getElementById(
            data.phase === "collecting"
              ? "advisor-query"
              : data.phase === "results" && body.action !== "confirm"
                ? "advisor-query"
                : data.phase === "results"
                  ? "finder-results"
                  : data.phase === "review"
                    ? "advisor-review"
                    : "advisor-question",
          )
          ?.focus(),
      );
    },
    onError: async (error, body) => {
      if (!mounted.current) return;
      setRetry(
        error instanceof AdvisorError && [409, 410, 422].includes(error.status)
          ? null
          : body,
      );
      await session.refetch();
    },
  });
  const state = session.data;
  const busy = mutation.isPending || session.isFetching;
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [state?.version]);
  function send(action: AdvisorTurn["action"], choice?: string) {
    if (!state || busy) return;
    mutation.mutate({
      request_id: crypto.randomUUID(),
      version: state.version,
      action,
      ...(action === "message" ? { message: draft.trim() } : {}),
      ...(choice ? { choice } : {}),
    });
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (draft.trim()) send("message");
  }
  const hard = Object.entries(state?.requirements.hard_filters ?? {}).filter(
    ([key]) => !key.endsWith("_exclusive"),
  );
  const preferences = Object.entries(
    state?.requirements.preferences ?? {},
  ).filter(([key]) => key !== "priorities");
  const canEdit = state?.phase === "review" || state?.phase === "results";
  const noTurns = state?.turns_remaining === 0;
  const edit = () => {
    input.current?.scrollIntoView({ block: "center", behavior: "instant" });
    input.current?.focus();
  };
  return (
    <div className="advisor-workspace">
      <section className="advisor-panel panel" aria-labelledby="advisor-title">
        <header className="advisor-header">
          <div>
            <span className="eyebrow">
              <Sparkles size={18} aria-hidden="true" /> یک انتخاب، قدم‌به‌قدم
            </span>
            <h2 id="advisor-title">بگو دنبال چه کفشی هستی</h2>
            <p>
              با هم نیازت رو مشخص می‌کنیم؛ قبل از جست‌وجو، خلاصهٔ انتخابت رو
              تأیید می‌کنی.
            </p>
          </div>
          <button
            type="button"
            className="finder-text-action"
            disabled={!state || busy}
            onClick={() => send("reset")}
          >
            <RotateCcw size={16} aria-hidden="true" /> گفتگوی تازه
          </button>
        </header>
        <p className="fine-print">
          گفتگو در همین مرورگر تا 24 ساعت قابل ادامه است؛ برای شروع دوباره
          «گفتگوی تازه» را بزن.
        </p>
        {session.isPending && <p role="status">در حال آماده‌کردن گفتگو…</p>}
        {session.isError && (
          <div role="alert">
            <p>دریافت گفتگو انجام نشد.</p>
            <button
              type="button"
              className="button"
              onClick={() => void session.refetch()}
            >
              دریافت دوبارهٔ گفتگو
            </button>
          </div>
        )}
        {state && (
          <>
            <ol
              ref={log}
              className="advisor-messages"
              role="log"
              aria-label="گفتگو با مشاور"
              aria-live="polite"
              aria-relevant="additions"
            >
              {state.messages.map((message, index) => (
                <li
                  className={`advisor-message ${message.role}`}
                  key={`${index}-${message.content}`}
                >
                  <span>{message.role === "user" ? "تو" : "مشاور راد"}</span>
                  <p dir="auto">{message.content}</p>
                </li>
              ))}
            </ol>
            {state.rag_response && (
              <>
                <GroundedAnswer
                  response={state.rag_response}
                  showAnswer={false}
                />
                <div
                  className="advisor-choices"
                  aria-label="پیشنهاد برای ادامهٔ گفتگو"
                >
                  {state.rag_response.suggested_followups.map((text) => (
                    <button
                      type="button"
                      key={text}
                      disabled={busy || noTurns}
                      onClick={() => {
                        onDraftChange(text);
                        input.current?.focus();
                      }}
                    >
                      {text}
                    </button>
                  ))}
                </div>
              </>
            )}
            {!!state.purchase_requirements?.length && (
              <p className="semantic-notice">
                {state.purchase_requirements.map((p) => p.quote).join("، ")}؛
                این نیاز برای خرید حفظ شده است. موجودی سایز فروشگاه‌ها تأیید
                نشده است.
              </p>
            )}
            {(hard.length > 0 || preferences.length > 0) && (
              <div id="advisor-review" className="advisor-review" tabIndex={-1}>
                <h3>
                  {state.phase === "review"
                    ? "این نیازها رو درست متوجه شدیم؟"
                    : "نیازهایی که تا اینجا مشخص شدند"}
                </h3>
                <div className="advisor-requirements">
                  {[
                    ...hard.map(([key, value]) => ({
                      key,
                      value,
                      group: "hard",
                    })),
                    ...preferences.map(([key, value]) => ({
                      key,
                      value,
                      group: "pref",
                    })),
                  ].map(({ key, value, group }) => (
                    <div key={`${group}-${key}`}>
                      <span>
                        <small>{group === "hard" ? "ضروری" : "ترجیح"}</small>{" "}
                        {labels[key] ?? key}:{" "}
                        <bdi>
                          {display(value)}
                          {key.startsWith("weight_")
                            ? " g"
                            : key.startsWith("drop_")
                              ? " mm"
                              : ""}
                        </bdi>
                        {state.requirements.hard_filters[key + "_exclusive"] ===
                          true && " (مرز غیرشامل)"}
                      </span>
                      {canEdit && (
                        <button
                          type="button"
                          aria-label={`حذف ${labels[key] ?? key} از نیازها`}
                          disabled={busy}
                          onClick={() =>
                            send("choice", `remove:${group}:${key}`)
                          }
                        >
                          <X size={14} aria-hidden="true" />
                        </button>
                      )}
                    </div>
                  ))}
                </div>
                {state.phase === "review" && (
                  <>
                    <p className="fine-print">
                      تا تأیید نکنی جست‌وجویی انجام نمی‌شود. می‌تونی شرطی را حذف
                      کنی یا توضیح بیشتری بنویسی.
                    </p>
                    <button
                      type="button"
                      className="button"
                      disabled={busy || noTurns}
                      onClick={() => send("confirm")}
                    >
                      تأیید و پیدا کردن کفش‌ها
                    </button>
                  </>
                )}
              </div>
            )}
            {state.question && (
              <div
                id="advisor-question"
                className="advisor-question"
                tabIndex={-1}
              >
                <h3>{state.question.text}</h3>
                {!!state.conflicts.length && (
                  <ul>
                    {state.conflicts.map((c, i) => (
                      <li key={i}>
                        {labels[c.field] ?? c.field}: قبلی {display(c.manual)}؛
                        جدید {display(c.text)}
                      </li>
                    ))}
                  </ul>
                )}
                {!!state.requirements.unsupported_requirements.length && (
                  <ul>
                    {state.requirements.unsupported_requirements.map(
                      (text, i) => (
                        <li key={i}>{text}</li>
                      ),
                    )}
                  </ul>
                )}
                <div className="advisor-choices">
                  {state.question.choices.map((choice) => (
                    <button
                      type="button"
                      disabled={busy || noTurns}
                      key={choice.id}
                      onClick={() => send("choice", choice.id)}
                    >
                      {choice.label}
                    </button>
                  ))}
                </div>
              </div>
            )}
            {noTurns && (
              <p role="status">
                سقف پیام‌های این گفتگو پر شده؛ برای ادامه گفتگوی تازه‌ای شروع
                کن.
              </p>
            )}
            <form className="advisor-form" onSubmit={submit}>
              <label htmlFor="advisor-query">
                {state.phase === "collecting"
                  ? "کفش مورد نظرت را توصیف کن"
                  : "پاسخ یا توضیح بیشتر"}
              </label>
              <textarea
                ref={input}
                id="advisor-query"
                dir="auto"
                value={draft}
                maxLength={400}
                rows={3}
                disabled={busy || noTurns || state.phase === "conflict"}
                placeholder="مثلاً برای پیاده‌روی کفش می‌خوام؛ وزن سبک برام مهمه."
                onChange={(event) => onDraftChange(event.target.value)}
                onKeyDown={(event) => {
                  if (
                    (event.ctrlKey || event.metaKey) &&
                    event.key === "Enter" &&
                    !event.nativeEvent.isComposing
                  ) {
                    event.preventDefault();
                    event.currentTarget.form?.requestSubmit();
                  }
                }}
              />
              <div className="advisor-input-footer">
                <span className="fine-print">
                  Ctrl / ⌘ + Enter برای ارسال؛ Enter برای خط جدید
                </span>
                <span dir="ltr">{draft.length} / 400</span>
              </div>
              <button
                className="button"
                type="submit"
                disabled={
                  busy || !draft.trim() || noTurns || state.phase === "conflict"
                }
              >
                <Send size={16} aria-hidden="true" /> ارسال به مشاور
              </button>
            </form>
            {state.phase === "collecting" && (
              <div className="advisor-examples">
                <p className="fine-print">
                  یک نمونه را انتخاب کن و قبل از ارسال تغییرش بده:
                </p>
                {examples.map((example) => (
                  <button
                    type="button"
                    key={example}
                    disabled={busy}
                    onClick={() => {
                      onDraftChange(example);
                      input.current?.focus();
                    }}
                  >
                    {example}
                    <ArrowUpLeft size={16} aria-hidden="true" />
                  </button>
                ))}
              </div>
            )}
          </>
        )}
        {mutation.isPending && (
          <p className="semantic-notice" role="status">
            {mutation.variables.action === "confirm"
              ? "در حال جست‌وجوی کفش‌های مطابق نیازها…"
              : "در حال بررسی پاسخ…"}
          </p>
        )}
        {mutation.isError && (
          <div className="advisor-error" role="alert">
            <p>{mutation.error.message}</p>
            {retry && (
              <button
                type="button"
                className="finder-text-action"
                disabled={busy}
                onClick={() => mutation.mutate(retry)}
              >
                تلاش دوباره برای همین پیام
              </button>
            )}
            <button
              type="button"
              className="finder-text-action"
              onClick={onManual}
            >
              ادامه با جست‌وجوی پیشرفته
            </button>
          </div>
        )}
      </section>
      {state?.result && (
        <>
          <p className="fine-print advisor-result-time">
            این نتیجه مربوط به آخرین تأیید نیازهاست؛ برای تغییر نتیجه، نیازها را
            بازبینی و دوباره تأیید کن.
          </p>
          <FinderResults
            data={state.result}
            loading={false}
            error={false}
            retry={() => session.refetch()}
            edit={edit}
            onManual={onManual}
          />
          {state.explanation_job_id && (
            <DeferredExplanation
              key={state.explanation_job_id}
              jobId={state.explanation_job_id}
              scope="advisor"
            />
          )}
          <p className="fine-print">
            {formatNumber(state.turns_remaining)} نوبت تا پایان این گفتگو باقی
            است.
          </p>
        </>
      )}
    </div>
  );
}
