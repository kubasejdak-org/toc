"""Serving of the built single-page frontend from the backend process (D-015)."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

_NOT_BUILT_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>TOC</title></head>
<body style="font-family: sans-serif; max-width: 40rem; margin: 3rem auto; line-height: 1.5">
<h1>TOC</h1>
<p>The backend is running, but the frontend has not been built.</p>
<p>Build it with <code>npm run build</code> in <code>frontend/</code>, or use the Vite development server
(<code>just dev</code>, <a href="http://localhost:5173">http://localhost:5173</a>).</p>
<p>API documentation: <a href="/api/docs">/api/docs</a></p>
</body></html>
"""


class SPAStaticFiles(StaticFiles):
    """Static files with a fallback to ``index.html`` for client-side routes.

    Only extension-less paths outside ``/api`` fall back, so missing assets and unknown API routes still return 404.
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            response = await super().get_response(path, scope)
        except HTTPException as exc:
            if exc.status_code != 404 or not _is_client_route(path):
                raise
            response = await super().get_response("index.html", scope)

        if response.headers.get("content-type", "").startswith("text/html"):
            response.headers["Cache-Control"] = "no-cache"
        return response


def _is_client_route(path: str) -> bool:
    first_segment = path.split("/", 1)[0]
    last_segment = path.rsplit("/", 1)[-1]
    return first_segment != "api" and "." not in last_segment


def mount_frontend(app: FastAPI, dist_dir: Path) -> None:
    """Serve ``dist_dir`` at ``/``. Must be called after all API routes are registered."""
    if (dist_dir / "index.html").is_file():
        app.mount("/", SPAStaticFiles(directory=dist_dir, html=True), name="frontend")
        return

    @app.get("/", include_in_schema=False)
    def frontend_not_built() -> HTMLResponse:
        return HTMLResponse(_NOT_BUILT_PAGE)
