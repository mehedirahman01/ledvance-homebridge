#!/usr/bin/env bash
# Guided, source-archive installer. No secrets passed through arguments or logged.
set -euo pipefail
umask 077
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
STORE="$HOME/.local/share/ledvance-homebridge"
PY="$STORE/venv/bin/python"
CONFIG="$HOME/.homebridge/config.json"
MODE=install
BOOT=false
while [[ $# -gt 0 ]]; do
  case "$1" in
    --config) [[ $# -ge 2 ]] || { echo "Missing config path"; exit 1; }; CONFIG="$2"; shift 2 ;;
    --configure-only) MODE=configure; shift ;;
    --enable-boot) BOOT=true; shift ;;
    -h|--help) printf '%s\n' "Usage: bash install.sh [--config PATH] [--configure-only] [--enable-boot]" "Use --enable-boot only on a Termux host with Termux:Boot installed."; exit 0 ;;
    *) echo "Unknown installer option: $1"; exit 1 ;;
  esac
done
[[ -t 0 ]] || { echo "Run the installer in an interactive terminal."; exit 1; }
[[ "$(basename "$CONFIG")" == config.json ]] || { echo "Use a config.json file inside the Homebridge storage directory."; exit 1; }
confirm() { local reply; read -r -p "$1 [y/N] " reply; [[ "$reply" == y || "$reply" == Y || "$reply" == yes || "$reply" == YES ]]; }
command_exists() { command -v "$1" >/dev/null 2>&1; }
PLATFORM=other
if [[ -n "${PREFIX:-}" && "$PREFIX" == *com.termux* ]] && command_exists pkg; then PLATFORM=termux
elif [[ "$(uname -s)" == Darwin ]]; then PLATFORM=macos
fi
echo "LEDVANCE SMART+ for HomePod & Apple Home"
echo "Host detected: $PLATFORM"
if $BOOT && [[ "$PLATFORM" != termux ]]; then echo "Boot setup is available only in Termux."; exit 1; fi
if [[ "$MODE" == install ]]; then
  if [[ "$PLATFORM" == termux ]]; then
    echo "Termux requires Node, Python, pip and its native cryptography package."
    confirm "Install/check the required Termux packages (no full system upgrade)?" || exit 1
    packages=(python python-pip python-cryptography)
    if ! command_exists node || ! command_exists npm; then packages+=(nodejs-lts); fi
    if $BOOT; then packages+=(util-linux); fi
    pkg install -y "${packages[@]}"
  fi
  if ! command_exists node || ! command_exists npm || ! node -e 'process.exit(+process.versions.node.split(".")[0]>=20?0:1)'; then
    echo "Node.js 20+ and npm are required. Follow the Homebridge host installation guide."; exit 1
  fi
  if ! command_exists python3; then
    echo "Python 3 is required. Install Python on this host and run again."; exit 1
  fi
  if ! command_exists homebridge; then
    if [[ "$PLATFORM" == termux ]]; then
      confirm "Install Homebridge 2.x in Termux?" || exit 1
      npm install -g 'homebridge@2'
    else
      echo "Install Homebridge 2.x on this host first: https://github.com/homebridge/homebridge/wiki/Install-Homebridge-on-macOS"
      echo "Then run this installer again. Existing Homebridge hosts and services are never replaced."
      exit 1
    fi
  fi
  # The installer uses the same global npm prefix as the existing service.
  HB_VERSION="$(homebridge --version 2>/dev/null | tail -n 1)"
  [[ "$HB_VERSION" == 2.* || "$HB_VERSION" == v2.* ]] || { echo "Homebridge 2.x is required (detected $HB_VERSION)."; exit 1; }
  mkdir -p "$STORE"
  if [[ ! -x "$PY" ]]; then
    if [[ "$PLATFORM" == termux ]]; then python3 -m venv --system-site-packages "$STORE/venv"
    else python3 -m venv "$STORE/venv"; fi
  fi
  "$PY" -m pip install -r "$ROOT/requirements.txt"
  "$PY" -c 'import tinytuya; print("TinyTuya ready")'
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  PACKAGE="$(node -p 'require("./package.json").name+"-"+require("./package.json").version+".tgz"')"
  npm pack --ignore-scripts --pack-destination "$TMP" >/dev/null
  GLOBAL="$(npm root -g)"
  echo "Installing into npm's global plugin directory: $GLOBAL"
  echo "Ensure this is the npm environment used by your Homebridge host."
  confirm "Install or update this LEDVANCE plugin?" || exit 1
  if [[ -w "$GLOBAL" || "$PLATFORM" == termux ]]; then
    npm install -g --offline --no-audit --no-fund --ignore-scripts "$TMP/$PACKAGE"
  else
    command_exists sudo || { echo "Global npm path is not writable. Install using the Homebridge service account."; exit 1; }
    confirm "Use sudo ONLY for installing this local npm package?" || exit 1
    sudo npm install -g --offline --no-audit --no-fund --ignore-scripts "$TMP/$PACKAGE"
  fi
  [[ -f "$GLOBAL/homebridge-ledvance-tinytuya/config.schema.json" ]] || { echo "Plugin was not found in the expected npm prefix. Check your Homebridge environment."; exit 1; }
