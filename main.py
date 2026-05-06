from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.config import load_config
from app.db.job_repository import PostgresJobRepository
from app.services.vector_store_service import ChromaVectorStore


# ── Lifespan ────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Bootstrap: load config, build index, attach shared state."""
    cfg = load_config()
    app.state.config = cfg
    app.state.sessions = {}

    # Build vector index on startup
    vector_store = ChromaVectorStore(cfg.chroma)
    if vector_store.get_count() == 0:
        print("[Startup] Index is empty — fetching jobs from PostgreSQL...")
        repo = PostgresJobRepository(cfg.database)
        jobs = repo.get_active_jobs()
        vector_store.build_index(jobs, force_rebuild=False)
    else:
        print(f"[Startup] Vector store already has {vector_store.get_count()} documents.")

    app.state.vector_store = vector_store
    print("[Startup] Application ready.")
    yield
    print("[Shutdown] Goodbye.")


# ── App factory ──────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title="Job Matching RAG Chatbot",
        description="RAG-based chatbot that matches users with job postings from PostgreSQL.",
        version="2.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router, prefix="/api/v1")

    # Serve static files (CSS, JS assets if any)
    app.mount("/static", StaticFiles(directory="app/static"), name="static")

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    async def serve_ui():
        with open("app/static/index.html", encoding="utf-8") as f:
            return f.read()

    return app


app = create_app()

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
