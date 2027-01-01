// Eye of Azoth (for ROG Azoth) - the window. Unofficial; not affiliated with or endorsed by ASUS.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Windows.Forms;

static class GuiMain
{
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();

    [STAThread]
    static int Main(string[] args)
    {
        try { if (Environment.OSVersion.Platform == PlatformID.Win32NT) SetProcessDPIAware(); } catch { }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Logger.Echo = false;
        Paths.MigrateOldFiles();
        using (var g = Graphics.FromHwnd(IntPtr.Zero)) Theme.K = g.DpiX / 96f;
        if (args.Length >= 3 && args[2] == "--k150") Theme.K = 1.5f;      // layout checks only
        var form = new MainForm();
        if (Array.IndexOf(args, "--demo") >= 0) form.Demo = true;      // layout checks only
        string snap = args.Length >= 2 && args[0] == "--snapshot" ? args[1] : null;
        if (snap != null)
            form.Shown += (s, e) =>
            {
                var t = new Timer { Interval = 2500 };
                t.Tick += (s2, e2) => { t.Stop(); var bmp = new Bitmap(form.Width, form.Height); using (var gg = Graphics.FromImage(bmp)) gg.CopyFromScreen(form.Location, Point.Empty, form.Size); bmp.Save(snap); Application.Exit(); };
                t.Start();
            };
        Application.Run(form);
        return 0;
    }
}

/// Plays one animation, pixel-sharp, scaled to fill the space it's given.
class PreviewBox : Control
{
    public List<Bitmap> Frames = new List<Bitmap>();
    public List<int> Durations = new List<int>();
    public bool ShowGuides = true;
    int index;
    readonly Timer timer = new Timer();

    public PreviewBox()
    {
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
        BackColor = Theme.Panel;
        timer.Tick += (s, e) => { if (Frames.Count == 0) return; index = (index + 1) % Frames.Count; timer.Interval = Math.Max(20, Durations[index]); Invalidate(); };
    }

    public void Show(byte[] data)
    {
        timer.Stop();
        foreach (var b in Frames) b.Dispose();
        Frames.Clear(); Durations.Clear(); index = 0;
        if (data != null && Anim.Problem(data) == null)
        {
            int n = data[0] | (data[1] << 8);
            for (int i = 0; i < n; i++) Durations.Add(data[2 + 2 * i] | (data[3 + 2 * i] << 8));
            int off = 2 + 2 * n;
            for (int i = 0; i < n; i++) Frames.Add(Decode(data, off + i * 6656));
            if (n > 1) { timer.Interval = Math.Max(20, Durations[0]); timer.Start(); }
        }
        Invalidate();
    }

    static Bitmap Decode(byte[] d, int off)
    {
        var bmp = new Bitmap(208, 64, PixelFormat.Format32bppRgb);
        var bits = bmp.LockBits(new Rectangle(0, 0, 208, 64), ImageLockMode.WriteOnly, PixelFormat.Format32bppRgb);
        var px = new int[208 * 64];
        for (int i = 0; i < 6656; i++)
        {
            byte b = d[off + i];
            int lo = (b & 15) * 17, hi = (b >> 4) * 17;
            px[2 * i] = (lo << 16) | (lo << 8) | Math.Min(255, lo + 6);
            px[2 * i + 1] = (hi << 16) | (hi << 8) | Math.Min(255, hi + 6);
        }
        for (int y = 0; y < 64; y++) Marshal.Copy(px, y * 208, bits.Scan0 + y * bits.Stride, 208);
        bmp.UnlockBits(bits);
        return bmp;
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.Clear(BackColor);
        int pad = Theme.X(10);
        // whole-pixel scale when there's room, so the pixels stay perfectly square
        float fit = Math.Min((Width - 2 * pad) / 208f, (Height - 2 * pad) / 64f);
        float scale = fit >= 2 ? (float)Math.Floor(fit) : fit;
        float w = 208 * scale, h = 64 * scale, x = (Width - w) / 2, y = (Height - h) / 2;
        int px = Math.Max(1, Theme.S);
        Ornament.Box(g, new Rectangle((int)x - 3 * px, (int)y - 3 * px, (int)w + 6 * px, (int)h + 6 * px), Theme.Line, px, true);
        g.FillRectangle(Brushes.Black, x, y, w, h);
        if (Frames.Count > 0)
        {
            g.InterpolationMode = InterpolationMode.NearestNeighbor;
            g.PixelOffsetMode = PixelOffsetMode.Half;
            g.DrawImage(Frames[index], x, y, w, h);
        }
        else
        {
            var msg = "CHOOSE FROM THE ARCHIVE";
            var sz = PixelText.Measure(msg, Theme.S);
            PixelText.Draw(g, msg, (int)(x + (w - sz.Width) / 2), (int)(y + (h - sz.Height) / 2), Theme.S, Theme.Faint);
        }
        if (ShowGuides)
            using (var br = new SolidBrush(Color.FromArgb(60, 196, 52, 40)))
            {
                g.FillRectangle(br, x, y, 24 * scale, h);
                g.FillRectangle(br, x + 184 * scale, y, 24 * scale, h);
            }
    }
}

