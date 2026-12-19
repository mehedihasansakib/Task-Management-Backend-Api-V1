
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.core.config import settings
from app.db.session import engine, AsyncSessionLocal

# API routers
from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.projects import router as projects_router
from app.api.v1.activities import router as activities_router
from app.api.v1.tasks import router as tasks_router
from app.api.v1.comments import router as comments_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1 import notifications


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Startup: verify database connection
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))

    print("Database connected successfully.")

    yield

    # Shutdown
    await engine.dispose()

    print("Database connection closed.")


app = FastAPI(
    title=settings.APP_NAME,
    description="Production-oriented Task Management REST API",
    version="1.0.0",
    lifespan=lifespan,
)


# Register API routers
app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
app.include_router(tasks_router, prefix="/api/v1")
app.include_router(comments_router, prefix="/api/v1")
app.include_router(activities_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(notifications.router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "message": "Welcome to Task Management API",
        "status": "running",
    }


@app.get("/health")
async def health_check():

    async with AsyncSessionLocal() as session:
        await session.execute(text("SELECT 1"))

    return {
        "status": "healthy",
        "database": "connected",
    }
