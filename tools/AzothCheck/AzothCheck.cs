// AzothCheck - milestone 0 of AzothScreen (for ROG Azoth).
// READ-ONLY: lists the keyboard's USB HID interfaces and asks for two things:
//   12 00  -> firmware version
//   12 01  -> battery level
// Those are the ONLY two commands this program can send (see ALLOWED below).
// It never changes settings, the screen, or firmware.
// Results are shown on screen and saved to AzothCheck-report.txt next to this exe.
//
// Protocol notes: OpenAzoth docs/PROTOCOL.md (MIT) and azoth-scope (MIT).
// Not affiliated with or endorsed by ASUS.

using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using Microsoft.Win32.SafeHandles;

static class AzothCheck
{
    const ushort ASUS_VID = 0x0B05;
    static readonly Dictionary<ushort, string> KNOWN = new Dictionary<ushort, string> {
        { 0x1A83, "original ROG Azoth (M701), USB cable" },
        { 0x1A85, "original ROG Azoth (M701), its own 2.4 GHz receiver" },
        { 0x1ACE, "ROG Omni receiver" },
        { 0x1C24, "ROG Azoth X, USB cable" },
        { 0x1C25, "ROG Azoth X, 2.4 GHz receiver" },
    };
    // The complete list of commands this program is able to send.
    static readonly byte[][] ALLOWED = { new byte[] { 0x12, 0x00 }, new byte[] { 0x12, 0x01 } };

    static StringBuilder log = new StringBuilder();
    static void Say(string s = "") { Console.WriteLine(s); log.AppendLine(s); }

    static int Main()
    {
        Console.Title = "AzothCheck (read-only)";
        Say("AzothCheck - read-only check for ROG Azoth  (" + DateTime.Now.ToString("yyyy-MM-dd HH:mm") + ")");
        Say("Windows: " + Environment.OSVersion + (Environment.Is64BitOperatingSystem ? " 64-bit" : ""));
        Say(new string('-', 70));
        try { Run(); }
        catch (Exception e) { Say("ERROR: " + e); }
        Say(new string('-', 70));
        try
        {
            string dir = AppDomain.CurrentDomain.BaseDirectory;
            string path = Path.Combine(dir, "AzothCheck-report.txt");
            File.WriteAllText(path, log.ToString());
            Console.WriteLine("Saved report to: " + path);
        }
        catch (Exception e) { Console.WriteLine("Could not save report: " + e.Message); }
        Console.WriteLine("Press Enter to close.");
        Console.ReadLine();
        return 0;
    }

    class Iface
    {
        public string Path; public ushort Pid; public ushort Version;
        public ushort UsagePage, Usage; public int InLen, OutLen, FeatLen;
        public string Product; public List<byte> OutIds = new List<byte>();
    }

    static void Run()
    {
        var list = new List<Iface>();
        foreach (string p in Native.EnumerateHidPaths())
        {
            string lp = p.ToLowerInvariant();
            if (!lp.Contains("vid_0b05")) continue;
            var f = Describe(p);
            if (f != null && f.Pid != 0) list.Add(f);
        }
        if (list.Count == 0)
        {
            Say("No ASUS HID devices found. Is the keyboard on and its receiver plugged in?");
            return;
        }
        Say("ASUS HID interfaces found: " + list.Count);
        foreach (var f in list)
        {
            string known; KNOWN.TryGetValue(f.Pid, out known);
            Say(string.Format("  PID {0:X4} {1} | page {2:X4} usage {3:X2} | in {4} out {5} feat {6} | out IDs [{7}] | \"{8}\"",
                f.Pid, known != null ? "(" + known + ")" : "(unknown)", f.UsagePage, f.Usage, f.InLen, f.OutLen, f.FeatLen,
                string.Join(",", f.OutIds.ConvertAll(b => b.ToString())), f.Product));
            Say("      " + Tail(f.Path));
        }
        Say();
        var ctrl = list.FindAll(f => f.UsagePage == 0xFF00 && f.OutLen > 0 && KNOWN.ContainsKey(f.Pid));
        if (ctrl.Count == 0)
        {
            Say("No control channel (usage page FF00) found, so nothing was asked. Please send this report to Claude.");
            return;
        }
        foreach (var c in ctrl)
        {
            Say(string.Format("Control channel candidate: PID {0:X4}, page FF00, out length {1}", c.Pid, c.OutLen));
            var ids = c.OutIds.Count > 0 ? c.OutIds : new List<byte> { 0 };
            if (ids.Count != 1) Say("  (more than one report ID: " + ids.Count + ", trying each)");
            foreach (byte id in ids) Query(c, id);
        }
    }

    static string Tail(string p)
    {
        int i = p.IndexOf("vid_", StringComparison.OrdinalIgnoreCase);
        return i >= 0 ? p.Substring(i) : p;
    }

