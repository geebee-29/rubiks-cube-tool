# Changelog

Every version below is a tag in this repository. Open a tag on GitHub to browse or download that exact version, or compare two tags (for example `v9.6c...v9.7`) to see every changed line.

Main line: `main`. Side lines: `basic-edition` (Kivy Basic Edition, v9.2–v9.3) and `v9.5-suite` (v9.5, an alternative line that was not continued — v9.6c was built from v9.4).

## v9.7 — 2026-12-20

v9.7 — movable & resizable columns, clean Original Position inset

    Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v9.7 — Single-File PySide6 + OpenGL)
    Version 9.7 — Movable & Resizable Columns, Clean Original Position Inset, Method Solver Mode.
    Target environment: PySide6 6.12.1 (also intended to run on other PySide6 6.x releases).
    Standalone single-file edition combining all modules and embedded default data
    (629+ built-in translator algorithms, the 3x3x3 Method Solver engine with 12 method presets,
    15 UI themes, and all 8 Help & Patch Notes pages).
    If an optional data/ folder (data/themes.json, data/algorithms/*.json, data/help/*.txt)
    is placed beside this script (or beside the .exe when packaged), those external files

## v9.6c — 2026-12-20

v9.6c — Method Solver Mode merged in as Mode 4

    Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v9.6c — Single-File PySide6 + OpenGL)
    Version 9.6c — Method Solver Mode (Rubik's Cube Method Solver & Algorithm Sandbox v1.2 merged in as Mode 4).
    Target environment: PySide6 6.12.1 (also intended to run on other PySide6 6.x releases).
    Standalone single-file edition combining all modules and embedded default data
    (629+ built-in translator algorithms, the 3x3x3 Method Solver engine with 12 method presets,
    15 UI themes, and all 8 Help & Patch Notes pages).
    If an optional data/ folder (data/themes.json, data/algorithms/*.json, data/help/*.txt)
    is placed beside this script (or beside the .exe when packaged), those external files

## v9.5 — 2026-12-20

v9.5 unified 4-mode suite *(branch `v9.5-suite`)*

    Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v9.5 — Single-File PySide6 + OpenGL)
    Version 9.5 — Unified 4-Mode Suite: Method Solver & Algorithm Sandbox, Multi-Size Solvers
    (2x2x2, 3x3x3, 4x4x4–7x7x7), Kociemba Baseline, CFCE/WV/APB/Roux EOLR/Full Mehta/OH/3-Style 3BLD,
    Optional Extras Detection, and Australian English ('colour') Standardisation.
    Standalone single-file edition combining Translation Mode, Playback Mode, WCA Timer / Stopwatch Mode,
    and Method Solver & Algorithm Sandbox Mode — sharing one 3D OpenGL viewport, one Cube Skin engine
    (256 px / 24 FPS defaults, 25 MB warn / 50 MB hard block, clean WCA startup, exit save prompt),
    unified keybinds, themes, and external data/ overrides (data/themes.json, data/algorithms/*.json,

## v9.4 — 2026-12-16

v9.4

    Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v9.4 — Single-File PySide6 + OpenGL)
    Version 9.4 — Safer Cube Skins, Clean Startup, Exit Save Prompt, Help Menu & Patch Notes.
    Target environment: PySide6 6.12.1 (also intended to run on other PySide6 6.x releases).
    Standalone single-file edition combining all 8 modules and embedded default data
    (629+ built-in algorithms, 15 UI themes, and all 7 Help & Patch Notes pages).
    If an optional data/ folder (data/themes.json, data/algorithms/*.json, data/help/*.txt)
    is placed beside this script (or beside the .exe when packaged), those external files
    automatically take priority and can be edited live (use UI Themes -> Reload Themes to reload

## method-v1.2 — 2026-12-16

Method Solver & Algorithm Sandbox v1.2

    Rubik's Cube Method Solver & Algorithm Sandbox (v1.2 — Single-File PySide6 + OpenGL)
    Standalone 3x3x3 desktop application for generating random WCA-style scrambles and solving
    them using configurable, mix-and-match methods and user-defined algorithms at any stage,
    with full static/GIF/video Cube Skin support, bundled Method+Algs JSON import/export,
    and batch benchmarking.
    Architecture & cube engine stay compatible with rubiks_cube_tool_v91b.py so this tool can
    also be integrated as a dedicated Mode later.
    Dependencies:

## method-v1.1 — 2026-12-15

Method Solver & Algorithm Sandbox v1.1

    Rubik's Cube Method Solver & Algorithm Sandbox (v1.1 — Single-File PySide6 + OpenGL)
    Standalone 3x3x3 desktop application for generating random WCA-style scrambles and solving
    them using configurable, mix-and-match methods and user-defined algorithms at any stage.
    Architecture & cube engine stay compatible with rubiks_cube_tool_v91b.py so this tool can
    also be integrated as a dedicated Mode later.
    Dependencies:
      Required for GUI:      pip install PySide6
      Recommended (GPU 3D):  pip install PyOpenGL

## method-v1.0 — 2026-12-15

Method Solver & Algorithm Sandbox v1.0 (standalone)

    Rubik's Cube Method Solver & Algorithm Sandbox (v1.0 — Single-File PySide6 + OpenGL)
    Standalone 3x3x3 desktop application for generating random WCA-style scrambles and solving
    them using configurable, mix-and-match methods and user-defined algorithms at any stage.
    Architecture & cube engine stay compatible with rubiks_cube_tool_v91b.py so this tool can
    also be integrated as a dedicated Mode later.
    Dependencies:
      Required for GUI:      pip install PySide6
      Recommended (GPU 3D):  pip install PyOpenGL

## v9.1b — 2026-12-10

v9.1b

    # Changelog — v9.1b
    Revised by **Claude Sonnet 5.5** (Anthropic) from v9.1. Target: PySide6 6.12.1.
    ## New: all image types for Cube Skins
    - Formats are detected at startup from the Qt image plugins that are actually installed.
    - Always: JPEG/JPG/JPE/JFIF, PNG/APNG, BMP/DIB, GIF, WebP.
    - With the plugins shipped in the PySide6 wheels: TIFF/TIF, ICO, CUR, ICNS, SVG/SVGZ, TGA, WBMP, PBM/PGM/PPM/PNM, XBM, XPM.
    - Automatically enabled if a matching Qt plugin exists: AVIF, HEIC/HEIF, JP2, JXL, DDS, EXR and others.
    - Any animated format that Qt reports as animated plays as an animated skin (GIF, WebP, ...).

## v9.3-basic — 2026-12-08

v9.3 Basic — responsive PC & Android Kivy edition *(branch `basic-edition`)*

    Rubik's Cube Algorithm Translator 9000 — Basic Edition (v9.3 — Responsive PC & Android Kivy)
    Standalone single-file PC & Android compatible edition featuring:
      - PC-focused widescreen opening window (1280x800, resizable) + Fullscreen toggle (F11 / Esc / button)
      - Automatic Responsive Layout:
          * Wide / Landscape (PC, Fullscreen, Android Landscape & Tablets):
            Side-by-side 2-column split (3D Cube + Full Playback Bar on left, 3 Tabs on right)
            with draggable divider + presets/slider from 30/70 to 70/30 (default 50/50)
          * Portrait (Android Phones vertical or narrow desktop window):

## v9.2-basic — 2026-12-08

v9.2 Basic — single-file Kivy edition for Android & desktop *(branch `basic-edition`)*

    Rubik's Cube Algorithm Translator 9000 — Basic Edition (v9.2 Basic — Single-File Kivy for Android & Desktop)
    Standalone single-file Android-compatible edition featuring:
      - Compact 3D NxN Cube Viewport (2x2x2 to 7x7x7, OpenGL ES 2.0 via Kivy Canvas Mesh)
      - Full Playback Bar (Play Source, clickable move strip, Reset / Step / Play Back / Pause /
        Play Fwd / Step Fwd, Setup Case Inverse, Loop, and stepped 0.25–20.0 TPS speed slider)
      - Live 5-Way Algorithm Translation (Re-oriented, Swapped L/R, True Undo/Inverse in both
        Translated & Original Positions)
      - 629+ built-in algorithms (Basics, 2-Look & Full 57 OLL, 5 PLL sets, Roux, ZZ),

## v9.1-single — 2026-12-08

v9.1 single-file edition

    Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v9.1 — Single-File PySide6 + OpenGL)
    Standalone single-file edition combining all 8 v9.1 modules and embedded default data
    (629+ built-in algorithms, 15 UI themes, and all 6 Help pages).
    If an optional data/ folder (data/themes.json, data/algorithms/*.json, data/help/*.txt)
    is placed beside this script, those external files automatically take priority and can be
    edited live (use UI Themes -> Reload Themes to reload data/themes.json without restarting).
    Dependencies:
      Required:  pip install PySide6

## v9.1 — 2026-12-07

v9.1 — modular edition with external data/ folder

    Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 — Desktop v9.1
    Modular PySide6 + OpenGL GPU Edition (External Data-Driven Architecture)
    ========================================================================
    WHAT'S NEW IN v9.1
    ------------------
    1. Redesigned Timer / Stopwatch Stage:
       - Giant auto-scaling timer digits now occupy the main left viewport area
         so the stopwatch is the primary focus during solves.

## v9.0 — 2026-12-07

v9.0 — Translation, Playback and Timer modes (8 modules)

    Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v9.0)
    Modular PySide6 + OpenGL Desktop Edition (8 Python Modules)
    ========================================================================
    WHAT'S NEW IN v9.0:
      - 3 Dedicated Working Modes (Mode menu or Ctrl+1 / Ctrl+2 / Ctrl+3):
          1. Translation Mode — Full 3-column algorithm translation workspace with
             Cube View..., Show Original Position Cube, and Generate Random Scramble
             placed directly in the workspace cards.

## v8.2 — 2026-12-06

v8.2 (modular PySide6)

    Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 — v8.2 (Modular PySide6 + OpenGL)
    ==================================================================================================
    What's New in v8.2:
    1. Reorganized All Help (6 Tabs, Wide No-Scroll Window):
       - Tab 1: Cube Control and View
       - Tab 2: Move Notation (2x2–7x7)
       - Tab 3: Translation Explanation (ORIGINAL POSITION vs TRANSLATED POSITION)
       - Tab 4: Custom Algorithms and Playback (Library & csTimer/JSON/TXT/CSV/MD playback)

## v8.1 — 2026-12-06

v8.1 (modular PySide6)

    Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 — v8.1 (Modular PySide6 + OpenGL)
    =================================================================================================
    HOW TO RUN
    ----------
    1. Extract all 7 .py files into the SAME folder (for example, F:\Data\ABCD\v8.1\).
    2. Install dependencies once (if not already installed):
         py -m pip install PySide6 PyOpenGL
    3. Launch the app by running:

## v8.0 — 2026-12-06

v8.0 — modular PySide6 edition (7 modules)

    Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 — v8.0 (Modular PySide6 + OpenGL)
    =================================================================================================
    HOW TO RUN
    ----------
    1. Extract all 7 .py files into the SAME folder (for example, F:\Data\ABCD\v8.0\).
    2. Install dependencies once (if not already installed):
         py -m pip install PySide6 PyOpenGL
    3. Launch the app by running:

## v7.2 — 2026-12-06

v7.2 (PySide6 + OpenGL)

    Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v7.2 — PySide6 + OpenGL)
    Dependencies:
      Required:  pip install PySide6
      Recommended (GPU 60 FPS OpenGL viewport): pip install PyOpenGL
      Optional (fast perspective fallback):     pip install numpy

## v7.1 — 2026-12-06

v7.1 (PySide6 + OpenGL)

    Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v7.1 — PySide6 + OpenGL)
    Dependencies:
      Required:  pip install PySide6
      Recommended (GPU 60 FPS OpenGL viewport): pip install PyOpenGL
      Optional (fast perspective fallback):     pip install numpy

## v7.0 — 2026-12-06

v7.0 — move to PySide6 + OpenGL

    Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v7.0 — PySide6 + OpenGL)
    Dependencies:
      Required:  pip install PySide6
      Recommended (GPU 60 FPS OpenGL viewport): pip install PyOpenGL
      Optional (fast perspective fallback):     pip install numpy

## v6.9 — 2026-12-06

v6.9 (Tkinter)

## v6.8 — 2026-12-06

v6.8 (Tkinter)

## v6.7 — 2026-12-06

v6.7 (Tkinter)

## v6.6 — 2026-12-06

v6.6 (Tkinter)

## v6.5 — 2026-12-06

v6.5 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v6.4 — 2026-12-06

v6.4 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v6.3 — 2026-12-06

v6.3 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v6.2 — 2026-12-06

v6.2 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v6.1 — 2026-12-05

v6.1 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v6.0 — 2026-12-05

v6.0 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v5.6 — 2026-12-05

v5.6 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v5.5 — 2026-12-05

v5.5 (Tkinter)

## v5.4 — 2026-12-05

v5.4 (Tkinter)

## v5.3 — 2026-12-05

v5.3 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v5.2 — 2026-12-05

v5.2 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v5.1 — 2026-12-05

v5.1 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v5.0 — 2026-12-05

v5.0 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v4.0 — 2026-12-05

v4.0 (Tkinter)

    ==============================================================================
    Application Identity, Paths & Constants
    ==============================================================================

## v3.0 — 2026-12-05

v3.0 (Tkinter)

    ==============================================================================
    Paths, Constants & Built-In Presets
    ==============================================================================

## v2.0 — 2026-12-05

v2.0 (Tkinter)

    ==============================================================================
    Constants & Cube Geometry
    ==============================================================================

## v1.0 — 2026-12-05

v1.0 — original Tkinter algorithm translator

    ==============================================================================
    Constants & Cube Geometry
    ==============================================================================

