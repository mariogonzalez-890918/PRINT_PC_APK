Unicode true
!include "MUI2.nsh"
!include "WinVer.nsh"
Name "PRINTER-TAB XP"
OutFile "..\dist\PRINTER-TAB-Instalador-0.6.3-XP2-x86.exe"
InstallDir "$LOCALAPPDATA\Programs\PRINTER-TAB-XP"
InstallDirRegKey HKCU "Software\PRINTER-TAB-XP" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
XPStyle on
Icon "..\pc\app.ico"
UninstallIcon "..\pc\app.ico"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\PRINTER-TAB-XP.exe"
!define MUI_FINISHPAGE_RUN_NOTCHECKED
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Spanish"
Function CheckRunning
 System::Call 'kernel32::OpenMutexW(i 0x100000,i 0,w "PRINTER-TAB-XP-Client") p .r0'
 IntCmp $0 0 done
 System::Call 'kernel32::CloseHandle(p r0)'
 MessageBox MB_ICONSTOP "Cierra PRINTER-TAB XP antes de instalar o desinstalar."
 Abort
 done:
FunctionEnd
Function .onInit
 ${IfNot} ${AtLeastWinXP}
  MessageBox MB_ICONSTOP "Requiere Windows XP SP3 de 32 bits o posterior."
  Abort
 ${EndIf}
 Call CheckRunning
FunctionEnd
Function un.onInit
 System::Call 'kernel32::OpenMutexW(i 0x100000,i 0,w "PRINTER-TAB-XP-Client") p .r0'
 IntCmp $0 0 done
 System::Call 'kernel32::CloseHandle(p r0)'
 MessageBox MB_ICONSTOP "Cierra PRINTER-TAB XP antes de desinstalar."
 Abort
 done:
FunctionEnd
Section "PRINTER-TAB XP"
 SetOutPath "$INSTDIR"
 File "..\.build\xp-package\PRINTER-TAB-XP.exe"
 File "..\pc\app.ico"
 File "..\xp\LEEME.txt"
 File /oname=cJSON-LICENSE.txt "..\vendor\cjson\LICENSE"
 File /oname=NSIS-LICENSE.txt "..\.build\xp-tools\nsis-electron\COPYING"
 SetOutPath "$INSTDIR\engine"
 File "..\.build\xp-tools\sumatra\SumatraPDF.exe"
 File "..\vendor\sumatra-xp\COPYING"
 SetOutPath "$INSTDIR"
 CreateShortCut "$DESKTOP\PRINTER-TAB XP.lnk" "$INSTDIR\PRINTER-TAB-XP.exe" "" "$INSTDIR\app.ico"
 CreateDirectory "$SMPROGRAMS\PRINTER-TAB XP"
 CreateShortCut "$SMPROGRAMS\PRINTER-TAB XP\PRINTER-TAB XP.lnk" "$INSTDIR\PRINTER-TAB-XP.exe" "" "$INSTDIR\app.ico"
 WriteUninstaller "$INSTDIR\Desinstalar.exe"
 CreateShortCut "$SMPROGRAMS\PRINTER-TAB XP\Desinstalar.lnk" "$INSTDIR\Desinstalar.exe"
 WriteRegStr HKCU "Software\PRINTER-TAB-XP" "InstallDir" "$INSTDIR"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-XP" "DisplayName" "PRINTER-TAB XP"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-XP" "DisplayVersion" "0.6.3-XP2 experimental"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-XP" "UninstallString" '$\"$INSTDIR\Desinstalar.exe$\"'
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-XP" "DisplayIcon" "$INSTDIR\app.ico"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-XP" "Publisher" "Área de TI GMP"
SectionEnd
Section "Uninstall"
 Delete "$DESKTOP\PRINTER-TAB XP.lnk"
 Delete "$SMPROGRAMS\PRINTER-TAB XP\PRINTER-TAB XP.lnk"
 Delete "$SMPROGRAMS\PRINTER-TAB XP\Desinstalar.lnk"
 RMDir "$SMPROGRAMS\PRINTER-TAB XP"
 Delete "$INSTDIR\PRINTER-TAB-XP.exe"
 Delete "$INSTDIR\app.ico"
 Delete "$INSTDIR\LEEME.txt"
 Delete "$INSTDIR\cJSON-LICENSE.txt"
 Delete "$INSTDIR\NSIS-LICENSE.txt"
 Delete "$INSTDIR\engine\SumatraPDF.exe"
 Delete "$INSTDIR\engine\COPYING"
 RMDir "$INSTDIR\engine"
 Delete "$INSTDIR\Desinstalar.exe"
 RMDir "$INSTDIR"
 DeleteRegKey HKCU "Software\PRINTER-TAB-XP"
 DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PRINTER-TAB-XP"
 ; Preserve encrypted enrollment and uncertain jobs in LOCALAPPDATA\JADPrintXP.
SectionEnd
