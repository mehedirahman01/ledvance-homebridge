# Release checklist

This repository is prepared for GitHub but must not be mistaken for an already-published release.

## Before the first public release

- [ ] Decide on a repository name (suggested: `ledvance-homebridge`) and whether it is public or private.
- [ ] Choose the intended license. Package metadata is deliberately `UNLICENSED` until the owner decides.
- [ ] Run `npm test` and `npm run pack:check`.
- [ ] On the original Homebridge host, install the candidate after saving a backup of the working version.
- [ ] Check the actual lamp: on/off, rapid brightness slider movement, saturated RGB, all white-mode presets, swatch aliases, Siri/Home automations and recovery after Wi-Fi interruption. See [the full checklist](controls.md).
- [ ] Confirm the filled Homebridge configuration, local keys, device exports and logs are not tracked in Git.
- [ ] Verify the required GitHub Actions checks complete on the repository.

## First push

Create an empty GitHub repository under your own account, then open a Terminal inside this source directory:

```bash
git init -b main
git add .
git diff --cached --stat
git diff --cached --check
git commit -m "Initial manual-controls release"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

Replace the example URL with your actual new repository URL. Review staged content before committing. Do not initialize a second README remotely if pushing this initial history.

## Create a release after validation

After CI and physical tests pass:

```bash
npm pack --ignore-scripts
git tag -a v0.3.1 -m "Manual-controls-only release"
git push origin v0.3.1
```

Create a GitHub Release from that tag and attach `homebridge-ledvance-tinytuya-0.3.1.tgz` (or use the identical package built by CI). The workflow builds an artifact but does **not** make a public release or publish to npm automatically.

Use the changelog for the release notes. Do not claim support for hardware or operating systems that have not been independently tested.
