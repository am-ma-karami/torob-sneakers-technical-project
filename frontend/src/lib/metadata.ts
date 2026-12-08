export const defaultDescription = "کشف و مقایسه کفش با اندازه‌گیری‌های واقعی، مشخصات مستند و شواهد قیمت فروشگاه‌ها.";

export function pageMetadata(path: string, indexable: boolean, description?: string) {
  let canonical = document.querySelector<HTMLLinkElement>('link[rel="canonical"]');
  const origin = canonical ? new URL(canonical.href).origin : location.origin;
  if (!canonical) {
    canonical = document.createElement("link");
    canonical.rel = "canonical";
    document.head.append(canonical);
  }
  canonical.href = origin + path;
  const meta = (name: string, content: string) => {
    let node = document.querySelector<HTMLMetaElement>(`meta[name="${name}"]`);
    if (!node) {
      node = document.createElement("meta");
      node.name = name;
      document.head.append(node);
    }
    node.content = content;
  };
  meta("robots", indexable ? "index,follow" : "noindex,follow");
  if (description) meta("description", description);
}
