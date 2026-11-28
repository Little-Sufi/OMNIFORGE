param (
    [switch]$NoDesktopShortcut,
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$ProjectRoot = if (Test-Path "$PSScriptRoot\packages") { $PSScriptRoot } else { (Resolve-Path "$PSScriptRoot\..\..").Path }
$LauncherBat = "$PSScriptRoot\OMNIFORGE_Studio.bat"
$AppName = "OMNIFORGE Studio"

if ($Uninstall) {
    $StartMenuDir = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\OMNIFORGE"
    if (Test-Path $StartMenuDir) { Remove-Item -Recurse -Force $StartMenuDir }
    $DesktopShortcut = "$([Environment]::GetFolderPath('Desktop'))\$AppName.lnk"
    if (Test-Path $DesktopShortcut) { Remove-Item -Force $DesktopShortcut }
    Write-Host "Uninstalled $AppName shortcuts." -ForegroundColor Green
    exit 0
}

# Verify Python and provision isolated .venv with all required packages
$PyCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $PyCmd) {
    Write-Host "[WARN] Python 3.10+ not found in PATH. Install Python from https://python.org before launching." -ForegroundColor Yellow
} elseif (Test-Path "$ProjectRoot\requirements.txt") {
    $VenvPy = "$ProjectRoot\.venv\Scripts\python.exe"
    if (-not (Test-Path $VenvPy)) {
        Write-Host "[OMNIFORGE] Creating isolated Python virtual environment..." -ForegroundColor Cyan
        & python -m venv "$ProjectRoot\.venv"
    }
    Write-Host "[OMNIFORGE] Installing OMNIFORGE dependencies..." -ForegroundColor Cyan
    & $VenvPy -m pip install --upgrade pip --quiet
    & $VenvPy -m pip install -r "$ProjectRoot\requirements.txt" --quiet
    if (Test-Path "$ProjectRoot\scripts\install_bridge_service.py") {
        Write-Host "[OMNIFORGE] Registering always-active Windows Terminal & PC Bridge..." -ForegroundColor Cyan
        & $VenvPy "$ProjectRoot\scripts\install_bridge_service.py" --port 8765
    }
}

$StartMenuDir = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\OMNIFORGE"
if (-not (Test-Path $StartMenuDir)) {
    New-Item -ItemType Directory -Path $StartMenuDir -Force | Out-Null
}

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("$StartMenuDir\$AppName.lnk")
$Shortcut.TargetPath = $LauncherBat
$Shortcut.WorkingDirectory = $ProjectRoot
if (Test-Path "$ProjectRoot\apps\desktop\app_icon.ico") {
    $Shortcut.IconLocation = "$ProjectRoot\apps\desktop\app_icon.ico"
}
$Shortcut.Save()

if (-not $NoDesktopShortcut) {
    $DeskShortcut = $WshShell.CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\$AppName.lnk")
    $DeskShortcut.TargetPath = $LauncherBat
    $DeskShortcut.WorkingDirectory = $ProjectRoot
    if (Test-Path "$ProjectRoot\apps\desktop\app_icon.ico") {
        $DeskShortcut.IconLocation = "$ProjectRoot\apps\desktop\app_icon.ico"
    }
    $DeskShortcut.Save()
}

Write-Host "Installed $AppName with dependencies and shortcuts cleanly." -ForegroundColor Green
