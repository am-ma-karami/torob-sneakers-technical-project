import { useEffect } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, ApiError } from "../lib/api";
import { pageMetadata } from "../lib/metadata";
import type { Shoe } from "../lib/types";
import { ErrorState, Loading } from "../components/Shared";
import { StoreOffers } from "../components/StoreOffers";

export function QualityEvidence() {
  const { slug } = useParams();
  const [params] = useSearchParams();
  const query = useQuery({
    queryKey: ["shoe", slug],
    queryFn: ({ signal }) => api<Shoe>(`/shoes/${slug}`, signal),
  });
  const name = query.data?.summary.name;
  useEffect(() => {
    document.title = name ? `شواهد ${name} | راد` : "شواهد کیفیت و قیمت | راد";
    pageMetadata(`/shoes/${slug}/evidence`, false);
  }, [name, slug]);
  if (query.isPending) return <Loading />;
  if (
    query.isError &&
    query.error instanceof ApiError &&
    query.error.status === 404
  )
    return (
      <div className="state-panel">
        <h1>این کفش پیدا نشد.</h1>
        <Link to="/shoes">کاتالوگ کفش</Link>
      </div>
    );
  if (query.isError) return <ErrorState retry={() => query.refetch()} />;
  const market = params.get("market");
  const page = Number(params.get("page") || 1);
  const offer = params.get("offer") || "";
  return (
    <>
      <header className="evidence-page-heading">
        <Link to={`/shoes/${query.data.slug}#stores`} className="text-link">
          بازگشت به قیمت و مشخصات کفش
        </Link>
        <h1>
          شواهد کیفیت و قیمت <bdi>{name}</bdi>
        </h1>
        <p>
          گفتهٔ فروشنده، تحلیل قیمت و حدس AI جدا هستند. قیمت یا عکس به‌تنهایی
          اصالت و درجهٔ کپی را ثابت نمی‌کند؛ اندازه‌های آزمایشگاهی مربوط به مدل
          مرجع اصلی‌اند.
        </p>
      </header>
      <StoreOffers
        slug={query.data.slug}
        evidence
        initialMarket={
          market === "iran" || market === "foreign" ? market : "all"
        }
        initialPage={
          Number.isInteger(page) && page >= 1 && page <= 10000 ? page : 1
        }
        focusOfferKey={/^[a-f0-9]{64}$/.test(offer) ? offer : undefined}
      />
    </>
  );
}
