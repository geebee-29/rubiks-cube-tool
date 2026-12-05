import asyncio
import colorsys
import csv
import ctypes
import json
import math
import os
import platform
import random
import re
import shutil
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from collections import deque
from tkinter import filedialog, messagebox, ttk as std_ttk

try:
    import ttkbootstrap as ttkb
    from ttkbootstrap.constants import *
    HAS_TTKBOOTSTRAP = False
    TTKB_VERSION = getattr(ttkb, "__version__", "Installed")
except ImportError:
    ttkb = None
    HAS_TTKBOOTSTRAP = False
    TTKB_VERSION = "Not Installed"

ttk = ttkb if HAS_TTKBOOTSTRAP else std_ttk

try:
    import numpy as np
    HAS_NUMPY = True
    NUMPY_VERSION = getattr(np, "__version__", "Installed")
except ImportError:
    np = None
    HAS_NUMPY = False
    NUMPY_VERSION = "Not Installed"

try:
    from bleak import BleakClient, BleakScanner
    HAS_BLEAK = True
except ImportError:
    BleakClient = None
    BleakScanner = None
    HAS_BLEAK = False

try:
    from PIL import Image, ImageChops, ImageDraw, ImageTk
    import PIL
    HAS_PILLOW = True
    PILLOW_VERSION = getattr(PIL, "__version__", "Installed")
except ImportError:
    HAS_PILLOW = False
    PILLOW_VERSION = "Not Installed"

# ==============================================================================
# Application Identity, Paths & Constants
# ==============================================================================

APP_NAME = "Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 Super Ultra Plus"
APP_VERSION = "5.4"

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
SKIN_FACE_ORDER = ["U", "D", "F", "B", "L", "R"]  # White, Yellow, Green, Blue, Orange, Red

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
HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

SWATCH_16 = [
    ("Black",       "#000000"),
    ("Dark Grey",   "#4B5563"),
    ("Light Grey",  "#D1D5DB"),
    ("White",       "#FFFFFF"),
    ("Red",         "#EF4444"),
    ("Orange",      "#F97316"),
    ("Yellow",      "#FACC15"),
    ("Green",       "#22C55E"),
    ("Blue",        "#3B82F6"),
    ("Purple",      "#A855F7"),
    ("Pink",        "#EC4899"),
    ("Brown",       "#8B5E3C"),
    ("Cyan / Teal", "#06B6D4"),
    ("Lime",        "#84CC16"),
    ("Navy",        "#1E3A8A"),
    ("Gold",        "#EAB308"),
]

# Built-in Custom Color Schemes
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

TTKB_LIGHT_THEMES = ["cosmo", "flatly", "journal", "litera", "lumen", "minty", "morph", "pulse", "sandstone", "simplex", "united", "yeti"]
TTKB_DARK_THEMES = ["cyborg", "darkly", "solar", "superhero", "vapor"]

FONT_SIZES = [7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 20, 22, 24]

# Built-in Locked Basics
BUILTIN_BASICS = [
    {"name": "Sexy Move",    "alg": "R U R' U'"},
    {"name": "Sune",         "alg": "R U R' U R U2 R'"},
    {"name": "Sledgehammer", "alg": "R' F R F'"},
    {"name": "Niklas",       "alg": "U R U' L' U R' U' L"},
]

# Built-in Locked 2-Look OLL (listed first) + Full 57 OLL Cases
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
# Window Centering, Font, Bootstyle & Math Helpers
# ==============================================================================

def boot_kw(style_str):
    return {"bootstyle": style_str} if HAS_TTKBOOTSTRAP and style_str else {}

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

def build_font_tuple(family, size, bold=False, italic=False, underline=False, overstrike=False, size_delta=0):
    sz = max(7, min(28, int(size) + size_delta))
    mods = []
    if bold:
        mods.append("bold")
    if italic:
        mods.append("italic")
    if underline:
        mods.append("underline")
    if overstrike:
        mods.append("overstrike")
    return (family, sz, *mods) if mods else (family, sz)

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

def rotation_to_euler_deg(M):
    sy = max(-1.0, min(1.0, M[0][2]))
    yaw = math.asin(sy)
    if abs(M[0][2]) < 0.9999:
        pitch = math.atan2(-M[1][2], M[2][2])
        roll = math.atan2(-M[0][1], M[0][0])
    else:
        pitch = math.atan2(M[2][1], M[1][1])
        roll = 0.0
    return math.degrees(pitch), math.degrees(yaw), math.degrees(roll)

def rotation_to_axis_angle(M):
    trace = M[0][0] + M[1][1] + M[2][2]
    cos_theta = max(-1.0, min(1.0, (trace - 1.0) / 2.0))
    angle = math.degrees(math.acos(cos_theta))
    if angle < 0.5:
        return 0.0, (0.0, 1.0, 0.0)
    dx = M[2][1] - M[1][2]
    dy = M[0][2] - M[2][0]
    dz = M[1][0] - M[0][1]
    norm = math.sqrt(dx * dx + dy * dy + dz * dz)
    if norm < 1e-6:
        diag = [(M[0][0] + 1) / 2, (M[1][1] + 1) / 2, (M[2][2] + 1) / 2]
        idx = diag.index(max(diag))
        ax = [0.0, 0.0, 0.0]
        ax[idx] = 1.0
        return angle, tuple(ax)
    return angle, (dx / norm, dy / norm, dz / norm)

def hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    except Exception:
        return (200, 200, 200)

def rgb_to_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, int(round(c)))) for c in rgb))

def normalize_hex(h):
    s = h.strip()
    if not s.startswith("#"):
        s = "#" + s
    if not HEX_COLOR_RE.fullmatch(s):
        return None
    return rgb_to_hex(hex_to_rgb(s))

def orientation_basis(front_face, top_face):
    v_F = FACE_DEFS[front_face]["normal"]
    v_U = FACE_DEFS[top_face]["normal"]
    v_R = vec_cross(v_U, v_F)
    return {
        "R": v_R, "L": vec_scale(v_R, -1),
        "U": v_U, "D": vec_scale(v_U, -1),
        "F": v_F, "B": vec_scale(v_F, -1),
    }

def compute_perspective_coeffs(dst_pts, src_pts):
    if HAS_NUMPY:
        M = np.zeros((8, 8), dtype=np.float64)
        b = np.zeros(8, dtype=np.float64)
        for i, ((x, y), (u, v)) in enumerate(zip(dst_pts, src_pts)):
            r1, r2 = 2 * i, 2 * i + 1
            M[r1] = [x, y, 1.0, 0.0, 0.0, 0.0, -u * x, -u * y]
            b[r1] = float(u)
            M[r2] = [0.0, 0.0, 0.0, x, y, 1.0, -v * x, -v * y]
            b[r2] = float(v)
        return np.linalg.solve(M, b).tolist()

    n = 8
    M = []
    for (x, y), (u, v) in zip(dst_pts, src_pts):
        M.append([float(x), float(y), 1.0, 0.0, 0.0, 0.0, -float(u * x), -float(u * y), float(u)])
        M.append([0.0, 0.0, 0.0, float(x), float(y), 1.0, -float(v * x), -float(v * y), float(v)])
    for col in range(n):
        pivot_row = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[pivot_row][col]) < 1e-12:
            raise ValueError("Degenerate quad")
        M[col], M[pivot_row] = M[pivot_row], M[col]
        piv = M[col][col]
        for j in range(col, n + 1):
            M[col][j] /= piv
        for r in range(n):
            if r != col and M[r][col] != 0.0:
                factor = M[r][col]
                for j in range(col, n + 1):
                    M[r][j] -= factor * M[col][j]
    return [M[i][n] for i in range(n)]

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
    queue = deque([(start_positions, [])])
    rot_moves = ["y", "y'", "y2", "x", "x'", "x2", "z", "z'", "z2"]
    while queue:
        pos, path = queue.popleft()
        for m in rot_moves:
            new_pos = {f: _apply_cube_rot_to_vec(v, m) for f, v in pos.items()}
            key = state_key(new_pos)
            if key not in table:
                new_path = path + [m]
                table[key] = new_path
                queue.append((new_pos, new_path))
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


# ==============================================================================
# Skin Manager (1024x1024 Static & Configurable GIFs via Pillow + Tile Cache)
# ==============================================================================

class SkinManager:
    def __init__(self):
        self.faces = {
            f: {
                "path": "",
                "mode": "Picture Cube",
                "gaps": "inherit",
                "frames": [],
                "delays": [],
                "is_animated": False,
                "frame_idx": 0,
                "next_tick": 0.0,
            }
            for f in SKIN_FACE_ORDER
        }
        self.global_gaps = "gapped"
        self.crop_mode = "crop"
        self.static_res = 1024
        self.gif_res = 512
        self._static_tile_cache = {}

    def has_any_skin(self):
        return HAS_PILLOW and any(bool(self.faces[f]["frames"]) for f in SKIN_FACE_ORDER)

    def has_animated_skin(self):
        return HAS_PILLOW and any(self.faces[f]["is_animated"] for f in SKIN_FACE_ORDER)

    def face_is_seamless(self, fkey):
        g = self.faces[fkey]["gaps"]
        if g == "seamless":
            return True
        if g == "gapped":
            return False
        return self.global_gaps == "seamless"

    def _invalidate_face_cache(self, fkey):
        for k in [k for k in self._static_tile_cache if k[0] == fkey]:
            del self._static_tile_cache[k]

    def _prepare_frame(self, pil_img, target_size):
        img = pil_img.convert("RGBA")
        w, h = img.size
        if self.crop_mode == "crop" and w != h:
            side = min(w, h)
            left = (w - side) // 2
            top = (h - side) // 2
            img = img.crop((left, top, left + side, top + side))
        return img.resize((target_size, target_size), Image.Resampling.LANCZOS)

    def load_face_file(self, fkey, path):
        if not HAS_PILLOW:
            return False, "Pillow is not installed in this Python environment.\nInstall with: py -m pip install pillow"
        if not path or not os.path.exists(path):
            self.clear_face(fkey)
            return False, "File not found."
        try:
            with Image.open(path) as im:
                n_frames = getattr(im, "n_frames", 1)
                is_anim = n_frames > 1
                target_res = self.gif_res if is_anim else self.static_res
                frames, delays = [], []
                max_frames = min(n_frames, 180) if is_anim else 1
                for i in range(max_frames):
                    im.seek(i)
                    frames.append(self._prepare_frame(im, target_res))
                    d = im.info.get("duration", 60)
                    delays.append(max(30, int(d) if d else 60))

            self._invalidate_face_cache(fkey)
            info = self.faces[fkey]
            info["path"] = path
            info["frames"] = frames
            info["delays"] = delays
            info["is_animated"] = len(frames) > 1
            info["frame_idx"] = 0
            info["next_tick"] = time.perf_counter() + (delays[0] / 1000.0 if delays else 0.06)
            return True, f"Loaded ({len(frames)} frame{'s' if len(frames) > 1 else ''})"
        except Exception as exc:
            self.clear_face(fkey)
            return False, str(exc)

    def clear_face(self, fkey):
        self._invalidate_face_cache(fkey)
        info = self.faces[fkey]
        info["path"] = ""
        info["frames"] = []
        info["delays"] = []
        info["is_animated"] = False
        info["frame_idx"] = 0

    def reload_all(self):
        self._static_tile_cache.clear()
        for f in SKIN_FACE_ORDER:
            p = self.faces[f]["path"]
            if p:
                self.load_face_file(f, p)

    def load_from_folder(self, folder):
        cfg_path = os.path.join(folder, "skin_config.json")
        if os.path.exists(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                self.global_gaps = cfg.get("global_gaps", self.global_gaps)
                self.crop_mode = cfg.get("crop_mode", self.crop_mode)
                for fkey, fdata in cfg.get("faces", {}).items():
                    if fkey in self.faces:
                        self.faces[fkey]["mode"] = fdata.get("mode", "Picture Cube")
                        self.faces[fkey]["gaps"] = fdata.get("gaps", "inherit")
            except Exception:
                pass

        exts = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp")
        files = {
            os.path.splitext(fn)[0].lower(): os.path.join(folder, fn)
            for fn in os.listdir(folder)
            if os.path.splitext(fn)[1].lower() in exts
        }
        loaded, missing = [], []
        for fkey in SKIN_FACE_ORDER:
            name_low = FACE_DEFS[fkey]["label"].lower()
            if name_low in files:
                ok, _ = self.load_face_file(fkey, files[name_low])
                (loaded if ok else missing).append(FACE_DEFS[fkey]["label"])
            else:
                self.clear_face(fkey)
                missing.append(FACE_DEFS[fkey]["label"])
        return loaded, missing

    def advance_animations(self, now, min_delay_s=0.0):
        changed = False
        for f in SKIN_FACE_ORDER:
            info = self.faces[f]
            if info["is_animated"] and now >= info["next_tick"]:
                info["frame_idx"] = (info["frame_idx"] + 1) % len(info["frames"])
                delay = max(min_delay_s, info["delays"][info["frame_idx"]] / 1000.0)
                info["next_tick"] = now + delay
                changed = True
        return changed

    def get_active_image(self, fkey):
        info = self.faces[fkey]
        if not info["frames"]:
            return None
        return info["frames"][info["frame_idx"] % len(info["frames"])]

    def get_sticker_tile(self, fkey, n, col, row):
        info = self.faces[fkey]
        if not info["frames"]:
            return None
        img = info["frames"][info["frame_idx"] % len(info["frames"])]
        if info["mode"] == "Repeat Sticker" or n == 1:
            return img

        if not info["is_animated"]:
            ckey = (fkey, n, col, row)
            cached = self._static_tile_cache.get(ckey)
            if cached is not None:
                return cached
            sw, sh = img.size
            x0, x1 = int(round(col * sw / n)), int(round((col + 1) * sw / n))
            y0, y1 = int(round(row * sh / n)), int(round((row + 1) * sh / n))
            tile = img.crop((x0, y0, max(x0 + 1, x1), max(y0 + 1, y1)))
            self._static_tile_cache[ckey] = tile
            return tile

        sw, sh = img.size
        x0, x1 = int(round(col * sw / n)), int(round((col + 1) * sw / n))
        y0, y1 = int(round(row * sh / n)), int(round((row + 1) * sh / n))
        return img.crop((x0, y0, max(x0 + 1, x1), max(y0 + 1, y1)))


# ==============================================================================
# Optional BLE Smartcube Scanner & Live Move Streamer (via Bleak)
# ==============================================================================

class BleSmartCubeDialog(tk.Toplevel):
    KNOWN_PREFIXES = ("gan", "gi", "gocube", "moyu", "qiyi", "mhc", "xmd", "rubik", "cube")

    def __init__(self, parent, app):
        super().__init__(parent)
        self.title("Live Bluetooth Smartcube (BLE via Bleak)")
        self.transient(parent)
        self.app = app
        sc = app.get_active_scheme()
        self.configure(bg=sc["bg"])

        self._devices = []
        self._stop_event = None
        self._worker = None
        self._start_ts = None

        main = ttk.Frame(self, padding=12)
        main.pack(fill=tk.BOTH, expand=True)

        if not HAS_BLEAK:
            ttk.Label(
                main,
                text="The 'bleak' package is not installed.\nInstall with: py -m pip install bleak\n\nOnce installed, you can scan for BLE smartcubes and stream plaintext/UART moves live.",
                foreground="#DC2626",
                wraplength=600,
            ).pack(anchor="w", pady=(0, 8))

        top = ttk.Frame(main)
        top.pack(fill=tk.X, pady=(0, 8))
        self.scan_btn = ttk.Button(top, text="Scan Nearby BLE Cubes (5s)", command=self._start_scan, **boot_kw("primary"))
        self.scan_btn.pack(side=tk.LEFT)
        self.conn_btn = ttk.Button(top, text="Connect & Listen", command=self._connect_selected, state=tk.DISABLED, **boot_kw("success"))
        self.conn_btn.pack(side=tk.LEFT, padx=6)
        self.disc_btn = ttk.Button(top, text="Disconnect", command=self._disconnect, state=tk.DISABLED, **boot_kw("danger"))
        self.disc_btn.pack(side=tk.LEFT)

        self.status_var = tk.StringVar(value="Idle — click Scan to search for BLE smartcubes." if HAS_BLEAK else "Bleak not installed.")
        ttk.Label(top, textvariable=self.status_var).pack(side=tk.RIGHT)

        cols = ("name", "addr", "hint")
        self.tree = std_ttk.Treeview(main, columns=cols, show="headings", height=7)
        self.tree.heading("name", text="Device Name")
        self.tree.heading("addr", text="Address / UUID")
        self.tree.heading("hint", text="Match")
        self.tree.column("name", width=220)
        self.tree.column("addr", width=260)
        self.tree.column("hint", width=120, anchor="center")
        self.tree.pack(fill=tk.X, pady=(0, 8))
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self.conn_btn.config(state=tk.NORMAL if self.tree.selection() and HAS_BLEAK else tk.DISABLED))

        ttk.Label(main, text="Live Packet / Move Stream Log:").pack(anchor="w")
        self.log_txt = tk.Text(
            main, height=8, wrap=tk.WORD, font=("Consolas", 9),
            bg=sc["input_bg"], fg=sc["input_fg"], relief=tk.SOLID, bd=1,
        )
        self.log_txt.pack(fill=tk.BOTH, expand=True, pady=(2, 8))
        self.log_txt.config(state=tk.DISABLED)

        bottom = ttk.Frame(main)
        bottom.pack(fill=tk.X)
        ttk.Button(bottom, text="Clear Log", command=self._clear_log).pack(side=tk.LEFT)
        ttk.Button(bottom, text="Close", command=self._on_close).pack(side=tk.RIGHT)

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        if not HAS_BLEAK:
            self.scan_btn.config(state=tk.DISABLED)
        center_window_on_parent(self, app.root, 680, 470)

    def _log(self, msg):
        if not self.winfo_exists():
            return
        self.log_txt.config(state=tk.NORMAL)
        self.log_txt.insert(tk.END, msg + "\n")
        self.log_txt.see(tk.END)
        self.log_txt.config(state=tk.DISABLED)

    def _clear_log(self):
        self.log_txt.config(state=tk.NORMAL)
        self.log_txt.delete("1.0", tk.END)
        self.log_txt.config(state=tk.DISABLED)

    def _start_scan(self):
        if not HAS_BLEAK:
            return
        self.scan_btn.config(state=tk.DISABLED)
        self.status_var.set("Scanning BLE (5s)...")
        self._log("[BLE] Scanning for nearby devices...")

        def _worker():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                devs = loop.run_until_complete(BleakScanner.discover(timeout=5.0))
                self.app.root.after(0, lambda d=devs: self._on_scan_done(d, None))
            except Exception as exc:
                self.app.root.after(0, lambda e=str(exc): self._on_scan_done([], e))
            finally:
                loop.close()

        threading.Thread(target=_worker, daemon=True).start()

    def _on_scan_done(self, devices, err):
        if not self.winfo_exists():
            return
        self.scan_btn.config(state=tk.NORMAL)
        if err:
            self.status_var.set("Scan error")
            self._log(f"[BLE Error] {err}")
            return

        self.tree.delete(*self.tree.get_children())
        self._devices = sorted(
            devices,
            key=lambda d: (0 if any(p in (d.name or "").lower() for p in self.KNOWN_PREFIXES) else 1, (d.name or "zzz").lower()),
        )
        for i, d in enumerate(self._devices):
            name = d.name or "(Unnamed)"
            is_cube = any(p in name.lower() for p in self.KNOWN_PREFIXES)
            self.tree.insert("", tk.END, iid=str(i), values=(name, d.address, "Likely Cube" if is_cube else "BLE Device"))
        self.status_var.set(f"Found {len(self._devices)} device(s).")
        self._log(f"[BLE] Found {len(self._devices)} device(s).")

    def _connect_selected(self):
        sel = self.tree.selection()
        if not sel or not HAS_BLEAK:
            return
        dev = self._devices[int(sel[0])]
        self._disconnect()
        self._stop_event = threading.Event()
        self._start_ts = time.perf_counter()
        self.conn_btn.config(state=tk.DISABLED)
        self.disc_btn.config(state=tk.NORMAL)
        self.status_var.set(f"Connecting to {dev.name or dev.address}...")
        self._log(f"[BLE] Connecting to {dev.name or dev.address} ({dev.address})...")

        def _ble_runner():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(self._ble_listen_loop(dev.address))
            except Exception as exc:
                self.app.root.after(0, lambda e=str(exc): self._log(f"[BLE Error] {e}"))
            finally:
                loop.close()
                self.app.root.after(0, self._on_disconnected_ui)

        self._worker = threading.Thread(target=_ble_runner, daemon=True)
        self._worker.start()

    async def _ble_listen_loop(self, address):
        def _on_notify(sender, data):
            hex_str = data.hex(" ")
            text = data.decode("utf-8", errors="ignore").strip()
            elapsed_ms = int((time.perf_counter() - self._start_ts) * 1000)
            self.app.root.after(0, lambda: self._log(f"[{elapsed_ms}ms | {sender}] hex={hex_str}" + (f" | txt={text!r}" if text else "")))
            if text:
                toks, inv = parse_algorithm_line(text, puzzle=self.app.puzzle_var.get())
                if toks and not inv:
                    for b, m in toks:
                        self.app.root.after(0, lambda mv=f"{b}{m}", ts=elapsed_ms: self.app.ingest_live_ble_move(mv, ts))

        async with BleakClient(address) as client:
            self.app.root.after(0, lambda: self.status_var.set("Connected — listening for moves"))
            sub_count = 0
            for svc in client.services:
                for char in svc.characteristics:
                    if "notify" in char.properties:
                        try:
                            await client.start_notify(char.uuid, _on_notify)
                            sub_count += 1
                        except Exception:
                            pass
            self.app.root.after(0, lambda n=sub_count: self._log(f"[BLE] Subscribed to {n} notify characteristic(s)."))
            while not self._stop_event.is_set() and client.is_connected:
                await asyncio.sleep(0.1)

    def _on_disconnected_ui(self):
        if self.winfo_exists():
            self.status_var.set("Disconnected")
            self.conn_btn.config(state=tk.NORMAL if self.tree.selection() else tk.DISABLED)
            self.disc_btn.config(state=tk.DISABLED)

    def _disconnect(self):
        if self._stop_event is not None:
            self._stop_event.set()

    def _on_close(self):
        self._disconnect()
        self.destroy()


