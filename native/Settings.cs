using System.Text.Json;
using System.Text.Json.Serialization;

namespace LeosMacros;

public sealed class Settings
{
    public string trigger { get; set; } = "e";
    public string select { get; set; } = "ä";
    public bool enabled { get; set; } = true;
    public bool overlay { get; set; } = true;
    public bool clock { get; set; } = true;
    public bool elapsed { get; set; } = true;
    public bool counter { get; set; }
    public string position { get; set; } = "Top left";
    public int delay_ms { get; set; } = 16;
    public Crosshair crosshair { get; set; } = new();
    public static readonly string FilePath = Path.Combine(
        Environment.GetEnvironmentVariable("LEOS_MACROS_HOME") ?? AppContext.BaseDirectory, "settings.json");
    public static readonly string[] Positions = ["Top left", "Top right", "Bottom left", "Bottom right"];
    public static readonly string[] Keys = "abcdefghijklmnopqrstuvwxyzäöü".Select(c => c.ToString()).ToArray();
    private static readonly JsonSerializerOptions Options = new() { WriteIndented = true };
    public static Settings Load()
    {
        try {
            var s = JsonSerializer.Deserialize<Settings>(File.ReadAllText(FilePath)) ?? new();
            s.Validate();
            return s;
        } catch (Exception e) when (e is IOException or JsonException or UnauthorizedAccessException) { return new(); }
    }
    public void Validate()
    {
        if (!Keys.Contains(trigger) || !Keys.Contains(select) || trigger == select) { trigger = "e"; select = "ä"; }
        delay_ms = Math.Clamp(delay_ms, 0, 80);
        if (!Positions.Contains(position)) position = Positions[0];
        crosshair ??= new();
        crosshair.Validate();
    }
    public void Save()
    {
        Validate();
        var temp = FilePath + ".tmp";
        File.WriteAllText(temp, JsonSerializer.Serialize(this, Options));
        File.Move(temp, FilePath, true);
    }
    public Settings Copy() => JsonSerializer.Deserialize<Settings>(JsonSerializer.Serialize(this))!;
}

public sealed class Crosshair
{
    public bool enabled { get; set; }
    public string shape { get; set; } = "Cross";
    public int size { get; set; } = 12;
    public int thickness { get; set; } = 2;
    public int gap { get; set; } = 4;
    public bool outline { get; set; } = true;
    public int outline_thickness { get; set; } = 1;
    public string outline_color { get; set; } = "#000000";
    public string color { get; set; } = "#00FF88";
    public double opacity { get; set; } = .95;
    public bool center_dot { get; set; } = true;
    public int center_dot_size { get; set; } = 2;
    public int rotation { get; set; }
    public int offset_x { get; set; }
    public int offset_y { get; set; }
    public static readonly string[] Shapes = ["Cross", "Dot", "Circle", "Cross + Dot", "T-Shape", "Plus Thin", "Chevron"];
    public void Validate()
    {
        if (!Shapes.Contains(shape)) shape = "Cross";
        size = Math.Clamp(size, 1, 80); thickness = Math.Clamp(thickness, 1, 20);
        gap = Math.Clamp(gap, 0, 40); outline_thickness = Math.Clamp(outline_thickness, 0, 8);
        center_dot_size = Math.Clamp(center_dot_size, 1, 12); rotation = Math.Clamp(rotation, 0, 359);
        offset_x = Math.Clamp(offset_x, -200, 200); offset_y = Math.Clamp(offset_y, -200, 200);
        opacity = double.IsFinite(opacity) ? Math.Clamp(opacity, .1, 1) : .95;
        if (!ValidColor(color)) color = "#00FF88";
        if (!ValidColor(outline_color)) outline_color = "#000000";
    }
    public static bool ValidColor(string? s) => s is { Length: 7 } && s[0] == '#' && s.Skip(1).All(Uri.IsHexDigit);
}
