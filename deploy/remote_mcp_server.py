"""Remote MCP gateway. Run in its own venv; the website keeps its pinned deps."""

import ipaddress
import os
from typing import Annotated, Literal
import httpx
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from pydantic import Field

API_BASE = os.getenv("XHS_MCP_BACKEND_URL", "http://127.0.0.1:8800").rstrip("/")
PUBLIC_BASE = "https://api.xhs.otterview.ai/xhs"
if not API_BASE.startswith(("http://127.0.0.1:", "http://localhost:")):
    raise RuntimeError("MCP backend must use a fixed local website endpoint")

mcp = FastMCP(
    "XHS Poster Tools",
    instructions="把自己写好或经用户核对的文字排成 3:4 海报。先列出样式，再调用 render_poster；把返回的图片链接交给用户下载。不要声称已发布到小红书。网站未启用模型时仍可排版。",
    stateless_http=True, json_response=True, streamable_http_path="/mcp",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=["api.xhs.otterview.ai", "127.0.0.1:*", "localhost:*", "testserver"],
        allowed_origins=["https://xhs.koudaimao.top", "https://xhs-ai-publisher.pages.dev", "https://api.xhs.otterview.ai"],
    ),
)


async def backend(path: str, ctx: Context, payload: dict | None = None) -> dict:
    request = ctx.request_context.request
    headers = {"User-Agent": "xhs-mcp-gateway/1.0"}
    if request and request.client:
        # Forward only the actual peer, never an untrusted forwarded header.
        try:
            headers["X-Forwarded-For"] = str(ipaddress.ip_address(request.client.host))
        except ValueError:
            pass
    if request and request.headers.get("authorization"):
        headers["Authorization"] = request.headers["authorization"]
    try:
        async with httpx.AsyncClient(timeout=90, follow_redirects=False, trust_env=False) as client:
            response = await client.request("POST" if payload is not None else "GET",
                                            API_BASE + path, headers=headers, json=payload)
    except httpx.HTTPError:
        raise ToolError("网站后端暂时不可用，请稍后重试。")
    if response.status_code != 200:
        messages = {401: "登录凭证无效或已过期，请更新 Bearer token，或移除凭证后使用匿名体验。",
                    429: "今天的海报体验额度已用完，请明天再试。",
                    503: "海报排版正忙，请稍后重试。",
                    422: "文字超出排版限制，请缩短标题或把正文分成多篇后重试。"}
        raise ToolError(messages.get(response.status_code, "海报服务暂时不可用，请稍后重试。"))
    data = response.json()["data"]
    return data


READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


@mcp.tool(annotations=READ_ONLY)
async def get_service_status(ctx: Context) -> dict:
    """查看在线文案是否启用、海报排版能力及调用限制。不会调用模型。"""
    data = await backend("/api/posters/styles", ctx)
    return {"poster_rendering": True, "ai_available": data["ai_available"],
            "ai_status": "configured" if data["ai_available"] else "not_configured",
            "ai_status_note": "配置状态不代表模型调用已通过测试。",
            "automatic_publishing": False, "image_size": [1080, 1440],
            "quota_cost_per_set": 1, "authentication": "optional_website_bearer_token",
            "guide": "https://xhs.koudaimao.top/guide#web-mcp"}


@mcp.tool(annotations=READ_ONLY)
async def list_poster_styles(ctx: Context) -> dict:
    """列出可用于 render_poster 的四种文字海报样式和预览链接。"""
    data = await backend("/api/posters/styles", ctx)
    return {"styles": [{"id": s["id"], "names": s["names"],
                        "preview_url": PUBLIC_BASE + s["preview_url"]} for s in data["styles"]]}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False))
async def render_poster(
    title: Annotated[str, Field(min_length=1, max_length=80)],
    ctx: Context,
    paragraphs: Annotated[list[Annotated[str, Field(min_length=1, max_length=2000)]], Field(max_length=12)] | None = None,
    subtitle: Annotated[str, Field(max_length=100)] = "",
    cover_points: Annotated[list[Annotated[str, Field(min_length=1, max_length=100)]], Field(max_length=3)] | None = None,
    style: Literal["classic", "forest", "coral", "ink"] = "classic",
) -> dict:
    """把核对过的标题、正文段落排成 PNG 海报，返回图片链接。总正文最多6000字，最多16页；每套消耗1次海报额度，失败退回。不调用模型、不生成摄影图、不发布。文件链接可访问，勿传敏感信息，并及时下载。重复调用会再次消耗额度。"""
    return await backend("/api/mcp/render", ctx, {
        "title": title, "paragraphs": paragraphs or [], "subtitle": subtitle,
        "cover_points": cover_points or [], "style": style,
    })


app = mcp.streamable_http_app()
