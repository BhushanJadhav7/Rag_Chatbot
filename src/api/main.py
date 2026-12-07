"""FastAPI REST API exposing the layered OrchestratorAgent."""

from pathlib import Path
from typing import List, Optional

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from src.agents import OrchestratorAgent
from src.api.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    HistoryResponse,
    IngestItemResult,
    IngestResponse,
    ResetResponse,
    SourcesResponse,
    UrlIngestRequest,
)
from src.config import settings

app = FastAPI(
    title="RAG Chatbot API",
    description="Layered agent-based RAG REST API powered by FastAPI, LangChain, FAISS, and Ollama.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_orchestrator: Optional[OrchestratorAgent] = None


def get_orchestrator() -> OrchestratorAgent:
    """Return a lazily initialized OrchestratorAgent singleton."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = OrchestratorAgent()
    return _orchestrator


@app.get("/health", response_model=HealthResponse)
def health(orch: OrchestratorAgent = Depends(get_orchestrator)) -> HealthResponse:
    """Health and readiness check."""
    return HealthResponse(
        status="ok",
        chat_model=orch.generation_agent.model_name,
        embed_model=orch.vector_store.embedding_model,
        indexed_chunks=orch.vector_store.count(),
    )


@app.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    orch: OrchestratorAgent = Depends(get_orchestrator),
) -> ChatResponse:
    """Run a question through Retrieval -> Generation -> Memory."""
    k = request.k or settings.retrieval_top_k
    result = orch.ask(request.question, k=k)
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error or "Chat generation failed.")
    return ChatResponse(
        answer=result.data["answer"],
        sources=result.data["sources"],
        model=result.metadata.get("model", settings.ollama_chat_model),
    )


@app.post("/ingest/pdf", response_model=IngestResponse)
async def ingest_pdf(
    files: List[UploadFile] = File(...),
    orch: OrchestratorAgent = Depends(get_orchestrator),
) -> IngestResponse:
    """Upload one or more PDF files and index them into FAISS."""
    if not files:
        raise HTTPException(status_code=400, detail="No PDF files uploaded.")

    settings.ensure_directories()
    items: List[IngestItemResult] = []

    for upload in files:
        filename = Path(upload.filename or "").name
        if not filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {filename}")

        dest = settings.upload_dir / filename
        content = await upload.read()
        dest.write_bytes(content)

        res = orch.ingest_pdf(dest)
        if not res.success:
            raise HTTPException(status_code=500, detail=res.error or f"Failed to index {filename}")

        items.append(
            IngestItemResult(
                source=res.data["source"],
                chunks_added=res.data["chunks_added"],
                pages=res.data["pages"],
            )
        )

    return IngestResponse(status="ok", items=items)


@app.post("/ingest/urls", response_model=IngestResponse)
def ingest_urls(
    request: UrlIngestRequest,
    orch: OrchestratorAgent = Depends(get_orchestrator),
) -> IngestResponse:
    """Fetch and index one or more website URLs into FAISS."""
    res = orch.ingest_urls(request.urls)
    if not res.success:
        raise HTTPException(status_code=400, detail=res.error or "URL ingestion failed.")

    return IngestResponse(
        status="ok",
        items=[
            IngestItemResult(
                source=", ".join(res.data["urls"]),
                chunks_added=res.data["chunks_added"],
                pages=res.data["pages"],
            )
        ],
    )


@app.get("/sources", response_model=SourcesResponse)
def list_sources(orch: OrchestratorAgent = Depends(get_orchestrator)) -> SourcesResponse:
    """List all indexed document sources and total chunk count."""
    return SourcesResponse(
        sources=orch.list_sources(),
        total_chunks=orch.vector_store.count(),
    )


@app.get("/history", response_model=HistoryResponse)
def get_history(orch: OrchestratorAgent = Depends(get_orchestrator)) -> HistoryResponse:
    """Return saved conversation history."""
    return HistoryResponse(messages=orch.get_history())


@app.post("/reset", response_model=ResetResponse)
def reset_history(orch: OrchestratorAgent = Depends(get_orchestrator)) -> ResetResponse:
    """Clear conversation history."""
    orch.reset_conversation()
    return ResetResponse(reset=True)
