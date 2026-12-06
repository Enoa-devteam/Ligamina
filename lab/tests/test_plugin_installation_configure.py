"""Plugin-installation sample config generation: one Host per daemon and several Hosts
behind one MCP endpoint. Runs the real scripts against a temporary work directory; no
plugin, container or daemon is started."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "samples" / "plugin-installation"


class PluginInstallationConfigureTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory(prefix="ligamina-configure-")
        self.work = Path(self._temp.name)
        for name in ("nonebot", "koishi", "astrbot"):
            (self.work / "profiles" / name / "site-packages").mkdir(parents=True)
        (self.work / "astrbot" / "plugins" / "astrbot_plugin_teamup").mkdir(parents=True)

    def tearDown(self) -> None:
        self._temp.cleanup()

    def run_script(self, script: str, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "LIGAMINA_PLUGIN_INSTALL_WORK": str(self.work)}
        result = subprocess.run(
            [sys.executable, str(SAMPLES / script), *args],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def daemon(self, profile: str) -> dict:
        return json.loads((self.work / profile / "daemon.json").read_text(encoding="utf-8"))

    def test_single_host_keeps_its_own_directory_and_port(self) -> None:
        self.run_script("configure.py", "--host", "koishi")
        config = self.daemon("koishi")
        self.assertEqual(config["listen"], "127.0.0.1:26782")
        self.assertEqual([host["id"] for host in config["hosts"]], ["koishi-demo"])
        self.assertEqual(config["command_tools"]["allow"], ["cmd.koishi-demo.*"])
        self.assertTrue(config["gateways"][0]["id"].startswith("koishi-demo-sample-gateway-"))

    def test_several_hosts_share_one_daemon_and_endpoint(self) -> None:
        output = self.run_script(
            "configure.py", "--host", "nonebot", "--host", "koishi", "--host", "astrbot", "--host", "koishi",
        ).stdout
        config = self.daemon("combined")
        self.assertEqual(config["listen"], "127.0.0.1:26780")
        self.assertEqual([host["id"] for host in config["hosts"]], ["nonebot-demo", "koishi-demo", "astrbot-demo"])
        self.assertEqual(
            config["command_tools"]["allow"],
            ["cmd.nonebot-demo.*", "cmd.koishi-demo.*", "cmd.astrbot-demo.*"],
        )
        for host in config["hosts"]:
            self.assertEqual(host["trust"], "untrusted")
            self.assertEqual(host["isolation"]["network"], "none")
        nonebot = config["hosts"][0]
        self.assertEqual([grant["account_id"] for grant in nonebot["operation_grants"]], ["990001"])
        self.assertEqual(config["gateways"][0]["account_id"], "990001")
        self.assertNotIn(config["clients"][0]["token"], output)
        self.assertIn("LIGAMINA_MCP_TOKEN=", (self.work / "combined" / "client.env").read_text(encoding="utf-8"))

    def test_rerun_keeps_gateway_identity_and_custom_profile_and_port(self) -> None:
        args = ("configure.py", "--host", "nonebot", "--host", "astrbot", "--profile", "bot-a", "--port", "27000")
        self.run_script(*args)
        first = self.daemon("bot-a")
        self.run_script(*args)
        second = self.daemon("bot-a")
        self.assertEqual(second["listen"], "127.0.0.1:27000")
        self.assertEqual(first["gateways"], second["gateways"])
        self.assertNotEqual(first["clients"][0]["token"], second["clients"][0]["token"])

    def test_profile_must_be_a_plain_directory_name(self) -> None:
        result = self.run_script("configure.py", "--host", "koishi", "--profile", "../escape", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.work.parent / "escape").exists())

    def test_unprepared_host_is_rejected(self) -> None:
        (self.work / "profiles" / "astrbot" / "site-packages").rmdir()
        (self.work / "profiles" / "astrbot").rmdir()
        result = self.run_script("configure.py", "--host", "koishi", "--host", "astrbot", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("prepare.py astrbot", result.stderr)

    def test_set_plugin_edits_only_the_selected_host_of_a_combined_profile(self) -> None:
        self.run_script("configure.py", "--host", "nonebot", "--host", "koishi", "--host", "astrbot")
        before = self.daemon("combined")
        self.run_script("set_plugin.py", "--host", "koishi", "--profile", "combined", "disable")
        after = self.daemon("combined")
        koishi = next(host for host in after["hosts"] if host["id"] == "koishi-demo")
        self.assertNotIn("koishi-plugin-game-mini", koishi["isolation"]["environment"]["LIGAMINA_KOISHI_PLUGINS"])
        self.assertIn("tool-smoke-plugin.js", koishi["isolation"]["environment"]["LIGAMINA_KOISHI_PLUGINS"])
        for name in ("nonebot-demo", "astrbot-demo"):
            self.assertEqual(
                next(host for host in before["hosts"] if host["id"] == name),
                next(host for host in after["hosts"] if host["id"] == name),
            )
        self.run_script("set_plugin.py", "--host", "koishi", "--profile", "combined", "enable")
        restored = next(host for host in self.daemon("combined")["hosts"] if host["id"] == "koishi-demo")
        self.assertIn("koishi-plugin-game-mini", restored["isolation"]["environment"]["LIGAMINA_KOISHI_PLUGINS"])


if __name__ == "__main__":
    unittest.main()
