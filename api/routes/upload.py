"""
POST /api/targets
Accept a Python file (multipart) or raw text (JSON) and create a target row.
"""

import asyncio
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
from api.auth import require_auth
from pydantic import BaseModel

import utils.supabase_client as db

router = APIRouter(prefix="/api/targets", tags=["targets"],
                   dependencies=[Depends(require_auth)])

MAX_FILE_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "50"))
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
MAX_TEXT_SIZE_BYTES = MAX_FILE_SIZE_BYTES
_CHUNK = 1024 * 1024  # 1 MB read chunks


class TextTarget(BaseModel):
    name: str
    source_code: str


@router.post("/text", summary="Submit Python source code as text")
async def upload_text(body: TextTarget):
    """Create a target from raw source code text."""
    if not body.source_code.strip():
        raise HTTPException(status_code=400, detail="source_code cannot be empty")

    if len(body.source_code.encode()) > MAX_TEXT_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Source code too large. Maximum is {MAX_FILE_SIZE_MB} MB.",
        )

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
    if not file.filename or not file.filename.endswith(".py"):
        raise HTTPException(status_code=400, detail="Only .py files are accepted")

    # Read in chunks to avoid loading the entire file into memory at once,
    # and to enforce the size limit without buffering past it.
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(_CHUNK)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum allowed size is {MAX_FILE_SIZE_MB} MB.",
            )
        chunks.append(chunk)

    try:
        source_code = b"".join(chunks).decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be valid UTF-8 text.")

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
@router.get("", include_in_schema=False)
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
