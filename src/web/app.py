"""Flask frontend UI and BFF proxy communicating with the FastAPI REST backend."""

from typing import Any, Dict, Tuple

import requests
from flask import Flask, Response, jsonify, render_template, request

from src.config import settings

app = Flask(__name__, template_folder="templates", static_folder="static")


def _api_url(path: str) -> str:
    return f"{settings.api_base_url.rstrip('/')}{path}"


def _forward_error(exc: requests.RequestException) -> Tuple[Response, int]:
    return jsonify({"detail": f"Backend API unreachable: {exc}"}), 502


@app.get("/")
def index() -> str:
    """Render the main chat UI with initial history, sources, and backend health."""
    history = []
    sources: Dict[str, Any] = {"sources": [], "total_chunks": 0}
    health: Dict[str, Any] = {
        "status": "offline",
        "chat_model": settings.ollama_chat_model,
        "embed_model": settings.ollama_embed_model,
    }

    try:
        h_resp = requests.get(_api_url("/health"), timeout=3)
        if h_resp.ok:
            health = h_resp.json()
        hist_resp = requests.get(_api_url("/history"), timeout=3)
        if hist_resp.ok:
            history = hist_resp.json().get("messages", [])
        src_resp = requests.get(_api_url("/sources"), timeout=3)
        if src_resp.ok:
            sources = src_resp.json()
    except requests.RequestException:
        pass

    return render_template(
        "index.html",
        history=history,
        sources=sources.get("sources", []),
        total_chunks=sources.get("total_chunks", 0),
        health=health,
    )


@app.post("/api/chat")
def proxy_chat() -> Tuple[Response, int]:
    """Forward chat messages to FastAPI POST /chat."""
    payload = request.get_json(silent=True) or {}
    try:
        resp = requests.post(_api_url("/chat"), json=payload, timeout=180)
        return jsonify(resp.json()), resp.status_code
    except requests.RequestException as exc:
        return _forward_error(exc)


@app.post("/api/ingest/pdf")
def proxy_ingest_pdf() -> Tuple[Response, int]:
    """Forward uploaded PDF files to FastAPI POST /ingest/pdf."""
    uploaded = request.files.getlist("files")
    if not uploaded:
        return jsonify({"detail": "No PDF files selected."}), 400

    files_payload = [
        ("files", (f.filename, f.stream, f.mimetype or "application/pdf"))
        for f in uploaded
    ]
    try:
        resp = requests.post(_api_url("/ingest/pdf"), files=files_payload, timeout=180)
        return jsonify(resp.json()), resp.status_code
    except requests.RequestException as exc:
        return _forward_error(exc)


@app.post("/api/ingest/urls")
def proxy_ingest_urls() -> Tuple[Response, int]:
    """Forward URL list to FastAPI POST /ingest/urls."""
    payload = request.get_json(silent=True) or {}
    try:
        resp = requests.post(_api_url("/ingest/urls"), json=payload, timeout=120)
        return jsonify(resp.json()), resp.status_code
    except requests.RequestException as exc:
        return _forward_error(exc)


@app.get("/api/sources")
def proxy_sources() -> Tuple[Response, int]:
    """Fetch indexed sources from FastAPI GET /sources."""
    try:
        resp = requests.get(_api_url("/sources"), timeout=10)
        return jsonify(resp.json()), resp.status_code
    except requests.RequestException as exc:
        return _forward_error(exc)


@app.post("/api/reset")
def proxy_reset() -> Tuple[Response, int]:
    """Reset conversation via FastAPI POST /reset."""
    try:
        resp = requests.post(_api_url("/reset"), timeout=10)
        return jsonify(resp.json()), resp.status_code
    except requests.RequestException as exc:
        return _forward_error(exc)


if __name__ == "__main__":
    app.run(host=settings.flask_host, port=settings.flask_port, debug=False)
