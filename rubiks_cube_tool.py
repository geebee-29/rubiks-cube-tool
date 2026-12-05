import csv
import ctypes
import json
import math
import os
import platform
import random
import re
import sys
import time
import tkinter as tk
from collections import deque
from tkinter import filedialog, messagebox, ttk

# ==============================================================================
# Application Identity, Paths & Constants
# ==============================================================================

APP_NAME = "Rubik's Cube Algorithm Translator and Solve Playback Machine 9000"
APP_VERSION = "6.1"

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".rubiks_cube_tool_settings.json")

PUZZLES = ["2x2x2", "3x3x3", "4x4x4", "5x5x5", "6x6x6", "7x7x7"]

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

MOVE_AXIS_ORIG = {
    "R": (1, 0, 0),  "r": (1, 0, 0),  "Rw": (1, 0, 0),  "x": (1, 0, 0),
    "L": (-1, 0, 0), "l": (-1, 0, 0), "Lw": (-1, 0, 0), "M": (-1, 0, 0),
    "U": (0, 1, 0),  "u": (0, 1, 0),  "Uw": (0, 1, 0),  "y": (0, 1, 0),
    "D": (0, -1, 0), "d": (0, -1, 0), "Dw": (0, -1, 0), "E": (0, -1, 0),
    "F": (0, 0, 1),  "f": (0, 0, 1),  "Fw": (0, 0, 1),  "S": (0, 0, 1),  "z": (0, 0, 1),
    "B": (0, 0, -1), "b": (0, 0, -1), "Bw": (0, 0, -1),
}

NXN_MOVE_PAT = r"(?:[2-9]?[RLUDFB]w?|[2-9]?[rludfb]|[MESxyz])(?:2'?|['’])?"
NXN_MOVE_REGEX = re.compile(r"([2-9]?[RLUDFB]w?|[2-9]?[rludfb]|[MESxyz])(2'?|['’])?")
NXN_TOKEN_GROUP_REGEX = re.compile(rf"(?:{NXN_MOVE_PAT})+")

TRUE_ISO_DEG = round(math.degrees(math.asin(math.tan(math.radians(30)))), 2)
CUBE_VIEW_PRESETS = [
    (TRUE_ISO_DEG, f"True Isometric ({TRUE_ISO_DEG:.2f}°)"),
    (45.0,         "Steep Isometric (45° — Default)"),
    (60.0,         "High Isometric (60°)"),
    (90.0,         "Top-Down Flat (90°)"),
]

BUILTIN_SCHEMES = {
    "Classic Light": {
        "mode": "light", "bg": "#ECEFF4", "panel": "#F7F9FC", "fg": "#1B1E28",
        "input_bg": "#FFFFFF", "input_fg": "#11131A", "border": "#C5CCD6", "accent": "#2563EB",
    },
    "Classic Dark": {
        "mode": "dark", "bg": "#161822", "panel": "#1F2230", "fg": "#E6EAF2",
        "input_bg": "#272B3B", "input_fg": "#F5F7FC", "border": "#3A4058", "accent": "#60A5FA",
    },
    "Obsidian High-Contrast": {
        "mode": "dark", "bg": "#0D0E12", "panel": "#16181F", "fg": "#F8FAFC",
        "input_bg": "#1E212B", "input_fg": "#FFFFFF", "border": "#475569", "accent": "#38BDF8",
    },
    "Warm Paper": {
        "mode": "light", "bg": "#D9C3A5", "panel": "#E4D2B9", "fg": "#2C1D11",
        "input_bg": "#EDE0CC", "input_fg": "#22150B", "border": "#AD8F69", "accent": "#8B4E24",
    },
    "Desert": {
        "mode": "light", "bg": "#E7D5AE", "panel": "#EFE1C1", "fg": "#362516",
        "input_bg": "#F5EBD3", "input_fg": "#281A0D", "border": "#BE9F6B", "accent": "#B8522D",
    },
    "Beach": {
        "mode": "light", "bg": "#F3E6AE", "panel": "#F7EDC1", "fg": "#10374F",
        "input_bg": "#FAF3D4", "input_fg": "#0B283A", "border": "#CBB976", "accent": "#008B9A",
    },
    "Sky Daydream": {
        "mode": "light", "bg": "#A6CEEE", "panel": "#BCDCF5", "fg": "#0D2740",
        "input_bg": "#D1E8FA", "input_fg": "#091E33", "border": "#6EA3CE", "accent": "#155FA0",
    },
    "Mocha": {
        "mode": "dark", "bg": "#241A15", "panel": "#31241E", "fg": "#F3E6D8",
        "input_bg": "#3E2E26", "input_fg": "#FFF7EE", "border": "#6F5243", "accent": "#D49B6A",
    },
    "Wilderness": {
        "mode": "dark", "bg": "#132219", "panel": "#1B3024", "fg": "#E6EFE7",
        "input_bg": "#233C2E", "input_fg": "#F4FAF5", "border": "#456B54", "accent": "#6BCB77",
    },
    "Evening": {
        "mode": "dark", "bg": "#1D172B", "panel": "#28203B", "fg": "#EFE9FA",
        "input_bg": "#33294B", "input_fg": "#FAF7FF", "border": "#5A4A80", "accent": "#F49D6E",
    },
}

BUILTIN_BASICS = [
    {"name": "Sexy Move",    "alg": "R U R' U'"},
    {"name": "Sune",         "alg": "R U R' U R U2 R'"},
    {"name": "Sledgehammer", "alg": "R' F R F'"},
    {"name": "Niklas",       "alg": "U R U' L' U R' U' L"},
]

TWOLOOK_OLL = [
    {"name": "2-Look: Line (OLL 45)",             "alg": "F R U R' U' F'"},
    {"name": "2-Look: Corner / L-Shape (OLL 44)", "alg": "f R U R' U' f'"},
    {"name": "2-Look: Dot (Line + Corner)",       "alg": "F R U R' U' F'\nf R U R' U' f'"},
    {"name": "OLL 27 — Sune",                     "alg": "R U R' U R U2 R'"},
    {"name": "OLL 26 — Anti-Sune",                "alg": "R U2 R' U' R U' R'"},
    {"name": "OLL 21 — H (Double Sune)",          "alg": "R U2 R' U' R U R' U' R U' R'"},
    {"name": "OLL 22 — Pi (Bruno)",               "alg": "R U2 R2 U' R2 U' R2 U2 R"},
    {"name": "OLL 25 — L (Bowtie)",               "alg": "F' r U R' U' r' F R"},
    {"name": "OLL 24 — T (Chameleon)",            "alg": "r U R' U' r' F R F'"},
    {"name": "OLL 23 — U (Headlights)",           "alg": "R2 D R' U2 R D' R' U2 R'"},
]

OLL_GROUPS = [
    ("Dot Cases (1–4, 17–20)", [
        ("OLL 1 — Runway",         "R U2 R2 F R F' U2 R' F R F'"),
        ("OLL 2 — Zamboni",        "F R U R' U' F' f R U R' U' f'"),
        ("OLL 3 — Anti-Mouse",     "f R U R' U' f' U' F R U R' U' F'"),
        ("OLL 4 — Mouse",          "f R U R' U' f' U F R U R' U' F'"),
        ("OLL 17 — Slash",         "R U R' U R' F R F' U2 R' F R F'"),
        ("OLL 18 — Crown",         "r U R' U R U2 r2 U' R U' R' U2 r"),
        ("OLL 19 — Bunny",         "M U R U R' U' M' R' F R F'"),
        ("OLL 20 — X-Checkers",    "r U R' U' M2 U R U' R' U' M'"),
    ]),
    ("T, C & W Shapes", [
        ("OLL 33 — T Key",         "R U R' U' R' F R F'"),
        ("OLL 45 — T Suit Up",     "F R U R' U' F'"),
        ("OLL 34 — C City",        "R U R2 U' R' F R U R U' F'"),
        ("OLL 46 — C Seesaw",      "R' U' R' F R F' U R"),
        ("OLL 36 — W Sea Weed",    "L' U' L U' L' U L U L F' L' F"),
        ("OLL 38 — W Mario",       "R U R' U R U' R' U' R' F R F'"),
    ]),
    ("Squares & Lightning", [
        ("OLL 5 — Lefty Square",   "l' U2 L U L' U l"),
        ("OLL 6 — Righty Square",  "r U2 R' U' R U' r'"),
        ("OLL 7 — Wide Sune",      "r U R' U R U2 r'"),
        ("OLL 8 — Left Wide Sune", "l' U' L U' L' U2 l"),
        ("OLL 11 — Downstairs",    "r U R' U R' F R F' R U2 r'"),
        ("OLL 12 — Upstairs",      "M' R' U' R U' R' U2 R U' M"),
        ("OLL 39 — Fung",          "L F' L' U' L U F U' L'"),
        ("OLL 40 — Anti-Fung",     "R' F R U R' U' F' U R"),
    ]),
    ("Fish & Knight Shapes", [
        ("OLL 9 — Kite",           "R U R' U' R' F R2 U R' U' F'"),
        ("OLL 10 — Anti-Kite",     "R U R' U R' F R F' R U2 R'"),
        ("OLL 35 — Fish Salad",    "R U2 R2 F R F' R U2 R'"),
        ("OLL 37 — Mounted Fish",  "F R' F' R U R U' R'"),
        ("OLL 13 — Gun",           "r U' r' U' r U r' F' U F"),
        ("OLL 14 — Anti-Gun",      "R' F R U R' F' R F U' F'"),
        ("OLL 15 — Squeegee",      "r' U' r R' U' R U r' U r"),
        ("OLL 16 — Anti-Squeegee", "r U r' R U R' U' r U' r'"),
    ]),
    ("P & Awkward Shapes", [
        ("OLL 31 — Couch",         "R' U' F U R U' R' F' R"),
        ("OLL 32 — Anti-Couch",    "S R U R' U' R' F R f'"),
        ("OLL 43 — Anti-P",        "f' L' U' L U f"),
        ("OLL 44 — P Shape",       "f R U R' U' f'"),
        ("OLL 29 — Awkward 1",     "M U R U R' U' R' F R F' M'"),
        ("OLL 30 — Awkward 2",     "F U R U2 R' U' R U2 R' U' F'"),
        ("OLL 41 — Awkward 3",     "R U R' U R U2 R' F R U R' U' F'"),
        ("OLL 42 — Awkward 4",     "R' U' R U' R' U2 R F R U R' U' F'"),
    ]),
    ("Line & L Shapes", [
        ("OLL 51 — Bottlecap",     "f R U R' U' R U R' U' f'"),
        ("OLL 52 — Rice Cooker",   "R' F' U' F U' R U R' U R"),
        ("OLL 55 — Highway",       "R U2 R2 U' R U' R' U2 F R F'"),
        ("OLL 56 — Streetlights",  "r' U' r U' R' U R U' R' U R r' U r"),
        ("OLL 47 — Anti-Breakneck","F' L' U' L U L' U' L U F"),
        ("OLL 48 — Breakneck",     "F R U R' U' R U R' U' F'"),
        ("OLL 49 — Right Squeezy", "r U' r2 U r2 U r2 U' r"),
        ("OLL 50 — Left Squeezy",  "r' U r2 U' r2 U' r2 U r'"),
        ("OLL 53 — Frying Pan",    "r' U' R U' R' U R U' R' U2 r"),
        ("OLL 54 — Anti-Frying Pan","r U R' U R U' R' U R U2 r'"),
    ]),
    ("All Corners Oriented", [
        ("OLL 28 — Stealth",       "r U R' U' M U R U' R'"),
        ("OLL 57 — Mummy (H-EO)",  "R U R' U' M' U R U' r'"),
    ]),
]

