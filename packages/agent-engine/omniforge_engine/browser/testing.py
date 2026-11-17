"""
Automated Web Application Testing Engine using Playwright.
Executes test cases, checks assertions, tracks console & network errors,
and captures visual regression evidence.
"""

from __future__ import annotations

import logging
import time
from typing import Any, List, Optional

from .driver import PlaywrightDriver
from .session import BrowserSessionManager
from .types import AssertionType, FormAction, TestAssertion, TestRunResult

logger = logging.getLogger("omniforge.browser.testing")


class WebApplicationTester:
    """
    Executes automated end-to-end tests against local or remote web applications.
    Never claims tests passed without real evaluation.
    """

    def __init__(self, driver: PlaywrightDriver, session_manager: BrowserSessionManager):
        self.driver = driver
        self.session_manager = session_manager

    async def run_test(
        self,
        session_id: str,
        test_name: str,
        target_url: str,
        actions: Optional[List[FormAction]] = None,
        assertions: Optional[List[TestAssertion]] = None,
        screenshot_dir: Optional[str] = None,
    ) -> TestRunResult:
        """
        Executes a complete test scenario:
        1. Navigates to target URL.
        2. Executes sequential user form interactions.
        3. Evaluates all DOM and state assertions.
        4. Inspects console and network failures.
        5. Captures screenshot on failure or completion.
        """
        t0 = time.time()
        logs: List[str] = []
        logs.append(f"Starting test '{test_name}' on {target_url}")

        # 1. Navigation
        nav_result = await self.driver.navigate(session_id, target_url)
        if not nav_result.success:
            logs.append(f"Navigation failed: {nav_result.error}")
            return TestRunResult(
                test_name=test_name,
                target_url=target_url,
                assertions_total=len(assertions or []),
                assertions_passed=0,
                assertions_failed=len(assertions or []) or 1,
                duration_ms=(time.time() - t0) * 1000,
                passed=False,
                logs=logs,
            )

        logs.append(f"Navigated successfully: HTTP {nav_result.status_code}, Title: '{nav_result.title}'")

        # 2. Sequential form interactions
        for idx, act in enumerate(actions or []):
            try:
                logs.append(f"Action {idx+1}: {act.action_type} on '{act.selector}'")
                await self.driver.interact_form(session_id, act)
            except Exception as e:
                logs.append(f"Action {idx+1} failed: {e}")
                screenshot_path = None
                if screenshot_dir:
                    screenshot_path = f"{screenshot_dir}/{test_name}_action_failure.png"
                    await self.driver.take_screenshot(session_id, screenshot_path)

                return TestRunResult(
                    test_name=test_name,
                    target_url=target_url,
                    assertions_total=len(assertions or []),
                    assertions_passed=0,
                    assertions_failed=len(assertions or []) or 1,
                    duration_ms=(time.time() - t0) * 1000,
                    passed=False,
                    screenshot_path=screenshot_path,
                    logs=logs,
                )

        # 3. Evaluate Assertions
        eval_assertions: List[TestAssertion] = []
        passed_count = 0
        failed_count = 0
        page = self.driver._get_active_page(session_id)

        for ast in (assertions or []):
            ast_t0 = time.time()
            try:
                passed, actual_val, err_msg = await self._evaluate_assertion(page, ast, nav_result)
                ast.passed = passed
                ast.actual_value = actual_val
                ast.error_message = err_msg
                ast.duration_ms = (time.time() - ast_t0) * 1000

                if passed:
                    passed_count += 1
                    logs.append(f"Assertion PASSED: {ast.assertion_type.value} on '{ast.selector}'")
                else:
                    failed_count += 1
                    logs.append(f"Assertion FAILED: {ast.assertion_type.value} on '{ast.selector}': {err_msg}")
            except Exception as ex:
                ast.passed = False
                ast.error_message = str(ex)
                ast.duration_ms = (time.time() - ast_t0) * 1000
                failed_count += 1
                logs.append(f"Assertion ERROR on '{ast.selector}': {ex}")

            eval_assertions.append(ast)

        # 4. Check console & network errors
        session = self.session_manager.get_session(session_id)
        console_errs = len(session.get_console_errors()) if session else 0
        network_errs = len(session.get_network_errors()) if session else 0

        # 5. Capture final or failure screenshot
        test_passed = (failed_count == 0) and (nav_result.success)
        screenshot_path = None
        if screenshot_dir:
            suffix = "success" if test_passed else "failure"
            screenshot_path = f"{screenshot_dir}/{test_name}_{suffix}.png"
            try:
                await self.driver.take_screenshot(session_id, screenshot_path)
            except Exception as e:
                logs.append(f"Screenshot capture notice: {e}")

        logs.append(f"Completed test '{test_name}': {passed_count} passed, {failed_count} failed in {(time.time() - t0)*1000:.1f}ms")

        return TestRunResult(
            test_name=test_name,
            target_url=target_url,
            assertions_total=len(eval_assertions),
            assertions_passed=passed_count,
            assertions_failed=failed_count,
            duration_ms=(time.time() - t0) * 1000,
            passed=test_passed,
            assertions=eval_assertions,
            console_errors_count=console_errs,
            network_errors_count=network_errs,
            screenshot_path=screenshot_path,
            logs=logs,
        )

    async def _evaluate_assertion(self, page: Any, ast: TestAssertion, nav_result: Any) -> tuple[bool, Any, Optional[str]]:
        """Evaluates an individual assertion."""
        atype = ast.assertion_type

        if atype == AssertionType.STATUS_CODE_EQUALS:
            actual = nav_result.status_code
            passed = (actual == int(ast.expected_value))
            err = None if passed else f"Expected status {ast.expected_value}, got {actual}"
            return passed, actual, err

        if atype == AssertionType.EXISTS:
            count = await page.locator(ast.selector).count()
            actual = count > 0
            passed = (actual == bool(ast.expected_value))
            err = None if passed else f"Selector '{ast.selector}' existence expected {ast.expected_value}, got {actual}"
            return passed, actual, err

        if atype == AssertionType.VISIBLE:
            loc = page.locator(ast.selector).first
            actual = await loc.is_visible() if await loc.count() > 0 else False
            passed = (actual == bool(ast.expected_value))
            err = None if passed else f"Selector '{ast.selector}' visibility expected {ast.expected_value}, got {actual}"
            return passed, actual, err

        if atype == AssertionType.TEXT_CONTAINS:
            loc = page.locator(ast.selector).first
            if await loc.count() == 0:
                return False, None, f"Selector '{ast.selector}' not found on page"
            text = (await loc.inner_text()).strip()
            expected = str(ast.expected_value)
            passed = expected in text
            err = None if passed else f"Expected text containing '{expected}', got '{text}'"
            return passed, text, err

        if atype == AssertionType.ATTRIBUTE_EQUALS:
            attr_name = ast.selector.split("@")[-1] if "@" in ast.selector else "value"
            clean_sel = ast.selector.split("@")[0] if "@" in ast.selector else ast.selector
            loc = page.locator(clean_sel).first
            if await loc.count() == 0:
                return False, None, f"Selector '{clean_sel}' not found"
            val = await loc.get_attribute(attr_name)
            passed = (val == str(ast.expected_value))
            err = None if passed else f"Attribute '{attr_name}' expected '{ast.expected_value}', got '{val}'"
            return passed, val, err

        if atype == AssertionType.VALUE_EQUALS:
            loc = page.locator(ast.selector).first
            if await loc.count() == 0:
                return False, None, f"Selector '{ast.selector}' not found"
            val = await loc.input_value()
            passed = (val == str(ast.expected_value))
            err = None if passed else f"Value expected '{ast.expected_value}', got '{val}'"
            return passed, val, err

        if atype == AssertionType.COUNT_EQUALS:
            actual = await page.locator(ast.selector).count()
            passed = (actual == int(ast.expected_value))
            err = None if passed else f"Count for '{ast.selector}' expected {ast.expected_value}, got {actual}"
            return passed, actual, err

        return False, None, f"Unknown assertion type: {atype}"
