# Leos Macros

Windows-Desktop-App mit Drag-Macro und Custom Crosshair. Die aktuelle Oberfläche läuft mit C# und .NET 10 Windows Forms.

## Start

1. Windows und das [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0) installieren.
2. Repository vollständig herunterladen und entpacken.
3. `Start.ps1` mit PowerShell starten. Beim ersten Start wird die C#-App gebaut. Bei Änderungen am Quellcode wird sie erneut gebaut.
4. `BuildShortcut.bat` erstellt die Desktop-Verknüpfung. Der Button in der App öffnet die Batch-Datei in Notepad.

Die Verknüpfung verweist auf den Projektordner. Nach einem Umzug erneut erstellen.

## Funktionen

- Drag-Macro mit einstellbaren Edit- und Select-Tasten sowie Verzögerung
- Uhr, Sitzungszeit und Auswahlzähler als Overlay
- Custom Crosshair mit Live-Vorschau, Formen, Farbe, Kontur, Größe, Rotation und Position
- Crosshair als JSON importieren und exportieren oder als PNG speichern
- System-Tray und lokale Einstellungen

Das Drag-Macro reagiert auf die eingestellte Edit-Taste, wenn Fortnite im Vordergrund ist. Nach der Verzögerung wird die Select-Taste gehalten und beim Loslassen freigegeben. Spiele können synthetische Eingaben ignorieren. Vor der Nutzung die Regeln des Spiels prüfen.

## Leistung

Die C#-Version verwendet Windows Forms und zeichnet das Crosshair bei Änderungen neu. In einem einzelnen lokalen Leerlaufvergleich der Einstellungsfenster wurden rund 14,8 MB privater Speicher für C# und 24,5 MB für Python gemessen. Die Worker und Overlays waren dabei deaktiviert. Ein FPS-Gewinn im Spiel wurde nicht gemessen und ist nicht garantiert.

## Projektstruktur

- `native/` enthält die aktuelle C#-App.
- `app/` enthält die frühere Python/PyQt6-Version als Referenz.
- `tests/` enthält die Tests der Python-Version.
- `Start.ps1` baut und startet die C#-App.
- `BuildShortcut.bat` und `BuildShortcut.ps1` erstellen die Verknüpfung.

Lokale Einstellungen, Logs, Build-Ausgaben und private Obsidian-Notizen sind über `.gitignore` ausgeschlossen.

## C# bauen und testen

```powershell
dotnet build native/LeosMacros.csproj -c Release
dotnet run --project native/LeosMacros.csproj -c Release -- --smoke-test
```

Die Python-Tests können separat mit Python 3 und den Abhängigkeiten aus `app/requirements.txt` ausgeführt werden.
