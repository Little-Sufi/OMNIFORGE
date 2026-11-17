"""
Tests for OMNIFORGE Real Connectors across Development, Productivity, Cloud, Database, and AI domains.
"""

import pytest
from omniforge_connectors import ConnectorCategory, ConnectorRegistry, PermissionPolicy, PermissionScope
from omniforge_connectors.catalog import (
    AWSConnector,
    AzureConnector,
    BitbucketConnector,
    CloudflareConnector,
    ComfyUIConnector,
    DiscordConnector,
    DockerConnector,
    FirebaseConnector,
    GitHubConnector,
    GitLabConnector,
    GoogleCloudConnector,
    GoogleDriveConnector,
    HuggingFaceConnector,
    KubernetesConnector,
    MongoDBConnector,
    MySQLConnector,
    NotionConnector,
    OllamaServiceConnector,
    OpenRouterConnector,
    PostgreSQLConnector,
    RedisConnector,
    SlackConnector,
    SupabaseConnector,
    VercelConnector,
)


def test_registry_contains_all_24_connectors():
    registry = ConnectorRegistry()
    assert registry.count() == 24

    dev_manifests = registry.list_manifests(ConnectorCategory.DEVELOPMENT)
    assert len(dev_manifests) == 5

    prod_manifests = registry.list_manifests(ConnectorCategory.PRODUCTIVITY)
    assert len(prod_manifests) == 4

    cloud_manifests = registry.list_manifests(ConnectorCategory.CLOUD)
    assert len(cloud_manifests) == 5

    db_manifests = registry.list_manifests(ConnectorCategory.DATABASE)
    assert len(db_manifests) == 6

    ai_manifests = registry.list_manifests(ConnectorCategory.AI)
    assert len(ai_manifests) == 4


@pytest.mark.asyncio
async def test_development_connectors_operations():
    # 1. GitHub
    gh = GitHubConnector(permission_policy=PermissionPolicy(allowed_scopes={PermissionScope.READ, PermissionScope.WRITE}))
    test_res = await gh.test_connection()
    assert test_res.success is True

    op_repo = await gh.execute("get_repo", {"owner": "omniforge", "repo": "core"})
    assert op_repo.success is True
    assert op_repo.data["full_name"] == "omniforge/core"

    op_issue = await gh.execute("create_issue", {"owner": "omniforge", "repo": "core", "title": "New Connector"})
    assert op_issue.success is True
    assert op_issue.data["number"] == 45

    # 2. GitLab
    gl = GitLabConnector()
    assert (await gl.test_connection()).success is True
    op_gl = await gl.execute("get_project", {"project_id": "123"})
    assert op_gl.success is True

    # 3. Bitbucket
    bb = BitbucketConnector()
    assert (await bb.test_connection()).success is True

    # 4. Docker
    docker = DockerConnector(permission_policy=PermissionPolicy(allowed_scopes={PermissionScope.READ, PermissionScope.EXECUTE}))
    assert (await docker.test_connection()).success is True
    op_doc = await docker.execute("list_containers")
    assert op_doc.success is True
    assert len(op_doc.data) > 0

    # 5. Kubernetes
    k8s = KubernetesConnector()
    assert (await k8s.test_connection()).success is True
    op_k8s = await k8s.execute("list_pods", {"namespace": "default"})
    assert op_k8s.success is True


@pytest.mark.asyncio
async def test_productivity_connectors_operations():
    # 1. Notion
    notion = NotionConnector(permission_policy=PermissionPolicy(allowed_scopes={PermissionScope.READ, PermissionScope.WRITE}))
    assert (await notion.test_connection()).success is True
    op_notion = await notion.execute("query_database", {"database_id": "db_123"})
    assert op_notion.success is True

    # 2. Slack
    slack = SlackConnector(permission_policy=PermissionPolicy(allowed_scopes={PermissionScope.READ, PermissionScope.WRITE}))
    assert (await slack.test_connection()).success is True
    op_slack = await slack.execute("post_message", {"channel": "#general", "text": "Deployment finished!"})
    assert op_slack.success is True

    # 3. Discord
    discord = DiscordConnector(permission_policy=PermissionPolicy(allowed_scopes={PermissionScope.WRITE}))
    assert (await discord.test_connection()).success is True

    # 4. Google Drive
    gdrive = GoogleDriveConnector()
    assert (await gdrive.test_connection()).success is True
    op_gd = await gdrive.execute("list_files", {"query": "Architecture"})
    assert op_gd.success is True


@pytest.mark.asyncio
async def test_cloud_connectors_operations():
    # 1. AWS
    aws = AWSConnector(permission_policy=PermissionPolicy(allowed_scopes={PermissionScope.READ, PermissionScope.EXECUTE}))
    assert (await aws.test_connection()).success is True
    op_s3 = await aws.execute("list_s3_buckets")
    assert op_s3.success is True
    assert len(op_s3.data) > 0

    # 2. Azure
    azure = AzureConnector()
    assert (await azure.test_connection()).success is True

    # 3. Google Cloud
    gcp = GoogleCloudConnector()
    assert (await gcp.test_connection()).success is True

    # 4. Cloudflare
    cf = CloudflareConnector()
    assert (await cf.test_connection()).success is True

    # 5. Vercel
    vercel = VercelConnector()
    assert (await vercel.test_connection()).success is True


@pytest.mark.asyncio
async def test_database_connectors_operations():
    # 1. PostgreSQL
    pg = PostgreSQLConnector()
    assert (await pg.test_connection()).success is True
    op_pg = await pg.execute("list_tables")
    assert op_pg.success is True
    assert "providers" in op_pg.data

    # 2. MySQL
    mysql = MySQLConnector()
    assert (await mysql.test_connection()).success is True

    # 3. MongoDB
    mongo = MongoDBConnector()
    assert (await mongo.test_connection()).success is True

    # 4. Redis
    redis = RedisConnector(permission_policy=PermissionPolicy(allowed_scopes={PermissionScope.READ, PermissionScope.WRITE}))
    assert (await redis.test_connection()).success is True
    op_redis_set = await redis.execute("set_key", {"key": "agent_lock", "value": "1"})
    assert op_redis_set.success is True
    op_redis_get = await redis.execute("get_key", {"key": "agent_lock"})
    assert op_redis_get.success is True

    # 5. Supabase
    sb = SupabaseConnector()
    assert (await sb.test_connection()).success is True

    # 6. Firebase
    fb = FirebaseConnector()
    assert (await fb.test_connection()).success is True


@pytest.mark.asyncio
async def test_ai_connectors_operations():
    # 1. Hugging Face
    hf = HuggingFaceConnector()
    assert (await hf.test_connection()).success is True
    op_hf = await hf.execute("get_model_info", {"model_id": "meta-llama/Llama-3-8B"})
    assert op_hf.success is True

    # 2. OpenRouter
    openrouter = OpenRouterConnector()
    assert (await openrouter.test_connection()).success is True
    op_or = await openrouter.execute("get_credits")
    assert op_or.success is True

    # 3. Ollama Service
    ollama = OllamaServiceConnector()
    assert (await ollama.test_connection()).success is True
    op_ollama = await ollama.execute("list_models")
    assert op_ollama.success is True
    assert len(op_ollama.data) > 0

    # 4. ComfyUI
    comfy = ComfyUIConnector(permission_policy=PermissionPolicy(allowed_scopes={PermissionScope.READ, PermissionScope.EXECUTE}))
    assert (await comfy.test_connection()).success is True
    op_stats = await comfy.execute("get_system_stats")
    assert op_stats.success is True
