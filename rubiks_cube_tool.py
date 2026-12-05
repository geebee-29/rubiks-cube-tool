import json
import math
import os
import re
import time
import tkinter as tk
from collections import deque
from tkinter import ttk

# ==============================================================================
# Constants & Cube Geometry
# ==============================================================================

# Standard WCA starting orientation:
#   +X = R (Red),   -X = L (Orange)
#   +Y = U (White), -Y = D (Yellow)
#   +Z = F (Green), -Z = B (Blue)
FACE_DEFS = {
    "F": {"name": "Green (F)",  "color": "#009E60", "normal": (0, 0, 1),  "u": (1, 0, 0),  "v": (0, 1, 0)},
    "B": {"name": "Blue (B)",   "color": "#0051BA", "normal": (0, 0, -1), "u": (-1, 0, 0), "v": (0, 1, 0)},
    "U": {"name": "White (U)",  "color": "#F5F5F5", "normal": (0, 1, 0),  "u": (1, 0, 0),  "v": (0, 0, -1)},
    "D": {"name": "Yellow (D)", "color": "#FFD500", "normal": (0, -1, 0), "u": (1, 0, 0),  "v": (0, 0, 1)},
    "R": {"name": "Red (R)",    "color": "#C41E3A", "normal": (1, 0, 0),  "u": (0, 0, -1), "v": (0, 1, 0)},
    "L": {"name": "Orange (L)", "color": "#FF5800", "normal": (-1, 0, 0), "u": (0, 0, 1),  "v": (0, 1, 0)},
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

MOVE_REGEX = re.compile(r"([RLUDFB]w?|[rludfbMESxyz])(2'?|['’])?")

DEFAULT_ALGORITHMS = [
    {"name": "Sexy Move", "alg": "R U R' U'"},
    {"name": "Sune", "alg": "R U R' U\nR U2 R'"},
    {"name": "T-Perm", "alg": "R U R' U'\nR' F R2 U'\nR' U' R U\nR' F'"},
    {"name": "H-Perm", "alg": "M2 U M2 U2\nM2 U M2"},
]

SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rubiks_algorithms.json")


# ==============================================================================
# 3D Math Helpers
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
        res = (
            axis[0] * d - cr[0],
            axis[1] * d - cr[1],
            axis[2] * d - cr[2],
        )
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


# ==============================================================================
# Cube Orientation & Multi-line Algorithm Logic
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


def parse_algorithm_line(text):
    tokens = []
    pos = 0
    invalid = []
    for match in MOVE_REGEX.finditer(text):
        gap = text[pos:match.start()].strip()
        if gap:
            invalid.append(gap)
        base = match.group(1)
        mod = match.group(2) or ""
        if mod == "’":
            mod = "'"
        elif mod == "2'":
            mod = "2"
        tokens.append((base, mod))
        pos = match.end()
    tail = text[pos:].strip()
    if tail:
        invalid.append(tail)
    return tokens, invalid


def parse_algorithm_multiline(text):
    lines = text.splitlines() if text else []
    parsed_lines = []
    all_invalid = []
    for line in lines:
        toks, inv = parse_algorithm_line(line)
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
    v_F = FACE_DEFS[front_face]["normal"]
    v_U = FACE_DEFS[top_face]["normal"]
    v_R = vec_cross(v_U, v_F)

    new_basis = {
        "R": v_R,
        "L": vec_scale(v_R, -1),
        "U": v_U,
        "D": vec_scale(v_U, -1),
        "F": v_F,
        "B": vec_scale(v_F, -1),
    }

    def find_new_face(axis_orig):
        for face, vec in new_basis.items():
            if vec == axis_orig:
                return face
        return None

    out = []
    for base, mod in tokens:
        axis_orig = MOVE_AXIS_ORIG[base]
        new_face = find_new_face(axis_orig)

        if base in ("R", "L", "U", "D", "F", "B"):
            out.append((new_face, mod))
        elif base in ("r", "l", "u", "d", "f", "b"):
            out.append((new_face.lower(), mod))
        elif base in ("Rw", "Lw", "Uw", "Dw", "Fw", "Bw"):
            out.append((f"{new_face}w", mod))
        elif base in ("M", "E", "S"):
            if new_face in ("L", "R"):
                mapped, flip = ("M", new_face == "R")
            elif new_face in ("D", "U"):
                mapped, flip = ("E", new_face == "U")
            else:
                mapped, flip = ("S", new_face == "B")
            out.append((mapped, invert_modifier(mod) if flip else mod))
        elif base in ("x", "y", "z"):
            if new_face in ("R", "L"):
                mapped, flip = ("x", new_face == "L")
            elif new_face in ("U", "D"):
                mapped, flip = ("y", new_face == "D")
            else:
                mapped, flip = ("z", new_face == "B")
            out.append((mapped, invert_modifier(mod) if flip else mod))
    return out


def mirror_left_right_tokens(tokens):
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
        new_base, flip = swap_map[base]
        out.append((new_base, invert_modifier(mod) if flip else mod))
    return out


def reverse_order_lines(lines_of_tokens):
    """Reverse move order across all lines while preserving line chunking."""
    return [list(reversed(toks)) for toks in reversed(lines_of_tokens) if toks or len(lines_of_tokens) == 1]


def reverse_inverse_lines(lines_of_tokens):
    """True mathematical inverse (undo) across all lines while preserving line chunking."""
    return [
        [(b, invert_modifier(m)) for b, m in reversed(toks)]
        for toks in reversed(lines_of_tokens)
        if toks or len(lines_of_tokens) == 1
    ]


def move_to_rotation_spec(base, mod, frame_front, frame_top):
    v_F = FACE_DEFS[frame_front]["normal"]
    v_U = FACE_DEFS[frame_top]["normal"]
    v_R = vec_cross(v_U, v_F)

    axes = {
        "R": v_R, "L": vec_scale(v_R, -1),
        "U": v_U, "D": vec_scale(v_U, -1),
        "F": v_F, "B": vec_scale(v_F, -1),
    }

    if base in ("R", "L", "U", "D", "F", "B"):
        axis = axes[base]
        pred = lambda pos, ax=axis: vec_dot(pos, ax) == 1
    elif base in ("r", "l", "u", "d", "f", "b") or base in ("Rw", "Lw", "Uw", "Dw", "Fw", "Bw"):
        axis = axes[base[0].upper()]
        pred = lambda pos, ax=axis: vec_dot(pos, ax) >= 0
    elif base == "M":
        axis = axes["L"]
        pred = lambda pos, ax=axis: vec_dot(pos, ax) == 0
    elif base == "E":
        axis = axes["D"]
        pred = lambda pos, ax=axis: vec_dot(pos, ax) == 0
    elif base == "S":
        axis = axes["F"]
        pred = lambda pos, ax=axis: vec_dot(pos, ax) == 0
    elif base == "x":
        axis = axes["R"]
        pred = lambda pos: True
    elif base == "y":
        axis = axes["U"]
        pred = lambda pos: True
    elif base == "z":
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


# ==============================================================================
# 3x3x3 Cubie State Model
# ==============================================================================

class CubeState:
    def __init__(self):
        self.cubies = []
        self.reset()

    def reset(self):
        self.cubies = []
        normal_to_face = {FACE_DEFS[f]["normal"]: f for f in FACE_ORDER}
        for ix in (-1, 0, 1):
            for iy in (-1, 0, 1):
                for iz in (-1, 0, 1):
                    if (ix, iy, iz) == (0, 0, 0):
                        continue
                    stickers = {}
                    for norm, fkey in normal_to_face.items():
                        if (ix * norm[0] + iy * norm[1] + iz * norm[2]) == 1:
                            is_center = (abs(ix) + abs(iy) + abs(iz)) == 1
                            stickers[norm] = (FACE_DEFS[fkey]["color"], fkey if is_center else None)
                    self.cubies.append({"pos": (ix, iy, iz), "stickers": stickers})

    def apply_move(self, axis, pred, cw_quarters):
        for c in self.cubies:
            if pred(c["pos"]):
                c["pos"] = rotate_int_90(c["pos"], axis, cw_quarters)
                c["stickers"] = {
                    rotate_int_90(norm, axis, cw_quarters): val
                    for norm, val in c["stickers"].items()
                }


# ==============================================================================
# Main Application GUI
# ==============================================================================

PLAY_SOURCES = [
    ("Original Algorithm", "orig"),
    ("Re-oriented (Selected F/T)", "reoriented"),
    ("Swapped L/R (Selected F/T)", "mirror_sel"),
    ("Swapped L/R (Original)", "mirror_orig"),
    ("Reverse Order", "rev_order"),
    ("True Undo / Inverse", "undo"),
]


class RubiksCubeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("3D Rubik's Cube Orientation, Library & Animator")
        self.root.geometry("1260x830")
        self.root.minsize(1000, 680)

        self.saved_algs = self._load_algorithms()
        self.selected_alg_index = 1 if self.saved_algs else 0

        # Orientation & display flags
        self.front_var = tk.StringVar(value="F")
        self.top_var = tk.StringVar(value="U")
        self.show_labels_var = tk.BooleanVar(value=True)
        self.show_letters_var = tk.BooleanVar(value=True)
        self.rear_split_var = tk.IntVar(value=30)  # discrete 0..60% in steps of 5
        self.split_label_var = tk.StringVar(value="Rear 30% | Main 70%")

        # Editable Name & Algorithm state
        self.alg_name_var = tk.StringVar()
        self.save_status_var = tk.StringVar()
        self._updating_alg_widget = False

        # Telemetry strings
        self.euler_var = tk.StringVar()
        self.axis_angle_var = tk.StringVar()
        self.view_facing_var = tk.StringVar()
        self.rot_seq_var = tk.StringVar()
        self.face_map_var = tk.StringVar()
        self.parse_warn_var = tk.StringVar()

        # Playback state
        self.cube = CubeState()
        self.play_source_var = tk.StringVar(value=PLAY_SOURCES[0][0])
        self.speed_var = tk.DoubleVar(value=1.0)
        self.speed_label_var = tk.StringVar(value="1.0x")
        self.step_status_var = tk.StringVar(value="Step 0 / 0")
        self.play_tokens = []
        self.play_frame = ("F", "U")
        self.play_step = 0
        self.is_playing = False
        self.play_dir = 1
        self.anim_state = None
        self.anim_after_id = None

        # 3D camera state
        self.rot_matrix = self._tilted_matrix_for("F", "U")
        self.zoom = 1.0
        self.drag_mode = None
        self.last_mouse = (0, 0)

        self.output_widgets = {}

        self._build_ui()
        self._refresh_alg_dropdown(select_index=self.selected_alg_index)
        self._update_top_options()
        self._update_outputs()
        self._layout_viewports()
        self._render_cubes()

    # --------------------------------------------------------------------------
    # Persistence
    # --------------------------------------------------------------------------

    def _load_algorithms(self):
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list) and all("name" in d and "alg" in d for d in data):
                    return data
            except Exception:
                pass
        return [dict(item) for item in DEFAULT_ALGORITHMS]

    def _save_algorithms(self):
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(self.saved_algs, f, indent=2)
        except Exception:
            pass

    def _tilted_matrix_for(self, front_face, top_face, flat=False):
        v_F = FACE_DEFS[front_face]["normal"]
        v_U = FACE_DEFS[top_face]["normal"]
        v_R = vec_cross(v_U, v_F)
        M_flat = [list(v_R), list(v_U), list(v_F)]
        if flat:
            return M_flat
        return mat_mul(rot_x(math.radians(22)), mat_mul(rot_y(math.radians(-28)), M_flat))

    # --------------------------------------------------------------------------
    # UI Construction
    # --------------------------------------------------------------------------

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=8)
        main.pack(fill=tk.BOTH, expand=True)

        # LEFT SIDE: Top Discrete Split Slider + Dual 3D Viewports + Playback + Telemetry
        left = ttk.Frame(main)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        # Discrete Top Slider Bar for Rear / Main View sizing
        split_bar = ttk.Frame(left)
        split_bar.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(split_bar, text="View Split:", font=("TkDefaultFont", 8)).pack(side=tk.LEFT)
        self.split_scale = tk.Scale(
            split_bar,
            from_=0,
            to=60,
            resolution=5,
            orient=tk.HORIZONTAL,
            variable=self.rear_split_var,
            showvalue=False,
            sliderlength=16,
            width=10,
            bd=0,
            highlightthickness=0,
            command=self._on_split_changed,
        )
        self.split_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 8))
        ttk.Label(split_bar, textvariable=self.split_label_var, font=("Consolas", 8), width=20, anchor="e").pack(side=tk.RIGHT)

        # Dual 3D Viewport Container
        self.viewport_frame = tk.Frame(left, bg="#313244", bd=1, relief=tk.SOLID)
        self.viewport_frame.pack(fill=tk.BOTH, expand=True)
        self.viewport_frame.bind("<Configure>", lambda _e: (self._layout_viewports(), self._render_cubes()))

        self.rear_canvas = tk.Canvas(self.viewport_frame, bg="#141520", highlightthickness=0)
        self.divider_line = tk.Frame(self.viewport_frame, bg="#313244", width=2)
        self.main_canvas = tk.Canvas(self.viewport_frame, bg="#181926", highlightthickness=0)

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
            text="Mouse (either view): Left-drag = Orbit  |  Right-drag (or Shift+Left-drag) = Roll  |  Scroll = Zoom",
            foreground="#666",
            font=("TkDefaultFont", 8),
        ).pack(anchor="w", pady=(3, 4))

        # Playback & Step Controls
        play_box = ttk.LabelFrame(left, text="Algorithm Playback & Step Controls", padding=7)
        play_box.pack(fill=tk.X, pady=(0, 6))

        src_row = ttk.Frame(play_box)
        src_row.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(src_row, text="Play Source:").pack(side=tk.LEFT)
        self.play_source_combo = ttk.Combobox(
            src_row,
            textvariable=self.play_source_var,
            values=[label for label, _ in PLAY_SOURCES],
            state="readonly",
            width=26,
        )
        self.play_source_combo.pack(side=tk.LEFT, padx=(6, 12))
        self.play_source_combo.bind("<<ComboboxSelected>>", lambda _e: self._sync_playback_sequence(reset_cube=True))

        ttk.Label(src_row, textvariable=self.step_status_var, font=("Consolas", 10, "bold")).pack(side=tk.RIGHT)

        self.token_text = tk.Text(
            play_box,
            height=2,
            wrap=tk.WORD,
            font=("Consolas", 10, "bold"),
            bg="#1E1E2E",
            fg="#CDD6F4",
            relief=tk.FLAT,
            padx=6,
            pady=4,
            cursor="arrow",
        )
        self.token_text.pack(fill=tk.X, pady=(0, 6))
        self.token_text.tag_configure("done", foreground="#A6E3A1")
        self.token_text.tag_configure("current", background="#F9E2AF", foreground="#11111B")
        self.token_text.tag_configure("todo", foreground="#CDD6F4")
        self.token_text.config(state=tk.DISABLED)

        ctrl_row = ttk.Frame(play_box)
        ctrl_row.pack(fill=tk.X)
        ttk.Button(ctrl_row, text="|< Reset", width=8, command=self._reset_cube_playback).pack(side=tk.LEFT, padx=(0, 2))
        ttk.Button(ctrl_row, text="< Step", width=7, command=self._step_backward).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="◀ Play Back", width=11, command=self._play_backward).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="⏸ Pause", width=8, command=self._pause_playback).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="Play Fwd ▶", width=11, command=self._play_forward).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl_row, text="Step >", width=7, command=self._step_forward).pack(side=tk.LEFT, padx=(2, 8))

        ttk.Label(ctrl_row, text="Speed:").pack(side=tk.LEFT)
        ttk.Scale(
            ctrl_row, from_=0.2, to=4.0, variable=self.speed_var, orient=tk.HORIZONTAL, length=85,
            command=lambda _v: self.speed_label_var.set(f"{self.speed_var.get():.1f}x"),
        ).pack(side=tk.LEFT, padx=(4, 4))
        ttk.Label(ctrl_row, textvariable=self.speed_label_var, width=5, font=("Consolas", 9)).pack(side=tk.LEFT)

        # Live Telemetry
        telem = ttk.LabelFrame(left, text="Live Cube Angle & View Telemetry", padding=7)
        telem.pack(fill=tk.X)

        ttk.Label(telem, text="Euler (Pitch / Yaw / Roll):").grid(row=0, column=0, sticky="w")
        ttk.Label(telem, textvariable=self.euler_var, font=("Consolas", 9, "bold")).grid(row=0, column=1, sticky="w", padx=8)

        ttk.Label(telem, text="Total Rotation (Angle & Axis):").grid(row=1, column=0, sticky="w", pady=(2, 0))
        ttk.Label(telem, textvariable=self.axis_angle_var, font=("Consolas", 9)).grid(row=1, column=1, sticky="w", padx=8, pady=(2, 0))

        ttk.Label(telem, text="Current View Facing:").grid(row=2, column=0, sticky="w", pady=(2, 0))
        view_row = ttk.Frame(telem)
        view_row.grid(row=2, column=1, sticky="ew", padx=8, pady=(2, 0))
        ttk.Label(view_row, textvariable=self.view_facing_var, font=("Consolas", 9, "bold")).pack(side=tk.LEFT)
        ttk.Button(view_row, text="Set Selected from View", command=self._set_selected_from_view).pack(side=tk.RIGHT, padx=(8, 0))
        telem.columnconfigure(1, weight=1)

        # RIGHT SIDE: Thinner (~325px) Scrollable Column
        right_outer = ttk.Frame(main, width=332)
        right_outer.pack(side=tk.RIGHT, fill=tk.Y)
        right_outer.pack_propagate(False)

        right_canvas = tk.Canvas(right_outer, highlightthickness=0, bd=0)
        right_scroll = ttk.Scrollbar(right_outer, orient=tk.VERTICAL, command=right_canvas.yview)
        right = ttk.Frame(right_canvas)

        right.bind("<Configure>", lambda _e: right_canvas.configure(scrollregion=right_canvas.bbox("all")))
        right_win_id = right_canvas.create_window((0, 0), window=right, anchor="nw")
        right_canvas.bind("<Configure>", lambda e: right_canvas.itemconfig(right_win_id, width=e.width))
        right_canvas.configure(yscrollcommand=right_scroll.set)

        right_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        right_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Allow mouse-wheel scrolling when hovering over the right panel
        def _on_right_wheel(event):
            right_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        right.bind("<Enter>", lambda _e: right_canvas.bind_all("<MouseWheel>", _on_right_wheel))
        right.bind("<Leave>", lambda _e: right_canvas.unbind_all("<MouseWheel>"))

        # 1. Orientation Selection
        orient_box = ttk.LabelFrame(right, text="1. Reference FRONT & TOP", padding=6)
        orient_box.pack(fill=tk.X, pady=(0, 5), padx=(0, 3))

        face_choices = [f"{k} — {FACE_DEFS[k]['name']}" for k in FACE_ORDER]

        ttk.Label(orient_box, text="Front:").grid(row=0, column=0, sticky="w")
        self.front_combo = ttk.Combobox(orient_box, values=face_choices, state="readonly", width=18)
        self.front_combo.current(0)
        self.front_combo.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self.front_combo.bind("<<ComboboxSelected>>", self._on_front_selected)

        ttk.Label(orient_box, text="Top:").grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.top_combo = ttk.Combobox(orient_box, state="readonly", width=18)
        self.top_combo.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(4, 0))
        self.top_combo.bind("<<ComboboxSelected>>", self._on_top_selected)

        btn_row = ttk.Frame(orient_box)
        btn_row.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 2))
        ttk.Button(btn_row, text="Snap 3/4", command=lambda: self._snap_view(flat=False)).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))
        ttk.Button(btn_row, text="Snap Flat", command=lambda: self._snap_view(flat=True)).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        ttk.Button(btn_row, text="Reset", command=self._reset_default).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(2, 0))

        chk_row = ttk.Frame(orient_box)
        chk_row.grid(row=3, column=0, columnspan=2, sticky="w", pady=(2, 0))
        ttk.Checkbutton(chk_row, text="FRONT/TOP Labels", variable=self.show_labels_var, command=self._render_cubes).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Checkbutton(chk_row, text="Center Letters", variable=self.show_letters_var, command=self._render_cubes).pack(side=tk.LEFT)
        orient_box.columnconfigure(1, weight=1)

        # 2. Relative to Start
        rel_box = ttk.LabelFrame(right, text="2. vs Start (F=Green, U=White)", padding=6)
        rel_box.pack(fill=tk.X, pady=(0, 5), padx=(0, 3))

        ttk.Label(rel_box, text="Rotation:").grid(row=0, column=0, sticky="w")
        ttk.Label(rel_box, textvariable=self.rot_seq_var, font=("Consolas", 9, "bold"), foreground="#0051BA").grid(row=0, column=1, sticky="w", padx=4)

        ttk.Label(rel_box, text="Mapping:").grid(row=1, column=0, sticky="w", pady=(2, 0))
        ttk.Label(rel_box, textvariable=self.face_map_var, font=("Consolas", 8), wraplength=220).grid(row=1, column=1, sticky="w", padx=4, pady=(2, 0))
        rel_box.columnconfigure(1, weight=1)

        # 3. Algorithm Library & Multi-line Outputs
        alg_box = ttk.LabelFrame(right, text="3. Algorithms (Multi-line) & Outputs", padding=6)
        alg_box.pack(fill=tk.BOTH, expand=True, padx=(0, 3))

        sel_row = ttk.Frame(alg_box)
        sel_row.pack(fill=tk.X, pady=(0, 3))
        ttk.Label(sel_row, text="Select:").pack(side=tk.LEFT)
        self.alg_dropdown = ttk.Combobox(sel_row, state="readonly")
        self.alg_dropdown.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))
        self.alg_dropdown.bind("<<ComboboxSelected>>", self._on_alg_dropdown_selected)

        btn_lib_row = ttk.Frame(alg_box)
        btn_lib_row.pack(fill=tk.X, pady=(0, 4))
        self.save_btn = ttk.Button(btn_lib_row, text="Update Alg", command=self._on_save_or_update_alg)
        self.save_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))
        self.del_btn = ttk.Button(btn_lib_row, text="Delete", width=8, command=self._on_delete_alg)
        self.del_btn.pack(side=tk.RIGHT, padx=(2, 0))

        name_row = ttk.Frame(alg_box)
        name_row.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(name_row, text="Name:").pack(side=tk.LEFT)
        self.name_entry = ttk.Entry(name_row, textvariable=self.alg_name_var, font=("TkDefaultFont", 9))
        self.name_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

        ttk.Label(alg_box, text="Algorithm (up to 4 lines, e.g. 4–6 moves/line):").pack(anchor="w")
        self.alg_text_widget = tk.Text(
            alg_box,
            height=4,
            wrap=tk.WORD,
            font=("Consolas", 9),
            relief=tk.SOLID,
            bd=1,
            padx=4,
            pady=3,
        )
        self.alg_text_widget.pack(fill=tk.X, pady=(2, 2))
        self.alg_text_widget.bind("<<Modified>>", self._on_alg_widget_modified)
        self.alg_name_var.trace_add("write", lambda *_: self._check_dirty_state())

        ttk.Label(alg_box, textvariable=self.save_status_var, foreground="#0051BA", font=("TkDefaultFont", 8), wraplength=280).pack(anchor="w")
        ttk.Label(alg_box, textvariable=self.parse_warn_var, foreground="#C41E3A", font=("TkDefaultFont", 8), wraplength=280).pack(anchor="w")

        self._add_multiline_output(alg_box, "reoriented", "Re-oriented (Selected F/T):", height=3)
        self._add_multiline_output(alg_box, "mirror_sel", "Swapped L/R (Selected F/T):", height=3)
        self._add_multiline_output(alg_box, "mirror_orig", "Swapped L/R (Original):", height=3)
        self._add_multiline_output(alg_box, "rev_order", "Reverse Order (R U R' U' → U' R' U R):", height=3)
        self._add_multiline_output(alg_box, "undo", "True Undo / Inverse (→ U R U' R'):", height=3)

    def _add_multiline_output(self, parent, key, label, height=3):
        hdr = ttk.Frame(parent)
        hdr.pack(fill=tk.X, pady=(5, 1))
        ttk.Label(hdr, text=label, font=("TkDefaultFont", 8, "bold")).pack(side=tk.LEFT)
        ttk.Button(hdr, text="Copy", width=5, command=lambda k=key: self._copy_output(k)).pack(side=tk.RIGHT)

        txt = tk.Text(
            parent,
            height=height,
            wrap=tk.WORD,
            font=("Consolas", 9),
            bg="#F4F5F7",
            relief=tk.SOLID,
            bd=1,
            padx=4,
            pady=2,
            state=tk.DISABLED,
        )
        txt.pack(fill=tk.X)
        self.output_widgets[key] = txt

    def _set_output_text(self, key, value):
        w = self.output_widgets[key]
        w.config(state=tk.NORMAL)
        w.delete("1.0", tk.END)
        w.insert("1.0", value)
        w.config(state=tk.DISABLED)

    def _copy_output(self, key):
        w = self.output_widgets[key]
        text = w.get("1.0", "end-1c")
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    # --------------------------------------------------------------------------
    # Viewport Split Layout
    # --------------------------------------------------------------------------

    def _on_split_changed(self, _val=None):
        pct = self.rear_split_var.get()
        if pct == 0:
            self.split_label_var.set("Rear Off | Main 100%")
        else:
            self.split_label_var.set(f"Rear {pct}% | Main {100 - pct}%")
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
    # Saved Algorithm Library Management
    # --------------------------------------------------------------------------

    def _get_alg_input_text(self):
        return self.alg_text_widget.get("1.0", "end-1c")

    def _set_alg_input_text(self, val):
        self._updating_alg_widget = True
        self.alg_text_widget.delete("1.0", tk.END)
        self.alg_text_widget.insert("1.0", val)
        self.alg_text_widget.edit_modified(False)
        self._updating_alg_widget = False

    def _on_alg_widget_modified(self, _event=None):
        if self.alg_text_widget.edit_modified():
            self.alg_text_widget.edit_modified(False)
            if not self._updating_alg_widget:
                self._on_alg_text_changed()

    def _refresh_alg_dropdown(self, select_index=0):
        values = ["Add Algorithm"] + [item["name"] for item in self.saved_algs]
        self.alg_dropdown["values"] = values
        select_index = max(0, min(select_index, len(values) - 1))
        self.alg_dropdown.current(select_index)
        self.selected_alg_index = select_index
        self._apply_dropdown_selection(select_index)

    def _on_alg_dropdown_selected(self, _event=None):
        idx = self.alg_dropdown.current()
        self.selected_alg_index = idx
        self._apply_dropdown_selection(idx)

    def _apply_dropdown_selection(self, idx):
        if idx == 0:
            self.alg_name_var.set("")
            self._set_alg_input_text("")
            self.save_btn.config(text="Add Alg")
            self.del_btn.config(state=tk.DISABLED)
            self.save_status_var.set("Enter Name & Algorithm, then click 'Add Alg'.")
            self.name_entry.focus_set()
        else:
            item = self.saved_algs[idx - 1]
            self.alg_name_var.set(item["name"])
            self._set_alg_input_text(item["alg"])
            self.save_btn.config(text="Update Alg")
            self.del_btn.config(state=tk.NORMAL)
            self.save_status_var.set("")
        self._update_outputs()

    def _check_dirty_state(self):
        idx = self.selected_alg_index
        if idx == 0:
            return
        item = self.saved_algs[idx - 1]
        dirty = (self.alg_name_var.get() != item["name"]) or (self._get_alg_input_text() != item["alg"])
        self.save_status_var.set("* Unsaved edits — click 'Update Alg'" if dirty else "")

    def _on_alg_text_changed(self):
        self._check_dirty_state()
        self._update_outputs()

    def _on_save_or_update_alg(self):
        name = self.alg_name_var.get().strip()
        alg = self._get_alg_input_text().strip()
        if not name:
            self.save_status_var.set("Please enter an algorithm name.")
            self.name_entry.focus_set()
            return

        idx = self.selected_alg_index
        if idx == 0:
            self.saved_algs.append({"name": name, "alg": alg})
            self._save_algorithms()
            self._refresh_alg_dropdown(select_index=len(self.saved_algs))
            self.save_status_var.set(f"Added '{name}'.")
        else:
            self.saved_algs[idx - 1] = {"name": name, "alg": alg}
            self._save_algorithms()
            self._refresh_alg_dropdown(select_index=idx)
            self.save_status_var.set(f"Updated '{name}'.")

    def _on_delete_alg(self):
        idx = self.selected_alg_index
        if idx <= 0:
            return
        removed = self.saved_algs.pop(idx - 1)
        self._save_algorithms()
        next_idx = min(idx, len(self.saved_algs))
        self._refresh_alg_dropdown(select_index=next_idx)
        self.save_status_var.set(f"Deleted '{removed['name']}'.")

    # --------------------------------------------------------------------------
    # Orientation & Output Computation
    # --------------------------------------------------------------------------

    def _update_top_options(self):
        front = self.front_var.get()
        v_F = FACE_DEFS[front]["normal"]
        valid_tops = [f for f in FACE_ORDER if vec_dot(FACE_DEFS[f]["normal"], v_F) == 0]
        choices = [f"{f} — {FACE_DEFS[f]['name']}" for f in valid_tops]
        self.top_combo["values"] = choices

        current_top = self.top_var.get()
        if current_top not in valid_tops:
            current_top = valid_tops[0]
            self.top_var.set(current_top)

        self.top_combo.current(valid_tops.index(current_top))

    def _on_front_selected(self, _event=None):
        self.front_var.set(self.front_combo.get()[0])
        self._update_top_options()
        self._update_outputs()
        self._render_cubes()

    def _on_top_selected(self, _event=None):
        self.top_var.set(self.top_combo.get()[0])
        self._update_outputs()
        self._render_cubes()

    def _snap_view(self, flat=False):
        self.rot_matrix = self._tilted_matrix_for(self.front_var.get(), self.top_var.get(), flat=flat)
        self._render_cubes()

    def _reset_default(self):
        self.front_var.set("F")
        self.front_combo.current(FACE_ORDER.index("F"))
        self.top_var.set("U")
        self._update_top_options()
        self.zoom = 1.0
        self.rot_matrix = self._tilted_matrix_for("F", "U", flat=False)
        self._update_outputs()
        self._render_cubes()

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

    def _update_outputs(self):
        front = self.front_var.get()
        top = self.top_var.get()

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

        lines_tokens, invalid = parse_algorithm_multiline(self._get_alg_input_text())
        self.parse_warn_var.set(f"Ignored: {' '.join(invalid)}" if invalid else "")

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

        self._set_output_text("reoriented", format_multiline(reoriented_lines))
        self._set_output_text("mirror_sel", format_multiline(mirror_sel_lines))
        self._set_output_text("mirror_orig", format_multiline(mirror_orig_lines))
        self._set_output_text("rev_order", format_multiline(rev_order_lines))
        self._set_output_text("undo", format_multiline(undo_lines))

        self._sync_playback_sequence(reset_cube=True)

    # --------------------------------------------------------------------------
    # Playback & Step Animation Engine
    # --------------------------------------------------------------------------

    def _sync_playback_sequence(self, reset_cube=False):
        self._pause_playback(snap_anim=True)
        label = self.play_source_var.get()
        key = next(k for lbl, k in PLAY_SOURCES if lbl == label)
        tokens, frame = self._computed_tokens[key]
        self.play_tokens = list(tokens)
        self.play_frame = frame
        if reset_cube:
            self.cube.reset()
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
                if idx < self.play_step:
                    tag = "done"
                elif idx == self.play_step:
                    tag = "current"
                else:
                    tag = "todo"
                self.token_text.insert(tk.END, tok, tag)
                if idx < n - 1:
                    self.token_text.insert(tk.END, " ", "todo")
        self.token_text.config(state=tk.DISABLED)

    def _reset_cube_playback(self):
        self._pause_playback(snap_anim=True)
        self.cube.reset()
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
            base, mod = self.play_tokens[self.play_step]
            new_step = self.play_step + 1
        else:
            base, mod = self.play_tokens[self.play_step - 1]
            mod = invert_modifier(mod)
            new_step = self.play_step - 1

        axis, pred, cw_q, target_angle = move_to_rotation_spec(
            base, mod, self.play_frame[0], self.play_frame[1]
        )
        duration = 0.36 / max(0.2, self.speed_var.get())
        self.anim_state = {
            "axis": axis,
            "pred": pred,
            "cw_q": cw_q,
            "target_angle": target_angle,
            "current_angle": 0.0,
            "start_time": time.perf_counter(),
            "duration": duration,
            "next_step": new_step,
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
        self.cube.apply_move(st["axis"], st["pred"], st["cw_q"])
        self.play_step = st["next_step"]
        self._update_token_display()
        self._render_cubes()

    # --------------------------------------------------------------------------
    # Mouse Drag & Zoom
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
        factor = 1.08 if event.delta > 0 else 0.92
        self._adjust_zoom(factor)

    def _adjust_zoom(self, factor):
        self.zoom = max(0.5, min(2.0, self.zoom * factor))
        self._render_cubes()

    # --------------------------------------------------------------------------
    # Dual 3D Rendering (Main View + Complementary Rear View)
    # --------------------------------------------------------------------------

    def _project(self, pt3, cx, cy, scale):
        cam_dist = 6.2
        x, y, z = pt3
        persp = cam_dist / (cam_dist - z)
        return cx + x * scale * persp, cy - y * scale * persp

    def _render_cubes(self):
        # Update live telemetry from Main View
        pitch, yaw, roll = rotation_to_euler_deg(self.rot_matrix)
        self.euler_var.set(f"P: {pitch:+6.1f}°   Y: {yaw:+6.1f}°   R: {roll:+6.1f}°")

        angle, axis = rotation_to_axis_angle(self.rot_matrix)
        self.axis_angle_var.set(f"{angle:5.1f}°  around ({axis[0]:+.2f}, {axis[1]:+.2f}, {axis[2]:+.2f})")

        vf, vt = self._detect_view_faces()
        self.view_facing_var.set(f"Front: {FACE_DEFS[vf]['name']}  |  Top: {FACE_DEFS[vt]['name']}")

        # Render Main View (Right)
        self._render_single_cube(self.main_canvas, self.rot_matrix, title="MAIN VIEW" if self.rear_split_var.get() > 0 else None)

        # Render Rear View (Left — exact remaining 3 faces via 180° Y rotation)
        if self.rear_split_var.get() > 0:
            rear_matrix = mat_mul(rot_y(math.pi), self.rot_matrix)
            self._render_single_cube(self.rear_canvas, rear_matrix, title="REAR VIEW (Opposite 3 Faces)")

    def _render_single_cube(self, canvas, rot_mat, title=None):
        canvas.delete("all")
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 20 or h < 20:
            return

        cx, cy = w / 2.0, h / 2.0
        scale = min(w, h) * 0.24 * self.zoom
        cam_pos = (0.0, 0.0, 6.2)

        half_cubie = 1.0 / 3.0
        sticker_half = half_cubie - 0.05

        sel_front = self.front_var.get()
        sel_top = self.top_var.get()
        v_F = FACE_DEFS[sel_front]["normal"]
        v_U = FACE_DEFS[sel_top]["normal"]
        labels_on = self.show_labels_var.get()

        anim = self.anim_state
        draw_faces = []

        for cubie in self.cube.cubies:
            ix, iy, iz = cubie["pos"]
            center = (ix * 2.0 / 3.0, iy * 2.0 / 3.0, iz * 2.0 / 3.0)
            is_moving = anim is not None and anim["pred"](cubie["pos"])
            c_pos = rotate_axis_angle(center, anim["axis"], anim["current_angle"]) if is_moving else center

            for norm, (u_vec, v_vec) in CUBIE_BASIS.items():
                if is_moving:
                    fn = rotate_axis_angle(norm, anim["axis"], anim["current_angle"])
                    fu = rotate_axis_angle(u_vec, anim["axis"], anim["current_angle"])
                    fv = rotate_axis_angle(v_vec, anim["axis"], anim["current_angle"])
                else:
                    fn, fu, fv = norm, u_vec, v_vec

                fn_cam = mat_vec(rot_mat, fn)
                face_center_cube = vec_add(c_pos, vec_scale(fn, half_cubie))
                fc_cam = mat_vec(rot_mat, face_center_cube)

                to_cam = (cam_pos[0] - fc_cam[0], cam_pos[1] - fc_cam[1], cam_pos[2] - fc_cam[2])
                if vec_dot(fn_cam, to_cam) <= 0:
                    continue

                dist_sq = to_cam[0] ** 2 + to_cam[1] ** 2 + to_cam[2] ** 2

                base_2d = []
                for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p3 = vec_add(
                        face_center_cube,
                        vec_add(vec_scale(fu, su * half_cubie), vec_scale(fv, sv * half_cubie)),
                    )
                    sx, sy = self._project(mat_vec(rot_mat, p3), cx, cy, scale)
                    base_2d.extend([sx, sy])

                sticker_data = None
                if norm in cubie["stickers"]:
                    color, letter = cubie["stickers"][norm]
                    s_center_cube = vec_add(c_pos, vec_scale(fn, half_cubie + 0.003))
                    s_2d = []
                    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        p3 = vec_add(
                            s_center_cube,
                            vec_add(vec_scale(fu, su * sticker_half), vec_scale(fv, sv * sticker_half)),
                        )
                        sx, sy = self._project(mat_vec(rot_mat, p3), cx, cy, scale)
                        s_2d.extend([sx, sy])

                    # Place center letter offset slightly on labeled FRONT/TOP faces so badges don't collide
                    letter_pos_3d = s_center_cube
                    if letter and labels_on and not is_moving:
                        if norm == v_F:
                            letter_pos_3d = vec_add(s_center_cube, vec_scale(v_U, -0.58))
                        elif norm == v_U:
                            letter_pos_3d = vec_add(s_center_cube, vec_scale(v_F, -0.58))

                    tx, ty = self._project(mat_vec(rot_mat, letter_pos_3d), cx, cy, scale)
                    sticker_data = (s_2d, color, letter, (tx, ty))

                draw_faces.append((-dist_sq, base_2d, sticker_data))

        draw_faces.sort(key=lambda item: item[0])

        letter_size = max(8, int(scale * 0.085))
        for _, base_2d, sticker_data in draw_faces:
            canvas.create_polygon(base_2d, fill="#11111B", outline="#000000", width=1)
            if sticker_data is not None:
                s_2d, color, letter, (tx, ty) = sticker_data
                canvas.create_polygon(s_2d, fill=color, outline="#181926", width=1)
                if letter and self.show_letters_var.get():
                    self._draw_shadow_text(canvas, tx, ty, letter, font=("Segoe UI", letter_size, "bold"))

        # Prominent Bold Uppercase FRONT & TOP Badges (No Arrows)
        if labels_on:
            badge_font_size = max(10, min(18, int(scale * 0.115)))
            for f_norm, label_text, accent in (
                (v_F, "FRONT", "#FFFFFF"),
                (v_U, "TOP",   "#00F5D4"),
            ):
                fn_cam = mat_vec(rot_mat, f_norm)
                fc_cam = fn_cam
                to_cam = (cam_pos[0] - fc_cam[0], cam_pos[1] - fc_cam[1], cam_pos[2] - fc_cam[2])
                if vec_dot(fn_cam, to_cam) > 0.15:
                    lx, ly = self._project(mat_vec(rot_mat, vec_scale(f_norm, 1.04)), cx, cy, scale)
                    self._draw_face_badge(
                        canvas, lx, ly, label_text,
                        font=("Segoe UI", badge_font_size, "bold"),
                        fg=accent, border=accent,
                    )

        if title:
            canvas.create_text(10, 10, text=title, anchor="nw", font=("Segoe UI", 9, "bold"), fill="#9399B2")

    def _draw_face_badge(self, canvas, x, y, text, font, fg="#FFFFFF", border="#FFFFFF"):
        txt_id = canvas.create_text(x, y, text=text, font=font, fill=fg)
        bbox = canvas.bbox(txt_id)
        if bbox:
            pad_x, pad_y = 8, 3
            rect_id = canvas.create_rectangle(
                bbox[0] - pad_x, bbox[1] - pad_y,
                bbox[2] + pad_x, bbox[3] + pad_y,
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