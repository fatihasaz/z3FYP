"""
POST /api/targets
Accept a Python file (multipart) or raw text (JSON) and create a target row.
"""

import asyncio
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import utils.supabase_client as db

router = APIRouter(prefix="/api/targets", tags=["targets"])


class TextTarget(BaseModel):
    name: str
    source_code: str


@router.post("/text", summary="Submit Python source code as text")
async def upload_text(body: TextTarget):
    """Create a target from raw source code text."""
    if not body.source_code.strip():
        raise HTTPException(status_code=400, detail="source_code cannot be empty")

    filename = f"{body.name}.py" if not body.name.endswith(".py") else body.name
    target_id = await asyncio.to_thread(
        lambda: db.create_target(
            name=Path(filename).stem,
            filename=filename,
            source_code=body.source_code,
        )
    )
    if not target_id:
        raise HTTPException(status_code=500, detail="Failed to save target to database")

    return {"target_id": target_id, "name": body.name, "filename": filename}


@router.post("/file", summary="Upload a .py file")
async def upload_file(file: UploadFile = File(...)):
    """Upload a Python file and create a target row."""
    if not file.filename.endswith(".py"):
        raise HTTPException(status_code=400, detail="Only .py files are accepted")

    content = await file.read()
    source_code = content.decode("utf-8")

    if not source_code.strip():
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    name = Path(file.filename).stem
    target_id = await asyncio.to_thread(
        lambda: db.create_target(
            name=name,
            filename=file.filename,
            source_code=source_code,
        )
    )
    if not target_id:
        raise HTTPException(status_code=500, detail="Failed to save target to database")

    return {"target_id": target_id, "name": name, "filename": file.filename}


@router.get("/", summary="List all targets")
async def list_targets():
    """Return all targets stored in the database."""
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Database unavailable")

    rows = await asyncio.to_thread(
        lambda: client.table("targets").select("id, name, filename, created_at").order(
            "created_at", desc=True
        ).execute()
    )
    return {"targets": rows.data}
