#!/usr/bin/env python3
"""Prepare a fresh, hash-locked profile in restricted Linux containers."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
WORK = Path(os.environ.get("LIGAMINA_PLUGIN_INSTALL_WORK", ROOT / ".work" / "plugin-installation")).expanduser().resolve()
PROFILES = WORK / "profiles"


def run(command: list[str], *, cwd: Path | None = None) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def mount(source: Path, target: str, writable: bool) -> list[str]:
    if not source.exists():
        raise FileNotFoundError(f"mount source does not exist: {source}")
    return ["--mount", f"type=bind,src={source.resolve()},dst={target}" + ("" if writable else ",readonly")]


def limits() -> list[str]:
    return [
        "--network", "bridge",
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--user", f"{os.getuid()}:{os.getgid()}",
        "--memory", "6144m",
        "--cpus", "3",
        "--pids-limit", "512",
        "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=1024m,mode=1777",
    ]


def prepare_python(host: str, image: str, profile: Path) -> None:
    sample = HERE / host
    requirements = WORK / "requirements" / f"{host}.txt"
    requirements.parent.mkdir(parents=True, exist_ok=True)
    run([
        "uv", "export", "--project", str(sample), "--locked", "--no-dev",
        "--format", "requirements.txt", "--no-emit-project", "--no-annotate",
        "--no-header", "--output-file", str(requirements),
    ])
    site = profile / "site-packages"
    site.mkdir(parents=True, exist_ok=True)
    if host == "astrbot":
        build_requirements = WORK / "requirements" / "astrbot-build.txt"
        run([
            "uv", "export", "--project", str(sample), "--locked", "--only-group", "build",
            "--format", "requirements.txt", "--no-emit-project", "--no-annotate",
            "--no-header", "--output-file", str(build_requirements),
        ])
        run([
            "docker", "run", "--rm", "--platform", "linux/amd64", *limits(),
            *mount(build_requirements, "/tmp/requirements.txt", False),
            *mount(site, "/opt/profile", True),
            "--entrypoint", "/bin/sh", image, "-c",
            "pip install --no-cache-dir --disable-pip-version-check --no-compile "
            "--only-binary=:all: --require-hashes --target /opt/profile -r /tmp/requirements.txt",
        ])
    run([
        "docker", "run", "--rm", "--platform", "linux/amd64", *limits(),
        *mount(requirements, "/tmp/requirements.txt", False),
        *mount(site, "/opt/profile", True),
        "--entrypoint", "/bin/sh", image, "-c",
        "export PYTHONPATH=/opt/profile; "
        "pip install --no-cache-dir --disable-pip-version-check --no-compile --no-warn-script-location "
        + ("--no-build-isolation " if host == "astrbot" else "--only-binary=:all: ")
        + "--require-hashes --target /opt/profile -r /tmp/requirements.txt",
    ])


def prepare_koishi(image: str, profile: Path) -> None:
    sample = HERE / "koishi"
    shutil.copy2(sample / "package.json", profile / "package.json")
    shutil.copy2(sample / "package-lock.json", profile / "package-lock.json")
    shutil.copy2(ROOT / "hosts" / "koishi" / "tsconfig.json", profile / "tsconfig.json")
    shutil.copytree(ROOT / "hosts" / "koishi" / "src", profile / "src")
    run([
        "docker", "run", "--rm", "--platform", "linux/amd64", *limits(),
        *mount(profile, "/opt/ligamina/hosts/koishi", True),
        "--workdir", "/opt/ligamina/hosts/koishi", "--entrypoint", "/bin/sh",
        image, "-c", "npm ci --cache /tmp/npm-cache --ignore-scripts --no-audit --no-fund && npm run build",
    ])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=("nonebot", "koishi", "astrbot"))
    args = parser.parse_args()
    images = json.loads((HERE / "runtime-images.lock.json").read_text(encoding="utf-8"))["images"]
    image = images["node" if args.host == "koishi" else "python"]
    present = subprocess.run(["docker", "image", "inspect", image], capture_output=True, text=True)
    if present.returncode == 0:
        print(f"using locally present digest-pinned image: {image}", flush=True)
    else:
        run(["docker", "pull", "--platform", "linux/amd64", image])
    run(["python3", str(HERE / "acquire.py"), args.host])
    profile = PROFILES / args.host
    if profile.exists():
        shutil.rmtree(profile)
    profile.mkdir(parents=True)
    if args.host == "koishi":
        prepare_koishi(image, profile)
    else:
        prepare_python(args.host, image, profile)
    print(f"prepared {args.host} profile: {profile}")
    print("Dependency/profile setup finished; no plugin was started by this script.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
