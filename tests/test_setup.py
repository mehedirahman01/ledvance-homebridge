import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ledvance_setup", ROOT / "scripts" / "setup.py")
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


def device(name="Example", device_id="test-id", ip="192.0.2.10"):
    return setup.validate_device(name, device_id, ip, "fake" * 4, 3.5, "/test/python")


class SetupTests(unittest.TestCase):
    def test_new_config_uses_pairing_values(self):
        config = setup.new_config()
        self.assertRegex(config["bridge"]["username"], r"^02(?::[0-9A-F]{2}){5}$")
        self.assertRegex(config["bridge"]["pin"], r"^\d{3}-\d{2}-\d{3}$")
        self.assertEqual(config["accessories"], [])

    def test_validate_rejects_bad_key_version_and_ip(self):
        for key, version, ip in [("bad", 3.5, "192.0.2.10"), ("fake"*4, 3.1, "192.0.2.10"),
                                 ("fake"*4, 3.5, "127.0.0.1"), ("fake"*4, 3.5, "not-ip")]:
            with self.assertRaises(ValueError):
                setup.validate_device("Example", "test-id", ip, key, version, "/test/python")

    def test_added_lamp_preserves_every_other_setting(self):
        config = setup.new_config()
        config["accessories"].append({"accessory": "Other", "name": "Other"})
        config["platforms"] = [{"platform": "OtherPlatform"}]
        config["other"] = {"unrecognized": True}
        result = setup.merge_device(config, device())
        self.assertEqual(result["bridge"], config["bridge"])
        self.assertEqual(result["platforms"], config["platforms"])
        self.assertEqual(result["other"], config["other"])
        self.assertEqual(result["accessories"][0], config["accessories"][0])
        self.assertEqual(len(result["accessories"]), 2)
        self.assertEqual(len(config["accessories"]), 1)

    def test_second_lamp_and_duplicates(self):
        config = setup.merge_device(setup.new_config(), device())
        result = setup.merge_device(config, device("Second", "test-id2", "192.0.2.11"))
        self.assertEqual(len(result["accessories"]), 2)
        with self.assertRaises(ValueError):
            setup.merge_device(result, device("Example", "test-id", "192.0.2.11"), update=True)
        for duplicate in [device(), device("Example", "test-id3", "192.0.2.12"), device("Third", "test-id3")]:
            with self.assertRaises(ValueError):
                setup.merge_device(result, duplicate)

    def test_migration_retains_original_name_and_presets(self):
        config = setup.merge_device(setup.new_config(), device())
        config["accessories"][0]["presets"] = ["nightLight"]
        config["accessories"][0]["whiteAliases"] = [{"hue": 30, "saturation": 50, "kelvin": 3000}]
        updated = device("Renamed", "test-id", "192.0.2.12")
        updated["pythonPath"] = "/new/python"
        result = setup.merge_device(config, updated, update=True)
        self.assertEqual(result["accessories"][0]["name"], "Example")
        self.assertEqual(result["accessories"][0]["pythonPath"], "/new/python")
        self.assertEqual(result["accessories"][0]["presets"], ["nightLight"])
        self.assertEqual(result["accessories"][0]["whiteAliases"], config["accessories"][0]["whiteAliases"])
        self.assertEqual(result["bridge"], config["bridge"])

    def test_atomic_save_and_private_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "config.json"
            initial, original = setup.read_config(path)
            self.assertIsNone(original)
            setup.save_config(path, original, initial)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            original = path.read_bytes()
            updated = setup.merge_device(initial, device())
            self.assertTrue(setup.save_config(path, original, updated))
            backups = list(path.parent.glob("config.json.ledvance-backup-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_bytes(), original)
            self.assertEqual(backups[0].stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(path.read_text()), updated)

    def test_invalid_or_concurrently_modified_config_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "config.json"
            path.write_text('broken')
            with self.assertRaises(ValueError):
                setup.read_config(path)
            self.assertEqual(path.read_text(), 'broken')
            original = json.dumps(setup.new_config()).encode()
            path.write_bytes(original)
            config, snapshot = setup.read_config(path)
            path.write_text('concurrent edit')
            with self.assertRaises(ValueError):
                setup.save_config(path, snapshot, setup.merge_device(config, device()))
            self.assertEqual(path.read_text(), 'concurrent edit')
            self.assertEqual(list(path.parent.glob("config.json.ledvance-backup-*")), [])

    def test_probe_is_read_only_and_returns_only_boolean(self):
        d = device()
        with mock.patch.object(setup.subprocess, "run") as call:
            call.return_value = subprocess.CompletedProcess([], 0, '{"ok":true,"state":{"on":true}}', '')
            self.assertTrue(setup.probe(d))
            params = call.call_args.kwargs
            self.assertEqual(json.loads(params["input"])["ops"], [])
            self.assertTrue(params["capture_output"])
            self.assertNotIn(d["key"], call.call_args.args[0])
            call.return_value = subprocess.CompletedProcess([], 1, '{"ok":false,"error":"bad"}', '')
            self.assertFalse(setup.probe(d))
            call.side_effect = subprocess.TimeoutExpired([], 20)
            self.assertFalse(setup.probe(d))

    def test_configuration_form_no_secret_defaults(self):
        schema = json.loads((ROOT / "config.schema.json").read_text())
        self.assertEqual(schema["pluginAlias"], setup.ALIAS)
        self.assertEqual(schema["pluginType"], "accessory")
        self.assertFalse(schema["singular"])
        fields = schema["schema"]["properties"]
        self.assertEqual(fields["key"]["x-schema-form"]["type"], "password")
        self.assertNotIn("default", fields["key"])
        self.assertNotIn("pythonPath", schema["schema"]["required"])
        self.assertIn("config.schema.json", json.loads((ROOT / "package.json").read_text())["files"])

    def test_scripts_parse_and_help_is_safe(self):
        subprocess.run(["bash", "-n", str(ROOT / "install.sh")], check=True)
        subprocess.run(["bash", "-n", str(ROOT / "scripts" / "termux-start.sh")], check=True)
        result = subprocess.run(["bash", str(ROOT / "install.sh"), "--help"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn("--configure-only", result.stdout)
        refused = subprocess.run(["bash", str(ROOT / "install.sh")], cwd=ROOT, capture_output=True, text=True, input="")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("interactive terminal", refused.stdout)


if __name__ == "__main__":
    unittest.main()
