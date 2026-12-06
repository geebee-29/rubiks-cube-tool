Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 — v8.2 (Modular PySide6 + OpenGL)
==================================================================================================

What's New in v8.2:
1. Reorganized All Help (6 Tabs, Wide No-Scroll Window):
   - Tab 1: Cube Control and View
   - Tab 2: Move Notation (2x2–7x7)
   - Tab 3: Translation Explanation (ORIGINAL POSITION vs TRANSLATED POSITION)
   - Tab 4: Custom Algorithms and Playback (Library & csTimer/JSON/TXT/CSV/MD playback)
   - Tab 5: Cube Skin (Static images, animated GIF/WebP, video skins & GPU acceleration)
   - Tab 6: Keyboard Shortcuts
   - Window automatically sizes wide enough so all 6 tabs fit cleanly without side scrolling,
     and remembers your last open tab during the session.

2. 5-Field Simultaneous Algorithm Search & Split Columns (Ctrl+K):
   - Table split into 6 columns: ★ | Case / Name | Category | Cuber Set | Moves | Algorithm
   - 5 simultaneous AND search boxes: Case / Name, Category, Cuber Set, Moves, and Algorithm
   - Moves supports exact counts (14), comparisons (<=12, <12, >=10, >10, =14), and ranges (10-14 or 10..14)
   - Includes a Clear All button and live match counter across all 629+ algorithms.

Included from v8.1:
- Opening Welcome overview popup on launch with "Don't show on startup" (re-enable anytime in Preferences -> Files & Startup)
- Streamlined Help menu (All Help & About...)
- Timestamped PNG Snapshot filenames (YYYYMMDD_HHMMSS)

How to Run:
1. Extract all 7 .py files into the SAME folder.
2. Install dependencies (if not already installed):
       pip install PySide6 PyOpenGL numpy
3. Launch the app:
       python rubiks_cube_tool_v82.py

Credits:
- Prompted by: GeeBee_29
- Coded by: Gemini 4 Neon / Claude
