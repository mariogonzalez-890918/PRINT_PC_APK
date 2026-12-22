$ErrorActionPreference='Stop'
$taskRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$taskJdk='C:\Program Files\Android\openjdk\jdk-21.0.8'
$taskAndroidJar=(Get-ChildItem -LiteralPath (Join-Path $taskRoot '.build/android-platform') -Filter android.jar -Recurse | Select-Object -First 1).FullName
$taskJson=Join-Path $taskRoot '.build/json-tests.jar'
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $taskJson).Hash -ne '3CF6CD6892E32E2B4C1C39E0F52F5248A2F5B37646FDFBB79A66B46B618414ED') {throw 'Dependencia JSON de pruebas no verificada.'}
$taskClasses=Join-Path $taskRoot '.build/android-outbox-tests'
New-Item -ItemType Directory -Force -Path $taskClasses | Out-Null
$taskSources=@('android/src/com/jad/print/ServerConnection.java','android/src/com/jad/print/PrintOutbox.java','tests/android/ServerConnectionTest.java','tests/android/PrintOutboxTest.java','tests/android/stubs/android/content/Context.java','tests/android/stubs/android/util/Base64.java','tests/android/stubs/android/util/AtomicFile.java') | ForEach-Object {Join-Path $taskRoot $_}
& "$taskJdk/bin/javac.exe" -encoding UTF-8 -classpath "$taskAndroidJar;$taskJson" -d $taskClasses @taskSources
if ($LASTEXITCODE -ne 0) {throw 'Falló la compilación de pruebas de cola Android.'}
& "$taskJdk/bin/java.exe" -classpath "$taskClasses;$taskJson;$taskAndroidJar" com.jad.print.PrintOutboxTest
if ($LASTEXITCODE -ne 0) {throw 'Fallaron las pruebas de cola Android.'}
