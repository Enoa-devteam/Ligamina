# 开发与验证

适用：构建、运行、诊断、安装、CI。来源：现有 scripts、lockfiles 和 acceptance；命令或工具链变化时复审。

## 启动工作会话

文档检查不安装依赖、不启动 Host、不覆写验收报告：

```powershell
pwsh -NoProfile -File init.ps1 -Mode docs
```

```bash
bash init.sh docs
```

完整验证复用已有入口，会安装锁定依赖、运行 tests/build 和真实 Core + Host smoke；Windows 还构建 bundle：

```powershell
pwsh -NoProfile -File init.ps1 -Mode full
```

```bash
bash init.sh full
```

工具链以 [Rust 配置](../../rust-toolchain.toml)、[NoneBot profile](../../hosts/nonebot/pyproject.toml)、[Koishi profile](../../hosts/koishi/package.json)、[检查入口](../../scripts/check.ps1) 为准。基线 Rust 1.97.1、CPython 3.12.14、Node 24.20.0、uv 0.12.5。保持系统默认环境，通过锁文件和项目环境安装。

NoneBot 和 AstrBot 的锁允许从 CPython 3.12.14 起的 3.12 补丁版本，供 Dependabot 解析。两个 Host 的本地默认解释器、CI 和交付仍固定 3.12.14，验收结果以实际运行的解释器为准。合成差分 fixture 单独绑定[固定测试输入](../../samples/fixtures/event-routing/single-group-reply.lock.txt)的 SHA-256，实际插件验收仍绑定执行时的 Host 或插件 profile 依赖锁。

安装用户插件时，先读[插件安装与验证指南](plugin-installation.md)，再参考对应生态的[完整源码样例](../../samples/plugin-installation/README.md)。不要把第三方包临时装进 Host 默认环境：后续 `uv sync --locked` 或 `npm ci` 会恢复该 Host 自己的锁定依赖。需要与插件依赖联合解析时，使用独立 profile 和锁，并在 Core `isolation` Worker 里运行未受信代码。

## 按改动选择检查

| 改动 | 必要验证 |
| --- | --- |
| 文档/状态/README 渲染 | `node --test scripts/evidence-hash.test.mjs`；docs 入口；如已本地安装 `harness-creator`，可补充结构审计 |
| Rust Core/CLI | cargo fmt --all -- --check、cargo test --workspace --locked；路由/生命周期改动重跑 smoke |
| NoneBot Host | uv run --locked --project hosts/nonebot --python 3.12.14 pytest -q hosts/nonebot/tests，以及 Host README 原生/Bridge/worker probes |
| Koishi Host | npm ci、npm test（在 hosts/koishi）；MCP 改动加 npm run test:mcp |
| Lab/报告 | uv run --locked --project lab --python 3.12.14 python -m unittest discover -s lab/tests -v，再运行受影响 suite；S2-10 census 改动包括 `lab.tests.test_census` |
| S2-05 原生/联邦配对 | `uv run --locked --project lab --python 3.12.14 python -m lab.baselines.run_s205`；四个既有支持版本在禁网 Linux Worker 中运行 |
| Worker 隔离策略 | `uv run --locked --project hosts/nonebot --python 3.12.14 python -m unittest lab.tests.test_workers -v`；Windows runner 另运行 `pwsh -NoProfile -File deploy/lab/check-windows-runner.ps1` |
| 目录发布物/依赖锁 | `uv run --locked --project lab --python 3.12.14 python -m lab.artifacts verify catalogs/<snapshot>` 与 `python -m lab.profiles verify catalogs/<snapshot>`；缓存根必须与生成时一致 |
| 跨语言/协议/安装 | 完整入口和双 OS CI；安装改动追加 [Windows 安装验收](../../scripts/windows-install-acceptance.ps1) / Linux容器验收 |

