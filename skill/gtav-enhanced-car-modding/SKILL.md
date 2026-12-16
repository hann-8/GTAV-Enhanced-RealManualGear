---
name: gtav-enhanced-car-modding
description: >-
  Install, audit, bind realistic engine sounds, and troubleshoot Add-On vehicle
  mods on the user's PC Grand Theft Auto V Enhanced Edition (Gen9 / Epic). Use
  whenever the user asks to add new cars or car packs, bind or swap engine sound
  mods, update Menyoo favorites, or diagnose GTA V Enhanced startup/Story Mode
  crashes or infinite loading screens.
---

# GTA V Enhanced (Gen9) Add-On Car & Engine Sound Modding Runbook

This skill encodes the verified architecture, hard compatibility gates, and
automated tooling for the user's GTA V Enhanced setup so new cars and sound
packs install cleanly on the first try without startup crashes or infinite
loading screens.

## 1. Local Environment Reference

- **Game Root**: `D:\GATVEnhanced\GTAVEnhanced` (`GTA5_Enhanced.exe`, Epic)
- **Local Saves**: `C:\Users\yutha\Documents\Rockstar Games\GTAV Enhanced\Profiles\13D6500B`
- **Original Backup**: `C:\Users\yutha\Documents\Rockstar Games\GTA V_SaveBackup_20261213`
- **Active Toolchain (do not break)**:
  - **ASI Loader**: `xinput1_4.dll` (Ultimate ASI Loader x64). Never put `dinput8.dll` in Enhanced; `GTA5_Enhanced.exe` natively imports `xinput1_4.dll`.
  - **Script Runtime**: `ScriptHookV.dll` + `args.txt` (`-nobattleye -noBE`) + `commandline.txt` (`-uilanguage chinesesimp`).
  - **Mod Loader**: `RageOpenV.asi` (`RageOpenV.ini` with all log flags `false` for normal play).
  - **Limit Adjusters**: `PackfileLimitAdjusterEnhanced.asi` (`PACKFILEARRAY_SIZE = 26640`) + `HeapAdjuster.asi` (`HEAP_SIZE = 2048`).
  - **Trainer**: `Menyoo.asi` (v2.4.4+, Chinese UI `menyooStuff\Language\chinese.json`). Keep `vehicle_spawner_enable_previews = false` and `ShowModelPreviews = false` in `menyooStuff\menyooConfig.ini` to avoid DX12 preview crashes in Enhanced.
- **Mod File Placement**:
  - `newmods\common\data\dlclist.xml` — DLC registration list (built on vanilla Enhanced `dlclist.xml`).
  - `newmods\common\data\gameconfig.xml` — Mildly patched vanilla Enhanced `gameconfig.xml` (`MaxExtraVehicleModelInfos = 2000`, preserves Enhanced RT BVH pools `ModelBvhDataStore` & `ModelBvhDictionaryStore`).
  - `mods\update\x64\dlcpacks\<pack>\dlc.rpf` — All custom car & sound RPF archives.

## 2. Installed Engine Sound Hashes (`<audioNameHash>`)

These 15 Add-On sound packs are already installed and registered; bind new cars
directly to any matching hash:

