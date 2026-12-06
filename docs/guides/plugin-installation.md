# 插件安装与验证

适用：在 NoneBot、Koishi 或 AstrBot Host 中安装、配置、调用和回退插件。指南按当前 Core/Host 接口编写；精确示例见 [可复现安装样例](../../samples/plugin-installation/README.md)。

## 选择安装路径

| 路径 | 当前适用范围 | 结果边界 |
| --- | --- | --- |
| Linux 源码 + 独立 Docker Worker | 本指南的三生态样例；宿主 Core 能访问 Docker Engine | 第三方 Host 使用 digest 锁定镜像、只读源码、禁网、限资源；这是虚拟工具/事件行为，不是兼容目录声明 |
| 0.1.1 Linux 容器发布包 | NoneBot、Koishi、AstrBot；当前 Compose 不挂载 Docker socket | 包内 Host 可启动；Core 不能从此容器创建这些隔离 Worker |
| 0.1.1 Windows x64 bundle | NoneBot、Koishi、AstrBot | bundle 的插件环境由托管 runtime 控制；第三方隔离 Worker 的 Windows Sandbox/App Control 准入仍阻塞，不能照搬 Linux `isolation` 配置 |
| AstrBot | 0.1.1 Windows/Linux 包及 Linux 源码 Host | 仅表示锁定框架 Host 随包分发；不能据此在发布包中运行未经隔离准入的第三方插件 |

Windows 原生隔离和 Linux 发布容器启动子 Worker 仍未获准；0.1.1 随包提供 AstrBot Host，但发布包中的第三方插件运行路径仍受这些限制。不要把第三方代码改为可信本机进程来绕过它们。

## 安装前确认

插件需要绑定精确发布版本、原始发布物哈希、Host 与依赖锁、OS/架构和要验证的行为。版本目录名、导入模块名与插件自己的显示版本可能不同；分别核对包元数据和实际 Host 入口。安装步骤成功、Host active 或命令出现在 `tools/list` 都不单独证明插件行为通过。

源码样例在仓库根目录运行，目标为 Linux x86_64、CPython 3.12.14、Node 24.20.0、uv 0.12.5 与 Docker Engine。工作目录默认是忽略的 `.work/plugin-installation/`。WSL checkout 若位于 `/mnt/<drive>`，将 `LIGAMINA_PLUGIN_INSTALL_WORK` 指向 Linux 文件系统中的专用临时目录。

```bash
export LIGAMINA_PLUGIN_INSTALL_WORK="${LIGAMINA_PLUGIN_INSTALL_WORK:-$PWD/.work/plugin-installation}"
python3 samples/plugin-installation/prepare.py <nonebot|koishi|astrbot>
python3 samples/plugin-installation/configure.py --host <nonebot|koishi|astrbot>
cargo build --locked -p ligamina-cli
```

`prepare.py` 下载并核对原始归档，然后在 digest 固定的准备容器中安装或构建已锁定的 Host+插件依赖；准备容器可联网取依赖，但不导入或启动插件。Core 随后仅在 `trust: untrusted` 的禁网 Worker 中执行它。生成的 daemon 配置和客户端凭据是 mode `0600`；密钥不要复制进报告。

配置包含当前 daemon schema 要求的 client、Host 和 Gateway 注册项。样例监听回环地址，启用 `command_tools` 并仅 allow 指定 Host 的 `cmd.<host>.*` 工具。正常用户 MCP 客户端只持有自身 Bearer token；NoneBot 事件样例另有一个本地 mock Gateway 凭据，用于回执合成的 `send_message`，不连接任何平台。

## 三个 Host 的具体步骤

- [NoneBot](../../samples/plugin-installation/nonebot/README.md)：发行名 `nonebot-plugin-autohelp`，模块名 `nonebot_plugin_autohelp`。它是消息 matcher，不会出现在命令工具列表；用 `event_probe.py` 验证事件响应，并用自写 `ligamina.echo` fixture 验证 MCP 命令。NoneBot 配置来自 Worker 环境与其当前目录的 `.env`；示例设置框架 `COMMAND_START`，并将 Host 源码只读挂载。
- [Koishi](../../samples/plugin-installation/koishi/README.md)：npm 包安装在独立 combined profile 的 `node_modules`；本地 JS 插件用完整 `file:` URL，TypeScript 插件先构建。`LIGAMINA_KOISHI_PLUGIN_CONFIG` 是 JSON，键必须与 `LIGAMINA_KOISHI_PLUGINS` 中的精确 specifier 相同。样例通过 SQLite 提供 `database` 服务。
- [AstrBot](../../samples/plugin-installation/astrbot/README.md)：归档根目录解到独立源码目录，必须含 `main.py`/同名入口和 `metadata.yaml`。`LIGAMINA_ASTRBOT_PLUGINS` 按 Worker OS 的路径分隔符拆分；缺失 requirements 必须在运行前与 Host 锁联合安装。插件配置、AstrBot 生成文件和插件自有状态应分开核对。

每份生态指南都含工作目录、准确命令、预期结果、失败定位、停用/重启和升级回退示例。打开 Core 后，先运行 `mcp_client.py --host <host> --list`，再复制当前服务器实际返回的工具名调用；样例客户端会再次检查该名称仍在 live `tools/list` 中。

## 调用、停用与回退

MCP 命令在独立虚拟私聊中运行，不会向 QQ 或其他平台投递。传统 bot 事件与平台回复使用 [事件 + Gateway 接入合同](bot-integration.md)。Core 的 `unknown` 投递结果仍是未知，不可当作已送达或自动重放。

修改插件列表或配置没有热加载：停止 Core，使用样例 `set_plugin.py --host <host> disable` 仅移除该插件，再启动并重新检查工具/事件。多个 Host 合在一个 daemon 时（`configure.py` 重复 `--host`，输出到 `combined/`、监听 26780），对 `set_plugin.py` 加 `--profile combined`，只改所选 Host。Core 收到 Ctrl-C 或 SIGTERM 时先结束 MCP 会话再停止全部 Host；连接中的客户端不会阻塞退出。保留原始归档和旧依赖锁，升级先在新 profile 安装并验证，失败时将插件代码、依赖锁和相关数据一起恢复到匹配版本。

常见问题：

- `NoneBot plugin could not be loaded`：核对发行名与模块名，缺失依赖则将依赖并入 combined `uv.lock`。
- `ERR_MODULE_NOT_FOUND`：确认 npm 包位于 Worker 的 prepared `node_modules`，本地文件用有效的 `file:` URL，并执行了构建。
- AstrBot 缺 `main.py`：确认使用归档内部的插件目录，而不是外层带版本号目录；缺依赖则先重锁，禁止依赖运行时 lazy `pip`。
- 插件更改未生效：停止 Core、核对生成的 Host environment 和插件配置键，再启动；不要只用 CLI 的无参数模式，它不会自动加载用户插件。

未受信插件始终使用 ADR 0003 的隔离约束：镜像摘要固定、源码挂载只读、网络关闭、tmpfs 临时写入、限 CPU/内存/PID，移除全部 capabilities。样例状态可在容器退出后消失；需要持久化状态时须在受信/隔离策略中另行设计，不可把临时目录或环境隔离描述为 OS 安全边界。
