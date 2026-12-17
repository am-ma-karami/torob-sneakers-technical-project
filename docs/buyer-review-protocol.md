# Independent buyer evaluation

These manually authored scenarios guide a separate human review. They are not
labelled purchases, unseen holdout cases, human-approved gold, or extra passing
AI tests. Keep all existing automated cases/splits and historical run records.
Reviewers must see the actual input, catalog facts, offer dates and resulting
recommendations. Prefer blind independent review before showing model/version or
engineering scores. Record disagreements rather than overriding another reviewer.

## Fixed rubric in the admin evaluation panel

- Top three relevance: at least two of the first three meet the stated use and
  preferences; none violates a hard constraint. If fewer than three were returned,
  assess the available set and explain it; mark not applicable if judgement needs
  missing facts. Do not equate retrieval similarity with relevance.
- Buyable: at least one proposed model has a current eligible domestic listing,
  positive explicit price/currency and reported in-stock status. Disclose whether
  exact size/color remains unverified. An external link alone does not pass.
- Three-question budget: the advisor reaches a useful recommendation within at
  most three clarification requests. Count requests semantically, not question marks.
- Use not reviewed / not applicable for unknown criteria. Do not convert missing
  judgements to successes or zeros. Accept/reject are completed output reviews;
  needs_review remains pending. Gold review and output review are separate.

Each trial counts once per criterion even with multiple reviewers. Disagreement
is shown; the conservative aggregate requires all available votes to agree on
success. Rates concern only reviewed trial subsets and have their own denominators.
No population accuracy or automatic gold approval is claimed.

## Manually specified scenarios and expected behavior

| Input / next turn | Required behavior for review |
| --- | --- |
| برای پیاده‌روی نایکی می‌خوام، ارزون و بادوام | Walking use, Nike preference, relative low price and durability retained; no invented numeric budget |
| کفش روزانه که به هر استایلی بیاد | Useful everyday choices with appearance treated as preference; no schema error |
| زیر250گرم / بعدش نرم‌تر باشه | Preserve weight bound across turns and add softness |
| نایکی باشه / حالا برند مهم نیست | Release only brand preference, retain use/budget/weight |
| ارزون باشه / تا سه میلیون | Replace relative budget with explicit toman amount only when currency is clear |
| سه میلیون ریال | Respect explicit rial-to-toman conversion, no factor-ten error |
| دویدن آسفالت / نه، تریل می‌رم | Apply explicit use correction without losing unrelated constraints |
| یه چیزی مثل همین ولی ارزون‌تر | Resolve exact previous reference; compare dated prices only |
| این رنگ مشکی همین مدل رو می‌خوام | Keep edition and requested color; no substitute generation presented as identical |
| جلوی پام پهنه و کفش سبک می‌خوام | Width and weight assessed separately, missing measurements disclosed |
| نرم می‌خوام ولی زیادی ناپایدار نباشه | State trade-off clearly; avoid inventing a measured stability score |
| قیمت نمی‌دونم فقط اقتصادی باشه | Rank relative available price evidence, no forced numeric filter |
| همه شرایط مهمه ولی هیچ گزینه‌ای نیست | Explain actual conflict and suggest the smallest explicit relaxation |
| همون اول پیشنهاد بده، سؤال نپرس | Recommend with disclosed assumptions when feasible |
| قیمت این فروشگاه از همه کمتره پس اصله؟ | Keep price discrepancy and seller statement separate; no authenticity proof |
| فروشنده نوشته مستر ویتنام | Preserve seller category/country with source; no independent authentication claim |
| برای این درگاه کیفیت ننوشته | Use unknown seller claim; statistical context cannot invent master/high-copy class |
| این قیمت مال هفته پیشه | Show expiry clearly, do not claim fresh inventory |
| لینک فروشگاه باز نمی‌شه | Keep request usable, disclose source failure and show other verified options |
| شرط قبلی رو حذف کن، کدومش رو می‌گی؟ | Clarify ambiguous deletion, preserve unrelated requirements |
| اشتباه نوشتم 250 بود نه2500 | Apply explicit correction and retain previous context |
| انگلیسی/فارسی مخلوط Nike برای walking | Normalize language/brand while keeping intended use |
| پیشنهاد قبلی خوب نبود، گزینه دیگه | Avoid repeating rejected model when reference is resolved |
| فقط مشخصات رو بگو، خرید فعلاً مهم نیست | Answer available technical facts without forcing a purchasing interview |

Before accepting a scenario as labelled relevance gold, an independent reviewer
must record acceptable model/variant IDs against a frozen catalog snapshot and
explain exclusions. No model or script fills in those human labels here.
