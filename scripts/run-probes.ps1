param([switch]$SkipBootstrap)
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
if (-not $SkipBootstrap) { & (Join-Path $PSScriptRoot 'bootstrap-desktop.ps1') -WithMesa }
$JdkRoot = Join-Path $ProjectRoot '.deps/jdk-17.0.16+8'
$Compiler = Join-Path $ProjectRoot '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
$Artifacts = Join-Path $ProjectRoot 'artifacts'
$Classes = Join-Path $Artifacts 'java-classes'
$NativeProbe = Join-Path $Artifacts 'ps4jni_probe.dll'
$EmbeddedProbe = Join-Path $Artifacts 'embed_probe.exe'
$GraphicsProbe = Join-Path $Artifacts 'gl_probe.exe'
New-Item -ItemType Directory -Force -Path $Artifacts,$Classes | Out-Null
$originalPath = $env:PATH
$injectedJavaFlags = @{}
foreach ($name in @('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS')) {
    $injectedJavaFlags[$name] = [Environment]::GetEnvironmentVariable($name,'Process')
    Remove-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue
}
try {
    $env:PATH = "$JdkRoot/bin/server;$JdkRoot/bin;$(Split-Path $Compiler);$originalPath"
    & (Join-Path $JdkRoot 'bin/javac.exe') --release 17 -d $Classes (Join-Path $ProjectRoot 'probes/java/RuntimeProbe.java')
    if ($LASTEXITCODE -ne 0) { throw 'Java compatibility probe compilation failed.' }
    & $Compiler '-std=c++17' '-O2' '-static' '-shared' '-I' "$JdkRoot/include" '-I' "$JdkRoot/include/win32" (Join-Path $ProjectRoot 'probes/java/native_probe.cpp') '-o' $NativeProbe
    if ($LASTEXITCODE -ne 0) { throw 'JNI compatibility probe compilation failed.' }
    & $Compiler '-std=c++17' '-O2' '-static' '-I' "$JdkRoot/include" '-I' "$JdkRoot/include/win32" (Join-Path $ProjectRoot 'probes/jvm/embed_probe.cpp') "$JdkRoot/lib/jvm.lib" '-o' $EmbeddedProbe
    if ($LASTEXITCODE -ne 0) { throw 'Embedded JVM probe compilation failed.' }
    & $Compiler '-std=c++17' '-O2' '-static' '-I' (Join-Path $ProjectRoot '.deps/include') (Join-Path $ProjectRoot 'probes/gl_probe.cpp') '-o' $GraphicsProbe
    if ($LASTEXITCODE -ne 0) { throw 'Graphics compatibility probe compilation failed.' }
    $javaOutput = & (Join-Path $JdkRoot 'bin/java.exe') '-Xmx256m' '-cp' $Classes 'RuntimeProbe' '--jni' $NativeProbe
    if ($LASTEXITCODE -ne 0) { throw 'Java/JNI compatibility probe failed.' }
    $javaReport = $javaOutput | ConvertFrom-Json
    $javaReport | Add-Member -NotePropertyName 'status' -NotePropertyValue 'passed'
    $javaReport | Add-Member -NotePropertyName 'host' -NotePropertyValue 'windows-x64'
    $javaReport | Add-Member -NotePropertyName 'ps4_verified' -NotePropertyValue $false
    $javaReport | Add-Member -NotePropertyName 'execution' -NotePropertyValue 'subprocess'
    $javaReport | ConvertTo-Json -Depth 10 | Set-Content -Encoding utf8 (Join-Path $Artifacts 'desktop-java-report.json')
    $embedOutput = & $EmbeddedProbe $Classes $NativeProbe
    if ($LASTEXITCODE -ne 0) { throw 'JNI_CreateJavaVM compatibility probe failed.' }
    $embedReport = $embedOutput | ConvertFrom-Json
    $embedReport | Add-Member -NotePropertyName 'status' -NotePropertyValue 'passed'
    $embedReport | Add-Member -NotePropertyName 'host' -NotePropertyValue 'windows-x64'
    $embedReport | Add-Member -NotePropertyName 'ps4_verified' -NotePropertyValue $false
    $embedReport | Add-Member -NotePropertyName 'execution' -NotePropertyValue 'JNI_CreateJavaVM'
    $embedReport | ConvertTo-Json -Depth 10 | Set-Content -Encoding utf8 (Join-Path $Artifacts 'desktop-embedded-java-report.json')
    $graphicsOutput = & $GraphicsProbe (Join-Path $ProjectRoot '.deps/mesa-25.0.7/x64/osmesa.dll') (Join-Path $Artifacts 'desktop-gl.ppm')
    $graphicsExit = $LASTEXITCODE
    $graphicsOutput | Set-Content -Encoding utf8 (Join-Path $Artifacts 'desktop-gl-report.json')
    if ($graphicsExit -ne 0) { throw 'Mesa softpipe graphics compatibility probe failed; see artifacts/desktop-gl-report.json.' }
    Write-Host 'Desktop Java 17, JNI, embedded JVM, and Mesa 25.0.7 softpipe probes passed.'
    Write-Host 'Reports and the 640x360 rendered image are in artifacts. PS4 compatibility remains unverified.'
} finally {
    $env:PATH = $originalPath
    foreach ($name in $injectedJavaFlags.Keys) {
        if ($null -eq $injectedJavaFlags[$name]) { Remove-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue }
        else { [Environment]::SetEnvironmentVariable($name,$injectedJavaFlags[$name],'Process') }
    }
}
