// EyeOfAzothAgent.exe - the background helper. No window. Windows Task Scheduler starts it every
// 10 minutes (and at log-on). If the keyboard is asleep it waits for it, checking every 15 seconds
// for up to 7 minutes, without holding the keyboard in between. Then it exits.
//
//   * New day  -> upload that day's animation (once).
//   * Battery under 10% and not charging -> show the low-battery warning.
//   * Charging again, or back to 15%+    -> put the day's animation back.
//   * An upload that failed or was cut off (PC switched off, window closed) is sent again.
//   * Never more than Budget.Max writes in 24 hours, the last one kept for the battery warning.
//     After a failed try it waits an hour (10 minutes for the battery warning).
// Each run leaves a one-line note in EyeOfAzoth-helper.txt, which the window shows.
using System;
using System.IO;
using System.Threading;

static class Agent
{
    const int LowAt = 10, RecoverAt = 15;
    static readonly TimeSpan Patience = TimeSpan.FromMinutes(7);

    static int Main(string[] args)
    {
        Logger.Echo = false;
        Paths.MigrateOldFiles();
        string note = "nothing to do";
        var until = DateTime.UtcNow + Patience;
        try
        {
            while (true)
            {
                var m = OneAtATime.Take(2000);
                if (m != null)
                {
                    string r;
                    try { r = Tick(); }
                    catch (Exception e) { r = "error: " + e.Message; Logger.Write("[auto] unexpected error: " + e.Message); }
                    finally { m.ReleaseMutex(); m.Dispose(); }
                    if (r != null) { note = r; break; }       // got an answer from the keyboard
                }
                if (DateTime.UtcNow > until) { note = "keyboard didn't answer (asleep or off)"; break; }
                Thread.Sleep(15000);
            }
        }
        finally
        {
            try { File.WriteAllText(Paths.Helper, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "\t" + note); } catch { }
        }
        return 0;
    }

    /// Returns a note about what happened, or null if the keyboard couldn't be reached (try again soon).
    static string Tick()
    {
        Azoth kb;
        try { kb = Azoth.Find(); }
        catch (AzothException) { return null; }
        using (kb)
        {
            Azoth.Power? power;
            try { power = kb.Battery(); } catch (AzothException) { return null; }
            if (!power.HasValue) return null;

            var st = State.Load();
            if (!st.Allows(kb)) return "untested model: open the window and upload once to agree";
            string today = DateTime.Now.ToString("yyyy-MM-dd");
            string why;
            string todays = Schedule.For(DateTime.Now, out why);
            var p = power.Value;
            bool low = p.Percent < LowAt && !p.Charging;
            bool recovered = p.Charging || p.Percent >= RecoverAt;
            string bat = "battery " + p.Percent + "%" + (p.Charging ? " charging" : "");

            string target = null, reason = null;
            bool toBatteryMode = st.BatteryMode;
            if (low && !st.BatteryMode && File.Exists(Paths.BatteryLow))
            { target = Paths.BatteryLow; reason = bat; toBatteryMode = true; }
            else if (st.BatteryMode && recovered)
            { target = todays; reason = bat + ", back to " + why; toBatteryMode = false; }
            else if (!st.BatteryMode && st.LastDay != today)
            { target = todays; reason = (st.Uploading != "" ? "the last upload, " + st.Uploading + ", was cut off; " : "new day, ") + why; }

            if (target == null) return "checked, " + bat + ", nothing to change";
            if (!toBatteryMode && !st.BatteryMode && string.Equals(Anim.Rel(target), st.Showing, StringComparison.OrdinalIgnoreCase))
            { st.LastDay = today; st.Save(); return "today's animation is already on"; }
            if ((DateTime.UtcNow - st.LastFail.ToUniversalTime()).TotalMinutes < (toBatteryMode ? 10 : 60)) return "waiting a while after a failed upload";
            if (!Budget.Allows(toBatteryMode)) { Logger.Write("[auto] skipped (" + reason + "): write limit reached for now"); return "write limit reached"; }

            byte[] data = File.ReadAllBytes(target);
            string problem = Anim.Problem(data);
            if (problem != null)
            {
                Logger.Write("[auto] can't use " + Anim.Rel(target) + ": " + problem);
                st.LastDay = today; st.Save();
                return "bad file " + Anim.Rel(target);
            }
            Logger.Write("[auto] uploading " + Anim.Rel(target) + " (" + reason + ")");
            Budget.Spend("auto upload " + Anim.Rel(target), toBatteryMode);
            st.UploadStarting(Anim.Rel(target));
            var sw = System.Diagnostics.Stopwatch.StartNew();
            try
            {
                kb.Upload(data, null);
                st.UploadDone(Anim.Rel(target), toBatteryMode);
                Logger.Write(string.Format("[auto] done in {0:0.0} s", sw.Elapsed.TotalSeconds));
                return "uploaded " + Anim.Rel(target);
            }
            catch (AzothException e)
            {
                st.LastFail = DateTime.UtcNow; st.Save();
                Logger.Write("[auto] upload failed: " + e.Message + " Will try again in an hour.");
                return "upload failed";
            }
        }
    }
}
