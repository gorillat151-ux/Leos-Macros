using System.Drawing.Drawing2D;
using System.Runtime.InteropServices;

namespace LeosMacros;

internal static class UiPaint
{
    public static GraphicsPath Round(Rectangle r, int radius) {
        var path = new GraphicsPath();
        int d = Math.Min(radius * 2, Math.Min(r.Width,r.Height));
        if (d <= 0) { path.AddRectangle(r); return path; }
        path.AddArc(r.Left,r.Top,d,d,180,90);
        path.AddArc(r.Right-d,r.Top,d,d,270,90);
        path.AddArc(r.Right-d,r.Bottom-d,d,d,0,90);
        path.AddArc(r.Left,r.Bottom-d,d,d,90,90);
        path.CloseFigure(); return path;
    }
}

internal sealed class StudioButton : Button
{
    private bool hover;
    public StudioButton() {
        FlatStyle = FlatStyle.Flat;
        Cursor = Cursors.Hand;
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true);
        MouseEnter += (_,_) => { hover=true; Invalidate(); };
        MouseLeave += (_,_) => { hover=false; Invalidate(); };
        GotFocus += (_,_) => Invalidate(); LostFocus += (_,_) => Invalidate();
    }
    protected override void OnPaint(PaintEventArgs e) {
        var g=e.Graphics; g.SmoothingMode=SmoothingMode.AntiAlias;
        var r=new Rectangle(0,0,Width-1,Height-1);
        if (r.Width < 1 || r.Height < 1) return;
        using var path=UiPaint.Round(r,9);
        var fill=hover ? ControlPaint.Light(BackColor,.12f) : BackColor;
        using var brush=new SolidBrush(fill); g.FillPath(brush,path);
        using var pen=new Pen(Focused ? Theme.Accent : Theme.Line); g.DrawPath(pen,path);
        TextRenderer.DrawText(g,Text,Font,ClientRectangle,ForeColor,
            TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis);
        if (Focused) { var focus=Rectangle.Inflate(r,-4,-4); ControlPaint.DrawFocusRectangle(g,focus,ForeColor,fill); }
    }
}

internal sealed class StudioCard : Panel
{
    public StudioCard() {
        BackColor=Theme.Surface; Padding=new Padding(16); Margin=new Padding(5);
        DoubleBuffered=true;
    }
    protected override void OnPaintBackground(PaintEventArgs e) {
        using var background=new SolidBrush(Theme.Base);
        e.Graphics.FillRectangle(background,ClientRectangle);
        if (Width < 2 || Height < 2) return;
        e.Graphics.SmoothingMode=SmoothingMode.AntiAlias;
        using var path=UiPaint.Round(new Rectangle(0,0,Width-1,Height-1),13);
        using var brush=new SolidBrush(Theme.Surface);
        using var pen=new Pen(Theme.Line);
        e.Graphics.FillPath(brush,path); e.Graphics.DrawPath(pen,path);
    }
}

internal sealed class BrandMark : Control
{
    public BrandMark() { Size=new Size(46,46); SetStyle(ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.SupportsTransparentBackColor,true); BackColor=Color.Transparent; }
    protected override void OnPaint(PaintEventArgs e) {
        var g=e.Graphics; g.SmoothingMode=SmoothingMode.AntiAlias;
        using var path=UiPaint.Round(new Rectangle(1,1,Width-3,Height-3),13);
        using var fill=new SolidBrush(Theme.Accent); g.FillPath(fill,path);
        using var ink=new SolidBrush(Theme.Base);
        g.FillPolygon(ink,[new Point(13,11),new Point(19,11),new Point(19,29),new Point(33,29),new Point(30,35),new Point(13,35)]);
    }
}

