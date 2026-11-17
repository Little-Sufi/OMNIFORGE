"""
Tests for OMNIFORGE Universal Connector SDK: Manifests, Auth, Operations, Permissions, and BaseConnector.
"""

import pytest
from omniforge_connectors import (
    AuthConfig,
    AuthType,
    BaseConnector,
    ConnectorCategory,
    ConnectorManifest,
    ConnectorOperation,
    OperationNotFoundError,
    OperationResult,
    ParameterSchema,
    PermissionDeniedError,
    PermissionPolicy,
    PermissionScope,
    ProtocolType,
)


class MockEchoConnector(BaseConnector):
    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="mock_echo",
            name="Mock Echo",
            version="1.0.0",
            author="OMNIFORGE Test",
            description="Mock connector for unit testing SDK primitives.",
            category=ConnectorCategory.CUSTOM,
            supported_protocols=[ProtocolType.REST],
            icon="Radio",
        )

    def list_operations(self):
        return [
            ConnectorOperation(
                id="echo_read",
                name="Echo Read",
                description="Read operation",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="msg", param_type="string", description="Message to echo")],
            ),
            ConnectorOperation(
                id="echo_write",
                name="Echo Write",
                description="Write operation",
                required_scope=PermissionScope.WRITE,
                parameters=[ParameterSchema(name="data", param_type="string", description="Data to write")],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"ping": "pong"}, latency_ms=1.5)

    async def _execute_operation_impl(self, operation_id: str, params: dict):
        if operation_id == "echo_read":
            return {"echo": params.get("msg", "empty")}
        elif operation_id == "echo_write":
            return {"written": params.get("data", "")}
        raise NotImplementedError(operation_id)


def test_manifest_serialization():
    conn = MockEchoConnector()
    m = conn.manifest
    d = m.to_dict()
    assert d["id"] == "mock_echo"
    assert d["category"] == "custom"
    assert "rest" in d["supported_protocols"]
    assert len(conn.list_operations()) == 2


def test_auth_headers_application():
    # Bearer Token
    a_bearer = AuthConfig(auth_type=AuthType.BEARER_TOKEN, bearer_token="secret_token_123")
    h1 = a_bearer.apply_to_headers({"Content-Type": "application/json"})
    assert h1["Authorization"] == "Bearer secret_token_123"
    assert h1["Content-Type"] == "application/json"

    # API Key
    a_api = AuthConfig(auth_type=AuthType.API_KEY, api_key="ak_live_999", api_key_header_name="X-Custom-Key")
    h2 = a_api.apply_to_headers()
    assert h2["X-Custom-Key"] == "ak_live_999"

    # Basic Auth
    a_basic = AuthConfig(auth_type=AuthType.BASIC_AUTH, username="admin", password="password1")
    h3 = a_basic.apply_to_headers()
    assert h3["Authorization"].startswith("Basic ")


@pytest.mark.asyncio
async def test_permission_policy_enforcement():
    # Policy with ONLY Read access
    read_only_policy = PermissionPolicy(allowed_scopes={PermissionScope.READ})
    conn = MockEchoConnector(permission_policy=read_only_policy)

    # 1. Read succeeds
    res_read = await conn.execute("echo_read", {"msg": "hello OMNIFORGE"})
    assert res_read.success is True
    assert res_read.data["echo"] == "hello OMNIFORGE"
    assert res_read.latency_ms >= 0.0

    # 2. Write fails with PermissionDeniedError
    with pytest.raises(PermissionDeniedError):
        await conn.execute("echo_write", {"data": "danger"})

    # 3. Nonexistent operation raises OperationNotFoundError
    with pytest.raises(OperationNotFoundError):
        await conn.execute("non_existent_op")


def test_connector_documentation_generation():
    conn = MockEchoConnector()
    doc = conn.get_documentation()
    assert "# Mock Echo Connector" in doc
    assert "`echo_read`" in doc
    assert "`echo_write`" in doc
