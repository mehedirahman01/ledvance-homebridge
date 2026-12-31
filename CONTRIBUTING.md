# Contributing

These instructions apply once the owner has selected a license and enabled outside contributions.

1. Use Node.js 20+ and a Python 3 interpreter (Python 3.11 is used in CI).
2. Run `npm test`. This does not require Homebridge, a real bulb, cloud credentials, TinyTuya or media.
3. Run `npm run pack:check` to inspect the installable files before proposing changes.
4. Keep test configurations fictional. Never include a real local key, personal device inventory or raw configuration in a commit.
5. The plugin and registered accessory names are compatibility-critical; changing them can require re-pairing. Please keep the version and behavior stable unless a migration is planned.

Report which model/DPS layout, protocol and Homebridge version you tested. Distinguish mocked tests from physical hardware validation. New hardware compatibility is not established by matching a brand name.

See the README and security guidance before opening a PR.
