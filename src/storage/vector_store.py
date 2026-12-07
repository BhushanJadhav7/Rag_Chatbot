"""FAISS vector store management for document embeddings and similarity search."""

import shutil
from pathlib import Path
from typing import List, Optional, Tuple, Union

import faiss
from langchain_community.docstore.in_memory import InMemoryDocstore
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever
from langchain_ollama.embeddings import OllamaEmbeddings

from src.config import settings


class VectorStore:
    """Manages a local FAISS vector index and Ollama embeddings."""

    def __init__(
        self,
        vector_store_dir: Union[str, Path] = settings.vector_store_dir,
        embedding_model: str = settings.ollama_embed_model,
        base_url: str = settings.ollama_base_url,
        num_gpu: int = settings.ollama_num_gpu,
        persist: bool = True,
    ) -> None:
        self.vector_store_dir = Path(vector_store_dir)
        self.embedding_model = embedding_model
        self.persist = persist

        embed_kwargs = {"model": embedding_model, "base_url": base_url}
        if num_gpu >= 0:
            embed_kwargs["num_gpu"] = num_gpu

        self.embeddings = OllamaEmbeddings(**embed_kwargs)
        self.vector_store: FAISS = self._load_or_create()

    def _index_exists(self) -> bool:
        return (
            (self.vector_store_dir / "index.faiss").exists()
            and (self.vector_store_dir / "index.pkl").exists()
        )

    def _create_empty_store(self) -> FAISS:
        embedding_dim = len(self.embeddings.embed_query("dimension probe"))
        index = faiss.IndexFlatL2(embedding_dim)
        store = FAISS(
            embedding_function=self.embeddings,
            index=index,
            docstore=InMemoryDocstore(),
            index_to_docstore_id={},
        )
        if self.persist:
            self.vector_store_dir.mkdir(parents=True, exist_ok=True)
            store.save_local(str(self.vector_store_dir))
        return store

    def _load_or_create(self) -> FAISS:
        if self._index_exists():
            return FAISS.load_local(
                str(self.vector_store_dir),
                embeddings=self.embeddings,
                allow_dangerous_deserialization=True,
            )
        return self._create_empty_store()

    def add_documents(self, chunks: List[Document]) -> int:
        """Add pre-chunked Document objects to FAISS and persist to disk."""
        if not chunks:
            return 0
        self.vector_store.add_documents(chunks)
        if self.persist:
            self.vector_store_dir.mkdir(parents=True, exist_ok=True)
            self.vector_store.save_local(str(self.vector_store_dir))
        return len(chunks)

    def similarity_search(self, query: str, k: int = settings.retrieval_top_k) -> List[Document]:
        """Return the top-k most similar Document chunks for a query."""
        return self.vector_store.similarity_search(query, k=k)

    def similarity_search_with_scores(
        self, query: str, k: int = settings.retrieval_top_k
    ) -> List[Tuple[Document, float]]:
        """Return the top-k (Document, distance_score) pairs for a query."""
        return self.vector_store.similarity_search_with_score(query, k=k)

    def as_retriever(self, k: int = settings.retrieval_top_k) -> VectorStoreRetriever:
        """Expose a LangChain VectorStoreRetriever."""
        return self.vector_store.as_retriever(search_kwargs={"k": k})

    def list_sources(self) -> List[str]:
        """Return sorted unique source identifiers currently stored in the FAISS docstore."""
        docstore_dict = getattr(self.vector_store.docstore, "_dict", {})
        sources = {
            doc.metadata["source"]
            for doc in docstore_dict.values()
            if isinstance(doc, Document) and "source" in doc.metadata
        }
        return sorted(sources)

    def count(self) -> int:
        """Return total number of indexed chunks."""
        return len(getattr(self.vector_store.docstore, "_dict", {}))

    def clear(self) -> None:
        """Delete the persisted index and reset to an empty vector store."""
        if self.vector_store_dir.exists():
            shutil.rmtree(self.vector_store_dir)
        self.vector_store = self._create_empty_store()
