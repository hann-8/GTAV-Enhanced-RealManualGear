# RealManualGear Development History & Provenance

## Branch Separation
- **`main`**: Dedicated solely to **`RealManualGear`** (C# source, tuning INI, shift audio, build/sync scripts).
- **`sound`**: Preserves `SoundSwap`, Gen9 vehicle/sound bindings, `rpf7_tool.py`, Menyoo/game configs, preview gallery, and earlier setup session archives (`GTA V BBA Mod Resources` [`e4ff6f83`] & `Mercedes Exhaust Sound Solution` [`4c3686b0` / `f85cbbd7`]).

## Version History

### v1.0 (Initial Prototype)
- Basic SHVDN3 manual gear lock via `HighGear`, gamepad `A`/`X` bindings, Neutral revving, Reverse remap, rev-match blip, and basic MT-only HUD.

### v2.0 (Gamepad Overhaul & Core Driving Feel)
- Added progressive gamepad throttle curve & throttle-to-RPM cruise equilibrium.
- Added low-RPM calm / high-RPM powerband torque curve + downshift kickdown surge + softened over-rev engine braking.
- Replaced harsh 11–14 Hz square/sine redline oscillation with clean `Soft` / slow `Pulse` rev-limiter.
- Added auto-downshift to 1st gear upon coming to a stop (`< 4 km/h`) with `N`/`R` and standstill upshift guards.
- Added `N → 1` high-RPM Launch Control (`LC`) with traction-hooked launch boost.
- Made the `AT`/`MT` Speedometer/Tachometer HUD always visible regardless of mode.

### v2.1 (Low-Gear & Full RT Travel Calibration)
- Switched RT-to-RPM cruise mapping from concave (`t^0.88`, peaking red at 3/4 trigger) to convex full-travel (`0.21 + 0.74 * t^1.35`, active through 96% RT).
- Added `LowGearTorqueDamping` to calm 1st/2nd gear sensitivity at light/mid throttle while preserving full WOT, downshift, and Launch Control power.

### v2.2 (Virtual Gear-Ratio Bridge & High-Drag Adaptation)
- Solved GTA V's native C++ `CTransmission` downshift clutch-cutout bug (power dying below ~80 km/h in 3rd gear) via ratio-corrected virtual gear bridging + upshift hysteresis.
- Added per-car `InitialDragCoefficient` reading & adaptive high-drag coasting/cruise compensation (e.g., GT-R50 `drag=11.43` vs M3 G80 `drag=0.985`).
- Increased deceleration RPM tracking responsiveness for tight speed/tachometer sync.

### v2.3 (Realistic RPM Dynamics, Flywheel Physics & Speed/RPM-Aware Throttle)
- Replaced Neutral `Lerp` with a nonlinear crankshaft flywheel model (~0.5s progressive rev-up accelerating into powerband, ~1.5s asymmetric coast-down: crisp vacuum drop at high RPM tapering into soft ECU idle catch).
- Added speed- and RPM-aware throttle demand (`v^2` aero load shift + zero-cut above equilibrium across all gears) so lightly touching RT at high speed + high RPM naturally decelerates instead of continuing to climb.
- Added unified nonlinear in-gear pumping engine braking (`gearRatio * RPM^2 * intakeVacuum`) across all cars for natural off-throttle deceleration.
- Added smooth 0.17s ease-out flywheel RPM drop on upshifts and subtle driveline elasticity / unload dip.

### v2.4 (Forza-Style Nonlinear Gamepad Steering)
- Added `[Steering]` module active in both `AT` and `MT` on gamepad (cars & quadbikes; keyboard, motorcycles, pause, and mid-air untouched).
- Implemented nonlinear power curve (`SteeringCurveExponent=2.0`) + center anti-jitter deadzone (`0.05`), speed-sensitive steering lock (`100%` < 40 km/h -> `38%` at 200+ km/h), drift counter-steer lock relaxation, and asymmetric turn-in vs return/counter-steer smoothing.

### v2.5 (Exhaust Backfire Pops & Bone-Aligned Exhaust Flames)
- Added `ENABLE_VEHICLE_EXHAUST_POPS` + 3-frame (~50ms) native shift/ignition-cut window on high-speed downshifts & high-RPM upshifts to wake each sound pack's recorded backfire audio.
- Added automatic multi-exhaust bone caching (`exhaust`..`exhaust_8`) with synchronized native `core` / `veh_backfire` exhaust flames and follow-up overrun pops on high-speed downshifts and abrupt high-RPM throttle lift-off.

### v2.6 (Pure Native Shift-Cycle & Overrun Exhaust Backfire Preservation)
- Removed manual particle spawning in favor of 100% authentic GTA V native backfire sound, flame size, and trigger timing.
- Added a clean native shift passthrough window (`_nativeShiftTimer`) that sets `HighGear` & `NextGear` without instantly teleporting `CurrentGear` or locking `Clutch = 1.0`, allowing GTA's own `CTransmission` and `audVehicleAudioEntity` to execute real shift backfire bangs and flames.
- Preserved `EngineTorqueMultiplier = 1.0` and native `CurrentRPM` during off-throttle coasting in matched gears so native overrun pops trigger just like vanilla Automatic mode.

### v2.7 (True AT-Parity Native RPM & Delayed HighGear Downshift Trigger)
- Fixed the exact two root causes preventing GTA V's native exhaust pops/flames in MT mode:
  1. Removed the artificial `0.955` RPM ceiling and per-frame `CurrentRPM` overwrite in matched gears so native `CurrentRPM` freely reaches `0.98–1.00` and drops natively on shifts & lift-off (zero 44ms buzzing, 100% native backfire audio/flame timing).
  2. Held `HighGear` at the previous gear for 3 ticks during downshifts while setting `NextGear = _selectedGear` & `Clutch = 0` so `HighGear` never silently clamps `CurrentGear` before `CTransmission::ChangeGear()` fires native exhaust backfires.
