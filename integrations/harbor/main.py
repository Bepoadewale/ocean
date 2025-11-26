import json
from pathlib import Path
from typing import cast, Any
from port_ocean.context.event import event
from port_ocean.context.ocean import ocean
from port_ocean.core.ocean_types import ASYNC_GENERATOR_RESYNC_TYPE
from loguru import logger

# Fix for PosixPath JSON serialization error
original_json_dumps = json.dumps

def patched_json_dumps(obj: Any, **kwargs) -> str:
    def json_serializer(o):
        if isinstance(o, Path):
            return str(o)
        raise TypeError(f"Object of type {type(o)} is not JSON serializable")
    
    if 'default' not in kwargs:
        kwargs['default'] = json_serializer
    return original_json_dumps(obj, **kwargs)

json.dumps = patched_json_dumps

from harbor.clients.client_factory import HarborClientFactory
from harbor.core.exporters import ProjectExporter, UserExporter, RepositoryExporter, ArtifactExporter
from harbor.core.options import ListProjectOptions, ListUserOptions, ListRepositoryOptions, ListArtifactOptions
from harbor.helpers.utils import ObjectKind
from harbor.webhook_processors import ArtifactWebhookProcessor, RepositoryWebhookProcessor, ProjectWebhookProcessor
from harbor.webhook_processors.webhook_client import HarborWebhookClient
from integration import HarborProjectConfig, HarborUserConfig, HarborRepositoryConfig, HarborArtifactConfig


@ocean.on_start()
async def on_start() -> None:
    logger.info("Starting Harbor integration")
    if ocean.event_listener_type == "ONCE":
        logger.info("Skipping webhook setup for ONCE mode")
        return
    
    base_url = ocean.app.base_url
    if not base_url:
        return
    
    config = ocean.integration_config
    webhook_client = HarborWebhookClient(
        harbor_url=config["harbor_url"],
        username=config["harbor_username"],
        password=config["harbor_password"]
    )
    await webhook_client.ensure_webhook_exists(base_url)


@ocean.on_resync(ObjectKind.PROJECT)
async def resync_projects(kind: str) -> ASYNC_GENERATOR_RESYNC_TYPE:
    logger.info(f"Starting resync for kind: {kind}")
    client = HarborClientFactory.get_client()
    exporter = ProjectExporter(client)
    
    config = cast(HarborProjectConfig, event.resource_config)
    options: ListProjectOptions = {
        "visibility": config.selector.visibility,
        "name_prefix": config.selector.name_prefix,
        "name_regex": config.selector.name_regex,
        "owner": config.selector.owner,
    }
    async for batch in exporter.get_paginated_resources(options):
        yield batch


@ocean.on_resync(ObjectKind.USER)
async def resync_users(kind: str) -> ASYNC_GENERATOR_RESYNC_TYPE:
    logger.info(f"Starting resync for kind: {kind}")
    client = HarborClientFactory.get_client()
    exporter = UserExporter(client)
    
    config = cast(HarborUserConfig, event.resource_config)
    options: ListUserOptions = {
        "admin_only": config.selector.admin_only,
        "email_domain": config.selector.email_domain,
    }
    async for batch in exporter.get_paginated_resources(options):
        yield batch


@ocean.on_resync(ObjectKind.REPOSITORY)
async def resync_repositories(kind: str) -> ASYNC_GENERATOR_RESYNC_TYPE:
    logger.info(f"Starting resync for kind: {kind}")
    client = HarborClientFactory.get_client()
    exporter = RepositoryExporter(client)
    
    config = cast(HarborRepositoryConfig, event.resource_config)
    options: ListRepositoryOptions = {
        "project_name": config.selector.project_name,
        "name_contains": config.selector.name_contains,
        "name_starts_with": config.selector.name_starts_with,
        "min_artifact_count": config.selector.min_artifact_count,
        "min_pull_count": config.selector.min_pull_count,
    }
    async for batch in exporter.get_paginated_resources(options):
        yield batch


@ocean.on_resync(ObjectKind.ARTIFACT)
async def resync_artifacts(kind: str) -> ASYNC_GENERATOR_RESYNC_TYPE:
    logger.info(f"Starting resync for kind: {kind}")
    client = HarborClientFactory.get_client()
    exporter = ArtifactExporter(client)
    
    config = cast(HarborArtifactConfig, event.resource_config)
    options: ListArtifactOptions = {
        "project_name": config.selector.project_name,
        "repository_name": config.selector.repository_name,
        "tag_pattern": config.selector.tag_pattern,
        "created_since": config.selector.created_since,
        "media_type": config.selector.media_type,
        "with_scan_results": config.selector.with_scan_results,
        "min_severity": config.selector.min_severity,
        "max_size_mb": config.selector.max_size_mb,
    }
    async for batch in exporter.get_paginated_resources(options):
        yield batch


# Webhook processors registration
ocean.add_webhook_processor("/webhook", ArtifactWebhookProcessor)
ocean.add_webhook_processor("/webhook", RepositoryWebhookProcessor)
ocean.add_webhook_processor("/webhook", ProjectWebhookProcessor)