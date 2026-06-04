"""
BugSlayer AI — FastAPI Server
Run with:  uvicorn api.server:app --reload --port 8000
"""

import os
import sys

# Make sure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from dotenv import load_dotenv

load_dotenv()

from api.routes.upload  import router as upload_router, MAX_FILE_SIZE_MB, MAX_FILE_SIZE_BYTES
from api.routes.runs    import router as runs_router
from api.routes.results import router as results_router
from api.routes.stream  import router_sse as stream_router
from api.routes.agents  import router as agents_router
from api.routes.config  import router as config_router


class UploadSizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject oversized uploads early via Content-Length before the body is read."""

    async def dispatch(self, request: Request, call_next):
        if request.method in ("POST", "PUT", "PATCH"):
            content_length = request.headers.get("content-length")
            if content_length and int(content_length) > MAX_FILE_SIZE_BYTES:
                return JSONResponse(
                    {"detail": f"Request body too large. Maximum is {MAX_FILE_SIZE_MB} MB."},
                    status_code=413,
                )
        return await call_next(request)


app = FastAPI(
    title="BugSlayer AI",
    description="Multi-Agent Formal Verification API powered by Z3 + Groq",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    redirect_slashes=False,
)

# ── CORS ───────────────────────────────────────────────────────────────────────
# During development allow all origins; tighten this to your frontend URL in prod.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(UploadSizeLimitMiddleware)

# ── Routes ─────────────────────────────────────────────────────────────────────
app.include_router(upload_router)
app.include_router(runs_router)
app.include_router(results_router)
app.include_router(stream_router)
app.include_router(agents_router)
app.include_router(config_router)


# ── Health check ───────────────────────────────────────────────────────────────
@app.get("/health", tags=["meta"])
async def health():
    import utils.supabase_client as db
    client = db._get_client()
    return {
        "status": "ok",
        "supabase": "connected" if client else "unavailable",
    }


@app.get("/", tags=["meta"])
async def root():
    return {"message": "BugSlayer AI API — see /docs for endpoints"}
