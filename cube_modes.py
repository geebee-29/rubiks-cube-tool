# cube_modes.py — Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 (v9.1)
# Section 6b: Dedicated Playback Studio Panel (Mode 2) & WCA Timer Stage + Control Panel (Mode 3).

import datetime
import json
import os
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSlider,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from cube_data import (
    DEFAULT_KEYBINDS,
    DEFAULT_TPS,
    DEFAULT_TPS_INDEX,
    PUZZLES,
    TPS_STEPS,
    format_tps_label,
    nearest_tps_index,
)
from cube_io import (
    compute_timer_stats,
    contrast_fg,
    count_alg_moves,
    export_timer_session,
    extract_cstimer_solves,
    format_timer_ms,
    generate_random_scramble,
    is_color_dark,
)
from cube_renderer import CubeNet2DWidget, MiniCube3DWidget


class ClickableTokenView(QTextEdit):
    """Read-only move sequence viewer where clicking any move token jumps playback to that step."""

    token_clicked = Signal(int)  # emits step index (1-based: after that move)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self._token_spans = []  # list of (start_pos, end_pos, token_idx)
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)

    def set_tokens(self, tokens, play_step, scheme_dict):
        dark_in = is_color_dark(scheme_dict["input_bg"])
        done_color = QColor("#4ADE80" if dark_in else "#15803D")
        cur_bg = QColor(scheme_dict["accent"])
        cur_fg = QColor(contrast_fg(scheme_dict["accent"]))
        todo_fg = QColor(scheme_dict["input_fg"])

        fmt_done = QTextCharFormat()
        fmt_done.setForeground(done_color)
        fmt_cur = QTextCharFormat()
        fmt_cur.setBackground(cur_bg)
        fmt_cur.setForeground(cur_fg)
        fmt_todo = QTextCharFormat()
        fmt_todo.setForeground(todo_fg)

        self.clear()
        self._token_spans = []
        cursor = self.textCursor()
        n = len(tokens)
        if n == 0:
            cursor.insertText("(no moves loaded — pick an algorithm, scramble, or load a playback file)", fmt_todo)
            return

        pos = 0
        for idx, (b, m) in enumerate(tokens):
            tok = f"{b}{m}"
            fmt = fmt_done if idx < play_step else (fmt_cur if idx == play_step else fmt_todo)
            start = pos
            cursor.insertText(tok, fmt)
            end = start + len(tok)
            self._token_spans.append((start, end, idx))
            pos = end
            if idx < n - 1:
                cursor.insertText(" ", fmt_todo)
                pos += 1
        self.moveCursor(QTextCursor.MoveOperation.Start)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._token_spans:
            tc = self.cursorForPosition(event.position().toPoint())
            cpos = tc.position()
            for start, end, idx in self._token_spans:
                if start <= cpos <= end:
                    self.token_clicked.emit(idx + 1)
                    event.accept()
                    return
        super().mousePressEvent(event)


