"""MIG-02: mode standalone — discovery, penolakan, dan rute tanpa integrasi Dashboard/Gateway."""

from __future__ import annotations

import asyncio
import socket
from collections.abc import AsyncIterator

import httpx
import pytest_asyncio
import uvicorn

from mcp_marketing.server.app import build_asgi_app
from mcp_marketing.server.services import Services
from tests.integration.conftest import make_client, mcp_session

ALL_TOOLSETS = ["toolbox", "data", "job", "task", "db", "kb", "gateway"]


async def _serve(services: Services, **flags: bool) -> AsyncIterator[str]:
    services.settings = services.settings.model_copy(update={"standalone": True, **flags})
    app, _, _ = build_asgi_app(services)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    task = asyncio.create_task(server.serve())
    while not server.started:
        await asyncio.sleep(0.02)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    await task


@pytest_asyncio.fixture
async def standalone_url(services: Services) -> AsyncIterator[str]:
    async for url in _serve(services):
        yield url


@pytest_asyncio.fixture
async def standalone_gateway_url(services: Services) -> AsyncIterator[str]:
    async for url in _serve(services, standalone_gateway=True):
        yield url


async def test_discovery_hides_integrated_toolsets(services: Services, standalone_url: str) -> None:
    key, _ = await make_client(services, toolsets=ALL_TOOLSETS)
    async with mcp_session(standalone_url, key) as client:
        names = {t.name for t in (await client.list_tools()).tools}
    assert {"toolbox_list", "job_list", "data_get"} <= names
    assert not any(n.split("_")[0] in {"task", "db", "kb", "gateway", "pm"} for n in names)


async def test_integrated_tool_call_rejected(services: Services, standalone_url: str) -> None:
    key, _ = await make_client(services, toolsets=ALL_TOOLSETS)
    async with mcp_session(standalone_url, key) as client:
        result = await client.call_tool("task_list", {"project_id": "x"})
    assert result.is_error is True
    assert result.structured_content["code"] == "FORBIDDEN"


async def test_client_scope_still_enforced(services: Services, standalone_url: str) -> None:
    key, _ = await make_client(services, toolsets=["toolbox"])
    async with mcp_session(standalone_url, key) as client:
        names = {t.name for t in (await client.list_tools()).tools}
        result = await client.call_tool("job_list", {})
    assert not any(n.startswith("job_") for n in names)
    assert result.is_error is True
    assert result.structured_content["code"] == "FORBIDDEN"


async def test_dashboard_system_key_and_admin_routes_disabled(
    services: Services, standalone_url: str
) -> None:
    server_key = services.settings.dashboard.mcp_server_api_key.get_secret_value()
    async with httpx.AsyncClient() as http:
        r = await http.post(
            standalone_url + "/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
            headers={"Authorization": f"Bearer {server_key}"},
        )
        assert r.status_code == 401
        assert (await http.get(standalone_url + "/console")).status_code == 404
        ready = await http.get(standalone_url + "/health/ready")
        assert ready.status_code == 200 and ready.json()["db"] is True


async def test_gateway_tools_only_when_enabled_and_granted(
    services: Services, standalone_gateway_url: str
) -> None:
    granted, _ = await make_client(services, name="with-gateway", toolsets=["toolbox", "gateway"])
    plain, _ = await make_client(services, name="no-gateway", toolsets=["toolbox"])
    async with mcp_session(standalone_gateway_url, granted) as client:
        names = {t.name for t in (await client.list_tools()).tools}
    assert {"gateway_models", "gateway_chat"} <= names
    async with mcp_session(standalone_gateway_url, plain) as client:
        result = await client.call_tool("gateway_models", {})
    assert result.is_error is True
    assert result.structured_content["code"] == "FORBIDDEN"
