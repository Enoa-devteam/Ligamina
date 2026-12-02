# AstrBot: install and verify teamup

**Profile:** Ligamina source checkout from the commit bound in the acceptance report; AstrBot 4.29.1; CPython 3.12.14; Linux x86_64 isolated Worker. AstrBot is not in the Ligamina 0.1.0 Windows bundle or Linux image; use the source Host profile.

**Plugin:** original AstrBot Marketplace ZIP for `astrbot_plugin_teamup` 1.0.5. The archive SHA-256 is `f5603cb4d41293d802270b90fbaf201b84ad6852a214ee1778ec91de3611557a`; the archive's metadata reports `v1.0.5`. It contains `main.py`, `metadata.yaml`, `_conf_schema.json`, and no `requirements.txt`. The dependency owner is `astrbot/uv.lock` for the framework/Host plus `plugins.lock.json` for this plugin archive. The demo command uses default plugin settings; no Dashboard starts in the Ligamina lifecycle.

The archive metadata says `v1.0.5`, while the `@register` decorator in its unchanged `main.py` says `1.0.4`. This sample binds the raw archive identity and hash; do not treat the internal declaration as the release version.

## Prepare

Run in the repository root on Linux x86_64. The artifact downloader checks the original ZIP before extracting its files unchanged to `.work`. The locked AstrBot profile includes a separate `build` dependency group with `setuptools==84.2.1` and `wheel==0.46.2`. The pinned `aiocqhttp` release has no wheel, so its hash-checked sdist is built in the digest-pinned Python preparation container with `--no-build-isolation` and only those locked build tools. The container has network access for pinned package downloads, no Docker socket or capabilities, a read-only root, a non-root user, and explicit resource limits. It does not start AstrBot or import the plugin.

```bash
python3 samples/plugin-installation/prepare.py astrbot
python3 samples/plugin-installation/configure.py --host astrbot
cargo build --locked -p ligamina-cli
```

Resulting layout:

```text
samples/plugin-installation/astrbot/pyproject.toml + uv.lock
.work/plugin-installation/artifacts/astrbot-teamup.zip  # default location; original bytes
.work/plugin-installation/astrbot/plugins/astrbot_plugin_teamup/
.work/plugin-installation/profiles/astrbot/site-packages/
.work/plugin-installation/astrbot/daemon.json          # default location; generated secrets, mode 0600
```

When `LIGAMINA_PLUGIN_INSTALL_WORK` is set, substitute that directory for the default `.work/plugin-installation` path below.

The Host requires `main.py` (or `<directory-name>.py`) and `metadata.yaml`. It copies the selected plugin directories to `<LIGAMINA_ASTRBOT_DATA_DIR>/data/plugins/<directory-name>` before import. On Linux, `LIGAMINA_ASTRBOT_PLUGINS` uses colon separators; on Windows the Host uses semicolons. Here the source tree is read-only and `LIGAMINA_ASTRBOT_DATA_DIR` points under the Worker `/tmp` tmpfs. Host logs go to stderr; stdout remains the worker protocol. AstrBot's full lifecycle takes longer to initialize than the other samples, so the generated config gives it a 120-second startup timeout. Built-in metadata lookups can log network errors under `network: none`; the tested plugin command still works without network access.

## Start, discover, call

Terminal 1:

```bash
target/debug/ligamina-cli daemon --config "$LIGAMINA_PLUGIN_INSTALL_WORK/astrbot/daemon.json"
```

Terminal 2:

```bash
set -a
source "$LIGAMINA_PLUGIN_INSTALL_WORK/astrbot/client.env"
set +a
python3 samples/plugin-installation/mcp_client.py --host astrbot --list
```

Copy the exact `组队昵称` tool name returned by `tools/list`. The plugin declares `nickname` as a structured parameter; call it using that exact tool name:

```bash
python3 samples/plugin-installation/mcp_client.py --host astrbot \
  --tool '<exact 组队昵称 tool name from tools/list>' \
  --arguments-json '{"nickname":"测试员"}'
python3 samples/plugin-installation/mcp_client.py --host astrbot \
  --tool '<exact ligamina_echo tool name from tools/list>' --arguments 'hello'
```

The third-party tool should return “已设置昵称：测试员”; the self-authored fixture should return `HELLO`. Existing P6/P7 behavior reports bind this exact plugin artifact and their own test cases; the tutorial invocation is separately recorded and does not expand the support matrix. AstrBot copies the unmodified plugin into the temporary data root. This plugin writes `data/teamup/state.json`; the config, SQLite files, copied code, and plugin state are ephemeral in this sample's tmpfs Worker.

## Stop, upgrade, roll back

Stop Core, disable the third-party directory, and restart:

```bash
python3 samples/plugin-installation/set_plugin.py --host astrbot disable
target/debug/ligamina-cli daemon --config "$LIGAMINA_PLUGIN_INSTALL_WORK/astrbot/daemon.json"
```

The teamup tool should disappear while `ligamina_echo` remains. Re-enable with `python3 samples/plugin-installation/set_plugin.py --host astrbot enable`. AstrBot replaces a same-named copied plugin directory on each startup; removing a directory from `LIGAMINA_ASTRBOT_PLUGINS` does not delete an older copied directory. The sample starts with an empty tmpfs data root each time, so no stale copy survives this tutorial run. In a persistent AstrBot deployment, separately review `<data>/data/plugins`, plugin config, and user data before removal or rollback.

For an upgrade, verify and stage a new original archive into a new profile, record its version and SHA-256, resolve any declared `requirements.txt` jointly with the Host profile, then point a new daemon config at that profile. Keep the old archive, lock, config, and matching data backup for rollback. Never allow AstrBot's lazy `pip` installer to resolve missing untrusted plugin dependencies at runtime; preinstall the combined locked profile first. The current untrusted isolation contract allows read-only bind mounts plus tmpfs only, so persistent writable plugin data is not provided by this sample.

## Troubleshoot

- `AstrBot plugin directory has no main.py`: the archive root contains a version/commit suffix. The downloader safely extracts its contents under the runtime slug `astrbot_plugin_teamup`; verify both required entry files exist.
- Plugin not discovered: confirm the environment value contains the full source directory and uses the worker OS's path separator. Inspect stderr for AstrBot's plugin-manager load failure.
- Missing dependency: this archive has no `requirements.txt`. If another release declares requirements, merge exact versions with the Host's `uv.lock` before execution; do not let AstrBot install them lazily.
- Plugin directory unexpectedly reappears: the Host copies each listed source at startup. Removing the source list does not clean pre-existing copies from a persistent data directory.
