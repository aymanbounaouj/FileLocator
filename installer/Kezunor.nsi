Unicode true
RequestExecutionLevel user
CRCCheck force
SetCompressor zlib
Name "${PRODUCT_DISPLAY}"
BrandingText "${RELEASE_STATUS}"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\${PRODUCT_NAME}"
InstallDirRegKey HKCU "Software\FileLocator" "InstallLocation"
Icon "${ICON}"
!ifndef PREPARED_UNINSTALLER
  UninstallIcon "${ICON}"
!endif
VIProductVersion "${NUMERIC_VERSION}"
VIFileVersion "${NUMERIC_VERSION}"
!include "${VERSION_INFO}"

!include LogicLib.nsh
!include MUI2.nsh
!define MUI_ICON "${ICON}"
!ifndef PREPARED_UNINSTALLER
  !define MUI_UNICON "${ICON}"
!endif
!ifdef PREPARED_UNINSTALLER
  !define MUI_WELCOMEPAGE_TEXT "${RELEASE_STATUS}$\r$\n${TAGLINE}$\r$\n$\r$\nSelect Next to install ${PRODUCT_NAME} for this Windows account.$\r$\n$\r$\nCheck the official release checksums and signing details before installing."
!else
  !define MUI_WELCOMEPAGE_TEXT "${RELEASE_STATUS}$\r$\n${TAGLINE}$\r$\n$\r$\nSelect Next to install ${PRODUCT_NAME} for this Windows account.$\r$\n$\r$\nThis candidate is unsigned. Windows SmartScreen may show a warning."
!endif
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\FileLocator"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!ifndef PREPARED_UNINSTALLER
  !insertmacro MUI_UNPAGE_CONFIRM
  !insertmacro MUI_UNPAGE_INSTFILES
!endif
!insertmacro MUI_LANGUAGE "English"

!macro RequireClosedApplication Executable
  ${If} ${FileExists} "$INSTDIR\${Executable}"
    ; File inspection can briefly prevent an exclusive open after a process exits.
    StrCpy $R9 20
    ${Do}
      System::Call 'kernel32::CreateFileW(w "$INSTDIR\${Executable}", i 0xC0000000, i 0, p 0, i 3, i 0x80, p 0)p.r3 ?e'
      Pop $R8
      ${If} $3 != -1
        System::Call 'kernel32::CloseHandle(p r3)'
        ${ExitDo}
      ${EndIf}
      ; Retry only ERROR_SHARING_VIOLATION and ERROR_LOCK_VIOLATION.
      ${If} $R9 == 0
      ${OrIf} $R8 < 32
      ${OrIf} $R8 > 33
        MessageBox MB_OK|MB_ICONSTOP "Close ${PRODUCT_NAME} and any legacy app instance and check that you have access to its installation folder, then try again." /SD IDOK
        SetErrorLevel 2
        Quit
      ${EndIf}
      IntOp $R9 $R9 - 1
      Sleep 100
    ${Loop}
  ${EndIf}
!macroend

Section "${PRODUCT_NAME} (required)" App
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
        MessageBox MB_OK|MB_ICONSTOP "Choose an empty folder for ${PRODUCT_NAME}." /SD IDOK
        SetErrorLevel 2
        Quit
      ${EndIf}
      FindNext $1 $2
    ${Loop}
    FindClose $1
  ${EndUnless}
  !insertmacro RequireClosedApplication "${EXE}"
  !insertmacro RequireClosedApplication "${LEGACY_EXE}"
  ClearErrors
  !include "${INSTALL_FILES}"
  IfErrors install_error
  ${If} ${FileExists} "$INSTDIR\${LEGACY_EXE}"
    ; Keep shortcuts that predate the product rename working after an in-place upgrade.
    SetOutPath "$INSTDIR"
    File /oname=${LEGACY_EXE} "${ALIAS_SOURCE}"
    IfErrors install_error
  ${EndIf}
  !ifdef PREPARED_UNINSTALLER
    SetOutPath "$INSTDIR"
    File /oname=Uninstall.exe "${PREPARED_UNINSTALLER}"
  !else
    WriteUninstaller "$INSTDIR\Uninstall.exe"
  !endif
  IfErrors install_error
  WriteRegStr HKCU "Software\FileLocator" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "${PRODUCT_DISPLAY} (${RELEASE_STATUS})"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "${AUTHOR}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\${EXE}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UNINSTALL_KEY}" "URLInfoAbout" "${PROJECT_URL}"
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1
  CreateShortCut "$SMPROGRAMS\${PRODUCT_NAME}.lnk" "$INSTDIR\${EXE}"
  Goto installed
  install_error:
    MessageBox MB_OK|MB_ICONSTOP "Setup could not write to the selected folder. Close the application or select a writable folder." /SD IDOK
    SetErrorLevel 2
    Quit
  installed:
SectionEnd

Section /o "Desktop shortcut"
  CreateShortCut "$DESKTOP\${PRODUCT_NAME}.lnk" "$INSTDIR\${EXE}"
SectionEnd

!ifdef EXPORT_UNINSTALLER
  !uninstfinalize 'cmd.exe /D /V:OFF /C copy /B /Y "%1" "${EXPORT_UNINSTALLER}"' = 0
!endif

!ifndef PREPARED_UNINSTALLER
Section "Uninstall"
  SetShellVarContext current
  ReadRegStr $0 HKCU "Software\FileLocator" "InstallLocation"
  ${If} $0 != $INSTDIR
    SetErrorLevel 2
    Quit
  ${EndIf}
  !insertmacro RequireClosedApplication "${EXE}"
  !insertmacro RequireClosedApplication "${LEGACY_EXE}"
  ClearErrors
  !include "${UNINSTALL_FILES}"
  Delete "$INSTDIR\${LEGACY_EXE}"
  IfFileExists "$INSTDIR\${EXE}" uninstall_error
  IfFileExists "$INSTDIR\${LEGACY_EXE}" uninstall_error
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\${PRODUCT_NAME}.lnk"
  Delete "$DESKTOP\${PRODUCT_NAME}.lnk"
  Delete "$SMPROGRAMS\FileLocator.lnk"
  Delete "$DESKTOP\FileLocator.lnk"
  DeleteRegKey HKCU "${UNINSTALL_KEY}"
  DeleteRegValue HKCU "Software\FileLocator" "InstallLocation"
  DeleteRegKey /ifempty HKCU "Software\FileLocator"
  Goto uninstalled
  uninstall_error:
    MessageBox MB_OK|MB_ICONSTOP "${PRODUCT_NAME} could not remove its executable. Check permissions and try again." /SD IDOK
    SetErrorLevel 2
  uninstalled:
SectionEnd
!endif
