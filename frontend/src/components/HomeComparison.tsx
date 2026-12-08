import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ArrowUpLeft, Columns3 } from "lucide-react";
import { api } from "../lib/api";
import type { FeaturedShoe, Shoe } from "../lib/types";
import { value } from "../lib/format";
import { ComparisonPhoto } from "./ComparisonPhoto";
import { comparisonUrl } from "./ComparisonTray";
import photos from "./shoe-studio/photos.json";
const albums: Record<number, { shots: { src: string }[] }> = photos;

const rows = [
  { key: "weight_g", label: "وزن" },
  { key: "drop_mm", label: "دراپ" },
  { key: "heel_stack_mm", label: "ارتفاع پاشنه" },
];
export function HomeComparison({ shoes }: { shoes: FeaturedShoe[] }) {
  const ids = shoes.map((shoe) => shoe.shoe_id);
  const query = useQuery({
    queryKey: ["home-comparison", ids],
    queryFn: ({ signal }) =>
      api<{ items: Shoe[] }>(
        "/compare?" + ids.map((id) => "ids=" + id).join("&"),
        signal,
      ),
    staleTime: 600000,
  });
  return (
    <section className="home-comparison" aria-labelledby="home-compare-title">
      <div className="home-section-heading">
        <div>
          <span className="home-eyebrow">
            <Columns3 size={17} aria-hidden="true" /> انتخاب، با دیدن تفاوت‌ها
          </span>
          <h2 id="home-compare-title">از کنار هم دیدن، مطمئن‌تر انتخاب کن.</h2>
        </div>
        <Link to={comparisonUrl(shoes)} className="home-outline-button">
          مقایسه این دو مدل <ArrowUpLeft size={18} aria-hidden="true" />
        </Link>
      </div>
      <div className="home-compare-products">
        {shoes.map((shoe) => (
          <Link key={shoe.shoe_id} to={`/shoes/${shoe.slug}`}>
            <ComparisonPhoto
              shoeId={shoe.shoe_id}
              src={
                albums[shoe.shoe_id]?.shots[0]?.src ??
                shoe.catalog_image_url ??
                shoe.image_url
              }
              name={shoe.name}
            />
            <span dir="ltr">{shoe.name}</span>
          </Link>
        ))}
      </div>
      {query.isError ? (
        <div className="home-comparison-error">
          <p>اندازه‌گیری‌ها بارگیری نشدند.</p>
          <button type="button" onClick={() => query.refetch()}>
            تلاش دوباره
          </button>
        </div>
      ) : (
        <table className="home-compare-table">
          <caption className="sr-only">
            مقایسهٔ مشخصات ثبت‌شدهٔ دو مدل منتخب
          </caption>
          <thead>
            <tr>
              <th scope="col">مشخصه</th>
              {shoes.map((shoe) => (
                <th key={shoe.shoe_id} scope="col">
                  <bdi dir="ltr">{shoe.name}</bdi>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(({ key, label }) => {
              const metrics = shoes.map(
                (shoe) =>
                  query.data?.items.find(
                    (item) => item.shoe_id === shoe.shoe_id,
                  )?.metrics[key],
              );
              const [a, b] = metrics;
              const sameMethod =
                a &&
                b &&
                a.unit === b.unit &&
                a.source === b.source &&
                a.origin === b.origin &&
                a.test_size_raw === b.test_size_raw &&
                (a.methodology_version ?? a.method_version) ===
                  (b.methodology_version ?? b.method_version);
              const different =
                a?.value != null &&
                b?.value != null &&
                a.unit === b.unit &&
                a.value !== b.value;
              return (
                <tr key={key} className={different ? "has-difference" : ""}>
                  <th scope="row">
                    {label}
                    {different && !sameMethod && (
                      <small className="home-method-note">
                        شرایط آزمون متفاوت
                      </small>
                    )}
                  </th>
                  {metrics.map((metric, i) => (
                    <td key={shoes[i].shoe_id}>
                      {query.isPending ? (
                        "در حال بارگیری…"
                      ) : metric?.value == null ? (
                        "ثبت نشده"
                      ) : (
                        <bdi dir="ltr">{value(metric.value, metric.unit)}</bdi>
                      )}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      <p className="home-comparison-note">
        تفاوت عددی به معنی برتری نیست. روش، منبع و سایز آزمون هر مدل را در
        مقایسهٔ کامل ببین. اندازهٔ تصاویر، مقیاس واقعی کفش‌ها نیست.
      </p>
    </section>
  );
}
