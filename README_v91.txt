Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 — Desktop v9.1
Modular PySide6 + OpenGL GPU Edition (External Data-Driven Architecture)
========================================================================

WHAT'S NEW IN v9.1
------------------
1. Redesigned Timer / Stopwatch Stage:
   - Giant auto-scaling timer digits now occupy the main left viewport area
     so the stopwatch is the primary focus during solves.
   - Bottom side-by-side preview dock includes:
     * Flattened 6-Face 2D Cube Net (+ layout with Back on the right)
       supporting 2x2x2 through 7x7x7 AND custom Cube Skins (static images,
       animated GIF/WebP, looping videos, Picture Cube tile rotation,
       Repeat Sticker, gapped/gapless borders, optional Center Letters).
     * Mini 3D Scrambled Cube preview (pure QPainter, zero extra OpenGL
       context, mouse-draggable, full Cube Skin & Cube View support).
   - Independently hide or unhide either preview via the inline "2D Net" /
     "Mini 3D" buttons or checkboxes in the Timer panel; hiding both expands
     the timer digits across the full left stage.

2. External Data Files (Smaller Code + Easy Customization):
   - Built-in algorithms are split into 6 method JSON files inside:
       data/algorithms/basics.json
       data/algorithms/cfop_2look_oll.json
       data/algorithms/cfop_oll.json
       data/algorithms/cfop_pll.json
       data/algorithms/roux.json
       data/algorithms/zz.json
     Your personal Custom and user-added Basic algorithms remain completely
     separate in rubiks_algorithms.json in your Preferences folder.
   - All 6 Help tabs are stored as plain text files in data/help/*.txt and
     read live whenever you open Help -> All Help.
   - All 15 UI Themes are stored in data/themes.json. You can edit theme
     names, change hex colors, or add/remove themes, then click
     UI Themes -> Reload Themes to refresh the menu and active theme live
     without restarting the program.

PACKAGE CONTENTS
----------------
Extract the entire archive into one folder, keeping the data/ subfolder next
to the 8 Python modules:

  rubiks_cube_tool_v91.py   Main application launcher
  cube_data.py              External data loaders (algorithms, help, themes)
  cube_engine.py            NxN cube state, 24-orientation math & parser
  cube_io.py                Settings, library I/O, csTimer, WCA timer stats
  cube_skins.py             Static image, animated GIF/WebP & video skins
  cube_renderer.py          3D OpenGL/QPainter viewport, 2D Net & Mini 3D
  cube_dialogs.py           Browser, Skins, Preferences/Keybinds, Help, About
  cube_modes.py             Playback Mode Studio + Timer Stage & Session Panel
  data/
    themes.json             Editable UI Themes (reload live via UI Themes menu)
    algorithms/*.json       6 built-in method packs (Basics, OLL, PLL, Roux, ZZ)
    help/*.txt              6 Help documentation tabs

INSTALLATION & RUNNING
----------------------
Python 3.9+ is recommended.

  Required:
    pip install PySide6

  Recommended (hardware-accelerated 60 FPS OpenGL viewport):
    pip install PyOpenGL

  Optional (fast NumPy fallback helpers):
    pip install numpy

Launch the app:
  python rubiks_cube_tool_v91.py
  (or on Windows: py rubiks_cube_tool_v91.py)

Prompted by: GeeBee_29
Coded by: Gemini 4 Neon / Claude
