# Manual light controls

These controls are part of the existing accessory. The package name and accessory registration have deliberately stayed unchanged to preserve existing HomeKit pairing.

## Controls

- Power, 1–100% brightness (positive slider values turn the light on; 0% turns it off), RGB hue and saturation, and warm-to-cool white temperature.
- Warm White (estimated 2700 K), Neutral White (4000 K), Cool White (estimated 6500 K): use the real white LEDs and set brightness to 100% by default.
- Night Light: warm white, 10% brightness.
- Warm White and Night Light are mutually exclusive at the configured night brightness. Warm White can restore full brightness directly from Night Light. All preset levels are independently configurable with e.g. `"presetBrightness": {"warmWhite": 75, "neutralWhite": 100, "coolWhite": 100, "nightLight": 10}`.
- Mode switches turn the bulb on when activated. Turning an active mode switch off turns the bulb off; turning an inactive switch off does nothing.
- Optional red, green and blue mode switches. To add them, edit the existing accessory object's config using the Homebridge JSON editor:
  `"presets": ["warmWhite", "neutralWhite", "coolWhite", "nightLight", "red", "green", "blue"]`
  To disable presets and keep only the primary light, set `"presets": []`.
- Apple Home scenes, scheduled automations, timers/auto-off automations and Siri may use these modes or the normal light controls. The LEDVANCE app's proprietary animated scenes and hardware countdown aren't exposed.
- The assumed endpoint configuration is unchanged: `minMired: 153`, `maxMired: 370`. Verify the exact specs if the model number becomes available.
- Requests are serialized with a single in-flight operation; slider events during that operation are coalesced into the next batch. Intermediate stale results are not published over pending writes. Incomplete status reads are retried up to three times. Write confirmation must contain every changed data point from fresh status reports; unchanged fields can be filled from the immediately preceding read. Status polling every 15 seconds. Poll interval configurable with `pollSeconds`.
- A short "No Response" is possible if the Wi-Fi, bulb or Mac is unavailable.

## Additional lamps

Multiple accessories are supported, but **only after independently verifying** the DPS layout. The current backend is for RGB+CCT bulbs with DPS 20–24 and 12-character HSV. It accepts Tuya protocol 3.3, 3.4 or 3.5 via the optional `version` config field (default 3.5). This does not establish that any particular 3.3 lamp has the same layout.

If another RGB+CCT lamp has the same layout, add a second accessory object with its own name, device ID, IP address, key, version and Python path. Set `presetPrefix` to an appropriate unique name such as "Table" if exposing its white modes, or `presets: []` if no presets are desired. Do not copy one lamp's key to another or send keys to anyone. Stabilize the lamps' LAN IPs via DHCP reservation if possible.

## Validation

Mock tests cover status fragments, stale/missing acknowledgements, unconfirmed writes, mode presets, mode transitions, independent preset brightness, rapid slider updates under simulated network delay, protocol configuration, and fake Homebridge registration. They do not prove live behavior on the actual bulb or Home app. Test the new version on your Mac; note any issues in Homebridge logs. Adaptive Lighting, vendor effects, power-on behavior and unverified DPS (34/41) are not implemented.

## Hardware test checklist

1. Choose Night Light: the primary light brightness should become 10%.
2. Choose Warm White: brightness should become 100%. Try Neutral White and Cool White as well.
3. In the **primary light** tile, select 25%, 50%, then 100%, waiting a moment for each. Check the physical bulb and app reading.
4. Swipe the brightness slider quickly from low to high. The last selected value should win; temporary delays may remain due to Tuya communication.
5. If the light still does not match the final selected brightness, compare Homebridge Accessories and Apple Home and send the relevant logs (do not include local keys). The 10–1000 device scale is based on the model's previous status and direct TinyTuya tests, not independent hardware measurements.

## White LED / RGB channel correction (0.2.2)

The reported live discrepancy was: Homebridge in colour mode, DP22=1000, HSV=00fb003203e8 (hue 251 degrees, saturation 5%, value 100%), while the original app used white mode with brightness DP22=1000. This release treats near-neutral colour selections (default saturation <=10%) as true white and preserves the stored white temperature. It recognizes close HSV matches to the HAP white-temperature palette when both hue and saturation arrive in the same batch, including warm whites. An explicit white temperature selection wins over same-batch mirrored HSV writes. RGB and white data points are never mixed in one mode-setting packet.

This heuristic intentionally treats very low-saturation RGB colours as white; set `"whiteSaturationThreshold": 0` to only convert zero saturation, or `"whitePaletteMatch": false` to disable approximate HAP palette matching. Extreme pastel colours near the white curve may be rendered with white LEDs rather than RGB. Saturated RGB stays RGB. True RGB brightness still uses the hardware's available output; the firmware cannot be made brighter by sending a value above 1000.

To diagnose: select white/warm white at 100%; verify DP21 is white, DP22=1000. Then compare a saturated red or blue at 100% in Apple Home and the original LEDVANCE app. Compare DP21 and the 12-character DP24, especially its final four hexadecimal digits (03e8 = 1000). If both apps give matching DP24 and the same physical brightness, the difference between RGB and white is likely a limit of the LEDs rather than a software bug.

If a mode still changes unexpectedly, set `"debugControls": true` in the accessory config and restart. The logs show the requested control fields and confirmed mode, brightness, and temperature, without the local key. Remove this option after collecting the needed logs.

## Exact Apple Home swatch aliases (v0.2.3)

Based on the one tested bulb's logs, the five observed Apple Home default pastel swatches are now mapped to these approximate native white LED settings:

| Observed hue/saturation | Nominal target | Mode |
|---|---|---|
| 222 / 20 | 6500 K cool white | white |
| 251 / 5 | 5000 K daylight white | white |
| 28 / 23 | 4000 K neutral white | white |
| 30 / 48 | 3200 K warm white | white |
| 30 / 67 | 2700 K warmest white | white |

Preset selection preserves the main brightness; it won't force 100% unless the brightness was already set to 100%. The observed purple (255/68) and saturated RGB colours remain RGB. This does not change the order, number or graphical appearance of Apple Home swatches; pale/orange swatches are deliberately interpreted as white-temperature selections rather than literal RGB, so the emitted white may look less saturated than their icons. The temperatures are nominal and depend on the assumed bulb endpoints.

To customize the exact aliases, set an array in the existing accessory config, replacing the default list, for example:

```json
"whiteAliases": [
  {"hue":222,"saturation":20,"kelvin":6500},
  {"hue":251,"saturation":5,"kelvin":5000},
  {"hue":28,"saturation":23,"kelvin":4000},
  {"hue":30,"saturation":48,"kelvin":3200},
  {"hue":30,"saturation":67,"kelvin":2700}
]
```

Set `"whiteAliases": []` if you want to disable these exact mappings. Other custom colors that are not aliases follow the prior white-palette heuristic and RGB logic. Use `"whitePaletteMatch": false` and `"whiteSaturationThreshold": 0` for more literal RGB selection outside the aliases. Keep using `"presets": []` if you have removed virtual switches.

Test all five swatches at 100%, then test purple. In debug logs, five white swatches should confirm `mode=white`, and purple should confirm `mode=colour`. No RGB brightness is boosted above the bulb's maximum. The actual bulb and Apple Home UI still require a physical test.
