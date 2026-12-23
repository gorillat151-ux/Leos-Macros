using System.Runtime.InteropServices;

namespace LeosMacros;

internal static class Program
{
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] private static extern IntPtr FindWindow(string? cls, string title);
    [DllImport("user32.dll")] private static extern bool ShowWindow(IntPtr hwnd, int cmd);
    [DllImport("user32.dll")] private static extern bool SetForegroundWindow(IntPtr hwnd);
    [STAThread]
    static void Main(string[] args) {
        ApplicationConfiguration.Initialize();
        if (args.Length > 0 && (args[0] == "--smoke-test" || args[0] == "--benchmark")) {
            using var test = new MainForm(new Settings { enabled = false, overlay = false }, _ => {});
            test.AllowClose = true;
            if (args[0] == "--benchmark") {
                using var timer = new System.Windows.Forms.Timer { Interval = 8000 };
                timer.Tick += (_,_) => { timer.Stop(); test.Close(); };
                test.Shown += (_,_) => timer.Start();
                Application.Run(test);
                return;
            }
            test.Shown += (_,_) => test.BeginInvoke(() => {
                try {
                    if (args.Length > 1) {
                        if (args.Length > 2 && args[2] == "crosshair") {
                            test.Controls.Find("CrosshairNavigation",true).OfType<Button>().First().PerformClick();
                            Application.DoEvents();
                        }
                        using var bitmap = new Bitmap(test.Width,test.Height);
                        test.DrawToBitmap(bitmap,new Rectangle(Point.Empty,bitmap.Size));
                        bitmap.Save(args[1],System.Drawing.Imaging.ImageFormat.Png);
                    }
                } catch { Environment.ExitCode = 1; }
                test.Close();
            });
            Application.Run(test);
            return;
        }
        using var mutex = new Mutex(true, @"Local\LeosMacrosNative", out bool first);
        if (!first) {
            var hwnd = FindWindow(null, "Leos Macros");
            if (hwnd != IntPtr.Zero) { ShowWindow(hwnd, 9); SetForegroundWindow(hwnd); }
            return;
        }
        Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
        Application.ThreadException += (_, e) => MessageBox.Show(e.Exception.Message, "Leos Macros");
        var settings = Settings.Load();
        using var worker = new DragWorker(settings);
        using var crosshair = new CrosshairOverlay();
        using var status = new StatusOverlay(worker);
        crosshair.Apply(settings.crosshair);
        status.Apply(settings);
        using var form = new MainForm(settings, next => {
            worker.Configure(next); crosshair.Apply(next.crosshair); status.Apply(next);
        });
        using var menu = new ContextMenuStrip();
        menu.Items.Add("Open settings", null, (_,_) => { form.Show(); form.WindowState = FormWindowState.Normal; form.Activate(); });
        menu.Items.Add("Quit", null, (_,_) => { form.AllowClose = true; Application.Exit(); });
        using var tray = new NotifyIcon { Text = "Leos Macros", Icon = SystemIcons.Application, ContextMenuStrip = menu, Visible = true };
        tray.DoubleClick += (_,_) => { form.Show(); form.Activate(); };
        Application.Run(form);
    }
}
