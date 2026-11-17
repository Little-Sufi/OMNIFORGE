"""
Unit tests for browser sessions, profiles, and telemetry recording.
"""

from omniforge_engine.browser import (
    BrowserActionType,
    BrowserProfile,
    BrowserSessionManager,
)


def test_session_manager_profiles():
    mgr = BrowserSessionManager()
    profiles = mgr.list_profiles()
    assert len(profiles) >= 4

    p_ids = {p.profile_id for p in profiles}
    assert "default" in p_ids
    assert "research" in p_ids
    assert "mobile" in p_ids
    assert "headed-debug" in p_ids

    custom = BrowserProfile(profile_id="custom-testing", name="Custom Profile", viewport_width=1024, viewport_height=768)
    mgr.register_profile(custom)
    assert mgr.get_profile("custom-testing") is not None


def test_session_telemetry_recording():
    mgr = BrowserSessionManager()
    session = mgr.create_session("sess-telemetry-1", profile_id="research")

    assert session.session_id == "sess-telemetry-1"
    assert session.profile.profile_id == "research"
    assert session.is_active is True

    # Record action
    log = session.log_action(
        action_type=BrowserActionType.NAVIGATE,
        target="https://docs.python.org",
        outcome="success",
        duration_ms=120.5,
    )
    assert len(session.action_logs) == 1
    assert log.action_type == BrowserActionType.NAVIGATE

    # Record console messages
    session.record_console("log", "Page loaded successfully")
    session.record_console("error", "Uncaught TypeError: Cannot read property of undefined")
    session.record_console("warn", "Deprecated API invoked")

    assert len(session.console_messages) == 3
    errors = session.get_console_errors()
    assert len(errors) == 1
    assert "Uncaught TypeError" in errors[0].text

    # Record network requests
    session.record_network("https://example.com/api/data", "GET", 200)
    session.record_network("https://example.com/api/fail", "POST", 500)
    session.record_network("https://example.com/api/broken", "GET", 0, failure_reason="ERR_CONNECTION_REFUSED")

    assert len(session.network_logs) == 3
    net_errors = session.get_network_errors()
    assert len(net_errors) == 2

    # Close session
    closed = mgr.close_session("sess-telemetry-1")
    assert closed is True
    assert session.is_active is False
    assert mgr.get_session("sess-telemetry-1") is None
