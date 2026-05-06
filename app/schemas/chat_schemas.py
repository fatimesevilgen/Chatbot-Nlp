from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(default="default", description="Unique session identifier")
    message: str = Field(..., min_length=1, description="User's message")
    n_results: int = Field(default=5, ge=1, le=20, description="Number of jobs to retrieve")


class JobMetadata(BaseModel):
    id: str
    title: str
    experience_level: str
    job_type: str
    work_type: str
    salary: str
    skills: str


class TokenUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int


class ChatResponse(BaseModel):
    session_id: str
    response: str
    retrieved_jobs: list[JobMetadata]
    usage: TokenUsage


class ResetResponse(BaseModel):
    message: str


class RebuildRequest(BaseModel):
    force: bool = True


class RebuildResponse(BaseModel):
    message: str
    count: int


class StatusResponse(BaseModel):
    status: str
    indexed_jobs: int
    active_sessions: int
