// The ROG Azoth control channel: finding it, and the ONLY commands this app can send.
// Protocol notes: OpenAzoth docs/PROTOCOL.md (MIT) and azoth-scope (MIT). Not affiliated with ASUS.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
using Microsoft.Win32.SafeHandles;

class AzothException : Exception { public AzothException(string m) : base(m) { } }
/// The keyboard answered "no" (FF AA). Often temporary: it does this while asleep or busy.
class AzothRejected : AzothException { public AzothRejected(string m) : base(m) { } }
/// It's there but not answering, which nearly always means it's asleep. Not a fault.
class AzothAsleep : AzothException { public AzothAsleep() : base("The keyboard seems to be asleep. Press a key on it, then try again.") { } }

class Azoth : IDisposable
{
    public static readonly Dictionary<ushort, string> Models = new Dictionary<ushort, string> {
        { 0x1A83, "ROG Azoth (M701), USB cable" },
        { 0x1A85, "ROG Azoth (M701), 2.4 GHz receiver" },
        { 0x1ACE, "ROG Azoth via ROG Omni receiver" },
        { 0x1C24, "ROG Azoth X, USB cable" },
        { 0x1C25, "ROG Azoth X, 2.4 GHz receiver" },
    };

    // Models nobody has confirmed with this app yet. Reading is fine; the first write needs the owner's OK.
    static readonly HashSet<ushort> Unconfirmed = new HashSet<ushort> { 0x1ACE, 0x1C24, 0x1C25 };
    public bool Untested { get { return Unconfirmed.Contains(Pid); } }
    public string UntestedWarning { get { return Model + " hasn't been tested with Eye of Azoth. It probably works the same way, but nobody has confirmed it, and an upload replaces the animation stored on the keyboard."; } }

    // Every command family this program can send. Anything else is refused before it reaches the keyboard.
    //   12 00 firmware (read)   12 01 battery (read)   21 00 what's on screen (read)
    //   61 00 pick a built-in animation   61 01/02/03 upload + show an animation
    static readonly byte[][] Allowed = {
        new byte[] { 0x12, 0x00 }, new byte[] { 0x12, 0x01 }, new byte[] { 0x21, 0x00 },
        new byte[] { 0x61, 0x00 }, new byte[] { 0x61, 0x01 }, new byte[] { 0x61, 0x02 }, new byte[] { 0x61, 0x03 },
    };

    public ushort Pid;
    public string Model;
    SafeFileHandle h;
    int outLen, inLen;
    byte reportId;
    public int Chunk { get { return outLen - 1 - 4; } }   // payload minus "61 02 rr rr"

    /// The keyboard can show up more than once (cable and receiver together). Use the first connection that answers.
    public static Azoth Find()
    {
        var all = Connections();
        if (all.Count == 1) return all[0];
        Azoth pick = null;
        foreach (var a in all)
        {
            try { if (a.Battery().HasValue) { pick = a; break; } }
            catch (AzothException) { }
        }
        if (pick == null) pick = all[0];          // nobody answered: probably asleep
        foreach (var a in all) if (a != pick) a.Dispose();
        return pick;
    }

    static List<Azoth> Connections()
    {
        var found = new List<Azoth>();
        string openProblem = null;
        foreach (string p in Native.EnumerateHidPaths())
        {
            if (p.IndexOf("vid_0b05", StringComparison.OrdinalIgnoreCase) < 0) continue;
            using (var q = Native.Open(p, false))
            {
                if (q.IsInvalid) continue;
                var a = new Native.HIDD_ATTRIBUTES(); a.Size = Marshal.SizeOf(a);
                if (!Native.HidD_GetAttributes(q, ref a) || !Models.ContainsKey(a.ProductID)) continue;
                IntPtr pp; if (!Native.HidD_GetPreparsedData(q, out pp)) continue;
                try
                {
                    Native.HIDP_CAPS caps;
                    if (Native.HidP_GetCaps(pp, out caps) != Native.HIDP_STATUS_SUCCESS) continue;
                    if (caps.UsagePage != 0xFF00 || caps.OutputReportByteLength < 16) continue;
                    var ids = Native.OutputReportIds(pp, caps);
                    var dev = new Azoth
                    {
                        Pid = a.ProductID, Model = Models[a.ProductID],
                        outLen = caps.OutputReportByteLength, inLen = caps.InputReportByteLength,
                        reportId = ids.Count > 0 ? ids[0] : (byte)0
                    };
                    dev.h = Native.Open(p, true);
                    if (dev.h.IsInvalid) { openProblem = "Found the keyboard but couldn't open it (is another app using it?). Error " + Marshal.GetLastWin32Error(); dev.Dispose(); continue; }
                    found.Add(dev);
                }
                finally { Native.HidD_FreePreparsedData(pp); }
            }
        }
        if (found.Count > 0) return found;
        throw new AzothException(openProblem ?? "Keyboard not found. Is it switched on, with the receiver or cable plugged in?");
    }

    public void Dispose() { if (h != null) h.Dispose(); }

    static void Guard(byte[] cmd)
    {
        foreach (var a in Allowed) if (cmd.Length >= 2 && cmd[0] == a[0] && cmd[1] == a[1]) return;
        throw new AzothException("Refused to send a command that isn't on this app's allowed list.");
    }

    void Drain()
    {
        for (int i = 0; i < 20; i++) if (Native.Read(h, inLen, 1) == null) break;
    }

