import json
from socket import gaierror

from mcstatus import BedrockServer, BedrockTransport, JavaServer
from pydantic import Field
from pydantic.dataclasses import dataclass

from astrbot.api import logger
from astrbot.core.agent.run_context import ContextWrapper
from astrbot.core.agent.tool import FunctionTool, ToolExecResult
from astrbot.core.astr_agent_context import AstrAgentContext

from .exceptions import InputException, PluginErrorCode
from .validator import format_address, parse_server_address


# TODO: 这里和 main 中的重复，等到将网络抽离单独模块时再做
def _exception_leaves(exc: Exception):
    """返回生成器以拆解 mcstatus 抛出的 ExceptionGroup 树的叶子"""
    if isinstance(exc, ExceptionGroup):
        for sub in exc.exceptions:
            yield from _exception_leaves(sub)
    else:
        yield exc


@dataclass
class JEMSSJavaTool(FunctionTool[AstrAgentContext]):
    name: str = "mcje_server_status"  # 工具名称
    description: str = "Get Minecraft Java Edition server status."  # 工具描述
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "server_address": {
                    "type": "string",
                    "description": "Minecraft Java Edition server address. Format: 'host[:port]', where port is optional and defaults to 25565. Do NOT include protocol (e.g., 'http://') or trailing slashes. IPv6 addresses MUST be enclosed in square brackets, e.g., '[::1]:25565' or '[2001:db8::1]:25565'. Examples: 'play.example.com:25565', '127.0.0.1' or '[::1]:25565'.",
                },
            },
            "required": ["server_address"],
        }
    )

    # TODO:目前由于依赖库限制，只支持Forge的mods查询
    async def call(
        self, context: ContextWrapper[AstrAgentContext], **kwargs
    ) -> ToolExecResult:
        server_address = kwargs["server_address"]
        try:
            server_host, server_port = parse_server_address(server_address)
            java_server_address = format_address(server_host, server_port)
            server = await JavaServer.async_lookup(java_server_address, timeout=3)
            server_status = await server.async_status(version=776)
            formatted_resolved_address = format_address(
                server.address.host, server.address.port
            )
            tool_result = {
                "ok": True,
                "status": {
                    "address": formatted_resolved_address,
                    "version": {
                        "name": server_status.version.name,
                        "protocol": server_status.version.protocol,
                    },
                    "player": {
                        "online": server_status.players.online,
                        "max": server_status.players.max,
                        "sample": None,
                    },
                    "latency": server_status.latency,
                    "modinfo": None,
                    "motd": server_status.motd.to_html(),
                },
            }
            # sample player于modinfo滞后处理，防止为None
            if server_status.players.sample:
                tool_result["status"]["player"]["sample"] = [
                    {player.name: player.id} for player in server_status.players.sample
                ]
            if server_status.forge_data:
                tool_result["status"]["modinfo"] = {
                    "fml_network_version": server_status.forge_data.fml_network_version,
                    "mods": [
                        {"name": mod.name, "marker": mod.marker}
                        for mod in server_status.forge_data.mods
                    ],
                }
        except InputException as e:
            logger.error(f"[{e.code}] Tool failed to get {server_address} status: {e}")
            tool_result = {
                "ok": False,
                "error": {
                    "code": f"{e.code}",
                    "message": "Invalid server address.",
                    "address": server_address,
                },
            }
        except Exception as e:
            exception_leaves = list(_exception_leaves(e))
            if exception_leaves and all(
                isinstance(leaf, gaierror) for leaf in exception_leaves
            ):
                logger.error(
                    f"[{PluginErrorCode.NET_DNS_RESOLUTION}] Tool Failed to resolve address: {e}"
                )
                logger.debug("Detail info:", exc_info=e)
                tool_result = {
                    "ok": False,
                    "error": {
                        "code": f"{PluginErrorCode.NET_DNS_RESOLUTION}",
                        "message": "Failed to resolve DNS.",
                        "address": server_address,
                    },
                }
            else:
                logger.error(
                    f"[{PluginErrorCode.NET_UNEXPECTED}] Tool Failed to get status: {e}"
                )
                logger.debug("Detail info:", exc_info=e)
                tool_result = {
                    "ok": False,
                    "error": {
                        "code": f"{PluginErrorCode.NET_UNEXPECTED}",
                        "message": "Can't access the server.",
                        "address": server_address,
                    },
                }
        return json.dumps(tool_result, ensure_ascii=False, separators=(",", ":"))


