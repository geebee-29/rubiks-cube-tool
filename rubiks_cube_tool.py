import colorsys
import csv
import ctypes
import json
import math
import os
import random
import re
import sys
import time
import tkinter as tk
from collections import deque
from tkinter import filedialog, messagebox, ttk

import numpy as np
from PIL import Image, ImageDraw, ImageTk
import ttkbootstrap as tb

# ==============================================================================
# Paths, Constants & Built-In Presets
# ==============================================================================

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".rubiks_cube_tool_settings.json")

PUZZLES = ["2x2x2", "3x3x3", "4x4x4", "5x5x5", "6x6x6", "7x7x7", "Skewb"]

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

NXN_MOVE_REGEX = re.compile(r"([2-9]?[RLUDFB]w?|[2-9]?[rludfb]|[MESxyz])(2'?|['’])?")
SKEWB_MOVE_REGEX = re.compile(r"([RLUBxyz])(['’])?")

# Color Schemes (Base + Requested Cliche Presets)
BUILTIN_SCHEMES = {
    "Classic Light": {
        "mode": "light", "bg": "#F2F4F8", "panel": "#FFFFFF", "fg": "#1B1E28",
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
        "mode": "light", "bg": "#F6F1E7", "panel": "#FFFDF8", "fg": "#29241D",
        "input_bg": "#FFFFFF", "input_fg": "#1E1A14", "border": "#D4C9B8", "accent": "#B45309",
    },
    "Mocha": {
        "mode": "dark", "bg": "#241A15", "panel": "#31241E", "fg": "#F3E6D8",
        "input_bg": "#3E2E26", "input_fg": "#FFF7EE", "border": "#6F5243", "accent": "#D49B6A",
    },
    "Desert": {
        "mode": "light", "bg": "#EFE2CE", "panel": "#F8EFE1", "fg": "#3B281B",
        "input_bg": "#FFF9F0", "input_fg": "#2B1B12", "border": "#C8A986", "accent": "#C25934",
    },
    "Wilderness": {
        "mode": "dark", "bg": "#132219", "panel": "#1B3024", "fg": "#E6EFE7",
        "input_bg": "#233C2E", "input_fg": "#F4FAF5", "border": "#456B54", "accent": "#6BCB77",
    },
    "Beach": {
        "mode": "light", "bg": "#F4ECD8", "panel": "#FAF6EA", "fg": "#10374F",
        "input_bg": "#FFFFFF", "input_fg": "#0B293C", "border": "#A8D0D6", "accent": "#0096A6",
    },
    "Sky Daydream": {
        "mode": "light", "bg": "#DFF0FC", "panel": "#F3FAFF", "fg": "#16324F",
        "input_bg": "#FFFFFF", "input_fg": "#0F243B", "border": "#9CC6E8", "accent": "#2E86DE",
    },
    "Evening": {
        "mode": "dark", "bg": "#1D172B", "panel": "#28203B", "fg": "#EFE9FA",
        "input_bg": "#33294B", "input_fg": "#FAF7FF", "border": "#5A4A80", "accent": "#F49D6E",
    },
}

# Built-in Locked Basics
BUILTIN_BASICS = [
    {"name": "Sexy Move",    "alg": "R U R' U'",            "locked": True},
    {"name": "Sune",         "alg": "R U R' U R U2 R'",     "locked": True},
    {"name": "Sledgehammer", "alg": "R' F R F'",            "locked": True},
    {"name": "Niklas",       "alg": "U R U' L' U R' U' L",  "locked": True},
]

# Built-in Locked 2-Look OLL (first) + Remaining OLLs (total 57 official cases + 2-Look Dot)
TWOLOOK_OLL = [
    {"name": "2-Look: Line (OLL 45)",            "alg": "F R U R' U' F'"},
    {"name": "2-Look: Corner / L-Shape (OLL 44)","alg": "f R U R' U' f'"},
    {"name": "2-Look: Dot (Line + Corner)",      "alg": "F R U R' U' F'\nf R U R' U' f'"},
    {"name": "OLL 27 — Sune",                    "alg": "R U R' U R U2 R'"},
    {"name": "OLL 26 — Anti-Sune",               "alg": "R U2 R' U' R U' R'"},
    {"name": "OLL 21 — H (Double Sune)",         "alg": "R U2 R' U' R U R' U' R U' R'"},
    {"name": "OLL 22 — Pi (Bruno)",              "alg": "R U2 R2 U' R2 U' R2 U2 R"},
    {"name": "OLL 25 — L (Bowtie)",              "alg": "F' r U R' U' r' F R"},
    {"name": "OLL 24 — T (Chameleon)",           "alg": "r U R' U' r' F R F'"},
    {"name": "OLL 23 — U (Headlights)",          "alg": "R2 D R' U2 R D' R' U2 R'"},
]

OLL_GROUPS = [
    ("Dot Cases (1–4, 17–20)", [
        ("OLL 1 — Runway",        "R U2 R2 F R F' U2 R' F R F'"),
        ("OLL 2 — Zamboni",       "F R U R' U' F' f R U R' U' f'"),
        ("OLL 3 — Anti-Mouse",    "f R U R' U' f' U' F R U R' U' F'"),
        ("OLL 4 — Mouse",         "f R U R' U' f' U F R U R' U' F'"),
        ("OLL 17 — Slash",        "R U R' U R' F R F' U2 R' F R F'"),
        ("OLL 18 — Crown",        "r U R' U R U2 r2 U' R U' R' U2 r"),
        ("OLL 19 — Bunny",        "M U R U R' U' M' R' F R F'"),
        ("OLL 20 — X-Checkers",   "r U R' U' M2 U R U' R' U' M'"),
    ]),
    ("T, C & W Shapes", [
        ("OLL 33 — T Key",        "R U R' U' R' F R F'"),
        ("OLL 45 — T Suit Up",    "F R U R' U' F'"),
        ("OLL 34 — C City",       "R U R2 U' R' F R U R U' F'"),
        ("OLL 46 — C Seesaw",     "R' U' R' F R F' U R"),
        ("OLL 36 — W Sea Weed",   "L' U' L U' L' U L U L F' L' F"),
        ("OLL 38 — W Mario",      "R U R' U R U' R' U' R' F R F'"),
    ]),
    ("Squares & Lightning", [
        ("OLL 5 — Lefty Square",  "l' U2 L U L' U l"),
        ("OLL 6 — Righty Square", "r U2 R' U' R U' r'"),
        ("OLL 7 — Wide Sune",     "r U R' U R U2 r'"),
        ("OLL 8 — Left Wide Sune","l' U' L U' L' U2 l"),
        ("OLL 11 — Downstairs",   "r U R' U R' F R F' R U2 r'"),
        ("OLL 12 — Upstairs",     "M' R' U' R U' R' U2 R U' M"),
        ("OLL 39 — Fung",         "L F' L' U' L U F U' L'"),
        ("OLL 40 — Anti-Fung",    "R' F R U R' U' F' U R"),
    ]),
    ("Fish & Knight Shapes", [
        ("OLL 9 — Kite",          "R U R' U' R' F R2 U R' U' F'"),
        ("OLL 10 — Anti-Kite",    "R U R' U R' F R F' R U2 R'"),
        ("OLL 35 — Fish Salad",   "R U2 R2 F R F' R U2 R'"),
        ("OLL 37 — Mounted Fish", "F R' F' R U R U' R'"),
        ("OLL 13 — Gun",          "r U' r' U' r U r' F' U F"),
        ("OLL 14 — Anti-Gun",     "R' F R U R' F' R F U' F'"),
        ("OLL 15 — Squeegee",     "r' U' r R' U' R U r' U r"),
        ("OLL 16 — Anti-Squeegee","r U r' R U R' U' r U' r'"),
    ]),
    ("P & Awkward Shapes", [
        ("OLL 31 — Couch",        "R' U' F U R U' R' F' R"),
        ("OLL 32 — Anti-Couch",   "S R U R' U' R' F R f'"),
        ("OLL 43 — Anti-P",       "f' L' U' L U f"),
        ("OLL 44 — P Shape",      "f R U R' U' f'"),
        ("OLL 29 — Awkward 1",    "M U R U R' U' R' F R F' M'"),
        ("OLL 30 — Awkward 2",    "F U R U2 R' U' R U2 R' U' F'"),
        ("OLL 41 — Awkward 3",    "R U R' U R U2 R' F R U R' U' F'"),
        ("OLL 42 — Awkward 4",    "R' U' R U' R' U2 R F R U R' U' F'"),
    ]),
    ("Line & L Shapes", [
        ("OLL 51 — Bottlecap",    "f R U R' U' R U R' U' f'"),
        ("OLL 52 — Rice Cooker",  "R' F' U' F U' R U R' U R"),
        ("OLL 55 — Highway",      "R U2 R2 U' R U' R' U2 F R F'"),
        ("OLL 56 — Streetlights", "r' U' r U' R' U R U' R' U R r' U r"),
        ("OLL 47 — Anti-Breakneck","F' L' U' L U L' U' L U F"),
        ("OLL 48 — Breakneck",    "F R U R' U' R U R' U' F'"),
        ("OLL 49 — Right Squeezy","r U' r2 U r2 U r2 U' r"),
        ("OLL 50 — Left Squeezy", "r' U r2 U' r2 U' r2 U r'"),
        ("OLL 53 — Frying Pan",   "r' U' R U' R' U R U' R' U2 r"),
        ("OLL 54 — Anti-Frying Pan","r U R' U R U' R' U R U2 r'"),
    ]),
    ("All Corners Oriented", [
        ("OLL 28 — Stealth",      "r U R' U' M U R U' R'"),
        ("OLL 57 — Mummy (H-EO)", "R U R' U' M' U R U' r'"),
    ]),
]

# Built-in Locked PLL (21) — T, Y, Ua, Ub, H, Z first, then logical order
BUILTIN_PLLS = [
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
]


# ==============================================================================
# 3D Vector & Color Math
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

def vec_norm(v):
    m = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / m, v[1] / m, v[2] / m) if m > 1e-9 else (0.0, 0.0, 1.0)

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

def rotate_skewb_120_int(v, corner_axis, cw_thirds):
    """Exact integer 120-deg rotation around diagonal corner_axis in {(±1,±1,±1)}."""
    u = (corner_axis[0] / math.sqrt(3.0), corner_axis[1] / math.sqrt(3.0), corner_axis[2] / math.sqrt(3.0))
    angle = (-2.0 * math.pi / 3.0) * cw_thirds
    r = rotate_axis_angle(v, u, angle)
    return (int(round(r[0])), int(round(r[1])), int(round(r[2])))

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

def compute_perspective_coeffs(dst_pts, src_pts):
    """Solve 8x8 linear system for PIL Image.Transform.PERSPECTIVE (dst -> src)."""
    matrix = []
    rhs = []
    for (x, y), (u, v) in zip(dst_pts, src_pts):
        matrix.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        rhs.append(u)
        matrix.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        rhs.append(v)
    A = np.array(matrix, dtype=np.float64)
    B = np.array(rhs, dtype=np.float64)
    return np.linalg.solve(A, B).tolist()

def set_windows_titlebar_dark(window, is_dark):
    if sys.platform != "win32":
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        val = ctypes.c_int(1 if is_dark else 0)
        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20 (Win11 / Win10 2004+), fallback 19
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
    """Split optional numeric layer prefix (e.g. '2Rw' -> ('2', 'Rw'), 'R' -> ('', 'R'))."""
    if base and base[0].isdigit():
        return base[0], base[1:]
    return "", base


def parse_algorithm_line(text, puzzle="3x3x3"):
    regex = SKEWB_MOVE_REGEX if puzzle == "Skewb" else NXN_MOVE_REGEX
    tokens = []
    pos = 0
    invalid = []
    n = int(puzzle[0]) if puzzle != "Skewb" else 3

    for match in regex.finditer(text):
        gap = text[pos:match.start()].strip()
        if gap:
            invalid.append(gap)
        base = match.group(1)
        mod = match.group(2) or ""
        if mod == "’":
            mod = "'"
        elif mod == "2'":
            mod = "2"

        if puzzle != "Skewb":
            prefix, core = split_move_prefix(base)
            if prefix and int(prefix) >= n:
                invalid.append(f"{base}{mod}")
                pos = match.end()
                continue
            if n % 2 == 0 and core in ("M", "E", "S"):
                invalid.append(f"{base}{mod}")
                pos = match.end()
                continue
        tokens.append((base, mod))
        pos = match.end()

    tail = text[pos:].strip()
    if tail:
        invalid.append(tail)
    return tokens, invalid


def parse_algorithm_multiline(text, puzzle="3x3x3"):
    lines = text.splitlines() if text else []
    parsed_lines = []
    all_invalid = []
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


