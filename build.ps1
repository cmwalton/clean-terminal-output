# build.ps1 - Package Clean Terminal Output into a .nvda-addon and print the
# values needed for an NVDA Add-on Store submission.
#
# Usage: from the project folder, run:  .\build.ps1
#
# Reads the version from addonFiles\manifest.ini so the version lives in exactly
# one place. Bump it there, run this, and the package name, build, and printed
# submission values all follow.

$ErrorActionPreference = "Stop"
$base = $PSScriptRoot
$src = Join-Path $base "addonFiles"
$manifest = Join-Path $src "manifest.ini"

# --- Read version and addon id from the manifest (single source of truth) ---
$manifestLines = Get-Content $manifest
$version = ($manifestLines | Where-Object { $_ -match '^\s*version\s*=' }) -replace '^\s*version\s*=\s*', ''
$addonId = ($manifestLines | Where-Object { $_ -match '^\s*name\s*=' }) -replace '^\s*name\s*=\s*', ''
$version = $version.Trim()
$addonId = $addonId.Trim()

if (-not $version) { throw "Could not read version from manifest.ini" }
if (-not $addonId) { throw "Could not read name (addonId) from manifest.ini" }

$addonFileName = "$addonId-$version.nvda-addon"
$zipPath = Join-Path $base "$addonId-$version.zip"
$addonPath = Join-Path $base $addonFileName

# --- Clean stray build artifacts so they never end up inside the package ---
$cache = Join-Path $src "globalPlugins\__pycache__"
if (Test-Path $cache) { Remove-Item $cache -Recurse -Force }
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
if (Test-Path $addonPath) { Remove-Item $addonPath -Force }

# --- Package: zip the CONTENTS of addonFiles so manifest.ini is at the root ---
Compress-Archive -Path (Join-Path $src "*") -DestinationPath $zipPath -Force
Move-Item -Path $zipPath -Destination $addonPath -Force

# --- Compute the SHA256 of the finished package ---
$sha = (Get-FileHash -Algorithm SHA256 -Path $addonPath).Hash.ToLower()

# --- Report ---
Write-Host ""
Write-Host "Built: $addonFileName" -ForegroundColor Green
Write-Host ""
Write-Host "=== Package contents ===" -ForegroundColor Cyan
Add-Type -AssemblyName System.IO.Compression.FileSystem
$z = [System.IO.Compression.ZipFile]::OpenRead($addonPath)
$z.Entries | ForEach-Object { Write-Host "  $($_.FullName)" }
$z.Dispose()
Write-Host ""
Write-Host "=== Submission values ===" -ForegroundColor Cyan
Write-Host "  Add-on ID:  $addonId"
Write-Host "  Version:    $version"
Write-Host "  SHA256:     $sha"
Write-Host ""
Write-Host "Next steps for a new version:" -ForegroundColor Yellow
Write-Host "  1. gh release create v$version `"$addonFileName`" --title `"Clean Terminal Output $version`" --notes `"...`""
Write-Host "  2. Grab the asset download URL:"
Write-Host "     gh release view v$version --json assets --jq '.assets[].url'"
Write-Host "  3. Submit the registration form at:"
Write-Host "     https://github.com/nvaccess/addon-datastore/issues/new/choose"
Write-Host ""

# Pause so NVDA can read the output before the window closes.
Write-Host "Press Enter to close..." -ForegroundColor Gray
Read-Host