/// Owner-drawn list in the pixel font.
class PixelList : ListBox
{
    public bool Selectable = true;
    public PixelList()
    {
        DrawMode = DrawMode.OwnerDrawFixed;
        ItemHeight = 7 * Theme.S + Theme.X(10);
        BorderStyle = BorderStyle.None; BackColor = Theme.Panel; ForeColor = Theme.Bone; IntegralHeight = false;
    }
    protected override void OnDrawItem(DrawItemEventArgs e)
    {
        if (e.Index < 0) return;
        bool sel = Selectable && (e.State & DrawItemState.Selected) != 0;
        using (var b = new SolidBrush(sel ? Theme.Blood : Theme.Panel)) e.Graphics.FillRectangle(b, e.Bounds);
        string s = Items[e.Index].ToString();
        int ty = e.Bounds.Top + (e.Bounds.Height - 7 * Theme.S) / 2;
        Color c = sel ? Theme.Bone : (s.StartsWith("[") || s.StartsWith("TEST") ? Theme.Dim : Theme.Bone);
        if (sel) PixelText.Draw(e.Graphics, ">", e.Bounds.Left + Theme.X(4), ty, Theme.S, Theme.Bone);
        PixelText.Draw(e.Graphics, s, e.Bounds.Left + Theme.X(4) + 8 * Theme.S, ty, Theme.S, c);
    }
}

class MainForm : Form
{
    readonly PixelLabel statusText = new PixelLabel();
    readonly BatteryGauge battery = new BatteryGauge();
    readonly PixelList list = new PixelList();
    readonly PreviewBox preview = new PreviewBox();
    readonly PixelLabel info = new PixelLabel();
    readonly PixelButton guides = new PixelButton("[X] ICON ZONES");
    readonly PixelButton upload = new PixelButton("UPLOAD TO KEYBOARD"), refresh = new PixelButton("REFRESH"),
        presetPick = new PixelButton("BUILT-IN 4"), showPreset = new PixelButton("SHOW BUILT-IN"), autoBtn = new PixelButton("BEGIN THE RITE");
    readonly PixelProgress progress = new PixelProgress();
    readonly PixelLabel autoText = new PixelLabel();
    readonly PixelList week = new PixelList { Selectable = false };
    readonly TextBox log = new TextBox();
    readonly List<string> files = new List<string>();
    int presetIndex = 4;
    public bool Demo;
    bool busy;
    volatile bool uploading;
    bool? autoOn;

