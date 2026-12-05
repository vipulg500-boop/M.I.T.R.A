from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os

load_dotenv()

from database import engine, Base
import models  # noqa: F401 — ensures all models are registered

from routers import (
    auth,
    exams,
    timetable,
    transport,
    faculty,
    events,
    chatbot,
    notifications,
    smart_docs,
)
from routers import smart_docs_reviews
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Auto-create all DB tables on startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="MITRA — Smart Campus Assistant API",
    description=(
        "Backend API for MITRA (Multipurpose Information & Technical Resource Assistant) "
        "— BMSIT Smart Campus Chatbot. Built with FastAPI + PostgreSQL."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS — allow the React frontend to talk to this API ───
# CORS configuration

allowed_origins = [
    "http://localhost:3000",
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]

frontend_url = os.getenv("FRONTEND_URL")

if frontend_url:
    allowed_origins.append(frontend_url.rstrip("/"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register all routers ───────────────────────────────────
app.include_router(auth.router)
app.include_router(exams.router)
app.include_router(timetable.router)
app.include_router(transport.router)
app.include_router(faculty.router)
app.include_router(events.router)
app.include_router(chatbot.router)
app.include_router(notifications.router)
app.include_router(smart_docs.router)
app.include_router(smart_docs_reviews.router)

@app.get("/", tags=["Health"])
async def root():
    return {
        "status": "ok",
        "project": "MITRA — Smart Campus Assistant",
        "college": "BMSIT",
        "docs": "/docs",
        "version": "1.0.0",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "healthy"}
