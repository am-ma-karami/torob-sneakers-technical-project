import {
  lazy,
  Suspense,
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  ArrowUpLeft,
  Dumbbell,
  Footprints,
  Mountain,
  TreePine,
  MoveHorizontal,
  Search,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import { api } from "../lib/api";
import type { FeaturedShoe, Taxonomy } from "../lib/types";
import { formatNumber } from "../lib/format";
import { FeaturedShowcase } from "../components/FeaturedShowcase";
import { Basketball, TennisRacket } from "../components/SportIcons";
import "./home-studio.css";

const ComparisonPreview = lazy(() =>
  import("../components/HomeComparison").then((m) => ({
    default: m.HomeComparison,
  })),
);
const activities = [
  { key: "running-shoes", Icon: Activity },
  { key: "walking-shoes", Icon: Footprints },
  { key: "sneakers", Icon: Sparkles },
  { key: "training-shoes", Icon: Dumbbell },
  { key: "basketball-shoes", Icon: Basketball },
  { key: "tennis-shoes", Icon: TennisRacket },
  { key: "hiking-shoes", Icon: TreePine },
  { key: "hiking-boots", Icon: Mountain },
];

export function Home() {
  const location = useLocation();
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const comparison = useRef<HTMLDivElement>(null);
  const [nearComparison, setNearComparison] = useState(false);
  const featured = useQuery({
    queryKey: ["featured"],
    queryFn: ({ signal }) =>
      api<{ items: FeaturedShoe[] }>("/featured", signal),
    staleTime: 600000,
  });
  const taxonomy = useQuery({
    queryKey: ["taxonomy"],
    queryFn: ({ signal }) => api<Taxonomy>("/taxonomy", signal),
    staleTime: Infinity,
  });
  useEffect(() => {
    const target = comparison.current;
    if (!target) return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setNearComparison(true);
          observer.disconnect();
        }
      },
      { rootMargin: "350px" },
    );
    observer.observe(target);
    return () => observer.disconnect();
  }, []);
  function submit(event: FormEvent) {
    event.preventDefault();
    const q = search.trim();
    navigate(q ? "/shoes?" + new URLSearchParams({ q }) : "/shoes");
  }
  if (location.search)
    return <Navigate to={"/shoes" + location.search} replace />;
  const shoes = featured.data?.items ?? [];
  return (
    <div className="home-refresh">
      <section className="home-studio-hero" aria-labelledby="home-title">
        <div className="home-hero-copy">
          <span className="home-eyebrow">
            <span aria-hidden="true" /> راد، استودیوی کشف کفش
          </span>
          <h1 id="home-title">
            کفشی که به
            <br />
            حرکت تو می‌آید.
          </h1>
          <p>
            مدل‌ها را بر اساس کاربرد، قالب و اندازه‌گیری‌های واقعی بررسی و
            مقایسه کن.
          </p>
          <div className="home-hero-actions">
            <Link to="/finder" className="button">
              کفش مناسبم را پیدا کن <ArrowUpLeft size={18} aria-hidden="true" />
            </Link>
            <Link to="/shoes" className="home-secondary-link">
              دیدن همه کفش‌ها <ArrowUpLeft size={16} aria-hidden="true" />
            </Link>
          </div>
          <p className="home-hero-note">
            <SlidersHorizontal size={15} aria-hidden="true" /> انتخاب با
            معیارهای تو، بررسی با دادهٔ واقعی.
          </p>
        </div>
        <FeaturedShowcase
          shoes={shoes}
          failed={featured.isError}
          retry={() => featured.refetch()}
        />
      </section>

      <section
        id="home-content"
        className="home-quick-start"
        tabIndex={-1}
        aria-labelledby="home-quick-title"
      >
        <div className="home-section-heading">
          <div>
            <span className="home-eyebrow">مسیرت را انتخاب کن</span>
            <h2 id="home-quick-title">برای چه کاری کفش می‌خواهی؟</h2>
          </div>
          <span className="home-catalog-count">
            {taxonomy.data ? (
              <>
                <bdi>{formatNumber(taxonomy.data.total)}</bdi> مدل در کاتالوگ
              </>
            ) : (
              "کاتالوگ کفش‌های راد"
            )}
          </span>
        </div>
        <div className="home-quick-content">
          <nav className="home-activity-links" aria-label="شروع با کاربرد کفش">
            {activities.map(({ key, Icon }) => {
              const category = taxonomy.data?.categories.find(
                (item) => item.value === key,
              );
              return category ? (
                <Link
                  to={
                    "/shoes?" +
                    new URLSearchParams({ category: category.value })
                  }
                  key={key}
                >
                  <Icon size={21} aria-hidden="true" />
                  <span>{category.label}</span>
                  <ArrowUpLeft size={15} aria-hidden="true" />
                </Link>
              ) : null;
            })}
          </nav>
          <form
            onSubmit={submit}
            className="home-model-search"
            role="search"
            aria-label="جستجوی مدل یا برند"
          >
            <label htmlFor="home-search">مدل یا برند خاصی در ذهن داری؟</label>
            <div>
              <Search size={20} aria-hidden="true" />
              <input
                id="home-search"
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="مثلاً Nike Pegasus"
                maxLength={200}
              />
              <button type="submit" aria-label="جستجو در کاتالوگ">
                <ArrowUpLeft size={21} />
              </button>
            </div>
          </form>
        </div>
      </section>

      <section
        className="home-finder-section"
        aria-labelledby="home-finder-title"
      >
        <div className="home-finder-copy">
          <span className="home-eyebrow">
            <SlidersHorizontal size={17} aria-hidden="true" /> کفش مناسب من
          </span>
          <h2 id="home-finder-title">از نیازت شروع کن.</h2>
          <p>
            کاربرد، فضای جلوی پا، وزن و حس فوم را مشخص کن؛ گزینه‌هایی را ببین که
            به انتخابت نزدیک‌ترند.
          </p>
          <Link to="/finder" className="home-outline-button">
            پیدا کردن کفش من <ArrowUpLeft size={18} aria-hidden="true" />
          </Link>
        </div>
        <div className="home-finder-sample">
          <span className="home-sample-caption">
            پیش‌نمایش معیارها · انتخاب در مرحلهٔ بعد
          </span>
          <dl>
            <div>
              <dt>
                <Footprints size={18} aria-hidden="true" /> کاربرد
              </dt>
              <dd>دویدن، پیاده‌روی یا روزمره</dd>
            </div>
            <div>
              <dt>
                <MoveHorizontal size={18} aria-hidden="true" /> فضای جلوی پا
              </dt>
              <dd>جمع‌وجور تا جادار</dd>
            </div>
            <div>
              <dt>وزن</dt>
              <dd>سبک یا متعادل</dd>
            </div>
            <div>
              <dt>حس فوم</dt>
              <dd>نرم تا سفت</dd>
            </div>
          </dl>
        </div>
      </section>

      <div ref={comparison} className="home-comparison-slot">
        {nearComparison && shoes.length >= 2 ? (
          <Suspense
            fallback={
              <div className="home-comparison-loading" role="status">
                در حال آماده‌سازی مقایسه…
              </div>
            }
          >
            <ComparisonPreview shoes={shoes.slice(0, 2)} />
          </Suspense>
        ) : (
          <div className="home-comparison-loading">
            {featured.isError ? (
              <Link to="/compare">انتخاب مدل برای مقایسه</Link>
            ) : (
              "دو مدل، کنار هم؛ تفاوت‌ها روشن‌تر می‌شوند."
            )}
          </div>
        )}
      </div>
    </div>
  );
}