    public MainForm()
    {
        Text = "Eye of Azoth " + AppInfo.Version + " (for ROG Azoth)";
        AutoScaleMode = AutoScaleMode.None;
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
        BackColor = Theme.Bg; ForeColor = Theme.Bone;
        ClientSize = new Size(Theme.X(1180), Theme.X(720));
        MinimumSize = new Size(Theme.X(980), Theme.X(600));
        StartPosition = FormStartPosition.CenterScreen;
        int gap = Theme.X(10);

        // ---------- header ----------
        var header = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 4, RowCount = 1, BackColor = Theme.Bg, Margin = new Padding(0) };
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, Theme.X(96)));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, Theme.X(330)));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, Theme.X(130)));
        var sigil = new Sigil { Dock = DockStyle.Fill, Margin = new Padding(gap, gap, 0, gap) };
        var titleBox = new PixelLabel { Dock = DockStyle.Fill, BackColor = Theme.Bg, Margin = new Padding(gap, Theme.X(18), 0, 0) };
        titleBox.TextScale = Theme.L + 1;
        titleBox.Add("EYE OF AZOTH", Theme.Bone);
        var sub = new PixelLabel { BackColor = Theme.Bg, TextScale = Theme.S, Dock = DockStyle.Bottom, Height = 7 * Theme.S * 2 + Theme.X(14) };
        sub.Add("FOR ROG AZOTH  -  DAILY VISIONS FOR THE SCREEN", Theme.Dim);
        sub.Add("UNOFFICIAL. NOT ENDORSED BY ASUS.", Theme.Faint);
        var titleWrap = new Panel { Dock = DockStyle.Fill, BackColor = Theme.Bg, Margin = new Padding(gap, Theme.X(14), 0, Theme.X(6)) };
        titleBox.Dock = DockStyle.Fill; titleBox.Margin = new Padding(0);
        titleWrap.Controls.Add(titleBox); titleWrap.Controls.Add(sub);
        var batFrame = new Frame { Title = "LIFEFORCE", Subtitle = "BATTERY", Dock = DockStyle.Fill, Margin = new Padding(gap, gap, 0, gap) };
        batFrame.Help = "Your keyboard's battery. The percentage and the voltage come straight from the keyboard. The mAh is an estimate: the battery holds about 4,000 mAh (15.4 Wh), so it's simply that percentage of 4,000.";
        battery.SetBounds(Theme.X(16), batFrame.TitleHeight + Theme.X(4), Theme.X(300), Theme.X(66));
        batFrame.Controls.Add(battery);
        refresh.Dock = DockStyle.Fill; refresh.Margin = new Padding(gap, Theme.X(40), gap, Theme.X(40));
        refresh.Click += (s, e) => RefreshStatus();
        header.Controls.Add(sigil, 0, 0); header.Controls.Add(titleWrap, 1, 0); header.Controls.Add(batFrame, 2, 0); header.Controls.Add(refresh, 3, 0);

        // ---------- left: the archive ----------
        var left = new Frame { Title = "THE ARCHIVE", Subtitle = "ANIMATIONS", Dock = DockStyle.Fill, Margin = new Padding(gap, 0, 0, 0) };
        left.Help = "Every animation in the animations folder. Click one to preview it. [SYSTEM] ones are used automatically, like the low-battery warning. Animations for special days are hidden on purpose.";
        left.Padding = new Padding(Theme.X(12), left.TitleHeight + Theme.X(6), Theme.X(12), Theme.X(12));
        list.Dock = DockStyle.Fill;
        list.SelectedIndexChanged += (s, e) => LoadSelected();
        left.Controls.Add(list);

        // ---------- centre: the vision ----------
        var centre = new Frame { Title = "THE VISION", Subtitle = "PREVIEW", Dock = DockStyle.Fill, Margin = new Padding(gap, 0, 0, 0) };
        centre.Help = "A preview of the chosen animation, just as the keyboard shows it: 208 x 64 pixels in 16 shades of grey. The red edges mark where the keyboard draws its own icons on top.";
        centre.Padding = new Padding(Theme.X(12), centre.TitleHeight + Theme.X(4), Theme.X(12), Theme.X(12));
        var cgrid = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 1, RowCount = 5, BackColor = Theme.Panel, Margin = new Padding(0) };
        cgrid.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
        cgrid.RowStyles.Add(new RowStyle(SizeType.Absolute, Theme.X(34)));
        cgrid.RowStyles.Add(new RowStyle(SizeType.Absolute, Theme.X(48)));
        cgrid.RowStyles.Add(new RowStyle(SizeType.Absolute, Theme.X(18)));
        cgrid.RowStyles.Add(new RowStyle(SizeType.Absolute, Theme.X(30)));
        preview.Dock = DockStyle.Fill; preview.Margin = new Padding(0);
        info.Dock = DockStyle.Fill; info.Padding = new Padding(0, Theme.X(8), 0, 0);
        var actions = new FlowLayoutPanel { Dock = DockStyle.Fill, FlowDirection = FlowDirection.LeftToRight, WrapContents = false, BackColor = Theme.Panel, Margin = new Padding(0) };
        foreach (var b in new[] { upload, presetPick, showPreset }) { b.FitWidth(); b.Margin = new Padding(0, Theme.X(6), Theme.X(10), 0); actions.Controls.Add(b); }
        guides.FitWidth(); guides.Dock = DockStyle.Right; guides.Height = Theme.X(28);
        upload.Danger = true;
        upload.Click += (s, e) => UploadSelected();
        presetPick.Click += (s, e) => { presetIndex = (presetIndex + 1) % 6; presetPick.Text = "BUILT-IN " + presetIndex; };
        showPreset.Click += (s, e) => ShowPreset();
        guides.Click += (s, e) => { preview.ShowGuides = !preview.ShowGuides; guides.Text = (preview.ShowGuides ? "[X]" : "[ ]") + " ICON ZONES"; preview.Invalidate(); };
        progress.Dock = DockStyle.Fill; progress.Margin = new Padding(0, Theme.X(6), 0, 0); progress.Visible = false;
        var note = new PixelLabel { Dock = DockStyle.Fill, Margin = new Padding(0, Theme.X(8), 0, 0) };
        note.Add("EVERY WRITE IS LOGGED. MAX " + Budget.Max + " PER 24 HOURS.", Theme.Faint);
        var infoRow = new Panel { Dock = DockStyle.Fill, BackColor = Theme.Panel, Margin = new Padding(0) };
        infoRow.Controls.Add(info); infoRow.Controls.Add(guides);
        cgrid.Controls.Add(preview, 0, 0); cgrid.Controls.Add(infoRow, 0, 1); cgrid.Controls.Add(actions, 0, 2); cgrid.Controls.Add(progress, 0, 3); cgrid.Controls.Add(note, 0, 4);
        centre.Controls.Add(cgrid);

        // ---------- right: the rite + omens ----------
        var right = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 1, RowCount = 2, BackColor = Theme.Bg, Margin = new Padding(gap, 0, gap, 0) };
        right.RowStyles.Add(new RowStyle(SizeType.Absolute, Theme.X(200)));
        right.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
        var rite = new Frame { Title = "THE DAILY RITE", Dock = DockStyle.Fill, Margin = new Padding(0, 0, 0, gap) };
        rite.Help = "Automatic mode. While it's active, Windows runs a tiny helper every 10 minutes (no window). It puts a new animation on the keyboard once a day, and a warning when the battery drops under 10%. Begin the rite turns it on; End the rite turns it off, and the keyboard keeps whatever it shows. You don't need to keep this window open.";
        rite.Padding = new Padding(Theme.X(14), rite.TitleHeight + Theme.X(6), Theme.X(14), Theme.X(12));
        autoText.Dock = DockStyle.Fill; autoText.WrapText = true;
        autoBtn.Dock = DockStyle.Bottom;
        autoBtn.Click += (s, e) => ToggleAuto();
        rite.Controls.Add(autoText); rite.Controls.Add(autoBtn);
        var omens = new Frame { Title = "OMENS", Subtitle = "THE WEEK AHEAD", Dock = DockStyle.Fill, Margin = new Padding(0) };
        omens.Help = "Which animation each of the next 7 days will get. Special dates just say it's a surprise.";
        omens.Padding = new Padding(Theme.X(12), omens.TitleHeight + Theme.X(6), Theme.X(12), Theme.X(12));
        week.Dock = DockStyle.Fill;
        omens.Controls.Add(week);
        right.Controls.Add(rite, 0, 0); right.Controls.Add(omens, 0, 1);

        // ---------- bottom: status + log ----------
        var bottom = new Frame { Title = "THE RECORD", Subtitle = "LOG", Dock = DockStyle.Fill, Margin = new Padding(gap, gap, gap, gap) };
        bottom.Help = "Everything this window and the background helper have done, newest at the bottom. Handy when something goes wrong.";
        bottom.Padding = new Padding(Theme.X(14), bottom.TitleHeight + Theme.X(4), Theme.X(14), Theme.X(10));
        statusText.Dock = DockStyle.Top; statusText.Height = (7 * Theme.S + Theme.X(6)) * 2;
        log.Multiline = true; log.ReadOnly = true; log.ScrollBars = ScrollBars.Vertical; log.Dock = DockStyle.Fill; log.WordWrap = false;
        log.Font = new Font("Consolas", 8.5f); log.BackColor = Theme.Panel; log.ForeColor = Theme.Dim; log.BorderStyle = BorderStyle.None;
        bottom.Controls.Add(log); bottom.Controls.Add(statusText);

        // ---------- grid ----------
        var body = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 3, RowCount = 1, BackColor = Theme.Bg, Margin = new Padding(0) };
        body.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, Theme.X(290)));
        body.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        body.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, Theme.X(320)));
        body.Controls.Add(left, 0, 0); body.Controls.Add(centre, 1, 0); body.Controls.Add(right, 2, 0);
        var root = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 1, RowCount = 3, BackColor = Theme.Bg, Margin = new Padding(0) };
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, Theme.X(130)));
        root.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, Theme.X(170)));
        root.Controls.Add(header, 0, 0); root.Controls.Add(body, 0, 1); root.Controls.Add(bottom, 0, 2);
        Controls.Add(root);

        Tips.Set(upload, "Send this animation to the keyboard now. A full 20-second animation takes about 80 seconds. It replaces the animation stored on the keyboard and counts as one write.");
        Tips.Set(presetPick, "Click to cycle through the keyboard's six built-in animations (0 to 5), then press SHOW BUILT-IN.");
        Tips.Set(showPreset, "Switch the screen to the chosen built-in animation. Your uploaded animation stays stored on the keyboard.");
        Tips.Set(guides, "Show or hide the red edges that mark where the keyboard draws its own status icons.");
        Tips.Set(refresh, "Ask the keyboard for its battery and status again.");
        Tips.Set(autoBtn, "Begin the rite: turn on automatic daily animations. End the rite: turn them off.");
        Tips.Set(note, "The keyboard keeps animations in flash memory, which wears out after very many writes. Eye of Azoth allows at most 8 writes a day (the last one kept for the low-battery warning) so that never becomes a problem.");
        Load += (s, e) => { if (Scheduler.MigrateOldTask()) Logger.Write("Moved the daily rite over to Eye of Azoth."); LoadList(); LoadWeek(); if (Demo) { battery.Percent = 73; battery.Volts = 4.09; battery.Invalidate(); UpdateAuto(); Say("ROG Azoth (M701), 2.4 GHz receiver - firmware keyboard 4.00.18 - screen: our animation", Theme.Bone); } else RefreshStatus(); ShowLog(); };
    }

    // Closing the window ends the program, and with it any upload: ask first. (Never holds up a Windows shutdown.)
    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        if (uploading && e.CloseReason == CloseReason.UserClosing
            && !PixelDialog.Ask(this, "STILL INSCRIBING", "The upload hasn't finished. Closing now leaves half an animation on the keyboard.\n\nIt takes about 80 seconds in all.", "CLOSE ANYWAY", "KEEP WAITING")
            && uploading) e.Cancel = true;
        base.OnFormClosing(e);
    }

    /// Run something on the window's thread; quietly does nothing if the window has gone.
    void Ui(Action a) { try { if (IsHandleCreated && !IsDisposed) BeginInvoke(a); } catch (InvalidOperationException) { } }

    // ---------- names ----------
    static string Pretty(string rel)
    {
        string name = Path.GetFileNameWithoutExtension(rel);
        string folder = Path.GetDirectoryName(rel);
        int us = name.IndexOf('_');
        string num = us > 0 ? name.Substring(0, us) : "";
        bool numbered = num.Length > 0 && num.All(char.IsDigit);
        string words = (numbered ? name.Substring(us + 1) : name).Replace('_', ' ').ToUpperInvariant();
        words = words.Replace("UNDER DESK", "UNDER THE DESK");
        if (num == "00") return "TEST: " + words;
        string label = numbered ? "#" + num.TrimStart('0').PadLeft(1, '0') + " " + words : words;
        return string.IsNullOrEmpty(folder) ? label : "[" + folder.ToUpperInvariant() + "] " + label;
    }

    void LoadList()
    {
        files.Clear(); list.Items.Clear();
        if (Directory.Exists(Paths.Animations))
            files.AddRange(Directory.GetFiles(Paths.Animations, "*.bin", SearchOption.AllDirectories)
                .Where(f => Anim.Rel(f).IndexOf("special", StringComparison.OrdinalIgnoreCase) != 0)     // surprises stay secret
                .OrderBy(f => Anim.Rel(f).Contains(Path.DirectorySeparatorChar) ? 1 : 0).ThenBy(f => Anim.Rel(f), StringComparer.OrdinalIgnoreCase));
        foreach (var f in files) list.Items.Add(Pretty(Anim.Rel(f)));
        if (list.Items.Count > 1) list.SelectedIndex = 1; else if (list.Items.Count > 0) list.SelectedIndex = 0;
    }

    void LoadWeek()
    {
        week.Items.Clear();
        for (int d = 0; d < 7; d++)
        {
            var day = DateTime.Now.Date.AddDays(d);
            string why, f = Schedule.For(day, out why);
            string shown = f == null ? "-" : (why.StartsWith("special") ? "? A SURPRISE ?" : Pretty(Anim.Rel(f)));
            week.Items.Add((d == 0 ? "TODAY " : day.ToString("ddd dd").ToUpperInvariant()) + "  " + shown);
        }
    }

    void LoadSelected()
    {
        int i = list.SelectedIndex;
        if (i < 0 || i >= files.Count) { preview.Show(null); return; }
        byte[] data = File.ReadAllBytes(files[i]);
        string problem = Anim.Problem(data);
        preview.Show(data);
        info.Lines.Clear();
        if (problem != null) { info.Add("CAN'T USE THIS FILE: " + problem, Theme.Ember); return; }
        int n = data[0] | (data[1] << 8), ms = 0;
        for (int k = 0; k < n; k++) ms += data[2 + 2 * k] | (data[3 + 2 * k] << 8);
        int packets = (data.Length + 59) / 60;
        info.Add(string.Format("{0} FRAME{1}  -  {2:0.0} S LOOP  -  UPLOAD ~{3}", n, n == 1 ? "" : "S", ms / 1000.0,
            packets < 300 ? "1 SECOND" : (packets / 265) + " SECONDS"), Theme.Dim);
    }

    // ---------- keyboard work happens off the UI thread ----------
    void Busy(bool on)
    {
        busy = on;
        foreach (Control c in new Control[] { upload, showPreset, refresh, autoBtn, presetPick }) c.Enabled = !on;
        progress.Visible = on; progress.Indeterminate = on; progress.Value = 0; progress.Invalidate();
        Cursor = on ? Cursors.AppStarting : Cursors.Default;
    }

    void Say(string line, Color c)
    {
        statusText.Lines.Clear();
        foreach (var l in PixelText.Wrap(line.ToUpperInvariant(), statusText.Width, Theme.S).Take(2)) statusText.Add(l, c);
    }

    void WithKeyboard(string busyText, Func<Azoth, string> work, Action after = null)
    {
        if (busy) return;
        Busy(true);
        Say(busyText, Theme.Dim);
        Task.Run(() =>
        {
            string result; bool bad = false;
            var m = OneAtATime.Take(20000);
            if (m == null) { result = "The background helper is using the keyboard right now. Try again in a couple of minutes."; bad = true; }
            else
            {
                try { using (var kb = Azoth.Find()) { kb.WaitAwake(); result = work(kb); } }
                catch (AzothAsleep ex) { result = ex.Message; Logger.Write(ex.Message); }
                catch (AzothException ex) { result = ex.Message; bad = true; Logger.Write("PROBLEM: " + ex.Message); }
                catch (Exception ex) { result = "Unexpected error: " + ex.Message; bad = true; Logger.Write("UNEXPECTED ERROR: " + ex); }
                finally { m.ReleaseMutex(); m.Dispose(); }
            }
            Ui((Action)(() => { Busy(false); Say(result, bad ? Theme.Ember : Theme.Bone); ShowLog(); if (after != null) after(); }));
        });
    }

    static string Content(int v)
    {
        if (v < 0) return "unknown";
        if (v <= 5) return "built-in " + v;
        return v == 6 ? "our animation" : "unknown (" + v + ")";
    }

    void RefreshStatus()
    {
        autoOn = Scheduler.IsOn();
        UpdateAuto();
        WithKeyboard("Listening for the keyboard... If it's asleep, press a key on it.", kb =>
        {
            var p = kb.Battery();
            Ui((Action)(() =>
            {
                battery.Percent = p.HasValue ? (int?)p.Value.Percent : null;
                battery.Charging = p.HasValue && p.Value.Charging;
                battery.Volts = p.HasValue ? p.Value.Millivolts / 1000.0 : 0;
                battery.Invalidate();
            }));
            var st = State.Load();
            int on = kb.ScreenContent();
            string name = on != 6 ? "" : st.Uploading != "" ? " (UNFINISHED UPLOAD)" : st.Showing == "" ? "" : st.Showing.StartsWith("special", StringComparison.OrdinalIgnoreCase) ? " (A SURPRISE)" : " (" + Pretty(st.Showing) + ")";
            return string.Format("{0}  -  firmware {1}  -  screen: {2}{3}  -  writes today {4}/{5}",
                kb.Model, kb.Firmware(), Content(on), name, Budget.Used(), Budget.Max);
        });
    }

    /// The first write to a model nobody has confirmed: ask, once. Called from the worker thread.
    bool Agreed(Azoth kb)
    {
        if (State.Load().Allows(kb)) return true;
        bool ok = (bool)Invoke((Func<bool>)(() => PixelDialog.Ask(this, "UNTESTED KEYBOARD", kb.UntestedWarning + "\n\nTry it anyway? If it works, or doesn't, please tell us on GitHub.", "TRY IT", "CANCEL")));
        if (!ok) return false;
        State.Load().Accept(kb);
        Logger.Write("Agreed to try an untested model: " + kb.Model);
        return true;
    }

    void UploadSelected()
    {
        int i = list.SelectedIndex;
        if (i < 0) return;
        string path = files[i];
        byte[] data = File.ReadAllBytes(path);
        if (Anim.Problem(data) != null) return;
        if (!Budget.Allows(false)) { PixelDialog.Ask(this, "NOT NOW", "The write limit for the last 24 hours has been reached (one is kept back for the low-battery warning). Try again later.", "OK", ""); return; }
        if (!PixelDialog.Ask(this, "INSCRIBE?", "Upload " + Pretty(Anim.Rel(path)) + " to the keyboard now?\n\nIt replaces the animation stored on the keyboard. Keep the keyboard on until it finishes.", "UPLOAD", "CANCEL")) return;
        WithKeyboard("Inscribing " + Pretty(Anim.Rel(path)) + "...", kb =>
        {
            if (!Agreed(kb)) return "Cancelled. Nothing was sent to the keyboard.";
            Budget.Spend("upload " + Anim.Rel(path));
            Logger.Write("Uploading " + Anim.Rel(path) + " ...");
            var sw = System.Diagnostics.Stopwatch.StartNew();
            var st = State.Load(); st.UploadStarting(Anim.Rel(path));
            uploading = true;
            try { kb.Upload(data, (k, n) => Ui((Action)(() => { progress.Indeterminate = false; progress.Maximum = n; progress.Value = Math.Min(k, n); progress.Invalidate(); }))); }
            finally { uploading = false; }
            st.UploadDone(Anim.Rel(path), false);
            string msg = string.Format("Uploaded {0} in {1:0.0} s. Screen: {2}", Pretty(Anim.Rel(path)), sw.Elapsed.TotalSeconds, Content(kb.ScreenContent()));
            Logger.Write(msg);
            return msg;
        });
    }

    void ShowPreset()
    {
        int idx = presetIndex;
        if (!Budget.Allows(false)) { PixelDialog.Ask(this, "NOT NOW", "The write limit for the last 24 hours has been reached (one is kept back for the low-battery warning). Try again later.", "OK", ""); return; }
        WithKeyboard("Switching to built-in " + idx + "...", kb =>
        {
            if (!Agreed(kb)) return "Cancelled. Nothing was sent to the keyboard.";
            Budget.Spend("preset " + idx);
            kb.ShowPreset(idx);
            var st = State.Load(); st.LastDay = DateTime.Now.ToString("yyyy-MM-dd"); st.Save();
            string msg = "Showing built-in " + idx + ". Our animation stays stored. Screen: " + Content(kb.ScreenContent());
            Logger.Write(msg);
            return msg;
        });
    }

    // ---------- the daily rite (automatic mode) ----------
    void UpdateAuto()
    {
        autoText.Lines.Clear();
        if (autoOn == true)
        {
            autoText.Add("ACTIVE.", Theme.Ember);
            autoText.Add("A NEW VISION EACH DAY. A WARNING BELOW 10% BATTERY.", Theme.Bone);
            autoBtn.Text = "END THE RITE";
        }
        else if (autoOn == false)
        {
            autoText.Add("DORMANT.", Theme.Dim);
            autoText.Add("THE KEYBOARD KEEPS WHAT IT HAS NOW.", Theme.Bone);
            autoBtn.Text = "BEGIN THE RITE";
        }
        else { autoText.Add("UNKNOWN. WINDOWS WOULDN'T SAY.", Theme.Dim); autoBtn.Text = "BEGIN THE RITE"; }
        try
        {
            if (File.Exists(Paths.Helper))
            {
                var parts = File.ReadAllText(Paths.Helper).Trim().Split('\t');
                DateTime when;
                string age = DateTime.TryParse(parts[0], out when) ? Ago(DateTime.Now - when) : parts[0];
                autoText.Add("LAST STIRRED " + age + ":", Theme.Dim);
                if (parts.Length > 1) autoText.Add(parts[1].ToUpperInvariant(), Theme.Dim);
            }
        }
        catch { }
    }

    static string Ago(TimeSpan t)
    {
        if (t.TotalMinutes < 1) return "JUST NOW";
        if (t.TotalMinutes < 60) return (int)t.TotalMinutes + " MIN AGO";
        if (t.TotalHours < 24) return (int)t.TotalHours + " H AGO";
        return (int)t.TotalDays + " DAYS AGO";
    }

    void ToggleAuto()
    {
        bool turnOn = autoOn != true;
        if (turnOn && !File.Exists(Scheduler.AgentPath)) { PixelDialog.Ask(this, "MISSING", "EyeOfAzothAgent.exe is missing from " + Paths.Dir, "OK", ""); return; }
        try
        {
            if (turnOn) Scheduler.TurnOn(); else Scheduler.TurnOff();
            Logger.Write(turnOn ? "Automatic daily animations turned ON." : "Automatic daily animations turned OFF.");
        }
        catch (Exception ex)
        {
            Logger.Write("Couldn't change the scheduled task: " + ex.Message);
            string cmd = Scheduler.ManualCommand(turnOn);
            try { Clipboard.SetText(cmd); } catch { }
            PixelDialog.Ask(this, "WINDOWS REFUSED", "Windows didn't let Eye of Azoth do this itself. A command is on your clipboard: open PowerShell, paste it, press Enter.\n\n" + cmd, "OK", "");
        }
        autoOn = Scheduler.IsOn();
        UpdateAuto();
        ShowLog();
    }

    void ShowLog()
    {
        try
        {
            if (!File.Exists(Paths.Log)) return;
            var lines = File.ReadAllLines(Paths.Log);
            log.Text = string.Join(Environment.NewLine, lines.Skip(Math.Max(0, lines.Length - 80)));
            log.SelectionStart = log.Text.Length; log.ScrollToCaret();
        }
        catch { }
    }
}
