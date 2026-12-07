Unicode true
!include "MUI2.nsh"
!include "WinVer.nsh"
Name "PRINTER-TAB Windows 7"
OutFile "..\dist\PRINTER-TAB-Instalador-0.8.4-Windows7-x86.exe"
InstallDir "$LOCALAPPDATA\Programs\PRINTER-TAB-Windows7"
InstallDirRegKey HKCU "Software\PRINTER-TAB-Windows7" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
XPStyle on
Icon "..\pc\app.ico"
UninstallIcon "..\pc\app.ico"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\PRINTER-TAB-Windows7.exe"
!define MUI_FINISHPAGE_RUN_NOTCHECKED
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Spanish"
Function CheckRunning
 System::Call 'kernel32::OpenMutexW(i 0x100000,i 0,w "PRINTER-TAB-Windows7-Client") p .r0'
 IntCmp $0 0 done
 System::Call 'kernel32::CloseHandle(p r0)'
 MessageBox MB_ICONSTOP "Cierra PRINTER-TAB Windows 7 antes de instalar o desinstalar."
 Abort
 done:
FunctionEnd
Function .onInit
 ${IfNot} ${AtLeastWin7}
  MessageBox MB_ICONSTOP "Requiere Windows 7 o posterior (edicion recomendada: SP1)."
  Abort
 ${EndIf}
 Call CheckRunning
FunctionEnd
Function un.onInit
 System::Call 'kernel32::OpenMutexW(i 0x100000,i 0,w "PRINTER-TAB-Windows7-Client") p .r0'
 IntCmp $0 0 done
 System::Call 'kernel32::CloseHandle(p r0)'
 MessageBox MB_ICONSTOP "Cierra PRINTER-TAB Windows 7 antes de desinstalar."
 Abort
 done:
FunctionEnd
Section "PRINTER-TAB Windows 7"
 SetOutPath "$INSTDIR"
 File "..\.build\windows7-package\PRINTER-TAB-Windows7.exe"
 File "..\pc\app.ico"
 File "..\windows7\LEEME.txt"
 File /oname=cJSON-LICENSE.txt "..\vendor\cjson\LICENSE"
 File /oname=NSIS-LICENSE.txt "..\.build\xp-tools\nsis-electron\COPYING"
 SetOutPath "$INSTDIR\engine"
 File "..\.build\xp-tools\win7-engine\SumatraPDF.exe"
 File "..\vendor\sumatra-xp\COPYING"
 SetOutPath "$INSTDIR"
 CreateShortCut "$DESKTOP\PRINTER-TAB Windows 7.lnk" "$INSTDIR\PRINTER-TAB-Windows7.exe" "" "$INSTDIR\app.ico"
 CreateDirectory "$SMPROGRAMS\PRINTER-TAB Windows 7"
 CreateShortCut "$SMPROGRAMS\PRINTER-TAB Windows 7\PRINTER-TAB Windows 7.lnk" "$INSTDIR\PRINTER-TAB-Windows7.exe" "" "$INSTDIR\app.ico"
 WriteUninstaller "$INSTDIR\Desinstalar.exe"
 CreateShortCut "$SMPROGRAMS\PRINTER-TAB Windows 7\Desinstalar.lnk" "$INSTDIR\Desinstalar.exe"
 WriteRegStr HKCU "Software\PRINTER-TAB-Windows7" "InstallDir" "$INSTDIR"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-Windows7" "DisplayName" "PRINTER-TAB Windows 7"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-Windows7" "DisplayVersion" "0.8.4-Windows7 experimental"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-Windows7" "UninstallString" '$\"$INSTDIR\Desinstalar.exe$\"'
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-Windows7" "DisplayIcon" "$INSTDIR\app.ico"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-Windows7" "Publisher" "Área de TI GMP"
SectionEnd
Section "Uninstall"
 Delete "$DESKTOP\PRINTER-TAB Windows 7.lnk"
 Delete "$SMPROGRAMS\PRINTER-TAB Windows 7\PRINTER-TAB Windows 7.lnk"
 Delete "$SMPROGRAMS\PRINTER-TAB Windows 7\Desinstalar.lnk"
 RMDir "$SMPROGRAMS\PRINTER-TAB Windows 7"
 Delete "$INSTDIR\PRINTER-TAB-Windows7.exe"
 Delete "$INSTDIR\app.ico"
 Delete "$INSTDIR\LEEME.txt"
 Delete "$INSTDIR\cJSON-LICENSE.txt"
 Delete "$INSTDIR\NSIS-LICENSE.txt"
 Delete "$INSTDIR\engine\SumatraPDF.exe"
 Delete "$INSTDIR\engine\COPYING"
 RMDir "$INSTDIR\engine"
 Delete "$INSTDIR\Desinstalar.exe"
 RMDir "$INSTDIR"
 DeleteRegKey HKCU "Software\PRINTER-TAB-Windows7"
 DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-Windows7"
 ; Preserve encrypted enrollment and uncertain jobs in LOCALAPPDATA\JADPrintWin7.
SectionEnd
