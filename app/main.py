from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os

from app.core.database import init_db, async_session
from app.api.proxy import router as proxy_router
from app.api.management import router as management_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    async with async_session() as session:
        app.state.session = session
    yield


app = FastAPI(
    title="AI Gateway",
    description="Unified AI model access gateway with multi-provider support",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(proxy_router)
app.include_router(management_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "0.1.0"}


@app.get("/")
async def root():
    return {
        "name": "AI Gateway",
        "version": "0.1.0",
        "description": "Unified AI model access gateway",
    }
