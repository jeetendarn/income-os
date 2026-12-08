import csv, hmac, io, json, time, uuid
from datetime import date

import jwt
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_current_user_id
from app.db import get_db
from app.models import IncomeSource, Transaction
from app.schemas import SourceIn, SourceOut, TxIn, TxOut
from app.services.analytics import compute

router = APIRouter(prefix="/api")
SAMPLE_SOURCES = ["Full-time Salary", "Freelancing", "Consulting", "Online Business", "Investments", "Other Income"]


class LoginIn(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    ok_email = hmac.compare_digest(body.email.strip().lower().encode(), settings.app_login_email.lower().encode())
    ok_pw = hmac.compare_digest(body.password.encode(), settings.app_login_password.encode())
    if not (ok_email and ok_pw):
        raise HTTPException(401, "Wrong email or password")
    user = uuid.uuid5(uuid.NAMESPACE_DNS, settings.app_login_email.lower())
    if not db.scalar(select(func.count()).select_from(IncomeSource).where(IncomeSource.user_id == user)):
        db.add_all([IncomeSource(user_id=user, name=n) for n in SAMPLE_SOURCES]); db.commit()
    token = jwt.encode({"sub": str(user), "aud": "authenticated", "exp": int(time.time()) + 30 * 86400},
                       settings.jwt_secret, algorithm="HS256")
    return {"token": token}


def uid(user: str = Depends(get_current_user_id)) -> uuid.UUID:
    return uuid.UUID(user)


def _source(db, user, sid):
    s = db.scalar(select(IncomeSource).where(IncomeSource.id == sid, IncomeSource.user_id == user))
    if not s:
        raise HTTPException(404, "Income source not found")
    return s


def _tx(db, user, tid):
    t = db.scalar(select(Transaction).where(Transaction.id == tid, Transaction.user_id == user))
    if not t:
        raise HTTPException(404, "Transaction not found")
    return t


@router.get("/sources", response_model=list[SourceOut])
def list_sources(db: Session = Depends(get_db), user=Depends(uid)):
    return db.scalars(select(IncomeSource).where(IncomeSource.user_id == user).order_by(IncomeSource.name)).all()


@router.post("/sources", response_model=SourceOut, status_code=201)
def create_source(body: SourceIn, db: Session = Depends(get_db), user=Depends(uid)):
    s = IncomeSource(user_id=user, **body.model_dump())
    db.add(s); db.commit(); db.refresh(s)
    return s


@router.put("/sources/{sid}", response_model=SourceOut)
def update_source(sid: uuid.UUID, body: SourceIn, db: Session = Depends(get_db), user=Depends(uid)):
    s = _source(db, user, sid)
    for k, v in body.model_dump().items():
        setattr(s, k, v)
    db.commit(); db.refresh(s)
    return s


@router.post("/transactions", response_model=TxOut, status_code=201)
def create_tx(body: TxIn, db: Session = Depends(get_db), user=Depends(uid)):
    _source(db, user, body.income_source_id)  # ownership check
    t = Transaction(user_id=user, **body.model_dump())
    db.add(t); db.commit(); db.refresh(t)
    return t


@router.get("/transactions")
def list_tx(q: str | None = None, source_id: uuid.UUID | None = None, start: date | None = None,
            end: date | None = None, sort: str = "date_desc", page: int = Query(1, ge=1),
            size: int = Query(20, ge=1, le=200), db: Session = Depends(get_db), user=Depends(uid)):
    stmt = select(Transaction).where(Transaction.user_id == user)
    if q: stmt = stmt.where(Transaction.description.ilike(f"%{q}%"))
    if source_id: stmt = stmt.where(Transaction.income_source_id == source_id)
    if start: stmt = stmt.where(Transaction.transaction_date >= start)
    if end: stmt = stmt.where(Transaction.transaction_date <= end)
    order = {"amount_asc": Transaction.amount.asc(), "amount_desc": Transaction.amount.desc(),
             "date_asc": Transaction.transaction_date.asc()}.get(sort, Transaction.transaction_date.desc())
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(order).offset((page - 1) * size).limit(size)).all()
    return {"total": total, "page": page, "size": size, "items": [TxOut.model_validate(i) for i in items]}


@router.put("/transactions/{tid}", response_model=TxOut)
def update_tx(tid: uuid.UUID, body: TxIn, db: Session = Depends(get_db), user=Depends(uid)):
    t = _tx(db, user, tid)
    _source(db, user, body.income_source_id)
    for k, v in body.model_dump().items():
        setattr(t, k, v)
    db.commit(); db.refresh(t)
    return t


@router.delete("/transactions/{tid}", status_code=204)
def delete_tx(tid: uuid.UUID, confirm: bool = False, db: Session = Depends(get_db), user=Depends(uid)):
    if not confirm:
        raise HTTPException(400, "Deletion requires confirm=true")
    db.delete(_tx(db, user, tid)); db.commit()


@router.get("/analytics")
def analytics(start: date, end: date, db: Session = Depends(get_db), user=Depends(uid)):
    if end < start:
        raise HTTPException(422, "end must be on or after start")
    rows = db.execute(select(Transaction.transaction_date, Transaction.amount, Transaction.income_source_id)
                      .where(Transaction.user_id == user, Transaction.transaction_date.between(start, end))).all()
    names = {s.id: s.name for s in db.scalars(select(IncomeSource).where(IncomeSource.user_id == user))}
    return compute([tuple(r) for r in rows], names, start, end)


@router.get("/export/{fmt}")
def export(fmt: str, db: Session = Depends(get_db), user=Depends(uid)):
    names = {s.id: s.name for s in db.scalars(select(IncomeSource).where(IncomeSource.user_id == user))}
    txs = db.scalars(select(Transaction).where(Transaction.user_id == user).order_by(Transaction.transaction_date)).all()
    recs = [{"date": str(t.transaction_date), "source": names.get(t.income_source_id, ""), "amount": str(t.amount),
             "description": t.description, "notes": t.notes or ""} for t in txs]
    if fmt == "json":
        return Response(json.dumps(recs, indent=2), media_type="application/json",
                        headers={"Content-Disposition": "attachment; filename=income-os.json"})
    if fmt == "csv":  # UTF-8 BOM so Excel opens it correctly
        buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=["date", "source", "amount", "description", "notes"])
        w.writeheader(); w.writerows(recs)
        return Response("\ufeff" + buf.getvalue(), media_type="text/csv",
                        headers={"Content-Disposition": "attachment; filename=income-os.csv"})
    raise HTTPException(404, "Unsupported format (use csv or json)")
