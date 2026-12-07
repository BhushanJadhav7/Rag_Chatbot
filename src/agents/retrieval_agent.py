"""Layer 2: Retrieval Agent for semantic search and context preparation."""

from typing import Any, Dict, List, Tuple

from langchain_core.documents import Document

from src.agents.base import AgentResult, BaseAgent
from src.config import settings
from src.storage.vector_store import VectorStore


class RetrievalAgent(BaseAgent):
    """Retrieves relevant document chunks and source citations from the vector store."""

    name = "retrieval_agent"

    def __init__(
        self,
        vector_store: VectorStore,
        top_k: int = settings.retrieval_top_k,
    ) -> None:
        self.vector_store = vector_store
        self.top_k = top_k

    def run(self, payload: Dict[str, Any]) -> AgentResult:
        """
        Retrieve relevant chunks for a query.

        Expected payload: {"query": str, "k": Optional[int]}
        """
        query = (payload.get("query") or "").strip()
        if not query:
            return AgentResult.fail("Query cannot be empty.")

        k = int(payload.get("k") or self.top_k)
        return self.retrieve(query, k=k)

    def retrieve(self, query: str, k: int = settings.retrieval_top_k) -> AgentResult:
        """Perform similarity search and return formatted context + source list."""
        if self.vector_store.count() == 0:
            return AgentResult.ok(
                data={"documents": [], "context": "", "sources": []},
                empty_index=True,
            )

        try:
            results: List[Tuple[Document, float]] = self.vector_store.similarity_search_with_scores(
                query, k=k
            )
            docs = [doc for doc, _ in results]
            sources = sorted(
                {doc.metadata.get("source", "unknown") for doc in docs if doc.metadata}
            )
            context = "\n\n---\n\n".join(
                f"[Source: {doc.metadata.get('source', 'unknown')}]\n{doc.page_content}"
                for doc in docs
            )
            return AgentResult.ok(
                data={"documents": docs, "context": context, "sources": sources},
                scores=[float(score) for _, score in results],
            )
        except Exception as exc:
            return AgentResult.fail(f"Retrieval failed: {exc}")
