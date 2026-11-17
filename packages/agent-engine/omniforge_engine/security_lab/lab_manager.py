from __future__ import annotations
import shutil
import subprocess
import logging
from typing import Dict, List, Optional
from .types import LabEnvironment

logger = logging.getLogger("omniforge.security_lab.lab_manager")

CURATED_LAB_ENVIRONMENTS: List[LabEnvironment] = [
    LabEnvironment(
        id="juice-shop",
        name="OWASP Juice Shop",
        description="Modern insecure web application for security training, covering the entire OWASP Top 10.",
        docker_image="bkimminich/juice-shop:latest",
        local_port=3005,
        status="stopped",
        is_isolated=True
    ),
    LabEnvironment(
        id="dvwa",
        name="Damn Vulnerable Web App (DVWA)",
        description="PHP/MySQL web application designed to practice common web vulnerabilities securely.",
        docker_image="vulnerables/web-dvwa:latest",
        local_port=8085,
        status="stopped",
        is_isolated=True
    ),
    LabEnvironment(
        id="webgoat",
        name="OWASP WebGoat",
        description="Deliberately insecure application maintained by OWASP for hands-on vulnerability lessons.",
        docker_image="webgoat/webgoat:latest",
        local_port=8086,
        status="stopped",
        is_isolated=True
    ),
]


class SecurityLabEnvironmentManager:
    """
    Manages isolated local Docker container environments for safe,
    reproducible security training and authorized vulnerability assessment.
    """

    def __init__(self):
        self._environments = {env.id: env for env in CURATED_LAB_ENVIRONMENTS}

    def is_docker_available(self) -> bool:
        """Checks if the Docker CLI is installed and responsive on host."""
        if not shutil.which("docker"):
            return False
        try:
            res = subprocess.run(
                ["docker", "info"],
                capture_output=True,
                text=True,
                timeout=3.0
            )
            return res.returncode == 0
        except Exception:
            return False

    def list_environments(self) -> List[LabEnvironment]:
        """Returns all configured lab environments with live status."""
        docker_ok = self.is_docker_available()
        for env in self._environments.values():
            if not docker_ok:
                env.status = "docker_unavailable"
            else:
                env.status = self._check_container_status(env.id)
        return list(self._environments.values())

    def _check_container_status(self, env_id: str) -> str:
        try:
            container_name = f"omniforge-lab-{env_id}"
            res = subprocess.run(
                ["docker", "inspect", "-f", "{{.State.Status}}", container_name],
                capture_output=True,
                text=True,
                timeout=2.0
            )
            if res.returncode == 0:
                status = res.stdout.strip().lower()
                return "running" if status == "running" else "stopped"
            return "stopped"
        except Exception:
            return "stopped"

    def start_environment(self, env_id: str) -> Dict[str, Any]:
        """Launches the selected training container in isolated network."""
        if not self.is_docker_available():
            return {
                "success": False,
                "error": "Docker is not installed or the Docker daemon is not running on this host."
            }

        env = self._environments.get(env_id)
        if not env:
            return {"success": False, "error": f"Environment '{env_id}' not found."}

        container_name = f"omniforge-lab-{env.id}"
        # Stop existing if stopped/paused
        try:
            subprocess.run(["docker", "rm", "-f", container_name], capture_output=True, timeout=5.0)
            # Run container binding to 127.0.0.1 exclusively
            run_cmd = [
                "docker", "run", "-d",
                "--name", container_name,
                "-p", f"127.0.0.1:{env.local_port}:{env.local_port if env_id == 'juice-shop' else 80}",
                "--restart", "no",
                env.docker_image
            ]
            res = subprocess.run(run_cmd, capture_output=True, text=True, timeout=15.0)
            if res.returncode == 0:
                env.status = "running"
                return {
                    "success": True,
                    "id": env.id,
                    "url": f"http://127.0.0.1:{env.local_port}",
                    "container_id": res.stdout.strip()[:12]
                }
            return {"success": False, "error": res.stderr.strip()}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def stop_environment(self, env_id: str) -> Dict[str, Any]:
        """Stops and tears down the lab container."""
        if not self.is_docker_available():
            return {"success": False, "error": "Docker is not available."}

        container_name = f"omniforge-lab-{env_id}"
        try:
            res = subprocess.run(["docker", "rm", "-f", container_name], capture_output=True, text=True, timeout=5.0)
            if env_id in self._environments:
                self._environments[env_id].status = "stopped"
            return {"success": res.returncode == 0}
        except Exception as e:
            return {"success": False, "error": str(e)}
