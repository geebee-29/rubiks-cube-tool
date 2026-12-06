# rubiks_cube_tool_v72_pyside6.py
# Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v7.2 — PySide6 + OpenGL)
#
# Dependencies:
#   Required:  pip install PySide6
#   Recommended (GPU 60 FPS OpenGL viewport): pip install PyOpenGL
#   Optional (fast perspective fallback):     pip install numpy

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
import time
from collections import deque

try:
    import numpy as np
    HAS_NUMPY = True
    NUMPY_VERSION = getattr(np, "__version__", "Installed")
except ImportError:
    np = None
    HAS_NUMPY = False
    NUMPY_VERSION = "Not Installed"

try:
    import PySide6
    from PySide6.QtCore import (
        QEvent,
        QPointF,
        QRect,
        QRectF,
        QSize,
        Qt,
        QTimer,
        QUrl,
        QObject,
        Signal,
    )
    from PySide6.QtGui import (
        QAction,
        QActionGroup,
        QBrush,
        QColor,
        QFont,
        QFontMetrics,
        QImage,
        QKeySequence,
        QMovie,
        QPainter,
        QPainterPath,
        QPen,
        QPolygonF,
        QShortcut,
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
        QMainWindow,
        QMenu,
        QMessageBox,
        QPlainTextEdit,
        QPushButton,
        QRadioButton,
        QScrollArea,
        QSizePolicy,
        QSlider,
        QSplitter,
        QTabWidget,
        QTextEdit,
        QTreeWidget,
        QTreeWidgetItem,
        QVBoxLayout,
        QWidget,
    )
    PYSIDE6_VERSION = getattr(PySide6, "__version__", "Installed")
except ImportError as exc:
    raise SystemExit(
        "PySide6 is required to run Version 7.2.\n"
        "Install with: py -m pip install PySide6 PyOpenGL"
    ) from exc

try:
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
    HAS_QT_OPENGL = True
except ImportError:
    QOpenGLWidget = QWidget
    HAS_QT_OPENGL = False

try:
    import OpenGL
    from OpenGL import GL
    HAS_PYOPENGL = True
    PYOPENGL_VERSION = getattr(OpenGL, "__version__", "Installed")
except ImportError:
    GL = None
    HAS_PYOPENGL = False
    PYOPENGL_VERSION = "Not Installed"

try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
    HAS_MULTIMEDIA = True
except ImportError:
    QAudioOutput = QMediaPlayer = QVideoSink = None
    HAS_MULTIMEDIA = False


# ==============================================================================
# SECTION 1: cube_data (Static Data, Constants, Themes, Algorithms, Help Text)
# UI-agnostic — zero Qt imports referenced inside definitions.
# ==============================================================================

APP_NAME = "Rubik's Cube Algorithm Translator and Solve Playback Machine 9000"
APP_VERSION = "7.2"

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".rubiks_cube_tool_settings.json")

PUZZLES = ["2x2x2", "3x3x3", "4x4x4", "5x5x5", "6x6x6", "7x7x7"]

DEFAULT_VIEW_ELEV = 20.0
DEFAULT_VIEW_YAW = -30.0
DEFAULT_PROJECTION = "persp"
DEFAULT_THEME = "Classic Dark"
ZOOM_MULT = 1.20

DEFAULT_ALG_FONT = 15
MIN_ALG_FONT = 9
MAX_ALG_FONT = 21

STATIC_IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp")
ANIM_IMAGE_EXTS = (".gif", ".webp")
VIDEO_EXTS = (".mp4", ".webm", ".mov", ".mkv", ".avi", ".m4v")
SKIN_IMAGE_EXTS = STATIC_IMAGE_EXTS + ANIM_IMAGE_EXTS
SKIN_MEDIA_EXTS = STATIC_IMAGE_EXTS + ANIM_IMAGE_EXTS + VIDEO_EXTS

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

def _build_grouped_alg_set(base_groups, overrides):
    return [
        (grp_name, [(cname, overrides.get(cname, calg)) for cname, calg in cases])
        for grp_name, cases in base_groups
    ]

