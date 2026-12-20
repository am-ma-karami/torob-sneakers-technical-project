"""Bounded primary-page audit. Produces review candidates, never auto-imports claims."""

import hashlib
import ipaddress
import json
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urlsplit

import httpx

from app.core.commerce import retailer_url
from app.core.offer_quality import extract_quality
from app.core.outbound import read_source

VOID = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}


class ProductFacts(HTMLParser):
    """Only a product heading and product attributes; never recommendations/footer."""

    def __init__(self):
        super().__init__()
        self.stack: list[tuple[str, bool, bool]] = []
        self.lines: list[str] = []
        self.title: list[str] = []
        self.headings: list[str] = []
        self.heading_parts: list[str] | None = None
        self.box_depth: int | None = None
        self.box_parts: list[str] = []
        self.spec_depth: int | None = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        classes = values.get("class", "").split()
        blocked = tag in {"script", "style", "nav", "footer", "noscript"} or bool(
            set(classes) & {"related", "upsells", "cross-sells"}
        )
        active = values.get("id") == "tab-description" or tag == "h1" or bool(
            set(classes)
            & {
                "woocommerce-product-attributes",
                "shop_attributes",
                "woocommerce-product-details__short-description",
                "woocommerce-Tabs-panel--description",
                "bakala-product-specifications-list",
            }
        )
        if tag in VOID:
            if tag == "br":
                self.lines.append("\n")
            return
        self.stack.append((tag, active, blocked))
        if "elementor-icon-box-content" in classes and self.title and not any(b for _, _, b in self.stack):
            self.box_depth = len(self.stack)
            self.box_parts = []
        if "bakala-product-specifications-list" in classes:
            self.spec_depth = len(self.stack)
        if tag in {"h1", "h2", "h3", "li", "tr"} or (tag == "p" and self.spec_depth is None):
            self.lines.append("\n")
        if tag == "h1":
            self.heading_parts = []

    def handle_endtag(self, tag):
        in_spec = self.spec_depth is not None
        if self.spec_depth == len(self.stack) and tag == "ul":
            self.spec_depth = None
        if tag == "h1" and self.heading_parts is not None:
            self.headings.append(" ".join(" ".join(self.heading_parts).split()))
            self.heading_parts = None
        if self.box_depth == len(self.stack) and tag == "div":
            statement = " ".join(" ".join(self.box_parts).split())
            if statement.startswith("ضمانت اصالت محصول") and "این محصول" in statement:
                self.lines.extend(["\n", statement, "\n"])
            self.box_depth = None
            self.box_parts = []
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break
        if tag in {"h1", "h2", "h3", "li", "tr"} or (tag == "p" and not in_spec):
            self.lines.append("\n")

    def handle_data(self, data):
        if any(blocked for _, _, blocked in self.stack):
            return
        if self.box_depth is not None:
            self.box_parts.append(data)
        if any(active for _, active, _ in self.stack):
            self.lines.append(data.strip() + " ")
        if any(tag == "h1" for tag, _, _ in self.stack):
            self.title.append(data.strip())
            if self.heading_parts is not None:
                self.heading_parts.append(data.strip())

    @property
    def product_text(self):
        return "\n".join(" ".join(line.split()) for line in "".join(self.lines).splitlines() if line.strip())[
            :12000
        ]


def audit_pages(offers, directory, fetch=None):
    """At most 4 concurrent requests / 1 per retailer; no redirects, retries or mutations."""
    directory.mkdir(parents=True, exist_ok=True)
    locks = {o["retailer_id"]: threading.Lock() for o in offers}
    failures = dict.fromkeys(locks, 0)
    clients: dict[str, httpx.Client] = {}

    def download(offer):
        deadline = time.monotonic() + 30
        url = retailer_url(offer["url"], offer["source"], offer["retailer_id"])
        host = urlsplit(url).hostname
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
            raise ValueError("non_public_source_address")
        # Trusted operator-managed domains only. No user URL/redirect/proxy authority.
        with clients[offer["retailer_id"]].stream("GET", url) as response:
            response.raise_for_status()
            if response.status_code != 200 or "html" not in response.headers.get("content-type", ""):
                raise ValueError("not_product_html")
            body = read_source(response, limit=2_000_000, deadline=deadline)
            return body.decode("utf-8", errors="replace")

    def inspect(offer):
        candidate = dict(
            shoe_id=offer["shoe_id"], offer_key=offer["key"], source_url=offer["url"], identity_reviewed=False
        )
        try:
            with locks[offer["retailer_id"]]:
                if failures[offer["retailer_id"]] >= 3:
                    return dict(capture=candidate, status="source_unavailable")
                body = (fetch or download)(offer)
                time.sleep(0.1)
            captured_at = datetime.now(timezone.utc).isoformat()
            (directory / (offer["key"] + ".html")).write_text(body)
            parser = ProductFacts()
            parser.feed(body)
            candidate.update(captured_at=captured_at, product_text=parser.product_text)
            return dict(
                capture=candidate,
                status="needs_identity_review",
                page_title=" ".join(parser.title)[:2000],
                page_hash=hashlib.sha256(body.encode()).hexdigest(),
                proposed=extract_quality(parser.product_text),
            )
        except Exception as error:
            with locks[offer["retailer_id"]]:
                failures[offer["retailer_id"]] += 1
            # Never persist arbitrary HTTP exception strings (URLs can contain query secrets).
            return dict(capture=candidate, status="unreachable", error=type(error).__name__)

    with ExitStack() as resources:
        if fetch is None:
            for retailer in locks:
                clients[retailer] = resources.enter_context(httpx.Client(
                    timeout=12, follow_redirects=False, trust_env=False,
                    headers={"User-Agent": "RAD/0.1 product-evidence-audit", "Accept-Encoding": "gzip, deflate"},
                ))
        handle = resources.enter_context((directory / "audit.jsonl").open("w"))
        pool = resources.enter_context(ThreadPoolExecutor(max_workers=4))
        counts = {"listed": 0, "needs_identity_review": 0, "unreachable": 0, "source_unavailable": 0}
        for result in pool.map(inspect, offers):
            handle.write(json.dumps(result, ensure_ascii=False) + "\n")
            handle.flush()
            counts["listed"] += 1
            counts[result["status"]] += 1
    return counts
