using System;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Media;
using System.Windows.Forms;
using GTA;
using GTA.Math;
using GTA.Native;
using GTA.UI;
using Control = GTA.Control;
using Font = GTA.UI.Font;

namespace RealManualGear
{
    public class Main : Script
    {
        // =====================================================================
        // Settings (loaded from scripts\RealManualGear.ini, Insert to reload)
        // =====================================================================
        private bool _enabled = false;
        private bool _useMph = false;
        private bool _showHud = true;
        private bool _playShiftSound = true;
        private bool _autoDownshiftToFirstOnStop = true;
        private float _hudX = 1110f;
        private float _hudY = 585f;

        // Physics tuning knobs (v2.3)
        private float _throttleCurveExponent = 1.95f;     // Gamepad RT progressive curve
        private float _cruiseEquilibriumStrength = 1.0f;  // Natural throttle-to-RPM+speed equilibrium
        private float _cruiseRpmCurveExponent = 1.35f;    // Convex RT->targetRPM curve in low gears (3/4 RT ≈ 68% bar)
        private float _lowGearTorqueDamping = 0.72f;      // Calms 1st/2nd gear light/mid throttle sensitivity
        private float _lowRpmTorqueScale = 0.56f;         // Calm mid/low RPM baseline
        private float _highRpmPowerMultiplier = 1.35f;    // High-RPM powerband punch (downshift acceleration)
        private float _downshiftSurgeStrength = 1.0f;     // Brief kickdown surge upon downshifting into powerband
        private float _launchBoostStrength = 1.0f;        // Neutral -> 1st high-RPM Launch Control strength
        private float _engineBrakingStrength = 1.0f;      // Over-rev engine braking scale
        private float _coastEngineBraking = 1.0f;         // Realistic nonlinear in-gear off/light-throttle pumping engine braking
        private float _flywheelResponsiveness = 1.0f;     // Neutral flywheel lightness (1.0 = sporty ~0.5s up / ~1.5s down)
        private float _luggingStrength = 1.0f;            // High-gear low-speed lugging scale
        private float _highDragCoastAssist = 1.0f;        // Normalizes excessive mod aero-drag (e.g. GT-R50 drag=11.4)
        private bool _pulseRedlineMode = false;           // false = Soft steady limiter (default), true = Slow 4.5Hz pulse

        // Gamepad Steering Tuning (v2.4 — Forza-style nonlinear + speed-sensitive + asymmetric damping)
        // Works in BOTH Automatic (AT) and Manual (MT) modes on gamepad only (0% interference on keyboard)
        private bool _enableGamepadSteering = true;
        private float _steeringDeadzone = 0.05f;          // Small anti-jitter center deadzone (Hall-effect friendly)
        private float _steeringCurveExponent = 2.0f;      // Nonlinear power curve (20% stick ≈ 4% lock, 100% stick = 100% lock)
        private float _highSpeedSteerFactor = 0.38f;      // Effective max wheel lock at 200+ km/h (100% lock below 40 km/h)
        private float _steeringSmoothness = 1.0f;         // Anti-twitch turn-in smoothing (fast return & counter-steer)

        // Exhaust Backfire, Flames & Auto-Upgrade Suite (v3.0)
        // Auto-equips Turbo + max Engine/Transmission (zero exterior visual change) so mod cars using
        // 0_default_modkit unlock EXHAUST_POPS_UPGRADED & DUMP_VALVE_UPGRADED, and pairs multi-pipe
        // native veh_backfire flames with punchy spatial 3D gunshot bangs on manual shifts, lift-off & LC!
        private bool _enableNativeExhaustPops = true;
        private bool _autoEquipExhaustUpgrades = true;
        private bool _enableExaggeratedBackfire = true;
        private bool _backfireBangAudio = true;
        private float _backfireFlameScale = 1.6f;
        private float _backfireFrequency = 1.2f;

        // Controls
        private Keys _shiftUpKey = Keys.ShiftKey;
        private Keys _shiftDownKey = Keys.ControlKey;
        private Keys _toggleKey = Keys.F10;
        private int _shiftUpButton = 105;   // Xbox A / PS Cross
        private int _shiftDownButton = 99;  // Xbox X / PS Square

        // Exact GTA V CTransmission gear ratios (index 1..N)
        private static readonly float[][] GtaGearRatios = new float[][]
        {
            new float[] { 0f, 3.33f, 1.85f, 1.25f, 0.90f },                                     // 4-speed
            new float[] { 0f, 3.33f, 1.95f, 1.39f, 1.09f, 0.90f },                              // 5-speed
            new float[] { 0f, 3.33f, 1.95f, 1.39f, 1.09f, 0.95f, 0.85f },                       // 6-speed
            new float[] { 0f, 3.33f, 1.95f, 1.39f, 1.09f, 0.95f, 0.85f, 0.78f },                // 7-speed
            new float[] { 0f, 3.33f, 1.95f, 1.39f, 1.09f, 0.95f, 0.85f, 0.78f, 0.72f },         // 8-speed
        };

        // =====================================================================
        // Runtime state
        // =====================================================================
        private Vehicle _lastVeh = null;
        private int _origHighGear = 6;
        private int _selectedGear = 1;      // -1 = R, 0 = N, 1..N = Forward gears
        private int _maxGears = 6;
        private float _flatMaxVel = 45f;    // m/s
        private float _carDragCoeff = 3.0f; // Normalized handling.meta fInitialDragCoeff (e.g. 1.0 low drag, 11.4 GT-R50)
        private float _carLaunchScale = 1.0f;// Per-car launch grip/power scale from InitialDriveForce & AWD DriveBiasFront
        private float _carMaxSteerDeg = 38f;// Per-car max steering lock in degrees (from HandlingData.SteeringLock radians)
        private float _smoothedSteerNorm = 0f;
        private float _virtualRpm = 0.22f;

        // Shift transitions & driveline elasticity state
        private float _blipTimer = 0f;
        private float _blipTargetRpm = 0.65f;
        private float _upshiftBlendTimer = 0f;
        private float _upshiftBlendDuration = 0.17f;
        private float _upshiftStartRpm = 0.60f;
        private float _drivelineSlipOffset = 0f;
        private float _downshiftSurgeTimer = 0f;
        private float _downshiftSurgeIntensity = 0f;
        private int _upshiftLatchTicks = 0;

        // Launch Control (Neutral -> 1st clutch-dump & 1st-gear Brake+Gas Launch Control)
        private float _neutralRpmMemory = 0.20f;
        private float _neutralRpmDecayTimer = 0f;
        private float _launchBoostTimer = 0f;
        private float _launchBoostDuration = 1.65f;
        private float _launchElapsed = 0f;
        private float _launchGraceTimer = 0f;
        private float _launchBoostIntensity = 0f;
        private float _launchStartRpm = 0.72f;
        private int _launchStage = 0;               // 0 = inactive, 1 = 1st gear main launch, 2 = 2nd gear carry-over
        private bool _brakeLaunchHolding = false;   // 1st gear standstill Brake + Gas Launch Control hold
        private float _brakeLaunchPeakRpm = 0.20f;

        // Auto-downshift to 1st on stop
        private bool _hasMovedSinceLastStop = false;
        private float _stoppedTimer = 0f;
        private float _prevForwardSpeed = 0f;
        private int _lastManualStopUpshiftMs = -10000;

        // Native shift passthrough window (lets GTA CTransmission execute real shift clutch/backfire/flames)
        private float _nativeShiftTimer = 0f;
        private int _nativeShiftDelayTicks = 0;
        private int _shiftPreHighGear = 6;

        // Exaggerated Backfire Flames & Spatial Bang Engine (v3.0)
        private static readonly string[] ExhaustBoneNames = new string[]
        {
            "exhaust", "exhaust_2", "exhaust_3", "exhaust_4",
            "exhaust_5", "exhaust_6", "exhaust_7", "exhaust_8",
            "exhaust_9", "exhaust_10", "exhaust_11", "exhaust_12",
            "exhaust_13", "exhaust_14", "exhaust_15", "exhaust_16"
        };
        private readonly List<int> _exhaustBones = new List<int>();
        private readonly Random _rng = new Random();
        private bool _ptfxRequested = false;
        private int _pendingOverrunPops = 0;
        private float _overrunPopTimer = 0f;
        private float _overrunPopScale = 1.2f;
        private bool _overrunCancelOnGas = true;
        private float _prevGasInput = 0f;
        private float _gasHoldTime = 0f;
        private int _lastLiftPopMs = -10000;
        private int _lastLimiterPopMs = -10000;

        // Input debounce
        private int _lastShiftTimeMs = 0;
        private bool _wasShiftUpKeyDown = false;
        private bool _wasShiftDownKeyDown = false;
        private bool _wasToggleKeyDown = false;
        private SoundPlayer _shiftSound = null;

        private readonly string _iniPath;
        private readonly string _wavPath;

        public Main()
        {
            string scriptsDir = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "scripts");
            _iniPath = Path.Combine(scriptsDir, "RealManualGear.ini");
            _wavPath = Path.Combine(scriptsDir, "ManualGear", "GearShift.wav");

            LoadConfig();
            LoadSound();

            Tick += OnTick;
            Aborted += OnAborted;
        }

        private static bool TryParseFloat(string v, out float result)
        {
            return float.TryParse(v, NumberStyles.Float, CultureInfo.InvariantCulture, out result);
        }