PLL_SETS = {
    "AI Searched (Standard)": [
        ("T Perm",  "R U R' U'\nR' F R2 U'\nR' U' R U R' F'"),
        ("Y Perm",  "F R U' R' U'\nR U R' F'\nR U R' U'\nR' F R F'"),
        ("Ua Perm", "R U' R U R U R U' R' U' R2"),
        ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
        ("H Perm",  "M2 U M2 U2 M2 U M2"),
        ("Z Perm",  "M' U M2 U M2 U M' U2 M2"),
        ("Aa Perm", "x R' U R' D2 R U' R' D2 R2 x'"),
        ("Ab Perm", "x R2 D2 R U R' D2 R U' R x'"),
        ("F Perm",  "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R"),
        ("Ja Perm", "x R2 F R F' R U2 r' U r U2 x'"),
        ("Jb Perm", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("Ra Perm", "R U' R' U' R U R D R' U' R D' R' U2 R'"),
        ("Rb Perm", "R' U2 R U2 R' F R U R' U' R' F' R2"),
        ("Ga Perm", "R2 U R' U R' U' R U' R2 U' D R' U R D'"),
        ("Gb Perm", "R' U' R U D' R2 U R' U R U' R U' R2 D"),
        ("Gc Perm", "R2 U' R U' R U R' U R2 U D' R U' R' D"),
        ("Gd Perm", "R U R' U' D R2 U' R U' R' U R' U R2 D'"),
        ("E Perm",  "x' R U' R' D R U R' D' R U R' D R U' R' D' x"),
        ("Na Perm", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'"),
        ("Nb Perm", "R' U R U' R' F' U' F R U R' F R' F' R U' R"),
        ("V Perm",  "R' U R' U' R D' R' D R' U D' R2 U' R2 D R2"),
    ],
    "J Perm": [
        ("T Perm",  "R U R' U'\nR' F R2 U'\nR' U' R U R' F'"),
        ("Y Perm",  "F R U' R' U'\nR U R' F'\nR U R' U'\nR' F R F'"),
        ("Ua Perm", "R U' R U R U R U' R' U' R2"),
        ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
        ("H Perm",  "M2 U' M2 U2 M2 U' M2"),
        ("Z Perm",  "M' U' M2 U' M2 U' M' U2 M2"),
        ("Aa Perm", "l' U R' D2 R U' R' D2 R2"),
        ("Ab Perm", "x R2 D2 R U R' D2 R U' R x'"),
        ("F Perm",  "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R"),
        ("Ja Perm", "x R2 F R F' R U2 r' U r U2 x'"),
        ("Jb Perm", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("Ra Perm", "R U' R2 D' R U R' D R U' R U' R' U R U R'"),
        ("Rb Perm", "R' U2 R U2 R' F R U R' U' R' F' R2"),
        ("Ga Perm", "R2 U R' U R' U' R U' R2 U' D R' U R D'"),
        ("Gb Perm", "R' U' R U D' R2 U R' U R U' R U' R2 D"),
        ("Gc Perm", "R2 U' R U' R U R' U R2 U D' R U' R' D"),
        ("Gd Perm", "R U R' U' D R2 U' R U' R' U R' U R2 D'"),
        ("E Perm",  "x' R U' R' D R U R' D' R U R' D R U' R' D' x"),
        ("Na Perm", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'"),
        ("Nb Perm", "R' U R U' R' F' U' F R U R' F R' F' R U' R"),
        ("V Perm",  "R' U R' U' R D' R' D R' U D' R2 U' R2 D R2"),
    ],
    "CubeHead": [
        ("T Perm",  "R U R' U'\nR' F R2 U'\nR' U' R U R' F'"),
        ("Y Perm",  "F R U' R' U'\nR U R' F'\nR U R' U'\nR' F R F'"),
        ("Ua Perm", "R U R' U R' U' R2 U' R' U R' U R"),
        ("Ub Perm", "R' U R' U' R' U' R' U R U R2"),
        ("H Perm",  "M2 U' M2 U2 M2 U' M2"),
        ("Z Perm",  "M' U' M2 U' M2 U' M' U2 M2"),
        ("Aa Perm", "x R' U R' D2 R U' R' D2 R2 x'"),
        ("Ab Perm", "x R2 D2 R U R' D2 R U' R x'"),
        ("F Perm",  "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R"),
        ("Ja Perm", "x R2 F R F' R U2 r' U r U2 x'"),
        ("Jb Perm", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("Ra Perm", "R U' R' U' R U R D R' U' R D' R' U2 R'"),
        ("Rb Perm", "R' U2 R U2 R' F R U R' U' R' F' R2"),
        ("Ga Perm", "R2 U R' U R' U' R U' R2 D U' R' U R D'"),
        ("Gb Perm", "R' U' R U D' R2 U R' U R U' R U' R2 D"),
        ("Gc Perm", "R2 F2 R U2 R U2 R' F R U R' U' R' F R2"),
        ("Gd Perm", "D' R U R' U' D R2 U' R U' R' U R' U R2"),
        ("E Perm",  "x' R U' R' D R U R' D' R U R' D R U' R' D' x"),
        ("Na Perm", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'"),
        ("Nb Perm", "R' U R U' R' F' U' F R U R' U' R U' f R f'"),
        ("V Perm",  "R' U R' U' R D' R' D R' U D' R2 U' R2 D R2"),
    ],
    "CubeSkills (Feliks Zemdegs)": [
        ("T Perm",  "R U R' U'\nR' F R2 U'\nR' U' R U R' F'"),
        ("Y Perm",  "F R U' R' U'\nR U R' F'\nR U R' U'\nR' F R F'"),
        ("Ua Perm", "R U' R U R U R U' R' U' R2"),
        ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
        ("H Perm",  "M2 U M2 U2 M2 U M2"),
        ("Z Perm",  "M' U M2 U M2 U M' U2 M2"),
        ("Aa Perm", "x R' U R' D2 R U' R' D2 R2 x'"),
        ("Ab Perm", "x R2 D2 R U R' D2 R U' R x'"),
        ("F Perm",  "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R"),
        ("Ja Perm", "R' U L' U2 R U' R' U2 R L"),
        ("Jb Perm", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("Ra Perm", "R U' R' U' R U R D R' U' R D' R' U2 R'"),
        ("Rb Perm", "R' U2 R U2 R' F R U R' U' R' F' R2"),
        ("Ga Perm", "R2 u R' U R' U' R u' R2 y' R' U R"),
        ("Gb Perm", "F' U' F R2 u R' U R U' R u' R2"),
        ("Gc Perm", "R2 U' R U' R U R' U R2 D' U R U' R' D"),
        ("Gd Perm", "R U R' y' R2 u' R U' R' U R' u R2"),
        ("E Perm",  "x' R U' R' D R U R' D' R U R' D R U' R' D' x"),
        ("Na Perm", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'"),
        ("Nb Perm", "R' U L' U2 R U' L R' U L' U2 R U' L"),
        ("V Perm",  "R' U R' U' y R' F' R2 U' R' U R' F R F"),
    ],
    "Yiheng Wang (Modern Pro)": [
        ("T Perm",  "R U R' U'\nR' F R2 U'\nR' U' R U R' F'"),
        ("Y Perm",  "F R U' R' U'\nR U R' F'\nR U R' U'\nR' F R F'"),
        ("Ua Perm", "R U R' U R' U' R2 U' R' U R' U R"),
        ("Ub Perm", "R' U R' U' R' U' R' U R U R2"),
        ("H Perm",  "M2 U2 M2 U M2 U2 M2"),
        ("Z Perm",  "M' U M2 U M2 U M' U2 M2"),
        ("Aa Perm", "x R' U R' D2 R U' R' D2 R2 x'"),
        ("Ab Perm", "x R2 D2 R U R' D2 R U' R x'"),
        ("F Perm",  "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R"),
        ("Ja Perm", "L' U' L F L' U' L U L F' L2 U L"),
        ("Jb Perm", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("Ra Perm", "R U' R' U' R U R D R' U' R D' R' U2 R'"),
        ("Rb Perm", "R' U2 R U2 R' F R U R' U' R' F' R2"),
        ("Ga Perm", "R2 U R' U R' U' R U' R2 U' D R' U R D'"),
        ("Gb Perm", "F' U' F R2 u R' U R U' R u' R2"),
        ("Gc Perm", "R2 F2 R U2 R U2 R' F R U R' U' R' F R2"),
        ("Gd Perm", "D' R U R' U' D R2 U' R U' R' U R' U R2"),
        ("E Perm",  "x' R U' R' D R U R' D' R U R' D R U' R' D' x"),
        ("Na Perm", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'"),
        ("Nb Perm", "R' U R U' R' F' U' F R U R' U' R U' f R f'"),
        ("V Perm",  "R' U R' U' R D' R' D R' U D' R2 U' R2 D R2"),
    ],
}


# ==============================================================================
# Window Centering & 3D Math Helpers
# ==============================================================================

def center_window_on_parent(win, parent, width=None, height=None):
    win.update_idletasks()
    parent.update_idletasks()
    ww = width if width else win.winfo_reqwidth()
    wh = height if height else win.winfo_reqheight()
    pw = parent.winfo_width()
    ph = parent.winfo_height()
    px = parent.winfo_rootx()
    py = parent.winfo_rooty()
    x = px + (pw - ww) // 2
    y = py + (ph - wh) // 2
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = max(10, min(x, sw - ww - 10))
    y = max(10, min(y, sh - wh - 30))
    win.geometry(f"{ww}x{wh}+{x}+{y}")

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
    return [
        [sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)]
        for i in range(3)
    ]

def mat_vec(M, v):
    return (
        M[0][0] * v[0] + M[0][1] * v[1] + M[0][2] * v[2],
        M[1][0] * v[0] + M[1][1] * v[1] + M[1][2] * v[2],
        M[2][0] * v[0] + M[2][1] * v[1] + M[2][2] * v[2],
    )

def orthonormalize_matrix(M):
    def norm(v):
        length = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
        return [v[0] / length, v[1] / length, v[2] / length]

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

def build_iso_base_matrix(elev_deg):
    return mat_mul(rot_x(math.radians(elev_deg)), rot_y(math.radians(-45.0)))

def rotate_axis_angle(v, axis, angle_rad):
    c = math.cos(angle_rad)
    s = math.sin(angle_rad)
    k_dot_v = vec_dot(axis, v)
    k_cross_v = vec_cross(axis, v)
    return (
        v[0] * c + k_cross_v[0] * s + axis[0] * k_dot_v * (1.0 - c),
        v[1] * c + k_cross_v[1] * s + axis[1] * k_dot_v * (1.0 - c),
        v[2] * c + k_cross_v[2] * s + axis[2] * k_dot_v * (1.0 - c),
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

def set_windows_titlebar_dark(window, is_dark):
    if sys.platform != "win32":
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        val = ctypes.c_int(1 if is_dark else 0)
        res = ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
        if res != 0:
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:
        pass


# ==============================================================================
# Orientation, Algorithm Parsing & Transformation
# ==============================================================================

def _apply_cube_rot_to_vec(v, move):
    x, y, z = v
    if move == "x":  return (x, z, -y)
    if move == "x'": return (x, -z, y)
    if move == "x2": return (x, -y, -z)
    if move == "y":  return (-z, y, x)
    if move == "y'": return (z, y, -x)
    if move == "y2": return (-x, y, -z)
    if move == "z":  return (y, -x, z)
    if move == "z'": return (-y, x, z)
    if move == "z2": return (-x, -y, z)
    return v

def build_orientation_table():
    start_positions = {f: FACE_DEFS[f]["normal"] for f in FACE_ORDER}

    def state_key(pos_dict):
        front_face = next(f for f, v in pos_dict.items() if v == (0, 0, 1))
        top_face = next(f for f, v in pos_dict.items() if v == (0, 1, 0))
        return (front_face, top_face)

    table = {state_key(start_positions): []}
    q = deque([(start_positions, [])])
    rot_moves = ["y", "y'", "y2", "x", "x'", "x2", "z", "z'", "z2"]
    while q:
        pos, path = q.popleft()
        for m in rot_moves:
            new_pos = {f: _apply_cube_rot_to_vec(v, m) for f, v in pos.items()}
            key = state_key(new_pos)
            if key not in table:
                new_path = path + [m]
                table[key] = new_path
                q.append((new_pos, new_path))
    return table

ORIENTATION_TABLE = build_orientation_table()


def split_move_prefix(base):
    if base and base[0].isdigit():
        return base[0], base[1:]
    return "", base


def parse_algorithm_line(text, puzzle="3x3x3"):
    tokens = []
    invalid = []
    n = int(puzzle[0])

    for chunk_match in re.finditer(r"\S+", text):
        chunk = chunk_match.group(0)
        if not NXN_TOKEN_GROUP_REGEX.fullmatch(chunk):
            invalid.append(chunk)
            continue

        for match in NXN_MOVE_REGEX.finditer(chunk):
            base = match.group(1)
            mod = match.group(2) or ""
            if mod == "’":
                mod = "'"
            elif mod == "2'":
                mod = "2"

            prefix, core = split_move_prefix(base)
            if prefix and int(prefix) >= n:
                invalid.append(f"{base}{mod}")
                continue
            if n % 2 == 0 and core in ("M", "E", "S"):
                invalid.append(f"{base}{mod}")
                continue
            tokens.append((base, mod))

    return tokens, invalid


def parse_algorithm_multiline(text, puzzle="3x3x3"):
    lines = text.splitlines() if text else []
    parsed_lines, all_invalid = [], []
    for line in lines:
        toks, inv = parse_algorithm_line(line, puzzle=puzzle)
        parsed_lines.append(toks)
        all_invalid.extend(inv)
    return parsed_lines, all_invalid


def format_tokens(tokens):
    return " ".join(f"{b}{m}" for b, m in tokens)

def format_multiline(lines_of_tokens):
    return "\n".join(format_tokens(toks) for toks in lines_of_tokens)

def invert_modifier(mod):
    if mod == "":
        return "'"
    if mod == "'":
        return ""
    return "2"


def reorient_tokens(tokens, front_face, top_face):
    new_basis = orientation_basis(front_face, top_face)
    vec_to_face = {vec: face for face, vec in new_basis.items()}

    out = []
    for base, mod in tokens:
        prefix, core = split_move_prefix(base)
        axis_orig = MOVE_AXIS_ORIG[core]
        new_face = vec_to_face[axis_orig]

        if core in ("R", "L", "U", "D", "F", "B"):
            out.append((f"{prefix}{new_face}", mod))
        elif core in ("r", "l", "u", "d", "f", "b"):
            out.append((f"{prefix}{new_face.lower()}", mod))
        elif core in ("Rw", "Lw", "Uw", "Dw", "Fw", "Bw"):
            out.append((f"{prefix}{new_face}w", mod))
        elif core in ("M", "E", "S"):
            if new_face in ("L", "R"):
                mapped, flip = ("M", new_face == "R")
            elif new_face in ("D", "U"):
                mapped, flip = ("E", new_face == "U")
            else:
                mapped, flip = ("S", new_face == "B")
            out.append((mapped, invert_modifier(mod) if flip else mod))
        elif core in ("x", "y", "z"):
            if new_face in ("R", "L"):
                mapped, flip = ("x", new_face == "L")
            elif new_face in ("U", "D"):
                mapped, flip = ("y", new_face == "D")
            else:
                mapped, flip = ("z", new_face == "B")
            out.append((mapped, invert_modifier(mod) if flip else mod))
    return out


MIRROR_SWAP_MAP = {
    "R": ("L", True),   "L": ("R", True),
    "r": ("l", True),   "l": ("r", True),
    "Rw": ("Lw", True), "Lw": ("Rw", True),
    "U": ("U", True),   "D": ("D", True),
    "u": ("u", True),   "d": ("d", True),
    "Uw": ("Uw", True), "Dw": ("Dw", True),
    "F": ("F", True),   "B": ("B", True),
    "f": ("f", True),   "b": ("b", True),
    "Fw": ("Fw", True), "Bw": ("Bw", True),
    "M": ("M", False),  "E": ("E", True),  "S": ("S", True),
    "x": ("x", False),  "y": ("y", True),  "z": ("z", True),
}


def mirror_left_right_tokens(tokens):
    out = []
    for base, mod in tokens:
        prefix, core = split_move_prefix(base)
        new_core, flip = MIRROR_SWAP_MAP[core]
        out.append((f"{prefix}{new_core}", invert_modifier(mod) if flip else mod))
    return out


def reverse_order_lines(lines_of_tokens):
    return [list(reversed(toks)) for toks in reversed(lines_of_tokens) if toks or len(lines_of_tokens) == 1]

def reverse_inverse_lines(lines_of_tokens):
    return [
        [(b, invert_modifier(m)) for b, m in reversed(toks)]
        for toks in reversed(lines_of_tokens)
        if toks or len(lines_of_tokens) == 1
    ]


# ==============================================================================
# NxN Cube 3D State Engine (2x2x2 through 7x7x7)
# ==============================================================================

class NxNCubeState:
    def __init__(self, n=3):
        self.n = n
        self.cubies = []
        self.reset()

    def set_size(self, n):
        self.n = n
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
                            is_center = (n % 2 == 1) and (abs(ix) + abs(iy) + abs(iz) == max_c)
                            stickers[norm] = {
                                "orig_face": fkey,
                                "color": FACE_DEFS[fkey]["color"],
                                "letter": fkey if is_center else None,
                            }
                    self.cubies.append({"pos": (ix, iy, iz), "stickers": stickers})

    def move_spec(self, base, mod, frame_front, frame_top):
        n = self.n
        max_c = n - 1
        prefix, core = split_move_prefix(base)
        axes = orientation_basis(frame_front, frame_top)

        if core in ("R", "L", "U", "D", "F", "B"):
            axis = axes[core]
            depth = int(prefix) if prefix else 1
            target = max_c - 2 * (depth - 1)
            pred = lambda pos, ax=axis, t=target: vec_dot(pos, ax) == t
        elif core in ("r", "l", "u", "d", "f", "b", "Rw", "Lw", "Uw", "Dw", "Fw", "Bw"):
            axis = axes[core[0].upper()]
            depth = int(prefix) if prefix else 2
            min_proj = max_c - 2 * (depth - 1)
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
                c["stickers"] = {
                    rotate_int_90(norm, axis, cw_quarters): st
                    for norm, st in c["stickers"].items()
                }


# ==============================================================================
# csTimer JSON & Playback File Loader Dialog
# ==============================================================================

def is_valid_move_token(tok):
    return bool(NXN_MOVE_REGEX.fullmatch(tok))

def parse_cstimer_bt_moves(raw_str):
    moves, times = [], []
    for part in raw_str.strip().split():
        if "@" in part:
            mv, ts = part.split("@", 1)
            if is_valid_move_token(mv):
                moves.append(mv)
                try:
                    times.append(int(ts))
                except ValueError:
                    times.append(0)
        elif is_valid_move_token(part):
            moves.append(part)
            times.append(0)
    return " ".join(moves), times

def extract_cstimer_solves(data):
    solves = []
    for sess_key in sorted(data.keys()):
        if not sess_key.startswith("session"):
            continue
        sess_list = data.get(sess_key)
        if not isinstance(sess_list, list):
            continue
        for idx, entry in enumerate(sess_list, start=1):
            if not isinstance(entry, list) or len(entry) < 2:
                continue
            time_info = entry[0]
            scramble = str(entry[1]) if len(entry) > 1 else ""
            comment = str(entry[2]) if len(entry) > 2 else ""
            bt_raw = entry[4] if len(entry) > 4 else None
            bt_moves, bt_times = "", []
            if isinstance(bt_raw, list) and bt_raw:
                bt_moves, bt_times = parse_cstimer_bt_moves(str(bt_raw[0]))
            elif isinstance(bt_raw, str):
                bt_moves, bt_times = parse_cstimer_bt_moves(bt_raw)

            penalty, ms = (time_info[0], time_info[1]) if isinstance(time_info, list) and len(time_info) >= 2 else (0, 0)
            if penalty == -1:
                time_str = "DNF"
            else:
                sec = ms / 1000.0
                time_str = f"{sec:.2f}s" + ("+" if penalty == 2000 else "")
            solves.append({
                "session": sess_key, "num": idx, "time_str": time_str,
                "scramble": scramble, "comment": comment,
                "solution": bt_moves, "timestamps": bt_times,
            })
    return solves


class CsTimerSolveDialog(tk.Toplevel):
    def __init__(self, parent, solves, app):
        super().__init__(parent)
        self.title("Load Solve / Scramble from csTimer JSON")
        self.transient(parent)
        self.grab_set()
        self.solves = solves
        self.result = None
        self.configure(bg=app.get_active_scheme()["bg"])

        main = ttk.Frame(self, padding=10)
        main.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            main,
            text="Select a csTimer solve. The Scramble sets the starting cube state, and Bluetooth moves play back the solve.",
            wraplength=720,
        ).pack(anchor="w", pady=(0, 6))

        cols = ("session", "num", "time", "bt", "scramble")
        self.tree = ttk.Treeview(main, columns=cols, show="headings", height=12)
        self.tree.heading("session", text="Session")
        self.tree.heading("num", text="#")
        self.tree.heading("time", text="Time")
        self.tree.heading("bt", text="Bluetooth Moves?")
        self.tree.heading("scramble", text="Scramble")
        self.tree.column("session", width=85)
        self.tree.column("num", width=45, anchor="center")
        self.tree.column("time", width=75, anchor="e")
        self.tree.column("bt", width=120, anchor="center")
        self.tree.column("scramble", width=395)
        self.tree.pack(fill=tk.BOTH, expand=True)

        for i, s in enumerate(solves):
            has_bt = f"Yes ({len(s['solution'].split())} moves)" if s["solution"] else "Scramble Only"
            self.tree.insert("", tk.END, iid=str(i), values=(s["session"], s["num"], s["time_str"], has_bt, s["scramble"]))
        if solves:
            self.tree.selection_set("0")

        bt_box = ttk.LabelFrame(main, text="Optional: Paste / Override Solve Moves (with or without @ms)", padding=6)
        bt_box.pack(fill=tk.X, pady=(8, 6))
        self.bt_entry = ttk.Entry(bt_box, font=("Consolas", 10))
        self.bt_entry.pack(fill=tk.X)

        self.mode_var = tk.StringVar(value="solve")
        mode_row = ttk.Frame(main)
        mode_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Radiobutton(mode_row, text="Apply Scramble as Start & Play Solution", variable=self.mode_var, value="solve").pack(side=tk.LEFT, padx=(0, 12))
        ttk.Radiobutton(mode_row, text="Play Scramble Only (from Solved)", variable=self.mode_var, value="scramble_only").pack(side=tk.LEFT)

        btns = ttk.Frame(main)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Cancel", command=self.destroy).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btns, text="Load into Playback", command=self._on_load).pack(side=tk.RIGHT)

        center_window_on_parent(self, app.root, 760, 480)

    def _on_load(self):
        sel = self.tree.selection()
        if not sel:
            return
        s = dict(self.solves[int(sel[0])])
        override = self.bt_entry.get().strip()
        if override:
            clean, ts = parse_cstimer_bt_moves(override)
            s["solution"] = clean
            s["timestamps"] = ts
        s["load_mode"] = self.mode_var.get()
        self.result = s
        self.destroy()


# ==============================================================================
# Custom Cube View Angle Popup (0-360° Slider + Editable Entry + Set As / Cancel)
# ==============================================================================

class CustomAngleDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.title("Custom Cube View Angle (0° – 360°)")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.app = app
        self.configure(bg=app.get_active_scheme()["bg"])

        self._orig_angle = float(app.settings.get("view_angle_deg", 45.0))
        self._syncing = False

        main = ttk.Frame(self, padding=14)
        main.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            main,
            text="Choose any cube elevation angle from 0° to 360° (live preview on the cube):",
            wraplength=400,
        ).pack(anchor="w", pady=(0, 10))

        row = ttk.Frame(main)
        row.pack(fill=tk.X, pady=(0, 8))

        self.slider_var = tk.DoubleVar(value=self._orig_angle)
        self.scale = ttk.Scale(row, from_=0.0, to=360.0, variable=self.slider_var, length=270, command=self._on_slider)
        self.scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        self.entry_var = tk.StringVar(value=f"{self._orig_angle:g}")
        self.entry = ttk.Entry(row, textvariable=self.entry_var, width=8, font=("Consolas", 11))
        self.entry.pack(side=tk.LEFT)
        ttk.Label(row, text="°").pack(side=tk.LEFT, padx=(2, 0))

        self.entry.bind("<Return>", self._on_entry_commit)
        self.entry.bind("<FocusOut>", self._on_entry_commit)
        self.entry.bind("<KeyRelease>", self._on_entry_live)

        self.err_var = tk.StringVar()
        ttk.Label(main, textvariable=self.err_var, foreground="#DC2626").pack(anchor="w", pady=(0, 8))

        btns = ttk.Frame(main)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Cancel", command=self._on_cancel).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btns, text="Set As", command=self._on_set_as).pack(side=tk.RIGHT)

        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        center_window_on_parent(self, app.root, 440, 185)
        self.entry.focus_set()

    def _on_slider(self, val):
        if self._syncing:
            return
        self._syncing = True
        ang = round(float(val), 1)
        self.entry_var.set(f"{ang:g}")
        self.err_var.set("")
        self._syncing = False
        self.app.preview_view_angle(ang)

    def _parse_entry(self):
        raw = self.entry_var.get().strip()
        if not raw:
            return None
        val = float(raw)
        if not (0.0 <= val <= 360.0):
            raise ValueError("Angle must be between 0 and 360.")
        return val

    def _on_entry_live(self, _e=None):
        if self._syncing:
            return
        try:
            val = self._parse_entry()
            if val is None:
                return
            self._syncing = True
            self.slider_var.set(val)
            self.err_var.set("")
            self._syncing = False
            self.app.preview_view_angle(val)
        except ValueError:
            pass

    def _on_entry_commit(self, _e=None):
        try:
            val = self._parse_entry()
            if val is None:
                return
            self._syncing = True
            self.slider_var.set(val)
            self.entry_var.set(f"{val:g}")
            self.err_var.set("")
            self._syncing = False
            self.app.preview_view_angle(val)
        except ValueError:
            self.err_var.set("Enter a number between 0 and 360.")

    def _on_set_as(self):
        try:
            val = self._parse_entry()
            if val is None:
                raise ValueError("Empty")
        except ValueError:
            self.err_var.set("Please enter a valid number from 0 to 360.")
            self.entry.focus_set()
            return
        self.app.set_view_angle(val, save=True)
        self.destroy()

    def _on_cancel(self):
        self.app.preview_view_angle(self._orig_angle)
        self.destroy()


# ==============================================================================
# Simplified Preferences Window (Files + Locked 7-16pt Text Size + Motion)
# ==============================================================================

class PreferencesDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.title("Preferences")
        self.transient(parent)
        self.grab_set()
        self.app = app
        self.configure(bg=app.get_active_scheme()["bg"])

        main = ttk.Frame(self, padding=14)
        main.pack(fill=tk.BOTH, expand=True)

        files_box = ttk.LabelFrame(main, text="Algorithm Library Storage", padding=10)
        files_box.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(files_box, text="Saved Algorithms Folder:").pack(anchor="w")
        dir_row = ttk.Frame(files_box)
        dir_row.pack(fill=tk.X, pady=(4, 10))
        self.dir_var = tk.StringVar(value=app.settings["alg_dir"])
        ttk.Entry(dir_row, textvariable=self.dir_var, state="readonly").pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(dir_row, text="Browse Folder...", command=self._choose_alg_dir).pack(side=tk.RIGHT, padx=(6, 0))

        ttk.Label(files_box, text="Default Library File Format:").pack(anchor="w")
        self.fmt_var = tk.StringVar(value=app.settings["alg_format"])
        for label, val in [
            ("JSON (.json) — Recommended", "json"),
            ("Plain Text (.txt)", "txt"),
            ("CSV (.csv)", "csv"),
            ("Markdown (.md)", "md"),
        ]:
            ttk.Radiobutton(files_box, text=label, variable=self.fmt_var, value=val, command=self._save_file_prefs).pack(anchor="w", pady=1)

        self.file_note_var = tk.StringVar(value=f"Active file: {app.get_library_filepath()}")
        ttk.Label(files_box, textvariable=self.file_note_var, wraplength=540).pack(anchor="w", pady=(8, 0))

        ui_box = ttk.LabelFrame(main, text="Text Size, Animation & Mouse", padding=10)
        ui_box.pack(fill=tk.X, pady=(0, 10))

        r_txt = ttk.Frame(ui_box)
        r_txt.pack(fill=tk.X, pady=4)
        ttk.Label(r_txt, text="Text Size (7–16pt):").pack(side=tk.LEFT)
        cur_sz = int(app.settings.get("text_size", 11))
        self.text_size_var = tk.DoubleVar(value=cur_sz)
        self.text_size_lbl_var = tk.StringVar(value=f"{cur_sz}pt")
        ttk.Scale(
            r_txt, from_=7, to=16, variable=self.text_size_var, length=190,
            command=self._on_text_size_slide,
        ).pack(side=tk.LEFT, padx=8)
        ttk.Label(r_txt, textvariable=self.text_size_lbl_var, width=5, font=("Consolas", 10, "bold")).pack(side=tk.LEFT)

        r_anim = ttk.Frame(ui_box)
        r_anim.pack(fill=tk.X, pady=4)
        ttk.Label(r_anim, text="Move Animation Mode:").pack(side=tk.LEFT)
        self.anim_mode_var = tk.StringVar(value=app.settings.get("anim_mode", "smooth"))
        for val, lbl in [("smooth", "Smooth (60 FPS)"), ("balanced", "Balanced (30 FPS)"), ("instant", "Instant Snap")]:
            ttk.Radiobutton(r_anim, text=lbl, variable=self.anim_mode_var, value=val, command=self._save_motion).pack(side=tk.LEFT, padx=8)

        r_sens = ttk.Frame(ui_box)
        r_sens.pack(fill=tk.X, pady=4)
        ttk.Label(r_sens, text="Mouse Drag Sensitivity:").pack(side=tk.LEFT)
        self.sens_var = tk.DoubleVar(value=app.settings.get("mouse_sens", 1.0))
        ttk.Scale(r_sens, from_=0.4, to=2.0, variable=self.sens_var, length=180, command=lambda _v: self._save_motion()).pack(side=tk.LEFT, padx=8)

        ttk.Button(main, text="Close", command=self.destroy).pack(anchor="e")
        center_window_on_parent(self, app.root, 620, 470)

    def _on_text_size_slide(self, val):
        sz = max(7, min(16, int(round(float(val)))))
        self.text_size_lbl_var.set(f"{sz}pt")
        if int(self.app.settings.get("text_size", 11)) != sz:
            self.app.set_text_size(sz)

    def _choose_alg_dir(self):
        d = filedialog.askdirectory(initialdir=self.dir_var.get(), title="Select Saved Algorithms Folder", parent=self)
        if d:
            old_dir = self.app.settings["alg_dir"]
            self.dir_var.set(d)
            if not self._save_file_prefs():
                self.dir_var.set(old_dir)

    def _save_file_prefs(self):
        prev_dir = self.app.settings["alg_dir"]
        prev_fmt = self.app.settings["alg_format"]
        new_dir = self.dir_var.get()
        new_fmt = self.fmt_var.get()
        target_path = os.path.join(new_dir, f"rubiks_algorithms.{new_fmt}")

        if (new_dir != prev_dir or new_fmt != prev_fmt) and os.path.exists(target_path):
            choice = messagebox.askyesnocancel(
                "Existing Library Found",
                f"A library file already exists at:\n{target_path}\n\n"
                "Yes = Load existing file from that location\n"
                "No = Overwrite it with your current algorithms\n"
                "Cancel = Keep previous location/format",
                parent=self,
            )
            if choice is None:
                self.dir_var.set(prev_dir)
                self.fmt_var.set(prev_fmt)
                return False
            self.app.settings["alg_dir"] = new_dir
            self.app.settings["alg_format"] = new_fmt
            self.app.save_settings()
            if choice:
                self.app._import_library_from_path(target_path, replace=True)
                self.app._rebuild_alg_menu()
                self.app._on_library_replaced()
            else:
                self.app.save_custom_library()
        else:
            self.app.settings["alg_dir"] = new_dir
            self.app.settings["alg_format"] = new_fmt
            self.app.save_settings()
            self.app.save_custom_library()

        self.file_note_var.set(f"Active file: {self.app.get_library_filepath()}")
        return True

    def _save_motion(self):
        self.app.settings["anim_mode"] = self.anim_mode_var.get()
        self.app.settings["mouse_sens"] = round(self.sens_var.get(), 2)
        self.app.save_settings()


# ==============================================================================
# Help Documentation & Centered About Windows
# ==============================================================================

class HelpDialog(tk.Toplevel):
    def __init__(self, parent, initial_tab=0, app=None):
        super().__init__(parent)
        self.title("Documentation & Help")
        self.transient(parent)
        sc = app.get_active_scheme() if app else None
        if sc:
            self.configure(bg=sc["bg"])

        nb = ttk.Notebook(self, padding=8)
        nb.pack(fill=tk.BOTH, expand=True)

        tabs = [
            ("Controls & Shortcuts", HELP_CONTROLS),
            ("Move Notation (2x2–7x7)", HELP_NOTATION),
            ("Outputs, Library & csTimer", HELP_OUTPUTS),
        ]
        for title, body in tabs:
            fr = ttk.Frame(nb, padding=8)
            nb.add(fr, text=title)
            txt = tk.Text(fr, wrap=tk.WORD, font=("Segoe UI", 11), relief=tk.FLAT, padx=8, pady=6)
            if sc:
                txt.configure(bg=sc["input_bg"], fg=sc["input_fg"])
            sb = ttk.Scrollbar(fr, orient=tk.VERTICAL, command=txt.yview)
            txt.configure(yscrollcommand=sb.set)
            txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            sb.pack(side=tk.RIGHT, fill=tk.Y)
            txt.insert("1.0", body.strip())
            txt.config(state=tk.DISABLED)

        nb.select(initial_tab)
        ttk.Button(self, text="Close", command=self.destroy).pack(pady=(0, 8))
        center_window_on_parent(self, parent, 700, 500)


class AboutDialog(tk.Toplevel):
    def __init__(self, parent, theme_dict):
        super().__init__(parent)
        self.title(f"About — Version {APP_VERSION}")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.configure(bg=theme_dict["bg"])

        box = ttk.Frame(self, padding=20)
        box.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            box,
            text=APP_NAME,
            font=("Segoe UI", 11, "bold"),
            wraplength=460,
            justify=tk.CENTER,
        ).pack(pady=(0, 4))

        ttk.Label(
            box,
            text=f"Version {APP_VERSION}",
            font=("Segoe UI", 10, "bold"),
            foreground=theme_dict["accent"],
        ).pack(pady=(0, 10))

        ttk.Separator(box, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 10))

        ttk.Label(box, text="Prompted by: GeeBee_29", font=("Segoe UI", 10)).pack(pady=1)
        ttk.Label(box, text=f"Coded by: Gemini / Claude (Version {APP_VERSION})", font=("Segoe UI", 10)).pack(pady=1)

        ttk.Separator(box, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        credits_text = (
            "• Basics: Standard Speedcubing, CFOP & Petrus Fundamentals\n"
            "• OLL (2-Look & Full 57): Speedsolving.com Wiki & Community\n"
            "• PLL (21 Cases — 5 Sets): AI Searched, J Perm, CubeHead, CubeSkills, Yiheng Wang\n"
            "• Solve Playback Format: csTimer (Shuang Chen)"
        )
        ttk.Label(
            box,
            text=credits_text,
            font=("Segoe UI", 9),
            justify=tk.LEFT,
            wraplength=460,
        ).pack(fill=tk.X, pady=(0, 10))

        ttk.Label(
            box,
            text=f"Python {platform.python_version()}  •  Tkinter {tk.TkVersion}",
            font=("Consolas", 9),
            justify=tk.CENTER,
        ).pack(pady=(0, 14))

        ttk.Button(box, text="OK", width=12, command=self.destroy).pack()
        center_window_on_parent(self, parent)


HELP_CONTROLS = """
ISOMETRIC MOUSE ROTATION (1-Axis Lock + Snap on Release)
Each left-click drag locks onto a single axis (X, Y, or Z), turns continuously while held, and smoothly finishes to the nearest 90° face when released:
• Drag Left / Right across the cube -> Rotates around Y-axis (horizontal spin).
• Drag Up / Down on the LEFT half -> Rotates around X-axis (tilt forward / back).
• Drag Up / Down on the RIGHT half -> Rotates around Z-axis (clockwise / counter-clockwise roll).

CUBE VIEW ANGLE (View -> Cube View Angle)
• Choose True Isometric (35.26°), Steep Isometric (45° — Default), High Isometric (60°), Top-Down Flat (90°), or Custom Angle... (0°–360° slider + entry box).

UPPER-RIGHT REFERENCE MINI-CUBE
• Shows the active Puzzle grid and selected 2. Reference FRONT / TOP faces in a static view.
• Updates only when Puzzle, 2. Reference Front/Top, or Cube View Angle changes.

WORKSPACE & KEYBOARD SHORTCUTS
• File -> Preferences -> Text Size (7–16pt) adjusts UI and Algorithm fonts live (11pt default).
• View -> Controls on Left Side moves the control panel to the left side of the window.
• Appearance menu switches between 10 built-in Light and Dark preset themes.
• Space: Play Forward / Pause (when not typing or focused on a button).
• Left / Right Arrows: Step Backward / Forward one move (when not typing).
• R: Reset cube back to Solved state (when not typing).
"""

HELP_NOTATION = """
2x2x2 TO 7x7x7 MOVE NOTATION
• Face Turns: R, L, U, D, F, B (clockwise 90° looking directly at that face).
• Modifiers: ' = counter-clockwise 90° | 2 = 180° double turn.
• Wide Turns (2 outer layers): Rw, Lw, Uw, Dw, Fw, Bw (or lowercase r, l, u, d, f, b).
• Big Cube Layered Turns (4x4–7x7):
  - Numbered inner slice: 2R, 3R (turns ONLY the 2nd or 3rd slice from the R face).
  - Numbered wide turns: 2Rw, 3Rw (turns the outer 2 or 3 layers together).
• Middle Slices (3x3, 5x5, 7x7): M (follows L), E (follows D), S (follows F).
• Whole-Cube Rotations: x (follows R), y (follows U), z (follows F).
"""

HELP_OUTPUTS = """
REFERENCE ORIENTATION & ALGORITHM OUTPUTS
• Default Starting Orientation: Green in Front (F), White on Top (U).
• Changing Front or Top in section 2. Reference updates the upper-right REF mini-cube, rotates the main cube, and updates 3. vs Start & 4. Algorithms & Outputs.
• Output transformations:
  1. Re-oriented (Selected F/T): Exact same physical turns from your chosen Front & Top.
  2. Swapped L/R (Selected F/T): Mirrors Left and Right sides in your chosen view.
  3. Swapped L/R (Original): Mirrors Left and Right sides in the starting orientation.
  4. Reverse Order: Reverses move order without inverting turns.
  5. True Undo / Inverse: Reverses order AND inverts every turn.

LIBRARY & PLAYBACK FILES
• Built-in Basics, OLL (with 2-Look OLL listed first), and PLL (5 sets) are locked references. Click 'Save Copy to Custom' to save variations.
• File -> Preferences sets your Saved Alg folder, library format (.json, .txt, .csv, .md), text size (7–16pt), and animation mode.
• File -> Load Playback File supports simple JSON/TXT/CSV/MD move files and csTimer JSON exports.
"""
# ==============================================================================
# Main Application Class
# ==============================================================================

PLAY_SOURCES = [
    ("Original Algorithm", "orig"),
    ("Re-oriented (Selected F/T)", "reoriented"),
    ("Swapped L/R (Selected F/T)", "mirror_sel"),
    ("Swapped L/R (Original)", "mirror_orig"),
    ("Reverse Order", "rev_order"),
    ("True Undo / Inverse", "undo"),
]

OUTPUT_META = [
    ("reoriented", "Re-oriented (Selected F/T):"),
    ("mirror_sel", "Swapped L/R (Selected F/T):"),
    ("mirror_orig", "Swapped L/R (Original):"),
    ("rev_order",  "Reverse Order (→ U' R' U R):"),
    ("undo",       "True Undo / Inverse (→ U R U' R'):"),
]


class RubiksCubeApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{APP_NAME} (v{APP_VERSION})")
        self.root.geometry("1340x880")
        self.root.minsize(1060, 720)

        self.settings = self._load_settings()

        self.custom_algs = []
        self.user_basics = []
        self._load_custom_library()

        self.active_alg_ref = ("locked", "Basics", "Sexy Move", "R U R' U'")
        self._updating_alg_widget = False

        self.puzzle_var = tk.StringVar(value=self.settings.get("puzzle", "3x3x3"))
        self.front_var = tk.StringVar(value="F")
        self.top_var = tk.StringVar(value="U")
        self.show_labels_var = tk.BooleanVar(value=True)
        self.show_letters_var = tk.BooleanVar(value=True)

        self.controls_on_left_var = tk.BooleanVar(value=self.settings.get("controls_on_left", False))

        self.view_angle_deg = float(self.settings.get("view_angle_deg", 45.0))
        self.view_angle_choice_var = tk.StringVar(value=self._angle_choice_tag(self.view_angle_deg))
        self.iso_base_mat = build_iso_base_matrix(self.view_angle_deg)
        self.iso_front_dir = mat_vec(self.iso_base_mat, (0.0, 0.0, 1.0))
        self.iso_top_dir = mat_vec(self.iso_base_mat, (0.0, 1.0, 0.0))

        self.light_scheme_menu_var = tk.StringVar(value=self.settings["light_scheme"])
        self.dark_scheme_menu_var = tk.StringVar(value=self.settings["dark_scheme"])

        self.show_playback_var = tk.BooleanVar(value=True)

        self.output_visible_vars = {
            k: tk.BooleanVar(value=self.settings["output_visible"].get(k, True))
            for k, _ in OUTPUT_META
        }
        self.output_collapsed = {k: False for k, _ in OUTPUT_META}

        self.alg_name_var = tk.StringVar()
        self.save_status_var = tk.StringVar()
        self.parse_warn_var = tk.StringVar()
        self.alg_menu_btn_var = tk.StringVar(value="Basics ▸ Sexy Move")

        self.view_facing_var = tk.StringVar()
        self.rot_seq_var = tk.StringVar()
        self.face_map_var = tk.StringVar()

        p_str = self.puzzle_var.get()
        if p_str not in PUZZLES:
            p_str = "3x3x3"
            self.puzzle_var.set(p_str)
        self.nxn_cube = NxNCubeState(int(p_str[0]))

        self.play_source_var = tk.StringVar(value=PLAY_SOURCES[0][0])
        self.speed_var = tk.DoubleVar(value=1.0)
        self.speed_label_var = tk.StringVar(value="1.0x")
        self.step_status_var = tk.StringVar(value="Step 0 / 0")
        self.play_tokens = []
        self.play_frame = ("F", "U")
        self.play_step = 0
        self.play_timestamps = []
        self.real_pace_var = tk.BooleanVar(value=False)
        self.is_playing = False
        self.play_dir = 1
        self.anim_state = None
        self.anim_after_id = None

        self.cube_orient_mat = self._flat_matrix_for("F", "U")
        self.rot_matrix = mat_mul(self.iso_base_mat, self.cube_orient_mat)
        self.cube_anim_state = None
        self.cube_anim_after_id = None

        self.drag_start = (0, 0)
        self.last_mouse = (0, 0)
        self.drag_axis = None
        self.drag_side = "left"
        self.drag_angle = 0.0

        self._mini_ref_key = None
        self._mini_ref_faces = ([], [])

        self.output_frames = {}
        self.output_headers = {}
        self.output_bodies = {}
        self.output_widgets = {}
        self._render_pending = False
        self._status_packed = False
        self._warn_packed = False

        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except Exception:
            pass

        self._build_menu_bar()
        self._build_ui()
        self._bind_shortcuts()

        self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")
        self._update_top_options()
        self._update_outputs()
        self._apply_text_fonts(save=False)
        self.apply_active_theme()

        self.root.after(45, self._render_cubes)

    # --------------------------------------------------------------------------
    # Settings, Preset Themes & Persistence
    # --------------------------------------------------------------------------

    def _default_settings(self):
        return {
            "alg_dir": APP_DIR,
            "alg_format": "json",
            "puzzle": "3x3x3",
            "controls_on_left": False,
            "text_size": 11,
            "view_angle_deg": 45.0,
            "anim_mode": "smooth",
            "mouse_sens": 1.0,
            "active_mode": "dark",
            "light_scheme": "Sky Daydream",
            "dark_scheme": "Classic Dark",
            "output_visible": {k: True for k, _ in OUTPUT_META},
        }

    def _load_settings(self):
        d = self._default_settings()
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                for k in d:
                    if k in loaded:
                        if isinstance(loaded[k], dict) and isinstance(d[k], dict):
                            d[k].update(loaded[k])
                        else:
                            d[k] = loaded[k]
                if "text_size" not in loaded and "text_size_step" in loaded:
                    d["text_size"] = 11 + int(loaded["text_size_step"]) * 2
                d["text_size"] = max(7, min(16, int(d.get("text_size", 11))))
                ang = float(d.get("view_angle_deg", 45.0))
                d["view_angle_deg"] = ang if 0.0 <= ang <= 360.0 else 45.0
            except Exception:
                pass
        return d

    def save_settings(self):
        self.settings["puzzle"] = self.puzzle_var.get()
        self.settings["controls_on_left"] = self.controls_on_left_var.get()
        self.settings["text_size"] = max(7, min(16, int(self.settings.get("text_size", 11))))
        self.settings["output_visible"] = {k: var.get() for k, var in self.output_visible_vars.items()}
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2)
        except Exception:
            pass

    def get_library_filepath(self):
        ext = self.settings.get("alg_format", "json")
        return os.path.join(self.settings.get("alg_dir", APP_DIR), f"rubiks_algorithms.{ext}")

    def _load_custom_library(self):
        path = self.get_library_filepath()
        if not os.path.exists(path):
            fallback = os.path.join(self.settings.get("alg_dir", APP_DIR), "rubiks_algorithms.json")
            if os.path.exists(fallback):
                path = fallback
            else:
                self.custom_algs = [{"name": "My Example Alg", "alg": "R U R' U'\nR' F R F'"}]
                self.user_basics = []
                return
        self._import_library_from_path(path, replace=True)

    def _import_library_from_path(self, path, replace=False):
        ext = os.path.splitext(path)[1].lower()
        items = []
        try:
            if ext == ".json":
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict) and "custom" in data:
                    if replace:
                        self.custom_algs = list(data.get("custom", []))
                        self.user_basics = list(data.get("user_basics", []))
                    else:
                        self.custom_algs.extend(data.get("custom", []))
                        self.user_basics.extend(data.get("user_basics", []))
                    return
                elif isinstance(data, list):
                    for d in data:
                        if "name" in d and "alg" in d:
                            items.append({"category": d.get("category", "Custom"), "name": d["name"], "alg": d["alg"]})
            elif ext == ".csv":
                with open(path, "r", encoding="utf-8", newline="") as f:
                    for row in csv.DictReader(f):
                        if row.get("Name"):
                            items.append({
                                "category": row.get("Category", "Custom"),
                                "name": row["Name"],
                                "alg": row.get("Algorithm", "").replace("\\n", "\n"),
                            })
            elif ext in (".txt", ".md"):
                with open(path, "r", encoding="utf-8") as f:
                    raw = f.read()
                blocks = [b.strip() for b in re.split(r"\n\s*---\s*\n", raw) if b.strip()]
                for b in blocks:
                    lines = b.splitlines()
                    title = lines[0].lstrip("#").strip()
                    cat = "Custom"
                    if title.startswith("[Basics]"):
                        cat = "Basics"
                        title = title.replace("[Basics]", "", 1).strip()
                    elif title.startswith("[Custom]"):
                        title = title.replace("[Custom]", "", 1).strip()
                    alg_body = "\n".join(lines[1:]).strip()
                    if title:
                        items.append({"category": cat, "name": title, "alg": alg_body})
        except Exception as exc:
            messagebox.showerror("Import Error", f"Could not read file:\n{exc}")
            return

        if replace:
            self.custom_algs = []
            self.user_basics = []
        for it in items:
            entry = {"name": it["name"], "alg": it["alg"]}
            (self.user_basics if it["category"] == "Basics" else self.custom_algs).append(entry)

    def _on_library_replaced(self):
        if self.active_alg_ref[0] in ("custom", "user_basic"):
            if self.custom_algs:
                self._select_alg_entry("custom", 0)
            elif self.user_basics:
                self._select_alg_entry("user_basic", 0)
            else:
                self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")

    def save_custom_library(self):
        self._export_library_to_path(self.get_library_filepath())

    def _export_library_to_path(self, path):
        ext = os.path.splitext(path)[1].lower()
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        try:
            if ext == ".json":
                with open(path, "w", encoding="utf-8") as f:
                    json.dump({"custom": self.custom_algs, "user_basics": self.user_basics}, f, indent=2)
            elif ext == ".csv":
                with open(path, "w", encoding="utf-8", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["Category", "Name", "Algorithm"])
                    for item in self.custom_algs:
                        w.writerow(["Custom", item["name"], item["alg"].replace("\n", "\\n")])
                    for item in self.user_basics:
                        w.writerow(["Basics", item["name"], item["alg"].replace("\n", "\\n")])
            elif ext in (".txt", ".md"):
                chunks = []
                prefix = "## " if ext == ".md" else "# "
                for item in self.custom_algs:
                    chunks.append(f"{prefix}[Custom] {item['name']}\n{item['alg']}")
                for item in self.user_basics:
                    chunks.append(f"{prefix}[Basics] {item['name']}\n{item['alg']}")
                with open(path, "w", encoding="utf-8") as f:
                    f.write("\n---\n".join(chunks) + ("\n" if chunks else ""))
        except Exception as exc:
            messagebox.showerror("Save Error", f"Could not save algorithms to {path}:\n{exc}")

    # --- Preset Themes & Locked 7-16pt Text Size ---
    def all_scheme_names(self):
        return list(BUILTIN_SCHEMES.keys())

    def get_scheme(self, name):
        return BUILTIN_SCHEMES.get(name, BUILTIN_SCHEMES["Classic Dark"])

    def current_scheme_name(self):
        mode = self.settings.get("active_mode", "dark")
        return self.settings["dark_scheme"] if mode == "dark" else self.settings["light_scheme"]

    def get_active_scheme(self):
        return self.get_scheme(self.current_scheme_name())

    def toggle_light_dark(self):
        cur = self.settings.get("active_mode", "dark")
        self.settings["active_mode"] = "light" if cur == "dark" else "dark"
        self.save_settings()
        self.apply_active_theme()

    def emergency_safe_theme(self):
        self.settings["light_scheme"] = "Classic Light"
        self.settings["dark_scheme"] = "Classic Dark"
        self.settings["active_mode"] = "dark"
        self.light_scheme_menu_var.set("Classic Light")
        self.dark_scheme_menu_var.set("Classic Dark")
        self.save_settings()
        self.apply_active_theme()

    def set_text_size(self, sz):
        self.settings["text_size"] = max(7, min(16, int(sz)))
        self._apply_text_fonts(save=True)

    def _apply_text_fonts(self, save=True):
        base_sz = max(7, min(16, int(self.settings.get("text_size", 11))))

        ui_fnt = ("Segoe UI", base_sz)
        ui_hdr_fnt = ("Segoe UI", base_sz, "bold")
        ui_sm_bold = ("Segoe UI", max(7, base_sz - 1), "bold")
        mono_fnt = ("Consolas", base_sz)
        mono_lg_fnt = ("Consolas", base_sz + 1, "bold")

        self.style.configure(".", font=ui_fnt)
        self.style.configure("TLabel", font=ui_fnt)
        self.style.configure("TButton", font=ui_fnt)
        self.style.configure("TCheckbutton", font=ui_fnt)
        self.style.configure("TRadiobutton", font=ui_fnt)
        self.style.configure("TMenubutton", font=ui_fnt)
        self.style.configure("TLabelframe.Label", font=ui_hdr_fnt)

        if hasattr(self, "alg_text_widget"):
            self.alg_text_widget.configure(font=mono_fnt)
        if hasattr(self, "token_text"):
            self.token_text.configure(font=mono_lg_fnt)
        for tw in self.output_widgets.values():
            tw.configure(font=mono_fnt)
        for hdr_lbl in self.output_headers.values():
            hdr_lbl.configure(font=ui_sm_bold)
        if hasattr(self, "name_entry"):
            self.name_entry.configure(font=ui_fnt)

        if hasattr(self, "side_panel_outer"):
            w = max(300, min(520, 360 + (base_sz - 11) * 22))
            self.side_panel_outer.configure(width=w)

        if save:
            self.save_settings()

    def apply_active_theme(self):
        self.apply_scheme_dict(self.get_active_scheme())

    def apply_scheme_dict(self, sc):
        st = self.style
        try:
            st.theme_use("clam")
        except Exception:
            pass

        bg = sc["bg"]
        panel = sc["panel"]
        fg = sc["fg"]
        in_bg = sc["input_bg"]
        in_fg = sc["input_fg"]
        border = sc["border"]
        accent = sc["accent"]
        is_dark = sc.get("mode", "dark") == "dark"

        self.active_theme = sc
        self.root.configure(bg=bg)
        set_windows_titlebar_dark(self.root, is_dark)

        st.configure(".", background=bg, foreground=fg, bordercolor=border, troughcolor=panel, focuscolor=accent)
        st.configure("TFrame", background=bg)
        st.configure("TPanel.TFrame", background=panel)
        st.configure("TLabel", background=bg, foreground=fg)
        st.configure("TLabelframe", background=panel, foreground=fg, bordercolor=border, relief="solid", borderwidth=1)
        st.configure("TLabelframe.Label", background=panel, foreground=accent)
        st.configure("TButton", background=panel, foreground=fg, bordercolor=border, padding=(6, 3))
        st.map("TButton", background=[("active", accent), ("pressed", accent)], foreground=[("active", "#FFFFFF")])
        st.configure("TMenubutton", background=in_bg, foreground=in_fg, bordercolor=border, padding=(6, 4))
        st.map("TMenubutton", background=[("active", panel)])
        st.configure("TEntry", fieldbackground=in_bg, foreground=in_fg, insertcolor=in_fg, bordercolor=border)
        st.configure("TCombobox", fieldbackground=in_bg, foreground=in_fg, background=panel, bordercolor=border, arrowcolor=fg)
        st.map("TCombobox", fieldbackground=[("readonly", in_bg)], foreground=[("readonly", in_fg)])
        st.configure("TCheckbutton", background=panel, foreground=fg)
        st.map("TCheckbutton", background=[("active", panel)])
        st.configure("TRadiobutton", background=panel, foreground=fg)
        st.configure("TScale", background=panel, troughcolor=bg)
        st.configure("TNotebook", background=bg, bordercolor=border)
        st.configure("TNotebook.Tab", background=panel, foreground=fg, padding=(10, 4))
        st.map("TNotebook.Tab", background=[("selected", accent)], foreground=[("selected", "#FFFFFF")])
        st.configure("Treeview", background=in_bg, fieldbackground=in_bg, foreground=in_fg, bordercolor=border)
        st.configure("Treeview.Heading", background=panel, foreground=fg)

        if hasattr(self, "viewport_frame"):
            self.viewport_frame.configure(bg=border)
            self.main_canvas.configure(bg=panel if not is_dark else "#151722")
        if hasattr(self, "right_canvas"):
            self.right_canvas.configure(bg=bg)

        text_widgets = []
        if hasattr(self, "alg_text_widget"):
            text_widgets.append(self.alg_text_widget)
        if hasattr(self, "token_text"):
            text_widgets.append(self.token_text)
        text_widgets.extend(self.output_widgets.values())

        for tw in text_widgets:
            tw.configure(
                bg=in_bg, fg=in_fg, insertbackground=in_fg,
                highlightbackground=border, highlightcolor=accent,
                selectbackground=accent, selectforeground="#FFFFFF",
            )

        if hasattr(self, "token_text"):
            done_fg = "#15803D" if not is_dark else "#4ADE80"
            self.token_text.tag_configure("done", foreground=done_fg)
            self.token_text.tag_configure("current", background=accent, foreground="#FFFFFF")
            self.token_text.tag_configure("todo", foreground=in_fg)

        if hasattr(self, "themed_labels"):
            for lbl in self.themed_labels:
                lbl.configure(background=panel, foreground=fg)
        if hasattr(self, "themed_panel_frames"):
            for fr in self.themed_panel_frames:
                fr.configure(style="TPanel.TFrame")
        if hasattr(self, "output_headers"):
            for hdr_lbl in self.output_headers.values():
                hdr_lbl.configure(background=panel, foreground=fg)

        self._apply_text_fonts(save=False)
        if hasattr(self, "main_canvas"):
            self._schedule_render()

    # --------------------------------------------------------------------------
    # Menu Bar (File, Puzzle, View, Orientation, Appearance, Help)
    # --------------------------------------------------------------------------

    def _build_menu_bar(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # FILE
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Preferences...", command=self._open_preferences)
        file_menu.add_separator()
        file_menu.add_command(label="Load Playback File (csTimer / Alg)...", command=self._load_playback_file)
        file_menu.add_separator()
        file_menu.add_command(label="Import Algorithms...", command=self._import_algs_dialog)
        file_menu.add_command(label="Export Algorithms...", command=self._export_algs_dialog)
        file_menu.add_command(label="Set Algorithms to Default", command=self._reset_custom_library)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)

        # PUZZLE
        puzzle_menu = tk.Menu(menubar, tearoff=0)
        for p in PUZZLES:
            puzzle_menu.add_radiobutton(label=p, variable=self.puzzle_var, value=p, command=self._on_puzzle_changed)
        puzzle_menu.add_separator()
        puzzle_menu.add_command(label="Reset Cube to Solved (R)", command=self._reset_cube_playback)
        puzzle_menu.add_command(label="Apply Inverse Setup (Play Solves Cube)", command=self._apply_inverse_setup)
        puzzle_menu.add_command(label="Generate Random Scramble", command=self._generate_random_scramble)
        menubar.add_cascade(label="Puzzle", menu=puzzle_menu)

        # VIEW
        view_menu = tk.Menu(menubar, tearoff=0)
        outputs_sub = tk.Menu(view_menu, tearoff=0)
        for key, label in OUTPUT_META:
            outputs_sub.add_checkbutton(
                label=label.rstrip(":"),
                variable=self.output_visible_vars[key],
                command=self._refresh_output_visibility,
            )
        outputs_sub.add_separator()
        outputs_sub.add_command(label="Show All Outputs", command=self._show_all_outputs)
        view_menu.add_cascade(label="Show Outputs", menu=outputs_sub)

        angle_sub = tk.Menu(view_menu, tearoff=0)
        for deg, lbl in CUBE_VIEW_PRESETS:
            angle_sub.add_radiobutton(
                label=lbl,
                variable=self.view_angle_choice_var,
                value=f"{deg:.2f}",
                command=lambda d=deg: self.set_view_angle(d, save=True),
            )
        angle_sub.add_separator()
        angle_sub.add_radiobutton(
            label="Custom Angle...",
            variable=self.view_angle_choice_var,
            value="custom",
            command=self._open_custom_angle_dialog,
        )
        view_menu.add_cascade(label="Cube View Angle", menu=angle_sub)

        view_menu.add_checkbutton(
            label="Controls on Left Side",
            variable=self.controls_on_left_var,
            command=self._apply_workspace_side,
        )

        view_menu.add_separator()
        view_menu.add_command(label="Reset View", command=self._reset_view_only)
        view_menu.add_separator()
        view_menu.add_checkbutton(label="FRONT / TOP Labels", variable=self.show_labels_var, command=self._schedule_render)
        view_menu.add_checkbutton(label="Center Letters", variable=self.show_letters_var, command=self._schedule_render)
        view_menu.add_checkbutton(label="Show Playback Controls", variable=self.show_playback_var, command=self._toggle_playback_panel)
        menubar.add_cascade(label="View", menu=view_menu)

        # ORIENTATION
        orient_menu = tk.Menu(menubar, tearoff=0)
        orient_menu.add_command(label="Default (Green Front / White Top)", command=lambda: self._set_front_top("F", "U"))
        orient_menu.add_command(label="CFOP Last Layer (Green Front / Yellow Top)", command=lambda: self._set_front_top("F", "D"))
        orient_menu.add_command(label="Set Selected from View", command=self._set_selected_from_view)
        orient_menu.add_separator()
        orient_menu.add_command(label="Auto-Format Alg into 4-Move Lines", command=self._auto_format_4_moves)
        menubar.add_cascade(label="Orientation", menu=orient_menu)

        # APPEARANCE (Presets Only)
        self.appearance_menu = tk.Menu(menubar, tearoff=0)
        self.light_sub = tk.Menu(self.appearance_menu, tearoff=0)
        self.dark_sub = tk.Menu(self.appearance_menu, tearoff=0)
        self._rebuild_scheme_submenus()
        self.appearance_menu.add_cascade(label="Light Mode Scheme", menu=self.light_sub)
        self.appearance_menu.add_cascade(label="Dark Mode Scheme", menu=self.dark_sub)
        self.appearance_menu.add_separator()
        self.appearance_menu.add_command(label="Switch Light / Dark Mode", command=self.toggle_light_dark)
        self.appearance_menu.add_command(label="Reset Safe Defaults", command=self.emergency_safe_theme)
        menubar.add_cascade(label="Appearance", menu=self.appearance_menu)

        # HELP
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Controls & Shortcuts", command=lambda: HelpDialog(self.root, 0, self))
        help_menu.add_command(label="Move Notation (2x2–7x7)", command=lambda: HelpDialog(self.root, 1, self))
        help_menu.add_command(label="Outputs, Library & csTimer", command=lambda: HelpDialog(self.root, 2, self))
        help_menu.add_separator()
        help_menu.add_command(label="About...", command=lambda: AboutDialog(self.root, self.get_active_scheme()))
        menubar.add_cascade(label="Help", menu=help_menu)

    def _rebuild_scheme_submenus(self):
        self.light_sub.delete(0, tk.END)
        self.dark_sub.delete(0, tk.END)
        for name in self.all_scheme_names():
            self.light_sub.add_radiobutton(
                label=name, variable=self.light_scheme_menu_var, value=name,
                command=lambda n=name: self._set_mode_scheme("light", n),
            )
            self.dark_sub.add_radiobutton(
                label=name, variable=self.dark_scheme_menu_var, value=name,
                command=lambda n=name: self._set_mode_scheme("dark", n),
            )

    def _set_mode_scheme(self, mode, name):
        self.settings[f"{mode}_scheme"] = name
        self.settings["active_mode"] = mode
        self.save_settings()
        self.apply_active_theme()

    # --------------------------------------------------------------------------
    # Main UI Layout
    # --------------------------------------------------------------------------

    def _build_ui(self):
        self.themed_labels = []
        self.themed_panel_frames = []

        self.main_container = ttk.Frame(self.root, padding=8)
        self.main_container.pack(fill=tk.BOTH, expand=True)

        # VIEWPORT + PLAYBACK PANE
        self.viewport_pane = ttk.Frame(self.main_container)

        self.viewport_frame = tk.Frame(self.viewport_pane, bd=1, relief=tk.SOLID)
        self.viewport_frame.pack(fill=tk.BOTH, expand=True)

        self.main_canvas = tk.Canvas(self.viewport_frame, highlightthickness=0)
        self.main_canvas.pack(fill=tk.BOTH, expand=True)
        self.main_canvas.bind("<Configure>", lambda _e: self._schedule_render())
        self.main_canvas.bind("<ButtonPress-1>", self._on_left_press)
        self.main_canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.main_canvas.bind("<ButtonRelease-1>", self._on_mouse_release)

        ttk.Label(
            self.viewport_pane,
            text="Mouse (1 axis, snaps to nearest face on release): Left/Right = Y Spin  |  Left-Half Up/Down = X Tilt  |  Right-Half Up/Down = Z Roll",
            font=("TkDefaultFont", 9),
        ).pack(anchor="w", pady=(4, 5))

        # Playback Box
        self.play_box = ttk.LabelFrame(self.viewport_pane, text="Algorithm Playback & Step Controls", padding=7)
        self.play_box.pack(fill=tk.X)

        src_row = ttk.Frame(self.play_box)
        src_row.pack(fill=tk.X, pady=(0, 4))
        self.themed_panel_frames.append(src_row)
        l_src = ttk.Label(src_row, text="Play Source:")
        l_src.pack(side=tk.LEFT)
        self.themed_labels.append(l_src)

        self.play_source_combo = ttk.Combobox(
            src_row, textvariable=self.play_source_var,
            values=[lbl for lbl, _ in PLAY_SOURCES], state="readonly", width=25,
        )
        self.play_source_combo.pack(side=tk.LEFT, padx=(6, 6))
        self.play_source_combo.bind("<<ComboboxSelected>>", self._on_play_source_changed)

        ttk.Button(src_row, text="Load Playback File...", command=self._load_playback_file).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Checkbutton(src_row, text="Real Pace", variable=self.real_pace_var).pack(side=tk.LEFT)

        l_st = ttk.Label(src_row, textvariable=self.step_status_var, font=("Consolas", 11, "bold"))
        l_st.pack(side=tk.RIGHT)
        self.themed_labels.append(l_st)

        self.token_text = tk.Text(
            self.play_box, height=2, wrap=tk.WORD, font=("Consolas", 12, "bold"),
            relief=tk.SOLID, bd=1, padx=6, pady=4, cursor="arrow",
        )
        self.token_text.pack(fill=tk.X, pady=(0, 6))
        self.token_text.config(state=tk.DISABLED)

        ctrl_row = ttk.Frame(self.play_box)
        ctrl_row.pack(fill=tk.X)
        self.themed_panel_frames.append(ctrl_row)
        ttk.Button(ctrl_row, text="|< Reset", width=8, command=self._reset_cube_playback).pack(side=tk.LEFT, padx=(0, 2))
        ttk.Button(ctrl_row, text="< Step", width=7, command=self._step_backward).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="◀ Play Back", width=11, command=self._play_backward).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="⏸ Pause", width=8, command=self._pause_playback).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="Play Fwd ▶", width=11, command=self._play_forward).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="Step >", width=7, command=self._step_forward).pack(side=tk.LEFT, padx=(2, 8))

        l_sp = ttk.Label(ctrl_row, text="Speed:")
        l_sp.pack(side=tk.LEFT)
        self.themed_labels.append(l_sp)
        ttk.Scale(
            ctrl_row, from_=0.2, to=4.0, variable=self.speed_var, orient=tk.HORIZONTAL, length=85,
            command=lambda _v: self.speed_label_var.set(f"{self.speed_var.get():.1f}x"),
        ).pack(side=tk.LEFT, padx=(4, 4))
        l_spl = ttk.Label(ctrl_row, textvariable=self.speed_label_var, width=5, font=("Consolas", 10))
        l_spl.pack(side=tk.LEFT)
        self.themed_labels.append(l_spl)

        # CONTROLS / ALGORITHMS SIDE PANE
        self.side_panel_outer = ttk.Frame(self.main_container, width=360)
        self.side_panel_outer.pack_propagate(False)

        self.right_canvas = tk.Canvas(self.side_panel_outer, highlightthickness=0, bd=0)
        right_scroll = ttk.Scrollbar(self.side_panel_outer, orient=tk.VERTICAL, command=self.right_canvas.yview)
        self.right_inner = ttk.Frame(self.right_canvas)
        right = self.right_inner

        right.bind("<Configure>", lambda _e: self.right_canvas.configure(scrollregion=self.right_canvas.bbox("all")))
        right_win = self.right_canvas.create_window((0, 0), window=right, anchor="nw")
        self.right_canvas.bind("<Configure>", lambda e: self.right_canvas.itemconfig(right_win, width=e.width))
        self.right_canvas.configure(yscrollcommand=right_scroll.set)

        self.right_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        right_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # 1. Puzzle
        puz_box = ttk.LabelFrame(right, text="1. Puzzle", padding=6)
        puz_box.pack(fill=tk.X, pady=(0, 6), padx=(0, 3))

        puz_row = ttk.Frame(puz_box)
        puz_row.pack(fill=tk.X, pady=(0, 4))
        self.themed_panel_frames.append(puz_row)
        l_puz = ttk.Label(puz_row, text="Puzzle:")
        l_puz.pack(side=tk.LEFT)
        self.themed_labels.append(l_puz)
        self.puzzle_combo = ttk.Combobox(puz_row, textvariable=self.puzzle_var, values=PUZZLES, state="readonly", width=11)
        self.puzzle_combo.pack(side=tk.LEFT, padx=(6, 8))
        self.puzzle_combo.bind("<<ComboboxSelected>>", lambda _e: self._on_puzzle_changed())
        ttk.Button(puz_row, text="Reset View", command=self._reset_view_only).pack(side=tk.RIGHT)

        chk_row = ttk.Frame(puz_box)
        chk_row.pack(fill=tk.X)
        self.themed_panel_frames.append(chk_row)
        ttk.Checkbutton(chk_row, text="FRONT / TOP Labels", variable=self.show_labels_var, command=self._schedule_render).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Checkbutton(chk_row, text="Center Letters", variable=self.show_letters_var, command=self._schedule_render).pack(side=tk.LEFT)

        # 2. Reference (Front & Top dropdowns -> orientates mini-cube & main cube)
        ref_box = ttk.LabelFrame(right, text="2. Reference", padding=6)
        ref_box.pack(fill=tk.X, pady=(0, 6), padx=(0, 3))

        face_choices = [f"{k} — {FACE_DEFS[k]['name']}" for k in FACE_ORDER]
        l_f = ttk.Label(ref_box, text="Front:")
        l_f.grid(row=0, column=0, sticky="w")
        self.themed_labels.append(l_f)
        self.front_combo = ttk.Combobox(ref_box, values=face_choices, state="readonly", width=18)
        self.front_combo.current(0)
        self.front_combo.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self.front_combo.bind("<<ComboboxSelected>>", self._on_front_selected)

        l_t = ttk.Label(ref_box, text="Top:")
        l_t.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.themed_labels.append(l_t)
        self.top_combo = ttk.Combobox(ref_box, state="readonly", width=18)
        self.top_combo.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(4, 0))
        self.top_combo.bind("<<ComboboxSelected>>", self._on_top_selected)
        ref_box.columnconfigure(1, weight=1)

        # 3. vs Start (Rotation, Mapping, Current View Facing + Set Selected from View)
        rel_box = ttk.LabelFrame(right, text="3. vs Start (F=Green, U=White)", padding=6)
        rel_box.pack(fill=tk.X, pady=(0, 6), padx=(0, 3))

        lr1 = ttk.Label(rel_box, text="Rotation:")
        lr1.grid(row=0, column=0, sticky="w")
        lr2 = ttk.Label(rel_box, textvariable=self.rot_seq_var)
        lr2.grid(row=0, column=1, sticky="w", padx=(6, 0))
        lr3 = ttk.Label(rel_box, text="Mapping:")
        lr3.grid(row=1, column=0, sticky="w", pady=(3, 0))
        lr4 = ttk.Label(rel_box, textvariable=self.face_map_var, wraplength=250)
        lr4.grid(row=1, column=1, sticky="w", padx=(6, 0), pady=(3, 0))

        l_cvf = ttk.Label(rel_box, text="Current View:")
        l_cvf.grid(row=2, column=0, sticky="w", pady=(6, 0))
        l_vfv = ttk.Label(rel_box, textvariable=self.view_facing_var, wraplength=250)
        l_vfv.grid(row=2, column=1, sticky="w", padx=(6, 0), pady=(6, 0))
        self.themed_labels.extend([lr1, lr2, lr3, lr4, l_cvf, l_vfv])

        ttk.Button(rel_box, text="Set Selected from View", command=self._set_selected_from_view).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(6, 0),
        )
        rel_box.columnconfigure(1, weight=1)

        # 4. Algorithm Library & Outputs
        self.alg_box = ttk.LabelFrame(right, text="4. Algorithms & Outputs", padding=6)
        self.alg_box.pack(fill=tk.BOTH, expand=True, padx=(0, 3))

        self.alg_menubtn = ttk.Menubutton(self.alg_box, textvariable=self.alg_menu_btn_var)
        self.alg_menubtn.pack(fill=tk.X, pady=(0, 4))
        self.alg_menu = tk.Menu(self.alg_menubtn, tearoff=0)
        self.alg_menubtn["menu"] = self.alg_menu
        self._rebuild_alg_menu()

        btn_lib_row = ttk.Frame(self.alg_box)
        btn_lib_row.pack(fill=tk.X, pady=(0, 4))
        self.themed_panel_frames.append(btn_lib_row)
        self.save_btn = ttk.Button(btn_lib_row, text="Save Copy to Custom", command=self._on_save_or_update_alg)
        self.save_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))
        self.del_btn = ttk.Button(btn_lib_row, text="Delete", width=8, command=self._on_delete_alg)
        self.del_btn.pack(side=tk.RIGHT, padx=(2, 0))

        name_row = ttk.Frame(self.alg_box)
        name_row.pack(fill=tk.X, pady=(0, 4))
        self.themed_panel_frames.append(name_row)
        ln = ttk.Label(name_row, text="Name:")
        ln.pack(side=tk.LEFT)
        self.themed_labels.append(ln)
        self.name_entry = ttk.Entry(name_row, textvariable=self.alg_name_var)
        self.name_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

        la = ttk.Label(self.alg_box, text="Algorithm (auto-expands):")
        la.pack(anchor="w")
        self.themed_labels.append(la)

        self.alg_text_widget = tk.Text(
            self.alg_box, height=4, wrap=tk.WORD,
            relief=tk.SOLID, bd=1, padx=4, pady=3,
        )
        self.alg_text_widget.pack(fill=tk.X, pady=(2, 0))
        self.alg_text_widget.bind("<<Modified>>", self._on_alg_widget_modified)
        self.alg_name_var.trace_add("write", lambda *_: self._check_dirty_state())

        self.status_lbl = ttk.Label(self.alg_box, textvariable=self.save_status_var, wraplength=310)
        self.warn_lbl = ttk.Label(self.alg_box, textvariable=self.parse_warn_var, foreground="#DC2626", wraplength=310)
        self.themed_labels.append(self.status_lbl)

        self.outputs_container = ttk.Frame(self.alg_box)
        self.outputs_container.pack(fill=tk.X, pady=(2, 0))
        self.themed_panel_frames.append(self.outputs_container)

        for key, label in OUTPUT_META:
            self._build_collapsible_output(self.outputs_container, key, label)

        self._bind_side_panel_wheel(self.right_inner)
        self._refresh_output_visibility()
        self._apply_workspace_side()

    def _bind_side_panel_wheel(self, root_widget):
        def _scroll_side(event):
            if event.widget is self.alg_text_widget:
                return
            self.right_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"

        def _walk(w):
            if w is not self.alg_text_widget and not isinstance(w, tk.Text):
                w.bind("<MouseWheel>", _scroll_side, add="+")
            for child in w.winfo_children():
                _walk(child)

        _walk(root_widget)
        self.right_canvas.bind("<MouseWheel>", _scroll_side, add="+")

    def _apply_workspace_side(self):
        self.viewport_pane.pack_forget()
        self.side_panel_outer.pack_forget()
        if self.controls_on_left_var.get():
            self.side_panel_outer.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
            self.viewport_pane.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        else:
            self.viewport_pane.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))
            self.side_panel_outer.pack(side=tk.RIGHT, fill=tk.Y)
        self.save_settings()
        self.root.after(20, self._schedule_render)

    def _build_collapsible_output(self, parent, key, label):
        fr = ttk.Frame(parent)
        self.themed_panel_frames.append(fr)

        hdr = ttk.Frame(fr)
        hdr.pack(fill=tk.X, pady=(4, 1))
        self.themed_panel_frames.append(hdr)

        lbl = ttk.Label(hdr, text=f"▾ {label}", cursor="hand2")
        lbl.pack(side=tk.LEFT)
        lbl.bind("<Button-1>", lambda _e, k=key: self._toggle_output_collapse(k))
        self.output_headers[key] = lbl

        ttk.Button(hdr, text="Copy", width=5, command=lambda k=key: self._copy_output(k)).pack(side=tk.RIGHT)

        txt = tk.Text(
            fr, height=2, wrap=tk.WORD,
            relief=tk.SOLID, bd=1, padx=4, pady=2, state=tk.DISABLED,
        )
        txt.pack(fill=tk.X)

        self.output_frames[key] = fr
        self.output_bodies[key] = txt
        self.output_widgets[key] = txt

    def _toggle_output_collapse(self, key):
        self.output_collapsed[key] = not self.output_collapsed[key]
        base_lbl = dict(OUTPUT_META)[key]
        if self.output_collapsed[key]:
            self.output_bodies[key].pack_forget()
            self.output_headers[key].config(text=f"▸ {base_lbl}")
        else:
            self.output_bodies[key].pack(fill=tk.X)
            self.output_headers[key].config(text=f"▾ {base_lbl}")

    def _refresh_output_visibility(self):
        for key, _ in OUTPUT_META:
            fr = self.output_frames[key]
            if self.output_visible_vars[key].get():
                fr.pack(fill=tk.X)
            else:
                fr.pack_forget()
        self.save_settings()

    def _show_all_outputs(self):
        for var in self.output_visible_vars.values():
            var.set(True)
        self._refresh_output_visibility()

    def _toggle_playback_panel(self):
        if self.show_playback_var.get():
            self.play_box.pack(fill=tk.X)
        else:
            self.play_box.pack_forget()

    def _update_dynamic_status_labels(self):
        want_status = bool(self.save_status_var.get().strip())
        if want_status != self._status_packed:
            if want_status:
                self.status_lbl.pack(anchor="w", before=self.outputs_container, pady=(2, 0))
            else:
                self.status_lbl.pack_forget()
            self._status_packed = want_status

        want_warn = bool(self.parse_warn_var.get().strip())
        if want_warn != self._warn_packed:
            if want_warn:
                self.warn_lbl.pack(anchor="w", before=self.outputs_container, pady=(1, 0))
            else:
                self.warn_lbl.pack_forget()
            self._warn_packed = want_warn

    def _bind_shortcuts(self):
        self.root.bind("<space>", self._shortcut_play_pause)
        self.root.bind("<Left>", self._shortcut_step_back)
        self.root.bind("<Right>", self._shortcut_step_fwd)
        self.root.bind("<r>", self._shortcut_reset)
        self.root.bind("<R>", self._shortcut_reset)

    def _safe_focus(self):
        try:
            return self.root.focus_get()
        except KeyError:
            return None

    def _focus_in_text_input(self):
        return isinstance(self._safe_focus(), (tk.Entry, ttk.Entry, tk.Text, ttk.Combobox))

    def _focus_in_interactive_control(self):
        return isinstance(
            self._safe_focus(),
            (
                tk.Entry, ttk.Entry, tk.Text, ttk.Combobox,
                tk.Button, ttk.Button, tk.Checkbutton, ttk.Checkbutton,
                tk.Radiobutton, ttk.Radiobutton,
            ),
        )

    def _shortcut_play_pause(self, _e):
        if not self._focus_in_interactive_control():
            self._pause_playback() if self.is_playing else self._play_forward()

    def _shortcut_step_back(self, _e):
        if not self._focus_in_text_input():
            self._step_backward()

    def _shortcut_step_fwd(self, _e):
        if not self._focus_in_text_input():
            self._step_forward()

    def _shortcut_reset(self, _e):
        if not self._focus_in_text_input():
            self._reset_cube_playback()

    # --------------------------------------------------------------------------
    # Cascading Algorithm Submenu & Library CRUD
    # --------------------------------------------------------------------------

    def _rebuild_alg_menu(self):
        self.alg_menu.delete(0, tk.END)

        custom_sub = tk.Menu(self.alg_menu, tearoff=0)
        custom_sub.add_command(label="+ Add Custom Algorithm...", command=lambda: self._start_add_mode("Custom"))
        if self.custom_algs:
            custom_sub.add_separator()
            for idx, item in enumerate(self.custom_algs):
                custom_sub.add_command(label=item["name"], command=lambda i=idx: self._select_alg_entry("custom", i))
        self.alg_menu.add_cascade(label="Custom", menu=custom_sub)

        basics_sub = tk.Menu(self.alg_menu, tearoff=0)
        basics_sub.add_command(label="+ Add Basic Algorithm...", command=lambda: self._start_add_mode("Basics"))
        basics_sub.add_separator()
        for item in BUILTIN_BASICS:
            basics_sub.add_command(
                label=f"{item['name']}  [locked]",
                command=lambda it=item: self._select_alg_entry("locked", "Basics", it["name"], it["alg"]),
            )
        if self.user_basics:
            basics_sub.add_separator()
            for idx, item in enumerate(self.user_basics):
                basics_sub.add_command(label=item["name"], command=lambda i=idx: self._select_alg_entry("user_basic", i))
        self.alg_menu.add_cascade(label="Basics", menu=basics_sub)

        oll_sub = tk.Menu(self.alg_menu, tearoff=0)
        twolook_sub = tk.Menu(oll_sub, tearoff=0)
        for item in TWOLOOK_OLL:
            twolook_sub.add_command(
                label=item["name"],
                command=lambda it=item: self._select_alg_entry("locked", "OLL", it["name"], it["alg"]),
            )
        oll_sub.add_cascade(label="2-Look OLL (First 10 Cases)", menu=twolook_sub)
        oll_sub.add_separator()
        for grp_name, cases in OLL_GROUPS:
            grp_sub = tk.Menu(oll_sub, tearoff=0)
            for cname, calg in cases:
                grp_sub.add_command(label=cname, command=lambda n=cname, a=calg: self._select_alg_entry("locked", "OLL", n, a))
            oll_sub.add_cascade(label=grp_name, menu=grp_sub)
        self.alg_menu.add_cascade(label="OLL (57)", menu=oll_sub)

        pll_sub = tk.Menu(self.alg_menu, tearoff=0)
        for set_name, alg_list in PLL_SETS.items():
            cubist_sub = tk.Menu(pll_sub, tearoff=0)
            for idx, (pname, palg) in enumerate(alg_list):
                if idx == 6:
                    cubist_sub.add_separator()
                cubist_sub.add_command(
                    label=pname,
                    command=lambda s=set_name, n=pname, a=palg: self._select_alg_entry("locked", f"PLL ({s})", n, a),
                )
            pll_sub.add_cascade(label=set_name, menu=cubist_sub)
        self.alg_menu.add_cascade(label="PLL (21)", menu=pll_sub)

    def _start_add_mode(self, target_cat):
        self.play_timestamps = []
        self.active_alg_ref = ("add", target_cat)
        self.alg_menu_btn_var.set(f"{target_cat} ▸ + New Algorithm")
        self.alg_name_var.set("")
        self._set_alg_input_text("")
        self.save_btn.config(text=f"Add to {target_cat}")
        self.del_btn.config(state=tk.DISABLED)
        self.save_status_var.set(f"Enter Name & Algorithm, then click 'Add to {target_cat}'.")
        self._update_dynamic_status_labels()
        self._update_outputs()
        self.name_entry.focus_set()

    def _select_alg_entry(self, kind, *args):
        self.play_timestamps = []
        if kind == "custom":
            idx = args[0]
            item = self.custom_algs[idx]
            self.active_alg_ref = ("custom", idx)
            self.alg_menu_btn_var.set(f"Custom ▸ {item['name']}")
            self.alg_name_var.set(item["name"])
            self._set_alg_input_text(item["alg"])
            self.save_btn.config(text="Update Alg")
            self.del_btn.config(state=tk.NORMAL)
            self.save_status_var.set("")
        elif kind == "user_basic":
            idx = args[0]
            item = self.user_basics[idx]
            self.active_alg_ref = ("user_basic", idx)
            self.alg_menu_btn_var.set(f"Basics ▸ {item['name']}")
            self.alg_name_var.set(item["name"])
            self._set_alg_input_text(item["alg"])
            self.save_btn.config(text="Update Alg")
            self.del_btn.config(state=tk.NORMAL)
            self.save_status_var.set("")
        else:
            cat, name, alg = args
            self.active_alg_ref = ("locked", cat, name, alg)
            self.alg_menu_btn_var.set(f"{cat} ▸ {name}")
            self.alg_name_var.set(name)
            self._set_alg_input_text(alg)
            self.save_btn.config(text="Save Copy to Custom")
            self.del_btn.config(state=tk.DISABLED)
            self.save_status_var.set("Built-in (locked). Edit freely or save a copy to Custom.")

        self._update_dynamic_status_labels()
        self._update_outputs()

    def _get_alg_input_text(self):
        return self.alg_text_widget.get("1.0", "end-1c")

    def _set_alg_input_text(self, val):
        self._updating_alg_widget = True
        self.alg_text_widget.delete("1.0", tk.END)
        self.alg_text_widget.insert("1.0", val)
        self.alg_text_widget.edit_modified(False)
        self._updating_alg_widget = False
        self._auto_size_text_widget(self.alg_text_widget, val, min_h=4, max_h=8)

    def _auto_size_text_widget(self, widget, text, min_h=2, max_h=8):
        line_count = max(1, len(text.splitlines()) if text else 1)
        new_h = max(min_h, min(max_h, line_count))
        if int(widget.cget("height")) != new_h:
            widget.config(height=new_h)

    def _on_alg_widget_modified(self, _event=None):
        if self.alg_text_widget.edit_modified():
            self.alg_text_widget.edit_modified(False)
            if not self._updating_alg_widget:
                self.play_timestamps = []
                txt = self._get_alg_input_text()
                self._auto_size_text_widget(self.alg_text_widget, txt, min_h=4, max_h=8)
                self._check_dirty_state()
                self._update_outputs()

    def _check_dirty_state(self):
        ref = self.active_alg_ref
        if ref[0] == "custom" and 0 <= ref[1] < len(self.custom_algs):
            item = self.custom_algs[ref[1]]
            dirty = (self.alg_name_var.get() != item["name"]) or (self._get_alg_input_text() != item["alg"])
            self.save_status_var.set("* Unsaved edits — click 'Update Alg'" if dirty else "")
        elif ref[0] == "user_basic" and 0 <= ref[1] < len(self.user_basics):
            item = self.user_basics[ref[1]]
            dirty = (self.alg_name_var.get() != item["name"]) or (self._get_alg_input_text() != item["alg"])
            self.save_status_var.set("* Unsaved edits — click 'Update Alg'" if dirty else "")
        self._update_dynamic_status_labels()

    def _on_save_or_update_alg(self):
        name = self.alg_name_var.get().strip()
        alg = self._get_alg_input_text().strip()
        if not name:
            self.save_status_var.set("Please enter an algorithm name.")
            self._update_dynamic_status_labels()
            self.name_entry.focus_set()
            return

        ref = self.active_alg_ref
        if ref[0] == "add":
            cat = ref[1]
            target_list = self.user_basics if cat == "Basics" else self.custom_algs
            target_list.append({"name": name, "alg": alg})
            self.save_custom_library()
            self._rebuild_alg_menu()
            kind = "user_basic" if cat == "Basics" else "custom"
            self._select_alg_entry(kind, len(target_list) - 1)
            self.save_status_var.set(f"Added '{name}' to {cat}.")
        elif ref[0] == "custom" and 0 <= ref[1] < len(self.custom_algs):
            self.custom_algs[ref[1]] = {"name": name, "alg": alg}
            self.save_custom_library()
            self._rebuild_alg_menu()
            self._select_alg_entry("custom", ref[1])
            self.save_status_var.set(f"Updated '{name}'.")
        elif ref[0] == "user_basic" and 0 <= ref[1] < len(self.user_basics):
            self.user_basics[ref[1]] = {"name": name, "alg": alg}
            self.save_custom_library()
            self._rebuild_alg_menu()
            self._select_alg_entry("user_basic", ref[1])
            self.save_status_var.set(f"Updated '{name}'.")
        elif ref[0] == "locked":
            copy_name = name if name != ref[2] else f"{name} (Custom)"
            self.custom_algs.append({"name": copy_name, "alg": alg})
            self.save_custom_library()
            self._rebuild_alg_menu()
            self._select_alg_entry("custom", len(self.custom_algs) - 1)
            self.save_status_var.set(f"Saved copy '{copy_name}' to Custom.")
        self._update_dynamic_status_labels()

    def _on_delete_alg(self):
        ref = self.active_alg_ref
        if ref[0] == "custom" and 0 <= ref[1] < len(self.custom_algs):
            removed = self.custom_algs.pop(ref[1])
        elif ref[0] == "user_basic" and 0 <= ref[1] < len(self.user_basics):
            removed = self.user_basics.pop(ref[1])
        else:
            return
        self.save_custom_library()
        self._rebuild_alg_menu()
        self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")
        self.save_status_var.set(f"Deleted '{removed['name']}'.")
        self._update_dynamic_status_labels()

    # --------------------------------------------------------------------------
    # Dialog Launchers & File Loaders
    # --------------------------------------------------------------------------

    def _open_preferences(self):
        PreferencesDialog(self.root, self)

    def _open_custom_angle_dialog(self):
        dlg = CustomAngleDialog(self.root, self)
        self.wait_window(dlg)
        self.view_angle_choice_var.set(self._angle_choice_tag(float(self.settings.get("view_angle_deg", 45.0))))

    def _import_algs_dialog(self):
        path = filedialog.askopenfilename(
            title="Import Algorithms",
            filetypes=[("Supported files", "*.json *.txt *.csv *.md"), ("All files", "*.*")],
        )
        if not path:
            return
        self._import_library_from_path(path, replace=False)
        self.save_custom_library()
        self._rebuild_alg_menu()
        messagebox.showinfo("Import Complete", f"Imported algorithms from {os.path.basename(path)}.")

    def _export_algs_dialog(self):
        ext = self.settings.get("alg_format", "json")
        path = filedialog.asksaveasfilename(
            title="Export Custom Algorithms",
            defaultextension=f".{ext}",
            filetypes=[("JSON", "*.json"), ("Plain Text", "*.txt"), ("CSV", "*.csv"), ("Markdown", "*.md")],
        )
        if path:
            self._export_library_to_path(path)
            messagebox.showinfo("Export Complete", f"Exported to {os.path.basename(path)}.")

    def _reset_custom_library(self):
        if messagebox.askyesno("Set Algorithms to Default", "Reset your Custom & user-added Basic algorithms back to default?"):
            self.custom_algs = [{"name": "My Example Alg", "alg": "R U R' U'\nR' F R F'"}]
            self.user_basics = []
            self.save_custom_library()
            self._rebuild_alg_menu()
            self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")

    def _load_playback_file(self):
        path = filedialog.askopenfilename(
            title="Load Playback File (csTimer JSON / Alg File)",
            filetypes=[("Supported files", "*.json *.txt *.csv *.md"), ("All files", "*.*")],
        )
        if not path:
            return
        ext = os.path.splitext(path)[1].lower()
        try:
            if ext == ".json":
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict) and any(k.startswith("session") for k in data.keys()):
                    solves = extract_cstimer_solves(data)
                    if not solves:
                        messagebox.showinfo("csTimer JSON", "No solves found in this csTimer file.")
                        return
                    dlg = CsTimerSolveDialog(self.root, solves, self)
                    self.wait_window(dlg)
                    if dlg.result:
                        self._load_cstimer_solve_into_playback(dlg.result)
                    return
                elif isinstance(data, dict) and ("scramble" in data or "moves" in data or "solution" in data):
                    scr = data.get("scramble", "")
                    sol = data.get("solution") or data.get("moves", "")
                    self._load_cstimer_solve_into_playback({"scramble": scr, "solution": sol, "timestamps": [], "load_mode": "solve"})
                    return
                else:
                    tmp_items = []
                    if isinstance(data, dict):
                        tmp_items = data.get("custom", []) + data.get("user_basics", [])
                    elif isinstance(data, list):
                        tmp_items = data
                    if tmp_items and "alg" in tmp_items[0]:
                        self.play_timestamps = []
                        self._set_alg_input_text(tmp_items[0]["alg"])
                        self._update_outputs()
                        return
            else:
                with open(path, "r", encoding="utf-8") as f:
                    raw = f.read().strip()
                if ext == ".csv":
                    rows = list(csv.DictReader(raw.splitlines()))
                    if rows and rows[0].get("Algorithm"):
                        raw = rows[0]["Algorithm"].replace("\\n", "\n")
                elif ext in (".txt", ".md"):
                    lines = [ln for ln in raw.splitlines() if not ln.strip().startswith("#") and ln.strip() != "---"]
                    raw = "\n".join(lines)
                self.play_timestamps = []
                self._set_alg_input_text(raw)
                self._update_outputs()
        except Exception as exc:
            messagebox.showerror("Load Error", f"Failed to load playback file:\n{exc}")

    def _load_cstimer_solve_into_playback(self, solve_info):
        self._pause_playback(snap_anim=True)
        self.nxn_cube.reset()

        scramble_str = solve_info.get("scramble", "")
        solution_str = solve_info.get("solution", "")
        mode = solve_info.get("load_mode", "solve")

        if mode == "solve" and solution_str:
            scr_lines, _ = parse_algorithm_multiline(scramble_str, puzzle=self.puzzle_var.get())
            scr_toks = [t for ln in scr_lines for t in ln]
            for b, m in scr_toks:
                axis, pred, cw_q, _ = self.nxn_cube.move_spec(b, m, "F", "U")
                self.nxn_cube.apply_move(axis, pred, cw_q)
            self._set_alg_input_text(solution_str)
            self.play_source_var.set(PLAY_SOURCES[0][0])
            self.play_step = 0
            self._update_outputs(reset_cube=False)
            self.play_timestamps = solve_info.get("timestamps", [])
            self.save_status_var.set(f"Loaded csTimer solve (scrambled + {len(self.play_tokens)} moves).")
        else:
            self._set_alg_input_text(scramble_str)
            self.play_source_var.set(PLAY_SOURCES[0][0])
            self._update_outputs(reset_cube=True)
            self.play_timestamps = []
            self.save_status_var.set("Loaded csTimer scramble into Playback.")
        self._update_dynamic_status_labels()
        self._render_cubes()

    # --------------------------------------------------------------------------
    # Puzzle Switching, Scrambles & Inverse Setup
    # --------------------------------------------------------------------------

    def _on_puzzle_changed(self):
        self._pause_playback(snap_anim=True)
        n = int(self.puzzle_var.get()[0])
        self.nxn_cube.set_size(n)
        self._update_outputs(reset_cube=True)
        self._render_cubes()
        self.save_settings()

    def _apply_inverse_setup(self):
        self._pause_playback(snap_anim=True)
        self.play_timestamps = []
        self.nxn_cube.reset()
        for b, m in reversed(self.play_tokens):
            axis, pred, cw_q, _ = self.nxn_cube.move_spec(b, invert_modifier(m), self.play_frame[0], self.play_frame[1])
            self.nxn_cube.apply_move(axis, pred, cw_q)
        self.play_step = 0
        self._update_token_display()
        self._render_cubes()

    def _generate_random_scramble(self):
        self.play_timestamps = []
        n = int(self.puzzle_var.get()[0])
        faces = ["R", "L", "U", "D", "F", "B"]
        if n >= 4:
            faces += ["Rw", "Uw", "Fw"]
        if n >= 6:
            faces += ["3Rw", "3Uw", "3Fw"]
        mods = ["", "'", "2"]
        length = {2: 11, 3: 20, 4: 40, 5: 60, 6: 80, 7: 100}.get(n, 20)
        seq, prev = [], ""
        for _ in range(length):
            f = random.choice([x for x in faces if x[0] != prev])
            prev = f[0]
            seq.append(f + random.choice(mods))
        chunked = "\n".join(" ".join(seq[i:i+5]) for i in range(0, len(seq), 5))
        self._set_alg_input_text(chunked)
        self._update_outputs(reset_cube=True)

    def _auto_format_4_moves(self):
        lines_toks, _ = parse_algorithm_multiline(self._get_alg_input_text(), puzzle=self.puzzle_var.get())
        flat = [f"{b}{m}" for ln in lines_toks for b, m in ln]
        chunked = "\n".join(" ".join(flat[i:i+4]) for i in range(0, len(flat), 4))
        self._set_alg_input_text(chunked)
        self._check_dirty_state()
        self._update_outputs()

    # --------------------------------------------------------------------------
    # Cube View Angle, Orientation & Outputs
    # --------------------------------------------------------------------------

    def _angle_choice_tag(self, deg):
        for p_deg, _ in CUBE_VIEW_PRESETS:
            if abs(deg - p_deg) < 0.05:
                return f"{p_deg:.2f}"
        return "custom"

    def preview_view_angle(self, deg):
        self.view_angle_deg = float(deg)
        self.iso_base_mat = build_iso_base_matrix(self.view_angle_deg)
        self.iso_front_dir = mat_vec(self.iso_base_mat, (0.0, 0.0, 1.0))
        self.iso_top_dir = mat_vec(self.iso_base_mat, (0.0, 1.0, 0.0))
        self.rot_matrix = mat_mul(self.iso_base_mat, self.cube_orient_mat)
        self._mini_ref_key = None
        self._render_cubes()

    def set_view_angle(self, deg, save=True):
        deg = round(float(deg), 2)
        self.settings["view_angle_deg"] = deg
        self.view_angle_choice_var.set(self._angle_choice_tag(deg))
        self.preview_view_angle(deg)
        if save:
            self.save_settings()

    def _flat_matrix_for(self, front_face, top_face):
        v_F = FACE_DEFS[front_face]["normal"]
        v_U = FACE_DEFS[top_face]["normal"]
        v_R = vec_cross(v_U, v_F)
        return [list(v_R), list(v_U), list(v_F)]

    def _update_top_options(self):
        front = self.front_var.get()
        v_F = FACE_DEFS[front]["normal"]
        valid_tops = [f for f in FACE_ORDER if vec_dot(FACE_DEFS[f]["normal"], v_F) == 0]
        choices = [f"{f} — {FACE_DEFS[f]['name']}" for f in valid_tops]
        self.top_combo["values"] = choices
        cur = self.top_var.get()
        if cur not in valid_tops:
            cur = valid_tops[0]
            self.top_var.set(cur)
        self.top_combo.current(valid_tops.index(cur))

    def _on_front_selected(self, _e=None):
        self.front_var.set(self.front_combo.get()[0])
        self._update_top_options()
        self._update_outputs()
        self._snap_iso_to_selected()

    def _on_top_selected(self, _e=None):
        self.top_var.set(self.top_combo.get()[0])
        self._update_outputs()
        self._snap_iso_to_selected()

    def _set_front_top(self, f, t):
        self.front_var.set(f)
        self.front_combo.current(FACE_ORDER.index(f))
        self.top_var.set(t)
        self._update_top_options()
        self._update_outputs()
        self._snap_iso_to_selected()

    def _snap_iso_to_selected(self):
        self._cancel_cube_snap_anim()
        self.cube_orient_mat = self._flat_matrix_for(self.front_var.get(), self.top_var.get())
        self.rot_matrix = mat_mul(self.iso_base_mat, self.cube_orient_mat)
        self._render_cubes()

    def _reset_view_only(self):
        self._snap_iso_to_selected()

    def _detect_view_faces(self):
        best_front = max(
            FACE_ORDER,
            key=lambda f: vec_dot(mat_vec(self.rot_matrix, FACE_DEFS[f]["normal"]), self.iso_front_dir),
        )
        v_F = FACE_DEFS[best_front]["normal"]
        ortho = [f for f in FACE_ORDER if vec_dot(FACE_DEFS[f]["normal"], v_F) == 0]
        best_top = max(
            ortho,
            key=lambda f: vec_dot(mat_vec(self.rot_matrix, FACE_DEFS[f]["normal"]), self.iso_top_dir),
        )
        return best_front, best_top

    def _set_selected_from_view(self):
        vf, vt = self._detect_view_faces()
        self.front_var.set(vf)
        self.front_combo.current(FACE_ORDER.index(vf))
        self.top_var.set(vt)
        self._update_top_options()
        self._update_outputs()
        self._render_cubes()

    def _update_outputs(self, reset_cube=True):
        front = self.front_var.get()
        top = self.top_var.get()
        puzzle = self.puzzle_var.get()

        rot_seq = ORIENTATION_TABLE[(front, top)]
        self.rot_seq_var.set(" ".join(rot_seq) if rot_seq else "Start (0°)")

        new_slots = orientation_basis(front, top)
        vec_to_new = {nv: nf for nf, nv in new_slots.items()}
        mappings = [f"{orig_f}→{vec_to_new[FACE_DEFS[orig_f]['normal']]}" for orig_f in FACE_ORDER]
        self.face_map_var.set("  ".join(mappings))

        lines_tokens, invalid = parse_algorithm_multiline(self._get_alg_input_text(), puzzle=puzzle)
        self.parse_warn_var.set(f"Ignored ({puzzle}): {' '.join(invalid)}" if invalid else "")
        self._update_dynamic_status_labels()

        reoriented_lines = [reorient_tokens(toks, front, top) for toks in lines_tokens]
        mirror_sel_lines = [mirror_left_right_tokens(toks) for toks in reoriented_lines]
        mirror_orig_lines = [mirror_left_right_tokens(toks) for toks in lines_tokens]
        rev_order_lines = reverse_order_lines(lines_tokens)
        undo_lines = reverse_inverse_lines(lines_tokens)

        flatten = lambda lns: [tok for toks in lns for tok in toks]

        self._computed_tokens = {
            "orig": (flatten(lines_tokens), ("F", "U")),
            "reoriented": (flatten(reoriented_lines), (front, top)),
            "mirror_sel": (flatten(mirror_sel_lines), (front, top)),
            "mirror_orig": (flatten(mirror_orig_lines), ("F", "U")),
            "rev_order": (flatten(rev_order_lines), ("F", "U")),
            "undo": (flatten(undo_lines), ("F", "U")),
        }

        outputs_text = {
            "reoriented": format_multiline(reoriented_lines),
            "mirror_sel": format_multiline(mirror_sel_lines),
            "mirror_orig": format_multiline(mirror_orig_lines),
            "rev_order": format_multiline(rev_order_lines),
            "undo": format_multiline(undo_lines),
        }
        for k, val in outputs_text.items():
            w = self.output_widgets[k]
            w.config(state=tk.NORMAL)
            w.delete("1.0", tk.END)
            w.insert("1.0", val)
            w.config(state=tk.DISABLED)
            self._auto_size_text_widget(w, val, min_h=2, max_h=7)

        self._sync_playback_sequence(reset_cube=reset_cube)

    def _copy_output(self, key):
        text = self.output_widgets[key].get("1.0", "end-1c")
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    # --------------------------------------------------------------------------
    # Playback & Step Animation Engine
    # --------------------------------------------------------------------------

    def _on_play_source_changed(self, _e=None):
        if self.play_source_var.get() != PLAY_SOURCES[0][0]:
            self.play_timestamps = []
        self._sync_playback_sequence(reset_cube=True)

    def _sync_playback_sequence(self, reset_cube=False):
        self._pause_playback(snap_anim=True)
        label = self.play_source_var.get()
        key = next(k for lbl, k in PLAY_SOURCES if lbl == label)
        tokens, frame = self._computed_tokens[key]
        self.play_tokens = list(tokens)
        self.play_frame = frame
        if reset_cube:
            self.nxn_cube.reset()
            self.play_step = 0
        else:
            self.play_step = min(self.play_step, len(self.play_tokens))
        self._update_token_display()
        self._schedule_render()

    def _update_token_display(self):
        n = len(self.play_tokens)
        self.step_status_var.set(f"Step {self.play_step} / {n}")
        self.token_text.config(state=tk.NORMAL)
        self.token_text.delete("1.0", tk.END)
        if n == 0:
            self.token_text.insert(tk.END, "(no moves)", "todo")
        else:
            for idx, (b, m) in enumerate(self.play_tokens):
                tok = f"{b}{m}"
                tag = "done" if idx < self.play_step else ("current" if idx == self.play_step else "todo")
                self.token_text.insert(tk.END, tok, tag)
                if idx < n - 1:
                    self.token_text.insert(tk.END, " ", "todo")
        self.token_text.config(state=tk.DISABLED)

    def _reset_cube_playback(self):
        self._pause_playback(snap_anim=True)
        self.nxn_cube.reset()
        self.play_step = 0
        self._update_token_display()
        self._render_cubes()

    def _pause_playback(self, snap_anim=False):
        self.is_playing = False
        if snap_anim and self.anim_state is not None:
            if self.anim_after_id is not None:
                self.root.after_cancel(self.anim_after_id)
                self.anim_after_id = None
            self._finish_current_anim()

    def _step_forward(self):
        self.is_playing = False
        self._finish_if_animating()
        if self.play_step < len(self.play_tokens):
            self._enqueue_step(+1)

    def _step_backward(self):
        self.is_playing = False
        self._finish_if_animating()
        if self.play_step > 0:
            self._enqueue_step(-1)

    def _play_forward(self):
        if not self.play_tokens:
            return
        if self.play_step >= len(self.play_tokens):
            self._reset_cube_playback()
        self.is_playing = True
        self.play_dir = 1
        if self.anim_state is None:
            self._advance_autoplay()

    def _play_backward(self):
        if not self.play_tokens or self.play_step <= 0:
            return
        self.is_playing = True
        self.play_dir = -1
        if self.anim_state is None:
            self._advance_autoplay()

    def _advance_autoplay(self):
        if not self.is_playing:
            return
        if self.play_dir == 1 and self.play_step < len(self.play_tokens):
            self._enqueue_step(+1)
        elif self.play_dir == -1 and self.play_step > 0:
            self._enqueue_step(-1)
        else:
            self.is_playing = False

    def _finish_if_animating(self):
        if self.anim_state is not None:
            if self.anim_after_id is not None:
                self.root.after_cancel(self.anim_after_id)
                self.anim_after_id = None
            self._finish_current_anim()

    def _enqueue_step(self, direction):
        if direction == 1:
            idx = self.play_step
            base, mod = self.play_tokens[idx]
            new_step = idx + 1
        else:
            idx = self.play_step - 1
            base, mod = self.play_tokens[idx]
            mod = invert_modifier(mod)
            new_step = idx

        axis, pred, cw_q, target_angle = self.nxn_cube.move_spec(base, mod, self.play_frame[0], self.play_frame[1])
        anim_mode = self.settings.get("anim_mode", "smooth")

        if anim_mode == "instant":
            self.nxn_cube.apply_move(axis, pred, cw_q)
            self.play_step = new_step
            self._update_token_display()
            self._render_cubes()
            if self.is_playing:
                delay_ms = max(40, int(220 / max(0.2, self.speed_var.get())))
                self.anim_after_id = self.root.after(delay_ms, self._advance_autoplay)
            return

        duration = 0.34 / max(0.2, self.speed_var.get())
        if self.real_pace_var.get() and self.play_timestamps and 0 < idx < len(self.play_timestamps):
            dt = max(60, min(1500, self.play_timestamps[idx] - self.play_timestamps[idx - 1]))
            duration = dt / 1000.0

        self.anim_state = {
            "axis": axis, "pred": pred, "cw_q": cw_q,
            "target_angle": target_angle, "current_angle": 0.0,
            "start_time": time.perf_counter(), "duration": duration,
            "next_step": new_step,
            "tick_ms": 16 if anim_mode == "smooth" else 33,
        }
        self._tick_animation()

    def _tick_animation(self):
        if self.anim_state is None:
            return
        elapsed = time.perf_counter() - self.anim_state["start_time"]
        dur = self.anim_state["duration"]
        t = min(1.0, elapsed / dur) if dur > 0 else 1.0
        eased = t * t * (3.0 - 2.0 * t)
        self.anim_state["current_angle"] = self.anim_state["target_angle"] * eased
        self._render_cubes()

        if t < 1.0:
            self.anim_after_id = self.root.after(self.anim_state["tick_ms"], self._tick_animation)
        else:
            self.anim_after_id = None
            self._finish_current_anim()
            if self.is_playing:
                self._advance_autoplay()

    def _finish_current_anim(self):
        if self.anim_state is None:
            return
        st = self.anim_state
        self.anim_state = None
        self.nxn_cube.apply_move(st["axis"], st["pred"], st["cw_q"])
        self.play_step = st["next_step"]
        self._update_token_display()
        self._render_cubes()

    # --------------------------------------------------------------------------
    # Continuous 1-Axis Isometric Mouse Drag + Smooth Snap-on-Release
    # --------------------------------------------------------------------------

    def _on_left_press(self, event):
        self._cancel_cube_snap_anim()
        self.drag_start = (event.x, event.y)
        self.last_mouse = (event.x, event.y)
        self.drag_axis = None
        self.drag_angle = 0.0
        w = max(1, event.widget.winfo_width())
        self.drag_side = "left" if event.x < (w / 2.0) else "right"

    def _on_mouse_drag(self, event):
        tot_dx = event.x - self.drag_start[0]
        tot_dy = event.y - self.drag_start[1]

        if self.drag_axis is None:
            if abs(tot_dx) < 5 and abs(tot_dy) < 5:
                return
            if abs(tot_dx) >= abs(tot_dy):
                self.drag_axis = "Y"
            else:
                self.drag_axis = "X" if self.drag_side == "left" else "Z"
            self.last_mouse = (event.x, event.y)
            return

        dx = event.x - self.last_mouse[0]
        dy = event.y - self.last_mouse[1]
        self.last_mouse = (event.x, event.y)
        sens = 0.0085 * self.settings.get("mouse_sens", 1.0)

        if self.drag_axis == "Y":
            self.drag_angle += dx * sens
        elif self.drag_axis == "X":
            self.drag_angle += dy * sens
        elif self.drag_axis == "Z":
            self.drag_angle += -dy * sens

        rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[self.drag_axis]
        self.rot_matrix = orthonormalize_matrix(
            mat_mul(self.iso_base_mat, mat_mul(rot_fn(self.drag_angle), self.cube_orient_mat))
        )
        self._render_cubes()

    def _on_mouse_release(self, _event):
        if self.drag_axis is None:
            return
        axis = self.drag_axis
        cur_angle = self.drag_angle
        self.drag_axis = None
        self.drag_angle = 0.0
        target_angle = round(cur_angle / (math.pi / 2.0)) * (math.pi / 2.0)
        self._start_snap_release_anim(axis, cur_angle, target_angle)

    def _cancel_cube_snap_anim(self):
        if self.cube_anim_after_id is not None:
            self.root.after_cancel(self.cube_anim_after_id)
            self.cube_anim_after_id = None
        if self.cube_anim_state is not None:
            st = self.cube_anim_state
            self.cube_anim_state = None
            rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[st["axis"]]
            self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(st["target"]), st["start_mat"]))
            self.rot_matrix = mat_mul(self.iso_base_mat, self.cube_orient_mat)

    def _start_snap_release_anim(self, axis_key, start_angle, target_angle):
        anim_mode = self.settings.get("anim_mode", "smooth")
        rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[axis_key]
        if anim_mode == "instant" or abs(target_angle - start_angle) < 1e-4:
            self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(target_angle), self.cube_orient_mat))
            self.rot_matrix = mat_mul(self.iso_base_mat, self.cube_orient_mat)
            self._render_cubes()
            return

        self.cube_anim_state = {
            "axis": axis_key,
            "start_angle": start_angle,
            "target": target_angle,
            "start_mat": [list(r) for r in self.cube_orient_mat],
            "start_time": time.perf_counter(),
            "duration": 0.14,
            "tick_ms": 16 if anim_mode == "smooth" else 33,
        }
        self._tick_snap_release()

    def _tick_snap_release(self):
        if self.cube_anim_state is None:
            return
        st = self.cube_anim_state
        elapsed = time.perf_counter() - st["start_time"]
        t = min(1.0, elapsed / st["duration"])
        eased = t * t * (3.0 - 2.0 * t)
        ang = st["start_angle"] + (st["target"] - st["start_angle"]) * eased
        rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[st["axis"]]
        self.rot_matrix = orthonormalize_matrix(mat_mul(self.iso_base_mat, mat_mul(rot_fn(ang), st["start_mat"])))
        self._render_cubes()

        if t < 1.0:
            self.cube_anim_after_id = self.root.after(st["tick_ms"], self._tick_snap_release)
        else:
            self.cube_anim_after_id = None
            self.cube_anim_state = None
            self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(st["target"]), st["start_mat"]))
            self.rot_matrix = mat_mul(self.iso_base_mat, self.cube_orient_mat)
            self._render_cubes()

    # --------------------------------------------------------------------------
    # Isometric Orthographic Rendering & Static Upper-Right Mini-Cube
    # --------------------------------------------------------------------------

    def _schedule_render(self):
        if not self._render_pending:
            self._render_pending = True
            self.root.after_idle(self._flush_scheduled_render)

    def _flush_scheduled_render(self):
        self._render_pending = False
        self._render_cubes()

    def _project_iso(self, pt3, cx, cy, scale):
        return cx + pt3[0] * scale, cy - pt3[1] * scale

    def _render_cubes(self):
        self._render_pending = False
        vf, vt = self._detect_view_faces()
        self.view_facing_var.set(f"Front: {FACE_DEFS[vf]['name']}  |  Top: {FACE_DEFS[vt]['name']}")

        canvas = self.main_canvas
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 24 or h < 24:
            return

        cx, cy = w / 2.0, h / 2.0
        scale = min(w, h) * 0.26

        draw_items = self._collect_nxn_faces(self.rot_matrix, cx, cy, scale)
        draw_items.sort(key=lambda it: it[0])

        canvas.delete("all")
        letter_size = max(8, int(scale * 0.088))
        letters_to_draw = []
        show_letters = self.show_letters_var.get()

        for _, base_pts, sticker in draw_items:
            if base_pts:
                canvas.create_polygon([c for p in base_pts for c in p], fill="#11111B", outline="#000000", width=1)
            if sticker is not None:
                s_pts, solid_hex, letter, lpos = sticker
                canvas.create_polygon([c for p in s_pts for c in p], fill=solid_hex, outline="#181926", width=1)
                if letter and show_letters and lpos is not None:
                    letters_to_draw.append((lpos[0], lpos[1], letter))

        for lx, ly, letter in letters_to_draw:
            self._draw_shadow_text(canvas, lx, ly, letter, font=("Segoe UI", letter_size, "bold"))

        if self.show_labels_var.get():
            sel_front = self.front_var.get()
            sel_top = self.top_var.get()
            v_F = FACE_DEFS[sel_front]["normal"]
            v_U = FACE_DEFS[sel_top]["normal"]
            badge_sz = max(10, min(18, int(scale * 0.105)))

            for f_norm, text_lbl, accent in ((v_F, "FRONT", "#FFFFFF"), (v_U, "TOP", "#00F5D4")):
                fn_cam = mat_vec(self.rot_matrix, f_norm)
                if fn_cam[2] > 0.16:
                    bx, by = self._project_iso(mat_vec(self.rot_matrix, vec_scale(f_norm, 1.04)), cx, cy, scale)
                    self._draw_face_badge(canvas, bx, by, text_lbl, ("Segoe UI", badge_sz, "bold"), fg=accent, border=accent)

        self._draw_static_mini_reference_cube(canvas, w, h)

    def _ensure_mini_ref_faces(self):
        n = self.nxn_cube.n
        front = self.front_var.get()
        top = self.top_var.get()
        ang_key = round(self.view_angle_deg, 2)
        key = (n, front, top, ang_key)
        if key == self._mini_ref_key:
            return

        self._mini_ref_key = key
        ref_mat = mat_mul(self.iso_base_mat, self._flat_matrix_for(front, top))

        visible_faces = []
        for fkey in FACE_ORDER:
            norm = FACE_DEFS[fkey]["normal"]
            n_cam = mat_vec(ref_mat, norm)
            if n_cam[2] > 1e-4:
                badge = "F" if fkey == front else ("T" if fkey == top else None)
                visible_faces.append((n_cam[2], fkey, norm, n_cam, badge))
        visible_faces.sort(key=lambda item: item[0])

        unit = 2.0 / n
        back_quads = []
        polys = []

        for _, fkey, norm, n_cam, badge in visible_faces:
            u_vec, v_vec = CUBIE_BASIS[norm]
            u_cam = mat_vec(ref_mat, u_vec)
            v_cam = mat_vec(ref_mat, v_vec)
            col_hex = FACE_DEFS[fkey]["color"]

            quad = [
                (
                    n_cam[0] + u_cam[0] * su + v_cam[0] * sv,
                    n_cam[1] + u_cam[1] * su + v_cam[1] * sv,
                )
                for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ]
            back_quads.append(quad)

            for row in range(n):
                for col in range(n):
                    uc = -1.0 + (col + 0.5) * unit
                    vc = 1.0 - (row + 0.5) * unit
                    sh = unit * 0.43
                    center3 = (
                        n_cam[0] + u_cam[0] * uc + v_cam[0] * vc,
                        n_cam[1] + u_cam[1] * uc + v_cam[1] * vc,
                        n_cam[2] + u_cam[2] * uc + v_cam[2] * vc,
                    )
                    pts3 = [
                        (
                            center3[0] + u_cam[0] * (su * sh) + v_cam[0] * (sv * sh),
                            center3[1] + u_cam[1] * (su * sh) + v_cam[1] * (sv * sh),
                        )
                        for su, sv in ((-1, 1), (-1, -1), (1, -1), (1, 1))
                    ]
                    polys.append((col_hex, pts3))

            if badge and n_cam[2] > 0.16:
                polys.append(("__BADGE__", badge, (n_cam[0] * 1.02, n_cam[1] * 1.02)))

        self._mini_ref_faces = (back_quads, polys)

    def _draw_static_mini_reference_cube(self, canvas, w, h):
        if w < 220 or h < 220:
            return
        self._ensure_mini_ref_faces()
        back_quads, polys = self._mini_ref_faces

        sc = self.get_active_scheme()
        mx = w - 68
        my = 72
        m_scale = 30.0

        canvas.create_rectangle(
            mx - 54, my - 58, mx + 54, my + 58,
            fill=sc["panel"], outline=sc["border"], width=1,
        )
        canvas.create_text(
            mx, my - 48,
            text=f"REF ({self.nxn_cube.n}x{self.nxn_cube.n})",
            font=("Segoe UI", 8, "bold"),
            fill=sc["accent"],
        )

        for quad in back_quads:
            pts = [c for x, y in quad for c in (mx + x * m_scale, my - y * m_scale)]
            canvas.create_polygon(pts, fill="#11111B", outline="#000000", width=1)

        for item in polys:
            if item[0] == "__BADGE__":
                _, badge, (bx, by) = item
                px, py = mx + bx * m_scale, my - by * m_scale
                self._draw_shadow_text(canvas, px, py, badge, font=("Segoe UI", 9, "bold"), fill="#FFFFFF")
            else:
                col_hex, pts3 = item
                pts = [c for x, y in pts3 for c in (mx + x * m_scale, my - y * m_scale)]
                canvas.create_polygon(pts, fill=col_hex, outline="#181926", width=1)

        canvas.create_text(
            mx, my + 49,
            text=f"F:{self.front_var.get()}  T:{self.top_var.get()}",
            font=("Consolas", 8, "bold"),
            fill=sc["fg"],
        )

    def _collect_nxn_faces(self, rot_mat, cx, cy, scale):
        n = self.nxn_cube.n
        half_cubie = 1.0 / n
        unit_step = 1.0 / n
        anim = self.anim_state
        stickers_only = anim is None

        rot_basis = {
            norm: (
                mat_vec(rot_mat, norm),
                mat_vec(rot_mat, u_vec),
                mat_vec(rot_mat, v_vec),
            )
            for norm, (u_vec, v_vec) in CUBIE_BASIS.items()
        }

        v_F = FACE_DEFS[self.front_var.get()]["normal"]
        v_U = FACE_DEFS[self.top_var.get()]["normal"]
        labels_on = self.show_labels_var.get()

        draw_items = []
        for cubie in self.nxn_cube.cubies:
            ix, iy, iz = cubie["pos"]
            center = (ix * unit_step, iy * unit_step, iz * unit_step)
            is_moving = anim is not None and anim["pred"](cubie["pos"])
            if is_moving:
                c_pos = rotate_axis_angle(center, anim["axis"], anim["current_angle"])
                c_cam = mat_vec(rot_mat, c_pos)
            else:
                c_pos = center
                c_cam = mat_vec(rot_mat, center)

            if stickers_only:
                face_iter = ((norm, CUBIE_BASIS[norm], st) for norm, st in cubie["stickers"].items())
            else:
                face_iter = ((norm, uv, cubie["stickers"].get(norm)) for norm, uv in CUBIE_BASIS.items())

            for norm, (u_vec, v_vec), st in face_iter:
                if is_moving:
                    fn = rotate_axis_angle(norm, anim["axis"], anim["current_angle"])
                    fu = rotate_axis_angle(u_vec, anim["axis"], anim["current_angle"])
                    fv = rotate_axis_angle(v_vec, anim["axis"], anim["current_angle"])
                    fn_cam = mat_vec(rot_mat, fn)
                    fu_cam = mat_vec(rot_mat, fu)
                    fv_cam = mat_vec(rot_mat, fv)
                else:
                    fn_cam, fu_cam, fv_cam = rot_basis[norm]

                if fn_cam[2] <= 0.0:
                    continue

                fc_cam = (
                    c_cam[0] + fn_cam[0] * half_cubie,
                    c_cam[1] + fn_cam[1] * half_cubie,
                    c_cam[2] + fn_cam[2] * half_cubie,
                )

                base_pts = [
                    self._project_iso(
                        (
                            fc_cam[0] + fu_cam[0] * (su * half_cubie) + fv_cam[0] * (sv * half_cubie),
                            fc_cam[1] + fu_cam[1] * (su * half_cubie) + fv_cam[1] * (sv * half_cubie),
                        ),
                        cx, cy, scale,
                    )
                    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                ]

                sticker = None
                if st is not None:
                    s_half = half_cubie * 0.86
                    sc_cam = (
                        fc_cam[0] + fn_cam[0] * 0.002,
                        fc_cam[1] + fn_cam[1] * 0.002,
                        fc_cam[2] + fn_cam[2] * 0.002,
                    )
                    s_pts = [
                        self._project_iso(
                            (
                                sc_cam[0] + fu_cam[0] * (su * s_half) + fv_cam[0] * (sv * s_half),
                                sc_cam[1] + fu_cam[1] * (su * s_half) + fv_cam[1] * (sv * s_half),
                            ),
                            cx, cy, scale,
                        )
                        for su, sv in ((-1, 1), (-1, -1), (1, -1), (1, 1))
                    ]

                    lpos = None
                    if st["letter"]:
                        lpos_cam = sc_cam
                        if labels_on and not is_moving:
                            if norm == v_F:
                                lpos_cam = mat_vec(
                                    rot_mat,
                                    vec_add(vec_add(c_pos, vec_scale(norm, half_cubie + 0.002)), vec_scale(v_U, -0.58)),
                                )
                            elif norm == v_U:
                                lpos_cam = mat_vec(
                                    rot_mat,
                                    vec_add(vec_add(c_pos, vec_scale(norm, half_cubie + 0.002)), vec_scale(v_F, -0.58)),
                                )
                        lpos = self._project_iso(lpos_cam, cx, cy, scale)

                    sticker = (s_pts, st["color"], st["letter"], lpos)

                draw_items.append((fc_cam[2], base_pts, sticker))
        return draw_items

    def _draw_face_badge(self, canvas, x, y, text, font, fg="#FFFFFF", border="#FFFFFF"):
        txt_id = canvas.create_text(x, y, text=text, font=font, fill=fg)
        bbox = canvas.bbox(txt_id)
        if bbox:
            rect_id = canvas.create_rectangle(
                bbox[0] - 8, bbox[1] - 3, bbox[2] + 8, bbox[3] + 3,
                fill="#11111B", outline=border, width=2,
            )
            canvas.tag_raise(txt_id, rect_id)

    def _draw_shadow_text(self, canvas, x, y, text, font, fill="#FFFFFF"):
        canvas.create_text(x + 1, y + 1, text=text, font=font, fill="#000000")
        canvas.create_text(x - 1, y - 1, text=text, font=font, fill="#000000")
        canvas.create_text(x, y, text=text, font=font, fill=fill)


if __name__ == "__main__":
    root = tk.Tk()
    app = RubiksCubeApp(root)
    root.mainloop()
    