| `<audioNameHash>` | DLC Folder | Real Engine Profile |
|---|---|---|
| `aq70bmws58` | `aq70bmws58` | BMW S58 3.0T Inline-6 (M2/M3/M4) |
| `s63b44` | `s63b44` | BMW S63 4.4T Twin-Turbo V8 (M5/M8/X6M/Alpina XB7) |
| `aq67merm177` | `aq67merm177` | Mercedes-AMG M177 4.0T V8 (E63/C63/CLE53/SL63 — Aquaphobic, stable) |
| `aq98amgm279` | `aq98amgm279` | Mercedes-AMG M275/M279 6.0T V12 (Maybach S/GLS/Cullinan — Aquaphobic, stable) |
| `aq62merm156` | `aq62merm156` | Mercedes-AMG M156 6.2L NA V8 (CLS63/C63) |
| `audiea855` | `audi5cylpack` | Audi 2.5T Inline-5 (RS3; pack also has `audi7a`, `audiwx`) |
| `ea825` | `ea825` | Audi EA825 4.0T V8 (RS4/RS6/RS7) |
| `aq68lam52v10` | `aq68lam52v10` | Audi R8 / Huracan 5.2L NA V10 |
| `aq91hellcatv8` | `aq91hellcatv8` | Dodge SRT Hellcat 6.2L Supercharged V8 (Hellcat/Durango SRT/CT5-V Blackwing) |
| `aq10nisvr38dett` | `aq10nisvr38dett` | Nissan GT-R VR38DETT 3.8T Twin-Turbo V6 (GT-R / GT-R50) |
| `ta007toy2ur` | `ta007toy2ur` | Lexus F/500 Toyota 2UR-GSE 5.0L NA V8 (LC 500 / LC300) |
| `aq02coyotef150` | `aq02coyotef150` | Ford 5.0L Coyote V8 (Mustang Dark Horse / F-150) |
| `aston59v12` | `aston59v12` | Aston Martin 5.9L NA V12 (DBS GT Zagato / Vantage V12) |
| `ea888` | `ea888` | VW Golf GTI EA888 2.0T DSG Inline-4 (Polo GTI / BMW 330i) |
| `st37lfa` | `st37lfa` | Lexus LFA 4.8L 1LR-GUE V10 (available for Menyoo swap / future Gen9 LFA) |

## 3. Non-Negotiable Compatibility Gates (Hard Lessons)

Every new car mod **must** pass all 7 rules before being enabled:

1. **Gen9 Binary Gate (Mandatory)**: Nested `vehicles.rpf` must contain Gen9 RSC7 resources (`.yft` version **171**, `.ytd` version **5**). Reject any Gen8 legacy car (`.yft` **162** / `.ytd` **13**) even if its download page claims "Enhanced" — Gen8 assets cause `0xc0000005` when entering Story Mode.
2. **Never Use `rage-cli create` to Repack RPFs**: `rage-cli create` writes uncompressed sizes into the 24-bit `compressed_size` field, silently truncating any nested `.rpf` larger than 16 MB. Always use [rpf7_tool.py](./scripts/rpf7_tool.py) to rebuild clean uncompressed RPF7 OPEN archives (`compressed_size = 0`, full 32-bit `uncompressed_size`, 2048-byte aligned).
3. **Never Place `.rpf` Files Under `newmods\dlcpacks\`**: `RageOpenV`'s custom `fiDeviceLocal::SafeRead` crashes on Enhanced RPF reads. Always place `.rpf` packs in `mods\update\x64\dlcpacks\<name>\dlc.rpf`; keep only loose XML files (`dlclist.xml`, `gameconfig.xml`) in `newmods\common\data\`.
4. **ModKit ID Safety**: In `carcols.meta`, every `<id value="..."/>` must be `< 1024`, unique across all installed cars, and never overwrite `0_default_modkit`. If out-of-range or colliding, remap both `carcols.meta` and `carvariations.meta` to a free ID in `850..990`.
5. **Zero Missing `content.xml` References**: Every `<filename>` declared in `content.xml` must actually exist inside `dlc.rpf` (dangling `vehiclelayouts.meta`, `clip_sets.xml`, or missing `carcols.meta` causes an infinite Story Mode loading screen).
6. **Enhanced `gameconfig.xml` Discipline**: Never drop a Legacy F7YO gameconfig over Enhanced (it drops `ModelBvhDataStore`/`ModelBvhDictionaryStore` and inflates `FragmentStore` to 1.18M, overflowing a 2048 MB heap on boot). If the game updates, re-extract vanilla `common/data/gameconfig.xml` from `update\update.rpf` and apply only mild bumps (`MaxExtraVehicleModelInfos >= 2000`, +20-50% on vehicle/audio pools).
7. **Sync Menyoo Favorites**: Add every new active car to `menyooStuff\AddedVehicleModels.xml` with its exact Jenkins `joaat` hash, and remove any disabled/uninstalled cars so zero `(Invalid)` entries remain.
8. **Prefer Aquaphobic Engine Sound Packs**: Avoid mixing TheAdmiester packs that share duplicate `<order value="01270021" />` (e.g., `ta176m177` + `ta178amgb`), which silently mute bound vehicles on Enhanced. Aquaphobic packs (`aq70bmws58`, `s63b44`, `aq67merm177`, `aq98amgm279`, `aq62merm156`, `ea825`, `aq68lam52v10`) are proven stable.

## 4. Standard Workflow to Add New Cars

1. **Source**: Search `https://www.gta5-mods.com/vehicles/tags/enhanced` (prefer archives with an explicit `Enhanced` subfolder). Download & extract with `7z.exe`.
2. **Gate Check**: Run the bundled inspection script on the candidate `dlc.rpf`:
   ```powershell
   python "C:\Users\yutha\.gemini\config\skills\gtav-enhanced-car-modding\scripts\rpf7_tool.py" check "<path\to\dlc.rpf>"
   ```
   Confirm `GEN9 OK` (`('.yft', 171)` present and no `162`/`13`), zero missing `content.xml` files, and safe ModKit IDs.
