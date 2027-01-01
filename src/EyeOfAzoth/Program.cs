// EyeOfAzothConsole (for ROG Azoth) - the text-menu version, kept for testing. Status, built-in animations, uploads,
// and switching the automatic daily animations on or off.
// Every write asks you to type YES, is logged, and counts towards the 24-hour write limit.
using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;

static class Program
{
    const string TaskName = Scheduler.TaskName;

    static int Main()
    {
        Console.Title = "Eye of Azoth console (for ROG Azoth)";
        Console.OutputEncoding = Encoding.UTF8;
        Paths.MigrateOldFiles();
        Logger.Write("---- Eye of Azoth console opened ----");
        var lockHandle = OneAtATime.Take(15000);
        if (lockHandle == null) { Logger.Write("The background helper is busy uploading. Try again in a couple of minutes."); Pause(); return 0; }
        Azoth kb = null;
        try
        {
            kb = Azoth.Find();
            Logger.Write("Connected: " + kb.Model + " (PID " + kb.Pid.ToString("X4") + "), " + kb.Chunk + " bytes per packet");
            kb.WaitAwake(); Status(kb);
            while (true)
            {
                Console.WriteLine();
                Console.WriteLine("  1  Status (read-only)");
                Console.WriteLine("  2  Show a built-in animation (0-5)");
                Console.WriteLine("  3  Upload one of our animations now");
                Console.WriteLine("  4  Today's animation and the schedule (read-only)");
                Console.WriteLine("  5  Turn ON automatic daily animations + battery warning");
                Console.WriteLine("  6  Turn OFF automatic daily animations");
                Console.WriteLine("  0  Quit");
                Console.Write("Choose: ");
                string c = (Console.ReadLine() ?? "").Trim();
                if (c == "0" || c == "") break;
                try
                {
                    if (c == "1" || c == "2" || c == "3") kb.WaitAwake();
                    if (c == "1") Status(kb);
                    else if (c == "2") Preset(kb);
                    else if (c == "3") UploadMenu(kb);
                    else if (c == "4") ShowSchedule();
                    else if (c == "5") AutoOn();
                    else if (c == "6") AutoOff();
                }
                catch (AzothAsleep e) { Logger.Write(e.Message); }
                catch (AzothException e) { Logger.Write("PROBLEM: " + e.Message); }
            }
        }
        catch (AzothAsleep e) { Logger.Write(e.Message); Pause(); }
        catch (AzothException e) { Logger.Write("PROBLEM: " + e.Message); Pause(); }
        catch (Exception e) { Logger.Write("UNEXPECTED ERROR: " + e); Pause(); }
        finally
        {
            if (kb != null) kb.Dispose();
            lockHandle.ReleaseMutex(); lockHandle.Dispose();
        }
        return 0;
    }

    static void Pause() { Console.WriteLine("Press Enter to close."); Console.ReadLine(); }

    static string Content(int v)
    {
        if (v < 0) return "unknown (no reply)";
        if (v <= 5) return "built-in animation " + v;
        if (v == 6) return "an uploaded custom image/animation";
        return "unknown code " + v;
    }

    static void Status(Azoth kb)
    {
        Logger.Write("Firmware: " + kb.Firmware());
        var p = kb.Battery();
        if (p.HasValue)
            Logger.Write(string.Format("Battery: {0}%{1}, about {2:0.00} V, keyboard's own low-battery warning at {3}",
                p.Value.Percent, p.Value.Charging ? " (charging)" : "", p.Value.Millivolts / 1000.0,
                p.Value.LowWarn == 0 ? "off" : p.Value.LowWarn + "%"));
        Logger.Write("Screen is showing: " + Content(kb.ScreenContent()));
        var st = State.Load();
        if (st.Showing != "") Logger.Write("Last uploaded: " + st.Showing + (st.BatteryMode ? " (battery warning mode)" : ""));
        Logger.Write("Automatic daily animations: " + (TaskExists() ? "ON" : "OFF"));
        Logger.Write("Writes in the last 24 hours: " + Budget.Used() + " of " + Budget.Max + " allowed");
    }

    static bool Confirm(string what)
    {
        int used = Budget.Used();
        if (!Budget.Allows(false))
        {
            Logger.Write("Not allowed: " + used + " writes already in the last 24 hours (limit " + Budget.Max + ", one kept for the low-battery warning). This protects the keyboard's memory. Try again later.");
            return false;
        }
        Console.WriteLine();
        Console.WriteLine("This will " + what + ".");
        Console.Write("Type YES to go ahead: ");
        bool ok = (Console.ReadLine() ?? "").Trim() == "YES";
        if (!ok) Logger.Write("Cancelled.");
        return ok;
    }

    static bool Agreed(Azoth kb)
    {
        if (State.Load().Allows(kb)) return true;
        Console.WriteLine();
        Console.WriteLine("UNTESTED KEYBOARD: " + kb.UntestedWarning);
        Console.Write("Type YES to try it anyway: ");
        if ((Console.ReadLine() ?? "").Trim() != "YES") { Logger.Write("Cancelled."); return false; }
        State.Load().Accept(kb);
        Logger.Write("Agreed to try an untested model: " + kb.Model);
        return true;
    }

