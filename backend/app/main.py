from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models as _models  # noqa: F401  (registers tables)
from app.api.routes import router
from app.core.config import settings
from app.core.security import get_current_user_id
from app.db import Base, engine


@asynccontextmanager
async def lifespan(_app):
    Base.metadata.create_all(engine)  # creates missing tables only; never drops data
    yield


app = FastAPI(title="INCOME OS API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/me")
def me(user_id: str = Depends(get_current_user_id)):
    return {"user_id": user_id}
