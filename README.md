# LEDVANCE SMART+ for HomePod & Apple Home

**Control compatible LEDVANCE SMART+ Wi-Fi lights using your HomePod, Siri and Apple Home — even without native HomeKit support.**

## Why I built this

I wanted to control my LEDVANCE SMART+ Wi-Fi bulb with my HomePod. Apple Home or HomeKit compatibility was not listed for my bulb, and when I tried to add it to Apple Home, I couldn't connect it directly.

Rather than replace a perfectly good light, I built this local Homebridge integration. I first got it working on my Mac, then moved the bridge to a spare Pixel 7 running Termux so I could use my HomePod even when the Mac was off.

This is for owners of compatible bulbs with the same problem. It does not claim that every LEDVANCE device lacks native Apple Home support or that every model is supported by this plugin.

## How it works

![HomePod or Apple Home sends commands to Homebridge on an always-on Mac or Android phone; the LEDVANCE plugin uses TinyTuya to reach the compatible Wi-Fi bulb locally.](assets/architecture.svg)

Your HomePod is the voice controller, not the bridge host. Once set up, everyday light commands travel over your local Wi-Fi without a vendor-cloud round trip.

## What you can do

- Turn lights on/off, dim them, select RGB colours, and use real warm-to-cool white LEDs.
- Ask Siri on your HomePod to control individual lights, rooms and Apple Home scenes.
- Use Warm White, Neutral White, Cool White and Night Light presets; optionally add RGB presets.
- Use multiple compatible lamps with separate names and keys.
- Correct the common RGB-vs-white brightness issue and Apple's white-colour swatch behaviour.
- Avoid conflicting slider commands through serialized writes, coalescing, status verification and connection recovery.
- Reuse an old Android phone as an always-on host while your Mac is off, with optional Termux boot and recovery setup.

## Get started

You need a compatible LEDVANCE SMART+ RGB+CCT Wi-Fi bulb, its private local key, device ID, LAN IP, protocol version, and a Homebridge host. On the originally tested lamp, the local key was available in the LEDVANCE app: select the light and open its **device settings**. Enter the key and other device details into the guided setup; the wizard checks the device without changing its state. [How to find device details](docs/device-setup.md).

### Mac (Homebridge already installed)

1. Download this repository's ZIP using **Code → Download ZIP** and extract it.
2. Open Terminal in the extracted folder and run:

   ```bash
   bash install.sh
   ```

3. Follow the prompts to prepare Python, install the plugin and configure your lamp(s). Restart the existing Homebridge service.
4. Open Apple Home or ask Siri on your HomePod to control the lamp.

If Homebridge is not installed yet, follow the [official native macOS setup](https://github.com/homebridge/homebridge/wiki/Install-Homebridge-on-macOS) first. Node.js 20+ (use a version supported by Homebridge 2.x) and Python 3 must be available. The installer will report missing prerequisites. See [macOS setup and troubleshooting](docs/macos.md).

### Android (spare phone / Termux)

1. Install [Termux](https://github.com/termux/termux-app#installation) from a trusted source. Open it.
2. Run:

   ```bash
   pkg install git
   git clone https://github.com/mehedirahman01/ledvance-homebridge.git
   cd ledvance-homebridge
   bash install.sh
   ```

3. Accept the dependency and Homebridge installation prompts, enter your lamp's details in the guided wizard, and follow the printed startup command.
4. Pair Homebridge to Apple Home using its QR code or pairing code. Keep the phone powered and connected to Wi-Fi.

For automatic startup after reboot, install **Termux:Boot from the same trusted distribution as Termux**, open it once, and use `bash install.sh --enable-boot`. [Full Android guide, including migration without re-pairing](docs/android.md).

### Adding another lamp

Run `bash install.sh --configure-only` to configure another verified lamp without reinstalling. The wizard preserves the existing bridge identity, accessories and custom settings; a read-only test must succeed before a device is saved. It makes a private backup when editing an existing configuration.

If you already use Homebridge Config UI, the installed plugin includes a Settings form for manual lamp configuration. Leave Python path blank when using the guided installer. Existing installations with a custom interpreter may keep it.

**Do not run two copies of the same Homebridge bridge identity at once.** Keep secrets private and stop Homebridge before editing its configuration.

## What has been tested?

| Setup | Status |
| --- | --- |
| LEDVANCE SMART+ E27 RGB+CCT, protocol 3.5 | Previous physical control tested |
| Mac-hosted Homebridge 2.x | Previous physical setup tested |
| Pixel 7 / Termux, v0.2.3 | Previously working as a separate Homebridge host |
| New guided installer and v0.4.0 package | Automated checks; physical regression still required |
| Other bulbs using protocol 3.3/3.4 | Code accepts the protocols, device layout must be independently verified |
| iPhone, iPad and HomePod | Controlled through Apple Home / Homebridge |
| Other operating systems and models | Not independently verified |

[Technical compatibility and full settings](docs/compatibility.md) · [Control details and troubleshooting](docs/controls.md) · [Developer and release notes](docs/release.md)

## A note on compatibility

The custom TinyTuya backend supports local control of the tested Tuya 3.5 bulb, including the native white-light and RGB behaviour. Other models require independent verification. The current release is manual-controls only; experimental screen, camera, audio, music and ambient synchronization are intentionally excluded.

## Privacy and project status

The plugin uses the locally installed Python TinyTuya library. It does not include credentials, a cloud relay, telemetry, custom web server, or media capture. Initial lamp pairing or obtaining your local key may still need an authorized cloud/account flow. Never publish your filled Homebridge configuration, local key or backup.

This is an unofficial independent project, not affiliated with or endorsed by LEDVANCE, Apple, Tuya, Homebridge or TinyTuya. See [SECURITY.md](SECURITY.md).

## License

This project is released under the [MIT License](LICENSE). It uses the separately installed [Homebridge](https://github.com/homebridge/homebridge) (Apache-2.0) and [TinyTuya](https://github.com/jasonacox/tinytuya) (MIT); each retains its own license. These upstream projects are not bundled in this repository.
