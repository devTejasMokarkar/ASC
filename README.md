# ASC

**Screen mirroring, simply.**

[![Platform checks](https://github.com/devTejasMokarkar/ASC/actions/workflows/checks.yml/badge.svg)](https://github.com/devTejasMokarkar/ASC/actions/workflows/checks.yml)

[Website](https://asc-screen-mirroring.wanderingfable4.chatgpt.site/) · [Downloads](https://asc-screen-mirroring.wanderingfable4.chatgpt.site/download/) · [Questions](https://asc-screen-mirroring.wanderingfable4.chatgpt.site/faq/)

A free, open-source desktop companion for mirroring an iPhone or iPad to your computer. ASC has no account, ads, subscription, app telemetry, watermark, or artificial time limit. Version 0.6 is a Linux preview.

![ASC Connect](screenshots/asc-connect.png)

Public preview: Linux download and experimental Windows/macOS source support. See [platform status](docs/PLATFORMS.md).

## Install (Linux preview)

Use the ASC `.deb` installer in `dist/` on Ubuntu/Debian. Open it with a compatible graphical package installer and select Install. The package manager installs ASC and its required mirroring, media, discovery, and USB components together. Open **ASC** from your applications menu afterward.

No separate component downloads or pip setup are required. The first installation needs internet access for missing distribution packages and the normal system administrator approval. This is a dependency-managed installer, not an offline bundle. See [installation instructions](packaging/INSTALL.md).

Terminal fallback: `sudo apt install ./dist/asc-screenmirror_0.6.0_all.deb`.

## Run and test without reinstalling

```sh
cd ASC
./run.sh
```

After editing the source, close this source instance and run the same command again. There is no installer or rebuild step for Python/UI changes. If an older installed ASC is open, close it before starting another receiver.

## Source requirements

`./run.sh` starts the source version. It requires Python 3.10+, Tk, and the external components listed in `packaging/build_deb.py`. No pip packages are needed. `./run.sh --check` checks engine discovery without a desktop display. A custom UxPlay executable can be selected in Settings → More settings.

Build the installer with `python3 packaging/build_deb.py`.

## Connect

1. Put the computer and your iPhone/iPad on the same local network.
2. Open ASC and select **Start**. If a component is missing, **Set up** opens Help.
3. On your device, open Control Center → Screen Mirroring → **ASC** (or your saved receiver name).
4. If asked, select **Show code** in the last guide step and enter that code on your iPhone. The code changes on each receiver start.
5. The stream opens in UxPlay’s separate video window. Select **Stop** to end the session.

Preferences apply at the next start. If you upgrade from 0.1, saved receiver names remain unchanged. Use Help → Connection check for missing engine/media components. This check cannot confirm network discovery or a live stream.

## USB trust setup and automation

USB trust setup is optional and **does not provide USB video mirroring**. The ASC installer includes its dependencies. For source builds only:

```sh
sudo apt install libimobiledevice-utils usbmuxd
```

Choose **USB setup → Find iPhone**. ASC checks for a connected USB device every four seconds, validates existing trust, and requests pairing when needed. Unlock the phone and approve Apple's Trust prompt on the phone. ASC retries pending pairing up to six times, stops pairing requests if trust is declined, and pauses the assistant when you switch guides or leave Connect. Use Try again to restart attempts. Multiple connected devices require unplugging the extras; ASC never chooses one silently. Device IDs are not included in ASC's own logs or saved preferences. The system USB tools manage pairing records.

After trust succeeds, choose **Use Wi-Fi**. Cable trust is independent of AirPlay. Wi-Fi mirroring does not require USB pairing. Actual device pairing has not yet been verified with hardware.

Enable **Start automatically** in Settings and save to start the receiver when ASC opens or when USB trust succeeds in the assistant. This prepares ASC to receive; it does not start a phone stream or detect a phone joining Wi-Fi. You must still open Control Center → Screen Mirroring on the device and select the receiver. Receiver preparation is attempted once per launch/trust transition; an explicitly stopped receiver is not continuously restarted. System components are not installed automatically.

Apple explains [computer trust approval](https://support.apple.com/en-tm/109054) and [starting Screen Mirroring](https://support.apple.com/en-us/102661). ASC cannot approve these actions for you. The guide tracks manual steps, not confirmed video frames.

## A simpler interface

- **Connect:** a guided Wi-Fi flow with a phone illustration, Next/Back navigation, and an explicit receiver state. A responsive split layout grows up to 1,440 px on larger screens, with a scalable phone illustration and a bounded card height. Settings and Help retain a narrower reading width. Scrollbars appear only when content overflows.
- **Settings:** name, audio, PIN, automatic receiver preparation, and Reduce motion. Quality and component location stay under More settings.
- **Help:** read-only asynchronous setup checks, an install command you can copy, and session details.
- **Motion:** Stable connection steps with 160 ms instruction/progress transitions, a subtle 6 px page settle, 120–160 ms button and switch transitions, and Copied/Saved feedback. The guide updates existing widgets without rebuilding or sliding whole pages. Animations stop when complete; Reduce motion uses instant changes.

Settings live at `$XDG_CONFIG_HOME/asc/settings.json` (normally `~/.config/asc/settings.json`). Override the containing directory with `ASC_CONFIG_DIR`. Logs stay in memory (latest 1,500 lines) unless exported and can contain pairing PINs or device details. ASC itself sends no analytics and does not install packages or change network settings. The optional USB trust assistant explicitly invokes the system pairing tools after you start it.

## Current boundaries

ASC controls a separately installed [UxPlay](https://github.com/FDH2/UxPlay) receiver. Waiting for device describes the receiver process. Device connected and Video received reflect engine log events, not independently verified displayed frames. Compatibility video uses software decoding and the Linux X11 sink that worked on the development laptop; it can be disabled in Settings → More settings. Some builds use Avahi/Bonjour for discovery. Mirror and audio support, network discovery, and actual output depend on your installed engine and device.

An iPhone stream was confirmed manually on the development Linux laptop using compatibility video. This recreated build has automated UI/process checks; broader hardware testing remains pending. Windows and macOS have not been verified. USB mirroring, iOS touch/keyboard control, Android support, embedded video, and recording are not implemented in this release.

## Product and brand

Read the [product direction](docs/PRODUCT.md) for research, prioritized differentiators, and release criteria; see the [brand guide](docs/BRAND.md) and editable [mark](assets/brand/asc-mark.svg).

ASC's original code and brand assets are [GNU GPLv3 licensed](LICENSE) (`GPL-3.0-only`). Copyright © 2026 ASC contributors. UxPlay is separately installed and retains its own GPL license. The supplied Scrcpy Deck ZIP is unchanged; ASC does not copy its code, fonts, or artwork. Inspiration: [Scrcpy-GUI-by-EXPOSUREEE](https://github.com/EXPOSUREEE/Scrcpy-GUI-by-EXPOSUREEE). Independent of Apple, Genymobile, and the reference project.

## Validate

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q asc
```

`tests/gui_smoke.py` is an optional desktop integration check using an actual test subprocess and simulated USB states, not a phone stream or actual USB pairing. Tests and setup reports must never be presented as successful real-device streaming tests.

## Public release

See [platform support](docs/PLATFORMS.md), [launch and search](docs/LAUNCH.md), [contributing](CONTRIBUTING.md), and [security reporting](SECURITY.md). Website source is in `site/`; its download page lists platform readiness explicitly.

## Windows-first development

The development source adds **Watch**, **Game**, and **Present** presets under Settings → Use it for. Save and restart the receiver to apply a preset. Game requests 720p/60 FPS with lower-delay playback; it does not guarantee 60 FPS, measured low latency, USB capture, or synchronized game sound. Custom quality edits are retained as Custom. Pairing, sound, name, and platform output preferences are preserved.

The public 0.6.0 download remains a separate preview. See [Windows-first milestones](docs/WINDOWS_FIRST.md) and the [three free alternatives researched](docs/COMPETITIVE_RESEARCH.md). The development source is not a complete Windows installer or a DouWan-equivalent release.
