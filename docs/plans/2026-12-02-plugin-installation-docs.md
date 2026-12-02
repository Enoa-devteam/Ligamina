# 三生态插件安装说明补齐计划

日期：2026-12-02。任务：DOC-INSTALL / feat-080。状态：源码教程已实施；发布路径验收保持 blocked。

## 目标与完成边界

让首次使用者能按文档完成 NoneBot、Koishi、AstrBot 插件的获取、依赖安装、配置、Host 加载、命令调用、停用及升级回退，并知道每一步如何判断结果。

本任务交付安装指南、可复用配置示例和复现证据。以现有 Core/Host 接口为依据；新增插件管理器、安装 CLI、热加载、AstrBot 发布包和框架升级另立任务。若完整步骤依赖当前没有的能力，先记录缺口和适用路径，不把拟议命令写成现有功能。

## 已核对的现状与缺口

| 位置 | 当前事实 | 需补齐的说明 |
| --- | --- | --- |
| 根 README 与 [开发指南](../guides/development.md) | 有 Core/Host 构建和依赖安装入口 | 安装框架之后，如何安装并启用用户选择的插件 |
| [NoneBot Host](../../hosts/nonebot/README.md) | `LIGAMINA_NONEBOT_PLUGINS` 接收逗号分隔的可导入模块名，逐个调用 `nonebot.load_plugin` | 发布包名与模块名、实际解释器/环境、插件配置来源、额外依赖和加载失败定位 |
| [Koishi Host](../../hosts/koishi/README.md) | 原生动态 import；插件配置以完整 import specifier 为键 | npm 包安装位置、Node 解析路径、精确版本、文件 URL、服务依赖和 JSON 转义 |
| [AstrBot Host](../../hosts/astrbot/README.md) | 原生无 Dashboard 生命周期；插件目录按 `os.pathsep` 分隔并复制到数据根下 | 归档目录结构、requirements 预安装、配置落点、Windows/Linux 分隔符、目录复制及清理行为 |
| [0.1.0 发布说明](../releases/0.1.0.md) | Windows x64 bundle、Linux amd64 image 均只包含 NoneBot/Koishi | 发布包与源码安装路径的差异；AstrBot 使用源码路径 |
| [Bot 与 Agent 接入](../guides/bot-integration.md) | 说明 MCP 与 Gateway 接入 | 接入前已正确安装插件的前置步骤及跳转 |

现有 [三 Host 现场配置生成器](../../lab/field/three_host_config.py) 含固定机器路径、外置 bundle 和历史镜像摘要；可作为隔离配置的实现参考，不能直接当作新用户安装入口。

## 文档与示例组织

1. 新增 `docs/guides/plugin-installation.md`，作为中文用户入口，控制在指南 150 行预算内：选择安装路径、共同准备、三生态步骤导航、验证层次、停用/升级和排错索引。
2. 三个 Host README 各自维护生态专有操作：完整命令、目录树、配置、预期输出和失败处理。共同规则链接主指南，避免复制多份配置合同。
3. 在 `samples/plugin-installation/` 放可复制的示例配置和必要的依赖清单/锁。每个示例标明运行目录、操作系统、源码版本、插件版本/摘要、Host profile 和适用模式；生成的密钥与用户数据留在忽略的工作目录。
4. 根中英文 README、`docs/README.md`、开发指南、接入指南及部署 README 增加导航；发布说明只补对应版本的适用边界与指南链接。

上述路径为计划产物，实施时创建。现有入口与合同仍是配置字段的依据。

## 每个生态必须回答的问题

