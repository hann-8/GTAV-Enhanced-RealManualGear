using System;
using System.Drawing;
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
        // Settings
        private bool _enabled = true;
        private bool _useMph = false;
        private bool _showHud = true;
        private bool _playShiftSound = true;
        private float _hudX = 1110f;
        private float _hudY = 585f;
        private float _engineBrakingStrength = 1.0f;
        private float _luggingStrength = 0.85f;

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

        // Runtime state
        private Vehicle _lastVeh = null;
        private int _origHighGear = 6;
        private int _selectedGear = 1;      // -1 = R, 0 = N, 1..N = Forward gears
        private int _maxGears = 6;
        private float _flatMaxVel = 45f;    // m/s (real GTA fInitialDriveMaxFlatVel)
        private float _virtualRpm = 0.22f;
        private float _blipTimer = 0f;
        private float _blipTargetRpm = 0.65f;
        private int _upshiftLatchTicks = 0;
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
                    else if (k.Equals("HudX", StringComparison.OrdinalIgnoreCase))
                        float.TryParse(v, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out _hudX);
                    else if (k.Equals("HudY", StringComparison.OrdinalIgnoreCase))
                        float.TryParse(v, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out _hudY);
                    else if (k.Equals("EngineBrakingStrength", StringComparison.OrdinalIgnoreCase))
                        float.TryParse(v, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out _engineBrakingStrength);
                    else if (k.Equals("LuggingStrength", StringComparison.OrdinalIgnoreCase))
                        float.TryParse(v, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out _luggingStrength);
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

        // Exact GTA V physical gear top speed (m/s)
        private float GetGearTopSpeed(int gear, int maxGears, float flatMaxVel)
        {
            if (gear <= 0) return 14f;
            if (gear >= maxGears) return (flatMaxVel / GetGearRatio(maxGears, maxGears)) * 1.20f;
            return flatMaxVel / GetGearRatio(gear, maxGears);
        }

        private int GuessGearForSpeed(float forwardSpeed, int maxGears, float flatMaxVel)
        {
            if (forwardSpeed < -0.8f) return -1;
            if (forwardSpeed < 2.0f) return 1;
            for (int g = 1; g <= maxGears; g++)
            {
                if (forwardSpeed <= GetGearTopSpeed(g, maxGears, flatMaxVel) * 0.85f)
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

        private void HandleToggleKey()
        {
            bool down = Game.IsKeyPressed(_toggleKey);
            if (down && !_wasToggleKeyDown)
            {
                _enabled = !_enabled;
                if (!_enabled)
                {
                    RestoreVehicle(_lastVeh);
                    Notification.PostTicker("~y~手动挡已关闭~s~ (已恢复自动挡，按 " + _toggleKey + " 开启)", false);
                }
                else
                {
                    if (_lastVeh != null && _lastVeh.Exists())
                    {
                        float fwd = Vector3.Dot(_lastVeh.Velocity, _lastVeh.ForwardVector);
                        _selectedGear = GuessGearForSpeed(fwd, _maxGears, _flatMaxVel);
                    }
                    Notification.PostTicker("~g~手动挡已开启~s~ (手柄 A升 / X降，按 " + _toggleKey + " 关闭)", false);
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
                }
                return;
            }

            // Detect vehicle change
            if (_lastVeh == null || _lastVeh.Handle != veh.Handle)
            {
                RestoreVehicle(_lastVeh);
                _lastVeh = veh;

                int initGears = veh.HandlingData.InitialDriveGears;
                int curHigh = veh.HighGear;
                _origHighGear = ClampInt(curHigh > 0 ? curHigh : (initGears > 0 ? initGears : 6), 4, 8);
                _maxGears = _origHighGear;

                // Read true GTA flat velocity in m/s (InitialDriveMaxFlatVelocity is in m/s)
                float flatV = veh.HandlingData.InitialDriveMaxFlatVelocity;
                float est = Function.Call<float>(Hash.GET_VEHICLE_ESTIMATED_MAX_SPEED, veh);
                if (flatV > 100f) flatV = flatV / 3.6f; // Guard just in case
                if (flatV < 25f) flatV = est * 0.85f;
                // Account for EMS / Turbo tuning bump if est > flatV / topRatio
                float topRatio = GetGearRatio(_maxGears, _maxGears);
                float estFlat = est * topRatio;
                _flatMaxVel = Clamp(Math.Max(flatV, estFlat * 0.96f), 32f, 95f);

                float curFwd = Vector3.Dot(veh.Velocity, veh.ForwardVector);
                _selectedGear = GuessGearForSpeed(curFwd, _maxGears, _flatMaxVel);
                _virtualRpm = Clamp(veh.CurrentRPM, 0.2f, 0.95f);
                _blipTimer = 0f;
                _upshiftLatchTicks = 0;
            }

            if (!_enabled)
                return;

            float dt = Clamp(Game.LastFrameTime, 0.001f, 0.05f);
            float forwardSpeed = Vector3.Dot(veh.Velocity, veh.ForwardVector);

            // Disable conflicting controller actions while driving in manual mode
            bool usingGamepad = (Game.LastInputMethod == InputMethod.GamePad);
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

            // Read Shift Up / Shift Down inputs (both keyboard and controller, zero RPM gate!)
            bool kbUpDown = Game.IsKeyPressed(_shiftUpKey);
            bool kbDnDown = Game.IsKeyPressed(_shiftDownKey);
            bool kbUpPressed = kbUpDown && !_wasShiftUpKeyDown;
            bool kbDnPressed = kbDnDown && !_wasShiftDownKeyDown;
            _wasShiftUpKeyDown = kbUpDown;
            _wasShiftDownKeyDown = kbDnDown;

            bool padUpPressed = usingGamepad && Game.IsControlJustPressed((Control)_shiftUpButton);
            bool padDnPressed = usingGamepad && Game.IsControlJustPressed((Control)_shiftDownButton);

            int nowMs = Game.GameTime;
            bool canShift = (nowMs - _lastShiftTimeMs) >= 65;

            if (canShift && (kbUpPressed || padUpPressed))
            {
                if (_selectedGear < _maxGears)
                {
                    int prev = _selectedGear;
                    _selectedGear++;
                    _lastShiftTimeMs = nowMs;
                    _blipTimer = 0f;
                    _upshiftLatchTicks = 4; // Force GTA CTransmission to latch into the higher gear immediately
                    PlayShiftClick();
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
                    PlayShiftClick();

                    if (_selectedGear >= 1 && prev > _selectedGear && forwardSpeed > 3.0f)
                    {
                        float newTop = GetGearTopSpeed(_selectedGear, _maxGears, _flatMaxVel);
                        float targetRpm = Clamp(0.24f + 0.76f * (forwardSpeed / newTop), 0.45f, 1.0f);
                        _blipTargetRpm = Clamp(targetRpm + 0.14f, 0.55f, 1.0f);
                        _blipTimer = 0.14f;
                    }
                }
            }

            // Apply realistic, fun, forgiving manual gearbox physics
            bool isRedline = false;
            bool isLugging = false;

            if (_selectedGear == 0)
            {
                // NEUTRAL (N): Free standstill revving
                Game.DisableControlThisFrame(Control.VehicleAccelerate);
                float gas = Game.GetDisabledControlValueNormalized(Control.VehicleAccelerate);

                if (forwardSpeed < 0.35f)
                    Game.DisableControlThisFrame(Control.VehicleBrake);

                veh.HighGear = 1;
                veh.CurrentGear = 0;
                veh.NextGear = 0;
                veh.Clutch = 0.0f;
                veh.EngineTorqueMultiplier = 0.0f;

                if (gas > 0.05f)
                {
                    _virtualRpm = Lerp(_virtualRpm, 1.0f, dt * (5.8f * gas));
                    if (_virtualRpm >= 0.97f)
                    {
                        float osc = (float)Math.Sin(nowMs * 0.085);
                        _virtualRpm = 0.96f + 0.04f * osc;
                        isRedline = true;
                    }
                }
                else
                {
                    _virtualRpm = Lerp(_virtualRpm, 0.20f, dt * 3.8f);
                }

                veh.CurrentRPM = Clamp(_virtualRpm, 0.20f, 1.0f);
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
                    Game.SetControlValueNormalized(Control.VehicleBrake, gas);
                    float revSpeed = Math.Max(0f, -forwardSpeed);
                    float revRpm = Clamp(0.22f + (revSpeed / 14f) * 0.72f + gas * 0.10f, 0.22f, 0.98f);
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
                float throttle = Game.GetControlValueNormalized(Control.VehicleAccelerate);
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

                // 1) HARD-LOCK HighGear = _selectedGear so GTA V NEVER auto-upshifts past our chosen gear!
                veh.HighGear = _selectedGear;

                // Read GTA's real gear BEFORE we write it, to know if GTA tried to pull it down
                int actualGear = veh.CurrentGear;
                float nativeRpm = veh.CurrentRPM;

                // Force GTA to stay in _selectedGear
                veh.CurrentGear = _selectedGear;
                veh.NextGear = _selectedGear;
                veh.Clutch = 1.0f;

                // If user just upshifted early (green/yellow) and GTA hadn't latched yet, help latch cleanly
                if (_upshiftLatchTicks > 0)
                {
                    _upshiftLatchTicks--;
                    if (actualGear < _selectedGear && forwardSpeed > 2.0f)
                    {
                        veh.CurrentGear = _selectedGear;
                        veh.NextGear = _selectedGear;
                    }
                }

                float gearTop = GetGearTopSpeed(_selectedGear, _maxGears, _flatMaxVel);
                float speedRatio = Math.Max(0f, forwardSpeed) / gearTop;

                // Case A: LOW GEAR AT HIGH SPEED (Over-rev / Redline + Smooth Engine Braking)
                // Triggered either by real GTA native redline OR overspeeding past gearTop
                if (_selectedGear < _maxGears && (forwardSpeed > gearTop * 0.99f))
                {
                    isRedline = true;
                    float overspeed = forwardSpeed - gearTop;
                    float bounce = ((nowMs / 44) % 2 == 0) ? 1.0f : 0.945f;

                    if (overspeed > gearTop * 0.04f)
                    {
                        // Downshifted into low gear at high speed -> screaming redline + smooth engine braking!
                        _virtualRpm = 0.98f + 0.02f * (float)Math.Sin(nowMs * 0.09);
                        veh.CurrentRPM = Clamp(_virtualRpm, 0.95f, 1.0f);
                        veh.EngineTorqueMultiplier = 0.0f;

                        if (veh.IsOnAllWheels)
                        {
                            float baseDecel = (2.2f + overspeed * 0.42f) * _engineBrakingStrength;
                            float decel = Clamp(baseDecel, 1.8f, 11.0f);
                            float newFwd = Math.Max(gearTop, forwardSpeed - decel * dt);
                            veh.Velocity = veh.Velocity - (veh.ForwardVector * (forwardSpeed - newFwd));
                        }
                    }
                    else
                    {
                        // Holding redline at gear top speed: fun rat-tat-tat limiter bounce!
                        if (throttle > 0.1f)
                        {
                            _virtualRpm = bounce;
                            veh.CurrentRPM = bounce;
                            veh.EngineTorqueMultiplier = 0.15f;
                        }
                        else
                        {
                            _virtualRpm = Lerp(_virtualRpm, Clamp(nativeRpm, 0.25f, 0.96f), dt * 6f);
                            veh.EngineTorqueMultiplier = 1.0f;
                            if (veh.IsOnAllWheels && forwardSpeed > 5f)
                            {
                                veh.Velocity = veh.Velocity - (veh.ForwardVector * (1.2f * _engineBrakingStrength * dt));
                            }
                        }
                    }
                }
                else
                {
                    // Case B: NORMAL & FORGIVING HIGH-GEAR LOW-SPEED DRIVING
                    float mechRpm = 0.20f + 0.78f * Clamp(speedRatio, 0f, 1.0f);

                    // Only apply gentle lugging when genuinely in a tall gear at very low speed
                    // (NEVER punishes normal green/yellow upshifts!)
                    if (_selectedGear >= 3 && speedRatio < 0.30f)
                    {
                        isLugging = (throttle > 0.15f);
                        float lowFrac = Clamp(speedRatio / 0.30f, 0f, 1f);
                        float baseMin = Clamp(0.48f - (_selectedGear - 3) * 0.09f, 0.20f, 0.48f);
                        float effectiveMin = Lerp(1.0f, baseMin, Clamp(_luggingStrength, 0f, 1.5f));
                        float torqueMult = effectiveMin + (1.0f - effectiveMin) * lowFrac;

                        veh.EngineTorqueMultiplier = Clamp(torqueMult, 0.18f, 1.0f);

                        // Keep RPM genuinely low & deep during heavy lugging
                        float targetRpm = Clamp(mechRpm + throttle * 0.05f, 0.22f, 0.48f);
                        _virtualRpm = Lerp(_virtualRpm, targetRpm, dt * 10f);
                        veh.CurrentRPM = _virtualRpm;
                    }
                    else
                    {
                        // Full crisp power! NEVER choke native engine acceleration!
                        veh.EngineTorqueMultiplier = 1.0f;

                        // If downshift rev-match blip is active, spike RPM cleanly
                        if (_blipTimer > 0f)
                        {
                            _blipTimer -= dt;
                            _virtualRpm = Lerp(_virtualRpm, _blipTargetRpm, dt * 18f);
                            veh.CurrentRPM = Clamp(_virtualRpm, 0.22f, 1.0f);
                        }
                        else
                        {
                            // Let GTA V's real physics RPM shine! (Never force it down below real RPM,
                            // which prevents cars from ever getting stuck in yellow below GTA's shift point!)
                            float targetRpm = Math.Max(nativeRpm, mechRpm);
                            if (_selectedGear == 1 && forwardSpeed < 6.0f)
                                targetRpm = Math.Max(targetRpm, 0.20f + throttle * 0.45f);
                            if (targetRpm >= 0.94f)
                                isRedline = true;

                            _virtualRpm = Lerp(_virtualRpm, targetRpm, dt * 14f);
                            // Only write CurrentRPM if GTA dropped gear or we're smoothing; otherwise let native audio breathe!
                            if (actualGear != _selectedGear)
                            {
                                veh.CurrentRPM = Clamp(mechRpm + throttle * 0.06f, 0.22f, 0.99f);
                            }
                        }
                    }
                }
            }

            if (_showHud)
            {
                DrawHud(veh, Math.Abs(forwardSpeed), isRedline, isLugging);
            }
        }

        private void DrawHud(Vehicle veh, float speedMs, bool isRedline, bool isLugging)
        {
            float displaySpeed = _useMph ? (speedMs * 2.23694f) : (speedMs * 3.6f);
            string unit = _useMph ? "MPH" : "KM/H";
            string gearStr = (_selectedGear == -1) ? "R" : (_selectedGear == 0 ? "N" : _selectedGear.ToString());
            float rpm = Clamp(veh.CurrentRPM, 0.15f, 1.0f);

            float x = _hudX;
            float y = _hudY;
            float w = 148f;
            float h = 76f;

            var bg = new ContainerElement(new PointF(x, y), new SizeF(w, h), Color.FromArgb(165, 14, 16, 20));
            bg.Draw();

            Color gearColor = Color.White;
            if (isRedline || rpm >= 0.92f) gearColor = Color.FromArgb(255, 255, 65, 65);
            else if (isLugging) gearColor = Color.FromArgb(255, 255, 190, 55);
            else if (_selectedGear == 0) gearColor = Color.FromArgb(255, 110, 215, 255);
            else if (_selectedGear == -1) gearColor = Color.FromArgb(255, 255, 145, 50);

            var gearTxt = new TextElement(gearStr, new PointF(x + 26f, y + 6f), 0.95f, gearColor, Font.ChaletLondon, Alignment.Center, true, true);
            gearTxt.Draw();

            var spdTxt = new TextElement(((int)Math.Round(displaySpeed)).ToString(), new PointF(x + 96f, y + 8f), 0.68f, Color.White, Font.ChaletLondon, Alignment.Center, true, true);
            spdTxt.Draw();

            var unitTxt = new TextElement(unit, new PointF(x + 96f, y + 38f), 0.28f, Color.FromArgb(200, 190, 198, 210), Font.ChaletLondon, Alignment.Center, false, false);
            unitTxt.Draw();

            float barX = x + 10f;
            float barY = y + 58f;
            float barW = w - 20f;
            float barH = 8f;

            var barBg = new ContainerElement(new PointF(barX, barY), new SizeF(barW, barH), Color.FromArgb(180, 45, 50, 58));
            barBg.Draw();

            float fillFrac = Clamp((rpm - 0.18f) / 0.82f, 0.02f, 1.0f);
            Color barColor = Color.FromArgb(255, 70, 210, 120);
            if (rpm >= 0.90f) barColor = Color.FromArgb(255, 255, 55, 55);
            else if (rpm >= 0.72f) barColor = Color.FromArgb(255, 255, 180, 45);
            else if (isLugging) barColor = Color.FromArgb(255, 230, 155, 50);

            var barFill = new ContainerElement(new PointF(barX, barY), new SizeF(barW * fillFrac, barH), barColor);
            barFill.Draw();
        }
    }
}
