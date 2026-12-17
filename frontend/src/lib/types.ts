export type Metric = {
  value: number;
  unit: string;
  source: string;
  source_url?: string;
  origin: string;
  methodology_version?: string;
  method_version?: string;
  test_size_raw?: string;
  confidence?: number;
  uncertain?: boolean;
  photos_min?: number;
  photos_max?: number;
  reference_length_mm?: number;
};
export type DetailedSummary = {
  quality_summary?: QualitySummary;
  shoe_id: number;
  slug: string;
  name: string;
  brand: string;
  family: string;
  categories: string[];
  variants_count: number;
  image_url: string | null;
  catalog_image_url?: string | null;
  colors?: string[];
  release_year: number | null;
  weight_g: number | null;
  msrp_usd: number | null;
  runrepeat_score: number | null;
  solehunt_score: number | null;
  heel_stack_mm: number | null;
  forefoot_stack_mm: number | null;
  drop_mm: number | null;
  interior_forefoot_width_mm: number | null;
  toebox_width_mm: number | null;
  toebox_height_mm: number | null;
  toe_rocker_pct: number | null;
  toe_tip_height_mm: number | null;
  heel_bevel_pct: number | null;
  heel_bevel_height_mm: number | null;
  midsole_width_forefoot_mm: number | null;
  midsole_width_heel_mm: number | null;
  geometry_status: string;
  plate: string | null;
  foam: string | null;
  upper_material: string | null;
  outsole_material: string | null;
  reference_price?: ReferencePrice | null;
  shopping_evidence?: {
    minimum_toman: string | null;
    observed_at: string | null;
    eligible_snapshots: number;
    registered_links: number;
  };
  pros: string | null;
  cons: string | null;
  terrain: string | null;
  uses: string | null;
  arch_support: string | null;
  fit_label: string | null;
  fit_note: string | null;
  size_fit_votes: number | null;
  tested_size_raw: string | null;
  width_options: Record<string, string> | null;
  removable_insole: boolean | null;
  reflective: boolean | null;
  [key: string]: unknown;
};
// The paginated catalog intentionally omits full detail and provenance fields.
export type Summary = Pick<
  DetailedSummary,
  | "shoe_id"
  | "slug"
  | "name"
  | "brand"
  | "family"
  | "categories"
  | "variants_count"
  | "catalog_image_url"
  | "image_url"
  | "colors"
  | "release_year"
  | "weight_g"
  | "msrp_usd"
  | "runrepeat_score"
  | "heel_stack_mm"
  | "forefoot_stack_mm"
  | "drop_mm"
  | "geometry_status"
> & {
  selected_colorway?: unknown;
  reference_price?: ReferencePrice | null;
  shopping_evidence?: DetailedSummary["shopping_evidence"];
  quality_summary?: QualitySummary;
};
export type QualitySummary = {
  price_signals?: string[];
  status: "declared" | "mixed" | "unknown";
  scope: "iran_listings";
  authentication: "unverified";
  categories: {
    category: Exclude<QualityCategory, "unknown" | "conflicting">;
    listings: number;
  }[];
  total_listings: number;
  unknown_listings: number;
  conflicting_listings: number;
  stale_listings: number;
  disclaimer: string;
};
export type Variant = {
  key: string;
  name: string;
  colors: string[];
  image_url: string | null;
  source: string;
  source_id: number;
};
export type Offer = {
  total_price_toman?:number|null;
  shipping_cost_toman?:number|null;
  return_policy_url?:string|null;
  return_window_days?:number|null;
  delivery_days_max?:number|null;
  key: string;
  variant_key: string | null;
  retailer: string;
  price: number | null;
  currency: string | null;
  country: string | null;
  url: string;
  snapshot: string | null;
  source: string;
  colorway: string | null;
  market?: "iran" | "foreign" | null;
  price_toman?: number | null;
  conversion?: StoreConversion | null;
  checked_at?: string | null;
  availability?: "in_stock" | "out_of_stock" | "unknown";
  freshness?: "fresh" | "expired" | "unknown";
  url_type?: "direct_product" | "partner_redirect" | "model_listing" | null;
  source_quality?: {
    category: "original" | "unknown";
    basis:
      "official_brand" | "store_authenticity_policy" | "insufficient_evidence";
    authentication: "unverified";
    source_url: string | null;
    listing_target: string | null;
    reviewed_on: string | null;
    message: string;
  };
  quality?: SellerQuality;
  price_comparison?: {
    quality_hypothesis?: {
      category: "possible_replica";
      basis: "observed_price_discrepancy_v1";
      confidence: "uncalibrated";
      authentication: "unverified";
      label: string;
      message: string;
    } | null;
    status: "available" | "insufficient_data";
    retailers: number;
    listing_price_toman: number | null;
    reference_median_toman: number | null;
    ratio: number | null;
    signal: string | null;
    message: string;
    caveat?: string | null;
    comparison_scope?: "mapped_variant" | "model_level_size_color_unverified";
    references_truncated?: boolean;
    references?: {
      retailer: string;
      store_group: string;
      source_url: string | null;
      currency: string;
      price_amount: string;
      price_toman: number;
      checked_at: string;
      expires_at: string;
      manufacturer_sku?: string | null;
    }[];
    fx?: {
      currency: string;
      source: string;
      source_url: string;
      fetched_at: string;
      rate_toman_per_unit: string;
    }[];
  } | null;
  store_product_title?: string | null;
};
export type QualityCategory =
  | "original"
  | "master_quality"
  | "high_copy"
  | "other"
  | "unknown"
  | "conflicting";
