"""Base contract and shared result types for all layered agents."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class AgentResult:
    """Standardized response returned by every agent layer."""

    success: bool
    data: Any = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def ok(cls, data: Any = None, **metadata: Any) -> "AgentResult":
        """Create a successful AgentResult."""
        return cls(success=True, data=data, error=None, metadata=metadata)

    @classmethod
    def fail(cls, error: str, **metadata: Any) -> "AgentResult":
        """Create a failed AgentResult."""
        return cls(success=False, data=None, error=error, metadata=metadata)


class BaseAgent(ABC):
    """Abstract base class that all specialized layer agents implement."""

    name: str = "base_agent"

    @abstractmethod
    def run(self, payload: Any) -> AgentResult:
        """Execute this agent's primary responsibility on the given payload."""
        raise NotImplementedError
