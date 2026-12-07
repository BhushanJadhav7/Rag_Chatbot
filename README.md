# RAG Chatbot — Layered Agentic Architecture

A local Retrieval-Augmented Generation (RAG) chatbot built with a **5-layer agent architecture**, **FastAPI** REST backend, **Flask** web UI, **FAISS**, **LangChain**, and **Ollama**.

## Architecture

- **Storage Layer** ([src/storage/vector_store.py](src/storage/vector_store.py)): FAISS index + Ollama embeddings (`mxbai-embed-large`, configurable to `bge-m3`).
- **Layer 1 — Ingestion Agent** ([src/agents/ingestion_agent.py](src/agents/ingestion_agent.py)): Loads PDFs and web URLs, chunks text, and indexes into FAISS.
- **Layer 2 — Retrieval Agent** ([src/agents/retrieval_agent.py](src/agents/retrieval_agent.py)): Runs semantic similarity search and prepares context + source citations.
- **Layer 3 — Memory Agent** ([src/agents/memory_agent.py](src/agents/memory_agent.py)): Manages conversation history and JSON persistence (`data/conversation.json`).
- **Layer 4 — Generation Agent** ([src/agents/generation_agent.py](src/agents/generation_agent.py)): Formats prompts and runs local LLM inference (`qwen2.5:7b`).
- **Layer 5 — Orchestrator Agent** ([src/agents/orchestrator_agent.py](src/agents/orchestrator_agent.py)): Coordinates all layers into a single RAG pipeline.
- **REST API** ([src/api/main.py](src/api/main.py)): FastAPI server exposing `/health`, `/chat`, `/ingest/pdf`, `/ingest/urls`, `/sources`, `/history`, `/reset`.
- **Web UI** ([src/web/app.py](src/web/app.py)): Flask frontend & BFF proxy serving the chat interface.

## Prerequisites

1. [Ollama](https://ollama.com) running locally with:
   ```bash
   ollama pull qwen2.5:7b
   ollama pull mxbai-embed-large
   ollama pull bge-m3
   ```
2. Python 3.11+ with `.venv` and dependencies installed:
   ```powershell
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

## Run Locally (Windows PowerShell)

```powershell
.\run_local.ps1
```
- **Flask UI**: http://127.0.0.1:5000
- **FastAPI Docs (Swagger)**: http://127.0.0.1:8000/docs

## Deploy with Docker

```bash
docker compose up --build
```
- **Web UI**: http://localhost:5000
- **REST API**: http://localhost:8000/docs
