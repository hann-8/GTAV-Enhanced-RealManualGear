param(
    [string]$GameDir = "D:\GATVEnhanced\GTAVEnhanced"
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot

$pairs = @(
    @{ Src = "$GameDir\scripts\RealManualGear.ini";            Dst = "$repoRoot\mods\RealManualGear\RealManualGear.ini" },
    @{ Src = "$GameDir\scripts\ManualGear\GearShift.wav";      Dst = "$repoRoot\mods\RealManualGear\assets\GearShift.wav" },
    @{ Src = "$GameDir\menyooStuff\menyooConfig.ini";          Dst = "$repoRoot\configs\menyooConfig.ini" },
    @{ Src = "$GameDir\menyooStuff\AddedVehicleModels.xml";    Dst = "$repoRoot\configs\AddedVehicleModels.xml" },
    @{ Src = "$GameDir\newmods\common\data\dlclist.xml";       Dst = "$repoRoot\configs\dlclist.xml" },
    @{ Src = "$GameDir\newmods\common\data\gameconfig.xml";    Dst = "$repoRoot\configs\gameconfig.xml" },
    @{ Src = "$GameDir\ScriptHookVDotNet.ini";                 Dst = "$repoRoot\configs\ScriptHookVDotNet.ini" },
    @{ Src = "$GameDir\RageOpenV.ini";                         Dst = "$repoRoot\configs\RageOpenV.ini" },
    @{ Src = "$GameDir\HeapAdjuster.ini";                      Dst = "$repoRoot\configs\HeapAdjuster.ini" },
    @{ Src = "$GameDir\PackfileLimitAdjusterEnhanced.ini";     Dst = "$repoRoot\configs\PackfileLimitAdjusterEnhanced.ini" },
    @{ Src = "$GameDir\args.txt";                              Dst = "$repoRoot\configs\args.txt" },
    @{ Src = "$GameDir\commandline.txt";                       Dst = "$repoRoot\configs\commandline.txt" }
)

foreach ($p in $pairs) {
    if (Test-Path $p.Src) {
        Copy-Item -Path $p.Src -Destination $p.Dst -Force
        Write-Host "Synced: $($p.Src) -> $($p.Dst)"
    }
}

Write-Host "Done. Run 'git status' and 'git diff' to inspect your tuned changes before committing."
