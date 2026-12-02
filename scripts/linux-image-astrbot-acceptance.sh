#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
image_version="${LIGAMINA_VERSION:-0.1.1}"
container_name="ligamina-astrbot-acceptance-${GITHUB_RUN_ID:-local}-$$"
report_id="$(date -u +%Y%m%dT%H%M%SZ)-$$"
report_path="${LIGAMINA_LINUX_IMAGE_ACCEPTANCE_REPORT:-$repo_root/outputs/acceptance/linux-image-astrbot-$report_id.json}"
admin_token="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
client_token="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
gateway_token="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
acceptance_status="fail"

if [[ -e "$report_path" ]]; then
  echo "Refusing to overwrite existing acceptance report: $report_path" >&2
  exit 2
fi

scratch_root="$(mktemp -d)"

cleanup() {
  docker rm --force "$container_name" >/dev/null 2>&1 || true
  mkdir -p "$(dirname -- "$report_path")"
  python3 - "$report_path" "$acceptance_status" "$image_version" "$scratch_root/hosts.json" <<'PY' || true
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

report_path, status, version, host_snapshot = sys.argv[1:]
snapshot_path = Path(host_snapshot)
hosts = json.loads(snapshot_path.read_text(encoding="utf-8")) if snapshot_path.exists() else []
report = {
    "schema_version": 1,
    "kind": "release_linux_image_astrbot_startup",
    "status": status,
    "image": f"ligamina:{version}",
    "platform": "linux/amd64",
    "network_mode": "none",
    "third_party_plugins_loaded": False,
    "hosts": hosts,
    "observed_at": datetime.now(timezone.utc).isoformat(),
}
Path(report_path).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PY
  rm -rf -- "$scratch_root"
}
trap cleanup EXIT

LIGAMINA_TEST_ADMIN_TOKEN="$admin_token" \
LIGAMINA_TEST_CLIENT_TOKEN="$client_token" \
LIGAMINA_TEST_GATEWAY_TOKEN="$gateway_token" \
python3 - "$repo_root/deploy/linux/daemon.example.json" "$scratch_root/daemon.json" <<'PY'
import json
import os
import sys
from pathlib import Path

source, destination = map(Path, sys.argv[1:])
config = json.loads(source.read_text(encoding="utf-8"))
config["admin_token"] = os.environ["LIGAMINA_TEST_ADMIN_TOKEN"]
config["clients"][0]["token"] = os.environ["LIGAMINA_TEST_CLIENT_TOKEN"]
config["gateways"][0]["registration_token"] = os.environ["LIGAMINA_TEST_GATEWAY_TOKEN"]
destination.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
# The packaged image runs as UID 10001. These one-run random test credentials
# must be readable by that container user so its entrypoint can load the config.
destination.chmod(0o644)
PY

docker run --detach --pull never --init \
  --name "$container_name" \
  --network none \
  --read-only \
  --security-opt no-new-privileges \
  --cap-drop ALL \
  --memory 2048m \
  --cpus 2 \
  --pids-limit 512 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=32m,mode=1777 \
  --tmpfs /run/ligamina:rw,noexec,nosuid,nodev,size=1m,uid=10001,gid=10001,mode=0700 \
  --tmpfs /var/lib/ligamina:rw,noexec,nosuid,nodev,size=512m,uid=10001,gid=10001,mode=0700 \
  --mount "type=bind,src=$scratch_root/daemon.json,dst=/etc/ligamina/daemon.json,readonly" \
  --env "LIGAMINA_ADMIN_TOKEN=$admin_token" \
  --env LIGAMINA_PROFILES=nonebot,koishi,astrbot \
  "ligamina:$image_version" >/dev/null

for attempt in $(seq 1 150); do
  if host_snapshot="$(docker exec --interactive \
    --env "LIGAMINA_TEST_ADMIN_TOKEN=$admin_token" \
    "$container_name" python - 2>/dev/null <<'PY'
import json
import os
import urllib.request

request = urllib.request.Request(
    "http://127.0.0.1:26701/v1/status",
    headers={"Authorization": f"Bearer {os.environ['LIGAMINA_TEST_ADMIN_TOKEN']}"},
)
with urllib.request.urlopen(request, timeout=4) as response:
    status = json.load(response)
hosts = status.get("hosts", [])
expected = {"nonebot-container", "koishi-container", "astrbot-container"}
if {host.get("id") for host in hosts} != expected:
    raise SystemExit(1)
if any(host.get("state") != "active" or host.get("restart_count") != 0 or host.get("last_error") is not None for host in hosts):
    raise SystemExit(1)
print(json.dumps([{"id": host["id"], "state": host["state"], "restart_count": host["restart_count"]} for host in sorted(hosts, key=lambda item: item["id"])], ensure_ascii=False))
PY
  )"; then
    printf '%s\n' "$host_snapshot" > "$scratch_root/hosts.json"
    acceptance_status="pass"
    echo "Packaged Linux image started all three locked Hosts with outbound networking disabled."
    exit 0
  fi
  sleep 2
done

echo "Packaged Linux image did not start all three Hosts within five minutes." >&2
docker inspect --format 'Container state: status={{.State.Status}} exit={{.State.ExitCode}} error={{.State.Error}} health={{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$container_name" >&2 || true
docker logs --tail 100 "$container_name" 2>&1 \
  | python3 -c '
import sys

text = sys.stdin.read()
for token in sys.argv[1:]:
    if token:
        text = text.replace(token, "[REDACTED]")
sys.stderr.write(text[-20000:])
' "$admin_token" "$client_token" "$gateway_token" >&2 || true
exit 1
