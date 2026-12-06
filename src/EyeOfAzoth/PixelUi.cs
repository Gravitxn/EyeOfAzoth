// Hand-drawn pixel UI: the same 5x7 font as the animations, notched buttons, rune-cornered frames,
// a battery gauge and a pulsing sigil. Bone on near-black, with dried-blood accents.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;

static class Theme
{
    public static readonly Color Bg = Color.FromArgb(9, 9, 10);
    public static readonly Color Panel = Color.FromArgb(16, 15, 15);
    public static readonly Color Hover = Color.FromArgb(34, 29, 27);
    public static readonly Color Line = Color.FromArgb(74, 68, 60);
    public static readonly Color Bone = Color.FromArgb(214, 206, 188);
    public static readonly Color Dim = Color.FromArgb(140, 132, 118);
    public static readonly Color Faint = Color.FromArgb(70, 66, 60);
    public static readonly Color Blood = Color.FromArgb(110, 18, 18);
    public static readonly Color Ember = Color.FromArgb(196, 52, 40);
    public static float K = 1f;                      // DPI factor (1.0 at 100 %, 1.5 at 150 %)
    public static int S { get { return K >= 1.4f ? 2 : 1; } }    // small pixel text scale
    public static int L { get { return K >= 1.4f ? 3 : 2; } }    // titles
    public static int X(float v) { return (int)Math.Round(v * K); }
}

static class PixelText
{
    static readonly Dictionary<char, byte[]> G = PixelFontData.Glyphs;
    static PixelText()
    {
        if (!G.ContainsKey('~')) G['~'] = new byte[] { 0, 0, 8, 21, 2, 0, 0 };
    }

    public static Size Measure(string s, int scale)
    {
        return new Size(s.Length == 0 ? 0 : (s.Length * 6 - 1) * scale, 7 * scale);
    }

    public static void Draw(Graphics g, string s, int x, int y, int scale, Color c)
    {
        using (var b = new SolidBrush(c))
        {
            int cx = x;
            foreach (char ch0 in s.ToUpperInvariant())
            {
                byte[] rows;
                if (!G.TryGetValue(ch0, out rows)) G.TryGetValue('?', out rows);
                for (int r = 0; r < 7; r++)
                    for (int col = 0; col < 5; col++)
                        if ((rows[r] & (1 << (4 - col))) != 0)
                            g.FillRectangle(b, cx + col * scale, y + r * scale, scale, scale);
                cx += 6 * scale;
            }
        }
    }

    /// Word-wrap to a pixel width.
    public static List<string> Wrap(string text, int width, int scale)
    {
        int max = Math.Max(4, (width / scale + 1) / 6);
        var lines = new List<string>();
        foreach (var para in text.Split('\n'))
        {
            string cur = "";
            foreach (var w in para.Split(' '))
            {
                if (cur.Length == 0) cur = w;
                else if (cur.Length + 1 + w.Length <= max) cur += " " + w;
                else { lines.Add(cur); cur = w; }
            }
            lines.Add(cur);
        }
        return lines;
    }
}

/// Pixel-drawn borders with notched corners and little rune marks.
static class Ornament
{
    public static void Box(Graphics g, Rectangle r, Color c, int px, bool runes)
    {
        using (var b = new SolidBrush(c))
        {
            g.FillRectangle(b, r.Left + px, r.Top, r.Width - 2 * px, px);
            g.FillRectangle(b, r.Left + px, r.Bottom - px, r.Width - 2 * px, px);
            g.FillRectangle(b, r.Left, r.Top + px, px, r.Height - 2 * px);
            g.FillRectangle(b, r.Right - px, r.Top + px, px, r.Height - 2 * px);
            if (!runes) return;
            foreach (var p in new[] { new Point(r.Left, r.Top), new Point(r.Right - 5 * px, r.Top), new Point(r.Left, r.Bottom - 5 * px), new Point(r.Right - 5 * px, r.Bottom - 5 * px) })
            {
                // a tiny cross-rune in each corner
                g.FillRectangle(b, p.X + 2 * px, p.Y + 1 * px, px, 3 * px);
                g.FillRectangle(b, p.X + 1 * px, p.Y + 2 * px, 3 * px, px);
            }
        }
    }
}

