using System.Runtime.InteropServices;
using System.Text;
using System.Diagnostics;

namespace LeosMacros;

// Port of the existing desktop input worker. Input is restricted to the foreground game.
internal sealed class DragWorker : IDisposable
{
    [DllImport("user32.dll")] private static extern short GetAsyncKeyState(int key);
    [DllImport("user32.dll")] private static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] private static extern int GetWindowText(IntPtr hwnd, StringBuilder text, int length);
    [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr hwnd, IntPtr pid);
    [DllImport("user32.dll")] private static extern IntPtr GetKeyboardLayout(uint thread);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] private static extern short VkKeyScanEx(char ch, IntPtr layout);
    [DllImport("user32.dll")] private static extern uint MapVirtualKeyEx(uint code, uint kind, IntPtr layout);
    [DllImport("user32.dll", SetLastError = true)] private static extern uint SendInput(uint count, INPUT[] input, int size);
    [StructLayout(LayoutKind.Sequential)] private struct INPUT { public uint type; public UNION data; }
    [StructLayout(LayoutKind.Explicit)] private struct UNION {
        [FieldOffset(0)] public KEYBOARD keyboard;
        [FieldOffset(0)] public MOUSE mouse;
    }
    [StructLayout(LayoutKind.Sequential)] private struct KEYBOARD { public ushort vk, scan; public uint flags, time; public UIntPtr extra; }
    [StructLayout(LayoutKind.Sequential)] private struct MOUSE { public int x, y; public uint data, flags, time; public UIntPtr extra; }
    private volatile Settings settings;
    private readonly CancellationTokenSource stop = new();
    private readonly Thread thread;
    private int count;
    public int Count => Volatile.Read(ref count);
    public string? Error { get; private set; }
    public DragWorker(Settings initial) {
        settings = initial.Copy();
        thread = new Thread(Run) { IsBackground = true, Name = "Drag worker" };
        thread.Start();
    }
    public void Configure(Settings next) => settings = next.Copy();
    public static bool GameForeground() {
        var title = new StringBuilder(512);
        GetWindowText(GetForegroundWindow(), title, title.Capacity);
        return title.ToString().Contains("fortnite", StringComparison.OrdinalIgnoreCase);
    }
    private static void Send(uint scan, bool down) {
        var input = new INPUT { type = 1, data = new UNION { keyboard = new KEYBOARD { scan = (ushort)scan, flags = down ? 8u : 10u } } };
        if (SendInput(1, [input], Marshal.SizeOf<INPUT>()) != 1)
            throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
    }
    private void Run() {
        uint held = 0;
        long pressed = 0;
        string? lastKey = null;
        try {
            while (!stop.IsCancellationRequested) {
                var s = settings;
                uint desired = 0;
                var hwnd = IntPtr.Zero;
                var layout = IntPtr.Zero;
                short trigger = -1;
                if (s.enabled && s.trigger[0] <= 127) trigger = (short)char.ToUpperInvariant(s.trigger[0]);
                else if (s.enabled && GameForeground()) {
                    hwnd = GetForegroundWindow();
                    layout = GetKeyboardLayout(GetWindowThreadProcessId(hwnd, IntPtr.Zero));
                    trigger = VkKeyScanEx(s.trigger[0], layout);
                }
                if (s.enabled && trigger >= 0 && (trigger & 0xff00) == 0 &&
                    (GetAsyncKeyState(trigger) & 0x8000) != 0 && GameForeground()) {
                    if (layout == IntPtr.Zero) {
                        hwnd = GetForegroundWindow();
                        layout = GetKeyboardLayout(GetWindowThreadProcessId(hwnd, IntPtr.Zero));
                    }
                    var key = s.trigger + s.select + layout;
                    if (key != lastKey) { lastKey = key; pressed = Stopwatch.GetTimestamp(); }
                    if (Stopwatch.GetElapsedTime(pressed).TotalMilliseconds >= s.delay_ms) {
                        short select = VkKeyScanEx(s.select[0], layout);
                        if (select >= 0 && (select & 0xff00) == 0) desired = MapVirtualKeyEx((uint)select, 0, layout);
                    }
                } else lastKey = null;
                if (desired != held) {
                    if (held != 0) { Send(held, false); held = 0; }
                    if (desired != 0) { Send(desired, true); held = desired; Interlocked.Increment(ref count); }
                }
                stop.Token.WaitHandle.WaitOne(1);
            }
        } catch (Exception e) { Error = e.Message; }
        finally { if (held != 0) { try { Send(held, false); } catch { } } }
    }
    public void Dispose() { stop.Cancel(); thread.Join(1000); if (!thread.IsAlive) stop.Dispose(); }
}
