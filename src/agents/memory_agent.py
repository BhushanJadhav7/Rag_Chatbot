"""Layer 3: Memory Agent for conversation history and JSON persistence."""

import json
from pathlib import Path
from typing import Any, Dict, List, Union

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    message_to_dict,
    messages_from_dict,
)

from src.agents.base import AgentResult, BaseAgent
from src.config import settings

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful RAG assistant for question-answering tasks. "
    "Use the retrieved context to answer the user's question accurately. "
    "If the context does not contain enough information, state that clearly "
    "before answering from general knowledge. Keep answers clear and concise."
)


class MemoryAgent(BaseAgent):
    """Manages conversation history in memory and persists it to JSON."""

    name = "memory_agent"

    def __init__(
        self,
        state_file: Union[str, Path] = settings.conversation_file,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
    ) -> None:
        self.state_file = Path(state_file)
        self.system_prompt = system_prompt
        self.history: List[BaseMessage] = self._load_or_init()

    def _load_or_init(self) -> List[BaseMessage]:
        if self.state_file.exists() and self.state_file.stat().st_size > 0:
            try:
                with self.state_file.open("r", encoding="utf-8") as f:
                    raw = json.load(f)
                loaded = messages_from_dict(raw)
                if loaded:
                    return loaded
            except (json.JSONDecodeError, KeyError, ValueError):
                pass
        return [SystemMessage(content=self.system_prompt)]

    def save(self) -> None:
        """Persist current conversation history to disk."""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        with self.state_file.open("w", encoding="utf-8") as f:
            json.dump([message_to_dict(m) for m in self.history], f, indent=2)

    def add_turn(self, user_message: str, ai_message: str) -> None:
        """Append a user/assistant turn and save to disk."""
        self.history.append(HumanMessage(content=user_message))
        self.history.append(AIMessage(content=ai_message))
        self.save()

    def get_history(self, include_system: bool = False) -> List[BaseMessage]:
        """Return conversation messages."""
        if include_system:
            return list(self.history)
        return [m for m in self.history if not isinstance(m, SystemMessage)]

    def to_dicts(self) -> List[Dict[str, str]]:
        """Serialize non-system messages into simple role/content dicts for APIs."""
        serialized = []
        for msg in self.get_history(include_system=False):
            role = "user" if isinstance(msg, HumanMessage) else "assistant"
            serialized.append({"role": role, "content": str(msg.content)})
        return serialized

    def format_recent(self, max_turns: int = 6) -> str:
        """Format recent conversation turns as plain text for prompt injection."""
        messages = self.get_history(include_system=False)[-(max_turns * 2) :]
        if not messages:
            return "None"
        lines = []
        for msg in messages:
            speaker = "User" if isinstance(msg, HumanMessage) else "Assistant"
            lines.append(f"{speaker}: {msg.content}")
        return "\n".join(lines)

    def clear(self) -> None:
        """Reset conversation history and remove the persisted JSON file."""
        self.history = [SystemMessage(content=self.system_prompt)]
        if self.state_file.exists():
            self.state_file.unlink()

    def run(self, payload: Dict[str, Any]) -> AgentResult:
        """
        Execute a memory action: 'get', 'add', or 'clear'.
        """
        action = payload.get("action", "get")
        if action == "get":
            return AgentResult.ok(data=self.to_dicts())
        if action == "add":
            self.add_turn(payload["user"], payload["assistant"])
            return AgentResult.ok(data=self.to_dicts())
        if action == "clear":
            self.clear()
            return AgentResult.ok(data=[])
        return AgentResult.fail(f"Unsupported memory action: {action!r}")