def reorient_tokens(tokens, front_face, top_face, puzzle="3x3x3"):
    v_F = FACE_DEFS[front_face]["normal"]
    v_U = FACE_DEFS[top_face]["normal"]
    v_R = vec_cross(v_U, v_F)

    new_basis = {
        "R": v_R, "L": vec_scale(v_R, -1),
        "U": v_U, "D": vec_scale(v_U, -1),
        "F": v_F, "B": vec_scale(v_F, -1),
    }

    def find_new_face(axis_orig):
        for face, vec in new_basis.items():
            if vec == axis_orig:
                return face
        return None

    if puzzle == "Skewb":
        # Map Skewb corner moves under orientation change if cube rotation maps corners
        # Fixed corner in orig frame is (+1, +1, +1)
        out = []
        for base, mod in tokens:
            if base in ("x", "y", "z"):
                axis_orig = MOVE_AXIS_ORIG[base]
                nf = find_new_face(axis_orig)
                if nf in ("R", "L"):
                    m2, flip = ("x", nf == "L")
                elif nf in ("U", "D"):
                    m2, flip = ("y", nf == "D")
                else:
                    m2, flip = ("z", nf == "B")
                out.append((m2, invert_modifier(mod) if flip else mod))
            else:
                out.append((base, mod))
        return out

    out = []
    for base, mod in tokens:
        prefix, core = split_move_prefix(base)
        axis_orig = MOVE_AXIS_ORIG[core]
        new_face = find_new_face(axis_orig)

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


def mirror_left_right_tokens(tokens, puzzle="3x3x3"):
    if puzzle == "Skewb":
        swap_skewb = {
            "R": ("L", True), "L": ("R", True),
            "U": ("U", True), "B": ("B", True),
            "x": ("x", False), "y": ("y", True), "z": ("z", True),
        }
        return [
            (swap_skewb[b][0], invert_modifier(m) if swap_skewb[b][1] else m)
            for b, m in tokens
        ]

    swap_map = {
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
    out = []
    for base, mod in tokens:
        prefix, core = split_move_prefix(base)
        new_core, flip = swap_map[core]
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
# NxN Cube & Skewb 3D State Engines
# ==============================================================================

class NxNCubeState:
    """Arbitrary NxNxN outer-shell cubie model with UV texture coords per sticker."""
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
        # Integer grid coords scaled by 2 so centers are integer even for even N:
        # coord_vals = [-(n-1), -(n-3), ..., (n-1)]
        coords = [-(n - 1) + 2 * i for i in range(n)]
        max_c = n - 1
        normal_to_face = {FACE_DEFS[f]["normal"]: f for f in FACE_ORDER}

        for ix in coords:
            for iy in coords:
                for iz in coords:
                    if abs(ix) != max_c and abs(iy) != max_c and abs(iz) != max_c:
                        continue  # skip invisible interior core
                    stickers = {}
                    for norm, fkey in normal_to_face.items():
                        if (ix * norm[0] + iy * norm[1] + iz * norm[2]) == max_c:
                            u_vec, v_vec = CUBIE_BASIS[norm]
                            # Local grid (col, row) in 0..n-1 on the original face
                            lu = ix * u_vec[0] + iy * u_vec[1] + iz * u_vec[2]
                            lv = ix * v_vec[0] + iy * v_vec[1] + iz * v_vec[2]
                            col = (lu + max_c) // 2
                            row = (max_c - lv) // 2  # top=0..bottom=n-1 for image coords
                            is_center = (n % 2 == 1) and (abs(ix) + abs(iy) + abs(iz) == max_c)
                            stickers[norm] = {
                                "orig_face": fkey,
                                "color": FACE_DEFS[fkey]["color"],
                                "letter": fkey if is_center else None,
                                "col": col,
                                "row": row,
                                "rot_steps": 0,  # 0..3 CW 90-deg image orientation steps
                            }
                    self.cubies.append({"pos": (ix, iy, iz), "stickers": stickers})

    def move_spec(self, base, mod, frame_front, frame_top):
        n = self.n
        max_c = n - 1
        prefix, core = split_move_prefix(base)

        v_F = FACE_DEFS[frame_front]["normal"]
        v_U = FACE_DEFS[frame_top]["normal"]
        v_R = vec_cross(v_U, v_F)
        axes = {
            "R": v_R, "L": vec_scale(v_R, -1),
            "U": v_U, "D": vec_scale(v_U, -1),
            "F": v_F, "B": vec_scale(v_F, -1),
        }

        if core in ("R", "L", "U", "D", "F", "B"):
            axis = axes[core]
            if not prefix:
                target = max_c
                pred = lambda pos, ax=axis, t=target: vec_dot(pos, ax) == t
            else:
                depth = int(prefix)  # 1-indexed from outer face: 2R = second layer
                target = max_c - 2 * (depth - 1)
                pred = lambda pos, ax=axis, t=target: vec_dot(pos, ax) == t
        elif core in ("r", "l", "u", "d", "f", "b") or core in ("Rw", "Lw", "Uw", "Dw", "Fw", "Bw"):
            face_ch = core[0].upper()
            axis = axes[face_ch]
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
                    # Track sticker texture 2D rotation steps when rotating around a face normal
                    old_u, old_v = CUBIE_BASIS[norm]
                    rot_u = rotate_int_90(old_u, axis, cw_quarters)
                    new_u, new_v = CUBIE_BASIS[new_norm]
                    # Compare rot_u against new_u, new_v to find CW quarter turns of UV frame
                    d_u = vec_dot(rot_u, new_u)
                    d_v = vec_dot(rot_u, new_v)
                    if d_u == 1:
                        delta_rot = 0
                    elif d_v == -1:
                        delta_rot = 1  # rotated 90 deg CW in screen UV
                    elif d_u == -1:
                        delta_rot = 2
                    else:
                        delta_rot = 3
                    st_copy = dict(st)
                    st_copy["rot_steps"] = (st["rot_steps"] + delta_rot) % 4
                    new_stickers[new_norm] = st_copy
                c["stickers"] = new_stickers


class SkewbState:
    """
    30-sticker Skewb model (6 face center diamonds + 24 corner triangles).
    Each sticker stores its current face normal, its 3 or 4 3D vertices on [-1,1]^3,
    original texture UV coordinates, and centroid for half-cube diagonal slicing.
    """
    def __init__(self):
        self.pieces = []
        self.reset()

    def reset(self):
        self.pieces = []
        for fkey in FACE_ORDER:
            fdef = FACE_DEFS[fkey]
            n = fdef["normal"]
            u, v = CUBIE_BASIS[n]
            color = fdef["color"]

            def to3d(lu, lv):
                return (
                    n[0] + u[0] * lu + v[0] * lv,
                    n[1] + u[1] * lu + v[1] * lv,
                    n[2] + u[2] * lu + v[2] * lv,
                )

            # 1) Center diamond
            d_verts_2d = [(0.0, -1.0), (1.0, 0.0), (0.0, 1.0), (-1.0, 0.0)]
            d_uvs = [((lu + 1.0) * 0.5, (1.0 - lv) * 0.5) for lu, lv in d_verts_2d]
            self.pieces.append({
                "kind": "center",
                "orig_face": fkey,
                "color": color,
                "letter": fkey,
                "normal": n,
                "centroid": n,
                "verts_3d": [to3d(lu, lv) for lu, lv in d_verts_2d],
                "uvs": d_uvs,
            })

            # 2) 4 Corner triangles
            tris = [
                [(0.0, 1.0),  (1.0, 1.0),  (1.0, 0.0)],
                [(1.0, 0.0),  (1.0, -1.0), (0.0, -1.0)],
                [(0.0, -1.0), (-1.0, -1.0),(-1.0, 0.0)],
                [(-1.0, 0.0), (-1.0, 1.0), (0.0, 1.0)],
            ]
            for tri in tris:
                v3 = [to3d(lu, lv) for lu, lv in tri]
                cx = sum(p[0] for p in v3) / 3.0
                cy = sum(p[1] for p in v3) / 3.0
                cz = sum(p[2] for p in v3) / 3.0
                self.pieces.append({
                    "kind": "corner",
                    "orig_face": fkey,
                    "color": color,
                    "letter": None,
                    "normal": n,
                    "centroid": (cx, cy, cz),
                    "verts_3d": v3,
                    "uvs": [((lu + 1.0) * 0.5, (1.0 - lv) * 0.5) for lu, lv in tri],
                })

    def move_spec(self, base, mod, frame_front, frame_top):
        v_F = FACE_DEFS[frame_front]["normal"]
        v_U = FACE_DEFS[frame_top]["normal"]
        v_R = vec_cross(v_U, v_F)

        if base in ("x", "y", "z"):
            axis = v_R if base == "x" else (v_U if base == "y" else v_F)
            pred = lambda p: True
            if mod == "":
                cw_q, angle = 1, -math.pi / 2.0
            elif mod == "'":
                cw_q, angle = -1, math.pi / 2.0
            else:
                cw_q, angle = 2, -math.pi
            return ("rot", axis, pred, cw_q, angle)

        # WCA Fixed-Corner Notation (Fixed = +R +U +F)
        corner_map = {
            "R": vec_add(v_R, vec_add(vec_scale(v_U, -1), vec_scale(v_F, -1))),
            "U": vec_add(vec_scale(v_R, -1), vec_add(v_U, vec_scale(v_F, -1))),
            "L": vec_add(vec_scale(v_R, -1), vec_add(vec_scale(v_U, -1), v_F)),
            "B": vec_add(vec_scale(v_R, -1), vec_add(vec_scale(v_U, -1), vec_scale(v_F, -1))),
        }
        c_int = corner_map.get(base, corner_map["R"])
        axis_unit = vec_norm(c_int)
        pred = lambda p, c=c_int: vec_dot(p["centroid"], c) > 0
        cw_thirds = -1 if mod == "'" else 1
        angle = (-2.0 * math.pi / 3.0) * cw_thirds
        return ("skewb", c_int, axis_unit, pred, cw_thirds, angle)

    def apply_move_spec(self, spec):
        if spec[0] == "rot":
            _, axis, pred, cw_q, _ = spec
            for p in self.pieces:
                p["normal"] = rotate_int_90(p["normal"], axis, cw_q)
                p["centroid"] = tuple(rotate_axis_angle(p["centroid"], axis, -math.pi / 2.0 * cw_q))
                p["verts_3d"] = [rotate_int_90(v, axis, cw_q) for v in p["verts_3d"]]
        else:
            _, c_int, axis_unit, pred, cw_thirds, _ = spec
            for p in self.pieces:
                if pred(p):
                    p["normal"] = rotate_skewb_120_int(p["normal"], c_int, cw_thirds)
                    p["centroid"] = rotate_axis_angle(p["centroid"], axis_unit, (-2.0 * math.pi / 3.0) * cw_thirds)
                    p["verts_3d"] = [rotate_skewb_120_int(v, c_int, cw_thirds) for v in p["verts_3d"]]


# ==============================================================================
# Skin Manager (1024x1024 Static Images & Animated GIFs via Pillow)
# ==============================================================================

class SkinManager:
    def __init__(self):
        self.faces = {
            f: {
                "path": "",
                "mode": "Picture Cube",   # "Picture Cube" or "Repeat Sticker"
                "gaps": "inherit",        # "inherit", "gapped", "seamless"
                "frames": [],             # list of PIL.Image RGBA
                "delays": [],             # ms per frame
                "is_animated": False,
                "frame_idx": 0,
                "next_tick": 0.0,
            }
            for f in SKIN_FACE_ORDER
        }
        self.global_gaps = "gapped"       # "gapped" or "seamless"
        self.crop_mode = "crop"           # "crop" (center-square) or "stretch"
        self.static_res = 1024
        self.gif_res = 512

    def has_any_skin(self):
        return any(bool(self.faces[f]["frames"]) for f in SKIN_FACE_ORDER)

    def has_animated_skin(self):
        return any(self.faces[f]["is_animated"] for f in SKIN_FACE_ORDER)

    def face_is_seamless(self, fkey):
        g = self.faces[fkey]["gaps"]
        if g == "seamless":
            return True
        if g == "gapped":
            return False
        return self.global_gaps == "seamless"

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
        if not path or not os.path.exists(path):
            self.clear_face(fkey)
            return False, "File not found."
        try:
            with Image.open(path) as im:
                n_frames = getattr(im, "n_frames", 1)
                is_anim = n_frames > 1
                target_res = self.gif_res if is_anim else self.static_res
                frames = []
                delays = []
                # Cap extreme GIFs cleanly at 180 frames for memory safety
                max_frames = min(n_frames, 180) if is_anim else 1
                for i in range(max_frames):
                    im.seek(i)
                    frames.append(self._prepare_frame(im, target_res))
                    d = im.info.get("duration", 60)
                    delays.append(max(30, int(d) if d else 60))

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
        info = self.faces[fkey]
        info["path"] = ""
        info["frames"] = []
        info["delays"] = []
        info["is_animated"] = False
        info["frame_idx"] = 0

    def reload_all(self):
        for f in SKIN_FACE_ORDER:
            p = self.faces[f]["path"]
            if p:
                self.load_face_file(f, p)

    def load_from_folder(self, folder):
        exts = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp")
        files = {
            os.path.splitext(fn)[0].lower(): os.path.join(folder, fn)
            for fn in os.listdir(folder)
            if os.path.splitext(fn)[1].lower() in exts
        }
        loaded = []
        missing = []
        for fkey in SKIN_FACE_ORDER:
            name_low = FACE_DEFS[fkey]["label"].lower()
            if name_low in files:
                ok, _ = self.load_face_file(fkey, files[name_low])
                if ok:
                    loaded.append(FACE_DEFS[fkey]["label"])
                else:
                    missing.append(FACE_DEFS[fkey]["label"])
            else:
                missing.append(FACE_DEFS[fkey]["label"])
        return loaded, missing

    def advance_animations(self, now):
        changed = False
        for f in SKIN_FACE_ORDER:
            info = self.faces[f]
            if info["is_animated"] and now >= info["next_tick"]:
                info["frame_idx"] = (info["frame_idx"] + 1) % len(info["frames"])
                delay = info["delays"][info["frame_idx"]] / 1000.0
                info["next_tick"] = now + delay
                changed = True
        return changed

    def get_active_image(self, fkey):
        info = self.faces[fkey]
        if not info["frames"]:
            return None
        return info["frames"][info["frame_idx"] % len(info["frames"])]


# ==============================================================================
# Interactive HSV / RGB / HEX Color Picker Dialog
# ==============================================================================

class ColorPickerDialog(tk.Toplevel):
    def __init__(self, parent, initial_hex="#FFFFFF", title="Pick Color", theme_dict=None):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result = None

        r, g, b = hex_to_rgb(initial_hex)
        h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        self.h = h
        self.s = s
        self.v = v
        self._syncing = False

        bg = theme_dict["panel"] if theme_dict else "#F4F4F4"
        fg = theme_dict["fg"] if theme_dict else "#111111"
        self.configure(bg=bg)

        main = ttk.Frame(self, padding=12)
        main.pack(fill=tk.BOTH, expand=True)

        top = ttk.Frame(main)
        top.pack(fill=tk.X)

        # Left: 200x200 Saturation/Value square + Hue bar
        self.sv_size = 200
        self.sv_canvas = tk.Canvas(top, width=self.sv_size, height=self.sv_size, bd=1, relief=tk.SOLID, highlightthickness=0)
        self.sv_canvas.pack(side=tk.LEFT)
        self.sv_canvas.bind("<Button-1>", self._on_sv_click)
        self.sv_canvas.bind("<B1-Motion>", self._on_sv_click)

        self.hue_w = 24
        self.hue_canvas = tk.Canvas(top, width=self.hue_w, height=self.sv_size, bd=1, relief=tk.SOLID, highlightthickness=0)
        self.hue_canvas.pack(side=tk.LEFT, padx=(8, 12))
        self.hue_canvas.bind("<Button-1>", self._on_hue_click)
        self.hue_canvas.bind("<B1-Motion>", self._on_hue_click)

        # Right: RGB / HSV / HEX manual inputs
        ctrl = ttk.Frame(top)
        ctrl.pack(side=tk.LEFT, fill=tk.Y)

        self.r_var = tk.StringVar()
        self.g_var = tk.StringVar()
        self.b_var = tk.StringVar()
        self.hv_var = tk.StringVar()
        self.sv_var = tk.StringVar()
        self.vv_var = tk.StringVar()
        self.hex_var = tk.StringVar()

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
            ttk.Label(ctrl, text=lbl, width=10).grid(row=idx, column=0, sticky="w", pady=2)
            ent = ttk.Entry(ctrl, textvariable=var, width=10, font=("Consolas", 10))
            ent.grid(row=idx, column=1, sticky="w", pady=2)
            ent.bind("<Return>", lambda _e, k=kind: self._from_manual(k))
            ent.bind("<FocusOut>", lambda _e, k=kind: self._from_manual(k))

        self.swatch = tk.Canvas(ctrl, width=130, height=34, bd=1, relief=tk.SOLID, highlightthickness=0)
        self.swatch.grid(row=len(fields), column=0, columnspan=2, pady=(8, 0), sticky="ew")

        btns = ttk.Frame(main)
        btns.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(btns, text="Cancel", command=self.destroy).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btns, text="Apply Color", command=self._on_ok).pack(side=tk.RIGHT)

        self._draw_hue_bar()
        self._refresh_all()

    def _draw_hue_bar(self):
        arr = np.zeros((self.sv_size, self.hue_w, 3), dtype=np.uint8)
        for y in range(self.sv_size):
            hue = y / max(1, self.sv_size - 1)
            rgb = colorsys.hsv_to_rgb(hue, 1.0, 1.0)
            arr[y, :, :] = [int(c * 255) for c in rgb]
        self._hue_img = ImageTk.PhotoImage(Image.fromarray(arr))
        self.hue_canvas.create_image(0, 0, anchor="nw", image=self._hue_img)

    def _draw_sv_square(self):
        n = self.sv_size
        xs = np.linspace(0.0, 1.0, n)[None, :]
        ys = np.linspace(1.0, 0.0, n)[:, None]
        hr, hg, hb = colorsys.hsv_to_rgb(self.h, 1.0, 1.0)
        base = np.array([hr, hg, hb], dtype=np.float32)
        white = np.ones((1, 1, 3), dtype=np.float32)
        col = white * (1.0 - xs[..., None]) + base * xs[..., None]
        col = col * ys[..., None]
        arr = np.clip(col * 255.0, 0, 255).astype(np.uint8)
        self._sv_img = ImageTk.PhotoImage(Image.fromarray(arr))
        self.sv_canvas.delete("all")
        self.sv_canvas.create_image(0, 0, anchor="nw", image=self._sv_img)
        cx = int(self.s * (n - 1))
        cy = int((1.0 - self.v) * (n - 1))
        ring = "#FFFFFF" if self.v < 0.55 else "#000000"
        self.sv_canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, outline=ring, width=2)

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
        self.swatch.configure(bg=hx)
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
                hx = self.hex_var.get().strip()
                if not hx.startswith("#"):
                    hx = "#" + hx
                if len(hx) in (4, 7):
                    r, g, b = hex_to_rgb(hx)
                    self.h, self.s, self.v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            self._refresh_all()
        except Exception:
            pass

    def _on_ok(self):
        self.result = self.hex_var.get()
        self.destroy()


