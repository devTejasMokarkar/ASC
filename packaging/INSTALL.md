# Install ASC on Ubuntu / Debian

Download the ASC `.deb` installer. Open it with a graphical package installer that supports local Debian packages (for example Software Install/GDebi), choose **Install**, and approve the normal system administrator prompt. The package manager installs ASC together with its mirroring engine, codecs, network discovery service, and USB tools. You do not need to download those components one by one.

An internet connection is required on the first installation for components that are not already installed. This installer uses distribution packages; it is not an offline, self-contained bundle. If the file manager opens the archive instead of an installer, use a compatible package installer or the terminal fallback below.

After installation, open **ASC** from the applications menu. Select **Start & guide me**. On the iPhone, select ASC in Control Center → Screen Mirroring. For optional cable trust assistance, choose USB trust setup. Approvals on the iPhone remain necessary; USB video is not implemented.

## Terminal fallback

From the directory containing the downloaded package:

```sh
sudo apt install ./asc-screenmirror_0.3.0_all.deb
```

This single command installs the application and resolves all declared dependencies. Do not use `dpkg -i` alone for end-user installation because it does not fetch missing dependencies.

## Remove

Uninstall **ASC** through the package manager, or run:

```sh
sudo apt remove asc-screenmirror
```

Personal preferences stay in `~/.config/asc`. Distribution-managed components may be shared by other apps; the package manager controls their removal.

## Release status

This package targets Ubuntu 24.04 / compatible Debian-based systems. It is a local preview build, not a signed repository release. Dependency resolution and package contents are checked during development; installing and mirroring on a clean machine still requires validation. Windows and macOS need their own installers.

## Build the installer

From the source directory, run `python3 packaging/build_deb.py`. No root access or network access is required to build. `dpkg-deb` is the only packaging tool needed. The output is written to `dist/`.

The package declares its external components instead of copying upstream engine binaries into the app. ASC uses GNU GPLv3; UxPlay, GStreamer, and USB components retain their distribution-provided licenses. The installer does not run custom privileged install scripts or silently change firewall rules.
