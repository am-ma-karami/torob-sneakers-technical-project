import { useState } from "react";
import { api } from "../lib/api";

export function ProductFeedback({
  shoeId,
  offerKey,
}: {
  shoeId?: number;
  offerKey?: string;
}) {
  const [state, setState] = useState<
    "idle" | "sending" | "sent" | "excluded" | "error"
  >("idle");
  const [category, setCategory] = useState("price_wrong");
  async function send(code: string) {
    setState("sending");
    try {
      const response = await api<{ recorded: boolean }>(
        "/analytics/product-feedback",
        undefined,
        { category: code, shoe_id: shoeId, offer_key: offerKey },
      );
      setState(response.recorded ? "sent" : "excluded");
    } catch {
      setState("error");
    }
  }
  return (
    <div className="product-feedback fine-print">
      {state === "sent" ? (
        <span role="status">بازخوردت ثبت شد؛ ممنون.</span>
      ) : (
        <>
          {offerKey ? (
            <details>
              <summary>گزارش مشکل این پیشنهاد</summary>
              <select
                aria-label="نوع مشکل پیشنهاد"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
              >
                <option value="price_wrong">قیمت متفاوت است</option>
                <option value="out_of_stock">کالا موجود نیست</option>
                <option value="wrong_product">کالا یا نسخه متفاوت است</option>
              </select>
              <button
                type="button"
                className="button secondary"
                disabled={state === "sending"}
                onClick={() => send(category)}
              >
                ثبت گزارش
              </button>
              <p>
                این گزارش برای بررسی است و موجودی فروشگاه را خودکار تغییر
                نمی‌دهد.
              </p>
            </details>
          ) : (
            <div role="group" aria-label="بازخورد پیشنهادها">
              <span>این پیشنهادها به تصمیم‌گیریت کمک کردند؟</span>
              <button
                type="button"
                disabled={state === "sending"}
                onClick={() => send("helpful")}
              >
                بله
              </button>
              <button
                type="button"
                disabled={state === "sending"}
                onClick={() => send("not_helpful")}
              >
                خیر
              </button>
            </div>
          )}
          {state === "excluded" && (
            <p role="status">این بازخورد با تنظیمات فعلی در آمار ثبت نشد.</p>
          )}
          {state === "error" && <p role="alert">ثبت نشد؛ دوباره تلاش کن.</p>}
        </>
      )}
    </div>
  );
}
