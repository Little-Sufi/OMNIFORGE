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

Write-Host "Installed $AppName shortcuts cleanly." -ForegroundColor Green
