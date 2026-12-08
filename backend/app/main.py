from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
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


# Serve the built frontend (Docker/production) so the whole app lives at one URL.
_static = Path(settings.static_dir) if settings.static_dir else Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (_static / "index.html").is_file():
    if (_static / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=_static / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(404)
        f = (_static / full_path).resolve()
        if full_path and f.is_file() and _static.resolve() in f.parents:
            return FileResponse(f)
        return FileResponse(_static / "index.html")