/// A framed panel with a pixel title cut into its top border.
class Frame : Panel
{
    public string Title = "";
    public string Subtitle = "";
    HelpMark help;
    public string Help
    {
        set { help = new HelpMark(value) { BackColor = Theme.Panel }; Controls.Add(help); help.BringToFront(); PlaceHelp(); }
    }
    void PlaceHelp()
    {
        if (help == null) return;
        int x = Theme.X(14) + PixelText.Measure(Title, Theme.S).Width + Theme.X(8);
        if (Subtitle.Length > 0) x += Theme.X(4) + PixelText.Measure(Subtitle, Theme.S).Width + Theme.X(12);
        help.Location = new Point(x, 0);
    }
    protected override void OnResize(EventArgs e) { base.OnResize(e); PlaceHelp(); }
    public Frame()
    {
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
        BackColor = Theme.Panel;
    }
    public int TitleHeight { get { return 7 * Theme.S + Theme.X(14); } }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        int px = Math.Max(1, Theme.S);
        int ty = 7 * Theme.S / 2 + Theme.X(3);
        var r = new Rectangle(0, ty, Width, Height - ty);
        Ornament.Box(g, r, Theme.Line, px, true);
        if (Title.Length > 0)
        {
            var sz = PixelText.Measure(Title, Theme.S);
            int x = Theme.X(14);
            using (var b = new SolidBrush(Theme.Panel)) g.FillRectangle(b, x - Theme.X(5), 0, sz.Width + Theme.X(10), sz.Height + Theme.X(6));
            PixelText.Draw(g, Title, x, Theme.X(3), Theme.S, Theme.Bone);
            if (Subtitle.Length > 0)
            {
                int sx = x + sz.Width + Theme.X(12);
                var s2 = PixelText.Measure(Subtitle, Theme.S);
                using (var b = new SolidBrush(Theme.Panel)) g.FillRectangle(b, sx - Theme.X(4), 0, s2.Width + Theme.X(8), sz.Height + Theme.X(6));
                PixelText.Draw(g, Subtitle, sx, Theme.X(3), Theme.S, Theme.Faint);
            }
        }
    }
}

class PixelButton : Control
{
    public bool Danger;
    bool hover, down;
    public PixelButton(string text)
    {
        Text = text;
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw | ControlStyles.Selectable, true);
        Cursor = Cursors.Hand;
        Height = Theme.X(34);
        BackColor = Theme.Panel;
    }
    public void FitWidth() { Width = PixelText.Measure(Text, Theme.S).Width + Theme.X(28); }
    protected override void OnMouseEnter(EventArgs e) { hover = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { hover = false; down = false; Invalidate(); base.OnMouseLeave(e); }
    protected override void OnMouseDown(MouseEventArgs e) { down = true; Invalidate(); base.OnMouseDown(e); }
    protected override void OnMouseUp(MouseEventArgs e) { down = false; Invalidate(); base.OnMouseUp(e); }
    protected override void OnEnabledChanged(EventArgs e) { Invalidate(); base.OnEnabledChanged(e); }
    protected override void OnTextChanged(EventArgs e) { Invalidate(); base.OnTextChanged(e); }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        int px = Math.Max(1, Theme.S);
        Color fill = !Enabled ? Theme.Panel : down ? (Danger ? Theme.Ember : Theme.Bone) : hover ? (Danger ? Theme.Blood : Theme.Hover) : Theme.Panel;
        Color line = !Enabled ? Theme.Faint : Danger ? Theme.Ember : (hover ? Theme.Bone : Theme.Line);
        Color text = !Enabled ? Theme.Faint : down ? Theme.Bg : (Danger && hover ? Theme.Bone : Danger ? Theme.Ember : Theme.Bone);
        g.Clear(Parent != null ? Parent.BackColor : Theme.Panel);
        using (var b = new SolidBrush(fill)) g.FillRectangle(b, px, px, Width - 2 * px, Height - 2 * px);
        Ornament.Box(g, new Rectangle(0, 0, Width, Height), line, px, false);
        var sz = PixelText.Measure(Text, Theme.S);
        PixelText.Draw(g, Text, (Width - sz.Width) / 2, (Height - sz.Height) / 2, Theme.S, text);
    }
}

