# Device details (one-time setup)

Connect your own LEDVANCE SMART+ Wi-Fi lamp in the LEDVANCE app first, as normal. Keep it on your local Wi-Fi network.

## Find the details in the LEDVANCE app

On the originally tested LEDVANCE SMART+ RGB+CCT lamp, the local key was available in the lamp’s device settings:

1. Open the **LEDVANCE SMART+ Wi-Fi app**.
2. Select your lamp and open its **device settings**.
3. Look for its **local key** in the device information/settings. Copy it privately; the setup wizard asks for it without displaying it.
4. Note the lamp’s device ID and LAN IPv4 address. If the IP is not shown in the app, check your router’s connected-device list. Use protocol **3.5** for the previously tested lamp.

App versions, account regions, and device models can differ. This is the owner’s observed procedure, not a guarantee that every LEDVANCE app version exposes the same fields. If the local key or device ID is not shown, consult [TinyTuya’s authorized device discovery/setup documentation](https://github.com/jasonacox/tinytuya). A generic Tuya-account flow is not guaranteed to list LEDVANCE devices; this installer does not attempt to extract keys automatically or bypass account protections.

## Set up the bridge

Run the guided installer and enter the information for **your own** lamp. It performs a read-only status check and saves the accessory only if it receives a compatible response.

Keep local keys, cloud credentials, device IDs, and exported inventories private. Do not post screenshots of the device settings containing secrets, or upload your Homebridge configuration or backups to GitHub.

Once the credentials are available, everyday commands do not depend on the vendor cloud. A DHCP reservation can help prevent the IP address changing. If the lamp is reset or re-paired, its identifier/key may change.
