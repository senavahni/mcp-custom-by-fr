"""Scoped access to the model routes supplied by llm-genai."""

from pydantic import BaseModel, Field

from mcp_marketing.core.errors import UpstreamError
from mcp_marketing.schemas.common import ToolInput
from mcp_marketing.server.registry import ToolContext, tool


class ModelsIn(ToolInput):
    pass


class ModelsOut(BaseModel):
    models: list[str]


@tool(
    name="gateway_models",
    toolset="gateway",
    summary="Daftar model dari LLM Gateway",
    description="List model IDs available to the configured Gateway credential.",
    input_model=ModelsIn,
    output_model=ModelsOut,
    standalone=True,
    requires_gateway=True,
)
async def gateway_models(inp: ModelsIn, ctx: ToolContext) -> ModelsOut:
    gateway = ctx.services.llm
    if gateway is None:
        raise UpstreamError("LLM Gateway tidak aktif")
    return ModelsOut(models=[model["id"] for model in await gateway.model_catalog()])


class ChatIn(ToolInput):
    model: str = Field(min_length=1, max_length=128)
    prompt: str = Field(min_length=1, max_length=8000)


class ChatOut(BaseModel):
    text: str
    model: str


@tool(
    name="gateway_chat",
    toolset="gateway",
    summary="Kirim prompt ke model pilihan lewat Gateway",
    description="Generate a text response using the specified Gateway model or route.",
    input_model=ChatIn,
    output_model=ChatOut,
    standalone=True,
    requires_gateway=True,
)
async def gateway_chat(inp: ChatIn, ctx: ToolContext) -> ChatOut:
    gateway = ctx.services.llm
    if gateway is None:
        raise UpstreamError("LLM Gateway tidak aktif")
    result = await gateway.chat(
        "agent_loop",
        [{"role": "user", "content": inp.prompt}],
        route_override=inp.model,
        budget=ctx.budget,
    )
    ctx.llm_tokens = result.total_tokens
    return ChatOut(text=result.content or "", model=result.model_resolved or result.route)
