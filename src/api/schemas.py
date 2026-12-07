"""Pydantic request and response schemas for the FastAPI REST layer."""

from typing import List, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    chat_model: str
    embed_model: str
    indexed_chunks: int


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, description="User question for the RAG pipeline.")
    k: Optional[int] = Field(default=None, ge=1, le=20, description="Number of chunks to retrieve.")


class ChatResponse(BaseModel):
    answer: str
    sources: List[str]
    model: str


class UrlIngestRequest(BaseModel):
    urls: List[str] = Field(..., min_length=1, description="Website URLs to fetch and index.")


class IngestItemResult(BaseModel):
    source: str
    chunks_added: int
    pages: int


class IngestResponse(BaseModel):
    status: str
    items: List[IngestItemResult]


class HistoryMessage(BaseModel):
    role: str
    content: str


class HistoryResponse(BaseModel):
    messages: List[HistoryMessage]


class SourcesResponse(BaseModel):
    sources: List[str]
    total_chunks: int


class ResetResponse(BaseModel):
    reset: bool
