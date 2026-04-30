"""
GET  /api/agents          — List all agents with current status
GET  /api/agents/{order}  — Single agent by order (1-7)
"""

import asyncio
from fastapi import APIRouter, HTTPException
import utils.supabase_client as db

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("/", summary="List all agents and their current status")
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
