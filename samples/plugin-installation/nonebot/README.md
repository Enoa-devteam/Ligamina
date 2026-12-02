# NoneBot: install autohelp and verify its event

**Profile:** Ligamina source checkout from the commit bound in the acceptance report; NoneBot 2.5.0; `nonebot-adapter-onebot` 2.4.6; CPython 3.12.14; Linux x86_64 isolated Worker.

**Plugin:** wheel `nonebot-plugin-autohelp==0.1.7`, installed module `nonebot_plugin_autohelp`, SHA-256 `70faef1a7f05a42a448e4d886a4b4a58611d86260df7d6f6e2e2b9deb0e49472`. The wheel also requires `logzero`; the combined `uv.lock` fixes it with the Host profile. Autohelp installs a message matcher, not an `on_command` matcher, so it will not appear in `tools/list`. The demo has no plugin-specific settings. The generated worker environment sets the framework's `COMMAND_START` to the JSON list `["/", "!"]`; the `help` response reports the effective setting as `command_start: !, /`. `LIGAMINA_NONEBOT_NICKNAMES=Bot` is Host bridge configuration, separate from the framework's `COMMAND_START` setting.

## Prepare

Run in the repository root on Linux x86_64. The `uv.lock` is the dependency authority. `prepare.py` exports the locked profile, installs only hash-checked binary wheels into an isolated Python site-packages directory inside the digest-pinned Python image, and creates a fresh `.work` profile. It downloads and verifies the original wheel separately; it does not edit that artifact.

```bash
python3 samples/plugin-installation/prepare.py nonebot
python3 samples/plugin-installation/configure.py --host nonebot
cargo build --locked -p ligamina-cli
```

Resulting layout:

```text
hosts/nonebot/                         # read-only Host source mount
samples/plugin-installation/nonebot/  # pyproject.toml + uv.lock
.work/plugin-installation/artifacts/nonebot-autohelp.whl
.work/plugin-installation/profiles/nonebot/site-packages/
.work/plugin-installation/nonebot/daemon.json  # default location; generated secrets, mode 0600
.work/plugin-installation/nonebot/client.env   # default location; MCP token, mode 0600
```

When `LIGAMINA_PLUGIN_INSTALL_WORK` is set, substitute that directory for the default `.work/plugin-installation` path above and below.

The Worker config uses `trust: untrusted`, the Python image digest in [runtime-images.lock.json](../runtime-images.lock.json), read-only mounts for Host source, contracts and locked dependencies, `network: none`, and a 512 MB `/tmp` tmpfs. No Python executable from the Windows bundle is implied by this Linux source sample.

## Start, discover, call

Terminal 1:

```bash
target/debug/ligamina-cli daemon --config "$LIGAMINA_PLUGIN_INSTALL_WORK/nonebot/daemon.json"
```

Terminal 2, from the repository root:

```bash
set -a
source "$LIGAMINA_PLUGIN_INSTALL_WORK/nonebot/client.env"
set +a
python3 samples/plugin-installation/mcp_client.py --host nonebot --list
```

Autohelp is an event matcher, so it is expected to be absent from the command list. Verify it through the event route; a local mock Gateway acknowledges the generated `send_message` operation and prints the plugin's actual help text. This receipt is a local test result, not QQ delivery.

```bash
python3 samples/plugin-installation/nonebot/event_probe.py
# Confirm the framework setting loaded from the generated worker environment:
python3 samples/plugin-installation/nonebot/event_probe.py --message help --expect 'command_start: !, /'
# Copy the exact self-authored fixture tool name from tools/list:
python3 samples/plugin-installation/mcp_client.py --host nonebot \
  --tool '<exact ligamina.echo tool name from tools/list>' --arguments 'hello'
```

The default event probe expects output containing `usage: help [-h]`; the second checks the effective `COMMAND_START` value. The MCP fixture call returns `HELLO`. The client uses the private Bearer token from the generated file; the daemon binds loopback and explicitly allows only this Host's commands. The generated Gateway entry is a local-only test fake, not a real platform connection.

## Stop, upgrade, roll back

Stop Core, then disable just the third-party module:

```bash
python3 samples/plugin-installation/set_plugin.py --host nonebot disable
target/debug/ligamina-cli daemon --config "$LIGAMINA_PLUGIN_INSTALL_WORK/nonebot/daemon.json"
```

After restart, `python3 samples/plugin-installation/nonebot/event_probe.py --expect-absent` should confirm the event produces no reply, while the self-authored `ligamina.echo` command remains in `tools/list` and still returns `HELLO`. Stop Core before editing generated daemon JSON or swapping a profile; there is no hot reload. Re-enable with `python3 samples/plugin-installation/set_plugin.py --host nonebot enable`.

To upgrade, review the new wheel and its exact SHA-256, update `pyproject.toml` and regenerate/commit the combined `uv.lock`, then prepare a new profile directory. Keep the old wheel identity and lock for rollback. Do not run `uv pip install` in `hosts/nonebot`; that Host's lock does not own the sample plugin, so a later `uv sync --locked` removes an ad hoc install. The sample's own `uv.lock` is the owner and reproduces both Host and plugin dependencies.

## Troubleshoot

- `NoneBot plugin could not be loaded` or a missing module: compare distribution name `nonebot-plugin-autohelp` with import name `nonebot_plugin_autohelp`; check that the Worker environment includes the profile's `site-packages` in `PYTHONPATH`.
- Import error for `logzero`: the combined profile install did not finish. Re-run `prepare.py nonebot`; do not install an unpinned package into the Host environment.
- Autohelp missing from `tools/list` is expected because it registers an event matcher. Use `event_probe.py`; do not infer behavior from plugin load or command discovery alone.
- To use a NoneBot `.env`, its path is relative to the Worker current directory (`/opt/ligamina/hosts/nonebot` here). The source mount is read-only; mount a separate user-owned `.env` file at that path or pass its non-secret settings through the Host environment in daemon JSON.
- Config edits do not take effect until Core restarts the Worker. Keep credentials and user data out of reports.
