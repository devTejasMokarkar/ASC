# ASC

**Screen mirroring, simply.**

A free, open-source desktop companion for mirroring an iPhone or iPad to your computer. ASC has no account, ads, subscription, app telemetry, watermark, or artificial time limit. Version 0.3 is a Linux preview.

![ASC Connect](screenshots/asc-connect.png)

## Install (recommended)

Use the ASC `.deb` installer in `dist/` on Ubuntu/Debian. Open it with a compatible graphical package installer and select Install. The package manager installs ASC and its required mirroring, media, discovery, and USB components together. Open **ASC** from your applications menu afterward.

No separate component downloads or pip setup are required. The first installation needs internet access for missing distribution packages and the normal system administrator approval. This is a dependency-managed installer, not an offline bundle. See [installation instructions](packaging/INSTALL.md).

Terminal fallback: `sudo apt install ./dist/asc-screenmirror_0.3.0_all.deb`.

## Run from source (developers)

`./run.sh` starts the source version. It requires Python 3.10+, Tk, and the external components listed in `packaging/build_deb.py`. No pip packages are needed. `./run.sh --check` checks engine discovery without a desktop display. A custom UxPlay executable can be selected in Preferences → Advanced options.

Build the installer with `python3 packaging/build_deb.py`.

## Connect

1. Put the computer and your iPhone/iPad on the same local network.
2. Open ASC and select **Start & guide me**. If a component is missing, **Set up mirroring** opens Help.
3. On your device, open Control Center → Screen Mirroring → **ASC** (or your saved receiver name).
4. If asked, read the pairing PIN in **Session details**.
5. The stream opens in UxPlay’s separate video window. Select **Stop receiver** to end the session.

Preferences apply at the next start. If you upgrade from 0.1, saved receiver names remain unchanged. Use Help → Connection check for missing engine/media components. This check cannot confirm network discovery or a live stream.

## USB trust setup and automation

USB trust setup is optional and **does not provide USB video mirroring**. The ASC installer includes its dependencies. For source builds only:

```sh
sudo apt install libimobiledevice-utils usbmuxd
```

Choose **USB trust setup → Detect iPhone & request trust**. ASC checks for a connected USB device every four seconds, validates existing trust, and requests pairing when needed. Unlock the phone and approve Apple's Trust prompt on the phone. ASC retries pending pairing up to six times, stops pairing requests if trust is declined, and pauses the assistant when you switch guides or leave Connect. Use Try again to restart attempts. Multiple connected devices require unplugging the extras; ASC never chooses one silently. Device IDs are not included in ASC's own logs or saved preferences. The system USB tools manage pairing records.

After trust succeeds, choose **Continue with Wi-Fi mirroring**. Cable trust is independent of AirPlay. Wi-Fi mirroring does not require USB pairing. Actual device pairing has not yet been verified with hardware.

Enable **Prepare receiver automatically** in Preferences and save to start the receiver when ASC opens or when USB trust succeeds in the assistant. This prepares ASC to receive; it does not start a phone stream or detect a phone joining Wi-Fi. You must still open Control Center → Screen Mirroring on the device and select the receiver. Receiver preparation is attempted once per launch/trust transition; an explicitly stopped receiver is not continuously restarted. System components are not installed automatically.

Apple explains [computer trust approval](https://support.apple.com/en-tm/109054) and [starting Screen Mirroring](https://support.apple.com/en-us/102661). ASC cannot approve these actions for you. The guide tracks manual steps, not confirmed video frames.

## A simpler interface

- **Connect:** a guided Wi-Fi flow with a phone illustration, Next/Back navigation, and an explicit receiver state. A bounded, centered layout avoids stretched cards on large screens. Scrollbars appear only when content overflows.
- **Preferences:** name, audio, PIN, automatic receiver preparation, and Reduce motion. Quality and component location stay under Advanced options.
- **Help:** read-only asynchronous setup checks, an install command you can copy, and session details.
- **Motion:** 120–160 ms button and switch transitions, only on interaction. Reduce motion disables them.

Settings live at `$XDG_CONFIG_HOME/asc/settings.json` (normally `~/.config/asc/settings.json`). Override the containing directory with `ASC_CONFIG_DIR`. Logs stay in memory (latest 1,500 lines) unless exported and can contain pairing PINs or device details. ASC itself sends no analytics and does not install packages or change network settings. The optional USB trust assistant explicitly invokes the system pairing tools after you start it.

## Current boundaries

ASC controls a separately installed [UxPlay](https://github.com/FDH2/UxPlay) receiver. Its process status does not confirm that a phone is connected or that frames are arriving. Some builds use Avahi/Bonjour for discovery. Mirror and audio support, network discovery, and actual output depend on your installed engine and device.

Real-device end-to-end validation is still pending. Windows and macOS have not been verified. USB mirroring, iOS touch/keyboard control, Android support, embedded video, and recording are not implemented in this release.

## Product and brand

Read the [product direction](docs/PRODUCT.md) for research, prioritized differentiators, and release criteria; see the [brand guide](docs/BRAND.md) and editable [mark](assets/brand/asc-mark.svg).

ASC's original code and brand assets are [GNU GPLv3 licensed](LICENSE) (`GPL-3.0-only`). Copyright © 2026 ASC contributors. UxPlay is separately installed and retains its own GPL license. The supplied Scrcpy Deck ZIP is unchanged; ASC does not copy its code, fonts, or artwork. Inspiration: [Scrcpy-GUI-by-EXPOSUREEE](https://github.com/EXPOSUREEE/Scrcpy-GUI-by-EXPOSUREEE). Independent of Apple, Genymobile, and the reference project.

## Validate

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q asc
```

`tests/gui_smoke.py` is an optional desktop integration check using an actual test subprocess and simulated USB states, not a phone stream or actual USB pairing. Tests and setup reports must never be presented as successful real-device streaming tests.
