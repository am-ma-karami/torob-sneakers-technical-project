import { Link } from "react-router-dom";
import { Check, Plus, ScanLine } from "lucide-react";
import { motion } from "motion/react";
import type { Summary } from "../lib/types";
import { ProductImage } from "./Shared";
import { useComparison } from "../lib/comparison";
import { formatNumber, label, value } from "../lib/format";
import { QualityEvidenceSummary } from "./QualityEvidenceSummary";
export function ShoeCard({
  shoe: s,
  index = 0,
}: {
  shoe: Summary;
  index?: number;
}) {
  const { items, toggle } = useComparison();
  const selected = items.some((x) => x.shoe_id === s.shoe_id);
  return (
    <motion.article
      className={`shoe-card ${selected ? "is-selected" : ""}`}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.25, delay: Math.min(index, 8) * 0.025 }}
    >
      <div className="card-primary">
        <Link
          className="card-primary-link"
          to={`/shoes/${s.slug}`}
          aria-label={`بررسی ${s.name}`}
        >
          <div className="card-image-wrap">
            <div className="card-photo">
              <ProductImage
                src={s.catalog_image_url || s.image_url}
                fallbacks={[s.image_url]}
                name={s.name}
              />
            </div>
            {s.runrepeat_score != null && (
              <span className="card-score" title="امتیاز کلی از 100" dir="ltr">
                {formatNumber(s.runrepeat_score)}
                <small>/ 100</small>
              </span>
            )}
          </div>
          <div className="card-body card-primary-body">
            <div className="card-meta">
              <span dir="ltr">{s.brand}</span>
              <span>{label(s.categories[0])}</span>
            </div>
            <span className="card-title" dir="ltr">
              {s.name}
            </span>
            <div className="card-measurements">
              {s.weight_g != null && (
                <span>
                  وزن <b dir="ltr">{value(s.weight_g, "g")}</b>
                </span>
              )}
              {s.drop_mm != null && (
                <span>
                  دراپ <b dir="ltr">{value(s.drop_mm, "mm")}</b>
                </span>
              )}
            </div>
          </div>
        </Link>
        <button
          className={`compare-add ${selected ? "active" : ""}`}
          aria-label={`${selected ? "حذف" : "افزودن"} ${s.name} ${selected ? "از" : "به"} مقایسه`}
          aria-pressed={selected}
          onClick={() => toggle(s)}
        >
          {selected ? <Check size={15} /> : <Plus size={15} />}
          <span>مقایسه</span>
        </button>
      </div>
      <div className="card-body card-secondary">
        <div className="card-footer">
          <span
            className={
              s.geometry_status === "profile_ready"
                ? "geometry-tag"
                : "geometry-tag sparse"
            }
          >
            <ScanLine size={12} />
            {s.geometry_status === "profile_ready"
              ? "هندسه + آناتومی"
              : "اندازه‌ها + آناتومی"}
          </span>
          {s.shopping_evidence ? (
            <span className="card-price">
              {s.shopping_evidence.minimum_toman != null
                ? `از ${formatNumber(Number(s.shopping_evidence.minimum_toman))} تومان`
                : "قیمت داخلی نیازمند بررسی"}
              <small>مشاهدهٔ ثبت‌شدهٔ فروشگاه؛ موجودی را بررسی کن</small>
            </span>
          ) : (
            s.reference_price && (
              <span className="card-price">
                {formatNumber(s.reference_price.amount_toman)} تومان
                <small>قیمت مرجع</small>
              </span>
            )
          )}
        </div>
        <QualityEvidenceSummary
          summary={s.quality_summary}
          href={`/shoes/${s.slug}/evidence`}
          compact
        />
        <div className="card-colors">
          {(s.colors || []).slice(0, 5).map((c) => (
            <span key={c} title={label(c)} style={{ background: c }} />
          ))}
          <small>
            {s.variants_count
              ? `${formatNumber(s.variants_count)} رنگ ثبت‌شده`
              : ""}
          </small>
        </div>
      </div>
    </motion.article>
  );
}
