"""Multi-agent HR system: screening, matching, interview, HR chat + orchestrator."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.agents.orchestrator import Orchestrator

__all__ = ["Orchestrator"]


def __getattr__(name: str):
    if name == "Orchestrator":
        from app.agents.orchestrator import Orchestrator as _Orchestrator

        return _Orchestrator
    raise AttributeError(name)
