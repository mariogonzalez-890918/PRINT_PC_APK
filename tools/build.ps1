param([switch]$WindowsOnly,[switch]$AndroidOnly,[switch]$ServerEdition,[ValidateSet('x64','x86')][string]$Architecture='x64')
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$cacheRoot = Join-Path $projectRoot '.build'
$jdkRoot = 'C:\Program Files\Android\openjdk\jdk-21.0.8'
$buildTools = Join-Path $cacheRoot 'android-tools\android-15'
$androidJar = Join-Path $cacheRoot 'android-platform\android-35\android.jar'
if (!$WindowsOnly -and !(Test-Path -LiteralPath $androidJar)) {
    $androidJar = (Get-ChildItem -LiteralPath (Join-Path $cacheRoot 'android-platform') -Filter android.jar -Recurse | Select-Object -First 1).FullName
}
$env:JAVA_HOME = $jdkRoot
$env:PATH = "$jdkRoot\bin;$env:PATH"
function Run-Checked([string]$program,[string[]]$arguments) {
    & $program @arguments
    if ($LASTEXITCODE -ne 0) { throw "Falló $program (código $LASTEXITCODE)" }
}
Run-Checked (Join-Path $cacheRoot 'python\python.exe') @((Join-Path $projectRoot 'tools\prepare_qr.py'))
if (!$AndroidOnly) { Run-Checked (Join-Path $cacheRoot 'python\python.exe') @((Join-Path $projectRoot 'tools\prepare_remote_transport.py')) }
if (!$AndroidOnly) { Run-Checked (Join-Path $cacheRoot 'python\python.exe') @((Join-Path $projectRoot 'tools\prepare_native_support.py')) }
Run-Checked (Join-Path $cacheRoot 'python\python.exe') @((Join-Path $projectRoot 'tools\prepare_vnc_support.py'))
$distRoot = Join-Path $projectRoot 'dist'
$androidBuild = Join-Path $cacheRoot 'apk'
New-Item -ItemType Directory -Force -Path $distRoot,$androidBuild,(Join-Path $androidBuild 'classes'),(Join-Path $androidBuild 'dex') | Out-Null
if (!$WindowsOnly) {
$zxingJar=Join-Path $projectRoot 'vendor\zxing\core-3.5.3.jar'
$zxingHash=(Get-Content -LiteralPath (Join-Path $projectRoot 'vendor\zxing\SHA256SUMS.txt')).Split(' ')[0]
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $zxingJar).Hash -ne $zxingHash) {throw 'Dependencia ZXing no verificada.'}
New-Item -ItemType Directory -Force -Path "$androidBuild\assets" | Out-Null
Copy-Item -Path "$projectRoot\vendor\novnc" -Destination "$androidBuild\assets" -Recurse -Force
New-Item -ItemType Directory -Force -Path "$androidBuild\assets\vnc" | Out-Null
Copy-Item -LiteralPath "$cacheRoot\vnc\droidvnc.apk" -Destination "$androidBuild\assets\vnc\droidvnc.apk" -Force
Copy-Item -Path "$projectRoot\vendor\droidvnc\*" -Destination "$androidBuild\assets\vnc" -Force
Copy-Item -LiteralPath "$projectRoot\vendor\zxing\LICENSE" -Destination "$androidBuild\assets\ZXing-LICENSE.txt" -Force
Run-Checked "$buildTools\aapt2.exe" @('compile','--dir',"$projectRoot\android\res",'-o',"$androidBuild\resources.zip")
Run-Checked "$buildTools\aapt2.exe" @('link','-o',"$androidBuild\unsigned.apk",'-I',$androidJar,'-A',"$androidBuild\assets",'--manifest',"$projectRoot\android\AndroidManifest.xml",'--version-code','17','--version-name','0.7.1',"$androidBuild\resources.zip")
$javaSources = @(Get-ChildItem -LiteralPath "$projectRoot\android\src" -Filter *.java -Recurse | ForEach-Object { $_.FullName })
Run-Checked "$jdkRoot\bin\javac.exe" (@('-encoding','UTF-8','--release','8','-classpath',"$androidJar;$zxingJar",'-d',"$androidBuild\classes") + $javaSources)
Run-Checked "$jdkRoot\bin\jar.exe" @('cf',"$androidBuild\classes.jar",'-C',"$androidBuild\classes",'.')
Run-Checked "$buildTools\d8.bat" @('--min-api','26','--lib',$androidJar,'--output',"$androidBuild\dex","$androidBuild\classes.jar",$zxingJar)
Run-Checked "$jdkRoot\bin\jar.exe" @('uf',"$androidBuild\unsigned.apk",'-C',"$androidBuild\dex",'classes.dex')
Run-Checked "$buildTools\zipalign.exe" @('-f','4',"$androidBuild\unsigned.apk","$androidBuild\aligned.apk")
# The signing key stays local and is never placed in an installer or source archive.
$keyRoot = Join-Path $env:LOCALAPPDATA 'JADPrint\signing'
New-Item -ItemType Directory -Force -Path $keyRoot | Out-Null
$keyFile = Join-Path $keyRoot 'android.jks'
$passwordFile = Join-Path $keyRoot 'password.txt'
if (!(Test-Path -LiteralPath $keyFile)) {
    throw 'Falta la clave original de firma. No se generará una clave distinta para esta actualización.'
}
Run-Checked "$buildTools\apksigner.bat" @('sign','--ks',$keyFile,'--ks-key-alias','jadprint','--ks-pass',"file:$passwordFile",'--out',"$distRoot\PRINTER-TAB-Android-0.7.1.apk","$androidBuild\aligned.apk")
Run-Checked "$buildTools\apksigner.bat" @('verify','--verbose',"$distRoot\PRINTER-TAB-Android-0.7.1.apk")
Run-Checked "$buildTools\aapt2.exe" @('dump','badging',"$distRoot\PRINTER-TAB-Android-0.7.1.apk")

}
if ($AndroidOnly) { exit 0 }

