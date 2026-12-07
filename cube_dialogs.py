# cube_dialogs.py — Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 (v9.1)
# Section 6: Secondary Dialogs (Algorithm Browser, Cube Skin, Preferences + Keybinds, Cube View, csTimer, Welcome, Help, About)
# and Platform Window Helpers.

import ctypes
import os
import platform
import re
import sys

import PySide6
from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QFont, QKeySequence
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
    QMessageBox,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSlider,
    QTabWidget,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

PYSIDE6_VERSION = getattr(PySide6, "__version__", "Installed")

try:
    import numpy as _np
    NUMPY_VERSION = getattr(_np, "__version__", "Installed")
except ImportError:
    NUMPY_VERSION = "Not Installed"

from cube_data import (
    APP_NAME,
    APP_VERSION,
    BUILTIN_BASICS,
    DEFAULT_KEYBINDS,
    DEFAULT_PROJECTION,
    DEFAULT_VIEW_ELEV,
    DEFAULT_VIEW_YAW,
    FACE_DEFS,
    HELP_CONTROLS,
    HELP_LIBRARY_PLAYBACK,
    HELP_NOTATION,
    HELP_SHORTCUTS,
    HELP_SKINS,
    HELP_TRANSLATION,
    KEYBIND_DEFS,
    KEYBIND_SCOPE_LABELS,
    OLL_GROUPS,
    PLL_SETS,
    ROUX_CMLL_SETS,
    ROUX_LSE_ESSENTIALS,
    ROUX_TWOLOOK_CMLL,
    SKIN_FACE_ORDER,
    SKIN_IMAGE_EXTS,
    SKIN_MEDIA_EXTS,
    TWOLOOK_OLL,
    VIDEO_EXTS,
    ZZ_COLL_SETS,
    ZZ_EPLL,
    ZZ_OCLL,
    ZZ_ZBLL_STARTER,
    build_shortcuts_help_text,
    load_help_text,
)
from cube_io import count_alg_moves, is_color_dark, parse_cstimer_bt_moves
from cube_renderer import HAS_PYOPENGL, HAS_QT_OPENGL, PYOPENGL_VERSION
from cube_skins import HAS_MULTIMEDIA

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
        btn_split = QPushButton("Reset Workspace Split")
        btn_split.setToolTip("Re-center the main splitter divider to default proportions")
        btn_split.clicked.connect(lambda: app._reset_workspace_layout() if hasattr(app, "_reset_workspace_layout") else None)
        btn_ok = QPushButton("OK")
        btn_ok.setMinimumWidth(88)
        btn_ok.clicked.connect(self._on_ok)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_def)
        btns.addWidget(btn_split)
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


def keybinds_conflict(scope_a, scope_b):
    """Return True if two keybind scopes overlap (global overlaps everything; playback & timer are disjoint)."""
    if scope_a == "global" or scope_b == "global":
        return True
    return scope_a == scope_b


class KeyCaptureButton(QPushButton):
    """Click-to-record keyboard shortcut button supporting single keys and modifier combos."""

    key_captured = Signal(str)

    _MODIFIER_KEYS = {
        Qt.Key.Key_Control,
        Qt.Key.Key_Shift,
        Qt.Key.Key_Alt,
        Qt.Key.Key_Meta,
        Qt.Key.Key_AltGr,
        Qt.Key.Key_CapsLock,
        Qt.Key.Key_NumLock,
        Qt.Key.Key_ScrollLock,
    }

    def __init__(self, seq_str="", parent=None):
        super().__init__(parent)
        self._seq = seq_str or ""
        self._capturing = False
        self.setMinimumWidth(148)
        self.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._refresh_text()
        self.clicked.connect(self._start_capture)

    def sequence(self):
        return self._seq

    def set_sequence(self, seq_str):
        self._seq = (seq_str or "").strip()
        self._capturing = False
        self._refresh_text()

    def _refresh_text(self):
        if self._capturing:
            self.setText("Press key... (Esc)")
        else:
            self.setText(self._seq if self._seq else "(Unbound)")

    def _start_capture(self):
        self._capturing = True
        self._refresh_text()
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    def focusOutEvent(self, event):
        if self._capturing:
            self._capturing = False
            self._refresh_text()
        super().focusOutEvent(event)

    def keyPressEvent(self, event):
        if not self._capturing:
            super().keyPressEvent(event)
            return
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self._capturing = False
            self._refresh_text()
            event.accept()
            return
        if key in self._MODIFIER_KEYS or key == Qt.Key.Key_unknown:
            event.accept()
            return
        mods = event.modifiers() & (
            Qt.KeyboardModifier.ControlModifier
            | Qt.KeyboardModifier.ShiftModifier
            | Qt.KeyboardModifier.AltModifier
            | Qt.KeyboardModifier.MetaModifier
        )
        # Strip Shift for shifted punctuation like '[' / ']' unless paired with Space/arrows/letters
        if mods == Qt.KeyboardModifier.ShiftModifier and key not in (
            Qt.Key.Key_Space, Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down,
            Qt.Key.Key_Tab, Qt.Key.Key_Return, Qt.Key.Key_Enter,
        ) and not (Qt.Key.Key_A <= key <= Qt.Key.Key_Z) and not (Qt.Key.Key_F1 <= key <= Qt.Key.Key_F12):
            mods = Qt.KeyboardModifier.NoModifier

        comb = QKeySequence(int(mods.value) | int(key))
        seq_str = comb.toString(QKeySequence.SequenceFormat.PortableText).strip()
        self._capturing = False
        if seq_str:
            self._seq = seq_str
            self._refresh_text()
            self.key_captured.emit(seq_str)
        else:
            self._refresh_text()
        event.accept()


