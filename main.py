from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import asyncpg
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel

# Load environment variables from .env file in the current directory
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
SHARED_TOKEN = os.getenv("UPDATER_SHARED_TOKEN", "").strip()

app = FastAPI(title="Updater Auth API", version="1.0.0")
_pool: asyncpg.Pool | None = None


class ValidateRequest(BaseModel):
    account_email: str
    device_id: str
    app_version: str | None = None


def _format_validation_row(row: asyncpg.Record) -> dict[str, Any]:
    return {
        "allowed": bool(row["allowed"]),
        "reason_code": row["reason_code"],
        "message": row["message"],
        "account_id": str(row["account_id"]) if row["account_id"] else None,
        "active_device_count": row["active_device_count"],
        "max_devices": row["max_devices"],
    }


@app.on_event("startup")
async def startup() -> None:
    global _pool
    if not DATABASE_URL:
        return
    try:
        _pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=5)
    except Exception as e:
        # Log the error but don't fail startup - allows health check to work
        # and requests will fail with a clear 500 error about database
        print(f"[WARNING] Failed to connect to database on startup: {e}")
        _pool = None


@app.on_event("shutdown")
async def shutdown() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "ok": True,
        "db_configured": bool(DATABASE_URL),
        "token_required": bool(SHARED_TOKEN),
    }


@app.post("/updater/validate")
async def validate(
    payload: ValidateRequest,
    request: Request,
    x_updater_token: str | None = Header(default=None),
) -> dict[str, Any]:
    if SHARED_TOKEN and x_updater_token != SHARED_TOKEN:
        raise HTTPException(status_code=403, detail="invalid updater token")

    if _pool is None:
        raise HTTPException(status_code=500, detail="database is not configured")

    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    try:
        async with _pool.acquire() as conn:
            row = await conn.fetchrow(
                "select * from public.validate_updater_access($1,$2,$3,$4,$5)",
                payload.account_email,
                payload.device_id,
                payload.app_version or "",
                client_ip,
                user_agent,
            )
    except Exception as e:
        # Log the DB error for diagnosis (appears in Render logs)
        print(f"[ERROR] Database query failed: {e}")
        raise HTTPException(status_code=500, detail="validation failed: database error")

    if row is None:
        print("[ERROR] validate_updater_access returned no row")
        raise HTTPException(status_code=500, detail="validation failed")

    return _format_validation_row(row)