export type SellerQuality = {
  category: QualityCategory;
  basis: "seller_product_statement" | "not_stated";
  country: string | null;
  evidence: string[];
  source_url: string | null;
  captured_at: string | null;
  stale: boolean;
  disclaimer: string;
  authentication?: "unverified";
};
export type QualityEstimate = {
  status: "estimated" | "insufficient_data" | "unavailable" | "seller_declared";
  category: Exclude<QualityCategory, "other" | "conflicting">;
  message: string;
  model: string | null;
  inputs: {
    listing_price_toman?: number;
    reference_median_toman?: number;
    reference_msrp_toman?: number;
    reference_msrp_usd?: number;
  };
};
export type StoreConversion = {
  kind: "native_toman" | "rial_to_toman" | "free_market";
  rate_toman_per_unit: string;
  source?: string | null;
  source_url?: string | null;
  source_time_label?: string | null;
  fetched_at?: string | null;
  stale: boolean;
};
export type StoreOffersResult = {
  shoe_id?: number;
  items: Offer[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
  market_counts: Record<string, number>;
};
export type Shoe = {
  reviews_fa?: { pros: string[]; cons: string[] };
  reference_price?: ReferencePrice | null;
  shoe_id: number;
  slug: string;
  summary: DetailedSummary;
  media?: { images?: string[] };
  metrics: Record<string, Metric>;
  variants: Variant[];
  offers: Offer[];
  visualization: {
    reference_length_mm: number;
    side_profile: Record<string, number | string | null>;
    fit_section: Record<string, unknown>;
    top_outline: Record<string, unknown>;
  };
  sources: {
    name: string;
    url: string;
    license?: string;
    attribution?: string;
    extracted_at?: string;
    dataset_version?: string;
  }[];
  quality_flags: string[];
  construction: Record<string, unknown>;
  scores: {
    runrepeat: { overall: number | null; usage: Record<string, number> };
    solehunt: Record<string, number | boolean | null>;
    geometry: Record<string, number | null>;
  };
  fit: {
    size_chart: Record<string, unknown>[];
    brand_specs: Record<string, unknown>;
    solehunt: Record<string, unknown>;
    width_variants: Record<string, unknown>[];
  };
  solehunt_source_specific: Record<string, unknown>;
};
export type CatalogResult = {
  items: Summary[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
};
export type FacetOption = { value: string; label: string; count: number };
export type FacetResult = {
  groups: Record<string, FacetOption[]>;
  count_mode: string;
  price_basis: string;
};
export type Taxonomy = {
  categories: FacetOption[];
  brands: FacetOption[];
  total: number;
};
export type FinderPrefs = {
  category: string;
  brands: string[];
  weight_max: number | null;
  drop_max: number | null;
  width: "any" | "regular" | "wide";
  weight: "any" | "light" | "balanced";
  cushion: "any" | "soft" | "firm";
};
export type FinderResult = {
  total: number;
  items: {
    shoe: Summary;
    points: number;
    reasons: string[];
    unknown: string[];
    checks: {
      key: "width" | "weight" | "cushion";
      state: "match" | "miss" | "unknown";
      value: number | null;
      unit: string | null;
    }[];
  }[];
  rules: Record<string, unknown>;
};

export type ReferencePrice = {
  amount_toman: number;
  kind: string;
  original_amount: number;
  original_currency: string;
  rate_toman_per_usd: number;
  rate_at: string;
};
export type FeaturedShoe = Summary & {
  foam: string | null;
  plate: string | null;
};
export type ScoreDistribution = {
  bins: number[];
  range: number[];
  population_size: number;
  selected: number;
  percentile: number;
  method: string;
};
export type ScoreContext = {
  category: string;
  rows: {
    key: string;
    value: number;
    unit: string;
    distribution: ScoreDistribution | null;
  }[];
  population_definition: string;
};
