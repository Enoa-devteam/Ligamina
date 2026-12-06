# Three Host plugin installation examples

These samples install one exact plugin artifact per Host. They show the dependency owner, plugin identity, worker configuration, command or event behavior, MCP invocation, disable/restart, and data handling. They do not add plugin compatibility claims.

The samples target Linux x86_64 source checkouts with Docker Engine. The Core daemon runs on the Linux host; each third-party Host runs in a Core-managed, digest-pinned container with read-only bind mounts, no network, a read-only root filesystem, dropped capabilities, and explicit resource limits. The writable `/tmp` is a size-limited tmpfs, so demo state is intentionally ephemeral. Do not move a third-party plugin to a trusted local process to preserve its data.

Set the working directory once in every terminal that runs these commands. It defaults to the repository's ignored `.work` tree. If the checkout is on a WSL-mounted Windows drive such as `/mnt/e`, use a Linux filesystem directory instead; Docker bind mounts and file permissions can fail on the Windows drive.

```bash
export LIGAMINA_PLUGIN_INSTALL_WORK="${LIGAMINA_PLUGIN_INSTALL_WORK:-$PWD/.work/plugin-installation}"
# For a checkout under /mnt/<drive>, use this Linux-filesystem location instead:
# export LIGAMINA_PLUGIN_INSTALL_WORK="$HOME/.local/share/ligamina/plugin-installation"
```

| Host | Plugin and artifact | Sample directory | Deterministic check |
| --- | --- | --- | --- |
| NoneBot | `nonebot-plugin-autohelp==0.1.7`; module `nonebot_plugin_autohelp`; wheel SHA-256 `70faef1a7f05a42a448e4d886a4b4a58611d86260df7d6f6e2e2b9deb0e49472` | [nonebot](nonebot/) | Synthetic `help -h` event; local mock Gateway checks the reply |
| Koishi | `koishi-plugin-game-mini@0.4.3`; npm SHA-512 SRI in the lock; profile lock includes Host and `koishi` peer | [koishi](koishi/) | `猜数字 开始`, then `猜数字 结束` |
| AstrBot | `astrbot_plugin_teamup==1.0.5`; ZIP SHA-256 `f5603cb4d41293d802270b90fbaf201b84ad6852a214ee1778ec91de3611557a` | [astrbot](astrbot/) | `组队昵称 测试员` |

The exact URLs, hashes, module/package names, and profile lock paths are in [plugins.lock.json](plugins.lock.json). NoneBot autohelp is a message matcher, so it is not a command tool; its response is checked through the Core event API and a local mock Gateway. A separate self-authored `ligamina.echo` command checks the MCP path. The Koishi and AstrBot examples use an exact third-party command plus a self-authored smoke command. These tutorial results do not extend the compatibility matrix. Artifact bytes are never patched. Working copies and generated configuration belong under ignored `.work/plugin-installation/`.

## Prepare and start

Run from the repository root after installing Docker, `uv 0.12.5`, and the pinned toolchains in [development.md](../../docs/guides/development.md). Every command in the host-specific README starts from the repository root. The preparation stage verifies the downloaded release bytes and installs/builds the locked dependency profile in a restricted preparation container. It does not start a plugin. The daemon then starts the plugin only inside the isolated Worker.

```bash
python3 samples/plugin-installation/prepare.py nonebot
python3 samples/plugin-installation/prepare.py koishi
python3 samples/plugin-installation/prepare.py astrbot
python3 samples/plugin-installation/configure.py --host nonebot
```

The configure command writes a complete daemon JSON and private client credentials under `$LIGAMINA_PLUGIN_INSTALL_WORK/<host>/`, both mode 0600. The NoneBot credential file also contains the local-only mock Gateway token for `event_probe.py`; it does not connect to a bot account. Start Core with the command shown by the Host README. Run `mcp_client.py --host <host> --list`, copy an exact name returned by live `tools/list`, and pass it to `--tool`. The client checks that the name is still listed before calling it.

### Several Hosts behind one endpoint

A bot or agent usually wants one MCP endpoint for all ecosystems. Repeat `--host` to put the prepared Hosts into one daemon; each Host keeps its own isolated Worker, profile and `cmd.<host-id>.*` allow pattern:

```bash
python3 samples/plugin-installation/configure.py --host nonebot --host koishi --host astrbot
target/debug/ligamina-cli daemon --config "$LIGAMINA_PLUGIN_INSTALL_WORK/combined/daemon.json"
python3 samples/plugin-installation/mcp_client.py --host combined --list
```

The output goes to `$LIGAMINA_PLUGIN_INSTALL_WORK/combined/` and listens on `127.0.0.1:26780`; `--profile <name>` and `--port <port>` choose another directory or port. To disable or enable a sample plugin there, pass the same profile: `set_plugin.py --host koishi --profile combined disable`, then restart Core. A Host crash restarts only that Host. Stop Core with Ctrl-C or SIGTERM: it ends open MCP sessions, then stops every Host and its Worker.

## Scope and limits

- A normal `uv sync --locked` or `npm ci` is owned by its project lock. Do not install a plugin ad hoc into `hosts/nonebot` or `hosts/koishi`: a later locked sync/install restores the checked-in Host profile and removes extras. These examples use a distinct combined profile lock so Host dependencies and plugin dependencies resolve together.
- The Koishi plugin needs the `database` service; the Host's SQLite driver provides it. `LIGAMINA_KOISHI_PLUGIN_CONFIG` must be JSON keyed by the exact import specifier `koishi-plugin-game-mini`.
- NoneBot reads framework settings from its process environment and `.env` in the worker's current directory. The sample passes `LIGAMINA_NONEBOT_NICKNAMES=Bot` through the Host environment; the Host source mount is read-only. To use a `.env`, mount a separate user-owned file read-only at the worker's working directory.
- `command_tools` is disabled by default. The generated sample explicitly enables only `cmd.<sample-host>.*`; its MCP client has no platform operation grants. The NoneBot event probe grants only `send_message` for a synthetic account so the local mock Gateway can acknowledge the test reply.
- The AstrBot Host has no Dashboard lifecycle. The plugin archive has no `requirements.txt`; its native command works with default plugin settings. Host copies the plugin into the temporary AstrBot data root. Replacing a same-named target and leaving unlisted prior copies are current Host behaviors.
- The released Linux 0.1.0 single-container Compose deployment has no Docker socket and cannot start these isolated child Workers. Use a host Core with a configured Docker engine. The released Windows bundle contains NoneBot/Koishi only; native Windows third-party execution is not validated by these examples. Windows Sandbox/App Control admission remains a separate gate.
- MCP success confirms a virtual command session. It does not send a message to QQ or another platform. Use the [bot integration guide](../../docs/guides/bot-integration.md) for Gateway delivery.
