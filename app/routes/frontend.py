from flask import Blueprint, abort, current_app, redirect, render_template

from ..services.cache_service import CacheService
from ..services.url_service import URLService

frontend_bp = Blueprint("frontend", __name__)


def _svc() -> URLService:
    cache = None
    if getattr(current_app, "redis_client", None):
        cache = CacheService(
            current_app.redis_client,
            default_ttl=current_app.config["CACHE_DEFAULT_TTL"],
        )
    return URLService(cache)


@frontend_bp.get("/")
def index():
    return render_template("index.html", base_url=current_app.config["BASE_URL"])


@frontend_bp.get("/<alias>")
def redirect_url(alias):
    url = _svc().resolve(alias)
    if not url:
        abort(404)
    return redirect(url.original_url, code=302)
