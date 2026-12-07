# cube_data.py — Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 (v9.0)
# Section 1: Static Data, Constants, 15 UI Themes, 629+ Verified Algorithms, Keybinds, TPS, Help Text.
# Pure Python — zero Qt imports.

import os
import re

# ==============================================================================
# SECTION 1: cube_data (Static Data, Constants, Themes, Algorithms, Help Text)
# UI-agnostic — zero Qt imports referenced inside definitions.
# ==============================================================================

APP_NAME = "Rubik's Cube Algorithm Translator and Solve Playback Machine 9000"
APP_VERSION = "9.0"

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".rubiks_cube_tool_settings.json")

PUZZLES = ["2x2x2", "3x3x3", "4x4x4", "5x5x5", "6x6x6", "7x7x7"]

APP_MODES = [
    ("translation", "Translation Mode"),
    ("playback", "Playback Mode"),
    ("timer", "Timer / Stopwatch Mode"),
]
DEFAULT_MODE = "translation"

TPS_STEPS = [
    0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0,
    3.5, 4.0, 4.5, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0,
]
DEFAULT_TPS = 3.0
DEFAULT_TPS_INDEX = TPS_STEPS.index(DEFAULT_TPS)


def format_tps_label(tps):
    val = float(tps)
    return f"{val:.2f} TPS" if val < 1.0 else f"{val:.1f} TPS"


def nearest_tps_index(tps):
    try:
        val = float(tps)
    except Exception:
        return DEFAULT_TPS_INDEX
    return min(range(len(TPS_STEPS)), key=lambda i: abs(TPS_STEPS[i] - val))


KEYBIND_DEFS = [
    # Global / Mode Switching
    ("alg_browser",         "Open Algorithm Browser",                "global",   "Ctrl+K"),
    ("mode_translation",    "Switch to Translation Mode",            "global",   "Ctrl+1"),
    ("mode_playback",       "Switch to Playback Mode",               "global",   "Ctrl+2"),
    ("mode_timer",          "Switch to Timer / Stopwatch Mode",      "global",   "Ctrl+3"),
    ("scramble",            "Generate Random Scramble",              "global",   "Ctrl+Shift+S"),
    ("snapshot",            "Save Cube Snapshot (PNG)",              "global",   "F12"),
    ("fullscreen",          "Toggle Borderless Full Screen",         "global",   "F11"),
    ("undo",                "Undo Cube Action",                      "global",   "Ctrl+Z"),
    ("redo",                "Redo Cube Action",                      "global",   "Ctrl+Y"),
    # Playback (Translation & Playback Modes)
    ("play_pause",          "Play Forward / Pause",                  "playback", "Space"),
    ("play_back",           "Play Backward / Pause",                 "playback", "Shift+Space"),
    ("step_back",           "Step Backward One Move",                "playback", "Left"),
    ("step_fwd",            "Step Forward One Move",                 "playback", "Right"),
    ("reset_cube",          "Reset Cube to Solved",                  "playback", "R"),
    ("setup_case",          "Setup Case (Apply Inverse)",            "playback", "I"),
    ("tps_up",              "Increase Playback Speed (TPS)",         "playback", "]"),
    ("tps_down",            "Decrease Playback Speed (TPS)",         "playback", "["),
    # Timer / Stopwatch Mode
    ("timer_trigger",       "Start / Stop Timer (Hold to Ready)",    "timer",    "Space"),
    ("timer_next_scramble", "Next Random Scramble (Timer Mode)",     "timer",    "N"),
    ("timer_plus2",         "Toggle +2 Penalty on Last Solve",       "timer",    "2"),
    ("timer_dnf",           "Toggle DNF on Last Solve",              "timer",    "D"),
]
DEFAULT_KEYBINDS = {aid: seq for aid, _lbl, _scope, seq in KEYBIND_DEFS}
KEYBIND_SCOPE_LABELS = {
    "global": "Global & Mode Switching",
    "playback": "Playback (Translation & Playback Modes)",
    "timer": "Timer / Stopwatch Mode",
}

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
THREE WORKING MODES (Mode Menu)
• Translation Mode: Full 3-column workspace with live Re-oriented, Swapped L/R, and True Undo / Inverse algorithm translations as you rotate the 3D cube.
• Playback Mode: Dedicated solve & algorithm player—hides the Translated Algorithms column so the 3D cube and fine playback studio (timeline scrubber, clickable moves, TPS presets, csTimer solve picker) take center stage.
• Timer / Stopwatch Mode: WCA-style speedcubing timer with hold-to-ready start, optional 15s inspection, live 3D scramble preview cube, custom scramble loading, session history (+2 / DNF), and Best / Mean / Ao5 / Ao12 stats.

MAIN CUBE MOUSE ROTATION (1-Axis Lock + Snap on Release)
Each left-click drag on the Main Cube locks onto a single axis (X, Y, or Z), turns continuously while held, and smoothly finishes to the nearest 90° face when released:
• Drag Left / Right across the cube -> Rotates around Y-axis (horizontal spin).
• Drag Up / Down on the LEFT half -> Rotates around X-axis (tilt forward / back).
• Drag Up / Down on the RIGHT half -> Rotates around Z-axis (clockwise / counter-clockwise roll).

