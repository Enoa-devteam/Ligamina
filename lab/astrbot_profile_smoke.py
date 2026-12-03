"""Run self-authored Host probes under an explicitly selected AstrBot profile."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from lab.astrbot_runtime_profiles import ROOT, VERSIONS, profile_identity


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=VERSIONS, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true", help="replace a disposable check report on repeated CI/local full checks")
    options = parser.parse_args()
    if options.output.exists() and not options.overwrite:
        raise FileExistsError(f"refusing to overwrite Host smoke evidence: {options.output}")
    observed = importlib.metadata.version("astrbot")
    if observed != options.profile or platform.python_version() != "3.12.14":
        raise RuntimeError(f"profile requires Python 3.12.14 / AstrBot {options.profile}; observed {platform.python_version()} / {observed}")
    report = {
        "schema_version": 1,
        "kind": "astrbot_host_profile_smoke",
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
        "runtime_profile": profile_identity(options.profile),
        "environment": {"os": platform.system(), "release": platform.release(), "architecture": platform.machine(),
                        "python_version": platform.python_version(), "astrbot_version": observed},
        "scope": "self-authored Host fixtures only; no Windows Sandbox or third-party plugin admission claim",
        "checks": [],
    }
    for name in ("bridge_smoke.py", "event_parity.py", "frame_encoding.py"):
        script = ROOT / "hosts/astrbot/tests" / name
        command = [sys.executable, str(script)]
        try:
            result = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=240, check=False)
        except subprocess.TimeoutExpired as error:
            result = subprocess.CompletedProcess(command, 124, error.output or b"", error.stderr or b"")
        success_lines = [line for line in (result.stdout + result.stderr).decode("utf-8", errors="replace").splitlines()
                         if line in {"AstrBot bridge smoke passed", "AstrBot event parity passed", "astrbot frame encoding checks passed"}]
        record = {"command": ["python", script.relative_to(ROOT).as_posix()], "output": success_lines, "script": script.relative_to(ROOT).as_posix(), "script_sha256": hashlib.sha256(script.read_bytes()).hexdigest(),
                  "exit_code": result.returncode, "stdout_sha256": hashlib.sha256(result.stdout).hexdigest(),
                  "stderr_sha256": hashlib.sha256(result.stderr).hexdigest()}
        if result.returncode:
            record["diagnostic"] = result.stderr.decode("utf-8", errors="replace")[-2500:]
        report["checks"].append(record)
        print(f"{name}: exit {result.returncode}", flush=True)
    report["status"] = "passed" if all(check["exit_code"] == 0 for check in report["checks"]) else "failed"
    data = (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    options.output.parent.mkdir(parents=True, exist_ok=True)
    options.output.write_bytes(data)
    options.output.with_suffix(options.output.suffix + ".sha256").write_text(f"{hashlib.sha256(data).hexdigest()}  {options.output.name}\n", encoding="ascii")
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
