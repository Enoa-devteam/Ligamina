"""Explicit AstrBot experiment profiles; the historical default stays at 4.29.1."""
from __future__ import annotations

import hashlib
import tomllib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ("4.29.1", "4.29.4")


def runtime_lock(version: str = "4.29.1") -> Path:
    if version not in VERSIONS:
        raise ValueError(f"unsupported AstrBot runtime profile: {version}")
    directory = ROOT / "deploy/lab/linux/astrbot"
    return directory / ("requirements.lock.txt" if version == "4.29.1" else f"{version}/requirements.lock.txt")


def profile_identity(version: str) -> dict[str, Any]:
    lock = runtime_lock(version)
    host = ROOT / "hosts/astrbot"
    if version != "4.29.1":
        host = host / "profiles" / version
    uv_lock = host / "uv.lock"
    packages = tomllib.loads(uv_lock.read_text(encoding="utf-8"))["package"]
    framework = next(package for package in packages if package["name"] == "astrbot")
    if framework["version"] != version:
        raise ValueError("AstrBot Host lock differs from the selected runtime profile")
    return {
        "id": f"astrbot-{version}",
        "astrbot_version": version,
        "python_version": "3.12.14",
        "host_project_path": host.relative_to(ROOT).as_posix(),
        "host_pyproject_sha256": hashlib.sha256((host / "pyproject.toml").read_bytes()).hexdigest(),
        "host_lock_sha256": hashlib.sha256(uv_lock.read_bytes()).hexdigest(),
        "requirements_lock_path": lock.relative_to(ROOT).as_posix(),
        "requirements_lock_sha256": hashlib.sha256(lock.read_bytes()).hexdigest(),
        "framework_wheels": framework["wheels"],
        "framework_sdist": framework["sdist"],
    }
