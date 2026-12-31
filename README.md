# LEDVANCE Homebridge (local)

An unofficial Homebridge accessory for compatible LEDVANCE SMART+ RGB+CCT Wi-Fi bulbs, using TinyTuya to communicate directly with devices on your local network.

Control a compatible lamp from Apple Home and Siri without requiring a vendor-cloud connection for everyday commands. The Homebridge host must be running and able to reach the lamp over your LAN.

## Features

- Power, brightness, RGB colour, and native warm-to-cool white temperature.
- Warm White, Neutral White, Cool White, and Night Light switches; optional red, green, and blue switches.
- Apple's observed white-colour swatches mapped to the bulb's real white LEDs instead of dimmer RGB combinations.
- Serialized commands, coalesced slider changes, verified writes, retries for incomplete status reads, and recovery after connection problems.
- Multiple lamps configured individually, if they use the supported device layout.
- Apple Home scenes, Siri, and Home automation through Homebridge.

The first public release is manual-controls only. Experimental screen, camera, audio, music, and ambient synchronization are not included.

## Compatibility

This is **not a universal LEDVANCE or Tuya plugin**. The tested implementation targets RGB+CCT Wi-Fi bulbs with these Tuya data points (DPs):

| DP | Meaning |
| --- | --- |
| 20 | Power |
| 21 | Mode (`white` or `colour`) |
| 22 | White brightness (10–1000) |
| 23 | White colour temperature (0–1000) |
| 24 | 12-character hexadecimal HSV (RGB colour) |

The original integration was used with a Mac-hosted Homebridge and a compatible LEDVANCE lamp using Tuya protocol 3.5. Protocol versions 3.3 and 3.4 are accepted by the code, but only use them after verifying that your own device has the same DP format. Other models, vendor scenes, hardware countdown, Adaptive Lighting and power-on options aren't established or implemented.

| Platform | Role / support |
| --- | --- |
| macOS | Existing tested Homebridge host setup |
| Linux / Raspberry Pi | Intended host; mocked CI, no physical-device validation claimed |
| iPhone / iPad | Apple Home and Siri through the paired Homebridge |
| Android | No native app or supported host package in this release |
| Windows | Not verified |

## Requirements

