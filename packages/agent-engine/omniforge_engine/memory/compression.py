"""
Context compression and conversation summarization algorithms for OMNIFORGE.
Reduces token context size while preserving architectural decisions, code refs, and task state.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


class ContextCompressor:
    """
    Compresses chat histories, terminal logs, and repository context
    to fit within constrained LLM context windows.
    """

    @classmethod
    def compress_logs(cls, raw_logs: str, max_lines: int = 50) -> str:
        """Trims verbose terminal/build logs while keeping head, tail, and error lines."""
        if not raw_logs or not isinstance(raw_logs, str):
            return ""

        lines = raw_logs.splitlines()
        if len(lines) <= max_lines:
            return raw_logs

        head = lines[:10]
        tail = lines[-25:]

        # Extract any error/exception lines from the middle
        mid = lines[10:-25]
        error_lines = [
            l for l in mid
            if re.search(r"(error|exception|fail|traceback|fatal)", l, re.IGNORECASE)
        ][:15]

        compressed = head + ["... [truncated verbose output] ..."] + error_lines + tail
        return "\n".join(compressed)

    @classmethod
    def compress_conversation_history(
        cls,
        messages: List[Dict[str, str]],
        max_tokens_approx: int = 2000,
    ) -> List[Dict[str, str]]:
        """
        Retains system instructions and recent user/assistant turns,
        compressing intermediate turns into concise bullet points.
        """
        if len(messages) <= 6:
            return messages

        system_msgs = [m for m in messages if m.get("role") == "system"]
        recent_msgs = messages[-4:]
        intermediate = messages[len(system_msgs) : -4]

        # Summarize intermediate messages
        bullets = []
        for m in intermediate:
            role = m.get("role", "unknown")
            content = m.get("content", "").strip()
            first_line = content.splitlines()[0] if content else ""
            bullets.append(f"- {role.capitalize()}: {first_line[:120]}...")

        summary_msg = {
            "role": "system",
            "content": f"[Context Summary of {len(intermediate)} earlier turns]:\n" + "\n".join(bullets),
        }

        return system_msgs + [summary_msg] + recent_msgs


class ConversationSummarizer:
    """Summarizes chat interactions into persistent project knowledge."""

    @classmethod
    def summarize(
        cls,
        messages: List[Dict[str, str]],
        project_name: str = "OMNIFORGE Workspace",
    ) -> Dict[str, Any]:
        """Extracts key discussion topics, files referenced, and decisions reached."""
        user_requests = []
        assistant_actions = []
        referenced_files = set()
        decisions = []

        file_regex = re.compile(r"([a-zA-Z0-9_\-/\\]+\.(?:py|tsx|ts|js|jsx|json|md|html|css))")

        for m in messages:
            content = m.get("content", "")
            role = m.get("role", "")

            # Track files
            for match in file_regex.findall(content):
                referenced_files.add(match)

            if role == "user":
                user_requests.append(content[:150])
            elif role == "assistant":
                if "decision" in content.lower() or "decided" in content.lower():
                    decisions.append(content[:150])
                else:
                    assistant_actions.append(content[:100])

        summary_text = (
            f"Conversation Summary for {project_name}:\n"
            f"User Topics: {'; '.join(user_requests[:3])}\n"
            f"Files Discussed: {', '.join(list(referenced_files)[:8]) or 'None'}"
        )

        return {
            "summary": summary_text,
            "user_requests_count": len(user_requests),
            "files_referenced": list(referenced_files),
            "decisions_identified": decisions,
        }
