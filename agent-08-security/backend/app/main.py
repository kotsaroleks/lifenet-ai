from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.connection_manager import ConnectionManager
from app.db import init_db
from app.routers import health, incidents, simulator, telemetry
from app.telemetry_producer import TelemetryProducer


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()

    manager = ConnectionManager()
    producer = TelemetryProducer(manager)
    app.state.connection_manager = manager
    app.state.telemetry_producer = producer
    producer.start()

    yield

    await producer.stop()


app = FastAPI(title="Security & Anomaly Watch Agent PoC", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(telemetry.router)
app.include_router(incidents.router)
app.include_router(simulator.router)
