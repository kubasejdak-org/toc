"""Authorization boundary.

M0 only provides the dependency seam: production requests are denied until Cloudflare Access token verification is
implemented (D-004); the explicit development bypass is allowed solely outside production (see ``Settings``).
"""

from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from toc.config import Settings


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def require_owner(settings: Annotated[Settings, Depends(get_settings)]) -> None:
    if settings.dev_auth_bypass:
        return
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
