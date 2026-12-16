#!/usr/bin/env python3
# rubiks_cube_method_v12.py
# Rubik's Cube Method Solver & Algorithm Sandbox (v1.2 — Single-File PySide6 + OpenGL)
#
# Standalone 3x3x3 desktop application for generating random WCA-style scrambles and solving
# them using configurable, mix-and-match methods and user-defined algorithms at any stage,
# with full static/GIF/video Cube Skin support, bundled Method+Algs JSON import/export,
# and batch benchmarking.
# Architecture & cube engine stay compatible with rubiks_cube_tool_v91b.py so this tool can
# also be integrated as a dedicated Mode later.
#
# Dependencies:
#   Required for GUI:      pip install PySide6
#   Recommended (GPU 3D):  pip install PyOpenGL
#   Headless self-test:    python3 rubiks_cube_method_v12.py --self-test

import copy
import csv
import ctypes
import datetime
import functools
import json
import math
import os
import platform
import random
import re
import shutil
import sys
import time
from collections import Counter, deque

# ==============================================================================
# SECTION 1: Constants, Embedded UI Themes, Help Docs & Embedded 3x3x3 Alg Library
# ==============================================================================

APP_NAME = "Rubik's Cube Method Solver & Algorithm Sandbox"
APP_VERSION = "1.2"
APP_PROMPTED_BY = "GeeBee_29"
APP_CODED_BY = "Gemini 4 Neon (Google)"
APP_REVISION_CREDIT = "Updated for v1.2 by: Gemini 4 Neon"

if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".rubiks_cube_method_v12_settings.json")
LEGACY_SETTINGS_FILES = [
    os.path.join(os.path.expanduser("~"), ".rubiks_cube_method_v11_settings.json"),
    os.path.join(os.path.expanduser("~"), ".rubiks_cube_method_v10_settings.json"),
]

DEFAULT_THEME = "Classic Dark"
DEFAULT_VIEW_ELEV = 20.0
DEFAULT_VIEW_YAW = -30.0
DEFAULT_PROJECTION = "persp"
DEFAULT_FIRST_FACE = "white"

# First-face orientation options relative to standard WCA scramble orientation (U=White, F=Green)
# Bottom-first methods place chosen color on D; top-first methods (e.g. Don Taylor 1980) place it on U!
FIRST_FACE_OPTIONS = [
    ("white",  "White (D)",                "x2"),
    ("yellow", "Yellow (D — WCA Default)", ""),
    ("green",  "Green (D)",                "x'"),
    ("blue",   "Blue (D)",                 "x"),
    ("red",    "Red (D)",                  "z"),
    ("orange", "Orange (D)",               "z'"),
    ("auto",   "Auto (Best / Color Neutral)", None),
]
FIRST_FACE_MAP = {k: (lbl, rot) for k, lbl, rot in FIRST_FACE_OPTIONS}
FIRST_FACE_TOP_MAP = {
    "white":  ("White (U — Top First)",  ""),
    "yellow": ("Yellow (U — Top First)", "x2"),
    "green":  ("Green (U — Top First)",  "x"),
    "blue":   ("Blue (U — Top First)",   "x'"),
    "red":    ("Red (U — Top First)",    "z'"),
    "orange": ("Orange (U — Top First)", "z"),
}
FIRST_FACE_COLORS = ["white", "yellow", "green", "blue", "red", "orange"]

# Cube Skin media formats (refreshed dynamically at GUI startup from Qt image plugins)
SKIN_FACE_ORDER = ["U", "D", "F", "B", "L", "R"]
_CORE_STATIC_EXTS = (".jpg", ".jpeg", ".png", ".bmp")
_CORE_ANIM_EXTS = (".gif", ".webp")
VIDEO_EXTS = (".mp4", ".webm", ".mov", ".mkv", ".avi", ".m4v")
STATIC_IMAGE_EXTS = _CORE_STATIC_EXTS
ANIM_IMAGE_EXTS = _CORE_ANIM_EXTS
SKIN_IMAGE_EXTS = STATIC_IMAGE_EXTS + ANIM_IMAGE_EXTS
SKIN_MEDIA_EXTS = SKIN_IMAGE_EXTS + VIDEO_EXTS

PATCH_NOTES = """\
Version 1.2
• Don Taylor (1980) Method ("Mastering Rubik's Cube"): Added the complete classic 1980 top-first, permute-first method — Top Cross -> Top Corners (R' D R / F D F' / R' D' R / R' D R D2 R' D' R) -> x2 Cube Flip -> FL-Slot Middle Layer Edges -> Permute Corners (Aa/Ab/T/Y) -> Permute Edges (Ub/Ua/H/Z) -> Pure Corner Twirl -> Pure Edge Flip — with top-first orientation support (defaults to Blue on Top, then flips Blue to Bottom!).
• 4 Classic & Modern 3x3x3 Methods Added:
  - Petrus: 2x2x2 Block -> 2x2x3 Block -> Edge Orientation -> <R, U> F2L -> COLL + EPLL (or OCLL + PLL).
  - Mehta (Mehta-OS): 1x2x3 First Block on D -> 3/4 E-Belt (3QB) -> EOLE -> 6CO -> 6CP -> L5EP.
  - Corners-First (Waterman / Classic): All 8 Corners -> Left & Right Layer Edges -> Middle Slice Edges & Centers.
  - Old Pochmann (3BLD / Blindfolded): Authentic buffer-swap solver (UR edge buffer with T/Ja/Jb + Ra parity + ULB corner buffer with Modified Y-perm) with live Speffz letter-pair memo readout in the Solve Breakdown!
• Full Cube Skin Support (Compatible with v91b): Apply any Qt-supported static image (PNG, JPG, BMP, WebP, SVG, TIFF, etc.), animated GIF/WebP, or muted looping video (MP4/WebM/MOV/MKV/AVI via QtMultimedia) per face or from a Skin Folder; supports Picture Cube vs. Repeat Sticker, With Cube Gaps vs. Span Cube Gaps (Seamless), Center-Crop vs. Stretch, Drag-and-Drop, live animation pause/resume (with auto-pause when minimized), and rendering on both the 3D viewport and 2D Cube Net.
• Updated Bundled Method JSON Schema (v1): Exporting a method profile now bundles any referenced custom algorithm sets + default_first_face into a single shareable JSON file; importing automatically unpacks bundled alg sets cleanly without ID collisions while remaining 100% backwards-compatible with v10/v11 JSON files.
• Automatic Settings Migration: First launch of v1.2 automatically migrates custom methods, custom algorithm sets, theme, and preferences from v1.1/v1.0 settings if present.
• Method Category Filter, Snapshot PNG & Full User Guide: Added a Category filter bar for browsing all 12+ built-in presets, File -> Save Cube Snapshot (PNG)..., and a tabbed Help -> User Guide... manual.

Version 1.1
• First-Face Orientation Selector (Color Neutrality): Choose which face color is solved first on bottom (White, Yellow, Green, Blue, Red, Orange) or pick "Auto (Best / Color Neutral)" to automatically test all 6 starting faces and pick the shortest solve. Works across Beginner, CFOP, Roux, ZZ, Hybrid pipelines, and Batch Benchmarks.
• Custom Move & Cube Rotation Steps: Insert one or more custom steps containing any WCA moves, wide moves, slices, and whole-cube rotations (x, y, z) anywhere in a solve pipeline, with quick rotation insert buttons and live move validation.
• Orientation-Aware Pipeline Solver: Built-in and user-defined stages now honor your working cube orientation frame across inspection flips and mid-solve cube rotations instead of forcing centers back to default.
• Pause After Each Step: Added a "Pause after each step" playback toggle so playback automatically pauses at the end of every stage (skipping 0-move skips), highlights the completed stage in the breakdown, and resumes into the next stage when you press Play again.
• About & Patch Notes: Added full credits in About and a dedicated Patch Notes viewer under Help -> Patch Notes.

Version 1.0
• Initial standalone single-file PySide6 + OpenGL 3x3x3 Rubik's Cube Method Solver & Algorithm Sandbox.
• Built-in method presets for Beginner (LBL), CFOP (2-Look & Full), Roux (2-Look & Full CMLL + LSE), and ZZ (EOLine/EOCross + ZZF2L + OCLL/COLL/EPLL).
• Composable stage pipeline with optional user-defined algorithms at any stage, automatic inverse-signature coverage estimator, and compatibility guard with an experimental override toggle.
• Interactive 3D OpenGL (plus 2D QPainter fallback) cube viewport, 2D unfolded net, 15 UI themes, stage-aware solution playback, and Reset Cube (solved + default viewpoint).
• Batch benchmarking across identical scrambles with JSON, CSV, Plain Text, and Markdown export.
"""

HELP_PAGES = [
    ("Quick Start", """\
RUBIK'S CUBE METHOD SOLVER & ALGORITHM SANDBOX (v1.2)
=====================================================

1. GENERATE A SCRAMBLE
   • Click "Random Scramble" (Ctrl+N) for a WCA-style 20-move 3x3x3 scramble, or type/paste any moves (e.g. R U R' F2 D' L) and click "Apply Scramble".
   • Click "Reset Cube" (Ctrl+R) at any time to return the cube to solved AND reset the 3D camera to the default viewpoint.

2. PICK A METHOD & FIRST FACE
   • In the right-hand "Method & Solve" tab, filter by Category (All, Beginner, Classic, CFOP, Roux, ZZ, Petrus, Mehta, Corners-First, Blindfolded, Custom/Hybrid) and pick any preset.
   • Use "First Face Solved" to choose which color is solved first (White, Yellow, Green, Blue, Red, Orange) or select "Auto (Best / Color Neutral)" to test all 6 faces and automatically pick the shortest solve.
   • Top-first methods like Don Taylor (1980) automatically place your chosen First Face on TOP (U) first, then flip it to BOTTOM (D) during their x2 step!

3. SOLVE & STEP THROUGH PLAYBACK
   • Click "Solve Cube" (Ctrl+Return) to compute the full stage-by-stage breakdown.
   • Click any stage row in the Solve Breakdown to jump the 3D cube straight to that stage; double-click a stage to play it immediately.
   • Check "Pause after each step" to automatically pause at the end of every non-empty stage while watching a solve — press Play (Ctrl+Space) to continue to the next stage!
"""),
    ("Methods & Stages", """\
BUILT-IN 3x3x3 SOLVING METHODS (12 PRESETS)
===========================================

• Beginner — Layer-by-Layer (LBL)
  Cross -> First Layer Corners -> Middle Layer Edges -> Top Cross (EO) -> Sune OCLL -> 2-Look CPLL -> EPLL.

• Classic — Don Taylor (1980, "Mastering Rubik's Cube")
  Top Cross -> Top Corners (R' D R / F D F' / R' D' R) -> x2 Flip -> FL-Slot Middle Edges -> Permute Corners (Aa/Ab/T/Y) -> Permute Edges (Ub/Ua/H/Z) -> Pure Corner Twirl -> Pure Edge Flip. Defaults to Blue on Top (just like the 1980 book!).

• CFOP (2-Look & Full)
  Cross -> 4 F2L Pairs -> 2-Look OLL (10 algs) or Full OLL (57 algs) -> 2-Look PLL (6 algs) or Full PLL (21 algs).

• Roux (2-Look & Full)
  1x2x3 First Block (L) -> 1x2x3 Second Block (R in <R, U, r, M>) -> 2-Look or Full CMLL (42 algs) -> LSE (<M, U> 4a/4b/4c).

• ZZ (Standard & COLL/EPLL)
  EOLine or EOCross (all 12 edges oriented) -> <R, U, L> ZZF2L -> OCLL + PLL or Full COLL (40 algs) + EPLL (4 algs).

• Petrus (Lars Petrus)
  2x2x2 Block (DBL) -> 2x2x3 Block (Left) -> Edge Orientation -> <R, U> Finish F2L -> COLL + EPLL (or OCLL + PLL).

• Mehta (Mehta-OS)
  1x2x3 First Block on D -> 3/4 E-Belt (3QB) -> EOLE (Finish Belt + All EO) -> 6CO (Orient all 6 corners) -> 6CP (Permute all 6 corners) -> L5EP (Last 5 edges).

• Corners-First (Waterman / Classic)
  All 8 Corners -> Left & Right Layer Edges -> Middle Slice Edges & Centers.

• Blindfolded — Old Pochmann (3BLD)
  Swaps pieces one-by-one from the UR edge buffer (T/Ja/Jb perms) and ULB corner buffer (Modified Y-perm), automatically inserting Ra-perm parity when edge swaps are odd, and printing the full Speffz letter-pair memo in the Solve Breakdown!

MIXING METHODS & COMPATIBILITY GUARD
• Every stage in the pipeline can be reordered, edited, replaced, or combined with "+ Custom Moves/Rot" steps (any WCA moves + x/y/z cube rotations).
• The Compatibility Guard warns when a stage's prerequisites aren't met; check "Allow Incompatible Mixes (Override)" to experiment freely anyway!
"""),
    ("Custom Algs & JSON", """\
USER-DEFINED ALGORITHMS & BUNDLED JSON PROFILES
===============================================

CUSTOM ALGORITHM SETS (Tab 2: "Algorithm Sets")
• Select any built-in set and click "Clone to Custom" to edit it, or click "+ New Set" to create a set from scratch.
• Import or export individual algorithm sets as JSON, CSV (Name, Algorithm), or plain TXT ("Name: R U R' U'").
• Live Coverage Estimator: automatically computes each algorithm's inverse signature across pre-AUFs so you can see how many unique cases your set covers for any Last-Layer stage!
• You can attach a custom algorithm set to ANY stage (including early stages like First Layer Corners, Middle Layer Edges, F2L, and Roux LSE) in "User Algs Only" or "Algs First -> Search Fallback" mode.
• Middle Layer Edges automatically detects which E-slice slot (FR, FL, BL, or BR) your algorithms target, so both modern FR-slot and Don Taylor FL-slot sets work out of the box!

BUNDLED METHOD PROFILE JSON (v1.2 Schema)
• File -> Export Active Method Profile (JSON)... exports your active method pipeline, its default_first_face, AND any referenced custom algorithm sets into a single portable JSON file (schema_version: 1).
• File -> Import Method Profile (JSON)... unpacks both the method profile and any bundled alg_sets cleanly without overwriting existing sets (ID collisions are auto-renamed).
• Fully backwards-compatible with v1.0 / v1.1 method JSON files!
"""),
    ("Cube Skins", """\
CUBE SKINS & SNAPSHOTS (COMPATIBLE WITH v91b)
=============================================

SUPPORTED MEDIA FORMATS
• Static Images: Any image format supported by your Qt plugins (PNG, JPG/JPEG, BMP, WebP, SVG/SVGZ, TIFF, ICO, etc.), with EXIF orientation auto-fix and sharp vector SVG rasterization.
• Animated Images: Multi-frame GIF and animated WebP (throttled cleanly to 30 FPS).
• Video Skins: Muted, infinitely looping MP4, WebM, MOV, MKV, AVI, M4V (when PySide6.QtMultimedia is installed).

MAPPING & GAP OPTIONS (Cube Skin -> Select Cube Skin...)
• Picture Cube: Splits the image/GIF/video across the 3x3 grid of that face — every sticker tracks its exact 90° rotation as you scramble and solve!
• Repeat Sticker: Draws the full image/GIF/video on every individual sticker of that face.
• With Cube Gaps vs. Span Cube Gaps (Seamless): Choose globally or override per face.
• Center-Crop to Square vs. Stretch to Fit: Control how non-square media fits square faces.

SKIN FOLDERS & DRAG-AND-DROP
• Name files White.*, Yellow.*, Green.*, Blue.*, Orange.*, Red.* inside a folder and use "Load Skin Folder..." (or drag-and-drop a folder or media file directly onto the Skins dialog or main window!).
• Skins render live on BOTH the 3D OpenGL/QPainter viewport and the 2D unfolded Cube Net.
• Animated skins pause automatically when you minimize the window or click "Pause Animated Skins".
• Save a PNG screenshot of your 3D cube (including active skins!) via File -> Save Cube Snapshot (PNG)... (F12).
"""),
    ("Playback & Shortcuts", """\
3D VIEWPORT, PLAYBACK & KEYBOARD SHORTCUTS
==========================================

3D INTERACTION
• Left-click and drag horizontally to rotate around Y, or vertically on the left/right half to tilt around X/Z; releasing smoothly snaps to the nearest 90° face orientation.
• Toggle "FRONT / TOP Labels", "Center Letters", "Show 2D Net", and "Isometric" projection right below the 3D viewport.

TIMELINE & STEP-BY-STEP PAUSE
• Click any move token in the colored timeline or drag the slider to jump immediately to any move.
• Enable "Pause after each step" to stop automatically at the end of each solving stage (the completed stage highlights in the Solve Breakdown and shows which stage is next).
• Adjust playback speed from 0.25 TPS up to 20.0 TPS with the TPS slider.

KEYBOARD SHORTCUTS
• Ctrl+N        Generate Random Scramble
• Ctrl+Return   Solve Cube with Active Method
• Ctrl+Space    Play / Pause Solution Playback
• Ctrl+R        Reset Cube (Solved + Default 3D Viewpoint)
• F12           Save 3D Cube Snapshot (PNG)
• F1            Open this User Guide
"""),
    ("Batch Benchmark", """\
BATCH BENCHMARKING & EXPORT (Tab 3)
===================================

• Compare any number of built-in, custom, or hybrid methods on the EXACT SAME set of random scrambles (1 to 500 scrambles).
• Enable "Fixed Seed" (e.g. 2026) for 100% reproducible comparisons when tweaking your custom algorithms or comparing First-Face strategies (including Auto Color Neutrality!).
• Summary table reports Solved count, Success %, Avg/Min/Max HTM, Avg STM, and Avg solve time (ms).
• Double-click ANY individual run in the detailed runs list to load that exact scramble and solution onto the 3D cube for visual inspection.
• Export full benchmark reports (summary stats, per-stage average HTM, top algorithms used, and every scramble/solution) to JSON, CSV, Plain Text (.txt), or Markdown (.md).
"""),
]

ZOOM_MULT = 1.20

TPS_STEPS = [
    0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0,
    3.5, 4.0, 4.5, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0,
]
DEFAULT_TPS = 4.0

FACE_DEFS = {
    "U": {"label": "White",  "name": "White (U)",  "color": "#F5F5F5", "normal": (0, 1, 0),  "u": (1, 0, 0),  "v": (0, 0, -1)},
    "D": {"label": "Yellow", "name": "Yellow (D)", "color": "#FFD500", "normal": (0, -1, 0), "u": (1, 0, 0),  "v": (0, 0, 1)},
    "F": {"label": "Green",  "name": "Green (F)",  "color": "#009E60", "normal": (0, 0, 1),  "u": (1, 0, 0),  "v": (0, 1, 0)},
    "B": {"label": "Blue",   "name": "Blue (B)",   "color": "#0051BA", "normal": (0, 0, -1), "u": (-1, 0, 0), "v": (0, 1, 0)},
    "L": {"label": "Orange", "name": "Orange (L)", "color": "#FF5800", "normal": (-1, 0, 0), "u": (0, 0, 1),  "v": (0, 1, 0)},
    "R": {"label": "Red",    "name": "Red (R)",    "color": "#C41E3A", "normal": (1, 0, 0),  "u": (0, 0, -1), "v": (0, 1, 0)},
}
FACE_ORDER = ["F", "U", "R", "L", "D", "B"]

CUBIE_BASIS = {
    (0, 0, 1):  ((1, 0, 0),  (0, 1, 0)),
    (0, 0, -1): ((-1, 0, 0), (0, 1, 0)),
    (0, 1, 0):  ((1, 0, 0),  (0, 0, -1)),
    (0, -1, 0): ((1, 0, 0),  (0, 0, 1)),
    (1, 0, 0):  ((0, 0, -1), (0, 1, 0)),
    (-1, 0, 0): ((0, 0, 1),  (0, 1, 0)),
}

NET_FACE_GRID = {
    "U": (1, 0),
    "L": (0, 1),
    "F": (1, 1),
    "R": (2, 1),
    "B": (3, 1),
    "D": (1, 2),
}

MOVE_PAT = r"(?:[RLUDFB]w?|[rludfb]|[MESxyz])(?:2'?|['’])?"
MOVE_REGEX = re.compile(r"([RLUDFB]w?|[rludfb]|[MESxyz])(2'?|['’])?")
MOVE_GROUP_REGEX = re.compile(rf"(?:{MOVE_PAT})+")

BUILTIN_SCHEMES = {
    "Classic Light":          {"bg": "#ECEFF4", "panel": "#F7F9FC", "fg": "#1B1E28", "input_bg": "#FFFFFF", "input_fg": "#11131A", "border": "#C5CCD6", "accent": "#2563EB"},
    "Classic Dark":           {"bg": "#161822", "panel": "#1F2230", "fg": "#E6EAF2", "input_bg": "#272B3B", "input_fg": "#F5F7FC", "border": "#3A4058", "accent": "#60A5FA"},
    "Obsidian High-Contrast": {"bg": "#0D0E12", "panel": "#16181F", "fg": "#F8FAFC", "input_bg": "#1E212B", "input_fg": "#FFFFFF", "border": "#475569", "accent": "#38BDF8"},
    "Warm Paper":             {"bg": "#D9C3A5", "panel": "#E4D2B9", "fg": "#2C1D11", "input_bg": "#EDE0CC", "input_fg": "#22150B", "border": "#AD8F69", "accent": "#8B4E24"},
    "Beach":                  {"bg": "#F3E6AE", "panel": "#F7EDC1", "fg": "#10374F", "input_bg": "#FAF3D4", "input_fg": "#0B283A", "border": "#CBB976", "accent": "#008B9A"},
    "Sky Daydream":           {"bg": "#A6CEEE", "panel": "#BCDCF5", "fg": "#0D2740", "input_bg": "#D1E8FA", "input_fg": "#091E33", "border": "#6EA3CE", "accent": "#155FA0"},
    "Mocha":                  {"bg": "#241A15", "panel": "#31241E", "fg": "#F3E6D8", "input_bg": "#3E2E26", "input_fg": "#FFF7EE", "border": "#6F5243", "accent": "#D49B6A"},
    "Evening":                {"bg": "#1D172B", "panel": "#28203B", "fg": "#EFE9FA", "input_bg": "#33294B", "input_fg": "#FAF7FF", "border": "#5A4A80", "accent": "#F49D6E"},
    "Bubblegum":              {"bg": "#FBCFE8", "panel": "#FCE7F3", "fg": "#500724", "input_bg": "#FFF5FA", "input_fg": "#3B071C", "border": "#F472B6", "accent": "#DB2777"},
    "Retro Synthwave":        {"bg": "#120924", "panel": "#1C1033", "fg": "#F5F3FF", "input_bg": "#281748", "input_fg": "#FFFFFF", "border": "#7C3AED", "accent": "#F43F5E"},
    "Hacker Terminal":        {"bg": "#050A05", "panel": "#0B140C", "fg": "#86EFAC", "input_bg": "#101E12", "input_fg": "#BBF7D0", "border": "#166534", "accent": "#22C55E"},
    "Mint Cream":             {"bg": "#D1FAE5", "panel": "#ECFDF5", "fg": "#064E3B", "input_bg": "#F6FFFA", "input_fg": "#022C22", "border": "#6EE7B7", "accent": "#059669"},
    "Lavender Haze":          {"bg": "#E9D5FF", "panel": "#F3E8FF", "fg": "#3B0764", "input_bg": "#FAF5FF", "input_fg": "#2E054E", "border": "#C084FC", "accent": "#7C3AED"},
    "Crimson":                {"bg": "#1B0B0E", "panel": "#291116", "fg": "#FFF1F2", "input_bg": "#38181F", "input_fg": "#FFFFFF", "border": "#881337", "accent": "#E11D48"},
    "Nordic Frost":           {"bg": "#2E3440", "panel": "#3B4252", "fg": "#ECEFF4", "input_bg": "#434C5E", "input_fg": "#F8FAFC", "border": "#4C566A", "accent": "#88C0D0"},
}


def build_builtin_alg_sets():
    """Return dict[set_id -> dict(name, category, stage_hints, locked, algs=[(name, alg), ...])]."""
    sets = {}

    def _add(sid, name, category, hints, algs):
        sets[sid] = {
            "id": sid,
            "name": name,
            "category": category,
            "stage_hints": list(hints),
            "locked": True,
            "algs": [(str(n), str(a)) for n, a in algs],
        }

    # --- Basics / Beginner LBL ---
    _add("basics_triggers", "Basics: Core Triggers", "Basics", ["fl_corners", "f2l", "oll", "oll_eo", "ocll"], [
        ("Sexy Move", "R U R' U'"),
        ("Inverse Sexy", "U R U' R'"),
        ("Left Sexy", "L' U' L U"),
        ("Sledgehammer", "R' F R F'"),
        ("Hedgeslammer", "F R' F' R"),
        ("Sune", "R U R' U R U2 R'"),
        ("Anti-Sune", "R U2 R' U' R U' R'"),
        ("Niklas", "U R U' L' U R' U' L"),
    ])

    _add("lbl_fl_corners", "Beginner: First Layer Corners", "Beginner", ["fl_corners"], [
        ("Insert Right", "R U R'"),
        ("Insert Front", "U R U' R'"),
        ("Top Sticker Up", "R U2 R' U' R U R'"),
        ("Twist In-Slot CW", "R U R' U' R U R'"),
        ("Twist In-Slot CCW", "R U' R' U R U' R'"),
    ])

    _add("lbl_ml_edges", "Beginner: Middle Layer Edges", "Beginner", ["ml_edges"], [
        ("Insert Right (UF -> FR)", "U R U' R' U' F' U F"),
        ("Insert Left (UF -> FL)", "U' L' U L U F U' F'"),
    ])

    _add("lbl_ll_eo", "Beginner: Last Layer Cross (EO)", "Beginner", ["oll_eo", "oll"], [
        ("Line (F R U R' U' F')", "F R U R' U' F'"),
        ("L-Shape (f R U R' U' f')", "f R U R' U' f'"),
    ])

    _add("lbl_ll_ocll", "Beginner: Orient Corners (Sune Only)", "Beginner", ["ocll", "oll"], [
        ("Sune", "R U R' U R U2 R'"),
        ("Anti-Sune", "R U2 R' U' R U' R'"),
    ])

    _add("lbl_ll_cpll", "Beginner: Permute Corners (2-Look)", "Beginner", ["cpll", "pll"], [
        ("Adjacent Swap (Jb)", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("Diagonal Swap (Y)", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
        ("Niklas 3-Cycle", "U R U' L' U R' U' L"),
    ])

    _add("lbl_ll_epll", "Beginner: Permute Edges (Ua / Ub / H / Z)", "Beginner", ["epll", "pll"], [
        ("Ua Perm", "R U' R U R U R U' R' U' R2"),
        ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
        ("H Perm", "M2 U M2 U2 M2 U M2"),
        ("Z Perm", "M' U M2 U M2 U M' U2 M2"),
    ])

    # --- CFOP 2-Look OLL ---
    _add("cfop_2look_oll", "CFOP: 2-Look OLL (10 Algs)", "CFOP", ["oll", "oll_eo", "ocll"], [
        ("2-Look: Line (OLL 45)", "F R U R' U' F'"),
        ("2-Look: L-Shape (OLL 44)", "f R U R' U' f'"),
        ("2-Look: Dot (OLL 2)", "F R U R' U' F' f R U R' U' f'"),
        ("OLL 27 — Sune", "R U R' U R U2 R'"),
        ("OLL 26 — Anti-Sune", "R U2 R' U' R U' R'"),
        ("OLL 21 — H (Double Sune)", "R U2 R' U' R U R' U' R U' R'"),
        ("OLL 22 — Pi (Bruno)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("OLL 25 — L (Bowtie)", "F' r U R' U' r' F R"),
        ("OLL 24 — T (Chameleon)", "r U R' U' r' F R F'"),
        ("OLL 23 — U (Headlights)", "R2 D R' U2 R D' R' U2 R'"),
    ])

    # --- CFOP Full 57 OLL ---
    _add("cfop_full_oll", "CFOP: Full OLL (57 Algs)", "CFOP", ["oll"], [
        ("OLL 1 — Runway", "R U2 R2 F R F' U2 R' F R F'"),
        ("OLL 2 — Zamboni", "F R U R' U' F' f R U R' U' f'"),
        ("OLL 3 — Anti-Mouse", "f R U R' U' f' U' F R U R' U' F'"),
        ("OLL 4 — Mouse", "f R U R' U' f' U F R U R' U' F'"),
        ("OLL 5 — Lefty Square", "l' U2 L U L' U l"),
        ("OLL 6 — Righty Square", "r U2 R' U' R U' r'"),
        ("OLL 7 — Wide Sune", "r U R' U R U2 r'"),
        ("OLL 8 — Left Wide Sune", "l' U' L U' L' U2 l"),
        ("OLL 9 — Kite", "R U R' U' R' F R2 U R' U' F'"),
        ("OLL 10 — Anti-Kite", "R U R' U R' F R F' R U2 R'"),
        ("OLL 11 — Downstairs", "r U R' U R' F R F' R U2 r'"),
        ("OLL 12 — Upstairs", "M' R' U' R U' R' U2 R U' M"),
        ("OLL 13 — Gun", "r U' r' U' r U r' F' U F"),
        ("OLL 14 — Anti-Gun", "R' F R U R' F' R F U' F'"),
        ("OLL 15 — Squeegee", "r' U' r R' U' R U r' U r"),
        ("OLL 16 — Anti-Squeegee", "r U r' R U R' U' r U' r'"),
        ("OLL 17 — Slash", "R U R' U R' F R F' U2 R' F R F'"),
        ("OLL 18 — Crown", "r U R' U R U2 r2 U' R U' R' U2 r"),
        ("OLL 19 — Bunny", "M U R U R' U' M' R' F R F'"),
        ("OLL 20 — X-Checkers", "r U R' U' M2 U R U' R' U' M'"),
        ("OLL 21 — H (Double Sune)", "R U2 R' U' R U R' U' R U' R'"),
        ("OLL 22 — Pi (Bruno)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("OLL 23 — U (Headlights)", "R2 D R' U2 R D' R' U2 R'"),
        ("OLL 24 — T (Chameleon)", "r U R' U' r' F R F'"),
        ("OLL 25 — L (Bowtie)", "F' r U R' U' r' F R"),
        ("OLL 26 — Anti-Sune", "R U2 R' U' R U' R'"),
        ("OLL 27 — Sune", "R U R' U R U2 R'"),
        ("OLL 28 — Stealth", "r U R' U' M U R U' R'"),
        ("OLL 29 — Awkward 1", "M U R U R' U' R' F R F' M'"),
        ("OLL 30 — Awkward 2", "F U R U2 R' U' R U2 R' U' F'"),
        ("OLL 31 — Couch", "R' U' F U R U' R' F' R"),
        ("OLL 32 — Anti-Couch", "S R U R' U' R' F R f'"),
        ("OLL 33 — T Key", "R U R' U' R' F R F'"),
        ("OLL 34 — C City", "R U R2 U' R' F R U R U' F'"),
        ("OLL 35 — Fish Salad", "R U2 R2 F R F' R U2 R'"),
        ("OLL 36 — W Sea Weed", "L' U' L U' L' U L U L F' L' F"),
        ("OLL 37 — Mounted Fish", "F R' F' R U R U' R'"),
        ("OLL 38 — W Mario", "R U R' U R U' R' U' R' F R F'"),
        ("OLL 39 — Fung", "L F' L' U' L U F U' L'"),
        ("OLL 40 — Anti-Fung", "R' F R U R' U' F' U R"),
        ("OLL 41 — Awkward 3", "R U R' U R U2 R' F R U R' U' F'"),
        ("OLL 42 — Awkward 4", "R' U' R U' R' U2 R F R U R' U' F'"),
        ("OLL 43 — Anti-P", "f' L' U' L U f"),
        ("OLL 44 — P Shape", "f R U R' U' f'"),
        ("OLL 45 — T Suit Up", "F R U R' U' F'"),
        ("OLL 46 — C Seesaw", "R' U' R' F R F' U R"),
        ("OLL 47 — Anti-Breakneck", "F' L' U' L U L' U' L U F"),
        ("OLL 48 — Breakneck", "F R U R' U' R U R' U' F'"),
        ("OLL 49 — Right Squeezy", "r U' r2 U r2 U r2 U' r"),
        ("OLL 50 — Left Squeezy", "r' U r2 U' r2 U' r2 U r'"),
        ("OLL 51 — Bottlecap", "f R U R' U' R U R' U' f'"),
        ("OLL 52 — Rice Cooker", "R' F' U' F U' R U R' U R"),
        ("OLL 53 — Frying Pan", "r' U' R U' R' U R U' R' U2 r"),
        ("OLL 54 — Anti-Frying Pan", "r U R' U R U' R' U R U2 r'"),
        ("OLL 55 — Highway", "R U2 R2 U' R U' R' U2 F R F'"),
        ("OLL 56 — Streetlights", "r' U' r U' R' U R U' R' U R r' U r"),
        ("OLL 57 — Mummy (H-EO)", "R U R' U' M' U R U' r'"),
    ])

    # --- CFOP 2-Look PLL ---
    _add("cfop_2look_pll", "CFOP: 2-Look PLL (6 Algs)", "CFOP", ["pll", "cpll", "epll"], [
        ("Adjacent Corners (Jb)", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("Diagonal Corners (Y)", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
        ("Ua Perm", "R U' R U R U R U' R' U' R2"),
        ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
        ("H Perm", "M2 U M2 U2 M2 U M2"),
        ("Z Perm", "M' U M2 U M2 U M' U2 M2"),
    ])

    # --- CFOP Full 21 PLL (5 Cuber Sets from v91b) ---
    pll_sets_raw = {
        "cfop_pll_standard": ("CFOP: Full PLL — Standard (21)", [
            ("T Perm", "R U R' U' R' F R2 U' R' U' R U R' F'"),
            ("Y Perm", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
            ("Ua Perm", "R U' R U R U R U' R' U' R2"),
            ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
            ("H Perm", "M2 U M2 U2 M2 U M2"),
            ("Z Perm", "M' U M2 U M2 U M' U2 M2"),
            ("Aa Perm", "x R' U R' D2 R U' R' D2 R2 x'"),
            ("Ab Perm", "x R2 D2 R U R' D2 R U' R x'"),
            ("F Perm", "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R"),
            ("Ja Perm", "x R2 F R F' R U2 r' U r U2 x'"),
            ("Jb Perm", "R U R' F' R U R' U' R' F R2 U' R'"),
            ("Ra Perm", "R U' R' U' R U R D R' U' R D' R' U2 R'"),
            ("Rb Perm", "R' U2 R U2 R' F R U R' U' R' F' R2"),
            ("Ga Perm", "R2 U R' U R' U' R U' R2 U' D R' U R D'"),
            ("Gb Perm", "R' U' R U D' R2 U R' U R U' R U' R2 D"),
            ("Gc Perm", "R2 U' R U' R U R' U R2 U D' R U' R' D"),
            ("Gd Perm", "R U R' U' D R2 U' R U' R' U R' U R2 D'"),
            ("E Perm", "x' R U' R' D R U R' D' R U R' D R U' R' D' x"),
            ("Na Perm", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'"),
            ("Nb Perm", "R' U R U' R' F' U' F R U R' F R' F' R U' R"),
            ("V Perm", "R' U R' U' R D' R' D R' U D' R2 U' R2 D R2"),
        ]),
        "cfop_pll_jperm": ("CFOP: Full PLL — J Perm (21)", [
            ("T Perm", "R U R' U' R' F R2 U' R' U' R U R' F'"),
            ("Y Perm", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
            ("Ua Perm", "R U' R U R U R U' R' U' R2"),
            ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
            ("H Perm", "M2 U' M2 U2 M2 U' M2"),
            ("Z Perm", "M' U' M2 U' M2 U' M' U2 M2"),
            ("Aa Perm", "l' U R' D2 R U' R' D2 R2"),
            ("Ab Perm", "x R2 D2 R U R' D2 R U' R x'"),
            ("F Perm", "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R"),
            ("Ja Perm", "x R2 F R F' R U2 r' U r U2 x'"),
            ("Jb Perm", "R U R' F' R U R' U' R' F R2 U' R'"),
            ("Ra Perm", "R U' R2 D' R U R' D R U' R U' R' U R U R'"),
            ("Rb Perm", "R' U2 R U2 R' F R U R' U' R' F' R2"),
            ("Ga Perm", "R2 U R' U R' U' R U' R2 U' D R' U R D'"),
            ("Gb Perm", "R' U' R U D' R2 U R' U R U' R U' R2 D"),
            ("Gc Perm", "R2 U' R U' R U R' U R2 U D' R U' R' D"),
            ("Gd Perm", "R U R' U' D R2 U' R U' R' U R' U R2 D'"),
            ("E Perm", "x' R U' R' D R U R' D' R U R' D R U' R' D' x"),
            ("Na Perm", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'"),
            ("Nb Perm", "R' U R U' R' F' U' F R U R' F R' F' R U' R"),
            ("V Perm", "R' U R' U' R D' R' D R' U D' R2 U' R2 D R2"),
        ]),
        "cfop_pll_cubesills": ("CFOP: Full PLL — CubeSkills (21)", [
            ("T Perm", "R U R' U' R' F R2 U' R' U' R U R' F'"),
            ("Y Perm", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
            ("Ua Perm", "R U' R U R U R U' R' U' R2"),
            ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
            ("H Perm", "M2 U M2 U2 M2 U M2"),
            ("Z Perm", "M' U M2 U M2 U M' U2 M2"),
            ("Aa Perm", "x R' U R' D2 R U' R' D2 R2 x'"),
            ("Ab Perm", "x R2 D2 R U R' D2 R U' R x'"),
            ("F Perm", "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R"),
            ("Ja Perm", "R' U L' U2 R U' R' U2 R L"),
            ("Jb Perm", "R U R' F' R U R' U' R' F R2 U' R'"),
            ("Ra Perm", "R U' R' U' R U R D R' U' R D' R' U2 R'"),
            ("Rb Perm", "R' U2 R U2 R' F R U R' U' R' F' R2"),
            ("Ga Perm", "R2 u R' U R' U' R u' R2 y' R' U R"),
            ("Gb Perm", "F' U' F R2 u R' U R U' R u' R2"),
            ("Gc Perm", "R2 U' R U' R U R' U R2 D' U R U' R' D"),
            ("Gd Perm", "R U R' y' R2 u' R U' R' U R' u R2"),
            ("E Perm", "x' R U' R' D R U R' D' R U R' D R U' R' D' x"),
            ("Na Perm", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'"),
            ("Nb Perm", "R' U L' U2 R U' L R' U L' U2 R U' L"),
            ("V Perm", "R' U R' U' y R' F' R2 U' R' U R' F R F"),
        ]),
    }
    for sid, (sname, salgs) in pll_sets_raw.items():
        _add(sid, sname, "CFOP", ["pll"], salgs)

    # --- Roux Sets ---
    _add("roux_2look_cmll", "Roux: 2-Look CMLL (9 Algs)", "Roux", ["cmll"], [
        ("1. Sune (OCLL)", "R U R' U R U2 R'"),
        ("2. Anti-Sune (OCLL)", "R U2 R' U' R U' R'"),
        ("3. H / Double Sune (OCLL)", "R U R' U R U' R' U R U2 R'"),
        ("4. Pi / Bruno (OCLL)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("5. U / Headlights (OCLL)", "R2 D R' U2 R D' R' U2 R'"),
        ("6. T / Chameleon (OCLL)", "r U R' U' r' F R F'"),
        ("7. L / Bowtie (OCLL)", "F' r U R' U' r' F R"),
        ("8. Adjacent Corner Swap (Jb)", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("9. Diagonal Corner Swap (Y)", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
    ])

    _add("roux_full_cmll_kian", "Roux: Full CMLL — Kian Mansour (42)", "Roux", ["cmll"], [
        ("O1 (Adjacent Swap)", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("O2 (Diagonal Swap)", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
        ("H1 (Columns)", "R U2 R' U' R U R' U' R U' R'"),
        ("H2 (Rows)", "F R U R' U' R U R' U' R U R' U' F'"),
        ("H3 (Right Bar)", "R U R' U R U L' U R' U' L"),
        ("H4 (Back Bar)", "R U2 R2 F R F' U2 R' F R F'"),
        ("Pi1 (Right Bar)", "r U' r2 U r2 U r2 U' r"),
        ("Pi2 (Backslash)", "R' F R U F U' R U R' U' F'"),
        ("Pi3 (X-Checker)", "R U2 R' U2 R' F R2 U R' U' F'"),
        ("Pi4 (Forward Slash)", "F R' F' R U2 R U' R' U R U2 R'"),
        ("Pi5 (Columns)", "R' F' U' F U' R U R' U R"),
        ("Pi6 (Left Bar)", "L' U R U' L U' R' U' R U' R'"),
        ("U1 (Forward Slash)", "R2 D R' U2 R D' R' U2 R'"),
        ("U2 (Backslash)", "R2 D' R U2 R' D R U2 R"),
        ("U3 (Front Row)", "R' U' F' U F R"),
        ("U4 (Rows)", "R U R' U R U2 R2 U' R U' R' U2 R"),
        ("U5 (X-Checker)", "F R2 D R' U R D' R2 U' F'"),
        ("U6 (Back Row)", "F R U' R' U R U R' U R U' R' F'"),
        ("T1 (Left Bar)", "r U R' U' r' F R F'"),
        ("T2 (Right Bar)", "l' U' L U l F' L' F"),
        ("T3 (Rows)", "r' U r U2 R2 F R F' R"),
        ("T4 (Front Row)", "R U2 R' U' R U' R2 U2 R U R' U R"),
        ("T5 (Back Row)", "R' U R2 D r' U2 r D' R2 U' R"),
        ("T6 (Columns)", "F R U R' U' R U' R' U' R U R' F'"),
        ("S1 (Left Bar)", "R U R' U R U2 R'"),
        ("S2 (X-Checker)", "R U R' U R2 D R' U2 R D' R2"),
        ("S3 (Forward Slash)", "F R' F' R U2 R U2 R'"),
        ("S4 (Columns)", "R2 D' R U' R' D R U' R U R' U R"),
        ("S5 (Right Bar)", "r U' r' U' r U r' F' U F"),
        ("S6 (Backslash)", "R U R' F' R U R' U R U2 R' F R U' R'"),
        ("AS1 (Right Bar)", "R' U' R U' R' U2 R"),
        ("AS2 (Columns)", "R U2 R' U2 R' F R F'"),
        ("AS3 (Backslash)", "R2 D R' U R D' R' U R' U' R U' R'"),
        ("AS4 (X-Checker)", "R U2 R' F R' F' R U' R U' R'"),
        ("AS5 (Forward Slash)", "L' U R U' L U R'"),
        ("AS6 (Left Bar)", "F' r U R' U' r' F R U' R U2 R' U' R U' R'"),
        ("L1 (Best / Pure)", "F R' F' r U R U' r'"),
        ("L2 (Good)", "F R U' R' U' R U2 R' U' F'"),
        ("L3 (Pure Diagonal)", "R U2 R D R' U2 R D' R2"),
        ("L4 (Front Comm)", "R' U2 R' D' R U2 R' D R2"),
        ("L5 (Back Comm)", "r U2 R2 F R F' R U2 r'"),
        ("L6 (Diagonal)", "R U R' U R U' R' U R U' R' U R U2 R'"),
    ])

    _add("roux_lse", "Roux: LSE Essentials (10 Algs)", "Roux", ["roux_lse"], [
        ("EO: Arrow (3U + 1D)", "M' U M'"),
        ("EO: Good Arrow", "M' U' M"),
        ("EO: 2-Flip Opposite", "M' U M' U2 M' U M'"),
        ("EO: 2-Flip Adjacent", "M' U M U' M' U M'"),
        ("EO: 4-Flip (All U Bad)", "M' U2 M' U2 M' U M'"),
        ("EO: 6-Flip (All Bad)", "R U' r' U' M' U r U r'"),
        ("4b: UL/UR Top Pair", "U2 M2 U2"),
        ("4c: 3-Cycle", "M' U2 M U2"),
        ("4c: Opposite Bars", "U2 M2 U2 M2"),
        ("4c: Dots / 4-Edge Swap", "E2 M E2 M'"),
    ])

    # --- ZZ Sets ---
    _add("zz_ocll", "ZZ: OCLL (7 Algs)", "ZZ", ["ocll", "oll"], [
        ("OCLL: Sune", "R U R' U R U2 R'"),
        ("OCLL: Anti-Sune", "R U2 R' U' R U' R'"),
        ("OCLL: H (Double Sune)", "R U R' U R U' R' U R U2 R'"),
        ("OCLL: Pi (Bruno)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("OCLL: U (Headlights)", "R2 D' R U2 R' D R U2 R"),
        ("OCLL: T (Chameleon)", "r U R' U' r' F R F'"),
        ("OCLL: L (Bowtie)", "F' r U R' U' r' F R"),
    ])

    _add("zz_epll", "ZZ: EPLL (4 Algs)", "ZZ", ["epll", "pll"], [
        ("EPLL: Ua Perm", "R U' R U R U R U' R' U' R2"),
        ("EPLL: Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
        ("EPLL: H Perm", "M2 U M2 U2 M2 U M2"),
        ("EPLL: Z Perm", "M2 U M2 U M' U2 M2 U2 M' U2"),
    ])

    _add("zz_coll_phil", "ZZ: Full COLL — Phil Yu (40 Algs)", "ZZ", ["coll", "cmll"], [
        ("H1 (Columns)", "R U2 R' U' R U R' U' R U' R'"),
        ("H2 (Rows)", "F R U R' U' R U R' U' R U R' U' F'"),
        ("H3 (Right Bar)", "R U R' U R U L' U R' U' L"),
        ("H4 (Back Bar)", "F R U' R' U R U2 R' U' R U R' U' F'"),
        ("Pi1 (Right Bar)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("Pi2 (Backslash)", "R' U' F' R U R' U' R' F R2 U2 R' U2 R"),
        ("Pi3 (X-Checker)", "R U R' U' R' F R2 U R' U' R U R' U' F'"),
        ("Pi4 (Forward Slash)", "F U R U' R' U R U' R2 F' R U R U' R'"),
        ("Pi5 (Columns)", "R U D' R U R' D R2 U' R' U' R2 U2 R"),
        ("Pi6 (Left Bar)", "R U R' U F' R U2 R' U2 R' F R"),
        ("U1 (Forward Slash)", "R2 D R' U2 R D' R' U2 R'"),
        ("U2 (Backslash)", "R2 D' R U2 R' D R U2 R"),
        ("U3 (Front Row)", "R2 D' R U R' D R U R U' R' U' R"),
        ("U4 (Rows)", "R U R' U R U2 R2 U' R U' R' U2 R"),
        ("U5 (X-Checker)", "R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R"),
        ("U6 (Back Row)", "F R U' R' U R U R' U R U' R' F'"),
        ("T1 (Left Bar)", "R U R D R' U' R D' R2"),
        ("T2 (Right Bar)", "R' U' R' D' R U R' D R2"),
        ("T3 (Rows)", "L U' L' U2 L R U' L' U R'"),
        ("T4 (Front Row)", "R' U2 R U R' U R2 U2 R' U' R U' R'"),
        ("T5 (Back Row)", "R' U R2 D r' U2 r D' R2 U' R"),
        ("T6 (Columns)", "F R U R' U' R U' R' U' R U R' F'"),
        ("L1 (Pure)", "F R' F' r U R U' r'"),
        ("L2 (Good)", "F R U' R' U' R U2 R' U' F'"),
        ("L3 (Pure Diagonal)", "R U2 R D R' U2 R D' R2"),
        ("L4 (Front Comm)", "R' U2 R' D' R U2 R' D R2"),
        ("L5 (Back Comm)", "r U2 R2 F R F' R U2 r'"),
        ("L6 (Diagonal)", "R U R' U R U' R' U R U' R' U R U2 R'"),
        ("S1 (Left Bar)", "R U R' U R U2 R'"),
        ("S2 (X-Checker)", "R U R' U R2 D R' U2 R D' R2"),
        ("S3 (Forward Slash)", "f R' F' R U2 R U2 R' U2 S'"),
        ("S4 (Columns)", "R2 D' R U' R' D R U' R U R' U R"),
        ("S5 (Right Bar)", "R U' L' U R' U' L"),
        ("S6 (Backslash)", "R U R' F' R U R' U R U2 R' F R U' R'"),
        ("AS1 (Right Bar)", "R' U' R U' R' U2 R"),
        ("AS2 (Columns)", "R U2 R' U' F' R U R' U' R' F R2 U' R'"),
        ("AS3 (Backslash)", "R2 D R' U R D' R' U R' U' R U' R'"),
        ("AS4 (X-Checker)", "R U' R' U2 R U' R' U2 R' D' R U R' D R"),
        ("AS5 (Forward Slash)", "L' U R U' L U R'"),
        ("AS6 (Left Bar)", "F' r U R' U' r' F R U' R U2 R' U' R U' R'"),
    ])

    _add("zz_zbll_starter", "ZZ: ZBLL Starter Subset (20 Algs)", "ZZ", ["zbll", "pll"], [
        ("H-ZBLL 1", "R U R' U R U' R' U R U2 R'"),
        ("H-ZBLL 2", "R U2 R' U' R U R' U' R U' R'"),
        ("H-ZBLL 3", "R' U' R U' R' U R U' R' U2 R"),
        ("H-ZBLL 4", "F R U R' U' R U R' U' R U R' U' F'"),
        ("H-ZBLL 5", "R U R' U R U L' U R' U' L"),
        ("T-ZBLL 1", "R U2 R' U' R U' R2 U2 R U R' U R"),
        ("T-ZBLL 2", "R' U2 R U R' U R2 U2 R' U' R U' R'"),
        ("T-ZBLL 3", "r U R' U' r' F R F'"),
        ("T-ZBLL 4", "R' U R2 D r' U2 r D' R2 U' R"),
        ("T-ZBLL 5", "R' U R U2 R' L' U R U' L"),
        ("U-ZBLL 1", "R' U' R U' R' U2 R2 U R' U R U2 R'"),
        ("U-ZBLL 2", "R U R' U R U2 R2 U' R U' R' U2 R"),
        ("U-ZBLL 3", "R2 D R' U2 R D' R' U2 R'"),
        ("U-ZBLL 4", "R2 D' R U2 R' D R U2 R"),
        ("U-ZBLL 5", "R' U2 R F U' R' U' R U F'"),
        ("L-ZBLL 1", "R U R' U R U' R' U R U' R' U R U2 R'"),
        ("L-ZBLL 2", "R U2 R' U' R U' R' U2 R U R' U R U2 R'"),
        ("L-ZBLL 3", "F' r U R' U' r' F R"),
        ("L-ZBLL 4", "R U2 R D R' U2 R D' R2"),
        ("L-ZBLL 5", "R' U2 R' D' R U2 R' D R2"),
    ])

    # --- Classic: Don Taylor (1980, "Mastering Rubik's Cube") ---
    _add("dt1980_u_corners", "Don Taylor (1980): Top Layer Corners", "Classic", ["u_fl_corners"], [
        ("Case A (Front Sticker -> UFR)", "F D F'"),
        ("Case B (Right Sticker -> UFR)", "R' D' R"),
        ("Case C (Down Sticker -> UFR)", "R' D R D2 R' D' R"),
        ("Extract UFR -> DFR", "R' D R"),
    ])

    _add("dt1980_ml_edges_fl", "Don Taylor (1980): Middle Layer Edges (FL Slot)", "Classic", ["ml_edges"], [
        ("Case A (UB -> FL) / Extract", "F U2 R U R' U2 F'"),
        ("Case B (UB -> FL Flipped)", "F U2 R U' R' U2 F'"),
    ])

    _add("dt1980_ll_cpos", "Don Taylor (1980): LL Corner Positions (Ignore Ori)", "Classic", ["ll_cpos"], [
        ("Aa Perm (3-Cycle)", "L' U R U' L U R' U'"),
        ("Ab Perm (3-Cycle)", "U R U' L' U R' U' L"),
        ("T Perm (Adj Swap)", "F U' B' U F' U' B U2"),
        ("Y Perm (Diag Swap)", "U F U R U' R' F'"),
    ])

    _add("dt1980_ll_epos", "Don Taylor (1980): LL Edge Positions (Ignore Ori)", "Classic", ["ll_epos"], [
        ("Ub Perm (3-Cycle)", "L2 U F' B L2 F B' U L2"),
        ("Ua Perm (3-Cycle)", "L2 U' F' B L2 F B' U' L2"),
        ("H Perm (Opp Swap)", "R2 L2 D R2 L2 U2 R2 L2 D R2 L2"),
        ("Z Perm (Adj Swap)", "R B U B' U' R2 F' U' F U R"),
    ])

    _add("dt1980_ll_ctwist", "Don Taylor (1980): Pure Corner Twirl (Step 5a)", "Classic", ["ll_ctwist"], [
        ("Twirl 2 Adj (UFR CW / UBR CCW)", "R' D R F D F' U F D' F' R' D' R U'"),
        ("Twirl 2 Diag (UFR CW / ULB CCW)", "R' D R F D F' U2 F D' F' R' D' R U2"),
        ("Twirl 2 Adj (UFR CW / UFL CCW)", "R' D R F D F' U' F D' F' R' D' R U"),
    ])

    _add("dt1980_ll_eflip", "Don Taylor (1980): Pure Edge Flip (Step 5b)", "Classic", ["ll_eflip"], [
        ("Flip 2 Adj Edges", "F U D' L2 U2 D2 R U R' D2 U2 L2 D U' F' U'"),
        ("Flip 2 Opp Edges", "F U D' L2 U2 D2 R U2 R' D2 U2 L2 D U' F' U2"),
    ])

    # --- Mehta (Mehta-OS Core Macro Sets) ---
    _add("mehta_6co_core", "Mehta: 6CO Core (<R, U> + OCLL)", "Mehta", ["mehta_6co"], [
        ("Swap DFR/DRB Up (R2 U R2)", "R2 U R2"),
        ("Swap DFR/DRB Up' (R2 U' R2)", "R2 U' R2"),
        ("Swap DFR/DRB Up2 (R2 U2 R2)", "R2 U2 R2"),
        ("Sune", "R U R' U R U2 R'"),
        ("Anti-Sune", "R U2 R' U' R U' R'"),
        ("H (Double Sune)", "R U2 R' U' R U R' U' R U' R'"),
        ("Pi (Bruno)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("U (Headlights)", "R2 D R' U2 R D' R' U2 R'"),
        ("T (Chameleon)", "r U R' U' r' F R F'"),
        ("L (Bowtie)", "F' r U R' U' r' F R"),
    ])

    _add("mehta_6cp_core", "Mehta: 6CP Core (<R2, U> + Corner PLLs)", "Mehta", ["mehta_6cp"], [
        ("R2 U R2", "R2 U R2"),
        ("R2 U' R2", "R2 U' R2"),
        ("R2 U2 R2", "R2 U2 R2"),
        ("Jb Perm (Adj Swap)", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("Y Perm (Diag Swap)", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
    ])

    _add("mehta_l5ep_core", "Mehta: L5EP Core (<R, U, M> 5-Edge Perms)", "Mehta", ["mehta_l5ep"], [
        ("DR-UF-UL 3-Cycle (R2 Ua R2)", "R' U' R U R U R U' R' U'"),
        ("DR-UL-UF 3-Cycle (R2 Ub R2)", "U R U R' U' R' U' R' U R"),
        ("Ua Perm", "R U' R U R U R U' R' U' R2"),
        ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
        ("H Perm", "M2 U M2 U2 M2 U M2"),
        ("Z Perm", "M' U M2 U M2 U M' U2 M2"),
    ])

    # --- Blindfolded: Old Pochmann (3BLD) Core Swaps ---
    _add("bld_op_core", "Blindfolded: Old Pochmann Core Swaps (T / Ja / Jb / Ra / Y)", "Blindfolded", ["bld_op_edges", "bld_op_parity", "bld_op_corners"], [
        ("Edge Swap — T Perm (UR <-> UL)", "R U R' U' R' F R2 U' R' U' R U R' F'"),
        ("Edge Swap — Jb Perm (UR <-> UF)", "R U R' F' R U R' U' R' F R2 U' R' U'"),
        ("Edge Swap — Ja Perm (UR <-> UB)", "U2 L' U' L F L' U' L U L F' L2 U L U'"),
        ("Parity — Ra Perm (URF<->UBR, UL<->UB)", "R U' R' U' R U R D R' U' R D' R' U2 R' U'"),
        ("Corner Swap — Modified Y Perm (ULB <-> DFR)", "R U' R' U' R U R' F' R U R' U' R' F R"),
    ])

    return sets


BUILTIN_ALG_SETS = build_builtin_alg_sets()


# ==============================================================================
# SECTION 2: 3D Math, Move Parser/Simplifier, NxNCubeState (v91b-compatible)
# ==============================================================================

def vec_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

def vec_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )

def vec_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])

def vec_scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)

def mat_mul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

def mat_vec(M, v):
    return (
        M[0][0] * v[0] + M[0][1] * v[1] + M[0][2] * v[2],
        M[1][0] * v[0] + M[1][1] * v[1] + M[1][2] * v[2],
        M[2][0] * v[0] + M[2][1] * v[1] + M[2][2] * v[2],
    )

def orthonormalize_matrix(M):
    def norm(v):
        l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
        return [v[0] / l, v[1] / l, v[2] / l]
    r0 = norm(M[0])
    d01 = r0[0] * M[1][0] + r0[1] * M[1][1] + r0[2] * M[1][2]
    r1 = norm([M[1][0] - d01 * r0[0], M[1][1] - d01 * r0[1], M[1][2] - d01 * r0[2]])
    r2 = list(vec_cross(r0, r1))
    return [r0, r1, r2]

def rot_x(rad):
    c, s = math.cos(rad), math.sin(rad)
    return [[1, 0, 0], [0, c, -s], [0, s, c]]

def rot_y(rad):
    c, s = math.cos(rad), math.sin(rad)
    return [[c, 0, s], [0, 1, 0], [-s, 0, c]]

def rot_z(rad):
    c, s = math.cos(rad), math.sin(rad)
    return [[c, -s, 0], [s, c, 0], [0, 0, 1]]

def build_view_base_matrix(elev_deg, yaw_deg):
    return mat_mul(rot_x(math.radians(elev_deg)), rot_y(math.radians(yaw_deg)))

def rotate_axis_angle(v, axis, angle_rad):
    c = math.cos(angle_rad)
    s = math.sin(angle_rad)
    kd = vec_dot(axis, v)
    kc = vec_cross(axis, v)
    return (
        v[0] * c + kc[0] * s + axis[0] * kd * (1.0 - c),
        v[1] * c + kc[1] * s + axis[1] * kd * (1.0 - c),
        v[2] * c + kc[2] * s + axis[2] * kd * (1.0 - c),
    )

def rotate_int_90(v, axis, cw_quarters):
    q = cw_quarters % 4
    res = v
    for _ in range(q):
        d = vec_dot(axis, res)
        cr = vec_cross(axis, res)
        res = (axis[0] * d - cr[0], axis[1] * d - cr[1], axis[2] * d - cr[2])
    return res

def orientation_basis(front_face, top_face):
    v_F = FACE_DEFS[front_face]["normal"]
    v_U = FACE_DEFS[top_face]["normal"]
    v_R = vec_cross(v_U, v_F)
    return {
        "R": v_R, "L": vec_scale(v_R, -1),
        "U": v_U, "D": vec_scale(v_U, -1),
        "F": v_F, "B": vec_scale(v_F, -1),
    }

def flat_matrix_for(front_face, top_face):
    v_F = FACE_DEFS[front_face]["normal"]
    v_U = FACE_DEFS[top_face]["normal"]
    v_R = vec_cross(v_U, v_F)
    return [list(v_R), list(v_U), list(v_F)]

@functools.lru_cache(maxsize=512)
def hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return (200, 200, 200)

def is_color_dark(hex_col):
    r, g, b = hex_to_rgb(hex_col)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0 < 0.52

def contrast_fg(bg_hex):
    return "#FFFFFF" if is_color_dark(bg_hex) else "#11111B"

def format_tps_label(tps):
    val = float(tps)
    return f"{val:.2f} TPS" if val < 1.0 else f"{val:.1f} TPS"

def nearest_tps_index(tps):
    try:
        val = float(tps)
    except Exception:
        return TPS_STEPS.index(DEFAULT_TPS)
    return min(range(len(TPS_STEPS)), key=lambda i: abs(TPS_STEPS[i] - val))

def invert_modifier(mod):
    if mod == "":
        return "'"
    if mod == "'":
        return ""
    return "2"

def parse_moves(text):
    """Parse 3x3x3 move text into (tokens, invalid_chunks). tokens = [(base, mod), ...]."""
    tokens, invalid = [], []
    if not text:
        return tokens, invalid
    for chunk in str(text).split():
        if not MOVE_GROUP_REGEX.fullmatch(chunk):
            invalid.append(chunk)
            continue
        for m in MOVE_REGEX.finditer(chunk):
            base = m.group(1)
            mod = m.group(2) or ""
            if mod == "’":
                mod = "'"
            elif mod == "2'":
                mod = "2"
            # Normalize Rw -> r for internal uniformity while preserving standard display
            if len(base) == 2 and base[1] == "w":
                base = base[0].lower()
            tokens.append((base, mod))
    return tokens, invalid

def format_moves(tokens):
    return " ".join(f"{b}{m}" for b, m in tokens)

def invert_moves(tokens):
    return [(b, invert_modifier(m)) for b, m in reversed(tokens)]

_FACE_AXIS = {
    "R": 0, "L": 0, "r": 0, "l": 0, "M": 0, "x": 0,
    "U": 1, "D": 1, "u": 1, "d": 1, "E": 1, "y": 1,
    "F": 2, "B": 2, "f": 2, "b": 2, "S": 2, "z": 2,
}
_MOD_TO_Q = {"": 1, "2": 2, "'": 3}
_Q_TO_MOD = {1: "", 2: "2", 3: "'"}

def simplify_moves(tokens):
    """Cancel adjacent same-face turns and commuting opposite face turns (R/L, U/D, F/B)."""
    stack = []
    for base, mod in tokens:
        q = _MOD_TO_Q.get(mod, 1)
        if not stack:
            stack.append((base, q))
            continue
        # Combine with same base across commuting opposite-face moves on the same axis
        ax = _FACE_AXIS.get(base, -1)
        merged = False
        if base in ("R", "L", "U", "D", "F", "B", "M", "E", "S"):
            # Scan backwards over commuting moves on the exact same axis
            i = len(stack) - 1
            while i >= 0 and _FACE_AXIS.get(stack[i][0], -2) == ax and stack[i][0] in ("R", "L", "U", "D", "F", "B", "M", "E", "S"):
                if stack[i][0] == base:
                    nq = (stack[i][1] + q) % 4
                    if nq == 0:
                        stack.pop(i)
                    else:
                        stack[i] = (base, nq)
                    merged = True
                    break
                i -= 1
        elif stack[-1][0] == base:
            nq = (stack[-1][1] + q) % 4
            if nq == 0:
                stack.pop()
            else:
                stack[-1] = (base, nq)
            merged = True
        if not merged:
            stack.append((base, q))
    return [(b, _Q_TO_MOD[q]) for b, q in stack]

def count_htm(tokens):
    total = 0
    for b, _m in tokens:
        if b in ("x", "y", "z"):
            continue
        elif b in ("M", "E", "S"):
            total += 2
        else:
            total += 1
    return total

def count_stm(tokens):
    return sum(0 if b in ("x", "y", "z") else 1 for b, _m in tokens)

def generate_random_scramble_3x3(length=20, rng=None):
    """Generate a WCA-style non-redundant 3x3x3 scramble."""
    r = rng if rng is not None else random
    pool = [("R", "X"), ("L", "X"), ("U", "Y"), ("D", "Y"), ("F", "Z"), ("B", "Z")]
    mods = ["", "'", "2"]
    moves = []
    last_axis = None
    used_on_axis = set()
    for _ in range(length):
        if last_axis is None:
            cands = pool
        elif len(used_on_axis) >= 2:
            cands = [(mv, ax) for mv, ax in pool if ax != last_axis]
        else:
            cands = [(mv, ax) for mv, ax in pool if ax != last_axis or mv not in used_on_axis]
        mv, ax = r.choice(cands)
        if ax != last_axis:
            last_axis = ax
            used_on_axis = {mv}
        else:
            used_on_axis.add(mv)
        moves.append(mv + r.choice(mods))
    return " ".join(moves)

_Y_CONJ_MAP = {
    # Rotate move around y CW (F->L, L->B, B->R, R->F)
    1: {"F": "L", "L": "B", "B": "R", "R": "F", "U": "U", "D": "D",
        "f": "l", "l": "b", "b": "r", "r": "f", "u": "u", "d": "d",
        "M": ("S", False), "S": ("M", True), "E": ("E", False),
        "x": ("z", True), "z": ("x", False), "y": ("y", False)},
    2: {"F": "B", "B": "F", "L": "R", "R": "L", "U": "U", "D": "D",
        "f": "b", "b": "f", "l": "r", "r": "l", "u": "u", "d": "d",
        "M": ("M", True), "S": ("S", True), "E": ("E", False),
        "x": ("x", True), "z": ("z", True), "y": ("y", False)},
    3: {"F": "R", "R": "B", "B": "L", "L": "F", "U": "U", "D": "D",
        "f": "r", "r": "b", "b": "l", "l": "f", "u": "u", "d": "d",
        "M": ("S", True), "S": ("M", False), "E": ("E", False),
        "x": ("z", False), "z": ("x", True), "y": ("y", False)},
}

def rotate_moves_y(tokens, quarters_cw):
    """Conjugate move tokens by y^quarters_cw (so alg acts on rotated slot without y rotations)."""
    q = quarters_cw % 4
    if q == 0:
        return list(tokens)
    mp = _Y_CONJ_MAP[q]
    out = []
    for b, m in tokens:
        mapped = mp.get(b, b)
        if isinstance(mapped, tuple):
            nb, flip = mapped
            out.append((nb, invert_modifier(m) if flip else m))
        else:
            out.append((mapped, m))
    return out


class NxNCubeState:
    """Visual 3x3x3 cubie state (identical interface to rubiks_cube_tool_v91b.py)."""

    def __init__(self, n=3):
        self.n = n
        self.cubies = []
        self.version = 0
        self.reset()

    def reset(self):
        self.cubies = []
        n = self.n
        coords = [-(n - 1) + 2 * i for i in range(n)]
        max_c = n - 1
        normal_to_face = {FACE_DEFS[f]["normal"]: f for f in FACE_ORDER}
        for ix in coords:
            for iy in coords:
                for iz in coords:
                    if abs(ix) != max_c and abs(iy) != max_c and abs(iz) != max_c:
                        continue
                    stickers = {}
                    for norm, fkey in normal_to_face.items():
                        if (ix * norm[0] + iy * norm[1] + iz * norm[2]) == max_c:
                            u_vec, v_vec = CUBIE_BASIS[norm]
                            lu = ix * u_vec[0] + iy * u_vec[1] + iz * u_vec[2]
                            lv = ix * v_vec[0] + iy * v_vec[1] + iz * v_vec[2]
                            col = (lu + max_c) // 2
                            row = (max_c - lv) // 2
                            is_center = (n % 2 == 1) and (abs(ix) + abs(iy) + abs(iz) == max_c)
                            stickers[norm] = {
                                "orig_face": fkey,
                                "color": FACE_DEFS[fkey]["color"],
                                "letter": fkey if is_center else None,
                                "col": col,
                                "row": row,
                                "rot_steps": 0,
                            }
                    self.cubies.append({"pos": (ix, iy, iz), "stickers": stickers})
        self.version += 1

    def move_spec(self, base, mod, frame_front="F", frame_top="U"):
        n = self.n
        max_c = n - 1
        axes = orientation_basis(frame_front, frame_top)
        core = base[0].lower() if (len(base) == 2 and base[1] == "w") else base

        if core in ("R", "L", "U", "D", "F", "B"):
            axis = axes[core]
            pred = lambda pos, ax=axis, t=max_c: vec_dot(pos, ax) == t
        elif core in ("r", "l", "u", "d", "f", "b"):
            axis = axes[core.upper()]
            min_proj = max_c - 2
            pred = lambda pos, ax=axis, mp=min_proj: vec_dot(pos, ax) >= mp
        elif core == "M":
            axis = axes["L"]
            pred = lambda pos, ax=axis: vec_dot(pos, ax) == 0
        elif core == "E":
            axis = axes["D"]
            pred = lambda pos, ax=axis: vec_dot(pos, ax) == 0
        elif core == "S":
            axis = axes["F"]
            pred = lambda pos, ax=axis: vec_dot(pos, ax) == 0
        elif core == "x":
            axis = axes["R"]
            pred = lambda pos: True
        elif core == "y":
            axis = axes["U"]
            pred = lambda pos: True
        elif core == "z":
            axis = axes["F"]
            pred = lambda pos: True
        else:
            axis = axes["U"]
            pred = lambda pos: False

        if mod == "":
            cw_q, angle = 1, -math.pi / 2.0
        elif mod == "'":
            cw_q, angle = -1, math.pi / 2.0
        else:
            cw_q, angle = 2, -math.pi
        return axis, pred, cw_q, angle

    def apply_move(self, axis, pred, cw_quarters):
        for c in self.cubies:
            if pred(c["pos"]):
                c["pos"] = rotate_int_90(c["pos"], axis, cw_quarters)
                new_stickers = {}
                for norm, st in c["stickers"].items():
                    new_norm = rotate_int_90(norm, axis, cw_quarters)
                    old_u, _ = CUBIE_BASIS[norm]
                    rot_u = rotate_int_90(old_u, axis, cw_quarters)
                    new_u, new_v = CUBIE_BASIS[new_norm]
                    d_u = vec_dot(rot_u, new_u)
                    d_v = vec_dot(rot_u, new_v)
                    if d_u == 1:
                        delta_rot = 0
                    elif d_v == -1:
                        delta_rot = 1
                    elif d_u == -1:
                        delta_rot = 2
                    else:
                        delta_rot = 3
                    st_copy = dict(st)
                    st_copy["rot_steps"] = (st["rot_steps"] + delta_rot) % 4
                    new_stickers[new_norm] = st_copy
                c["stickers"] = new_stickers
        self.version += 1

    def apply_tokens(self, tokens, frame_front="F", frame_top="U"):
        for b, m in tokens:
            axis, pred, cw_q, _ = self.move_spec(b, m, frame_front, frame_top)
            self.apply_move(axis, pred, cw_q)


def extract_cube_net_grids(cube_state):
    n = cube_state.n
    max_c = n - 1
    normal_to_face = {FACE_DEFS[f]["normal"]: f for f in FACE_ORDER}
    grids = {f: [[None] * n for _ in range(n)] for f in NET_FACE_GRID}
    for cubie in cube_state.cubies:
        ix, iy, iz = cubie["pos"]
        for norm, st in cubie["stickers"].items():
            fkey = normal_to_face.get(norm)
            if fkey not in grids:
                continue
            u_vec, v_vec = CUBIE_BASIS[norm]
            lu = ix * u_vec[0] + iy * u_vec[1] + iz * u_vec[2]
            lv = ix * v_vec[0] + iy * v_vec[1] + iz * v_vec[2]
            col = (lu + max_c) // 2
            row = (max_c - lv) // 2
            if 0 <= row < n and 0 <= col < n:
                grids[fkey][row][col] = st
    return grids


# ==============================================================================
# SECTION 3: FastCube3 — High-Speed Exact 3x3x3 Cubie Engine (Derived from NxN)
# ==============================================================================

# Canonical piece order:
# Centers: 0:U, 1:R, 2:F, 3:D, 4:L, 5:B
# Corners: 0:URF, 1:UFL, 2:ULB, 3:UBR, 4:DFR, 5:DLF, 6:DBL, 7:DRB (all CW normals)
# Edges:   0:UR, 1:UF, 2:UL, 3:UB, 4:DR, 5:DF, 6:DL, 7:DB, 8:FR, 9:FL, 10:BL, 11:BR

_N_U = (0, 1, 0)
_N_R = (1, 0, 0)
_N_F = (0, 0, 1)
_N_D = (0, -1, 0)
_N_L = (-1, 0, 0)
_N_B = (0, 0, -1)

CENTER_SPECS = [
    ("U", (0, 2, 0), _N_U),
    ("R", (2, 0, 0), _N_R),
    ("F", (0, 0, 2), _N_F),
    ("D", (0, -2, 0), _N_D),
    ("L", (-2, 0, 0), _N_L),
    ("B", (0, 0, -2), _N_B),
]

CORNER_SPECS = [
    ("URF", (2, 2, 2),   (_N_U, _N_R, _N_F), ("U", "R", "F")),
    ("UFL", (-2, 2, 2),  (_N_U, _N_F, _N_L), ("U", "F", "L")),
    ("ULB", (-2, 2, -2), (_N_U, _N_L, _N_B), ("U", "L", "B")),
    ("UBR", (2, 2, -2),  (_N_U, _N_B, _N_R), ("U", "B", "R")),
    ("DFR", (2, -2, 2),  (_N_D, _N_F, _N_R), ("D", "F", "R")),
    ("DLF", (-2, -2, 2), (_N_D, _N_L, _N_F), ("D", "L", "F")),
    ("DBL", (-2, -2, -2),(_N_D, _N_B, _N_L), ("D", "B", "L")),
    ("DRB", (2, -2, -2), (_N_D, _N_R, _N_B), ("D", "R", "B")),
]

EDGE_SPECS = [
    ("UR", (2, 2, 0),   (_N_U, _N_R), ("U", "R")),
    ("UF", (0, 2, 2),   (_N_U, _N_F), ("U", "F")),
    ("UL", (-2, 2, 0),  (_N_U, _N_L), ("U", "L")),
    ("UB", (0, 2, -2),  (_N_U, _N_B), ("U", "B")),
    ("DR", (2, -2, 0),  (_N_D, _N_R), ("D", "R")),
    ("DF", (0, -2, 2),  (_N_D, _N_F), ("D", "F")),
    ("DL", (-2, -2, 0), (_N_D, _N_L), ("D", "L")),
    ("DB", (0, -2, -2), (_N_D, _N_B), ("D", "B")),
    ("FR", (2, 0, 2),   (_N_F, _N_R), ("F", "R")),
    ("FL", (-2, 0, 2),  (_N_F, _N_L), ("F", "L")),
    ("BL", (-2, 0, -2), (_N_B, _N_L), ("B", "L")),
    ("BR", (2, 0, -2),  (_N_B, _N_R), ("B", "R")),
]

_CORNER_BY_COLORS = {frozenset(cols): (idx, cols[0]) for idx, (_n, _p, _ns, cols) in enumerate(CORNER_SPECS)}
_EDGE_BY_COLORS = {frozenset(cols): (idx, cols[0]) for idx, (_n, _p, _ns, cols) in enumerate(EDGE_SPECS)}
_CENTER_BY_COLOR = {f: idx for idx, (f, _p, _n) in enumerate(CENTER_SPECS)}

ALL_BASES = ["U", "R", "F", "D", "L", "B", "u", "r", "f", "d", "l", "b", "M", "E", "S", "x", "y", "z"]
ALL_MODS = ["", "'", "2"]


class FastCube3:
    """Immutable-friendly high-speed 3x3x3 cubie state: cp(8), co(8), ep(12), eo(12), ct(6)."""
    __slots__ = ("cp", "co", "ep", "eo", "ct")

    def __init__(self, cp=None, co=None, ep=None, eo=None, ct=None):
        self.cp = cp if cp is not None else (0, 1, 2, 3, 4, 5, 6, 7)
        self.co = co if co is not None else (0, 0, 0, 0, 0, 0, 0, 0)
        self.ep = ep if ep is not None else (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
        self.eo = eo if eo is not None else (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        self.ct = ct if ct is not None else (0, 1, 2, 3, 4, 5)

    def key(self):
        return (self.cp, self.co, self.ep, self.eo, self.ct)

    def __eq__(self, other):
        return isinstance(other, FastCube3) and self.key() == other.key()

    def __hash__(self):
        return hash(self.key())

    def is_solved(self):
        return (
            self.cp == (0, 1, 2, 3, 4, 5, 6, 7)
            and self.co == (0, 0, 0, 0, 0, 0, 0, 0)
            and self.ep == (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
            and self.eo == (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
            and self.ct == (0, 1, 2, 3, 4, 5)
        )

    def is_solved_any_orientation(self):
        c = self.normalize_centers()[0]
        return c.is_solved()

    def apply_move(self, tok):
        """Apply single move tuple (base, mod) -> new FastCube3."""
        mcp, mco, mep, meo, mct = MOVE_TABLES[tok]
        cp, co, ep, eo, ct = self.cp, self.co, self.ep, self.eo, self.ct
        return FastCube3(
            (cp[mcp[0]], cp[mcp[1]], cp[mcp[2]], cp[mcp[3]], cp[mcp[4]], cp[mcp[5]], cp[mcp[6]], cp[mcp[7]]),
            ((co[mcp[0]] + mco[0]) % 3, (co[mcp[1]] + mco[1]) % 3, (co[mcp[2]] + mco[2]) % 3, (co[mcp[3]] + mco[3]) % 3,
             (co[mcp[4]] + mco[4]) % 3, (co[mcp[5]] + mco[5]) % 3, (co[mcp[6]] + mco[6]) % 3, (co[mcp[7]] + mco[7]) % 3),
            (ep[mep[0]], ep[mep[1]], ep[mep[2]], ep[mep[3]], ep[mep[4]], ep[mep[5]],
             ep[mep[6]], ep[mep[7]], ep[mep[8]], ep[mep[9]], ep[mep[10]], ep[mep[11]]),
            (eo[mep[0]] ^ meo[0], eo[mep[1]] ^ meo[1], eo[mep[2]] ^ meo[2], eo[mep[3]] ^ meo[3],
             eo[mep[4]] ^ meo[4], eo[mep[5]] ^ meo[5], eo[mep[6]] ^ meo[6], eo[mep[7]] ^ meo[7],
             eo[mep[8]] ^ meo[8], eo[mep[9]] ^ meo[9], eo[mep[10]] ^ meo[10], eo[mep[11]] ^ meo[11]),
            (ct[mct[0]], ct[mct[1]], ct[mct[2]], ct[mct[3]], ct[mct[4]], ct[mct[5]]),
        )

    def apply_moves(self, tokens):
        c = self
        for tok in tokens:
            c = c.apply_move(tok)
        return c

    def normalize_centers(self):
        """Return (cube_with_identity_centers, rot_tokens_applied)."""
        if self.ct == (0, 1, 2, 3, 4, 5):
            return self, []
        rot_toks = CENTER_NORM_TABLE.get(self.ct, [])
        return self.apply_moves(rot_toks), list(rot_toks)

    def solved_piece_summary(self):
        c, _ = self.normalize_centers()
        sc = sum(1 for i in range(8) if c.cp[i] == i and c.co[i] == 0)
        se = sum(1 for i in range(12) if c.ep[i] == i and c.eo[i] == 0)
        return sc, se

    @classmethod
    def from_nxn(cls, nxn):
        pos_map = {c["pos"]: c["stickers"] for c in nxn.cubies}
        ct = tuple(_CENTER_BY_COLOR[pos_map[p][n]["orig_face"]] for _f, p, n in CENTER_SPECS)
        cp, co = [], []
        for _name, pos, norms, _cols in CORNER_SPECS:
            sts = pos_map[pos]
            face_colors = [sts[n]["orig_face"] for n in norms]
            piece_idx, prim_col = _CORNER_BY_COLORS[frozenset(face_colors)]
            cp.append(piece_idx)
            co.append(face_colors.index(prim_col))
        ep, eo = [], []
        for _name, pos, norms, _cols in EDGE_SPECS:
            sts = pos_map[pos]
            face_colors = [sts[n]["orig_face"] for n in norms]
            piece_idx, prim_col = _EDGE_BY_COLORS[frozenset(face_colors)]
            ep.append(piece_idx)
            eo.append(0 if face_colors[0] == prim_col else 1)
        return cls(tuple(cp), tuple(co), tuple(ep), tuple(eo), ct)


def _build_move_tables():
    """Derive exact FastCube3 transition tables directly from NxNCubeState(3) geometry."""
    tables = {}
    for b in ALL_BASES:
        for m in ALL_MODS:
            nxn = NxNCubeState(3)
            axis, pred, cw_q, _ = nxn.move_spec(b, m, "F", "U")
            nxn.apply_move(axis, pred, cw_q)
            fc = FastCube3.from_nxn(nxn)
            tables[(b, m)] = (fc.cp, fc.co, fc.ep, fc.eo, fc.ct)
    return tables


def _build_center_norm_table():
    """BFS over the 24 center orientations -> shortest whole-cube rotation sequence back to identity."""
    start = FastCube3()
    visited = {start.ct: []}
    q = deque([(start, [])])
    rot_moves = [(b, m) for b in ("x", "y", "z") for m in ("", "'", "2")]
    while q:
        cur, path = q.popleft()
        for tok in rot_moves:
            nxt = cur.apply_move(tok)
            if nxt.ct not in visited:
                visited[nxt.ct] = path + [tok]
                q.append((nxt, path + [tok]))
    # Invert each path so CENTER_NORM_TABLE[ct] brings `ct` back to (0,1,2,3,4,5)
    norm_tbl = {}
    for ct_state, path in visited.items():
        norm_tbl[ct_state] = invert_moves(path)
    return norm_tbl


MOVE_TABLES = _build_move_tables()
CENTER_NORM_TABLE = _build_center_norm_table()
SOLVED_CUBE = FastCube3()

FACE_MOVES_18 = [(b, m) for b in ("U", "R", "F", "D", "L", "B") for m in ("", "'", "2")]
AUF_SEQS = [[], [("U", "")], [("U", "'")], [("U", "2")]]
Y_ROT_SEQS = [[], [("y", "")], [("y", "'")], [("y", "2")]]



# ==============================================================================
# SECTION 4: Fast Pattern Databases & Stage Sub-Solvers (Pure Python, 3x3x3)
# ==============================================================================

_PDB_CACHE = {}


def _get_2edge_pdb(e1, e2):
    """Exact distance PDB for solving 2 edges (e1, e2) under FACE_MOVES_18 (528 states, <2ms)."""
    key = ("2edge", e1, e2)
    if key in _PDB_CACHE:
        return _PDB_CACHE[key]
    # State = (pos_of_e1, ori_of_e1, pos_of_e2, ori_of_e2)
    # Precompute inverse transition per move: where does a piece at slot s move?
    fwd = []
    for tok in FACE_MOVES_18:
        _mcp, _mco, mep, meo, _mct = MOVE_TABLES[tok]
        # mep[new_slot] = old_slot  =>  old_slot moves to new_slot with flip meo[new_slot]
        f_pos = [0] * 12
        f_ori = [0] * 12
        for ns in range(12):
            os_ = mep[ns]
            f_pos[os_] = ns
            f_ori[os_] = meo[ns]
        fwd.append((f_pos, f_ori))

    start = (e1, 0, e2, 0)
    dist = {start: 0}
    q = deque([start])
    while q:
        p1, o1, p2, o2 = q.popleft()
        d = dist[(p1, o1, p2, o2)] + 1
        for f_pos, f_ori in fwd:
            ns = (f_pos[p1], o1 ^ f_ori[p1], f_pos[p2], o2 ^ f_ori[p2])
            if ns not in dist:
                dist[ns] = d
                q.append(ns)
    _PDB_CACHE[key] = dist
    return dist


def _get_eo_pdb():
    """Exact distance PDB for orienting all 12 edges under FACE_MOVES_18 (2048 states, ~4ms)."""
    if "eo" in _PDB_CACHE:
        return _PDB_CACHE["eo"]
    # Encode eo tuple of 12 bits as integer
    move_fn = []
    for tok in FACE_MOVES_18:
        _mcp, _mco, mep, meo, _mct = MOVE_TABLES[tok]
        move_fn.append((mep, meo))

    dist = {0: 0}
    q = deque([0])
    while q:
        mask = q.popleft()
        d = dist[mask] + 1
        for mep, meo in move_fn:
            nmask = 0
            for i in range(12):
                bit = ((mask >> mep[i]) & 1) ^ meo[i]
                if bit:
                    nmask |= (1 << i)
            if nmask not in dist:
                dist[nmask] = d
                q.append(nmask)
    _PDB_CACHE["eo"] = dist
    return dist


def _eo_mask(cube):
    eo = cube.eo
    m = 0
    for i in range(12):
        if eo[i]:
            m |= (1 << i)
    return m


def _find_edge_pos_ori(cube, piece_idx):
    ep = cube.ep
    for i in range(12):
        if ep[i] == piece_idx:
            return i, cube.eo[i]
    return piece_idx, 0


def _find_corner_pos_ori(cube, piece_idx):
    cp = cube.cp
    for i in range(8):
        if cp[i] == piece_idx:
            return i, cube.co[i]
    return piece_idx, 0


def _get_corner_edge_pdb(c_idx, e_idx):
    """Exact distance PDB for solving 1 corner + 1 edge under FACE_MOVES_18 (576 states, ~2ms)."""
    key = ("ce", c_idx, e_idx)
    if key in _PDB_CACHE:
        return _PDB_CACHE[key]
    fwd = []
    for tok in FACE_MOVES_18:
        mcp, mco, mep, meo, _mct = MOVE_TABLES[tok]
        fc_pos, fc_ori = [0] * 8, [0] * 8
        for ns in range(8):
            os_ = mcp[ns]
            fc_pos[os_] = ns
            fc_ori[os_] = mco[ns]
        fe_pos, fe_ori = [0] * 12, [0] * 12
        for ns in range(12):
            os_ = mep[ns]
            fe_pos[os_] = ns
            fe_ori[os_] = meo[ns]
        fwd.append((fc_pos, fc_ori, fe_pos, fe_ori))

    start = (c_idx, 0, e_idx, 0)
    dist = {start: 0}
    q = deque([start])
    while q:
        cp1, co1, ep1, eo1 = q.popleft()
        d = dist[(cp1, co1, ep1, eo1)] + 1
        for fc_pos, fc_ori, fe_pos, fe_ori in fwd:
            ns = (fc_pos[cp1], (co1 + fc_ori[cp1]) % 3, fe_pos[ep1], eo1 ^ fe_ori[ep1])
            if ns not in dist:
                dist[ns] = d
                q.append(ns)
    _PDB_CACHE[key] = dist
    return dist


def _ida_star_face18(start_cube, goal_fn, heuristic_fn, max_depth=10, allowed_moves=None):
    """Fast IDA* search over allowed_moves (default FACE_MOVES_18) with opposite-face pruning."""
    moves = allowed_moves if allowed_moves is not None else FACE_MOVES_18
    if goal_fn(start_cube):
        return []
    path = []

    def dfs(cube, depth, bound, last_face, last_axis):
        h = heuristic_fn(cube)
        if depth + h > bound:
            return False
        if h == 0 and goal_fn(cube):
            return True
        if depth == bound:
            return False
        for tok in moves:
            b = tok[0]
            if b == last_face:
                continue
            ax = _FACE_AXIS.get(b, -1)
            # Canonical ordering of commuting opposite faces (R before L, U before D, F before B)
            if ax == last_axis and b in ("L", "D", "B"):
                continue
            nxt = cube.apply_move(tok)
            path.append(tok)
            if dfs(nxt, depth + 1, bound, b, ax):
                return True
            path.pop()
        return False

    h0 = heuristic_fn(start_cube)
    for bound in range(max(1, h0), max_depth + 1):
        if dfs(start_cube, 0, bound, None, -2):
            return list(path)
    return None


def _solve_cross_search(cube):
    """Optimal 3x3x3 D-Cross solver (DR=4, DF=5, DL=6, DB=7) using 2-edge PDBs + IDA*."""
    c, norm_rot = cube.normalize_centers()
    pdb_rf = _get_2edge_pdb(4, 5)
    pdb_lb = _get_2edge_pdb(6, 7)
    pdb_rl = _get_2edge_pdb(4, 6)
    pdb_fb = _get_2edge_pdb(5, 7)

    def goal(st):
        return (
            st.ep[4] == 4 and st.eo[4] == 0
            and st.ep[5] == 5 and st.eo[5] == 0
            and st.ep[6] == 6 and st.eo[6] == 0
            and st.ep[7] == 7 and st.eo[7] == 0
        )

    def heur(st):
        p4, o4 = _find_edge_pos_ori(st, 4)
        p5, o5 = _find_edge_pos_ori(st, 5)
        p6, o6 = _find_edge_pos_ori(st, 6)
        p7, o7 = _find_edge_pos_ori(st, 7)
        return max(
            pdb_rf[(p4, o4, p5, o5)],
            pdb_lb[(p6, o6, p7, o7)],
            pdb_rl[(p4, o4, p6, o6)],
            pdb_fb[(p5, o5, p7, o7)],
        )

    sol = _ida_star_face18(c, goal, heur, max_depth=9)
    return (norm_rot + sol) if sol is not None else None


def _get_fr_f2l_table():
    """Precompute complete solver table for FR F2L slot (DFR=4, FR=8) preserving Cross & other 3 slots."""
    if "fr_f2l" in _PDB_CACHE:
        return _PDB_CACHE["fr_f2l"]

    # Macro generators that 100% preserve Cross + FL + BL + BR while exploring ALL (DFR, FR) states in U+FR
    gen_strs = [
        "U", "U'", "U2",
        "R U R'", "R U' R'", "R U2 R'",
        "F' U' F", "F' U F", "F' U2 F",
        "R' F R F'", "F R' F' R",
    ]
    gens = []
    for s in gen_strs:
        toks, _ = parse_moves(s)
        inv = invert_moves(toks)
        gens.append((toks, inv))

    def pair_key(st):
        cpos, cori = _find_corner_pos_ori(st, 4)
        epos, eori = _find_edge_pos_ori(st, 8)
        return (cpos, cori, epos, eori)

    # BFS backwards from solved using inverse generators -> table maps state -> forward solving moves!
    start = SOLVED_CUBE
    k0 = pair_key(start)
    table = {k0: []}
    q = deque([(start, [])])
    while q:
        cur, sol_moves = q.popleft()
        if len(sol_moves) > 13:
            continue
        for fwd_toks, inv_toks in gens:
            prev = cur.apply_moves(inv_toks)
            pk = pair_key(prev)
            if pk not in table:
                new_sol = simplify_moves(fwd_toks + sol_moves)
                table[pk] = new_sol
                q.append((prev, new_sol))

    _PDB_CACHE["fr_f2l"] = table
    return table


_ZZ_F2L_SLOT_GENS = {
    "FR": (4, 8,  ["U", "U'", "U2", "R U R'", "R U' R'", "R U2 R'"]),
    "BR": (7, 11, ["U", "U'", "U2", "R' U' R", "R' U R", "R' U2 R"]),
    "BL": (6, 10, ["U", "U'", "U2", "L U L'", "L U' L'", "L U2 L'"]),
    "FL": (5, 9,  ["U", "U'", "U2", "L' U' L", "L' U L", "L' U2 L"]),
}


def _get_zz_slot_f2l_table(slot_name):
    """Precompute pure <R, U> or <L, U> F2L table for a specific slot preserving EO, Cross & other 3 slots."""
    cache_key = f"zz_f2l_{slot_name}"
    if cache_key in _PDB_CACHE:
        return _PDB_CACHE[cache_key]

    ci, ei, gen_strs = _ZZ_F2L_SLOT_GENS[slot_name]
    gens = [(parse_moves(s)[0], invert_moves(parse_moves(s)[0])) for s in gen_strs]

    def pair_key(st):
        cpos, cori = _find_corner_pos_ori(st, ci)
        epos, eori = _find_edge_pos_ori(st, ei)
        return (cpos, cori, epos, eori)

    start = SOLVED_CUBE
    table = {pair_key(start): []}
    q = deque([(start, [])])
    while q:
        cur, sol_moves = q.popleft()
        if len(sol_moves) > 16:
            continue
        for fwd_toks, inv_toks in gens:
            prev = cur.apply_moves(inv_toks)
            pk = pair_key(prev)
            if pk not in table:
                new_sol = simplify_moves(fwd_toks + sol_moves)
                table[pk] = new_sol
                q.append((prev, new_sol))

    _PDB_CACHE[cache_key] = table
    return table


# 4 F2L slots: (slot_name, corner_idx, edge_idx, y_quarters_to_FR, extract_alg)
# Rotating the cube by y^y_q brings that slot to FR! (y CW moves R->F, F->L, L->B, B->R)
# So: FR->y0, BR->y1 (BR moves to FR under y), BL->y2, FL->y3 (y')
F2L_SLOTS = [
    ("FR", 4, 8,  0, "R U R'"),
    ("BR", 7, 11, 1, "R' U' R"),
    ("BL", 6, 10, 2, "L U L'"),
    ("FL", 5, 9,  3, "L' U' L"),
]


def _compose_cubes(a, b):
    """Exact group composition a * b (apply state b's permutation/orientation after state a)."""
    return FastCube3(
        tuple(a.cp[b.cp[i]] for i in range(8)),
        tuple((a.co[b.cp[i]] + b.co[i]) % 3 for i in range(8)),
        tuple(a.ep[b.ep[i]] for i in range(12)),
        tuple(a.eo[b.ep[i]] ^ b.eo[i] for i in range(12)),
        tuple(a.ct[b.ct[i]] for i in range(6)),
    )


_Y_STATES = [SOLVED_CUBE.apply_moves([("y", "")] * q) for q in range(4)]


def _Y_CONJ_CUBE(cube, q):
    """Return exact y-conjugate y^(-q) * cube * y^q (brings slot q to FR while preserving solved & EO math)."""
    q = q % 4
    if q == 0:
        return cube
    return _compose_cubes(_compose_cubes(_Y_STATES[(4 - q) % 4], cube), _Y_STATES[q])


def _solve_f2l_search(cube, zz_rul_only=False, user_algs=None, strict_user=False):
    """Solve all 4 F2L pairs greedily (optionally trying user_algs first per slot)."""
    c, norm_rot = cube.normalize_centers()
    fr_table = None if zz_rul_only else _get_fr_f2l_table()
    all_moves = list(norm_rot)
    sub_steps = []

    # Prepare user F2L alg table in FR slot if user_algs supplied
    user_fr_algs = []
    if user_algs:
        for aname, astr in user_algs:
            toks, _ = parse_moves(astr)
            if toks:
                user_fr_algs.append((aname, toks))

    def _slot_solved(st, ci, ei):
        return st.cp[ci] == ci and st.co[ci] == 0 and st.ep[ei] == ei and st.eo[ei] == 0

    def _cross_intact(st):
        return all(st.ep[i] == i and st.eo[i] == 0 for i in (4, 5, 6, 7))

    def _preserved(st, solved_slots):
        if not _cross_intact(st):
            return False
        if zz_rul_only and any(st.eo):
            return False
        return all(_slot_solved(st, ci, ei) for _sn, ci, ei, _yq, _ex in solved_slots)

    def _lookup_slot_moves(st, slot):
        sname, ci, ei, yq, _ext = slot
        if zz_rul_only:
            tbl = _get_zz_slot_f2l_table(sname)
            pk = (*_find_corner_pos_ori(st, ci), *_find_edge_pos_ori(st, ei))
            return tbl.get(pk)
        conj = _Y_CONJ_CUBE(st, yq)
        pk = (*_find_corner_pos_ori(conj, 4), *_find_edge_pos_ori(conj, 8))
        fr_moves = fr_table.get(pk)
        if fr_moves is None:
            return None
        return simplify_moves(rotate_moves_y(fr_moves, (4 - yq) % 4))

    solved_slots = [s for s in F2L_SLOTS if _slot_solved(c, s[1], s[2])]
    unsolved_slots = [s for s in F2L_SLOTS if not _slot_solved(c, s[1], s[2])]

    while unsolved_slots:
        best_choice = None  # (len_moves, slot_tuple, moves, label)
        for slot in unsolved_slots:
            sname, ci, ei, yq, _ext = slot
            # 1. Try user-defined F2L algs conjugated to this slot + pre-AUF
            if user_fr_algs:
                for aname, base_toks in user_fr_algs:
                    slot_toks = base_toks if zz_rul_only else rotate_moves_y(base_toks, (4 - yq) % 4)
                    for auf in AUF_SEQS:
                        cand_moves = simplify_moves(auf + slot_toks)
                        nxt, nrot = c.apply_moves(cand_moves).normalize_centers()
                        if _slot_solved(nxt, ci, ei) and _preserved(nxt, solved_slots):
                            full_m = simplify_moves(cand_moves + nrot)
                            if best_choice is None or len(full_m) < best_choice[0]:
                                best_choice = (len(full_m), slot, full_m, f"{sname}: {aname}")

            if strict_user:
                continue

            # 2. Check direct table match when both pieces are in U-layer or target slot
            direct_moves = _lookup_slot_moves(c, slot)
            if direct_moves is not None:
                nxt = c.apply_moves(direct_moves)
                if _slot_solved(nxt, ci, ei) and _preserved(nxt, solved_slots):
                    if best_choice is None or len(direct_moves) < best_choice[0]:
                        best_choice = (len(direct_moves), slot, direct_moves, f"F2L {sname}")
            else:
                # Extract trapped piece(s) from other unsolved slot(s), then solve from table
                extract_seq = []
                tmp = c
                ok_extract = True
                for _attempt in range(2):
                    if _lookup_slot_moves(tmp, slot) is not None:
                        break
                    # Find which unsolved slot holds ci or ei
                    real_cp, _ = _find_corner_pos_ori(tmp, ci)
                    real_ep, _ = _find_edge_pos_ori(tmp, ei)
                    extracted = False
                    for os_name, oci, oei, _oyq, oext in unsolved_slots:
                        if os_name == sname:
                            continue
                        if real_cp == oci or real_ep == oei:
                            ext_toks = parse_moves(oext)[0]
                            # Pick an AUF before extraction if needed so we don't drop the other piece into that slot
                            best_ext = None
                            for pre_u in AUF_SEQS:
                                cand_t = tmp.apply_moves(pre_u + ext_toks)
                                rc2, _ = _find_corner_pos_ori(cand_t, ci)
                                re2, _ = _find_edge_pos_ori(cand_t, ei)
                                if rc2 != oci and re2 != oei:
                                    best_ext = pre_u + ext_toks
                                    break
                            if best_ext is None:
                                best_ext = ext_toks
                            extract_seq.extend(best_ext)
                            tmp = tmp.apply_moves(best_ext)
                            extracted = True
                            break
                    if not extracted:
                        ok_extract = False
                        break
                if ok_extract:
                    after_moves = _lookup_slot_moves(tmp, slot)
                    if after_moves is not None:
                        real_moves = simplify_moves(extract_seq + after_moves)
                        nxt = c.apply_moves(real_moves)
                        if _slot_solved(nxt, ci, ei) and _preserved(nxt, solved_slots):
                            if best_choice is None or len(real_moves) < best_choice[0]:
                                best_choice = (len(real_moves), slot, real_moves, f"F2L {sname}")

        if best_choice is None:
            return all_moves, sub_steps, False

        _len, chosen_slot, chosen_moves, chosen_lbl = best_choice
        c = c.apply_moves(chosen_moves)
        all_moves.extend(chosen_moves)
        sub_steps.append((chosen_lbl, chosen_moves))
        solved_slots.append(chosen_slot)
        unsolved_slots.remove(chosen_slot)

    return simplify_moves(all_moves), sub_steps, True


def _solve_fl_corners_search(cube, user_algs=None, strict_user=False):
    """Beginner Layer-by-Layer: solve D-corners 4, 5, 6, 7 preserving Cross."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []
    # Standard FR-corner insert macros (preserving Cross + other D-corners)
    builtin_c_algs = [
        ("Insert Right", "R U R'"),
        ("Insert Front", "U R U' R'"),
        ("Insert U-Sticker", "R U2 R' U' R U R'"),
        ("Twist CW", "R U R' U' R U R'"),
        ("Twist CCW", "R U' R' U R U' R'"),
    ]
    pool = []
    if user_algs:
        for n, a in user_algs:
            t, _ = parse_moves(a)
            if t:
                pool.append((n, t, True))
    if not strict_user:
        for n, a in builtin_c_algs:
            pool.append((n, parse_moves(a)[0], False))

    def _cross_ok(st):
        return all(st.ep[i] == i and st.eo[i] == 0 for i in (4, 5, 6, 7))

    def _c_ok(st, ci):
        return st.cp[ci] == ci and st.co[ci] == 0

    solved = [s for s in F2L_SLOTS if _c_ok(c, s[1])]
    unsolved = [s for s in F2L_SLOTS if not _c_ok(c, s[1])]

    while unsolved:
        best = None
        for slot in unsolved:
            sname, ci, _ei, yq, _ext = slot
            # If corner is trapped in another unsolved D-corner slot, extract it first (when search allowed)
            real_cp, _ = _find_corner_pos_ori(c, ci)
            prefixes = [[]]
            if not strict_user and real_cp in (4, 5, 6, 7) and real_cp != ci:
                for os_s in unsolved:
                    if os_s[1] == real_cp:
                        prefixes = [parse_moves(os_s[4])[0]]
                        break

            for pref in prefixes:
                base_c = c.apply_moves(pref)
                for aname, atoks, is_user in pool:
                    stoks = rotate_moves_y(atoks, (4 - yq) % 4)
                    for auf in AUF_SEQS:
                        cand = simplify_moves(pref + auf + stoks)
                        nxt, nrot = base_c.apply_moves(auf + stoks).normalize_centers()
                        if _c_ok(nxt, ci) and _cross_ok(nxt) and all(_c_ok(nxt, s[1]) for s in solved):
                            fm = simplify_moves(cand + nrot)
                            # Prefer user algs first, then shorter length
                            score = (0 if is_user else 1, len(fm))
                            if best is None or score < best[0]:
                                best = (score, slot, fm, f"Corner {sname}: {aname}")
        if best is None:
            return simplify_moves(all_moves), sub_steps, False
        _sc, slot, fm, lbl = best
        c = c.apply_moves(fm)
        all_moves.extend(fm)
        sub_steps.append((lbl, fm))
        solved.append(slot)
        unsolved.remove(slot)

    return simplify_moves(all_moves), sub_steps, True


def _solve_ml_edges_search(cube, user_algs=None, strict_user=False):
    """Layer-by-Layer: solve E-slice edges 8, 9, 10, 11 preserving full First Layer.
    Automatically detects which E-slice slot (FR=8, FL=9, BL=10, BR=11) each user alg targets,
    so both modern FR-slot and Don Taylor (1980) FL-slot algorithm sets work natively!"""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    builtin_e_algs = [
        ("Insert Right", "U R U' R' U' F' U F"),
        ("Insert Left", "U' L' U L U F U' F'"),
    ]
    pool = []
    if user_algs:
        for n, a in user_algs:
            t, _ = parse_moves(a)
            if t:
                pool.append((n, t, True))
    if not strict_user:
        for n, a in builtin_e_algs:
            pool.append((n, parse_moves(a)[0], False))

    def _fl_ok(st):
        return (
            all(st.ep[i] == i and st.eo[i] == 0 for i in (4, 5, 6, 7))
            and all(st.cp[i] == i and st.co[i] == 0 for i in (4, 5, 6, 7))
        )

    def _e_ok(st, ei):
        return st.ep[ei] == ei and st.eo[ei] == 0

    # Auto-detect extraction algs for every E-slice slot (8, 9, 10, 11) using user algs first!
    slot_extractors = {8: [], 9: [], 10: [], 11: []}
    for aname, atoks, is_user in pool:
        for q_rot in range(4):
            rtoks = rotate_moves_y(atoks, q_rot)
            eff, _ = SOLVED_CUBE.apply_moves(rtoks).normalize_centers()
            if not _fl_ok(eff):
                continue
            changed_e = [ei for ei in (8, 9, 10, 11) if eff.ep[ei] != ei or eff.eo[ei] != 0]
            if len(changed_e) == 1:
                tgt = changed_e[0]
                slot_extractors[tgt].append((0 if is_user else 1, len(rtoks), rtoks, aname))
    for tgt in slot_extractors:
        slot_extractors[tgt].sort(key=lambda x: (x[0], x[1]))

    solved = [s for s in F2L_SLOTS if _e_ok(c, s[2])]
    unsolved = [s for s in F2L_SLOTS if not _e_ok(c, s[2])]

    while unsolved:
        best = None
        for slot in unsolved:
            sname, _ci, ei, _yq, _ext = slot
            real_ep, _ = _find_edge_pos_ori(c, ei)
            prefixes = [[]]
            if real_ep in (8, 9, 10, 11):
                cands = slot_extractors.get(real_ep, [])
                if cands:
                    prefixes = [cands[0][2]]

            for pref in prefixes:
                base_c = c.apply_moves(pref)
                for aname, atoks, is_user in pool:
                    for q_rot in range(4):
                        stoks = rotate_moves_y(atoks, q_rot)
                        for auf in AUF_SEQS:
                            nxt, nrot = base_c.apply_moves(auf + stoks).normalize_centers()
                            if _e_ok(nxt, ei) and _fl_ok(nxt) and all(_e_ok(nxt, s[2]) for s in solved):
                                fm = simplify_moves(pref + auf + stoks + nrot)
                                score = (0 if is_user else 1, len(fm))
                                if best is None or score < best[0]:
                                    best = (score, slot, fm, f"Edge {sname}: {aname}")
        if best is None:
            return simplify_moves(all_moves), sub_steps, False
        _sc, slot, fm, lbl = best
        c = c.apply_moves(fm)
        all_moves.extend(fm)
        sub_steps.append((lbl, fm))
        solved.append(slot)
        unsolved.remove(slot)

    return simplify_moves(all_moves), sub_steps, True


def _solve_roux_fb_search(cube):
    """Roux First Block (1x2x3 on L): DL(6), BL(10), FL(9), DBL(6), DLF(5)."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)

    # Step 1a: Solve 1x2x2 square on L-back: DL(6), BL(10), DBL(6) using IDA*
    pdb_edges = _get_2edge_pdb(6, 10)
    pdb_ce = _get_corner_edge_pdb(6, 10)
    pdb_cd = _get_corner_edge_pdb(6, 6)

    def goal_sq(st):
        return (
            st.ep[6] == 6 and st.eo[6] == 0
            and st.ep[10] == 10 and st.eo[10] == 0
            and st.cp[6] == 6 and st.co[6] == 0
        )

    def heur_sq(st):
        p6, o6 = _find_edge_pos_ori(st, 6)
        p10, o10 = _find_edge_pos_ori(st, 10)
        cp6, co6 = _find_corner_pos_ori(st, 6)
        return max(
            pdb_edges[(p6, o6, p10, o10)],
            pdb_ce[(cp6, co6, p10, o10)],
            pdb_cd[(cp6, co6, p6, o6)],
        )

    sq_sol = _ida_star_face18(c, goal_sq, heur_sq, max_depth=9)
    if sq_sol is None:
        return None
    c = c.apply_moves(sq_sol)
    all_moves.extend(sq_sol)

    # Step 1b: Solve front-left pair FL(9) + DLF(5) preserving (DL, BL, DBL)
    def goal_fb(st):
        return (
            goal_sq(st)
            and st.ep[9] == 9 and st.eo[9] == 0
            and st.cp[5] == 5 and st.co[5] == 0
        )

    if goal_fb(c):
        return simplify_moves(all_moves)

    # <U, R, F> NEVER breaks (DL, BL, DBL)! If FL(9) is trapped at DB(7), pull it out with D2/M2/B' first.
    # Actually <U, R, F, M, r> also preserves L-side except M/r shifts centers; even simpler:
    # Check if FL is at DB(7) (the only edge unreachable by <U, R, F>):
    ep9, _ = _find_edge_pos_ori(c, 9)
    if ep9 == 7:
        # Pull DB out to UB without touching DL/BL/DBL: D' R D? Wait D touches DL!
        # Use r2 U r2 (M2 U M2) -> moves DB to UB and keeps centers solved!
        pull = parse_moves("M2 U M2")[0]
        c = c.apply_moves(pull)
        all_moves.extend(pull)

    urf_moves = [(b, m) for b in ("U", "R", "F") for m in ("", "'", "2")]
    # Build tiny exact PDB for (DLF=5, FL=9) under <U, R, F>
    if "fb_pair_urf" not in _PDB_CACHE:
        fwd = []
        for tok in urf_moves:
            mcp, mco, mep, meo, _ = MOVE_TABLES[tok]
            fc_p, fc_o = [0] * 8, [0] * 8
            for ns in range(8):
                fc_p[mcp[ns]] = ns
                fc_o[mcp[ns]] = mco[ns]
            fe_p, fe_o = [0] * 12, [0] * 12
            for ns in range(12):
                fe_p[mep[ns]] = ns
                fe_o[mep[ns]] = meo[ns]
            fwd.append((fc_p, fc_o, fe_p, fe_o))
        dist = {(5, 0, 9, 0): 0}
        q = deque([(5, 0, 9, 0)])
        while q:
            st = q.popleft()
            d = dist[st] + 1
            for fc_p, fc_o, fe_p, fe_o in fwd:
                ns = (fc_p[st[0]], (st[1] + fc_o[st[0]]) % 3, fe_p[st[2]], st[3] ^ fe_o[st[2]])
                if ns not in dist:
                    dist[ns] = d
                    q.append(ns)
        _PDB_CACHE["fb_pair_urf"] = dist
    pdb_pair = _PDB_CACHE["fb_pair_urf"]

    def heur_pair(st):
        cp5, co5 = _find_corner_pos_ori(st, 5)
        ep9_, eo9_ = _find_edge_pos_ori(st, 9)
        return pdb_pair.get((cp5, co5, ep9_, eo9_), 10)

    pair_sol = _ida_star_face18(c, goal_fb, heur_pair, max_depth=10, allowed_moves=urf_moves)
    if pair_sol is None:
        return None
    all_moves.extend(pair_sol)
    return simplify_moves(all_moves)


def _get_roux_sb_pair_table():
    """Precompute <R, U, r, M> macro table for solving Roux SB front pair (DFR=4, FR=8) preserving FB+DR+BR+DRB."""
    if "roux_sb_fr" in _PDB_CACHE:
        return _PDB_CACHE["roux_sb_fr"]

    gen_strs = [
        "U", "U'", "U2",
        "R U R'", "R U' R'", "R U2 R'",
        "r U r'", "r U' r'", "r U2 r'",
        "M' U M", "M' U' M", "M' U2 M",
        "M U M'", "M U' M'",
        "R' F R F'",  # fallback? No, F touches FL! Don't use F in Roux SB!
    ][:-1]
    gens = [(parse_moves(s)[0], invert_moves(parse_moves(s)[0])) for s in gen_strs]

    def pkey(st):
        return (*_find_corner_pos_ori(st, 4), *_find_edge_pos_ori(st, 8))

    table = {pkey(SOLVED_CUBE): []}
    q = deque([(SOLVED_CUBE, [])])
    while q:
        cur, sol = q.popleft()
        if len(sol) > 14:
            continue
        for fwd, inv in gens:
            prev = cur.apply_moves(inv)
            pk = pkey(prev)
            if pk not in table:
                nsol = simplify_moves(fwd + sol)
                table[pk] = nsol
                q.append((prev, nsol))
    _PDB_CACHE["roux_sb_fr"] = table
    return table


def _get_roux_sb_br_table():
    """Precompute <R, U, r, M> macro table for solving Roux SB back pair (DRB=7, BR=11) preserving FB+DR."""
    if "roux_sb_br" in _PDB_CACHE:
        return _PDB_CACHE["roux_sb_br"]

    gen_strs = [
        "U", "U'", "U2",
        "R' U R", "R' U' R", "R' U2 R",
        "r' U r", "r' U' r", "r' U2 r",
        "M' U M", "M' U' M", "M' U2 M",
        "M U M'", "M U' M'",
        "R U R'", "R U' R'",  # can temporarily touch FR since FR isn't solved yet!
    ]
    gens = [(parse_moves(s)[0], invert_moves(parse_moves(s)[0])) for s in gen_strs]

    def pkey(st):
        return (*_find_corner_pos_ori(st, 7), *_find_edge_pos_ori(st, 11))

    table = {pkey(SOLVED_CUBE): []}
    q = deque([(SOLVED_CUBE, [])])
    while q:
        cur, sol = q.popleft()
        if len(sol) > 14:
            continue
        for fwd, inv in gens:
            prev = cur.apply_moves(inv)
            pk = pkey(prev)
            if pk not in table:
                nsol = simplify_moves(fwd + sol)
                table[pk] = nsol
                q.append((prev, nsol))
    _PDB_CACHE["roux_sb_br"] = table
    return table


def _solve_roux_sb_search(cube):
    """Roux Second Block (1x2x3 on R: DR=4, BR=11, DRB=7, FR=8, DFR=4) strictly in <R, U, r, M>."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    rrum_moves = [(b, m) for b in ("R", "U", "r", "M") for m in ("", "'", "2")]

    # Step 2a: Place DR(4) + restore centers in <R, U, r, M> via BFS (<= 6 moves, tiny state space!)
    def dr_key(st):
        return (*_find_edge_pos_ori(st, 4), st.ct)

    if not (c.ep[4] == 4 and c.eo[4] == 0 and c.ct == (0, 1, 2, 3, 4, 5)):
        q = deque([(c, [])])
        seen = {dr_key(c)}
        dr_sol = None
        while q:
            cur, path = q.popleft()
            if cur.ep[4] == 4 and cur.eo[4] == 0 and cur.ct == (0, 1, 2, 3, 4, 5):
                dr_sol = path
                break
            if len(path) >= 6:
                continue
            last_b = path[-1][0] if path else None
            for tok in rrum_moves:
                if tok[0] == last_b:
                    continue
                nxt = cur.apply_move(tok)
                dk = dr_key(nxt)
                if dk not in seen:
                    seen.add(dk)
                    q.append((nxt, path + [tok]))
        if dr_sol is None:
            return None
        c = c.apply_moves(dr_sol)
        all_moves.extend(dr_sol)

    # Step 2b: Solve back-right pair (DRB=7, BR=11) using precomputed <R, U, r, M> table
    br_tbl = _get_roux_sb_br_table()
    pk_br = (*_find_corner_pos_ori(c, 7), *_find_edge_pos_ori(c, 11))
    if pk_br not in br_tbl:
        # Might have DRB or BR in FR slot; extract FR once with R U R'
        ext = parse_moves("R U R'")[0]
        c = c.apply_moves(ext)
        all_moves.extend(ext)
        pk_br = (*_find_corner_pos_ori(c, 7), *_find_edge_pos_ori(c, 11))
    if pk_br not in br_tbl:
        return None
    br_sol = br_tbl[pk_br]
    c = c.apply_moves(br_sol)
    all_moves.extend(br_sol)

    # Step 2c: Solve front-right pair (DFR=4, FR=8) using precomputed <R, U, r, M> table
    fr_tbl = _get_roux_sb_pair_table()
    pk_fr = (*_find_corner_pos_ori(c, 4), *_find_edge_pos_ori(c, 8))
    if pk_fr not in fr_tbl:
        return None
    fr_sol = fr_tbl[pk_fr]
    c = c.apply_moves(fr_sol)
    all_moves.extend(fr_sol)

    return simplify_moves(all_moves)


def _solve_zz_eoline_search(cube):
    """ZZ EOLine: orient all 12 edges (eo==0) and place DF(5) + DB(7)."""
    c, norm_rot = cube.normalize_centers()
    eo_pdb = _get_eo_pdb()
    line_pdb = _get_2edge_pdb(5, 7)

    def goal(st):
        return (
            not any(st.eo)
            and st.ep[5] == 5 and st.eo[5] == 0
            and st.ep[7] == 7 and st.eo[7] == 0
        )

    def heur(st):
        p5, o5 = _find_edge_pos_ori(st, 5)
        p7, o7 = _find_edge_pos_ori(st, 7)
        return max(eo_pdb[_eo_mask(st)], line_pdb[(p5, o5, p7, o7)])

    sol = _ida_star_face18(c, goal, heur, max_depth=10)
    return simplify_moves(norm_rot + sol) if sol is not None else None


def _solve_zz_eocross_search(cube):
    """ZZ EOCross: EOLine first, then place DL(6) and DR(4) in <R, U, L, D> (preserving EO)."""
    c, norm_rot = cube.normalize_centers()
    eoline = _solve_zz_eoline_search(c)
    if eoline is None:
        return None
    c = c.apply_moves(eoline)
    all_moves = list(norm_rot) + list(eoline)

    if c.ep[4] == 4 and c.ep[6] == 6:
        return simplify_moves(all_moves)

    ruld_moves = [(b, m) for b in ("R", "U", "L", "D") for m in ("", "'", "2")]
    pdb_dlr = _get_2edge_pdb(4, 6)
    pdb_dfb = _get_2edge_pdb(5, 7)

    def goal(st):
        return st.ep[4] == 4 and st.ep[5] == 5 and st.ep[6] == 6 and st.ep[7] == 7

    def heur(st):
        p4, o4 = _find_edge_pos_ori(st, 4)
        p5, o5 = _find_edge_pos_ori(st, 5)
        p6, o6 = _find_edge_pos_ori(st, 6)
        p7, o7 = _find_edge_pos_ori(st, 7)
        return max(pdb_dlr[(p4, o4, p6, o6)], pdb_dfb[(p5, o5, p7, o7)])

    extra = _ida_star_face18(c, goal, heur, max_depth=8, allowed_moves=ruld_moves)
    if extra is None:
        return None
    all_moves.extend(extra)
    return simplify_moves(all_moves)


def _solve_zz_f2l_search(cube, user_algs=None, strict_user=False):
    """ZZ F2L: ensure DL+DR placed in <R, U, L, D>, then solve all 4 pairs strictly in <R, U, L>."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    if not (c.ep[4] == 4 and c.ep[6] == 6 and c.ep[5] == 5 and c.ep[7] == 7):
        if strict_user:
            return all_moves, sub_steps, False
        ruld_moves = [(b, m) for b in ("R", "U", "L", "D") for m in ("", "'", "2")]
        pdb_dlr = _get_2edge_pdb(4, 6)
        pdb_dfb = _get_2edge_pdb(5, 7)
        sol_dlr = _ida_star_face18(
            c,
            lambda st: st.ep[4] == 4 and st.ep[5] == 5 and st.ep[6] == 6 and st.ep[7] == 7,
            lambda st: max(
                pdb_dlr[(*_find_edge_pos_ori(st, 4), *_find_edge_pos_ori(st, 6))],
                pdb_dfb[(*_find_edge_pos_ori(st, 5), *_find_edge_pos_ori(st, 7))],
            ),
            max_depth=8,
            allowed_moves=ruld_moves,
        )
        if sol_dlr is None:
            return all_moves, sub_steps, False
        c = c.apply_moves(sol_dlr)
        all_moves.extend(sol_dlr)
        if sol_dlr:
            sub_steps.append(("ZZ Cross (DL/DR)", sol_dlr))

    f2l_moves, f2l_subs, ok = _solve_f2l_search(c, zz_rul_only=True, user_algs=user_algs, strict_user=strict_user)
    all_moves.extend(f2l_moves)
    sub_steps.extend(f2l_subs)
    return simplify_moves(all_moves), sub_steps, ok


def _solve_roux_lse_search(cube, user_algs=None, strict_user=False):
    """Roux LSE (<M, U>): 4a (Orient 6 edges) -> 4b (Solve UL/UR) -> 4c (Permute L4E + centers + AUF)."""
    c = cube
    all_moves = []
    sub_steps = []
    mu_moves = [(b, m) for b in ("M", "U") for m in ("", "'", "2")]
    lse_edges = (0, 1, 2, 3, 5, 7)  # UR, UF, UL, UB, DF, DB

    # Align U/D centers onto U/D axis first if needed
    def ud_centers_ok(st):
        return st.ct[0] in (0, 3)

    def lse_eo_ok(st):
        # All 6 LSE edges have their U/D sticker on U or D (i.e. eo == 0 when ct[0] in (0, 3))
        if not ud_centers_ok(st):
            return False
        # Wait: when ct[0] == 3 (U and D centers swapped via M2), eo==0 STILL means U/D sticker on U/D!
        return all(st.eo[i] == 0 for i in lse_edges)

    def ulur_ok(st):
        # All 6 edges oriented, UL(2) & UR(0) both in their U-layer slots (with U-corners aligned!)
        if not lse_eo_ok(st):
            return False
        # Check U-layer alignment: cp[0] == 0 and ep[0] == 0 and ep[2] == 2 (modulo U turns)
        for auf in AUF_SEQS:
            t = st.apply_moves(auf)
            if t.cp[0] == 0 and t.ep[0] == 0 and t.ep[2] == 2:
                return True
        return False

    def full_lse_ok(st):
        return st.is_solved()

    # Optional user-alg check before each sub-phase
    parsed_user = [(n, parse_moves(a)[0]) for n, a in (user_algs or []) if parse_moves(a)[0]]

    def _try_user_phase(cur, goal_fn, phase_lbl):
        if not parsed_user:
            return None
        for aname, atoks in parsed_user:
            for auf in AUF_SEQS:
                cand = simplify_moves(auf + atoks)
                nxt = cur.apply_moves(cand)
                if goal_fn(nxt):
                    return cand, f"{phase_lbl}: {aname}"
        return None

    def _bfs_mu(start, goal_fn, state_key_fn, max_depth=12):
        if goal_fn(start):
            return []
        q = deque([(start, [])])
        seen = {state_key_fn(start)}
        while q:
            cur, path = q.popleft()
            if len(path) >= max_depth:
                continue
            last_b = path[-1][0] if path else None
            for tok in mu_moves:
                if tok[0] == last_b:
                    continue
                nxt = cur.apply_move(tok)
                if goal_fn(nxt):
                    return path + [tok]
                sk = state_key_fn(nxt)
                if sk not in seen:
                    seen.add(sk)
                    q.append((nxt, path + [tok]))
        return None

    # 4a: Edge Orientation
    if not lse_eo_ok(c):
        u_hit = _try_user_phase(c, lse_eo_ok, "4a EO")
        if u_hit:
            m4a, lbl4a = u_hit
        elif not strict_user:
            m4a = _bfs_mu(
                c, lse_eo_ok,
                lambda st: (tuple(st.eo[i] for i in lse_edges), st.ct[0]),
                max_depth=10,
            )
            lbl4a = "4a EO (LSE)"
        else:
            return all_moves, sub_steps, False
        if m4a is None:
            return all_moves, sub_steps, False
        c = c.apply_moves(m4a)
        all_moves.extend(m4a)
        if m4a:
            sub_steps.append((lbl4a, m4a))

    # 4b: Solve UL & UR (preserving EO)
    if not ulur_ok(c):
        u_hit = _try_user_phase(c, ulur_ok, "4b UL/UR")
        if u_hit:
            m4b, lbl4b = u_hit
        elif not strict_user:
            def key_4b(st):
                p0, o0 = _find_edge_pos_ori(st, 0)
                p2, o2 = _find_edge_pos_ori(st, 2)
                return (p0, o0, p2, o2, st.cp[0], st.ct[0], tuple(st.eo[i] for i in lse_edges))
            m4b = _bfs_mu(c, ulur_ok, key_4b, max_depth=11)
            lbl4b = "4b UL/UR"
        else:
            return all_moves, sub_steps, False
        if m4b is None:
            return all_moves, sub_steps, False
        c = c.apply_moves(m4b)
        all_moves.extend(m4b)
        if m4b:
            sub_steps.append((lbl4b, m4b))

    # 4c: Permute remaining 4 M-slice edges + M-centers + final AUF
    if not full_lse_ok(c):
        u_hit = _try_user_phase(c, full_lse_ok, "4c L4E")
        if u_hit:
            m4c, lbl4c = u_hit
        elif not strict_user:
            def key_4c(st):
                return (st.ep, st.eo, st.cp[0], st.ct[0], st.ct[2])
            m4c = _bfs_mu(c, full_lse_ok, key_4c, max_depth=12)
            lbl4c = "4c L4E + AUF"
        else:
            return all_moves, sub_steps, False
        if m4c is None:
            return all_moves, sub_steps, False
        c = c.apply_moves(m4c)
        all_moves.extend(m4c)
        if m4c:
            sub_steps.append((lbl4c, m4c))

    return simplify_moves(all_moves), sub_steps, True


# --- Don Taylor (1980) Top-First Solvers ---

ADF_SEQS = [[], [("D", "")], [("D", "'")], [("D", "2")]]
U_CORNER_SLOTS = [
    ("URF", 0, 0, "R' D R"),
    ("UFL", 1, 1, "F' D F"),
    ("ULB", 2, 2, "L' D L"),
    ("UBR", 3, 3, "B' D B"),
]


def _solve_u_cross_search(cube):
    """Top-Layer Cross (Don Taylor Step 1): solve U-edges 0(UR), 1(UF), 2(UL), 3(UB)."""
    c, norm_rot = cube.normalize_centers()
    pdb_a = _get_2edge_pdb(0, 1)
    pdb_b = _get_2edge_pdb(2, 3)

    def goal(st):
        return (
            st.ep[0] == 0 and st.eo[0] == 0
            and st.ep[1] == 1 and st.eo[1] == 0
            and st.ep[2] == 2 and st.eo[2] == 0
            and st.ep[3] == 3 and st.eo[3] == 0
        )

    def heur(st):
        p0, o0 = _find_edge_pos_ori(st, 0)
        p1, o1 = _find_edge_pos_ori(st, 1)
        p2, o2 = _find_edge_pos_ori(st, 2)
        p3, o3 = _find_edge_pos_ori(st, 3)
        return max(pdb_a[(p0, o0, p1, o1)], pdb_b[(p2, o2, p3, o3)])

    sol = _ida_star_face18(c, goal, heur, max_depth=8)
    return simplify_moves(norm_rot + sol) if sol is not None else None


def _solve_u_fl_corners_search(cube, user_algs=None, strict_user=False):
    """Top-Layer Corners (Don Taylor Step 2): solve U-corners 0, 1, 2, 3 preserving U-cross."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    builtin_uc_algs = [
        ("Case A (Front -> UFR)", "F D F'"),
        ("Case B (Right -> UFR)", "R' D' R"),
        ("Case C (Down -> UFR)", "R' D R D2 R' D' R"),
        ("Extract UFR -> DFR", "R' D R"),
    ]
    pool = []
    if user_algs:
        for n, a in user_algs:
            t, _ = parse_moves(a)
            if t:
                pool.append((n, t, True))
    if not strict_user:
        for n, a in builtin_uc_algs:
            pool.append((n, parse_moves(a)[0], False))

    def _ucross_ok(st):
        return all(st.ep[i] == i and st.eo[i] == 0 for i in (0, 1, 2, 3))

    def _uc_ok(st, ci):
        return st.cp[ci] == ci and st.co[ci] == 0

    # Auto-detect slot extractors for U-corners (0, 1, 2, 3) from pool (prefers user algs)
    u_extractors = {0: [], 1: [], 2: [], 3: []}
    for aname, atoks, is_user in pool:
        for q_rot in range(4):
            rtoks = rotate_moves_y(atoks, q_rot)
            eff, _ = SOLVED_CUBE.apply_moves(rtoks).normalize_centers()
            if not _ucross_ok(eff):
                continue
            changed_u = [ci for ci in (0, 1, 2, 3) if eff.cp[ci] != ci or eff.co[ci] != 0]
            if len(changed_u) == 1:
                tgt = changed_u[0]
                if eff.cp[tgt] != tgt:
                    u_extractors[tgt].append((0 if is_user else 1, len(rtoks), rtoks))
    for tgt in u_extractors:
        u_extractors[tgt].sort(key=lambda x: (x[0], x[1]))

    solved = [s for s in U_CORNER_SLOTS if _uc_ok(c, s[1])]
    unsolved = [s for s in U_CORNER_SLOTS if not _uc_ok(c, s[1])]

    while unsolved:
        best = None
        for slot in unsolved:
            sname, ci, yq, fallback_ext = slot
            real_cp, _ = _find_corner_pos_ori(c, ci)
            prefixes = [[]]
            if real_cp in (0, 1, 2, 3):
                cands = u_extractors.get(real_cp, [])
                if cands:
                    prefixes = [cands[0][2]]
                elif not strict_user:
                    prefixes = [parse_moves(U_CORNER_SLOTS[real_cp][3])[0]]

            for pref in prefixes:
                base_c = c.apply_moves(pref)
                for aname, atoks, is_user in pool:
                    stoks = rotate_moves_y(atoks, yq)
                    for adf in ADF_SEQS:
                        nxt, nrot = base_c.apply_moves(adf + stoks).normalize_centers()
                        if _uc_ok(nxt, ci) and _ucross_ok(nxt) and all(_uc_ok(nxt, s[1]) for s in solved):
                            fm = simplify_moves(pref + adf + stoks + nrot)
                            score = (0 if is_user else 1, len(fm))
                            if best is None or score < best[0]:
                                best = (score, slot, fm, f"Top Corner {sname}: {aname}")
        if best is None:
            return simplify_moves(all_moves), sub_steps, False
        _sc, slot, fm, lbl = best
        c = c.apply_moves(fm)
        all_moves.extend(fm)
        sub_steps.append((lbl, fm))
        solved.append(slot)
        unsolved.remove(slot)

    return simplify_moves(all_moves), sub_steps, True


# --- Petrus Method Solvers ---

def _get_urf_2piece_pdb(key_name, kind_a, idx_a, kind_b, idx_b):
    """Build exact distance PDB under <U, R, F> for 2 pieces (corner/edge combinations)."""
    if key_name in _PDB_CACHE:
        return _PDB_CACHE[key_name]
    urf_moves = [(b, m) for b in ("U", "R", "F") for m in ("", "'", "2")]
    fwd = []
    for tok in urf_moves:
        mcp, mco, mep, meo, _ = MOVE_TABLES[tok]
        fc_p, fc_o = [0] * 8, [0] * 8
        for ns in range(8):
            fc_p[mcp[ns]] = ns
            fc_o[mcp[ns]] = mco[ns]
        fe_p, fe_o = [0] * 12, [0] * 12
        for ns in range(12):
            fe_p[mep[ns]] = ns
            fe_o[mep[ns]] = meo[ns]
        fwd.append((fc_p, fc_o, fe_p, fe_o))

    start = (idx_a, 0, idx_b, 0)
    dist = {start: 0}
    q = deque([start])
    while q:
        p1, o1, p2, o2 = q.popleft()
        d = dist[(p1, o1, p2, o2)] + 1
        for fc_p, fc_o, fe_p, fe_o in fwd:
            if kind_a == "c":
                np1, no1 = fc_p[p1], (o1 + fc_o[p1]) % 3
            else:
                np1, no1 = fe_p[p1], o1 ^ fe_o[p1]
            if kind_b == "c":
                np2, no2 = fc_p[p2], (o2 + fc_o[p2]) % 3
            else:
                np2, no2 = fe_p[p2], o2 ^ fe_o[p2]
            ns = (np1, no1, np2, no2)
            if ns not in dist:
                dist[ns] = d
                q.append(ns)
    _PDB_CACHE[key_name] = dist
    return dist


def _solve_petrus_2x2x2_search(cube):
    """Petrus Step 1: 2x2x2 Block in DBL (DL=6, DB=7, BL=10, DBL=6)."""
    c, norm_rot = cube.normalize_centers()
    pdb_e1 = _get_2edge_pdb(6, 7)
    pdb_e2 = _get_2edge_pdb(6, 10)
    pdb_c1 = _get_corner_edge_pdb(6, 6)
    pdb_c2 = _get_corner_edge_pdb(6, 7)
    pdb_c3 = _get_corner_edge_pdb(6, 10)

    def goal(st):
        return (
            st.cp[6] == 6 and st.co[6] == 0
            and st.ep[6] == 6 and st.eo[6] == 0
            and st.ep[7] == 7 and st.eo[7] == 0
            and st.ep[10] == 10 and st.eo[10] == 0
        )

    def heur(st):
        p6, o6 = _find_edge_pos_ori(st, 6)
        p7, o7 = _find_edge_pos_ori(st, 7)
        p10, o10 = _find_edge_pos_ori(st, 10)
        cp6, co6 = _find_corner_pos_ori(st, 6)
        return max(
            pdb_e1[(p6, o6, p7, o7)],
            pdb_e2[(p6, o6, p10, o10)],
            pdb_c1[(cp6, co6, p6, o6)],
            pdb_c2[(cp6, co6, p7, o7)],
            pdb_c3[(cp6, co6, p10, o10)],
        )

    sol = _ida_star_face18(c, goal, heur, max_depth=9)
    return simplify_moves(norm_rot + sol) if sol is not None else None


def _solve_petrus_2x2x3_search(cube):
    """Petrus Step 2: Expand DBL 2x2x2 to Left 2x2x3 (+ DF=5, FL=9, DLF=5) strictly in <U, R, F>."""
    c, norm_rot = cube.normalize_centers()
    urf_moves = [(b, m) for b in ("U", "R", "F") for m in ("", "'", "2")]
    pdb_ee = _get_urf_2piece_pdb("urf_df_fl", "e", 5, "e", 9)
    pdb_c1 = _get_urf_2piece_pdb("urf_dlf_df", "c", 5, "e", 5)
    pdb_c2 = _get_urf_2piece_pdb("urf_dlf_fl", "c", 5, "e", 9)

    def goal(st):
        return (
            st.cp[5] == 5 and st.co[5] == 0
            and st.ep[5] == 5 and st.eo[5] == 0
            and st.ep[9] == 9 and st.eo[9] == 0
        )

    def heur(st):
        cp5, co5 = _find_corner_pos_ori(st, 5)
        p5, o5 = _find_edge_pos_ori(st, 5)
        p9, o9 = _find_edge_pos_ori(st, 9)
        return max(
            pdb_ee.get((p5, o5, p9, o9), 10),
            pdb_c1.get((cp5, co5, p5, o5), 10),
            pdb_c2.get((cp5, co5, p9, o9), 10),
        )

    sol = _ida_star_face18(c, goal, heur, max_depth=11, allowed_moves=urf_moves)
    return simplify_moves(norm_rot + sol) if sol is not None else None


def _solve_petrus_eo_search(cube):
    """Petrus Step 3: Orient all 7 remaining edges preserving Left 2x2x3 block."""
    c, norm_rot = cube.normalize_centers()
    if not any(c.eo):
        return simplify_moves(norm_rot)

    # All of these 100% preserve Left 2x2x3 (DL, DB, BL, DF, FL, DBL, DLF)!
    eo_gens = [
        parse_moves(s)[0] for s in (
            "U", "U'", "U2",
            "R", "R'", "R2",
            "F' U F", "F' U' F", "F' U2 F",
            "F R' F' R", "R' F R F'",
        )
    ]
    rem_edges = (0, 1, 2, 3, 4, 8, 11)

    def key(st):
        return tuple(st.eo[i] for i in rem_edges)

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        if len(path) >= 14:
            continue
        for g in eo_gens:
            nxt = cur.apply_moves(g)
            if not any(nxt.eo):
                return simplify_moves(norm_rot + path + g)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


def _solve_petrus_f2l_search(cube, user_algs=None, strict_user=False):
    """Petrus Step 4: Finish DR(4) + BR(7,11) + FR(4,8) strictly in <R, U> preserving 2x2x3 + EO."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    # 4a: Solve DR(4) edge in <R, U>
    if not (c.ep[4] == 4 and c.eo[4] == 0):
        ru_moves = [(b, m) for b in ("R", "U") for m in ("", "'", "2")]
        q = deque([(c, [])])
        seen = {_find_edge_pos_ori(c, 4)}
        dr_sol = None
        while q:
            cur, path = q.popleft()
            if cur.ep[4] == 4 and cur.eo[4] == 0:
                dr_sol = path
                break
            if len(path) >= 6:
                continue
            lb = path[-1][0] if path else None
            for tok in ru_moves:
                if tok[0] == lb:
                    continue
                nxt = cur.apply_move(tok)
                k = _find_edge_pos_ori(nxt, 4)
                if k not in seen:
                    seen.add(k)
                    q.append((nxt, path + [tok]))
        if dr_sol is None:
            return simplify_moves(all_moves), sub_steps, False
        c = c.apply_moves(dr_sol)
        all_moves.extend(dr_sol)
        if dr_sol:
            sub_steps.append(("DR Edge (<R, U>)", dr_sol))

    # 4b: Solve remaining 2 F2L slots (BR and FR) strictly in <R, U> via ZZ F2L search!
    f2l_m, f2l_subs, ok = _solve_f2l_search(c, zz_rul_only=True, user_algs=user_algs, strict_user=strict_user)
    all_moves.extend(f2l_m)
    sub_steps.extend(f2l_subs)
    return simplify_moves(all_moves), sub_steps, ok


# --- Mehta (Mehta-OS) Solvers ---

def _solve_mehta_fb_search(cube):
    """Mehta Step 1: 1x2x3 First Block on D-Left (DL=6, DF=5, DB=7, DLF=5, DBL=6)."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)

    # 1a: Solve back-left square (DL=6, DB=7, DBL=6)
    pdb_e = _get_2edge_pdb(6, 7)
    pdb_c1 = _get_corner_edge_pdb(6, 6)
    pdb_c2 = _get_corner_edge_pdb(6, 7)

    def goal_a(st):
        return (
            st.ep[6] == 6 and st.eo[6] == 0
            and st.ep[7] == 7 and st.eo[7] == 0
            and st.cp[6] == 6 and st.co[6] == 0
        )

    def heur_a(st):
        p6, o6 = _find_edge_pos_ori(st, 6)
        p7, o7 = _find_edge_pos_ori(st, 7)
        cp6, co6 = _find_corner_pos_ori(st, 6)
        return max(pdb_e[(p6, o6, p7, o7)], pdb_c1[(cp6, co6, p6, o6)], pdb_c2[(cp6, co6, p7, o7)])

    sol_a = _ida_star_face18(c, goal_a, heur_a, max_depth=10)
    if sol_a is None:
        return None
    c = c.apply_moves(sol_a)
    all_moves.extend(sol_a)

    # 1b: Solve front-left pair on D (DF=5, DLF=5) strictly in <U, R, F> (never breaks DL, DB, DBL!)
    # Only BL(10) is outside <U, R, F>; if DF(5) is trapped at BL(10), pull it to U via u2 R U R' u2 (preserves DL, DB, DBL!).
    if _find_edge_pos_ori(c, 5)[0] == 10:
        pull = parse_moves("u2 R U R' u2")[0]
        c = c.apply_moves(pull)
        all_moves.extend(pull)

    urf_moves = [(b, m) for b in ("U", "R", "F") for m in ("", "'", "2")]
    pdb_b = _get_urf_2piece_pdb("urf_dlf_df", "c", 5, "e", 5)

    def goal_b(st):
        return st.ep[5] == 5 and st.eo[5] == 0 and st.cp[5] == 5 and st.co[5] == 0

    def heur_b(st):
        cp5, co5 = _find_corner_pos_ori(st, 5)
        p5, o5 = _find_edge_pos_ori(st, 5)
        return pdb_b.get((cp5, co5, p5, o5), 11)

    sol_b = _ida_star_face18(c, goal_b, heur_b, max_depth=12, allowed_moves=urf_moves)
    if sol_b is None:
        return None
    all_moves.extend(sol_b)
    return simplify_moves(all_moves)


def _solve_mehta_3qb_search(cube):
    """Mehta Step 2: 3/4 Belt (3QB) — place BL(10), FL(9), BR(11) preserving Mehta FB via <U, R, u>."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    def _fb_ok(st):
        return (
            all(st.ep[i] == i and st.eo[i] == 0 for i in (5, 6, 7))
            and all(st.cp[i] == i and st.co[i] == 0 for i in (5, 6))
            and st.ct == (0, 1, 2, 3, 4, 5)
        )

    # Pure <U, R, u> macros that ALWAYS preserve Mehta FB and return centers to (0..5)!
    # Key: u^k (R-insert) u^-k touches ONLY the E-slot rotated into FR/BR + U/R!
    slot_macros = {
        11: [parse_moves(s)[0] for s in ("R' U R", "R' U' R", "R' U2 R", "R U R'", "R U' R'", "R U2 R'", "R2 U R2", "R' U' R U R' U R")],
        10: [parse_moves(s)[0] for s in ("u R' U R u'", "u R' U' R u'", "u R' U2 R u'", "u2 R U R' u2", "u2 R U' R' u2", "u2 R U2 R' u2")],
        9:  [parse_moves(s)[0] for s in ("u' R U R' u", "u' R U' R' u", "u' R U2 R' u", "u2 R' U R u2", "u2 R' U' R u2", "u2 R' U2 R u2")],
        8:  [parse_moves(s)[0] for s in ("R U R'", "R U' R'", "R U2 R'")],
    }
    # Plus simple F' U F / F' U' F (which also preserve Mehta FB + BL + FL + BR and flip FR!)
    base_gens = [parse_moves(s)[0] for s in ("U", "U'", "U2", "R U R'", "R U' R'", "R U2 R'", "F' U F", "F' U' F", "F' U2 F")]

    solved_belt = []
    for ei, ename in ((10, "BL"), (9, "FL"), (11, "BR")):
        if c.ep[ei] == ei and c.eo[ei] == 0:
            solved_belt.append(ei)
            continue

        # Build generator set that preserves Mehta FB AND all already-solved belt edges
        gens = list(base_gens)
        for cand_slot in (10, 9, 11, 8):
            if cand_slot not in solved_belt:
                gens.extend(slot_macros[cand_slot])
        # Also allow pulling edge out of DR(4) via R2
        if 11 not in solved_belt:
            gens.extend([parse_moves("R")[0], parse_moves("R'")[0], parse_moves("R2")[0]])
        else:
            gens.append(parse_moves("R U2 R' U' R U' R'")[0])

        # Filter to gens that preserve solved_belt + FB
        safe_gens = []
        for g in gens:
            t = SOLVED_CUBE.apply_moves(g)
            if _fb_ok(t) and all(t.ep[s] == s and t.eo[s] == 0 for s in solved_belt):
                safe_gens.append(g)

        q = deque([(c, [])])
        seen = {_find_edge_pos_ori(c, ei)}
        found_m = None
        while q:
            cur, path = q.popleft()
            if cur.ep[ei] == ei and cur.eo[ei] == 0:
                found_m = path
                break
            if len(path) >= 12:
                continue
            for g in safe_gens:
                nxt = cur.apply_moves(g)
                k = _find_edge_pos_ori(nxt, ei)
                if k not in seen:
                    seen.add(k)
                    q.append((nxt, path + g))
        if found_m is None:
            return simplify_moves(all_moves), sub_steps, False
        c = c.apply_moves(found_m)
        all_moves.extend(found_m)
        sub_steps.append((f"3QB {ename}", found_m))
        solved_belt.append(ei)

    return simplify_moves(all_moves), sub_steps, True


def _solve_mehta_eole_search(cube):
    """Mehta Step 3: EOLE — solve FR(8) belt edge AND orient all remaining edges preserving FB + 3QB."""
    c, norm_rot = cube.normalize_centers()
    if c.ep[8] == 8 and c.eo[8] == 0 and not any(c.eo):
        return simplify_moves(norm_rot)

    # Every one of these macros 100% preserves Mehta FB (DL, DF, DB, DLF, DBL) + 3QB (BL, FL, BR)!
    # R2 U* R2 brings DR(4) into U so FR(8) or misoriented DR(4) can always be reached and oriented.
    eole_gens = [
        parse_moves(s)[0] for s in (
            "U", "U'", "U2",
            "R U R'", "R U' R'", "R U2 R'",
            "R2 U R2", "R2 U' R2", "R2 U2 R2",
            "F' U F", "F' U' F", "F' U2 F",
            "R' F R F'", "F R' F' R",
        )
    ]
    rem = (0, 1, 2, 3, 4, 8)

    def key(st):
        return (_find_edge_pos_ori(st, 8), tuple(st.eo[i] for i in rem))

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        if len(path) >= 24:
            continue
        for g in eole_gens:
            nxt = cur.apply_moves(g)
            if nxt.ep[8] == 8 and nxt.eo[8] == 0 and not any(nxt.eo):
                return simplify_moves(norm_rot + path + g)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


def _solve_mehta_6co_search(cube):
    """Mehta Step 4: 6CO — orient all 6 remaining corners preserving FB + full E-belt + EO."""
    c, norm_rot = cube.normalize_centers()
    six_c = (0, 1, 2, 3, 4, 7)
    if all(c.co[i] == 0 for i in six_c):
        return simplify_moves(norm_rot)

    gens = [
        parse_moves(s)[0] for s in (
            "U", "U'", "U2",
            "R2 U R2", "R2 U' R2", "R2 U2 R2",
            "R U R' U R U2 R'",
            "R U2 R' U' R U' R'",
            "R U2 R' U' R U R' U' R U' R'",
            "R U2 R2 U' R2 U' R2 U2 R",
            "R2 D R' U2 R D' R' U2 R'",
            "r U R' U' r' F R F'",
            "F' r U R' U' r' F R",
        )
    ]

    def key(st):
        return tuple(st.co[i] for i in six_c)

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        for g in gens:
            nxt = cur.apply_moves(g)
            if all(nxt.co[i] == 0 for i in six_c):
                return simplify_moves(norm_rot + path + g)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


def _solve_mehta_6cp_search(cube):
    """Mehta Step 5: 6CP — permute all 6 remaining corners preserving FB + full E-belt + EO + CO."""
    c, norm_rot = cube.normalize_centers()
    six_c = (0, 1, 2, 3, 4, 7)

    def _goal(st):
        if not (st.cp[4] == 4 and st.cp[7] == 7):
            return False
        for auf in AUF_SEQS:
            t = st.apply_moves(auf)
            if all(t.cp[i] == i for i in (0, 1, 2, 3)):
                return True
        return False

    if _goal(c):
        return simplify_moves(norm_rot)

    gens = [
        parse_moves(s)[0] for s in (
            "U", "U'", "U2",
            "R2 U R2", "R2 U' R2", "R2 U2 R2",
            "R U R' F' R U R' U' R' F R2 U' R'",
            "F R U' R' U' R U R' F' R U R' U' R' F R F'",
        )
    ]

    def key(st):
        return tuple(st.cp[i] for i in six_c)

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        for g in gens:
            nxt = cur.apply_moves(g)
            if _goal(nxt):
                return simplify_moves(norm_rot + path + g)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


def _solve_mehta_l5ep_search(cube):
    """Mehta Step 6: L5EP — permute last 5 oriented edges (UR, UF, UL, UB, DR) + AUF to solve cube."""
    c, norm_rot = cube.normalize_centers()
    for auf in AUF_SEQS:
        if c.apply_moves(auf).is_solved():
            return simplify_moves(norm_rot + auf)

    gens = [
        parse_moves(s)[0] for s in (
            "U", "U'", "U2",
            "R' U' R U R U R U' R' U'",
            "U R U R' U' R' U' R' U R",
            "R U' R U R U R U' R' U' R2",
            "R2 U R U R' U' R' U' R' U R'",
            "M2 U M2 U2 M2 U M2",
            "M' U M2 U M2 U M' U2 M2",
        )
    ]

    def key(st):
        return (st.cp[0], st.ep[0], st.ep[1], st.ep[2], st.ep[3], st.ep[4])

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        for g in gens:
            nxt = cur.apply_moves(g)
            for auf in AUF_SEQS:
                if nxt.apply_moves(auf).is_solved():
                    return simplify_moves(norm_rot + path + g + auf)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


# --- Corners-First (Waterman / Classic 3x3) Solvers ---

def _get_2corner_pdb(c1, c2):
    """Exact face-turn PDB for any 2 corners (504 states, instant)."""
    key = ("2c", c1, c2)
    if key in _PDB_CACHE:
        return _PDB_CACHE[key]
    fwd = []
    for tok in FACE_MOVES_18:
        mcp, mco, _, _, _ = MOVE_TABLES[tok]
        fp, fo = [0] * 8, [0] * 8
        for ns in range(8):
            fp[mcp[ns]] = ns
            fo[mcp[ns]] = mco[ns]
        fwd.append((fp, fo))
    start = (c1, 0, c2, 0)
    dist = {start: 0}
    q = deque([start])
    while q:
        p1, o1, p2, o2 = q.popleft()
        d = dist[(p1, o1, p2, o2)] + 1
        for fp, fo in fwd:
            ns = (fp[p1], (o1 + fo[p1]) % 3, fp[p2], (o2 + fo[p2]) % 3)
            if ns not in dist:
                dist[ns] = d
                q.append(ns)
    _PDB_CACHE[key] = dist
    return dist


def _solve_cf_corners_search(cube, user_algs=None, strict_user=False):
    """Corners-First Step 1: Solve all 8 corners (D-corners via IDA* + U-corners via 1-look CMLL)."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    # 1a: Solve all 4 D-corners (4, 5, 6, 7)
    if not all(c.cp[i] == i and c.co[i] == 0 for i in (4, 5, 6, 7)):
        pdb_a = _get_2corner_pdb(4, 5)
        pdb_b = _get_2corner_pdb(6, 7)

        def goal_d(st):
            return all(st.cp[i] == i and st.co[i] == 0 for i in (4, 5, 6, 7))

        def heur_d(st):
            p4, o4 = _find_corner_pos_ori(st, 4)
            p5, o5 = _find_corner_pos_ori(st, 5)
            p6, o6 = _find_corner_pos_ori(st, 6)
            p7, o7 = _find_corner_pos_ori(st, 7)
            return max(pdb_a[(p4, o4, p5, o5)], pdb_b[(p6, o6, p7, o7)])

        d_sol = _ida_star_face18(c, goal_d, heur_d, max_depth=9)
        if d_sol is None:
            return simplify_moves(all_moves), sub_steps, False
        c = c.apply_moves(d_sol)
        all_moves.extend(d_sol)
        if d_sol:
            sub_steps.append(("D-Layer Corners", d_sol))

    # 1b: Solve U-corners (0, 1, 2, 3) preserving D-corners using user_algs or Full CMLL
    algs_pool = user_algs if user_algs else BUILTIN_ALG_SETS["roux_full_cmll_kian"]["algs"]
    u_stage = {
        "goal_fn": lambda st: all(st.cp[i] == i and st.co[i] == 0 for i in range(8)),
        "preserve_fn": lambda st: all(st.cp[i] == i and st.co[i] == 0 for i in (4, 5, 6, 7)),
        "mask_key_fn": lambda st: (st.cp[:4], st.co[:4]),
        "allow_post_auf": True,
    }
    ok, u_sol, u_lbls = _solve_with_alg_pool(c, u_stage, algs_pool, max_depth=2, allow_override=False)
    if not ok:
        return simplify_moves(all_moves), sub_steps, False
    all_moves.extend(u_sol)
    if u_sol:
        sub_steps.append(("U-Corners: " + " + ".join(u_lbls), u_sol))
    return simplify_moves(all_moves), sub_steps, True


def _get_cf_lr_slot_macros():
    """Precompute short corner-preserving edge macros for Corners-First L/R edge insertion."""
    if "cf_lr_macros" in _PDB_CACHE:
        return _PDB_CACHE["cf_lr_macros"]

    # Base pure 8-move commutators [A, B] that preserve ALL 8 corners & 6 centers and touch ONLY UL(2)/UR(0) + M-slice!
    ul_cores = [
        "U' M U M U' M' U M'",
        "M U' M U M' U' M' U",
        "U' M U M' U' M' U M",
        "M' U' M U M U' M' U",
        "U' M U M2 U' M' U M2",
        "M2 U' M U M2 U' M' U",
    ]
    ur_cores = [
        "U M U' M U M' U' M'",
        "M U M U' M' U M' U'",
        "U M U' M' U M' U' M",
        "M' U M U' M U M' U'",
        "U M U' M2 U M' U' M2",
        "M2 U M U' M2 U M' U'",
    ]
    m_cores = [
        "M' U2 M U2", "M U2 M' U2",
        "U2 M' U2 M", "U2 M U2 M'",
        "E2 M E2 M'", "E2 M' E2 M",
    ]

    # Conjugate L-cores onto each L-slot (2=UL, 9=FL, 6=DL, 10=BL) and R-cores onto each R-slot (0=UR, 8=FR, 4=DR, 11=BR)
    slot_setups = {
        2:  ("", ul_cores),
        9:  ("L'", ul_cores),
        6:  ("L2", ul_cores),
        10: ("L", ul_cores),
        0:  ("", ur_cores),
        8:  ("R", ur_cores),
        4:  ("R2", ur_cores),
        11: ("R'", ur_cores),
    }
    by_slot = {}
    for ei, (sup, cores) in slot_setups.items():
        stoks = parse_moves(sup)[0]
        inv_s = invert_moves(stoks)
        mlist = []
        for cs in cores:
            full = simplify_moves(stoks + parse_moves(cs)[0] + inv_s)
            eff = SOLVED_CUBE.apply_moves(full)
            # Keep only macros that preserve ALL 8 corners & centers AND touch only slot ei + M-slice (1,3,5,7)
            if eff.cp == tuple(range(8)) and eff.co == (0,) * 8 and eff.ct == (0, 1, 2, 3, 4, 5):
                touched = {k for k in range(12) if eff.ep[k] != k or eff.eo[k] != 0}
                if ei in touched and touched.issubset({ei, 1, 3, 5, 7}):
                    mlist.append(full)
        by_slot[ei] = mlist

    m_only = []
    for cs in m_cores:
        full = parse_moves(cs)[0]
        eff = SOLVED_CUBE.apply_moves(full)
        if eff.cp == tuple(range(8)) and eff.co == (0,) * 8 and eff.ct == (0, 1, 2, 3, 4, 5):
            touched = {k for k in range(12) if eff.ep[k] != k or eff.eo[k] != 0}
            if touched.issubset({1, 3, 5, 7}):
                m_only.append(full)

    # Also add a pure 2-edge flip for (ei, UF) = conjugate (M' U)*3... or (M' U M' U M' U2 M U M U M U2)
    flip_uf_ub = parse_moves("M' U M' U M' U2 M U M U M U2")[0]
    m_only.append(flip_uf_ub)

    res = (by_slot, m_only)
    _PDB_CACHE["cf_lr_macros"] = res
    return res


def _solve_cf_lr_edges_search(cube):
    """Corners-First Step 2: Solve all 8 L/R edges (UL, DL, FL, BL, UR, DR, FR, BR) preserving all 8 corners."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []
    by_slot, m_only = _get_cf_lr_slot_macros()

    lr_order = [
        (2, "UL"), (9, "FL"), (6, "DL"), (10, "BL"),
        (0, "UR"), (8, "FR"), (4, "DR"), (11, "BR"),
    ]
    m_slots = {1, 3, 5, 7}

    for ei, ename in lr_order:
        if c.ep[ei] == ei and c.eo[ei] == 0:
            continue

        # If edge ei is currently parked in another unsolved L/R slot, pop it into the M-slice first
        cur_p, _ = _find_edge_pos_ori(c, ei)
        pop_moves = []
        if cur_p not in m_slots and cur_p != ei:
            for mseq in by_slot[cur_p]:
                nxt = c.apply_moves(mseq)
                np_, _ = _find_edge_pos_ori(nxt, ei)
                if np_ in m_slots:
                    pop_moves = mseq
                    c = nxt
                    break

        # Now ei is in {ei, 1, 3, 5, 7}; BFS over (slot_macros[ei] + m_only) — only 10 states!
        gens = by_slot[ei] + m_only
        q = deque([(c, [])])
        seen = {_find_edge_pos_ori(c, ei)}
        ins_moves = None
        while q:
            cur, path = q.popleft()
            if cur.ep[ei] == ei and cur.eo[ei] == 0:
                ins_moves = path
                break
            if len(path) >= 24:
                continue
            for g in gens:
                nxt = cur.apply_moves(g)
                k = _find_edge_pos_ori(nxt, ei)
                if k not in seen:
                    seen.add(k)
                    q.append((nxt, path + g))
        if ins_moves is None:
            return simplify_moves(all_moves), sub_steps, False
        c = c.apply_moves(ins_moves)
        step_m = simplify_moves(pop_moves + ins_moves)
        all_moves.extend(step_m)
        sub_steps.append((f"Edge {ename}", step_m))

    return simplify_moves(all_moves), sub_steps, True


def _solve_cf_mid_edges_search(cube):
    """Corners-First Step 3: Solve the 4 M-slice edges (UF, UB, DF, DB) + M-centers preserving all 8 corners & 8 L/R edges."""
    c = cube
    if c.is_solved():
        return []
    gens = [
        parse_moves(s)[0] for s in (
            "M", "M'", "M2",
            "M' U2 M U2", "M U2 M' U2",
            "U2 M' U2 M", "U2 M U2 M'",
            "E2 M E2 M'", "E2 M' E2 M",
            "M' U M' U M' U2 M U M U M U2",
            "U2 M' U M' U M' U2 M U M U M",
        )
    ]

    def key(st):
        return (st.ep[1], st.eo[1], st.ep[3], st.eo[3], st.ep[5], st.eo[5], st.ep[7], st.eo[7], st.ct[0])

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        if len(path) >= 32:
            continue
        for g in gens:
            nxt = cur.apply_moves(g)
            if nxt.is_solved():
                return simplify_moves(path + g)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


# --- Blindfolded: Old Pochmann (3BLD) with Authentic Speffz Letter-Pair Memo ---

_OP_EDGE_CORES = {
    "T":  parse_moves("R U R' U' R' F R2 U' R' U' R U R' F'")[0],
    "Jb": parse_moves("R U R' F' R U R' U' R' F R2 U' R' U'")[0],
    "Ja": parse_moves("U2 L' U' L F L' U' L U L F' L2 U L U'")[0],
}
_OP_PARITY_RA = parse_moves("R U' R' U' R U R D R' U' R D' R' U2 R' U'")[0]
_OP_CORNER_MOD_Y = parse_moves("R U' R' U' R U R' F' R U R' U' R' F R")[0]

# Verified 22/22 Speffz Edge Targets for UR buffer (B/M): (slot, ori) -> (speffz_letter, setup_str, core_key)
_OP_EDGE_TABLE = {
    (1, 0):  ("C", "",           "Jb"),
    (1, 1):  ("I", "l D' L2",    "T"),
    (2, 0):  ("D", "",           "T"),
    (2, 1):  ("E", "L d' L",     "T"),
    (3, 0):  ("A", "",           "Ja"),
    (3, 1):  ("Q", "l' D L2",    "T"),
    (4, 0):  ("V", "D2 L2",      "T"),
    (4, 1):  ("O", "D2 L d L'",  "T"),
    (5, 0):  ("U", "D' L2",      "T"),
    (5, 1):  ("K", "l D L2",     "T"),
    (6, 0):  ("X", "L2",         "T"),
    (6, 1):  ("G", "L d L'",     "T"),
    (7, 0):  ("W", "D L2",       "T"),
    (7, 1):  ("S", "l' D' L2",   "T"),
    (8, 0):  ("J", "d2 L",       "T"),
    (8, 1):  ("P", "d' L'",      "T"),
    (9, 0):  ("L", "L'",         "T"),
    (9, 1):  ("F", "d' L",       "T"),
    (10, 0): ("R", "L",          "T"),
    (10, 1): ("H", "d L'",       "T"),
    (11, 0): ("T", "d2 L'",      "T"),
    (11, 1): ("N", "d L",        "T"),
}

# Verified 21/21 Speffz Corner Targets for ULB-L ('E') buffer: (slot, co_in_buffer) -> (speffz_letter, setup_str)
_OP_CORNER_TABLE = {
    (0, 0): ("M", "F"),
    (0, 1): ("C", "R2 D'"),
    (0, 2): ("J", "R'"),
    (1, 0): ("I", "F R'"),
    (1, 1): ("D", "F2"),
    (1, 2): ("F", "F' D"),
    (3, 0): ("Q", "R D'"),
    (3, 1): ("B", "R2"),
    (3, 2): ("N", "R' F"),
    (4, 0): ("K", "R' D'"),
    (4, 1): ("V", ""),
    (4, 2): ("P", "R F"),
    (5, 0): ("G", "F'"),
    (5, 1): ("U", "D"),
    (5, 2): ("L", "F2 R'"),
    (6, 0): ("S", "D F'"),
    (6, 1): ("X", "D2"),
    (6, 2): ("H", "D' R"),
    (7, 0): ("O", "R2 F"),
    (7, 1): ("W", "D'"),
    (7, 2): ("T", "R"),
}


def _format_speffz_pairs(letters):
    if not letters:
        return "(None — Already Solved)"
    pairs = ["".join(letters[i:i + 2]) for i in range(0, len(letters), 2)]
    return " ".join(pairs)


def _solve_bld_op_edges(cube):
    """Old Pochmann 3BLD Step 1: Solve all 12 edges from UR buffer (B) using T / Ja / Jb perms."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    memo = []
    guard = 0

    while guard < 30:
        if all(c.ep[i] == i and c.eo[i] == 0 for i in range(12)):
            break
        guard += 1
        p = c.ep[0]
        o = c.eo[0]
        if p == 0:
            # Buffer piece is in UR; cycle-break to the first unsolved non-buffer edge
            nxt_slot = next((i for i in range(1, 12) if c.ep[i] != i or c.eo[i] != 0), None)
            if nxt_slot is None:
                break
            tgt = (nxt_slot, 0)
        else:
            tgt = (p, o)

        ltr, sup_str, core_key = _OP_EDGE_TABLE[tgt]
        sup_toks = parse_moves(sup_str)[0]
        seq = simplify_moves(sup_toks + _OP_EDGE_CORES[core_key] + invert_moves(sup_toks))
        c = c.apply_moves(seq)
        all_moves.extend(seq)
        memo.append(ltr)

    ok = all(c.ep[i] == i and c.eo[i] == 0 for i in range(12))
    lbl = f"Edge Memo ({len(memo)} swaps): {_format_speffz_pairs(memo)}"
    return simplify_moves(all_moves), [lbl], ok


def _solve_bld_op_parity(cube):
    """Old Pochmann 3BLD Step 2: Check for odd corner/edge parity and apply Ra-perm if needed."""
    c, norm_rot = cube.normalize_centers()
    # Count permutation parity of corners: odd number of transpositions means parity is present!
    visited = [False] * 8
    swaps = 0
    for i in range(8):
        if not visited[i]:
            cur = i
            clen = 0
            while not visited[cur]:
                visited[cur] = True
                cur = c.cp[cur]
                clen += 1
            if clen > 1:
                swaps += clen - 1
    if swaps % 2 == 1:
        seq = simplify_moves(list(norm_rot) + _OP_PARITY_RA)
        return seq, ["Parity Detected -> Ra Perm"], True
    return list(norm_rot), ["No Parity (Even Swaps)"], True


def _solve_bld_op_corners(cube):
    """Old Pochmann 3BLD Step 3: Solve all 8 corners from ULB buffer (E) using Modified Y-perm."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    memo = []
    guard = 0

    while guard < 24:
        if all(c.cp[i] == i and c.co[i] == 0 for i in range(8)):
            break
        guard += 1
        p = c.cp[2]
        o = c.co[2]
        if p == 2:
            # Buffer piece is in ULB; cycle-break to first unsolved non-buffer corner
            nxt_slot = next((i for i in range(8) if i != 2 and (c.cp[i] != i or c.co[i] != 0)), None)
            if nxt_slot is None:
                break
            tgt = (nxt_slot, 1)  # Shoot to U/D sticker (V, C, D, B, U, X, W)
        else:
            tgt = (p, o)

        ltr, sup_str = _OP_CORNER_TABLE[tgt]
        sup_toks = parse_moves(sup_str)[0]
        seq = simplify_moves(sup_toks + _OP_CORNER_MOD_Y + invert_moves(sup_toks))
        c = c.apply_moves(seq)
        all_moves.extend(seq)
        memo.append(ltr)

    ok = c.is_solved()
    lbl = f"Corner Memo ({len(memo)} swaps): {_format_speffz_pairs(memo)}"
    return simplify_moves(all_moves), [lbl], ok


# ==============================================================================
# SECTION 5: Universal Algorithm-Set Indexer, Stage Registry & Method Profiles
# ==============================================================================

def _is_f2l_solved(c):
    return (
        all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7, 8, 9, 10, 11))
        and all(c.cp[i] == i and c.co[i] == 0 for i in (4, 5, 6, 7))
    )

def _is_roux_blocks_solved(c):
    return (
        all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 6, 8, 9, 10, 11))
        and all(c.cp[i] == i and c.co[i] == 0 for i in (4, 5, 6, 7))
    )

def _is_ll_eo_solved(c):
    return all(c.eo[i] == 0 for i in (0, 1, 2, 3))

def _is_ll_co_solved(c):
    return all(c.co[i] == 0 for i in (0, 1, 2, 3))

def _is_ll_oll_solved(c):
    return _is_ll_eo_solved(c) and _is_ll_co_solved(c)

def _is_u_corners_solved_mod_auf(c):
    for auf in AUF_SEQS:
        t = c.apply_moves(auf)
        if all(t.cp[i] == i and t.co[i] == 0 for i in (0, 1, 2, 3)):
            return True
    return False

def _is_u_corners_perm_mod_auf(c):
    for auf in AUF_SEQS:
        t = c.apply_moves(auf)
        if all(t.cp[i] == i for i in (0, 1, 2, 3)):
            return True
    return False

def _is_u_cross_solved(c):
    return all(c.ep[i] == i and c.eo[i] == 0 for i in (0, 1, 2, 3))

def _is_u_fl_solved(c):
    return _is_u_cross_solved(c) and all(c.cp[i] == i and c.co[i] == 0 for i in (0, 1, 2, 3))

def _is_all_u_pos_mod_auf(c):
    for auf in AUF_SEQS:
        t = c.apply_moves(auf)
        if all(t.cp[i] == i for i in (0, 1, 2, 3)) and all(t.ep[i] == i for i in (0, 1, 2, 3)):
            return True
    return False

def _is_u_pos_and_co_mod_auf(c):
    for auf in AUF_SEQS:
        t = c.apply_moves(auf)
        if (
            all(t.cp[i] == i and t.co[i] == 0 for i in (0, 1, 2, 3))
            and all(t.ep[i] == i for i in (0, 1, 2, 3))
        ):
            return True
    return False

def _is_petrus_2x2x2_solved(c):
    return c.cp[6] == 6 and c.co[6] == 0 and all(c.ep[i] == i and c.eo[i] == 0 for i in (6, 7, 10))

def _is_petrus_2x2x3_solved(c):
    return (
        _is_petrus_2x2x2_solved(c)
        and c.cp[5] == 5 and c.co[5] == 0
        and c.ep[5] == 5 and c.eo[5] == 0
        and c.ep[9] == 9 and c.eo[9] == 0
    )

def _is_mehta_fb_solved(c):
    return (
        all(c.ep[i] == i and c.eo[i] == 0 for i in (5, 6, 7))
        and all(c.cp[i] == i and c.co[i] == 0 for i in (5, 6))
    )

def _is_mehta_3qb_solved(c):
    return _is_mehta_fb_solved(c) and all(c.ep[i] == i and c.eo[i] == 0 for i in (9, 10, 11))

def _is_mehta_eole_solved(c):
    return _is_mehta_3qb_solved(c) and c.ep[8] == 8 and c.eo[8] == 0 and not any(c.eo)

def _is_mehta_6co_solved(c):
    return _is_mehta_eole_solved(c) and all(c.co[i] == 0 for i in (0, 1, 2, 3, 4, 7))

def _is_mehta_6cp_solved(c):
    if not (_is_mehta_6co_solved(c) and c.cp[4] == 4 and c.cp[7] == 7):
        return False
    return _is_u_corners_solved_mod_auf(c)

def _is_all_corners_solved(c):
    return all(c.cp[i] == i and c.co[i] == 0 for i in range(8))

def _is_cf_lr_solved(c):
    return _is_all_corners_solved(c) and all(c.ep[i] == i and c.eo[i] == 0 for i in (0, 2, 4, 6, 8, 9, 10, 11))

def _is_all_edges_solved(c):
    return all(c.ep[i] == i and c.eo[i] == 0 for i in range(12))

def _method_uses_top_first(method_profile):
    """Return True if the first non-custom stage in method_profile is marked top_first (e.g. Don Taylor 1980)."""
    for st in method_profile.get("stages", []):
        sid = st.get("stage_id", "")
        if sid == "custom_moves":
            continue
        sd = STAGE_DEFS.get(sid)
        return bool(sd and sd.get("top_first"))
    return False


# Stage Registry — declarative & easy to extend with new methods later!
# Each stage defines:
#   name, category, description, requires (set of piece groups), provides (set), disturbs (set),
#   has_search (bool), default_alg_set (str or ""), default_mode ("search_only"|"algs_first"|"algs_only"),
#   goal_fn, mask_key_fn (for alg-pool BFS/matching), preserve_fn, allow_post_auf (bool)

STAGE_DEFS = {
    "cross": {
        "id": "cross", "name": "Cross (D-Edges)", "category": "CFOP / Beginner",
        "desc": "Solves the 4 bottom (D) cross edges.",
        "requires": set(), "provides": {"cross"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)),
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: tuple(_find_edge_pos_ori(c, i) for i in (4, 5, 6, 7)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "fl_corners": {
        "id": "fl_corners", "name": "First Layer Corners (LBL)", "category": "Beginner",
        "desc": "Solves the 4 bottom corners while preserving the Cross.",
        "requires": {"cross"}, "provides": {"cross", "fl"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "lbl_fl_corners", "default_mode": "algs_first",
        "goal_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)) and all(c.cp[i] == i and c.co[i] == 0 for i in (4, 5, 6, 7)),
        "preserve_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)),
        "mask_key_fn": lambda c: (tuple(_find_corner_pos_ori(c, i) for i in (4, 5, 6, 7)),),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "ml_edges": {
        "id": "ml_edges", "name": "Middle Layer Edges (LBL)", "category": "Beginner",
        "desc": "Solves the 4 middle-layer edges while preserving First Layer.",
        "requires": {"fl"}, "provides": {"cross", "fl", "f2l"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "lbl_ml_edges", "default_mode": "algs_first",
        "goal_fn": _is_f2l_solved,
        "preserve_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)) and all(c.cp[i] == i and c.co[i] == 0 for i in (4, 5, 6, 7)),
        "mask_key_fn": lambda c: tuple(_find_edge_pos_ori(c, i) for i in (8, 9, 10, 11)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "f2l": {
        "id": "f2l", "name": "F2L (4 Corner-Edge Pairs)", "category": "CFOP",
        "desc": "Solves all 4 First-Two-Layer pairs while preserving the Cross.",
        "requires": {"cross"}, "provides": {"cross", "fl", "f2l"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_f2l_solved,
        "preserve_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)),
        "mask_key_fn": lambda c: (c.cp[4:], c.co[4:], c.ep[4:], c.eo[4:]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "roux_fb": {
        "id": "roux_fb", "name": "Roux First Block (1x2x3 Left)", "category": "Roux",
        "desc": "Builds the 1x2x3 block on the Left face (DL, BL, FL, DBL, DLF).",
        "requires": set(), "provides": {"roux_fb"}, "disturbs": {"cross", "f2l", "eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (6, 9, 10)) and all(c.cp[i] == i and c.co[i] == 0 for i in (5, 6)),
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.ep[6], c.eo[6], c.ep[9], c.eo[9], c.ep[10], c.eo[10], c.cp[5], c.co[5], c.cp[6], c.co[6]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "roux_sb": {
        "id": "roux_sb", "name": "Roux Second Block (1x2x3 Right)", "category": "Roux",
        "desc": "Builds the 1x2x3 block on Right using <R, U, r, M>, preserving First Block.",
        "requires": {"roux_fb"}, "provides": {"roux_fb", "roux_sb"}, "disturbs": {"eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_roux_blocks_solved,
        "preserve_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (6, 9, 10)) and all(c.cp[i] == i and c.co[i] == 0 for i in (5, 6)),
        "mask_key_fn": lambda c: (c.ep[4], c.eo[4], c.ep[8], c.eo[8], c.ep[11], c.eo[11], c.cp[4], c.co[4], c.cp[7], c.co[7]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "zz_eoline": {
        "id": "zz_eoline", "name": "ZZ EOLine (All EO + DF/DB)", "category": "ZZ",
        "desc": "Orients all 12 edges and places the DF and DB line edges.",
        "requires": set(), "provides": {"eo", "zz_line"}, "disturbs": {"cross", "f2l", "roux_fb", "roux_sb"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: not any(c.eo) and c.ep[5] == 5 and c.ep[7] == 7,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.eo, _find_edge_pos_ori(c, 5), _find_edge_pos_ori(c, 7)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "zz_eocross": {
        "id": "zz_eocross", "name": "ZZ EOCross (All EO + D-Cross)", "category": "ZZ",
        "desc": "Orients all 12 edges and solves all 4 bottom cross edges.",
        "requires": set(), "provides": {"eo", "zz_line", "cross"}, "disturbs": {"f2l", "roux_fb", "roux_sb"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: not any(c.eo) and all(c.ep[i] == i for i in (4, 5, 6, 7)),
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.eo, tuple(_find_edge_pos_ori(c, i) for i in (4, 5, 6, 7))),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "zz_f2l": {
        "id": "zz_f2l", "name": "ZZ F2L (<R, U, L> EO-Preserving)", "category": "ZZ",
        "desc": "Solves full F2L using <R, U, L> while preserving edge orientation.",
        "requires": {"eo", "zz_line"}, "provides": {"eo", "cross", "fl", "f2l", "ll_eo"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: _is_f2l_solved(c) and not any(c.eo),
        "preserve_fn": lambda c: not any(c.eo) and c.ep[5] == 5 and c.ep[7] == 7,
        "mask_key_fn": lambda c: (c.cp[4:], c.co[4:], c.ep[4:], c.eo),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "oll_eo": {
        "id": "oll_eo", "name": "LL Edge Orientation (Top Cross)", "category": "Beginner / 2-Look",
        "desc": "Orients the 4 U-layer edges using user algorithms (e.g. F R U R' U' F').",
        "requires": {"f2l"}, "provides": {"ll_eo"}, "disturbs": {"oll", "pll"},
        "has_search": False, "default_alg_set": "lbl_ll_eo", "default_mode": "algs_only",
        "goal_fn": _is_ll_eo_solved,
        "preserve_fn": _is_f2l_solved,
        "mask_key_fn": lambda c: c.eo[:4],
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "ocll": {
        "id": "ocll", "name": "OCLL (Orient LL Corners)", "category": "ZZ / 2-Look / Beginner",
        "desc": "Orients the 4 U-layer corners while preserving U-edge orientation.",
        "requires": {"f2l", "ll_eo"}, "provides": {"ll_eo", "oll"}, "disturbs": {"pll"},
        "has_search": False, "default_alg_set": "zz_ocll", "default_mode": "algs_only",
        "goal_fn": _is_ll_oll_solved,
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_eo_solved(c),
        "mask_key_fn": lambda c: (c.co[:4], c.eo[:4]),
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "oll": {
        "id": "oll", "name": "OLL (Orient Last Layer)", "category": "CFOP",
        "desc": "Orients all 8 Last Layer pieces (supports 1-Look Full OLL or 2-Look chaining).",
        "requires": {"f2l"}, "provides": {"ll_eo", "oll"}, "disturbs": {"pll"},
        "has_search": False, "default_alg_set": "cfop_full_oll", "default_mode": "algs_only",
        "goal_fn": _is_ll_oll_solved,
        "preserve_fn": _is_f2l_solved,
        "mask_key_fn": lambda c: (c.co[:4], c.eo[:4]),
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "cpll": {
        "id": "cpll", "name": "CPLL (Permute LL Corners)", "category": "Beginner / 2-Look",
        "desc": "Permutes U-layer corners while keeping Last Layer oriented.",
        "requires": {"f2l", "oll"}, "provides": {"ll_corners"}, "disturbs": {"pll"},
        "has_search": False, "default_alg_set": "lbl_ll_cpll", "default_mode": "algs_only",
        "goal_fn": lambda c: _is_ll_oll_solved(c) and _is_u_corners_solved_mod_auf(c),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_oll_solved(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.co[:4], c.eo[:4]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "epll": {
        "id": "epll", "name": "EPLL (Permute LL Edges + AUF)", "category": "ZZ / 2-Look / Beginner",
        "desc": "Permutes U-layer edges and aligns AUF to finish the cube.",
        "requires": {"f2l", "oll", "ll_corners"}, "provides": {"pll", "solved"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "zz_epll", "default_mode": "algs_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_oll_solved(c) and _is_u_corners_solved_mod_auf(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.ep[:4]),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "pll": {
        "id": "pll", "name": "PLL (Permute Last Layer + AUF)", "category": "CFOP",
        "desc": "Permutes all Last Layer pieces and applies final AUF (1-Look or 2-Look).",
        "requires": {"f2l", "oll"}, "provides": {"ll_corners", "pll", "solved"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "cfop_pll_standard", "default_mode": "algs_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_oll_solved(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.ep[:4]),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "cmll": {
        "id": "cmll", "name": "Roux CMLL (Corners of LL, Ignore M)", "category": "Roux",
        "desc": "Orients & permutes U-layer corners without needing to preserve the M-slice.",
        "requires": {"roux_fb", "roux_sb"}, "provides": {"cmll"}, "disturbs": {"f2l", "cross", "eo", "ll_eo", "oll"},
        "has_search": False, "default_alg_set": "roux_full_cmll_kian", "default_mode": "algs_only",
        "goal_fn": _is_u_corners_solved_mod_auf,
        "preserve_fn": _is_roux_blocks_solved,
        "mask_key_fn": lambda c: (c.cp[:4], c.co[:4]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "roux_lse": {
        "id": "roux_lse", "name": "Roux LSE (Last Six Edges <M, U>)", "category": "Roux",
        "desc": "Solves 4a EO, 4b UL/UR, and 4c L4E + centers using <M, U>.",
        "requires": {"roux_fb", "roux_sb", "cmll"}, "provides": {"solved"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "roux_lse", "default_mode": "algs_first",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda c: _is_roux_blocks_solved(c) and _is_u_corners_solved_mod_auf(c),
        "mask_key_fn": lambda c: (c.ep, c.eo, c.ct),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "coll": {
        "id": "coll", "name": "ZZ COLL (Corners of LL, Preserve EO)", "category": "ZZ",
        "desc": "Solves U-layer corners while preserving F2L and U-edge orientation.",
        "requires": {"f2l", "ll_eo"}, "provides": {"ll_eo", "oll", "ll_corners"}, "disturbs": {"pll"},
        "has_search": False, "default_alg_set": "zz_coll_phil", "default_mode": "algs_only",
        "goal_fn": lambda c: _is_ll_oll_solved(c) and _is_u_corners_solved_mod_auf(c),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_eo_solved(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.co[:4], c.eo[:4]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "zbll": {
        "id": "zbll", "name": "ZZ ZBLL (Full LL with EO Done)", "category": "ZZ",
        "desc": "Solves the entire Last Layer in 1 look when edges are oriented (or chains pool).",
        "requires": {"f2l", "ll_eo"}, "provides": {"oll", "ll_corners", "pll", "solved"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "zz_zbll_starter", "default_mode": "algs_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_eo_solved(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.co[:4], c.ep[:4], c.eo[:4]),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "custom_macro": {
        "id": "custom_macro", "name": "Custom Macro Pool (Full Cube Goal)", "category": "Custom",
        "desc": "Searches strictly using your selected algorithm set + AUF to solve the cube.",
        "requires": set(), "provides": {"solved"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "basics_triggers", "default_mode": "algs_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.cp, c.co, c.ep, c.eo),
        "allow_post_auf": True, "max_alg_depth": 3,
    },
    "u_cross": {
        "id": "u_cross", "name": "Top-Layer Cross (U-Edges)", "category": "Classic (Don Taylor)",
        "desc": "Solves the 4 top (U) cross edges first (Don Taylor Step 1; honors top-first orientation).",
        "requires": set(), "provides": {"u_cross"}, "disturbs": set(), "top_first": True,
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_u_cross_solved,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: tuple(_find_edge_pos_ori(c, i) for i in (0, 1, 2, 3)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "u_fl_corners": {
        "id": "u_fl_corners", "name": "Top-Layer Corners (Don Taylor Step 2)", "category": "Classic (Don Taylor)",
        "desc": "Solves the 4 top (U) corners preserving the top cross using ADF + user algorithms.",
        "requires": {"u_cross"}, "provides": {"u_cross", "u_fl"}, "disturbs": set(), "top_first": True,
        "has_search": True, "default_alg_set": "dt1980_u_corners", "default_mode": "algs_first",
        "goal_fn": _is_u_fl_solved,
        "preserve_fn": _is_u_cross_solved,
        "mask_key_fn": lambda c: tuple(_find_corner_pos_ori(c, i) for i in (0, 1, 2, 3)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "ll_cpos": {
        "id": "ll_cpos", "name": "LL Corner Positions (Ignore Ori)", "category": "Classic (Don Taylor)",
        "desc": "Permutes all 4 Last Layer corners into home slots ignoring orientation (Don Taylor Step 4a).",
        "requires": {"f2l"}, "provides": {"ll_cpos"}, "disturbs": {"oll", "pll"},
        "has_search": False, "default_alg_set": "dt1980_ll_cpos", "default_mode": "algs_only",
        "goal_fn": _is_u_corners_perm_mod_auf,
        "preserve_fn": _is_f2l_solved,
        "mask_key_fn": lambda c: c.cp[:4],
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "ll_epos": {
        "id": "ll_epos", "name": "LL Edge Positions (Preserve Corner Pos)", "category": "Classic (Don Taylor)",
        "desc": "Permutes all 4 Last Layer edges preserving corner positions, ignoring orientation (Step 4b).",
        "requires": {"f2l", "ll_cpos"}, "provides": {"ll_cpos", "ll_epos"}, "disturbs": {"oll", "pll"},
        "has_search": False, "default_alg_set": "dt1980_ll_epos", "default_mode": "algs_only",
        "goal_fn": _is_all_u_pos_mod_auf,
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_u_corners_perm_mod_auf(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.ep[:4]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "ll_ctwist": {
        "id": "ll_ctwist", "name": "LL Corner Twirl (Pure Orientation)", "category": "Classic (Don Taylor)",
        "desc": "Twists Last Layer corners in place while preserving F2L and all piece positions (Step 5a).",
        "requires": {"f2l", "ll_cpos", "ll_epos"}, "provides": {"ll_ctwist"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "dt1980_ll_ctwist", "default_mode": "algs_only",
        "goal_fn": _is_u_pos_and_co_mod_auf,
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_all_u_pos_mod_auf(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.co[:4]),
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "ll_eflip": {
        "id": "ll_eflip", "name": "LL Edge Flip (Pure Orientation + AUF)", "category": "Classic (Don Taylor)",
        "desc": "Flips Last Layer edges in place and aligns AUF to finish the cube (Step 5b).",
        "requires": {"f2l", "ll_cpos", "ll_epos", "ll_ctwist"}, "provides": {"solved"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "dt1980_ll_eflip", "default_mode": "algs_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_u_pos_and_co_mod_auf(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.eo[:4]),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "petrus_2x2x2": {
        "id": "petrus_2x2x2", "name": "Petrus 2x2x2 Block (DBL)", "category": "Petrus",
        "desc": "Builds the 2x2x2 corner-edge block in back-bottom-left (DBL, DL, DB, BL).",
        "requires": set(), "provides": {"petrus_222"}, "disturbs": {"cross", "f2l", "eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_petrus_2x2x2_solved,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.cp[6], c.co[6], c.ep[6], c.eo[6], c.ep[7], c.eo[7], c.ep[10], c.eo[10]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "petrus_2x2x3": {
        "id": "petrus_2x2x3", "name": "Petrus 2x2x3 Block (Left)", "category": "Petrus",
        "desc": "Expands the DBL 2x2x2 block into a 2x2x3 block on the Left (+ DF, FL, DLF).",
        "requires": {"petrus_222"}, "provides": {"petrus_222", "petrus_223"}, "disturbs": {"eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_petrus_2x2x3_solved,
        "preserve_fn": _is_petrus_2x2x2_solved,
        "mask_key_fn": lambda c: (c.cp[5], c.co[5], c.ep[5], c.eo[5], c.ep[9], c.eo[9]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "petrus_eo": {
        "id": "petrus_eo", "name": "Petrus Edge Orientation (EO)", "category": "Petrus",
        "desc": "Orients all 7 remaining bad edges while preserving the 2x2x3 block.",
        "requires": {"petrus_223"}, "provides": {"petrus_223", "eo"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: _is_petrus_2x2x3_solved(c) and not any(c.eo),
        "preserve_fn": _is_petrus_2x2x3_solved,
        "mask_key_fn": lambda c: c.eo,
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "petrus_f2l": {
        "id": "petrus_f2l", "name": "Petrus Finish F2L (<R, U>)", "category": "Petrus",
        "desc": "Completes DR + BR + FR strictly in <R, U>, preserving 2x2x3 and all edge orientations.",
        "requires": {"petrus_223", "eo"}, "provides": {"cross", "fl", "f2l", "eo", "ll_eo"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: _is_f2l_solved(c) and not any(c.eo),
        "preserve_fn": lambda c: _is_petrus_2x2x3_solved(c) and not any(c.eo),
        "mask_key_fn": lambda c: (c.cp[4], c.co[4], c.cp[7], c.co[7], c.ep[4], c.ep[8], c.ep[11]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "mehta_fb": {
        "id": "mehta_fb", "name": "Mehta First Block (1x2x3 on D)", "category": "Mehta",
        "desc": "Builds the 1x2x3 First Block on D-Left (DL, DF, DB, DLF, DBL).",
        "requires": set(), "provides": {"mehta_fb"}, "disturbs": {"cross", "f2l", "eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_mehta_fb_solved,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.ep[5], c.ep[6], c.ep[7], c.cp[5], c.cp[6]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "mehta_3qb": {
        "id": "mehta_3qb", "name": "Mehta 3QB (3/4 E-Slice Belt)", "category": "Mehta",
        "desc": "Solves 3 of the 4 E-slice belt edges (BL, FL, BR) while preserving Mehta First Block.",
        "requires": {"mehta_fb"}, "provides": {"mehta_fb", "mehta_3qb"}, "disturbs": {"eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_mehta_3qb_solved,
        "preserve_fn": _is_mehta_fb_solved,
        "mask_key_fn": lambda c: (c.ep[9], c.eo[9], c.ep[10], c.eo[10], c.ep[11], c.eo[11]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "mehta_eole": {
        "id": "mehta_eole", "name": "Mehta EOLE (Finish Belt + All EO)", "category": "Mehta",
        "desc": "Places the final belt edge (FR) and orients all remaining edges preserving FB + 3QB.",
        "requires": {"mehta_fb", "mehta_3qb"}, "provides": {"mehta_eole", "eo"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_mehta_eole_solved,
        "preserve_fn": _is_mehta_3qb_solved,
        "mask_key_fn": lambda c: (c.ep[8], c.eo),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "mehta_6co": {
        "id": "mehta_6co", "name": "Mehta 6CO (Orient All 6 Corners)", "category": "Mehta",
        "desc": "Orients all 6 remaining corners (U-layer + DFR/DRB) preserving FB, belt, and EO.",
        "requires": {"mehta_eole"}, "provides": {"mehta_6co"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "mehta_6co_core", "default_mode": "algs_first",
        "goal_fn": _is_mehta_6co_solved,
        "preserve_fn": _is_mehta_eole_solved,
        "mask_key_fn": lambda c: (c.co[0], c.co[1], c.co[2], c.co[3], c.co[4], c.co[7]),
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "mehta_6cp": {
        "id": "mehta_6cp", "name": "Mehta 6CP (Permute All 6 Corners)", "category": "Mehta",
        "desc": "Permutes DFR/DRB and all 4 U-corners preserving FB, belt, EO, and CO.",
        "requires": {"mehta_6co"}, "provides": {"mehta_6cp"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "mehta_6cp_core", "default_mode": "algs_first",
        "goal_fn": _is_mehta_6cp_solved,
        "preserve_fn": _is_mehta_6co_solved,
        "mask_key_fn": lambda c: (c.cp[0], c.cp[1], c.cp[2], c.cp[3], c.cp[4], c.cp[7]),
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "mehta_l5ep": {
        "id": "mehta_l5ep", "name": "Mehta L5EP (Last 5 Edges + AUF)", "category": "Mehta",
        "desc": "Permutes the last 5 oriented edges (UR, UF, UL, UB, DR) and AUF to finish the cube.",
        "requires": {"mehta_6cp"}, "provides": {"solved"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "mehta_l5ep_core", "default_mode": "algs_first",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": _is_mehta_6cp_solved,
        "mask_key_fn": lambda c: (c.cp[0], c.ep[0], c.ep[1], c.ep[2], c.ep[3], c.ep[4]),
        "allow_post_auf": True, "max_alg_depth": 3,
    },
    "cf_corners": {
        "id": "cf_corners", "name": "Corners-First: All 8 Corners", "category": "Corners-First",
        "desc": "Solves all 8 corners first (D-layer corners + 1-look CMLL for U-layer corners).",
        "requires": set(), "provides": {"cf_corners"}, "disturbs": {"cross", "f2l", "eo"},
        "has_search": True, "default_alg_set": "roux_full_cmll_kian", "default_mode": "algs_first",
        "goal_fn": _is_all_corners_solved,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.cp, c.co),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "cf_lr_edges": {
        "id": "cf_lr_edges", "name": "Corners-First: L & R Layer Edges", "category": "Corners-First",
        "desc": "Solves all 8 Left & Right layer edges using corner-preserving slice commutators.",
        "requires": {"cf_corners"}, "provides": {"cf_corners", "cf_lr"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_cf_lr_solved,
        "preserve_fn": _is_all_corners_solved,
        "mask_key_fn": lambda c: tuple((c.ep[i], c.eo[i]) for i in (0, 2, 4, 6, 8, 9, 10, 11)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "cf_mid_edges": {
        "id": "cf_mid_edges", "name": "Corners-First: M-Slice Edges & Centers", "category": "Corners-First",
        "desc": "Solves the final 4 M-slice edges (UF, UB, DF, DB) and M-centers preserving all corners & L/R edges.",
        "requires": {"cf_lr"}, "provides": {"solved"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": _is_cf_lr_solved,
        "mask_key_fn": lambda c: (c.ep[1], c.eo[1], c.ep[3], c.eo[3], c.ep[5], c.eo[5], c.ep[7], c.eo[7], c.ct[0]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "bld_op_edges": {
        "id": "bld_op_edges", "name": "Old Pochmann: Edges (UR Buffer + Speffz Memo)", "category": "Blindfolded (3BLD)",
        "desc": "Solves all 12 edges one-by-one from the UR buffer (T/Ja/Jb perms) and reports Speffz edge memo.",
        "requires": set(), "provides": {"bld_edges"}, "disturbs": {"cross", "f2l", "eo"},
        "has_search": True, "default_alg_set": "bld_op_core", "default_mode": "search_only",
        "goal_fn": _is_all_edges_solved,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.ep, c.eo),
        "allow_post_auf": False, "max_alg_depth": 1,
    },
    "bld_op_parity": {
        "id": "bld_op_parity", "name": "Old Pochmann: Parity Check (Ra Perm)", "category": "Blindfolded (3BLD)",
        "desc": "Applies Ra-perm when edge swaps were odd to fix URF<->UBR corners and stage UL<->UB for corners.",
        "requires": {"bld_edges"}, "provides": {"bld_parity"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "bld_op_core", "default_mode": "search_only",
        "goal_fn": lambda _c: True,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.cp, c.ep),
        "allow_post_auf": False, "max_alg_depth": 1,
    },
    "bld_op_corners": {
        "id": "bld_op_corners", "name": "Old Pochmann: Corners (ULB Buffer + Speffz Memo)", "category": "Blindfolded (3BLD)",
        "desc": "Solves all 8 corners one-by-one from the ULB buffer (Modified Y-perm) and reports Speffz corner memo.",
        "requires": {"bld_edges", "bld_parity"}, "provides": {"solved"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "bld_op_core", "default_mode": "search_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.cp, c.co),
        "allow_post_auf": False, "max_alg_depth": 1,
    },
    "custom_moves": {
        "id": "custom_moves", "name": "Custom Moves / Rotations", "category": "Custom",
        "desc": "Executes your exact custom move sequence and/or cube rotations (x, y, z) at this point in the pipeline.",
        "requires": set(), "provides": set(), "disturbs": set(),
        "has_search": False, "default_alg_set": "", "default_mode": "fixed_moves",
        "goal_fn": lambda _c: True,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.ct,),
        "allow_post_auf": False, "max_alg_depth": 1,
    },
}

STAGE_ORDER_FOR_UI = [
    "cross", "fl_corners", "ml_edges", "f2l",
    "u_cross", "u_fl_corners", "ll_cpos", "ll_epos", "ll_ctwist", "ll_eflip",
    "roux_fb", "roux_sb", "cmll", "roux_lse",
    "zz_eoline", "zz_eocross", "zz_f2l",
    "petrus_2x2x2", "petrus_2x2x3", "petrus_eo", "petrus_f2l",
    "mehta_fb", "mehta_3qb", "mehta_eole", "mehta_6co", "mehta_6cp", "mehta_l5ep",
    "cf_corners", "cf_lr_edges", "cf_mid_edges",
    "bld_op_edges", "bld_op_parity", "bld_op_corners",
    "oll_eo", "ocll", "oll", "cpll", "epll", "pll", "coll", "zbll",
    "custom_macro", "custom_moves",
]


def _make_stage(stage_id, alg_set_id=None, mode=None, max_depth=None, custom_name="", custom_moves=""):
    sd = STAGE_DEFS[stage_id]
    cfg = {
        "stage_id": stage_id,
        "alg_set_id": sd["default_alg_set"] if alg_set_id is None else alg_set_id,
        "mode": sd["default_mode"] if mode is None else mode,
        "max_depth": sd["max_alg_depth"] if max_depth is None else max_depth,
    }
    if stage_id == "custom_moves":
        cfg["custom_name"] = custom_name or "Custom Moves / Rotation"
        cfg["custom_moves"] = custom_moves
    return cfg


def build_builtin_methods():
    """Return built-in Method Profiles organized across Beginner, CFOP, Roux, and ZZ."""
    return [
        {
            "id": "beginner_lbl",
            "name": "Beginner: Layer-by-Layer (LBL)",
            "category": "Beginner",
            "locked": True,
            "desc": "Cross -> First Layer Corners -> Middle Layer Edges -> Top Cross -> Sune OCLL -> 2-Look CPLL -> EPLL.",
            "stages": [
                _make_stage("cross", "", "search_only"),
                _make_stage("fl_corners", "lbl_fl_corners", "algs_first"),
                _make_stage("ml_edges", "lbl_ml_edges", "algs_first"),
                _make_stage("oll_eo", "lbl_ll_eo", "algs_only", 3),
                _make_stage("ocll", "lbl_ll_ocll", "algs_only", 3),
                _make_stage("cpll", "lbl_ll_cpll", "algs_only", 2),
                _make_stage("epll", "lbl_ll_epll", "algs_only", 2),
            ],
        },
        {
            "id": "cfop_2look",
            "name": "CFOP: 2-Look OLL + 2-Look PLL",
            "category": "CFOP",
            "locked": True,
            "desc": "Cross -> F2L -> 2-Look OLL (10 algs) -> 2-Look PLL (6 algs).",
            "stages": [
                _make_stage("cross", "", "search_only"),
                _make_stage("f2l", "", "search_only"),
                _make_stage("oll", "cfop_2look_oll", "algs_only", 2),
                _make_stage("pll", "cfop_2look_pll", "algs_only", 2),
            ],
        },
        {
            "id": "cfop_full",
            "name": "CFOP: Full OLL (57) + Full PLL (21)",
            "category": "CFOP",
            "locked": True,
            "desc": "Cross -> F2L -> 1-Look Full OLL (57 algs) -> 1-Look Full PLL (21 algs).",
            "stages": [
                _make_stage("cross", "", "search_only"),
                _make_stage("f2l", "", "search_only"),
                _make_stage("oll", "cfop_full_oll", "algs_only", 2),
                _make_stage("pll", "cfop_pll_standard", "algs_only", 2),
            ],
        },
        {
            "id": "roux_2look",
            "name": "Roux: 2-Look CMLL + LSE",
            "category": "Roux",
            "locked": True,
            "desc": "First Block -> Second Block -> 2-Look CMLL (9 algs) -> LSE (<M, U>).",
            "stages": [
                _make_stage("roux_fb", "", "search_only"),
                _make_stage("roux_sb", "", "search_only"),
                _make_stage("cmll", "roux_2look_cmll", "algs_only", 2),
                _make_stage("roux_lse", "roux_lse", "algs_first"),
            ],
        },
        {
            "id": "roux_full",
            "name": "Roux: Full CMLL (42) + LSE",
            "category": "Roux",
            "locked": True,
            "desc": "First Block -> Second Block -> 1-Look Full CMLL (Kian Mansour, 42 algs) -> LSE.",
            "stages": [
                _make_stage("roux_fb", "", "search_only"),
                _make_stage("roux_sb", "", "search_only"),
                _make_stage("cmll", "roux_full_cmll_kian", "algs_only", 2),
                _make_stage("roux_lse", "roux_lse", "algs_first"),
            ],
        },
        {
            "id": "zz_ocll_epll",
            "name": "ZZ: EOLine + ZZF2L + OCLL + PLL",
            "category": "ZZ",
            "locked": True,
            "desc": "EOLine -> <R, U, L> ZZF2L -> OCLL (7 algs) -> Full PLL (21 algs).",
            "stages": [
                _make_stage("zz_eoline", "", "search_only"),
                _make_stage("zz_f2l", "", "search_only"),
                _make_stage("ocll", "zz_ocll", "algs_only", 2),
                _make_stage("pll", "cfop_pll_standard", "algs_only", 2),
            ],
        },
        {
            "id": "zz_coll_epll",
            "name": "ZZ: EOCross + ZZF2L + Full COLL + EPLL",
            "category": "ZZ",
            "locked": True,
            "desc": "EOCross -> <R, U, L> ZZF2L -> 1-Look Full COLL (40 algs) -> EPLL (4 algs).",
            "stages": [
                _make_stage("zz_eocross", "", "search_only"),
                _make_stage("zz_f2l", "", "search_only"),
                _make_stage("coll", "zz_coll_phil", "algs_only", 2),
                _make_stage("epll", "zz_epll", "algs_only", 2),
            ],
        },
        {
            "id": "don_taylor_1980",
            "name": "Classic: Don Taylor (1980 — Mastering Rubik's Cube)",
            "category": "Classic",
            "locked": True,
            "default_first_face": "blue",
            "desc": "1980 Top-First & Permute-First method: Top Cross -> Top Corners -> x2 Flip -> FL-Slot Middle Edges -> Permute Corners -> Permute Edges -> Pure Corner Twirl -> Pure Edge Flip.",
            "stages": [
                _make_stage("u_cross", "", "search_only"),
                _make_stage("u_fl_corners", "dt1980_u_corners", "algs_only"),
                _make_stage("custom_moves", custom_name="Turn Cube Upside Down (x2)", custom_moves="x2"),
                _make_stage("ml_edges", "dt1980_ml_edges_fl", "algs_only"),
                _make_stage("ll_cpos", "dt1980_ll_cpos", "algs_only", 2),
                _make_stage("ll_epos", "dt1980_ll_epos", "algs_only", 2),
                _make_stage("ll_ctwist", "dt1980_ll_ctwist", "algs_only", 3),
                _make_stage("ll_eflip", "dt1980_ll_eflip", "algs_only", 2),
            ],
        },
        {
            "id": "petrus_coll",
            "name": "Petrus: 2x2x2 -> 2x2x3 -> EO -> <R,U> F2L -> COLL + EPLL",
            "category": "Petrus",
            "locked": True,
            "desc": "Lars Petrus blockbuilding: 2x2x2 (DBL) -> 2x2x3 (Left) -> Edge Orientation -> <R, U> F2L -> COLL (40 algs) -> EPLL.",
            "stages": [
                _make_stage("petrus_2x2x2", "", "search_only"),
                _make_stage("petrus_2x2x3", "", "search_only"),
                _make_stage("petrus_eo", "", "search_only"),
                _make_stage("petrus_f2l", "", "search_only"),
                _make_stage("coll", "zz_coll_phil", "algs_only", 2),
                _make_stage("epll", "zz_epll", "algs_only", 2),
            ],
        },
        {
            "id": "mehta_os",
            "name": "Mehta: FB -> 3QB -> EOLE -> 6CO -> 6CP -> L5EP",
            "category": "Mehta",
            "locked": True,
            "desc": "Mehta-OS: 1x2x3 First Block on D -> 3/4 E-Belt -> EOLE -> 6CO -> 6CP -> L5EP.",
            "stages": [
                _make_stage("mehta_fb", "", "search_only"),
                _make_stage("mehta_3qb", "", "search_only"),
                _make_stage("mehta_eole", "", "search_only"),
                _make_stage("mehta_6co", "mehta_6co_core", "algs_first", 3),
                _make_stage("mehta_6cp", "mehta_6cp_core", "algs_first", 3),
                _make_stage("mehta_l5ep", "mehta_l5ep_core", "algs_first", 3),
            ],
        },
        {
            "id": "corners_first",
            "name": "Corners-First: 8 Corners -> L/R Edges -> M-Slice",
            "category": "Corners-First",
            "locked": True,
            "desc": "Classic Waterman-style Corners-First: Solve all 8 corners -> L & R layer edges -> Middle slice edges & centers.",
            "stages": [
                _make_stage("cf_corners", "roux_full_cmll_kian", "algs_first", 2),
                _make_stage("cf_lr_edges", "", "search_only"),
                _make_stage("cf_mid_edges", "", "search_only"),
            ],
        },
        {
            "id": "bld_old_pochmann",
            "name": "Blindfolded: Old Pochmann (3BLD + Speffz Memo)",
            "category": "Blindfolded",
            "locked": True,
            "default_first_face": "yellow",
            "desc": "Authentic 3BLD buffer solver: Edges from UR (T/Ja/Jb) -> Ra Parity -> Corners from ULB (Modified Y-perm) with Speffz letter-pair memo.",
            "stages": [
                _make_stage("bld_op_edges", "bld_op_core", "search_only"),
                _make_stage("bld_op_parity", "bld_op_core", "search_only"),
                _make_stage("bld_op_corners", "bld_op_core", "search_only"),
            ],
        },
    ]


BUILTIN_METHODS = build_builtin_methods()
METHOD_CATEGORIES = [
    "All", "Beginner", "Classic", "CFOP", "Roux", "ZZ",
    "Petrus", "Mehta", "Corners-First", "Blindfolded", "Custom / Hybrid",
]


def check_pipeline_compatibility(stages):
    """Validate stage ordering & piece-preservation dependencies. Returns list of warning strings."""
    warnings = []
    if not stages:
        return ["Pipeline has no stages."]

    solved_props = set()
    # Note: F2L implies Roux FB + SB; x2/z2 flips swap top-layer (u_cross/u_fl) <-> bottom-layer (cross/fl)!
    def _expand(props):
        p = set(props)
        if "f2l" in p:
            p.update({"cross", "fl", "roux_fb", "roux_sb"})
        if "pll" in p or "solved" in p:
            p.update({"ll_corners"})
        return p

    for idx, st_cfg in enumerate(stages, start=1):
        sid = st_cfg.get("stage_id", "")
        sd = STAGE_DEFS.get(sid)
        if not sd:
            warnings.append(f"Stage {idx}: Unknown stage '{sid}'.")
            continue
        if sid == "custom_moves":
            raw_m = (st_cfg.get("custom_moves") or "").strip()
            toks, bad = parse_moves(raw_m)
            cname = st_cfg.get("custom_name") or sd["name"]
            if not toks:
                warnings.append(f"Stage {idx} ({cname}) has no valid moves or cube rotations configured.")
            elif bad:
                warnings.append(f"Stage {idx} ({cname}) contains unrecognized tokens: {' '.join(bad)}.")
            else:
                # Track pure U<->D 180-degree flips (e.g. Don Taylor's x2 step flipping Top Layer to Bottom Layer)
                if all(b in ("x", "y", "z") for b, _m in toks):
                    rot_st = SOLVED_CUBE.apply_moves(toks)
                    if rot_st.ct[0] == 3 and rot_st.ct[3] == 0:
                        new_p = set(solved_props)
                        for a, b in (("u_cross", "cross"), ("u_fl", "fl")):
                            has_a = a in solved_props
                            has_b = b in solved_props
                            new_p.discard(a)
                            new_p.discard(b)
                            if has_a:
                                new_p.add(b)
                            if has_b:
                                new_p.add(a)
                        solved_props = new_p
            continue
        avail = _expand(solved_props)
        missing = sd["requires"] - avail
        if missing:
            pretty = ", ".join(sorted(missing))
            warnings.append(
                f"Stage {idx} ({sd['name']}) expects [{pretty}] to already be solved."
            )
        if st_cfg.get("mode") == "algs_only" and not st_cfg.get("alg_set_id"):
            warnings.append(
                f"Stage {idx} ({sd['name']}) is set to 'User Algs Only' with no algorithm set selected."
            )
        if not sd["has_search"] and st_cfg.get("mode") == "search_only":
            warnings.append(
                f"Stage {idx} ({sd['name']}) is an algorithm-driven stage and needs an algorithm set."
            )
        solved_props = (solved_props - sd["disturbs"]) | sd["provides"]

    if "solved" not in solved_props:
        warnings.append(
            "Pipeline does not end with a finishing stage (PLL, EPLL, Roux LSE, ZBLL, LL Edge Flip, "
            "Mehta L5EP, Corners-First M-Slice, Old Pochmann Corners, or Custom Macro); "
            "cube may finish partially solved."
        )
    return warnings


# ==============================================================================
# SECTION 6: Universal Algorithm Matcher (1-Look + Multi-Look BFS) & MethodSolver
# ==============================================================================

def _prepare_alg_entries(algs_list, allow_center_norm=True):
    """Parse [(name, alg_str), ...] into normalized executable entries."""
    entries = []
    for name, raw_alg in algs_list:
        toks, _inv = parse_moves(raw_alg)
        if not toks:
            continue
        eff = SOLVED_CUBE.apply_moves(toks)
        rot_fix = []
        if allow_center_norm and eff.ct != (0, 1, 2, 3, 4, 5):
            eff, rot_fix = eff.normalize_centers()
        full_toks = toks + rot_fix
        entries.append((name, full_toks, eff))
    return entries


def _solve_with_alg_pool(cube, stage_def, algs_list, max_depth=2, allow_override=False):
    """
    Universal 1-Look & Multi-Look solver over ANY user-defined algorithm set!
    Uses BFS over (pre_AUF + alg) steps in the stage's masked quotient space, automatically
    recognizing every algorithm's effect without hardcoded pattern tables.
    Returns (ok, moves, labels_list).
    """
    c, norm_rot = cube.normalize_centers()
    goal_fn = stage_def["goal_fn"]
    preserve_fn = stage_def["preserve_fn"]
    mask_key_fn = stage_def["mask_key_fn"]
    allow_post_auf = stage_def["allow_post_auf"]

    def _check_goal_with_auf(st):
        if goal_fn(st):
            return []
        if allow_post_auf:
            for auf in AUF_SEQS[1:]:
                if goal_fn(st.apply_moves(auf)):
                    return auf
        return None

    # Already solved?
    g0 = _check_goal_with_auf(c)
    if g0 is not None:
        return True, simplify_moves(norm_rot + g0), ["Skip (Already Solved)"]

    entries = _prepare_alg_entries(algs_list, allow_center_norm=True)
    if not entries:
        return False, list(norm_rot), ["No algorithms in set"]

    # Filter entries that preserve stage prerequisites (unless user enabled override)
    usable = []
    for name, toks, eff_cube in entries:
        # Check if applying toks to solved cube preserves prerequisites
        if allow_override or preserve_fn(eff_cube):
            usable.append((name, toks))
    if not usable and allow_override:
        usable = [(n, t) for n, t, _e in entries]
    if not usable:
        return False, list(norm_rot), ["No algorithms preserve prior stages"]

    # Precompute action list: (pre_auf, alg_name, combined_toks)
    # To keep BFS lightning fast, test depth 1 first, then depth 2..max_depth with state deduplication
    # Depth 1 (exact 1-look check — O(4 * len(usable)))
    best_d1 = None
    for name, toks in usable:
        for pre in AUF_SEQS:
            cand = pre + toks
            nxt = c.apply_moves(cand)
            post = _check_goal_with_auf(nxt)
            if post is not None:
                if not allow_override and not preserve_fn(nxt.apply_moves(post)):
                    continue
                full = simplify_moves(norm_rot + cand + post)
                if best_d1 is None or len(full) < len(best_d1[0]):
                    best_d1 = (full, [name])
    if best_d1 is not None:
        return True, best_d1[0], best_d1[1]

    if max_depth <= 1:
        return False, list(norm_rot), ["Not matched (1-Look)"]

    # Depth 2..max_depth BFS in masked quotient space (handles 2-Look OLL, 2-Look PLL,
    # 2-Look CMLL, Sune-only Beginner OCLL, custom macro pools, etc.!)
    # Guard node expansion so huge custom pools stay snappy (<150ms)
    max_nodes = 4500
    visited = {mask_key_fn(c)}
    q = deque([(c, [], [], 0)])
    expanded = 0

    while q and expanded < max_nodes:
        cur, path_moves, path_names, depth = q.popleft()
        if depth >= max_depth:
            continue
        expanded += 1

        for name, toks in usable:
            for pre in AUF_SEQS:
                cand = pre + toks
                nxt = cur.apply_moves(cand)
                post = _check_goal_with_auf(nxt)
                if post is not None:
                    if not allow_override and not preserve_fn(nxt.apply_moves(post)):
                        continue
                    full = simplify_moves(norm_rot + path_moves + cand + post)
                    return True, full, path_names + [name]
                if depth + 1 < max_depth:
                    mk = mask_key_fn(nxt)
                    if mk not in visited:
                        visited.add(mk)
                        q.append((nxt, path_moves + cand, path_names + [name], depth + 1))

    return False, list(norm_rot), [f"No match within depth {max_depth}"]


def compute_alg_set_coverage(stage_id, algs_list):
    """
    Estimate how many canonical cases an algorithm set covers for OLL/PLL/CMLL/COLL/OCLL/EPLL
    via automatic inverse-signature indexing! Returns human-readable summary string.
    """
    entries = _prepare_alg_entries(algs_list, allow_center_norm=True)
    if not entries:
        return "0 algorithms"

    sd = STAGE_DEFS.get(stage_id)
    if not sd:
        return f"{len(entries)} algorithm(s)"

    # Count distinct non-trivial case signatures (canonicalized across 4 pre-AUFs)
    unique_cases = set()
    preserve_fn = sd["preserve_fn"]
    mask_key_fn = sd["mask_key_fn"]
    goal_fn = sd["goal_fn"]
    non_preserving = 0

    for _name, toks, eff in entries:
        if not preserve_fn(eff):
            non_preserving += 1
        inv_toks = invert_moves(toks)
        case_cube = SOLVED_CUBE.apply_moves(inv_toks)
        if goal_fn(case_cube):
            continue
        # Canonicalize across 4 U-rotations (pre-AUF equivalence)
        sigs = []
        for auf in AUF_SEQS:
            # For PLL/COLL/CMLL also conjugate by post-AUF for true case equivalence
            t = case_cube.apply_moves(auf)
            sigs.append(mask_key_fn(t))
        unique_cases.add(min(sigs))

    targets = {
        "oll": 57, "pll": 21, "cmll": 42, "coll": 40, "ocll": 7, "epll": 4, "oll_eo": 3,
        "ll_cpos": 4, "ll_epos": 4, "ll_ctwist": 26, "ll_eflip": 3,
    }
    tgt = targets.get(stage_id)
    msg = f"{len(entries)} algs • {len(unique_cases)} unique case(s)"
    if tgt:
        msg += f" / {tgt}"
    if non_preserving:
        msg += f" ({non_preserving} disturb prior stage)"
    return msg


def _frame_inv_for_ct(ct_tuple):
    """Return inverse FastCube3 rotation state R_inv such that R_inv * R_fwd == SOLVED for ct_tuple."""
    norm_toks = CENTER_NORM_TABLE.get(ct_tuple, [])
    return SOLVED_CUBE.apply_moves(norm_toks)


class MethodSolver:
    """Executes any Method Profile (list of stages) on a 3x3x3 scramble and returns rich results."""

    def __init__(self, alg_sets_dict):
        self.alg_sets = alg_sets_dict  # {set_id: {"name": ..., "algs": [(n, a), ...]}}

    def get_algs_for_stage(self, stage_cfg):
        sid = stage_cfg.get("alg_set_id", "")
        if sid and sid in self.alg_sets:
            return list(self.alg_sets[sid].get("algs", []))
        return []

    def solve_stage(self, cube, stage_cfg, allow_override=False, frame_state=None):
        """Solve one stage relative to the current working orientation frame_state."""
        t0 = time.perf_counter()
        stage_id = stage_cfg["stage_id"]
        sd = STAGE_DEFS[stage_id]
        mode = stage_cfg.get("mode", sd["default_mode"])
        max_depth = int(stage_cfg.get("max_depth", sd["max_alg_depth"]))
        algs = self.get_algs_for_stage(stage_cfg)
        f_state = frame_state if frame_state is not None else SOLVED_CUBE

        # Custom fixed moves & cube rotations step (executed directly on physical cube, updates frame on x/y/z)
        if stage_id == "custom_moves":
            raw_m = (stage_cfg.get("custom_moves") or "").strip()
            cname = (stage_cfg.get("custom_name") or sd["name"]).strip() or sd["name"]
            toks, bad = parse_moves(raw_m)
            next_cube = cube.apply_moves(toks)
            rot_only = [t for t in toks if t[0] in ("x", "y", "z")]
            next_frame = f_state.apply_moves(rot_only) if rot_only else f_state
            ok = bool(toks) and not bad
            if not toks:
                lbls = ["Empty custom sequence"]
            elif bad:
                lbls = [f"Ignored invalid: {' '.join(bad)}"]
            else:
                lbls = [f"Custom ({len(toks)} token{'s' if len(toks) != 1 else ''})"]
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return {
                "stage_id": stage_id,
                "stage_name": cname,
                "mode": "fixed_moves",
                "alg_set_name": format_moves(toks) if toks else "(Empty)",
                "ok": ok,
                "moves": toks,
                "moves_str": format_moves(toks),
                "htm": count_htm(toks),
                "stm": count_stm(toks),
                "labels": lbls,
                "label_str": " + ".join(lbls),
                "time_ms": round(dt_ms, 2),
                "next_cube": next_cube,
                "next_frame": next_frame,
            }

        # Project physical cube into current working orientation frame: local_cube = frame_inv * cube
        frame_inv = _frame_inv_for_ct(f_state.ct)
        local_cube = _compose_cubes(frame_inv, cube) if f_state.ct != (0, 1, 2, 3, 4, 5) else cube

        moves = []
        labels = []
        ok = False
        used_fallback = False

        # Specialized intuitive/hybrid stages that support user algs at every sub-step
        if stage_id == "f2l":
            if mode == "algs_only":
                moves, subs, ok = _solve_f2l_search(local_cube, zz_rul_only=False, user_algs=algs, strict_user=True)
                labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved (User Algs Only)"])
            elif mode == "algs_first" and algs:
                moves, subs, ok = _solve_f2l_search(local_cube, zz_rul_only=False, user_algs=algs, strict_user=False)
                labels = [lbl for lbl, _m in subs] or ["Skip"]
            else:
                moves, subs, ok = _solve_f2l_search(local_cube, zz_rul_only=False)
                labels = [lbl for lbl, _m in subs] or ["Skip"]

        elif stage_id == "fl_corners":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_fl_corners_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "u_fl_corners":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_u_fl_corners_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "ml_edges":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_ml_edges_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "zz_f2l":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_zz_f2l_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "petrus_f2l":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_petrus_f2l_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "mehta_3qb":
            moves, subs, ok = _solve_mehta_3qb_search(local_cube)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "cf_corners":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_cf_corners_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "cf_lr_edges":
            moves, subs, ok = _solve_cf_lr_edges_search(local_cube)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "bld_op_edges":
            moves, labels, ok = _solve_bld_op_edges(local_cube)

        elif stage_id == "bld_op_parity":
            moves, labels, ok = _solve_bld_op_parity(local_cube)

        elif stage_id == "bld_op_corners":
            moves, labels, ok = _solve_bld_op_corners(local_cube)

        elif stage_id == "roux_lse":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_roux_lse_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        else:
            # General pipeline: Try User Algs first if mode is algs_only or algs_first
            if mode in ("algs_only", "algs_first") and algs:
                ok, moves, labels = _solve_with_alg_pool(
                    local_cube, sd, algs, max_depth=max_depth, allow_override=allow_override
                )

            # Fallback to fast search if stage supports search and not yet solved
            if not ok and mode != "algs_only" and sd["has_search"]:
                used_fallback = bool(algs and mode == "algs_first")
                sol = None
                if stage_id == "cross":
                    sol = _solve_cross_search(local_cube)
                elif stage_id == "u_cross":
                    sol = _solve_u_cross_search(local_cube)
                elif stage_id == "roux_fb":
                    sol = _solve_roux_fb_search(local_cube)
                elif stage_id == "roux_sb":
                    sol = _solve_roux_sb_search(local_cube)
                elif stage_id == "zz_eoline":
                    sol = _solve_zz_eoline_search(local_cube)
                elif stage_id == "zz_eocross":
                    sol = _solve_zz_eocross_search(local_cube)
                elif stage_id == "petrus_2x2x2":
                    sol = _solve_petrus_2x2x2_search(local_cube)
                elif stage_id == "petrus_2x2x3":
                    sol = _solve_petrus_2x2x3_search(local_cube)
                elif stage_id == "petrus_eo":
                    sol = _solve_petrus_eo_search(local_cube)
                elif stage_id == "mehta_fb":
                    sol = _solve_mehta_fb_search(local_cube)
                elif stage_id == "mehta_eole":
                    sol = _solve_mehta_eole_search(local_cube)
                elif stage_id == "mehta_6co":
                    sol = _solve_mehta_6co_search(local_cube)
                elif stage_id == "mehta_6cp":
                    sol = _solve_mehta_6cp_search(local_cube)
                elif stage_id == "mehta_l5ep":
                    sol = _solve_mehta_l5ep_search(local_cube)
                elif stage_id == "cf_mid_edges":
                    sol = _solve_cf_mid_edges_search(local_cube)
                if sol is not None:
                    moves = sol
                    ok = True
                    labels = ["Search" + (" (Fallback)" if used_fallback else "")] if sol else ["Skip (Already Solved)"]
                else:
                    labels = ["Search limit reached"]

        next_cube = cube.apply_moves(moves)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "stage_id": stage_id,
            "stage_name": sd["name"],
            "mode": mode,
            "alg_set_name": self.alg_sets[stage_cfg["alg_set_id"]]["name"] if stage_cfg.get("alg_set_id") in self.alg_sets else "(None)",
            "ok": ok,
            "moves": moves,
            "moves_str": format_moves(moves),
            "htm": count_htm(moves),
            "stm": count_stm(moves),
            "labels": labels,
            "label_str": " + ".join(labels) if labels else ("Skip" if ok else "Unsolved"),
            "time_ms": round(dt_ms, 2),
            "next_cube": next_cube,
            "next_frame": f_state,
        }

    def _solve_single_orientation(self, scr_tokens, invalid, method_profile, allow_override, first_face_key):
        t0 = time.perf_counter()
        cube = SOLVED_CUBE.apply_moves(scr_tokens)
        warnings = check_pipeline_compatibility(method_profile.get("stages", []))

        ff_key = first_face_key if first_face_key in FIRST_FACE_MAP and first_face_key != "auto" else DEFAULT_FIRST_FACE
        if _method_uses_top_first(method_profile):
            ff_label, ff_rot_str = FIRST_FACE_TOP_MAP[ff_key]
        else:
            ff_label, ff_rot_str = FIRST_FACE_MAP[ff_key]
        insp_tokens, _ = parse_moves(ff_rot_str or "")

        stage_results = []
        full_tokens = []
        stage_spans = []
        cur_cube = cube
        frame_state = SOLVED_CUBE

        # Apply initial inspection rotation if needed to place chosen First Face on Bottom (D) or Top (U)
        if insp_tokens:
            cur_cube = cur_cube.apply_moves(insp_tokens)
            frame_state = frame_state.apply_moves(insp_tokens)
            start_i = 0
            full_tokens.extend(insp_tokens)
            end_i = len(full_tokens)
            st_name = f"Orientation ({ff_label})"
            st_lbl = f"Inspection: {format_moves(insp_tokens)}"
            stage_spans.append((st_name, start_i, end_i, st_lbl, True))
            stage_results.append({
                "stage_id": "_orientation",
                "stage_name": st_name,
                "mode": "orientation",
                "alg_set_name": ff_label,
                "ok": True,
                "moves": list(insp_tokens),
                "moves_str": format_moves(insp_tokens),
                "htm": 0,
                "stm": 0,
                "labels": [st_lbl],
                "label_str": st_lbl,
                "time_ms": 0.0,
                "start_step": start_i,
                "end_step": end_i,
            })

        for st_cfg in method_profile.get("stages", []):
            res = self.solve_stage(cur_cube, st_cfg, allow_override=allow_override, frame_state=frame_state)
            start_i = len(full_tokens)
            full_tokens.extend(res["moves"])
            end_i = len(full_tokens)
            stage_spans.append((res["stage_name"], start_i, end_i, res["label_str"], res["ok"]))
            cur_cube = res["next_cube"]
            frame_state = res["next_frame"]
            res_clean = {k: v for k, v in res.items() if k not in ("next_cube", "next_frame")}
            res_clean["start_step"] = start_i
            res_clean["end_step"] = end_i
            stage_results.append(res_clean)

        solved = cur_cube.is_solved_any_orientation()
        sc, se = cur_cube.solved_piece_summary()
        total_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return {
            "method_id": method_profile.get("id", "custom"),
            "method_name": method_profile.get("name", "Custom Method"),
            "first_face": ff_key,
            "first_face_label": ff_label,
            "scramble": format_moves(scr_tokens),
            "scramble_tokens": scr_tokens,
            "invalid_scramble_tokens": invalid,
            "solved": solved,
            "solved_corners": sc,
            "solved_edges": se,
            "compatibility_warnings": warnings,
            "override_used": bool(allow_override and warnings),
            "stages": stage_results,
            "stage_spans": stage_spans,
            "solution_tokens": full_tokens,
            "solution_str": format_moves(full_tokens),
            "total_htm": count_htm(full_tokens),
            "total_stm": count_stm(full_tokens),
            "total_time_ms": total_ms,
        }

    def solve(self, scramble_str, method_profile, allow_override=False, first_face=DEFAULT_FIRST_FACE):
        scr_tokens, invalid = parse_moves(scramble_str)
        if first_face == "auto":
            t0 = time.perf_counter()
            best = None
            for ff_key in FIRST_FACE_COLORS:
                cand = self._solve_single_orientation(scr_tokens, invalid, method_profile, allow_override, ff_key)
                if best is None:
                    best = cand
                else:
                    # Prefer solved > higher solved pieces > lower HTM > lower STM
                    b_score = (1 if best["solved"] else 0, best["solved_corners"] + best["solved_edges"], -best["total_htm"], -best["total_stm"])
                    c_score = (1 if cand["solved"] else 0, cand["solved_corners"] + cand["solved_edges"], -cand["total_htm"], -cand["total_stm"])
                    if c_score > b_score:
                        best = cand
            best["total_time_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
            best["first_face_requested"] = "auto"
            return best

        res = self._solve_single_orientation(scr_tokens, invalid, method_profile, allow_override, first_face)
        res["first_face_requested"] = first_face
        return res


# ==============================================================================
# SECTION 7: Batch Benchmarking, Export (JSON / CSV / TXT / MD) & Persistence
# ==============================================================================

def run_batch_benchmark(
    solver, method_profiles, num_scrambles=25, seed=None,
    allow_override=False, first_face=DEFAULT_FIRST_FACE, progress_cb=None,
):
    """Run identical random scrambles across 1 or more method profiles and compute aggregate stats."""
    rng = random.Random(seed) if seed is not None else random.Random()
    scrambles = [generate_random_scramble_3x3(20, rng=rng) for _ in range(num_scrambles)]

    reports = []
    total_jobs = max(1, len(method_profiles) * num_scrambles)
    done = 0

    for mp in method_profiles:
        runs = []
        alg_counter = Counter()
        stage_htm_sums = {}
        stage_counts = {}

        for idx, scr in enumerate(scrambles, start=1):
            res = solver.solve(scr, mp, allow_override=allow_override, first_face=first_face)
            runs.append({
                "run": idx,
                "scramble": scr,
                "first_face": res.get("first_face_label", first_face),
                "solved": res["solved"],
                "solved_corners": res["solved_corners"],
                "solved_edges": res["solved_edges"],
                "total_htm": res["total_htm"],
                "total_stm": res["total_stm"],
                "total_time_ms": res["total_time_ms"],
                "solution": res["solution_str"],
                "stages": [
                    {
                        "stage": s["stage_name"],
                        "ok": s["ok"],
                        "label": s["label_str"],
                        "htm": s["htm"],
                        "stm": s["stm"],
                        "moves": s["moves_str"],
                    }
                    for s in res["stages"]
                ],
            })
            for s in res["stages"]:
                sn = s["stage_name"]
                if s["stage_id"] == "_orientation":
                    continue
                stage_htm_sums[sn] = stage_htm_sums.get(sn, 0) + s["htm"]
                stage_counts[sn] = stage_counts.get(sn, 0) + 1
                for lbl in s["labels"]:
                    if lbl and not lbl.startswith(("Search", "Skip", "F2L ", "Inspection:", "Custom (")):
                        alg_counter[lbl] += 1
            done += 1
            if progress_cb is not None:
                progress_cb(done, total_jobs)

        solved_runs = [r for r in runs if r["solved"]]
        htms = [r["total_htm"] for r in solved_runs]
        stms = [r["total_stm"] for r in solved_runs]
        times = [r["total_time_ms"] for r in runs]

        summary = {
            "method_id": mp.get("id", "custom"),
            "method_name": mp.get("name", "Custom"),
            "first_face": FIRST_FACE_MAP.get(first_face, (first_face, ""))[0],
            "num_scrambles": num_scrambles,
            "seed": seed,
            "solved_count": len(solved_runs),
            "success_rate_pct": round((100.0 * len(solved_runs) / num_scrambles) if num_scrambles else 0.0, 2),
            "avg_htm": round(sum(htms) / len(htms), 2) if htms else None,
            "min_htm": min(htms) if htms else None,
            "max_htm": max(htms) if htms else None,
            "avg_stm": round(sum(stms) / len(stms), 2) if stms else None,
            "avg_time_ms": round(sum(times) / len(times), 2) if times else 0.0,
            "stage_avg_htm": {
                sn: round(stage_htm_sums[sn] / stage_counts[sn], 2)
                for sn in stage_htm_sums
            },
            "top_algorithms": alg_counter.most_common(30),
        }
        reports.append({"summary": summary, "runs": runs})

    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "num_scrambles": num_scrambles,
        "seed": seed,
        "methods": reports,
    }


def _atomic_write(path, write_fn, newline=None):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    tmp = f"{path}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline=newline) as f:
            write_fn(f)
            f.flush()
        try:
            os.replace(tmp, path)
        except OSError:
            with open(path, "w", encoding="utf-8", newline=newline) as f:
                write_fn(f)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def export_benchmark_results(path, bench_data, fmt=None):
    """Export benchmark report to JSON, CSV, TXT, or Markdown."""
    if not fmt:
        fmt = os.path.splitext(path)[1].lower().lstrip(".") or "json"
    fmt = fmt.lower()

    if fmt == "json":
        _atomic_write(path, lambda f: json.dump(bench_data, f, indent=2))
        return

    if fmt == "csv":
        def _w_csv(f):
            w = csv.writer(f)
            w.writerow(["Method", "First Face", "Run #", "Solved", "Corners", "Edges", "HTM", "STM", "Time (ms)", "Scramble", "Solution", "Stage Breakdown"])
            for m in bench_data.get("methods", []):
                mname = m["summary"]["method_name"]
                for r in m["runs"]:
                    st_str = " | ".join(f"{s['stage']}: {s['label']} ({s['htm']})" for s in r["stages"])
                    w.writerow([
                        mname, r.get("first_face", ""), r["run"], "Yes" if r["solved"] else "No",
                        f"{r['solved_corners']}/8", f"{r['solved_edges']}/12",
                        r["total_htm"], r["total_stm"], r["total_time_ms"],
                        r["scramble"], r["solution"], st_str,
                    ])
        _atomic_write(path, _w_csv, newline="")
        return

    # TXT or Markdown report
    is_md = fmt == "md"
    lines = []
    if is_md:
        lines.append(f"# {APP_NAME} (v{APP_VERSION}) — Benchmark Report")
        lines.append(f"- Generated: {bench_data.get('generated_at', '')}")
        lines.append(f"- Scrambles: {bench_data.get('num_scrambles', 0)} (Seed: {bench_data.get('seed')})\n")
    else:
        lines.append(f"{APP_NAME} (v{APP_VERSION}) — Benchmark Report")
        lines.append(f"Generated: {bench_data.get('generated_at', '')} | Scrambles: {bench_data.get('num_scrambles', 0)} | Seed: {bench_data.get('seed')}")
        lines.append("=" * 72)

    for m in bench_data.get("methods", []):
        s = m["summary"]
        ff_txt = f" [First Face: {s.get('first_face', 'White (D)')}]" if s.get("first_face") else ""
        lines.append(f"\n## {s['method_name']}{ff_txt}" if is_md else f"\nMethod: {s['method_name']}{ff_txt}")
        lines.append(
            f"Solved: {s['solved_count']}/{s['num_scrambles']} ({s['success_rate_pct']}%) | "
            f"Avg HTM: {s['avg_htm']} (Min {s['min_htm']}, Max {s['max_htm']}) | "
            f"Avg STM: {s['avg_stm']} | Avg Time: {s['avg_time_ms']} ms"
        )
        if s["stage_avg_htm"]:
            st_line = ", ".join(f"{k}: {v}" for k, v in s["stage_avg_htm"].items())
            lines.append(f"Stage Avg HTM: {st_line}")
        if s["top_algorithms"]:
            top_line = ", ".join(f"{k} ({v}x)" for k, v in s["top_algorithms"][:12])
            lines.append(f"Top Algorithms: {top_line}")
        lines.append("")
        for r in m["runs"]:
            status = "SOLVED" if r["solved"] else f"PARTIAL ({r['solved_corners']}/8c {r['solved_edges']}/12e)"
            lines.append(f"  #{r['run']:>3} [{status}] ({r.get('first_face', '')}) HTM={r['total_htm']} STM={r['total_stm']} | Scramble: {r['scramble']}")
            lines.append(f"       Solution: {r['solution']}")

    payload = "\n".join(lines) + "\n"
    _atomic_write(path, lambda f: f.write(payload))


def _normalize_alg_pairs(raw_algs):
    """Accept [[name, alg], ...] or [{'name': ..., 'alg': ...}, ...] and return [(name, alg), ...]."""
    out = []
    if not isinstance(raw_algs, list):
        return out
    for idx, item in enumerate(raw_algs, 1):
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            name = str(item[0]).strip() or f"Alg {idx}"
            alg = str(item[1]).strip()
            if alg:
                out.append((name, alg))
        elif isinstance(item, dict):
            name = str(item.get("name", f"Alg {idx}")).strip() or f"Alg {idx}"
            alg = str(item.get("alg", "")).strip()
            if alg:
                out.append((name, alg))
    return out


def build_method_export_bundle(method_profile, all_alg_sets):
    """Build a self-contained v1.2 (schema_version=1) method JSON bundle including referenced alg sets."""
    stages_out = []
    referenced_ids = []
    for st in method_profile.get("stages", []):
        st_copy = {
            "stage_id": st.get("stage_id", ""),
            "alg_set_id": st.get("alg_set_id", ""),
            "mode": st.get("mode", "algs_first"),
            "max_depth": int(st.get("max_depth", 2)),
        }
        if st.get("custom_name"):
            st_copy["custom_name"] = str(st["custom_name"])
        if st.get("custom_moves"):
            st_copy["custom_moves"] = str(st["custom_moves"])
        stages_out.append(st_copy)
        aid = st_copy["alg_set_id"]
        if aid and aid in all_alg_sets and aid not in referenced_ids:
            referenced_ids.append(aid)

    bundled_sets = {}
    for aid in referenced_ids:
        aset = all_alg_sets[aid]
        bundled_sets[aid] = {
            "id": aid,
            "name": str(aset.get("name", aid)),
            "category": str(aset.get("category", "Custom")),
            "stage_hints": list(aset.get("stage_hints", [])),
            "description": str(aset.get("description", "")),
            "algs": [[str(n), str(a)] for n, a in _normalize_alg_pairs(aset.get("algs", []))],
        }

    bundle = {
        "schema_version": 1,
        "app_version": APP_VERSION,
        "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "id": str(method_profile.get("id", f"custom_{int(time.time())}")),
        "name": str(method_profile.get("name", "Custom Method")),
        "category": str(method_profile.get("category", "Custom")),
        "description": str(method_profile.get("description", "")),
        "stages": stages_out,
    }
    if method_profile.get("default_first_face"):
        bundle["default_first_face"] = str(method_profile["default_first_face"])
    if bundled_sets:
        bundle["alg_sets"] = bundled_sets
    return bundle


def unpack_method_import_bundle(raw_data, existing_alg_sets, fallback_name="Imported Method"):
    """Import v1.2 bundled method JSON (schema_version=1) or legacy v1.0/v1.1 method JSON.
    Returns (method_dict, new_custom_alg_sets_dict, notes_list). Raises ValueError if invalid."""
    if not isinstance(raw_data, dict):
        raise ValueError("JSON root must be an object.")

    # Allow wrapper {"method": {...}, "alg_sets": ...} OR direct method object
    m_raw = raw_data.get("method") if isinstance(raw_data.get("method"), dict) else raw_data
    raw_stages = m_raw.get("stages")
    if not isinstance(raw_stages, list) or not raw_stages:
        raise ValueError("Method JSON must contain a non-empty 'stages' list.")

    notes = []
    new_sets = {}
    id_remap = {}

    # Unpack bundled alg_sets (supports dict {id: {...}} or list [{id: ...}])
    raw_sets = raw_data.get("alg_sets")
    if raw_sets is None and isinstance(m_raw, dict):
        raw_sets = m_raw.get("alg_sets")

    set_items = []
    if isinstance(raw_sets, dict):
        for k, v in raw_sets.items():
            if isinstance(v, dict):
                item = dict(v)
                item.setdefault("id", str(k))
                set_items.append(item)
    elif isinstance(raw_sets, list):
        for idx, v in enumerate(raw_sets, 1):
            if isinstance(v, dict):
                item = dict(v)
                item.setdefault("id", f"imported_set_{idx}")
                set_items.append(item)

    used_ids = set(existing_alg_sets.keys())
    for item in set_items:
        orig_id = str(item.get("id", "")).strip()
        algs = _normalize_alg_pairs(item.get("algs", []))
        if not orig_id or not algs:
            continue
        # If identical alg set already exists (built-in or custom), reuse cleanly without duplicating
        if orig_id in existing_alg_sets:
            existing_algs = _normalize_alg_pairs(existing_alg_sets[orig_id].get("algs", []))
            if existing_algs == algs:
                id_remap[orig_id] = orig_id
                continue
            # Collision with different contents -> mint unique ID and remap
            n = 2
            new_id = f"{orig_id}_imp{n}"
            while new_id in used_ids:
                n += 1
                new_id = f"{orig_id}_imp{n}"
            id_remap[orig_id] = new_id
            used_ids.add(new_id)
            notes.append(f"Renamed colliding alg set '{orig_id}' -> '{new_id}'")
        else:
            new_id = orig_id
            id_remap[orig_id] = new_id
            used_ids.add(new_id)

        new_sets[new_id] = {
            "id": new_id,
            "name": str(item.get("name", new_id)).strip() or new_id,
            "category": str(item.get("category", "Custom")).strip() or "Custom",
            "stage_hints": [str(s) for s in item.get("stage_hints", []) if str(s) in STAGE_DEFS],
            "description": str(item.get("description", "")),
            "locked": False,
            "algs": algs,
        }

    # Validate and remap stages
    clean_stages = []
    for st in raw_stages:
        if not isinstance(st, dict):
            continue
        sid = str(st.get("stage_id", "")).strip()
        if sid not in STAGE_DEFS:
            notes.append(f"Skipped unknown stage '{sid}'")
            continue
        aid = str(st.get("alg_set_id", "") or "").strip()
        if aid in id_remap:
            aid = id_remap[aid]
        mode = str(st.get("mode", STAGE_DEFS[sid]["default_mode"]))
        if mode not in ("algs_only", "algs_first", "search_only"):
            mode = STAGE_DEFS[sid]["default_mode"]
        try:
            mdepth = max(1, min(6, int(st.get("max_depth", 2))))
        except Exception:
            mdepth = 2
        clean_stages.append(_make_stage(
            sid,
            alg_set_id=aid,
            mode=mode,
            max_depth=mdepth,
            custom_name=str(st.get("custom_name", "") or ""),
            custom_moves=str(st.get("custom_moves", "") or ""),
        ))

    if not clean_stages:
        raise ValueError("Method JSON did not contain any recognized stages.")

    method_dict = {
        "id": f"custom_{int(time.time() * 1000)}",
        "name": str(m_raw.get("name", fallback_name)).strip() or fallback_name,
        "category": str(m_raw.get("category", "Custom")).strip() or "Custom",
        "description": str(m_raw.get("description", "Imported method profile.")),
        "builtin": False,
        "stages": clean_stages,
    }
    dff = str(m_raw.get("default_first_face", "") or "").strip().lower()
    if dff in FIRST_FACE_MAP:
        method_dict["default_first_face"] = dff
    return method_dict, new_sets, notes


def default_skins_settings():
    return {
        "global_gaps": True,
        "crop_mode": "crop",
        "anim_paused": False,
        "faces": {
            f: {"path": "", "mode": "picture", "gaps": "default"}
            for f in SKIN_FACE_ORDER
        },
    }


def default_settings():
    return {
        "version": APP_VERSION,
        "theme": DEFAULT_THEME,
        "projection": DEFAULT_PROJECTION,
        "view_elev_deg": DEFAULT_VIEW_ELEV,
        "view_yaw_deg": DEFAULT_VIEW_YAW,
        "show_labels": True,
        "show_letters": True,
        "show_net": True,
        "play_tps": DEFAULT_TPS,
        "pause_each_step": False,
        "first_face": DEFAULT_FIRST_FACE,
        "allow_incompatible_override": False,
        "active_method_id": "cfop_full",
        "method_category_filter": "All Methods",
        "custom_methods": [],
        "custom_alg_sets": {},
        "skins": default_skins_settings(),
    }


def load_settings(path=SETTINGS_FILE):
    d = default_settings()
    source_path = path if os.path.exists(path) else None
    migrated_from = None
    if source_path is None and path == SETTINGS_FILE:
        for legacy in LEGACY_SETTINGS_FILES:
            if os.path.exists(legacy):
                source_path = legacy
                migrated_from = legacy
                break

    if source_path is not None:
        try:
            with open(source_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                for k in d:
                    if k in raw and k != "version":
                        if k == "skins" and isinstance(raw[k], dict):
                            sk = default_skins_settings()
                            sk["global_gaps"] = bool(raw[k].get("global_gaps", True))
                            cm = raw[k].get("crop_mode", "crop")
                            sk["crop_mode"] = cm if cm in ("crop", "stretch") else "crop"
                            sk["anim_paused"] = bool(raw[k].get("anim_paused", False))
                            rfaces = raw[k].get("faces", {})
                            if isinstance(rfaces, dict):
                                for fc in SKIN_FACE_ORDER:
                                    rf = rfaces.get(fc)
                                    if isinstance(rf, dict):
                                        sk["faces"][fc] = {
                                            "path": str(rf.get("path", "") or ""),
                                            "mode": rf.get("mode") if rf.get("mode") in ("picture", "repeat") else "picture",
                                            "gaps": rf.get("gaps") if rf.get("gaps") in ("default", "gaps", "seamless") else "default",
                                        }
                            d["skins"] = sk
                        else:
                            d[k] = raw[k]
        except Exception:
            if migrated_from is None:
                try:
                    shutil.copy2(source_path, f"{source_path}.corrupt-{time.strftime('%Y%m%d-%H%M%S')}")
                except Exception:
                    pass
    d["version"] = APP_VERSION
    if d.get("theme") not in BUILTIN_SCHEMES:
        d["theme"] = DEFAULT_THEME
    if d.get("first_face") not in FIRST_FACE_MAP:
        d["first_face"] = DEFAULT_FIRST_FACE
    if d.get("method_category_filter") not in METHOD_CATEGORIES:
        d["method_category_filter"] = "All Methods"
    if migrated_from is not None:
        save_settings(d, path)
    return d


def save_settings(settings, path=SETTINGS_FILE):
    try:
        _atomic_write(path, lambda f: json.dump(settings, f, indent=2))
        return True
    except Exception:
        return False


def run_headless_self_test(n_scrambles=25):
    """Comprehensive CLI self-test verifying FastCube3 accuracy, all 12 built-in methods,
    Don Taylor Blue Top-First orientation, all 6 first-face orientations + Auto color neutrality,
    custom move/rotation steps, bundled v1.2 JSON import/export, user-defined algs, and override."""
    print(f"=== {APP_NAME} v{APP_VERSION} — Headless Self-Test ===")
    # 1. Verify FastCube3 matches NxNCubeState(3) across random move sequences (including wide, slices, rotations)
    rng = random.Random(42)
    test_moves = [(b, m) for b in ALL_BASES for m in ALL_MODS]
    for trial in range(10):
        seq = [rng.choice(test_moves) for _ in range(30)]
        nxn = NxNCubeState(3)
        nxn.apply_tokens(seq)
        fc = SOLVED_CUBE.apply_moves(seq)
        assert fc == FastCube3.from_nxn(nxn), f"FastCube3 mismatch on trial {trial}!"
    print("[PASS] FastCube3 100% isomorphic to NxNCubeState(3) across all 54 moves (face/wide/slice/rot).")

    solver = MethodSolver(BUILTIN_ALG_SETS)
    bench = run_batch_benchmark(solver, BUILTIN_METHODS, num_scrambles=n_scrambles, seed=2026, first_face="white")
    all_ok = True
    for m in bench["methods"]:
        s = m["summary"]
        status = "PASS" if s["solved_count"] == n_scrambles else "FAIL"
        if status == "FAIL":
            all_ok = False
        print(
            f"[{status}] {s['method_name']:<48} | "
            f"{s['solved_count']}/{n_scrambles} ({s['success_rate_pct']:>5.1f}%) | "
            f"Avg HTM: {s['avg_htm']} | Avg STM: {s['avg_stm']} | Avg Time: {s['avg_time_ms']} ms"
        )

    # 2. Verify Don Taylor (1980) with Blue Top-First (book default) + Auto Color Neutral on physical NxNCubeState(3)
    dt_method = next(x for x in BUILTIN_METHODS if x["id"] == "don_taylor_1980")
    dt_ok = True
    for ff in ("blue", "white", "auto"):
        r_dt = solver.solve(generate_random_scramble_3x3(20, rng=rng), dt_method, first_face=ff)
        nxn_v = NxNCubeState(3)
        nxn_v.apply_tokens(r_dt["scramble_tokens"])
        nxn_v.apply_tokens(r_dt["solution_tokens"])
        if not (r_dt["solved"] and FastCube3.from_nxn(nxn_v).is_solved_any_orientation()):
            dt_ok = False
            all_ok = False
    print(f"[{'PASS' if dt_ok else 'FAIL'}] Don Taylor (1980) Top-First Blue + White + Auto Color Neutral verified on NxNCubeState(3).")

    # 3. Verify all 6 First-Face orientations + Auto Color Neutral across CFOP, Roux, ZZ
    scr_ff = generate_random_scramble_3x3(20, rng=rng)
    ff_ok = True
    for mid in ("cfop_full", "roux_full", "zz_coll_epll"):
        mp = next(x for x in BUILTIN_METHODS if x["id"] == mid)
        for ff in FIRST_FACE_COLORS + ["auto"]:
            r_ff = solver.solve(scr_ff, mp, first_face=ff)
            nxn_v = NxNCubeState(3)
            nxn_v.apply_tokens(r_ff["scramble_tokens"])
            nxn_v.apply_tokens(r_ff["solution_tokens"])
            phys_ok = FastCube3.from_nxn(nxn_v).is_solved_any_orientation()
            if not (r_ff["solved"] and phys_ok):
                ff_ok = False
                all_ok = False
                print(f"[FAIL] First-face {ff} on {mid} failed!")
    print(f"[{'PASS' if ff_ok else 'FAIL'}] All 6 First-Face colors + Auto Color Neutral verified on CFOP, Roux, and ZZ.")

    # 4. Verify Custom Moves & Cube Rotation steps mid-pipeline (e.g. y rotation + trigger between stages)
    rot_method = {
        "id": "custom_rot_test",
        "name": "Custom Rotation + Moves Pipeline",
        "stages": [
            _make_stage("custom_moves", custom_name="Setup Spin + Trigger", custom_moves="y R U R' U'"),
            _make_stage("cross", "", "search_only"),
            _make_stage("custom_moves", custom_name="Mid-Solve y' Rotation", custom_moves="y'"),
            _make_stage("f2l", "", "search_only"),
            _make_stage("custom_moves", custom_name="Pre-OLL y2 Rotation", custom_moves="y2"),
            _make_stage("oll", "cfop_full_oll", "algs_only", 2),
            _make_stage("pll", "cfop_pll_standard", "algs_only", 2),
        ],
    }
    rot_warns = check_pipeline_compatibility(rot_method["stages"])
    assert not rot_warns, f"Unexpected warnings on custom_moves pipeline: {rot_warns}"
    rot_solved = 0
    for _ in range(10):
        r_rot = solver.solve(generate_random_scramble_3x3(20, rng=rng), rot_method, first_face="green")
        nxn_v = NxNCubeState(3)
        nxn_v.apply_tokens(r_rot["scramble_tokens"])
        nxn_v.apply_tokens(r_rot["solution_tokens"])
        if r_rot["solved"] and FastCube3.from_nxn(nxn_v).is_solved_any_orientation():
            rot_solved += 1
    if rot_solved != 10:
        all_ok = False
    print(f"[{'PASS' if rot_solved == 10 else 'FAIL'}] Custom Move & Cube Rotation mid-pipeline steps (Green First Face): {rot_solved}/10 solved.")

    # 5. Verify v1.2 bundled JSON export/import round-trip + ID collision remapping
    bundle = build_method_export_bundle(dt_method, BUILTIN_ALG_SETS)
    assert bundle["schema_version"] == 1 and "alg_sets" in bundle and len(bundle["alg_sets"]) == 6
    # Simulate an ID collision by mutating one alg in the bundle before re-importing
    bundle_col = json.loads(json.dumps(bundle))
    bundle_col["alg_sets"]["dt1980_ll_eflip"]["algs"].append(["Extra", "R U R' U'"])
    imp_m, imp_sets, imp_notes = unpack_method_import_bundle(bundle_col, BUILTIN_ALG_SETS)
    assert len(imp_sets) == 1, f"Expected 1 remapped colliding set, got {len(imp_sets)}"
    remapped_id = next(iter(imp_sets.keys()))
    assert imp_m["stages"][-1]["alg_set_id"] == remapped_id
    assert imp_m.get("default_first_face") == "blue"
    print(f"[PASS] v1.2 Bundled JSON export/import round-trip + collision remap ({remapped_id}) verified.")

    # 6. Test hybrid mix with compatibility guard + override (CFOP F2L -> Roux CMLL -> PLL)
    hybrid = {
        "id": "test_hybrid",
        "name": "Hybrid: CFOP F2L + Roux CMLL + PLL",
        "stages": [
            _make_stage("cross", "", "search_only"),
            _make_stage("f2l", "", "search_only"),
            _make_stage("cmll", "roux_full_cmll_kian", "algs_only", 2),
            _make_stage("pll", "cfop_pll_standard", "algs_only", 2),
        ],
    }
    warns = check_pipeline_compatibility(hybrid["stages"])
    assert len(warns) >= 1, "Compatibility guard failed to warn on CMLL -> PLL!"
    h_res = solver.solve(generate_random_scramble_3x3(20, rng=rng), hybrid, allow_override=True)
    h_status = "Solved" if h_res["solved"] else f"Partial {h_res['solved_corners']}/8c {h_res['solved_edges']}/12e"
    print(
        f"[PASS] Compatibility guard caught {len(warns)} warning(s); override ran hybrid cleanly "
        f"(result: {h_status})."
    )

    # 7. Test custom user-defined alg set at BOTH F2L and OLL (only 2 algs in OLL: Line + Sune!)
    custom_sets = dict(BUILTIN_ALG_SETS)
    custom_sets["tiny_oll"] = {
        "id": "tiny_oll", "name": "Tiny 2-Alg OLL", "category": "Custom",
        "stage_hints": ["oll"], "locked": False,
        "algs": [("Line", "F R U R' U' F'"), ("Sune", "R U R' U R U2 R'")],
    }
    custom_sets["my_f2l"] = {
        "id": "my_f2l", "name": "My F2L Inserts", "category": "Custom",
        "stage_hints": ["f2l"], "locked": False,
        "algs": [("Sexy Insert", "R U R'"), ("U-Insert", "U R U' R'"), ("Sledge Insert", "R' F R F'")],
    }
    c_solver = MethodSolver(custom_sets)
    c_method = {
        "id": "custom_test", "name": "User F2L + 2-Alg OLL + PLL",
        "stages": [
            _make_stage("cross", "", "search_only"),
            _make_stage("f2l", "my_f2l", "algs_first"),
            _make_stage("oll", "tiny_oll", "algs_only", 4),
            _make_stage("pll", "cfop_pll_standard", "algs_only", 2),
        ],
    }
    c_solved = 0
    for i in range(10):
        r = c_solver.solve(generate_random_scramble_3x3(20, rng=rng), c_method, first_face="white")
        if r["solved"]:
            c_solved += 1
    if c_solved != 10:
        all_ok = False
    print(f"[{'PASS' if c_solved == 10 else 'WARN'}] Custom User F2L + Tiny 2-Alg OLL (depth 4) + PLL: {c_solved}/10 solved.")
    return all_ok



# ==============================================================================
# SECTION 8: PySide6 GUI Imports, Cube Skins, 3D Viewport & 2D Net
# ==============================================================================

HAS_PYSIDE6 = False
HAS_QT_OPENGL = False
HAS_PYOPENGL = False
HAS_MULTIMEDIA = False
PYSIDE6_VERSION = "Not Installed"
PYOPENGL_VERSION = "Not Installed"
GL = None

try:
    import PySide6
    from PySide6.QtCore import QEvent, QObject, QPointF, QRect, QRectF, QSize, Qt, QTimer, QUrl, Signal
    from PySide6.QtGui import (
        QAction,
        QActionGroup,
        QBrush,
        QColor,
        QFont,
        QFontMetrics,
        QImage,
        QImageReader,
        QMovie,
        QPainter,
        QPainterPath,
        QPen,
        QPixmap,
        QPolygonF,
        QSurfaceFormat,
        QTextCharFormat,
        QTextCursor,
        QTransform,
    )
    from PySide6.QtWidgets import (
        QAbstractItemView,
        QApplication,
        QButtonGroup,
        QCheckBox,
        QComboBox,
        QDialog,
        QFileDialog,
        QFrame,
        QGridLayout,
        QGroupBox,
        QHBoxLayout,
        QHeaderView,
        QInputDialog,
        QLabel,
        QLineEdit,
        QListWidget,
        QListWidgetItem,
        QMainWindow,
        QMessageBox,
        QPlainTextEdit,
        QProgressBar,
        QPushButton,
        QRadioButton,
        QScrollArea,
        QSlider,
        QSpinBox,
        QSplitter,
        QTabWidget,
        QTextEdit,
        QTreeWidget,
        QTreeWidgetItem,
        QVBoxLayout,
        QWidget,
    )
    HAS_PYSIDE6 = True
    PYSIDE6_VERSION = getattr(PySide6, "__version__", "Installed")
except ImportError:
    pass

if HAS_PYSIDE6:
    try:
        from PySide6.QtOpenGLWidgets import QOpenGLWidget
        HAS_QT_OPENGL = True
    except Exception:
        QOpenGLWidget = QWidget
        HAS_QT_OPENGL = False

    try:
        import OpenGL as _pyopengl_pkg
        if not os.environ.get("RUBIKS_GL_DEBUG"):
            _pyopengl_pkg.ERROR_CHECKING = False
            _pyopengl_pkg.ERROR_LOGGING = False
        from OpenGL import GL
        HAS_PYOPENGL = True
        PYOPENGL_VERSION = getattr(_pyopengl_pkg, "__version__", "Installed")
    except Exception:
        GL = None
        HAS_PYOPENGL = False

    try:
        from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
        HAS_MULTIMEDIA = True
    except Exception:
        QAudioOutput = QMediaPlayer = QVideoSink = None
        HAS_MULTIMEDIA = False


def refresh_supported_media_formats():
    """Query Qt's live image plugins (QImageReader / QMovie) so every format Qt can decode works."""
    global STATIC_IMAGE_EXTS, ANIM_IMAGE_EXTS, SKIN_IMAGE_EXTS, SKIN_MEDIA_EXTS
    if not HAS_PYSIDE6:
        return
    anim_set = set(_CORE_ANIM_EXTS)
    static_set = set(_CORE_STATIC_EXTS)
    try:
        for fmt in QMovie.supportedFormats():
            ext = "." + bytes(fmt).decode("ascii", "ignore").lower().strip(".")
            if len(ext) > 1:
                anim_set.add(ext)
    except Exception:
        pass
    try:
        for fmt in QImageReader.supportedImageFormats():
            ext = "." + bytes(fmt).decode("ascii", "ignore").lower().strip(".")
            if len(ext) > 1 and ext not in anim_set:
                static_set.add(ext)
    except Exception:
        pass
    preferred_static = [
        ".jpg", ".jpeg", ".png", ".bmp", ".svg", ".svgz", ".tif", ".tiff",
        ".ico", ".cur", ".ppm", ".pgm", ".pbm", ".xbm", ".xpm", ".tga", ".icns",
    ]
    preferred_anim = [".gif", ".webp"]
    STATIC_IMAGE_EXTS = tuple(
        [e for e in preferred_static if e in static_set] + sorted(static_set - set(preferred_static))
    )
    ANIM_IMAGE_EXTS = tuple(
        [e for e in preferred_anim if e in anim_set] + sorted(anim_set - set(preferred_anim))
    )
    SKIN_IMAGE_EXTS = STATIC_IMAGE_EXTS + ANIM_IMAGE_EXTS
    SKIN_MEDIA_EXTS = SKIN_IMAGE_EXTS + (VIDEO_EXTS if HAS_MULTIMEDIA else ())


def skin_format_summary_text():
    """Human-readable summary of all supported Cube Skin formats."""
    img_list = ", ".join(e.lstrip(".").upper() for e in SKIN_IMAGE_EXTS)
    if HAS_MULTIMEDIA:
        vid_list = ", ".join(e.lstrip(".").upper() for e in VIDEO_EXTS)
        return f"Images ({img_list})  •  Animated GIF / WebP  •  Looping Videos ({vid_list})"
    return f"Images ({img_list})  •  Animated GIF / WebP"


def set_windows_titlebar_dark(widget, is_dark):
    if sys.platform != "win32":
        return
    try:
        hwnd = int(widget.winId())
        val = ctypes.c_int(1 if is_dark else 0)
        res = ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
        if res != 0:
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:
        pass


if HAS_PYSIDE6:
    @functools.lru_cache(maxsize=64)
    def cached_font(family, size, bold=False):
        return QFont(family, size, QFont.Weight.Bold if bold else QFont.Weight.Normal)

    class SkinManager(QObject):
        """Manages per-face Cube Skins: static images (EXIF + crisp SVG), animated GIF/WebP (QMovie),
        and optional muted looping videos (QtMultimedia). Matches v91b behavior and settings."""

        frame_updated = Signal(str)

        def __init__(self, parent=None):
            super().__init__(parent)
            self.global_gaps = True
            self.crop_mode = "crop"
            self._user_paused = False
            self._minimized_paused = False
            self._faces = {}
            for f in SKIN_FACE_ORDER:
                self._faces[f] = {
                    "path": "",
                    "mode": "picture",
                    "gaps": "default",
                    "kind": None,
                    "qimage": None,
                    "rgba_bytes": None,
                    "tex_w": 0,
                    "tex_h": 0,
                    "has_alpha": False,
                    "seq": 0,
                    "movie": None,
                    "player": None,
                    "audio": None,
                    "sink": None,
                }

        def get_face_cfg(self, face):
            st = self._faces[face]
            return {"path": st["path"], "mode": st["mode"], "gaps": st["gaps"]}

        def get_face_render(self, face):
            st = self._faces[face]
            if st["qimage"] is None:
                return None
            return st

        def face_uses_gaps(self, face):
            g = self._faces[face]["gaps"]
            if g == "gaps":
                return True
            if g == "seamless":
                return False
            return bool(self.global_gaps)

        def has_any_skin(self):
            return any(self._faces[f]["qimage"] is not None for f in SKIN_FACE_ORDER)

        def has_any_animated(self):
            return any(self._faces[f]["kind"] in ("anim", "video") for f in SKIN_FACE_ORDER)

        def is_anim_paused(self):
            return bool(self._user_paused)

        def _is_effectively_paused(self):
            return bool(self._user_paused or self._minimized_paused)

        def _apply_pause_state(self):
            paused = self._is_effectively_paused()
            for f in SKIN_FACE_ORDER:
                st = self._faces[f]
                if st["movie"] is not None:
                    try:
                        st["movie"].setPaused(paused)
                    except Exception:
                        pass
                if st["player"] is not None:
                    try:
                        if paused:
                            st["player"].pause()
                        else:
                            st["player"].play()
                    except Exception:
                        pass

        def set_anim_paused(self, paused):
            self._user_paused = bool(paused)
            self._apply_pause_state()

        def set_minimized_paused(self, minimized):
            minimized = bool(minimized)
            if self._minimized_paused != minimized:
                self._minimized_paused = minimized
                self._apply_pause_state()

        def _prepare_qimage(self, img):
            if img is None or img.isNull():
                return None, None, 0, 0, False
            w, h = img.width(), img.height()
            if w <= 0 or h <= 0:
                return None, None, 0, 0, False
            if self.crop_mode == "crop":
                side = min(w, h)
                ox = (w - side) // 2
                oy = (h - side) // 2
                if w != h:
                    img = img.copy(ox, oy, side, side)
                target = min(side, 1024)
            else:
                target = min(max(w, h), 1024)
            if img.width() != target or img.height() != target:
                img = img.scaled(
                    target, target,
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            has_alpha = img.hasAlphaChannel()
            rgba = img.convertToFormat(QImage.Format.Format_RGBA8888)
            tw, th = rgba.width(), rgba.height()
            try:
                mv = rgba.constBits()
                raw = bytes(mv[: tw * th * 4]) if hasattr(mv, "__getitem__") else mv.tobytes()
            except Exception:
                raw = rgba.bits().tobytes()
            return rgba, raw, tw, th, has_alpha

        def _stop_face_media(self, face):
            st = self._faces[face]
            if st["movie"] is not None:
                try:
                    st["movie"].stop()
                    st["movie"].frameChanged.disconnect()
                except Exception:
                    pass
                st["movie"].deleteLater()
                st["movie"] = None
            if st["player"] is not None:
                try:
                    st["player"].stop()
                    st["player"].setVideoSink(None)
                except Exception:
                    pass
                st["player"].deleteLater()
                st["player"] = None
            if st["audio"] is not None:
                try:
                    st["audio"].deleteLater()
                except Exception:
                    pass
                st["audio"] = None
            if st["sink"] is not None:
                try:
                    st["sink"].videoFrameChanged.disconnect()
                except Exception:
                    pass
                st["sink"].deleteLater()
                st["sink"] = None

        def clear_face(self, face):
            self._stop_face_media(face)
            st = self._faces[face]
            st["path"] = ""
            st["kind"] = None
            st["qimage"] = None
            st["rgba_bytes"] = None
            st["tex_w"] = 0
            st["tex_h"] = 0
            st["has_alpha"] = False
            st["seq"] += 1
            self.frame_updated.emit(face)

        def clear_all(self):
            for f in SKIN_FACE_ORDER:
                self.clear_face(f)

        def set_face_mode(self, face, mode):
            if mode in ("picture", "repeat"):
                self._faces[face]["mode"] = mode
                self.frame_updated.emit(face)

        def set_face_gaps(self, face, gaps):
            if gaps in ("default", "gaps", "seamless"):
                self._faces[face]["gaps"] = gaps
                self.frame_updated.emit(face)

        def set_global_gaps(self, use_gaps):
            self.global_gaps = bool(use_gaps)
            self.frame_updated.emit("*")

        def set_crop_mode(self, crop_mode):
            if crop_mode in ("crop", "stretch") and self.crop_mode != crop_mode:
                self.crop_mode = crop_mode
                self.reload_all()

        def reload_all(self):
            for f in SKIN_FACE_ORDER:
                p = self._faces[f]["path"]
                if p and os.path.isfile(p):
                    self.set_face_media(f, p)
                else:
                    self.frame_updated.emit(f)

        def _commit_face_image(self, face, qimg):
            rgba, raw, tw, th, has_alpha = self._prepare_qimage(qimg)
            if rgba is None:
                return False
            st = self._faces[face]
            st["qimage"] = rgba
            st["rgba_bytes"] = raw
            st["tex_w"] = tw
            st["tex_h"] = th
            st["has_alpha"] = has_alpha
            st["seq"] += 1
            self.frame_updated.emit(face)
            return True

        def _on_movie_frame(self, face):
            st = self._faces[face]
            mv = st["movie"]
            if mv is None:
                return
            img = mv.currentImage()
            if not img.isNull():
                self._commit_face_image(face, img)

        def _on_video_frame(self, face, frame):
            if frame is None or not frame.isValid():
                return
            img = frame.toImage()
            if not img.isNull():
                self._commit_face_image(face, img)

        def set_face_media(self, face, path):
            """Load an image, animated GIF/WebP, or looping video onto one face. Returns (ok, err_msg)."""
            if face not in self._faces:
                return False, f"Invalid face: {face}"
            if not path or not os.path.isfile(path):
                self.clear_face(face)
                return False, "File not found."
            ext = os.path.splitext(path)[1].lower()
            self._stop_face_media(face)
            st = self._faces[face]

            if ext in VIDEO_EXTS:
                if not HAS_MULTIMEDIA:
                    return False, "Video skins require PySide6.QtMultimedia (not available in this Python environment)."
                try:
                    player = QMediaPlayer(self)
                    audio = QAudioOutput(self)
                    audio.setVolume(0.0)
                    audio.setMuted(True)
                    player.setAudioOutput(audio)
                    sink = QVideoSink(self)
                    sink.videoFrameChanged.connect(lambda fr, fc=face: self._on_video_frame(fc, fr))
                    player.setVideoSink(sink)
                    if hasattr(QMediaPlayer, "Infinite"):
                        player.setLoops(QMediaPlayer.Infinite)
                    else:
                        player.setLoops(-1)
                    player.setSource(QUrl.fromLocalFile(os.path.abspath(path)))
                    st["path"] = os.path.abspath(path)
                    st["kind"] = "video"
                    st["player"] = player
                    st["audio"] = audio
                    st["sink"] = sink
                    if not self._is_effectively_paused():
                        player.play()
                    else:
                        player.play()
                        QTimer.singleShot(150, self._apply_pause_state)
                    return True, ""
                except Exception as exc:
                    self.clear_face(face)
                    return False, f"Could not play video: {exc}"

            if ext in ANIM_IMAGE_EXTS:
                mv = QMovie(path, parent=self)
                if mv.isValid() and mv.frameCount() != 1:
                    mv.setCacheMode(QMovie.CacheMode.CacheAll)
                    mv.frameChanged.connect(lambda _idx, fc=face: self._on_movie_frame(fc))
                    st["path"] = os.path.abspath(path)
                    st["kind"] = "anim"
                    st["movie"] = mv
                    mv.jumpToFrame(0)
                    img0 = mv.currentImage()
                    if not img0.isNull():
                        self._commit_face_image(face, img0)
                    mv.start()
                    if self._is_effectively_paused():
                        mv.setPaused(True)
                    return True, ""
                mv.deleteLater()

            # Static image (uses QImageReader for EXIF auto-rotation and sharp high-res SVG rasterization)
            reader = QImageReader(path)
            reader.setAutoTransform(True)
            if ext in (".svg", ".svgz"):
                sz = reader.size()
                if sz.isValid() and sz.width() > 0 and sz.height() > 0:
                    scale_f = 1024.0 / float(max(sz.width(), sz.height()))
                    reader.setScaledSize(QSize(max(1, int(round(sz.width() * scale_f))), max(1, int(round(sz.height() * scale_f)))))
                else:
                    reader.setScaledSize(QSize(1024, 1024))
            img = reader.read()
            if img.isNull():
                img = QImage(path)
            if img.isNull():
                self.clear_face(face)
                return False, f"Could not decode image file: {os.path.basename(path)}"
            st["path"] = os.path.abspath(path)
            st["kind"] = "static"
            self._commit_face_image(face, img)
            return True, ""

        def load_from_folder(self, folder_path):
            """Auto-match files named U/D/F/B/L/R or top/bottom/front/back/left/right in a folder."""
            if not folder_path or not os.path.isdir(folder_path):
                return 0, ["Folder does not exist."]
            aliases = {
                "u": "U", "up": "U", "top": "U", "white": "U",
                "d": "D", "down": "D", "bottom": "D", "yellow": "D",
                "f": "F", "front": "F", "green": "F",
                "b": "B", "back": "B", "blue": "B",
                "l": "L", "left": "L", "orange": "L",
                "r": "R", "right": "R", "red": "R",
            }
            matched = {}
            for entry in sorted(os.listdir(folder_path)):
                full = os.path.join(folder_path, entry)
                if not os.path.isfile(full):
                    continue
                stem, ext = os.path.splitext(entry)
                if ext.lower() not in SKIN_MEDIA_EXTS:
                    continue
                key = stem.strip().lower()
                fc = aliases.get(key)
                if fc is None:
                    for tok in re.split(r"[\s_\-]+", key):
                        if tok in aliases:
                            fc = aliases[tok]
                            break
                if fc and fc not in matched:
                    matched[fc] = full
            loaded = 0
            errs = []
            for fc, fpath in matched.items():
                ok, err = self.set_face_media(fc, fpath)
                if ok:
                    loaded += 1
                else:
                    errs.append(f"{fc}: {err}")
            return loaded, errs

        def save_to_folder(self, folder_path):
            """Copy currently assigned skin files into folder_path named U.<ext>, D.<ext>, etc."""
            os.makedirs(folder_path, exist_ok=True)
            copied = 0
            for fc in SKIN_FACE_ORDER:
                src = self._faces[fc]["path"]
                if src and os.path.isfile(src):
                    ext = os.path.splitext(src)[1] or ".png"
                    dst = os.path.join(folder_path, f"{fc}{ext}")
                    if os.path.abspath(src) != os.path.abspath(dst):
                        shutil.copy2(src, dst)
                    copied += 1
            return copied

        def export_settings_dict(self):
            return {
                "global_gaps": bool(self.global_gaps),
                "crop_mode": self.crop_mode,
                "anim_paused": bool(self._user_paused),
                "faces": {
                    f: {
                        "path": self._faces[f]["path"],
                        "mode": self._faces[f]["mode"],
                        "gaps": self._faces[f]["gaps"],
                    }
                    for f in SKIN_FACE_ORDER
                },
            }

        def apply_settings_dict(self, sk_dict):
            if not isinstance(sk_dict, dict):
                return
            self.global_gaps = bool(sk_dict.get("global_gaps", True))
            cm = sk_dict.get("crop_mode", "crop")
            self.crop_mode = cm if cm in ("crop", "stretch") else "crop"
            self._user_paused = bool(sk_dict.get("anim_paused", False))
            faces = sk_dict.get("faces", {})
            if isinstance(faces, dict):
                for f in SKIN_FACE_ORDER:
                    fc = faces.get(f, {})
                    if not isinstance(fc, dict):
                        continue
                    mode = fc.get("mode", "picture")
                    gaps = fc.get("gaps", "default")
                    self._faces[f]["mode"] = mode if mode in ("picture", "repeat") else "picture"
                    self._faces[f]["gaps"] = gaps if gaps in ("default", "gaps", "seamless") else "default"
                    p = str(fc.get("path", "") or "")
                    if p and os.path.isfile(p):
                        self.set_face_media(f, p)
                    else:
                        self.clear_face(f)
            self._apply_pause_state()

        def shutdown(self):
            for f in SKIN_FACE_ORDER:
                self._stop_face_media(f)


    class CubeGLViewport(QOpenGLWidget):
        """Hardware-accelerated 3D Rubik's Cube Viewport with Cube Skins & automatic QPainter CPU fallback."""

        mouse_pressed = Signal(float, float, int)
        mouse_dragged = Signal(float, float)
        mouse_released = Signal()

        def __init__(self, parent=None):
            super().__init__(parent)
            self.setMinimumSize(320, 250)
            self._gl_ready = False
            self._gl_failed = False
            self._tex_ids = {}
            self._tex_seq = {}
            self._tex_size = {}

            self.cube_state = NxNCubeState(3)
            self.rot_matrix = mat_mul(build_view_base_matrix(DEFAULT_VIEW_ELEV, DEFAULT_VIEW_YAW), flat_matrix_for("F", "U"))
            self.trans_f = "F"
            self.trans_t = "U"
            self.projection = DEFAULT_PROJECTION
            self.show_labels = True
            self.show_letters = True
            self.anim_state = None
            self.bg_hex = "#1F2230"
            self.fg_hex = "#E6EAF2"
            self.skin_manager = None

        def set_render_state(self, cube_state, rot_matrix, trans_f, trans_t,
                             projection, show_labels, show_letters, anim_state, bg_hex, fg_hex,
                             skin_manager=None):
            self.cube_state = cube_state
            self.rot_matrix = rot_matrix
            self.trans_f = trans_f
            self.trans_t = trans_t
            self.projection = projection
            self.show_labels = show_labels
            self.show_letters = show_letters
            self.anim_state = anim_state
            self.bg_hex = bg_hex
            self.fg_hex = fg_hex
            if skin_manager is not None:
                self.skin_manager = skin_manager
            self.update()

        def mousePressEvent(self, event):
            if event.button() == Qt.MouseButton.LeftButton:
                p = event.position()
                self.mouse_pressed.emit(float(p.x()), float(p.y()), max(1, self.width()))
                event.accept()
                return
            super().mousePressEvent(event)

        def mouseMoveEvent(self, event):
            if event.buttons() & Qt.MouseButton.LeftButton:
                p = event.position()
                self.mouse_dragged.emit(float(p.x()), float(p.y()))
                event.accept()
                return
            super().mouseMoveEvent(event)

        def mouseReleaseEvent(self, event):
            if event.button() == Qt.MouseButton.LeftButton:
                self.mouse_released.emit()
                event.accept()
                return
            super().mouseReleaseEvent(event)

        def initializeGL(self):
            if HAS_QT_OPENGL and HAS_PYOPENGL:
                self._gl_ready = True
                self._gl_failed = False

        def cleanup_gl(self):
            if not (HAS_QT_OPENGL and HAS_PYOPENGL and self._gl_ready and self._tex_ids):
                return
            try:
                self.makeCurrent()
                for tid in list(self._tex_ids.values()):
                    if tid:
                        GL.glDeleteTextures([tid])
                self._tex_ids.clear()
                self._tex_seq.clear()
                self._tex_size.clear()
                self.doneCurrent()
            except Exception:
                pass

        def _sync_face_texture_gl(self, orig_face, skin_st):
            seq = skin_st["seq"]
            tid = self._tex_ids.get(orig_face)
            if tid and self._tex_seq.get(orig_face) == seq:
                return tid
            if not tid:
                tid = int(GL.glGenTextures(1))
                self._tex_ids[orig_face] = tid
            GL.glBindTexture(GL.GL_TEXTURE_2D, tid)
            GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
            GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
            clamp = getattr(GL, "GL_CLAMP_TO_EDGE", GL.GL_CLAMP)
            GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, clamp)
            GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, clamp)
            tw, th = skin_st["tex_w"], skin_st["tex_h"]
            if self._tex_size.get(orig_face) == (tw, th):
                GL.glTexSubImage2D(GL.GL_TEXTURE_2D, 0, 0, 0, tw, th, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, skin_st["rgba_bytes"])
            else:
                GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 1)
                GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA, tw, th, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, skin_st["rgba_bytes"])
                self._tex_size[orig_face] = (tw, th)
            self._tex_seq[orig_face] = seq
            return tid

        @staticmethod
        def _sticker_uvs(st, n, mode):
            if mode == "repeat":
                u0, u1, v0, v1 = 0.0, 1.0, 0.0, 1.0
            else:
                c_i = st.get("col", 0)
                r_i = st.get("row", 0)
                u0, u1 = c_i / float(n), (c_i + 1) / float(n)
                v0, v1 = r_i / float(n), (r_i + 1) / float(n)
            # Quad vertex order: TL=(-1,1), BL=(-1,-1), BR=(1,-1), TR=(1,1)
            uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
            rot = st.get("rot_steps", 0) % 4
            if rot:
                uvs = uvs[rot:] + uvs[:rot]
            return uvs

        @staticmethod
        def _project_pt(pt3, cx, cy, scale, is_persp):
            if is_persp:
                cam_dist = 8.5
                persp = cam_dist / (cam_dist - pt3[2])
                return cx + pt3[0] * scale * persp, cy - pt3[1] * scale * persp
            return cx + pt3[0] * scale, cy - pt3[1] * scale

        @staticmethod
        def _gl_proj_matrix(w, h, cx, cy, scale, is_persp):
            ax = (2.0 * scale) / max(1.0, float(w))
            ay = (2.0 * scale) / max(1.0, float(h))
            cx_ndc = (2.0 * cx / max(1.0, float(w))) - 1.0
            cy_ndc = 1.0 - (2.0 * cy / max(1.0, float(h)))
            if is_persp:
                d = 8.5
                return [ax, 0.0, 0.0, 0.0, 0.0, ay, 0.0, 0.0, -cx_ndc / d, -cy_ndc / d, -0.15, -1.0 / d, cx_ndc, cy_ndc, 0.0, 1.0]
            return [ax, 0.0, 0.0, 0.0, 0.0, ay, 0.0, 0.0, 0.0, 0.0, -0.1, 0.0, cx_ndc, cy_ndc, 0.0, 1.0]

        def _draw_gl(self, w, h, cx, cy, scale, is_persp):
            GL.glMatrixMode(GL.GL_PROJECTION)
            GL.glLoadMatrixf(self._gl_proj_matrix(w, h, cx, cy, scale, is_persp))
            GL.glMatrixMode(GL.GL_MODELVIEW)
            GL.glLoadIdentity()

            n = self.cube_state.n
            half_c = 1.0 / n
            step = 1.0 / n
            anim = self.anim_state
            stickers_only = anim is None
            cam_pos = (0.0, 0.0, 8.5)
            rot_mat = self.rot_matrix
            rot_basis = {
                norm: (mat_vec(rot_mat, norm), mat_vec(rot_mat, u), mat_vec(rot_mat, v))
                for norm, (u, v) in CUBIE_BASIS.items()
            }
            v_F = FACE_DEFS[self.trans_f]["normal"]
            v_U = FACE_DEFS[self.trans_t]["normal"]
            sm = self.skin_manager

            base_quads = []
            solid_stickers = []
            textured_by_face = {}
            outline_quads = []
            letters = []

            for cubie in self.cube_state.cubies:
                ix, iy, iz = cubie["pos"]
                center = (ix * step, iy * step, iz * step)
                moving = anim is not None and anim["pred"](cubie["pos"])
                c_pos = rotate_axis_angle(center, anim["axis"], anim["current_angle"]) if moving else center
                c_cam = mat_vec(rot_mat, c_pos)

                f_iter = (
                    ((norm, CUBIE_BASIS[norm], st) for norm, st in cubie["stickers"].items())
                    if stickers_only else
                    ((norm, uv, cubie["stickers"].get(norm)) for norm, uv in CUBIE_BASIS.items())
                )
                for norm, (u_vec, v_vec), st in f_iter:
                    if moving:
                        fn_cam = mat_vec(rot_mat, rotate_axis_angle(norm, anim["axis"], anim["current_angle"]))
                        fu_cam = mat_vec(rot_mat, rotate_axis_angle(u_vec, anim["axis"], anim["current_angle"]))
                        fv_cam = mat_vec(rot_mat, rotate_axis_angle(v_vec, anim["axis"], anim["current_angle"]))
                    else:
                        fn_cam, fu_cam, fv_cam = rot_basis[norm]

                    fc_cam = (c_cam[0] + fn_cam[0] * half_c, c_cam[1] + fn_cam[1] * half_c, c_cam[2] + fn_cam[2] * half_c)
                    if is_persp:
                        if vec_dot(fn_cam, (cam_pos[0] - fc_cam[0], cam_pos[1] - fc_cam[1], cam_pos[2] - fc_cam[2])) <= 0.0:
                            continue
                    elif fn_cam[2] <= 0.0:
                        continue

                    b_verts = [
                        (fc_cam[0] + fu_cam[0] * (su * half_c) + fv_cam[0] * (sv * half_c),
                         fc_cam[1] + fu_cam[1] * (su * half_c) + fv_cam[1] * (sv * half_c),
                         fc_cam[2] + fu_cam[2] * (su * half_c) + fv_cam[2] * (sv * half_c))
                        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ]
                    base_quads.append(b_verts)

                    if st is not None:
                        of = st["orig_face"]
                        skin_st = sm.get_face_render(of) if sm is not None else None
                        use_gaps = sm.face_uses_gaps(of) if (sm is not None and skin_st is not None) else True
                        s_half = half_c * (0.86 if use_gaps else 1.004)
                        sc_cam = (fc_cam[0] + fn_cam[0] * 0.008, fc_cam[1] + fn_cam[1] * 0.008, fc_cam[2] + fn_cam[2] * 0.008)
                        s_verts = [
                            (sc_cam[0] + fu_cam[0] * (su * s_half) + fv_cam[0] * (sv * s_half),
                             sc_cam[1] + fu_cam[1] * (su * s_half) + fv_cam[1] * (sv * s_half),
                             sc_cam[2] + fu_cam[2] * (su * s_half) + fv_cam[2] * (sv * s_half))
                            for su, sv in ((-1, 1), (-1, -1), (1, -1), (1, 1))
                        ]
                        if skin_st is not None:
                            if skin_st["has_alpha"]:
                                r, g, b = hex_to_rgb(st["color"])
                                solid_stickers.append(((r / 255.0, g / 255.0, b / 255.0), s_verts))
                            uvs = self._sticker_uvs(st, n, skin_st["mode"])
                            t_verts = s_verts if not skin_st["has_alpha"] else [
                                (vx + fn_cam[0] * 0.004, vy + fn_cam[1] * 0.004, vz + fn_cam[2] * 0.004)
                                for vx, vy, vz in s_verts
                            ]
                            textured_by_face.setdefault(of, []).append((t_verts, uvs))
                            if use_gaps:
                                outline_quads.append(s_verts)
                        else:
                            r, g, b = hex_to_rgb(st["color"])
                            solid_stickers.append(((r / 255.0, g / 255.0, b / 255.0), s_verts))
                            outline_quads.append(s_verts)

                        if st["letter"] and self.show_letters:
                            lpos_cam = sc_cam
                            if self.show_labels and not moving:
                                if norm == v_F:
                                    lpos_cam = mat_vec(rot_mat, vec_add(vec_add(c_pos, vec_scale(norm, half_c + 0.01)), vec_scale(v_U, -0.58)))
                                elif norm == v_U:
                                    lpos_cam = mat_vec(rot_mat, vec_add(vec_add(c_pos, vec_scale(norm, half_c + 0.01)), vec_scale(v_F, -0.58)))
                            lx, ly = self._project_pt(lpos_cam, cx, cy, scale, is_persp)
                            letters.append((lx, ly, st["letter"]))

            # Pass 1: Black cubie plastic base
            GL.glDisable(GL.GL_TEXTURE_2D)
            GL.glDisable(GL.GL_BLEND)
            if base_quads:
                GL.glColor3f(17.0 / 255.0, 17.0 / 255.0, 27.0 / 255.0)
                GL.glBegin(GL.GL_QUADS)
                for verts in base_quads:
                    for vx, vy, vz in verts:
                        GL.glVertex3f(vx, vy, vz)
                GL.glEnd()

            # Pass 2: Solid colored stickers (and colored backing beneath alpha textures)
            if solid_stickers:
                GL.glBegin(GL.GL_QUADS)
                for (r, g, b), verts in solid_stickers:
                    GL.glColor3f(r, g, b)
                    for vx, vy, vz in verts:
                        GL.glVertex3f(vx, vy, vz)
                GL.glEnd()

            # Pass 3: Textured Cube Skin stickers (grouped per face texture)
            if textured_by_face and sm is not None:
                GL.glEnable(GL.GL_TEXTURE_2D)
                GL.glEnable(GL.GL_BLEND)
                GL.glBlendFunc(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA)
                GL.glColor4f(1.0, 1.0, 1.0, 1.0)
                for of, quads in textured_by_face.items():
                    skin_st = sm.get_face_render(of)
                    if skin_st is None:
                        continue
                    tid = self._sync_face_texture_gl(of, skin_st)
                    GL.glBindTexture(GL.GL_TEXTURE_2D, tid)
                    GL.glBegin(GL.GL_QUADS)
                    for verts, uvs in quads:
                        for (vx, vy, vz), (tu, tv) in zip(verts, uvs):
                            GL.glTexCoord2f(tu, tv)
                            GL.glVertex3f(vx, vy, vz)
                    GL.glEnd()
                GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
                GL.glDisable(GL.GL_BLEND)
                GL.glDisable(GL.GL_TEXTURE_2D)

            # Pass 4: Sticker outlines (skipped for seamless skin faces)
            if outline_quads:
                GL.glLineWidth(1.0)
                GL.glColor3f(24.0 / 255.0, 25.0 / 255.0, 38.0 / 255.0)
                for verts in outline_quads:
                    GL.glBegin(GL.GL_LINE_LOOP)
                    for vx, vy, vz in verts:
                        GL.glVertex3f(vx, vy, vz)
                    GL.glEnd()
            return letters

        def _draw_qpainter(self, painter, cx, cy, scale, is_persp):
            n = self.cube_state.n
            half_c = 1.0 / n
            step = 1.0 / n
            anim = self.anim_state
            stickers_only = anim is None
            cam_pos = (0.0, 0.0, 8.5)
            rot_mat = self.rot_matrix
            rot_basis = {
                norm: (mat_vec(rot_mat, norm), mat_vec(rot_mat, u), mat_vec(rot_mat, v))
                for norm, (u, v) in CUBIE_BASIS.items()
            }
            v_F = FACE_DEFS[self.trans_f]["normal"]
            v_U = FACE_DEFS[self.trans_t]["normal"]
            sm = self.skin_manager

            items = []
            for cubie in self.cube_state.cubies:
                ix, iy, iz = cubie["pos"]
                center = (ix * step, iy * step, iz * step)
                moving = anim is not None and anim["pred"](cubie["pos"])
                c_pos = rotate_axis_angle(center, anim["axis"], anim["current_angle"]) if moving else center
                c_cam = mat_vec(rot_mat, c_pos)

                f_iter = (
                    ((norm, CUBIE_BASIS[norm], st) for norm, st in cubie["stickers"].items())
                    if stickers_only else
                    ((norm, uv, cubie["stickers"].get(norm)) for norm, uv in CUBIE_BASIS.items())
                )
                for norm, (u_vec, v_vec), st in f_iter:
                    if moving:
                        fn_cam = mat_vec(rot_mat, rotate_axis_angle(norm, anim["axis"], anim["current_angle"]))
                        fu_cam = mat_vec(rot_mat, rotate_axis_angle(u_vec, anim["axis"], anim["current_angle"]))
                        fv_cam = mat_vec(rot_mat, rotate_axis_angle(v_vec, anim["axis"], anim["current_angle"]))
                    else:
                        fn_cam, fu_cam, fv_cam = rot_basis[norm]

                    fc_cam = (c_cam[0] + fn_cam[0] * half_c, c_cam[1] + fn_cam[1] * half_c, c_cam[2] + fn_cam[2] * half_c)
                    if is_persp:
                        to_cam = (cam_pos[0] - fc_cam[0], cam_pos[1] - fc_cam[1], cam_pos[2] - fc_cam[2])
                        if vec_dot(fn_cam, to_cam) <= 0:
                            continue
                        depth_key = -(to_cam[0] ** 2 + to_cam[1] ** 2 + to_cam[2] ** 2)
                    else:
                        if fn_cam[2] <= 0.0:
                            continue
                        depth_key = fc_cam[2]

                    b_poly = QPolygonF([
                        QPointF(*self._project_pt(
                            (fc_cam[0] + fu_cam[0] * (su * half_c) + fv_cam[0] * (sv * half_c),
                             fc_cam[1] + fu_cam[1] * (su * half_c) + fv_cam[1] * (sv * half_c),
                             fc_cam[2] + fu_cam[2] * (su * half_c) + fv_cam[2] * (sv * half_c)),
                            cx, cy, scale, is_persp,
                        ))
                        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ])
                    st_info = None
                    if st is not None:
                        of = st["orig_face"]
                        skin_st = sm.get_face_render(of) if sm is not None else None
                        use_gaps = sm.face_uses_gaps(of) if (sm is not None and skin_st is not None) else True
                        s_half = half_c * (0.86 if use_gaps else 1.004)
                        sc_cam = (fc_cam[0] + fn_cam[0] * 0.002, fc_cam[1] + fn_cam[1] * 0.002, fc_cam[2] + fn_cam[2] * 0.002)
                        s_poly = QPolygonF([
                            QPointF(*self._project_pt(
                                (sc_cam[0] + fu_cam[0] * (su * s_half) + fv_cam[0] * (sv * s_half),
                                 sc_cam[1] + fu_cam[1] * (su * s_half) + fv_cam[1] * (sv * s_half),
                                 sc_cam[2] + fu_cam[2] * (su * s_half) + fv_cam[2] * (sv * s_half)),
                                cx, cy, scale, is_persp,
                            ))
                            for su, sv in ((-1, 1), (-1, -1), (1, -1), (1, 1))
                        ])
                        lpos = None
                        if st["letter"] and self.show_letters:
                            lpos_cam = sc_cam
                            if self.show_labels and not moving:
                                if norm == v_F:
                                    lpos_cam = mat_vec(rot_mat, vec_add(vec_add(c_pos, vec_scale(norm, half_c + 0.002)), vec_scale(v_U, -0.58)))
                                elif norm == v_U:
                                    lpos_cam = mat_vec(rot_mat, vec_add(vec_add(c_pos, vec_scale(norm, half_c + 0.002)), vec_scale(v_F, -0.58)))
                            lpos = self._project_pt(lpos_cam, cx, cy, scale, is_persp)
                        st_info = (s_poly, st, skin_st, use_gaps, lpos)
                    items.append((depth_key, b_poly, st_info))

            items.sort(key=lambda x: x[0])
            base_brush = QBrush(QColor("#11111B"))
            base_pen = QPen(QColor("#000000"), 1.0)
            st_pen = QPen(QColor("#181926"), 1.0)
            letters = []
            for _d, b_poly, st_info in items:
                painter.setPen(base_pen)
                painter.setBrush(base_brush)
                painter.drawPolygon(b_poly)
                if st_info is not None:
                    s_poly, st, skin_st, use_gaps, lpos = st_info
                    if skin_st is not None:
                        if skin_st["has_alpha"]:
                            painter.setPen(Qt.PenStyle.NoPen)
                            painter.setBrush(QBrush(QColor(st["color"])))
                            painter.drawPolygon(s_poly)
                        img = skin_st["qimage"]
                        iw, ih = float(img.width()), float(img.height())
                        uvs = self._sticker_uvs(st, n, skin_st["mode"])
                        src_quad = QPolygonF([QPointF(u * iw, v * ih) for u, v in uvs])
                        tf = QTransform()
                        if QTransform.quadToQuad(src_quad, s_poly, tf):
                            painter.save()
                            clip = QPainterPath()
                            clip.addPolygon(s_poly)
                            painter.setClipPath(clip)
                            painter.setTransform(tf, True)
                            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                            painter.drawImage(0, 0, img)
                            painter.restore()
                        if use_gaps:
                            painter.setPen(st_pen)
                            painter.setBrush(Qt.BrushStyle.NoBrush)
                            painter.drawPolygon(s_poly)
                    else:
                        painter.setPen(st_pen)
                        painter.setBrush(QBrush(QColor(st["color"])))
                        painter.drawPolygon(s_poly)
                    if st["letter"] and lpos is not None:
                        letters.append((lpos[0], lpos[1], st["letter"]))
            return letters

        @staticmethod
        def _draw_shadow_text(painter, x, y, text, font, fill_hex="#FFFFFF"):
            painter.setFont(font)
            fm = QFontMetrics(font)
            tx = x - fm.horizontalAdvance(text) / 2.0
            ty = y + fm.ascent() / 2.0 - 1.0
            painter.setPen(QColor("#000000"))
            painter.drawText(QPointF(tx + 1.0, ty + 1.0), text)
            painter.drawText(QPointF(tx - 1.0, ty - 1.0), text)
            painter.setPen(QColor(fill_hex))
            painter.drawText(QPointF(tx, ty), text)

        @staticmethod
        def _draw_face_badge(painter, x, y, text, font, fg_hex, border_hex):
            painter.setFont(font)
            fm = QFontMetrics(font)
            tw, th = fm.horizontalAdvance(text), fm.height()
            rect = QRectF(x - tw / 2.0 - 7, y - th / 2.0 - 3, tw + 14, th + 6)
            painter.setBrush(QBrush(QColor("#11111B")))
            painter.setPen(QPen(QColor(border_hex), 2.0))
            painter.drawRoundedRect(rect, 3.0, 3.0)
            painter.setPen(QColor(fg_hex))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

        def paintGL(self):
            self._render_frame()

        def paintEvent(self, event):
            if HAS_QT_OPENGL and isinstance(self, QOpenGLWidget):
                super().paintEvent(event)
            else:
                self._render_frame()

        def _render_frame(self):
            w, h = self.width(), self.height()
            if w < 24 or h < 24:
                return
            dpr = float(self.devicePixelRatioF()) if hasattr(self, "devicePixelRatioF") else 1.0
            is_persp = (self.projection == "persp")
            base_factor = (0.30 if not is_persp else 0.275) * ZOOM_MULT
            cx, cy = w * 0.50, h * 0.50
            scale = min(w * 0.88, h * 0.84) * base_factor

            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            use_gl = HAS_QT_OPENGL and HAS_PYOPENGL and self._gl_ready and not self._gl_failed
            letters = []

            if use_gl:
                try:
                    painter.beginNativePainting()
                    r, g, b = hex_to_rgb(self.bg_hex)
                    GL.glViewport(0, 0, max(1, int(round(w * dpr))), max(1, int(round(h * dpr))))
                    GL.glClearColor(r / 255.0, g / 255.0, b / 255.0, 1.0)
                    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
                    GL.glEnable(GL.GL_DEPTH_TEST)
                    GL.glDepthFunc(GL.GL_LESS)
                    letters = self._draw_gl(w, h, cx, cy, scale, is_persp)
                    GL.glDisable(GL.GL_DEPTH_TEST)
                    GL.glMatrixMode(GL.GL_PROJECTION)
                    GL.glLoadIdentity()
                    GL.glMatrixMode(GL.GL_MODELVIEW)
                    GL.glLoadIdentity()
                    painter.endNativePainting()
                except Exception:
                    try:
                        painter.endNativePainting()
                    except Exception:
                        pass
                    self._gl_failed = True
                    painter.fillRect(0, 0, w, h, QColor(self.bg_hex))
                    letters = self._draw_qpainter(painter, cx, cy, scale, is_persp)
            else:
                painter.fillRect(0, 0, w, h, QColor(self.bg_hex))
                letters = self._draw_qpainter(painter, cx, cy, scale, is_persp)

            l_font = cached_font("Segoe UI", max(7, int(scale * 0.085)), True)
            for lx, ly, ch in letters:
                self._draw_shadow_text(painter, lx, ly, ch, l_font)

            if self.show_labels:
                v_F = FACE_DEFS[self.trans_f]["normal"]
                v_U = FACE_DEFS[self.trans_t]["normal"]
                b_font = cached_font("Segoe UI", max(8, min(15, int(scale * 0.095))), True)
                cam_pos = (0.0, 0.0, 8.5)
                for fn, txt, acc in ((v_F, "FRONT", "#FFFFFF"), (v_U, "TOP", "#00F5D4")):
                    fn_cam = mat_vec(self.rot_matrix, fn)
                    vis = (
                        vec_dot(fn_cam, (cam_pos[0] - fn_cam[0], cam_pos[1] - fn_cam[1], cam_pos[2] - fn_cam[2])) > 0.18
                        if is_persp else fn_cam[2] > 0.16
                    )
                    if vis:
                        bx, by = self._project_pt(mat_vec(self.rot_matrix, vec_scale(fn, 1.04)), cx, cy, scale, is_persp)
                        self._draw_face_badge(painter, bx, by, txt, b_font, acc, acc)

            painter.end()


    class CubeNet2DWidget(QWidget):
        """Flattened 6-face 2D net (+ with Back on right) with full Cube Skin rendering."""

        def __init__(self, parent=None):
            super().__init__(parent)
            self.setMinimumSize(220, 140)
            self.cube_state = None
            self.show_letters = True
            self.bg_hex = "#161822"
            self.fg_hex = "#E6EAF2"
            self.border_hex = "#3A4058"
            self.skin_manager = None

        def set_state(self, cube_state, show_letters, bg_hex, fg_hex, border_hex, skin_manager=None):
            self.cube_state = cube_state
            self.show_letters = bool(show_letters)
            self.bg_hex = bg_hex
            self.fg_hex = fg_hex
            self.border_hex = border_hex
            if skin_manager is not None:
                self.skin_manager = skin_manager
            self.update()

        def paintEvent(self, event):
            w, h = self.width(), self.height()
            if w < 24 or h < 24:
                return
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.fillRect(0, 0, w, h, QColor(self.bg_hex))
            painter.setPen(QPen(QColor(self.border_hex), 1.0))
            painter.drawRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0))

            if self.cube_state is None:
                painter.end()
                return

            n = self.cube_state.n
            grids = extract_cube_net_grids(self.cube_state)
            pad_x, pad_y = 10.0, 8.0
            avail_w, avail_h = max(40.0, w - 2.0 * pad_x), max(30.0, h - 2.0 * pad_y)
            gap_r = 0.08
            face_px = min(avail_w / (4.0 + 3.0 * gap_r), avail_h / (3.0 + 2.0 * gap_r))
            gap = face_px * gap_r
            ox = (w - (4.0 * face_px + 3.0 * gap)) / 2.0
            oy = (h - (3.0 * face_px + 2.0 * gap)) / 2.0
            cell = face_px / n

            base_brush = QBrush(QColor("#11111B"))
            st_pen = QPen(QColor("#181926"), 1.0)
            l_font = cached_font("Segoe UI", max(6, min(12, int(cell * 0.45))), True)
            sm = self.skin_manager

            for fkey, (gc, gr) in NET_FACE_GRID.items():
                fx = ox + gc * (face_px + gap)
                fy = oy + gr * (face_px + gap)
                painter.setPen(QPen(QColor("#0B0C12"), 1.0))
                painter.setBrush(base_brush)
                painter.drawRect(QRectF(fx, fy, face_px, face_px))
                fg = grids[fkey]
                for r in range(n):
                    for c in range(n):
                        st = fg[r][c]
                        if not st:
                            continue
                        of = st["orig_face"]
                        skin_st = sm.get_face_render(of) if sm is not None else None
                        use_gaps = sm.face_uses_gaps(of) if (sm is not None and skin_st is not None) else True
                        p = max(0.8, cell * 0.07) if use_gaps else 0.0
                        sr = QRectF(fx + c * cell + p, fy + r * cell + p, max(1.0, cell - 2 * p), max(1.0, cell - 2 * p))
                        if skin_st is not None:
                            if skin_st["has_alpha"]:
                                painter.setPen(Qt.PenStyle.NoPen)
                                painter.setBrush(QBrush(QColor(st["color"])))
                                painter.drawRect(sr)
                            img = skin_st["qimage"]
                            iw, ih = float(img.width()), float(img.height())
                            uvs = CubeGLViewport._sticker_uvs(st, n, skin_st["mode"])
                            src_quad = QPolygonF([QPointF(u * iw, v * ih) for u, v in uvs])
                            dst_quad = QPolygonF([sr.topLeft(), sr.bottomLeft(), sr.bottomRight(), sr.topRight()])
                            tf = QTransform()
                            if QTransform.quadToQuad(src_quad, dst_quad, tf):
                                painter.save()
                                painter.setClipRect(sr)
                                painter.setTransform(tf, True)
                                painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                                painter.drawImage(0, 0, img)
                                painter.restore()
                            if use_gaps:
                                painter.setPen(st_pen)
                                painter.setBrush(Qt.BrushStyle.NoBrush)
                                painter.drawRect(sr)
                        else:
                            painter.setPen(st_pen)
                            painter.setBrush(QBrush(QColor(st["color"])))
                            painter.drawRect(sr)
                        if self.show_letters and st.get("letter"):
                            CubeGLViewport._draw_shadow_text(painter, sr.center().x(), sr.center().y(), st["letter"], l_font)
            painter.end()


    class ClickableTokenView(QTextEdit):
        """Move timeline where clicking any move jumps the 3D cube straight to that step."""

        token_clicked = Signal(int)

        def __init__(self, parent=None):
            super().__init__(parent)
            self.setReadOnly(True)
            self._spans = []
            self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)

        def set_tokens(self, tokens, play_step, scheme_dict, stage_starts=None):
            dark_in = is_color_dark(scheme_dict["input_bg"])
            done_col = QColor("#4ADE80" if dark_in else "#15803D")
            cur_bg = QColor(scheme_dict["accent"])
            cur_fg = QColor(contrast_fg(scheme_dict["accent"]))
            todo_fg = QColor(scheme_dict["input_fg"])
            tag_fg = QColor(scheme_dict["accent"])

            fmt_done = QTextCharFormat()
            fmt_done.setForeground(done_col)
            fmt_cur = QTextCharFormat()
            fmt_cur.setBackground(cur_bg)
            fmt_cur.setForeground(cur_fg)
            fmt_todo = QTextCharFormat()
            fmt_todo.setForeground(todo_fg)
            fmt_tag = QTextCharFormat()
            fmt_tag.setForeground(tag_fg)

            self.clear()
            self._spans = []
            cur = self.textCursor()
            if not tokens:
                cur.insertText("(Generate a scramble and click 'Solve Cube' to populate the solution timeline)", fmt_todo)
                return

            starts_map = stage_starts or {}
            pos = 0
            for idx, (b, m) in enumerate(tokens):
                if idx in starts_map:
                    tag = f"[{starts_map[idx]}] "
                    if idx > 0:
                        cur.insertText("  ", fmt_todo)
                        pos += 2
                    cur.insertText(tag, fmt_tag)
                    pos += len(tag)
                tok = f"{b}{m}"
                fmt = fmt_done if idx < play_step else (fmt_cur if idx == play_step else fmt_todo)
                s = pos
                cur.insertText(tok, fmt)
                e = s + len(tok)
                self._spans.append((s, e, idx))
                pos = e
                if idx < len(tokens) - 1:
                    cur.insertText(" ", fmt_todo)
                    pos += 1
            self.moveCursor(QTextCursor.MoveOperation.Start)

        def mousePressEvent(self, event):
            if event.button() == Qt.MouseButton.LeftButton and self._spans:
                cpos = self.cursorForPosition(event.position().toPoint()).position()
                for s, e, idx in self._spans:
                    if s <= cpos <= e:
                        self.token_clicked.emit(idx + 1)
                        event.accept()
                        return
            super().mousePressEvent(event)


    class StageConfigDialog(QDialog):
        """Add or configure any stage in the pipeline (stage type, solve mode, user alg set, depth, or custom moves/rotations)."""

        def __init__(self, parent, all_alg_sets, stage_cfg=None, default_stage_id="oll"):
            super().__init__(parent)
            self.setWindowTitle("Configure Pipeline Stage")
            self.all_alg_sets = all_alg_sets
            self.result_cfg = None
            is_edit = stage_cfg is not None
            cur = dict(stage_cfg) if is_edit else _make_stage(default_stage_id)

            lay = QVBoxLayout(self)
            lay.setContentsMargins(14, 14, 14, 14)
            lay.setSpacing(10)

            grid = QGridLayout()
            grid.setHorizontalSpacing(10)
            grid.setVerticalSpacing(8)

            grid.addWidget(QLabel("Stage Goal:"), 0, 0)
            self.stage_combo = QComboBox()
            self._stage_ids = list(STAGE_ORDER_FOR_UI)
            for sid in self._stage_ids:
                sd = STAGE_DEFS[sid]
                self.stage_combo.addItem(f"[{sd['category']}] {sd['name']}", sid)
            if cur["stage_id"] in self._stage_ids:
                self.stage_combo.setCurrentIndex(self._stage_ids.index(cur["stage_id"]))
            self.stage_combo.currentIndexChanged.connect(self._on_stage_changed)
            grid.addWidget(self.stage_combo, 0, 1)

            self.desc_lbl = QLabel("")
            self.desc_lbl.setWordWrap(True)
            grid.addWidget(self.desc_lbl, 1, 1)

            # Standard solver stage fields
            self.lbl_mode = QLabel("Solve Mode:")
            grid.addWidget(self.lbl_mode, 2, 0)
            self.mode_combo = QComboBox()
            self.mode_combo.addItem("User Algs Only (Strict)", "algs_only")
            self.mode_combo.addItem("User Algs First -> Search Fallback", "algs_first")
            self.mode_combo.addItem("Search Only (Intuitive)", "search_only")
            grid.addWidget(self.mode_combo, 2, 1)

            self.lbl_alg = QLabel("Algorithm Set:")
            grid.addWidget(self.lbl_alg, 3, 0)
            self.alg_combo = QComboBox()
            self._populate_alg_sets()
            grid.addWidget(self.alg_combo, 3, 1)

            self.lbl_depth = QLabel("Max Alg Chain Depth:")
            grid.addWidget(self.lbl_depth, 4, 0)
            self.depth_spin = QSpinBox()
            self.depth_spin.setRange(1, 4)
            self.depth_spin.setValue(int(cur.get("max_depth", 2)))
            self.depth_spin.setToolTip("1 = 1-Look only; 2 = 2-Look chaining; 3–4 = multi-look chaining (great for small custom sets)")
            grid.addWidget(self.depth_spin, 4, 1)

            # Custom Moves / Rotations stage fields
            self.lbl_cname = QLabel("Custom Step Name:")
            grid.addWidget(self.lbl_cname, 5, 0)
            self.ed_cname = QLineEdit(cur.get("custom_name", "Custom Moves / Rotation"))
            self.ed_cname.setPlaceholderText("e.g. Inspection Flip (x2), Rotate y, Setup Trigger...")
            grid.addWidget(self.ed_cname, 5, 1)

            self.lbl_cmoves = QLabel("Moves & Rotations:")
            grid.addWidget(self.lbl_cmoves, 6, 0)
            self.ed_cmoves = QLineEdit(cur.get("custom_moves", ""))
            self.ed_cmoves.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
            self.ed_cmoves.setPlaceholderText("e.g. x2   or   y R U R' U'   or   z' M2 U M2")
            self.ed_cmoves.textChanged.connect(self._refresh_coverage)
            grid.addWidget(self.ed_cmoves, 6, 1)

            self.rot_btn_widget = QWidget()
            rb_lay = QHBoxLayout(self.rot_btn_widget)
            rb_lay.setContentsMargins(0, 0, 0, 0)
            rb_lay.setSpacing(4)
            rb_lay.addWidget(QLabel("Quick Rotate:"))
            for rtok in ("x", "x'", "x2", "y", "y'", "y2", "z", "z'", "z2"):
                rb = QPushButton(rtok)
                rb.setObjectName("compactBtn")
                rb.setFixedWidth(34)
                rb.clicked.connect(lambda _c=False, t=rtok: self._append_custom_token(t))
                rb_lay.addWidget(rb)
            rb_lay.addStretch()
            grid.addWidget(self.rot_btn_widget, 7, 1)

            self.cov_lbl = QLabel("")
            self.cov_lbl.setWordWrap(True)
            grid.addWidget(self.cov_lbl, 8, 1)

            grid.setColumnStretch(1, 1)
            lay.addLayout(grid)

            btns = QHBoxLayout()
            btns.addStretch()
            btn_ok = QPushButton("OK")
            btn_ok.setDefault(True)
            btn_ok.clicked.connect(self._on_ok)
            btn_cancel = QPushButton("Cancel")
            btn_cancel.clicked.connect(self.reject)
            btns.addWidget(btn_ok)
            btns.addWidget(btn_cancel)
            lay.addLayout(btns)

            # Apply initial selections
            idx_m = self.mode_combo.findData(cur.get("mode", "algs_first"))
            if idx_m >= 0:
                self.mode_combo.setCurrentIndex(idx_m)
            idx_a = self.alg_combo.findData(cur.get("alg_set_id", ""))
            if idx_a >= 0:
                self.alg_combo.setCurrentIndex(idx_a)

            self.alg_combo.currentIndexChanged.connect(self._refresh_coverage)
            self.mode_combo.currentIndexChanged.connect(self._refresh_coverage)
            self._on_stage_changed(keep_current=True)
            self.setMinimumWidth(560)

        def _append_custom_token(self, tok):
            cur = self.ed_cmoves.text().strip()
            self.ed_cmoves.setText(f"{cur} {tok}".strip())
            self.ed_cmoves.setFocus()

        def _populate_alg_sets(self):
            self.alg_combo.clear()
            self.alg_combo.addItem("(None — Search Only)", "")
            ordered = sorted(self.all_alg_sets.values(), key=lambda s: (0 if not s.get("locked") else 1, s["category"], s["name"]))
            for s in ordered:
                tag = "[Custom] " if not s.get("locked") else ""
                self.alg_combo.addItem(f"{tag}{s['name']} ({len(s['algs'])})", s["id"])

        def _on_stage_changed(self, _idx=0, keep_current=False):
            sid = self.stage_combo.currentData()
            sd = STAGE_DEFS[sid]
            self.desc_lbl.setText(sd["desc"])
            is_cm = (sid == "custom_moves")
            for w in (self.lbl_mode, self.mode_combo, self.lbl_alg, self.alg_combo, self.lbl_depth, self.depth_spin):
                w.setVisible(not is_cm)
            for w in (self.lbl_cname, self.ed_cname, self.lbl_cmoves, self.ed_cmoves, self.rot_btn_widget):
                w.setVisible(is_cm)
            if not keep_current and not is_cm:
                idx_m = self.mode_combo.findData(sd["default_mode"])
                if idx_m >= 0:
                    self.mode_combo.setCurrentIndex(idx_m)
                idx_a = self.alg_combo.findData(sd["default_alg_set"])
                if idx_a >= 0:
                    self.alg_combo.setCurrentIndex(idx_a)
                self.depth_spin.setValue(sd["max_alg_depth"])
            self._refresh_coverage()

        def _refresh_coverage(self):
            sid = self.stage_combo.currentData()
            if sid == "custom_moves":
                toks, bad = parse_moves(self.ed_cmoves.text())
                rots = sum(1 for b, _m in toks if b in ("x", "y", "z"))
                if not toks and not bad:
                    self.cov_lbl.setText("Enter any WCA moves (R, U, r, M...) and/or cube rotations (x, y, z).")
                elif bad:
                    self.cov_lbl.setText(f"Parsed {len(toks)} valid token(s); invalid token(s): {' '.join(bad)}")
                else:
                    self.cov_lbl.setText(
                        f"Valid: {len(toks)} token(s) • {count_htm(toks)} HTM / {count_stm(toks)} STM "
                        f"({rots} cube rotation{'s' if rots != 1 else ''})."
                    )
                return
            aid = self.alg_combo.currentData()
            if aid and aid in self.all_alg_sets:
                cov = compute_alg_set_coverage(sid, self.all_alg_sets[aid]["algs"])
                self.cov_lbl.setText(f"Coverage preview: {cov}")
            else:
                sd = STAGE_DEFS[sid]
                if sd["has_search"]:
                    self.cov_lbl.setText("No algorithm set attached — will use fast intuitive search.")
                else:
                    self.cov_lbl.setText("Select an algorithm set so this stage can match cases.")

        def _on_ok(self):
            sid = self.stage_combo.currentData()
            if sid == "custom_moves":
                raw_m = self.ed_cmoves.text().strip()
                toks, bad = parse_moves(raw_m)
                if not toks:
                    QMessageBox.warning(self, "Custom Moves", "Enter at least one valid move or cube rotation (e.g. x2, y, R U R' U').")
                    return
                if bad:
                    QMessageBox.warning(self, "Invalid Moves", f"Unrecognized move token(s): {' '.join(bad)}")
                    return
                cname = self.ed_cname.text().strip() or f"Custom: {format_moves(toks)}"
                self.result_cfg = _make_stage("custom_moves", custom_name=cname, custom_moves=format_moves(toks))
                self.accept()
                return

            self.result_cfg = {
                "stage_id": sid,
                "mode": self.mode_combo.currentData(),
                "alg_set_id": self.alg_combo.currentData() or "",
                "max_depth": int(self.depth_spin.value()),
            }
            self.accept()


    class SkinsDialog(QDialog):
        """Interactive Cube Skins manager (images, animated GIF/WebP, looping videos, folder load/save, drag-and-drop)."""

        def __init__(self, parent, skin_manager, on_changed_cb):
            super().__init__(parent)
            self.setWindowTitle("Cube Skins — Custom Face Images, GIFs & Videos")
            self.skins = skin_manager
            self.on_changed_cb = on_changed_cb
            self.setAcceptDrops(True)

            lay = QVBoxLayout(self)
            lay.setContentsMargins(14, 14, 14, 14)
            lay.setSpacing(10)

            tip = QLabel(
                "Assign images, animated GIF/WebP, or looping muted videos to any face of the cube.\n"
                "Tip: Drag & drop a media file onto a face row below (or drop a skin folder anywhere on this window!).\n"
                f"Supported: {skin_format_summary_text()}"
            )
            tip.setWordWrap(True)
            tip.setFont(QFont("Segoe UI", 9))
            lay.addWidget(tip)

            # Global options box
            gbox = QGroupBox("Global Skin Display Options")
            glay = QGridLayout(gbox)
            glay.setHorizontalSpacing(14)
            glay.setVerticalSpacing(6)

            glay.addWidget(QLabel("Sticker Gaps:"), 0, 0)
            self.rb_gaps = QRadioButton("With Cube Gaps (Black Plastic Borders)")
            self.rb_seamless = QRadioButton("Span Cube Gaps (Seamless Picture)")
            self.bg_gaps = QButtonGroup(self)
            self.bg_gaps.addButton(self.rb_gaps)
            self.bg_gaps.addButton(self.rb_seamless)
            self.rb_gaps.setChecked(self.skins.global_gaps)
            self.rb_seamless.setChecked(not self.skins.global_gaps)
            self.rb_gaps.toggled.connect(self._on_global_changed)
            glay.addWidget(self.rb_gaps, 0, 1)
            glay.addWidget(self.rb_seamless, 0, 2)

            glay.addWidget(QLabel("Aspect Fit:"), 1, 0)
            self.rb_crop = QRadioButton("Center-Crop to Square (No Distortion)")
            self.rb_stretch = QRadioButton("Stretch to Fit Square")
            self.bg_crop = QButtonGroup(self)
            self.bg_crop.addButton(self.rb_crop)
            self.bg_crop.addButton(self.rb_stretch)
            self.rb_crop.setChecked(self.skins.crop_mode == "crop")
            self.rb_stretch.setChecked(self.skins.crop_mode == "stretch")
            self.rb_crop.toggled.connect(self._on_global_changed)
            glay.addWidget(self.rb_crop, 1, 1)
            glay.addWidget(self.rb_stretch, 1, 2)
            lay.addWidget(gbox)

            # Action bar
            abar = QHBoxLayout()
            btn_load_folder = QPushButton("Load Skin Folder...")
            btn_load_folder.setToolTip("Auto-load files named U/D/F/B/L/R or top/bottom/front/back/left/right from a folder")
            btn_load_folder.clicked.connect(self._on_load_folder)
            btn_save_folder = QPushButton("Save Custom Skin...")
            btn_save_folder.setToolTip("Copy all assigned skin files into a folder as U.<ext>, D.<ext>, etc.")
            btn_save_folder.clicked.connect(self._on_save_folder)
            self.btn_pause_anim = QPushButton("Pause Animated Skins")
            self.btn_pause_anim.clicked.connect(self._on_toggle_pause)
            btn_clear_all = QPushButton("Clear All Skins")
            btn_clear_all.clicked.connect(self._on_clear_all)
            abar.addWidget(btn_load_folder)
            abar.addWidget(btn_save_folder)
            abar.addWidget(self.btn_pause_anim)
            abar.addStretch()
            abar.addWidget(btn_clear_all)
            lay.addLayout(abar)

            # Per-face rows
            fbox = QGroupBox("Per-Face Skin Assignment")
            flay = QGridLayout(fbox)
            flay.setHorizontalSpacing(8)
            flay.setVerticalSpacing(8)
            flay.addWidget(QLabel("Face"), 0, 0)
            flay.addWidget(QLabel("Preview"), 0, 1)
            flay.addWidget(QLabel("File"), 0, 2)
            flay.addWidget(QLabel("Layout"), 0, 3)
            flay.addWidget(QLabel("Gaps Override"), 0, 4)
            flay.addWidget(QLabel("Actions"), 0, 5)

            self._row_widgets = {}
            face_titles = {
                "U": "U (Top / White)", "D": "D (Bottom / Yellow)",
                "F": "F (Front / Green)", "B": "B (Back / Blue)",
                "L": "L (Left / Orange)", "R": "R (Right / Red)",
            }
            for r_i, fc in enumerate(SKIN_FACE_ORDER, 1):
                lbl_f = QLabel(face_titles[fc])
                lbl_f.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                flay.addWidget(lbl_f, r_i, 0)

                thumb = QLabel()
                thumb.setFixedSize(44, 44)
                thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
                thumb.setFrameShape(QFrame.Shape.Box)
                flay.addWidget(thumb, r_i, 1)

                file_lbl = QLabel("(Default Solid Color)")
                file_lbl.setMinimumWidth(170)
                flay.addWidget(file_lbl, r_i, 2)

                cb_mode = QComboBox()
                cb_mode.addItem("Picture Cube (3x3 Split)", "picture")
                cb_mode.addItem("Repeat on Every Sticker", "repeat")
                cb_mode.currentIndexChanged.connect(lambda _i, f=fc: self._on_face_mode_changed(f))
                flay.addWidget(cb_mode, r_i, 3)

                cb_gaps = QComboBox()
                cb_gaps.addItem("Use Global", "default")
                cb_gaps.addItem("With Gaps", "gaps")
                cb_gaps.addItem("Seamless", "seamless")
                cb_gaps.currentIndexChanged.connect(lambda _i, f=fc: self._on_face_gaps_changed(f))
                flay.addWidget(cb_gaps, r_i, 4)

                act_w = QWidget()
                act_l = QHBoxLayout(act_w)
                act_l.setContentsMargins(0, 0, 0, 0)
                act_l.setSpacing(4)
                b_sel = QPushButton("Browse...")
                b_sel.setObjectName("compactBtn")
                b_sel.clicked.connect(lambda _c=False, f=fc: self._on_browse_face(f))
                b_clr = QPushButton("Clear")
                b_clr.setObjectName("compactBtn")
                b_clr.clicked.connect(lambda _c=False, f=fc: self._on_clear_face(f))
                act_l.addWidget(b_sel)
                act_l.addWidget(b_clr)
                flay.addWidget(act_w, r_i, 5)

                self._row_widgets[fc] = {
                    "thumb": thumb, "file": file_lbl, "mode": cb_mode, "gaps": cb_gaps,
                }
            flay.setColumnStretch(2, 1)
            lay.addWidget(fbox)

            bot = QHBoxLayout()
            bot.addStretch()
            btn_close = QPushButton("Close")
            btn_close.setMinimumWidth(100)
            btn_close.setDefault(True)
            btn_close.clicked.connect(self.accept)
            bot.addWidget(btn_close)
            lay.addLayout(bot)

            self._refresh_ui()
            self.resize(840, 520)

        def _file_filter_string(self):
            all_exts = " ".join(f"*{e}" for e in SKIN_MEDIA_EXTS)
            img_exts = " ".join(f"*{e}" for e in SKIN_IMAGE_EXTS)
            parts = [f"All Supported Skin Media ({all_exts})", f"Images & Animated ({img_exts})"]
            if HAS_MULTIMEDIA:
                vid_exts = " ".join(f"*{e}" for e in VIDEO_EXTS)
                parts.append(f"Videos ({vid_exts})")
            parts.append("All Files (*)")
            return ";;".join(parts)

        def _refresh_ui(self):
            self.btn_pause_anim.setEnabled(self.skins.has_any_animated())
            self.btn_pause_anim.setText(
                "Resume Animated Skins" if self.skins.is_anim_paused() else "Pause Animated Skins"
            )
            for fc in SKIN_FACE_ORDER:
                rw = self._row_widgets[fc]
                cfg = self.skins.get_face_cfg(fc)
                st = self.skins.get_face_render(fc)
                p = cfg["path"]
                rw["file"].setText(os.path.basename(p) if p else "(Default Solid Color)")
                rw["file"].setToolTip(p or "")
                rw["mode"].blockSignals(True)
                idx_m = rw["mode"].findData(cfg["mode"])
                if idx_m >= 0:
                    rw["mode"].setCurrentIndex(idx_m)
                rw["mode"].blockSignals(False)
                rw["gaps"].blockSignals(True)
                idx_g = rw["gaps"].findData(cfg["gaps"])
                if idx_g >= 0:
                    rw["gaps"].setCurrentIndex(idx_g)
                rw["gaps"].blockSignals(False)
                if st is not None and st["qimage"] is not None:
                    pm = QPixmap.fromImage(st["qimage"]).scaled(
                        42, 42, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                    )
                    rw["thumb"].setPixmap(pm)
                    rw["thumb"].setStyleSheet("")
                else:
                    rw["thumb"].setPixmap(QPixmap())
                    rw["thumb"].setText(fc)
                    col = FACE_DEFS[fc]["color"]
                    rw["thumb"].setStyleSheet(f"background: {col}; color: {contrast_fg(col)}; font-weight: 700;")

        def _notify(self):
            self._refresh_ui()
            if callable(self.on_changed_cb):
                self.on_changed_cb()

        def _on_global_changed(self):
            self.skins.set_global_gaps(self.rb_gaps.isChecked())
            self.skins.set_crop_mode("crop" if self.rb_crop.isChecked() else "stretch")
            self._notify()

        def _on_face_mode_changed(self, face):
            self.skins.set_face_mode(face, self._row_widgets[face]["mode"].currentData())
            self._notify()

        def _on_face_gaps_changed(self, face):
            self.skins.set_face_gaps(face, self._row_widgets[face]["gaps"].currentData())
            self._notify()

        def _on_browse_face(self, face):
            path, _ = QFileDialog.getOpenFileName(
                self, f"Select Skin Media for Face {face}", "", self._file_filter_string()
            )
            if not path:
                return
            ok, err = self.skins.set_face_media(face, path)
            if not ok:
                QMessageBox.warning(self, "Skin Load Error", err)
            self._notify()

        def _on_clear_face(self, face):
            self.skins.clear_face(face)
            self._notify()

        def _on_clear_all(self):
            self.skins.clear_all()
            self._notify()

        def _on_toggle_pause(self):
            self.skins.set_anim_paused(not self.skins.is_anim_paused())
            self._notify()

        def _on_load_folder(self):
            folder = QFileDialog.getExistingDirectory(self, "Select Cube Skin Folder")
            if not folder:
                return
            loaded, errs = self.skins.load_from_folder(folder)
            self._notify()
            if loaded == 0:
                QMessageBox.information(
                    self, "Load Skin Folder",
                    "No face files matched in that folder.\nName files U/D/F/B/L/R (or top/bottom/front/back/left/right)."
                )
            elif errs:
                QMessageBox.warning(self, "Skin Folder Warnings", f"Loaded {loaded} face(s).\n\n" + "\n".join(errs))

        def _on_save_folder(self):
            if not self.skins.has_any_skin():
                QMessageBox.information(self, "Save Custom Skin", "Assign at least one face skin before saving.")
                return
            folder = QFileDialog.getExistingDirectory(self, "Choose Destination Folder for Custom Skin")
            if not folder:
                return
            try:
                cnt = self.skins.save_to_folder(folder)
                QMessageBox.information(self, "Save Custom Skin", f"Saved {cnt} skin file(s) to:\n{folder}")
            except Exception as exc:
                QMessageBox.warning(self, "Save Custom Skin Error", str(exc))

        def dragEnterEvent(self, event):
            if event.mimeData().hasUrls():
                event.acceptProposedAction()
            else:
                super().dragEnterEvent(event)

        def dropEvent(self, event):
            urls = event.mimeData().urls()
            paths = [u.toLocalFile() for u in urls if u.isLocalFile()]
            if not paths:
                return
            if len(paths) == 1 and os.path.isdir(paths[0]):
                loaded, _errs = self.skins.load_from_folder(paths[0])
                self._notify()
                if loaded == 0:
                    QMessageBox.information(self, "Drop Skin Folder", "No U/D/F/B/L/R media files found in dropped folder.")
                return
            # Find closest face row by vertical coordinate of drop
            drop_y = event.position().y()
            best_fc = "F"
            best_dist = 1e9
            for fc in SKIN_FACE_ORDER:
                w = self._row_widgets[fc]["thumb"]
                cy = w.mapTo(self, w.rect().center()).y()
                d = abs(drop_y - cy)
                if d < best_dist:
                    best_dist = d
                    best_fc = fc
            if len(paths) == 1:
                ok, err = self.skins.set_face_media(best_fc, paths[0])
                if not ok:
                    QMessageBox.warning(self, "Skin Drop Error", err)
            else:
                for fc, p in zip(SKIN_FACE_ORDER, paths):
                    if os.path.isfile(p):
                        self.skins.set_face_media(fc, p)
            self._notify()


    class HelpDialog(QDialog):
        """Tabbed in-app User Guide covering Quick Start, all 12 Methods, Custom Algs/JSON, Cube Skins, Benchmarking, and Shortcuts."""

        def __init__(self, parent, theme_dict):
            super().__init__(parent)
            self.setWindowTitle(f"User Guide — {APP_NAME} (v{APP_VERSION})")
            lay = QVBoxLayout(self)
            lay.setContentsMargins(14, 14, 14, 12)
            lay.setSpacing(10)

            hdr = QLabel(f"{APP_NAME} — User Guide (v{APP_VERSION})")
            hdr.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            hdr.setStyleSheet(f"color: {theme_dict['accent']};")
            lay.addWidget(hdr)

            tabs = QTabWidget()
            for title, body in HELP_PAGES:
                te = QPlainTextEdit()
                te.setReadOnly(True)
                te.setPlainText(body.strip())
                te.setFont(QFont("Segoe UI", 9.5))
                tabs.addTab(te, title)
            lay.addWidget(tabs, 1)

            row = QHBoxLayout()
            row.addStretch()
            btn_ok = QPushButton("Close")
            btn_ok.setMinimumWidth(96)
            btn_ok.clicked.connect(self.accept)
            row.addWidget(btn_ok)
            row.addStretch()
            lay.addLayout(row)
            self.resize(740, 520)


    class PatchNotesDialog(QDialog):
        def __init__(self, parent, theme_dict):
            super().__init__(parent)
            self.setWindowTitle(f"Patch Notes — {APP_NAME} (v{APP_VERSION})")
            lay = QVBoxLayout(self)
            lay.setContentsMargins(16, 16, 16, 14)
            lay.setSpacing(10)

            hdr = QLabel(f"{APP_NAME} — Patch Notes (v{APP_VERSION})")
            hdr.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            hdr.setStyleSheet(f"color: {theme_dict['accent']};")
            lay.addWidget(hdr)

            txt = QPlainTextEdit()
            txt.setReadOnly(True)
            txt.setPlainText(PATCH_NOTES.strip())
            txt.setFont(QFont("Segoe UI", 9.5))
            lay.addWidget(txt, 1)

            row = QHBoxLayout()
            row.addStretch()
            btn_ok = QPushButton("Close")
            btn_ok.setMinimumWidth(96)
            btn_ok.clicked.connect(self.accept)
            row.addWidget(btn_ok)
            row.addStretch()
            lay.addLayout(row)

            self.resize(660, 480)


    class AboutDialog(QDialog):
        def __init__(self, parent, theme_dict):
            super().__init__(parent)
            self.setWindowTitle(f"About — Version {APP_VERSION}")
            lay = QVBoxLayout(self)
            lay.setContentsMargins(20, 20, 20, 18)
            lay.setSpacing(8)

            t = QLabel(APP_NAME)
            t.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            t.setWordWrap(True)
            t.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(t)

            ver = QLabel(f"Version {APP_VERSION} (PySide6 + OpenGL GPU)")
            ver.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ver.setStyleSheet(f"color: {theme_dict['accent']};")
            lay.addWidget(ver)

            sep1 = QFrame()
            sep1.setFrameShape(QFrame.Shape.HLine)
            lay.addWidget(sep1)

            p_lbl = QLabel(f"Prompted by: {APP_PROMPTED_BY}")
            p_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_lbl = QLabel(f"Coded by: {APP_CODED_BY}")
            c_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            r_lbl = QLabel(APP_REVISION_CREDIT)
            r_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(p_lbl)
            lay.addWidget(c_lbl)
            lay.addWidget(r_lbl)

            sep2 = QFrame()
            sep2.setFrameShape(QFrame.Shape.HLine)
            lay.addWidget(sep2)

            info = QLabel(
                "Standalone 3x3x3 Rubik's Cube scramble generator & composable method solver.\n"
                "Includes 12 built-in methods (Beginner LBL, Don Taylor 1980, CFOP, Roux, ZZ,\n"
                "Petrus, Mehta-OS, Corners-First, Old Pochmann 3BLD + Speffz Memo) plus Custom/\n"
                "Hybrid pipelines, First-Face & Top-First orientation, custom moves/rotations,\n"
                "bundled JSON import/export, full Cube Skins (images/GIFs/videos), step-by-step\n"
                "pause playback, and batch benchmarking (JSON/CSV/TXT/MD).\n\n"
                "Method & Algorithm Credits:\n"
                "• Don Taylor (1980) — Mastering Rubik's Cube\n"
                "• OLL / PLL: Speedsolving.com Wiki, J Perm, CubeSkills\n"
                "• Roux CMLL & LSE: Gilles Roux, Kian Mansour\n"
                "• ZZ COLL / Petrus / Mehta / Corners-First / Old Pochmann:\n"
                "  Zbigniew Zborowski, Phil Yu, Lars Petrus, Yash Mehta, Marc Waterman, Stefan Pochmann"
            )
            info.setAlignment(Qt.AlignmentFlag.AlignCenter)
            info.setWordWrap(True)
            info.setFont(QFont("Segoe UI", 9))
            lay.addWidget(info)

            mm_str = "QtMultimedia OK" if HAS_MULTIMEDIA else "No QtMultimedia"
            env_lbl = QLabel(
                f"Python {platform.python_version()}  •  PySide6 {PYSIDE6_VERSION}  •  PyOpenGL {PYOPENGL_VERSION}  •  {mm_str}"
            )
            env_lbl.setFont(QFont("Consolas", 8.5))
            env_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(env_lbl)

            row = QHBoxLayout()
            row.addStretch()
            btn_ug = QPushButton("User Guide...")
            btn_ug.setMinimumWidth(110)
            btn_ug.clicked.connect(lambda: HelpDialog(self, theme_dict).exec())
            btn_pn = QPushButton("Patch Notes...")
            btn_pn.setMinimumWidth(110)
            btn_pn.clicked.connect(lambda: PatchNotesDialog(self, theme_dict).exec())
            btn_ok = QPushButton("OK")
            btn_ok.setMinimumWidth(96)
            btn_ok.setDefault(True)
            btn_ok.clicked.connect(self.accept)
            row.addWidget(btn_ug)
            row.addWidget(btn_pn)
            row.addWidget(btn_ok)
            row.addStretch()
            lay.addLayout(row)
            self.setFixedWidth(600)



# ==============================================================================
# SECTION 9: Main PySide6 Desktop Application (RubiksMethodApp)
# ==============================================================================

if HAS_PYSIDE6:
    class RubiksMethodApp(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle(f"{APP_NAME} (v{APP_VERSION})")
            self.resize(1460, 900)
            self.setMinimumSize(1120, 700)
            self.setAcceptDrops(True)

            self.settings = load_settings()
            self.theme_name = self.settings.get("theme", DEFAULT_THEME)
            self.projection = self.settings.get("projection", DEFAULT_PROJECTION)
            self.view_elev_deg = float(self.settings.get("view_elev_deg", DEFAULT_VIEW_ELEV))
            self.view_yaw_deg = float(self.settings.get("view_yaw_deg", DEFAULT_VIEW_YAW))
            self.show_labels = bool(self.settings.get("show_labels", True))
            self.show_letters = bool(self.settings.get("show_letters", True))
            self.show_net = bool(self.settings.get("show_net", True))
            self.play_tps = TPS_STEPS[nearest_tps_index(self.settings.get("play_tps", DEFAULT_TPS))]
            self.pause_each_step = bool(self.settings.get("pause_each_step", False))
            self.first_face = self.settings.get("first_face", DEFAULT_FIRST_FACE)
            if self.first_face not in FIRST_FACE_MAP:
                self.first_face = DEFAULT_FIRST_FACE
            self.allow_override = bool(self.settings.get("allow_incompatible_override", False))
            self.method_category_filter = self.settings.get("method_category_filter", "All Methods")
            if self.method_category_filter not in METHOD_CATEGORIES:
                self.method_category_filter = "All Methods"

            # Cube Skins manager (images, animated GIF/WebP, optional looping video)
            self.skins = SkinManager(self)
            self.skins.apply_settings_dict(self.settings.get("skins", default_skins_settings()))

            # Merge built-in + custom algorithm sets and method profiles
            self.all_alg_sets = copy.deepcopy(BUILTIN_ALG_SETS)
            for sid, sdata in self.settings.get("custom_alg_sets", {}).items():
                if isinstance(sdata, dict) and "name" in sdata and "algs" in sdata:
                    sdata = dict(sdata)
                    sdata["id"] = sid
                    sdata["locked"] = False
                    sdata["algs"] = [(str(a[0]), str(a[1])) for a in sdata["algs"] if len(a) >= 2]
                    self.all_alg_sets[sid] = sdata

            self.custom_methods = list(self.settings.get("custom_methods", []))
            self.solver = MethodSolver(self.all_alg_sets)

            # Working method state (mutable pipeline copy)
            self.active_method = copy.deepcopy(self._find_method_by_id(self.settings.get("active_method_id", "cfop_full")))

            # Visual cube & camera state
            self.nxn_cube = NxNCubeState(3)
            self.view_base_mat = build_view_base_matrix(self.view_elev_deg, self.view_yaw_deg)
            self.view_front_dir = mat_vec(self.view_base_mat, (0.0, 0.0, 1.0))
            self.view_top_dir = mat_vec(self.view_base_mat, (0.0, 1.0, 0.0))
            self.cube_orient_mat = flat_matrix_for("F", "U")
            self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)

            # Drag state (1-axis snap on release, matching v91b)
            self.drag_start = (0.0, 0.0)
            self.last_mouse = (0.0, 0.0)
            self.drag_axis = None
            self.drag_side = "left"
            self.drag_angle = 0.0
            self.is_dragging = False
            self.cube_anim_state = None

            # Playback state
            self.current_scramble_tokens = []
            self.last_solve_result = None
            self.play_tokens = []
            self.play_step = 0
            self.stage_starts_map = {}
            self.stage_end_steps = {}
            self._paused_stage_note = ""
            self.is_playing = False
            self.play_dir = 1
            self.anim_state = None
            self.last_benchmark_data = None
            self._syncing_ui = False

            self.anim_timer = QTimer(self)
            self.anim_timer.setSingleShot(True)
            self.anim_timer.timeout.connect(self._tick_animation)

            self.snap_timer = QTimer(self)
            self.snap_timer.setSingleShot(True)
            self.snap_timer.timeout.connect(self._tick_snap_release)

            self._build_menu_bar()
            self._build_ui()
            self.skins.frame_updated.connect(self._on_skin_frame_updated)
            self._sync_skin_menu_state()
            self._refresh_method_combo()
            self._refresh_first_face_hint()
            self._refresh_pipeline_tree()
            self._refresh_alg_sets_list()
            self._refresh_bench_methods_list()
            self.apply_theme()

            # Start with a fresh solved cube at default viewpoint
            self._reset_cube_and_view()

        # ------------------------------------------------------------------
        # Data Helpers & Persistence
        # ------------------------------------------------------------------

        def _all_methods(self):
            return list(BUILTIN_METHODS) + list(self.custom_methods)

        def _find_method_by_id(self, mid):
            for m in self._all_methods():
                if m.get("id") == mid:
                    return m
            return BUILTIN_METHODS[2]  # CFOP Full default

        def _persist_all(self):
            self.settings["theme"] = self.theme_name
            self.settings["projection"] = self.projection
            self.settings["view_elev_deg"] = self.view_elev_deg
            self.settings["view_yaw_deg"] = self.view_yaw_deg
            self.settings["show_labels"] = self.show_labels
            self.settings["show_letters"] = self.show_letters
            self.settings["show_net"] = self.show_net
            self.settings["play_tps"] = self.play_tps
            self.settings["pause_each_step"] = self.pause_each_step
            self.settings["first_face"] = self.first_face
            self.settings["allow_incompatible_override"] = self.allow_override
            self.settings["active_method_id"] = self.active_method.get("id", "cfop_full")
            self.settings["method_category_filter"] = self.method_category_filter
            self.settings["custom_methods"] = list(self.custom_methods)
            self.settings["custom_alg_sets"] = {
                sid: {
                    "id": sid,
                    "name": s["name"],
                    "category": s.get("category", "Custom"),
                    "stage_hints": s.get("stage_hints", []),
                    "algs": [[a[0], a[1]] for a in s.get("algs", [])],
                }
                for sid, s in self.all_alg_sets.items()
                if not s.get("locked")
            }
            self.settings["skins"] = self.skins.export_settings_dict()
            save_settings(self.settings)

        def changeEvent(self, event):
            if event.type() == QEvent.Type.WindowStateChange and hasattr(self, "skins"):
                self.skins.set_minimized_paused(bool(self.windowState() & Qt.WindowState.WindowMinimized))
            super().changeEvent(event)

        def dragEnterEvent(self, event):
            if event.mimeData().hasUrls():
                event.acceptProposedAction()
            else:
                super().dragEnterEvent(event)

        def dropEvent(self, event):
            urls = event.mimeData().urls()
            paths = [u.toLocalFile() for u in urls if u.isLocalFile()]
            if not paths:
                return
            first = paths[0]
            if len(paths) == 1 and os.path.isdir(first):
                loaded, errs = self.skins.load_from_folder(first)
                self._sync_skin_menu_state()
                self._persist_all()
                self._render_cubes()
                if loaded == 0:
                    QMessageBox.information(
                        self, "Drop Skin Folder",
                        "No U/D/F/B/L/R media files found in the dropped folder."
                    )
                elif errs:
                    QMessageBox.warning(self, "Skin Folder Warnings", "\n".join(errs))
                return
            if len(paths) == 1 and os.path.splitext(first)[1].lower() == ".json":
                self._import_method_json_from_path(first)
                return
            # Media file(s): apply single file to currently front-facing face, or multiple across faces
            media_paths = [p for p in paths if os.path.isfile(p) and os.path.splitext(p)[1].lower() in SKIN_MEDIA_EXTS]
            if not media_paths:
                return
            if len(media_paths) == 1:
                tf, _tt = self._detect_view_faces()
                ok, err = self.skins.set_face_media(tf, media_paths[0])
                if not ok:
                    QMessageBox.warning(self, "Skin Drop Error", err)
            else:
                for fc, mp in zip(SKIN_FACE_ORDER, media_paths):
                    self.skins.set_face_media(fc, mp)
            self._sync_skin_menu_state()
            self._persist_all()
            self._render_cubes()

        def closeEvent(self, event):
            self.anim_timer.stop()
            self.snap_timer.stop()
            self._persist_all()
            if hasattr(self, "skins"):
                self.skins.shutdown()
            if hasattr(self, "viewport"):
                self.viewport.cleanup_gl()
            super().closeEvent(event)

        # ------------------------------------------------------------------
        # Menu Bar
        # ------------------------------------------------------------------

        def _build_menu_bar(self):
            mb = self.menuBar()

            file_m = mb.addMenu("File")
            file_m.addAction("Import Method Profile (JSON)...", self._import_method_json)
            file_m.addAction("Export Active Method Profile (JSON)...", self._export_method_json)
            file_m.addSeparator()
            act_snap = file_m.addAction("Save Cube Snapshot (PNG)...", self._on_save_snapshot_png)
            act_snap.setShortcut("F12")
            file_m.addSeparator()
            file_m.addAction("Export Last Benchmark...", lambda: self._export_benchmark_prompt("json"))
            file_m.addSeparator()
            file_m.addAction("Exit", self.close)

            cube_m = mb.addMenu("Cube")
            act_scr = cube_m.addAction("Generate Random Scramble", self._on_random_scramble)
            act_scr.setShortcut("Ctrl+N")
            act_solve = cube_m.addAction("Solve Cube", self._on_solve_cube)
            act_solve.setShortcut("Ctrl+Return")
            act_pp = cube_m.addAction("Play / Pause Solution", self._toggle_play_pause)
            act_pp.setShortcut("Ctrl+Space")
            cube_m.addSeparator()
            act_reset = cube_m.addAction("Reset Cube (Solved + Default View)", self._reset_cube_and_view)
            act_reset.setShortcut("Ctrl+R")

            skin_m = mb.addMenu("Cube Skin")
            skin_m.addAction("Manage Cube Skins...", self._on_open_skins_dialog)
            skin_m.addAction("Load Skin Folder...", self._on_load_skin_folder)
            skin_m.addAction("Save Custom Skin...", self._on_save_skin_folder)
            skin_m.addSeparator()
            self.act_pause_skins = QAction("Pause Animated Skins", self, checkable=True)
            self.act_pause_skins.triggered.connect(self._on_toggle_skin_pause)
            skin_m.addAction(self.act_pause_skins)
            skin_m.addSeparator()
            skin_m.addAction("Clear All Skins", self._on_clear_all_skins)

            self.themes_menu = mb.addMenu("UI Themes")
            self.theme_group = QActionGroup(self)
            self.theme_group.setExclusive(True)
            self.theme_actions = {}
            for name in BUILTIN_SCHEMES:
                act = QAction(name, self, checkable=True)
                act.setChecked(name == self.theme_name)
                act.triggered.connect(lambda _c=False, n=name: self._set_theme(n))
                self.theme_group.addAction(act)
                self.themes_menu.addAction(act)
                self.theme_actions[name] = act

            help_m = mb.addMenu("Help")
            act_ug = help_m.addAction("User Guide...", lambda: HelpDialog(self, self.get_scheme()).exec())
            act_ug.setShortcut("F1")
            help_m.addAction("Patch Notes...", lambda: PatchNotesDialog(self, self.get_scheme()).exec())
            help_m.addSeparator()
            help_m.addAction("About...", lambda: AboutDialog(self, self.get_scheme()).exec())

        # ------------------------------------------------------------------
        # Cube Skin Actions & PNG Snapshot
        # ------------------------------------------------------------------

        def _on_skin_frame_updated(self, _face):
            self._render_cubes()

        def _sync_skin_menu_state(self):
            if hasattr(self, "act_pause_skins"):
                self.act_pause_skins.setEnabled(self.skins.has_any_animated())
                self.act_pause_skins.blockSignals(True)
                self.act_pause_skins.setChecked(self.skins.is_anim_paused())
                self.act_pause_skins.blockSignals(False)

        def _on_skins_changed(self):
            self._sync_skin_menu_state()
            self._persist_all()
            self._render_cubes()

        def _on_open_skins_dialog(self):
            dlg = SkinsDialog(self, self.skins, self._on_skins_changed)
            dlg.exec()
            self._on_skins_changed()

        def _on_load_skin_folder(self):
            folder = QFileDialog.getExistingDirectory(self, "Select Cube Skin Folder")
            if not folder:
                return
            loaded, errs = self.skins.load_from_folder(folder)
            self._on_skins_changed()
            if loaded == 0:
                QMessageBox.information(
                    self, "Load Skin Folder",
                    "No face files matched in that folder.\nName files U/D/F/B/L/R (or top/bottom/front/back/left/right)."
                )
            elif errs:
                QMessageBox.warning(self, "Skin Folder Warnings", f"Loaded {loaded} face(s).\n\n" + "\n".join(errs))

        def _on_save_skin_folder(self):
            if not self.skins.has_any_skin():
                QMessageBox.information(self, "Save Custom Skin", "Assign at least one face skin first (Cube Skin -> Manage Cube Skins...).")
                return
            folder = QFileDialog.getExistingDirectory(self, "Choose Destination Folder for Custom Skin")
            if not folder:
                return
            try:
                cnt = self.skins.save_to_folder(folder)
                QMessageBox.information(self, "Save Custom Skin", f"Saved {cnt} skin file(s) to:\n{folder}")
            except Exception as exc:
                QMessageBox.warning(self, "Save Custom Skin Error", str(exc))

        def _on_toggle_skin_pause(self, checked):
            self.skins.set_anim_paused(bool(checked))
            self._on_skins_changed()

        def _on_clear_all_skins(self):
            self.skins.clear_all()
            self._on_skins_changed()

        def _on_save_snapshot_png(self):
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            path, _ = QFileDialog.getSaveFileName(
                self, "Save Cube Snapshot (PNG)", f"rubiks_cube_snapshot_{ts}.png", "PNG Image (*.png)"
            )
            if not path:
                return
            try:
                if HAS_QT_OPENGL and isinstance(self.viewport, QOpenGLWidget):
                    img = self.viewport.grabFramebuffer()
                    ok = img.save(path, "PNG")
                else:
                    pm = self.viewport.grab()
                    ok = pm.save(path, "PNG")
                if not ok:
                    raise RuntimeError("Qt could not write the PNG snapshot file.")
                self.solve_summary_lbl.setText(f"Saved 3D cube snapshot to {os.path.basename(path)}")
            except Exception as exc:
                QMessageBox.warning(self, "Snapshot Error", str(exc))

        # ------------------------------------------------------------------
        # UI Construction
        # ------------------------------------------------------------------

        def _build_ui(self):
            central = QWidget()
            self.setCentralWidget(central)
            root = QVBoxLayout(central)
            root.setContentsMargins(8, 8, 8, 8)

            self.splitter = QSplitter(Qt.Orientation.Horizontal)
            self.splitter.setChildrenCollapsible(False)
            root.addWidget(self.splitter, 1)

            # ================= LEFT PANE: 3D CUBE, 2D NET, SCRAMBLE & PLAYBACK =================
            left = QWidget()
            llay = QVBoxLayout(left)
            llay.setContentsMargins(0, 0, 4, 0)
            llay.setSpacing(6)

            # Scramble & Cube Action Bar
            scr_box = QGroupBox("3x3x3 Scramble && Cube Controls")
            sbl = QVBoxLayout(scr_box)
            sbl.setSpacing(6)

            scr_row1 = QHBoxLayout()
            scr_row1.setSpacing(6)
            self.scramble_edit = QLineEdit()
            self.scramble_edit.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
            self.scramble_edit.setPlaceholderText("Click 'Random Scramble' or type/paste moves (e.g. R U R' F2 D' L)...")
            scr_row1.addWidget(self.scramble_edit, 1)
            sbl.addLayout(scr_row1)

            scr_row2 = QHBoxLayout()
            scr_row2.setSpacing(6)
            btn_rand = QPushButton("Random Scramble")
            btn_rand.clicked.connect(self._on_random_scramble)
            btn_apply = QPushButton("Apply Scramble")
            btn_apply.clicked.connect(self._on_apply_scramble)
            btn_reset_cube = QPushButton("Reset Cube")
            btn_reset_cube.setToolTip("Reset the cube to solved AND return the 3D camera to the default viewpoint")
            btn_reset_cube.clicked.connect(self._reset_cube_and_view)
            btn_solve_quick = QPushButton("Solve Cube ▶")
            btn_solve_quick.setObjectName("primaryBtn")
            btn_solve_quick.clicked.connect(self._on_solve_cube)

            scr_row2.addWidget(btn_rand)
            scr_row2.addWidget(btn_apply)
            scr_row2.addWidget(btn_reset_cube)
            scr_row2.addStretch()
            scr_row2.addWidget(btn_solve_quick)
            sbl.addLayout(scr_row2)
            llay.addWidget(scr_box)

            # 3D Viewport + Optional 2D Net
            vp_frame = QFrame()
            vp_frame.setObjectName("viewportFrame")
            vpf = QVBoxLayout(vp_frame)
            vpf.setContentsMargins(1, 1, 1, 1)
            self.viewport = CubeGLViewport(vp_frame)
            self.viewport.mouse_pressed.connect(self._on_left_press)
            self.viewport.mouse_dragged.connect(self._on_mouse_drag)
            self.viewport.mouse_released.connect(self._on_mouse_release)
            vpf.addWidget(self.viewport)
            llay.addWidget(vp_frame, 3)

            view_row = QHBoxLayout()
            view_row.setSpacing(10)
            self.chk_labels = QCheckBox("FRONT / TOP Labels")
            self.chk_labels.setChecked(self.show_labels)
            self.chk_labels.toggled.connect(self._on_toggle_labels)
            self.chk_letters = QCheckBox("Center Letters")
            self.chk_letters.setChecked(self.show_letters)
            self.chk_letters.toggled.connect(self._on_toggle_letters)
            self.chk_net = QCheckBox("Show 2D Net")
            self.chk_net.setChecked(self.show_net)
            self.chk_net.toggled.connect(self._on_toggle_net)
            self.chk_iso = QCheckBox("Isometric")
            self.chk_iso.setChecked(self.projection == "iso")
            self.chk_iso.toggled.connect(self._on_toggle_iso)
            view_row.addWidget(self.chk_labels)
            view_row.addWidget(self.chk_letters)
            view_row.addWidget(self.chk_net)
            view_row.addWidget(self.chk_iso)
            view_row.addStretch()
            drag_lbl = QLabel("Drag cube to rotate (snaps to 90°)")
            drag_lbl.setFont(QFont("Segoe UI", 8))
            view_row.addWidget(drag_lbl)
            llay.addLayout(view_row)

            self.net_2d = CubeNet2DWidget()
            self.net_2d.setFixedHeight(162)
            self.net_2d.setVisible(self.show_net)
            llay.addWidget(self.net_2d)

            # Stage-Aware Playback Controls
            pb_box = QGroupBox("Solution Playback && Timeline")
            pbl = QVBoxLayout(pb_box)
            pbl.setSpacing(5)

            pb_hdr = QHBoxLayout()
            self.step_lbl = QLabel("Step 0 / 0")
            self.step_lbl.setFont(QFont("Consolas", 9.5, QFont.Weight.Bold))
            pb_hdr.addWidget(self.step_lbl, 1)
            self.chk_pause_step = QCheckBox("Pause after each step")
            self.chk_pause_step.setChecked(self.pause_each_step)
            self.chk_pause_step.setToolTip("Automatically pause playback at the end of every stage; press Play to continue to the next stage")
            self.chk_pause_step.toggled.connect(self._on_toggle_pause_step)
            pb_hdr.addWidget(self.chk_pause_step)
            self.stage_jump_combo = QComboBox()
            self.stage_jump_combo.setMinimumWidth(185)
            self.stage_jump_combo.currentIndexChanged.connect(self._on_stage_jump_selected)
            pb_hdr.addWidget(QLabel("Stage:"))
            pb_hdr.addWidget(self.stage_jump_combo)
            pbl.addLayout(pb_hdr)

            self.token_view = ClickableTokenView()
            self.token_view.setFixedHeight(66)
            self.token_view.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
            self.token_view.token_clicked.connect(self._seek_step)
            pbl.addWidget(self.token_view)

            self.timeline_slider = QSlider(Qt.Orientation.Horizontal)
            self.timeline_slider.setRange(0, 0)
            self.timeline_slider.valueChanged.connect(self._on_timeline_slide)
            pbl.addWidget(self.timeline_slider)

            tr_row = QHBoxLayout()
            tr_row.setSpacing(4)
            for txt, cb in [
                ("|< Start", lambda: self._seek_step(0)),
                ("< Step", self._step_back),
                ("◀ Back", self._play_back),
                ("⏸ Pause", self._pause_playback),
                ("Play ▶", self._play_fwd),
                ("Step >", self._step_fwd),
            ]:
                b = QPushButton(txt)
                b.setObjectName("compactBtn")
                b.clicked.connect(cb)
                tr_row.addWidget(b)
            tr_row.addSpacing(8)
            tr_row.addWidget(QLabel("TPS:"))
            self.tps_slider = QSlider(Qt.Orientation.Horizontal)
            self.tps_slider.setRange(0, len(TPS_STEPS) - 1)
            self.tps_slider.setValue(nearest_tps_index(self.play_tps))
            self.tps_slider.setFixedWidth(120)
            self.tps_slider.valueChanged.connect(self._on_tps_changed)
            tr_row.addWidget(self.tps_slider)
            self.tps_lbl = QLabel(format_tps_label(self.play_tps))
            self.tps_lbl.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
            self.tps_lbl.setFixedWidth(64)
            tr_row.addWidget(self.tps_lbl)
            pbl.addLayout(tr_row)
            llay.addWidget(pb_box)

            # ================= RIGHT PANE: 3 WORKSPACE TABS =================
            self.tabs = QTabWidget()
            self.tab_solve = QWidget()
            self.tab_algs = QWidget()
            self.tab_bench = QWidget()
            self.tabs.addTab(self.tab_solve, "Method && Solve")
            self.tabs.addTab(self.tab_algs, "Algorithm Sets")
            self.tabs.addTab(self.tab_bench, "Batch Benchmark && Export")

            self._build_solve_tab()
            self._build_algs_tab()
            self._build_bench_tab()

            self.splitter.addWidget(left)
            self.splitter.addWidget(self.tabs)
            self.splitter.setSizes([680, 760])

        # --- Tab 1: Method Builder & Solve Breakdown ---
        def _build_solve_tab(self):
            lay = QVBoxLayout(self.tab_solve)
            lay.setContentsMargins(8, 8, 8, 8)
            lay.setSpacing(8)

            # Method Preset Bar
            m_box = QGroupBox("Method Profile (Pick a Category Preset or Mix Stages Freely)")
            ml = QVBoxLayout(m_box)
            ml.setSpacing(6)

            r1 = QHBoxLayout()
            r1.setSpacing(6)
            r1.addWidget(QLabel("Category:"))
            self.category_combo = QComboBox()
            self.category_combo.setMinimumWidth(130)
            for cat in METHOD_CATEGORIES:
                self.category_combo.addItem(cat, cat)
            c_idx = self.category_combo.findData(self.method_category_filter)
            if c_idx >= 0:
                self.category_combo.setCurrentIndex(c_idx)
            self.category_combo.currentIndexChanged.connect(self._on_category_changed)
            r1.addWidget(self.category_combo)

            r1.addWidget(QLabel("Method:"))
            self.method_combo = QComboBox()
            self.method_combo.currentIndexChanged.connect(self._on_method_selected)
            r1.addWidget(self.method_combo, 1)

            btn_save_m = QPushButton("Save as Custom...")
            btn_save_m.clicked.connect(self._on_save_custom_method)
            self.btn_del_m = QPushButton("Delete")
            self.btn_del_m.clicked.connect(self._on_delete_custom_method)
            r1.addWidget(btn_save_m)
            r1.addWidget(self.btn_del_m)
            ml.addLayout(r1)

            # First Face (Starting Orientation / Top-First / Color Neutrality)
            r_ff = QHBoxLayout()
            r_ff.setSpacing(6)
            self.first_face_lbl = QLabel("First Face Solved (Bottom / D):")
            r_ff.addWidget(self.first_face_lbl)
            self.first_face_combo = QComboBox()
            for fkey, flbl, frot in FIRST_FACE_OPTIONS:
                hint = f" [{frot}]" if frot else (" [no rot]" if frot == "" else "")
                self.first_face_combo.addItem(f"{flbl}{hint}", fkey)
            ff_idx = self.first_face_combo.findData(self.first_face)
            if ff_idx >= 0:
                self.first_face_combo.setCurrentIndex(ff_idx)
            self.first_face_combo.setToolTip(
                "Choose which face color is solved first (placed on Bottom/D for most methods, "
                "or on Top/U for Top-First methods like Don Taylor 1980), or choose Auto (Color Neutral) "
                "to test all 6 faces and pick the shortest solve."
            )
            self.first_face_combo.currentIndexChanged.connect(self._on_first_face_changed)
            r_ff.addWidget(self.first_face_combo, 1)
            ml.addLayout(r_ff)

            # Pipeline Stages Tree
            self.pipe_tree = QTreeWidget()
            self.pipe_tree.setColumnCount(5)
            self.pipe_tree.setHeaderLabels(["#", "Stage Goal", "Solve Mode", "Algorithm Set / Moves", "Depth"])
            self.pipe_tree.setRootIsDecorated(False)
            self.pipe_tree.setAlternatingRowColors(True)
            self.pipe_tree.setMinimumHeight(165)
            hdr = self.pipe_tree.header()
            hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
            hdr.resizeSection(0, 30)
            hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
            hdr.resizeSection(1, 200)
            hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
            hdr.resizeSection(2, 135)
            hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
            hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
            hdr.resizeSection(4, 48)
            self.pipe_tree.itemDoubleClicked.connect(lambda _i, _c: self._on_edit_stage())
            ml.addWidget(self.pipe_tree)

            pbtns = QHBoxLayout()
            pbtns.setSpacing(5)
            for txt, cb in [
                ("+ Add Stage", self._on_add_stage),
                ("+ Custom Moves/Rot", self._on_add_custom_moves_stage),
                ("Edit Stage...", self._on_edit_stage),
                ("▲ Up", lambda: self._move_stage(-1)),
                ("▼ Down", lambda: self._move_stage(+1)),
                ("Remove", self._on_remove_stage),
            ]:
                b = QPushButton(txt)
                b.setObjectName("compactBtn")
                b.clicked.connect(cb)
                pbtns.addWidget(b)
            pbtns.addStretch()
            ml.addLayout(pbtns)

            # Compatibility Guard + Override Checkbox
            comp_row = QHBoxLayout()
            comp_row.setSpacing(8)
            self.compat_lbl = QLabel("Pipeline Compatible")
            self.compat_lbl.setWordWrap(True)
            comp_row.addWidget(self.compat_lbl, 1)

            self.chk_override = QCheckBox("Allow Incompatible Mixes (Override)")
            self.chk_override.setChecked(self.allow_override)
            self.chk_override.setToolTip("Allow running incompatible stage combinations anyway to explore experimental/partial results")
            self.chk_override.toggled.connect(self._on_toggle_override)
            comp_row.addWidget(self.chk_override)
            ml.addLayout(comp_row)

            lay.addWidget(m_box)

            # Solve Breakdown Card
            res_box = QGroupBox("Solve Breakdown (Click a stage to jump; double-click to play)")
            rl = QVBoxLayout(res_box)
            rl.setSpacing(6)

            sum_row = QHBoxLayout()
            self.solve_summary_lbl = QLabel("Ready — generate or enter a scramble and click 'Solve Cube'.")
            self.solve_summary_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            self.solve_summary_lbl.setWordWrap(True)
            sum_row.addWidget(self.solve_summary_lbl, 1)

            btn_copy_sol = QPushButton("Copy Solution")
            btn_copy_sol.setObjectName("compactBtn")
            btn_copy_sol.clicked.connect(self._on_copy_solution)
            sum_row.addWidget(btn_copy_sol)
            rl.addLayout(sum_row)

            self.result_tree = QTreeWidget()
            self.result_tree.setColumnCount(6)
            self.result_tree.setHeaderLabels(["Stage", "Status", "Case / Algorithm Used", "HTM", "STM", "Moves"])
            self.result_tree.setRootIsDecorated(False)
            self.result_tree.setAlternatingRowColors(True)
            rh = self.result_tree.header()
            rh.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
            rh.resizeSection(0, 155)
            rh.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
            rh.resizeSection(1, 56)
            rh.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
            rh.resizeSection(2, 180)
            rh.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
            rh.resizeSection(3, 44)
            rh.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
            rh.resizeSection(4, 44)
            rh.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
            self.result_tree.itemClicked.connect(self._on_result_stage_clicked)
            self.result_tree.itemDoubleClicked.connect(self._on_result_stage_double_clicked)
            rl.addWidget(self.result_tree, 1)

            lay.addWidget(res_box, 1)

        # --- Tab 2: Algorithm Sets Manager ---
        def _build_algs_tab(self):
            lay = QHBoxLayout(self.tab_algs)
            lay.setContentsMargins(8, 8, 8, 8)
            lay.setSpacing(8)

            # Left: Set List
            lcol = QVBoxLayout()
            lcol.setSpacing(6)
            lcol.addWidget(QLabel("Algorithm Sets (Built-In + Custom):"))
            self.alg_set_list = QListWidget()
            self.alg_set_list.setMinimumWidth(235)
            self.alg_set_list.currentRowChanged.connect(self._on_alg_set_selected)
            lcol.addWidget(self.alg_set_list, 1)

            sbtns1 = QHBoxLayout()
            b_new = QPushButton("+ New Set")
            b_new.setObjectName("compactBtn")
            b_new.clicked.connect(self._on_new_alg_set)
            b_clone = QPushButton("Clone to Custom")
            b_clone.setObjectName("compactBtn")
            b_clone.clicked.connect(self._on_clone_alg_set)
            sbtns1.addWidget(b_new)
            sbtns1.addWidget(b_clone)
            lcol.addLayout(sbtns1)

            sbtns2 = QHBoxLayout()
            b_imp = QPushButton("Import...")
            b_imp.setObjectName("compactBtn")
            b_imp.clicked.connect(self._on_import_alg_set)
            b_exp = QPushButton("Export...")
            b_exp.setObjectName("compactBtn")
            b_exp.clicked.connect(self._on_export_alg_set)
            self.btn_del_set = QPushButton("Delete")
            self.btn_del_set.setObjectName("compactBtn")
            self.btn_del_set.clicked.connect(self._on_delete_alg_set)
            sbtns2.addWidget(b_imp)
            sbtns2.addWidget(b_exp)
            sbtns2.addWidget(self.btn_del_set)
            lcol.addLayout(sbtns2)
            lay.addLayout(lcol, 1)

            # Right: Algorithms inside selected set + Live Coverage Checker
            rcol = QVBoxLayout()
            rcol.setSpacing(6)

            hdr_row = QHBoxLayout()
            self.alg_set_title_lbl = QLabel("Select a set")
            self.alg_set_title_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            hdr_row.addWidget(self.alg_set_title_lbl, 1)
            rcol.addLayout(hdr_row)

            cov_row = QHBoxLayout()
            cov_row.addWidget(QLabel("Check coverage for stage:"))
            self.cov_stage_combo = QComboBox()
            for sid in [
                "oll", "pll", "cmll", "coll", "ocll", "epll", "oll_eo",
                "ll_cpos", "ll_epos", "ll_ctwist", "ll_eflip",
                "mehta_6co", "mehta_6cp", "mehta_l5ep",
                "f2l", "fl_corners", "u_fl_corners", "ml_edges", "roux_lse", "custom_macro",
            ]:
                if sid in STAGE_DEFS:
                    self.cov_stage_combo.addItem(STAGE_DEFS[sid]["name"], sid)
            self.cov_stage_combo.currentIndexChanged.connect(self._refresh_alg_set_coverage)
            cov_row.addWidget(self.cov_stage_combo)
            rcol.addLayout(cov_row)

            self.alg_cov_lbl = QLabel("")
            self.alg_cov_lbl.setWordWrap(True)
            rcol.addWidget(self.alg_cov_lbl)

            self.alg_items_tree = QTreeWidget()
            self.alg_items_tree.setColumnCount(3)
            self.alg_items_tree.setHeaderLabels(["Name", "HTM", "Algorithm"])
            self.alg_items_tree.setRootIsDecorated(False)
            self.alg_items_tree.setAlternatingRowColors(True)
            ah = self.alg_items_tree.header()
            ah.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
            ah.resizeSection(0, 185)
            ah.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
            ah.resizeSection(1, 46)
            ah.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
            rcol.addWidget(self.alg_items_tree, 1)

            # Quick Add/Edit Row for Custom Sets
            ed_row = QHBoxLayout()
            ed_row.setSpacing(4)
            self.ed_alg_name = QLineEdit()
            self.ed_alg_name.setPlaceholderText("Alg Name (e.g. My Sune)")
            self.ed_alg_moves = QLineEdit()
            self.ed_alg_moves.setFont(QFont("Consolas", 10))
            self.ed_alg_moves.setPlaceholderText("Moves (e.g. R U R' U R U2 R')")
            self.btn_add_alg = QPushButton("+ Add")
            self.btn_add_alg.setObjectName("compactBtn")
            self.btn_add_alg.clicked.connect(self._on_add_alg_to_set)
            self.btn_upd_alg = QPushButton("Update")
            self.btn_upd_alg.setObjectName("compactBtn")
            self.btn_upd_alg.clicked.connect(self._on_update_alg_in_set)
            self.btn_rem_alg = QPushButton("Remove")
            self.btn_rem_alg.setObjectName("compactBtn")
            self.btn_rem_alg.clicked.connect(self._on_remove_alg_from_set)
            ed_row.addWidget(self.ed_alg_name, 1)
            ed_row.addWidget(self.ed_alg_moves, 2)
            ed_row.addWidget(self.btn_add_alg)
            ed_row.addWidget(self.btn_upd_alg)
            ed_row.addWidget(self.btn_rem_alg)
            rcol.addLayout(ed_row)

            self.alg_items_tree.itemClicked.connect(self._on_alg_item_clicked)
            lay.addLayout(rcol, 2)

        # --- Tab 3: Batch Benchmark & Export ---
        def _build_bench_tab(self):
            lay = QVBoxLayout(self.tab_bench)
            lay.setContentsMargins(8, 8, 8, 8)
            lay.setSpacing(8)

            cfg_box = QGroupBox("Batch Testing && Benchmarking (Compare Methods on Identical Scrambles)")
            cl = QVBoxLayout(cfg_box)
            cl.setSpacing(6)

            r1 = QHBoxLayout()
            r1.addWidget(QLabel("Scrambles:"))
            self.bench_count_spin = QSpinBox()
            self.bench_count_spin.setRange(1, 500)
            self.bench_count_spin.setValue(25)
            r1.addWidget(self.bench_count_spin)

            r1.addSpacing(12)
            self.bench_use_seed = QCheckBox("Fixed Seed:")
            self.bench_use_seed.setChecked(True)
            self.bench_seed_spin = QSpinBox()
            self.bench_seed_spin.setRange(0, 999999)
            self.bench_seed_spin.setValue(2026)
            r1.addWidget(self.bench_use_seed)
            r1.addWidget(self.bench_seed_spin)

            r1.addStretch()
            self.btn_run_bench = QPushButton("Run Benchmark")
            self.btn_run_bench.setObjectName("primaryBtn")
            self.btn_run_bench.clicked.connect(self._on_run_benchmark)
            r1.addWidget(self.btn_run_bench)
            cl.addLayout(r1)

            cl.addWidget(QLabel("Check the Method Profile(s) to benchmark (includes Active Pipeline):"))
            self.bench_methods_list = QListWidget()
            self.bench_methods_list.setMaximumHeight(115)
            cl.addWidget(self.bench_methods_list)

            self.bench_progress = QProgressBar()
            self.bench_progress.setValue(0)
            cl.addWidget(self.bench_progress)
            lay.addWidget(cfg_box)

            # Summary Table
            self.bench_sum_tree = QTreeWidget()
            self.bench_sum_tree.setColumnCount(7)
            self.bench_sum_tree.setHeaderLabels(["Method", "Solved", "Success %", "Avg HTM", "Min/Max", "Avg STM", "Avg ms"])
            self.bench_sum_tree.setRootIsDecorated(False)
            self.bench_sum_tree.setAlternatingRowColors(True)
            self.bench_sum_tree.setMaximumHeight(150)
            bh = self.bench_sum_tree.header()
            bh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            for ci in range(1, 7):
                bh.setSectionResizeMode(ci, QHeaderView.ResizeMode.ResizeToContents)
            lay.addWidget(self.bench_sum_tree)

            # Detailed Runs Table (Double-click loads into 3D cube!)
            lay.addWidget(QLabel("Individual Runs (double-click any row to load scramble & solve on 3D cube):"))
            self.bench_runs_tree = QTreeWidget()
            self.bench_runs_tree.setColumnCount(6)
            self.bench_runs_tree.setHeaderLabels(["Method", "#", "Status", "HTM", "STM", "Scramble"])
            self.bench_runs_tree.setRootIsDecorated(False)
            self.bench_runs_tree.setAlternatingRowColors(True)
            brh = self.bench_runs_tree.header()
            brh.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
            brh.resizeSection(0, 170)
            brh.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
            brh.resizeSection(1, 40)
            brh.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
            brh.resizeSection(2, 92)
            brh.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
            brh.resizeSection(3, 46)
            brh.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
            brh.resizeSection(4, 46)
            brh.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
            self.bench_runs_tree.itemDoubleClicked.connect(self._on_bench_run_double_clicked)
            lay.addWidget(self.bench_runs_tree, 1)

            # Export Buttons
            exp_row = QHBoxLayout()
            exp_row.addWidget(QLabel("Export Benchmark:"))
            for label, ext in [("JSON", "json"), ("CSV", "csv"), ("Plain Text", "txt"), ("Markdown", "md")]:
                b = QPushButton(f"Export {label}...")
                b.clicked.connect(lambda _c=False, e=ext: self._export_benchmark_prompt(e))
                exp_row.addWidget(b)
            exp_row.addStretch()
            lay.addLayout(exp_row)

        # ------------------------------------------------------------------
        # Theme Styling
        # ------------------------------------------------------------------

        def get_scheme(self):
            return BUILTIN_SCHEMES.get(self.theme_name, BUILTIN_SCHEMES[DEFAULT_THEME])

        def _set_theme(self, name):
            if name in BUILTIN_SCHEMES:
                self.theme_name = name
                if name in self.theme_actions:
                    self.theme_actions[name].setChecked(True)
                self.apply_theme()
                self._persist_all()

        def apply_theme(self):
            sc = self.get_scheme()
            bg, panel, fg = sc["bg"], sc["panel"], sc["fg"]
            in_bg, in_fg, border, accent = sc["input_bg"], sc["input_fg"], sc["border"], sc["accent"]
            acc_fg = contrast_fg(accent)

            qss = f"""
            QMainWindow, QDialog {{ background-color: {bg}; color: {fg}; font-family: "Segoe UI", sans-serif; font-size: 9.5pt; }}
            QWidget {{ color: {fg}; font-family: "Segoe UI", sans-serif; font-size: 9.5pt; }}
            QMenuBar {{ background-color: {panel}; color: {fg}; border-bottom: 1px solid {border}; }}
            QMenuBar::item:selected, QMenu::item:selected {{ background-color: {accent}; color: {acc_fg}; }}
            QMenu {{ background-color: {panel}; color: {fg}; border: 1px solid {border}; }}
            QGroupBox {{ background-color: {panel}; border: 1px solid {border}; border-radius: 4px; margin-top: 9px; padding: 8px 6px 6px 6px; font-weight: bold; }}
            QGroupBox::title {{ subcontrol-origin: margin; left: 8px; padding: 0 4px; color: {accent}; background-color: {panel}; }}
            QPushButton {{ background-color: {panel}; color: {fg}; border: 1px solid {border}; border-radius: 3px; padding: 4px 10px; }}
            QPushButton:hover {{ background-color: {accent}; color: {acc_fg}; border-color: {accent}; }}
            QPushButton#primaryBtn {{ background-color: {accent}; color: {acc_fg}; border-color: {accent}; font-weight: bold; }}
            QPushButton#compactBtn {{ padding: 2px 7px; font-size: 9pt; }}
            QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox, QListWidget, QTreeWidget {{
                background-color: {in_bg}; color: {in_fg}; border: 1px solid {border}; border-radius: 3px;
            }}
            QTreeWidget {{ alternate-background-color: {panel}; }}
            QHeaderView::section {{ background-color: {panel}; color: {fg}; border: 1px solid {border}; padding: 3px; }}
            QTabWidget::pane {{ border: 1px solid {border}; background-color: {bg}; }}
            QTabBar::tab {{ background-color: {panel}; color: {fg}; border: 1px solid {border}; padding: 5px 12px; margin-right: 2px; }}
            QTabBar::tab:selected {{ background-color: {accent}; color: {acc_fg}; border-color: {accent}; }}
            QFrame#viewportFrame {{ border: 1px solid {border}; background-color: {panel}; }}
            QSplitter::handle {{ background-color: {border}; width: 5px; }}
            QSplitter::handle:hover {{ background-color: {accent}; }}
            QSlider::groove:horizontal {{ background: {bg}; height: 6px; border: 1px solid {border}; border-radius: 3px; }}
            QSlider::handle:horizontal {{ background: {accent}; width: 14px; margin: -5px 0; border-radius: 7px; }}
            QProgressBar {{ background-color: {in_bg}; border: 1px solid {border}; border-radius: 3px; text-align: center; }}
            QProgressBar::chunk {{ background-color: {accent}; }}
            """
            app = QApplication.instance()
            if app:
                app.setStyleSheet(qss)
            set_windows_titlebar_dark(self, is_color_dark(bg))
            self._update_token_display()
            self._render_cubes()

        # ------------------------------------------------------------------
        # Cube Reset (Solved + Default Viewpoint), Scramble & Solve
        # ------------------------------------------------------------------

        def _reset_cube_and_view(self):
            """Reset cube to solved AND return the 3D viewport to the default viewpoint."""
            self._pause_playback(snap_anim=True)
            self._cancel_snap_anim()
            self.nxn_cube.reset()
            self.current_scramble_tokens = []
            self.last_solve_result = None
            self.play_tokens = []
            self.play_step = 0
            self.stage_starts_map = {}
            self.stage_end_steps = {}
            self._paused_stage_note = ""

            # Reset 3D viewpoint to default
            self.projection = DEFAULT_PROJECTION
            self.view_elev_deg = DEFAULT_VIEW_ELEV
            self.view_yaw_deg = DEFAULT_VIEW_YAW
            self.view_base_mat = build_view_base_matrix(self.view_elev_deg, self.view_yaw_deg)
            self.view_front_dir = mat_vec(self.view_base_mat, (0.0, 0.0, 1.0))
            self.view_top_dir = mat_vec(self.view_base_mat, (0.0, 1.0, 0.0))
            self.cube_orient_mat = flat_matrix_for("F", "U")
            self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)

            if hasattr(self, "chk_iso"):
                self.chk_iso.blockSignals(True)
                self.chk_iso.setChecked(self.projection == "iso")
                self.chk_iso.blockSignals(False)

            self.scramble_edit.clear()
            self.result_tree.clear()
            self.stage_jump_combo.blockSignals(True)
            self.stage_jump_combo.clear()
            self.stage_jump_combo.blockSignals(False)
            self.solve_summary_lbl.setText("Cube reset to solved and default viewpoint.")
            self._update_token_display()
            self._render_cubes()

        def _on_random_scramble(self):
            scr = generate_random_scramble_3x3(20)
            self.scramble_edit.setText(scr)
            self._on_apply_scramble()

        def _on_apply_scramble(self):
            self._pause_playback(snap_anim=True)
            toks, invalid = parse_moves(self.scramble_edit.text())
            self.current_scramble_tokens = toks
            self.last_solve_result = None
            self.play_tokens = []
            self.play_step = 0
            self.stage_starts_map = {}
            self.stage_end_steps = {}
            self._paused_stage_note = ""
            self.nxn_cube.reset()
            self.nxn_cube.apply_tokens(toks)
            self.result_tree.clear()
            self.stage_jump_combo.blockSignals(True)
            self.stage_jump_combo.clear()
            self.stage_jump_combo.blockSignals(False)
            msg = f"Applied {len(toks)}-move scramble."
            if invalid:
                msg += f" (Ignored: {' '.join(invalid)})"
            self.solve_summary_lbl.setText(msg + " Click 'Solve Cube' to run your method.")
            self._update_token_display()
            self._render_cubes()

        def _on_first_face_changed(self, idx):
            if idx < 0:
                return
            fk = self.first_face_combo.itemData(idx)
            if fk in FIRST_FACE_MAP:
                self.first_face = fk
                self._persist_all()

        def _on_toggle_pause_step(self, checked):
            self.pause_each_step = bool(checked)
            self._persist_all()

        def _on_solve_cube(self):
            self._pause_playback(snap_anim=True)
            scr_str = self.scramble_edit.text().strip()
            if not scr_str:
                scr_str = generate_random_scramble_3x3(20)
                self.scramble_edit.setText(scr_str)

            warnings = check_pipeline_compatibility(self.active_method.get("stages", []))
            if warnings and not self.allow_override:
                warn_txt = "\n".join(f"• {w}" for w in warnings)
                ans = QMessageBox.question(
                    self,
                    "Pipeline Compatibility Warning",
                    f"Your current stage mix has compatibility warnings:\n\n{warn_txt}\n\n"
                    "Enable 'Allow Incompatible Mixes (Override)' and solve anyway?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if ans != QMessageBox.StandardButton.Yes:
                    return
                self.allow_override = True
                self.chk_override.setChecked(True)

            res = self.solver.solve(
                scr_str, self.active_method,
                allow_override=self.allow_override,
                first_face=self.first_face,
            )
            self._load_solve_result(res)

        def _load_solve_result(self, res):
            self._pause_playback(snap_anim=True)
            self.last_solve_result = res
            self.current_scramble_tokens = list(res["scramble_tokens"])
            self.play_tokens = list(res["solution_tokens"])
            self.play_step = 0
            self._paused_stage_note = ""

            self.stage_starts_map = {}
            self.stage_end_steps = {}
            self.stage_jump_combo.blockSignals(True)
            self.stage_jump_combo.clear()
            self.stage_jump_combo.addItem("0. Start (Scrambled)", 0)

            self.result_tree.clear()
            mono = QFont("Consolas", 9)
            stages_list = res["stages"]
            non_empty_indices = [i for i, st in enumerate(stages_list) if st["end_step"] > st["start_step"]]

            for row_i, st in enumerate(stages_list):
                idx = row_i + 1
                if st["end_step"] > st["start_step"] and st["start_step"] not in self.stage_starts_map:
                    self.stage_starts_map[st["start_step"]] = st["stage_name"].split("(")[0].strip()
                if st["end_step"] > st["start_step"]:
                    # Find next non-empty stage name for pause prompt
                    nxt_name = ""
                    for ni in non_empty_indices:
                        if ni > row_i:
                            nxt_name = stages_list[ni]["stage_name"].split("(")[0].strip()
                            break
                    self.stage_end_steps[st["end_step"]] = (
                        row_i,
                        st["stage_name"].split("(")[0].strip(),
                        nxt_name,
                    )
                self.stage_jump_combo.addItem(
                    f"{idx}. {st['stage_name']} (Step {st['start_step']}–{st['end_step']})",
                    st["start_step"],
                )
                item = QTreeWidgetItem([
                    st["stage_name"],
                    "OK" if st["ok"] else "PARTIAL",
                    st["label_str"],
                    str(st["htm"]),
                    str(st["stm"]),
                    st["moves_str"] or "(skip)",
                ])
                item.setFont(5, mono)
                item.setTextAlignment(1, Qt.AlignmentFlag.AlignCenter)
                item.setTextAlignment(3, Qt.AlignmentFlag.AlignCenter)
                item.setTextAlignment(4, Qt.AlignmentFlag.AlignCenter)
                item.setData(0, Qt.ItemDataRole.UserRole, (st["start_step"], st["end_step"]))
                self.result_tree.addTopLevelItem(item)
            self.stage_jump_combo.addItem(f"End (Step {len(self.play_tokens)})", len(self.play_tokens))
            self.stage_jump_combo.blockSignals(False)

            ff_info = res.get("first_face_label", "")
            if res.get("first_face_requested") == "auto":
                ff_info = f"Auto -> {ff_info}"
            ff_suffix = f" • First: {ff_info}" if ff_info else ""
            if res["solved"]:
                status_txt = f"SOLVED in {res['total_htm']} HTM / {res['total_stm']} STM ({res['total_time_ms']} ms){ff_suffix}"
            else:
                status_txt = (
                    f"PARTIAL ({res['solved_corners']}/8 corners, {res['solved_edges']}/12 edges solved) — "
                    f"{res['total_htm']} HTM ({res['total_time_ms']} ms){ff_suffix}"
                )
            if res["override_used"]:
                status_txt += "  [Override Active]"
            self.solve_summary_lbl.setText(status_txt)

            # Set visual cube to scrambled state (step 0) ready for playback
            self.nxn_cube.reset()
            self.nxn_cube.apply_tokens(self.current_scramble_tokens)
            self._update_token_display()
            self._render_cubes()

        def _on_copy_solution(self):
            if not self.last_solve_result:
                return
            QApplication.clipboard().setText(self.last_solve_result["solution_str"])

        def _on_result_stage_clicked(self, item, _col):
            span = item.data(0, Qt.ItemDataRole.UserRole)
            if span:
                self._seek_step(span[0])

        def _on_result_stage_double_clicked(self, item, _col):
            span = item.data(0, Qt.ItemDataRole.UserRole)
            if span:
                self._seek_step(span[0])
                if span[1] > span[0]:
                    self._play_fwd()

        def _on_stage_jump_selected(self, idx):
            step = self.stage_jump_combo.itemData(idx)
            if isinstance(step, int):
                self._seek_step(step)

        # ------------------------------------------------------------------
        # Method Pipeline UI
        # ------------------------------------------------------------------

        def _refresh_first_face_hint(self):
            if not hasattr(self, "first_face_lbl"):
                return
            if _method_uses_top_first(self.active_method):
                self.first_face_lbl.setText("First Face Solved (Top / U — Top-First):")
            else:
                self.first_face_lbl.setText("First Face Solved (Bottom / D):")

        def _on_category_changed(self, idx):
            if self._syncing_ui or idx < 0:
                return
            self.method_category_filter = self.category_combo.itemData(idx) or "All Methods"
            self._refresh_method_combo()
            self._persist_all()

        def _refresh_method_combo(self):
            self._syncing_ui = True
            self.method_combo.clear()
            cat_filter = self.method_category_filter
            shown = []
            for m in self._all_methods():
                m_cat = m.get("category", "Custom / Hybrid")
                is_custom = not m.get("locked", False) and not m.get("builtin", True)
                if cat_filter == "All Methods":
                    match = True
                elif cat_filter == "Custom / Hybrid":
                    match = is_custom or m_cat == "Custom / Hybrid"
                else:
                    match = (m_cat == cat_filter)
                if match or m.get("id") == self.active_method.get("id"):
                    shown.append(m)
            for m in shown:
                cat = m.get("category", "Custom")
                tag = "[Custom] " if not m.get("locked") else f"[{cat}] "
                self.method_combo.addItem(f"{tag}{m['name']}", m["id"])
            idx = self.method_combo.findData(self.active_method.get("id"))
            if idx >= 0:
                self.method_combo.setCurrentIndex(idx)
            elif self.method_combo.count() > 0:
                self.method_combo.setCurrentIndex(0)
            self.btn_del_m.setEnabled(not self.active_method.get("locked", True))
            self._syncing_ui = False

        def _on_method_selected(self, idx):
            if self._syncing_ui or idx < 0:
                return
            mid = self.method_combo.itemData(idx)
            self.active_method = copy.deepcopy(self._find_method_by_id(mid))
            self.btn_del_m.setEnabled(not self.active_method.get("locked", True))
            dff = self.active_method.get("default_first_face")
            if dff in FIRST_FACE_MAP and self.first_face != "auto":
                self.first_face = dff
                ff_idx = self.first_face_combo.findData(dff)
                if ff_idx >= 0:
                    self.first_face_combo.blockSignals(True)
                    self.first_face_combo.setCurrentIndex(ff_idx)
                    self.first_face_combo.blockSignals(False)
            self._refresh_first_face_hint()
            self._refresh_pipeline_tree()
            self._persist_all()

        def _refresh_pipeline_tree(self):
            self.pipe_tree.clear()
            mode_names = {
                "algs_only": "User Algs Only",
                "algs_first": "Algs First -> Search",
                "search_only": "Search Only",
                "fixed_moves": "Custom Moves/Rot",
            }
            for i, st in enumerate(self.active_method.get("stages", []), start=1):
                sid = st["stage_id"]
                sd = STAGE_DEFS.get(sid)
                if sid == "custom_moves":
                    sname = st.get("custom_name") or (sd["name"] if sd else sid)
                    aset = st.get("custom_moves") or "(Empty)"
                    depth_s = "—"
                else:
                    sname = sd["name"] if sd else sid
                    aset = self.all_alg_sets.get(st.get("alg_set_id", ""), {}).get("name", "(None)")
                    depth_s = str(st.get("max_depth", 2))
                item = QTreeWidgetItem([
                    str(i), sname, mode_names.get(st.get("mode", ""), st.get("mode", "")),
                    aset, depth_s,
                ])
                item.setTextAlignment(0, Qt.AlignmentFlag.AlignCenter)
                item.setTextAlignment(4, Qt.AlignmentFlag.AlignCenter)
                self.pipe_tree.addTopLevelItem(item)
            self._refresh_compat_banner()

        def _refresh_compat_banner(self):
            warns = check_pipeline_compatibility(self.active_method.get("stages", []))
            if not warns:
                self.compat_lbl.setText("✓ Pipeline Compatible")
                self.compat_lbl.setStyleSheet("color: #22C55E; font-weight: bold;")
            else:
                txt = "⚠ Compatibility Warning: " + " | ".join(warns)
                self.compat_lbl.setText(txt)
                self.compat_lbl.setStyleSheet("color: #F59E0B; font-weight: bold;")

        def _on_toggle_override(self, checked):
            self.allow_override = bool(checked)
            self._persist_all()

        def _on_add_stage(self):
            dlg = StageConfigDialog(self, self.all_alg_sets, None)
            if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_cfg:
                self.active_method["stages"].append(dlg.result_cfg)
                self._refresh_pipeline_tree()
                self._sync_custom_method_if_editable()

        def _on_add_custom_moves_stage(self):
            dlg = StageConfigDialog(self, self.all_alg_sets, None, default_stage_id="custom_moves")
            if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_cfg:
                cur_idx = self.pipe_tree.indexOfTopLevelItem(self.pipe_tree.currentItem())
                if cur_idx >= 0:
                    self.active_method["stages"].insert(cur_idx + 1, dlg.result_cfg)
                else:
                    self.active_method["stages"].append(dlg.result_cfg)
                self._refresh_pipeline_tree()
                self._sync_custom_method_if_editable()

        def _on_edit_stage(self):
            idx = self.pipe_tree.indexOfTopLevelItem(self.pipe_tree.currentItem())
            if idx < 0:
                return
            dlg = StageConfigDialog(self, self.all_alg_sets, self.active_method["stages"][idx])
            if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_cfg:
                self.active_method["stages"][idx] = dlg.result_cfg
                self._refresh_pipeline_tree()
                self._sync_custom_method_if_editable()

        def _move_stage(self, delta):
            idx = self.pipe_tree.indexOfTopLevelItem(self.pipe_tree.currentItem())
            stages = self.active_method["stages"]
            nidx = idx + delta
            if idx < 0 or not (0 <= nidx < len(stages)):
                return
            stages[idx], stages[nidx] = stages[nidx], stages[idx]
            self._refresh_pipeline_tree()
            self.pipe_tree.setCurrentItem(self.pipe_tree.topLevelItem(nidx))
            self._sync_custom_method_if_editable()

        def _on_remove_stage(self):
            idx = self.pipe_tree.indexOfTopLevelItem(self.pipe_tree.currentItem())
            if idx < 0:
                return
            self.active_method["stages"].pop(idx)
            self._refresh_pipeline_tree()
            self._sync_custom_method_if_editable()

        def _sync_custom_method_if_editable(self):
            if not self.active_method.get("locked", True):
                for i, cm in enumerate(self.custom_methods):
                    if cm["id"] == self.active_method["id"]:
                        self.custom_methods[i] = copy.deepcopy(self.active_method)
                        break
                self._persist_all()

        def _on_save_custom_method(self):
            name, ok = QInputDialog.getText(
                self, "Save Custom Method Profile", "Profile Name:",
                text=self.active_method.get("name", "My Hybrid Method") + " (Custom)",
            )
            if not ok or not name.strip():
                return
            new_m = copy.deepcopy(self.active_method)
            new_m["id"] = f"custom_{int(time.time() * 1000)}"
            new_m["name"] = name.strip()
            new_m["category"] = "Custom / Hybrid"
            new_m["locked"] = False
            self.custom_methods.append(new_m)
            self.active_method = copy.deepcopy(new_m)
            self._refresh_method_combo()
            self._refresh_bench_methods_list()
            self._persist_all()

        def _on_delete_custom_method(self):
            if self.active_method.get("locked", True):
                return
            ans = QMessageBox.question(
                self, "Delete Method", f"Delete custom method '{self.active_method['name']}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
            self.custom_methods = [m for m in self.custom_methods if m["id"] != self.active_method["id"]]
            self.active_method = copy.deepcopy(BUILTIN_METHODS[2])
            self._refresh_method_combo()
            self._refresh_pipeline_tree()
            self._refresh_bench_methods_list()
            self._persist_all()

        def _export_method_json(self):
            default_fn = re.sub(r"[^a-zA-Z0-9_\-]+", "_", self.active_method.get("name", "custom_method")).strip("_").lower() or "custom_method"
            path, _ = QFileDialog.getSaveFileName(
                self, "Export Method Profile (Bundled JSON v1)", f"{default_fn}.json", "JSON (*.json)"
            )
            if not path:
                return
            try:
                bundle = build_method_export_bundle(self.active_method, self.all_alg_sets)
                _atomic_write(path, lambda f: json.dump(bundle, f, indent=2))
                n_sets = len(bundle.get("alg_sets", {}))
                QMessageBox.information(
                    self, "Method Exported",
                    f"Exported '{self.active_method.get('name')}' with {len(bundle['stages'])} stage(s) "
                    f"and {n_sets} bundled algorithm set(s) to:\n{path}"
                )
            except Exception as exc:
                QMessageBox.critical(self, "Export Error", str(exc))

        def _import_method_json(self):
            path, _ = QFileDialog.getOpenFileName(self, "Import Method Profile (JSON)", "", "JSON (*.json)")
            if not path:
                return
            self._import_method_json_from_path(path)

        def _import_method_json_from_path(self, path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                fallback = os.path.splitext(os.path.basename(path))[0]
                method_dict, new_sets, notes = unpack_method_import_bundle(raw, self.all_alg_sets, fallback_name=fallback)
                method_dict["locked"] = False
                for sid, sdata in new_sets.items():
                    self.all_alg_sets[sid] = sdata
                if new_sets:
                    self.solver = MethodSolver(self.all_alg_sets)
                self.custom_methods.append(method_dict)
                self.active_method = copy.deepcopy(method_dict)
                if method_dict.get("default_first_face") in FIRST_FACE_MAP:
                    self.first_face = method_dict["default_first_face"]
                    ff_idx = self.first_face_combo.findData(self.first_face)
                    if ff_idx >= 0:
                        self.first_face_combo.blockSignals(True)
                        self.first_face_combo.setCurrentIndex(ff_idx)
                        self.first_face_combo.blockSignals(False)
                self._refresh_method_combo()
                self._refresh_first_face_hint()
                self._refresh_pipeline_tree()
                self._refresh_alg_sets_list()
                self._refresh_bench_methods_list()
                self._persist_all()
                msg = (
                    f"Imported method '{method_dict['name']}' ({len(method_dict['stages'])} stages"
                    f", {len(new_sets)} bundled custom alg set(s) unpacked)."
                )
                if notes:
                    msg += "\n\nNotes:\n• " + "\n• ".join(notes)
                QMessageBox.information(self, "Method Imported", msg)
            except Exception as exc:
                QMessageBox.critical(self, "Import Error", str(exc))

        # ------------------------------------------------------------------
        # Tab 2: Algorithm Sets Manager
        # ------------------------------------------------------------------

        def _refresh_alg_sets_list(self, select_id=None):
            self.alg_set_list.clear()
            ordered = sorted(
                self.all_alg_sets.values(),
                key=lambda s: (0 if not s.get("locked") else 1, s.get("category", ""), s["name"]),
            )
            sel_row = 0
            for idx, s in enumerate(ordered):
                tag = "[Custom] " if not s.get("locked") else ""
                it = QListWidgetItem(f"{tag}{s['name']} ({len(s['algs'])})")
                it.setData(Qt.ItemDataRole.UserRole, s["id"])
                self.alg_set_list.addItem(it)
                if select_id and s["id"] == select_id:
                    sel_row = idx
            if self.alg_set_list.count() > 0:
                self.alg_set_list.setCurrentRow(sel_row)

        def _current_alg_set(self):
            it = self.alg_set_list.currentItem()
            if not it:
                return None
            return self.all_alg_sets.get(it.data(Qt.ItemDataRole.UserRole))

        def _on_alg_set_selected(self, _row):
            s = self._current_alg_set()
            self.alg_items_tree.clear()
            if not s:
                return
            locked = bool(s.get("locked"))
            self.alg_set_title_lbl.setText(f"{s['name']}  {'(Built-In, Clone to Edit)' if locked else '(Custom — Editable)'}")
            self.btn_del_set.setEnabled(not locked)
            for w in (self.ed_alg_name, self.ed_alg_moves, self.btn_add_alg, self.btn_upd_alg, self.btn_rem_alg):
                w.setEnabled(not locked)
            mono = QFont("Consolas", 9)
            for name, alg in s["algs"]:
                toks, _ = parse_moves(alg)
                ti = QTreeWidgetItem([name, str(count_htm(toks)), alg])
                ti.setTextAlignment(1, Qt.AlignmentFlag.AlignCenter)
                ti.setFont(2, mono)
                self.alg_items_tree.addTopLevelItem(ti)
            # Pick best default stage hint for coverage readout
            if s.get("stage_hints"):
                idx_h = self.cov_stage_combo.findData(s["stage_hints"][0])
                if idx_h >= 0:
                    self.cov_stage_combo.setCurrentIndex(idx_h)
            self._refresh_alg_set_coverage()

        def _refresh_alg_set_coverage(self):
            s = self._current_alg_set()
            if not s:
                self.alg_cov_lbl.setText("")
                return
            sid = self.cov_stage_combo.currentData()
            self.alg_cov_lbl.setText("Coverage: " + compute_alg_set_coverage(sid, s["algs"]))

        def _on_alg_item_clicked(self, item, _col):
            self.ed_alg_name.setText(item.text(0))
            self.ed_alg_moves.setText(item.text(2))

        def _on_new_alg_set(self):
            name, ok = QInputDialog.getText(self, "New Custom Algorithm Set", "Set Name:")
            if not ok or not name.strip():
                return
            sid = f"user_set_{int(time.time() * 1000)}"
            self.all_alg_sets[sid] = {
                "id": sid, "name": name.strip(), "category": "Custom",
                "stage_hints": ["oll"], "locked": False, "algs": [],
            }
            self._persist_all()
            self._refresh_alg_sets_list(select_id=sid)

        def _on_clone_alg_set(self):
            src = self._current_alg_set()
            if not src:
                return
            name, ok = QInputDialog.getText(self, "Clone Algorithm Set", "New Custom Set Name:", text=f"{src['name']} (Custom)")
            if not ok or not name.strip():
                return
            sid = f"user_set_{int(time.time() * 1000)}"
            self.all_alg_sets[sid] = {
                "id": sid, "name": name.strip(), "category": "Custom",
                "stage_hints": list(src.get("stage_hints", [])), "locked": False,
                "algs": list(src["algs"]),
            }
            self._persist_all()
            self._refresh_alg_sets_list(select_id=sid)

        def _on_delete_alg_set(self):
            s = self._current_alg_set()
            if not s or s.get("locked"):
                return
            ans = QMessageBox.question(self, "Delete Set", f"Delete custom set '{s['name']}'?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if ans != QMessageBox.StandardButton.Yes:
                return
            del self.all_alg_sets[s["id"]]
            self._persist_all()
            self._refresh_alg_sets_list()
            self._refresh_pipeline_tree()

        def _on_add_alg_to_set(self):
            s = self._current_alg_set()
            if not s or s.get("locked"):
                return
            name = self.ed_alg_name.text().strip() or f"Alg {len(s['algs']) + 1}"
            moves = self.ed_alg_moves.text().strip()
            toks, inv = parse_moves(moves)
            if not toks:
                QMessageBox.warning(self, "Invalid Moves", "Enter at least one valid 3x3x3 move.")
                return
            if inv:
                QMessageBox.warning(self, "Ignored Tokens", f"Unrecognized tokens were ignored: {' '.join(inv)}")
            s["algs"].append((name, format_moves(toks)))
            self._persist_all()
            self._refresh_alg_sets_list(select_id=s["id"])

        def _on_update_alg_in_set(self):
            s = self._current_alg_set()
            idx = self.alg_items_tree.indexOfTopLevelItem(self.alg_items_tree.currentItem())
            if not s or s.get("locked") or idx < 0:
                return
            toks, _ = parse_moves(self.ed_alg_moves.text().strip())
            if not toks:
                return
            name = self.ed_alg_name.text().strip() or s["algs"][idx][0]
            s["algs"][idx] = (name, format_moves(toks))
            self._persist_all()
            self._refresh_alg_sets_list(select_id=s["id"])

        def _on_remove_alg_from_set(self):
            s = self._current_alg_set()
            idx = self.alg_items_tree.indexOfTopLevelItem(self.alg_items_tree.currentItem())
            if not s or s.get("locked") or idx < 0:
                return
            s["algs"].pop(idx)
            self._persist_all()
            self._refresh_alg_sets_list(select_id=s["id"])

        def _on_import_alg_set(self):
            path, _ = QFileDialog.getOpenFileName(self, "Import Algorithm Set", "", "JSON / CSV / TXT (*.json *.csv *.txt)")
            if not path:
                return
            ext = os.path.splitext(path)[1].lower()
            algs = []
            try:
                if ext == ".json":
                    with open(path, "r", encoding="utf-8") as f:
                        raw = json.load(f)
                    if isinstance(raw, dict) and "algs" in raw:
                        algs = [(str(x[0]), str(x[1])) for x in raw["algs"] if len(x) >= 2]
                    elif isinstance(raw, list):
                        for item in raw:
                            if isinstance(item, dict) and "name" in item and "alg" in item:
                                algs.append((str(item["name"]), str(item["alg"])))
                elif ext == ".csv":
                    with open(path, "r", encoding="utf-8", newline="") as f:
                        for row in csv.DictReader(f):
                            n = row.get("Name") or row.get("name")
                            a = row.get("Algorithm") or row.get("alg") or row.get("Moves")
                            if n and a:
                                algs.append((n.strip(), a.strip()))
                else:
                    with open(path, "r", encoding="utf-8") as f:
                        for idx, line in enumerate(f, start=1):
                            line = line.strip()
                            if not line or line.startswith("#"):
                                continue
                            if ":" in line:
                                n, a = line.split(":", 1)
                                algs.append((n.strip(), a.strip()))
                            else:
                                algs.append((f"Alg {idx}", line))
                if not algs:
                    raise ValueError("No algorithms found in file.")
                sid = f"user_set_{int(time.time() * 1000)}"
                self.all_alg_sets[sid] = {
                    "id": sid, "name": os.path.splitext(os.path.basename(path))[0],
                    "category": "Custom", "stage_hints": [], "locked": False, "algs": algs,
                }
                self._persist_all()
                self._refresh_alg_sets_list(select_id=sid)
            except Exception as exc:
                QMessageBox.critical(self, "Import Error", str(exc))

        def _on_export_alg_set(self):
            s = self._current_alg_set()
            if not s:
                return
            path, _ = QFileDialog.getSaveFileName(self, "Export Algorithm Set", f"{s['id']}.json", "JSON (*.json);;CSV (*.csv);;TXT (*.txt)")
            if not path:
                return
            ext = os.path.splitext(path)[1].lower()
            if ext == ".csv":
                def _w(f):
                    w = csv.writer(f)
                    w.writerow(["Name", "Algorithm"])
                    for n, a in s["algs"]:
                        w.writerow([n, a])
                _atomic_write(path, _w, newline="")
            elif ext == ".txt":
                payload = "\n".join(f"{n}: {a}" for n, a in s["algs"]) + "\n"
                _atomic_write(path, lambda f: f.write(payload))
            else:
                _atomic_write(path, lambda f: json.dump({"name": s["name"], "algs": s["algs"]}, f, indent=2))

        # ------------------------------------------------------------------
        # Tab 3: Batch Benchmark & Export
        # ------------------------------------------------------------------

        def _refresh_bench_methods_list(self):
            self.bench_methods_list.clear()
            active_item = QListWidgetItem(f"★ Active Pipeline ({self.active_method['name']})")
            active_item.setFlags(active_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            active_item.setCheckState(Qt.CheckState.Checked)
            active_item.setData(Qt.ItemDataRole.UserRole, "__ACTIVE__")
            self.bench_methods_list.addItem(active_item)

            for m in self._all_methods():
                it = QListWidgetItem(f"[{m.get('category', 'Custom')}] {m['name']}")
                it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                it.setCheckState(Qt.CheckState.Unchecked)
                it.setData(Qt.ItemDataRole.UserRole, m["id"])
                self.bench_methods_list.addItem(it)

        def _on_run_benchmark(self):
            selected = []
            for i in range(self.bench_methods_list.count()):
                it = self.bench_methods_list.item(i)
                if it.checkState() == Qt.CheckState.Checked:
                    mid = it.data(Qt.ItemDataRole.UserRole)
                    if mid == "__ACTIVE__":
                        selected.append(copy.deepcopy(self.active_method))
                    else:
                        selected.append(copy.deepcopy(self._find_method_by_id(mid)))
            if not selected:
                QMessageBox.information(self, "Benchmark", "Check at least one method profile to run.")
                return

            n = int(self.bench_count_spin.value())
            seed = int(self.bench_seed_spin.value()) if self.bench_use_seed.isChecked() else None
            self.bench_progress.setValue(0)
            self.btn_run_bench.setEnabled(False)
            QApplication.processEvents()

            def _prog(done, total):
                self.bench_progress.setValue(int(round(100.0 * done / max(1, total))))
                if done % 3 == 0 or done == total:
                    QApplication.processEvents()

            try:
                data = run_batch_benchmark(
                    self.solver, selected, num_scrambles=n, seed=seed,
                    allow_override=self.allow_override, first_face=self.first_face,
                    progress_cb=_prog,
                )
            finally:
                self.btn_run_bench.setEnabled(True)

            self.last_benchmark_data = data
            self.bench_sum_tree.clear()
            self.bench_runs_tree.clear()
            mono = QFont("Consolas", 9)

            for m_entry in data["methods"]:
                s = m_entry["summary"]
                mm = f"{s['min_htm']} / {s['max_htm']}" if s["min_htm"] is not None else "—"
                sit = QTreeWidgetItem([
                    s["method_name"], f"{s['solved_count']}/{s['num_scrambles']}",
                    f"{s['success_rate_pct']}%", str(s["avg_htm"] if s["avg_htm"] is not None else "—"),
                    mm, str(s["avg_stm"] if s["avg_stm"] is not None else "—"), f"{s['avg_time_ms']}",
                ])
                self.bench_sum_tree.addTopLevelItem(sit)

                for r in m_entry["runs"]:
                    st_lbl = "SOLVED" if r["solved"] else f"{r['solved_corners']}/8c {r['solved_edges']}/12e"
                    rit = QTreeWidgetItem([
                        s["method_name"], str(r["run"]), st_lbl,
                        str(r["total_htm"]), str(r["total_stm"]), r["scramble"],
                    ])
                    rit.setFont(5, mono)
                    rit.setData(0, Qt.ItemDataRole.UserRole, (s["method_id"], r["scramble"]))
                    self.bench_runs_tree.addTopLevelItem(rit)

        def _on_bench_run_double_clicked(self, item, _col):
            payload = item.data(0, Qt.ItemDataRole.UserRole)
            if not payload:
                return
            mid, scr = payload
            self.scramble_edit.setText(scr)
            mp = self.active_method if mid == self.active_method.get("id") else self._find_method_by_id(mid)
            res = self.solver.solve(scr, mp, allow_override=self.allow_override, first_face=self.first_face)
            self._load_solve_result(res)
            self.tabs.setCurrentIndex(0)

        def _export_benchmark_prompt(self, fmt="json"):
            if not self.last_benchmark_data:
                QMessageBox.information(self, "Export Benchmark", "Run a batch benchmark first.")
                return
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            path, _ = QFileDialog.getSaveFileName(
                self, f"Export Benchmark ({fmt.upper()})",
                f"rubiks_benchmark_{ts}.{fmt}",
                f"{fmt.upper()} files (*.{fmt});;All files (*.*)",
            )
            if not path:
                return
            try:
                export_benchmark_results(path, self.last_benchmark_data, fmt=fmt)
                QMessageBox.information(self, "Exported", f"Saved benchmark report to:\n{path}")
            except Exception as exc:
                QMessageBox.critical(self, "Export Error", str(exc))

        # ------------------------------------------------------------------
        # Playback & Smooth Move Animation
        # ------------------------------------------------------------------

        def _on_tps_changed(self, idx):
            self.play_tps = TPS_STEPS[max(0, min(len(TPS_STEPS) - 1, idx))]
            self.tps_lbl.setText(format_tps_label(self.play_tps))
            self._persist_all()

        def _on_timeline_slide(self, val):
            if self._syncing_ui:
                return
            self._seek_step(val)

        def _seek_step(self, step):
            self._pause_playback(snap_anim=True)
            self._paused_stage_note = ""
            n = len(self.play_tokens)
            step = max(0, min(n, int(step)))
            self.nxn_cube.reset()
            self.nxn_cube.apply_tokens(self.current_scramble_tokens)
            self.nxn_cube.apply_tokens(self.play_tokens[:step])
            self.play_step = step
            self._update_token_display()
            self._render_cubes()

        def _highlight_stage_row(self, row_idx):
            if 0 <= row_idx < self.result_tree.topLevelItemCount():
                self.result_tree.setCurrentItem(self.result_tree.topLevelItem(row_idx))

        def _update_token_display(self):
            n = len(self.play_tokens)
            lbl = f"Step {self.play_step} / {n}"
            if self._paused_stage_note:
                lbl += f"  •  {self._paused_stage_note}"
            self.step_lbl.setText(lbl)
            self._syncing_ui = True
            self.timeline_slider.setRange(0, n)
            self.timeline_slider.setValue(max(0, min(n, self.play_step)))
            self._syncing_ui = False
            self.token_view.set_tokens(self.play_tokens, self.play_step, self.get_scheme(), self.stage_starts_map)

        def _toggle_play_pause(self):
            if self.is_playing:
                self._pause_playback()
            else:
                self._play_fwd()

        def _pause_playback(self, snap_anim=False):
            self.is_playing = False
            if snap_anim and self.anim_state is not None:
                self.anim_timer.stop()
                self._finish_anim()

        def _step_fwd(self):
            self._pause_playback(snap_anim=True)
            self._paused_stage_note = ""
            if self.play_step < len(self.play_tokens):
                self._enqueue_step(+1)

        def _step_back(self):
            self._pause_playback(snap_anim=True)
            self._paused_stage_note = ""
            if self.play_step > 0:
                self._enqueue_step(-1)

        def _play_fwd(self):
            if not self.play_tokens:
                return
            self._paused_stage_note = ""
            if self.play_step >= len(self.play_tokens):
                self._seek_step(0)
            self.is_playing = True
            self.play_dir = 1
            if self.anim_state is None:
                self._enqueue_step(+1)

        def _play_back(self):
            if not self.play_tokens or self.play_step <= 0:
                return
            self._paused_stage_note = ""
            self.is_playing = True
            self.play_dir = -1
            if self.anim_state is None:
                self._enqueue_step(-1)

        def _enqueue_step(self, direction):
            if direction == 1:
                idx = self.play_step
                base, mod = self.play_tokens[idx]
                next_step = idx + 1
            else:
                idx = self.play_step - 1
                base, mod = self.play_tokens[idx]
                mod = invert_modifier(mod)
                next_step = idx

            axis, pred, cw_q, target_angle = self.nxn_cube.move_spec(base, mod, "F", "U")
            dur = 1.0 / max(0.25, float(self.play_tps))
            self.anim_state = {
                "axis": axis, "pred": pred, "cw_q": cw_q,
                "target_angle": target_angle, "current_angle": 0.0,
                "start_time": time.perf_counter(), "duration": dur,
                "next_step": next_step,
            }
            self._tick_animation()

        def _tick_animation(self):
            if self.anim_state is None:
                return
            t = min(1.0, (time.perf_counter() - self.anim_state["start_time"]) / max(0.001, self.anim_state["duration"]))
            eased = t * t * (3.0 - 2.0 * t)
            self.anim_state["current_angle"] = self.anim_state["target_angle"] * eased
            self._render_cubes()
            if t < 1.0:
                self.anim_timer.start(16)
            else:
                self._finish_anim()
                if self.is_playing:
                    if self.play_dir == 1:
                        # Auto-pause cleanly at the end of each stage when enabled
                        if (
                            self.pause_each_step
                            and self.play_step in self.stage_end_steps
                            and self.play_step < len(self.play_tokens)
                        ):
                            row_i, done_name, next_name = self.stage_end_steps[self.play_step]
                            self.is_playing = False
                            self._paused_stage_note = (
                                f"Paused after {done_name} (Next: {next_name})"
                                if next_name else f"Paused after {done_name}"
                            )
                            self._highlight_stage_row(row_i)
                            self._update_token_display()
                        elif self.play_step < len(self.play_tokens):
                            self._enqueue_step(+1)
                        else:
                            self.is_playing = False
                    elif self.play_dir == -1:
                        if (
                            self.pause_each_step
                            and self.play_step in self.stage_starts_map
                            and self.play_step > 0
                        ):
                            self.is_playing = False
                            self._paused_stage_note = f"Paused at start of {self.stage_starts_map[self.play_step]}"
                            self._update_token_display()
                        elif self.play_step > 0:
                            self._enqueue_step(-1)
                        else:
                            self.is_playing = False
                    else:
                        self.is_playing = False

        def _finish_anim(self):
            st = self.anim_state
            self.anim_state = None
            if st is None:
                return
            self.nxn_cube.apply_move(st["axis"], st["pred"], st["cw_q"])
            self.play_step = st["next_step"]
            self._update_token_display()
            self._render_cubes()

        # ------------------------------------------------------------------
        # 3D Cube Viewpoint Controls & Smooth 1-Axis Drag
        # ------------------------------------------------------------------

        def _on_toggle_labels(self, c):
            self.show_labels = bool(c)
            self._persist_all()
            self._render_cubes()

        def _on_toggle_letters(self, c):
            self.show_letters = bool(c)
            self._persist_all()
            self._render_cubes()

        def _on_toggle_net(self, c):
            self.show_net = bool(c)
            self.net_2d.setVisible(self.show_net)
            self._persist_all()
            self._render_cubes()

        def _on_toggle_iso(self, c):
            self.projection = "iso" if c else "persp"
            self._persist_all()
            self._render_cubes()

        def _detect_view_faces(self):
            bf = max(FACE_ORDER, key=lambda f: vec_dot(mat_vec(self.rot_matrix, FACE_DEFS[f]["normal"]), self.view_front_dir))
            vf = FACE_DEFS[bf]["normal"]
            ortho = [f for f in FACE_ORDER if vec_dot(FACE_DEFS[f]["normal"], vf) == 0]
            bt = max(ortho, key=lambda f: vec_dot(mat_vec(self.rot_matrix, FACE_DEFS[f]["normal"]), self.view_top_dir))
            return bf, bt

        def _on_left_press(self, x, y, width):
            self._cancel_snap_anim()
            self.drag_start = (x, y)
            self.last_mouse = (x, y)
            self.drag_axis = None
            self.drag_angle = 0.0
            self.is_dragging = True
            self.drag_side = "left" if x < (width * 0.5) else "right"

        def _on_mouse_drag(self, x, y):
            if not self.is_dragging:
                return
            if self.drag_axis is None:
                dx0, dy0 = x - self.drag_start[0], y - self.drag_start[1]
                if abs(dx0) < 5.0 and abs(dy0) < 5.0:
                    return
                self.drag_axis = "Y" if abs(dx0) >= abs(dy0) else ("X" if self.drag_side == "left" else "Z")
                self.last_mouse = (x, y)
                return
            dx, dy = x - self.last_mouse[0], y - self.last_mouse[1]
            self.last_mouse = (x, y)
            sens = 0.0085
            if self.drag_axis == "Y":
                self.drag_angle += dx * sens
            elif self.drag_axis == "X":
                self.drag_angle += dy * sens
            else:
                self.drag_angle += -dy * sens
            rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[self.drag_axis]
            self.rot_matrix = orthonormalize_matrix(mat_mul(self.view_base_mat, mat_mul(rot_fn(self.drag_angle), self.cube_orient_mat)))
            self._render_cubes()

        def _on_mouse_release(self):
            self.is_dragging = False
            if self.drag_axis is None:
                return
            axis, cur = self.drag_axis, self.drag_angle
            self.drag_axis = None
            self.drag_angle = 0.0
            target = round(cur / (math.pi / 2.0)) * (math.pi / 2.0)
            self.cube_anim_state = {
                "axis": axis, "start": cur, "target": target,
                "start_mat": [list(r) for r in self.cube_orient_mat],
                "t0": time.perf_counter(), "dur": 0.14,
            }
            self._tick_snap_release()

        def _cancel_snap_anim(self):
            self.snap_timer.stop()
            if self.cube_anim_state:
                st = self.cube_anim_state
                self.cube_anim_state = None
                rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[st["axis"]]
                self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(st["target"]), st["start_mat"]))
                self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)

        def _tick_snap_release(self):
            st = self.cube_anim_state
            if not st:
                return
            t = min(1.0, (time.perf_counter() - st["t0"]) / st["dur"])
            eased = t * t * (3.0 - 2.0 * t)
            ang = st["start"] + (st["target"] - st["start"]) * eased
            rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[st["axis"]]
            self.rot_matrix = orthonormalize_matrix(mat_mul(self.view_base_mat, mat_mul(rot_fn(ang), st["start_mat"])))
            self._render_cubes()
            if t < 1.0:
                self.snap_timer.start(16)
            else:
                self.cube_anim_state = None
                self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(st["target"]), st["start_mat"]))
                self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
                self._render_cubes()

        def _render_cubes(self):
            tf, tt = self._detect_view_faces()
            sc = self.get_scheme()
            self.viewport.set_render_state(
                self.nxn_cube, self.rot_matrix, tf, tt, self.projection,
                self.show_labels, self.show_letters, self.anim_state, sc["panel"], sc["fg"],
                skin_manager=self.skins,
            )
            if self.show_net:
                self.net_2d.set_state(
                    self.nxn_cube, self.show_letters, sc["bg"], sc["fg"], sc["border"],
                    skin_manager=self.skins,
                )


def main():
    if "--self-test" in sys.argv:
        ok = run_headless_self_test(25)
        sys.exit(0 if ok else 1)

    if not HAS_PYSIDE6:
        raise SystemExit(
            "PySide6 is required to run the desktop GUI.\n"
            "Install with: pip install PySide6 PyOpenGL\n"
            "Or run the headless solver verification with: python3 rubiks_cube_method_v12.py --self-test"
        )

    fmt = QSurfaceFormat()
    fmt.setDepthBufferSize(24)
    fmt.setSamples(4)
    QSurfaceFormat.setDefaultFormat(fmt)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    refresh_supported_media_formats()

    win = RubiksMethodApp()
    win.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
