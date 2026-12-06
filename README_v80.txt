Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 — v8.0 (Modular PySide6 + OpenGL)
=================================================================================================

HOW TO RUN
----------
1. Extract all 7 .py files into the SAME folder (for example, F:\Data\ABCD\v8.0\).
2. Install dependencies once (if not already installed):
     py -m pip install PySide6 PyOpenGL
3. Launch the app by running:
     py rubiks_cube_tool_v80.py

INCLUDED FILES (7 MODULES)
--------------------------
1. rubiks_cube_tool_v80.py  — Main launcher & window coordinator (run this file)
2. cube_data.py             — Constants, 15 UI Themes, 629+ verified algorithms & Help text
3. cube_engine.py           — 3D math, 24-orientation translator & NxN cube state (2x2–7x7)
4. cube_io.py               — Settings, library import/export, csTimer parser & scrambles
5. cube_skins.py            — Static image, animated GIF/WebP & looping video skins
6. cube_renderer.py         — OpenGL GPU 3D viewport + QPainter CPU fallback & PNG snapshots
7. cube_dialogs.py          — Popup Algorithm Browser (Ctrl+K), Cube Skin, Preferences & Help/About

Credits:
Prompted by: GeeBee_29
Coded by: Gemini 4 Neon / Claude
