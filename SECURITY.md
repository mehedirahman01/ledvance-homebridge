# Security and privacy

This project controls a local device using its device ID, LAN address, and local key. Use it only with devices and accounts that you own or are authorized to administer.

- Never commit or share a real Homebridge configuration, local key, Tuya device inventory, cloud account credentials, or raw debug logs. Homebridge stores the configured key locally; protect that directory and its backups.
- For bug reports, redact credentials, device IDs, private addresses and usernames.
- Do not expose Homebridge's management interface to the public internet. This release adds no web server or remote authentication endpoint.
- No telemetry, cloud relay, or vendor firmware modification is included. The local controls depend on the network and host remaining available.

If you discover a security problem, do not post exploit details or credentials in a public issue. Use the repository's private vulnerability reporting feature if available, or contact the maintainer privately.
