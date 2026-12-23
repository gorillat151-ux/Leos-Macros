# Leos Macros

Windows desktop app with a custom crosshair, overlay and drag macro. Built with Python and PyQt6.

## Start

1. Install Python 3 and download and extract this repository.
2. Run `BuildShortcut.bat` to create the desktop shortcut.
3. Open **Start Leo's Macros** from your desktop.

You can also run `scripts/Start.ps1` with PowerShell. The launcher installs missing Python dependencies.

## Use

- Change settings in the Drag and Crosshair tabs, then select **Save settings**.
- **Center crosshair** resets both offsets to zero.
- For live builds, open **Drag → Materials → Set screen regions**. Switch to
  Fortnite within four seconds. In borderless windowed mode, drag a box around
  each material number in order for wood, stone and metal. Press Esc to cancel.
  Return to settings and select **Save settings**. Recalibrate if the HUD moves.
  The screen is sampled every second. A displayed `Max` counts as 50 builds.
  The app reads Fortnite's game window directly. An OCR miss keeps the last
  value for one check, then counts that material as zero after two consecutive
  misses. Each material is capped at 500, so OCR values above the cap count as
  50 builds. The Materials section displays recognition status. Screen images
  are processed locally in memory.
  Material amounts are updated automatically.
- **Build shortcut** creates the desktop shortcut. **Open shortcut** opens it.
- Closing the settings window exits the app and closes its overlays.

Keep the extracted folder in place. Rebuild the shortcut after moving it. Check the rules of your game before using macros. FPS gains are not guaranteed.
