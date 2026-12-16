param(
    [string]$GameDir = "D:\GATVEnhanced\GTAVEnhanced",
    [switch]$DeployConfig
)

$ErrorActionPreference = "Stop"

$csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (-not (Test-Path $csc)) {
    throw "C# compiler not found at $csc"
}

$shvdn3 = Join-Path $GameDir "ScriptHookVDotNet3.dll"
if (-not (Test-Path $shvdn3)) {
    throw "ScriptHookVDotNet3.dll not found at $shvdn3"
}

$src = Join-Path $PSScriptRoot "RealManualGear.cs"
$scriptsDir = Join-Path $GameDir "scripts"
if (-not (Test-Path $scriptsDir)) {
    New-Item -ItemType Directory -Path $scriptsDir -Force | Out-Null
}
$outDll = Join-Path $scriptsDir "RealManualGear.dll"

Write-Host "Compiling RealManualGear.cs -> $outDll"
& $csc /target:library /optimize+ /nologo /codepage:65001 `
    "/out:$outDll" `
    "/reference:$shvdn3" `
    /reference:System.dll `
    /reference:System.Drawing.dll `
    /reference:System.Windows.Forms.dll `
    $src

if ($LASTEXITCODE -ne 0) {
    throw "csc.exe failed with exit code $LASTEXITCODE"
}

if ($DeployConfig) {
    $srcIni = Join-Path $PSScriptRoot "RealManualGear.ini"
    $dstIni = Join-Path $scriptsDir "RealManualGear.ini"
    Copy-Item -Path $srcIni -Destination $dstIni -Force
    Write-Host "Deployed config -> $dstIni"
}

Write-Host "Build & deploy succeeded. Press Insert in-game to hot-reload SHVDN3 scripts."
