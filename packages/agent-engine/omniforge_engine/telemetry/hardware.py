"""
Hardware telemetry collector gathering genuine CPU, RAM, and GPU metrics.
Never fabricates stats; uses psutil and nvidia-smi with graceful fallback.
"""

from __future__ import annotations

import logging
import subprocess
import time
from typing import Optional

try:
    import psutil
except ImportError:
    psutil = None

from .types import HostHardwareMetrics

logger = logging.getLogger("omniforge.telemetry.hardware")


class HardwareMetricsCollector:
    """Gathers real-time host hardware metrics."""

    @classmethod
    def collect_host_metrics(cls) -> HostHardwareMetrics:
        """Captures current CPU, RAM, and GPU performance indicators."""
        cpu_pct = 0.0
        cpu_cores = 1
        cpu_freq = None
        ram_total_gb = 0.0
        ram_used_gb = 0.0
        ram_pct = 0.0

        if psutil:
            try:
                cpu_pct = float(psutil.cpu_percent(interval=None))
                cpu_cores = psutil.cpu_count(logical=True) or 1
                freq = psutil.cpu_freq()
                if freq:
                    cpu_freq = float(freq.current)

                vm = psutil.virtual_memory()
                ram_total_gb = round(vm.total / (1024 ** 3), 2)
                ram_used_gb = round(vm.used / (1024 ** 3), 2)
                ram_pct = float(vm.percent)
            except Exception as e:
                logger.warning(f"Error collecting psutil metrics: {e}")

        # Real GPU Metrics via nvidia-smi
        gpu_info = cls._query_nvidia_smi()

        return HostHardwareMetrics(
            cpu_percent=cpu_pct,
            cpu_cores=cpu_cores,
            cpu_freq_mhz=cpu_freq,
            ram_total_gb=ram_total_gb,
            ram_used_gb=ram_used_gb,
            ram_percent=ram_pct,
            gpu_available=gpu_info.get("available", False),
            gpu_name=gpu_info.get("name"),
            gpu_utilization_percent=gpu_info.get("utilization_pct"),
            gpu_vram_used_mb=gpu_info.get("vram_used_mb"),
            gpu_vram_total_mb=gpu_info.get("vram_total_mb"),
            gpu_temperature_c=gpu_info.get("temperature_c"),
            timestamp=time.time(),
        )

    @classmethod
    def _query_nvidia_smi(cls) -> dict:
        """Queries nvidia-smi for genuine GPU stats if available."""
        try:
            res = subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=2,
            )
            if res.returncode == 0 and res.stdout.strip():
                parts = [p.strip() for p in res.stdout.strip().split(",")]
                if len(parts) >= 5:
                    return {
                        "available": True,
                        "name": parts[0],
                        "utilization_pct": float(parts[1]),
                        "vram_used_mb": float(parts[2]),
                        "vram_total_mb": float(parts[3]),
                        "temperature_c": float(parts[4]),
                    }
        except Exception:
            # nvidia-smi not available or timed out
            pass

        return {"available": False}
