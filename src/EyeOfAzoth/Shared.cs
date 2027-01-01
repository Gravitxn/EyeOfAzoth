// Shared by the window (EyeOfAzoth.exe), the console menu and the background helper (EyeOfAzothAgent.exe):
// paths, logging, the write budget, the daily schedule and the helper's memory.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading;

static class Paths
{
    public static readonly string Dir = AppDomain.CurrentDomain.BaseDirectory;
    public static string Animations { get { return Path.Combine(Dir, "animations"); } }
    public static string Log { get { return Path.Combine(Dir, "EyeOfAzoth-log.txt"); } }
    public static string Writes { get { return Path.Combine(Dir, "EyeOfAzoth-writes.txt"); } }
    /// One count of writes for every copy of the app on this Windows account.
    public static string SharedWrites
    {
        get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "EyeOfAzoth", "writes.txt"); }
    }
    public static string State { get { return Path.Combine(Dir, "EyeOfAzoth-state.txt"); } }
    public static string Schedule { get { return Path.Combine(Animations, "schedule.txt"); } }
    public static string BatteryLow { get { return Path.Combine(Animations, "system", "battery_low.bin"); } }
    public static string Helper { get { return Path.Combine(Dir, "EyeOfAzoth-helper.txt"); } }

    /// Before the rename the app was called AzothScreen: carry its files over once.
    public static void MigrateOldFiles()
    {
        foreach (var n in new[] { "log", "writes", "state", "helper" })
        {
            try
            {
                string old = Path.Combine(Dir, "AzothScreen-" + n + ".txt"), now = Path.Combine(Dir, "EyeOfAzoth-" + n + ".txt");
                if (File.Exists(old) && !File.Exists(now)) File.Move(old, now);
            }
            catch { }
        }
    }
}

static class Logger
{
    public static bool Echo = true;
    public static void Write(string s)
    {
        if (Echo) Console.WriteLine(s);
        try
        {
            // keep the log from growing forever: trim to the last ~2000 lines when it passes 400 KB
            var fi = new FileInfo(Paths.Log);
            if (fi.Exists && fi.Length > 400 * 1024)
            {
                var lines = File.ReadAllLines(Paths.Log);
                File.WriteAllLines(Paths.Log, lines.Skip(Math.Max(0, lines.Length - 2000)));
            }
            File.AppendAllText(Paths.Log, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "  " + s + Environment.NewLine);
        }
        catch { }
    }
}

/// Only one program talks to the keyboard at a time.
static class OneAtATime
{
    public static Mutex Take(int waitMs)
    {
        var m = new Mutex(false, @"Local\EyeOfAzoth-keyboard");
        try { if (m.WaitOne(waitMs)) return m; }
        catch (AbandonedMutexException) { return m; }
        m.Dispose();
        return null;
    }
}

/// Protects the keyboard's memory: at most N writes in any 24 hours, from any program and any copy of the app.
/// The last one is kept back for the low-battery warning.
static class Budget
{
    public const int Max = 8;
    public static bool Allows(bool batteryWarning) { return Used() < (batteryWarning ? Max : Max - 1); }

    /// The shared count, plus whatever this folder counted for itself (versions before 0.9.1 did).
    public static int Used() { return Count(Paths.SharedWrites) + Count(Paths.Writes); }

    static int Count(string file)
    {
        for (int attempt = 0; ; attempt++)
        {
            try
            {
                int n = 0;
                using (var r = new StreamReader(new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.ReadWrite)))
                    for (string line; (line = r.ReadLine()) != null; )
                    {
                        DateTime d;
                        if (DateTime.TryParse(line.Split('\t')[0], CultureInfo.InvariantCulture, DateTimeStyles.RoundtripKind, out d)
                            && d.ToUniversalTime() > DateTime.UtcNow.AddHours(-24)) n++;
                    }
                return n;
            }
            catch (FileNotFoundException) { return 0; }
            catch (DirectoryNotFoundException) { return 0; }
            catch (Exception)
            {
                if (attempt >= 3) return Max;      // can't tell how many there were: allow none
                Thread.Sleep(50);
            }
        }
    }

    /// Call just before a write, while holding the keyboard. Checks the limit again, because another
    /// program may have used the last one since the button was clicked.
    public static void Spend(string what, bool batteryWarning = false)
    {
        if (!Allows(batteryWarning)) throw new AzothException("The write limit for the last 24 hours has been reached. Nothing was sent. Try again later.");
        string line = DateTime.UtcNow.ToString("o", CultureInfo.InvariantCulture) + "\t" + what + Environment.NewLine;
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(Paths.SharedWrites));
            File.AppendAllText(Paths.SharedWrites, line);
        }
        catch (Exception) { File.AppendAllText(Paths.Writes, line); }      // at least count it for this copy
    }
}

static class Anim
{
    /// The file must be: u16 frames, u16 duration x frames, then 6656 bytes x frames.
    public static string Problem(byte[] d)
    {
        if (d.Length < 2 + 2 + 6656) return "file is too small";
        int frames = d[0] | (d[1] << 8);
        if (frames < 1 || frames > 196) return "frame count " + frames + " is outside 1-196";
        long expect = 2 + 2L * frames + 6656L * frames;
        if (d.Length != expect) return "size is " + d.Length + " bytes, expected " + expect;
        for (int i = 0; i < frames; i++) { int ms = d[2 + 2 * i] | (d[3 + 2 * i] << 8); if (ms == 0) return "frame " + (i + 1) + " has a 0 ms duration"; }
        return null;
    }