    static void Preset(Azoth kb)
    {
        Console.Write("Which built-in animation (0-5)? ");
        int i;
        if (!int.TryParse((Console.ReadLine() ?? "").Trim(), out i) || i < 0 || i > 5) { Console.WriteLine("Please enter a number from 0 to 5."); return; }
        if (!Confirm("switch the screen to built-in animation " + i + " (your uploaded animation stays stored)")) return;
        if (!Agreed(kb)) return;
        Budget.Spend("preset " + i);
        kb.ShowPreset(i);
        var st = State.Load(); st.LastDay = DateTime.Now.ToString("yyyy-MM-dd"); st.Save();   // the helper leaves it until tomorrow
        Logger.Write("Done: showing built-in animation " + i + ". Screen now reports: " + Content(kb.ScreenContent()));
    }

    static void UploadMenu(Azoth kb)
    {
        string folder = Paths.Animations;
        var files = Directory.Exists(folder)
            ? Directory.GetFiles(folder, "*.bin", SearchOption.AllDirectories).OrderBy(f => f, StringComparer.OrdinalIgnoreCase).ToList()
            : new System.Collections.Generic.List<string>();
        if (files.Count == 0) { Console.WriteLine("No .bin files found in " + folder); return; }
        for (int i = 0; i < files.Count; i++) Console.WriteLine(string.Format("  {0,2}  {1}", i + 1, Anim.Rel(files[i])));
        Console.Write("Which one? ");
        int k;
        if (!int.TryParse((Console.ReadLine() ?? "").Trim(), out k) || k < 1 || k > files.Count) { Console.WriteLine("That isn't on the list."); return; }
        string path = files[k - 1];
        byte[] data = File.ReadAllBytes(path);
        string problem = Anim.Problem(data);
        if (problem != null) { Logger.Write("Not uploading " + Anim.Rel(path) + ": " + problem); return; }
        int frames = data[0] | (data[1] << 8);
        int ms = 0; for (int i = 0; i < frames; i++) ms += data[2 + 2 * i] | (data[3 + 2 * i] << 8);
        int packets = (data.Length + kb.Chunk - 1) / kb.Chunk;
        string warn = kb.ScreenContent() == 6 ? " It replaces the custom animation stored on the keyboard now." : "";
        if (!Confirm(string.Format("upload {0} ({1} frames, {2:0.0} s loop, {3} packets, about {4} s) to the keyboard's custom slot.{5}",
            Anim.Rel(path), frames, ms / 1000.0, packets, Math.Max(1, packets / 260), warn))) return;
        if (!Agreed(kb)) return;
        Budget.Spend("upload " + Anim.Rel(path));
        var sw = Stopwatch.StartNew();
        Logger.Write("Uploading " + Anim.Rel(path) + " ...");
        var st = State.Load(); st.UploadStarting(Anim.Rel(path));
        kb.Upload(data, (i, n) => Console.Write("\r  sent " + i + " / " + n + " packets   "));
        Console.WriteLine();
        st.UploadDone(Anim.Rel(path), false);
        Logger.Write(string.Format("Done in {0:0.0} s. Screen now reports: {1}", sw.Elapsed.TotalSeconds, Content(kb.ScreenContent())));
    }

    static void ShowSchedule()
    {
        string why;
        for (int d = 0; d < 7; d++)
        {
            var day = DateTime.Now.Date.AddDays(d);
            string f = Schedule.For(day, out why);
            Console.WriteLine(string.Format("  {0:ddd dd MMM}  {1}  ({2})", day, f == null ? "-" : Anim.Rel(f), why));
        }
        Console.WriteLine("  Rotation: " + Schedule.Rotation().Count + " animations. Special days and notes are in animations\\schedule.txt");
    }

    // ---- Windows Task Scheduler (via its API; prints a command if Windows refuses) ----
    static bool TaskExists() { return Scheduler.IsOn() == true; }

    static void AutoOn()
    {
        if (!File.Exists(Scheduler.AgentPath)) { Logger.Write("EyeOfAzothAgent.exe is missing from " + Paths.Dir); return; }
        Console.Write("Type YES to turn on automatic daily animations: ");
        if ((Console.ReadLine() ?? "").Trim() != "YES") { Logger.Write("Cancelled."); return; }
        try { Scheduler.TurnOn(); Logger.Write("Automatic daily animations turned ON."); }
        catch (Exception e) { Logger.Write("Windows didn't allow it (" + e.Message.Trim() + "). Paste this into PowerShell instead:"); Console.WriteLine("  " + Scheduler.ManualCommand(true)); }
    }

    static void AutoOff()
    {
        try { Scheduler.TurnOff(); Logger.Write("Automatic daily animations turned OFF."); }
        catch (Exception e) { Logger.Write("Windows didn't allow it (" + e.Message.Trim() + "). Paste this into PowerShell instead:"); Console.WriteLine("  " + Scheduler.ManualCommand(false)); }
    }
}
