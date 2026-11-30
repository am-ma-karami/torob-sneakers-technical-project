"""Pinned multilingual text vectors; independent of CLIP's 512-dimensional space."""
import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from app.core.config import ROOT

REVISION = '614241f622f53c4eeff9890bdc4f31cfecc418b3'
SPEC: dict[str, Any] = dict(name='intfloat/multilingual-e5-small', revision=REVISION, dimensions=384,
            recipe='rad-e5-compact-provenance-v1', pooling='attention_mask_mean_l2',
            query_prefix='query: ', passage_prefix='passage: ', precision='float16_weights_float32_pool')
KEY = hashlib.sha256(json.dumps(SPEC, sort_keys=True).encode()).hexdigest()
MODEL_DIR = ROOT / '.local/embeddings/e5'
WEIGHTS_SHA256 = '1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477'


def prepare_model():
    """Public pinned weights verified in RAM, avoiding a full-size disk temporary."""
    import gc
    from io import BytesIO

    import httpx
    import torch
    from safetensors.torch import load
    from transformers import AutoConfig, AutoModel, AutoTokenizer

    options = dict(revision=REVISION, token=False, trust_remote_code=False,
                   cache_dir=str(ROOT / '.local/retrieval-benchmark/model'))
    tokenizer = AutoTokenizer.from_pretrained(SPEC['name'], **options)
    config = AutoConfig.from_pretrained(SPEC['name'], **options)
    url = f"https://huggingface.co/{SPEC['name']}/resolve/{REVISION}/model.safetensors"
    buffer = BytesIO()
    with httpx.Client(timeout=60, follow_redirects=True) as client, client.stream('GET', url) as response:
        response.raise_for_status()
        for chunk in response.iter_bytes(1024*1024):
            buffer.write(chunk)
            if buffer.tell() > 500*1024*1024:
                raise ValueError('oversized_pinned_model')
    data = buffer.getvalue()
    if hashlib.sha256(data).hexdigest() != WEIGHTS_SHA256:
        raise ValueError('pinned_model_checksum_mismatch')
    weights = {key:value.half() if value.is_floating_point() else value for key,value in load(data).items()}
    positions = weights.pop('embeddings.position_ids', None)
    if positions is not None and not torch.equal(positions, torch.arange(config.max_position_embeddings).expand(1,-1)):
        raise ValueError('unexpected_position_buffer')
    del data, buffer
    gc.collect()
    model = AutoModel.from_config(config)
    model.load_state_dict(weights, assign=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(MODEL_DIR)
    tokenizer.save_pretrained(MODEL_DIR)
    (MODEL_DIR/'rad-model.json').write_text(json.dumps(SPEC,sort_keys=True))


def passage(doc):
    attributes, measurements = doc.facts['attributes'], doc.facts['measurements']
    parts = [doc.name]
    parts += [f'{key}: {attributes[key]}' for key in ['categories','uses','terrain','foam','plate'] if key in attributes]
    for key in ['weight_g','drop_mm','interior_forefoot_width_mm','midsole_firmness_asker_c',
                'midsole_softness_shore_a','breathability_score_5','shock_absorption_heel_sa',
                'outsole_wear_mm','bending_force_30deg_n']:
        if key in measurements:
            metric = measurements[key]
            origin = metric.get('provenance', {}).get('origin', 'unknown origin')
            parts.append(f"{key}: {metric['value']} {metric['unit']} ({origin})")
    return '; '.join(parts)


class TextEncoder:
    def __init__(self, directory=MODEL_DIR):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.torch = torch
        if json.loads((Path(directory)/'rad-model.json').read_text()) != SPEC:
            raise ValueError('text_model_descriptor_mismatch')
        torch.set_num_threads(2)
        # Transformers4.57.6 incorrectly flags non-Mistral local configs saved by
        # 4.57.x. E5 uses XLM-R's tokenizer; retain its original pre-tokenizer.
        self.tokenizer = AutoTokenizer.from_pretrained(directory, local_files_only=True,
            trust_remote_code=False, fix_mistral_regex=False)
        self.model = AutoModel.from_pretrained(directory, local_files_only=True, trust_remote_code=False,
            dtype=torch.float16).eval()

    def encode(self, texts, *, query=False):
        torch = self.torch
        output = []
        for start in range(0, len(texts), 16):
            batch = self.tokenizer([(SPEC['query_prefix'] if query else SPEC['passage_prefix'])+t
                for t in texts[start:start+16]], padding=True, truncation=True, max_length=512, return_tensors='pt')
            with torch.inference_mode():
                hidden = self.model(**batch).last_hidden_state.float()
                mask = batch['attention_mask'].unsqueeze(-1)
                pooled = (hidden*mask).sum(1)/mask.sum(1)
                output.extend(torch.nn.functional.normalize(pooled, dim=-1).tolist())
        return output


def generate(factory, encoder_factory=TextEncoder):
    from sqlalchemy import select
    from sqlalchemy.dialects.postgresql import insert

    from app.models.embeddings import EmbeddingModel, ProductTextEmbedding
    from app.repositories.embeddings import documents
    with factory() as session:
        docs = documents(session)
        hashes = dict(session.execute(select(ProductTextEmbedding.shoe_id, ProductTextEmbedding.content_hash)
            .where(ProductTextEmbedding.model_key == KEY)).all())
    pending = [d for d in docs if hashes.get(d.shoe_id) != d.content_hash]
    if not pending:
        return dict(written=0, skipped=len(docs))
    encoder = encoder_factory()
    with factory.begin() as session:
        session.execute(insert(EmbeddingModel).values(key=KEY, name=SPEC['name'], revision=REVISION,
            dimensions=384, recipe_version=SPEC['recipe'], configuration=SPEC).on_conflict_do_nothing())
        if session.get(EmbeddingModel, KEY).configuration != SPEC:
            raise ValueError('text_model_registry_descriptor_mismatch')
    written = 0
    for start in range(0, len(pending), 16):
        batch = pending[start:start+16]
        vectors = encoder.encode([passage(d) for d in batch])
        with factory.begin() as session:
            # Never label vectors with a newer source hash than their actual input.
            current = {d.shoe_id:d for d in documents(session, [d.shoe_id for d in batch])}
            for doc, vector in zip(batch, vectors, strict=True):
                if doc.shoe_id not in current or current[doc.shoe_id].content_hash != doc.content_hash:
                    continue
                statement = insert(ProductTextEmbedding).values(shoe_id=doc.shoe_id, model_key=KEY,
                    content_hash=doc.content_hash, embedding=vector,
                    provenance=dict(recipe=SPEC['recipe'], input_sha256=hashlib.sha256(passage(doc).encode()).hexdigest(),
                                    model_spec=SPEC))
                session.execute(statement.on_conflict_do_update(index_elements=['shoe_id','model_key'],
                    set_={k:getattr(statement.excluded,k) for k in ['embedding','content_hash','provenance']}))
                written += 1
        print('text vectors written',written,flush=True)
    return dict(written=written, skipped=len(docs)-len(pending))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='Compute and persist only missing/stale local E5 text vectors')
    parser.add_argument('--prepare-model', action='store_true', help='Download and verify pinned public weights, save FP16 locally')
    args = parser.parse_args()
    if args.prepare_model:
        prepare_model()
    elif args.apply:
        from app.db.session import SessionLocal
        print(json.dumps(generate(SessionLocal)))
    else:
        print(json.dumps(dict(model_key=KEY, model=SPEC, action='plan_only; --apply required')))
