from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import init_db
from app.routers import alerts, dashboard, health, runs
from app.run_manager import run_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await run_manager.shutdown()


app = FastAPI(title="Pre-Arrival Triage & Handoff Agent PoC", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(runs.router)
app.include_router(alerts.router)
app.include_router(dashboard.router)
