"""TASK-25: email disamarkan sebelum dikirim ke LLM Gateway."""

from __future__ import annotations

import pytest

from mcp_marketing.core.config import get_settings
from mcp_marketing.services.llm.gateway_client import GatewayClient
from mcp_marketing.services.llm.privacy import mask_messages, mask_text
from tests.fakes import FakeGateway, completion, ok

CHAT = "/chat/completions"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("hubungi budi.santoso@acme.co.id ya", "hubungi [email]@acme.co.id ya"),
        ("A+tag@mail.example.com, b_c@x.io", "[email]@mail.example.com, [email]@x.io"),
        ("<user@example.com>", "<[email]@example.com>"),
        ("bukan email: @handle, a@b, 2@3.4", "bukan email: @handle, a@b, 2@3.4"),
    ],
)
def test_mask_text(text: str, expected: str) -> None:
    assert mask_text(text) == expected


def test_mask_messages_covers_parts_and_tool_args_without_mutation() -> None:
    messages = [
        {"role": "system", "content": "admin@corp.com"},
        {"role": "user", "content": [{"type": "text", "text": "x@y.com"}, {"type": "image"}]},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {"id": "1", "function": {"name": "kb_search", "arguments": '{"q": "z@w.org"}'}}
            ],
        },
    ]
    masked = mask_messages(messages)
    assert masked[0]["content"] == "[email]@corp.com"
    assert masked[1]["content"][0]["text"] == "[email]@y.com"
    assert masked[1]["content"][1] == {"type": "image"}
    assert masked[2]["tool_calls"][0]["function"]["arguments"] == '{"q": "[email]@w.org"}'
    assert messages[0]["content"] == "admin@corp.com"


async def test_gateway_request_body_has_no_raw_email() -> None:
    gw = FakeGateway()
    gw.on(CHAT, ok(completion()))

    async def no_sleep(_s: float) -> None:
        return None

    client = GatewayClient(get_settings(), http_client=gw.client(), sleep=no_sleep)
    await client.chat("summarize_short", [{"role": "user", "content": "kirim ke ani@toko.id"}])
    body = gw.bodies(CHAT)[0]
    assert "ani@toko.id" not in str(body)
    assert body["messages"][-1]["content"].endswith("[email]@toko.id")
