param(
    [string]$GameDir = "D:\GATVEnhanced\GTAVEnhanced",
    [switch]$DeployConfig,
    [switch]$DeployAssets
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

$src = Join-Path $PSScriptRoot "src\RealManualGear.cs"
$scriptsDir = Join-Path $GameDir "scripts"
if (-not (Test-Path $scriptsDir)) {
    New-Item -ItemType Directory -Path $scriptsDir -Force | Out-Null
}
$outDll = Join-Path $scriptsDir "RealManualGear.dll"

Write-Host "Compiling src\RealManualGear.cs -> $outDll"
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
    $srcIni = Join-Path $PSScriptRoot "config\RealManualGear.ini"
    $dstIni = Join-Path $scriptsDir "RealManualGear.ini"
    Copy-Item -Path $srcIni -Destination $dstIni -Force
    Write-Host "Deployed config -> $dstIni"
}

if ($DeployAssets -or $DeployConfig) {
    $wavSrc = Join-Path $PSScriptRoot "assets\GearShift.wav"
    if (Test-Path $wavSrc) {
        $assetDstDir = Join-Path $scriptsDir "ManualGear"
        if (-not (Test-Path $assetDstDir)) {
            New-Item -ItemType Directory -Path $assetDstDir -Force | Out-Null
        }
        Copy-Item -Path $wavSrc -Destination (Join-Path $assetDstDir "GearShift.wav") -Force
        Write-Host "Deployed asset -> $(Join-Path $assetDstDir 'GearShift.wav')"
    }
}

Write-Host "Build & deploy succeeded. Reload in-game via SHVDN reload key or F4 -> Reload()."
