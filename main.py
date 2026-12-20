
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging_config import setup_logging
from app.core.middleware import RequestLoggingMiddleware
from app.core.openapi_tags import tags_metadata
from app.db.session import AsyncSessionLocal, engine

setup_logging()

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting Task Management API")

    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))

    logger.info("Database connected successfully")

    yield

    logger.info("Shutting down Task Management API")

    await engine.dispose()

    logger.info("Database connection closed")


app = FastAPI(
    title=settings.APP_NAME,
    description="""
    # Task Management System API

    Production-oriented REST API for managing projects,
    tasks, team members, comments and notifications.

    ## Main Features

    - JWT authentication
    - Refresh token rotation
    - User management
    - Project and team management
    - Task assignment and tracking
    - Comments and activity history
    - Dashboard and reporting
    - Notifications
    - Background email processing
    """,
    version="1.0.0",
    contact={
        "name": "API Support",
        "email": "support@example.com",
    },
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
    openapi_tags=tags_metadata,
)

app.add_middleware(RequestLoggingMiddleware)

app.include_router(
    api_router,
    prefix="/api/v1",
)


@app.get("/", tags=["General"])
async def root():
    return {
        "message": "Welcome to Task Management API",
        "status": "running",
        "version": "1.0.0",
    }


@app.get("/health", tags=["Monitoring"])
async def health_check():

    async with AsyncSessionLocal() as session:
        await session.execute(text("SELECT 1"))

    return {
        "status": "healthy",
        "database": "connected",
    }