3. **Patch Sound & Install Losslessly**:
   ```powershell
   python "C:\Users\yutha\.gemini\config\skills\gtav-enhanced-car-modding\scripts\rpf7_tool.py" install "<path\to\src\dlc.rpf>" "<dlc_name>" "<audioNameHash>"
   ```
   This extracts the outer `dlc.rpf`, patches `<audioNameHash>` in `vehicles.meta`, auto-remaps any ModKit ID `>= 1024`, packs into `mods\update\x64\dlcpacks\<dlc_name>\dlc.rpf` using standard uncompressed RPF7 OPEN, and verifies nested `.rpf` SHA256 hashes.
4. **Register & Sync**:
   - Add `<Item>dlcpacks:/<dlc_name>/</Item>` before `</Paths>` in `D:\GATVEnhanced\GTAVEnhanced\newmods\common\data\dlclist.xml`.
   - Compute `joaat` hash via `rpf7_tool.py joaat <modelName>` and add `<VehModel .../>` to `D:\GATVEnhanced\GTAVEnhanced\menyooStuff\AddedVehicleModels.xml`.
5. **Final Full Audit**:
   ```powershell
   python "C:\Users\yutha\.gemini\config\skills\gtav-enhanced-car-modding\scripts\rpf7_tool.py" audit-all
   ```
   Confirm 100% pass with zero Gen8 assets, zero missing files, and zero ModKit conflicts before telling the user to launch the game.

## 5. Fast Troubleshooting Cheat Sheet

- **Immediate startup crash (`0xc0000005`) during intro logos**: Check `HeapAdjuster.log`, `PackfileLimitAdjusterEnhanced.log`, and `ScriptHookV.log`; if all pass, check `gameconfig.xml` pool over-allocation or enable `RageOpenV.ini` logging temporarily (`device=true, info=true, mods=true, rpf=true`).
- **Infinite black loading screen on "Entering Story Mode"**: Run `rpf7_tool.py audit-all` to catch missing `content.xml` file references or dangling `VEHICLE_LAYOUTS_FILE`.
- **Crash right after clicking Story Mode**: Check `<MaxExtraVehicleModelInfos>` in `gameconfig.xml` (`>= 2000`) and run `rpf7_tool.py audit-all` to confirm zero Gen8 (`.yft 162` / `.ytd 13`) vehicles slipped in.
- **`Menyoo.asi` exception when opening Vehicle Spawner / Favorites**: Verify `vehicle_spawner_enable_previews = false` and `ShowModelPreviews = false` in `menyooConfig.ini`, and remove any `(Invalid)` entries from `AddedVehicleModels.xml`.
- **After an official GTA V Enhanced patch**: Update `ScriptHookV.dll`, `PackfileLimitAdjusterEnhanced.asi`, and re-extract vanilla `dlclist.xml` + `gameconfig.xml` from the new `update\update.rpf` before re-appending custom entries.
