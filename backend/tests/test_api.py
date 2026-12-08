import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import get_current_user_id
from app.db import Base, get_db
from app.main import app
import app.models as _models  # noqa

A, B = str(uuid.uuid4()), str(uuid.uuid4())
engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
Session = sessionmaker(bind=engine)
cur = {"u": A}


def _db():
    d = Session()
    try: yield d
    finally: d.close()


@pytest.fixture(autouse=True)
def setup():
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine); cur["u"] = A
    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_current_user_id] = lambda: cur["u"]
    yield
    app.dependency_overrides.clear()


c = TestClient(app)


def src(name="Freelancing"):
    return c.post("/api/sources", json={"name": name}).json()["id"]


def tx(sid, amt="100.50", d="2026-01-15", desc="job"):
    return c.post("/api/transactions", json={"income_source_id": sid, "amount": amt, "transaction_date": d, "description": desc})


def test_crud_and_confirm_delete():
    sid = src(); r = tx(sid); assert r.status_code == 201; tid = r.json()["id"]
    assert c.put(f"/api/transactions/{tid}", json={"income_source_id": sid, "amount": "200", "transaction_date": "2026-01-16", "description": "x"}).json()["amount"] == "200.00"
    assert c.get("/api/transactions").json()["total"] == 1
    assert c.delete(f"/api/transactions/{tid}").status_code == 400
    assert c.delete(f"/api/transactions/{tid}?confirm=true").status_code == 204
    assert c.get("/api/transactions").json()["total"] == 0


def test_invalid_input():
    sid = src()
    assert tx(sid, amt="-5").status_code == 422
    assert tx(sid, amt="0").status_code == 422
    assert tx(sid, d="not-a-date").status_code == 422
    assert tx(str(uuid.uuid4())).status_code == 404


def test_authorization_isolation():
    sid = src(); tid = tx(sid).json()["id"]
    cur["u"] = B
    assert c.get("/api/transactions").json()["total"] == 0
    assert c.put(f"/api/transactions/{tid}", json={"income_source_id": sid, "amount": "1", "transaction_date": "2026-01-01", "description": "x"}).status_code == 404
    assert tx(sid).status_code == 404  # cannot use another user's source
    assert c.delete(f"/api/transactions/{tid}?confirm=true").status_code == 404


def test_source_deactivate_keeps_transactions():
    sid = src(); tx(sid)
    c.put(f"/api/sources/{sid}", json={"name": "Freelancing", "is_active": False})
    assert c.get("/api/transactions").json()["total"] == 1


def test_analytics_and_zero_months():
    s1, s2 = src("A"), src("B")
    tx(s1, "100", "2026-01-10"); tx(s2, "300", "2026-03-05")
    r = c.get("/api/analytics?start=2026-01-01&end=2026-03-31").json()
    assert r["total"] == 400.0 and r["count"] == 2
    assert r["average_monthly"] == 133.33  # zero-income Feb included
    assert r["highest_month"]["month"] == "2026-03" and r["lowest_month"]["month"] == "2026-02"
    assert r["top_source"]["name"] == "B" and round(r["top_source"]["percentage"]) == 75
    assert r["month_over_month"][0]["growth_pct"] is None or r["month_over_month"][0]["growth_pct"] == -100.0


def test_empty_dataset():
    r = c.get("/api/analytics?start=2026-01-01&end=2026-02-28").json()
    assert r["total"] == 0 and r["highest_month"] is None and r["sources"] == []


def test_filters_and_export():
    sid = src(); tx(sid, "10", "2026-01-01", "alpha"); tx(sid, "20", "2026-02-01", "beta")
    assert c.get("/api/transactions?q=alp").json()["total"] == 1
    assert c.get("/api/transactions?start=2026-02-01").json()["total"] == 1
    assert c.get("/api/transactions?sort=amount_desc").json()["items"][0]["amount"] == "20.00"
    assert "alpha" in c.get("/api/export/csv").text and len(c.get("/api/export/json").json()) == 2


def test_login_and_seed_sources():
    assert c.post("/api/login", json={"email": "abc@abc", "password": "wrong"}).status_code == 401
    r = c.post("/api/login", json={"email": "abc@abc", "password": "abc"})
    assert r.status_code == 200 and r.json()["token"]
    import uuid as _u
    cur["u"] = str(_u.uuid5(_u.NAMESPACE_DNS, "abc@abc"))
    assert len(c.get("/api/sources").json()) == 6
