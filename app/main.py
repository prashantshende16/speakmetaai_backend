from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.conversation import router as conversation_router
from app.api.correction import router as correction_router
from app.api.health import router as health_router
from app.api.profile import router as profile_router
from app.api.progress import router as progress_router
from app.api.settings import router as settings_router
from app.api.translation import router as translation_router
from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.services.seed_service import seed_learning_roadmap


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite database tables and seed Chapter 1 roadmap on startup."""
    init_db()
    with SessionLocal() as db:
        seed_learning_roadmap(db)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Backend API for SpeakMate AI – English Speaking, Communication & Interview Preparation",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(profile_router, prefix="/api")
app.include_router(settings_router, prefix="/api")
app.include_router(progress_router, prefix="/api")
app.include_router(conversation_router, prefix="/api")
app.include_router(correction_router, prefix="/api")
app.include_router(translation_router, prefix="/api")


@app.get("/", tags=["Root"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/api/health",
    }
