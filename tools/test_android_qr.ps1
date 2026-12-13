$ErrorActionPreference='Stop'
$taskRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$taskJdk='C:\Program Files\Android\openjdk\jdk-21.0.8'
$taskJson=Join-Path $taskRoot '.build\json-tests.jar'
if (!(Test-Path -LiteralPath $taskJson)) {Invoke-WebRequest 'https://repo.maven.apache.org/maven2/org/json/json/20240303/json-20240303.jar' -OutFile $taskJson}
if ((Get-FileHash $taskJson).Hash -ne '3CF6CD6892E32E2B4C1C39E0F52F5248A2F5B37646FDFBB79A66B46B618414ED') {throw 'JSON no verificado'}
$taskZxing=Join-Path $taskRoot 'vendor\zxing\core-3.5.3.jar'
if ((Get-FileHash $taskZxing).Hash -ne '8D8064C1636FDAEF7189DD9055C7D59950A8940A12F2293956446EC3C109FD82') {throw 'ZXing no verificado'}
$taskClasses=Join-Path $taskRoot '.build\android-qr-tests'
New-Item -ItemType Directory -Force $taskClasses | Out-Null
$taskSources=@('android/src/com/jad/print/InventoryQr.java','android/src/com/jad/print/QrImageDecoder.java','tests/android/InventoryQrTest.java') | ForEach-Object {Join-Path $taskRoot $_}
& "$taskJdk\bin\javac.exe" -encoding UTF-8 -classpath "$taskJson;$taskZxing" -d $taskClasses @taskSources
if ($LASTEXITCODE -ne 0) {throw 'Compilación de pruebas QR falló'}
& "$taskJdk\bin\java.exe" -classpath "$taskClasses;$taskJson;$taskZxing" com.jad.print.InventoryQrTest
if ($LASTEXITCODE -ne 0) {throw 'Pruebas QR fallaron'}
