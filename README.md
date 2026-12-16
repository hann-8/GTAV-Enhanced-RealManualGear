# GTA V Enhanced — SoundSwap & Gen9 Car/Sound Modding (`sound` branch)

This branch holds all **engine sound mods, `SoundSwap` live audio switcher, Gen9 car/sound bindings, RPF7 tooling, and game configs** — kept cleanly separated from the main [`RealManualGear`](../../tree/main) manual transmission script on `main`.

## Structure

```text
sound branch/
├── mods/
│   └── SoundSwap/                      # Live in-game engine sound switcher (F9 / Shift+F9)
│       ├── SoundSwap.cs
│       └── build.ps1
├── tools/
│   ├── rpf7_tool.py                    # Lossless RPF7 OPEN packer, Gen9 RSC7 gate, sound binder & auditor
│   └── session_archive/                # Historical setup & diagnostic scripts
├── configs/                            # Tuned game configs (dlclist, gameconfig, Menyoo, ASI INIs)
├── scripts/
│   ├── sync_from_game.ps1              # Pull latest game configs into this branch
│   └── deploy_to_game.ps1              # Compile SoundSwap.dll & optionally deploy configs
├── skill/
│   └── gtav-enhanced-car-modding/      # Packaged Gen9 car/sound modding runbook skill
└── docs/
    ├── INSTALLED_ROSTER.md             # Complete table of 29 sound-bound Gen9 cars & 15 sound packs
    ├── recommended_cars_gallery.md     # 16-car Gen9 showcase gallery
    ├── car_previews/                   # Gallery preview images
    └── SESSION_PROVENANCE.md           # Session origin & evolution timeline
```

## Quick Commands

- Compile & deploy `SoundSwap.dll`:
  ```powershell
  .\mods\SoundSwap\build.ps1
  ```
- Audit all installed Gen9 DLCs & XML configs:
  ```powershell
  python .\tools\rpf7_tool.py audit-all
  ```
- Pull latest game configs back into this branch:
  ```powershell
  .\scripts\sync_from_game.ps1
  ```

> Looking for the custom Manual Transmission mod (**`RealManualGear`**)? Switch to the **`main`** branch.
