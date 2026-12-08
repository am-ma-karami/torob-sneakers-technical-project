"""Bounded public identity reads for HTML entry points and sitemap."""
from sqlalchemy import select

from app.models.catalog import Shoe


def product(session, slug):
    return session.execute(select(Shoe.name, Shoe.slug).where(Shoe.slug == slug)).first()


def slugs(session):
    return list(session.scalars(select(Shoe.slug).order_by(Shoe.slug).limit(50_001)))