# Roux Method Libraries (2-Look CMLL, LSE Essentials, 5x Full CMLL 42)
ROUX_TWOLOOK_CMLL = [
    ("1. Sune (OCLL)",                "R U R' U R U2 R'"),
    ("2. Anti-Sune (OCLL)",           "R U2 R' U' R U' R'"),
    ("3. H / Double Sune (OCLL)",     "R U R' U R U' R' U R U2 R'"),
    ("4. Pi / Bruno (OCLL)",          "R U2 R2 U' R2 U' R2 U2 R"),
    ("5. U / Headlights (OCLL)",      "R2 D R' U2 R D' R' U2 R'"),
    ("6. T / Chameleon (OCLL)",       "r U R' U' r' F R F'"),
    ("7. L / Bowtie (OCLL)",          "F' r U R' U' r' F R"),
    ("8. Adjacent Corner Swap (Jb)",  "R U R' F' R U R' U' R' F R2 U' R'"),
    ("9. Diagonal Corner Swap (Y)",   "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
]

ROUX_LSE_ESSENTIALS = [
    ("EO: Arrow (3U + 1D)",           "M' U M'"),
    ("EO: Good Arrow (DF + 3U)",      "M' U' M"),
    ("EO: 2-Flip Opposite",           "M' U M' U2 M' U M'"),
    ("EO: 2-Flip Adjacent",           "M' U M U' M' U M'"),
    ("EO: 4-Flip (All U Bad)",        "M' U2 M' U2 M' U M'"),
    ("EO: 6-Flip (All LSE Bad)",      "R U' r' U' M' U r U r'"),
    ("4b: UL/UR Insert (Top Pair)",   "U2 M2 U2"),
    ("4c: 3-Cycle (Front / Back)",    "M' U2 M U2"),
    ("4c: Opposite Bars (M2 U2 M2)",  "U2 M2 U2 M2"),
    ("4c: Dots / 4-Edge Swap",        "E2 M E2 M'"),
]

_BASE_CMLL_GROUPS = [
    ("O (2)", [
        ("O1 (Adjacent Swap)",        "R U R' F' R U R' U' R' F R2 U' R'"),
        ("O2 (Diagonal Swap)",        "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
    ]),
    ("H (4)", [
        ("H1 (Columns)",              "R U R' U R U' R' U R U2 R'"),
        ("H2 (Rows)",                 "F R U R' U' R U R' U' R U R' U' F'"),
        ("H3 (Right Bar / Slash)",    "R U R' U R U L' U R' U' L"),
        ("H4 (Back Bar / Backslash)", "R U2 R2 F R F' U2 R' F R F'"),
    ]),
    ("Pi (6)", [
        ("Pi1 (Right Bar)",           "F R U R' U' R U R' U' F'"),
        ("Pi2 (Backslash)",           "R' F R U F U' R U R' U' F'"),
        ("Pi3 (X-Checker)",           "R U2 R' U' R U R' U2 R' F R F'"),
        ("Pi4 (Forward Slash)",       "R' F2 R U2 R U2 R' F2 U' R U' R'"),
        ("Pi5 (Columns)",             "R' U' R U' R' U F' U F R"),
        ("Pi6 (Left Bar)",            "L' U R U' L U' R' U' R U' R'"),
    ]),
    ("U (6)", [
        ("U1 (Forward Slash)",        "R2 D R' U2 R D' R' U2 R'"),
        ("U2 (Backslash)",            "R2 D' R U2 R' D R U2 R"),
        ("U3 (Front Row)",            "F R U R' U' F'"),
        ("U4 (Rows)",                 "R' U' R U' R' U2 R2 U R' U R U2 R'"),
        ("U5 (X-Checker)",            "F R2 D R' U R D' R2 U' F'"),
        ("U6 (Back Row)",             "F R U' R' U R U R' U R U' R' F'"),
    ]),
    ("T (6)", [
        ("T1 (Left Bar)",             "R U R' U' R' F R F'"),
        ("T2 (Right Bar)",            "L' U' L U L F' L' F"),
        ("T3 (Rows)",                 "r' U r U2 R2 F R F' R"),
        ("T4 (Front Row)",            "F R' F R2 U' R' U' R U R' F2"),
        ("T5 (Back Row)",             "R' U R2 D r' U2 r D' R2 U' R"),
        ("T6 (Columns)",              "F R U R' U' R U' R' U' R U R' F'"),
    ]),
    ("Sune (6)", [
        ("S1 (Left Bar)",             "R U R' U R U2 R'"),
        ("S2 (X-Checker)",            "L' U2 L U2 L F' L' F"),
        ("S3 (Forward Slash)",        "F R' F' R U2 R U2 R'"),
        ("S4 (Columns)",              "R U R' U R U' R D R' U' R D' R2"),
        ("S5 (Right Bar)",            "R U' L' U R' U' L"),
        ("S6 (Backslash)",            "R U R' F' R U R' U R U2 R' F R U' R'"),
    ]),
    ("Anti-Sune (6)", [
        ("AS1 (Right Bar)",           "R U2 R' U' R U' R'"),
        ("AS2 (Columns)",             "R U2 R' U2 R' F R F'"),
        ("AS3 (Backslash)",           "R' U' R U' R' U R' D' R U R' D R2"),
        ("AS4 (X-Checker)",           "R U2 R' F R' F' R U' R U' R'"),
        ("AS5 (Forward Slash)",       "L' U R U' L U R'"),
        ("AS6 (Left Bar)",            "F' r U R' U' r' F R U' R U2 R' U' R U' R'"),
    ]),
    ("L (6)", [
        ("L1 (Best / Pure)",          "F R' F' R U R U' R'"),
        ("L2 (Good)",                 "F' r U R' U' r' F R"),
        ("L3 (Pure Diagonal)",        "R U2 R D R' U2 R D' R2"),
        ("L4 (Front Comm)",           "R' U2 R' D' R U2 R' D R2"),
        ("L5 (Back Comm)",            "r U2 R2 F R F' R U2 r'"),
        ("L6 (Diagonal)",             "R U2 R' U' R U R' U' R U R' U' R U' R'"),
    ]),
]

ROUX_CMLL_SETS = {
    "Kian Mansour": _build_grouped_alg_set(_BASE_CMLL_GROUPS, {
        "H1 (Columns)":              "R U2 R' U' R U R' U' R U' R'",
        "Pi1 (Right Bar)":           "r U' r2 U r2 U r2 U' r",
        "Pi3 (X-Checker)":           "R U2 R' U2 R' F R2 U R' U' F'",
        "Pi4 (Forward Slash)":       "F R' F' R U2 R U' R' U R U2 R'",
        "Pi5 (Columns)":             "R' F' U' F U' R U R' U R",
        "U3 (Front Row)":            "R' U' F' U F R",
        "U4 (Rows)":                 "R U R' U R U2 R2 U' R U' R' U2 R",
        "T1 (Left Bar)":             "r U R' U' r' F R F'",
        "T2 (Right Bar)":            "l' U' L U l F' L' F",
        "T4 (Front Row)":            "R U2 R' U' R U' R2 U2 R U R' U R",
        "S2 (X-Checker)":            "R U R' U R2 D R' U2 R D' R2",
        "S4 (Columns)":              "R2 D' R U' R' D R U' R U R' U R",
        "S5 (Right Bar)":            "r U' r' U' r U r' F' U F",
        "AS1 (Right Bar)":           "R' U' R U' R' U2 R",
        "AS3 (Backslash)":           "R2 D R' U R D' R' U R' U' R U' R'",
        "L1 (Best / Pure)":          "F R' F' r U R U' r'",
        "L2 (Good)":                 "F R U' R' U' R U2 R' U' F'",
        "L6 (Diagonal)":             "R U R' U R U' R' U R U' R' U R U2 R'",
    }),
    "Sean Patrick Villanueva": _build_grouped_alg_set(_BASE_CMLL_GROUPS, {
        "O1 (Adjacent Swap)":        "R' U2 R U2 R' F R U R' U' R' F' R2",
        "O2 (Diagonal Swap)":        "R' U R' U' R D' R' D R' U D' R2 U' R2 D R2",
        "H1 (Columns)":              "R' U' R U' R' U R U' R' U2 R",
        "H3 (Right Bar / Slash)":    "R' F' R U2 R U2 R' F U' R U' R'",
        "H4 (Back Bar / Backslash)": "F R U' R' U R U2 R' U' R U R' U' F'",
        "Pi1 (Right Bar)":           "R U2 R2 U' R2 U' R2 U2 R",
        "Pi2 (Backslash)":           "F U R U' R' U R U2 R' U' R U R' F'",
        "Pi4 (Forward Slash)":       "R' U2 R U R' U' R U2 R f' U' f",
        "Pi5 (Columns)":             "R U R' U R U' B U' B' R'",
        "Pi6 (Left Bar)":            "R U' L' U R' U L U L' U L",
        "U3 (Front Row)":            "R' U2 R F U' R' U' R U F'",
        "T2 (Right Bar)":            "R' U' R' D' R U R' D R2",
        "T3 (Rows)":                 "R' U R U2 R' L' U R U' L",
        "T5 (Back Row)":             "R U' R2 D' r U2 r' D R2 U R'",
        "S1 (Left Bar)":             "L' U2 L U L' U L",
        "S3 (Forward Slash)":        "f R' F' R U2 R U2 R' U2 S'",
        "S4 (Columns)":              "F R' U2 R F' R' F U2 F' R",
        "S6 (Backslash)":            "R' U R U2 R' U R U2 R D R' U' R D' R'",
        "AS2 (Columns)":             "R U2 R' U2 r' F R F' M'",
        "AS4 (X-Checker)":           "R U' R' U2 R U' R' U2 R' D' R U R' D R",
        "L3 (Pure Diagonal)":        "R' F' R U R' U' R' F R2 U' R' U2 R",
        "L5 (Back Comm)":            "R' U' R U R' F' R U R' U' R' F R2",
    }),
    "Alexander Lau (Alex Lau)": _build_grouped_alg_set(_BASE_CMLL_GROUPS, {
        "O1 (Adjacent Swap)":        "R U R' U' R' F R2 U' R' U' R U R' F'",
        "O2 (Diagonal Swap)":        "F R' F R2 U' R' U' R U R' F' R U R' U' F'",
        "H2 (Rows)":                 "R' F2 R2 U2 R' F2 R U2 R2 F2 R",
        "H3 (Right Bar / Slash)":    "L' U' L U' L' U' R U' L U R'",
        "Pi1 (Right Bar)":           "R' F R2 B' R2 F' R2 B R'",
        "Pi2 (Backslash)":           "R' U' F' R U R' U' R' F R2 U2 R' U2 R",
        "Pi3 (X-Checker)":           "R U2 R' U' R U R' U2 r' F R F' M'",
        "Pi5 (Columns)":             "R' F' U' F U' R U S' R' U R S",
        "Pi6 (Left Bar)":            "R U R' U F' R U2 R' U2 R' F R",
        "U3 (Front Row)":            "R U' R' U' R U R D R' U R D' R2",
        "U5 (X-Checker)":            "R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R",
        "T1 (Left Bar)":             "R U R D R' U' R D' R2",
        "T2 (Right Bar)":            "F U R U2 R' U R U R' F'",
        "T3 (Rows)":                 "L U' L' U2 L R U' L' U R'",
        "T4 (Front Row)":            "R' U2 R U R' U R2 U2 R' U' R U' R'",
        "T6 (Columns)":              "R U R' U' R U' R' F' U' F R U R'",
        "S2 (X-Checker)":            "R' U2 R U2 R B' R' B",
        "S4 (Columns)":              "R U R' U' R' F R F' R U R' U R U2 R'",
        "AS1 (Right Bar)":           "L' U' L U' L' U2 L",
        "AS2 (Columns)":             "R' U' R U' R2 D' R U2 R' D R2",
        "AS3 (Backslash)":           "F' L U2 L' F L F' U2 F L'",
        "AS4 (X-Checker)":           "R' U' R U' R' U2 R F' L' U' L U F",
        "L2 (Good)":                 "R' F R B' R' F' R B",
        "L4 (Front Comm)":           "R U R' U' R' F R2 U' R' U R U R' F'",
        "L6 (Diagonal)":             "R' U2 R U R' U' R U R' U' R U R' U R",
    }),
    "CriticalCubing": _build_grouped_alg_set(_BASE_CMLL_GROUPS, {
        "O1 (Adjacent Swap)":        "L' U' L F L' U' L U L F' L2 U L",
        "H1 (Columns)":              "R U2 R' U' R U R' U' R U' R'",
        "H4 (Back Bar / Backslash)": "F R U' R' U R U2 R' U' R U R' U' F'",
        "Pi1 (Right Bar)":           "F U R U' R' U R U' R' F'",
        "Pi3 (X-Checker)":           "R U R' U' R' F R2 U R' U' R U R' U' F'",
        "Pi4 (Forward Slash)":       "F U R U' R' U R U' R2 F' R U R U' R'",
        "Pi5 (Columns)":             "R U D' R U R' D R2 U' R' U' R2 U2 R",
        "U3 (Front Row)":            "R2 D' R U R' D R U R U' R' U' R",
        "U4 (Rows)":                 "R U R' U' R U' R' U2 R U' R' U2 R U R'",
        "U5 (X-Checker)":            "R' F R U' R' U' R U R' F' R U R' U' R' F R F' R",
        "T1 (Left Bar)":             "r U R' U' r' F R F'",
        "T2 (Right Bar)":            "R' F' r U R U' r' F",
        "T3 (Rows)":                 "R' F R U R' U' R' F' R2 U' R' U2 R",
        "T4 (Front Row)":            "L' U' L U' L' U2 L R U R' U R U2 R'",
        "S2 (X-Checker)":            "R U R' U R2 D R' U2 R D' R2",
        "S4 (Columns)":              "r U R' U' r' F R F' R U R' U R U2 R'",
        "S5 (Right Bar)":            "r U' r' U' r U r' F' U F",
        "AS2 (Columns)":             "R U2 R' U' F' R U R' U' R' F R2 U' R'",
        "AS3 (Backslash)":           "R2 D R' U R D' R' U R' U' R U' R'",
        "AS5 (Forward Slash)":       "R' U L U' R U L'",
        "L1 (Best / Pure)":          "F R' F' r U R U' r'",
        "L5 (Back Comm)":            "F R U R' U' F' R U R' U R U2 R'",
        "L6 (Diagonal)":             "R U2 R' U' R U' R' U2 R U R' U R U2 R'",
    }),
    "Gilles Roux (Classic)": _build_grouped_alg_set(_BASE_CMLL_GROUPS, {
        "O1 (Adjacent Swap)":        "R U R' U' R' F R2 U' R' U' R U R' F'",
        "H1 (Columns)":              "R U R' U R U' R' U R U2 R'",
        "H2 (Rows)":                 "F R U R' U' R U R' U' R U R' U' F'",
        "Pi1 (Right Bar)":           "R' U2 R2 U R2 U R2 U2 R'",
        "Pi2 (Backslash)":           "R' U' F' R U R' U' R' F R2 U2 R' U2 R",
        "Pi4 (Forward Slash)":       "R' F2 R U2 R U2 R' F2 U' R U' R'",
        "Pi5 (Columns)":             "R' U' R U' R' U F' U F R",
        "U1 (Forward Slash)":        "L' U' L U' L' U2 L U2 R U' L' U R' U' L",
        "U2 (Backslash)":            "R U R' U R U2 R' U2 L' U R U' L U R'",
        "U3 (Front Row)":            "F R U R' U' F'",
        "U4 (Rows)":                 "R' U' R U' R' U2 R2 U R' U R U2 R'",
        "T1 (Left Bar)":             "R U R' U' R' F R F'",
        "T2 (Right Bar)":            "R2 F2 R U2 R U2 R' F2 R U' R' U R",
        "T3 (Rows)":                 "R' U R U2 R' L' U R U' L",
        "T4 (Front Row)":            "R U R' U R U2 R' L' U' L U' L' U2 L",
        "S1 (Left Bar)":             "R U R' U R U2 R'",
        "S3 (Forward Slash)":        "R2 D' R U2 R' D R U2 R U R U R' U R U2 R'",
        "S5 (Right Bar)":            "L U' R' U L' U' R",
        "AS1 (Right Bar)":           "R U2 R' U' R U' R'",
        "AS2 (Columns)":             "R U2 R' U2 R' F R2 U' R' U' R U R' F'",
        "AS3 (Backslash)":           "R U' L' U R' U' L U R U R' U R U2 R'",
        "AS5 (Forward Slash)":       "L' U R U' L U R'",
        "L2 (Good)":                 "F' r U R' U' r' F R",
        "L3 (Pure Diagonal)":        "L' U R U' L U R' U R U R' U R U2 R'",
        "L6 (Diagonal)":             "R' U' R U' R' U R U' R' U R U' R' U2 R",
    }),
}

# ZZ Method Libraries (OCLL + EPLL, 5x Full COLL 40, ZBLL Starter 20)
ZZ_OCLL = [
    ("OCLL: Sune",                    "R U R' U R U2 R'"),
    ("OCLL: Anti-Sune",               "R U2 R' U' R U' R'"),
    ("OCLL: H (Double Sune)",         "R U R' U R U' R' U R U2 R'"),
    ("OCLL: Pi (Bruno)",              "R U2 R2 U' R2 U' R2 U2 R"),
    ("OCLL: U (Headlights)",          "R2 D' R U2 R' D R U2 R"),
    ("OCLL: T (Chameleon)",           "r U R' U' r' F R F'"),
    ("OCLL: L (Bowtie)",              "F' r U R' U' r' F R"),
]

ZZ_EPLL = [
    ("EPLL: Ua Perm (2-Gen RU)",      "R U' R U R U R U' R' U' R2"),
    ("EPLL: Ub Perm (2-Gen RU)",      "R2 U R U R' U' R' U' R' U R'"),
    ("EPLL: H Perm (MU)",             "M2 U M2 U2 M2 U M2"),
    ("EPLL: Z Perm (MU)",             "M2 U M2 U M' U2 M2 U2 M' U2"),
]

_BASE_COLL_GROUPS = [
    ("H (4)", [
        ("H1 (Columns)",              "R U R' U R U' R' U R U2 R'"),
        ("H2 (Rows)",                 "F R U R' U' R U R' U' R U R' U' F'"),
        ("H3 (Right Bar / Slash)",    "R U R' U R U L' U R' U' L"),
        ("H4 (Back Bar / Backslash)", "F R U' R' U R U2 R' U' R U R' U' F'"),
    ]),
    ("Pi (6)", [
        ("Pi1 (Right Bar)",           "R U2 R2 U' R2 U' R2 U2 R"),
        ("Pi2 (Backslash)",           "F U R U' R' U R U2 R' U' R U R' F'"),
        ("Pi3 (X-Checker)",           "R U R' U' R' F R2 U R' U' R U R' U' F'"),
        ("Pi4 (Forward Slash)",       "R' F2 R U2 R U2 R' F2 U' R U' R'"),
        ("Pi5 (Columns)",             "R U D' R U R' D R2 U' R' U' R2 U2 R"),
        ("Pi6 (Left Bar)",            "L' U R U' L U' R' U' R U' R'"),
    ]),
    ("U (6)", [
        ("U1 (Forward Slash)",        "R2 D R' U2 R D' R' U2 R'"),
        ("U2 (Backslash)",            "R2 D' R U2 R' D R U2 R"),
        ("U3 (Front Row)",            "R' U2 R F U' R' U' R U F'"),
        ("U4 (Rows)",                 "R' U' R U' R' U2 R2 U R' U R U2 R'"),
        ("U5 (X-Checker)",            "R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R"),
        ("U6 (Back Row)",             "F R U' R' U R U R' U R U' R' F'"),
    ]),
    ("T (6)", [
        ("T1 (Left Bar)",             "r U R' U' r' F R F'"),
        ("T2 (Right Bar)",            "l' U' L U l F' L' F"),
        ("T3 (Rows)",                 "R' U R U2 R' L' U R U' L"),
        ("T4 (Front Row)",            "R U2 R' U' R U' R2 U2 R U R' U R"),
        ("T5 (Back Row)",             "R' U R2 D r' U2 r D' R2 U' R"),
        ("T6 (Columns)",              "F R U R' U' R U' R' U' R U R' F'"),
    ]),
    ("L (6)", [
        ("L1 (Best / Pure)",          "F R' F' r U R U' r'"),
        ("L2 (Good)",                 "F' r U R' U' r' F R"),
        ("L3 (Pure Diagonal)",        "R U2 R D R' U2 R D' R2"),
        ("L4 (Front Comm)",           "R' U2 R' D' R U2 R' D R2"),
        ("L5 (Back Comm)",            "r U2 R2 F R F' R U2 r'"),
        ("L6 (Diagonal)",             "R U2 R' U' R U R' U' R U R' U' R U' R'"),
    ]),
    ("Sune (6)", [
        ("S1 (Left Bar)",             "R U R' U R U2 R'"),
        ("S2 (X-Checker)",            "R U R' U R2 D R' U2 R D' R2"),
        ("S3 (Forward Slash)",        "f R' F' R U2 R U2 R' U2 S'"),
        ("S4 (Columns)",              "R U R' U R U' R D R' U' R D' R2"),
        ("S5 (Right Bar)",            "R U' L' U R' U' L"),
        ("S6 (Backslash)",            "R U R' F' R U R' U R U2 R' F R U' R'"),
    ]),
    ("Anti-Sune (6)", [
        ("AS1 (Right Bar)",           "R U2 R' U' R U' R'"),
        ("AS2 (Columns)",             "R' U' R U' R2 D' R U2 R' D R2"),
        ("AS3 (Backslash)",           "R' U' R U' R' U R' D' R U R' D R2"),
        ("AS4 (X-Checker)",           "R U' R' U2 R U' R' U2 R' D' R U R' D R"),
        ("AS5 (Forward Slash)",       "L' U R U' L U R'"),
        ("AS6 (Left Bar)",            "F' r U R' U' r' F R U' R U2 R' U' R U' R'"),
    ]),
]

ZZ_COLL_SETS = {
    "Phil Yu (asmallkitten)": _build_grouped_alg_set(_BASE_COLL_GROUPS, {
        "H1 (Columns)":              "R U2 R' U' R U R' U' R U' R'",
        "Pi1 (Right Bar)":           "R U2 R2 U' R2 U' R2 U2 R",
        "Pi2 (Backslash)":           "R' U' F' R U R' U' R' F R2 U2 R' U2 R",
        "Pi4 (Forward Slash)":       "F U R U' R' U R U' R2 F' R U R U' R'",
        "Pi6 (Left Bar)":            "R U R' U F' R U2 R' U2 R' F R",
        "U3 (Front Row)":            "R2 D' R U R' D R U R U' R' U' R",
        "U4 (Rows)":                 "R U R' U R U2 R2 U' R U' R' U2 R",
        "T1 (Left Bar)":             "R U R D R' U' R D' R2",
        "T2 (Right Bar)":            "R' U' R' D' R U R' D R2",
        "T3 (Rows)":                 "L U' L' U2 L R U' L' U R'",
        "T4 (Front Row)":            "R' U2 R U R' U R2 U2 R' U' R U' R'",
        "L2 (Good)":                 "F R U' R' U' R U2 R' U' F'",
        "L6 (Diagonal)":             "R U R' U R U' R' U R U' R' U R U2 R'",
        "S4 (Columns)":              "R2 D' R U' R' D R U' R U R' U R",
        "AS1 (Right Bar)":           "R' U' R U' R' U2 R",
        "AS2 (Columns)":             "R U2 R' U' F' R U R' U' R' F R2 U' R'",
        "AS3 (Backslash)":           "R2 D R' U R D' R' U R' U' R U' R'",
    }),
    "Zbigniew Zborowski (Classic)": _build_grouped_alg_set(_BASE_COLL_GROUPS, {
        "H1 (Columns)":              "R' U' R U' R' U R U' R' U2 R",
        "H2 (Rows)":                 "R' F2 R2 U2 R' F2 R U2 R2 F2 R",
        "H3 (Right Bar / Slash)":    "L' U' L U' L' U' R U' L U R'",
        "Pi1 (Right Bar)":           "R' U2 R2 U R2 U R2 U2 R'",
        "Pi6 (Left Bar)":            "R U' L' U R' U L U L' U L",
        "U1 (Forward Slash)":        "L' U' L U' L' U2 L U2 R U' L' U R' U' L",
        "U2 (Backslash)":            "R U R' U R U2 R' U2 L' U R U' L U R'",
        "U4 (Rows)":                 "R U R' U' R U' R' U2 R U' R' U2 R U R'",
        "T2 (Right Bar)":            "R2 F2 R U2 R U2 R' F2 R U' R' U R",
        "T4 (Front Row)":            "L' U' L U' L' U2 L R U R' U R U2 R'",
        "T5 (Back Row)":             "R U' R2 D' r U2 r' D R2 U R'",
        "L2 (Good)":                 "R' F R B' R' F' R B",
        "L3 (Pure Diagonal)":        "L' U R U' L U R' U R U R' U R U2 R'",
        "L6 (Diagonal)":             "R' U' R U' R' U R U' R' U R U' R' U2 R",
        "S1 (Left Bar)":             "L' U2 L U L' U L",
        "S3 (Forward Slash)":        "R2 D' R U2 R' D R U2 R U R U R' U R U2 R'",
        "S5 (Right Bar)":            "L U' R' U L' U' R",
        "AS1 (Right Bar)":           "L' U' L U' L' U2 L",
        "AS2 (Columns)":             "R U2 R' U2 R' F R2 U' R' U' R U R' F'",
        "AS3 (Backslash)":           "R U' L' U R' U' L U R U R' U R U2 R'",
        "AS5 (Forward Slash)":       "R' U L U' R U L'",
    }),
    "Conrad Rider": _build_grouped_alg_set(_BASE_COLL_GROUPS, {
        "H3 (Right Bar / Slash)":    "R' F' R U2 R U2 R' F U' R U' R'",
        "Pi1 (Right Bar)":           "R U2 R' U' R U' R2 U' R U' R' U2 R",
        "Pi3 (X-Checker)":           "R U2 R' U' R U R' U2 r' F R F' M'",
        "Pi5 (Columns)":             "R' F' U' F U' R U S' R' U R S",
        "U3 (Front Row)":            "R U' R' U' R U R D R' U R D' R2",
        "U5 (X-Checker)":            "R' F R U' R' U' R U R' F' R U R' U' R' F R F' R",
        "T2 (Right Bar)":            "F U R U2 R' U R U R' F'",
        "T3 (Rows)":                 "R' F R U R' U' R' F' R2 U' R' U2 R",
        "T4 (Front Row)":            "R U R' U R U2 R' L' U' L U' L' U2 L",
        "L3 (Pure Diagonal)":        "R' F' R U R' U' R' F R2 U' R' U2 R",
        "L5 (Back Comm)":            "R' U' R U R' F' R U R' U' R' F R2",
        "L6 (Diagonal)":             "R' U2 R U R' U' R U R' U' R U R' U R",
        "S4 (Columns)":              "F R' U2 R F' R' F U2 F' R",
        "S6 (Backslash)":            "R' U R U2 R' U R U2 R D R' U' R D' R'",
        "AS2 (Columns)":             "R U2 R' U2 r' F R F' M'",
        "AS3 (Backslash)":           "F' L U2 L' F L F' U2 F L'",
    }),
    "Tao Yu": _build_grouped_alg_set(_BASE_COLL_GROUPS, {
        "H1 (Columns)":              "R U2 R' U' R U R' U' R U' R'",
        "H3 (Right Bar / Slash)":    "R' F' R U2 R U2 R' F U' R U' R'",
        "Pi2 (Backslash)":           "F U R U' R' U R U2 R' U' R U R' F'",
        "Pi3 (X-Checker)":           "R U2 R' U' R U R' U2 r' F R F' M'",
        "Pi4 (Forward Slash)":       "R' F2 R U2 R U2 R' F2 U' R U' R'",
        "Pi5 (Columns)":             "R U D' R U R' D R2 U' R' U' R2 U2 R",
        "U3 (Front Row)":            "R' U R U R' U' R' D' R U' R' D R2",
        "U4 (Rows)":                 "R' U' R U' R' U2 R2 U R' U R U2 R'",
        "T2 (Right Bar)":            "R' F' r U R U' r' F",
        "T4 (Front Row)":            "R U2 R' U' R U' R2 U2 R U R' U R",
        "T5 (Back Row)":             "R U' R2 D' r U2 r' D R2 U R'",
        "L2 (Good)":                 "F R U' R' U' R U2 R' U' F'",
        "L5 (Back Comm)":            "r U2 R2 F R F' R U2 r'",
        "L6 (Diagonal)":             "R U2 R' U' R U' R' U2 R U R' U R U2 R'",
        "S2 (X-Checker)":            "R U R' U R2 D R' U2 R D' R2",
        "S3 (Forward Slash)":        "f R' F' R U2 R U2 R' U2 S'",
        "S4 (Columns)":              "r U R' U' r' F R F' R U R' U R U2 R'",
        "S6 (Backslash)":            "R' U R U2 R' U R U2 R D R' U' R D' R'",
        "AS2 (Columns)":             "R U2 R' U2 r' F R F' M'",
        "AS4 (X-Checker)":           "R U' R' U2 R U' R' U2 R' D' R U R' D R",
    }),
    "J Perm / CubeSkills (Feliks Zemdegs)": _build_grouped_alg_set(_BASE_COLL_GROUPS, {
        "H1 (Columns)":              "R U R' U R U' R' U R U2 R'",
        "H2 (Rows)":                 "F R U R' U' R U R' U' R U R' U' F'",
        "Pi1 (Right Bar)":           "R U2 R2 U' R2 U' R2 U2 R",
        "Pi2 (Backslash)":           "R' U' F' R U R' U' R' F R2 U2 R' U2 R",
        "Pi4 (Forward Slash)":       "F U R U' R' U R U' R2 F' R U R U' R'",
        "Pi6 (Left Bar)":            "L' U R U' L U' R' U' R U' R'",
        "U3 (Front Row)":            "R' U2 R F U' R' U' R U F'",
        "U4 (Rows)":                 "R U R' U R U2 R2 U' R U' R' U2 R",
        "T1 (Left Bar)":             "r U R' U' r' F R F'",
        "T2 (Right Bar)":            "R' F' r U R U' r' F",
        "T3 (Rows)":                 "R' U R U2 R' L' U R U' L",
        "T4 (Front Row)":            "R U R' U R U2 R' U' R U2 R' U' R U' R'",
        "L1 (Best / Pure)":          "F R' F' r U R U' r'",
        "L2 (Good)":                 "F' r U R' U' r' F R",
        "L6 (Diagonal)":             "R U R' U R U' R' U R U' R' U R U2 R'",
        "S4 (Columns)":              "R2 D' R U' R' D R U' R U R' U R",
        "AS2 (Columns)":             "R U2 R' U' F' R U R' U' R' F R2 U' R'",
        "AS3 (Backslash)":           "R2 D R' U R D' R' U R' U' R U' R'",
    }),
}

ZZ_ZBLL_STARTER = [
    ("H-ZBLL (5)", [
        ("H-ZBLL 1 (2-Gen Double Sune)",        "R U R' U R U' R' U R U2 R'"),
        ("H-ZBLL 2 (2-Gen Anti-Double Sune)",   "R U2 R' U' R U R' U' R U' R'"),
        ("H-ZBLL 3 (2-Gen Back Double Sune)",   "R' U' R U' R' U R U' R' U2 R"),
        ("H-ZBLL 4 (Triple Sexy F-Trigger)",    "F R U R' U' R U R' U' R U R' U' F'"),
        ("H-ZBLL 5 (RUL Sune-Niklas)",          "R U R' U R U L' U R' U' L"),
    ]),
    ("T-ZBLL (5)", [
        ("T-ZBLL 1 (2-Gen Sune-AntiSune)",      "R U2 R' U' R U' R2 U2 R U R' U R"),
        ("T-ZBLL 2 (2-Gen Back Sune-AntiSune)", "R' U2 R U R' U R2 U2 R' U' R U' R'"),
        ("T-ZBLL 3 (Fat Sledge / Chameleon)",   "r U R' U' r' F R F'"),
        ("T-ZBLL 4 (RUD Wide-r Commutator)",    "R' U R2 D r' U2 r D' R2 U' R"),
        ("T-ZBLL 5 (RUL Niklas T)",             "R' U R U2 R' L' U R U' L"),
    ]),
    ("U-ZBLL (5)", [
        ("U-ZBLL 1 (2-Gen Back-Sune Combo)",    "R' U' R U' R' U2 R2 U R' U R U2 R'"),
        ("U-ZBLL 2 (2-Gen Front-Sune Combo)",   "R U R' U R U2 R2 U' R U' R' U2 R"),
        ("U-ZBLL 3 (RUD Headlights Front)",     "R2 D R' U2 R D' R' U2 R'"),
        ("U-ZBLL 4 (RUD Headlights Back)",      "R2 D' R U2 R' D R U2 R"),
        ("U-ZBLL 5 (RUF Antisune-F)",           "R' U2 R F U' R' U' R U F'"),
    ]),
    ("L-ZBLL (5)", [
        ("L-ZBLL 1 (2-Gen Triple Sune)",        "R U R' U R U' R' U R U' R' U R U2 R'"),
        ("L-ZBLL 2 (2-Gen Double-U L-Combo)",   "R U2 R' U' R U' R' U2 R U R' U R U2 R'"),
        ("L-ZBLL 3 (Inverse Fat Sledge)",       "F' r U R' U' r' F R"),
        ("L-ZBLL 4 (RUD Bowtie Front)",         "R U2 R D R' U2 R D' R2"),
        ("L-ZBLL 5 (RUD Bowtie Back)",          "R' U2 R' D' R U2 R' D R2"),
    ]),
]

PLAY_SOURCES = [
    ("Original Algorithm", "orig"),
    ("Re-oriented (Translated Position)", "reoriented"),
    ("Swapped L/R (Translated Position)", "mirror_sel"),
    ("True Undo / Inverse (Translated Position)", "undo_sel"),
    ("Swapped L/R (Original Position)", "mirror_orig"),
    ("True Undo / Inverse (Original Position)", "undo_orig"),
]
KEY_TO_PLAY_LABEL = {k: lbl for lbl, k in PLAY_SOURCES}

OUTPUT_GROUPS = [
    ("Translated Position (Current View)", [
        ("reoriented", "Re-oriented (Translated Position)"),
        ("mirror_sel", "Swapped L/R (Translated Position)"),
        ("undo_sel",   "True Undo / Inverse (Translated Position)"),
    ]),
    ("Original Position", [
        ("mirror_orig", "Swapped L/R (Original Position)"),
        ("undo_orig",   "True Undo / Inverse (Original Position)"),
    ]),
]
OUTPUT_META = [item for _, items in OUTPUT_GROUPS for item in items]

HELP_CONTROLS = """
MAIN CUBE MOUSE ROTATION (1-Axis Lock + Snap on Release)
Each left-click drag on the Main Cube locks onto a single axis (X, Y, or Z), turns continuously while held, and smoothly finishes to the nearest 90° face when released:
• Drag Left / Right across the cube -> Rotates around Y-axis (horizontal spin).
• Drag Up / Down on the LEFT half -> Rotates around X-axis (tilt forward / back).
• Drag Up / Down on the RIGHT half -> Rotates around Z-axis (clockwise / counter-clockwise roll).

VIEW & WORKSPACE LAYOUT
• Drag the vertical divider between the 3D Viewport and the side panels to resize your workspace.
• View -> Show Original Position Cube toggles the corner picture-in-picture reference cube.
• View -> Cube View... adjusts Projection (True Perspective / Isometric) and viewing angles.
• Use A- / A+ in the Translated Algorithms header to resize algorithm text.

KEYBOARD SHORTCUTS & PC PRODUCTIVITY
• Ctrl+K: Open the searchable Popup Algorithm Browser (with ★ Favorites & cuber comparison).
• Space: Play Forward / Pause (when not typing or focused on a button).
• Left / Right Arrows: Step Backward / Forward one move (when not typing).
• R: Reset cube back to Solved state (when not typing).
• Ctrl+Z / Ctrl+Y: Undo / Redo manual cube turns, rotations, scrambles, and resets.
• F11 (Esc to exit): Toggle borderless full screen (app opens maximized by default).
• Setup Case (Apply Inverse): Scrambles the cube to the inverse of the active algorithm so Play visibly solves the case.
• Loop Playback: Repeats playback automatically (re-applying Setup Case when active).
• Drag-and-Drop: Drop .json/.txt/.csv/.md playback files onto the main window, or drop images/GIFs/videos/skin folders onto the window or Cube Skin dialog.
• File -> Save Cube Snapshot (PNG)... exports a crisp screenshot of the current 3D cube view.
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
• Original Position (shown in the top-right corner inset cube) defines the starting orientation for your Original Algorithm. Changing it updates the inset cube and recalculates translations—it does not rotate the Main Cube.
• Rotating the Main Cube selects the Translated Position. As Current View updates during rotation, Translated Position and Translated Algorithms update live.
• Dedicated Translated Algorithms Column:
  - Translated Position (Current View):
    1. Re-oriented (Translated Position): Exact same physical turns from the Main Cube's current Front & Top.
    2. Swapped L/R (Translated Position): Mirrors Left and Right sides in the Main Cube's view.
    3. True Undo / Inverse (Translated Position): Reverses order AND inverts every turn in the Main Cube's view.
  - Original Position:
    4. Swapped L/R (Original Position): Mirrors Left and Right sides in Original Position.
    5. True Undo / Inverse (Original Position): Reverses order AND inverts every turn in Original Position.
• Click the ▶ button next to any Translated Algorithm to switch Play Source and play it immediately.

LIBRARY & PLAYBACK FILES
• Built-in Basics, OLL (with 2-Look OLL listed first), PLL (5 sets), Roux (2-Look CMLL, LSE Essentials, and 5 Full CMLL sets), and ZZ (OCLL + EPLL, ZBLL Starter, and 5 Full COLL sets) are locked references. Click 'Save Copy to Custom' to save variations.
• File -> Preferences sets your Saved Alg folder, library format (.json, .txt, .csv, .md), and animation/performance settings.
• File -> Load Playback File supports simple JSON/TXT/CSV/MD move files and csTimer JSON exports.
"""

HELP_SKINS = """
UI THEMES MENU (15 Built-In Colour Themes)
• Click UI Themes -> Reset to Default to return to the Classic Dark theme at any time.
• Select any of the 15 built-in colour themes directly under the UI Themes menu (brightness-based contrast automatically adjusts text, borders, and accents).

CUBE SKIN MENU (Static Images, Animated GIFs & Looping Videos)
• Cube Skin -> Select Cube Skin... lets you apply images, animated GIFs/WebPs, and looping video files to any face of the Main Cube.
• Supported media types:
  - Static images: .jpg, .jpeg, .png, .bmp (1024×1024)
  - Animated images: .gif, .webp (full animation with true per-frame timing & disposal)
  - Videos (muted, looping): .mp4, .webm, .mov, .mkv, .avi, .m4v
• Formats can be mixed freely across sides (e.g., White.mp4, Yellow.gif, Green.png), or drag-and-drop media files / skin folders directly onto the Skins dialog or Main Window.
• Save Custom Cube Skin exports applied faces as White, Yellow, Green, Blue, Orange, Red plus skin_config.json.
• Picture Cube spans one image/video across the NxN face; Repeat Sticker repeats it on every sticker.
• Use Cube Skin -> Pause / Resume Animated Skins (or the dialog toggle) to pause live media at any time; media automatically pauses while the window is minimized.

GPU RENDERING ACCELERATION (Preferences -> Animation & Performance)
• Auto (Best Available) uses OpenGL GPU texture mapping (QOpenGLWidget + PyOpenGL) for smooth 60 FPS animated skins on up to 7×7×7 scrambled cubes, with automatic fallback to Qt QPainter (CPU) if PyOpenGL is not installed.
"""


# ==============================================================================
# SECTION 2: cube_engine (3D Math, Notation Translation, NxN Cube State)
# UI-agnostic — zero Qt imports.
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

    def snapshot(self):
        return {
            "n": self.n,
            "cubies": [
                {
                    "pos": c["pos"],
                    "stickers": {norm: dict(st) for norm, st in c["stickers"].items()},
                }
                for c in self.cubies
            ],
        }

    def restore_snapshot(self, snap):
        if not snap:
            return
        self.n = int(snap["n"])
        self.cubies = [
            {
                "pos": c["pos"],
                "stickers": {norm: dict(st) for norm, st in c["stickers"].items()},
            }
            for c in snap["cubies"]
        ]
        self.version += 1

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
# UI-agnostic — zero Qt imports.
# ==============================================================================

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
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
    return lum < 0.52

def contrast_fg(bg_hex):
    return "#FFFFFF" if is_color_dark(bg_hex) else "#11111B"

def count_alg_moves(alg_text, puzzle="3x3x3"):
    lines_toks, _ = parse_algorithm_multiline(alg_text or "", puzzle=puzzle)
    return sum(len(ln) for ln in lines_toks)


def generate_random_scramble(puzzle="3x3x3"):
    """Generate a clean WCA-style non-redundant scramble for 2x2x2 through 7x7x7."""
    n = int(puzzle[0]) if puzzle and puzzle[0].isdigit() else 3
    if n == 2:
        length = 11
        pool = [("R", "X"), ("U", "Y"), ("F", "Z")]
    elif n == 3:
        length = 20
        pool = [("R", "X"), ("L", "X"), ("U", "Y"), ("D", "Y"), ("F", "Z"), ("B", "Z")]
    elif n == 4:
        length = 40
        pool = [
            ("R", "X"), ("L", "X"), ("Rw", "X"),
            ("U", "Y"), ("D", "Y"), ("Uw", "Y"),
            ("F", "Z"), ("B", "Z"), ("Fw", "Z"),
        ]
    elif n == 5:
        length = 60
        pool = [
            ("R", "X"), ("L", "X"), ("Rw", "X"), ("Lw", "X"),
            ("U", "Y"), ("D", "Y"), ("Uw", "Y"), ("Dw", "Y"),
            ("F", "Z"), ("B", "Z"), ("Fw", "Z"), ("Bw", "Z"),
        ]
    elif n == 6:
        length = 80
        pool = [
            ("R", "X"), ("L", "X"), ("Rw", "X"), ("Lw", "X"), ("3Rw", "X"),
            ("U", "Y"), ("D", "Y"), ("Uw", "Y"), ("Dw", "Y"), ("3Uw", "Y"),
            ("F", "Z"), ("B", "Z"), ("Fw", "Z"), ("Bw", "Z"), ("3Fw", "Z"),
        ]
    else:
        length = 100
        pool = [
            ("R", "X"), ("L", "X"), ("Rw", "X"), ("Lw", "X"), ("3Rw", "X"), ("3Lw", "X"),
            ("U", "Y"), ("D", "Y"), ("Uw", "Y"), ("Dw", "Y"), ("3Uw", "Y"), ("3Dw", "Y"),
            ("F", "Z"), ("B", "Z"), ("Fw", "Z"), ("Bw", "Z"), ("3Fw", "Z"), ("3Bw", "Z"),
        ]

    mods = ["", "'", "2"]
    moves = []
    last_axis = None
    used_on_axis = set()
    for _ in range(length):
        if last_axis is None:
            candidates = pool
        else:
            candidates = [
                (mv, ax) for mv, ax in pool
                if ax != last_axis or (mv not in used_on_axis and n >= 3)
            ]
            if n == 2 or len(used_on_axis) >= 2:
                candidates = [(mv, ax) for mv, ax in pool if ax != last_axis]
        mv, ax = random.choice(candidates)
        if ax != last_axis:
            last_axis = ax
            used_on_axis = {mv}
        else:
            used_on_axis.add(mv)
        moves.append(mv + random.choice(mods))
    lines = [" ".join(moves[i:i + 15]) for i in range(0, len(moves), 15)]
    return "\n".join(lines)


def default_settings_dict():
    return {
        "alg_dir": APP_DIR,
        "alg_format": "json",
        "puzzle": "3x3x3",
        "controls_on_left": False,
        "show_ref_cube": True,
        "alg_font_size": DEFAULT_ALG_FONT,
        "projection": DEFAULT_PROJECTION,
        "view_angle_deg": DEFAULT_VIEW_ELEV,
        "view_yaw_deg": DEFAULT_VIEW_YAW,
        "anim_mode": "smooth",
        "render_backend": "auto",
        "anim_skin_res": 512,
        "anim_skin_fps": 30,
        "skins_paused": False,
        "mouse_sens": 1.0,
        "settings_version": APP_VERSION,
        "theme": DEFAULT_THEME,
        "favorites": [],
        "splitter_sizes": [],
        "last_alg_ref": None,
        "orig_front": "F",
        "orig_top": "U",
        "loop_playback": False,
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
                    if k == "output_visible" and isinstance(loaded[k], dict):
                        ov = loaded[k]
                        cleaned = {}
                        for out_k, _ in OUTPUT_META:
                            if out_k in ov:
                                cleaned[out_k] = bool(ov[out_k])
                            elif out_k == "undo_orig" and "undo" in ov:
                                cleaned[out_k] = bool(ov["undo"])
                            else:
                                cleaned[out_k] = True
                        d["output_visible"] = cleaned
                    elif isinstance(loaded[k], dict) and isinstance(d[k], dict):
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
            if d.get("render_backend") not in ("auto", "opengl", "qpainter"):
                d["render_backend"] = "auto"
            if d.get("anim_skin_res") not in (256, 512, 768):
                d["anim_skin_res"] = 512
            if d.get("anim_skin_fps") not in (24, 30, 60):
                d["anim_skin_fps"] = 30
            d["skins_paused"] = bool(d.get("skins_paused", False))
            d["show_ref_cube"] = bool(d.get("show_ref_cube", True))
            try:
                fsize = int(d.get("alg_font_size", DEFAULT_ALG_FONT))
            except Exception:
                fsize = DEFAULT_ALG_FONT
            prev_ver = str(loaded.get("settings_version", ""))
            if (not prev_ver or prev_ver < "7.2") and fsize == 12:
                fsize = DEFAULT_ALG_FONT
            d["settings_version"] = APP_VERSION
            d["alg_font_size"] = max(MIN_ALG_FONT, min(MAX_ALG_FONT, fsize))
            if not isinstance(d.get("favorites"), list):
                d["favorites"] = []
            else:
                d["favorites"] = [str(x) for x in d["favorites"] if isinstance(x, str)]
            if not isinstance(d.get("splitter_sizes"), list) or len(d["splitter_sizes"]) != 2:
                d["splitter_sizes"] = []
            else:
                try:
                    d["splitter_sizes"] = [int(d["splitter_sizes"][0]), int(d["splitter_sizes"][1])]
                except Exception:
                    d["splitter_sizes"] = []
            if d.get("orig_front") not in FACE_ORDER:
                d["orig_front"] = "F"
            v_f = FACE_DEFS[d["orig_front"]]["normal"]
            valid_tops = [f for f in FACE_ORDER if vec_dot(FACE_DEFS[f]["normal"], v_f) == 0]
            if d.get("orig_top") not in valid_tops:
                d["orig_top"] = valid_tops[0]
            d["loop_playback"] = bool(d.get("loop_playback", False))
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

            penalty, ms = (
                (time_info[0], time_info[1])
                if isinstance(time_info, list) and len(time_info) >= 2
                else (0, 0)
            )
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
# SECTION 4: cube_skins (Static Images + Animated GIF/WebP + MP4 Video Skins)
# Uses Qt native QImage, QMovie, and QMediaPlayer + QVideoSink.
# ==============================================================================

class SkinManager(QObject):
    """Manages per-face static images, animated GIF/WebP (QMovie), and looping videos (QMediaPlayer)."""

    frame_updated = Signal(str)  # Emits face key ("U", "D", "F", "B", "L", "R") when frame changes

    def __init__(self, parent=None):
        super().__init__(parent)
        self.faces = {
            f: {
                "path": "",
                "media_type": "none",  # "none" | "image" | "gif" | "video"
                "mode": "Picture Cube",
                "gaps": "inherit",
                "qimage": None,
                "has_alpha": False,
                "frame_seq": 0,
                "version": 0,
                "movie": None,
                "player": None,
                "sink": None,
                "audio": None,
                "last_video_ts": 0.0,
                "pause_after_first_frame": False,
            }
            for f in SKIN_FACE_ORDER
        }
        self.global_gaps = "gapped"
        self.crop_mode = "crop"
        self.static_res = 1024
        self.anim_res = 512
        self.anim_fps = 30
        self.user_paused = False
        self.window_paused = False

    def is_effectively_paused(self):
        return self.user_paused or self.window_paused

    def has_any_skin(self):
        return any(self.faces[f]["media_type"] != "none" for f in SKIN_FACE_ORDER)

    def has_any_animated_skin(self):
        return any(self.faces[f]["media_type"] in ("gif", "video") for f in SKIN_FACE_ORDER)

    def has_face_skin(self, fkey):
        return self.faces[fkey]["qimage"] is not None

    def face_media_label(self, fkey):
        mt = self.faces[fkey]["media_type"]
        return {"none": "", "image": "Image", "gif": "GIF", "video": "Video"}.get(mt, "")

    def face_is_seamless(self, fkey):
        g = self.faces[fkey]["gaps"]
        if g == "seamless":
            return True
        if g == "gapped":
            return False
        return self.global_gaps == "seamless"

    def set_anim_settings(self, anim_res=512, anim_fps=30):
        res_changed = (self.anim_res != anim_res)
        self.anim_res = anim_res
        self.anim_fps = max(1, int(anim_fps))
        if res_changed:
            for fkey in SKIN_FACE_ORDER:
                info = self.faces[fkey]
                if info["media_type"] == "gif" and info["movie"] is not None:
                    img = info["movie"].currentImage()
                    if not img.isNull():
                        self._store_frame_image(fkey, img, self.anim_res, smooth=True)

    def set_user_paused(self, paused):
        self.user_paused = bool(paused)
        self._apply_playback_pause_state()

    def set_window_paused(self, paused):
        self.window_paused = bool(paused)
        self._apply_playback_pause_state()

    def _apply_playback_pause_state(self):
        eff_paused = self.is_effectively_paused()
        for fkey in SKIN_FACE_ORDER:
            info = self.faces[fkey]
            if info["movie"] is not None:
                info["movie"].setPaused(eff_paused)
            if info["player"] is not None:
                if eff_paused:
                    if info["qimage"] is not None:
                        info["player"].pause()
                        info["pause_after_first_frame"] = False
                    else:
                        info["pause_after_first_frame"] = True
                else:
                    info["pause_after_first_frame"] = False
                    info["player"].play()

    def _prepare_qimage(self, qimg, target_size, smooth=True):
        if qimg is None or qimg.isNull():
            return None
        w, h = qimg.width(), qimg.height()
        if w <= 0 or h <= 0:
            return None
        if self.crop_mode == "crop" and w != h:
            side = min(w, h)
            left = (w - side) // 2
            top = (h - side) // 2
            qimg = qimg.copy(left, top, side, side)
        mode = Qt.TransformationMode.SmoothTransformation if smooth else Qt.TransformationMode.FastTransformation
        if qimg.width() != target_size or qimg.height() != target_size:
            qimg = qimg.scaled(target_size, target_size, Qt.AspectRatioMode.IgnoreAspectRatio, mode)
        if qimg.format() != QImage.Format.Format_RGBA8888:
            qimg = qimg.convertToFormat(QImage.Format.Format_RGBA8888)
        return qimg

    def _store_frame_image(self, fkey, raw_qimg, target_size, smooth=True, check_alpha=True):
        prepared = self._prepare_qimage(raw_qimg, target_size, smooth=smooth)
        if prepared is None:
            return False
        info = self.faces[fkey]
        info["qimage"] = prepared
        info["has_alpha"] = bool(check_alpha and raw_qimg.hasAlphaChannel())
        info["frame_seq"] += 1
        self.frame_updated.emit(fkey)
        return True

    def _stop_face_media(self, fkey):
        info = self.faces[fkey]
        if info["movie"] is not None:
            try:
                info["movie"].stop()
                info["movie"].frameChanged.disconnect()
            except Exception:
                pass
            info["movie"].deleteLater()
            info["movie"] = None

        if info["sink"] is not None:
            try:
                info["sink"].videoFrameChanged.disconnect()
            except Exception:
                pass
            info["sink"].deleteLater()
            info["sink"] = None

        if info["player"] is not None:
            try:
                info["player"].stop()
                info["player"].setVideoSink(None)
                info["player"].setSource(QUrl())
            except Exception:
                pass
            info["player"].deleteLater()
            info["player"] = None

        if info["audio"] is not None:
            info["audio"].deleteLater()
            info["audio"] = None

        info["pause_after_first_frame"] = False

    def load_face_file(self, fkey, path):
        if not path or not os.path.exists(path):
            self.clear_face(fkey)
            return False, "File not found."

        ext = os.path.splitext(path)[1].lower()
        self._stop_face_media(fkey)
        info = self.faces[fkey]

        # 1. Video files (.mp4, .webm, .mov, .mkv, .avi, .m4v)
        if ext in VIDEO_EXTS:
            if not HAS_MULTIMEDIA:
                self.clear_face(fkey)
                return False, "PySide6.QtMultimedia is not available in this Python environment."
            try:
                player = QMediaPlayer(self)
                sink = QVideoSink(self)
                audio = QAudioOutput(self)
                audio.setMuted(True)
                audio.setVolume(0.0)
                player.setAudioOutput(audio)
                player.setVideoSink(sink)
                player.setLoops(getattr(QMediaPlayer.Loops, "Infinite", -1))

                info["path"] = path
                info["media_type"] = "video"
                info["qimage"] = None
                info["has_alpha"] = False
                info["player"] = player
                info["sink"] = sink
                info["audio"] = audio
                info["last_video_ts"] = 0.0
                info["pause_after_first_frame"] = self.is_effectively_paused()
                info["version"] += 1

                sink.videoFrameChanged.connect(lambda frame, k=fkey: self._on_video_frame(k, frame))
                player.setSource(QUrl.fromLocalFile(os.path.abspath(path)))
                player.play()
                return True, "Loaded video"
            except Exception as exc:
                self.clear_face(fkey)
                return False, str(exc)

        # 2. Potentially animated image (.gif, .webp)
        if ext in ANIM_IMAGE_EXTS:
            movie = QMovie(path, parent=self)
            if movie.isValid() and movie.frameCount() != 1:
                movie.setCacheMode(QMovie.CacheMode.CacheNone)
                info["path"] = path
                info["media_type"] = "gif"
                info["movie"] = movie
                info["version"] += 1

                movie.jumpToFrame(0)
                first_img = movie.currentImage()
                if not first_img.isNull():
                    self._store_frame_image(fkey, first_img, self.anim_res, smooth=True, check_alpha=True)

                movie.frameChanged.connect(lambda _idx, k=fkey: self._on_gif_frame(k))
                movie.start()
                if self.is_effectively_paused():
                    movie.setPaused(True)
                return True, "Loaded animated image"
            movie.deleteLater()

        # 3. Static image (.jpg, .png, .bmp, single-frame .gif/.webp)
        raw = QImage(path)
        if raw.isNull():
            self.clear_face(fkey)
            return False, "Unsupported or corrupted image file."

        info["path"] = path
        info["media_type"] = "image"
        info["version"] += 1
        ok = self._store_frame_image(fkey, raw, self.static_res, smooth=True, check_alpha=True)
        if not ok:
            self.clear_face(fkey)
            return False, "Failed to prepare image."
        return True, "Loaded image"

    def _on_gif_frame(self, fkey):
        info = self.faces[fkey]
        movie = info["movie"]
        if movie is None:
            return
        img = movie.currentImage()
        if not img.isNull():
            self._store_frame_image(fkey, img, self.anim_res, smooth=True, check_alpha=True)

    def _on_video_frame(self, fkey, video_frame):
        info = self.faces[fkey]
        if info["player"] is None or video_frame is None or not video_frame.isValid():
            return
        now = time.perf_counter()
        min_dt = 1.0 / max(1, self.anim_fps)
        if info["qimage"] is not None and (now - info["last_video_ts"]) < (min_dt * 0.85):
            return
        info["last_video_ts"] = now

        img = video_frame.toImage()
        if img.isNull():
            return
        smooth = self.anim_fps <= 30
        self._store_frame_image(fkey, img, self.anim_res, smooth=smooth, check_alpha=False)

        if info["pause_after_first_frame"] and info["player"] is not None:
            info["pause_after_first_frame"] = False
            info["player"].pause()

    def clear_face(self, fkey):
        self._stop_face_media(fkey)
        info = self.faces[fkey]
        info["path"] = ""
        info["media_type"] = "none"
        info["qimage"] = None
        info["has_alpha"] = False
        info["frame_seq"] += 1
        info["version"] += 1
        self.frame_updated.emit(fkey)

    def clear_all(self):
        for fkey in SKIN_FACE_ORDER:
            self.clear_face(fkey)

    def shutdown(self):
        for fkey in SKIN_FACE_ORDER:
            self._stop_face_media(fkey)

    def reload_all(self):
        for fkey in SKIN_FACE_ORDER:
            p = self.faces[fkey]["path"]
            if p:
                self.load_face_file(fkey, p)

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

        files = {}
        for fn in os.listdir(folder):
            stem, ext = os.path.splitext(fn)
            if ext.lower() in SKIN_MEDIA_EXTS:
                files[stem.lower()] = os.path.join(folder, fn)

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

    def get_face_qimage(self, fkey):
        return self.faces[fkey]["qimage"]


# ==============================================================================
# SECTION 5: cube_renderer (PySide6 QOpenGLWidget GPU Renderer + QPainter Fallback)
# Renders Main Cube (with GPU-accelerated static/GIF/video textures) + optional
# corner PiP Original Position cube + crisp QPainter overlays.
# ==============================================================================

class CubeGLViewport(QOpenGLWidget):
    """Hardware-accelerated OpenGL 3D Cube Viewport with automatic QPainter fallback."""

    mouse_pressed = Signal(float, float, int)   # x, y, width
    mouse_dragged = Signal(float, float)        # x, y
    mouse_released = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 260)
        self.setMouseTracking(False)

        self._gl_ready = False
        self._gl_failed = False
        self._tex_ids = {}
        self._tex_seq = {}
        self._tex_size = {}
        self._active_backend_label = "OpenGL GPU (Initializing)"

        # Render state supplied by RubiksCubeApp
        self.main_cube = None
        self.ref_cube = None
        self.rot_matrix = flat_matrix_for("F", "U")
        self.view_base_mat = build_view_base_matrix(DEFAULT_VIEW_ELEV, DEFAULT_VIEW_YAW)
        self.orig_f = "F"
        self.orig_t = "U"
        self.trans_f = "F"
        self.trans_t = "U"
        self.projection = DEFAULT_PROJECTION
        self.show_labels = True
        self.show_letters = True
        self.show_ref_cube = True
        self.anim_state = None
        self.skins = None
        self.pref_backend = "auto"

        self.bg_hex = "#1F2230"
        self.fg_hex = "#E6EAF2"
        self.pip_bg_hex = "#161822"
        self.border_hex = "#3A4058"

    @staticmethod
    def main_center_x(width, show_ref_cube=True):
        return width * (0.45 if show_ref_cube else 0.50)

    def active_backend_label(self):
        return self._active_backend_label

    @staticmethod
    def resolve_backend(pref_backend):
        if pref_backend == "qpainter":
            return "qpainter"
        if HAS_QT_OPENGL and HAS_PYOPENGL:
            return "opengl"
        return "qpainter"

    def _should_use_opengl(self):
        return (
            HAS_QT_OPENGL
            and HAS_PYOPENGL
            and self._gl_ready
            and not self._gl_failed
            and self.pref_backend != "qpainter"
        )

    def set_render_state(
        self,
        main_cube,
        ref_cube,
        rot_matrix,
        view_base_mat,
        orig_f,
        orig_t,
        trans_f,
        trans_t,
        projection,
        show_labels,
        show_letters,
        anim_state,
        skins,
        bg_hex,
        fg_hex,
        pip_bg_hex,
        border_hex,
        pref_backend="auto",
        show_ref_cube=True,
    ):
        self.main_cube = main_cube
        self.ref_cube = ref_cube
        self.rot_matrix = rot_matrix
        self.view_base_mat = view_base_mat
        self.orig_f = orig_f
        self.orig_t = orig_t
        self.trans_f = trans_f
        self.trans_t = trans_t
        self.projection = projection
        self.show_labels = show_labels
        self.show_letters = show_letters
        self.anim_state = anim_state
        self.skins = skins
        self.bg_hex = bg_hex
        self.fg_hex = fg_hex
        self.pip_bg_hex = pip_bg_hex
        self.border_hex = border_hex
        self.pref_backend = pref_backend
        self.show_ref_cube = show_ref_cube
        self.update()

    # --- Mouse Events ---
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            self.mouse_pressed.emit(float(pos.x()), float(pos.y()), max(1, self.width()))
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            pos = event.position()
            self.mouse_dragged.emit(float(pos.x()), float(pos.y()))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.mouse_released.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    # --- OpenGL Lifecycle ---
    def initializeGL(self):
        if not (HAS_QT_OPENGL and HAS_PYOPENGL):
            self._gl_ready = False
            return
        try:
            GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 4)
            self._tex_ids = {}
            self._tex_seq = {}
            self._tex_size = {}
            for fkey in SKIN_FACE_ORDER:
                tid = int(GL.glGenTextures(1))
                GL.glBindTexture(GL.GL_TEXTURE_2D, tid)
                GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
                GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
                GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE)
                GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)
                self._tex_ids[fkey] = tid
                self._tex_seq[fkey] = -1
                self._tex_size[fkey] = (0, 0)
            GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
            self._gl_ready = True
            self._gl_failed = False
        except Exception:
            self._gl_ready = False
            self._gl_failed = True

    def cleanup_gl(self):
        if not (HAS_QT_OPENGL and HAS_PYOPENGL and self._gl_ready and self._tex_ids):
            return
        try:
            self.makeCurrent()
            GL.glDeleteTextures(list(self._tex_ids.values()))
            self._tex_ids.clear()
            self.doneCurrent()
        except Exception:
            pass

    def _sync_face_texture_gl(self, fkey):
        if self.skins is None:
            return None
        info = self.skins.faces[fkey]
        qimg = info["qimage"]
        if qimg is None or qimg.isNull():
            return None
        tid = self._tex_ids.get(fkey)
        if not tid:
            return None

        seq = info["frame_seq"]
        if self._tex_seq.get(fkey) != seq:
            w, h = qimg.width(), qimg.height()
            if qimg.format() != QImage.Format.Format_RGBA8888:
                qimg = qimg.convertToFormat(QImage.Format.Format_RGBA8888)
            raw = bytes(qimg.constBits())
            GL.glBindTexture(GL.GL_TEXTURE_2D, tid)
            GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 4)
            if self._tex_size.get(fkey) == (w, h):
                GL.glTexSubImage2D(GL.GL_TEXTURE_2D, 0, 0, 0, w, h, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, raw)
            else:
                GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA, w, h, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, raw)
                self._tex_size[fkey] = (w, h)
            self._tex_seq[fkey] = seq
        return tid

    @staticmethod
    def _project_pt(pt3, cx, cy, scale, is_persp):
        if is_persp:
            cam_dist = 8.5
            persp = cam_dist / (cam_dist - pt3[2])
            return cx + pt3[0] * scale * persp, cy - pt3[1] * scale * persp
        return cx + pt3[0] * scale, cy - pt3[1] * scale

    @staticmethod
    def _gl_projection_column_major(w, h, cx, cy, scale, is_persp):
        ax = (2.0 * scale) / max(1.0, float(w))
        ay = (2.0 * scale) / max(1.0, float(h))
        cx_ndc = (2.0 * cx / max(1.0, float(w))) - 1.0
        cy_ndc = 1.0 - (2.0 * cy / max(1.0, float(h)))
        if is_persp:
            d = 8.5
            return [
                ax, 0.0, 0.0, 0.0,
                0.0, ay, 0.0, 0.0,
                -cx_ndc / d, -cy_ndc / d, -0.15, -1.0 / d,
                cx_ndc, cy_ndc, 0.0, 1.0,
            ]
        return [
            ax, 0.0, 0.0, 0.0,
            0.0, ay, 0.0, 0.0,
            0.0, 0.0, -0.1, 0.0,
            cx_ndc, cy_ndc, 0.0, 1.0,
        ]

    def _draw_cube_gl(self, cube_state, rot_mat, w, h, cx, cy, scale, front_face, top_face,
                      is_persp, anim_state, use_skins):
        """Render an NxN cube directly on the GPU with depth testing and texture mapping."""
        proj_col = self._gl_projection_column_major(w, h, cx, cy, scale, is_persp)
        GL.glMatrixMode(GL.GL_PROJECTION)
        GL.glLoadMatrixf(proj_col)
        GL.glMatrixMode(GL.GL_MODELVIEW)
        GL.glLoadIdentity()

        n = cube_state.n
        half_cubie = 1.0 / n
        unit_step = 1.0 / n
        anim = anim_state
        stickers_only = anim is None
        cam_pos = (0.0, 0.0, 8.5)
        uv_corners = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]

        rot_basis = {
            norm: (
                mat_vec(rot_mat, norm),
                mat_vec(rot_mat, u_vec),
                mat_vec(rot_mat, v_vec),
            )
            for norm, (u_vec, v_vec) in CUBIE_BASIS.items()
        }

        v_F = FACE_DEFS[front_face]["normal"]
        v_U = FACE_DEFS[top_face]["normal"]
        letters = []

        # Collect quads grouped into untextured bases, solid stickers, and textured stickers per face
        base_quads = []
        solid_stickers = []
        tex_stickers = {f: [] for f in SKIN_FACE_ORDER}
        outline_quads = []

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
                    if vec_dot(fn_cam, to_cam) <= 0.0:
                        continue
                else:
                    if fn_cam[2] <= 0.0:
                        continue

                seamless = use_skins and st is not None and self.skins is not None and self.skins.face_is_seamless(st["orig_face"])

                if not (seamless and stickers_only):
                    b_verts = [
                        (
                            fc_cam[0] + fu_cam[0] * (su * half_cubie) + fv_cam[0] * (sv * half_cubie),
                            fc_cam[1] + fu_cam[1] * (su * half_cubie) + fv_cam[1] * (sv * half_cubie),
                            fc_cam[2] + fu_cam[2] * (su * half_cubie) + fv_cam[2] * (sv * half_cubie),
                        )
                        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ]
                    base_quads.append(b_verts)

                if st is not None:
                    orig_f = st["orig_face"]
                    pad = 0.0 if seamless else (half_cubie * 0.14)
                    s_half = half_cubie - pad
                    sc_cam = (
                        fc_cam[0] + fn_cam[0] * 0.008,
                        fc_cam[1] + fn_cam[1] * 0.008,
                        fc_cam[2] + fn_cam[2] * 0.008,
                    )
                    s_verts = [
                        (
                            sc_cam[0] + fu_cam[0] * (su * s_half) + fv_cam[0] * (sv * s_half),
                            sc_cam[1] + fu_cam[1] * (su * s_half) + fv_cam[1] * (sv * s_half),
                            sc_cam[2] + fu_cam[2] * (su * s_half) + fv_cam[2] * (sv * s_half),
                        )
                        for su, sv in ((-1, 1), (-1, -1), (1, -1), (1, 1))
                    ]

                    has_tex = use_skins and self.skins is not None and self.skins.has_face_skin(orig_f)
                    has_alpha = has_tex and self.skins.faces[orig_f]["has_alpha"]

                    if (not has_tex) or has_alpha:
                        r, g, b = hex_to_rgb(st["color"])
                        solid_stickers.append(((r / 255.0, g / 255.0, b / 255.0), s_verts))

                    if has_tex:
                        rot_k = st["rot_steps"] % 4
                        tile_uvs = uv_corners[rot_k:] + uv_corners[:rot_k]
                        is_repeat = self.skins.faces[orig_f]["mode"] == "Repeat Sticker" or n == 1
                        if is_repeat:
                            uvs = tile_uvs
                        else:
                            col, row = st["col"], st["row"]
                            uvs = [((col + u) / n, (row + v) / n) for (u, v) in tile_uvs]

                        if has_alpha:
                            t_verts = [
                                (vx + fn_cam[0] * 0.004, vy + fn_cam[1] * 0.004, vz + fn_cam[2] * 0.004)
                                for (vx, vy, vz) in s_verts
                            ]
                        else:
                            t_verts = s_verts
                        tex_stickers[orig_f].append((t_verts, uvs))

                    if not seamless:
                        outline_quads.append(s_verts)

                    if st["letter"] and self.show_letters:
                        lpos_cam = sc_cam
                        if self.show_labels and not is_moving:
                            if norm == v_F:
                                lpos_cam = mat_vec(
                                    rot_mat,
                                    vec_add(vec_add(c_pos, vec_scale(norm, half_cubie + 0.01)), vec_scale(v_U, -0.58)),
                                )
                            elif norm == v_U:
                                lpos_cam = mat_vec(
                                    rot_mat,
                                    vec_add(vec_add(c_pos, vec_scale(norm, half_cubie + 0.01)), vec_scale(v_F, -0.58)),
                                )
                        lx, ly = self._project_pt(lpos_cam, cx, cy, scale, is_persp)
                        letters.append((lx, ly, st["letter"]))

        # Pass 1: Dark cubie body quads
        GL.glDisable(GL.GL_TEXTURE_2D)
        GL.glDisable(GL.GL_BLEND)
        if base_quads:
            GL.glColor3f(17.0 / 255.0, 17.0 / 255.0, 27.0 / 255.0)
            GL.glBegin(GL.GL_QUADS)
            for verts in base_quads:
                for vx, vy, vz in verts:
                    GL.glVertex3f(vx, vy, vz)
            GL.glEnd()

        # Pass 2: Solid colored stickers
        if solid_stickers:
            GL.glBegin(GL.GL_QUADS)
            for (r, g, b), verts in solid_stickers:
                GL.glColor3f(r, g, b)
                for vx, vy, vz in verts:
                    GL.glVertex3f(vx, vy, vz)
            GL.glEnd()

        # Pass 3: GPU-textured stickers grouped by face (at most 6 texture binds total!)
        if use_skins and self.skins is not None:
            GL.glEnable(GL.GL_TEXTURE_2D)
            GL.glColor4f(1.0, 1.0, 1.0, 1.0)
            for fkey in SKIN_FACE_ORDER:
                items = tex_stickers[fkey]
                if not items:
                    continue
                tid = self._sync_face_texture_gl(fkey)
                if not tid:
                    continue
                has_alpha = self.skins.faces[fkey]["has_alpha"]
                if has_alpha:
                    GL.glEnable(GL.GL_BLEND)
                    GL.glBlendFunc(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA)
                else:
                    GL.glDisable(GL.GL_BLEND)
                GL.glBindTexture(GL.GL_TEXTURE_2D, tid)
                GL.glBegin(GL.GL_QUADS)
                for verts, uvs in items:
                    for (vx, vy, vz), (u, v) in zip(verts, uvs):
                        GL.glTexCoord2f(u, v)
                        GL.glVertex3f(vx, vy, vz)
                GL.glEnd()
            GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
            GL.glDisable(GL.GL_TEXTURE_2D)
            GL.glDisable(GL.GL_BLEND)

        # Pass 4: Subtle sticker outlines for crisp separation
        if outline_quads:
            GL.glLineWidth(1.0)
            GL.glColor3f(24.0 / 255.0, 25.0 / 255.0, 38.0 / 255.0)
            for verts in outline_quads:
                GL.glBegin(GL.GL_LINE_LOOP)
                for vx, vy, vz in verts:
                    GL.glVertex3f(vx, vy, vz)
                GL.glEnd()

        return letters

    # --- QPainter CPU Fallback Renderer ---
    def _draw_cube_qpainter(self, painter, cube_state, rot_mat, cx, cy, scale, front_face, top_face,
                            is_persp, anim_state, use_skins):
        n = cube_state.n
        half_cubie = 1.0 / n
        unit_step = 1.0 / n
        anim = anim_state
        stickers_only = anim is None
        cam_pos = (0.0, 0.0, 8.5)
        uv_corners = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]

        rot_basis = {
            norm: (
                mat_vec(rot_mat, norm),
                mat_vec(rot_mat, u_vec),
                mat_vec(rot_mat, v_vec),
            )
            for norm, (u_vec, v_vec) in CUBIE_BASIS.items()
        }

        v_F = FACE_DEFS[front_face]["normal"]
        v_U = FACE_DEFS[top_face]["normal"]
        draw_items = []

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

                seamless = use_skins and st is not None and self.skins is not None and self.skins.face_is_seamless(st["orig_face"])

                base_poly = None
                if not (seamless and stickers_only):
                    base_poly = QPolygonF([
                        QPointF(*self._project_pt(
                            (
                                fc_cam[0] + fu_cam[0] * (su * half_cubie) + fv_cam[0] * (sv * half_cubie),
                                fc_cam[1] + fu_cam[1] * (su * half_cubie) + fv_cam[1] * (sv * half_cubie),
                                fc_cam[2] + fu_cam[2] * (su * half_cubie) + fv_cam[2] * (sv * half_cubie),
                            ),
                            cx, cy, scale, is_persp,
                        ))
                        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ])

                sticker_info = None
                if st is not None:
                    pad = 0.0 if seamless else (half_cubie * 0.14)
                    s_half = half_cubie - pad
                    sc_cam = (
                        fc_cam[0] + fn_cam[0] * 0.002,
                        fc_cam[1] + fn_cam[1] * 0.002,
                        fc_cam[2] + fn_cam[2] * 0.002,
                    )
                    s_poly = QPolygonF([
                        QPointF(*self._project_pt(
                            (
                                sc_cam[0] + fu_cam[0] * (su * s_half) + fv_cam[0] * (sv * s_half),
                                sc_cam[1] + fu_cam[1] * (su * s_half) + fv_cam[1] * (sv * s_half),
                                sc_cam[2] + fu_cam[2] * (su * s_half) + fv_cam[2] * (sv * s_half),
                            ),
                            cx, cy, scale, is_persp,
                        ))
                        for su, sv in ((-1, 1), (-1, -1), (1, -1), (1, 1))
                    ])

                    rot_k = st["rot_steps"] % 4
                    tile_uvs = uv_corners[rot_k:] + uv_corners[:rot_k]

                    lpos = None
                    if st["letter"] and self.show_letters:
                        lpos_cam = sc_cam
                        if self.show_labels and not is_moving:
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

                    sticker_info = {
                        "poly": s_poly,
                        "color": st["color"],
                        "orig_face": st["orig_face"],
                        "col": st["col"],
                        "row": st["row"],
                        "tile_uvs": tile_uvs,
                        "seamless": seamless,
                        "letter": st["letter"],
                        "lpos": lpos,
                    }

                draw_items.append((depth_key, base_poly, sticker_info))

        draw_items.sort(key=lambda it: it[0])

        base_brush = QBrush(QColor("#11111B"))
        base_pen = QPen(QColor("#000000"), 1.0)
        sticker_pen = QPen(QColor("#181926"), 1.0)
        no_pen = QPen(Qt.PenStyle.NoPen)

        letters = []
        for _d, base_poly, st in draw_items:
            if base_poly is not None:
                painter.setPen(base_pen)
                painter.setBrush(base_brush)
                painter.drawPolygon(base_poly)

            if st is not None:
                painter.setPen(no_pen if st["seamless"] else sticker_pen)
                painter.setBrush(QBrush(QColor(st["color"])))
                painter.drawPolygon(st["poly"])

                orig_f = st["orig_face"]
                if use_skins and self.skins is not None and self.skins.has_face_skin(orig_f):
                    qimg = self.skins.get_face_qimage(orig_f)
                    if qimg is not None and not qimg.isNull():
                        iw, ih = qimg.width(), qimg.height()
                        is_repeat = self.skins.faces[orig_f]["mode"] == "Repeat Sticker" or n == 1
                        if is_repeat:
                            src_poly = QPolygonF([QPointF(u * iw, v * ih) for (u, v) in st["tile_uvs"]])
                        else:
                            col, row = st["col"], st["row"]
                            src_poly = QPolygonF([
                                QPointF(((col + u) / n) * iw, ((row + v) / n) * ih)
                                for (u, v) in st["tile_uvs"]
                            ])
                        xform = QTransform()
                        if QTransform.quadToQuad(src_poly, st["poly"], xform):
                            painter.save()
                            clip_path = QPainterPath()
                            clip_path.addPolygon(st["poly"])
                            painter.setClipPath(clip_path)
                            painter.setTransform(xform, True)
                            painter.drawImage(0, 0, qimg)
                            painter.restore()
                            if not st["seamless"]:
                                painter.setPen(sticker_pen)
                                painter.setBrush(Qt.BrushStyle.NoBrush)
                                painter.drawPolygon(st["poly"])

                if st["letter"] and st["lpos"] is not None:
                    letters.append((st["lpos"][0], st["lpos"][1], st["letter"]))

        return letters

    # --- QPainter 2D Overlays (Badges, Center Letters, PiP Header) ---
    @staticmethod
    def _draw_shadow_text(painter, x, y, text, font, fill_hex="#FFFFFF"):
        painter.setFont(font)
        fm = QFontMetrics(font)
        tw = fm.horizontalAdvance(text)
        th = fm.ascent()
        tx = x - tw / 2.0
        ty = y + th / 2.0 - 1.0
        painter.setPen(QColor("#000000"))
        painter.drawText(QPointF(tx + 1.0, ty + 1.0), text)
        painter.drawText(QPointF(tx - 1.0, ty - 1.0), text)
        painter.setPen(QColor(fill_hex))
        painter.drawText(QPointF(tx, ty), text)

    @staticmethod
    def _draw_face_badge(painter, x, y, text, font, fg_hex, border_hex, pad_x=8, pad_y=3, border_w=2):
        painter.setFont(font)
        fm = QFontMetrics(font)
        tw = fm.horizontalAdvance(text)
        th = fm.height()
        rect = QRectF(
            x - tw / 2.0 - pad_x,
            y - th / 2.0 - pad_y,
            tw + 2.0 * pad_x,
            th + 2.0 * pad_y,
        )
        painter.setBrush(QBrush(QColor("#11111B")))
        painter.setPen(QPen(QColor(border_hex), float(border_w)))
        painter.drawRoundedRect(rect, 3.0, 3.0)
        painter.setPen(QColor(fg_hex))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

    def _draw_front_top_badges(self, painter, rot_mat, front_face, top_face, cx, cy, scale, is_persp):
        v_F = FACE_DEFS[front_face]["normal"]
        v_U = FACE_DEFS[top_face]["normal"]
        compact = scale < 75.0
        badge_sz = max(7, min(18, int(scale * (0.115 if compact else 0.10))))
        pad_x, pad_y = (5, 2) if compact else (8, 3)
        cam_pos = (0.0, 0.0, 8.5)
        font = QFont("Segoe UI", badge_sz, QFont.Weight.Bold)

        for f_norm, text_lbl, accent in ((v_F, "FRONT", "#FFFFFF"), (v_U, "TOP", "#00F5D4")):
            fn_cam = mat_vec(rot_mat, f_norm)
            if is_persp:
                to_cam = (cam_pos[0] - fn_cam[0], cam_pos[1] - fn_cam[1], cam_pos[2] - fn_cam[2])
                visible = vec_dot(fn_cam, to_cam) > 0.18
            else:
                visible = fn_cam[2] > 0.16
            if visible:
                bx, by = self._project_pt(mat_vec(rot_mat, vec_scale(f_norm, 1.04)), cx, cy, scale, is_persp)
                self._draw_face_badge(
                    painter, bx, by, text_lbl, font,
                    fg_hex=accent, border_hex=accent,
                    pad_x=pad_x, pad_y=pad_y, border_w=1 if compact else 2,
                )

    def capture_snapshot_image(self):
        """Capture the current 3D cube viewport (OpenGL GPU or QPainter CPU) as a QImage."""
        if HAS_QT_OPENGL and isinstance(self, QOpenGLWidget) and hasattr(self, "grabFramebuffer"):
            try:
                img = self.grabFramebuffer()
                if img is not None and not img.isNull():
                    return img
            except Exception:
                pass
        return self.grab().toImage()

    def paintGL(self):
        self._render_frame()

    def paintEvent(self, event):
        if HAS_QT_OPENGL and isinstance(self, QOpenGLWidget):
            super().paintEvent(event)
        else:
            self._render_frame()

    def _render_frame(self):
        if self.main_cube is None or self.ref_cube is None:
            return
        w = self.width()
        h = self.height()
        if w < 24 or h < 24:
            return

        dpr = float(self.devicePixelRatioF()) if hasattr(self, "devicePixelRatioF") else 1.0
        is_persp = (self.projection == "persp")
        base_factor = (0.30 if not is_persp else 0.275) * ZOOM_MULT
        main_cx = self.main_center_x(w, self.show_ref_cube)
        main_cy = h * 0.52 if self.show_ref_cube else h * 0.50
        main_scale = min(w * (0.86 if self.show_ref_cube else 0.94), h * 0.94) * base_factor

        ref_mat = mat_mul(self.view_base_mat, flat_matrix_for(self.orig_f, self.orig_t))
        pip_box = None
        ref_cx = ref_cy = ref_scale = 0.0
        if self.show_ref_cube and w >= 240 and h >= 200:
            pip_w = max(136, min(206, int(min(w * 0.30, h * 0.35))))
            pip_h = int(pip_w * 1.06)
            pad = 12
            x1 = w - pad
            y0 = pad
            x0 = x1 - pip_w
            y1 = y0 + pip_h
            pip_box = (x0, y0, x1, y1)
            ref_cx = (x0 + x1) / 2.0
            ref_cy = y0 + 24 + (pip_h - 24) / 2.0
            ref_scale = min(pip_w, pip_h - 24) * (0.295 if not is_persp else 0.27)

        use_skins = self.skins is not None and self.skins.has_any_skin()
        main_letters = []
        ref_letters = []

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        if self._should_use_opengl():
            try:
                painter.beginNativePainting()
                bg_r, bg_g, bg_b = hex_to_rgb(self.bg_hex)
                GL.glViewport(0, 0, max(1, int(round(w * dpr))), max(1, int(round(h * dpr))))
                GL.glDisable(GL.GL_SCISSOR_TEST)
                GL.glClearColor(bg_r / 255.0, bg_g / 255.0, bg_b / 255.0, 1.0)
                GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
                GL.glEnable(GL.GL_DEPTH_TEST)
                GL.glDepthFunc(GL.GL_LESS)

                main_letters = self._draw_cube_gl(
                    self.main_cube, self.rot_matrix, w, h, main_cx, main_cy, main_scale,
                    self.trans_f, self.trans_t, is_persp, self.anim_state, use_skins,
                )

                if pip_box is not None:
                    x0, y0, x1, y1 = pip_box
                    sx = int(round(x0 * dpr))
                    sy = int(round((h - y1) * dpr))
                    sw = max(1, int(round((x1 - x0) * dpr)))
                    sh = max(1, int(round((y1 - y0) * dpr)))
                    pr, pg, pb = hex_to_rgb(self.pip_bg_hex)
                    GL.glEnable(GL.GL_SCISSOR_TEST)
                    GL.glScissor(sx, sy, sw, sh)
                    GL.glClearColor(pr / 255.0, pg / 255.0, pb / 255.0, 1.0)
                    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
                    ref_letters = self._draw_cube_gl(
                        self.ref_cube, ref_mat, w, h, ref_cx, ref_cy, ref_scale,
                        self.orig_f, self.orig_t, is_persp, None, False,
                    )
                    GL.glDisable(GL.GL_SCISSOR_TEST)

                GL.glDisable(GL.GL_DEPTH_TEST)
                GL.glDisable(GL.GL_TEXTURE_2D)
                GL.glDisable(GL.GL_BLEND)
                GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
                GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 4)
                GL.glMatrixMode(GL.GL_PROJECTION)
                GL.glLoadIdentity()
                GL.glMatrixMode(GL.GL_MODELVIEW)
                GL.glLoadIdentity()
                painter.endNativePainting()
                self._active_backend_label = "OpenGL GPU (Hardware)"
            except Exception:
                try:
                    painter.endNativePainting()
                except Exception:
                    pass
                self._gl_failed = True
                self._draw_qpainter_scene(
                    painter, w, h, main_cx, main_cy, main_scale, ref_mat,
                    pip_box, ref_cx, ref_cy, ref_scale, is_persp, use_skins,
                    main_letters, ref_letters,
                )
        else:
            self._draw_qpainter_scene(
                painter, w, h, main_cx, main_cy, main_scale, ref_mat,
                pip_box, ref_cx, ref_cy, ref_scale, is_persp, use_skins,
                main_letters, ref_letters,
            )

        # Crisp 2D Overlays (Center Letters, FRONT/TOP Badges, PiP Frame & Title)
        main_letter_font = QFont("Segoe UI", max(7, int(main_scale * 0.085)), QFont.Weight.Bold)
        for lx, ly, letter in main_letters:
            self._draw_shadow_text(painter, lx, ly, letter, main_letter_font)
        if self.show_labels:
            self._draw_front_top_badges(
                painter, self.rot_matrix, self.trans_f, self.trans_t,
                main_cx, main_cy, main_scale, is_persp,
            )

        if pip_box is not None:
            x0, y0, x1, y1 = pip_box
            painter.setPen(QPen(QColor(self.border_hex), 1.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(QRectF(x0 + 0.5, y0 + 0.5, (x1 - x0) - 1.0, (y1 - y0) - 1.0))

            ref_letter_font = QFont("Segoe UI", max(6, int(ref_scale * 0.11)), QFont.Weight.Bold)
            for lx, ly, letter in ref_letters:
                self._draw_shadow_text(painter, lx, ly, letter, ref_letter_font)
            if self.show_labels:
                self._draw_front_top_badges(
                    painter, ref_mat, self.orig_f, self.orig_t,
                    ref_cx, ref_cy, ref_scale, is_persp,
                )
            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            painter.setPen(QColor(self.fg_hex))
            painter.drawText(QRectF(x0, y0 + 2, x1 - x0, 20), Qt.AlignmentFlag.AlignCenter, "Original Position")

        painter.end()

    def _draw_qpainter_scene(self, painter, w, h, main_cx, main_cy, main_scale, ref_mat,
                             pip_box, ref_cx, ref_cy, ref_scale, is_persp, use_skins,
                             main_letters_out, ref_letters_out):
        self._active_backend_label = "Qt QPainter (CPU Fallback)"
        painter.fillRect(0, 0, w, h, QColor(self.bg_hex))
        main_letters_out.extend(
            self._draw_cube_qpainter(
                painter, self.main_cube, self.rot_matrix, main_cx, main_cy, main_scale,
                self.trans_f, self.trans_t, is_persp, self.anim_state, use_skins,
            )
        )
        if pip_box is not None:
            x0, y0, x1, y1 = pip_box
            painter.fillRect(QRectF(x0, y0, x1 - x0, y1 - y0), QColor(self.pip_bg_hex))
            ref_letters_out.extend(
                self._draw_cube_qpainter(
                    painter, self.ref_cube, ref_mat, ref_cx, ref_cy, ref_scale,
                    self.orig_f, self.orig_t, is_persp, None, False,
                )
            )


# ==============================================================================
# SECTION 6: cube_dialogs (Secondary Windows & Platform Helpers)
# ==============================================================================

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

def center_window_on_parent(dialog, parent, width=None, height=None, is_dark=True):
    dialog.adjustSize()
    hint = dialog.sizeHint()
    ww = max(width, hint.width()) if width else hint.width()
    wh = max(height, hint.height()) if height else hint.height()
    dialog.resize(ww, wh)

    if parent is not None:
        pg = parent.frameGeometry()
        screen = parent.screen() or QApplication.primaryScreen()
    else:
        screen = QApplication.primaryScreen()
        pg = screen.availableGeometry() if screen else QRect(0, 0, 1280, 720)

    avail = screen.availableGeometry() if screen else QRect(0, 0, 1280, 720)
    x = pg.x() + (pg.width() - ww) // 2
    y = pg.y() + (pg.height() - wh) // 2

    min_x = avail.left() + 8
    max_x = max(min_x, avail.right() - ww - 8)
    min_y = avail.top() + 8
    max_y = max(min_y, avail.bottom() - wh - 8)
    dialog.move(max(min_x, min(x, max_x)), max(min_y, min(y, max_y)))
    set_windows_titlebar_dark(dialog, is_dark)


class CsTimerSolveDialog(QDialog):
    def __init__(self, parent, solves, app):
        super().__init__(parent)
        self.setWindowTitle("Load Solve / Scramble from csTimer JSON")
        self.solves = solves
        self.result = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        info = QLabel(
            "Select a csTimer solve. The Scramble sets the starting cube state, "
            "and Bluetooth moves play back the solve."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(5)
        self.tree.setHeaderLabels(["Session", "#", "Time", "Bluetooth Moves?", "Scramble"])
        self.tree.setRootIsDecorated(False)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree.setAlternatingRowColors(True)
        hdr = self.tree.header()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.tree.setColumnWidth(0, 90)
        self.tree.setColumnWidth(1, 48)
        self.tree.setColumnWidth(2, 80)
        self.tree.setColumnWidth(3, 130)

        for i, s in enumerate(solves):
            has_bt = f"Yes ({len(s['solution'].split())} moves)" if s["solution"] else "Scramble Only"
            item = QTreeWidgetItem([s["session"], str(s["num"]), s["time_str"], has_bt, s["scramble"]])
            item.setData(0, Qt.ItemDataRole.UserRole, i)
            item.setTextAlignment(1, Qt.AlignmentFlag.AlignCenter)
            item.setTextAlignment(2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            item.setTextAlignment(3, Qt.AlignmentFlag.AlignCenter)
            self.tree.addTopLevelItem(item)
        if solves:
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
        self.tree.itemDoubleClicked.connect(lambda _it, _col: self._on_load())
        layout.addWidget(self.tree, 1)

        bt_box = QGroupBox("Optional: Paste / Override Solve Moves (with or without @ms)")
        bt_lay = QVBoxLayout(bt_box)
        self.bt_entry = QLineEdit()
        self.bt_entry.setFont(QFont("Consolas", 10))
        bt_lay.addWidget(self.bt_entry)
        layout.addWidget(bt_box)

        mode_row = QHBoxLayout()
        self.rb_solve = QRadioButton("Apply Scramble as Start && Play Solution")
        self.rb_scramble = QRadioButton("Play Scramble Only (from Solved)")
        self.rb_solve.setChecked(True)
        mode_row.addWidget(self.rb_solve)
        mode_row.addWidget(self.rb_scramble)
        mode_row.addStretch()
        layout.addLayout(mode_row)

        btns = QHBoxLayout()
        btns.addStretch()
        btn_load = QPushButton("Load into Playback")
        btn_load.clicked.connect(self._on_load)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_load)
        btns.addWidget(btn_cancel)
        layout.addLayout(btns)

        center_window_on_parent(self, app, 780, 500, is_color_dark(app.get_active_scheme()["bg"]))

    def _on_load(self):
        item = self.tree.currentItem()
        if item is None:
            return
        idx = item.data(0, Qt.ItemDataRole.UserRole)
        s = dict(self.solves[idx])
        override = self.bt_entry.text().strip()
        if override:
            clean, ts = parse_cstimer_bt_moves(override)
            s["solution"] = clean
            s["timestamps"] = ts
        s["load_mode"] = "solve" if self.rb_solve.isChecked() else "scramble_only"
        self.result = s
        self.accept()


class CubeViewDialog(QDialog):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.setWindowTitle("Cube View")
        self.app = app
        self._orig = {
            "projection": app.settings.get("projection", DEFAULT_PROJECTION),
            "view_angle_deg": float(app.settings.get("view_angle_deg", DEFAULT_VIEW_ELEV)),
            "view_yaw_deg": float(app.settings.get("view_yaw_deg", DEFAULT_VIEW_YAW)),
        }
        self._syncing = False
        self._accepted = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        proj_box = QGroupBox("Projection")
        proj_lay = QHBoxLayout(proj_box)
        self.rb_persp = QRadioButton("True Perspective")
        self.rb_iso = QRadioButton("Isometric View")
        if self._orig["projection"] == "iso":
            self.rb_iso.setChecked(True)
        else:
            self.rb_persp.setChecked(True)
        self.rb_persp.toggled.connect(self._push_preview)
        self.rb_iso.toggled.connect(self._push_preview)
        proj_lay.addWidget(self.rb_persp)
        proj_lay.addWidget(self.rb_iso)
        proj_lay.addStretch()
        layout.addWidget(proj_box)

        ang_box = QGroupBox("Viewing Angles (Live Preview)")
        grid = QGridLayout(ang_box)

        grid.addWidget(QLabel("Vertical Angle (0° – 360°):"), 0, 0)
        self.elev_slider = QSlider(Qt.Orientation.Horizontal)
        self.elev_slider.setRange(0, 3600)
        self.elev_slider.setValue(int(round(self._orig["view_angle_deg"] * 10)))
        self.elev_slider.valueChanged.connect(lambda v: self._on_angle_slide("elev", v / 10.0))
        grid.addWidget(self.elev_slider, 0, 1)

        self.elev_entry = QLineEdit(f"{self._orig['view_angle_deg']:g}")
        self.elev_entry.setFixedWidth(72)
        self.elev_entry.setFont(QFont("Consolas", 10))
        self.elev_entry.textEdited.connect(lambda _t: self._on_angle_key("elev"))
        self.elev_entry.editingFinished.connect(lambda: self._on_angle_commit("elev"))
        grid.addWidget(self.elev_entry, 0, 2)
        grid.addWidget(QLabel("°"), 0, 3)

        grid.addWidget(QLabel("Horizontal Angle (-180° – +180°):"), 1, 0)
        self.yaw_slider = QSlider(Qt.Orientation.Horizontal)
        self.yaw_slider.setRange(-1800, 1800)
        self.yaw_slider.setValue(int(round(self._orig["view_yaw_deg"] * 10)))
        self.yaw_slider.valueChanged.connect(lambda v: self._on_angle_slide("yaw", v / 10.0))
        grid.addWidget(self.yaw_slider, 1, 1)

        self.yaw_entry = QLineEdit(f"{self._orig['view_yaw_deg']:g}")
        self.yaw_entry.setFixedWidth(72)
        self.yaw_entry.setFont(QFont("Consolas", 10))
        self.yaw_entry.textEdited.connect(lambda _t: self._on_angle_key("yaw"))
        self.yaw_entry.editingFinished.connect(lambda: self._on_angle_commit("yaw"))
        grid.addWidget(self.yaw_entry, 1, 2)
        grid.addWidget(QLabel("°"), 1, 3)
        grid.setColumnStretch(1, 1)
        layout.addWidget(ang_box)

        self.err_lbl = QLabel("")
        self.err_lbl.setStyleSheet("color: #EF4444;")
        layout.addWidget(self.err_lbl)

        btns = QHBoxLayout()
        btn_def = QPushButton("Reset to Default")
        btn_def.clicked.connect(self._on_default)
        btn_ok = QPushButton("OK")
        btn_ok.setMinimumWidth(88)
        btn_ok.clicked.connect(self._on_ok)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_def)
        btns.addStretch()
        btns.addWidget(btn_ok)
        btns.addWidget(btn_cancel)
        layout.addLayout(btns)

        self.setFixedWidth(560)
        center_window_on_parent(self, app, 560, None, is_color_dark(app.get_active_scheme()["bg"]))

    def _current_proj(self):
        return "iso" if self.rb_iso.isChecked() else "persp"

    def _on_angle_slide(self, which, ang):
        if self._syncing:
            return
        self._syncing = True
        ang = round(float(ang), 1)
        if which == "elev":
            self.elev_entry.setText(f"{ang:g}")
        else:
            self.yaw_entry.setText(f"{ang:g}")
        self.err_lbl.setText("")
        self._syncing = False
        self._push_preview()

    def _parse_field(self, which):
        if which == "elev":
            raw = self.elev_entry.text().strip()
            if not raw:
                return None
            val = float(raw)
            if not (0.0 <= val <= 360.0):
                raise ValueError("Vertical angle must be between 0° and 360°.")
            return val
        raw = self.yaw_entry.text().strip()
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
                self.elev_slider.setValue(int(round(val * 10)))
            else:
                self.yaw_slider.setValue(int(round(val * 10)))
            self.err_lbl.setText("")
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
                self.elev_slider.setValue(int(round(val * 10)))
                self.elev_entry.setText(f"{val:g}")
            else:
                self.yaw_slider.setValue(int(round(val * 10)))
                self.yaw_entry.setText(f"{val:g}")
            self.err_lbl.setText("")
            self._syncing = False
            self._push_preview()
        except ValueError as exc:
            self.err_lbl.setText(str(exc))

    def _push_preview(self):
        self.app.preview_cube_view(
            projection=self._current_proj(),
            elev_deg=round(self.elev_slider.value() / 10.0, 2),
            yaw_deg=round(self.yaw_slider.value() / 10.0, 2),
        )

    def _on_default(self):
        self._syncing = True
        self.rb_persp.setChecked(DEFAULT_PROJECTION == "persp")
        self.rb_iso.setChecked(DEFAULT_PROJECTION == "iso")
        self.elev_slider.setValue(int(round(DEFAULT_VIEW_ELEV * 10)))
        self.elev_entry.setText(f"{DEFAULT_VIEW_ELEV:g}")
        self.yaw_slider.setValue(int(round(DEFAULT_VIEW_YAW * 10)))
        self.yaw_entry.setText(f"{DEFAULT_VIEW_YAW:g}")
        self.err_lbl.setText("")
        self._syncing = False
        self._push_preview()

    def _on_ok(self):
        try:
            elev = self._parse_field("elev")
            yaw = self._parse_field("yaw")
            if elev is None or yaw is None:
                raise ValueError("Please enter valid numbers for both angles.")
        except ValueError as exc:
            self.err_lbl.setText(str(exc))
            return
        self._accepted = True
        self.app.apply_cube_view(
            projection=self._current_proj(),
            elev_deg=round(elev, 2),
            yaw_deg=round(yaw, 2),
            save=True,
        )
        self.accept()

    def reject(self):
        if not self._accepted:
            self.app.preview_cube_view(**self._orig)
        super().reject()


class SkinsDialog(QDialog):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.setWindowTitle("Select Cube Skin (Static Images, Animated GIFs & Videos)")
        self.setAcceptDrops(True)
        self.app = app
        sm = app.skins

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        if not HAS_MULTIMEDIA:
            warn = QLabel("Note: PySide6.QtMultimedia is unavailable; video files (.mp4, .webm, .mov) are disabled.")
            warn.setStyleSheet("color: #EF4444;")
            warn.setWordWrap(True)
            layout.addWidget(warn)

        top_opts = QGroupBox("Global Skin & Gap Options")
        top_lay = QVBoxLayout(top_opts)
        top_lay.setSpacing(6)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Cube Gaps (Whole Cube):"))
        self.gap_group = QButtonGroup(self)
        self.rb_gapped = QRadioButton("With Cube Gaps")
        self.rb_seamless = QRadioButton("Span Cube Gaps (Seamless)")
        self.gap_group.addButton(self.rb_gapped)
        self.gap_group.addButton(self.rb_seamless)
        (self.rb_seamless if sm.global_gaps == "seamless" else self.rb_gapped).setChecked(True)
        self.rb_gapped.toggled.connect(self._apply_skin_opts)
        self.rb_seamless.toggled.connect(self._apply_skin_opts)
        r1.addWidget(self.rb_gapped)
        r1.addWidget(self.rb_seamless)
        r1.addStretch()
        top_lay.addLayout(r1)

        r2 = QHBoxLayout()
        r2.addWidget(QLabel("Non-square Media:"))
        self.crop_group = QButtonGroup(self)
        self.rb_crop = QRadioButton("Center-Crop to Square")
        self.rb_stretch = QRadioButton("Stretch to Fit")
        self.crop_group.addButton(self.rb_crop)
        self.crop_group.addButton(self.rb_stretch)
        (self.rb_stretch if sm.crop_mode == "stretch" else self.rb_crop).setChecked(True)
        self.rb_crop.toggled.connect(self._apply_skin_opts)
        self.rb_stretch.toggled.connect(self._apply_skin_opts)
        r2.addWidget(self.rb_crop)
        r2.addWidget(self.rb_stretch)
        r2.addStretch()
        top_lay.addLayout(r2)

        info_lbl = QLabel(
            "Supported media: Static images (.jpg, .png, .bmp), Animated (.gif, .webp), "
            "and Looping Videos (.mp4, .webm, .mov, .mkv, .avi, .m4v).\n"
            "Formats can be mixed freely across sides (e.g., White.mp4, Yellow.gif, Green.png). "
            "For Skin Folders, name files: White, Yellow, Green, Blue, Orange, Red.\n"
            "Tip: Drag-and-drop a skin folder or image/GIF/video files straight onto this dialog."
        )
        info_lbl.setWordWrap(True)
        top_lay.addWidget(info_lbl)

        r3 = QHBoxLayout()
        btn_load = QPushButton("Load Skin Folder...")
        btn_load.clicked.connect(self._load_skin_folder)
        self.save_skin_btn = QPushButton("Save Custom Cube Skin...")
        self.save_skin_btn.clicked.connect(self._save_custom_skin)
        self.pause_anim_btn = QPushButton()
        self.pause_anim_btn.clicked.connect(self._toggle_anim_pause)
        btn_clear = QPushButton("Clear All Skins")
        btn_clear.clicked.connect(self._clear_all_skins)
        r3.addWidget(btn_load)
        r3.addWidget(self.save_skin_btn)
        r3.addWidget(self.pause_anim_btn)
        r3.addWidget(btn_clear)
        r3.addStretch()
        top_lay.addLayout(r3)
        layout.addWidget(top_opts)

        table = QGroupBox("Per-Side Custom Skins (Applied to Main Cube)")
        grid = QGridLayout(table)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(6)

        self.face_file_lbls = {}
        self.face_mode_combos = {}
        self.face_gap_combos = {}

        for idx, fkey in enumerate(SKIN_FACE_ORDER):
            info = sm.faces[fkey]
            lbl = FACE_DEFS[fkey]["label"]
            grid.addWidget(QLabel(f"{lbl} ({fkey}):"), idx, 0)

            flbl = QLabel(self._format_face_label(fkey))
            flbl.setMinimumWidth(210)
            self.face_file_lbls[fkey] = flbl
            grid.addWidget(flbl, idx, 1)

            btn_pick = QPushButton("File Select...")
            btn_pick.clicked.connect(lambda _chk=False, k=fkey: self._pick_face_file(k))
            grid.addWidget(btn_pick, idx, 2)

            btn_clr = QPushButton("Clear")
            btn_clr.setFixedWidth(64)
            btn_clr.clicked.connect(lambda _chk=False, k=fkey: self._clear_face(k))
            grid.addWidget(btn_clr, idx, 3)

            mcb = QComboBox()
            mcb.addItems(["Picture Cube", "Repeat Sticker"])
            mcb.setCurrentText(info["mode"])
            mcb.currentTextChanged.connect(lambda _t, k=fkey: self._on_face_mode_gap(k))
            self.face_mode_combos[fkey] = mcb
            grid.addWidget(mcb, idx, 4)

            gcb = QComboBox()
            gcb.addItems(["inherit", "gapped", "seamless"])
            gcb.setCurrentText(info["gaps"])
            gcb.currentTextChanged.connect(lambda _t, k=fkey: self._on_face_mode_gap(k))
            self.face_gap_combos[fkey] = gcb
            grid.addWidget(gcb, idx, 5)

        grid.setColumnStretch(1, 1)
        layout.addWidget(table)

        foot = QHBoxLayout()
        foot.addStretch()
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        foot.addWidget(btn_close)
        layout.addLayout(foot)

        self._refresh_btn_states()
        center_window_on_parent(self, app, 820, None, is_color_dark(app.get_active_scheme()["bg"]))

    def _format_face_label(self, fkey):
        info = self.app.skins.faces[fkey]
        if not info["path"]:
            return "(Solid Color)"
        base = os.path.basename(info["path"])
        tag = self.app.skins.face_media_label(fkey)
        return f"{base}  [{tag}]" if tag else base

    def _refresh_btn_states(self):
        self.save_skin_btn.setEnabled(self.app.skins.has_any_skin())
        has_anim = self.app.skins.has_any_animated_skin()
        self.pause_anim_btn.setEnabled(has_anim)
        self.pause_anim_btn.setText(
            "Resume Animated Skins" if self.app.skins.user_paused else "Pause Animated Skins"
        )

    def _toggle_anim_pause(self):
        self.app.toggle_skins_paused()
        self._refresh_btn_states()

    def _save_custom_skin(self):
        self.app.save_custom_skin_prompt(parent_win=self)

    def _apply_skin_opts(self):
        new_crop = "stretch" if self.rb_stretch.isChecked() else "crop"
        need_reload = self.app.skins.crop_mode != new_crop
        self.app.skins.global_gaps = "seamless" if self.rb_seamless.isChecked() else "gapped"
        self.app.skins.crop_mode = new_crop
        if need_reload:
            self.app.skins.reload_all()
        self.app.save_skin_settings()
        self.app._render_cubes()

    def _on_face_mode_gap(self, fkey):
        self.app.skins.faces[fkey]["mode"] = self.face_mode_combos[fkey].currentText()
        self.app.skins.faces[fkey]["gaps"] = self.face_gap_combos[fkey].currentText()
        self.app.save_skin_settings()
        self.app._render_cubes()

    def _pick_face_file(self, fkey):
        all_pat = " ".join(f"*{e}" for e in SKIN_MEDIA_EXTS)
        img_pat = " ".join(f"*{e}" for e in SKIN_IMAGE_EXTS)
        vid_pat = " ".join(f"*{e}" for e in VIDEO_EXTS)
        path, _ = QFileDialog.getOpenFileName(
            self,
            f"Select Image, GIF, or Video for {FACE_DEFS[fkey]['name']}",
            "",
            f"All Skin Media ({all_pat});;Images & GIFs ({img_pat});;Videos ({vid_pat});;All Files (*.*)",
        )
        if path:
            ok, msg = self.app.skins.load_face_file(fkey, path)
            if ok:
                self.face_file_lbls[fkey].setText(self._format_face_label(fkey))
                self.app.on_skins_updated()
                self._refresh_btn_states()
            else:
                QMessageBox.critical(self, "Skin Load Error", f"Could not load media:\n{msg}")

    def _clear_face(self, fkey):
        self.app.skins.clear_face(fkey)
        self.face_file_lbls[fkey].setText("(Solid Color)")
        self.app.on_skins_updated()
        self._refresh_btn_states()

    def _load_skin_folder(self):
        self.app.load_skin_folder_prompt(parent_win=self)
        sm = self.app.skins
        (self.rb_seamless if sm.global_gaps == "seamless" else self.rb_gapped).setChecked(True)
        (self.rb_stretch if sm.crop_mode == "stretch" else self.rb_crop).setChecked(True)
        for fkey in SKIN_FACE_ORDER:
            self.face_file_lbls[fkey].setText(self._format_face_label(fkey))
            self.face_mode_combos[fkey].setCurrentText(sm.faces[fkey]["mode"])
            self.face_gap_combos[fkey].setCurrentText(sm.faces[fkey]["gaps"])
        self._refresh_btn_states()

    def _clear_all_skins(self):
        self.app.clear_all_skins()
        for fkey in SKIN_FACE_ORDER:
            self.face_file_lbls[fkey].setText("(Solid Color)")
        self._refresh_btn_states()

    def _refresh_all_rows(self):
        sm = self.app.skins
        (self.rb_seamless if sm.global_gaps == "seamless" else self.rb_gapped).setChecked(True)
        (self.rb_stretch if sm.crop_mode == "stretch" else self.rb_crop).setChecked(True)
        for fkey in SKIN_FACE_ORDER:
            self.face_file_lbls[fkey].setText(self._format_face_label(fkey))
            self.face_mode_combos[fkey].setCurrentText(sm.faces[fkey]["mode"])
            self.face_gap_combos[fkey].setCurrentText(sm.faces[fkey]["gaps"])
        self._refresh_btn_states()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    p = url.toLocalFile()
                    if os.path.isdir(p) or os.path.splitext(p)[1].lower() in SKIN_MEDIA_EXTS:
                        event.acceptProposedAction()
                        return
        event.ignore()

    def dropEvent(self, event):
        urls = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        if not urls:
            return
        changed = False
        for p in urls:
            if os.path.isdir(p):
                loaded, missing = self.app.skins.load_from_folder(p)
                changed = True
                msg = f"Loaded ({len(loaded)}): {', '.join(loaded) if loaded else 'None'}"
                if missing:
                    msg += f"\nMissing / Solid ({len(missing)}): {', '.join(missing)}"
                QMessageBox.information(self, "Skin Folder Dropped", msg)
            elif os.path.splitext(p)[1].lower() in SKIN_MEDIA_EXTS:
                stem = os.path.splitext(os.path.basename(p))[0].strip().lower()
                face_map = {
                    "white": "U", "u": "U", "yellow": "D", "d": "D",
                    "green": "F", "f": "F", "blue": "B", "b": "B",
                    "orange": "L", "l": "L", "red": "R", "r": "R",
                }
                fkey = face_map.get(stem)
                if not fkey:
                    choices = [f"{k} — {FACE_DEFS[k]['label']}" for k in SKIN_FACE_ORDER]
                    sel, ok = QInputDialog.getItem(
                        self,
                        "Choose Cube Face",
                        f"Apply '{os.path.basename(p)}' to which face?",
                        choices,
                        0,
                        False,
                    )
                    if not ok or not sel:
                        continue
                    fkey = sel[0]
                ok, err = self.app.skins.load_face_file(fkey, p)
                if ok:
                    changed = True
                else:
                    QMessageBox.critical(self, "Skin Load Error", f"Could not load media:\n{err}")
        if changed:
            self.app.on_skins_updated()
            self._refresh_all_rows()


class PreferencesDialog(QDialog):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.setWindowTitle("Preferences")
        self.app = app

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        tabs = QTabWidget()
        self.tab_files = QWidget()
        self.tab_perf = QWidget()
        tabs.addTab(self.tab_files, "Files && Storage")
        tabs.addTab(self.tab_perf, "Animation && Performance")
        layout.addWidget(tabs)

        self._build_files_tab()
        self._build_perf_tab()

        foot = QHBoxLayout()
        foot.addStretch()
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        foot.addWidget(btn_close)
        layout.addLayout(foot)

        center_window_on_parent(self, app, 660, None, is_color_dark(app.get_active_scheme()["bg"]))

    def _build_files_tab(self):
        lay = QVBoxLayout(self.tab_files)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)

        lbl_dir = QLabel("Saved Algorithms Folder:")
        lbl_dir.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        lay.addWidget(lbl_dir)

        dir_row = QHBoxLayout()
        self.dir_edit = QLineEdit(self.app.settings["alg_dir"])
        self.dir_edit.setReadOnly(True)
        btn_browse = QPushButton("Browse Folder...")
        btn_browse.clicked.connect(self._choose_alg_dir)
        dir_row.addWidget(self.dir_edit, 1)
        dir_row.addWidget(btn_browse)
        lay.addLayout(dir_row)

        lbl_fmt = QLabel("Default Algorithm Library File Format:")
        lbl_fmt.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        lay.addWidget(lbl_fmt)

        self.fmt_group = QButtonGroup(self)
        self.fmt_radios = {}
        cur_fmt = self.app.settings["alg_format"]
        for label, val in [
            ("JSON (.json) — Recommended (preserves categories & multi-line)", "json"),
            ("Plain Text (.txt) — Human-readable blocks", "txt"),
            ("CSV (.csv) — Excel / Google Sheets compatible", "csv"),
            ("Markdown (.md) — Formatted notes", "md"),
        ]:
            rb = QRadioButton(label)
            if val == cur_fmt:
                rb.setChecked(True)
            rb.clicked.connect(lambda _chk=False, v=val: self._save_file_prefs(new_fmt=v))
            self.fmt_group.addButton(rb)
            self.fmt_radios[val] = rb
            lay.addWidget(rb)

        self.file_note_lbl = QLabel(f"Active library path: {self.app.get_library_filepath()}")
        self.file_note_lbl.setWordWrap(True)
        lay.addWidget(self.file_note_lbl)
        lay.addStretch()

    def _choose_alg_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Select Saved Algorithms Folder", self.dir_edit.text())
        if d:
            old_dir = self.app.settings["alg_dir"]
            self.dir_edit.setText(d)
            if not self._save_file_prefs(new_dir=d):
                self.dir_edit.setText(old_dir)

    def _save_file_prefs(self, new_dir=None, new_fmt=None):
        prev_dir = self.app.settings["alg_dir"]
        prev_fmt = self.app.settings["alg_format"]
        target_dir = new_dir if new_dir is not None else self.dir_edit.text()
        target_fmt = new_fmt if new_fmt is not None else next(
            (v for v, rb in self.fmt_radios.items() if rb.isChecked()), prev_fmt
        )
        target_path = os.path.join(target_dir, f"rubiks_algorithms.{target_fmt}")

        if (target_dir != prev_dir or target_fmt != prev_fmt) and os.path.exists(target_path):
            ans = QMessageBox.question(
                self,
                "Existing Library Found",
                f"A library file already exists at:\n{target_path}\n\n"
                "Yes = Load existing file from that location\n"
                "No = Overwrite it with your current algorithms\n"
                "Cancel = Keep previous location/format",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
            )
            if ans == QMessageBox.StandardButton.Cancel:
                self.dir_edit.setText(prev_dir)
                self.fmt_radios[prev_fmt].setChecked(True)
                return False
            self.app.settings["alg_dir"] = target_dir
            self.app.settings["alg_format"] = target_fmt
            self.app.save_settings()
            if ans == QMessageBox.StandardButton.Yes:
                self.app._import_library_from_path(target_path, replace=True)
                self.app._rebuild_alg_menu()
                self.app._on_library_replaced()
            else:
                self.app.save_custom_library()
        else:
            self.app.settings["alg_dir"] = target_dir
            self.app.settings["alg_format"] = target_fmt
            self.app.save_settings()
            self.app.save_custom_library()

        self.file_note_lbl.setText(f"Active library path: {self.app.get_library_filepath()}")
        return True

    def _build_perf_tab(self):
        lay = QVBoxLayout(self.tab_perf)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(10)
        perf = self.app.settings

        vp_box = QGroupBox("Animation && Mouse")
        vp_lay = QVBoxLayout(vp_box)

        r_anim = QHBoxLayout()
        r_anim.addWidget(QLabel("Move Animation Mode:"))
        self.anim_group = QButtonGroup(self)
        self.anim_radios = {}
        cur_anim = perf.get("anim_mode", "smooth")
        for val, lbl in [("smooth", "Smooth (60 FPS)"), ("balanced", "Balanced (30 FPS)"), ("instant", "Instant Snap")]:
            rb = QRadioButton(lbl)
            if val == cur_anim:
                rb.setChecked(True)
            rb.clicked.connect(self._save_perf)
            self.anim_group.addButton(rb)
            self.anim_radios[val] = rb
            r_anim.addWidget(rb)
        r_anim.addStretch()
        vp_lay.addLayout(r_anim)

        r_sens = QHBoxLayout()
        r_sens.addWidget(QLabel("Mouse Drag Sensitivity:"))
        self.sens_slider = QSlider(Qt.Orientation.Horizontal)
        self.sens_slider.setRange(40, 200)
        self.sens_slider.setValue(int(round(perf.get("mouse_sens", 1.0) * 100)))
        self.sens_lbl = QLabel(f"{self.sens_slider.value() / 100.0:.2f}x")
        self.sens_lbl.setFixedWidth(48)
        self.sens_slider.valueChanged.connect(self._on_sens_changed)
        r_sens.addWidget(self.sens_slider, 1)
        r_sens.addWidget(self.sens_lbl)
        vp_lay.addLayout(r_sens)
        lay.addWidget(vp_box)

        skin_box = QGroupBox("3D Renderer && Animated Skins (GIF / Video)")
        skin_lay = QVBoxLayout(skin_box)

        r_be = QHBoxLayout()
        r_be.addWidget(QLabel("Viewport Renderer:"))
        self.be_group = QButtonGroup(self)
        self.be_radios = {}
        cur_be = perf.get("render_backend", "auto")
        for val, lbl, enabled in [
            ("auto", "Auto (Best)", True),
            ("opengl", "OpenGL (GPU)", HAS_QT_OPENGL and HAS_PYOPENGL),
            ("qpainter", "QPainter (CPU)", True),
        ]:
            rb = QRadioButton(lbl)
            rb.setEnabled(enabled)
            if val == cur_be:
                rb.setChecked(True)
            rb.clicked.connect(self._save_perf)
            self.be_group.addButton(rb)
            self.be_radios[val] = rb
            r_be.addWidget(rb)
        r_be.addStretch()
        skin_lay.addLayout(r_be)

        r_media = QHBoxLayout()
        r_media.addWidget(QLabel("Animated Skin Resolution:"))
        self.anim_res_combo = QComboBox()
        self.anim_res_combo.addItems(["256 px (Fastest)", "512 px (Recommended)", "768 px (High Detail)"])
        res_map = {256: 0, 512: 1, 768: 2}
        self.anim_res_combo.setCurrentIndex(res_map.get(perf.get("anim_skin_res", 512), 1))
        self.anim_res_combo.currentIndexChanged.connect(self._save_perf)
        r_media.addWidget(self.anim_res_combo)

        r_media.addSpacing(14)
        r_media.addWidget(QLabel("Video FPS Cap:"))
        self.anim_fps_combo = QComboBox()
        self.anim_fps_combo.addItems(["24 FPS", "30 FPS", "60 FPS"])
        fps_map = {24: 0, 30: 1, 60: 2}
        self.anim_fps_combo.setCurrentIndex(fps_map.get(perf.get("anim_skin_fps", 30), 1))
        self.anim_fps_combo.currentIndexChanged.connect(self._save_perf)
        r_media.addWidget(self.anim_fps_combo)
        r_media.addStretch()
        skin_lay.addLayout(r_media)

        self.active_be_lbl = QLabel("")
        skin_lay.addWidget(self.active_be_lbl)
        lay.addWidget(skin_box)
        lay.addStretch()
        self._refresh_backend_status()

    def _on_sens_changed(self, val):
        self.sens_lbl.setText(f"{val / 100.0:.2f}x")
        self._save_perf()

    def _refresh_backend_status(self):
        chosen = next((v for v, rb in self.be_radios.items() if rb.isChecked()), "auto")
        resolved = self.app.viewport.resolve_backend(chosen)
        pretty = {"opengl": "OpenGL GPU (Hardware)", "qpainter": "Qt QPainter (CPU)"}.get(resolved, resolved)
        self.active_be_lbl.setText(
            f"Preferred Backend: {pretty}  •  Active Viewport: {self.app.viewport.active_backend_label()}"
        )

    def _save_perf(self):
        s = self.app.settings
        s["anim_mode"] = next((v for v, rb in self.anim_radios.items() if rb.isChecked()), "smooth")
        s["mouse_sens"] = round(self.sens_slider.value() / 100.0, 2)
        s["render_backend"] = next((v for v, rb in self.be_radios.items() if rb.isChecked()), "auto")
        s["anim_skin_res"] = [256, 512, 768][self.anim_res_combo.currentIndex()]
        s["anim_skin_fps"] = [24, 30, 60][self.anim_fps_combo.currentIndex()]
        self.app.skins.set_anim_settings(s["anim_skin_res"], s["anim_skin_fps"])
        self.app.save_settings()
        self.app._render_cubes()
        self._refresh_backend_status()



class AlgorithmBrowserDialog(QDialog):
    """Searchable, tabbed Popup Algorithm Browser with ★ Favorites, Move Counts & Cuber Comparison."""

    TABS = [
        ("favorites", "★ Favorites"),
        ("custom", "Custom"),
        ("basics", "Basics"),
        ("oll", "OLL (57)"),
        ("pll", "PLL (21)"),
        ("roux", "Roux"),
        ("zz", "ZZ"),
    ]

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.selected_action = None  # ("select", kind, args_tuple) or ("add", target_cat)
        self.setWindowTitle("Select Original Algorithm (Ctrl+K)")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Top Search Row
        search_row = QHBoxLayout()
        search_row.setSpacing(6)
        search_lbl = QLabel("Search:")
        search_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        search_row.addWidget(search_lbl)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(
            "Search 629+ algorithms by name, case (e.g. T-Perm, H1, Sune), cuber, or moves..."
        )
        self.search_edit.textChanged.connect(self._refresh_tree)
        search_row.addWidget(self.search_edit, 1)

        btn_clear_search = QPushButton("Clear")
        btn_clear_search.setFixedWidth(64)
        btn_clear_search.clicked.connect(self._clear_search)
        search_row.addWidget(btn_clear_search)

        self.count_lbl = QLabel("")
        self.count_lbl.setFont(QFont("Consolas", 9))
        search_row.addWidget(self.count_lbl)
        layout.addLayout(search_row)

        # Category Tabs Row
        tab_row = QHBoxLayout()
        tab_row.setSpacing(4)
        self.active_tab = "favorites" if app.favorites else "basics"
        self.tab_buttons = {}
        for key, label in self.TABS:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setChecked(key == self.active_tab)
            btn.clicked.connect(lambda _chk=False, k=key: self._switch_tab(k))
            self.tab_buttons[key] = btn
            tab_row.addWidget(btn)
        tab_row.addStretch()
        layout.addLayout(tab_row)

        # Contextual Sub-Filter & Quick-Add Row
        self.sub_row_widget = QWidget()
        sub_row = QHBoxLayout(self.sub_row_widget)
        sub_row.setContentsMargins(0, 0, 0, 0)
        sub_row.setSpacing(6)

        self.sub_lbl1 = QLabel("Filter:")
        sub_row.addWidget(self.sub_lbl1)
        self.sub_combo1 = QComboBox()
        self.sub_combo1.setMinimumWidth(250)
        self.sub_combo1.currentTextChanged.connect(self._on_sub1_changed)
        sub_row.addWidget(self.sub_combo1)

        self.sub_lbl2 = QLabel("Group:")
        sub_row.addWidget(self.sub_lbl2)
        self.sub_combo2 = QComboBox()
        self.sub_combo2.setMinimumWidth(190)
        self.sub_combo2.currentTextChanged.connect(self._refresh_tree)
        sub_row.addWidget(self.sub_combo2)

        self.btn_add_new = QPushButton("+ Add Algorithm...")
        self.btn_add_new.clicked.connect(self._on_add_new_clicked)
        sub_row.addWidget(self.btn_add_new)

        sub_row.addStretch()
        self.search_hint_lbl = QLabel("Tip: Typing a case name compares all cuber sets side by side.")
        self.search_hint_lbl.setFont(QFont("Segoe UI", 9))
        sub_row.addWidget(self.search_hint_lbl)
        layout.addWidget(self.sub_row_widget)

        # Results Tree
        self.tree = QTreeWidget()
        self.tree.setColumnCount(5)
        self.tree.setHeaderLabels(["★", "Case / Name", "Category / Cuber Set", "Moves", "Algorithm"])
        self.tree.setAlternatingRowColors(True)
        self.tree.setRootIsDecorated(False)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree.setUniformRowHeights(True)
        hdr = self.tree.header()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        hdr.resizeSection(0, 34)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        hdr.resizeSection(1, 210)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        hdr.resizeSection(2, 185)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        hdr.resizeSection(3, 62)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.tree.itemClicked.connect(self._on_item_clicked)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.tree, 1)

        # Footer Buttons
        foot = QHBoxLayout()
        foot.setSpacing(6)
        self.btn_star = QPushButton("★ Toggle Favorite")
        self.btn_star.clicked.connect(self._toggle_selected_favorite)
        foot.addWidget(self.btn_star)
        foot.addStretch()

        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_load = QPushButton("Load Algorithm")
        btn_load.setDefault(True)
        btn_load.clicked.connect(self._accept_selected)
        foot.addWidget(btn_cancel)
        foot.addWidget(btn_load)
        layout.addLayout(foot)

        self._all_entries = self._build_catalog()
        self._update_tab_counts()
        self._populate_subfilters()
        self._refresh_tree()

        is_dark = is_color_dark(app.get_active_scheme()["bg"])
        center_window_on_parent(self, parent, 960, 640, is_dark)
        self.search_edit.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Down and self.search_edit.hasFocus():
            if self.tree.topLevelItemCount() > 0:
                self.tree.setFocus()
                if self.tree.currentItem() is None:
                    self.tree.setCurrentItem(self.tree.topLevelItem(0))
                return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.tree.currentItem() is not None:
                self._accept_selected()
                return
        super().keyPressEvent(event)

    def _build_catalog(self):
        entries = []
        puz = self.app.puzzle

        for idx, item in enumerate(self.app.custom_algs):
            fav_key = self.app.alg_favorite_key("custom", item["name"], item["alg"])
            entries.append({
                "tab": "custom", "sub1": "Custom", "sub2": "Custom",
                "name": item["name"], "category": "Custom",
                "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
                "fav_key": fav_key, "kind": "custom", "args": (idx,),
            })

        for item in BUILTIN_BASICS:
            fav_key = self.app.alg_favorite_key("locked", "Basics", item["name"])
            entries.append({
                "tab": "basics", "sub1": "Built-in Basics", "sub2": "Built-in Basics",
                "name": item["name"], "category": "Basics [built-in]",
                "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
                "fav_key": fav_key, "kind": "locked", "args": ("Basics", item["name"], item["alg"]),
            })
        for idx, item in enumerate(self.app.user_basics):
            fav_key = self.app.alg_favorite_key("user_basic", item["name"], item["alg"])
            entries.append({
                "tab": "basics", "sub1": "User Basics", "sub2": "User Basics",
                "name": item["name"], "category": "Basics (User)",
                "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
                "fav_key": fav_key, "kind": "user_basic", "args": (idx,),
            })

        for item in TWOLOOK_OLL:
            fav_key = self.app.alg_favorite_key("locked", "OLL", item["name"])
            entries.append({
                "tab": "oll", "sub1": "2-Look OLL (First 10 Cases)", "sub2": "2-Look OLL",
                "name": item["name"], "category": "OLL • 2-Look",
                "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
                "fav_key": fav_key, "kind": "locked", "args": ("OLL", item["name"], item["alg"]),
                "is_2look": True,
            })

        for grp_name, cases in OLL_GROUPS:
            for cname, calg in cases:
                fav_key = self.app.alg_favorite_key("locked", "OLL", cname)
                entries.append({
                    "tab": "oll", "sub1": grp_name, "sub2": grp_name,
                    "name": cname, "category": f"OLL • {grp_name}",
                    "alg": calg, "moves": count_alg_moves(calg, puz),
                    "fav_key": fav_key, "kind": "locked", "args": ("OLL", cname, calg),
                })

        for set_name, alg_list in PLL_SETS.items():
            cat = f"PLL ({set_name})"
            for pname, palg in alg_list:
                fav_key = self.app.alg_favorite_key("locked", cat, pname)
                entries.append({
                    "tab": "pll", "sub1": set_name, "sub2": set_name,
                    "name": pname, "category": cat,
                    "alg": palg, "moves": count_alg_moves(palg, puz),
                    "fav_key": fav_key, "kind": "locked", "args": (cat, pname, palg),
                })

        for cname, calg in ROUX_TWOLOOK_CMLL:
            fav_key = self.app.alg_favorite_key("locked", "Roux 2-Look CMLL", cname)
            entries.append({
                "tab": "roux", "sub1": "2-Look CMLL (9)", "sub2": "2-Look CMLL",
                "name": cname, "category": "Roux • 2-Look CMLL",
                "alg": calg, "moves": count_alg_moves(calg, puz),
                "fav_key": fav_key, "kind": "locked", "args": ("Roux 2-Look CMLL", cname, calg),
            })

        for cname, calg in ROUX_LSE_ESSENTIALS:
            fav_key = self.app.alg_favorite_key("locked", "Roux LSE", cname)
            entries.append({
                "tab": "roux", "sub1": "LSE Essentials (10)", "sub2": "LSE Essentials",
                "name": cname, "category": "Roux • LSE",
                "alg": calg, "moves": count_alg_moves(calg, puz),
                "fav_key": fav_key, "kind": "locked", "args": ("Roux LSE", cname, calg),
            })

        for cuber_name, shape_groups in ROUX_CMLL_SETS.items():
            cat = f"CMLL ({cuber_name})"
            for grp_name, cases in shape_groups:
                for cname, calg in cases:
                    fav_key = self.app.alg_favorite_key("locked", cat, cname)
                    entries.append({
                        "tab": "roux", "sub1": f"Full CMLL — {cuber_name}", "sub2": grp_name,
                        "name": cname, "category": f"CMLL ({cuber_name}) • {grp_name}",
                        "alg": calg, "moves": count_alg_moves(calg, puz),
                        "fav_key": fav_key, "kind": "locked", "args": (cat, cname, calg),
                        "is_full_cmll": True,
                    })

        for cname, calg in ZZ_OCLL:
            fav_key = self.app.alg_favorite_key("locked", "ZZ OCLL", cname)
            entries.append({
                "tab": "zz", "sub1": "OCLL (7) + EPLL (4)", "sub2": "OCLL (7)",
                "name": cname, "category": "ZZ • OCLL",
                "alg": calg, "moves": count_alg_moves(calg, puz),
                "fav_key": fav_key, "kind": "locked", "args": ("ZZ OCLL", cname, calg),
            })

        for cname, calg in ZZ_EPLL:
            fav_key = self.app.alg_favorite_key("locked", "ZZ EPLL", cname)
            entries.append({
                "tab": "zz", "sub1": "OCLL (7) + EPLL (4)", "sub2": "EPLL (4)",
                "name": cname, "category": "ZZ • EPLL",
                "alg": calg, "moves": count_alg_moves(calg, puz),
                "fav_key": fav_key, "kind": "locked", "args": ("ZZ EPLL", cname, calg),
            })

        for grp_name, cases in ZZ_ZBLL_STARTER:
            for cname, calg in cases:
                fav_key = self.app.alg_favorite_key("locked", "ZZ ZBLL Starter", cname)
                entries.append({
                    "tab": "zz", "sub1": "ZBLL Starter (20)", "sub2": grp_name,
                    "name": cname, "category": f"ZZ ZBLL • {grp_name}",
                    "alg": calg, "moves": count_alg_moves(calg, puz),
                    "fav_key": fav_key, "kind": "locked", "args": ("ZZ ZBLL Starter", cname, calg),
                })

        for cuber_name, shape_groups in ZZ_COLL_SETS.items():
            cat = f"COLL ({cuber_name})"
            for grp_name, cases in shape_groups:
                for cname, calg in cases:
                    fav_key = self.app.alg_favorite_key("locked", cat, cname)
                    entries.append({
                        "tab": "zz", "sub1": f"Full COLL — {cuber_name}", "sub2": grp_name,
                        "name": cname, "category": f"COLL ({cuber_name}) • {grp_name}",
                        "alg": calg, "moves": count_alg_moves(calg, puz),
                        "fav_key": fav_key, "kind": "locked", "args": (cat, cname, calg),
                        "is_full_coll": True,
                    })

        return entries

    def _update_tab_counts(self):
        fav_keys_seen = set()
        for e in self._all_entries:
            if e["fav_key"] in self.app.favorites:
                fav_keys_seen.add(e["fav_key"])
        self.tab_buttons["favorites"].setText(f"★ Favorites ({len(fav_keys_seen)})")
        self.tab_buttons["custom"].setText(f"Custom ({len(self.app.custom_algs)})")
        self.tab_buttons["basics"].setText(f"Basics ({len(BUILTIN_BASICS) + len(self.app.user_basics)})")

    def _clear_search(self):
        self.search_edit.clear()
        self.search_edit.setFocus()

    def _switch_tab(self, key):
        self.active_tab = key
        for k, btn in self.tab_buttons.items():
            btn.setChecked(k == key)
        if self.search_edit.text().strip():
            self.search_edit.blockSignals(True)
            self.search_edit.clear()
            self.search_edit.blockSignals(False)
        self._populate_subfilters()
        self._refresh_tree()

    def _populate_subfilters(self):
        tab = self.active_tab
        self.sub_combo1.blockSignals(True)
        self.sub_combo2.blockSignals(True)
        self.sub_combo1.clear()
        self.sub_combo2.clear()

        self.btn_add_new.setVisible(tab in ("custom", "basics"))
        if tab == "custom":
            self.btn_add_new.setText("+ Add Custom Algorithm...")
        elif tab == "basics":
            self.btn_add_new.setText("+ Add Basic Algorithm...")

        if tab == "oll":
            self.sub_lbl1.setText("OLL Group:")
            self.sub_lbl1.setVisible(True)
            self.sub_combo1.setVisible(True)
            self.sub_combo1.addItem("All 57 OLL")
            self.sub_combo1.addItem("2-Look OLL (First 10 Cases)")
            for grp_name, _ in OLL_GROUPS:
                self.sub_combo1.addItem(grp_name)
            self.sub_lbl2.setVisible(False)
            self.sub_combo2.setVisible(False)
        elif tab == "pll":
            self.sub_lbl1.setText("PLL Set:")
            self.sub_lbl1.setVisible(True)
            self.sub_combo1.setVisible(True)
            self.sub_combo1.addItem("All 5 Sets (Compare)")
            for sname in PLL_SETS.keys():
                self.sub_combo1.addItem(sname)
            self.sub_lbl2.setVisible(False)
            self.sub_combo2.setVisible(False)
        elif tab == "roux":
            self.sub_lbl1.setText("Roux Subset:")
            self.sub_lbl1.setVisible(True)
            self.sub_combo1.setVisible(True)
            self.sub_combo1.addItem("2-Look CMLL (9)")
            self.sub_combo1.addItem("LSE Essentials (10)")
            self.sub_combo1.addItem("Full CMLL — All 5 Cubers (Compare)")
            for cname in ROUX_CMLL_SETS.keys():
                self.sub_combo1.addItem(f"Full CMLL — {cname}")
            self._populate_roux_groups()
        elif tab == "zz":
            self.sub_lbl1.setText("ZZ Subset:")
            self.sub_lbl1.setVisible(True)
            self.sub_combo1.setVisible(True)
            self.sub_combo1.addItem("OCLL (7) + EPLL (4)")
            self.sub_combo1.addItem("ZBLL Starter (20)")
            self.sub_combo1.addItem("Full COLL — All 5 Cubers (Compare)")
            for cname in ZZ_COLL_SETS.keys():
                self.sub_combo1.addItem(f"Full COLL — {cname}")
            self._populate_zz_groups()
        else:
            self.sub_lbl1.setVisible(False)
            self.sub_combo1.setVisible(False)
            self.sub_lbl2.setVisible(False)
            self.sub_combo2.setVisible(False)

        self.sub_combo1.blockSignals(False)
        self.sub_combo2.blockSignals(False)

    def _populate_roux_groups(self):
        sel = self.sub_combo1.currentText()
        show_grp = sel.startswith("Full CMLL")
        self.sub_lbl2.setVisible(show_grp)
        self.sub_combo2.setVisible(show_grp)
        self.sub_combo2.clear()
        if show_grp:
            self.sub_combo2.addItem("All Shapes")
            first_cuber = next(iter(ROUX_CMLL_SETS.values()))
            for grp_name, _ in first_cuber:
                self.sub_combo2.addItem(grp_name)

    def _populate_zz_groups(self):
        sel = self.sub_combo1.currentText()
        show_grp = sel.startswith("Full COLL") or sel == "ZBLL Starter (20)"
        self.sub_lbl2.setVisible(show_grp)
        self.sub_combo2.setVisible(show_grp)
        self.sub_combo2.clear()
        if sel.startswith("Full COLL"):
            self.sub_combo2.addItem("All Sets")
            first_cuber = next(iter(ZZ_COLL_SETS.values()))
            for grp_name, _ in first_cuber:
                self.sub_combo2.addItem(grp_name)
        elif sel == "ZBLL Starter (20)":
            self.sub_combo2.addItem("All Sets")
            for grp_name, _ in ZZ_ZBLL_STARTER:
                self.sub_combo2.addItem(grp_name)

    def _on_sub1_changed(self, _text):
        self.sub_combo2.blockSignals(True)
        if self.active_tab == "roux":
            self._populate_roux_groups()
        elif self.active_tab == "zz":
            self._populate_zz_groups()
        self.sub_combo2.blockSignals(False)
        self._refresh_tree()

    def _filtered_entries(self):
        q = self.search_edit.text().strip().lower()
        if q:
            tokens = q.split()
            seen = set()
            results = []
            for e in self._all_entries:
                if e.get("is_2look"):
                    continue
                hay = f"{e['name']} {e['category']} {e['alg']}".lower()
                if all(tok in hay for tok in tokens):
                    sig = (e["kind"], e["args"])
                    if sig not in seen:
                        seen.add(sig)
                        results.append(e)
            results.sort(key=lambda e: (0 if e["fav_key"] in self.app.favorites else 1, e["name"].lower(), e["category"].lower()))
            return results

        tab = self.active_tab
        if tab == "favorites":
            seen = set()
            out = []
            for e in self._all_entries:
                if e.get("is_2look"):
                    continue
                if e["fav_key"] in self.app.favorites and e["fav_key"] not in seen:
                    seen.add(e["fav_key"])
                    out.append(e)
            return out

        if tab in ("custom", "basics"):
            return [e for e in self._all_entries if e["tab"] == tab]

        sub1 = self.sub_combo1.currentText()
        sub2 = self.sub_combo2.currentText()

        if tab == "oll":
            if sub1 == "All 57 OLL":
                return [e for e in self._all_entries if e["tab"] == "oll" and not e.get("is_2look")]
            return [e for e in self._all_entries if e["tab"] == "oll" and e["sub1"] == sub1]

        if tab == "pll":
            if sub1 == "All 5 Sets (Compare)":
                out = [e for e in self._all_entries if e["tab"] == "pll"]
                out.sort(key=lambda e: (e["name"].lower(), e["sub1"].lower()))
                return out
            return [e for e in self._all_entries if e["tab"] == "pll" and e["sub1"] == sub1]

        if tab == "roux":
            if sub1 == "Full CMLL — All 5 Cubers (Compare)":
                out = [e for e in self._all_entries if e.get("is_full_cmll")]
                if sub2 and sub2 != "All Shapes":
                    out = [e for e in out if e["sub2"] == sub2]
                out.sort(key=lambda e: (e["sub2"].lower(), e["name"].lower(), e["category"].lower()))
                return out
            out = [e for e in self._all_entries if e["tab"] == "roux" and e["sub1"] == sub1]
            if sub1.startswith("Full CMLL") and sub2 and sub2 != "All Shapes":
                out = [e for e in out if e["sub2"] == sub2]
            return out

        if tab == "zz":
            if sub1 == "Full COLL — All 5 Cubers (Compare)":
                out = [e for e in self._all_entries if e.get("is_full_coll")]
                if sub2 and sub2 != "All Sets":
                    out = [e for e in out if e["sub2"] == sub2]
                out.sort(key=lambda e: (e["sub2"].lower(), e["name"].lower(), e["category"].lower()))
                return out
            out = [e for e in self._all_entries if e["tab"] == "zz" and e["sub1"] == sub1]
            if (sub1.startswith("Full COLL") or sub1 == "ZBLL Starter (20)") and sub2 and sub2 != "All Sets":
                out = [e for e in out if e["sub2"] == sub2]
            return out

        return []

    def _refresh_tree(self):
        q = self.search_edit.text().strip()
        self.sub_row_widget.setVisible(not bool(q))
        rows = self._filtered_entries()
        self.tree.clear()
        mono_fnt = QFont("Consolas", 10)
        for e in rows:
            is_fav = e["fav_key"] in self.app.favorites
            alg_preview = "  /  ".join(ln.strip() for ln in e["alg"].splitlines() if ln.strip())
            item = QTreeWidgetItem([
                "★" if is_fav else "☆",
                e["name"],
                e["category"],
                str(e["moves"]),
                alg_preview,
            ])
            item.setTextAlignment(0, Qt.AlignmentFlag.AlignCenter)
            item.setTextAlignment(3, Qt.AlignmentFlag.AlignCenter)
            item.setFont(4, mono_fnt)
            item.setData(0, Qt.ItemDataRole.UserRole, e)
            self.tree.addTopLevelItem(item)
        if self.tree.topLevelItemCount() > 0:
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
        scope = "search matches" if q else "algorithms"
        self.count_lbl.setText(f"{len(rows)} {scope}")

    def _on_item_clicked(self, item, col):
        if col == 0 and item is not None:
            e = item.data(0, Qt.ItemDataRole.UserRole)
            if e:
                now_fav = self.app.toggle_favorite_key(e["fav_key"])
                item.setText(0, "★" if now_fav else "☆")
                self._update_tab_counts()
                if self.active_tab == "favorites" and not self.search_edit.text().strip() and not now_fav:
                    self._refresh_tree()

    def _toggle_selected_favorite(self):
        item = self.tree.currentItem()
        if item is None:
            return
        self._on_item_clicked(item, 0)

    def _on_item_double_clicked(self, item, col):
        if col == 0:
            return
        self._accept_selected()

    def _on_add_new_clicked(self):
        target = "Basics" if self.active_tab == "basics" else "Custom"
        self.selected_action = ("add", target)
        self.accept()

    def _accept_selected(self):
        item = self.tree.currentItem()
        if item is None:
            return
        e = item.data(0, Qt.ItemDataRole.UserRole)
        if not e:
            return
        self.selected_action = ("select", e["kind"], e["args"])
        self.accept()


