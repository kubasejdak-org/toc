"""FastAPI application factory."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from toc import api as notes_api
from toc import changelog_api
from toc.auth import require_owner
from toc.config import Settings
from toc.demo_data import seed_demo_data
from toc.errors import (
    InvalidFileError,
    NotFoundError,
    PromotionIncompleteError,
    PromotionMismatchError,
    StaleRevisionError,
)
from toc.frontend import mount_frontend
from toc.store import Store
from toc.version import resolve_version


def _error(status_code: int, error: Exception, **extra: str) -> JSONResponse:
    return JSONResponse({"detail": str(error), **extra}, status_code=status_code)


def _not_found(_: Request, error: Exception) -> JSONResponse:
    return _error(status.HTTP_404_NOT_FOUND, error)


def _invalid_file(_: Request, error: Exception) -> JSONResponse:
    return _error(status.HTTP_409_CONFLICT, InvalidFileError(f"Stored file is not usable: {error}"))


def _stale(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, StaleRevisionError)
    return _error(status.HTTP_412_PRECONDITION_FAILED, error, current_revision=error.current_revision)


def _promotion_incomplete(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, PromotionIncompleteError)
    return _error(status.HTTP_500_INTERNAL_SERVER_ERROR, error, current_revision=error.current_revision)


def _promotion_mismatch(_: Request, error: Exception) -> JSONResponse:
    return _error(status.HTTP_409_CONFLICT, error)


def _invalid_request(_: Request, error: Exception) -> JSONResponse:
    """Like FastAPI's default, but without echoing the input, which may be unencodable and is private content."""
    assert isinstance(error, RequestValidationError)
    detail = [
        {"loc": [str(part).encode(errors="backslashreplace").decode() for part in item["loc"]], "msg": item["msg"]}
        for item in error.errors()
    ]
    return JSONResponse({"detail": detail}, status_code=status.HTTP_422_UNPROCESSABLE_CONTENT)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    # A failure here (unwritable workspace, failed migration) stops the server.
    app.state.store.open()
    if app.state.settings.demo_data:
        seed_demo_data(app.state.store)
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="TOC", docs_url="/api/docs", openapi_url="/api/openapi.json", lifespan=_lifespan)
    app.state.settings = settings or Settings()
    app.state.store = Store(app.state.settings.workspace_dir)

    api = APIRouter(prefix="/api", dependencies=[Depends(require_owner)])

    @api.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": resolve_version(app.state.settings).display}

    api.include_router(notes_api.router)
    api.include_router(changelog_api.router)
    app.include_router(api)
    app.add_exception_handler(RequestValidationError, _invalid_request)
    app.add_exception_handler(NotFoundError, _not_found)
    app.add_exception_handler(InvalidFileError, _invalid_file)
    app.add_exception_handler(StaleRevisionError, _stale)
    app.add_exception_handler(PromotionIncompleteError, _promotion_incomplete)
    app.add_exception_handler(PromotionMismatchError, _promotion_mismatch)
    if app.state.settings.frontend_dist_dir is not None:
        # Last, so the catch-all mount never shadows an API route.
        mount_frontend(app, app.state.settings.frontend_dist_dir)
    return app


def app_factory() -> FastAPI:
    """Entry point for ``uvicorn --factory``."""
    # Uvicorn configures only its own loggers; without this, migration and verification messages are lost.
    logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s: %(message)s")
    return create_app()