/// A few lines of pixel text.
class PixelLabel : Control
{
    public List<KeyValuePair<string, Color>> Lines = new List<KeyValuePair<string, Color>>();
    public int TextScale = 0;     // 0 = Theme.S
    public bool WrapText;
    public PixelLabel()
    {
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
        BackColor = Theme.Panel;
    }
    public void Set(params string[] lines)
    {
        Lines.Clear();
        foreach (var l in lines) Lines.Add(new KeyValuePair<string, Color>(l, Theme.Bone));
        Invalidate();
    }
    public void Add(string line, Color c) { Lines.Add(new KeyValuePair<string, Color>(line, c)); Invalidate(); }
    public int LineHeight { get { int s = TextScale == 0 ? Theme.S : TextScale; return 7 * s + Theme.X(6); } }
    protected override void OnPaint(PaintEventArgs e)
    {
        e.Graphics.Clear(BackColor);
        int s = TextScale == 0 ? Theme.S : TextScale;
        int y = 0;
        foreach (var kv in Lines)
        {
            var parts = WrapText ? PixelText.Wrap(kv.Key, Width, s) : new List<string> { kv.Key };
            foreach (var p in parts) { PixelText.Draw(e.Graphics, p, 0, y, s, kv.Value); y += LineHeight; }
        }
    }
}

/// Phone-style battery: outline, fill, big percentage, voltage and an mAh estimate.
class BatteryGauge : Control
{
    public int? Percent;
    public bool Charging;
    public double Volts;
    public const int CapacityMah = 4000;   // ~15.4 Wh pack / 3.85 V nominal (estimate)
    public BatteryGauge()
    {
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
        BackColor = Theme.Panel;
    }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.Clear(BackColor);
        int px = Math.Max(1, Theme.S);
        int bw = Theme.X(74), bh = Theme.X(34), bx = 0, by = (Height - bh) / 2 - Theme.X(6);
        bool low = Percent.HasValue && Percent.Value <= 15 && !Charging;
        Color edge = !Percent.HasValue ? Theme.Faint : low ? Theme.Ember : Theme.Bone;
        Ornament.Box(g, new Rectangle(bx, by, bw, bh), edge, px * 2, false);
        using (var b = new SolidBrush(edge)) g.FillRectangle(b, bx + bw, by + bh / 3, px * 3, bh / 3);
        if (Percent.HasValue)
        {
            int inner = bw - 8 * px;
            int fw = (int)Math.Round(inner * Math.Max(0, Math.Min(100, Percent.Value)) / 100.0);
            using (var b = new SolidBrush(low ? Theme.Ember : Theme.Bone)) g.FillRectangle(b, bx + 4 * px, by + 4 * px, fw, bh - 8 * px);
            if (Charging)
            {
                // a lightning bolt cut out of the fill
                int cx = bx + bw / 2, cy = by + bh / 2, u = Theme.X(3);
                var bolt = new[] { new Point(cx + u, cy - 3 * u), new Point(cx - 2 * u, cy + u / 2), new Point(cx, cy + u / 2), new Point(cx - u, cy + 3 * u), new Point(cx + 2 * u, cy - u / 2), new Point(cx, cy - u / 2) };
                using (var b = new SolidBrush(Theme.Bg)) g.FillPolygon(b, bolt);
            }
        }
        string pct = Percent.HasValue ? Percent.Value + "%" : "--%";
        PixelText.Draw(g, pct, bx + bw + Theme.X(14), by + (bh - 7 * Theme.L) / 2, Theme.L, edge);
        string sub;
        if (!Percent.HasValue) sub = "NO REPLY - ASLEEP?";
        else
        {
            int mah = (int)Math.Round(CapacityMah * Percent.Value / 100.0 / 10) * 10;
            sub = string.Format("{0:0.00} V   ~{1} MAH{2}", Volts, mah, Charging ? "   CHARGING" : "");
        }
        PixelText.Draw(g, sub, bx, by + bh + Theme.X(8), Theme.S, Theme.Dim);
    }
}

