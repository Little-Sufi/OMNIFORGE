"""
Unified Browser Service coordinating Playwright automation, session profiles,
testing execution, and documentation research.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from .driver import PlaywrightDriver
from .research_agent import ResearchAgent
from .security import BrowserSecurityPolicy
from .session import BrowserSession, BrowserSessionManager
from .testing import WebApplicationTester
from .types import (
    BrowserActionLog,
    BrowserProfile,
    ConsoleMessage,
    FormAction,
    NavigationResult,
    NetworkRequestLog,
    PageInspection,
    ResearchQuery,
    ResearchReport,
    TestAssertion,
    TestRunResult,
)

logger = logging.getLogger("omniforge.browser.service")


class BrowserService:
    """
    Central entrypoint for OMNIFORGE browser automation,
    web application testing, and autonomous documentation research.
    """

    def __init__(
        self,
        security_policy: Optional[BrowserSecurityPolicy] = None,
    ):
        self.session_manager = BrowserSessionManager()
        self.security_policy = security_policy or BrowserSecurityPolicy()
        self.driver = PlaywrightDriver(
            session_manager=self.session_manager,
            security_policy=self.security_policy,
        )
        self.tester = WebApplicationTester(
            driver=self.driver,
            session_manager=self.session_manager,
        )
        self.research_agent = ResearchAgent(
            driver=self.driver,
            session_manager=self.session_manager,
        )

    async def initialize(self) -> None:
        """Initializes the underlying Playwright engine."""
        await self.driver.initialize()

    async def shutdown(self) -> None:
        """Terminates all active browser contexts and stops the engine."""
        await self.driver.shutdown()

    # Session & Profile Management
    async def create_session(
        self,
        session_id: Optional[str] = None,
        profile_id: str = "default",
        custom_profile: Optional[BrowserProfile] = None,
    ) -> BrowserSession:
        """Creates and launches a new browser session."""
        session = self.session_manager.create_session(
            session_id=session_id,
            profile_id=profile_id,
            custom_profile=custom_profile,
        )
        await self.driver.launch_session(session.session_id, profile=session.profile)
        return session

    def get_session(self, session_id: str) -> Optional[BrowserSession]:
        return self.session_manager.get_session(session_id)

    def list_sessions(self) -> List[BrowserSession]:
        return self.session_manager.list_sessions()

    def list_profiles(self) -> List[BrowserProfile]:
        return self.session_manager.list_profiles()

    async def close_session(self, session_id: str) -> bool:
        await self.driver.close_session_resources(session_id)
        return True

    # Core Navigation & Interaction
    async def navigate(
        self,
        session_id: str,
        url: str,
        wait_until: str = "load",
        timeout_ms: int = 30000,
    ) -> NavigationResult:
        return await self.driver.navigate(session_id, url, wait_until=wait_until, timeout_ms=timeout_ms)

    async def inspect_page(self, session_id: str) -> PageInspection:
        return await self.driver.inspect_page(session_id)

    async def take_screenshot(
        self,
        session_id: str,
        file_path: Optional[str] = None,
        full_page: bool = False,
        selector: Optional[str] = None,
    ) -> bytes:
        return await self.driver.take_screenshot(
            session_id=session_id,
            file_path=file_path,
            full_page=full_page,
            selector=selector,
        )

    async def interact(self, session_id: str, action: FormAction) -> bool:
        return await self.driver.interact_form(session_id, action)

    async def execute_script(self, session_id: str, script: str, arg: Any = None) -> Any:
        return await self.driver.execute_script(session_id, script, arg)

    async def new_tab(self, session_id: str, url: Optional[str] = None) -> int:
        return await self.driver.new_tab(session_id, url)

    async def switch_tab(self, session_id: str, tab_index: int) -> bool:
        return await self.driver.switch_tab(session_id, tab_index)

    async def close_tab(self, session_id: str, tab_index: Optional[int] = None) -> bool:
        return await self.driver.close_tab(session_id, tab_index)

    # Web Testing
    async def run_test(
        self,
        session_id: str,
        test_name: str,
        target_url: str,
        actions: Optional[List[FormAction]] = None,
        assertions: Optional[List[TestAssertion]] = None,
        screenshot_dir: Optional[str] = None,
    ) -> TestRunResult:
        return await self.tester.run_test(
            session_id=session_id,
            test_name=test_name,
            target_url=target_url,
            actions=actions,
            assertions=assertions,
            screenshot_dir=screenshot_dir,
        )

    # Documentation Research
    async def research(
        self,
        query: ResearchQuery,
        session_id: Optional[str] = None,
    ) -> ResearchReport:
        return await self.research_agent.execute_research(query, session_id=session_id)

    async def handle_agent_research_request(
        self,
        request: Dict[str, Any],
        message_bus: Optional[Any] = None,
    ) -> ResearchReport:
        return await self.research_agent.handle_agent_research_request(request, message_bus=message_bus)

    # Logs & Telemetry
    def get_action_logs(self, session_id: str) -> List[BrowserActionLog]:
        session = self.session_manager.get_session(session_id)
        return session.action_logs if session else []

    def get_console_errors(self, session_id: str) -> List[ConsoleMessage]:
        session = self.session_manager.get_session(session_id)
        return session.get_console_errors() if session else []

    def get_network_errors(self, session_id: str) -> List[NetworkRequestLog]:
        session = self.session_manager.get_session(session_id)
        return session.get_network_errors() if session else []
