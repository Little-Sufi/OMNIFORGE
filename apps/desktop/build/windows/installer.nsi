; OMNIFORGE NSIS Setup Script
; Generates Windows Native Installer and Uninstaller (.exe)

!define PRODUCT_NAME "OMNIFORGE Studio"
!define PRODUCT_VERSION "1.0.0"
!define PRODUCT_PUBLISHER "Little-Sufi (OMNIFORGE)"
!define PRODUCT_WEB_SITE "https://little-sufi.github.io/OMNIFORGE/"
!define PRODUCT_DIR_REGKEY "Software\Microsoft\Windows\CurrentVersion\App Paths\OMNIFORGE_Studio.bat"
!define PRODUCT_UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${PRODUCT_NAME}"

!include "MUI2.nsh"
!include "FileFunc.nsh"

Name "${PRODUCT_NAME} ${PRODUCT_VERSION}"
OutFile "OMNIFORGE_Studio_v${PRODUCT_VERSION}_Setup.exe"
InstallDir "$LOCALAPPDATA\OMNIFORGE"
InstallDirRegKey HKCU "${PRODUCT_DIR_REGKEY}" ""
RequestExecutionLevel user

!define MUI_ABORTWARNING
!define MUI_ICON "..\..\app_icon.ico"
!define MUI_UNICON "..\..\app_icon.ico"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "..\..\..\LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_WELCOME
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH

!insertmacro MUI_LANGUAGE "English"

Section "MainSection" SEC01
  SetOutPath "$INSTDIR"
  SetOverwrite try

  File "..\..\..\requirements.txt"
  File "..\..\..\LICENSE"
  File "OMNIFORGE_Studio.bat"
  File "Install-OMNIFORGE.ps1"

  SetOutPath "$INSTDIR\docs"
  File /r "..\..\..\docs\*.*"

  SetOutPath "$INSTDIR\apps\desktop"
  File "..\..\desktop_launcher.py"
  File "..\..\sidecar_entry.py"
  File "..\..\app_icon.ico"
  File "..\..\icon.png"

  SetOutPath "$INSTDIR\packages"
  File /r /x "__pycache__" /x ".pytest_cache" "..\..\..\packages\*.*"

  SetOutPath "$INSTDIR\scripts"
  File /r /x "__pycache__" "..\..\..\scripts\*.*"

  ; Bootstrap Python virtual environment & install dependencies silently
  ExecWait 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\Install-OMNIFORGE.ps1" -NoDesktopShortcut'

  ; Shortcuts
  CreateDirectory "$SMPROGRAMS\OMNIFORGE"
  CreateShortcut "$SMPROGRAMS\OMNIFORGE\OMNIFORGE Studio.lnk" "$INSTDIR\OMNIFORGE_Studio.bat" "" "$INSTDIR\apps\desktop\app_icon.ico"
  CreateShortcut "$SMPROGRAMS\OMNIFORGE\Uninstall OMNIFORGE.lnk" "$INSTDIR\uninst.exe"
  CreateShortcut "$DESKTOP\OMNIFORGE Studio.lnk" "$INSTDIR\OMNIFORGE_Studio.bat" "" "$INSTDIR\apps\desktop\app_icon.ico"
SectionEnd

Section -Post
  WriteUninstaller "$INSTDIR\uninst.exe"
  WriteRegStr HKCU "${PRODUCT_DIR_REGKEY}" "" "$INSTDIR\OMNIFORGE_Studio.bat"
  WriteRegStr HKCU "${PRODUCT_UNINST_KEY}" "DisplayName" "$(^Name)"
  WriteRegStr HKCU "${PRODUCT_UNINST_KEY}" "UninstallString" "$INSTDIR\uninst.exe"
  WriteRegStr HKCU "${PRODUCT_UNINST_KEY}" "DisplayIcon" "$INSTDIR\apps\desktop\app_icon.ico"
  WriteRegStr HKCU "${PRODUCT_UNINST_KEY}" "DisplayVersion" "${PRODUCT_VERSION}"
  WriteRegStr HKCU "${PRODUCT_UNINST_KEY}" "Publisher" "${PRODUCT_PUBLISHER}"
SectionEnd

Section Uninstall
  Delete "$SMPROGRAMS\OMNIFORGE\OMNIFORGE Studio.lnk"
  Delete "$SMPROGRAMS\OMNIFORGE\Uninstall OMNIFORGE.lnk"
  Delete "$DESKTOP\OMNIFORGE Studio.lnk"
  RMDir "$SMPROGRAMS\OMNIFORGE"

  RMDir /r "$INSTDIR"
  DeleteRegKey HKCU "${PRODUCT_UNINST_KEY}"
  DeleteRegKey HKCU "${PRODUCT_DIR_REGKEY}"
SectionEnd
