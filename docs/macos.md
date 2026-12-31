# macOS: HomePod bridge host

This path is for an existing native Homebridge 2.x installation, not the Homebridge VM or a separately managed container. If new to Homebridge, follow the [native macOS installation guide](https://github.com/homebridge/homebridge/wiki/Install-Homebridge-on-macOS). Install Python 3 if it is missing; the guided installer does not silently install Homebrew or replace your system Node/Python. Use a Homebridge-supported Node version (20+ as declared by the plugin).

Download/extract the source ZIP, open Terminal in that folder, and run `bash install.sh`. The installer creates a separate Python environment, installs TinyTuya in it and builds/installs the local npm plugin. If the global npm directory requires administrative access, the installer asks before using sudo for the plugin. Run it as the same user whose Homebridge service/config you use.

For a nonstandard Homebridge storage directory, use `bash install.sh --config /path/to/config.json`. Stop Homebridge before the wizard writes configuration. It creates a private backup and preserves existing bridge identity and other accessories. Restart via the same Homebridge UI/service as before. If you have not paired Homebridge, use its QR code in Apple Home.

The Mac must remain awake and on the same local network; HomePod cannot run Homebridge by itself. A spare Android phone is another host option.

For a new lamp, use `bash install.sh --configure-only`, or Homebridge's plugin Settings form. For manual install from a prebuilt tarball, prepare the Python environment first and install the tarball in the existing Homebridge plugin environment; see [technical settings](compatibility.md).
