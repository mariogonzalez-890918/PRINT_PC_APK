param([switch]$NoLaunch,[switch]$NoOpen,[string]$ReportPath='')
# Read-only diagnosis. No account/configuration files, printing or network requests.
$ErrorActionPreference='Stop'
$lines=New-Object System.Collections.Generic.List[string]
function Add-Line([string]$text) { $lines.Add($text) }
Add-Line 'PRINTER-TAB - Diagnostico de arranque'
Add-Line ('Fecha: '+(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
Add-Line 'No se leen cuentas, codigos de registro ni documentos. No se envia este reporte automaticamente.'
try {
 $os=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
 Add-Line ('Windows: '+$os.ProductName+' | '+$os.DisplayVersion+' | build '+$os.CurrentBuildNumber+'.'+$os.UBR)
} catch { Add-Line ('Windows: '+[Environment]::OSVersion.VersionString) }
Add-Line ('SO de 64 bits: '+[Environment]::Is64BitOperatingSystem)
Add-Line ('PowerShell: '+$PSVersionTable.PSVersion.ToString())
try {
 $net=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full'
 Add-Line ('.NET Framework Full: '+$net.Release+' | '+$net.Version)
} catch { Add-Line '.NET Framework Full: no se pudo consultar.' }
foreach($name in @('System.Windows.Forms','System.Drawing','System.Web.Extensions')) {
 try { $assembly=[Reflection.Assembly]::LoadWithPartialName($name);if(!$assembly){throw 'No disponible'};Add-Line ('Biblioteca '+$name+': '+$assembly.GetName().Version) }
 catch { Add-Line ('Biblioteca '+$name+': ERROR '+$_.Exception.Message) }
}
$install=Join-Path $env:LOCALAPPDATA 'Programs\PRINTER-TAB'
$exe=Join-Path $install 'PRINTER-TAB.exe'
Add-Line ('Instalacion de este usuario: '+$install)
foreach($name in @('PRINTER-TAB.exe','pc\app.ico','pc\logo.png','pc\main.py','runtime\python.exe','runtime\python313.dll','runtime\vcruntime140.dll','runtime\vcruntime140_1.dll','runtime\python313._pth')) {
 $file=Join-Path $install $name
 try { $item=Get-Item -LiteralPath $file;Add-Line ($name+': OK | '+$item.Length+' bytes') }
 catch { Add-Line ($name+': NO ENCONTRADO O SIN ACCESO') }
}
function Probe-Runtime([string]$arguments) {
 $start=New-Object Diagnostics.ProcessStartInfo
 $start.FileName=Join-Path $install 'runtime\python.exe';$start.Arguments=$arguments
 $start.WorkingDirectory=$install;$start.UseShellExecute=$false;$start.CreateNoWindow=$true
 $start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
 $process=New-Object Diagnostics.Process;$process.StartInfo=$start
 try {
  [void]$process.Start()
  $output=$process.StandardOutput.ReadToEndAsync();$errors=$process.StandardError.ReadToEndAsync()
  if(!$process.WaitForExit(12000)){ $process.Kill();Add-Line 'Python: tiempo de espera agotado (12 s).';return }
  Add-Line ('Python: codigo '+$process.ExitCode+' (0x'+$process.ExitCode.ToString('X8')+')')
  Add-Line ($output.Result.Trim());Add-Line ($errors.Result.Trim())
 } catch { Add-Line ('Python: ERROR '+$_.Exception.Message) }
 finally { $process.Dispose() }
}
if(Test-Path -LiteralPath (Join-Path $install 'runtime\python.exe')) {
 Probe-Runtime '--version'
 Probe-Runtime '-c "import sys; import PIL, openpyxl, hub, agent; print(''Dependencias de Python: OK'')"'
}
if(!$NoLaunch -and (Test-Path -LiteralPath $exe)) {
 try {
  $running=@(Get-Process -Name 'PRINTER-TAB' -ErrorAction SilentlyContinue | Where-Object { try { $_.Path -eq $exe } catch { $false } })
  if($running.Count) { Add-Line ('Panel ya en ejecucion: '+$running.Count+' proceso(s). Revisa la bandeja junto al reloj. No se abrio otro panel.') }
  else {
   $start=New-Object Diagnostics.ProcessStartInfo;$start.FileName=$exe;$start.WorkingDirectory=$install;$start.UseShellExecute=$false
   $process=[Diagnostics.Process]::Start($start)
   try {
    if($process.WaitForExit(8000)){ Add-Line ('Panel termino: codigo '+$process.ExitCode+' (0x'+$process.ExitCode.ToString('X8')+')') }
    else { $process.Refresh();Add-Line ('Panel sigue activo. Ventana principal: '+$process.MainWindowHandle+'. No se detuvo el proceso.') }
   } finally { $process.Dispose() }
  }
 } catch { Add-Line ('No se pudo iniciar el panel: '+$_.Exception.Message) }
}
Add-Line 'Errores de Windows relacionados con PRINTER-TAB (ultimas 4 horas):'
try {
 $events=@(Get-WinEvent -FilterHashtable @{LogName='Application';Id=1000,1001,1026;StartTime=(Get-Date).AddHours(-4)} -MaxEvents 150 -ErrorAction SilentlyContinue | Where-Object { $_.Message -match 'PRINTER-TAB' } | Select-Object -First 6)
 if(!$events.Count){Add-Line 'No se encontraron eventos coincidentes o el usuario no puede consultar el registro.'}
 foreach($event in $events){Add-Line ($event.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss')+' | '+$event.ProviderName+' | '+$event.Id);Add-Line $event.Message}
} catch { Add-Line ('Registro no disponible: '+$_.Exception.Message) }
if(!$ReportPath) {
 $folder=[Environment]::GetFolderPath('Desktop');if(!$folder){$folder=$env:TEMP}
 $ReportPath=Join-Path $folder ('PRINTER-TAB-Diagnostico-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.txt')
}
try { [IO.File]::WriteAllLines($ReportPath,$lines,[Text.Encoding]::UTF8) }
catch { $ReportPath=Join-Path $env:TEMP ('PRINTER-TAB-Diagnostico-'+[Guid]::NewGuid().ToString('N')+'.txt');[IO.File]::WriteAllLines($ReportPath,$lines,[Text.Encoding]::UTF8) }
Write-Output ('Reporte creado: '+$ReportPath)
if(!$NoOpen){Start-Process -FilePath 'notepad.exe' -ArgumentList ('"'+$ReportPath+'"')}
