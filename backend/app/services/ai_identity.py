"""Anonymous browser ownership; plaintext cookies are never persisted."""
import secrets

from app.core.config import get_settings
from app.services.advisor import token_hash

SEARCH_COOKIE = "rad_search"


def search_owner(request, response):
    token = request.cookies.get(SEARCH_COOKIE)
    if not token_hash(token):
        token = secrets.token_urlsafe(32)
    response.set_cookie(SEARCH_COOKIE, token, max_age=3600, httponly=True,
                        secure=get_settings().environment == "production", samesite="strict", path="/api/search")
    return token_hash(token)
