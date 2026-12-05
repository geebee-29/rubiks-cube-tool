# rubiks_cube_tool_v66.py

import csv
import ctypes
import json
import math
import os
import platform
import re
import shutil
import sys
import time
import tkinter as tk
from collections import OrderedDict, deque
from tkinter import filedialog, messagebox, ttk

try:
    import numpy as np
    HAS_NUMPY = True
    NUMPY_VERSION = getattr(np, "__version__", "Installed")
except ImportError:
    np = None
    HAS_NUMPY = False
    NUMPY_VERSION = "Not Installed"

try:
    from PIL import Image, ImageChops, ImageDraw, ImageTk
    import PIL
    HAS_PILLOW = True
    PILLOW_VERSION = getattr(PIL, "__version__", "Installed")
except ImportError:
    Image = ImageChops = ImageDraw = ImageTk = None
    HAS_PILLOW = False
    PILLOW_VERSION = "Not Installed"

try:
    import cv2
    HAS_OPENCV = True
    OPENCV_VERSION = getattr(cv2, "__version__", "Installed")
except ImportError:
    cv2 = None
    HAS_OPENCV = False
    OPENCV_VERSION = "Not Installed"

try:
    import moderngl
    HAS_MODERNGL = True
    MODERNGL_VERSION = getattr(moderngl, "__version__", "Installed")
except Exception:
    moderngl = None
    HAS_MODERNGL = False
    MODERNGL_VERSION = "Not Installed"

try:
    import av
    HAS_PYAV = True
    PYAV_VERSION = getattr(av, "__version__", "Installed")
except ImportError:
    av = None
    HAS_PYAV = False
    PYAV_VERSION = "Not Installed"


# ==============================================================================
# SECTION 1: cube_data (Static Data, Constants, Themes, Algorithms, Help Text)
# UI-agnostic — zero tkinter / Qt imports.
# ==============================================================================

APP_NAME = "Rubik's Cube Algorithm Translator and Solve Playback Machine 9000"
APP_VERSION = "6.6"

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".rubiks_cube_tool_settings.json")

PUZZLES = ["2x2x2", "3x3x3", "4x4x4", "5x5x5", "6x6x6", "7x7x7"]

DEFAULT_VIEW_ELEV = 20.0
DEFAULT_VIEW_YAW = -30.0
DEFAULT_PROJECTION = "persp"
DEFAULT_THEME = "Classic Dark"
REF_SPLIT_PCT = 25
ZOOM_MULT = 1.20

IMAGE_SKIN_EXTS = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp")
VIDEO_SKIN_EXTS = (".mp4", ".mov", ".webm", ".mkv", ".avi")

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

