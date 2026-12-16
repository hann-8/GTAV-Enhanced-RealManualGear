# RealManualGear — Realistic Manual Transmission for GTA V Enhanced

A custom **ScriptHookVDotNet Enhanced (SHVDN3)** manual transmission script engineered for realistic driving dynamics and responsive **gamepad + keyboard** control in **Grand Theft Auto V Enhanced Edition (Gen9)**.

> **Branch note**: `main` is dedicated exclusively to **`RealManualGear`**. Engine sound mods (`SoundSwap`), Gen9 car/sound bindings, `rpf7_tool.py`, and game config snapshots live separately on the [`sound`](../../tree/sound) branch.

## Project Structure

```text
├── src/
│   └── RealManualGear.cs         # Core SHVDN3 C# manual transmission, gamepad steering & backfire FX (v2.5)
├── config/
│   ├── RealManualGear.ini        # Hot-reloadable physics, controls, and HUD tuning
│   └── ScriptHookVDotNet.ini     # SHVDN Enhanced reload & console hotkeys
├── assets/
│   └── GearShift.wav             # Tactile gear shift sound effect
├── build.ps1                     # Compile & deploy RealManualGear.dll + INI + WAV
├── sync_config.ps1               # Pull tuned RealManualGear.ini back from game folder
└── docs/
    └── SESSION_PROVENANCE.md     # Version history & design notes
```

## Core Features (v2.5)

- **Authentic Exhaust Backfire Pops & Multi-Pipe Flames** (`[Backfire]`):
  - Enables native `ENABLE_VEHICLE_EXHAUST_POPS` and introduces a brief 3-frame (~50ms) shift/ignition-cut pulse (`CurrentGear != NextGear`, `Clutch=0`, `Throttle=0`) on high-speed downshifts (`>= 60%` target ratio) and high-RPM hard upshifts (`>= 78%` RPM) so each vehicle's own engine sound pack fires its real recorded backfire/pop audio.
  - Caches all vehicle exhaust bones (`exhaust` through `exhaust_8`) and spawns synchronized native `veh_backfire` flames plus 1–2 crisp overrun crackle pops on aggressive high-speed downshifts and abrupt high-RPM lift-off (completely quiet during low-RPM daily driving).

- **Forza-Style Nonlinear Gamepad Steering** (active in both `AT` and `MT`, gamepad-only, zero interference on keyboard/motorcycles/mid-air):
  - Nonlinear power curve (`SteeringCurveExponent=2.0`) + anti-jitter center deadzone (`SteeringDeadzone=0.05`) for effortless micro-adjustments while retaining 100% full lock at outer throw.
  - Speed-sensitive max lock (`100%` below 40 km/h easing to `HighSpeedSteerFactor=0.38` at 200+ km/h) with automatic drift counter-steer lock relaxation.
  - Asymmetric rate smoothing (`SteeringSmoothness=1.0`): calm anti-twitch turn-in with snappy return-to-center and counter-steer.

- **Realistic Flywheel & In-Gear RPM Dynamics**:
  - **Neutral flywheel physics**: Nonlinear free-revving (~0.5s full-throttle rev-up building momentum into mid/high RPM; ~1.5s asymmetric coast-down — crisp vacuum drop at high RPM tapering into soft ECU idle catch).
  - **Speed-, gear-, and RPM-aware throttle demand**: Accounts for $v^2$ aero load and intake pumping choke across all gears, so light throttle at high speed + high RPM naturally decelerates instead of creeping faster.
  - **Nonlinear pumping engine braking**: Unified `gearRatio * RPM^2 * intakeVacuum` off-throttle deceleration + smooth 0.17s ease-out upshift RPM drop and driveline elasticity.

- **Virtual Gear-Ratio Bridge (Zero Clutch-Cutout Power Loss)**: Prevents GTA V's native `CTransmission` from repeatedly disengaging the clutch when speed drops below a gear's built-in downshift point (e.g., `< 80 km/h` in 3rd gear on high-speed cars). Uses exact `selectedRatio / actualRatio` torque bridging with clean upshift hysteresis so every gear retains smooth, continuous power across its entire RPM range.
- **Per-Car Aero Drag Adaptation**: Reads each vehicle's real `InitialDragCoefficient` at entry to compensate excessive aero-drag coasting on modded cars (e.g. GT-R50 `drag=11.4` vs M3 G80 `drag=0.985`) without touching braking or over-rev engine braking.
- **Gamepad Full-Travel Progressive Throttle & Cruise Equilibrium**:
  - Convex RT-to-RPM equilibrium curve (`0.21 + 0.74 * t^1.35`) in low gears gives smooth modulation all the way from 5% to 96% trigger travel (50% RT ≈ 40% RPM bar, 75% RT ≈ 68% golden powerband, floor RT = full redline).
  - Dedicated 1st/2nd gear light-throttle damping (`LowGearTorqueDamping`) that automatically releases at heavy throttle, downshift overtaking, or Launch Control.
- **Powerband Downshift Acceleration**: Calm low/mid-RPM baseline paired with a strong 62%–90% RPM sweet spot (`HighRpmPowerMultiplier`) and a brief kickdown surge (`DownshiftSurgeStrength`) so downshifting delivers an unmistakable surge of acceleration.
- **Smooth Soft Rev-Limiter**: Eliminates harsh high-frequency redline buzzing (`RedlineMode=Soft` steady hold at ~95% RPM, or optional slow ~4.5 Hz `Pulse`) and keeps RPM tightly synced to actual speed.
- **N → 1 Launch Control (`LC`)**: Revving high in Neutral and snapping into 1st triggers traction-hooked launch acceleration (`LaunchBoostStrength`) and smooth clutch-bite RPM transition.
- **Auto-Downshift to 1st on Stop**: Coming to a stop (`< 4 km/h`) from gear 2+ automatically resets to 1st while protecting `N`, `R`, and deliberate standstill upshifts.
- **Always-On AT / MT HUD**: Compact speedometer, gear, and RPM bar remains visible in both Automatic (`AT`, zero physics interference) and Manual (`MT`) modes.

## Controls

| Action | Gamepad (Default) | Keyboard (Default) |
|---|---|---|
| Toggle Manual (`MT`) / Auto (`AT`) | — | `F10` |
| Shift Up | `A` / `×` (ID `105`) | `Shift` |
| Shift Down | `X` / `□` (ID `99`) | `Ctrl` |
| Hot-Reload Script & INI | — | `F4` → `Reload()` (or configured SHVDN reload key) |

## Build & Deploy

Requires `.NET Framework 4.x` (`csc.exe`) and **ScriptHookVDotNet Enhanced (SHVDN3)** installed in your GTA V Enhanced folder.

```powershell
# Compile RealManualGear.dll and deploy INI + GearShift.wav
.\build.ps1 -DeployConfig
```

To pull your latest in-game INI tweaks back into this repo before committing:
```powershell
.\sync_config.ps1
```
