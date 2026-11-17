# OMNIFORGE Studio - Windows Native Installer Script
# Installs Start Menu shortcuts, Desktop shortcut, and environment links

param (
    [switch]$NoDesktopShortcut,
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path "$PSScriptRoot\..\..").Path
$LauncherBat = "$PSScriptRoot\OMNIFORGE_Studio.bat"
$AppName = "OMNIFORGE Studio"

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "         OMNIFORGE Studio Windows Installer            " -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Target Directory: $ProjectRoot" -ForegroundColor Gray

# Handle Uninstallation
if ($Uninstall) {
    Write-Host "[1/2] Removing Start Menu Shortcuts..." -ForegroundColor Yellow
    $StartMenuDir = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\OMNIFORGE"
    if (Test-Path $StartMenuDir) {
        Remove-Item -Recurse -Force $StartMenuDir
        Write-Host "  ✓ Removed Start Menu entry." -ForegroundColor Green
    }

    Write-Host "[2/2] Removing Desktop Shortcut..." -ForegroundColor Yellow
    $DesktopShortcut = "$([Environment]::GetFolderPath('Desktop'))\$AppName.lnk"
    if (Test-Path $DesktopShortcut) {
        Remove-Item -Force $DesktopShortcut
        Write-Host "  ✓ Removed Desktop shortcut." -ForegroundColor Green
    }

    Write-Host "`n✓ OMNIFORGE Studio has been cleanly uninstalled." -ForegroundColor Green
    exit 0
}

# 1. Check Prerequisites
Write-Host "[1/4] Verifying Environment Prerequisites..." -ForegroundColor Yellow

$PythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $PythonCmd) {
    $AltPy = "$env:USERPROFILE\.platformio\penv\Scripts\python.exe"
    if (Test-Path $AltPy) {
        $PythonCmd = $AltPy
        Write-Host "  ✓ Python found in virtual environment: $AltPy" -ForegroundColor Green
    } else {
        Write-Warning "Python 3.10+ is recommended for backend sidecar execution."
    }
} else {
    Write-Host "  ✓ Python found: $($PythonCmd.Source)" -ForegroundColor Green
}

$DistIndex = "$ProjectRoot\apps\web\dist\index.html"
if (Test-Path $DistIndex) {
    Write-Host "  ✓ Frontend distribution verified ($DistIndex)" -ForegroundColor Green
} else {
    Write-Host "  Notice: Building frontend distribution..." -ForegroundColor Yellow
    Push-Location "$ProjectRoot\apps\web"
    npm run build
    Pop-Location
}

# 2. Create Start Menu Shortcut
Write-Host "[2/4] Registering Start Menu Shortcut..." -ForegroundColor Yellow
$StartMenuDir = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\OMNIFORGE"
if (-not (Test-Path $StartMenuDir)) {
    New-Item -ItemType Directory -Path $StartMenuDir -Force | Out-Null
}

$WshShell = New-Object -ComObject WScript.Shell
$ShortcutPath = "$StartMenuDir\$AppName.lnk"
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $LauncherBat
$Shortcut.WorkingDirectory = $ProjectRoot
$Shortcut.Description = "OMNIFORGE Studio - Autonomous AI Engineering Platform"
$Shortcut.Save()
Write-Host "  ✓ Created: $ShortcutPath" -ForegroundColor Green

# 3. Create Desktop Shortcut
if (-not $NoDesktopShortcut) {
    Write-Host "[3/4] Creating Desktop Shortcut..." -ForegroundColor Yellow
    $DesktopDir = [Environment]::GetFolderPath("Desktop")
    $DeskShortcutPath = "$DesktopDir\$AppName.lnk"
    $DeskShortcut = $WshShell.CreateShortcut($DeskShortcutPath)
    $DeskShortcut.TargetPath = $LauncherBat
    $DeskShortcut.WorkingDirectory = $ProjectRoot
    $DeskShortcut.Description = "OMNIFORGE Studio"
    $DeskShortcut.Save()
    Write-Host "  ✓ Created: $DeskShortcutPath" -ForegroundColor Green
}

# 4. Generate Uninstaller
Write-Host "[4/4] Generating Uninstaller..." -ForegroundColor Yellow
$UninstallerScript = "$PSScriptRoot\Uninstall-OMNIFORGE.ps1"
@"
# OMNIFORGE Studio Uninstaller
`$ScriptDir = Split-Path -Parent `$MyInvocation.MyCommand.Path
& "`$ScriptDir\Install-OMNIFORGE.ps1" -Uninstall
"@ | Set-Content -Path $UninstallerScript -Encoding UTF8
Write-Host "  ✓ Uninstaller generated: $UninstallerScript" -ForegroundColor Green

Write-Host ""
Write-Host "========================================================" -ForegroundColor Green
Write-Host "     OMNIFORGE Studio Installation Complete!           " -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Green
Write-Host ""
Write-Host "You can now launch OMNIFORGE Studio via:" -ForegroundColor White
Write-Host "  1. Desktop Shortcut: '$AppName.lnk'" -ForegroundColor Cyan
Write-Host "  2. Windows Start Menu: Search for 'OMNIFORGE Studio'" -ForegroundColor Cyan
Write-Host "  3. Terminal / Command Prompt: run '$LauncherBat'" -ForegroundColor Cyan
Write-Host ""
