# Technical compatibility and settings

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
| Android | Previous v0.2.3 Termux setup on Pixel 7; guided installer not yet physically retested |
| Windows | Not verified |

## Configuration reference

| Field | Default / purpose |
| --- | --- |
| `accessory` | `LedvanceTinyTuya` |
| `name` | Your unique lamp name; retain the old name during an upgrade |
| `id`, `ip`, `key` | Your device's ID, LAN address and private local key |
| `pythonPath` | Optional absolute path to Python with TinyTuya; defaults to the managed installer environment |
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

Set `PYTHON` to an alternate interpreter if needed. GitHub Actions is configured to run Python tests, Node/Homebridge regressions, and actual Node-to-Python IPC with a fake device on macOS and Linux, and build an installable tarball on success. Existing physical-lamp results are not a guarantee of other hardware support. The new guided installer and package still require a physical regression check on both Mac and Pixel 7.

See the [GitHub release checklist](docs/release.md) for the first push and validation steps.
