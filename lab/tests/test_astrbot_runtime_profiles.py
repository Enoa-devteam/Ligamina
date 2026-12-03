from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from lab.astrbot_native_runtime import _tree_sha256, write_runtime_archive
from lab.astrbot_native_tool_campaign import _runtime_archive_manifest, _validate_federated_report
from lab.astrbot_tool_campaign import CASES_PATH
from lab.astrbot_runtime_profiles import ROOT, profile_identity, runtime_lock
from lab.astrbot_census import constraints_text


class AstrBotRuntimeProfileTests(unittest.TestCase):
    def test_default_still_names_historical_lock_and_new_profile_is_separate(self):
        self.assertEqual(runtime_lock(), ROOT / "deploy/lab/linux/astrbot/requirements.lock.txt")
        self.assertIn("astrbot==4.29.1\n", constraints_text())
        self.assertIn("astrbot==4.29.4\n", constraints_text(runtime_lock("4.29.4")))
        with self.assertRaises(ValueError):
            runtime_lock("latest")

    def test_archive_requires_selected_version_metadata_and_both_profile_locks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            site = root / "site"
            metadata = site / "astrbot.dist-info" / "METADATA"
            metadata.parent.mkdir(parents=True)
            metadata.write_text("Name: astrbot\nVersion: 4.29.4\n", encoding="utf-8")
            manifest = {
                "schema_version": 1, "kind": "astrbot_native_test_runtime",
                "python_version": "3.12.14", "astrbot_version": "4.29.4",
                "requirements_lock_path": runtime_lock("4.29.4").relative_to(ROOT).as_posix(),
                "requirements_lock_sha256": hashlib.sha256(runtime_lock("4.29.4").read_bytes()).hexdigest(),
                "site_packages_sha256": _tree_sha256(site), "distribution_count": 1,
                "plugin_code_executed": False, "runtime_profile": profile_identity("4.29.4"),
            }
            def archive(name):
                (site / "runtime-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
                path = root / (name + ".tar.gz")
                write_runtime_archive(site, path)
                return path

            valid = archive("valid")
            self.assertEqual(_runtime_archive_manifest(valid, "4.29.4")[0], manifest)
            with self.assertRaises(ValueError):
                _runtime_archive_manifest(valid)  # cannot enter the historical 4.29.1 gate
            manifest["runtime_profile"]["host_lock_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "profile differs"):
                _runtime_archive_manifest(archive("wrong-host-lock"), "4.29.4")
            manifest["runtime_profile"] = profile_identity("4.29.4")
            metadata.write_text("Name: astrbot\nVersion: 4.29.1\n", encoding="utf-8")
            manifest["site_packages_sha256"] = _tree_sha256(site)
            with self.assertRaisesRegex(ValueError, "package metadata"):
                _runtime_archive_manifest(archive("wrong-package"), "4.29.4")

    def test_new_native_profile_refuses_old_federated_evidence_and_image_drift(self):
        snapshot = ROOT / "catalogs/ab-15937e90d26b7caf9d12/artifacts.lock.json"
        cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
        lock = json.loads(snapshot.read_text(encoding="utf-8"))
        historical = ROOT / "outputs/acceptance/ab05-astrbot-tool-linux-20261108-v2.json"
        with self.assertRaisesRegex(ValueError, "different AstrBot"):
            _validate_federated_report(historical, cases, lock, snapshot, profile="4.29.4", image="image@sha256:new")
        with tempfile.TemporaryDirectory() as directory:
            report = deepcopy(json.loads(historical.read_text(encoding="utf-8")))
            report["runtime_profile"] = profile_identity("4.29.4")
            report["runtime_image"] = "image@sha256:new"
            path = Path(directory) / "relabelled.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "observations differ"):
                _validate_federated_report(path, cases, lock, snapshot, profile="4.29.4", image=report["runtime_image"])
            with self.assertRaisesRegex(ValueError, "different AstrBot"):
                _validate_federated_report(path, cases, lock, snapshot, profile="4.29.4", image="image@sha256:other")
