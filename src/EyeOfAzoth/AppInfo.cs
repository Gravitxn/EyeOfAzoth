// Name and version, shown by Windows in each program's Properties > Details.
using System.Reflection;

#if AGENT
[assembly: AssemblyTitle("Eye of Azoth background helper (for ROG Azoth)")]
#elif CONSOLE
[assembly: AssemblyTitle("Eye of Azoth console (for ROG Azoth)")]
#elif CHECK
[assembly: AssemblyTitle("AzothCheck, read-only keyboard check (for ROG Azoth)")]
#else
[assembly: AssemblyTitle("Eye of Azoth (for ROG Azoth)")]
#endif
[assembly: AssemblyProduct("Eye of Azoth")]
[assembly: AssemblyCompany("Gravitxn")]
[assembly: AssemblyCopyright("Copyright (c) 2026 Gravitxn. MIT licence.")]
[assembly: AssemblyVersion(AppInfo.Version + ".0")]
[assembly: AssemblyFileVersion(AppInfo.Version + ".0")]

static class AppInfo { public const string Version = "0.9.0"; }
