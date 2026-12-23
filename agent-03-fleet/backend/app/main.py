from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.battery_rul_model import get_model
from app.config import settings
from app.db import async_session_factory, init_db
from app.fleet_simulator import seed_fleet_if_empty
from app.routers import fleet, health, simulator, tickets
from app.self_test_classifier import get_classifier


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    get_model()  # prime the RUL model's curated-curve cache
    get_classifier()  # train the self-test classifier once, not per-request
    async with async_session_factory() as session:
        await seed_fleet_if_empty(session)
    yield


app = FastAPI(title="Fleet Readiness Agent PoC", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(fleet.router)
app.include_router(tickets.router)
app.include_router(simulator.router)
