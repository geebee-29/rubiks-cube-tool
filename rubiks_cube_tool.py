# rubiks_cube_tool_v97.py
# Rubik's Cube Algorithm Translator and Solve Playback Machine 9000 (v9.7 — Single-File PySide6 + OpenGL)
#
# Version 9.7 — Movable & Resizable Columns, Clean Original Position Inset, Method Solver Mode.
# Target environment: PySide6 6.12.1 (also intended to run on other PySide6 6.x releases).
#
# Standalone single-file edition combining all modules and embedded default data
# (629+ built-in translator algorithms, the 3x3x3 Method Solver engine with 12 method presets,
# 15 UI themes, and all 8 Help & Patch Notes pages).
# If an optional data/ folder (data/themes.json, data/algorithms/*.json, data/help/*.txt)
# is placed beside this script (or beside the .exe when packaged), those external files
# automatically take priority and can be edited live (use UI Themes -> Reload Themes to reload
# data/themes.json without restarting).
#
# What's new in 9.7
#   * Movable columns in every mode: drag a column's title strip (⠿) to reorder it, or right-click it for
#     Move Left / Move Right / Reset. Each mode remembers its own column order and widths; Mode -> Lock
#     Column Layout hides the strips. Replaces "Place Workspace Controls on Left Side" (migrated once).
#   * Translation Mode has 3 independently resizable columns. Every divider stops at the narrowest width that
#     still shows the column's text without clipping (recalculated when text size or theme changes).
#   * The Original Position inset never overlaps the main cube and now has a transparent background with its
#     title and a faint outline; the main cube is fitted into the free space at your Cube View angles.
#
# Previously in 9.6c
#   * Method Solver Mode (Mode menu / Ctrl+4): the complete Rubik's Cube Method Solver v1.2 with its own
#     layout — scramble controls, 3D cube, 2D net, stage-aware playback, Method & Solve / Algorithm Sets /
#     Batch Benchmark tabs, 12 built-in 3x3x3 methods, custom pipelines and method-profile JSON import/export.
#   * The Method Solver uses this app's themes, Cube Skins (size guard + clean startup), keybinds,
#     settings file, Cube View projection/angles and "Controls on Left" option.
#   * Isometric checkbox and Reset Cube / Reset View now behave the same in every mode.
#   * New "Method Solver Mode" keybind group, Method menu, Help page, combined credits and patch notes.
#   * One-time import of custom methods, algorithm sets and preferences from Method Solver v1.0–1.2.
#
# Previous highlights (v9.4 / v9.1b)
#   * Safer Cube Skins (256 px / 24 FPS animated defaults, 25 MB warn / 50 MB block, clean standard-colour
#     startup, save prompt on exit), Help-menu topics, dynamic Qt image formats, EXIF orientation, sharp SVG,
#     multi-format snapshots, atomic settings saves and frozen-exe data/ lookup.
#
# Dependencies:
#   Required:  pip install PySide6
#   Recommended (GPU 60 FPS OpenGL viewport): pip install PyOpenGL
#   Optional (fast perspective fallback):     pip install numpy
# Headless solver check: python rubiks_cube_tool_v97.py --self-test

import copy
import csv
import ctypes
import datetime
import functools
import json
import math
import os
import platform
import random
import re
import shutil
import sys
import time
from collections import Counter, deque

try:
    import PySide6
    from PySide6.QtCore import QEvent, QMimeData, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, QUrl, Signal
    from PySide6.QtGui import (
        QAction,
        QActionGroup,
        QBrush,
        QColor,
        QDrag,
        QFont,
        QFontMetrics,
        QImage,
        QImageReader,
        QImageWriter,
        QKeySequence,
        QMovie,
        QPainter,
        QPainterPath,
        QPen,
        QPolygonF,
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
        QListWidget,
        QListWidgetItem,
        QMainWindow,
        QMenu,
        QMessageBox,
        QPlainTextEdit,
        QProgressBar,
        QPushButton,
        QRadioButton,
        QScrollArea,
        QSizePolicy,
        QSlider,
        QSpinBox,
        QSplitter,
        QTabWidget,
        QTextEdit,
        QTreeWidget,
        QTreeWidgetItem,
        QVBoxLayout,
        QWidget,
    )
except ImportError as exc:
    raise SystemExit(
        "PySide6 is required to run Version 9.7.\n"
        "Install with: py -m pip install PySide6 PyOpenGL"
    ) from exc

PYSIDE6_VERSION = getattr(PySide6, "__version__", "Installed")

try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
    HAS_MULTIMEDIA = True
except Exception:
    HAS_MULTIMEDIA = False

try:
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
    HAS_QT_OPENGL = True
except Exception:
    QOpenGLWidget = QWidget
    HAS_QT_OPENGL = False

try:
    import OpenGL as _pyopengl_pkg
    # PyOpenGL performs a glGetError() round-trip after every GL call by default. Turning that off is a
    # large CPU saving for the immediate-mode renderer. Set RUBIKS_GL_DEBUG=1 to re-enable while debugging.
    if not os.environ.get("RUBIKS_GL_DEBUG"):
        _pyopengl_pkg.ERROR_CHECKING = False
        _pyopengl_pkg.ERROR_LOGGING = False
    from OpenGL import GL
    HAS_PYOPENGL = True
    PYOPENGL_VERSION = getattr(_pyopengl_pkg, "__version__", "Installed")
except Exception:
    GL = None
    HAS_PYOPENGL = False
    PYOPENGL_VERSION = "Not Installed"

try:
    import numpy as _np
    NUMPY_VERSION = getattr(_np, "__version__", "Installed")
except ImportError:
    NUMPY_VERSION = "Not Installed"

_ViewportBase = QOpenGLWidget if HAS_QT_OPENGL else QWidget


# ==============================================================================
# EMBEDDED DEFAULT DATA (100% Standalone; External data/ Overrides When Present)
# ==============================================================================

_EMBEDDED_THEMES = json.loads("{\"Classic Light\": {\"bg\": \"#ECEFF4\", \"panel\": \"#F7F9FC\", \"fg\": \"#1B1E28\", \"input_bg\": \"#FFFFFF\", \"input_fg\": \"#11131A\", \"border\": \"#C5CCD6\", \"accent\": \"#2563EB\"}, \"Classic Dark\": {\"bg\": \"#161822\", \"panel\": \"#1F2230\", \"fg\": \"#E6EAF2\", \"input_bg\": \"#272B3B\", \"input_fg\": \"#F5F7FC\", \"border\": \"#3A4058\", \"accent\": \"#60A5FA\"}, \"Obsidian High-Contrast\": {\"bg\": \"#0D0E12\", \"panel\": \"#16181F\", \"fg\": \"#F8FAFC\", \"input_bg\": \"#1E212B\", \"input_fg\": \"#FFFFFF\", \"border\": \"#475569\", \"accent\": \"#38BDF8\"}, \"Warm Paper\": {\"bg\": \"#D9C3A5\", \"panel\": \"#E4D2B9\", \"fg\": \"#2C1D11\", \"input_bg\": \"#EDE0CC\", \"input_fg\": \"#22150B\", \"border\": \"#AD8F69\", \"accent\": \"#8B4E24\"}, \"Beach\": {\"bg\": \"#F3E6AE\", \"panel\": \"#F7EDC1\", \"fg\": \"#10374F\", \"input_bg\": \"#FAF3D4\", \"input_fg\": \"#0B283A\", \"border\": \"#CBB976\", \"accent\": \"#008B9A\"}, \"Sky Daydream\": {\"bg\": \"#A6CEEE\", \"panel\": \"#BCDCF5\", \"fg\": \"#0D2740\", \"input_bg\": \"#D1E8FA\", \"input_fg\": \"#091E33\", \"border\": \"#6EA3CE\", \"accent\": \"#155FA0\"}, \"Mocha\": {\"bg\": \"#241A15\", \"panel\": \"#31241E\", \"fg\": \"#F3E6D8\", \"input_bg\": \"#3E2E26\", \"input_fg\": \"#FFF7EE\", \"border\": \"#6F5243\", \"accent\": \"#D49B6A\"}, \"Evening\": {\"bg\": \"#1D172B\", \"panel\": \"#28203B\", \"fg\": \"#EFE9FA\", \"input_bg\": \"#33294B\", \"input_fg\": \"#FAF7FF\", \"border\": \"#5A4A80\", \"accent\": \"#F49D6E\"}, \"Bubblegum\": {\"bg\": \"#FBCFE8\", \"panel\": \"#FCE7F3\", \"fg\": \"#500724\", \"input_bg\": \"#FFF5FA\", \"input_fg\": \"#3B071C\", \"border\": \"#F472B6\", \"accent\": \"#DB2777\"}, \"Retro Synthwave\": {\"bg\": \"#120924\", \"panel\": \"#1C1033\", \"fg\": \"#F5F3FF\", \"input_bg\": \"#281748\", \"input_fg\": \"#FFFFFF\", \"border\": \"#7C3AED\", \"accent\": \"#F43F5E\"}, \"Hacker Terminal\": {\"bg\": \"#050A05\", \"panel\": \"#0B140C\", \"fg\": \"#86EFAC\", \"input_bg\": \"#101E12\", \"input_fg\": \"#BBF7D0\", \"border\": \"#166534\", \"accent\": \"#22C55E\"}, \"Mint Cream\": {\"bg\": \"#D1FAE5\", \"panel\": \"#ECFDF5\", \"fg\": \"#064E3B\", \"input_bg\": \"#F6FFFA\", \"input_fg\": \"#022C22\", \"border\": \"#6EE7B7\", \"accent\": \"#059669\"}, \"Lavender Haze\": {\"bg\": \"#E9D5FF\", \"panel\": \"#F3E8FF\", \"fg\": \"#3B0764\", \"input_bg\": \"#FAF5FF\", \"input_fg\": \"#2E054E\", \"border\": \"#C084FC\", \"accent\": \"#7C3AED\"}, \"Crimson\": {\"bg\": \"#1B0B0E\", \"panel\": \"#291116\", \"fg\": \"#FFF1F2\", \"input_bg\": \"#38181F\", \"input_fg\": \"#FFFFFF\", \"border\": \"#881337\", \"accent\": \"#E11D48\"}, \"Nordic Frost\": {\"bg\": \"#2E3440\", \"panel\": \"#3B4252\", \"fg\": \"#ECEFF4\", \"input_bg\": \"#434C5E\", \"input_fg\": \"#F8FAFC\", \"border\": \"#4C566A\", \"accent\": \"#88C0D0\"}}")

_EMBEDDED_ALGORITHMS = json.loads("{\"basics.json\": [{\"name\": \"Sexy Move\", \"alg\": \"R U R' U'\"}, {\"name\": \"Sune\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"Sledgehammer\", \"alg\": \"R' F R F'\"}, {\"name\": \"Niklas\", \"alg\": \"U R U' L' U R' U' L\"}], \"cfop_2look_oll.json\": [{\"name\": \"2-Look: Line (OLL 45)\", \"alg\": \"F R U R' U' F'\"}, {\"name\": \"2-Look: Corner / L-Shape (OLL 44)\", \"alg\": \"f R U R' U' f'\"}, {\"name\": \"2-Look: Dot (Line + Corner)\", \"alg\": \"F R U R' U' F'\\nf R U R' U' f'\"}, {\"name\": \"OLL 27 \u2014 Sune\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"OLL 26 \u2014 Anti-Sune\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"OLL 21 \u2014 H (Double Sune)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"OLL 22 \u2014 Pi (Bruno)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"OLL 25 \u2014 L (Bowtie)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"OLL 24 \u2014 T (Chameleon)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"OLL 23 \u2014 U (Headlights)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}], \"cfop_oll.json\": [{\"group\": \"Dot Cases (1\u20134, 17\u201320)\", \"algorithms\": [{\"name\": \"OLL 1 \u2014 Runway\", \"alg\": \"R U2 R2 F R F' U2 R' F R F'\"}, {\"name\": \"OLL 2 \u2014 Zamboni\", \"alg\": \"F R U R' U' F' f R U R' U' f'\"}, {\"name\": \"OLL 3 \u2014 Anti-Mouse\", \"alg\": \"f R U R' U' f' U' F R U R' U' F'\"}, {\"name\": \"OLL 4 \u2014 Mouse\", \"alg\": \"f R U R' U' f' U F R U R' U' F'\"}, {\"name\": \"OLL 17 \u2014 Slash\", \"alg\": \"R U R' U R' F R F' U2 R' F R F'\"}, {\"name\": \"OLL 18 \u2014 Crown\", \"alg\": \"r U R' U R U2 r2 U' R U' R' U2 r\"}, {\"name\": \"OLL 19 \u2014 Bunny\", \"alg\": \"M U R U R' U' M' R' F R F'\"}, {\"name\": \"OLL 20 \u2014 X-Checkers\", \"alg\": \"r U R' U' M2 U R U' R' U' M'\"}]}, {\"group\": \"T, C & W Shapes\", \"algorithms\": [{\"name\": \"OLL 33 \u2014 T Key\", \"alg\": \"R U R' U' R' F R F'\"}, {\"name\": \"OLL 45 \u2014 T Suit Up\", \"alg\": \"F R U R' U' F'\"}, {\"name\": \"OLL 34 \u2014 C City\", \"alg\": \"R U R2 U' R' F R U R U' F'\"}, {\"name\": \"OLL 46 \u2014 C Seesaw\", \"alg\": \"R' U' R' F R F' U R\"}, {\"name\": \"OLL 36 \u2014 W Sea Weed\", \"alg\": \"L' U' L U' L' U L U L F' L' F\"}, {\"name\": \"OLL 38 \u2014 W Mario\", \"alg\": \"R U R' U R U' R' U' R' F R F'\"}]}, {\"group\": \"Squares & Lightning\", \"algorithms\": [{\"name\": \"OLL 5 \u2014 Lefty Square\", \"alg\": \"l' U2 L U L' U l\"}, {\"name\": \"OLL 6 \u2014 Righty Square\", \"alg\": \"r U2 R' U' R U' r'\"}, {\"name\": \"OLL 7 \u2014 Wide Sune\", \"alg\": \"r U R' U R U2 r'\"}, {\"name\": \"OLL 8 \u2014 Left Wide Sune\", \"alg\": \"l' U' L U' L' U2 l\"}, {\"name\": \"OLL 11 \u2014 Downstairs\", \"alg\": \"r U R' U R' F R F' R U2 r'\"}, {\"name\": \"OLL 12 \u2014 Upstairs\", \"alg\": \"M' R' U' R U' R' U2 R U' M\"}, {\"name\": \"OLL 39 \u2014 Fung\", \"alg\": \"L F' L' U' L U F U' L'\"}, {\"name\": \"OLL 40 \u2014 Anti-Fung\", \"alg\": \"R' F R U R' U' F' U R\"}]}, {\"group\": \"Fish & Knight Shapes\", \"algorithms\": [{\"name\": \"OLL 9 \u2014 Kite\", \"alg\": \"R U R' U' R' F R2 U R' U' F'\"}, {\"name\": \"OLL 10 \u2014 Anti-Kite\", \"alg\": \"R U R' U R' F R F' R U2 R'\"}, {\"name\": \"OLL 35 \u2014 Fish Salad\", \"alg\": \"R U2 R2 F R F' R U2 R'\"}, {\"name\": \"OLL 37 \u2014 Mounted Fish\", \"alg\": \"F R' F' R U R U' R'\"}, {\"name\": \"OLL 13 \u2014 Gun\", \"alg\": \"r U' r' U' r U r' F' U F\"}, {\"name\": \"OLL 14 \u2014 Anti-Gun\", \"alg\": \"R' F R U R' F' R F U' F'\"}, {\"name\": \"OLL 15 \u2014 Squeegee\", \"alg\": \"r' U' r R' U' R U r' U r\"}, {\"name\": \"OLL 16 \u2014 Anti-Squeegee\", \"alg\": \"r U r' R U R' U' r U' r'\"}]}, {\"group\": \"P & Awkward Shapes\", \"algorithms\": [{\"name\": \"OLL 31 \u2014 Couch\", \"alg\": \"R' U' F U R U' R' F' R\"}, {\"name\": \"OLL 32 \u2014 Anti-Couch\", \"alg\": \"S R U R' U' R' F R f'\"}, {\"name\": \"OLL 43 \u2014 Anti-P\", \"alg\": \"f' L' U' L U f\"}, {\"name\": \"OLL 44 \u2014 P Shape\", \"alg\": \"f R U R' U' f'\"}, {\"name\": \"OLL 29 \u2014 Awkward 1\", \"alg\": \"M U R U R' U' R' F R F' M'\"}, {\"name\": \"OLL 30 \u2014 Awkward 2\", \"alg\": \"F U R U2 R' U' R U2 R' U' F'\"}, {\"name\": \"OLL 41 \u2014 Awkward 3\", \"alg\": \"R U R' U R U2 R' F R U R' U' F'\"}, {\"name\": \"OLL 42 \u2014 Awkward 4\", \"alg\": \"R' U' R U' R' U2 R F R U R' U' F'\"}]}, {\"group\": \"Line & L Shapes\", \"algorithms\": [{\"name\": \"OLL 51 \u2014 Bottlecap\", \"alg\": \"f R U R' U' R U R' U' f'\"}, {\"name\": \"OLL 52 \u2014 Rice Cooker\", \"alg\": \"R' F' U' F U' R U R' U R\"}, {\"name\": \"OLL 55 \u2014 Highway\", \"alg\": \"R U2 R2 U' R U' R' U2 F R F'\"}, {\"name\": \"OLL 56 \u2014 Streetlights\", \"alg\": \"r' U' r U' R' U R U' R' U R r' U r\"}, {\"name\": \"OLL 47 \u2014 Anti-Breakneck\", \"alg\": \"F' L' U' L U L' U' L U F\"}, {\"name\": \"OLL 48 \u2014 Breakneck\", \"alg\": \"F R U R' U' R U R' U' F'\"}, {\"name\": \"OLL 49 \u2014 Right Squeezy\", \"alg\": \"r U' r2 U r2 U r2 U' r\"}, {\"name\": \"OLL 50 \u2014 Left Squeezy\", \"alg\": \"r' U r2 U' r2 U' r2 U r'\"}, {\"name\": \"OLL 53 \u2014 Frying Pan\", \"alg\": \"r' U' R U' R' U R U' R' U2 r\"}, {\"name\": \"OLL 54 \u2014 Anti-Frying Pan\", \"alg\": \"r U R' U R U' R' U R U2 r'\"}]}, {\"group\": \"All Corners Oriented\", \"algorithms\": [{\"name\": \"OLL 28 \u2014 Stealth\", \"alg\": \"r U R' U' M U R U' R'\"}, {\"name\": \"OLL 57 \u2014 Mummy (H-EO)\", \"alg\": \"R U R' U' M' U R U' r'\"}]}], \"cfop_pll.json\": {\"AI Searched (Standard)\": [{\"name\": \"T Perm\", \"alg\": \"R U R' U'\\nR' F R2 U'\\nR' U' R U R' F'\"}, {\"name\": \"Y Perm\", \"alg\": \"F R U' R' U'\\nR U R' F'\\nR U R' U'\\nR' F R F'\"}, {\"name\": \"Ua Perm\", \"alg\": \"R U' R U R U R U' R' U' R2\"}, {\"name\": \"Ub Perm\", \"alg\": \"R2 U R U R' U' R' U' R' U R'\"}, {\"name\": \"H Perm\", \"alg\": \"M2 U M2 U2 M2 U M2\"}, {\"name\": \"Z Perm\", \"alg\": \"M' U M2 U M2 U M' U2 M2\"}, {\"name\": \"Aa Perm\", \"alg\": \"x R' U R' D2 R U' R' D2 R2 x'\"}, {\"name\": \"Ab Perm\", \"alg\": \"x R2 D2 R U R' D2 R U' R x'\"}, {\"name\": \"F Perm\", \"alg\": \"R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R\"}, {\"name\": \"Ja Perm\", \"alg\": \"x R2 F R F' R U2 r' U r U2 x'\"}, {\"name\": \"Jb Perm\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"Ra Perm\", \"alg\": \"R U' R' U' R U R D R' U' R D' R' U2 R'\"}, {\"name\": \"Rb Perm\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"Ga Perm\", \"alg\": \"R2 U R' U R' U' R U' R2 U' D R' U R D'\"}, {\"name\": \"Gb Perm\", \"alg\": \"R' U' R U D' R2 U R' U R U' R U' R2 D\"}, {\"name\": \"Gc Perm\", \"alg\": \"R2 U' R U' R U R' U R2 U D' R U' R' D\"}, {\"name\": \"Gd Perm\", \"alg\": \"R U R' U' D R2 U' R U' R' U R' U R2 D'\"}, {\"name\": \"E Perm\", \"alg\": \"x' R U' R' D R U R' D' R U R' D R U' R' D' x\"}, {\"name\": \"Na Perm\", \"alg\": \"R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'\"}, {\"name\": \"Nb Perm\", \"alg\": \"R' U R U' R' F' U' F R U R' F R' F' R U' R\"}, {\"name\": \"V Perm\", \"alg\": \"R' U R' U' R D' R' D R' U D' R2 U' R2 D R2\"}], \"J Perm\": [{\"name\": \"T Perm\", \"alg\": \"R U R' U'\\nR' F R2 U'\\nR' U' R U R' F'\"}, {\"name\": \"Y Perm\", \"alg\": \"F R U' R' U'\\nR U R' F'\\nR U R' U'\\nR' F R F'\"}, {\"name\": \"Ua Perm\", \"alg\": \"R U' R U R U R U' R' U' R2\"}, {\"name\": \"Ub Perm\", \"alg\": \"R2 U R U R' U' R' U' R' U R'\"}, {\"name\": \"H Perm\", \"alg\": \"M2 U' M2 U2 M2 U' M2\"}, {\"name\": \"Z Perm\", \"alg\": \"M' U' M2 U' M2 U' M' U2 M2\"}, {\"name\": \"Aa Perm\", \"alg\": \"l' U R' D2 R U' R' D2 R2\"}, {\"name\": \"Ab Perm\", \"alg\": \"x R2 D2 R U R' D2 R U' R x'\"}, {\"name\": \"F Perm\", \"alg\": \"R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R\"}, {\"name\": \"Ja Perm\", \"alg\": \"x R2 F R F' R U2 r' U r U2 x'\"}, {\"name\": \"Jb Perm\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"Ra Perm\", \"alg\": \"R U' R2 D' R U R' D R U' R U' R' U R U R'\"}, {\"name\": \"Rb Perm\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"Ga Perm\", \"alg\": \"R2 U R' U R' U' R U' R2 U' D R' U R D'\"}, {\"name\": \"Gb Perm\", \"alg\": \"R' U' R U D' R2 U R' U R U' R U' R2 D\"}, {\"name\": \"Gc Perm\", \"alg\": \"R2 U' R U' R U R' U R2 U D' R U' R' D\"}, {\"name\": \"Gd Perm\", \"alg\": \"R U R' U' D R2 U' R U' R' U R' U R2 D'\"}, {\"name\": \"E Perm\", \"alg\": \"x' R U' R' D R U R' D' R U R' D R U' R' D' x\"}, {\"name\": \"Na Perm\", \"alg\": \"R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'\"}, {\"name\": \"Nb Perm\", \"alg\": \"R' U R U' R' F' U' F R U R' F R' F' R U' R\"}, {\"name\": \"V Perm\", \"alg\": \"R' U R' U' R D' R' D R' U D' R2 U' R2 D R2\"}], \"CubeHead\": [{\"name\": \"T Perm\", \"alg\": \"R U R' U'\\nR' F R2 U'\\nR' U' R U R' F'\"}, {\"name\": \"Y Perm\", \"alg\": \"F R U' R' U'\\nR U R' F'\\nR U R' U'\\nR' F R F'\"}, {\"name\": \"Ua Perm\", \"alg\": \"R U R' U R' U' R2 U' R' U R' U R\"}, {\"name\": \"Ub Perm\", \"alg\": \"R' U R' U' R' U' R' U R U R2\"}, {\"name\": \"H Perm\", \"alg\": \"M2 U' M2 U2 M2 U' M2\"}, {\"name\": \"Z Perm\", \"alg\": \"M' U' M2 U' M2 U' M' U2 M2\"}, {\"name\": \"Aa Perm\", \"alg\": \"x R' U R' D2 R U' R' D2 R2 x'\"}, {\"name\": \"Ab Perm\", \"alg\": \"x R2 D2 R U R' D2 R U' R x'\"}, {\"name\": \"F Perm\", \"alg\": \"R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R\"}, {\"name\": \"Ja Perm\", \"alg\": \"x R2 F R F' R U2 r' U r U2 x'\"}, {\"name\": \"Jb Perm\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"Ra Perm\", \"alg\": \"R U' R' U' R U R D R' U' R D' R' U2 R'\"}, {\"name\": \"Rb Perm\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"Ga Perm\", \"alg\": \"R2 U R' U R' U' R U' R2 D U' R' U R D'\"}, {\"name\": \"Gb Perm\", \"alg\": \"R' U' R U D' R2 U R' U R U' R U' R2 D\"}, {\"name\": \"Gc Perm\", \"alg\": \"R2 F2 R U2 R U2 R' F R U R' U' R' F R2\"}, {\"name\": \"Gd Perm\", \"alg\": \"D' R U R' U' D R2 U' R U' R' U R' U R2\"}, {\"name\": \"E Perm\", \"alg\": \"x' R U' R' D R U R' D' R U R' D R U' R' D' x\"}, {\"name\": \"Na Perm\", \"alg\": \"R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'\"}, {\"name\": \"Nb Perm\", \"alg\": \"R' U R U' R' F' U' F R U R' U' R U' f R f'\"}, {\"name\": \"V Perm\", \"alg\": \"R' U R' U' R D' R' D R' U D' R2 U' R2 D R2\"}], \"CubeSkills (Feliks Zemdegs)\": [{\"name\": \"T Perm\", \"alg\": \"R U R' U'\\nR' F R2 U'\\nR' U' R U R' F'\"}, {\"name\": \"Y Perm\", \"alg\": \"F R U' R' U'\\nR U R' F'\\nR U R' U'\\nR' F R F'\"}, {\"name\": \"Ua Perm\", \"alg\": \"R U' R U R U R U' R' U' R2\"}, {\"name\": \"Ub Perm\", \"alg\": \"R2 U R U R' U' R' U' R' U R'\"}, {\"name\": \"H Perm\", \"alg\": \"M2 U M2 U2 M2 U M2\"}, {\"name\": \"Z Perm\", \"alg\": \"M' U M2 U M2 U M' U2 M2\"}, {\"name\": \"Aa Perm\", \"alg\": \"x R' U R' D2 R U' R' D2 R2 x'\"}, {\"name\": \"Ab Perm\", \"alg\": \"x R2 D2 R U R' D2 R U' R x'\"}, {\"name\": \"F Perm\", \"alg\": \"R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R\"}, {\"name\": \"Ja Perm\", \"alg\": \"R' U L' U2 R U' R' U2 R L\"}, {\"name\": \"Jb Perm\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"Ra Perm\", \"alg\": \"R U' R' U' R U R D R' U' R D' R' U2 R'\"}, {\"name\": \"Rb Perm\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"Ga Perm\", \"alg\": \"R2 u R' U R' U' R u' R2 y' R' U R\"}, {\"name\": \"Gb Perm\", \"alg\": \"F' U' F R2 u R' U R U' R u' R2\"}, {\"name\": \"Gc Perm\", \"alg\": \"R2 U' R U' R U R' U R2 D' U R U' R' D\"}, {\"name\": \"Gd Perm\", \"alg\": \"R U R' y' R2 u' R U' R' U R' u R2\"}, {\"name\": \"E Perm\", \"alg\": \"x' R U' R' D R U R' D' R U R' D R U' R' D' x\"}, {\"name\": \"Na Perm\", \"alg\": \"R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'\"}, {\"name\": \"Nb Perm\", \"alg\": \"R' U L' U2 R U' L R' U L' U2 R U' L\"}, {\"name\": \"V Perm\", \"alg\": \"R' U R' U' y R' F' R2 U' R' U R' F R F\"}], \"Yiheng Wang (Modern Pro)\": [{\"name\": \"T Perm\", \"alg\": \"R U R' U'\\nR' F R2 U'\\nR' U' R U R' F'\"}, {\"name\": \"Y Perm\", \"alg\": \"F R U' R' U'\\nR U R' F'\\nR U R' U'\\nR' F R F'\"}, {\"name\": \"Ua Perm\", \"alg\": \"R U R' U R' U' R2 U' R' U R' U R\"}, {\"name\": \"Ub Perm\", \"alg\": \"R' U R' U' R' U' R' U R U R2\"}, {\"name\": \"H Perm\", \"alg\": \"M2 U2 M2 U M2 U2 M2\"}, {\"name\": \"Z Perm\", \"alg\": \"M' U M2 U M2 U M' U2 M2\"}, {\"name\": \"Aa Perm\", \"alg\": \"x R' U R' D2 R U' R' D2 R2 x'\"}, {\"name\": \"Ab Perm\", \"alg\": \"x R2 D2 R U R' D2 R U' R x'\"}, {\"name\": \"F Perm\", \"alg\": \"R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R\"}, {\"name\": \"Ja Perm\", \"alg\": \"L' U' L F L' U' L U L F' L2 U L\"}, {\"name\": \"Jb Perm\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"Ra Perm\", \"alg\": \"R U' R' U' R U R D R' U' R D' R' U2 R'\"}, {\"name\": \"Rb Perm\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"Ga Perm\", \"alg\": \"R2 U R' U R' U' R U' R2 U' D R' U R D'\"}, {\"name\": \"Gb Perm\", \"alg\": \"F' U' F R2 u R' U R U' R u' R2\"}, {\"name\": \"Gc Perm\", \"alg\": \"R2 F2 R U2 R U2 R' F R U R' U' R' F R2\"}, {\"name\": \"Gd Perm\", \"alg\": \"D' R U R' U' D R2 U' R U' R' U R' U R2\"}, {\"name\": \"E Perm\", \"alg\": \"x' R U' R' D R U R' D' R U R' D R U' R' D' x\"}, {\"name\": \"Na Perm\", \"alg\": \"R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'\"}, {\"name\": \"Nb Perm\", \"alg\": \"R' U R U' R' F' U' F R U R' U' R U' f R f'\"}, {\"name\": \"V Perm\", \"alg\": \"R' U R' U' R D' R' D R' U D' R2 U' R2 D R2\"}]}, \"roux.json\": {\"twolook_cmll\": [{\"name\": \"1. Sune (OCLL)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"2. Anti-Sune (OCLL)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"3. H / Double Sune (OCLL)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"4. Pi / Bruno (OCLL)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"5. U / Headlights (OCLL)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"6. T / Chameleon (OCLL)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"7. L / Bowtie (OCLL)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"8. Adjacent Corner Swap (Jb)\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"9. Diagonal Corner Swap (Y)\", \"alg\": \"F R U' R' U' R U R' F' R U R' U' R' F R F'\"}], \"lse_essentials\": [{\"name\": \"EO: Arrow (3U + 1D)\", \"alg\": \"M' U M'\"}, {\"name\": \"EO: Good Arrow (DF + 3U)\", \"alg\": \"M' U' M\"}, {\"name\": \"EO: 2-Flip Opposite\", \"alg\": \"M' U M' U2 M' U M'\"}, {\"name\": \"EO: 2-Flip Adjacent\", \"alg\": \"M' U M U' M' U M'\"}, {\"name\": \"EO: 4-Flip (All U Bad)\", \"alg\": \"M' U2 M' U2 M' U M'\"}, {\"name\": \"EO: 6-Flip (All LSE Bad)\", \"alg\": \"R U' r' U' M' U r U r'\"}, {\"name\": \"4b: UL/UR Insert (Top Pair)\", \"alg\": \"U2 M2 U2\"}, {\"name\": \"4c: 3-Cycle (Front / Back)\", \"alg\": \"M' U2 M U2\"}, {\"name\": \"4c: Opposite Bars (M2 U2 M2)\", \"alg\": \"U2 M2 U2 M2\"}, {\"name\": \"4c: Dots / 4-Edge Swap\", \"alg\": \"E2 M E2 M'\"}], \"cmll_sets\": {\"Kian Mansour\": [{\"group\": \"O (2)\", \"algorithms\": [{\"name\": \"O1 (Adjacent Swap)\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"O2 (Diagonal Swap)\", \"alg\": \"F R U' R' U' R U R' F' R U R' U' R' F R F'\"}]}, {\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R U R' U R U L' U R' U' L\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"R U2 R2 F R F' U2 R' F R F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"r U' r2 U r2 U r2 U' r\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' F R U F U' R U R' U' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U2 R' F R2 U R' U' F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"F R' F' R U2 R U' R' U R U2 R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R' F' U' F U' R U R' U R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R' U' F' U F R\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R U R' U R U2 R2 U' R U' R' U2 R\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"F R2 D R' U R D' R2 U' F'\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"l' U' L U l F' L' F\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"r' U r U2 R2 F R F' R\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R U2 R' U' R U' R2 U2 R U R' U R\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"F R' F' R U2 R U2 R'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R2 D' R U' R' D R U' R U R' U R\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"r U' r' U' r U r' F' U F\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R' U' R U' R' U2 R\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 R' F R F'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R2 D R' U R D' R' U R' U' R U' R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U2 R' F R' F' R U' R U' R'\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F R U' R' U' R U2 R' U' F'\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U R' U R U' R' U R U' R' U R U2 R'\"}]}], \"Sean Patrick Villanueva\": [{\"group\": \"O (2)\", \"algorithms\": [{\"name\": \"O1 (Adjacent Swap)\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"O2 (Diagonal Swap)\", \"alg\": \"R' U R' U' R D' R' D R' U D' R2 U' R2 D R2\"}]}, {\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R' U' R U' R' U R U' R' U2 R\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R' F' R U2 R U2 R' F U' R U' R'\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"F U R U' R' U R U2 R' U' R U R' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U' R U R' U2 R' F R F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' U2 R U R' U' R U2 R f' U' f\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U R' U R U' B U' B' R'\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"R U' L' U R' U L U L' U L\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R' U2 R F U' R' U' R U F'\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"F R2 D R' U R D' R2 U' F'\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"R U R' U' R' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R' U' R' D' R U R' D R2\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"F R' F R2 U' R' U' R U R' F2\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R U' R2 D' r U2 r' D R2 U R'\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"L' U2 L U L' U L\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"L' U2 L U2 L F' L' F\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"f R' F' R U2 R U2 R' U2 S'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"F R' U2 R F' R' F U2 F' R\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R' U R U2 R' U R U2 R D R' U' R D' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 r' F R F' M'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R' U' R U' R' U R' D' R U R' D R2\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' R U R U' R'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R' F' R U R' U' R' F R2 U' R' U2 R\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"R' U' R U R' F' R U R' U' R' F R2\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U2 R' U' R U R' U' R U R' U' R U' R'\"}]}], \"Alexander Lau (Alex Lau)\": [{\"group\": \"O (2)\", \"algorithms\": [{\"name\": \"O1 (Adjacent Swap)\", \"alg\": \"R U R' U' R' F R2 U' R' U' R U R' F'\"}, {\"name\": \"O2 (Diagonal Swap)\", \"alg\": \"F R' F R2 U' R' U' R U R' F' R U R' U' F'\"}]}, {\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"R' F2 R2 U2 R' F2 R U2 R2 F2 R\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"L' U' L U' L' U' R U' L U R'\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"R U2 R2 F R F' U2 R' F R F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R' F R2 B' R2 F' R2 B R'\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' U' F' R U R' U' R' F R2 U2 R' U2 R\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U' R U R' U2 r' F R F' M'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' F2 R U2 R U2 R' F2 U' R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R' F' U' F U' R U S' R' U R S\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"R U R' U F' R U2 R' U2 R' F R\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R U' R' U' R U R D R' U R D' R2\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"R U R D R' U' R D' R2\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"F U R U2 R' U R U R' F'\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"L U' L' U2 L R U' L' U R'\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R' U2 R U R' U R2 U2 R' U' R U' R'\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"R U R' U' R U' R' F' U' F R U R'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R' U2 R U2 R B' R' B\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"F R' F' R U2 R U2 R'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R U R' U' R' F R F' R U R' U R U2 R'\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"L' U' L U' L' U2 L\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R' U' R U' R2 D' R U2 R' D R2\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"F' L U2 L' F L F' U2 F L'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R' U' R U' R' U2 R F' L' U' L U F\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' R U R U' R'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"R' F R B' R' F' R B\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R U R' U' R' F R2 U' R' U R U R' F'\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R' U2 R U R' U' R U R' U' R U R' U R\"}]}], \"CriticalCubing\": [{\"group\": \"O (2)\", \"algorithms\": [{\"name\": \"O1 (Adjacent Swap)\", \"alg\": \"L' U' L F L' U' L U L F' L2 U L\"}, {\"name\": \"O2 (Diagonal Swap)\", \"alg\": \"F R U' R' U' R U R' F' R U R' U' R' F R F'\"}]}, {\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R U R' U R U L' U R' U' L\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"F U R U' R' U R U' R' F'\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' F R U F U' R U R' U' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U R' U' R' F R2 U R' U' R U R' U' F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"F U R U' R' U R U' R2 F' R U R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U D' R U R' D R2 U' R' U' R2 U2 R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R2 D' R U R' D R U R U' R' U' R\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R U R' U' R U' R' U2 R U' R' U2 R U R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R' F R U' R' U' R U R' F' R U R' U' R' F R F' R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R' F' r U R U' r' F\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' F R U R' U' R' F' R2 U' R' U2 R\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"L' U' L U' L' U2 L R U R' U R U2 R'\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"F R' F' R U2 R U2 R'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"r U R' U' r' F R F' R U R' U R U2 R'\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"r U' r' U' r U r' F' U F\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R2 D R' U R D' R' U R' U' R U' R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U2 R' F R' F' R U' R U' R'\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"R' U L U' R U L'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"F R U R' U' F' R U R' U R U2 R'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U2 R' U' R U' R' U2 R U R' U R U2 R'\"}]}], \"Gilles Roux (Classic)\": [{\"group\": \"O (2)\", \"algorithms\": [{\"name\": \"O1 (Adjacent Swap)\", \"alg\": \"R U R' U' R' F R2 U' R' U' R U R' F'\"}, {\"name\": \"O2 (Diagonal Swap)\", \"alg\": \"F R U' R' U' R U R' F' R U R' U' R' F R F'\"}]}, {\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R U R' U R U L' U R' U' L\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"R U2 R2 F R F' U2 R' F R F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R' U2 R2 U R2 U R2 U2 R'\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' U' F' R U R' U' R' F R2 U2 R' U2 R\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U' R U R' U2 R' F R F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' F2 R U2 R U2 R' F2 U' R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R' U' R U' R' U F' U F R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"L' U' L U' L' U2 L U2 R U' L' U R' U' L\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R U R' U R U2 R' U2 L' U R U' L U R'\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"F R U R' U' F'\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"F R2 D R' U R D' R2 U' F'\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"R U R' U' R' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R2 F2 R U2 R U2 R' F2 R U' R' U R\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R U R' U R U2 R' L' U' L U' L' U2 L\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"L' U2 L U2 L F' L' F\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"R2 D' R U2 R' D R U2 R U R U R' U R U2 R'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R U R' U R U' R D R' U' R D' R2\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"L U' R' U L' U' R\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 R' F R2 U' R' U' R U R' F'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R U' L' U R' U' L U R U R' U R U2 R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U2 R' F R' F' R U' R U' R'\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' R U R U' R'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"L' U R U' L U R' U R U R' U R U2 R'\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R' U' R U' R' U R U' R' U R U' R' U2 R\"}]}]}}, \"zz.json\": {\"ocll\": [{\"name\": \"OCLL: Sune\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"OCLL: Anti-Sune\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"OCLL: H (Double Sune)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"OCLL: Pi (Bruno)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"OCLL: U (Headlights)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"OCLL: T (Chameleon)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"OCLL: L (Bowtie)\", \"alg\": \"F' r U R' U' r' F R\"}], \"epll\": [{\"name\": \"EPLL: Ua Perm (2-Gen RU)\", \"alg\": \"R U' R U R U R U' R' U' R2\"}, {\"name\": \"EPLL: Ub Perm (2-Gen RU)\", \"alg\": \"R2 U R U R' U' R' U' R' U R'\"}, {\"name\": \"EPLL: H Perm (MU)\", \"alg\": \"M2 U M2 U2 M2 U M2\"}, {\"name\": \"EPLL: Z Perm (MU)\", \"alg\": \"M2 U M2 U M' U2 M2 U2 M' U2\"}], \"coll_sets\": {\"Phil Yu (asmallkitten)\": [{\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R U R' U R U L' U R' U' L\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' U' F' R U R' U' R' F R2 U2 R' U2 R\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U R' U' R' F R2 U R' U' R U R' U' F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"F U R U' R' U R U' R2 F' R U R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U D' R U R' D R2 U' R' U' R2 U2 R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"R U R' U F' R U2 R' U2 R' F R\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R2 D' R U R' D R U R U' R' U' R\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R U R' U R U2 R2 U' R U' R' U2 R\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"R U R D R' U' R D' R2\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R' U' R' D' R U R' D R2\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"L U' L' U2 L R U' L' U R'\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R' U2 R U R' U R2 U2 R' U' R U' R'\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F R U' R' U' R U2 R' U' F'\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U R' U R U' R' U R U' R' U R U2 R'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"f R' F' R U2 R U2 R' U2 S'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R2 D' R U' R' D R U' R U R' U R\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R' U' R U' R' U2 R\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R2 D R' U R D' R' U R' U' R U' R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}], \"Zbigniew Zborowski (Classic)\": [{\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R' U' R U' R' U R U' R' U2 R\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"R' F2 R2 U2 R' F2 R U2 R2 F2 R\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"L' U' L U' L' U' R U' L U R'\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R' U2 R2 U R2 U R2 U2 R'\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"F U R U' R' U R U2 R' U' R U R' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U R' U' R' F R2 U R' U' R U R' U' F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' F2 R U2 R U2 R' F2 U' R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U D' R U R' D R2 U' R' U' R2 U2 R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"R U' L' U R' U L U L' U L\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"L' U' L U' L' U2 L U2 R U' L' U R' U' L\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R U R' U R U2 R' U2 L' U R U' L U R'\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R' U2 R F U' R' U' R U F'\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R U R' U' R U' R' U2 R U' R' U2 R U R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R2 F2 R U2 R U2 R' F2 R U' R' U R\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"L' U' L U' L' U2 L R U R' U R U2 R'\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R U' R2 D' r U2 r' D R2 U R'\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"R' F R B' R' F' R B\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"L' U R U' L U R' U R U R' U R U2 R'\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R' U' R U' R' U R U' R' U R U' R' U2 R\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"L' U2 L U L' U L\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"R2 D' R U2 R' D R U2 R U R U R' U R U2 R'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R U R' U R U' R D R' U' R D' R2\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"L U' R' U L' U' R\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"L' U' L U' L' U2 L\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 R' F R2 U' R' U' R U R' F'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R U' L' U R' U' L U R U R' U R U2 R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"R' U L U' R U L'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}], \"Conrad Rider\": [{\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R' F' R U2 R U2 R' F U' R U' R'\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R2 U' R U' R' U2 R\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"F U R U' R' U R U2 R' U' R U R' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U' R U R' U2 r' F R F' M'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' F2 R U2 R U2 R' F2 U' R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R' F' U' F U' R U S' R' U R S\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R U' R' U' R U R D R' U R D' R2\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R' F R U' R' U' R U R' F' R U R' U' R' F R F' R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"F U R U2 R' U R U R' F'\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' F R U R' U' R' F' R2 U' R' U2 R\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R U R' U R U2 R' L' U' L U' L' U2 L\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R' F' R U R' U' R' F R2 U' R' U2 R\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"R' U' R U R' F' R U R' U' R' F R2\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R' U2 R U R' U' R U R' U' R U R' U R\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"f R' F' R U2 R U2 R' U2 S'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"F R' U2 R F' R' F U2 F' R\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R' U R U2 R' U R U2 R D R' U' R D' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 r' F R F' M'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"F' L U2 L' F L F' U2 F L'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}], \"Tao Yu\": [{\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R' F' R U2 R U2 R' F U' R U' R'\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"F U R U' R' U R U2 R' U' R U R' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U' R U R' U2 r' F R F' M'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' F2 R U2 R U2 R' F2 U' R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U D' R U R' D R2 U' R' U' R2 U2 R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R' U R U R' U' R' D' R U' R' D R2\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R' F' r U R U' r' F\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R U2 R' U' R U' R2 U2 R U R' U R\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R U' R2 D' r U2 r' D R2 U R'\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F R U' R' U' R U2 R' U' F'\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U2 R' U' R U' R' U2 R U R' U R U2 R'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"f R' F' R U2 R U2 R' U2 S'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"r U R' U' r' F R F' R U R' U R U2 R'\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R' U R U2 R' U R U2 R D R' U' R D' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 r' F R F' M'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R' U' R U' R' U R' D' R U R' D R2\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}], \"J Perm / CubeSkills (Feliks Zemdegs)\": [{\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R U R' U R U L' U R' U' L\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' U' F' R U R' U' R' F R2 U2 R' U2 R\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U R' U' R' F R2 U R' U' R U R' U' F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"F U R U' R' U R U' R2 F' R U R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U D' R U R' D R2 U' R' U' R2 U2 R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R' U2 R F U' R' U' R U F'\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R U R' U R U2 R2 U' R U' R' U2 R\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R' F' r U R U' r' F\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R U R' U R U2 R' U' R U2 R' U' R U' R'\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U R' U R U' R' U R U' R' U R U2 R'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"f R' F' R U2 R U2 R' U2 S'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R2 D' R U' R' D R U' R U R' U R\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R2 D R' U R D' R' U R' U' R U' R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}]}, \"zbll_starter\": [{\"group\": \"H-ZBLL (5)\", \"algorithms\": [{\"name\": \"H-ZBLL 1 (2-Gen Double Sune)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"H-ZBLL 2 (2-Gen Anti-Double Sune)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"H-ZBLL 3 (2-Gen Back Double Sune)\", \"alg\": \"R' U' R U' R' U R U' R' U2 R\"}, {\"name\": \"H-ZBLL 4 (Triple Sexy F-Trigger)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H-ZBLL 5 (RUL Sune-Niklas)\", \"alg\": \"R U R' U R U L' U R' U' L\"}]}, {\"group\": \"T-ZBLL (5)\", \"algorithms\": [{\"name\": \"T-ZBLL 1 (2-Gen Sune-AntiSune)\", \"alg\": \"R U2 R' U' R U' R2 U2 R U R' U R\"}, {\"name\": \"T-ZBLL 2 (2-Gen Back Sune-AntiSune)\", \"alg\": \"R' U2 R U R' U R2 U2 R' U' R U' R'\"}, {\"name\": \"T-ZBLL 3 (Fat Sledge / Chameleon)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T-ZBLL 4 (RUD Wide-r Commutator)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T-ZBLL 5 (RUL Niklas T)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}]}, {\"group\": \"U-ZBLL (5)\", \"algorithms\": [{\"name\": \"U-ZBLL 1 (2-Gen Back-Sune Combo)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U-ZBLL 2 (2-Gen Front-Sune Combo)\", \"alg\": \"R U R' U R U2 R2 U' R U' R' U2 R\"}, {\"name\": \"U-ZBLL 3 (RUD Headlights Front)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U-ZBLL 4 (RUD Headlights Back)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U-ZBLL 5 (RUF Antisune-F)\", \"alg\": \"R' U2 R F U' R' U' R U F'\"}]}, {\"group\": \"L-ZBLL (5)\", \"algorithms\": [{\"name\": \"L-ZBLL 1 (2-Gen Triple Sune)\", \"alg\": \"R U R' U R U' R' U R U' R' U R U2 R'\"}, {\"name\": \"L-ZBLL 2 (2-Gen Double-U L-Combo)\", \"alg\": \"R U2 R' U' R U' R' U2 R U R' U R U2 R'\"}, {\"name\": \"L-ZBLL 3 (Inverse Fat Sledge)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L-ZBLL 4 (RUD Bowtie Front)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L-ZBLL 5 (RUD Bowtie Back)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}]}]}}")

_EMBEDDED_HELP = {
    "controls": (
        "3D MAIN CUBE DRAG CONTROLS (1 Axis at a Time, Smooth Snap on Release)\n"
        "--------------------------------------------------------------------\n"
        "Drag directly on the Main 3D Cube (or the Method Solver cube) with the LEFT mouse button:\n"
        "  • Drag LEFT / RIGHT anywhere   ->  Spin horizontally around the vertical Y axis\n"
        "  • Drag UP / DOWN on LEFT half  ->  Tilt forward / backward around the X axis\n"
        "  • Drag UP / DOWN on RIGHT half ->  Roll clockwise / counter-clockwise around Z\n\n"
        "When you release the mouse button, the cube smoothly snaps to the nearest exact\n"
        "90° face-aligned orientation.\n\n"
        "VIEW CONTROLS THAT WORK THE SAME IN EVERY MODE\n"
        "----------------------------------------------\n"
        "  • Isometric checkbox: switches between True Perspective and Isometric projection. It is one shared\n"
        "    setting with Cube View... (Puzzle & View card), so every mode updates together.\n"
        "  • Original Position inset (Translation & Playback): the main cube is always placed beside or below\n"
        "    the inset so they never overlap; the inset shares the main background and keeps its title.\n"
        "  • Reset View: turns the cube back to its home orientation (Original Position in Translation,\n"
        "    Playback and Timer Modes; Green front / White top in Method Solver Mode).\n"
        "  • Reset Cube (|< Reset, Puzzle -> Reset Cube to Solved, or Method -> Reset Cube): returns the cube to\n"
        "    solved and keeps the current view. Neither reset changes your saved Cube View angles — only\n"
        "    'Reset to Default' inside Cube View... does that.\n"
        "  • FRONT / TOP Labels, Center Letters and playback speed (TPS) are shared by all modes.\n\n"
        "FOUR DEDICATED WORKING MODES (Mode menu or Ctrl+1 / Ctrl+2 / Ctrl+3 / Ctrl+4)\n"
        "-----------------------------------------------------------------------------\n"
        "  1. Translation Mode (Ctrl+1)\n"
        "     Full 3-column workspace with the 3D Main Cube, optional Original Position\n"
        "     inset cube, live Face Mapping, Original Algorithm editor (with built-in\n"
        "     Generate Random Scramble), and all 5 Translated Algorithm outputs.\n"
        "     Use Cube View..., Reset View, FRONT / TOP Labels, Center Letters, Isometric and\n"
        "     Show Original Position Cube directly inside the Puzzle & View card.\n\n"
        "  2. Playback Mode (Ctrl+2)\n"
        "     Hides the Translated Algorithms column so the 3D Cube and Playback Studio\n"
        "     have maximum room. Includes a clickable Move Timeline, Timeline Scrubber\n"
        "     slider, stepped TPS slider + 1-click TPS presets (0.5–16 TPS), Real Pace\n"
        "     elapsed solve clock, multi-solve csTimer dropdown, Setup Case, and Loop.\n\n"
        "  3. Timer / Stopwatch Mode (Ctrl+3)\n"
        "     Dedicated WCA-style speedcubing stage:\n"
        "     • Extra-large auto-scaling Timer Digits fill the main left viewport with\n"
        "       a large Current Scramble banner above and OK / +2 / DNF / Delete Last\n"
        "       controls right underneath.\n"
        "     • Side-by-side 2D Flattened 6-Face Net (+ with Back on the right) and\n"
        "       Mini 3D Scrambled Cube docked along the bottom—both reflect any custom\n"
        "       Cube Skin applied and can be individually shown or hidden.\n"
        "     • Hold Spacebar (~0.30s) until digits turn green, release to start, and\n"
        "       press any key to stop. Supports optional 15s WCA Inspection (+2 / DNF),\n"
        "       custom or file-loaded scrambles, live Best / Mean / Ao5 / Ao12 stats,\n"
        "       and csTimer JSON / CSV session export.\n\n"
        "  4. Method Solver Mode (Ctrl+4)\n"
        "     The Rubik's Cube Method Solver v1.2 layout: 3x3x3 scramble controls, 3D cube, optional\n"
        "     2D net and a stage-aware playback timeline, plus Method & Solve, Algorithm Sets and\n"
        "     Batch Benchmark & Export tabs. Solve any scramble with 12 built-in methods (Beginner,\n"
        "     Don Taylor 1980, CFOP, Roux, ZZ, Petrus, Mehta, Corners-First, Old Pochmann 3BLD) or your\n"
        "     own mix-and-match pipelines. See Help -> Method Solver for the full guide.\n\n"
        "MOVABLE & RESIZABLE COLUMNS (Every Mode)\n"
        "----------------------------------------\n"
        "  • Each column has a slim title strip with a grip (⠿). Drag the strip left or right onto another\n"
        "    column — a highlighted edge shows where it will land — to build your preferred column order.\n"
        "  • Right-click a title strip for Move Column Left / Move Column Right / Reset Column Layout.\n"
        "  • Drag the dividers between columns to resize them. Each divider stops at the narrowest width that\n"
        "    still shows that column's text without clipping (recalculated when the text size or theme changes).\n"
        "    Translation Mode has three independently resizable columns.\n"
        "  • Each mode remembers its own column order and widths. Mode -> Reset Column Layout (This Mode)\n"
        "    restores the defaults; Cube View... -> Reset Column Widths resets widths only.\n"
        "  • Mode -> Lock Column Layout hides the title strips once you're happy with the arrangement.\n"
        "  • On a screen too small for every column's minimum, the middle Translation column scrolls\n"
        "    horizontally instead of clipping.\n\n"
        "MENU BAR OVERVIEW\n"
        "-----------------\n"
        "  File       — Preferences (Files, Performance, Custom Keybinds), Load Playback File,\n"
        "               Save Cube Snapshot (PNG/JPEG/WebP/TIFF/BMP), Import / Export / Reset Algorithms,\n"
        "               Import / Export Method Profile (JSON) and Export Last Benchmark (Method Solver)\n"
        "  Mode       — Switch between Translation, Playback, Timer / Stopwatch and Method Solver Modes,\n"
        "               plus Toggle Full Screen, Lock Column Layout and Reset Column Layout (This Mode)\n"
        "  Puzzle     — Choose 2x2x2 through 7x7x7, Random Scramble, Inverse Setup, Reset\n"
        "               (puzzle size and setup are greyed out in Method Solver Mode, which is 3x3x3 only)\n"
        "  Method     — Random Scramble, Solve Cube, Play / Pause Solution, Reset Cube, Reset View and\n"
        "               Method Solver Help (choosing an item switches to Method Solver Mode)\n"
        "  UI Themes  — 15 editable themes loaded from data/themes.json, Reset to Default,\n"
        "               and Reload Themes for live editing without restarting\n"
        "  Cube Skin  — Apply any supported image, animated GIF/WebP, or video to any cube face\n"
        "  Help       — All Help plus direct entries for all 8 Help & Patch Notes pages, and About\n\n"
        "DRAG-AND-DROP SUPPORT\n"
        "---------------------\n"
        "  • Drop a csTimer .json or algorithm file (.txt / .csv / .md) -> loads into Playback\n"
        "  • In Method Solver Mode, drop a Method Profile .json -> imports it as a custom method\n"
        "  • Drop an image, GIF, or video onto the window -> applies it as a Cube Skin (25 MB warn / 50 MB max)\n"
        "  • Drop a folder containing face media files -> loads the entire Cube Skin\n\n"
        "ABOUT THIS BUILD\n"
        "----------------\n"
        "  Version 9.7 — Target: PySide6 6.12.1 (compatible with PySide6 6.x).\n"
        "  • Movable, resizable columns in every mode with no-clipping minimum widths.\n"
        "  • Method Solver Mode (Mode 4, added in 9.6c) with the Method Solver v1.2 layout and engine.\n"
        "  • Animated/video Cube Skins default to 256 px at 24 FPS, always launch with standard\n"
        "    WCA colors, enforce a 25 MB warning / 50 MB hard limit, and prompt to save unsaved\n"
        "    skin changes on exit.\n"
        "  • See Help -> Patch Notes for the full changelog."
    ),
    "translation": (
        "ORIGINAL POSITION vs TRANSLATED POSITION\n"
        "• Original Position (shown in the top-right corner inset cube) defines the starting orientation for your Original Algorithm. Changing it updates the inset cube and recalculates translations—it does not rotate the Main Cube.\n"
        "• Rotating the Main Cube selects the Translated Position (for example, turning the cube upside down or rotating to any of the 24 orientations). As Current View updates during rotation, Translated Position and Translated Algorithms update live.\n"
        "• Dedicated Translated Algorithms Column (in Translation Mode):\n"
        "  - Translated Position (Current View):\n"
        "    1. Re-oriented (Translated Position): Exact same physical turns from the Main Cube's current Front & Top.\n"
        "    2. Swapped L/R (Translated Position): Mirrors Left and Right sides in the Main Cube's view.\n"
        "    3. True Undo / Inverse (Translated Position): Reverses order AND inverts every turn in the Main Cube's view.\n"
        "  - Original Position:\n"
        "    4. Swapped L/R (Original Position): Mirrors Left and Right sides in Original Position.\n"
        "    5. True Undo / Inverse (Original Position): Reverses order AND inverts every turn in Original Position.\n"
        "• Click the ▶ button next to any Translated Algorithm to switch Play Source and play it immediately."
    ),
    "notation": (
        "2x2x2 TO 7x7x7 MOVE NOTATION\n"
        "• Face Turns: R, L, U, D, F, B (clockwise 90° looking directly at that face).\n"
        "• Modifiers: ' = counter-clockwise 90° | 2 = 180° double turn.\n"
        "• Wide Turns (2 outer layers): Rw, Lw, Uw, Dw, Fw, Bw (or lowercase r, l, u, d, f, b).\n"
        "• Big Cube Layered Turns (4x4–7x7):\n"
        "  - Numbered inner slice: 2R, 3R (turns ONLY the 2nd or 3rd slice from the R face).\n"
        "  - Numbered wide turns: 2Rw, 3Rw (turns the outer 2 or 3 layers together).\n"
        "• Middle Slices (3x3, 5x5, 7x7): M (follows L), E (follows D), S (follows F).\n"
        "• Whole-Cube Rotations: x (follows R), y (follows U), z (follows F).\n"
        "• Method Solver Mode is 3x3x3 only: it accepts face, wide (r or Rw), slice (M, E, S) and\n"
        "  rotation (x, y, z) moves; numbered big-cube turns such as 2R are ignored there."
    ),
    "library_playback": (
        "LIBRARY & 5-FIELD SEARCH\n"
        "• Built-in Basics, OLL (with 2-Look OLL listed first), PLL (5 sets), Roux (2-Look CMLL, LSE Essentials, and 5 Full CMLL sets), and ZZ (OCLL + EPLL, ZBLL Starter, and 5 Full COLL sets) are locked references. Click 'Save Copy to Custom' to save variations.\n"
        "• Click the Original Algorithm selector (or press Ctrl+K) to open the Popup Algorithm Browser with 5 simultaneous filters (Case/Name, Category, Cuber Set, Moves, and Algorithm) plus ★ Favorites.\n"
        "• Generate Random Scramble lives right inside the Original Algorithm card (and inside Playback & Timer Modes), producing clean WCA-style non-redundant scrambles for 2x2x2–7x7x7.\n\n"
        "PLAYBACK SPEED (TPS), TIMELINE & FILES\n"
        "• Playback speed is measured directly in Turns Per Second (0.25 TPS to 20.0 TPS, default 3.0 TPS).\n"
        "• Playback Mode adds a scrubbable timeline slider, clickable move tokens, 1-click TPS presets, and multi-solve csTimer switching.\n"
        "• Real Pace plays timestamped csTimer Bluetooth solves at their actual recorded pace.\n"
        "• Setup Case (Apply Inverse): Scrambles the cube to the inverse of the active algorithm so pressing Play visibly solves the case.\n"
        "• File -> Load Playback File (or Drag-and-Drop) supports csTimer JSON exports plus JSON/TXT/CSV/MD move files.\n"
        "• File -> Save Cube Snapshot... exports a timestamped screenshot of the current 3D cube view (PNG, JPEG, WebP, TIFF, or BMP).\n\n"
        "TIMER / STOPWATCH MODE\n"
        "• Hold the Timer key (Space by default) until the display turns green, then release to start; press any key to stop.\n"
        "• Optional 15-second WCA Inspection tracks +2 / DNF automatically; use Load / Paste Own Scramble or Random Scramble and export your session to csTimer JSON or CSV.\n\n"
        "EXTERNAL DATA FILES (v9.7)\n"
        "--------------------------\n"
        "  • Built-in algorithms live as 6 method JSON files under data/algorithms/.\n"
        "  • Your personal Custom & user Basics stay separate in rubiks_algorithms.json\n"
        "    (stored in your Preferences folder so updates never overwrite them).\n"
        "  • UI Themes live in data/themes.json — edit names or hex colors anytime and\n"
        "    click UI Themes -> Reload Themes to apply them immediately.\n"
        "  • All 8 Help & Patch Notes pages live as plain text files under data/help/\n"
        "    (data/help/method_solver.txt overrides the Method Solver page).\n"
        "  • Method Solver Mode's 12 method presets and algorithm sets are built in; your custom\n"
        "    methods and algorithm sets are saved inside the settings file under \"method\".\n"
        "  • In a packaged .exe the optional data/ folder is looked up beside the .exe.\n"
        "  • Settings and algorithm files are saved atomically. On first launch from versions\n"
        "    earlier than v9.4, a targeted reset lowers animated skin defaults to 256 px / 24 FPS\n"
        "    and clears persisted skin paths while keeping your timer solves, favorites, keybinds,\n"
        "    UI theme, and algorithm folder intact."
    ),
    "cube_skins": (
        "CUBE SKIN MENU (All Qt-Supported Images, Animated GIFs & Looping Videos)\n"
        "• Cube Skin -> Select Cube Skin... lets you apply images, animated GIFs/WebPs, and looping video files to any face of the Main Cube.\n"
        "• Supported media types:\n"
        "  - Static images: every format your Qt installation can decode (1024×1024 skin resolution).\n"
        "    Always available: .jpg, .jpeg, .png, .bmp. The plugins that ship with the PySide6 wheels add\n"
        "    .tif/.tiff, .ico, .cur, .icns, .svg/.svgz, .tga, .wbmp, .ppm/.pgm/.pbm/.pnm, .xbm and .xpm.\n"
        "    Formats such as .avif, .heic/.heif, .jp2, .jxl, .dds and .exr appear automatically when the\n"
        "    matching Qt image plugin (for example KImageFormats) is installed.\n"
        "  - Animated images: .gif, .webp (full animation with true per-frame timing & disposal), plus any\n"
        "    other animated format that a Qt plugin reports (for example animated PNG/AVIF).\n"
        "  - Videos (muted, looping): .mp4, .webm, .mov, .mkv, .avi, .m4v\n"
        "• Photos are auto-rotated using their EXIF orientation. SVG skins are rasterised sharply at skin\n"
        "  resolution. Multi-page TIFFs use their first page.\n"
        "• Any file can also be chosen with the 'All Files' filter: if Qt recognises its contents it loads\n"
        "  even when the file extension is unusual.\n"
        "• Formats can be mixed freely across sides (e.g., White.mp4, Yellow.gif, Green.png), or drag-and-drop media files / skin folders directly onto the Skins dialog or Main Window.\n"
        "• Save Custom Cube Skin exports applied faces as White, Yellow, Green, Blue, Orange, Red plus skin_config.json.\n"
        "• Picture Cube spans one image/video across the NxN face; Repeat Sticker repeats it on every sticker.\n"
        "• Use Cube Skin -> Pause / Resume Animated Skins (or the dialog toggle) to pause live media at any time; media automatically pauses while the window is minimized.\n\n"
        "CLEAN STARTUP, EXIT SAVE PROMPT & FILE-SIZE SAFETY GUARD (v9.4)\n"
        "---------------------------------------------------------------\n"
        "• Standard Startup Colors: The app always launches with standard WCA Rubik's Cube colors.\n"
        "  Custom skins are not auto-reloaded on startup—reload any saved skin anytime via\n"
        "  Cube Skin -> Load Skin Folder... (or by dropping a skin folder onto the window).\n"
        "• Exit Save Prompt: If you change any cube face media or skin settings during a session,\n"
        "  closing the app prompts you to save your changes as a new custom cube skin before exiting.\n"
        "• Two-Tier File-Size Guard (applies to ALL skin files — images, GIF/WebP, and videos):\n"
        "  - Over 25 MB (up to 50 MB): Displays a performance/RAM warning and asks for confirmation.\n"
        "  - Over 50 MB: Hard-blocked before decoding to prevent system memory exhaustion or freezes.\n"
        "  (Tip: A 10-second 768×768 H.264 MP4 clip is typically only 2–10 MB.)\n\n"
        "ANIMATED SKIN DEFAULTS & GPU RENDERING (Preferences -> Animation & Performance)\n"
        "-----------------------------------------------------------------------------\n"
        "• Animated / video skins default to the lowest-overhead settings: 256 px at 24 FPS.\n"
        "  You can raise resolution (256 / 512 / 768 px) or FPS cap (24 / 30 / 60 FPS) anytime in Preferences.\n"
        "• Auto (Best Available) uses OpenGL GPU texture mapping (QOpenGLWidget + PyOpenGL) with\n"
        "  automatic fallback to Qt QPainter (CPU) if PyOpenGL is not installed.\n\n"
        "TIMER & METHOD SOLVER 2D NETS & SKINS\n"
        "-------------------------------------\n"
        "  • The Method Solver Mode 3D cube and 2D net use the same Cube Skins as every other mode.\n"
        "  • The flattened 6-face 2D net in Timer Mode reflects any active Cube Skin\n"
        "    (static images, animated GIFs/WebP, videos, Picture Cube tile rotation,\n"
        "    and gapped/gapless borders) alongside the Mini 3D Scrambled Cube.\n"
        "  • Use Cube Skin -> Clear All Skins anytime to return to standard WCA colors.\n\n"
        "PACKAGING NOTE (.exe builds)\n"
        "----------------------------\n"
        "  • Formats are detected from the Qt image plugins present at startup. If you package the app\n"
        "    with PyInstaller, keep PySide6's 'imageformats' plugin folder (the default hook does) -\n"
        "    formats missing from the detected list below are simply unavailable in that build."
    ),
    "shortcuts": (
        "KEYBOARD SHORTCUTS (Customizable in File -> Preferences -> Keybinds)\n"
        "--------------------------------------------------------------------\n"
        "All shortcuts below reflect your currently configured keybinds. You can click\n"
        "any action inside File -> Preferences -> Keybinds to assign your own keys or\n"
        "reset individual / all bindings to defaults.\n\n"
        "{keybind_table}\n\n"
        "FIXED / CONTEXTUAL KEYS\n"
        "-----------------------\n"
        "  Escape                  Cancel active Timer hold/inspection, or exit Full Screen\n"
        "  Any Key (Timer running) Immediately stops the running Timer and records solve\n"
        "  Ctrl+Shift+Z            Alternate Redo Cube Action shortcut\n"
        "  Enter / Double-click    Load highlighted item in Algorithm Browser or csTimer\n\n"
        "CLICKABLE MOVE TIMELINE\n"
        "-----------------------\n"
        "  • Click any move token in the Playback strip (Translation, Playback or Method Solver Mode)\n"
        "    to jump the 3D cube straight to that step.\n"
        "  • Drag the Timeline Scrubber in Playback Mode to scrub smoothly through solves."
    ),
    "method_solver": (
        "METHOD SOLVER MODE (Mode menu or Ctrl+4) — 3x3x3 METHOD SOLVER & ALGORITHM SANDBOX\n"
        "=====================================================================================\n"
        "Method Solver Mode keeps the Rubik's Cube Method Solver v1.2 layout: scramble controls, a 3D cube,\n"
        "an optional 2D net and a stage-aware playback timeline on one side, and three workspace tabs\n"
        "(Method & Solve, Algorithm Sets, Batch Benchmark & Export) on the other. It has its own 3x3x3 cube,\n"
        "so your 2x2x2–7x7x7 cube in the other modes is untouched (the Puzzle menu is greyed out here).\n"
        "Drag a column's title strip (⠿) to swap the two sides; Mode -> Lock / Reset Column Layout.\n\n"
        "1. GENERATE OR ENTER A SCRAMBLE\n"
        "   • Random Scramble (default Ctrl+N) creates a WCA-style 20-move scramble; or type/paste any moves\n"
        "     (e.g. R U R' F2 D' L) and click Apply Scramble (or press Enter in the scramble box).\n"
        "   • Reset Cube (default Ctrl+R) returns the cube to solved and clears the loaded solution; the view is kept.\n"
        "   • Reset View (default Ctrl+Shift+R) turns the cube back to its home orientation (Green front, White top).\n"
        "     Your saved Cube View projection and angles are never changed by either reset.\n\n"
        "2. PICK A METHOD & FIRST FACE (Method & Solve tab)\n"
        "   • Filter by Category (All, Beginner, Classic, CFOP, Roux, ZZ, Petrus, Mehta, Corners-First,\n"
        "     Blindfolded, Custom / Hybrid) and pick any of the 12 built-in presets or your own profiles.\n"
        "   • First Face Solved chooses which colour is solved first (White, Yellow, Green, Blue, Red, Orange),\n"
        "     or Auto (Best / Color Neutral) tests all 6 faces and keeps the shortest solve.\n"
        "   • Top-first methods such as Don Taylor (1980) place the chosen First Face on TOP (U) first, then flip it\n"
        "     to the bottom during their x2 step.\n\n"
        "3. SOLVE & STEP THROUGH PLAYBACK\n"
        "   • Solve Cube (default Ctrl+Return) computes the full stage-by-stage Solve Breakdown.\n"
        "   • Click a stage row to jump the cube to that stage; double-click a stage to play it.\n"
        "   • Pause after each step stops playback at the end of every non-empty stage; press Play\n"
        "     (default Ctrl+Space) to continue. Left / Right step one move, [ and ] change the TPS.\n"
        "   • The coloured timeline shows [Stage] tags; click any move or drag the slider to jump straight to it.\n"
        "   • TPS (0.25–20.0), FRONT / TOP Labels, Center Letters and Isometric are shared with every mode.\n\n"
        "BUILT-IN 3x3x3 METHODS (12 PRESETS)\n"
        "-----------------------------------\n"
        "  • Beginner — Layer-by-Layer: Cross -> First Layer Corners -> Middle Layer Edges -> Top Cross (EO)\n"
        "    -> Sune OCLL -> 2-Look CPLL -> EPLL.\n"
        "  • Classic — Don Taylor (1980, 'Mastering Rubik's Cube'): Top Cross -> Top Corners -> x2 Flip ->\n"
        "    FL-Slot Middle Edges -> Permute Corners -> Permute Edges -> Pure Corner Twirl -> Pure Edge Flip\n"
        "    (defaults to Blue on top, as in the book).\n"
        "  • CFOP (2-Look & Full): Cross -> F2L -> 2-Look OLL (10) or Full OLL (57) -> 2-Look PLL (6) or Full PLL (21).\n"
        "  • Roux (2-Look & Full): First Block -> Second Block (<R, U, r, M>) -> 2-Look or Full CMLL (42) -> LSE (<M, U>).\n"
        "  • ZZ: EOLine or EOCross -> <R, U, L> ZZF2L -> OCLL + PLL, or Full COLL (40) + EPLL (4).\n"
        "  • Petrus: 2x2x2 Block -> 2x2x3 Block -> Edge Orientation -> <R, U> F2L -> COLL + EPLL.\n"
        "  • Mehta (Mehta-OS): 1x2x3 First Block -> 3QB -> EOLE -> 6CO -> 6CP -> L5EP.\n"
        "  • Corners-First (Waterman-style): All 8 Corners -> Left & Right Layer Edges -> M-Slice Edges & Centers.\n"
        "  • Blindfolded — Old Pochmann (3BLD): UR edge buffer (T / Ja / Jb), Ra-perm parity, ULB corner buffer\n"
        "    (Modified Y-perm), with the Speffz letter-pair memo shown in the Solve Breakdown.\n\n"
        "MIXING METHODS & COMPATIBILITY GUARD\n"
        "------------------------------------\n"
        "  • Every stage can be added, edited, reordered or removed; '+ Custom Moves/Rot' inserts any WCA moves,\n"
        "    wide moves, slices and x / y / z rotations anywhere in the pipeline.\n"
        "  • The Compatibility Guard warns when a stage's prerequisites aren't met, or when a custom step moves\n"
        "    pieces that earlier stages already solved. Tick 'Allow Incompatible Mixes (Override)' to run anyway.\n"
        "  • Save as Custom... stores the pipeline as your own profile (Custom / Hybrid category).\n\n"
        "ALGORITHM SETS (Algorithm Sets tab)\n"
        "-----------------------------------\n"
        "  • Clone any built-in set to Custom to edit it, or start a '+ New Set'. Import or export sets as JSON,\n"
        "    CSV (Name, Algorithm) or TXT ('Name: R U R' U''). Your Translation-mode library file\n"
        "    (rubiks_algorithms.json) can be imported here as a set too.\n"
        "  • The Coverage checker estimates how many cases a set covers for a chosen stage.\n"
        "  • A custom set can be attached to ANY stage in 'User Algs Only' or 'Algs First -> Search Fallback' mode.\n"
        "    Middle Layer Edges detects whether your algorithms target the FR or FL slot automatically.\n\n"
        "METHOD PROFILE JSON (File menu)\n"
        "-------------------------------\n"
        "  • File -> Export Active Method Profile (JSON)... writes the pipeline, its default first face and every\n"
        "    referenced custom algorithm set into one portable file (schema_version 1).\n"
        "  • File -> Import Method Profile (JSON)... (or drop the file on the window while in Method Solver Mode)\n"
        "    unpacks it without overwriting existing sets; clashing set IDs are renamed. Method Solver v1.0–1.2\n"
        "    files import unchanged.\n\n"
        "BATCH BENCHMARK (Batch Benchmark & Export tab)\n"
        "----------------------------------------------\n"
        "  • Compare any methods on the same 1–500 random scrambles; Fixed Seed makes runs reproducible.\n"
        "  • While running, the button becomes 'Cancel Benchmark'. Closing the window waits for the run to stop.\n"
        "  • Double-click a run to load that scramble and solution onto the cube. Export reports as JSON, CSV,\n"
        "    Plain Text or Markdown (also File -> Export Last Benchmark...).\n\n"
        "CUBE SKINS, SNAPSHOTS & SETTINGS\n"
        "--------------------------------\n"
        "  • The Method Solver cube and 2D net show the same Cube Skins as every mode (Cube Skin menu), with the\n"
        "    clean standard-colour startup and the 25 MB warning / 50 MB limit.\n"
        "  • File -> Save Cube Snapshot (F12) captures the Method Solver cube while this mode is active.\n"
        "  • Custom methods, custom algorithm sets and Method Solver preferences are saved in the normal settings\n"
        "    file. On first launch, custom methods/sets and preferences from Method Solver v1.0–1.2 settings files\n"
        "    are imported once (skin file paths are not imported).\n"
        "  • Headless check: run the script with --self-test to verify the solver engine and all 12 methods."
    ),
    "patch_notes": (
        "PATCH NOTES — VERSION HISTORY\n"
        "=============================\n\n"
        "Version 9.7\n"
        "-----------\n"
        "  • Movable Columns (All Modes): every column has a slim title strip with a grip (⠿). Drag it onto\n"
        "    another column to reorder (a highlighted edge shows the drop side), or right-click it for\n"
        "    Move Column Left / Move Column Right / Reset Column Layout. Each mode remembers its own order.\n"
        "    Mode -> Lock Column Layout hides the strips; Mode -> Reset Column Layout (This Mode) restores defaults.\n"
        "    This replaces 'Place Workspace Controls on Left Side of 3D Cube' — an enabled setting is migrated\n"
        "    once so every mode starts with its panels on the left.\n"
        "  • Resizable Columns with No-Clipping Minimums: Translation Mode now has three independently\n"
        "    resizable columns (cube | setup | translated). Every divider stops at the narrowest width that still\n"
        "    shows the column's text without clipping; minimums are recalculated when the text size (A- / A+) or\n"
        "    theme changes, the window minimum follows the visible columns, and each mode remembers its widths.\n"
        "    On very small screens the middle column scrolls horizontally instead of clipping.\n"
        "    Cube View... -> 'Reset Workspace Split' is now 'Reset Column Widths'.\n"
        "  • Middle Column Fix: removed the fixed 336 px width that cut off Reset View, Isometric, Delete, ☆ and\n"
        "    the move count; Isometric now sits beside Show Original Position Cube. Long card titles and the\n"
        "    cube drag hint wrap instead of forcing width, and the Translation playback box uses shorter rows so\n"
        "    the cube column can be narrower.\n"
        "  • Original Position Inset: the main cube is now fitted into the free space beside or below the inset,\n"
        "    sized from its outline at your Cube View angles so it stays steady while you rotate it — the two\n"
        "    cubes never overlap. The inset background is transparent (matches the main view) and keeps its\n"
        "    'Original Position' title with a faint rounded outline. The Method Solver cube uses the same fitting.\n\n"
        "Version 9.6c\n"
        "------------\n"
        "  • Method Solver Mode (Mode 4, Ctrl+4): merged the Rubik's Cube Method Solver & Algorithm Sandbox\n"
        "    v1.2 into the app with its original layout — 3x3x3 scramble controls, 3D cube, 2D net,\n"
        "    stage-aware playback with Pause after each step, and the Method & Solve, Algorithm Sets and\n"
        "    Batch Benchmark & Export tabs. All 12 built-in methods, custom pipelines, custom algorithm sets,\n"
        "    coverage checker, method-profile JSON import/export and benchmark exports are included.\n"
        "  • Shared app services in Method Solver Mode: UI themes, Cube Skins (with the 25 MB / 50 MB guard and\n"
        "    clean standard-colour startup), Cube View projection/angles, labels/letters, TPS, snapshots, and\n"
        "    'Place Workspace Controls on Left Side'.\n"
        "  • Consistent view controls: an Isometric checkbox in every mode (shared with Cube View...), and\n"
        "    Reset Cube (solved, view kept) / Reset View (home orientation) behave the same everywhere.\n"
        "  • New Method menu, File -> Import / Export Method Profile (JSON) and Export Last Benchmark, and a\n"
        "    new 'Method Solver Mode' keybind group (Ctrl+N, Ctrl+Return, Ctrl+Space, Ctrl+R, Ctrl+Shift+R,\n"
        "    Left / Right, [ / ], F1) in File -> Preferences -> Keybinds.\n"
        "  • Settings: Method Solver preferences, custom methods and algorithm sets now live in the main\n"
        "    settings file; Method Solver v1.0–1.2 settings are imported once on first launch.\n"
        "  • Method Solver fixes: the Category filter's 'All' choice now shows every method; solving shows a\n"
        "    busy cursor and benchmarks can be cancelled (closing the window waits for a run to stop);\n"
        "    fractional font sizes no longer depend on PySide6 accepting decimals; the Compatibility Guard now\n"
        "    warns when a custom moves step breaks pieces earlier stages solved; playback no longer recurses.\n"
        "  • Help: new Method Solver page, Controls page updated for four modes, combined algorithm credits in\n"
        "    About (Waterman credit now includes Daan Krammer; ZZ notes Ryan Heise's 2003 EOLine proposal).\n\n"
        "Method Solver history (merged from Rubik's Cube Method Solver v1.0–1.2)\n"
        "-----------------------------------------------------------------------\n"
        "  • v1.2: Don Taylor (1980) top-first method; Petrus, Mehta-OS, Corners-First and Old Pochmann 3BLD\n"
        "    (with Speffz memo) presets; bundled method JSON schema v1; Category filter.\n"
        "  • v1.1: First-face selector with Auto colour neutrality, custom moves / rotation steps,\n"
        "    orientation-aware pipeline solver, and Pause after each step.\n"
        "  • v1.0: Composable stage pipeline with user algorithms at any stage, coverage estimator,\n"
        "    compatibility guard with override, Beginner / CFOP / Roux / ZZ presets and batch benchmarking.\n\n"
        "Version 9.4\n"
        "-----------\n"
        "  • Lowest-Overhead Animated Skin Defaults: Changed default animated/video Cube Skin\n"
        "    preferences from 512 px / 30 FPS down to 256 px / 24 FPS for smoother playback and\n"
        "    much lower CPU/RAM usage across multi-face animated cubes.\n"
        "  • First-Launch Targeted Settings Reset: Upgrading from any version earlier than 9.4\n"
        "    automatically resets animated skin resolution/FPS to 256 px / 24 FPS and clears\n"
        "    previously persisted skin paths, while preserving your Timer solves, Favorites,\n"
        "    Custom Keybinds, UI Theme, and Algorithm Library folder.\n"
        "  • Clean Default Cube on Startup: The app now always opens with standard WCA Rubik's\n"
        "    Cube colors instead of auto-reloading previous face media. Reload any saved skin\n"
        "    folder anytime via Cube Skin -> Load Skin Folder...\n"
        "  • Save Cube Skin Prompt on Exit: Changing any cube face media or skin option marks\n"
        "    the skin as modified; exiting now prompts to Save as New Skin, Exit Without Saving,\n"
        "    or Cancel so custom skin setups aren't accidentally lost.\n"
        "  • Two-Tier Skin File-Size Guard (All Skin Files): Added pre-load size checks across\n"
        "    File Select, Drag-and-Drop, and Load Skin Folder — files over 25 MB show a warning\n"
        "    confirmation dialog and files over 50 MB are hard-blocked before decoding.\n"
        "  • Restored Main Help Menu & Added Patch Notes: Brought all individual help pages back\n"
        "    into the top-level Help menu alongside All Help and About..., and added this\n"
        "    dedicated Patch Notes tab (with optional data/help/patch_notes.txt override).\n\n"
        "Version 9.1b\n"
        "------------\n"
        "  • Universal Qt Image Format Support: Auto-detects all installed Qt image plugins at\n"
        "    startup (TIFF, ICO, SVG/SVGZ, TGA, PNM, AVIF/HEIF/JXL when plugins are present).\n"
        "  • EXIF Photo Orientation & Sharp SVG Rendering: Auto-rotates photos by EXIF metadata\n"
        "    and rasterises vector SVGs cleanly at skin resolution.\n"
        "  • Multi-Format Cube Snapshots: Save cube screenshots as PNG, JPEG, WebP, TIFF, or BMP.\n"
        "  • Atomic File Writes & Corrupt Settings Recovery: Writes settings and libraries via\n"
        "    temp-file replacement and backs up unreadable settings files before resetting.\n"
        "  • Performance & Packaging Polish: Disabled PyOpenGL per-call error checking by default,\n"
        "    throttled GIF/WebP frames to the configured skin FPS, cached fonts/colors, and added\n"
        "    frozen .exe data/ folder detection.\n\n"
        "Version 9.0 / 9.1\n"
        "-----------------\n"
        "  • Single-file PySide6 + OpenGL GPU desktop edition with 3 dedicated working modes\n"
        "    (Translation, Playback, and WCA Timer / Stopwatch with 2D Net + Mini 3D Cube),\n"
        "    629+ built-in algorithms across Basics, CFOP (OLL/PLL), Roux, and ZZ, 15 live-editable\n"
        "    UI themes, stepped TPS playback (0.25–20.0 TPS), and customizable keybinds."
    ),
}


# ==============================================================================
# SECTION 1: cube_data (Constants & External Data Loaders)
# ==============================================================================

APP_NAME = "Rubik's Cube Algorithm Translator and Solve Playback Machine 9000"
APP_VERSION = "9.7"
APP_REVISION_CREDIT = "Version 9.7 — Movable Columns & Clean Inset (9.6c Method Solver Mode), by Claude Opus 5.5 (Anthropic)"

if getattr(sys, "frozen", False):
    # PyInstaller & friends: __file__ points into a temp/_internal folder, so look beside the .exe instead.
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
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
    ("method", "Method Solver Mode"),
]
DEFAULT_MODE = "translation"

# --- Movable workspace columns (v9.7) ---------------------------------------------------
COLUMN_TITLES = {
    "cube": "3D Cube & Playback",
    "setup": "Puzzle, Position & Original Algorithm",
    "translated": "Translated Algorithms",
    "playback_panel": "Playback Studio",
    "timer_stage": "Timer Stage",
    "timer_panel": "Timer Options, Stats & History",
    "method_stage": "Method Solver Cube & Playback",
    "method_panel": "Method Solver Workspace",
}
MODE_COLUMN_DEFAULTS = {
    "translation": ["cube", "setup", "translated"],
    "playback": ["cube", "playback_panel"],
    "timer": ["timer_stage", "timer_panel"],
    "method": ["method_stage", "method_panel"],
}
DEFAULT_COLUMN_SHARES = {
    "translation": {"cube": 0.46, "setup": 0.24, "translated": 0.30},
    "playback": {"cube": 0.56, "playback_panel": 0.44},
    "timer": {"timer_stage": 0.58, "timer_panel": 0.42},
    "method": {"method_stage": 0.47, "method_panel": 0.53},  # Method Solver v1.2 680:760 split
}
COLUMN_STRETCH = {"cube": 3, "timer_stage": 3, "method_stage": 3}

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
    ("mode_method",         "Switch to Method Solver Mode",          "global",   "Ctrl+4"),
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
    # Method Solver Mode
    ("method_scramble",     "Generate Random 3x3x3 Scramble",        "method",   "Ctrl+N"),
    ("method_solve",        "Solve Cube with Active Method",         "method",   "Ctrl+Return"),
    ("method_play_pause",   "Play / Pause Solution",                 "method",   "Ctrl+Space"),
    ("method_step_back",    "Step Backward One Move",                "method",   "Left"),
    ("method_step_fwd",     "Step Forward One Move",                 "method",   "Right"),
    ("method_reset",        "Reset Cube (Solved, Keep View)",        "method",   "Ctrl+R"),
    ("method_reset_view",   "Reset View (Home Orientation)",         "method",   "Ctrl+Shift+R"),
    ("method_tps_up",       "Increase Playback Speed (TPS)",         "method",   "]"),
    ("method_tps_down",     "Decrease Playback Speed (TPS)",         "method",   "["),
    ("method_help",         "Open Method Solver Help",               "method",   "F1"),
]
DEFAULT_KEYBINDS = {aid: seq for aid, _lbl, _scope, seq in KEYBIND_DEFS}
KEYBIND_SCOPE_LABELS = {
    "global": "Global & Mode Switching",
    "playback": "Playback (Translation & Playback Modes)",
    "timer": "Timer / Stopwatch Mode",
    "method": "Method Solver Mode",
}

DEFAULT_VIEW_ELEV = 20.0
DEFAULT_VIEW_YAW = -30.0
DEFAULT_PROJECTION = "persp"
DEFAULT_THEME = "Classic Dark"
ZOOM_MULT = 1.20

DEFAULT_ALG_FONT = 15
MIN_ALG_FONT = 9
MAX_ALG_FONT = 21

# --- Animated skin defaults & two-tier file-size guard (all skin media) -------------------
DEFAULT_ANIM_SKIN_RES = 256
DEFAULT_ANIM_SKIN_FPS = 24
SKIN_WARN_MB = 25
SKIN_MAX_MB = 50
SKIN_WARN_BYTES = SKIN_WARN_MB * 1024 * 1024
SKIN_MAX_BYTES = SKIN_MAX_MB * 1024 * 1024


def inspect_skin_file_size(path):
    """Inspect a skin file against the two-tier size guard (25 MB warn / 50 MB hard block).
    Returns (status, size_mb, message) where status is 'ok', 'warn', 'block', or 'missing'.
    """
    if not path or not os.path.exists(path):
        return "missing", 0.0, "File not found."
    try:
        size_bytes = os.path.getsize(path)
    except OSError as exc:
        return "missing", 0.0, f"Could not read file size: {exc}"
    size_mb = size_bytes / (1024.0 * 1024.0)
    fname = os.path.basename(path)
    if size_bytes > SKIN_MAX_BYTES:
        return (
            "block",
            size_mb,
            f"'{fname}' is {size_mb:.1f} MB, which exceeds the {SKIN_MAX_MB} MB maximum cube skin file size limit.",
        )
    if size_bytes > SKIN_WARN_BYTES:
        return (
            "warn",
            size_mb,
            f"'{fname}' is {size_mb:.1f} MB (exceeds the recommended {SKIN_WARN_MB} MB threshold).",
        )
    return "ok", size_mb, ""


# --- Skin media formats -------------------------------------------------------------------
# These are the guaranteed baseline. refresh_supported_media_formats() (called from main() once the
# QApplication exists) replaces them with everything the installed Qt image plugins can decode.
_CORE_STATIC_EXTS = (".jpg", ".jpeg", ".png", ".bmp")
_CORE_ANIM_EXTS = (".gif", ".webp")
VIDEO_EXTS = (".mp4", ".webm", ".mov", ".mkv", ".avi", ".m4v")

STATIC_IMAGE_EXTS = _CORE_STATIC_EXTS
ANIM_IMAGE_EXTS = _CORE_ANIM_EXTS
SKIN_IMAGE_EXTS = STATIC_IMAGE_EXTS + ANIM_IMAGE_EXTS
SKIN_MEDIA_EXTS = STATIC_IMAGE_EXTS + ANIM_IMAGE_EXTS + VIDEO_EXTS

# Qt format name -> every file extension that is decoded by that format.
_IMAGE_FORMAT_ALIASES = {
    "jpeg": (".jpg", ".jpeg", ".jpe", ".jfif", ".jif"),
    "jpg": (".jpg", ".jpeg", ".jpe", ".jfif", ".jif"),
    "tiff": (".tif", ".tiff"),
    "tif": (".tif", ".tiff"),
    "bmp": (".bmp", ".dib"),
    "png": (".png", ".apng"),
    "ppm": (".ppm", ".pnm"),
    "pgm": (".pgm", ".pnm"),
    "pbm": (".pbm", ".pnm"),
    "svg": (".svg", ".svgz"),
    "svgz": (".svg", ".svgz"),
    "heif": (".heif", ".heic", ".hif"),
    "heic": (".heif", ".heic", ".hif"),
    "avif": (".avif", ".avifs"),
    "jp2": (".jp2", ".j2k", ".jpf", ".jpx"),
    "jxl": (".jxl",),
}
# Qt format names that are normally animated (anything else is loaded as a still image unless Qt's
# reader reports animation support for the specific file; see SkinManager.load_face_file).
_ANIM_FORMAT_NAMES = {"gif", "webp", "mng", "apng", "avifs", "heics"}


def _detect_qt_image_exts():
    """Return (static_exts, anim_exts) tuples built from Qt's installed image plugins."""
    names = set()
    try:
        for raw in QImageReader.supportedImageFormats():
            try:
                names.add(bytes(raw).decode("ascii", "ignore").strip().lower())
            except Exception:
                continue
    except Exception:
        pass
    names.discard("")

    static_out = list(_CORE_STATIC_EXTS)
    anim_out = list(_CORE_ANIM_EXTS)
    seen = set(static_out) | set(anim_out)
    for name in sorted(names):
        target = anim_out if name in _ANIM_FORMAT_NAMES else static_out
        for ext in _IMAGE_FORMAT_ALIASES.get(name, ("." + name,)):
            if ext not in seen:
                seen.add(ext)
                target.append(ext)
    return tuple(static_out), tuple(anim_out)


def refresh_supported_media_formats():
    """Re-detect the image formats Qt can decode and update the skin extension tuples in place."""
    global STATIC_IMAGE_EXTS, ANIM_IMAGE_EXTS, SKIN_IMAGE_EXTS, SKIN_MEDIA_EXTS
    static_x, anim_x = _detect_qt_image_exts()
    STATIC_IMAGE_EXTS = static_x
    ANIM_IMAGE_EXTS = anim_x
    SKIN_IMAGE_EXTS = static_x + anim_x
    SKIN_MEDIA_EXTS = SKIN_IMAGE_EXTS + VIDEO_EXTS
    return len(SKIN_IMAGE_EXTS)


def skin_format_summary_text(compact=False):
    """Human-readable list of the skin formats available right now."""
    stat = ", ".join(STATIC_IMAGE_EXTS)
    anim = ", ".join(ANIM_IMAGE_EXTS)
    vid = ", ".join(VIDEO_EXTS)
    if compact:
        return (
            f"Supported media: Static images ({stat}); Animated ({anim}); "
            f"and Looping Videos ({vid})."
        )
    return (
        f"Static images ({len(STATIC_IMAGE_EXTS)}): {stat}\n"
        f"Animated images ({len(ANIM_IMAGE_EXTS)}): {anim}\n"
        f"Videos ({len(VIDEO_EXTS)}): {vid}"
    )


def _version_tuple(ver):
    """'9.1b' -> (9, 1); '' -> (). Numeric comparison of dotted versions (string compare breaks at 10.x)."""
    return tuple(int(p) for p in re.findall(r"\d+", str(ver)))[:3]


def _log_once(msg, _seen=set()):
    if msg in _seen:
        return
    _seen.add(msg)
    try:
        if sys.stderr is not None:
            sys.stderr.write(msg + "\n")
    except Exception:
        pass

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
# External JSON / Text Data Loaders (Themes, 6 Method Alg Files, 8 Help Files)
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
    """Load/reload UI themes from external data/themes.json if present, else embedded v9.7 themes.
    Updates BUILTIN_SCHEMES in-place and returns (theme_count, error_message_or_None).
    """
    err = None
    parsed = {}
    if os.path.exists(path):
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
    else:
        for name, entry in _EMBEDDED_THEMES.items():
            parsed[name] = _sanitize_theme_dict(entry)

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
    _EMBEDDED_ALGORITHMS.get("basics.json", [{"name": "Sexy Move", "alg": "R U R' U'"}]),
)
TWOLOOK_OLL = _load_alg_list(
    "cfop_2look_oll.json",
    _EMBEDDED_ALGORITHMS.get("cfop_2look_oll.json", []),
)
OLL_GROUPS = _dicts_to_groups(
    _load_json_safe(os.path.join(ALG_DATA_DIR, "cfop_oll.json"), _EMBEDDED_ALGORITHMS.get("cfop_oll.json", []))
)

_raw_pll = _load_json_safe(os.path.join(ALG_DATA_DIR, "cfop_pll.json"), _EMBEDDED_ALGORITHMS.get("cfop_pll.json", {}))
PLL_SETS = (
    {str(cuber): _dicts_to_pairs(items) for cuber, items in _raw_pll.items()}
    if isinstance(_raw_pll, dict)
    else {}
)

_raw_roux = _load_json_safe(os.path.join(ALG_DATA_DIR, "roux.json"), _EMBEDDED_ALGORITHMS.get("roux.json", {}))
ROUX_TWOLOOK_CMLL = _dicts_to_pairs(_raw_roux.get("twolook_cmll", [])) if isinstance(_raw_roux, dict) else []
ROUX_LSE_ESSENTIALS = _dicts_to_pairs(_raw_roux.get("lse_essentials", [])) if isinstance(_raw_roux, dict) else []
ROUX_CMLL_SETS = (
    {str(cuber): _dicts_to_groups(grps) for cuber, grps in _raw_roux.get("cmll_sets", {}).items()}
    if isinstance(_raw_roux, dict) and isinstance(_raw_roux.get("cmll_sets"), dict)
    else {}
)

_raw_zz = _load_json_safe(os.path.join(ALG_DATA_DIR, "zz.json"), _EMBEDDED_ALGORITHMS.get("zz.json", {}))
ZZ_OCLL = _dicts_to_pairs(_raw_zz.get("ocll", [])) if isinstance(_raw_zz, dict) else []
ZZ_EPLL = _dicts_to_pairs(_raw_zz.get("epll", [])) if isinstance(_raw_zz, dict) else []
ZZ_COLL_SETS = (
    {str(cuber): _dicts_to_groups(grps) for cuber, grps in _raw_zz.get("coll_sets", {}).items()}
    if isinstance(_raw_zz, dict) and isinstance(_raw_zz.get("coll_sets"), dict)
    else {}
)
ZZ_ZBLL_STARTER = _dicts_to_groups(_raw_zz.get("zbll_starter", [])) if isinstance(_raw_zz, dict) else []


def load_help_text(name, fallback="Help file not found."):
    """Read a help text file live from data/help/<name>.txt if present, else use embedded v9.7 help."""
    path = os.path.join(HELP_DATA_DIR, f"{name}.txt")
    try:
        with open(path, "r", encoding="utf-8") as f:
            txt = f.read().strip()
            if txt:
                return txt
    except Exception:
        pass
    return _EMBEDDED_HELP.get(name, fallback)


HELP_CONTROLS = load_help_text("controls", "Controls & Modes help file missing (data/help/controls.txt).")
HELP_TRANSLATION = load_help_text("translation", "Translation help file missing (data/help/translation.txt).")
HELP_OUTPUTS = HELP_TRANSLATION
HELP_NOTATION = load_help_text("notation", "Notation help file missing (data/help/notation.txt).")
HELP_LIBRARY_PLAYBACK = load_help_text("library_playback", "Library & Playback help file missing (data/help/library_playback.txt).")
HELP_SKINS = load_help_text("cube_skins", "Cube Skins help file missing (data/help/cube_skins.txt).")
HELP_PATCH_NOTES = load_help_text("patch_notes", "Patch Notes help file missing (data/help/patch_notes.txt).")
HELP_METHOD_SOLVER = load_help_text("method_solver", "Method Solver help file missing (data/help/method_solver.txt).")

HELP_TABS_META = [
    ("controls", "Cube Control and View"),
    ("notation", "Move Notation (2x2–7x7)"),
    ("translation", "Translation Explanation"),
    ("library_playback", "Custom Algorithms and Playback"),
    ("method_solver", "Method Solver"),
    ("cube_skins", "Cube Skin"),
    ("shortcuts", "Keyboard Shortcuts"),
    ("patch_notes", "Patch Notes"),
]


def get_skins_help_text():
    """Cube Skin help page plus the exact formats Qt can decode on this computer."""
    base = load_help_text("cube_skins", HELP_SKINS)
    return base.rstrip() + "\n\nFORMATS DETECTED ON THIS COMPUTER\n----------------------------------\n" + skin_format_summary_text()


def build_shortcuts_help_text(keybinds=None):
    kb = dict(DEFAULT_KEYBINDS)
    if isinstance(keybinds, dict):
        kb.update(keybinds)

    rows = []
    for scope_key in KEYBIND_SCOPE_LABELS:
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

    def apply_tokens(self, tokens, frame_front="F", frame_top="U"):
        """Apply a list of (base, mod) tokens instantly (used by the Method Solver engine & Method Solver Mode)."""
        for b, m in tokens:
            axis, pred, cw_q, _ = self.move_spec(b, m, frame_front, frame_top)
            self.apply_move(axis, pred, cw_q)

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

@functools.lru_cache(maxsize=1024)
def hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return (200, 200, 200)

@functools.lru_cache(maxsize=64)
def cached_font(family, size, bold=False):
    """Shared QFont instances (creating fonts every frame is wasteful)."""
    return QFont(family, size, QFont.Weight.Bold if bold else QFont.Weight.Normal)


def snapshot_save_formats():
    """Snapshot formats Qt can actually write: list of (label, suffixes, qt_format_name). PNG is always first."""
    writable = set()
    try:
        for raw in QImageWriter.supportedImageFormats():
            writable.add(bytes(raw).decode("ascii", "ignore").strip().lower())
    except Exception:
        pass
    candidates = [
        ("PNG Image", ("png",), "PNG"),
        ("JPEG Image", ("jpg", "jpeg"), "JPG"),
        ("WebP Image", ("webp",), "WEBP"),
        ("TIFF Image", ("tif", "tiff"), "TIFF"),
        ("BMP Image", ("bmp",), "BMP"),
    ]
    out = [c for c in candidates if c[0] == "PNG Image" or c[1][0] in writable or c[2].lower() in writable]
    return out or [candidates[0]]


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
        "anim_skin_res": DEFAULT_ANIM_SKIN_RES,
        "anim_skin_fps": DEFAULT_ANIM_SKIN_FPS,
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
        "app_mode": DEFAULT_MODE,
        "play_tps": DEFAULT_TPS,
        "keybinds": dict(DEFAULT_KEYBINDS),
        "timer_solves": [],
        "timer_inspection": False,
        "timer_auto_scramble": True,
        "timer_decimals": 2,
        "timer_show_net": True,
        "timer_show_mini_3d": True,
        "output_visible": {k: True for k, _ in OUTPUT_META},
        "column_layouts": {},
        "columns_locked": False,
        "columns_migrated": False,
        "method": {
            "show_net": True,
            "pause_each_step": False,
            "first_face": "white",
            "allow_incompatible_override": False,
            "active_method_id": "cfop_full",
            "method_category_filter": "All",
            "custom_methods": [],
            "custom_alg_sets": {},
            "legacy_imported": False,
        },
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
            if not isinstance(loaded, dict):
                raise ValueError("settings file root must be a JSON object")
        except Exception:
            # Keep a copy of the unreadable file so saved solves are never silently overwritten.
            _quarantine_corrupt_file(path)
            return d
        try:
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
            def_theme = get_default_theme_name()
            if "theme" not in loaded:
                mode = loaded.get("active_mode", "dark")
                cand = loaded.get("dark_scheme" if mode == "dark" else "light_scheme", def_theme)
                d["theme"] = cand if cand in BUILTIN_SCHEMES else def_theme
            if d.get("theme") not in BUILTIN_SCHEMES:
                d["theme"] = def_theme
            if d.get("projection") not in ("iso", "persp"):
                d["projection"] = DEFAULT_PROJECTION
            if d.get("render_backend") not in ("auto", "opengl", "qpainter"):
                d["render_backend"] = "auto"
            if d.get("anim_skin_res") not in (256, 512, 768):
                d["anim_skin_res"] = DEFAULT_ANIM_SKIN_RES
            if d.get("anim_skin_fps") not in (24, 30, 60):
                d["anim_skin_fps"] = DEFAULT_ANIM_SKIN_FPS
            d["skins_paused"] = bool(d.get("skins_paused", False))
            d["show_ref_cube"] = bool(d.get("show_ref_cube", True))
            try:
                fsize = int(d.get("alg_font_size", DEFAULT_ALG_FONT))
            except Exception:
                fsize = DEFAULT_ALG_FONT
            prev_ver = str(loaded.get("settings_version", ""))
            if (not prev_ver or _version_tuple(prev_ver) < (7, 2)) and fsize == 12:
                fsize = DEFAULT_ALG_FONT
            # v9.4 targeted first-launch migration: reset animated skin playback preferences
            # to 256 px / 24 FPS and clear persisted skin paths while preserving user solves,
            # favorites, keybinds, theme, and algorithm library preferences.
            migrated_v94 = (not prev_ver) or (_version_tuple(prev_ver) < (9, 4))
            if migrated_v94:
                d["anim_skin_res"] = DEFAULT_ANIM_SKIN_RES
                d["anim_skin_fps"] = DEFAULT_ANIM_SKIN_FPS
                d["skins"] = default_settings_dict()["skins"]
            else:
                # Always start with clean WCA colors; never auto-load persisted face file paths.
                sk = d.get("skins")
                if not isinstance(sk, dict):
                    d["skins"] = default_settings_dict()["skins"]
                else:
                    faces_in = sk.get("faces") if isinstance(sk.get("faces"), dict) else {}
                    cleaned_faces = {}
                    for fkey in SKIN_FACE_ORDER:
                        fentry = faces_in.get(fkey) if isinstance(faces_in.get(fkey), dict) else {}
                        cleaned_faces[fkey] = {
                            "path": "",
                            "mode": fentry.get("mode", "Picture Cube") if fentry.get("mode") in ("Picture Cube", "Repeat Sticker") else "Picture Cube",
                            "gaps": fentry.get("gaps", "inherit") if fentry.get("gaps") in ("inherit", "gapped", "seamless") else "inherit",
                        }
                    d["skins"] = {
                        "global_gaps": sk.get("global_gaps", "gapped") if sk.get("global_gaps") in ("gapped", "seamless") else "gapped",
                        "crop_mode": sk.get("crop_mode", "crop") if sk.get("crop_mode") in ("crop", "stretch") else "crop",
                        "faces": cleaned_faces,
                    }
            d["settings_version"] = APP_VERSION
            d["alg_font_size"] = max(MIN_ALG_FONT, min(MAX_ALG_FONT, fsize))
            valid_modes = {m for m, _ in APP_MODES}
            if d.get("app_mode") not in valid_modes:
                d["app_mode"] = DEFAULT_MODE
            try:
                tps_val = float(d.get("play_tps", DEFAULT_TPS))
            except Exception:
                tps_val = DEFAULT_TPS
            d["play_tps"] = max(TPS_STEPS[0], min(TPS_STEPS[-1], tps_val))
            merged_kb = dict(DEFAULT_KEYBINDS)
            if isinstance(loaded.get("keybinds"), dict):
                for k_id in DEFAULT_KEYBINDS:
                    if k_id in loaded["keybinds"] and isinstance(loaded["keybinds"][k_id], str):
                        merged_kb[k_id] = loaded["keybinds"][k_id].strip()
            d["keybinds"] = merged_kb
            if not isinstance(d.get("method"), dict):
                d["method"] = default_settings_dict()["method"]
            if not isinstance(d.get("column_layouts"), dict):
                d["column_layouts"] = {}
            d["columns_locked"] = bool(d.get("columns_locked", False))
            d["columns_migrated"] = bool(d.get("columns_migrated", False))
            if not isinstance(d.get("timer_solves"), list):
                d["timer_solves"] = []
            d["timer_inspection"] = bool(d.get("timer_inspection", False))
            d["timer_auto_scramble"] = bool(d.get("timer_auto_scramble", True))
            d["timer_decimals"] = 3 if d.get("timer_decimals") == 3 else 2
            d["timer_show_net"] = bool(d.get("timer_show_net", True))
            d["timer_show_mini_3d"] = bool(d.get("timer_show_mini_3d", True))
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
            for _key, _lo, _hi, _dflt in (
                ("view_angle_deg", 0.0, 360.0, DEFAULT_VIEW_ELEV),
                ("view_yaw_deg", -180.0, 180.0, DEFAULT_VIEW_YAW),
            ):
                try:
                    _val = float(d.get(_key, _dflt))
                    d[_key] = _val if _lo <= _val <= _hi else _dflt
                except (TypeError, ValueError):
                    d[_key] = _dflt
            if migrated_v94:
                save_settings_file(d, path)
        except Exception:
            pass
    return d

def _quarantine_corrupt_file(path):
    """Copy an unparseable file to '<path>.corrupt-<timestamp>' (best effort)."""
    try:
        shutil.copy2(path, f"{path}.corrupt-{time.strftime('%Y%m%d-%H%M%S')}")
    except Exception:
        pass


def _atomic_write(path, write_fn, newline=None):
    """Write via a temp file in the same folder, then os.replace() so a crash can never leave a
    half-written file. write_fn(f) receives the open text file handle."""
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    tmp = f"{path}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline=newline) as f:
            write_fn(f)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
        try:
            os.replace(tmp, path)
        except OSError:
            # Some Windows setups (antivirus / indexers) briefly lock the target: fall back to a direct write.
            with open(path, "w", encoding="utf-8", newline=newline) as f:
                write_fn(f)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def save_settings_file(settings, path=SETTINGS_FILE):
    try:
        _atomic_write(path, lambda f: json.dump(settings, f, indent=2))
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
            if isinstance(data, dict) and ("custom" in data or "user_basics" in data):
                return True, list(data.get("custom", [])), list(data.get("user_basics", [])), ""
            if isinstance(data, list):
                for d in data:
                    if isinstance(d, dict) and "name" in d and "alg" in d:
                        entry = {"name": d["name"], "alg": d["alg"]}
                        (basics_out if d.get("category") == "Basics" else custom_out).append(entry)
                return True, custom_out, basics_out, ""
            return False, [], [], (
                "Unrecognised JSON structure: expected an object with 'custom' / 'user_basics' lists "
                "or a list of {name, alg} entries."
            )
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
    try:
        if ext == ".json":
            _atomic_write(
                path,
                lambda f: json.dump({"custom": custom_algs, "user_basics": user_basics}, f, indent=2),
            )
        elif ext == ".csv":
            def _write_csv(f):
                w = csv.writer(f)
                w.writerow(["Category", "Name", "Algorithm"])
                for item in custom_algs:
                    w.writerow(["Custom", item["name"], item["alg"].replace("\n", "\\n")])
                for item in user_basics:
                    w.writerow(["Basics", item["name"], item["alg"].replace("\n", "\\n")])
            _atomic_write(path, _write_csv, newline="")
        elif ext in (".txt", ".md"):
            chunks = []
            prefix = "## " if ext == ".md" else "# "
            for item in custom_algs:
                chunks.append(f"{prefix}[Custom] {item['name']}\n{item['alg']}")
            for item in user_basics:
                chunks.append(f"{prefix}[Basics] {item['name']}\n{item['alg']}")
            payload = "\n---\n".join(chunks) + ("\n" if chunks else "")
            _atomic_write(path, lambda f: f.write(payload))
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
# Timer / Stopwatch WCA Formatting, Statistics & Session Export
# ==============================================================================

def format_timer_ms(ms, decimals=2, penalty=0):
    """Format a solve duration in ms with optional +2 (2000) or DNF (-1) penalty."""
    if penalty == -1:
        return "DNF"
    total_ms = max(0, int(round(ms))) + (2000 if penalty == 2000 else 0)
    sec = total_ms / 1000.0
    if sec >= 60.0:
        mins = int(sec // 60)
        rem = sec - mins * 60.0
        if decimals == 3:
            body = f"{mins}:{rem:06.3f}"
        else:
            body = f"{mins}:{rem:05.2f}"
    else:
        body = f"{sec:.3f}" if decimals == 3 else f"{sec:.2f}"
    return body + ("+" if penalty == 2000 else "")


def _effective_solve_ms(solve):
    pen = int(solve.get("penalty", 0))
    if pen == -1:
        return None  # DNF
    return max(0, int(solve.get("time_ms", 0))) + (2000 if pen == 2000 else 0)


def _wca_trimmed_average(window):
    """Compute WCA trimmed average (drops best 1 and worst 1 for Ao5/Ao12). Returns ms or None (DNF)."""
    n = len(window)
    if n < 3:
        return None
    eff = [_effective_solve_ms(s) for s in window]
    dnf_count = sum(1 for v in eff if v is None)
    trim = max(1, int(round(n * 0.05)))
    if dnf_count > trim:
        return None  # DNF average
    # Replace DNFs with +inf so they sort to the high end and get trimmed
    sortable = [float("inf") if v is None else float(v) for v in eff]
    sortable.sort()
    middle = sortable[trim: n - trim]
    if not middle or any(v == float("inf") for v in middle):
        return None
    return sum(middle) / len(middle)


def compute_timer_stats(solves):
    """Return dict with count, valid_count, best, worst, mean, ao5, ao12 (ms floats or None/'DNF')."""
    n = len(solves)
    valid = [v for v in (_effective_solve_ms(s) for s in solves) if v is not None]
    best = min(valid) if valid else None
    worst = max(valid) if valid else None
    mean = (sum(valid) / len(valid)) if valid else None

    ao5 = "N/A"
    if n >= 5:
        avg = _wca_trimmed_average(solves[-5:])
        ao5 = "DNF" if avg is None else avg

    ao12 = "N/A"
    if n >= 12:
        avg = _wca_trimmed_average(solves[-12:])
        ao12 = "DNF" if avg is None else avg

    return {
        "count": n,
        "valid_count": len(valid),
        "best": best,
        "worst": worst,
        "mean": mean,
        "ao5": ao5,
        "ao12": ao12,
    }


def export_timer_session(path, solves, fmt="json"):
    """Export Timer Mode session to csTimer-compatible JSON or CSV."""
    fmt = (fmt or "json").lower()
    if fmt == "csv":
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["#", "Time", "Time_ms", "Penalty", "Puzzle", "Scramble", "Comment", "Timestamp"])
            for i, s in enumerate(solves, start=1):
                pen = int(s.get("penalty", 0))
                pen_lbl = "DNF" if pen == -1 else ("+2" if pen == 2000 else "")
                writer.writerow([
                    i,
                    format_timer_ms(s.get("time_ms", 0), decimals=3, penalty=pen),
                    int(s.get("time_ms", 0)),
                    pen_lbl,
                    s.get("puzzle", "3x3x3"),
                    str(s.get("scramble", "")).replace("\n", " "),
                    s.get("comment", ""),
                    s.get("timestamp", ""),
                ])
        return

    # csTimer-compatible JSON format: {"session1": [ [[penalty, ms], scramble, comment, unix_sec], ... ]}
    sess = []
    for s in solves:
        pen = int(s.get("penalty", 0))
        ms = max(0, int(s.get("time_ms", 0)))
        scr = str(s.get("scramble", "")).replace("\n", " ").strip()
        comment = str(s.get("comment", "")).strip()
        ts = int(s.get("unix_ts", time.time()))
        sess.append([[pen, ms], scr, comment, ts])
    payload = {
        "session1": sess,
        "properties": {"exportedBy": f"RubiksCubeTool v{APP_VERSION}"},
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


# ==============================================================================
# SECTION 3B: cube_method (3x3x3 Method Solver Engine — merged from Method Solver v1.2)
# UI-agnostic — zero Qt imports. Uses the shared NxNCubeState, FACE_DEFS and math helpers above.
# ==============================================================================

# First-face orientation options relative to standard WCA scramble orientation (U=White, F=Green)
# Bottom-first methods place chosen color on D; top-first methods (e.g. Don Taylor 1980) place it on U!
DEFAULT_FIRST_FACE = "white"
FIRST_FACE_OPTIONS = [
    ("white",  "White (D)",                "x2"),
    ("yellow", "Yellow (D — WCA Default)", ""),
    ("green",  "Green (D)",                "x'"),
    ("blue",   "Blue (D)",                 "x"),
    ("red",    "Red (D)",                  "z"),
    ("orange", "Orange (D)",               "z'"),
    ("auto",   "Auto (Best / Color Neutral)", None),
]
FIRST_FACE_MAP = {k: (lbl, rot) for k, lbl, rot in FIRST_FACE_OPTIONS}
FIRST_FACE_TOP_MAP = {
    "white":  ("White (U — Top First)",  ""),
    "yellow": ("Yellow (U — Top First)", "x2"),
    "green":  ("Green (U — Top First)",  "x"),
    "blue":   ("Blue (U — Top First)",   "x'"),
    "red":    ("Red (U — Top First)",    "z'"),
    "orange": ("Orange (U — Top First)", "z"),
}
FIRST_FACE_COLORS = ["white", "yellow", "green", "blue", "red", "orange"]

# 3x3x3 move grammar for the Method Solver (Rw is normalised to r; numbered big-cube turns are rejected)
MOVE_PAT = r"(?:[RLUDFB]w?|[rludfb]|[MESxyz])(?:2'?|['’])?"
MOVE_REGEX = re.compile(r"([RLUDFB]w?|[rludfb]|[MESxyz])(2'?|['’])?")
MOVE_GROUP_REGEX = re.compile(rf"(?:{MOVE_PAT})+")


def build_builtin_alg_sets():
    """Return dict[set_id -> dict(name, category, stage_hints, locked, algs=[(name, alg), ...])]."""
    sets = {}

    def _add(sid, name, category, hints, algs):
        sets[sid] = {
            "id": sid,
            "name": name,
            "category": category,
            "stage_hints": list(hints),
            "locked": True,
            "algs": [(str(n), str(a)) for n, a in algs],
        }

    # --- Basics / Beginner LBL ---
    _add("basics_triggers", "Basics: Core Triggers", "Basics", ["fl_corners", "f2l", "oll", "oll_eo", "ocll"], [
        ("Sexy Move", "R U R' U'"),
        ("Inverse Sexy", "U R U' R'"),
        ("Left Sexy", "L' U' L U"),
        ("Sledgehammer", "R' F R F'"),
        ("Hedgeslammer", "F R' F' R"),
        ("Sune", "R U R' U R U2 R'"),
        ("Anti-Sune", "R U2 R' U' R U' R'"),
        ("Niklas", "U R U' L' U R' U' L"),
    ])

    _add("lbl_fl_corners", "Beginner: First Layer Corners", "Beginner", ["fl_corners"], [
        ("Insert Right", "R U R'"),
        ("Insert Front", "U R U' R'"),
        ("Top Sticker Up", "R U2 R' U' R U R'"),
        ("Twist In-Slot CW", "R U R' U' R U R'"),
        ("Twist In-Slot CCW", "R U' R' U R U' R'"),
    ])

    _add("lbl_ml_edges", "Beginner: Middle Layer Edges", "Beginner", ["ml_edges"], [
        ("Insert Right (UF -> FR)", "U R U' R' U' F' U F"),
        ("Insert Left (UF -> FL)", "U' L' U L U F U' F'"),
    ])

    _add("lbl_ll_eo", "Beginner: Last Layer Cross (EO)", "Beginner", ["oll_eo", "oll"], [
        ("Line (F R U R' U' F')", "F R U R' U' F'"),
        ("L-Shape (f R U R' U' f')", "f R U R' U' f'"),
    ])

    _add("lbl_ll_ocll", "Beginner: Orient Corners (Sune Only)", "Beginner", ["ocll", "oll"], [
        ("Sune", "R U R' U R U2 R'"),
        ("Anti-Sune", "R U2 R' U' R U' R'"),
    ])

    _add("lbl_ll_cpll", "Beginner: Permute Corners (2-Look)", "Beginner", ["cpll", "pll"], [
        ("Adjacent Swap (Jb)", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("Diagonal Swap (Y)", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
        ("Niklas 3-Cycle", "U R U' L' U R' U' L"),
    ])

    _add("lbl_ll_epll", "Beginner: Permute Edges (Ua / Ub / H / Z)", "Beginner", ["epll", "pll"], [
        ("Ua Perm", "R U' R U R U R U' R' U' R2"),
        ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
        ("H Perm", "M2 U M2 U2 M2 U M2"),
        ("Z Perm", "M' U M2 U M2 U M' U2 M2"),
    ])

    # --- CFOP 2-Look OLL ---
    _add("cfop_2look_oll", "CFOP: 2-Look OLL (10 Algs)", "CFOP", ["oll", "oll_eo", "ocll"], [
        ("2-Look: Line (OLL 45)", "F R U R' U' F'"),
        ("2-Look: L-Shape (OLL 44)", "f R U R' U' f'"),
        ("2-Look: Dot (OLL 2)", "F R U R' U' F' f R U R' U' f'"),
        ("OLL 27 — Sune", "R U R' U R U2 R'"),
        ("OLL 26 — Anti-Sune", "R U2 R' U' R U' R'"),
        ("OLL 21 — H (Double Sune)", "R U2 R' U' R U R' U' R U' R'"),
        ("OLL 22 — Pi (Bruno)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("OLL 25 — L (Bowtie)", "F' r U R' U' r' F R"),
        ("OLL 24 — T (Chameleon)", "r U R' U' r' F R F'"),
        ("OLL 23 — U (Headlights)", "R2 D R' U2 R D' R' U2 R'"),
    ])

    # --- CFOP Full 57 OLL ---
    _add("cfop_full_oll", "CFOP: Full OLL (57 Algs)", "CFOP", ["oll"], [
        ("OLL 1 — Runway", "R U2 R2 F R F' U2 R' F R F'"),
        ("OLL 2 — Zamboni", "F R U R' U' F' f R U R' U' f'"),
        ("OLL 3 — Anti-Mouse", "f R U R' U' f' U' F R U R' U' F'"),
        ("OLL 4 — Mouse", "f R U R' U' f' U F R U R' U' F'"),
        ("OLL 5 — Lefty Square", "l' U2 L U L' U l"),
        ("OLL 6 — Righty Square", "r U2 R' U' R U' r'"),
        ("OLL 7 — Wide Sune", "r U R' U R U2 r'"),
        ("OLL 8 — Left Wide Sune", "l' U' L U' L' U2 l"),
        ("OLL 9 — Kite", "R U R' U' R' F R2 U R' U' F'"),
        ("OLL 10 — Anti-Kite", "R U R' U R' F R F' R U2 R'"),
        ("OLL 11 — Downstairs", "r U R' U R' F R F' R U2 r'"),
        ("OLL 12 — Upstairs", "M' R' U' R U' R' U2 R U' M"),
        ("OLL 13 — Gun", "r U' r' U' r U r' F' U F"),
        ("OLL 14 — Anti-Gun", "R' F R U R' F' R F U' F'"),
        ("OLL 15 — Squeegee", "r' U' r R' U' R U r' U r"),
        ("OLL 16 — Anti-Squeegee", "r U r' R U R' U' r U' r'"),
        ("OLL 17 — Slash", "R U R' U R' F R F' U2 R' F R F'"),
        ("OLL 18 — Crown", "r U R' U R U2 r2 U' R U' R' U2 r"),
        ("OLL 19 — Bunny", "M U R U R' U' M' R' F R F'"),
        ("OLL 20 — X-Checkers", "r U R' U' M2 U R U' R' U' M'"),
        ("OLL 21 — H (Double Sune)", "R U2 R' U' R U R' U' R U' R'"),
        ("OLL 22 — Pi (Bruno)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("OLL 23 — U (Headlights)", "R2 D R' U2 R D' R' U2 R'"),
        ("OLL 24 — T (Chameleon)", "r U R' U' r' F R F'"),
        ("OLL 25 — L (Bowtie)", "F' r U R' U' r' F R"),
        ("OLL 26 — Anti-Sune", "R U2 R' U' R U' R'"),
        ("OLL 27 — Sune", "R U R' U R U2 R'"),
        ("OLL 28 — Stealth", "r U R' U' M U R U' R'"),
        ("OLL 29 — Awkward 1", "M U R U R' U' R' F R F' M'"),
        ("OLL 30 — Awkward 2", "F U R U2 R' U' R U2 R' U' F'"),
        ("OLL 31 — Couch", "R' U' F U R U' R' F' R"),
        ("OLL 32 — Anti-Couch", "S R U R' U' R' F R f'"),
        ("OLL 33 — T Key", "R U R' U' R' F R F'"),
        ("OLL 34 — C City", "R U R2 U' R' F R U R U' F'"),
        ("OLL 35 — Fish Salad", "R U2 R2 F R F' R U2 R'"),
        ("OLL 36 — W Sea Weed", "L' U' L U' L' U L U L F' L' F"),
        ("OLL 37 — Mounted Fish", "F R' F' R U R U' R'"),
        ("OLL 38 — W Mario", "R U R' U R U' R' U' R' F R F'"),
        ("OLL 39 — Fung", "L F' L' U' L U F U' L'"),
        ("OLL 40 — Anti-Fung", "R' F R U R' U' F' U R"),
        ("OLL 41 — Awkward 3", "R U R' U R U2 R' F R U R' U' F'"),
        ("OLL 42 — Awkward 4", "R' U' R U' R' U2 R F R U R' U' F'"),
        ("OLL 43 — Anti-P", "f' L' U' L U f"),
        ("OLL 44 — P Shape", "f R U R' U' f'"),
        ("OLL 45 — T Suit Up", "F R U R' U' F'"),
        ("OLL 46 — C Seesaw", "R' U' R' F R F' U R"),
        ("OLL 47 — Anti-Breakneck", "F' L' U' L U L' U' L U F"),
        ("OLL 48 — Breakneck", "F R U R' U' R U R' U' F'"),
        ("OLL 49 — Right Squeezy", "r U' r2 U r2 U r2 U' r"),
        ("OLL 50 — Left Squeezy", "r' U r2 U' r2 U' r2 U r'"),
        ("OLL 51 — Bottlecap", "f R U R' U' R U R' U' f'"),
        ("OLL 52 — Rice Cooker", "R' F' U' F U' R U R' U R"),
        ("OLL 53 — Frying Pan", "r' U' R U' R' U R U' R' U2 r"),
        ("OLL 54 — Anti-Frying Pan", "r U R' U R U' R' U R U2 r'"),
        ("OLL 55 — Highway", "R U2 R2 U' R U' R' U2 F R F'"),
        ("OLL 56 — Streetlights", "r' U' r U' R' U R U' R' U R r' U r"),
        ("OLL 57 — Mummy (H-EO)", "R U R' U' M' U R U' r'"),
    ])

    # --- CFOP 2-Look PLL ---
    _add("cfop_2look_pll", "CFOP: 2-Look PLL (6 Algs)", "CFOP", ["pll", "cpll", "epll"], [
        ("Adjacent Corners (Jb)", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("Diagonal Corners (Y)", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
        ("Ua Perm", "R U' R U R U R U' R' U' R2"),
        ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
        ("H Perm", "M2 U M2 U2 M2 U M2"),
        ("Z Perm", "M' U M2 U M2 U M' U2 M2"),
    ])

    # --- CFOP Full 21 PLL (5 Cuber Sets from v91b) ---
    pll_sets_raw = {
        "cfop_pll_standard": ("CFOP: Full PLL — Standard (21)", [
            ("T Perm", "R U R' U' R' F R2 U' R' U' R U R' F'"),
            ("Y Perm", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
            ("Ua Perm", "R U' R U R U R U' R' U' R2"),
            ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
            ("H Perm", "M2 U M2 U2 M2 U M2"),
            ("Z Perm", "M' U M2 U M2 U M' U2 M2"),
            ("Aa Perm", "x R' U R' D2 R U' R' D2 R2 x'"),
            ("Ab Perm", "x R2 D2 R U R' D2 R U' R x'"),
            ("F Perm", "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R"),
            ("Ja Perm", "x R2 F R F' R U2 r' U r U2 x'"),
            ("Jb Perm", "R U R' F' R U R' U' R' F R2 U' R'"),
            ("Ra Perm", "R U' R' U' R U R D R' U' R D' R' U2 R'"),
            ("Rb Perm", "R' U2 R U2 R' F R U R' U' R' F' R2"),
            ("Ga Perm", "R2 U R' U R' U' R U' R2 U' D R' U R D'"),
            ("Gb Perm", "R' U' R U D' R2 U R' U R U' R U' R2 D"),
            ("Gc Perm", "R2 U' R U' R U R' U R2 U D' R U' R' D"),
            ("Gd Perm", "R U R' U' D R2 U' R U' R' U R' U R2 D'"),
            ("E Perm", "x' R U' R' D R U R' D' R U R' D R U' R' D' x"),
            ("Na Perm", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'"),
            ("Nb Perm", "R' U R U' R' F' U' F R U R' F R' F' R U' R"),
            ("V Perm", "R' U R' U' R D' R' D R' U D' R2 U' R2 D R2"),
        ]),
        "cfop_pll_jperm": ("CFOP: Full PLL — J Perm (21)", [
            ("T Perm", "R U R' U' R' F R2 U' R' U' R U R' F'"),
            ("Y Perm", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
            ("Ua Perm", "R U' R U R U R U' R' U' R2"),
            ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
            ("H Perm", "M2 U' M2 U2 M2 U' M2"),
            ("Z Perm", "M' U' M2 U' M2 U' M' U2 M2"),
            ("Aa Perm", "l' U R' D2 R U' R' D2 R2"),
            ("Ab Perm", "x R2 D2 R U R' D2 R U' R x'"),
            ("F Perm", "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R"),
            ("Ja Perm", "x R2 F R F' R U2 r' U r U2 x'"),
            ("Jb Perm", "R U R' F' R U R' U' R' F R2 U' R'"),
            ("Ra Perm", "R U' R2 D' R U R' D R U' R U' R' U R U R'"),
            ("Rb Perm", "R' U2 R U2 R' F R U R' U' R' F' R2"),
            ("Ga Perm", "R2 U R' U R' U' R U' R2 U' D R' U R D'"),
            ("Gb Perm", "R' U' R U D' R2 U R' U R U' R U' R2 D"),
            ("Gc Perm", "R2 U' R U' R U R' U R2 U D' R U' R' D"),
            ("Gd Perm", "R U R' U' D R2 U' R U' R' U R' U R2 D'"),
            ("E Perm", "x' R U' R' D R U R' D' R U R' D R U' R' D' x"),
            ("Na Perm", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'"),
            ("Nb Perm", "R' U R U' R' F' U' F R U R' F R' F' R U' R"),
            ("V Perm", "R' U R' U' R D' R' D R' U D' R2 U' R2 D R2"),
        ]),
        "cfop_pll_cubesills": ("CFOP: Full PLL — CubeSkills (21)", [
            ("T Perm", "R U R' U' R' F R2 U' R' U' R U R' F'"),
            ("Y Perm", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
            ("Ua Perm", "R U' R U R U R U' R' U' R2"),
            ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
            ("H Perm", "M2 U M2 U2 M2 U M2"),
            ("Z Perm", "M' U M2 U M2 U M' U2 M2"),
            ("Aa Perm", "x R' U R' D2 R U' R' D2 R2 x'"),
            ("Ab Perm", "x R2 D2 R U R' D2 R U' R x'"),
            ("F Perm", "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R"),
            ("Ja Perm", "R' U L' U2 R U' R' U2 R L"),
            ("Jb Perm", "R U R' F' R U R' U' R' F R2 U' R'"),
            ("Ra Perm", "R U' R' U' R U R D R' U' R D' R' U2 R'"),
            ("Rb Perm", "R' U2 R U2 R' F R U R' U' R' F' R2"),
            ("Ga Perm", "R2 u R' U R' U' R u' R2 y' R' U R"),
            ("Gb Perm", "F' U' F R2 u R' U R U' R u' R2"),
            ("Gc Perm", "R2 U' R U' R U R' U R2 D' U R U' R' D"),
            ("Gd Perm", "R U R' y' R2 u' R U' R' U R' u R2"),
            ("E Perm", "x' R U' R' D R U R' D' R U R' D R U' R' D' x"),
            ("Na Perm", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'"),
            ("Nb Perm", "R' U L' U2 R U' L R' U L' U2 R U' L"),
            ("V Perm", "R' U R' U' y R' F' R2 U' R' U R' F R F"),
        ]),
    }
    for sid, (sname, salgs) in pll_sets_raw.items():
        _add(sid, sname, "CFOP", ["pll"], salgs)

    # --- Roux Sets ---
    _add("roux_2look_cmll", "Roux: 2-Look CMLL (9 Algs)", "Roux", ["cmll"], [
        ("1. Sune (OCLL)", "R U R' U R U2 R'"),
        ("2. Anti-Sune (OCLL)", "R U2 R' U' R U' R'"),
        ("3. H / Double Sune (OCLL)", "R U R' U R U' R' U R U2 R'"),
        ("4. Pi / Bruno (OCLL)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("5. U / Headlights (OCLL)", "R2 D R' U2 R D' R' U2 R'"),
        ("6. T / Chameleon (OCLL)", "r U R' U' r' F R F'"),
        ("7. L / Bowtie (OCLL)", "F' r U R' U' r' F R"),
        ("8. Adjacent Corner Swap (Jb)", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("9. Diagonal Corner Swap (Y)", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
    ])

    _add("roux_full_cmll_kian", "Roux: Full CMLL — Kian Mansour (42)", "Roux", ["cmll"], [
        ("O1 (Adjacent Swap)", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("O2 (Diagonal Swap)", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
        ("H1 (Columns)", "R U2 R' U' R U R' U' R U' R'"),
        ("H2 (Rows)", "F R U R' U' R U R' U' R U R' U' F'"),
        ("H3 (Right Bar)", "R U R' U R U L' U R' U' L"),
        ("H4 (Back Bar)", "R U2 R2 F R F' U2 R' F R F'"),
        ("Pi1 (Right Bar)", "r U' r2 U r2 U r2 U' r"),
        ("Pi2 (Backslash)", "R' F R U F U' R U R' U' F'"),
        ("Pi3 (X-Checker)", "R U2 R' U2 R' F R2 U R' U' F'"),
        ("Pi4 (Forward Slash)", "F R' F' R U2 R U' R' U R U2 R'"),
        ("Pi5 (Columns)", "R' F' U' F U' R U R' U R"),
        ("Pi6 (Left Bar)", "L' U R U' L U' R' U' R U' R'"),
        ("U1 (Forward Slash)", "R2 D R' U2 R D' R' U2 R'"),
        ("U2 (Backslash)", "R2 D' R U2 R' D R U2 R"),
        ("U3 (Front Row)", "R' U' F' U F R"),
        ("U4 (Rows)", "R U R' U R U2 R2 U' R U' R' U2 R"),
        ("U5 (X-Checker)", "F R2 D R' U R D' R2 U' F'"),
        ("U6 (Back Row)", "F R U' R' U R U R' U R U' R' F'"),
        ("T1 (Left Bar)", "r U R' U' r' F R F'"),
        ("T2 (Right Bar)", "l' U' L U l F' L' F"),
        ("T3 (Rows)", "r' U r U2 R2 F R F' R"),
        ("T4 (Front Row)", "R U2 R' U' R U' R2 U2 R U R' U R"),
        ("T5 (Back Row)", "R' U R2 D r' U2 r D' R2 U' R"),
        ("T6 (Columns)", "F R U R' U' R U' R' U' R U R' F'"),
        ("S1 (Left Bar)", "R U R' U R U2 R'"),
        ("S2 (X-Checker)", "R U R' U R2 D R' U2 R D' R2"),
        ("S3 (Forward Slash)", "F R' F' R U2 R U2 R'"),
        ("S4 (Columns)", "R2 D' R U' R' D R U' R U R' U R"),
        ("S5 (Right Bar)", "r U' r' U' r U r' F' U F"),
        ("S6 (Backslash)", "R U R' F' R U R' U R U2 R' F R U' R'"),
        ("AS1 (Right Bar)", "R' U' R U' R' U2 R"),
        ("AS2 (Columns)", "R U2 R' U2 R' F R F'"),
        ("AS3 (Backslash)", "R2 D R' U R D' R' U R' U' R U' R'"),
        ("AS4 (X-Checker)", "R U2 R' F R' F' R U' R U' R'"),
        ("AS5 (Forward Slash)", "L' U R U' L U R'"),
        ("AS6 (Left Bar)", "F' r U R' U' r' F R U' R U2 R' U' R U' R'"),
        ("L1 (Best / Pure)", "F R' F' r U R U' r'"),
        ("L2 (Good)", "F R U' R' U' R U2 R' U' F'"),
        ("L3 (Pure Diagonal)", "R U2 R D R' U2 R D' R2"),
        ("L4 (Front Comm)", "R' U2 R' D' R U2 R' D R2"),
        ("L5 (Back Comm)", "r U2 R2 F R F' R U2 r'"),
        ("L6 (Diagonal)", "R U R' U R U' R' U R U' R' U R U2 R'"),
    ])

    _add("roux_lse", "Roux: LSE Essentials (10 Algs)", "Roux", ["roux_lse"], [
        ("EO: Arrow (3U + 1D)", "M' U M'"),
        ("EO: Good Arrow", "M' U' M"),
        ("EO: 2-Flip Opposite", "M' U M' U2 M' U M'"),
        ("EO: 2-Flip Adjacent", "M' U M U' M' U M'"),
        ("EO: 4-Flip (All U Bad)", "M' U2 M' U2 M' U M'"),
        ("EO: 6-Flip (All Bad)", "R U' r' U' M' U r U r'"),
        ("4b: UL/UR Top Pair", "U2 M2 U2"),
        ("4c: 3-Cycle", "M' U2 M U2"),
        ("4c: Opposite Bars", "U2 M2 U2 M2"),
        ("4c: Dots / 4-Edge Swap", "E2 M E2 M'"),
    ])

    # --- ZZ Sets ---
    _add("zz_ocll", "ZZ: OCLL (7 Algs)", "ZZ", ["ocll", "oll"], [
        ("OCLL: Sune", "R U R' U R U2 R'"),
        ("OCLL: Anti-Sune", "R U2 R' U' R U' R'"),
        ("OCLL: H (Double Sune)", "R U R' U R U' R' U R U2 R'"),
        ("OCLL: Pi (Bruno)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("OCLL: U (Headlights)", "R2 D' R U2 R' D R U2 R"),
        ("OCLL: T (Chameleon)", "r U R' U' r' F R F'"),
        ("OCLL: L (Bowtie)", "F' r U R' U' r' F R"),
    ])

    _add("zz_epll", "ZZ: EPLL (4 Algs)", "ZZ", ["epll", "pll"], [
        ("EPLL: Ua Perm", "R U' R U R U R U' R' U' R2"),
        ("EPLL: Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
        ("EPLL: H Perm", "M2 U M2 U2 M2 U M2"),
        ("EPLL: Z Perm", "M2 U M2 U M' U2 M2 U2 M' U2"),
    ])

    _add("zz_coll_phil", "ZZ: Full COLL — Phil Yu (40 Algs)", "ZZ", ["coll", "cmll"], [
        ("H1 (Columns)", "R U2 R' U' R U R' U' R U' R'"),
        ("H2 (Rows)", "F R U R' U' R U R' U' R U R' U' F'"),
        ("H3 (Right Bar)", "R U R' U R U L' U R' U' L"),
        ("H4 (Back Bar)", "F R U' R' U R U2 R' U' R U R' U' F'"),
        ("Pi1 (Right Bar)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("Pi2 (Backslash)", "R' U' F' R U R' U' R' F R2 U2 R' U2 R"),
        ("Pi3 (X-Checker)", "R U R' U' R' F R2 U R' U' R U R' U' F'"),
        ("Pi4 (Forward Slash)", "F U R U' R' U R U' R2 F' R U R U' R'"),
        ("Pi5 (Columns)", "R U D' R U R' D R2 U' R' U' R2 U2 R"),
        ("Pi6 (Left Bar)", "R U R' U F' R U2 R' U2 R' F R"),
        ("U1 (Forward Slash)", "R2 D R' U2 R D' R' U2 R'"),
        ("U2 (Backslash)", "R2 D' R U2 R' D R U2 R"),
        ("U3 (Front Row)", "R2 D' R U R' D R U R U' R' U' R"),
        ("U4 (Rows)", "R U R' U R U2 R2 U' R U' R' U2 R"),
        ("U5 (X-Checker)", "R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R"),
        ("U6 (Back Row)", "F R U' R' U R U R' U R U' R' F'"),
        ("T1 (Left Bar)", "R U R D R' U' R D' R2"),
        ("T2 (Right Bar)", "R' U' R' D' R U R' D R2"),
        ("T3 (Rows)", "L U' L' U2 L R U' L' U R'"),
        ("T4 (Front Row)", "R' U2 R U R' U R2 U2 R' U' R U' R'"),
        ("T5 (Back Row)", "R' U R2 D r' U2 r D' R2 U' R"),
        ("T6 (Columns)", "F R U R' U' R U' R' U' R U R' F'"),
        ("L1 (Pure)", "F R' F' r U R U' r'"),
        ("L2 (Good)", "F R U' R' U' R U2 R' U' F'"),
        ("L3 (Pure Diagonal)", "R U2 R D R' U2 R D' R2"),
        ("L4 (Front Comm)", "R' U2 R' D' R U2 R' D R2"),
        ("L5 (Back Comm)", "r U2 R2 F R F' R U2 r'"),
        ("L6 (Diagonal)", "R U R' U R U' R' U R U' R' U R U2 R'"),
        ("S1 (Left Bar)", "R U R' U R U2 R'"),
        ("S2 (X-Checker)", "R U R' U R2 D R' U2 R D' R2"),
        ("S3 (Forward Slash)", "f R' F' R U2 R U2 R' U2 S'"),
        ("S4 (Columns)", "R2 D' R U' R' D R U' R U R' U R"),
        ("S5 (Right Bar)", "R U' L' U R' U' L"),
        ("S6 (Backslash)", "R U R' F' R U R' U R U2 R' F R U' R'"),
        ("AS1 (Right Bar)", "R' U' R U' R' U2 R"),
        ("AS2 (Columns)", "R U2 R' U' F' R U R' U' R' F R2 U' R'"),
        ("AS3 (Backslash)", "R2 D R' U R D' R' U R' U' R U' R'"),
        ("AS4 (X-Checker)", "R U' R' U2 R U' R' U2 R' D' R U R' D R"),
        ("AS5 (Forward Slash)", "L' U R U' L U R'"),
        ("AS6 (Left Bar)", "F' r U R' U' r' F R U' R U2 R' U' R U' R'"),
    ])

    _add("zz_zbll_starter", "ZZ: ZBLL Starter Subset (20 Algs)", "ZZ", ["zbll", "pll"], [
        ("H-ZBLL 1", "R U R' U R U' R' U R U2 R'"),
        ("H-ZBLL 2", "R U2 R' U' R U R' U' R U' R'"),
        ("H-ZBLL 3", "R' U' R U' R' U R U' R' U2 R"),
        ("H-ZBLL 4", "F R U R' U' R U R' U' R U R' U' F'"),
        ("H-ZBLL 5", "R U R' U R U L' U R' U' L"),
        ("T-ZBLL 1", "R U2 R' U' R U' R2 U2 R U R' U R"),
        ("T-ZBLL 2", "R' U2 R U R' U R2 U2 R' U' R U' R'"),
        ("T-ZBLL 3", "r U R' U' r' F R F'"),
        ("T-ZBLL 4", "R' U R2 D r' U2 r D' R2 U' R"),
        ("T-ZBLL 5", "R' U R U2 R' L' U R U' L"),
        ("U-ZBLL 1", "R' U' R U' R' U2 R2 U R' U R U2 R'"),
        ("U-ZBLL 2", "R U R' U R U2 R2 U' R U' R' U2 R"),
        ("U-ZBLL 3", "R2 D R' U2 R D' R' U2 R'"),
        ("U-ZBLL 4", "R2 D' R U2 R' D R U2 R"),
        ("U-ZBLL 5", "R' U2 R F U' R' U' R U F'"),
        ("L-ZBLL 1", "R U R' U R U' R' U R U' R' U R U2 R'"),
        ("L-ZBLL 2", "R U2 R' U' R U' R' U2 R U R' U R U2 R'"),
        ("L-ZBLL 3", "F' r U R' U' r' F R"),
        ("L-ZBLL 4", "R U2 R D R' U2 R D' R2"),
        ("L-ZBLL 5", "R' U2 R' D' R U2 R' D R2"),
    ])

    # --- Classic: Don Taylor (1980, "Mastering Rubik's Cube") ---
    _add("dt1980_u_corners", "Don Taylor (1980): Top Layer Corners", "Classic", ["u_fl_corners"], [
        ("Case A (Front Sticker -> UFR)", "F D F'"),
        ("Case B (Right Sticker -> UFR)", "R' D' R"),
        ("Case C (Down Sticker -> UFR)", "R' D R D2 R' D' R"),
        ("Extract UFR -> DFR", "R' D R"),
    ])

    _add("dt1980_ml_edges_fl", "Don Taylor (1980): Middle Layer Edges (FL Slot)", "Classic", ["ml_edges"], [
        ("Case A (UB -> FL) / Extract", "F U2 R U R' U2 F'"),
        ("Case B (UB -> FL Flipped)", "F U2 R U' R' U2 F'"),
    ])

    _add("dt1980_ll_cpos", "Don Taylor (1980): LL Corner Positions (Ignore Ori)", "Classic", ["ll_cpos"], [
        ("Aa Perm (3-Cycle)", "L' U R U' L U R' U'"),
        ("Ab Perm (3-Cycle)", "U R U' L' U R' U' L"),
        ("T Perm (Adj Swap)", "F U' B' U F' U' B U2"),
        ("Y Perm (Diag Swap)", "U F U R U' R' F'"),
    ])

    _add("dt1980_ll_epos", "Don Taylor (1980): LL Edge Positions (Ignore Ori)", "Classic", ["ll_epos"], [
        ("Ub Perm (3-Cycle)", "L2 U F' B L2 F B' U L2"),
        ("Ua Perm (3-Cycle)", "L2 U' F' B L2 F B' U' L2"),
        ("H Perm (Opp Swap)", "R2 L2 D R2 L2 U2 R2 L2 D R2 L2"),
        ("Z Perm (Adj Swap)", "R B U B' U' R2 F' U' F U R"),
    ])

    _add("dt1980_ll_ctwist", "Don Taylor (1980): Pure Corner Twirl (Step 5a)", "Classic", ["ll_ctwist"], [
        ("Twirl 2 Adj (UFR CW / UBR CCW)", "R' D R F D F' U F D' F' R' D' R U'"),
        ("Twirl 2 Diag (UFR CW / ULB CCW)", "R' D R F D F' U2 F D' F' R' D' R U2"),
        ("Twirl 2 Adj (UFR CW / UFL CCW)", "R' D R F D F' U' F D' F' R' D' R U"),
    ])

    _add("dt1980_ll_eflip", "Don Taylor (1980): Pure Edge Flip (Step 5b)", "Classic", ["ll_eflip"], [
        ("Flip 2 Adj Edges", "F U D' L2 U2 D2 R U R' D2 U2 L2 D U' F' U'"),
        ("Flip 2 Opp Edges", "F U D' L2 U2 D2 R U2 R' D2 U2 L2 D U' F' U2"),
    ])

    # --- Mehta (Mehta-OS Core Macro Sets) ---
    _add("mehta_6co_core", "Mehta: 6CO Core (<R, U> + OCLL)", "Mehta", ["mehta_6co"], [
        ("Swap DFR/DRB Up (R2 U R2)", "R2 U R2"),
        ("Swap DFR/DRB Up' (R2 U' R2)", "R2 U' R2"),
        ("Swap DFR/DRB Up2 (R2 U2 R2)", "R2 U2 R2"),
        ("Sune", "R U R' U R U2 R'"),
        ("Anti-Sune", "R U2 R' U' R U' R'"),
        ("H (Double Sune)", "R U2 R' U' R U R' U' R U' R'"),
        ("Pi (Bruno)", "R U2 R2 U' R2 U' R2 U2 R"),
        ("U (Headlights)", "R2 D R' U2 R D' R' U2 R'"),
        ("T (Chameleon)", "r U R' U' r' F R F'"),
        ("L (Bowtie)", "F' r U R' U' r' F R"),
    ])

    _add("mehta_6cp_core", "Mehta: 6CP Core (<R2, U> + Corner PLLs)", "Mehta", ["mehta_6cp"], [
        ("R2 U R2", "R2 U R2"),
        ("R2 U' R2", "R2 U' R2"),
        ("R2 U2 R2", "R2 U2 R2"),
        ("Jb Perm (Adj Swap)", "R U R' F' R U R' U' R' F R2 U' R'"),
        ("Y Perm (Diag Swap)", "F R U' R' U' R U R' F' R U R' U' R' F R F'"),
    ])

    _add("mehta_l5ep_core", "Mehta: L5EP Core (<R, U, M> 5-Edge Perms)", "Mehta", ["mehta_l5ep"], [
        ("DR-UF-UL 3-Cycle (R2 Ua R2)", "R' U' R U R U R U' R' U'"),
        ("DR-UL-UF 3-Cycle (R2 Ub R2)", "U R U R' U' R' U' R' U R"),
        ("Ua Perm", "R U' R U R U R U' R' U' R2"),
        ("Ub Perm", "R2 U R U R' U' R' U' R' U R'"),
        ("H Perm", "M2 U M2 U2 M2 U M2"),
        ("Z Perm", "M' U M2 U M2 U M' U2 M2"),
    ])

    # --- Blindfolded: Old Pochmann (3BLD) Core Swaps ---
    _add("bld_op_core", "Blindfolded: Old Pochmann Core Swaps (T / Ja / Jb / Ra / Y)", "Blindfolded", ["bld_op_edges", "bld_op_parity", "bld_op_corners"], [
        ("Edge Swap — T Perm (UR <-> UL)", "R U R' U' R' F R2 U' R' U' R U R' F'"),
        ("Edge Swap — Jb Perm (UR <-> UF)", "R U R' F' R U R' U' R' F R2 U' R' U'"),
        ("Edge Swap — Ja Perm (UR <-> UB)", "U2 L' U' L F L' U' L U L F' L2 U L U'"),
        ("Parity — Ra Perm (URF<->UBR, UL<->UB)", "R U' R' U' R U R D R' U' R D' R' U2 R' U'"),
        ("Corner Swap — Modified Y Perm (ULB <-> DFR)", "R U' R' U' R U R' F' R U R' U' R' F R"),
    ])

    return sets


BUILTIN_ALG_SETS = build_builtin_alg_sets()


def parse_moves(text):
    """Parse 3x3x3 move text into (tokens, invalid_chunks). tokens = [(base, mod), ...]."""
    tokens, invalid = [], []
    if not text:
        return tokens, invalid
    for chunk in str(text).split():
        if not MOVE_GROUP_REGEX.fullmatch(chunk):
            invalid.append(chunk)
            continue
        for m in MOVE_REGEX.finditer(chunk):
            base = m.group(1)
            mod = m.group(2) or ""
            if mod == "’":
                mod = "'"
            elif mod == "2'":
                mod = "2"
            # Normalize Rw -> r for internal uniformity while preserving standard display
            if len(base) == 2 and base[1] == "w":
                base = base[0].lower()
            tokens.append((base, mod))
    return tokens, invalid

def format_moves(tokens):
    return " ".join(f"{b}{m}" for b, m in tokens)

def invert_moves(tokens):
    return [(b, invert_modifier(m)) for b, m in reversed(tokens)]

_FACE_AXIS = {
    "R": 0, "L": 0, "r": 0, "l": 0, "M": 0, "x": 0,
    "U": 1, "D": 1, "u": 1, "d": 1, "E": 1, "y": 1,
    "F": 2, "B": 2, "f": 2, "b": 2, "S": 2, "z": 2,
}
_MOD_TO_Q = {"": 1, "2": 2, "'": 3}
_Q_TO_MOD = {1: "", 2: "2", 3: "'"}

def simplify_moves(tokens):
    """Cancel adjacent same-face turns and commuting opposite face turns (R/L, U/D, F/B)."""
    stack = []
    for base, mod in tokens:
        q = _MOD_TO_Q.get(mod, 1)
        if not stack:
            stack.append((base, q))
            continue
        # Combine with same base across commuting opposite-face moves on the same axis
        ax = _FACE_AXIS.get(base, -1)
        merged = False
        if base in ("R", "L", "U", "D", "F", "B", "M", "E", "S"):
            # Scan backwards over commuting moves on the exact same axis
            i = len(stack) - 1
            while i >= 0 and _FACE_AXIS.get(stack[i][0], -2) == ax and stack[i][0] in ("R", "L", "U", "D", "F", "B", "M", "E", "S"):
                if stack[i][0] == base:
                    nq = (stack[i][1] + q) % 4
                    if nq == 0:
                        stack.pop(i)
                    else:
                        stack[i] = (base, nq)
                    merged = True
                    break
                i -= 1
        elif stack[-1][0] == base:
            nq = (stack[-1][1] + q) % 4
            if nq == 0:
                stack.pop()
            else:
                stack[-1] = (base, nq)
            merged = True
        if not merged:
            stack.append((base, q))
    return [(b, _Q_TO_MOD[q]) for b, q in stack]

def count_htm(tokens):
    total = 0
    for b, _m in tokens:
        if b in ("x", "y", "z"):
            continue
        elif b in ("M", "E", "S"):
            total += 2
        else:
            total += 1
    return total

def count_stm(tokens):
    return sum(0 if b in ("x", "y", "z") else 1 for b, _m in tokens)

def generate_random_scramble_3x3(length=20, rng=None):
    """Generate a WCA-style non-redundant 3x3x3 scramble."""
    r = rng if rng is not None else random
    pool = [("R", "X"), ("L", "X"), ("U", "Y"), ("D", "Y"), ("F", "Z"), ("B", "Z")]
    mods = ["", "'", "2"]
    moves = []
    last_axis = None
    used_on_axis = set()
    for _ in range(length):
        if last_axis is None:
            cands = pool
        elif len(used_on_axis) >= 2:
            cands = [(mv, ax) for mv, ax in pool if ax != last_axis]
        else:
            cands = [(mv, ax) for mv, ax in pool if ax != last_axis or mv not in used_on_axis]
        mv, ax = r.choice(cands)
        if ax != last_axis:
            last_axis = ax
            used_on_axis = {mv}
        else:
            used_on_axis.add(mv)
        moves.append(mv + r.choice(mods))
    return " ".join(moves)

_Y_CONJ_MAP = {
    # Rotate move around y CW (F->L, L->B, B->R, R->F)
    1: {"F": "L", "L": "B", "B": "R", "R": "F", "U": "U", "D": "D",
        "f": "l", "l": "b", "b": "r", "r": "f", "u": "u", "d": "d",
        "M": ("S", False), "S": ("M", True), "E": ("E", False),
        "x": ("z", True), "z": ("x", False), "y": ("y", False)},
    2: {"F": "B", "B": "F", "L": "R", "R": "L", "U": "U", "D": "D",
        "f": "b", "b": "f", "l": "r", "r": "l", "u": "u", "d": "d",
        "M": ("M", True), "S": ("S", True), "E": ("E", False),
        "x": ("x", True), "z": ("z", True), "y": ("y", False)},
    3: {"F": "R", "R": "B", "B": "L", "L": "F", "U": "U", "D": "D",
        "f": "r", "r": "b", "b": "l", "l": "f", "u": "u", "d": "d",
        "M": ("S", True), "S": ("M", False), "E": ("E", False),
        "x": ("z", False), "z": ("x", True), "y": ("y", False)},
}

def rotate_moves_y(tokens, quarters_cw):
    """Conjugate move tokens by y^quarters_cw (so alg acts on rotated slot without y rotations)."""
    q = quarters_cw % 4
    if q == 0:
        return list(tokens)
    mp = _Y_CONJ_MAP[q]
    out = []
    for b, m in tokens:
        mapped = mp.get(b, b)
        if isinstance(mapped, tuple):
            nb, flip = mapped
            out.append((nb, invert_modifier(m) if flip else m))
        else:
            out.append((mapped, m))
    return out


# ==============================================================================
# SECTION 3B-3: FastCube3 — High-Speed Exact 3x3x3 Cubie Engine (Derived from NxN)
# ==============================================================================

# Canonical piece order:
# Centers: 0:U, 1:R, 2:F, 3:D, 4:L, 5:B
# Corners: 0:URF, 1:UFL, 2:ULB, 3:UBR, 4:DFR, 5:DLF, 6:DBL, 7:DRB (all CW normals)
# Edges:   0:UR, 1:UF, 2:UL, 3:UB, 4:DR, 5:DF, 6:DL, 7:DB, 8:FR, 9:FL, 10:BL, 11:BR

_N_U = (0, 1, 0)
_N_R = (1, 0, 0)
_N_F = (0, 0, 1)
_N_D = (0, -1, 0)
_N_L = (-1, 0, 0)
_N_B = (0, 0, -1)

CENTER_SPECS = [
    ("U", (0, 2, 0), _N_U),
    ("R", (2, 0, 0), _N_R),
    ("F", (0, 0, 2), _N_F),
    ("D", (0, -2, 0), _N_D),
    ("L", (-2, 0, 0), _N_L),
    ("B", (0, 0, -2), _N_B),
]

CORNER_SPECS = [
    ("URF", (2, 2, 2),   (_N_U, _N_R, _N_F), ("U", "R", "F")),
    ("UFL", (-2, 2, 2),  (_N_U, _N_F, _N_L), ("U", "F", "L")),
    ("ULB", (-2, 2, -2), (_N_U, _N_L, _N_B), ("U", "L", "B")),
    ("UBR", (2, 2, -2),  (_N_U, _N_B, _N_R), ("U", "B", "R")),
    ("DFR", (2, -2, 2),  (_N_D, _N_F, _N_R), ("D", "F", "R")),
    ("DLF", (-2, -2, 2), (_N_D, _N_L, _N_F), ("D", "L", "F")),
    ("DBL", (-2, -2, -2),(_N_D, _N_B, _N_L), ("D", "B", "L")),
    ("DRB", (2, -2, -2), (_N_D, _N_R, _N_B), ("D", "R", "B")),
]

EDGE_SPECS = [
    ("UR", (2, 2, 0),   (_N_U, _N_R), ("U", "R")),
    ("UF", (0, 2, 2),   (_N_U, _N_F), ("U", "F")),
    ("UL", (-2, 2, 0),  (_N_U, _N_L), ("U", "L")),
    ("UB", (0, 2, -2),  (_N_U, _N_B), ("U", "B")),
    ("DR", (2, -2, 0),  (_N_D, _N_R), ("D", "R")),
    ("DF", (0, -2, 2),  (_N_D, _N_F), ("D", "F")),
    ("DL", (-2, -2, 0), (_N_D, _N_L), ("D", "L")),
    ("DB", (0, -2, -2), (_N_D, _N_B), ("D", "B")),
    ("FR", (2, 0, 2),   (_N_F, _N_R), ("F", "R")),
    ("FL", (-2, 0, 2),  (_N_F, _N_L), ("F", "L")),
    ("BL", (-2, 0, -2), (_N_B, _N_L), ("B", "L")),
    ("BR", (2, 0, -2),  (_N_B, _N_R), ("B", "R")),
]

_CORNER_BY_COLORS = {frozenset(cols): (idx, cols[0]) for idx, (_n, _p, _ns, cols) in enumerate(CORNER_SPECS)}
_EDGE_BY_COLORS = {frozenset(cols): (idx, cols[0]) for idx, (_n, _p, _ns, cols) in enumerate(EDGE_SPECS)}
_CENTER_BY_COLOR = {f: idx for idx, (f, _p, _n) in enumerate(CENTER_SPECS)}

ALL_BASES = ["U", "R", "F", "D", "L", "B", "u", "r", "f", "d", "l", "b", "M", "E", "S", "x", "y", "z"]
ALL_MODS = ["", "'", "2"]


class FastCube3:
    """Immutable-friendly high-speed 3x3x3 cubie state: cp(8), co(8), ep(12), eo(12), ct(6)."""
    __slots__ = ("cp", "co", "ep", "eo", "ct")

    def __init__(self, cp=None, co=None, ep=None, eo=None, ct=None):
        self.cp = cp if cp is not None else (0, 1, 2, 3, 4, 5, 6, 7)
        self.co = co if co is not None else (0, 0, 0, 0, 0, 0, 0, 0)
        self.ep = ep if ep is not None else (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
        self.eo = eo if eo is not None else (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        self.ct = ct if ct is not None else (0, 1, 2, 3, 4, 5)

    def key(self):
        return (self.cp, self.co, self.ep, self.eo, self.ct)

    def __eq__(self, other):
        return isinstance(other, FastCube3) and self.key() == other.key()

    def __hash__(self):
        return hash(self.key())

    def is_solved(self):
        return (
            self.cp == (0, 1, 2, 3, 4, 5, 6, 7)
            and self.co == (0, 0, 0, 0, 0, 0, 0, 0)
            and self.ep == (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
            and self.eo == (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
            and self.ct == (0, 1, 2, 3, 4, 5)
        )

    def is_solved_any_orientation(self):
        c = self.normalize_centers()[0]
        return c.is_solved()

    def apply_move(self, tok):
        """Apply single move tuple (base, mod) -> new FastCube3."""
        mcp, mco, mep, meo, mct = MOVE_TABLES[tok]
        cp, co, ep, eo, ct = self.cp, self.co, self.ep, self.eo, self.ct
        return FastCube3(
            (cp[mcp[0]], cp[mcp[1]], cp[mcp[2]], cp[mcp[3]], cp[mcp[4]], cp[mcp[5]], cp[mcp[6]], cp[mcp[7]]),
            ((co[mcp[0]] + mco[0]) % 3, (co[mcp[1]] + mco[1]) % 3, (co[mcp[2]] + mco[2]) % 3, (co[mcp[3]] + mco[3]) % 3,
             (co[mcp[4]] + mco[4]) % 3, (co[mcp[5]] + mco[5]) % 3, (co[mcp[6]] + mco[6]) % 3, (co[mcp[7]] + mco[7]) % 3),
            (ep[mep[0]], ep[mep[1]], ep[mep[2]], ep[mep[3]], ep[mep[4]], ep[mep[5]],
             ep[mep[6]], ep[mep[7]], ep[mep[8]], ep[mep[9]], ep[mep[10]], ep[mep[11]]),
            (eo[mep[0]] ^ meo[0], eo[mep[1]] ^ meo[1], eo[mep[2]] ^ meo[2], eo[mep[3]] ^ meo[3],
             eo[mep[4]] ^ meo[4], eo[mep[5]] ^ meo[5], eo[mep[6]] ^ meo[6], eo[mep[7]] ^ meo[7],
             eo[mep[8]] ^ meo[8], eo[mep[9]] ^ meo[9], eo[mep[10]] ^ meo[10], eo[mep[11]] ^ meo[11]),
            (ct[mct[0]], ct[mct[1]], ct[mct[2]], ct[mct[3]], ct[mct[4]], ct[mct[5]]),
        )

    def apply_moves(self, tokens):
        c = self
        for tok in tokens:
            c = c.apply_move(tok)
        return c

    def normalize_centers(self):
        """Return (cube_with_identity_centers, rot_tokens_applied)."""
        if self.ct == (0, 1, 2, 3, 4, 5):
            return self, []
        rot_toks = CENTER_NORM_TABLE.get(self.ct, [])
        return self.apply_moves(rot_toks), list(rot_toks)

    def solved_piece_summary(self):
        c, _ = self.normalize_centers()
        sc = sum(1 for i in range(8) if c.cp[i] == i and c.co[i] == 0)
        se = sum(1 for i in range(12) if c.ep[i] == i and c.eo[i] == 0)
        return sc, se

    @classmethod
    def from_nxn(cls, nxn):
        pos_map = {c["pos"]: c["stickers"] for c in nxn.cubies}
        ct = tuple(_CENTER_BY_COLOR[pos_map[p][n]["orig_face"]] for _f, p, n in CENTER_SPECS)
        cp, co = [], []
        for _name, pos, norms, _cols in CORNER_SPECS:
            sts = pos_map[pos]
            face_colors = [sts[n]["orig_face"] for n in norms]
            piece_idx, prim_col = _CORNER_BY_COLORS[frozenset(face_colors)]
            cp.append(piece_idx)
            co.append(face_colors.index(prim_col))
        ep, eo = [], []
        for _name, pos, norms, _cols in EDGE_SPECS:
            sts = pos_map[pos]
            face_colors = [sts[n]["orig_face"] for n in norms]
            piece_idx, prim_col = _EDGE_BY_COLORS[frozenset(face_colors)]
            ep.append(piece_idx)
            eo.append(0 if face_colors[0] == prim_col else 1)
        return cls(tuple(cp), tuple(co), tuple(ep), tuple(eo), ct)


def _build_move_tables():
    """Derive exact FastCube3 transition tables directly from NxNCubeState(3) geometry."""
    tables = {}
    for b in ALL_BASES:
        for m in ALL_MODS:
            nxn = NxNCubeState(3)
            axis, pred, cw_q, _ = nxn.move_spec(b, m, "F", "U")
            nxn.apply_move(axis, pred, cw_q)
            fc = FastCube3.from_nxn(nxn)
            tables[(b, m)] = (fc.cp, fc.co, fc.ep, fc.eo, fc.ct)
    return tables


def _build_center_norm_table():
    """BFS over the 24 center orientations -> shortest whole-cube rotation sequence back to identity."""
    start = FastCube3()
    visited = {start.ct: []}
    q = deque([(start, [])])
    rot_moves = [(b, m) for b in ("x", "y", "z") for m in ("", "'", "2")]
    while q:
        cur, path = q.popleft()
        for tok in rot_moves:
            nxt = cur.apply_move(tok)
            if nxt.ct not in visited:
                visited[nxt.ct] = path + [tok]
                q.append((nxt, path + [tok]))
    # Invert each path so CENTER_NORM_TABLE[ct] brings `ct` back to (0,1,2,3,4,5)
    norm_tbl = {}
    for ct_state, path in visited.items():
        norm_tbl[ct_state] = invert_moves(path)
    return norm_tbl


MOVE_TABLES = _build_move_tables()
CENTER_NORM_TABLE = _build_center_norm_table()
SOLVED_CUBE = FastCube3()

FACE_MOVES_18 = [(b, m) for b in ("U", "R", "F", "D", "L", "B") for m in ("", "'", "2")]
AUF_SEQS = [[], [("U", "")], [("U", "'")], [("U", "2")]]
Y_ROT_SEQS = [[], [("y", "")], [("y", "'")], [("y", "2")]]



# ==============================================================================
# SECTION 3B-4: Fast Pattern Databases & Stage Sub-Solvers (Pure Python, 3x3x3)
# ==============================================================================

_PDB_CACHE = {}


def _get_2edge_pdb(e1, e2):
    """Exact distance PDB for solving 2 edges (e1, e2) under FACE_MOVES_18 (528 states, <2ms)."""
    key = ("2edge", e1, e2)
    if key in _PDB_CACHE:
        return _PDB_CACHE[key]
    # State = (pos_of_e1, ori_of_e1, pos_of_e2, ori_of_e2)
    # Precompute inverse transition per move: where does a piece at slot s move?
    fwd = []
    for tok in FACE_MOVES_18:
        _mcp, _mco, mep, meo, _mct = MOVE_TABLES[tok]
        # mep[new_slot] = old_slot  =>  old_slot moves to new_slot with flip meo[new_slot]
        f_pos = [0] * 12
        f_ori = [0] * 12
        for ns in range(12):
            os_ = mep[ns]
            f_pos[os_] = ns
            f_ori[os_] = meo[ns]
        fwd.append((f_pos, f_ori))

    start = (e1, 0, e2, 0)
    dist = {start: 0}
    q = deque([start])
    while q:
        p1, o1, p2, o2 = q.popleft()
        d = dist[(p1, o1, p2, o2)] + 1
        for f_pos, f_ori in fwd:
            ns = (f_pos[p1], o1 ^ f_ori[p1], f_pos[p2], o2 ^ f_ori[p2])
            if ns not in dist:
                dist[ns] = d
                q.append(ns)
    _PDB_CACHE[key] = dist
    return dist


def _get_eo_pdb():
    """Exact distance PDB for orienting all 12 edges under FACE_MOVES_18 (2048 states, ~4ms)."""
    if "eo" in _PDB_CACHE:
        return _PDB_CACHE["eo"]
    # Encode eo tuple of 12 bits as integer
    move_fn = []
    for tok in FACE_MOVES_18:
        _mcp, _mco, mep, meo, _mct = MOVE_TABLES[tok]
        move_fn.append((mep, meo))

    dist = {0: 0}
    q = deque([0])
    while q:
        mask = q.popleft()
        d = dist[mask] + 1
        for mep, meo in move_fn:
            nmask = 0
            for i in range(12):
                bit = ((mask >> mep[i]) & 1) ^ meo[i]
                if bit:
                    nmask |= (1 << i)
            if nmask not in dist:
                dist[nmask] = d
                q.append(nmask)
    _PDB_CACHE["eo"] = dist
    return dist


def _eo_mask(cube):
    eo = cube.eo
    m = 0
    for i in range(12):
        if eo[i]:
            m |= (1 << i)
    return m


def _find_edge_pos_ori(cube, piece_idx):
    ep = cube.ep
    for i in range(12):
        if ep[i] == piece_idx:
            return i, cube.eo[i]
    return piece_idx, 0


def _find_corner_pos_ori(cube, piece_idx):
    cp = cube.cp
    for i in range(8):
        if cp[i] == piece_idx:
            return i, cube.co[i]
    return piece_idx, 0


def _get_corner_edge_pdb(c_idx, e_idx):
    """Exact distance PDB for solving 1 corner + 1 edge under FACE_MOVES_18 (576 states, ~2ms)."""
    key = ("ce", c_idx, e_idx)
    if key in _PDB_CACHE:
        return _PDB_CACHE[key]
    fwd = []
    for tok in FACE_MOVES_18:
        mcp, mco, mep, meo, _mct = MOVE_TABLES[tok]
        fc_pos, fc_ori = [0] * 8, [0] * 8
        for ns in range(8):
            os_ = mcp[ns]
            fc_pos[os_] = ns
            fc_ori[os_] = mco[ns]
        fe_pos, fe_ori = [0] * 12, [0] * 12
        for ns in range(12):
            os_ = mep[ns]
            fe_pos[os_] = ns
            fe_ori[os_] = meo[ns]
        fwd.append((fc_pos, fc_ori, fe_pos, fe_ori))

    start = (c_idx, 0, e_idx, 0)
    dist = {start: 0}
    q = deque([start])
    while q:
        cp1, co1, ep1, eo1 = q.popleft()
        d = dist[(cp1, co1, ep1, eo1)] + 1
        for fc_pos, fc_ori, fe_pos, fe_ori in fwd:
            ns = (fc_pos[cp1], (co1 + fc_ori[cp1]) % 3, fe_pos[ep1], eo1 ^ fe_ori[ep1])
            if ns not in dist:
                dist[ns] = d
                q.append(ns)
    _PDB_CACHE[key] = dist
    return dist


def _ida_star_face18(start_cube, goal_fn, heuristic_fn, max_depth=10, allowed_moves=None):
    """Fast IDA* search over allowed_moves (default FACE_MOVES_18) with opposite-face pruning."""
    moves = allowed_moves if allowed_moves is not None else FACE_MOVES_18
    if goal_fn(start_cube):
        return []
    path = []

    def dfs(cube, depth, bound, last_face, last_axis):
        h = heuristic_fn(cube)
        if depth + h > bound:
            return False
        if h == 0 and goal_fn(cube):
            return True
        if depth == bound:
            return False
        for tok in moves:
            b = tok[0]
            if b == last_face:
                continue
            ax = _FACE_AXIS.get(b, -1)
            # Canonical ordering of commuting opposite faces (R before L, U before D, F before B)
            if ax == last_axis and b in ("L", "D", "B"):
                continue
            nxt = cube.apply_move(tok)
            path.append(tok)
            if dfs(nxt, depth + 1, bound, b, ax):
                return True
            path.pop()
        return False

    h0 = heuristic_fn(start_cube)
    for bound in range(max(1, h0), max_depth + 1):
        if dfs(start_cube, 0, bound, None, -2):
            return list(path)
    return None


def _solve_cross_search(cube):
    """Optimal 3x3x3 D-Cross solver (DR=4, DF=5, DL=6, DB=7) using 2-edge PDBs + IDA*."""
    c, norm_rot = cube.normalize_centers()
    pdb_rf = _get_2edge_pdb(4, 5)
    pdb_lb = _get_2edge_pdb(6, 7)
    pdb_rl = _get_2edge_pdb(4, 6)
    pdb_fb = _get_2edge_pdb(5, 7)

    def goal(st):
        return (
            st.ep[4] == 4 and st.eo[4] == 0
            and st.ep[5] == 5 and st.eo[5] == 0
            and st.ep[6] == 6 and st.eo[6] == 0
            and st.ep[7] == 7 and st.eo[7] == 0
        )

    def heur(st):
        p4, o4 = _find_edge_pos_ori(st, 4)
        p5, o5 = _find_edge_pos_ori(st, 5)
        p6, o6 = _find_edge_pos_ori(st, 6)
        p7, o7 = _find_edge_pos_ori(st, 7)
        return max(
            pdb_rf[(p4, o4, p5, o5)],
            pdb_lb[(p6, o6, p7, o7)],
            pdb_rl[(p4, o4, p6, o6)],
            pdb_fb[(p5, o5, p7, o7)],
        )

    sol = _ida_star_face18(c, goal, heur, max_depth=9)
    return (norm_rot + sol) if sol is not None else None


def _get_fr_f2l_table():
    """Precompute complete solver table for FR F2L slot (DFR=4, FR=8) preserving Cross & other 3 slots."""
    if "fr_f2l" in _PDB_CACHE:
        return _PDB_CACHE["fr_f2l"]

    # Macro generators that 100% preserve Cross + FL + BL + BR while exploring ALL (DFR, FR) states in U+FR
    gen_strs = [
        "U", "U'", "U2",
        "R U R'", "R U' R'", "R U2 R'",
        "F' U' F", "F' U F", "F' U2 F",
        "R' F R F'", "F R' F' R",
    ]
    gens = []
    for s in gen_strs:
        toks, _ = parse_moves(s)
        inv = invert_moves(toks)
        gens.append((toks, inv))

    def pair_key(st):
        cpos, cori = _find_corner_pos_ori(st, 4)
        epos, eori = _find_edge_pos_ori(st, 8)
        return (cpos, cori, epos, eori)

    # BFS backwards from solved using inverse generators -> table maps state -> forward solving moves!
    start = SOLVED_CUBE
    k0 = pair_key(start)
    table = {k0: []}
    q = deque([(start, [])])
    while q:
        cur, sol_moves = q.popleft()
        if len(sol_moves) > 13:
            continue
        for fwd_toks, inv_toks in gens:
            prev = cur.apply_moves(inv_toks)
            pk = pair_key(prev)
            if pk not in table:
                new_sol = simplify_moves(fwd_toks + sol_moves)
                table[pk] = new_sol
                q.append((prev, new_sol))

    _PDB_CACHE["fr_f2l"] = table
    return table


_ZZ_F2L_SLOT_GENS = {
    "FR": (4, 8,  ["U", "U'", "U2", "R U R'", "R U' R'", "R U2 R'"]),
    "BR": (7, 11, ["U", "U'", "U2", "R' U' R", "R' U R", "R' U2 R"]),
    "BL": (6, 10, ["U", "U'", "U2", "L U L'", "L U' L'", "L U2 L'"]),
    "FL": (5, 9,  ["U", "U'", "U2", "L' U' L", "L' U L", "L' U2 L"]),
}


def _get_zz_slot_f2l_table(slot_name):
    """Precompute pure <R, U> or <L, U> F2L table for a specific slot preserving EO, Cross & other 3 slots."""
    cache_key = f"zz_f2l_{slot_name}"
    if cache_key in _PDB_CACHE:
        return _PDB_CACHE[cache_key]

    ci, ei, gen_strs = _ZZ_F2L_SLOT_GENS[slot_name]
    gens = [(parse_moves(s)[0], invert_moves(parse_moves(s)[0])) for s in gen_strs]

    def pair_key(st):
        cpos, cori = _find_corner_pos_ori(st, ci)
        epos, eori = _find_edge_pos_ori(st, ei)
        return (cpos, cori, epos, eori)

    start = SOLVED_CUBE
    table = {pair_key(start): []}
    q = deque([(start, [])])
    while q:
        cur, sol_moves = q.popleft()
        if len(sol_moves) > 16:
            continue
        for fwd_toks, inv_toks in gens:
            prev = cur.apply_moves(inv_toks)
            pk = pair_key(prev)
            if pk not in table:
                new_sol = simplify_moves(fwd_toks + sol_moves)
                table[pk] = new_sol
                q.append((prev, new_sol))

    _PDB_CACHE[cache_key] = table
    return table


# 4 F2L slots: (slot_name, corner_idx, edge_idx, y_quarters_to_FR, extract_alg)
# Rotating the cube by y^y_q brings that slot to FR! (y CW moves R->F, F->L, L->B, B->R)
# So: FR->y0, BR->y1 (BR moves to FR under y), BL->y2, FL->y3 (y')
F2L_SLOTS = [
    ("FR", 4, 8,  0, "R U R'"),
    ("BR", 7, 11, 1, "R' U' R"),
    ("BL", 6, 10, 2, "L U L'"),
    ("FL", 5, 9,  3, "L' U' L"),
]


def _compose_cubes(a, b):
    """Exact group composition a * b (apply state b's permutation/orientation after state a)."""
    return FastCube3(
        tuple(a.cp[b.cp[i]] for i in range(8)),
        tuple((a.co[b.cp[i]] + b.co[i]) % 3 for i in range(8)),
        tuple(a.ep[b.ep[i]] for i in range(12)),
        tuple(a.eo[b.ep[i]] ^ b.eo[i] for i in range(12)),
        tuple(a.ct[b.ct[i]] for i in range(6)),
    )


_Y_STATES = [SOLVED_CUBE.apply_moves([("y", "")] * q) for q in range(4)]


def _Y_CONJ_CUBE(cube, q):
    """Return exact y-conjugate y^(-q) * cube * y^q (brings slot q to FR while preserving solved & EO math)."""
    q = q % 4
    if q == 0:
        return cube
    return _compose_cubes(_compose_cubes(_Y_STATES[(4 - q) % 4], cube), _Y_STATES[q])


def _solve_f2l_search(cube, zz_rul_only=False, user_algs=None, strict_user=False):
    """Solve all 4 F2L pairs greedily (optionally trying user_algs first per slot)."""
    c, norm_rot = cube.normalize_centers()
    fr_table = None if zz_rul_only else _get_fr_f2l_table()
    all_moves = list(norm_rot)
    sub_steps = []

    # Prepare user F2L alg table in FR slot if user_algs supplied
    user_fr_algs = []
    if user_algs:
        for aname, astr in user_algs:
            toks, _ = parse_moves(astr)
            if toks:
                user_fr_algs.append((aname, toks))

    def _slot_solved(st, ci, ei):
        return st.cp[ci] == ci and st.co[ci] == 0 and st.ep[ei] == ei and st.eo[ei] == 0

    def _cross_intact(st):
        return all(st.ep[i] == i and st.eo[i] == 0 for i in (4, 5, 6, 7))

    def _preserved(st, solved_slots):
        if not _cross_intact(st):
            return False
        if zz_rul_only and any(st.eo):
            return False
        return all(_slot_solved(st, ci, ei) for _sn, ci, ei, _yq, _ex in solved_slots)

    def _lookup_slot_moves(st, slot):
        sname, ci, ei, yq, _ext = slot
        if zz_rul_only:
            tbl = _get_zz_slot_f2l_table(sname)
            pk = (*_find_corner_pos_ori(st, ci), *_find_edge_pos_ori(st, ei))
            return tbl.get(pk)
        conj = _Y_CONJ_CUBE(st, yq)
        pk = (*_find_corner_pos_ori(conj, 4), *_find_edge_pos_ori(conj, 8))
        fr_moves = fr_table.get(pk)
        if fr_moves is None:
            return None
        return simplify_moves(rotate_moves_y(fr_moves, (4 - yq) % 4))

    solved_slots = [s for s in F2L_SLOTS if _slot_solved(c, s[1], s[2])]
    unsolved_slots = [s for s in F2L_SLOTS if not _slot_solved(c, s[1], s[2])]

    while unsolved_slots:
        best_choice = None  # (len_moves, slot_tuple, moves, label)
        for slot in unsolved_slots:
            sname, ci, ei, yq, _ext = slot
            # 1. Try user-defined F2L algs conjugated to this slot + pre-AUF
            if user_fr_algs:
                for aname, base_toks in user_fr_algs:
                    slot_toks = base_toks if zz_rul_only else rotate_moves_y(base_toks, (4 - yq) % 4)
                    for auf in AUF_SEQS:
                        cand_moves = simplify_moves(auf + slot_toks)
                        nxt, nrot = c.apply_moves(cand_moves).normalize_centers()
                        if _slot_solved(nxt, ci, ei) and _preserved(nxt, solved_slots):
                            full_m = simplify_moves(cand_moves + nrot)
                            if best_choice is None or len(full_m) < best_choice[0]:
                                best_choice = (len(full_m), slot, full_m, f"{sname}: {aname}")

            if strict_user:
                continue

            # 2. Check direct table match when both pieces are in U-layer or target slot
            direct_moves = _lookup_slot_moves(c, slot)
            if direct_moves is not None:
                nxt = c.apply_moves(direct_moves)
                if _slot_solved(nxt, ci, ei) and _preserved(nxt, solved_slots):
                    if best_choice is None or len(direct_moves) < best_choice[0]:
                        best_choice = (len(direct_moves), slot, direct_moves, f"F2L {sname}")
            else:
                # Extract trapped piece(s) from other unsolved slot(s), then solve from table
                extract_seq = []
                tmp = c
                ok_extract = True
                for _attempt in range(2):
                    if _lookup_slot_moves(tmp, slot) is not None:
                        break
                    # Find which unsolved slot holds ci or ei
                    real_cp, _ = _find_corner_pos_ori(tmp, ci)
                    real_ep, _ = _find_edge_pos_ori(tmp, ei)
                    extracted = False
                    for os_name, oci, oei, _oyq, oext in unsolved_slots:
                        if os_name == sname:
                            continue
                        if real_cp == oci or real_ep == oei:
                            ext_toks = parse_moves(oext)[0]
                            # Pick an AUF before extraction if needed so we don't drop the other piece into that slot
                            best_ext = None
                            for pre_u in AUF_SEQS:
                                cand_t = tmp.apply_moves(pre_u + ext_toks)
                                rc2, _ = _find_corner_pos_ori(cand_t, ci)
                                re2, _ = _find_edge_pos_ori(cand_t, ei)
                                if rc2 != oci and re2 != oei:
                                    best_ext = pre_u + ext_toks
                                    break
                            if best_ext is None:
                                best_ext = ext_toks
                            extract_seq.extend(best_ext)
                            tmp = tmp.apply_moves(best_ext)
                            extracted = True
                            break
                    if not extracted:
                        ok_extract = False
                        break
                if ok_extract:
                    after_moves = _lookup_slot_moves(tmp, slot)
                    if after_moves is not None:
                        real_moves = simplify_moves(extract_seq + after_moves)
                        nxt = c.apply_moves(real_moves)
                        if _slot_solved(nxt, ci, ei) and _preserved(nxt, solved_slots):
                            if best_choice is None or len(real_moves) < best_choice[0]:
                                best_choice = (len(real_moves), slot, real_moves, f"F2L {sname}")

        if best_choice is None:
            return all_moves, sub_steps, False

        _len, chosen_slot, chosen_moves, chosen_lbl = best_choice
        c = c.apply_moves(chosen_moves)
        all_moves.extend(chosen_moves)
        sub_steps.append((chosen_lbl, chosen_moves))
        solved_slots.append(chosen_slot)
        unsolved_slots.remove(chosen_slot)

    return simplify_moves(all_moves), sub_steps, True


def _solve_fl_corners_search(cube, user_algs=None, strict_user=False):
    """Beginner Layer-by-Layer: solve D-corners 4, 5, 6, 7 preserving Cross."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []
    # Standard FR-corner insert macros (preserving Cross + other D-corners)
    builtin_c_algs = [
        ("Insert Right", "R U R'"),
        ("Insert Front", "U R U' R'"),
        ("Insert U-Sticker", "R U2 R' U' R U R'"),
        ("Twist CW", "R U R' U' R U R'"),
        ("Twist CCW", "R U' R' U R U' R'"),
    ]
    pool = []
    if user_algs:
        for n, a in user_algs:
            t, _ = parse_moves(a)
            if t:
                pool.append((n, t, True))
    if not strict_user:
        for n, a in builtin_c_algs:
            pool.append((n, parse_moves(a)[0], False))

    def _cross_ok(st):
        return all(st.ep[i] == i and st.eo[i] == 0 for i in (4, 5, 6, 7))

    def _c_ok(st, ci):
        return st.cp[ci] == ci and st.co[ci] == 0

    solved = [s for s in F2L_SLOTS if _c_ok(c, s[1])]
    unsolved = [s for s in F2L_SLOTS if not _c_ok(c, s[1])]

    while unsolved:
        best = None
        for slot in unsolved:
            sname, ci, _ei, yq, _ext = slot
            # If corner is trapped in another unsolved D-corner slot, extract it first (when search allowed)
            real_cp, _ = _find_corner_pos_ori(c, ci)
            prefixes = [[]]
            if not strict_user and real_cp in (4, 5, 6, 7) and real_cp != ci:
                for os_s in unsolved:
                    if os_s[1] == real_cp:
                        prefixes = [parse_moves(os_s[4])[0]]
                        break

            for pref in prefixes:
                base_c = c.apply_moves(pref)
                for aname, atoks, is_user in pool:
                    stoks = rotate_moves_y(atoks, (4 - yq) % 4)
                    for auf in AUF_SEQS:
                        cand = simplify_moves(pref + auf + stoks)
                        nxt, nrot = base_c.apply_moves(auf + stoks).normalize_centers()
                        if _c_ok(nxt, ci) and _cross_ok(nxt) and all(_c_ok(nxt, s[1]) for s in solved):
                            fm = simplify_moves(cand + nrot)
                            # Prefer user algs first, then shorter length
                            score = (0 if is_user else 1, len(fm))
                            if best is None or score < best[0]:
                                best = (score, slot, fm, f"Corner {sname}: {aname}")
        if best is None:
            return simplify_moves(all_moves), sub_steps, False
        _sc, slot, fm, lbl = best
        c = c.apply_moves(fm)
        all_moves.extend(fm)
        sub_steps.append((lbl, fm))
        solved.append(slot)
        unsolved.remove(slot)

    return simplify_moves(all_moves), sub_steps, True


def _solve_ml_edges_search(cube, user_algs=None, strict_user=False):
    """Layer-by-Layer: solve E-slice edges 8, 9, 10, 11 preserving full First Layer.
    Automatically detects which E-slice slot (FR=8, FL=9, BL=10, BR=11) each user alg targets,
    so both modern FR-slot and Don Taylor (1980) FL-slot algorithm sets work natively!"""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    builtin_e_algs = [
        ("Insert Right", "U R U' R' U' F' U F"),
        ("Insert Left", "U' L' U L U F U' F'"),
    ]
    pool = []
    if user_algs:
        for n, a in user_algs:
            t, _ = parse_moves(a)
            if t:
                pool.append((n, t, True))
    if not strict_user:
        for n, a in builtin_e_algs:
            pool.append((n, parse_moves(a)[0], False))

    def _fl_ok(st):
        return (
            all(st.ep[i] == i and st.eo[i] == 0 for i in (4, 5, 6, 7))
            and all(st.cp[i] == i and st.co[i] == 0 for i in (4, 5, 6, 7))
        )

    def _e_ok(st, ei):
        return st.ep[ei] == ei and st.eo[ei] == 0

    # Auto-detect extraction algs for every E-slice slot (8, 9, 10, 11) using user algs first!
    slot_extractors = {8: [], 9: [], 10: [], 11: []}
    for aname, atoks, is_user in pool:
        for q_rot in range(4):
            rtoks = rotate_moves_y(atoks, q_rot)
            eff, _ = SOLVED_CUBE.apply_moves(rtoks).normalize_centers()
            if not _fl_ok(eff):
                continue
            changed_e = [ei for ei in (8, 9, 10, 11) if eff.ep[ei] != ei or eff.eo[ei] != 0]
            if len(changed_e) == 1:
                tgt = changed_e[0]
                slot_extractors[tgt].append((0 if is_user else 1, len(rtoks), rtoks, aname))
    for tgt in slot_extractors:
        slot_extractors[tgt].sort(key=lambda x: (x[0], x[1]))

    solved = [s for s in F2L_SLOTS if _e_ok(c, s[2])]
    unsolved = [s for s in F2L_SLOTS if not _e_ok(c, s[2])]

    while unsolved:
        best = None
        for slot in unsolved:
            sname, _ci, ei, _yq, _ext = slot
            real_ep, _ = _find_edge_pos_ori(c, ei)
            prefixes = [[]]
            if real_ep in (8, 9, 10, 11):
                cands = slot_extractors.get(real_ep, [])
                if cands:
                    prefixes = [cands[0][2]]

            for pref in prefixes:
                base_c = c.apply_moves(pref)
                for aname, atoks, is_user in pool:
                    for q_rot in range(4):
                        stoks = rotate_moves_y(atoks, q_rot)
                        for auf in AUF_SEQS:
                            nxt, nrot = base_c.apply_moves(auf + stoks).normalize_centers()
                            if _e_ok(nxt, ei) and _fl_ok(nxt) and all(_e_ok(nxt, s[2]) for s in solved):
                                fm = simplify_moves(pref + auf + stoks + nrot)
                                score = (0 if is_user else 1, len(fm))
                                if best is None or score < best[0]:
                                    best = (score, slot, fm, f"Edge {sname}: {aname}")
        if best is None:
            return simplify_moves(all_moves), sub_steps, False
        _sc, slot, fm, lbl = best
        c = c.apply_moves(fm)
        all_moves.extend(fm)
        sub_steps.append((lbl, fm))
        solved.append(slot)
        unsolved.remove(slot)

    return simplify_moves(all_moves), sub_steps, True


def _solve_roux_fb_search(cube):
    """Roux First Block (1x2x3 on L): DL(6), BL(10), FL(9), DBL(6), DLF(5)."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)

    # Step 1a: Solve 1x2x2 square on L-back: DL(6), BL(10), DBL(6) using IDA*
    pdb_edges = _get_2edge_pdb(6, 10)
    pdb_ce = _get_corner_edge_pdb(6, 10)
    pdb_cd = _get_corner_edge_pdb(6, 6)

    def goal_sq(st):
        return (
            st.ep[6] == 6 and st.eo[6] == 0
            and st.ep[10] == 10 and st.eo[10] == 0
            and st.cp[6] == 6 and st.co[6] == 0
        )

    def heur_sq(st):
        p6, o6 = _find_edge_pos_ori(st, 6)
        p10, o10 = _find_edge_pos_ori(st, 10)
        cp6, co6 = _find_corner_pos_ori(st, 6)
        return max(
            pdb_edges[(p6, o6, p10, o10)],
            pdb_ce[(cp6, co6, p10, o10)],
            pdb_cd[(cp6, co6, p6, o6)],
        )

    sq_sol = _ida_star_face18(c, goal_sq, heur_sq, max_depth=9)
    if sq_sol is None:
        return None
    c = c.apply_moves(sq_sol)
    all_moves.extend(sq_sol)

    # Step 1b: Solve front-left pair FL(9) + DLF(5) preserving (DL, BL, DBL)
    def goal_fb(st):
        return (
            goal_sq(st)
            and st.ep[9] == 9 and st.eo[9] == 0
            and st.cp[5] == 5 and st.co[5] == 0
        )

    if goal_fb(c):
        return simplify_moves(all_moves)

    # <U, R, F> NEVER breaks (DL, BL, DBL)! If FL(9) is trapped at DB(7), pull it out with D2/M2/B' first.
    # Actually <U, R, F, M, r> also preserves L-side except M/r shifts centers; even simpler:
    # Check if FL is at DB(7) (the only edge unreachable by <U, R, F>):
    ep9, _ = _find_edge_pos_ori(c, 9)
    if ep9 == 7:
        # Pull DB out to UB without touching DL/BL/DBL: D' R D? Wait D touches DL!
        # Use r2 U r2 (M2 U M2) -> moves DB to UB and keeps centers solved!
        pull = parse_moves("M2 U M2")[0]
        c = c.apply_moves(pull)
        all_moves.extend(pull)

    urf_moves = [(b, m) for b in ("U", "R", "F") for m in ("", "'", "2")]
    # Build tiny exact PDB for (DLF=5, FL=9) under <U, R, F>
    if "fb_pair_urf" not in _PDB_CACHE:
        fwd = []
        for tok in urf_moves:
            mcp, mco, mep, meo, _ = MOVE_TABLES[tok]
            fc_p, fc_o = [0] * 8, [0] * 8
            for ns in range(8):
                fc_p[mcp[ns]] = ns
                fc_o[mcp[ns]] = mco[ns]
            fe_p, fe_o = [0] * 12, [0] * 12
            for ns in range(12):
                fe_p[mep[ns]] = ns
                fe_o[mep[ns]] = meo[ns]
            fwd.append((fc_p, fc_o, fe_p, fe_o))
        dist = {(5, 0, 9, 0): 0}
        q = deque([(5, 0, 9, 0)])
        while q:
            st = q.popleft()
            d = dist[st] + 1
            for fc_p, fc_o, fe_p, fe_o in fwd:
                ns = (fc_p[st[0]], (st[1] + fc_o[st[0]]) % 3, fe_p[st[2]], st[3] ^ fe_o[st[2]])
                if ns not in dist:
                    dist[ns] = d
                    q.append(ns)
        _PDB_CACHE["fb_pair_urf"] = dist
    pdb_pair = _PDB_CACHE["fb_pair_urf"]

    def heur_pair(st):
        cp5, co5 = _find_corner_pos_ori(st, 5)
        ep9_, eo9_ = _find_edge_pos_ori(st, 9)
        return pdb_pair.get((cp5, co5, ep9_, eo9_), 10)

    pair_sol = _ida_star_face18(c, goal_fb, heur_pair, max_depth=10, allowed_moves=urf_moves)
    if pair_sol is None:
        return None
    all_moves.extend(pair_sol)
    return simplify_moves(all_moves)


def _get_roux_sb_pair_table():
    """Precompute <R, U, r, M> macro table for solving Roux SB front pair (DFR=4, FR=8) preserving FB+DR+BR+DRB."""
    if "roux_sb_fr" in _PDB_CACHE:
        return _PDB_CACHE["roux_sb_fr"]

    gen_strs = [
        "U", "U'", "U2",
        "R U R'", "R U' R'", "R U2 R'",
        "r U r'", "r U' r'", "r U2 r'",
        "M' U M", "M' U' M", "M' U2 M",
        "M U M'", "M U' M'",
        "R' F R F'",  # fallback? No, F touches FL! Don't use F in Roux SB!
    ][:-1]
    gens = [(parse_moves(s)[0], invert_moves(parse_moves(s)[0])) for s in gen_strs]

    def pkey(st):
        return (*_find_corner_pos_ori(st, 4), *_find_edge_pos_ori(st, 8))

    table = {pkey(SOLVED_CUBE): []}
    q = deque([(SOLVED_CUBE, [])])
    while q:
        cur, sol = q.popleft()
        if len(sol) > 14:
            continue
        for fwd, inv in gens:
            prev = cur.apply_moves(inv)
            pk = pkey(prev)
            if pk not in table:
                nsol = simplify_moves(fwd + sol)
                table[pk] = nsol
                q.append((prev, nsol))
    _PDB_CACHE["roux_sb_fr"] = table
    return table


def _get_roux_sb_br_table():
    """Precompute <R, U, r, M> macro table for solving Roux SB back pair (DRB=7, BR=11) preserving FB+DR."""
    if "roux_sb_br" in _PDB_CACHE:
        return _PDB_CACHE["roux_sb_br"]

    gen_strs = [
        "U", "U'", "U2",
        "R' U R", "R' U' R", "R' U2 R",
        "r' U r", "r' U' r", "r' U2 r",
        "M' U M", "M' U' M", "M' U2 M",
        "M U M'", "M U' M'",
        "R U R'", "R U' R'",  # can temporarily touch FR since FR isn't solved yet!
    ]
    gens = [(parse_moves(s)[0], invert_moves(parse_moves(s)[0])) for s in gen_strs]

    def pkey(st):
        return (*_find_corner_pos_ori(st, 7), *_find_edge_pos_ori(st, 11))

    table = {pkey(SOLVED_CUBE): []}
    q = deque([(SOLVED_CUBE, [])])
    while q:
        cur, sol = q.popleft()
        if len(sol) > 14:
            continue
        for fwd, inv in gens:
            prev = cur.apply_moves(inv)
            pk = pkey(prev)
            if pk not in table:
                nsol = simplify_moves(fwd + sol)
                table[pk] = nsol
                q.append((prev, nsol))
    _PDB_CACHE["roux_sb_br"] = table
    return table


def _solve_roux_sb_search(cube):
    """Roux Second Block (1x2x3 on R: DR=4, BR=11, DRB=7, FR=8, DFR=4) strictly in <R, U, r, M>."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    rrum_moves = [(b, m) for b in ("R", "U", "r", "M") for m in ("", "'", "2")]

    # Step 2a: Place DR(4) + restore centers in <R, U, r, M> via BFS (<= 6 moves, tiny state space!)
    def dr_key(st):
        return (*_find_edge_pos_ori(st, 4), st.ct)

    if not (c.ep[4] == 4 and c.eo[4] == 0 and c.ct == (0, 1, 2, 3, 4, 5)):
        q = deque([(c, [])])
        seen = {dr_key(c)}
        dr_sol = None
        while q:
            cur, path = q.popleft()
            if cur.ep[4] == 4 and cur.eo[4] == 0 and cur.ct == (0, 1, 2, 3, 4, 5):
                dr_sol = path
                break
            if len(path) >= 6:
                continue
            last_b = path[-1][0] if path else None
            for tok in rrum_moves:
                if tok[0] == last_b:
                    continue
                nxt = cur.apply_move(tok)
                dk = dr_key(nxt)
                if dk not in seen:
                    seen.add(dk)
                    q.append((nxt, path + [tok]))
        if dr_sol is None:
            return None
        c = c.apply_moves(dr_sol)
        all_moves.extend(dr_sol)

    # Step 2b: Solve back-right pair (DRB=7, BR=11) using precomputed <R, U, r, M> table
    br_tbl = _get_roux_sb_br_table()
    pk_br = (*_find_corner_pos_ori(c, 7), *_find_edge_pos_ori(c, 11))
    if pk_br not in br_tbl:
        # Might have DRB or BR in FR slot; extract FR once with R U R'
        ext = parse_moves("R U R'")[0]
        c = c.apply_moves(ext)
        all_moves.extend(ext)
        pk_br = (*_find_corner_pos_ori(c, 7), *_find_edge_pos_ori(c, 11))
    if pk_br not in br_tbl:
        return None
    br_sol = br_tbl[pk_br]
    c = c.apply_moves(br_sol)
    all_moves.extend(br_sol)

    # Step 2c: Solve front-right pair (DFR=4, FR=8) using precomputed <R, U, r, M> table
    fr_tbl = _get_roux_sb_pair_table()
    pk_fr = (*_find_corner_pos_ori(c, 4), *_find_edge_pos_ori(c, 8))
    if pk_fr not in fr_tbl:
        return None
    fr_sol = fr_tbl[pk_fr]
    c = c.apply_moves(fr_sol)
    all_moves.extend(fr_sol)

    return simplify_moves(all_moves)


def _solve_zz_eoline_search(cube):
    """ZZ EOLine: orient all 12 edges (eo==0) and place DF(5) + DB(7)."""
    c, norm_rot = cube.normalize_centers()
    eo_pdb = _get_eo_pdb()
    line_pdb = _get_2edge_pdb(5, 7)

    def goal(st):
        return (
            not any(st.eo)
            and st.ep[5] == 5 and st.eo[5] == 0
            and st.ep[7] == 7 and st.eo[7] == 0
        )

    def heur(st):
        p5, o5 = _find_edge_pos_ori(st, 5)
        p7, o7 = _find_edge_pos_ori(st, 7)
        return max(eo_pdb[_eo_mask(st)], line_pdb[(p5, o5, p7, o7)])

    sol = _ida_star_face18(c, goal, heur, max_depth=10)
    return simplify_moves(norm_rot + sol) if sol is not None else None


def _solve_zz_eocross_search(cube):
    """ZZ EOCross: EOLine first, then place DL(6) and DR(4) in <R, U, L, D> (preserving EO)."""
    c, norm_rot = cube.normalize_centers()
    eoline = _solve_zz_eoline_search(c)
    if eoline is None:
        return None
    c = c.apply_moves(eoline)
    all_moves = list(norm_rot) + list(eoline)

    if c.ep[4] == 4 and c.ep[6] == 6:
        return simplify_moves(all_moves)

    ruld_moves = [(b, m) for b in ("R", "U", "L", "D") for m in ("", "'", "2")]
    pdb_dlr = _get_2edge_pdb(4, 6)
    pdb_dfb = _get_2edge_pdb(5, 7)

    def goal(st):
        return st.ep[4] == 4 and st.ep[5] == 5 and st.ep[6] == 6 and st.ep[7] == 7

    def heur(st):
        p4, o4 = _find_edge_pos_ori(st, 4)
        p5, o5 = _find_edge_pos_ori(st, 5)
        p6, o6 = _find_edge_pos_ori(st, 6)
        p7, o7 = _find_edge_pos_ori(st, 7)
        return max(pdb_dlr[(p4, o4, p6, o6)], pdb_dfb[(p5, o5, p7, o7)])

    extra = _ida_star_face18(c, goal, heur, max_depth=8, allowed_moves=ruld_moves)
    if extra is None:
        return None
    all_moves.extend(extra)
    return simplify_moves(all_moves)


def _solve_zz_f2l_search(cube, user_algs=None, strict_user=False):
    """ZZ F2L: ensure DL+DR placed in <R, U, L, D>, then solve all 4 pairs strictly in <R, U, L>."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    if not (c.ep[4] == 4 and c.ep[6] == 6 and c.ep[5] == 5 and c.ep[7] == 7):
        if strict_user:
            return all_moves, sub_steps, False
        ruld_moves = [(b, m) for b in ("R", "U", "L", "D") for m in ("", "'", "2")]
        pdb_dlr = _get_2edge_pdb(4, 6)
        pdb_dfb = _get_2edge_pdb(5, 7)
        sol_dlr = _ida_star_face18(
            c,
            lambda st: st.ep[4] == 4 and st.ep[5] == 5 and st.ep[6] == 6 and st.ep[7] == 7,
            lambda st: max(
                pdb_dlr[(*_find_edge_pos_ori(st, 4), *_find_edge_pos_ori(st, 6))],
                pdb_dfb[(*_find_edge_pos_ori(st, 5), *_find_edge_pos_ori(st, 7))],
            ),
            max_depth=8,
            allowed_moves=ruld_moves,
        )
        if sol_dlr is None:
            return all_moves, sub_steps, False
        c = c.apply_moves(sol_dlr)
        all_moves.extend(sol_dlr)
        if sol_dlr:
            sub_steps.append(("ZZ Cross (DL/DR)", sol_dlr))

    f2l_moves, f2l_subs, ok = _solve_f2l_search(c, zz_rul_only=True, user_algs=user_algs, strict_user=strict_user)
    all_moves.extend(f2l_moves)
    sub_steps.extend(f2l_subs)
    return simplify_moves(all_moves), sub_steps, ok


def _solve_roux_lse_search(cube, user_algs=None, strict_user=False):
    """Roux LSE (<M, U>): 4a (Orient 6 edges) -> 4b (Solve UL/UR) -> 4c (Permute L4E + centers + AUF)."""
    c = cube
    all_moves = []
    sub_steps = []
    mu_moves = [(b, m) for b in ("M", "U") for m in ("", "'", "2")]
    lse_edges = (0, 1, 2, 3, 5, 7)  # UR, UF, UL, UB, DF, DB

    # Align U/D centers onto U/D axis first if needed
    def ud_centers_ok(st):
        return st.ct[0] in (0, 3)

    def lse_eo_ok(st):
        # All 6 LSE edges have their U/D sticker on U or D (i.e. eo == 0 when ct[0] in (0, 3))
        if not ud_centers_ok(st):
            return False
        # Wait: when ct[0] == 3 (U and D centers swapped via M2), eo==0 STILL means U/D sticker on U/D!
        return all(st.eo[i] == 0 for i in lse_edges)

    def ulur_ok(st):
        # All 6 edges oriented, UL(2) & UR(0) both in their U-layer slots (with U-corners aligned!)
        if not lse_eo_ok(st):
            return False
        # Check U-layer alignment: cp[0] == 0 and ep[0] == 0 and ep[2] == 2 (modulo U turns)
        for auf in AUF_SEQS:
            t = st.apply_moves(auf)
            if t.cp[0] == 0 and t.ep[0] == 0 and t.ep[2] == 2:
                return True
        return False

    def full_lse_ok(st):
        return st.is_solved()

    # Optional user-alg check before each sub-phase
    parsed_user = [(n, parse_moves(a)[0]) for n, a in (user_algs or []) if parse_moves(a)[0]]

    def _try_user_phase(cur, goal_fn, phase_lbl):
        if not parsed_user:
            return None
        for aname, atoks in parsed_user:
            for auf in AUF_SEQS:
                cand = simplify_moves(auf + atoks)
                nxt = cur.apply_moves(cand)
                if goal_fn(nxt):
                    return cand, f"{phase_lbl}: {aname}"
        return None

    def _bfs_mu(start, goal_fn, state_key_fn, max_depth=12):
        if goal_fn(start):
            return []
        q = deque([(start, [])])
        seen = {state_key_fn(start)}
        while q:
            cur, path = q.popleft()
            if len(path) >= max_depth:
                continue
            last_b = path[-1][0] if path else None
            for tok in mu_moves:
                if tok[0] == last_b:
                    continue
                nxt = cur.apply_move(tok)
                if goal_fn(nxt):
                    return path + [tok]
                sk = state_key_fn(nxt)
                if sk not in seen:
                    seen.add(sk)
                    q.append((nxt, path + [tok]))
        return None

    # 4a: Edge Orientation
    if not lse_eo_ok(c):
        u_hit = _try_user_phase(c, lse_eo_ok, "4a EO")
        if u_hit:
            m4a, lbl4a = u_hit
        elif not strict_user:
            m4a = _bfs_mu(
                c, lse_eo_ok,
                lambda st: (tuple(st.eo[i] for i in lse_edges), st.ct[0]),
                max_depth=10,
            )
            lbl4a = "4a EO (LSE)"
        else:
            return all_moves, sub_steps, False
        if m4a is None:
            return all_moves, sub_steps, False
        c = c.apply_moves(m4a)
        all_moves.extend(m4a)
        if m4a:
            sub_steps.append((lbl4a, m4a))

    # 4b: Solve UL & UR (preserving EO)
    if not ulur_ok(c):
        u_hit = _try_user_phase(c, ulur_ok, "4b UL/UR")
        if u_hit:
            m4b, lbl4b = u_hit
        elif not strict_user:
            def key_4b(st):
                p0, o0 = _find_edge_pos_ori(st, 0)
                p2, o2 = _find_edge_pos_ori(st, 2)
                return (p0, o0, p2, o2, st.cp[0], st.ct[0], tuple(st.eo[i] for i in lse_edges))
            m4b = _bfs_mu(c, ulur_ok, key_4b, max_depth=11)
            lbl4b = "4b UL/UR"
        else:
            return all_moves, sub_steps, False
        if m4b is None:
            return all_moves, sub_steps, False
        c = c.apply_moves(m4b)
        all_moves.extend(m4b)
        if m4b:
            sub_steps.append((lbl4b, m4b))

    # 4c: Permute remaining 4 M-slice edges + M-centers + final AUF
    if not full_lse_ok(c):
        u_hit = _try_user_phase(c, full_lse_ok, "4c L4E")
        if u_hit:
            m4c, lbl4c = u_hit
        elif not strict_user:
            def key_4c(st):
                return (st.ep, st.eo, st.cp[0], st.ct[0], st.ct[2])
            m4c = _bfs_mu(c, full_lse_ok, key_4c, max_depth=12)
            lbl4c = "4c L4E + AUF"
        else:
            return all_moves, sub_steps, False
        if m4c is None:
            return all_moves, sub_steps, False
        c = c.apply_moves(m4c)
        all_moves.extend(m4c)
        if m4c:
            sub_steps.append((lbl4c, m4c))

    return simplify_moves(all_moves), sub_steps, True


# --- Don Taylor (1980) Top-First Solvers ---

ADF_SEQS = [[], [("D", "")], [("D", "'")], [("D", "2")]]
U_CORNER_SLOTS = [
    ("URF", 0, 0, "R' D R"),
    ("UFL", 1, 1, "F' D F"),
    ("ULB", 2, 2, "L' D L"),
    ("UBR", 3, 3, "B' D B"),
]


def _solve_u_cross_search(cube):
    """Top-Layer Cross (Don Taylor Step 1): solve U-edges 0(UR), 1(UF), 2(UL), 3(UB)."""
    c, norm_rot = cube.normalize_centers()
    pdb_a = _get_2edge_pdb(0, 1)
    pdb_b = _get_2edge_pdb(2, 3)

    def goal(st):
        return (
            st.ep[0] == 0 and st.eo[0] == 0
            and st.ep[1] == 1 and st.eo[1] == 0
            and st.ep[2] == 2 and st.eo[2] == 0
            and st.ep[3] == 3 and st.eo[3] == 0
        )

    def heur(st):
        p0, o0 = _find_edge_pos_ori(st, 0)
        p1, o1 = _find_edge_pos_ori(st, 1)
        p2, o2 = _find_edge_pos_ori(st, 2)
        p3, o3 = _find_edge_pos_ori(st, 3)
        return max(pdb_a[(p0, o0, p1, o1)], pdb_b[(p2, o2, p3, o3)])

    sol = _ida_star_face18(c, goal, heur, max_depth=8)
    return simplify_moves(norm_rot + sol) if sol is not None else None


def _solve_u_fl_corners_search(cube, user_algs=None, strict_user=False):
    """Top-Layer Corners (Don Taylor Step 2): solve U-corners 0, 1, 2, 3 preserving U-cross."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    builtin_uc_algs = [
        ("Case A (Front -> UFR)", "F D F'"),
        ("Case B (Right -> UFR)", "R' D' R"),
        ("Case C (Down -> UFR)", "R' D R D2 R' D' R"),
        ("Extract UFR -> DFR", "R' D R"),
    ]
    pool = []
    if user_algs:
        for n, a in user_algs:
            t, _ = parse_moves(a)
            if t:
                pool.append((n, t, True))
    if not strict_user:
        for n, a in builtin_uc_algs:
            pool.append((n, parse_moves(a)[0], False))

    def _ucross_ok(st):
        return all(st.ep[i] == i and st.eo[i] == 0 for i in (0, 1, 2, 3))

    def _uc_ok(st, ci):
        return st.cp[ci] == ci and st.co[ci] == 0

    # Auto-detect slot extractors for U-corners (0, 1, 2, 3) from pool (prefers user algs)
    u_extractors = {0: [], 1: [], 2: [], 3: []}
    for aname, atoks, is_user in pool:
        for q_rot in range(4):
            rtoks = rotate_moves_y(atoks, q_rot)
            eff, _ = SOLVED_CUBE.apply_moves(rtoks).normalize_centers()
            if not _ucross_ok(eff):
                continue
            changed_u = [ci for ci in (0, 1, 2, 3) if eff.cp[ci] != ci or eff.co[ci] != 0]
            if len(changed_u) == 1:
                tgt = changed_u[0]
                if eff.cp[tgt] != tgt:
                    u_extractors[tgt].append((0 if is_user else 1, len(rtoks), rtoks))
    for tgt in u_extractors:
        u_extractors[tgt].sort(key=lambda x: (x[0], x[1]))

    solved = [s for s in U_CORNER_SLOTS if _uc_ok(c, s[1])]
    unsolved = [s for s in U_CORNER_SLOTS if not _uc_ok(c, s[1])]

    while unsolved:
        best = None
        for slot in unsolved:
            sname, ci, yq, fallback_ext = slot
            real_cp, _ = _find_corner_pos_ori(c, ci)
            prefixes = [[]]
            if real_cp in (0, 1, 2, 3):
                cands = u_extractors.get(real_cp, [])
                if cands:
                    prefixes = [cands[0][2]]
                elif not strict_user:
                    prefixes = [parse_moves(U_CORNER_SLOTS[real_cp][3])[0]]

            for pref in prefixes:
                base_c = c.apply_moves(pref)
                for aname, atoks, is_user in pool:
                    stoks = rotate_moves_y(atoks, yq)
                    for adf in ADF_SEQS:
                        nxt, nrot = base_c.apply_moves(adf + stoks).normalize_centers()
                        if _uc_ok(nxt, ci) and _ucross_ok(nxt) and all(_uc_ok(nxt, s[1]) for s in solved):
                            fm = simplify_moves(pref + adf + stoks + nrot)
                            score = (0 if is_user else 1, len(fm))
                            if best is None or score < best[0]:
                                best = (score, slot, fm, f"Top Corner {sname}: {aname}")
        if best is None:
            return simplify_moves(all_moves), sub_steps, False
        _sc, slot, fm, lbl = best
        c = c.apply_moves(fm)
        all_moves.extend(fm)
        sub_steps.append((lbl, fm))
        solved.append(slot)
        unsolved.remove(slot)

    return simplify_moves(all_moves), sub_steps, True


# --- Petrus Method Solvers ---

def _get_urf_2piece_pdb(key_name, kind_a, idx_a, kind_b, idx_b):
    """Build exact distance PDB under <U, R, F> for 2 pieces (corner/edge combinations)."""
    if key_name in _PDB_CACHE:
        return _PDB_CACHE[key_name]
    urf_moves = [(b, m) for b in ("U", "R", "F") for m in ("", "'", "2")]
    fwd = []
    for tok in urf_moves:
        mcp, mco, mep, meo, _ = MOVE_TABLES[tok]
        fc_p, fc_o = [0] * 8, [0] * 8
        for ns in range(8):
            fc_p[mcp[ns]] = ns
            fc_o[mcp[ns]] = mco[ns]
        fe_p, fe_o = [0] * 12, [0] * 12
        for ns in range(12):
            fe_p[mep[ns]] = ns
            fe_o[mep[ns]] = meo[ns]
        fwd.append((fc_p, fc_o, fe_p, fe_o))

    start = (idx_a, 0, idx_b, 0)
    dist = {start: 0}
    q = deque([start])
    while q:
        p1, o1, p2, o2 = q.popleft()
        d = dist[(p1, o1, p2, o2)] + 1
        for fc_p, fc_o, fe_p, fe_o in fwd:
            if kind_a == "c":
                np1, no1 = fc_p[p1], (o1 + fc_o[p1]) % 3
            else:
                np1, no1 = fe_p[p1], o1 ^ fe_o[p1]
            if kind_b == "c":
                np2, no2 = fc_p[p2], (o2 + fc_o[p2]) % 3
            else:
                np2, no2 = fe_p[p2], o2 ^ fe_o[p2]
            ns = (np1, no1, np2, no2)
            if ns not in dist:
                dist[ns] = d
                q.append(ns)
    _PDB_CACHE[key_name] = dist
    return dist


def _solve_petrus_2x2x2_search(cube):
    """Petrus Step 1: 2x2x2 Block in DBL (DL=6, DB=7, BL=10, DBL=6)."""
    c, norm_rot = cube.normalize_centers()
    pdb_e1 = _get_2edge_pdb(6, 7)
    pdb_e2 = _get_2edge_pdb(6, 10)
    pdb_c1 = _get_corner_edge_pdb(6, 6)
    pdb_c2 = _get_corner_edge_pdb(6, 7)
    pdb_c3 = _get_corner_edge_pdb(6, 10)

    def goal(st):
        return (
            st.cp[6] == 6 and st.co[6] == 0
            and st.ep[6] == 6 and st.eo[6] == 0
            and st.ep[7] == 7 and st.eo[7] == 0
            and st.ep[10] == 10 and st.eo[10] == 0
        )

    def heur(st):
        p6, o6 = _find_edge_pos_ori(st, 6)
        p7, o7 = _find_edge_pos_ori(st, 7)
        p10, o10 = _find_edge_pos_ori(st, 10)
        cp6, co6 = _find_corner_pos_ori(st, 6)
        return max(
            pdb_e1[(p6, o6, p7, o7)],
            pdb_e2[(p6, o6, p10, o10)],
            pdb_c1[(cp6, co6, p6, o6)],
            pdb_c2[(cp6, co6, p7, o7)],
            pdb_c3[(cp6, co6, p10, o10)],
        )

    sol = _ida_star_face18(c, goal, heur, max_depth=9)
    return simplify_moves(norm_rot + sol) if sol is not None else None


def _solve_petrus_2x2x3_search(cube):
    """Petrus Step 2: Expand DBL 2x2x2 to Left 2x2x3 (+ DF=5, FL=9, DLF=5) strictly in <U, R, F>."""
    c, norm_rot = cube.normalize_centers()
    urf_moves = [(b, m) for b in ("U", "R", "F") for m in ("", "'", "2")]
    pdb_ee = _get_urf_2piece_pdb("urf_df_fl", "e", 5, "e", 9)
    pdb_c1 = _get_urf_2piece_pdb("urf_dlf_df", "c", 5, "e", 5)
    pdb_c2 = _get_urf_2piece_pdb("urf_dlf_fl", "c", 5, "e", 9)

    def goal(st):
        return (
            st.cp[5] == 5 and st.co[5] == 0
            and st.ep[5] == 5 and st.eo[5] == 0
            and st.ep[9] == 9 and st.eo[9] == 0
        )

    def heur(st):
        cp5, co5 = _find_corner_pos_ori(st, 5)
        p5, o5 = _find_edge_pos_ori(st, 5)
        p9, o9 = _find_edge_pos_ori(st, 9)
        return max(
            pdb_ee.get((p5, o5, p9, o9), 10),
            pdb_c1.get((cp5, co5, p5, o5), 10),
            pdb_c2.get((cp5, co5, p9, o9), 10),
        )

    sol = _ida_star_face18(c, goal, heur, max_depth=11, allowed_moves=urf_moves)
    return simplify_moves(norm_rot + sol) if sol is not None else None


def _solve_petrus_eo_search(cube):
    """Petrus Step 3: Orient all 7 remaining edges preserving Left 2x2x3 block."""
    c, norm_rot = cube.normalize_centers()
    if not any(c.eo):
        return simplify_moves(norm_rot)

    # All of these 100% preserve Left 2x2x3 (DL, DB, BL, DF, FL, DBL, DLF)!
    eo_gens = [
        parse_moves(s)[0] for s in (
            "U", "U'", "U2",
            "R", "R'", "R2",
            "F' U F", "F' U' F", "F' U2 F",
            "F R' F' R", "R' F R F'",
        )
    ]
    rem_edges = (0, 1, 2, 3, 4, 8, 11)

    def key(st):
        return tuple(st.eo[i] for i in rem_edges)

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        if len(path) >= 14:
            continue
        for g in eo_gens:
            nxt = cur.apply_moves(g)
            if not any(nxt.eo):
                return simplify_moves(norm_rot + path + g)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


def _solve_petrus_f2l_search(cube, user_algs=None, strict_user=False):
    """Petrus Step 4: Finish DR(4) + BR(7,11) + FR(4,8) strictly in <R, U> preserving 2x2x3 + EO."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    # 4a: Solve DR(4) edge in <R, U>
    if not (c.ep[4] == 4 and c.eo[4] == 0):
        ru_moves = [(b, m) for b in ("R", "U") for m in ("", "'", "2")]
        q = deque([(c, [])])
        seen = {_find_edge_pos_ori(c, 4)}
        dr_sol = None
        while q:
            cur, path = q.popleft()
            if cur.ep[4] == 4 and cur.eo[4] == 0:
                dr_sol = path
                break
            if len(path) >= 6:
                continue
            lb = path[-1][0] if path else None
            for tok in ru_moves:
                if tok[0] == lb:
                    continue
                nxt = cur.apply_move(tok)
                k = _find_edge_pos_ori(nxt, 4)
                if k not in seen:
                    seen.add(k)
                    q.append((nxt, path + [tok]))
        if dr_sol is None:
            return simplify_moves(all_moves), sub_steps, False
        c = c.apply_moves(dr_sol)
        all_moves.extend(dr_sol)
        if dr_sol:
            sub_steps.append(("DR Edge (<R, U>)", dr_sol))

    # 4b: Solve remaining 2 F2L slots (BR and FR) strictly in <R, U> via ZZ F2L search!
    f2l_m, f2l_subs, ok = _solve_f2l_search(c, zz_rul_only=True, user_algs=user_algs, strict_user=strict_user)
    all_moves.extend(f2l_m)
    sub_steps.extend(f2l_subs)
    return simplify_moves(all_moves), sub_steps, ok


# --- Mehta (Mehta-OS) Solvers ---

def _solve_mehta_fb_search(cube):
    """Mehta Step 1: 1x2x3 First Block on D-Left (DL=6, DF=5, DB=7, DLF=5, DBL=6)."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)

    # 1a: Solve back-left square (DL=6, DB=7, DBL=6)
    pdb_e = _get_2edge_pdb(6, 7)
    pdb_c1 = _get_corner_edge_pdb(6, 6)
    pdb_c2 = _get_corner_edge_pdb(6, 7)

    def goal_a(st):
        return (
            st.ep[6] == 6 and st.eo[6] == 0
            and st.ep[7] == 7 and st.eo[7] == 0
            and st.cp[6] == 6 and st.co[6] == 0
        )

    def heur_a(st):
        p6, o6 = _find_edge_pos_ori(st, 6)
        p7, o7 = _find_edge_pos_ori(st, 7)
        cp6, co6 = _find_corner_pos_ori(st, 6)
        return max(pdb_e[(p6, o6, p7, o7)], pdb_c1[(cp6, co6, p6, o6)], pdb_c2[(cp6, co6, p7, o7)])

    sol_a = _ida_star_face18(c, goal_a, heur_a, max_depth=10)
    if sol_a is None:
        return None
    c = c.apply_moves(sol_a)
    all_moves.extend(sol_a)

    # 1b: Solve front-left pair on D (DF=5, DLF=5) strictly in <U, R, F> (never breaks DL, DB, DBL!)
    # Only BL(10) is outside <U, R, F>; if DF(5) is trapped at BL(10), pull it to U via u2 R U R' u2 (preserves DL, DB, DBL!).
    if _find_edge_pos_ori(c, 5)[0] == 10:
        pull = parse_moves("u2 R U R' u2")[0]
        c = c.apply_moves(pull)
        all_moves.extend(pull)

    urf_moves = [(b, m) for b in ("U", "R", "F") for m in ("", "'", "2")]
    pdb_b = _get_urf_2piece_pdb("urf_dlf_df", "c", 5, "e", 5)

    def goal_b(st):
        return st.ep[5] == 5 and st.eo[5] == 0 and st.cp[5] == 5 and st.co[5] == 0

    def heur_b(st):
        cp5, co5 = _find_corner_pos_ori(st, 5)
        p5, o5 = _find_edge_pos_ori(st, 5)
        return pdb_b.get((cp5, co5, p5, o5), 11)

    sol_b = _ida_star_face18(c, goal_b, heur_b, max_depth=12, allowed_moves=urf_moves)
    if sol_b is None:
        return None
    all_moves.extend(sol_b)
    return simplify_moves(all_moves)


def _solve_mehta_3qb_search(cube):
    """Mehta Step 2: 3/4 Belt (3QB) — place BL(10), FL(9), BR(11) preserving Mehta FB via <U, R, u>."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    def _fb_ok(st):
        return (
            all(st.ep[i] == i and st.eo[i] == 0 for i in (5, 6, 7))
            and all(st.cp[i] == i and st.co[i] == 0 for i in (5, 6))
            and st.ct == (0, 1, 2, 3, 4, 5)
        )

    # Pure <U, R, u> macros that ALWAYS preserve Mehta FB and return centers to (0..5)!
    # Key: u^k (R-insert) u^-k touches ONLY the E-slot rotated into FR/BR + U/R!
    slot_macros = {
        11: [parse_moves(s)[0] for s in ("R' U R", "R' U' R", "R' U2 R", "R U R'", "R U' R'", "R U2 R'", "R2 U R2", "R' U' R U R' U R")],
        10: [parse_moves(s)[0] for s in ("u R' U R u'", "u R' U' R u'", "u R' U2 R u'", "u2 R U R' u2", "u2 R U' R' u2", "u2 R U2 R' u2")],
        9:  [parse_moves(s)[0] for s in ("u' R U R' u", "u' R U' R' u", "u' R U2 R' u", "u2 R' U R u2", "u2 R' U' R u2", "u2 R' U2 R u2")],
        8:  [parse_moves(s)[0] for s in ("R U R'", "R U' R'", "R U2 R'")],
    }
    # Plus simple F' U F / F' U' F (which also preserve Mehta FB + BL + FL + BR and flip FR!)
    base_gens = [parse_moves(s)[0] for s in ("U", "U'", "U2", "R U R'", "R U' R'", "R U2 R'", "F' U F", "F' U' F", "F' U2 F")]

    solved_belt = []
    for ei, ename in ((10, "BL"), (9, "FL"), (11, "BR")):
        if c.ep[ei] == ei and c.eo[ei] == 0:
            solved_belt.append(ei)
            continue

        # Build generator set that preserves Mehta FB AND all already-solved belt edges
        gens = list(base_gens)
        for cand_slot in (10, 9, 11, 8):
            if cand_slot not in solved_belt:
                gens.extend(slot_macros[cand_slot])
        # Also allow pulling edge out of DR(4) via R2
        if 11 not in solved_belt:
            gens.extend([parse_moves("R")[0], parse_moves("R'")[0], parse_moves("R2")[0]])
        else:
            gens.append(parse_moves("R U2 R' U' R U' R'")[0])

        # Filter to gens that preserve solved_belt + FB
        safe_gens = []
        for g in gens:
            t = SOLVED_CUBE.apply_moves(g)
            if _fb_ok(t) and all(t.ep[s] == s and t.eo[s] == 0 for s in solved_belt):
                safe_gens.append(g)

        q = deque([(c, [])])
        seen = {_find_edge_pos_ori(c, ei)}
        found_m = None
        while q:
            cur, path = q.popleft()
            if cur.ep[ei] == ei and cur.eo[ei] == 0:
                found_m = path
                break
            if len(path) >= 12:
                continue
            for g in safe_gens:
                nxt = cur.apply_moves(g)
                k = _find_edge_pos_ori(nxt, ei)
                if k not in seen:
                    seen.add(k)
                    q.append((nxt, path + g))
        if found_m is None:
            return simplify_moves(all_moves), sub_steps, False
        c = c.apply_moves(found_m)
        all_moves.extend(found_m)
        sub_steps.append((f"3QB {ename}", found_m))
        solved_belt.append(ei)

    return simplify_moves(all_moves), sub_steps, True


def _solve_mehta_eole_search(cube):
    """Mehta Step 3: EOLE — solve FR(8) belt edge AND orient all remaining edges preserving FB + 3QB."""
    c, norm_rot = cube.normalize_centers()
    if c.ep[8] == 8 and c.eo[8] == 0 and not any(c.eo):
        return simplify_moves(norm_rot)

    # Every one of these macros 100% preserves Mehta FB (DL, DF, DB, DLF, DBL) + 3QB (BL, FL, BR)!
    # R2 U* R2 brings DR(4) into U so FR(8) or misoriented DR(4) can always be reached and oriented.
    eole_gens = [
        parse_moves(s)[0] for s in (
            "U", "U'", "U2",
            "R U R'", "R U' R'", "R U2 R'",
            "R2 U R2", "R2 U' R2", "R2 U2 R2",
            "F' U F", "F' U' F", "F' U2 F",
            "R' F R F'", "F R' F' R",
        )
    ]
    rem = (0, 1, 2, 3, 4, 8)

    def key(st):
        return (_find_edge_pos_ori(st, 8), tuple(st.eo[i] for i in rem))

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        if len(path) >= 24:
            continue
        for g in eole_gens:
            nxt = cur.apply_moves(g)
            if nxt.ep[8] == 8 and nxt.eo[8] == 0 and not any(nxt.eo):
                return simplify_moves(norm_rot + path + g)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


def _solve_mehta_6co_search(cube):
    """Mehta Step 4: 6CO — orient all 6 remaining corners preserving FB + full E-belt + EO."""
    c, norm_rot = cube.normalize_centers()
    six_c = (0, 1, 2, 3, 4, 7)
    if all(c.co[i] == 0 for i in six_c):
        return simplify_moves(norm_rot)

    gens = [
        parse_moves(s)[0] for s in (
            "U", "U'", "U2",
            "R2 U R2", "R2 U' R2", "R2 U2 R2",
            "R U R' U R U2 R'",
            "R U2 R' U' R U' R'",
            "R U2 R' U' R U R' U' R U' R'",
            "R U2 R2 U' R2 U' R2 U2 R",
            "R2 D R' U2 R D' R' U2 R'",
            "r U R' U' r' F R F'",
            "F' r U R' U' r' F R",
        )
    ]

    def key(st):
        return tuple(st.co[i] for i in six_c)

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        for g in gens:
            nxt = cur.apply_moves(g)
            if all(nxt.co[i] == 0 for i in six_c):
                return simplify_moves(norm_rot + path + g)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


def _solve_mehta_6cp_search(cube):
    """Mehta Step 5: 6CP — permute all 6 remaining corners preserving FB + full E-belt + EO + CO."""
    c, norm_rot = cube.normalize_centers()
    six_c = (0, 1, 2, 3, 4, 7)

    def _goal(st):
        if not (st.cp[4] == 4 and st.cp[7] == 7):
            return False
        for auf in AUF_SEQS:
            t = st.apply_moves(auf)
            if all(t.cp[i] == i for i in (0, 1, 2, 3)):
                return True
        return False

    if _goal(c):
        return simplify_moves(norm_rot)

    gens = [
        parse_moves(s)[0] for s in (
            "U", "U'", "U2",
            "R2 U R2", "R2 U' R2", "R2 U2 R2",
            "R U R' F' R U R' U' R' F R2 U' R'",
            "F R U' R' U' R U R' F' R U R' U' R' F R F'",
        )
    ]

    def key(st):
        return tuple(st.cp[i] for i in six_c)

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        for g in gens:
            nxt = cur.apply_moves(g)
            if _goal(nxt):
                return simplify_moves(norm_rot + path + g)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


def _solve_mehta_l5ep_search(cube):
    """Mehta Step 6: L5EP — permute last 5 oriented edges (UR, UF, UL, UB, DR) + AUF to solve cube."""
    c, norm_rot = cube.normalize_centers()
    for auf in AUF_SEQS:
        if c.apply_moves(auf).is_solved():
            return simplify_moves(norm_rot + auf)

    gens = [
        parse_moves(s)[0] for s in (
            "U", "U'", "U2",
            "R' U' R U R U R U' R' U'",
            "U R U R' U' R' U' R' U R",
            "R U' R U R U R U' R' U' R2",
            "R2 U R U R' U' R' U' R' U R'",
            "M2 U M2 U2 M2 U M2",
            "M' U M2 U M2 U M' U2 M2",
        )
    ]

    def key(st):
        return (st.cp[0], st.ep[0], st.ep[1], st.ep[2], st.ep[3], st.ep[4])

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        for g in gens:
            nxt = cur.apply_moves(g)
            for auf in AUF_SEQS:
                if nxt.apply_moves(auf).is_solved():
                    return simplify_moves(norm_rot + path + g + auf)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


# --- Corners-First (Waterman / Classic 3x3) Solvers ---

def _get_2corner_pdb(c1, c2):
    """Exact face-turn PDB for any 2 corners (504 states, instant)."""
    key = ("2c", c1, c2)
    if key in _PDB_CACHE:
        return _PDB_CACHE[key]
    fwd = []
    for tok in FACE_MOVES_18:
        mcp, mco, _, _, _ = MOVE_TABLES[tok]
        fp, fo = [0] * 8, [0] * 8
        for ns in range(8):
            fp[mcp[ns]] = ns
            fo[mcp[ns]] = mco[ns]
        fwd.append((fp, fo))
    start = (c1, 0, c2, 0)
    dist = {start: 0}
    q = deque([start])
    while q:
        p1, o1, p2, o2 = q.popleft()
        d = dist[(p1, o1, p2, o2)] + 1
        for fp, fo in fwd:
            ns = (fp[p1], (o1 + fo[p1]) % 3, fp[p2], (o2 + fo[p2]) % 3)
            if ns not in dist:
                dist[ns] = d
                q.append(ns)
    _PDB_CACHE[key] = dist
    return dist


def _solve_cf_corners_search(cube, user_algs=None, strict_user=False):
    """Corners-First Step 1: Solve all 8 corners (D-corners via IDA* + U-corners via 1-look CMLL)."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []

    # 1a: Solve all 4 D-corners (4, 5, 6, 7)
    if not all(c.cp[i] == i and c.co[i] == 0 for i in (4, 5, 6, 7)):
        pdb_a = _get_2corner_pdb(4, 5)
        pdb_b = _get_2corner_pdb(6, 7)

        def goal_d(st):
            return all(st.cp[i] == i and st.co[i] == 0 for i in (4, 5, 6, 7))

        def heur_d(st):
            p4, o4 = _find_corner_pos_ori(st, 4)
            p5, o5 = _find_corner_pos_ori(st, 5)
            p6, o6 = _find_corner_pos_ori(st, 6)
            p7, o7 = _find_corner_pos_ori(st, 7)
            return max(pdb_a[(p4, o4, p5, o5)], pdb_b[(p6, o6, p7, o7)])

        d_sol = _ida_star_face18(c, goal_d, heur_d, max_depth=9)
        if d_sol is None:
            return simplify_moves(all_moves), sub_steps, False
        c = c.apply_moves(d_sol)
        all_moves.extend(d_sol)
        if d_sol:
            sub_steps.append(("D-Layer Corners", d_sol))

    # 1b: Solve U-corners (0, 1, 2, 3) preserving D-corners using user_algs or Full CMLL
    algs_pool = user_algs if user_algs else BUILTIN_ALG_SETS["roux_full_cmll_kian"]["algs"]
    u_stage = {
        "goal_fn": lambda st: all(st.cp[i] == i and st.co[i] == 0 for i in range(8)),
        "preserve_fn": lambda st: all(st.cp[i] == i and st.co[i] == 0 for i in (4, 5, 6, 7)),
        "mask_key_fn": lambda st: (st.cp[:4], st.co[:4]),
        "allow_post_auf": True,
    }
    ok, u_sol, u_lbls = _solve_with_alg_pool(c, u_stage, algs_pool, max_depth=2, allow_override=False)
    if not ok:
        return simplify_moves(all_moves), sub_steps, False
    all_moves.extend(u_sol)
    if u_sol:
        sub_steps.append(("U-Corners: " + " + ".join(u_lbls), u_sol))
    return simplify_moves(all_moves), sub_steps, True


def _get_cf_lr_slot_macros():
    """Precompute short corner-preserving edge macros for Corners-First L/R edge insertion."""
    if "cf_lr_macros" in _PDB_CACHE:
        return _PDB_CACHE["cf_lr_macros"]

    # Base pure 8-move commutators [A, B] that preserve ALL 8 corners & 6 centers and touch ONLY UL(2)/UR(0) + M-slice!
    ul_cores = [
        "U' M U M U' M' U M'",
        "M U' M U M' U' M' U",
        "U' M U M' U' M' U M",
        "M' U' M U M U' M' U",
        "U' M U M2 U' M' U M2",
        "M2 U' M U M2 U' M' U",
    ]
    ur_cores = [
        "U M U' M U M' U' M'",
        "M U M U' M' U M' U'",
        "U M U' M' U M' U' M",
        "M' U M U' M U M' U'",
        "U M U' M2 U M' U' M2",
        "M2 U M U' M2 U M' U'",
    ]
    m_cores = [
        "M' U2 M U2", "M U2 M' U2",
        "U2 M' U2 M", "U2 M U2 M'",
        "E2 M E2 M'", "E2 M' E2 M",
    ]

    # Conjugate L-cores onto each L-slot (2=UL, 9=FL, 6=DL, 10=BL) and R-cores onto each R-slot (0=UR, 8=FR, 4=DR, 11=BR)
    slot_setups = {
        2:  ("", ul_cores),
        9:  ("L'", ul_cores),
        6:  ("L2", ul_cores),
        10: ("L", ul_cores),
        0:  ("", ur_cores),
        8:  ("R", ur_cores),
        4:  ("R2", ur_cores),
        11: ("R'", ur_cores),
    }
    by_slot = {}
    for ei, (sup, cores) in slot_setups.items():
        stoks = parse_moves(sup)[0]
        inv_s = invert_moves(stoks)
        mlist = []
        for cs in cores:
            full = simplify_moves(stoks + parse_moves(cs)[0] + inv_s)
            eff = SOLVED_CUBE.apply_moves(full)
            # Keep only macros that preserve ALL 8 corners & centers AND touch only slot ei + M-slice (1,3,5,7)
            if eff.cp == tuple(range(8)) and eff.co == (0,) * 8 and eff.ct == (0, 1, 2, 3, 4, 5):
                touched = {k for k in range(12) if eff.ep[k] != k or eff.eo[k] != 0}
                if ei in touched and touched.issubset({ei, 1, 3, 5, 7}):
                    mlist.append(full)
        by_slot[ei] = mlist

    m_only = []
    for cs in m_cores:
        full = parse_moves(cs)[0]
        eff = SOLVED_CUBE.apply_moves(full)
        if eff.cp == tuple(range(8)) and eff.co == (0,) * 8 and eff.ct == (0, 1, 2, 3, 4, 5):
            touched = {k for k in range(12) if eff.ep[k] != k or eff.eo[k] != 0}
            if touched.issubset({1, 3, 5, 7}):
                m_only.append(full)

    # Also add a pure 2-edge flip for (ei, UF) = conjugate (M' U)*3... or (M' U M' U M' U2 M U M U M U2)
    flip_uf_ub = parse_moves("M' U M' U M' U2 M U M U M U2")[0]
    m_only.append(flip_uf_ub)

    res = (by_slot, m_only)
    _PDB_CACHE["cf_lr_macros"] = res
    return res


def _solve_cf_lr_edges_search(cube):
    """Corners-First Step 2: Solve all 8 L/R edges (UL, DL, FL, BL, UR, DR, FR, BR) preserving all 8 corners."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    sub_steps = []
    by_slot, m_only = _get_cf_lr_slot_macros()

    lr_order = [
        (2, "UL"), (9, "FL"), (6, "DL"), (10, "BL"),
        (0, "UR"), (8, "FR"), (4, "DR"), (11, "BR"),
    ]
    m_slots = {1, 3, 5, 7}

    for ei, ename in lr_order:
        if c.ep[ei] == ei and c.eo[ei] == 0:
            continue

        # If edge ei is currently parked in another unsolved L/R slot, pop it into the M-slice first
        cur_p, _ = _find_edge_pos_ori(c, ei)
        pop_moves = []
        if cur_p not in m_slots and cur_p != ei:
            for mseq in by_slot[cur_p]:
                nxt = c.apply_moves(mseq)
                np_, _ = _find_edge_pos_ori(nxt, ei)
                if np_ in m_slots:
                    pop_moves = mseq
                    c = nxt
                    break

        # Now ei is in {ei, 1, 3, 5, 7}; BFS over (slot_macros[ei] + m_only) — only 10 states!
        gens = by_slot[ei] + m_only
        q = deque([(c, [])])
        seen = {_find_edge_pos_ori(c, ei)}
        ins_moves = None
        while q:
            cur, path = q.popleft()
            if cur.ep[ei] == ei and cur.eo[ei] == 0:
                ins_moves = path
                break
            if len(path) >= 24:
                continue
            for g in gens:
                nxt = cur.apply_moves(g)
                k = _find_edge_pos_ori(nxt, ei)
                if k not in seen:
                    seen.add(k)
                    q.append((nxt, path + g))
        if ins_moves is None:
            return simplify_moves(all_moves), sub_steps, False
        c = c.apply_moves(ins_moves)
        step_m = simplify_moves(pop_moves + ins_moves)
        all_moves.extend(step_m)
        sub_steps.append((f"Edge {ename}", step_m))

    return simplify_moves(all_moves), sub_steps, True


def _solve_cf_mid_edges_search(cube):
    """Corners-First Step 3: Solve the 4 M-slice edges (UF, UB, DF, DB) + M-centers preserving all 8 corners & 8 L/R edges."""
    c = cube
    if c.is_solved():
        return []
    gens = [
        parse_moves(s)[0] for s in (
            "M", "M'", "M2",
            "M' U2 M U2", "M U2 M' U2",
            "U2 M' U2 M", "U2 M U2 M'",
            "E2 M E2 M'", "E2 M' E2 M",
            "M' U M' U M' U2 M U M U M U2",
            "U2 M' U M' U M' U2 M U M U M",
        )
    ]

    def key(st):
        return (st.ep[1], st.eo[1], st.ep[3], st.eo[3], st.ep[5], st.eo[5], st.ep[7], st.eo[7], st.ct[0])

    q = deque([(c, [])])
    seen = {key(c)}
    while q:
        cur, path = q.popleft()
        if len(path) >= 32:
            continue
        for g in gens:
            nxt = cur.apply_moves(g)
            if nxt.is_solved():
                return simplify_moves(path + g)
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + g))
    return None


# --- Blindfolded: Old Pochmann (3BLD) with Authentic Speffz Letter-Pair Memo ---

_OP_EDGE_CORES = {
    "T":  parse_moves("R U R' U' R' F R2 U' R' U' R U R' F'")[0],
    "Jb": parse_moves("R U R' F' R U R' U' R' F R2 U' R' U'")[0],
    "Ja": parse_moves("U2 L' U' L F L' U' L U L F' L2 U L U'")[0],
}
_OP_PARITY_RA = parse_moves("R U' R' U' R U R D R' U' R D' R' U2 R' U'")[0]
_OP_CORNER_MOD_Y = parse_moves("R U' R' U' R U R' F' R U R' U' R' F R")[0]

# Verified 22/22 Speffz Edge Targets for UR buffer (B/M): (slot, ori) -> (speffz_letter, setup_str, core_key)
_OP_EDGE_TABLE = {
    (1, 0):  ("C", "",           "Jb"),
    (1, 1):  ("I", "l D' L2",    "T"),
    (2, 0):  ("D", "",           "T"),
    (2, 1):  ("E", "L d' L",     "T"),
    (3, 0):  ("A", "",           "Ja"),
    (3, 1):  ("Q", "l' D L2",    "T"),
    (4, 0):  ("V", "D2 L2",      "T"),
    (4, 1):  ("O", "D2 L d L'",  "T"),
    (5, 0):  ("U", "D' L2",      "T"),
    (5, 1):  ("K", "l D L2",     "T"),
    (6, 0):  ("X", "L2",         "T"),
    (6, 1):  ("G", "L d L'",     "T"),
    (7, 0):  ("W", "D L2",       "T"),
    (7, 1):  ("S", "l' D' L2",   "T"),
    (8, 0):  ("J", "d2 L",       "T"),
    (8, 1):  ("P", "d' L'",      "T"),
    (9, 0):  ("L", "L'",         "T"),
    (9, 1):  ("F", "d' L",       "T"),
    (10, 0): ("R", "L",          "T"),
    (10, 1): ("H", "d L'",       "T"),
    (11, 0): ("T", "d2 L'",      "T"),
    (11, 1): ("N", "d L",        "T"),
}

# Verified 21/21 Speffz Corner Targets for ULB-L ('E') buffer: (slot, co_in_buffer) -> (speffz_letter, setup_str)
_OP_CORNER_TABLE = {
    (0, 0): ("M", "F"),
    (0, 1): ("C", "R2 D'"),
    (0, 2): ("J", "R'"),
    (1, 0): ("I", "F R'"),
    (1, 1): ("D", "F2"),
    (1, 2): ("F", "F' D"),
    (3, 0): ("Q", "R D'"),
    (3, 1): ("B", "R2"),
    (3, 2): ("N", "R' F"),
    (4, 0): ("K", "R' D'"),
    (4, 1): ("V", ""),
    (4, 2): ("P", "R F"),
    (5, 0): ("G", "F'"),
    (5, 1): ("U", "D"),
    (5, 2): ("L", "F2 R'"),
    (6, 0): ("S", "D F'"),
    (6, 1): ("X", "D2"),
    (6, 2): ("H", "D' R"),
    (7, 0): ("O", "R2 F"),
    (7, 1): ("W", "D'"),
    (7, 2): ("T", "R"),
}


def _format_speffz_pairs(letters):
    if not letters:
        return "(None — Already Solved)"
    pairs = ["".join(letters[i:i + 2]) for i in range(0, len(letters), 2)]
    return " ".join(pairs)


def _solve_bld_op_edges(cube):
    """Old Pochmann 3BLD Step 1: Solve all 12 edges from UR buffer (B) using T / Ja / Jb perms."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    memo = []
    guard = 0

    while guard < 30:
        if all(c.ep[i] == i and c.eo[i] == 0 for i in range(12)):
            break
        guard += 1
        p = c.ep[0]
        o = c.eo[0]
        if p == 0:
            # Buffer piece is in UR; cycle-break to the first unsolved non-buffer edge
            nxt_slot = next((i for i in range(1, 12) if c.ep[i] != i or c.eo[i] != 0), None)
            if nxt_slot is None:
                break
            tgt = (nxt_slot, 0)
        else:
            tgt = (p, o)

        ltr, sup_str, core_key = _OP_EDGE_TABLE[tgt]
        sup_toks = parse_moves(sup_str)[0]
        seq = simplify_moves(sup_toks + _OP_EDGE_CORES[core_key] + invert_moves(sup_toks))
        c = c.apply_moves(seq)
        all_moves.extend(seq)
        memo.append(ltr)

    ok = all(c.ep[i] == i and c.eo[i] == 0 for i in range(12))
    lbl = f"Edge Memo ({len(memo)} swaps): {_format_speffz_pairs(memo)}"
    return simplify_moves(all_moves), [lbl], ok


def _solve_bld_op_parity(cube):
    """Old Pochmann 3BLD Step 2: Check for odd corner/edge parity and apply Ra-perm if needed."""
    c, norm_rot = cube.normalize_centers()
    # Count permutation parity of corners: odd number of transpositions means parity is present!
    visited = [False] * 8
    swaps = 0
    for i in range(8):
        if not visited[i]:
            cur = i
            clen = 0
            while not visited[cur]:
                visited[cur] = True
                cur = c.cp[cur]
                clen += 1
            if clen > 1:
                swaps += clen - 1
    if swaps % 2 == 1:
        seq = simplify_moves(list(norm_rot) + _OP_PARITY_RA)
        return seq, ["Parity Detected -> Ra Perm"], True
    return list(norm_rot), ["No Parity (Even Swaps)"], True


def _solve_bld_op_corners(cube):
    """Old Pochmann 3BLD Step 3: Solve all 8 corners from ULB buffer (E) using Modified Y-perm."""
    c, norm_rot = cube.normalize_centers()
    all_moves = list(norm_rot)
    memo = []
    guard = 0

    while guard < 24:
        if all(c.cp[i] == i and c.co[i] == 0 for i in range(8)):
            break
        guard += 1
        p = c.cp[2]
        o = c.co[2]
        if p == 2:
            # Buffer piece is in ULB; cycle-break to first unsolved non-buffer corner
            nxt_slot = next((i for i in range(8) if i != 2 and (c.cp[i] != i or c.co[i] != 0)), None)
            if nxt_slot is None:
                break
            tgt = (nxt_slot, 1)  # Shoot to U/D sticker (V, C, D, B, U, X, W)
        else:
            tgt = (p, o)

        ltr, sup_str = _OP_CORNER_TABLE[tgt]
        sup_toks = parse_moves(sup_str)[0]
        seq = simplify_moves(sup_toks + _OP_CORNER_MOD_Y + invert_moves(sup_toks))
        c = c.apply_moves(seq)
        all_moves.extend(seq)
        memo.append(ltr)

    ok = c.is_solved()
    lbl = f"Corner Memo ({len(memo)} swaps): {_format_speffz_pairs(memo)}"
    return simplify_moves(all_moves), [lbl], ok


# ==============================================================================
# SECTION 3B-5: Universal Algorithm-Set Indexer, Stage Registry & Method Profiles
# ==============================================================================

def _is_f2l_solved(c):
    return (
        all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7, 8, 9, 10, 11))
        and all(c.cp[i] == i and c.co[i] == 0 for i in (4, 5, 6, 7))
    )

def _is_roux_blocks_solved(c):
    return (
        all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 6, 8, 9, 10, 11))
        and all(c.cp[i] == i and c.co[i] == 0 for i in (4, 5, 6, 7))
    )

def _is_ll_eo_solved(c):
    return all(c.eo[i] == 0 for i in (0, 1, 2, 3))

def _is_ll_co_solved(c):
    return all(c.co[i] == 0 for i in (0, 1, 2, 3))

def _is_ll_oll_solved(c):
    return _is_ll_eo_solved(c) and _is_ll_co_solved(c)

def _is_u_corners_solved_mod_auf(c):
    for auf in AUF_SEQS:
        t = c.apply_moves(auf)
        if all(t.cp[i] == i and t.co[i] == 0 for i in (0, 1, 2, 3)):
            return True
    return False

def _is_u_corners_perm_mod_auf(c):
    for auf in AUF_SEQS:
        t = c.apply_moves(auf)
        if all(t.cp[i] == i for i in (0, 1, 2, 3)):
            return True
    return False

def _is_u_cross_solved(c):
    return all(c.ep[i] == i and c.eo[i] == 0 for i in (0, 1, 2, 3))

def _is_u_fl_solved(c):
    return _is_u_cross_solved(c) and all(c.cp[i] == i and c.co[i] == 0 for i in (0, 1, 2, 3))

def _is_all_u_pos_mod_auf(c):
    for auf in AUF_SEQS:
        t = c.apply_moves(auf)
        if all(t.cp[i] == i for i in (0, 1, 2, 3)) and all(t.ep[i] == i for i in (0, 1, 2, 3)):
            return True
    return False

def _is_u_pos_and_co_mod_auf(c):
    for auf in AUF_SEQS:
        t = c.apply_moves(auf)
        if (
            all(t.cp[i] == i and t.co[i] == 0 for i in (0, 1, 2, 3))
            and all(t.ep[i] == i for i in (0, 1, 2, 3))
        ):
            return True
    return False

def _is_petrus_2x2x2_solved(c):
    return c.cp[6] == 6 and c.co[6] == 0 and all(c.ep[i] == i and c.eo[i] == 0 for i in (6, 7, 10))

def _is_petrus_2x2x3_solved(c):
    return (
        _is_petrus_2x2x2_solved(c)
        and c.cp[5] == 5 and c.co[5] == 0
        and c.ep[5] == 5 and c.eo[5] == 0
        and c.ep[9] == 9 and c.eo[9] == 0
    )

def _is_mehta_fb_solved(c):
    return (
        all(c.ep[i] == i and c.eo[i] == 0 for i in (5, 6, 7))
        and all(c.cp[i] == i and c.co[i] == 0 for i in (5, 6))
    )

def _is_mehta_3qb_solved(c):
    return _is_mehta_fb_solved(c) and all(c.ep[i] == i and c.eo[i] == 0 for i in (9, 10, 11))

def _is_mehta_eole_solved(c):
    return _is_mehta_3qb_solved(c) and c.ep[8] == 8 and c.eo[8] == 0 and not any(c.eo)

def _is_mehta_6co_solved(c):
    return _is_mehta_eole_solved(c) and all(c.co[i] == 0 for i in (0, 1, 2, 3, 4, 7))

def _is_mehta_6cp_solved(c):
    if not (_is_mehta_6co_solved(c) and c.cp[4] == 4 and c.cp[7] == 7):
        return False
    return _is_u_corners_solved_mod_auf(c)

def _is_all_corners_solved(c):
    return all(c.cp[i] == i and c.co[i] == 0 for i in range(8))

def _is_cf_lr_solved(c):
    return _is_all_corners_solved(c) and all(c.ep[i] == i and c.eo[i] == 0 for i in (0, 2, 4, 6, 8, 9, 10, 11))

def _is_all_edges_solved(c):
    return all(c.ep[i] == i and c.eo[i] == 0 for i in range(12))

def _method_uses_top_first(method_profile):
    """Return True if the first non-custom stage in method_profile is marked top_first (e.g. Don Taylor 1980)."""
    for st in method_profile.get("stages", []):
        sid = st.get("stage_id", "")
        if sid == "custom_moves":
            continue
        sd = STAGE_DEFS.get(sid)
        return bool(sd and sd.get("top_first"))
    return False


# Stage Registry — declarative & easy to extend with new methods later!
# Each stage defines:
#   name, category, description, requires (set of piece groups), provides (set), disturbs (set),
#   has_search (bool), default_alg_set (str or ""), default_mode ("search_only"|"algs_first"|"algs_only"),
#   goal_fn, mask_key_fn (for alg-pool BFS/matching), preserve_fn, allow_post_auf (bool)

STAGE_DEFS = {
    "cross": {
        "id": "cross", "name": "Cross (D-Edges)", "category": "CFOP / Beginner",
        "desc": "Solves the 4 bottom (D) cross edges.",
        "requires": set(), "provides": {"cross"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)),
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: tuple(_find_edge_pos_ori(c, i) for i in (4, 5, 6, 7)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "fl_corners": {
        "id": "fl_corners", "name": "First Layer Corners (LBL)", "category": "Beginner",
        "desc": "Solves the 4 bottom corners while preserving the Cross.",
        "requires": {"cross"}, "provides": {"cross", "fl"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "lbl_fl_corners", "default_mode": "algs_first",
        "goal_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)) and all(c.cp[i] == i and c.co[i] == 0 for i in (4, 5, 6, 7)),
        "preserve_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)),
        "mask_key_fn": lambda c: (tuple(_find_corner_pos_ori(c, i) for i in (4, 5, 6, 7)),),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "ml_edges": {
        "id": "ml_edges", "name": "Middle Layer Edges (LBL)", "category": "Beginner",
        "desc": "Solves the 4 middle-layer edges while preserving First Layer.",
        "requires": {"fl"}, "provides": {"cross", "fl", "f2l"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "lbl_ml_edges", "default_mode": "algs_first",
        "goal_fn": _is_f2l_solved,
        "preserve_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)) and all(c.cp[i] == i and c.co[i] == 0 for i in (4, 5, 6, 7)),
        "mask_key_fn": lambda c: tuple(_find_edge_pos_ori(c, i) for i in (8, 9, 10, 11)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "f2l": {
        "id": "f2l", "name": "F2L (4 Corner-Edge Pairs)", "category": "CFOP",
        "desc": "Solves all 4 First-Two-Layer pairs while preserving the Cross.",
        "requires": {"cross"}, "provides": {"cross", "fl", "f2l"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_f2l_solved,
        "preserve_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)),
        "mask_key_fn": lambda c: (c.cp[4:], c.co[4:], c.ep[4:], c.eo[4:]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "roux_fb": {
        "id": "roux_fb", "name": "Roux First Block (1x2x3 Left)", "category": "Roux",
        "desc": "Builds the 1x2x3 block on the Left face (DL, BL, FL, DBL, DLF).",
        "requires": set(), "provides": {"roux_fb"}, "disturbs": {"cross", "f2l", "eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (6, 9, 10)) and all(c.cp[i] == i and c.co[i] == 0 for i in (5, 6)),
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.ep[6], c.eo[6], c.ep[9], c.eo[9], c.ep[10], c.eo[10], c.cp[5], c.co[5], c.cp[6], c.co[6]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "roux_sb": {
        "id": "roux_sb", "name": "Roux Second Block (1x2x3 Right)", "category": "Roux",
        "desc": "Builds the 1x2x3 block on Right using <R, U, r, M>, preserving First Block.",
        "requires": {"roux_fb"}, "provides": {"roux_fb", "roux_sb"}, "disturbs": {"eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_roux_blocks_solved,
        "preserve_fn": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (6, 9, 10)) and all(c.cp[i] == i and c.co[i] == 0 for i in (5, 6)),
        "mask_key_fn": lambda c: (c.ep[4], c.eo[4], c.ep[8], c.eo[8], c.ep[11], c.eo[11], c.cp[4], c.co[4], c.cp[7], c.co[7]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "zz_eoline": {
        "id": "zz_eoline", "name": "ZZ EOLine (All EO + DF/DB)", "category": "ZZ",
        "desc": "Orients all 12 edges and places the DF and DB line edges.",
        "requires": set(), "provides": {"eo", "zz_line"}, "disturbs": {"cross", "f2l", "roux_fb", "roux_sb"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: not any(c.eo) and c.ep[5] == 5 and c.ep[7] == 7,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.eo, _find_edge_pos_ori(c, 5), _find_edge_pos_ori(c, 7)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "zz_eocross": {
        "id": "zz_eocross", "name": "ZZ EOCross (All EO + D-Cross)", "category": "ZZ",
        "desc": "Orients all 12 edges and solves all 4 bottom cross edges.",
        "requires": set(), "provides": {"eo", "zz_line", "cross"}, "disturbs": {"f2l", "roux_fb", "roux_sb"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: not any(c.eo) and all(c.ep[i] == i for i in (4, 5, 6, 7)),
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.eo, tuple(_find_edge_pos_ori(c, i) for i in (4, 5, 6, 7))),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "zz_f2l": {
        "id": "zz_f2l", "name": "ZZ F2L (<R, U, L> EO-Preserving)", "category": "ZZ",
        "desc": "Solves full F2L using <R, U, L> while preserving edge orientation.",
        "requires": {"eo", "zz_line"}, "provides": {"eo", "cross", "fl", "f2l", "ll_eo"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: _is_f2l_solved(c) and not any(c.eo),
        "preserve_fn": lambda c: not any(c.eo) and c.ep[5] == 5 and c.ep[7] == 7,
        "mask_key_fn": lambda c: (c.cp[4:], c.co[4:], c.ep[4:], c.eo),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "oll_eo": {
        "id": "oll_eo", "name": "LL Edge Orientation (Top Cross)", "category": "Beginner / 2-Look",
        "desc": "Orients the 4 U-layer edges using user algorithms (e.g. F R U R' U' F').",
        "requires": {"f2l"}, "provides": {"ll_eo"}, "disturbs": {"oll", "pll"},
        "has_search": False, "default_alg_set": "lbl_ll_eo", "default_mode": "algs_only",
        "goal_fn": _is_ll_eo_solved,
        "preserve_fn": _is_f2l_solved,
        "mask_key_fn": lambda c: c.eo[:4],
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "ocll": {
        "id": "ocll", "name": "OCLL (Orient LL Corners)", "category": "ZZ / 2-Look / Beginner",
        "desc": "Orients the 4 U-layer corners while preserving U-edge orientation.",
        "requires": {"f2l", "ll_eo"}, "provides": {"ll_eo", "oll"}, "disturbs": {"pll"},
        "has_search": False, "default_alg_set": "zz_ocll", "default_mode": "algs_only",
        "goal_fn": _is_ll_oll_solved,
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_eo_solved(c),
        "mask_key_fn": lambda c: (c.co[:4], c.eo[:4]),
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "oll": {
        "id": "oll", "name": "OLL (Orient Last Layer)", "category": "CFOP",
        "desc": "Orients all 8 Last Layer pieces (supports 1-Look Full OLL or 2-Look chaining).",
        "requires": {"f2l"}, "provides": {"ll_eo", "oll"}, "disturbs": {"pll"},
        "has_search": False, "default_alg_set": "cfop_full_oll", "default_mode": "algs_only",
        "goal_fn": _is_ll_oll_solved,
        "preserve_fn": _is_f2l_solved,
        "mask_key_fn": lambda c: (c.co[:4], c.eo[:4]),
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "cpll": {
        "id": "cpll", "name": "CPLL (Permute LL Corners)", "category": "Beginner / 2-Look",
        "desc": "Permutes U-layer corners while keeping Last Layer oriented.",
        "requires": {"f2l", "oll"}, "provides": {"ll_corners"}, "disturbs": {"pll"},
        "has_search": False, "default_alg_set": "lbl_ll_cpll", "default_mode": "algs_only",
        "goal_fn": lambda c: _is_ll_oll_solved(c) and _is_u_corners_solved_mod_auf(c),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_oll_solved(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.co[:4], c.eo[:4]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "epll": {
        "id": "epll", "name": "EPLL (Permute LL Edges + AUF)", "category": "ZZ / 2-Look / Beginner",
        "desc": "Permutes U-layer edges and aligns AUF to finish the cube.",
        "requires": {"f2l", "oll", "ll_corners"}, "provides": {"pll", "solved"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "zz_epll", "default_mode": "algs_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_oll_solved(c) and _is_u_corners_solved_mod_auf(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.ep[:4]),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "pll": {
        "id": "pll", "name": "PLL (Permute Last Layer + AUF)", "category": "CFOP",
        "desc": "Permutes all Last Layer pieces and applies final AUF (1-Look or 2-Look).",
        "requires": {"f2l", "oll"}, "provides": {"ll_corners", "pll", "solved"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "cfop_pll_standard", "default_mode": "algs_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_oll_solved(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.ep[:4]),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "cmll": {
        "id": "cmll", "name": "Roux CMLL (Corners of LL, Ignore M)", "category": "Roux",
        "desc": "Orients & permutes U-layer corners without needing to preserve the M-slice.",
        "requires": {"roux_fb", "roux_sb"}, "provides": {"cmll"}, "disturbs": {"f2l", "cross", "eo", "ll_eo", "oll"},
        "has_search": False, "default_alg_set": "roux_full_cmll_kian", "default_mode": "algs_only",
        "goal_fn": _is_u_corners_solved_mod_auf,
        "preserve_fn": _is_roux_blocks_solved,
        "mask_key_fn": lambda c: (c.cp[:4], c.co[:4]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "roux_lse": {
        "id": "roux_lse", "name": "Roux LSE (Last Six Edges <M, U>)", "category": "Roux",
        "desc": "Solves 4a EO, 4b UL/UR, and 4c L4E + centers using <M, U>.",
        "requires": {"roux_fb", "roux_sb", "cmll"}, "provides": {"solved"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "roux_lse", "default_mode": "algs_first",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda c: _is_roux_blocks_solved(c) and _is_u_corners_solved_mod_auf(c),
        "mask_key_fn": lambda c: (c.ep, c.eo, c.ct),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "coll": {
        "id": "coll", "name": "ZZ COLL (Corners of LL, Preserve EO)", "category": "ZZ",
        "desc": "Solves U-layer corners while preserving F2L and U-edge orientation.",
        "requires": {"f2l", "ll_eo"}, "provides": {"ll_eo", "oll", "ll_corners"}, "disturbs": {"pll"},
        "has_search": False, "default_alg_set": "zz_coll_phil", "default_mode": "algs_only",
        "goal_fn": lambda c: _is_ll_oll_solved(c) and _is_u_corners_solved_mod_auf(c),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_eo_solved(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.co[:4], c.eo[:4]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "zbll": {
        "id": "zbll", "name": "ZZ ZBLL (Full LL with EO Done)", "category": "ZZ",
        "desc": "Solves the entire Last Layer in 1 look when edges are oriented (or chains pool).",
        "requires": {"f2l", "ll_eo"}, "provides": {"oll", "ll_corners", "pll", "solved"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "zz_zbll_starter", "default_mode": "algs_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_ll_eo_solved(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.co[:4], c.ep[:4], c.eo[:4]),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "custom_macro": {
        "id": "custom_macro", "name": "Custom Macro Pool (Full Cube Goal)", "category": "Custom",
        "desc": "Searches strictly using your selected algorithm set + AUF to solve the cube.",
        "requires": set(), "provides": {"solved"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "basics_triggers", "default_mode": "algs_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.cp, c.co, c.ep, c.eo),
        "allow_post_auf": True, "max_alg_depth": 3,
    },
    "u_cross": {
        "id": "u_cross", "name": "Top-Layer Cross (U-Edges)", "category": "Classic (Don Taylor)",
        "desc": "Solves the 4 top (U) cross edges first (Don Taylor Step 1; honors top-first orientation).",
        "requires": set(), "provides": {"u_cross"}, "disturbs": set(), "top_first": True,
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_u_cross_solved,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: tuple(_find_edge_pos_ori(c, i) for i in (0, 1, 2, 3)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "u_fl_corners": {
        "id": "u_fl_corners", "name": "Top-Layer Corners (Don Taylor Step 2)", "category": "Classic (Don Taylor)",
        "desc": "Solves the 4 top (U) corners preserving the top cross using ADF + user algorithms.",
        "requires": {"u_cross"}, "provides": {"u_cross", "u_fl"}, "disturbs": set(), "top_first": True,
        "has_search": True, "default_alg_set": "dt1980_u_corners", "default_mode": "algs_first",
        "goal_fn": _is_u_fl_solved,
        "preserve_fn": _is_u_cross_solved,
        "mask_key_fn": lambda c: tuple(_find_corner_pos_ori(c, i) for i in (0, 1, 2, 3)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "ll_cpos": {
        "id": "ll_cpos", "name": "LL Corner Positions (Ignore Ori)", "category": "Classic (Don Taylor)",
        "desc": "Permutes all 4 Last Layer corners into home slots ignoring orientation (Don Taylor Step 4a).",
        "requires": {"f2l"}, "provides": {"ll_cpos"}, "disturbs": {"oll", "pll"},
        "has_search": False, "default_alg_set": "dt1980_ll_cpos", "default_mode": "algs_only",
        "goal_fn": _is_u_corners_perm_mod_auf,
        "preserve_fn": _is_f2l_solved,
        "mask_key_fn": lambda c: c.cp[:4],
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "ll_epos": {
        "id": "ll_epos", "name": "LL Edge Positions (Preserve Corner Pos)", "category": "Classic (Don Taylor)",
        "desc": "Permutes all 4 Last Layer edges preserving corner positions, ignoring orientation (Step 4b).",
        "requires": {"f2l", "ll_cpos"}, "provides": {"ll_cpos", "ll_epos"}, "disturbs": {"oll", "pll"},
        "has_search": False, "default_alg_set": "dt1980_ll_epos", "default_mode": "algs_only",
        "goal_fn": _is_all_u_pos_mod_auf,
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_u_corners_perm_mod_auf(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.ep[:4]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "ll_ctwist": {
        "id": "ll_ctwist", "name": "LL Corner Twirl (Pure Orientation)", "category": "Classic (Don Taylor)",
        "desc": "Twists Last Layer corners in place while preserving F2L and all piece positions (Step 5a).",
        "requires": {"f2l", "ll_cpos", "ll_epos"}, "provides": {"ll_ctwist"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "dt1980_ll_ctwist", "default_mode": "algs_only",
        "goal_fn": _is_u_pos_and_co_mod_auf,
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_all_u_pos_mod_auf(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.co[:4]),
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "ll_eflip": {
        "id": "ll_eflip", "name": "LL Edge Flip (Pure Orientation + AUF)", "category": "Classic (Don Taylor)",
        "desc": "Flips Last Layer edges in place and aligns AUF to finish the cube (Step 5b).",
        "requires": {"f2l", "ll_cpos", "ll_epos", "ll_ctwist"}, "provides": {"solved"}, "disturbs": set(),
        "has_search": False, "default_alg_set": "dt1980_ll_eflip", "default_mode": "algs_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda c: _is_f2l_solved(c) and _is_u_pos_and_co_mod_auf(c),
        "mask_key_fn": lambda c: (c.cp[:4], c.eo[:4]),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "petrus_2x2x2": {
        "id": "petrus_2x2x2", "name": "Petrus 2x2x2 Block (DBL)", "category": "Petrus",
        "desc": "Builds the 2x2x2 corner-edge block in back-bottom-left (DBL, DL, DB, BL).",
        "requires": set(), "provides": {"petrus_222"}, "disturbs": {"cross", "f2l", "eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_petrus_2x2x2_solved,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.cp[6], c.co[6], c.ep[6], c.eo[6], c.ep[7], c.eo[7], c.ep[10], c.eo[10]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "petrus_2x2x3": {
        "id": "petrus_2x2x3", "name": "Petrus 2x2x3 Block (Left)", "category": "Petrus",
        "desc": "Expands the DBL 2x2x2 block into a 2x2x3 block on the Left (+ DF, FL, DLF).",
        "requires": {"petrus_222"}, "provides": {"petrus_222", "petrus_223"}, "disturbs": {"eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_petrus_2x2x3_solved,
        "preserve_fn": _is_petrus_2x2x2_solved,
        "mask_key_fn": lambda c: (c.cp[5], c.co[5], c.ep[5], c.eo[5], c.ep[9], c.eo[9]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "petrus_eo": {
        "id": "petrus_eo", "name": "Petrus Edge Orientation (EO)", "category": "Petrus",
        "desc": "Orients all 7 remaining bad edges while preserving the 2x2x3 block.",
        "requires": {"petrus_223"}, "provides": {"petrus_223", "eo"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: _is_petrus_2x2x3_solved(c) and not any(c.eo),
        "preserve_fn": _is_petrus_2x2x3_solved,
        "mask_key_fn": lambda c: c.eo,
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "petrus_f2l": {
        "id": "petrus_f2l", "name": "Petrus Finish F2L (<R, U>)", "category": "Petrus",
        "desc": "Completes DR + BR + FR strictly in <R, U>, preserving 2x2x3 and all edge orientations.",
        "requires": {"petrus_223", "eo"}, "provides": {"cross", "fl", "f2l", "eo", "ll_eo"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: _is_f2l_solved(c) and not any(c.eo),
        "preserve_fn": lambda c: _is_petrus_2x2x3_solved(c) and not any(c.eo),
        "mask_key_fn": lambda c: (c.cp[4], c.co[4], c.cp[7], c.co[7], c.ep[4], c.ep[8], c.ep[11]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "mehta_fb": {
        "id": "mehta_fb", "name": "Mehta First Block (1x2x3 on D)", "category": "Mehta",
        "desc": "Builds the 1x2x3 First Block on D-Left (DL, DF, DB, DLF, DBL).",
        "requires": set(), "provides": {"mehta_fb"}, "disturbs": {"cross", "f2l", "eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_mehta_fb_solved,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.ep[5], c.ep[6], c.ep[7], c.cp[5], c.cp[6]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "mehta_3qb": {
        "id": "mehta_3qb", "name": "Mehta 3QB (3/4 E-Slice Belt)", "category": "Mehta",
        "desc": "Solves 3 of the 4 E-slice belt edges (BL, FL, BR) while preserving Mehta First Block.",
        "requires": {"mehta_fb"}, "provides": {"mehta_fb", "mehta_3qb"}, "disturbs": {"eo"},
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_mehta_3qb_solved,
        "preserve_fn": _is_mehta_fb_solved,
        "mask_key_fn": lambda c: (c.ep[9], c.eo[9], c.ep[10], c.eo[10], c.ep[11], c.eo[11]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "mehta_eole": {
        "id": "mehta_eole", "name": "Mehta EOLE (Finish Belt + All EO)", "category": "Mehta",
        "desc": "Places the final belt edge (FR) and orients all remaining edges preserving FB + 3QB.",
        "requires": {"mehta_fb", "mehta_3qb"}, "provides": {"mehta_eole", "eo"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_mehta_eole_solved,
        "preserve_fn": _is_mehta_3qb_solved,
        "mask_key_fn": lambda c: (c.ep[8], c.eo),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "mehta_6co": {
        "id": "mehta_6co", "name": "Mehta 6CO (Orient All 6 Corners)", "category": "Mehta",
        "desc": "Orients all 6 remaining corners (U-layer + DFR/DRB) preserving FB, belt, and EO.",
        "requires": {"mehta_eole"}, "provides": {"mehta_6co"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "mehta_6co_core", "default_mode": "algs_first",
        "goal_fn": _is_mehta_6co_solved,
        "preserve_fn": _is_mehta_eole_solved,
        "mask_key_fn": lambda c: (c.co[0], c.co[1], c.co[2], c.co[3], c.co[4], c.co[7]),
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "mehta_6cp": {
        "id": "mehta_6cp", "name": "Mehta 6CP (Permute All 6 Corners)", "category": "Mehta",
        "desc": "Permutes DFR/DRB and all 4 U-corners preserving FB, belt, EO, and CO.",
        "requires": {"mehta_6co"}, "provides": {"mehta_6cp"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "mehta_6cp_core", "default_mode": "algs_first",
        "goal_fn": _is_mehta_6cp_solved,
        "preserve_fn": _is_mehta_6co_solved,
        "mask_key_fn": lambda c: (c.cp[0], c.cp[1], c.cp[2], c.cp[3], c.cp[4], c.cp[7]),
        "allow_post_auf": False, "max_alg_depth": 3,
    },
    "mehta_l5ep": {
        "id": "mehta_l5ep", "name": "Mehta L5EP (Last 5 Edges + AUF)", "category": "Mehta",
        "desc": "Permutes the last 5 oriented edges (UR, UF, UL, UB, DR) and AUF to finish the cube.",
        "requires": {"mehta_6cp"}, "provides": {"solved"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "mehta_l5ep_core", "default_mode": "algs_first",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": _is_mehta_6cp_solved,
        "mask_key_fn": lambda c: (c.cp[0], c.ep[0], c.ep[1], c.ep[2], c.ep[3], c.ep[4]),
        "allow_post_auf": True, "max_alg_depth": 3,
    },
    "cf_corners": {
        "id": "cf_corners", "name": "Corners-First: All 8 Corners", "category": "Corners-First",
        "desc": "Solves all 8 corners first (D-layer corners + 1-look CMLL for U-layer corners).",
        "requires": set(), "provides": {"cf_corners"}, "disturbs": {"cross", "f2l", "eo"},
        "has_search": True, "default_alg_set": "roux_full_cmll_kian", "default_mode": "algs_first",
        "goal_fn": _is_all_corners_solved,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.cp, c.co),
        "allow_post_auf": True, "max_alg_depth": 2,
    },
    "cf_lr_edges": {
        "id": "cf_lr_edges", "name": "Corners-First: L & R Layer Edges", "category": "Corners-First",
        "desc": "Solves all 8 Left & Right layer edges using corner-preserving slice commutators.",
        "requires": {"cf_corners"}, "provides": {"cf_corners", "cf_lr"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": _is_cf_lr_solved,
        "preserve_fn": _is_all_corners_solved,
        "mask_key_fn": lambda c: tuple((c.ep[i], c.eo[i]) for i in (0, 2, 4, 6, 8, 9, 10, 11)),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "cf_mid_edges": {
        "id": "cf_mid_edges", "name": "Corners-First: M-Slice Edges & Centers", "category": "Corners-First",
        "desc": "Solves the final 4 M-slice edges (UF, UB, DF, DB) and M-centers preserving all corners & L/R edges.",
        "requires": {"cf_lr"}, "provides": {"solved"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "", "default_mode": "search_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": _is_cf_lr_solved,
        "mask_key_fn": lambda c: (c.ep[1], c.eo[1], c.ep[3], c.eo[3], c.ep[5], c.eo[5], c.ep[7], c.eo[7], c.ct[0]),
        "allow_post_auf": False, "max_alg_depth": 2,
    },
    "bld_op_edges": {
        "id": "bld_op_edges", "name": "Old Pochmann: Edges (UR Buffer + Speffz Memo)", "category": "Blindfolded (3BLD)",
        "desc": "Solves all 12 edges one-by-one from the UR buffer (T/Ja/Jb perms) and reports Speffz edge memo.",
        "requires": set(), "provides": {"bld_edges"}, "disturbs": {"cross", "f2l", "eo"},
        "has_search": True, "default_alg_set": "bld_op_core", "default_mode": "search_only",
        "goal_fn": _is_all_edges_solved,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.ep, c.eo),
        "allow_post_auf": False, "max_alg_depth": 1,
    },
    "bld_op_parity": {
        "id": "bld_op_parity", "name": "Old Pochmann: Parity Check (Ra Perm)", "category": "Blindfolded (3BLD)",
        "desc": "Applies Ra-perm when edge swaps were odd to fix URF<->UBR corners and stage UL<->UB for corners.",
        "requires": {"bld_edges"}, "provides": {"bld_parity"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "bld_op_core", "default_mode": "search_only",
        "goal_fn": lambda _c: True,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.cp, c.ep),
        "allow_post_auf": False, "max_alg_depth": 1,
    },
    "bld_op_corners": {
        "id": "bld_op_corners", "name": "Old Pochmann: Corners (ULB Buffer + Speffz Memo)", "category": "Blindfolded (3BLD)",
        "desc": "Solves all 8 corners one-by-one from the ULB buffer (Modified Y-perm) and reports Speffz corner memo.",
        "requires": {"bld_edges", "bld_parity"}, "provides": {"solved"}, "disturbs": set(),
        "has_search": True, "default_alg_set": "bld_op_core", "default_mode": "search_only",
        "goal_fn": lambda c: c.is_solved(),
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.cp, c.co),
        "allow_post_auf": False, "max_alg_depth": 1,
    },
    "custom_moves": {
        "id": "custom_moves", "name": "Custom Moves / Rotations", "category": "Custom",
        "desc": "Executes your exact custom move sequence and/or cube rotations (x, y, z) at this point in the pipeline.",
        "requires": set(), "provides": set(), "disturbs": set(),
        "has_search": False, "default_alg_set": "", "default_mode": "fixed_moves",
        "goal_fn": lambda _c: True,
        "preserve_fn": lambda _c: True,
        "mask_key_fn": lambda c: (c.ct,),
        "allow_post_auf": False, "max_alg_depth": 1,
    },
}

STAGE_ORDER_FOR_UI = [
    "cross", "fl_corners", "ml_edges", "f2l",
    "u_cross", "u_fl_corners", "ll_cpos", "ll_epos", "ll_ctwist", "ll_eflip",
    "roux_fb", "roux_sb", "cmll", "roux_lse",
    "zz_eoline", "zz_eocross", "zz_f2l",
    "petrus_2x2x2", "petrus_2x2x3", "petrus_eo", "petrus_f2l",
    "mehta_fb", "mehta_3qb", "mehta_eole", "mehta_6co", "mehta_6cp", "mehta_l5ep",
    "cf_corners", "cf_lr_edges", "cf_mid_edges",
    "bld_op_edges", "bld_op_parity", "bld_op_corners",
    "oll_eo", "ocll", "oll", "cpll", "epll", "pll", "coll", "zbll",
    "custom_macro", "custom_moves",
]


def _make_stage(stage_id, alg_set_id=None, mode=None, max_depth=None, custom_name="", custom_moves=""):
    sd = STAGE_DEFS[stage_id]
    cfg = {
        "stage_id": stage_id,
        "alg_set_id": sd["default_alg_set"] if alg_set_id is None else alg_set_id,
        "mode": sd["default_mode"] if mode is None else mode,
        "max_depth": sd["max_alg_depth"] if max_depth is None else max_depth,
    }
    if stage_id == "custom_moves":
        cfg["custom_name"] = custom_name or "Custom Moves / Rotation"
        cfg["custom_moves"] = custom_moves
    return cfg


def build_builtin_methods():
    """Return built-in Method Profiles organized across Beginner, CFOP, Roux, and ZZ."""
    return [
        {
            "id": "beginner_lbl",
            "name": "Beginner: Layer-by-Layer (LBL)",
            "category": "Beginner",
            "locked": True,
            "desc": "Cross -> First Layer Corners -> Middle Layer Edges -> Top Cross -> Sune OCLL -> 2-Look CPLL -> EPLL.",
            "stages": [
                _make_stage("cross", "", "search_only"),
                _make_stage("fl_corners", "lbl_fl_corners", "algs_first"),
                _make_stage("ml_edges", "lbl_ml_edges", "algs_first"),
                _make_stage("oll_eo", "lbl_ll_eo", "algs_only", 3),
                _make_stage("ocll", "lbl_ll_ocll", "algs_only", 3),
                _make_stage("cpll", "lbl_ll_cpll", "algs_only", 2),
                _make_stage("epll", "lbl_ll_epll", "algs_only", 2),
            ],
        },
        {
            "id": "cfop_2look",
            "name": "CFOP: 2-Look OLL + 2-Look PLL",
            "category": "CFOP",
            "locked": True,
            "desc": "Cross -> F2L -> 2-Look OLL (10 algs) -> 2-Look PLL (6 algs).",
            "stages": [
                _make_stage("cross", "", "search_only"),
                _make_stage("f2l", "", "search_only"),
                _make_stage("oll", "cfop_2look_oll", "algs_only", 2),
                _make_stage("pll", "cfop_2look_pll", "algs_only", 2),
            ],
        },
        {
            "id": "cfop_full",
            "name": "CFOP: Full OLL (57) + Full PLL (21)",
            "category": "CFOP",
            "locked": True,
            "desc": "Cross -> F2L -> 1-Look Full OLL (57 algs) -> 1-Look Full PLL (21 algs).",
            "stages": [
                _make_stage("cross", "", "search_only"),
                _make_stage("f2l", "", "search_only"),
                _make_stage("oll", "cfop_full_oll", "algs_only", 2),
                _make_stage("pll", "cfop_pll_standard", "algs_only", 2),
            ],
        },
        {
            "id": "roux_2look",
            "name": "Roux: 2-Look CMLL + LSE",
            "category": "Roux",
            "locked": True,
            "desc": "First Block -> Second Block -> 2-Look CMLL (9 algs) -> LSE (<M, U>).",
            "stages": [
                _make_stage("roux_fb", "", "search_only"),
                _make_stage("roux_sb", "", "search_only"),
                _make_stage("cmll", "roux_2look_cmll", "algs_only", 2),
                _make_stage("roux_lse", "roux_lse", "algs_first"),
            ],
        },
        {
            "id": "roux_full",
            "name": "Roux: Full CMLL (42) + LSE",
            "category": "Roux",
            "locked": True,
            "desc": "First Block -> Second Block -> 1-Look Full CMLL (Kian Mansour, 42 algs) -> LSE.",
            "stages": [
                _make_stage("roux_fb", "", "search_only"),
                _make_stage("roux_sb", "", "search_only"),
                _make_stage("cmll", "roux_full_cmll_kian", "algs_only", 2),
                _make_stage("roux_lse", "roux_lse", "algs_first"),
            ],
        },
        {
            "id": "zz_ocll_epll",
            "name": "ZZ: EOLine + ZZF2L + OCLL + PLL",
            "category": "ZZ",
            "locked": True,
            "desc": "EOLine -> <R, U, L> ZZF2L -> OCLL (7 algs) -> Full PLL (21 algs).",
            "stages": [
                _make_stage("zz_eoline", "", "search_only"),
                _make_stage("zz_f2l", "", "search_only"),
                _make_stage("ocll", "zz_ocll", "algs_only", 2),
                _make_stage("pll", "cfop_pll_standard", "algs_only", 2),
            ],
        },
        {
            "id": "zz_coll_epll",
            "name": "ZZ: EOCross + ZZF2L + Full COLL + EPLL",
            "category": "ZZ",
            "locked": True,
            "desc": "EOCross -> <R, U, L> ZZF2L -> 1-Look Full COLL (40 algs) -> EPLL (4 algs).",
            "stages": [
                _make_stage("zz_eocross", "", "search_only"),
                _make_stage("zz_f2l", "", "search_only"),
                _make_stage("coll", "zz_coll_phil", "algs_only", 2),
                _make_stage("epll", "zz_epll", "algs_only", 2),
            ],
        },
        {
            "id": "don_taylor_1980",
            "name": "Classic: Don Taylor (1980 — Mastering Rubik's Cube)",
            "category": "Classic",
            "locked": True,
            "default_first_face": "blue",
            "desc": "1980 Top-First & Permute-First method: Top Cross -> Top Corners -> x2 Flip -> FL-Slot Middle Edges -> Permute Corners -> Permute Edges -> Pure Corner Twirl -> Pure Edge Flip.",
            "stages": [
                _make_stage("u_cross", "", "search_only"),
                _make_stage("u_fl_corners", "dt1980_u_corners", "algs_only"),
                _make_stage("custom_moves", custom_name="Turn Cube Upside Down (x2)", custom_moves="x2"),
                _make_stage("ml_edges", "dt1980_ml_edges_fl", "algs_only"),
                _make_stage("ll_cpos", "dt1980_ll_cpos", "algs_only", 2),
                _make_stage("ll_epos", "dt1980_ll_epos", "algs_only", 2),
                _make_stage("ll_ctwist", "dt1980_ll_ctwist", "algs_only", 3),
                _make_stage("ll_eflip", "dt1980_ll_eflip", "algs_only", 2),
            ],
        },
        {
            "id": "petrus_coll",
            "name": "Petrus: 2x2x2 -> 2x2x3 -> EO -> <R,U> F2L -> COLL + EPLL",
            "category": "Petrus",
            "locked": True,
            "desc": "Lars Petrus blockbuilding: 2x2x2 (DBL) -> 2x2x3 (Left) -> Edge Orientation -> <R, U> F2L -> COLL (40 algs) -> EPLL.",
            "stages": [
                _make_stage("petrus_2x2x2", "", "search_only"),
                _make_stage("petrus_2x2x3", "", "search_only"),
                _make_stage("petrus_eo", "", "search_only"),
                _make_stage("petrus_f2l", "", "search_only"),
                _make_stage("coll", "zz_coll_phil", "algs_only", 2),
                _make_stage("epll", "zz_epll", "algs_only", 2),
            ],
        },
        {
            "id": "mehta_os",
            "name": "Mehta: FB -> 3QB -> EOLE -> 6CO -> 6CP -> L5EP",
            "category": "Mehta",
            "locked": True,
            "desc": "Mehta-OS: 1x2x3 First Block on D -> 3/4 E-Belt -> EOLE -> 6CO -> 6CP -> L5EP.",
            "stages": [
                _make_stage("mehta_fb", "", "search_only"),
                _make_stage("mehta_3qb", "", "search_only"),
                _make_stage("mehta_eole", "", "search_only"),
                _make_stage("mehta_6co", "mehta_6co_core", "algs_first", 3),
                _make_stage("mehta_6cp", "mehta_6cp_core", "algs_first", 3),
                _make_stage("mehta_l5ep", "mehta_l5ep_core", "algs_first", 3),
            ],
        },
        {
            "id": "corners_first",
            "name": "Corners-First: 8 Corners -> L/R Edges -> M-Slice",
            "category": "Corners-First",
            "locked": True,
            "desc": "Classic Waterman-style Corners-First: Solve all 8 corners -> L & R layer edges -> Middle slice edges & centers.",
            "stages": [
                _make_stage("cf_corners", "roux_full_cmll_kian", "algs_first", 2),
                _make_stage("cf_lr_edges", "", "search_only"),
                _make_stage("cf_mid_edges", "", "search_only"),
            ],
        },
        {
            "id": "bld_old_pochmann",
            "name": "Blindfolded: Old Pochmann (3BLD + Speffz Memo)",
            "category": "Blindfolded",
            "locked": True,
            "default_first_face": "yellow",
            "desc": "Authentic 3BLD buffer solver: Edges from UR (T/Ja/Jb) -> Ra Parity -> Corners from ULB (Modified Y-perm) with Speffz letter-pair memo.",
            "stages": [
                _make_stage("bld_op_edges", "bld_op_core", "search_only"),
                _make_stage("bld_op_parity", "bld_op_core", "search_only"),
                _make_stage("bld_op_corners", "bld_op_core", "search_only"),
            ],
        },
    ]


BUILTIN_METHODS = build_builtin_methods()
METHOD_CATEGORIES = [
    "All", "Beginner", "Classic", "CFOP", "Roux", "ZZ",
    "Petrus", "Mehta", "Corners-First", "Blindfolded", "Custom / Hybrid",
]


# Piece-group checks used by the Compatibility Guard to detect custom steps that break solved progress
_PROP_CHECKS = {
    "cross": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)),
    "fl": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (4, 5, 6, 7)) and all(c.cp[i] == i and c.co[i] == 0 for i in (4, 5, 6, 7)),
    "f2l": _is_f2l_solved,
    "u_cross": _is_u_cross_solved,
    "u_fl": _is_u_fl_solved,
    "roux_fb": lambda c: all(c.ep[i] == i and c.eo[i] == 0 for i in (6, 9, 10)) and all(c.cp[i] == i and c.co[i] == 0 for i in (5, 6)),
    "roux_sb": _is_roux_blocks_solved,
    "eo": lambda c: not any(c.eo),
    "zz_line": lambda c: c.ep[5] == 5 and c.ep[7] == 7 and c.eo[5] == 0 and c.eo[7] == 0,
    "ll_eo": lambda c: _is_f2l_solved(c) and _is_ll_eo_solved(c),
    "petrus_222": _is_petrus_2x2x2_solved,
    "petrus_223": _is_petrus_2x2x3_solved,
    "mehta_fb": _is_mehta_fb_solved,
    "mehta_3qb": _is_mehta_3qb_solved,
    "mehta_eole": _is_mehta_eole_solved,
    "mehta_6co": _is_mehta_6co_solved,
    "mehta_6cp": _is_mehta_6cp_solved,
    "cf_corners": _is_all_corners_solved,
    "cf_lr": _is_cf_lr_solved,
    "bld_edges": _is_all_edges_solved,
}


def _prop_intact(prop, cube):
    """True if the piece group named by prop is still solved in cube (unknown groups need a fully solved cube)."""
    fn = _PROP_CHECKS.get(prop)
    return bool(fn(cube)) if fn is not None else cube.is_solved()


def check_pipeline_compatibility(stages):
    """Validate stage ordering & piece-preservation dependencies. Returns list of warning strings."""
    warnings = []
    if not stages:
        return ["Pipeline has no stages."]

    solved_props = set()
    # Note: F2L implies Roux FB + SB; x2/z2 flips swap top-layer (u_cross/u_fl) <-> bottom-layer (cross/fl)!
    def _expand(props):
        p = set(props)
        if "f2l" in p:
            p.update({"cross", "fl", "roux_fb", "roux_sb"})
        if "pll" in p or "solved" in p:
            p.update({"ll_corners"})
        return p

    for idx, st_cfg in enumerate(stages, start=1):
        sid = st_cfg.get("stage_id", "")
        sd = STAGE_DEFS.get(sid)
        if not sd:
            warnings.append(f"Stage {idx}: Unknown stage '{sid}'.")
            continue
        if sid == "custom_moves":
            raw_m = (st_cfg.get("custom_moves") or "").strip()
            toks, bad = parse_moves(raw_m)
            cname = st_cfg.get("custom_name") or sd["name"]
            if not toks:
                warnings.append(f"Stage {idx} ({cname}) has no valid moves or cube rotations configured.")
            elif bad:
                warnings.append(f"Stage {idx} ({cname}) contains unrecognized tokens: {' '.join(bad)}.")
            else:
                # Track pure U<->D 180-degree flips (e.g. Don Taylor's x2 step flipping Top Layer to Bottom Layer)
                rot_toks = [t for t in toks if t[0] in ("x", "y", "z")]
                if rot_toks:
                    rot_st = SOLVED_CUBE.apply_moves(rot_toks)
                    if rot_st.ct[0] == 3 and rot_st.ct[3] == 0:
                        new_p = set(solved_props)
                        for a, b in (("u_cross", "cross"), ("u_fl", "fl")):
                            has_a = a in solved_props
                            has_b = b in solved_props
                            new_p.discard(a)
                            new_p.discard(b)
                            if has_a:
                                new_p.add(b)
                            if has_b:
                                new_p.add(a)
                        solved_props = new_p
                # v9.6c: warn when a custom step's face/slice moves break pieces that earlier stages solved
                if len(rot_toks) != len(toks) and solved_props:
                    eff, _rot = SOLVED_CUBE.apply_moves(toks).normalize_centers()
                    if not eff.is_solved():
                        broken = sorted(p for p in _expand(solved_props) & solved_props if not _prop_intact(p, eff))
                        if broken:
                            warnings.append(
                                f"Stage {idx} ({cname}) moves pieces that earlier stages solved "
                                f"[{', '.join(broken)}]; later stages may not finish the cube."
                            )
                            solved_props = set(solved_props) - set(broken)
            continue
        avail = _expand(solved_props)
        missing = sd["requires"] - avail
        if missing:
            pretty = ", ".join(sorted(missing))
            warnings.append(
                f"Stage {idx} ({sd['name']}) expects [{pretty}] to already be solved."
            )
        if st_cfg.get("mode") == "algs_only" and not st_cfg.get("alg_set_id"):
            warnings.append(
                f"Stage {idx} ({sd['name']}) is set to 'User Algs Only' with no algorithm set selected."
            )
        if not sd["has_search"] and st_cfg.get("mode") == "search_only":
            warnings.append(
                f"Stage {idx} ({sd['name']}) is an algorithm-driven stage and needs an algorithm set."
            )
        solved_props = (solved_props - sd["disturbs"]) | sd["provides"]

    if "solved" not in solved_props:
        warnings.append(
            "Pipeline does not end with a finishing stage (PLL, EPLL, Roux LSE, ZBLL, LL Edge Flip, "
            "Mehta L5EP, Corners-First M-Slice, Old Pochmann Corners, or Custom Macro); "
            "cube may finish partially solved."
        )
    return warnings


# ==============================================================================
# SECTION 3B-6: Universal Algorithm Matcher (1-Look + Multi-Look BFS) & MethodSolver
# ==============================================================================

def _prepare_alg_entries(algs_list, allow_center_norm=True):
    """Parse [(name, alg_str), ...] into normalized executable entries."""
    entries = []
    for name, raw_alg in algs_list:
        toks, _inv = parse_moves(raw_alg)
        if not toks:
            continue
        eff = SOLVED_CUBE.apply_moves(toks)
        rot_fix = []
        if allow_center_norm and eff.ct != (0, 1, 2, 3, 4, 5):
            eff, rot_fix = eff.normalize_centers()
        full_toks = toks + rot_fix
        entries.append((name, full_toks, eff))
    return entries


def _solve_with_alg_pool(cube, stage_def, algs_list, max_depth=2, allow_override=False):
    """
    Universal 1-Look & Multi-Look solver over ANY user-defined algorithm set!
    Uses BFS over (pre_AUF + alg) steps in the stage's masked quotient space, automatically
    recognizing every algorithm's effect without hardcoded pattern tables.
    Returns (ok, moves, labels_list).
    """
    c, norm_rot = cube.normalize_centers()
    goal_fn = stage_def["goal_fn"]
    preserve_fn = stage_def["preserve_fn"]
    mask_key_fn = stage_def["mask_key_fn"]
    allow_post_auf = stage_def["allow_post_auf"]

    def _check_goal_with_auf(st):
        if goal_fn(st):
            return []
        if allow_post_auf:
            for auf in AUF_SEQS[1:]:
                if goal_fn(st.apply_moves(auf)):
                    return auf
        return None

    # Already solved?
    g0 = _check_goal_with_auf(c)
    if g0 is not None:
        return True, simplify_moves(norm_rot + g0), ["Skip (Already Solved)"]

    entries = _prepare_alg_entries(algs_list, allow_center_norm=True)
    if not entries:
        return False, list(norm_rot), ["No algorithms in set"]

    # Filter entries that preserve stage prerequisites (unless user enabled override)
    usable = []
    for name, toks, eff_cube in entries:
        # Check if applying toks to solved cube preserves prerequisites
        if allow_override or preserve_fn(eff_cube):
            usable.append((name, toks))
    if not usable and allow_override:
        usable = [(n, t) for n, t, _e in entries]
    if not usable:
        return False, list(norm_rot), ["No algorithms preserve prior stages"]

    # Precompute action list: (pre_auf, alg_name, combined_toks)
    # To keep BFS lightning fast, test depth 1 first, then depth 2..max_depth with state deduplication
    # Depth 1 (exact 1-look check — O(4 * len(usable)))
    best_d1 = None
    for name, toks in usable:
        for pre in AUF_SEQS:
            cand = pre + toks
            nxt = c.apply_moves(cand)
            post = _check_goal_with_auf(nxt)
            if post is not None:
                if not allow_override and not preserve_fn(nxt.apply_moves(post)):
                    continue
                full = simplify_moves(norm_rot + cand + post)
                if best_d1 is None or len(full) < len(best_d1[0]):
                    best_d1 = (full, [name])
    if best_d1 is not None:
        return True, best_d1[0], best_d1[1]

    if max_depth <= 1:
        return False, list(norm_rot), ["Not matched (1-Look)"]

    # Depth 2..max_depth BFS in masked quotient space (handles 2-Look OLL, 2-Look PLL,
    # 2-Look CMLL, Sune-only Beginner OCLL, custom macro pools, etc.!)
    # Guard node expansion so huge custom pools stay snappy (<150ms)
    max_nodes = 4500
    visited = {mask_key_fn(c)}
    q = deque([(c, [], [], 0)])
    expanded = 0

    while q and expanded < max_nodes:
        cur, path_moves, path_names, depth = q.popleft()
        if depth >= max_depth:
            continue
        expanded += 1

        for name, toks in usable:
            for pre in AUF_SEQS:
                cand = pre + toks
                nxt = cur.apply_moves(cand)
                post = _check_goal_with_auf(nxt)
                if post is not None:
                    if not allow_override and not preserve_fn(nxt.apply_moves(post)):
                        continue
                    full = simplify_moves(norm_rot + path_moves + cand + post)
                    return True, full, path_names + [name]
                if depth + 1 < max_depth:
                    mk = mask_key_fn(nxt)
                    if mk not in visited:
                        visited.add(mk)
                        q.append((nxt, path_moves + cand, path_names + [name], depth + 1))

    return False, list(norm_rot), [f"No match within depth {max_depth}"]


def compute_alg_set_coverage(stage_id, algs_list):
    """
    Estimate how many canonical cases an algorithm set covers for OLL/PLL/CMLL/COLL/OCLL/EPLL
    via automatic inverse-signature indexing! Returns human-readable summary string.
    """
    entries = _prepare_alg_entries(algs_list, allow_center_norm=True)
    if not entries:
        return "0 algorithms"

    sd = STAGE_DEFS.get(stage_id)
    if not sd:
        return f"{len(entries)} algorithm(s)"

    # Count distinct non-trivial case signatures (canonicalized across 4 pre-AUFs)
    unique_cases = set()
    preserve_fn = sd["preserve_fn"]
    mask_key_fn = sd["mask_key_fn"]
    goal_fn = sd["goal_fn"]
    non_preserving = 0

    for _name, toks, eff in entries:
        if not preserve_fn(eff):
            non_preserving += 1
        inv_toks = invert_moves(toks)
        case_cube = SOLVED_CUBE.apply_moves(inv_toks)
        if goal_fn(case_cube):
            continue
        # Canonicalize across 4 U-rotations (pre-AUF equivalence)
        sigs = []
        for auf in AUF_SEQS:
            # For PLL/COLL/CMLL also conjugate by post-AUF for true case equivalence
            t = case_cube.apply_moves(auf)
            sigs.append(mask_key_fn(t))
        unique_cases.add(min(sigs))

    targets = {
        "oll": 57, "pll": 21, "cmll": 42, "coll": 40, "ocll": 7, "epll": 4, "oll_eo": 3,
        "ll_cpos": 4, "ll_epos": 4, "ll_ctwist": 26, "ll_eflip": 3,
    }
    tgt = targets.get(stage_id)
    msg = f"{len(entries)} algs • {len(unique_cases)} unique case(s)"
    if tgt:
        msg += f" / {tgt}"
    if non_preserving:
        msg += f" ({non_preserving} disturb prior stage)"
    return msg


def _frame_inv_for_ct(ct_tuple):
    """Return inverse FastCube3 rotation state R_inv such that R_inv * R_fwd == SOLVED for ct_tuple."""
    norm_toks = CENTER_NORM_TABLE.get(ct_tuple, [])
    return SOLVED_CUBE.apply_moves(norm_toks)


class MethodSolver:
    """Executes any Method Profile (list of stages) on a 3x3x3 scramble and returns rich results."""

    def __init__(self, alg_sets_dict):
        self.alg_sets = alg_sets_dict  # {set_id: {"name": ..., "algs": [(n, a), ...]}}

    def get_algs_for_stage(self, stage_cfg):
        sid = stage_cfg.get("alg_set_id", "")
        if sid and sid in self.alg_sets:
            return list(self.alg_sets[sid].get("algs", []))
        return []

    def solve_stage(self, cube, stage_cfg, allow_override=False, frame_state=None):
        """Solve one stage relative to the current working orientation frame_state."""
        t0 = time.perf_counter()
        stage_id = stage_cfg["stage_id"]
        sd = STAGE_DEFS[stage_id]
        mode = stage_cfg.get("mode", sd["default_mode"])
        max_depth = int(stage_cfg.get("max_depth", sd["max_alg_depth"]))
        algs = self.get_algs_for_stage(stage_cfg)
        f_state = frame_state if frame_state is not None else SOLVED_CUBE

        # Custom fixed moves & cube rotations step (executed directly on physical cube, updates frame on x/y/z)
        if stage_id == "custom_moves":
            raw_m = (stage_cfg.get("custom_moves") or "").strip()
            cname = (stage_cfg.get("custom_name") or sd["name"]).strip() or sd["name"]
            toks, bad = parse_moves(raw_m)
            next_cube = cube.apply_moves(toks)
            rot_only = [t for t in toks if t[0] in ("x", "y", "z")]
            next_frame = f_state.apply_moves(rot_only) if rot_only else f_state
            ok = bool(toks) and not bad
            if not toks:
                lbls = ["Empty custom sequence"]
            elif bad:
                lbls = [f"Ignored invalid: {' '.join(bad)}"]
            else:
                lbls = [f"Custom ({len(toks)} token{'s' if len(toks) != 1 else ''})"]
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return {
                "stage_id": stage_id,
                "stage_name": cname,
                "mode": "fixed_moves",
                "alg_set_name": format_moves(toks) if toks else "(Empty)",
                "ok": ok,
                "moves": toks,
                "moves_str": format_moves(toks),
                "htm": count_htm(toks),
                "stm": count_stm(toks),
                "labels": lbls,
                "label_str": " + ".join(lbls),
                "time_ms": round(dt_ms, 2),
                "next_cube": next_cube,
                "next_frame": next_frame,
            }

        # Project physical cube into current working orientation frame: local_cube = frame_inv * cube
        frame_inv = _frame_inv_for_ct(f_state.ct)
        local_cube = _compose_cubes(frame_inv, cube) if f_state.ct != (0, 1, 2, 3, 4, 5) else cube

        moves = []
        labels = []
        ok = False
        used_fallback = False

        # Specialized intuitive/hybrid stages that support user algs at every sub-step
        if stage_id == "f2l":
            if mode == "algs_only":
                moves, subs, ok = _solve_f2l_search(local_cube, zz_rul_only=False, user_algs=algs, strict_user=True)
                labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved (User Algs Only)"])
            elif mode == "algs_first" and algs:
                moves, subs, ok = _solve_f2l_search(local_cube, zz_rul_only=False, user_algs=algs, strict_user=False)
                labels = [lbl for lbl, _m in subs] or ["Skip"]
            else:
                moves, subs, ok = _solve_f2l_search(local_cube, zz_rul_only=False)
                labels = [lbl for lbl, _m in subs] or ["Skip"]

        elif stage_id == "fl_corners":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_fl_corners_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "u_fl_corners":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_u_fl_corners_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "ml_edges":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_ml_edges_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "zz_f2l":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_zz_f2l_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "petrus_f2l":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_petrus_f2l_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "mehta_3qb":
            moves, subs, ok = _solve_mehta_3qb_search(local_cube)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "cf_corners":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_cf_corners_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "cf_lr_edges":
            moves, subs, ok = _solve_cf_lr_edges_search(local_cube)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        elif stage_id == "bld_op_edges":
            moves, labels, ok = _solve_bld_op_edges(local_cube)

        elif stage_id == "bld_op_parity":
            moves, labels, ok = _solve_bld_op_parity(local_cube)

        elif stage_id == "bld_op_corners":
            moves, labels, ok = _solve_bld_op_corners(local_cube)

        elif stage_id == "roux_lse":
            strict = (mode == "algs_only")
            u_algs = algs if mode != "search_only" else None
            moves, subs, ok = _solve_roux_lse_search(local_cube, user_algs=u_algs, strict_user=strict)
            labels = [lbl for lbl, _m in subs] or (["Skip"] if ok else ["Unsolved"])

        else:
            # General pipeline: Try User Algs first if mode is algs_only or algs_first
            if mode in ("algs_only", "algs_first") and algs:
                ok, moves, labels = _solve_with_alg_pool(
                    local_cube, sd, algs, max_depth=max_depth, allow_override=allow_override
                )

            # Fallback to fast search if stage supports search and not yet solved
            if not ok and mode != "algs_only" and sd["has_search"]:
                used_fallback = bool(algs and mode == "algs_first")
                sol = None
                if stage_id == "cross":
                    sol = _solve_cross_search(local_cube)
                elif stage_id == "u_cross":
                    sol = _solve_u_cross_search(local_cube)
                elif stage_id == "roux_fb":
                    sol = _solve_roux_fb_search(local_cube)
                elif stage_id == "roux_sb":
                    sol = _solve_roux_sb_search(local_cube)
                elif stage_id == "zz_eoline":
                    sol = _solve_zz_eoline_search(local_cube)
                elif stage_id == "zz_eocross":
                    sol = _solve_zz_eocross_search(local_cube)
                elif stage_id == "petrus_2x2x2":
                    sol = _solve_petrus_2x2x2_search(local_cube)
                elif stage_id == "petrus_2x2x3":
                    sol = _solve_petrus_2x2x3_search(local_cube)
                elif stage_id == "petrus_eo":
                    sol = _solve_petrus_eo_search(local_cube)
                elif stage_id == "mehta_fb":
                    sol = _solve_mehta_fb_search(local_cube)
                elif stage_id == "mehta_eole":
                    sol = _solve_mehta_eole_search(local_cube)
                elif stage_id == "mehta_6co":
                    sol = _solve_mehta_6co_search(local_cube)
                elif stage_id == "mehta_6cp":
                    sol = _solve_mehta_6cp_search(local_cube)
                elif stage_id == "mehta_l5ep":
                    sol = _solve_mehta_l5ep_search(local_cube)
                elif stage_id == "cf_mid_edges":
                    sol = _solve_cf_mid_edges_search(local_cube)
                if sol is not None:
                    moves = sol
                    ok = True
                    labels = ["Search" + (" (Fallback)" if used_fallback else "")] if sol else ["Skip (Already Solved)"]
                else:
                    labels = ["Search limit reached"]

        next_cube = cube.apply_moves(moves)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "stage_id": stage_id,
            "stage_name": sd["name"],
            "mode": mode,
            "alg_set_name": self.alg_sets[stage_cfg["alg_set_id"]]["name"] if stage_cfg.get("alg_set_id") in self.alg_sets else "(None)",
            "ok": ok,
            "moves": moves,
            "moves_str": format_moves(moves),
            "htm": count_htm(moves),
            "stm": count_stm(moves),
            "labels": labels,
            "label_str": " + ".join(labels) if labels else ("Skip" if ok else "Unsolved"),
            "time_ms": round(dt_ms, 2),
            "next_cube": next_cube,
            "next_frame": f_state,
        }

    def _solve_single_orientation(self, scr_tokens, invalid, method_profile, allow_override, first_face_key):
        t0 = time.perf_counter()
        cube = SOLVED_CUBE.apply_moves(scr_tokens)
        warnings = check_pipeline_compatibility(method_profile.get("stages", []))

        ff_key = first_face_key if first_face_key in FIRST_FACE_MAP and first_face_key != "auto" else DEFAULT_FIRST_FACE
        if _method_uses_top_first(method_profile):
            ff_label, ff_rot_str = FIRST_FACE_TOP_MAP[ff_key]
        else:
            ff_label, ff_rot_str = FIRST_FACE_MAP[ff_key]
        insp_tokens, _ = parse_moves(ff_rot_str or "")

        stage_results = []
        full_tokens = []
        stage_spans = []
        cur_cube = cube
        frame_state = SOLVED_CUBE

        # Apply initial inspection rotation if needed to place chosen First Face on Bottom (D) or Top (U)
        if insp_tokens:
            cur_cube = cur_cube.apply_moves(insp_tokens)
            frame_state = frame_state.apply_moves(insp_tokens)
            start_i = 0
            full_tokens.extend(insp_tokens)
            end_i = len(full_tokens)
            st_name = f"Orientation ({ff_label})"
            st_lbl = f"Inspection: {format_moves(insp_tokens)}"
            stage_spans.append((st_name, start_i, end_i, st_lbl, True))
            stage_results.append({
                "stage_id": "_orientation",
                "stage_name": st_name,
                "mode": "orientation",
                "alg_set_name": ff_label,
                "ok": True,
                "moves": list(insp_tokens),
                "moves_str": format_moves(insp_tokens),
                "htm": 0,
                "stm": 0,
                "labels": [st_lbl],
                "label_str": st_lbl,
                "time_ms": 0.0,
                "start_step": start_i,
                "end_step": end_i,
            })

        for st_cfg in method_profile.get("stages", []):
            res = self.solve_stage(cur_cube, st_cfg, allow_override=allow_override, frame_state=frame_state)
            start_i = len(full_tokens)
            full_tokens.extend(res["moves"])
            end_i = len(full_tokens)
            stage_spans.append((res["stage_name"], start_i, end_i, res["label_str"], res["ok"]))
            cur_cube = res["next_cube"]
            frame_state = res["next_frame"]
            res_clean = {k: v for k, v in res.items() if k not in ("next_cube", "next_frame")}
            res_clean["start_step"] = start_i
            res_clean["end_step"] = end_i
            stage_results.append(res_clean)

        solved = cur_cube.is_solved_any_orientation()
        sc, se = cur_cube.solved_piece_summary()
        total_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return {
            "method_id": method_profile.get("id", "custom"),
            "method_name": method_profile.get("name", "Custom Method"),
            "first_face": ff_key,
            "first_face_label": ff_label,
            "scramble": format_moves(scr_tokens),
            "scramble_tokens": scr_tokens,
            "invalid_scramble_tokens": invalid,
            "solved": solved,
            "solved_corners": sc,
            "solved_edges": se,
            "compatibility_warnings": warnings,
            "override_used": bool(allow_override and warnings),
            "stages": stage_results,
            "stage_spans": stage_spans,
            "solution_tokens": full_tokens,
            "solution_str": format_moves(full_tokens),
            "total_htm": count_htm(full_tokens),
            "total_stm": count_stm(full_tokens),
            "total_time_ms": total_ms,
        }

    def solve(self, scramble_str, method_profile, allow_override=False, first_face=DEFAULT_FIRST_FACE):
        scr_tokens, invalid = parse_moves(scramble_str)
        if first_face == "auto":
            t0 = time.perf_counter()
            best = None
            for ff_key in FIRST_FACE_COLORS:
                cand = self._solve_single_orientation(scr_tokens, invalid, method_profile, allow_override, ff_key)
                if best is None:
                    best = cand
                else:
                    # Prefer solved > higher solved pieces > lower HTM > lower STM
                    b_score = (1 if best["solved"] else 0, best["solved_corners"] + best["solved_edges"], -best["total_htm"], -best["total_stm"])
                    c_score = (1 if cand["solved"] else 0, cand["solved_corners"] + cand["solved_edges"], -cand["total_htm"], -cand["total_stm"])
                    if c_score > b_score:
                        best = cand
            best["total_time_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
            best["first_face_requested"] = "auto"
            return best

        res = self._solve_single_orientation(scr_tokens, invalid, method_profile, allow_override, first_face)
        res["first_face_requested"] = first_face
        return res


# ==============================================================================
# SECTION 3B-7: Batch Benchmarking, Export (JSON / CSV / TXT / MD) & Persistence
# ==============================================================================

def run_batch_benchmark(
    solver, method_profiles, num_scrambles=25, seed=None,
    allow_override=False, first_face=DEFAULT_FIRST_FACE, progress_cb=None,
):
    """Run identical random scrambles across 1 or more method profiles and compute aggregate stats."""
    rng = random.Random(seed) if seed is not None else random.Random()
    scrambles = [generate_random_scramble_3x3(20, rng=rng) for _ in range(num_scrambles)]

    reports = []
    total_jobs = max(1, len(method_profiles) * num_scrambles)
    done = 0

    for mp in method_profiles:
        runs = []
        alg_counter = Counter()
        stage_htm_sums = {}
        stage_counts = {}

        for idx, scr in enumerate(scrambles, start=1):
            res = solver.solve(scr, mp, allow_override=allow_override, first_face=first_face)
            runs.append({
                "run": idx,
                "scramble": scr,
                "first_face": res.get("first_face_label", first_face),
                "solved": res["solved"],
                "solved_corners": res["solved_corners"],
                "solved_edges": res["solved_edges"],
                "total_htm": res["total_htm"],
                "total_stm": res["total_stm"],
                "total_time_ms": res["total_time_ms"],
                "solution": res["solution_str"],
                "stages": [
                    {
                        "stage": s["stage_name"],
                        "ok": s["ok"],
                        "label": s["label_str"],
                        "htm": s["htm"],
                        "stm": s["stm"],
                        "moves": s["moves_str"],
                    }
                    for s in res["stages"]
                ],
            })
            for s in res["stages"]:
                sn = s["stage_name"]
                if s["stage_id"] == "_orientation":
                    continue
                stage_htm_sums[sn] = stage_htm_sums.get(sn, 0) + s["htm"]
                stage_counts[sn] = stage_counts.get(sn, 0) + 1
                for lbl in s["labels"]:
                    if lbl and not lbl.startswith(("Search", "Skip", "F2L ", "Inspection:", "Custom (")):
                        alg_counter[lbl] += 1
            done += 1
            if progress_cb is not None:
                progress_cb(done, total_jobs)

        solved_runs = [r for r in runs if r["solved"]]
        htms = [r["total_htm"] for r in solved_runs]
        stms = [r["total_stm"] for r in solved_runs]
        times = [r["total_time_ms"] for r in runs]

        summary = {
            "method_id": mp.get("id", "custom"),
            "method_name": mp.get("name", "Custom"),
            "first_face": (
                FIRST_FACE_TOP_MAP.get(first_face, (first_face, ""))[0]
                if _method_uses_top_first(mp) and first_face in FIRST_FACE_TOP_MAP
                else FIRST_FACE_MAP.get(first_face, (first_face, ""))[0]
            ),
            "num_scrambles": num_scrambles,
            "seed": seed,
            "solved_count": len(solved_runs),
            "success_rate_pct": round((100.0 * len(solved_runs) / num_scrambles) if num_scrambles else 0.0, 2),
            "avg_htm": round(sum(htms) / len(htms), 2) if htms else None,
            "min_htm": min(htms) if htms else None,
            "max_htm": max(htms) if htms else None,
            "avg_stm": round(sum(stms) / len(stms), 2) if stms else None,
            "avg_time_ms": round(sum(times) / len(times), 2) if times else 0.0,
            "stage_avg_htm": {
                sn: round(stage_htm_sums[sn] / stage_counts[sn], 2)
                for sn in stage_htm_sums
            },
            "top_algorithms": alg_counter.most_common(30),
        }
        reports.append({"summary": summary, "runs": runs})

    return {
        "app": f"{APP_NAME} — Method Solver",
        "version": APP_VERSION,
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "num_scrambles": num_scrambles,
        "seed": seed,
        "methods": reports,
    }


def export_benchmark_results(path, bench_data, fmt=None):
    """Export benchmark report to JSON, CSV, TXT, or Markdown."""
    if not fmt:
        fmt = os.path.splitext(path)[1].lower().lstrip(".") or "json"
    fmt = fmt.lower()

    if fmt == "json":
        _atomic_write(path, lambda f: json.dump(bench_data, f, indent=2))
        return

    if fmt == "csv":
        def _w_csv(f):
            w = csv.writer(f)
            w.writerow(["Method", "First Face", "Run #", "Solved", "Corners", "Edges", "HTM", "STM", "Time (ms)", "Scramble", "Solution", "Stage Breakdown"])
            for m in bench_data.get("methods", []):
                mname = m["summary"]["method_name"]
                for r in m["runs"]:
                    st_str = " | ".join(f"{s['stage']}: {s['label']} ({s['htm']})" for s in r["stages"])
                    w.writerow([
                        mname, r.get("first_face", ""), r["run"], "Yes" if r["solved"] else "No",
                        f"{r['solved_corners']}/8", f"{r['solved_edges']}/12",
                        r["total_htm"], r["total_stm"], r["total_time_ms"],
                        r["scramble"], r["solution"], st_str,
                    ])
        _atomic_write(path, _w_csv, newline="")
        return

    # TXT or Markdown report
    is_md = fmt == "md"
    lines = []
    if is_md:
        lines.append(f"# {APP_NAME} (v{APP_VERSION}) — Method Solver Benchmark Report")
        lines.append(f"- Generated: {bench_data.get('generated_at', '')}")
        lines.append(f"- Scrambles: {bench_data.get('num_scrambles', 0)} (Seed: {bench_data.get('seed')})\n")
    else:
        lines.append(f"{APP_NAME} (v{APP_VERSION}) — Method Solver Benchmark Report")
        lines.append(f"Generated: {bench_data.get('generated_at', '')} | Scrambles: {bench_data.get('num_scrambles', 0)} | Seed: {bench_data.get('seed')}")
        lines.append("=" * 72)

    for m in bench_data.get("methods", []):
        s = m["summary"]
        ff_txt = f" [First Face: {s.get('first_face', 'White (D)')}]" if s.get("first_face") else ""
        lines.append(f"\n## {s['method_name']}{ff_txt}" if is_md else f"\nMethod: {s['method_name']}{ff_txt}")
        lines.append(
            f"Solved: {s['solved_count']}/{s['num_scrambles']} ({s['success_rate_pct']}%) | "
            f"Avg HTM: {s['avg_htm']} (Min {s['min_htm']}, Max {s['max_htm']}) | "
            f"Avg STM: {s['avg_stm']} | Avg Time: {s['avg_time_ms']} ms"
        )
        if s["stage_avg_htm"]:
            st_line = ", ".join(f"{k}: {v}" for k, v in s["stage_avg_htm"].items())
            lines.append(f"Stage Avg HTM: {st_line}")
        if s["top_algorithms"]:
            top_line = ", ".join(f"{k} ({v}x)" for k, v in s["top_algorithms"][:12])
            lines.append(f"Top Algorithms: {top_line}")
        lines.append("")
        for r in m["runs"]:
            status = "SOLVED" if r["solved"] else f"PARTIAL ({r['solved_corners']}/8c {r['solved_edges']}/12e)"
            lines.append(f"  #{r['run']:>3} [{status}] ({r.get('first_face', '')}) HTM={r['total_htm']} STM={r['total_stm']} | Scramble: {r['scramble']}")
            lines.append(f"       Solution: {r['solution']}")

    payload = "\n".join(lines) + "\n"
    _atomic_write(path, lambda f: f.write(payload))


def _normalize_alg_pairs(raw_algs):
    """Accept [[name, alg], ...] or [{'name': ..., 'alg': ...}, ...] and return [(name, alg), ...]."""
    out = []
    if not isinstance(raw_algs, list):
        return out
    for idx, item in enumerate(raw_algs, 1):
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            name = str(item[0]).strip() or f"Alg {idx}"
            alg = str(item[1]).strip()
            if alg:
                out.append((name, alg))
        elif isinstance(item, dict):
            name = str(item.get("name", f"Alg {idx}")).strip() or f"Alg {idx}"
            alg = str(item.get("alg", "")).strip()
            if alg:
                out.append((name, alg))
    return out


def build_method_export_bundle(method_profile, all_alg_sets):
    """Build a self-contained v1.2 (schema_version=1) method JSON bundle including referenced alg sets."""
    stages_out = []
    referenced_ids = []
    for st in method_profile.get("stages", []):
        st_copy = {
            "stage_id": st.get("stage_id", ""),
            "alg_set_id": st.get("alg_set_id", ""),
            "mode": st.get("mode", "algs_first"),
            "max_depth": int(st.get("max_depth", 2)),
        }
        if st.get("custom_name"):
            st_copy["custom_name"] = str(st["custom_name"])
        if st.get("custom_moves"):
            st_copy["custom_moves"] = str(st["custom_moves"])
        stages_out.append(st_copy)
        aid = st_copy["alg_set_id"]
        if aid and aid in all_alg_sets and aid not in referenced_ids:
            referenced_ids.append(aid)

    bundled_sets = {}
    for aid in referenced_ids:
        aset = all_alg_sets[aid]
        bundled_sets[aid] = {
            "id": aid,
            "name": str(aset.get("name", aid)),
            "category": str(aset.get("category", "Custom")),
            "stage_hints": list(aset.get("stage_hints", [])),
            "description": str(aset.get("description", "")),
            "algs": [[str(n), str(a)] for n, a in _normalize_alg_pairs(aset.get("algs", []))],
        }

    bundle = {
        "schema_version": 1,
        "app_version": APP_VERSION,
        "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "id": str(method_profile.get("id", f"custom_{int(time.time())}")),
        "name": str(method_profile.get("name", "Custom Method")),
        "category": str(method_profile.get("category", "Custom")),
        "description": str(method_profile.get("description", "")),
        "stages": stages_out,
    }
    if method_profile.get("default_first_face"):
        bundle["default_first_face"] = str(method_profile["default_first_face"])
    if bundled_sets:
        bundle["alg_sets"] = bundled_sets
    return bundle


def unpack_method_import_bundle(raw_data, existing_alg_sets, fallback_name="Imported Method"):
    """Import v1.2 bundled method JSON (schema_version=1) or legacy v1.0/v1.1 method JSON.
    Returns (method_dict, new_custom_alg_sets_dict, notes_list). Raises ValueError if invalid."""
    if not isinstance(raw_data, dict):
        raise ValueError("JSON root must be an object.")

    # Allow wrapper {"method": {...}, "alg_sets": ...} OR direct method object
    m_raw = raw_data.get("method") if isinstance(raw_data.get("method"), dict) else raw_data
    raw_stages = m_raw.get("stages")
    if not isinstance(raw_stages, list) or not raw_stages:
        raise ValueError("Method JSON must contain a non-empty 'stages' list.")

    notes = []
    new_sets = {}
    id_remap = {}

    # Unpack bundled alg_sets (supports dict {id: {...}} or list [{id: ...}])
    raw_sets = raw_data.get("alg_sets")
    if raw_sets is None and isinstance(m_raw, dict):
        raw_sets = m_raw.get("alg_sets")

    set_items = []
    if isinstance(raw_sets, dict):
        for k, v in raw_sets.items():
            if isinstance(v, dict):
                item = dict(v)
                item.setdefault("id", str(k))
                set_items.append(item)
    elif isinstance(raw_sets, list):
        for idx, v in enumerate(raw_sets, 1):
            if isinstance(v, dict):
                item = dict(v)
                item.setdefault("id", f"imported_set_{idx}")
                set_items.append(item)

    used_ids = set(existing_alg_sets.keys())
    for item in set_items:
        orig_id = str(item.get("id", "")).strip()
        algs = _normalize_alg_pairs(item.get("algs", []))
        if not orig_id or not algs:
            continue
        # If identical alg set already exists (built-in or custom), reuse cleanly without duplicating
        if orig_id in existing_alg_sets:
            existing_algs = _normalize_alg_pairs(existing_alg_sets[orig_id].get("algs", []))
            if existing_algs == algs:
                id_remap[orig_id] = orig_id
                continue
            # Collision with different contents -> mint unique ID and remap
            n = 2
            new_id = f"{orig_id}_imp{n}"
            while new_id in used_ids:
                n += 1
                new_id = f"{orig_id}_imp{n}"
            id_remap[orig_id] = new_id
            used_ids.add(new_id)
            notes.append(f"Renamed colliding alg set '{orig_id}' -> '{new_id}'")
        else:
            new_id = orig_id
            id_remap[orig_id] = new_id
            used_ids.add(new_id)

        new_sets[new_id] = {
            "id": new_id,
            "name": str(item.get("name", new_id)).strip() or new_id,
            "category": str(item.get("category", "Custom")).strip() or "Custom",
            "stage_hints": [str(s) for s in item.get("stage_hints", []) if str(s) in STAGE_DEFS],
            "description": str(item.get("description", "")),
            "locked": False,
            "algs": algs,
        }

    # Validate and remap stages
    clean_stages = []
    for st in raw_stages:
        if not isinstance(st, dict):
            continue
        sid = str(st.get("stage_id", "")).strip()
        if sid not in STAGE_DEFS:
            notes.append(f"Skipped unknown stage '{sid}'")
            continue
        aid = str(st.get("alg_set_id", "") or "").strip()
        if aid in id_remap:
            aid = id_remap[aid]
        mode = str(st.get("mode", STAGE_DEFS[sid]["default_mode"]))
        if mode not in ("algs_only", "algs_first", "search_only"):
            mode = STAGE_DEFS[sid]["default_mode"]
        try:
            mdepth = max(1, min(6, int(st.get("max_depth", 2))))
        except Exception:
            mdepth = 2
        clean_stages.append(_make_stage(
            sid,
            alg_set_id=aid,
            mode=mode,
            max_depth=mdepth,
            custom_name=str(st.get("custom_name", "") or ""),
            custom_moves=str(st.get("custom_moves", "") or ""),
        ))

    if not clean_stages:
        raise ValueError("Method JSON did not contain any recognized stages.")

    method_dict = {
        "id": f"custom_{int(time.time() * 1000)}",
        "name": str(m_raw.get("name", fallback_name)).strip() or fallback_name,
        "category": str(m_raw.get("category", "Custom")).strip() or "Custom",
        "description": str(m_raw.get("description", "Imported method profile.")),
        "builtin": False,
        "stages": clean_stages,
    }
    dff = str(m_raw.get("default_first_face", "") or "").strip().lower()
    if dff in FIRST_FACE_MAP:
        method_dict["default_first_face"] = dff
    return method_dict, new_sets, notes



def run_headless_self_test(n_scrambles=25):
    """Comprehensive CLI self-test verifying FastCube3 accuracy, all 12 built-in methods,
    Don Taylor Blue Top-First orientation, all 6 first-face orientations + Auto color neutrality,
    custom move/rotation steps, bundled v1.2 JSON import/export, user-defined algs, and override."""
    print(f"=== {APP_NAME} v{APP_VERSION} — Method Solver Engine Headless Self-Test ===")
    # 1. Verify FastCube3 matches NxNCubeState(3) across random move sequences (including wide, slices, rotations)
    rng = random.Random(42)
    test_moves = [(b, m) for b in ALL_BASES for m in ALL_MODS]
    for trial in range(10):
        seq = [rng.choice(test_moves) for _ in range(30)]
        nxn = NxNCubeState(3)
        nxn.apply_tokens(seq)
        fc = SOLVED_CUBE.apply_moves(seq)
        assert fc == FastCube3.from_nxn(nxn), f"FastCube3 mismatch on trial {trial}!"
    print("[PASS] FastCube3 100% isomorphic to NxNCubeState(3) across all 54 moves (face/wide/slice/rot).")

    solver = MethodSolver(BUILTIN_ALG_SETS)
    bench = run_batch_benchmark(solver, BUILTIN_METHODS, num_scrambles=n_scrambles, seed=2026, first_face="white")
    all_ok = True
    for m in bench["methods"]:
        s = m["summary"]
        status = "PASS" if s["solved_count"] == n_scrambles else "FAIL"
        if status == "FAIL":
            all_ok = False
        print(
            f"[{status}] {s['method_name']:<48} | "
            f"{s['solved_count']}/{n_scrambles} ({s['success_rate_pct']:>5.1f}%) | "
            f"Avg HTM: {s['avg_htm']} | Avg STM: {s['avg_stm']} | Avg Time: {s['avg_time_ms']} ms"
        )

    # 2. Verify Don Taylor (1980) with Blue Top-First (book default) + Auto Color Neutral on physical NxNCubeState(3)
    dt_method = next(x for x in BUILTIN_METHODS if x["id"] == "don_taylor_1980")
    dt_ok = True
    for ff in ("blue", "white", "auto"):
        r_dt = solver.solve(generate_random_scramble_3x3(20, rng=rng), dt_method, first_face=ff)
        nxn_v = NxNCubeState(3)
        nxn_v.apply_tokens(r_dt["scramble_tokens"])
        nxn_v.apply_tokens(r_dt["solution_tokens"])
        if not (r_dt["solved"] and FastCube3.from_nxn(nxn_v).is_solved_any_orientation()):
            dt_ok = False
            all_ok = False
    print(f"[{'PASS' if dt_ok else 'FAIL'}] Don Taylor (1980) Top-First Blue + White + Auto Color Neutral verified on NxNCubeState(3).")

    # 3. Verify all 6 First-Face orientations + Auto Color Neutral across CFOP, Roux, ZZ
    scr_ff = generate_random_scramble_3x3(20, rng=rng)
    ff_ok = True
    for mid in ("cfop_full", "roux_full", "zz_coll_epll"):
        mp = next(x for x in BUILTIN_METHODS if x["id"] == mid)
        for ff in FIRST_FACE_COLORS + ["auto"]:
            r_ff = solver.solve(scr_ff, mp, first_face=ff)
            nxn_v = NxNCubeState(3)
            nxn_v.apply_tokens(r_ff["scramble_tokens"])
            nxn_v.apply_tokens(r_ff["solution_tokens"])
            phys_ok = FastCube3.from_nxn(nxn_v).is_solved_any_orientation()
            if not (r_ff["solved"] and phys_ok):
                ff_ok = False
                all_ok = False
                print(f"[FAIL] First-face {ff} on {mid} failed!")
    print(f"[{'PASS' if ff_ok else 'FAIL'}] All 6 First-Face colors + Auto Color Neutral verified on CFOP, Roux, and ZZ.")

    # 4. Verify Custom Moves & Cube Rotation steps mid-pipeline (e.g. y rotation + trigger between stages)
    rot_method = {
        "id": "custom_rot_test",
        "name": "Custom Rotation + Moves Pipeline",
        "stages": [
            _make_stage("custom_moves", custom_name="Setup Spin + Trigger", custom_moves="y R U R' U'"),
            _make_stage("cross", "", "search_only"),
            _make_stage("custom_moves", custom_name="Mid-Solve y' Rotation", custom_moves="y'"),
            _make_stage("f2l", "", "search_only"),
            _make_stage("custom_moves", custom_name="Pre-OLL y2 Rotation", custom_moves="y2"),
            _make_stage("oll", "cfop_full_oll", "algs_only", 2),
            _make_stage("pll", "cfop_pll_standard", "algs_only", 2),
        ],
    }
    rot_warns = check_pipeline_compatibility(rot_method["stages"])
    assert not rot_warns, f"Unexpected warnings on custom_moves pipeline: {rot_warns}"
    rot_solved = 0
    for _ in range(10):
        r_rot = solver.solve(generate_random_scramble_3x3(20, rng=rng), rot_method, first_face="green")
        nxn_v = NxNCubeState(3)
        nxn_v.apply_tokens(r_rot["scramble_tokens"])
        nxn_v.apply_tokens(r_rot["solution_tokens"])
        if r_rot["solved"] and FastCube3.from_nxn(nxn_v).is_solved_any_orientation():
            rot_solved += 1
    if rot_solved != 10:
        all_ok = False
    print(f"[{'PASS' if rot_solved == 10 else 'FAIL'}] Custom Move & Cube Rotation mid-pipeline steps (Green First Face): {rot_solved}/10 solved.")

    # 5. Verify v1.2 bundled JSON export/import round-trip + ID collision remapping
    bundle = build_method_export_bundle(dt_method, BUILTIN_ALG_SETS)
    assert bundle["schema_version"] == 1 and "alg_sets" in bundle and len(bundle["alg_sets"]) == 6
    # Simulate an ID collision by mutating one alg in the bundle before re-importing
    bundle_col = json.loads(json.dumps(bundle))
    bundle_col["alg_sets"]["dt1980_ll_eflip"]["algs"].append(["Extra", "R U R' U'"])
    imp_m, imp_sets, imp_notes = unpack_method_import_bundle(bundle_col, BUILTIN_ALG_SETS)
    assert len(imp_sets) == 1, f"Expected 1 remapped colliding set, got {len(imp_sets)}"
    remapped_id = next(iter(imp_sets.keys()))
    assert imp_m["stages"][-1]["alg_set_id"] == remapped_id
    assert imp_m.get("default_first_face") == "blue"
    print(f"[PASS] v1.2 Bundled JSON export/import round-trip + collision remap ({remapped_id}) verified.")

    # 6. Test hybrid mix with compatibility guard + override (CFOP F2L -> Roux CMLL -> PLL)
    hybrid = {
        "id": "test_hybrid",
        "name": "Hybrid: CFOP F2L + Roux CMLL + PLL",
        "stages": [
            _make_stage("cross", "", "search_only"),
            _make_stage("f2l", "", "search_only"),
            _make_stage("cmll", "roux_full_cmll_kian", "algs_only", 2),
            _make_stage("pll", "cfop_pll_standard", "algs_only", 2),
        ],
    }
    warns = check_pipeline_compatibility(hybrid["stages"])
    assert len(warns) >= 1, "Compatibility guard failed to warn on CMLL -> PLL!"
    h_res = solver.solve(generate_random_scramble_3x3(20, rng=rng), hybrid, allow_override=True)
    h_status = "Solved" if h_res["solved"] else f"Partial {h_res['solved_corners']}/8c {h_res['solved_edges']}/12e"
    print(
        f"[PASS] Compatibility guard caught {len(warns)} warning(s); override ran hybrid cleanly "
        f"(result: {h_status})."
    )

    # 7. Test custom user-defined alg set at BOTH F2L and OLL (only 2 algs in OLL: Line + Sune!)
    custom_sets = dict(BUILTIN_ALG_SETS)
    custom_sets["tiny_oll"] = {
        "id": "tiny_oll", "name": "Tiny 2-Alg OLL", "category": "Custom",
        "stage_hints": ["oll"], "locked": False,
        "algs": [("Line", "F R U R' U' F'"), ("Sune", "R U R' U R U2 R'")],
    }
    custom_sets["my_f2l"] = {
        "id": "my_f2l", "name": "My F2L Inserts", "category": "Custom",
        "stage_hints": ["f2l"], "locked": False,
        "algs": [("Sexy Insert", "R U R'"), ("U-Insert", "U R U' R'"), ("Sledge Insert", "R' F R F'")],
    }
    c_solver = MethodSolver(custom_sets)
    c_method = {
        "id": "custom_test", "name": "User F2L + 2-Alg OLL + PLL",
        "stages": [
            _make_stage("cross", "", "search_only"),
            _make_stage("f2l", "my_f2l", "algs_first"),
            _make_stage("oll", "tiny_oll", "algs_only", 4),
            _make_stage("pll", "cfop_pll_standard", "algs_only", 2),
        ],
    }
    c_solved = 0
    for i in range(10):
        r = c_solver.solve(generate_random_scramble_3x3(20, rng=rng), c_method, first_face="white")
        if r["solved"]:
            c_solved += 1
    if c_solved != 10:
        all_ok = False
    print(f"[{'PASS' if c_solved == 10 else 'WARN'}] Custom User F2L + Tiny 2-Alg OLL (depth 4) + PLL: {c_solved}/10 solved.")
    return all_ok


# ==============================================================================
# SECTION 4: cube_skins (All Qt-Supported Images + Animated GIF/WebP + Video Skins)
# Uses Qt native QImage, QMovie, and QMediaPlayer + QVideoSink.
# ==============================================================================

class SkinManager(QObject):
    """Manages per-face static images (any Qt-decodable format), animated images (QMovie), and looping videos (QMediaPlayer)."""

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
        self.anim_res = DEFAULT_ANIM_SKIN_RES
        self.anim_fps = DEFAULT_ANIM_SKIN_FPS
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

    def has_non_default_config(self):
        if self.global_gaps != "gapped" or self.crop_mode != "crop":
            return True
        return any(
            self.faces[f]["mode"] != "Picture Cube" or self.faces[f]["gaps"] != "inherit"
            for f in SKIN_FACE_ORDER
        )

    def reset_config_to_defaults(self):
        self.global_gaps = "gapped"
        self.crop_mode = "crop"
        for f in SKIN_FACE_ORDER:
            self.faces[f]["mode"] = "Picture Cube"
            self.faces[f]["gaps"] = "inherit"

    def set_anim_settings(self, anim_res=DEFAULT_ANIM_SKIN_RES, anim_fps=DEFAULT_ANIM_SKIN_FPS):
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
        status, _size_mb, size_msg = inspect_skin_file_size(path)
        if status == "missing":
            self.clear_face(fkey)
            return False, size_msg or "File not found."
        if status == "block":
            # Hard-block oversized files before any Qt image/video decoder opens them,
            # preserving whatever skin is currently applied to this face.
            return False, size_msg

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

        # 2. Potentially animated image (.gif, .webp, or any format whose Qt reader reports animation)
        probe = QImageReader(path)
        can_animate = ext in ANIM_IMAGE_EXTS or bool(probe.supportsAnimation())
        del probe
        if can_animate:
            movie = QMovie(path, parent=self)
            if movie.isValid() and movie.frameCount() != 1:
                movie.setCacheMode(QMovie.CacheMode.CacheNone)
                info["path"] = path
                info["media_type"] = "gif"
                info["last_video_ts"] = 0.0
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

        # 3. Static image (any format Qt can decode, plus single-frame .gif/.webp)
        raw = self._read_static_qimage(path)
        if raw.isNull():
            self.clear_face(fkey)
            detail = f" ({self._last_read_error})" if getattr(self, "_last_read_error", "") else ""
            return False, (
                f"Unsupported or corrupted image file{detail}. If this is an uncommon format, "
                "the matching Qt image plugin may not be installed."
            )

        info["path"] = path
        info["media_type"] = "image"
        info["version"] += 1
        ok = self._store_frame_image(fkey, raw, self.static_res, smooth=True, check_alpha=True)
        if not ok:
            self.clear_face(fkey)
            return False, "Failed to prepare image."
        return True, "Loaded image"

    def _read_static_qimage(self, path):
        """Decode any Qt-supported image: honours EXIF orientation, renders SVG sharply, falls back to QImage."""
        self._last_read_error = ""
        try:
            reader = QImageReader(path)
            reader.setAutoTransform(True)
            fmt_name = bytes(reader.format()).decode("ascii", "ignore").lower() if reader.format() else ""
            if fmt_name in ("svg", "svgz"):
                natural = reader.size()
                if natural.isValid() and natural.width() > 0 and natural.height() > 0:
                    k = (self.static_res * 2.0) / float(max(natural.width(), natural.height()))
                    reader.setScaledSize(QSize(max(1, round(natural.width() * k)), max(1, round(natural.height() * k))))
            img = reader.read()
            if not img.isNull():
                return img
            self._last_read_error = reader.errorString()
        except Exception as exc:
            self._last_read_error = str(exc)
        return QImage(path)

    def _on_gif_frame(self, fkey):
        info = self.faces[fkey]
        movie = info["movie"]
        if movie is None:
            return
        now = time.perf_counter()
        if info["qimage"] is not None and (now - info.get("last_video_ts", 0.0)) < (0.85 / max(1, self.anim_fps)):
            return  # throttle fast GIF/WebP frames to the configured skin FPS (video frames already are)
        info["last_video_ts"] = now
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

    def scan_folder_files(self, folder):
        """Return {fkey: filepath} for matched White/Yellow/Green/Blue/Orange/Red media files in folder."""
        files_by_stem = {}
        try:
            entries = sorted(os.listdir(folder))
        except OSError:
            entries = []
        for fn in entries:
            stem, ext = os.path.splitext(fn)
            if ext.lower() in SKIN_MEDIA_EXTS:
                files_by_stem[stem.lower()] = os.path.join(folder, fn)

        matched = {}
        for fkey in SKIN_FACE_ORDER:
            name_low = FACE_DEFS[fkey]["label"].lower()
            if name_low in files_by_stem:
                matched[fkey] = files_by_stem[name_low]
        return matched

    def load_from_folder_detailed(self, folder, skip_faces=None):
        skip_set = set(skip_faces or ())
        self.reset_config_to_defaults()
        cfg_path = os.path.join(folder, "skin_config.json")
        if os.path.exists(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                if cfg.get("global_gaps") in ("gapped", "seamless"):
                    self.global_gaps = cfg["global_gaps"]
                if cfg.get("crop_mode") in ("crop", "stretch"):
                    self.crop_mode = cfg["crop_mode"]
                for fkey, fdata in cfg.get("faces", {}).items():
                    if fkey in self.faces and isinstance(fdata, dict):
                        if fdata.get("mode") in ("Picture Cube", "Repeat Sticker"):
                            self.faces[fkey]["mode"] = fdata["mode"]
                        if fdata.get("gaps") in ("inherit", "gapped", "seamless"):
                            self.faces[fkey]["gaps"] = fdata["gaps"]
            except Exception:
                pass

        matched = self.scan_folder_files(folder)
        loaded, missing, blocked, skipped = [], [], [], []
        for fkey in SKIN_FACE_ORDER:
            label = FACE_DEFS[fkey]["label"]
            if fkey in skip_set:
                self.clear_face(fkey)
                skipped.append(label)
                continue
            if fkey in matched:
                fpath = matched[fkey]
                status, size_mb, _msg = inspect_skin_file_size(fpath)
                if status == "block":
                    self.clear_face(fkey)
                    blocked.append((label, os.path.basename(fpath), size_mb))
                    continue
                ok, _ = self.load_face_file(fkey, fpath)
                (loaded if ok else missing).append(label)
            else:
                self.clear_face(fkey)
                missing.append(label)
        return {
            "loaded": loaded,
            "missing": missing,
            "blocked": blocked,
            "skipped": skipped,
        }

    def load_from_folder(self, folder, skip_faces=None):
        res = self.load_from_folder_detailed(folder, skip_faces=skip_faces)
        return res["loaded"], res["missing"]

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
        self._gl_error = ""
        self._last_main_cx = None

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

    def main_cube_center_x(self, width=None):
        """X position (px) of the main cube's centre in the last rendered frame (used for drag-side detection)."""
        if self._last_main_cx is None:
            return (width if width is not None else self.width()) * 0.5
        return self._last_main_cx

    @staticmethod
    def _cube_screen_extents(view_base_mat, is_persp):
        """Projected bounding box (at scale 1) of the cube's 8 outer corners at the current Cube View angles.
        The corner set is unchanged by any 90° cube rotation, so the fit is stable after every snap."""
        xs, ys = [], []
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    p = mat_vec(view_base_mat, (sx, sy, sz))
                    f = 8.5 / (8.5 - p[2]) if is_persp else 1.0
                    xs.append(p[0] * f)
                    ys.append(-p[1] * f)
        return min(xs), max(xs), min(ys), max(ys)

    @staticmethod
    def _fit_cube_in_region(ext, region, margin=1.12):
        """Return (scale, cx, cy) placing the cube's projected box centred inside region (x0, y0, x1, y1)."""
        x0, y0, x1, y1 = region
        rw = max(1.0, float(x1 - x0))
        rh = max(1.0, float(y1 - y0))
        ew = max(1e-6, (ext[1] - ext[0]) * margin)
        eh = max(1e-6, (ext[3] - ext[2]) * margin)
        s = min(rw / ew, rh / eh)
        cx = (x0 + x1) / 2.0 - (ext[0] + ext[1]) / 2.0 * s
        cy = (y0 + y1) / 2.0 - (ext[2] + ext[3]) / 2.0 * s
        return s, cx, cy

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
        except Exception as gl_exc:
            self._gl_ready = False
            self._gl_failed = True
            self._gl_error = repr(gl_exc)
            _log_once("OpenGL initialisation failed; using QPainter fallback: " + self._gl_error)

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
        ref_mat = mat_mul(self.view_base_mat, flat_matrix_for(self.orig_f, self.orig_t))
        pip_box = None
        ref_cx = ref_cy = ref_scale = 0.0
        pad = 12
        if self.show_ref_cube and w >= 240 and h >= 200:
            pip_w = max(116, min(206, int(min(w * 0.27, h * 0.33))))
            pip_h = int(pip_w * 1.06)
            x1 = w - pad
            y0 = pad
            x0 = x1 - pip_w
            y1 = y0 + pip_h
            pip_box = (x0, y0, x1, y1)
            ref_cx = (x0 + x1) / 2.0
            ref_cy = y0 + 24 + (pip_h - 24) / 2.0
            ref_scale = min(pip_w, pip_h - 24) * (0.295 if not is_persp else 0.27)

        # v9.7: fit the main cube into the free area (left of or below the inset) so the two never overlap
        ext = self._cube_screen_extents(self.view_base_mat, is_persp)
        if pip_box is None:
            regions = [(pad, pad, w - pad, h - pad)]
        else:
            regions = [
                (pad, pad, pip_box[0] - pad, h - pad),
                (pad, pip_box[3] + pad, w - pad, h - pad),
            ]
        best = None
        for reg in regions:
            if reg[2] - reg[0] < 40 or reg[3] - reg[1] < 40:
                continue
            fit = self._fit_cube_in_region(ext, reg)
            if best is None or fit[0] > best[0]:
                best = fit
        if best is None:
            best = self._fit_cube_in_region(ext, (pad, pad, w - pad, h - pad))
        main_scale, main_cx, main_cy = best
        self._last_main_cx = main_cx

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
                    GL.glEnable(GL.GL_SCISSOR_TEST)
                    GL.glScissor(sx, sy, sw, sh)
                    # v9.7: transparent inset — only reset depth so the inset cube sits on the main background
                    GL.glClear(GL.GL_DEPTH_BUFFER_BIT)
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
            except Exception as gl_exc:
                try:
                    painter.endNativePainting()
                except Exception:
                    pass
                self._gl_failed = True
                self._gl_error = repr(gl_exc)
                _log_once("OpenGL render failed; using QPainter fallback: " + self._gl_error)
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
        main_letter_font = cached_font("Segoe UI", max(7, int(main_scale * 0.085)), True)
        for lx, ly, letter in main_letters:
            self._draw_shadow_text(painter, lx, ly, letter, main_letter_font)
        if self.show_labels:
            self._draw_front_top_badges(
                painter, self.rot_matrix, self.trans_f, self.trans_t,
                main_cx, main_cy, main_scale, is_persp,
            )

        if pip_box is not None:
            x0, y0, x1, y1 = pip_box
            outline = QColor(self.border_hex)
            outline.setAlpha(150)
            painter.setPen(QPen(outline, 1.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(x0 + 0.5, y0 + 0.5, (x1 - x0) - 1.0, (y1 - y0) - 1.0), 6.0, 6.0)

            ref_letter_font = cached_font("Segoe UI", max(6, int(ref_scale * 0.11)), True)
            for lx, ly, letter in ref_letters:
                self._draw_shadow_text(painter, lx, ly, letter, ref_letter_font)
            if self.show_labels:
                self._draw_front_top_badges(
                    painter, ref_mat, self.orig_f, self.orig_t,
                    ref_cx, ref_cy, ref_scale, is_persp,
                )
            painter.setFont(cached_font("Segoe UI", 9, True))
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
            ref_letters_out.extend(
                self._draw_cube_qpainter(
                    painter, self.ref_cube, ref_mat, ref_cx, ref_cy, ref_scale,
                    self.orig_f, self.orig_t, is_persp, None, False,
                )
            )


# ==============================================================================
# Flattened 2D 6-Face Cube Net (+ with Back on Right) & Mini 3D Scrambled Cube
# ==============================================================================

NET_FACE_GRID = {
    "U": (1, 0),
    "L": (0, 1),
    "F": (1, 1),
    "R": (2, 1),
    "B": (3, 1),
    "D": (1, 2),
}


def extract_cube_net_grids(cube_state):
    """Return {face_key: [[sticker_dict or None] * n for _ in range(n)]} for U, L, F, R, B, D."""
    n = cube_state.n
    max_c = n - 1
    normal_to_face = {FACE_DEFS[f]["normal"]: f for f in FACE_ORDER}
    grids = {f: [[None] * n for _ in range(n)] for f in NET_FACE_GRID}

    for cubie in cube_state.cubies:
        ix, iy, iz = cubie["pos"]
        for norm, st in cubie["stickers"].items():
            fkey = normal_to_face.get(norm)
            if fkey not in grids:
                continue
            u_vec, v_vec = CUBIE_BASIS[norm]
            lu = ix * u_vec[0] + iy * u_vec[1] + iz * u_vec[2]
            lv = ix * v_vec[0] + iy * v_vec[1] + iz * v_vec[2]
            col = (lu + max_c) // 2
            row = (max_c - lv) // 2
            if 0 <= row < n and 0 <= col < n:
                grids[fkey][row][col] = st
    return grids


class CubeNet2DWidget(QWidget):
    """Flattened 6-face 2D cube net (+ with Back on right) supporting 2x2x2-7x7x7 & full custom skins."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(220, 150)
        self.cube_state = None
        self.skins = None
        self.show_letters = True
        self.bg_hex = "#161822"
        self.fg_hex = "#E6EAF2"
        self.border_hex = "#3A4058"

    def set_state(self, cube_state, skins, show_letters, bg_hex, fg_hex, border_hex):
        self.cube_state = cube_state
        self.skins = skins
        self.show_letters = bool(show_letters)
        self.bg_hex = bg_hex
        self.fg_hex = fg_hex
        self.border_hex = border_hex
        self.update()

    def paintEvent(self, event):
        w = self.width()
        h = self.height()
        if w < 24 or h < 24:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        painter.fillRect(0, 0, w, h, QColor(self.bg_hex))
        painter.setPen(QPen(QColor(self.border_hex), 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0))

        # Subtle title strip
        title_h = 20
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor(self.fg_hex))
        painter.drawText(QRectF(6, 2, w - 12, title_h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, "2D Cube Net (All 6 Sides)")

        if self.cube_state is None:
            painter.end()
            return

        n = max(1, int(self.cube_state.n))
        grids = extract_cube_net_grids(self.cube_state)
        use_skins = self.skins is not None and self.skins.has_any_skin()

        pad_x = 12.0
        pad_top = title_h + 6.0
        pad_bot = 10.0
        avail_w = max(40.0, w - 2.0 * pad_x)
        avail_h = max(30.0, h - pad_top - pad_bot)

        # 4 face columns x 3 face rows with small inter-face gap
        gap_ratio = 0.08
        face_px = min(
            avail_w / (4.0 + 3.0 * gap_ratio),
            avail_h / (3.0 + 2.0 * gap_ratio),
        )
        face_gap = face_px * gap_ratio
        total_w = 4.0 * face_px + 3.0 * face_gap
        total_h = 3.0 * face_px + 2.0 * face_gap
        origin_x = (w - total_w) / 2.0
        origin_y = pad_top + (avail_h - total_h) / 2.0

        cell_px = face_px / n
        uv_corners = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
        base_brush = QBrush(QColor("#11111B"))
        face_border_pen = QPen(QColor("#0B0C12"), 1.2)
        sticker_pen = QPen(QColor("#181926"), 1.0)
        no_pen = QPen(Qt.PenStyle.NoPen)

        letter_sz = max(6, min(14, int(cell_px * 0.45)))
        letter_font = QFont("Segoe UI", letter_sz, QFont.Weight.Bold)

        for fkey, (gc, gr) in NET_FACE_GRID.items():
            fx = origin_x + gc * (face_px + face_gap)
            fy = origin_y + gr * (face_px + face_gap)

            # Dark plastic backing for each face
            painter.setPen(face_border_pen)
            painter.setBrush(base_brush)
            painter.drawRect(QRectF(fx, fy, face_px, face_px))

            face_grid = grids[fkey]
            for r in range(n):
                for c in range(n):
                    st = face_grid[r][c]
                    if st is None:
                        continue
                    orig_f = st["orig_face"]
                    seamless = use_skins and self.skins.face_is_seamless(orig_f)
                    pad = 0.0 if seamless else max(0.8, cell_px * 0.07)

                    sx0 = fx + c * cell_px + pad
                    sy0 = fy + r * cell_px + pad
                    sx1 = fx + (c + 1) * cell_px - pad
                    sy1 = fy + (r + 1) * cell_px - pad
                    srect = QRectF(sx0, sy0, max(1.0, sx1 - sx0), max(1.0, sy1 - sy0))

                    # Base sticker color (also acts as backdrop for transparent skins)
                    painter.setPen(no_pen if seamless else sticker_pen)
                    painter.setBrush(QBrush(QColor(st["color"])))
                    painter.drawRect(srect)

                    # Reflect any custom skin (static image, animated GIF/WebP, or video)
                    if use_skins and self.skins.has_face_skin(orig_f):
                        qimg = self.skins.get_face_qimage(orig_f)
                        if qimg is not None and not qimg.isNull():
                            iw, ih = qimg.width(), qimg.height()
                            rot_k = st["rot_steps"] % 4
                            tile_uvs = uv_corners[rot_k:] + uv_corners[:rot_k]
                            is_repeat = self.skins.faces[orig_f]["mode"] == "Repeat Sticker" or n == 1
                            if is_repeat:
                                src_poly = QPolygonF([QPointF(u * iw, v * ih) for (u, v) in tile_uvs])
                            else:
                                sc_col, sc_row = st["col"], st["row"]
                                src_poly = QPolygonF([
                                    QPointF(((sc_col + u) / n) * iw, ((sc_row + v) / n) * ih)
                                    for (u, v) in tile_uvs
                                ])
                            dst_poly = QPolygonF([
                                QPointF(sx0, sy0),
                                QPointF(sx0, sy1),
                                QPointF(sx1, sy1),
                                QPointF(sx1, sy0),
                            ])
                            xform = QTransform()
                            if QTransform.quadToQuad(src_poly, dst_poly, xform):
                                painter.save()
                                painter.setClipRect(srect)
                                painter.setTransform(xform, True)
                                painter.drawImage(0, 0, qimg)
                                painter.restore()
                                if not seamless:
                                    painter.setPen(sticker_pen)
                                    painter.setBrush(Qt.BrushStyle.NoBrush)
                                    painter.drawRect(srect)

                    if self.show_letters and st.get("letter"):
                        CubeGLViewport._draw_shadow_text(
                            painter,
                            (sx0 + sx1) / 2.0,
                            (sy0 + sy1) / 2.0,
                            st["letter"],
                            letter_font,
                        )

        painter.end()


class MiniCube3DWidget(QWidget):
    """Compact 3D scrambled cube preview (pure QPainter, zero second OpenGL context, full skin support)."""

    mouse_pressed = Signal(float, float, int)
    mouse_dragged = Signal(float, float)
    mouse_released = Signal()

    _project_pt = staticmethod(CubeGLViewport._project_pt)
    _draw_face_badge = staticmethod(CubeGLViewport._draw_face_badge)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(170, 150)
        self.main_cube = None
        self.rot_matrix = flat_matrix_for("F", "U")
        self.trans_f = "F"
        self.trans_t = "U"
        self.projection = DEFAULT_PROJECTION
        self.show_labels = True
        self.show_letters = True
        self.skins = None
        self.bg_hex = "#161822"
        self.fg_hex = "#E6EAF2"
        self.border_hex = "#3A4058"

    def set_state(
        self,
        main_cube,
        rot_matrix,
        trans_f,
        trans_t,
        projection,
        show_labels,
        show_letters,
        skins,
        bg_hex,
        fg_hex,
        border_hex,
    ):
        self.main_cube = main_cube
        self.rot_matrix = rot_matrix
        self.trans_f = trans_f
        self.trans_t = trans_t
        self.projection = projection
        self.show_labels = bool(show_labels)
        self.show_letters = bool(show_letters)
        self.skins = skins
        self.bg_hex = bg_hex
        self.fg_hex = fg_hex
        self.border_hex = border_hex
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            self.mouse_pressed.emit(float(pos.x()), float(pos.y()), self.width())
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

    def paintEvent(self, event):
        w = self.width()
        h = self.height()
        if w < 24 or h < 24:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        painter.fillRect(0, 0, w, h, QColor(self.bg_hex))
        painter.setPen(QPen(QColor(self.border_hex), 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0))

        title_h = 20
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor(self.fg_hex))
        painter.drawText(QRectF(6, 2, w - 12, title_h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, "Mini 3D Cube")

        if self.main_cube is None:
            painter.end()
            return

        is_persp = (self.projection == "persp")
        avail_h = max(30.0, h - title_h - 6.0)
        cx = w / 2.0
        cy = title_h + avail_h * 0.50
        scale = min(w * 0.86, avail_h * 0.86) * (0.295 if not is_persp else 0.27)
        use_skins = self.skins is not None and self.skins.has_any_skin()

        letters = CubeGLViewport._draw_cube_qpainter(
            self, painter, self.main_cube, self.rot_matrix, cx, cy, scale,
            self.trans_f, self.trans_t, is_persp, None, use_skins,
        )
        letter_font = QFont("Segoe UI", max(6, int(scale * 0.11)), QFont.Weight.Bold)
        for lx, ly, letter in letters:
            CubeGLViewport._draw_shadow_text(painter, lx, ly, letter, letter_font)
        if self.show_labels:
            CubeGLViewport._draw_front_top_badges(
                self, painter, self.rot_matrix, self.trans_f, self.trans_t,
                cx, cy, scale, is_persp,
            )

        painter.end()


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
        btn_split = QPushButton("Reset Column Widths")
        btn_split.setToolTip("Reset this mode's column widths to their default proportions")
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
        self._syncing_ui = False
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
            skin_format_summary_text(compact=True) + "\n"
            "Formats can be mixed freely across sides (e.g., White.mp4, Yellow.gif, Green.png). "
            "For Skin Folders, name files: White, Yellow, Green, Blue, Orange, Red.\n"
            f"File-size guard (all formats): warns above {SKIN_WARN_MB} MB and blocks files above {SKIN_MAX_MB} MB. "
            "The app always starts with standard Rubik's Cube colors — save your custom skin to reload anytime.\n"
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
        self.save_skin_btn.setEnabled(
            self.app.skins.has_any_skin() or self.app.skins.has_non_default_config()
        )
        has_anim = self.app.skins.has_any_animated_skin()
        self.pause_anim_btn.setEnabled(has_anim)
        self.pause_anim_btn.setText(
            "Resume Animated Skins" if self.app.skins.user_paused else "Pause Animated Skins"
        )

    def _toggle_anim_pause(self):
        self.app.toggle_skins_paused()
        self._refresh_btn_states()

    def _save_custom_skin(self):
        self.app.save_custom_skin_prompt(parent_win=self, allow_config_only=True)
        self._refresh_btn_states()

    def _apply_skin_opts(self):
        if self._syncing_ui:
            return
        new_gaps = "seamless" if self.rb_seamless.isChecked() else "gapped"
        new_crop = "stretch" if self.rb_stretch.isChecked() else "crop"
        if new_gaps == self.app.skins.global_gaps and new_crop == self.app.skins.crop_mode:
            return
        need_reload = self.app.skins.crop_mode != new_crop
        self.app.skins.global_gaps = new_gaps
        self.app.skins.crop_mode = new_crop
        if need_reload:
            self.app.skins.reload_all()
        self.app.on_skins_updated(mark_dirty=True)
        self._refresh_btn_states()

    def _on_face_mode_gap(self, fkey):
        if self._syncing_ui:
            return
        new_mode = self.face_mode_combos[fkey].currentText()
        new_gaps = self.face_gap_combos[fkey].currentText()
        info = self.app.skins.faces[fkey]
        if info["mode"] == new_mode and info["gaps"] == new_gaps:
            return
        info["mode"] = new_mode
        info["gaps"] = new_gaps
        self.app.on_skins_updated(mark_dirty=True)
        self._refresh_btn_states()

    def _pick_face_file(self, fkey):
        all_pat = " ".join(f"*{e}" for e in SKIN_MEDIA_EXTS)
        img_pat = " ".join(f"*{e}" for e in SKIN_IMAGE_EXTS)
        vid_pat = " ".join(f"*{e}" for e in VIDEO_EXTS)
        path, _ = QFileDialog.getOpenFileName(
            self,
            f"Select Image, GIF, or Video for {FACE_DEFS[fkey]['name']}",
            "",
            f"All Skin Media ({all_pat});;Images & GIFs ({img_pat});;Videos ({vid_pat});;All Files (*)",
        )
        if not path:
            return
        if not self.app.confirm_skin_file_for_ui(path, parent_win=self):
            return
        ok, msg = self.app.skins.load_face_file(fkey, path)
        if ok:
            self.face_file_lbls[fkey].setText(self._format_face_label(fkey))
            self.app.on_skins_updated(mark_dirty=True)
            self._refresh_btn_states()
        else:
            QMessageBox.critical(self, "Skin Load Error", f"Could not load media:\n{msg}")

    def _clear_face(self, fkey):
        had_skin = bool(self.app.skins.faces[fkey]["path"])
        self.app.skins.clear_face(fkey)
        self.face_file_lbls[fkey].setText("(Solid Color)")
        self.app.on_skins_updated(mark_dirty=had_skin)
        self._refresh_btn_states()

    def _load_skin_folder(self):
        self.app.load_skin_folder_prompt(parent_win=self)
        self._refresh_all_rows()

    def _clear_all_skins(self):
        self.app.clear_all_skins()
        self._refresh_all_rows()

    def _refresh_all_rows(self):
        sm = self.app.skins
        self._syncing_ui = True
        try:
            (self.rb_seamless if sm.global_gaps == "seamless" else self.rb_gapped).setChecked(True)
            (self.rb_stretch if sm.crop_mode == "stretch" else self.rb_crop).setChecked(True)
            for fkey in SKIN_FACE_ORDER:
                self.face_file_lbls[fkey].setText(self._format_face_label(fkey))
                self.face_mode_combos[fkey].setCurrentText(sm.faces[fkey]["mode"])
                self.face_gap_combos[fkey].setCurrentText(sm.faces[fkey]["gaps"])
        finally:
            self._syncing_ui = False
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
        file_changed = False
        folder_loaded = False
        for p in urls:
            if os.path.isdir(p):
                self.app._load_skin_folder_with_guard(p, parent_win=self, title="Skin Folder Dropped")
                folder_loaded = True
            elif os.path.splitext(p)[1].lower() in SKIN_MEDIA_EXTS:
                if not self.app.confirm_skin_file_for_ui(p, parent_win=self):
                    continue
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
                    file_changed = True
                else:
                    QMessageBox.critical(self, "Skin Load Error", f"Could not load media:\n{err}")
        if file_changed:
            self.app.on_skins_updated(mark_dirty=True)
        if file_changed or folder_loaded:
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

        col_hint = QLabel(
            "Column layout: drag any column's title strip (⠿) to reorder columns in each mode, drag the dividers "
            "to resize them, and use Mode -> Lock Column Layout / Reset Column Layout (This Mode)."
        )
        col_hint.setWordWrap(True)
        col_hint.setObjectName("panelLabel")
        lay.addWidget(col_hint)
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
        self.anim_res_combo.addItems(["256 px (Default / Fastest)", "512 px (Balanced)", "768 px (High Detail)"])
        res_map = {256: 0, 512: 1, 768: 2}
        self.anim_res_combo.setCurrentIndex(res_map.get(perf.get("anim_skin_res", DEFAULT_ANIM_SKIN_RES), 0))
        self.anim_res_combo.currentIndexChanged.connect(self._save_perf)
        r_media.addWidget(self.anim_res_combo)

        r_media.addSpacing(14)
        r_media.addWidget(QLabel("Video FPS Cap:"))
        self.anim_fps_combo = QComboBox()
        self.anim_fps_combo.addItems(["24 FPS (Default)", "30 FPS", "60 FPS"])
        fps_map = {24: 0, 30: 1, 60: 2}
        self.anim_fps_combo.setCurrentIndex(fps_map.get(perf.get("anim_skin_fps", DEFAULT_ANIM_SKIN_FPS), 0))
        self.anim_fps_combo.currentIndexChanged.connect(self._save_perf)
        r_media.addWidget(self.anim_fps_combo)
        r_media.addStretch()
        skin_lay.addLayout(r_media)

        skin_guard_lbl = QLabel(
            f"Skin file-size safety guard: warns above {SKIN_WARN_MB} MB and blocks files above {SKIN_MAX_MB} MB (all formats)."
        )
        skin_guard_lbl.setWordWrap(True)
        skin_lay.addWidget(skin_guard_lbl)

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
            "Playback, Timer and Method Solver modes are separate scopes, so the same key can safely "
            "control each of them."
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

        for scope_key in KEYBIND_SCOPE_LABELS:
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

        sub = QLabel(f"Version {APP_VERSION} — Single-File PySide6 + OpenGL Desktop Edition")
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
            "• 4 Dedicated Working Modes (Mode Menu): Switch cleanly between Translation Mode, "
            "Playback Mode (large 3D cube + timeline scrubber, clickable moves, TPS presets & csTimer solve player), "
            "Timer / Stopwatch Mode (giant WCA timer stage, 15s inspection, hideable 2D skinned 6-face net & mini 3D scrambled cube, Ao5/Ao12 stats), "
            "and Method Solver Mode (solve any 3x3x3 scramble with 12 built-in methods or your own pipelines, custom algorithm sets and batch benchmarks).",
            "• 629+ Built-In Algorithms & 5-Field Search (Ctrl+K): Built-in method packs live in data/algorithms/*.json "
            "while your personal Custom & Basics stay separate; search Case, Category, Cuber Set, Moves, and Algorithm simultaneously.",
            "• Stepped TPS Speed (0.25–20.0 TPS) & Custom Keybinds: Dial in exact Turns Per Second, "
            "or remap any keyboard shortcut in File -> Preferences -> Keybinds.",
            "• Editable UI Themes, Safer Cube Skins & Patch Notes: Edit data/themes.json and reload live, "
            "apply image/GIF/video Cube Skins (defaulting to lightweight 256 px / 24 FPS with a 25 MB / 50 MB size guard and clean standard-color startup), "
            "and browse all documentation & Patch Notes directly from the Help menu.",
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
        help_body_map = {
            "controls": load_help_text("controls", HELP_CONTROLS),
            "notation": load_help_text("notation", HELP_NOTATION),
            "translation": load_help_text("translation", HELP_TRANSLATION),
            "library_playback": load_help_text("library_playback", HELP_LIBRARY_PLAYBACK),
            "method_solver": load_help_text("method_solver", HELP_METHOD_SOLVER),
            "cube_skins": get_skins_help_text(),
            "shortcuts": shortcuts_text,
            "patch_notes": load_help_text("patch_notes", HELP_PATCH_NOTES),
        }
        tabs = [(title, help_body_map.get(key, "")) for key, title in HELP_TABS_META]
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

        # Size wide enough to fit all 8 tabs in one row; enable tab scroll buttons only on narrow displays
        tab_bar_w = self.nb.tabBar().sizeHint().width() + 56
        target_w = max(1120, tab_bar_w)
        screen = QApplication.primaryScreen()
        if screen is not None:
            max_avail_w = max(960, screen.availableGeometry().width() - 60)
            if tab_bar_w > max_avail_w:
                self.nb.setUsesScrollButtons(True)
            target_w = min(target_w, max_avail_w)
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
        c_lbl = QLabel("Coded by: Gemini 4 Neon (Google) / Claude (Anthropic)")
        c_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        r_lbl = QLabel(APP_REVISION_CREDIT)
        r_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(p_lbl)
        layout.addWidget(c_lbl)
        layout.addWidget(r_lbl)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep2)

        credits_lbl = QLabel(
            "Algorithm & Method Sources\n"
            "• Basics: Standard speedcubing, CFOP & Petrus fundamentals\n"
            "• OLL (2-Look & Full 57): Speedsolving.com Wiki & community\n"
            "• PLL (21 cases — sets): AI Searched, J Perm, CubeHead, CubeSkills (Feliks Zemdegs), Yiheng Wang\n"
            "• Roux (2-Look, LSE & Full 42 CMLL): Gilles Roux; CMLL sets by Kian Mansour,\n"
            "  Sean Patrick Villanueva, Alexander Lau, CriticalCubing\n"
            "• ZZ: Zbigniew Zborowski (EOLine first proposed by Ryan Heise, 2003); COLL: Phil Yu\n"
            "  (asmallkitten), Conrad Rider, Tao Yu, J Perm / CubeSkills\n"
            "• ZBLL Starter Subset: ZBLL by Zbigniew Zborowski & Ron van Bruchem; algorithms from\n"
            "  Tao Yu & Justin Taylor and SpeedCubeDB\n"
            "• Layer-by-Layer & Classic method: Don Taylor — 'Mastering Rubik's Cube' (1980)\n"
            "• Petrus: Lars Petrus  •  Mehta-OS: Yash Mehta\n"
            "• Corners-First: Ernő Rubik (original corners-first); Waterman method by Marc Waterman\n"
            "  & Daan Krammer\n"
            "• Blindfolded: Old (Classic) Pochmann by Stefan Pochmann; Speffz lettering scheme\n"
            "• Solve Playback Format: csTimer (Shuang Chen)"
        )
        credits_lbl.setWordWrap(True)
        credits_lbl.setFont(QFont("Segoe UI", 9))
        layout.addWidget(credits_lbl)

        mm_status = "Installed" if HAS_MULTIMEDIA else "Not Installed"
        env_lbl = QLabel(
            f"Python {platform.python_version()}  •  PySide6 {PYSIDE6_VERSION}\n"
            f"PyOpenGL: {PYOPENGL_VERSION}  •  Qt Multimedia: {mm_status}  •  NumPy: {NUMPY_VERSION}\n"
            f"Skin image formats detected: {len(SKIN_IMAGE_EXTS)} extensions"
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
# SECTION 6B: cube_modes (Playback Studio, Giant Timer Stage & Session Panel)
# ==============================================================================

class ClickableTokenView(QTextEdit):
    """Read-only move sequence viewer where clicking any move token jumps playback to that step."""

    token_clicked = Signal(int)  # emits step index (1-based: after that move)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self._token_spans = []  # list of (start_pos, end_pos, token_idx)
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)

    def set_tokens(self, tokens, play_step, scheme_dict, stage_starts=None, empty_text=None):
        """Render tokens (done / current / to-do colours). stage_starts {step_index: name} adds [Stage] tags."""
        dark_in = is_color_dark(scheme_dict["input_bg"])
        done_color = QColor("#4ADE80" if dark_in else "#15803D")
        cur_bg = QColor(scheme_dict["accent"])
        cur_fg = QColor(contrast_fg(scheme_dict["accent"]))
        todo_fg = QColor(scheme_dict["input_fg"])
        tag_fg = QColor(scheme_dict["accent"])

        fmt_done = QTextCharFormat()
        fmt_done.setForeground(done_color)
        fmt_cur = QTextCharFormat()
        fmt_cur.setBackground(cur_bg)
        fmt_cur.setForeground(cur_fg)
        fmt_todo = QTextCharFormat()
        fmt_todo.setForeground(todo_fg)
        fmt_tag = QTextCharFormat()
        fmt_tag.setForeground(tag_fg)

        self.clear()
        self._token_spans = []
        cursor = self.textCursor()
        n = len(tokens)
        if n == 0:
            cursor.insertText(
                empty_text or "(no moves loaded — pick an algorithm, scramble, or load a playback file)",
                fmt_todo,
            )
            return

        starts_map = stage_starts or {}
        pos = 0
        for idx, (b, m) in enumerate(tokens):
            if idx in starts_map:
                tag = f"[{starts_map[idx]}] "
                if idx > 0:
                    cursor.insertText("  ", fmt_todo)
                    pos += 2
                cursor.insertText(tag, fmt_tag)
                pos += len(tag)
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
        self.chk_iso = QCheckBox("Isometric")
        self.chk_iso.setChecked(app.projection == "iso")
        self.chk_iso.setToolTip("Isometric projection (shared with Cube View... and every mode)")
        self.chk_iso.toggled.connect(app._on_toggle_iso)
        r2.addWidget(self.chk_labels)
        r2.addWidget(self.chk_letters)
        r2.addWidget(self.chk_ref)
        r2.addWidget(self.chk_iso)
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
        self.alg_btn.setMinimumWidth(150)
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

        self.chk_iso = QCheckBox("Isometric")
        self.chk_iso.setChecked(app.projection == "iso")
        self.chk_iso.setToolTip("Isometric projection (shared with Cube View... and every mode)")
        self.chk_iso.toggled.connect(app._on_toggle_iso)
        opt_row2.addWidget(self.chk_iso)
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


# ==============================================================================
# SECTION 6C: cube_method_mode (Method Solver Mode — Rubik's Cube Method Solver v1.2 layout)
# Left page  : 3x3x3 Scramble & Cube Controls + 3D cube + view toggles + 2D net + stage-aware playback.
# Right panel: Method & Solve / Algorithm Sets / Batch Benchmark & Export tabs.
# The page keeps its own 3x3x3 cube, camera orientation and playback state, and shares the app's
# themes, Cube Skins, Cube View projection/angles, labels/letters toggles, TPS, keybinds and settings.
# ==============================================================================

def make_font(family, point_size, bold=False):
    """QFont with a fractional point size (QFont(family, 9.5) is not accepted by every PySide6 build)."""
    fnt = QFont(family)
    fnt.setPointSizeF(float(point_size))
    if bold:
        fnt.setWeight(QFont.Weight.Bold)
    return fnt


class BenchmarkCancelled(Exception):
    """Raised from the benchmark progress callback when the user cancels a running benchmark."""


class StageConfigDialog(QDialog):
    """Add or configure any stage in the pipeline (stage type, solve mode, user alg set, depth, or custom moves/rotations)."""

    def __init__(self, parent, all_alg_sets, stage_cfg=None, default_stage_id="oll", is_dark=True):
        super().__init__(parent)
        self.setWindowTitle("Configure Pipeline Stage")
        self.all_alg_sets = all_alg_sets
        self.result_cfg = None
        is_edit = stage_cfg is not None
        cur = dict(stage_cfg) if is_edit else _make_stage(default_stage_id)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)

        grid.addWidget(QLabel("Stage Goal:"), 0, 0)
        self.stage_combo = QComboBox()
        self._stage_ids = list(STAGE_ORDER_FOR_UI)
        for sid in self._stage_ids:
            sd = STAGE_DEFS[sid]
            self.stage_combo.addItem(f"[{sd['category']}] {sd['name']}", sid)
        if cur["stage_id"] in self._stage_ids:
            self.stage_combo.setCurrentIndex(self._stage_ids.index(cur["stage_id"]))
        self.stage_combo.currentIndexChanged.connect(self._on_stage_changed)
        grid.addWidget(self.stage_combo, 0, 1)

        self.desc_lbl = QLabel("")
        self.desc_lbl.setWordWrap(True)
        grid.addWidget(self.desc_lbl, 1, 1)

        self.lbl_mode = QLabel("Solve Mode:")
        grid.addWidget(self.lbl_mode, 2, 0)
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("User Algs Only (Strict)", "algs_only")
        self.mode_combo.addItem("User Algs First -> Search Fallback", "algs_first")
        self.mode_combo.addItem("Search Only (Intuitive)", "search_only")
        grid.addWidget(self.mode_combo, 2, 1)

        self.lbl_alg = QLabel("Algorithm Set:")
        grid.addWidget(self.lbl_alg, 3, 0)
        self.alg_combo = QComboBox()
        self._populate_alg_sets()
        grid.addWidget(self.alg_combo, 3, 1)

        self.lbl_depth = QLabel("Max Alg Chain Depth:")
        grid.addWidget(self.lbl_depth, 4, 0)
        self.depth_spin = QSpinBox()
        self.depth_spin.setRange(1, 4)
        self.depth_spin.setValue(max(1, min(4, int(cur.get("max_depth", 2)))))
        self.depth_spin.setToolTip("1 = 1-Look only; 2 = 2-Look chaining; 3–4 = multi-look chaining (great for small custom sets)")
        grid.addWidget(self.depth_spin, 4, 1)

        self.lbl_cname = QLabel("Custom Step Name:")
        grid.addWidget(self.lbl_cname, 5, 0)
        self.ed_cname = QLineEdit(cur.get("custom_name", "Custom Moves / Rotation"))
        self.ed_cname.setPlaceholderText("e.g. Inspection Flip (x2), Rotate y, Setup Trigger...")
        grid.addWidget(self.ed_cname, 5, 1)

        self.lbl_cmoves = QLabel("Moves & Rotations:")
        grid.addWidget(self.lbl_cmoves, 6, 0)
        self.ed_cmoves = QLineEdit(cur.get("custom_moves", ""))
        self.ed_cmoves.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        self.ed_cmoves.setPlaceholderText("e.g. x2   or   y R U R' U'   or   z' M2 U M2")
        self.ed_cmoves.textChanged.connect(self._refresh_coverage)
        grid.addWidget(self.ed_cmoves, 6, 1)

        self.rot_btn_widget = QWidget()
        rb_lay = QHBoxLayout(self.rot_btn_widget)
        rb_lay.setContentsMargins(0, 0, 0, 0)
        rb_lay.setSpacing(4)
        rb_lay.addWidget(QLabel("Quick Rotate:"))
        for rtok in ("x", "x'", "x2", "y", "y'", "y2", "z", "z'", "z2"):
            rb = QPushButton(rtok)
            rb.setObjectName("compactBtn")
            rb.setFixedWidth(34)
            rb.clicked.connect(lambda _c=False, t=rtok: self._append_custom_token(t))
            rb_lay.addWidget(rb)
        rb_lay.addStretch()
        grid.addWidget(self.rot_btn_widget, 7, 1)

        self.cov_lbl = QLabel("")
        self.cov_lbl.setWordWrap(True)
        grid.addWidget(self.cov_lbl, 8, 1)

        grid.setColumnStretch(1, 1)
        lay.addLayout(grid)

        btns = QHBoxLayout()
        btns.addStretch()
        btn_ok = QPushButton("OK")
        btn_ok.setDefault(True)
        btn_ok.clicked.connect(self._on_ok)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_ok)
        btns.addWidget(btn_cancel)
        lay.addLayout(btns)

        idx_m = self.mode_combo.findData(cur.get("mode", "algs_first"))
        if idx_m >= 0:
            self.mode_combo.setCurrentIndex(idx_m)
        idx_a = self.alg_combo.findData(cur.get("alg_set_id", ""))
        if idx_a >= 0:
            self.alg_combo.setCurrentIndex(idx_a)

        self.alg_combo.currentIndexChanged.connect(self._refresh_coverage)
        self.mode_combo.currentIndexChanged.connect(self._refresh_coverage)
        self._on_stage_changed(keep_current=True)
        self.setMinimumWidth(560)
        center_window_on_parent(self, parent, 600, None, is_dark)

    def _append_custom_token(self, tok):
        cur = self.ed_cmoves.text().strip()
        self.ed_cmoves.setText(f"{cur} {tok}".strip())
        self.ed_cmoves.setFocus()

    def _populate_alg_sets(self):
        self.alg_combo.clear()
        self.alg_combo.addItem("(None — Search Only)", "")
        ordered = sorted(
            self.all_alg_sets.values(),
            key=lambda s: (0 if not s.get("locked") else 1, s.get("category", ""), s["name"]),
        )
        for s in ordered:
            tag = "[Custom] " if not s.get("locked") else ""
            self.alg_combo.addItem(f"{tag}{s['name']} ({len(s['algs'])})", s["id"])

    def _on_stage_changed(self, _idx=0, keep_current=False):
        sid = self.stage_combo.currentData()
        sd = STAGE_DEFS[sid]
        self.desc_lbl.setText(sd["desc"])
        is_cm = (sid == "custom_moves")
        for w in (self.lbl_mode, self.mode_combo, self.lbl_alg, self.alg_combo, self.lbl_depth, self.depth_spin):
            w.setVisible(not is_cm)
        for w in (self.lbl_cname, self.ed_cname, self.lbl_cmoves, self.ed_cmoves, self.rot_btn_widget):
            w.setVisible(is_cm)
        if not keep_current and not is_cm:
            idx_m = self.mode_combo.findData(sd["default_mode"])
            if idx_m >= 0:
                self.mode_combo.setCurrentIndex(idx_m)
            idx_a = self.alg_combo.findData(sd["default_alg_set"])
            if idx_a >= 0:
                self.alg_combo.setCurrentIndex(idx_a)
            self.depth_spin.setValue(max(1, min(4, sd["max_alg_depth"])))
        self._refresh_coverage()

    def _refresh_coverage(self):
        sid = self.stage_combo.currentData()
        if sid == "custom_moves":
            toks, bad = parse_moves(self.ed_cmoves.text())
            rots = sum(1 for b, _m in toks if b in ("x", "y", "z"))
            if not toks and not bad:
                self.cov_lbl.setText("Enter any WCA moves (R, U, r, M...) and/or cube rotations (x, y, z).")
            elif bad:
                self.cov_lbl.setText(f"Parsed {len(toks)} valid token(s); invalid token(s): {' '.join(bad)}")
            else:
                self.cov_lbl.setText(
                    f"Valid: {len(toks)} token(s) • {count_htm(toks)} HTM / {count_stm(toks)} STM "
                    f"({rots} cube rotation{'s' if rots != 1 else ''})."
                )
            return
        aid = self.alg_combo.currentData()
        if aid and aid in self.all_alg_sets:
            cov = compute_alg_set_coverage(sid, self.all_alg_sets[aid]["algs"])
            self.cov_lbl.setText(f"Coverage preview: {cov}")
        else:
            sd = STAGE_DEFS[sid]
            if sd["has_search"]:
                self.cov_lbl.setText("No algorithm set attached — will use fast intuitive search.")
            else:
                self.cov_lbl.setText("Select an algorithm set so this stage can match cases.")

    def _on_ok(self):
        sid = self.stage_combo.currentData()
        if sid == "custom_moves":
            raw_m = self.ed_cmoves.text().strip()
            toks, bad = parse_moves(raw_m)
            if not toks:
                QMessageBox.warning(self, "Custom Moves", "Enter at least one valid move or cube rotation (e.g. x2, y, R U R' U').")
                return
            if bad:
                QMessageBox.warning(self, "Invalid Moves", f"Unrecognized move token(s): {' '.join(bad)}")
                return
            cname = self.ed_cname.text().strip() or f"Custom: {format_moves(toks)}"
            self.result_cfg = _make_stage("custom_moves", custom_name=cname, custom_moves=format_moves(toks))
            self.accept()
            return

        self.result_cfg = {
            "stage_id": sid,
            "mode": self.mode_combo.currentData(),
            "alg_set_id": self.alg_combo.currentData() or "",
            "max_depth": int(self.depth_spin.value()),
        }
        self.accept()


class MethodStageWidget(QWidget):
    """Method Solver Mode left page (v1.2 layout): Scramble & Cube Controls, 3D cube, view toggles, 2D net, playback."""

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        llay = QVBoxLayout(self)
        llay.setContentsMargins(0, 0, 4, 0)
        llay.setSpacing(6)

        # Scramble & Cube Action Bar
        scr_box = QGroupBox("3x3x3 Scramble && Cube Controls")
        sbl = QVBoxLayout(scr_box)
        sbl.setSpacing(6)

        scr_row1 = QHBoxLayout()
        scr_row1.setSpacing(6)
        self.scramble_edit = QLineEdit()
        self.scramble_edit.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        self.scramble_edit.setPlaceholderText("Click 'Random Scramble' or type/paste moves (e.g. R U R' F2 D' L)...")
        scr_row1.addWidget(self.scramble_edit, 1)
        sbl.addLayout(scr_row1)

        scr_row2 = QHBoxLayout()
        scr_row2.setSpacing(6)
        self.btn_rand = QPushButton("Random Scramble")
        self.btn_apply = QPushButton("Apply Scramble")
        self.btn_reset_cube = QPushButton("Reset Cube")
        self.btn_reset_cube.setToolTip("Return the cube to solved and clear the loaded solution (keeps the current view)")
        self.btn_reset_view = QPushButton("Reset View")
        self.btn_reset_view.setToolTip("Turn the cube back to its home orientation (Green front, White top)")
        self.btn_solve_quick = QPushButton("Solve Cube ▶")
        self.btn_solve_quick.setObjectName("primaryBtn")
        scr_row2.addWidget(self.btn_rand)
        scr_row2.addWidget(self.btn_apply)
        scr_row2.addWidget(self.btn_reset_cube)
        scr_row2.addWidget(self.btn_reset_view)
        scr_row2.addStretch()
        scr_row2.addWidget(self.btn_solve_quick)
        sbl.addLayout(scr_row2)
        llay.addWidget(scr_box)

        # 3D Viewport (tool GPU renderer with Cube Skins + QPainter fallback)
        vp_frame = QFrame()
        vp_frame.setObjectName("viewportFrame")
        vpf = QVBoxLayout(vp_frame)
        vpf.setContentsMargins(1, 1, 1, 1)
        self.viewport = CubeGLViewport(vp_frame)
        vpf.addWidget(self.viewport)
        llay.addWidget(vp_frame, 3)

        view_row = QHBoxLayout()
        view_row.setSpacing(10)
        self.chk_labels = QCheckBox("FRONT / TOP Labels")
        self.chk_labels.setChecked(app.show_labels)
        self.chk_letters = QCheckBox("Center Letters")
        self.chk_letters.setChecked(app.show_letters)
        self.chk_net = QCheckBox("Show 2D Net")
        self.chk_iso = QCheckBox("Isometric")
        self.chk_iso.setChecked(app.projection == "iso")
        self.chk_iso.setToolTip("Isometric projection (shared with Cube View... and every mode)")
        view_row.addWidget(self.chk_labels)
        view_row.addWidget(self.chk_letters)
        view_row.addWidget(self.chk_net)
        view_row.addWidget(self.chk_iso)
        view_row.addStretch()
        drag_lbl = QLabel("Drag cube to rotate (snaps to 90°)")
        drag_lbl.setFont(QFont("Segoe UI", 8))
        drag_lbl.setObjectName("panelLabel")
        drag_lbl.setWordWrap(True)
        view_row.addWidget(drag_lbl)
        llay.addLayout(view_row)

        self.net_2d = CubeNet2DWidget()
        self.net_2d.setFixedHeight(172)
        llay.addWidget(self.net_2d)

        # Stage-Aware Playback Controls
        pb_box = QGroupBox("Solution Playback && Timeline")
        pbl = QVBoxLayout(pb_box)
        pbl.setSpacing(5)

        pb_hdr = QHBoxLayout()
        self.step_lbl = QLabel("Step 0 / 0")
        self.step_lbl.setFont(make_font("Consolas", 9.5, True))
        pb_hdr.addWidget(self.step_lbl, 1)
        self.chk_pause_step = QCheckBox("Pause after each step")
        self.chk_pause_step.setToolTip("Automatically pause playback at the end of every stage; press Play to continue to the next stage")
        pb_hdr.addWidget(self.chk_pause_step)
        self.stage_jump_combo = QComboBox()
        self.stage_jump_combo.setMinimumWidth(185)
        pb_hdr.addWidget(QLabel("Stage:"))
        pb_hdr.addWidget(self.stage_jump_combo)
        pbl.addLayout(pb_hdr)

        self.token_view = ClickableTokenView()
        self.token_view.setFixedHeight(66)
        self.token_view.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        pbl.addWidget(self.token_view)

        self.timeline_slider = QSlider(Qt.Orientation.Horizontal)
        self.timeline_slider.setRange(0, 0)
        pbl.addWidget(self.timeline_slider)

        tr_row = QHBoxLayout()
        tr_row.setSpacing(4)
        self.transport = {}
        for key, txt in (
            ("start", "|< Start"),
            ("step_back", "< Step"),
            ("play_back", "◀ Back"),
            ("pause", "⏸ Pause"),
            ("play_fwd", "Play ▶"),
            ("step_fwd", "Step >"),
        ):
            b = QPushButton(txt)
            b.setObjectName("compactBtn")
            tr_row.addWidget(b)
            self.transport[key] = b
        tr_row.addSpacing(8)
        tr_row.addWidget(QLabel("TPS:"))
        self.tps_slider = QSlider(Qt.Orientation.Horizontal)
        self.tps_slider.setRange(0, len(TPS_STEPS) - 1)
        self.tps_slider.setValue(nearest_tps_index(app.play_tps))
        self.tps_slider.setFixedWidth(120)
        tr_row.addWidget(self.tps_slider)
        self.tps_lbl = QLabel(format_tps_label(app.play_tps))
        self.tps_lbl.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        self.tps_lbl.setFixedWidth(64)
        tr_row.addWidget(self.tps_lbl)
        pbl.addLayout(tr_row)
        llay.addWidget(pb_box)


class MethodSolverPanel(QWidget):
    """Method Solver Mode right-hand workspace (3 tabs) plus all solver, playback and benchmark logic."""

    LEGACY_SETTINGS_FILES = [
        os.path.join(os.path.expanduser("~"), ".rubiks_cube_method_v12_settings.json"),
        os.path.join(os.path.expanduser("~"), ".rubiks_cube_method_v11_settings.json"),
        os.path.join(os.path.expanduser("~"), ".rubiks_cube_method_v10_settings.json"),
    ]

    def __init__(self, app, stage, parent=None):
        super().__init__(parent)
        self.app = app
        self.stage = stage

        ms = app.settings.get("method")
        if not isinstance(ms, dict):
            ms = default_settings_dict()["method"]
            app.settings["method"] = ms
        self._import_legacy_settings(ms)

        self.show_net = bool(ms.get("show_net", True))
        self.pause_each_step = bool(ms.get("pause_each_step", False))
        self.first_face = ms.get("first_face", DEFAULT_FIRST_FACE)
        if self.first_face not in FIRST_FACE_MAP:
            self.first_face = DEFAULT_FIRST_FACE
        self.allow_override = bool(ms.get("allow_incompatible_override", False))
        cat = ms.get("method_category_filter", "All")
        if cat == "All Methods":
            cat = "All"
        self.method_category_filter = cat if cat in METHOD_CATEGORIES else "All"

        # Built-in + custom algorithm sets and method profiles
        self.all_alg_sets = copy.deepcopy(BUILTIN_ALG_SETS)
        raw_sets = ms.get("custom_alg_sets", {})
        if isinstance(raw_sets, dict):
            for sid, sdata in raw_sets.items():
                if isinstance(sdata, dict) and "name" in sdata and "algs" in sdata:
                    sdata = dict(sdata)
                    sdata["id"] = sid
                    sdata["locked"] = False
                    sdata["algs"] = _normalize_alg_pairs(sdata.get("algs", []))
                    self.all_alg_sets[sid] = sdata
        raw_methods = ms.get("custom_methods", [])
        self.custom_methods = [
            m for m in (raw_methods if isinstance(raw_methods, list) else [])
            if isinstance(m, dict) and isinstance(m.get("stages"), list) and m.get("id")
        ]
        self.solver = MethodSolver(self.all_alg_sets)
        self.active_method = copy.deepcopy(self._find_method_by_id(ms.get("active_method_id", "cfop_full")))

        # Own 3x3x3 cube & camera orientation (projection/angles are shared with the app)
        self.nxn_cube = NxNCubeState(3)
        self.cube_orient_mat = flat_matrix_for("F", "U")
        self.rot_matrix = mat_mul(app.view_base_mat, self.cube_orient_mat)

        self.drag_start = (0.0, 0.0)
        self.last_mouse = (0.0, 0.0)
        self.drag_axis = None
        self.drag_side = "left"
        self.drag_angle = 0.0
        self.is_dragging = False
        self.cube_anim_state = None

        self.current_scramble_tokens = []
        self.last_solve_result = None
        self.play_tokens = []
        self.play_step = 0
        self.stage_starts_map = {}
        self.stage_end_steps = {}
        self._paused_stage_note = ""
        self.is_playing = False
        self.play_dir = 1
        self.anim_state = None
        self.last_benchmark_data = None
        self._syncing_ui = False
        self._bench_running = False
        self._bench_cancel = False
        self._close_after_bench = False

        self.anim_timer = QTimer(self)
        self.anim_timer.setSingleShot(True)
        self.anim_timer.timeout.connect(self._tick_animation)
        self.next_step_timer = QTimer(self)
        self.next_step_timer.setSingleShot(True)
        self.next_step_timer.timeout.connect(self._advance_autoplay)
        self.snap_timer = QTimer(self)
        self.snap_timer.setSingleShot(True)
        self.snap_timer.timeout.connect(self._tick_snap_release)

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 0, 0, 0)
        root.setSpacing(0)
        self.tabs = QTabWidget()
        self.tab_solve = QWidget()
        self.tab_algs = QWidget()
        self.tab_bench = QWidget()
        self.tabs.addTab(self.tab_solve, "Method && Solve")
        self.tabs.addTab(self.tab_algs, "Algorithm Sets")
        self.tabs.addTab(self.tab_bench, "Batch Benchmark && Export")
        root.addWidget(self.tabs, 1)

        self._build_solve_tab()
        self._build_algs_tab()
        self._build_bench_tab()
        self._connect_stage()

        self._refresh_method_combo()
        self._refresh_first_face_hint()
        self._refresh_pipeline_tree()
        self._refresh_alg_sets_list()
        self._refresh_bench_methods_list()
        self._update_token_display()

    # ------------------------------------------------------------------
    # Settings, Legacy Import & Helpers
    # ------------------------------------------------------------------

    def _import_legacy_settings(self, ms):
        """One-time import of custom methods, custom alg sets and preferences from Method Solver v1.0–v1.2."""
        if ms.get("legacy_imported"):
            return
        ms["legacy_imported"] = True
        for path in self.LEGACY_SETTINGS_FILES:
            if not os.path.exists(path):
                continue
            try:
                with open(path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
            except Exception:
                continue
            if not isinstance(raw, dict):
                continue
            if isinstance(raw.get("custom_methods"), list) and not ms.get("custom_methods"):
                ms["custom_methods"] = raw["custom_methods"]
            if isinstance(raw.get("custom_alg_sets"), dict) and not ms.get("custom_alg_sets"):
                ms["custom_alg_sets"] = raw["custom_alg_sets"]
            for key in ("first_face", "active_method_id", "method_category_filter",
                        "pause_each_step", "allow_incompatible_override", "show_net"):
                if key in raw:
                    ms[key] = raw[key]
            ms["legacy_source"] = path
            break
        self.app.save_settings()

    def _persist(self):
        ms = self.app.settings.setdefault("method", {})
        ms["show_net"] = self.show_net
        ms["pause_each_step"] = self.pause_each_step
        ms["first_face"] = self.first_face
        ms["allow_incompatible_override"] = self.allow_override
        ms["active_method_id"] = self.active_method.get("id", "cfop_full")
        ms["method_category_filter"] = self.method_category_filter
        ms["custom_methods"] = copy.deepcopy(self.custom_methods)
        ms["custom_alg_sets"] = {
            sid: {
                "id": sid,
                "name": s["name"],
                "category": s.get("category", "Custom"),
                "stage_hints": list(s.get("stage_hints", [])),
                "algs": [[a[0], a[1]] for a in s.get("algs", [])],
            }
            for sid, s in self.all_alg_sets.items()
            if not s.get("locked")
        }
        ms["legacy_imported"] = True
        self.app.save_settings()

    def _all_methods(self):
        return list(BUILTIN_METHODS) + list(self.custom_methods)

    def _find_method_by_id(self, mid):
        for m in self._all_methods():
            if m.get("id") == mid:
                return m
        return BUILTIN_METHODS[2]  # CFOP Full default

    def _scheme(self):
        return self.app.get_active_scheme()

    def _is_dark(self):
        return is_color_dark(self._scheme()["bg"])

    def _busy(self):
        if self._bench_running:
            QMessageBox.information(self, "Benchmark Running", "Please wait for (or cancel) the running benchmark first.")
            return True
        return False

    def is_active(self):
        return self.app.app_mode == "method"

    def _connect_stage(self):
        st = self.stage
        st.btn_rand.clicked.connect(self.on_random_scramble)
        st.btn_apply.clicked.connect(self.on_apply_scramble)
        st.btn_reset_cube.clicked.connect(self.reset_cube)
        st.btn_reset_view.clicked.connect(self.reset_view)
        st.btn_solve_quick.clicked.connect(self.on_solve_cube)
        st.scramble_edit.returnPressed.connect(self.on_apply_scramble)

        st.viewport.mouse_pressed.connect(self._on_left_press)
        st.viewport.mouse_dragged.connect(self._on_mouse_drag)
        st.viewport.mouse_released.connect(self._on_mouse_release)

        st.chk_labels.toggled.connect(self.app._on_toggle_labels)
        st.chk_letters.toggled.connect(self.app._on_toggle_letters)
        st.chk_iso.toggled.connect(self.app._on_toggle_iso)
        st.chk_net.setChecked(self.show_net)
        st.net_2d.setVisible(self.show_net)
        st.chk_net.toggled.connect(self._on_toggle_net)

        st.chk_pause_step.setChecked(self.pause_each_step)
        st.chk_pause_step.toggled.connect(self._on_toggle_pause_step)
        st.stage_jump_combo.currentIndexChanged.connect(self._on_stage_jump_selected)
        st.token_view.token_clicked.connect(self.seek_step)
        st.timeline_slider.valueChanged.connect(self._on_timeline_slide)

        st.transport["start"].clicked.connect(lambda: self.seek_step(0))
        st.transport["step_back"].clicked.connect(self.step_back)
        st.transport["play_back"].clicked.connect(self.play_back)
        st.transport["pause"].clicked.connect(lambda: self.pause_playback())
        st.transport["play_fwd"].clicked.connect(self.play_fwd)
        st.transport["step_fwd"].clicked.connect(self.step_fwd)
        st.tps_slider.valueChanged.connect(self._on_tps_changed)

    # ------------------------------------------------------------------
    # Tab 1: Method Builder & Solve Breakdown
    # ------------------------------------------------------------------

    def _build_solve_tab(self):
        lay = QVBoxLayout(self.tab_solve)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(8)

        m_box = QGroupBox("Method Profile (Pick a Category Preset or Mix Stages Freely)")
        ml = QVBoxLayout(m_box)
        ml.setSpacing(6)

        r1 = QHBoxLayout()
        r1.setSpacing(6)
        r1.addWidget(QLabel("Category:"))
        self.category_combo = QComboBox()
        self.category_combo.setMinimumWidth(130)
        for cat in METHOD_CATEGORIES:
            self.category_combo.addItem(cat, cat)
        c_idx = self.category_combo.findData(self.method_category_filter)
        if c_idx >= 0:
            self.category_combo.setCurrentIndex(c_idx)
        self.category_combo.currentIndexChanged.connect(self._on_category_changed)
        r1.addWidget(self.category_combo)

        r1.addWidget(QLabel("Method:"))
        self.method_combo = QComboBox()
        self.method_combo.setMinimumWidth(180)
        self.method_combo.currentIndexChanged.connect(self._on_method_selected)
        r1.addWidget(self.method_combo, 1)

        btn_save_m = QPushButton("Save as Custom...")
        btn_save_m.clicked.connect(self._on_save_custom_method)
        self.btn_del_m = QPushButton("Delete")
        self.btn_del_m.clicked.connect(self._on_delete_custom_method)
        r1.addWidget(btn_save_m)
        r1.addWidget(self.btn_del_m)
        ml.addLayout(r1)

        r_ff = QHBoxLayout()
        r_ff.setSpacing(6)
        self.first_face_lbl = QLabel("First Face Solved (Bottom / D):")
        r_ff.addWidget(self.first_face_lbl)
        self.first_face_combo = QComboBox()
        for fkey, flbl, frot in FIRST_FACE_OPTIONS:
            hint = f" [{frot}]" if frot else (" [no rot]" if frot == "" else "")
            self.first_face_combo.addItem(f"{flbl}{hint}", fkey)
        ff_idx = self.first_face_combo.findData(self.first_face)
        if ff_idx >= 0:
            self.first_face_combo.setCurrentIndex(ff_idx)
        self.first_face_combo.setToolTip(
            "Choose which face color is solved first (placed on Bottom/D for most methods, "
            "or on Top/U for Top-First methods like Don Taylor 1980), or choose Auto (Color Neutral) "
            "to test all 6 faces and pick the shortest solve."
        )
        self.first_face_combo.setMinimumWidth(160)
        self.first_face_combo.currentIndexChanged.connect(self._on_first_face_changed)
        r_ff.addWidget(self.first_face_combo, 1)
        ml.addLayout(r_ff)

        self.pipe_tree = QTreeWidget()
        self.pipe_tree.setColumnCount(5)
        self.pipe_tree.setHeaderLabels(["#", "Stage Goal", "Solve Mode", "Algorithm Set / Moves", "Depth"])
        self.pipe_tree.setRootIsDecorated(False)
        self.pipe_tree.setAlternatingRowColors(True)
        self.pipe_tree.setMinimumHeight(165)
        hdr = self.pipe_tree.header()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        hdr.resizeSection(0, 30)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        hdr.resizeSection(1, 200)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        hdr.resizeSection(2, 135)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        hdr.resizeSection(4, 48)
        self.pipe_tree.itemDoubleClicked.connect(lambda _i, _c: self._on_edit_stage())
        ml.addWidget(self.pipe_tree)

        pbtns = QHBoxLayout()
        pbtns.setSpacing(5)
        for txt, cb in [
            ("+ Add Stage", self._on_add_stage),
            ("+ Custom Moves/Rot", self._on_add_custom_moves_stage),
            ("Edit Stage...", self._on_edit_stage),
            ("▲ Up", lambda: self._move_stage(-1)),
            ("▼ Down", lambda: self._move_stage(+1)),
            ("Remove", self._on_remove_stage),
        ]:
            b = QPushButton(txt)
            b.setObjectName("compactBtn")
            b.clicked.connect(cb)
            pbtns.addWidget(b)
        pbtns.addStretch()
        ml.addLayout(pbtns)

        comp_row = QHBoxLayout()
        comp_row.setSpacing(8)
        self.compat_lbl = QLabel("Pipeline Compatible")
        self.compat_lbl.setWordWrap(True)
        comp_row.addWidget(self.compat_lbl, 1)
        self.chk_override = QCheckBox("Allow Incompatible Mixes (Override)")
        self.chk_override.setChecked(self.allow_override)
        self.chk_override.setToolTip("Allow running incompatible stage combinations anyway to explore experimental/partial results")
        self.chk_override.toggled.connect(self._on_toggle_override)
        comp_row.addWidget(self.chk_override)
        ml.addLayout(comp_row)
        lay.addWidget(m_box)

        res_box = QGroupBox("Solve Breakdown (Click a stage to jump; double-click to play)")
        rl = QVBoxLayout(res_box)
        rl.setSpacing(6)
        sum_row = QHBoxLayout()
        self.solve_summary_lbl = QLabel("Ready — generate or enter a scramble and click 'Solve Cube'.")
        self.solve_summary_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.solve_summary_lbl.setWordWrap(True)
        sum_row.addWidget(self.solve_summary_lbl, 1)
        btn_copy_sol = QPushButton("Copy Solution")
        btn_copy_sol.setObjectName("compactBtn")
        btn_copy_sol.clicked.connect(self._on_copy_solution)
        sum_row.addWidget(btn_copy_sol)
        rl.addLayout(sum_row)

        self.result_tree = QTreeWidget()
        self.result_tree.setColumnCount(6)
        self.result_tree.setHeaderLabels(["Stage", "Status", "Case / Algorithm Used", "HTM", "STM", "Moves"])
        self.result_tree.setRootIsDecorated(False)
        self.result_tree.setAlternatingRowColors(True)
        rh = self.result_tree.header()
        rh.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        rh.resizeSection(0, 155)
        rh.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        rh.resizeSection(1, 56)
        rh.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        rh.resizeSection(2, 180)
        rh.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        rh.resizeSection(3, 44)
        rh.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        rh.resizeSection(4, 44)
        rh.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.result_tree.itemClicked.connect(self._on_result_stage_clicked)
        self.result_tree.itemDoubleClicked.connect(self._on_result_stage_double_clicked)
        rl.addWidget(self.result_tree, 1)
        lay.addWidget(res_box, 1)

    # ------------------------------------------------------------------
    # Tab 2: Algorithm Sets Manager
    # ------------------------------------------------------------------

    def _build_algs_tab(self):
        lay = QHBoxLayout(self.tab_algs)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(8)

        lcol = QVBoxLayout()
        lcol.setSpacing(6)
        lcol.addWidget(QLabel("Algorithm Sets (Built-In + Custom):"))
        self.alg_set_list = QListWidget()
        self.alg_set_list.setMinimumWidth(235)
        self.alg_set_list.currentRowChanged.connect(self._on_alg_set_selected)
        lcol.addWidget(self.alg_set_list, 1)

        sbtns1 = QHBoxLayout()
        b_new = QPushButton("+ New Set")
        b_new.setObjectName("compactBtn")
        b_new.clicked.connect(self._on_new_alg_set)
        b_clone = QPushButton("Clone to Custom")
        b_clone.setObjectName("compactBtn")
        b_clone.clicked.connect(self._on_clone_alg_set)
        sbtns1.addWidget(b_new)
        sbtns1.addWidget(b_clone)
        lcol.addLayout(sbtns1)

        sbtns2 = QHBoxLayout()
        b_imp = QPushButton("Import...")
        b_imp.setObjectName("compactBtn")
        b_imp.clicked.connect(self._on_import_alg_set)
        b_exp = QPushButton("Export...")
        b_exp.setObjectName("compactBtn")
        b_exp.clicked.connect(self._on_export_alg_set)
        self.btn_del_set = QPushButton("Delete")
        self.btn_del_set.setObjectName("compactBtn")
        self.btn_del_set.clicked.connect(self._on_delete_alg_set)
        sbtns2.addWidget(b_imp)
        sbtns2.addWidget(b_exp)
        sbtns2.addWidget(self.btn_del_set)
        lcol.addLayout(sbtns2)
        lay.addLayout(lcol, 1)

        rcol = QVBoxLayout()
        rcol.setSpacing(6)
        hdr_row = QHBoxLayout()
        self.alg_set_title_lbl = QLabel("Select a set")
        self.alg_set_title_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        hdr_row.addWidget(self.alg_set_title_lbl, 1)
        rcol.addLayout(hdr_row)

        cov_row = QHBoxLayout()
        cov_row.addWidget(QLabel("Check coverage for stage:"))
        self.cov_stage_combo = QComboBox()
        for sid in [
            "oll", "pll", "cmll", "coll", "ocll", "epll", "oll_eo",
            "ll_cpos", "ll_epos", "ll_ctwist", "ll_eflip",
            "mehta_6co", "mehta_6cp", "mehta_l5ep",
            "f2l", "fl_corners", "u_fl_corners", "ml_edges", "roux_lse", "custom_macro",
        ]:
            if sid in STAGE_DEFS:
                self.cov_stage_combo.addItem(STAGE_DEFS[sid]["name"], sid)
        self.cov_stage_combo.setMinimumWidth(150)
        self.cov_stage_combo.currentIndexChanged.connect(self._refresh_alg_set_coverage)
        cov_row.addWidget(self.cov_stage_combo)
        rcol.addLayout(cov_row)

        self.alg_cov_lbl = QLabel("")
        self.alg_cov_lbl.setWordWrap(True)
        rcol.addWidget(self.alg_cov_lbl)

        self.alg_items_tree = QTreeWidget()
        self.alg_items_tree.setColumnCount(3)
        self.alg_items_tree.setHeaderLabels(["Name", "HTM", "Algorithm"])
        self.alg_items_tree.setRootIsDecorated(False)
        self.alg_items_tree.setAlternatingRowColors(True)
        ah = self.alg_items_tree.header()
        ah.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        ah.resizeSection(0, 185)
        ah.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        ah.resizeSection(1, 46)
        ah.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        rcol.addWidget(self.alg_items_tree, 1)

        ed_row = QHBoxLayout()
        ed_row.setSpacing(4)
        self.ed_alg_name = QLineEdit()
        self.ed_alg_name.setPlaceholderText("Alg Name (e.g. My Sune)")
        self.ed_alg_moves = QLineEdit()
        self.ed_alg_moves.setFont(QFont("Consolas", 10))
        self.ed_alg_moves.setPlaceholderText("Moves (e.g. R U R' U R U2 R')")
        self.btn_add_alg = QPushButton("+ Add")
        self.btn_add_alg.setObjectName("compactBtn")
        self.btn_add_alg.clicked.connect(self._on_add_alg_to_set)
        self.btn_upd_alg = QPushButton("Update")
        self.btn_upd_alg.setObjectName("compactBtn")
        self.btn_upd_alg.clicked.connect(self._on_update_alg_in_set)
        self.btn_rem_alg = QPushButton("Remove")
        self.btn_rem_alg.setObjectName("compactBtn")
        self.btn_rem_alg.clicked.connect(self._on_remove_alg_from_set)
        ed_row.addWidget(self.ed_alg_name, 1)
        ed_row.addWidget(self.ed_alg_moves, 2)
        ed_row.addWidget(self.btn_add_alg)
        ed_row.addWidget(self.btn_upd_alg)
        ed_row.addWidget(self.btn_rem_alg)
        rcol.addLayout(ed_row)

        self.alg_items_tree.itemClicked.connect(self._on_alg_item_clicked)
        lay.addLayout(rcol, 2)

    # ------------------------------------------------------------------
    # Tab 3: Batch Benchmark & Export
    # ------------------------------------------------------------------

    def _build_bench_tab(self):
        lay = QVBoxLayout(self.tab_bench)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(8)

        cfg_box = QGroupBox("Batch Testing && Benchmarking (Compare Methods on Identical Scrambles)")
        cl = QVBoxLayout(cfg_box)
        cl.setSpacing(6)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Scrambles:"))
        self.bench_count_spin = QSpinBox()
        self.bench_count_spin.setRange(1, 500)
        self.bench_count_spin.setValue(25)
        r1.addWidget(self.bench_count_spin)
        r1.addSpacing(12)
        self.bench_use_seed = QCheckBox("Fixed Seed:")
        self.bench_use_seed.setChecked(True)
        self.bench_seed_spin = QSpinBox()
        self.bench_seed_spin.setRange(0, 999999)
        self.bench_seed_spin.setValue(2026)
        r1.addWidget(self.bench_use_seed)
        r1.addWidget(self.bench_seed_spin)
        r1.addStretch()
        self.btn_run_bench = QPushButton("Run Benchmark")
        self.btn_run_bench.setObjectName("primaryBtn")
        self.btn_run_bench.clicked.connect(self._on_run_benchmark)
        r1.addWidget(self.btn_run_bench)
        cl.addLayout(r1)

        cl.addWidget(QLabel("Check the Method Profile(s) to benchmark (includes Active Pipeline):"))
        self.bench_methods_list = QListWidget()
        self.bench_methods_list.setMaximumHeight(115)
        cl.addWidget(self.bench_methods_list)

        self.bench_progress = QProgressBar()
        self.bench_progress.setValue(0)
        cl.addWidget(self.bench_progress)
        lay.addWidget(cfg_box)

        self.bench_sum_tree = QTreeWidget()
        self.bench_sum_tree.setColumnCount(7)
        self.bench_sum_tree.setHeaderLabels(["Method", "Solved", "Success %", "Avg HTM", "Min/Max", "Avg STM", "Avg ms"])
        self.bench_sum_tree.setRootIsDecorated(False)
        self.bench_sum_tree.setAlternatingRowColors(True)
        self.bench_sum_tree.setMaximumHeight(150)
        bh = self.bench_sum_tree.header()
        bh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for ci in range(1, 7):
            bh.setSectionResizeMode(ci, QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.bench_sum_tree)

        lay.addWidget(QLabel("Individual Runs (double-click any row to load scramble & solve on 3D cube):"))
        self.bench_runs_tree = QTreeWidget()
        self.bench_runs_tree.setColumnCount(6)
        self.bench_runs_tree.setHeaderLabels(["Method", "#", "Status", "HTM", "STM", "Scramble"])
        self.bench_runs_tree.setRootIsDecorated(False)
        self.bench_runs_tree.setAlternatingRowColors(True)
        brh = self.bench_runs_tree.header()
        brh.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        brh.resizeSection(0, 170)
        brh.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        brh.resizeSection(1, 40)
        brh.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        brh.resizeSection(2, 92)
        brh.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        brh.resizeSection(3, 46)
        brh.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        brh.resizeSection(4, 46)
        brh.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.bench_runs_tree.itemDoubleClicked.connect(self._on_bench_run_double_clicked)
        lay.addWidget(self.bench_runs_tree, 1)

        exp_row = QHBoxLayout()
        exp_row.addWidget(QLabel("Export Benchmark:"))
        for label, ext in [("JSON", "json"), ("CSV", "csv"), ("Plain Text", "txt"), ("Markdown", "md")]:
            b = QPushButton(f"Export {label}...")
            b.clicked.connect(lambda _c=False, e=ext: self.export_benchmark_prompt(e))
            exp_row.addWidget(b)
        exp_row.addStretch()
        lay.addLayout(exp_row)

    # ------------------------------------------------------------------
    # Mode Activation, View Sync & Rendering
    # ------------------------------------------------------------------

    def on_activated(self):
        self.on_view_base_changed()
        self.sync_from_app()
        self.render()

    def on_view_base_changed(self):
        if not self.is_dragging and self.cube_anim_state is None:
            self.rot_matrix = mat_mul(self.app.view_base_mat, self.cube_orient_mat)
        self.render()

    def sync_from_app(self):
        app = self.app
        st = self.stage
        for chk, val in (
            (st.chk_labels, app.show_labels),
            (st.chk_letters, app.show_letters),
            (st.chk_iso, app.projection == "iso"),
        ):
            if chk.isChecked() != val:
                chk.blockSignals(True)
                chk.setChecked(val)
                chk.blockSignals(False)
        st.tps_slider.blockSignals(True)
        st.tps_slider.setValue(nearest_tps_index(app.play_tps))
        st.tps_slider.blockSignals(False)
        st.tps_lbl.setText(format_tps_label(app.play_tps))
        self._update_token_display()

    def _detect_view_faces(self):
        vf_dir = self.app.view_front_dir
        vt_dir = self.app.view_top_dir
        bf = max(FACE_ORDER, key=lambda f: vec_dot(mat_vec(self.rot_matrix, FACE_DEFS[f]["normal"]), vf_dir))
        vf = FACE_DEFS[bf]["normal"]
        ortho = [f for f in FACE_ORDER if vec_dot(FACE_DEFS[f]["normal"], vf) == 0]
        bt = max(ortho, key=lambda f: vec_dot(mat_vec(self.rot_matrix, FACE_DEFS[f]["normal"]), vt_dir))
        return bf, bt

    def render(self):
        if not self.is_active():
            return
        app = self.app
        tf, tt = self._detect_view_faces()
        sc = self._scheme()
        self.stage.viewport.set_render_state(
            main_cube=self.nxn_cube,
            ref_cube=self.nxn_cube,
            rot_matrix=self.rot_matrix,
            view_base_mat=app.view_base_mat,
            orig_f="F",
            orig_t="U",
            trans_f=tf,
            trans_t=tt,
            projection=app.projection,
            show_labels=app.show_labels,
            show_letters=app.show_letters,
            anim_state=self.anim_state,
            skins=app.skins,
            bg_hex=sc["panel"],
            fg_hex=sc["fg"],
            pip_bg_hex=sc["bg"],
            border_hex=sc["border"],
            pref_backend=app.settings.get("render_backend", "auto"),
            show_ref_cube=False,
        )
        if self.show_net:
            self.stage.net_2d.set_state(self.nxn_cube, app.skins, app.show_letters, sc["bg"], sc["fg"], sc["border"])

    def capture_snapshot_image(self):
        return self.stage.viewport.capture_snapshot_image()

    def request_close_during_benchmark(self):
        """Return True (and schedule a close) if a benchmark is running so the window can't close mid-run."""
        if self._bench_running:
            self._bench_cancel = True
            self._close_after_bench = True
            return True
        return False

    def shutdown(self):
        self.anim_timer.stop()
        self.next_step_timer.stop()
        self.snap_timer.stop()
        self.is_playing = False
        try:
            self._persist()
        except Exception:
            pass
        self.stage.viewport.cleanup_gl()

    # ------------------------------------------------------------------
    # Cube Reset, Scramble & Solve
    # ------------------------------------------------------------------

    def _clear_solution_ui(self):
        self.last_solve_result = None
        self.play_tokens = []
        self.play_step = 0
        self.stage_starts_map = {}
        self.stage_end_steps = {}
        self._paused_stage_note = ""
        self.result_tree.clear()
        self.stage.stage_jump_combo.blockSignals(True)
        self.stage.stage_jump_combo.clear()
        self.stage.stage_jump_combo.blockSignals(False)

    def reset_cube(self):
        """Reset Cube (consistent with every mode): solved cube + cleared solution, current view kept."""
        if self._busy():
            return
        self.pause_playback(snap_anim=True)
        self.nxn_cube.reset()
        self.current_scramble_tokens = []
        self._clear_solution_ui()
        self.stage.scramble_edit.clear()
        self.solve_summary_lbl.setText("Cube reset to solved (view kept). Use Reset View to return to the home orientation.")
        self._update_token_display()
        self.render()

    def reset_view(self):
        """Reset View (consistent with every mode): home orientation; saved Cube View projection/angles are kept."""
        self._cancel_snap_anim()
        self.cube_orient_mat = flat_matrix_for("F", "U")
        self.rot_matrix = mat_mul(self.app.view_base_mat, self.cube_orient_mat)
        self.render()

    def on_random_scramble(self):
        if self._busy():
            return
        self.stage.scramble_edit.setText(generate_random_scramble_3x3(20))
        self.on_apply_scramble()

    def on_apply_scramble(self):
        if self._busy():
            return
        self.pause_playback(snap_anim=True)
        toks, invalid = parse_moves(self.stage.scramble_edit.text())
        self.current_scramble_tokens = toks
        self._clear_solution_ui()
        self.nxn_cube.reset()
        self.nxn_cube.apply_tokens(toks)
        msg = f"Applied {len(toks)}-move scramble."
        if invalid:
            msg += f" (Ignored: {' '.join(invalid)})"
        self.solve_summary_lbl.setText(msg + " Click 'Solve Cube' to run your method.")
        self._update_token_display()
        self.render()

    def _on_first_face_changed(self, idx):
        if idx < 0:
            return
        fk = self.first_face_combo.itemData(idx)
        if fk in FIRST_FACE_MAP:
            self.first_face = fk
            self._persist()

    def _on_toggle_pause_step(self, checked):
        self.pause_each_step = bool(checked)
        self._persist()

    def _on_toggle_net(self, checked):
        self.show_net = bool(checked)
        self.stage.net_2d.setVisible(self.show_net)
        self._persist()
        self.render()

    def on_solve_cube(self):
        if self._busy():
            return
        self.pause_playback(snap_anim=True)
        scr_str = self.stage.scramble_edit.text().strip()
        if not scr_str:
            scr_str = generate_random_scramble_3x3(20)
            self.stage.scramble_edit.setText(scr_str)

        warnings = check_pipeline_compatibility(self.active_method.get("stages", []))
        if warnings and not self.allow_override:
            warn_txt = "\n".join(f"• {w}" for w in warnings)
            ans = QMessageBox.question(
                self,
                "Pipeline Compatibility Warning",
                f"Your current stage mix has compatibility warnings:\n\n{warn_txt}\n\n"
                "Enable 'Allow Incompatible Mixes (Override)' and solve anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
            self.allow_override = True
            self.chk_override.setChecked(True)

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            res = self.solver.solve(
                scr_str, self.active_method,
                allow_override=self.allow_override,
                first_face=self.first_face,
            )
        except Exception as exc:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "Solver Error", f"The solver stopped unexpectedly:\n{exc}")
            return
        QApplication.restoreOverrideCursor()
        self.load_solve_result(res)

    def load_solve_result(self, res):
        self.pause_playback(snap_anim=True)
        self.last_solve_result = res
        self.current_scramble_tokens = list(res["scramble_tokens"])
        self.play_tokens = list(res["solution_tokens"])
        self.play_step = 0
        self._paused_stage_note = ""

        self.stage_starts_map = {}
        self.stage_end_steps = {}
        jump = self.stage.stage_jump_combo
        jump.blockSignals(True)
        jump.clear()
        jump.addItem("0. Start (Scrambled)", 0)

        self.result_tree.clear()
        mono = QFont("Consolas", 9)
        stages_list = res["stages"]
        non_empty_indices = [i for i, st in enumerate(stages_list) if st["end_step"] > st["start_step"]]

        for row_i, st in enumerate(stages_list):
            idx = row_i + 1
            short_name = st["stage_name"].split("(")[0].strip()
            if st["end_step"] > st["start_step"] and st["start_step"] not in self.stage_starts_map:
                self.stage_starts_map[st["start_step"]] = short_name
            if st["end_step"] > st["start_step"]:
                nxt_name = ""
                for ni in non_empty_indices:
                    if ni > row_i:
                        nxt_name = stages_list[ni]["stage_name"].split("(")[0].strip()
                        break
                self.stage_end_steps[st["end_step"]] = (row_i, short_name, nxt_name)
            jump.addItem(f"{idx}. {st['stage_name']} (Step {st['start_step']}–{st['end_step']})", st["start_step"])
            item = QTreeWidgetItem([
                st["stage_name"],
                "OK" if st["ok"] else "PARTIAL",
                st["label_str"],
                str(st["htm"]),
                str(st["stm"]),
                st["moves_str"] or "(skip)",
            ])
            item.setFont(5, mono)
            item.setTextAlignment(1, Qt.AlignmentFlag.AlignCenter)
            item.setTextAlignment(3, Qt.AlignmentFlag.AlignCenter)
            item.setTextAlignment(4, Qt.AlignmentFlag.AlignCenter)
            item.setData(0, Qt.ItemDataRole.UserRole, (st["start_step"], st["end_step"]))
            self.result_tree.addTopLevelItem(item)
        jump.addItem(f"End (Step {len(self.play_tokens)})", len(self.play_tokens))
        jump.blockSignals(False)

        ff_info = res.get("first_face_label", "")
        if res.get("first_face_requested") == "auto":
            ff_info = f"Auto -> {ff_info}"
        ff_suffix = f" • First: {ff_info}" if ff_info else ""
        if res["solved"]:
            status_txt = f"SOLVED in {res['total_htm']} HTM / {res['total_stm']} STM ({res['total_time_ms']} ms){ff_suffix}"
        else:
            status_txt = (
                f"PARTIAL ({res['solved_corners']}/8 corners, {res['solved_edges']}/12 edges solved) — "
                f"{res['total_htm']} HTM ({res['total_time_ms']} ms){ff_suffix}"
            )
        if res["override_used"]:
            status_txt += "  [Override Active]"
        self.solve_summary_lbl.setText(status_txt)

        self.nxn_cube.reset()
        self.nxn_cube.apply_tokens(self.current_scramble_tokens)
        self._update_token_display()
        self.render()

    def _on_copy_solution(self):
        if self.last_solve_result:
            QApplication.clipboard().setText(self.last_solve_result["solution_str"])

    def _on_result_stage_clicked(self, item, _col):
        span = item.data(0, Qt.ItemDataRole.UserRole)
        if span:
            self.seek_step(span[0])

    def _on_result_stage_double_clicked(self, item, _col):
        span = item.data(0, Qt.ItemDataRole.UserRole)
        if span:
            self.seek_step(span[0])
            if span[1] > span[0]:
                self.play_fwd()

    def _on_stage_jump_selected(self, idx):
        step = self.stage.stage_jump_combo.itemData(idx)
        if isinstance(step, int):
            self.seek_step(step)

    # ------------------------------------------------------------------
    # Method Pipeline UI
    # ------------------------------------------------------------------

    def _refresh_first_face_hint(self):
        if _method_uses_top_first(self.active_method):
            self.first_face_lbl.setText("First Face Solved (Top / U — Top-First):")
        else:
            self.first_face_lbl.setText("First Face Solved (Bottom / D):")

    def _on_category_changed(self, idx):
        if self._syncing_ui or idx < 0:
            return
        self.method_category_filter = self.category_combo.itemData(idx) or "All"
        self._refresh_method_combo()
        self._persist()

    def _refresh_method_combo(self):
        self._syncing_ui = True
        self.method_combo.clear()
        cat_filter = self.method_category_filter
        shown = []
        for m in self._all_methods():
            m_cat = m.get("category", "Custom / Hybrid")
            is_custom = not m.get("locked", False)
            if cat_filter == "All":
                match = True
            elif cat_filter == "Custom / Hybrid":
                match = is_custom or m_cat in ("Custom / Hybrid", "Custom")
            else:
                match = (m_cat == cat_filter)
            if match or m.get("id") == self.active_method.get("id"):
                shown.append(m)
        for m in shown:
            cat = m.get("category", "Custom")
            tag = "[Custom] " if not m.get("locked") else f"[{cat}] "
            self.method_combo.addItem(f"{tag}{m['name']}", m["id"])
        idx = self.method_combo.findData(self.active_method.get("id"))
        if idx >= 0:
            self.method_combo.setCurrentIndex(idx)
        elif self.method_combo.count() > 0:
            self.method_combo.setCurrentIndex(0)
        self.btn_del_m.setEnabled(not self.active_method.get("locked", True))
        self._syncing_ui = False

    def _on_method_selected(self, idx):
        if self._syncing_ui or idx < 0:
            return
        mid = self.method_combo.itemData(idx)
        self.active_method = copy.deepcopy(self._find_method_by_id(mid))
        self.btn_del_m.setEnabled(not self.active_method.get("locked", True))
        dff = self.active_method.get("default_first_face")
        if dff in FIRST_FACE_MAP and self.first_face != "auto":
            self.first_face = dff
            ff_idx = self.first_face_combo.findData(dff)
            if ff_idx >= 0:
                self.first_face_combo.blockSignals(True)
                self.first_face_combo.setCurrentIndex(ff_idx)
                self.first_face_combo.blockSignals(False)
        self._refresh_first_face_hint()
        self._refresh_pipeline_tree()
        self._refresh_bench_methods_list()
        self._persist()

    def _refresh_pipeline_tree(self):
        self.pipe_tree.clear()
        mode_names = {
            "algs_only": "User Algs Only",
            "algs_first": "Algs First -> Search",
            "search_only": "Search Only",
            "fixed_moves": "Custom Moves/Rot",
        }
        for i, st in enumerate(self.active_method.get("stages", []), start=1):
            sid = st.get("stage_id", "")
            sd = STAGE_DEFS.get(sid)
            if sid == "custom_moves":
                sname = st.get("custom_name") or (sd["name"] if sd else sid)
                aset = st.get("custom_moves") or "(Empty)"
                depth_s = "—"
            else:
                sname = sd["name"] if sd else sid
                aset = self.all_alg_sets.get(st.get("alg_set_id", ""), {}).get("name", "(None)")
                depth_s = str(st.get("max_depth", 2))
            item = QTreeWidgetItem([str(i), sname, mode_names.get(st.get("mode", ""), st.get("mode", "")), aset, depth_s])
            item.setTextAlignment(0, Qt.AlignmentFlag.AlignCenter)
            item.setTextAlignment(4, Qt.AlignmentFlag.AlignCenter)
            self.pipe_tree.addTopLevelItem(item)
        self._refresh_compat_banner()

    def _refresh_compat_banner(self):
        warns = check_pipeline_compatibility(self.active_method.get("stages", []))
        if not warns:
            self.compat_lbl.setText("✓ Pipeline Compatible")
            self.compat_lbl.setStyleSheet("color: #22C55E; font-weight: bold;")
        else:
            self.compat_lbl.setText("⚠ Compatibility Warning: " + " | ".join(warns))
            self.compat_lbl.setStyleSheet("color: #F59E0B; font-weight: bold;")

    def _on_toggle_override(self, checked):
        self.allow_override = bool(checked)
        self._persist()

    def _stage_dialog(self, stage_cfg=None, default_stage_id="oll"):
        return StageConfigDialog(self.app, self.all_alg_sets, stage_cfg, default_stage_id, is_dark=self._is_dark())

    def _on_add_stage(self):
        dlg = self._stage_dialog(None)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_cfg:
            self.active_method["stages"].append(dlg.result_cfg)
            self._refresh_pipeline_tree()
            self._sync_custom_method_if_editable()

    def _on_add_custom_moves_stage(self):
        dlg = self._stage_dialog(None, default_stage_id="custom_moves")
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_cfg:
            cur_idx = self.pipe_tree.indexOfTopLevelItem(self.pipe_tree.currentItem())
            if cur_idx >= 0:
                self.active_method["stages"].insert(cur_idx + 1, dlg.result_cfg)
            else:
                self.active_method["stages"].append(dlg.result_cfg)
            self._refresh_pipeline_tree()
            self._sync_custom_method_if_editable()

    def _on_edit_stage(self):
        idx = self.pipe_tree.indexOfTopLevelItem(self.pipe_tree.currentItem())
        if idx < 0:
            return
        dlg = self._stage_dialog(self.active_method["stages"][idx])
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_cfg:
            self.active_method["stages"][idx] = dlg.result_cfg
            self._refresh_pipeline_tree()
            self._sync_custom_method_if_editable()

    def _move_stage(self, delta):
        idx = self.pipe_tree.indexOfTopLevelItem(self.pipe_tree.currentItem())
        stages = self.active_method["stages"]
        nidx = idx + delta
        if idx < 0 or not (0 <= nidx < len(stages)):
            return
        stages[idx], stages[nidx] = stages[nidx], stages[idx]
        self._refresh_pipeline_tree()
        self.pipe_tree.setCurrentItem(self.pipe_tree.topLevelItem(nidx))
        self._sync_custom_method_if_editable()

    def _on_remove_stage(self):
        idx = self.pipe_tree.indexOfTopLevelItem(self.pipe_tree.currentItem())
        if idx < 0:
            return
        self.active_method["stages"].pop(idx)
        self._refresh_pipeline_tree()
        self._sync_custom_method_if_editable()

    def _sync_custom_method_if_editable(self):
        if not self.active_method.get("locked", True):
            for i, cm in enumerate(self.custom_methods):
                if cm["id"] == self.active_method["id"]:
                    self.custom_methods[i] = copy.deepcopy(self.active_method)
                    break
            self._persist()

    def _on_save_custom_method(self):
        name, ok = QInputDialog.getText(
            self, "Save Custom Method Profile", "Profile Name:",
            text=self.active_method.get("name", "My Hybrid Method") + " (Custom)",
        )
        if not ok or not name.strip():
            return
        new_m = copy.deepcopy(self.active_method)
        new_m["id"] = f"custom_{int(time.time() * 1000)}"
        new_m["name"] = name.strip()
        new_m["category"] = "Custom / Hybrid"
        new_m["locked"] = False
        self.custom_methods.append(new_m)
        self.active_method = copy.deepcopy(new_m)
        self._refresh_method_combo()
        self._refresh_bench_methods_list()
        self._persist()

    def _on_delete_custom_method(self):
        if self.active_method.get("locked", True):
            return
        ans = QMessageBox.question(
            self, "Delete Method", f"Delete custom method '{self.active_method['name']}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        self.custom_methods = [m for m in self.custom_methods if m["id"] != self.active_method["id"]]
        self.active_method = copy.deepcopy(BUILTIN_METHODS[2])
        self._refresh_method_combo()
        self._refresh_first_face_hint()
        self._refresh_pipeline_tree()
        self._refresh_bench_methods_list()
        self._persist()

    def export_method_json(self):
        default_fn = re.sub(r"[^a-zA-Z0-9_\-]+", "_", self.active_method.get("name", "custom_method")).strip("_").lower() or "custom_method"
        path, _ = QFileDialog.getSaveFileName(
            self.app, "Export Method Profile (Bundled JSON v1)", f"{default_fn}.json", "JSON (*.json)"
        )
        if not path:
            return
        try:
            bundle = build_method_export_bundle(self.active_method, self.all_alg_sets)
            _atomic_write(path, lambda f: json.dump(bundle, f, indent=2))
            n_sets = len(bundle.get("alg_sets", {}))
            QMessageBox.information(
                self.app, "Method Exported",
                f"Exported '{self.active_method.get('name')}' with {len(bundle['stages'])} stage(s) "
                f"and {n_sets} bundled algorithm set(s) to:\n{path}"
            )
        except Exception as exc:
            QMessageBox.critical(self.app, "Export Error", str(exc))

    def import_method_json(self):
        path, _ = QFileDialog.getOpenFileName(self.app, "Import Method Profile (JSON)", "", "JSON (*.json)")
        if path:
            self.import_method_json_from_path(path)

    def import_method_json_from_path(self, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            fallback = os.path.splitext(os.path.basename(path))[0]
            method_dict, new_sets, notes = unpack_method_import_bundle(raw, self.all_alg_sets, fallback_name=fallback)
            method_dict["locked"] = False
            for sid, sdata in new_sets.items():
                self.all_alg_sets[sid] = sdata
            self.custom_methods.append(method_dict)
            self.active_method = copy.deepcopy(method_dict)
            if method_dict.get("default_first_face") in FIRST_FACE_MAP:
                self.first_face = method_dict["default_first_face"]
                ff_idx = self.first_face_combo.findData(self.first_face)
                if ff_idx >= 0:
                    self.first_face_combo.blockSignals(True)
                    self.first_face_combo.setCurrentIndex(ff_idx)
                    self.first_face_combo.blockSignals(False)
            self._refresh_method_combo()
            self._refresh_first_face_hint()
            self._refresh_pipeline_tree()
            self._refresh_alg_sets_list()
            self._refresh_bench_methods_list()
            self._persist()
            msg = (
                f"Imported method '{method_dict['name']}' ({len(method_dict['stages'])} stages"
                f", {len(new_sets)} bundled custom alg set(s) unpacked)."
            )
            if notes:
                msg += "\n\nNotes:\n• " + "\n• ".join(notes)
            QMessageBox.information(self.app, "Method Imported", msg)
        except Exception as exc:
            QMessageBox.critical(self.app, "Import Error", str(exc))

    # ------------------------------------------------------------------
    # Tab 2: Algorithm Sets Manager
    # ------------------------------------------------------------------

    def _refresh_alg_sets_list(self, select_id=None):
        self.alg_set_list.blockSignals(True)
        self.alg_set_list.clear()
        ordered = sorted(
            self.all_alg_sets.values(),
            key=lambda s: (0 if not s.get("locked") else 1, s.get("category", ""), s["name"]),
        )
        sel_row = 0
        for idx, s in enumerate(ordered):
            tag = "[Custom] " if not s.get("locked") else ""
            it = QListWidgetItem(f"{tag}{s['name']} ({len(s['algs'])})")
            it.setData(Qt.ItemDataRole.UserRole, s["id"])
            self.alg_set_list.addItem(it)
            if select_id and s["id"] == select_id:
                sel_row = idx
        self.alg_set_list.blockSignals(False)
        if self.alg_set_list.count() > 0:
            self.alg_set_list.setCurrentRow(sel_row)
            self._on_alg_set_selected(sel_row)

    def _current_alg_set(self):
        it = self.alg_set_list.currentItem()
        if not it:
            return None
        return self.all_alg_sets.get(it.data(Qt.ItemDataRole.UserRole))

    def _on_alg_set_selected(self, _row):
        s = self._current_alg_set()
        self.alg_items_tree.clear()
        if not s:
            return
        locked = bool(s.get("locked"))
        self.alg_set_title_lbl.setText(f"{s['name']}  {'(Built-In, Clone to Edit)' if locked else '(Custom — Editable)'}")
        self.btn_del_set.setEnabled(not locked)
        for w in (self.ed_alg_name, self.ed_alg_moves, self.btn_add_alg, self.btn_upd_alg, self.btn_rem_alg):
            w.setEnabled(not locked)
        mono = QFont("Consolas", 9)
        for name, alg in s["algs"]:
            toks, _ = parse_moves(alg)
            ti = QTreeWidgetItem([name, str(count_htm(toks)), alg])
            ti.setTextAlignment(1, Qt.AlignmentFlag.AlignCenter)
            ti.setFont(2, mono)
            self.alg_items_tree.addTopLevelItem(ti)
        if s.get("stage_hints"):
            idx_h = self.cov_stage_combo.findData(s["stage_hints"][0])
            if idx_h >= 0:
                self.cov_stage_combo.blockSignals(True)
                self.cov_stage_combo.setCurrentIndex(idx_h)
                self.cov_stage_combo.blockSignals(False)
        self._refresh_alg_set_coverage()

    def _refresh_alg_set_coverage(self):
        s = self._current_alg_set()
        if not s:
            self.alg_cov_lbl.setText("")
            return
        sid = self.cov_stage_combo.currentData()
        self.alg_cov_lbl.setText("Coverage: " + compute_alg_set_coverage(sid, s["algs"]))

    def _on_alg_item_clicked(self, item, _col):
        self.ed_alg_name.setText(item.text(0))
        self.ed_alg_moves.setText(item.text(2))

    def _on_new_alg_set(self):
        name, ok = QInputDialog.getText(self, "New Custom Algorithm Set", "Set Name:")
        if not ok or not name.strip():
            return
        sid = f"user_set_{int(time.time() * 1000)}"
        self.all_alg_sets[sid] = {
            "id": sid, "name": name.strip(), "category": "Custom",
            "stage_hints": ["oll"], "locked": False, "algs": [],
        }
        self._persist()
        self._refresh_alg_sets_list(select_id=sid)

    def _on_clone_alg_set(self):
        src = self._current_alg_set()
        if not src:
            return
        name, ok = QInputDialog.getText(self, "Clone Algorithm Set", "New Custom Set Name:", text=f"{src['name']} (Custom)")
        if not ok or not name.strip():
            return
        sid = f"user_set_{int(time.time() * 1000)}"
        self.all_alg_sets[sid] = {
            "id": sid, "name": name.strip(), "category": "Custom",
            "stage_hints": list(src.get("stage_hints", [])), "locked": False,
            "algs": list(src["algs"]),
        }
        self._persist()
        self._refresh_alg_sets_list(select_id=sid)

    def _on_delete_alg_set(self):
        s = self._current_alg_set()
        if not s or s.get("locked"):
            return
        ans = QMessageBox.question(
            self, "Delete Set", f"Delete custom set '{s['name']}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        del self.all_alg_sets[s["id"]]
        self._persist()
        self._refresh_alg_sets_list()
        self._refresh_pipeline_tree()

    def _on_add_alg_to_set(self):
        s = self._current_alg_set()
        if not s or s.get("locked"):
            return
        name = self.ed_alg_name.text().strip() or f"Alg {len(s['algs']) + 1}"
        toks, inv = parse_moves(self.ed_alg_moves.text().strip())
        if not toks:
            QMessageBox.warning(self, "Invalid Moves", "Enter at least one valid 3x3x3 move.")
            return
        if inv:
            QMessageBox.warning(self, "Ignored Tokens", f"Unrecognized tokens were ignored: {' '.join(inv)}")
        s["algs"].append((name, format_moves(toks)))
        self._persist()
        self._refresh_alg_sets_list(select_id=s["id"])

    def _on_update_alg_in_set(self):
        s = self._current_alg_set()
        idx = self.alg_items_tree.indexOfTopLevelItem(self.alg_items_tree.currentItem())
        if not s or s.get("locked") or idx < 0:
            return
        toks, _ = parse_moves(self.ed_alg_moves.text().strip())
        if not toks:
            return
        name = self.ed_alg_name.text().strip() or s["algs"][idx][0]
        s["algs"][idx] = (name, format_moves(toks))
        self._persist()
        self._refresh_alg_sets_list(select_id=s["id"])

    def _on_remove_alg_from_set(self):
        s = self._current_alg_set()
        idx = self.alg_items_tree.indexOfTopLevelItem(self.alg_items_tree.currentItem())
        if not s or s.get("locked") or idx < 0:
            return
        s["algs"].pop(idx)
        self._persist()
        self._refresh_alg_sets_list(select_id=s["id"])

    def _on_import_alg_set(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import Algorithm Set", "", "JSON / CSV / TXT (*.json *.csv *.txt)")
        if not path:
            return
        ext = os.path.splitext(path)[1].lower()
        algs = []
        try:
            if ext == ".json":
                with open(path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                if isinstance(raw, dict) and "algs" in raw:
                    algs = _normalize_alg_pairs(raw["algs"])
                elif isinstance(raw, dict) and ("custom" in raw or "user_basics" in raw):
                    algs = _normalize_alg_pairs(list(raw.get("custom", [])) + list(raw.get("user_basics", [])))
                elif isinstance(raw, list):
                    algs = _normalize_alg_pairs(raw)
            elif ext == ".csv":
                with open(path, "r", encoding="utf-8", newline="") as f:
                    for row in csv.DictReader(f):
                        n = row.get("Name") or row.get("name")
                        a = row.get("Algorithm") or row.get("alg") or row.get("Moves")
                        if n and a:
                            algs.append((n.strip(), a.replace("\\n", " ").strip()))
            else:
                with open(path, "r", encoding="utf-8") as f:
                    for idx, line in enumerate(f, start=1):
                        line = line.strip()
                        if not line or line.startswith("#"):
                            continue
                        if ":" in line:
                            n, a = line.split(":", 1)
                            algs.append((n.strip(), a.strip()))
                        else:
                            algs.append((f"Alg {idx}", line))
            if not algs:
                raise ValueError("No algorithms found in file.")
            sid = f"user_set_{int(time.time() * 1000)}"
            self.all_alg_sets[sid] = {
                "id": sid, "name": os.path.splitext(os.path.basename(path))[0],
                "category": "Custom", "stage_hints": [], "locked": False, "algs": algs,
            }
            self._persist()
            self._refresh_alg_sets_list(select_id=sid)
        except Exception as exc:
            QMessageBox.critical(self, "Import Error", str(exc))

    def _on_export_alg_set(self):
        s = self._current_alg_set()
        if not s:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Algorithm Set", f"{s['id']}.json", "JSON (*.json);;CSV (*.csv);;TXT (*.txt)")
        if not path:
            return
        ext = os.path.splitext(path)[1].lower()
        try:
            if ext == ".csv":
                def _w(f):
                    w = csv.writer(f)
                    w.writerow(["Name", "Algorithm"])
                    for n, a in s["algs"]:
                        w.writerow([n, a])
                _atomic_write(path, _w, newline="")
            elif ext == ".txt":
                payload = "\n".join(f"{n}: {a}" for n, a in s["algs"]) + "\n"
                _atomic_write(path, lambda f: f.write(payload))
            else:
                _atomic_write(path, lambda f: json.dump({"name": s["name"], "algs": [list(x) for x in s["algs"]]}, f, indent=2))
        except Exception as exc:
            QMessageBox.critical(self, "Export Error", str(exc))

    # ------------------------------------------------------------------
    # Tab 3: Batch Benchmark & Export
    # ------------------------------------------------------------------

    def _refresh_bench_methods_list(self):
        checked = set()
        for i in range(self.bench_methods_list.count()):
            it = self.bench_methods_list.item(i)
            if it.checkState() == Qt.CheckState.Checked:
                checked.add(it.data(Qt.ItemDataRole.UserRole))
        self.bench_methods_list.clear()
        active_item = QListWidgetItem(f"★ Active Pipeline ({self.active_method['name']})")
        active_item.setFlags(active_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        active_item.setCheckState(Qt.CheckState.Checked if (not checked or "__ACTIVE__" in checked) else Qt.CheckState.Unchecked)
        active_item.setData(Qt.ItemDataRole.UserRole, "__ACTIVE__")
        self.bench_methods_list.addItem(active_item)
        for m in self._all_methods():
            it = QListWidgetItem(f"[{m.get('category', 'Custom')}] {m['name']}")
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if m["id"] in checked else Qt.CheckState.Unchecked)
            it.setData(Qt.ItemDataRole.UserRole, m["id"])
            self.bench_methods_list.addItem(it)

    def _on_run_benchmark(self):
        if self._bench_running:
            self._bench_cancel = True
            self.btn_run_bench.setText("Cancelling...")
            return
        selected = []
        for i in range(self.bench_methods_list.count()):
            it = self.bench_methods_list.item(i)
            if it.checkState() == Qt.CheckState.Checked:
                mid = it.data(Qt.ItemDataRole.UserRole)
                if mid == "__ACTIVE__":
                    selected.append(copy.deepcopy(self.active_method))
                else:
                    selected.append(copy.deepcopy(self._find_method_by_id(mid)))
        if not selected:
            QMessageBox.information(self, "Benchmark", "Check at least one method profile to run.")
            return

        n = int(self.bench_count_spin.value())
        seed = int(self.bench_seed_spin.value()) if self.bench_use_seed.isChecked() else None
        self.pause_playback(snap_anim=True)
        self.bench_progress.setValue(0)
        self._bench_running = True
        self._bench_cancel = False
        self.btn_run_bench.setText("Cancel Benchmark")
        QApplication.processEvents()

        def _prog(done, total):
            self.bench_progress.setValue(int(round(100.0 * done / max(1, total))))
            if done % 3 == 0 or done == total:
                QApplication.processEvents()
            if self._bench_cancel:
                raise BenchmarkCancelled()

        data = None
        try:
            data = run_batch_benchmark(
                self.solver, selected, num_scrambles=n, seed=seed,
                allow_override=self.allow_override, first_face=self.first_face,
                progress_cb=_prog,
            )
        except BenchmarkCancelled:
            data = None
        except Exception as exc:
            data = None
            QMessageBox.critical(self, "Benchmark Error", f"The benchmark stopped unexpectedly:\n{exc}")
        finally:
            self._bench_running = False
            self.btn_run_bench.setText("Run Benchmark")
            if self._close_after_bench:
                QTimer.singleShot(0, self.app.close)

        if data is None:
            if self._bench_cancel and not self._close_after_bench:
                self.bench_progress.setValue(0)
                QMessageBox.information(self, "Benchmark", "Benchmark cancelled.")
            return

        self.last_benchmark_data = data
        self.bench_sum_tree.clear()
        self.bench_runs_tree.clear()
        mono = QFont("Consolas", 9)
        for m_entry in data["methods"]:
            s = m_entry["summary"]
            mm = f"{s['min_htm']} / {s['max_htm']}" if s["min_htm"] is not None else "—"
            sit = QTreeWidgetItem([
                s["method_name"], f"{s['solved_count']}/{s['num_scrambles']}",
                f"{s['success_rate_pct']}%", str(s["avg_htm"] if s["avg_htm"] is not None else "—"),
                mm, str(s["avg_stm"] if s["avg_stm"] is not None else "—"), f"{s['avg_time_ms']}",
            ])
            self.bench_sum_tree.addTopLevelItem(sit)
            for r in m_entry["runs"]:
                st_lbl = "SOLVED" if r["solved"] else f"{r['solved_corners']}/8c {r['solved_edges']}/12e"
                rit = QTreeWidgetItem([
                    s["method_name"], str(r["run"]), st_lbl,
                    str(r["total_htm"]), str(r["total_stm"]), r["scramble"],
                ])
                rit.setFont(5, mono)
                rit.setData(0, Qt.ItemDataRole.UserRole, (s["method_id"], r["scramble"]))
                self.bench_runs_tree.addTopLevelItem(rit)

    def _on_bench_run_double_clicked(self, item, _col):
        if self._busy():
            return
        payload = item.data(0, Qt.ItemDataRole.UserRole)
        if not payload:
            return
        mid, scr = payload
        self.stage.scramble_edit.setText(scr)
        mp = self.active_method if mid == self.active_method.get("id") else self._find_method_by_id(mid)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            res = self.solver.solve(scr, mp, allow_override=self.allow_override, first_face=self.first_face)
        finally:
            QApplication.restoreOverrideCursor()
        self.load_solve_result(res)
        self.tabs.setCurrentIndex(0)

    def export_benchmark_prompt(self, fmt="json"):
        if not self.last_benchmark_data:
            QMessageBox.information(self.app, "Export Benchmark", "Run a batch benchmark first (Method Solver Mode -> Batch Benchmark tab).")
            return
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path, _ = QFileDialog.getSaveFileName(
            self.app, f"Export Benchmark ({fmt.upper()})",
            os.path.join(self.app.settings.get("alg_dir", APP_DIR), f"rubiks_benchmark_{ts}.{fmt}"),
            "JSON (*.json);;CSV (*.csv);;Plain Text (*.txt);;Markdown (*.md);;All files (*.*)",
        )
        if not path:
            return
        ext = os.path.splitext(path)[1].lower().lstrip(".")
        try:
            export_benchmark_results(path, self.last_benchmark_data, fmt=ext if ext in ("json", "csv", "txt", "md") else fmt)
            QMessageBox.information(self.app, "Exported", f"Saved benchmark report to:\n{path}")
        except Exception as exc:
            QMessageBox.critical(self.app, "Export Error", str(exc))

    # ------------------------------------------------------------------
    # Stage-Aware Playback & Smooth Move Animation
    # ------------------------------------------------------------------

    def _on_tps_changed(self, idx):
        if 0 <= idx < len(TPS_STEPS):
            self.app.set_playback_tps(TPS_STEPS[idx])

    def _on_timeline_slide(self, val):
        if self._syncing_ui:
            return
        self.seek_step(val)

    def seek_step(self, step):
        self.pause_playback(snap_anim=True)
        self._paused_stage_note = ""
        n = len(self.play_tokens)
        step = max(0, min(n, int(step)))
        self.nxn_cube.reset()
        self.nxn_cube.apply_tokens(self.current_scramble_tokens)
        self.nxn_cube.apply_tokens(self.play_tokens[:step])
        self.play_step = step
        self._update_token_display()
        self.render()

    def _highlight_stage_row(self, row_idx):
        if 0 <= row_idx < self.result_tree.topLevelItemCount():
            self.result_tree.setCurrentItem(self.result_tree.topLevelItem(row_idx))

    def _update_token_display(self):
        n = len(self.play_tokens)
        lbl = f"Step {self.play_step} / {n}"
        if self._paused_stage_note:
            lbl += f"  •  {self._paused_stage_note}"
        st = self.stage
        st.step_lbl.setText(lbl)
        self._syncing_ui = True
        st.timeline_slider.setRange(0, n)
        st.timeline_slider.setValue(max(0, min(n, self.play_step)))
        self._syncing_ui = False
        st.token_view.set_tokens(
            self.play_tokens, self.play_step, self._scheme(), self.stage_starts_map,
            empty_text="(Generate a scramble and click 'Solve Cube' to populate the solution timeline)",
        )

    def toggle_play_pause(self):
        if self.is_playing:
            self.pause_playback()
        else:
            self.play_fwd()

    def pause_playback(self, snap_anim=False):
        self.is_playing = False
        self.next_step_timer.stop()
        if snap_anim and self.anim_state is not None:
            self.anim_timer.stop()
            self._finish_anim()

    def step_fwd(self):
        self.pause_playback(snap_anim=True)
        self._paused_stage_note = ""
        if self.play_step < len(self.play_tokens):
            self._enqueue_step(+1)

    def step_back(self):
        self.pause_playback(snap_anim=True)
        self._paused_stage_note = ""
        if self.play_step > 0:
            self._enqueue_step(-1)

    def play_fwd(self):
        if not self.play_tokens:
            return
        self._paused_stage_note = ""
        if self.play_step >= len(self.play_tokens):
            self.seek_step(0)
        self.is_playing = True
        self.play_dir = 1
        if self.anim_state is None:
            self._enqueue_step(+1)

    def play_back(self):
        if not self.play_tokens or self.play_step <= 0:
            return
        self._paused_stage_note = ""
        self.is_playing = True
        self.play_dir = -1
        if self.anim_state is None:
            self._enqueue_step(-1)

    def _anim_mode(self):
        return self.app.settings.get("anim_mode", "smooth")

    def _enqueue_step(self, direction):
        if direction == 1:
            if self.play_step >= len(self.play_tokens):
                return
            idx = self.play_step
            base, mod = self.play_tokens[idx]
            next_step = idx + 1
        else:
            if self.play_step <= 0:
                return
            idx = self.play_step - 1
            base, mod = self.play_tokens[idx]
            mod = invert_modifier(mod)
            next_step = idx

        axis, pred, cw_q, target_angle = self.nxn_cube.move_spec(base, mod, "F", "U")
        tps = max(0.25, float(self.app.play_tps))
        if self._anim_mode() == "instant":
            self.nxn_cube.apply_move(axis, pred, cw_q)
            self.play_step = next_step
            self._update_token_display()
            self.render()
            self._after_step_finished(delay_ms=max(25, int(round(1000.0 / tps))))
            return

        self.anim_state = {
            "axis": axis, "pred": pred, "cw_q": cw_q,
            "target_angle": target_angle, "current_angle": 0.0,
            "start_time": time.perf_counter(), "duration": 1.0 / tps,
            "next_step": next_step,
            "tick_ms": 16 if self._anim_mode() == "smooth" else 33,
        }
        self._tick_animation()

    def _tick_animation(self):
        st = self.anim_state
        if st is None:
            return
        t = min(1.0, (time.perf_counter() - st["start_time"]) / max(0.001, st["duration"]))
        eased = t * t * (3.0 - 2.0 * t)
        st["current_angle"] = st["target_angle"] * eased
        self.render()
        if t < 1.0:
            self.anim_timer.start(st["tick_ms"])
        else:
            self._finish_anim()
            self._after_step_finished(delay_ms=0)

    def _after_step_finished(self, delay_ms=0):
        """Decide whether playback continues (via a timer, never recursion) or pauses at a stage boundary."""
        if not self.is_playing:
            return
        if self.play_dir == 1:
            if self.pause_each_step and self.play_step in self.stage_end_steps and self.play_step < len(self.play_tokens):
                row_i, done_name, next_name = self.stage_end_steps[self.play_step]
                self.is_playing = False
                self._paused_stage_note = (
                    f"Paused after {done_name} (Next: {next_name})" if next_name else f"Paused after {done_name}"
                )
                self._highlight_stage_row(row_i)
                self._update_token_display()
            elif self.play_step < len(self.play_tokens):
                self.next_step_timer.start(delay_ms)
            else:
                self.is_playing = False
        elif self.play_dir == -1:
            if self.pause_each_step and self.play_step in self.stage_starts_map and self.play_step > 0:
                self.is_playing = False
                self._paused_stage_note = f"Paused at start of {self.stage_starts_map[self.play_step]}"
                self._update_token_display()
            elif self.play_step > 0:
                self.next_step_timer.start(delay_ms)
            else:
                self.is_playing = False
        else:
            self.is_playing = False

    def _advance_autoplay(self):
        if self.is_playing and self.anim_state is None:
            self._enqueue_step(self.play_dir)

    def _finish_anim(self):
        st = self.anim_state
        self.anim_state = None
        if st is None:
            return
        self.nxn_cube.apply_move(st["axis"], st["pred"], st["cw_q"])
        self.play_step = st["next_step"]
        self._update_token_display()
        self.render()

    # ------------------------------------------------------------------
    # 1-Axis Mouse Drag + Smooth Snap-on-Release (same feel as the other modes)
    # ------------------------------------------------------------------

    def _on_left_press(self, x, y, width):
        self._cancel_snap_anim()
        self.drag_start = (x, y)
        self.last_mouse = (x, y)
        self.drag_axis = None
        self.drag_angle = 0.0
        self.is_dragging = True
        main_cx = self.stage.viewport.main_cube_center_x(width)
        self.drag_side = "left" if x < main_cx else "right"

    def _on_mouse_drag(self, x, y):
        if not self.is_dragging:
            return
        if self.drag_axis is None:
            dx0, dy0 = x - self.drag_start[0], y - self.drag_start[1]
            if abs(dx0) < 5.0 and abs(dy0) < 5.0:
                return
            self.drag_axis = "Y" if abs(dx0) >= abs(dy0) else ("X" if self.drag_side == "left" else "Z")
            self.last_mouse = (x, y)
            return
        dx, dy = x - self.last_mouse[0], y - self.last_mouse[1]
        self.last_mouse = (x, y)
        sens = 0.0085 * float(self.app.settings.get("mouse_sens", 1.0))
        if self.drag_axis == "Y":
            self.drag_angle += dx * sens
        elif self.drag_axis == "X":
            self.drag_angle += dy * sens
        else:
            self.drag_angle += -dy * sens
        rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[self.drag_axis]
        self.rot_matrix = orthonormalize_matrix(
            mat_mul(self.app.view_base_mat, mat_mul(rot_fn(self.drag_angle), self.cube_orient_mat))
        )
        self.render()

    def _on_mouse_release(self):
        self.is_dragging = False
        if self.drag_axis is None:
            return
        axis, cur = self.drag_axis, self.drag_angle
        self.drag_axis = None
        self.drag_angle = 0.0
        target = round(cur / (math.pi / 2.0)) * (math.pi / 2.0)
        if self._anim_mode() == "instant" or abs(target - cur) < 1e-4:
            rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[axis]
            self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(target), self.cube_orient_mat))
            self.rot_matrix = mat_mul(self.app.view_base_mat, self.cube_orient_mat)
            self.render()
            return
        self.cube_anim_state = {
            "axis": axis, "start": cur, "target": target,
            "start_mat": [list(r) for r in self.cube_orient_mat],
            "t0": time.perf_counter(), "dur": 0.14,
            "tick_ms": 16 if self._anim_mode() == "smooth" else 33,
        }
        self._tick_snap_release()

    def _cancel_snap_anim(self):
        self.snap_timer.stop()
        if self.cube_anim_state:
            st = self.cube_anim_state
            self.cube_anim_state = None
            rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[st["axis"]]
            self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(st["target"]), st["start_mat"]))
            self.rot_matrix = mat_mul(self.app.view_base_mat, self.cube_orient_mat)
            self.render()

    def _tick_snap_release(self):
        st = self.cube_anim_state
        if not st:
            return
        t = min(1.0, (time.perf_counter() - st["t0"]) / st["dur"])
        eased = t * t * (3.0 - 2.0 * t)
        ang = st["start"] + (st["target"] - st["start"]) * eased
        rot_fn = {"X": rot_x, "Y": rot_y, "Z": rot_z}[st["axis"]]
        self.rot_matrix = orthonormalize_matrix(mat_mul(self.app.view_base_mat, mat_mul(rot_fn(ang), st["start_mat"])))
        self.render()
        if t < 1.0:
            self.snap_timer.start(st["tick_ms"])
        else:
            self.cube_anim_state = None
            self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(st["target"]), st["start_mat"]))
            self.rot_matrix = mat_mul(self.app.view_base_mat, self.cube_orient_mat)
            self.render()



# ==============================================================================
# SECTION 6D: cube_columns (Movable, Resizable Workspace Columns — v9.7)
# Every mode's columns live directly in one QSplitter. Columns that don't belong to the
# current mode are hidden (never re-parented, so the OpenGL cube views keep their GPU state).
# Drag a column's title strip (⠿) to reorder it; right-click for Move Left / Move Right / Reset.
# ==============================================================================

class ColumnHeader(QFrame):
    """Slim title strip with a drag grip; drag to move the column, right-click for move/reset options."""

    def __init__(self, frame, title):
        super().__init__(frame)
        self.frame = frame
        self.setObjectName("columnHeader")
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip("Drag to move this column  •  Right-click for Move Left / Move Right / Reset Column Layout")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 1, 6, 1)
        lay.setSpacing(6)
        grip = QLabel("⠿")
        grip.setObjectName("columnGrip")
        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("columnTitle")
        lay.addWidget(grip)
        lay.addWidget(self.title_lbl)
        lay.addStretch()
        self.setFixedHeight(22)
        self._press_pos = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._press_pos is None or not (event.buttons() & Qt.MouseButton.LeftButton):
            super().mouseMoveEvent(event)
            return
        if (event.position().toPoint() - self._press_pos).manhattanLength() < QApplication.startDragDistance():
            return
        self._press_pos = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.frame.start_drag()

    def mouseReleaseEvent(self, event):
        self._press_pos = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):
        self.frame.show_context_menu(event.globalPos())


class ColumnFrame(QFrame):
    """One movable workspace column: title strip + content widget. Accepts column drops (left/right half)."""

    MIME = "application/x-rubiks-column"

    def __init__(self, app, col_id, title, content):
        super().__init__()
        self.app = app
        self.col_id = col_id
        self.setObjectName("columnFrame")
        self.setProperty("dropSide", "")
        self.setAcceptDrops(True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.header = ColumnHeader(self, title)
        lay.addWidget(self.header)
        lay.addWidget(content, 1)
        self.content = content
        self._pos = (0, 1)

    def set_header_visible(self, visible):
        self.header.setVisible(bool(visible))

    def set_position_info(self, idx, count):
        self._pos = (idx, count)

    def start_drag(self):
        if self.app.settings.get("columns_locked", False):
            return
        drag = QDrag(self)
        mime = QMimeData()
        mime.setData(self.MIME, self.col_id.encode("utf-8"))
        drag.setMimeData(mime)
        pm = self.header.grab()
        drag.setPixmap(pm)
        drag.setHotSpot(QPoint(min(30, max(1, pm.width() // 2)), max(1, pm.height() // 2)))
        drag.exec(Qt.DropAction.MoveAction)

    def show_context_menu(self, global_pos):
        idx, count = self._pos
        menu = QMenu(self)
        act_left = menu.addAction("Move Column Left")
        act_left.setEnabled(idx > 0)
        act_right = menu.addAction("Move Column Right")
        act_right.setEnabled(idx < count - 1)
        menu.addSeparator()
        act_reset = menu.addAction("Reset Column Layout (This Mode)")
        act_lock = menu.addAction("Lock Column Layout")
        chosen = menu.exec(global_pos)
        if chosen is act_left:
            self.app.move_column_by(self.col_id, -1)
        elif chosen is act_right:
            self.app.move_column_by(self.col_id, +1)
        elif chosen is act_reset:
            self.app.reset_column_layout()
        elif chosen is act_lock:
            self.app._on_toggle_lock_columns(True)

    def _set_drop_side(self, side):
        if self.property("dropSide") == side:
            return
        self.setProperty("dropSide", side)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def _source_id(self, event):
        md = event.mimeData()
        if md is None or not md.hasFormat(self.MIME):
            return None
        return bytes(md.data(self.MIME)).decode("utf-8", "ignore")

    def dragEnterEvent(self, event):
        src = self._source_id(event)
        if src and src != self.col_id:
            event.acceptProposedAction()
            return
        event.ignore()  # not a column drag (e.g. skin / playback files) -> let the main window handle it

    def dragMoveEvent(self, event):
        src = self._source_id(event)
        if not src or src == self.col_id:
            event.ignore()
            return
        self._set_drop_side("left" if event.position().x() < self.width() / 2.0 else "right")
        event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        self._set_drop_side("")
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        src = self._source_id(event)
        side = "left" if event.position().x() < self.width() / 2.0 else "right"
        self._set_drop_side("")
        if src and src != self.col_id:
            event.acceptProposedAction()
            QTimer.singleShot(0, lambda s=src, t=self.col_id, sd=side: self.app.move_column(s, t, sd))
            return
        event.ignore()



# ==============================================================================
# SECTION 7: main (PySide6 Main Application Window & Event Coordinator)
# ==============================================================================

class RubiksCubeApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} (v{APP_VERSION})")
        self.resize(1440, 880)
        self.setMinimumSize(960, 640)  # raised automatically to the visible columns' minimum widths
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
            self.settings.get("anim_skin_res", DEFAULT_ANIM_SKIN_RES),
            self.settings.get("anim_skin_fps", DEFAULT_ANIM_SKIN_FPS),
        )
        self.skins.set_user_paused(self.settings.get("skins_paused", False))
        self.skins_dirty = False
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
        self._columns_ready = False
        self._migrate_controls_on_left()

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

        QTimer.singleShot(60, self._apply_saved_or_default_sizes)
        QTimer.singleShot(320, self._ensure_column_sizes)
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
        if hasattr(self, "method_panel") and self.method_panel.request_close_during_benchmark():
            # A Method Solver benchmark is running: cancel it first; the window closes once it has stopped.
            event.ignore()
            return
        if getattr(self, "skins_dirty", False):
            box = QMessageBox(self)
            box.setWindowTitle("Unsaved Cube Skin Changes")
            box.setIcon(QMessageBox.Icon.Question)
            box.setText("You have changed Cube Skin face settings in this session.")
            box.setInformativeText(
                "The app always opens with standard Rubik's Cube colors.\n"
                "Would you like to save your Cube Skin changes as a new skin folder before exiting?"
            )
            btn_save = box.addButton("Save as New Skin...", QMessageBox.ButtonRole.AcceptRole)
            btn_discard = box.addButton("Exit Without Saving", QMessageBox.ButtonRole.DestructiveRole)
            btn_cancel = box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(btn_save)
            box.exec()
            clicked = box.clickedButton()
            if clicked is btn_cancel or clicked is None:
                event.ignore()
                return
            if clicked is btn_save:
                saved = self.save_custom_skin_prompt(parent_win=self, allow_config_only=True)
                if not saved:
                    event.ignore()
                    return
            elif clicked is btn_discard:
                pass

        self._render_timer.stop()
        self.anim_timer.stop()
        self.instant_autoplay_timer.stop()
        self.snap_timer.stop()
        self._loop_timer.stop()
        if hasattr(self, "timer_studio"):
            self.timer_studio.cancel_active_timer()
        if hasattr(self, "method_panel"):
            self.method_panel.shutdown()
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
                self._load_skin_folder_with_guard(p, parent_win=self, title="Skin Folder Dropped")
            elif ext == ".json" and self.app_mode == "method" and self._json_is_method_profile(p):
                self.method_panel.import_method_json_from_path(p)
            elif ext in (".json", ".txt", ".csv", ".md"):
                self._load_playback_file_from_path(p)
            elif ext in SKIN_MEDIA_EXTS:
                if not self.confirm_skin_file_for_ui(p, parent_win=self):
                    continue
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
                    self.on_skins_updated(mark_dirty=True)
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
        self.settings["show_ref_cube"] = self.show_ref_cube
        self.settings["alg_font_size"] = self.alg_font_size
        self.settings["theme"] = self.theme_name
        self.settings["skins_paused"] = self.skins.user_paused
        self.settings["output_visible"] = dict(self.output_visible)
        self.settings["favorites"] = sorted(self.favorites)
        self.settings["orig_front"] = self.orig_front
        self.settings["orig_top"] = self.orig_top
        self.settings["loop_playback"] = self.loop_playback
        self._capture_column_sizes(save=False)
        ref = getattr(self, "active_alg_ref", None)
        if ref and ref[0] in ("custom", "user_basic", "locked"):
            self.settings["last_alg_ref"] = list(ref)
        save_settings_file(self.settings)

    def save_skin_settings(self):
        # Never persist custom face media file paths across restarts so the app
        # always opens cleanly with standard Rubik's Cube colors.
        self.settings["skins"] = {
            "global_gaps": "gapped",
            "crop_mode": "crop",
            "faces": {
                f: {
                    "path": "",
                    "mode": "Picture Cube",
                    "gaps": "inherit",
                }
                for f in SKIN_FACE_ORDER
            },
        }
        self.save_settings()

    def _restore_skin_settings(self):
        # v9.4: Always open with standard Rubik's Cube solid colors; users reload
        # saved custom skins via Cube Skin -> Load Skin Folder... each session.
        self.skins.reset_config_to_defaults()
        self.skins_dirty = False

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
        if not os.path.exists(THEMES_FILE):
            ans = QMessageBox.question(
                self,
                "Create Editable themes.json?",
                f"No external themes.json was found at:\n{THEMES_FILE}\n\n"
                "Would you like to export the 15 built-in themes to data/themes.json now "
                "so you can rename themes or customize their hex colors?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ans == QMessageBox.StandardButton.Yes:
                try:
                    os.makedirs(os.path.dirname(THEMES_FILE), exist_ok=True)
                    with open(THEMES_FILE, "w", encoding="utf-8") as f:
                        json.dump(_EMBEDDED_THEMES, f, indent=2)
                    QMessageBox.information(
                        self,
                        "themes.json Created",
                        f"Exported editable themes to:\n{THEMES_FILE}\n\n"
                        "Edit that file anytime and click UI Themes -> Reload Themes to apply live.",
                    )
                except Exception as exc:
                    QMessageBox.warning(self, "Export Error", f"Could not write themes.json:\n{exc}")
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
        elif os.path.exists(THEMES_FILE):
            QMessageBox.information(
                self,
                "Themes Reloaded",
                f"Reloaded {count} UI theme(s) from data/themes.json.",
            )
        else:
            QMessageBox.information(
                self,
                "Themes Reloaded",
                f"Reloaded {count} built-in UI theme(s).",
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
        if hasattr(self, "column_frames"):
            QTimer.singleShot(0, self._refresh_column_minimums)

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
        QTreeWidget, QListWidget {{
            background-color: {in_bg};
            alternate-background-color: {panel};
            color: {in_fg};
            border: 1px solid {border};
        }}
        QListWidget::item:selected {{
            background-color: {accent};
            color: {accent_fg};
        }}
        QSpinBox {{
            background-color: {in_bg};
            color: {in_fg};
            border: 1px solid {border};
            border-radius: 3px;
            padding: 2px 4px;
        }}
        QSpinBox:focus {{
            border: 1px solid {accent};
        }}
        QProgressBar {{
            background-color: {in_bg};
            color: {in_fg};
            border: 1px solid {border};
            border-radius: 3px;
            text-align: center;
        }}
        QProgressBar::chunk {{
            background-color: {accent};
        }}
        QPushButton#primaryBtn {{
            background-color: {accent};
            color: {accent_fg};
            border-color: {accent};
            font-weight: bold;
        }}
        QPushButton#primaryBtn:hover {{
            background-color: {panel};
            color: {fg};
        }}
        QFrame#columnFrame {{
            border-left: 3px solid transparent;
            border-right: 3px solid transparent;
            background: transparent;
        }}
        QFrame#columnFrame[dropSide="left"] {{
            border-left: 3px solid {accent};
        }}
        QFrame#columnFrame[dropSide="right"] {{
            border-right: 3px solid {accent};
        }}
        QFrame#columnHeader {{
            background-color: {panel};
            border: 1px solid {border};
            border-radius: 3px;
        }}
        QLabel#columnGrip {{
            color: {accent};
            font-size: 11pt;
            background: transparent;
        }}
        QLabel#columnTitle {{
            color: {fg};
            font-size: 8.5pt;
            font-weight: bold;
            background: transparent;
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
        if hasattr(self, "method_panel"):
            self.method_panel.sync_from_app()
        if hasattr(self, "column_frames"):
            QTimer.singleShot(0, self._refresh_column_minimums)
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
        file_menu.addAction("Import Method Profile (JSON)...", lambda: self.method_panel.import_method_json())
        file_menu.addAction("Export Active Method Profile (JSON)...", lambda: self.method_panel.export_method_json())
        file_menu.addAction("Export Last Benchmark...", lambda: self.method_panel.export_benchmark_prompt("json"))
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
        mode_menu.addSeparator()
        self.act_lock_columns = QAction("Lock Column Layout", self, checkable=True)
        self.act_lock_columns.setChecked(bool(self.settings.get("columns_locked", False)))
        self.act_lock_columns.toggled.connect(self._on_toggle_lock_columns)
        mode_menu.addAction(self.act_lock_columns)
        mode_menu.addAction("Reset Column Layout (This Mode)", self.reset_column_layout)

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

        # 3b. METHOD (Method Solver Mode actions; choosing one switches to Method Solver Mode)
        method_menu = mb.addMenu("Method")
        self.method_actions = {}
        for aid, label, fn_name in (
            ("method_scramble", "Generate Random Scramble", "on_random_scramble"),
            ("method_solve", "Solve Cube", "on_solve_cube"),
            ("method_play_pause", "Play / Pause Solution", "toggle_play_pause"),
            (None, None, None),
            ("method_reset", "Reset Cube (Solved, Keep View)", "reset_cube"),
            ("method_reset_view", "Reset View (Home Orientation)", "reset_view"),
            (None, None, None),
            ("method_help", "Method Solver Help", None),
        ):
            if aid is None:
                method_menu.addSeparator()
                continue
            if fn_name is None:
                act = method_menu.addAction(label, self._open_method_help)
            else:
                act = method_menu.addAction(label, lambda _chk=False, fn=fn_name: self._method_action(fn))
            self.method_actions[aid] = (act, label)

        # 4. UI THEMES (Reset to Default -> editable themes from data/themes.json -> Reload Themes)
        self.themes_menu = mb.addMenu("UI Themes")
        self._populate_themes_menu()

        # 5. CUBE SKIN (Select Cube Skin... first, then all skin actions)
        self.cube_skin_menu = mb.addMenu("Cube Skin")
        self.cube_skin_menu.aboutToShow.connect(self._update_cube_skin_menu_state)
        self.cube_skin_menu.addAction("Select Cube Skin...", self._open_skins)
        self.cube_skin_menu.addAction("Load Skin Folder...", lambda: self.load_skin_folder_prompt(self))
        self.act_save_skin = self.cube_skin_menu.addAction(
            "Save Custom Cube Skin...", lambda: self.save_custom_skin_prompt(self, allow_config_only=True)
        )
        self.act_pause_skins = self.cube_skin_menu.addAction("Pause Animated Skins", self.toggle_skins_paused)
        self.cube_skin_menu.addAction("Clear All Skins", self.clear_all_skins)

        # 6. HELP (All Help, direct topic shortcuts including Patch Notes, and About)
        help_menu = mb.addMenu("Help")
        help_menu.addAction("All Help", self._open_all_help)
        help_menu.addSeparator()
        for idx, (_hkey, hlabel) in enumerate(HELP_TABS_META):
            help_menu.addAction(hlabel, lambda _chk=False, i=idx: self._open_help_tab(i))
        help_menu.addSeparator()
        help_menu.addAction("About...", lambda: AboutDialog(self, self.get_active_scheme()).exec())

    def _update_cube_skin_menu_state(self):
        self.act_save_skin.setEnabled(
            self.skins.has_any_skin() or self.skins.has_non_default_config()
        )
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

        # --- CUBE COLUMN (3D OpenGL Cube Viewport + Playback Controls; Translation & Playback Modes) ---
        self.viewport_pane = QWidget()
        vp_lay = QVBoxLayout(self.viewport_pane)
        vp_lay.setContentsMargins(0, 0, 0, 0)
        vp_lay.setSpacing(6)

        # 3D OpenGL Cube Viewport + Drag Hint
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
        drag_hint.setWordWrap(True)
        cvp_lay.addWidget(drag_hint)

        # Timer Stage column (Giant Digits + Hideable 2D Net & Mini 3D Cube)
        self.timer_stage = TimerStageWidget(self)

        # Method Solver cube column (v1.2 layout: scramble, 3D cube, 2D net & stage playback)
        self.method_stage = MethodStageWidget(self)

        vp_lay.addWidget(self.cube_vp_container, 1)

        # Playback Box
        self.play_box = QGroupBox("Algorithm Playback && Step Controls")
        pb_lay = QVBoxLayout(self.play_box)
        pb_lay.setSpacing(6)

        # Row 1: Play Source + Step counter
        src_row = QHBoxLayout()
        src_row.setSpacing(6)
        src_row.addWidget(QLabel("Play Source:"))
        self.play_source_combo = QComboBox()
        self.play_source_combo.addItems([lbl for lbl, _ in PLAY_SOURCES])
        self.play_source_combo.setMinimumWidth(230)
        self.play_source_combo.currentTextChanged.connect(self._on_play_source_changed)
        src_row.addWidget(self.play_source_combo, 1)
        self.step_status_lbl = QLabel("Step 0 / 0")
        self.step_status_lbl.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        src_row.addWidget(self.step_status_lbl)
        pb_lay.addLayout(src_row)

        # Row 2: Load / Setup Case / Loop / Real Pace
        opt_row = QHBoxLayout()
        opt_row.setSpacing(6)
        btn_load_pb = QPushButton("Load Playback File...")
        btn_load_pb.clicked.connect(self._load_playback_file)
        opt_row.addWidget(btn_load_pb)

        btn_setup_case = QPushButton("⟲ Setup Case")
        btn_setup_case.setToolTip("Apply inverse of current algorithm so Play visibly solves the case")
        btn_setup_case.clicked.connect(self._apply_inverse_setup)
        opt_row.addWidget(btn_setup_case)

        self.chk_loop_playback = QCheckBox("Loop")
        self.chk_loop_playback.setToolTip("Automatically repeat playback after a brief pause")
        self.chk_loop_playback.setChecked(self.loop_playback)
        self.chk_loop_playback.toggled.connect(self._on_toggle_loop_playback)
        opt_row.addWidget(self.chk_loop_playback)

        self.chk_real_pace = QCheckBox("Real Pace")
        self.chk_real_pace.toggled.connect(self._on_toggle_real_pace)
        opt_row.addWidget(self.chk_real_pace)
        opt_row.addStretch()
        pb_lay.addLayout(opt_row)

        self.token_text = ClickableTokenView()
        self.token_text.setFixedHeight(56)
        self.token_text.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        self.token_text.token_clicked.connect(self._seek_playback_step)
        pb_lay.addWidget(self.token_text)

        # Row 3: Transport buttons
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
        ctrl_row.addStretch()
        pb_lay.addLayout(ctrl_row)

        # Row 4: Speed (TPS)
        speed_row = QHBoxLayout()
        speed_row.setSpacing(6)
        speed_row.addWidget(QLabel("Speed:"))
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(0, len(TPS_STEPS) - 1)
        self.speed_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.speed_slider.setTickInterval(2)
        self.speed_slider.setMinimumWidth(160)
        self.speed_slider.setValue(nearest_tps_index(self.play_tps))
        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        speed_row.addWidget(self.speed_slider, 1)

        self.speed_lbl = QLabel(format_tps_label(self.play_tps))
        self.speed_lbl.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        self.speed_lbl.setMinimumWidth(72)
        speed_row.addWidget(self.speed_lbl)
        pb_lay.addLayout(speed_row)

        vp_lay.addWidget(self.play_box)

        # --- TRANSLATION SETUP COLUMN: Scrollable Puzzle & View, Positions & Original Algorithm ---
        # (No fixed width: its minimum comes from its content; horizontal scrolling is only a small-screen fallback.)
        setup_scroll = QScrollArea()
        setup_scroll.setWidgetResizable(True)
        setup_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setup_scroll = setup_scroll
        setup_container = QWidget()
        self.setup_container = setup_container
        setup_lay = QVBoxLayout(setup_container)
        setup_lay.setContentsMargins(0, 0, 4, 0)
        setup_lay.setSpacing(8)
        setup_scroll.setWidget(setup_container)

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

        chk_row2 = QHBoxLayout()
        self.chk_iso = QCheckBox("Isometric")
        self.chk_iso.setChecked(self.projection == "iso")
        self.chk_iso.setToolTip("Isometric projection (shared with Cube View... and every mode)")
        self.chk_iso.toggled.connect(self._on_toggle_iso)
        self.chk_ref_cube = QCheckBox("Show Original Position Cube")
        self.chk_ref_cube.setChecked(self.show_ref_cube)
        self.chk_ref_cube.toggled.connect(self._on_toggle_ref_cube)
        chk_row2.addWidget(self.chk_iso)
        chk_row2.addWidget(self.chk_ref_cube)
        chk_row2.addStretch()
        puz_lay.addLayout(chk_row2)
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
        self.alg_menu_btn.setMinimumWidth(150)  # long algorithm names don't force the column wider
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

        # --- TRANSLATED ALGORITHMS COLUMN ---
        trans_shell = QFrame()
        trans_shell.setObjectName("transShell")
        ts_lay = QVBoxLayout(trans_shell)
        ts_lay.setContentsMargins(0, 0, 0, 0)
        ts_lay.setSpacing(0)

        # Pinned Header Bar with A- / A+ font sizing
        hdr_widget = QWidget()
        self.trans_hdr_widget = hdr_widget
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
        trans_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.trans_scroll = trans_scroll
        trans_inner = QWidget()
        self.trans_inner = trans_inner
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
        self.trans_shell = trans_shell

        # Mode panels
        self.playback_studio = PlaybackStudioPanel(self)
        self.timer_studio = TimerStudioPanel(self, stage=self.timer_stage)
        self.method_panel = MethodSolverPanel(self, self.method_stage)

        # Every column of every mode lives directly in main_splitter (hidden when not in the current mode)
        self._build_column_frames()
        self._refresh_output_visibility()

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
        lbl.setWordWrap(True)  # long card titles wrap instead of forcing the column wider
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
        if mode_key not in {k for k, _ in APP_MODES}:
            mode_key = DEFAULT_MODE
        self._pause_playback(snap_anim=True)
        if hasattr(self, "timer_studio"):
            self.timer_studio.cancel_active_timer()
        if hasattr(self, "method_panel") and mode_key != "method":
            self.method_panel.pause_playback(snap_anim=True)

        # Remember the outgoing mode's column widths before switching
        self._capture_column_sizes(save=False)
        self._columns_ready = False

        self.app_mode = mode_key
        if mode_key in self.mode_actions:
            self.mode_actions[mode_key].setChecked(True)

        self.play_box.setVisible(mode_key == "translation")
        self._apply_mode_columns(mode_key)
        self._update_mode_menu_state()

        if mode_key == "playback":
            self.playback_studio.sync_from_app()
        elif mode_key == "timer":
            self.timer_studio.sync_from_app()
            self.timer_studio.ensure_scramble_ready()
            QTimer.singleShot(45, self.timer_stage.time_lbl._refit_font)
        elif mode_key == "method":
            self.method_panel.on_activated()
        else:
            self._update_token_display()

        self._render_cubes()
        if save:
            self.save_settings()

    # --- Movable / resizable columns (v9.7) ---
    def _build_column_frames(self):
        contents = {
            "cube": self.viewport_pane,
            "setup": self.setup_scroll,
            "translated": self.trans_shell,
            "playback_panel": self.playback_studio,
            "timer_stage": self.timer_stage,
            "timer_panel": self.timer_studio,
            "method_stage": self.method_stage,
            "method_panel": self.method_panel,
        }
        self.column_frames = {}
        for cid, widget in contents.items():
            frame = ColumnFrame(self, cid, COLUMN_TITLES[cid], widget)
            frame.hide()
            self.main_splitter.addWidget(frame)
            self.column_frames[cid] = frame
        self._col_save_timer = QTimer(self)
        self._col_save_timer.setSingleShot(True)
        self._col_save_timer.setInterval(400)
        self._col_save_timer.timeout.connect(lambda: self._capture_column_sizes(save=True))
        self.main_splitter.splitterMoved.connect(lambda _pos, _idx: self._col_save_timer.start())

    def _column_layout_entry(self, mode=None):
        mode = mode or self.app_mode
        layouts = self.settings.get("column_layouts")
        if not isinstance(layouts, dict):
            layouts = {}
            self.settings["column_layouts"] = layouts
        entry = layouts.get(mode)
        if not isinstance(entry, dict):
            entry = {}
            layouts[mode] = entry
        return entry

    def _column_order(self, mode=None):
        mode = mode or self.app_mode
        default = list(MODE_COLUMN_DEFAULTS.get(mode, MODE_COLUMN_DEFAULTS[DEFAULT_MODE]))
        order = self._column_layout_entry(mode).get("order")
        if isinstance(order, list) and sorted(str(c) for c in order) == sorted(default):
            return [str(c) for c in order]
        return default

    def _migrate_controls_on_left(self):
        """One-time migration of the old 'Controls on Left' option into per-mode column orders."""
        if self.settings.get("columns_migrated"):
            return
        if self.settings.get("controls_on_left"):
            layouts = self.settings.setdefault("column_layouts", {})
            for mode, cols in MODE_COLUMN_DEFAULTS.items():
                left_first = [c for c in cols if COLUMN_STRETCH.get(c) != 3] + [c for c in cols if COLUMN_STRETCH.get(c) == 3]
                layouts.setdefault(mode, {})["order"] = left_first
        self.settings["controls_on_left"] = False
        self.settings["columns_migrated"] = True

    def _apply_mode_columns(self, mode):
        if not hasattr(self, "column_frames"):
            return
        order = self._column_order(mode)
        for cid, frame in self.column_frames.items():
            if cid not in order:
                frame.hide()
        for i, cid in enumerate(order):
            frame = self.column_frames[cid]
            self.main_splitter.insertWidget(i, frame)  # moves within the same splitter (no re-parenting)
            frame.show()
        for i in range(self.main_splitter.count()):
            w = self.main_splitter.widget(i)
            self.main_splitter.setStretchFactor(i, COLUMN_STRETCH.get(getattr(w, "col_id", ""), 2))
        self._update_column_headers()
        QTimer.singleShot(0, self._refresh_column_minimums)
        QTimer.singleShot(30, self._apply_saved_or_default_sizes)
        QTimer.singleShot(60, self._schedule_render)

    def _update_column_headers(self):
        locked = bool(self.settings.get("columns_locked", False))
        order = self._column_order()
        for cid, frame in self.column_frames.items():
            frame.set_header_visible(not locked)
            if cid in order:
                frame.set_position_info(order.index(cid), len(order))
        if hasattr(self, "act_lock_columns") and self.act_lock_columns.isChecked() != locked:
            self.act_lock_columns.blockSignals(True)
            self.act_lock_columns.setChecked(locked)
            self.act_lock_columns.blockSignals(False)

    def _refresh_column_minimums(self):
        """Set each column's minimum to the narrowest width that shows its text without clipping."""
        if not hasattr(self, "column_frames"):
            return
        sbw = self.setup_scroll.verticalScrollBar().sizeHint().width()
        setup_min = self.setup_container.minimumSizeHint().width() + sbw + 2 * self.setup_scroll.frameWidth() + 6
        trans_inner_min = self.trans_inner.minimumSizeHint().width() + sbw + 2 * self.trans_scroll.frameWidth() + 6
        self.trans_scroll.setMinimumWidth(max(trans_inner_min, self.trans_hdr_widget.minimumSizeHint().width()))
        self.setup_scroll.setMinimumWidth(setup_min)

        screen = self.screen() or QApplication.primaryScreen()
        avail_w = (screen.availableGeometry().width() - 24) if screen is not None else 10_000
        if self.app_mode == "translation":
            need = self.main_splitter.minimumSizeHint().width() + 16
            if need > avail_w:
                # Small-screen fallback: let the middle column scroll horizontally instead of clipping
                self.setup_scroll.setMinimumWidth(max(200, setup_min - (need - avail_w)))
        central = self.centralWidget()
        min_w = central.minimumSizeHint().width() if central is not None else 960
        self.setMinimumSize(max(800, min(min_w, avail_w)), 640)

    def _apply_saved_or_default_sizes(self):
        if not hasattr(self, "column_frames"):
            return
        sp = self.main_splitter
        total = sp.width()
        if total < 400:
            return
        order = self._column_order()
        saved = self._column_layout_entry().get("sizes")
        if isinstance(saved, list) and len(saved) == len(order) and all(isinstance(v, (int, float)) and v > 0 for v in saved):
            mapping = dict(zip(order, [int(v) for v in saved]))
        else:
            shares = DEFAULT_COLUMN_SHARES.get(self.app_mode, {})
            mapping = {cid: max(1, int(total * shares.get(cid, 1.0 / len(order)))) for cid in order}
        sizes = []
        for i in range(sp.count()):
            w = sp.widget(i)
            sizes.append(0 if w.isHidden() else mapping.get(getattr(w, "col_id", ""), 0))
        sp.setSizes(sizes)  # Qt clamps every column to its minimum width
        self._columns_ready = True
        if self.app_mode == "timer" and hasattr(self, "timer_stage"):
            QTimer.singleShot(0, self.timer_stage.time_lbl._refit_font)

    def _ensure_column_sizes(self):
        if not self._columns_ready:
            self._refresh_column_minimums()
            self._apply_saved_or_default_sizes()

    def _capture_column_sizes(self, save=False):
        if not getattr(self, "_columns_ready", False) or not hasattr(self, "column_frames"):
            return
        sp = self.main_splitter
        if sp.width() < 400:
            return
        all_sizes = sp.sizes()
        sizes = []
        for cid in self._column_order():
            idx = sp.indexOf(self.column_frames[cid])
            sizes.append(all_sizes[idx] if 0 <= idx < len(all_sizes) else 0)
        if sizes and all(s > 50 for s in sizes):
            self._column_layout_entry()["sizes"] = sizes
            if save:
                self.save_settings()

    def move_column(self, src_id, target_id, side):
        """Move column src_id to the left or right of target_id in the current mode (widths are kept)."""
        order = self._column_order()
        if src_id not in order or target_id not in order or src_id == target_id:
            return
        self._capture_column_sizes(save=False)
        entry = self._column_layout_entry()
        old_sizes = entry.get("sizes")
        size_map = dict(zip(order, old_sizes)) if isinstance(old_sizes, list) and len(old_sizes) == len(order) else {}
        order.remove(src_id)
        idx = order.index(target_id) + (1 if side == "right" else 0)
        order.insert(idx, src_id)
        entry["order"] = order
        if size_map:
            entry["sizes"] = [size_map[c] for c in order]
        self._columns_ready = False
        self._apply_mode_columns(self.app_mode)
        self.save_settings()

    def move_column_by(self, col_id, delta):
        order = self._column_order()
        if col_id not in order:
            return
        j = order.index(col_id) + delta
        if 0 <= j < len(order):
            self.move_column(col_id, order[j], "right" if delta > 0 else "left")

    def reset_column_layout(self):
        """Mode -> Reset Column Layout (This Mode): default column order and widths."""
        self.settings.setdefault("column_layouts", {})[self.app_mode] = {}
        self._columns_ready = False
        self._apply_mode_columns(self.app_mode)
        self.save_settings()

    def _reset_workspace_layout(self):
        """Cube View... -> Reset Column Widths: default widths for the current mode (order kept)."""
        self._column_layout_entry().pop("sizes", None)
        self._columns_ready = False
        self._apply_saved_or_default_sizes()
        self.save_settings()

    def _on_toggle_lock_columns(self, checked):
        self.settings["columns_locked"] = bool(checked)
        self._update_column_headers()
        QTimer.singleShot(0, self._refresh_column_minimums)
        self.save_settings()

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
        if hasattr(self, "method_panel"):
            self.method_panel.sync_from_app()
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
        if hasattr(self, "method_panel"):
            self.method_panel.sync_from_app()
        self._schedule_render()

    def _on_toggle_iso(self, checked):
        """Shared Isometric toggle (Translation, Playback, Timer and Method Solver Modes + Cube View...)."""
        proj = "iso" if checked else "persp"
        if proj == self.projection:
            self._sync_iso_checkboxes()
            return
        self.apply_cube_view(proj, self.view_elev_deg, self.view_yaw_deg, save=True)

    def _sync_iso_checkboxes(self):
        want = (self.projection == "iso")
        boxes = [getattr(self, "chk_iso", None)]
        for owner in ("playback_studio", "timer_studio"):
            if hasattr(self, owner):
                boxes.append(getattr(getattr(self, owner), "chk_iso", None))
        if hasattr(self, "method_stage"):
            boxes.append(self.method_stage.chk_iso)
        for chk in boxes:
            if chk is not None and chk.isChecked() != want:
                chk.blockSignals(True)
                chk.setChecked(want)
                chk.blockSignals(False)

    def _update_mode_menu_state(self):
        """Puzzle size / Setup Case / Reset Cube to Solved only apply to the NxN cube (not Method Solver Mode)."""
        nxn_mode = self.app_mode != "method"
        for act in getattr(self, "puzzle_actions", {}).values():
            act.setEnabled(nxn_mode)
        for name in ("act_setup_case", "act_reset_cube"):
            act = getattr(self, name, None)
            if act is not None:
                act.setEnabled(nxn_mode)
        for name in ("puzzle_combo",):
            w = getattr(self, name, None)
            if w is not None:
                w.setEnabled(nxn_mode)

    def _method_action(self, fn_name):
        """Run a Method menu action, switching to Method Solver Mode first if needed."""
        if self.app_mode != "method":
            self._set_mode("method")
        getattr(self.method_panel, fn_name)()

    def _open_method_help(self):
        keys = [k for k, _ in HELP_TABS_META]
        self._open_help_tab(keys.index("method_solver") if "method_solver" in keys else 0)

    @staticmethod
    def _json_is_method_profile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return False
        if not isinstance(data, dict):
            return False
        m_raw = data.get("method") if isinstance(data.get("method"), dict) else data
        return isinstance(m_raw.get("stages"), list)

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
        for aid, (act, base_label) in getattr(self, "method_actions", {}).items():
            act.setText(f"{base_label}{_hint(aid)}")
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
        mode_scope = {"timer": "timer", "method": "method"}.get(self.app_mode, "playback")
        active_scopes = {"global", mode_scope}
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
        if is_repeat and matched_aid not in (
            "step_back", "step_fwd", "tps_up", "tps_down",
            "method_step_back", "method_step_fwd", "method_tps_up", "method_tps_down",
        ):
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
        elif aid == "mode_method":
            self._set_mode("method")
        elif aid == "scramble":
            self._trigger_scramble_action()
        elif aid == "snapshot":
            self._save_cube_snapshot()
        elif aid == "fullscreen":
            self._toggle_fullscreen()
        elif aid == "undo":
            if self.app_mode != "method":  # Method Solver Mode has no cube undo history
                self._undo_cube_action()
        elif aid == "redo":
            if self.app_mode != "method":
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
        elif aid.startswith("method_") and self.app_mode == "method":
            mp = self.method_panel
            if aid == "method_scramble":
                mp.on_random_scramble()
            elif aid == "method_solve":
                mp.on_solve_cube()
            elif aid == "method_play_pause":
                mp.toggle_play_pause()
            elif aid == "method_step_back":
                mp.step_back()
            elif aid == "method_step_fwd":
                mp.step_fwd()
            elif aid == "method_reset":
                mp.reset_cube()
            elif aid == "method_reset_view":
                mp.reset_view()
            elif aid == "method_tps_up":
                self._step_tps(+1)
            elif aid == "method_tps_down":
                self._step_tps(-1)
            elif aid == "method_help":
                self._open_method_help()

    def _trigger_scramble_action(self):
        if self.app_mode == "timer":
            self.timer_studio.generate_new_scramble()
        elif self.app_mode == "method":
            self.method_panel.on_random_scramble()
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
        self._open_help_tab(self.last_help_tab)

    def _open_help_tab(self, tab_index=0):
        dlg = HelpDialog(self, tab_index, self)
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

    def confirm_skin_file_for_ui(self, path, parent_win=None):
        """Enforce the two-tier skin file-size guard (warn >25 MB, hard block >50 MB) for all skin files."""
        parent = parent_win or self
        status, _size_mb, msg = inspect_skin_file_size(path)
        if status == "missing":
            QMessageBox.critical(parent, "Skin File Not Found", msg or "File not found.")
            return False
        if status == "block":
            QMessageBox.warning(
                parent,
                "Skin File Too Large (Blocked)",
                f"{msg}\n\n"
                f"To protect system memory and prevent crashes, files over {SKIN_MAX_MB} MB cannot be loaded as cube skins.\n"
                f"Please compress or trim the file (under {SKIN_WARN_MB} MB is recommended).",
            )
            return False
        if status == "warn":
            ans = QMessageBox.warning(
                parent,
                "Large Skin File Warning",
                f"{msg}\n\n"
                "Loading large skin files (especially across multiple cube faces) can cause heavy RAM/CPU usage or stuttering.\n"
                "Do you want to load this file anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            return ans == QMessageBox.StandardButton.Yes
        return True

    def _load_skin_folder_with_guard(self, folder, parent_win=None, title="Skin Folder Loaded"):
        parent = parent_win or self
        matched = self.skins.scan_folder_files(folder)
        warn_items = []
        for fkey in SKIN_FACE_ORDER:
            if fkey not in matched:
                continue
            fpath = matched[fkey]
            status, size_mb, _msg = inspect_skin_file_size(fpath)
            if status == "warn":
                warn_items.append((fkey, FACE_DEFS[fkey]["label"], os.path.basename(fpath), size_mb))

        skip_faces = set()
        if warn_items:
            listing = "\n".join(
                f"  • {label}: {fname} ({mb:.1f} MB)" for _k, label, fname, mb in warn_items
            )
            ans = QMessageBox.warning(
                parent,
                "Large Skin Files in Folder",
                f"The following skin file(s) exceed the recommended {SKIN_WARN_MB} MB threshold:\n\n"
                f"{listing}\n\n"
                "Yes = Load these large files anyway\n"
                "No = Skip these files and leave those faces solid",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                skip_faces = {fkey for fkey, _label, _fname, _mb in warn_items}

        res = self.skins.load_from_folder_detailed(folder, skip_faces=skip_faces)
        self.on_skins_updated(mark_dirty=False)

        loaded = res["loaded"]
        blocked = res["blocked"]
        skipped = res["skipped"]
        missing = res["missing"]

        lines = [f"Loaded ({len(loaded)}): {', '.join(loaded) if loaded else 'None'}"]
        if blocked:
            b_str = ", ".join(f"{lbl} ({fname}, {mb:.1f} MB)" for lbl, fname, mb in blocked)
            lines.append(f"Blocked — over {SKIN_MAX_MB} MB limit ({len(blocked)}): {b_str}")
        if skipped:
            lines.append(f"Skipped — over {SKIN_WARN_MB} MB ({len(skipped)}): {', '.join(skipped)}")
        if missing:
            lines.append(f"Missing / Solid ({len(missing)}): {', '.join(missing)}")
        QMessageBox.information(parent, title, "\n".join(lines))
        return res

    def load_skin_folder_prompt(self, parent_win):
        exts_text = ", ".join(SKIN_MEDIA_EXTS)
        QMessageBox.information(
            parent_win,
            "Skin Folder Naming Guide",
            "Select a folder containing media files named:\n"
            "White, Yellow, Green, Blue, Orange, Red\n\n"
            f"Supported file types (images, animated GIFs & videos can be mixed freely):\n{exts_text}\n\n"
            f"File-size guard (all formats): warns above {SKIN_WARN_MB} MB and blocks files above {SKIN_MAX_MB} MB.\n"
            "Any missing, skipped, or blocked faces will keep their solid color.",
        )
        folder = QFileDialog.getExistingDirectory(parent_win, "Select Skin Folder")
        if not folder:
            return
        self._load_skin_folder_with_guard(folder, parent_win=parent_win, title="Skin Folder Loaded")

    def save_custom_skin_prompt(self, parent_win, allow_config_only=False):
        if not self.skins.has_any_skin() and not (allow_config_only and self.skins.has_non_default_config()):
            QMessageBox.information(parent_win, "No Skin Loaded", "Apply an image, GIF, or video to at least one cube face first.")
            return False

        folder = QFileDialog.getExistingDirectory(parent_win, "Select Folder to Save Custom Cube Skin")
        if not folder:
            return False

        ok, saved_faces, err = self.skins.save_to_folder(folder)
        if ok:
            self.skins_dirty = False
            faces_summary = f"{len(saved_faces)} face skin file(s) ({', '.join(saved_faces)}) and " if saved_faces else ""
            QMessageBox.information(
                parent_win,
                "Custom Skin Saved",
                f"Saved {faces_summary}skin_config.json to:\n{folder}\n\n"
                "Use 'Load Skin Folder...' anytime to reload this skin.",
            )
            return True
        QMessageBox.critical(parent_win, "Save Skin Error", f"Could not save custom skin:\n{err}")
        return False

    def clear_all_skins(self):
        self.skins.clear_all()
        self.skins.reset_config_to_defaults()
        self.on_skins_updated(mark_dirty=False)

    def on_skins_updated(self, mark_dirty=True):
        if mark_dirty:
            self.skins_dirty = self.skins.has_any_skin() or self.skins.has_non_default_config()
        else:
            self.skins_dirty = False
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
        fmts = snapshot_save_formats()
        filters = [f"{label} ({' '.join('*.' + sfx for sfx in sfxs)})" for label, sfxs, _qt in fmts]
        default_name = os.path.join(
            self.settings.get("alg_dir", APP_DIR),
            f"rubiks_cube_{self.puzzle}_snapshot_{time.strftime('%Y%m%d_%H%M%S')}.png",
        )
        path, chosen_filter = QFileDialog.getSaveFileName(
            self,
            "Save Cube Snapshot",
            default_name,
            ";;".join(filters),
        )
        if not path:
            return
        suffix = os.path.splitext(path)[1].lower().lstrip(".")
        match = next((f for f in fmts if suffix in f[1]), None)
        if match is None:
            match = next((f for f, flt in zip(fmts, filters) if flt == chosen_filter), fmts[0])
            path += "." + match[1][0]
        if self.app_mode == "timer" and hasattr(self, "timer_stage"):
            img = self.timer_stage.grab().toImage()
        elif self.app_mode == "method" and hasattr(self, "method_panel"):
            img = self.method_panel.capture_snapshot_image()
        else:
            img = self.viewport.capture_snapshot_image()
        if img is not None and not img.isNull() and img.save(path, match[2]):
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
        self._sync_iso_checkboxes()
        if hasattr(self, "method_panel"):
            self.method_panel.on_view_base_changed()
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
        if hasattr(self, "method_panel"):
            self.method_panel.sync_from_app()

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
            main_cx = self.viewport.main_cube_center_x(width)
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
        if self.app_mode == "method" and hasattr(self, "method_panel"):
            self.method_panel.render()
            return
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
    if "--self-test" in sys.argv:
        ok = run_headless_self_test(25)
        sys.exit(0 if ok else 1)

    fmt = QSurfaceFormat()
    fmt.setDepthBufferSize(24)
    fmt.setSamples(4)
    QSurfaceFormat.setDefaultFormat(fmt)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    try:
        QImageReader.setAllocationLimit(1024)  # default 256 MB rejects very large TIFF/PNG/JPEG skins
    except Exception:
        pass
    refresh_supported_media_formats()
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)

    win = RubiksCubeApp()
    win.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
