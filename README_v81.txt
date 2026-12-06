Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 — v8.1 (Modular PySide6 + OpenGL)
=================================================================================================

HOW TO RUN
----------
1. Extract all 7 .py files into the SAME folder (for example, F:\Data\ABCD\v8.1\).
2. Install dependencies once (if not already installed):
     py -m pip install PySide6 PyOpenGL
3. Launch the app by running:
     py rubiks_cube_tool_v81.py

WHAT'S NEW IN v8.1
------------------
- Opening Welcome overview popup on launch (with "Don't show on startup" + Preferences toggle).
- Simplified Help menu: only "All Help" and "About...".
- All Help defaults to tab 1 on launch, remembers your last open tab per session, and focuses Tab 4 on "Cube Skin".
- Year-first timestamped PNG snapshot filenames (rubiks_cube_3x3x3_snapshot_YYYYMMDD_HHMMSS.png).

INCLUDED FILES (7 MODULES)
--------------------------
1. rubiks_cube_tool_v81.py  — Main launcher & window coordinator (run this file)
2. cube_data.py             — Constants, 15 UI Themes, 629+ verified algorithms & Help text
3. cube_engine.py           — 3D math, 24-orientation translator & NxN cube state (2x2–7x7)
4. cube_io.py               — Settings, library import/export, csTimer parser & scrambles
5. cube_skins.py            — Static image, animated GIF/WebP & looping video skins
6. cube_renderer.py         — OpenGL GPU 3D viewport + QPainter CPU fallback & PNG snapshots
7. cube_dialogs.py          — Welcome Popup, Popup Algorithm Browser (Ctrl+K), Cube Skin, Preferences & All Help/About

Credits:
Prompted by: GeeBee_29
Coded by: Gemini 4 Neon / Claude
