
<div align="left">
    <img src="https://cdn.jsdelivr.net/gh/NightVoyager14/astrbot_plugin_just_enough_mcserver_status@main/logo.png" width="120"/>
    <h1>Just Enough McServer Status</h1>
</div>

[![License](https://img.shields.io/badge/License-AGPL_v3-orange.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![repo](https://img.shields.io/badge/github-repo-blue?logo=github)](https://github.com/NightVoyager14/astrbot_plugin_just_enough_mcserver_status)
[![Python](https://img.shields.io/badge/python-3.12+-blue?logo=python&logoColor=white)](https://www.python.org/)
[![AstrBot](https://img.shields.io/badge/AstrBot-Plugin-skyblue)](https://github.com/AstrBotDevs/AstrBot)
  
![Version](https://img.shields.io/badge/JEMSS-v1.2.1--dev-EE82EE)<!-- Release 使用： ![Version](https://img.shields.io/badge/JEMSS-v1.x.x-228B22) -->
[![Latest version](https://img.shields.io/github/v/tag/NightVoyager14/astrbot_plugin_just_enough_mcserver_status?label=Latest%20Version&color=FF8C00)](https://github.com/NightVoyager14/astrbot_plugin_just_enough_mcserver_status/releases/latest)

> 一个为AstrBot实现Minecraft服务器查询功能的插件，图片渲染本地化，无需额外浏览器环境

## 写在前面

本插件处于*开发中（InDev）*，核心功能可用，但尚不完善  
如果你有遇到BUG或者有功能建议，欢迎提 [Issue](https://github.com/NightVoyager14/astrbot_plugin_just_enough_mcserver_status/issues) 反馈！

## 效果展示

![Java 版 InfoCard 示例](https://cdn.jsdelivr.net/gh/NightVoyager14/astrbot_plugin_just_enough_mcserver_status@main/images/example01.png)
![Bedrock 版 InfoCard 示例](https://cdn.jsdelivr.net/gh/NightVoyager14/astrbot_plugin_just_enough_mcserver_status@main/images/example02.png)

## 插件功能

### 指令

- **`/jeping status <服务器地址[:端口]> [名称]`** — 获取 Java 版服务器状态（在线人数、MOTD、延迟等）
- **`/beping status <服务器地址[:端口]> [名称]`** — 获取基岩版服务器状态（在线人数、MOTD、地图名称、延迟等）
- **`/quickping [快捷名称]`** — 快捷查询预设服务器，若不附加快捷名称参数，则查询默认预设服务器
- **`/jemss version`** — 查看插件版本
- **`/jemss about`** — 查看插件相关信息
- **`/jemss splash`** — 随机获取一条启动标语
- **`/jemss admin`** (管理员) — 管理员测试指令
- **`/jemss help`** — 显示帮助信息

### Agent tools

- `mcje_server_status` — 为AI提供 Java Edition 查询接口
- `mcbe_server_status` — 为AI提供 Bedrock Edition 查询接口

## 插件配置

> [!NOTE]
> v1.1.0更新完全抛弃了旧版本 `config.toml` 的配置方式，而转向了AstrBot框架提供的配置管理接口  
> 这意味着旧版本的配置在更新后会失效，且旧配置文件会被完全删除

插件在 *未来* 计划开放更多可自定义选项  
目前插件可于AstrBotUI中配置，已完成一些基础配置项的实现  
  
配置项目前包含：

- **通用**
  - 信息卡片渲染
  - 文字信息输出
- **快捷查询**
  - 预设服务器
- **文字信息**
  - Markdown格式输出
- **信息卡片**
  - 延迟指示器
    - 阈值
  - 图标
  - 标题
  - MOTD
    - 行间距
  - 在线人数
  - 时间戳水印
  - 背景
    - 自定义背景
    - 上传背景图片

## 已知问题

### 基岩版 NetherNet 查询受系统 HTTP 代理影响，而 RakNet 不会

从 mcstatus v15.0 开始，基岩版新增了 NetherNet 查询方式。mcstatus 使用 Python `urllib` 发送其中 HTTP 探测请求，因此会读取系统的 HTTP 代理设置；而 Java 版和旧版 RakNet 无需使用 HTTP，不会受系统 HTTP 代理影响。
  
在 HTTP 代理能够正常访问目标服务器时 **NetherNet 仍能够查询成功**。但是可能会因为 NetherNet 查询服务器的代理往返，导致延迟会包含代理的耗时。
  
如果代理无法正常访问目标服务器，可能导致：

1. `/beping` 或 Agent Tool `mcbe_server_status` 查询失败（尤其是仅支持 NetherNet 的新版服务器，没有 RakNet 兜底）；
2. 实际可直连的服务器被报为无法连接。

临时解决方法（任选其一）：

1. 在代理软件中把要查询的服务器域名或 IP 加入绕过/直连规则；
2. 关闭系统 HTTP 代理（如果需要代理所有流量，可使用 TUN 模式）。

## 特别感谢

- [mctext](https://github.com/Hexze/mctext) 提供的Minecraft字体文件  
- [mcstatus](https://github.com/py-mine/mcstatus) 提供的Minecraft服务器查询与数据解析实现  
- [AstrBot](https://github.com/AstrBotDevs/AstrBot) 提供的优秀机器人框架  

## 附录

- [错误码查询手册](docs/ERROR_CODES.md)

<div align="center">
<img src="https://cdn.jsdelivr.net/gh/NightVoyager14/astrbot_plugin_just_enough_mcserver_status@main/images/watashiwa-koseino-desukara.gif" width="100"/>

私は、高性能ですから！Minecraftの対応も、もちろんお手の物です！
</div>

---

**Disclaimer:** This project is **NOT AN OFFICIAL MINECRAFT PRODUCT**. It is **NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT**.
