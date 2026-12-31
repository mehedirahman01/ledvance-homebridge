# Android: turn a spare phone into a HomePod bridge

The original v0.2.3 plugin worked on a Pixel 7 with Homebridge 2.6.0, Node 24, Python 3.13 and TinyTuya 1.22.1. The updated automated steps are based on that setup but have not yet been rerun on physical Android hardware.

## Fresh setup

1. Install [Termux](https://github.com/termux/termux-app#installation) from a trusted source. Open it and grant necessary permissions. Keep the phone connected to Wi-Fi.
2. Install the plugin:

   ```bash
   pkg install git
   git clone https://github.com/mehedirahman01/ledvance-homebridge.git
   cd ledvance-homebridge
   bash install.sh
   ```

   The script requests consent before installing Node (when missing), Python, pip, native cryptography, Homebridge 2.x (when missing), and the LEDVANCE package. It uses a Python virtual environment with access to Termux's packaged cryptography, avoiding attempts to build that native dependency on the phone.

3. Enter the lamp's ID, IP, private key, and protocol in the wizard. It checks compatibility and writes a local Homebridge config only upon successful verification and confirmation. If you have several bulbs, add them one at a time.
4. Follow the startup command printed by the installer, normally:

   ```bash
   termux-wake-lock
   homebridge -U "$HOME/.homebridge"
   ```

5. In Apple Home, use Add Accessory and pair the bridge using the QR/pairing code displayed by Homebridge. Then try Siri on your HomePod. Do not share the pairing code.

## Keep the phone running

Set Termux battery usage to unrestricted (names vary by Android version) and allow it to remain active. Keep Wi-Fi available and the device powered, at a safe temperature. Android may still stop a background app; no uninterrupted availability is guaranteed.

To enable boot startup, install [Termux:Boot](https://github.com/termux/termux-boot) from the **same source/signing family** as Termux, then launch Termux:Boot once. Back up or inspect any existing boot scripts. From this repository's source folder run:

```bash
bash install.sh --enable-boot
```

The optional setup waits 30 seconds after boot, starts a local launcher with a wake lock, avoids starting a second managed launcher, and attempts limited retries for abnormal Homebridge exits. It will not replace an existing Homebridge boot entry. Stop any manually running Homebridge instance before using this launcher; it cannot detect every separately started copy. The log stays in the local installer data directory and may contain private pairing/device information. If the process repeatedly fails, inspect the log rather than leaving it in a crash loop.

## Migrate an existing Mac installation without re-pairing

If you already paired Homebridge with Apple Home, do **not** create a new bridge identity.

- Back up the entire existing Homebridge storage directory privately (normally `~/.homebridge`). At minimum preserve `config.json`, `persist/`, and `accessories/`; preserve additional plugin files if relevant.
- Stop the Mac's Homebridge before starting the copy on Android. Never run both with the same bridge identity.
- Transfer your backup securely, create the Android storage directory, and restore the data with appropriate permissions. Do not upload these files to GitHub. Install all other configured plugins before starting Homebridge, or use a separate bridge for the new host.
- Run the installer on Android. Use the wizard's existing-device update option to replace a Mac-specific `pythonPath` with the Android interpreter, keeping existing names, presets and credentials. Use the same ID. Repeat for each configured LEDVANCE light. Do not alter the bridge username, PIN, or existing accessory names.
- Start Homebridge from Android and verify the accessories in Apple Home and on HomePod. If pairing fails, stop Android and restore your known working Mac backup; do not immediately reset HomeKit.

## Troubleshooting

- If Node or Python packages fail, use a current supported Termux installation and check its package-manager errors. The installer intentionally avoids a forced full system upgrade.
- Confirm Homebridge 2.x and TinyTuya load successfully.
- Make sure devices and host can communicate locally; guest networks can block LAN access.
- If a lamp does not respond, check that its IP, key, device ID and protocol are correct. See [device setup](device-setup.md).
- Treat this automated host installer as a candidate until it has been physically tested again.
