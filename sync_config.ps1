param(
    [string]$GameDir = "D:\GATVEnhanced\GTAVEnhanced"
)

$ErrorActionPreference = "Stop"

$pairs = @(
    @{ Src = "$GameDir\scripts\RealManualGear.ini";       Dst = "$PSScriptRoot\config\RealManualGear.ini" },
    @{ Src = "$GameDir\ScriptHookVDotNet.ini";            Dst = "$PSScriptRoot\config\ScriptHookVDotNet.ini" },
    @{ Src = "$GameDir\scripts\ManualGear\GearShift.wav"; Dst = "$PSScriptRoot\assets\GearShift.wav" }
)

foreach ($p in $pairs) {
    if (Test-Path $p.Src) {
        Copy-Item -Path $p.Src -Destination $p.Dst -Force
        Write-Host "Synced: $($p.Src) -> $($p.Dst)"
    }
}

Write-Host "Done. Run 'git diff' to inspect your tuned parameters before committing."
