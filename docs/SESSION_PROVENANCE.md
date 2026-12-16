# Session Provenance & Evolution Timeline

This repository (**`GTAV-Enhanced-ManualGear-Sounds`**) consolidates all custom C# mods, tuned configurations, Gen9 RPF7 tooling, and documentation produced across our GTA V Enhanced modding sessions.

## Session 1 — `GTA V BBA Mod Resources`
- **Session ID**: `e4ff6f83-93f3-43b4-85a3-377deb081622`
- **Goals & Outcomes**:
  - Established a crash-free **GTA V Enhanced (Gen9 / Epic)** modding toolchain (`xinput1_4.dll` Ultimate ASI Loader, `ScriptHookV`, `RageOpenV`, `PackfileLimitAdjusterEnhanced`, `HeapAdjuster`, `Menyoo`).
  - Diagnosed and resolved Gen9-specific fatal pitfalls (Gen8 RSC7 `.yft 162`/`.ytd 13` crashes, `rage-cli` 24-bit `compressed_size` >16MB truncation, `RageOpenV` `newmods\dlcpacks` crash, ModKit ID `>= 1024` / collisions, dangling `content.xml` paths, and Enhanced `gameconfig.xml` RT BVH pool preservation).
  - Installed the initial Gen9 BBA Add-On car roster + Menyoo favorites.
- **Archived scripts**: [`tools/session_archive/session1_bba_mod_resources/`](../tools/session_archive/session1_bba_mod_resources/)

## Session 2 — `Mercedes Exhaust Sound Solution` (+ `SoundSwap` sub-session `f85cbbd7`)
- **Session IDs**: `4c3686b0-a00c-4bb8-8c04-912e0217dbc6` & `f85cbbd7-f954-43c1-8d20-6659d4e37c52`
- **Goals & Outcomes**:
  - Audited and fixed silent Mercedes exhaust mods and standardized on 15 stable Add-On engine sound packs ([`docs/INSTALLED_ROSTER.md`](./INSTALLED_ROSTER.md)).
  - Installed Batch 2 Gen9 vehicles with matched real engine sounds and built the 16-car preview gallery ([`docs/recommended_cars_gallery.md`](./recommended_cars_gallery.md)).
  - Built [`mods/SoundSwap/SoundSwap.cs`](../mods/SoundSwap/SoundSwap.cs) (`F9` / `Shift+F9` live engine sound switcher + `asea` auto-LFA V10).
  - Built **v1** of [`mods/RealManualGear/RealManualGear.cs`](../mods/RealManualGear/RealManualGear.cs) (custom SHVDN3 manual transmission with gamepad `A`/`X` shifting, rev-matching, and HUD).
  - Packaged the reusable `gtav-enhanced-car-modding` skill ([`skill/gtav-enhanced-car-modding/`](../skill/gtav-enhanced-car-modding/)) and lossless [`tools/rpf7_tool.py`](../tools/rpf7_tool.py).
- **Archived scripts**: [`tools/session_archive/session2_exhaust_and_manual_gear/`](../tools/session_archive/session2_exhaust_and_manual_gear/)

## Session 3 — `GTA V 手动挡手柄操控优化` (Current)
- **Session ID**: `cffd131d-e706-47d6-a3bc-4d1811d8ee1d`
- **Goals & Outcomes**:
  - Created and renamed this dedicated public GitHub repository **`GTAV-Enhanced-ManualGear-Sounds`** containing all custom mods, tuned game configs (`RealManualGear.ini`, `menyooConfig.ini`, `ScriptHookVDotNet.ini`, `AddedVehicleModels.xml`, `dlclist.xml`, `gameconfig.xml`), shift sound assets, and one-command sync/deploy scripts.
  - Upgraded **`RealManualGear`** to **v2**:
    1. Gamepad progressive throttle curve + natural throttle-to-RPM cruise equilibrium.
    2. Low-RPM calm / high-RPM explosive powerband + downshift kickdown surge + softened over-rev engine braking.
    3. Smooth soft rev-limiter (removing harsh 11–14 Hz buzzing) & speed-anchored RPM.
    4. Auto-downshift to 1st gear upon stopping (`< 4 km/h`), protecting `N`/`R` and standstill upshifts.
    5. Neutral-to-1st high-RPM Launch Control with real traction-hooked acceleration boost.
    6. Always-on Speedometer/Tachometer HUD across both Automatic (`AT`) and Manual (`MT`) modes.
