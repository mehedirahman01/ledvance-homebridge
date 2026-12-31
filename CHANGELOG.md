# Changelog

## 0.4.0 — guided setup release candidate

- Add the original HomePod problem statement, local-control architecture diagram, and MIT license.
- Add macOS/Termux installer, private device setup wizard with a read-only compatibility check, and Homebridge Settings schema.
- Support optional Termux:Boot startup with limited recovery and document migration without re-pairing.
- Promote HomePod and Siri in the README; keep experimental media sync excluded.
- Document the tested lamp’s local-key retrieval from LEDVANCE app device settings. Physical regression is still pending.

## 0.3.1 — manual-controls-only public release candidate

- Preserve the existing accessory identity, native white/RGB controls, presets, exact swatch mappings, serialized command handling, and write verification.
- Exclude the entire experimental media and ambient synchronization dashboard; there is no capture feature, server, sync controller, or persistent sync worker in this release.
- Add clean source-only repository layout, fresh setup instructions, a fictional configuration example, privacy guidance, and automated hardware-free tests and package builds.
- Retain the old manual backend and add a real Node-to-Python transport regression using a mock TinyTuya module.

## Internal versions

- 0.2.3: Exact observed Apple Home white swatch aliases.
- 0.2.2: Native white LED selection and approximate white-palette detection.
- 0.2.x: Mode presets, independently configurable brightness, verified writes, and improved slider coalescing.

Experimental 0.3.0 sync work is not included in this release.
