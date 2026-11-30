"""Read-only actual-catalog experiment. Local artifacts only; no provider requests.

Gold labels: canonical model identity or explicit measured proxies, NOT human relevance.
Production translates Persian before CLIP. Report raw Persian separately.
"""

import argparse
import hashlib
import json
import math
import resource
from pathlib import Path
from time import monotonic

import numpy as np
import torch
from app.db.session import SessionLocal
from app.embeddings.clip import ClipEncoder, chunk_tokens
from app.embeddings.spec import MODEL_KEY
from app.models.embeddings import ProductEmbedding
from app.repositories.embeddings import documents
from app.repositories.recommendations import eligible
from app.schemas.search import HardFilters
from app.services.search_lexical import catalog_scores, name_score
from sqlalchemy import select
from transformers import AutoModel, AutoTokenizer

CACHE = Path(".local/retrieval-benchmark")
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
CASES = [
    dict(
        name="exact_evo",
        fa="adidas Adizero EVO SL",
        en="adidas Adizero EVO SL",
        identity="adidas Adizero EVO SL",
    ),
    dict(name="partial_pegasus", fa="Pegasus 41", en="Pegasus 41", identity="Nike Pegasus 41"),
    dict(name="typo_pegasus", fa="Nike Pegsus 41", en="Nike Pegsus 41", identity="Nike Pegasus 41"),
    dict(
        name="generation_novablast",
        fa="ASICS Novablast 6",
        en="ASICS Novablast 6",
        identity="ASICS Novablast 6",
    ),
    dict(
        name="typo_saucony",
        fa="Saucony Endorphn Speed 5",
        en="Saucony Endorphn Speed 5",
        identity="Saucony Endorphin Speed 5",
    ),
    dict(
        name="persian_light",
        fa="برای دویدن کفش سبک می‌خواهم",
        en="Lightweight running shoes",
        proxy="light",
        hard={"category": ["running-shoes"]},
    ),
    dict(
        name="persian_soft",
        fa="کفش برای دویدن با فوم نرم",
        en="Running shoes with soft foam",
        proxy="soft",
        hard={"category": ["running-shoes"]},
    ),
    dict(
        name="english_soft",
        fa="Running shoes with soft foam",
        en="Running shoes with soft foam",
        proxy="soft",
        hard={"category": ["running-shoes"]},
    ),
    dict(
        name="persian_roomy",
        fa="کفش دویدن با فضای جلوی پای جادار",
        en="Running shoes with a roomy toe box",
        proxy="wide",
        hard={"category": ["running-shoes"]},
    ),
    dict(
        name="english_breathable",
        fa="Breathable running shoes",
        en="Breathable running shoes",
        proxy="breathable",
        hard={"category": ["running-shoes"]},
    ),
    dict(
        name="nike_light",
        fa="فقط نایکی زیر 250 گرم برای دویدن",
        en="Lightweight Nike running shoes under 250 grams",
        proxy="light",
        hard={
            "brand": ["Nike"],
            "category": ["running-shoes"],
            "weight_max": 250,
            "weight_max_exclusive": True,
        },
    ),
    dict(
        name="adidas_soft",
        fa="فقط آدیداس زیر 250 گرم با فوم نرم",
        en="Soft foam adidas running shoes maximum 250 grams",
        proxy="soft",
        hard={"brand": ["adidas"], "weight_max": 250},
    ),
    dict(
        name="empty",
        fa="کفش با وزن حداکثر 1 گرم",
        en="Shoes weighing maximum 1 gram",
        hard={"weight_max": 1},
        empty=True,
    ),
    dict(name="visual_chunky", fa="کفش با ظاهر حجیم", en="Chunky looking shoes", unjudged=True),
    dict(
        name="technical_stability",
        fa="کفش پایدار برای دویدن طولانی",
        en="Stable shoes for long distance running",
        unjudged=True,
    ),
    dict(name="ambiguous", fa="یه کفش خوب", en="Good shoes", unjudged=True),
]


def compact(doc):
    a, m = doc.facts["attributes"], doc.facts["measurements"]
    main = [
        "weight_g",
        "drop_mm",
        "interior_forefoot_width_mm",
        "midsole_firmness_asker_c",
        "midsole_softness_shore_a",
        "breathability_score_5",
        "shock_absorption_heel_sa",
        "outsole_wear_mm",
        "bending_force_30deg_n",
    ]
    return (
        doc.name
        + ". "
        + "; ".join(f"{k}: {a[k]}" for k in ["categories", "uses", "terrain", "foam", "plate"] if k in a)
        + "; "
        + "; ".join(f"{k}: {m[k]['value']} {m[k]['unit']}" for k in main if k in m)
    )


def labels(doc, case):
    if "identity" in case:
        return doc.name.lower() == case["identity"].lower()
    m = doc.facts["measurements"]
    p = case.get("proxy")

    def below(key, limit):
        return key in m and m[key]["value"] < limit

    return (
        below("weight_g", 250)
        if p == "light"
        else (
            below("midsole_firmness_asker_c", 35)
            if "midsole_firmness_asker_c" in m
            else below("midsole_softness_shore_a", 20)
        )
        if p == "soft"
        else m.get("interior_forefoot_width_mm", {}).get("value", 0) >= 100
        if p == "wide"
        else m.get("breathability_score_5", {}).get("value", 0) >= 4
        if p == "breathable"
        else False
    )


