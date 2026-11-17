"""
OMNIFORGE Security Architecture - Three-Tier Command Risk Classifier.
"""

from __future__ import annotations

import re
import shlex
from typing import List, Tuple
from ..types import CommandRiskTier


class CommandRiskClassifier:
    """
    Classifies arbitrary shell command strings into Green, Yellow, or Red risk tiers.
    Applies tokenized heuristic analysis to avoid shell injection evasion.
    """

    # Green: Read-only inspection and safe queries
    GREEN_COMMANDS = {
        "ls", "dir", "pwd", "cd", "cat", "type", "head", "tail", "more", "less",
        "grep", "findstr", "where", "which", "echo", "echo.", "wc", "stat",
        "git status", "git diff", "git log", "git branch", "git show", "git rev-parse",
        "python --version", "node -v", "npm -v", "cargo --version", "rustc --version",
        "tree", "find",
    }

    # Yellow: Safe development cycles (build, test, lint, format)
    YELLOW_COMMANDS = {
        "npm test", "npm run", "npm install", "npm i", "npm add", "npm ci",
        "pnpm test", "pnpm run", "pnpm add", "pnpm install",
        "yarn test", "yarn build", "yarn add",
        "pytest", "python -m pytest", "python -m unittest",
        "cargo check", "cargo build", "cargo test", "cargo clippy",
        "go test", "go build", "go run",
        "pip install", "poetry run", "poetry install",
        "ruff", "black", "mypy", "eslint", "prettier", "tsc", "vite build",
        "git add", "git commit", "git checkout -b", "git switch", "git stash",
    }

    # Red: Destructive filesystem deletion, privilege escalation, remote shells, process killing
    RED_PATTERNS = [
        r"\brm\s+(-[a-zA-Z]*r[a-zA-Z]*f?|-rf|--recursive)\b",
        r"\b(del|erase|rmdir|rd)\s+/[sS]\b",
        r"\b(rmdir|rm|del|unlink|shred)\b",
        r"\b(sudo|su|runas|doas)\b",
        r"\b(kill|pkill|killall|taskkill)\b",
        r"\b(shutdown|reboot|halt|init\s+0)\b",
        r"\b(curl|wget|nc|netcat|ncat|ssh|scp|sftp|ftp)\b",
        r"\b(mkfs|dd|format|fdisk|diskpart)\b",
        r"\bchmod\s+([0-7]{3,4}|\+x)\b",
        r"\bchown\b",
        r"\b(powershell|pwsh|cmd)(\.exe)?\s+(-enc|-encodedcommand|-e)\b",
        r">\s*/dev/(sd[a-z]|null)",
        r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:",  # Fork bomb
    ]

    def __init__(self, red_override_commands: List[str] = None):
        self.red_compiled = [re.compile(p, re.IGNORECASE) for p in self.RED_PATTERNS]
        self.red_overrides = red_override_commands or []

    def classify(self, command_line: str) -> Tuple[CommandRiskTier, str]:
        """
        Classifies a command string and returns its (Tier, Rationale).
        """
        cleaned = command_line.strip()
        if not cleaned:
            return CommandRiskTier.GREEN, "Empty command"

        # Check explicit overrides
        for override in self.red_overrides:
            if override in cleaned:
                return CommandRiskTier.RED, f"Matches user red override pattern '{override}'"

        # Check Red Tier regular expressions (dangerous commands)
        for pattern in self.red_compiled:
            if pattern.search(cleaned):
                return (
                    CommandRiskTier.RED,
                    f"Command matches destructive or privilege escalation rule: {pattern.pattern}",
                )

        # Check chained commands (&&, ||, ;, |) - if any sub-command is red, whole line is red
        sub_commands = re.split(r"[;&|]+", cleaned)
        if len(sub_commands) > 1:
            for sub in sub_commands:
                sub_clean = sub.strip()
                if not sub_clean:
                    continue
                sub_tier, sub_reason = self.classify(sub_clean)
                if sub_tier == CommandRiskTier.RED:
                    return CommandRiskTier.RED, f"Chained sub-command is RED: {sub_clean} ({sub_reason})"

        # Check Green Tier exact / prefix matches
        lower_cmd = cleaned.lower()
        for green in self.GREEN_COMMANDS:
            if lower_cmd == green or lower_cmd.startswith(green + " "):
                return CommandRiskTier.GREEN, f"Matches safe read-only pattern '{green}'"

        # Check Yellow Tier prefix matches
        for yellow in self.YELLOW_COMMANDS:
            if lower_cmd == yellow or lower_cmd.startswith(yellow + " "):
                return CommandRiskTier.YELLOW, f"Matches standard development lifecycle task '{yellow}'"

        # Check base executable
        try:
            tokens = shlex.split(cleaned, posix=False)
            base_exe = tokens[0].lower() if tokens else ""
            if base_exe in {"git", "npm", "pnpm", "yarn", "pytest", "python", "node", "cargo", "go", "tsc"}:
                return CommandRiskTier.YELLOW, f"Standard dev tool invocation: {base_exe}"
        except Exception:
            pass

        # Default fallback for unknown commands is Yellow in autonomous or Red if contains pipes/redirections
        if ">" in cleaned or "|" in cleaned:
            return CommandRiskTier.RED, "Unclassified command with I/O redirection or piping"

        return CommandRiskTier.YELLOW, "Unclassified standard command"
