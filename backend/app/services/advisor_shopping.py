"""Read-only shopping evidence and price/preference Pareto ordering of retrieved cards."""

import re
from decimal import Decimal


def order_budget_candidates(items, summaries):
    """No fabricated price/score, no dropped IDs, no change to Match Score.

    Compare only the retrieved set. A card dominates another only when both have
    comparable match evidence and its observed price is no higher. Unknowns stay
    unknown; foreign/MSRP prices are never used as Iranian buying prices.
    """
    known = [x for x in items if summaries.get(x["product_id"], {}).get("minimum_toman") is not None]
    unknown = [x for x in items if x not in known]

    def price(x):
        return Decimal(summaries[x["product_id"]]["minimum_toman"])

    output = []
    while known:
        front = []
        for item in known:
            score = item.get("match_score")
            dominated = False
            for other in known:
                match = other.get("match_score")
                comparable = (score is None and match is None) or (
                    score is not None and match is not None and match >= score
                )
                better = price(other) < price(item) or (
                    score is not None and match is not None and match > score
                )
                if comparable and price(other) <= price(item) and better:
                    dominated = True
                    break
            if not dominated:
                front.append(item)
        # Equal pairs are never strictly dominated, so the loop always makes progress.
        output.extend(sorted(front, key=lambda x: (price(x), items.index(x))))
        known = [x for x in known if x not in front]
    return output + unknown


def annotate(session, result, source_text):
    from app.services.dataset_quality import store_summaries

    items = result.get("items", [])
    summaries = store_summaries(session, [x["product_id"] for x in items])
    for item in items:
        summary = summaries[item["product_id"]]
        item["shopping_evidence"] = dict(
            minimum_toman=summary["minimum_toman"],
            observed_at=summary["price_observed_at"],
            eligible_snapshots=summary["eligible_snapshots"],
            registered_links=summary["registered_links"],
        )
    if re.search(r"ارزان|ارزون|اقتصادی|\bcheap\b|\baffordable\b", source_text, re.I):
        result["items"] = order_budget_candidates(items, summaries)
        result["shopping_policy"] = "observed_price_match_pareto_retrieved_set_v1"
        result["shopping_notice"] = (
            "در میان همین گزینه‌های نزدیک، قیمت‌های معتبر داخلی و هم‌خوانی ترجیح‌ها بررسی شده‌اند؛ ارزان‌ترینِ کل بازار ادعا نمی‌شود. قیمت ناموجود صفر نیست. دوام آزمایشگاهی مربوط به نسخهٔ مرجع است، نه تأیید دوام نسخهٔ کپی فروشگاه."
        )
    return result
