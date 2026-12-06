# cube_io.py — Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 (v8.1)
# Section 3: Settings Persistence, Algorithm Libraries, csTimer Parser, Scrambles & Colour Helpers.
# Pure Python — zero Qt imports.

import csv
import json
import os
import random
import re

from cube_data import (
    APP_DIR,
    APP_VERSION,
    BUILTIN_SCHEMES,
    DEFAULT_ALG_FONT,
    DEFAULT_PROJECTION,
    DEFAULT_THEME,
    DEFAULT_VIEW_ELEV,
    DEFAULT_VIEW_YAW,
    FACE_DEFS,
    FACE_ORDER,
    MAX_ALG_FONT,
    MIN_ALG_FONT,
    NXN_MOVE_REGEX,
    OUTPUT_META,
    SETTINGS_FILE,
    SKIN_FACE_ORDER,
)
from cube_engine import parse_algorithm_multiline, vec_dot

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
        "show_welcome": True,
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
            d["show_welcome"] = bool(d.get("show_welcome", True))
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


