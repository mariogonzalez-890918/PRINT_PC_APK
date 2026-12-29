#ifndef TargetArch
  #define TargetArch "x64"
#endif
#if TargetArch == "x86"
  #define PackagePath "..\.build\package-x86"
  #define InstallerName "PRINTER-TAB-Instalador-1.1.1-x86"
#elif defined(ServerEdition)
  #define PackagePath "..\.build\package-services-beta-final"
  #define InstallerName "PRINTER-TAB-Servidor-1.1.1"
#else
  #define PackagePath "..\.build\package-client-x64"
  #define InstallerName "PRINTER-TAB-Instalador-1.1.1"
#endif
[Setup]
AppId={{35063ED7-9DB3-45CD-BE74-BFAF9F15BBE9}
AppName=PRINTER-TAB
AppVersion=1.1.1
AppVerName=PRINTER-TAB 1.1.1 (Soporte remoto y Servicios)
MinVersion=10.0
AppPublisher=Área de TI GMP
DefaultDirName={localappdata}\Programs\PRINTER-TAB
DefaultGroupName=PRINTER-TAB
PrivilegesRequired=lowest
#if TargetArch == "x86"
ArchitecturesAllowed=x86compatible
#else
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
#endif
OutputDir=..\dist
OutputBaseFilename={#InstallerName}
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\pc\app.ico
UsePreviousGroup=no
UninstallDisplayIcon={app}\PRINTER-TAB.exe
CloseApplications=yes
SetupLogging=yes
ChangesAssociations=yes

[Registry]
Root: HKCU; Subkey: "Software\Classes\printer-tab"; ValueType: string; ValueName: ""; ValueData: "URL:PRINTER-TAB Soporte técnico"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\printer-tab"; ValueType: string; ValueName: "URL Protocol"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\printer-tab\shell\open\command"; ValueType: string; ValueData: """{app}\PRINTER-TAB.exe"" ""%1"""

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo PRINTER-TAB en el escritorio"
Name: "startupagent"; Description: "Iniciar el agente de impresión al entrar a Windows (después de vincular esta PC)"; Flags: unchecked

[Files]
Source: "{#PackagePath}\RecoveryApply.exe"; Flags: dontcopy
Source: "{#PackagePath}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\docs\SERVICIOS-MIGRACION-BETA.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\docs\IMPRESION-BETA.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\docs\SOPORTE-REMOTO-BETA.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\docs\PRINTER-TAB-1.1.1.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Regresar a versión anterior"; Filename: "{app}\RecoveryApply.exe"; Parameters: "--recover ""{app}"""
Name: "{group}\PRINTER-TAB"; Filename: "{app}\PRINTER-TAB.exe"
Name: "{group}\Desinstalar PRINTER-TAB"; Filename: "{uninstallexe}"
Name: "{autodesktop}\PRINTER-TAB"; Filename: "{app}\PRINTER-TAB.exe"; Tasks: desktopicon
Name: "{userstartup}\PRINTER-TAB"; Filename: "{app}\PRINTER-TAB.exe"; Parameters: "agent"; Tasks: startupagent

[InstallDelete]
Type: files; Name: "{app}\JADPrint.exe"
Type: files; Name: "{autodesktop}\JAD Print - Consola.lnk"
Type: files; Name: "{autodesktop}\JAD Print - Agente.lnk"
Type: files; Name: "{userstartup}\JAD Print - Agente.lnk"
Type: files; Name: "{userprograms}\JAD Print\Consola administrador.lnk"
Type: files; Name: "{userprograms}\JAD Print\Agente de impresión.lnk"
Type: files; Name: "{userprograms}\JAD Print\Desinstalar JAD Print.lnk"

[Run]
Filename: "{app}\PRINTER-TAB.exe"; Parameters: "--native-auto-start"; Flags: nowait runasoriginaluser
#ifdef ServerEdition
Filename: "{app}\PRINTER-TAB.exe"; Parameters: "hub"; Description: "Abrir PRINTER-TAB e iniciar el servidor"; Flags: nowait postinstall skipifsilent
#else
Filename: "{app}\PRINTER-TAB.exe"; Description: "Abrir PRINTER-TAB"; Flags: nowait postinstall skipifsilent
#endif


[Code]
var BackupMade, InstallCompleted: Boolean;
function PrepareToInstall(var NeedsRestart: Boolean): String;
var Code: Integer; Helper: String;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\PRINTER-TAB.exe')) then begin
    ExtractTemporaryFile('RecoveryApply.exe');
    Helper := ExpandConstant('{tmp}\RecoveryApply.exe');
    if not Exec(Helper, '--snapshot "' + ExpandConstant('{app}') + '" {#SetupSetting("AppVersion")}', '', SW_HIDE, ewWaitUntilTerminated, Code) then begin
      Result := 'No se pudo preparar la recuperación. Se conserva la versión instalada.'; exit;
    end;
    if Code <> 0 then begin
      Result := 'No se pudo identificar o respaldar la versión instalada. También se rechaza instalar una versión anterior. No se reemplazó el programa.'; exit;
    end;
    BackupMade := True;
  end;
end;
procedure CurStepChanged(CurStep: TSetupStep);
var Code: Integer;
begin
  if CurStep = ssPostInstall then begin
    if not Exec(ExpandConstant('{app}\runtime\python.exe'), '-X utf8 "' + ExpandConstant('{app}\pc\install_check.py') + '" --version {#SetupSetting("AppVersion")} --log "' + ExpandConstant('{localappdata}\JADPrint\diagnostics\instalacion-{#SetupSetting("AppVersion")}.txt') + '"', ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Code) then Code := 1;
    if Code <> 0 then RaiseException('La nueva versión no pasó su comprobación. Se cancela y se recupera la instalación anterior. Detalle: ' + ExpandConstant('{localappdata}\JADPrint\diagnostics\instalacion-{#SetupSetting("AppVersion")}.txt'));
  end;
  if CurStep = ssDone then InstallCompleted := True;
end;
procedure DeinitializeSetup();
var Code: Integer;
begin
  if BackupMade and not InstallCompleted then begin
    Exec(ExpandConstant('{tmp}\RecoveryApply.exe'), '--restore-only "' + ExpandConstant('{app}') + '"', '', SW_HIDE, ewWaitUntilTerminated, Code);
  end;
end;
