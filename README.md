# Rubik's Cube Algorithm Translator and Solve Playback Machine 9000

A single-file desktop app (Python, PySide6 + OpenGL) for Rubik's cube algorithms, from 2x2x2 to 7x7x7.

**Current version: 9.7** (`rubiks_cube_tool.py`)

## Modes

1. **Translation**: translate an algorithm from one cube orientation to another and see it on a 3D cube next to the Original Position cube.
2. **Playback**: step through or play algorithms and csTimer / JSON / TXT / CSV solves at an adjustable TPS.
3. **Timer / Stopwatch**: WCA-style timer with inspection, penalties, Ao5/Ao12 statistics, and a scramble preview in 2D and 3D.
4. **Method Solver**: generate scrambles and solve them with a range of methods (LBL, CFOP, Roux, ZZ, Petrus, Mehta, Corners-First, Old Pochmann, Don Taylor 1980) or your own algorithm sets, with stage-by-stage playback and benchmarks.

It also has movable, resizable columns in every mode, cube skins (images, animated GIF/WebP and video), 15 UI themes, custom keybinds, and a built-in algorithm library.

## Running it

```
pip install -r requirements.txt
python rubiks_cube_tool.py
```

PyOpenGL is recommended for the GPU viewport. Without it, the app falls back to a CPU renderer. To run the solver self-test without opening a window, use `python rubiks_cube_tool.py --self-test`.

`rubiks_cube_method.py` is the standalone Method Solver & Algorithm Sandbox (v1.2). It has been part of the main app as Mode 4 since v9.6c.

## Versions

Every version is a **tag**. On GitHub, use the branch/tag switcher, the **Tags** page, or **Releases** to get any version. Windows `.exe` builds, where they exist, are attached to their Release.

| Line | Branch | Tags |
|---|---|---|
| Tkinter editions | `main` | v1.0 – v6.9 |
| PySide6 + OpenGL, single file | `main` | v7.0 – v7.2 |
| PySide6, modular (7–8 files) | `main` | v8.0 – v9.1 |
| PySide6, single file | `main` | v9.1-single, v9.1b, v9.4, v9.6c, **v9.7** |
| Method Solver (standalone) | `main` | method-v1.0 – method-v1.2 |
| Basic Edition (Kivy, Android & PC) | `basic-edition` | v9.2-basic, v9.3-basic |
| Unified 4-mode suite (not continued) | `v9.5-suite` | v9.5 |

See [CHANGELOG.md](CHANGELOG.md) for a summary of each version. The full patch notes are under Help → Patch Notes in the app.

## Credits

Prompted by GeeBee_29. Coded by Gemini 4 Neon (Google) and Claude (Anthropic).
Algorithm and method credits are listed under Help → About in the app.
