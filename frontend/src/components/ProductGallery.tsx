import { publicDemo } from "../lib/publicDemo";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Expand,
  X,
  Check,
  Images,
} from "lucide-react";
import type { Shoe } from "../lib/types";
import { colorwayLabel, galleryImages } from "../lib/gallery";
import { formatNumber, label } from "../lib/format";
import { ProductImage } from "./Shared";

function containTab(event: KeyboardEvent<HTMLDialogElement>) {
  if (event.key !== "Tab") return;
  const buttons = event.currentTarget.querySelectorAll<HTMLButtonElement>(
    "button:not(:disabled)",
  );
  const first = buttons[0],
    last = buttons[buttons.length - 1];
  if (!first) return;
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
}

export function ProductGallery({
  shoe,
  colorway,
  select,
}: {
  shoe: Shoe;
  colorway: string | null;
  select: (key: string | null) => void;
}) {
  const images = galleryImages(shoe, colorway);
  const [index, setIndex] = useState(0),
    [open, setOpen] = useState(false),
    [colorsOpen, setColorsOpen] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null),
    opener = useRef<HTMLButtonElement>(null),
    touch = useRef<number | null>(null);
  const colorsDialog = useRef<HTMLDialogElement>(null);
  const colorsOpener = useRef<HTMLButtonElement>(null);
  const current = Math.min(index, Math.max(0, images.length - 1));
  const thumbStart = Math.floor(current / 7) * 7;
  const move = (delta: number) =>
    setIndex((i) => (i + delta + images.length) % images.length);
  useEffect(() => {
    const node = dialog.current;
    if (!open || !node) return;
    const previous = document.body.style.overflow;
    const returnFocus = opener.current;
    document.body.style.overflow = "hidden";
    node.showModal();
    return () => {
      node.close();
      document.body.style.overflow = previous;
      returnFocus?.focus();
    };
  }, [open]);
  useEffect(() => {
    const node = colorsDialog.current;
    if (!colorsOpen || !node) return;
    const previous = document.body.style.overflow;
    const returnFocus = colorsOpener.current;
    document.body.style.overflow = "hidden";
    node.showModal();
    return () => {
      node.close();
      document.body.style.overflow = previous;
      returnFocus?.focus({ preventScroll: true });
    };
  }, [colorsOpen]);
  const choose = (key: string | null) => {
    setIndex(0);
    select(key);
    setColorsOpen(false);
  };
  const selected = shoe.variants.find((v) => v.key === colorway);
  const colors = shoe.variants.filter((v) => publicDemo() || v.image_url);
  const preview = colors.slice(0, 3);
  if (selected?.image_url && !preview.some((v) => v.key === selected.key))
    preview.splice(2, 1, selected);
  return (
    <div className="product-photo-panel gallery">
      <div className="photo-caption">
        <span>{shoe.summary.brand}</span>
        <span className="tag">{label(shoe.summary.categories[0])}</span>
      </div>
      <button
        ref={opener}
        className="gallery-open"
        aria-label="باز کردن گالری تمام‌صفحه"
        onClick={() => setOpen(true)}
        disabled={!images.length}
      >
        <div className="main-product-image">
          <ProductImage
            key={images[current]}
            src={images[current]}
            name={shoe.summary.name}
            eager
          />
        </div>
        <span className="gallery-expand">
          <Expand size={18} />
        </span>
      </button>
      <div className="photo-thumbnails" aria-label="تصاویر گروه انتخاب‌شده">
        {thumbStart > 0 && (
          <button
            className="thumbnail-page"
            aria-label="تصاویر کوچک قبلی"
            onClick={() => setIndex(Math.max(0, thumbStart - 7))}
          >
            <ChevronRight size={18} />
          </button>
        )}
        {images.slice(thumbStart, thumbStart + 7).map((src, offset) => {
          const i = thumbStart + offset;
          return (
            <button
              key={src}
              aria-label={`تصویر ${formatNumber(i + 1)} محصول`}
              aria-pressed={current === i}
              onClick={() => setIndex(i)}
            >
              <ProductImage
                src={src}
                name={`${shoe.summary.name} · ${i + 1}`}
              />
            </button>
          );
        })}
        {thumbStart + 7 < images.length && (
          <button
            className="thumbnail-page"
            aria-label="تصاویر کوچک بعدی"
            onClick={() => setIndex(thumbStart + 7)}
          >
            <ChevronLeft size={18} />
          </button>
        )}
      </div>
      <div className="gallery-colors">
        <div
          className="gallery-color-summary"
          aria-live="polite"
          aria-atomic="true"
        >
          <span>رنگ انتخاب‌شده</span>
          <strong>
            <bdi>{selected ? colorwayLabel(selected) : "تصاویر عمومی"}</bdi>
          </strong>
        </div>
        <div
          className="gallery-color-preview"
          role="group"
          aria-label="چند رنگ محصول"
        >
          <button
            type="button"
            aria-label="تصاویر عمومی"
            aria-pressed={!selected}
            onClick={() => choose(null)}
            title="تصاویر عمومی"
          >
            <Images size={17} aria-hidden="true" />
            {!selected && <Check size={12} aria-hidden="true" />}
          </button>
          {preview.map((v) => (
            <button
              type="button"
              key={v.key}
              aria-label={`رنگ ${colorwayLabel(v)}`}
              title={colorwayLabel(v)}
              aria-pressed={selected?.key === v.key}
              onClick={() => choose(v.key)}
            >
              <span
                className="color-dot"
                style={{ background: v.colors[0] || "var(--muted)" }}
              />
              {selected?.key === v.key && (
                <Check size={12} aria-hidden="true" />
              )}
            </button>
          ))}
        </div>
        <button
          type="button"
          ref={colorsOpener}
          className="gallery-all-colors"
          aria-haspopup="dialog"
          aria-expanded={colorsOpen}
          onClick={() => setColorsOpen(true)}
        >
          همه رنگ‌ها <span>{formatNumber(colors.length)}</span>
        </button>
      </div>
      {colorsOpen && (
        <dialog
          ref={colorsDialog}
          className="color-picker-dialog"
          aria-labelledby="color-picker-title"
          onKeyDown={containTab}
          onCancel={() => setColorsOpen(false)}
          onClose={() => setColorsOpen(false)}
          onClick={(e) => {
            if (e.target === e.currentTarget) setColorsOpen(false);
          }}
        >
          <div className="color-picker-heading">
            <div>
              <h2 id="color-picker-title">همه رنگ‌ها</h2>
              <p dir="ltr">{shoe.summary.name}</p>
            </div>
            <button
              type="button"
              autoFocus
              className="icon-button"
              aria-label="بستن انتخاب رنگ"
              onClick={() => setColorsOpen(false)}
            >
              <X size={20} />
            </button>
          </div>
          <div
            className="color-picker-options"
            role="group"
            aria-label="انتخاب رنگ محصول"
          >
            <button
              type="button"
              aria-pressed={!selected}
              onClick={() => choose(null)}
            >
              <span>تصاویر عمومی</span>
              {!selected && <Check size={18} aria-hidden="true" />}
            </button>
            {colors.map((v) => (
              <button
                type="button"
                key={v.key}
                aria-label={`رنگ ${colorwayLabel(v)}`}
                aria-pressed={selected?.key === v.key}
                onClick={() => choose(v.key)}
              >
                <ProductImage src={v.image_url} name="" />
                <bdi>{colorwayLabel(v)}</bdi>
                {selected?.key === v.key && (
                  <Check size={18} aria-hidden="true" />
                )}
              </button>
            ))}
          </div>
          <p className="fine-print">
            رنگ و کد محصول را پیش از خرید در فروشگاه بررسی کن.
          </p>
        </dialog>
      )}
      {open && (
        <dialog
          ref={dialog}
          className="gallery-dialog"
          aria-label={`گالری ${shoe.summary.name}`}
          onCancel={() => setOpen(false)}
          onClick={(e) => {
            if (e.target === e.currentTarget) setOpen(false);
          }}
          onKeyDown={(e) => {
            containTab(e);
            if (e.key === "ArrowRight") {
              e.preventDefault();
              move(1);
            }
            if (e.key === "ArrowLeft") {
              e.preventDefault();
              move(-1);
            }
          }}
        >
          <div className="gallery-dialog-bar">
            <span dir="ltr">{shoe.summary.name}</span>
            <button
              autoFocus
              className="icon-button"
              aria-label="بستن گالری"
              onClick={() => setOpen(false)}
            >
              <X />
            </button>
          </div>
          <div
            className="gallery-full-image"
            onTouchStart={(e) => {
              touch.current = e.touches[0].clientX;
            }}
            onTouchEnd={(e) => {
              if (
                touch.current != null &&
                Math.abs(e.changedTouches[0].clientX - touch.current) > 40
              )
                move(e.changedTouches[0].clientX < touch.current ? 1 : -1);
              touch.current = null;
            }}
          >
            <ProductImage
              key={images[current]}
              src={images[current]}
              name={shoe.summary.name}
              eager
            />
          </div>
          <div className="gallery-dialog-controls">
            <button
              className="icon-button"
              aria-label="تصویر قبلی"
              disabled={images.length < 2}
              onClick={() => move(-1)}
            >
              <ChevronRight />
            </button>
            <span>
              {selected ? colorwayLabel(selected) : "تصاویر عمومی"} ·{" "}
              {formatNumber(current + 1)} / {formatNumber(images.length)}
            </span>
            <button
              className="icon-button"
              aria-label="تصویر بعدی"
              disabled={images.length < 2}
              onClick={() => move(1)}
            >
              <ChevronLeft />
            </button>
          </div>
        </dialog>
      )}
    </div>
  );
}