| 生态 | 安装与依赖 | 启用与配置 | 生命周期与常见错误 |
| --- | --- | --- | --- |
| NoneBot | 精确 wheel/包版本与摘要；安装到 Worker 使用的 Python 环境；本地插件的导入路径；插件额外依赖如何与 Host 锁共同固定 | 区分发行包名和 import 模块名；`LIGAMINA_NONEBOT_PLUGINS`；核对 `nonebot.init` 的环境/.env 读取及工作目录，给一个确有配置项的示例 | 模块不存在、依赖冲突、缺配置、依赖其他插件/服务；停用模块后重启，保留/移除数据分别说明 |
| Koishi | 精确 npm 包与 lock；安装目录与 Worker 动态 import 解析位置；本地 JS/TS 插件需要的构建步骤 | `LIGAMINA_KOISHI_PLUGINS`；配置键必须与 specifier 一致；`file:` URL；数据目录、依赖服务与权限 | ESM/CJS 导出、无法解析模块、缺服务、配置 JSON 错误；停用、重启、锁定升级与回退 |
| AstrBot | 固定原始归档版本/commit/摘要；确认插件根目录、入口和 metadata；将 requirements 与 Host 约束共同解析并在运行前安装 | `LIGAMINA_ASTRBOT_PLUGINS` 在 Windows 用分号、Linux 用冒号；`LIGAMINA_ASTRBOT_DATA_DIR`；核实原生插件配置文件的生成与修改方法 | 同名目录会被替换；未再列出的既有副本不会由复制循环自动删除；区分插件代码、配置与数据；缺依赖、唤醒前缀、平台限制、LLM 禁用等 |

安装命令必须说明依赖锁的所有者与存放位置，实测后续 `uv sync --locked` / `npm ci` 是否会移除额外安装的插件。不得只给一次临时安装成功的命令。多个插件放入同一 Host 前需合并解析依赖；冲突时说明拆分 Host/profile 的现有方式。

## 安装路径与隔离要求

| 路径 | 应交付的说明 | 限制与验收条件 |
| --- | --- | --- |
| 源码：三生态 | 固定 checkout、工具链、独立依赖 profile、目录布局、完整 daemon 配置、启动与调用 | 三生态主教程均需能从新目录复现；自写 fixture 用于说明 Host 机制，第三方样例另记精确版本证据 |
| Windows 0.1.0：NoneBot/Koishi | 明确受管理运行时路径、用户插件/profile 位置、配置实际启动的解释器/Node、版本切换后的处理 | 区分 Windows Core 经 WSL/Docker 启动隔离 Worker 与原生 Windows Sandbox；原生第三方执行仅在已获准边界内验证，App Control 阻塞如实保留 |
| Linux 0.1.0：NoneBot/Koishi | 明确依赖在准备/构建阶段固定；运行镜像、只读挂载与可写数据位置 | 现有单容器部署不挂 Docker socket，不能直接把它当作可启动隔离子容器的运行方式；先核实宿主 Core + 隔离 Worker 路径，缺少路径时明确限制 |

按照 [ADR 0003](../adr/0003-host-trust-and-isolation.md) 区分可信自写/已审阅插件与未受信目录插件。第三方示例使用 Core 的 `trust: untrusted` 与 `isolation`，提供镜像摘要、只读输入挂载、可写临时目录、资源限制和禁网运行步骤。获取发布物/准备依赖与运行阶段分别写清；不提供绕过宿主策略或改动原始插件的安装捷径。

所有完整配置都应明确 `program`/`args`/`current_dir`/`environment` 或 `isolation` 的适用位置，使用当前 schema。示例不能依赖历史实验的私人路径、缓存和凭据。

## 执行顺序与交付

本特性内按下表串行推进，实施开始时将 feat-080 标记为 `in-progress`。

| 步骤 | 工作 | 产物及退出条件 | 依赖 |
| --- | --- | --- | --- |
| D1 事实清单 | 追踪三个 lifecycle/worker、Core 启动配置、部署脚本和依赖锁；核实配置读取、文件解析、数据写入与停用方式 | 版本/路径/配置来源清单；选定三个第三方演示插件及其既有证据；列出适用与 blocked 路径 | feat-079 已完成 |
| D2 可复现样例 | 为三生态准备精确依赖、完整配置、启动命令、一次有确定预期的命令和停用/恢复操作 | `samples/plugin-installation/`；不使用现有机器缓存作为隐含前提；插件保持原始发布物 | D1 |
| D3 编写指南 | 先写三生态操作，再写总入口及 Windows/Linux 差异；补配置和排错对照 | 主指南与三个 Host README 覆盖下方验收清单；命令均注明目录与 shell | D2 |
| D4 按教程复跑 | 从新目录逐条执行依赖准备、加载、MCP 调用、停用/恢复；按适用路径验证 Windows/Linux | 命令、退出码、环境、摘要、预期/实测与清理结果；阻塞保留原始原因 | D3 |
| D5 导航与收尾 | 增加入口链接，检查预算和文档漂移，更新 feature/progress/handoff | 文档门禁通过；证据完整；全部必要验收通过才标 done | D4 |

