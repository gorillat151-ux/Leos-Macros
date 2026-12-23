using System.Drawing.Drawing2D;

namespace LeosMacros;

internal static class CrosshairDrawing
{
    public static void Draw(Graphics g, PointF center, Crosshair c)
    {
        var saved = g.Save();
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.TranslateTransform(center.X, center.Y);
        g.RotateTransform(c.rotation);
        var segments = new List<(PointF, PointF)>();
        void Line(float x, float y, float xx, float yy) => segments.Add((new(x,y),new(xx,yy)));
        float s = c.size, gap = c.gap;
        if (c.shape is "Cross" or "Cross + Dot" or "Plus Thin" or "T-Shape") {
            Line(-s-gap,0,-gap,0); Line(gap,0,s+gap,0); Line(0,-s-gap,0,-gap);
            if (c.shape != "T-Shape") Line(0,gap,0,s+gap);
        } else if (c.shape == "Chevron") {
            Line(-s,s*.6f,0,-s*.4f); Line(0,-s*.4f,s,s*.6f);
        }
        int alpha = (int)(255 * c.opacity);
        var foreground = Color.FromArgb(alpha, ColorTranslator.FromHtml(c.color));
        var border = Color.FromArgb(alpha, ColorTranslator.FromHtml(c.outline_color));
        void Stroke(Color color, float width) {
            using var pen = new Pen(color, width) { StartCap = LineCap.Round, EndCap = LineCap.Round, LineJoin = LineJoin.Round };
            foreach (var (a,b) in segments) g.DrawLine(pen,a,b);
            if (c.shape == "Circle") g.DrawEllipse(pen,-s,-s,2*s,2*s);
        }
        float thickness = c.shape == "Plus Thin" ? 1 : c.thickness;
        if (c.outline && c.outline_thickness > 0) Stroke(border, thickness + 2*c.outline_thickness);
        Stroke(foreground, thickness);
        void Dot(Color color, float r) { using var brush = new SolidBrush(color); g.FillEllipse(brush,-r,-r,2*r,2*r); }
        if (c.shape == "Dot") Dot(foreground,Math.Max(1,s*.35f));
        if (c.center_dot && c.shape is not ("Dot" or "Circle")) {
            if (c.outline && c.outline_thickness > 0) Dot(border,c.center_dot_size+c.outline_thickness);
            Dot(foreground,c.center_dot_size);
        }
        g.Restore(saved);
    }
}

internal abstract class PassiveOverlay : Form
{
    protected override bool ShowWithoutActivation => true;
    protected override CreateParams CreateParams {
        get { var p = base.CreateParams; p.ExStyle |= 0x20 | 0x80 | 0x8000000; return p; }
    }
    protected PassiveOverlay() {
        FormBorderStyle = FormBorderStyle.None; ShowInTaskbar = false; TopMost = true;
        DoubleBuffered = true; BackColor = Color.Magenta; TransparencyKey = Color.Magenta;
    }
}

internal sealed class CrosshairOverlay : PassiveOverlay
{
    private Crosshair config = new();
    public void Apply(Crosshair c) {
        config = c;
        if (!c.enabled) { Hide(); return; }
        var bounds = Screen.PrimaryScreen!.Bounds;
        int radius = (int)Math.Ceiling(1.42*(c.size+c.gap+c.thickness+2*c.outline_thickness+c.center_dot_size))+4;
        Bounds = new Rectangle(bounds.Left+bounds.Width/2+c.offset_x-radius, bounds.Top+bounds.Height/2+c.offset_y-radius, radius*2,radius*2);
        if (!Visible) Show();
        Invalidate();
    }
    protected override void OnPaint(PaintEventArgs e) {
        base.OnPaint(e);
        CrosshairDrawing.Draw(e.Graphics,new(ClientSize.Width/2f,ClientSize.Height/2f),config);
    }
}

internal sealed class PreviewPanel : Panel
{
    [System.ComponentModel.DesignerSerializationVisibility(System.ComponentModel.DesignerSerializationVisibility.Hidden)]
    public Crosshair Config { get; set; } = new();
    public PreviewPanel() { DoubleBuffered = true; BackColor = Theme.Base; Size = new Size(220,220); }
    protected override void OnPaint(PaintEventArgs e) {
        base.OnPaint(e);
        using var pen = new Pen(Theme.Line);
        for (int x=0;x<Width;x+=20) e.Graphics.DrawLine(pen,x,0,x,Height);
        for (int y=0;y<Height;y+=20) e.Graphics.DrawLine(pen,0,y,Width,y);
        CrosshairDrawing.Draw(e.Graphics,new(Width/2f+Config.offset_x,Height/2f+Config.offset_y),Config);
    }
}

internal sealed class StatusOverlay : PassiveOverlay
{
    private readonly System.Windows.Forms.Timer timer = new() { Interval = 1000 };
    private readonly System.Diagnostics.Stopwatch session = new();
    private readonly DragWorker worker;
    private Settings config = new();
    private string label = "";
    public StatusOverlay(DragWorker worker) {
        this.worker = worker;
        timer.Tick += (_,_) => Tick();
    }
    public void Apply(Settings s) {
        config = s.Copy();
        if (s.overlay) { Tick(); if (!Visible) Show(); timer.Start(); }
        else { timer.Stop(); Hide(); }
    }
    private void Tick() {
        if (DragWorker.GameForeground()) session.Start(); else session.Stop();
        var parts = new List<string>();
        if (config.clock) parts.Add(DateTime.Now.ToString("HH:mm:ss"));
        if (config.elapsed) parts.Add("Time " + session.Elapsed.ToString(@"hh\:mm\:ss"));
        if (config.counter) parts.Add("Select " + worker.Count);
        var next = parts.Count == 0 ? "Leos Macros" : string.Join("   |   ",parts);
        if (next != label) { label = next; Size = TextRenderer.MeasureText(label,Theme.Font) + new Size(24,14); Invalidate(); }
        var a = Screen.PrimaryScreen!.WorkingArea;
        Location = new(config.position.Contains("left") ? a.Left+12 : a.Right-Width-12,
            config.position.Contains("Top") ? a.Top+12 : a.Bottom-Height-12);
    }
    protected override void OnPaint(PaintEventArgs e) {
        e.Graphics.Clear(Theme.Surface);
        TextRenderer.DrawText(e.Graphics,label,Theme.Font,ClientRectangle,Theme.Text,TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter);
    }
    protected override void Dispose(bool disposing) { if (disposing) timer.Dispose(); base.Dispose(disposing); }
}
