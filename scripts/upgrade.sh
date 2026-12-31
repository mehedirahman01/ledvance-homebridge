#!/usr/bin/env bash
# Upgrade an existing supported Homebridge installation without editing its config.
set -euo pipefail
cd "$(dirname "$0")/.."
NAME="$(node -p 'require("./package.json").name')"
VERSION="$(node -p 'require("./package.json").version')"
ROOT="$(npm root -g)"
CURRENT="$ROOT/$NAME"
if [[ ! -f "$CURRENT/package.json" ]]; then
  echo "Existing plugin was not found at $CURRENT. Use the fresh-install instructions."
  exit 1
fi
INSTALLED="$(node -p 'require(process.argv[1]).version' "$CURRENT/package.json")"
case "$INSTALLED" in
  0.1.0|0.2.0|0.2.1|0.2.2|0.2.3|0.3.0|0.3.1|0.4.0) ;;
  *) echo "Unsupported installed version $INSTALLED. No changes made."; exit 1 ;;
esac
BACKUP="$HOME/.ledvance-homebridge-backups/$(date +%Y%m%d-%H%M%S)"
BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT
mkdir -p "$BACKUP"
npm pack "$CURRENT" --ignore-scripts --pack-destination "$BACKUP" >/dev/null
npm pack --ignore-scripts --pack-destination "$BUILD" >/dev/null
echo "Backup: $BACKUP/$NAME-$INSTALLED.tgz"
echo "The upgrade will not modify config.json or reset your Apple Home pairing."
read -r -p "Install v$VERSION and restart the Homebridge service? [y/N] " confirm
[[ "$confirm" == [yY] ]] || exit 0
sudo npm install -g --offline --no-audit --no-fund --ignore-scripts "$BUILD/$NAME-$VERSION.tgz"
sudo hb-service restart
echo "Upgrade complete."
echo "If necessary, reinstall the backup and restart Homebridge:"
printf 'sudo npm install -g --offline --no-audit --no-fund --ignore-scripts %q\n' "$BACKUP/$NAME-$INSTALLED.tgz"
echo "sudo hb-service restart"