演示优先从已验收的 NoneBot/Koishi 精确样本与 AstrBot 已有 tool fixture 中选择；先确认其当前依赖可复现、命令结果可判定，再冻结具体名单。自写 smoke、第三方加载、第三方行为验证分别记录；安装教程不扩大支持名单。

## 验收清单

- 每个生态都能回答“下载什么、安装在哪里、配置放哪里、启动哪个进程、怎样确认已可用、怎样移除/回退”。
- 至少三套完整示例，三生态各一套；包含真实目录布局与 daemon Host 配置，配置中的密钥由本地生成或填写，不进入报告。
- 三生态均验证：依赖安装、Host active、插件命令发现、一次符合预期的 MCP 调用；对没有可发现命令的插件说明如何验证其对应事件/服务能力。
- 以实际 `tools/list` 返回的名称调用工具，说明 command_tools 默认关闭、allow 与客户端认证；单独启动无参数 CLI 不会自动加载用户插件。MCP 成功只证明虚拟会话调用，平台投递另按 Gateway 指南执行。
- 每生态至少复核一个缺包/缺依赖或错误配置场景，给出可识别症状与修复方法；发现、加载和行为结果分别记录，unknown/skipped 不提升为 passed。
- 停用并重启后不再暴露对应命令，其他插件仍可用；升级失败可恢复旧代码/依赖及其匹配数据。AstrBot 特别验证复制目录残留与数据保留。
- Windows/Linux 路径、引号、URL、分隔符和写权限均有明确示例与验证状态；必要路径阻塞时任务保留 blocked，不把未经执行的命令标成通过。
- README/指南链接和预算检查通过；精确插件版本、发布物哈希、Host/锁、OS 与行为用例进入验收证据。

## 验证和证据

实施起点为 main@604dd69；同一工作区已有的 `.claude/` 与 P7 证据保持原状。启动基线 `bash init.sh docs` 退出 0：32 documents、948 local links、17 indexed historical Markdown、78 features。实施依次按 D1–D5 推进，命令输出及后续证据保存在本计划与单独 acceptance report 中。

实施阶段采用以下验证：

1. 文档：`bash init.sh docs`；Windows 对应 `pwsh -NoProfile -File init.ps1 -Mode docs`；`node --test scripts/evidence-hash.test.mjs`；`git diff --check`。
2. 教程：三套实际安装/加载/命令调用/停用恢复流程，在新目录及符合准入条件的隔离边界执行；记录精确命令和输出。复用现有 Worker/Host/MCP 探针，不以全目录扫描替代教程验证。
3. 若 D1 发现运行时缺陷，单独记录 scope 和 baseline，再按 [开发指南](../guides/development.md) 运行受影响检查；涉及安装代码时执行对应平台安装验收与必要 CI。
4. 建议实施证据为 `outputs/acceptance/plugin-installation-docs-<date>.json` 及 SHA-256 sidecar，保存来源、锁摘要、步骤结果、边界与未验证项；不覆盖历史实验报告。

当前路径状态：Linux 源码 Core + digest-pinned Docker Worker 可运行；0.1.0 Linux 单容器不能启动受限子 Worker，Windows bundle 原生第三方 Worker 仍受 Sandbox/App Control admission 阻塞。发布路径按此限制描述，不得宣称已验证。

## 实施记录

### D1 事实清单（2026-12-02）