    static Iface Describe(string path)
    {
        using (var h = Native.Open(path, false))
        {
            if (h.IsInvalid) return null;
            var f = new Iface { Path = path };
            var attr = new Native.HIDD_ATTRIBUTES(); attr.Size = Marshal.SizeOf(attr);
            if (Native.HidD_GetAttributes(h, ref attr)) { f.Pid = attr.ProductID; f.Version = attr.VersionNumber; if (attr.VendorID != ASUS_VID) return null; }
            var sb = new StringBuilder(256);
            if (Native.HidD_GetProductString(h, sb, 512)) f.Product = sb.ToString();
            IntPtr pp;
            if (Native.HidD_GetPreparsedData(h, out pp))
            {
                try
                {
                    Native.HIDP_CAPS caps;
                    if (Native.HidP_GetCaps(pp, out caps) == Native.HIDP_STATUS_SUCCESS)
                    {
                        f.UsagePage = caps.UsagePage; f.Usage = caps.Usage;
                        f.InLen = caps.InputReportByteLength; f.OutLen = caps.OutputReportByteLength; f.FeatLen = caps.FeatureReportByteLength;
                        f.OutIds = Native.OutputReportIds(pp, caps);
                    }
                }
                finally { Native.HidD_FreePreparsedData(pp); }
            }
            return f;
        }
    }

    static void Query(Iface c, byte id)
    {
        using (var h = Native.Open(c.Path, true))
        {
            if (h.IsInvalid) { Say("  Could not open the control channel for talking (error " + Marshal.GetLastWin32Error() + ")."); return; }
            Say("  Report ID " + id + ":");
            byte[] ver = Ask(h, c, id, ALLOWED[0]);
            if (ver == null) Say("    firmware: no reply");
            else
            {
                Say("    firmware reply: " + Hex(ver, 16));
                if (ver.Length >= 15)
                {
                    uint v1 = BitConverter.ToUInt32(ver, 4), v2 = BitConverter.ToUInt32(ver, 11);
                    bool wireless = c.Pid != 0x1A83 && c.Pid != 0x1C24;
                    if (wireless) { Say("    receiver firmware: " + Fmt(v1)); Say("    keyboard firmware: " + Fmt(v2)); }
                    else Say("    keyboard firmware: " + Fmt(v1));
                    Say("    profiles: " + ver[8] + ", current profile: " + ver[10]);
                }
            }
            byte[] bat = Ask(h, c, id, ALLOWED[1]);
            if (bat == null) Say("    battery: no reply");
            else
            {
                Say("    battery reply: " + Hex(bat, 16));
                if (bat.Length > 8 && bat[5] <= 100) Say("    battery: " + bat[5] + "%" + (bat[8] == 1 ? " (charging)" : ""));
            }
        }
    }

    static string Fmt(uint v) { return string.Format("{0:x}.{1:x2}.{2:x2}", (v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF); }

    static string Hex(byte[] b, int n)
    {
        var s = new StringBuilder();
        for (int i = 0; i < Math.Min(n, b.Length); i++) s.Append(b[i].ToString("X2")).Append(' ');
        return s.ToString().TrimEnd();
    }

    // Sends one allowed command and waits up to 1.5 s for a reply that echoes it.
    // Returns the reply WITHOUT the report-ID byte, or null.
    static byte[] Ask(SafeFileHandle h, Iface c, byte id, byte[] cmd)
    {
        bool ok = false;
        foreach (var a in ALLOWED) if (a.Length == cmd.Length && a[0] == cmd[0] && a[1] == cmd[1]) ok = true;
        if (!ok) throw new InvalidOperationException("Refusing to send a command that is not on the read-only list.");

        var buf = new byte[c.OutLen];
        buf[0] = id;
        Array.Copy(cmd, 0, buf, 1, cmd.Length);
        if (!Native.Write(h, buf)) { Say("    write failed (error " + Marshal.GetLastWin32Error() + ")"); return null; }
        var deadline = DateTime.UtcNow.AddMilliseconds(1500);
        while (DateTime.UtcNow < deadline)
        {
            var r = Native.Read(h, c.InLen > 0 ? c.InLen : 65, 300);
            if (r == null) continue;
            if (r.Length < 3) continue;
            var body = new byte[r.Length - 1];
            Array.Copy(r, 1, body, 0, body.Length);
            if (body[0] == 0xFF && body[1] == 0xAA) { Say("    keyboard rejected " + cmd[0].ToString("X2") + " " + cmd[1].ToString("X2") + " (FF AA)"); return null; }
            if (body[0] == cmd[0] && body[1] == cmd[1]) return body;
        }
        return null;
    }
}

static class Native
{
    public const int HIDP_STATUS_SUCCESS = 0x00110000;
    const uint GENERIC_READ = 0x80000000, GENERIC_WRITE = 0x40000000;
    const uint FILE_SHARE_READ = 1, FILE_SHARE_WRITE = 2, OPEN_EXISTING = 3, FILE_FLAG_OVERLAPPED = 0x40000000;
    const int DIGCF_PRESENT = 2, DIGCF_DEVICEINTERFACE = 0x10;
    const int ERROR_IO_PENDING = 997;