/// The header sigil: circle, inverted triangle, an eye; it breathes slowly.
class Sigil : Control
{
    readonly Timer t = new Timer { Interval = 120 };
    double phase;
    public Sigil()
    {
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
        BackColor = Theme.Bg;
        t.Tick += (s, e) => { phase += 0.06; Invalidate(); };
        t.Start();
    }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.Clear(BackColor);
        int n = 21;                                   // draw on a 21x21 grid, then scale up
        int cell = Math.Max(1, Math.Min(Width, Height) / n);
        int ox = (Width - n * cell) / 2, oy = (Height - n * cell) / 2;
        double glow = 0.55 + 0.45 * Math.Sin(phase);
        Color c = Lerp(Theme.Blood, Theme.Ember, glow);
        Color eye = Lerp(Theme.Dim, Theme.Bone, glow);
        using (var b = new SolidBrush(c))
        using (var be = new SolidBrush(eye))
        {
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    double dx = x - 10, dy = y - 10, d = Math.Sqrt(dx * dx + dy * dy);
                    bool ring = Math.Abs(d - 9.4) < 0.6;
                    // inverted triangle inscribed in the ring
                    bool tri = OnTri(x, y);
                    // almond eye: lids at rows 9 and 11, corners at row 10, pupil in the middle
                    bool eyeOuter = (Math.Abs(dy) == 1 && Math.Abs(dx) <= 2) || (dy == 0 && Math.Abs(dx) == 3);
                    bool pupil = dx == 0 && dy == 0;
                    if (ring || tri) g.FillRectangle(b, ox + x * cell, oy + y * cell, cell, cell);
                    if (eyeOuter || pupil) g.FillRectangle(be, ox + x * cell, oy + y * cell, cell, cell);
                }
        }
    }
    static bool OnTri(int x, int y)
    {
        // vertices at (2,5) (18,5) (10,19)
        return Near(x, y, 2, 5, 18, 5) || Near(x, y, 18, 5, 10, 19) || Near(x, y, 10, 19, 2, 5);
    }
    static bool Near(int x, int y, double x0, double y0, double x1, double y1)
    {
        double vx = x1 - x0, vy = y1 - y0, t = ((x - x0) * vx + (y - y0) * vy) / (vx * vx + vy * vy);
        if (t < 0 || t > 1) return false;
        double px = x0 + vx * t - x, py = y0 + vy * t - y;
        return px * px + py * py < 0.36;
    }
    static Color Lerp(Color a, Color b, double t)
    {
        return Color.FromArgb((int)(a.R + (b.R - a.R) * t), (int)(a.G + (b.G - a.G) * t), (int)(a.B + (b.B - a.B) * t));
    }
}

/// Segmented progress bar.
class PixelProgress : Control
{
    public int Value, Maximum = 100;
    public bool Indeterminate;
    readonly Timer t = new Timer { Interval = 80 };
    int tick;
    public PixelProgress()
    {
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
        BackColor = Theme.Panel;
        t.Tick += (s, e) => { tick++; if (Indeterminate) Invalidate(); };
        t.Start();
    }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.Clear(BackColor);
        int px = Math.Max(1, Theme.S);
        int seg = Theme.X(10), gap = px * 2, n = Math.Max(1, (Width + gap) / (seg + gap));
        int lit = Indeterminate ? -1 : (int)Math.Round(n * (double)Value / Math.Max(1, Maximum));
        for (int i = 0; i < n; i++)
        {
            bool on = Indeterminate ? ((i + tick) % 8) < 2 : i < lit;
            using (var b = new SolidBrush(on ? Theme.Bone : Theme.Faint))
                g.FillRectangle(b, i * (seg + gap), 0, seg, Height);
        }
    }
}

