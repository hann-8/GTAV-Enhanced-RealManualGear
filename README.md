# GTAV-Enhanced-ManualGear-Sounds

Custom **Manual Transmission (`RealManualGear`)**, **Live Engine Sound Swapper (`SoundSwap`)**, tuned **GTA V Enhanced (Gen9)** vehicle/sound configs, and **RPF7 Gen9 verification tooling**.

## What's Inside

```text
GTAV-Enhanced-ManualGear-Sounds/
├── mods/
│   ├── RealManualGear/                 # Custom SHVDN3 Manual Transmission + Always-On AT/MT HUD (v2)
│   │   ├── RealManualGear.cs           # C# source code
│   │   ├── RealManualGear.ini          # Tuned gamepad/physics/HUD config (Insert to hot-reload)
│   │   ├── build.ps1                   # Compile & deploy DLL + INI + GearShift.wav
│   │   └── assets/GearShift.wav        # Shift click sound effect
│   └── SoundSwap/                      # Live in-game engine sound switcher (F9 / Shift+F9)
│       ├── SoundSwap.cs                # C# source code (12 real sounds + Asea auto-LFA V10)
│       └── build.ps1                   # Compile & deploy SoundSwap.dll
├── configs/                            # All tuned & customized game/mod configs
│   ├── menyooConfig.ini                # Custom Menyoo settings (Chinese UI, DX12 previews off, etc.)
│   ├── AddedVehicleModels.xml          # Menyoo favorite vehicles with verified joaat hashes
│   ├── ScriptHookVDotNet.ini           # SHVDN Enhanced hotkeys (Insert reload / F4 console)
│   ├── dlclist.xml                     # Registered Gen9 cars & engine sound DLCs
│   ├── gameconfig.xml                  # Enhanced-safe patched gameconfig (preserves RT BVH pools)
│   ├── RageOpenV.ini / HeapAdjuster.ini / PackfileLimitAdjusterEnhanced.ini
│   └── args.txt / commandline.txt
├── scripts/
│   ├── sync_from_game.ps1              # Pull latest tweaked configs from GTA V Enhanced -> repo
│   └── deploy_to_game.ps1              # Build both C# mods & deploy configs/assets -> GTA V Enhanced
├── tools/
│   ├── rpf7_tool.py                    # Lossless RPF7 OPEN packer, Gen9 RSC7 gate, sound binder & auditor
│   └── session_archive/                # Historical scripts from setup sessions
├── skill/
│   └── gtav-enhanced-car-modding/      # Packaged Gen9 car/sound modding runbook skill
└── docs/
    ├── INSTALLED_ROSTER.md             # Full manifest of all 29 custom sound-bound cars & 15 sound packs
    ├── SESSION_PROVENANCE.md           # Origin & evolution timeline across Antigravity sessions
    ├── recommended_cars_gallery.md     # 16-car Gen9 showcase gallery
    └── car_previews/                   # Preview images
```

## Highlights

### 1. `RealManualGear v2` (`mods/RealManualGear/`)
Custom SHVDN3 manual transmission built specifically for **gamepad + GTA V Enhanced**:
- **Gamepad Progressive Throttle & Cruise Equilibrium**: Non-linear RT curve (`ThrottleCurveExponent`) + throttle-to-RPM equilibrium (`CruiseEquilibriumStrength`) so light trigger pressure holds steady cruise RPM/speed instead of endlessly creeping to redline.
- **Powerband Downshift Acceleration**: Calm low/mid-RPM baseline (`LowRpmTorqueScale`) paired with a strong 62%~90% RPM sweet-spot surge (`HighRpmPowerMultiplier` + `DownshiftSurgeStrength`) for instant overtaking acceleration on downshift, plus softened over-rev engine braking.
- **Smooth Soft Rev-Limiter**: Eliminates harsh high-frequency buzzing at redline (`RedlineMode=Soft` default, optional slow `Pulse`) and anchors RPM cleanly to wheel speed.
- **Auto-Downshift to 1st on Stop**: Coming to a stop (`< 4 km/h`) from gear 2+ automatically drops back to 1st (protects `N`, `R`, and deliberate standstill upshifts).
- **N → 1 Launch Control**: Revving high in Neutral and shifting into 1st triggers traction-hooked launch boost (`LC` HUD badge), accelerating noticeably faster than an idle 0-RPM launch.
- **Always-On AT / MT HUD**: Compact speedometer/gear/RPM HUD stays visible in both Automatic (`AT`, zero physics intervention) and Manual (`MT`, toggle with `F10`) modes.

### 2. `SoundSwap` (`mods/SoundSwap/`)
Lightweight SHVDN3 live engine sound switcher using native `FORCE_USE_AUDIO_GAME_OBJECT`:
- **`F9`**: Cycle through 12 installed real engine sound packs on any vehicle in real time (LFA V10, R8 V10, LC 500 V8, Hellcat V8, GT-R V6, Aston V12, Maybach V12, AMG M177 V8, BMW S63/S58, Audi EA825/RS3 I5).
- **`Shift + F9`**: Jump straight to **Lexus LFA 4.8L V10 (`st37lfa`)**.
- Auto-applies `st37lfa` when entering the vanilla `asea` sedan.

### 3. Quick Sync & Deploy Workflow
- Pull your latest in-game INI / Menyoo / config tweaks into this repo:
  ```powershell
  .\scripts\sync_from_game.ps1
  ```
- Rebuild & deploy both C# mods + assets to `D:\GATVEnhanced\GTAVEnhanced`:
  ```powershell
  .\scripts\deploy_to_game.ps1
  ```
  (Pass `-DeployGameConfigs` to also restore all XML/INI configs in `configs/`.)
- Audit all installed Gen9 DLCs & XML configs:
  ```powershell
  python .\tools\rpf7_tool.py audit-all
  ```

## Provenance

See [docs/SESSION_PROVENANCE.md](./docs/SESSION_PROVENANCE.md) and [docs/INSTALLED_ROSTER.md](./docs/INSTALLED_ROSTER.md).
