from unittest.mock import AsyncMock, MagicMock

import pytest

from mcp_marketing.core.config import load_settings
from mcp_marketing.server.registry import get_tool
from mcp_marketing.server.visibility import tool_enabled
from mcp_marketing.services.llm.gateway_client import ChatResult
from mcp_marketing.tools import load_all
from mcp_marketing.tools.gateway import ChatIn, gateway_chat


def test_standalone_requires_explicit_gateway() -> None:
    load_all()
    spec = get_tool("gateway_chat")
    assert spec is not None
    assert not tool_enabled(spec, load_settings(standalone=True))
    assert tool_enabled(spec, load_settings(standalone=True, standalone_gateway=True))
    dashboard = get_tool("pm_cancel_agent_run")
    assert dashboard and not tool_enabled(dashboard, load_settings(standalone=True))


@pytest.mark.asyncio
async def test_gateway_chat_uses_selected_route_and_client_budget() -> None:
    ctx = MagicMock()
    gateway = ctx.services.llm
    gateway.chat = AsyncMock(return_value=ChatResult("ok", completion_tokens=2))
    result = await gateway_chat(ChatIn(model="custom-route", prompt="test"), ctx)
    assert result.text == "ok"
    assert gateway.chat.await_args.kwargs["route_override"] == "custom-route"
    assert gateway.chat.await_args.kwargs["budget"] is ctx.budget
    assert ctx.llm_tokens == 2
