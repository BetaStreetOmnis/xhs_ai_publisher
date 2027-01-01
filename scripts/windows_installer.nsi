Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"
!include "LogicLib.nsh"
!define EXE "XHS-AI-Publisher.exe"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\LittleMonk"
Name "小和尚 · Little Monk"
OutFile "${DEST}"
InstallDir "$LOCALAPPDATA\Programs\Little Monk"
SetCompressor zlib
Icon "icons\icon.ico"
UninstallIcon "icons\icon.ico"
VIProductVersion "${NUMERIC_VERSION}"
VIAddVersionKey "ProductName" "Little Monk"
VIAddVersionKey "FileDescription" "小和尚 · AI 图文助手安装程序"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Little Monk contributors"
!define MUI_ABORTWARNING
!define MUI_ICON "icons\icon.ico"
!define MUI_UNICON "icons\icon.ico"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "This package requires 64-bit Windows."
    Abort
  ${EndIf}
FunctionEnd

Section "Little Monk"
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "${PAYLOAD}\*"
  SetOutPath "$INSTDIR"
  CreateDirectory "$SMPROGRAMS"
  CreateDirectory "$DESKTOP"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\小和尚.lnk" "$INSTDIR\${EXE}"
  CreateShortcut "$DESKTOP\小和尚.lnk" "$INSTDIR\${EXE}"
  WriteRegStr HKCU "${UNKEY}" "DisplayName" "小和尚 · Little Monk"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNKEY}" "DisplayIcon" "$INSTDIR\${EXE}"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  Delete "$SMPROGRAMS\小和尚.lnk"
  Delete "$DESKTOP\小和尚.lnk"
  DeleteRegKey HKCU "${UNKEY}"
  ; Only delete files included in this package. Never touch the draft directory.
  !include "${REMOVE_LIST}"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
