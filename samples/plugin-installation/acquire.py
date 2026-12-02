#!/usr/bin/env python3
"""Download and verify one raw plugin artifact; never execute plugin code."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import tarfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
WORK = Path(os.environ.get("LIGAMINA_PLUGIN_INSTALL_WORK", ROOT / ".work" / "plugin-installation")).expanduser().resolve()


def load_artifact(host: str) -> dict[str, object]:
    data = json.loads((HERE / "plugins.lock.json").read_text(encoding="utf-8"))
    return next(item for item in data["artifacts"] if item["ecosystem"] == host)


def download(url: str, destination: Path) -> bytes:
    if urllib.parse.urlparse(url).scheme != "https":
        raise ValueError("plugin artifacts must use HTTPS")
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "Ligamina-install-sample/0.1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = response.read()
    destination.write_bytes(payload)
    return payload


def check_hash(payload: bytes, artifact: dict[str, object]) -> str:
    sha256 = hashlib.sha256(payload).hexdigest()
    if sha256 != artifact["sha256"]:
        raise ValueError(f"SHA-256 mismatch: expected {artifact['sha256']}; received {sha256}")
    integrity = artifact.get("integrity")
    if integrity:
        algorithm, encoded = str(integrity).split("-", 1)
        actual = base64.b64encode(hashlib.new(algorithm, payload).digest()).decode("ascii")
        if actual != encoded:
            raise ValueError(f"{algorithm} integrity mismatch")
    return sha256


def extract_astrbot(payload: bytes) -> Path:
    artifact = load_artifact("astrbot")
    expected_root = str(artifact["plugin_root_in_archive"])
    destination = WORK / "astrbot" / "plugins" / "astrbot_plugin_teamup"
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    with zipfile.ZipFile(WORK / "artifacts" / "astrbot-teamup.zip") as archive:
        for item in archive.infolist():
            path = PurePosixPath(item.filename)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"unsafe path in plugin archive: {item.filename}")
            if not path.parts or path.parts[0] != expected_root:
                raise ValueError(f"unexpected plugin archive root: {item.filename}")
            relative = Path(*path.parts[1:])
            if not relative.parts:
                continue
            target = destination / relative
            if item.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(item))
    if not (destination / "main.py").is_file() or not (destination / "metadata.yaml").is_file():
        raise ValueError("AstrBot artifact lacks main.py or metadata.yaml")
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=("nonebot", "koishi", "astrbot"))
    args = parser.parse_args()
    artifact = load_artifact(args.host)
    names = {
        "nonebot": "nonebot-autohelp.whl",
        "koishi": "koishi-game-mini.tgz",
        "astrbot": "astrbot-teamup.zip",
    }
    path = WORK / "artifacts" / names[args.host]
    payload = download(str(artifact["url"]), path)
    digest = check_hash(payload, artifact)
    print(f"verified {artifact['package']} {artifact['version']}: sha256:{digest}")
    if args.host == "astrbot":
        plugin_dir = extract_astrbot(payload)
        print(f"extracted unchanged plugin files to {plugin_dir}")
    print("The artifact was not imported or executed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