    public static string Rel(string path)
    {
        string root = Paths.Animations.TrimEnd('\\', '/') + Path.DirectorySeparatorChar;
        return path.StartsWith(root, StringComparison.OrdinalIgnoreCase) ? path.Substring(root.Length) : Path.GetFileName(path);
    }
}

/// Which animation belongs to which day.
static class Schedule
{
    static readonly DateTime Epoch = new DateTime(2026, 12, 7);
    const string Default =
        "# Eye of Azoth schedule.\r\n" +
        "# Special days: MM-DD = file (inside the animations folder). They win over the rotation.\r\n" +
        "# If a file is missing, that day just uses the rotation.\r\n" +
        "01-01 = special/new_year.bin\r\n" +
        "12-25 = special/christmas.bin\r\n" +
        "#\r\n" +
        "# Every other day rotates through the .bin files directly inside the animations folder,\r\n" +
        "# in name order (files starting with 00_ are tests and are skipped).\r\n";

    public static Dictionary<string, string> Specials()
    {
        var map = new Dictionary<string, string>();
        try
        {
            if (!File.Exists(Paths.Schedule)) { Directory.CreateDirectory(Paths.Animations); File.WriteAllText(Paths.Schedule, Default); }
            foreach (var raw in File.ReadAllLines(Paths.Schedule))
            {
                var line = raw.Trim();
                if (line.Length == 0 || line.StartsWith("#")) continue;
                int eq = line.IndexOf('=');
                if (eq < 0) continue;
                map[line.Substring(0, eq).Trim()] = line.Substring(eq + 1).Trim();
            }
        }
        catch { }
        return map;
    }

    public static List<string> Rotation()
    {
        if (!Directory.Exists(Paths.Animations)) return new List<string>();
        return Directory.GetFiles(Paths.Animations, "*.bin", SearchOption.TopDirectoryOnly)
            .Where(f => !Path.GetFileName(f).StartsWith("00_"))
            .OrderBy(f => Path.GetFileName(f), StringComparer.OrdinalIgnoreCase).ToList();
    }

    /// Full path of the animation for that day (null if there's nothing to show), plus why.
    public static string For(DateTime day, out string why)
    {
        string key = day.ToString("MM-dd", CultureInfo.InvariantCulture);
        string special;
        if (Specials().TryGetValue(key, out special))
        {
            string p = Path.Combine(Paths.Animations, special.Replace('/', Path.DirectorySeparatorChar));
            if (File.Exists(p)) { why = "special day " + key; return p; }
        }
        var rot = Rotation();
        if (rot.Count == 0) { why = "no animations found"; return null; }
        int idx = (int)(((day.Date - Epoch).Days % rot.Count + rot.Count) % rot.Count);
        why = "rotation " + (idx + 1) + " of " + rot.Count;
        return rot[idx];
    }
}

/// What the helper remembers between runs (a small key=value file).
class State
{
    public string LastDay = "";      // yyyy-MM-dd of the day whose animation was last put on
    public string Showing = "";      // animations-relative path of the last upload
    public bool BatteryMode;         // the low-battery warning is up
    public DateTime LastFail = DateTime.MinValue;
    public string Uploading = "";    // set while an upload runs; still set afterwards = it was cut off

    public string Accepted = "";     // untested models the owner has agreed to try (USB product IDs)
    public bool Allows(Azoth kb) { return !kb.Untested || Accepted.Split(',').Contains(kb.Pid.ToString("X4")); }
    public void Accept(Azoth kb) { Accepted = (Accepted + "," + kb.Pid.ToString("X4")).Trim(','); Save(); }

    /// Call just before an upload. From here until UploadDone the keyboard's stored animation is incomplete,
    /// so forget what was on it: if the upload fails or is cut off, the helper sends the day's animation again.
    public void UploadStarting(string rel)
    {
        Uploading = rel; Showing = ""; LastDay = ""; BatteryMode = false;
        Save();
    }

    public void UploadDone(string rel, bool batteryMode)
    {
        Uploading = ""; Showing = rel; BatteryMode = batteryMode; LastDay = DateTime.Now.ToString("yyyy-MM-dd");
        Save();
    }

    public static State Load()
    {
        var s = new State();
        try
        {
            if (!File.Exists(Paths.State)) return s;
            foreach (var line in File.ReadAllLines(Paths.State))
            {
                int eq = line.IndexOf('=');
                if (eq < 0) continue;
                string k = line.Substring(0, eq).Trim(), v = line.Substring(eq + 1).Trim();
                if (k == "last_day") s.LastDay = v;
                else if (k == "showing") s.Showing = v;
                else if (k == "battery_mode") s.BatteryMode = v == "1";
                else if (k == "accepted") s.Accepted = v;
                else if (k == "uploading") s.Uploading = v;
                else if (k == "last_fail") DateTime.TryParse(v, CultureInfo.InvariantCulture, DateTimeStyles.RoundtripKind, out s.LastFail);
            }
        }
        catch { }
        return s;
    }

    public void Save()
    {
        File.WriteAllLines(Paths.State, new[] {
            "last_day=" + LastDay, "showing=" + Showing, "battery_mode=" + (BatteryMode ? "1" : "0"), "uploading=" + Uploading, "accepted=" + Accepted,
            "last_fail=" + LastFail.ToString("o", CultureInfo.InvariantCulture) });
    }
}
