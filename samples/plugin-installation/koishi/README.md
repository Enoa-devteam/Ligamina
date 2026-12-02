# Koishi: install and verify game-mini

**Profile:** Ligamina source checkout from the commit bound in the acceptance report; `@koishijs/core` 4.18.11; `@minatojs/driver-sqlite` 4.7.0; Node 24.20.0; Linux x86_64 isolated Worker.

**Plugin:** `koishi-plugin-game-mini@0.4.3`, registry archive SHA-256 `e15d698285ca47c7b1e546173510fae1bb4e865483033e6f358b7aa6ef31939e`, SRI `sha512-kTovHhKSP9N8gvk1iVjTfA2tYZRji2roxy1vQrvhzw92xs+Y1zduOUVURVtPe18duxDShchrQyGuILJpEKooqA==`. The combined `package.json` / `package-lock.json` includes the Host libraries, the `koishi` peer at 4.18.11, and the plugin. The plugin injects `database`; the Host's SQLite driver provides it. The config disables turtle soup and random group play, then uses a deterministic number-guess start/stop path. Koishi still lists the disabled `海龟汤` command; this sample discovers it but does not call it.

## Prepare

Run in the repository root on Linux x86_64. The preparation script copies the checked-in Host source into a fresh `.work` project, performs `npm ci --ignore-scripts` against the combined lock, and compiles the Host. The plugin package is already published with `lib/`; its package build script is not run. A separate download verifies the original npm archive's SHA-256 and SRI.

The combined profile overrides Koishi's transitive `koa-body` 6.x with `koa-body@8.0.1`. This release supports Node 22+ and depends on Zod 4; the sample uses Node 24.20.0 and pins the patched Zod version in its lock. The override keeps the existing Koishi Host/profile release unchanged while avoiding Zod 3.25.76 pulled by `koa-body@6.0.1`.

```bash
python3 samples/plugin-installation/prepare.py koishi
python3 samples/plugin-installation/configure.py --host koishi
cargo build --locked -p ligamina-cli
```

Resulting layout:

```text
samples/plugin-installation/koishi/package.json
samples/plugin-installation/koishi/package-lock.json
.work/plugin-installation/profiles/koishi/src/       # current Host source copy
.work/plugin-installation/profiles/koishi/dist/      # built worker and fixtures
.work/plugin-installation/profiles/koishi/node_modules/ # locked Host + plugin tree
.work/plugin-installation/koishi/daemon.json        # default location; generated secrets, mode 0600
```

When `LIGAMINA_PLUGIN_INSTALL_WORK` is set, substitute that directory for the default `.work/plugin-installation` path below.

The Core isolation block mounts the whole prepared profile read-only into the digest-pinned Node 24.20.0 image. `LIGAMINA_KOISHI_PLUGINS` uses the `file:` URL for the self-authored smoke plugin plus the package specifier. The configuration object key for the third-party plugin is exactly `koishi-plugin-game-mini`; changing the specifier without changing the key leaves the plugin on defaults.

## Start, discover, call

Terminal 1:

```bash
target/debug/ligamina-cli daemon --config "$LIGAMINA_PLUGIN_INSTALL_WORK/koishi/daemon.json"
```

Terminal 2:

```bash
set -a
source "$LIGAMINA_PLUGIN_INSTALL_WORK/koishi/client.env"
set +a
python3 samples/plugin-installation/mcp_client.py --host koishi --list
```

Copy the exact number-guess command tool name from the live list and call it with the fixture's configured command arguments. Then stop it to cleanly close the plugin context and SQLite database.

```bash
python3 samples/plugin-installation/mcp_client.py --host koishi \
  --tool '<exact number-guess tool name from tools/list>' --arguments-json '{"action":"开始"}'
python3 samples/plugin-installation/mcp_client.py --host koishi \
  --tool '<exact number-guess tool name from tools/list>' --arguments-json '{"action":"结束"}'
python3 samples/plugin-installation/mcp_client.py --host koishi \
  --tool '<exact ligamina.echo tool name from tools/list>' --arguments-json '{"value":"hello"}'
```

Expected plugin output contains “比赛开始” and `0 - 100`, followed by “比赛已停止”; the Host fixture remains available. Copy the exact tool name from this server's list; names include a normalized command slug and generated suffix. `koishi.sqlite` is stored below `/tmp/ligamina-koishi-data` inside the Worker and disappears at shutdown because `/tmp` is a size-limited tmpfs.

## Stop, upgrade, roll back

Stop Core, then disable only the npm package and restart:

```bash
python3 samples/plugin-installation/set_plugin.py --host koishi disable
target/debug/ligamina-cli daemon --config "$LIGAMINA_PLUGIN_INSTALL_WORK/koishi/daemon.json"
```

The number-guess tool should disappear while the self-authored `ligamina.echo` tool remains. Re-enable with `python3 samples/plugin-installation/set_plugin.py --host koishi enable`. To upgrade, update the exact plugin version in `package.json`, resolve the entire Host-plus-plugin tree into `package-lock.json`, and build a fresh profile. Save the previous lock and profile to roll back. Running `npm install --no-save` in `hosts/koishi` is temporary; `npm ci` there removes the extra package because it is not owned by the Host lock. This sample's package lock owns the complete profile.

## Troubleshoot

- `ERR_MODULE_NOT_FOUND`: ensure the worker runs from the prepared profile and uses the full import specifier in `LIGAMINA_KOISHI_PLUGINS`; Node ESM resolves relative to the built worker and its `node_modules`.
- Missing `database` service: keep the locked `@minatojs/driver-sqlite` Host dependency; do not add the plugin alone to an otherwise empty Koishi context.
- Configuration ignored: `LIGAMINA_KOISHI_PLUGIN_CONFIG` must be a JSON object keyed by the exact module specifier; regenerate it rather than adding shell quotes inside JSON.
- If `npm ci --ignore-scripts` reports missing native build output, stop. Review the package lock and required lifecycle scripts in a separate, restricted preparation profile; do not run a package's scripts as root or inside the runtime Worker.
