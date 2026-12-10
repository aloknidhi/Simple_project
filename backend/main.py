import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db
from .routes import auth, sources, conversations, knowledge, plans, activities, analytics


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Personal AI Brain — Simple_project Backend",
    version="1.0.0",
    description="FastAPI backend implementing the documented /api/v1 contract (auth, sources, conversations, knowledge, plans, activities, analytics).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_V1_PREFIX = "/api/v1"

app.include_router(auth.router, prefix=API_V1_PREFIX + "/auth")
app.include_router(sources.router, prefix=API_V1_PREFIX + "/sources")
app.include_router(conversations.router, prefix=API_V1_PREFIX + "/conversations")
app.include_router(knowledge.router, prefix=API_V1_PREFIX + "/knowledge")
app.include_router(plans.router, prefix=API_V1_PREFIX + "/plans")
app.include_router(activities.router, prefix=API_V1_PREFIX + "/activities")
app.include_router(analytics.router, prefix=API_V1_PREFIX + "/analytics")


@app.get("/health")
def health():
    return {"status": "ok"}