双平台完整检查会在 Lab 全量测试前运行 `python -m lab.automation.p7_source_audit_cache`，从冻结 catalog lock 下载并校验 P7 来源审计测试需要的精确归档，再将版本库内 hash-bound 的依赖锁副本写入外置 artifact cache。归档和依赖锁都按 SHA-256 与锁定记录核验；归档不安装或执行，下载 host 受 allowlist 限制。

CI 并行运行 `windows checks`、`linux checks`、Windows 打包安装验收和 Linux 容器构建。Windows 测试作业用 `scripts/check.ps1 -SkipWindowsBundle` 运行测试与 G1 smoke。打包作业检出同一提交，构建 release 和 bundle，再执行安装验收。Windows 安装报告在 `ci-evidence-windows-install`，双平台 smoke 报告在各自的 `ci-evidence-windows` 和 `ci-evidence-linux`。本地 `init.ps1 -Mode full` 仍包含 Windows release 和 bundle 构建。Cargo 缓存按作业、平台及工具链隔离，Cargo 和 uv 缓存由默认分支成功作业写入，供后续 PR 恢复。npm 和 uv 依赖仍从各自的锁文件安装。

The independent [AstrBot 4.29.4 acceptance profile](../plans/2026-12-03-issue-126-astrbot-4.29.4.md) has its own Host/native locks. Both OS check scripts run `lab.astrbot_profile_smoke` under that profile and upload version-bound evidence alongside the default 4.29.1 checks. Linux native/Federated campaign promotion requires separate digest-pinned Worker admission and behavioral evidence.

Windows 打包验收从 [受维护的 autohelp profile](../../samples/fixtures/windows-install/nonebot-autohelp/uv.lock) 锁定安装依赖。验收检查 [样本清单](../../samples/third-party.lock.json) 中的插件版本和 wheel SHA-256，并通过虚拟网关验证真实插件的帮助响应。更新此锁后需复跑 Windows 打包安装验收。

