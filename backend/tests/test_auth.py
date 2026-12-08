import time
import jwt
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app

client = TestClient(app)
settings.jwt_secret = "test-secret-test-secret-test-secret-32"


def token(sub="11111111-1111-1111-1111-111111111111", aud="authenticated", exp=3600, secret=None):
    return jwt.encode(
        {"sub": sub, "aud": aud, "exp": int(time.time()) + exp},
        secret or settings.jwt_secret, algorithm="HS256")


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_me_requires_token():
    assert client.get("/api/me").status_code == 401


def test_me_valid_token():
    r = client.get("/api/me", headers={"Authorization": f"Bearer {token()}"})
    assert r.status_code == 200 and r.json()["user_id"].startswith("1111")


def test_rejects_expired_wrong_secret_wrong_audience():
    for t in (token(exp=-10), token(secret="x" * 40), token(aud="anon")):
        assert client.get("/api/me", headers={"Authorization": f"Bearer {t}"}).status_code == 401
