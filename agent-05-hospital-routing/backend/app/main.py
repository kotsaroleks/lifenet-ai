from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import async_session_factory, init_db
from app.hospital_network import seed_if_empty
from app.routers import health, network, routing, simulator


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    async with async_session_factory() as session:
        await seed_if_empty(session)
    yield


app = FastAPI(title="Hospital Capacity & Routing Agent PoC", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(network.router)
app.include_router(routing.router)
app.include_router(simulator.router)
