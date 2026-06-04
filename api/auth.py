"""
FastAPI dependency: validates the Supabase JWT from the Authorization header.
Usage:  router = APIRouter(dependencies=[Depends(require_auth)])
"""

import asyncio
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import utils.supabase_client as db

_bearer = HTTPBearer(auto_error=True)


async def require_auth(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
):
    """Return the authenticated Supabase user or raise 401."""
    token = credentials.credentials
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Auth service unavailable")

    try:
        result = await asyncio.to_thread(lambda: client.auth.get_user(token))
        print(f"[auth] get_user result: user={result.user.email if result.user else None}", flush=True)
        if not result.user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                detail="Invalid or expired token")
        return result.user
    except HTTPException:
        raise
    except Exception as e:
        print(f"[auth] get_user exception: {type(e).__name__}: {e}", flush=True)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Invalid or expired token")
