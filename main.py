# Copyright (C) 2026 NightVoyager14
# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import random
from pathlib import Path
from socket import gaierror

from mcstatus import BedrockServer, BedrockTransport, JavaServer

from astrbot import __version__ as astrbot_version
from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star
from astrbot.core.star.star import star_map
from astrbot.core.utils import astrbot_path

from .src.config import PluginConfig, build_config_with_fallback
from .src.exceptions import InputException, PluginErrorCode
from .src.renderer import Renderer
from .src.tools import JEMSSBedrockTool, JEMSSJavaTool
from .src.validator import format_address, parse_server_address


class JEMSSPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        # fmt: off
        # 加载Metadata
        self.metadata = star_map[self.__class__.__module__]
        self.version = self.metadata.version or "Unknown"
        self.repo = self.metadata.repo or "Unknown"
        # 注册Agent Tools
        self.context.add_llm_tools(JEMSSJavaTool(), JEMSSBedrockTool())
        # 获取并检查基本路径
        self.plugin_path = (Path(astrbot_path.get_astrbot_plugin_path()) / self.name)
        self.temp_path = Path(astrbot_path.get_astrbot_temp_path()) / "JEMSSPlugin_temp_pics"
        self.temp_path.mkdir(exist_ok=True)
        self.data_path = Path(astrbot_path.get_astrbot_data_path()) / f"plugin_data/{self.name}"
        logger.info(f"JEMSSPlugin Path: {self.plugin_path}")
        logger.info(f"Temporary files Path: {self.temp_path}")
        logger.info(f"Plugin data Path: {self.data_path}")
        # 加载配置
        self.verified_config = self._verify_config(config)
        logger.debug(f"Original Config: {json.dumps(config, ensure_ascii=False, indent=4)}")
        logger.debug(f"Verified Config: {self.verified_config.model_dump_json(indent=4)}")
        # 加载quick_name查询索引
        self.quick_name_index = {}
        self.default_quick_server_index = None
        for index in range(len(self.verified_config.quick_ping.servers)):
            self.quick_name_index[self.verified_config.quick_ping.servers[index].quick_name] = index
            if self.verified_config.quick_ping.servers[index].is_default:
                self.default_quick_server_index = index
        # 加载渲染器
        self.renderer = Renderer(self.plugin_path, self.verified_config, self.temp_path, self.data_path)
        # 加载其他资源
        with open(self.plugin_path / "assets/splashes.txt", encoding="utf-8") as splashes_file:
            self.splashes = splashes_file.readlines()
        # fmt: on

    def _verify_config(self, user_config: AstrBotConfig) -> PluginConfig:
        verified_config, notes = build_config_with_fallback(user_config)
        for note in notes:
            logger.warning(note)
        return verified_config

    async def initialize(self):
        """可选择实现异步的插件初始化方法，当实例化该插件类之后会自动调用该方法。"""

    @filter.command_group("jemss")
    def jemss(self):
        """JEMSS的相关指令"""
        pass

    @jemss.command("version")
    async def get_version(self, event: AstrMessageEvent):
        """获得JEMSS的版本"""
        yield event.plain_result(
            f"Just Enough McServer Status {self.version} on AstrBot v{astrbot_version}\n"
        )

    @jemss.command("about")
    async def get_about(self, event: AstrMessageEvent):
        """获得JEMSS的相关信息"""
        user_name = event.get_sender_name()

        yield event.plain_result(
            f"你好 {user_name}\n"
            "欢迎使用 AstrBot plugin Just Enough McServer Status\n"
            f"Version: {self.version}\n"
            "License: AGPL-3.0 license https://www.gnu.org/licenses/agpl-3.0\n"
            f"Repo: {self.repo}\n"
        )

    @jemss.command("help")
    async def help(self, event: AstrMessageEvent):
        """JEMSS的有关帮助"""
        yield event.plain_result(
            "JEMSS 帮助信息\n"
            "```text\n"
            "├── /jeping —— Java 版服务器状态查询\n"
            "│   └── status <服务器地址[:服务器端口]> [展示名称]\n"
            "│        └── 获取 Java 版服务器状态信息\n"
            "├── /beping —— 基岩版服务器状态查询\n"
            "│   └── status <服务器地址[:服务器端口]> [展示名称]\n"
            "│        └── 获取基岩服务器版状态信息\n"
            "├── /quickping [快捷名称]\n"
            "│    └── 快捷查询预设服务器，若不附加快捷名称参数，则查询默认预设服务器\n"
            "\n"
            "└── /jemss —— 插件工具集\n"
            "    ├── about\n"
            "    │    └── 查看插件相关信息\n"
            "    ├── version\n"
            "    │    └── 查看插件版本\n"
            "    ├── splash\n"
            "    │    └── 随机获取启动标语\n"
            "    ├── admin (仅管理员)\n"
            "    │    └── 管理员测试指令\n"
            "    └── help\n"
            "         └── 显示此帮助信息\n"
            "```\n"
            "示例：`/jeping status 127.0.0.1:25565 LocalServer`"
        )

    @jemss.command("splash")
    async def splash(self, event: AstrMessageEvent):
        """来抽一个spalsh吧"""
        splash_num = random.randint(1, len(self.splashes))
        random_splash = self.splashes[splash_num - 1].strip("\n")
        yield event.plain_result(f"{random_splash}")

    @filter.permission_type(filter.PermissionType.ADMIN)
    @jemss.command("admin")
    async def admin(self, event: AstrMessageEvent):
        """像admin一样回答"""
        user_name = event.get_sender_name()
        yield event.plain_result(f"WOW, {user_name} 管理员来了呢！")

    @filter.command("quickping")
    async def quick(self, event: AstrMessageEvent, quick_name: str | None = None):
        """快捷查询预设好的服务器"""
        index: int | None
        if quick_name is not None:
            index = self.quick_name_index.get(quick_name)
        else:
            index = self.default_quick_server_index
        if index is None:
            logger.warning(
                f"[{PluginErrorCode.INP_INVALID_QUICK_NAME}] Invalid quick name."
            )
            yield event.plain_result("无效的快捷名称或未正确设置默认预设服务器")
            return

        server = self.verified_config.quick_ping.servers[index]
        logger.info(f"Quickping server: {server.quick_name}")

        async for result in self._get_status(
            event,
            server.address,
            server.display_name,
            server.is_bedrock,
        ):
            yield result

    # TODO:实现Pre-1.7的旧版本服务器支持
    @filter.command_group("jeping")
    def jeping(self):
        """查询Minecraft Java 服务器有关信息"""
        pass

    @jeping.command("status")
    async def jestatus(
        self,
        event: AstrMessageEvent,
        server_address: str,
        server_name: str | None = None,
    ):
        """获取JE服务器状态 参数：/jeping status [服务器域名或ip地址与端口] [(选填)服务器名称]"""
        async for result in self._get_status(event, server_address, server_name, False):
            yield result

    # TODO:更完善的Minecraft 基岩版查询，但是基本上不玩基岩版导致对基岩版了解极少，后面再看吧
    @filter.command_group("beping")
    def beping(self):
        """查询Minecraft Bedrock 服务器有关信息"""
        pass

    @beping.command("status")
    async def bestatus(
        self,
        event: AstrMessageEvent,
        server_address: str,
        server_name: str | None = None,
    ):
        """获取BE服务器状态 参数：/beping status [服务器域名或ip地址与端口] [(选填)服务器名称]"""
        async for result in self._get_status(event, server_address, server_name, True):
            yield result

    async def _get_status(
        self,
        event: AstrMessageEvent,
        server_address: str,
        server_name: str | None = None,
        is_bedrock: bool = False,
    ):
        """实现服务器信息查询与渲染"""

        server_host: str
        server_port: int | None

        logger.info(f"Input server address: {server_address}")
        try:
            parsed_address = parse_server_address(server_address)
            # Bedrock 版本由于直接构建实例所以不能补上方括号
            server_host = parsed_address[0]
            # 由于 mcstatus 会在 port 为 None 自动补为默认端口，所以这里不做处理
            server_port = parsed_address[1]
        except InputException as e:
            logger.error(f"[{e.code}] {e.message}")
            yield event.plain_result("无效的服务器地址")
            return
        logger.debug(f"Parsed Server host: {server_host}")
        logger.debug(f"Parsed server port: {server_port}")
        # 服务器信息获取
        try:
            if is_bedrock:
                server = BedrockServer(
                    server_host, server_port, timeout=3, transport=BedrockTransport.AUTO
                )
                server_status = await server.async_status()
            else:
                java_server_address = format_address(server_host, server_port)
                server = await JavaServer.async_lookup(java_server_address, timeout=3)
                # 这里由于mcstatus的默认协议版本为47，Velocity可能会将motd自动降级而不支持hex（webcolor）所以说这里设为26.2的协议版本776
                server_status = await server.async_status(version=776)
        # TODO:更细致的异常反馈，但是由于mcstatus现在异常处理过于粗略，暂且搁置
        # 在 mcstatus >= 15.0.0 中用 ExceptionGroup 来包裹 Bedrock 中 NetherNet 与 RakNet 并行探测的错误
        # mcstatus 中异常类型比较复杂，这里依照官方建议用 Exception 捕捉，再针对特定异常做出特定用户反馈
        except Exception as e:
            exception_leaves = list(self._exception_leaves(e))
            # 这里由于 mcstatus 的 Nethernet 会默认走系统代理，解析错误可能会返回 502 导致解析失败的错误被吞，所以这里改用解析错误优先
            if exception_leaves and any(
                isinstance(leaf, gaierror) for leaf in exception_leaves
            ):
                logger.error(
                    f"[{PluginErrorCode.NET_DNS_RESOLUTION}] Failed to resolve address: {e}"
                )
                logger.debug("Detail info:", exc_info=e)
                yield event.plain_result(
                    "无法解析服务器地址\n"
                    "--------------------------\n"
                    "可能的原因：\n"
                    "- 服务器域名已过期或更改\n"
                    "- 输入的地址格式不正确\n"
                    "- 本地 DNS 解析服务异常\n"
                    "- 网络连接不可用\n"
                    "--------------------------\n"
                    "请检查服务器地址是否正确，或稍后重试"
                )
            else:
                logger.error(
                    f"[{PluginErrorCode.NET_UNEXPECTED}] Failed to get status: {e}"
                )
                logger.debug("Detail info:", exc_info=e)
                yield event.plain_result(
                    "无法连接到服务器\n"
                    "--------------------------\n"
                    "可能的原因：\n"
                    "- 服务器未开启或正在重启\n"
                    "- 端口号错误或未开放\n"
                    "- 服务器已开启但被防火墙拦截\n"
                    "- 该端口并非 Minecraft 服务\n"
                    "- 网络连接不稳定或超时\n\n"
                    "--------------------------\n"
                    "请稍后重试，或核对服务器地址与端口号是否正确"
                )
            return

        # 信息图片渲染
        if self.verified_config.general.is_info_card_enabled:
            info_pic = self.renderer.server_info_render(
                server, server_status, event, server_name
            )
            yield event.image_result(info_pic)

        # 消息输出信息图片和文字
        motd_text = server_status.motd.to_plain()
        display_name = server_name or server_address
        formatted_resolved_address = format_address(
            server.address.host, server.address.port
        )

        # HACK:此处为了排版用了零宽字符，对复制不友好，会引入看不见的字符，但目前仍未想到解决办法
        # TODO:这个地方太繁杂了，应该提取成单个格式化输出函数
        if is_bedrock:
            if self.verified_config.general.is_info_text_enabled:
                if self.verified_config.text_info.is_markdown_enabled:
                    yield event.plain_result(
                        f"## {display_name} \n\n"
                        "| 项目 | 状态 |\n"
                        "| :--- | :--- |\n"
                        f"| **服务器版本** | {server_status.version.name}（协议 {server_status.version.protocol}） |\n"
                        f"| **地图名称** | {server_status.map_name} |\n"  # pyright: ignore[reportAttributeAccessIssue]
                        f"| **在线人数** | {server_status.players.online} / {server_status.players.max} |\n"
                        f"| **延迟** | {round(server_status.latency, 2)} ms |\n"
                        f"| **地址** | {formatted_resolved_address} |\n"
                        "### MOTD\n"
                        "```text \n"
                        f"\u200b{motd_text}\n"
                        "```"
                    )
                else:
                    yield event.plain_result(
                        f"🖥  {display_name}\n"
                        "═══════════════════════════\n"
                        f"📋  服务器版本：{server_status.version.name}（协议 {server_status.version.protocol}）\n"
                        f"🗺 地图名称： {server_status.map_name}\n"  # pyright: ignore[reportAttributeAccessIssue]
                        f"👥  在线人数：{server_status.players.online} / {server_status.players.max}\n"
                        f"⚡  延   迟：{round(server_status.latency, 2)} ms\n"
                        f"🌐  地址：{formatted_resolved_address}\n"
                        f"💬  MOTD：\n{motd_text}\n"
                        "═══════════════════════════"
                    )
        else:
            if self.verified_config.general.is_info_text_enabled:
                if self.verified_config.text_info.is_markdown_enabled:
                    # HACK:此处为了排版用了零宽字符，对复制不友好，会引入看不见的字符，但目前仍未想到解决办法
                    yield event.plain_result(
                        f"## {display_name} \n\n"
                        "| 项目 | 状态 |\n"
                        "| :--- | :--- |\n"
                        f"| **服务器版本** | {server_status.version.name}（协议 {server_status.version.protocol}） |\n"
                        f"| **在线人数** | {server_status.players.online} / {server_status.players.max} |\n"
                        f"| **延迟** | {round(server_status.latency, 2)} ms |\n"
                        f"| **解析地址** | {formatted_resolved_address} |\n"
                        "### MOTD\n"
                        "```text \n"
                        f"\u200b{motd_text}\n"
                        "```"
                    )
                else:
                    yield event.plain_result(
                        f"🖥  {display_name}\n"
                        "═══════════════════════════\n"
                        f"📋  服务器版本：{server_status.version.name}（协议 {server_status.version.protocol}）\n"
                        f"👥  在线人数：{server_status.players.online} / {server_status.players.max}\n"
                        f"⚡  延   迟：{round(server_status.latency, 2)} ms\n"
                        f"🌐  解析地址：{formatted_resolved_address}\n"
                        f"💬  MOTD：\n{motd_text}\n"
                        "═══════════════════════════"
                    )

            logger.info(server_status.motd.to_plain())

        if (
            not self.verified_config.general.is_info_card_enabled
            and not self.verified_config.general.is_info_text_enabled
        ):
            logger.warning(
                f"[{PluginErrorCode.CFG_EMPTY_OUTPUT}] Both info card generation and text output are disabled in the plugin configuration. As a result, the plugin will produce no visible output."
            )
            yield event.plain_result(
                "请检查插件配置，其中信息卡片渲染与信息文字输出均被禁用，这会导致插件无法产生任何有用的输出。"
            )
            yield event.plain_result("如果你并非管理员，请将以上提示信息转发给管理员")

    def _exception_leaves(self, exc: Exception):
        """返回生成器以拆解 mcstatus 抛出的 ExceptionGroup 树的叶子"""
        if isinstance(exc, ExceptionGroup):
            for sub in exc.exceptions:
                yield from self._exception_leaves(sub)
        else:
            yield exc

    async def terminate(self):
        """可选择实现异步的插件销毁方法，当插件被卸载/停用时会调用。"""