def metrics(ids, relevant, k=9):
    hits = [int(i in relevant) for i in ids[:k]]
    dcg = sum(h / math.log2(n + 2) for n, h in enumerate(hits))
    ideal = sum(1 / math.log2(n + 2) for n in range(min(k, len(relevant))))
    return dict(
        precision=sum(hits) / min(k, len(ids)) if ids else 0,
        recall=sum(hits) / len(relevant) if relevant else 0,
        mrr=next((1 / (n + 1) for n, h in enumerate(hits) if h), 0),
        ndcg=dcg / ideal if ideal else 0,
    )


def expanded_cases(docs):
    # Deterministic family-name split; generation siblings never cross the split.
    selected = {}
    for doc in docs:
        family = ''.join(c for c in doc.name.lower() if not c.isdigit()).strip()
        selected.setdefault(family, doc)
    families = sorted(selected, key=lambda x: hashlib.sha256(x.encode()).hexdigest())[:40]
    result = []
    for index, family in enumerate(families):
        doc = selected[family]
        short = doc.name.split(' ', 1)[-1]
        typo = short[:max(1, len(short)//2)] + short[max(1, len(short)//2)+1:]
        for form, query in [('partial', short), ('typo', typo)]:
            result.append(dict(name=f'{form}_{index}', fa=query, en=query, identity=doc.name,
                               split='heldout' if index >= 20 else 'development', family=family))
    for original in CASES:
        for language in ['fa', 'en']:
            result.append(dict(original, name=original['name']+'_'+language,
                               fa=original[language], split='technical_proxy' if 'proxy' in original else 'reference'))
    return result


def run(download_model=False, expanded=False):
    CACHE.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)
    with SessionLocal() as session:
        docs = documents(session)
        ids = [d.shoe_id for d in docs]
        vectors = {}
        for row in session.scalars(select(ProductEmbedding).where(ProductEmbedding.model_key == MODEL_KEY)):
            vectors[row.shoe_id, row.modality] = np.asarray(row.embedding, dtype=np.float32)
        clip_text = np.array([vectors[d.shoe_id, "text"] for d in docs])
        clip_image = np.array([vectors[d.shoe_id, "image"] for d in docs])
        clip = ClipEncoder(Path(".local/embeddings/model"), device="cpu", local_files_only=True)
        cachehash = hashlib.sha256(
            json.dumps([REVISION, [(d.shoe_id, d.content_hash) for d in docs], "compact-v1"]).encode()
        ).hexdigest()
        texts = [compact(d) for d in docs]
        # A first-77 ablation isolates the effect of dropping later chunks.
        path = CACHE / (cachehash + "-clip-first.npy")
        started = monotonic()
        if path.exists():
            first = np.load(path)
        else:
            packed = [chunk_tokens(clip.tokenizer, d.name, d.statements)[0] for d in docs]
            features = []
            with torch.inference_mode():
                for start in range(0, len(packed), 32):
                    inputs = clip.tokenizer.pad(
                        {"input_ids": packed[start : start + 32]}, padding=True, return_tensors="pt"
                    )
                    features.append(
                        torch.nn.functional.normalize(
                            clip.model.get_text_features(**inputs).float(), dim=-1
                        ).numpy()
                    )
            first = np.concatenate(features)
            np.save(path, first)
        first_seconds = monotonic() - started
        tokenizer = AutoTokenizer.from_pretrained(
            "intfloat/multilingual-e5-small",
            revision=REVISION,
            cache_dir=str(CACHE / "model"),
            local_files_only=not download_model,
        )
        model = AutoModel.from_pretrained(
            "intfloat/multilingual-e5-small",
            revision=REVISION,
            cache_dir=str(CACHE / "model"),
            local_files_only=not download_model,
            use_safetensors=True,
        ).eval()

        def encode(strings, prefix):
            chunks = []
            with torch.inference_mode():
                for start in range(0, len(strings), 16):
                    batch = tokenizer(
                        [prefix + x for x in strings[start : start + 16]],
                        max_length=512,
                        truncation=True,
                        padding=True,
                        return_tensors="pt",
                    )
                    h = model(**batch).last_hidden_state
                    mask = batch["attention_mask"].unsqueeze(-1)
                    pooled = (h * mask).sum(1) / mask.sum(1)
                    chunks.append(torch.nn.functional.normalize(pooled, dim=-1).numpy())
            return np.concatenate(chunks)

        path = CACHE / (cachehash + "-e5.npy")
        started = monotonic()
        cached = path.exists()
        e5 = np.load(path) if cached else encode(texts, "passage: ")
        if not cached:
            np.save(path, e5)
        generation_seconds = monotonic() - started
        same_path = CACHE / (cachehash + '-clip-compact.npy')
        if same_path.exists():
            compact_clip = np.load(same_path)
        else:
            compact_clip = np.array([clip.text(type('Doc', (), {'name': d.name, 'statements': [t]})())[0]
                                     for d, t in zip(docs, texts)])
            np.save(same_path, compact_clip)
        rows = []
        cases = expanded_cases(docs) if expanded else CASES
        for case in cases:
            started = monotonic()
            q = np.array(
                clip.text(type("Doc", (), {"name": "Footwear search", "statements": [case["en"]]})())[0]
            )
            clip_ms = (monotonic() - started) * 1000
            qfa = np.array(
                clip.text(type("Doc", (), {"name": "Footwear search", "statements": [case["fa"]]})())[0]
            )
            started = monotonic()
            qe = encode([case["fa"]], "query: ")[0]
            e5_ms = (monotonic() - started) * 1000
            permitted = {p.id for p in eligible(session, HardFilters.model_validate(case.get("hard", {})))}
            relevant = {d.shoe_id for d in docs if d.shoe_id in permitted and labels(d, case)}
            lexical = np.array([name_score(case["en"], d.name) for d in docs])
            exact = np.array([float(d.name.lower() in case["en"].lower()) for d in docs])
            combined = 0.8 * (clip_text @ q).clip(0, 1) + 0.2 * (clip_image @ q).clip(0, 1)
            methods = {
                "clip_current": 0.7 * combined + 0.3 * exact,
                "clip_text": clip_text @ q,
                "clip_same_recipe": compact_clip @ q,
                "clip_query_aware": clip_text @ q if case.get('proxy') else combined,
                "clip_raw": clip_text @ qfa,
                "clip_first77": first @ q,
                "e5_multilingual": e5 @ qe,
                "e5_lexical": 0.7 * (e5 @ qe) + 0.3 * lexical,
                "clip_lexical": 0.7 * combined + 0.3 * lexical,
                "clip_lexical_gated": 0.7 * combined
                + 0.3 * np.array(catalog_scores(case["en"], [d.name for d in docs])),
                "query_aware_visual": 0.4 * (clip_text @ q) + 0.6 * (clip_image @ q)
                if case.get("unjudged") and case["name"] == "visual_chunky"
                else clip_text @ q,
            }
            for method, score in methods.items():
                started = monotonic()
                order = sorted(
                    (i for i, sid in enumerate(ids) if sid in permitted),
                    key=lambda i: (-float(score[i]), ids[i]),
                )[:9]
                found = [ids[i] for i in order]
                row = dict(
                    case=case["name"],
                    split=case.get('split', 'reference'),
                    method=method,
                    judgment="unjudged"
                    if case.get("unjudged")
                    else "empty"
                    if case.get("empty")
                    else "identity"
                    if "identity" in case
                    else "measurement_proxy",
                    eligible=len(permitted),
                    relevant=len(relevant),
                    ids=found,
                    violations=len(set(found) - permitted),
                    ranking_ms=(monotonic() - started) * 1000,
                    query_embedding_ms=e5_ms if method.startswith("e5") else clip_ms,
                )
                if relevant:
                    row.update(metrics(found, relevant))
                rows.append(row)
            print(case["name"], "eligible", len(permitted), "labels", len(relevant), flush=True)
    aggregate = {}
    for method in methods:
        aggregate[method] = {}
        for group in ["identity", "measurement_proxy", "heldout", "development"]:
            subset = [r for r in rows if r["method"] == method and (r['split'] == group or r["judgment"] == group) and r["relevant"]]
            aggregate[method][group] = {
                k: round(float(np.mean([r[k] for r in subset])), 4)
                for k in ["precision", "recall", "mrr", "ndcg", "ranking_ms", "query_embedding_ms"]
            }
    report = dict(
        catalog_count=len(docs),
        e5_model="intfloat/multilingual-e5-small",
        e5_revision=REVISION,
        dimensions=384,
        e5_generation_seconds=generation_seconds,
        e5_cache_hit=cached,
        clip_first77_seconds=first_seconds,
        vector_bytes=e5.nbytes,
        peak_process_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        context_token_lengths=dict(e5_compact_max=max(len(tokenizer.encode(t)) for t in texts)),
        cases=cases,
        results=rows,
        aggregate=aggregate,
        limitations="Small engineering benchmark: identity gold and measured proxies; not human semantic/visual relevance. No LLM/translation latency. All methods use identical authoritative SQL masks. No live production changes.",
    )
    (CACHE / ("report-expanded.json" if expanded else "report.json")).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(
        json.dumps(
            {
                k: report[k]
                for k in [
                    "catalog_count",
                    "e5_generation_seconds",
                    "clip_first77_seconds",
                    "peak_process_rss_bytes",
                    "aggregate",
                ]
            },
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download-model",
        action="store_true",
        help="Allow downloading the pinned E5 candidate into the ignored experiment cache",
    )
    parser.add_argument('--expanded', action='store_true')
    args = parser.parse_args()
    run(args.download_model, args.expanded)
