"""FastAPI application entry point for AquaSense AI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import IS_POSTGRES
from app.database.connection import Base, SessionLocal, engine
from app.database.seed import seed_initial_data
from app.routes.api import router as api_router
from app.services.ml_service import ml_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not IS_POSTGRES:
        Base.metadata.create_all(bind=engine)
    ml_service.reload()
    with SessionLocal() as db:
        seed_initial_data(db)
    yield


app = FastAPI(
    title="AquaSense AI API",
    description="Smart Water Quality Monitoring & Risk Assessment — Supabase Postgres + FastAPI",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
