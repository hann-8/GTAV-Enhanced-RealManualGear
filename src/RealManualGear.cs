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

        // Exhaust Backfire Pops & Flames (v2.5)
        private bool _enableBackfireEffects = true;       // Real shift-cut audio wake + native exhaust bone flames
        private float _backfireIntensity = 1.0f;          // Flame scale & overrun pop probability multiplier (0.5~1.5)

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

        // Launch Control (Neutral -> 1st high-RPM clutch-dump launch)
        private float _neutralRpmMemory = 0.20f;
        private float _neutralRpmDecayTimer = 0f;
        private float _launchBoostTimer = 0f;
        private float _launchBoostDuration = 1.35f;
        private float _launchBoostIntensity = 0f;
        private float _launchStartRpm = 0.65f;

        // Auto-downshift to 1st on stop
        private bool _hasMovedSinceLastStop = false;
        private float _stoppedTimer = 0f;
        private float _prevForwardSpeed = 0f;
        private int _lastManualStopUpshiftMs = -10000;

        // Backfire & shift-cut audio/PTFX state
        private static readonly string[] ExhaustBoneNames = new string[]
        {
            "exhaust", "exhaust_2", "exhaust_3", "exhaust_4",
            "exhaust_5", "exhaust_6", "exhaust_7", "exhaust_8"
        };
        private readonly List<int> _exhaustBones = new List<int>();
        private readonly Random _rng = new Random();
        private bool _ptfxRequested = false;
        private int _shiftCutTicks = 0;
        private int _shiftCutPrevGear = 1;
        private float _shiftCutRpm = 0.85f;
        private int _pendingOverrunPops = 0;
        private float _overrunPopTimer = 0f;
        private float _overrunPopScale = 0.8f;
        private float _prevThrottle = 0f;
        private float _highThrottleHoldTime = 0f;
        private int _lastLiftPopMs = -10000;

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
                    else if (k.Equals("EnableBackfireEffects", StringComparison.OrdinalIgnoreCase))
                        bool.TryParse(v, out _enableBackfireEffects);
                    else if (k.Equals("BackfireIntensity", StringComparison.OrdinalIgnoreCase))
                        TryParseFloat(v, out _backfireIntensity);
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
                _launchBoostStrength = Clamp(_launchBoostStrength, 0.0f, 2.0f);
                _engineBrakingStrength = Clamp(_engineBrakingStrength, 0.0f, 2.0f);
                _coastEngineBraking = Clamp(_coastEngineBraking, 0.0f, 2.0f);
                _flywheelResponsiveness = Clamp(_flywheelResponsiveness, 0.5f, 1.8f);
                _luggingStrength = Clamp(_luggingStrength, 0.0f, 1.5f);
                _highDragCoastAssist = Clamp(_highDragCoastAssist, 0.0f, 1.5f);
                _steeringDeadzone = Clamp(_steeringDeadzone, 0.0f, 0.25f);
                _steeringCurveExponent = Clamp(_steeringCurveExponent, 1.0f, 3.2f);
                _highSpeedSteerFactor = Clamp(_highSpeedSteerFactor, 0.20f, 1.0f);
                _steeringSmoothness = Clamp(_steeringSmoothness, 0.0f, 2.5f);
                _backfireIntensity = Clamp(_backfireIntensity, 0.0f, 2.0f);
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
            _shiftCutTicks = 0;
            _pendingOverrunPops = 0;
            _overrunPopTimer = 0f;
            _prevThrottle = 0f;
            _highThrottleHoldTime = 0f;
            _downshiftSurgeTimer = 0f;
            _downshiftSurgeIntensity = 0f;
            _upshiftLatchTicks = 0;
            _neutralRpmMemory = 0.20f;
            _neutralRpmDecayTimer = 0f;
            _launchBoostTimer = 0f;
            _launchBoostIntensity = 0f;
            _stoppedTimer = 0f;
            _hasMovedSinceLastStop = false;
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

                // Read per-car max wheel steering lock (HandlingData.SteeringLock is in radians in SHVDN3)
                float rawLock = veh.HandlingData.SteeringLock;
                _carMaxSteerDeg = (rawLock > 0f && rawLock <= 2.2f) ? (rawLock * 57.29578f) : rawLock;
                _carMaxSteerDeg = Clamp(_carMaxSteerDeg, 26f, 46f);
                _smoothedSteerNorm = 0f;

                // Enable native GTA exhaust pops & cache all exhaust pipe bone indices for backfire flames
                CacheExhaustBones(veh);
                if (_enableBackfireEffects)
                {
                    try { Function.Call(Hash.ENABLE_VEHICLE_EXHAUST_POPS, veh, true); } catch { }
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
                    DrawHud(Math.Abs(forwardSpeed), autoGearStr, autoRpm, false, autoRpm >= 0.93f, false, false, false);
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
                        float prevRpm = _virtualRpm;
                        _upshiftStartRpm = prevRpm;
                        _upshiftBlendDuration = 0.17f;
                        _upshiftBlendTimer = _upshiftBlendDuration;

                        // High-RPM hard upshift bang! (triggers native sound-pack shift pop + crisp exhaust flash)
                        float curGas = Game.GetControlValueNormalized(Control.VehicleAccelerate);
                        if (_enableBackfireEffects && _backfireIntensity > 0.05f && prevRpm >= 0.78f && curGas > 0.55f && forwardSpeed > 8.0f)
                        {
                            _shiftCutPrevGear = prev;
                            _shiftCutTicks = 3;
                            _shiftCutRpm = Clamp(prevRpm + 0.04f, 0.84f, 0.98f);
                            float flameScale = Lerp(0.75f, 1.12f, Clamp((prevRpm - 0.78f) / 0.18f, 0f, 1f)) * _backfireIntensity;
                            TriggerExhaustFlame(veh, flameScale, false);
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
                        if (launchRpm >= 0.45f)
                        {
                            float intensity = Clamp((launchRpm - 0.38f) / 0.45f, 0.18f, 1.0f);
                            _launchBoostDuration = 1.35f;
                            _launchBoostTimer = _launchBoostDuration;
                            _launchBoostIntensity = intensity;
                            _launchStartRpm = Clamp(launchRpm, 0.55f, 0.94f);
                        }
                    }
                    else
                    {
                        _launchBoostTimer = 0f;
                    }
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

                        // High-speed downshift backfire pops & flames!
                        // Sends a 3-frame native gear-shift + ignition-cut pulse to wake the car's own sound pack backfire,
                        // spawns exhaust bone flames, and queues 1~2 crisp overrun crackles on aggressive high-speed downshifts.
                        if (_enableBackfireEffects && _backfireIntensity > 0.05f && newRatio >= 0.60f && forwardSpeed > 8.5f)
                        {
                            float intensity = Clamp((newRatio - 0.60f) / 0.45f, 0.15f, 1.0f);
                            _shiftCutPrevGear = prev;
                            _shiftCutTicks = 3;
                            _shiftCutRpm = Clamp(0.82f + 0.16f * intensity, 0.82f, 0.985f);

                            float flameScale = Lerp(0.72f, 1.22f, intensity) * _backfireIntensity;
                            TriggerExhaustFlame(veh, flameScale, false);

                            // Queue 1~2 crisp follow-up overrun crackles on high-speed downshifts (e.g. 4->3 / 3->2)
                            if (newRatio >= 0.74f)
                            {
                                _pendingOverrunPops = (newRatio >= 0.90f) ? 2 : 1;
                                _overrunPopTimer = 0.13f + (float)_rng.NextDouble() * 0.07f;
                                _overrunPopScale = flameScale * 0.78f;
                            }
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

            if (_selectedGear == 0)
            {
                // NEUTRAL (N): Realistic nonlinear flywheel dynamics!
                // - Full throttle revs rapidly (~0.5s idle->redline, building momentum into mid/high RPM)
                // - Lifting off drops ~2.5-3x slower (~1.5s redline->idle): crisp at high RPM (strong vacuum),
                //   gradually tapering through mid RPM, and gently cushioned into idle by ECU idle valve.
                // - Partial throttle balances naturally against internal pumping/friction drag.
                Game.DisableControlThisFrame(Control.VehicleAccelerate);
                float gas = Game.GetDisabledControlValueNormalized(Control.VehicleAccelerate);

                if (forwardSpeed < 0.35f)
                    Game.DisableControlThisFrame(Control.VehicleBrake);

                veh.HighGear = 1;
                veh.CurrentGear = 0;
                veh.NextGear = 0;
                veh.Clutch = 0.0f;
                veh.EngineTorqueMultiplier = 0.0f;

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

                if (_virtualRpm > _neutralRpmMemory || _neutralRpmDecayTimer <= 0.1f)
                {
                    if (_virtualRpm >= 0.42f)
                    {
                        _neutralRpmMemory = _virtualRpm;
                        _neutralRpmDecayTimer = 0.42f;
                    }
                }

                veh.CurrentRPM = Clamp(_virtualRpm, 0.20f, 0.96f);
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

                // Prevent accidental reversing when holding brake at a standstill
                if (forwardSpeed < 0.35f)
                {
                    Game.DisableControlThisFrame(Control.VehicleBrake);
                    if (brake > 0.1f && forwardSpeed > -0.2f && forwardSpeed < 0.35f)
                    {
                        veh.Velocity = new Vector3(0f, 0f, veh.Velocity.Z);
                    }
                }

                // Lock HighGear so GTA V NEVER auto-upshifts past chosen gear
                veh.HighGear = _selectedGear;
                int actualGear = veh.CurrentGear;
                float nativeRpm = veh.CurrentRPM;

                // Brief ~50ms (3-tick) native shift/ignition-cut pulse so GTA's audVehicleAudioEntity
                // recognizes the high-RPM gearshift and fires the car's own recorded backfire pop sound!
                bool inShiftCut = false;
                if (_shiftCutTicks > 0)
                {
                    _shiftCutTicks--;
                    inShiftCut = true;
                    veh.CurrentGear = _shiftCutPrevGear;
                    veh.NextGear = _selectedGear;
                    veh.Clutch = 0.0f;
                    veh.Throttle = 0.0f;
                    veh.CurrentRPM = _shiftCutRpm;
                    actualGear = _selectedGear;
                }

                // =============================================================
                // Virtual Gear-Ratio Bridge (Fixes GTA V native downshift clutch-cutout!)
                // =============================================================
                float gearRatioCorrection = 1.0f;
                bool isBridgedGear = false;

                if (!inShiftCut)
                {
                    if (actualGear > _selectedGear)
                    {
                        // Player downshifted below GTA's current gear -> snap immediately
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

                    float overspeed = forwardSpeed - (gearTop * 1.06f);
                    if (!inShiftCut)
                    {
                        float redTarget = ComputeRedlineRpm(nowMs, (rawThrottle > 0.2f) ? 0.950f : 0.935f);
                        _virtualRpm = Lerp(_virtualRpm, redTarget, dt * 10f);
                        veh.CurrentRPM = Clamp(_virtualRpm, 0.22f, 0.96f);
                    }
                    veh.EngineTorqueMultiplier = 0.0f;

                    // Also execute queued follow-up overrun pops during high-speed downshift deceleration!
                    if (_enableBackfireEffects && _backfireIntensity > 0.05f && _pendingOverrunPops > 0 && rawThrottle < 0.45f)
                    {
                        _overrunPopTimer -= dt;
                        if (_overrunPopTimer <= 0f)
                        {
                            _pendingOverrunPops--;
                            veh.Throttle = 0.0f;
                            TriggerExhaustFlame(veh, _overrunPopScale, true);
                            _overrunPopTimer = 0.14f + (float)_rng.NextDouble() * 0.10f;
                            _overrunPopScale *= 0.84f;
                        }
                    }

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

                    // Launch Control (N -> 1 high-RPM launch boost!)
                    float launchMult = 1.0f;
                    if (_launchBoostTimer > 0f && _selectedGear == 1)
                    {
                        if (rawThrottle < 0.15f || brake > 0.20f || speedRatio > 0.94f)
                        {
                            _launchBoostTimer = 0f;
                        }
                        else
                        {
                            isLaunchActive = true;
                            _launchBoostTimer -= dt;
                            float lFrac = Clamp(_launchBoostTimer / _launchBoostDuration, 0f, 1f);
                            launchMult = 1.0f + (0.50f * _launchBoostIntensity * _launchBoostStrength * (0.4f + 0.6f * lFrac));

                            if (veh.IsOnAllWheels && speedRatio < 0.88f)
                            {
                                float extraLaunchAccel = 5.2f * _launchBoostIntensity * _launchBoostStrength * (float)Math.Pow(lFrac, 0.75f) * Clamp(rawThrottle, 0.45f, 1.0f);
                                veh.Velocity = veh.Velocity + (veh.ForwardVector * (extraLaunchAccel * dt));
                            }
                        }
                    }

                    // Combine all torque layers cleanly
                    // Bypass lowGearDamp during active downshift surge so 3->2 overtaking hits full power immediately
                    float activeLowGearDamp = (_downshiftSurgeTimer > 0f) ? 1.0f : lowGearDamp;
                    float finalTorque = powerbandMult * gearRatioCorrection * dragTorqueComp * pedalFactor * activeLowGearDamp * cruiseFactor * surgeBonus * launchMult;
                    if (isLaunchActive)
                    {
                        // During Launch Control, bypass gentle low-RPM cruise floor so N->1 launch truly rockets off the line!
                        finalTorque = Math.Max(finalTorque, 1.05f * Clamp(rawThrottle, 0.55f, 1.0f) * launchMult);
                    }
                    veh.EngineTorqueMultiplier = Clamp(finalTorque, 0.0f, 2.5f);

                    // Soft engine drag when completely off throttle near redline
                    if (_selectedGear < _maxGears && speedRatio > 0.96f && rawThrottle <= 0.08f && veh.IsOnAllWheels && forwardSpeed > 5f)
                    {
                        float gentleDrag = 0.95f * _engineBrakingStrength * dt;
                        veh.Velocity = veh.Velocity - (veh.ForwardVector * gentleDrag);
                    }

                    // High-RPM lift-off overrun backfire & queued downshift crackles
                    if (_enableBackfireEffects && _backfireIntensity > 0.05f)
                    {
                        // Track sustained hard pull before abrupt throttle lift-off
                        if (rawThrottle > 0.65f && mechRpm >= 0.72f)
                            _highThrottleHoldTime = Math.Min(_highThrottleHoldTime + dt, 2.0f);
                        else if (rawThrottle > 0.15f)
                            _highThrottleHoldTime = Math.Max(0f, _highThrottleHoldTime - dt * 2f);

                        // Abrupt high-RPM throttle lift-off -> crisp overrun pop & flame
                        if (_prevThrottle > 0.45f && rawThrottle < 0.06f && _highThrottleHoldTime >= 0.22f && mechRpm >= 0.72f && forwardSpeed > 8f && (nowMs - _lastLiftPopMs) >= 850)
                        {
                            _lastLiftPopMs = nowMs;
                            _highThrottleHoldTime = 0f;
                            veh.Throttle = 0.0f;
                            veh.CurrentRPM = Clamp(mechRpm + 0.06f, 0.80f, 0.96f);
                            float liftScale = Lerp(0.68f, 1.05f, Clamp((mechRpm - 0.72f) / 0.24f, 0f, 1f)) * _backfireIntensity;
                            TriggerExhaustFlame(veh, liftScale, false);
                            _pendingOverrunPops = Math.Max(_pendingOverrunPops, 1);
                            _overrunPopTimer = 0.16f + (float)_rng.NextDouble() * 0.09f;
                            _overrunPopScale = liftScale * 0.75f;
                        }

                        // Execute queued overrun crackle pops while decelerating at high RPM
                        if (_pendingOverrunPops > 0)
                        {
                            if (rawThrottle > 0.45f || mechRpm < 0.56f || forwardSpeed < 6f)
                            {
                                _pendingOverrunPops = 0;
                            }
                            else
                            {
                                _overrunPopTimer -= dt;
                                if (_overrunPopTimer <= 0f)
                                {
                                    _pendingOverrunPops--;
                                    veh.Throttle = 0.0f;
                                    // Brief native pop nudge on overrun
                                    if (!inShiftCut && _shiftCutTicks == 0)
                                    {
                                        veh.CurrentRPM = Clamp(Math.Max(_virtualRpm, 0.86f), 0.82f, 0.97f);
                                    }
                                    TriggerExhaustFlame(veh, _overrunPopScale, true);
                                    _overrunPopTimer = 0.14f + (float)_rng.NextDouble() * 0.11f;
                                    _overrunPopScale *= 0.82f;
                                }
                            }
                        }
                    }

                    // =============================================================
                    // Smooth, Speed-Anchored RPM + Shift Transitions + Driveline Elasticity
                    // =============================================================
                    if (inShiftCut)
                    {
                        // Preserve the 3-frame shift-cut RPM pulse for GTA's audio engine
                        _virtualRpm = Lerp(_virtualRpm, _shiftCutRpm, dt * 16f);
                    }
                    else if (_selectedGear < _maxGears && speedRatio >= 0.98f)
                    {
                        isRedline = true;
                        _upshiftBlendTimer = 0f;
                        float redTarget = ComputeRedlineRpm(nowMs, (rawThrottle > 0.15f) ? 0.948f : 0.925f);
                        _virtualRpm = Lerp(_virtualRpm, redTarget, dt * 10f);
                        veh.CurrentRPM = Clamp(_virtualRpm, 0.22f, 0.96f);
                    }
                    else if (_blipTimer > 0f)
                    {
                        _blipTimer -= dt;
                        _virtualRpm = Lerp(_virtualRpm, _blipTargetRpm, dt * 22f);
                        veh.CurrentRPM = Clamp(_virtualRpm, 0.22f, 0.95f);
                    }
                    else
                    {
                        // Organic driveline elasticity / micro tire slip: slight forward tension under hard torque,
                        // subtle unload dip when snapping off throttle at mid/high RPM.
                        float targetSlip = 0f;
                        if (finalTorque > 0.08f && t > 0.08f)
                            targetSlip = Clamp(finalTorque * t * 0.028f * gearLeverage, 0f, 0.048f);
                        else if (t <= 0.04f && mechRpm > 0.38f)
                            targetSlip = -0.014f;
                        _drivelineSlipOffset = Lerp(_drivelineSlipOffset, targetSlip, dt * 11f);

                        float targetRpm = Clamp(mechRpm + _drivelineSlipOffset, 0.20f, 0.95f);

                        // Launch Control clutch-bite RPM transition (smoothly settles from revved N RPM into 1st gear pull)
                        if (isLaunchActive)
                        {
                            float elapsed = 1.0f - Clamp(_launchBoostTimer / _launchBoostDuration, 0f, 1f);
                            float biteRpm = Lerp(_launchStartRpm * 0.90f, Math.Max(targetRpm, 0.58f), SmoothStep(0.0f, 0.45f, elapsed));
                            targetRpm = Clamp(Math.Max(targetRpm, biteRpm), 0.25f, 0.95f);
                        }
                        else if (speedRatio >= 0.88f && rawThrottle > 0.65f && nativeRpm >= 0.96f)
                        {
                            // Sync gently if a specific car's native gear tops out slightly early
                            targetRpm = Math.Max(targetRpm, 0.935f);
                        }

                        if (targetRpm >= 0.92f)
                            isRedline = true;

                        if (_upshiftBlendTimer > 0f)
                        {
                            // Realistic 0.17s ease-out flywheel RPM drop on upshift (DCT/fast-MT feel)
                            _upshiftBlendTimer -= dt;
                            float u = 1.0f - Clamp(_upshiftBlendTimer / _upshiftBlendDuration, 0f, 1f);
                            float easeOut = 1.0f - (1.0f - u) * (1.0f - u);
                            _virtualRpm = Lerp(_upshiftStartRpm, targetRpm, easeOut);
                            veh.CurrentRPM = Clamp(_virtualRpm, 0.20f, 0.955f);
                        }
                        else
                        {
                            // Tight mechanical tracking (especially on decel) so gauge & sound stay synced with speed
                            float rpmFollowRate = (targetRpm < _virtualRpm) ? 22f : 15f;
                            _virtualRpm = Lerp(_virtualRpm, targetRpm, dt * rpmFollowRate);

                            if (isBridgedGear || isLaunchActive || isLugging || actualGear != _selectedGear || nativeRpm > targetRpm + 0.04f)
                            {
                                veh.CurrentRPM = Clamp(_virtualRpm, 0.20f, 0.955f);
                            }
                            else
                            {
                                veh.CurrentRPM = Clamp(Lerp(nativeRpm, _virtualRpm, 0.82f), 0.20f, 0.955f);
                            }
                        }
                    }
                }
                _prevThrottle = rawThrottle;
            }

            _prevForwardSpeed = forwardSpeed;

            if (_showHud)
            {
                string gearStr = (_selectedGear == -1) ? "R" : (_selectedGear == 0 ? "N" : _selectedGear.ToString());
                DrawHud(Math.Abs(forwardSpeed), gearStr, Clamp(_virtualRpm, 0.18f, 1.0f), true, isRedline, isLugging, isLaunchActive, isPowerband);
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
        // Exhaust Bone Caching & Native Backfire Flame PTFX ("core" / "veh_backfire")
        // =====================================================================
        private void CacheExhaustBones(Vehicle veh)
        {
            _exhaustBones.Clear();
            if (veh == null || !veh.Exists()) return;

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

        private void TriggerExhaustFlame(Vehicle veh, float scale, bool singleRandomPipe)
        {
            if (!_enableBackfireEffects || veh == null || !veh.Exists() || _exhaustBones.Count == 0)
                return;
            if (!RequestBackfirePtfx())
                return;

            scale = Clamp(scale, 0.45f, 1.65f);

            try
            {
                if (singleRandomPipe && _exhaustBones.Count > 1)
                {
                    int boneIdx = _exhaustBones[_rng.Next(_exhaustBones.Count)];
                    Function.Call(Hash.USE_PARTICLE_FX_ASSET, "core");
                    Function.Call<bool>(
                        Hash.START_PARTICLE_FX_NON_LOOPED_ON_ENTITY_BONE,
                        "veh_backfire", veh,
                        0f, 0f, 0f,
                        0f, 0f, 0f,
                        boneIdx, scale,
                        false, false, false
                    );
                }
                else
                {
                    for (int i = 0; i < _exhaustBones.Count; i++)
                    {
                        float s = scale * (0.90f + 0.20f * (float)_rng.NextDouble());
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

        private void DrawHud(float speedMs, string gearStr, float rpm, bool isManual, bool isRedline, bool isLugging, bool isLaunchActive, bool isPowerband)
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
            else if (isRedline || rpm >= 0.91f) gearColor = Color.FromArgb(255, 255, 68, 68);
            else if (isLugging) gearColor = Color.FromArgb(255, 255, 190, 55);
            else if (gearStr == "N") gearColor = Color.FromArgb(255, 110, 215, 255);
            else if (gearStr == "R") gearColor = Color.FromArgb(255, 255, 145, 50);
            else if (!isManual) gearColor = Color.FromArgb(255, 205, 222, 240);

            var gearTxt = new TextElement(gearStr, new PointF(x + 27f, y + 5f), 0.94f, gearColor, Font.ChaletLondon, Alignment.Center, true, true);
            gearTxt.Draw();

            // Mode badge (MT / AT) under gear indicator
            Color modeColor = isManual
                ? (isLaunchActive ? Color.FromArgb(255, 76, 230, 255) : Color.FromArgb(235, 85, 225, 135))
                : Color.FromArgb(210, 155, 175, 198);
            string badgeLabel = isLaunchActive ? "LC" : modeTag;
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
            else if (isRedline || rpm >= 0.91f) barColor = Color.FromArgb(255, 255, 55, 55);
            else if (isPowerband || rpm >= 0.65f) barColor = Color.FromArgb(255, 255, 182, 48);
            else if (isLugging) barColor = Color.FromArgb(255, 230, 155, 50);

            var barFill = new ContainerElement(new PointF(barX, barY), new SizeF(barW * fillFrac, barH), barColor);
            barFill.Draw();
        }
    }
}
