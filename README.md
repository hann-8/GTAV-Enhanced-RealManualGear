# GTAV-Enhanced-ModKit

Custom scripts, Gen9 modding toolchain, vehicle/sound configurations, and reproducible workflows for **Grand Theft Auto V Enhanced Edition (Gen9 / Epic)** on PC.

## Repository Structure

```text
GTAV-Enhanced-ModKit/
├── mods/
│   └── RealManualGear/                 # Custom SHVDN3 manual transmission & HUD script (C#)
│       ├── RealManualGear.cs           # Source code
│       ├── RealManualGear.ini          # Runtime hot-reloadable configuration
│       └── build.ps1                   # One-command compile & deploy script
├── tools/
│   ├── rpf7_tool.py                    # Lossless RPF7 OPEN packer, Gen9 RSC7 gate, sound binder & auditor
│   └── session_archive/                # Historical automation & diagnostic scripts from setup sessions
│       ├── session1_bba_mod_resources/
│       └── session2_exhaust_and_manual_gear/
├── configs/                            # Versioned snapshots of game configs (dlclist, gameconfig, Menyoo, ASI INIs)
├── skill/
│   └── gtav-enhanced-car-modding/      # Packaged runbook skill (SKILL.md + rpf7_tool.py)
└── docs/
    ├── SESSION_PROVENANCE.md           # Origin & evolution timeline across Antigravity sessions
    ├── recommended_cars_gallery.md     # Curated 16-car Gen9 showcase gallery
    └── car_previews/                   # Preview images for the gallery
```

## Key Components

### 1. `RealManualGear` (`mods/RealManualGear/`)
A custom **ScriptHookVDotNet Enhanced (SHVDN3)** C# script providing manual transmission, rev-matching, RPM/gear HUD, and controller-friendly handling tailored for GTA V Enhanced.

Build & deploy:
```powershell
.\mods\RealManualGear\build.ps1 -DeployConfig
```
Then press `Insert` inside GTA V to hot-reload `RealManualGear.dll` & `RealManualGear.ini`.

### 2. `rpf7_tool.py` (`tools/rpf7_tool.py`)
A standalone Python utility that enforces all GTA V Enhanced (Gen9) compatibility gates:
- **Gen9 RSC7 verification**: Ensures `.yft` v171 / `.ytd` v5 and blocks Gen8 legacy assets (`.yft` 162 / `.ytd` 13) that crash Story Mode (`0xc0000005`).
- **Lossless RPF7 OPEN repacking**: Avoids 24-bit `compressed_size` truncation bugs on nested `.rpf` archives > 16 MB.
- **Audio binding & ModKit ID safety**: Patches `<audioNameHash>`, remaps colliding/out-of-range ModKit IDs (`< 1024`), and validates every `content.xml` file path.
- **Full environment audit**:
  ```powershell
  python .\tools\rpf7_tool.py audit-all
  ```

### 3. Config Snapshots (`configs/`)
Tracks working Enhanced-safe configs:
- `dlclist.xml` & mildly patched Enhanced `gameconfig.xml` (preserving RT BVH pools)
- `AddedVehicleModels.xml` (Menyoo favorites with verified `joaat` hashes)
- `RageOpenV.ini`, `HeapAdjuster.ini`, `PackfileLimitAdjusterEnhanced.ini`, `args.txt`, `commandline.txt`

## Provenance

See [docs/SESSION_PROVENANCE.md](./docs/SESSION_PROVENANCE.md) for the complete lineage from the original Antigravity sessions (`GTA V BBA Mod Resources` → `Mercedes Exhaust Sound Solution` → `RealManualGear v2` optimization).
