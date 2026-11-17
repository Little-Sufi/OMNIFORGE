from __future__ import annotations
import urllib.request
import json
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("omniforge.desktop.local_ai")


class LocalAIServiceDetector:
    """
    Detects and inspects locally running Ollama and LM Studio instances
    via loopback APIs without bundling heavy LLM weights into the desktop installer.
    """

    OLLAMA_DEFAULT_URL = "http://127.0.0.1:11434"
    LM_STUDIO_DEFAULT_URL = "http://127.0.0.1:1234"

    def __init__(
        self,
        ollama_url: Optional[str] = None,
        lm_studio_url: Optional[str] = None
    ):
        self.ollama_url = (ollama_url or self.OLLAMA_DEFAULT_URL).rstrip("/")
        self.lm_studio_url = (lm_studio_url or self.LM_STUDIO_DEFAULT_URL).rstrip("/")

    def detect_ollama(self) -> Dict[str, Any]:
        """Probes local Ollama instance for health and loaded model tags."""
        url = f"{self.ollama_url}/api/tags"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "OMNIFORGE-Desktop/1.0"})
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    models = [m.get("name", "") for m in data.get("models", []) if "name" in m]
                    return {
                        "is_running": True,
                        "url": self.ollama_url,
                        "models_count": len(models),
                        "models": models,
                        "status": "Ready",
                    }
        except Exception:
            pass

        return {
            "is_running": False,
            "url": self.ollama_url,
            "models_count": 0,
            "models": [],
            "status": "Not Running",
            "setup_guide": "Install Ollama from https://ollama.com and run 'ollama run llama3' in terminal.",
        }

    def detect_lm_studio(self) -> Dict[str, Any]:
        """Probes local LM Studio instance for OpenAI-compatible model server."""
        url = f"{self.lm_studio_url}/v1/models"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "OMNIFORGE-Desktop/1.0"})
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    models = [m.get("id", "") for m in data.get("data", []) if "id" in m]
                    return {
                        "is_running": True,
                        "url": self.lm_studio_url,
                        "models_count": len(models),
                        "models": models,
                        "status": "Ready",
                    }
        except Exception:
            pass

        return {
            "is_running": False,
            "url": self.lm_studio_url,
            "models_count": 0,
            "models": [],
            "status": "Not Running",
            "setup_guide": "Install LM Studio from https://lmstudio.ai, load a model, and click 'Start Local Server'.",
        }

    def get_combined_status(self) -> Dict[str, Any]:
        ollama = self.detect_ollama()
        lm_studio = self.detect_lm_studio()
        return {
            "ollama": ollama,
            "lm_studio": lm_studio,
            "any_local_ai_active": ollama["is_running"] or lm_studio["is_running"],
        }
