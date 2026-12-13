import {
  useEffect,
  useCallback,
  useLayoutEffect,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowUpLeft,
  RotateCcw,
  Send,
  Sparkles,
  UserRound,
  X,
} from "lucide-react";
import { advisorApi, AdvisorError, type AdvisorTurn } from "../../lib/advisor";
import { display, displayUnsupported, labels } from "../../lib/searchLabels";
import { formatNumber } from "../../lib/format";
import { FinderResults } from "./FinderResults";
import { GroundedAnswer } from "./GroundedAnswer";
import { DeferredExplanation } from "./DeferredExplanation";
import { AdvisorReply } from "./AdvisorReply";
import "./advisor.css";
const examples = [
  { label: "پیاده‌روی روزانه", text: "برای پیاده‌روی کفش می‌خوام." },
  {
    label: "دویدن با کفش سبک",
    text: "برای دویدن روزانه روی آسفالت کفش سبک و نرم می‌خوام، حداکثر وزن 250 گرم.",
  },
  {
    label: "پنجهٔ جادار",
    text: "کفشی می‌خوام که فضای جلوی پای جاداری داشته باشه.",
  },
];

function ChatMessage({
  role,
  content,
  pending = false,
  children,
}: {
  role: "user" | "assistant";
  content: string;
  pending?: boolean;
  children?: ReactNode;
}) {
  return (
    <li className={`advisor-message ${role}${pending ? " is-pending" : ""}`}>
      <span className="advisor-avatar" aria-hidden="true">
        {role === "user" ? <UserRound size={18} /> : <Sparkles size={18} />}
      </span>
      <div className="advisor-bubble">
        <span className="advisor-speaker">
          {role === "user" ? "شما" : "مشاور راد"}
        </span>
        {children ?? <p dir="auto">{content}</p>}
        {pending && <small className="advisor-sending">در حال ارسال</small>}
      </div>
    </li>
  );
}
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
  const [revealing, setRevealing] = useState<{
    version: number;
    index: number;
  } | null>(null);
  const responseFocus = useRef<string>("advisor-query");
  const finishReply = useCallback(() => {
    setRevealing(null);
    requestAnimationFrame(() =>
      document.getElementById(responseFocus.current)?.focus(),
    );
  }, []);
  const input = useRef<HTMLTextAreaElement>(null);
  useLayoutEffect(() => {
    if (input.current) {
      input.current.style.height = "auto";
      input.current.style.height = `${Math.min(180, Math.max(72, input.current.scrollHeight))}px`;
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
  // Wait for the initial session layout; focusing a heading never opens a mobile keyboard.
  useEffect(() => {
    if (session.isPending) return;
    const frame = requestAnimationFrame(() => {
      const heading = document.getElementById("advisor-title");
      heading?.focus({ preventScroll: true });
      heading?.scrollIntoView({
        block: "start",
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
          ? "instant"
          : "smooth",
      });
    });
    return () => cancelAnimationFrame(frame);
  }, [session.isPending]);
  const mutation = useMutation({
    mutationFn: (body: AdvisorTurn) => advisorApi(body),
    retry: false,
    onMutate: (body) => {
      const previousDraft = draft;
      if (body.action === "message") {
        onDraftChange("");
        requestAnimationFrame(() =>
          document
            .querySelector(".advisor-message.is-pending")
            ?.scrollIntoView({ block: "center", behavior: "instant" }),
        );
      }
      return { draft: previousDraft };
    },
    onSuccess: (data, body) => {
      if (!mounted.current) return;
      cache.setQueryData(["advisor-session"], data);
      setRetry(null);
      if (body.action === "message" || body.action === "reset")
        onDraftChange("");
      responseFocus.current =
        data.phase === "collecting"
          ? "advisor-query"
          : data.phase === "results" && body.action !== "confirm"
            ? "advisor-query"
            : data.phase === "results"
              ? "finder-results"
              : data.phase === "review"
                ? "advisor-review"
                : "advisor-question";
      const replyIndex = data.messages
        .map((message) => message.role)
        .lastIndexOf("assistant");
      if (
        body.action !== "reset" &&
        data.version !== body.version &&
        replyIndex >= 0
      ) {
        setRevealing({ version: data.version, index: replyIndex });
      } else {
        finishReply();
      }
    },
    onError: async (error, body, context) => {
      if (!mounted.current) return;
      if (body.action === "message")
        onDraftChange(context?.draft ?? body.message ?? "");
      const recovery = error instanceof AdvisorError ? error.recovery : undefined;
      if (recovery) cache.setQueryData(["advisor-session"], recovery.session);
      let nextAttempt: AdvisorTurn | null = null;
      if (recovery?.action === "new_attempt") {
        nextAttempt = { ...body, request_id: crypto.randomUUID(), version: recovery.session.version };
      } else if (recovery?.action === "reconcile") {
        nextAttempt = body;
      } else if (!recovery && !(error instanceof AdvisorError && [409, 410, 422].includes(error.status))) {
        nextAttempt = body;
      }
      setRetry(nextAttempt);
      await session.refetch();
    },
  });
  const state = session.data;
  const busy = mutation.isPending || session.isFetching || revealing !== null;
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
  const lastMessage = state?.messages.at(-1);
  const questionInTranscript =
    lastMessage?.role === "assistant" &&
    lastMessage.content.trim() === state?.question?.text.trim();
  const edit = () => {
    input.current?.scrollIntoView({ block: "center", behavior: "instant" });
    input.current?.focus();
  };
  return (
    <div className="advisor-workspace">
      <section
        id="advisor-panel"
        data-start={!state?.messages.some((message) => message.role === "user")}
        className="advisor-panel panel"
        aria-labelledby="advisor-title"
      >
        <header className="advisor-header">
          <div className="advisor-identity">
            <span className="advisor-brand-icon" aria-hidden="true">
              <Sparkles size={23} />
            </span>
            <div>
              <h2 id="advisor-title" tabIndex={-1}>
                مشاور کفش راد
              </h2>
              <p>با هم از نیازت به انتخاب کفش می‌رسیم.</p>
            </div>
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
            {!state.messages.some((message) => message.role === "user") &&
              !mutation.isPending && (
                <div className="advisor-welcome">
                  <span className="advisor-welcome-kicker">
                    از اینجا شروع کنیم
                  </span>
                  <h3>کفش بعدی‌ات رو برای چی می‌خوای؟</h3>
                  <p>
                    راحت بنویس؛ کجا می‌پوشیش و چی برات مهمه؟ قبل از پیدا کردن
                    کفش‌ها، نیازت رو با هم مرور می‌کنیم.
                  </p>
                  <div
                    className="advisor-examples"
                    aria-label="نمونه برای شروع گفتگو"
                  >
                    {examples.map((example) => (
                      <button
                        type="button"
                        key={example.label}
                        disabled={busy}
                        onClick={() => {
                          onDraftChange(example.text);
                          input.current?.focus();
                        }}
                      >
                        {example.label}
                        <ArrowUpLeft size={16} aria-hidden="true" />
                      </button>
                    ))}
                  </div>
                  <small>یک نمونه رو انتخاب کن یا با کلمات خودت بنویس.</small>
                </div>
              )}
            <ol
              className="advisor-messages"
              role="log"
              aria-label="گفتگو با مشاور"
              aria-live="polite"
              aria-relevant="additions"
            >
              {state.messages.map((message, index) => (
                <ChatMessage
                  role={message.role}
                  content={message.content}
                  key={`${index}-${message.content}`}
                >
                  {revealing?.version === state.version &&
                  revealing.index === index ? (
                    <AdvisorReply
                      key={`${state.version}-${index}`}
                      content={message.content}
                      onComplete={finishReply}
                    />
                  ) : undefined}
                </ChatMessage>
              ))}
              {mutation.isPending && (
                <>
                  {mutation.variables.action === "message" &&
                    state.version === mutation.variables.version && (
                      <ChatMessage
                        role="user"
                        content={mutation.variables.message ?? ""}
                        pending
                      />
                    )}
                  <li className="advisor-message assistant advisor-waiting">
                    <span className="advisor-avatar" aria-hidden="true">
                      <Sparkles size={18} />
                    </span>
                    <div className="advisor-bubble" role="status">
                      <span className="advisor-speaker">مشاور راد</span>
                      <p>
                        <span className="advisor-thinking" aria-hidden="true">
                          <i />
                          <i />
                          <i />
                        </span>
                        {mutation.variables.action === "confirm"
                          ? "در حال جست‌وجوی کفش‌های مطابق نیازها…"
                          : "در حال بررسی پاسخ…"}
                      </p>
                    </div>
                  </li>
                </>
              )}
            </ol>
            {!revealing && state.rag_response && (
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
            {!revealing && (hard.length > 0 || preferences.length > 0) && (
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
            {!revealing && state.question && (
              <div
                id="advisor-question"
                className="advisor-question"
                tabIndex={-1}
                role="group"
                aria-label={state.question.text}
              >
                {!questionInTranscript && <h3>{state.question.text}</h3>}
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
                {state.question.kind !== "price_unverified" &&
                  !!state.requirements.unsupported_requirements.length && (
                    <ul>
                      {state.requirements.unsupported_requirements.map(
                        (text, i) => (
                          <li key={i}>{displayUnsupported(text)}</li>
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
                  ? "پیامت به مشاور"
                  : "ادامهٔ گفتگو"}
              </label>
              <div className="advisor-composer">
                <textarea
                  ref={input}
                  id="advisor-query"
                  aria-describedby="advisor-input-help"
                  dir="auto"
                  value={draft}
                  maxLength={400}
                  rows={2}
                  disabled={busy || noTurns || state.phase === "conflict"}
                  placeholder="مثلاً برای پیاده‌روی روزانه یه کفش سبک می‌خوام…"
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
                <div className="advisor-composer-actions">
                  <button
                    className="button"
                    type="submit"
                    disabled={
                      busy ||
                      !draft.trim() ||
                      noTurns ||
                      state.phase === "conflict"
                    }
                  >
                    <Send size={16} aria-hidden="true" /> ارسال به مشاور
                  </button>
                  <span className="advisor-count" dir="ltr">
                    {draft.length} / 400
                  </span>
                </div>
              </div>
              <div id="advisor-input-help" className="advisor-input-footer">
                <span>گفتگو در همین مرورگر تا 24 ساعت حفظ می‌شود.</span>
                <span className="advisor-keyboard-hint">
                  Ctrl / ⌘ + Enter برای ارسال؛ Enter برای خط جدید
                </span>
              </div>
            </form>
          </>
        )}
        {mutation.isError && (
          <div className="advisor-error" role="alert">
            <p>{mutation.error.message}</p>
            {retry && (!(mutation.error instanceof AdvisorError) || mutation.error.recovery?.action !== "new_attempt" || state?.version === retry.version) && (
              <button
                type="button"
                className="finder-text-action"
                disabled={busy}
                onClick={() => mutation.mutate(retry)}
              >
                {mutation.error instanceof AdvisorError && mutation.error.recovery?.action === "new_attempt"
                  ? "تلاش تازه برای همین پیام" : "بررسی وضعیت همین پیام"}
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
