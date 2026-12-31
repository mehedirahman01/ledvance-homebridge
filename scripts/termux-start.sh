#!/usr/bin/env bash
# Optional launcher: one managed instance and limited retries after abnormal exits.
set -u
umask 077
STORE="$(cd "$(dirname "$0")" && pwd)"
CONFIG_DIR="${1:-$HOME/.homebridge}"
[[ -f "$CONFIG_DIR/config.json" ]] || { echo "Homebridge configuration missing."; exit 1; }
command -v flock >/dev/null || { echo "Install util-linux to use the managed launcher."; exit 1; }
exec 9>"$STORE/homebridge.lock"
flock -n 9 || { echo "Managed Homebridge launcher is already running."; exit 1; }
termux-wake-lock || { echo "Could not obtain Termux wake lock."; exit 1; }
child=""
stop() { if [[ -n "$child" ]]; then kill "$child" 2>/dev/null || true; wait "$child" 2>/dev/null || true; fi; exit 0; }
trap stop INT TERM
trap 'termux-wake-unlock >/dev/null 2>&1 || true' EXIT
for attempt in 1 2 3 4 5; do
  homebridge -U "$CONFIG_DIR" &
  child=$!
  wait "$child"; result=$?; child=""
  [[ $result -ne 0 ]] || exit 0
  if [[ $attempt -lt 5 ]]; then
    echo "Homebridge exited ($result). Retrying in 15 seconds ($attempt/4)."
    sleep 15
  fi
done
echo "Homebridge stopped after repeated failures. Inspect local logs."
exit 1
