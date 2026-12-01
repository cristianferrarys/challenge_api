import asyncio
import logging

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.database import engine

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/health",
    tags=["Health"],
)


@router.get("/live")
async def liveness():

    return {
        "status": "alive",
    }


async def check_database() -> None:

    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))


@router.get("/ready")
async def readiness():

    try:
        await asyncio.wait_for(
            check_database(),
            timeout=3.0,
        )

        return {
            "status": "ready",
            "database": "up",
        }

    except Exception:
        logger.exception("Database health check failed")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "not_ready",
                "database": "down",
            },
        )