class HelpDialog(QDialog):
    def __init__(self, parent, initial_tab=0, app=None):
        super().__init__(parent)
        self.setWindowTitle("Documentation & Help")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        nb = QTabWidget()
        tabs = [
            ("Controls & Cube View", HELP_CONTROLS),
            ("Move Notation (2x2–7x7)", HELP_NOTATION),
            ("Translation, Library & csTimer", HELP_OUTPUTS),
            ("UI Themes & Cube Skin", HELP_SKINS),
        ]
        for title, body in tabs:
            txt = QTextEdit()
            txt.setReadOnly(True)
            txt.setFont(QFont("Segoe UI", 10))
            txt.setPlainText(body.strip())
            nb.addTab(txt, title)

        nb.setCurrentIndex(max(0, min(initial_tab, len(tabs) - 1)))
        layout.addWidget(nb, 1)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        foot = QHBoxLayout()
        foot.addStretch()
        foot.addWidget(btn_close)
        foot.addStretch()
        layout.addLayout(foot)

        is_dark = is_color_dark(app.get_active_scheme()["bg"]) if app else True
        center_window_on_parent(self, parent, 720, 520, is_dark)


class AboutDialog(QDialog):
    def __init__(self, parent, theme_dict):
        super().__init__(parent)
        self.setWindowTitle(f"About — Version {APP_VERSION}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(8)

        title = QLabel(APP_NAME)
        title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        title.setWordWrap(True)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        ver = QLabel(f"Version {APP_VERSION} (PySide6 + OpenGL GPU)")
        ver.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ver.setStyleSheet(f"color: {theme_dict['accent']};")
        layout.addWidget(ver)

        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep1)

        p_lbl = QLabel("Prompted by: GeeBee_29")
        p_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_lbl = QLabel("Coded by: Gemini 4 Neon / Claude")
        c_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(p_lbl)
        layout.addWidget(c_lbl)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep2)

        credits_lbl = QLabel(
            "• Basics: Standard Speedcubing, CFOP & Petrus Fundamentals\n"
            "• OLL (2-Look & Full 57): Speedsolving.com Wiki & Community\n"
            "• PLL (21 Cases — 5 Sets): AI Searched, J Perm, CubeHead, CubeSkills, Yiheng Wang\n"
            "• Roux (2-Look, LSE & Full 42 CMLL — 5 Sets): Kian Mansour, Sean Patrick Villanueva,\n"
            "  Alexander Lau, CriticalCubing, Gilles Roux\n"
            "• ZZ (OCLL, EPLL & Full 40 COLL — 5 Sets): Phil Yu (asmallkitten), Zbigniew Zborowski,\n"
            "  Conrad Rider, Tao Yu, J Perm / CubeSkills\n"
            "• ZBLL Starter Subset: Jabari Nuruddin, Tao Yu & Justin Taylor, SpeedCubeDB\n"
            "• Solve Playback Format: csTimer (Shuang Chen)"
        )
        credits_lbl.setWordWrap(True)
        credits_lbl.setFont(QFont("Segoe UI", 9))
        layout.addWidget(credits_lbl)

        mm_status = "Installed" if HAS_MULTIMEDIA else "Not Installed"
        env_lbl = QLabel(
            f"Python {platform.python_version()}  •  PySide6 {PYSIDE6_VERSION}\n"
            f"PyOpenGL: {PYOPENGL_VERSION}  •  Qt Multimedia: {mm_status}  •  NumPy: {NUMPY_VERSION}"
        )
        env_lbl.setFont(QFont("Consolas", 9))
        env_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(env_lbl)

        foot = QHBoxLayout()
        foot.addStretch()
        btn_ok = QPushButton("OK")
        btn_ok.setMinimumWidth(96)
        btn_ok.clicked.connect(self.accept)
        foot.addWidget(btn_ok)
        foot.addStretch()
        layout.addLayout(foot)

        self.setFixedWidth(560)
        center_window_on_parent(self, parent, 560, None, is_color_dark(theme_dict["bg"]))