面向 `main` 的 PR 运行 [Dependency Review](../../.github/workflows/dependency-review.yml)。检查通过 GitHub 依赖图审查新增的 High/Critical 公告，覆盖运行、开发和未知作用域。作业仅使用只读权限，无需检出 PR 文件或安装依赖。 GitHub 将该作业设为 [main 必需检查](https://github.com/Enoa-devteam/Ligamina/rules/28383618)。npm、uv 和 Cargo 的公开 fork 验证及正常合并记录见 [验收证据](../../outputs/acceptance/dependabot-closeout-20261130.json)。PR 依赖图审查依赖 GitHub 能识别的清单与锁，外部插件缓存及运行时才解析的依赖仍由各自评估流程验证。

## 运行与诊断

```powershell
cargo build -p ligamina-cli --locked
target\debug\ligamina-cli.exe daemon --config <daemon.json>
$env:LIGAMINA_ADMIN_TOKEN = '<admin token>'
target\debug\ligamina-cli.exe status --url http://127.0.0.1:<port>
target\debug\ligamina-cli.exe doctor --url http://127.0.0.1:<port>
target\debug\ligamina-cli.exe report outputs/acceptance/t13-representative-windows-full-20261010.json
```

配置结构参考 [Linux example](../../deploy/linux/daemon.example.json)；其中占位凭证使用前替换。status/doctor 只接受 loopback 地址，管理令牌从环境读取。

安装按需读取 [Windows bundle](../../deploy/windows/README.md)、[Linux container](../../deploy/linux/README.md)。持续集成见 [CI](../../.github/workflows/ci.yml)、[代表样本工作流](../../.github/workflows/representative.yml)。

## 记录验证

记录命令、退出码、环境、commit/dirty 和证据路径。区分本机测试、托管 CI、干净安装与真实平台验收。S2-09 已对 NoneBot Linux 与 Koishi Linux/Windows 的分层 cohort 接通隔离安装和 native-load pilot；行为 fixture 尚未派发，Windows NoneBot 受 App Control 限制而保持 unknown。P4-04 新证据将 Koishi 单个 Windows Native Host case 三次通过限定为 `passed_native_scoped`；签名 CPython 3.12.10 的 NoneBot profile 则在冻结的 `pydantic-core` 扩展上收到匹配的 Enforcement Event 3077，不能记为插件失败或通过。另一次 Sandbox-only 自签名 `.pyd` 实验中，guest-local Authenticode/SignTool 验证成功但 `LoadLibrary` 仍报 Win32 4551；该轮只捕获当前策略 Event 3099，没有目标文件匹配的 3077/3089，因此 hash/activity 归因未闭合，详见 [self-signed review](../../outputs/acceptance/phase4-p404-selfsigned-code-signing-20261028/selfsigned-signature-review.json)。完整 CiTool policy inventory 仍 unknown，综合结论见 [P4-04 review](../../outputs/acceptance/phase4-p404-policy-preflight-20261028-v3.json)。重建 acceptance 时需传入完整的 NoneBot/Koishi/Linux/Windows 三份平台报告，命令见[兼容性指南](compatibility.md#s2-09-分层-pilot已完成)。

S2-04 双平台运行时探针可复跑：`uv run --locked --project hosts/nonebot --python 3.12.14 python deploy/lab/linux/probes/acceptance.py` 与 `uv run --locked --project hosts/nonebot --python 3.12.14 python deploy/lab/windows/probes/acceptance.py`。它们只运行 benign isolation probes，不下载或执行 catalog 插件；结果写入 `outputs/acceptance/phase2-workers-*-20261012.json`。

P3 Linux Worker 准入先用 `uv run --locked --project lab --python 3.12.14 python -m lab.automation preflight --platform linux --probe-report <report.json> --output <health.json>`。只有 Docker daemon、锁定镜像、主机资源余量及真实 benign probe（包含逐项 cleanup）都通过时，报告才允许 claim。Docker 不可用、probe 缺失或资源不足会退出 3 并留下 `blocked` 证据；不能用 mock 代替准入。为避免覆盖 S2 历史证据，可将 Linux probe 输出写到新路径：`uv run --locked --project hosts/nonebot --python 3.12.14 python deploy/lab/linux/probes/acceptance.py --report outputs/acceptance/phase3-p302-linux-workers-20261020.json`。Windows preflight 入口当前只会写 `not_tested` blocker。Windows host-only runtime 探针只能诊断本机解释器能否启动，不能代替 Sandbox 内低权限启动、隔离/限额和进程清理准入；App Control 拦截应保留对应 Win32 证据，不关闭策略来伪造通过。

P3-05 默认生成 20 项分层 pilot；`plan-recovery-pilot --selection-scope affected-linux --probe-semantics-version 3` 会按 P3-01 冻结身份选出全部锁定的 Linux affected entries，并把实际归档长度和 Koishi core-only Host service profile 绑定进新 manifest。示例：`uv run --locked --project lab --python 3.12.14 python -m lab.automation plan-recovery-pilot --selection-scope affected-linux --probe-semantics-version 3 --archive-cache-root <cache-root> --output <manifest.json>`。执行前仍需 `validate-recovery-pilot` 与 30 分钟内的真实 Worker 准入；Worker image 必须是本机可用且 digest 匹配的引用，必要时使用 `--nonebot-image` / `--koishi-image` 覆盖并冻结到新 manifest。v3 的缺失 Host service 会在目标插件回调前记为 `skipped/required_host_service_unavailable`；该结果是依赖归因，不是行为兼容通过。

P7 AstrBot campaign 使用非默认 runtime image 时，probe 与 preflight 必须绑定同一个本机 digest-pinned image：probe 通过 `deploy/lab/linux/probes/acceptance.py --worker-image <image@sha256:...>`，preflight 通过 `python -m lab.automation preflight --platform linux --worker-image <same-image@sha256:...> --probe-report <probe.json> --output <admission.json>`。覆盖值必须含 `@sha256:`，并与 probe 报告中的 image ref/image ID 一致；preflight 会拒绝错配。Benign probe 使用 `/usr/bin/env` 显式 entrypoint 执行探针命令，以免应用镜像默认 entrypoint 抢先处理它。每个有界 campaign executor 批次都要使用 30 分钟内的新 admission；续跑仍绑定原 plan、外置 queue、frozen census、bundle 和 runtime/cache 身份。

Linux recovery executor 从 `config/lab/phase3-automation-v1.json` 读取 `initial_linux_concurrency`，当前上限为 2 个 Worker。共享 backend circuit breaker 在并发访问下加锁；后端故障会中断 fenced run、停止新 claim，并等待已领取 attempt 收尾。恢复时继续使用原 manifest 与 SQLite queue；有过期 lease 时，必须先按精确 attempt/generation 核验 Worker 清理，再恢复派发。

`execute-recovery-pilot --queue-root <path>` 可将队列根目录放在仓库之外；默认仍为仓库 `.work/automation`。Linux executor 在 WSL 中运行时，将并发 SQLite queue 放在发行版的原生 Linux 文件系统（例如 `$HOME/.local/share/...`），不要把活动队列放在 `/mnt/<drive>`。迁移前先停掉 executor；使用 SQLite backup API 获取一致副本，核对 `quick_check`、run/manifest identity、stage counts 和逻辑内容摘要，再从副本恢复。保留原队列作为检查点；过期 fenced attempt 仍要按精确 Docker labels reconciliation，不能因迁移而重置或重试。

P3 Linux CI 分为两个入口。PR、主分支与每周的非特权自测可在任意 fork 运行：`bash scripts/phase3-linux-self-test.sh`；它只运行 Linux 可复核的契约、文档和自动化单测，不派发目录插件，并写出带日志摘要的报告。专用 Linux recovery runner 仅能由源仓库默认分支 `workflow_dispatch` 触发；仓库变量 `PHASE3_LINUX_RUNNER_ENABLED=true`、带 `ligamina-phase3` 标签的隔离 Linux runner，以及 `phase3-linux-controlled` 环境保护都必须先配置。该 workflow 不接受 PR 事件，显式拒绝 fork/ref 不匹配，权限仅 `contents: read`，并对固定 campaign 禁止并发取消。受控实验只在审核准入后执行；报告/日志及外部 evidence root 会通过 `always()` 上传。运行入口为 `bash scripts/phase3-linux-controlled-runner.sh`。这些 workflow 的静态合同可用 `node --test scripts/phase3-workflows.test.mjs` 检查；本地静态检查不代表 GitHub hosted/self-hosted runner 已实际运行。

P3 entry-bound 行为 suite 的合同和冻结身份可用 `uv run --locked --project lab --python 3.12.14 python -m lab.automation validate-behavior` 检查。它只验证 fixture/schema 和 artifact/profile 锁定，不运行插件，也不代表行为通过；执行前仍需对应 OS Worker 准入。

S2-03 的发布物和依赖锁可按 [兼容性指南](compatibility.md#发布物与依赖锁s2-03) 重跑并校验。它只读取官方元数据、下载并校验归档、解析依赖；不在宿主机执行 sdist backend 或 npm lifecycle scripts。

S2-05 配对回归见[兼容性指南](compatibility.md#当前可运行入口)。报告保留 artifact/profile/config/stimulus 指纹、每条路径结果、oracle 比较和 Worker 清理。当前 Windows Sandbox 启动前置被 App Control 阻止；不可据此声明 Windows 插件行为通过。

## Release

The [Release workflow](../../.github/workflows/release.yml) accepts semantic version tags such as `v0.1.1` only from commits already reachable from `main`. It calls the same locked CI checks used by pull requests, packages the Windows x64 bundle and Linux amd64 image, verifies component versions against the tag, and creates a GitHub Release with `SHA256SUMS`. Each release requires matching notes at `docs/releases/<version>.md`; see [the 0.1.1 notes](../releases/0.1.1.md) for artifact scope and installation links. Create and push a version tag only after its implementation is merged to the canonical default branch.
