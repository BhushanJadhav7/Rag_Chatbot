"""Layer 4: Generation Agent for prompt formatting and local Ollama LLM inference."""

from typing import Any, Dict

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama.chat_models import ChatOllama

from src.agents.base import AgentResult, BaseAgent
from src.config import settings

RAG_TEMPLATE = """{system_prompt}

Previous conversation:
{chat_history}

Retrieved context:
{context}

Question: {question}
Answer:"""


class GenerationAgent(BaseAgent):
    """Generates grounded answers using the configured Ollama chat model."""

    name = "generation_agent"

    def __init__(
        self,
        model: str = settings.ollama_chat_model,
        base_url: str = settings.ollama_base_url,
        num_gpu: int = settings.ollama_num_gpu,
        temperature: float = 0.2,
    ) -> None:
        llm_kwargs: Dict[str, Any] = {
            "model": model,
            "base_url": base_url,
            "temperature": temperature,
        }
        if num_gpu >= 0:
            llm_kwargs["num_gpu"] = num_gpu

        self.model_name = model
        self.llm = ChatOllama(**llm_kwargs)
        self.prompt = ChatPromptTemplate.from_template(RAG_TEMPLATE)
        self.chain = self.prompt | self.llm | StrOutputParser()

    def run(self, payload: Dict[str, Any]) -> AgentResult:
        """
        Generate an answer from question, retrieved context, and chat history.

        Expected payload keys: question, context, chat_history, system_prompt
        """
        question = (payload.get("question") or "").strip()
        if not question:
            return AgentResult.fail("Question cannot be empty.")

        context = payload.get("context") or "No relevant context retrieved."
        chat_history = payload.get("chat_history") or "None"
        system_prompt = payload.get("system_prompt") or ""

        try:
            answer = self.chain.invoke(
                {
                    "system_prompt": system_prompt,
                    "chat_history": chat_history,
                    "context": context,
                    "question": question,
                }
            )
            return AgentResult.ok(data=answer.strip(), model=self.model_name)
        except Exception as exc:
            return AgentResult.fail(f"Generation failed: {exc}")
