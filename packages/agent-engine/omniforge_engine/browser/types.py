"""
Data models and types for the OMNIFORGE Browser Automation and Web Research Subsystem.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class BrowserActionType(str, Enum):
    LAUNCH = "launch"
    NAVIGATE = "navigate"
    CLICK = "click"
    TYPE = "type"
    PRESS = "press"
    SELECT = "select"
    CHECK = "check"
    UNCHECK = "uncheck"
    SCREENSHOT = "screenshot"
    INSPECT = "inspect"
    CONSOLE_LOGS = "console_logs"
    NETWORK_LOGS = "network_logs"
    EXECUTE_SCRIPT = "execute_script"
    NEW_TAB = "new_tab"
    SWITCH_TAB = "switch_tab"
    CLOSE_TAB = "close_tab"
    CLOSE_BROWSER = "close_browser"
    TEST_ASSERTION = "test_assertion"
    RESEARCH = "research"


class AssertionType(str, Enum):
    EXISTS = "exists"
    VISIBLE = "visible"
    TEXT_CONTAINS = "text_contains"
    ATTRIBUTE_EQUALS = "attribute_equals"
    VALUE_EQUALS = "value_equals"
    COUNT_EQUALS = "count_equals"
    STATUS_CODE_EQUALS = "status_code_equals"


@dataclass
class BrowserProfile:
    """Configurable profile for browser contexts."""
    profile_id: str = field(default_factory=lambda: f"prof-{uuid.uuid4().hex[:8]}")
    name: str = "Default Profile"
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36 OMNIFORGE/1.0"
    )
    viewport_width: int = 1280
    viewport_height: int = 800
    locale: str = "en-US"
    timezone: str = "UTC"
    color_scheme: str = "dark"
    bypass_csp: bool = False
    is_headless: bool = True
    permissions: List[str] = field(default_factory=list)
    storage_state_path: Optional[str] = None
    proxy: Optional[Dict[str, str]] = None
    download_dir: Optional[str] = None


@dataclass
class NavigationResult:
    """Result of a page navigation."""
    url: str
    status_code: int = 200
    title: str = ""
    content_length: int = 0
    redirected_from: Optional[str] = None
    load_time_ms: float = 0.0
    success: bool = True
    error: Optional[str] = None


@dataclass
class PageInspection:
    """Detailed structural and accessibility inspection of a rendered web page."""
    url: str
    title: str
    elements_count: int = 0
    headings: List[Dict[str, str]] = field(default_factory=list)  # [{"level": "h1", "text": "..."}]
    links_count: int = 0
    forms_count: int = 0
    inputs_count: int = 0
    buttons_count: int = 0
    text_sample: str = ""
    accessibility_summary: Dict[str, Any] = field(default_factory=dict)
    interactive_elements: List[Dict[str, str]] = field(default_factory=list)


@dataclass
class ConsoleMessage:
    """Browser console message event."""
    msg_type: str  # "info", "warn", "error", "log", "debug"
    text: str
    location: str = ""
    timestamp: float = field(default_factory=time.time)


@dataclass
class NetworkRequestLog:
    """Log entry for an outbound network request from the browser."""
    url: str
    method: str = "GET"
    status: int = 200
    resource_type: str = "document"  # document, script, stylesheet, fetch, xhr, image
    failure_reason: Optional[str] = None
    duration_ms: float = 0.0
    timestamp: float = field(default_factory=time.time)
    request_headers: Dict[str, str] = field(default_factory=dict)
    response_headers: Dict[str, str] = field(default_factory=dict)


@dataclass
class FormAction:
    """Specification of an interactive form action."""
    action_type: str  # "type", "click", "select", "check", "uncheck", "press"
    selector: str
    value: Optional[str] = None
    timeout_ms: int = 5000


@dataclass
class TestAssertion:
    """Single assertion in a web application test suite."""
    __test__ = False
    selector: str
    assertion_type: AssertionType
    expected_value: Any
    actual_value: Any = None
    passed: bool = False
    error_message: Optional[str] = None
    duration_ms: float = 0.0


@dataclass
class TestRunResult:
    """Comprehensive outcome of executing an automated web application test."""
    __test__ = False
    test_name: str
    target_url: str
    assertions_total: int
    assertions_passed: int
    assertions_failed: int
    duration_ms: float
    passed: bool
    assertions: List[TestAssertion] = field(default_factory=list)
    console_errors_count: int = 0
    network_errors_count: int = 0
    screenshot_path: Optional[str] = None
    logs: List[str] = field(default_factory=list)


@dataclass
class ResearchQuery:
    """Specification of a web and documentation research task."""
    topic: str
    query: str
    target_domains: List[str] = field(default_factory=list)
    max_pages: int = 3
    extract_code_snippets: bool = True
    follow_links: bool = True
    context_notes: str = ""


@dataclass
class ResearchSource:
    """Extracted content from an individual researched source."""
    url: str
    title: str
    snippet: str
    headings: List[str] = field(default_factory=list)
    code_blocks: List[Dict[str, str]] = field(default_factory=list)  # [{"lang": "python", "code": "..."}]


@dataclass
class ResearchReport:
    """Synthesized research output delivered to coding agents."""
    report_id: str = field(default_factory=lambda: f"rep-{uuid.uuid4().hex[:8]}")
    topic: str = ""
    query: str = ""
    summary: str = ""
    sources: List[ResearchSource] = field(default_factory=list)
    code_examples: List[Dict[str, str]] = field(default_factory=list)
    key_takeaways: List[str] = field(default_factory=list)
    confidence_score: float = 0.95
    duration_s: float = 0.0
    created_at: float = field(default_factory=time.time)


@dataclass
class BrowserActionLog:
    """Auditable log entry for every browser interaction."""
    action_id: str = field(default_factory=lambda: f"act-{uuid.uuid4().hex[:8]}")
    action_type: BrowserActionType = BrowserActionType.NAVIGATE
    session_id: str = "default"
    target: str = ""
    outcome: str = "success"  # "success", "failure", "blocked"
    duration_ms: float = 0.0
    screenshot_path: Optional[str] = None
    error_message: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)
