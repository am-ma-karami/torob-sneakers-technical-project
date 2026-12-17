"""Frozen cases and public-source provenance. Never inspect private configuration."""

import hashlib
import json
import subprocess
from collections import Counter
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from app.core.config import ROOT, get_settings
from app.evaluations.schema import EVALUATOR_VERSION, SCORE_VERSION, EvalSuite
from app.services.llm import effective_options

APP_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = ROOT if (ROOT / "requirements.lock").is_file() else Path.cwd()
DATASET = APP_DIR / "content/evals/shoe-v6.10.json"


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def load_suite():
    return EvalSuite.model_validate_json(DATASET.read_text())


def is_live(case):
    return case.max_calls > 0 or case.input.get("kind") == "embedding"


def select_cases(suite, mode, profile, target="all"):
    from app.evaluations.contracts import TARGETS

    return [
        c
        for c in suite.cases
        if (TARGETS[target] is None or c.task in (TARGETS[target] or set()))
        and is_live(c) == (mode == "live")
        and (profile == "all" or (profile == "smoke" and c.smoke) or c.split == profile)
    ]


def source_provenance():
    from app.schemas.rag import FollowupDecision, GroundedDraft
    from app.schemas.search import SearchIntent
    from app.services.ai_prompts import ADVISOR_TURN, GROUND, ROUTE

    paths = sorted(APP_DIR.rglob("*.py"))
    files = {str(p.relative_to(APP_DIR)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    evaluator = {
        key: files[key]
        for key in [
            "evaluations/schema.py",
            "evaluations/contracts.py",
            "evaluations/grading.py",
            "evaluations/oracles.py",
            "evaluations/targets.py",
            "evaluations/semantic_refinement.py",
            "evaluations/runner.py",
            "evaluations/costs.py",
        ]
    }

    def git(*args):
        try:
            return subprocess.check_output(
                ["git", *args], cwd=PROJECT_DIR, text=True, timeout=5, stderr=subprocess.DEVNULL
            ).strip()
        except (OSError, subprocess.SubprocessError):
            return "unavailable"

    dependency_hash = digest(
        {
            name: hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
            for name in ["requirements.lock", "requirements-embeddings.lock", "pyproject.toml"]
            for path in [PROJECT_DIR / name]
        }
    )
    packages: dict[str, str | None] = {}
    for package in [
        "langchain-openai",
        "langgraph",
        "openai",
        "pydantic",
        "sqlalchemy",
        "torch",
        "transformers",
    ]:
        try:
            packages[package] = version(package)
        except PackageNotFoundError:
            packages[package] = None
    dirty = git("status", "--porcelain", "--untracked-files=normal")
    return dict(
        code_hash=digest([files, dependency_hash, packages]),
        evaluator_hash=digest([EVALUATOR_VERSION, evaluator]),
        commit=git("rev-parse", "HEAD"),
        dirty=None if dirty == "unavailable" else bool(dirty),
        libraries=packages,
        model=get_settings().metis_model,
        options=effective_options(get_settings()),
        tool_options=effective_options(get_settings(), tool_calling=True),
        runtime_limits={key: getattr(get_settings(), key) for key in [
            "metis_timeout_seconds", "metis_generation_timeout_seconds", "ai_input_token_budget", "ai_max_output_tokens",
            "ai_max_calls_per_operation", "ai_max_concurrency",
        ]},
        prompt_hash=digest(
            [
                ADVISOR_TURN,
                GROUND,
                ROUTE,
                files.get("services/search_intent.py"),
                files.get("services/llm.py"),
                files.get("services/offer_quality.py"),
                files.get("schemas/offer_quality.py"),
                SearchIntent.model_json_schema(),
                GroundedDraft.model_json_schema(),
                FollowupDecision.model_json_schema(),
            ]
        ),
        dependency_hash=dependency_hash,
        evaluator_version=EVALUATOR_VERSION,
    )


def suite_info():
    from app.evaluations.audit import audit_suite

    suite = load_suite()
    return dict(
        version=suite.version,
        hash=digest(suite.model_dump()),
        name=suite.name,
        description=suite.description,
        total=len(suite.cases),
        task_counts=dict(Counter(c.task for c in suite.cases)),
        split_counts=dict(Counter(c.split for c in suite.cases)),
        human_reviewed=0,
        audit=audit_suite(suite),
        score_version=SCORE_VERSION,
        targets={
            target: {
                mode: {
                    profile: dict(cases=len(selected), maximum_calls=sum(c.max_calls for c in selected))
                    for profile in ["smoke", "regression", "holdout", "all"]
                    for selected in [select_cases(suite, mode, profile, target)]
                }
                for mode in ["contract", "live"]
            }
            for target in ["all", "intent", "retrieval", "conversation", "rag", "pipeline"]
        },
        profiles={
            mode: {
                profile: dict(cases=len(selected), maximum_calls=sum(c.max_calls for c in selected))
                for profile in ["smoke", "regression", "holdout", "all"]
                for selected in [select_cases(suite, mode, profile)]
            }
            for mode in ["contract", "live"]
        },
    )


def corpus_fingerprint(session):
    from sqlalchemy import String, cast, func, select

    from app.models.ai import ProductImageVersion
    from app.models.catalog import Brand
    from app.models.embeddings import ProductEmbedding, ProductTextEmbedding
    from app.repositories.embeddings import documents

    docs = documents(session)
    image_versions = [
        list(row)
        for row in session.execute(
            select(ProductImageVersion.shoe_id, ProductImageVersion.url, ProductImageVersion.sha256).order_by(
                ProductImageVersion.shoe_id
            )
        )
    ]
    brands = list(session.scalars(select(Brand.name).order_by(Brand.name)))
    embeddings = []
    models: list[Any] = [ProductEmbedding, ProductTextEmbedding]
    for model in models:
        fields = [model.shoe_id, model.model_key, model.content_hash, func.md5(cast(model.embedding, String))]
        if model is ProductEmbedding:
            fields.append(model.modality)
        embeddings.extend(
            [list(row) for row in session.execute(select(*fields).order_by(model.shoe_id, model.model_key))]
        )
    return digest(
        dict(
            products=[(d.shoe_id, d.content_hash) for d in docs],
            image_versions=image_versions,
            brands=brands,
            vectors=sorted(embeddings, key=lambda row: json.dumps(row)),
        )
    )
