from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, Response
from pydantic import PositiveInt
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_session
from app.models.catalog import Shoe
from app.repositories.catalog import CatalogRepository
from app.repositories.offers import list_offers
from app.schemas.catalog import CatalogQuery, CatalogResponse, DetailResponse, FinderRequest
from app.schemas.offer_quality import PriceEstimate
from app.schemas.offers import OffersQuery, OffersResponse
from app.schemas.search import SearchRequest
from app.services.analytics import visitor_cookie
from app.services.catalog import CatalogService, NotFound, featured_catalog, score_context

router = APIRouter(prefix="/api")


def repository(session: Annotated[Session, Depends(get_session)]):
    return CatalogRepository(session)


Repo = Annotated[CatalogRepository, Depends(repository)]


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/ready")
def ready(repo: Repo, response: Response):
    from app.embeddings.runtime import readiness
    semantic = readiness()
    try:
        repo.session.execute(text("SELECT 1"))
        count = repo.count()
    except SQLAlchemyError:
        repo.session.rollback()
        response.status_code = 503
        return {"status": "unavailable", "semantic": semantic}
    if not count or (semantic["required"] and semantic["status"] != "ready"):
        response.status_code = 503
    return {"status": "ready" if response.status_code != 503 else "unavailable" if count else "empty",
            "shoes": count, "semantic": semantic}


@router.get("/catalog", response_model=CatalogResponse)
def catalog(query: Annotated[CatalogQuery, Query()], repo: Repo):
    return CatalogService(repo).catalog(query)


@router.get("/facets")
def facets(query: Annotated[CatalogQuery, Query()], repo: Repo):
    return repo.facets(query)


@router.post("/search")
def hybrid_search(request_body: "SearchRequest", repo: Repo, response: Response, request: Request):
    from app.core.admin_auth import validate_origin
    from app.core.ai_security import require_safe_context
    from app.services.search import search

    validate_origin(request)
    require_safe_context(request_body.q)
    response.headers["Cache-Control"] = "no-store"
    from time import monotonic

    from app.services.ai_identity import search_owner
    from app.services.ai_runtime import request_scope
    from app.services.product_metrics import record
    started=monotonic()
    with request_scope(repo.session, request):
        result=search(repo.session, request_body, owner=search_owner(request, response))
    record(repo.session,request,response,result.get('items',[]),kind='search',duration_ms=(monotonic()-started)*1000)
    return result


@router.get("/taxonomy")
def taxonomy(repo: Repo):
    return repo.taxonomy()


@router.get("/shoes/{slug}", response_model=DetailResponse)
def detail(slug: Annotated[str, Path(max_length=240, pattern=r"^[a-z0-9-]+$")], repo: Repo):
    return CatalogService(repo).detail(slug)


@router.get("/shoes/{slug}/offers", response_model=OffersResponse)
def offers(
    slug: Annotated[str, Path(max_length=240, pattern=r"^[a-z0-9-]+$")],
    query: Annotated[OffersQuery, Query()],
    repo: Repo,
    request: Request,
    response: Response,
):
    shoe_id = repo.session.scalar(select(Shoe.id).where(Shoe.slug == slug))
    if shoe_id is None:
        raise NotFound("Shoe not found")
    visitor_cookie(request, response)
    response.headers["Cache-Control"] = "no-store"
    from app.services.price_comparison import attach_comparisons
    return attach_comparisons(repo.session, list_offers(repo.session, shoe_id, query))


@router.post("/shoes/{slug}/offers/{offer_key}/quality-estimate", response_model=PriceEstimate)
def offer_quality_estimate(
    slug: Annotated[str, Path(max_length=240, pattern=r"^[a-z0-9-]+$")],
    offer_key: Annotated[str, Path(pattern=r"^[a-f0-9]{64}$")],
    repo: Repo, request: Request, response: Response,
):
    from app.core.admin_auth import validate_origin
    from app.models.catalog import Offer
    from app.services.offer_quality import estimate_price_quality

    validate_origin(request)
    response.headers["Cache-Control"] = "no-store"
    shoe = repo.session.scalar(select(Shoe).where(Shoe.slug == slug))
    offer = repo.session.get(Offer, (shoe.id, offer_key)) if shoe else None
    if not shoe or not offer:
        raise NotFound("Shoe offer not found")
    return estimate_price_quality(repo.session, offer, shoe)


@router.get("/compare")
def compare(repo: Repo, ids: Annotated[list[PositiveInt], Query(min_length=1, max_length=4)]):
    return CatalogService(repo).compare(ids)


@router.post("/finder")
def finder(preferences: FinderRequest, repo: Repo):
    return CatalogService(repo).finder(preferences)


@router.get("/finder/brands")
def finder_brands(category: Annotated[str, Query(min_length=1, max_length=100)], repo: Repo):
    return CatalogService(repo).finder_brands(category)


@router.get("/featured")
def featured(repo: Repo):
    return featured_catalog(repo)


@router.get("/presentation")
def presentation():
    from app.services.presentation import reference_price

    settings = get_settings()
    return {
        "reference_price_enabled": reference_price({"msrp_usd": 1}, settings) is not None,
        "price_kind": "converted_msrp_reference",
        "price_currency": "IRT",
    }


@router.get("/shoes/{slug}/scores")
def scores(slug: Annotated[str, Path(max_length=240, pattern=r"^[a-z0-9-]+$")], repo: Repo):
    return score_context(repo, slug)