@dataclass
class JEMSSBedrockTool(FunctionTool[AstrAgentContext]):
    name: str = "mcbe_server_status"  # 工具名称
    description: str = "Get Minecraft Bedrock Edition server status."  # 工具描述
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "server_address": {
                    "type": "string",
                    "description": "Minecraft Bedrock Edition server address. Format: 'host[:port]', where port is optional and defaults to 19132. Do NOT include protocol (e.g., 'http://') or trailing slashes. IPv6 addresses MUST be enclosed in square brackets, e.g., '[::1]:19132' or '[2001:db8::1]:19132'. Examples: 'play.example.com:19132', '127.0.0.1' or '[::1]:19132'.",
                },
            },
            "required": ["server_address"],
        }
    )

    async def call(
        self, context: ContextWrapper[AstrAgentContext], **kwargs
    ) -> ToolExecResult:
        server_address = kwargs["server_address"]
        try:
            parsed_address = parse_server_address(server_address)
            # Bedrock 版本由于直接构建实例所以不能补上方括号
            server_host = parsed_address[0]
            # 由于 mcstatus 会在 port 为 None 自动补为默认端口，所以这里不做处理
            server_port = parsed_address[1]
            server = BedrockServer(
                server_host, server_port, timeout=3, transport=BedrockTransport.AUTO
            )
            formatted_address = format_address(server.address.host, server.address.port)
            server_status = await server.async_status()
            tool_result = {
                "ok": True,
                "status": {
                    "address": formatted_address,
                    "version": {
                        "name": server_status.version.name,
                        "protocol": server_status.version.protocol,
                        "brand": None,
                    },
                    "map_name": server_status.map_name,
                    "game_mode": server_status.gamemode,
                    "player": {
                        "online": server_status.players.online,
                        "max": server_status.players.max,
                    },
                    "latency": server_status.latency,
                    "motd": server_status.motd.to_html(),
                },
            }
            if server_status.version.brand == "MCPE":
                tool_result["status"]["version"]["brand"] = "Bedrock Edition"
            elif server_status.version.brand == "MCEE":
                tool_result["status"]["version"]["brand"] = "Education Edition"
        except InputException as e:
            logger.error(f"[{e.code}] Tool failed to get {server_address} status: {e}")
            tool_result = {
                "ok": False,
                "error": {
                    "code": f"{e.code}",
                    "message": "Invalid server address.",
                    "address": server_address,
                },
            }
        except Exception as e:
            exception_leaves = list(_exception_leaves(e))
            # 这里由于 mcstatus 的 Nethernet 会默认走系统代理，解析错误可能会返回 502 导致解析失败的错误被吞，所以这里改用解析错误优先
            if exception_leaves and any(
                isinstance(leaf, gaierror) for leaf in exception_leaves
            ):
                logger.error(
                    f"[{PluginErrorCode.NET_DNS_RESOLUTION}] Tool Failed to resolve address: {e}"
                )
                logger.debug("Detail info:", exc_info=e)
                tool_result = {
                    "ok": False,
                    "error": {
                        "code": f"{PluginErrorCode.NET_DNS_RESOLUTION}",
                        "message": "Failed to resolve DNS.",
                        "address": server_address,
                    },
                }
            else:
                logger.error(
                    f"[{PluginErrorCode.NET_UNEXPECTED}] Tool Failed to get status: {e}"
                )
                logger.debug("Detail info:", exc_info=e)
                tool_result = {
                    "ok": False,
                    "error": {
                        "code": f"{PluginErrorCode.NET_UNEXPECTED}",
                        "message": "Can't access the server.",
                        "address": server_address,
                    },
                }
        return json.dumps(tool_result, ensure_ascii=False, separators=(",", ":"))
