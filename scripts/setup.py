"""Private, read-before-save configuration wizard for the local LEDVANCE plugin."""
import argparse
import copy
import getpass
import ipaddress
import json
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

ALIAS = "LedvanceTinyTuya"
ROOT = Path(__file__).resolve().parent.parent


def new_config():
    mac = bytes([0x02]) + secrets.token_bytes(5)
    while True:
        pin = str(secrets.randbelow(90000000) + 10000000)
        if len(set(pin)) > 1 and pin not in ("12345678", "87654321"):
            break
    return {"bridge": {"name": "Homebridge", "username": ":".join(f"{n:02X}" for n in mac),
                       "port": 51826, "pin": f"{pin[:3]}-{pin[3:5]}-{pin[5:]}"},
            "accessories": [], "platforms": []}


def read_config(path):
    if not path.exists():
        return new_config(), None
    original = path.read_bytes()
    try:
        config = json.loads(original)
        if not isinstance(config, dict) or not isinstance(config.get("bridge"), dict):
            raise ValueError()
        if not isinstance(config.get("accessories", []), list):
            raise ValueError()
        config.setdefault("accessories", [])
    except (ValueError, UnicodeError):
        raise ValueError("Existing Homebridge configuration is invalid. No changes were made.")
    return config, original


def validate_device(name, device_id, ip, key, version, python_path):
    if not name.strip() or not device_id.strip():
        raise ValueError("Name and device ID are required.")
    try:
        address = ipaddress.IPv4Address(ip)
        if address.is_multicast or address.is_unspecified or address.is_loopback:
            raise ValueError()
    except ValueError:
        raise ValueError("Enter the bulb's actual LAN IPv4 address.")
    if len(key.encode("utf-8")) != 16:
        raise ValueError("A Tuya local key must contain exactly 16 UTF-8 bytes.")
    if version not in (3.3, 3.4, 3.5):
        raise ValueError("Choose protocol 3.3, 3.4, or 3.5.")
    return {"accessory": ALIAS, "name": name.strip(), "id": device_id.strip(),
            "ip": str(address), "key": key, "pythonPath": str(python_path), "version": version}


def probe(device):
    # The backend's empty ops array reads status; it never sends a write.
    try:
        result = subprocess.run([device["pythonPath"], str(ROOT / "bulb.py")],
                                input=json.dumps({"config": device, "ops": []}), text=True,
                                capture_output=True, timeout=20)
        payload = json.loads(result.stdout)
        return bool(result.returncode == 0 and payload.get("ok") and payload.get("state"))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False


def merge_device(config, device, update=False):
    result = copy.deepcopy(config)
    accessories = result.setdefault("accessories", [])
    matches = [a for a in accessories if isinstance(a, dict) and a.get("accessory") == ALIAS
               and a.get("id") == device["id"]]
    if len(matches) > 1:
        raise ValueError("Duplicate device ID in existing configuration. Resolve it in Homebridge first.")
    if matches:
        if not update:
            raise ValueError("This device is already configured. Existing settings have been preserved.")
        if any(isinstance(a, dict) and a is not matches[0] and a.get("accessory") == ALIAS
               and a.get("ip") == device["ip"] for a in accessories):
            raise ValueError("Another LEDVANCE accessory uses that IP. Check the device ID before updating.")
        # Keep name, accessory identity, custom presets and all other advanced options.
        for short in ("ip", "key", "pythonPath", "version"):
            matches[0][short] = device[short]
    else:
        if any(isinstance(a, dict) and a.get("name") == device["name"] for a in accessories):
            raise ValueError("Another accessory already has this name. Choose a unique name.")
        if any(isinstance(a, dict) and a.get("accessory") == ALIAS and a.get("ip") == device["ip"]
               for a in accessories):
            raise ValueError("Another LEDVANCE accessory uses that IP. Check the device ID before adding.")
        accessories.append(device)
    return result


def private_write(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".ledvance-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.chmod(temp, 0o600)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def save_config(path, original, config):
    # Do not silently overwrite edits made while the wizard was open.
    current = path.read_bytes() if path.exists() else None
    if current != original:
        raise ValueError("Homebridge configuration changed during setup. Run the wizard again.")
    if original is not None:
        # Keep the backup private and outside the public source tree.
        backup = path.with_name(path.name + ".ledvance-backup-" + secrets.token_hex(5))
        private_write(backup, original)
    private_write(path, (json.dumps(config, indent=2) + "\n").encode())
    return original is not None


def yes(prompt, default=False):
    suffix = " [Y/n] " if default else " [y/N] "
    value = input(prompt + suffix).strip().lower()
    return default if not value else value == "y" or value == "yes"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path.home() / ".homebridge" / "config.json")
    args = parser.parse_args()
    path = args.config.expanduser().resolve()
    if not sys.stdin.isatty():
        parser.exit(1, "Run this wizard in an interactive terminal.\n")
    try:
        initial, original = read_config(path)
        config = initial
        existing = [a for a in config.get("accessories", []) if isinstance(a, dict) and a.get("accessory") == ALIAS]
        print("\nLEDVANCE SMART+ setup for HomePod & Apple Home")
        if existing:
            print(f"{len(existing)} existing LEDVANCE accessory configuration(s) found.")
            if not yes("Add a new lamp or update an existing lamp now?", True):
                print("No changes to Homebridge configuration or pairing.")
                return
        print("Enter details for your own compatible bulb. The local key is not displayed.")
        while True:
            try:
                name = input("Light name (e.g. Bedroom Light): ")
                device_id = input("Device ID: ")
                ip = input("Lamp LAN IP: ")
                key = getpass.getpass("Local key (hidden): ")
                version = float(input("Tuya protocol [3.5]: ").strip() or "3.5")
                device = validate_device(name, device_id, ip, key, version, sys.executable)
                exists = any(isinstance(a, dict) and a.get("accessory") == ALIAS and a.get("id") == device["id"]
                             for a in config["accessories"])
                if exists and not yes("Update this existing lamp's connection details without renaming it?"):
                    print("Existing device unchanged.")
                else:
                    candidate = merge_device(config, device, update=exists)
                    print("Checking the lamp's status without changing its state...")
                    if not probe(device):
                        print("Cannot verify a compatible lamp. Check Wi-Fi, protocol, IP, ID and local key.")
                        print("This device was not added or updated.")
                    else:
                        config = candidate
                        print("Compatible response received. Lamp ready to save.")
            except ValueError as exc:
                # The validation messages are static; never print raw key or config.
                print(str(exc) if str(exc).startswith(("Name ", "Enter ", "A Tuya ", "Choose ", "Duplicate ", "This device ", "Another ")) else "Invalid input. Please try again.")
            if not yes("Configure another lamp?"):
                break
        if config == initial:
            print("No verified changes. Nothing was written.")
            return
        print("Keep Homebridge stopped during this save; existing accessory and bridge identities are preserved.")
        if not yes("Save the configuration?", True):
            print("Cancelled. Nothing was written.")
            return
        backed_up = save_config(path, original, config)
        print("Configuration saved privately." + (" Private backup created." if backed_up else ""))
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled. No pending changes saved.")
        return
    except (ValueError, OSError):
        print("Could not safely read or save Homebridge configuration. Check your path and permissions. No pending changes applied.", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
