#!/usr/bin/env python3
"""Verify a release tag matches the versions of the shipped Ligamina packages."""

from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SEMVER_TAG = re.compile(r"^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")


def component_versions() -> dict[str, str]:
    cargo = tomllib.loads((ROOT / "Cargo.toml").read_text(encoding="utf-8"))
    versions = {"workspace": cargo["workspace"]["package"]["version"]}

    for relative in ("hosts/nonebot/pyproject.toml", "hosts/astrbot/pyproject.toml"):
        project = tomllib.loads((ROOT / relative).read_text(encoding="utf-8"))["project"]
        versions[relative] = project["version"]

    relative = "hosts/koishi/package.json"
    versions[relative] = json.loads((ROOT / relative).read_text(encoding="utf-8"))["version"]

    windows_manifest = json.loads(
        (ROOT / "deploy/windows/runtime-manifest.json").read_text(encoding="utf-8")
    )
    versions["deploy/windows/runtime-manifest.json"] = windows_manifest["application_version"]

    compose = (ROOT / "deploy/linux/compose.yaml").read_text(encoding="utf-8")
    image = re.search(r"(?m)^\s*image:\s*ligamina:\$\{LIGAMINA_VERSION:-([^}]+)\}\s*$", compose)
    if not image:
        raise ValueError("Linux Compose image must use the versioned LIGAMINA_VERSION default")
    versions["deploy/linux/compose.yaml"] = image.group(1)
    return versions


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: check-release-version.py vMAJOR.MINOR.PATCH", file=sys.stderr)
        return 2

    tag = sys.argv[1]
    match = SEMVER_TAG.fullmatch(tag)
    if not match:
        print(f"invalid release tag: {tag!r}; expected vMAJOR.MINOR.PATCH", file=sys.stderr)
        return 2

    version = ".".join(match.groups())
    versions = component_versions()
    mismatches = {name: value for name, value in versions.items() if value != version}
    if mismatches:
        details = ", ".join(f"{name}={value}" for name, value in mismatches.items())
        print(f"tag {tag} does not match packaged component versions: {details}", file=sys.stderr)
        return 1

    notes = ROOT / "docs" / "releases" / f"{version}.md"
    if not notes.is_file():
        print(f"release notes are required: {notes.relative_to(ROOT)}", file=sys.stderr)
        return 1

    print(json.dumps({"tag": tag, "version": version, "checked_components": len(versions)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
