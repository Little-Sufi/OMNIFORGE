"""
End-to-end integration tests for Playwright browser automation, DOM inspection,
form interaction, visual screenshot capture, and web testing.
"""

import pytest
from omniforge_engine.browser import (
    AssertionType,
    BrowserService,
    FormAction,
    TestAssertion,
)

SAMPLE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>OMNIFORGE Test Workbench</title>
</head>
<body style="background: #121212; color: #fff;">
    <h1>OMNIFORGE Automation Suite</h1>
    <h2>Sub-heading Demo</h2>
    <div id="status-badge" class="badge">System Ready</div>
    <form id="demo-form">
        <label for="username">Username:</label>
        <input type="text" id="username" name="username" value="" />
        <button type="button" id="submit-btn" onclick="document.getElementById('status-badge').innerText = 'Processed: ' + document.getElementById('username').value">
            Submit
        </button>
    </form>
    <script>
        console.log("Interactive Workbench Initialized");
    </script>
</body>
</html>
"""


@pytest.mark.asyncio
async def test_playwright_e2e_automation(tmp_path):
    service = BrowserService()
    try:
        await service.initialize()
        session = await service.create_session("sess-e2e-1", profile_id="default")
        assert session is not None

        # 1. Navigate to data URL
        data_url = "data:text/html;charset=utf-8," + SAMPLE_HTML.replace("\n", "").replace("#", "%23")
        nav_res = await service.navigate("sess-e2e-1", data_url)
        assert nav_res.success is True
        assert "OMNIFORGE Test Workbench" in nav_res.title

        # 2. Inspect page
        inspection = await service.inspect_page("sess-e2e-1")
        assert inspection.title == "OMNIFORGE Test Workbench"
        assert inspection.elements_count > 5
        assert len(inspection.headings) >= 2
        assert inspection.headings[0]["text"] == "OMNIFORGE Automation Suite"
        assert inspection.forms_count == 1
        assert inspection.buttons_count == 1

        # 3. Form interaction: Type and Click
        await service.interact("sess-e2e-1", FormAction(action_type="type", selector="#username", value="OmniEngineer"))
        await service.interact("sess-e2e-1", FormAction(action_type="click", selector="#submit-btn"))

        # 4. Verify DOM update via script execution
        updated_text = await service.execute_script("sess-e2e-1", "() => document.getElementById('status-badge').innerText")
        assert updated_text == "Processed: OmniEngineer"

        # 5. Screenshot capture
        screenshot_file = str(tmp_path / "page_screenshot.png")
        img_bytes = await service.take_screenshot("sess-e2e-1", file_path=screenshot_file)
        assert len(img_bytes) > 500
        assert (tmp_path / "page_screenshot.png").exists()

        # 6. Multi-tab navigation
        tab2_idx = await service.new_tab("sess-e2e-1", "about:blank")
        assert tab2_idx == 1
        assert len(session.pages) == 2

        switched = await service.switch_tab("sess-e2e-1", 0)
        assert switched is True
        assert session.active_tab_index == 0

        closed = await service.close_tab("sess-e2e-1", 1)
        assert closed is True
        assert len(session.pages) == 1

        # 7. Automated Web Application Testing runner
        test_res = await service.run_test(
            session_id="sess-e2e-1",
            test_name="E2E Form Submission Flow",
            target_url=data_url,
            actions=[
                FormAction(action_type="type", selector="#username", value="VerifiedUser"),
                FormAction(action_type="click", selector="#submit-btn"),
            ],
            assertions=[
                TestAssertion(selector="h1", assertion_type=AssertionType.EXISTS, expected_value=True),
                TestAssertion(selector="#status-badge", assertion_type=AssertionType.VISIBLE, expected_value=True),
                TestAssertion(selector="#status-badge", assertion_type=AssertionType.TEXT_CONTAINS, expected_value="Processed: VerifiedUser"),
                TestAssertion(selector="#username", assertion_type=AssertionType.VALUE_EQUALS, expected_value="VerifiedUser"),
            ],
            screenshot_dir=str(tmp_path),
        )

        assert test_res.passed is True
        assert test_res.assertions_passed == 4
        assert test_res.assertions_failed == 0

    finally:
        await service.shutdown()
