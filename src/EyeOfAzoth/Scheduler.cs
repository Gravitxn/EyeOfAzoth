// Turning the background helper on/off through the Windows Task Scheduler API (no child processes).
// If Windows or security software refuses, the window shows a one-line command to run by hand instead.
using System;
using System.IO;
using System.Security;

static class Scheduler
{
    public const string TaskName = "EyeOfAzoth";
    const string OldTaskName = "AzothScreen";      // before the rename
    public static string AgentPath { get { return Path.Combine(Paths.Dir, "EyeOfAzothAgent.exe"); } }

    static dynamic Root()
    {
        Type t = Type.GetTypeFromProgID("Schedule.Service");
        if (t == null) throw new InvalidOperationException("Task Scheduler isn't available.");
        dynamic svc = Activator.CreateInstance(t);
        svc.Connect();
        return svc.GetFolder("\\");
    }

    /// true = on, false = off, null = couldn't tell
    public static bool? IsOn()
    {
        try { dynamic f = Root(); try { f.GetTask(TaskName); return true; } catch { return false; } }
        catch { return null; }
    }

    public static void TurnOn()
    {
        string user = Environment.UserDomainName + "\\" + Environment.UserName;
        string start = DateTime.Now.AddMinutes(1).ToString("yyyy-MM-ddTHH:mm:ss");
        string xml =
"<?xml version=\"1.0\" encoding=\"UTF-16\"?>\n" +
"<Task version=\"1.2\" xmlns=\"http://schemas.microsoft.com/windows/2004/02/mit/task\">\n" +
"  <RegistrationInfo><Description>Eye of Azoth (for ROG Azoth): puts the day's animation on the keyboard screen and shows a low-battery warning. Runs EyeOfAzothAgent.exe; takes about a second.</Description></RegistrationInfo>\n" +
"  <Triggers>\n" +
"    <LogonTrigger><Enabled>true</Enabled><UserId>" + SecurityElement.Escape(user) + "</UserId><Delay>PT1M</Delay></LogonTrigger>\n" +
"    <TimeTrigger><Repetition><Interval>PT10M</Interval><StopAtDurationEnd>false</StopAtDurationEnd></Repetition>" +
"<StartBoundary>" + start + "</StartBoundary><Enabled>true</Enabled></TimeTrigger>\n" +
"  </Triggers>\n" +
"  <Principals><Principal id=\"Author\"><UserId>" + SecurityElement.Escape(user) + "</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>\n" +
"  <Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>" +
"<StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><StartWhenAvailable>true</StartWhenAvailable><ExecutionTimeLimit>PT10M</ExecutionTimeLimit>" +
"<AllowStartOnDemand>true</AllowStartOnDemand><Enabled>true</Enabled><Hidden>false</Hidden></Settings>\n" +
"  <Actions Context=\"Author\"><Exec><Command>\"" + SecurityElement.Escape(AgentPath) + "\"</Command><WorkingDirectory>" + SecurityElement.Escape(Paths.Dir.TrimEnd('\\')) + "</WorkingDirectory></Exec></Actions>\n" +
"</Task>";
        dynamic f = Root();
        f.RegisterTask(TaskName, xml, 6 /* create or update */, null, null, 3 /* interactive token */, null);
    }

    /// If the daily rite was begun under the old name, re-register it under the new one. Returns true if it moved.
    public static bool MigrateOldTask()
    {
        try
        {
            dynamic f = Root();
            try { f.GetTask(OldTaskName); } catch { return false; }
            if (!File.Exists(AgentPath)) return false;
            TurnOn();
            f.DeleteTask(OldTaskName, 0);
            return true;
        }
        catch { return false; }
    }

    public static void TurnOff()
    {
        dynamic f = Root();
        f.DeleteTask(TaskName, 0);
    }

    /// One line to paste into PowerShell if the app isn't allowed to do it itself.
    public static string ManualCommand(bool on)
    {
        if (!on) return "schtasks /Delete /TN " + TaskName + " /F";
        string p = AgentPath;
        string tr = p.Contains(" ") ? "'\"" + p + "\"'" : p;
        return "schtasks /Create /TN " + TaskName + " /TR " + tr + " /SC MINUTE /MO 10 /F";
    }
}
