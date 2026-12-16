using System;
using System.Windows.Forms;
using GTA;
using GTA.Native;
using GTA.UI;

public class SoundSwap : Script
{
    private static readonly string[,] Sounds = new string[,]
    {
        { "st37lfa",         "Lexus LFA 4.8L V10" },
        { "aq68lam52v10",    "Audi R8 / Huracan 5.2L V10" },
        { "ta007toy2ur",     "Lexus LC 500 5.0L V8" },
        { "aq91hellcatv8",   "Dodge Hellcat 6.2L SC V8" },
        { "aq10nisvr38dett", "Nissan GT-R 3.8T V6" },
        { "aston59v12",      "Aston Martin 5.9L V12" },
        { "aq98amgm279",     "AMG / Maybach 6.0T V12" },
        { "aq67merm177",     "AMG M177 4.0T V8" },
        { "s63b44",          "BMW S63 4.4T V8" },
        { "aq70bmws58",      "BMW S58 3.0T I6" },
        { "ea825",           "Audi RS 4.0T V8" },
        { "audiea855",       "Audi RS3 2.5T I5" }
    };

    private int _index = 0;
    private int _lastAutoVehHandle = 0;

    public SoundSwap()
    {
        Tick += OnTick;
        KeyDown += OnKeyDown;
    }

    private void ApplySound(Vehicle veh, string audioHash, string label)
    {
        if (veh == null || !veh.Exists()) return;
        Function.Call(Hash.FORCE_USE_AUDIO_GAME_OBJECT, veh, audioHash);
        Notification.PostTicker("~g~Engine Sound: ~w~" + label + " ~b~(" + audioHash + ")", false);
    }

    private void OnTick(object sender, EventArgs e)
    {
        Ped player = Game.Player.Character;
        if (player == null || !player.Exists() || !player.IsInVehicle()) return;

        Vehicle veh = player.CurrentVehicle;
        if (veh == null || !veh.Exists()) return;

        // Auto-apply Lexus LFA V10 sound to vanilla sedan "asea"
        if (veh.Handle != _lastAutoVehHandle && veh.Model == VehicleHash.Asea)
        {
            _lastAutoVehHandle = veh.Handle;
            ApplySound(veh, "st37lfa", "Lexus LFA 4.8L V10 [Asea Auto]");
        }
    }

    private void OnKeyDown(object sender, KeyEventArgs e)
    {
        if (e.KeyCode != Keys.F9) return;

        Ped player = Game.Player.Character;
        if (player == null || !player.Exists() || !player.IsInVehicle()) return;

        Vehicle veh = player.CurrentVehicle;
        if (veh == null || !veh.Exists()) return;

        if (e.Shift)
        {
            _index = 0;
        }

        string hash = Sounds[_index, 0];
        string label = Sounds[_index, 1];
        ApplySound(veh, hash, label);
        _index = (_index + 1) % Sounds.GetLength(0);
    }
}