    [StructLayout(LayoutKind.Sequential)]
    public struct HIDD_ATTRIBUTES { public int Size; public ushort VendorID, ProductID, VersionNumber; }

    [StructLayout(LayoutKind.Sequential)]
    public struct HIDP_CAPS
    {
        public ushort Usage, UsagePage, InputReportByteLength, OutputReportByteLength, FeatureReportByteLength;
        [MarshalAs(UnmanagedType.ByValArray, SizeConst = 17)] public ushort[] Reserved;
        public ushort NumberLinkCollectionNodes, NumberInputButtonCaps, NumberInputValueCaps, NumberInputDataIndices,
            NumberOutputButtonCaps, NumberOutputValueCaps, NumberOutputDataIndices,
            NumberFeatureButtonCaps, NumberFeatureValueCaps, NumberFeatureDataIndices;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct SP_DEVICE_INTERFACE_DATA { public int cbSize; public Guid InterfaceClassGuid; public int Flags; public IntPtr Reserved; }

    [DllImport("hid.dll")] static extern void HidD_GetHidGuid(out Guid g);
    [DllImport("hid.dll", SetLastError = true)] public static extern bool HidD_GetAttributes(SafeFileHandle h, ref HIDD_ATTRIBUTES a);
    [DllImport("hid.dll", CharSet = CharSet.Unicode)] public static extern bool HidD_GetProductString(SafeFileHandle h, StringBuilder b, int len);
    [DllImport("hid.dll")] public static extern bool HidD_GetPreparsedData(SafeFileHandle h, out IntPtr pp);
    [DllImport("hid.dll")] public static extern bool HidD_FreePreparsedData(IntPtr pp);
    [DllImport("hid.dll")] public static extern int HidP_GetCaps(IntPtr pp, out HIDP_CAPS caps);
    [DllImport("hid.dll")] static extern int HidP_GetButtonCaps(int reportType, byte[] caps, ref ushort len, IntPtr pp);
    [DllImport("hid.dll")] static extern int HidP_GetValueCaps(int reportType, byte[] caps, ref ushort len, IntPtr pp);

