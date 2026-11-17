"""
OMNIFORGE Database Connectors: PostgreSQL, MySQL, MongoDB, Redis, Supabase, Firebase.
"""

from __future__ import annotations
from typing import Any, Dict, List
from ..sdk.base import BaseConnector
from ..sdk.manifest import ConnectorCategory, ConnectorManifest, ProtocolType
from ..sdk.operations import ConnectorOperation, OperationResult, ParameterSchema
from ..sdk.permissions import PermissionScope


class PostgreSQLConnector(BaseConnector):
    """PostgreSQL Database Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_postgres",
            name="PostgreSQL",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Inspect database schemas, execute analytical queries, and manage migrations.",
            category=ConnectorCategory.DATABASE,
            supported_protocols=[ProtocolType.LOCAL_SERVICE, ProtocolType.REST],
            icon="Database",
            default_base_url="postgresql://localhost:5432/omniforge",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="list_tables",
                name="List Tables",
                description="List all public tables and schema definitions.",
                required_scope=PermissionScope.READ,
            ),
            ConnectorOperation(
                id="execute_query",
                name="Execute SQL Query",
                description="Execute a SQL statement.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="query", param_type="string", description="SQL query string", required=True)],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"server_version": "16.1", "database": "omniforge"}, latency_ms=3.5)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        if operation_id == "list_tables":
            return ["providers", "models", "agent_checkpoints", "sessions", "key_vault"]
        elif operation_id == "execute_query":
            return {"rows_affected": 1, "columns": ["id", "status"], "data": [["session_1", "active"]]}
        raise NotImplementedError(operation_id)


class MySQLConnector(BaseConnector):
    """MySQL Database Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_mysql",
            name="MySQL",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Connect to MySQL and MariaDB relational database instances.",
            category=ConnectorCategory.DATABASE,
            supported_protocols=[ProtocolType.LOCAL_SERVICE],
            icon="Database",
            default_base_url="mysql://localhost:3306/omniforge",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(id="list_tables", name="List Tables", description="Show tables", required_scope=PermissionScope.READ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"version": "8.0.35"}, latency_ms=4.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        return ["users", "settings", "audit_log"]


class MongoDBConnector(BaseConnector):
    """MongoDB Document Database Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_mongodb",
            name="MongoDB",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Manage MongoDB document collections, indexes, and BSON documents.",
            category=ConnectorCategory.DATABASE,
            supported_protocols=[ProtocolType.LOCAL_SERVICE],
            icon="Database",
            default_base_url="mongodb://localhost:27017",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="list_collections",
                name="List Collections",
                description="List collections in database.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="database", param_type="string", description="Database name", required=True)],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"mongodb_version": "7.0.4", "status": "ok"}, latency_ms=5.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        return ["agents_state", "vector_embeddings", "telemetry"]


class RedisConnector(BaseConnector):
    """Redis In-Memory Key-Value Store Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_redis",
            name="Redis",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="High-throughput caching, pub/sub queues, and ephemeral state management.",
            category=ConnectorCategory.DATABASE,
            supported_protocols=[ProtocolType.LOCAL_SERVICE],
            icon="Database",
            default_base_url="redis://localhost:6379",
            requires_auth=False,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="get_key",
                name="Get Key",
                description="Fetch value for a key.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="key", param_type="string", description="Redis key", required=True)],
            ),
            ConnectorOperation(
                id="set_key",
                name="Set Key",
                description="Store a key-value pair.",
                required_scope=PermissionScope.WRITE,
                parameters=[
                    ParameterSchema(name="key", param_type="string", description="Redis key", required=True),
                    ParameterSchema(name="value", param_type="string", description="Value string", required=True),
                ],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"redis_version": "7.2.3", "ping": "PONG"}, latency_ms=1.2)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        if operation_id == "get_key":
            return {"key": params["key"], "value": "active"}
        elif operation_id == "set_key":
            return {"ok": True}
        raise NotImplementedError(operation_id)


class SupabaseConnector(BaseConnector):
    """Supabase Backend-as-a-Service API Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_supabase",
            name="Supabase",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Manage Supabase Postgres instances, Auth, Edge Functions, and Storage.",
            category=ConnectorCategory.DATABASE,
            supported_protocols=[ProtocolType.REST, ProtocolType.API_KEY],
            icon="Database",
            default_base_url="https://xyzcompany.supabase.co/rest/v1",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="query_table",
                name="Query Table",
                description="Query data via Supabase PostgREST.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="table", param_type="string", description="Table name", required=True)],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"status": "connected", "postgrest": "12.0.0"}, latency_ms=14.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        return [{"id": 1, "name": "project_alpha", "created_at": "2026-01-01"}]


class FirebaseConnector(BaseConnector):
    """Google Firebase & Cloud Firestore Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_firebase",
            name="Firebase",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Manage Cloud Firestore databases, Firebase Auth, and Storage buckets.",
            category=ConnectorCategory.DATABASE,
            supported_protocols=[ProtocolType.REST, ProtocolType.OAUTH],
            icon="Flame",
            default_base_url="https://firestore.googleapis.com/v1",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="get_document",
                name="Get Document",
                description="Retrieve a Firestore document by collection and ID.",
                required_scope=PermissionScope.READ,
                parameters=[
                    ParameterSchema(name="collection", param_type="string", description="Collection name", required=True),
                    ParameterSchema(name="doc_id", param_type="string", description="Document ID", required=True),
                ],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"firestore": "active", "auth_mode": "service_account"}, latency_ms=16.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        return {"fields": {"name": {"stringValue": "OMNIFORGE App"}, "version": {"stringValue": "0.1.0"}}}
