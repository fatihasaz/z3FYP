"""
GET   /api/config              — Fetch current system config
PATCH /api/config              — Update system config fields
GET   /api/config/integrations — API integration tiles
GET   /api/config/compliance   — Compliance standards list
PATCH /api/config/compliance/{id} — Toggle a standard on/off
"""

import asyncio
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from api.auth import require_auth
import utils.supabase_client as db

router = APIRouter(prefix="/api/config", tags=["config"],
                   dependencies=[Depends(require_auth)])


# ── System Config ──────────────────────────────────────────────────────────────

class ConfigPatch(BaseModel):
    ai_model: Optional[str] = None
    context_window_k: Optional[int] = None
    z3_engine_enabled: Optional[bool] = None
    llm_engine_enabled: Optional[bool] = None
    static_analysis_enabled: Optional[bool] = None


@router.get("/", summary="Get system config")
@router.get("", include_in_schema=False)
async def get_config():
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Database unavailable")

    rows = await asyncio.to_thread(
        lambda: client.table("system_config").select("*").limit(1).execute()
    )
    if not rows.data:
        raise HTTPException(status_code=404, detail="System config not initialised")
    return rows.data[0]


@router.patch("/", summary="Update system config")
@router.patch("", include_in_schema=False)
async def patch_config(body: ConfigPatch):
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Database unavailable")

    rows = await asyncio.to_thread(
        lambda: client.table("system_config").select("id").limit(1).execute()
    )
    if not rows.data:
        raise HTTPException(status_code=404, detail="System config not initialised")

    config_id = rows.data[0]["id"]
    payload = {k: v for k, v in body.model_dump().items() if v is not None}
    if not payload:
        raise HTTPException(status_code=400, detail="No fields to update")

    from datetime import datetime, timezone
    payload["updated_at"] = datetime.now(timezone.utc).isoformat()

    updated = await asyncio.to_thread(
        lambda: client.table("system_config").update(payload).eq("id", config_id).execute()
    )
    return updated.data[0]


# ── API Integrations ───────────────────────────────────────────────────────────

@router.get("/integrations", summary="List API integration tiles")
async def get_integrations():
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Database unavailable")

    rows = await asyncio.to_thread(
        lambda: client.table("api_integrations").select("*").execute()
    )
    return {"integrations": rows.data}


# ── Compliance Standards ───────────────────────────────────────────────────────

@router.get("/compliance", summary="List compliance standards")
async def get_compliance():
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Database unavailable")

    rows = await asyncio.to_thread(
        lambda: client.table("compliance_standards").select("*").execute()
    )
    return {"standards": rows.data}


class CompliancePatch(BaseModel):
    is_active: bool


@router.patch("/compliance/{standard_id}", summary="Toggle a compliance standard")
async def patch_compliance(standard_id: str, body: CompliancePatch):
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Database unavailable")

    rows = await asyncio.to_thread(
        lambda: client.table("compliance_standards")
        .update({"is_active": body.is_active}).eq("id", standard_id).execute()
    )
    if not rows.data:
        raise HTTPException(status_code=404, detail="Standard not found")
    return rows.data[0]
