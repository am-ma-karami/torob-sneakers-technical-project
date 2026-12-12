import { Link } from "react-router-dom";
import type { Offer } from "../lib/types";
import { offerQualityLine } from "../lib/quality";

export function OfferQualityPreview({
  offer,
  href,
}: {
  offer: Offer;
  href: string;
}) {
  const text = offerQualityLine(offer);
  return (
    <div className="offer-quality-preview">
      {text && <span>{text}</span>}
      {offer.price_comparison?.quality_hypothesis && (
        <small className="price-quality-hypothesis">
          {offer.price_comparison.quality_hypothesis.label} · برآورد احتمالی
          قیمت
        </small>
      )}
      <Link to={href}>شواهد کیفیت</Link>
    </div>
  );
}
