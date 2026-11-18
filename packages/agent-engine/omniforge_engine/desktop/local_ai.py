from __future__ import annotations
import os
import urllib.request
import json
import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger("omniforge.desktop.local_ai")


def _format_bytes(num_bytes: int) -> str:
    """Formats byte counts into human-readable size string."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    for unit in ["KB", "MB", "GB", "TB"]:
        num_bytes /= 1024.0
        if num_bytes < 1024.0:
            return f"{num_bytes:.2f} {unit}"
    return f"{num_bytes:.2f} PB"


class LocalAIServiceDetector:
    """
    Detects and inspects locally running Ollama and LM Studio instances
    via loopback APIs without bundling heavy LLM weights into the desktop installer.
    Accurately classifies local on-disk open weights vs. Ollama cloud proxy models.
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

    def get_ollama_storage_dir(self) -> str:
        """Resolves the active storage directory for Ollama model blobs and manifests."""
        env_dir = os.environ.get("OLLAMA_MODELS")
        if env_dir and os.path.exists(env_dir):
            return env_dir
        default_dir = os.path.expanduser(os.path.join("~", ".ollama", "models"))
        return default_dir

    def detect_ollama(self) -> Dict[str, Any]:
        """
        Probes local Ollama instance for health, loaded model tags, and VRAM status.
        Never fabricates models or substitutes variants (e.g. 7b is never changed to 14b).
        Properly classifies cloud pointers (like kimi-k2.5:cloud) separately from on-disk models.
        """
        tags_url = f"{self.ollama_url}/api/tags"
        ps_url = f"{self.ollama_url}/api/ps"
        storage_dir = self.get_ollama_storage_dir()

        # Step 1: Query loaded models in VRAM via /api/ps
        loaded_model_names: set[str] = set()
        loaded_details: Dict[str, Any] = {}
        try:
            req_ps = urllib.request.Request(ps_url, headers={"User-Agent": "OMNIFORGE-Desktop/1.0"})
            with urllib.request.urlopen(req_ps, timeout=1.5) as resp:
                if resp.status == 200:
                    ps_data = json.loads(resp.read().decode("utf-8"))
                    for m in ps_data.get("models", []):
                        name = m.get("name", "")
                        if name:
                            loaded_model_names.add(name)
                            loaded_details[name] = {
                                "size_vram": m.get("size_vram", 0),
                                "size_vram_formatted": _format_bytes(m.get("size_vram", 0)),
                                "expires_at": m.get("expires_at", ""),
                                "context_length": m.get("context_length", 0)
                            }
        except Exception:
            pass

        # Step 2: Query all installed and registered tags via /api/tags
        try:
            start_time = time.perf_counter()
            req = urllib.request.Request(tags_url, headers={"User-Agent": "OMNIFORGE-Desktop/1.0"})
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                latency_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    raw_models = data.get("models", [])

                    installed_local: List[Dict[str, Any]] = []
                    ollama_cloud: List[Dict[str, Any]] = []

                    for m in raw_models:
                        name = m.get("name", "")
                        if not name:
                            continue

                        size_bytes = m.get("size", 0)
                        digest = m.get("digest", "")
                        details = m.get("details") or {}
                        remote_host = m.get("remote_host", "")
                        remote_model = m.get("remote_model", "")
                        fmt = details.get("format", "")
                        family = details.get("family", "")
                        param_size = details.get("parameter_size", "")
                        quant = details.get("quantization_level", "")
                        ctx_len = details.get("context_length", 32768)

                        # Classification rule:
                        # If remote_host is set, or name ends with :cloud, or size < 1000 bytes with empty format,
                        # this is an Ollama Cloud Model, NOT local open-weights stored on disk.
                        is_cloud = bool(remote_host) or (":cloud" in name) or (size_bytes < 1000 and not fmt)
                        is_loaded = name in loaded_model_names

                        model_record = {
                            "name": name,
                            "identifier": digest[:12] if digest else name,
                            "full_digest": digest,
                            "model_variant": name,
                            "family": family,
                            "format": fmt if fmt else ("cloud-pointer" if is_cloud else "unknown"),
                            "parameter_size": param_size if param_size else ("Cloud" if is_cloud else "Unknown"),
                            "quantization_level": quant if quant else ("N/A" if is_cloud else "Unknown"),
                            "disk_size_bytes": size_bytes,
                            "disk_size_formatted": _format_bytes(size_bytes),
                            "context_window": ctx_len,
                            "modified_at": m.get("modified_at", ""),
                            "is_cloud_model": is_cloud,
                            "category": "Ollama Cloud Model" if is_cloud else "Installed Local Model",
                            "hosting_type": "Cloud-hosted via Ollama" if is_cloud else "Local open-weight (on-disk)",
                            "storage_location": "Remote Ollama Cloud" if is_cloud else storage_dir,
                            "is_loaded": is_loaded,
                            "status": "Loaded in VRAM" if is_loaded else ("Available on disk" if not is_cloud else "Cloud-hosted (Requires service)"),
                            "remote_host": remote_host if is_cloud else None,
                            "remote_model": remote_model if is_cloud else None,
                            "vram_info": loaded_details.get(name)
                        }

                        if is_cloud:
                            ollama_cloud.append(model_record)
                        else:
                            installed_local.append(model_record)

                    all_names = [m["name"] for m in installed_local + ollama_cloud]

                    return {
                        "is_running": True,
                        "url": self.ollama_url,
                        "latency_ms": latency_ms,
                        "storage_dir": storage_dir,
                        "models_count": len(all_names),
                        "models": all_names,
                        "installed_local_count": len(installed_local),
                        "installed_local_models": installed_local,
                        "ollama_cloud_count": len(ollama_cloud),
                        "ollama_cloud_models": ollama_cloud,
                        "loaded_models_count": len(loaded_model_names),
                        "loaded_models": list(loaded_model_names),
                        "status": "Ready",
                        "scan_timestamp": datetime.now().isoformat()
                    }
        except Exception as e:
            logger.warning(f"Ollama detection failed: {e}")

        return {
            "is_running": False,
            "url": self.ollama_url,
            "latency_ms": 0,
            "storage_dir": storage_dir,
            "models_count": 0,
            "models": [],
            "installed_local_count": 0,
            "installed_local_models": [],
            "ollama_cloud_count": 0,
            "ollama_cloud_models": [],
            "loaded_models_count": 0,
            "loaded_models": [],
            "status": "OFFLINE / NOT RUNNING",
            "error_detail": "Port 11434 not open / Ollama daemon not started",
            "setup_guide": "Install Ollama from https://ollama.com and start the Ollama service.",
            "scan_timestamp": datetime.now().isoformat()
        }

    def detect_lm_studio(self) -> Dict[str, Any]:
        """
        Probes local LM Studio instance for OpenAI-compatible model server.
        When port 1234 is not open, strictly reports OFFLINE / NOT RUNNING.
        Never invents or assumes models like deepseek-r1-distill-qwen-14b.
        """
        url = f"{self.lm_studio_url}/v1/models"
        try:
            start_time = time.perf_counter()
            req = urllib.request.Request(url, headers={"User-Agent": "OMNIFORGE-Desktop/1.0"})
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                latency_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    raw_models = data.get("data", [])
                    detected: List[Dict[str, Any]] = []
                    for m in raw_models:
                        model_id = m.get("id", "")
                        if model_id:
                            detected.append({
                                "name": model_id,
                                "identifier": model_id,
                                "format": "GGUF",
                                "parameter_size": "Loaded",
                                "quantization_level": "Active",
                                "disk_size_bytes": 0,
                                "disk_size_formatted": "In RAM",
                                "is_cloud_model": False,
                                "category": "Installed Local Model",
                                "hosting_type": "Local LM Studio Server",
                                "storage_location": "LM Studio Model Directory",
                                "is_loaded": True,
                                "status": "Loaded in VRAM / RAM"
                            })

                    return {
                        "is_running": True,
                        "url": self.lm_studio_url,
                        "latency_ms": latency_ms,
                        "models_count": len(detected),
                        "models": [d["name"] for d in detected],
                        "installed_local_count": len(detected),
                        "installed_local_models": detected,
                        "ollama_cloud_count": 0,
                        "ollama_cloud_models": [],
                        "status": "Ready",
                        "scan_timestamp": datetime.now().isoformat()
                    }
        except Exception:
            pass

        return {
            "is_running": False,
            "url": self.lm_studio_url,
            "latency_ms": 0,
            "models_count": 0,
            "models": [],
            "installed_local_count": 0,
            "installed_local_models": [],
            "ollama_cloud_count": 0,
            "ollama_cloud_models": [],
            "status": "OFFLINE / NOT RUNNING",
            "error_detail": "Port 1234 not open / LM Studio server not started",
            "setup_guide": "Install LM Studio from https://lmstudio.ai, load a model, and click 'Start Local Server'.",
            "scan_timestamp": datetime.now().isoformat()
        }

    def get_combined_status(self) -> Dict[str, Any]:
        """
        Executes unified scan of all local endpoints, compiles segregated categories,
        and provides accurate status summary without mock fallbacks.
        """
        ollama = self.detect_ollama()
        lm_studio = self.detect_lm_studio()

        installed_local = list(ollama.get("installed_local_models", [])) + list(lm_studio.get("installed_local_models", []))
        ollama_cloud = list(ollama.get("ollama_cloud_models", []))

        summary_msg = (
            f"Discovered {len(installed_local)} local models, "
            f"{len(ollama_cloud)} Ollama cloud model{'s' if len(ollama_cloud) != 1 else ''}, "
            f"{lm_studio.get('models_count', 0)} LM Studio models."
        )

        return {
            "ollama": ollama,
            "lm_studio": lm_studio,
            "any_local_ai_active": ollama["is_running"] or lm_studio["is_running"],
            "installed_local_models": installed_local,
            "ollama_cloud_models": ollama_cloud,
            "installed_local_count": len(installed_local),
            "ollama_cloud_count": len(ollama_cloud),
            "lm_studio_count": lm_studio.get("models_count", 0),
            "summary": summary_msg,
            "scan_timestamp": datetime.now().isoformat()
        }