- Core 读取 daemon JSON 中每个 Host 的 `program`、`args`、`current_dir`、`environment`；这些配置直接启动本机子进程，只适用于自写或已审阅的可信插件。第三方插件必须使用 Core `isolation`，image 固定为摘要，挂载只读、数据仅通过单独可写临时挂载提供，网络固定为 none；隔离字段与本机命令字段不能并用（ADR 0003）。
- NoneBot 锁为 2.5.0 + OneBot adapter 2.4.6；Host 调用 `nonebot.init(driver="~fastapi", nickname=...)`，从启动进程环境及当前目录 `.env` 读取框架配置，之后依 `LIGAMINA_NONEBOT_PLUGINS` 的逗号分隔 import module 调用 `nonebot.load_plugin`。冻结 `nonebot-plugin-autohelp==0.1.7`：模块 `nonebot_plugin_autohelp`；wheel SHA-256 `70faef1a7f05a42a448e4d886a4b4a58611d86260df7d6f6e2e2b9deb0e49472`；`logzero` 与 Host 依赖纳入独立示例 uv lock。它注册 message matcher，不是命令 matcher，因此通过 `/v1/events` + 本地 mock Gateway 验证 `help -h` 行为，MCP 命令由独立 self-authored smoke fixture 覆盖。框架设置 `COMMAND_START=["/","!"]` 经 Worker 环境传入并由插件 `help` 输出验证；样例 Host 源码挂载只读。
- Koishi 锁定 Host `@koishijs/core==4.18.11` 与 SQLite driver 4.7.0；worker 用原生 `import(specifier)` 加载插件，配置对象按同一个完整 specifier 键控，数据写入 `LIGAMINA_KOISHI_DATA_DIR/koishi.sqlite`。示例冻结 `koishi-plugin-game-mini@0.4.3`，registry tarball 的 SHA-512 SRI 与 `samples/third-party.lock.json` 一致；需要 `database` 服务，示例关闭海龟汤、随机自动操作和积分榜，仅运行可重复的开始/停止路径。
- AstrBot 锁定 4.29.1；Host 要求插件目录含 `main.py`（或同名入口）及 `metadata.yaml`，按当前 OS `os.pathsep` 拆分目录后复制到 `<LIGAMINA_ASTRBOT_DATA_DIR>/data/plugins/<目录名>`。复制前会递归删除同名目标；不在当前列表中的旧目录不会因此删除。AstrBot 在该数据根生成 `data/`、`cmd_config.json` 和 SQLite；无 Dashboard 生命周期。示例冻结原始 teamup 1.0.5 ZIP，SHA-256 `f5603cb4d41293d802270b90fbaf201b84ad6852a214ee1778ec91de3611557a`；归档含 `main.py`、`metadata.yaml` 和 `_conf_schema.json`，无 `requirements.txt`；`metadata.yaml` 声明 v1.0.5，而未修改 `main.py` 的 `@register` 声明 1.0.4，示例以归档及 SHA 锁定身份。AstrBot 隔离初始化需要较长启动时间，样例设置 120 秒；禁网环境中的内建 metadata 请求可能报网络错误但不阻止样例插件工具调用。已有 P6/P7 证据仅限其锁定 Host / artifact / 用例，不代表发布包包含 AstrBot 或广泛兼容。
- D1 选择：NoneBot `nonebot-autohelp`、Koishi `koishi-game-mini`、AstrBot `astrbot_plugin_teamup`。锁定来自公开原始归档及版本库锁文件，不把本机缓存、私有配置或历史机器绝对路径当作教程前提。Windows 原生第三方 Worker 仍受 App Control 准入限制；Linux 0.1.0 单容器无 Docker socket，不能由 Core 再启动隔离子 Worker。D2 以宿主 Core + 独立摘要锁定 Docker Worker 组织源码教程；发布路径仍保持 blocked。

### D2 可复现样例（2026-12-02）

