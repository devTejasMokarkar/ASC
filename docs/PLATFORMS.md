# Platform support

ASC 0.6.0 is a public preview. Linux is the only platform with a manually confirmed iPhone video session on the development computer. Windows/macOS code paths and native CI checks are included; this does not establish native device validation or an end-user installer for those platforms.

| Computer | Distribution | Receiver/output | Validation |
|---|---|---|---|
| Ubuntu/Debian Linux | .deb package; source | System UxPlay and GStreamer; X11 compatibility mode or Wayland output | Prior manual iPhone video confirmation on development Linux/X11; current automated UI/process tests |
| Other Linux | Source | Distribution UxPlay/GStreamer | Not device-tested |
| Windows 10/11 | Experimental source; Python 3.10+ with Tk | UxPlay built in MSYS2 UCRT64/MINGW64; native Direct3D output | Unit tests passed on native GitHub runners with Python 3.10 and 3.12; real iPhone validation pending |
| macOS | Experimental source; Python 3.10+ with Tk | Native UxPlay/GStreamer; automatic output or osxvideosink | Unit tests passed on native GitHub runners with Python 3.10 and 3.12; real iPhone validation pending |

## Automatic install

Help → Connection check offers an **Install now** button wherever ASC knows
a real automatic path for what's missing (`asc/dependencies.py`):

- **Debian/Ubuntu-family Linux**: runs `apt-get install` for the same
  packages the `.deb` depends on, through `pkexec` (a graphical polkit
  prompt, no terminal needed). Other Linux package managers (dnf, pacman,
  ...) aren't covered yet; use the manual command shown below Install now.
- **macOS**: installs USB trust tools (`libimobiledevice`, `usbmuxd`)
  through Homebrew, if it's installed. UxPlay/GStreamer have no Homebrew
  formula, so they come from an ASC-published runtime bundle instead (see
  below), once one is published.
- **Windows**: nothing in this dependency set is on `winget`, so everything
  comes from the ASC-published runtime bundle.

The manual copy-command link stays available everywhere as a fallback —
unsupported distro, no `pkexec`, no network, or no bundle published yet.

## Windows source preview

Until ASC publishes a runtime bundle, follow [upstream Windows setup](https://github.com/FDH2/UxPlay#building-uxplay-on-microsoft-windows) for UxPlay, media plugins, discovery support, and private-network firewall permissions. ASC can find `uxplay.exe` on PATH or in standard `C:/msys64/ucrt64/bin`, `mingw64/bin`, and `clangarm64/bin` locations, or in `runtime/bin` once a bundle is installed there. Otherwise set its location in Settings → More settings. Keep the UxPlay DLLs beside its executable. Extract ASC and run `run.bat`. This is a developer preview, not a one-click Windows installer.

## macOS source preview

Until ASC publishes a runtime bundle, follow [upstream macOS setup](https://github.com/FDH2/UxPlay#building-uxplay-on-macos-intel-x86_64-and-apple-silicon-macs). ASC discovers UxPlay on PATH, common Homebrew/MacPorts paths, and `runtime/bin`, including when launched outside a terminal. Use Python with working Tk support, then run `./run.command`. No signed/notarized ASC .app or .dmg is supplied yet.

## Configuration and runtime

Configuration lives at `%APPDATA%/ASC/settings.json` on Windows, `~/Library/Application Support/ASC/settings.json` on macOS, and `$XDG_CONFIG_HOME/asc/settings.json` on Linux. `ASC_CONFIG_DIR` overrides all three. Explicit `ASC_ENGINE` or Settings engine paths take priority; invalid explicit choices never silently select another executable.

Compatibility video chooses a platform output: X11 or native Wayland on Linux, Direct3D 11 on Windows, and osxvideosink on macOS. Old Linux preferences do not force X11 on another platform. Automatic output is the default for fresh macOS/Windows profiles.

Bundled runtimes use `runtime/bin/uxplay[.exe]`, `runtime/lib/gstreamer-1.0`, and `runtime/libexec/gstreamer-1.0/gst-plugin-scanner[.exe]`. `asc/dependencies.py` can fetch and sha256-verify one from a URL recorded in `asc/runtime_manifest.json`, but no bundle is published yet (both entries are `null`), so Install now has nothing to fetch on Windows/macOS until a build is published and that file is updated. No third-party binaries are bundled in this preview. The Linux package installs dependencies through the package manager, requiring internet and normal admin approval where missing.

## Before a stable all-platform announcement

Native build/install, network discovery, pairing, video, sound, rotation, stop/reconnect, and upgrade tests must pass on each target OS/architecture. Signing and native installers remain release work. CI unit success must not be reported as successful phone mirroring.

CI evidence for the public-preview code: [all seven jobs passed](https://github.com/devTejasMokarkar/ASC/actions/runs/48526948327), including native unit tests on Linux/Windows/macOS and Linux UI/package checks. This is not a native phone-stream validation report.