if ($Architecture -eq 'x86') {
    $runtimeSource=Join-Path $cacheRoot 'python-x86'
    $sumatraSource=Join-Path $cacheRoot 'sumatra-x86'
    $packageRoot=Join-Path $cacheRoot 'package-x86'
    $installerName='PRINTER-TAB-Instalador-1.1.2-x86'
} else {
    $runtimeSource=Join-Path $cacheRoot 'python'
    $sumatraSource=Join-Path $cacheRoot 'sumatra'
    $packageRoot=Join-Path $cacheRoot 'package-client-x64'
    $installerName='PRINTER-TAB-Instalador-1.1.2'
    if($ServerEdition){$packageRoot=Join-Path $cacheRoot 'package-services-beta-final';$installerName='PRINTER-TAB-Servidor-1.1.2'}
}
if (!(Test-Path -LiteralPath (Join-Path $runtimeSource 'python.exe'))) { throw 'Falta el runtime. Para x86 ejecuta tools/prepare_x86.py primero.' }
New-Item -ItemType Directory -Force -Path $packageRoot,(Join-Path $packageRoot 'runtime'),(Join-Path $packageRoot 'pc'),(Join-Path $packageRoot 'engine') | Out-Null
Copy-Item -Path "$runtimeSource\*" -Destination "$packageRoot\runtime" -Recurse -Force
if ($Architecture -eq 'x64' -and $ServerEdition) {
    $servicesStage=Join-Path $cacheRoot 'services-app'
    if (!(Test-Path -LiteralPath (Join-Path $servicesStage 'runtime\node.exe'))) {throw 'Compila primero el módulo: desde services ejecuta node ../tools/build_services.mjs'}
    New-Item -ItemType Directory -Force -Path (Join-Path $packageRoot 'maintenance') | Out-Null
    Copy-Item -LiteralPath (Join-Path $projectRoot 'services\Node-LICENSE.txt') -Destination (Join-Path $servicesStage 'runtime\LICENSE.txt') -Force
    Copy-Item -Path (Join-Path $servicesStage '*') -Destination (Join-Path $packageRoot 'maintenance') -Recurse -Force
}
# Embedded Python adds this explicit directory to sys.path for application modules.
@('python313.zip','.','..\pc','import site') | Set-Content -LiteralPath "$packageRoot\runtime\python313._pth" -Encoding ascii
Copy-Item -Path "$projectRoot\pc\*.py","$projectRoot\pc\*.html","$projectRoot\pc\*.css","$projectRoot\pc\*.js","$projectRoot\pc\*.svg","$projectRoot\pc\*.ico","$projectRoot\pc\*.png" -Destination "$packageRoot\pc" -Force
New-Item -ItemType Directory -Force -Path "$packageRoot\native" | Out-Null
Copy-Item -LiteralPath "$cacheRoot\native\$Architecture\RustDesk.exe" -Destination "$packageRoot\native\RustDesk.exe" -Force
Copy-Item -LiteralPath "$projectRoot\tools\native-components.json" -Destination "$packageRoot\native\components.json" -Force
Copy-Item -Path "$projectRoot\vendor\rustdesk\*" -Destination "$packageRoot\native" -Force
New-Item -ItemType Directory -Force -Path "$packageRoot\vnc" | Out-Null
Copy-Item -LiteralPath "$cacheRoot\vnc\tightvnc-$Architecture.msi" -Destination "$packageRoot\vnc\TightVNC.msi" -Force
Copy-Item -LiteralPath "$cacheRoot\vnc\$Architecture\tvnviewer.exe" -Destination "$packageRoot\vnc\tvnviewer.exe" -Force
Copy-Item -LiteralPath "$projectRoot\tools\vnc-components.json" -Destination "$packageRoot\vnc\components.json" -Force
Copy-Item -Path "$projectRoot\vendor\tightvnc\*" -Destination "$packageRoot\vnc" -Force
if (Test-Path -LiteralPath "$packageRoot\JADPrint.exe") { Remove-Item -LiteralPath "$packageRoot\JADPrint.exe" -Force }
$sumatraExe = Get-ChildItem -LiteralPath $sumatraSource -Filter '*.exe' | Select-Object -First 1
Copy-Item -LiteralPath $sumatraExe.FullName -Destination "$packageRoot\engine\SumatraPDF.exe" -Force
Copy-Item -LiteralPath "$projectRoot\vendor\newtonsoft-json\Newtonsoft.Json.dll" -Destination "$packageRoot\Newtonsoft.Json.dll" -Force
Copy-Item -LiteralPath "$projectRoot\vendor\newtonsoft-json\LICENSE.md" -Destination "$packageRoot\Newtonsoft.Json-LICENSE.md" -Force
Copy-Item -LiteralPath (Join-Path $sumatraSource 'COPYING') -Destination "$packageRoot\engine\COPYING" -Force
Run-Checked 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' @('/nologo','/target:winexe',"/platform:$Architecture",'/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll','/reference:System.ServiceProcess.dll',"/reference:$projectRoot\vendor\newtonsoft-json\Newtonsoft.Json.dll","/win32icon:$projectRoot\pc\app.ico","/out:$packageRoot\PRINTER-TAB.exe","$projectRoot\tools\Launcher.cs","$projectRoot\tools\JsonCodec.cs","$projectRoot\tools\NativeSupportPanel.cs","$projectRoot\tools\NativeFirewall.cs","$projectRoot\tools\NativeAutoSetup.cs","$projectRoot\tools\VncTools.cs")
Run-Checked 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' @('/nologo','/target:winexe',"/platform:$Architecture","/out:$packageRoot\UpdateApply.exe","$projectRoot\tools\UpdateApply.cs")
Run-Checked 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' @('/nologo','/target:winexe',"/platform:$Architecture",'/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll',"/out:$packageRoot\RemoteNotice.exe","$projectRoot\tools\RemoteNotice.cs")
$recoveryCache=Join-Path $cacheRoot 'downloads\recovery-stable'
$recoveryStable=Join-Path $recoveryCache 'RecoveryApply.exe'
if (!(Test-Path -LiteralPath $recoveryStable)) {
    New-Item -ItemType Directory -Force -Path $recoveryCache | Out-Null
    $recoveryArchive=Join-Path $cacheRoot 'downloads\Componente-Recuperacion-0.9.5.zip'
    Invoke-WebRequest 'https://github.com/mariogonzalez-890918/PRINT_PC_APK/releases/download/v0.9.6-beta.1/Componente-Recuperacion-0.9.5.zip' -OutFile $recoveryArchive
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $recoveryZip=[IO.Compression.ZipFile]::OpenRead($recoveryArchive)
    try {
        if ($recoveryZip.Entries.Count -ne 1 -or $recoveryZip.Entries[0].FullName -ne 'RecoveryApply.exe' -or $recoveryZip.Entries[0].Length -ne 15360) {throw 'Paquete de recuperación inválido'}
        [IO.Compression.ZipFileExtensions]::ExtractToFile($recoveryZip.Entries[0],$recoveryStable,$false)
    } finally {$recoveryZip.Dispose()}
}
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $recoveryStable).Hash -ne '71F49A7455A43010A0D4CDE131DF2B9381B7196C6F9D164552EE49496FC48322') {throw 'El componente estable de recuperación no coincide.'}
Copy-Item -LiteralPath $recoveryStable -Destination "$packageRoot\RecoveryApply.exe" -Force
Run-Checked (Join-Path $cacheRoot 'python\python.exe') @((Join-Path $projectRoot 'tools\verify_windows_package.py'),$packageRoot,'--architecture',$Architecture)
$installerArgs=@('/Q',"/DTargetArch=$Architecture")
if($ServerEdition){$installerArgs+='/DServerEdition=1'}
$installerArgs+="$projectRoot\tools\installer.iss"
Run-Checked "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" $installerArgs
Get-FileHash -Algorithm SHA256 -LiteralPath "$distRoot\PRINTER-TAB-Android-0.7.1.apk","$distRoot\$installerName.exe" | Format-List
