from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import URL
from ..utils.shortener import generate_alias
from .cache_service import CacheService


class AliasConflictError(Exception):
    pass


class URLService:
    def __init__(self, cache: Optional[CacheService] = None):
        self._cache = cache

    def create(
        self,
        original_url: str,
        custom_alias: Optional[str] = None,
        ttl_seconds: Optional[int] = None,
    ) -> URL:
        expires_at = None
        if ttl_seconds and ttl_seconds > 0:
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)

        alias = custom_alias or self._unique_alias()
        url = URL(alias=alias, original_url=original_url, expires_at=expires_at)

        try:
            db.session.add(url)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise AliasConflictError(f"Alias '{alias}' is already taken")

        if self._cache:
            self._cache.set(alias, original_url, expires_at)

        return url

    def resolve(self, alias: str) -> Optional[URL]:
        """Return the URL for redirect, incrementing access count. Returns None if not found or expired."""
        # Fast path — Redis cache hit (still needs DB for access_count + expiry)
        if self._cache:
            cached_url = self._cache.get(alias)
            if cached_url:
                url = self._fetch(alias)
                if url and not url.is_expired():
                    url.access_count += 1
                    db.session.commit()
                    return url
                return None

        # Cache miss — hit the database
        url = self._fetch(alias)

        if not url or url.is_expired():
            return None

        url.access_count += 1
        db.session.commit()

        if self._cache:
            self._cache.set(alias, url.original_url, url.expires_at)

        return url

    def metadata(self, alias: str) -> Optional[URL]:
        return db.session.execute(
            db.select(URL).filter_by(alias=alias)
        ).scalar_one_or_none()

    def delete(self, alias: str) -> bool:
        url = self.metadata(alias)
        if not url:
            return False
        db.session.delete(url)
        db.session.commit()
        if self._cache:
            self._cache.delete(alias)
        return True

    def _fetch(self, alias: str) -> Optional[URL]:
        """SELECT with row-level lock on PostgreSQL; plain SELECT on SQLite (no FOR UPDATE support)."""
        stmt = db.select(URL).filter_by(alias=alias)
        if db.engine.dialect.name != "sqlite":
            stmt = stmt.with_for_update()
        return db.session.execute(stmt).scalar_one_or_none()

    def _unique_alias(self, attempts: int = 5) -> str:
        for _ in range(attempts):
            alias = generate_alias()
            exists = db.session.execute(
                db.select(URL.id).filter_by(alias=alias)
            ).scalar_one_or_none()
            if not exists:
                return alias
        raise RuntimeError("Failed to generate a unique alias; please retry")
