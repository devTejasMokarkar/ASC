# Install ASC on Windows

ASC ships as a single `ASC.exe` - no Python install required to run it.
Two ways to get it, same file either way:

## Option 1: one command

Open PowerShell and run:

```powershell
irm https://raw.githubusercontent.com/devTejasMokarkar/ASC/main/packaging/install.ps1 | iex
```

This downloads the latest `ASC.exe` from the project's GitHub Releases,
places it under `%LOCALAPPDATA%\Programs\ASC`, and adds Start Menu and
Desktop shortcuts with ASC's own icon. Launch **ASC** from either shortcut.

## Option 2: download and double-click

Download `ASC.exe` from the [latest release](https://github.com/devTejasMokarkar/ASC/releases/latest)
and double-click it. It runs directly - no installer step, nothing written
outside the app's own settings folder. Move or delete the file whenever you
like; nothing else on the system depends on its location.

## First run

ASC still needs its mirroring engine (UxPlay). Help → Connection check
offers an **Install now** button once a runtime bundle is published for
Windows (`asc/runtime_manifest.json`); until then, see
[../docs/PLATFORMS.md](../docs/PLATFORMS.md#windows-source-preview) for the
current from-source setup.

## Building ASC.exe yourself

From the source checkout:

```powershell
py -3 -m pip install pyinstaller
py -3 packaging/build_exe.py
```

Produces `dist/ASC.exe` - a single, windowed (no console) file, using the
same icon ASC shows in its own UI (`packaging/assets/icon.ico`, regenerate
with `packaging/generate_icon.py` if the in-app mark ever changes).

## Remove

Delete `ASC.exe` and, if installed via Option 1, the two `ASC.lnk`
shortcuts. Settings live at `%APPDATA%/ASC/settings.json` - delete that
folder too for a clean removal.
