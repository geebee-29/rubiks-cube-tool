Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v9.0)
Modular PySide6 + OpenGL Desktop Edition (8 Python Modules)
========================================================================

WHAT'S NEW IN v9.0:
  - 3 Dedicated Working Modes (Mode menu or Ctrl+1 / Ctrl+2 / Ctrl+3):
      1. Translation Mode — Full 3-column algorithm translation workspace with
         Cube View..., Show Original Position Cube, and Generate Random Scramble
         placed directly in the workspace cards.
      2. Playback Mode — Dedicated fine playback studio without the Translated
         Algorithms column: larger 3D cube, clickable move timeline + scrubber,
         1-click TPS presets, Real Pace solve clock, and multi-solve csTimer picker.
      3. Timer / Stopwatch Mode — WCA-style speedcubing timer paired with a live
         3D scramble preview cube: hold Spacebar (300ms) to ready, optional 15s
         WCA inspection, custom/loaded scrambles, OK/+2/DNF penalties, live
         Best/Mean/Ao5/Ao12 stats, and csTimer JSON / CSV session export.
  - Stepped TPS Playback Speed (0.25–20.0 TPS across 24 steps, default 3.0 TPS).
  - Custom Keybinds in File -> Preferences -> Keybinds (click-to-capture,
    mode-aware conflict checking, per-row & global reset, dynamic Help view).
  - Streamlined 6-item Menu Bar: File | Mode | Puzzle | UI Themes | Cube Skin | Help.
  - Improved Main Cube bottom margin clearance above the viewport hint line.

FILES INCLUDED (keep all 8 .py files in the same folder):
  1. rubiks_cube_tool_v90.py  (main launcher)
  2. cube_data.py             (629+ algorithms, 15 UI themes, TPS steps, keybinds, help)
  3. cube_engine.py           (NxN cube state, parser, orientation & translation math)
  4. cube_io.py               (settings, library I/O, csTimer & timer stats/export)
  5. cube_skins.py            (image, animated GIF/WebP & video cube skins)
  6. cube_renderer.py         (60 FPS PyOpenGL + QPainter 3D viewport)
  7. cube_dialogs.py          (5-field Algorithm Browser, Preferences + Keybinds, Help, etc.)
  8. cube_modes.py            (Playback Studio Mode & WCA Timer / Stopwatch Mode)

REQUIREMENTS:
  Python 3.10+
  pip install PySide6 PyOpenGL numpy

HOW TO RUN:
  Extract all files into one folder, then run:
      python rubiks_cube_tool_v90.py
