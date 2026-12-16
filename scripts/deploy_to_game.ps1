param(
    [string]$GameDir = "D:\GATVEnhanced\GTAVEnhanced",
    [switch]$DeployGameConfigs
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot

& "$repoRoot\mods\RealManualGear\build.ps1" -GameDir $GameDir -DeployConfig -DeployAssets
& "$repoRoot\mods\SoundSwap\build.ps1" -GameDir $GameDir

if ($DeployGameConfigs) {
    $pairs = @(
        @{ Src = "$repoRoot\configs\menyooConfig.ini";                  Dst = "$GameDir\menyooStuff\menyooConfig.ini" },
        @{ Src = "$repoRoot\configs\AddedVehicleModels.xml";            Dst = "$GameDir\menyooStuff\AddedVehicleModels.xml" },
        @{ Src = "$repoRoot\configs\dlclist.xml";                       Dst = "$GameDir\newmods\common\data\dlclist.xml" },
        @{ Src = "$repoRoot\configs\gameconfig.xml";                    Dst = "$GameDir\newmods\common\data\gameconfig.xml" },
        @{ Src = "$repoRoot\configs\ScriptHookVDotNet.ini";             Dst = "$GameDir\ScriptHookVDotNet.ini" },
        @{ Src = "$repoRoot\configs\RageOpenV.ini";                     Dst = "$GameDir\RageOpenV.ini" },
        @{ Src = "$repoRoot\configs\HeapAdjuster.ini";                  Dst = "$GameDir\HeapAdjuster.ini" },
        @{ Src = "$repoRoot\configs\PackfileLimitAdjusterEnhanced.ini"; Dst = "$GameDir\PackfileLimitAdjusterEnhanced.ini" }
    )
    foreach ($p in $pairs) {
        if (Test-Path $p.Src) {
            Copy-Item -Path $p.Src -Destination $p.Dst -Force
            Write-Host "Deployed config: $($p.Dst)"
        }
    }
}

Write-Host "All mods built & deployed to $GameDir. Press Insert in-game to hot-reload."
