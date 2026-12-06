#!/usr/bin/env python3
"""Enable or disable the selected third-party plugin in generated daemon JSON."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
WORK = Path(os.environ.get("LIGAMINA_PLUGIN_INSTALL_WORK", ROOT / ".work" / "plugin-installation")).expanduser().resolve()
PLUGIN_VALUES = {
    "nonebot": ("LIGAMINA_NONEBOT_PLUGINS", "nonebot_plugin_autohelp"),
    "koishi": ("LIGAMINA_KOISHI_PLUGINS", "koishi-plugin-game-mini"),
    "astrbot": ("LIGAMINA_ASTRBOT_PLUGINS", "/opt/ligamina/plugins/astrbot_plugin_teamup"),
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, choices=PLUGIN_VALUES)
    parser.add_argument(
        "--profile",
        help="configure.py output directory holding daemon.json (default: the Host name; e.g. 'combined')",
    )
    parser.add_argument("action", choices=("enable", "disable"))
    args = parser.parse_args()
    host_key = {"nonebot": "nonebot-demo", "koishi": "koishi-demo", "astrbot": "astrbot-demo"}[args.host]
    env_key, plugin = PLUGIN_VALUES[args.host]
    profile = args.profile or args.host
    if not all(char.isalnum() or char in "-_" for char in profile):
        parser.error("--profile must be a plain directory name")
    path = WORK / profile / "daemon.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    host = next((item for item in config["hosts"] if item["id"] == host_key), None)
    if host is None:
        parser.error(f"{path} has no Host {host_key}")
    environment = host["isolation"]["environment"]
    separator = os.pathsep if args.host == "astrbot" else ","
    current = [value.strip() for value in environment.get(env_key, "").split(separator) if value.strip()]
    if args.action == "disable":
        values = [value for value in current if value != plugin]
    else:
        values = current if plugin in current else [*current, plugin]
    environment[env_key] = separator.join(values)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.chmod(0o600)
    temporary.replace(path)
    path.chmod(0o600)
    print(f"{args.action} {plugin} in {path}; stop and restart Core to apply")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
