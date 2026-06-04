"""
GET  /api/agents          — List all agents with current status
GET  /api/agents/{order}  — Single agent by order (1-7)
"""

import asyncio
from fastapi import APIRouter, Depends, HTTPException
import utils.supabase_client as db
from api.auth import require_auth

router = APIRouter(prefix="/api/agents", tags=["agents"],
                   dependencies=[Depends(require_auth)])


@router.get("/", summary="List all agents and their current status")
@router.get("", include_in_schema=False)
async def list_agents():
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Database unavailable")

    rows = await asyncio.to_thread(
        lambda: client.table("agents").select("*").order("agent_order").execute()
    )
    return {"agents": rows.data}


@router.get("/{order}", summary="Get a single agent by order (1-7)")
async def get_agent(order: int):
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Database unavailable")

    rows = await asyncio.to_thread(
        lambda: client.table("agents").select("*").eq("agent_order", order).execute()
    )
    if not rows.data:
        raise HTTPException(status_code=404, detail=f"Agent {order} not found")
    return rows.data[0]
