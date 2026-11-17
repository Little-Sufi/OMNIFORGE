"""
Browser session and profile management for OMNIFORGE.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from .types import BrowserActionLog, BrowserProfile, ConsoleMessage, NetworkRequestLog

logger = logging.getLogger("omniforge.browser.session")


class BrowserSession:
    """
    Represents an isolated browser session with its own profile,
    pages, history, network trace, and console logs.
    """

    def __init__(self, session_id: str, profile: BrowserProfile):
        self.session_id = session_id
        self.profile = profile
        self.created_at = time.time()
        self.active_tab_index = 0
        self.pages: List[Any] = []  # Playwright Page objects or mock/driver references
        self.action_logs: List[BrowserActionLog] = []
        self.console_messages: List[ConsoleMessage] = []
        self.network_logs: List[NetworkRequestLog] = []
        self.is_active = True
        self.current_url = "about:blank"
        self.metadata: Dict[str, Any] = {}

    def log_action(
        self,
        action_type: Any,
        target: str,
        outcome: str = "success",
        duration_ms: float = 0.0,
        screenshot_path: Optional[str] = None,
        error_message: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> BrowserActionLog:
        """Records an auditable browser action."""
        entry = BrowserActionLog(
            action_type=action_type,
            session_id=self.session_id,
            target=target,
            outcome=outcome,
            duration_ms=duration_ms,
            screenshot_path=screenshot_path,
            error_message=error_message,
            metadata=metadata or {},
        )
        self.action_logs.append(entry)
        return entry

    def record_console(self, msg_type: str, text: str, location: str = "") -> None:
        """Appends a captured browser console message."""
        self.console_messages.append(
            ConsoleMessage(msg_type=msg_type, text=text, location=location)
        )

    def record_network(
        self,
        url: str,
        method: str,
        status: int,
        resource_type: str = "document",
        failure_reason: Optional[str] = None,
        duration_ms: float = 0.0,
        request_headers: Optional[Dict[str, str]] = None,
        response_headers: Optional[Dict[str, str]] = None,
    ) -> None:
        """Appends a captured network request event."""
        self.network_logs.append(
            NetworkRequestLog(
                url=url,
                method=method,
                status=status,
                resource_type=resource_type,
                failure_reason=failure_reason,
                duration_ms=duration_ms,
                request_headers=request_headers or {},
                response_headers=response_headers or {},
            )
        )

    def get_console_errors(self) -> List[ConsoleMessage]:
        """Returns only console errors."""
        return [msg for msg in self.console_messages if msg.msg_type.lower() == "error"]

    def get_network_errors(self) -> List[NetworkRequestLog]:
        """Returns failed network requests (status >= 400 or network failure)."""
        return [
            req for req in self.network_logs
            if req.status >= 400 or req.failure_reason is not None
        ]


class BrowserSessionManager:
    """Manages active browser sessions and configured browser profiles."""

    def __init__(self):
        self._sessions: Dict[str, BrowserSession] = {}
        self._profiles: Dict[str, BrowserProfile] = {}
        self._init_default_profiles()

    def _init_default_profiles(self) -> None:
        """Pre-seeds standard browser profiles."""
        default_prof = BrowserProfile(
            profile_id="default",
            name="Default Headless Desktop",
            viewport_width=1280,
            viewport_height=800,
            color_scheme="dark",
            is_headless=True,
        )
        research_prof = BrowserProfile(
            profile_id="research",
            name="Documentation Researcher",
            viewport_width=1440,
            viewport_height=900,
            color_scheme="dark",
            is_headless=True,
            user_agent="OMNIFORGE-ResearchEngine/1.0 (+https://github.com/omniforge)",
        )
        mobile_prof = BrowserProfile(
            profile_id="mobile",
            name="Mobile Device Simulator",
            viewport_width=390,
            viewport_height=844,
            color_scheme="dark",
            is_headless=True,
            user_agent=(
                "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
            ),
        )
        headed_prof = BrowserProfile(
            profile_id="headed-debug",
            name="Headed Debug Mode",
            viewport_width=1280,
            viewport_height=800,
            color_scheme="dark",
            is_headless=False,
        )

        for p in (default_prof, research_prof, mobile_prof, headed_prof):
            self._profiles[p.profile_id] = p

    def create_session(
        self,
        session_id: Optional[str] = None,
        profile_id: str = "default",
        custom_profile: Optional[BrowserProfile] = None,
    ) -> BrowserSession:
        """Creates and registers a new browser session."""
        sid = session_id or f"sess-{uuid.uuid4().hex[:8]}"
        profile = custom_profile or self._profiles.get(profile_id) or self._profiles["default"]

        session = BrowserSession(session_id=sid, profile=profile)
        self._sessions[sid] = session
        return session

    def get_session(self, session_id: str) -> Optional[BrowserSession]:
        """Retrieves an existing session by ID."""
        return self._sessions.get(session_id)

    def list_sessions(self) -> List[BrowserSession]:
        """Returns all registered sessions."""
        return list(self._sessions.values())

    def close_session(self, session_id: str) -> bool:
        """Marks a session as inactive and removes it."""
        session = self._sessions.pop(session_id, None)
        if session:
            session.is_active = False
            return True
        return False

    def register_profile(self, profile: BrowserProfile) -> None:
        """Adds or updates a browser profile."""
        self._profiles[profile.profile_id] = profile

    def get_profile(self, profile_id: str) -> Optional[BrowserProfile]:
        """Retrieves a profile by ID."""
        return self._profiles.get(profile_id)

    def list_profiles(self) -> List[BrowserProfile]:
        """Returns all configured profiles."""
        return list(self._profiles.values())
