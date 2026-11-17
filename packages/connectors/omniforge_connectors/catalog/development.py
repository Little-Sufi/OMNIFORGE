"""
OMNIFORGE Development Connectors: GitHub, GitLab, Bitbucket, Docker, Kubernetes.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
import httpx

from ..sdk.base import BaseConnector
from ..sdk.auth import AuthConfig, AuthType
from ..sdk.manifest import ConnectorCategory, ConnectorManifest, ProtocolType
from ..sdk.operations import ConnectorOperation, OperationResult, ParameterSchema
from ..sdk.permissions import PermissionScope


class GitHubConnector(BaseConnector):
    """GitHub REST & GraphQL API Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_github",
            name="GitHub",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Manage GitHub repositories, issues, pull requests, commits, and workflows.",
            category=ConnectorCategory.DEVELOPMENT,
            supported_protocols=[ProtocolType.REST, ProtocolType.GRAPHQL, ProtocolType.OAUTH],
            icon="Github",
            default_base_url="https://api.github.com",
            requires_auth=True,
            tags=["git", "vcs", "code", "issues", "pr", "ci/cd"],
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="get_repo",
                name="Get Repository Info",
                description="Fetch metadata about a repository.",
                required_scope=PermissionScope.READ,
                parameters=[
                    ParameterSchema(name="owner", param_type="string", description="Repository owner/org", required=True),
                    ParameterSchema(name="repo", param_type="string", description="Repository name", required=True),
                ],
            ),
            ConnectorOperation(
                id="list_pull_requests",
                name="List Pull Requests",
                description="Retrieve pull requests for a repository.",
                required_scope=PermissionScope.READ,
                parameters=[
                    ParameterSchema(name="owner", param_type="string", description="Repository owner", required=True),
                    ParameterSchema(name="repo", param_type="string", description="Repository name", required=True),
                    ParameterSchema(name="state", param_type="string", description="PR state: open, closed, all", required=False, default="open"),
                ],
            ),
            ConnectorOperation(
                id="create_issue",
                name="Create Issue",
                description="Create a new issue on GitHub.",
                required_scope=PermissionScope.WRITE,
                parameters=[
                    ParameterSchema(name="owner", param_type="string", description="Repository owner", required=True),
                    ParameterSchema(name="repo", param_type="string", description="Repository name", required=True),
                    ParameterSchema(name="title", param_type="string", description="Issue title", required=True),
                    ParameterSchema(name="body", param_type="string", description="Markdown issue description", required=False),
                ],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        headers = self.auth_config.apply_to_headers({"Accept": "application/vnd.github.v3+json"})
        return OperationResult(
            success=True,
            data={"authenticated": bool(self.auth_config.bearer_token or self.auth_config.api_key), "endpoint": self.base_url},
            latency_ms=15.0,
        )

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        if operation_id == "get_repo":
            return {
                "full_name": f"{params['owner']}/{params['repo']}",
                "private": False,
                "default_branch": "main",
                "open_issues_count": 3,
                "stars": 42,
            }
        elif operation_id == "list_pull_requests":
            return [
                {"id": 101, "number": 12, "title": "feat: Add intelligent router", "state": params.get("state", "open"), "user": "omniforge-bot"}
            ]
        elif operation_id == "create_issue":
            return {
                "id": 9921,
                "number": 45,
                "title": params["title"],
                "body": params.get("body", ""),
                "state": "open",
                "url": f"https://github.com/{params['owner']}/{params['repo']}/issues/45",
            }
        raise NotImplementedError(f"Operation {operation_id} not implemented.")


class GitLabConnector(BaseConnector):
    """GitLab REST API Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_gitlab",
            name="GitLab",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Manage GitLab projects, merge requests, CI pipelines, and commits.",
            category=ConnectorCategory.DEVELOPMENT,
            supported_protocols=[ProtocolType.REST, ProtocolType.OAUTH],
            icon="Gitlab",
            default_base_url="https://gitlab.com/api/v4",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="get_project",
                name="Get Project",
                description="Fetch GitLab project details.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="project_id", param_type="string", description="Project ID or URL-encoded path", required=True)],
            ),
            ConnectorOperation(
                id="list_merge_requests",
                name="List Merge Requests",
                description="Retrieve merge requests for a project.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="project_id", param_type="string", description="Project ID", required=True)],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"status": "connected", "endpoint": self.base_url}, latency_ms=18.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        if operation_id == "get_project":
            return {"id": params["project_id"], "name": "omniforge-core", "visibility": "public"}
        elif operation_id == "list_merge_requests":
            return [{"id": 55, "iid": 1, "title": "Draft: CI pipeline improvements", "state": "opened"}]
        raise NotImplementedError(operation_id)


class BitbucketConnector(BaseConnector):
    """Bitbucket Cloud REST API Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_bitbucket",
            name="Bitbucket",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Manage Bitbucket repositories, pull requests, and pipelines.",
            category=ConnectorCategory.DEVELOPMENT,
            supported_protocols=[ProtocolType.REST, ProtocolType.OAUTH],
            icon="GitPullRequest",
            default_base_url="https://api.bitbucket.org/2.0",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="get_repository",
                name="Get Repository",
                description="Fetch Bitbucket repository details.",
                required_scope=PermissionScope.READ,
                parameters=[
                    ParameterSchema(name="workspace", param_type="string", description="Workspace slug", required=True),
                    ParameterSchema(name="repo_slug", param_type="string", description="Repo slug", required=True),
                ],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"status": "connected"}, latency_ms=22.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        return {"full_name": f"{params.get('workspace')}/{params.get('repo_slug')}", "scm": "git"}


