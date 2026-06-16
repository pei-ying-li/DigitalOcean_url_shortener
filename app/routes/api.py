import re
from flask import Blueprint, current_app, jsonify, request

from ..services.cache_service import CacheService
from ..services.url_service import AliasConflictError, URLService

api_bp = Blueprint("api", __name__)

_ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")


def _svc() -> URLService:
    cache = None
    if getattr(current_app, "redis_client", None):
        cache = CacheService(
            current_app.redis_client,
            default_ttl=current_app.config["CACHE_DEFAULT_TTL"],
        )
    return URLService(cache)


@api_bp.get("/health")
def health():
    return jsonify({"status": "ok"})


@api_bp.post("/shorten")
def shorten():
    data = request.get_json(silent=True) or {}
    original_url: str = (data.get("url") or "").strip()

    if not original_url:
        return jsonify({"error": "Field 'url' is required"}), 400
    if not original_url.startswith(("http://", "https://")):
        return jsonify({"error": "URL must begin with http:// or https://"}), 400

    custom_alias: str | None = (data.get("alias") or "").strip() or None
    if custom_alias and not _ALIAS_RE.match(custom_alias):
        return jsonify({"error": "Alias must be alphanumeric (a-z A-Z 0-9 _ -), max 32 chars"}), 400

    ttl = data.get("ttl")
    if ttl is not None:
        try:
            ttl = int(ttl)
            if ttl <= 0:
                raise ValueError
        except (ValueError, TypeError):
            return jsonify({"error": "ttl must be a positive integer (seconds)"}), 400

    try:
        url = _svc().create(original_url, custom_alias, ttl)
        result = url.to_dict(base_url=current_app.config["BASE_URL"])
        return jsonify(result), 201
    except AliasConflictError as e:
        return jsonify({"error": str(e)}), 409
    except RuntimeError as e:
        current_app.logger.error("Alias generation failed: %s", e)
        return jsonify({"error": "Could not generate a unique alias; please retry"}), 503


@api_bp.get("/urls/<alias>")
def get_metadata(alias):
    url = _svc().metadata(alias)
    if not url:
        return jsonify({"error": "Not found"}), 404
    return jsonify(url.to_dict(base_url=current_app.config["BASE_URL"]))


@api_bp.delete("/urls/<alias>")
def delete_url(alias):
    if _svc().delete(alias):
        return "", 204
    return jsonify({"error": "Not found"}), 404
