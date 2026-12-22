import { publicDemo } from "../lib/publicDemo";
import { useState, type CSSProperties } from "react";
import expanded from "../lib/catalogStudio.json";
import { mirrorShoeImage, photoFingerprint } from "../lib/imageOrientation";
import pilotPhotos from "../lib/catalogPilot.json";
import "./catalogPilot.css";
import { Link } from "react-router-dom";
import { Check, Plus, ScanLine } from "lucide-react";
import { motion } from "motion/react";
import type { Summary } from "../lib/types";
import { ProductImage } from "./Shared";
import { useComparison } from "../lib/comparison";
import { formatNumber, label, value } from "../lib/format";
import { QualityEvidenceSummary } from "./QualityEvidenceSummary";

const pilotEnabled = import.meta.env.VITE_CATALOG_PILOT !== "false";
const photos: Partial<
  Record<number, (typeof pilotPhotos)[keyof typeof pilotPhotos]>
> = pilotPhotos;

const expansionEnabled = import.meta.env.VITE_CATALOG_EXPANSION !== "false";
const studio: Partial<Record<number, (string | number)[]>> = expanded;

function catalogPhoto(id: number, source: string | null | undefined) {
  if (publicDemo() || !source || !pilotEnabled) return;
  const pilot = photos[id];
  if (pilot) return pilot.source === source ? pilot : undefined;
  const item = expansionEnabled && studio[id];
  if (!item || item[0] !== photoFingerprint(source)) return;
  const [, digest, width, height] = item;
  return {
    url: `/catalog-studio/${id}-${digest}.webp`,
    width: Number(width),
    height: Number(height),
  };
}

export function ShoeCard({
  shoe: s,
  index = 0,
  catalog = false,
}: {
  shoe: Summary;
  index?: number;
  catalog?: boolean;
}) {
  const [failedPhoto, setFailedPhoto] = useState<string>();
  const source = s.catalog_image_url || s.image_url;
  const candidate = catalog ? catalogPhoto(s.shoe_id, source) : undefined;
  const photo = candidate?.url === failedPhoto ? undefined : candidate;
  const { items, toggle } = useComparison();
  const selected = items.some((x) => x.shoe_id === s.shoe_id);
  return (
    <motion.article
      className={`shoe-card ${selected ? "is-selected" : ""}`}
      data-catalog-studio={photo ? "" : undefined}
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
              {photo ? (
                <div
                  className="studio-cutout"
                  style={
                    {
                      "--photo-ratio": photo.width / photo.height,
                      "--top-space": photos[s.shoe_id] ? undefined : "56px",
                    } as CSSProperties
                  }
                >
                  <img
                    src={photo.url}
                    alt={s.name}
                    width={photo.width}
                    height={photo.height}
                    data-shoe-mirrored={mirrorShoeImage(source)}
                    loading="lazy"
                    decoding="async"
                    onError={() => setFailedPhoto(photo.url)}
                  />
                </div>
              ) : (
                <ProductImage
                  src={source}
                  fallbacks={[s.image_url]}
                  name={s.name}
                />
              )}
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
