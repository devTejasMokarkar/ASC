# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
#
# One-command ASC install for Windows. Downloads the latest published
# ASC.exe from GitHub Releases, places it under %LOCALAPPDATA%\Programs\ASC,
# and creates Start Menu + Desktop shortcuts using ASC's own icon.
#
# Usage (from PowerShell):
#   irm https://raw.githubusercontent.com/devTejasMokarkar/ASC/main/packaging/install.ps1 | iex

$ErrorActionPreference = 'Stop'
$repo = 'devTejasMokarkar/ASC'
$installDir = Join-Path $env:LOCALAPPDATA 'Programs\ASC'

Write-Host "Looking up the latest ASC release..."
try {
    $release = Invoke-RestMethod "https://api.github.com/repos/$repo/releases/latest"
} catch {
    if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 404) {
        Write-Error "No ASC release is published yet for $repo. See packaging/INSTALL_WINDOWS.md for the source/build-it-yourself path."
    } else {
        Write-Error "Could not reach GitHub releases for $repo. Check your internet connection and try again."
    }
    exit 1
}

$asset = $release.assets | Where-Object { $_.name -eq 'ASC.exe' } | Select-Object -First 1
if (-not $asset) {
    Write-Error "No ASC.exe found on the latest release ($($release.tag_name)). It may not be published yet - see packaging/INSTALL_WINDOWS.md for the source/build-it-yourself path."
    exit 1
}

New-Item -ItemType Directory -Force -Path $installDir | Out-Null
$exePath = Join-Path $installDir 'ASC.exe'
Write-Host "Downloading ASC $($release.tag_name)..."
Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $exePath

$shell = New-Object -ComObject WScript.Shell
foreach ($dir in @(
    [Environment]::GetFolderPath('StartMenu') + '\Programs',
    [Environment]::GetFolderPath('Desktop')
)) {
    $shortcut = $shell.CreateShortcut("$dir\ASC.lnk")
    $shortcut.TargetPath = $exePath
    $shortcut.IconLocation = $exePath
    $shortcut.Description = 'ASC - Apple Screen Capture'
    $shortcut.Save()
}

Write-Host ""
Write-Host "ASC is installed at $exePath"
Write-Host "Shortcuts added to the Start Menu and Desktop. Launch ASC and it will offer to install its remaining dependencies (the mirroring engine) on first run."
