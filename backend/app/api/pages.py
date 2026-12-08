"""Anonymous HTML/SEO entry points, behind the same authenticated production edge."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.services import pages

router = APIRouter(prefix='/api', tags=['pages'])
DB = Annotated[Session, Depends(get_session)]


@router.get('/robots.txt', response_class=PlainTextResponse)
def robots():
    return 'User-agent: *\nDisallow: /admin\nDisallow: /api/\nSitemap: ' + pages.site_origin() + '/sitemap.xml\n'


@router.get('/sitemap.xml')
def sitemap(session: DB):
    try:
        return Response(pages.sitemap(session), media_type='application/xml')
    except ValueError:
        raise HTTPException(503, 'Sitemap temporarily unavailable') from None


@router.get('/pages/{path:path}', response_class=HTMLResponse)
def page(path: Annotated[str, Path(max_length=400)], session: DB):
    try:
        document, status = pages.render(session, '/' + path)
        return HTMLResponse(document, status_code=status)
    except (OSError, ValueError):
        raise HTTPException(503, 'Page shell temporarily unavailable') from None
