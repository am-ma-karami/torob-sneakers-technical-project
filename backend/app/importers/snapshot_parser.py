"""Conservative structured product observations. No network, SQL or AI."""

import json
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from urllib.parse import urlsplit

from app.importers.quality_pages import ProductFacts


def title_key(value):
    value = unicodedata.normalize("NFKC", value).translate(str.maketrans("يىك", "ییک"))
    return " ".join(re.sub(r"[^\w]+", " ", value.casefold()).split())


def page_key(url):
    parts = urlsplit(url)
    return (parts.hostname or "").removeprefix("www."), parts.path.rstrip("/")


class StructuredPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.parts = None
        self.variations = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.parts = []
        if tag == "form" and "variations_form" in attrs.get("class", "").split():
            try:
                value = json.loads(attrs.get("data-product_variations", "null"))
                if isinstance(value, list):
                    self.variations.extend(value[:500])
            except (ValueError, RecursionError):
                pass

    def handle_data(self, value):
        if self.parts is not None:
            self.parts.append(value)

    def handle_endtag(self, tag):
        if tag == "script" and self.parts is not None:
            if len(self.scripts) < 50:
                self.scripts.append("".join(self.parts))
            self.parts = None


def products(value, depth=0):
    if depth > 16:
        return
    if isinstance(value, list):
        for item in value[:500]:
            yield from products(item, depth + 1)
    elif isinstance(value, dict):
        kind = value.get("@type", [])
        if kind == "Product" or isinstance(kind, list) and "Product" in kind:
            yield value
        else:
            for key in ["@graph", "mainEntity", "hasVariant", "itemListElement", "item"]:
                yield from products(value.get(key), depth + 1)


def parse_snapshot(body, url):
    if len(body.encode()) > 2_000_000:
        raise ValueError("page_too_large")
    facts = ProductFacts()
    facts.feed(body)
    title = next((h for h in facts.headings if h), "")
    if not title:
        raise ValueError("missing_product_heading")
    parser = StructuredPage()
    parser.feed(body)
    observed = []
    for script in parser.scripts:
        try:
            nodes = list(products(json.loads(script)))
        except (ValueError, RecursionError):
            continue
        for product in nodes:
            offers = product.get("offers", [])
            if isinstance(offers, dict):
                offers = [offers]
            for offer in offers if isinstance(offers, list) else []:
                if not isinstance(offer, dict) or offer.get("@type") not in ("Offer", ["Offer"]):
                    continue  # Aggregate/range prices are not a reviewed listing price.
                source_url = offer.get("url") or product.get("url") or product.get("@id", "").split("#")[0]
                if source_url and page_key(source_url) != page_key(url):
                    continue
                brand = product.get('brand', '')
                if isinstance(brand, dict):
                    brand = brand.get('name', '')
                prefixes = [title_key(title)]
                if isinstance(brand, str) and title_key(brand):
                    prefixes.append(title_key(brand + ' ' + title))
                name = title_key(product.get('name', ''))
                if not any(name == prefix or name.startswith(prefix + ' ') for prefix in prefixes):
                    continue
                try:
                    if isinstance(offer.get("price"), bool):
                        continue
                    price = Decimal(str(offer.get("price")))
                    if not price.is_finite() or price <= 0:
                        continue
                except InvalidOperation:
                    continue
                currency = offer.get("priceCurrency")
                if not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency):
                    continue
                status = str(offer.get("availability", "")).rsplit("/", 1)[-1]
                stock = {"InStock": "in_stock", "OutOfStock": "out_of_stock", "SoldOut": "out_of_stock"}.get(
                    status, "unknown"
                )
                observed.append(
                    dict(price=price, currency=currency, availability=stock, sku=product.get("sku"))
                )
    if not observed:
        raise ValueError("no_scoped_product_offer")
    active = [o for o in observed if o["availability"] == "in_stock"]
    priced = active or observed
    amounts = {(o["price"], o["currency"]) for o in priced}
    if len(amounts) != 1:
        raise ValueError("ambiguous_variant_prices")
    price, currency = next(iter(amounts))
    stock = (
        "in_stock"
        if active
        else "out_of_stock"
        if all(o["availability"] == "out_of_stock" for o in observed)
        else "unknown"
    )
    skus = {str(o["sku"]) for o in observed if o.get("sku")}
    labels: list[str] = []
    for variant in parser.variations:
        if (
            not isinstance(variant, dict)
            or variant.get("is_in_stock") is not True
            or variant.get("variation_is_active") is not True
        ):
            continue
        attrs = variant.get("attributes", {})
        if isinstance(attrs, dict):
            labels.extend(
                str(v) for k, v in attrs.items() if "size" in k and isinstance(v, (str, int)) and str(v)
            )
    return dict(
        product_title=title,
        price=str(price),
        currency=currency,
        availability=stock,
        source_sku=next(iter(skus)) if len(skus) == 1 else None,
        sizes_available_raw=sorted(set(labels)),
        inventory=[],
        product_text=facts.product_text,
    )
