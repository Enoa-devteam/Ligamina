#!/usr/bin/env python3
"""List tools and call only an exact name returned by the live tools/list."""

from __future__ import annotations

import argparse
import json
import os
from http.client import HTTPConnection
from urllib.parse import urlparse


HOSTS = {
    "nonebot": ("nonebot-demo", "127.0.0.1", 26781),
    "koishi": ("koishi-demo", "127.0.0.1", 26782),
    "astrbot": ("astrbot-demo", "127.0.0.1", 26783),
    # One daemon with several Hosts: `configure.py --host nonebot --host koishi --host astrbot`.
    "combined": ("combined", "127.0.0.1", 26780),
}
PROTOCOL = "2025-11-25"


class Mcp:
    def __init__(self, url: str, token: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme != "http" or not parsed.hostname:
            raise ValueError("sample endpoint must be an HTTP loopback URL")
        if parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
            raise ValueError("sample endpoint must stay on loopback")
        self.connection = HTTPConnection(parsed.hostname, parsed.port or 80, timeout=30)
        self.path = parsed.path or "/mcp"
        self.token = token
        self.session: str | None = None
        self.request_id = 0

    def post(self, message: dict[str, object], *, notification: bool = False) -> dict[str, object] | None:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self.token}",
        }
        if self.session:
            headers["Mcp-Session-Id"] = self.session
            headers["MCP-Protocol-Version"] = PROTOCOL
        self.connection.request("POST", self.path, body=json.dumps(message), headers=headers)
        response = self.connection.getresponse()
        body = response.read()
        self.session = response.getheader("Mcp-Session-Id") or self.session
        if response.status not in (200, 202):
            raise RuntimeError(f"MCP HTTP {response.status}: {body.decode('utf-8', 'replace')}")
        if notification or not body:
            return None
        content_type = response.getheader("Content-Type", "")
        if "text/event-stream" not in content_type:
            return json.loads(body)
        data = [line[6:] for line in body.decode("utf-8").splitlines() if line.startswith("data: ")]
        if not data:
            return None
        return json.loads("\n".join(data))

    def rpc(self, method: str, params: dict[str, object] | None = None) -> dict[str, object]:
        self.request_id += 1
        message: dict[str, object] = {"jsonrpc": "2.0", "id": self.request_id, "method": method}
        if params is not None:
            message["params"] = params
        result = self.post(message)
        if not isinstance(result, dict):
            raise RuntimeError(f"no JSON-RPC response to {method}")
        if "error" in result:
            raise RuntimeError(json.dumps(result["error"], ensure_ascii=False))
        return result

    def initialize(self) -> None:
        self.rpc("initialize", {
            "protocolVersion": PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": "ligamina-plugin-installation-sample", "version": "0.1.0"},
        })
        self.post({"jsonrpc": "2.0", "method": "notifications/initialized"}, notification=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, choices=HOSTS)
    parser.add_argument("--token", default=os.environ.get("LIGAMINA_MCP_TOKEN"))
    parser.add_argument("--url")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--tool", help="exact name copied from this server's tools/list")
    parser.add_argument("--arguments", default="", help="native command text/arguments string")
    parser.add_argument("--arguments-json", help="JSON object for structured plugin parameters")
    args = parser.parse_args()
    if not args.token:
        parser.error("set LIGAMINA_MCP_TOKEN from the private client.env file")
    host_id, address, port = HOSTS[args.host]
    url = args.url or f"http://{address}:{port}/mcp"
    client = Mcp(url, args.token)
    client.initialize()
    listed = client.rpc("tools/list").get("result", {})
    tools = listed.get("tools", []) if isinstance(listed, dict) else []
    names = [item.get("name") for item in tools if isinstance(item, dict)]
    if args.list or not args.tool:
        for item in tools:
            if isinstance(item, dict):
                print(json.dumps({"name": item.get("name"), "description": item.get("description"), "inputSchema": item.get("inputSchema")}, ensure_ascii=False))
        return 0
    if args.tool not in names:
        raise SystemExit(f"tool name is not present in this live tools/list response for {host_id}: {args.tool}")
    if args.arguments_json:
        arguments = json.loads(args.arguments_json)
        if not isinstance(arguments, dict):
            parser.error("--arguments-json must be a JSON object")
    else:
        arguments = {"arguments": args.arguments}
    result = client.rpc("tools/call", {"name": args.tool, "arguments": arguments})
    print(json.dumps(result.get("result", result), ensure_ascii=False, indent=2))
    return 1 if isinstance(result.get("result"), dict) and result["result"].get("isError") else 0


if __name__ == "__main__":
    raise SystemExit(main())