class PlaybackStudioPanel(QWidget):
    """Mode 2 right-hand workspace: dedicated solve & algorithm player without Translated Algorithms."""

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self._syncing_slider = False
        self._session_solves = []

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 0, 0, 0)
        root.setSpacing(8)

        # 1. Puzzle & Cube View Card
        pv_box = QGroupBox("Puzzle && View")
        pv_lay = QVBoxLayout(pv_box)
        pv_lay.setSpacing(6)

        r1 = QHBoxLayout()
        r1.setSpacing(6)
        r1.addWidget(QLabel("Puzzle:"))
        self.puzzle_combo = QComboBox()
        self.puzzle_combo.addItems(PUZZLES)
        self.puzzle_combo.setCurrentText(app.puzzle)
        self.puzzle_combo.currentTextChanged.connect(app._on_puzzle_combo_changed)
        r1.addWidget(self.puzzle_combo)
        r1.addStretch()
        btn_view = QPushButton("Cube View...")
        btn_view.clicked.connect(app._open_cube_view_dialog)
        r1.addWidget(btn_view)
        btn_rst_view = QPushButton("Reset View")
        btn_rst_view.clicked.connect(app._reset_view_only)
        r1.addWidget(btn_rst_view)
        pv_lay.addLayout(r1)

        r2 = QHBoxLayout()
        r2.setSpacing(10)
        self.chk_labels = QCheckBox("FRONT / TOP Labels")
        self.chk_labels.setChecked(app.show_labels)
        self.chk_labels.toggled.connect(app._on_toggle_labels)
        self.chk_letters = QCheckBox("Center Letters")
        self.chk_letters.setChecked(app.show_letters)
        self.chk_letters.toggled.connect(app._on_toggle_letters)
        self.chk_ref = QCheckBox("Original Position Cube")
        self.chk_ref.setChecked(app.show_ref_cube)
        self.chk_ref.toggled.connect(app._on_toggle_ref_cube)
        r2.addWidget(self.chk_labels)
        r2.addWidget(self.chk_letters)
        r2.addWidget(self.chk_ref)
        r2.addStretch()
        pv_lay.addLayout(r2)
        root.addWidget(pv_box)

        # 2. Algorithm / User Solve Selection Card
        src_box = QGroupBox("Algorithm && User Solve Selection")
        src_lay = QVBoxLayout(src_box)
        src_lay.setSpacing(6)

        pick_row = QHBoxLayout()
        pick_row.setSpacing(4)
        self.alg_btn = QPushButton("Select Algorithm (Ctrl+K)  ▾")
        self.alg_btn.setObjectName("algMenuBtn")
        self.alg_btn.clicked.connect(app._open_alg_browser)
        pick_row.addWidget(self.alg_btn, 1)

        self.fav_btn = QPushButton("☆")
        self.fav_btn.setObjectName("compactBtn")
        self.fav_btn.setFixedWidth(34)
        self.fav_btn.setToolTip("Star / Unstar active algorithm in ★ Favorites")
        self.fav_btn.clicked.connect(app._toggle_current_alg_favorite)
        pick_row.addWidget(self.fav_btn)
        src_lay.addLayout(pick_row)

        act_row = QHBoxLayout()
        act_row.setSpacing(6)
        btn_load = QPushButton("Load Playback File (csTimer / Alg)...")
        btn_load.clicked.connect(app._load_playback_file)
        act_row.addWidget(btn_load, 1)

        btn_scr = QPushButton("Random Scramble")
        btn_scr.setToolTip("Generate a fresh WCA-style random scramble")
        btn_scr.clicked.connect(app._generate_random_scramble)
        act_row.addWidget(btn_scr)
        src_lay.addLayout(act_row)

        # Optional multi-solve csTimer selector (shown when csTimer JSON with solves is loaded)
        self.solve_row_widget = QWidget()
        srow = QHBoxLayout(self.solve_row_widget)
        srow.setContentsMargins(0, 0, 0, 0)
        srow.setSpacing(6)
        srow.addWidget(QLabel("Loaded Solve:"))
        self.solve_combo = QComboBox()
        self.solve_combo.currentIndexChanged.connect(self._on_solve_combo_changed)
        srow.addWidget(self.solve_combo, 1)
        self.solve_row_widget.hide()
        src_lay.addWidget(self.solve_row_widget)

        self.source_info_lbl = QLabel("Ready — choose an algorithm, scramble, or load a solve file.")
        self.source_info_lbl.setWordWrap(True)
        self.source_info_lbl.setObjectName("panelLabel")
        src_lay.addWidget(self.source_info_lbl)
        root.addWidget(src_box)

        # 3. Fine Playback Studio Card
        play_box = QGroupBox("Fine Playback Controls && Move Timeline")
        pl_lay = QVBoxLayout(play_box)
        pl_lay.setSpacing(8)

        # Header info: Step + Elapsed Real-Pace Clock
        hdr_row = QHBoxLayout()
        self.step_lbl = QLabel("Step 0 / 0")
        self.step_lbl.setFont(QFont("Consolas", 12, QFont.Weight.Bold))
        hdr_row.addWidget(self.step_lbl)
        hdr_row.addStretch()
        self.clock_lbl = QLabel("")
        self.clock_lbl.setFont(QFont("Consolas", 11))
        self.clock_lbl.setObjectName("panelLabel")
        hdr_row.addWidget(self.clock_lbl)
        pl_lay.addLayout(hdr_row)

        # Clickable Move Sequence Viewer
        hint = QLabel("Click any move below or drag the timeline slider to jump straight to that step:")
        hint.setFont(QFont("Segoe UI", 9))
        hint.setObjectName("panelLabel")
        pl_lay.addWidget(hint)

        self.token_view = ClickableTokenView()
        self.token_view.setFont(QFont("Consolas", 13, QFont.Weight.Bold))
        self.token_view.setMinimumHeight(140)
        self.token_view.token_clicked.connect(app._seek_playback_step)
        pl_lay.addWidget(self.token_view, 1)

        # Timeline Scrubber
        scrub_row = QHBoxLayout()
        scrub_row.setSpacing(8)
        scrub_row.addWidget(QLabel("Timeline:"))
        self.timeline_slider = QSlider(Qt.Orientation.Horizontal)
        self.timeline_slider.setRange(0, 0)
        self.timeline_slider.setValue(0)
        self.timeline_slider.valueChanged.connect(self._on_timeline_changed)
        scrub_row.addWidget(self.timeline_slider, 1)
        pl_lay.addLayout(scrub_row)

        # Transport Row
        tr_row = QHBoxLayout()
        tr_row.setSpacing(5)
        for text, cb in [
            ("|< Reset", app._reset_cube_playback),
            ("< Step", app._step_backward),
            ("◀ Play Back", app._play_backward),
            ("⏸ Pause", app._pause_playback),
            ("Play Fwd ▶", app._play_forward),
            ("Step >", app._step_forward),
        ]:
            b = QPushButton(text)
            b.clicked.connect(cb)
            tr_row.addWidget(b)
        pl_lay.addLayout(tr_row)

        # Setup Case / Loop / Real Pace Row
        opt_row = QHBoxLayout()
        opt_row.setSpacing(8)
        btn_setup = QPushButton("⟲ Setup Case (Apply Inverse)")
        btn_setup.setToolTip("Apply inverse of active sequence so pressing Play visibly solves the cube")
        btn_setup.clicked.connect(app._apply_inverse_setup)
        opt_row.addWidget(btn_setup)

        self.chk_loop = QCheckBox("Loop")
        self.chk_loop.setChecked(app.loop_playback)
        self.chk_loop.toggled.connect(app._on_toggle_loop_playback)
        opt_row.addWidget(self.chk_loop)

        self.chk_real_pace = QCheckBox("Real Pace")
        self.chk_real_pace.setChecked(app.real_pace)
        self.chk_real_pace.toggled.connect(app._on_toggle_real_pace)
        opt_row.addWidget(self.chk_real_pace)
        opt_row.addStretch()
        pl_lay.addLayout(opt_row)

        # Stepped TPS Speed Control + Presets
        tps_row = QHBoxLayout()
        tps_row.setSpacing(8)
        tps_row.addWidget(QLabel("Speed:"))
        self.tps_slider = QSlider(Qt.Orientation.Horizontal)
        self.tps_slider.setRange(0, len(TPS_STEPS) - 1)
        self.tps_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.tps_slider.setTickInterval(2)
        self.tps_slider.setValue(nearest_tps_index(app.play_tps))
        self.tps_slider.valueChanged.connect(self._on_tps_slider_changed)
        tps_row.addWidget(self.tps_slider, 1)

        self.tps_lbl = QLabel(format_tps_label(app.play_tps))
        self.tps_lbl.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        self.tps_lbl.setFixedWidth(74)
        tps_row.addWidget(self.tps_lbl)
        pl_lay.addLayout(tps_row)

        preset_row = QHBoxLayout()
        preset_row.setSpacing(4)
        preset_row.addWidget(QLabel("Presets:"))
        for val in (0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 12.0, 16.0):
            lbl = f"{val:g} TPS"
            b = QPushButton(lbl)
            b.setObjectName("compactBtn")
            b.clicked.connect(lambda _c=False, t=val: app.set_playback_tps(t))
            preset_row.addWidget(b)
        preset_row.addStretch()
        pl_lay.addLayout(preset_row)

        root.addWidget(play_box, 1)

    def set_session_solves(self, solves, selected_idx=0):
        self._session_solves = list(solves or [])
        self.solve_combo.blockSignals(True)
        self.solve_combo.clear()
        for s in self._session_solves:
            mv_cnt = len(s["solution"].split()) if s.get("solution") else 0
            tag = f"{s['session']} #{s['num']} — {s['time_str']}"
            if mv_cnt:
                tag += f" ({mv_cnt} moves)"
            else:
                tag += " (scramble only)"
            self.solve_combo.addItem(tag)
        if 0 <= selected_idx < len(self._session_solves):
            self.solve_combo.setCurrentIndex(selected_idx)
        self.solve_combo.blockSignals(False)
        self.solve_row_widget.setVisible(len(self._session_solves) > 1)

    def _on_solve_combo_changed(self, idx):
        if 0 <= idx < len(self._session_solves):
            s = dict(self._session_solves[idx])
            s["load_mode"] = "solve" if s.get("solution") else "scramble_only"
            self.app._load_cstimer_solve_into_playback(s)

    def _on_timeline_changed(self, val):
        if self._syncing_slider:
            return
        self.app._seek_playback_step(val)

    def _on_tps_slider_changed(self, idx):
        if self._syncing_slider:
            return
        if 0 <= idx < len(TPS_STEPS):
            self.app.set_playback_tps(TPS_STEPS[idx])

    def sync_from_app(self):
        app = self.app
        self._syncing_slider = True
        try:
            if self.puzzle_combo.currentText() != app.puzzle:
                self.puzzle_combo.blockSignals(True)
                self.puzzle_combo.setCurrentText(app.puzzle)
                self.puzzle_combo.blockSignals(False)
            for chk, val in (
                (self.chk_labels, app.show_labels),
                (self.chk_letters, app.show_letters),
                (self.chk_ref, app.show_ref_cube),
                (self.chk_loop, app.loop_playback),
                (self.chk_real_pace, app.real_pace),
            ):
                if chk.isChecked() != val:
                    chk.blockSignals(True)
                    chk.setChecked(val)
                    chk.blockSignals(False)

            self.alg_btn.setText(app.alg_menu_btn.text())
            self.fav_btn.setText(app.fav_btn.text())

            n = len(app.play_tokens)
            self.step_lbl.setText(f"Step {app.play_step} / {n}")
            self.timeline_slider.setRange(0, n)
            self.timeline_slider.setValue(max(0, min(n, app.play_step)))
            self.token_view.set_tokens(app.play_tokens, app.play_step, app.get_active_scheme())

            # Elapsed Real-Pace clock if timestamps present
            if app.play_timestamps and n > 0:
                total_ms = app.play_timestamps[-1] if app.play_timestamps else 0
                cur_ms = app.play_timestamps[min(app.play_step - 1, len(app.play_timestamps) - 1)] if app.play_step > 0 else 0
                self.clock_lbl.setText(f"Solve Time: {cur_ms / 1000.0:.2f}s / {total_ms / 1000.0:.2f}s")
            else:
                est_s = (n / app.play_tps) if (n > 0 and app.play_tps > 0) else 0.0
                self.clock_lbl.setText(f"Est. Duration: {est_s:.1f}s")

            tps_idx = nearest_tps_index(app.play_tps)
            self.tps_slider.setValue(tps_idx)
            self.tps_slider.setEnabled(not (app.real_pace and bool(app.play_timestamps)))
            if app.real_pace and app.play_timestamps:
                self.tps_lbl.setText("Real Pace")
            else:
                self.tps_lbl.setText(format_tps_label(app.play_tps))

            name = app.name_entry.text().strip() or "Active Sequence"
            self.source_info_lbl.setText(f"Active: {name}  ({n} moves)")
        finally:
            self._syncing_slider = False


