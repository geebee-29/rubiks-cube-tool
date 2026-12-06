# cube_engine.py — Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 (v8.0)
# Section 2: 3D Math, 24-Orientation Notation Translation, NxN Cube State (2x2x2–7x7x7).
# Pure Python — zero Qt imports.

import math
import re
from collections import deque

from cube_data import (
    CUBIE_BASIS,
    FACE_DEFS,
    FACE_ORDER,
    NXN_MOVE_REGEX,
    NXN_TOKEN_GROUP_REGEX,
)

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


