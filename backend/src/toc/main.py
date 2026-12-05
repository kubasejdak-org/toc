"""FastAPI application factory."""

from fastapi import APIRouter, Depends, FastAPI

from toc.auth import require_owner
from toc.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="TOC", docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.state.settings = settings or Settings()

    api = APIRouter(prefix="/api", dependencies=[Depends(require_owner)])

    @api.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(api)
    return app


def app_factory() -> FastAPI:
    """Entry point for ``uvicorn --factory``."""
    return create_app()
