export const labels: Record<string, string> = {
  brand: "برند",
  category: "کاربری",
  weight_min: "حداقل وزن",
  weight_max: "حداکثر وزن",
  drop_min: "حداقل دراپ",
  drop_max: "حداکثر دراپ",
  weight: "ترجیح وزن",
  width: "فضای جلوی پا",
  cushion: "حس فوم",
  surface: "مسیر",
  usage: "کاربرد",
  breathability: "تنفس‌پذیری",
  durability: "دوام زیره",
  flexibility: "انعطاف",
  cushioning: "جذب ضربه",
  numeric_range: "بازهٔ عددی",
};
const values: Record<string, string> = {
  light: "سبک",
  balanced: "متعادل",
  wide: "جادار",
  regular: "متوسط",
  soft: "نرم",
  firm: "سفت",
  road: "آسفالت",
  trail: "طبیعت",
  jogging: "دویدن روزانه",
  walking: "پیاده‌روی",
  treadmill: "تردمیل",
  hiking: "طبیعت‌گردی",
  gym: "باشگاه",
  high: "بیشتر",
  "running-shoes": "دویدن",
  "walking-shoes": "پیاده‌روی",
  "hiking-shoes": "طبیعت‌گردی",
  "hiking-boots": "بوت کوهنوردی",
  "hiking-sandals": "صندل طبیعت‌گردی",
  "training-shoes": "تمرین",
  "basketball-shoes": "بسکتبال",
  "tennis-shoes": "تنیس",
  "track-spikes": "دو و میدانی",
  "cross-country-shoes": "دو صحرانوردی",
  sneakers: "روزمره",
  "all-day wear": "روزمره",
};
// Old saved sessions may still contain these provider descriptions. Translate only
// these complete phrases; preserve mixed/unknown clauses instead of hiding details.
export function displayUnsupported(text: string): string {
  return /^(?:(?:a|an)\s+)?(?:low(?:er)?\s+price|low\s+cost|affordable\s+price|cheap(?:\s+price)?)\.?$/i.test(
    text.trim(),
  )
    ? "قیمت پایین"
    : text;
}
export function display(value: unknown): string {
  if (Array.isArray(value)) return value.map(display).join("، ");
  if (value && typeof value === "object")
    return Object.entries(value)
      .filter(([k]) => !k.endsWith("exclusive"))
      .map(([k, v]) => `${labels[k] ?? k}: ${display(v)}`)
      .join("، ");
  return values[String(value)] ?? String(value ?? "نامشخص");
}