    [DllImport("setupapi.dll", SetLastError = true)] static extern IntPtr SetupDiGetClassDevs(ref Guid g, IntPtr e, IntPtr hwnd, int flags);
    [DllImport("setupapi.dll", SetLastError = true)] static extern bool SetupDiEnumDeviceInterfaces(IntPtr set, IntPtr info, ref Guid g, int idx, ref SP_DEVICE_INTERFACE_DATA d);
    [DllImport("setupapi.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool SetupDiGetDeviceInterfaceDetail(IntPtr set, ref SP_DEVICE_INTERFACE_DATA d, IntPtr detail, int size, out int req, IntPtr info);
    [DllImport("setupapi.dll")] static extern bool SetupDiDestroyDeviceInfoList(IntPtr set);

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern SafeFileHandle CreateFile(string name, uint access, uint share, IntPtr sa, uint disp, uint flags, IntPtr tmpl);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool WriteFile(SafeFileHandle h, IntPtr b, int n, out int written, IntPtr o);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadFile(SafeFileHandle h, IntPtr b, int n, out int read, IntPtr o);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetOverlappedResult(SafeFileHandle h, IntPtr o, out int n, bool wait);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool CancelIoEx(SafeFileHandle h, IntPtr o);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr CreateEvent(IntPtr sa, bool manual, bool initial, string name);
    [DllImport("kernel32.dll", SetLastError = true)] static extern uint WaitForSingleObject(IntPtr h, uint ms);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool CloseHandle(IntPtr h);

    public static IEnumerable<string> EnumerateHidPaths()
    {
        Guid g; HidD_GetHidGuid(out g);
        IntPtr set = SetupDiGetClassDevs(ref g, IntPtr.Zero, IntPtr.Zero, DIGCF_PRESENT | DIGCF_DEVICEINTERFACE);
        var result = new List<string>();
        try
        {
            for (int i = 0; ; i++)
            {
                var d = new SP_DEVICE_INTERFACE_DATA(); d.cbSize = Marshal.SizeOf(d);
                if (!SetupDiEnumDeviceInterfaces(set, IntPtr.Zero, ref g, i, ref d)) break;
                int req;
                SetupDiGetDeviceInterfaceDetail(set, ref d, IntPtr.Zero, 0, out req, IntPtr.Zero);
                IntPtr buf = Marshal.AllocHGlobal(req);
                try
                {
                    Marshal.WriteInt32(buf, IntPtr.Size == 8 ? 8 : 6);   // cbSize of SP_DEVICE_INTERFACE_DETAIL_DATA_W
                    if (SetupDiGetDeviceInterfaceDetail(set, ref d, buf, req, out req, IntPtr.Zero))
                        result.Add(Marshal.PtrToStringUni(new IntPtr(buf.ToInt64() + 4)));
                }
                finally { Marshal.FreeHGlobal(buf); }
            }
        }
        finally { SetupDiDestroyDeviceInfoList(set); }
        return result;
    }

    public static SafeFileHandle Open(string path, bool readWrite)
    {
        return CreateFile(path, readWrite ? (GENERIC_READ | GENERIC_WRITE) : 0, FILE_SHARE_READ | FILE_SHARE_WRITE,
            IntPtr.Zero, OPEN_EXISTING, readWrite ? FILE_FLAG_OVERLAPPED : 0, IntPtr.Zero);
    }

    public static List<byte> OutputReportIds(IntPtr pp, HIDP_CAPS caps)
    {
        var ids = new List<byte>();
        const int HidP_Output = 1, CAP_SIZE = 72;   // HIDP_BUTTON_CAPS / HIDP_VALUE_CAPS are 72 bytes; ReportID at offset 2
        ushort n = caps.NumberOutputValueCaps;
        if (n > 0)
        {
            var b = new byte[n * CAP_SIZE];
            if (HidP_GetValueCaps(HidP_Output, b, ref n, pp) == HIDP_STATUS_SUCCESS)
                for (int i = 0; i < n; i++) if (!ids.Contains(b[i * CAP_SIZE + 2])) ids.Add(b[i * CAP_SIZE + 2]);
        }
        n = caps.NumberOutputButtonCaps;
        if (n > 0)
        {
            var b = new byte[n * CAP_SIZE];
            if (HidP_GetButtonCaps(HidP_Output, b, ref n, pp) == HIDP_STATUS_SUCCESS)
                for (int i = 0; i < n; i++) if (!ids.Contains(b[i * CAP_SIZE + 2])) ids.Add(b[i * CAP_SIZE + 2]);
        }
        return ids;
    }

    // Overlapped I/O with unmanaged buffers, so nothing moves while Windows is using it.
    static readonly int OV_SIZE = Marshal.SizeOf(typeof(NativeOverlapped));

    public static bool Write(SafeFileHandle h, byte[] data)
    {
        IntPtr ev = CreateEvent(IntPtr.Zero, true, false, null);
        IntPtr buf = Marshal.AllocHGlobal(data.Length);
        IntPtr ov = Marshal.AllocHGlobal(OV_SIZE);
        try
        {
            Marshal.Copy(data, 0, buf, data.Length);
            Marshal.StructureToPtr(new NativeOverlapped { EventHandle = ev }, ov, false);
            int n;
            if (!WriteFile(h, buf, data.Length, out n, ov))
            {
                if (Marshal.GetLastWin32Error() != ERROR_IO_PENDING) return false;
                if (WaitForSingleObject(ev, 1000) != 0) { CancelIoEx(h, ov); GetOverlappedResult(h, ov, out n, true); return false; }
                if (!GetOverlappedResult(h, ov, out n, false)) return false;
            }
            return n == data.Length;
        }
        finally { Marshal.FreeHGlobal(ov); Marshal.FreeHGlobal(buf); CloseHandle(ev); }
    }

    public static byte[] Read(SafeFileHandle h, int len, uint timeoutMs)
    {
        IntPtr ev = CreateEvent(IntPtr.Zero, true, false, null);
        IntPtr buf = Marshal.AllocHGlobal(len);
        IntPtr ov = Marshal.AllocHGlobal(OV_SIZE);
        try
        {
            Marshal.StructureToPtr(new NativeOverlapped { EventHandle = ev }, ov, false);
            int n;
            if (!ReadFile(h, buf, len, out n, ov))
            {
                if (Marshal.GetLastWin32Error() != ERROR_IO_PENDING) return null;
                if (WaitForSingleObject(ev, timeoutMs) != 0) { CancelIoEx(h, ov); GetOverlappedResult(h, ov, out n, true); return null; }
                if (!GetOverlappedResult(h, ov, out n, false)) return null;
            }
            if (n <= 0) return null;
            var r = new byte[n];
            Marshal.Copy(buf, r, 0, n);
            return r;
        }
        finally { Marshal.FreeHGlobal(ov); Marshal.FreeHGlobal(buf); CloseHandle(ev); }
    }
}
