"""
BugSlayer AI — FastAPI Server
Run with:  uvicorn api.server:app --reload --port 8000
"""

import os
import sys

# Make sure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from api.routes.upload  import router as upload_router
from api.routes.runs    import router as runs_router
from api.routes.results import router as results_router
from api.routes.stream  import router_sse as stream_router
from api.routes.agents  import router as agents_router
from api.routes.config  import router as config_router

app = FastAPI(
    title="BugSlayer AI",
    description="Multi-Agent Formal Verification API powered by Z3 + Groq",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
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
