"""Layer 5: Orchestrator Agent binding Storage, Ingestion, Retrieval, Memory, and Generation."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from src.agents.base import AgentResult, BaseAgent
from src.agents.generation_agent import GenerationAgent
from src.agents.ingestion_agent import IngestionAgent
from src.agents.memory_agent import MemoryAgent
from src.agents.retrieval_agent import RetrievalAgent
from src.config import settings
from src.storage.vector_store import VectorStore


class OrchestratorAgent(BaseAgent):
    """Top-level coordinator binding all specialized RAG layers together."""

    name = "orchestrator_agent"

    def __init__(
        self,
        vector_store: Optional[VectorStore] = None,
        ingestion_agent: Optional[IngestionAgent] = None,
        retrieval_agent: Optional[RetrievalAgent] = None,
        memory_agent: Optional[MemoryAgent] = None,
        generation_agent: Optional[GenerationAgent] = None,
    ) -> None:
        settings.ensure_directories()
        self.vector_store = vector_store or VectorStore()
        self.ingestion_agent = ingestion_agent or IngestionAgent(self.vector_store)
        self.retrieval_agent = retrieval_agent or RetrievalAgent(self.vector_store)
        self.memory_agent = memory_agent or MemoryAgent()
        self.generation_agent = generation_agent or GenerationAgent()

    def ask(self, question: str, k: int = settings.retrieval_top_k) -> AgentResult:
        """Run Retrieval -> Generation -> Memory update for a user question."""
        cleaned = (question or "").strip()
        if not cleaned:
            return AgentResult.fail("Question cannot be empty.")

        retrieval_res = self.retrieval_agent.retrieve(cleaned, k=k)
        if not retrieval_res.success:
            return retrieval_res

        context = retrieval_res.data["context"]
        sources = retrieval_res.data["sources"]

        gen_res = self.generation_agent.run(
            {
                "question": cleaned,
                "context": context,
                "chat_history": self.memory_agent.format_recent(),
                "system_prompt": self.memory_agent.system_prompt,
            }
        )
        if not gen_res.success:
            return gen_res

        answer = gen_res.data
        self.memory_agent.add_turn(cleaned, answer)

        return AgentResult.ok(
            data={"answer": answer, "sources": sources},
            model=self.generation_agent.model_name,
        )

    def ingest_pdf(self, pdf_path: Union[str, Path]) -> AgentResult:
        """Delegate PDF ingestion to IngestionAgent."""
        return self.ingestion_agent.ingest_pdf(pdf_path)

    def ingest_urls(self, urls: List[str]) -> AgentResult:
        """Delegate URL ingestion to IngestionAgent."""
        return self.ingestion_agent.ingest_urls(urls)

    def get_history(self) -> List[Dict[str, str]]:
        """Return serialized conversation history."""
        return self.memory_agent.to_dicts()

    def list_sources(self) -> List[str]:
        """Return list of indexed document sources."""
        return self.vector_store.list_sources()

    def reset_conversation(self) -> None:
        """Clear saved conversation history."""
        self.memory_agent.clear()

    def run(self, payload: Dict[str, Any]) -> AgentResult:
        """Dispatch an orchestrator action ('ask', 'ingest_pdf', 'ingest_urls', 'history', 'reset')."""
        action = payload.get("action")
        if action == "ask":
            return self.ask(payload.get("question", ""), k=int(payload.get("k", settings.retrieval_top_k)))
        if action == "ingest_pdf":
            return self.ingest_pdf(payload["path"])
        if action == "ingest_urls":
            return self.ingest_urls(payload.get("urls", []))
        if action == "history":
            return AgentResult.ok(data=self.get_history())
        if action == "reset":
            self.reset_conversation()
            return AgentResult.ok(data={"reset": True})
        return AgentResult.fail(f"Unsupported orchestrator action: {action!r}")