# ==============================================================================
# Fancy Font & Text Styling Popup Window (UI Font & Algorithm Font)
# ==============================================================================

class FontDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.title("Fonts & Text Styling")
        self.transient(parent)
        self.grab_set()
        self.app = app
        self.sc = app.get_active_scheme()
        self.configure(bg=self.sc["bg"])

        self._orig_snapshot = {
            k: app.settings[k]
            for k in (
                "ui_font", "ui_size", "ui_bold", "ui_italic", "ui_underline", "ui_overstrike",
                "mono_font", "mono_size", "mono_bold", "mono_italic", "mono_underline", "mono_overstrike",
            )
        }
        self._all_families = sorted(
            {f for f in tkfont.families(self) if f and not f.startswith("@")},
            key=str.lower,
        )
        self._tab_state = {}

        outer = ttk.Frame(self, padding=12)
        outer.pack(fill=tk.BOTH, expand=True)

        nb = ttk.Notebook(outer)
        nb.pack(fill=tk.BOTH, expand=True)

        ui_tab = ttk.Frame(nb, padding=10)
        alg_tab = ttk.Frame(nb, padding=10)
        nb.add(ui_tab, text="UI Font (Menus, Labels & Buttons)")
        nb.add(alg_tab, text="Algorithm Font (Notation, Playback & Outputs)")

        self._build_font_tab(
            ui_tab, "ui",
            sample_text="Front: Green (F)  |  Top: White (U)  •  1. Puzzle & Reference",
        )
        self._build_font_tab(
            alg_tab, "mono",
            sample_text="R U R' U'  R' F R2 U' R' U' R U R' F'  •  M2 U M2 U2 M2 U M2",
        )

        btns = ttk.Frame(outer, padding=(0, 10, 0, 0))
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Reset Defaults", command=self._reset_defaults, **boot_kw("secondary")).pack(side=tk.LEFT)
        ttk.Button(btns, text="Cancel", command=self._on_cancel, **boot_kw("secondary")).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btns, text="OK", command=self._on_ok, **boot_kw("primary")).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btns, text="Apply Live", command=self._apply_live, **boot_kw("info outline")).pack(side=tk.RIGHT)

        center_window_on_parent(self, app.root, 680, 520)

    def _build_font_tab(self, parent, prefix, sample_text):
        s = self.app.settings
        sc = self.sc

        family_var = tk.StringVar(value=s[f"{prefix}_font"])
        size_var = tk.IntVar(value=int(s[f"{prefix}_size"]))
        bold_var = tk.BooleanVar(value=bool(s[f"{prefix}_bold"]))
        italic_var = tk.BooleanVar(value=bool(s[f"{prefix}_italic"]))
        under_var = tk.BooleanVar(value=bool(s[f"{prefix}_underline"]))
        over_var = tk.BooleanVar(value=bool(s[f"{prefix}_overstrike"]))
        filter_var = tk.StringVar()
        mono_only_var = tk.BooleanVar(value=False)

        top = ttk.Frame(parent)
        top.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(top, text="Search Font:").pack(side=tk.LEFT)
        ttk.Entry(top, textvariable=filter_var, width=24).pack(side=tk.LEFT, padx=(6, 12))
        ttk.Checkbutton(
            top,
            text="Monospace Only",
            variable=mono_only_var,
            command=lambda p=prefix: self._populate_family_list(p),
        ).pack(side=tk.LEFT)

        mid = ttk.Frame(parent)
        mid.pack(fill=tk.BOTH, expand=True)

        fam_frame = ttk.LabelFrame(mid, text="Font Family", padding=6)
        fam_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))
        fam_scroll = ttk.Scrollbar(fam_frame, orient=tk.VERTICAL)
        fam_lb = tk.Listbox(
            fam_frame, exportselection=False, yscrollcommand=fam_scroll.set,
            bg=sc["input_bg"], fg=sc["input_fg"],
            selectbackground=sc["accent"], selectforeground="#FFFFFF",
            highlightbackground=sc["border"], relief=tk.SOLID, bd=1,
        )
        fam_scroll.config(command=fam_lb.yview)
        fam_lb.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        fam_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        sz_frame = ttk.LabelFrame(mid, text="Size", padding=6)
        sz_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        sz_spin = ttk.Spinbox(sz_frame, from_=7, to=28, textvariable=size_var, width=6, command=lambda p=prefix: self._update_preview(p))
        sz_spin.pack(fill=tk.X, pady=(0, 6))
        sz_spin.bind("<Return>", lambda _e, p=prefix: self._update_preview(p))
        sz_spin.bind("<FocusOut>", lambda _e, p=prefix: self._update_preview(p))

        sz_scroll = ttk.Scrollbar(sz_frame, orient=tk.VERTICAL)
        sz_lb = tk.Listbox(
            sz_frame, width=6, exportselection=False, yscrollcommand=sz_scroll.set,
            bg=sc["input_bg"], fg=sc["input_fg"],
            selectbackground=sc["accent"], selectforeground="#FFFFFF",
            highlightbackground=sc["border"], relief=tk.SOLID, bd=1,
        )
        sz_scroll.config(command=sz_lb.yview)
        for sz in FONT_SIZES:
            sz_lb.insert(tk.END, str(sz))
        sz_lb.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sz_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        eff_frame = ttk.LabelFrame(mid, text="Style & Effects", padding=8)
        eff_frame.pack(side=tk.LEFT, fill=tk.Y)
        for text, var in [
            ("Bold", bold_var),
            ("Italic", italic_var),
            ("Underline", under_var),
            ("Strikethrough (Overstrike)", over_var),
        ]:
            ttk.Checkbutton(
                eff_frame, text=text, variable=var,
                command=lambda p=prefix: self._update_preview(p),
            ).pack(anchor="w", pady=4)

        prev_frame = ttk.LabelFrame(parent, text="Live Sample Preview", padding=8)
        prev_frame.pack(fill=tk.X, pady=(8, 0))
        prev_lbl = tk.Label(
            prev_frame, text=sample_text, height=2, anchor="w", padx=8, pady=6,
            bg=sc["input_bg"], fg=sc["input_fg"],
            highlightbackground=sc["border"], highlightthickness=1,
        )
        prev_lbl.pack(fill=tk.X)

        self._tab_state[prefix] = {
            "family": family_var, "size": size_var,
            "bold": bold_var, "italic": italic_var,
            "underline": under_var, "overstrike": over_var,
            "filter": filter_var, "mono_only": mono_only_var,
            "fam_lb": fam_lb, "sz_lb": sz_lb, "prev_lbl": prev_lbl,
            "visible_families": [],
        }

        fam_lb.bind("<<ListboxSelect>>", lambda _e, p=prefix: self._on_family_select(p))
        sz_lb.bind("<<ListboxSelect>>", lambda _e, p=prefix: self._on_size_select(p))
        filter_var.trace_add("write", lambda *_a, p=prefix: self._populate_family_list(p))

        self._populate_family_list(prefix)
        self._sync_size_listbox(prefix)
        self._update_preview(prefix)

    def _get_fixed_fonts(self):
        cache = getattr(self.app, "_fixed_fonts_cache", None)
        if cache is None:
            fixed = set()
            for fam in self._all_families:
                try:
                    if tkfont.Font(self, family=fam, size=10).metrics("fixed"):
                        fixed.add(fam)
                except Exception:
                    pass
            self.app._fixed_fonts_cache = fixed
            cache = fixed
        return cache

    def _populate_family_list(self, prefix):
        st = self._tab_state[prefix]
        query = st["filter"].get().strip().lower()
        mono_only = st["mono_only"].get()
        fixed_set = self._get_fixed_fonts() if mono_only else None

        vis = [
            fam for fam in self._all_families
            if (not query or query in fam.lower()) and (not mono_only or fam in fixed_set)
        ]
        st["visible_families"] = vis
        lb = st["fam_lb"]
        lb.delete(0, tk.END)
        for fam in vis:
            lb.insert(tk.END, fam)

        cur = st["family"].get()
        if cur in vis:
            idx = vis.index(cur)
            lb.selection_set(idx)
            lb.see(idx)

    def _sync_size_listbox(self, prefix):
        st = self._tab_state[prefix]
        lb = st["sz_lb"]
        lb.selection_clear(0, tk.END)
        try:
            cur = int(st["size"].get())
        except Exception:
            cur = 9
        if cur in FONT_SIZES:
            idx = FONT_SIZES.index(cur)
            lb.selection_set(idx)
            lb.see(idx)

    def _on_family_select(self, prefix):
        st = self._tab_state[prefix]
        sel = st["fam_lb"].curselection()
        if sel:
            st["family"].set(st["visible_families"][sel[0]])
            self._update_preview(prefix)

    def _on_size_select(self, prefix):
        st = self._tab_state[prefix]
        sel = st["sz_lb"].curselection()
        if sel:
            st["size"].set(FONT_SIZES[sel[0]])
            self._update_preview(prefix)

    def _update_preview(self, prefix):
        st = self._tab_state[prefix]
        try:
            sz = max(7, min(28, int(st["size"].get())))
        except Exception:
            sz = 9
        self._sync_size_listbox(prefix)
        fnt = build_font_tuple(
            st["family"].get(), sz,
            st["bold"].get(), st["italic"].get(),
            st["underline"].get(), st["overstrike"].get(),
        )
        st["prev_lbl"].configure(font=fnt)

    def _write_to_settings(self):
        s = self.app.settings
        for prefix in ("ui", "mono"):
            st = self._tab_state[prefix]
            try:
                sz = max(7, min(28, int(st["size"].get())))
            except Exception:
                sz = 9
            s[f"{prefix}_font"] = st["family"].get()
            s[f"{prefix}_size"] = sz
            s[f"{prefix}_bold"] = st["bold"].get()
            s[f"{prefix}_italic"] = st["italic"].get()
            s[f"{prefix}_underline"] = st["underline"].get()
            s[f"{prefix}_overstrike"] = st["overstrike"].get()

    def _apply_live(self):
        self._write_to_settings()
        self.app._apply_text_fonts()

    def _reset_defaults(self):
        defaults = {"ui": ("Segoe UI", 9), "mono": ("Consolas", 9)}
        for prefix, (fam, sz) in defaults.items():
            st = self._tab_state[prefix]
            st["family"].set(fam if fam in self._all_families else (self._all_families[0] if self._all_families else fam))
            st["size"].set(sz)
            st["bold"].set(False)
            st["italic"].set(False)
            st["underline"].set(False)
            st["overstrike"].set(False)
            st["filter"].set("")
            st["mono_only"].set(False)
            self._populate_family_list(prefix)
            self._update_preview(prefix)
        self._apply_live()

    def _on_ok(self):
        self._apply_live()
        self.destroy()

    def _on_cancel(self):
        self.app.settings.update(self._orig_snapshot)
        self.app._apply_text_fonts()
        self.destroy()

# ==============================================================================
# Upgraded Color Picker Dialog (NumPy-Accelerated SV Gradient + 16 Swatches)
# ==============================================================================

