"""
OMNIFORGE Desktop Subsystem.
Provides Tauri 2 sidecar IPC server, local Ollama / LM Studio service integration,
and headless execution mode.
"""

from .sidecar import DesktopSidecarServer
from .local_ai import LocalAIServiceDetector

__all__ = [
    "DesktopSidecarServer",
    "LocalAIServiceDetector",
]