- 新增 `samples/plugin-installation/`，以 `plugins.lock.json` 绑定三个原始发布物 URL/版本/摘要、Host profile 与锁文件摘要，以 `runtime-images.lock.json` 绑定 Linux x86_64 Python 3.12.14 和 Node 24.20.0 digest 镜像。原始插件归档逐字节保留；生成的 profile、daemon 配置、令牌和临时数据均在工作树外或忽略的 `.work`。
- `prepare.py nonebot` 使用独立 `uv.lock` 安装 39 个锁定分发包并校验原始 wheel；初始 `prepare.py koishi` 使用 `npm ci` 安装 234 个包并完成 TypeScript build；`prepare.py astrbot` 使用独立 AstrBot `uv.lock` 和锁定 build 组构建无 wheel 的 `aiocqhttp` sdist。三条命令均退出 0。PR Dependency Review 后，Koishi 样例 lock 更新至 `koa-body@8.0.1` / Zod 4.6.7，现安装 236 个锁定包并重新构建通过，见下方依赖审查跟进。准备容器只联网获取依赖，不挂 Docker socket，不加载/运行插件。
- `configure.py --host <name>` 生成完整当前 schema daemon 配置与 0600 私密凭据，Core 只在 `trust: untrusted`、禁网、digest 锁定 Worker 中运行第三方代码；三 Host 样例均在 Linux 源码 Core 路径使用。NoneBot 事件探针与 MCP 客户端在样例目录内，Koishi/AstrBot 使用同一精确工具名检查 MCP 的小客户端。
- 每份 Host 样例给出目录布局、依赖锁所有者、准备与启动命令、行为预期、停用/升级回退与错误症状；sample profile 不扩展兼容矩阵声明。D2 通过，D3 继续撰写用户指南和项目导航。

### D3 编写指南（2026-12-02）

- 新增 [插件安装与验证指南](../guides/plugin-installation.md)，54 行，覆盖源码样例的 Linux 运行范围、发布包差异、信任/隔离要求、依赖锁所有权、三 Host 操作索引、MCP 与 Gateway 行为边界、停用和回滚要点；不复制各生态的完整命令。
- 扩展三个 Host README：NoneBot 解释发行名/模块名、框架环境与 `.env`；Koishi 解释 specifier、`file:` 导入和服务依赖；AstrBot 解释归档目录/入口、OS 分隔符、复制/残留规则、插件数据和懒安装风险。完整命令和预期放在 `samples/plugin-installation/<host>/README.md`。
- NoneBot 的用户样例经复跑确认 `COMMAND_START=["/","!"]` 在插件 `help` 输出中显示为 `command_start: !, /`；移除对空 `nickname` 的不实断言，`LIGAMINA_NONEBOT_NICKNAMES` 标注为 Host bridge 配置。D3 内容完成；入口链接与文档门禁留在 D5。

### D4 按教程复跑（2026-12-02）

- 在 WSL2 Linux x86_64 / Docker Engine 29.1.3 上准备三个锁定 profile，分别使用 `python3 samples/plugin-installation/prepare.py nonebot|koishi|astrbot`，全部退出 0。Core 启动每个 digest-pinned `trust: untrusted` Worker 后，按样例调用插件并以 exact live `tools/list` 名称调用 MCP；NoneBot 事件 matcher 通过 `/v1/events` 和本地 mock Gateway 验证。三者均停用插件并重启：第三方插件的行为/工具消失，自写 `ligamina.echo` 仍可用。
- 每个 Host 另用错误模块/包/目录复核加载失败：NoneBot `NoneBot plugin could not be loaded: nonebot_plugin_autohelpp`；Koishi `Cannot find package 'koishi-plugin-missing' ...`；AstrBot `AstrBot plugin directory has no main.py: /opt/ligamina/plugins/missing-plugin`，Core 均以 exit 1 报出。正向调用、停用恢复、错误结果与精确名称见 [完整验收记录](../../outputs/acceptance/plugin-installation-docs-20261202.json)。
- Worker 边界 10 项探针通过且 cleanup 全部 confirmed，Linux admission 为 admitted；报告和摘要另见 [probe](../../outputs/acceptance/plugin-installation-linux-worker-probe-20261202.json) 与 [admission](../../outputs/acceptance/plugin-installation-linux-admission-20261202.json)。最终 `bash init.sh docs` 通过（34 documents / 992 links / 17 historical Markdown / 79 features）；`node --test scripts/evidence-hash.test.mjs` 4/4 通过，Python 样例编译和 `git diff --check` 通过。
- Windows 原生 Sandbox/App Control Worker 与 Linux 0.1.0 单容器下的子 Worker 未执行，分别因 admission 未开放、Compose 不挂载 Docker socket；不把这两条路径标为通过。AstrBot 也不在 0.1.0 发布包中。源码教程的三生态实测通过，但受计划的路径验收条件约束，整体 feat-080 保持 blocked。

