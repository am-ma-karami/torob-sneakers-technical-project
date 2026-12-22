import { demoImage, publicDemo } from "../lib/publicDemo";
import { useState } from "react";
import { Link } from "react-router-dom";
import { CircleAlert, RefreshCw, ScanLine } from "lucide-react";
import { mirrorShoeImage } from "../lib/imageOrientation";
export function ProductImage({
  src,
  name,
  className = "",
  eager = false,
  fallbacks = [],
  exactVariant = false,
}: {
  src: string | null | undefined;
  name: string;
  className?: string;
  eager?: boolean;
  fallbacks?: (string | null | undefined)[];
  exactVariant?: boolean;
}) {
  const candidates = [...new Set([src, ...(exactVariant ? [] : fallbacks)].map(demoImage).filter((url): url is string => !!url))];
  const identity = JSON.stringify(candidates);
  return <ImageAttempt key={identity} candidates={candidates} name={name} className={className} eager={eager} />;
}
function ImageAttempt({ candidates, name, className, eager }: {
  candidates: string[]; name: string; className: string; eager: boolean;
}) {
  const [index, setIndex] = useState(0);
  const src = candidates[index];
  const general = index > 0;
  return src ? (
    <img
      src={src}
      key={src}
      alt={publicDemo() ? `تصویر نمونهٔ مشترک؛ عکس ${name} نیست` : general ? `${name} — تصویر عمومی مدل` : name}
      title={publicDemo() ? "نسخهٔ سبک: یک تصویر نمونه برای تمام محصولات" : general ? "تصویر عمومی مدل؛ رنگ انتخاب‌شده تأیید نشده است" : undefined}
      data-shoe-mirrored={mirrorShoeImage(src)}
      className={className}
      loading={eager ? "eager" : "lazy"}
      decoding="async"
      onError={() => setIndex((current) => current === index ? current + 1 : current)}
    />
  ) : (
    <div
      role="img"
      aria-label={`تصویر ${name} در دسترس نیست`}
      className={`image-fallback ${className}`}
    >
      <ScanLine />
      <span>تصویر در دسترس نیست</span>
    </div>
  );
}
export function ErrorState({ retry }: { retry: () => unknown }) {
  return (
    <div className="state-panel" role="alert">
      <CircleAlert size={32} />
      <h2>ارتباط با کاتالوگ برقرار نشد.</h2>
      <p>اتصال را بررسی کن و دوباره تلاش کن.</p>
      <button className="button" onClick={retry}>
        <RefreshCw size={16} /> تلاش دوباره
      </button>
    </div>
  );
}
export function Loading() {
  return (
    <div
      className="loading-block"
      role="status"
      aria-label="در حال دریافت اطلاعات"
    >
      <div />
      <div />
      <div />
    </div>
  );
}
export function Breadcrumb({
  name,
  category,
}: {
  name: string;
  category?: string;
}) {
  return (
    <nav className="breadcrumb" aria-label="مسیر صفحه">
      <Link to="/shoes">کاتالوگ کفش</Link>
      <span>/</span>
      {category && (
        <>
          <Link to={`/shoes?category=${encodeURIComponent(category)}`}>
            دسته‌بندی
          </Link>
          <span>/</span>
        </>
      )}
      <b dir="auto">{name}</b>
    </nav>
  );
}
