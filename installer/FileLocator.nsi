Unicode true
RequestExecutionLevel user
CRCCheck force
SetCompressor zlib
Name "${PRODUCT_DISPLAY}"
BrandingText "${RELEASE_STATUS}"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\FileLocator"
InstallDirRegKey HKCU "Software\FileLocator" "InstallLocation"
Icon "${ICON}"
UninstallIcon "${ICON}"
VIProductVersion "${NUMERIC_VERSION}"
VIFileVersion "${NUMERIC_VERSION}"
!include "${VERSION_INFO}"

!include LogicLib.nsh
!include MUI2.nsh
!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
!define MUI_WELCOMEPAGE_TEXT "${RELEASE_STATUS}$\r$\n${TAGLINE}$\r$\n$\r$\nSelect Next to install FileLocator for this Windows account.$\r$\n$\r$\nThis candidate is unsigned. Windows SmartScreen may show a warning."
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\FileLocator"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

!macro RequireClosedApplication
  ${If} ${FileExists} "$INSTDIR\FileLocator.exe"
    System::Call 'kernel32::CreateFileW(w "$INSTDIR\FileLocator.exe", i 0xC0000000, i 0, p 0, i 3, i 0x80, p 0)p.r3'
    ${If} $3 == -1
      MessageBox MB_OK|MB_ICONSTOP "Close FileLocator and check that you have access to its installation folder, then try again." /SD IDOK
      SetErrorLevel 2
      Quit
    ${EndIf}
    System::Call 'kernel32::CloseHandle(p r3)'
  ${EndIf}
!macroend

Section "FileLocator (required)" App
  SectionIn RO
  SetShellVarContext current
  ClearErrors
  CreateDirectory "$INSTDIR"
  IfErrors install_error
  ReadRegStr $0 HKCU "Software\FileLocator" "InstallLocation"
  ${Unless} $0 == $INSTDIR
    FindFirst $1 $2 "$INSTDIR\*"
    ${DoWhile} $2 != ""
      ${If} $2 != "."
      ${AndIf} $2 != ".."
        FindClose $1
        MessageBox MB_OK|MB_ICONSTOP "Choose an empty folder for FileLocator." /SD IDOK
        SetErrorLevel 2
        Quit
      ${EndIf}
      FindNext $1 $2
    ${Loop}
    FindClose $1
  ${EndUnless}
  !insertmacro RequireClosedApplication
  ClearErrors
  !include "${INSTALL_FILES}"
  IfErrors install_error
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  IfErrors install_error
  WriteRegStr HKCU "Software\FileLocator" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "${PRODUCT_DISPLAY} (${RELEASE_STATUS})"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "${AUTHOR}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\FileLocator.exe"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UNINSTALL_KEY}" "URLInfoAbout" "${PROJECT_URL}"
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1
  CreateShortCut "$SMPROGRAMS\FileLocator.lnk" "$INSTDIR\FileLocator.exe"
  Goto installed
  install_error:
    MessageBox MB_OK|MB_ICONSTOP "Setup could not write to the selected folder. Close FileLocator or select a writable folder." /SD IDOK
    SetErrorLevel 2
    Quit
  installed:
SectionEnd

Section /o "Desktop shortcut"
  CreateShortCut "$DESKTOP\FileLocator.lnk" "$INSTDIR\FileLocator.exe"
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  ReadRegStr $0 HKCU "Software\FileLocator" "InstallLocation"
  ${If} $0 != $INSTDIR
    SetErrorLevel 2
    Quit
  ${EndIf}
  !insertmacro RequireClosedApplication
  ClearErrors
  !include "${UNINSTALL_FILES}"
  IfFileExists "$INSTDIR\FileLocator.exe" uninstall_error
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\FileLocator.lnk"
  Delete "$DESKTOP\FileLocator.lnk"
  DeleteRegKey HKCU "${UNINSTALL_KEY}"
  DeleteRegValue HKCU "Software\FileLocator" "InstallLocation"
  DeleteRegKey /ifempty HKCU "Software\FileLocator"
  Goto uninstalled
  uninstall_error:
    MessageBox MB_OK|MB_ICONSTOP "FileLocator could not remove its executable. Check permissions and try again." /SD IDOK
    SetErrorLevel 2
  uninstalled:
SectionEnd
