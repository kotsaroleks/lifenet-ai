from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import init_db
from app.routers import cases, flags, health, reports


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    # No auto-seed on startup -- the Review Queue's empty state before
    # "Load Demo Batch" is clicked is the intended first demo beat.
    yield


app = FastAPI(title="Clinical Quality & Compliance Agent PoC", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(cases.router)
app.include_router(flags.router)
app.include_router(reports.router)
