"""
Playwright driver implementation for browser automation and page interactions.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from typing import Any, Dict, List, Optional

from .security import BrowserSecurityPolicy
from .session import BrowserSession, BrowserSessionManager
from .types import (
    BrowserActionType,
    BrowserProfile,
    FormAction,
    NavigationResult,
    PageInspection,
)

logger = logging.getLogger("omniforge.browser.driver")


class PlaywrightDriver:
    """
    Asynchronous Playwright controller for launching browsers,
    managing tabs, capturing screenshots, interacting with forms,
    and recording console and network telemetry.
    """

    def __init__(
        self,
        session_manager: BrowserSessionManager,
        security_policy: Optional[BrowserSecurityPolicy] = None,
    ):
        self.session_manager = session_manager
        self.security_policy = security_policy or BrowserSecurityPolicy()
        self._playwright: Any = None
        self._browser_instances: Dict[str, Any] = {}
        self._contexts: Dict[str, Any] = {}
        self._is_initialized = False

    async def initialize(self) -> None:
        """Initializes the Playwright async process."""
        if self._is_initialized:
            return
        try:
            from playwright.async_api import async_playwright
            self._pw_cm = async_playwright()
            self._playwright = await self._pw_cm.start()
            self._is_initialized = True
            logger.info("Playwright async engine started successfully.")
        except Exception as e:
            logger.error(f"Failed to start Playwright: {e}")
            raise RuntimeError(f"Playwright initialization error: {e}")

    async def shutdown(self) -> None:
        """Terminates all open browsers and stops Playwright."""
        for sid in list(self._contexts.keys()):
            await self.close_session_resources(sid)

        if self._playwright:
            try:
                await self._playwright.stop()
            except Exception as e:
                logger.warning(f"Error stopping Playwright: {e}")
            self._playwright = None
            self._is_initialized = False

    async def launch_session(
        self,
        session_id: str,
        profile: Optional[BrowserProfile] = None,
    ) -> BrowserSession:
        """Launches a browser context and attaches it to a BrowserSession."""
        if not self._is_initialized:
            await self.initialize()

        session = self.session_manager.get_session(session_id)
        if not session:
            session = self.session_manager.create_session(session_id, custom_profile=profile)
        elif profile:
            session.profile = profile

        prof = session.profile
        t0 = time.time()

        # Launch browser instance if not already cached
        browser_type = self._playwright.chromium
        launch_args = ["--no-sandbox", "--disable-setuid-sandbox"]
        if prof.proxy:
            launch_args.append(f"--proxy-server={prof.proxy.get('server')}")

        launch_kwargs: Dict[str, Any] = {
            "headless": prof.is_headless,
            "args": launch_args,
        }
        try:
            browser = await browser_type.launch(**launch_kwargs)
        except Exception as launch_err:
            # Fall back to system-installed Chromium/Chrome/Edge when Playwright's bundled binary is absent
            import shutil
            candidates = [
                shutil.which("chromium"),
                shutil.which("chromium-browser"),
                shutil.which("google-chrome"),
                shutil.which("chrome"),
                shutil.which("msedge"),
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            ]
            exe_path = next((c for c in candidates if c and os.path.exists(c)), None)
            if not exe_path:
                raise launch_err
            launch_kwargs["executable_path"] = exe_path
            browser = await browser_type.launch(**launch_kwargs)
        self._browser_instances[session_id] = browser

        # Create isolated browser context with profile parameters
        context = await browser.new_context(
            user_agent=prof.user_agent,
            viewport={"width": prof.viewport_width, "height": prof.viewport_height},
            locale=prof.locale,
            timezone_id=prof.timezone,
            color_scheme=prof.color_scheme,
            bypass_csp=prof.bypass_csp,
            permissions=prof.permissions,
        )
        self._contexts[session_id] = context

        # Open initial page
        page = await context.new_page()
        self._attach_telemetry_listeners(session, page)
        session.pages = [page]
        session.active_tab_index = 0

        session.log_action(
            action_type=BrowserActionType.LAUNCH,
            target=prof.name,
            outcome="success",
            duration_ms=(time.time() - t0) * 1000,
            metadata={"headless": prof.is_headless, "viewport": f"{prof.viewport_width}x{prof.viewport_height}"},
        )
        return session

    def _attach_telemetry_listeners(self, session: BrowserSession, page: Any) -> None:
        """Attaches console and network listeners to page for real telemetry recording."""
        page.on("console", lambda msg: session.record_console(
            msg_type=msg.type,
            text=msg.text,
            location=f"{msg.location.get('url', '')}:{msg.location.get('lineNumber', 0)}" if msg.location else "",
        ))

        page.on("requestfailed", lambda req: session.record_network(
            url=req.url,
            method=req.method,
            status=0,
            resource_type=req.resource_type,
            failure_reason=req.failure.error_text if req.failure else "Request Failed",
        ))

        page.on("response", lambda resp: session.record_network(
            url=resp.url,
            method=resp.request.method,
            status=resp.status,
            resource_type=resp.request.resource_type,
            duration_ms=0.0,
        ))

    def _get_active_page(self, session_id: str) -> Any:
        session = self.session_manager.get_session(session_id)
        if not session or not session.pages:
            raise RuntimeError(f"Session '{session_id}' has no open pages or does not exist.")
        idx = max(0, min(session.active_tab_index, len(session.pages) - 1))
        return session.pages[idx]

    async def navigate(
        self,
        session_id: str,
        url: str,
        wait_until: str = "load",
        timeout_ms: int = 30000,
    ) -> NavigationResult:
        """Navigates the active page to target URL with security validation."""
        self.security_policy.validate_url(url)
        page = self._get_active_page(session_id)
        session = self.session_manager.get_session(session_id)
        t0 = time.time()

        try:
            resp = await page.goto(url, wait_until=wait_until, timeout=timeout_ms)
            title = await page.title()
            content = await page.content()
            status_code = resp.status if resp else 200
            load_time_ms = (time.time() - t0) * 1000

            if session:
                session.current_url = page.url
                session.log_action(
                    action_type=BrowserActionType.NAVIGATE,
                    target=url,
                    outcome="success",
                    duration_ms=load_time_ms,
                    metadata={"status_code": status_code, "title": title},
                )

            return NavigationResult(
                url=page.url,
                status_code=status_code,
                title=title,
                content_length=len(content),
                redirected_from=url if page.url != url else None,
                load_time_ms=load_time_ms,
                success=True,
            )
        except Exception as e:
            load_time_ms = (time.time() - t0) * 1000
            if session:
                session.log_action(
                    action_type=BrowserActionType.NAVIGATE,
                    target=url,
                    outcome="failure",
                    duration_ms=load_time_ms,
                    error_message=str(e),
                )
            return NavigationResult(
                url=url,
                status_code=0,
                title="",
                load_time_ms=load_time_ms,
                success=False,
                error=str(e),
            )

    async def inspect_page(self, session_id: str) -> PageInspection:
        """Inspects structural DOM elements, forms, links, and accessibility tree."""
        page = self._get_active_page(session_id)
        session = self.session_manager.get_session(session_id)
        t0 = time.time()

        title = await page.title()
        url = page.url

        # Query structure
        headings_raw = await page.evaluate("""() => {
            const results = [];
            document.querySelectorAll('h1, h2, h3').forEach(el => {
                results.push({ level: el.tagName.toLowerCase(), text: el.innerText.trim() });
            });
            return results.slice(0, 50);
        }""")

        stats = await page.evaluate("""() => {
            return {
                elements_count: document.querySelectorAll('*').length,
                links_count: document.querySelectorAll('a[href]').length,
                forms_count: document.querySelectorAll('form').length,
                inputs_count: document.querySelectorAll('input, textarea, select').length,
                buttons_count: document.querySelectorAll('button, input[type="button"], input[type="submit"]').length,
            };
        }""")

        text_sample = await page.evaluate("""() => {
            return document.body ? document.body.innerText.slice(0, 2000) : '';
        }""")

        interactive = await page.evaluate("""() => {
            const list = [];
            document.querySelectorAll('button, a, input, select, textarea').forEach(el => {
                if (list.length >= 25) return;
                const tag = el.tagName.toLowerCase();
                const text = el.innerText || el.getAttribute('placeholder') || el.getAttribute('name') || el.getAttribute('aria-label') || '';
                const id = el.id ? '#' + el.id : '';
                list.push({ tag: tag, selector: id || tag, label: text.trim().slice(0, 40) });
            });
            return list;
        }""")

        inspection = PageInspection(
            url=url,
            title=title,
            elements_count=stats.get("elements_count", 0),
            headings=headings_raw,
            links_count=stats.get("links_count", 0),
            forms_count=stats.get("forms_count", 0),
            inputs_count=stats.get("inputs_count", 0),
            buttons_count=stats.get("buttons_count", 0),
            text_sample=text_sample,
            accessibility_summary={"headings_present": len(headings_raw) > 0, "forms_detected": stats.get("forms_count", 0)},
            interactive_elements=interactive,
        )

        if session:
            session.log_action(
                action_type=BrowserActionType.INSPECT,
                target=url,
                outcome="success",
                duration_ms=(time.time() - t0) * 1000,
                metadata={"elements": stats.get("elements_count", 0)},
            )

        return inspection

    async def take_screenshot(
        self,
        session_id: str,
        file_path: Optional[str] = None,
        full_page: bool = False,
        selector: Optional[str] = None,
    ) -> bytes:
        """Captures page or element screenshot and optionally saves to path."""
        page = self._get_active_page(session_id)
        session = self.session_manager.get_session(session_id)
        t0 = time.time()

        if file_path:
            os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)

        if selector:
            element = await page.wait_for_selector(selector, timeout=5000)
            if not element:
                raise ValueError(f"Selector '{selector}' not found on page for screenshot.")
            img_bytes = await element.screenshot(path=file_path)
        else:
            img_bytes = await page.screenshot(path=file_path, full_page=full_page)

        if session:
            session.log_action(
                action_type=BrowserActionType.SCREENSHOT,
                target=selector or page.url,
                outcome="success",
                duration_ms=(time.time() - t0) * 1000,
                screenshot_path=file_path,
            )

        return img_bytes

    async def interact_form(self, session_id: str, action: FormAction) -> bool:
        """Executes a form interaction (type, click, check, select)."""
        self.security_policy.validate_form_action(action.selector, action.action_type)
        page = self._get_active_page(session_id)
        session = self.session_manager.get_session(session_id)
        t0 = time.time()

        try:
            if action.action_type == "type":
                await page.fill(action.selector, action.value or "", timeout=action.timeout_ms)
            elif action.action_type == "click":
                await page.click(action.selector, timeout=action.timeout_ms)
            elif action.action_type == "select":
                await page.select_option(action.selector, value=action.value, timeout=action.timeout_ms)
            elif action.action_type == "check":
                await page.check(action.selector, timeout=action.timeout_ms)
            elif action.action_type == "uncheck":
                await page.uncheck(action.selector, timeout=action.timeout_ms)
            elif action.action_type == "press":
                await page.press(action.selector, action.value or "Enter", timeout=action.timeout_ms)
            else:
                raise ValueError(f"Unsupported form action type: '{action.action_type}'")

            if session:
                session.log_action(
                    action_type=BrowserActionType.CLICK if action.action_type == "click" else BrowserActionType.TYPE,
                    target=action.selector,
                    outcome="success",
                    duration_ms=(time.time() - t0) * 1000,
                    metadata={"action": action.action_type},
                )
            return True
        except Exception as e:
            if session:
                session.log_action(
                    action_type=BrowserActionType.CLICK if action.action_type == "click" else BrowserActionType.TYPE,
                    target=action.selector,
                    outcome="failure",
                    duration_ms=(time.time() - t0) * 1000,
                    error_message=str(e),
                )
            raise

    async def execute_script(self, session_id: str, script: str, arg: Any = None) -> Any:
        """Runs custom JavaScript in the active page context."""
        page = self._get_active_page(session_id)
        session = self.session_manager.get_session(session_id)
        t0 = time.time()

        result = await page.evaluate(script, arg)
        if session:
            session.log_action(
                action_type=BrowserActionType.EXECUTE_SCRIPT,
                target="js_evaluate",
                outcome="success",
                duration_ms=(time.time() - t0) * 1000,
            )
        return result

    async def new_tab(self, session_id: str, url: Optional[str] = None) -> int:
        """Opens a new tab in the active browser context."""
        context = self._contexts.get(session_id)
        session = self.session_manager.get_session(session_id)
        if not context or not session:
            raise RuntimeError(f"No active browser context for session '{session_id}'")

        page = await context.new_page()
        self._attach_telemetry_listeners(session, page)
        session.pages.append(page)
        session.active_tab_index = len(session.pages) - 1

        if url:
            await self.navigate(session_id, url)

        session.log_action(
            action_type=BrowserActionType.NEW_TAB,
            target=url or "about:blank",
            outcome="success",
            metadata={"tab_index": session.active_tab_index},
        )
        return session.active_tab_index

    async def switch_tab(self, session_id: str, tab_index: int) -> bool:
        """Switches the active tab index."""
        session = self.session_manager.get_session(session_id)
        if not session or tab_index < 0 or tab_index >= len(session.pages):
            return False
        session.active_tab_index = tab_index
        page = session.pages[tab_index]
        session.current_url = page.url
        session.log_action(
            action_type=BrowserActionType.SWITCH_TAB,
            target=f"tab_{tab_index}",
            outcome="success",
            metadata={"url": page.url},
        )
        return True

    async def close_tab(self, session_id: str, tab_index: Optional[int] = None) -> bool:
        """Closes a specific tab or the currently active tab."""
        session = self.session_manager.get_session(session_id)
        if not session or not session.pages:
            return False

        idx = session.active_tab_index if tab_index is None else tab_index
        if idx < 0 or idx >= len(session.pages):
            return False

        page = session.pages.pop(idx)
        await page.close()
        session.active_tab_index = max(0, min(idx, len(session.pages) - 1))
        session.log_action(
            action_type=BrowserActionType.CLOSE_TAB,
            target=f"tab_{idx}",
            outcome="success",
        )
        return True

    async def close_session_resources(self, session_id: str) -> None:
        """Gracefully closes context and browser instance for a session."""
        context = self._contexts.pop(session_id, None)
        if context:
            try:
                await context.close()
            except Exception as e:
                logger.warning(f"Error closing browser context: {e}")

        browser = self._browser_instances.pop(session_id, None)
        if browser:
            try:
                await browser.close()
            except Exception as e:
                logger.warning(f"Error closing browser: {e}")

        self.session_manager.close_session(session_id)