BUILTIN_SCHEMES = {
    "Classic Light": {
        "bg": "#ECEFF4", "panel": "#F7F9FC", "fg": "#1B1E28",
        "input_bg": "#FFFFFF", "input_fg": "#11131A", "border": "#C5CCD6", "accent": "#2563EB",
    },
    "Classic Dark": {
        "bg": "#161822", "panel": "#1F2230", "fg": "#E6EAF2",
        "input_bg": "#272B3B", "input_fg": "#F5F7FC", "border": "#3A4058", "accent": "#60A5FA",
    },
    "Obsidian High-Contrast": {
        "bg": "#0D0E12", "panel": "#16181F", "fg": "#F8FAFC",
        "input_bg": "#1E212B", "input_fg": "#FFFFFF", "border": "#475569", "accent": "#38BDF8",
    },
    "Warm Paper": {
        "bg": "#D9C3A5", "panel": "#E4D2B9", "fg": "#2C1D11",
        "input_bg": "#EDE0CC", "input_fg": "#22150B", "border": "#AD8F69", "accent": "#8B4E24",
    },
    "Beach": {
        "bg": "#F3E6AE", "panel": "#F7EDC1", "fg": "#10374F",
        "input_bg": "#FAF3D4", "input_fg": "#0B283A", "border": "#CBB976", "accent": "#008B9A",
    },
    "Sky Daydream": {
        "bg": "#A6CEEE", "panel": "#BCDCF5", "fg": "#0D2740",
        "input_bg": "#D1E8FA", "input_fg": "#091E33", "border": "#6EA3CE", "accent": "#155FA0",
    },
    "Mocha": {
        "bg": "#241A15", "panel": "#31241E", "fg": "#F3E6D8",
        "input_bg": "#3E2E26", "input_fg": "#FFF7EE", "border": "#6F5243", "accent": "#D49B6A",
    },
    "Evening": {
        "bg": "#1D172B", "panel": "#28203B", "fg": "#EFE9FA",
        "input_bg": "#33294B", "input_fg": "#FAF7FF", "border": "#5A4A80", "accent": "#F49D6E",
    },
    "Bubblegum": {
        "bg": "#FBCFE8", "panel": "#FCE7F3", "fg": "#500724",
        "input_bg": "#FFF5FA", "input_fg": "#3B071C", "border": "#F472B6", "accent": "#DB2777",
    },
    "Retro Synthwave": {
        "bg": "#120924", "panel": "#1C1033", "fg": "#F5F3FF",
        "input_bg": "#281748", "input_fg": "#FFFFFF", "border": "#7C3AED", "accent": "#F43F5E",
    },
    "Hacker Terminal": {
        "bg": "#050A05", "panel": "#0B140C", "fg": "#86EFAC",
        "input_bg": "#101E12", "input_fg": "#BBF7D0", "border": "#166534", "accent": "#22C55E",
    },
    "Mint Cream": {
        "bg": "#D1FAE5", "panel": "#ECFDF5", "fg": "#064E3B",
        "input_bg": "#F6FFFA", "input_fg": "#022C22", "border": "#6EE7B7", "accent": "#059669",
    },
    "Lavender Haze": {
        "bg": "#E9D5FF", "panel": "#F3E8FF", "fg": "#3B0764",
        "input_bg": "#FAF5FF", "input_fg": "#2E054E", "border": "#C084FC", "accent": "#7C3AED",
    },
    "Crimson": {
        "bg": "#1B0B0E", "panel": "#291116", "fg": "#FFF1F2",
        "input_bg": "#38181F", "input_fg": "#FFFFFF", "border": "#881337", "accent": "#E11D48",
    },
    "Nordic Frost": {
        "bg": "#2E3440", "panel": "#3B4252", "fg": "#ECEFF4",
        "input_bg": "#434C5E", "input_fg": "#F8FAFC", "border": "#4C566A", "accent": "#88C0D0",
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

PLAY_SOURCES = [
    ("Original Algorithm", "orig"),
    ("Re-oriented (Translated Position)", "reoriented"),
    ("Swapped L/R (Translated Position)", "mirror_sel"),
    ("Swapped L/R (Original Position)", "mirror_orig"),
    ("Reverse Order", "rev_order"),
    ("True Undo / Inverse", "undo"),
]

OUTPUT_META = [
    ("reoriented",  "Re-oriented (Translated Position):"),
    ("mirror_sel",  "Swapped L/R (Translated Position):"),
    ("mirror_orig", "Swapped L/R (Original Position):"),
    ("rev_order",   "Reverse Order (→ U' R' U R):"),
    ("undo",        "True Undo / Inverse (→ U R U' R'):"),
]

HELP_CONTROLS = """
MAIN CUBE MOUSE ROTATION (1-Axis Lock + Snap on Release)
Each left-click drag on the Main Cube locks onto a single axis (X, Y, or Z), turns continuously while held, and smoothly finishes to the nearest 90° face when released:
• Drag Left / Right across the cube -> Rotates around Y-axis (horizontal spin).
• Drag Up / Down on the LEFT half -> Rotates around X-axis (tilt forward / back).
• Drag Up / Down on the RIGHT half -> Rotates around Z-axis (clockwise / counter-clockwise roll).

VIEW -> CUBE VIEW...
• Projection: Switch between True Perspective (default) and Isometric View.
• Vertical Angle (0°–360°, default 20°) & Horizontal Angle (-180°–+180°, default -30°).

KEYBOARD SHORTCUTS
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
ORIGINAL POSITION vs TRANSLATED POSITION
• Original Position (and the Original Position cube on the right) defines the starting orientation for your Original Algorithm. Changing it only updates the right-side cube and recalculates translations—it does not rotate the Main Cube.
• Rotating the Main Cube selects the Translated Position. As Current View updates during rotation, Translated Position and Translated Algorithms update live.
• Output transformations under Translated Algorithms:
  1. Re-oriented (Translated Position): Exact same physical turns from the Main Cube's current Front & Top.
  2. Swapped L/R (Translated Position): Mirrors Left and Right sides in the Main Cube's view.
  3. Swapped L/R (Original Position): Mirrors Left and Right sides in Original Position.
  4. Reverse Order: Reverses move order without inverting turns.
  5. True Undo / Inverse: Reverses order AND inverts every turn.

LIBRARY & PLAYBACK FILES
• Built-in Basics, OLL (with 2-Look OLL listed first), and PLL (5 sets) are locked references. Click 'Save Copy to Custom' to save variations.
• File -> Preferences sets your Saved Alg folder, library format (.json, .txt, .csv, .md), and animation/GIF performance settings.
• File -> Load Playback File supports simple JSON/TXT/CSV/MD move files and csTimer JSON exports.
"""

HELP_SKINS = """
APPEARANCE MENU (15 Themes + Cube Skins)
• Select any of the 15 built-in colour themes directly under the Appearance menu (brightness-based contrast automatically adjusts text and accents).
• Appearance -> Cube Skins & GIFs... (requires Pillow) lets you apply custom images or animated GIFs to any face of the Main Cube.
• Supported file types: .jpg, .jpeg, .png, .gif (static & animated), .webp, .bmp (plus .mp4, .mov, .webm, .mkv, .avi when PyAV is installed).
• Formats can be mixed freely across sides (e.g., White.jpg, Yellow.gif, Green.png).
• Save Custom Cube Skin exports applied faces as White, Yellow, Green, Blue, Orange, Red plus skin_config.json.
• Picture Cube spans one image across the NxN face; Repeat Sticker repeats it on every sticker.

RENDERING ACCELERATION (Preferences -> Animation & GIF Performance)
• Auto (Best Available) automatically uses ModernGL (GPU) -> OpenCV (SIMD) -> Pillow (CPU), combined with stationary geometry caching and intact-face fast-path warping.
"""


# ==============================================================================
# SECTION 2: cube_engine (3D Math, Notation Translation, NxN Cube State)
# UI-agnostic — zero tkinter / Qt imports.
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
    return [
        [sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)]
        for i in range(3)
    ]

def mat_transpose(M):
    return [[M[j][i] for j in range(3)] for i in range(3)]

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

def build_view_base_matrix(elev_deg, yaw_deg):
    return mat_mul(rot_x(math.radians(elev_deg)), rot_y(math.radians(yaw_deg)))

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

def flat_matrix_for(front_face, top_face):
    v_F = FACE_DEFS[front_face]["normal"]
    v_U = FACE_DEFS[top_face]["normal"]
    v_R = vec_cross(v_U, v_F)
    return [list(v_R), list(v_U), list(v_F)]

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

def relative_orientation_seq(orig_front, orig_top, trans_front, trans_top):
    r_orig = flat_matrix_for(orig_front, orig_top)
    r_trans = flat_matrix_for(trans_front, trans_top)
    m_rel = mat_mul(r_trans, mat_transpose(r_orig))
    norm_to_face = {FACE_DEFS[f]["normal"]: f for f in FACE_ORDER}
    rel_f = norm_to_face[tuple(int(round(v)) for v in m_rel[2])]
    rel_t = norm_to_face[tuple(int(round(v)) for v in m_rel[1])]
    return ORIENTATION_TABLE[(rel_f, rel_t)]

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

MOVE_SLOT_BASE = {
    "R": "R", "r": "R", "Rw": "R", "x": "R",
    "L": "L", "l": "L", "Lw": "L", "M": "L",
    "U": "U", "u": "U", "Uw": "U", "y": "U",
    "D": "D", "d": "D", "Dw": "D", "E": "D",
    "F": "F", "f": "F", "Fw": "F", "S": "F", "z": "F",
    "B": "B", "b": "B", "Bw": "B",
}

def reorient_tokens_between(tokens, orig_front, orig_top, trans_front, trans_top):
    orig_basis = orientation_basis(orig_front, orig_top)
    trans_basis = orientation_basis(trans_front, trans_top)
    vec_to_trans_face = {vec: face for face, vec in trans_basis.items()}

    out = []
    for base, mod in tokens:
        prefix, core = split_move_prefix(base)
        orig_slot = MOVE_SLOT_BASE[core]
        axis_3d = orig_basis[orig_slot]
        new_face = vec_to_trans_face[axis_3d]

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


class NxNCubeState:
    def __init__(self, n=3):
        self.n = n
        self.cubies = []
        self.version = 0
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
        self.version += 1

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
        self.version += 1

    def intact_picture_faces(self):
        """Return dict {norm: orig_face} for faces where every sticker is in its original slot and unrotated."""
        n = self.n
        max_c = n - 1
        expected_count = n * n
        buckets = {norm: [] for norm in CUBIE_BASIS}

        for cubie in self.cubies:
            ix, iy, iz = cubie["pos"]
            for norm, st in cubie["stickers"].items():
                buckets[norm].append((ix, iy, iz, st))

        intact = {}
        for norm, entries in buckets.items():
            if len(entries) != expected_count:
                continue
            orig_f = entries[0][3]["orig_face"]
            u_vec, v_vec = CUBIE_BASIS[norm]
            ok = True
            for ix, iy, iz, st in entries:
                if st["orig_face"] != orig_f or st["rot_steps"] != 0:
                    ok = False
                    break
                lu = ix * u_vec[0] + iy * u_vec[1] + iz * u_vec[2]
                lv = ix * v_vec[0] + iy * v_vec[1] + iz * v_vec[2]
                if st["col"] != (lu + max_c) // 2 or st["row"] != (max_c - lv) // 2:
                    ok = False
                    break
            if ok:
                intact[norm] = orig_f
        return intact


# ==============================================================================
# SECTION 3: cube_io (Settings, Algorithm Libraries, csTimer, Colour Helpers)
# UI-agnostic — zero tkinter / Qt imports.
# ==============================================================================

def hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    except Exception:
        return (200, 200, 200)

def is_color_dark(hex_col):
    r, g, b = hex_to_rgb(hex_col)
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
    return lum < 0.52

def contrast_fg(bg_hex):
    return "#FFFFFF" if is_color_dark(bg_hex) else "#11111B"

def default_settings_dict():
    return {
        "alg_dir": APP_DIR,
        "alg_format": "json",
        "puzzle": "3x3x3",
        "controls_on_left": False,
        "projection": DEFAULT_PROJECTION,
        "view_angle_deg": DEFAULT_VIEW_ELEV,
        "view_yaw_deg": DEFAULT_VIEW_YAW,
        "pause_gifs_on_drag": True,
        "gif_res": 512,
        "gif_fps": 20,
        "anim_mode": "smooth",
        "render_backend": "auto",
        "mouse_sens": 1.0,
        "theme": DEFAULT_THEME,
        "output_visible": {k: True for k, _ in OUTPUT_META},
        "skins": {
            "global_gaps": "gapped",
            "crop_mode": "crop",
            "faces": {f: {"path": "", "mode": "Picture Cube", "gaps": "inherit"} for f in SKIN_FACE_ORDER},
        },
    }

def load_settings_file(path=SETTINGS_FILE):
    d = default_settings_dict()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            for k in d:
                if k in loaded:
                    if isinstance(loaded[k], dict) and isinstance(d[k], dict):
                        d[k].update(loaded[k])
                    else:
                        d[k] = loaded[k]
            if "theme" not in loaded:
                mode = loaded.get("active_mode", "dark")
                cand = loaded.get("dark_scheme" if mode == "dark" else "light_scheme", DEFAULT_THEME)
                d["theme"] = cand if cand in BUILTIN_SCHEMES else DEFAULT_THEME
            if d.get("theme") not in BUILTIN_SCHEMES:
                d["theme"] = DEFAULT_THEME
            if d.get("projection") not in ("iso", "persp"):
                d["projection"] = DEFAULT_PROJECTION
            if d.get("render_backend") not in ("auto", "moderngl", "opencv", "pillow"):
                d["render_backend"] = "auto"
            elev = float(d.get("view_angle_deg", DEFAULT_VIEW_ELEV))
            d["view_angle_deg"] = elev if 0.0 <= elev <= 360.0 else DEFAULT_VIEW_ELEV
            yaw = float(d.get("view_yaw_deg", DEFAULT_VIEW_YAW))
            d["view_yaw_deg"] = yaw if -180.0 <= yaw <= 180.0 else DEFAULT_VIEW_YAW
        except Exception:
            pass
    return d

def save_settings_file(settings, path=SETTINGS_FILE):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
        return True, ""
    except Exception as exc:
        return False, str(exc)

def read_library_file(path):
    """Parse JSON/CSV/TXT/MD algorithm library. Returns (ok, custom_list, basics_list, err_msg)."""
    ext = os.path.splitext(path)[1].lower()
    custom_out, basics_out = [], []
    try:
        if ext == ".json":
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "custom" in data:
                return True, list(data.get("custom", [])), list(data.get("user_basics", [])), ""
            if isinstance(data, list):
                for d in data:
                    if "name" in d and "alg" in d:
                        entry = {"name": d["name"], "alg": d["alg"]}
                        (basics_out if d.get("category") == "Basics" else custom_out).append(entry)
                return True, custom_out, basics_out, ""
        elif ext == ".csv":
            with open(path, "r", encoding="utf-8", newline="") as f:
                for row in csv.DictReader(f):
                    if row.get("Name"):
                        entry = {"name": row["Name"], "alg": row.get("Algorithm", "").replace("\\n", "\n")}
                        (basics_out if row.get("Category", "Custom") == "Basics" else custom_out).append(entry)
            return True, custom_out, basics_out, ""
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
                    entry = {"name": title, "alg": alg_body}
                    (basics_out if cat == "Basics" else custom_out).append(entry)
            return True, custom_out, basics_out, ""
        return True, custom_out, basics_out, ""
    except Exception as exc:
        return False, [], [], str(exc)

def write_library_file(path, custom_algs, user_basics):
    ext = os.path.splitext(path)[1].lower()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    try:
        if ext == ".json":
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"custom": custom_algs, "user_basics": user_basics}, f, indent=2)
        elif ext == ".csv":
            with open(path, "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["Category", "Name", "Algorithm"])
                for item in custom_algs:
                    w.writerow(["Custom", item["name"], item["alg"].replace("\n", "\\n")])
                for item in user_basics:
                    w.writerow(["Basics", item["name"], item["alg"].replace("\n", "\\n")])
        elif ext in (".txt", ".md"):
            chunks = []
            prefix = "## " if ext == ".md" else "# "
            for item in custom_algs:
                chunks.append(f"{prefix}[Custom] {item['name']}\n{item['alg']}")
            for item in user_basics:
                chunks.append(f"{prefix}[Basics] {item['name']}\n{item['alg']}")
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n---\n".join(chunks) + ("\n" if chunks else ""))
        return True, ""
    except Exception as exc:
        return False, str(exc)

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


# ==============================================================================
# SECTION 4: cube_skins (Image, Animated GIF & Optional PyAV Video Manager)
# UI-agnostic — zero tkinter / ImageTk / Qt imports.
# ==============================================================================

class SkinManager:
    def __init__(self):
        self.faces = {
            f: {
                "path": "",
                "mode": "Picture Cube",
                "gaps": "inherit",
                "frames": [],
                "np_frames": [],
                "delays": [],
                "is_animated": False,
                "has_alpha": False,
                "frame_idx": 0,
                "next_tick": 0.0,
                "version": 0,
            }
            for f in SKIN_FACE_ORDER
        }
        self.global_gaps = "gapped"
        self.crop_mode = "crop"
        self.static_res = 1024
        self.gif_res = 512
        self._tile_cache = OrderedDict()
        self._tile_cache_limit = 4096

    @staticmethod
    def supported_extensions():
        return IMAGE_SKIN_EXTS + (VIDEO_SKIN_EXTS if HAS_PYAV else ())

    def has_any_skin(self):
        return HAS_PILLOW and any(bool(self.faces[f]["frames"]) for f in SKIN_FACE_ORDER)

    def has_face_skin(self, fkey):
        return HAS_PILLOW and bool(self.faces[fkey]["frames"])

    def has_animated_skin(self):
        return HAS_PILLOW and any(self.faces[f]["is_animated"] for f in SKIN_FACE_ORDER)

    def face_is_animated(self, fkey):
        return self.faces[fkey]["is_animated"]

    def face_is_seamless(self, fkey):
        g = self.faces[fkey]["gaps"]
        if g == "seamless":
            return True
        if g == "gapped":
            return False
        return self.global_gaps == "seamless"

    def geometry_signature(self):
        return (
            self.global_gaps,
            self.crop_mode,
            tuple(
                (
                    f,
                    self.faces[f]["version"],
                    self.faces[f]["mode"],
                    self.faces[f]["gaps"],
                    self.faces[f]["is_animated"],
                    bool(self.faces[f]["frames"]),
                )
                for f in SKIN_FACE_ORDER
            ),
        )

    def _invalidate_face_cache(self, fkey):
        for k in [k for k in self._tile_cache if k[0] == fkey]:
            del self._tile_cache[k]

    def _prepare_frame(self, pil_img, target_size):
        img = pil_img.convert("RGBA")
        w, h = img.size
        if self.crop_mode == "crop" and w != h:
            side = min(w, h)
            left = (w - side) // 2
            top = (h - side) // 2
            img = img.crop((left, top, left + side, top + side))
        return img.resize((target_size, target_size), Image.Resampling.LANCZOS)

    def _load_video_frames(self, path, target_res):
        frames, delays = [], []
        max_frames = 180
        with av.open(path) as container:
            stream = next((s for s in container.streams if s.type == "video"), None)
            if stream is None:
                raise ValueError("No video stream found in file.")
            fps = float(stream.average_rate) if stream.average_rate else 24.0
            delay_ms = max(30, int(round(1000.0 / max(1.0, fps))))
            for frame in container.decode(stream):
                frames.append(self._prepare_frame(frame.to_image(), target_res))
                delays.append(delay_ms)
                if len(frames) >= max_frames:
                    break
        if not frames:
            raise ValueError("Could not decode any video frames.")
        return frames, delays

    def load_face_file(self, fkey, path):
        if not HAS_PILLOW:
            return False, "Pillow is not installed in this Python environment.\nInstall with: py -m pip install pillow"
        if not path or not os.path.exists(path):
            self.clear_face(fkey)
            return False, "File not found."
        try:
            ext = os.path.splitext(path)[1].lower()
            if ext in VIDEO_SKIN_EXTS:
                if not HAS_PYAV:
                    return False, "PyAV is required for video skins.\nInstall with: py -m pip install av"
                frames, delays = self._load_video_frames(path, self.gif_res)
            else:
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

            np_frames = []
            has_alpha = False
            if HAS_NUMPY:
                for fr in frames:
                    arr = np.ascontiguousarray(np.asarray(fr, dtype=np.uint8))
                    np_frames.append(arr)
                    if not has_alpha and arr[:, :, 3].min() < 255:
                        has_alpha = True
            else:
                for fr in frames:
                    lo, _ = fr.getchannel("A").getextrema()
                    if lo < 255:
                        has_alpha = True
                        break

            self._invalidate_face_cache(fkey)
            info = self.faces[fkey]
            info["path"] = path
            info["frames"] = frames
            info["np_frames"] = np_frames
            info["delays"] = delays
            info["is_animated"] = len(frames) > 1
            info["has_alpha"] = has_alpha
            info["frame_idx"] = 0
            info["next_tick"] = time.perf_counter() + (delays[0] / 1000.0 if delays else 0.06)
            info["version"] += 1
            return True, f"Loaded ({len(frames)} frame{'s' if len(frames) > 1 else ''})"
        except Exception as exc:
            self.clear_face(fkey)
            return False, str(exc)

    def clear_face(self, fkey):
        self._invalidate_face_cache(fkey)
        info = self.faces[fkey]
        info["path"] = ""
        info["frames"] = []
        info["np_frames"] = []
        info["delays"] = []
        info["is_animated"] = False
        info["has_alpha"] = False
        info["frame_idx"] = 0
        info["version"] += 1

    def reload_all(self):
        self._tile_cache.clear()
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

        exts = self.supported_extensions()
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

    def save_to_folder(self, folder):
        saved_faces = []
        try:
            for fkey in SKIN_FACE_ORDER:
                src = self.faces[fkey]["path"]
                if src and os.path.exists(src):
                    ext = os.path.splitext(src)[1].lower()
                    dst = os.path.join(folder, f"{FACE_DEFS[fkey]['label']}{ext}")
                    if os.path.abspath(src) != os.path.abspath(dst):
                        shutil.copy2(src, dst)
                    saved_faces.append(FACE_DEFS[fkey]["label"])

            cfg = {
                "global_gaps": self.global_gaps,
                "crop_mode": self.crop_mode,
                "faces": {
                    fkey: {
                        "mode": self.faces[fkey]["mode"],
                        "gaps": self.faces[fkey]["gaps"],
                    }
                    for fkey in SKIN_FACE_ORDER
                },
            }
            with open(os.path.join(folder, "skin_config.json"), "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=2)
            return True, saved_faces, ""
        except Exception as exc:
            return False, [], str(exc)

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

    def get_full_frame_pil(self, fkey):
        info = self.faces[fkey]
        if not info["frames"]:
            return None
        return info["frames"][info["frame_idx"] % len(info["frames"])]

    def get_full_frame_np(self, fkey):
        info = self.faces[fkey]
        if not info["np_frames"]:
            return None
        return info["np_frames"][info["frame_idx"] % len(info["np_frames"])]

    def get_sticker_tile_pil(self, fkey, n, col, row):
        info = self.faces[fkey]
        if not info["frames"]:
            return None
        fidx = info["frame_idx"] % len(info["frames"])
        img = info["frames"][fidx]
        if info["mode"] == "Repeat Sticker" or n == 1:
            return img

        ckey = (fkey, info["version"], fidx, n, col, row)
        cached = self._tile_cache.get(ckey)
        if cached is not None:
            self._tile_cache.move_to_end(ckey)
            return cached

        sw, sh = img.size
        x0, x1 = int(round(col * sw / n)), int(round((col + 1) * sw / n))
        y0, y1 = int(round(row * sh / n)), int(round((row + 1) * sh / n))
        tile = img.crop((x0, y0, max(x0 + 1, x1), max(y0 + 1, y1)))
        self._tile_cache[ckey] = tile
        if len(self._tile_cache) > self._tile_cache_limit:
            self._tile_cache.popitem(last=False)
        return tile

    def get_sticker_tile_np(self, fkey, n, col, row):
        info = self.faces[fkey]
        if not info["np_frames"]:
            return None
        arr = info["np_frames"][info["frame_idx"] % len(info["np_frames"])]
        if info["mode"] == "Repeat Sticker" or n == 1:
            return arr
        sh, sw = arr.shape[:2]
        x0, x1 = int(round(col * sw / n)), int(round((col + 1) * sw / n))
        y0, y1 = int(round(row * sh / n)), int(round((row + 1) * sh / n))
        return arr[y0:max(y0 + 1, y1), x0:max(x0 + 1, x1)]


# ==============================================================================
# SECTION 5: cube_renderer (3-Tier Viewport Renderer: ModernGL -> OpenCV -> Pillow)
# Includes stationary geometry/homography/mask/base-layer caching & intact-face fast path.
# ==============================================================================

_GL_SOLID_VS = """
#version 330
in vec4 in_clip;
in vec4 in_color;
out vec4 v_color;
void main() {
    gl_Position = in_clip;
    v_color = in_color;
}
"""

_GL_SOLID_FS = """
#version 330
in vec4 v_color;
out vec4 f_color;
void main() {
    f_color = v_color;
}
"""

_GL_TEX_VS = """
#version 330
in vec4 in_clip;
in vec2 in_uv;
out vec2 v_uv;
void main() {
    gl_Position = in_clip;
    v_uv = in_uv;
}
"""

_GL_TEX_FS = """
#version 330
uniform sampler2D u_tex;
in vec2 v_uv;
out vec4 f_color;
void main() {
    f_color = texture(u_tex, v_uv);
}
"""


class ModernGLBackend:
    """Offscreen GPU perspective-correct renderer using ModernGL + NumPy."""

    def __init__(self):
        self.available = HAS_MODERNGL and HAS_NUMPY and HAS_PILLOW
        self._initialized = False
        self.ctx = None
        self.solid_prog = None
        self.tex_prog = None
        self.fbo_size = (0, 0)
        self.msaa_fbo = None
        self.msaa_rb = None
        self.resolve_fbo = None
        self.resolve_tex = None
        self.face_textures = {}  # fkey -> (version, frame_idx, size, gl_tex)

    def _ensure_init(self):
        if self._initialized:
            return self.available
        self._initialized = True
        if not self.available:
            return False
        try:
            self.ctx = moderngl.create_standalone_context()
            self.ctx.disable(moderngl.DEPTH_TEST)
            self.ctx.disable(moderngl.CULL_FACE)
            self.ctx.enable(moderngl.BLEND)
            self.ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
            self.solid_prog = self.ctx.program(vertex_shader=_GL_SOLID_VS, fragment_shader=_GL_SOLID_FS)
            self.tex_prog = self.ctx.program(vertex_shader=_GL_TEX_VS, fragment_shader=_GL_TEX_FS)
            return True
        except Exception:
            self.available = False
            self.release()
            return False

    def _ensure_fbo(self, w, h):
        if self.fbo_size == (w, h) and self.resolve_fbo is not None:
            return
        for obj in (self.msaa_fbo, self.msaa_rb, self.resolve_fbo, self.resolve_tex):
            if obj is not None:
                try:
                    obj.release()
                except Exception:
                    pass
        self.msaa_fbo = self.msaa_rb = self.resolve_fbo = self.resolve_tex = None
        self.resolve_tex = self.ctx.texture((w, h), 4)
        self.resolve_fbo = self.ctx.framebuffer(color_attachments=[self.resolve_tex])
        try:
            samples = min(4, getattr(self.ctx, "max_samples", 4) or 0)
            if samples >= 2:
                self.msaa_rb = self.ctx.renderbuffer((w, h), 4, samples=samples)
                self.msaa_fbo = self.ctx.framebuffer(color_attachments=[self.msaa_rb])
        except Exception:
            self.msaa_fbo = self.msaa_rb = None
        self.fbo_size = (w, h)

    def _get_face_texture(self, skins, fkey):
        info = skins.faces[fkey]
        arr = skins.get_full_frame_np(fkey)
        if arr is None:
            return None
        ver = info["version"]
        fidx = info["frame_idx"] % len(info["np_frames"])
        th, tw = arr.shape[:2]
        entry = self.face_textures.get(fkey)

        if entry is None or entry[2] != (tw, th):
            if entry is not None:
                try:
                    entry[3].release()
                except Exception:
                    pass
            tex = self.ctx.texture((tw, th), 4, data=arr.tobytes())
            tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
            tex.repeat_x = False
            tex.repeat_y = False
            self.face_textures[fkey] = (ver, fidx, (tw, th), tex)
            return tex

        if entry[0] != ver or entry[1] != fidx:
            entry[3].write(arr.tobytes())
            self.face_textures[fkey] = (ver, fidx, (tw, th), entry[3])
        return entry[3]

    @staticmethod
    def _cam_to_clip(pt3, cx, cy, scale, w, h, is_persp):
        if is_persp:
            cam_dist = 8.5
            wc = cam_dist - pt3[2]
            xc = (2.0 * (cx * wc + pt3[0] * scale * cam_dist) / w) - wc
            yc = (2.0 * (cy * wc - pt3[1] * scale * cam_dist) / h) - wc
            return (xc, yc, 0.0, wc)
        xc = (2.0 * (cx + pt3[0] * scale) / w) - 1.0
        yc = (2.0 * (cy - pt3[1] * scale) / h) - 1.0
        return (xc, yc, 0.0, 1.0)

    def _draw_solid_batch(self, verts_list, mode):
        if not verts_list:
            return
        data = np.array(verts_list, dtype=np.float32)
        vbo = self.ctx.buffer(data.tobytes())
        vao = self.ctx.simple_vertex_array(self.solid_prog, vbo, "in_clip", "in_color")
        vao.render(mode)
        vao.release()
        vbo.release()

    def _draw_tex_batch(self, tex, verts_list):
        if not verts_list or tex is None:
            return
        data = np.array(verts_list, dtype=np.float32)
        vbo = self.ctx.buffer(data.tobytes())
        vao = self.ctx.simple_vertex_array(self.tex_prog, vbo, "in_clip", "in_uv")
        tex.use(location=0)
        vao.render(moderngl.TRIANGLES)
        vao.release()
        vbo.release()

    def render_frame(self, w, h, bg_rgb, draw_batches, skins, is_persp):
        """draw_batches: list of (items, cx, cy, scale, use_skins_flag)."""
        if not self._ensure_init():
            return None
        try:
            self._ensure_fbo(w, h)
            target = self.msaa_fbo if self.msaa_fbo is not None else self.resolve_fbo
            target.use()
            self.ctx.viewport = (0, 0, w, h)
            self.ctx.clear(bg_rgb[0] / 255.0, bg_rgb[1] / 255.0, bg_rgb[2] / 255.0, 1.0)

            base_col = (17 / 255.0, 17 / 255.0, 27 / 255.0, 1.0)
            outline_col = (24 / 255.0, 25 / 255.0, 38 / 255.0, 1.0)
            tri_idx = (0, 1, 2, 0, 2, 3)

            # Collect commands preserving exact painter's order across overlapping items
            solid_tris = []
            solid_lines = []
            tex_run_face = None
            tex_run_verts = []

            def flush_solid():
                nonlocal solid_tris, solid_lines
                if solid_tris:
                    self._draw_solid_batch(solid_tris, moderngl.TRIANGLES)
                    solid_tris = []
                if solid_lines:
                    self._draw_solid_batch(solid_lines, moderngl.LINES)
                    solid_lines = []

            def flush_tex():
                nonlocal tex_run_face, tex_run_verts
                if tex_run_verts and tex_run_face is not None:
                    tex = self._get_face_texture(skins, tex_run_face)
                    self._draw_tex_batch(tex, tex_run_verts)
                tex_run_face = None
                tex_run_verts = []

            for items, cx, cy, scale, use_skins in draw_batches:
                for item in items:
                    base_cam = item["base_cam"]
                    if base_cam is not None:
                        if tex_run_verts:
                            flush_tex()
                        c4 = [self._cam_to_clip(p, cx, cy, scale, w, h, is_persp) for p in base_cam]
                        for k in tri_idx:
                            solid_tris.append(c4[k] + base_col)
                        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
                            solid_lines.append(c4[a] + (0.0, 0.0, 0.0, 1.0))
                            solid_lines.append(c4[b] + (0.0, 0.0, 0.0, 1.0))

                    st = item["sticker"]
                    if st is not None:
                        s_cam = st["s_cam"]
                        c4 = [self._cam_to_clip(p, cx, cy, scale, w, h, is_persp) for p in s_cam]
                        orig_f = st["orig_face"]
                        has_tex = use_skins and skins.has_face_skin(orig_f)

                        if not has_tex or skins.faces[orig_f]["has_alpha"]:
                            if tex_run_verts:
                                flush_tex()
                            r, g, b = hex_to_rgb(st["color"])
                            scol = (r / 255.0, g / 255.0, b / 255.0, 1.0)
                            for k in tri_idx:
                                solid_tris.append(c4[k] + scol)
                            if not st["seamless"]:
                                for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
                                    solid_lines.append(c4[a] + outline_col)
                                    solid_lines.append(c4[b] + outline_col)

                        if has_tex:
                            if solid_tris or solid_lines:
                                flush_solid()
                            if tex_run_face is not None and tex_run_face != orig_f:
                                flush_tex()
                            tex_run_face = orig_f
                            uvs = st["atlas_uvs"]
                            for k in tri_idx:
                                tex_run_verts.append(c4[k] + uvs[k])

            flush_solid()
            flush_tex()

            if self.msaa_fbo is not None:
                self.ctx.copy_framebuffer(self.resolve_fbo, self.msaa_fbo)
            raw = self.resolve_fbo.read(components=4, alignment=1)
            return Image.frombytes("RGBA", (w, h), raw)
        except Exception:
            self.available = False
            self.release()
            return None

    def release(self):
        for entry in self.face_textures.values():
            try:
                entry[3].release()
            except Exception:
                pass
        self.face_textures.clear()
        for obj in (self.msaa_fbo, self.msaa_rb, self.resolve_fbo, self.resolve_tex, self.solid_prog, self.tex_prog, self.ctx):
            if obj is not None:
                try:
                    obj.release()
                except Exception:
                    pass
        self.msaa_fbo = self.msaa_rb = self.resolve_fbo = self.resolve_tex = None
        self.solid_prog = self.tex_prog = self.ctx = None
        self.fbo_size = (0, 0)


class CubeRenderer:
    """Renders Main Cube + Original Position cube onto a Tkinter Canvas with 3-tier acceleration."""

    def __init__(self):
        self.gl_backend = ModernGLBackend()
        self._frame_tk_img = None
        self._frame_tk_size = None
        self._canvas_img_id = None
        self._last_geom_key = None
        self._cached_scene = None
        self._active_backend_label = "Tkinter Vector (No Skins)"

    def release(self):
        self.gl_backend.release()

    def invalidate_cache(self):
        self._last_geom_key = None
        self._cached_scene = None

    def active_backend_label(self):
        return self._active_backend_label

    def resolve_skin_backend(self, pref_backend):
        if pref_backend == "moderngl":
            if self.gl_backend.available:
                return "moderngl"
            return "opencv" if (HAS_OPENCV and HAS_NUMPY) else "pillow"
        if pref_backend == "opencv":
            return "opencv" if (HAS_OPENCV and HAS_NUMPY) else "pillow"
        if pref_backend == "pillow":
            return "pillow"
        # auto
        if self.gl_backend.available:
            return "moderngl"
        if HAS_OPENCV and HAS_NUMPY:
            return "opencv"
        return "pillow"

    @staticmethod
    def _project_pt(pt3, cx, cy, scale, is_persp):
        if is_persp:
            cam_dist = 8.5
            persp = cam_dist / (cam_dist - pt3[2])
            return cx + pt3[0] * scale * persp, cy - pt3[1] * scale * persp
        return cx + pt3[0] * scale, cy - pt3[1] * scale

    @staticmethod
    def _round_mat_key(M):
        return tuple(round(v, 5) for row in M for v in row)

    def _collect_nxn_faces(self, cube_state, rot_mat, cx, cy, scale, front_face, top_face,
                           projection, show_labels, anim_state, skins, use_skins, allow_intact_fastpath):
        n = cube_state.n
        half_cubie = 1.0 / n
        unit_step = 1.0 / n
        anim = anim_state
        stickers_only = anim is None
        is_persp = projection == "persp"
        cam_pos = (0.0, 0.0, 8.5)

        rot_basis = {
            norm: (
                mat_vec(rot_mat, norm),
                mat_vec(rot_mat, u_vec),
                mat_vec(rot_mat, v_vec),
            )
            for norm, (u_vec, v_vec) in CUBIE_BASIS.items()
        }

        intact_map = {}
        if allow_intact_fastpath and use_skins and anim is None:
            raw_intact = cube_state.intact_picture_faces()
            for norm, orig_f in raw_intact.items():
                if skins.has_face_skin(orig_f) and skins.faces[orig_f]["mode"] == "Picture Cube":
                    intact_map[norm] = orig_f

        v_F = FACE_DEFS[front_face]["normal"]
        v_U = FACE_DEFS[top_face]["normal"]
        uv_corners = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]

        draw_items = []
        intact_sticker_polys = {norm: [] for norm in intact_map}
        intact_depth_acc = {norm: [] for norm in intact_map}

        for cubie in cube_state.cubies:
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

                if is_persp:
                    to_cam = (cam_pos[0] - fc_cam[0], cam_pos[1] - fc_cam[1], cam_pos[2] - fc_cam[2])
                    if vec_dot(fn_cam, to_cam) <= 0:
                        continue
                    depth_key = -(to_cam[0] ** 2 + to_cam[1] ** 2 + to_cam[2] ** 2)
                else:
                    if fn_cam[2] <= 0.0:
                        continue
                    depth_key = fc_cam[2]

                seamless = use_skins and st is not None and skins.face_is_seamless(st["orig_face"])

                if seamless and stickers_only:
                    base_cam = None
                    base_pts = None
                else:
                    base_cam = [
                        (
                            fc_cam[0] + fu_cam[0] * (su * half_cubie) + fv_cam[0] * (sv * half_cubie),
                            fc_cam[1] + fu_cam[1] * (su * half_cubie) + fv_cam[1] * (sv * half_cubie),
                            fc_cam[2] + fu_cam[2] * (su * half_cubie) + fv_cam[2] * (sv * half_cubie),
                        )
                        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ]
                    base_pts = [self._project_pt(p, cx, cy, scale, is_persp) for p in base_cam]

                sticker_info = None
                if st is not None:
                    orig_f = st["orig_face"]
                    pad = 0.0 if seamless else (half_cubie * 0.14)
                    s_half = half_cubie - pad
                    sc_cam = (
                        fc_cam[0] + fn_cam[0] * 0.002,
                        fc_cam[1] + fn_cam[1] * 0.002,
                        fc_cam[2] + fn_cam[2] * 0.002,
                    )
                    s_cam = [
                        (
                            sc_cam[0] + fu_cam[0] * (su * s_half) + fv_cam[0] * (sv * s_half),
                            sc_cam[1] + fu_cam[1] * (su * s_half) + fv_cam[1] * (sv * s_half),
                            sc_cam[2] + fu_cam[2] * (su * s_half) + fv_cam[2] * (sv * s_half),
                        )
                        for su, sv in ((-1, 1), (-1, -1), (1, -1), (1, 1))
                    ]
                    s_pts = [self._project_pt(p, cx, cy, scale, is_persp) for p in s_cam]

                    rot_k = st["rot_steps"] % 4
                    tile_uvs = uv_corners[rot_k:] + uv_corners[:rot_k]

                    if use_skins and skins.has_face_skin(orig_f):
                        if skins.faces[orig_f]["mode"] == "Repeat Sticker" or n == 1:
                            u0, u1, v0, v1 = 0.0, 1.0, 0.0, 1.0
                        else:
                            u0, u1 = st["col"] / n, (st["col"] + 1) / n
                            v0, v1 = st["row"] / n, (st["row"] + 1) / n
                        raw_atlas = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
                        atlas_uvs = raw_atlas[rot_k:] + raw_atlas[:rot_k]
                    else:
                        atlas_uvs = tile_uvs

                    lpos = None
                    if st["letter"]:
                        lpos_cam = sc_cam
                        if show_labels and not is_moving:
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
                        lpos = self._project_pt(lpos_cam, cx, cy, scale, is_persp)

                    in_intact = norm in intact_map
                    if in_intact:
                        intact_sticker_polys[norm].append(s_pts)
                        intact_depth_acc[norm].append(depth_key)

                    sticker_info = {
                        "s_cam": s_cam,
                        "s_pts": s_pts,
                        "color": st["color"],
                        "orig_face": orig_f,
                        "col": st["col"],
                        "row": st["row"],
                        "n": n,
                        "tile_uvs": tile_uvs,
                        "atlas_uvs": atlas_uvs,
                        "letter": st["letter"],
                        "lpos": lpos,
                        "seamless": seamless,
                        "handled_by_intact": in_intact,
                    }

                draw_items.append({
                    "depth": depth_key,
                    "base_cam": base_cam,
                    "base_pts": base_pts,
                    "sticker": sticker_info,
                    "intact_face": None,
                })

        # Add 1 whole-face quad item per visible intact Picture Cube face
        for norm, orig_f in intact_map.items():
            polys = intact_sticker_polys[norm]
            if not polys:
                continue
            fn_cam, fu_cam, fv_cam = rot_basis[norm]
            fc_cam = (fn_cam[0] * 1.002, fn_cam[1] * 1.002, fn_cam[2] * 1.002)
            face_cam = [
                (
                    fc_cam[0] + fu_cam[0] * su + fv_cam[0] * sv,
                    fc_cam[1] + fu_cam[1] * su + fv_cam[1] * sv,
                    fc_cam[2] + fu_cam[2] * su + fv_cam[2] * sv,
                )
                for su, sv in ((-1.0, 1.0), (-1.0, -1.0), (1.0, -1.0), (1.0, 1.0))
            ]
            face_pts = [self._project_pt(p, cx, cy, scale, is_persp) for p in face_cam]
            draw_items.append({
                "depth": max(intact_depth_acc[norm]) + 1e-4,
                "base_cam": None,
                "base_pts": None,
                "sticker": None,
                "intact_face": {
                    "orig_face": orig_f,
                    "face_pts": face_pts,
                    "seamless": skins.face_is_seamless(orig_f),
                    "mask_polys": polys,
                    "uvs": uv_corners,
                },
            })

        draw_items.sort(key=lambda it: it["depth"])
        return draw_items

    # --- Precomputed Warp Spec (Cached Homography + Mask per Quad) ---

    @staticmethod
    def _build_warp_spec_cv2(w, h, dst_pts, src_uvs, sw, sh, mask_polys=None):
        xs = [p[0] for p in dst_pts]
        ys = [p[1] for p in dst_pts]
        min_x = max(0, int(math.floor(min(xs))))
        min_y = max(0, int(math.floor(min(ys))))
        max_x = min(w, int(math.ceil(max(xs))) + 1)
        max_y = min(h, int(math.ceil(max(ys))) + 1)
        bw, bh = max_x - min_x, max_y - min_y
        if bw < 2 or bh < 2:
            return None

        local_dst = np.array([(x - min_x, y - min_y) for x, y in dst_pts], dtype=np.float32)
        src_px = np.array([(u * max(1, sw - 1), v * max(1, sh - 1)) for u, v in src_uvs], dtype=np.float32)
        try:
            M = cv2.getPerspectiveTransform(src_px, local_dst)
        except Exception:
            return None

        poly_mask = np.zeros((bh, bw), dtype=np.uint8)
        if mask_polys is not None:
            pts_list = [np.round(np.array([(x - min_x, y - min_y) for x, y in poly], dtype=np.float32)).astype(np.int32) for poly in mask_polys]
            cv2.fillPoly(poly_mask, pts_list, 255)
        else:
            cv2.fillPoly(poly_mask, [np.round(local_dst).astype(np.int32)], 255)

        return (min_x, min_y, max_x, max_y, bw, bh, M, poly_mask, poly_mask > 0)

    @staticmethod
    def _apply_warp_cv2(frame_np, src_np, spec, has_alpha):
        min_x, min_y, max_x, max_y, bw, bh, M, poly_mask, mask_bool = spec
        warped = cv2.warpPerspective(src_np, M, (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        roi = frame_np[min_y:max_y, min_x:max_x]
        if not has_alpha:
            roi[mask_bool] = warped[mask_bool]
        else:
            alpha = np.minimum(warped[:, :, 3], poly_mask).astype(np.uint16)[:, :, None]
            inv_a = 255 - alpha
            roi[:, :, :3] = ((warped[:, :, :3].astype(np.uint16) * alpha + roi[:, :, :3].astype(np.uint16) * inv_a) // 255).astype(np.uint8)
            roi[:, :, 3] = 255

    @staticmethod
    def _build_warp_spec_pil(w, h, dst_pts, src_uvs, sw, sh, mask_polys=None):
        xs = [p[0] for p in dst_pts]
        ys = [p[1] for p in dst_pts]
        min_x = max(0, int(math.floor(min(xs))))
        min_y = max(0, int(math.floor(min(ys))))
        max_x = min(w, int(math.ceil(max(xs))) + 1)
        max_y = min(h, int(math.ceil(max(ys))) + 1)
        bw, bh = max_x - min_x, max_y - min_y
        if bw < 2 or bh < 2:
            return None

        local_dst = [(x - min_x, y - min_y) for x, y in dst_pts]
        src_px = [(u * max(1, sw - 1), v * max(1, sh - 1)) for u, v in src_uvs]
        try:
            coeffs = compute_perspective_coeffs(local_dst, src_px)
        except Exception:
            return None

        mask = Image.new("L", (bw, bh), 0)
        mdraw = ImageDraw.Draw(mask)
        if mask_polys is not None:
            for poly in mask_polys:
                mdraw.polygon([(x - min_x, y - min_y) for x, y in poly], fill=255)
        else:
            mdraw.polygon(local_dst, fill=255)
        return (min_x, min_y, bw, bh, coeffs, mask)

    @staticmethod
    def _apply_warp_pil(dst_img, src_img, spec, has_alpha):
        min_x, min_y, bw, bh, coeffs, mask = spec
        warped = src_img.transform((bw, bh), Image.Transform.PERSPECTIVE, coeffs, resample=Image.Resampling.BILINEAR)
        if has_alpha and warped.mode == "RGBA":
            comb = ImageChops.darker(warped.getchannel("A"), mask)
            dst_img.paste(warped, (min_x, min_y), comb)
        else:
            dst_img.paste(warped, (min_x, min_y), mask)

    # --- OpenCV Frame Builder (with Stationary Base-Layer + Animated Overlay Cache) ---

    def _build_cv2_scene_cache(self, w, h, bg_rgb, main_items, ref_items, skins):
        base_np = np.empty((h, w, 4), dtype=np.uint8)
        base_np[:, :, 0] = bg_rgb[0]
        base_np[:, :, 1] = bg_rgb[1]
        base_np[:, :, 2] = bg_rgb[2]
        base_np[:, :, 3] = 255

        anim_ops = []  # list of ("intact"|"tile", orig_f, n, col, row, spec, has_alpha)

        for items, is_main in ((main_items, True), (ref_items, False)):
            for it in items:
                if it["base_pts"]:
                    pts = np.round(np.array(it["base_pts"], dtype=np.float32)).astype(np.int32)
                    cv2.fillPoly(base_np, [pts], (17, 17, 27, 255))
                    cv2.polylines(base_np, [pts], True, (0, 0, 0, 255), 1, cv2.LINE_AA)

                st = it["sticker"]
                if st is not None:
                    r, g, b = hex_to_rgb(st["color"])
                    pts = np.round(np.array(st["s_pts"], dtype=np.float32)).astype(np.int32)
                    cv2.fillPoly(base_np, [pts], (r, g, b, 255))
                    if not st["seamless"]:
                        cv2.polylines(base_np, [pts], True, (24, 25, 38, 255), 1, cv2.LINE_AA)

                    if is_main and not st["handled_by_intact"] and skins.has_face_skin(st["orig_face"]):
                        orig_f = st["orig_face"]
                        tile_np = skins.get_sticker_tile_np(orig_f, st["n"], st["col"], st["row"])
                        if tile_np is not None:
                            sh, sw = tile_np.shape[:2]
                            spec = self._build_warp_spec_cv2(w, h, st["s_pts"], st["tile_uvs"], sw, sh)
                            if spec is not None:
                                has_a = skins.faces[orig_f]["has_alpha"]
                                if skins.face_is_animated(orig_f):
                                    anim_ops.append(("tile", orig_f, st["n"], st["col"], st["row"], spec, has_a))
                                else:
                                    self._apply_warp_cv2(base_np, tile_np, spec, has_a)

                iface = it["intact_face"]
                if is_main and iface is not None:
                    orig_f = iface["orig_face"]
                    full_np = skins.get_full_frame_np(orig_f)
                    if full_np is not None:
                        sh, sw = full_np.shape[:2]
                        mpolys = None if iface["seamless"] else iface["mask_polys"]
                        spec = self._build_warp_spec_cv2(w, h, iface["face_pts"], iface["uvs"], sw, sh, mask_polys=mpolys)
                        if spec is not None:
                            has_a = skins.faces[orig_f]["has_alpha"]
                            if skins.face_is_animated(orig_f):
                                anim_ops.append(("intact", orig_f, 1, 0, 0, spec, has_a))
                            else:
                                self._apply_warp_cv2(base_np, full_np, spec, has_a)

        return {"backend": "opencv", "base_np": base_np, "anim_ops": anim_ops}

    def _compose_cv2_from_cache(self, cache, skins):
        if not cache["anim_ops"]:
            return Image.fromarray(cache["base_np"], "RGBA")
        frame_np = cache["base_np"].copy()
        for kind, orig_f, n, col, row, spec, has_a in cache["anim_ops"]:
            src_np = skins.get_full_frame_np(orig_f) if kind == "intact" else skins.get_sticker_tile_np(orig_f, n, col, row)
            if src_np is not None:
                self._apply_warp_cv2(frame_np, src_np, spec, has_a)
        return Image.fromarray(frame_np, "RGBA")

    # --- Pillow Frame Builder (with Stationary Base-Layer + Animated Overlay Cache) ---

    def _build_pil_scene_cache(self, w, h, bg_rgb, main_items, ref_items, skins):
        base_img = Image.new("RGBA", (w, h), bg_rgb + (255,))
        draw = ImageDraw.Draw(base_img)
        anim_ops = []

        for items, is_main in ((main_items, True), (ref_items, False)):
            for it in items:
                if it["base_pts"]:
                    draw.polygon(it["base_pts"], fill=(17, 17, 27, 255), outline=(0, 0, 0, 255))

                st = it["sticker"]
                if st is not None:
                    r, g, b = hex_to_rgb(st["color"])
                    draw.polygon(st["s_pts"], fill=(r, g, b, 255), outline=None if st["seamless"] else (24, 25, 38, 255))
                    if is_main and not st["handled_by_intact"] and skins.has_face_skin(st["orig_face"]):
                        orig_f = st["orig_face"]
                        tile_pil = skins.get_sticker_tile_pil(orig_f, st["n"], st["col"], st["row"])
                        if tile_pil is not None:
                            sw, sh = tile_pil.size
                            spec = self._build_warp_spec_pil(w, h, st["s_pts"], st["tile_uvs"], sw, sh)
                            if spec is not None:
                                has_a = skins.faces[orig_f]["has_alpha"]
                                if skins.face_is_animated(orig_f):
                                    anim_ops.append(("tile", orig_f, st["n"], st["col"], st["row"], spec, has_a))
                                else:
                                    self._apply_warp_pil(base_img, tile_pil, spec, has_a)

                iface = it["intact_face"]
                if is_main and iface is not None:
                    orig_f = iface["orig_face"]
                    full_pil = skins.get_full_frame_pil(orig_f)
                    if full_pil is not None:
                        sw, sh = full_pil.size
                        mpolys = None if iface["seamless"] else iface["mask_polys"]
                        spec = self._build_warp_spec_pil(w, h, iface["face_pts"], iface["uvs"], sw, sh, mask_polys=mpolys)
                        if spec is not None:
                            has_a = skins.faces[orig_f]["has_alpha"]
                            if skins.face_is_animated(orig_f):
                                anim_ops.append(("intact", orig_f, 1, 0, 0, spec, has_a))
                            else:
                                self._apply_warp_pil(base_img, full_pil, spec, has_a)

        return {"backend": "pillow", "base_img": base_img, "anim_ops": anim_ops}

    def _compose_pil_from_cache(self, cache, skins):
        if not cache["anim_ops"]:
            return cache["base_img"]
        frame_img = cache["base_img"].copy()
        for kind, orig_f, n, col, row, spec, has_a in cache["anim_ops"]:
            src_img = skins.get_full_frame_pil(orig_f) if kind == "intact" else skins.get_sticker_tile_pil(orig_f, n, col, row)
            if src_img is not None:
                self._apply_warp_pil(frame_img, src_img, spec, has_a)
        return frame_img

    # --- Canvas Overlay Helpers ---

    def _draw_front_top_badges(self, canvas, rot_mat, front_face, top_face, cx, cy, scale, is_persp):
        v_F = FACE_DEFS[front_face]["normal"]
        v_U = FACE_DEFS[top_face]["normal"]
        badge_sz = max(7, min(18, int(scale * 0.105)))
        cam_pos = (0.0, 0.0, 8.5)

        for f_norm, text_lbl, accent in ((v_F, "FRONT", "#FFFFFF"), (v_U, "TOP", "#00F5D4")):
            fn_cam = mat_vec(rot_mat, f_norm)
            if is_persp:
                to_cam = (cam_pos[0] - fn_cam[0], cam_pos[1] - fn_cam[1], cam_pos[2] - fn_cam[2])
                visible = vec_dot(fn_cam, to_cam) > 0.18
            else:
                visible = fn_cam[2] > 0.16
            if visible:
                bx, by = self._project_pt(mat_vec(rot_mat, vec_scale(f_norm, 1.04)), cx, cy, scale, is_persp)
                self._draw_face_badge(canvas, bx, by, text_lbl, ("Segoe UI", badge_sz, "bold"), fg=accent, border=accent)

    @staticmethod
    def _draw_face_badge(canvas, x, y, text, font, fg="#FFFFFF", border="#FFFFFF"):
        txt_id = canvas.create_text(x, y, text=text, font=font, fill=fg)
        bbox = canvas.bbox(txt_id)
        if bbox:
            rect_id = canvas.create_rectangle(
                bbox[0] - 8, bbox[1] - 3, bbox[2] + 8, bbox[3] + 3,
                fill="#11111B", outline=border, width=2,
            )
            canvas.tag_raise(txt_id, rect_id)

    @staticmethod
    def _draw_shadow_text(canvas, x, y, text, font, fill="#FFFFFF"):
        canvas.create_text(x + 1, y + 1, text=text, font=font, fill="#000000")
        canvas.create_text(x - 1, y - 1, text=text, font=font, fill="#000000")
        canvas.create_text(x, y, text=text, font=font, fill=fill)

    def _blit_pil_to_canvas(self, canvas, frame_img, w, h, in_place):
        if in_place and self._canvas_img_id is not None and self._frame_tk_img is not None and self._frame_tk_size == (w, h):
            try:
                self._frame_tk_img.paste(frame_img)
                return True
            except Exception:
                pass
        if self._frame_tk_img is None or self._frame_tk_size != (w, h):
            self._frame_tk_img = ImageTk.PhotoImage(frame_img)
            self._frame_tk_size = (w, h)
        else:
            try:
                self._frame_tk_img.paste(frame_img)
            except Exception:
                self._frame_tk_img = ImageTk.PhotoImage(frame_img)
        self._canvas_img_id = canvas.create_image(0, 0, anchor="nw", image=self._frame_tk_img)
        return False

    # --- Main Render Entrypoint ---

    def render(self, canvas, main_cube, ref_cube, rot_matrix, view_base_mat,
               orig_f, orig_t, trans_f, trans_t, projection, show_labels, show_letters,
               anim_state, skins, fg_hex, pref_backend="auto"):
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 24 or h < 24:
            return

        is_persp = projection == "persp"
        main_w = w * (1.0 - REF_SPLIT_PCT / 100.0)
        base_factor = (0.28 if not is_persp else 0.25) * ZOOM_MULT
        main_cx, main_cy = main_w / 2.0, h / 2.0
        main_scale = min(main_w, h) * base_factor

        main_right_est = main_cx + main_scale * 1.15
        avail_right_w = max(80.0, w - main_right_est)
        ref_cx = (main_right_est + w) / 2.0
        ref_cy = h / 2.0
        ref_scale = min(avail_right_w * 0.68, h) * base_factor

        ref_mat = mat_mul(view_base_mat, flat_matrix_for(orig_f, orig_t))
        bg_hex = canvas.cget("bg")
        bg_rgb = hex_to_rgb(bg_hex)
        use_tex = skins.has_any_skin()

        if not use_tex:
            self._active_backend_label = "Tkinter Vector (No Skins)"
            self._last_geom_key = None
            self._cached_scene = None
            self._canvas_img_id = None

            main_items = self._collect_nxn_faces(
                main_cube, rot_matrix, main_cx, main_cy, main_scale,
                trans_f, trans_t, projection, show_labels, anim_state, skins, False, False,
            )
            ref_items = self._collect_nxn_faces(
                ref_cube, ref_mat, ref_cx, ref_cy, ref_scale,
                orig_f, orig_t, projection, show_labels, None, skins, False, False,
            )

            canvas.delete("all")
            letters_to_draw = []
            main_letter_sz = max(7, int(main_scale * 0.088))
            ref_letter_sz = max(6, int(ref_scale * 0.088))

            for items, l_sz in ((main_items, main_letter_sz), (ref_items, ref_letter_sz)):
                for it in items:
                    if it["base_pts"]:
                        canvas.create_polygon([c for p in it["base_pts"] for c in p], fill="#11111B", outline="#000000", width=1)
                    st = it["sticker"]
                    if st is not None:
                        canvas.create_polygon([c for p in st["s_pts"] for c in p], fill=st["color"], outline="#181926", width=1)
                        if st["letter"] and show_letters and st["lpos"] is not None:
                            letters_to_draw.append((st["lpos"][0], st["lpos"][1], st["letter"], l_sz))

            self._draw_overlays(
                canvas, letters_to_draw, show_labels, rot_matrix, ref_mat,
                trans_f, trans_t, orig_f, orig_t, main_cx, main_cy, main_scale,
                ref_cx, ref_cy, ref_scale, avail_right_w, ref_items, fg_hex, is_persp,
            )
            return

        # Skinned Render Path (ModernGL -> OpenCV -> Pillow)
        backend = self.resolve_skin_backend(pref_backend)
        stationary = anim_state is None
        geom_key = (
            backend, w, h, projection,
            self._round_mat_key(rot_matrix),
            self._round_mat_key(ref_mat),
            main_cube.version, main_cube.n,
            orig_f, orig_t, trans_f, trans_t,
            show_labels, show_letters, bg_hex, fg_hex,
            skins.geometry_signature(),
        ) if stationary else None

        can_reuse_geom = (
            stationary
            and geom_key == self._last_geom_key
            and self._cached_scene is not None
            and self._canvas_img_id is not None
            and self._frame_tk_size == (w, h)
        )

        # --- Fast in-place GIF update when stationary geometry matches ---
        if can_reuse_geom:
            cache = self._cached_scene
            frame_img = None
            if cache["backend"] == "moderngl":
                frame_img = self.gl_backend.render_frame(w, h, bg_rgb, cache["gl_batches"], skins, is_persp)
                if frame_img is None:
                    # GPU context dropped; invalidate and re-render with fallback
                    self.invalidate_cache()
                    self.render(
                        canvas, main_cube, ref_cube, rot_matrix, view_base_mat,
                        orig_f, orig_t, trans_f, trans_t, projection, show_labels, show_letters,
                        anim_state, skins, fg_hex, pref_backend="opencv",
                    )
                    return
            elif cache["backend"] == "opencv":
                frame_img = self._compose_cv2_from_cache(cache, skins)
            else:
                frame_img = self._compose_pil_from_cache(cache, skins)

            if frame_img is not None and self._blit_pil_to_canvas(canvas, frame_img, w, h, in_place=True):
                return

        # --- Full geometry build + render ---
        allow_intact = backend in ("opencv", "pillow")
        main_items = self._collect_nxn_faces(
            main_cube, rot_matrix, main_cx, main_cy, main_scale,
            trans_f, trans_t, projection, show_labels, anim_state, skins, True, allow_intact,
        )
        ref_items = self._collect_nxn_faces(
            ref_cube, ref_mat, ref_cx, ref_cy, ref_scale,
            orig_f, orig_t, projection, show_labels, None, skins, False, False,
        )

        frame_img = None
        new_cache = None

        if backend == "moderngl":
            gl_batches = [
                (main_items, main_cx, main_cy, main_scale, True),
                (ref_items, ref_cx, ref_cy, ref_scale, False),
            ]
            frame_img = self.gl_backend.render_frame(w, h, bg_rgb, gl_batches, skins, is_persp)
            if frame_img is not None:
                self._active_backend_label = "ModernGL (GPU)"
                new_cache = {"backend": "moderngl", "gl_batches": gl_batches}
            else:
                # Fallback if GPU init failed
                backend = "opencv" if (HAS_OPENCV and HAS_NUMPY) else "pillow"
                main_items = self._collect_nxn_faces(
                    main_cube, rot_matrix, main_cx, main_cy, main_scale,
                    trans_f, trans_t, projection, show_labels, anim_state, skins, True, True,
                )

        if frame_img is None and backend == "opencv":
            try:
                new_cache = self._build_cv2_scene_cache(w, h, bg_rgb, main_items, ref_items, skins)
                frame_img = self._compose_cv2_from_cache(new_cache, skins)
                self._active_backend_label = "OpenCV + NumPy (SIMD)"
            except Exception:
                backend = "pillow"
                frame_img = None

        if frame_img is None:
            new_cache = self._build_pil_scene_cache(w, h, bg_rgb, main_items, ref_items, skins)
            frame_img = self._compose_pil_from_cache(new_cache, skins)
            self._active_backend_label = "Pillow (CPU)"

        canvas.delete("all")
        self._canvas_img_id = None
        self._blit_pil_to_canvas(canvas, frame_img, w, h, in_place=False)

        letters_to_draw = []
        main_letter_sz = max(7, int(main_scale * 0.088))
        ref_letter_sz = max(6, int(ref_scale * 0.088))
        if show_letters:
            for items, l_sz in ((main_items, main_letter_sz), (ref_items, ref_letter_sz)):
                for it in items:
                    st = it["sticker"]
                    if st is not None and st["letter"] and st["lpos"] is not None:
                        letters_to_draw.append((st["lpos"][0], st["lpos"][1], st["letter"], l_sz))

        self._draw_overlays(
            canvas, letters_to_draw, show_labels, rot_matrix, ref_mat,
            trans_f, trans_t, orig_f, orig_t, main_cx, main_cy, main_scale,
            ref_cx, ref_cy, ref_scale, avail_right_w, ref_items, fg_hex, is_persp,
        )

        if stationary:
            self._last_geom_key = (
                backend, w, h, projection,
                self._round_mat_key(rot_matrix),
                self._round_mat_key(ref_mat),
                main_cube.version, main_cube.n,
                orig_f, orig_t, trans_f, trans_t,
                show_labels, show_letters, bg_hex, fg_hex,
                skins.geometry_signature(),
            )
            self._cached_scene = new_cache
        else:
            self._last_geom_key = None
            self._cached_scene = None

    def _draw_overlays(self, canvas, letters_to_draw, show_labels, rot_matrix, ref_mat,
                       trans_f, trans_t, orig_f, orig_t, main_cx, main_cy, main_scale,
                       ref_cx, ref_cy, ref_scale, avail_right_w, ref_items, fg_hex, is_persp):
        for lx, ly, letter, l_sz in letters_to_draw:
            self._draw_shadow_text(canvas, lx, ly, letter, font=("Segoe UI", l_sz, "bold"))

        if show_labels:
            self._draw_front_top_badges(canvas, rot_matrix, trans_f, trans_t, main_cx, main_cy, main_scale, is_persp)
            self._draw_front_top_badges(canvas, ref_mat, orig_f, orig_t, ref_cx, ref_cy, ref_scale, is_persp)

        ref_ys = []
        for it in ref_items:
            if it["base_pts"]:
                ref_ys.extend(py for _, py in it["base_pts"])
            if it["sticker"] is not None:
                ref_ys.extend(py for _, py in it["sticker"]["s_pts"])
        ref_top_y = min(ref_ys) if ref_ys else (ref_cy - ref_scale)
        label_y = max(24, ref_top_y - 44)
        title_sz = min(24, max(14, int(avail_right_w / 14)))
        canvas.create_text(
            ref_cx, label_y,
            text="Original Position",
            font=("Segoe UI", title_sz, "bold"),
            fill=fg_hex,
        )


# ==============================================================================
# SECTION 6: cube_dialogs (Secondary Windows & Toolkit Window Helpers)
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


class CubeViewDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.title("Cube View")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.app = app
        self.configure(bg=app.get_active_scheme()["bg"])

        self._orig = {
            "projection": app.settings.get("projection", DEFAULT_PROJECTION),
            "view_angle_deg": float(app.settings.get("view_angle_deg", DEFAULT_VIEW_ELEV)),
            "view_yaw_deg": float(app.settings.get("view_yaw_deg", DEFAULT_VIEW_YAW)),
        }
        self._syncing = False

        main = ttk.Frame(self, padding=14)
        main.pack(fill=tk.BOTH, expand=True)

        proj_box = ttk.LabelFrame(main, text="Projection", padding=10)
        proj_box.pack(fill=tk.X, pady=(0, 10))
        self.proj_var = tk.StringVar(value=self._orig["projection"])
        ttk.Radiobutton(proj_box, text="True Perspective", variable=self.proj_var, value="persp", command=self._push_preview).pack(side=tk.LEFT, padx=(0, 20))
        ttk.Radiobutton(proj_box, text="Isometric View", variable=self.proj_var, value="iso", command=self._push_preview).pack(side=tk.LEFT)

        ang_box = ttk.LabelFrame(main, text="Viewing Angles (Live Preview)", padding=10)
        ang_box.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(ang_box, text="Vertical Angle (0° – 360°):").grid(row=0, column=0, sticky="w", pady=4)
        self.elev_slider_var = tk.DoubleVar(value=self._orig["view_angle_deg"])
        ttk.Scale(
            ang_box, from_=0.0, to=360.0, variable=self.elev_slider_var, length=230,
            command=lambda v: self._on_angle_slide("elev", v),
        ).grid(row=0, column=1, padx=8, pady=4, sticky="ew")
        self.elev_entry_var = tk.StringVar(value=f"{self._orig['view_angle_deg']:g}")
        elev_ent = ttk.Entry(ang_box, textvariable=self.elev_entry_var, width=8, font=("Consolas", 10))
        elev_ent.grid(row=0, column=2, pady=4)
        ttk.Label(ang_box, text="°").grid(row=0, column=3, padx=(2, 0), pady=4)
        elev_ent.bind("<KeyRelease>", lambda _e: self._on_angle_key("elev"))
        elev_ent.bind("<Return>", lambda _e: self._on_angle_commit("elev"))
        elev_ent.bind("<FocusOut>", lambda _e: self._on_angle_commit("elev"))

        ttk.Label(ang_box, text="Horizontal Angle (-180° – +180°):").grid(row=1, column=0, sticky="w", pady=4)
        self.yaw_slider_var = tk.DoubleVar(value=self._orig["view_yaw_deg"])
        ttk.Scale(
            ang_box, from_=-180.0, to=180.0, variable=self.yaw_slider_var, length=230,
            command=lambda v: self._on_angle_slide("yaw", v),
        ).grid(row=1, column=1, padx=8, pady=4, sticky="ew")
        self.yaw_entry_var = tk.StringVar(value=f"{self._orig['view_yaw_deg']:g}")
        yaw_ent = ttk.Entry(ang_box, textvariable=self.yaw_entry_var, width=8, font=("Consolas", 10))
        yaw_ent.grid(row=1, column=2, pady=4)
        ttk.Label(ang_box, text="°").grid(row=1, column=3, padx=(2, 0), pady=4)
        yaw_ent.bind("<KeyRelease>", lambda _e: self._on_angle_key("yaw"))
        yaw_ent.bind("<Return>", lambda _e: self._on_angle_commit("yaw"))
        yaw_ent.bind("<FocusOut>", lambda _e: self._on_angle_commit("yaw"))
        ang_box.columnconfigure(1, weight=1)

        self.err_var = tk.StringVar()
        ttk.Label(main, textvariable=self.err_var, foreground="#DC2626").pack(anchor="w", pady=(0, 6))

        btns = ttk.Frame(main)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Set to Default", command=self._on_default).pack(side=tk.LEFT)
        ttk.Button(btns, text="Cancel", command=self._on_cancel).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btns, text="Set As", command=self._on_set_as).pack(side=tk.RIGHT)

        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        center_window_on_parent(self, app.root, 580, 265)

    def _on_angle_slide(self, which, val):
        if self._syncing:
            return
        self._syncing = True
        ang = round(float(val), 1)
        if which == "elev":
            self.elev_entry_var.set(f"{ang:g}")
        else:
            self.yaw_entry_var.set(f"{ang:g}")
        self.err_var.set("")
        self._syncing = False
        self._push_preview()

    def _parse_field(self, which):
        if which == "elev":
            raw = self.elev_entry_var.get().strip()
            if not raw:
                return None
            val = float(raw)
            if not (0.0 <= val <= 360.0):
                raise ValueError("Vertical angle must be between 0° and 360°.")
            return val
        raw = self.yaw_entry_var.get().strip()
        if not raw or raw in ("-", "+"):
            return None
        val = float(raw)
        if not (-180.0 <= val <= 180.0):
            raise ValueError("Horizontal angle must be between -180° and +180°.")
        return val

    def _on_angle_key(self, which):
        if self._syncing:
            return
        try:
            val = self._parse_field(which)
            if val is None:
                return
            self._syncing = True
            if which == "elev":
                self.elev_slider_var.set(val)
            else:
                self.yaw_slider_var.set(val)
            self.err_var.set("")
            self._syncing = False
            self._push_preview()
        except ValueError:
            pass

    def _on_angle_commit(self, which):
        try:
            val = self._parse_field(which)
            if val is None:
                return
            self._syncing = True
            if which == "elev":
                self.elev_slider_var.set(val)
                self.elev_entry_var.set(f"{val:g}")
            else:
                self.yaw_slider_var.set(val)
                self.yaw_entry_var.set(f"{val:g}")
            self.err_var.set("")
            self._syncing = False
            self._push_preview()
        except ValueError as exc:
            self.err_var.set(str(exc))

    def _push_preview(self):
        self.app.preview_cube_view(
            projection=self.proj_var.get(),
            elev_deg=round(float(self.elev_slider_var.get()), 2),
            yaw_deg=round(float(self.yaw_slider_var.get()), 2),
        )

    def _on_default(self):
        self._syncing = True
        self.proj_var.set(DEFAULT_PROJECTION)
        self.elev_slider_var.set(DEFAULT_VIEW_ELEV)
        self.elev_entry_var.set(f"{DEFAULT_VIEW_ELEV:g}")
        self.yaw_slider_var.set(DEFAULT_VIEW_YAW)
        self.yaw_entry_var.set(f"{DEFAULT_VIEW_YAW:g}")
        self.err_var.set("")
        self._syncing = False
        self._push_preview()

    def _on_set_as(self):
        try:
            elev = self._parse_field("elev")
            yaw = self._parse_field("yaw")
            if elev is None or yaw is None:
                raise ValueError("Please enter valid numbers for both angles.")
        except ValueError as exc:
            self.err_var.set(str(exc))
            return

        self.app.apply_cube_view(
            projection=self.proj_var.get(),
            elev_deg=round(elev, 2),
            yaw_deg=round(yaw, 2),
            save=True,
        )
        self.destroy()

    def _on_cancel(self):
        self.app.preview_cube_view(**self._orig)
        self.destroy()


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

        ext_hint = ".jpg, .jpeg, .png, .gif (static & animated), .webp, .bmp"
        if HAS_PYAV:
            ext_hint += ", .mp4, .mov, .webm, .mkv, .avi (PyAV)"
        info_text = (
            f"Supported file types: {ext_hint}.\n"
            "Formats can be mixed freely across sides (for example: White.jpg, Yellow.gif, Green.png).\n"
            "When loading a Skin Folder, name files: White, Yellow, Green, Blue, Orange, Red."
        )
        ttk.Label(top_opts, text=info_text, wraplength=690).pack(anchor="w", pady=(6, 4))

        r3 = ttk.Frame(top_opts)
        r3.pack(fill=tk.X, pady=2)
        ttk.Button(r3, text="Load Skin Folder...", command=self._load_skin_folder).pack(side=tk.LEFT)
        self.save_skin_btn = ttk.Button(r3, text="Save Custom Cube Skin...", command=self._save_custom_skin)
        self.save_skin_btn.pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(r3, text="Clear All Skins", command=self._clear_all_skins).pack(side=tk.LEFT, padx=8)

        table = ttk.LabelFrame(s, text="Per-Side Custom Skins (Applied to Main Cube)", padding=8)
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

            ttk.Button(table, text="File Select...", command=lambda k=fkey: self._pick_face_file(k)).grid(row=idx, column=2, padx=2)
            ttk.Button(table, text="Clear", width=6, command=lambda k=fkey: self._clear_face(k)).grid(row=idx, column=3, padx=2)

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

        ttk.Button(s, text="Close", command=self.destroy).pack(anchor="e", pady=(10, 0))
        self._refresh_save_btn_state()
        center_window_on_parent(self, app.root, 780, 580)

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
        self.app.renderer.invalidate_cache()
        self.app._render_cubes()

    def _on_face_mode_gap(self, fkey):
        self.app.skins.faces[fkey]["mode"] = self.face_mode_vars[fkey].get()
        self.app.skins.faces[fkey]["gaps"] = self.face_gap_vars[fkey].get()
        self.app.save_skin_settings()
        self.app.renderer.invalidate_cache()
        self.app._render_cubes()

    def _pick_face_file(self, fkey):
        if not HAS_PILLOW:
            messagebox.showwarning("Pillow Required", "Pillow is needed to load JPG/PNG/GIF skins.\nInstall with: py -m pip install pillow", parent=self)
            return
        patterns = " ".join(f"*{ext}" for ext in SkinManager.supported_extensions())
        label = "Image / GIF / Video files" if HAS_PYAV else "Image / GIF files"
        path = filedialog.askopenfilename(
            parent=self,
            title=f"Select Skin for {FACE_DEFS[fkey]['name']}",
            filetypes=[(label, patterns), ("All files", "*.*")],
        )
        if path:
            ok, msg = self.app.skins.load_face_file(fkey, path)
            if ok:
                self.face_file_vars[fkey].set(os.path.basename(path))
                self.app.on_skins_updated()
                self._refresh_save_btn_state()
            else:
                messagebox.showerror("Skin Load Error", f"Could not load skin:\n{msg}", parent=self)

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


class PreferencesDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.title("Preferences")
        self.transient(parent)
        self.grab_set()
        self.app = app
        self.configure(bg=app.get_active_scheme()["bg"])

        nb = ttk.Notebook(self, padding=8)
        nb.pack(fill=tk.BOTH, expand=True)

        self.tab_files = ttk.Frame(nb, padding=12)
        self.tab_perf = ttk.Frame(nb, padding=12)
        nb.add(self.tab_files, text="Files & Storage")
        nb.add(self.tab_perf, text="Animation & GIF Performance")

        self._build_files_tab()
        self._build_perf_tab()

        bottom = ttk.Frame(self, padding=(10, 0, 10, 10))
        bottom.pack(fill=tk.X)
        ttk.Button(bottom, text="Close", command=self.destroy).pack(side=tk.RIGHT)

        center_window_on_parent(self, app.root, 660, 520)

    def _build_files_tab(self):
        f = self.tab_files
        ttk.Label(f, text="Saved Algorithms Folder:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        dir_row = ttk.Frame(f)
        dir_row.pack(fill=tk.X, pady=(4, 12))
        self.dir_var = tk.StringVar(value=self.app.settings["alg_dir"])
        ttk.Entry(dir_row, textvariable=self.dir_var, state="readonly").pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(dir_row, text="Browse Folder...", command=self._choose_alg_dir).pack(side=tk.RIGHT, padx=(6, 0))

        ttk.Label(f, text="Default Algorithm Library File Format:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.fmt_var = tk.StringVar(value=self.app.settings["alg_format"])
        for label, val in [
            ("JSON (.json) — Recommended (preserves categories & multi-line)", "json"),
            ("Plain Text (.txt) — Human-readable blocks", "txt"),
            ("CSV (.csv) — Excel / Google Sheets compatible", "csv"),
            ("Markdown (.md) — Formatted notes", "md"),
        ]:
            ttk.Radiobutton(f, text=label, variable=self.fmt_var, value=val, command=self._save_file_prefs).pack(anchor="w", pady=2)

        self.file_note_var = tk.StringVar(value=f"Active library path: {self.app.get_library_filepath()}")
        ttk.Label(f, textvariable=self.file_note_var, wraplength=600).pack(anchor="w", pady=(14, 0))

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

        self.file_note_var.set(f"Active library path: {self.app.get_library_filepath()}")
        return True

    def _build_perf_tab(self):
        p = self.tab_perf
        perf = self.app.settings

        vp_box = ttk.LabelFrame(p, text="Animation & Mouse", padding=10)
        vp_box.pack(fill=tk.X, pady=(0, 10))

        r_anim = ttk.Frame(vp_box)
        r_anim.pack(fill=tk.X, pady=3)
        ttk.Label(r_anim, text="Move Animation Mode:").pack(side=tk.LEFT)
        self.anim_mode_var = tk.StringVar(value=perf.get("anim_mode", "smooth"))
        for val, lbl in [("smooth", "Smooth (60 FPS)"), ("balanced", "Balanced (30 FPS)"), ("instant", "Instant Snap")]:
            ttk.Radiobutton(r_anim, text=lbl, variable=self.anim_mode_var, value=val, command=self._save_perf).pack(side=tk.LEFT, padx=8)

        r_sens = ttk.Frame(vp_box)
        r_sens.pack(fill=tk.X, pady=4)
        ttk.Label(r_sens, text="Mouse Drag Sensitivity:").pack(side=tk.LEFT)
        self.sens_var = tk.DoubleVar(value=perf.get("mouse_sens", 1.0))
        ttk.Scale(r_sens, from_=0.4, to=2.0, variable=self.sens_var, length=180, command=lambda _v: self._save_perf()).pack(side=tk.LEFT, padx=8)

        gif_box = ttk.LabelFrame(p, text="Animated GIF & Skin Performance", padding=10)
        gif_box.pack(fill=tk.X)

        self.pause_drag_var = tk.BooleanVar(value=perf.get("pause_gifs_on_drag", True))
        ttk.Checkbutton(
            gif_box,
            text="Pause Animated GIFs while dragging cube or turning layers",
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
        row_fps.pack(fill=tk.X, pady=(4, 4))
        ttk.Label(row_fps, text="GIF Frame Rate Cap:").pack(side=tk.LEFT)
        self.gif_fps_var = tk.IntVar(value=perf.get("gif_fps", 20))
        for fps_val, lbl in [(12, "12 FPS (Eco)"), (20, "20 FPS (Smooth)"), (30, "30 FPS (Max)")]:
            ttk.Radiobutton(row_fps, text=lbl, variable=self.gif_fps_var, value=fps_val, command=self._save_perf).pack(side=tk.LEFT, padx=8)

        row_be = ttk.Frame(gif_box)
        row_be.pack(fill=tk.X, pady=(4, 2))
        ttk.Label(row_be, text="Skin Render Backend:").pack(side=tk.LEFT)
        self.backend_var = tk.StringVar(value=perf.get("render_backend", "auto"))
        backends = [
            ("auto", "Auto (Best)", True),
            ("moderngl", "ModernGL (GPU)", self.app.renderer.gl_backend.available),
            ("opencv", "OpenCV (SIMD)", HAS_OPENCV and HAS_NUMPY),
            ("pillow", "Pillow (CPU)", HAS_PILLOW),
        ]
        for val, lbl, enabled in backends:
            rb = ttk.Radiobutton(row_be, text=lbl, variable=self.backend_var, value=val, command=self._save_perf)
            if not enabled:
                rb.config(state=tk.DISABLED)
            rb.pack(side=tk.LEFT, padx=6)

        self.active_be_var = tk.StringVar()
        ttk.Label(gif_box, textvariable=self.active_be_var).pack(anchor="w", pady=(6, 0))
        self._refresh_backend_status()

    def _refresh_backend_status(self):
        resolved = self.app.renderer.resolve_skin_backend(self.backend_var.get())
        pretty = {"moderngl": "ModernGL (GPU)", "opencv": "OpenCV + NumPy (SIMD)", "pillow": "Pillow (CPU)"}.get(resolved, resolved)
        self.active_be_var.set(f"Active Skin Backend: {pretty}  •  Current Viewport: {self.app.renderer.active_backend_label()}")

    def _save_gif_res(self):
        new_res = self.gif_res_var.get()
        if self.app.skins.gif_res != new_res:
            self.app.skins.gif_res = new_res
            self.app.skins.reload_all()
        self._save_perf()

    def _save_perf(self):
        s = self.app.settings
        s["anim_mode"] = self.anim_mode_var.get()
        s["mouse_sens"] = round(self.sens_var.get(), 2)
        s["pause_gifs_on_drag"] = self.pause_drag_var.get()
        s["gif_res"] = self.gif_res_var.get()
        s["gif_fps"] = self.gif_fps_var.get()
        s["render_backend"] = self.backend_var.get()
        self.app.save_settings()
        self.app.renderer.invalidate_cache()
        self.app._render_cubes()
        self._refresh_backend_status()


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
            ("Controls & Cube View", HELP_CONTROLS),
            ("Move Notation (2x2–7x7)", HELP_NOTATION),
            ("Translation, Library & csTimer", HELP_OUTPUTS),
            ("Appearance & Cube Skins", HELP_SKINS),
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
            wraplength=480,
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
            wraplength=480,
        ).pack(fill=tk.X, pady=(0, 10))

        ttk.Label(
            box,
            text=(
                f"Python {platform.python_version()}  •  Tkinter {tk.TkVersion}\n"
                f"NumPy: {NUMPY_VERSION}  •  Pillow: {PILLOW_VERSION}\n"
                f"OpenCV: {OPENCV_VERSION}  •  ModernGL: {MODERNGL_VERSION}  •  PyAV: {PYAV_VERSION}"
            ),
            font=("Consolas", 9),
            justify=tk.CENTER,
        ).pack(pady=(0, 14))

        ttk.Button(box, text="OK", width=12, command=self.destroy).pack()
        center_window_on_parent(self, parent)


# ==============================================================================
# SECTION 7: main (Main Application Window & Event Coordinator)
# ==============================================================================

class RubiksCubeApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{APP_NAME} (v{APP_VERSION})")
        self.root.geometry("1340x880")
        self.root.minsize(1060, 720)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self.settings = load_settings_file()
        self.skins = SkinManager()
        self.skins.gif_res = self.settings.get("gif_res", 512)
        self._restore_skin_settings()

        self.renderer = CubeRenderer()

        self.custom_algs = []
        self.user_basics = []
        self._load_custom_library()

        self.active_alg_ref = ("locked", "Basics", "Sexy Move", "R U R' U'")
        self._updating_alg_widget = False

        self.puzzle_var = tk.StringVar(value=self.settings.get("puzzle", "3x3x3"))
        self.orig_front_var = tk.StringVar(value="F")
        self.orig_top_var = tk.StringVar(value="U")
        self.show_labels_var = tk.BooleanVar(value=True)
        self.show_letters_var = tk.BooleanVar(value=True)

        self.controls_on_left_var = tk.BooleanVar(value=self.settings.get("controls_on_left", False))

        self.projection = self.settings.get("projection", DEFAULT_PROJECTION)
        self.view_elev_deg = float(self.settings.get("view_angle_deg", DEFAULT_VIEW_ELEV))
        self.view_yaw_deg = float(self.settings.get("view_yaw_deg", DEFAULT_VIEW_YAW))

        self.view_base_mat = build_view_base_matrix(self.view_elev_deg, self.view_yaw_deg)
        self.view_front_dir = mat_vec(self.view_base_mat, (0.0, 0.0, 1.0))
        self.view_top_dir = mat_vec(self.view_base_mat, (0.0, 1.0, 0.0))

        self.theme_var = tk.StringVar(value=self.settings["theme"])

        self.show_playback_var = tk.BooleanVar(value=True)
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

        self.view_facing_var = tk.StringVar()
        self.rot_seq_var = tk.StringVar()
        self.face_map_var = tk.StringVar()

        p_str = self.puzzle_var.get()
        if p_str not in PUZZLES:
            p_str = "3x3x3"
            self.puzzle_var.set(p_str)
        self.nxn_cube = NxNCubeState(int(p_str[0]))
        self.ref_cube = NxNCubeState(int(p_str[0]))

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

        self.cube_orient_mat = flat_matrix_for("F", "U")
        self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
        self.cube_anim_state = None
        self.cube_anim_after_id = None
        self._last_trans_face = ("F", "U")

        self.drag_start = (0, 0)
        self.last_mouse = (0, 0)
        self.drag_axis = None
        self.drag_side = "left"
        self.drag_angle = 0.0
        self.is_dragging = False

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
        self._update_orig_top_options()
        self._update_outputs()
        self._apply_fixed_fonts()
        self.apply_active_theme()

        self.root.after(45, self._render_cubes)
        self._gif_tick_loop()

    def _on_close(self):
        self.renderer.release()
        self.root.destroy()

    # --------------------------------------------------------------------------
    # Settings, Themes & Persistence
    # --------------------------------------------------------------------------

    def save_settings(self):
        self.settings["puzzle"] = self.puzzle_var.get()
        self.settings["controls_on_left"] = self.controls_on_left_var.get()
        self.settings["theme"] = self.theme_var.get()
        self.settings["output_visible"] = {k: var.get() for k, var in self.output_visible_vars.items()}
        save_settings_file(self.settings)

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
        ok, custom_in, basics_in, err = read_library_file(path)
        if not ok:
            messagebox.showerror("Import Error", f"Could not read file:\n{err}")
            return
        if replace:
            self.custom_algs = custom_in
            self.user_basics = basics_in
        else:
            self.custom_algs.extend(custom_in)
            self.user_basics.extend(basics_in)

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
        ok, err = write_library_file(path, self.custom_algs, self.user_basics)
        if not ok:
            messagebox.showerror("Save Error", f"Could not save algorithms to {path}:\n{err}")

    # --- UI Themes (Brightness-Based Contrast) & Fixed 10pt Fonts ---
    def get_active_scheme(self):
        return BUILTIN_SCHEMES.get(self.theme_var.get(), BUILTIN_SCHEMES[DEFAULT_THEME])

    def _set_theme(self, name):
        self.theme_var.set(name)
        self.settings["theme"] = name
        self.save_settings()
        self.apply_active_theme()

    def reset_default_theme(self):
        self._set_theme(DEFAULT_THEME)

    def _apply_fixed_fonts(self):
        ui_fnt = ("Segoe UI", 10)
        ui_hdr_fnt = ("Segoe UI", 10, "bold")
        ui_sm_bold = ("Segoe UI", 9, "bold")
        mono_fnt = ("Consolas", 10)
        mono_lg_fnt = ("Consolas", 11, "bold")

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
        if hasattr(self, "trans_algs_heading"):
            self.trans_algs_heading.configure(font=ui_hdr_fnt)
        if hasattr(self, "name_entry"):
            self.name_entry.configure(font=ui_fnt)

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

        dark_bg = is_color_dark(bg)
        dark_panel = is_color_dark(panel)
        dark_in = is_color_dark(in_bg)
        accent_fg = contrast_fg(accent)

        self.active_theme = sc
        self.root.configure(bg=bg)
        set_windows_titlebar_dark(self.root, dark_bg)

        st.configure(".", background=bg, foreground=fg, bordercolor=border, troughcolor=panel, focuscolor=accent)
        st.configure("TFrame", background=bg)
        st.configure("TPanel.TFrame", background=panel)
        st.configure("TLabel", background=bg, foreground=fg)
        st.configure("TLabelframe", background=panel, foreground=fg, bordercolor=border, relief="solid", borderwidth=1)
        st.configure("TLabelframe.Label", background=panel, foreground=accent)
        st.configure("TButton", background=panel, foreground=fg, bordercolor=border, padding=(6, 3))
        st.map(
            "TButton",
            background=[("active", accent), ("pressed", accent)],
            foreground=[("disabled", border), ("active", accent_fg), ("pressed", accent_fg)],
        )
        st.configure("TMenubutton", background=in_bg, foreground=in_fg, bordercolor=border, padding=(6, 4))
        st.map("TMenubutton", background=[("active", panel)])
        st.configure("TEntry", fieldbackground=in_bg, foreground=in_fg, insertcolor=in_fg, bordercolor=border)
        st.configure("TCombobox", fieldbackground=in_bg, foreground=in_fg, background=panel, bordercolor=border, arrowcolor=fg)
        st.map("TCombobox", fieldbackground=[("readonly", in_bg)], foreground=[("readonly", in_fg)])
        st.configure("TCheckbutton", background=panel, foreground=fg)
        st.map("TCheckbutton", background=[("active", panel)])
        st.configure("TRadiobutton", background=panel, foreground=fg)
        st.configure("TScale", background=panel, troughcolor=bg)
        st.configure("TScrollbar", background=panel, troughcolor=bg, bordercolor=border, arrowcolor=fg)
        st.map("TScrollbar", background=[("active", accent), ("pressed", accent)])
        st.configure("TNotebook", background=bg, bordercolor=border)
        st.configure("TNotebook.Tab", background=panel, foreground=fg, padding=(10, 4))
        st.map("TNotebook.Tab", background=[("selected", accent)], foreground=[("selected", accent_fg)])
        st.configure("Treeview", background=in_bg, fieldbackground=in_bg, foreground=in_fg, bordercolor=border)
        st.configure("Treeview.Heading", background=panel, foreground=fg)

        if hasattr(self, "viewport_frame"):
            self.viewport_frame.configure(bg=border)
            self.main_canvas.configure(bg=panel)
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
                selectbackground=accent, selectforeground=accent_fg,
            )

        if hasattr(self, "token_text"):
            done_fg = "#4ADE80" if dark_in else "#15803D"
            self.token_text.tag_configure("done", foreground=done_fg)
            self.token_text.tag_configure("current", background=accent, foreground=accent_fg)
            self.token_text.tag_configure("todo", foreground=in_fg)

        if hasattr(self, "warn_lbl"):
            self.warn_lbl.configure(background=panel, foreground="#F87171" if dark_panel else "#DC2626")

        if hasattr(self, "themed_labels"):
            for lbl in self.themed_labels:
                lbl.configure(background=panel, foreground=fg)
        if hasattr(self, "trans_algs_heading"):
            self.trans_algs_heading.configure(background=panel, foreground=accent)
        if hasattr(self, "themed_panel_frames"):
            for fr in self.themed_panel_frames:
                fr.configure(style="TPanel.TFrame")
        if hasattr(self, "output_headers"):
            for hdr_lbl in self.output_headers.values():
                hdr_lbl.configure(background=panel, foreground=fg)

        self._apply_fixed_fonts()
        self.renderer.invalidate_cache()
        if hasattr(self, "main_canvas"):
            self._schedule_render()

    # --------------------------------------------------------------------------
    # Menu Bar (File, Puzzle, View, Appearance, Help)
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
        file_menu.add_command(label="Exit", command=self._on_close)
        menubar.add_cascade(label="File", menu=file_menu)

        # PUZZLE
        puzzle_menu = tk.Menu(menubar, tearoff=0)
        for p in PUZZLES:
            puzzle_menu.add_radiobutton(label=p, variable=self.puzzle_var, value=p, command=self._on_puzzle_changed)
        puzzle_menu.add_separator()
        puzzle_menu.add_command(label="Reset Cube to Solved (R)", command=self._reset_cube_playback)
        puzzle_menu.add_command(label="Apply Inverse Setup (Play Solves Cube)", command=self._apply_inverse_setup)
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

        view_menu.add_command(label="Cube View...", command=self._open_cube_view_dialog)
        view_menu.add_checkbutton(
            label="Controls on Left Side",
            variable=self.controls_on_left_var,
            command=self._apply_workspace_side,
        )
        view_menu.add_separator()
        view_menu.add_command(label="Reset View (Match Original Position)", command=self._reset_view_only)
        view_menu.add_separator()
        view_menu.add_checkbutton(label="FRONT / TOP Labels", variable=self.show_labels_var, command=self._schedule_render)
        view_menu.add_checkbutton(label="Center Letters", variable=self.show_letters_var, command=self._schedule_render)
        view_menu.add_checkbutton(label="Show Playback Controls", variable=self.show_playback_var, command=self._toggle_playback_panel)
        menubar.add_cascade(label="View", menu=view_menu)

        # APPEARANCE (15 Themes Directly + Skins)
        self.appearance_menu = tk.Menu(menubar, tearoff=0, postcommand=self._update_appearance_menu_state)
        for name in BUILTIN_SCHEMES:
            self.appearance_menu.add_radiobutton(
                label=name,
                variable=self.theme_var,
                value=name,
                command=lambda n=name: self._set_theme(n),
            )
        self.appearance_menu.add_separator()
        self.appearance_menu.add_command(label="Cube Skins & GIFs...", command=self._open_skins)
        self.appearance_menu.add_command(label="Load Skin Folder...", command=lambda: self.load_skin_folder_prompt(self.root))
        self.appearance_menu.add_command(label="Save Custom Cube Skin...", command=lambda: self.save_custom_skin_prompt(self.root))
        self.appearance_menu.add_checkbutton(label="Pause Animated GIF Skins", variable=self.pause_gifs_var)
        self.appearance_menu.add_command(label="Clear All Skins", command=self.clear_all_skins)
        self.appearance_menu.add_separator()
        self.appearance_menu.add_command(label="Reset Default Theme", command=self.reset_default_theme)
        menubar.add_cascade(label="Appearance", menu=self.appearance_menu)

        # HELP
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Controls & Cube View", command=lambda: HelpDialog(self.root, 0, self))
        help_menu.add_command(label="Move Notation (2x2–7x7)", command=lambda: HelpDialog(self.root, 1, self))
        help_menu.add_command(label="Translation, Library & csTimer", command=lambda: HelpDialog(self.root, 2, self))
        help_menu.add_command(label="Appearance & Cube Skins", command=lambda: HelpDialog(self.root, 3, self))
        help_menu.add_separator()
        help_menu.add_command(label="About...", command=lambda: AboutDialog(self.root, self.get_active_scheme()))
        menubar.add_cascade(label="Help", menu=help_menu)

    def _update_appearance_menu_state(self):
        state = tk.NORMAL if self.skins.has_any_skin() else tk.DISABLED
        self.appearance_menu.entryconfig("Save Custom Cube Skin...", state=state)

    # --------------------------------------------------------------------------
    # Main UI Layout
    # --------------------------------------------------------------------------

    def _build_ui(self):
        self.themed_labels = []
        self.themed_panel_frames = []

        self.main_container = ttk.Frame(self.root, padding=8)
        self.main_container.pack(fill=tk.BOTH, expand=True)

        # SHARED VIEWPORT + PLAYBACK PANE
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
            text="Main Cube (1 axis, snaps to nearest face on release): Left/Right = Y Spin  |  Left-Half Up/Down = X Tilt  |  Right-Half Up/Down = Z Roll",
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
            values=[lbl for lbl, _ in PLAY_SOURCES], state="readonly", width=28,
        )
        self.play_source_combo.pack(side=tk.LEFT, padx=(6, 6))
        self.play_source_combo.bind("<<ComboboxSelected>>", self._on_play_source_changed)

        ttk.Button(src_row, text="Load Playback File...", command=self._load_playback_file).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Checkbutton(src_row, text="Real Pace", variable=self.real_pace_var).pack(side=tk.LEFT)

        l_st = ttk.Label(src_row, textvariable=self.step_status_var, font=("Consolas", 11, "bold"))
        l_st.pack(side=tk.RIGHT)
        self.themed_labels.append(l_st)

        self.token_text = tk.Text(
            self.play_box, height=2, wrap=tk.WORD, font=("Consolas", 11, "bold"),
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

        # Puzzle
        puz_box = ttk.LabelFrame(right, text="Puzzle", padding=6)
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

        # Original Position (controls right cube + translations only)
        orig_box = ttk.LabelFrame(right, text="Original Position", padding=6)
        orig_box.pack(fill=tk.X, pady=(0, 6), padx=(0, 3))

        face_choices = [f"{k} — {FACE_DEFS[k]['name']}" for k in FACE_ORDER]
        l_f = ttk.Label(orig_box, text="Front:")
        l_f.grid(row=0, column=0, sticky="w")
        self.themed_labels.append(l_f)
        self.orig_front_combo = ttk.Combobox(orig_box, values=face_choices, state="readonly", width=18)
        self.orig_front_combo.current(0)
        self.orig_front_combo.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self.orig_front_combo.bind("<<ComboboxSelected>>", self._on_orig_front_selected)

        l_t = ttk.Label(orig_box, text="Top:")
        l_t.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.themed_labels.append(l_t)
        self.orig_top_combo = ttk.Combobox(orig_box, state="readonly", width=18)
        self.orig_top_combo.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(4, 0))
        self.orig_top_combo.bind("<<ComboboxSelected>>", self._on_orig_top_selected)
        orig_box.columnconfigure(1, weight=1)

        # Translated Position
        trans_box = ttk.LabelFrame(right, text="Translated Position", padding=6)
        trans_box.pack(fill=tk.X, pady=(0, 6), padx=(0, 3))

        lr1 = ttk.Label(trans_box, text="Rotation:")
        lr1.grid(row=0, column=0, sticky="w")
        lr2 = ttk.Label(trans_box, textvariable=self.rot_seq_var)
        lr2.grid(row=0, column=1, sticky="w", padx=(6, 0))
        lr3 = ttk.Label(trans_box, text="Mapping:")
        lr3.grid(row=1, column=0, sticky="w", pady=(3, 0))
        lr4 = ttk.Label(trans_box, textvariable=self.face_map_var, wraplength=240)
        lr4.grid(row=1, column=1, sticky="w", padx=(6, 0), pady=(3, 0))

        l_cvf = ttk.Label(trans_box, text="Current View:")
        l_cvf.grid(row=2, column=0, sticky="w", pady=(6, 0))
        l_vfv = ttk.Label(trans_box, textvariable=self.view_facing_var, wraplength=240)
        l_vfv.grid(row=2, column=1, sticky="w", padx=(6, 0), pady=(6, 0))
        self.themed_labels.extend([lr1, lr2, lr3, lr4, l_cvf, l_vfv])
        trans_box.columnconfigure(1, weight=1)

        # Original Algorithm + Translated Algorithms
        self.alg_box = ttk.LabelFrame(right, text="Original Algorithm", padding=6)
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

        self.trans_algs_heading = ttk.Label(self.alg_box, text="Translated Algorithms")
        self.trans_algs_heading.pack(anchor="w", pady=(8, 2))

        self.outputs_container = ttk.Frame(self.alg_box)
        self.outputs_container.pack(fill=tk.X)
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
                self.status_lbl.pack(anchor="w", before=self.trans_algs_heading, pady=(2, 0))
            else:
                self.status_lbl.pack_forget()
            self._status_packed = want_status

        want_warn = bool(self.parse_warn_var.get().strip())
        if want_warn != self._warn_packed:
            if want_warn:
                self.warn_lbl.pack(anchor="w", before=self.trans_algs_heading, pady=(1, 0))
            else:
                self.warn_lbl.pack_forget()
            self._warn_packed = want_warn

    def _bind_shortcuts(self):
        self.root.bind("<space>", self._shortcut_play_pause)
        self.root.bind("<Left>", self._shortcut_step_back)
        self.root.bind("<Right>", self._shortcut_step_fwd)
        self.root.bind("<r>", self._shortcut_reset)
        self.root.bind("<R>", self._shortcut_reset)
        self.root.bind("<FocusOut>", lambda _e: setattr(self, "is_dragging", False))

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
    # Cascading Algorithm Submenu & Library CRUD (With Delete Confirmation)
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
            target_list, idx, cat = self.custom_algs, ref[1], "Custom"
        elif ref[0] == "user_basic" and 0 <= ref[1] < len(self.user_basics):
            target_list, idx, cat = self.user_basics, ref[1], "Basics"
        else:
            return

        item_name = target_list[idx]["name"]
        if not messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete '{item_name}' from {cat}?",
            parent=self.root,
        ):
            return

        removed = target_list.pop(idx)
        self.save_custom_library()
        self._rebuild_alg_menu()
        self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")
        self.save_status_var.set(f"Deleted '{removed['name']}'.")
        self._update_dynamic_status_labels()

    # --------------------------------------------------------------------------
    # Dialog Launchers, Skins & File Loaders
    # --------------------------------------------------------------------------

    def _open_preferences(self):
        PreferencesDialog(self.root, self)

    def _open_cube_view_dialog(self):
        CubeViewDialog(self.root, self)

    def _open_skins(self):
        SkinsDialog(self.root, self)

    def load_skin_folder_prompt(self, parent_win):
        if not HAS_PILLOW:
            messagebox.showwarning("Pillow Required", "Pillow is needed to load JPG/PNG/GIF skins.\nInstall with: py -m pip install pillow", parent=parent_win)
            return
        exts_text = ", ".join(SkinManager.supported_extensions())
        messagebox.showinfo(
            "Skin Folder Naming Guide",
            "Select a folder containing skin files named:\n"
            "White, Yellow, Green, Blue, Orange, Red\n\n"
            f"Supported file types (can be mixed, e.g. White.jpg + Yellow.gif):\n{exts_text} (case-insensitive).\n\n"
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

        ok, saved_faces, err = self.skins.save_to_folder(folder)
        if ok:
            messagebox.showinfo(
                "Custom Skin Saved",
                f"Saved {len(saved_faces)} face image(s) ({', '.join(saved_faces)}) and skin_config.json to:\n{folder}\n\n"
                "Use 'Load Skin Folder...' anytime to reload this skin.",
                parent=parent_win,
            )
        else:
            messagebox.showerror("Save Skin Error", f"Could not save custom skin:\n{err}", parent=parent_win)

    def clear_all_skins(self):
        for fkey in SKIN_FACE_ORDER:
            self.skins.clear_face(fkey)
        self.on_skins_updated()

    def on_skins_updated(self):
        self.save_skin_settings()
        self.renderer.invalidate_cache()
        self._render_cubes()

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
                    self.root.wait_window(dlg)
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
    # Puzzle Switching & Inverse Setup
    # --------------------------------------------------------------------------

    def _on_puzzle_changed(self):
        self._pause_playback(snap_anim=True)
        n = int(self.puzzle_var.get()[0])
        self.nxn_cube.set_size(n)
        self.ref_cube.set_size(n)
        self.renderer.invalidate_cache()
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

    # --------------------------------------------------------------------------
    # Cube View Settings, Original Position & Live Translated Position
    # --------------------------------------------------------------------------

    def preview_cube_view(self, projection=DEFAULT_PROJECTION, elev_deg=None, yaw_deg=None,
                          view_angle_deg=None, view_yaw_deg=None):
        elev = float(elev_deg if elev_deg is not None else (view_angle_deg if view_angle_deg is not None else DEFAULT_VIEW_ELEV))
        yaw = float(yaw_deg if yaw_deg is not None else (view_yaw_deg if view_yaw_deg is not None else DEFAULT_VIEW_YAW))
        self.projection = projection if projection in ("iso", "persp") else DEFAULT_PROJECTION
        self.view_elev_deg = elev
        self.view_yaw_deg = yaw

        self.view_base_mat = build_view_base_matrix(self.view_elev_deg, self.view_yaw_deg)
        self.view_front_dir = mat_vec(self.view_base_mat, (0.0, 0.0, 1.0))
        self.view_top_dir = mat_vec(self.view_base_mat, (0.0, 1.0, 0.0))
        self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
        self._render_cubes()

    def apply_cube_view(self, projection, elev_deg, yaw_deg, save=True):
        self.settings["projection"] = projection
        self.settings["view_angle_deg"] = round(float(elev_deg), 2)
        self.settings["view_yaw_deg"] = round(float(yaw_deg), 2)
        self.preview_cube_view(projection=projection, elev_deg=elev_deg, yaw_deg=yaw_deg)
        if save:
            self.save_settings()

    def _update_orig_top_options(self):
        front = self.orig_front_var.get()
        v_F = FACE_DEFS[front]["normal"]
        valid_tops = [f for f in FACE_ORDER if vec_dot(FACE_DEFS[f]["normal"], v_F) == 0]
        choices = [f"{f} — {FACE_DEFS[f]['name']}" for f in valid_tops]
        self.orig_top_combo["values"] = choices
        cur = self.orig_top_var.get()
        if cur not in valid_tops:
            cur = valid_tops[0]
            self.orig_top_var.set(cur)
        self.orig_top_combo.current(valid_tops.index(cur))

    def _on_orig_front_selected(self, _e=None):
        self.orig_front_var.set(self.orig_front_combo.get()[0])
        self._update_orig_top_options()
        self._update_outputs(reset_cube=False)
        self._render_cubes()

    def _on_orig_top_selected(self, _e=None):
        self.orig_top_var.set(self.orig_top_combo.get()[0])
        self._update_outputs(reset_cube=False)
        self._render_cubes()

    def _reset_view_only(self):
        self._cancel_cube_snap_anim()
        self.cube_orient_mat = flat_matrix_for(self.orig_front_var.get(), self.orig_top_var.get())
        self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
        self._update_outputs(reset_cube=False)
        self._render_cubes()

    def _detect_view_faces(self):
        best_front = max(
            FACE_ORDER,
            key=lambda f: vec_dot(mat_vec(self.rot_matrix, FACE_DEFS[f]["normal"]), self.view_front_dir),
        )
        v_F = FACE_DEFS[best_front]["normal"]
        ortho = [f for f in FACE_ORDER if vec_dot(FACE_DEFS[f]["normal"], v_F) == 0]
        best_top = max(
            ortho,
            key=lambda f: vec_dot(mat_vec(self.rot_matrix, FACE_DEFS[f]["normal"]), self.view_top_dir),
        )
        return best_front, best_top

    def _update_outputs(self, reset_cube=True, refresh_render=True):
        orig_f = self.orig_front_var.get()
        orig_t = self.orig_top_var.get()
        trans_f, trans_t = self._detect_view_faces()
        self._last_trans_face = (trans_f, trans_t)
        puzzle = self.puzzle_var.get()

        rot_seq = relative_orientation_seq(orig_f, orig_t, trans_f, trans_t)
        self.rot_seq_var.set(" ".join(rot_seq) if rot_seq else "Start (0°)")

        orig_slots = orientation_basis(orig_f, orig_t)
        trans_slots = orientation_basis(trans_f, trans_t)
        vec_to_trans = {nv: nf for nf, nv in trans_slots.items()}
        mappings = [f"{of}→{vec_to_trans[orig_slots[of]]}" for of in FACE_ORDER]
        self.face_map_var.set("  ".join(mappings))
        self.view_facing_var.set(f"Front: {FACE_DEFS[trans_f]['name']}  |  Top: {FACE_DEFS[trans_t]['name']}")

        lines_tokens, invalid = parse_algorithm_multiline(self._get_alg_input_text(), puzzle=puzzle)
        self.parse_warn_var.set(f"Ignored ({puzzle}): {' '.join(invalid)}" if invalid else "")
        self._update_dynamic_status_labels()

        reoriented_lines = [reorient_tokens_between(toks, orig_f, orig_t, trans_f, trans_t) for toks in lines_tokens]
        mirror_sel_lines = [mirror_left_right_tokens(toks) for toks in reoriented_lines]
        mirror_orig_lines = [mirror_left_right_tokens(toks) for toks in lines_tokens]
        rev_order_lines = reverse_order_lines(lines_tokens)
        undo_lines = reverse_inverse_lines(lines_tokens)

        flatten = lambda lns: [tok for toks in lns for tok in toks]

        self._computed_tokens = {
            "orig":        (flatten(lines_tokens),      (orig_f, orig_t)),
            "reoriented":  (flatten(reoriented_lines),  (trans_f, trans_t)),
            "mirror_sel":  (flatten(mirror_sel_lines),  (trans_f, trans_t)),
            "mirror_orig": (flatten(mirror_orig_lines), (orig_f, orig_t)),
            "rev_order":   (flatten(rev_order_lines),   (orig_f, orig_t)),
            "undo":        (flatten(undo_lines),        (orig_f, orig_t)),
        }

        outputs_text = {
            "reoriented":  format_multiline(reoriented_lines),
            "mirror_sel":  format_multiline(mirror_sel_lines),
            "mirror_orig": format_multiline(mirror_orig_lines),
            "rev_order":   format_multiline(rev_order_lines),
            "undo":        format_multiline(undo_lines),
        }
        for k, val in outputs_text.items():
            w = self.output_widgets[k]
            w.config(state=tk.NORMAL)
            w.delete("1.0", tk.END)
            w.insert("1.0", val)
            w.config(state=tk.DISABLED)
            self._auto_size_text_widget(w, val, min_h=2, max_h=7)

        self._sync_playback_sequence(reset_cube=reset_cube, refresh_render=refresh_render)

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

    def _sync_playback_sequence(self, reset_cube=False, refresh_render=True):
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
        if refresh_render:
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
    # Continuous 1-Axis Mouse Drag + Smooth Snap-on-Release + GIF Loop
    # --------------------------------------------------------------------------

    def _on_left_press(self, event):
        self._cancel_cube_snap_anim()
        self.drag_start = (event.x, event.y)
        self.last_mouse = (event.x, event.y)
        self.drag_axis = None
        self.drag_angle = 0.0
        self.is_dragging = True
        w = max(1, event.widget.winfo_width())
        main_cx = w * (1.0 - REF_SPLIT_PCT / 100.0) / 2.0
        self.drag_side = "left" if event.x < main_cx else "right"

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
            mat_mul(self.view_base_mat, mat_mul(rot_fn(self.drag_angle), self.cube_orient_mat))
        )
        self._render_cubes()

    def _on_mouse_release(self, _event):
        self.is_dragging = False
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
            self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
            self._render_cubes()

    def _start_snap_release_anim(self, axis_key, start_angle, target_angle):
        anim_mode = self.settings.get("anim_mode", "smooth")
        rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[axis_key]
        if anim_mode == "instant" or abs(target_angle - start_angle) < 1e-4:
            self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(target_angle), self.cube_orient_mat))
            self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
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
        self.rot_matrix = orthonormalize_matrix(mat_mul(self.view_base_mat, mat_mul(rot_fn(ang), st["start_mat"])))
        self._render_cubes()

        if t < 1.0:
            self.cube_anim_after_id = self.root.after(st["tick_ms"], self._tick_snap_release)
        else:
            self.cube_anim_after_id = None
            self.cube_anim_state = None
            self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(st["target"]), st["start_mat"]))
            self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
            self._render_cubes()

    def _gif_tick_loop(self):
        has_anim = self.skins.has_animated_skin()
        fps = max(5, self.settings.get("gif_fps", 20))
        busy = (
            self.anim_state is not None
            or self.cube_anim_state is not None
            or (self.settings.get("pause_gifs_on_drag", True) and self.is_dragging)
        )
        if has_anim and not self.pause_gifs_var.get() and not busy:
            if self.skins.advance_animations(time.perf_counter(), min_delay_s=1.0 / fps):
                self._render_cubes()
        interval_ms = max(16, int(1000 / fps)) if has_anim else 80
        self.root.after(interval_ms, self._gif_tick_loop)

    # --------------------------------------------------------------------------
    # Viewport Render Trigger (Delegated to CubeRenderer)
    # --------------------------------------------------------------------------

    def _schedule_render(self):
        if not self._render_pending:
            self._render_pending = True
            self.root.after_idle(self._flush_scheduled_render)

    def _flush_scheduled_render(self):
        self._render_pending = False
        self._render_cubes()

    def _render_cubes(self):
        self._render_pending = False
        trans_f, trans_t = self._detect_view_faces()
        if (trans_f, trans_t) != self._last_trans_face:
            self._last_trans_face = (trans_f, trans_t)
            self._update_outputs(reset_cube=False, refresh_render=False)
        else:
            self.view_facing_var.set(f"Front: {FACE_DEFS[trans_f]['name']}  |  Top: {FACE_DEFS[trans_t]['name']}")

        self.renderer.render(
            canvas=self.main_canvas,
            main_cube=self.nxn_cube,
            ref_cube=self.ref_cube,
            rot_matrix=self.rot_matrix,
            view_base_mat=self.view_base_mat,
            orig_f=self.orig_front_var.get(),
            orig_t=self.orig_top_var.get(),
            trans_f=trans_f,
            trans_t=trans_t,
            projection=self.projection,
            show_labels=self.show_labels_var.get(),
            show_letters=self.show_letters_var.get(),
            anim_state=self.anim_state,
            skins=self.skins,
            fg_hex=self.get_active_scheme()["fg"],
            pref_backend=self.settings.get("render_backend", "auto"),
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = RubiksCubeApp(root)
    root.mainloop()