internal sealed class StudioCombo : ComboBox
{
    [DllImport("user32.dll")] private static extern bool GetClientRect(IntPtr hwnd, out RectangleNative rect);
    [StructLayout(LayoutKind.Sequential)] private struct RectangleNative { public int Left, Top, Right, Bottom; }
    public StudioCombo() {
        DropDownStyle=ComboBoxStyle.DropDownList; FlatStyle=FlatStyle.Flat; Width=155;
        BackColor=Theme.Surface; ForeColor=Theme.Text;
        DrawMode=DrawMode.OwnerDrawFixed;
    }
    protected override void OnDrawItem(DrawItemEventArgs e) {
        using var fill=new SolidBrush((e.State & DrawItemState.Selected) != 0 ? Theme.Line : Theme.Surface);
        e.Graphics.FillRectangle(fill,e.Bounds);
        if (e.Index >= 0) TextRenderer.DrawText(e.Graphics,GetItemText(Items[e.Index]),Font,e.Bounds,Theme.Text,
            TextFormatFlags.VerticalCenter|TextFormatFlags.Left|TextFormatFlags.EndEllipsis);
    }
    private void PaintClosed(Graphics g) {
        var r=ClientRectangle;
        if (r.Width < 25 || r.Height < 5) return;
        using var background=new SolidBrush(Theme.Surface);
        g.FillRectangle(background,r);
        g.SmoothingMode=SmoothingMode.AntiAlias;
        using var path=UiPaint.Round(new Rectangle(0,0,r.Width-1,r.Height-1),7);
        using var fill=new SolidBrush(Theme.Surface);
        using var border=new Pen(Focused ? Theme.Accent : Theme.Line);
        g.FillPath(fill,path); g.DrawPath(border,path);
        TextRenderer.DrawText(g,SelectedItem?.ToString() ?? "",Font,new Rectangle(9,0,r.Width-32,r.Height),Theme.Text,
            TextFormatFlags.VerticalCenter|TextFormatFlags.Left|TextFormatFlags.EndEllipsis);
        using var arrow=new SolidBrush(Theme.Muted);
        int x=r.Width-15, y=r.Height/2;
        g.FillPolygon(arrow,[new Point(x-4,y-2),new Point(x+4,y-2),new Point(x,y+3)]);
    }
    protected override void WndProc(ref Message m) {
        base.WndProc(ref m);
        if (!IsHandleCreated || IsDisposed) return;
        if (m.Msg == 0x000F) {
            using var g=Graphics.FromHwnd(Handle); PaintClosed(g);
        } else if ((m.Msg == 0x0317 || m.Msg == 0x0318) && m.WParam != IntPtr.Zero) {
            using var g=Graphics.FromHdc(m.WParam); PaintClosed(g);
        }
    }
}

internal sealed class StudioCheck : CheckBox
{
    public StudioCheck() { SetStyle(ControlStyles.UserPaint|ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer, true); MinimumSize=new Size(0,26); }
    protected override void OnCheckedChanged(EventArgs e) { base.OnCheckedChanged(e); Invalidate(); }
    protected override void OnPaint(PaintEventArgs e) {
        var g=e.Graphics; g.SmoothingMode=SmoothingMode.AntiAlias;
        var box=new Rectangle(1,(Height-17)/2,16,16);
        using var path=UiPaint.Round(box,4);
        using var fill=new SolidBrush(Checked ? Theme.Accent : Theme.Base);
        using var pen=new Pen(Focused ? Theme.Accent : Theme.Line);
        g.FillPath(fill,path); g.DrawPath(pen,path);
        if (Checked) {
            using var tick=new Pen(Theme.Base,2) { StartCap=LineCap.Round, EndCap=LineCap.Round };
            g.DrawLines(tick,[new Point(box.Left+4,box.Top+8),new Point(box.Left+7,box.Top+11),new Point(box.Left+12,box.Top+5)]);
        }
        TextRenderer.DrawText(g,Text,Font,new Rectangle(26,0,Math.Max(1,Width-26),Height),ForeColor,
            TextFormatFlags.VerticalCenter|TextFormatFlags.Left);
        if (Focused) ControlPaint.DrawFocusRectangle(g,Rectangle.Inflate(ClientRectangle,-1,-1),ForeColor,BackColor);
    }
}
