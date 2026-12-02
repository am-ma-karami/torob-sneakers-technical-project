import { useEffect, useState } from "react";
import { useReducedMotion } from "motion/react";

// Reveal only an already validated reply. This is presentation, not provider streaming.
export function AdvisorReply({
  content,
  onComplete,
}: {
  content: string;
  onComplete: () => void;
}) {
  const reducedMotion = useReducedMotion();
  const words = content.match(/\S+\s*|\s+/gu) ?? [];
  const [visible, setVisible] = useState(0);
  useEffect(() => {
    if (reducedMotion || !words.length) {
      onComplete();
      return;
    }
    let elapsed = 0;
    const duration = Math.min(1800, Math.max(600, words.length * 35));
    const timer = window.setInterval(() => {
      elapsed += 32;
      // A brief handoff keeps even a fast cached response distinct from the send.
      setVisible(
        Math.floor((Math.max(0, elapsed - 160) / duration) * words.length),
      );
      if (elapsed >= duration + 160) {
        window.clearInterval(timer);
        onComplete();
      }
    }, 32);
    return () => window.clearInterval(timer);
  }, [content, onComplete, reducedMotion, words.length]);

  return (
    <div className="advisor-reply-reveal">
      {/* Announce the complete answer once, never each visual word. */}
      <p className="sr-only" dir="auto">
        {content}
      </p>
      <p dir="auto" aria-hidden="true">
        {reducedMotion ? content : words.slice(0, visible).join("")}
        {!reducedMotion && <span className="advisor-reply-cursor" />}
      </p>
      {!reducedMotion && (
        <button
          className="advisor-show-reply"
          type="button"
          onClick={onComplete}
        >
          نمایش کامل پاسخ
        </button>
      )}
    </div>
  );
}
