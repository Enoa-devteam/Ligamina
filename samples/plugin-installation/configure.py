#!/usr/bin/env python3
"""Write a complete loopback daemon config and private client-token file."""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
WORK = Path(os.environ.get("LIGAMINA_PLUGIN_INSTALL_WORK", ROOT / ".work" / "plugin-installation")).expanduser().resolve()
SAMPLE_ACCOUNT_ID = "990001"
HOST_NAMES = ("nonebot", "koishi", "astrbot")
SINGLE_HOST_PORTS = {"nonebot": 26781, "koishi": 26782, "astrbot": 26783}
COMBINED_PORT = 26780
PROFILE_NAME = re.compile(r"[A-Za-z0-9_-]+")


def mount(source: Path, target: str) -> dict[str, object]:
    if not source.is_dir():
        raise FileNotFoundError(f"run prepare.py first; missing mount source: {source}")
    return {"source": str(source.resolve()), "target": target, "read_only": True}


def host_config(name: str, image: str, profile: Path) -> dict[str, object]:
    if name == "nonebot":
        host_id = "nonebot-demo"
        mounts = [
            mount(ROOT / "hosts" / "nonebot", "/opt/ligamina/hosts/nonebot"),
            mount(ROOT / "contracts", "/opt/ligamina/contracts"),
            mount(profile / "site-packages", "/opt/ligamina/profile/site-packages"),
        ]
        env = {
            "PYTHONPATH": "/opt/ligamina/profile/site-packages:/opt/ligamina/hosts/nonebot",
            "PYTHONUNBUFFERED": "1",
            "LIGAMINA_NONEBOT_PLUGINS": "ligamina_nonebot.tool_smoke_plugin,nonebot_plugin_autohelp",
            "LIGAMINA_NONEBOT_NICKNAMES": "Bot",
            # NoneBot's Settings model parses environment values as JSON. This makes
            # the framework's real command_start setting visible in this sample.
            "COMMAND_START": json.dumps(["/", "!"], separators=(",", ":")),
        }
        entrypoint, command, workdir = "python", ["-m", "ligamina_nonebot.worker"], "/opt/ligamina/hosts/nonebot"
    elif name == "koishi":
        host_id = "koishi-demo"
        mounts = [
            mount(profile, "/opt/ligamina/hosts/koishi"),
            mount(ROOT / "contracts", "/opt/ligamina/contracts"),
        ]
        env = {
            "LIGAMINA_KOISHI_PLUGINS": "file:///opt/ligamina/hosts/koishi/dist/tool-smoke-plugin.js,koishi-plugin-game-mini",
            "LIGAMINA_KOISHI_PLUGIN_CONFIG": json.dumps({
                "koishi-plugin-game-mini": {
                    "enableNumberGuess": True,
                    "enableTurtleSoup": False,
                    "guessNumber": {
                        "min": 0,
                        "max": 100,
                        "totalRounds": 1,
                        "showRank": False,
                        "botParticipateInGroup": False,
                        "enablePenalty": False,
                        "autoStopInactiveTime": 60,
                    },
                }
            }, ensure_ascii=False, separators=(",", ":")),
            "LIGAMINA_KOISHI_DATA_DIR": "/tmp/ligamina-koishi-data",
            "LIGAMINA_KOISHI_NICKNAMES": "Bot",
        }
        entrypoint, command, workdir = "node", ["dist/worker.js"], "/opt/ligamina/hosts/koishi"
    else:
        host_id = "astrbot-demo"
        plugin_source = WORK / "astrbot" / "plugins" / "astrbot_plugin_teamup"
        mounts = [
            mount(ROOT / "hosts" / "astrbot", "/opt/ligamina/hosts/astrbot"),
            mount(ROOT / "contracts", "/opt/ligamina/contracts"),
            mount(profile / "site-packages", "/opt/ligamina/profile/site-packages"),
            mount(ROOT / "hosts" / "astrbot" / "tests" / "fixtures" / "ligamina_smoke", "/opt/ligamina/plugins/ligamina_smoke"),
            mount(plugin_source, "/opt/ligamina/plugins/astrbot_plugin_teamup"),
        ]
        env = {
            "PYTHONPATH": "/opt/ligamina/profile/site-packages:/opt/ligamina/hosts/astrbot",
            "PYTHONUNBUFFERED": "1",
            "LIGAMINA_ASTRBOT_PLUGINS": "/opt/ligamina/plugins/ligamina_smoke:/opt/ligamina/plugins/astrbot_plugin_teamup",
            "LIGAMINA_ASTRBOT_DATA_DIR": "/tmp/ligamina-astrbot-data",
        }
        entrypoint, command, workdir = "python", ["-m", "ligamina_astrbot.worker"], "/opt/ligamina/hosts/astrbot"
    return {
        "id": host_id,
        "enabled": True,
        "trust": "untrusted",
        "startup_timeout_ms": 120000 if name == "astrbot" else 60000,
        "shutdown_timeout_ms": 15000,
        "isolation": {
            "runtime": "docker",
            "image": image,
            "entrypoint": entrypoint,
            "command": command,
            "workdir": workdir,
            "user": "10001:10001",
            "environment": env,
            "mounts": mounts,
            "tmpfs": [{"target": "/tmp", "size_mb": 512, "exec": False}],
            "memory_mb": 4096,
            "cpus": 2,
            "pids_limit": 256,
            "network": "none",
        },
        "operation_grants": ([{
            "id": "nonebot-installation-sample-send",
            "client_id": "plugin-installation-client",
            "account_id": SAMPLE_ACCOUNT_ID,
            "operations": ["send_message"],
        }] if name == "nonebot" else []),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--host",
        required=True,
        action="append",
        choices=HOST_NAMES,
        help="Host to configure; repeat to run several Hosts in one daemon behind one MCP endpoint",
    )
    parser.add_argument(
        "--profile",
        help="output directory under the work dir (default: the Host name, or 'combined' for several Hosts)",
    )
    parser.add_argument("--port", type=int, help=f"loopback port (default: per-Host sample port, or {COMBINED_PORT})")
    args = parser.parse_args()
    names = list(dict.fromkeys(args.host))
    for name in names:
        if not (WORK / "profiles" / name).is_dir():
            parser.error(f"run prepare.py {name} first")
    profile_name = args.profile or (names[0] if len(names) == 1 else "combined")
    if not PROFILE_NAME.fullmatch(profile_name):
        parser.error("--profile must be a plain directory name (letters, digits, '-', '_')")
    port = args.port or (SINGLE_HOST_PORTS[names[0]] if len(names) == 1 else COMBINED_PORT)
    if not 1 <= port <= 65535:
        parser.error("--port must be 1-65535")
    images = json.loads((HERE / "runtime-images.lock.json").read_text(encoding="utf-8"))["images"]
    hosts = [
        host_config(name, images["node" if name == "koishi" else "python"], WORK / "profiles" / name)
        for name in names
    ]
    host_ids = [str(host["id"]) for host in hosts]
    target = WORK / profile_name
    existing_path = target / "daemon.json"
    existing_gateway_id = None
    existing_gateway_token = None
    if existing_path.is_file():
        try:
            existing = json.loads(existing_path.read_text(encoding="utf-8"))
            matching_gateway = next(
                gateway
                for gateway in existing.get("gateways", [])
                if gateway.get("account_id") == SAMPLE_ACCOUNT_ID
            )
            existing_gateway_id = matching_gateway["id"]
            existing_gateway_token = matching_gateway["registration_token"]
        except (OSError, ValueError, KeyError, StopIteration, TypeError):
            existing_gateway_id = None
            existing_gateway_token = None
    target.mkdir(parents=True, exist_ok=True)
    target.chmod(0o700)
    core_data = target / "core-data"
    core_data.mkdir(parents=True, exist_ok=True)
    client_id = "plugin-installation-client"
    token = secrets.token_urlsafe(32)
    gateway_prefix = host_ids[0] if len(host_ids) == 1 else profile_name
    gateway_id = existing_gateway_id or f"{gateway_prefix}-sample-gateway-{secrets.token_hex(4)}"
    gateway_token = existing_gateway_token or secrets.token_urlsafe(32)
    config = {
        "listen": f"127.0.0.1:{port}",
        "allow_non_loopback_listen": False,
        "database_path": str(core_data / "ligamina.sqlite"),
        "admin_token": secrets.token_urlsafe(32),
        "mcp_client_id": client_id,
        "clients": [{"id": client_id, "token": token, "capabilities": [], "operation_grants": []}],
        # The current daemon schema requires a registered gateway entry. This is an
        # inert, local registration only; the sample starts no Gateway connection.
        "gateways": [{
            "id": gateway_id,
            "client_id": client_id,
            "account_id": SAMPLE_ACCOUNT_ID,
            "registration_token": gateway_token,
        }],
        "hosts": hosts,
        "command_tools": {"enabled": True, "allow": [f"cmd.{host_id}.*" for host_id in host_ids]},
    }
    config_path = target / "daemon.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    config_path.chmod(0o600)
    token_path = target / "client.env"
    token_path.write_text(
        f"LIGAMINA_MCP_TOKEN={token}\n"
        f"LIGAMINA_GATEWAY_ID={gateway_id}\n"
        f"LIGAMINA_GATEWAY_TOKEN={gateway_token}\n",
        encoding="utf-8",
    )
    token_path.chmod(0o600)
    print(f"daemon config: {config_path} (mode 0600)")
    print(f"client token:  {token_path} (mode 0600; token not displayed)")
    print(f"listen:        http://127.0.0.1:{port}/mcp")
    for host_id in host_ids:
        print(f"host:          {host_id}; trust=untrusted; network=none; writable data is tmpfs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