# ==============================================================================
# csTimer & Playback File Loader Dialog
# ==============================================================================

def extract_cstimer_solves(data):
    """Parse csTimer JSON export dict into a flat list of solves."""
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
            bt_moves = ""
            bt_times = []
            if isinstance(bt_raw, list) and bt_raw:
                bt_raw_str = str(bt_raw[0])
                bt_moves, bt_times = parse_cstimer_bt_moves(bt_raw_str)
            elif isinstance(bt_raw, str):
                bt_moves, bt_times = parse_cstimer_bt_moves(bt_raw)

            penalty, ms = (time_info[0], time_info[1]) if isinstance(time_info, list) and len(time_info) >= 2 else (0, 0)
            if penalty == -1:
                time_str = "DNF"
            else:
                sec = ms / 1000.0
                time_str = f"{sec:.2f}s" + ("+" if penalty == 2000 else "")
            solves.append({
                "session": sess_key,
                "num": idx,
                "time_str": time_str,
                "scramble": scramble,
                "comment": comment,
                "solution": bt_moves,
                "timestamps": bt_times,
            })
    return solves


def parse_cstimer_bt_moves(raw_str):
    """Strip csTimer Bluetooth @ms timestamps (e.g. 'R@0 U@150') -> (clean_alg, timestamps_ms)."""
    moves = []
    times = []
    for part in raw_str.strip().split():
        if "@" in part:
            mv, ts = part.split("@", 1)
            if MOVE_REGEX_ANY(mv):
                moves.append(mv)
                try:
                    times.append(int(ts))
                except ValueError:
                    times.append(0)
        else:
            if MOVE_REGEX_ANY(part):
                moves.append(part)
                times.append(0)
    return " ".join(moves), times

def MOVE_REGEX_ANY(tok):
    return bool(NXN_MOVE_REGEX.fullmatch(tok) or SKEWB_MOVE_REGEX.fullmatch(tok))


class CsTimerSolveDialog(tk.Toplevel):
    def __init__(self, parent, solves):
        super().__init__(parent)
        self.title("Load Solve / Scramble from csTimer JSON")
        self.geometry("760x480")
        self.transient(parent)
        self.grab_set()
        self.solves = solves
        self.result = None

        main = ttk.Frame(self, padding=10)
        main.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            main,
            text="Select a csTimer solve. If Bluetooth move data is present, the scramble is applied first and the solve plays back.",
            wraplength=720,
        ).pack(anchor="w", pady=(0, 6))

        cols = ("session", "num", "time", "bt", "scramble")
        self.tree = ttk.Treeview(main, columns=cols, show="headings", height=13)
        self.tree.heading("session", text="Session")
        self.tree.heading("num", text="#")
        self.tree.heading("time", text="Time")
        self.tree.heading("bt", text="Bluetooth Moves?")
        self.tree.heading("scramble", text="Scramble")
        self.tree.column("session", width=85)
        self.tree.column("num", width=45, anchor="center")
        self.tree.column("time", width=75, anchor="e")
        self.tree.column("bt", width=115, anchor="center")
        self.tree.column("scramble", width=400)
        self.tree.pack(fill=tk.BOTH, expand=True)

        for i, s in enumerate(solves):
            has_bt = f"Yes ({len(s['solution'].split())} moves)" if s["solution"] else "Scramble Only"
            self.tree.insert("", tk.END, iid=str(i), values=(s["session"], s["num"], s["time_str"], has_bt, s["scramble"]))
        if solves:
            self.tree.selection_set("0")

        # Optional manual Bluetooth / solution override box
        bt_box = ttk.LabelFrame(main, text="Optional: Paste / Override Bluetooth Solve Moves (with or without @ms)", padding=6)
        bt_box.pack(fill=tk.X, pady=(8, 6))
        self.bt_entry = ttk.Entry(bt_box, font=("Consolas", 9))
        self.bt_entry.pack(fill=tk.X)

        self.mode_var = tk.StringVar(value="solve")
        mode_row = ttk.Frame(main)
        mode_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Radiobutton(mode_row, text="Apply Scramble & Play Solution (if present)", variable=self.mode_var, value="solve").pack(side=tk.LEFT, padx=(0, 12))
        ttk.Radiobutton(mode_row, text="Play Scramble Only (from Solved)", variable=self.mode_var, value="scramble_only").pack(side=tk.LEFT)

        btns = ttk.Frame(main)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Cancel", command=self.destroy).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btns, text="Load into Playback", command=self._on_load).pack(side=tk.RIGHT)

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
# Preferences Window (Files, Appearance/Schemes/Color Picker, Skins)
# ==============================================================================

class PreferencesDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.title("Preferences")
        self.geometry("760x600")
        self.transient(parent)
        self.grab_set()
        self.app = app

        nb = ttk.Notebook(self, padding=8)
        nb.pack(fill=tk.BOTH, expand=True)

        self.tab_files = ttk.Frame(nb, padding=10)
        self.tab_theme = ttk.Frame(nb, padding=10)
        self.tab_skins = ttk.Frame(nb, padding=10)
        nb.add(self.tab_files, text="Files & Storage")
        nb.add(self.tab_theme, text="Appearance & Color Schemes")
        nb.add(self.tab_skins, text="Cube Skins & GIFs")

        self._build_files_tab()
        self._build_theme_tab()
        self._build_skins_tab()

        bottom = ttk.Frame(self, padding=(10, 0, 10, 10))
        bottom.pack(fill=tk.X)
        ttk.Button(bottom, text="Close", command=self.destroy).pack(side=tk.RIGHT)

    # --- Tab 1: Files & Storage ---
    def _build_files_tab(self):
        f = self.tab_files
        ttk.Label(f, text="Saved Algorithms Folder:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        dir_row = ttk.Frame(f)
        dir_row.pack(fill=tk.X, pady=(4, 12))
        self.dir_var = tk.StringVar(value=self.app.settings["alg_dir"])
        ttk.Entry(dir_row, textvariable=self.dir_var, state="readonly").pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(dir_row, text="Browse Folder...", command=self._choose_alg_dir).pack(side=tk.RIGHT, padx=(6, 0))

        ttk.Label(f, text="Default Algorithm Library File Format:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        self.fmt_var = tk.StringVar(value=self.app.settings["alg_format"])
        fmts = [
            ("JSON (.json) — Recommended (preserves categories & multiline)", "json"),
            ("Plain Text (.txt) — Human-readable blocks", "txt"),
            ("CSV (.csv) — Excel / Google Sheets compatible", "csv"),
            ("Markdown (.md) — Formatted notes", "md"),
        ]
        for label, val in fmts:
            ttk.Radiobutton(f, text=label, variable=self.fmt_var, value=val, command=self._save_file_prefs).pack(anchor="w", pady=2)

        ttk.Separator(f, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=12)
        ttk.Label(f, text="Performance & Viewport Options:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        self.auto_hide_rear_var = tk.BooleanVar(value=self.app.settings["auto_hide_rear_big_gif"])
        ttk.Checkbutton(
            f,
            text="Auto-hide Rear View on 5x5–7x7 cubes when Animated GIF skins are active",
            variable=self.auto_hide_rear_var,
            command=self._save_file_prefs,
        ).pack(anchor="w", pady=4)

        self.file_note_var = tk.StringVar(value=f"Active library path: {self.app.get_library_filepath()}")
        ttk.Label(f, textvariable=self.file_note_var, foreground="#666", wraplength=680).pack(anchor="w", pady=(10, 0))

    def _choose_alg_dir(self):
        d = filedialog.askdirectory(initialdir=self.dir_var.get(), title="Select Saved Algorithms Folder")
        if d:
            self.dir_var.set(d)
            self._save_file_prefs()

    def _save_file_prefs(self):
        self.app.settings["alg_dir"] = self.dir_var.get()
        self.app.settings["alg_format"] = self.fmt_var.get()
        self.app.settings["auto_hide_rear_big_gif"] = self.auto_hide_rear_var.get()
        self.app.save_settings()
        self.app.save_custom_library()
        self.file_note_var.set(f"Active library path: {self.app.get_library_filepath()}")

    # --- Tab 2: Appearance & Color Schemes ---
    def _build_theme_tab(self):
        t = self.tab_theme
        all_names = self.app.all_scheme_names()

        mode_box = ttk.LabelFrame(t, text="Ctrl+D Light / Dark Mode Assignments", padding=8)
        mode_box.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(mode_box, text="Light Mode Scheme:").grid(row=0, column=0, sticky="w")
        self.light_combo = ttk.Combobox(mode_box, values=all_names, state="readonly", width=26)
        self.light_combo.set(self.app.settings["light_scheme"])
        self.light_combo.grid(row=0, column=1, padx=8, pady=2)
        self.light_combo.bind("<<ComboboxSelected>>", self._on_mode_scheme_changed)

        ttk.Label(mode_box, text="Dark Mode Scheme:").grid(row=1, column=0, sticky="w")
        self.dark_combo = ttk.Combobox(mode_box, values=all_names, state="readonly", width=26)
        self.dark_combo.set(self.app.settings["dark_scheme"])
        self.dark_combo.grid(row=1, column=1, padx=8, pady=2)
        self.dark_combo.bind("<<ComboboxSelected>>", self._on_mode_scheme_changed)

        ttk.Button(mode_box, text="Toggle Light/Dark Now (Ctrl+D)", command=self.app.toggle_light_dark).grid(row=0, column=2, rowspan=2, padx=8)
        ttk.Button(mode_box, text="Reset Safe Defaults", command=self._reset_safe_schemes).grid(row=0, column=3, rowspan=2)

        # Interactive Scheme Editor
        ed_box = ttk.LabelFrame(t, text="Interactive Color Scheme Editor", padding=8)
        ed_box.pack(fill=tk.BOTH, expand=True)

        top_ed = ttk.Frame(ed_box)
        top_ed.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(top_ed, text="Base / Edit Scheme:").pack(side=tk.LEFT)
        self.edit_scheme_combo = ttk.Combobox(top_ed, values=all_names, state="readonly", width=24)
        self.edit_scheme_combo.set(self.app.current_scheme_name())
        self.edit_scheme_combo.pack(side=tk.LEFT, padx=6)
        self.edit_scheme_combo.bind("<<ComboboxSelected>>", self._load_scheme_into_editor)

        ttk.Button(top_ed, text="Preview Live", command=self._preview_editor_scheme).pack(side=tk.LEFT, padx=4)
        ttk.Button(top_ed, text="Delete Custom", command=self._delete_custom_scheme).pack(side=tk.RIGHT)

        self.ed_colors = {}
        self.ed_swatches = {}
        color_keys = [
            ("bg",       "Window Background"),
            ("panel",    "Panel / Box Surface"),
            ("fg",       "Main Text Color"),
            ("input_bg", "Text Field Background"),
            ("input_fg", "Text Field Text"),
            ("border",   "Borders & Dividers"),
            ("accent",   "Accent / Highlight"),
        ]
        grid = ttk.Frame(ed_box)
        grid.pack(fill=tk.X)
        for row_idx, (ckey, label) in enumerate(color_keys):
            ttk.Label(grid, text=label, width=22).grid(row=row_idx, column=0, sticky="w", pady=3)
            var = tk.StringVar()
            self.ed_colors[ckey] = var
            ent = ttk.Entry(grid, textvariable=var, width=11, font=("Consolas", 9))
            ent.grid(row=row_idx, column=1, padx=4)
            sw = tk.Canvas(grid, width=38, height=20, bd=1, relief=tk.SOLID, highlightthickness=0)
            sw.grid(row=row_idx, column=2, padx=4)
            self.ed_swatches[ckey] = sw
            ttk.Button(grid, text="Pick Color...", command=lambda k=ckey: self._pick_color_for(k)).grid(row=row_idx, column=3, padx=4)

        save_row = ttk.Frame(ed_box)
        save_row.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(save_row, text="Save As Name:").pack(side=tk.LEFT)
        self.new_scheme_name = tk.StringVar()
        ttk.Entry(save_row, textvariable=self.new_scheme_name, width=22).pack(side=tk.LEFT, padx=6)
        self.new_scheme_mode = tk.StringVar(value="dark")
        ttk.Radiobutton(save_row, text="Dark", variable=self.new_scheme_mode, value="dark").pack(side=tk.LEFT)
        ttk.Radiobutton(save_row, text="Light", variable=self.new_scheme_mode, value="light").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(save_row, text="Save Custom Scheme", command=self._save_custom_scheme).pack(side=tk.LEFT)

        self._load_scheme_into_editor()

    def _on_mode_scheme_changed(self, _e=None):
        self.app.settings["light_scheme"] = self.light_combo.get()
        self.app.settings["dark_scheme"] = self.dark_combo.get()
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
        if name not in BUILTIN_SCHEMES:
            self.new_scheme_name.set(name)

    def _pick_color_for(self, key):
        dlg = ColorPickerDialog(self, initial_hex=self.ed_colors[key].get(), title=f"Choose {key}", theme_dict=self.app.get_active_scheme())
        self.wait_window(dlg)
        if dlg.result:
            self.ed_colors[key].set(dlg.result)
            self.ed_swatches[key].configure(bg=dlg.result)
            self._preview_editor_scheme()

    def _collect_editor_scheme(self):
        return {
            "mode": self.new_scheme_mode.get(),
            **{k: var.get().strip() for k, var in self.ed_colors.items()},
        }

    def _preview_editor_scheme(self):
        try:
            sc = self._collect_editor_scheme()
            for k, sw in self.ed_swatches.items():
                sw.configure(bg=sc[k])
            self.app.apply_scheme_dict(sc)
        except Exception:
            pass

    def _save_custom_scheme(self):
        name = self.new_scheme_name.get().strip()
        if not name or name in BUILTIN_SCHEMES:
            messagebox.showinfo("Custom Scheme", "Please enter a unique custom name (different from built-in presets).", parent=self)
            return
        sc = self._collect_editor_scheme()
        self.app.settings["custom_schemes"][name] = sc
        self.app.save_settings()
        all_names = self.app.all_scheme_names()
        for cb in (self.light_combo, self.dark_combo, self.edit_scheme_combo):
            cb["values"] = all_names
        self.edit_scheme_combo.set(name)
        if sc["mode"] == "light":
            self.light_combo.set(name)
            self.app.settings["light_scheme"] = name
        else:
            self.dark_combo.set(name)
            self.app.settings["dark_scheme"] = name
        self.app.save_settings()
        self.app.apply_active_theme()

    def _delete_custom_scheme(self):
        name = self.edit_scheme_combo.get()
        if name in BUILTIN_SCHEMES:
            messagebox.showinfo("Built-in Preset", "Built-in presets cannot be deleted.", parent=self)
            return
        self.app.settings["custom_schemes"].pop(name, None)
        if self.app.settings["light_scheme"] == name:
            self.app.settings["light_scheme"] = "Classic Light"
        if self.app.settings["dark_scheme"] == name:
            self.app.settings["dark_scheme"] = "Classic Dark"
        self.app.save_settings()
        all_names = self.app.all_scheme_names()
        for cb in (self.light_combo, self.dark_combo, self.edit_scheme_combo):
            cb["values"] = all_names
        self.light_combo.set(self.app.settings["light_scheme"])
        self.dark_combo.set(self.app.settings["dark_scheme"])
        self.edit_scheme_combo.set(self.app.current_scheme_name())
        self._load_scheme_into_editor()
        self.app.apply_active_theme()

    # --- Tab 3: Cube Skins & Animated GIFs ---
    def _build_skins_tab(self):
        s = self.tab_skins
        sm = self.app.skins

        top_opts = ttk.LabelFrame(s, text="Global Skin & Gap Options (1024x1024 Static / 512x512 GIF)", padding=8)
        top_opts.pack(fill=tk.X, pady=(0, 8))

        r1 = ttk.Frame(top_opts)
        r1.pack(fill=tk.X, pady=2)
        ttk.Label(r1, text="Cube Gaps (Whole Cube):").pack(side=tk.LEFT)
        self.global_gap_var = tk.StringVar(value=sm.global_gaps)
        ttk.Radiobutton(r1, text="With Cubie Gaps", variable=self.global_gap_var, value="gapped", command=self._apply_skin_opts).pack(side=tk.LEFT, padx=8)
        ttk.Radiobutton(r1, text="Span Cube Gaps (Seamless)", variable=self.global_gap_var, value="seamless", command=self._apply_skin_opts).pack(side=tk.LEFT)

        r2 = ttk.Frame(top_opts)
        r2.pack(fill=tk.X, pady=2)
        ttk.Label(r2, text="Non-square Images:").pack(side=tk.LEFT)
        self.crop_var = tk.StringVar(value=sm.crop_mode)
        ttk.Radiobutton(r2, text="Center-Crop to Square", variable=self.crop_var, value="crop", command=self._apply_skin_opts).pack(side=tk.LEFT, padx=8)
        ttk.Radiobutton(r2, text="Stretch to Fit", variable=self.crop_var, value="stretch", command=self._apply_skin_opts).pack(side=tk.LEFT)

        r3 = ttk.Frame(top_opts)
        r3.pack(fill=tk.X, pady=4)
        ttk.Button(r3, text="Load Skin Folder...", command=self._load_skin_folder).pack(side=tk.LEFT)
        ttk.Button(r3, text="Clear All Skins", command=self._clear_all_skins).pack(side=tk.LEFT, padx=8)
        ttk.Label(r3, text="(Folder files must be named: White, Yellow, Green, Blue, Orange, Red)", foreground="#666").pack(side=tk.LEFT)

        table = ttk.LabelFrame(s, text="Per-Side Custom Skins (.jpg, .png, .gif, .webp, .bmp)", padding=8)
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
            else:
                messagebox.showerror("Skin Load Error", f"Could not load image:\n{msg}", parent=self)

    def _clear_face(self, fkey):
        self.app.skins.clear_face(fkey)
        self.face_file_vars[fkey].set("(Solid Color)")
        self.app.on_skins_updated()

    def _load_skin_folder(self):
        messagebox.showinfo(
            "Skin Folder Naming Guide",
            "Select a folder containing image files named:\n"
            "White, Yellow, Green, Blue, Orange, Red\n"
            "(.jpg, .png, .gif, .webp, .bmp — case-insensitive)\n\n"
            "Any missing faces will keep their solid color.",
            parent=self,
        )
        folder = filedialog.askdirectory(parent=self, title="Select Skin Folder")
        if not folder:
            return
        loaded, missing = self.app.skins.load_from_folder(folder)
        for fkey in SKIN_FACE_ORDER:
            p = self.app.skins.faces[fkey]["path"]
            self.face_file_vars[fkey].set(os.path.basename(p) if p else "(Solid Color)")
        self.app.on_skins_updated()
        msg = f"Loaded ({len(loaded)}): {', '.join(loaded) if loaded else 'None'}"
        if missing:
            msg += f"\nMissing / Solid ({len(missing)}): {', '.join(missing)}"
        messagebox.showinfo("Skin Folder Loaded", msg, parent=self)

    def _clear_all_skins(self):
        for fkey in SKIN_FACE_ORDER:
            self.app.skins.clear_face(fkey)
            self.face_file_vars[fkey].set("(Solid Color)")
        self.app.on_skins_updated()


# ==============================================================================
# Lighting Settings Dialog (numpy 3D shading — Off by default)
# ==============================================================================

class LightingDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.title("3D Lighting Settings (numpy)")
        self.resizable(False, False)
        self.transient(parent)
        self.app = app

        main = ttk.Frame(self, padding=12)
        main.pack(fill=tk.BOTH, expand=True)

        self.en_var = tk.BooleanVar(value=app.lighting["enabled"])
        ttk.Checkbutton(main, text="Enable 3D Directional Lighting", variable=self.en_var, command=self._sync).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

        self.az_var = tk.DoubleVar(value=app.lighting["azimuth"])
        self.el_var = tk.DoubleVar(value=app.lighting["elevation"])
        self.amb_var = tk.DoubleVar(value=app.lighting["ambient"])

        ttk.Label(main, text="Horizontal Angle (Azimuth):").grid(row=1, column=0, sticky="w")
        ttk.Scale(main, from_=-180, to=180, variable=self.az_var, length=180, command=lambda _v: self._sync()).grid(row=1, column=1, pady=4)

        ttk.Label(main, text="Vertical Angle (Elevation):").grid(row=2, column=0, sticky="w")
        ttk.Scale(main, from_=-85, to=85, variable=self.el_var, length=180, command=lambda _v: self._sync()).grid(row=2, column=1, pady=4)

        ttk.Label(main, text="Ambient Shadow Brightness:").grid(row=3, column=0, sticky="w")
        ttk.Scale(main, from_=0.15, to=0.85, variable=self.amb_var, length=180, command=lambda _v: self._sync()).grid(row=3, column=1, pady=4)

        ttk.Label(main, text="Light Color:").grid(row=4, column=0, sticky="w", pady=(6, 0))
        c_row = ttk.Frame(main)
        c_row.grid(row=4, column=1, sticky="w", pady=(6, 0))
        self.sw = tk.Canvas(c_row, width=40, height=20, bg=app.lighting["color"], bd=1, relief=tk.SOLID, highlightthickness=0)
        self.sw.pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(c_row, text="Pick Light Color...", command=self._pick_light_color).pack(side=tk.LEFT)

        ttk.Button(main, text="Close", command=self.destroy).grid(row=5, column=0, columnspan=2, pady=(12, 0), sticky="e")

    def _pick_light_color(self):
        dlg = ColorPickerDialog(self, initial_hex=self.app.lighting["color"], title="Choose Light Color", theme_dict=self.app.get_active_scheme())
        self.wait_window(dlg)
        if dlg.result:
            self.app.lighting["color"] = dlg.result
            self.sw.configure(bg=dlg.result)
            self._sync()

    def _sync(self):
        self.app.lighting["enabled"] = self.en_var.get()
        self.app.lighting["azimuth"] = self.az_var.get()
        self.app.lighting["elevation"] = self.el_var.get()
        self.app.lighting["ambient"] = self.amb_var.get()
        self.app.lighting_menu_var.set(self.en_var.get())
        self.app.save_settings()
        self.app._render_cubes()


# ==============================================================================
# Tabbed Help Documentation Window
# ==============================================================================

class HelpDialog(tk.Toplevel):
    def __init__(self, parent, initial_tab=0):
        super().__init__(parent)
        self.title("Rubik's Cube Tool — Documentation & Help")
        self.geometry("700x520")
        self.transient(parent)

        nb = ttk.Notebook(self, padding=8)
        nb.pack(fill=tk.BOTH, expand=True)

        tabs = [
            ("Controls & Shortcuts", HELP_CONTROLS),
            ("Move Notation (NxN & Skewb)", HELP_NOTATION),
            ("Outputs & Files", HELP_OUTPUTS),
            ("Skins, GIFs & Lighting", HELP_SKINS),
        ]
        for title, body in tabs:
            fr = ttk.Frame(nb, padding=8)
            nb.add(fr, text=title)
            txt = tk.Text(fr, wrap=tk.WORD, font=("Segoe UI", 10), relief=tk.FLAT, padx=8, pady=6)
            sb = ttk.Scrollbar(fr, orient=tk.VERTICAL, command=txt.yview)
            txt.configure(yscrollcommand=sb.set)
            txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            sb.pack(side=tk.RIGHT, fill=tk.Y)
            txt.insert("1.0", body.strip())
            txt.config(state=tk.DISABLED)

        nb.select(initial_tab)
        ttk.Button(self, text="Close", command=self.destroy).pack(pady=(0, 8))

HELP_CONTROLS = """
MOUSE CONTROLS (Works on both Main View and Rear View)
• Left-click & Drag: Orbit the cube freely in 3D (Pitch & Yaw).
• Right-click & Drag (or Shift + Left-Drag): Roll clockwise / counter-clockwise.
• Scroll Wheel: Zoom in and out.

VIEW SPLIT SLIDER (Top of Viewport)
• Drag the top slider in 5% steps from 0% (Rear View hidden) up to 60%.
• The left Rear View always shows the exact 3 opposite faces hidden from the Main View.

KEYBOARD SHORTCUTS
• Ctrl + D: Toggle Light Mode <-> Dark Mode at all times (uses your assigned schemes in Preferences).
• Ctrl + Shift + D: Emergency Safe Theme Reset (restores readable Classic Light / Dark defaults).
• Space: Play Forward / Pause (when not typing inside a text field).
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

SKEWB WCA NOTATION (Fixed-Corner Notation — 120° Turns)
• Hold the Skewb with the Front-Right-Top corner fixed (it never moves).
• R: Turn around the Bottom-Back-Right corner (120°).
• U: Turn around the Top-Back-Left corner (120°).
• L: Turn around the Bottom-Front-Left corner (120°).
• B: Turn around the Bottom-Back-Left (hidden) corner (120°).
• Cube rotations x, y, z are also supported.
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
• Built-in Basics (Sexy Move, Sune, Sledgehammer, Niklas), OLL (with 2-Look OLL listed first), and PLL are locked read-only references. Click 'Save Copy to Custom' to save variations.
• Press Enter inside the Algorithm box to group moves into 4–6 move sets across multiple lines.
• File -> Preferences sets your Saved Alg folder and format (.json, .txt, .csv, .md).

csTimer PLAYBACK & SETUP
• Puzzle -> Apply Inverse Setup scrambles the cube with the inverse of your algorithm so clicking Play solves the cube.
• File -> Load Playback File supports csTimer JSON exports: pick any solve to auto-apply its Scramble and play back Bluetooth move data (or play the Scramble alone).
"""

HELP_SKINS = """
CUSTOM PHOTO & ANIMATED GIF SKINS
• Supported Formats: .jpg, .jpeg, .png, .gif (static & animated), .webp, .bmp.
• Recommended Resolution for a 1080p Monitor:
  - Static Images: 1024 x 1024 pixels (square 1:1). Larger images are automatically resized down to 1024x1024 in memory for speed.
  - Animated GIFs: 512 x 512 pixels recommended (keeps memory usage low while staying sharp in motion).
• Non-Square Photos: Choose 'Center-Crop to Square' (recommended, avoids stretching) or 'Stretch to Fit' in Preferences -> Cube Skins.

LOAD SKIN FOLDER NAMING RULE
• Put image files inside one folder named exactly after each face color (case-insensitive):
  White, Yellow, Green, Blue, Orange, Red
  (e.g., White.png, Green.jpg, Blue.gif). Missing faces keep their solid color.

SKIN MODES & GAPS
• Picture Cube: Spans one image across the whole NxN face (scrambling splits the image across cubies!).
• Repeat Sticker: Repeats the full image on every individual sticker.
• With Cubie Gaps vs. Span Cube Gaps (Seamless): Toggle black plastic gaps or seamless edge-to-edge art globally or per side.

PERFORMANCE & 3D LIGHTING
• On 5x5–7x7 cubes with multiple Animated GIFs, enabling 'Auto-hide Rear View' (or View -> Pause GIF Skins) keeps animation smooth.
• View -> Lighting enables optional numpy-powered 3D directional lighting (Off by default) with adjustable direction and light color.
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
        self.root.title("3D Rubik's Cube Studio — NxN & Skewb")
        self.root.geometry("1280x840")
        self.root.minsize(1020, 680)

        self.settings = self._load_settings()
        self.skins = SkinManager()
        self._restore_skin_settings()

        # Custom / User-Added Algorithms (Custom + user Basics)
        self.custom_algs = []
        self.user_basics = []
        self._load_custom_library()

        # Active selection info: ("custom", idx) | ("user_basic", idx) | ("locked", cat, name, alg)
        self.active_alg_ref = ("locked", "Basics", "Sexy Move", "R U R' U'")
        self._updating_alg_widget = False

        # Puzzle & Orientation state
        self.puzzle_var = tk.StringVar(value=self.settings.get("puzzle", "3x3x3"))
        self.front_var = tk.StringVar(value="F")
        self.top_var = tk.StringVar(value="U")
        self.show_labels_var = tk.BooleanVar(value=True)
        self.show_letters_var = tk.BooleanVar(value=True)
        self.rear_split_var = tk.IntVar(value=self.settings.get("rear_split", 30))
        self.split_label_var = tk.StringVar()

        # View toggles
        self.show_playback_var = tk.BooleanVar(value=True)
        self.show_telemetry_var = tk.BooleanVar(value=True)
        self.pause_gifs_var = tk.BooleanVar(value=False)
        self.lighting = dict(self.settings["lighting"])
        self.lighting_menu_var = tk.BooleanVar(value=self.lighting["enabled"])

        # Output visibility & collapse state
        self.output_visible_vars = {
            k: tk.BooleanVar(value=self.settings["output_visible"].get(k, True))
            for k, _ in OUTPUT_META
        }
        self.output_collapsed = {k: False for k, _ in OUTPUT_META}

        # Editable Name & Status
        self.alg_name_var = tk.StringVar()
        self.save_status_var = tk.StringVar()
        self.parse_warn_var = tk.StringVar()
        self.alg_menu_btn_var = tk.StringVar(value="Basics ▸ Sexy Move")

        # Telemetry
        self.euler_var = tk.StringVar()
        self.axis_angle_var = tk.StringVar()
        self.view_facing_var = tk.StringVar()
        self.rot_seq_var = tk.StringVar()
        self.face_map_var = tk.StringVar()

        # Cube engines
        self.nxn_cube = NxNCubeState(3)
        self.skewb_cube = SkewbState()
        self._sync_puzzle_engine(reset=True)

        # Playback state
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
        self.setup_moves_applied = []

        # 3D Camera (Adjusted base scale & distance so startup never clips)
        self.rot_matrix = self._tilted_matrix_for("F", "U")
        self.zoom = 1.0
        self.drag_mode = None
        self.last_mouse = (0, 0)

        self.output_frames = {}
        self.output_headers = {}
        self.output_bodies = {}
        self.output_widgets = {}
        self._tk_imgs = {}

        # Style engine (ttkbootstrap Style using customizable clam-compatible layer)
        self.style = tb.Style()
        try:
            self.style.theme_use("clam")
        except Exception:
            pass

        self._build_menu_bar()
        self._build_ui()
        self._bind_shortcuts()

        # Select initial alg
        self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")
        self._update_top_options()
        self._on_split_changed()
        self._update_outputs()
        self.apply_active_theme()

        # Defer initial render slightly until Tkinter finishes final startup geometry
        self.root.after(40, lambda: (self._layout_viewports(), self._render_cubes()))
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
            "auto_hide_rear_big_gif": True,
            "active_mode": "dark",
            "light_scheme": "Sky Daydream",
            "dark_scheme": "Classic Dark",
            "custom_schemes": {},
            "output_visible": {k: True for k, _ in OUTPUT_META},
            "lighting": {"enabled": False, "azimuth": -35.0, "elevation": 40.0, "ambient": 0.40, "color": "#FFFDF5"},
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
            except Exception:
                pass
        return d

    def save_settings(self):
        self.settings["puzzle"] = self.puzzle_var.get()
        self.settings["rear_split"] = self.rear_split_var.get()
        self.settings["lighting"] = dict(self.lighting)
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
                if p and os.path.exists(p):
                    self.skins.load_face_file(fkey, p)

    def get_library_filepath(self):
        ext = self.settings.get("alg_format", "json")
        return os.path.join(self.settings.get("alg_dir", APP_DIR), f"rubiks_algorithms.{ext}")

    def _load_custom_library(self):
        path = self.get_library_filepath()
        if not os.path.exists(path):
            # Fallback: check json if switching formats for first time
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
            if it["category"] == "Basics":
                self.user_basics.append(entry)
            else:
                self.custom_algs.append(entry)

    def save_custom_library(self):
        path = self.get_library_filepath()
        self._export_library_to_path(path)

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

    # --- Themes & Colors ---
    def all_scheme_names(self):
        return list(BUILTIN_SCHEMES.keys()) + list(self.settings.get("custom_schemes", {}).keys())

    def get_scheme(self, name):
        if name in BUILTIN_SCHEMES:
            return BUILTIN_SCHEMES[name]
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
        self.save_settings()
        self.apply_active_theme()
        return "break"

    def apply_active_theme(self):
        self.apply_scheme_dict(self.get_active_scheme())

    def apply_scheme_dict(self, sc):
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

        st = self.style
        st.configure(".", background=bg, foreground=fg, bordercolor=border, troughcolor=panel, focuscolor=accent)
        st.configure("TFrame", background=bg)
        st.configure("TPanel.TFrame", background=panel)
        st.configure("TLabel", background=bg, foreground=fg)
        st.configure("TLabelframe", background=panel, foreground=fg, bordercolor=border, relief="solid", borderwidth=1)
        st.configure("TLabelframe.Label", background=panel, foreground=accent, font=("Segoe UI", 9, "bold"))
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

        # Style tk widgets directly (Text, Canvas, Scale, Menu, Labels inside Labelframes)
        if hasattr(self, "split_scale"):
            self.split_scale.configure(bg=bg, troughcolor=panel, activebackground=accent)
        if hasattr(self, "viewport_frame"):
            self.viewport_frame.configure(bg=border)
            self.divider_line.configure(bg=border)
            self.main_canvas.configure(bg=panel if not is_dark else "#151722")
            self.rear_canvas.configure(bg=bg if not is_dark else "#10121B")

        if hasattr(self, "right_canvas"):
            self.right_canvas.configure(bg=bg)

        # Unify ALL text fields (Algorithm Input, Outputs, AND Playback Move Strip)
        text_widgets = []
        if hasattr(self, "alg_text_widget"):
            text_widgets.append(self.alg_text_widget)
        if hasattr(self, "token_text"):
            text_widgets.append(self.token_text)
        text_widgets.extend(self.output_widgets.values())

        for tw in text_widgets:
            tw.configure(
                bg=in_bg,
                fg=in_fg,
                insertbackground=in_fg,
                highlightbackground=border,
                highlightcolor=accent,
                selectbackground=accent,
                selectforeground="#FFFFFF",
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

        if hasattr(self, "main_canvas"):
            self._render_cubes()

    # --------------------------------------------------------------------------
    # Menu Bar Construction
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
        file_menu.add_command(label="Reset Custom Library", command=self._reset_custom_library)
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

        split_sub = tk.Menu(view_menu, tearoff=0)
        for pct, lbl in [(0, "Rear Off (0% / 100%)"), (25, "25% Rear / 75% Main"), (30, "30% Rear / 70% Main"), (50, "50% / 50% Split")]:
            split_sub.add_command(label=lbl, command=lambda p=pct: self._set_split_pct(p))
        view_menu.add_cascade(label="View Split", menu=split_sub)

        view_menu.add_separator()
        view_menu.add_command(label="Snap 3/4 View", command=lambda: self._snap_view(flat=False))
        view_menu.add_command(label="Snap Flat View", command=lambda: self._snap_view(flat=True))
        view_menu.add_command(label="Reset Camera", command=self._reset_default)
        view_menu.add_separator()
        view_menu.add_checkbutton(label="FRONT / TOP Labels", variable=self.show_labels_var, command=self._render_cubes)
        view_menu.add_checkbutton(label="Center Letters", variable=self.show_letters_var, command=self._render_cubes)
        view_menu.add_checkbutton(label="Show Playback Controls", variable=self.show_playback_var, command=self._toggle_bottom_panels)
        view_menu.add_checkbutton(label="Show Live Telemetry", variable=self.show_telemetry_var, command=self._toggle_bottom_panels)
        view_menu.add_checkbutton(label="Pause Animated GIF Skins", variable=self.pause_gifs_var)
        view_menu.add_separator()
        view_menu.add_checkbutton(label="Enable 3D Lighting (numpy)", variable=self.lighting_menu_var, command=self._toggle_lighting_quick)
        view_menu.add_command(label="3D Lighting Settings...", command=lambda: LightingDialog(self.root, self))
        view_menu.add_separator()
        view_menu.add_command(label="Toggle Light / Dark Mode (Ctrl+D)", command=self.toggle_light_dark)
        menubar.add_cascade(label="View", menu=view_menu)

        # ORIENTATION
        orient_menu = tk.Menu(menubar, tearoff=0)
        orient_menu.add_command(label="Default (Green Front / White Top)", command=lambda: self._set_front_top("F", "U"))
        orient_menu.add_command(label="CFOP Last Layer (Green Front / Yellow Top)", command=lambda: self._set_front_top("F", "D"))
        orient_menu.add_command(label="Set Selected from Current View", command=self._set_selected_from_view)
        orient_menu.add_separator()
        orient_menu.add_command(label="Auto-Format Alg into 4-Move Lines", command=self._auto_format_4_moves)
        menubar.add_cascade(label="Orientation", menu=orient_menu)

        # HELP
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Controls & Shortcuts", command=lambda: HelpDialog(self.root, 0))
        help_menu.add_command(label="Move Notation (2x2–7x7 & Skewb)", command=lambda: HelpDialog(self.root, 1))
        help_menu.add_command(label="Outputs, Library & csTimer", command=lambda: HelpDialog(self.root, 2))
        help_menu.add_command(label="Skins, GIF Resolutions & Lighting", command=lambda: HelpDialog(self.root, 3))
        menubar.add_cascade(label="Help", menu=help_menu)

    # --------------------------------------------------------------------------
    # Main UI Layout
    # --------------------------------------------------------------------------

    def _build_ui(self):
        self.themed_labels = []
        self.themed_panel_frames = []

        main = ttk.Frame(self.root, padding=8)
        main.pack(fill=tk.BOTH, expand=True)

        # LEFT SIDE
        left = ttk.Frame(main)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        # Top Discrete Split Slider
        split_bar = ttk.Frame(left)
        split_bar.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(split_bar, text="View Split:", font=("TkDefaultFont", 8)).pack(side=tk.LEFT)
        self.split_scale = tk.Scale(
            split_bar, from_=0, to=60, resolution=5, orient=tk.HORIZONTAL,
            variable=self.rear_split_var, showvalue=False, sliderlength=16, width=10,
            bd=0, highlightthickness=0, command=self._on_split_changed,
        )
        self.split_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 8))
        ttk.Label(split_bar, textvariable=self.split_label_var, font=("Consolas", 8), width=22, anchor="e").pack(side=tk.RIGHT)

        # Dual 3D Viewport Container
        self.viewport_frame = tk.Frame(left, bd=1, relief=tk.SOLID)
        self.viewport_frame.pack(fill=tk.BOTH, expand=True)
        self.viewport_frame.bind("<Configure>", lambda _e: (self._layout_viewports(), self._render_cubes()))

        self.rear_canvas = tk.Canvas(self.viewport_frame, highlightthickness=0)
        self.divider_line = tk.Frame(self.viewport_frame, width=2)
        self.main_canvas = tk.Canvas(self.viewport_frame, highlightthickness=0)

        self.rear_canvas.bind("<Configure>", lambda _e: self._render_cubes())
        self.main_canvas.bind("<Configure>", lambda _e: self._render_cubes())

        for cvs in (self.rear_canvas, self.main_canvas):
            cvs.bind("<ButtonPress-1>", self._on_left_press)
            cvs.bind("<B1-Motion>", self._on_mouse_drag)
            cvs.bind("<ButtonPress-3>", self._on_right_press)
            cvs.bind("<B3-Motion>", self._on_mouse_drag)
            cvs.bind("<ButtonPress-2>", self._on_right_press)
            cvs.bind("<B2-Motion>", self._on_mouse_drag)
            cvs.bind("<MouseWheel>", self._on_mouse_wheel)
            cvs.bind("<Button-4>", lambda _e: self._adjust_zoom(1.08))
            cvs.bind("<Button-5>", lambda _e: self._adjust_zoom(0.92))

        ttk.Label(
            left,
            text="Mouse (either view): Left-drag = Orbit | Right-drag / Shift+Left-drag = Roll | Scroll = Zoom | Ctrl+D = Light/Dark",
            font=("TkDefaultFont", 8),
        ).pack(anchor="w", pady=(3, 4))

        # Playback Box
        self.play_box = ttk.LabelFrame(left, text="Algorithm Playback & Step Controls", padding=7)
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
        self.play_source_combo.bind("<<ComboboxSelected>>", lambda _e: self._sync_playback_sequence(reset_cube=True))

        ttk.Button(src_row, text="Load Playback File...", command=self._load_playback_file).pack(side=tk.LEFT, padx=(0, 8))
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
        l_spl = ttk.Label(ctrl_row, textvariable=self.speed_label_var, width=5, font=("Consolas", 9))
        l_spl.pack(side=tk.LEFT)
        self.themed_labels.append(l_spl)

        # Telemetry Box
        self.telem_box = ttk.LabelFrame(left, text="Live Cube Angle & View Telemetry", padding=7)
        self.telem_box.pack(fill=tk.X)

        t_labels = [
            ("Euler (Pitch / Yaw / Roll):", self.euler_var, ("Consolas", 9, "bold"), 0),
            ("Total Rotation (Angle & Axis):", self.axis_angle_var, ("Consolas", 9), 1),
        ]
        for txt, var, fnt, r in t_labels:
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
        ttk.Button(view_row, text="Set Selected from View", command=self._set_selected_from_view).pack(side=tk.RIGHT, padx=(8, 0))
        self.telem_box.columnconfigure(1, weight=1)

        # RIGHT SIDE (~325px thin scrollable column)
        right_outer = ttk.Frame(main, width=332)
        right_outer.pack(side=tk.RIGHT, fill=tk.Y)
        right_outer.pack_propagate(False)

        self.right_canvas = tk.Canvas(right_outer, highlightthickness=0, bd=0)
        right_scroll = ttk.Scrollbar(right_outer, orient=tk.VERTICAL, command=self.right_canvas.yview)
        right = ttk.Frame(self.right_canvas)

        right.bind("<Configure>", lambda _e: self.right_canvas.configure(scrollregion=self.right_canvas.bbox("all")))
        right_win = self.right_canvas.create_window((0, 0), window=right, anchor="nw")
        self.right_canvas.bind("<Configure>", lambda e: self.right_canvas.itemconfig(right_win, width=e.width))
        self.right_canvas.configure(yscrollcommand=right_scroll.set)

        self.right_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        right_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        def _on_right_wheel(event):
            self.right_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        right.bind("<Enter>", lambda _e: self.right_canvas.bind_all("<MouseWheel>", _on_right_wheel))
        right.bind("<Leave>", lambda _e: self.right_canvas.unbind_all("<MouseWheel>"))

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
        ttk.Button(btn_row, text="Snap 3/4", command=lambda: self._snap_view(flat=False)).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))
        ttk.Button(btn_row, text="Snap Flat", command=lambda: self._snap_view(flat=True)).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        ttk.Button(btn_row, text="Reset View", command=self._reset_default).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(2, 0))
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
        lr4 = ttk.Label(rel_box, textvariable=self.face_map_var, font=("Consolas", 8), wraplength=215)
        lr4.grid(row=1, column=1, sticky="w", padx=4, pady=(2, 0))
        self.themed_labels.extend([lr1, lr2, lr3, lr4])
        rel_box.columnconfigure(1, weight=1)

        # 3. Algorithm Library & Outputs
        self.alg_box = ttk.LabelFrame(right, text="3. Algorithms & Outputs", padding=6)
        self.alg_box.pack(fill=tk.BOTH, expand=True, padx=(0, 3))

        # Cascading Menubutton for Custom / Basics / OLL / PLL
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

        # Dynamic status/warning label (hidden completely with pack_forget when empty -> ZERO blank gap!)
        self.status_lbl = ttk.Label(self.alg_box, textvariable=self.save_status_var, font=("TkDefaultFont", 8), wraplength=280)
        self.warn_lbl = ttk.Label(self.alg_box, textvariable=self.parse_warn_var, foreground="#DC2626", font=("TkDefaultFont", 8), wraplength=280)
        self.themed_labels.append(self.status_lbl)

        # Collapsible & Toggleable Outputs Container
        self.outputs_container = ttk.Frame(self.alg_box)
        self.outputs_container.pack(fill=tk.X, pady=(2, 0))
        self.themed_panel_frames.append(self.outputs_container)

        for key, label in OUTPUT_META:
            self._build_collapsible_output(self.outputs_container, key, label)

        self._refresh_output_visibility()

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

        ttk.Button(hdr, text="Copy", width=5, command=lambda k=key: self._copy_output(k)).pack(side=tk.RIGHT)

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
        # Pack or forget status/warning labels so no blank lines appear when empty
        if self.save_status_var.get().strip():
            self.status_lbl.pack(anchor="w", before=self.outputs_container, pady=(2, 0))
        else:
            self.status_lbl.pack_forget()

        if self.parse_warn_var.get().strip():
            self.warn_lbl.pack(anchor="w", before=self.outputs_container, pady=(1, 0))
        else:
            self.warn_lbl.pack_forget()

    def _bind_shortcuts(self):
        # Use bind_all + return "break" so Ctrl+D works even inside tk.Text without deleting text
        self.root.bind_all("<Control-d>", self.toggle_light_dark)
        self.root.bind_all("<Control-D>", self.toggle_light_dark)
        self.root.bind_all("<Control-Shift-D>", self.emergency_safe_theme)
        self.root.bind_all("<Control-Shift-d>", self.emergency_safe_theme)
        self.root.bind("<space>", self._shortcut_play_pause)
        self.root.bind("<Left>", self._shortcut_step_back)
        self.root.bind("<Right>", self._shortcut_step_fwd)
        self.root.bind("<r>", self._shortcut_reset)
        self.root.bind("<R>", self._shortcut_reset)

    def _focus_in_text_input(self):
        w = self.root.focus_get()
        return isinstance(w, (tk.Entry, ttk.Entry, tk.Text, ttk.Combobox))

    def _shortcut_play_pause(self, _e):
        if not self._focus_in_text_input():
            if self.is_playing:
                self._pause_playback()
            else:
                self._play_forward()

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
    # Cascading Algorithm Submenu (Custom, Basics, OLL 57, PLL 21)
    # --------------------------------------------------------------------------

    def _rebuild_alg_menu(self):
        self.alg_menu.delete(0, tk.END)

        # 1. Custom
        custom_sub = tk.Menu(self.alg_menu, tearoff=0)
        custom_sub.add_command(label="+ Add Custom Algorithm...", command=lambda: self._start_add_mode("Custom"))
        if self.custom_algs:
            custom_sub.add_separator()
            for idx, item in enumerate(self.custom_algs):
                custom_sub.add_command(
                    label=item["name"],
                    command=lambda i=idx: self._select_alg_entry("custom", i),
                )
        self.alg_menu.add_cascade(label="Custom", menu=custom_sub)

        # 2. Basics (Add + Built-in Locked Basics + User Basics)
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
                basics_sub.add_command(
                    label=item["name"],
                    command=lambda i=idx: self._select_alg_entry("user_basic", i),
                )
        self.alg_menu.add_cascade(label="Basics", menu=basics_sub)

        # 3. OLL (57) — 2-Look OLL listed first!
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
                grp_sub.add_command(
                    label=cname,
                    command=lambda n=cname, a=calg: self._select_alg_entry("locked", "OLL", n, a),
                )
            oll_sub.add_cascade(label=grp_name, menu=grp_sub)
        self.alg_menu.add_cascade(label="OLL (57)", menu=oll_sub)

        # 4. PLL (21) — T, Y, Ua, Ub, H, Z first, then remaining 15
        pll_sub = tk.Menu(self.alg_menu, tearoff=0)
        for idx, (pname, palg) in enumerate(BUILTIN_PLLS):
            if idx == 6:
                pll_sub.add_separator()
            pll_sub.add_command(
                label=pname,
                command=lambda n=pname, a=palg: self._select_alg_entry("locked", "PLL", n, a),
            )
        self.alg_menu.add_cascade(label="PLL (21)", menu=pll_sub)

    def _start_add_mode(self, target_cat):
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
        else:  # locked built-in (Basics, OLL, PLL)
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
            # Save copy to Custom without altering locked built-in!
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
    # File Menu Dialogs & Playback File Loader (csTimer, JSON, TXT, CSV, MD)
    # --------------------------------------------------------------------------

    def _open_preferences(self):
        PreferencesDialog(self.root, self)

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
        if messagebox.askyesno("Reset Custom Library", "Clear your Custom & user-added Basic algorithms back to default?"):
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
                # Detect csTimer JSON export
                if isinstance(data, dict) and any(k.startswith("session") for k in data.keys()):
                    solves = extract_cstimer_solves(data)
                    if not solves:
                        messagebox.showinfo("csTimer JSON", "No solves found in this csTimer file.")
                        return
                    dlg = CsTimerSolveDialog(self.root, solves)
                    self.wait_window(dlg)
                    if not dlg.result:
                        return
                    s = dlg.result
                    self._load_cstimer_solve_into_playback(s)
                    return
                elif isinstance(data, dict) and ("scramble" in data or "moves" in data or "solution" in data):
                    scr = data.get("scramble", "")
                    sol = data.get("solution") or data.get("moves", "")
                    self._load_cstimer_solve_into_playback({"scramble": scr, "solution": sol, "timestamps": [], "load_mode": "solve"})
                    return
                else:
                    # Try loading app alg JSON
                    tmp_items = []
                    if isinstance(data, dict):
                        tmp_items = data.get("custom", []) + data.get("user_basics", [])
                    elif isinstance(data, list):
                        tmp_items = data
                    if tmp_items and "alg" in tmp_items[0]:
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
                    # Strip optional header line like '# Name'
                    lines = [ln for ln in raw.splitlines() if not ln.strip().startswith("#") and ln.strip() != "---"]
                    raw = "\n".join(lines)
                self._set_alg_input_text(raw)
                self._update_outputs()
        except Exception as exc:
            messagebox.showerror("Load Error", f"Failed to load playback file:\n{exc}")

    def _load_cstimer_solve_into_playback(self, solve_info):
        self._pause_playback(snap_anim=True)
        self._reset_active_cube_state()
        self.setup_moves_applied = []

        scramble_str = solve_info.get("scramble", "")
        solution_str = solve_info.get("solution", "")
        mode = solve_info.get("load_mode", "solve")

        if mode == "solve" and solution_str:
            # Apply scramble as starting state, load Bluetooth solution into Playback
            scr_lines, _ = parse_algorithm_multiline(scramble_str, puzzle=self.puzzle_var.get())
            scr_toks = [t for ln in scr_lines for t in ln]
            for b, m in scr_toks:
                self._apply_single_move_instant(b, m, "F", "U")
            self.setup_moves_applied = scr_toks
            self._set_alg_input_text(solution_str)
            self._update_outputs(reset_cube=False)
            self.play_timestamps = solve_info.get("timestamps", [])
            self.save_status_var.set(f"Loaded csTimer solve (scrambled + {len(self.play_tokens)} Bluetooth moves).")
        else:
            # Load scramble itself into Playback from solved
            self._set_alg_input_text(scramble_str)
            self._update_outputs(reset_cube=True)
            self.play_timestamps = []
            self.save_status_var.set("Loaded csTimer scramble into Playback.")
        self._update_dynamic_status_labels()
        self._render_cubes()

    # --------------------------------------------------------------------------
    # Puzzle Switching, Scrambles & Inverse Setup
    # --------------------------------------------------------------------------

    def _sync_puzzle_engine(self, reset=False):
        p = self.puzzle_var.get()
        if p == "Skewb":
            if reset:
                self.skewb_cube.reset()
        else:
            n = int(p[0])
            if self.nxn_cube.n != n or reset:
                self.nxn_cube.set_size(n)

    def _reset_active_cube_state(self):
        if self.puzzle_var.get() == "Skewb":
            self.skewb_cube.reset()
        else:
            self.nxn_cube.reset()

    def _apply_single_move_instant(self, base, mod, frame_front, frame_top):
        if self.puzzle_var.get() == "Skewb":
            spec = self.skewb_cube.move_spec(base, mod, frame_front, frame_top)
            self.skewb_cube.apply_move_spec(spec)
        else:
            axis, pred, cw_q, _ = self.nxn_cube.move_spec(base, mod, frame_front, frame_top)
            self.nxn_cube.apply_move(axis, pred, cw_q)

    def _on_puzzle_changed(self):
        self._pause_playback(snap_anim=True)
        self._sync_puzzle_engine(reset=True)
        self._check_auto_hide_rear_for_gif()
        self._update_outputs(reset_cube=True)
        self._render_cubes()
        self.save_settings()

    def _apply_inverse_setup(self):
        """Pre-scrambles the cube with True Inverse of current Play Source so Play solves it."""
        self._pause_playback(snap_anim=True)
        self._reset_active_cube_state()
        for b, m in reversed(self.play_tokens):
            self._apply_single_move_instant(b, invert_modifier(m), self.play_frame[0], self.play_frame[1])
        self.play_step = 0
        self._update_token_display()
        self._render_cubes()

    def _generate_random_scramble(self):
        p = self.puzzle_var.get()
        if p == "Skewb":
            faces = ["R", "L", "U", "B"]
            mods = ["", "'"]
            length = 11
            seq = []
            prev = ""
            for _ in range(length):
                f = random.choice([x for x in faces if x != prev])
                prev = f
                seq.append(f + random.choice(mods))
        else:
            n = int(p[0])
            faces = ["R", "L", "U", "D", "F", "B"]
            if n >= 4:
                faces += ["Rw", "Uw", "Fw"]
            if n >= 6:
                faces += ["3Rw", "3Uw", "3Fw"]
            mods = ["", "'", "2"]
            length = {2: 11, 3: 20, 4: 40, 5: 60, 6: 80, 7: 100}.get(n, 20)
            seq = []
            prev = ""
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

        v_F = FACE_DEFS[front]["normal"]
        v_U = FACE_DEFS[top]["normal"]
        v_R = vec_cross(v_U, v_F)
        new_slots = {
            "F": v_F, "U": v_U, "R": v_R,
            "L": vec_scale(v_R, -1), "D": vec_scale(v_U, -1), "B": vec_scale(v_F, -1),
        }
        mappings = []
        for orig_f in ["F", "U", "R", "L", "D", "B"]:
            orig_n = FACE_DEFS[orig_f]["normal"]
            new_f = next(nf for nf, nv in new_slots.items() if nv == orig_n)
            mappings.append(f"{orig_f}→{new_f}")
        self.face_map_var.set("  ".join(mappings))

        lines_tokens, invalid = parse_algorithm_multiline(self._get_alg_input_text(), puzzle=puzzle)
        self.parse_warn_var.set(f"Ignored ({puzzle}): {' '.join(invalid)}" if invalid else "")
        self._update_dynamic_status_labels()

        reoriented_lines = [reorient_tokens(toks, front, top, puzzle=puzzle) for toks in lines_tokens]
        mirror_sel_lines = [mirror_left_right_tokens(toks, puzzle=puzzle) for toks in reoriented_lines]
        mirror_orig_lines = [mirror_left_right_tokens(toks, puzzle=puzzle) for toks in lines_tokens]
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

    def _toggle_lighting_quick(self):
        self.lighting["enabled"] = self.lighting_menu_var.get()
        self.save_settings()
        self._render_cubes()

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
        self._render_cubes()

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

    def _sync_playback_sequence(self, reset_cube=False):
        self._pause_playback(snap_anim=True)
        label = self.play_source_var.get()
        key = next(k for lbl, k in PLAY_SOURCES if lbl == label)
        tokens, frame = self._computed_tokens[key]
        self.play_tokens = list(tokens)
        self.play_frame = frame
        if reset_cube:
            self._reset_active_cube_state()
            self.play_step = 0
        else:
            self.play_step = min(self.play_step, len(self.play_tokens))
        self._update_token_display()
        self._render_cubes()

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
        self._reset_active_cube_state()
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

        duration = 0.34 / max(0.2, self.speed_var.get())
        if self.real_pace_var.get() and self.play_timestamps and idx < len(self.play_timestamps):
            if idx > 0:
                dt = max(60, min(1500, self.play_timestamps[idx] - self.play_timestamps[idx - 1]))
                duration = dt / 1000.0

        if self.puzzle_var.get() == "Skewb":
            spec = self.skewb_cube.move_spec(base, mod, self.play_frame[0], self.play_frame[1])
            if spec[0] == "rot":
                _, axis, pred, _, target_angle = spec
            else:
                _, _, axis, pred, _, target_angle = spec
            self.anim_state = {
                "puzzle": "Skewb", "spec": spec, "axis": axis, "pred": pred,
                "target_angle": target_angle, "current_angle": 0.0,
                "start_time": time.perf_counter(), "duration": duration, "next_step": new_step,
            }
        else:
            axis, pred, cw_q, target_angle = self.nxn_cube.move_spec(base, mod, self.play_frame[0], self.play_frame[1])
            self.anim_state = {
                "puzzle": "NxN", "axis": axis, "pred": pred, "cw_q": cw_q,
                "target_angle": target_angle, "current_angle": 0.0,
                "start_time": time.perf_counter(), "duration": duration, "next_step": new_step,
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
            self.anim_after_id = self.root.after(16, self._tick_animation)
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
        if st["puzzle"] == "Skewb":
            self.skewb_cube.apply_move_spec(st["spec"])
        else:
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
        self.last_mouse = (event.x, event.y)

    def _on_right_press(self, event):
        self.drag_mode = "roll"
        self.last_mouse = (event.x, event.y)

    def _on_mouse_drag(self, event):
        dx = event.x - self.last_mouse[0]
        dy = event.y - self.last_mouse[1]
        self.last_mouse = (event.x, event.y)

        sens = 0.0085
        if self.drag_mode == "orbit":
            ry = rot_y(dx * sens)
            rx = rot_x(dy * sens)
            self.rot_matrix = mat_mul(rx, mat_mul(ry, self.rot_matrix))
        elif self.drag_mode == "roll":
            rz = rot_z(-dx * sens)
            self.rot_matrix = mat_mul(rz, self.rot_matrix)
        self._render_cubes()

    def _on_mouse_wheel(self, event):
        self._adjust_zoom(1.08 if event.delta > 0 else 0.92)

    def _adjust_zoom(self, factor):
        self.zoom = max(0.5, min(2.2, self.zoom * factor))
        self._render_cubes()

    def _gif_tick_loop(self):
        if self.skins.has_animated_skin() and not self.pause_gifs_var.get() and self.anim_state is None:
            if self.skins.advance_animations(time.perf_counter()):
                self._render_cubes()
        self.root.after(35, self._gif_tick_loop)

    # --------------------------------------------------------------------------
    # 3D Rendering (Vector Fast-Path + Pillow Perspective Texture + numpy Light)
    # --------------------------------------------------------------------------

    def _project(self, pt3, cx, cy, scale):
        cam_dist = 8.4
        x, y, z = pt3
        persp = cam_dist / (cam_dist - z)
        return cx + x * scale * persp, cy - y * scale * persp

    def _compute_light_mult(self, normal_cam):
        if not self.lighting["enabled"]:
            return None
        az = math.radians(self.lighting["azimuth"])
        el = math.radians(self.lighting["elevation"])
        lx = math.cos(el) * math.sin(az)
        ly = math.sin(el)
        lz = math.cos(el) * math.cos(az)
        diffuse = max(0.0, normal_cam[0] * lx + normal_cam[1] * ly + normal_cam[2] * lz)
        amb = self.lighting["ambient"]
        lr, lg, lb = hex_to_rgb(self.lighting["color"])
        light_rgb = np.array([lr, lg, lb], dtype=np.float32) / 255.0
        return np.clip(amb + (1.0 - amb) * diffuse * light_rgb, 0.0, 1.35)

    def _shade_hex(self, hex_col, mult):
        if mult is None:
            return hex_col
        r, g, b = hex_to_rgb(hex_col)
        return rgb_to_hex((r * mult[0], g * mult[1], b * mult[2]))

    def _render_cubes(self):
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
        # Calibrated scale (0.165 with cam_dist=8.4) so cube sits comfortably unclipped on startup
        scale = min(w, h) * 0.165 * self.zoom
        cam_pos = (0.0, 0.0, 8.4)

        use_tex_buffer = self.skins.has_any_skin()
        if self.puzzle_var.get() == "Skewb":
            draw_items = self._collect_skewb_faces(rot_mat, cx, cy, scale, cam_pos)
        else:
            draw_items = self._collect_nxn_faces(rot_mat, cx, cy, scale, cam_pos)

        draw_items.sort(key=lambda it: it[0])

        canvas.delete("all")
        letter_size = max(7, int(scale * 0.095))
        letters_to_draw = []

        if use_tex_buffer:
            bg_hex = canvas.cget("bg")
            frame_img = Image.new("RGBA", (w, h), hex_to_rgb(bg_hex) + (255,))
            draw = ImageDraw.Draw(frame_img)

            for _, base_pts, sticker in draw_items:
                if base_pts:
                    draw.polygon(base_pts, fill=(17, 17, 27, 255), outline=(0, 0, 0, 255))
                if sticker is not None:
                    s_pts, solid_hex, mult, tex_img, src_uvs, letter, lpos = sticker
                    if tex_img is not None:
                        self._paste_warped_sticker(frame_img, tex_img, s_pts, src_uvs, mult)
                    else:
                        col = hex_to_rgb(self._shade_hex(solid_hex, mult)) + (255,)
                        draw.polygon(s_pts, fill=col, outline=(24, 25, 38, 255))
                    if letter and self.show_letters_var.get():
                        letters_to_draw.append((lpos[0], lpos[1], letter))

            tk_img = ImageTk.PhotoImage(frame_img)
            self._tk_imgs[tag_id] = tk_img
            canvas.create_image(0, 0, anchor="nw", image=tk_img)
        else:
            for _, base_pts, sticker in draw_items:
                if base_pts:
                    flat_b = [c for p in base_pts for c in p]
                    canvas.create_polygon(flat_b, fill="#11111B", outline="#000000", width=1)
                if sticker is not None:
                    s_pts, solid_hex, mult, _, _, letter, lpos = sticker
                    flat_s = [c for p in s_pts for c in p]
                    fill_col = self._shade_hex(solid_hex, mult)
                    canvas.create_polygon(flat_s, fill=fill_col, outline="#181926", width=1)
                    if letter and self.show_letters_var.get():
                        letters_to_draw.append((lpos[0], lpos[1], letter))

        for lx, ly, letter in letters_to_draw:
            self._draw_shadow_text(canvas, lx, ly, letter, font=("Segoe UI", letter_size, "bold"))

        # High-visibility uppercase FRONT & TOP pill badges (no arrows)
        if self.show_labels_var.get():
            sel_front = self.front_var.get()
            sel_top = self.top_var.get()
            v_F = FACE_DEFS[sel_front]["normal"]
            v_U = FACE_DEFS[sel_top]["normal"]
            badge_sz = max(10, min(17, int(scale * 0.135)))

            for f_norm, text_lbl, accent in ((v_F, "FRONT", "#FFFFFF"), (v_U, "TOP", "#00F5D4")):
                fn_cam = mat_vec(rot_mat, f_norm)
                to_cam = (cam_pos[0] - fn_cam[0], cam_pos[1] - fn_cam[1], cam_pos[2] - fn_cam[2])
                if vec_dot(fn_cam, to_cam) > 0.18:
                    bx, by = self._project(mat_vec(rot_mat, vec_scale(f_norm, 1.04)), cx, cy, scale)
                    self._draw_face_badge(canvas, bx, by, text_lbl, ("Segoe UI", badge_sz, "bold"), fg=accent, border=accent)

        if title:
            canvas.create_text(10, 8, text=title, anchor="nw", font=("Segoe UI", 9, "bold"), fill="#9399B2")

    def _paste_warped_sticker(self, dst_img, src_img, dst_pts, src_uvs, light_mult):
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
        src_px = [(u * (sw - 1), v * (sh - 1)) for u, v in src_uvs]

        # Handle 3-vertex Skewb triangles by projecting onto enclosing quad or fallback polygon
        if len(local_dst) == 3:
            # Synthesize 4th parallelogram point so perspective matrix is full-rank
            p0, p1, p2 = local_dst
            p3 = (p0[0] + p2[0] - p1[0], p0[1] + p2[1] - p1[1])
            u0, u1, u2 = src_px
            u3 = (u0[0] + u2[0] - u1[0], u0[1] + u2[1] - u1[1])
            quad_dst = [p0, p1, p2, p3]
            quad_src = [u0, u1, u2, u3]
        else:
            quad_dst = local_dst
            quad_src = src_px

        try:
            coeffs = compute_perspective_coeffs(quad_dst, quad_src)
        except Exception:
            return

        warped = src_img.transform((bw, bh), Image.Transform.PERSPECTIVE, coeffs, resample=Image.Resampling.BILINEAR)

        if light_mult is not None:
            arr = np.array(warped, dtype=np.float32)
            arr[:, :, :3] = np.clip(arr[:, :, :3] * light_mult, 0, 255)
            warped = Image.fromarray(arr.astype(np.uint8), "RGBA")

        mask = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(mask).polygon(local_dst, fill=255)
        dst_img.paste(warped, (min_x, min_y), mask)

    def _collect_nxn_faces(self, rot_mat, cx, cy, scale, cam_pos):
        n = self.nxn_cube.n
        half_cubie = 1.0 / n
        unit_step = 1.0 / n
        anim = self.anim_state if (self.anim_state and self.anim_state["puzzle"] == "NxN") else None

        sel_front = self.front_var.get()
        sel_top = self.top_var.get()
        v_F = FACE_DEFS[sel_front]["normal"]
        v_U = FACE_DEFS[sel_top]["normal"]
        labels_on = self.show_labels_var.get()

        draw_items = []
        for cubie in self.nxn_cube.cubies:
            ix, iy, iz = cubie["pos"]
            center = (ix * unit_step, iy * unit_step, iz * unit_step)
            is_moving = anim is not None and anim["pred"](cubie["pos"])
            c_pos = rotate_axis_angle(center, anim["axis"], anim["current_angle"]) if is_moving else center

            for norm, (u_vec, v_vec) in CUBIE_BASIS.items():
                has_sticker = norm in cubie["stickers"]
                # Skip invisible interior faces when stationary (huge speedup on 6x6/7x7!)
                if not has_sticker and anim is None:
                    continue

                if is_moving:
                    fn = rotate_axis_angle(norm, anim["axis"], anim["current_angle"])
                    fu = rotate_axis_angle(u_vec, anim["axis"], anim["current_angle"])
                    fv = rotate_axis_angle(v_vec, anim["axis"], anim["current_angle"])
                else:
                    fn, fu, fv = norm, u_vec, v_vec

                fn_cam = mat_vec(rot_mat, fn)
                face_center = vec_add(c_pos, vec_scale(fn, half_cubie))
                fc_cam = mat_vec(rot_mat, face_center)
                to_cam = (cam_pos[0] - fc_cam[0], cam_pos[1] - fc_cam[1], cam_pos[2] - fc_cam[2])
                if vec_dot(fn_cam, to_cam) <= 0:
                    continue

                dist_sq = to_cam[0] ** 2 + to_cam[1] ** 2 + to_cam[2] ** 2
                mult = self._compute_light_mult(fn_cam)

                base_pts = [
                    self._project(mat_vec(rot_mat, vec_add(face_center, vec_add(vec_scale(fu, su * half_cubie), vec_scale(fv, sv * half_cubie)))), cx, cy, scale)
                    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                ]

                sticker = None
                if has_sticker:
                    st = cubie["stickers"][norm]
                    orig_f = st["orig_face"]
                    seamless = self.skins.face_is_seamless(orig_f)
                    pad = 0.0 if seamless else (half_cubie * 0.14)
                    s_half = half_cubie - pad
                    s_center = vec_add(c_pos, vec_scale(fn, half_cubie + 0.002))

                    # Corners ordered Top-Left, Bottom-Left, Bottom-Right, Top-Right in face (u, v)
                    s_pts = [
                        self._project(mat_vec(rot_mat, vec_add(s_center, vec_add(vec_scale(fu, su * s_half), vec_scale(fv, sv * s_half)))), cx, cy, scale)
                        for su, sv in ((-1, 1), (-1, -1), (1, -1), (1, 1))
                    ]

                    tex_img = self.skins.get_active_image(orig_f)
                    src_uvs = None
                    if tex_img is not None:
                        if self.skins.faces[orig_f]["mode"] == "Repeat Sticker":
                            u0, u1, v0, v1 = 0.0, 1.0, 0.0, 1.0
                        else:
                            col, row = st["col"], st["row"]
                            u0, u1 = col / n, (col + 1) / n
                            v0, v1 = row / n, (row + 1) / n
                        uv_corners = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
                        # Rotate UV corners back to match sticker's physical rotation steps
                        rot_k = st["rot_steps"] % 4
                        src_uvs = uv_corners[rot_k:] + uv_corners[:rot_k]

                    lpos_3d = s_center
                    if st["letter"] and labels_on and not is_moving:
                        if norm == v_F:
                            lpos_3d = vec_add(s_center, vec_scale(v_U, -0.58))
                        elif norm == v_U:
                            lpos_3d = vec_add(s_center, vec_scale(v_F, -0.58))
                    lpos = self._project(mat_vec(rot_mat, lpos_3d), cx, cy, scale)

                    sticker = (s_pts, st["color"], mult, tex_img, src_uvs, st["letter"], lpos)

                draw_items.append((-dist_sq, base_pts, sticker))
        return draw_items

    def _collect_skewb_faces(self, rot_mat, cx, cy, scale, cam_pos):
        anim = self.anim_state if (self.anim_state and self.anim_state["puzzle"] == "Skewb") else None
        sel_front = self.front_var.get()
        sel_top = self.top_var.get()
        v_F = FACE_DEFS[sel_front]["normal"]
        v_U = FACE_DEFS[sel_top]["normal"]
        labels_on = self.show_labels_var.get()

        draw_items = []
        # Base black cube faces so Skewb body is always solid during diagonal splits
        if anim is None:
            for fkey in FACE_ORDER:
                fdef = FACE_DEFS[fkey]
                fn = fdef["normal"]
                fu, fv = CUBIE_BASIS[fn]
                fn_cam = mat_vec(rot_mat, fn)
                fc_cam = fn_cam
                to_cam = (cam_pos[0] - fc_cam[0], cam_pos[1] - fc_cam[1], cam_pos[2] - fc_cam[2])
                if vec_dot(fn_cam, to_cam) > 0:
                    dist_sq = to_cam[0] ** 2 + to_cam[1] ** 2 + to_cam[2] ** 2 + 0.05
                    b_pts = [
                        self._project(mat_vec(rot_mat, vec_add(fn, vec_add(vec_scale(fu, su), vec_scale(fv, sv)))), cx, cy, scale)
                        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ]
                    draw_items.append((-dist_sq, b_pts, None))

        for p in self.skewb_cube.pieces:
            is_moving = anim is not None and anim["pred"](p)
            norm = rotate_axis_angle(p["normal"], anim["axis"], anim["current_angle"]) if is_moving else p["normal"]
            verts = [rotate_axis_angle(v, anim["axis"], anim["current_angle"]) for v in p["verts_3d"]] if is_moving else p["verts_3d"]
            cen = rotate_axis_angle(p["centroid"], anim["axis"], anim["current_angle"]) if is_moving else p["centroid"]

            fn_cam = mat_vec(rot_mat, norm)
            fc_cam = mat_vec(rot_mat, cen)
            to_cam = (cam_pos[0] - fc_cam[0], cam_pos[1] - fc_cam[1], cam_pos[2] - fc_cam[2])
            if vec_dot(fn_cam, to_cam) <= 0:
                continue

            dist_sq = to_cam[0] ** 2 + to_cam[1] ** 2 + to_cam[2] ** 2
            mult = self._compute_light_mult(fn_cam)
            orig_f = p["orig_face"]
            seamless = self.skins.face_is_seamless(orig_f)

            # Inset vertices slightly toward centroid for Skewb plastic gaps
            gap_k = 1.0 if seamless else 0.90
            s_verts = [
                vec_add(cen, vec_scale(vec_add(v, vec_scale(cen, -1)), gap_k))
                for v in verts
            ]
            s_verts = [vec_add(v, vec_scale(norm, 0.003)) for v in s_verts]
            s_pts = [self._project(mat_vec(rot_mat, v), cx, cy, scale) for v in s_verts]

            tex_img = self.skins.get_active_image(orig_f)
            src_uvs = p["uvs"] if tex_img is not None else None

            lpos_3d = vec_add(cen, vec_scale(norm, 0.005))
            if p["letter"] and labels_on and not is_moving:
                if norm == v_F:
                    lpos_3d = vec_add(lpos_3d, vec_scale(v_U, -0.58))
                elif norm == v_U:
                    lpos_3d = vec_add(lpos_3d, vec_scale(v_F, -0.58))
            lpos = self._project(mat_vec(rot_mat, lpos_3d), cx, cy, scale)

            sticker = (s_pts, p["color"], mult, tex_img, src_uvs, p["letter"], lpos)
            base_pts = [self._project(mat_vec(rot_mat, v), cx, cy, scale) for v in verts] if anim is not None else None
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
    root = tb.Window()
    app = RubiksCubeApp(root)
    root.mainloop()
