# Leos Macros

Windows-Desktop-App mit Drag-Macro und Custom Crosshair. Die aktuelle Oberfläche läuft mit Python und PyQt6.

## Start

1. Windows und Python 3 installieren.
2. Repository vollständig herunterladen und entpacken.
3. `Start.ps1` mit PowerShell starten. Beim ersten Start wird eine virtuelle Python-Umgebung eingerichtet und bei Bedarf PyQt6 installiert.
4. `BuildShortcut.bat` erstellt die Desktop-Verknüpfung. Der Button in der App öffnet die Batch-Datei in Notepad.

Das Schließen des Einstellungsfensters beendet die App samt Overlays.

Die Verknüpfung verweist auf den Projektordner. Nach einem Umzug erneut erstellen.

## Funktionen

- Drag-Macro mit einstellbaren Edit- und Select-Tasten sowie Verzögerung
- Uhr, Sitzungszeit und Auswahlzähler als Overlay
- Custom Crosshair mit Live-Vorschau, Formen, Farbe, Kontur, Größe, Rotation und Position
- Mit „Center crosshair“ die Crosshair-Offsets auf null zurücksetzen
- Crosshair als JSON importieren und exportieren oder als PNG speichern
- System-Tray und lokale Einstellungen

Das Drag-Macro reagiert auf die eingestellte Edit-Taste, wenn Fortnite im Vordergrund ist. Nach der Verzögerung wird die Select-Taste gehalten und beim Loslassen freigegeben. Spiele können synthetische Eingaben ignorieren. Vor der Nutzung die Regeln des Spiels prüfen.

## Leistung

Die Python-Oberfläche zeichnet das Crosshair bei Änderungen neu. Ein FPS-Gewinn im Spiel ist nicht garantiert.

## Projektstruktur

- `native/` enthält die frühere C#-Umsetzung als Referenz.
- `app/` enthält die aktuelle Python/PyQt6-App.
- `tests/` enthält die Tests der Python-Version.
- `Start.ps1` startet die Python-App.
- `BuildShortcut.bat` und `BuildShortcut.ps1` erstellen die Verknüpfung.

Lokale Einstellungen, Logs, Build-Ausgaben und private Obsidian-Notizen sind über `.gitignore` ausgeschlossen.

## Python testen

```powershell
$env:PYTHONPATH = (Resolve-Path app).Path
.\.venv\Scripts\python.exe -m unittest discover -s tests
```