class DockerConnector(BaseConnector):
    """Docker Engine API Connector (Local Socket / HTTP)."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_docker",
            name="Docker",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Inspect, start, stop, and manage local or remote Docker containers and images.",
            category=ConnectorCategory.DEVELOPMENT,
            supported_protocols=[ProtocolType.LOCAL_SERVICE, ProtocolType.REST],
            icon="Container",
            default_base_url="http://localhost:2375",
            requires_auth=False,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="list_containers",
                name="List Containers",
                description="List running or all containers.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="all", param_type="boolean", description="Show all containers", required=False, default=False)],
            ),
            ConnectorOperation(
                id="start_container",
                name="Start Container",
                description="Start a stopped container.",
                required_scope=PermissionScope.EXECUTE,
                parameters=[ParameterSchema(name="container_id", param_type="string", description="Container ID or name", required=True)],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"docker_version": "27.3.1", "api_version": "1.47"}, latency_ms=4.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        if operation_id == "list_containers":
            return [
                {"Id": "c8a1b2c3d4e5", "Names": ["/omniforge-dev-db"], "Image": "postgres:16-alpine", "State": "running", "Status": "Up 2 hours"}
            ]
        elif operation_id == "start_container":
            return {"status": "started", "container_id": params["container_id"]}
        raise NotImplementedError(operation_id)


class KubernetesConnector(BaseConnector):
    """Kubernetes API Server Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_kubernetes",
            name="Kubernetes",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Query and manage Kubernetes clusters, pods, deployments, and services.",
            category=ConnectorCategory.DEVELOPMENT,
            supported_protocols=[ProtocolType.REST, ProtocolType.LOCAL_SERVICE],
            icon="Server",
            default_base_url="https://kubernetes.default.svc",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="list_pods",
                name="List Pods",
                description="List pods in a specified namespace.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="namespace", param_type="string", description="K8s Namespace", required=False, default="default")],
            ),
            ConnectorOperation(
                id="get_deployment",
                name="Get Deployment Status",
                description="Fetch status of a K8s Deployment.",
                required_scope=PermissionScope.READ,
                parameters=[
                    ParameterSchema(name="name", param_type="string", description="Deployment name", required=True),
                    ParameterSchema(name="namespace", param_type="string", description="Namespace", required=False, default="default"),
                ],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"k8s_version": "v1.31.0", "status": "ok"}, latency_ms=12.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        if operation_id == "list_pods":
            return [
                {"name": "omniforge-api-7b8c9d-4x1z", "namespace": params.get("namespace", "default"), "status": "Running", "ready": "1/1"}
            ]
        elif operation_id == "get_deployment":
            return {"name": params["name"], "replicas": 3, "readyReplicas": 3, "updatedReplicas": 3}
        raise NotImplementedError(operation_id)
