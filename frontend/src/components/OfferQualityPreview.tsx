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
      <Link to={href}>شواهد و جزئیات</Link>
    </div>
  );
}
