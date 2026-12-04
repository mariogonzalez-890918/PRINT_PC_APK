$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$cacheRoot=Join-Path $projectRoot '.build'
$compiler=Join-Path $cacheRoot 'xp-tools\tcc\tcc.exe'
$nsis=Join-Path $cacheRoot 'xp-tools\nsis-electron\Bin\makensis.exe'
if (!(Test-Path -LiteralPath $compiler) -or !(Test-Path -LiteralPath $nsis)) { throw 'Run tools/prepare_xp.py first with the development Python.' }
New-Item -ItemType Directory -Force -Path "$cacheRoot\xp-package","$projectRoot\dist" | Out-Null
$imports=@('wininet','winspool.drv','ole32','shell32','crypt32','comdlg32') | ForEach-Object { "$projectRoot\xp\$_.def" }
& $compiler "-I$projectRoot\vendor\cjson" '-Wl,-subsystem=windows' -o "$cacheRoot\xp-package\PRINTER-TAB-XP.exe" "$projectRoot\xp\client.c" "$projectRoot\vendor\cjson\cJSON.c" @imports -luser32 -lgdi32
if ($LASTEXITCODE -ne 0) { throw 'Native XP client compilation failed' }
& $compiler "-I$projectRoot\vendor\cjson" -o "$cacheRoot\xp-tests.exe" "$projectRoot\xp\tests.c" "$projectRoot\vendor\cjson\cJSON.c" @imports -luser32 -lgdi32
if ($LASTEXITCODE -ne 0) { throw 'Native XP test compilation failed' }
& $nsis /V2 "$projectRoot\xp\installer.nsi"
if ($LASTEXITCODE -ne 0) { throw 'XP installer compilation failed' }
Get-FileHash -Algorithm SHA256 -LiteralPath "$projectRoot\dist\PRINTER-TAB-Instalador-0.6.3-XP2-x86.exe"
