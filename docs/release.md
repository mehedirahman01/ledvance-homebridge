# Release checklist

The guided installer is a release candidate. Keep the known working plugin installed until validation is complete.

- [x] Repository is licensed under MIT; the license file and package metadata agree.
- [ ] Run `npm test` and `npm run pack:check`.
- [ ] On the original Mac, confirm the subcommands, device wizard, existing-config migration, and installed GUI settings.
- [ ] On Pixel 7, confirm fresh Termux installation, existing pairing migration, multiple lamps, boot and recovery.
- [ ] Verify on/off, white modes, RGB, slider coalescing, white swatch mappings, Siri and HomePod with the Mac off.
- [ ] Confirm that the documented device-settings key retrieval is still available on the tested app/version; never include any credentials.
- [ ] Ensure no Homebridge configuration, key, device inventory or personal logs are tracked.
- [ ] Verify GitHub Actions checks complete on the candidate branch.

After successful checks and maintainer approval, merge the candidate and create the version tag. GitHub Actions builds an installable npm tarball but does not publish to npm or create a release automatically. Attach the resulting `homebridge-ledvance-tinytuya-0.4.0.tgz` to the GitHub Release, alongside the automatically provided source ZIP. Do not claim compatibility with untested models.
