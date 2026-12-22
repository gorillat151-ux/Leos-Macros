# Leos Macros

Windows-Desktop-App mit Drag-Macro und anpassbarem Custom Crosshair. Die Oberfläche basiert auf Python und PyQt6.

## Funktionen

- Drag-Macro mit einstellbaren Tasten und Verzögerung
- Statusanzeige mit Uhr, Sitzungszeit und Zähler
- Custom Crosshair mit Live-Vorschau und transparentem Overlay
- Formen, Größe, Dicke, Abstand, Farbe, Kontur, Deckkraft und Position
- Crosshair als JSON importieren und exportieren oder als PNG exportieren
- System-Tray und lokal gespeicherte Einstellungen
- Windows-Desktop-Verknüpfung über BuildShortcut.bat erstellen

## Funktionsweise

Das Drag-Macro erkennt die eingestellte Edit-Taste und hält nach der eingestellten Verzögerung die Select-Taste. Beim Loslassen wird sie freigegeben. Spiele können synthetische Eingaben ignorieren.

Das Crosshair wird als separates Overlay dargestellt. Änderungen werden in der Vorschau sichtbar. Das Overlay zeichnet bei Änderungen neu, um unnötige Zeichenarbeit zu reduzieren. Ein FPS-Boost im Spiel wurde bisher nicht gemessen und wird nicht garantiert.

## Installation und Start

1. Windows und Python 3 installieren.
2. Repository herunterladen und vollständig entpacken.
3. Start.ps1 mit PowerShell starten. Das Skript richtet bei Bedarf die Python-Umgebung ein und installiert die Abhängigkeiten.
4. Über „Open shortcut build file“ lässt sich die Batch-Datei in Notepad ansehen. BuildShortcut.bat per Doppelklick ausführen, um die Desktop-Verknüpfung zu erstellen.

Die Verknüpfung verweist auf den Projektordner. Nach einem Umzug erneut erstellen.

## Projektstruktur

- app/ enthält die Anwendung und requirements.txt.
- tests/ enthält die automatisierten Tests.
- Start.ps1 startet die Anwendung.
- BuildShortcut.bat und BuildShortcut.ps1 erstellen die Verknüpfung.

Einstellungen und Logs bleiben lokal. Private Obsidian-Notizen und die virtuelle Umgebung sind über .gitignore ausgeschlossen.

## Tests

Nach dem ersten Start im Projektordner ausführen

```powershell
$env:PYTHONPATH = (Resolve-Path app).Path
& .\.venv\Scripts\python.exe -m unittest discover -s tests
```

Vor der Verwendung die Regeln des jeweiligen Spiels prüfen. Eingabeautomatisierung und Overlays können gegen Spielregeln verstoßen.
