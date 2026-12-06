// Windows HID plumbing (SetupAPI + hid.dll + overlapped ReadFile/WriteFile). No third-party code.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using Microsoft.Win32.SafeHandles;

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