        private void LoadConfig()
        {
            if (!File.Exists(_iniPath))
                return;

            try
            {
                foreach (string rawLine in File.ReadAllLines(_iniPath))
                {
                    string line = rawLine.Trim();
                    if (string.IsNullOrEmpty(line) || line.StartsWith(";") || line.StartsWith("#") || line.StartsWith("["))
                        continue;

                    int eq = line.IndexOf('=');
                    if (eq <= 0) continue;

                    string k = line.Substring(0, eq).Trim();
                    string v = line.Substring(eq + 1).Trim();

                    if (k.Equals("EnableManualTransmission", StringComparison.OrdinalIgnoreCase))
                        bool.TryParse(v, out _enabled);
                    else if (k.Equals("UseMPH", StringComparison.OrdinalIgnoreCase))
                        bool.TryParse(v, out _useMph);
                    else if (k.Equals("ShowHUD", StringComparison.OrdinalIgnoreCase))
                        bool.TryParse(v, out _showHud);
                    else if (k.Equals("PlayShiftSound", StringComparison.OrdinalIgnoreCase))
                        bool.TryParse(v, out _playShiftSound);
                    else if (k.Equals("AutoDownshiftToFirstOnStop", StringComparison.OrdinalIgnoreCase))
                        bool.TryParse(v, out _autoDownshiftToFirstOnStop);
                    else if (k.Equals("HudX", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _hudX);
                    else if (k.Equals("HudY", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _hudY);
                    else if (k.Equals("ThrottleCurveExponent", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _throttleCurveExponent);
                    else if (k.Equals("CruiseEquilibriumStrength", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _cruiseEquilibriumStrength);
                    else if (k.Equals("CruiseRpmCurveExponent", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _cruiseRpmCurveExponent);
                    else if (k.Equals("LowGearTorqueDamping", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _lowGearTorqueDamping);
                    else if (k.Equals("LowRpmTorqueScale", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _lowRpmTorqueScale);
                    else if (k.Equals("HighRpmPowerMultiplier", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _highRpmPowerMultiplier);
                    else if (k.Equals("DownshiftSurgeStrength", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _downshiftSurgeStrength);
                    else if (k.Equals("LaunchBoostStrength", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _launchBoostStrength);
                    else if (k.Equals("EngineBrakingStrength", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _engineBrakingStrength);
                    else if (k.Equals("CoastEngineBraking", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _coastEngineBraking);
                    else if (k.Equals("FlywheelResponsiveness", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _flywheelResponsiveness);
                    else if (k.Equals("LuggingStrength", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _luggingStrength);
                    else if (k.Equals("HighDragCoastAssist", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _highDragCoastAssist);
                    else if (k.Equals("RedlineMode", StringComparison.OrdinalIgnoreCase))
                        _pulseRedlineMode = v.Equals("Pulse", StringComparison.OrdinalIgnoreCase);
                    else if (k.Equals("EnableGamepadSteering", StringComparison.OrdinalIgnoreCase))
                        bool.TryParse(v, out _enableGamepadSteering);
                    else if (k.Equals("SteeringDeadzone", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _steeringDeadzone);
                    else if (k.Equals("SteeringCurveExponent", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _steeringCurveExponent);
                    else if (k.Equals("HighSpeedSteerFactor", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _highSpeedSteerFactor);
                    else if (k.Equals("SteeringSmoothness", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _steeringSmoothness);
                    else if (k.Equals("EnableNativeExhaustPops", StringComparison.OrdinalIgnoreCase))
                        bool.TryParse(v, out _enableNativeExhaustPops);
                    else if (k.Equals("AutoEquipExhaustUpgrades", StringComparison.OrdinalIgnoreCase))
                        bool.TryParse(v, out _autoEquipExhaustUpgrades);
                    else if (k.Equals("EnableExaggeratedBackfire", StringComparison.OrdinalIgnoreCase))
                        bool.TryParse(v, out _enableExaggeratedBackfire);
                    else if (k.Equals("BackfireBangAudio", StringComparison.OrdinalIgnoreCase))
                        bool.TryParse(v, out _backfireBangAudio);
                    else if (k.Equals("BackfireFlameScale", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _backfireFlameScale);
                    else if (k.Equals("BackfireFrequency", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _backfireFrequency);
                    else if (k.Equals("ShiftUpKey", StringComparison.OrdinalIgnoreCase))
                        Enum.TryParse(v, true, out _shiftUpKey);
                    else if (k.Equals("ShiftDownKey", StringComparison.OrdinalIgnoreCase))
                        Enum.TryParse(v, true, out _shiftDownKey);
                    else if (k.Equals("ToggleKey", StringComparison.OrdinalIgnoreCase))
                        Enum.TryParse(v, true, out _toggleKey);
                    else if (k.Equals("ShiftUpButton", StringComparison.OrdinalIgnoreCase))
                        int.TryParse(v, out _shiftUpButton);
                    else if (k.Equals("ShiftDownButton", StringComparison.OrdinalIgnoreCase))
                        int.TryParse(v, out _shiftDownButton);
                }

                // Sanity clamp user-tunable physics knobs
                _throttleCurveExponent = Clamp(_throttleCurveExponent, 1.0f, 3.2f);
                _cruiseEquilibriumStrength = Clamp(_cruiseEquilibriumStrength, 0.0f, 1.5f);
                _cruiseRpmCurveExponent = Clamp(_cruiseRpmCurveExponent, 0.85f, 2.2f);
                _lowGearTorqueDamping = Clamp(_lowGearTorqueDamping, 0.40f, 1.0f);
                _lowRpmTorqueScale = Clamp(_lowRpmTorqueScale, 0.30f, 1.0f);
                _highRpmPowerMultiplier = Clamp(_highRpmPowerMultiplier, 1.0f, 2.0f);
                _downshiftSurgeStrength = Clamp(_downshiftSurgeStrength, 0.0f, 2.0f);
                _launchBoostStrength = Clamp(_launchBoostStrength, 0.0f, 2.5f);
                _engineBrakingStrength = Clamp(_engineBrakingStrength, 0.0f, 2.0f);
                _coastEngineBraking = Clamp(_coastEngineBraking, 0.0f, 2.0f);
                _flywheelResponsiveness = Clamp(_flywheelResponsiveness, 0.5f, 1.8f);
                _luggingStrength = Clamp(_luggingStrength, 0.0f, 1.5f);
                _highDragCoastAssist = Clamp(_highDragCoastAssist, 0.0f, 1.5f);
                _steeringDeadzone = Clamp(_steeringDeadzone, 0.0f, 0.25f);
                _steeringCurveExponent = Clamp(_steeringCurveExponent, 1.0f, 3.2f);
                _highSpeedSteerFactor = Clamp(_highSpeedSteerFactor, 0.20f, 1.0f);
                _steeringSmoothness = Clamp(_steeringSmoothness, 0.0f, 2.5f);
                _backfireFlameScale = Clamp(_backfireFlameScale, 0.4f, 2.8f);
                _backfireFrequency = Clamp(_backfireFrequency, 0.4f, 2.2f);
            }
            catch { }
        }

        private void LoadSound()
        {
            try
            {
                if (_playShiftSound && File.Exists(_wavPath))
                {
                    _shiftSound = new SoundPlayer(_wavPath);
                    _shiftSound.LoadAsync();
                }
            }
            catch
            {
                _shiftSound = null;
            }
        }

        private void PlayShiftClick()
        {
            if (!_playShiftSound || _shiftSound == null) return;
            try { _shiftSound.Play(); } catch { }
        }

        private void ResetDynamicTimers()
        {
            _blipTimer = 0f;
            _upshiftBlendTimer = 0f;
            _drivelineSlipOffset = 0f;
            _smoothedSteerNorm = 0f;
            _nativeShiftTimer = 0f;
            _nativeShiftDelayTicks = 0;
            _pendingOverrunPops = 0;
            _overrunPopTimer = 0f;
            _overrunCancelOnGas = true;
            _prevGasInput = 0f;
            _gasHoldTime = 0f;
            _downshiftSurgeTimer = 0f;
            _downshiftSurgeIntensity = 0f;
            _upshiftLatchTicks = 0;
            _neutralRpmMemory = 0.20f;
            _neutralRpmDecayTimer = 0f;
            _launchBoostTimer = 0f;
            _launchElapsed = 0f;
            _launchGraceTimer = 0f;
            _launchBoostIntensity = 0f;
            _launchStage = 0;
            _brakeLaunchHolding = false;
            _brakeLaunchPeakRpm = 0.20f;
            _stoppedTimer = 0f;
            _hasMovedSinceLastStop = false;
        }

        private void TriggerLaunchJolt(float scale)
        {
            float amp = Clamp(0.32f * scale * Clamp(_launchBoostStrength, 0.4f, 1.5f), 0.08f, 0.55f);
            try { Function.Call(Hash.SHAKE_GAMEPLAY_CAM, "JOLT_SHAKE", amp); } catch { }
        }

        private void StartLaunchControl(float launchRpm, Vehicle veh)
        {
            float intensity = Clamp((launchRpm - 0.34f) / 0.44f, 0.30f, 1.0f);
            _launchStage = 1;
            _launchBoostDuration = 1.65f;
            _launchBoostTimer = _launchBoostDuration;
            _launchElapsed = 0f;
            _launchGraceTimer = 0.14f;
            _launchBoostIntensity = intensity;
            _launchStartRpm = Clamp(launchRpm, 0.58f, 0.95f);
            _brakeLaunchHolding = false;
            _brakeLaunchPeakRpm = 0.20f;
            TriggerLaunchJolt(intensity);

            if (_enableExaggeratedBackfire && veh != null && veh.Exists())
            {
                TriggerBackfirePop(veh, Lerp(1.25f, 1.85f, intensity) * _backfireFlameScale, false, true);
            }
        }

        private void RestoreVehicle(Vehicle veh)
        {
            if (veh != null && veh.Exists())
            {
                veh.EngineTorqueMultiplier = 1.0f;
                if (_origHighGear >= 1 && _origHighGear <= 10)
                {
                    try { veh.HighGear = _origHighGear; } catch { }
                }
            }
        }

        private void OnAborted(object sender, EventArgs e)
        {
            RestoreVehicle(_lastVeh);
        }

        private bool IsSupportedVehicle(Vehicle veh)
        {
            if (veh == null || !veh.Exists()) return false;
            Model m = veh.Model;
            if (m.IsBicycle || m.IsBoat || m.IsHelicopter || m.IsPlane || m.IsTrain || m.IsBlimp)
                return false;
            return m.IsCar || m.IsBike || m.IsQuadBike;
        }

        private float GetGearRatio(int gear, int maxGears)
        {
            int idx = ClampInt(maxGears, 4, 8) - 4;
            float[] table = GtaGearRatios[idx];
            int g = ClampInt(gear, 1, table.Length - 1);
            return table[g];
        }

        // Raw un-boosted GTA native gear ceiling (used for hysteresis gear bridging)
        private float GetRawNativeGearTopSpeed(int gear, int maxGears, float flatMaxVel)
        {
            if (gear <= 0) return 14f;
            return flatMaxVel / GetGearRatio(gear, maxGears);
        }

        // Calibrated GTA V gear top speed (m/s).
        // Applies the ~1.12x real CTransmission headroom to gears 1..(N-1) so low/mid gears
        // are not artificially choked 15~20% before their true physical redline.
        private float GetGearTopSpeed(int gear, int maxGears, float flatMaxVel)
        {
            if (gear <= 0) return 15f;
            if (gear >= maxGears) return (flatMaxVel / GetGearRatio(maxGears, maxGears)) * 1.22f;
            return (flatMaxVel / GetGearRatio(gear, maxGears)) * 1.12f;
        }

        private int GuessGearForSpeed(float forwardSpeed, int maxGears, float flatMaxVel)
        {
            if (forwardSpeed < -0.8f) return -1;
            if (forwardSpeed < 2.2f) return 1;
            for (int g = 1; g <= maxGears; g++)
            {
                if (forwardSpeed <= GetGearTopSpeed(g, maxGears, flatMaxVel) * 0.82f)
                    return g;
            }
            return maxGears;
        }

        private static int ClampInt(int val, int min, int max)
        {
            if (val < min) return min;
            if (val > max) return max;
            return val;
        }

        private static float Clamp(float val, float min, float max)
        {
            if (val < min) return min;
            if (val > max) return max;
            return val;
        }

        private static float Lerp(float a, float b, float t)
        {
            t = Clamp(t, 0f, 1f);
            return a + (b - a) * t;
        }

        private static float SmoothStep(float edge0, float edge1, float x)
        {
            if (Math.Abs(edge1 - edge0) < 0.0001f) return x >= edge1 ? 1f : 0f;
            float t = Clamp((x - edge0) / (edge1 - edge0), 0f, 1f);
            return t * t * (3f - 2f * t);
        }

        // Smooth redline RPM helper: completely eliminates harsh 11~14 Hz square-wave buzzing.
        private float ComputeRedlineRpm(int nowMs, float baseCeiling)
        {
            if (_pulseRedlineMode)
            {
                // Warm, slow ~4.5 Hz rhythmic pulse (never pins harsh 1.00 screech)
                float wave = 0.5f + 0.5f * (float)Math.Sin(nowMs * 0.028);
                return Lerp(baseCeiling - 0.048f, baseCeiling + 0.006f, wave);
            }
            // Soft steady limiter: calm, clean, ear-friendly high-RPM hold
            return baseCeiling;
        }

        // Powerband torque multiplier: calm in mid/low RPM for easy cruise & wide contrast,
        // strong surge in 62%~90% high-RPM sweet spot for thrilling downshift overtaking.
        private float ComputePowerbandMultiplier(int gear, float speedRatio, out bool isLugging, out bool isPowerband)
        {
            isLugging = false;
            isPowerband = false;

            // 1. Heavy lugging (tall gear at very low speed)
            if (gear >= 3 && speedRatio < 0.28f)
            {
                isLugging = true;
                float lowFrac = Clamp(speedRatio / 0.28f, 0f, 1f);
                float baseMin = Clamp(0.42f - (gear - 3) * 0.08f, 0.18f, 0.42f);
                float effectiveMin = Lerp(1.0f, baseMin, _luggingStrength);
                return Lerp(effectiveMin, _lowRpmTorqueScale, lowFrac);
            }

            // 2. Normal low/mid cruising -> high-RPM powerband ramp
            float mult;
            if (speedRatio < 0.55f)
            {
                float frac = SmoothStep(0.24f, 0.55f, speedRatio);
                float midCap = Lerp(_lowRpmTorqueScale, 0.80f, 0.70f);
                mult = Lerp(_lowRpmTorqueScale, midCap, frac);

                // Dedicated smooth launch floor for 1st/2nd gear (kept calm so light RT doesn't immediately skyrocket RPM)
                if (gear == 1)
                {
                    float g1Floor = Lerp(0.50f, 0.72f, Clamp(speedRatio / 0.55f, 0f, 1f));
                    mult = Math.Max(mult, g1Floor);
                }
                else if (gear == 2 && speedRatio < 0.38f)
                {
                    mult = Math.Max(mult, 0.54f);
                }
            }
            else if (speedRatio <= 0.92f)
            {
                // High-RPM Powerband Sweet Spot (62%~90% RPM): big acceleration reward for downshifting!
                float midCap = Lerp(_lowRpmTorqueScale, 0.80f, 0.70f);
                float rise = SmoothStep(0.55f, 0.74f, speedRatio);
                mult = Lerp(midCap, _highRpmPowerMultiplier, rise);
                if (speedRatio >= 0.60f)
                    isPowerband = true;
            }
            else if (gear < _maxGears)
            {
                // Pre-redline taper (0.92 -> 1.00) & soft over-rev cushion (1.00 -> 1.08)
                if (speedRatio <= 1.00f)
                {
                    float t = SmoothStep(0.92f, 1.00f, speedRatio);
                    mult = Lerp(_highRpmPowerMultiplier, 0.52f, t);
                    isPowerband = (speedRatio <= 0.95f);
                }
                else
                {
                    float t = SmoothStep(1.00f, 1.08f, speedRatio);
                    mult = Lerp(0.52f, 0.0f, t);
                }
            }
            else
            {
                // Top gear: sustain strong high-speed pull cleanly
                mult = _highRpmPowerMultiplier;
                isPowerband = true;
            }

            return Clamp(mult, 0.0f, 2.2f);
        }

        private void HandleToggleKey()
        {
            bool down = Game.IsKeyPressed(_toggleKey);
            if (down && !_wasToggleKeyDown)
            {
                _enabled = !_enabled;
                if (!_enabled)
                {
                    RestoreVehicle(_lastVeh);
                    ResetDynamicTimers();
                    Notification.PostTicker("~y~手动挡已关闭~s~ (已切换至自动挡 AT，按 " + _toggleKey + " 开启)", false);
                }
                else
                {
                    ResetDynamicTimers();
                    if (_lastVeh != null && _lastVeh.Exists())
                    {
                        float fwd = Vector3.Dot(_lastVeh.Velocity, _lastVeh.ForwardVector);
                        _selectedGear = GuessGearForSpeed(fwd, _maxGears, _flatMaxVel);
                        _virtualRpm = Clamp(_lastVeh.CurrentRPM, 0.20f, 0.94f);
                        _hasMovedSinceLastStop = Math.Abs(fwd) > 2.2f;
                    }
                    Notification.PostTicker("~g~手动挡已开启 (MT)~s~ (手柄 A升 / X降，按 " + _toggleKey + " 关闭)", false);
                }
            }
            _wasToggleKeyDown = down;
        }

        private void OnTick(object sender, EventArgs e)
        {
            HandleToggleKey();

            Ped player = Game.Player.Character;
            if (player == null || !player.Exists())
                return;

            Vehicle veh = player.CurrentVehicle;
            if (!IsSupportedVehicle(veh) || veh.Driver != player)
            {
                if (_lastVeh != null)
                {
                    RestoreVehicle(_lastVeh);
                    _lastVeh = null;
                    ResetDynamicTimers();
                }
                return;
            }

            float forwardSpeed = Vector3.Dot(veh.Velocity, veh.ForwardVector);

            // Detect vehicle change
            if (_lastVeh == null || _lastVeh.Handle != veh.Handle)
            {
                RestoreVehicle(_lastVeh);
                _lastVeh = veh;
                ResetDynamicTimers();

                int initGears = veh.HandlingData.InitialDriveGears;
                int curHigh = veh.HighGear;
                _origHighGear = ClampInt(curHigh > 0 ? curHigh : (initGears > 0 ? initGears : 6), 4, 8);
                _maxGears = _origHighGear;

                float flatV = veh.HandlingData.InitialDriveMaxFlatVelocity;
                float est = Function.Call<float>(Hash.GET_VEHICLE_ESTIMATED_MAX_SPEED, veh);
                if (flatV > 100f) flatV = flatV / 3.6f;
                if (flatV < 25f) flatV = est * 0.85f;

                float topRatio = GetGearRatio(_maxGears, _maxGears);
                float estFlat = est * topRatio;
                _flatMaxVel = Clamp(Math.Max(flatV * 1.02f, estFlat), 32f, 98f);

                // Read per-car aero drag (GTA stores fInitialDragCoeff scaled by 1e-4 in CHandlingData)
                float rawDrag = veh.HandlingData.InitialDragCoefficient;
                _carDragCoeff = (rawDrag > 0f && rawDrag < 0.05f) ? (rawDrag * 10000f) : rawDrag;
                _carDragCoeff = Clamp(_carDragCoeff, 0.5f, 25f);

                // Read per-car drive force & AWD bias so Launch Control scales faithfully with each car's real performance class
                float rawDriveForce = veh.HandlingData.InitialDriveForce;
                float driveBiasFront = veh.HandlingData.DriveBiasFront;
                bool isAwd = (driveBiasFront > 0.05f && driveBiasFront < 0.95f);
                float awdGripFactor = isAwd ? 1.12f : 0.92f;
                _carLaunchScale = Clamp((rawDriveForce / 0.34f) * awdGripFactor, 0.55f, 1.35f);

                // Read per-car max wheel steering lock (HandlingData.SteeringLock is in radians in SHVDN3)
                float rawLock = veh.HandlingData.SteeringLock;
                _carMaxSteerDeg = (rawLock > 0f && rawLock <= 2.2f) ? (rawLock * 57.29578f) : rawLock;
                _carMaxSteerDeg = Clamp(_carMaxSteerDeg, 26f, 46f);
                _smoothedSteerNorm = 0f;

                // Auto-equip performance upgrades (Turbo + max Engine/Transmission, zero visual change)
                // so 0_default_modkit mod cars unlock EXHAUST_POPS_UPGRADED & DUMP_VALVE_UPGRADED!
                EnsureExhaustPerformanceUpgrades(veh);
                CacheExhaustBones(veh);
                if (_enableNativeExhaustPops)
                {
                    try { Function.Call(Hash.ENABLE_VEHICLE_EXHAUST_POPS, veh, true); } catch { }
                }
                if (_enableExaggeratedBackfire)
                {
                    RequestBackfirePtfx();
                }

                _selectedGear = GuessGearForSpeed(forwardSpeed, _maxGears, _flatMaxVel);
                _virtualRpm = Clamp(veh.CurrentRPM, 0.20f, 0.94f);
                _prevForwardSpeed = forwardSpeed;
                _hasMovedSinceLastStop = Math.Abs(forwardSpeed) > 2.2f;
            }

            float dt = Clamp(Game.LastFrameTime, 0.001f, 0.05f);
            bool usingGamepad = (Game.LastInputMethod == InputMethod.GamePad);

            // Apply Forza-style nonlinear, speed-sensitive gamepad steering in BOTH AT & MT modes!
            // (Zero interference on keyboard, motorcycles, pause menu, or mid-air stunt rolls)
            ApplyGamepadSteering(veh, forwardSpeed, dt, usingGamepad);

            // =================================================================
            // Automatic Mode (AT): zero gearbox/throttle interference + always-on HUD
            // =================================================================
            if (!_enabled)
            {
                _prevForwardSpeed = forwardSpeed;
                if (_showHud)
                {
                    int nativeGear = veh.CurrentGear;
                    string autoGearStr;
                    if (forwardSpeed < -0.45f)
                        autoGearStr = "R";
                    else if (nativeGear <= 0)
                        autoGearStr = (Math.Abs(forwardSpeed) < 0.45f) ? "D" : "1";
                    else
                        autoGearStr = nativeGear.ToString();

                    float autoRpm = Clamp(veh.CurrentRPM, 0.18f, 1.0f);
                    DrawHud(Math.Abs(forwardSpeed), autoGearStr, autoRpm, false, autoRpm >= 0.93f, false, false, false, false);
                }
                return;
            }

            // =================================================================
            // Manual Mode (MT)
            // =================================================================
            int nowMs = Game.GameTime;

            // Decay short neutral-RPM memory (helps trigger Launch Control even if RT dips slightly on shift)
            if (_neutralRpmDecayTimer > 0f)
            {
                _neutralRpmDecayTimer -= dt;
                if (_neutralRpmDecayTimer <= 0f)
                    _neutralRpmMemory = 0.20f;
            }

            // Disable conflicting controller actions while driving in manual mode
            if (usingGamepad)
            {
                Game.DisableControlThisFrame((Control)_shiftUpButton);
                Game.DisableControlThisFrame((Control)_shiftDownButton);

                if (_shiftUpButton == 105 || _shiftDownButton == 105)
                    Game.DisableControlThisFrame(Control.VehicleDuck);
                if (_shiftUpButton == 99 || _shiftDownButton == 99)
                {
                    Game.DisableControlThisFrame(Control.VehicleSelectNextWeapon);
                    Game.DisableControlThisFrame(Control.VehicleSelectPrevWeapon);
                }
                if (_shiftUpButton == 80 || _shiftDownButton == 80)
                    Game.DisableControlThisFrame(Control.VehicleCinCam);
            }

            // Read Shift Up / Shift Down inputs
            bool kbUpDown = Game.IsKeyPressed(_shiftUpKey);
            bool kbDnDown = Game.IsKeyPressed(_shiftDownKey);
            bool kbUpPressed = kbUpDown && !_wasShiftUpKeyDown;
            bool kbDnPressed = kbDnDown && !_wasShiftDownKeyDown;
            _wasShiftUpKeyDown = kbUpDown;
            _wasShiftDownKeyDown = kbDnDown;

            bool padUpPressed = usingGamepad && Game.IsControlJustPressed((Control)_shiftUpButton);
            bool padDnPressed = usingGamepad && Game.IsControlJustPressed((Control)_shiftDownButton);

            bool canShift = (nowMs - _lastShiftTimeMs) >= 65;

            if (canShift && (kbUpPressed || padUpPressed))
            {
                if (_selectedGear < _maxGears)
                {
                    int prev = _selectedGear;
                    _selectedGear++;
                    _lastShiftTimeMs = nowMs;
                    _blipTimer = 0f;
                    _downshiftSurgeTimer = 0f;
                    _upshiftLatchTicks = 4;
                    PlayShiftClick();

                    // Smooth flywheel clutch-drop transition on forward upshifts (no instant cliff drop)
                    if (prev >= 1 && forwardSpeed > 3.0f)
                    {
                        _upshiftStartRpm = _virtualRpm;
                        _upshiftBlendDuration = 0.17f;
                        _upshiftBlendTimer = _upshiftBlendDuration;

                        float prevTop = GetGearTopSpeed(prev, _maxGears, _flatMaxVel);
                        float prevRatio = forwardSpeed / Math.Max(1f, prevTop);
                        float shiftRpm = Math.Max(_virtualRpm, Clamp(0.20f + 0.75f * prevRatio, 0.20f, 1.0f));
                        float shiftGas = Game.GetControlValueNormalized(Control.VehicleAccelerate);

                        // Open native shift window with brief 2-tick clutch cut so GTA's CTransmission & sound pack
                        // execute a genuine upshift cycle (firing upgraded exhaust pops + turbo dump valve!)
                        float prevNativeTop = GetRawNativeGearTopSpeed(prev, _maxGears, _flatMaxVel);
                        if (_enableNativeExhaustPops && forwardSpeed >= prevNativeTop * 0.55f)
                        {
                            _nativeShiftTimer = 0.24f;
                            _nativeShiftDelayTicks = 2;
                            _shiftPreHighGear = _selectedGear;
                            _upshiftBlendTimer = 0f; // Let native RPM transition run untouched!
                            veh.HighGear = _selectedGear;
                            veh.NextGear = _selectedGear;
                            veh.Clutch = 0.0f;
                        }

                        // Dramatic vanilla-style upshift flame + spatial bang (easy & frequent in MT!)
                        float upRpmThresh = Clamp(0.66f - (_backfireFrequency - 1.0f) * 0.10f, 0.50f, 0.76f);
                        if (_enableExaggeratedBackfire && shiftRpm >= upRpmThresh && shiftGas >= 0.22f)
                        {
                            float frac = SmoothStep(upRpmThresh, 0.94f, shiftRpm);
                            float scale = Lerp(1.15f, 1.78f, frac) * _backfireFlameScale;
                            TriggerBackfirePop(veh, scale, false, true);

                            // Near-redline upshift: snappy double-pop!
                            if (shiftRpm >= 0.80f && _rng.NextDouble() < Clamp(0.55f * _backfireFrequency, 0.25f, 0.92f))
                            {
                                QueueOverrunBursts(1, scale * 0.82f, 0.085f, false);
                            }
                        }
                    }
                    else
                    {
                        _upshiftBlendTimer = 0f;
                    }

                    // Guard deliberate standstill upshift (e.g. 1 -> 2 at 0 km/h) against auto-reset
                    if (prev >= 1 && Math.Abs(forwardSpeed) < 1.5f)
                    {
                        _lastManualStopUpshiftMs = nowMs;
                        _hasMovedSinceLastStop = false;
                    }

                    // N -> 1 Launch Control check (high-RPM clutch dump!)
                    if (prev == 0 && _selectedGear == 1 && forwardSpeed < 4.5f && _launchBoostStrength > 0.01f)
                    {
                        float launchRpm = Math.Max(_virtualRpm, _neutralRpmMemory);
                        if (launchRpm >= 0.44f)
                        {
                            StartLaunchControl(launchRpm, veh);
                        }
                        else
                        {
                            _launchBoostTimer = 0f;
                            _launchStage = 0;
                        }
                    }
                    else if (prev == 1 && _selectedGear == 2 && _launchBoostTimer > 0f && _launchStage == 1 && forwardSpeed > 8.0f && _launchBoostStrength > 0.01f)
                    {
                        // Carry realistic flat-shift boost hold into 2nd gear (Stage 2: brief no-lag continuity, not a rocket boost)
                        _launchStage = 2;
                        _launchBoostDuration = 0.44f;
                        _launchBoostTimer = _launchBoostDuration;
                        _launchElapsed = 0f;
                        _launchGraceTimer = 0.12f;
                        _launchBoostIntensity = Clamp(_launchBoostIntensity * 0.65f, 0.25f, 0.72f);
                        TriggerLaunchJolt(0.45f * _launchBoostIntensity);
                    }
                    else
                    {
                        _launchBoostTimer = 0f;
                        _launchStage = 0;
                    }
                    _brakeLaunchHolding = false;
                    _brakeLaunchPeakRpm = 0.20f;
                }
            }
            else if (canShift && (kbDnPressed || padDnPressed))
            {
                // Safety guard: while moving > 15 km/h (4.2 m/s), stop at 1st gear
                int minAllowedGear = (forwardSpeed > 4.2f) ? 1 : -1;
                if (_selectedGear > minAllowedGear)
                {
                    int prev = _selectedGear;
                    _selectedGear--;
                    _lastShiftTimeMs = nowMs;
                    _upshiftLatchTicks = 0;
                    _upshiftBlendTimer = 0f;
                    _launchBoostTimer = 0f;
                    _launchStage = 0;
                    _brakeLaunchHolding = false;
                    _brakeLaunchPeakRpm = 0.20f;
                    PlayShiftClick();

                    if (_selectedGear >= 1 && prev > _selectedGear && forwardSpeed > 3.0f)
                    {
                        float newTop = GetGearTopSpeed(_selectedGear, _maxGears, _flatMaxVel);
                        float newRatio = forwardSpeed / newTop;
                        float targetRpm = Clamp(0.20f + 0.75f * Clamp(newRatio, 0f, 1.0f), 0.40f, 0.94f);

                        // Smooth rev-match blip (capped below 0.95 so it sounds clean & punchy)
                        _blipTargetRpm = Clamp(targetRpm + 0.08f, 0.48f, 0.95f);
                        _blipTimer = 0.13f;

                        // Downshift acceleration surge if landed cleanly inside valid powerband
                        if (newRatio >= 0.42f && newRatio <= 0.96f && _downshiftSurgeStrength > 0.01f)
                        {
                            _downshiftSurgeTimer = 0.38f;
                            _downshiftSurgeIntensity = SmoothStep(0.42f, 0.72f, newRatio);
                        }
                        else
                        {
                            _downshiftSurgeTimer = 0f;
                        }

                        // Let GTA V's OWN CTransmission execute a genuine native downshift!
                        // Crucial: hold HighGear at `prev` for 3 ticks while setting NextGear=_selectedGear & Clutch=0
                        // so HighGear does NOT silently clamp CurrentGear before CTransmission fires native backfire!
                        if (_enableNativeExhaustPops && veh.CurrentGear > _selectedGear && forwardSpeed > 5.0f)
                        {
                            _nativeShiftTimer = 0.28f;
                            _nativeShiftDelayTicks = 3;
                            _shiftPreHighGear = Math.Max(prev, veh.CurrentGear);
                            _blipTimer = 0f; // Don't overwrite native shift RPM during native downshift!
                            veh.HighGear = _shiftPreHighGear;
                            veh.NextGear = _selectedGear;
                            veh.Clutch = 0.0f;
                        }

                        // Dramatic vanilla-style downshift rev-match bang + multi-pipe flame + overrun crackle burst!
                        float dnRpmThresh = Clamp(0.50f - (_backfireFrequency - 1.0f) * 0.08f, 0.38f, 0.60f);
                        if (_enableExaggeratedBackfire && forwardSpeed > 4.0f && targetRpm >= dnRpmThresh)
                        {
                            float frac = SmoothStep(dnRpmThresh, 0.90f, targetRpm);
                            float scale = Lerp(1.10f, 1.72f, frac) * _backfireFlameScale;
                            TriggerBackfirePop(veh, scale, false, true);

                            int extraBursts = (targetRpm >= 0.78f) ? 3 : ((targetRpm >= 0.62f) ? 2 : 1);
                            extraBursts = ClampInt((int)Math.Round(extraBursts * _backfireFrequency), 1, 4);
                            QueueOverrunBursts(extraBursts, scale * 0.80f, 0.095f, true);
                        }
                    }
                }
            }

            // Auto-downshift to 1st gear when coming to a stop (forward gears >= 2 only; never touches N or R)
            if (_selectedGear >= 1)
            {
                if (Math.Abs(forwardSpeed) > 2.2f)
                {
                    _hasMovedSinceLastStop = true;
                    _stoppedTimer = 0f;
                }
                else if (_autoDownshiftToFirstOnStop && _selectedGear >= 2 && Math.Abs(forwardSpeed) < 1.1f)
                {
                    bool recentlyShiftedAtStop = (nowMs - _lastManualStopUpshiftMs) < 2000;
                    bool suddenStop = (_prevForwardSpeed > 4.5f && Math.Abs(forwardSpeed) < 1.1f);
                    if ((_hasMovedSinceLastStop || suddenStop) && !recentlyShiftedAtStop)
                    {
                        _stoppedTimer += dt;
                        if (suddenStop || _stoppedTimer >= 0.12f)
                        {
                            _selectedGear = 1;
                            _hasMovedSinceLastStop = false;
                            _stoppedTimer = 0f;
                            _upshiftLatchTicks = 0;
                            _blipTimer = 0f;
                            _downshiftSurgeTimer = 0f;
                            _launchBoostTimer = 0f;
                            _launchStage = 0;
                            _brakeLaunchHolding = false;
                            _brakeLaunchPeakRpm = 0.20f;
                            PlayShiftClick();
                        }
                    }
                }
            }

            // =================================================================
            // Apply v2 Gearbox Physics
            // =================================================================
            bool isRedline = false;
            bool isLugging = false;
            bool isPowerband = false;
            bool isLaunchActive = false;
            bool isLaunchReady = false;

            if (_selectedGear == 0)
            {
                // NEUTRAL (N): Realistic nonlinear flywheel dynamics + FULL ON-LOAD EXHAUST ROAR!
                // Keep VehicleAccelerate live (except while rolling backward) so GTA's audCarAudioEntity
                // receives real throttle load (full exhaust roar, intake growl, turbo spool & lift-off pops),
                // while cutting wheel torque via Clutch=0 + EngineTorqueMultiplier=0.0001.
                float gas;
                if (forwardSpeed < -0.15f)
                {
                    Game.DisableControlThisFrame(Control.VehicleAccelerate);
                    gas = Game.GetDisabledControlValueNormalized(Control.VehicleAccelerate);
                }
                else
                {
                    gas = Game.GetControlValueNormalized(Control.VehicleAccelerate);
                }

                float brk = Game.GetControlValueNormalized(Control.VehicleBrake);
                if (forwardSpeed < 0.35f)
                {
                    Game.DisableControlThisFrame(Control.VehicleBrake);
                    if (brk > 0.10f && forwardSpeed > -0.25f)
                    {
                        veh.Velocity = new Vector3(0f, 0f, veh.Velocity.Z);
                    }
                }
                else if (forwardSpeed < 1.0f && gas > 0.05f && brk > 0.10f)
                {
                    Game.DisableControlThisFrame(Control.VehicleBrake);
                }

                float tGas = usingGamepad ? Clamp((gas - 0.04f) / 0.96f, 0f, 1f) : gas;
                float r = Clamp(_virtualRpm, 0.20f, 0.96f);
                float rNorm = Clamp((r - 0.20f) / 0.76f, 0f, 1f);

                // Nonlinear engine free-rev torque: ramps up strongly into mid/high RPM, tapers slightly near redline
                float revPowerShape = 0.72f + 0.56f * SmoothStep(0.05f, 0.55f, rNorm) - 0.22f * SmoothStep(0.84f, 1.0f, rNorm);
                float intakeFlow = (tGas > 0.001f) ? (float)Math.Pow(tGas, 1.15f) : 0f;
                float driveAccel = 1.88f * _flywheelResponsiveness * intakeFlow * revPowerShape;

                // Nonlinear vacuum pumping + friction decel (strong at high RPM & closed throttle, soft-catch near idle)
                float closedVacuum = 1.0f - SmoothStep(0.0f, 0.55f, tGas);
                float dragBase = (0.14f + 0.52f * rNorm + 0.85f * rNorm * rNorm) * (0.35f + 0.65f * closedVacuum);
                float idleCatch = (tGas < 0.04f && r < 0.28f) ? Lerp(0.32f, 1.0f, SmoothStep(0.20f, 0.28f, r)) : 1.0f;
                float dragDecel = dragBase * idleCatch * (0.80f + 0.20f * _flywheelResponsiveness);

                float nextRpm = r + (driveAccel - dragDecel) * dt;
                if (nextRpm >= 0.945f)
                {
                    float redRpm = ComputeRedlineRpm(nowMs, 0.948f);
                    _virtualRpm = Lerp(Math.Min(nextRpm, 0.955f), redRpm, dt * 14f);
                    isRedline = true;
                }
                else
                {
                    _virtualRpm = Clamp(nextRpm, 0.20f, 0.955f);
                }

                if (_virtualRpm > _neutralRpmMemory || _neutralRpmDecayTimer <= 0.12f)
                {
                    if (_virtualRpm >= 0.42f)
                    {
                        _neutralRpmMemory = _virtualRpm;
                        _neutralRpmDecayTimer = 0.60f;
                    }
                }

                if (forwardSpeed < 4.5f && _launchBoostStrength > 0.01f && Math.Max(_virtualRpm, _neutralRpmMemory) >= 0.44f)
                {
                    isLaunchReady = true;
                }

                // Active forward gear bank (CurrentGear=1) + Clutch=0 + near-zero wheel torque:
                // plays 100% authentic on-load exhaust roar while gas is pressed, and restores torqueMult=1.0
                // when gas is lifted so native high-RPM decel exhaust crackles/pops fire!
                veh.HighGear = 1;
                veh.CurrentGear = 1;
                veh.NextGear = 1;
                veh.Clutch = 0.0f;
                veh.EngineTorqueMultiplier = (tGas > 0.03f) ? 0.0001f : 1.0f;
                try
                {
                    veh.Throttle = tGas;
                    veh.ThrottlePower = tGas;
                    float postNorm = Clamp((_virtualRpm - 0.20f) / 0.76f, 0f, 1f);
                    veh.Turbo = Clamp(tGas * (0.20f + 0.85f * postNorm) - (1.0f - tGas) * 0.25f, -0.35f, 1.0f);
                }
                catch { }
                veh.CurrentRPM = Clamp(_virtualRpm, 0.20f, 0.96f);

                if (Math.Abs(forwardSpeed) < 0.20f && Math.Abs(_prevForwardSpeed) < 0.20f && tGas > 0.02f)
                {
                    veh.Velocity = new Vector3(0f, 0f, veh.Velocity.Z);
                }
            }
            else if (_selectedGear == -1)
            {
                // REVERSE (R): RT / W drives smoothly backward, LT / S brakes
                Game.DisableControlThisFrame(Control.VehicleAccelerate);
                float gas = Game.GetDisabledControlValueNormalized(Control.VehicleAccelerate);
                float brk = Game.GetControlValueNormalized(Control.VehicleBrake);

                veh.HighGear = 1;
                veh.CurrentGear = 0;
                veh.NextGear = 0;
                veh.EngineTorqueMultiplier = 1.0f;

                if (gas > 0.05f)
                {
                    float shapedGas = usingGamepad ? (float)Math.Pow(Clamp((gas - 0.04f) / 0.96f, 0f, 1f), 1.5f) : gas;
                    Game.SetControlValueNormalized(Control.VehicleBrake, shapedGas);
                    float revSpeed = Math.Max(0f, -forwardSpeed);
                    float revRpm = Clamp(0.22f + (revSpeed / 15f) * 0.68f + shapedGas * 0.08f, 0.22f, 0.94f);
                    _virtualRpm = Lerp(_virtualRpm, revRpm, dt * 8f);
                    veh.CurrentRPM = _virtualRpm;
                }
                else if (brk > 0.05f && forwardSpeed < -0.25f)
                {
                    Game.DisableControlThisFrame(Control.VehicleBrake);
                    Game.SetControlValueNormalized(Control.VehicleAccelerate, brk);
                    _virtualRpm = Lerp(_virtualRpm, 0.22f, dt * 6f);
                }
                else
                {
                    Game.DisableControlThisFrame(Control.VehicleBrake);
                    _virtualRpm = Lerp(_virtualRpm, 0.20f, dt * 5f);
                }
            }
            else
            {
                // FORWARD GEARS (1..N)
                float rawThrottle = Game.GetControlValueNormalized(Control.VehicleAccelerate);
                float brake = Game.GetControlValueNormalized(Control.VehicleBrake);

                // 1st-gear Standstill Brake-Boost Launch Control (modern DCT style: hold LT + RT in 1st, release LT to launch!)
                bool canBrakeLaunch = (_selectedGear == 1 && _launchBoostStrength > 0.01f && Math.Abs(forwardSpeed) < 1.25f && _launchBoostTimer <= 0f);
                bool brakeHoldCondition = _brakeLaunchHolding ? (brake > 0.18f && rawThrottle > 0.18f) : (brake > 0.30f && rawThrottle > 0.18f);
                if (canBrakeLaunch && brakeHoldCondition)
                {
                    _brakeLaunchHolding = true;
                    // Disable brake control so GTA never triggers arcade standing burnout,
                    // while keeping VehicleAccelerate LIVE so audCarAudioEntity plays full on-load launch roar!
                    Game.DisableControlThisFrame(Control.VehicleBrake);
                    veh.Velocity = new Vector3(0f, 0f, veh.Velocity.Z);
                    veh.HighGear = 1;
                    veh.CurrentGear = 1;
                    veh.NextGear = 1;
                    veh.Clutch = 0.0f;
                    veh.EngineTorqueMultiplier = 0.0001f;

                    float tGas = usingGamepad ? Clamp((rawThrottle - 0.04f) / 0.96f, 0f, 1f) : rawThrottle;
                    float holdCeiling = Lerp(0.48f, 0.84f, SmoothStep(0.18f, 0.92f, tGas));
                    float rate = (_virtualRpm < holdCeiling) ? (4.6f * _flywheelResponsiveness) : 3.2f;
                    _virtualRpm = Lerp(_virtualRpm, holdCeiling, dt * rate);

                    // Subtle rhythmic 2-step launch-limiter hold once pinned at ceiling (ear-friendly ~7Hz)
                    if (tGas > 0.72f && _virtualRpm >= holdCeiling - 0.03f)
                    {
                        float lcWave = 0.5f + 0.5f * (float)Math.Sin(nowMs * 0.044);
                        _virtualRpm = Clamp(holdCeiling - 0.030f + 0.034f * lcWave, 0.45f, 0.87f);

                        // 2-step Launch Control antilag flames & crisp pops while holding at launch limiter!
                        int lcPopInterval = ClampInt((int)(230f / Math.Max(0.5f, _backfireFrequency)), 135, 360);
                        if (_enableExaggeratedBackfire && (nowMs - _lastLimiterPopMs) >= lcPopInterval)
                        {
                            _lastLimiterPopMs = nowMs;
                            TriggerBackfirePop(veh, 1.25f * _backfireFlameScale, _exhaustBones.Count > 1, true);
                        }
                    }

                    _brakeLaunchPeakRpm = Math.Max(_brakeLaunchPeakRpm, _virtualRpm);
                    if (_brakeLaunchPeakRpm >= 0.44f)
                        isLaunchReady = true;

                    try
                    {
                        veh.Throttle = tGas;
                        veh.ThrottlePower = tGas;
                        float postNorm = Clamp((_virtualRpm - 0.20f) / 0.76f, 0f, 1f);
                        veh.Turbo = Clamp(tGas * (0.25f + 0.80f * postNorm), 0f, 1.0f);
                    }
                    catch { }
                    veh.CurrentRPM = Clamp(_virtualRpm, 0.20f, 0.90f);
                    _prevForwardSpeed = forwardSpeed;

                    if (_showHud)
                    {
                        DrawHud(Math.Abs(forwardSpeed), "1", Clamp(_virtualRpm, 0.18f, 1.0f), true, false, false, false, false, isLaunchReady);
                    }
                    return;
                }
                else if (_brakeLaunchHolding)
                {
                    // Released brake while holding throttle -> FIRE LAUNCH CONTROL immediately!
                    if (brake <= 0.18f && rawThrottle >= 0.20f && _brakeLaunchPeakRpm >= 0.44f && _selectedGear == 1 && Math.Abs(forwardSpeed) < 3.5f)
                    {
                        StartLaunchControl(_brakeLaunchPeakRpm, veh);
                    }
                    else
                    {
                        _brakeLaunchHolding = false;
                        _brakeLaunchPeakRpm = 0.20f;
                    }
                }

                // Prevent accidental reversing when holding brake at a standstill
                if (forwardSpeed < 0.35f)
                {
                    Game.DisableControlThisFrame(Control.VehicleBrake);
                    if (brake > 0.1f && forwardSpeed > -0.2f && forwardSpeed < 0.35f)
                    {
                        veh.Velocity = new Vector3(0f, 0f, veh.Velocity.Z);
                    }
                }

                // Native shift passthrough window:
                // - During the first 3 ticks of a downshift (_nativeShiftDelayTicks > 0), keep HighGear at the
                //   previous gear while holding NextGear = _selectedGear & Clutch = 0 so GTA's CTransmission
                //   actually enters ChangeGear() and fires native exhaust backfire audio + flames!
                // - After those 3 ticks, lock HighGear = _selectedGear and let GTA finish the clutch cycle natively.
                int actualGear = veh.CurrentGear;
                float nativeRpm = veh.CurrentRPM;
                bool inNativeShift = false;

                if (_nativeShiftTimer > 0f)
                {
                    _nativeShiftTimer -= dt;
                    if (_nativeShiftDelayTicks > 0)
                    {
                        _nativeShiftDelayTicks--;
                        inNativeShift = true;
                        veh.HighGear = _shiftPreHighGear;
                        veh.NextGear = _selectedGear;
                        veh.Clutch = 0.0f;
                    }
                    else
                    {
                        veh.HighGear = _selectedGear;
                        if (actualGear == _selectedGear && veh.Clutch >= 0.85f)
                        {
                            _nativeShiftTimer = 0f;
                        }
                        else if (_nativeShiftTimer > 0f)
                        {
                            inNativeShift = true;
                            veh.NextGear = _selectedGear;
                        }
                    }
                }
                else
                {
                    // Lock HighGear so GTA V NEVER auto-upshifts past chosen gear
                    veh.HighGear = _selectedGear;
                }

                // =============================================================
                // Virtual Gear-Ratio Bridge (Fixes GTA V native downshift clutch-cutout!)
                // =============================================================
                float gearRatioCorrection = 1.0f;
                bool isBridgedGear = false;

                if (!inNativeShift)
                {
                    if (actualGear > _selectedGear)
                    {
                        // Safety fallback if native shift window timed out
                        veh.CurrentGear = _selectedGear;
                        veh.NextGear = _selectedGear;
                        veh.Clutch = 1.0f;
                        actualGear = _selectedGear;
                    }
                    else if (actualGear >= 1 && actualGear < _selectedGear)
                    {
                        float actNativeTop = GetRawNativeGearTopSpeed(actualGear, _maxGears, _flatMaxVel);
                        // Promote internal gear up only with clean hysteresis (well above native downshift point,
                        // well below actualGear's top speed ceiling) so there is zero hunting & zero clutch-cutout.
                        if (_upshiftLatchTicks > 0 && forwardSpeed >= actNativeTop * 0.84f)
                        {
                            _upshiftLatchTicks--;
                            veh.CurrentGear = _selectedGear;
                            veh.NextGear = _selectedGear;
                            veh.Clutch = 1.0f;
                            actualGear = _selectedGear;
                        }
                        else if (forwardSpeed >= actNativeTop * 0.88f)
                        {
                            int nextStep = actualGear + 1;
                            veh.CurrentGear = nextStep;
                            veh.NextGear = nextStep;
                            veh.Clutch = 1.0f;
                            actualGear = nextStep;
                        }
                        else
                        {
                            // Stay smoothly engaged in actualGear (ZERO clutch cutout!) and scale to _selectedGear's ratio
                            isBridgedGear = true;
                            _upshiftLatchTicks = 0;
                            float selRatio = GetGearRatio(_selectedGear, _maxGears);
                            float actRatio = GetGearRatio(actualGear, _maxGears);
                            gearRatioCorrection = Clamp(selRatio / actRatio, 0.28f, 1.0f);
                            veh.Clutch = 1.0f;
                        }
                    }
                    else
                    {
                        // Standstill / starting from gear 0
                        if (actualGear <= 0)
                        {
                            veh.CurrentGear = 1;
                            veh.NextGear = 1;
                            actualGear = 1;
                            if (_selectedGear > 1)
                            {
                                isBridgedGear = true;
                                float selRatio = GetGearRatio(_selectedGear, _maxGears);
                                float actRatio = GetGearRatio(1, _maxGears);
                                gearRatioCorrection = Clamp(selRatio / actRatio, 0.28f, 1.0f);
                            }
                        }
                        veh.Clutch = 1.0f;
                        if (_upshiftLatchTicks > 0) _upshiftLatchTicks--;
                    }
                }

                float gearTop = GetGearTopSpeed(_selectedGear, _maxGears, _flatMaxVel);
                float speedRatio = Math.Max(0f, forwardSpeed) / gearTop;
                float mechRpm = 0.20f + 0.75f * Clamp(speedRatio, 0f, 1.0f);

                // Gamepad deadzone + progressive throttle multiplier (extra progressive in 1st/2nd gear so low gears aren't twitchy!)
                float t = rawThrottle;
                float pedalFactor = 1.0f;
                float lowGearDamp = 1.0f;
                if (usingGamepad && rawThrottle > 0.001f)
                {
                    t = Clamp((rawThrottle - 0.04f) / 0.96f, 0f, 1f);
                    float gearExpBoost = (_selectedGear == 1) ? 0.40f : ((_selectedGear == 2) ? 0.20f : 0.0f);
                    float effExp = Clamp(_throttleCurveExponent + gearExpBoost, 1.0f, 3.4f);
                    if (effExp > 1.01f)
                    {
                        pedalFactor = (t <= 0.001f) ? 0.0f : (float)Math.Pow(t, effExp - 1.0f);
                    }

                    // Calm light/mid RT torque in 1st & 2nd gear; automatically releases to 1.0x when pressing deep (>85% RT)
                    if (_selectedGear == 1)
                    {
                        lowGearDamp = Lerp(_lowGearTorqueDamping, 1.0f, SmoothStep(0.55f, 0.88f, t));
                    }
                    else if (_selectedGear == 2)
                    {
                        float g2Min = Lerp(_lowGearTorqueDamping, 1.0f, 0.45f);
                        lowGearDamp = Lerp(g2Min, 1.0f, SmoothStep(0.55f, 0.85f, t));
                    }
                }

                // Case A: GENUINE OVERSPEED (> 108% gearTop in non-top gear) -> Softened over-rev + smooth limiter
                if (_selectedGear < _maxGears && speedRatio > 1.08f)
                {
                    isRedline = true;
                    _downshiftSurgeTimer = 0f;
                    _launchBoostTimer = 0f;
                    _launchStage = 0;

                    float overspeed = forwardSpeed - (gearTop * 1.06f);
                    // Let GTA V's OWN native CurrentRPM reach 0.98~1.00 cleanly (zero 44ms fake buzzing,
                    // and zero 0.955 artificial cap that used to block GTA's native exhaust backfire!)
                    if (_pulseRedlineMode && !inNativeShift)
                    {
                        float redTarget = ComputeRedlineRpm(nowMs, 0.965f);
                        _virtualRpm = Lerp(_virtualRpm, redTarget, dt * 12f);
                        veh.CurrentRPM = Clamp(_virtualRpm, 0.22f, 0.99f);
                    }
                    else
                    {
                        _virtualRpm = Lerp(_virtualRpm, Clamp(Math.Max(nativeRpm, 0.94f), 0.30f, 1.0f), dt * 18f);
                    }
                    // Keep EngineTorqueMultiplier at 1.0 during native shift or off-throttle so native backfire fires!
                    veh.EngineTorqueMultiplier = (inNativeShift || rawThrottle <= 0.05f) ? 1.0f : 0.0f;

                    if (veh.IsOnAllWheels && overspeed > 0f && _engineBrakingStrength > 0.01f)
                    {
                        float decel;
                        if (rawThrottle > 0.25f)
                        {
                            // On-throttle overspeed: very gentle speed bleed (never hits a brick wall!)
                            decel = Clamp((0.75f + overspeed * 0.09f) * _engineBrakingStrength, 0.5f, 1.8f);
                        }
                        else
                        {
                            // Off-throttle overspeed: smooth, controlled engine braking for corner entry
                            decel = Clamp((1.40f + overspeed * 0.18f) * _engineBrakingStrength, 1.1f, 4.2f);
                        }
                        float newFwd = Math.Max(gearTop * 1.04f, forwardSpeed - decel * dt);
                        veh.Velocity = veh.Velocity - (veh.ForwardVector * (forwardSpeed - newFwd));
                    }
                }
                else
                {
                    // Case B: NORMAL DRIVING, POWERBAND ACCELERATION, LAUNCH CONTROL & SOFT REDLINE CUSHION
                    float powerbandMult = ComputePowerbandMultiplier(_selectedGear, speedRatio, out isLugging, out isPowerband);
                    if (rawThrottle <= 0.15f)
                        isLugging = false;

                    // =============================================================
                    // Unified Speed-, Gear-, and RPM-Aware Throttle Demand (v2.3)
                    // Real engine thermodynamics + aero drag:
                    // - Higher road speed (v^2 aero load) & higher RPM (pumping choke) demand deeper throttle
                    //   just to maintain speed. Lightly resting RT at high speed + high RPM NEVER keeps
                    //   accelerating; instead torque drops smoothly to 0 and pumping drag slows the car!
                    // =============================================================
                    float topCarSpeed = GetGearTopSpeed(_maxGears, _maxGears, _flatMaxVel);
                    float globalSpeedFrac = Clamp(Math.Max(0f, forwardSpeed) / Math.Max(30f, topCarSpeed), 0f, 1.15f);
                    float gearLeverage = Clamp(GetGearRatio(_selectedGear, _maxGears) / 1.39f, 0.55f, 1.85f);

                    float cruiseFactor = 1.0f;
                    float rpmMargin = 1.0f;
                    if (usingGamepad && _cruiseEquilibriumStrength > 0.01f && t > 0.005f && t < 0.96f && _launchBoostTimer <= 0f)
                    {
                        float effCruiseExp = (_selectedGear <= 2)
                            ? _cruiseRpmCurveExponent
                            : Math.Max(1.12f, _cruiseRpmCurveExponent - 0.15f);
                        float baseEqRpm = 0.21f + 0.75f * (float)Math.Pow(t, effCruiseExp);

                        // High-speed aero load penalty: light/medium throttle sustains less RPM at high road speed
                        float partialFrac = 1.0f - SmoothStep(0.55f, 0.94f, t);
                        float speedLoadShift = 0.15f * (globalSpeedFrac * globalSpeedFrac) * partialFrac;
                        float targetEqRpm = Clamp(baseEqRpm - speedLoadShift, 0.20f, 0.98f);

                        rpmMargin = targetEqRpm - mechRpm;
                        if (rpmMargin < 0.12f)
                        {
                            // Smoothly tapers all the way to 0.0 above targetEqRpm across ALL gears
                            // so light RT at high speed + high RPM can NEVER keep accelerating!
                            float rawCruise = SmoothStep(-0.02f, 0.12f, rpmMargin);
                            cruiseFactor = Lerp(1.0f, rawCruise, _cruiseEquilibriumStrength);
                        }
                    }

                    // High-drag mod car baseline normalization (e.g. GT-R50 drag=11.4, M4 drag=11.0, LC300 drag=13.25)
                    // Brings abnormally high modded aero drag back near normal sports-car baseline (~4.5) so
                    // our realistic pumping engine-braking curve feels consistent across ALL cars!
                    float dragTorqueComp = 1.0f;
                    if (_carDragCoeff > 4.5f && _selectedGear >= 2 && speedRatio < 0.72f)
                    {
                        float excessDrag = Clamp((_carDragCoeff - 4.5f) / 8.0f, 0f, 1.0f);
                        dragTorqueComp = 1.0f + excessDrag * 0.28f;
                    }
                    if (_highDragCoastAssist > 0.01f && _carDragCoeff > 5.0f && veh.IsOnAllWheels && brake < 0.05f && forwardSpeed > 10.0f && speedRatio < 0.94f)
                    {
                        float excessDrag = Clamp(_carDragCoeff - 4.5f, 0f, 10.0f);
                        float coastCounterAccel = Clamp(0.00017f * excessDrag * forwardSpeed * forwardSpeed * _highDragCoastAssist, 0f, 2.1f);
                        float coastBlend = Clamp(1.0f - SmoothStep(0.35f, 0.75f, t), 0.15f, 1.0f);
                        veh.Velocity = veh.Velocity + (veh.ForwardVector * (coastCounterAccel * coastBlend * dt));
                    }

                    // Realistic Nonlinear In-Gear Pumping Engine Braking (off-throttle OR light throttle at high RPM)
                    // Scales with gear ratio * RPM^2 * intake vacuum closure:
                    // - High gear + low RPM off-throttle -> ultra-gentle glide
                    // - Low gear + high RPM off-throttle -> firm, nonlinear slowdown (fast initially, gentler as RPM drops)
                    // - High speed + high RPM with light RT -> smoothly decelerates instead of creeping faster
                    if (_coastEngineBraking > 0.01f && veh.IsOnAllWheels && brake < 0.05f && forwardSpeed > 3.0f && _launchBoostTimer <= 0f)
                    {
                        bool offThrottle = (t <= 0.02f);
                        bool underDemanded = (usingGamepad && rpmMargin < -0.025f);
                        if (offThrottle || underDemanded)
                        {
                            float rpmFrac = Clamp((mechRpm - 0.22f) / 0.73f, 0f, 1f);
                            float nonLinearRpm = 0.18f * rpmFrac + 0.82f * (rpmFrac * rpmFrac);
                            float closedVacuum = 1.0f - SmoothStep(0.0f, 0.48f, t);

                            float pumpingDecel = 2.10f * gearLeverage * nonLinearRpm * closedVacuum * _coastEngineBraking;

                            // In 1st/2nd gear when backing off RT, add slight crisp settle if above target equilibrium
                            if (underDemanded && _selectedGear <= 2)
                            {
                                float lowGearSettle = Clamp((-rpmMargin) * 2.2f * _cruiseEquilibriumStrength, 0f, 1.1f);
                                pumpingDecel = Math.Max(pumpingDecel, lowGearSettle);
                            }

                            pumpingDecel = Clamp(pumpingDecel, 0f, 3.6f);
                            if (pumpingDecel > 0.02f)
                            {
                                float newFwd = Math.Max(2.5f, forwardSpeed - pumpingDecel * dt);
                                veh.Velocity = veh.Velocity - (veh.ForwardVector * (forwardSpeed - newFwd));
                            }
                        }
                    }

                    // Downshift Surge (brief kickdown punch after downshifting into valid powerband)
                    float surgeBonus = 1.0f;
                    if (_downshiftSurgeTimer > 0f)
                    {
                        _downshiftSurgeTimer -= dt;
                        if (rawThrottle > 0.35f && brake < 0.1f && speedRatio < 0.96f)
                        {
                            float sFrac = Clamp(_downshiftSurgeTimer / 0.38f, 0f, 1f);
                            surgeBonus = 1.0f + (0.20f * _downshiftSurgeIntensity * _downshiftSurgeStrength * sFrac);
                            if (veh.IsOnAllWheels)
                            {
                                float extraDownshiftAccel = 1.9f * _downshiftSurgeIntensity * _downshiftSurgeStrength * sFrac * rawThrottle;
                                veh.Velocity = veh.Velocity + (veh.ForwardVector * (extraDownshiftAccel * dt));
                            }
                        }
                        else if (rawThrottle < 0.15f || brake > 0.15f)
                        {
                            _downshiftSurgeTimer = 0f;
                        }
                    }

                    // Launch Control (Stage 1 in 1st gear: instant clutch-bite leap + strong full-gear pull;
                    //                 Stage 2 in 2nd gear: secondary carry-over surge on clean 1->2 upshift)
                    float launchMult = 1.0f;
                    bool validLaunchGear = (_launchStage == 1 && _selectedGear == 1) || (_launchStage == 2 && _selectedGear == 2);
                    if (_launchBoostTimer > 0f && validLaunchGear)
                    {
                        if (_launchGraceTimer > 0f)
                            _launchGraceTimer -= dt;

                        bool throttleReleased = (_launchGraceTimer <= 0f && rawThrottle < 0.12f);
                        float cutoffRatio = (_launchStage == 1) ? 0.99f : 0.95f;
                        if (throttleReleased || brake > 0.20f || speedRatio > cutoffRatio)
                        {
                            _launchBoostTimer = 0f;
                            _launchStage = 0;
                        }
                        else
                        {
                            isLaunchActive = true;
                            _launchBoostTimer -= dt;
                            _launchElapsed += dt;
                            float lFrac = Clamp(_launchBoostTimer / _launchBoostDuration, 0f, 1f);
                            float throttleScale = Clamp(rawThrottle, 0.55f, 1.0f);
                            bool grounded = (veh.IsOnAllWheels || (!veh.IsInAir && veh.HeightAboveGround < 1.3f));

                            if (_launchStage == 1)
                            {
                                // Stage 1 (Real-world calibrated ~1.05-1.30G launch):
                                // Eliminates 0->35 km/h turbo/low-RPM lag with a crisp 0.22s clutch-bite surge,
                                // then tapers cleanly into the car's own real high-RPM horsepower (no arcade rocket boost!).
                                float biteBurst = 1.0f - SmoothStep(0.0f, 0.22f, _launchElapsed);
                                float highRpmTaper = 1.0f - SmoothStep(0.52f, 0.90f, speedRatio);
                                launchMult = 1.0f + (0.36f * _launchBoostIntensity * _launchBoostStrength * (0.35f + 0.65f * lFrac));

                                if (grounded && speedRatio < 0.92f)
                                {
                                    float sustainedAccel = 3.4f * (float)Math.Pow(lFrac, 0.75f) * highRpmTaper;
                                    float biteAccel = 4.6f * biteBurst;
                                    float extraLaunchAccel = (sustainedAccel + biteAccel) * _carLaunchScale * _launchBoostIntensity * _launchBoostStrength * throttleScale;
                                    veh.Velocity = veh.Velocity + (veh.ForwardVector * (extraLaunchAccel * dt));
                                }
                            }
                            else
                            {
                                // Stage 2 (2nd gear flat-shift boost-hold): brief 0.44s no-lag continuity
                                launchMult = 1.0f + (0.20f * _launchBoostIntensity * _launchBoostStrength * (0.30f + 0.70f * lFrac));
                                if (grounded && speedRatio < 0.85f)
                                {
                                    float shiftScale = inNativeShift ? 0.35f : 1.0f;
                                    float extraLaunchAccel = 2.2f * _carLaunchScale * _launchBoostIntensity * _launchBoostStrength * (float)Math.Pow(lFrac, 0.85f) * throttleScale * shiftScale;
                                    veh.Velocity = veh.Velocity + (veh.ForwardVector * (extraLaunchAccel * dt));
                                }
                            }
                        }
                    }

                    // Combine all torque layers cleanly
                    // Keep EngineTorqueMultiplier at 1.0 when completely off-throttle so GTA V's native
                    // overrun engine audio & exhaust backfire pops are never muted/suppressed!
                    float activeLowGearDamp = (_downshiftSurgeTimer > 0f || isLaunchActive) ? 1.0f : lowGearDamp;
                    float finalTorque = powerbandMult * gearRatioCorrection * dragTorqueComp * pedalFactor * activeLowGearDamp * cruiseFactor * surgeBonus * launchMult;
                    if (isLaunchActive)
                    {
                        // Mild lateral-slip traction management so RWD monsters hook cleanly instead of spinning out
                        float latSpeed = Math.Abs(Vector3.Dot(veh.Velocity, veh.RightVector));
                        float tractionGuard = Lerp(1.0f, 0.62f, SmoothStep(1.5f, 4.5f, latSpeed));
                        float launchFloor = ((_launchStage == 1) ? 1.05f : 1.00f) * Clamp(rawThrottle, 0.65f, 1.0f) * launchMult;
                        finalTorque = Math.Max(finalTorque, launchFloor) * tractionGuard;
                    }
                    veh.EngineTorqueMultiplier = (inNativeShift || (rawThrottle <= 0.03f && !isLaunchActive)) ? 1.0f : Clamp(finalTorque, 0.0f, 2.5f);

                    // Soft engine drag when completely off throttle near redline
                    if (_selectedGear < _maxGears && speedRatio > 0.96f && rawThrottle <= 0.08f && veh.IsOnAllWheels && forwardSpeed > 5f)
                    {
                        float gentleDrag = 0.95f * _engineBrakingStrength * dt;
                        veh.Velocity = veh.Velocity - (veh.ForwardVector * gentleDrag);
                    }

                    // =============================================================
                    // Pure Native RPM Parity in Matched Gear (identical backfire timing to AT!)
                    // Only write veh.CurrentRPM when bridged in a lower native gear, during Launch Control,
                    // lugging, bridged blip/upshift, or clamping an abnormal low-speed wheelspin spike.
                    // Never artificially cap matched-gear CurrentRPM below 0.96 (which blocked GTA backfires!).
                    // =============================================================
                    if (inNativeShift)
                    {
                        // Completely hands-off on veh.CurrentRPM: let GTA's own shift + backfire play natively!
                        _virtualRpm = Lerp(_virtualRpm, Clamp(nativeRpm, 0.20f, 1.0f), dt * 20f);
                    }
                    else if (_selectedGear < _maxGears && speedRatio >= 0.98f)
                    {
                        isRedline = true;
                        _upshiftBlendTimer = 0f;
                        if (_pulseRedlineMode)
                        {
                            float redTarget = ComputeRedlineRpm(nowMs, 0.965f);
                            _virtualRpm = Lerp(_virtualRpm, redTarget, dt * 12f);
                            veh.CurrentRPM = Clamp(_virtualRpm, 0.22f, 0.99f);
                        }
                        else
                        {
                            // Hands-off native redline: allows native 0.98~1.00 exhaust pop/flame trigger on shift & lift-off!
                            _virtualRpm = Lerp(_virtualRpm, Clamp(Math.Max(nativeRpm, 0.94f), 0.22f, 1.0f), dt * 16f);
                        }
                    }
                    else if (_blipTimer > 0f && isBridgedGear)
                    {
                        _blipTimer -= dt;
                        _virtualRpm = Lerp(_virtualRpm, _blipTargetRpm, dt * 22f);
                        veh.CurrentRPM = Clamp(_virtualRpm, 0.22f, 0.96f);
                    }
                    else
                    {
                        _blipTimer = 0f;
                        float targetSlip = 0f;
                        if (finalTorque > 0.08f && t > 0.08f)
                            targetSlip = Clamp(finalTorque * t * 0.028f * gearLeverage, 0f, 0.048f);
                        else if (t <= 0.04f && mechRpm > 0.38f)
                            targetSlip = -0.014f;
                        _drivelineSlipOffset = Lerp(_drivelineSlipOffset, targetSlip, dt * 11f);

                        float targetRpm = Clamp(mechRpm + _drivelineSlipOffset, 0.20f, 0.98f);

                        bool stage1LaunchRpmOverride = (isLaunchActive && _launchStage == 1 && speedRatio < 0.90f);
                        if (stage1LaunchRpmOverride)
                        {
                            // Crisp high-RPM clutch bite: brief 0.14s grab near 78% of launch RPM, then screams up with wheel speed
                            float biteFloor = Clamp(_launchStartRpm * 0.78f, 0.56f, 0.80f);
                            float biteRpm = Lerp(_launchStartRpm * 0.94f, biteFloor, SmoothStep(0.0f, 0.14f, _launchElapsed));
                            float biteHold = 1.0f - SmoothStep(0.14f, 0.52f, _launchElapsed);
                            float launchTargetRpm = Math.Max(targetRpm, Lerp(targetRpm, biteRpm, biteHold));
                            targetRpm = Clamp(launchTargetRpm, 0.30f, 0.98f);
                        }

                        bool mustOverrideRpm = isBridgedGear || stage1LaunchRpmOverride || isLugging || (actualGear != _selectedGear);
                        bool lowSpeedWheelspinSpike = (!mustOverrideRpm && speedRatio < 0.72f && nativeRpm > targetRpm + 0.14f);

                        if (_upshiftBlendTimer > 0f && isBridgedGear)
                        {
                            _upshiftBlendTimer -= dt;
                            float u = 1.0f - Clamp(_upshiftBlendTimer / _upshiftBlendDuration, 0f, 1f);
                            float easeOut = 1.0f - (1.0f - u) * (1.0f - u);
                            _virtualRpm = Lerp(_upshiftStartRpm, targetRpm, easeOut);
                            veh.CurrentRPM = Clamp(_virtualRpm, 0.20f, 0.97f);
                        }
                        else if (mustOverrideRpm || lowSpeedWheelspinSpike)
                        {
                            _upshiftBlendTimer = 0f;
                            float rpmFollowRate = (targetRpm < _virtualRpm) ? 22f : 15f;
                            _virtualRpm = Lerp(_virtualRpm, targetRpm, dt * rpmFollowRate);
                            veh.CurrentRPM = Clamp(_virtualRpm, 0.20f, 0.97f);
                        }
                        else
                        {
                            // Normal matched-gear driving: DO NOT overwrite veh.CurrentRPM!
                            // Letting GTA V's native RPM run freely up to 1.00 and drop natively guarantees
                            // 100% identical native exhaust backfire & flame timing as Automatic (AT) mode!
                            _upshiftBlendTimer = 0f;
                            float displayTarget = Clamp(nativeRpm, 0.20f, 1.0f);
                            if (displayTarget >= 0.92f)
                                isRedline = true;
                            float rpmFollowRate = (displayTarget < _virtualRpm) ? 24f : 18f;
                            _virtualRpm = Lerp(_virtualRpm, displayTarget, dt * rpmFollowRate);
                        }
                    }
                }
            }

            if (_selectedGear >= 0)
            {
                float curGas = Game.GetControlValueNormalized(Control.VehicleAccelerate);
                UpdateBackfireSystem(veh, curGas, Clamp(_virtualRpm, 0.20f, 1.0f), isRedline, nowMs, dt);
            }

            _prevForwardSpeed = forwardSpeed;

            if (_showHud)
            {
                string gearStr = (_selectedGear == -1) ? "R" : (_selectedGear == 0 ? "N" : _selectedGear.ToString());
                DrawHud(Math.Abs(forwardSpeed), gearStr, Clamp(_virtualRpm, 0.18f, 1.0f), true, isRedline, isLugging, isLaunchActive, isPowerband, isLaunchReady);
            }
        }

        // =====================================================================
        // Forza-Style Nonlinear, Speed-Sensitive, Asymmetrically Damped Gamepad Steering
        // - Center precision: power curve (|x|^gamma) + anti-jitter deadzone
        // - Full low-speed lock (< 40 km/h), progressively tightened high-speed lock (200+ km/h)
        // - Automatic drift counter-steer lock relaxation so opposite-lock saves always work
        // - Asymmetric smoothing: calm anti-twitch turn-in, snappy return-to-center & counter-steer
        // =====================================================================
        private void ApplyGamepadSteering(Vehicle veh, float forwardSpeed, float dt, bool usingGamepad)
        {
            if (!_enableGamepadSteering || !usingGamepad || Game.IsPaused || veh.IsInAir)
            {
                _smoothedSteerNorm = 0f;
                return;
            }

            // Leave motorcycles native so rider lean mechanics stay untouched
            if (!(veh.Model.IsCar || veh.Model.IsQuadBike))
            {
                _smoothedSteerNorm = 0f;
                return;
            }

            // Intercept native left-stick steering so arcade GTA steering doesn't fight our smooth wheel angle
            Game.DisableControlThisFrame(Control.VehicleMoveLeftRight);
            Game.DisableControlThisFrame(Control.VehicleMoveLeftOnly);
            Game.DisableControlThisFrame(Control.VehicleMoveRightOnly);

            // GTA VehicleMoveLeftRight: -1 = Left, +1 = Right.
            // SHVDN3 Vehicle.SteeringAngle (deg) & SteeringScale (-1..1): + = Left, - = Right.
            float rawStick = Game.GetDisabledControlValueNormalized(Control.VehicleMoveLeftRight);
            float rawSteer = -rawStick;
            float absRaw = Math.Abs(rawSteer);

            float normInput = 0f;
            if (absRaw > _steeringDeadzone)
            {
                float mag = Clamp((absRaw - _steeringDeadzone) / Math.Max(0.05f, 1.0f - _steeringDeadzone), 0f, 1.0f);
                normInput = Math.Sign(rawSteer) * mag;
            }

            // 1) Nonlinear power curve: ultra-fine micro-adjustments near center, full 100% at outer edge
            float curved = Math.Sign(normInput) * (float)Math.Pow(Math.Abs(normInput), _steeringCurveExponent);

            // 2) Speed-sensitive max lock: 100% lock below 40 km/h (11 m/s), easing down to HighSpeedSteerFactor at 200 km/h (55 m/s)
            float absSpeed = Math.Abs(forwardSpeed);
            float speedFrac = SmoothStep(11.0f, 55.0f, absSpeed);
            float speedScale = Lerp(1.0f, _highSpeedSteerFactor, speedFrac);

            // 3) Drift counter-steer allowance: if rear slides out and driver steers opposite-lock, restore extra lock!
            if (forwardSpeed > 8.0f && Math.Abs(curved) > 0.08f)
            {
                float rightSpeed = Vector3.Dot(veh.Velocity, veh.RightVector);
                float slipDeg = (float)(Math.Atan2(Math.Abs(rightSpeed), forwardSpeed) * 57.29578);
                bool isCounterSteering = (curved * rightSpeed) < 0f;
                if (isCounterSteering && slipDeg > 5.0f)
                {
                    float driftBlend = SmoothStep(5.0f, 18.0f, slipDeg);
                    speedScale = Lerp(speedScale, Math.Max(speedScale, 0.88f), driftBlend);
                }
            }

            float targetSteerNorm = Clamp(curved * speedScale, -1.0f, 1.0f);

            // 4) Asymmetric smoothing: calm anti-twitch turn-in, noticeably faster return-to-center / direction reversal
            if (_steeringSmoothness <= 0.01f)
            {
                _smoothedSteerNorm = targetSteerNorm;
            }
            else
            {
                bool returningOrReversing = (Math.Abs(targetSteerNorm) < Math.Abs(_smoothedSteerNorm))
                    || (targetSteerNorm * _smoothedSteerNorm < 0f);
                float turnInRate = Lerp(11.5f, 6.2f, speedFrac) / _steeringSmoothness;
                float returnRate = 17.5f / Math.Max(0.45f, _steeringSmoothness * 0.85f);
                float rate = returningOrReversing ? returnRate : turnInRate;
                _smoothedSteerNorm = Lerp(_smoothedSteerNorm, targetSteerNorm, dt * rate);
            }

            if (Math.Abs(_smoothedSteerNorm) < 0.001f && Math.Abs(targetSteerNorm) < 0.001f)
                _smoothedSteerNorm = 0f;

            // Write BOTH SteeringScale (interior wheel/hands animation) and exact physical SteeringAngle (degrees)
            veh.SteeringScale = Clamp(_smoothedSteerNorm, -1.0f, 1.0f);
            veh.SteeringAngle = _smoothedSteerNorm * _carMaxSteerDeg;
        }

        // =====================================================================
        // Auto-Upgrade & Exaggerated Vanilla-Style Exhaust Backfire Suite (v3.0)
        // - Auto-equips Turbo (18) + max Engine (11) & Transmission (13) with zero visual change
        //   so 0_default_modkit mod cars unlock EXHAUST_POPS_UPGRADED & DUMP_VALVE_UPGRADED
        // - Spawns big multi-pipe native core/veh_backfire flames across all exhaust bones
        // - Fires harmless spatial 3D gunshot-style exhaust bangs (ADD_EXPLOSION tag 61, 0 damage,
        //   invisible) behind the tailpipe for unmistakable vanilla-supercar punch on every car!
        // =====================================================================
        private void EnsureExhaustPerformanceUpgrades(Vehicle veh)
        {
            if (!_autoEquipExhaustUpgrades || veh == null || !veh.Exists())
                return;

            try
            {
                Function.Call(Hash.SET_VEHICLE_MOD_KIT, veh, 0);
                if (!Function.Call<bool>(Hash.IS_TOGGLE_MOD_ON, veh, 18))
                {
                    Function.Call(Hash.TOGGLE_VEHICLE_MOD, veh, 18, true);
                }

                int numEng = Function.Call<int>(Hash.GET_NUM_VEHICLE_MODS, veh, 11);
                if (numEng > 0 && Function.Call<int>(Hash.GET_VEHICLE_MOD, veh, 11) < numEng - 1)
                {
                    Function.Call(Hash.SET_VEHICLE_MOD, veh, 11, numEng - 1, false);
                }

                int numTrans = Function.Call<int>(Hash.GET_NUM_VEHICLE_MODS, veh, 13);
                if (numTrans > 0 && Function.Call<int>(Hash.GET_VEHICLE_MOD, veh, 13) < numTrans - 1)
                {
                    Function.Call(Hash.SET_VEHICLE_MOD, veh, 13, numTrans - 1, false);
                }
            }
            catch { }
        }

        private void CacheExhaustBones(Vehicle veh)
        {
            _exhaustBones.Clear();
            if (veh == null || !veh.Exists())
                return;

            for (int i = 0; i < ExhaustBoneNames.Length; i++)
            {
                try
                {
                    int idx = Function.Call<int>(Hash.GET_ENTITY_BONE_INDEX_BY_NAME, veh, ExhaustBoneNames[i]);
                    if (idx >= 0 && !_exhaustBones.Contains(idx))
                        _exhaustBones.Add(idx);
                }
                catch { }
            }
        }

        private bool RequestBackfirePtfx()
        {
            try
            {
                if (Function.Call<bool>(Hash.HAS_NAMED_PTFX_ASSET_LOADED, "core"))
                    return true;
                if (!_ptfxRequested)
                {
                    Function.Call(Hash.REQUEST_NAMED_PTFX_ASSET, "core");
                    _ptfxRequested = true;
                }
                return Function.Call<bool>(Hash.HAS_NAMED_PTFX_ASSET_LOADED, "core");
            }
            catch
            {
                return false;
            }
        }

        private void QueueOverrunBursts(int count, float baseScale, float firstDelay, bool cancelOnGas)
        {
            if (!_enableExaggeratedBackfire || count <= 0)
                return;
            _pendingOverrunPops = Math.Max(_pendingOverrunPops, ClampInt(count, 1, 5));
            _overrunPopScale = Clamp(baseScale, 0.7f, 2.8f);
            _overrunCancelOnGas = cancelOnGas;
            if (_overrunPopTimer <= 0f || firstDelay < _overrunPopTimer)
            {
                _overrunPopTimer = Clamp(firstDelay, 0.05f, 0.25f);
            }
        }

        private void TriggerBackfirePop(Vehicle veh, float scale, bool singleRandomPipe, bool playBang)
        {
            if (!_enableExaggeratedBackfire || veh == null || !veh.Exists())
                return;

            scale = Clamp(scale, 0.65f, 3.0f);

            // 1) Dramatic multi-pipe native GTA V exhaust flame (core / veh_backfire)
            if (RequestBackfirePtfx())
            {
                try
                {
                    if (_exhaustBones.Count == 0)
                    {
                        // Fallback for mod models missing exhaust bones: spawn cleanly at rear bumper tailpipe zone
                        Function.Call(Hash.USE_PARTICLE_FX_ASSET, "core");
                        Function.Call<bool>(
                            Hash.START_PARTICLE_FX_NON_LOOPED_ON_ENTITY,
                            "veh_backfire", veh,
                            0f, -2.05f, -0.22f,
                            0f, 0f, 0f,
                            scale,
                            false, false, false
                        );
                    }
                    else if (singleRandomPipe && _exhaustBones.Count > 1)
                    {
                        int boneIdx = _exhaustBones[_rng.Next(_exhaustBones.Count)];
                        float s = scale * (0.90f + 0.22f * (float)_rng.NextDouble());
                        Function.Call(Hash.USE_PARTICLE_FX_ASSET, "core");
                        Function.Call<bool>(
                            Hash.START_PARTICLE_FX_NON_LOOPED_ON_ENTITY_BONE,
                            "veh_backfire", veh,
                            0f, 0f, 0f,
                            0f, 0f, 0f,
                            boneIdx, s,
                            false, false, false
                        );
                    }
                    else
                    {
                        for (int i = 0; i < _exhaustBones.Count; i++)
                        {
                            float s = scale * (0.88f + 0.24f * (float)_rng.NextDouble());
                            Function.Call(Hash.USE_PARTICLE_FX_ASSET, "core");
                            Function.Call<bool>(
                                Hash.START_PARTICLE_FX_NON_LOOPED_ON_ENTITY_BONE,
                                "veh_backfire", veh,
                                0f, 0f, 0f,
                                0f, 0f, 0f,
                                _exhaustBones[i], s,
                                false, false, false
                            );
                        }
                    }
                }
                catch { }
            }

            // 2) Spatial 3D gunshot-style exhaust BANG behind tailpipe (zero damage, invisible, full tunnel reverb!)
            if (playBang && _backfireBangAudio)
            {
                try
                {
                    Vector3 bangPos;
                    if (_exhaustBones.Count > 0)
                    {
                        bangPos = Function.Call<Vector3>(Hash.GET_WORLD_POSITION_OF_ENTITY_BONE, veh, _exhaustBones[0]);
                    }
                    else
                    {
                        bangPos = veh.Position - (veh.ForwardVector * 2.1f);
                    }
                    Function.Call(Hash.ADD_EXPLOSION, bangPos.X, bangPos.Y, bangPos.Z, 61, 0.0f, true, true, 0.0f, true);
                }
                catch { }
            }
        }

        private void UpdateBackfireSystem(Vehicle veh, float curGas, float curRpm, bool isRedline, int nowMs, float dt)
        {
            if (!_enableExaggeratedBackfire || veh == null || !veh.Exists())
            {
                _pendingOverrunPops = 0;
                _overrunPopTimer = 0f;
                _prevGasInput = curGas;
                return;
            }

            // Track throttle hold for responsive lift-off overrun crackles (in gear AND in Neutral!)
            if (curGas >= 0.28f)
            {
                _gasHoldTime = Math.Min(_gasHoldTime + dt, 3.0f);
                // Getting firmly back on gas stops leftover overrun decel pops (but never cancels an upshift double-pop!)
                if (_overrunCancelOnGas && curGas >= 0.35f && _pendingOverrunPops > 0 && _overrunPopTimer > 0.05f)
                {
                    _pendingOverrunPops = 0;
                }
            }
            else
            {
                // Abrupt throttle lift-off at mid/high RPM -> classic PAP-PAP-PAP overrun pops & flames!
                float liftRpmThresh = Clamp(0.54f - (_backfireFrequency - 1.0f) * 0.08f, 0.42f, 0.65f);
                int liftCooldownMs = ClampInt((int)(420f / Math.Max(0.5f, _backfireFrequency)), 220, 700);
                bool liftedOff = (_prevGasInput >= 0.28f && curGas <= 0.14f && _gasHoldTime >= 0.12f);

                if (liftedOff && curRpm >= liftRpmThresh && (nowMs - _lastLiftPopMs) >= liftCooldownMs)
                {
                    _lastLiftPopMs = nowMs;
                    float frac = SmoothStep(liftRpmThresh, 0.92f, curRpm);
                    float scale = Lerp(1.05f, 1.65f, frac) * _backfireFlameScale;
                    TriggerBackfirePop(veh, scale, false, true);

                    int burstCount = (curRpm >= 0.80f) ? 3 : ((curRpm >= 0.65f) ? 2 : 1);
                    burstCount = ClampInt((int)Math.Round(burstCount * _backfireFrequency), 1, 4);
                    QueueOverrunBursts(burstCount, scale * 0.84f, 0.085f + (float)_rng.NextDouble() * 0.05f, true);
                }
                _gasHoldTime = 0f;
            }

            // Redline limiter bounce pops & flames (in gear or revving N to redline)
            if (isRedline && curGas >= 0.60f)
            {
                int limIntervalMs = ClampInt((int)(220f / Math.Max(0.5f, _backfireFrequency)), 125, 360);
                if ((nowMs - _lastLimiterPopMs) >= limIntervalMs)
                {
                    _lastLimiterPopMs = nowMs;
                    bool altPipe = (_exhaustBones.Count > 1 && _rng.NextDouble() < 0.45);
                    TriggerBackfirePop(veh, 1.35f * _backfireFlameScale, altPipe, true);
                }
            }

            // Drain queued overrun crackle bursts (alternating & multi-pipe pops)
            if (_pendingOverrunPops > 0)
            {
                _overrunPopTimer -= dt;
                if (_overrunPopTimer <= 0f)
                {
                    _pendingOverrunPops--;
                    bool singlePipe = (_exhaustBones.Count > 1 && _rng.NextDouble() < 0.55);
                    float popScale = _overrunPopScale * (0.82f + 0.25f * (float)_rng.NextDouble());
                    TriggerBackfirePop(veh, popScale, singlePipe, true);

                    if (_pendingOverrunPops > 0)
                    {
                        _overrunPopScale *= 0.90f;
                        _overrunPopTimer = 0.080f + (float)_rng.NextDouble() * 0.085f;
                    }
                }
            }

            _prevGasInput = curGas;
        }

        private void DrawHud(float speedMs, string gearStr, float rpm, bool isManual, bool isRedline, bool isLugging, bool isLaunchActive, bool isPowerband, bool isLaunchReady)
        {
            float displaySpeed = _useMph ? (speedMs * 2.23694f) : (speedMs * 3.6f);
            string unit = _useMph ? "MPH" : "KM/H";
            string modeTag = isManual ? "MT" : "AT";

            float x = _hudX;
            float y = _hudY;
            float w = 154f;
            float h = 78f;

            var bg = new ContainerElement(new PointF(x, y), new SizeF(w, h), Color.FromArgb(168, 14, 16, 20));
            bg.Draw();

            Color gearColor = Color.White;
            if (isLaunchActive) gearColor = Color.FromArgb(255, 76, 230, 255);
            else if (isLaunchReady) gearColor = Color.FromArgb(255, 255, 205, 55);
            else if (isRedline || rpm >= 0.91f) gearColor = Color.FromArgb(255, 255, 68, 68);
            else if (isLugging) gearColor = Color.FromArgb(255, 255, 190, 55);
            else if (gearStr == "N") gearColor = Color.FromArgb(255, 110, 215, 255);
            else if (gearStr == "R") gearColor = Color.FromArgb(255, 255, 145, 50);
            else if (!isManual) gearColor = Color.FromArgb(255, 205, 222, 240);

            var gearTxt = new TextElement(gearStr, new PointF(x + 27f, y + 5f), 0.94f, gearColor, Font.ChaletLondon, Alignment.Center, true, true);
            gearTxt.Draw();

            // Mode badge (MT / AT / LC) under gear indicator
            Color modeColor = isManual
                ? (isLaunchActive ? Color.FromArgb(255, 76, 230, 255)
                    : (isLaunchReady ? Color.FromArgb(255, 255, 205, 55) : Color.FromArgb(235, 85, 225, 135)))
                : Color.FromArgb(210, 155, 175, 198);
            string badgeLabel = (isLaunchActive || isLaunchReady) ? "LC" : modeTag;
            var modeTxt = new TextElement(badgeLabel, new PointF(x + 27f, y + 40f), 0.25f, modeColor, Font.ChaletLondon, Alignment.Center, false, false);
            modeTxt.Draw();

            var spdTxt = new TextElement(((int)Math.Round(displaySpeed)).ToString(), new PointF(x + 100f, y + 8f), 0.68f, Color.White, Font.ChaletLondon, Alignment.Center, true, true);
            spdTxt.Draw();

            var unitTxt = new TextElement(unit, new PointF(x + 100f, y + 39f), 0.27f, Color.FromArgb(200, 190, 198, 210), Font.ChaletLondon, Alignment.Center, false, false);
            unitTxt.Draw();

            float barX = x + 10f;
            float barY = y + 60f;
            float barW = w - 20f;
            float barH = 8f;

            var barBg = new ContainerElement(new PointF(barX, barY), new SizeF(barW, barH), Color.FromArgb(185, 45, 50, 58));
            barBg.Draw();

            float fillFrac = Clamp((rpm - 0.18f) / 0.77f, 0.02f, 1.0f);
            Color barColor = Color.FromArgb(255, 70, 210, 120);
            if (isLaunchActive) barColor = Color.FromArgb(255, 76, 230, 255);
            else if (isLaunchReady) barColor = Color.FromArgb(255, 255, 205, 55);
            else if (isRedline || rpm >= 0.91f) barColor = Color.FromArgb(255, 255, 55, 55);
            else if (isPowerband || rpm >= 0.65f) barColor = Color.FromArgb(255, 255, 182, 48);
            else if (isLugging) barColor = Color.FromArgb(255, 230, 155, 50);

            var barFill = new ContainerElement(new PointF(barX, barY), new SizeF(barW * fillFrac, barH), barColor);
            barFill.Draw();
        }
    }
}