class PreferencesDialog(QDialog):
    def __init__(self, parent, app, initial_tab=0):
        super().__init__(parent)
        self.setWindowTitle("Preferences")
        self.app = app
        self._kb_buttons = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        tabs = QTabWidget()
        self.tab_files = QWidget()
        self.tab_perf = QWidget()
        self.tab_keys = QWidget()
        tabs.addTab(self.tab_files, "Files && Startup")
        tabs.addTab(self.tab_perf, "Animation && Performance")
        tabs.addTab(self.tab_keys, "Keybinds")
        tabs.setCurrentIndex(max(0, min(2, int(initial_tab))))
        layout.addWidget(tabs, 1)

        self._build_files_tab()
        self._build_perf_tab()
        self._build_keybinds_tab()

        foot = QHBoxLayout()
        foot.addStretch()
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        foot.addWidget(btn_close)
        layout.addLayout(foot)

        center_window_on_parent(self, app, 720, 560, is_color_dark(app.get_active_scheme()["bg"]))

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

        sep_w = QFrame()
        sep_w.setFrameShape(QFrame.Shape.HLine)
        lay.addWidget(sep_w)

        self.chk_show_welcome = QCheckBox("Show Welcome overview popup on startup")
        self.chk_show_welcome.setChecked(bool(self.app.settings.get("show_welcome", True)))
        self.chk_show_welcome.toggled.connect(self._on_toggle_show_welcome)
        lay.addWidget(self.chk_show_welcome)

        self.chk_ctrl_left = QCheckBox("Place Workspace Controls on Left Side of 3D Cube")
        self.chk_ctrl_left.setChecked(bool(self.app.settings.get("controls_on_left", False)))
        self.chk_ctrl_left.toggled.connect(
            lambda checked: self.app._on_toggle_controls_left(checked) if hasattr(self.app, "_on_toggle_controls_left") else None
        )
        lay.addWidget(self.chk_ctrl_left)
        lay.addStretch()

    def _on_toggle_show_welcome(self, checked):
        self.app.settings["show_welcome"] = bool(checked)
        self.app.save_settings()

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

    def _build_keybinds_tab(self):
        lay = QVBoxLayout(self.tab_keys)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        info = QLabel(
            "Click any shortcut button, then press your desired key or combo (e.g. Space, R, Ctrl+K). "
            "Playback and Timer modes are separate scopes, so Space can safely control both."
        )
        info.setWordWrap(True)
        lay.addWidget(info)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        inner_lay = QVBoxLayout(inner)
        inner_lay.setContentsMargins(4, 4, 8, 4)
        inner_lay.setSpacing(10)

        kb_map = self.app.settings.get("keybinds", dict(DEFAULT_KEYBINDS))
        self._kb_buttons = {}

        for scope_key in ("global", "playback", "timer"):
            grp = QGroupBox(KEYBIND_SCOPE_LABELS[scope_key])
            grid = QGridLayout(grp)
            grid.setHorizontalSpacing(8)
            grid.setVerticalSpacing(5)
            row_i = 0
            for aid, label, scope, default_seq in KEYBIND_DEFS:
                if scope != scope_key:
                    continue
                lbl = QLabel(label)
                lbl.setObjectName("panelLabel")
                grid.addWidget(lbl, row_i, 0)

                cap_btn = KeyCaptureButton(kb_map.get(aid, default_seq))
                cap_btn.key_captured.connect(lambda seq, a=aid, s=scope: self._on_keybind_changed(a, s, seq))
                self._kb_buttons[aid] = cap_btn
                grid.addWidget(cap_btn, row_i, 1)

                btn_clr = QPushButton("Clear")
                btn_clr.setObjectName("compactBtn")
                btn_clr.setFixedWidth(54)
                btn_clr.clicked.connect(lambda _c=False, a=aid: self._set_keybind_value(a, ""))
                grid.addWidget(btn_clr, row_i, 2)

                btn_rst = QPushButton("Default")
                btn_rst.setObjectName("compactBtn")
                btn_rst.setFixedWidth(62)
                btn_rst.setToolTip(f"Reset to default ({default_seq})")
                btn_rst.clicked.connect(lambda _c=False, a=aid, s=scope, d=default_seq: self._on_keybind_changed(a, s, d))
                grid.addWidget(btn_rst, row_i, 3)
                row_i += 1
            grid.setColumnStretch(0, 1)
            inner_lay.addWidget(grp)

        inner_lay.addStretch()
        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)

        kb_foot = QHBoxLayout()
        btn_reset_all = QPushButton("Reset All Keybinds to Default")
        btn_reset_all.clicked.connect(self._reset_all_keybinds)
        kb_foot.addWidget(btn_reset_all)
        kb_foot.addStretch()
        lay.addLayout(kb_foot)

    def _on_keybind_changed(self, action_id, scope, new_seq):
        new_seq = (new_seq or "").strip()
        kb_map = self.app.settings.setdefault("keybinds", dict(DEFAULT_KEYBINDS))
        old_seq = kb_map.get(action_id, "")

        if new_seq:
            norm_new = new_seq.lower()
            conflicts = []
            for other_id, other_lbl, other_scope, _ in KEYBIND_DEFS:
                if other_id == action_id:
                    continue
                if keybinds_conflict(scope, other_scope) and kb_map.get(other_id, "").strip().lower() == norm_new:
                    conflicts.append((other_id, other_lbl))
            if conflicts:
                names = ", ".join(lbl for _, lbl in conflicts)
                ans = QMessageBox.question(
                    self,
                    "Keybind Conflict",
                    f"'{new_seq}' is already bound to:\n  • {names}\n\n"
                    f"Reassign '{new_seq}' to this action and clear the conflicting binding?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if ans != QMessageBox.StandardButton.Yes:
                    self._kb_buttons[action_id].set_sequence(old_seq)
                    return
                for other_id, _ in conflicts:
                    kb_map[other_id] = ""
                    if other_id in self._kb_buttons:
                        self._kb_buttons[other_id].set_sequence("")

        self._set_keybind_value(action_id, new_seq)

    def _set_keybind_value(self, action_id, new_seq):
        kb_map = self.app.settings.setdefault("keybinds", dict(DEFAULT_KEYBINDS))
        kb_map[action_id] = (new_seq or "").strip()
        if action_id in self._kb_buttons:
            self._kb_buttons[action_id].set_sequence(kb_map[action_id])
        self.app.save_settings()
        if hasattr(self.app, "apply_keybinds"):
            self.app.apply_keybinds()

    def _reset_all_keybinds(self):
        kb_map = dict(DEFAULT_KEYBINDS)
        self.app.settings["keybinds"] = kb_map
        for aid, btn in self._kb_buttons.items():
            btn.set_sequence(kb_map.get(aid, ""))
        self.app.save_settings()
        if hasattr(self.app, "apply_keybinds"):
            self.app.apply_keybinds()



def matches_move_filter(moves_count, query):
    """Match an integer move count against exact values (14), comparisons (<=12, <12, >=10, >10), or ranges (10-14)."""
    q = (query or "").strip()
    if not q:
        return True
    # Range: e.g. 10-14 or 10..14
    m_range = re.match(r"^(\d+)\s*(?:-|\.\.)\s*(\d+)$", q)
    if m_range:
        lo, hi = int(m_range.group(1)), int(m_range.group(2))
        if lo > hi:
            lo, hi = hi, lo
        return lo <= moves_count <= hi
    # Comparison: <=12, >=10, <12, >10, =14, ==14
    m_cmp = re.match(r"^(<=|>=|==|<|>|=)\s*(\d+)$", q)
    if m_cmp:
        op, val = m_cmp.group(1), int(m_cmp.group(2))
        if op == "<=": return moves_count <= val
        if op == ">=": return moves_count >= val
        if op == "<":  return moves_count < val
        if op == ">":  return moves_count > val
        return moves_count == val
    # Exact integer: 14
    if q.isdigit():
        return moves_count == int(q)
    # While user is mid-typing an operator like "<=" or "10-", don't empty results prematurely
    if re.match(r"^(<=|>=|==|<|>|=|\d+\s*-|\d+\s*\.\.?)$", q):
        return True
    return str(moves_count).startswith(q)


class AlgorithmBrowserDialog(QDialog):
    """Searchable, tabbed Popup Algorithm Browser with 5 simultaneous filters, ★ Favorites & Move Counts."""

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

        # 5-Field Simultaneous Search Panel
        filter_box = QGroupBox("Search Filters (combine any fields simultaneously)")
        fgrid = QGridLayout(filter_box)
        fgrid.setContentsMargins(8, 8, 8, 8)
        fgrid.setHorizontalSpacing(8)
        fgrid.setVerticalSpacing(4)

        self.search_name = QLineEdit()
        self.search_name.setPlaceholderText("e.g. T-Perm, H1, Sune")
        self.search_cat = QLineEdit()
        self.search_cat.setPlaceholderText("e.g. PLL, OLL, CMLL, LSE")
        self.search_cuber = QLineEdit()
        self.search_cuber.setPlaceholderText("e.g. J Perm, Kian, Tao Yu")
        self.search_moves = QLineEdit()
        self.search_moves.setPlaceholderText("14, <=12, 10-14")
        self.search_moves.setFixedWidth(115)
        self.search_alg = QLineEdit()
        self.search_alg.setPlaceholderText("e.g. R U R', M2, Rw")

        self._search_fields = [
            self.search_name,
            self.search_cat,
            self.search_cuber,
            self.search_moves,
            self.search_alg,
        ]
        for fld in self._search_fields:
            fld.textChanged.connect(self._refresh_tree)

        lbl_headers = ["Case / Name:", "Category:", "Cuber Set:", "Moves:", "Algorithm:"]
        for col_i, txt in enumerate(lbl_headers):
            lbl = QLabel(txt)
            lbl.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            lbl.setObjectName("panelLabel")
            fgrid.addWidget(lbl, 0, col_i)

        fgrid.addWidget(self.search_name, 1, 0)
        fgrid.addWidget(self.search_cat, 1, 1)
        fgrid.addWidget(self.search_cuber, 1, 2)
        fgrid.addWidget(self.search_moves, 1, 3)
        fgrid.addWidget(self.search_alg, 1, 4)

        btn_clear_search = QPushButton("Clear All")
        btn_clear_search.setFixedWidth(78)
        btn_clear_search.clicked.connect(self._clear_search)
        fgrid.addWidget(btn_clear_search, 1, 5)

        self.count_lbl = QLabel("")
        self.count_lbl.setFont(QFont("Consolas", 9))
        self.count_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.count_lbl.setObjectName("panelLabel")
        fgrid.addWidget(self.count_lbl, 0, 5)

        fgrid.setColumnStretch(0, 2)
        fgrid.setColumnStretch(1, 2)
        fgrid.setColumnStretch(2, 2)
        fgrid.setColumnStretch(3, 0)
        fgrid.setColumnStretch(4, 3)
        fgrid.setColumnStretch(5, 0)
        layout.addWidget(filter_box)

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
        self.search_hint_lbl = QLabel("Tip: Combine any of the 5 search fields above to narrow across all 629+ algorithms.")
        self.search_hint_lbl.setFont(QFont("Segoe UI", 9))
        sub_row.addWidget(self.search_hint_lbl)
        layout.addWidget(self.sub_row_widget)

        # 6-Column Results Tree (★, Case / Name, Category, Cuber Set, Moves, Algorithm)
        self.tree = QTreeWidget()
        self.tree.setColumnCount(6)
        self.tree.setHeaderLabels(["★", "Case / Name", "Category", "Cuber Set", "Moves", "Algorithm"])
        self.tree.setAlternatingRowColors(True)
        self.tree.setRootIsDecorated(False)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree.setUniformRowHeights(True)
        hdr = self.tree.header()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        hdr.resizeSection(0, 34)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        hdr.resizeSection(1, 195)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        hdr.resizeSection(2, 175)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        hdr.resizeSection(3, 165)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        hdr.resizeSection(4, 60)
        hdr.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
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
        center_window_on_parent(self, parent, 1100, 660, is_dark)
        self.search_name.setFocus()

    def _has_active_search(self):
        return any(fld.text().strip() for fld in self._search_fields)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Down and any(fld.hasFocus() for fld in self._search_fields):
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
                "name": item["name"], "category": "Custom", "cuber": "User",
                "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
                "fav_key": fav_key, "kind": "custom", "args": (idx,),
            })

        for item in BUILTIN_BASICS:
            fav_key = self.app.alg_favorite_key("locked", "Basics", item["name"])
            entries.append({
                "tab": "basics", "sub1": "Built-in Basics", "sub2": "Built-in Basics",
                "name": item["name"], "category": "Basics", "cuber": "Standard",
                "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
                "fav_key": fav_key, "kind": "locked", "args": ("Basics", item["name"], item["alg"]),
            })
        for idx, item in enumerate(self.app.user_basics):
            fav_key = self.app.alg_favorite_key("user_basic", item["name"], item["alg"])
            entries.append({
                "tab": "basics", "sub1": "User Basics", "sub2": "User Basics",
                "name": item["name"], "category": "Basics", "cuber": "User",
                "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
                "fav_key": fav_key, "kind": "user_basic", "args": (idx,),
            })

        for item in TWOLOOK_OLL:
            fav_key = self.app.alg_favorite_key("locked", "OLL", item["name"])
            entries.append({
                "tab": "oll", "sub1": "2-Look OLL (First 10 Cases)", "sub2": "2-Look OLL",
                "name": item["name"], "category": "OLL • 2-Look", "cuber": "Standard",
                "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
                "fav_key": fav_key, "kind": "locked", "args": ("OLL", item["name"], item["alg"]),
                "is_2look": True,
            })

        for grp_name, cases in OLL_GROUPS:
            for cname, calg in cases:
                fav_key = self.app.alg_favorite_key("locked", "OLL", cname)
                entries.append({
                    "tab": "oll", "sub1": grp_name, "sub2": grp_name,
                    "name": cname, "category": f"OLL • {grp_name}", "cuber": "Standard",
                    "alg": calg, "moves": count_alg_moves(calg, puz),
                    "fav_key": fav_key, "kind": "locked", "args": ("OLL", cname, calg),
                })

        for set_name, alg_list in PLL_SETS.items():
            cat_arg = f"PLL ({set_name})"
            for pname, palg in alg_list:
                fav_key = self.app.alg_favorite_key("locked", cat_arg, pname)
                entries.append({
                    "tab": "pll", "sub1": set_name, "sub2": set_name,
                    "name": pname, "category": "PLL", "cuber": set_name,
                    "alg": palg, "moves": count_alg_moves(palg, puz),
                    "fav_key": fav_key, "kind": "locked", "args": (cat_arg, pname, palg),
                })

        for cname, calg in ROUX_TWOLOOK_CMLL:
            fav_key = self.app.alg_favorite_key("locked", "Roux 2-Look CMLL", cname)
            entries.append({
                "tab": "roux", "sub1": "2-Look CMLL (9)", "sub2": "2-Look CMLL",
                "name": cname, "category": "Roux • 2-Look CMLL", "cuber": "Standard",
                "alg": calg, "moves": count_alg_moves(calg, puz),
                "fav_key": fav_key, "kind": "locked", "args": ("Roux 2-Look CMLL", cname, calg),
            })

        for cname, calg in ROUX_LSE_ESSENTIALS:
            fav_key = self.app.alg_favorite_key("locked", "Roux LSE", cname)
            entries.append({
                "tab": "roux", "sub1": "LSE Essentials (10)", "sub2": "LSE Essentials",
                "name": cname, "category": "Roux • LSE", "cuber": "Standard",
                "alg": calg, "moves": count_alg_moves(calg, puz),
                "fav_key": fav_key, "kind": "locked", "args": ("Roux LSE", cname, calg),
            })

        for cuber_name, shape_groups in ROUX_CMLL_SETS.items():
            cat_arg = f"CMLL ({cuber_name})"
            for grp_name, cases in shape_groups:
                for cname, calg in cases:
                    fav_key = self.app.alg_favorite_key("locked", cat_arg, cname)
                    entries.append({
                        "tab": "roux", "sub1": f"Full CMLL — {cuber_name}", "sub2": grp_name,
                        "name": cname, "category": f"Roux CMLL • {grp_name}", "cuber": cuber_name,
                        "alg": calg, "moves": count_alg_moves(calg, puz),
                        "fav_key": fav_key, "kind": "locked", "args": (cat_arg, cname, calg),
                        "is_full_cmll": True,
                    })

        for cname, calg in ZZ_OCLL:
            fav_key = self.app.alg_favorite_key("locked", "ZZ OCLL", cname)
            entries.append({
                "tab": "zz", "sub1": "OCLL (7) + EPLL (4)", "sub2": "OCLL (7)",
                "name": cname, "category": "ZZ • OCLL", "cuber": "Standard",
                "alg": calg, "moves": count_alg_moves(calg, puz),
                "fav_key": fav_key, "kind": "locked", "args": ("ZZ OCLL", cname, calg),
            })

        for cname, calg in ZZ_EPLL:
            fav_key = self.app.alg_favorite_key("locked", "ZZ EPLL", cname)
            entries.append({
                "tab": "zz", "sub1": "OCLL (7) + EPLL (4)", "sub2": "EPLL (4)",
                "name": cname, "category": "ZZ • EPLL", "cuber": "Standard",
                "alg": calg, "moves": count_alg_moves(calg, puz),
                "fav_key": fav_key, "kind": "locked", "args": ("ZZ EPLL", cname, calg),
            })

        for grp_name, cases in ZZ_ZBLL_STARTER:
            for cname, calg in cases:
                fav_key = self.app.alg_favorite_key("locked", "ZZ ZBLL Starter", cname)
                entries.append({
                    "tab": "zz", "sub1": "ZBLL Starter (20)", "sub2": grp_name,
                    "name": cname, "category": f"ZZ ZBLL • {grp_name}", "cuber": "ZBLL Starter",
                    "alg": calg, "moves": count_alg_moves(calg, puz),
                    "fav_key": fav_key, "kind": "locked", "args": ("ZZ ZBLL Starter", cname, calg),
                })

        for cuber_name, shape_groups in ZZ_COLL_SETS.items():
            cat_arg = f"COLL ({cuber_name})"
            for grp_name, cases in shape_groups:
                for cname, calg in cases:
                    fav_key = self.app.alg_favorite_key("locked", cat_arg, cname)
                    entries.append({
                        "tab": "zz", "sub1": f"Full COLL — {cuber_name}", "sub2": grp_name,
                        "name": cname, "category": f"ZZ COLL • {grp_name}", "cuber": cuber_name,
                        "alg": calg, "moves": count_alg_moves(calg, puz),
                        "fav_key": fav_key, "kind": "locked", "args": (cat_arg, cname, calg),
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
        for fld in self._search_fields:
            fld.blockSignals(True)
            fld.clear()
            fld.blockSignals(False)
        self._refresh_tree()
        self.search_name.setFocus()

    def _switch_tab(self, key):
        self.active_tab = key
        for k, btn in self.tab_buttons.items():
            btn.setChecked(k == key)
        if self._has_active_search():
            for fld in self._search_fields:
                fld.blockSignals(True)
                fld.clear()
                fld.blockSignals(False)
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

    @staticmethod
    def _field_matches(text_val, query):
        q = query.strip().lower()
        if not q:
            return True
        low = text_val.lower()
        return all(tok in low for tok in q.split())

    def _filtered_entries(self):
        q_name = self.search_name.text().strip()
        q_cat = self.search_cat.text().strip()
        q_cuber = self.search_cuber.text().strip()
        q_moves = self.search_moves.text().strip()
        q_alg = self.search_alg.text().strip()

        if any((q_name, q_cat, q_cuber, q_moves, q_alg)):
            seen = set()
            results = []
            for e in self._all_entries:
                if e.get("is_2look"):
                    continue
                if q_name and not self._field_matches(e["name"], q_name):
                    continue
                if q_cat and not self._field_matches(e["category"], q_cat):
                    continue
                if q_cuber and not self._field_matches(e["cuber"], q_cuber):
                    continue
                if q_moves and not matches_move_filter(e["moves"], q_moves):
                    continue
                if q_alg and not self._field_matches(e["alg"], q_alg):
                    continue
                sig = (e["kind"], e["args"])
                if sig not in seen:
                    seen.add(sig)
                    results.append(e)
            results.sort(
                key=lambda e: (
                    0 if e["fav_key"] in self.app.favorites else 1,
                    e["name"].lower(),
                    e["category"].lower(),
                    e["cuber"].lower(),
                )
            )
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
                out.sort(key=lambda e: (e["name"].lower(), e["cuber"].lower()))
                return out
            return [e for e in self._all_entries if e["tab"] == "pll" and e["sub1"] == sub1]

        if tab == "roux":
            if sub1 == "Full CMLL — All 5 Cubers (Compare)":
                out = [e for e in self._all_entries if e.get("is_full_cmll")]
                if sub2 and sub2 != "All Shapes":
                    out = [e for e in out if e["sub2"] == sub2]
                out.sort(key=lambda e: (e["sub2"].lower(), e["name"].lower(), e["cuber"].lower()))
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
                out.sort(key=lambda e: (e["sub2"].lower(), e["name"].lower(), e["cuber"].lower()))
                return out
            out = [e for e in self._all_entries if e["tab"] == "zz" and e["sub1"] == sub1]
            if (sub1.startswith("Full COLL") or sub1 == "ZBLL Starter (20)") and sub2 and sub2 != "All Sets":
                out = [e for e in out if e["sub2"] == sub2]
            return out

        return []

    def _refresh_tree(self):
        searching = self._has_active_search()
        self.sub_row_widget.setVisible(not searching)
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
                e["cuber"],
                str(e["moves"]),
                alg_preview,
            ])
            item.setTextAlignment(0, Qt.AlignmentFlag.AlignCenter)
            item.setTextAlignment(4, Qt.AlignmentFlag.AlignCenter)
            item.setFont(5, mono_fnt)
            item.setData(0, Qt.ItemDataRole.UserRole, e)
            self.tree.addTopLevelItem(item)
        if self.tree.topLevelItemCount() > 0:
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
        scope = "matches" if searching else "algorithms"
        self.count_lbl.setText(f"{len(rows)} {scope}")

    def _on_item_clicked(self, item, col):
        if col == 0 and item is not None:
            e = item.data(0, Qt.ItemDataRole.UserRole)
            if e:
                now_fav = self.app.toggle_favorite_key(e["fav_key"])
                item.setText(0, "★" if now_fav else "☆")
                self._update_tab_counts()
                if self.active_tab == "favorites" and not self._has_active_search() and not now_fav:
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