class AutoFitTimerLabel(QLabel):
    """Huge centered monospace timer readout that auto-scales to fill the main stage cleanly."""

    def __init__(self, text="0.00", parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(130)
        self._last_pt = 96
        self.setFont(QFont("Consolas", self._last_pt, QFont.Weight.Bold))

    def setText(self, text):
        prev_len = len(self.text())
        super().setText(text)
        if len(text) != prev_len:
            self._refit_font()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refit_font()

    def _refit_font(self):
        w = max(120, self.width() - 24)
        h = max(90, self.height() - 12)
        txt = self.text() or "0.00"
        # Use a stable reference width ("88:88.888" / "88.88") so digits don't jitter while ticking
        probe = "8" * max(4, len(txt))
        lo, hi = 42, 220
        best = lo
        while lo <= hi:
            mid = (lo + hi) // 2
            fm = QFontMetrics(QFont("Consolas", mid, QFont.Weight.Bold))
            if fm.horizontalAdvance(probe) <= w and fm.height() <= h:
                best = mid
                lo = mid + 1
            else:
                hi = mid - 1
        if best != self._last_pt:
            self._last_pt = best
            self.setFont(QFont("Consolas", best, QFont.Weight.Bold))


class TimerStageWidget(QFrame):
    """Mode 3 main left stage: Scramble Banner + Giant Timer Digits + Hideable 2D Net & Mini 3D Cube."""

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.setObjectName("viewportFrame")

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 10, 14, 10)
        root.setSpacing(8)

        # 1. Top Scramble Readout + Quick Preview Toggles
        top_bar = QHBoxLayout()
        top_bar.setSpacing(6)
        self.scramble_banner = QLabel("Generating scramble...")
        self.scramble_banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scramble_banner.setWordWrap(True)
        self.scramble_banner.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.scramble_banner.setFont(QFont("Consolas", 13, QFont.Weight.Bold))
        self.scramble_banner.setObjectName("panelLabel")
        top_bar.addWidget(self.scramble_banner, 1)
        root.addLayout(top_bar)

        # 2. Giant Centered Timer Readout (Primary Focus)
        self.time_lbl = AutoFitTimerLabel("0.00")
        root.addWidget(self.time_lbl, 3)

        self.hint_lbl = QLabel("")
        self.hint_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_lbl.setFont(QFont("Segoe UI", 10))
        self.hint_lbl.setObjectName("panelLabel")
        root.addWidget(self.hint_lbl)

        # 3. Quick Inline Action Bar (Penalties, Manual Start/Stop, Show/Hide 2D Net & Mini 3D)
        bar = QHBoxLayout()
        bar.setSpacing(6)
        bar.addStretch()

        self.btn_ok = QPushButton("OK")
        self.btn_ok.setObjectName("compactBtn")
        self.btn_plus2 = QPushButton("+2")
        self.btn_plus2.setObjectName("compactBtn")
        self.btn_dnf = QPushButton("DNF")
        self.btn_dnf.setObjectName("compactBtn")
        self.btn_del_last = QPushButton("Delete Last")
        self.btn_del_last.setObjectName("compactBtn")
        self.btn_manual_toggle = QPushButton("Start / Stop")
        self.btn_manual_toggle.setMinimumWidth(104)

        for b in (self.btn_ok, self.btn_plus2, self.btn_dnf, self.btn_del_last):
            bar.addWidget(b)
        bar.addSpacing(8)
        bar.addWidget(self.btn_manual_toggle)
        bar.addSpacing(14)

        self.btn_toggle_net = QPushButton("2D Net")
        self.btn_toggle_net.setObjectName("compactBtn")
        self.btn_toggle_net.setCheckable(True)
        self.btn_toggle_net.setToolTip("Show or hide the flattened 6-face 2D cube net")
        self.btn_toggle_mini = QPushButton("Mini 3D")
        self.btn_toggle_mini.setObjectName("compactBtn")
        self.btn_toggle_mini.setCheckable(True)
        self.btn_toggle_mini.setToolTip("Show or hide the Mini 3D scrambled cube")
        bar.addWidget(self.btn_toggle_net)
        bar.addWidget(self.btn_toggle_mini)
        bar.addStretch()
        root.addLayout(bar)

        # 4. Bottom Side-by-Side Preview Dock (2D Skinned Net + Mini 3D Scrambled Cube)
        self.preview_dock = QWidget()
        self.preview_dock.setMinimumHeight(210)
        self.preview_dock.setMaximumHeight(290)
        dock_lay = QHBoxLayout(self.preview_dock)
        dock_lay.setContentsMargins(0, 4, 0, 0)
        dock_lay.setSpacing(10)

        self.net_2d = CubeNet2DWidget()
        self.mini_3d = MiniCube3DWidget()
        self.mini_3d.mouse_pressed.connect(app._on_left_press)
        self.mini_3d.mouse_dragged.connect(app._on_mouse_drag)
        self.mini_3d.mouse_released.connect(app._on_mouse_release)

        dock_lay.addWidget(self.net_2d, 3)
        dock_lay.addWidget(self.mini_3d, 2)
        root.addWidget(self.preview_dock, 2)

    def set_preview_visibility(self, show_net, show_mini):
        show_net = bool(show_net)
        show_mini = bool(show_mini)
        self.net_2d.setVisible(show_net)
        self.mini_3d.setVisible(show_mini)
        self.preview_dock.setVisible(show_net or show_mini)

        for btn, val in ((self.btn_toggle_net, show_net), (self.btn_toggle_mini, show_mini)):
            if btn.isChecked() != val:
                btn.blockSignals(True)
                btn.setChecked(val)
                btn.blockSignals(False)
        QTimer.singleShot(0, self.time_lbl._refit_font)


