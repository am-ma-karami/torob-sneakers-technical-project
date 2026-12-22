import { demoImage, publicDemo } from "../lib/publicDemo";
import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Link } from "react-router-dom";
import {
  ArrowUpLeft,
  ChevronLeft,
  ChevronRight,
  RotateCcw,
  RotateCw,
  Undo2,
  MoveHorizontal,
  Pause,
  Play,
} from "lucide-react";
import { OrbitStage } from "./shoe-studio/OrbitStage";
import { allowStudio } from "./shoe-studio/eligibility";
import albumsData from "./shoe-studio/photos.json";
import mediaData from "../lib/featuredMedia.json";
import { mirrorShoeImage } from "../lib/imageOrientation";
import type { FeaturedShoe } from "../lib/types";
import { value } from "../lib/format";

const albums: Record<number, { model: string; shots: { src: string }[] }> =
  albumsData;
const media = mediaData as Record<number, (typeof mediaData)["40586"]>;

export function FeaturedShowcase({
  shoes,
  failed,
  retry,
}: {
  shoes: FeaturedShoe[];
  failed: boolean;
  retry: () => void;
}) {
  const [selected, setSelected] = useState(0);
  const [direction, setDirection] = useState(1);
  const [paused, setPaused] = useState(false);
  const [reduced, setReduced] = useState(
    () => matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  const [reading, setReading] = useState(false);
  const autoplay = shoes.length > 1 && !paused && !reduced && !reading;
  const [allowed, setAllowed] = useState(allowStudio);
  const [turn, setTurn] = useState(0);
  const [scrollTurn, setScrollTurn] = useState(0);
  const [tilt, setTilt] = useState({ x: 0, y: 0 });
  const [dragging, setDragging] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const drag = useRef<{ id: number; x: number; turn: number } | null>(null);
  const shoe = shoes[Math.min(selected, Math.max(0, shoes.length - 1))];
  const album = shoe && albums[shoe.shoe_id];
  const nextShoe = shoes[(selected + 1) % shoes.length];
  const live = !publicDemo() && allowed && Boolean(album);
  const fallback = useCallback(() => setAllowed(false), []);

  useEffect(() => {
    const query = matchMedia("(prefers-reduced-motion: reduce)");
    const changed = () => {
      setReduced(query.matches);
      setAllowed(allowStudio());
      setTilt({ x: 0, y: 0 });
      setScrollTurn(0);
    };
    query.addEventListener("change", changed);
    return () => query.removeEventListener("change", changed);
  }, []);

  useEffect(() => {
    if (!live) return;
    let frame = 0;
    const scroll = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const top = root.current?.getBoundingClientRect().top ?? 0;
        // A small reaction to native page scroll, never a scroll lock or chapter gate.
        setScrollTurn(Math.max(-0.035, Math.min(0.035, (100 - top) / 8000)));
      });
    };
    window.addEventListener("scroll", scroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", scroll);
      cancelAnimationFrame(frame);
    };
  }, [live]);

  const show = useCallback((index: number, step = 1) => {
    setDirection(step);
    setSelected((index + shoes.length) % shoes.length);
    setTurn(0);
    setScrollTurn(0);
    setTilt({ x: 0, y: 0 });
    drag.current = null;
    setDragging(false);
  }, [shoes.length]);

  useEffect(() => {
    if (!autoplay) return;
    const timer = window.setTimeout(() => show(selected + 1), 2500);
    return () => window.clearTimeout(timer);
  }, [autoplay, selected, show]);

  function choose(index: number) {
    setPaused(true);
    show(index, index < selected ? -1 : 1);
  }

  const toggleLabel = paused ? "پخش خودکار کفش‌ها" : "توقف پخش خودکار کفش‌ها";
  const poster = demoImage(
    album?.shots[0]?.src ?? shoe?.catalog_image_url ?? shoe?.image_url);
  const variant = shoe && media[shoe.shoe_id]?.variant_key;
  return (
    <div
      ref={root}
      className="home-showcase"
      aria-label="استودیوی کفش‌های منتخب"
      data-renderer={live ? "photo-textured-3d" : "catalog-photo"}
      data-shoe-id={shoe?.shoe_id}
      data-turn={turn}
      data-scroll-turn={scrollTurn}
    >
      <div className={`home-shoe-stage ${dragging ? "is-dragging" : ""}`}>
        <div className="home-shoe-light" aria-hidden="true" />
        <div
          className="home-shoe-surface"
          onPointerDown={(event) => {
            if (!live || !event.isPrimary || event.button !== 0) return;
            drag.current = { id: event.pointerId, x: event.clientX, turn };
            event.currentTarget.setPointerCapture(event.pointerId);
            setPaused(true);
            setDragging(true);
            setTilt({ x: 0, y: 0 });
          }}
          onPointerMove={(event) => {
            if (!live) return;
            if (drag.current?.id === event.pointerId) {
              setTurn(
                drag.current.turn - (event.clientX - drag.current.x) / 460,
              );
            } else if (event.pointerType === "mouse") {
              const box = event.currentTarget.getBoundingClientRect();
              setTilt({
                x: ((event.clientY - box.top) / box.height - 0.5) * 0.035,
                y: ((event.clientX - box.left) / box.width - 0.5) * 0.035,
              });
            }
          }}
          onLostPointerCapture={() => {
            drag.current = null;
            setDragging(false);
          }}
          onPointerUp={(event) => {
            if (event.currentTarget.hasPointerCapture(event.pointerId))
              event.currentTarget.releasePointerCapture(event.pointerId);
          }}
          onPointerCancel={() => {
            drag.current = null;
            setDragging(false);
          }}
          onPointerLeave={() => {
            if (!drag.current) setTilt({ x: 0, y: 0 });
          }}
        >
          {shoe && poster ? (
            live && album ? (
              <OrbitStage
                model={album.model}
                angle={turn + scrollTurn}
                next={nextShoe && albums[nextShoe.shoe_id]?.model}
                direction={direction}
                tilt={tilt}
                poster={poster}
                name={shoe.name}
                onFailure={fallback}
              />
            ) : (
              <div className="home-photo-track">
                {reduced ? (
                  <div className="home-photo-slide">
                    <img className="home-shoe-poster" src={poster}
                      data-shoe-mirrored={mirrorShoeImage(poster)}
                      alt={shoe.name} fetchPriority="high" />
                  </div>
                ) : <AnimatePresence initial={false} custom={direction}>
                  <motion.div
                    key={shoe.shoe_id}
                    className="home-photo-slide"
                    variants={{
                      enter: (step: number) => ({ x: `${step * 100}%` }),
                      leave: (step: number) => ({ x: `${-step * 100}%` }),
                    }}
                    custom={direction}
                    initial="enter"
                    animate={{ x: "0%" }}
                    exit="leave"
                    transition={{ duration: 0.5, ease: "easeInOut" }}
                  >
                    <img
                      className="home-shoe-poster"
                      src={poster}
                      data-shoe-mirrored={mirrorShoeImage(poster)}
                      alt={shoe.name}
                      fetchPriority="high"
                    />
                  </motion.div>
                </AnimatePresence>}
              </div>
            )
          ) : (
            <div className="home-model-status" role="status">
              {failed ? (
                <>
                  نمایش کفش کامل نشد.
                  <button type="button" onClick={retry}>
                    تلاش دوباره
                  </button>
                </>
              ) : (
                "در حال آماده‌سازی کفش…"
              )}
            </div>
          )}
        </div>
        {shoe && (
          <div
            className="home-shoe-info studio-glass"
            onPointerEnter={(event) => {
              if (event.pointerType === "mouse") setReading(true);
            }}
            onPointerLeave={() => setReading(false)}
            onFocus={() => setPaused(true)}
            aria-live={autoplay ? "off" : "polite"}
            aria-atomic="true"
          >
            <span className="home-micro-label">از مدل‌های منتخب</span>
            <h2 dir="ltr">{shoe.name}</h2>
            <dl>
              {[
                { label: "وزن", amount: shoe.weight_g, unit: "g" },
                {
                  label: "ارتفاع پاشنه",
                  amount: shoe.heel_stack_mm,
                  unit: "mm",
                },
                { label: "دراپ", amount: shoe.drop_mm, unit: "mm" },
              ].map(({ label, amount, unit }) => (
                <div key={label}>
                  <dt>{label}</dt>
                  <dd>
                    {amount == null ? (
                      "ثبت نشده"
                    ) : (
                      <bdi dir="ltr">{value(amount, unit)}</bdi>
                    )}
                  </dd>
                </div>
              ))}
            </dl>
            <Link
              to={`/shoes/${shoe.slug}${variant ? `?colorway=${variant}` : ""}`}
            >
              جزئیات و منابع اندازه‌گیری{" "}
              <ArrowUpLeft size={15} aria-hidden="true" />
            </Link>
          </div>
        )}
      </div>
      {shoe && (
        <>
          <div className="home-model-toolbar">
            <span>
              <MoveHorizontal size={15} aria-hidden="true" />
              {publicDemo() ? "تصویر نمونهٔ مشترک؛ عکس این مدل نیست" : live ? "برای چرخاندن، کفش را بکش" : "تصویر واقعی مدل منتخب"}
            </span>
            <div
              className="home-model-rotation studio-glass"
              role="group"
              aria-label="کنترل نمایش کفش"
            >
              {!reduced && shoes.length > 1 && (
                <button
                  type="button"
                  aria-label={toggleLabel}
                  title={toggleLabel}
                  onClick={() => setPaused((value) => !value)}
                >
                  {paused ? <Play size={17} /> : <Pause size={17} />}
                </button>
              )}
              <button
                type="button"
                aria-label="چرخش کفش به راست"
                title="چرخش کفش به راست"
                disabled={!live}
                onClick={() => {
                  setPaused(true);
                  setTurn(turn - 0.125);
                }}
              >
                <RotateCw size={17} />
              </button>
              <button
                type="button"
                aria-label="بازنشانی زاویهٔ کفش"
                title="بازنشانی زاویهٔ کفش"
                disabled={!live}
                onClick={() => {
                  setPaused(true);
                  setTurn(0);
                  setScrollTurn(0);
                  setTilt({ x: 0, y: 0 });
                }}
              >
                <Undo2 size={15} />
                <span>زاویهٔ اول</span>
              </button>
              <button
                type="button"
                aria-label="چرخش کفش به چپ"
                title="چرخش کفش به چپ"
                disabled={!live}
                onClick={() => {
                  setPaused(true);
                  setTurn(turn + 0.125);
                }}
              >
                <RotateCcw size={17} />
              </button>
            </div>
          </div>
          <div
            className="home-model-picker"
            role="group"
            aria-label="انتخاب مدل منتخب"
          >
            <button
              type="button"
              className="home-model-arrow"
              aria-label="کفش منتخب قبلی"
              title="کفش منتخب قبلی"
              onClick={() => choose(selected - 1)}
            >
              <ChevronRight size={18} />
            </button>
            {shoes.map((item, index) => (
              <button
                type="button"
                key={item.shoe_id}
                aria-label={`نمایش ${item.name}`}
                title={item.name}
                aria-pressed={selected === index}
                onClick={() => choose(index)}
              >
                <img
                  data-shoe-mirrored={mirrorShoeImage(demoImage(
                    albums[item.shoe_id]?.shots[0]?.src ??
                      item.catalog_image_url ??
                      item.image_url,
                  ))}
                  src={demoImage(
                    albums[item.shoe_id]?.shots[0]?.src ??
                    item.catalog_image_url ??
                    item.image_url ??
                    ""
                  ) ?? ""}
                  alt=""
                  loading="lazy"
                />
                <span dir="ltr">
                  {(
                    {
                      40586: "EVO SL",
                      41349: "Novablast 6",
                      40830: "Speed 5",
                    } as Record<number, string>
                  )[item.shoe_id] || item.name}
                </span>
              </button>
            ))}
            <button
              type="button"
              className="home-model-arrow"
              aria-label="کفش منتخب بعدی"
              title="کفش منتخب بعدی"
              onClick={() => choose(selected + 1)}
            >
              <ChevronLeft size={18} />
            </button>
          </div>
        </>
      )}
    </div>
  );
}