class WelcomeDialog(QDialog):
    """Opening overview popup explaining algorithm translation and core features."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        sc = app.get_active_scheme()
        self.setWindowTitle(f"Welcome — {APP_NAME} (v{APP_VERSION})")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(10)

        hdr = QLabel(f"Welcome to {APP_NAME}")
        hdr.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        hdr.setWordWrap(True)
        hdr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hdr)

        sub = QLabel(f"Version {APP_VERSION} — Modular PySide6 + OpenGL Desktop Edition")
        sub.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet(f"color: {sc['accent']};")
        layout.addWidget(sub)

        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep1)

        intro = QLabel(
            "This program is designed to take any Rubik's Cube algorithm and translate it live "
            "to any other viewed side—for example, turning the cube upside down or rotating it "
            "to any of the 24 orientations—automatically generating Re-oriented, Swapped L/R, "
            "and True Undo / Inverse moves as you rotate the 3D cube."
        )
        intro.setWordWrap(True)
        intro.setFont(QFont("Segoe UI", 10))
        layout.addWidget(intro)

        feat_box = QGroupBox("Key Features at a Glance")
        feat_lay = QVBoxLayout(feat_box)
        feat_lay.setSpacing(6)
        feats = [
            "• 3 Dedicated Working Modes (Mode Menu): Switch cleanly between Translation Mode, "
            "Playback Mode (large 3D cube + timeline scrubber, clickable moves, TPS presets & csTimer solve player), "
            "and Timer / Stopwatch Mode (giant WCA timer stage, 15s inspection, hideable 2D skinned 6-face net & mini 3D scrambled cube, Ao5/Ao12 stats).",
            "• 629+ Built-In Algorithms & 5-Field Search (Ctrl+K): Built-in method packs live in data/algorithms/*.json "
            "while your personal Custom & Basics stay separate; search Case, Category, Cuber Set, Moves, and Algorithm simultaneously.",
            "• Stepped TPS Speed (0.25–20.0 TPS) & Custom Keybinds: Dial in exact Turns Per Second, "
            "or remap any keyboard shortcut in File -> Preferences -> Keybinds.",
            "• Editable UI Themes, Custom Cube Skins & External Help: Edit data/themes.json and click UI Themes -> Reload Themes "
            "to apply live, apply image/GIF/video Cube Skins across 3D & 2D Net views, and export PNG snapshots.",
        ]
        for line in feats:
            lbl = QLabel(line)
            lbl.setWordWrap(True)
            lbl.setFont(QFont("Segoe UI", 9))
            lbl.setObjectName("panelLabel")
            feat_lay.addWidget(lbl)
        layout.addWidget(feat_box)

        foot = QHBoxLayout()
        foot.setSpacing(10)
        self.chk_dont_show = QCheckBox("Don't show on startup")
        self.chk_dont_show.setChecked(not bool(app.settings.get("show_welcome", True)))
        foot.addWidget(self.chk_dont_show)
        foot.addStretch()

        btn_start = QPushButton("Get Started")
        btn_start.setDefault(True)
        btn_start.setMinimumWidth(116)
        btn_start.clicked.connect(self.accept)
        foot.addWidget(btn_start)
        layout.addLayout(foot)

        self.finished.connect(self._persist_choice)
        center_window_on_parent(self, parent, 640, None, is_color_dark(sc["bg"]))

    def _persist_choice(self, _res=0):
        want_show = not self.chk_dont_show.isChecked()
        if self.app.settings.get("show_welcome", True) != want_show:
            self.app.settings["show_welcome"] = want_show
            self.app.save_settings()


class HelpDialog(QDialog):
    def __init__(self, parent, initial_tab=0, app=None):
        super().__init__(parent)
        self.setWindowTitle("All Help — Documentation")
        self.app = app

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.nb = QTabWidget()
        self.nb.setUsesScrollButtons(False)
        shortcuts_text = (
            build_shortcuts_help_text(app.settings.get("keybinds"))
            if app is not None
            else build_shortcuts_help_text()
        )
        tabs = [
            ("Cube Control and View", load_help_text("controls", HELP_CONTROLS)),
            ("Move Notation (2x2–7x7)", load_help_text("notation", HELP_NOTATION)),
            ("Translation Explanation", load_help_text("translation", HELP_TRANSLATION)),
            ("Custom Algorithms and Playback", load_help_text("library_playback", HELP_LIBRARY_PLAYBACK)),
            ("Cube Skin", load_help_text("cube_skins", HELP_SKINS)),
            ("Keyboard Shortcuts", shortcuts_text),
        ]
        for title, body in tabs:
            txt = QTextEdit()
            txt.setReadOnly(True)
            txt.setFont(QFont("Segoe UI", 10))
            txt.setPlainText(body.strip())
            self.nb.addTab(txt, title)

        start_idx = max(0, min(int(initial_tab), len(tabs) - 1))
        self.nb.setCurrentIndex(start_idx)
        self.last_tab_index = start_idx
        self.nb.currentChanged.connect(self._on_tab_changed)
        layout.addWidget(self.nb, 1)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        foot = QHBoxLayout()
        foot.addStretch()
        foot.addWidget(btn_close)
        foot.addStretch()
        layout.addLayout(foot)

        # Size wide enough to fit all 6 tabs in one row with zero side scrolling
        tab_bar_w = self.nb.tabBar().sizeHint().width() + 56
        target_w = max(1080, tab_bar_w)
        screen = QApplication.primaryScreen()
        if screen is not None:
            target_w = min(target_w, max(960, screen.availableGeometry().width() - 60))
        is_dark = is_color_dark(app.get_active_scheme()["bg"]) if app else True
        center_window_on_parent(self, parent, target_w, 560, is_dark)

    def _on_tab_changed(self, idx):
        self.last_tab_index = idx
        if self.app is not None:
            self.app.last_help_tab = idx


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


