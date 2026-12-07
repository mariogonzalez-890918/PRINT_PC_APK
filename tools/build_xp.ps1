param([ValidateSet('XP','Windows7')][string]$Target='XP')
$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$cacheRoot=Join-Path $projectRoot '.build'
$compiler=Join-Path $cacheRoot 'xp-tools\tcc\tcc.exe'
$nsis=Join-Path $cacheRoot 'xp-tools\nsis-electron\Bin\makensis.exe'
if (!(Test-Path -LiteralPath $compiler) -or !(Test-Path -LiteralPath $nsis)) { throw 'Run tools/prepare_xp.py first with the development Python.' }
if ($Target -eq 'Windows7') {
    $packageName='windows7-package'; $appName='PRINTER-TAB-Windows7.exe'; $testName='win7-tests.exe'
    $installerScript='windows7\installer.nsi'; $installerName='PRINTER-TAB-Instalador-0.8.1-Windows7-x86.exe'
    $defines=@('-DPT_WIN7')
} else {
    $packageName='xp-package'; $appName='PRINTER-TAB-XP.exe'; $testName='xp-tests.exe'
    $installerScript='xp\installer.nsi'; $installerName='PRINTER-TAB-Instalador-0.8.1-XP-x86.exe'
    $defines=@()
}
New-Item -ItemType Directory -Force -Path "$cacheRoot\$packageName","$projectRoot\dist" | Out-Null
$imports=@('wininet','winspool.drv','ole32','shell32','crypt32','comdlg32','advapi32','kernel32') | ForEach-Object { "$projectRoot\xp\$_.def" }
& $compiler "-I$projectRoot\vendor\cjson" '-Wl,-subsystem=windows' @defines -o "$cacheRoot\$packageName\$appName" "$projectRoot\xp\client.c" "$projectRoot\vendor\cjson\cJSON.c" @imports -luser32 -lgdi32
if ($LASTEXITCODE -ne 0) { throw "Native $Target client compilation failed" }
& $compiler "-I$projectRoot\vendor\cjson" @defines -o "$cacheRoot\$testName" "$projectRoot\xp\tests.c" "$projectRoot\vendor\cjson\cJSON.c" @imports -luser32 -lgdi32
if ($LASTEXITCODE -ne 0) { throw "Native $Target test compilation failed" }
& $nsis /V2 "$projectRoot\$installerScript"
if ($LASTEXITCODE -ne 0) { throw "$Target installer compilation failed" }
Get-FileHash -Algorithm SHA256 -LiteralPath "$projectRoot\dist\$installerName"
