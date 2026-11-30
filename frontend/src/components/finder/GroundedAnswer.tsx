import { Link } from "react-router-dom";
import type { GroundedResponse } from "../../lib/advisor";
import "./grounded.css";

export function GroundedAnswer({
  response,
  showAnswer = true,
}: {
  response: GroundedResponse;
  showAnswer?: boolean;
}) {
  return (
    <div className="grounded-answer">
      {showAnswer && (
        <p className="grounded-answer-text" dir="auto">
          {response.answer}
        </p>
      )}
      <details>
        <summary>کفش‌ها و داده‌های مورد استناد</summary>
        <div className="grounded-products">
          {response.products.map((p) => (
            <Link key={p.product_id} to={`/shoes/${p.slug}`}>
              <bdi>{p.name}</bdi>
            </Link>
          ))}
        </div>
        <ul>
          {response.claims.map((c) => (
            <li key={c.evidence_id}>
              <p dir="auto">{c.text}</p>
              {c.product_ids.map((id) => {
                const product = response.products.find(
                  (p) => p.product_id === id,
                );
                return product ? (
                  <Link key={id} to={`/shoes/${product.slug}`}>
                    <bdi>{product.name}</bdi> — مشاهدهٔ مشخصات
                  </Link>
                ) : null;
              })}
            </li>
          ))}
        </ul>
      </details>
      {response.generation_source === "deterministic" && (
        <p className="fine-print">
          پاسخ از داده‌های ثبت‌شدهٔ کاتالوگ آماده شده است.
        </p>
      )}
    </div>
  );
}