else
  [[ -x "$PY" ]] || { echo "Run bash install.sh first to install the Python environment."; exit 1; }
fi

echo "Stop any running Homebridge service before configuring lights, then restart it after setup."
if confirm "Launch the private device setup wizard now?"; then
  "$PY" "$ROOT/scripts/setup.py" --config "$CONFIG"
fi
if $BOOT; then
  [[ -f "$CONFIG" ]] || { echo "No Homebridge config yet. Complete setup before enabling boot."; exit 1; }
  command_exists flock || { echo "Install Termux util-linux first."; exit 1; }
  confirm "Install optional Termux:Boot startup (you must install and open Termux:Boot once)?" || exit 1
  BOOTDIR="$HOME/.termux/boot"
  mkdir -p "$BOOTDIR" "$STORE"
  if [[ -e "$BOOTDIR/ledvance-homebridge" ]]; then
    echo "Managed boot entry already exists. Leaving it unchanged."; exit 0
  fi
  for candidate in "$BOOTDIR"/*; do
    [[ -f "$candidate" ]] || continue
    if grep -qi homebridge "$candidate"; then
      echo "An existing Homebridge boot entry was found. Leaving it unchanged to avoid duplicate hosts."
      exit 0
    fi
  done
  cp "$ROOT/scripts/termux-start.sh" "$STORE/start-homebridge.sh"
  chmod 700 "$STORE/start-homebridge.sh"
  # Write shell-escaped absolute path; no credentials in the boot script.
  CONFIG_DIR="$(cd "$(dirname "$CONFIG")" && pwd)"
  [[ "$(basename "$CONFIG")" == config.json ]] || { echo "Boot requires a config.json inside the chosen Homebridge storage directory."; exit 1; }
  { printf '#!%s\n' "$(command -v bash)"; printf 'umask 077\nsleep 30\nexec %q %q >> %q 2>&1\n' "$STORE/start-homebridge.sh" "$CONFIG_DIR" "$STORE/homebridge.log"; } > "$BOOTDIR/ledvance-homebridge"
  chmod 700 "$BOOTDIR/ledvance-homebridge"
  echo "Boot entry installed. Stop existing Homebridge sessions before using the managed launcher."
fi
if [[ -f "$CONFIG" ]]; then
  echo "Plugin installation finished. Review the wizard result and restart your Homebridge host."
else
  echo "No Homebridge config was created. Complete the wizard or configure the plugin through Homebridge before starting it."
fi
if [[ "$PLATFORM" == termux ]]; then
  if [[ -f "$STORE/start-homebridge.sh" ]]; then
    printf 'Start manually: %q %q\n' "$STORE/start-homebridge.sh" "$(dirname "$CONFIG")"
  else
    printf 'Start in Termux: termux-wake-lock; homebridge -U %q\n' "$(dirname "$CONFIG")"
  fi
else
  echo "Restart Homebridge from its usual UI/service, then check Apple Home."
fi
