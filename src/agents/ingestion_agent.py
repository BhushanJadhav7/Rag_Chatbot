"""Layer 1: Ingestion Agent for loading, chunking, and indexing PDFs and URLs."""

from pathlib import Path
from typing import Any, Dict, List, Union

from langchain_community.document_loaders import PyPDFLoader, WebBaseLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.agents.base import AgentResult, BaseAgent
from src.config import settings
from src.storage.vector_store import VectorStore


class IngestionAgent(BaseAgent):
    """Loads PDFs and web pages, splits them into chunks, and indexes them into FAISS."""

    name = "ingestion_agent"

    def __init__(
        self,
        vector_store: VectorStore,
        chunk_size: int = settings.chunk_size,
        chunk_overlap: int = settings.chunk_overlap,
    ) -> None:
        self.vector_store = vector_store
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

    def run(self, payload: Dict[str, Any]) -> AgentResult:
        """
        Ingest a PDF file or a list of URLs.

        Expected payload keys:
            - {"type": "pdf", "path": Path | str}
            - {"type": "urls", "urls": List[str]}
        """
        source_type = payload.get("type")
        if source_type == "pdf":
            path = payload.get("path")
            if not path:
                return AgentResult.fail("Missing 'path' for PDF ingestion.")
            return self.ingest_pdf(Path(path))

        if source_type == "urls":
            urls = payload.get("urls") or []
            return self.ingest_urls(urls)

        return AgentResult.fail(f"Unsupported ingestion type: {source_type!r}")

    def ingest_pdf(self, pdf_path: Union[str, Path]) -> AgentResult:
        """Load a PDF file, split into chunks, and index into the vector store."""
        path = Path(pdf_path)
        if not path.exists():
            return AgentResult.fail(f"PDF file not found: {path}")

        try:
            docs = PyPDFLoader(str(path)).load()
            for doc in docs:
                doc.metadata["source"] = path.name
                doc.metadata["source_type"] = "pdf"

            chunks = self.splitter.split_documents(docs)
            added = self.vector_store.add_documents(chunks)
            return AgentResult.ok(
                data={"source": path.name, "pages": len(docs), "chunks_added": added},
                source_type="pdf",
            )
        except Exception as exc:
            return AgentResult.fail(f"Failed to ingest PDF '{path.name}': {exc}")

    def ingest_urls(self, urls: List[str]) -> AgentResult:
        """Fetch web pages, split into chunks, and index into the vector store."""
        cleaned_urls = [u.strip() for u in urls if u and u.strip()]
        if not cleaned_urls:
            return AgentResult.fail("No valid URLs provided.")

        try:
            docs = WebBaseLoader(web_paths=cleaned_urls).load()
            for doc in docs:
                doc.metadata.setdefault("source", "web")
                doc.metadata["source_type"] = "url"

            chunks = self.splitter.split_documents(docs)
            added = self.vector_store.add_documents(chunks)
            return AgentResult.ok(
                data={"urls": cleaned_urls, "pages": len(docs), "chunks_added": added},
                source_type="url",
            )
        except Exception as exc:
            return AgentResult.fail(f"Failed to ingest URLs: {exc}")
