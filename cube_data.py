# cube_data.py — Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 (v9.1)
# Section 1: Lightweight Constants, TPS Steps, Keybinds & External Data Loaders.
# Built-in algorithms (data/algorithms/*.json), UI themes (data/themes.json), and
# Help text (data/help/*.txt) are loaded cleanly from external files.
# Pure Python — zero Qt imports.

import json
import os
import re

# ==============================================================================
# SECTION 1: cube_data (Constants & External Data Loaders)
# ==============================================================================

APP_NAME = "Rubik's Cube Algorithm Translator and Solve Playback Machine 9000"
APP_VERSION = "9.1"

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(APP_DIR, "data")
ALG_DATA_DIR = os.path.join(DATA_DIR, "algorithms")
HELP_DATA_DIR = os.path.join(DATA_DIR, "help")
THEMES_FILE = os.path.join(DATA_DIR, "themes.json")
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

# ==============================================================================
# External JSON / Text Data Loaders (Themes, 6 Method Alg Files, 6 Help Files)
# ==============================================================================

_HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_THEME_KEYS = ("bg", "panel", "fg", "input_bg", "input_fg", "border", "accent")
_FALLBACK_THEME_SCHEME = {
    "bg": "#161822",
    "panel": "#1F2230",
    "fg": "#E6EAF2",
    "input_bg": "#272B3B",
    "input_fg": "#F5F7FC",
    "border": "#3A4058",
    "accent": "#60A5FA",
}

BUILTIN_SCHEMES = {DEFAULT_THEME: dict(_FALLBACK_THEME_SCHEME)}


def _sanitize_theme_dict(raw_entry):
    out = dict(_FALLBACK_THEME_SCHEME)
    if isinstance(raw_entry, dict):
        for k in _THEME_KEYS:
            val = raw_entry.get(k)
            if isinstance(val, str):
                s = val.strip()
                if _HEX_COLOR_RE.match(s):
                    out[k] = s
    return out


def reload_themes(path=THEMES_FILE):
    """Load/reload UI themes from data/themes.json into BUILTIN_SCHEMES in-place.
    Returns (theme_count, error_message_or_None). Never leaves BUILTIN_SCHEMES empty.
    """
    err = None
    parsed = {}
    if not os.path.exists(path):
        err = f"Theme file not found: {path}"
    else:
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                err = "themes.json must be a JSON object mapping theme names to color dicts."
            else:
                for name, entry in raw.items():
                    clean_name = str(name).strip()
                    if clean_name and isinstance(entry, dict):
                        parsed[clean_name] = _sanitize_theme_dict(entry)
                if not parsed:
                    err = "themes.json did not contain any valid theme entries."
        except Exception as exc:
            err = f"Could not parse themes.json: {exc}"

    if parsed:
        BUILTIN_SCHEMES.clear()
        BUILTIN_SCHEMES.update(parsed)
    elif not BUILTIN_SCHEMES:
        BUILTIN_SCHEMES[DEFAULT_THEME] = dict(_FALLBACK_THEME_SCHEME)
    return len(BUILTIN_SCHEMES), err


def get_default_theme_name():
    if DEFAULT_THEME in BUILTIN_SCHEMES:
        return DEFAULT_THEME
    return next(iter(BUILTIN_SCHEMES))


def _load_json_safe(path, fallback):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return fallback


def _dicts_to_pairs(items):
    out = []
    if isinstance(items, list):
        for it in items:
            if isinstance(it, dict) and "name" in it and "alg" in it:
                out.append((str(it["name"]), str(it["alg"])))
            elif isinstance(it, (list, tuple)) and len(it) >= 2:
                out.append((str(it[0]), str(it[1])))
    return out


def _dicts_to_groups(groups):
    out = []
    if isinstance(groups, list):
        for g in groups:
            if isinstance(g, dict) and "group" in g:
                out.append((str(g["group"]), _dicts_to_pairs(g.get("algorithms", []))))
            elif isinstance(g, (list, tuple)) and len(g) >= 2:
                out.append((str(g[0]), _dicts_to_pairs(g[1])))
    return out


def _load_alg_list(filename, fallback):
    raw = _load_json_safe(os.path.join(ALG_DATA_DIR, filename), None)
    if isinstance(raw, list):
        cleaned = [
            {"name": str(it["name"]), "alg": str(it["alg"])}
            for it in raw
            if isinstance(it, dict) and "name" in it and "alg" in it
        ]
        if cleaned:
            return cleaned
    return list(fallback)


