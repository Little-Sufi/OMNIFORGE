import asyncio
import time
from typing import Any, Dict, List, Optional
import httpx
import psutil

from .types import HardwareAssessment, LocalEndpointStatus, LocalServerType


DEFAULT_LOCAL_PROBES: List[Dict[str, Any]] = [
    {
        "type": LocalServerType.OLLAMA,
        "name": "Ollama Local Daemon",
        "base_url": "http://127.0.0.1:11434",
        "probe_path": "/api/tags",
        "version_path": "/api/version"
    },
    {
        "type": LocalServerType.LMSTUDIO,
        "name": "LM Studio Local Server",
        "base_url": "http://127.0.0.1:1234/v1",
        "probe_path": "/models",
        "version_path": None
    },
    {
        "type": LocalServerType.VLLM,
        "name": "vLLM Inference Engine",
        "base_url": "http://127.0.0.1:8000/v1",
        "probe_path": "/models",
        "version_path": None
    },
    {
        "type": LocalServerType.LLAMACPP,
        "name": "llama.cpp Local Server",
        "base_url": "http://127.0.0.1:8080/v1",
        "probe_path": "/models",
        "version_path": None
    },
    {
        "type": LocalServerType.LOCALAI,
        "name": "LocalAI Server",
        "base_url": "http://127.0.0.1:8080",
        "probe_path": "/models",
        "version_path": None
    }
]


class LocalEndpointDetector:
    """Scans and probes running local AI inference servers on localhost."""

    @staticmethod
    async def probe_endpoint(probe_cfg: Dict[str, Any]) -> LocalEndpointStatus:
        server_type = probe_cfg["type"]
        name = probe_cfg["name"]
        base_url = probe_cfg["base_url"].rstrip("/")
        probe_path = probe_cfg["probe_path"]
        version_path = probe_cfg.get("version_path")

        url = f"{base_url}{probe_path}"
        start = time.perf_counter()

        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                resp = await client.get(url)
                latency = (time.perf_counter() - start) * 1000.0

                if resp.status_code == 200:
                    data = resp.json()
                    models: List[str] = []
                    version: Optional[str] = None

                    # Extract models based on daemon format
                    if server_type == LocalServerType.OLLAMA:
                        models = [m.get("name") for m in data.get("models", []) if m.get("name")]
                        if version_path:
                            try:
                                v_resp = await client.get(f"{base_url}{version_path}")
                                if v_resp.status_code == 200:
                                    version = v_resp.json().get("version")
                            except Exception:
                                pass
                    else:
                        # OpenAI-style /models response
                        models = [m.get("id") for m in data.get("data", []) if m.get("id")]

                    return LocalEndpointStatus(
                        server_type=server_type,
                        name=name,
                        base_url=base_url,
                        is_running=True,
                        version=version or "online",
                        detected_models=models,
                        latency_ms=round(latency, 2),
                        error_detail=None
                    )
                else:
                    return LocalEndpointStatus(
                        server_type=server_type,
                        name=name,
                        base_url=base_url,
                        is_running=False,
                        latency_ms=round(latency, 2),
                        error_detail=f"Server returned HTTP {resp.status_code}"
                    )
        except Exception as e:
            latency = (time.perf_counter() - start) * 1000.0
            return LocalEndpointStatus(
                server_type=server_type,
                name=name,
                base_url=base_url,
                is_running=False,
                latency_ms=round(latency, 2),
                error_detail=f"Connection refused / not running ({str(e).split(':')[-1].strip()})"
            )

    @classmethod
    async def scan_all(cls, custom_endpoints: Optional[List[Dict[str, Any]]] = None) -> List[LocalEndpointStatus]:
        probes = list(DEFAULT_LOCAL_PROBES)
        if custom_endpoints:
            probes.extend(custom_endpoints)

        tasks = [cls.probe_endpoint(p) for p in probes]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        return results

    @staticmethod
    def assess_hardware() -> HardwareAssessment:
        """Inspects host RAM and hardware to recommend optimal local model sizes."""
        mem = psutil.virtual_memory()
        total_ram_gb = round(mem.total / (1024 ** 3), 1)
        avail_ram_gb = round(mem.available / (1024 ** 3), 1)

        # Check GPU availability heuristic
        has_gpu = False
        gpu_name = None

        try:
            # Check NVIDIA GPU via nvidia-smi if available
            import shutil, subprocess
            if shutil.which("nvidia-smi"):
                out = subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], text=True)
                gpu_name = out.strip().split("\n")[0]
                has_gpu = True
        except Exception:
            pass

        # Recommendation matrix
        if total_ram_gb >= 64:
            param_size = "70B"
            quant = "Q4_K_M"
        elif total_ram_gb >= 32:
            param_size = "32B"
            quant = "Q4_K_M"
        elif total_ram_gb >= 16:
            param_size = "14B"
            quant = "Q4_K_M"
        else:
            param_size = "7B / 3B"
            quant = "Q4_K_S"

        return HardwareAssessment(
            total_ram_gb=total_ram_gb,
            available_ram_gb=avail_ram_gb,
            has_gpu=has_gpu,
            gpu_name=gpu_name,
            recommended_quantization=quant,
            max_recommended_param_size=param_size
        )
