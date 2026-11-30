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
  "all-day wear": "روزمره",
};
export function display(value: unknown): string {
  if (Array.isArray(value)) return value.map(display).join("، ");
  if (value && typeof value === "object")
    return Object.entries(value)
      .filter(([k]) => !k.endsWith("exclusive"))
      .map(([k, v]) => `${labels[k] ?? k}: ${display(v)}`)
      .join("، ");
  return values[String(value)] ?? String(value ?? "نامشخص");
}
