# rubiks_cube_tool_v91.py
# Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v9.1 — Modular PySide6 + OpenGL)
#
# Launch this file with all 8 sibling modules and the data/ folder in the same directory:
#   rubiks_cube_tool_v91.py  (this launcher)
#   cube_data.py
#   cube_engine.py
#   cube_io.py
#   cube_skins.py
#   cube_renderer.py
#   cube_dialogs.py
#   cube_modes.py
#   data/                    (algorithms/*.json, help/*.txt, themes.json)
#
# Dependencies:
#   Required:  pip install PySide6
#   Recommended (GPU 60 FPS OpenGL viewport): pip install PyOpenGL
#   Optional (fast perspective fallback):     pip install numpy

import csv
import json
import math
import os
import sys
import time

# Ensure sibling modules in the same directory are always importable
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

try:
    from PySide6.QtCore import QEvent, Qt, QTimer
    from PySide6.QtGui import (
        QAction,
        QActionGroup,
        QColor,
        QFont,
        QFontMetrics,
        QKeySequence,
        QSurfaceFormat,
        QTextCharFormat,
        QTextCursor,
    )
    from PySide6.QtWidgets import (
        QApplication,
        QCheckBox,
        QComboBox,
        QDialog,
        QFileDialog,
        QFrame,
        QGridLayout,
        QGroupBox,
        QHBoxLayout,
        QInputDialog,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QPlainTextEdit,
        QPushButton,
        QRadioButton,
        QScrollArea,
        QSlider,
        QSplitter,
        QStackedWidget,
        QTextEdit,
        QVBoxLayout,
        QWidget,
    )
except ImportError as exc:
    raise SystemExit(
        "PySide6 is required to run Version 9.1.\n"
        "Install with: py -m pip install PySide6 PyOpenGL"
    ) from exc

