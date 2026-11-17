"""
OMNIFORGE Browser Automation, Web Application Testing, and Research Engine.
"""

from .types import (
    AssertionType,
    BrowserActionLog,
    BrowserActionType,
    BrowserProfile,
    ConsoleMessage,
    FormAction,
    NavigationResult,
    NetworkRequestLog,
    PageInspection,
    ResearchQuery,
    ResearchReport,
    ResearchSource,
    TestAssertion,
    TestRunResult,
)
from .security import BrowserSecurityPolicy, BrowserSecurityViolation
from .session import BrowserSession, BrowserSessionManager
from .driver import PlaywrightDriver
from .testing import WebApplicationTester
from .research_agent import ResearchAgent
from .service import BrowserService

__all__ = [
    "AssertionType",
    "BrowserActionLog",
    "BrowserActionType",
    "BrowserProfile",
    "BrowserSecurityPolicy",
    "BrowserSecurityViolation",
    "BrowserSession",
    "BrowserSessionManager",
    "BrowserService",
    "ConsoleMessage",
    "FormAction",
    "NavigationResult",
    "NetworkRequestLog",
    "PageInspection",
    "PlaywrightDriver",
    "ResearchAgent",
    "ResearchQuery",
    "ResearchReport",
    "ResearchSource",
    "TestAssertion",
    "TestRunResult",
    "WebApplicationTester",
]