# ==============================================================================
# SECTION 7: main (PySide6 Main Application Window & Event Coordinator)
# ==============================================================================

class RubiksCubeApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} (v{APP_VERSION})")
        self.resize(1440, 880)
        self.setMinimumSize(1120, 700)
        self.setAcceptDrops(True)

        self.settings = load_settings_file()
        self.favorites = set(self.settings.get("favorites", []))
        self._cube_undo_stack = []
        self._cube_redo_stack = []
        self._last_setup_was_inverse = False
        self._saved_splitter_sizes = list(self.settings.get("splitter_sizes", []))

        self.skins = SkinManager(self)
        self.skins.set_anim_settings(
            self.settings.get("anim_skin_res", 512),
            self.settings.get("anim_skin_fps", 30),
        )
        self.skins.set_user_paused(self.settings.get("skins_paused", False))
        self._restore_skin_settings()
        self.skins.frame_updated.connect(self._on_skin_frame_updated)

        self.custom_algs = []
        self.user_basics = []
        self._load_custom_library()

        self.active_alg_ref = ("locked", "Basics", "Sexy Move", "R U R' U'")
        self._updating_alg_widget = False
        self._updating_combos = False

        self.puzzle = self.settings.get("puzzle", "3x3x3")
        if self.puzzle not in PUZZLES:
            self.puzzle = "3x3x3"
        self.orig_front = self.settings.get("orig_front", "F")
        self.orig_top = self.settings.get("orig_top", "U")
        self.show_labels = True
        self.show_letters = True
        self.show_ref_cube = bool(self.settings.get("show_ref_cube", True))
        self.controls_on_left = bool(self.settings.get("controls_on_left", False))
        self.show_playback = True

        self.alg_font_size = int(self.settings.get("alg_font_size", DEFAULT_ALG_FONT))
        self.projection = self.settings.get("projection", DEFAULT_PROJECTION)
        self.view_elev_deg = float(self.settings.get("view_angle_deg", DEFAULT_VIEW_ELEV))
        self.view_yaw_deg = float(self.settings.get("view_yaw_deg", DEFAULT_VIEW_YAW))

        self.view_base_mat = build_view_base_matrix(self.view_elev_deg, self.view_yaw_deg)
        self.view_front_dir = mat_vec(self.view_base_mat, (0.0, 0.0, 1.0))
        self.view_top_dir = mat_vec(self.view_base_mat, (0.0, 1.0, 0.0))

        self.theme_name = self.settings.get("theme", DEFAULT_THEME)
        if self.theme_name not in BUILTIN_SCHEMES:
            self.theme_name = DEFAULT_THEME

        self.output_visible = {
            k: bool(self.settings["output_visible"].get(k, True))
            for k, _ in OUTPUT_META
        }
        self.output_collapsed = {k: False for k, _ in OUTPUT_META}

        self.nxn_cube = NxNCubeState(int(self.puzzle[0]))
        self.ref_cube = NxNCubeState(int(self.puzzle[0]))

        self.play_source_label = PLAY_SOURCES[0][0]
        self.play_speed = 1.0
        self.play_tokens = []
        self.play_frame = ("F", "U")
        self.play_step = 0
        self.play_timestamps = []
        self.real_pace = False
        self.loop_playback = bool(self.settings.get("loop_playback", False))
        self.is_playing = False
        self.play_dir = 1
        self.anim_state = None

        self.cube_orient_mat = flat_matrix_for("F", "U")
        self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
        self.cube_anim_state = None
        self._last_trans_face = ("F", "U")

        self.drag_start = (0.0, 0.0)
        self.last_mouse = (0.0, 0.0)
        self.drag_axis = None
        self.drag_side = "left"
        self.drag_angle = 0.0
        self.is_dragging = False

        self.output_cards = {}
        self.output_headers = {}
        self.output_widgets = {}
        self.group_frames = {}
        self.group_headings = {}

        # Timers
        self._render_timer = QTimer(self)
        self._render_timer.setSingleShot(True)
        self._render_timer.timeout.connect(self._render_cubes)

        self.anim_timer = QTimer(self)
        self.anim_timer.setSingleShot(True)
        self.anim_timer.timeout.connect(self._tick_animation)

        self.instant_autoplay_timer = QTimer(self)
        self.instant_autoplay_timer.setSingleShot(True)
        self.instant_autoplay_timer.timeout.connect(self._advance_autoplay)

        self.snap_timer = QTimer(self)
        self.snap_timer.setSingleShot(True)
        self.snap_timer.timeout.connect(self._tick_snap_release)

        self._loop_timer = QTimer(self)
        self._loop_timer.setSingleShot(True)
        self._loop_timer.timeout.connect(self._restart_loop_playback)

        self._build_menu_bar()
        self._build_ui()
        self._bind_shortcuts()

        self._restore_last_session_alg()
        self._sync_orig_position_combos()
        self._update_outputs()
        self.apply_active_theme()

        QTimer.singleShot(60, self._restore_or_default_splitter_sizes)
        QTimer.singleShot(100, self._render_cubes)

    # --------------------------------------------------------------------------
    # Window Lifecycle Events
    # --------------------------------------------------------------------------

    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange:
            is_min = bool(self.windowState() & Qt.WindowState.WindowMinimized)
            self.skins.set_window_paused(is_min)
        super().changeEvent(event)

    def closeEvent(self, event):
        self._render_timer.stop()
        self.anim_timer.stop()
        self.instant_autoplay_timer.stop()
        self.snap_timer.stop()
        self._loop_timer.stop()
        self.save_settings()
        self.skins.shutdown()
        self.viewport.cleanup_gl()
        super().closeEvent(event)

    # --- Drag-and-Drop Support (Playback Files & Skins) ---
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    p = url.toLocalFile()
                    ext = os.path.splitext(p)[1].lower()
                    if os.path.isdir(p) or ext in (".json", ".txt", ".csv", ".md") or ext in SKIN_MEDIA_EXTS:
                        event.acceptProposedAction()
                        return
        event.ignore()

    def dropEvent(self, event):
        urls = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        if not urls:
            return
        for p in urls:
            ext = os.path.splitext(p)[1].lower()
            if os.path.isdir(p):
                loaded, missing = self.skins.load_from_folder(p)
                self.on_skins_updated()
                msg = f"Loaded ({len(loaded)}): {', '.join(loaded) if loaded else 'None'}"
                if missing:
                    msg += f"\nMissing / Solid ({len(missing)}): {', '.join(missing)}"
                QMessageBox.information(self, "Skin Folder Dropped", msg)
            elif ext in (".json", ".txt", ".csv", ".md"):
                self._load_playback_file_from_path(p)
            elif ext in SKIN_MEDIA_EXTS:
                stem = os.path.splitext(os.path.basename(p))[0].strip().lower()
                face_map = {
                    "white": "U", "u": "U", "yellow": "D", "d": "D",
                    "green": "F", "f": "F", "blue": "B", "b": "B",
                    "orange": "L", "l": "L", "red": "R", "r": "R",
                }
                fkey = face_map.get(stem)
                if not fkey:
                    choices = [f"{k} — {FACE_DEFS[k]['label']}" for k in SKIN_FACE_ORDER]
                    sel, ok = QInputDialog.getItem(
                        self,
                        "Choose Cube Face",
                        f"Apply '{os.path.basename(p)}' to which face?",
                        choices,
                        0,
                        False,
                    )
                    if not ok or not sel:
                        continue
                    fkey = sel[0]
                ok, err = self.skins.load_face_file(fkey, p)
                if ok:
                    self.on_skins_updated()
                    self._set_status_text(f"Applied '{os.path.basename(p)}' to {FACE_DEFS[fkey]['name']}.")
                else:
                    QMessageBox.critical(self, "Skin Load Error", f"Could not load media:\n{err}")

    # --------------------------------------------------------------------------
    # Settings, Themes & Persistence
    # --------------------------------------------------------------------------

    def save_settings(self):
        self.settings["settings_version"] = APP_VERSION
        self.settings["puzzle"] = self.puzzle
        self.settings["controls_on_left"] = self.controls_on_left
        self.settings["show_ref_cube"] = self.show_ref_cube
        self.settings["alg_font_size"] = self.alg_font_size
        self.settings["theme"] = self.theme_name
        self.settings["skins_paused"] = self.skins.user_paused
        self.settings["output_visible"] = dict(self.output_visible)
        self.settings["favorites"] = sorted(self.favorites)
        self.settings["orig_front"] = self.orig_front
        self.settings["orig_top"] = self.orig_top
        self.settings["loop_playback"] = self.loop_playback
        if hasattr(self, "main_splitter"):
            sz = self.main_splitter.sizes()
            if len(sz) == 2 and sz[0] > 100 and sz[1] > 100:
                self.settings["splitter_sizes"] = sz
        ref = getattr(self, "active_alg_ref", None)
        if ref and ref[0] in ("custom", "user_basic", "locked"):
            self.settings["last_alg_ref"] = list(ref)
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
                if p and os.path.exists(p):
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
            QMessageBox.critical(self, "Import Error", f"Could not read file:\n{err}")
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
            QMessageBox.critical(self, "Save Error", f"Could not save algorithms to {path}:\n{err}")

    # --- UI Themes (QSS) & Dynamic Algorithm Fonts ---
    def get_active_scheme(self):
        return BUILTIN_SCHEMES.get(self.theme_name, BUILTIN_SCHEMES[DEFAULT_THEME])

    def _set_theme(self, name):
        self.theme_name = name
        self.settings["theme"] = name
        if name in self.theme_actions:
            self.theme_actions[name].setChecked(True)
        self.save_settings()
        self.apply_active_theme()

    def reset_default_theme(self):
        self._set_theme(DEFAULT_THEME)

    def _change_alg_font_size(self, delta):
        new_sz = max(MIN_ALG_FONT, min(MAX_ALG_FONT, self.alg_font_size + delta))
        if new_sz == self.alg_font_size:
            return
        self.alg_font_size = new_sz
        self.alg_font_lbl.setText(f"{new_sz}pt")
        self._apply_fixed_fonts()
        self.save_settings()

    def _apply_fixed_fonts(self):
        mono_input_fnt = QFont("Consolas", max(10, min(14, self.alg_font_size - 1)))
        mono_out_fnt = QFont("Consolas", self.alg_font_size)
        mono_feat_fnt = QFont("Consolas", self.alg_font_size, QFont.Weight.Bold)
        mono_lg_fnt = QFont("Consolas", 11, QFont.Weight.Bold)

        if hasattr(self, "alg_text_widget"):
            self.alg_text_widget.setFont(mono_input_fnt)
            self._auto_size_text_widget(self.alg_text_widget, self._get_alg_input_text(), min_h=5, max_h=10)
        if hasattr(self, "token_text"):
            self.token_text.setFont(mono_lg_fnt)
        for key, tw in self.output_widgets.items():
            tw.setFont(mono_feat_fnt if key == "reoriented" else mono_out_fnt)
            self._auto_size_text_widget(tw, tw.toPlainText(), min_h=2, max_h=7)

    def apply_active_theme(self):
        sc = self.get_active_scheme()
        bg = sc["bg"]
        panel = sc["panel"]
        fg = sc["fg"]
        in_bg = sc["input_bg"]
        in_fg = sc["input_fg"]
        border = sc["border"]
        accent = sc["accent"]
        accent_fg = contrast_fg(accent)
        dark_bg = is_color_dark(bg)
        warn_fg = "#F87171" if is_color_dark(panel) else "#DC2626"

        qss = f"""
        QMainWindow, QDialog {{
            background-color: {bg};
            color: {fg};
            font-family: "Segoe UI", sans-serif;
            font-size: 10pt;
        }}
        QWidget {{
            color: {fg};
            font-family: "Segoe UI", sans-serif;
            font-size: 10pt;
        }}
        QMenuBar {{
            background-color: {panel};
            color: {fg};
            border-bottom: 1px solid {border};
            padding: 0px;
            font-size: 9pt;
        }}
        QMenuBar::item {{
            padding: 3px 9px;
            margin: 0px;
            background: transparent;
        }}
        QMenuBar::item:selected {{
            background-color: {accent};
            color: {accent_fg};
        }}
        QMenu {{
            background-color: {panel};
            color: {fg};
            border: 1px solid {border};
            padding: 3px 0px;
            font-size: 9pt;
        }}
        QMenu::item {{
            padding: 4px 28px 4px 14px;
        }}
        QMenu::item:selected {{
            background-color: {accent};
            color: {accent_fg};
        }}
        QMenu::item:disabled {{
            color: {border};
        }}
        QMenu::separator {{
            height: 1px;
            background: {border};
            margin: 4px 8px;
        }}
        QGroupBox {{
            background-color: {panel};
            border: 1px solid {border};
            border-radius: 4px;
            margin-top: 10px;
            padding: 8px 6px 6px 6px;
            font-weight: bold;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 8px;
            padding: 0 4px;
            color: {accent};
            background-color: {panel};
        }}
        QPushButton {{
            background-color: {panel};
            color: {fg};
            border: 1px solid {border};
            border-radius: 3px;
            padding: 4px 10px;
        }}
        QPushButton:hover {{
            background-color: {accent};
            color: {accent_fg};
            border-color: {accent};
        }}
        QPushButton:pressed {{
            background-color: {accent};
            color: {accent_fg};
        }}
        QPushButton:checked {{
            background-color: {accent};
            color: {accent_fg};
            border-color: {accent};
            font-weight: bold;
        }}
        QPushButton:disabled {{
            color: {border};
        }}
        QPushButton#compactBtn {{
            padding: 2px 6px;
            font-size: 9pt;
        }}
        QPushButton#algMenuBtn {{
            background-color: {in_bg};
            color: {in_fg};
            text-align: left;
            padding: 5px 8px;
        }}
        QPushButton#algMenuBtn:hover {{
            background-color: {panel};
            color: {fg};
            border-color: {accent};
        }}
        QLineEdit, QPlainTextEdit, QTextEdit {{
            background-color: {in_bg};
            color: {in_fg};
            border: 1px solid {border};
            border-radius: 3px;
            selection-background-color: {accent};
            selection-color: {accent_fg};
        }}
        QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus {{
            border: 1px solid {accent};
        }}
        QComboBox {{
            background-color: {in_bg};
            color: {in_fg};
            border: 1px solid {border};
            border-radius: 3px;
            padding: 3px 6px;
        }}
        QComboBox QAbstractItemView {{
            background-color: {in_bg};
            color: {in_fg};
            selection-background-color: {accent};
            selection-color: {accent_fg};
            border: 1px solid {border};
        }}
        QCheckBox, QRadioButton {{
            background-color: transparent;
            color: {fg};
            spacing: 7px;
        }}
        QRadioButton::indicator {{
            width: 13px;
            height: 13px;
            border-radius: 8px;
            border: 2px solid {border};
            background-color: {in_bg};
        }}
        QRadioButton::indicator:hover {{
            border: 2px solid {accent};
        }}
        QRadioButton::indicator:checked {{
            width: 9px;
            height: 9px;
            border-radius: 8px;
            border: 4px solid {accent};
            background-color: {accent_fg};
        }}
        QRadioButton::indicator:disabled {{
            border: 2px solid {border};
            background-color: {panel};
        }}
        QCheckBox::indicator {{
            width: 13px;
            height: 13px;
            border-radius: 3px;
            border: 2px solid {border};
            background-color: {in_bg};
        }}
        QCheckBox::indicator:hover {{
            border: 2px solid {accent};
        }}
        QCheckBox::indicator:checked {{
            width: 9px;
            height: 9px;
            border-radius: 3px;
            border: 4px solid {accent};
            background-color: {accent_fg};
        }}
        QScrollArea {{
            background-color: {bg};
            border: none;
        }}
        QScrollArea > QWidget > QWidget {{
            background-color: {bg};
        }}
        QScrollBar:vertical {{
            background: {bg};
            width: 11px;
            margin: 0px;
        }}
        QScrollBar::handle:vertical {{
            background: {border};
            min-height: 24px;
            border-radius: 4px;
            margin: 2px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {accent};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}
        QSplitter::handle {{
            background-color: {border};
            width: 5px;
        }}
        QSplitter::handle:hover {{
            background-color: {accent};
        }}
        QTabWidget::pane {{
            border: 1px solid {border};
            background-color: {bg};
        }}
        QTabBar::tab {{
            background-color: {panel};
            color: {fg};
            border: 1px solid {border};
            padding: 5px 12px;
            margin-right: 2px;
        }}
        QTabBar::tab:selected {{
            background-color: {accent};
            color: {accent_fg};
            border-color: {accent};
        }}
        QTreeWidget {{
            background-color: {in_bg};
            alternate-background-color: {panel};
            color: {in_fg};
            border: 1px solid {border};
        }}
        QHeaderView::section {{
            background-color: {panel};
            color: {fg};
            border: 1px solid {border};
            padding: 4px;
        }}
        QSlider::groove:horizontal {{
            background: {bg};
            height: 6px;
            border: 1px solid {border};
            border-radius: 3px;
        }}
        QSlider::handle:horizontal {{
            background: {accent};
            width: 14px;
            margin: -5px 0;
            border-radius: 7px;
        }}
        QFrame#viewportFrame {{
            border: 1px solid {border};
            background-color: {panel};
        }}
        QFrame#transShell {{
            border: 1px solid {border};
            background-color: {bg};
        }}
        QFrame#outputCard {{
            background-color: {panel};
            border: 1px solid {border};
            border-radius: 4px;
        }}
        QFrame#outputCardFeatured {{
            background-color: {panel};
            border: 2px solid {accent};
            border-radius: 4px;
        }}
        QLabel#transHeading {{
            color: {accent};
            font-size: 11pt;
            font-weight: bold;
        }}
        QLabel#groupHeading {{
            color: {fg};
            font-size: 10pt;
            font-weight: bold;
        }}
        QLabel#cardHeader {{
            color: {fg};
            font-size: 9pt;
            font-weight: bold;
            background-color: transparent;
        }}
        QLabel#cardHeaderFeatured {{
            color: {accent};
            font-size: 9pt;
            font-weight: bold;
            background-color: transparent;
        }}
        QLabel#warnLabel {{
            color: {warn_fg};
            background-color: transparent;
        }}
        QLabel#panelLabel {{
            background-color: transparent;
        }}
        """

        app_inst = QApplication.instance()
        if app_inst is not None:
            app_inst.setStyleSheet(qss)

        set_windows_titlebar_dark(self, dark_bg)
        self._apply_fixed_fonts()
        self._update_token_display()
        self._schedule_render()

    # --------------------------------------------------------------------------
    # Menu Bar (File, Puzzle, View, UI Themes, Cube Skin, Help)
    # --------------------------------------------------------------------------

    def _build_menu_bar(self):
        mb = self.menuBar()

        # FILE
        file_menu = mb.addMenu("File")
        file_menu.addAction("Preferences...", self._open_preferences)
        file_menu.addSeparator()
        file_menu.addAction("Load Playback File (csTimer / Alg)...", self._load_playback_file)
        file_menu.addAction("Save Cube Snapshot (PNG)...", self._save_cube_snapshot)
        file_menu.addSeparator()
        file_menu.addAction("Import Algorithms...", self._import_algs_dialog)
        file_menu.addAction("Export Algorithms...", self._export_algs_dialog)
        file_menu.addAction("Set Algorithms to Default", self._reset_custom_library)
        file_menu.addSeparator()
        file_menu.addAction("Exit", self.close)

        # PUZZLE
        puzzle_menu = mb.addMenu("Puzzle")
        self.puzzle_action_group = QActionGroup(self)
        self.puzzle_action_group.setExclusive(True)
        self.puzzle_actions = {}
        for p in PUZZLES:
            act = QAction(p, self, checkable=True)
            act.setChecked(p == self.puzzle)
            act.triggered.connect(lambda _chk=False, pz=p: self._set_puzzle(pz))
            self.puzzle_action_group.addAction(act)
            puzzle_menu.addAction(act)
            self.puzzle_actions[p] = act
        puzzle_menu.addSeparator()
        puzzle_menu.addAction("Generate Random Scramble", self._generate_random_scramble)
        puzzle_menu.addAction("Apply Inverse Setup (Play Solves Cube)", self._apply_inverse_setup)
        puzzle_menu.addAction("Reset Cube to Solved (R)", self._reset_cube_playback)

        # VIEW
        view_menu = mb.addMenu("View")
        outputs_sub = view_menu.addMenu("Show Outputs")
        self.output_vis_actions = {}
        for key, label in OUTPUT_META:
            act = QAction(label, self, checkable=True)
            act.setChecked(self.output_visible[key])
            act.toggled.connect(lambda checked, k=key: self._on_toggle_output_vis(k, checked))
            outputs_sub.addAction(act)
            self.output_vis_actions[key] = act
        outputs_sub.addSeparator()
        outputs_sub.addAction("Show All Outputs", self._show_all_outputs)

        view_menu.addAction("Cube View...", self._open_cube_view_dialog)

        self.act_show_ref = QAction("Show Original Position Cube", self, checkable=True)
        self.act_show_ref.setChecked(self.show_ref_cube)
        self.act_show_ref.toggled.connect(self._on_toggle_ref_cube)
        view_menu.addAction(self.act_show_ref)

        self.act_ctrl_left = QAction("Controls on Left Side", self, checkable=True)
        self.act_ctrl_left.setChecked(self.controls_on_left)
        self.act_ctrl_left.toggled.connect(self._on_toggle_controls_left)
        view_menu.addAction(self.act_ctrl_left)

        view_menu.addSeparator()
        view_menu.addAction("Toggle Full Screen (F11)", self._toggle_fullscreen)
        view_menu.addAction("Reset View (Match Original Position)", self._reset_view_only)
        view_menu.addSeparator()

        self.act_show_labels = QAction("FRONT / TOP Labels", self, checkable=True)
        self.act_show_labels.setChecked(self.show_labels)
        self.act_show_labels.toggled.connect(self._on_toggle_labels)
        view_menu.addAction(self.act_show_labels)

        self.act_show_letters = QAction("Center Letters", self, checkable=True)
        self.act_show_letters.setChecked(self.show_letters)
        self.act_show_letters.toggled.connect(self._on_toggle_letters)
        view_menu.addAction(self.act_show_letters)

        self.act_show_playback = QAction("Show Playback Controls", self, checkable=True)
        self.act_show_playback.setChecked(self.show_playback)
        self.act_show_playback.toggled.connect(self._on_toggle_playback_panel)
        view_menu.addAction(self.act_show_playback)

        # UI THEMES (Reset to Default first -> Classic Dark, then all 15 themes)
        self.themes_menu = mb.addMenu("UI Themes")
        self.themes_menu.addAction("Reset to Default", self.reset_default_theme)
        self.themes_menu.addSeparator()
        self.theme_action_group = QActionGroup(self)
        self.theme_action_group.setExclusive(True)
        self.theme_actions = {}
        for name in BUILTIN_SCHEMES:
            act = QAction(name, self, checkable=True)
            act.setChecked(name == self.theme_name)
            act.triggered.connect(lambda _chk=False, n=name: self._set_theme(n))
            self.theme_action_group.addAction(act)
            self.themes_menu.addAction(act)
            self.theme_actions[name] = act

        # CUBE SKIN (Select Cube Skin... first, then all skin actions)
        self.cube_skin_menu = mb.addMenu("Cube Skin")
        self.cube_skin_menu.aboutToShow.connect(self._update_cube_skin_menu_state)
        self.cube_skin_menu.addAction("Select Cube Skin...", self._open_skins)
        self.cube_skin_menu.addAction("Load Skin Folder...", lambda: self.load_skin_folder_prompt(self))
        self.act_save_skin = self.cube_skin_menu.addAction("Save Custom Cube Skin...", lambda: self.save_custom_skin_prompt(self))
        self.act_pause_skins = self.cube_skin_menu.addAction("Pause Animated Skins", self.toggle_skins_paused)
        self.cube_skin_menu.addAction("Clear All Skins", self.clear_all_skins)

        # HELP
        help_menu = mb.addMenu("Help")
        help_menu.addAction("Controls && Cube View", lambda: HelpDialog(self, 0, self).exec())
        help_menu.addAction("Move Notation (2x2–7x7)", lambda: HelpDialog(self, 1, self).exec())
        help_menu.addAction("Translation, Library && csTimer", lambda: HelpDialog(self, 2, self).exec())
        help_menu.addAction("UI Themes && Cube Skin", lambda: HelpDialog(self, 3, self).exec())
        help_menu.addSeparator()
        help_menu.addAction("About...", lambda: AboutDialog(self, self.get_active_scheme()).exec())

    def _update_cube_skin_menu_state(self):
        self.act_save_skin.setEnabled(self.skins.has_any_skin())
        has_anim = self.skins.has_any_animated_skin()
        self.act_pause_skins.setEnabled(has_anim)
        self.act_pause_skins.setText(
            "Resume Animated Skins" if self.skins.user_paused else "Pause Animated Skins"
        )

    # --------------------------------------------------------------------------
    # Main UI Layout (3-Column Workspace with Draggable Splitter)
    # --------------------------------------------------------------------------

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_lay = QVBoxLayout(central)
        root_lay.setContentsMargins(8, 8, 8, 8)
        root_lay.setSpacing(0)

        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setChildrenCollapsible(False)
        root_lay.addWidget(self.main_splitter, 1)

        # --- VIEWPORT PANE (3D OpenGL Viewport + Playback Controls) ---
        self.viewport_pane = QWidget()
        vp_lay = QVBoxLayout(self.viewport_pane)
        vp_lay.setContentsMargins(0, 0, 0, 0)
        vp_lay.setSpacing(6)

        vp_frame = QFrame()
        vp_frame.setObjectName("viewportFrame")
        vpf_lay = QVBoxLayout(vp_frame)
        vpf_lay.setContentsMargins(1, 1, 1, 1)
        self.viewport = CubeGLViewport(vp_frame)
        self.viewport.mouse_pressed.connect(self._on_left_press)
        self.viewport.mouse_dragged.connect(self._on_mouse_drag)
        self.viewport.mouse_released.connect(self._on_mouse_release)
        vpf_lay.addWidget(self.viewport)
        vp_lay.addWidget(vp_frame, 1)

        drag_hint = QLabel(
            "Main Cube (1 axis, snaps on release): Left/Right = Y Spin  |  "
            "Left-Half Up/Down = X Tilt  |  Right-Half Up/Down = Z Roll"
        )
        drag_hint.setFont(QFont("Segoe UI", 9))
        vp_lay.addWidget(drag_hint)

        # Playback Box
        self.play_box = QGroupBox("Algorithm Playback && Step Controls")
        pb_lay = QVBoxLayout(self.play_box)
        pb_lay.setSpacing(6)

        src_row = QHBoxLayout()
        src_row.setSpacing(6)
        src_row.addWidget(QLabel("Play Source:"))
        self.play_source_combo = QComboBox()
        self.play_source_combo.addItems([lbl for lbl, _ in PLAY_SOURCES])
        self.play_source_combo.setMinimumWidth(230)
        self.play_source_combo.currentTextChanged.connect(self._on_play_source_changed)
        src_row.addWidget(self.play_source_combo)

        btn_load_pb = QPushButton("Load Playback File...")
        btn_load_pb.clicked.connect(self._load_playback_file)
        src_row.addWidget(btn_load_pb)

        btn_setup_case = QPushButton("⟲ Setup Case")
        btn_setup_case.setToolTip("Apply inverse of current algorithm so Play visibly solves the case")
        btn_setup_case.clicked.connect(self._apply_inverse_setup)
        src_row.addWidget(btn_setup_case)

        self.chk_loop_playback = QCheckBox("Loop")
        self.chk_loop_playback.setToolTip("Automatically repeat playback after a brief pause")
        self.chk_loop_playback.setChecked(self.loop_playback)
        self.chk_loop_playback.toggled.connect(self._on_toggle_loop_playback)
        src_row.addWidget(self.chk_loop_playback)

        self.chk_real_pace = QCheckBox("Real Pace")
        self.chk_real_pace.toggled.connect(lambda checked: setattr(self, "real_pace", checked))
        src_row.addWidget(self.chk_real_pace)
        src_row.addStretch()

        self.step_status_lbl = QLabel("Step 0 / 0")
        self.step_status_lbl.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        src_row.addWidget(self.step_status_lbl)
        pb_lay.addLayout(src_row)

        self.token_text = QTextEdit()
        self.token_text.setReadOnly(True)
        self.token_text.setFixedHeight(56)
        self.token_text.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        pb_lay.addWidget(self.token_text)

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(4)
        for text, cb in [
            ("|< Reset", self._reset_cube_playback),
            ("< Step", self._step_backward),
            ("◀ Play Back", self._play_backward),
            ("⏸ Pause", self._pause_playback),
            ("Play Fwd ▶", self._play_forward),
            ("Step >", self._step_forward),
        ]:
            b = QPushButton(text)
            b.clicked.connect(cb)
            ctrl_row.addWidget(b)

        ctrl_row.addSpacing(8)
        ctrl_row.addWidget(QLabel("Speed:"))
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(2, 40)
        self.speed_slider.setValue(10)
        self.speed_slider.setFixedWidth(86)
        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        ctrl_row.addWidget(self.speed_slider)

        self.speed_lbl = QLabel("1.0x")
        self.speed_lbl.setFont(QFont("Consolas", 10))
        self.speed_lbl.setFixedWidth(38)
        ctrl_row.addWidget(self.speed_lbl)
        ctrl_row.addStretch()
        pb_lay.addLayout(ctrl_row)

        vp_lay.addWidget(self.play_box)

        # --- WORKSPACE PANE (Column 1: Setup | Column 2: Translated Algorithms) ---
        self.workspace_pane = QWidget()
        ws_lay = QHBoxLayout(self.workspace_pane)
        ws_lay.setContentsMargins(6, 0, 0, 0)
        ws_lay.setSpacing(8)

        # COLUMN 1: Scrollable Setup & Original Algorithm
        setup_scroll = QScrollArea()
        setup_scroll.setWidgetResizable(True)
        setup_scroll.setFixedWidth(332)
        setup_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        setup_container = QWidget()
        setup_lay = QVBoxLayout(setup_container)
        setup_lay.setContentsMargins(0, 0, 4, 0)
        setup_lay.setSpacing(8)
        setup_scroll.setWidget(setup_container)
        ws_lay.addWidget(setup_scroll)

        # Puzzle Box
        puz_box = QGroupBox("Puzzle")
        puz_lay = QVBoxLayout(puz_box)
        puz_lay.setSpacing(6)

        puz_row = QHBoxLayout()
        puz_row.addWidget(QLabel("Puzzle:"))
        self.puzzle_combo = QComboBox()
        self.puzzle_combo.addItems(PUZZLES)
        self.puzzle_combo.setCurrentText(self.puzzle)
        self.puzzle_combo.currentTextChanged.connect(self._on_puzzle_combo_changed)
        puz_row.addWidget(self.puzzle_combo)
        puz_row.addStretch()
        btn_scramble = QPushButton("Scramble")
        btn_scramble.setToolTip("Generate a random scramble for the active puzzle size")
        btn_scramble.clicked.connect(self._generate_random_scramble)
        puz_row.addWidget(btn_scramble)
        btn_reset_view = QPushButton("Reset View")
        btn_reset_view.clicked.connect(self._reset_view_only)
        puz_row.addWidget(btn_reset_view)
        puz_lay.addLayout(puz_row)

        chk_row = QHBoxLayout()
        self.chk_labels = QCheckBox("FRONT / TOP Labels")
        self.chk_labels.setChecked(self.show_labels)
        self.chk_labels.toggled.connect(self._on_toggle_labels)
        self.chk_letters = QCheckBox("Center Letters")
        self.chk_letters.setChecked(self.show_letters)
        self.chk_letters.toggled.connect(self._on_toggle_letters)
        chk_row.addWidget(self.chk_labels)
        chk_row.addWidget(self.chk_letters)
        chk_row.addStretch()
        puz_lay.addLayout(chk_row)
        setup_lay.addWidget(puz_box)

        # Original Position
        orig_box = QGroupBox("Original Position")
        orig_grid = QGridLayout(orig_box)
        orig_grid.setHorizontalSpacing(6)
        face_choices = [f"{k} — {FACE_DEFS[k]['label']}" for k in FACE_ORDER]

        orig_grid.addWidget(QLabel("Front:"), 0, 0)
        self.orig_front_combo = QComboBox()
        self.orig_front_combo.addItems(face_choices)
        self.orig_front_combo.currentTextChanged.connect(self._on_orig_front_selected)
        orig_grid.addWidget(self.orig_front_combo, 0, 1)

        orig_grid.addWidget(QLabel("Top:"), 0, 2)
        self.orig_top_combo = QComboBox()
        self.orig_top_combo.currentTextChanged.connect(self._on_orig_top_selected)
        orig_grid.addWidget(self.orig_top_combo, 0, 3)
        orig_grid.setColumnStretch(1, 1)
        orig_grid.setColumnStretch(3, 1)
        setup_lay.addWidget(orig_box)

        # Translated Position
        trans_box = QGroupBox("Translated Position")
        tgrid = QGridLayout(trans_box)
        tgrid.setVerticalSpacing(4)
        tgrid.addWidget(QLabel("Rotation:"), 0, 0, Qt.AlignmentFlag.AlignTop)
        self.rot_seq_lbl = QLabel("")
        self.rot_seq_lbl.setWordWrap(True)
        tgrid.addWidget(self.rot_seq_lbl, 0, 1)

        tgrid.addWidget(QLabel("Mapping:"), 1, 0, Qt.AlignmentFlag.AlignTop)
        self.face_map_lbl = QLabel("")
        self.face_map_lbl.setWordWrap(True)
        tgrid.addWidget(self.face_map_lbl, 1, 1)

        tgrid.addWidget(QLabel("Current View:"), 2, 0, Qt.AlignmentFlag.AlignTop)
        self.view_facing_lbl = QLabel("")
        self.view_facing_lbl.setWordWrap(True)
        tgrid.addWidget(self.view_facing_lbl, 2, 1)
        tgrid.setColumnStretch(1, 1)
        setup_lay.addWidget(trans_box)

        # Original Algorithm
        alg_box = QGroupBox("Original Algorithm")
        alg_lay = QVBoxLayout(alg_box)
        alg_lay.setSpacing(6)

        alg_pick_row = QHBoxLayout()
        alg_pick_row.setSpacing(4)
        self.alg_menu_btn = QPushButton("Basics ▸ Sexy Move  ▾")
        self.alg_menu_btn.setObjectName("algMenuBtn")
        self.alg_menu_btn.setToolTip("Open Popup Algorithm Browser (Ctrl+K)")
        self.alg_menu_btn.clicked.connect(self._open_alg_browser)
        alg_pick_row.addWidget(self.alg_menu_btn, 1)

        self.fav_btn = QPushButton("☆")
        self.fav_btn.setObjectName("compactBtn")
        self.fav_btn.setFixedWidth(32)
        self.fav_btn.setToolTip("Star / Unstar current algorithm in ★ Favorites")
        self.fav_btn.clicked.connect(self._toggle_current_alg_favorite)
        alg_pick_row.addWidget(self.fav_btn)
        alg_lay.addLayout(alg_pick_row)

        btn_lib_row = QHBoxLayout()
        btn_lib_row.setSpacing(4)
        self.save_btn = QPushButton("Save Copy to Custom")
        self.save_btn.clicked.connect(self._on_save_or_update_alg)
        self.del_btn = QPushButton("Delete")
        self.del_btn.setFixedWidth(68)
        self.del_btn.clicked.connect(self._on_delete_alg)
        btn_lib_row.addWidget(self.save_btn, 1)
        btn_lib_row.addWidget(self.del_btn)
        alg_lay.addLayout(btn_lib_row)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("Name:"))
        self.name_entry = QLineEdit()
        self.name_entry.textEdited.connect(lambda _t: self._check_dirty_state())
        name_row.addWidget(self.name_entry, 1)
        alg_lay.addLayout(name_row)

        alg_hdr_row = QHBoxLayout()
        alg_hdr_row.addWidget(QLabel("Algorithm (auto-expands):"))
        alg_hdr_row.addStretch()
        self.orig_move_count_lbl = QLabel("0 moves")
        self.orig_move_count_lbl.setFont(QFont("Consolas", 9))
        alg_hdr_row.addWidget(self.orig_move_count_lbl)
        alg_lay.addLayout(alg_hdr_row)
        self.alg_text_widget = QPlainTextEdit()
        self.alg_text_widget.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.alg_text_widget.textChanged.connect(self._on_alg_widget_modified)
        alg_lay.addWidget(self.alg_text_widget)

        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setObjectName("panelLabel")
        self.status_lbl.hide()
        alg_lay.addWidget(self.status_lbl)

        self.warn_lbl = QLabel("")
        self.warn_lbl.setWordWrap(True)
        self.warn_lbl.setObjectName("warnLabel")
        self.warn_lbl.hide()
        alg_lay.addWidget(self.warn_lbl)

        setup_lay.addWidget(alg_box)
        setup_lay.addStretch()

        # COLUMN 2: Dedicated Translated Algorithms Column
        trans_shell = QFrame()
        trans_shell.setObjectName("transShell")
        ts_lay = QVBoxLayout(trans_shell)
        ts_lay.setContentsMargins(0, 0, 0, 0)
        ts_lay.setSpacing(0)

        # Pinned Header Bar with A- / A+ font sizing
        hdr_widget = QWidget()
        hdr_row = QHBoxLayout(hdr_widget)
        hdr_row.setContentsMargins(10, 8, 10, 6)
        trans_heading = QLabel("Translated Algorithms")
        trans_heading.setObjectName("transHeading")
        hdr_row.addWidget(trans_heading)
        hdr_row.addStretch()

        btn_f_minus = QPushButton("A-")
        btn_f_minus.setObjectName("compactBtn")
        btn_f_minus.setFixedWidth(30)
        btn_f_minus.clicked.connect(lambda: self._change_alg_font_size(-1))
        self.alg_font_lbl = QLabel(f"{self.alg_font_size}pt")
        self.alg_font_lbl.setFont(QFont("Consolas", 9))
        self.alg_font_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.alg_font_lbl.setFixedWidth(36)
        btn_f_plus = QPushButton("A+")
        btn_f_plus.setObjectName("compactBtn")
        btn_f_plus.setFixedWidth(30)
        btn_f_plus.clicked.connect(lambda: self._change_alg_font_size(+1))
        hdr_row.addWidget(btn_f_minus)
        hdr_row.addWidget(self.alg_font_lbl)
        hdr_row.addWidget(btn_f_plus)
        ts_lay.addWidget(hdr_widget)

        trans_scroll = QScrollArea()
        trans_scroll.setWidgetResizable(True)
        trans_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        trans_inner = QWidget()
        ti_lay = QVBoxLayout(trans_inner)
        ti_lay.setContentsMargins(10, 2, 8, 10)
        ti_lay.setSpacing(8)
        trans_scroll.setWidget(trans_inner)
        ts_lay.addWidget(trans_scroll, 1)

        for grp_idx, (grp_title, grp_items) in enumerate(OUTPUT_GROUPS):
            g_frame = QWidget()
            g_lay = QVBoxLayout(g_frame)
            g_lay.setContentsMargins(0, 6 if grp_idx > 0 else 0, 0, 0)
            g_lay.setSpacing(7)

            g_lbl = QLabel(grp_title)
            g_lbl.setObjectName("groupHeading")
            g_lay.addWidget(g_lbl)
            self.group_frames[grp_title] = g_frame
            self.group_headings[grp_title] = g_lbl

            for key, label in grp_items:
                card = self._build_collapsible_output(key, label)
                g_lay.addWidget(card)
            ti_lay.addWidget(g_frame)

        ti_lay.addStretch()
        ws_lay.addWidget(trans_shell, 1)

        self._refresh_output_visibility()
        self._apply_workspace_side(save=False)

    def _build_collapsible_output(self, key, label):
        is_feat = (key == "reoriented")
        card = QFrame()
        card.setObjectName("outputCardFeatured" if is_feat else "outputCard")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(8, 6, 8, 8)
        c_lay.setSpacing(5)

        hdr = QHBoxLayout()
        hdr.setSpacing(4)
        lbl = QLabel(f"▾ {label}")
        lbl.setObjectName("cardHeaderFeatured" if is_feat else "cardHeader")
        lbl.setCursor(Qt.CursorShape.PointingHandCursor)
        lbl.mousePressEvent = lambda _e, k=key: self._toggle_output_collapse(k)
        self.output_headers[key] = lbl
        hdr.addWidget(lbl, 1)

        btn_play = QPushButton("▶")
        btn_play.setObjectName("compactBtn")
        btn_play.setFixedWidth(28)
        btn_play.setToolTip("Play this algorithm")
        btn_play.clicked.connect(lambda _chk=False, k=key: self._play_specific_output(k))
        hdr.addWidget(btn_play)

        btn_copy = QPushButton("Copy")
        btn_copy.setObjectName("compactBtn")
        btn_copy.setFixedWidth(48)
        btn_copy.clicked.connect(lambda _chk=False, k=key: self._copy_output(k))
        hdr.addWidget(btn_copy)
        c_lay.addLayout(hdr)

        txt = QPlainTextEdit()
        txt.setReadOnly(True)
        txt.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        c_lay.addWidget(txt)

        self.output_cards[key] = card
        self.output_widgets[key] = txt
        return card

    def _toggle_output_collapse(self, key):
        self.output_collapsed[key] = not self.output_collapsed[key]
        base_lbl = dict(OUTPUT_META)[key]
        collapsed = self.output_collapsed[key]
        self.output_widgets[key].setVisible(not collapsed)
        cnt = len(self._computed_tokens[key][0]) if hasattr(self, "_computed_tokens") and key in self._computed_tokens else 0
        self.output_headers[key].setText(f"{'▸' if collapsed else '▾'} {base_lbl}  ({cnt})")

    def _on_toggle_output_vis(self, key, checked):
        self.output_visible[key] = bool(checked)
        self._refresh_output_visibility()

    def _refresh_output_visibility(self):
        for grp_title, grp_items in OUTPUT_GROUPS:
            any_visible = False
            for key, _ in grp_items:
                vis = self.output_visible[key]
                self.output_cards[key].setVisible(vis)
                if vis:
                    any_visible = True
            self.group_frames[grp_title].setVisible(any_visible)
        self.save_settings()

    def _show_all_outputs(self):
        for key, act in self.output_vis_actions.items():
            act.blockSignals(True)
            act.setChecked(True)
            act.blockSignals(False)
            self.output_visible[key] = True
        self._refresh_output_visibility()

    def _restore_or_default_splitter_sizes(self):
        sz = getattr(self, "_saved_splitter_sizes", [])
        if len(sz) == 2 and sz[0] > 200 and sz[1] > 200:
            self.main_splitter.setSizes(sz)
            self._saved_splitter_sizes = []
            return
        self._apply_default_splitter_sizes()

    def _apply_default_splitter_sizes(self):
        w = self.main_splitter.width()
        if w < 600:
            return
        if self.controls_on_left:
            left_w = max(620, int(w * 0.48))
            self.main_splitter.setSizes([left_w, max(420, w - left_w)])
        else:
            left_w = max(420, min(w - 640, int(w * 0.51)))
            self.main_splitter.setSizes([left_w, max(620, w - left_w)])

    def _on_toggle_controls_left(self, checked):
        self.controls_on_left = bool(checked)
        self._apply_workspace_side(save=True)

    def _apply_workspace_side(self, save=True):
        # Detach without destroying, then re-insert in desired order
        self.viewport_pane.setParent(None)
        self.workspace_pane.setParent(None)
        if self.controls_on_left:
            self.main_splitter.addWidget(self.workspace_pane)
            self.main_splitter.addWidget(self.viewport_pane)
            self.main_splitter.setStretchFactor(0, 2)
            self.main_splitter.setStretchFactor(1, 3)
        else:
            self.main_splitter.addWidget(self.viewport_pane)
            self.main_splitter.addWidget(self.workspace_pane)
            self.main_splitter.setStretchFactor(0, 3)
            self.main_splitter.setStretchFactor(1, 2)
        if save:
            self.save_settings()
        QTimer.singleShot(30, self._apply_default_splitter_sizes)
        QTimer.singleShot(60, self._schedule_render)

    def _on_toggle_ref_cube(self, checked):
        self.show_ref_cube = bool(checked)
        self.save_settings()
        self._render_cubes()

    def _on_toggle_labels(self, checked):
        self.show_labels = bool(checked)
        if hasattr(self, "chk_labels") and self.chk_labels.isChecked() != checked:
            self.chk_labels.blockSignals(True)
            self.chk_labels.setChecked(checked)
            self.chk_labels.blockSignals(False)
        if self.act_show_labels.isChecked() != checked:
            self.act_show_labels.blockSignals(True)
            self.act_show_labels.setChecked(checked)
            self.act_show_labels.blockSignals(False)
        self._schedule_render()

    def _on_toggle_letters(self, checked):
        self.show_letters = bool(checked)
        if hasattr(self, "chk_letters") and self.chk_letters.isChecked() != checked:
            self.chk_letters.blockSignals(True)
            self.chk_letters.setChecked(checked)
            self.chk_letters.blockSignals(False)
        if self.act_show_letters.isChecked() != checked:
            self.act_show_letters.blockSignals(True)
            self.act_show_letters.setChecked(checked)
            self.act_show_letters.blockSignals(False)
        self._schedule_render()

    def _on_toggle_playback_panel(self, checked):
        self.show_playback = bool(checked)
        self.play_box.setVisible(self.show_playback)

    def _set_status_text(self, msg):
        self.status_lbl.setText(msg)
        self.status_lbl.setVisible(bool(msg.strip()))

    def _set_warn_text(self, msg):
        self.warn_lbl.setText(msg)
        self.warn_lbl.setVisible(bool(msg.strip()))

    # --- Keyboard Shortcuts ---
    def _bind_shortcuts(self):
        for seq, cb in [
            (Qt.Key.Key_Space, self._shortcut_play_pause),
            (Qt.Key.Key_Left, self._shortcut_step_back),
            (Qt.Key.Key_Right, self._shortcut_step_fwd),
            ("R", self._shortcut_reset),
            ("Ctrl+K", self._open_alg_browser),
            ("Ctrl+Z", self._shortcut_undo),
            ("Ctrl+Y", self._shortcut_redo),
            ("Ctrl+Shift+Z", self._shortcut_redo),
            (Qt.Key.Key_F11, self._toggle_fullscreen),
            (Qt.Key.Key_Escape, self._exit_fullscreen_if_active),
        ]:
            sc = QShortcut(QKeySequence(seq), self)
            sc.setContext(Qt.ShortcutContext.WindowShortcut)
            sc.activated.connect(cb)

    @staticmethod
    def _focus_in_text_input():
        fw = QApplication.focusWidget()
        return isinstance(fw, (QLineEdit, QTextEdit, QPlainTextEdit, QComboBox))

    @staticmethod
    def _focus_in_interactive_control():
        fw = QApplication.focusWidget()
        return isinstance(
            fw,
            (QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QPushButton, QCheckBox, QRadioButton, QSlider),
        )

    def _shortcut_play_pause(self):
        if not self._focus_in_interactive_control():
            self._pause_playback() if self.is_playing else self._play_forward()

    def _shortcut_step_back(self):
        if not self._focus_in_text_input():
            self._step_backward()

    def _shortcut_step_fwd(self):
        if not self._focus_in_text_input():
            self._step_forward()

    def _shortcut_reset(self):
        if not self._focus_in_text_input():
            self._reset_cube_playback()

    def _shortcut_undo(self):
        if not self._focus_in_text_input():
            self._undo_cube_action()

    def _shortcut_redo(self):
        if not self._focus_in_text_input():
            self._redo_cube_action()

    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showMaximized()
        else:
            self.showFullScreen()

    def _exit_fullscreen_if_active(self):
        if self.isFullScreen():
            self.showMaximized()

    # --- Cube Undo / Redo History ---
    def _capture_cube_history_state(self):
        return (
            self.nxn_cube.snapshot(),
            [list(r) for r in self.cube_orient_mat],
            self.play_step,
            self._last_setup_was_inverse,
        )

    def _push_cube_undo(self):
        self._cube_undo_stack.append(self._capture_cube_history_state())
        if len(self._cube_undo_stack) > 60:
            self._cube_undo_stack.pop(0)
        self._cube_redo_stack.clear()

    def _apply_cube_history_state(self, state):
        snap, orient_mat, step_idx, was_inv = state
        self._pause_playback(snap_anim=True)
        self._cancel_cube_snap_anim()
        self.nxn_cube.restore_snapshot(snap)
        self.cube_orient_mat = [list(r) for r in orient_mat]
        self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
        self.play_step = min(step_idx, len(self.play_tokens))
        self._last_setup_was_inverse = was_inv
        self._update_token_display()
        self._update_outputs(reset_cube=False, refresh_render=False)
        self._render_cubes()

    def _undo_cube_action(self):
        if not self._cube_undo_stack:
            return
        self._cube_redo_stack.append(self._capture_cube_history_state())
        prev_state = self._cube_undo_stack.pop()
        self._apply_cube_history_state(prev_state)
        self._set_status_text("Undid last cube action.")

    def _redo_cube_action(self):
        if not self._cube_redo_stack:
            return
        self._cube_undo_stack.append(self._capture_cube_history_state())
        next_state = self._cube_redo_stack.pop()
        self._apply_cube_history_state(next_state)
        self._set_status_text("Redid cube action.")

    # --------------------------------------------------------------------------
    # Cascading Algorithm Submenu & Library CRUD (With Delete Confirmation)
    # --------------------------------------------------------------------------

    def _rebuild_alg_menu(self):
        """Compatibility no-op: v7.2 uses the dynamic Popup Algorithm Browser."""
        self._update_fav_btn_ui()

    @staticmethod
    def alg_favorite_key(kind, part1, part2=""):
        return f"{kind}::{part1}::{part2}"

    def _current_alg_favorite_key(self):
        ref = self.active_alg_ref
        if not ref:
            return None
        if ref[0] == "custom" and 0 <= ref[1] < len(self.custom_algs):
            it = self.custom_algs[ref[1]]
            return self.alg_favorite_key("custom", it["name"], it["alg"])
        if ref[0] == "user_basic" and 0 <= ref[1] < len(self.user_basics):
            it = self.user_basics[ref[1]]
            return self.alg_favorite_key("user_basic", it["name"], it["alg"])
        if ref[0] == "locked" and len(ref) >= 3:
            return self.alg_favorite_key("locked", ref[1], ref[2])
        return None

    def toggle_favorite_key(self, fav_key):
        if not fav_key:
            return False
        if fav_key in self.favorites:
            self.favorites.remove(fav_key)
            now_fav = False
        else:
            self.favorites.add(fav_key)
            now_fav = True
        self._update_fav_btn_ui()
        self.save_settings()
        return now_fav

    def _toggle_current_alg_favorite(self):
        fk = self._current_alg_favorite_key()
        if not fk:
            self._set_status_text("Save this algorithm first to add it to ★ Favorites.")
            return
        now_fav = self.toggle_favorite_key(fk)
        self._set_status_text("Added to ★ Favorites." if now_fav else "Removed from ★ Favorites.")

    def _update_fav_btn_ui(self):
        if not hasattr(self, "fav_btn"):
            return
        fk = self._current_alg_favorite_key()
        is_fav = bool(fk and fk in self.favorites)
        self.fav_btn.setText("★" if is_fav else "☆")

    def _open_alg_browser(self):
        dlg = AlgorithmBrowserDialog(self, self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.selected_action:
            act = dlg.selected_action
            if act[0] == "add":
                self._start_add_mode(act[1])
            elif act[0] == "select":
                self._select_alg_entry(act[1], *act[2])

    def _restore_last_session_alg(self):
        saved = self.settings.get("last_alg_ref")
        try:
            if isinstance(saved, list) and saved:
                kind = saved[0]
                if kind == "custom" and len(saved) >= 2 and 0 <= int(saved[1]) < len(self.custom_algs):
                    self._select_alg_entry("custom", int(saved[1]))
                    return
                if kind == "user_basic" and len(saved) >= 2 and 0 <= int(saved[1]) < len(self.user_basics):
                    self._select_alg_entry("user_basic", int(saved[1]))
                    return
                if kind == "locked" and len(saved) >= 4:
                    self._select_alg_entry("locked", str(saved[1]), str(saved[2]), str(saved[3]))
                    return
        except Exception:
            pass
        self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")

    def _sync_orig_position_combos(self):
        self._updating_combos = True
        front_idx = FACE_ORDER.index(self.orig_front) if self.orig_front in FACE_ORDER else 0
        self.orig_front_combo.setCurrentIndex(front_idx)
        self._updating_combos = False
        self._update_orig_top_options()

    def _start_add_mode(self, target_cat):
        self.play_timestamps = []
        self.active_alg_ref = ("add", target_cat)
        self.alg_menu_btn.setText(f"{target_cat} ▸ + New Algorithm  ▾")
        self._update_fav_btn_ui()
        self.name_entry.setText("")
        self._set_alg_input_text("")
        self.save_btn.setText(f"Add to {target_cat}")
        self.del_btn.setEnabled(False)
        self._set_status_text(f"Enter Name & Algorithm, then click 'Add to {target_cat}'.")
        self._update_outputs()
        self.name_entry.setFocus()

    def _select_alg_entry(self, kind, *args):
        self.play_timestamps = []
        if kind == "custom":
            idx = args[0]
            item = self.custom_algs[idx]
            self.active_alg_ref = ("custom", idx)
            self.alg_menu_btn.setText(f"Custom ▸ {item['name']}  ▾")
            self.name_entry.setText(item["name"])
            self._set_alg_input_text(item["alg"])
            self.save_btn.setText("Update Alg")
            self.del_btn.setEnabled(True)
            self._set_status_text("")
        elif kind == "user_basic":
            idx = args[0]
            item = self.user_basics[idx]
            self.active_alg_ref = ("user_basic", idx)
            self.alg_menu_btn.setText(f"Basics ▸ {item['name']}  ▾")
            self.name_entry.setText(item["name"])
            self._set_alg_input_text(item["alg"])
            self.save_btn.setText("Update Alg")
            self.del_btn.setEnabled(True)
            self._set_status_text("")
        else:
            cat, name, alg = args
            self.active_alg_ref = ("locked", cat, name, alg)
            self.alg_menu_btn.setText(f"{cat} ▸ {name}  ▾")
            self.name_entry.setText(name)
            self._set_alg_input_text(alg)
            self.save_btn.setText("Save Copy to Custom")
            self.del_btn.setEnabled(False)
            self._set_status_text("Built-in (locked). Edit freely or save a copy to Custom.")

        self._last_setup_was_inverse = False
        self._update_fav_btn_ui()
        self._update_outputs()

    def _get_alg_input_text(self):
        return self.alg_text_widget.toPlainText()

    def _set_alg_input_text(self, val):
        self._updating_alg_widget = True
        self.alg_text_widget.setPlainText(val)
        self._updating_alg_widget = False
        self._auto_size_text_widget(self.alg_text_widget, val, min_h=5, max_h=10)

    @staticmethod
    def _auto_size_text_widget(widget, text, min_h=2, max_h=8):
        lines = text.splitlines() if text else [""]
        est_lines = sum(max(1, (len(ln) // 34) + 1) for ln in lines)
        rows = max(min_h, min(max_h, est_lines))
        line_px = QFontMetrics(widget.font()).lineSpacing()
        target_px = rows * line_px + 18
        if widget.height() != target_px:
            widget.setFixedHeight(target_px)

    def _on_alg_widget_modified(self):
        if self._updating_alg_widget:
            return
        self.play_timestamps = []
        txt = self._get_alg_input_text()
        self._auto_size_text_widget(self.alg_text_widget, txt, min_h=5, max_h=10)
        self._check_dirty_state()
        self._update_outputs()

    def _check_dirty_state(self):
        ref = self.active_alg_ref
        if ref[0] == "custom" and 0 <= ref[1] < len(self.custom_algs):
            item = self.custom_algs[ref[1]]
            dirty = (self.name_entry.text() != item["name"]) or (self._get_alg_input_text() != item["alg"])
            self._set_status_text("* Unsaved edits — click 'Update Alg'" if dirty else "")
        elif ref[0] == "user_basic" and 0 <= ref[1] < len(self.user_basics):
            item = self.user_basics[ref[1]]
            dirty = (self.name_entry.text() != item["name"]) or (self._get_alg_input_text() != item["alg"])
            self._set_status_text("* Unsaved edits — click 'Update Alg'" if dirty else "")

    def _on_save_or_update_alg(self):
        name = self.name_entry.text().strip()
        alg = self._get_alg_input_text().strip()
        if not name:
            self._set_status_text("Please enter an algorithm name.")
            self.name_entry.setFocus()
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
            self._set_status_text(f"Added '{name}' to {cat}.")
        elif ref[0] == "custom" and 0 <= ref[1] < len(self.custom_algs):
            self.custom_algs[ref[1]] = {"name": name, "alg": alg}
            self.save_custom_library()
            self._rebuild_alg_menu()
            self._select_alg_entry("custom", ref[1])
            self._set_status_text(f"Updated '{name}'.")
        elif ref[0] == "user_basic" and 0 <= ref[1] < len(self.user_basics):
            self.user_basics[ref[1]] = {"name": name, "alg": alg}
            self.save_custom_library()
            self._rebuild_alg_menu()
            self._select_alg_entry("user_basic", ref[1])
            self._set_status_text(f"Updated '{name}'.")
        elif ref[0] == "locked":
            copy_name = name if name != ref[2] else f"{name} (Custom)"
            self.custom_algs.append({"name": copy_name, "alg": alg})
            self.save_custom_library()
            self._rebuild_alg_menu()
            self._select_alg_entry("custom", len(self.custom_algs) - 1)
            self._set_status_text(f"Saved copy '{copy_name}' to Custom.")

    def _on_delete_alg(self):
        ref = self.active_alg_ref
        if ref[0] == "custom" and 0 <= ref[1] < len(self.custom_algs):
            target_list, idx, cat = self.custom_algs, ref[1], "Custom"
        elif ref[0] == "user_basic" and 0 <= ref[1] < len(self.user_basics):
            target_list, idx, cat = self.user_basics, ref[1], "Basics"
        else:
            return

        item_name = target_list[idx]["name"]
        ans = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete '{item_name}' from {cat}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return

        removed = target_list.pop(idx)
        self.save_custom_library()
        self._rebuild_alg_menu()
        self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")
        self._set_status_text(f"Deleted '{removed['name']}'.")

    # --------------------------------------------------------------------------
    # Dialog Launchers, Media Skins & File Loaders
    # --------------------------------------------------------------------------

    def _open_preferences(self):
        PreferencesDialog(self, self).exec()

    def _open_cube_view_dialog(self):
        CubeViewDialog(self, self).exec()

    def _open_skins(self):
        SkinsDialog(self, self).exec()

    def toggle_skins_paused(self):
        self.skins.set_user_paused(not self.skins.user_paused)
        self.save_settings()
        self._render_cubes()

    def _on_skin_frame_updated(self, _fkey):
        self._schedule_render()

    def load_skin_folder_prompt(self, parent_win):
        exts_text = ", ".join(SKIN_MEDIA_EXTS)
        QMessageBox.information(
            parent_win,
            "Skin Folder Naming Guide",
            "Select a folder containing media files named:\n"
            "White, Yellow, Green, Blue, Orange, Red\n\n"
            f"Supported file types (images, animated GIFs & videos can be mixed freely):\n{exts_text}\n\n"
            "Any missing faces will keep their solid color.",
        )
        folder = QFileDialog.getExistingDirectory(parent_win, "Select Skin Folder")
        if not folder:
            return
        loaded, missing = self.skins.load_from_folder(folder)
        self.on_skins_updated()
        msg = f"Loaded ({len(loaded)}): {', '.join(loaded) if loaded else 'None'}"
        if missing:
            msg += f"\nMissing / Solid ({len(missing)}): {', '.join(missing)}"
        QMessageBox.information(parent_win, "Skin Folder Loaded", msg)

    def save_custom_skin_prompt(self, parent_win):
        if not self.skins.has_any_skin():
            QMessageBox.information(parent_win, "No Skin Loaded", "Apply an image, GIF, or video to at least one cube face first.")
            return

        folder = QFileDialog.getExistingDirectory(parent_win, "Select Folder to Save Custom Cube Skin")
        if not folder:
            return

        ok, saved_faces, err = self.skins.save_to_folder(folder)
        if ok:
            QMessageBox.information(
                parent_win,
                "Custom Skin Saved",
                f"Saved {len(saved_faces)} face skin file(s) ({', '.join(saved_faces)}) and skin_config.json to:\n{folder}\n\n"
                "Use 'Load Skin Folder...' anytime to reload this skin.",
            )
        else:
            QMessageBox.critical(parent_win, "Save Skin Error", f"Could not save custom skin:\n{err}")

    def clear_all_skins(self):
        self.skins.clear_all()
        self.on_skins_updated()

    def on_skins_updated(self):
        self.save_skin_settings()
        self._render_cubes()

    def _import_algs_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Algorithms",
            "",
            "Supported files (*.json *.txt *.csv *.md);;All files (*.*)",
        )
        if not path:
            return
        self._import_library_from_path(path, replace=False)
        self.save_custom_library()
        self._rebuild_alg_menu()
        QMessageBox.information(self, "Import Complete", f"Imported algorithms from {os.path.basename(path)}.")

    def _export_algs_dialog(self):
        ext = self.settings.get("alg_format", "json")
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Custom Algorithms",
            os.path.join(self.settings.get("alg_dir", APP_DIR), f"rubiks_algorithms.{ext}"),
            "JSON (*.json);;Plain Text (*.txt);;CSV (*.csv);;Markdown (*.md)",
        )
        if path:
            self._export_library_to_path(path)
            QMessageBox.information(self, "Export Complete", f"Exported to {os.path.basename(path)}.")

    def _reset_custom_library(self):
        ans = QMessageBox.question(
            self,
            "Set Algorithms to Default",
            "Reset your Custom & user-added Basic algorithms back to default?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ans == QMessageBox.StandardButton.Yes:
            self.custom_algs = [{"name": "My Example Alg", "alg": "R U R' U'\nR' F R F'"}]
            self.user_basics = []
            self.save_custom_library()
            self._rebuild_alg_menu()
            self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")

    def _save_cube_snapshot(self):
        default_name = os.path.join(
            self.settings.get("alg_dir", APP_DIR),
            f"rubiks_cube_{self.puzzle}_snapshot.png",
        )
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Cube Snapshot (PNG)",
            default_name,
            "PNG Image (*.png)",
        )
        if not path:
            return
        if not path.lower().endswith(".png"):
            path += ".png"
        img = self.viewport.capture_snapshot_image()
        if img is not None and not img.isNull() and img.save(path, "PNG"):
            self._set_status_text(f"Saved snapshot: {os.path.basename(path)}")
            QMessageBox.information(self, "Snapshot Saved", f"Saved cube snapshot to:\n{path}")
        else:
            QMessageBox.critical(self, "Snapshot Error", "Could not capture cube snapshot.")

    def _load_playback_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Playback File (csTimer JSON / Alg File)",
            "",
            "Supported files (*.json *.txt *.csv *.md);;All files (*.*)",
        )
        if not path:
            return
        self._load_playback_file_from_path(path)

    def _load_playback_file_from_path(self, path):
        ext = os.path.splitext(path)[1].lower()
        try:
            if ext == ".json":
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict) and any(k.startswith("session") for k in data.keys()):
                    solves = extract_cstimer_solves(data)
                    if not solves:
                        QMessageBox.information(self, "csTimer JSON", "No solves found in this csTimer file.")
                        return
                    dlg = CsTimerSolveDialog(self, solves, self)
                    if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result:
                        self._load_cstimer_solve_into_playback(dlg.result)
                    return
                elif isinstance(data, dict) and ("scramble" in data or "moves" in data or "solution" in data):
                    scr = data.get("scramble", "")
                    sol = data.get("solution") or data.get("moves", "")
                    self._load_cstimer_solve_into_playback({
                        "scramble": scr, "solution": sol, "timestamps": [], "load_mode": "solve",
                    })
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
            QMessageBox.critical(self, "Load Error", f"Failed to load playback file:\n{exc}")

    def _load_cstimer_solve_into_playback(self, solve_info):
        self._pause_playback(snap_anim=True)
        self.nxn_cube.reset()

        scramble_str = solve_info.get("scramble", "")
        solution_str = solve_info.get("solution", "")
        mode = solve_info.get("load_mode", "solve")

        if mode == "solve" and solution_str:
            scr_lines, _ = parse_algorithm_multiline(scramble_str, puzzle=self.puzzle)
            scr_toks = [t for ln in scr_lines for t in ln]
            for b, m in scr_toks:
                axis, pred, cw_q, _ = self.nxn_cube.move_spec(b, m, "F", "U")
                self.nxn_cube.apply_move(axis, pred, cw_q)
            self._set_alg_input_text(solution_str)
            self._set_play_source_label(PLAY_SOURCES[0][0])
            self.play_step = 0
            self._update_outputs(reset_cube=False)
            self.play_timestamps = solve_info.get("timestamps", [])
            self._set_status_text(f"Loaded csTimer solve (scrambled + {len(self.play_tokens)} moves).")
        else:
            self._set_alg_input_text(scramble_str)
            self._set_play_source_label(PLAY_SOURCES[0][0])
            self._update_outputs(reset_cube=True)
            self.play_timestamps = []
            self._set_status_text("Loaded csTimer scramble into Playback.")
        self._render_cubes()

    # --------------------------------------------------------------------------
    # Puzzle Switching & Inverse Setup
    # --------------------------------------------------------------------------

    def _on_puzzle_combo_changed(self, text):
        if text in PUZZLES and text != self.puzzle:
            self._set_puzzle(text)

    def _set_puzzle(self, puzzle_str):
        self._pause_playback(snap_anim=True)
        self.puzzle = puzzle_str
        if puzzle_str in self.puzzle_actions:
            self.puzzle_actions[puzzle_str].setChecked(True)
        if self.puzzle_combo.currentText() != puzzle_str:
            self.puzzle_combo.blockSignals(True)
            self.puzzle_combo.setCurrentText(puzzle_str)
            self.puzzle_combo.blockSignals(False)
        n = int(puzzle_str[0])
        self.nxn_cube.set_size(n)
        self.ref_cube.set_size(n)
        self._update_outputs(reset_cube=True)
        self._render_cubes()
        self.save_settings()

    def _generate_random_scramble(self):
        self._push_cube_undo()
        scr = generate_random_scramble(self.puzzle)
        self.play_timestamps = []
        self._last_setup_was_inverse = False
        self.active_alg_ref = ("add", "Custom")
        self.alg_menu_btn.setText(f"Scramble ▸ Random ({self.puzzle})  ▾")
        self.name_entry.setText(f"Random Scramble ({self.puzzle})")
        self._set_alg_input_text(scr)
        self.save_btn.setText("Add to Custom")
        self.del_btn.setEnabled(False)
        self._update_fav_btn_ui()
        self._set_play_source_label(PLAY_SOURCES[0][0])
        self._update_outputs(reset_cube=True)
        self._set_status_text(f"Generated {count_alg_moves(scr, self.puzzle)}-move {self.puzzle} scramble. Press Play or Step.")

    def _apply_inverse_setup(self, _checked=False, *, record_undo=True):
        if record_undo:
            self._push_cube_undo()
        self._pause_playback(snap_anim=True)
        self.play_timestamps = []
        self._last_setup_was_inverse = True
        self.nxn_cube.reset()
        for b, m in reversed(self.play_tokens):
            axis, pred, cw_q, _ = self.nxn_cube.move_spec(
                b, invert_modifier(m), self.play_frame[0], self.play_frame[1]
            )
            self.nxn_cube.apply_move(axis, pred, cw_q)
        self.play_step = 0
        self._update_token_display()
        self._render_cubes()
        self._set_status_text("Applied inverse setup — press Play to watch the algorithm solve the cube.")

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
        self._updating_combos = True
        front = self.orig_front
        v_F = FACE_DEFS[front]["normal"]
        valid_tops = [f for f in FACE_ORDER if vec_dot(FACE_DEFS[f]["normal"], v_F) == 0]
        choices = [f"{f} — {FACE_DEFS[f]['label']}" for f in valid_tops]
        self.orig_top_combo.clear()
        self.orig_top_combo.addItems(choices)
        if self.orig_top not in valid_tops:
            self.orig_top = valid_tops[0]
        self.orig_top_combo.setCurrentIndex(valid_tops.index(self.orig_top))
        self._updating_combos = False

    def _on_orig_front_selected(self, text):
        if self._updating_combos or not text:
            return
        self.orig_front = text[0]
        self._update_orig_top_options()
        self._update_outputs(reset_cube=False)
        self._render_cubes()

    def _on_orig_top_selected(self, text):
        if self._updating_combos or not text:
            return
        self.orig_top = text[0]
        self._update_outputs(reset_cube=False)
        self._render_cubes()

    def _reset_view_only(self):
        self._push_cube_undo()
        self._cancel_cube_snap_anim()
        self.cube_orient_mat = flat_matrix_for(self.orig_front, self.orig_top)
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
        orig_f = self.orig_front
        orig_t = self.orig_top
        trans_f, trans_t = self._detect_view_faces()
        self._last_trans_face = (trans_f, trans_t)

        rot_seq = relative_orientation_seq(orig_f, orig_t, trans_f, trans_t)
        self.rot_seq_lbl.setText(" ".join(rot_seq) if rot_seq else "Start (0°)")

        orig_slots = orientation_basis(orig_f, orig_t)
        trans_slots = orientation_basis(trans_f, trans_t)
        vec_to_trans = {nv: nf for nf, nv in trans_slots.items()}
        mappings = [f"{of}→{vec_to_trans[orig_slots[of]]}" for of in FACE_ORDER]
        self.face_map_lbl.setText("  ".join(mappings))
        self.view_facing_lbl.setText(f"Front: {FACE_DEFS[trans_f]['name']}  |  Top: {FACE_DEFS[trans_t]['name']}")

        lines_tokens, invalid = parse_algorithm_multiline(self._get_alg_input_text(), puzzle=self.puzzle)
        self._set_warn_text(f"Ignored ({self.puzzle}): {' '.join(invalid)}" if invalid else "")
        orig_cnt = sum(len(ln) for ln in lines_tokens)
        if hasattr(self, "orig_move_count_lbl"):
            self.orig_move_count_lbl.setText(f"{orig_cnt} {'move' if orig_cnt == 1 else 'moves'}")

        mirror_orig_lines = [mirror_left_right_tokens(toks) for toks in lines_tokens]
        undo_orig_lines = reverse_inverse_lines(lines_tokens)
        reoriented_lines = [reorient_tokens_between(toks, orig_f, orig_t, trans_f, trans_t) for toks in lines_tokens]
        mirror_sel_lines = [mirror_left_right_tokens(toks) for toks in reoriented_lines]
        undo_sel_lines = reverse_inverse_lines(reoriented_lines)

        flatten = lambda lns: [tok for toks in lns for tok in toks]
        self._computed_tokens = {
            "orig":        (flatten(lines_tokens),      (orig_f, orig_t)),
            "mirror_orig": (flatten(mirror_orig_lines), (orig_f, orig_t)),
            "undo_orig":   (flatten(undo_orig_lines),   (orig_f, orig_t)),
            "reoriented":  (flatten(reoriented_lines),  (trans_f, trans_t)),
            "mirror_sel":  (flatten(mirror_sel_lines),  (trans_f, trans_t)),
            "undo_sel":    (flatten(undo_sel_lines),    (trans_f, trans_t)),
        }

        outputs_text = {
            "mirror_orig": format_multiline(mirror_orig_lines),
            "undo_orig":   format_multiline(undo_orig_lines),
            "reoriented":  format_multiline(reoriented_lines),
            "mirror_sel":  format_multiline(mirror_sel_lines),
            "undo_sel":    format_multiline(undo_sel_lines),
        }
        base_labels = dict(OUTPUT_META)
        for k, val in outputs_text.items():
            w = self.output_widgets[k]
            w.setPlainText(val)
            self._auto_size_text_widget(w, val, min_h=2, max_h=7)
            cnt = len(self._computed_tokens[k][0])
            arrow = "▸" if self.output_collapsed[k] else "▾"
            self.output_headers[k].setText(f"{arrow} {base_labels[k]}  ({cnt})")

        self._sync_playback_sequence(reset_cube=reset_cube, refresh_render=refresh_render)

    def _copy_output(self, key):
        text = self.output_widgets[key].toPlainText()
        QApplication.clipboard().setText(text)

    def _set_play_source_label(self, label):
        self.play_source_label = label
        self.play_source_combo.blockSignals(True)
        self.play_source_combo.setCurrentText(label)
        self.play_source_combo.blockSignals(False)

    def _play_specific_output(self, key):
        lbl = KEY_TO_PLAY_LABEL.get(key)
        if not lbl:
            return
        self._set_play_source_label(lbl)
        self.play_timestamps = []
        self._sync_playback_sequence(reset_cube=True, refresh_render=False)
        self._play_forward()

    # --------------------------------------------------------------------------
    # Playback & Step Animation Engine
    # --------------------------------------------------------------------------

    def _on_speed_changed(self, val):
        self.play_speed = val / 10.0
        self.speed_lbl.setText(f"{self.play_speed:.1f}x")

    def _on_play_source_changed(self, text):
        self.play_source_label = text
        if text != PLAY_SOURCES[0][0]:
            self.play_timestamps = []
        self._sync_playback_sequence(reset_cube=True)

    def _sync_playback_sequence(self, reset_cube=False, refresh_render=True):
        self._pause_playback(snap_anim=True)
        key = next((k for lbl, k in PLAY_SOURCES if lbl == self.play_source_label), "orig")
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
        self.step_status_lbl.setText(f"Step {self.play_step} / {n}")

        sc = self.get_active_scheme()
        dark_in = is_color_dark(sc["input_bg"])
        done_color = QColor("#4ADE80" if dark_in else "#15803D")
        cur_bg = QColor(sc["accent"])
        cur_fg = QColor(contrast_fg(sc["accent"]))
        todo_fg = QColor(sc["input_fg"])

        fmt_done = QTextCharFormat()
        fmt_done.setForeground(done_color)
        fmt_cur = QTextCharFormat()
        fmt_cur.setBackground(cur_bg)
        fmt_cur.setForeground(cur_fg)
        fmt_todo = QTextCharFormat()
        fmt_todo.setForeground(todo_fg)

        self.token_text.clear()
        cursor = self.token_text.textCursor()
        if n == 0:
            cursor.insertText("(no moves)", fmt_todo)
        else:
            for idx, (b, m) in enumerate(self.play_tokens):
                tok = f"{b}{m}"
                fmt = fmt_done if idx < self.play_step else (fmt_cur if idx == self.play_step else fmt_todo)
                cursor.insertText(tok, fmt)
                if idx < n - 1:
                    cursor.insertText(" ", fmt_todo)
        self.token_text.moveCursor(QTextCursor.MoveOperation.Start)

    def _on_toggle_loop_playback(self, checked):
        self.loop_playback = bool(checked)
        self.save_settings()

    def _restart_loop_playback(self):
        if not self.is_playing or not self.loop_playback or not self.play_tokens:
            return
        if self.play_dir == 1:
            if self._last_setup_was_inverse:
                self._apply_inverse_setup(record_undo=False)
            else:
                self.nxn_cube.reset()
                self.play_step = 0
                self._update_token_display()
                self._render_cubes()
            self.is_playing = True
            self._advance_autoplay()
        else:
            self.nxn_cube.reset()
            for b, m in self.play_tokens:
                axis, pred, cw_q, _ = self.nxn_cube.move_spec(b, m, self.play_frame[0], self.play_frame[1])
                self.nxn_cube.apply_move(axis, pred, cw_q)
            self.play_step = len(self.play_tokens)
            self._update_token_display()
            self._render_cubes()
            self.is_playing = True
            self._advance_autoplay()

    def _reset_cube_playback(self, _checked=False, *, record_undo=True):
        if record_undo:
            self._push_cube_undo()
        self._pause_playback(snap_anim=True)
        self._last_setup_was_inverse = False
        self.nxn_cube.reset()
        self.play_step = 0
        self._update_token_display()
        self._render_cubes()

    def _pause_playback(self, snap_anim=False):
        self.is_playing = False
        self.instant_autoplay_timer.stop()
        self._loop_timer.stop()
        if snap_anim and self.anim_state is not None:
            self.anim_timer.stop()
            self._finish_current_anim()

    def _step_forward(self):
        self.is_playing = False
        self._loop_timer.stop()
        self._finish_if_animating()
        if self.play_step < len(self.play_tokens):
            self._push_cube_undo()
            self._enqueue_step(+1)

    def _step_backward(self):
        self.is_playing = False
        self._loop_timer.stop()
        self._finish_if_animating()
        if self.play_step > 0:
            self._push_cube_undo()
            self._enqueue_step(-1)

    def _play_forward(self):
        if not self.play_tokens:
            return
        if self.play_step >= len(self.play_tokens):
            if self._last_setup_was_inverse:
                self._apply_inverse_setup(record_undo=False)
            else:
                self._reset_cube_playback(record_undo=False)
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
            if self.loop_playback and self.play_tokens:
                self._loop_timer.start(550)
            else:
                self.is_playing = False

    def _finish_if_animating(self):
        if self.anim_state is not None:
            self.anim_timer.stop()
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

        axis, pred, cw_q, target_angle = self.nxn_cube.move_spec(
            base, mod, self.play_frame[0], self.play_frame[1]
        )
        anim_mode = self.settings.get("anim_mode", "smooth")

        if anim_mode == "instant":
            self.nxn_cube.apply_move(axis, pred, cw_q)
            self.play_step = new_step
            self._update_token_display()
            self._render_cubes()
            if self.is_playing:
                delay_ms = max(40, int(220 / max(0.2, self.play_speed)))
                self.instant_autoplay_timer.start(delay_ms)
            return

        duration = 0.34 / max(0.2, self.play_speed)
        if self.real_pace and self.play_timestamps and 0 < idx < len(self.play_timestamps):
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
            self.anim_timer.start(self.anim_state["tick_ms"])
        else:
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
    # Continuous 1-Axis Mouse Drag + Smooth Snap-on-Release
    # --------------------------------------------------------------------------

    def _on_left_press(self, x, y, width):
        self._cancel_cube_snap_anim()
        self.drag_start = (x, y)
        self.last_mouse = (x, y)
        self.drag_axis = None
        self.drag_angle = 0.0
        self.is_dragging = True
        main_cx = self.viewport.main_center_x(width, self.show_ref_cube)
        self.drag_side = "left" if x < main_cx else "right"

    def _on_mouse_drag(self, x, y):
        if not self.is_dragging:
            return
        tot_dx = x - self.drag_start[0]
        tot_dy = y - self.drag_start[1]

        if self.drag_axis is None:
            if abs(tot_dx) < 5.0 and abs(tot_dy) < 5.0:
                return
            if abs(tot_dx) >= abs(tot_dy):
                self.drag_axis = "Y"
            else:
                self.drag_axis = "X" if self.drag_side == "left" else "Z"
            self.last_mouse = (x, y)
            return

        dx = x - self.last_mouse[0]
        dy = y - self.last_mouse[1]
        self.last_mouse = (x, y)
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

    def _on_mouse_release(self):
        self.is_dragging = False
        if self.drag_axis is None:
            return
        axis = self.drag_axis
        cur_angle = self.drag_angle
        self.drag_axis = None
        self.drag_angle = 0.0
        target_angle = round(cur_angle / (math.pi / 2.0)) * (math.pi / 2.0)
        if abs(target_angle) > 1e-4:
            self._push_cube_undo()
        self._start_snap_release_anim(axis, cur_angle, target_angle)

    def _cancel_cube_snap_anim(self):
        self.snap_timer.stop()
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
        self.rot_matrix = orthonormalize_matrix(
            mat_mul(self.view_base_mat, mat_mul(rot_fn(ang), st["start_mat"]))
        )
        self._render_cubes()

        if t < 1.0:
            self.snap_timer.start(st["tick_ms"])
        else:
            self.cube_anim_state = None
            self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(st["target"]), st["start_mat"]))
            self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
            self._render_cubes()

    # --------------------------------------------------------------------------
    # Viewport Render Trigger (Delegated to CubeGLViewport)
    # --------------------------------------------------------------------------

    def _schedule_render(self):
        if not self._render_timer.isActive():
            self._render_timer.start(0)

    def _render_cubes(self):
        trans_f, trans_t = self._detect_view_faces()
        if (trans_f, trans_t) != self._last_trans_face:
            self._last_trans_face = (trans_f, trans_t)
            self._update_outputs(reset_cube=False, refresh_render=False)
        else:
            self.view_facing_lbl.setText(f"Front: {FACE_DEFS[trans_f]['name']}  |  Top: {FACE_DEFS[trans_t]['name']}")

        sc = self.get_active_scheme()
        self.viewport.set_render_state(
            main_cube=self.nxn_cube,
            ref_cube=self.ref_cube,
            rot_matrix=self.rot_matrix,
            view_base_mat=self.view_base_mat,
            orig_f=self.orig_front,
            orig_t=self.orig_top,
            trans_f=trans_f,
            trans_t=trans_t,
            projection=self.projection,
            show_labels=self.show_labels,
            show_letters=self.show_letters,
            anim_state=self.anim_state,
            skins=self.skins,
            bg_hex=sc["panel"],
            fg_hex=sc["fg"],
            pip_bg_hex=sc["bg"],
            border_hex=sc["border"],
            pref_backend=self.settings.get("render_backend", "auto"),
            show_ref_cube=self.show_ref_cube,
        )


def main():
    fmt = QSurfaceFormat()
    fmt.setDepthBufferSize(24)
    fmt.setSamples(4)
    QSurfaceFormat.setDefaultFormat(fmt)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)

    win = RubiksCubeApp()
    win.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