from cube_data import (
    APP_DIR,
    APP_MODES,
    APP_NAME,
    APP_VERSION,
    BUILTIN_SCHEMES,
    DEFAULT_ALG_FONT,
    DEFAULT_KEYBINDS,
    DEFAULT_MODE,
    DEFAULT_PROJECTION,
    DEFAULT_THEME,
    DEFAULT_TPS,
    DEFAULT_VIEW_ELEV,
    DEFAULT_VIEW_YAW,
    FACE_DEFS,
    FACE_ORDER,
    KEYBIND_DEFS,
    KEY_TO_PLAY_LABEL,
    MAX_ALG_FONT,
    MIN_ALG_FONT,
    OUTPUT_GROUPS,
    OUTPUT_META,
    PLAY_SOURCES,
    PUZZLES,
    SKIN_FACE_ORDER,
    SKIN_MEDIA_EXTS,
    TPS_STEPS,
    format_tps_label,
    get_default_theme_name,
    nearest_tps_index,
    reload_themes,
)
from cube_engine import (
    NxNCubeState,
    build_view_base_matrix,
    flat_matrix_for,
    format_multiline,
    invert_modifier,
    mat_mul,
    mat_vec,
    mirror_left_right_tokens,
    orientation_basis,
    orthonormalize_matrix,
    parse_algorithm_multiline,
    relative_orientation_seq,
    reorient_tokens_between,
    reverse_inverse_lines,
    rot_x,
    rot_y,
    rot_z,
    vec_dot,
)
from cube_io import (
    contrast_fg,
    count_alg_moves,
    extract_cstimer_solves,
    generate_random_scramble,
    is_color_dark,
    load_settings_file,
    read_library_file,
    save_settings_file,
    write_library_file,
)
from cube_skins import SkinManager
from cube_renderer import CubeGLViewport
from cube_dialogs import (
    AboutDialog,
    AlgorithmBrowserDialog,
    CsTimerSolveDialog,
    CubeViewDialog,
    HelpDialog,
    PreferencesDialog,
    SkinsDialog,
    WelcomeDialog,
    set_windows_titlebar_dark,
)
from cube_modes import ClickableTokenView, PlaybackStudioPanel, TimerStageWidget, TimerStudioPanel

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
        self.last_help_tab = 0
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
        valid_modes = {k for k, _ in APP_MODES}
        self.app_mode = self.settings.get("app_mode", DEFAULT_MODE)
        if self.app_mode not in valid_modes:
            self.app_mode = DEFAULT_MODE

        self.orig_front = self.settings.get("orig_front", "F")
        self.orig_top = self.settings.get("orig_top", "U")
        self.show_labels = True
        self.show_letters = True
        self.show_ref_cube = bool(self.settings.get("show_ref_cube", True))
        self.controls_on_left = bool(self.settings.get("controls_on_left", False))

        self.alg_font_size = int(self.settings.get("alg_font_size", DEFAULT_ALG_FONT))
        self.projection = self.settings.get("projection", DEFAULT_PROJECTION)
        self.view_elev_deg = float(self.settings.get("view_angle_deg", DEFAULT_VIEW_ELEV))
        self.view_yaw_deg = float(self.settings.get("view_yaw_deg", DEFAULT_VIEW_YAW))

        self.view_base_mat = build_view_base_matrix(self.view_elev_deg, self.view_yaw_deg)
        self.view_front_dir = mat_vec(self.view_base_mat, (0.0, 0.0, 1.0))
        self.view_top_dir = mat_vec(self.view_base_mat, (0.0, 1.0, 0.0))

        self.theme_name = self.settings.get("theme", get_default_theme_name())
        if self.theme_name not in BUILTIN_SCHEMES:
            self.theme_name = get_default_theme_name()

        self.output_visible = {
            k: bool(self.settings["output_visible"].get(k, True))
            for k, _ in OUTPUT_META
        }
        self.output_collapsed = {k: False for k, _ in OUTPUT_META}

        self.nxn_cube = NxNCubeState(int(self.puzzle[0]))
        self.ref_cube = NxNCubeState(int(self.puzzle[0]))

        self.play_source_label = PLAY_SOURCES[0][0]
        self.play_tps = TPS_STEPS[nearest_tps_index(self.settings.get("play_tps", DEFAULT_TPS))]
        self.play_tokens = []
        self.play_frame = ("F", "U")
        self.play_step = 0
        self.play_timestamps = []
        self._playback_start_scramble_tokens = []
        self._last_cstimer_solves = []
        self.real_pace = False
        self.loop_playback = bool(self.settings.get("loop_playback", False))
        self.is_playing = False
        self.play_dir = 1
        self.anim_state = None
        self._active_keybinds = {}
        self._timer_trigger_key_code = None
        self._event_filter_installed = False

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
        self._set_mode(self.app_mode, save=False)

        QTimer.singleShot(60, self._restore_or_default_splitter_sizes)
        QTimer.singleShot(100, self._render_cubes)
        if self.settings.get("show_welcome", True):
            QTimer.singleShot(220, self._show_welcome_popup)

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
        if hasattr(self, "timer_studio"):
            self.timer_studio.cancel_active_timer()
        app_inst = QApplication.instance()
        if self._event_filter_installed and app_inst is not None:
            app_inst.removeEventFilter(self)
            self._event_filter_installed = False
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
        self.settings["app_mode"] = self.app_mode
        self.settings["play_tps"] = round(float(self.play_tps), 2)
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
        if hasattr(self, "main_splitter") and self.app_mode == "translation":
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
        return BUILTIN_SCHEMES.get(self.theme_name, BUILTIN_SCHEMES[get_default_theme_name()])

    def _set_theme(self, name):
        if name not in BUILTIN_SCHEMES:
            name = get_default_theme_name()
        self.theme_name = name
        self.settings["theme"] = name
        if name in self.theme_actions:
            self.theme_actions[name].setChecked(True)
        self.save_settings()
        self.apply_active_theme()

    def reset_default_theme(self):
        self._set_theme(get_default_theme_name())

    def _populate_themes_menu(self):
        self.themes_menu.clear()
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
        self.themes_menu.addSeparator()
        self.themes_menu.addAction("Reload Themes", self._reload_themes_from_disk)

    def _reload_themes_from_disk(self):
        count, err = reload_themes()
        if self.theme_name not in BUILTIN_SCHEMES:
            self.theme_name = get_default_theme_name()
        self._populate_themes_menu()
        self.apply_active_theme()
        self.save_settings()
        if err:
            QMessageBox.warning(
                self,
                "Reload Themes Warning",
                f"Could not read data/themes.json cleanly ({err}).\n"
                f"Active theme list now has {count} theme(s).",
            )
        else:
            QMessageBox.information(
                self,
                "Themes Reloaded",
                f"Reloaded {count} UI theme(s) from data/themes.json.",
            )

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
        if hasattr(self, "playback_studio"):
            self.playback_studio.sync_from_app()
        if hasattr(self, "timer_studio"):
            self.timer_studio.sync_from_app()
        self._schedule_render()

    # --------------------------------------------------------------------------
    # Menu Bar (File, Mode, Puzzle, UI Themes, Cube Skin, Help)
    # --------------------------------------------------------------------------

    def _build_menu_bar(self):
        mb = self.menuBar()

        # 1. FILE
        file_menu = mb.addMenu("File")
        file_menu.addAction("Preferences...", self._open_preferences)
        file_menu.addSeparator()
        file_menu.addAction("Load Playback File (csTimer / Alg)...", self._load_playback_file)
        self.act_snapshot = file_menu.addAction("Save Cube Snapshot (PNG)...", self._save_cube_snapshot)
        file_menu.addSeparator()
        file_menu.addAction("Import Algorithms...", self._import_algs_dialog)
        file_menu.addAction("Export Algorithms...", self._export_algs_dialog)
        file_menu.addAction("Set Algorithms to Default", self._reset_custom_library)
        file_menu.addSeparator()
        file_menu.addAction("Exit", self.close)

        # 2. MODE
        mode_menu = mb.addMenu("Mode")
        self.mode_action_group = QActionGroup(self)
        self.mode_action_group.setExclusive(True)
        self.mode_actions = {}
        for mkey, mlabel in APP_MODES:
            act = QAction(mlabel, self, checkable=True)
            act.setChecked(mkey == self.app_mode)
            act.triggered.connect(lambda _chk=False, mk=mkey: self._set_mode(mk))
            self.mode_action_group.addAction(act)
            mode_menu.addAction(act)
            self.mode_actions[mkey] = act
        mode_menu.addSeparator()
        self.act_fullscreen = mode_menu.addAction("Toggle Full Screen", self._toggle_fullscreen)

        # 3. PUZZLE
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
        self.act_scramble = puzzle_menu.addAction("Generate Random Scramble", self._trigger_scramble_action)
        self.act_setup_case = puzzle_menu.addAction("Apply Inverse Setup (Play Solves Cube)", self._apply_inverse_setup)
        self.act_reset_cube = puzzle_menu.addAction("Reset Cube to Solved", self._reset_cube_playback)

        # 4. UI THEMES (Reset to Default -> editable themes from data/themes.json -> Reload Themes)
        self.themes_menu = mb.addMenu("UI Themes")
        self._populate_themes_menu()

        # 5. CUBE SKIN (Select Cube Skin... first, then all skin actions)
        self.cube_skin_menu = mb.addMenu("Cube Skin")
        self.cube_skin_menu.aboutToShow.connect(self._update_cube_skin_menu_state)
        self.cube_skin_menu.addAction("Select Cube Skin...", self._open_skins)
        self.cube_skin_menu.addAction("Load Skin Folder...", lambda: self.load_skin_folder_prompt(self))
        self.act_save_skin = self.cube_skin_menu.addAction("Save Custom Cube Skin...", lambda: self.save_custom_skin_prompt(self))
        self.act_pause_skins = self.cube_skin_menu.addAction("Pause Animated Skins", self.toggle_skins_paused)
        self.cube_skin_menu.addAction("Clear All Skins", self.clear_all_skins)

        # 6. HELP (All Help + About only)
        help_menu = mb.addMenu("Help")
        help_menu.addAction("All Help", self._open_all_help)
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

        # --- VIEWPORT PANE (Stacked: 3D Cube Viewport OR Timer Stage + Playback Controls) ---
        self.viewport_pane = QWidget()
        vp_lay = QVBoxLayout(self.viewport_pane)
        vp_lay.setContentsMargins(0, 0, 0, 0)
        vp_lay.setSpacing(6)

        self.left_stack = QStackedWidget()

        # Left Index 0: 3D OpenGL Cube Viewport + Drag Hint (Translation & Playback Modes)
        self.cube_vp_container = QWidget()
        cvp_lay = QVBoxLayout(self.cube_vp_container)
        cvp_lay.setContentsMargins(0, 0, 0, 0)
        cvp_lay.setSpacing(6)

        vp_frame = QFrame()
        vp_frame.setObjectName("viewportFrame")
        vpf_lay = QVBoxLayout(vp_frame)
        vpf_lay.setContentsMargins(1, 1, 1, 1)
        self.viewport = CubeGLViewport(vp_frame)
        self.viewport.mouse_pressed.connect(self._on_left_press)
        self.viewport.mouse_dragged.connect(self._on_mouse_drag)
        self.viewport.mouse_released.connect(self._on_mouse_release)
        vpf_lay.addWidget(self.viewport)
        cvp_lay.addWidget(vp_frame, 1)

        drag_hint = QLabel(
            "Main Cube (1 axis, snaps on release): Left/Right = Y Spin  |  "
            "Left-Half Up/Down = X Tilt  |  Right-Half Up/Down = Z Roll"
        )
        drag_hint.setFont(QFont("Segoe UI", 9))
        cvp_lay.addWidget(drag_hint)

        # Left Index 1: Dedicated Timer Stage (Giant Digits + Hideable 2D Net & Mini 3D Cube)
        self.timer_stage = TimerStageWidget(self)

        self.left_stack.addWidget(self.cube_vp_container)
        self.left_stack.addWidget(self.timer_stage)
        vp_lay.addWidget(self.left_stack, 1)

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
        self.chk_real_pace.toggled.connect(self._on_toggle_real_pace)
        src_row.addWidget(self.chk_real_pace)
        src_row.addStretch()

        self.step_status_lbl = QLabel("Step 0 / 0")
        self.step_status_lbl.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        src_row.addWidget(self.step_status_lbl)
        pb_lay.addLayout(src_row)

        self.token_text = ClickableTokenView()
        self.token_text.setFixedHeight(56)
        self.token_text.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        self.token_text.token_clicked.connect(self._seek_playback_step)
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
        self.speed_slider.setRange(0, len(TPS_STEPS) - 1)
        self.speed_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.speed_slider.setTickInterval(2)
        self.speed_slider.setMinimumWidth(210)
        self.speed_slider.setMaximumWidth(300)
        self.speed_slider.setValue(nearest_tps_index(self.play_tps))
        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        ctrl_row.addWidget(self.speed_slider, 1)

        self.speed_lbl = QLabel(format_tps_label(self.play_tps))
        self.speed_lbl.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        self.speed_lbl.setMinimumWidth(72)
        ctrl_row.addWidget(self.speed_lbl)
        pb_lay.addLayout(ctrl_row)

        vp_lay.addWidget(self.play_box)

        # --- RIGHT STACKED WORKSPACE (Mode 1: Translation | Mode 2: Playback | Mode 3: Timer) ---
        self.right_stack = QStackedWidget()

        # MODE 1: WORKSPACE PANE (Column 1: Setup | Column 2: Translated Algorithms)
        self.workspace_pane = QWidget()
        ws_lay = QHBoxLayout(self.workspace_pane)
        ws_lay.setContentsMargins(6, 0, 0, 0)
        ws_lay.setSpacing(8)

        # COLUMN 1: Scrollable Setup & Original Algorithm
        setup_scroll = QScrollArea()
        setup_scroll.setWidgetResizable(True)
        setup_scroll.setFixedWidth(336)
        setup_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        setup_container = QWidget()
        setup_lay = QVBoxLayout(setup_container)
        setup_lay.setContentsMargins(0, 0, 4, 0)
        setup_lay.setSpacing(8)
        setup_scroll.setWidget(setup_container)
        ws_lay.addWidget(setup_scroll)

        # Puzzle & Cube View Box
        puz_box = QGroupBox("Puzzle && View")
        puz_lay = QVBoxLayout(puz_box)
        puz_lay.setSpacing(6)

        puz_row = QHBoxLayout()
        puz_row.setSpacing(4)
        puz_row.addWidget(QLabel("Puzzle:"))
        self.puzzle_combo = QComboBox()
        self.puzzle_combo.addItems(PUZZLES)
        self.puzzle_combo.setCurrentText(self.puzzle)
        self.puzzle_combo.currentTextChanged.connect(self._on_puzzle_combo_changed)
        puz_row.addWidget(self.puzzle_combo)
        puz_row.addStretch()
        btn_cube_view = QPushButton("Cube View...")
        btn_cube_view.setToolTip("Adjust projection (Perspective / Isometric) and 3D viewing angles")
        btn_cube_view.clicked.connect(self._open_cube_view_dialog)
        puz_row.addWidget(btn_cube_view)
        btn_reset_view = QPushButton("Reset View")
        btn_reset_view.setToolTip("Reset Main Cube rotation to match Original Position")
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

        self.chk_ref_cube = QCheckBox("Show Original Position Cube")
        self.chk_ref_cube.setChecked(self.show_ref_cube)
        self.chk_ref_cube.toggled.connect(self._on_toggle_ref_cube)
        puz_lay.addWidget(self.chk_ref_cube)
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
        self.alg_menu_btn.setToolTip("Open Popup Algorithm Browser")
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
        self.del_btn.setFixedWidth(64)
        self.del_btn.clicked.connect(self._on_delete_alg)
        btn_lib_row.addWidget(self.save_btn, 1)
        btn_lib_row.addWidget(self.del_btn)
        alg_lay.addLayout(btn_lib_row)

        btn_rand_scr = QPushButton("Generate Random Scramble")
        btn_rand_scr.setToolTip("Generate a fresh WCA-style random scramble for the active puzzle")
        btn_rand_scr.clicked.connect(self._generate_random_scramble)
        alg_lay.addWidget(btn_rand_scr)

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

        # Add all 3 working modes into right_stack
        self.playback_studio = PlaybackStudioPanel(self)
        self.timer_studio = TimerStudioPanel(self, stage=self.timer_stage)
        self.right_stack.addWidget(self.workspace_pane)   # index 0: Translation Mode
        self.right_stack.addWidget(self.playback_studio)  # index 1: Playback Mode
        self.right_stack.addWidget(self.timer_studio)     # index 2: Timer / Stopwatch Mode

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

    def _refresh_output_visibility(self):
        for grp_title, grp_items in OUTPUT_GROUPS:
            any_visible = False
            for key, _ in grp_items:
                vis = self.output_visible.get(key, True)
                self.output_cards[key].setVisible(vis)
                if vis:
                    any_visible = True
            self.group_frames[grp_title].setVisible(any_visible)

    def _set_mode(self, mode_key, save=True):
        if mode_key not in ("translation", "playback", "timer"):
            mode_key = DEFAULT_MODE
        self._pause_playback(snap_anim=True)
        if hasattr(self, "timer_studio"):
            self.timer_studio.cancel_active_timer()

        self.app_mode = mode_key
        if mode_key in self.mode_actions:
            self.mode_actions[mode_key].setChecked(True)

        idx_map = {"translation": 0, "playback": 1, "timer": 2}
        self.left_stack.setCurrentIndex(1 if mode_key == "timer" else 0)
        self.right_stack.setCurrentIndex(idx_map[mode_key])
        self.play_box.setVisible(mode_key == "translation")

        if mode_key == "playback":
            self.playback_studio.sync_from_app()
        elif mode_key == "timer":
            self.timer_studio.sync_from_app()
            self.timer_studio.ensure_scramble_ready()
            QTimer.singleShot(45, self.timer_stage.time_lbl._refit_font)
        else:
            self._update_token_display()

        QTimer.singleShot(25, self._apply_mode_splitter_sizes)
        self._render_cubes()
        if save:
            self.save_settings()

    def _apply_mode_splitter_sizes(self):
        w = self.main_splitter.width()
        if w < 600:
            return
        if self.app_mode == "translation":
            sz = self.settings.get("splitter_sizes", [])
            if len(sz) == 2 and sz[0] > 200 and sz[1] > 200:
                self.main_splitter.setSizes(sz)
                return
            self._apply_default_splitter_sizes()
            return
        # Dedicated Playback & Timer modes give the main stage a generous viewport share
        cube_w = max(560, int(w * (0.58 if self.app_mode == "timer" else 0.56)))
        side_w = max(440, w - cube_w)
        if self.controls_on_left:
            self.main_splitter.setSizes([side_w, cube_w])
        else:
            self.main_splitter.setSizes([cube_w, side_w])
        if self.app_mode == "timer" and hasattr(self, "timer_stage"):
            QTimer.singleShot(0, self.timer_stage.time_lbl._refit_font)

    def _restore_or_default_splitter_sizes(self):
        if self.app_mode != "translation":
            self._apply_mode_splitter_sizes()
            return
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
        if self.app_mode != "translation":
            self._apply_mode_splitter_sizes()
            return
        if self.controls_on_left:
            left_w = max(620, int(w * 0.48))
            self.main_splitter.setSizes([left_w, max(420, w - left_w)])
        else:
            left_w = max(420, min(w - 640, int(w * 0.51)))
            self.main_splitter.setSizes([left_w, max(620, w - left_w)])

    def _reset_workspace_layout(self):
        self._saved_splitter_sizes = []
        self.settings["splitter_sizes"] = []
        self._apply_default_splitter_sizes()
        self.save_settings()

    def _on_toggle_controls_left(self, checked):
        self.controls_on_left = bool(checked)
        self._apply_workspace_side(save=True)

    def _apply_workspace_side(self, save=True):
        # Detach without destroying, then re-insert in desired order
        self.viewport_pane.setParent(None)
        self.right_stack.setParent(None)
        if self.controls_on_left:
            self.main_splitter.addWidget(self.right_stack)
            self.main_splitter.addWidget(self.viewport_pane)
            self.main_splitter.setStretchFactor(0, 2)
            self.main_splitter.setStretchFactor(1, 3)
        else:
            self.main_splitter.addWidget(self.viewport_pane)
            self.main_splitter.addWidget(self.right_stack)
            self.main_splitter.setStretchFactor(0, 3)
            self.main_splitter.setStretchFactor(1, 2)
        if save:
            self.save_settings()
        QTimer.singleShot(30, self._apply_mode_splitter_sizes)
        QTimer.singleShot(60, self._schedule_render)

    def _on_toggle_ref_cube(self, checked):
        self.show_ref_cube = bool(checked)
        if hasattr(self, "chk_ref_cube") and self.chk_ref_cube.isChecked() != self.show_ref_cube:
            self.chk_ref_cube.blockSignals(True)
            self.chk_ref_cube.setChecked(self.show_ref_cube)
            self.chk_ref_cube.blockSignals(False)
        if hasattr(self, "playback_studio") and self.playback_studio.chk_ref.isChecked() != self.show_ref_cube:
            self.playback_studio.chk_ref.blockSignals(True)
            self.playback_studio.chk_ref.setChecked(self.show_ref_cube)
            self.playback_studio.chk_ref.blockSignals(False)
        self.save_settings()
        self._render_cubes()

    def _on_toggle_labels(self, checked):
        self.show_labels = bool(checked)
        if hasattr(self, "chk_labels") and self.chk_labels.isChecked() != self.show_labels:
            self.chk_labels.blockSignals(True)
            self.chk_labels.setChecked(self.show_labels)
            self.chk_labels.blockSignals(False)
        if hasattr(self, "playback_studio") and self.playback_studio.chk_labels.isChecked() != self.show_labels:
            self.playback_studio.chk_labels.blockSignals(True)
            self.playback_studio.chk_labels.setChecked(self.show_labels)
            self.playback_studio.chk_labels.blockSignals(False)
        self._schedule_render()

    def _on_toggle_letters(self, checked):
        self.show_letters = bool(checked)
        if hasattr(self, "chk_letters") and self.chk_letters.isChecked() != self.show_letters:
            self.chk_letters.blockSignals(True)
            self.chk_letters.setChecked(self.show_letters)
            self.chk_letters.blockSignals(False)
        if hasattr(self, "playback_studio") and self.playback_studio.chk_letters.isChecked() != self.show_letters:
            self.playback_studio.chk_letters.blockSignals(True)
            self.playback_studio.chk_letters.setChecked(self.show_letters)
            self.playback_studio.chk_letters.blockSignals(False)
        if hasattr(self, "timer_studio") and self.timer_studio.chk_letters.isChecked() != self.show_letters:
            self.timer_studio.chk_letters.blockSignals(True)
            self.timer_studio.chk_letters.setChecked(self.show_letters)
            self.timer_studio.chk_letters.blockSignals(False)
        self._schedule_render()

    def _set_status_text(self, msg):
        self.status_lbl.setText(msg)
        self.status_lbl.setVisible(bool(msg.strip()))

    def _set_warn_text(self, msg):
        self.warn_lbl.setText(msg)
        self.warn_lbl.setVisible(bool(msg.strip()))

    # --- Custom Keybinds & Event Filter ---
    def _bind_shortcuts(self):
        app_inst = QApplication.instance()
        if app_inst is not None and not self._event_filter_installed:
            app_inst.installEventFilter(self)
            self._event_filter_installed = True
        self.apply_keybinds()

    def apply_keybinds(self):
        raw_kb = self.settings.get("keybinds", {})
        self._active_keybinds = {}
        for aid, _lbl, _scope, default_seq in KEYBIND_DEFS:
            seq = str(raw_kb.get(aid, default_seq) or "").strip()
            if seq:
                norm = QKeySequence(seq).toString(QKeySequence.SequenceFormat.PortableText).strip()
                self._active_keybinds[aid] = norm
            else:
                self._active_keybinds[aid] = ""

        # Refresh menu labels with active shortcut hints (display only; eventFilter handles dispatch)
        def _hint(aid):
            s = self._active_keybinds.get(aid, "")
            return f" ({s})" if s else ""

        for mkey, mlabel in APP_MODES:
            aid = f"mode_{mkey}"
            if mkey in self.mode_actions:
                self.mode_actions[mkey].setText(f"{mlabel}{_hint(aid)}")
        if hasattr(self, "act_fullscreen"):
            self.act_fullscreen.setText(f"Toggle Full Screen{_hint('fullscreen')}")
        if hasattr(self, "act_snapshot"):
            self.act_snapshot.setText(f"Save Cube Snapshot (PNG)...{_hint('snapshot')}")
        if hasattr(self, "act_scramble"):
            self.act_scramble.setText(f"Generate Random Scramble{_hint('scramble')}")
        if hasattr(self, "act_setup_case"):
            self.act_setup_case.setText(f"Apply Inverse Setup (Play Solves Cube){_hint('setup_case')}")
        if hasattr(self, "act_reset_cube"):
            self.act_reset_cube.setText(f"Reset Cube to Solved{_hint('reset_cube')}")
        if hasattr(self, "alg_menu_btn"):
            self.alg_menu_btn.setToolTip(f"Open Popup Algorithm Browser{_hint('alg_browser')}")
        if hasattr(self, "timer_studio"):
            self.timer_studio.refresh_hint()

    @staticmethod
    def _event_to_keyseq_str(event):
        key = event.key()
        mod_keys = {
            Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt,
            Qt.Key.Key_Meta, Qt.Key.Key_AltGr, Qt.Key.Key_unknown,
        }
        if key in mod_keys:
            return ""
        mods = event.modifiers() & (
            Qt.KeyboardModifier.ControlModifier
            | Qt.KeyboardModifier.ShiftModifier
            | Qt.KeyboardModifier.AltModifier
            | Qt.KeyboardModifier.MetaModifier
        )
        if mods == Qt.KeyboardModifier.ShiftModifier and key not in (
            Qt.Key.Key_Space, Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down,
            Qt.Key.Key_Tab, Qt.Key.Key_Return, Qt.Key.Key_Enter,
        ) and not (Qt.Key.Key_A <= key <= Qt.Key.Key_Z) and not (Qt.Key.Key_F1 <= key <= Qt.Key.Key_F12):
            mods = Qt.KeyboardModifier.NoModifier
        return QKeySequence(int(mods.value) | int(key)).toString(QKeySequence.SequenceFormat.PortableText).strip()

    def eventFilter(self, obj, event):
        etype = event.type()
        if etype not in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            return super().eventFilter(obj, event)

        # Do not intercept keys while a modal dialog or another top-level window is active
        if not self.isActiveWindow() or QApplication.activeModalWidget() is not None:
            return super().eventFilter(obj, event)

        key = event.key()
        is_repeat = event.isAutoRepeat()

        # Timer Mode: Stop on ANY non-modifier key press when timer is running
        if self.app_mode == "timer" and self.timer_studio.is_running():
            if etype == QEvent.Type.KeyPress and not is_repeat and key not in (
                Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Meta, Qt.Key.Key_AltGr
            ):
                self.timer_studio.stop_if_running()
                return True
            return True

        # Timer Mode: Trigger key release (matches tracked key code so hold-to-ready always completes)
        if etype == QEvent.Type.KeyRelease:
            if (
                self.app_mode == "timer"
                and self._timer_trigger_key_code is not None
                and key == self._timer_trigger_key_code
            ):
                if not is_repeat:
                    self._timer_trigger_key_code = None
                    self.timer_studio.handle_trigger_release(False)
                return True
            return super().eventFilter(obj, event)

        # KeyPress handling below
        if key == Qt.Key.Key_Escape:
            if self.app_mode == "timer" and self.timer_studio.state != "idle":
                self.timer_studio.cancel_active_timer()
                self._timer_trigger_key_code = None
                return True
            if self.isFullScreen():
                self._exit_fullscreen_if_active()
                return True
            return super().eventFilter(obj, event)

        seq = self._event_to_keyseq_str(event)
        if not seq:
            return super().eventFilter(obj, event)

        # Timer trigger key press (hold-to-ready / start inspection)
        if self.app_mode == "timer":
            trig_seq = self._active_keybinds.get("timer_trigger", "")
            if trig_seq and seq == trig_seq and not self._focus_in_text_input():
                # Avoid hijacking Space if focus is on a button/checkbox unless user already started holding
                if seq == "Space" and self._focus_in_interactive_control() and self.timer_studio.state == "idle":
                    self.setFocus()
                if not is_repeat:
                    self._timer_trigger_key_code = key
                    self.timer_studio.handle_trigger_press(False)
                return True

        # Ignore auto-repeat for discrete shortcut triggers (except stepping & TPS adjustment)
        active_scopes = {"global", "timer" if self.app_mode == "timer" else "playback"}
        in_text = self._focus_in_text_input()
        in_ctrl = self._focus_in_interactive_control()
        has_ctrl_or_alt = bool(event.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier))

        # Check matching action in active scopes
        matched_aid = None
        for aid, _lbl, scope, _def in KEYBIND_DEFS:
            if scope not in active_scopes or aid == "timer_trigger":
                continue
            bound = self._active_keybinds.get(aid, "")
            if bound and bound == seq:
                matched_aid = aid
                break

        # Also keep Ctrl+Shift+Z as an alias for redo when redo is default Ctrl+Y
        if matched_aid is None and seq == "Ctrl+Shift+Z" and not in_text:
            matched_aid = "redo"

        if not matched_aid:
            return super().eventFilter(obj, event)

        # Respect text inputs for non-modifier shortcuts and standard undo/redo
        if in_text:
            if matched_aid in ("undo", "redo") or not has_ctrl_or_alt:
                return super().eventFilter(obj, event)
        if seq == "Space" and in_ctrl and matched_aid in ("play_pause", "play_back"):
            return super().eventFilter(obj, event)
        if is_repeat and matched_aid not in ("step_back", "step_fwd", "tps_up", "tps_down"):
            return True

        self._dispatch_keybind_action(matched_aid)
        return True

    def _dispatch_keybind_action(self, aid):
        if aid == "alg_browser":
            self._open_alg_browser()
        elif aid == "mode_translation":
            self._set_mode("translation")
        elif aid == "mode_playback":
            self._set_mode("playback")
        elif aid == "mode_timer":
            self._set_mode("timer")
        elif aid == "scramble":
            self._trigger_scramble_action()
        elif aid == "snapshot":
            self._save_cube_snapshot()
        elif aid == "fullscreen":
            self._toggle_fullscreen()
        elif aid == "undo":
            self._undo_cube_action()
        elif aid == "redo":
            self._redo_cube_action()
        elif aid == "play_pause":
            self._pause_playback() if self.is_playing else self._play_forward()
        elif aid == "play_back":
            self._pause_playback() if self.is_playing else self._play_backward()
        elif aid == "step_back":
            self._step_backward()
        elif aid == "step_fwd":
            self._step_forward()
        elif aid == "reset_cube":
            self._reset_cube_playback()
        elif aid == "setup_case":
            self._apply_inverse_setup()
        elif aid == "tps_up":
            self._step_tps(+1)
        elif aid == "tps_down":
            self._step_tps(-1)
        elif aid == "timer_next_scramble":
            if self.app_mode == "timer":
                self.timer_studio.generate_new_scramble()
        elif aid == "timer_plus2":
            if self.app_mode == "timer":
                self.timer_studio.toggle_last_penalty(2000)
        elif aid == "timer_dnf":
            if self.app_mode == "timer":
                self.timer_studio.toggle_last_penalty(-1)

    def _trigger_scramble_action(self):
        if self.app_mode == "timer":
            self.timer_studio.generate_new_scramble()
        else:
            self._generate_random_scramble()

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
        if hasattr(self, "playback_studio"):
            self.playback_studio.fav_btn.setText("★" if is_fav else "☆")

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
        self._playback_start_scramble_tokens = []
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
        self._playback_start_scramble_tokens = []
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

    def _show_welcome_popup(self):
        WelcomeDialog(self, self).exec()

    def _open_all_help(self):
        dlg = HelpDialog(self, self.last_help_tab, self)
        dlg.exec()
        self.last_help_tab = dlg.last_tab_index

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
            f"rubiks_cube_{self.puzzle}_snapshot_{time.strftime('%Y%m%d_%H%M%S')}.png",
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
        if self.app_mode == "timer" and hasattr(self, "timer_stage"):
            img = self.timer_stage.grab().toImage()
        else:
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
                        self._last_cstimer_solves = solves
                        sel_idx = next(
                            (i for i, s in enumerate(solves)
                             if s.get("session") == dlg.result.get("session") and s.get("num") == dlg.result.get("num")),
                            0,
                        )
                        if hasattr(self, "playback_studio"):
                            self.playback_studio.set_session_solves(solves, sel_idx)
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
                        self._playback_start_scramble_tokens = []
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
                self._playback_start_scramble_tokens = []
                self._set_alg_input_text(raw)
                self._update_outputs()
        except Exception as exc:
            QMessageBox.critical(self, "Load Error", f"Failed to load playback file:\n{exc}")

    def _load_cstimer_solve_into_playback(self, solve_info):
        self._pause_playback(snap_anim=True)
        self.nxn_cube.reset()
        self._last_setup_was_inverse = False

        scramble_str = solve_info.get("scramble", "")
        solution_str = solve_info.get("solution", "")
        mode = solve_info.get("load_mode", "solve")
        label_name = (
            f"csTimer {solve_info.get('session', '')} #{solve_info.get('num', '')} ({solve_info.get('time_str', '')})".strip()
            if solve_info.get("session")
            else "Loaded Solve"
        )

        if mode == "solve" and solution_str:
            scr_lines, _ = parse_algorithm_multiline(scramble_str, puzzle=self.puzzle)
            scr_toks = [t for ln in scr_lines for t in ln]
            self._playback_start_scramble_tokens = list(scr_toks)
            for b, m in scr_toks:
                axis, pred, cw_q, _ = self.nxn_cube.move_spec(b, m, "F", "U")
                self.nxn_cube.apply_move(axis, pred, cw_q)
            self.name_entry.setText(label_name)
            self.alg_menu_btn.setText(f"Solve ▸ {label_name}  ▾")
            self._set_alg_input_text(solution_str)
            self._set_play_source_label(PLAY_SOURCES[0][0])
            self.play_step = 0
            self.play_timestamps = solve_info.get("timestamps", [])
            self._update_outputs(reset_cube=False)
            self._set_status_text(f"Loaded csTimer solve (scrambled + {len(self.play_tokens)} moves).")
        else:
            self._playback_start_scramble_tokens = []
            self.name_entry.setText(f"{label_name} (Scramble)")
            self.alg_menu_btn.setText(f"Scramble ▸ {label_name}  ▾")
            self._set_alg_input_text(scramble_str)
            self._set_play_source_label(PLAY_SOURCES[0][0])
            self.play_timestamps = []
            self._update_outputs(reset_cube=True)
            self._set_status_text("Loaded csTimer scramble into Playback.")
        self._refresh_speed_ui()
        self._render_cubes()

    # --------------------------------------------------------------------------
    # Puzzle Switching, Scramble Preview & Inverse Setup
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
        self._playback_start_scramble_tokens = []
        self._update_outputs(reset_cube=True)
        if hasattr(self, "playback_studio"):
            self.playback_studio.sync_from_app()
        if hasattr(self, "timer_studio"):
            self.timer_studio.sync_from_app()
            if self.app_mode == "timer":
                self.timer_studio.generate_new_scramble()
        self._render_cubes()
        self.save_settings()

    def preview_scramble_on_cube(self, scramble_str):
        """Apply a scramble string immediately onto the 3D cube (used by Timer Mode preview)."""
        self._pause_playback(snap_anim=True)
        self.nxn_cube.reset()
        scr_lines, _ = parse_algorithm_multiline(scramble_str or "", puzzle=self.puzzle)
        for ln in scr_lines:
            for b, m in ln:
                axis, pred, cw_q, _ = self.nxn_cube.move_spec(b, m, "F", "U")
                self.nxn_cube.apply_move(axis, pred, cw_q)
        self._render_cubes()

    def load_sequence_in_playback_mode(self, title, alg_str):
        """Load any scramble or sequence into Playback Mode and switch straight to it."""
        self.play_timestamps = []
        self._playback_start_scramble_tokens = []
        self._last_setup_was_inverse = False
        self.active_alg_ref = ("add", "Custom")
        self.alg_menu_btn.setText(f"Playback ▸ {title}  ▾")
        self.name_entry.setText(title)
        self._set_alg_input_text(alg_str)
        self.save_btn.setText("Add to Custom")
        self.del_btn.setEnabled(False)
        self._update_fav_btn_ui()
        self._set_play_source_label(PLAY_SOURCES[0][0])
        self._update_outputs(reset_cube=True)
        self._set_mode("playback")

    def _generate_random_scramble(self):
        self._push_cube_undo()
        scr = generate_random_scramble(self.puzzle)
        self.play_timestamps = []
        self._playback_start_scramble_tokens = []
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
        self._playback_start_scramble_tokens = []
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
    # Playback & Step Animation Engine (Stepped TPS: 0.25–20.0 TPS)
    # --------------------------------------------------------------------------

    def _refresh_speed_ui(self):
        idx = nearest_tps_index(self.play_tps)
        is_rp = bool(self.real_pace and self.play_timestamps)
        if hasattr(self, "speed_slider"):
            self.speed_slider.blockSignals(True)
            self.speed_slider.setValue(idx)
            self.speed_slider.setEnabled(not is_rp)
            self.speed_slider.blockSignals(False)
        if hasattr(self, "speed_lbl"):
            self.speed_lbl.setText("Real Pace" if is_rp else format_tps_label(self.play_tps))
        if hasattr(self, "playback_studio"):
            self.playback_studio.sync_from_app()

    def set_playback_tps(self, tps_val):
        idx = nearest_tps_index(tps_val)
        self.play_tps = TPS_STEPS[idx]
        self.settings["play_tps"] = self.play_tps
        self._refresh_speed_ui()
        self.save_settings()

    def _step_tps(self, delta):
        idx = nearest_tps_index(self.play_tps)
        new_idx = max(0, min(len(TPS_STEPS) - 1, idx + delta))
        if new_idx != idx:
            self.set_playback_tps(TPS_STEPS[new_idx])

    def _on_speed_changed(self, idx):
        if 0 <= idx < len(TPS_STEPS):
            self.set_playback_tps(TPS_STEPS[idx])

    def _on_toggle_real_pace(self, checked):
        self.real_pace = bool(checked)
        if hasattr(self, "chk_real_pace") and self.chk_real_pace.isChecked() != self.real_pace:
            self.chk_real_pace.blockSignals(True)
            self.chk_real_pace.setChecked(self.real_pace)
            self.chk_real_pace.blockSignals(False)
        self._refresh_speed_ui()

    def _on_play_source_changed(self, text):
        self.play_source_label = text
        if text != PLAY_SOURCES[0][0]:
            self.play_timestamps = []
            self._playback_start_scramble_tokens = []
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

    def _apply_playback_start_state(self):
        """Reset cube to step-0 starting state (inverse setup, csTimer scramble, or solved)."""
        self.nxn_cube.reset()
        if self._last_setup_was_inverse:
            for b, m in reversed(self.play_tokens):
                axis, pred, cw_q, _ = self.nxn_cube.move_spec(
                    b, invert_modifier(m), self.play_frame[0], self.play_frame[1]
                )
                self.nxn_cube.apply_move(axis, pred, cw_q)
        elif self._playback_start_scramble_tokens:
            for b, m in self._playback_start_scramble_tokens:
                axis, pred, cw_q, _ = self.nxn_cube.move_spec(b, m, "F", "U")
                self.nxn_cube.apply_move(axis, pred, cw_q)

    def _seek_playback_step(self, target_step):
        self._pause_playback(snap_anim=True)
        n = len(self.play_tokens)
        step = max(0, min(n, int(target_step)))
        self._apply_playback_start_state()
        for b, m in self.play_tokens[:step]:
            axis, pred, cw_q, _ = self.nxn_cube.move_spec(b, m, self.play_frame[0], self.play_frame[1])
            self.nxn_cube.apply_move(axis, pred, cw_q)
        self.play_step = step
        self._update_token_display()
        self._render_cubes()

    def _update_token_display(self):
        n = len(self.play_tokens)
        self.step_status_lbl.setText(f"Step {self.play_step} / {n}")
        self.token_text.set_tokens(self.play_tokens, self.play_step, self.get_active_scheme())
        if hasattr(self, "playback_studio"):
            self.playback_studio.sync_from_app()

    def _on_toggle_loop_playback(self, checked):
        self.loop_playback = bool(checked)
        if hasattr(self, "chk_loop_playback") and self.chk_loop_playback.isChecked() != self.loop_playback:
            self.chk_loop_playback.blockSignals(True)
            self.chk_loop_playback.setChecked(self.loop_playback)
            self.chk_loop_playback.blockSignals(False)
        if hasattr(self, "playback_studio") and self.playback_studio.chk_loop.isChecked() != self.loop_playback:
            self.playback_studio.chk_loop.blockSignals(True)
            self.playback_studio.chk_loop.setChecked(self.loop_playback)
            self.playback_studio.chk_loop.blockSignals(False)
        self.save_settings()

    def _restart_loop_playback(self):
        if not self.is_playing or not self.loop_playback or not self.play_tokens:
            return
        if self.play_dir == 1:
            self._apply_playback_start_state()
            self.play_step = 0
            self._update_token_display()
            self._render_cubes()
            self.is_playing = True
            self._advance_autoplay()
        else:
            self._apply_playback_start_state()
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
        self._playback_start_scramble_tokens = []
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
            self._apply_playback_start_state()
            self.play_step = 0
            self._update_token_display()
            self._render_cubes()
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
        eff_tps = max(0.25, float(self.play_tps))

        if anim_mode == "instant":
            self.nxn_cube.apply_move(axis, pred, cw_q)
            self.play_step = new_step
            self._update_token_display()
            self._render_cubes()
            if self.is_playing:
                if self.real_pace and self.play_timestamps and 0 < idx < len(self.play_timestamps):
                    delay_ms = max(40, min(1500, int(self.play_timestamps[idx] - self.play_timestamps[idx - 1])))
                else:
                    delay_ms = max(25, int(round(1000.0 / eff_tps)))
                self.instant_autoplay_timer.start(delay_ms)
            return

        duration = 1.0 / eff_tps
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
        if self.app_mode == "timer":
            main_cx = width * 0.5
        else:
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
        if self.app_mode == "timer" and hasattr(self, "timer_stage"):
            if not self.timer_stage.net_2d.isHidden():
                self.timer_stage.net_2d.set_state(
                    self.nxn_cube, self.skins, self.show_letters,
                    sc["bg"], sc["fg"], sc["border"],
                )
            if not self.timer_stage.mini_3d.isHidden():
                self.timer_stage.mini_3d.set_state(
                    self.nxn_cube, self.rot_matrix, trans_f, trans_t,
                    self.projection, self.show_labels, self.show_letters,
                    self.skins, sc["bg"], sc["fg"], sc["border"],
                )
            return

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