class ColorPickerDialog(tk.Toplevel):
    def __init__(self, parent, app, initial_hex="#FFFFFF", title="Pick Color", allow_no_color=False, bg_match_hex="#161822"):
        super().__init__(parent)
        self.title(title)
        self.transient(parent)
        self.grab_set()
        self.app = app
        self.result = None
        self.allow_no_color = allow_no_color
        self.bg_match_hex = normalize_hex(bg_match_hex) or "#161822"

        sc = app.get_active_scheme()
        self.configure(bg=sc["bg"])

        r, g, b = hex_to_rgb(initial_hex)
        h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        self.h, self.s, self.v = h, s, v
        self._syncing = False
        self._more_open = False
        self._sv_cache_key = None
        self._sv_img = None

        mw = max(900, app.root.winfo_width())
        mh = max(640, app.root.winfo_height())
        self.sv_size = max(210, min(280, int(min(mw, mh) * 0.30)))

        main = ttk.Frame(self, padding=14)
        main.pack(fill=tk.BOTH, expand=True)

        # 1) 16-Swatch Standard Palette
        pal_box = ttk.LabelFrame(main, text="Standard 16-Colour Palette", padding=10)
        pal_box.pack(fill=tk.X, pady=(0, 8))

        sw_grid = ttk.Frame(pal_box)
        sw_grid.pack()
        for idx, (_cname, chex) in enumerate(SWATCH_16):
            row, col = divmod(idx, 8)
            sw = tk.Canvas(
                sw_grid, width=26, height=26, bg=chex,
                highlightthickness=1, highlightbackground=sc["border"], bd=0, cursor="hand2",
            )
            sw.grid(row=row, column=col, padx=4, pady=4)
            sw.bind("<Button-1>", lambda _e, hx=chex: self._select_swatch(hx))

        # 2) 8 Custom Saved Colour Squares
        cust_box = ttk.LabelFrame(main, text="Saved Custom Colours (Click to select, Right-Click or Save Current)", padding=10)
        cust_box.pack(fill=tk.X, pady=(0, 8))

        cust_row = ttk.Frame(cust_box)
        cust_row.pack(fill=tk.X)
        self.custom_swatches = app.settings.setdefault(
            "custom_swatches",
            ["#1E293B", "#334155", "#0EA5E9", "#10B981", "#F59E0B", "#E11D48", "#8B5CF6", "#F8FAFC"],
        )
        self.cust_canvases = []
        for i in range(8):
            hx = normalize_hex(self.custom_swatches[i]) if i < len(self.custom_swatches) else None
            hx = hx or "#808080"
            c = tk.Canvas(
                cust_row, width=26, height=26, bg=hx,
                highlightthickness=1, highlightbackground=sc["border"], bd=0, cursor="hand2",
            )
            c.pack(side=tk.LEFT, padx=4)
            c.bind("<Button-1>", lambda _e, idx=i: self._select_swatch(self.custom_swatches[idx]))
            c.bind("<Button-3>", lambda _e, idx=i: self._save_to_custom_slot(idx))
            self.cust_canvases.append(c)

        self.slot_var = tk.IntVar(value=1)
        ttk.Label(cust_row, text="Slot:").pack(side=tk.LEFT, padx=(10, 2))
        ttk.Spinbox(cust_row, from_=1, to=8, textvariable=self.slot_var, width=3).pack(side=tk.LEFT)
        ttk.Button(cust_row, text="Save Current", command=lambda: self._save_to_custom_slot(self.slot_var.get() - 1), **boot_kw("secondary")).pack(side=tk.LEFT, padx=(6, 0))

        # 3) Preview + "No Colour" + "More Colours..."
        mid_row = ttk.Frame(main)
        mid_row.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(mid_row, text="Selected:").pack(side=tk.LEFT)
        self.preview_swatch = tk.Canvas(mid_row, width=70, height=26, bd=1, relief=tk.SOLID, highlightthickness=0)
        self.preview_swatch.pack(side=tk.LEFT, padx=(6, 8))
        self.hex_var = tk.StringVar()
        hex_top = ttk.Entry(mid_row, textvariable=self.hex_var, width=10, font=("Consolas", 10))
        hex_top.pack(side=tk.LEFT, padx=(0, 8))
        hex_top.bind("<Return>", lambda _e: self._from_manual("hex"))
        hex_top.bind("<FocusOut>", lambda _e: self._from_manual("hex"))

        if allow_no_color:
            ttk.Button(mid_row, text="No Colour (Match BG)", command=self._choose_no_color, **boot_kw("secondary")).pack(side=tk.LEFT, padx=(0, 8))

        self.more_btn = ttk.Button(mid_row, text="More Colours... ▾", command=self._toggle_more_colors, **boot_kw("info outline"))
        self.more_btn.pack(side=tk.RIGHT)

        # 4) Expandable High-Res HSV / RGB / HEX Panel
        self.adv_frame = ttk.LabelFrame(main, text="Custom Colour Picker (HSV / RGB / HEX)", padding=10)

        self.sv_canvas = tk.Canvas(self.adv_frame, width=self.sv_size, height=self.sv_size, bd=1, relief=tk.SOLID, highlightthickness=0)
        self.sv_canvas.pack(side=tk.LEFT)
        self.sv_canvas.bind("<Button-1>", self._on_sv_click)
        self.sv_canvas.bind("<B1-Motion>", self._on_sv_click)

        self.hue_w = 26
        self.hue_canvas = tk.Canvas(self.adv_frame, width=self.hue_w, height=self.sv_size, bd=1, relief=tk.SOLID, highlightthickness=0)
        self.hue_canvas.pack(side=tk.LEFT, padx=(10, 14))
        self.hue_canvas.bind("<Button-1>", self._on_hue_click)
        self.hue_canvas.bind("<B1-Motion>", self._on_hue_click)

        ctrl = ttk.Frame(self.adv_frame)
        ctrl.pack(side=tk.LEFT, fill=tk.Y)

        self.r_var, self.g_var, self.b_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.hv_var, self.sv_var, self.vv_var = tk.StringVar(), tk.StringVar(), tk.StringVar()

        fields = [
            ("R (0–255):", self.r_var, "rgb"),
            ("G (0–255):", self.g_var, "rgb"),
            ("B (0–255):", self.b_var, "rgb"),
            ("H (0–360):", self.hv_var, "hsv"),
            ("S (0–100):", self.sv_var, "hsv"),
            ("V (0–100):", self.vv_var, "hsv"),
            ("HEX:",       self.hex_var, "hex"),
        ]
        for idx, (lbl, var, kind) in enumerate(fields):
            ttk.Label(ctrl, text=lbl, width=10).grid(row=idx, column=0, sticky="w", pady=3)
            ent = ttk.Entry(ctrl, textvariable=var, width=11, font=("Consolas", 10))
            ent.grid(row=idx, column=1, sticky="w", pady=3)
            ent.bind("<Return>", lambda _e, k=kind: self._from_manual(k))
            ent.bind("<FocusOut>", lambda _e, k=kind: self._from_manual(k))

        btns = ttk.Frame(main)
        btns.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(btns, text="Cancel", command=self.destroy, **boot_kw("secondary")).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btns, text="Apply Colour", command=self._on_ok, **boot_kw("primary")).pack(side=tk.RIGHT)

        self._draw_hue_bar()
        self._refresh_all()
        self._toggle_more_colors(force_open=True)
        center_window_on_parent(self, app.root)

    def _toggle_more_colors(self, force_open=None):
        self._more_open = (not self._more_open) if force_open is None else force_open
        if self._more_open:
            self.adv_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
            self.more_btn.config(text="Fewer Options ▴")
        else:
            self.adv_frame.pack_forget()
            self.more_btn.config(text="More Colours... ▾")
        center_window_on_parent(self, self.app.root)

    def _current_hex(self):
        r, g, b = colorsys.hsv_to_rgb(self.h, self.s, self.v)
        return rgb_to_hex((r * 255, g * 255, b * 255))

    def _select_swatch(self, hx):
        norm = normalize_hex(hx)
        if not norm:
            return
        r, g, b = hex_to_rgb(norm)
        self.h, self.s, self.v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        self._refresh_all()

    def _save_to_custom_slot(self, idx):
        if 0 <= idx < 8:
            hx = normalize_hex(self.hex_var.get()) or self._current_hex()
            self.custom_swatches[idx] = hx
            self.cust_canvases[idx].configure(bg=hx)
            self.app.save_settings()

    def _choose_no_color(self):
        self._select_swatch(self.bg_match_hex)

    def _draw_hue_bar(self):
        n = self.sv_size
        w = self.hue_w
        buf = bytearray(n * w * 3)
        pos = 0
        for y in range(n):
            hue = y / max(1, n - 1)
            r, g, b = colorsys.hsv_to_rgb(hue, 1.0, 1.0)
            ri, gi, bi = int(r * 255), int(g * 255), int(b * 255)
            buf[pos:pos + w * 3] = bytes((ri, gi, bi)) * w
            pos += w * 3
        raw_bytes = bytes(buf)
        if HAS_PILLOW:
            self._hue_img = ImageTk.PhotoImage(Image.frombytes("RGB", (w, n), raw_bytes))
        else:
            header = f"P6 {w} {n} 255\n".encode("ascii")
            self._hue_img = tk.PhotoImage(data=header + raw_bytes)
        self.hue_canvas.create_image(0, 0, anchor="nw", image=self._hue_img)

    def _draw_sv_square(self):
        n = self.sv_size
        cache_key = (round(self.h, 5), n)
        if cache_key != self._sv_cache_key:
            hr, hg, hb = colorsys.hsv_to_rgb(self.h, 1.0, 1.0)
            if HAS_NUMPY:
                s_arr = np.linspace(0.0, 1.0, n, dtype=np.float32)[None, :]
                v_arr = np.linspace(1.0, 0.0, n, dtype=np.float32)[:, None] * 255.0
                rgb = np.empty((n, n, 3), dtype=np.uint8)
                rgb[:, :, 0] = ((1.0 - s_arr + s_arr * hr) * v_arr).astype(np.uint8)
                rgb[:, :, 1] = ((1.0 - s_arr + s_arr * hg) * v_arr).astype(np.uint8)
                rgb[:, :, 2] = ((1.0 - s_arr + s_arr * hb) * v_arr).astype(np.uint8)
                raw_bytes = rgb.tobytes()
            else:
                inv_n = 1.0 / max(1, n - 1)
                buf = bytearray(n * n * 3)
                pos = 0
                sats = [x * inv_n for x in range(n)]
                for y in range(n):
                    val = (1.0 - y * inv_n) * 255.0
                    for sat in sats:
                        buf[pos] = int((1.0 - sat + sat * hr) * val)
                        buf[pos + 1] = int((1.0 - sat + sat * hg) * val)
                        buf[pos + 2] = int((1.0 - sat + sat * hb) * val)
                        pos += 3
                raw_bytes = bytes(buf)

            if HAS_PILLOW:
                self._sv_img = ImageTk.PhotoImage(Image.frombytes("RGB", (n, n), raw_bytes))
            else:
                header = f"P6 {n} {n} 255\n".encode("ascii")
                self._sv_img = tk.PhotoImage(data=header + raw_bytes)
            self._sv_cache_key = cache_key
            self.sv_canvas.delete("all")
            self.sv_canvas.create_image(0, 0, anchor="nw", image=self._sv_img, tags="bg")
            self.sv_canvas.create_oval(0, 0, 10, 10, outline="#FFFFFF", width=2, tags="cursor")

        cx = int(self.s * (n - 1))
        cy = int((1.0 - self.v) * (n - 1))
        ring = "#FFFFFF" if self.v < 0.55 else "#000000"
        self.sv_canvas.coords("cursor", cx - 5, cy - 5, cx + 5, cy + 5)
        self.sv_canvas.itemconfig("cursor", outline=ring)

    def _draw_hue_cursor(self):
        self.hue_canvas.delete("cursor")
        y = int(self.h * (self.sv_size - 1))
        self.hue_canvas.create_rectangle(0, y - 2, self.hue_w, y + 2, outline="#FFFFFF", width=2, tags="cursor")

    def _refresh_all(self):
        self._syncing = True
        r, g, b = colorsys.hsv_to_rgb(self.h, self.s, self.v)
        ri, gi, bi = int(round(r * 255)), int(round(g * 255)), int(round(b * 255))
        hx = rgb_to_hex((ri, gi, bi))
        self.r_var.set(str(ri))
        self.g_var.set(str(gi))
        self.b_var.set(str(bi))
        self.hv_var.set(str(int(round(self.h * 360))))
        self.sv_var.set(str(int(round(self.s * 100))))
        self.vv_var.set(str(int(round(self.v * 100))))
        self.hex_var.set(hx)
        self.preview_swatch.configure(bg=hx)
        self._draw_sv_square()
        self._draw_hue_cursor()
        self._syncing = False

    def _on_sv_click(self, event):
        n = self.sv_size
        self.s = max(0.0, min(1.0, event.x / max(1, n - 1)))
        self.v = max(0.0, min(1.0, 1.0 - event.y / max(1, n - 1)))
        self._refresh_all()

    def _on_hue_click(self, event):
        self.h = max(0.0, min(1.0, event.y / max(1, self.sv_size - 1)))
        self._refresh_all()

    def _from_manual(self, kind):
        if self._syncing:
            return
        try:
            if kind == "rgb":
                r = max(0, min(255, int(self.r_var.get()))) / 255.0
                g = max(0, min(255, int(self.g_var.get()))) / 255.0
                b = max(0, min(255, int(self.b_var.get()))) / 255.0
                self.h, self.s, self.v = colorsys.rgb_to_hsv(r, g, b)
            elif kind == "hsv":
                self.h = (max(0, min(360, float(self.hv_var.get()))) / 360.0) % 1.0
                self.s = max(0, min(100, float(self.sv_var.get()))) / 100.0
                self.v = max(0, min(100, float(self.vv_var.get()))) / 100.0
            elif kind == "hex":
                norm = normalize_hex(self.hex_var.get())
                if norm:
                    r, g, b = hex_to_rgb(norm)
                    self.h, self.s, self.v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            self._refresh_all()
        except Exception:
            pass

    def _on_ok(self):
        self.result = normalize_hex(self.hex_var.get()) or self._current_hex()
        self.destroy()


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
        self.tree = std_ttk.Treeview(main, columns=cols, show="headings", height=12)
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

        bt_box = ttk.LabelFrame(main, text="Optional: Paste / Override Bluetooth Solve Moves (with or without @ms)", padding=6)
        bt_box.pack(fill=tk.X, pady=(8, 6))
        self.bt_entry = ttk.Entry(bt_box, font=("Consolas", 9))
        self.bt_entry.pack(fill=tk.X)

        self.mode_var = tk.StringVar(value="solve")
        mode_row = ttk.Frame(main)
        mode_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Radiobutton(mode_row, text="Apply Scramble as Start & Play Bluetooth Solution", variable=self.mode_var, value="solve").pack(side=tk.LEFT, padx=(0, 12))
        ttk.Radiobutton(mode_row, text="Play Scramble Only (from Solved)", variable=self.mode_var, value="scramble_only").pack(side=tk.LEFT)

        btns = ttk.Frame(main)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Cancel", command=self.destroy, **boot_kw("secondary")).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btns, text="Load into Playback", command=self._on_load, **boot_kw("primary")).pack(side=tk.RIGHT)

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
# Preferences Window (Files + Performance & Viewport Options)
# ==============================================================================

class PreferencesDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.title("Preferences — Files, Performance & Viewport")
        self.transient(parent)
        self.grab_set()
        self.app = app
        self.configure(bg=app.get_active_scheme()["bg"])

        nb = std_ttk.Notebook(self, padding=8)
        nb.pack(fill=tk.BOTH, expand=True)

        self.tab_files = ttk.Frame(nb, padding=12)
        self.tab_perf = ttk.Frame(nb, padding=12)
        nb.add(self.tab_files, text="Files & Storage")
        nb.add(self.tab_perf, text="Performance & Viewport")

        self._build_files_tab()
        self._build_perf_tab()

        bottom = ttk.Frame(self, padding=(10, 0, 10, 10))
        bottom.pack(fill=tk.X)
        ttk.Button(bottom, text="Close", command=self.destroy, **boot_kw("secondary")).pack(side=tk.RIGHT)

        center_window_on_parent(self, app.root, 680, 500)

    def _build_files_tab(self):
        f = self.tab_files
        ttk.Label(f, text="Saved Algorithms Folder:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        dir_row = ttk.Frame(f)
        dir_row.pack(fill=tk.X, pady=(4, 12))
        self.dir_var = tk.StringVar(value=self.app.settings["alg_dir"])
        ttk.Entry(dir_row, textvariable=self.dir_var, state="readonly").pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(dir_row, text="Browse Folder...", command=self._choose_alg_dir, **boot_kw("secondary")).pack(side=tk.RIGHT, padx=(6, 0))

        ttk.Label(f, text="Default Algorithm Library File Format:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        self.fmt_var = tk.StringVar(value=self.app.settings["alg_format"])
        fmts = [
            ("JSON (.json) — Recommended (preserves categories & multi-line)", "json"),
            ("Plain Text (.txt) — Human-readable blocks", "txt"),
            ("CSV (.csv) — Excel / Google Sheets compatible", "csv"),
            ("Markdown (.md) — Formatted notes", "md"),
        ]
        for label, val in fmts:
            ttk.Radiobutton(f, text=label, variable=self.fmt_var, value=val, command=self._save_file_prefs).pack(anchor="w", pady=2)

        self.file_note_var = tk.StringVar(value=f"Active library path: {self.app.get_library_filepath()}")
        ttk.Label(f, textvariable=self.file_note_var, wraplength=620).pack(anchor="w", pady=(14, 0))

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
            else:
                self.app.save_custom_library()
        else:
            self.app.settings["alg_dir"] = new_dir
            self.app.settings["alg_format"] = new_fmt
            self.app.save_settings()
            self.app.save_custom_library()

        self.file_note_var.set(f"Active library path: {self.app.get_library_filepath()}")
        return True

    def _build_perf_tab(self):
        p = self.tab_perf
        perf = self.app.settings

        gif_box = ttk.LabelFrame(p, text="Animated GIF & Big-Cube Performance", padding=10)
        gif_box.pack(fill=tk.X, pady=(0, 10))

        self.auto_hide_var = tk.BooleanVar(value=perf.get("auto_hide_rear_big_gif", True))
        ttk.Checkbutton(
            gif_box,
            text="Auto-hide Rear View on 5x5–7x7 cubes when Animated GIF skins are active",
            variable=self.auto_hide_var,
            command=self._save_perf,
        ).pack(anchor="w", pady=2)

        self.pause_drag_var = tk.BooleanVar(value=perf.get("pause_gifs_on_drag", True))
        ttk.Checkbutton(
            gif_box,
            text="Pause Animated GIFs while dragging cube or turning layers (keeps orbiting smooth)",
            variable=self.pause_drag_var,
            command=self._save_perf,
        ).pack(anchor="w", pady=2)

        row_res = ttk.Frame(gif_box)
        row_res.pack(fill=tk.X, pady=(6, 2))
        ttk.Label(row_res, text="GIF Frame Resolution:").pack(side=tk.LEFT)
        self.gif_res_var = tk.IntVar(value=perf.get("gif_res", 512))
        for res_val, lbl in [(256, "256x256 (Fast)"), (512, "512x512 (Balanced)"), (1024, "1024x1024 (Max RAM)")]:
            ttk.Radiobutton(row_res, text=lbl, variable=self.gif_res_var, value=res_val, command=self._save_gif_res).pack(side=tk.LEFT, padx=8)

        row_fps = ttk.Frame(gif_box)
        row_fps.pack(fill=tk.X, pady=(4, 2))
        ttk.Label(row_fps, text="GIF Frame Rate Cap:").pack(side=tk.LEFT)
        self.gif_fps_var = tk.IntVar(value=perf.get("gif_fps", 20))
        for fps_val, lbl in [(12, "12 FPS (Eco)"), (20, "20 FPS (Smooth)"), (30, "30 FPS (Max)")]:
            ttk.Radiobutton(row_fps, text=lbl, variable=self.gif_fps_var, value=fps_val, command=self._save_perf).pack(side=tk.LEFT, padx=8)

        vp_box = ttk.LabelFrame(p, text="3D Viewport & Animation Behavior", padding=10)
        vp_box.pack(fill=tk.X)

        r_anim = ttk.Frame(vp_box)
        r_anim.pack(fill=tk.X, pady=3)
        ttk.Label(r_anim, text="Move Animation Mode:").pack(side=tk.LEFT)
        self.anim_mode_var = tk.StringVar(value=perf.get("anim_mode", "smooth"))
        for val, lbl in [("smooth", "Smooth (60 FPS)"), ("balanced", "Balanced (30 FPS)"), ("instant", "Instant Snap")]:
            ttk.Radiobutton(r_anim, text=lbl, variable=self.anim_mode_var, value=val, command=self._save_perf).pack(side=tk.LEFT, padx=8)

        r_persp = ttk.Frame(vp_box)
        r_persp.pack(fill=tk.X, pady=3)
        ttk.Label(r_persp, text="3D Perspective Strength:").pack(side=tk.LEFT)
        self.persp_var = tk.StringVar(value=perf.get("perspective", "normal"))
        for val, lbl in [("low", "Low / Near-Flat"), ("normal", "Normal"), ("strong", "Strong 3D")]:
            ttk.Radiobutton(r_persp, text=lbl, variable=self.persp_var, value=val, command=self._save_perf).pack(side=tk.LEFT, padx=8)

        r_sens = ttk.Frame(vp_box)
        r_sens.pack(fill=tk.X, pady=4)
        ttk.Label(r_sens, text="Mouse Drag Sensitivity:").pack(side=tk.LEFT)
        self.sens_var = tk.DoubleVar(value=perf.get("mouse_sens", 1.0))
        std_ttk.Scale(r_sens, from_=0.4, to=2.0, variable=self.sens_var, length=180, command=lambda _v: self._save_perf()).pack(side=tk.LEFT, padx=8)

    def _save_gif_res(self):
        new_res = self.gif_res_var.get()
        if self.app.skins.gif_res != new_res:
            self.app.skins.gif_res = new_res
            self.app.skins.reload_all()
        self._save_perf()

    def _save_perf(self):
        s = self.app.settings
        s["auto_hide_rear_big_gif"] = self.auto_hide_var.get()
        s["pause_gifs_on_drag"] = self.pause_drag_var.get()
        s["gif_res"] = self.gif_res_var.get()
        s["gif_fps"] = self.gif_fps_var.get()
        s["anim_mode"] = self.anim_mode_var.get()
        s["perspective"] = self.persp_var.get()
        s["mouse_sens"] = round(self.sens_var.get(), 2)
        self.app.save_settings()
        self.app._render_cubes()


# ==============================================================================
# Standalone Appearance & Color Schemes Window (Includes ttkbootstrap Themes)
# ==============================================================================

class AppearanceDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.title("Appearance & Colour Schemes")
        self.transient(parent)
        self.grab_set()
        self.app = app
        self.configure(bg=app.get_active_scheme()["bg"])

        t = ttk.Frame(self, padding=12)
        t.pack(fill=tk.BOTH, expand=True)

        all_names = app.all_scheme_names()
        mode_box = ttk.LabelFrame(t, text="Ctrl+D Light / Dark Mode Assignments", padding=8)
        mode_box.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(mode_box, text="Light Mode Scheme:").grid(row=0, column=0, sticky="w")
        self.light_combo = ttk.Combobox(mode_box, values=all_names, state="readonly", width=26)
        self.light_combo.set(app.settings["light_scheme"])
        self.light_combo.grid(row=0, column=1, padx=8, pady=2)
        self.light_combo.bind("<<ComboboxSelected>>", self._on_mode_scheme_changed)

        ttk.Label(mode_box, text="Dark Mode Scheme:").grid(row=1, column=0, sticky="w")
        self.dark_combo = ttk.Combobox(mode_box, values=all_names, state="readonly", width=26)
        self.dark_combo.set(app.settings["dark_scheme"])
        self.dark_combo.grid(row=1, column=1, padx=8, pady=2)
        self.dark_combo.bind("<<ComboboxSelected>>", self._on_mode_scheme_changed)

        ttk.Button(mode_box, text="Toggle Light/Dark (Ctrl+D)", command=app.toggle_light_dark, **boot_kw("info outline")).grid(row=0, column=2, rowspan=2, padx=6)
        ttk.Button(mode_box, text="Reset Safe Defaults", command=self._reset_safe_schemes, **boot_kw("warning outline")).grid(row=0, column=3, rowspan=2)

        ed_box = ttk.LabelFrame(t, text="Interactive Colour Scheme Editor", padding=8)
        ed_box.pack(fill=tk.BOTH, expand=True)

        top_ed = ttk.Frame(ed_box)
        top_ed.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(top_ed, text="Base / Edit Scheme:").pack(side=tk.LEFT)
        self.edit_scheme_combo = ttk.Combobox(top_ed, values=all_names, state="readonly", width=26)
        self.edit_scheme_combo.set(app.current_scheme_name())
        self.edit_scheme_combo.pack(side=tk.LEFT, padx=6)
        self.edit_scheme_combo.bind("<<ComboboxSelected>>", self._load_scheme_into_editor)

        ttk.Button(top_ed, text="Preview Live", command=self._preview_editor_scheme, **boot_kw("info outline")).pack(side=tk.LEFT, padx=4)
        ttk.Button(top_ed, text="Delete Custom", command=self._delete_custom_scheme, **boot_kw("danger outline")).pack(side=tk.RIGHT)

        self.ed_colors = {}
        self.ed_swatches = {}
        color_keys = [
            ("bg",       "Window Background",     False),
            ("panel",    "Panel / Box Surface",   True),
            ("fg",       "Main Text Colour",      False),
            ("input_bg", "Text Field Background", True),
            ("input_fg", "Text Field Text",       False),
            ("border",   "Borders & Dividers",    True),
            ("accent",   "Accent / Highlight",    False),
        ]
        grid = ttk.Frame(ed_box)
        grid.pack(fill=tk.X)
        for row_idx, (ckey, label, allow_none) in enumerate(color_keys):
            ttk.Label(grid, text=label, width=22).grid(row=row_idx, column=0, sticky="w", pady=3)
            var = tk.StringVar()
            self.ed_colors[ckey] = var
            ttk.Entry(grid, textvariable=var, width=11, font=("Consolas", 9)).grid(row=row_idx, column=1, padx=4)
            sw = tk.Canvas(grid, width=38, height=20, bd=1, relief=tk.SOLID, highlightthickness=0)
            sw.grid(row=row_idx, column=2, padx=4)
            self.ed_swatches[ckey] = sw
            ttk.Button(
                grid, text="Pick Colour...",
                command=lambda k=ckey, an=allow_none: self._pick_color_for(k, an),
                **boot_kw("secondary"),
            ).grid(row=row_idx, column=3, padx=4)

        save_row = ttk.Frame(ed_box)
        save_row.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(save_row, text="Save As Name:").pack(side=tk.LEFT)
        self.new_scheme_name = tk.StringVar()
        ttk.Entry(save_row, textvariable=self.new_scheme_name, width=22).pack(side=tk.LEFT, padx=6)
        self.new_scheme_mode = tk.StringVar(value="dark")
        ttk.Radiobutton(save_row, text="Dark", variable=self.new_scheme_mode, value="dark").pack(side=tk.LEFT)
        ttk.Radiobutton(save_row, text="Light", variable=self.new_scheme_mode, value="light").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(save_row, text="Save Custom Scheme", command=self._save_custom_scheme, **boot_kw("primary")).pack(side=tk.LEFT)

        ttk.Button(t, text="Close", command=self.destroy, **boot_kw("secondary")).pack(anchor="e", pady=(10, 0))

        self._load_scheme_into_editor()
        center_window_on_parent(self, app.root, 740, 520)

    def _on_mode_scheme_changed(self, _e=None):
        self.app.settings["light_scheme"] = self.light_combo.get()
        self.app.settings["dark_scheme"] = self.dark_combo.get()
        self.app.light_scheme_menu_var.set(self.light_combo.get())
        self.app.dark_scheme_menu_var.set(self.dark_combo.get())
        self.app.save_settings()
        self.app.apply_active_theme()

    def _reset_safe_schemes(self):
        self.app.emergency_safe_theme()
        self.light_combo.set(self.app.settings["light_scheme"])
        self.dark_combo.set(self.app.settings["dark_scheme"])
        self._load_scheme_into_editor()

    def _load_scheme_into_editor(self, _e=None):
        name = self.edit_scheme_combo.get()
        scheme = self.app.get_scheme(name)
        for k, var in self.ed_colors.items():
            var.set(scheme[k])
            self.ed_swatches[k].configure(bg=scheme[k])
        self.new_scheme_mode.set(scheme.get("mode", "dark"))
        if name not in BUILTIN_SCHEMES and not name.startswith("Bootstrap: "):
            self.new_scheme_name.set(name)

    def _pick_color_for(self, key, allow_none):
        dlg = ColorPickerDialog(
            self, self.app,
            initial_hex=self.ed_colors[key].get(),
            title=f"Choose {key}",
            allow_no_color=allow_none,
            bg_match_hex=self.ed_colors["bg"].get(),
        )
        self.wait_window(dlg)
        if dlg.result:
            self.ed_colors[key].set(dlg.result)
            self.ed_swatches[key].configure(bg=dlg.result)
            self._preview_editor_scheme()

    def _collect_editor_scheme(self):
        out = {"mode": self.new_scheme_mode.get()}
        for k, var in self.ed_colors.items():
            norm = normalize_hex(var.get())
            if not norm:
                raise ValueError(f"Invalid hex colour for '{k}': {var.get()!r}")
            var.set(norm)
            out[k] = norm
        return out

    def _preview_editor_scheme(self):
        try:
            sc = self._collect_editor_scheme()
        except ValueError as exc:
            messagebox.showwarning("Invalid Colour", str(exc), parent=self)
            return
        for k, sw in self.ed_swatches.items():
            sw.configure(bg=sc[k])
        self.app.apply_scheme_dict(sc)

    def _save_custom_scheme(self):
        name = self.new_scheme_name.get().strip()
        if not name or name in BUILTIN_SCHEMES or name.startswith("Bootstrap: "):
            messagebox.showinfo("Custom Scheme", "Please enter a unique custom name (different from built-in presets).", parent=self)
            return
        try:
            sc = self._collect_editor_scheme()
        except ValueError as exc:
            messagebox.showwarning("Invalid Colour", str(exc), parent=self)
            return

        self.app.settings["custom_schemes"][name] = sc
        self.app.save_settings()
        all_names = self.app.all_scheme_names()
        for cb in (self.light_combo, self.dark_combo, self.edit_scheme_combo):
            cb["values"] = all_names
        self.edit_scheme_combo.set(name)
        if sc["mode"] == "light":
            self.light_combo.set(name)
            self.app.settings["light_scheme"] = name
            self.app.light_scheme_menu_var.set(name)
        else:
            self.dark_combo.set(name)
            self.app.settings["dark_scheme"] = name
            self.app.dark_scheme_menu_var.set(name)
        self.app.save_settings()
        self.app._rebuild_scheme_submenus()
        self.app.apply_active_theme()

    def _delete_custom_scheme(self):
        name = self.edit_scheme_combo.get()
        if name in BUILTIN_SCHEMES or name.startswith("Bootstrap: "):
            messagebox.showinfo("Built-in Preset", "Built-in presets cannot be deleted.", parent=self)
            return
        self.app.settings["custom_schemes"].pop(name, None)
        if self.app.settings["light_scheme"] == name:
            self.app.settings["light_scheme"] = "Classic Light"
        if self.app.settings["dark_scheme"] == name:
            self.app.settings["dark_scheme"] = "Classic Dark"
        self.app.light_scheme_menu_var.set(self.app.settings["light_scheme"])
        self.app.dark_scheme_menu_var.set(self.app.settings["dark_scheme"])
        self.app.save_settings()
        all_names = self.app.all_scheme_names()
        for cb in (self.light_combo, self.dark_combo, self.edit_scheme_combo):
            cb["values"] = all_names
        self.light_combo.set(self.app.settings["light_scheme"])
        self.dark_combo.set(self.app.settings["dark_scheme"])
        self.edit_scheme_combo.set(self.app.current_scheme_name())
        self._load_scheme_into_editor()
        self.app._rebuild_scheme_submenus()
        self.app.apply_active_theme()


# ==============================================================================
# Standalone Cube Skins & GIFs Window
# ==============================================================================

class SkinsDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.title("Cube Skins & Animated GIFs")
        self.transient(parent)
        self.grab_set()
        self.app = app
        self.configure(bg=app.get_active_scheme()["bg"])

        s = ttk.Frame(self, padding=12)
        s.pack(fill=tk.BOTH, expand=True)
        sm = app.skins

        if not HAS_PILLOW:
            ttk.Label(
                s,
                text="Note: Pillow is not installed in this Python environment. Install it with 'py -m pip install pillow' to enable image/GIF skins.",
                foreground="#DC2626",
                wraplength=690,
            ).pack(anchor="w", pady=(0, 8))

        top_opts = ttk.LabelFrame(s, text="Global Skin & Gap Options (1024x1024 Static / Animated GIFs)", padding=8)
        top_opts.pack(fill=tk.X, pady=(0, 8))

        r1 = ttk.Frame(top_opts)
        r1.pack(fill=tk.X, pady=2)
        ttk.Label(r1, text="Cube Gaps (Whole Cube):").pack(side=tk.LEFT)
        self.global_gap_var = tk.StringVar(value=sm.global_gaps)
        ttk.Radiobutton(r1, text="With Cube Gaps", variable=self.global_gap_var, value="gapped", command=self._apply_skin_opts).pack(side=tk.LEFT, padx=8)
        ttk.Radiobutton(r1, text="Span Cube Gaps (Seamless)", variable=self.global_gap_var, value="seamless", command=self._apply_skin_opts).pack(side=tk.LEFT)

        r2 = ttk.Frame(top_opts)
        r2.pack(fill=tk.X, pady=2)
        ttk.Label(r2, text="Non-square Images:").pack(side=tk.LEFT)
        self.crop_var = tk.StringVar(value=sm.crop_mode)
        ttk.Radiobutton(r2, text="Center-Crop to Square", variable=self.crop_var, value="crop", command=self._apply_skin_opts).pack(side=tk.LEFT, padx=8)
        ttk.Radiobutton(r2, text="Stretch to Fit", variable=self.crop_var, value="stretch", command=self._apply_skin_opts).pack(side=tk.LEFT)

        info_text = (
            "Supported file types: .jpg, .jpeg, .png, .gif (static & animated), .webp, .bmp.\n"
            "Formats can be mixed freely across sides (for example: White.jpg, Yellow.gif, Green.png).\n"
            "When loading a Skin Folder, name files: White, Yellow, Green, Blue, Orange, Red."
        )
        ttk.Label(top_opts, text=info_text, wraplength=690).pack(anchor="w", pady=(6, 4))

        r3 = ttk.Frame(top_opts)
        r3.pack(fill=tk.X, pady=2)
        ttk.Button(r3, text="Load Skin Folder...", command=self._load_skin_folder, **boot_kw("primary")).pack(side=tk.LEFT)
        self.save_skin_btn = ttk.Button(r3, text="Save Custom Cube Skin...", command=self._save_custom_skin, **boot_kw("success"))
        self.save_skin_btn.pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(r3, text="Clear All Skins", command=self._clear_all_skins, **boot_kw("danger outline")).pack(side=tk.LEFT, padx=8)

        table = ttk.LabelFrame(s, text="Per-Side Custom Skins", padding=8)
        table.pack(fill=tk.BOTH, expand=True)

        self.face_file_vars = {}
        self.face_mode_vars = {}
        self.face_gap_vars = {}

        for idx, fkey in enumerate(SKIN_FACE_ORDER):
            info = sm.faces[fkey]
            lbl = FACE_DEFS[fkey]["label"]
            ttk.Label(table, text=f"{lbl} ({fkey}):", width=11).grid(row=idx, column=0, sticky="w", pady=4)

            fvar = tk.StringVar(value=os.path.basename(info["path"]) if info["path"] else "(Solid Color)")
            self.face_file_vars[fkey] = fvar
            ttk.Label(table, textvariable=fvar, width=22, anchor="w").grid(row=idx, column=1, sticky="w", padx=4)

            ttk.Button(table, text="File Select...", command=lambda k=fkey: self._pick_face_file(k), **boot_kw("secondary")).grid(row=idx, column=2, padx=2)
            ttk.Button(table, text="Clear", width=6, command=lambda k=fkey: self._clear_face(k), **boot_kw("secondary outline")).grid(row=idx, column=3, padx=2)

            mvar = tk.StringVar(value=info["mode"])
            self.face_mode_vars[fkey] = mvar
            mcb = ttk.Combobox(table, textvariable=mvar, values=["Picture Cube", "Repeat Sticker"], state="readonly", width=14)
            mcb.grid(row=idx, column=4, padx=4)
            mcb.bind("<<ComboboxSelected>>", lambda _e, k=fkey: self._on_face_mode_gap(k))

            gvar = tk.StringVar(value=info["gaps"])
            self.face_gap_vars[fkey] = gvar
            gcb = ttk.Combobox(table, textvariable=gvar, values=["inherit", "gapped", "seamless"], state="readonly", width=9)
            gcb.grid(row=idx, column=5, padx=2)
            gcb.bind("<<ComboboxSelected>>", lambda _e, k=fkey: self._on_face_mode_gap(k))

        ttk.Button(s, text="Close", command=self.destroy, **boot_kw("secondary")).pack(anchor="e", pady=(10, 0))
        self._refresh_save_btn_state()
        center_window_on_parent(self, app.root, 760, 560)

    def _refresh_save_btn_state(self):
        self.save_skin_btn.config(state=tk.NORMAL if self.app.skins.has_any_skin() else tk.DISABLED)

    def _save_custom_skin(self):
        self.app.save_custom_skin_prompt(parent_win=self)

    def _apply_skin_opts(self):
        need_reload = self.app.skins.crop_mode != self.crop_var.get()
        self.app.skins.global_gaps = self.global_gap_var.get()
        self.app.skins.crop_mode = self.crop_var.get()
        if need_reload:
            self.app.skins.reload_all()
        self.app.save_skin_settings()
        self.app._render_cubes()

    def _on_face_mode_gap(self, fkey):
        self.app.skins.faces[fkey]["mode"] = self.face_mode_vars[fkey].get()
        self.app.skins.faces[fkey]["gaps"] = self.face_gap_vars[fkey].get()
        self.app.save_skin_settings()
        self.app._render_cubes()

    def _pick_face_file(self, fkey):
        if not HAS_PILLOW:
            messagebox.showwarning("Pillow Required", "Pillow is needed to load JPG/PNG/GIF skins.\nInstall with: py -m pip install pillow", parent=self)
            return
        path = filedialog.askopenfilename(
            parent=self,
            title=f"Select Image / GIF for {FACE_DEFS[fkey]['name']}",
            filetypes=[("Image / GIF files", "*.jpg *.jpeg *.png *.gif *.webp *.bmp"), ("All files", "*.*")],
        )
        if path:
            ok, msg = self.app.skins.load_face_file(fkey, path)
            if ok:
                self.face_file_vars[fkey].set(os.path.basename(path))
                self.app.on_skins_updated()
                self._refresh_save_btn_state()
            else:
                messagebox.showerror("Skin Load Error", f"Could not load image:\n{msg}", parent=self)

    def _clear_face(self, fkey):
        self.app.skins.clear_face(fkey)
        self.face_file_vars[fkey].set("(Solid Color)")
        self.app.on_skins_updated()
        self._refresh_save_btn_state()

    def _load_skin_folder(self):
        self.app.load_skin_folder_prompt(parent_win=self)
        sm = self.app.skins
        self.global_gap_var.set(sm.global_gaps)
        self.crop_var.set(sm.crop_mode)
        for fkey in SKIN_FACE_ORDER:
            p = sm.faces[fkey]["path"]
            self.face_file_vars[fkey].set(os.path.basename(p) if p else "(Solid Color)")
            self.face_mode_vars[fkey].set(sm.faces[fkey]["mode"])
            self.face_gap_vars[fkey].set(sm.faces[fkey]["gaps"])
        self._refresh_save_btn_state()

    def _clear_all_skins(self):
        self.app.clear_all_skins()
        for fkey in SKIN_FACE_ORDER:
            self.face_file_vars[fkey].set("(Solid Color)")
        self._refresh_save_btn_state()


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

        nb = std_ttk.Notebook(self, padding=8)
        nb.pack(fill=tk.BOTH, expand=True)

        tabs = [
            ("Controls & Shortcuts", HELP_CONTROLS),
            ("Move Notation (2x2–7x7)", HELP_NOTATION),
            ("Outputs, Library & BLE", HELP_OUTPUTS),
            ("Skins & GIF Resolutions", HELP_SKINS),
        ]
        for title, body in tabs:
            fr = ttk.Frame(nb, padding=8)
            nb.add(fr, text=title)
            txt = tk.Text(fr, wrap=tk.WORD, font=("Segoe UI", 10), relief=tk.FLAT, padx=8, pady=6)
            if sc:
                txt.configure(bg=sc["input_bg"], fg=sc["input_fg"])
            sb = ttk.Scrollbar(fr, orient=tk.VERTICAL, command=txt.yview)
            txt.configure(yscrollcommand=sb.set)
            txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            sb.pack(side=tk.RIGHT, fill=tk.Y)
            txt.insert("1.0", body.strip())
            txt.config(state=tk.DISABLED)

        nb.select(initial_tab)
        ttk.Button(self, text="Close", command=self.destroy, **boot_kw("secondary")).pack(pady=(0, 8))
        center_window_on_parent(self, parent, 720, 520)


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
        ttk.Label(box, text=f"Coded by: Gemini (Version {APP_VERSION})", font=("Segoe UI", 10)).pack(pady=1)

        ttk.Separator(box, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        ttk.Label(
            box,
            text="Algorithm & Format Credits",
            font=("Segoe UI", 9, "bold"),
            foreground=theme_dict["accent"],
        ).pack(pady=(0, 4))

        credits_text = (
            "• Basics (Sexy Move, Sune, Sledgehammer, Niklas):\n"
            "  Standard Speedcubing, CFOP (Jessica Fridrich) & Petrus (Lars Petrus) Fundamentals\n\n"
            "• OLL (2-Look & Full 57 Cases):\n"
            "  Speedsolving.com Wiki & the Speedcubing Community\n\n"
            "• PLL (21 Cases — 5 Curated Sets):\n"
            "  - AI Searched (Standard CFOP / Speedsolving Wiki)\n"
            "  - J Perm (Dylan Wang — JPerm.net)\n"
            "  - CubeHead\n"
            "  - CubeSkills (Feliks Zemdegs — CubeSkills.com)\n"
            "  - Yiheng Wang (Modern Pro)\n\n"
            "• Solve Playback Format:\n"
            "  csTimer (Shuang Chen — JSON & Bluetooth Move Timestamps)"
        )
        ttk.Label(
            box,
            text=credits_text,
            font=("Segoe UI", 9),
            justify=tk.LEFT,
            wraplength=460,
        ).pack(fill=tk.X, pady=(0, 6))

        ttk.Separator(box, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        env_text = (
            f"Python {platform.python_version()}  •  Tkinter {tk.TkVersion}\n"
            f"ttkbootstrap: {TTKB_VERSION}  •  NumPy: {NUMPY_VERSION}\n"
            f"Pillow: {PILLOW_VERSION}  •  Bleak: {'Installed' if HAS_BLEAK else 'Not Installed'}"
        )
        ttk.Label(box, text=env_text, font=("Consolas", 9), justify=tk.CENTER).pack(pady=(0, 14))

        ttk.Button(box, text="OK", width=12, command=self.destroy, **boot_kw("primary")).pack()
        center_window_on_parent(self, parent)


HELP_CONTROLS = """
MOUSE CONTROLS (Works on both Main View and Rear View)
• Left-click & Drag: Orbit the cube freely in 3D (Pitch & Yaw).
• Right-click & Drag (or Shift + Left-Drag): Roll clockwise / counter-clockwise.
• Scroll Wheel: Zoom in and out.

VIEW SPLIT SLIDER & WORKSPACE LAYOUT
• Drag the top View Split slider in 5% steps from 0% (Rear View hidden) up to 60%.
• The left Rear View always shows the exact 3 opposite faces hidden from the Main View.
• View -> Controls on Left Side moves the control panel to the left side of the window.
• View -> Fonts & Text Styling... opens the full font picker (font family, size, Bold, Italic, Underline, Strikethrough) for both UI and Algorithm text.

KEYBOARD SHORTCUTS
• Ctrl + D: Toggle Light Mode <-> Dark Mode at all times (assigned under Appearance).
• Ctrl + Shift + D: Emergency Safe Theme Reset (restores Classic Light / Dark defaults).
• Space: Play Forward / Pause (when not typing inside a text field or focused on a button).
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
• Selecting a new Front & Top shows the shortest cube rotation from Start and updates all outputs:
  1. Re-oriented (Selected F/T): Performs the exact same physical turns from your chosen Front & Top.
  2. Swapped L/R (Selected F/T): Mirrors Left and Right sides (R <-> L', U <-> U', F <-> F', etc.) in your chosen view.
  3. Swapped L/R (Original): Mirrors Left and Right sides in the starting orientation.
  4. Reverse Order: Reverses move order without inverting turns (e.g. R U R' U' -> U' R' U R).
  5. True Undo / Inverse: Reverses order AND inverts every turn (e.g. R U R' U' -> U R U' R').

LIBRARY & MULTI-LINE INPUT
• Built-in Basics (including Niklas), OLL (with 2-Look OLL listed first), and PLL (AI Searched, J Perm, CubeHead, CubeSkills, Yiheng Wang) are locked references. Click 'Save Copy to Custom' to save variations.
• Press Enter inside the Algorithm box to group moves into 4–6 move sets across lines.
• Click any output header (▾ / ▸) to collapse/expand it, or toggle outputs under View -> Show Outputs.
• File -> Preferences sets your Saved Alg folder and format (.json, .txt, .csv, .md).

csTimer PLAYBACK & BLE SMARTCUBE
• Puzzle -> Apply Inverse Setup scrambles the cube with the inverse of your algorithm so clicking Play solves the cube.
• File -> Load Playback File supports csTimer JSON exports: pick any solve to auto-apply its Scramble and play back Bluetooth move data (or play the Scramble alone).
• Puzzle -> Connect BLE Smartcube... (requires bleak) scans nearby BLE devices and streams plaintext/UART move notifications live onto the cube.
"""

HELP_SKINS = """
CUSTOM PHOTO & ANIMATED GIF SKINS (Requires Pillow)
• Supported File Types: .jpg, .jpeg, .png, .gif (static & animated), .webp, .bmp.
• Formats Can Be Mixed Freely: You can mix any supported formats across sides — for example, White.jpg, Yellow.gif, Green.png, Blue.webp, Orange.bmp, Red.jpeg.
• Recommended Resolution for a 1080p Monitor:
  - Static Images: 1024 x 1024 pixels (square 1:1). Larger images are automatically resized to 1024x1024 in memory.
  - Animated GIFs: 512 x 512 pixels recommended (configurable in File -> Preferences -> Performance & Viewport).
• Non-Square Photos: Choose 'Center-Crop to Square' or 'Stretch to Fit' in Skins -> Custom Cube Skins & GIFs.

SAVE & LOAD SKIN FOLDER NAMING RULE
• 'Save Custom Cube Skin...' (available once at least one face has an image) exports applied face images as White, Yellow, Green, Blue, Orange, Red (keeping original formats) plus skin_config.json (Picture/Repeat & Gap settings).
• 'Load Skin Folder...' reloads any matching White/Yellow/Green/Blue/Orange/Red images and restores skin_config.json if present. Missing faces keep their solid color.

SKIN MODES & CUBE GAPS
• Picture Cube: Spans one image across the whole NxN face (scrambling splits the picture across cubies!).
• Repeat Sticker: Repeats the full image on every individual sticker.
• With Cube Gaps vs. Span Cube Gaps (Seamless): Keep classic black plastic gaps between cubies or span seamlessly edge-to-edge (globally or per side).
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
        self.root.geometry("1280x840")
        self.root.minsize(1020, 680)

        self.settings = self._load_settings()
        self.skins = SkinManager()
        self.skins.gif_res = self.settings.get("gif_res", 512)
        self._restore_skin_settings()

        self.custom_algs = []
        self.user_basics = []
        self._load_custom_library()

        self.active_alg_ref = ("locked", "Basics", "Sexy Move", "R U R' U'")
        self._updating_alg_widget = False
        self._fixed_fonts_cache = None

        self.puzzle_var = tk.StringVar(value=self.settings.get("puzzle", "3x3x3"))
        self.front_var = tk.StringVar(value="F")
        self.top_var = tk.StringVar(value="U")
        self.show_labels_var = tk.BooleanVar(value=True)
        self.show_letters_var = tk.BooleanVar(value=True)
        self.rear_split_var = tk.IntVar(value=self.settings.get("rear_split", 30))
        self.split_label_var = tk.StringVar()

        self.controls_on_left_var = tk.BooleanVar(value=self.settings.get("controls_on_left", False))

        self.light_scheme_menu_var = tk.StringVar(value=self.settings["light_scheme"])
        self.dark_scheme_menu_var = tk.StringVar(value=self.settings["dark_scheme"])

        self.show_playback_var = tk.BooleanVar(value=True)
        self.show_telemetry_var = tk.BooleanVar(value=True)
        self.pause_gifs_var = tk.BooleanVar(value=False)

        self.output_visible_vars = {
            k: tk.BooleanVar(value=self.settings["output_visible"].get(k, True))
            for k, _ in OUTPUT_META
        }
        self.output_collapsed = {k: False for k, _ in OUTPUT_META}

        self.alg_name_var = tk.StringVar()
        self.save_status_var = tk.StringVar()
        self.parse_warn_var = tk.StringVar()
        self.alg_menu_btn_var = tk.StringVar(value="Basics ▸ Sexy Move")

        self.euler_var = tk.StringVar()
        self.axis_angle_var = tk.StringVar()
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

        self.rot_matrix = self._tilted_matrix_for("F", "U")
        self.zoom = 1.0
        self.drag_mode = None
        self.is_dragging = False
        self.last_mouse = (0, 0)

        self.output_frames = {}
        self.output_headers = {}
        self.output_bodies = {}
        self.output_widgets = {}
        self._tk_imgs = {}
        self._tk_img_sizes = {}
        self._render_pending = False
        self._status_packed = False
        self._warn_packed = False

        if HAS_TTKBOOTSTRAP:
            self.style = ttkb.Style()
        else:
            self.style = std_ttk.Style()
            try:
                self.style.theme_use("clam")
            except Exception:
                pass

        self._build_menu_bar()
        self._build_ui()
        self._bind_shortcuts()

        self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")
        self._update_top_options()
        self._on_split_changed()
        self._update_outputs()
        self._apply_text_fonts()
        self.apply_active_theme()

        self.root.after(45, lambda: (self._layout_viewports(), self._render_cubes()))
        self._gif_tick_loop()

    # --------------------------------------------------------------------------
    # Settings, Themes & Persistence
    # --------------------------------------------------------------------------

    def _default_settings(self):
        return {
            "alg_dir": APP_DIR,
            "alg_format": "json",
            "puzzle": "3x3x3",
            "rear_split": 30,
            "controls_on_left": False,
            "ui_font": "Segoe UI",
            "ui_size": 9,
            "ui_bold": False,
            "ui_italic": False,
            "ui_underline": False,
            "ui_overstrike": False,
            "mono_font": "Consolas",
            "mono_size": 9,
            "mono_bold": False,
            "mono_italic": False,
            "mono_underline": False,
            "mono_overstrike": False,
            "auto_hide_rear_big_gif": True,
            "pause_gifs_on_drag": True,
            "gif_res": 512,
            "gif_fps": 20,
            "anim_mode": "smooth",
            "perspective": "normal",
            "mouse_sens": 1.0,
            "active_mode": "dark",
            "light_scheme": "Sky Daydream",
            "dark_scheme": "Classic Dark",
            "custom_schemes": {},
            "custom_swatches": ["#1E293B", "#334155", "#0EA5E9", "#10B981", "#F59E0B", "#E11D48", "#8B5CF6", "#F8FAFC"],
            "output_visible": {k: True for k, _ in OUTPUT_META},
            "skins": {
                "global_gaps": "gapped",
                "crop_mode": "crop",
                "faces": {f: {"path": "", "mode": "Picture Cube", "gaps": "inherit"} for f in SKIN_FACE_ORDER},
            },
        }

    def _load_settings(self):
        d = self._default_settings()
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                for k, v in loaded.items():
                    if isinstance(v, dict) and isinstance(d.get(k), dict):
                        d[k].update(v)
                    else:
                        d[k] = v
                if "text_size_step" in loaded and "ui_size" not in loaded:
                    step = max(-2, min(2, int(loaded["text_size_step"])))
                    d["ui_size"] = 9 + step
                    d["mono_size"] = 9 + step
            except Exception:
                pass
        return d

    def save_settings(self):
        self.settings["puzzle"] = self.puzzle_var.get()
        self.settings["rear_split"] = self.rear_split_var.get()
        self.settings["controls_on_left"] = self.controls_on_left_var.get()
        self.settings["output_visible"] = {k: var.get() for k, var in self.output_visible_vars.items()}
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2)
        except Exception:
            pass

    def save_skin_settings(self):
        self.settings["skins"] = {
            "global_gaps": self.skins.global_gaps,
            "crop_mode": self.skins.crop_mode,
            "faces": {
                f: {
                    "path": self.skins.faces[f]["path"],
                    "mode": self.skins.faces[f]["mode"],
                    "gaps": self.skins.faces[f]["gaps"],
                }
                for f in SKIN_FACE_ORDER
            },
        }
        self.save_settings()

    def _restore_skin_settings(self):
        sk = self.settings.get("skins", {})
        self.skins.global_gaps = sk.get("global_gaps", "gapped")
        self.skins.crop_mode = sk.get("crop_mode", "crop")
        for fkey, fdata in sk.get("faces", {}).items():
            if fkey in self.skins.faces:
                self.skins.faces[fkey]["mode"] = fdata.get("mode", "Picture Cube")
                self.skins.faces[fkey]["gaps"] = fdata.get("gaps", "inherit")
                p = fdata.get("path", "")
                if p and os.path.exists(p) and HAS_PILLOW:
                    self.skins.load_face_file(fkey, p)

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

    # --- Themes & Fonts ---
    def all_scheme_names(self):
        names = list(BUILTIN_SCHEMES.keys()) + list(self.settings.get("custom_schemes", {}).keys())
        if HAS_TTKBOOTSTRAP:
            avail = set(self.style.theme_names())
            for t in TTKB_LIGHT_THEMES + TTKB_DARK_THEMES:
                if t in avail:
                    names.append(f"Bootstrap: {t}")
        return names

    def get_scheme(self, name):
        if name in BUILTIN_SCHEMES:
            return BUILTIN_SCHEMES[name]
        if name.startswith("Bootstrap: ") and HAS_TTKBOOTSTRAP:
            tname = name.replace("Bootstrap: ", "", 1)
            is_dark = tname in TTKB_DARK_THEMES
            try:
                from ttkbootstrap.themes.standard import STANDARD_THEMES
                td = STANDARD_THEMES.get(tname, {})
                c = td.get("colors", {})
                return {
                    "mode": td.get("type", "dark" if is_dark else "light"),
                    "bg": c.get("bg", "#161822" if is_dark else "#ECEFF4"),
                    "panel": c.get("dark" if is_dark else "light", c.get("bg", "#1F2230")),
                    "fg": c.get("fg", "#E6EAF2" if is_dark else "#1B1E28"),
                    "input_bg": c.get("inputbg", "#272B3B" if is_dark else "#FFFFFF"),
                    "input_fg": c.get("inputfg", c.get("fg", "#FFFFFF" if is_dark else "#11131A")),
                    "border": c.get("border", "#3A4058" if is_dark else "#C5CCD6"),
                    "accent": c.get("primary", "#60A5FA"),
                    "_ttkb_theme": tname,
                }
            except Exception:
                base = dict(BUILTIN_SCHEMES["Classic Dark" if is_dark else "Classic Light"])
                base["_ttkb_theme"] = tname
                return base
        return self.settings.get("custom_schemes", {}).get(name, BUILTIN_SCHEMES["Classic Dark"])

    def current_scheme_name(self):
        mode = self.settings.get("active_mode", "dark")
        return self.settings["dark_scheme"] if mode == "dark" else self.settings["light_scheme"]

    def get_active_scheme(self):
        return self.get_scheme(self.current_scheme_name())

    def toggle_light_dark(self, _event=None):
        cur = self.settings.get("active_mode", "dark")
        self.settings["active_mode"] = "light" if cur == "dark" else "dark"
        self.save_settings()
        self.apply_active_theme()
        return "break"

    def emergency_safe_theme(self, _event=None):
        self.settings["light_scheme"] = "Classic Light"
        self.settings["dark_scheme"] = "Classic Dark"
        self.settings["active_mode"] = "dark"
        self.light_scheme_menu_var.set("Classic Light")
        self.dark_scheme_menu_var.set("Classic Dark")
        self.save_settings()
        self.apply_active_theme()
        return "break"

    def _apply_text_fonts(self):
        s = self.settings
        ui_f = s.get("ui_font", "Segoe UI")
        ui_sz = max(7, min(28, int(s.get("ui_size", 9))))
        ui_b = bool(s.get("ui_bold", False))
        ui_i = bool(s.get("ui_italic", False))
        ui_u = bool(s.get("ui_underline", False))
        ui_o = bool(s.get("ui_overstrike", False))

        mono_f = s.get("mono_font", "Consolas")
        mono_sz = max(7, min(28, int(s.get("mono_size", 9))))
        mono_b = bool(s.get("mono_bold", False))
        mono_i = bool(s.get("mono_italic", False))
        mono_u = bool(s.get("mono_underline", False))
        mono_o = bool(s.get("mono_overstrike", False))

        ui_fnt = build_font_tuple(ui_f, ui_sz, ui_b, ui_i, ui_u, ui_o)
        ui_hdr_fnt = build_font_tuple(ui_f, ui_sz, True, ui_i, ui_u, ui_o)
        ui_sm_bold = build_font_tuple(ui_f, ui_sz, True, ui_i, ui_u, ui_o, size_delta=-1)
        mono_fnt = build_font_tuple(mono_f, mono_sz, mono_b, mono_i, mono_u, mono_o)
        mono_lg_fnt = build_font_tuple(mono_f, mono_sz, True, mono_i, mono_u, mono_o, size_delta=1)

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
            delta = max(ui_sz, mono_sz) - 9
            w = max(300, min(520, 336 + delta * 24))
            self.side_panel_outer.configure(width=w)

        self.save_settings()

    def apply_active_theme(self):
        self.apply_scheme_dict(self.get_active_scheme())

    def apply_scheme_dict(self, sc):
        st = self.style
        ttkb_theme = sc.get("_ttkb_theme")
        if ttkb_theme and HAS_TTKBOOTSTRAP:
            try:
                st.theme_use(ttkb_theme)
                c = st.colors
                sc = dict(sc)
                sc["bg"] = getattr(c, "bg", sc["bg"])
                sc["fg"] = getattr(c, "fg", sc["fg"])
                sc["input_bg"] = getattr(c, "inputbg", sc["input_bg"])
                sc["input_fg"] = getattr(c, "inputfg", sc["input_fg"])
                sc["border"] = getattr(c, "border", sc["border"])
                sc["accent"] = getattr(c, "primary", sc["accent"])
            except Exception:
                pass
        else:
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

        if not ttkb_theme:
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
        else:
            st.configure("TPanel.TFrame", background=bg)

        if hasattr(self, "split_scale"):
            self.split_scale.configure(bg=bg, troughcolor=panel, activebackground=accent)
        if hasattr(self, "viewport_frame"):
            self.viewport_frame.configure(bg=border)
            self.divider_line.configure(bg=border)
            self.main_canvas.configure(bg=panel if not is_dark else "#151722")
            self.rear_canvas.configure(bg=bg if not is_dark else "#10121B")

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

        lbl_bg = bg if ttkb_theme else panel
        if hasattr(self, "themed_labels"):
            for lbl in self.themed_labels:
                lbl.configure(background=lbl_bg, foreground=fg)
        if hasattr(self, "themed_panel_frames"):
            for fr in self.themed_panel_frames:
                fr.configure(style="TPanel.TFrame")
        if hasattr(self, "output_headers"):
            for hdr_lbl in self.output_headers.values():
                hdr_lbl.configure(background=lbl_bg, foreground=fg)

        self._apply_text_fonts()
        if hasattr(self, "main_canvas"):
            self._schedule_render()

    # --------------------------------------------------------------------------
    # Menu Bar (File, Puzzle, View, Orientation, Appearance, Skins, Help)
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
        puzzle_menu.add_separator()
        puzzle_menu.add_command(label="Connect BLE Smartcube...", command=self._open_ble_dialog)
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

        split_sub = tk.Menu(view_menu, tearoff=0)
        for pct, lbl in [(0, "Rear Off (0% / 100%)"), (25, "25% Rear / 75% Main"), (30, "30% Rear / 70% Main"), (50, "50% / 50% Split")]:
            split_sub.add_command(label=lbl, command=lambda p=pct: self._set_split_pct(p))
        view_menu.add_cascade(label="View Split", menu=split_sub)

        view_menu.add_checkbutton(
            label="Controls on Left Side",
            variable=self.controls_on_left_var,
            command=self._apply_workspace_side,
        )
        view_menu.add_separator()
        view_menu.add_command(label="Fonts & Text Styling...", command=self._open_fonts)
        view_menu.add_separator()
        view_menu.add_command(label="Snap 3/4 View", command=lambda: self._snap_view(flat=False))
        view_menu.add_command(label="Snap Flat View", command=lambda: self._snap_view(flat=True))
        view_menu.add_command(label="Reset Camera", command=self._reset_default)
        view_menu.add_separator()
        view_menu.add_checkbutton(label="FRONT / TOP Labels", variable=self.show_labels_var, command=self._schedule_render)
        view_menu.add_checkbutton(label="Center Letters", variable=self.show_letters_var, command=self._schedule_render)
        view_menu.add_checkbutton(label="Show Playback Controls", variable=self.show_playback_var, command=self._toggle_bottom_panels)
        view_menu.add_checkbutton(label="Show Live Telemetry", variable=self.show_telemetry_var, command=self._toggle_bottom_panels)
        menubar.add_cascade(label="View", menu=view_menu)

        # ORIENTATION
        orient_menu = tk.Menu(menubar, tearoff=0)
        orient_menu.add_command(label="Default (Green Front / White Top)", command=lambda: self._set_front_top("F", "U"))
        orient_menu.add_command(label="CFOP Last Layer (Green Front / Yellow Top)", command=lambda: self._set_front_top("F", "D"))
        orient_menu.add_command(label="Set Selected from Current View", command=self._set_selected_from_view)
        orient_menu.add_separator()
        orient_menu.add_command(label="Auto-Format Alg into 4-Move Lines", command=self._auto_format_4_moves)
        menubar.add_cascade(label="Orientation", menu=orient_menu)

        # APPEARANCE
        self.appearance_menu = tk.Menu(menubar, tearoff=0)
        self.appearance_menu.add_command(label="Colour Schemes & Theme Editor...", command=self._open_appearance)
        self.appearance_menu.add_separator()

        self.light_sub = tk.Menu(self.appearance_menu, tearoff=0)
        self.dark_sub = tk.Menu(self.appearance_menu, tearoff=0)
        self._rebuild_scheme_submenus()
        self.appearance_menu.add_cascade(label="Light Mode Scheme", menu=self.light_sub)
        self.appearance_menu.add_cascade(label="Dark Mode Scheme", menu=self.dark_sub)

        self.appearance_menu.add_separator()
        self.appearance_menu.add_command(label="Toggle Light / Dark Mode (Ctrl+D)", command=self.toggle_light_dark)
        self.appearance_menu.add_command(label="Emergency Safe Reset (Ctrl+Shift+D)", command=self.emergency_safe_theme)
        menubar.add_cascade(label="Appearance", menu=self.appearance_menu)

        # SKINS
        self.skins_menu = tk.Menu(menubar, tearoff=0, postcommand=self._update_skins_menu_state)
        self.skins_menu.add_command(label="Custom Cube Skins & GIFs...", command=self._open_skins)
        self.skins_menu.add_command(label="Load Skin Folder...", command=lambda: self.load_skin_folder_prompt(self.root))
        self.skins_menu.add_command(label="Save Custom Cube Skin...", command=lambda: self.save_custom_skin_prompt(self.root))
        self.skins_menu.add_separator()
        self.skins_menu.add_checkbutton(label="Pause Animated GIF Skins", variable=self.pause_gifs_var)
        self.skins_menu.add_command(label="Clear All Skins", command=self.clear_all_skins)
        menubar.add_cascade(label="Skins", menu=self.skins_menu)

        # HELP
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Controls & Shortcuts", command=lambda: HelpDialog(self.root, 0, self))
        help_menu.add_command(label="Move Notation (2x2–7x7)", command=lambda: HelpDialog(self.root, 1, self))
        help_menu.add_command(label="Outputs, Library & BLE", command=lambda: HelpDialog(self.root, 2, self))
        help_menu.add_command(label="Skins & GIF Resolutions", command=lambda: HelpDialog(self.root, 3, self))
        help_menu.add_separator()
        help_menu.add_command(label="About...", command=lambda: AboutDialog(self.root, self.get_active_scheme()))
        menubar.add_cascade(label="Help", menu=help_menu)

    def _update_skins_menu_state(self):
        state = tk.NORMAL if self.skins.has_any_skin() else tk.DISABLED
        self.skins_menu.entryconfig("Save Custom Cube Skin...", state=state)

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

        # VIEWPORT + PLAYBACK + TELEMETRY PANE
        self.viewport_pane = ttk.Frame(self.main_container)

        split_bar = ttk.Frame(self.viewport_pane)
        split_bar.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(split_bar, text="View Split:", font=("TkDefaultFont", 8)).pack(side=tk.LEFT)
        self.split_scale = tk.Scale(
            split_bar, from_=0, to=60, resolution=5, orient=tk.HORIZONTAL,
            variable=self.rear_split_var, showvalue=False, sliderlength=16, width=10,
            bd=0, highlightthickness=0, command=self._on_split_changed,
        )
        self.split_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 8))
        ttk.Label(split_bar, textvariable=self.split_label_var, font=("Consolas", 8), width=22, anchor="e").pack(side=tk.RIGHT)

        self.viewport_frame = tk.Frame(self.viewport_pane, bd=1, relief=tk.SOLID)
        self.viewport_frame.pack(fill=tk.BOTH, expand=True)
        self.viewport_frame.bind("<Configure>", lambda _e: (self._layout_viewports(), self._schedule_render()))

        self.rear_canvas = tk.Canvas(self.viewport_frame, highlightthickness=0)
        self.divider_line = tk.Frame(self.viewport_frame, width=2)
        self.main_canvas = tk.Canvas(self.viewport_frame, highlightthickness=0)

        self.rear_canvas.bind("<Configure>", lambda _e: self._schedule_render())
        self.main_canvas.bind("<Configure>", lambda _e: self._schedule_render())

        for cvs in (self.rear_canvas, self.main_canvas):
            cvs.bind("<ButtonPress-1>", self._on_left_press)
            cvs.bind("<B1-Motion>", self._on_mouse_drag)
            cvs.bind("<ButtonRelease-1>", self._on_mouse_release)
            cvs.bind("<ButtonPress-3>", self._on_right_press)
            cvs.bind("<B3-Motion>", self._on_mouse_drag)
            cvs.bind("<ButtonRelease-3>", self._on_mouse_release)
            cvs.bind("<ButtonPress-2>", self._on_right_press)
            cvs.bind("<B2-Motion>", self._on_mouse_drag)
            cvs.bind("<ButtonRelease-2>", self._on_mouse_release)
            cvs.bind("<MouseWheel>", self._on_mouse_wheel)
            cvs.bind("<Button-4>", lambda _e: self._adjust_zoom(1.08))
            cvs.bind("<Button-5>", lambda _e: self._adjust_zoom(0.92))

        ttk.Label(
            self.viewport_pane,
            text="Mouse (either view): Left-drag = Orbit | Right-drag / Shift+Left-drag = Roll | Scroll = Zoom | Ctrl+D = Light/Dark",
            font=("TkDefaultFont", 8),
        ).pack(anchor="w", pady=(3, 4))

        # Playback Box
        self.play_box = ttk.LabelFrame(self.viewport_pane, text="Algorithm Playback & Step Controls", padding=7)
        self.play_box.pack(fill=tk.X, pady=(0, 6))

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

        ttk.Button(src_row, text="Load Playback File...", command=self._load_playback_file, **boot_kw("info outline")).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Checkbutton(src_row, text="Real Pace", variable=self.real_pace_var).pack(side=tk.LEFT)

        l_st = ttk.Label(src_row, textvariable=self.step_status_var, font=("Consolas", 10, "bold"))
        l_st.pack(side=tk.RIGHT)
        self.themed_labels.append(l_st)

        self.token_text = tk.Text(
            self.play_box, height=2, wrap=tk.WORD, font=("Consolas", 10, "bold"),
            relief=tk.SOLID, bd=1, padx=6, pady=4, cursor="arrow",
        )
        self.token_text.pack(fill=tk.X, pady=(0, 6))
        self.token_text.config(state=tk.DISABLED)

        ctrl_row = ttk.Frame(self.play_box)
        ctrl_row.pack(fill=tk.X)
        self.themed_panel_frames.append(ctrl_row)
        ttk.Button(ctrl_row, text="|< Reset", width=8, command=self._reset_cube_playback, **boot_kw("secondary")).pack(side=tk.LEFT, padx=(0, 2))
        ttk.Button(ctrl_row, text="< Step", width=7, command=self._step_backward, **boot_kw("secondary outline")).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="◀ Play Back", width=11, command=self._play_backward, **boot_kw("info")).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="⏸ Pause", width=8, command=self._pause_playback, **boot_kw("warning")).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="Play Fwd ▶", width=11, command=self._play_forward, **boot_kw("success")).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="Step >", width=7, command=self._step_forward, **boot_kw("secondary outline")).pack(side=tk.LEFT, padx=(2, 8))

        l_sp = ttk.Label(ctrl_row, text="Speed:")
        l_sp.pack(side=tk.LEFT)
        self.themed_labels.append(l_sp)
        std_ttk.Scale(
            ctrl_row, from_=0.2, to=4.0, variable=self.speed_var, orient=tk.HORIZONTAL, length=85,
            command=lambda _v: self.speed_label_var.set(f"{self.speed_var.get():.1f}x"),
        ).pack(side=tk.LEFT, padx=(4, 4))
        l_spl = ttk.Label(ctrl_row, textvariable=self.speed_label_var, width=5, font=("Consolas", 9))
        l_spl.pack(side=tk.LEFT)
        self.themed_labels.append(l_spl)

        # Telemetry Box
        self.telem_box = ttk.LabelFrame(self.viewport_pane, text="Live Cube Angle & View Telemetry", padding=7)
        self.telem_box.pack(fill=tk.X)

        for txt, var, fnt, r in [
            ("Euler (Pitch / Yaw / Roll):", self.euler_var, ("Consolas", 9, "bold"), 0),
            ("Total Rotation (Angle & Axis):", self.axis_angle_var, ("Consolas", 9), 1),
        ]:
            l1 = ttk.Label(self.telem_box, text=txt)
            l1.grid(row=r, column=0, sticky="w")
            l2 = ttk.Label(self.telem_box, textvariable=var, font=fnt)
            l2.grid(row=r, column=1, sticky="w", padx=8)
            self.themed_labels.extend([l1, l2])

        l3 = ttk.Label(self.telem_box, text="Current View Facing:")
        l3.grid(row=2, column=0, sticky="w", pady=(2, 0))
        self.themed_labels.append(l3)

        view_row = ttk.Frame(self.telem_box)
        view_row.grid(row=2, column=1, sticky="ew", padx=8, pady=(2, 0))
        self.themed_panel_frames.append(view_row)
        l4 = ttk.Label(view_row, textvariable=self.view_facing_var, font=("Consolas", 9, "bold"))
        l4.pack(side=tk.LEFT)
        self.themed_labels.append(l4)
        ttk.Button(view_row, text="Set Selected from View", command=self._set_selected_from_view, **boot_kw("info outline")).pack(side=tk.RIGHT, padx=(8, 0))
        self.telem_box.columnconfigure(1, weight=1)

        # CONTROLS / ALGORITHMS SIDE PANE
        self.side_panel_outer = ttk.Frame(self.main_container, width=336)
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

        # 1. Puzzle + Reference Front & Top
        orient_box = ttk.LabelFrame(right, text="1. Puzzle & Reference FRONT / TOP", padding=6)
        orient_box.pack(fill=tk.X, pady=(0, 5), padx=(0, 3))

        l_puz = ttk.Label(orient_box, text="Puzzle:")
        l_puz.grid(row=0, column=0, sticky="w")
        self.themed_labels.append(l_puz)
        self.puzzle_combo = ttk.Combobox(orient_box, textvariable=self.puzzle_var, values=PUZZLES, state="readonly", width=18)
        self.puzzle_combo.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self.puzzle_combo.bind("<<ComboboxSelected>>", lambda _e: self._on_puzzle_changed())

        face_choices = [f"{k} — {FACE_DEFS[k]['name']}" for k in FACE_ORDER]
        l_f = ttk.Label(orient_box, text="Front:")
        l_f.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.themed_labels.append(l_f)
        self.front_combo = ttk.Combobox(orient_box, values=face_choices, state="readonly", width=18)
        self.front_combo.current(0)
        self.front_combo.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(4, 0))
        self.front_combo.bind("<<ComboboxSelected>>", self._on_front_selected)

        l_t = ttk.Label(orient_box, text="Top:")
        l_t.grid(row=2, column=0, sticky="w", pady=(4, 0))
        self.themed_labels.append(l_t)
        self.top_combo = ttk.Combobox(orient_box, state="readonly", width=18)
        self.top_combo.grid(row=2, column=1, sticky="ew", padx=(6, 0), pady=(4, 0))
        self.top_combo.bind("<<ComboboxSelected>>", self._on_top_selected)

        btn_row = ttk.Frame(orient_box)
        btn_row.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        self.themed_panel_frames.append(btn_row)
        ttk.Button(btn_row, text="Snap 3/4", command=lambda: self._snap_view(flat=False), **boot_kw("secondary outline")).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))
        ttk.Button(btn_row, text="Snap Flat", command=lambda: self._snap_view(flat=True), **boot_kw("secondary outline")).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        ttk.Button(btn_row, text="Reset View", command=self._reset_default, **boot_kw("secondary")).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(2, 0))
        orient_box.columnconfigure(1, weight=1)

        # 2. Orientation vs Start
        rel_box = ttk.LabelFrame(right, text="2. vs Start (F=Green, U=White)", padding=6)
        rel_box.pack(fill=tk.X, pady=(0, 5), padx=(0, 3))

        lr1 = ttk.Label(rel_box, text="Rotation:")
        lr1.grid(row=0, column=0, sticky="w")
        lr2 = ttk.Label(rel_box, textvariable=self.rot_seq_var, font=("Consolas", 9, "bold"))
        lr2.grid(row=0, column=1, sticky="w", padx=4)
        lr3 = ttk.Label(rel_box, text="Mapping:")
        lr3.grid(row=1, column=0, sticky="w", pady=(2, 0))
        lr4 = ttk.Label(rel_box, textvariable=self.face_map_var, font=("Consolas", 8), wraplength=220)
        lr4.grid(row=1, column=1, sticky="w", padx=4, pady=(2, 0))
        self.themed_labels.extend([lr1, lr2, lr3, lr4])
        rel_box.columnconfigure(1, weight=1)

        # 3. Algorithm Library & Outputs
        self.alg_box = ttk.LabelFrame(right, text="3. Algorithms & Outputs", padding=6)
        self.alg_box.pack(fill=tk.BOTH, expand=True, padx=(0, 3))

        self.alg_menubtn = ttk.Menubutton(self.alg_box, textvariable=self.alg_menu_btn_var)
        self.alg_menubtn.pack(fill=tk.X, pady=(0, 4))
        self.alg_menu = tk.Menu(self.alg_menubtn, tearoff=0)
        self.alg_menubtn["menu"] = self.alg_menu
        self._rebuild_alg_menu()

        btn_lib_row = ttk.Frame(self.alg_box)
        btn_lib_row.pack(fill=tk.X, pady=(0, 4))
        self.themed_panel_frames.append(btn_lib_row)
        self.save_btn = ttk.Button(btn_lib_row, text="Save Copy to Custom", command=self._on_save_or_update_alg, **boot_kw("primary"))
        self.save_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))
        self.del_btn = ttk.Button(btn_lib_row, text="Delete", width=8, command=self._on_delete_alg, **boot_kw("danger outline"))
        self.del_btn.pack(side=tk.RIGHT, padx=(2, 0))

        name_row = ttk.Frame(self.alg_box)
        name_row.pack(fill=tk.X, pady=(0, 4))
        self.themed_panel_frames.append(name_row)
        ln = ttk.Label(name_row, text="Name:")
        ln.pack(side=tk.LEFT)
        self.themed_labels.append(ln)
        self.name_entry = ttk.Entry(name_row, textvariable=self.alg_name_var, font=("TkDefaultFont", 9))
        self.name_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

        la = ttk.Label(self.alg_box, text="Algorithm (default 4 lines, auto-expands):")
        la.pack(anchor="w")
        self.themed_labels.append(la)

        self.alg_text_widget = tk.Text(
            self.alg_box, height=4, wrap=tk.WORD, font=("Consolas", 9),
            relief=tk.SOLID, bd=1, padx=4, pady=3,
        )
        self.alg_text_widget.pack(fill=tk.X, pady=(2, 0))
        self.alg_text_widget.bind("<<Modified>>", self._on_alg_widget_modified)
        self.alg_name_var.trace_add("write", lambda *_: self._check_dirty_state())

        self.status_lbl = ttk.Label(self.alg_box, textvariable=self.save_status_var, font=("TkDefaultFont", 8), wraplength=280)
        self.warn_lbl = ttk.Label(self.alg_box, textvariable=self.parse_warn_var, foreground="#DC2626", font=("TkDefaultFont", 8), wraplength=280)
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
        self.root.after(20, lambda: (self._layout_viewports(), self._schedule_render()))

    def _build_collapsible_output(self, parent, key, label):
        fr = ttk.Frame(parent)
        self.themed_panel_frames.append(fr)

        hdr = ttk.Frame(fr)
        hdr.pack(fill=tk.X, pady=(4, 1))
        self.themed_panel_frames.append(hdr)

        lbl = ttk.Label(hdr, text=f"▾ {label}", font=("TkDefaultFont", 8, "bold"), cursor="hand2")
        lbl.pack(side=tk.LEFT)
        lbl.bind("<Button-1>", lambda _e, k=key: self._toggle_output_collapse(k))
        self.output_headers[key] = lbl

        ttk.Button(hdr, text="Copy", width=5, command=lambda k=key: self._copy_output(k), **boot_kw("secondary outline")).pack(side=tk.RIGHT)

        txt = tk.Text(
            fr, height=2, wrap=tk.WORD, font=("Consolas", 9),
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

    def _toggle_bottom_panels(self):
        if self.show_playback_var.get():
            self.play_box.pack(fill=tk.X, pady=(0, 6), before=self.telem_box if self.show_telemetry_var.get() else None)
        else:
            self.play_box.pack_forget()
        if self.show_telemetry_var.get():
            self.telem_box.pack(fill=tk.X)
        else:
            self.telem_box.pack_forget()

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
        self.root.bind_all("<Control-d>", self.toggle_light_dark)
        self.root.bind_all("<Control-D>", self.toggle_light_dark)
        self.root.bind_all("<Control-Shift-D>", self.emergency_safe_theme)
        self.root.bind_all("<Control-Shift-d>", self.emergency_safe_theme)
        self.root.bind("<space>", self._shortcut_play_pause)
        self.root.bind("<Left>", self._shortcut_step_back)
        self.root.bind("<Right>", self._shortcut_step_fwd)
        self.root.bind("<r>", self._shortcut_reset)
        self.root.bind("<R>", self._shortcut_reset)
        self.root.bind("<FocusOut>", lambda _e: setattr(self, "is_dragging", False))

    def _focus_in_text_input(self):
        return isinstance(self.root.focus_get(), (tk.Entry, ttk.Entry, std_ttk.Entry, tk.Text, ttk.Combobox, std_ttk.Combobox))

    def _focus_in_interactive_control(self):
        return isinstance(
            self.root.focus_get(),
            (
                tk.Entry, ttk.Entry, std_ttk.Entry, tk.Text, ttk.Combobox, std_ttk.Combobox,
                tk.Button, ttk.Button, std_ttk.Button, tk.Checkbutton, ttk.Checkbutton,
                std_ttk.Checkbutton, tk.Radiobutton, ttk.Radiobutton, std_ttk.Radiobutton,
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
        if ref[0] == "custom":
            item = self.custom_algs[ref[1]]
            dirty = (self.alg_name_var.get() != item["name"]) or (self._get_alg_input_text() != item["alg"])
            self.save_status_var.set("* Unsaved edits — click 'Update Alg'" if dirty else "")
        elif ref[0] == "user_basic":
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
        elif ref[0] == "custom":
            self.custom_algs[ref[1]] = {"name": name, "alg": alg}
            self.save_custom_library()
            self._rebuild_alg_menu()
            self._select_alg_entry("custom", ref[1])
            self.save_status_var.set(f"Updated '{name}'.")
        elif ref[0] == "user_basic":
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
        if ref[0] == "custom":
            removed = self.custom_algs.pop(ref[1])
        elif ref[0] == "user_basic":
            removed = self.user_basics.pop(ref[1])
        else:
            return
        self.save_custom_library()
        self._rebuild_alg_menu()
        self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")
        self.save_status_var.set(f"Deleted '{removed['name']}'.")
        self._update_dynamic_status_labels()

    # --------------------------------------------------------------------------
    # Dialog Launchers, BLE Live Move & File Loaders
    # --------------------------------------------------------------------------

    def _open_preferences(self):
        PreferencesDialog(self.root, self)

    def _open_appearance(self):
        dlg = AppearanceDialog(self.root, self)
        self.root.wait_window(dlg)
        self._rebuild_scheme_submenus()

    def _open_fonts(self):
        FontDialog(self.root, self)

    def _open_skins(self):
        SkinsDialog(self.root, self)

    def _open_ble_dialog(self):
        BleSmartCubeDialog(self.root, self)

    def ingest_live_ble_move(self, mv, timestamp_ms):
        toks, _ = parse_algorithm_line(mv, puzzle=self.puzzle_var.get())
        if not toks:
            return
        self._pause_playback(snap_anim=True)
        cur_txt = self._get_alg_input_text().strip()
        new_txt = f"{cur_txt} {mv}".strip()
        self._set_alg_input_text(new_txt)
        for b, m in toks:
            axis, pred, cw_q, _ = self.nxn_cube.move_spec(b, m, self.front_var.get(), self.top_var.get())
            self.nxn_cube.apply_move(axis, pred, cw_q)
            self.play_timestamps.append(timestamp_ms)
        self._update_outputs(reset_cube=False)
        self.play_step = len(self.play_tokens)
        self._update_token_display()
        self._render_cubes()

    def load_skin_folder_prompt(self, parent_win):
        if not HAS_PILLOW:
            messagebox.showwarning("Pillow Required", "Pillow is needed to load JPG/PNG/GIF skins.\nInstall with: py -m pip install pillow", parent=parent_win)
            return
        messagebox.showinfo(
            "Skin Folder Naming Guide",
            "Select a folder containing image files named:\n"
            "White, Yellow, Green, Blue, Orange, Red\n\n"
            "Supported file types (can be mixed, e.g. White.jpg + Yellow.gif):\n"
            ".jpg, .jpeg, .png, .gif, .webp, .bmp (case-insensitive).\n\n"
            "Any missing faces will keep their solid color.",
            parent=parent_win,
        )
        folder = filedialog.askdirectory(parent=parent_win, title="Select Skin Folder")
        if not folder:
            return
        loaded, missing = self.skins.load_from_folder(folder)
        self.on_skins_updated()
        msg = f"Loaded ({len(loaded)}): {', '.join(loaded) if loaded else 'None'}"
        if missing:
            msg += f"\nMissing / Solid ({len(missing)}): {', '.join(missing)}"
        messagebox.showinfo("Skin Folder Loaded", msg, parent=parent_win)

    def save_custom_skin_prompt(self, parent_win):
        if not self.skins.has_any_skin():
            messagebox.showinfo("No Skin Loaded", "Apply an image or GIF to at least one cube face first.", parent=parent_win)
            return

        folder = filedialog.askdirectory(parent=parent_win, title="Select Folder to Save Custom Cube Skin")
        if not folder:
            return

        saved_faces = []
        try:
            for fkey in SKIN_FACE_ORDER:
                src = self.skins.faces[fkey]["path"]
                if src and os.path.exists(src):
                    ext = os.path.splitext(src)[1].lower()
                    dst = os.path.join(folder, f"{FACE_DEFS[fkey]['label']}{ext}")
                    if os.path.abspath(src) != os.path.abspath(dst):
                        shutil.copy2(src, dst)
                    saved_faces.append(FACE_DEFS[fkey]["label"])

            cfg = {
                "global_gaps": self.skins.global_gaps,
                "crop_mode": self.skins.crop_mode,
                "faces": {
                    fkey: {
                        "mode": self.skins.faces[fkey]["mode"],
                        "gaps": self.skins.faces[fkey]["gaps"],
                    }
                    for fkey in SKIN_FACE_ORDER
                },
            }
            with open(os.path.join(folder, "skin_config.json"), "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=2)

            messagebox.showinfo(
                "Custom Skin Saved",
                f"Saved {len(saved_faces)} face image(s) ({', '.join(saved_faces)}) and skin_config.json to:\n{folder}\n\n"
                "Use 'Load Skin Folder...' anytime to reload this skin.",
                parent=parent_win,
            )
        except Exception as exc:
            messagebox.showerror("Save Skin Error", f"Could not save custom skin:\n{exc}", parent=parent_win)

    def clear_all_skins(self):
        for fkey in SKIN_FACE_ORDER:
            self.skins.clear_face(fkey)
        self.on_skins_updated()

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
            self._update_outputs(reset_cube=False)
            self.play_timestamps = solve_info.get("timestamps", [])
            self.save_status_var.set(f"Loaded csTimer solve (scrambled + {len(self.play_tokens)} Bluetooth moves).")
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
        self._check_auto_hide_rear_for_gif()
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
    # Orientation, Outputs & Skin Performance Hooks
    # --------------------------------------------------------------------------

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
        self._render_cubes()

    def _on_top_selected(self, _e=None):
        self.top_var.set(self.top_combo.get()[0])
        self._update_outputs()
        self._render_cubes()

    def _set_front_top(self, f, t):
        self.front_var.set(f)
        self.front_combo.current(FACE_ORDER.index(f))
        self.top_var.set(t)
        self._update_top_options()
        self._update_outputs()
        self._snap_view(flat=False)

    def _snap_view(self, flat=False):
        self.rot_matrix = self._tilted_matrix_for(self.front_var.get(), self.top_var.get(), flat=flat)
        self._render_cubes()

    def _reset_default(self):
        self.zoom = 1.0
        self._set_front_top("F", "U")

    def _tilted_matrix_for(self, front_face, top_face, flat=False):
        v_F = FACE_DEFS[front_face]["normal"]
        v_U = FACE_DEFS[top_face]["normal"]
        v_R = vec_cross(v_U, v_F)
        M_flat = [list(v_R), list(v_U), list(v_F)]
        if flat:
            return M_flat
        return mat_mul(rot_x(math.radians(22)), mat_mul(rot_y(math.radians(-28)), M_flat))

    def _detect_view_faces(self):
        best_front = max(FACE_ORDER, key=lambda f: mat_vec(self.rot_matrix, FACE_DEFS[f]["normal"])[2])
        v_F = FACE_DEFS[best_front]["normal"]
        ortho = [f for f in FACE_ORDER if vec_dot(FACE_DEFS[f]["normal"], v_F) == 0]
        best_top = max(ortho, key=lambda f: mat_vec(self.rot_matrix, FACE_DEFS[f]["normal"])[1])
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

    def on_skins_updated(self):
        self.save_skin_settings()
        self._check_auto_hide_rear_for_gif()
        self._render_cubes()

    def _check_auto_hide_rear_for_gif(self):
        p = self.puzzle_var.get()
        if (
            self.settings.get("auto_hide_rear_big_gif", True)
            and p in ("5x5x5", "6x6x6", "7x7x7")
            and self.skins.has_animated_skin()
            and self.rear_split_var.get() > 0
        ):
            self._set_split_pct(0)

    # --------------------------------------------------------------------------
    # Viewport Split Layout
    # --------------------------------------------------------------------------

    def _set_split_pct(self, pct):
        self.rear_split_var.set(pct)
        self._on_split_changed()

    def _on_split_changed(self, _val=None):
        pct = self.rear_split_var.get()
        self.split_label_var.set("Rear Off | Main 100%" if pct == 0 else f"Rear {pct}% | Main {100 - pct}%")
        self._layout_viewports()
        self._schedule_render()

    def _layout_viewports(self):
        pct = self.rear_split_var.get()
        if pct <= 0:
            self.rear_canvas.place_forget()
            self.divider_line.place_forget()
            self.main_canvas.place(relx=0.0, rely=0.0, relwidth=1.0, relheight=1.0)
        else:
            r = pct / 100.0
            self.rear_canvas.place(relx=0.0, rely=0.0, relwidth=r, relheight=1.0)
            self.divider_line.place(relx=r, rely=0.0, width=2, relheight=1.0)
            self.main_canvas.place(relx=r, rely=0.0, relwidth=1.0 - r, relheight=1.0)

    # --------------------------------------------------------------------------
    # Playback & Animation Engine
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
    # Mouse Drag, Zoom & GIF Timer Loop
    # --------------------------------------------------------------------------

    def _on_left_press(self, event):
        shift_held = (event.state & 0x0001) != 0
        self.drag_mode = "roll" if shift_held else "orbit"
        self.is_dragging = True
        self.last_mouse = (event.x, event.y)

    def _on_right_press(self, event):
        self.drag_mode = "roll"
        self.is_dragging = True
        self.last_mouse = (event.x, event.y)

    def _on_mouse_release(self, _event):
        self.is_dragging = False

    def _on_mouse_drag(self, event):
        dx = event.x - self.last_mouse[0]
        dy = event.y - self.last_mouse[1]
        self.last_mouse = (event.x, event.y)

        sens = 0.0085 * self.settings.get("mouse_sens", 1.0)
        if self.drag_mode == "orbit":
            ry = rot_y(dx * sens)
            rx = rot_x(dy * sens)
            self.rot_matrix = orthonormalize_matrix(mat_mul(rx, mat_mul(ry, self.rot_matrix)))
        elif self.drag_mode == "roll":
            rz = rot_z(-dx * sens)
            self.rot_matrix = orthonormalize_matrix(mat_mul(rz, self.rot_matrix))
        self._render_cubes()

    def _on_mouse_wheel(self, event):
        self._adjust_zoom(1.08 if event.delta > 0 else 0.92)

    def _adjust_zoom(self, factor):
        self.zoom = max(0.5, min(2.2, self.zoom * factor))
        self._render_cubes()

    def _gif_tick_loop(self):
        has_anim = self.skins.has_animated_skin()
        fps = max(5, self.settings.get("gif_fps", 20))
        busy = self.anim_state is not None or (self.settings.get("pause_gifs_on_drag", True) and self.is_dragging)
        if has_anim and not self.pause_gifs_var.get() and not busy:
            if self.skins.advance_animations(time.perf_counter(), min_delay_s=1.0 / fps):
                self._render_cubes()
        interval_ms = max(16, int(1000 / fps)) if has_anim else 80
        self.root.after(interval_ms, self._gif_tick_loop)

    # --------------------------------------------------------------------------
    # 3D Rendering
    # --------------------------------------------------------------------------

    def _schedule_render(self):
        if not self._render_pending:
            self._render_pending = True
            self.root.after_idle(self._flush_scheduled_render)

    def _flush_scheduled_render(self):
        self._render_pending = False
        self._render_cubes()

    def _get_cam_dist(self):
        p = self.settings.get("perspective", "normal")
        if p == "low":
            return 16.0
        if p == "strong":
            return 6.2
        return 9.2

    def _project(self, pt3, cx, cy, scale, cam_dist):
        x, y, z = pt3
        persp = cam_dist / (cam_dist - z)
        return cx + x * scale * persp, cy - y * scale * persp

    def _render_cubes(self):
        self._render_pending = False
        pitch, yaw, roll = rotation_to_euler_deg(self.rot_matrix)
        self.euler_var.set(f"P: {pitch:+6.1f}°   Y: {yaw:+6.1f}°   R: {roll:+6.1f}°")
        angle, axis = rotation_to_axis_angle(self.rot_matrix)
        self.axis_angle_var.set(f"{angle:5.1f}°  around ({axis[0]:+.2f}, {axis[1]:+.2f}, {axis[2]:+.2f})")
        vf, vt = self._detect_view_faces()
        self.view_facing_var.set(f"Front: {FACE_DEFS[vf]['name']}  |  Top: {FACE_DEFS[vt]['name']}")

        show_rear = self.rear_split_var.get() > 0
        self._render_viewport(self.main_canvas, self.rot_matrix, "main", title="MAIN VIEW" if show_rear else None)
        if show_rear:
            rear_mat = mat_mul(rot_y(math.pi), self.rot_matrix)
            self._render_viewport(self.rear_canvas, rear_mat, "rear", title="REAR VIEW (Opposite 3 Faces)")

    def _render_viewport(self, canvas, rot_mat, tag_id, title=None):
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 24 or h < 24:
            return

        cx, cy = w / 2.0, h / 2.0
        cam_dist = self._get_cam_dist()
        base_factor = 0.232 if cam_dist >= 8.5 else 0.195
        scale = min(w, h) * base_factor * self.zoom
        cam_pos = (0.0, 0.0, cam_dist)

        use_tex_buffer = self.skins.has_any_skin()
        draw_items = self._collect_nxn_faces(rot_mat, cx, cy, scale, cam_pos, cam_dist, use_tex_buffer)
        draw_items.sort(key=lambda it: it[0])

        canvas.delete("all")
        letter_size = max(7, int(scale * 0.085))
        letters_to_draw = []
        show_letters = self.show_letters_var.get()

        if use_tex_buffer:
            bg_hex = canvas.cget("bg")
            frame_img = Image.new("RGBA", (w, h), hex_to_rgb(bg_hex) + (255,))
            draw = ImageDraw.Draw(frame_img)

            for _, base_pts, sticker in draw_items:
                if base_pts:
                    draw.polygon(base_pts, fill=(17, 17, 27, 255), outline=(0, 0, 0, 255))
                if sticker is not None:
                    s_pts, solid_hex, tex_img, src_uvs, letter, lpos = sticker
                    draw.polygon(s_pts, fill=hex_to_rgb(solid_hex) + (255,), outline=(24, 25, 38, 255))
                    if tex_img is not None:
                        self._paste_warped_sticker(frame_img, tex_img, s_pts, src_uvs)
                    if letter and show_letters and lpos is not None:
                        letters_to_draw.append((lpos[0], lpos[1], letter))

            tk_img = self._tk_imgs.get(tag_id)
            if tk_img is None or self._tk_img_sizes.get(tag_id) != (w, h):
                tk_img = ImageTk.PhotoImage(frame_img)
                self._tk_imgs[tag_id] = tk_img
                self._tk_img_sizes[tag_id] = (w, h)
            else:
                try:
                    tk_img.paste(frame_img)
                except Exception:
                    tk_img = ImageTk.PhotoImage(frame_img)
                    self._tk_imgs[tag_id] = tk_img
            canvas.create_image(0, 0, anchor="nw", image=tk_img)
        else:
            for _, base_pts, sticker in draw_items:
                if base_pts:
                    canvas.create_polygon([c for p in base_pts for c in p], fill="#11111B", outline="#000000", width=1)
                if sticker is not None:
                    s_pts, solid_hex, _, _, letter, lpos = sticker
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
            badge_sz = max(10, min(18, int(scale * 0.11)))

            for f_norm, text_lbl, accent in ((v_F, "FRONT", "#FFFFFF"), (v_U, "TOP", "#00F5D4")):
                fn_cam = mat_vec(rot_mat, f_norm)
                to_cam = (cam_pos[0] - fn_cam[0], cam_pos[1] - fn_cam[1], cam_pos[2] - fn_cam[2])
                if vec_dot(fn_cam, to_cam) > 0.18:
                    bx, by = self._project(mat_vec(rot_mat, vec_scale(f_norm, 1.04)), cx, cy, scale, cam_dist)
                    self._draw_face_badge(canvas, bx, by, text_lbl, ("Segoe UI", badge_sz, "bold"), fg=accent, border=accent)

        if title:
            canvas.create_text(10, 8, text=title, anchor="nw", font=("Segoe UI", 9, "bold"), fill="#9399B2")

    def _paste_warped_sticker(self, dst_img, src_img, dst_pts, src_uvs):
        xs = [p[0] for p in dst_pts]
        ys = [p[1] for p in dst_pts]
        min_x = max(0, int(math.floor(min(xs))))
        min_y = max(0, int(math.floor(min(ys))))
        max_x = min(dst_img.width, int(math.ceil(max(xs))) + 1)
        max_y = min(dst_img.height, int(math.ceil(max(ys))) + 1)
        bw, bh = max_x - min_x, max_y - min_y
        if bw < 2 or bh < 2:
            return

        sw, sh = src_img.size
        local_dst = [(x - min_x, y - min_y) for x, y in dst_pts]
        src_px = [(u * max(1, sw - 1), v * max(1, sh - 1)) for u, v in src_uvs]

        try:
            coeffs = compute_perspective_coeffs(local_dst, src_px)
        except Exception:
            return

        warped = src_img.transform((bw, bh), Image.Transform.PERSPECTIVE, coeffs, resample=Image.Resampling.BILINEAR)
        mask = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(mask).polygon(local_dst, fill=255)
        if warped.mode == "RGBA":
            comb_mask = ImageChops.darker(warped.getchannel("A"), mask)
            dst_img.paste(warped, (min_x, min_y), comb_mask)
        else:
            dst_img.paste(warped, (min_x, min_y), mask)

    def _collect_nxn_faces(self, rot_mat, cx, cy, scale, cam_pos, cam_dist, use_tex_buffer):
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
        uv_corners = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]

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

                fc_cam = (
                    c_cam[0] + fn_cam[0] * half_cubie,
                    c_cam[1] + fn_cam[1] * half_cubie,
                    c_cam[2] + fn_cam[2] * half_cubie,
                )
                to_cam = (cam_pos[0] - fc_cam[0], cam_pos[1] - fc_cam[1], cam_pos[2] - fc_cam[2])
                if vec_dot(fn_cam, to_cam) <= 0:
                    continue

                dist_sq = to_cam[0] ** 2 + to_cam[1] ** 2 + to_cam[2] ** 2
                seamless = st is not None and self.skins.face_is_seamless(st["orig_face"])

                if seamless and stickers_only:
                    base_pts = None
                else:
                    base_pts = [
                        self._project(
                            (
                                fc_cam[0] + fu_cam[0] * (su * half_cubie) + fv_cam[0] * (sv * half_cubie),
                                fc_cam[1] + fu_cam[1] * (su * half_cubie) + fv_cam[1] * (sv * half_cubie),
                                fc_cam[2] + fu_cam[2] * (su * half_cubie) + fv_cam[2] * (sv * half_cubie),
                            ),
                            cx, cy, scale, cam_dist,
                        )
                        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ]

                sticker = None
                if st is not None:
                    orig_f = st["orig_face"]
                    pad = 0.0 if seamless else (half_cubie * 0.14)
                    s_half = half_cubie - pad
                    sc_cam = (
                        fc_cam[0] + fn_cam[0] * 0.002,
                        fc_cam[1] + fn_cam[1] * 0.002,
                        fc_cam[2] + fn_cam[2] * 0.002,
                    )

                    s_pts = [
                        self._project(
                            (
                                sc_cam[0] + fu_cam[0] * (su * s_half) + fv_cam[0] * (sv * s_half),
                                sc_cam[1] + fu_cam[1] * (su * s_half) + fv_cam[1] * (sv * s_half),
                                sc_cam[2] + fu_cam[2] * (su * s_half) + fv_cam[2] * (sv * s_half),
                            ),
                            cx, cy, scale, cam_dist,
                        )
                        for su, sv in ((-1, 1), (-1, -1), (1, -1), (1, 1))
                    ]

                    tex_img = self.skins.get_sticker_tile(orig_f, n, st["col"], st["row"]) if use_tex_buffer else None
                    src_uvs = None
                    if tex_img is not None:
                        rot_k = st["rot_steps"] % 4
                        src_uvs = uv_corners[rot_k:] + uv_corners[:rot_k]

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
                        lpos = self._project(lpos_cam, cx, cy, scale, cam_dist)

                    sticker = (s_pts, st["color"], tex_img, src_uvs, st["letter"], lpos)

                draw_items.append((-dist_sq, base_pts, sticker))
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
