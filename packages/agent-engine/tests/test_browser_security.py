"""
Unit tests for browser security policies, SSRF mitigation, and domain gating.
"""

import pytest
from omniforge_engine.browser import BrowserSecurityPolicy, BrowserSecurityViolation


def test_ssrf_blocked_metadata_ips():
    policy = BrowserSecurityPolicy(allow_localhost=True, strict_ssrf=True)

    # Cloud metadata IP (AWS/GCP/Azure)
    with pytest.raises(BrowserSecurityViolation, match="SSRF Protection"):
        policy.validate_url("http://169.254.169.254/latest/meta-data/")

    # Alibaba metadata IP
    with pytest.raises(BrowserSecurityViolation, match="SSRF Protection"):
        policy.validate_url("http://100.100.100.200/latest/meta-data/")

    # Disallowed scheme
    with pytest.raises(BrowserSecurityViolation, match="disallowed URL scheme"):
        policy.validate_url("gopher://evil.com")


def test_domain_whitelist_and_blacklist():
    policy = BrowserSecurityPolicy(
        allowed_domains=["docs.python.org", "github.com", "localhost"],
        blocked_domains=["malicious-site.com"],
        allow_localhost=True,
    )

    # Valid allowed URLs
    policy.validate_url("https://docs.python.org/3/library/asyncio.html")
    policy.validate_url("https://github.com/omniforge/omniforge")
    policy.validate_url("http://localhost:3000")

    # Blacklisted domain
    with pytest.raises(BrowserSecurityViolation, match="explicitly blocked"):
        policy.validate_url("https://malicious-site.com/exploit")

    # Domain not in whitelist
    with pytest.raises(BrowserSecurityViolation, match="not in the allowed domains list"):
        policy.validate_url("https://untrusted-external-site.org")


def test_sensitive_form_detection():
    policy = BrowserSecurityPolicy(block_sensitive_forms=True)

    # Normal form interactions
    policy.validate_form_action("#search-input", "type")
    policy.validate_form_action("button.submit-search", "click")

    # Sensitive form interactions blocked
    with pytest.raises(BrowserSecurityViolation, match="Sensitive field interaction blocked"):
        policy.validate_form_action("input[name='password']", "type")

    with pytest.raises(BrowserSecurityViolation, match="Sensitive field interaction blocked"):
        policy.validate_form_action("#credit-card-number", "type")

    with pytest.raises(BrowserSecurityViolation, match="Sensitive field interaction blocked"):
        policy.validate_form_action("button#delete-account", "click")
