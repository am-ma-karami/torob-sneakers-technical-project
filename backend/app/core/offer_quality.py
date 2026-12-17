"""Conservative product-scoped declaration extraction; price never proves origin."""
import re
from datetime import datetime, timedelta, timezone

VERSION = "seller-quality-v2"


def normalized(value):
    return re.sub(r"\s+", " ", value.translate(str.maketrans("يك\u200c", "یک ")).lower()).strip()


def extract_quality(product_text):
    found = set()
    evidence = []
    countries = set()
    # Keep attribute rows separate: no country association across unrelated paragraphs.
    for raw in re.split(r"[\n;؛]+", product_text):
        line = normalized(raw)
        if not line:
            continue
        categories = set()
        for category, pattern in [
            ("master_quality", r"مستر\s*(?:کوالیتی|کوآلیتی|ویتنامی|چینی)|\bmaster\s*quality\b"),
            ("high_copy", r"های\s*کپی|\bhigh[ -]?copy\b|\breplica\b"),
        ]:
            for match in re.finditer(pattern, line):
                before, after = line[:match.start()], line[match.end():]
                if not re.search(r"(?:غیر|not)\s*$", before) and not re.match(r"\s*(?:نیست|نمی باشد)\b", after):
                    categories.add(category)
        # A named adidas Originals collection is not an authenticity declaration.
        original = re.search(r"(?:کیفیت|اصالت|وضعیت)\s*[:：-]?\s*(?:اورجینال|ارجینال|اصل|original)\b|(?:محصول|کفش|کتونی|کتانی)\s+(?:اورجینال|اصل)\b|تضمین\s+اصالت|\bgenuine\b", line)
        negated = re.search(r"غیر\s*(?:اصل|اورجینال)|(?:اصل|اورجینال)\s*(?:نیست|نمی\s*باشد)|not\s+(?:original|genuine)", line)
        if original and not negated:
            categories.add("original")
        if re.search(r"تولید\s*(?:داخل|ایران)|ساخت\s*ایران", line):
            categories.add("other")
        if categories:
            found.update(categories)
            evidence.append(raw.strip()[:500])
        # Manufacturing/replica origin, not seller market or a brand's home country.
        origin = bool(re.search(r"\b(?:ساخت|تولید)\b|کشور\s*(?:سازنده|تولید)|محصول\s+کشور|made\s+in", line))
        replica = bool(categories & {"high_copy", "master_quality"})
        if origin or replica:
            for country, pattern in [("VN", r"ویتنام(?:ی)?|\bvietnam\b"), ("CN", r"چین(?:ی)?|\bchina\b"),
                                     ("IR", r"ایران|\biran\b"), ("TR", r"ترکیه|\bturkey\b"),
                                     ("ID", r"اندونزی|\bindonesia\b"), ("US", r"آمریکا|امریکا|\busa\b"),
                                     ("TH", r"تایلند|\bthailand\b"), ("KH", r"کامبوج|\bcambodia\b"),
                                     ("IN", r"هند|\bindia\b"), ("BD", r"بنگلادش|\bbangladesh\b"),
                                     ("MY", r"مالزی|\bmalaysia\b"), ("TW", r"تایوان|\btaiwan\b"),
                                     ("IT", r"ایتالیا|\bitaly\b"), ("DE", r"آلمان|\bgermany\b")]:
                for match in re.finditer(r"(?<!\w)(?:" + pattern + r")(?!\w)", line):
                    before, after = line[:match.start()], line[match.end():]
                    shipping = re.search(r"(?:ارسال|فروشگاه|واردات|خرید|برند)\s*(?:[:：-]\s*)?(?:از\s+)?$", before)
                    negated_country = re.match(r"\s*(?:نیست|نمی باشد)\b", after)
                    if not shipping and not negated_country:
                        countries.add(country)
            if origin and raw.strip()[:500] not in evidence:
                evidence.append(raw.strip()[:500])
    category = next(iter(found)) if len(found) == 1 else "conflicting" if found else "unknown"
    return dict(category=category, country=next(iter(countries)) if len(countries) == 1 else None,
                evidence=evidence[:8], basis="seller_product_statement" if found else "not_stated")


def reviewed_declaration(row, offer_url, now=None):
    """Shared source-fact eligibility for presentation and deterministic SQL key selection."""
    now=now or datetime.now(timezone.utc)
    if row is None or row.payload.get('source_url')!=offer_url:
        return {'category':'unknown'}
    if row.captured_at>now+timedelta(minutes=5) or row.payload.get('identity_reviewed') is not True:
        return {'category':'unknown'}
    return dict(**extract_quality(row.payload['product_text']),source_url=offer_url,
                captured_at=row.captured_at,stale=row.captured_at<now-timedelta(days=7))
