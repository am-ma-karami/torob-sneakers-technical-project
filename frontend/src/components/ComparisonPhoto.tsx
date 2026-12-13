import mediaData from "../lib/featuredMedia.json";
import { ProductImage } from "./Shared";

const media = mediaData as Record<string, (typeof mediaData)["40586"]>;

/** Tight existing cutouts only for their exact mapped edition/color; never stretch photos. */
export function ComparisonPhoto({
  shoeId,
  variantKey,
  src,
  name,
  modelImage,
}: {
  shoeId: number;
  variantKey?: string;
  src?: string | null;
  name: string;
  modelImage?: string | null;
}) {
  const asset = media[String(shoeId)];
  const matched = asset && (!variantKey || variantKey === asset.variant_key);
  return (
    <div className={`comparison-photo ${matched ? "is-cutout" : ""}`}>
      <ProductImage
        key={matched ? asset.src : src}
        src={matched ? asset.src : src}
        name={name}
        exactVariant={!!variantKey}
        fallbacks={variantKey ? [] : [src, modelImage]}
      />
    </div>
  );
}