# Initialize UI themes & built-in algorithm tables from external JSON files
reload_themes()

BUILTIN_BASICS = _load_alg_list(
    "basics.json",
    [{"name": "Sexy Move", "alg": "R U R' U'"}],
)
TWOLOOK_OLL = _load_alg_list("cfop_2look_oll.json", [])
OLL_GROUPS = _dicts_to_groups(_load_json_safe(os.path.join(ALG_DATA_DIR, "cfop_oll.json"), []))

_raw_pll = _load_json_safe(os.path.join(ALG_DATA_DIR, "cfop_pll.json"), {})
PLL_SETS = (
    {str(cuber): _dicts_to_pairs(items) for cuber, items in _raw_pll.items()}
    if isinstance(_raw_pll, dict)
    else {}
)

_raw_roux = _load_json_safe(os.path.join(ALG_DATA_DIR, "roux.json"), {})
ROUX_TWOLOOK_CMLL = _dicts_to_pairs(_raw_roux.get("twolook_cmll", [])) if isinstance(_raw_roux, dict) else []
ROUX_LSE_ESSENTIALS = _dicts_to_pairs(_raw_roux.get("lse_essentials", [])) if isinstance(_raw_roux, dict) else []
ROUX_CMLL_SETS = (
    {str(cuber): _dicts_to_groups(grps) for cuber, grps in _raw_roux.get("cmll_sets", {}).items()}
    if isinstance(_raw_roux, dict) and isinstance(_raw_roux.get("cmll_sets"), dict)
    else {}
)

_raw_zz = _load_json_safe(os.path.join(ALG_DATA_DIR, "zz.json"), {})
ZZ_OCLL = _dicts_to_pairs(_raw_zz.get("ocll", [])) if isinstance(_raw_zz, dict) else []
ZZ_EPLL = _dicts_to_pairs(_raw_zz.get("epll", [])) if isinstance(_raw_zz, dict) else []
ZZ_COLL_SETS = (
    {str(cuber): _dicts_to_groups(grps) for cuber, grps in _raw_zz.get("coll_sets", {}).items()}
    if isinstance(_raw_zz, dict) and isinstance(_raw_zz.get("coll_sets"), dict)
    else {}
)
ZZ_ZBLL_STARTER = _dicts_to_groups(_raw_zz.get("zbll_starter", [])) if isinstance(_raw_zz, dict) else []


def load_help_text(name, fallback="Help file not found."):
    """Read a help text file live from data/help/<name>.txt so user edits appear immediately."""
    path = os.path.join(HELP_DATA_DIR, f"{name}.txt")
    try:
        with open(path, "r", encoding="utf-8") as f:
            txt = f.read().strip()
            if txt:
                return txt
    except Exception:
        pass
    return fallback


HELP_CONTROLS = load_help_text("controls", "Controls & Modes help file missing (data/help/controls.txt).")
HELP_TRANSLATION = load_help_text("translation", "Translation help file missing (data/help/translation.txt).")
HELP_OUTPUTS = HELP_TRANSLATION
HELP_NOTATION = load_help_text("notation", "Notation help file missing (data/help/notation.txt).")
HELP_LIBRARY_PLAYBACK = load_help_text("library_playback", "Library & Playback help file missing (data/help/library_playback.txt).")
HELP_SKINS = load_help_text("cube_skins", "Cube Skins help file missing (data/help/cube_skins.txt).")


def build_shortcuts_help_text(keybinds=None):
    kb = dict(DEFAULT_KEYBINDS)
    if isinstance(keybinds, dict):
        kb.update(keybinds)

    rows = []
    for scope_key in ("global", "playback", "timer"):
        rows.append(KEYBIND_SCOPE_LABELS[scope_key].upper())
        for aid, label, scope, _default_seq in KEYBIND_DEFS:
            if scope != scope_key:
                continue
            seq = kb.get(aid, "").strip() or "(Unbound)"
            rows.append(f"  {seq:<18} {label}")
        rows.append("")
    table_str = "\n".join(rows).rstrip()

    tmpl = load_help_text("shortcuts", "")
    if tmpl and "{keybind_table}" in tmpl:
        return tmpl.replace("{keybind_table}", table_str)
    if tmpl:
        return f"{tmpl}\n\n{table_str}"
    return f"CUSTOMIZABLE KEYBOARD SHORTCUTS (File -> Preferences -> Keybinds)\n\n{table_str}"


HELP_SHORTCUTS = build_shortcuts_help_text()
