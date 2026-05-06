from fastapi import APIRouter, Depends, HTTPException, Request

from app.schemas.chat_schemas import (
    ChatRequest,
    ChatResponse,
    JobMetadata,
    RebuildRequest,
    RebuildResponse,
    ResetResponse,
    StatusResponse,
    TokenUsage,
)
from app.services.interfaces import IChatService, IVectorStore
from app.db.job_repository import PostgresJobRepository

router = APIRouter()


def get_vector_store(request: Request) -> IVectorStore:
    return request.app.state.vector_store


def get_session(request: Request, session_id: str) -> IChatService:
    """Returns the chat service for the given session, creating it if needed."""
    sessions: dict = request.app.state.sessions
    if session_id not in sessions:
        cfg = request.app.state.config
        from app.services.rag_service import RAGChatService
        sessions[session_id] = RAGChatService(
            openai_config=cfg.openai,
            vector_store=request.app.state.vector_store,
        )
    return sessions[session_id]


@router.post("/chat", response_model=ChatResponse, summary="Send a message to the chatbot")
async def chat(body: ChatRequest, request: Request):
    if not body.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    service: IChatService = get_session(request, body.session_id)
    result = service.chat(body.message, n_results=body.n_results)

    return ChatResponse(
        session_id=body.session_id,
        response=result["response"],
        retrieved_jobs=[JobMetadata(**j) for j in result["retrieved_jobs"]],
        usage=TokenUsage(**result["usage"]),
    )


@router.post(
    "/sessions/{session_id}/reset",
    response_model=ResetResponse,
    summary="Reset conversation history for a session",
)
async def reset_session(session_id: str, request: Request):
    sessions: dict = request.app.state.sessions
    if session_id in sessions:
        sessions[session_id].reset()
    return ResetResponse(message=f"Session '{session_id}' has been reset.")


@router.post(
    "/index/rebuild",
    response_model=RebuildResponse,
    summary="Rebuild the ChromaDB vector index from PostgreSQL",
)
async def rebuild_index(body: RebuildRequest, request: Request):
    cfg = request.app.state.config
    repo = PostgresJobRepository(cfg.database)
    jobs = repo.get_active_jobs()

    vector_store: IVectorStore = get_vector_store(request)
    vector_store.build_index(jobs, force_rebuild=body.force)

    return RebuildResponse(
        message="Index rebuilt successfully.",
        count=vector_store.get_count(),
    )


@router.get("/status", response_model=StatusResponse, summary="Service health & stats")
async def status(request: Request):
    return StatusResponse(
        status="online",
        indexed_jobs=request.app.state.vector_store.get_count(),
        active_sessions=len(request.app.state.sessions),
    )