    /// Send one command and wait for the keyboard to echo its first `match` bytes. Returns the reply body.
    public byte[] Cmd(byte[] cmd, int match = 2, int timeoutMs = 1500, int tries = 1)
    {
        Guard(cmd);
        var buf = new byte[outLen];
        buf[0] = reportId;
        Array.Copy(cmd, 0, buf, 1, Math.Min(cmd.Length, outLen - 1));
        for (int attempt = 0; attempt < tries; attempt++)
        {
            if (!Native.Write(h, buf)) throw new AzothException("Writing to the keyboard failed (error " + Marshal.GetLastWin32Error() + ").");
            var deadline = DateTime.UtcNow.AddMilliseconds(timeoutMs);
            while (DateTime.UtcNow < deadline)
            {
                var r = Native.Read(h, inLen, 200);
                if (r == null || r.Length < 1 + match) continue;
                if (r[1] == 0xFF && r[2] == 0xAA) throw new AzothRejected("The keyboard rejected command " + cmd[0].ToString("X2") + " " + cmd[1].ToString("X2") + ".");
                bool ok = true;
                for (int i = 0; i < match; i++) if (r[1 + i] != cmd[i]) { ok = false; break; }
                if (!ok) continue;
                var body = new byte[r.Length - 1];
                Array.Copy(r, 1, body, 0, body.Length);
                return body;
            }
        }
        return null;
    }

    // ---- reads ----
    public string Firmware()
    {
        var r = Cmd(new byte[] { 0x12, 0x00 });
        if (r == null || r.Length < 15) return "(no reply)";
        Func<uint, string> f = v => string.Format("{0:x}.{1:x2}.{2:x2}", (v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF);
        uint v1 = BitConverter.ToUInt32(r, 4), v2 = BitConverter.ToUInt32(r, 11);
        return (Pid == 0x1A83 || Pid == 0x1C24) ? "keyboard " + f(v1) : "keyboard " + f(v2) + ", receiver " + f(v1);
    }

    public struct Power { public int Percent; public bool Charging; public int LowWarn; public int Millivolts; }
    public Power? Battery()
    {
        var r = Cmd(new byte[] { 0x12, 0x01 });
        if (r == null || r.Length < 13 || r[5] > 100) return null;
        return new Power { Percent = r[5], Charging = r[8] == 1, LowWarn = r[9], Millivolts = r[11] | (r[12] << 8) };
    }

    /// 0-5 = built-in animation, 6 = an uploaded image/animation (OpenAzoth: parseOledAnimation = r[4])
    public int ScreenContent()
    {
        var r = Cmd(new byte[] { 0x21, 0x00 });
        return (r == null || r.Length < 5) ? -1 : r[4];
    }

    /// Gives a sleeping keyboard about 10 seconds to wake up. Call it before anything a person asked for.
    public void WaitAwake()
    {
        try { if (CmdPatient(new byte[] { 0x12, 0x01 }, 2, 1500, 3) != null) return; }
        catch (AzothRejected) { }
        throw new AzothAsleep();
    }

    // ---- writes ----
    public void ShowPreset(int index)
    {
        if (index < 0 || index > 5) throw new AzothException("Built-in animations are numbered 0 to 5.");
        if (CmdPatient(new byte[] { 0x61, 0x00, 0x00, 0x00, (byte)index }, 2, 1500, 1) == null) throw new AzothException("No reply to the preset command.");
    }

    static readonly int[] Pauses = { 250, 500, 1000, 2000, 3000, 3000 };

    /// Like Cmd, but if the keyboard says "no" it waits a moment and sends the same packet again (about 10 s in all).
    /// Safe to repeat: every upload packet carries its own number.
    byte[] CmdPatient(byte[] cmd, int match, int timeoutMs, int tries)
    {
        for (int k = 0; ; k++)
        {
            try { return Cmd(cmd, match, timeoutMs, tries); }
            catch (AzothRejected)
            {
                if (k >= Pauses.Length) throw;
                System.Threading.Thread.Sleep(Pauses[k]);
                Drain();
            }
        }
    }

    /// 61 01 <n> / 61 02 <remaining> <chunk> x n (each acked) / 61 03
    public void Upload(byte[] data, Action<int, int> progress)
    {
        int chunk = Chunk;
        int n = (data.Length + chunk - 1) / chunk;
        Drain();
        if (CmdPatient(new byte[] { 0x61, 0x01, 0, 0, (byte)n, (byte)(n >> 8), (byte)(n >> 16), (byte)(n >> 24) }, 2, 3000, 1) == null)
            throw new AzothException("The keyboard didn't accept the start of the upload.");
        for (int i = 0; i < n; i++)
        {
            int rem = n - 1 - i;
            int len = Math.Min(chunk, data.Length - i * chunk);
            var pkt = new byte[4 + chunk];
            pkt[0] = 0x61; pkt[1] = 0x02; pkt[2] = (byte)rem; pkt[3] = (byte)(rem >> 8);
            Array.Copy(data, i * chunk, pkt, 4, len);
            if (CmdPatient(pkt, 4, 1500, 3) == null)
                throw new AzothException("Upload stopped at packet " + (i + 1) + " of " + n + " (no reply after 3 tries). If the screen looks wrong, pick a built-in animation (option 2) or try the upload again.");
            if (progress != null && ((i & 15) == 0 || i == n - 1)) progress(i + 1, n);
        }
        if (CmdPatient(new byte[] { 0x61, 0x03, 0x00, 0x00 }, 2, 3000, 1) == null)
            throw new AzothException("All data sent, but the keyboard didn't confirm the 'show' step.");
    }
}