VIEW & WORKSPACE CONTROLS (Puzzle Card)
• Cube View... opens live-preview Projection (True Perspective / Isometric), Elevation/Yaw angles, and Reset Workspace Layout.
• Show Original Position Cube toggles the corner picture-in-picture reference cube.
• FRONT / TOP Labels and Center Letters toggle viewport overlays directly in the workspace card.
• Drag the vertical divider between the 3D Viewport and the side panels to resize your workspace (saved automatically).
• Use A- / A+ in the Translated Algorithms header to resize algorithm text (15pt default, 9pt–21pt range).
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

HELP_TRANSLATION = """
ORIGINAL POSITION vs TRANSLATED POSITION
• Original Position (shown in the top-right corner inset cube) defines the starting orientation for your Original Algorithm. Changing it updates the inset cube and recalculates translations—it does not rotate the Main Cube.
• Rotating the Main Cube selects the Translated Position (for example, turning the cube upside down or rotating to any of the 24 orientations). As Current View updates during rotation, Translated Position and Translated Algorithms update live.
• Dedicated Translated Algorithms Column (in Translation Mode):
  - Translated Position (Current View):
    1. Re-oriented (Translated Position): Exact same physical turns from the Main Cube's current Front & Top.
    2. Swapped L/R (Translated Position): Mirrors Left and Right sides in the Main Cube's view.
    3. True Undo / Inverse (Translated Position): Reverses order AND inverts every turn in the Main Cube's view.
  - Original Position:
    4. Swapped L/R (Original Position): Mirrors Left and Right sides in Original Position.
    5. True Undo / Inverse (Original Position): Reverses order AND inverts every turn in Original Position.
• Click the ▶ button next to any Translated Algorithm to switch Play Source and play it immediately.
"""

HELP_OUTPUTS = HELP_TRANSLATION  # Compatibility alias

HELP_LIBRARY_PLAYBACK = """
LIBRARY & 5-FIELD SEARCH
• Built-in Basics, OLL (with 2-Look OLL listed first), PLL (5 sets), Roux (2-Look CMLL, LSE Essentials, and 5 Full CMLL sets), and ZZ (OCLL + EPLL, ZBLL Starter, and 5 Full COLL sets) are locked references. Click 'Save Copy to Custom' to save variations.
• Click the Original Algorithm selector (or press Ctrl+K) to open the Popup Algorithm Browser with 5 simultaneous filters (Case/Name, Category, Cuber Set, Moves, and Algorithm) plus ★ Favorites.
• Generate Random Scramble lives right inside the Original Algorithm card (and inside Playback & Timer Modes), producing clean WCA-style non-redundant scrambles for 2x2x2–7x7x7.

PLAYBACK SPEED (TPS), TIMELINE & FILES
• Playback speed is measured directly in Turns Per Second (0.25 TPS to 20.0 TPS, default 3.0 TPS).
• Playback Mode adds a scrubbable timeline slider, clickable move tokens, 1-click TPS presets, and multi-solve csTimer switching.
• Real Pace plays timestamped csTimer Bluetooth solves at their actual recorded pace.
• Setup Case (Apply Inverse): Scrambles the cube to the inverse of the active algorithm so pressing Play visibly solves the case.
• File -> Load Playback File (or Drag-and-Drop) supports csTimer JSON exports plus JSON/TXT/CSV/MD move files.
• File -> Save Cube Snapshot (PNG)... exports a timestamped screenshot of the current 3D cube view.

TIMER / STOPWATCH MODE
• Hold the Timer key (Space by default) until the display turns green, then release to start; press any key to stop.
• Optional 15-second WCA Inspection tracks +2 / DNF automatically; use Load / Paste Own Scramble or Random Scramble and export your session to csTimer JSON or CSV.
"""

HELP_SKINS = """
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


def build_shortcuts_help_text(keybinds=None):
    kb = dict(DEFAULT_KEYBINDS)
    if isinstance(keybinds, dict):
        kb.update(keybinds)
    lines = [
        "CUSTOMIZABLE KEYBOARD SHORTCUTS (File -> Preferences -> Keybinds)",
        "Every shortcut below can be reassigned or cleared in File -> Preferences -> Keybinds.",
        "",
    ]
    for scope_key in ("global", "playback", "timer"):
        lines.append(KEYBIND_SCOPE_LABELS[scope_key].upper())
        for aid, label, scope, _default_seq in KEYBIND_DEFS:
            if scope != scope_key:
                continue
            seq = kb.get(aid, "").strip() or "(Unbound)"
            lines.append(f"• {seq}: {label}")
        lines.append("")
    lines.append("FIXED DIALOG & SYSTEM KEYS")
    lines.append("• Esc: Exit borderless full screen back to maximized view (or cancel timer inspection/dialog).")
    lines.append("• Down Arrow / Enter (inside Algorithm Browser): Jump from any search filter into results and load.")
    return "\n".join(lines).strip()


HELP_SHORTCUTS = build_shortcuts_help_text()