class TimerStudioPanel(QWidget):
    """Mode 3 right-hand workspace: Scramble Controls, Preview Toggles, Live Stats & Session History."""

    HOLD_READY_SEC = 0.30

    def __init__(self, app, stage=None, parent=None):
        super().__init__(parent)
        self.app = app
        self.stage = stage

        # Timer state machine: "idle", "inspecting", "holding", "ready", "running"
        self.state = "idle"
        self._hold_start = 0.0
        self._run_start = 0.0
        self._inspect_start = 0.0
        self._inspect_penalty = 0
        self._last_ms = 0
        self._last_penalty = 0
        self._suppress_release = False

        self.current_scramble = ""
        self.solves = list(app.settings.get("timer_solves", []))
        self.show_net = bool(app.settings.get("timer_show_net", True))
        self.show_mini_3d = bool(app.settings.get("timer_show_mini_3d", True))

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(16)
        self._tick_timer.timeout.connect(self._on_tick)

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 0, 0, 0)
        root.setSpacing(8)

        # 1. Puzzle, Scramble & Timer Options Card
        pv_box = QGroupBox("Puzzle, Scramble && Timer Options")
        pv_lay = QVBoxLayout(pv_box)
        pv_lay.setSpacing(6)

        r1 = QHBoxLayout()
        r1.setSpacing(6)
        r1.addWidget(QLabel("Puzzle:"))
        self.puzzle_combo = QComboBox()
        self.puzzle_combo.addItems(PUZZLES)
        self.puzzle_combo.setCurrentText(app.puzzle)
        self.puzzle_combo.currentTextChanged.connect(app._on_puzzle_combo_changed)
        r1.addWidget(self.puzzle_combo)
        r1.addStretch()
        btn_view = QPushButton("Cube View...")
        btn_view.clicked.connect(app._open_cube_view_dialog)
        r1.addWidget(btn_view)
        btn_rst_view = QPushButton("Reset View")
        btn_rst_view.clicked.connect(app._reset_view_only)
        r1.addWidget(btn_rst_view)
        pv_lay.addLayout(r1)

        self.scramble_edit = QPlainTextEdit()
        self.scramble_edit.setFixedHeight(68)
        self.scramble_edit.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        self.scramble_edit.setPlaceholderText("Random scramble appears here—or paste / load your own scramble...")
        pv_lay.addWidget(self.scramble_edit)

        scr_btns = QHBoxLayout()
        scr_btns.setSpacing(5)
        btn_new_scr = QPushButton("Random Scramble")
        btn_new_scr.clicked.connect(self.generate_new_scramble)
        scr_btns.addWidget(btn_new_scr)

        btn_apply_scr = QPushButton("Apply Own")
        btn_apply_scr.setToolTip("Apply the scramble typed/pasted above to the 2D net & mini 3D cube")
        btn_apply_scr.clicked.connect(self.apply_typed_scramble)
        scr_btns.addWidget(btn_apply_scr)

        btn_load_scr = QPushButton("Load File...")
        btn_load_scr.clicked.connect(self._load_scramble_file)
        scr_btns.addWidget(btn_load_scr)

        btn_play_scr = QPushButton("Play Scramble")
        btn_play_scr.setToolTip("Open this scramble in Playback Mode to step through it on the 3D cube")
        btn_play_scr.clicked.connect(self._send_scramble_to_playback)
        scr_btns.addWidget(btn_play_scr)
        pv_lay.addLayout(scr_btns)

        opt_row1 = QHBoxLayout()
        opt_row1.setSpacing(10)
        self.chk_inspection = QCheckBox("15s Inspection")
        self.chk_inspection.setChecked(bool(app.settings.get("timer_inspection", False)))
        self.chk_inspection.toggled.connect(self._on_opts_changed)
        opt_row1.addWidget(self.chk_inspection)

        self.chk_auto_scr = QCheckBox("Auto-Next Scramble")
        self.chk_auto_scr.setChecked(bool(app.settings.get("timer_auto_scramble", True)))
        self.chk_auto_scr.toggled.connect(self._on_opts_changed)
        opt_row1.addWidget(self.chk_auto_scr)

        self.chk_ms3 = QCheckBox("0.000 ms")
        self.chk_ms3.setChecked(app.settings.get("timer_decimals", 2) == 3)
        self.chk_ms3.toggled.connect(self._on_opts_changed)
        opt_row1.addWidget(self.chk_ms3)
        opt_row1.addStretch()
        pv_lay.addLayout(opt_row1)

        opt_row2 = QHBoxLayout()
        opt_row2.setSpacing(10)
        self.chk_show_net = QCheckBox("Show 2D Net")
        self.chk_show_net.setChecked(self.show_net)
        self.chk_show_net.toggled.connect(self._on_toggle_show_net)
        opt_row2.addWidget(self.chk_show_net)

        self.chk_show_mini = QCheckBox("Show Mini 3D Cube")
        self.chk_show_mini.setChecked(self.show_mini_3d)
        self.chk_show_mini.toggled.connect(self._on_toggle_show_mini)
        opt_row2.addWidget(self.chk_show_mini)

        self.chk_letters = QCheckBox("Center Letters")
        self.chk_letters.setChecked(app.show_letters)
        self.chk_letters.toggled.connect(app._on_toggle_letters)
        opt_row2.addWidget(self.chk_letters)
        opt_row2.addStretch()
        pv_lay.addLayout(opt_row2)

        root.addWidget(pv_box)

        # 2. Session Stats & Solve History Card (Spacious)
        hist_box = QGroupBox("Session Stats && Solve History")
        h_lay = QVBoxLayout(hist_box)
        h_lay.setSpacing(6)

        stats_grid = QGridLayout()
        stats_grid.setHorizontalSpacing(10)
        self.stat_labels = {}
        for col_i, (k, title) in enumerate([
            ("count", "Solves"),
            ("best", "Best"),
            ("mean", "Mean"),
            ("ao5", "Ao5"),
            ("ao12", "Ao12"),
        ]):
            t_lbl = QLabel(title)
            t_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            t_lbl.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            t_lbl.setObjectName("panelLabel")
            v_lbl = QLabel("—")
            v_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            v_lbl.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
            stats_grid.addWidget(t_lbl, 0, col_i)
            stats_grid.addWidget(v_lbl, 1, col_i)
            self.stat_labels[k] = v_lbl
        h_lay.addLayout(stats_grid)

        self.solve_tree = QTreeWidget()
        self.solve_tree.setColumnCount(4)
        self.solve_tree.setHeaderLabels(["#", "Time", "Puzzle", "Scramble"])
        self.solve_tree.setRootIsDecorated(False)
        self.solve_tree.setAlternatingRowColors(True)
        self.solve_tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        hdr = self.solve_tree.header()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        hdr.resizeSection(0, 38)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        hdr.resizeSection(1, 86)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        hdr.resizeSection(2, 60)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.solve_tree.itemDoubleClicked.connect(self._on_history_double_click)
        h_lay.addWidget(self.solve_tree, 1)

        foot = QHBoxLayout()
        foot.setSpacing(5)
        btn_del_sel = QPushButton("Delete Selected")
        btn_del_sel.clicked.connect(self._delete_selected_solve)
        foot.addWidget(btn_del_sel)
        foot.addStretch()

        btn_exp_json = QPushButton("Export csTimer JSON...")
        btn_exp_json.clicked.connect(lambda: self._export_session("json"))
        foot.addWidget(btn_exp_json)

        btn_exp_csv = QPushButton("Export CSV...")
        btn_exp_csv.clicked.connect(lambda: self._export_session("csv"))
        foot.addWidget(btn_exp_csv)

        btn_clear = QPushButton("Clear Session")
        btn_clear.clicked.connect(self._clear_session)
        foot.addWidget(btn_clear)
        h_lay.addLayout(foot)

        root.addWidget(hist_box, 1)

        if self.stage is not None:
            self.attach_stage(self.stage)
        self._refresh_history_ui()

    def attach_stage(self, stage):
        self.stage = stage
        stage.btn_ok.clicked.connect(lambda: self.set_last_penalty(0))
        stage.btn_plus2.clicked.connect(lambda: self.toggle_last_penalty(2000))
        stage.btn_dnf.clicked.connect(lambda: self.toggle_last_penalty(-1))
        stage.btn_del_last.clicked.connect(self.delete_last_solve)
        stage.btn_manual_toggle.clicked.connect(self._on_manual_toggle)
        stage.btn_toggle_net.toggled.connect(self._on_toggle_show_net)
        stage.btn_toggle_mini.toggled.connect(self._on_toggle_show_mini)
        stage.set_preview_visibility(self.show_net, self.show_mini_3d)
        self._update_display_text(format_timer_ms(self._last_ms, self._decimals(), self._last_penalty))
        self.refresh_hint()

    def _on_toggle_show_net(self, checked):
        self.show_net = bool(checked)
        if self.chk_show_net.isChecked() != self.show_net:
            self.chk_show_net.blockSignals(True)
            self.chk_show_net.setChecked(self.show_net)
            self.chk_show_net.blockSignals(False)
        if self.stage is not None:
            self.stage.set_preview_visibility(self.show_net, self.show_mini_3d)
        self.app.settings["timer_show_net"] = self.show_net
        self.app.save_settings()
        self.app._render_cubes()

    def _on_toggle_show_mini(self, checked):
        self.show_mini_3d = bool(checked)
        if self.chk_show_mini.isChecked() != self.show_mini_3d:
            self.chk_show_mini.blockSignals(True)
            self.chk_show_mini.setChecked(self.show_mini_3d)
            self.chk_show_mini.blockSignals(False)
        if self.stage is not None:
            self.stage.set_preview_visibility(self.show_net, self.show_mini_3d)
        self.app.settings["timer_show_mini_3d"] = self.show_mini_3d
        self.app.save_settings()
        self.app._render_cubes()

    def _decimals(self):
        return 3 if self.chk_ms3.isChecked() else 2

    def _on_opts_changed(self):
        self.app.settings["timer_inspection"] = self.chk_inspection.isChecked()
        self.app.settings["timer_auto_scramble"] = self.chk_auto_scr.isChecked()
        self.app.settings["timer_decimals"] = self._decimals()
        self.app.save_settings()
        self._refresh_history_ui()
        if self.state == "idle":
            self._update_display_text(format_timer_ms(self._last_ms, self._decimals(), self._last_penalty))

    def refresh_hint(self):
        if self.stage is None:
            return
        kb = self.app.settings.get("keybinds", DEFAULT_KEYBINDS)
        trig = kb.get("timer_trigger", "Space") or "Space"
        if self.state == "running":
            self.stage.hint_lbl.setText("Running — press ANY key (or Start / Stop) to stop!")
        elif self.state == "inspecting":
            self.stage.hint_lbl.setText(f"Inspecting — hold [{trig}] until green, release to start (Esc to cancel)")
        elif self.state == "holding":
            self.stage.hint_lbl.setText(f"Keep holding [{trig}]...")
        elif self.state == "ready":
            self.stage.hint_lbl.setText(f"READY! Release [{trig}] to start")
        else:
            self.stage.hint_lbl.setText(f"Hold [{trig}] until green, release to start — press any key to stop")

    def _set_display_color(self, hex_col=None):
        if self.stage is None:
            return
        if hex_col:
            self.stage.time_lbl.setStyleSheet(f"color: {hex_col};")
        else:
            self.stage.time_lbl.setStyleSheet("")

    def _update_display_text(self, txt):
        if self.stage is not None:
            self.stage.time_lbl.setText(txt)

    def _set_scramble_text(self, scr):
        self.current_scramble = scr
        self.scramble_edit.setPlainText(scr)
        if self.stage is not None:
            one_line = "  ".join(ln.strip() for ln in scr.splitlines() if ln.strip())
            self.stage.scramble_banner.setText(one_line or "(No scramble)")
        self.app.preview_scramble_on_cube(scr)

    def ensure_scramble_ready(self):
        if not self.current_scramble.strip():
            self.generate_new_scramble()
        else:
            self._set_scramble_text(self.current_scramble)

    def generate_new_scramble(self):
        if self.state == "running":
            return
        scr = generate_random_scramble(self.app.puzzle)
        self._set_scramble_text(scr)

    def apply_typed_scramble(self):
        if self.state == "running":
            return
        scr = self.scramble_edit.toPlainText().strip()
        if not scr:
            return
        self._set_scramble_text(scr)

    def _load_scramble_file(self):
        if self.state == "running":
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Scramble File (TXT / JSON / csTimer)",
            "",
            "Scramble files (*.txt *.json *.csv *.md);;All files (*.*)",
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
                    if solves:
                        scr = solves[0].get("scramble", "").strip()
                        if scr:
                            self._set_scramble_text(scr)
                            return
                if isinstance(data, dict) and data.get("scramble"):
                    scr = str(data["scramble"]).strip()
                    self._set_scramble_text(scr)
                    return
            with open(path, "r", encoding="utf-8") as f:
                raw = f.read().strip()
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.strip().startswith("#")]
            if lines:
                self._set_scramble_text("\n".join(lines[:4]))
        except Exception as exc:
            QMessageBox.critical(self, "Scramble Load Error", f"Could not load scramble:\n{exc}")

    def _send_scramble_to_playback(self):
        scr = self.scramble_edit.toPlainText().strip() or self.current_scramble
        if not scr:
            return
        self.cancel_active_timer()
        self.app.load_sequence_in_playback_mode(f"Timer Scramble ({self.app.puzzle})", scr)

    # --- Timer State Machine ---

    def is_running(self):
        return self.state == "running"

    def cancel_active_timer(self):
        if self.state != "idle":
            self.state = "idle"
            self._tick_timer.stop()
            self._set_display_color(None)
            self._update_display_text(format_timer_ms(self._last_ms, self._decimals(), self._last_penalty))
            self.refresh_hint()

    def stop_if_running(self):
        if self.state != "running":
            return False
        elapsed_ms = int(round((time.perf_counter() - self._run_start) * 1000.0))
        self.state = "idle"
        self._tick_timer.stop()
        self._set_display_color(None)
        self._suppress_release = True

        penalty = self._inspect_penalty
        self._inspect_penalty = 0
        self._last_ms = elapsed_ms
        self._last_penalty = penalty
        self._update_display_text(format_timer_ms(elapsed_ms, self._decimals(), penalty))

        self._record_solve(elapsed_ms, penalty)
        if self.chk_auto_scr.isChecked():
            self.generate_new_scramble()
        self.refresh_hint()
        return True

    def handle_trigger_press(self, is_autorepeat=False):
        if self.state == "running":
            self.stop_if_running()
            return
        if is_autorepeat:
            return
        if self.state == "idle":
            if self.chk_inspection.isChecked():
                self.state = "inspecting"
                self._inspect_start = time.perf_counter()
                self._inspect_penalty = 0
                self._set_display_color("#F59E0B")
                self._update_display_text("15")
                self._tick_timer.start()
                self.refresh_hint()
                return
            self.state = "holding"
            self._hold_start = time.perf_counter()
            self._inspect_penalty = 0
            self._set_display_color("#EF4444")
            self._tick_timer.start()
            self.refresh_hint()
        elif self.state == "inspecting":
            self.state = "holding"
            self._hold_start = time.perf_counter()
            self._set_display_color("#EF4444")
            self.refresh_hint()

    def handle_trigger_release(self, is_autorepeat=False):
        if is_autorepeat:
            return
        if self._suppress_release:
            self._suppress_release = False
            return
        if self.state == "ready":
            self.state = "running"
            self._run_start = time.perf_counter()
            self._set_display_color(None)
            self._tick_timer.start()
            self.refresh_hint()
        elif self.state == "holding":
            if self.chk_inspection.isChecked() and self._inspect_start > 0:
                self.state = "inspecting"
                self._set_display_color("#F59E0B")
            else:
                self.state = "idle"
                self._tick_timer.stop()
                self._set_display_color(None)
                self._update_display_text(format_timer_ms(self._last_ms, self._decimals(), self._last_penalty))
            self.refresh_hint()

    def _on_manual_toggle(self):
        if self.state == "running":
            self.stop_if_running()
        else:
            self.state = "running"
            self._run_start = time.perf_counter()
            self._inspect_penalty = 0
            self._set_display_color(None)
            self._tick_timer.start()
            self.refresh_hint()

    def _on_tick(self):
        now = time.perf_counter()
        if self.state == "running":
            ms = int(round((now - self._run_start) * 1000.0))
            self._update_display_text(format_timer_ms(ms, self._decimals(), 0))
        elif self.state == "holding":
            if self.chk_inspection.isChecked() and self._inspect_start > 0:
                self._update_inspection_state(now, update_text=False)
            if (now - self._hold_start) >= self.HOLD_READY_SEC:
                self.state = "ready"
                self._set_display_color("#22C55E")
                self._update_display_text("0.000" if self._decimals() == 3 else "0.00")
                self.refresh_hint()
        elif self.state == "inspecting":
            self._update_inspection_state(now, update_text=True)

    def _update_inspection_state(self, now, update_text=True):
        elapsed = now - self._inspect_start
        if elapsed < 15.0:
            rem = max(1, int(15.0 - elapsed + 0.999))
            self._inspect_penalty = 0
            if update_text:
                self._set_display_color("#F97316" if rem <= 3 else "#F59E0B")
                self._update_display_text(str(rem))
        elif elapsed < 17.0:
            self._inspect_penalty = 2000
            if update_text:
                self._set_display_color("#EF4444")
                self._update_display_text("+2")
        else:
            self._inspect_penalty = -1
            if update_text:
                self._set_display_color("#EF4444")
                self._update_display_text("DNF")

    # --- Session History & Penalties ---

    def _record_solve(self, ms, penalty):
        scr = (self.scramble_edit.toPlainText().strip() or self.current_scramble).replace("\n", " ")
        self.solves.append({
            "time_ms": int(ms),
            "penalty": int(penalty),
            "puzzle": self.app.puzzle,
            "scramble": scr,
            "comment": "",
            "unix_ts": int(time.time()),
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        self._persist_solves()
        self._refresh_history_ui()

    def _persist_solves(self):
        self.app.settings["timer_solves"] = list(self.solves)
        self.app.save_settings()

    def set_last_penalty(self, penalty):
        if not self.solves:
            return
        self.solves[-1]["penalty"] = int(penalty)
        self._last_ms = self.solves[-1]["time_ms"]
        self._last_penalty = int(penalty)
        if self.state == "idle":
            self._update_display_text(format_timer_ms(self._last_ms, self._decimals(), self._last_penalty))
        self._persist_solves()
        self._refresh_history_ui()

    def toggle_last_penalty(self, penalty):
        if not self.solves:
            return
        cur = int(self.solves[-1].get("penalty", 0))
        self.set_last_penalty(0 if cur == penalty else penalty)

    def delete_last_solve(self):
        if not self.solves:
            return
        self.solves.pop()
        self._persist_solves()
        self._refresh_history_ui()
        if self.solves:
            self._last_ms = self.solves[-1]["time_ms"]
            self._last_penalty = self.solves[-1]["penalty"]
        else:
            self._last_ms = 0
            self._last_penalty = 0
        if self.state == "idle":
            self._update_display_text(format_timer_ms(self._last_ms, self._decimals(), self._last_penalty))

    def _delete_selected_solve(self):
        item = self.solve_tree.currentItem()
        if item is None:
            return
        idx = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(idx, int) and 0 <= idx < len(self.solves):
            self.solves.pop(idx)
            self._persist_solves()
            self._refresh_history_ui()

    def _on_history_double_click(self, item, _col):
        idx = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(idx, int) and 0 <= idx < len(self.solves):
            scr = self.solves[idx].get("scramble", "")
            if scr:
                self._set_scramble_text(scr)

    def _clear_session(self):
        if not self.solves:
            return
        ans = QMessageBox.question(
            self,
            "Clear Timer Session",
            f"Delete all {len(self.solves)} solves in this timer session?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ans == QMessageBox.StandardButton.Yes:
            self.solves.clear()
            self._last_ms = 0
            self._last_penalty = 0
            self._persist_solves()
            self._refresh_history_ui()
            if self.state == "idle":
                self._update_display_text(format_timer_ms(0, self._decimals(), 0))

    def _export_session(self, fmt):
        if not self.solves:
            QMessageBox.information(self, "Export Session", "No solves recorded yet.")
            return
        ext = "json" if fmt == "json" else "csv"
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"timer_session_{ts}.{ext}"
        path, _ = QFileDialog.getSaveFileName(
            self,
            f"Export Timer Session ({ext.upper()})",
            default_name,
            f"{ext.upper()} files (*.{ext});;All files (*.*)",
        )
        if not path:
            return
        try:
            export_timer_session(path, self.solves, fmt=ext)
            QMessageBox.information(self, "Exported", f"Saved {len(self.solves)} solves to:\n{path}")
        except Exception as exc:
            QMessageBox.critical(self, "Export Error", f"Could not export session:\n{exc}")

    def _refresh_history_ui(self):
        dec = self._decimals()
        st = compute_timer_stats(self.solves)

        def _fmt_stat(val):
            if val is None or val == "N/A":
                return "—"
            if val == "DNF":
                return "DNF"
            return format_timer_ms(val, dec, 0)

        self.stat_labels["count"].setText(f"{st['valid_count']}/{st['count']}")
        self.stat_labels["best"].setText(_fmt_stat(st["best"]))
        self.stat_labels["mean"].setText(_fmt_stat(st["mean"]))
        self.stat_labels["ao5"].setText(_fmt_stat(st["ao5"]))
        self.stat_labels["ao12"].setText(_fmt_stat(st["ao12"]))

        self.solve_tree.clear()
        for rev_i in range(len(self.solves) - 1, -1, -1):
            s = self.solves[rev_i]
            t_str = format_timer_ms(s.get("time_ms", 0), dec, s.get("penalty", 0))
            item = QTreeWidgetItem([
                str(rev_i + 1),
                t_str,
                s.get("puzzle", "3x3x3"),
                str(s.get("scramble", "")).replace("\n", " "),
            ])
            item.setData(0, Qt.ItemDataRole.UserRole, rev_i)
            item.setTextAlignment(0, Qt.AlignmentFlag.AlignCenter)
            item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            item.setTextAlignment(2, Qt.AlignmentFlag.AlignCenter)
            self.solve_tree.addTopLevelItem(item)

    def sync_from_app(self):
        if self.puzzle_combo.currentText() != self.app.puzzle:
            self.puzzle_combo.blockSignals(True)
            self.puzzle_combo.setCurrentText(self.app.puzzle)
            self.puzzle_combo.blockSignals(False)
        if self.chk_letters.isChecked() != self.app.show_letters:
            self.chk_letters.blockSignals(True)
            self.chk_letters.setChecked(self.app.show_letters)
            self.chk_letters.blockSignals(False)
        if self.stage is not None:
            self.stage.set_preview_visibility(self.show_net, self.show_mini_3d)
        self.refresh_hint()

