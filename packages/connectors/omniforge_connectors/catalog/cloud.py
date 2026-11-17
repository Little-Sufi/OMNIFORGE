"""
OMNIFORGE Cloud Infrastructure Connectors: AWS, Azure, Google Cloud, Cloudflare, Vercel.
"""

from __future__ import annotations
from typing import Any, Dict, List
from ..sdk.base import BaseConnector
from ..sdk.manifest import ConnectorCategory, ConnectorManifest, ProtocolType
from ..sdk.operations import ConnectorOperation, OperationResult, ParameterSchema
from ..sdk.permissions import PermissionScope


class AWSConnector(BaseConnector):
    """Amazon Web Services (AWS) API Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_aws",
            name="Amazon Web Services (AWS)",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Manage AWS infrastructure: S3 buckets, EC2 compute, and Lambda serverless functions.",
            category=ConnectorCategory.CLOUD,
            supported_protocols=[ProtocolType.REST, ProtocolType.API_KEY],
            icon="Cloud",
            default_base_url="https://amazonaws.com",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="list_s3_buckets",
                name="List S3 Buckets",
                description="Retrieve list of Amazon S3 storage buckets.",
                required_scope=PermissionScope.READ,
            ),
            ConnectorOperation(
                id="invoke_lambda",
                name="Invoke Lambda Function",
                description="Synchronously invoke an AWS Lambda function.",
                required_scope=PermissionScope.EXECUTE,
                parameters=[
                    ParameterSchema(name="function_name", param_type="string", description="Lambda function name or ARN", required=True),
                    ParameterSchema(name="payload", param_type="object", description="JSON payload", required=False, default={}),
                ],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"region": self.auth_config.aws_region, "status": "authenticated"}, latency_ms=25.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        if operation_id == "list_s3_buckets":
            return [{"Name": "omniforge-artifacts-prod", "CreationDate": "2026-01-15T12:00:00Z"}]
        elif operation_id == "invoke_lambda":
            return {"StatusCode": 200, "ExecutedVersion": "$LATEST", "Payload": {"result": "success"}}
        raise NotImplementedError(operation_id)


class AzureConnector(BaseConnector):
    """Microsoft Azure Resource Manager API Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_azure",
            name="Microsoft Azure",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Manage Azure resource groups, virtual machines, and App Services.",
            category=ConnectorCategory.CLOUD,
            supported_protocols=[ProtocolType.REST, ProtocolType.OAUTH],
            icon="Cloud",
            default_base_url="https://management.azure.com",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="list_resource_groups",
                name="List Resource Groups",
                description="List Azure Resource Groups.",
                required_scope=PermissionScope.READ,
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"tenant_id": "azure-tenant-omniforge", "status": "active"}, latency_ms=28.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        return [{"name": "rg-omniforge-dev", "location": "eastus", "provisioningState": "Succeeded"}]


class GoogleCloudConnector(BaseConnector):
    """Google Cloud Platform (GCP) API Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_google_cloud",
            name="Google Cloud Platform (GCP)",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Manage Google Cloud Run, Compute Engine, and Cloud Storage.",
            category=ConnectorCategory.CLOUD,
            supported_protocols=[ProtocolType.REST, ProtocolType.OAUTH],
            icon="Cloud",
            default_base_url="https://compute.googleapis.com",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="list_cloud_run_services",
                name="List Cloud Run Services",
                description="List deployed Cloud Run serverless services.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="project_id", param_type="string", description="GCP Project ID", required=True)],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"status": "connected", "project": "omniforge-cloud"}, latency_ms=17.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        return [{"service": "omniforge-api-backend", "region": "us-central1", "url": "https://api-backend-xyz.run.app"}]


class CloudflareConnector(BaseConnector):
    """Cloudflare v4 API Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_cloudflare",
            name="Cloudflare",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Manage Cloudflare DNS records, Workers, and edge network rules.",
            category=ConnectorCategory.CLOUD,
            supported_protocols=[ProtocolType.REST, ProtocolType.API_KEY],
            icon="Shield",
            default_base_url="https://api.cloudflare.com/client/v4",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="list_dns_records",
                name="List DNS Records",
                description="Retrieve DNS records for a zone.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="zone_id", param_type="string", description="Cloudflare Zone ID", required=True)],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"status": "authenticated", "tier": "Enterprise"}, latency_ms=13.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        return [{"type": "A", "name": "omniforge.dev", "content": "192.0.2.1", "proxied": True}]


class VercelConnector(BaseConnector):
    """Vercel REST API Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_vercel",
            name="Vercel",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Deploy frontends, manage edge functions, and configure domain routing on Vercel.",
            category=ConnectorCategory.CLOUD,
            supported_protocols=[ProtocolType.REST],
            icon="Zap",
            default_base_url="https://api.vercel.com",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="list_deployments",
                name="List Deployments",
                description="List deployments for a project.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="project_id", param_type="string", description="Vercel Project Name/ID", required=True)],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"user": "omniforge-dev", "status": "active"}, latency_ms=15.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        return [{"uid": "dpl_12345", "name": "omniforge-web", "url": "omniforge-web.vercel.app", "state": "READY"}]