/// Themed yes/no box with pixel text.
class PixelDialog : Form
{
    public static bool Ask(IWin32Window owner, string title, string message, string yes, string no)
    {
        using (var d = new PixelDialog(title, message, yes, no)) return d.ShowDialog(owner) == DialogResult.OK;
    }
    PixelDialog(string title, string message, string yes, string no)
    {
        FormBorderStyle = FormBorderStyle.FixedDialog; MaximizeBox = false; MinimizeBox = false; ShowInTaskbar = false;
        StartPosition = FormStartPosition.CenterParent; BackColor = Theme.Panel; Text = "Eye of Azoth";
        AutoScaleMode = AutoScaleMode.None;
        int w = Theme.X(520);
        var frame = new Frame { Title = title, Left = Theme.X(12), Top = Theme.X(10), Width = w - Theme.X(24) };
        var text = new PixelLabel { WrapText = true, Left = Theme.X(18), Width = frame.Width - Theme.X(36) };
        text.Lines.Add(new KeyValuePair<string, Color>(message, Theme.Bone));
        int lines = 0; foreach (var part in message.Split('\n')) lines += PixelText.Wrap(part, text.Width, Theme.S).Count;
        text.Height = lines * text.LineHeight;
        text.Top = frame.TitleHeight + Theme.X(10);
        frame.Height = text.Bottom + Theme.X(16);
        frame.Controls.Add(text);
        var ok = new PixelButton(yes); ok.FitWidth();
        var cancel = new PixelButton(no); cancel.FitWidth();
        ok.Top = cancel.Top = frame.Bottom + Theme.X(12);
        cancel.Left = w - Theme.X(12) - cancel.Width;
        ok.Left = cancel.Left - Theme.X(10) - ok.Width;
        if (no.Length == 0) { cancel.Visible = false; ok.Left = w - Theme.X(12) - ok.Width; }
        ok.Click += (s, e) => { DialogResult = DialogResult.OK; Close(); };
        cancel.Click += (s, e) => { DialogResult = DialogResult.Cancel; Close(); };
        Controls.Add(frame); Controls.Add(ok); Controls.Add(cancel);
        ClientSize = new Size(w, ok.Bottom + Theme.X(14));
    }
}

/// One shared tooltip, drawn in the app's pixel style.
static class Tips
{
    static ToolTip tip;
    public static ToolTip Get()
    {
        if (tip != null) return tip;
        tip = new ToolTip { OwnerDraw = true, InitialDelay = 250, ReshowDelay = 100, AutoPopDelay = 30000, UseFading = false, UseAnimation = false };
        tip.Popup += (s, e) =>
        {
            string text = tip.GetToolTip(e.AssociatedControl);
            int w = Theme.X(360);
            var lines = PixelText.Wrap(text.ToUpperInvariant(), w - Theme.X(24), Theme.S);
            e.ToolTipSize = new Size(w, lines.Count * (7 * Theme.S + Theme.X(6)) + Theme.X(20));
        };
        tip.Draw += (s, e) =>
        {
            var g = e.Graphics;
            using (var b = new SolidBrush(Theme.Panel)) g.FillRectangle(b, e.Bounds);
            Ornament.Box(g, new Rectangle(0, 0, e.Bounds.Width, e.Bounds.Height), Theme.Ember, Math.Max(1, Theme.S), true);
            var lines = PixelText.Wrap(e.ToolTipText.ToUpperInvariant(), e.Bounds.Width - Theme.X(24), Theme.S);
            int y = Theme.X(10);
            foreach (var l in lines) { PixelText.Draw(g, l, Theme.X(12), y, Theme.S, Theme.Bone); y += 7 * Theme.S + Theme.X(6); }
        };
        return tip;
    }
    public static void Set(Control c, string text) { Get().SetToolTip(c, text); }
}

/// A small [?] you can hover for an explanation.
class HelpMark : Control
{
    bool hover;
    public HelpMark(string help)
    {
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.SupportsTransparentBackColor, true);
        var sz = PixelText.Measure("[?]", Theme.S);
        Size = new Size(sz.Width + Theme.X(6), sz.Height + Theme.X(6));
        Cursor = Cursors.Help;
        Tips.Set(this, help);
    }
    protected override void OnMouseEnter(EventArgs e) { hover = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { hover = false; Invalidate(); base.OnMouseLeave(e); }
    protected override void OnPaint(PaintEventArgs e)
    {
        e.Graphics.Clear(Parent != null ? Parent.BackColor : Theme.Panel);
        PixelText.Draw(e.Graphics, "[?]", Theme.X(3), Theme.X(3), Theme.S, hover ? Theme.Ember : Theme.Dim);
    }
}
