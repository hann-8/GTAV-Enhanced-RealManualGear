# Session Provenance & Evolution Timeline

This repository consolidates all original scripts, tooling, configurations, and documentation produced across our GTA V Enhanced modding sessions.

## Session 1 — `GTA V BBA Mod Resources`
- **Session ID**: `e4ff6f83-93f3-43b4-85a3-377deb081622`
- **Goals & Outcomes**:
  - Established a crash-free **GTA V Enhanced (Gen9 / Epic)** modding toolchain (`xinput1_4.dll` Ultimate ASI Loader, `ScriptHookV`, `RageOpenV`, `PackfileLimitAdjusterEnhanced`, `HeapAdjuster`, `Menyoo`).
  - Diagnosed and resolved Gen9-specific fatal pitfalls:
    1. Gen8 RSC7 binary crashes (`.yft 162` / `.ytd 13` vs Gen9 `.yft 171` / `.ytd 5`).
    2. `rage-cli create` 24-bit `compressed_size` truncation bug on nested `.rpf` archives > 16 MB.
    3. `RageOpenV` crash when placing `.rpf` files inside `newmods\dlcpacks\` instead of `mods\update\x64\dlcpacks\`.
    4. ModKit ID `>= 1024` / collision issues and dangling `content.xml` references causing infinite Story Mode loading.
    5. Enhanced `gameconfig.xml` RT BVH pool preservation (`ModelBvhDataStore` & `ModelBvhDictionaryStore`).
  - Built and installed the initial Gen9 BBA Add-On car roster + Menyoo favorites.
- **Archived scripts**: [`tools/session_archive/session1_bba_mod_resources/`](../tools/session_archive/session1_bba_mod_resources/)

## Session 2 — `Mercedes Exhaust Sound Solution`
- **Session ID**: `4c3686b0-a00c-4bb8-8c04-912e0217dbc6`
- **Goals & Outcomes**:
  - Audited and fixed silent Mercedes exhaust mods (identified conflicting `<order>` tags across certain packs and standardized on verified Aquaphobic / stable sound packs — 15 real engine sound profiles installed).
  - Curated and installed Batch 2 Gen9 vehicles with matched real engine sounds and built the 16-car preview gallery ([`docs/recommended_cars_gallery.md`](./recommended_cars_gallery.md)).
  - Extracted and packaged the reusable **`gtav-enhanced-car-modding`** skill ([`skill/gtav-enhanced-car-modding/`](../skill/gtav-enhanced-car-modding/)) and lossless `rpf7_tool.py` ([`tools/rpf7_tool.py`](../tools/rpf7_tool.py)).
  - Built the initial version (**v1**) of the custom SHVDN3 manual transmission mod [`mods/RealManualGear/RealManualGear.cs`](../mods/RealManualGear/RealManualGear.cs) with gamepad shifting (`A`/`X`), rev-matching, and RPM HUD.
- **Archived scripts**: [`tools/session_archive/session2_exhaust_and_manual_gear/`](../tools/session_archive/session2_exhaust_and_manual_gear/)

## Session 3 — `GTA V 手动挡手柄操控优化` (Current)
- **Session ID**: `cffd131d-e706-47d6-a3bc-4d1811d8ee1d`
- **Goals**:
  - Consolidated all GTA V Enhanced modding artifacts into this dedicated public GitHub repository (`GTAV-Enhanced-ModKit`) with strict commit + push discipline on every change.
  - Designing and implementing **`RealManualGear v2`**:
    1. Gamepad progressive throttle curve + throttle-to-RPM cruise equilibrium.
    2. True low-RPM-calm / high-RPM-explosive powerband + downshift surge + softened over-rev engine braking.
    3. Smooth soft rev-limiter (removing harsh 11–14 Hz square/sine buzzing) & eliminating low-speed redline snapping.
    4. Auto-downshift to 1st gear upon coming to a stop (with N/R and deliberate-upshift guards).
    5. Neutral-to-1st high-RPM Launch Control with real traction-hooked acceleration boost.
    6. Always-on Speedometer/Tachometer HUD across both Automatic (`AT`) and Manual (`MT`) modes.
