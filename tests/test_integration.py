import pytest


# ── Health ──────────────────────────────────────────────────────────────────

def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


# ── Create ───────────────────────────────────────────────────────────────────

def test_shorten_returns_201(client):
    r = client.post("/api/shorten", json={"url": "https://example.com"})
    assert r.status_code == 201
    data = r.get_json()
    assert "alias" in data and "short_url" in data
    assert data["access_count"] == 0


def test_shorten_custom_alias(client):
    r = client.post("/api/shorten", json={"url": "https://example.com", "alias": "mylink"})
    assert r.status_code == 201
    assert r.get_json()["alias"] == "mylink"


def test_shorten_duplicate_alias_returns_409(client):
    client.post("/api/shorten", json={"url": "https://a.com", "alias": "dup"})
    r = client.post("/api/shorten", json={"url": "https://b.com", "alias": "dup"})
    assert r.status_code == 409
    assert "taken" in r.get_json()["error"].lower()


def test_shorten_missing_url_returns_400(client):
    r = client.post("/api/shorten", json={})
    assert r.status_code == 400


def test_shorten_invalid_url_scheme_returns_400(client):
    r = client.post("/api/shorten", json={"url": "ftp://bad-scheme.com"})
    assert r.status_code == 400


def test_shorten_invalid_alias_chars_returns_400(client):
    r = client.post("/api/shorten", json={"url": "https://a.com", "alias": "has space!"})
    assert r.status_code == 400


def test_shorten_with_ttl(client):
    r = client.post("/api/shorten", json={"url": "https://example.com", "ttl": 300})
    assert r.status_code == 201
    assert r.get_json()["expires_at"] is not None


# ── Redirect ─────────────────────────────────────────────────────────────────

def test_redirect(client):
    client.post("/api/shorten", json={"url": "https://example.com", "alias": "redir"})
    r = client.get("/redir", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["Location"] == "https://example.com"


def test_redirect_increments_access_count(client):
    client.post("/api/shorten", json={"url": "https://example.com", "alias": "cnt"})
    client.get("/cnt", follow_redirects=False)
    client.get("/cnt", follow_redirects=False)
    r = client.get("/api/urls/cnt")
    assert r.get_json()["access_count"] == 2


def test_redirect_unknown_alias_returns_404(client):
    r = client.get("/doesnotexist", follow_redirects=False)
    assert r.status_code == 404


# ── Metadata ─────────────────────────────────────────────────────────────────

def test_metadata(client):
    client.post("/api/shorten", json={"url": "https://example.com", "alias": "meta"})
    r = client.get("/api/urls/meta")
    assert r.status_code == 200
    data = r.get_json()
    assert data["original_url"] == "https://example.com"
    assert "created_at" in data


def test_metadata_not_found(client):
    r = client.get("/api/urls/ghost")
    assert r.status_code == 404


# ── Delete ────────────────────────────────────────────────────────────────────

def test_delete(client):
    client.post("/api/shorten", json={"url": "https://example.com", "alias": "todel"})
    r = client.delete("/api/urls/todel")
    assert r.status_code == 204
    assert client.get("/todel", follow_redirects=False).status_code == 404


def test_delete_not_found(client):
    r = client.delete("/api/urls/nope")
    assert r.status_code == 404