### D5 导航与收尾（2026-12-02）

- 根 README 中英文版、`docs/README.md`、开发指南、Bot 接入指南、Windows/Linux 部署说明和 0.1.0 发布说明均链接主指南或源码样例，并准确描述发布包限制。
- feature、progress 与 session handoff 记录教程范围、运行证据、门禁结果和 release-path 阻塞。D1–D5 的代码/文档/证据按阶段提交；没有更改 runtime，也没有把 unknown、未执行或 blocked 的路径写成通过。
- 最终状态：指南、样例与 Linux 源码路径实测完成；由于 Windows 原生 Worker admission 与 Linux 0.1.0 Compose 子 Worker 路径仍 blocked，`feat-080` 不满足“全部必要路径通过”条件，状态保留 blocked。解阻需要另行实现/准入相应发布运行路径并执行计划所列验收。

### PR 依赖审查跟进（2026-12-02）

- PR #134 的 Dependency Review 首次运行发现新 AstrBot build group 中 `wheel==0.45.1` 命中 [GHSA-8rrh-rw8j-w5fx](https://github.com/advisories/GHSA-8rrh-rw8j-w5fx)；advisory 标明 `<=0.46.1` 受影响、`0.46.2` 修复。已将仅用于准备阶段的 build group 固定为 `setuptools==84.2.1`、`wheel==0.46.2`，profile lock SHA-256 更新为 `195429151c6fa36a26685e62d5efdfa0264fb1088a04de2875299939a470d14e`。
- 更新锁后重新运行 `python3 samples/plugin-installation/prepare.py astrbot` 退出 0；`aiocqhttp` 与 `jieba` 两个 sdist 均构建成功。启动隔离 AstrBot 并通过实际 `tools/list` 返回的工具调用 `组队昵称`，结果 `已设置昵称：复测员`；生成凭据、数据和容器均清理。该改动只更新准备阶段 build 工具，不改 Host runtime profile 或第三方插件原始归档。PR CI 在新 head 上重新审查。
- 第二次 Dependency Review 在 Koishi combined profile 中发现 `koa-body@6.0.1` 带入 `zod@3.25.76`，命中 [GHSA-mrhx-c7xc-m3w5](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5)（`<4.6.6` 受影响）。样例 profile 现将传递依赖覆写为 [koa-body 8.0.1](https://github.com/koajs/koa-body/blob/v8.0.1/package.json)，其 manifest 使用 `zod ^4.5.4`；样例 Node 24.20.0 满足 v8 的运行版本要求。新的 lock SHA-256 为 `645d51e93b340c649e0842d8a1239eec73e6cd6dc89a43a3a174e96439940a44`，profile 中无 Zod 3.25.76。
- 修复后 `prepare.py koishi` 退出 0（236 packages、TypeScript build 通过）；Core ready，精确 live MCP 工具的猜数字开始/停止行为通过，缺包错误复核仍以 exit 1 报出相同可识别错误。此 override 只存在于用户样例 combined profile，不改变 `hosts/koishi` 的运行时锁。后续提交 `1c94a71` 的第三次 Dependency Review 通过，PR 六项必需检查全绿。
- 本轮收尾门禁：`bash init.sh docs` 通过（34 documents / 994 local links / 17 indexed historical Markdown / 79 features / 0 failures）；`node --test scripts/evidence-hash.test.mjs` 4/4 通过；样例 Python 编译、报告 SHA-256 sidecar 与 `git diff --check` 通过。Koishi lock 与 profile 摘要匹配，锁内为 `koa-body@8.0.1`、Zod 4.6.7，未含 Zod 3.25.76。
- PR #134 新 head 的 [CI run 46802566099](https://github.com/Enoa-devteam/Ligamina/actions/runs/46802566099) 与 [Dependency Review run 46802566118](https://github.com/Enoa-devteam/Ligamina/actions/runs/46802566118) 均通过；windows checks、linux checks、Windows packaging/install acceptance、Linux container build、Linux contracts/automation regressions 与 Dependency Review 共 6 项全部成功。
