; OMNIFORGE NSIS Setup Script
; Generates Windows Native Installer and Uninstaller

!define PRODUCT_NAME "OMNIFORGE Studio"
!define PRODUCT_VERSION "1.0.0"
!define PRODUCT_PUBLISHER "OMNIFORGE DevSecOps"
!define PRODUCT_WEB_SITE "https://omniforge.dev"
!define PRODUCT_DIR_REGKEY "Software\Microsoft\Windows\CurrentVersion\App Paths\omniforge.exe"
!define PRODUCT_UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${PRODUCT_NAME}"

!include "MUI2.nsh"
!include "FileFunc.nsh"

Name "${PRODUCT_NAME} ${PRODUCT_VERSION}"
OutFile "OMNIFORGE_Studio_v${PRODUCT_VERSION}_Setup.exe"
InstallDir "$LOCALAPPDATA\OMNIFORGE"
InstallDirRegKey HKCU "${PRODUCT_DIR_REGKEY}" ""
RequestExecutionLevel user

; Interface Settings
!define MUI_ABORTWARNING
!define MUI_ICON "..\..\src-tauri\icons\icon.ico"
!define MUI_UNICON "..\..\src-tauri\icons\icon.ico"

; Pages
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

  File /r "..\..\..\apps\web\dist\*.*"
  File "..\..\..\packages\agent-engine\omniforge_engine"
  
  ; Shortcuts
  CreateDirectory "$SMPROGRAMS\OMNIFORGE"
  CreateShortcut "$SMPROGRAMS\OMNIFORGE\OMNIFORGE Studio.lnk" "$INSTDIR\omniforge.exe"
  CreateShortcut "$SMPROGRAMS\OMNIFORGE\Uninstall OMNIFORGE.lnk" "$INSTDIR\uninst.exe"
  CreateShortcut "$DESKTOP\OMNIFORGE Studio.lnk" "$INSTDIR\omniforge.exe"
SectionEnd

Section -Post
  WriteUninstaller "$INSTDIR\uninst.exe"
  WriteRegStr HKCU "${PRODUCT_DIR_REGKEY}" "" "$INSTDIR\omniforge.exe"
  WriteRegStr HKCU "${PRODUCT_UNINST_KEY}" "DisplayName" "$(^Name)"
  WriteRegStr HKCU "${PRODUCT_UNINST_KEY}" "UninstallString" "$INSTDIR\uninst.exe"
  WriteRegStr HKCU "${PRODUCT_UNINST_KEY}" "DisplayIcon" "$INSTDIR\omniforge.exe"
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