- Homebridge 2.x already installed and paired to Apple Home.
- Node.js 20+ (the plugin declares support for Homebridge 2.x).
- Python 3 (Python 3.11 in CI) with [TinyTuya](https://github.com/jasonacox/tinytuya) installed.
- A compatible bulb already connected to your Wi-Fi.
- Its device ID, current LAN IP, local key, and protocol version.

Obtain the last four values for your own device using TinyTuya's documented discovery/setup process and your authorized account. The project does not include credentials, a cloud account connector, or a method for extracting secrets from a vendor application. Local control uses these values; account setup or obtaining a local key may still require a vendor-supported/cloud setup flow. Keep the key and any device exports private. A DHCP reservation is recommended to keep the bulb's IP stable.

## Install from source

Download or clone this repository, then open a Terminal in its root. The following example is for a macOS/Linux host. Use the same host and package installation context as your existing Homebridge service.

1. Prepare Python. If your working installation already has a TinyTuya environment, reuse its Python interpreter instead.

   ```bash
   python3 -m venv "$HOME/.local/share/ledvance-homebridge/venv"
   "$HOME/.local/share/ledvance-homebridge/venv/bin/python" -m pip install -r requirements.txt
   "$HOME/.local/share/ledvance-homebridge/venv/bin/python" -c 'import tinytuya; print("TinyTuya available")'
   ```

   Use the **absolute path** to that Python interpreter below, and make sure the Homebridge service user can execute it.

2. Build the local npm package and install it into the global npm environment used by Homebridge.

   ```bash
   npm pack --ignore-scripts
   sudo npm install -g --offline --no-audit --no-fund --ignore-scripts ./homebridge-ledvance-tinytuya-0.3.1.tgz
   ```

   Use `sudo` only if your installation requires it; installations managed by the Homebridge UI or a different service account may need that environment instead. If using a downloaded release tarball, skip the pack step. This plugin is not being published to the public npm registry as part of this source release.

3. In the existing Homebridge configuration, add the following object to the existing `accessories` array. Do **not** overwrite the entire config or change your bridge pairing settings.

   ```json
   {
     "accessory": "LedvanceTinyTuya",
     "name": "Smart Light",
     "id": "REPLACE_WITH_DEVICE_ID",
     "ip": "192.0.2.10",
     "key": "REPLACE_WITH_LOCAL_KEY",
     "pythonPath": "/absolute/path/to/venv/bin/python",
     "version": 3.5
   }
   ```

   All placeholders, including the example-only address, must be replaced with actual values on your host. See [the configuration example](examples/config.example.json) for additional options. Never commit your filled configuration to Git.

4. Restart Homebridge from its UI, or, if your host uses the `hb-service` installation:

   ```bash
   sudo hb-service restart
   ```

5. Open Homebridge Accessories and Apple Home. Confirm power, brightness, RGB, white temperature, and the four standard mode switches. A compatible new lamp can be added as another accessory object with its own device details.

## Upgrading an existing installation

The npm package identity (`homebridge-ledvance-tinytuya`), registered accessory name (`LedvanceTinyTuya`), and primary service identity are unchanged. Keep your existing accessory names, configuration, and pairing intact.

On a Mac using a conventional global npm and `hb-service` installation, the optional wrapper backs up your installed plugin, builds a new local package, prompts before installing it and prints a rollback command:

```bash
bash scripts/upgrade.sh
```

For other installation methods, use their normal plugin management process and keep a backup first. No Homebridge configuration migration is required. Existing sync-related settings are unused by this manual-only release and can be removed from the accessory object. If a hardware regression occurs, reinstall the previous tarball and restart the service.

## Configuration reference

| Field | Default / purpose |
| --- | --- |
| `accessory` | `LedvanceTinyTuya` |
| `name` | Your unique lamp name; retain the old name during an upgrade |
| `id`, `ip`, `key` | Your device's ID, LAN address and private local key |
| `pythonPath` | Absolute path to a Python interpreter with TinyTuya |
| `version` | 3.5; also accepts 3.3 or 3.4 |
| `minMired`, `maxMired` | 153 and 370; approximate white-temperature limits |
| `presets` | `warmWhite`, `neutralWhite`, `coolWhite`, `nightLight`; use `[]` for no switches |
| `presetBrightness` | Override individual preset brightness percentages |
| `presetPrefix` | Optional name prefix for mode switches on multiple lamps |
| `pollSeconds` | 15; clamped to 5–120 seconds |
| `whiteAliases` | Optional replacement list of exact HSV-to-white temperature mappings |
| `whitePaletteMatch` | `true`; approximate white palette matching |
| `whiteSaturationThreshold` | 10%; near-neutral colours use the native white LEDs |
| `debugControls` | `false`; diagnostic control logs; turn off after use |

Read [manual controls and troubleshooting](docs/controls.md) for all mode behavior, white aliases and the hardware validation checklist.

## Development and validation

The package has no npm runtime dependencies; TinyTuya is installed separately into Python. Only hardware-free mocks run in automated tests.

```bash
npm test
npm run pack:check
```

Set `PYTHON` to an alternate interpreter if needed. GitHub Actions is configured to run Python tests, Node/Homebridge regressions, and actual Node-to-Python IPC with a fake device on macOS and Linux, and build an installable tarball on success. Existing physical-lamp results are not a guarantee of other hardware support. This repackaged version still needs a regression check on the real Mac/Homebridge/bulb before being advertised as physically verified.

See the [GitHub release checklist](docs/release.md) for the first push and validation steps.

## Privacy and support

No device credentials are shipped or logged intentionally. The release includes no web server, analytics, media capture, cloud relay, or vendor firmware modifications. See [SECURITY.md](SECURITY.md) before reporting faults or submitting screenshots/logs.

This is an independent community project, not affiliated with or endorsed by LEDVANCE, Tuya, Apple, Homebridge, or TinyTuya. The names identify the compatible ecosystem. No vendor firmware or proprietary assets are distributed.

## License

The source is currently marked `UNLICENSED`; an open-source license must be selected by the owner before third-party reuse, redistribution, or contributions are invited. The package uses TinyTuya as an external dependency, which retains its own license.
