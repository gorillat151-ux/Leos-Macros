namespace LeosMacros;

internal static class Theme
{
    public static readonly Color Base = Color.FromArgb(16,27,36);
    public static readonly Color Surface = Color.FromArgb(26,42,53);
    public static readonly Color Line = Color.FromArgb(53,75,89);
    public static readonly Color Text = Color.FromArgb(229,241,243);
    public static readonly Color Muted = Color.FromArgb(154,176,187);
    public static readonly Color Accent = Color.FromArgb(82,219,194);
    public static readonly Font Font = new("Segoe UI", 10);
}

internal sealed class MainForm : Form
{
    private Settings saved;
    private readonly Action<Settings> apply;
    private bool loading;
    [System.ComponentModel.DesignerSerializationVisibility(System.ComponentModel.DesignerSerializationVisibility.Hidden)]
    public bool AllowClose { get; set; }
    private readonly CheckBox enabled = Check("Enable drag"), overlay = Check("Show overlay"),
        clock = Check("Show current time"), elapsed = Check("Show session time"), counter = Check("Show selection count");
    private readonly ComboBox trigger = Combo(Settings.Keys), select = Combo(Settings.Keys), position = Combo(Settings.Positions);
    private readonly NumericUpDown delay = Number(0,80);
    private readonly CheckBox crossEnabled = Check("Crosshair enabled"), outline = Check("Outline"), dot = Check("Center dot");
    private readonly ComboBox shape = Combo(Crosshair.Shapes);
    private readonly NumericUpDown size = Number(1,80), thickness = Number(1,20), gap = Number(0,40),
        rotation = Number(0,359), outlineSize = Number(0,8), dotSize = Number(1,12),
        offsetX = Number(-200,200), offsetY = Number(-200,200), opacity = Number(10,100);
    private readonly Button color = Button("Color"), outlineColor = Button("Outline color");
    private Color ink = Color.Lime, border = Color.Black;
    private readonly PreviewPanel preview = new() { Margin = new Padding(12) };
    private readonly Label status = new() { AutoSize = true, ForeColor = Theme.Muted };
    public MainForm(Settings settings, Action<Settings> apply) {
        saved = settings.Copy(); this.apply = apply;
        Text = "Leos Macros"; StartPosition = FormStartPosition.CenterScreen;
        MinimumSize = new Size(700,640); Size = new Size(840,760);
        BackColor = Theme.Base; ForeColor = Theme.Text; Font = Theme.Font;
        Padding = new Padding(22);
        var root = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 1, RowCount = 4 };
        root.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        root.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        root.RowStyles.Add(new RowStyle(SizeType.Percent,100));
        root.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        Controls.Add(root);
        var header = new TableLayoutPanel { Dock = DockStyle.Fill, AutoSize = true, ColumnCount = 3, Padding = new Padding(0,0,0,16) };
        header.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
        header.Controls.Add(new BrandMark { Anchor = AnchorStyles.Left, Margin = new Padding(0,5,12,5) },0,0);
        var titles = new FlowLayoutPanel { FlowDirection = FlowDirection.TopDown, AutoSize = true, WrapContents = false };
        titles.Controls.Add(new Label { Text = "Leos Macros", Font = new Font("Segoe UI",19,FontStyle.Bold), AutoSize = true });
        titles.Controls.Add(new Label { Text = "Windows desktop workspace", ForeColor = Theme.Muted, AutoSize = true });
        header.Controls.Add(titles,1,0);
        var build = Button("Open shortcut build file");
        build.Click += (_,_) => {
            try { System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo("notepad.exe") {
                ArgumentList = { Path.Combine(Path.GetDirectoryName(Settings.FilePath)!, "BuildShortcut.bat") }
            }); } catch (Exception e) { MessageBox.Show(this,e.Message,"Open build file"); }
        };
        header.Controls.Add(build,2,0); root.Controls.Add(header,0,0);
        var navigation = new FlowLayoutPanel { AutoSize = true, Dock = DockStyle.Fill, Padding = new Padding(0,0,0,8) };
        var dragNav = Button("Drag",true); var crossNav = Button("Crosshair");
        crossNav.Name="CrosshairNavigation";
        navigation.Controls.AddRange([dragNav,crossNav]); root.Controls.Add(navigation,0,1);
        var content = new Panel { Dock = DockStyle.Fill, BackColor = Theme.Base };
        root.Controls.Add(content,0,2);
        var dragPage = Page("Drag");
        dragPage.AutoScroll = true;
        var drag = FormTable();
        Row(drag,"Edit key",trigger); Row(drag,"Select key",select); Row(drag,"Selection delay (ms)",delay); Row(drag,"Overlay position",position);
        var display = FormTable();
        display.Controls.Add(enabled); display.Controls.Add(overlay); display.Controls.Add(clock); display.Controls.Add(elapsed); display.Controls.Add(counter);
        var dragLayout = Columns(57,43);
        dragLayout.Controls.Add(Card("Key settings","Configure the input timing.",drag),0,0);
        dragLayout.Controls.Add(Card("Display & status","Choose what appears on screen.",display),1,0);
        var dragStack = StackPage("Drag controls","Configure input and on-screen indicators.",dragLayout);
        dragPage.Controls.Add(dragStack);
        var crossPage = Page("Crosshair");
        var scroll = new Panel { Dock = DockStyle.Fill, AutoScroll = true, Padding = new Padding(14) };
        var crossLayout = Columns(59,41);
        var fields = FormTable();
        fields.Controls.Add(crossEnabled);
        Row(fields,"Shape",shape); Row(fields,"Size",size); Row(fields,"Thickness",thickness); Row(fields,"Gap",gap);
        Row(fields,"Rotation",rotation); Row(fields,"Color",color); fields.Controls.Add(outline);
        Row(fields,"Outline width",outlineSize); Row(fields,"Outline color",outlineColor);
        Row(fields,"Opacity (%)",opacity); fields.Controls.Add(dot); Row(fields,"Dot size",dotSize);
        Row(fields,"Offset X",offsetX); Row(fields,"Offset Y",offsetY);
        var actions = new FlowLayoutPanel { AutoSize = true };
        var import = Button("Import JSON"); var export = Button("Export JSON"); var png = Button("Export PNG");
        import.Click += (_,_) => Import(); export.Click += (_,_) => Export(false); png.Click += (_,_) => Export(true);
        actions.Controls.AddRange([import,export,png]); fields.Controls.Add(actions);
        var right = FormTable();
        right.Controls.Add(preview);
        right.Controls.Add(new Label { Text = "Updates as you edit", ForeColor = Theme.Muted, AutoSize = true });
        crossLayout.Controls.Add(Card("Appearance","Adjust the overlay design.",fields),0,0);
        crossLayout.Controls.Add(Card("Live preview","Changes appear instantly.",right),1,0);
        scroll.Controls.Add(StackPage("Crosshair designer","Customize the preview and overlay.",crossLayout)); crossPage.Controls.Add(scroll);
        dragPage.Dock = DockStyle.Fill; crossPage.Dock = DockStyle.Fill;
        content.Controls.Add(dragPage); content.Controls.Add(crossPage);
        void SelectPage(bool cross) {
            dragPage.Visible = !cross; crossPage.Visible = cross;
            dragNav.BackColor = cross ? Theme.Surface : Theme.Accent;
            dragNav.ForeColor = cross ? Theme.Text : Theme.Base;
            crossNav.BackColor = cross ? Theme.Accent : Theme.Surface;
            crossNav.ForeColor = cross ? Theme.Base : Theme.Text;
        }
        dragNav.Click += (_,_) => SelectPage(false); crossNav.Click += (_,_) => SelectPage(true);
        SelectPage(false);
        var footer = new FlowLayoutPanel { Dock = DockStyle.Fill, AutoSize = true, Padding = new Padding(0,14,0,0) };
        var defaults = Button("Defaults"); var save = Button("Save settings",true);
        defaults.Click += (_,_) => LoadFields(new Settings());
        save.Click += (_,_) => SaveFields();
        footer.Controls.Add(defaults); footer.Controls.Add(save); footer.Controls.Add(status);
        root.Controls.Add(footer,0,3);
        color.Click += (_,_) => Pick(false); outlineColor.Click += (_,_) => Pick(true);
        foreach (var n in new[] { size,thickness,gap,rotation,outlineSize,dotSize,offsetX,offsetY,opacity })
            n.ValueChanged += (_,_) => Live();
        foreach (var c in new[] { crossEnabled,outline,dot }) c.CheckedChanged += (_,_) => Live();
        shape.SelectedIndexChanged += (_,_) => Live();
        LoadFields(saved);
    }
    private static CheckBox Check(string text) => new StudioCheck { Text = text, AutoSize = true, ForeColor = Theme.Text, Margin = new Padding(6) };
    private static ComboBox Combo(string[] items) {
        var b = new StudioCombo();
        b.Items.AddRange(items); if (items.Length > 0) b.SelectedIndex = 0; return b;
    }
    private static NumericUpDown Number(int min,int max) => new() { Minimum = min, Maximum = max, Width = 90, BackColor = Theme.Surface, ForeColor = Theme.Text, BorderStyle = BorderStyle.FixedSingle };
    private static Button Button(string text,bool primary=false) => new StudioButton {
        Text = text, AutoSize = true, FlatStyle = FlatStyle.Flat, BackColor = primary ? Theme.Accent : Theme.Surface,
        ForeColor = primary ? Theme.Base : Theme.Text, Padding = new Padding(10,5,10,5), Margin = new Padding(5)
    };
    private static Panel Page(string title) => new() { BackColor = Theme.Base, ForeColor = Theme.Text, Padding = new Padding(8) };
    private static TableLayoutPanel Columns(int left,int right) {
        var table = new TableLayoutPanel { Dock=DockStyle.Top, AutoSize=true, AutoSizeMode=AutoSizeMode.GrowAndShrink, ColumnCount=2 };
        table.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,left));
        table.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,right));
        return table;
    }
    private static StudioCard Card(string title,string description,Control body) {
        var card = new StudioCard { Dock=DockStyle.Fill, AutoSize=true, AutoSizeMode=AutoSizeMode.GrowAndShrink };
        var stack = new TableLayoutPanel { Dock=DockStyle.Top, AutoSize=true, ColumnCount=1, RowCount=3 };
        stack.Controls.Add(new Label { Text=title, Font=new Font("Segoe UI",14,FontStyle.Bold), ForeColor=Theme.Text, AutoSize=true, Margin=new Padding(3,2,3,3) },0,0);
        stack.Controls.Add(new Label { Text=description, ForeColor=Theme.Muted, AutoSize=true, Margin=new Padding(3,0,3,12) },0,1);
        body.Dock=DockStyle.Top; stack.Controls.Add(body,0,2);
        card.Controls.Add(stack); return card;
    }
    private static TableLayoutPanel StackPage(string title,string description,Control body) {
        var stack=new TableLayoutPanel { Dock=DockStyle.Top, AutoSize=true, ColumnCount=1, RowCount=3 };
        stack.Controls.Add(new Label { Text=title, Font=new Font("Segoe UI",18,FontStyle.Bold), ForeColor=Theme.Text, AutoSize=true, Margin=new Padding(5,2,5,0) },0,0);
        stack.Controls.Add(new Label { Text=description, ForeColor=Theme.Muted, AutoSize=true, Margin=new Padding(5,0,5,12) },0,1);
        stack.Controls.Add(body,0,2); return stack;
    }
    private static FlowLayoutPanel FormTable() => new() { Dock = DockStyle.Top, AutoSize = true, FlowDirection = FlowDirection.TopDown, WrapContents = false };
    private static void Row(FlowLayoutPanel parent,string title,Control control) {
        var row = new FlowLayoutPanel { AutoSize = true, WrapContents = false, Margin = new Padding(3) };
        row.Controls.Add(new Label { Text = title, Width = 125, Height = 26, TextAlign = ContentAlignment.MiddleLeft });
        row.Controls.Add(control); parent.Controls.Add(row);
    }
    private static void Set(ComboBox box,string value) { int i = box.Items.IndexOf(value); if (i >= 0) box.SelectedIndex = i; }
    private static void Set(NumericUpDown n,int value) => n.Value = Math.Clamp(value,(int)n.Minimum,(int)n.Maximum);
    private void LoadFields(Settings s) {
        loading = true;
        enabled.Checked=s.enabled; overlay.Checked=s.overlay; clock.Checked=s.clock; elapsed.Checked=s.elapsed; counter.Checked=s.counter;
        Set(trigger,s.trigger); Set(select,s.select); Set(position,s.position); Set(delay,s.delay_ms);
        var c=s.crosshair; crossEnabled.Checked=c.enabled; outline.Checked=c.outline; dot.Checked=c.center_dot; Set(shape,c.shape);
        Set(size,c.size); Set(thickness,c.thickness); Set(gap,c.gap); Set(rotation,c.rotation); Set(outlineSize,c.outline_thickness);
        Set(dotSize,c.center_dot_size); Set(offsetX,c.offset_x); Set(offsetY,c.offset_y); Set(opacity,(int)Math.Round(c.opacity*100));
        ink=ColorTranslator.FromHtml(c.color); border=ColorTranslator.FromHtml(c.outline_color);
        color.BackColor=ink; outlineColor.BackColor=border; color.ForeColor=Contrast(ink); outlineColor.ForeColor=Contrast(border);
        loading=false; preview.Config=ReadCross(); preview.Invalidate();
    }
    private static Color Contrast(Color c) => c.GetBrightness() > .5 ? Theme.Base : Color.White;
    private Crosshair ReadCross() => new() {
        enabled=crossEnabled.Checked, shape=shape.Text, size=(int)size.Value, thickness=(int)thickness.Value, gap=(int)gap.Value,
        rotation=(int)rotation.Value, outline=outline.Checked, outline_thickness=(int)outlineSize.Value,
        color=ColorTranslator.ToHtml(ink), outline_color=ColorTranslator.ToHtml(border), opacity=(double)opacity.Value/100,
        center_dot=dot.Checked, center_dot_size=(int)dotSize.Value, offset_x=(int)offsetX.Value, offset_y=(int)offsetY.Value
    };
    private void Live() {
        if (loading) return;
        var c=ReadCross(); preview.Config=c; preview.Invalidate();
        var s=saved.Copy(); s.crosshair=c; apply(s);
    }
    private void Pick(bool isBorder) {
        using var dialog = new ColorDialog { Color = isBorder ? border : ink, FullOpen = true };
        if (dialog.ShowDialog(this) != DialogResult.OK) return;
        if (isBorder) { border=dialog.Color; outlineColor.BackColor=border; outlineColor.ForeColor=Contrast(border); }
        else { ink=dialog.Color; color.BackColor=ink; color.ForeColor=Contrast(ink); }
        Live();
    }
    private void SaveFields() {
        if (trigger.Text == select.Text) { MessageBox.Show(this,"Choose two different keys."); return; }
        var s=new Settings { trigger=trigger.Text, select=select.Text, position=position.Text, delay_ms=(int)delay.Value,
            enabled=enabled.Checked, overlay=overlay.Checked, clock=clock.Checked, elapsed=elapsed.Checked,
            counter=counter.Checked, crosshair=ReadCross() };
        try { s.Save(); saved=s; apply(s); status.Text="Settings saved"; }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { MessageBox.Show(this,e.Message,"Save failed"); }
    }
    private void Import() {
        using var d=new OpenFileDialog { Filter="JSON (*.json)|*.json" };
        if (d.ShowDialog(this) != DialogResult.OK) return;
        try {
            var c=System.Text.Json.JsonSerializer.Deserialize<Crosshair>(File.ReadAllText(d.FileName)) ?? new();
            c.Validate(); var s=saved.Copy(); s.crosshair=c; LoadFields(s); Live();
        } catch (Exception e) when (e is IOException or System.Text.Json.JsonException or UnauthorizedAccessException) { MessageBox.Show(this,e.Message,"Import failed"); }
    }
    private void Export(bool image) {
        using var d=new SaveFileDialog { Filter=image ? "PNG (*.png)|*.png" : "JSON (*.json)|*.json", FileName=image ? "crosshair.png" : "crosshair.json" };
        if (d.ShowDialog(this) != DialogResult.OK) return;
        try {
            var c=ReadCross();
            if (image) {
                using var bmp=new Bitmap(256,256); using var g=Graphics.FromImage(bmp);
                CrosshairDrawing.Draw(g,new(128,128),c); bmp.Save(d.FileName,System.Drawing.Imaging.ImageFormat.Png);
            } else File.WriteAllText(d.FileName,System.Text.Json.JsonSerializer.Serialize(c,new System.Text.Json.JsonSerializerOptions { WriteIndented=true }));
        } catch (Exception e) when (e is IOException or UnauthorizedAccessException or System.Runtime.InteropServices.ExternalException) { MessageBox.Show(this,e.Message,"Export failed"); }
    }
    protected override void OnFormClosing(FormClosingEventArgs e) {
        if (!AllowClose && e.CloseReason == CloseReason.UserClosing) { e.Cancel=true; Hide(); return; }
        base.OnFormClosing(e);
    }
}
