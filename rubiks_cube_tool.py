# rubiks_cube_tool_v93.py
# Rubik's Cube Algorithm Translator 9000 — Basic Edition (v9.3 — Responsive PC & Android Kivy)
#
# Standalone single-file PC & Android compatible edition featuring:
#   - PC-focused widescreen opening window (1280x800, resizable) + Fullscreen toggle (F11 / Esc / button)
#   - Automatic Responsive Layout:
#       * Wide / Landscape (PC, Fullscreen, Android Landscape & Tablets):
#         Side-by-side 2-column split (3D Cube + Full Playback Bar on left, 3 Tabs on right)
#         with draggable divider + presets/slider from 30/70 to 70/30 (default 50/50)
#       * Portrait (Android Phones vertical or narrow desktop window):
#         Compact 3D Cube on top + Full Playback Bar pinned below + 3 bottom tabs
#   - 2x2x2 to 7x7x7 3D NxN Cube (OpenGL ES 2.0 via Kivy Canvas Mesh)
#   - Full Playback Bar (Play Source, clickable move strip, Reset / Step / Play Back / Pause /
#     Play Fwd / Step Fwd, Setup Case Inverse, Loop, and stepped 0.25–20.0 TPS speed slider)
#   - Live 5-Way Algorithm Translation (Re-oriented, Swapped L/R, True Undo/Inverse in both
#     Translated & Original Positions)
#   - 629+ built-in algorithms (Basics, 2-Look & Full 57 OLL, 5 PLL sets, Roux, ZZ),
#     5-field Search, Favorites, and Custom Algorithm CRUD
#   - 15 Editable UI Themes + Static & Animated Image Cube Skins (no video skins)
#
# Dependencies:
#   Required:  pip install kivy
#   Recommended (expanded image formats & animated GIF/WebP skins): pip install pillow
#   Optional (HEIC/HEIF phone camera images): pip install pillow-heif
#
# Android:
#   - Instant run on phone (portrait & landscape): copy rubiks_cube_tool_v93.py to your phone and run in Pydroid 3
#   - Standalone APK: package with Buildozer (requirements = python3,kivy,pillow, orientation = all)

import csv
import io
import json
import math
import os
import platform
import re
import shutil
import sys
import time
from collections import deque

# Configure Kivy window before importing Window/App (desktop PC defaults; ignored automatically on Android)
_IS_ANDROID_ENV = ("ANDROID_ARGUMENT" in os.environ) or ("P4A_BOOTSTRAP" in os.environ)
if not _IS_ANDROID_ENV:
    os.environ.setdefault("KIVY_NO_ARGS", "1")
    from kivy.config import Config
    Config.set("kivy", "exit_on_escape", "0")
    Config.set("graphics", "width", "1280")
    Config.set("graphics", "height", "800")
    Config.set("graphics", "minimum_width", "420")
    Config.set("graphics", "minimum_height", "600")
    Config.set("graphics", "resizable", "1")
    Config.set("input", "mouse", "mouse,multitouch_on_demand")

import kivy
from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.core.window import Window
from kivy.graphics import Color, InstructionGroup, Line, Mesh, Rectangle, RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.widget import Widget
from kivy.utils import platform as KIVY_PLATFORM

KIVY_VERSION = getattr(kivy, "__version__", "Installed")
IS_ANDROID = (KIVY_PLATFORM == "android") or _IS_ANDROID_ENV

try:
    from PIL import Image as PILImage, ImageOps as PILImageOps, ImageSequence as PILImageSequence
    import PIL as _pil_pkg
    HAS_PILLOW = True
    PILLOW_VERSION = getattr(_pil_pkg, "__version__", "Installed")
except Exception:
    PILImage = None
    PILImageOps = None
    PILImageSequence = None
    HAS_PILLOW = False
    PILLOW_VERSION = "Not Installed"

HAS_HEIF = False
if HAS_PILLOW:
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
        HAS_HEIF = True
    except Exception:
        HAS_HEIF = False


# ==============================================================================
# EMBEDDED DEFAULT DATA (100% Standalone; External data/ Overrides When Present)
# ==============================================================================

_EMBEDDED_THEMES = json.loads("{\"Classic Light\": {\"bg\": \"#ECEFF4\", \"panel\": \"#F7F9FC\", \"fg\": \"#1B1E28\", \"input_bg\": \"#FFFFFF\", \"input_fg\": \"#11131A\", \"border\": \"#C5CCD6\", \"accent\": \"#2563EB\"}, \"Classic Dark\": {\"bg\": \"#161822\", \"panel\": \"#1F2230\", \"fg\": \"#E6EAF2\", \"input_bg\": \"#272B3B\", \"input_fg\": \"#F5F7FC\", \"border\": \"#3A4058\", \"accent\": \"#60A5FA\"}, \"Obsidian High-Contrast\": {\"bg\": \"#0D0E12\", \"panel\": \"#16181F\", \"fg\": \"#F8FAFC\", \"input_bg\": \"#1E212B\", \"input_fg\": \"#FFFFFF\", \"border\": \"#475569\", \"accent\": \"#38BDF8\"}, \"Warm Paper\": {\"bg\": \"#D9C3A5\", \"panel\": \"#E4D2B9\", \"fg\": \"#2C1D11\", \"input_bg\": \"#EDE0CC\", \"input_fg\": \"#22150B\", \"border\": \"#AD8F69\", \"accent\": \"#8B4E24\"}, \"Beach\": {\"bg\": \"#F3E6AE\", \"panel\": \"#F7EDC1\", \"fg\": \"#10374F\", \"input_bg\": \"#FAF3D4\", \"input_fg\": \"#0B283A\", \"border\": \"#CBB976\", \"accent\": \"#008B9A\"}, \"Sky Daydream\": {\"bg\": \"#A6CEEE\", \"panel\": \"#BCDCF5\", \"fg\": \"#0D2740\", \"input_bg\": \"#D1E8FA\", \"input_fg\": \"#091E33\", \"border\": \"#6EA3CE\", \"accent\": \"#155FA0\"}, \"Mocha\": {\"bg\": \"#241A15\", \"panel\": \"#31241E\", \"fg\": \"#F3E6D8\", \"input_bg\": \"#3E2E26\", \"input_fg\": \"#FFF7EE\", \"border\": \"#6F5243\", \"accent\": \"#D49B6A\"}, \"Evening\": {\"bg\": \"#1D172B\", \"panel\": \"#28203B\", \"fg\": \"#EFE9FA\", \"input_bg\": \"#33294B\", \"input_fg\": \"#FAF7FF\", \"border\": \"#5A4A80\", \"accent\": \"#F49D6E\"}, \"Bubblegum\": {\"bg\": \"#FBCFE8\", \"panel\": \"#FCE7F3\", \"fg\": \"#500724\", \"input_bg\": \"#FFF5FA\", \"input_fg\": \"#3B071C\", \"border\": \"#F472B6\", \"accent\": \"#DB2777\"}, \"Retro Synthwave\": {\"bg\": \"#120924\", \"panel\": \"#1C1033\", \"fg\": \"#F5F3FF\", \"input_bg\": \"#281748\", \"input_fg\": \"#FFFFFF\", \"border\": \"#7C3AED\", \"accent\": \"#F43F5E\"}, \"Hacker Terminal\": {\"bg\": \"#050A05\", \"panel\": \"#0B140C\", \"fg\": \"#86EFAC\", \"input_bg\": \"#101E12\", \"input_fg\": \"#BBF7D0\", \"border\": \"#166534\", \"accent\": \"#22C55E\"}, \"Mint Cream\": {\"bg\": \"#D1FAE5\", \"panel\": \"#ECFDF5\", \"fg\": \"#064E3B\", \"input_bg\": \"#F6FFFA\", \"input_fg\": \"#022C22\", \"border\": \"#6EE7B7\", \"accent\": \"#059669\"}, \"Lavender Haze\": {\"bg\": \"#E9D5FF\", \"panel\": \"#F3E8FF\", \"fg\": \"#3B0764\", \"input_bg\": \"#FAF5FF\", \"input_fg\": \"#2E054E\", \"border\": \"#C084FC\", \"accent\": \"#7C3AED\"}, \"Crimson\": {\"bg\": \"#1B0B0E\", \"panel\": \"#291116\", \"fg\": \"#FFF1F2\", \"input_bg\": \"#38181F\", \"input_fg\": \"#FFFFFF\", \"border\": \"#881337\", \"accent\": \"#E11D48\"}, \"Nordic Frost\": {\"bg\": \"#2E3440\", \"panel\": \"#3B4252\", \"fg\": \"#ECEFF4\", \"input_bg\": \"#434C5E\", \"input_fg\": \"#F8FAFC\", \"border\": \"#4C566A\", \"accent\": \"#88C0D0\"}}")

_EMBEDDED_ALGORITHMS = json.loads("{\"basics.json\": [{\"name\": \"Sexy Move\", \"alg\": \"R U R' U'\"}, {\"name\": \"Sune\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"Sledgehammer\", \"alg\": \"R' F R F'\"}, {\"name\": \"Niklas\", \"alg\": \"U R U' L' U R' U' L\"}], \"cfop_2look_oll.json\": [{\"name\": \"2-Look: Line (OLL 45)\", \"alg\": \"F R U R' U' F'\"}, {\"name\": \"2-Look: Corner / L-Shape (OLL 44)\", \"alg\": \"f R U R' U' f'\"}, {\"name\": \"2-Look: Dot (Line + Corner)\", \"alg\": \"F R U R' U' F'\\nf R U R' U' f'\"}, {\"name\": \"OLL 27 \u2014 Sune\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"OLL 26 \u2014 Anti-Sune\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"OLL 21 \u2014 H (Double Sune)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"OLL 22 \u2014 Pi (Bruno)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"OLL 25 \u2014 L (Bowtie)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"OLL 24 \u2014 T (Chameleon)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"OLL 23 \u2014 U (Headlights)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}], \"cfop_oll.json\": [{\"group\": \"Dot Cases (1\u20134, 17\u201320)\", \"algorithms\": [{\"name\": \"OLL 1 \u2014 Runway\", \"alg\": \"R U2 R2 F R F' U2 R' F R F'\"}, {\"name\": \"OLL 2 \u2014 Zamboni\", \"alg\": \"F R U R' U' F' f R U R' U' f'\"}, {\"name\": \"OLL 3 \u2014 Anti-Mouse\", \"alg\": \"f R U R' U' f' U' F R U R' U' F'\"}, {\"name\": \"OLL 4 \u2014 Mouse\", \"alg\": \"f R U R' U' f' U F R U R' U' F'\"}, {\"name\": \"OLL 17 \u2014 Slash\", \"alg\": \"R U R' U R' F R F' U2 R' F R F'\"}, {\"name\": \"OLL 18 \u2014 Crown\", \"alg\": \"r U R' U R U2 r2 U' R U' R' U2 r\"}, {\"name\": \"OLL 19 \u2014 Bunny\", \"alg\": \"M U R U R' U' M' R' F R F'\"}, {\"name\": \"OLL 20 \u2014 X-Checkers\", \"alg\": \"r U R' U' M2 U R U' R' U' M'\"}]}, {\"group\": \"T, C & W Shapes\", \"algorithms\": [{\"name\": \"OLL 33 \u2014 T Key\", \"alg\": \"R U R' U' R' F R F'\"}, {\"name\": \"OLL 45 \u2014 T Suit Up\", \"alg\": \"F R U R' U' F'\"}, {\"name\": \"OLL 34 \u2014 C City\", \"alg\": \"R U R2 U' R' F R U R U' F'\"}, {\"name\": \"OLL 46 \u2014 C Seesaw\", \"alg\": \"R' U' R' F R F' U R\"}, {\"name\": \"OLL 36 \u2014 W Sea Weed\", \"alg\": \"L' U' L U' L' U L U L F' L' F\"}, {\"name\": \"OLL 38 \u2014 W Mario\", \"alg\": \"R U R' U R U' R' U' R' F R F'\"}]}, {\"group\": \"Squares & Lightning\", \"algorithms\": [{\"name\": \"OLL 5 \u2014 Lefty Square\", \"alg\": \"l' U2 L U L' U l\"}, {\"name\": \"OLL 6 \u2014 Righty Square\", \"alg\": \"r U2 R' U' R U' r'\"}, {\"name\": \"OLL 7 \u2014 Wide Sune\", \"alg\": \"r U R' U R U2 r'\"}, {\"name\": \"OLL 8 \u2014 Left Wide Sune\", \"alg\": \"l' U' L U' L' U2 l\"}, {\"name\": \"OLL 11 \u2014 Downstairs\", \"alg\": \"r U R' U R' F R F' R U2 r'\"}, {\"name\": \"OLL 12 \u2014 Upstairs\", \"alg\": \"M' R' U' R U' R' U2 R U' M\"}, {\"name\": \"OLL 39 \u2014 Fung\", \"alg\": \"L F' L' U' L U F U' L'\"}, {\"name\": \"OLL 40 \u2014 Anti-Fung\", \"alg\": \"R' F R U R' U' F' U R\"}]}, {\"group\": \"Fish & Knight Shapes\", \"algorithms\": [{\"name\": \"OLL 9 \u2014 Kite\", \"alg\": \"R U R' U' R' F R2 U R' U' F'\"}, {\"name\": \"OLL 10 \u2014 Anti-Kite\", \"alg\": \"R U R' U R' F R F' R U2 R'\"}, {\"name\": \"OLL 35 \u2014 Fish Salad\", \"alg\": \"R U2 R2 F R F' R U2 R'\"}, {\"name\": \"OLL 37 \u2014 Mounted Fish\", \"alg\": \"F R' F' R U R U' R'\"}, {\"name\": \"OLL 13 \u2014 Gun\", \"alg\": \"r U' r' U' r U r' F' U F\"}, {\"name\": \"OLL 14 \u2014 Anti-Gun\", \"alg\": \"R' F R U R' F' R F U' F'\"}, {\"name\": \"OLL 15 \u2014 Squeegee\", \"alg\": \"r' U' r R' U' R U r' U r\"}, {\"name\": \"OLL 16 \u2014 Anti-Squeegee\", \"alg\": \"r U r' R U R' U' r U' r'\"}]}, {\"group\": \"P & Awkward Shapes\", \"algorithms\": [{\"name\": \"OLL 31 \u2014 Couch\", \"alg\": \"R' U' F U R U' R' F' R\"}, {\"name\": \"OLL 32 \u2014 Anti-Couch\", \"alg\": \"S R U R' U' R' F R f'\"}, {\"name\": \"OLL 43 \u2014 Anti-P\", \"alg\": \"f' L' U' L U f\"}, {\"name\": \"OLL 44 \u2014 P Shape\", \"alg\": \"f R U R' U' f'\"}, {\"name\": \"OLL 29 \u2014 Awkward 1\", \"alg\": \"M U R U R' U' R' F R F' M'\"}, {\"name\": \"OLL 30 \u2014 Awkward 2\", \"alg\": \"F U R U2 R' U' R U2 R' U' F'\"}, {\"name\": \"OLL 41 \u2014 Awkward 3\", \"alg\": \"R U R' U R U2 R' F R U R' U' F'\"}, {\"name\": \"OLL 42 \u2014 Awkward 4\", \"alg\": \"R' U' R U' R' U2 R F R U R' U' F'\"}]}, {\"group\": \"Line & L Shapes\", \"algorithms\": [{\"name\": \"OLL 51 \u2014 Bottlecap\", \"alg\": \"f R U R' U' R U R' U' f'\"}, {\"name\": \"OLL 52 \u2014 Rice Cooker\", \"alg\": \"R' F' U' F U' R U R' U R\"}, {\"name\": \"OLL 55 \u2014 Highway\", \"alg\": \"R U2 R2 U' R U' R' U2 F R F'\"}, {\"name\": \"OLL 56 \u2014 Streetlights\", \"alg\": \"r' U' r U' R' U R U' R' U R r' U r\"}, {\"name\": \"OLL 47 \u2014 Anti-Breakneck\", \"alg\": \"F' L' U' L U L' U' L U F\"}, {\"name\": \"OLL 48 \u2014 Breakneck\", \"alg\": \"F R U R' U' R U R' U' F'\"}, {\"name\": \"OLL 49 \u2014 Right Squeezy\", \"alg\": \"r U' r2 U r2 U r2 U' r\"}, {\"name\": \"OLL 50 \u2014 Left Squeezy\", \"alg\": \"r' U r2 U' r2 U' r2 U r'\"}, {\"name\": \"OLL 53 \u2014 Frying Pan\", \"alg\": \"r' U' R U' R' U R U' R' U2 r\"}, {\"name\": \"OLL 54 \u2014 Anti-Frying Pan\", \"alg\": \"r U R' U R U' R' U R U2 r'\"}]}, {\"group\": \"All Corners Oriented\", \"algorithms\": [{\"name\": \"OLL 28 \u2014 Stealth\", \"alg\": \"r U R' U' M U R U' R'\"}, {\"name\": \"OLL 57 \u2014 Mummy (H-EO)\", \"alg\": \"R U R' U' M' U R U' r'\"}]}], \"cfop_pll.json\": {\"AI Searched (Standard)\": [{\"name\": \"T Perm\", \"alg\": \"R U R' U'\\nR' F R2 U'\\nR' U' R U R' F'\"}, {\"name\": \"Y Perm\", \"alg\": \"F R U' R' U'\\nR U R' F'\\nR U R' U'\\nR' F R F'\"}, {\"name\": \"Ua Perm\", \"alg\": \"R U' R U R U R U' R' U' R2\"}, {\"name\": \"Ub Perm\", \"alg\": \"R2 U R U R' U' R' U' R' U R'\"}, {\"name\": \"H Perm\", \"alg\": \"M2 U M2 U2 M2 U M2\"}, {\"name\": \"Z Perm\", \"alg\": \"M' U M2 U M2 U M' U2 M2\"}, {\"name\": \"Aa Perm\", \"alg\": \"x R' U R' D2 R U' R' D2 R2 x'\"}, {\"name\": \"Ab Perm\", \"alg\": \"x R2 D2 R U R' D2 R U' R x'\"}, {\"name\": \"F Perm\", \"alg\": \"R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R\"}, {\"name\": \"Ja Perm\", \"alg\": \"x R2 F R F' R U2 r' U r U2 x'\"}, {\"name\": \"Jb Perm\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"Ra Perm\", \"alg\": \"R U' R' U' R U R D R' U' R D' R' U2 R'\"}, {\"name\": \"Rb Perm\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"Ga Perm\", \"alg\": \"R2 U R' U R' U' R U' R2 U' D R' U R D'\"}, {\"name\": \"Gb Perm\", \"alg\": \"R' U' R U D' R2 U R' U R U' R U' R2 D\"}, {\"name\": \"Gc Perm\", \"alg\": \"R2 U' R U' R U R' U R2 U D' R U' R' D\"}, {\"name\": \"Gd Perm\", \"alg\": \"R U R' U' D R2 U' R U' R' U R' U R2 D'\"}, {\"name\": \"E Perm\", \"alg\": \"x' R U' R' D R U R' D' R U R' D R U' R' D' x\"}, {\"name\": \"Na Perm\", \"alg\": \"R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'\"}, {\"name\": \"Nb Perm\", \"alg\": \"R' U R U' R' F' U' F R U R' F R' F' R U' R\"}, {\"name\": \"V Perm\", \"alg\": \"R' U R' U' R D' R' D R' U D' R2 U' R2 D R2\"}], \"J Perm\": [{\"name\": \"T Perm\", \"alg\": \"R U R' U'\\nR' F R2 U'\\nR' U' R U R' F'\"}, {\"name\": \"Y Perm\", \"alg\": \"F R U' R' U'\\nR U R' F'\\nR U R' U'\\nR' F R F'\"}, {\"name\": \"Ua Perm\", \"alg\": \"R U' R U R U R U' R' U' R2\"}, {\"name\": \"Ub Perm\", \"alg\": \"R2 U R U R' U' R' U' R' U R'\"}, {\"name\": \"H Perm\", \"alg\": \"M2 U' M2 U2 M2 U' M2\"}, {\"name\": \"Z Perm\", \"alg\": \"M' U' M2 U' M2 U' M' U2 M2\"}, {\"name\": \"Aa Perm\", \"alg\": \"l' U R' D2 R U' R' D2 R2\"}, {\"name\": \"Ab Perm\", \"alg\": \"x R2 D2 R U R' D2 R U' R x'\"}, {\"name\": \"F Perm\", \"alg\": \"R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R\"}, {\"name\": \"Ja Perm\", \"alg\": \"x R2 F R F' R U2 r' U r U2 x'\"}, {\"name\": \"Jb Perm\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"Ra Perm\", \"alg\": \"R U' R2 D' R U R' D R U' R U' R' U R U R'\"}, {\"name\": \"Rb Perm\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"Ga Perm\", \"alg\": \"R2 U R' U R' U' R U' R2 U' D R' U R D'\"}, {\"name\": \"Gb Perm\", \"alg\": \"R' U' R U D' R2 U R' U R U' R U' R2 D\"}, {\"name\": \"Gc Perm\", \"alg\": \"R2 U' R U' R U R' U R2 U D' R U' R' D\"}, {\"name\": \"Gd Perm\", \"alg\": \"R U R' U' D R2 U' R U' R' U R' U R2 D'\"}, {\"name\": \"E Perm\", \"alg\": \"x' R U' R' D R U R' D' R U R' D R U' R' D' x\"}, {\"name\": \"Na Perm\", \"alg\": \"R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'\"}, {\"name\": \"Nb Perm\", \"alg\": \"R' U R U' R' F' U' F R U R' F R' F' R U' R\"}, {\"name\": \"V Perm\", \"alg\": \"R' U R' U' R D' R' D R' U D' R2 U' R2 D R2\"}], \"CubeHead\": [{\"name\": \"T Perm\", \"alg\": \"R U R' U'\\nR' F R2 U'\\nR' U' R U R' F'\"}, {\"name\": \"Y Perm\", \"alg\": \"F R U' R' U'\\nR U R' F'\\nR U R' U'\\nR' F R F'\"}, {\"name\": \"Ua Perm\", \"alg\": \"R U R' U R' U' R2 U' R' U R' U R\"}, {\"name\": \"Ub Perm\", \"alg\": \"R' U R' U' R' U' R' U R U R2\"}, {\"name\": \"H Perm\", \"alg\": \"M2 U' M2 U2 M2 U' M2\"}, {\"name\": \"Z Perm\", \"alg\": \"M' U' M2 U' M2 U' M' U2 M2\"}, {\"name\": \"Aa Perm\", \"alg\": \"x R' U R' D2 R U' R' D2 R2 x'\"}, {\"name\": \"Ab Perm\", \"alg\": \"x R2 D2 R U R' D2 R U' R x'\"}, {\"name\": \"F Perm\", \"alg\": \"R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R\"}, {\"name\": \"Ja Perm\", \"alg\": \"x R2 F R F' R U2 r' U r U2 x'\"}, {\"name\": \"Jb Perm\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"Ra Perm\", \"alg\": \"R U' R' U' R U R D R' U' R D' R' U2 R'\"}, {\"name\": \"Rb Perm\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"Ga Perm\", \"alg\": \"R2 U R' U R' U' R U' R2 D U' R' U R D'\"}, {\"name\": \"Gb Perm\", \"alg\": \"R' U' R U D' R2 U R' U R U' R U' R2 D\"}, {\"name\": \"Gc Perm\", \"alg\": \"R2 F2 R U2 R U2 R' F R U R' U' R' F R2\"}, {\"name\": \"Gd Perm\", \"alg\": \"D' R U R' U' D R2 U' R U' R' U R' U R2\"}, {\"name\": \"E Perm\", \"alg\": \"x' R U' R' D R U R' D' R U R' D R U' R' D' x\"}, {\"name\": \"Na Perm\", \"alg\": \"R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'\"}, {\"name\": \"Nb Perm\", \"alg\": \"R' U R U' R' F' U' F R U R' U' R U' f R f'\"}, {\"name\": \"V Perm\", \"alg\": \"R' U R' U' R D' R' D R' U D' R2 U' R2 D R2\"}], \"CubeSkills (Feliks Zemdegs)\": [{\"name\": \"T Perm\", \"alg\": \"R U R' U'\\nR' F R2 U'\\nR' U' R U R' F'\"}, {\"name\": \"Y Perm\", \"alg\": \"F R U' R' U'\\nR U R' F'\\nR U R' U'\\nR' F R F'\"}, {\"name\": \"Ua Perm\", \"alg\": \"R U' R U R U R U' R' U' R2\"}, {\"name\": \"Ub Perm\", \"alg\": \"R2 U R U R' U' R' U' R' U R'\"}, {\"name\": \"H Perm\", \"alg\": \"M2 U M2 U2 M2 U M2\"}, {\"name\": \"Z Perm\", \"alg\": \"M' U M2 U M2 U M' U2 M2\"}, {\"name\": \"Aa Perm\", \"alg\": \"x R' U R' D2 R U' R' D2 R2 x'\"}, {\"name\": \"Ab Perm\", \"alg\": \"x R2 D2 R U R' D2 R U' R x'\"}, {\"name\": \"F Perm\", \"alg\": \"R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R\"}, {\"name\": \"Ja Perm\", \"alg\": \"R' U L' U2 R U' R' U2 R L\"}, {\"name\": \"Jb Perm\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"Ra Perm\", \"alg\": \"R U' R' U' R U R D R' U' R D' R' U2 R'\"}, {\"name\": \"Rb Perm\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"Ga Perm\", \"alg\": \"R2 u R' U R' U' R u' R2 y' R' U R\"}, {\"name\": \"Gb Perm\", \"alg\": \"F' U' F R2 u R' U R U' R u' R2\"}, {\"name\": \"Gc Perm\", \"alg\": \"R2 U' R U' R U R' U R2 D' U R U' R' D\"}, {\"name\": \"Gd Perm\", \"alg\": \"R U R' y' R2 u' R U' R' U R' u R2\"}, {\"name\": \"E Perm\", \"alg\": \"x' R U' R' D R U R' D' R U R' D R U' R' D' x\"}, {\"name\": \"Na Perm\", \"alg\": \"R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'\"}, {\"name\": \"Nb Perm\", \"alg\": \"R' U L' U2 R U' L R' U L' U2 R U' L\"}, {\"name\": \"V Perm\", \"alg\": \"R' U R' U' y R' F' R2 U' R' U R' F R F\"}], \"Yiheng Wang (Modern Pro)\": [{\"name\": \"T Perm\", \"alg\": \"R U R' U'\\nR' F R2 U'\\nR' U' R U R' F'\"}, {\"name\": \"Y Perm\", \"alg\": \"F R U' R' U'\\nR U R' F'\\nR U R' U'\\nR' F R F'\"}, {\"name\": \"Ua Perm\", \"alg\": \"R U R' U R' U' R2 U' R' U R' U R\"}, {\"name\": \"Ub Perm\", \"alg\": \"R' U R' U' R' U' R' U R U R2\"}, {\"name\": \"H Perm\", \"alg\": \"M2 U2 M2 U M2 U2 M2\"}, {\"name\": \"Z Perm\", \"alg\": \"M' U M2 U M2 U M' U2 M2\"}, {\"name\": \"Aa Perm\", \"alg\": \"x R' U R' D2 R U' R' D2 R2 x'\"}, {\"name\": \"Ab Perm\", \"alg\": \"x R2 D2 R U R' D2 R U' R x'\"}, {\"name\": \"F Perm\", \"alg\": \"R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R\"}, {\"name\": \"Ja Perm\", \"alg\": \"L' U' L F L' U' L U L F' L2 U L\"}, {\"name\": \"Jb Perm\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"Ra Perm\", \"alg\": \"R U' R' U' R U R D R' U' R D' R' U2 R'\"}, {\"name\": \"Rb Perm\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"Ga Perm\", \"alg\": \"R2 U R' U R' U' R U' R2 U' D R' U R D'\"}, {\"name\": \"Gb Perm\", \"alg\": \"F' U' F R2 u R' U R U' R u' R2\"}, {\"name\": \"Gc Perm\", \"alg\": \"R2 F2 R U2 R U2 R' F R U R' U' R' F R2\"}, {\"name\": \"Gd Perm\", \"alg\": \"D' R U R' U' D R2 U' R U' R' U R' U R2\"}, {\"name\": \"E Perm\", \"alg\": \"x' R U' R' D R U R' D' R U R' D R U' R' D' x\"}, {\"name\": \"Na Perm\", \"alg\": \"R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'\"}, {\"name\": \"Nb Perm\", \"alg\": \"R' U R U' R' F' U' F R U R' U' R U' f R f'\"}, {\"name\": \"V Perm\", \"alg\": \"R' U R' U' R D' R' D R' U D' R2 U' R2 D R2\"}]}, \"roux.json\": {\"twolook_cmll\": [{\"name\": \"1. Sune (OCLL)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"2. Anti-Sune (OCLL)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"3. H / Double Sune (OCLL)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"4. Pi / Bruno (OCLL)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"5. U / Headlights (OCLL)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"6. T / Chameleon (OCLL)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"7. L / Bowtie (OCLL)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"8. Adjacent Corner Swap (Jb)\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"9. Diagonal Corner Swap (Y)\", \"alg\": \"F R U' R' U' R U R' F' R U R' U' R' F R F'\"}], \"lse_essentials\": [{\"name\": \"EO: Arrow (3U + 1D)\", \"alg\": \"M' U M'\"}, {\"name\": \"EO: Good Arrow (DF + 3U)\", \"alg\": \"M' U' M\"}, {\"name\": \"EO: 2-Flip Opposite\", \"alg\": \"M' U M' U2 M' U M'\"}, {\"name\": \"EO: 2-Flip Adjacent\", \"alg\": \"M' U M U' M' U M'\"}, {\"name\": \"EO: 4-Flip (All U Bad)\", \"alg\": \"M' U2 M' U2 M' U M'\"}, {\"name\": \"EO: 6-Flip (All LSE Bad)\", \"alg\": \"R U' r' U' M' U r U r'\"}, {\"name\": \"4b: UL/UR Insert (Top Pair)\", \"alg\": \"U2 M2 U2\"}, {\"name\": \"4c: 3-Cycle (Front / Back)\", \"alg\": \"M' U2 M U2\"}, {\"name\": \"4c: Opposite Bars (M2 U2 M2)\", \"alg\": \"U2 M2 U2 M2\"}, {\"name\": \"4c: Dots / 4-Edge Swap\", \"alg\": \"E2 M E2 M'\"}], \"cmll_sets\": {\"Kian Mansour\": [{\"group\": \"O (2)\", \"algorithms\": [{\"name\": \"O1 (Adjacent Swap)\", \"alg\": \"R U R' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"O2 (Diagonal Swap)\", \"alg\": \"F R U' R' U' R U R' F' R U R' U' R' F R F'\"}]}, {\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R U R' U R U L' U R' U' L\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"R U2 R2 F R F' U2 R' F R F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"r U' r2 U r2 U r2 U' r\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' F R U F U' R U R' U' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U2 R' F R2 U R' U' F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"F R' F' R U2 R U' R' U R U2 R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R' F' U' F U' R U R' U R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R' U' F' U F R\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R U R' U R U2 R2 U' R U' R' U2 R\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"F R2 D R' U R D' R2 U' F'\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"l' U' L U l F' L' F\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"r' U r U2 R2 F R F' R\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R U2 R' U' R U' R2 U2 R U R' U R\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"F R' F' R U2 R U2 R'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R2 D' R U' R' D R U' R U R' U R\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"r U' r' U' r U r' F' U F\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R' U' R U' R' U2 R\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 R' F R F'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R2 D R' U R D' R' U R' U' R U' R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U2 R' F R' F' R U' R U' R'\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F R U' R' U' R U2 R' U' F'\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U R' U R U' R' U R U' R' U R U2 R'\"}]}], \"Sean Patrick Villanueva\": [{\"group\": \"O (2)\", \"algorithms\": [{\"name\": \"O1 (Adjacent Swap)\", \"alg\": \"R' U2 R U2 R' F R U R' U' R' F' R2\"}, {\"name\": \"O2 (Diagonal Swap)\", \"alg\": \"R' U R' U' R D' R' D R' U D' R2 U' R2 D R2\"}]}, {\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R' U' R U' R' U R U' R' U2 R\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R' F' R U2 R U2 R' F U' R U' R'\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"F U R U' R' U R U2 R' U' R U R' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U' R U R' U2 R' F R F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' U2 R U R' U' R U2 R f' U' f\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U R' U R U' B U' B' R'\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"R U' L' U R' U L U L' U L\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R' U2 R F U' R' U' R U F'\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"F R2 D R' U R D' R2 U' F'\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"R U R' U' R' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R' U' R' D' R U R' D R2\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"F R' F R2 U' R' U' R U R' F2\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R U' R2 D' r U2 r' D R2 U R'\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"L' U2 L U L' U L\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"L' U2 L U2 L F' L' F\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"f R' F' R U2 R U2 R' U2 S'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"F R' U2 R F' R' F U2 F' R\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R' U R U2 R' U R U2 R D R' U' R D' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 r' F R F' M'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R' U' R U' R' U R' D' R U R' D R2\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' R U R U' R'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R' F' R U R' U' R' F R2 U' R' U2 R\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"R' U' R U R' F' R U R' U' R' F R2\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U2 R' U' R U R' U' R U R' U' R U' R'\"}]}], \"Alexander Lau (Alex Lau)\": [{\"group\": \"O (2)\", \"algorithms\": [{\"name\": \"O1 (Adjacent Swap)\", \"alg\": \"R U R' U' R' F R2 U' R' U' R U R' F'\"}, {\"name\": \"O2 (Diagonal Swap)\", \"alg\": \"F R' F R2 U' R' U' R U R' F' R U R' U' F'\"}]}, {\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"R' F2 R2 U2 R' F2 R U2 R2 F2 R\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"L' U' L U' L' U' R U' L U R'\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"R U2 R2 F R F' U2 R' F R F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R' F R2 B' R2 F' R2 B R'\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' U' F' R U R' U' R' F R2 U2 R' U2 R\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U' R U R' U2 r' F R F' M'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' F2 R U2 R U2 R' F2 U' R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R' F' U' F U' R U S' R' U R S\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"R U R' U F' R U2 R' U2 R' F R\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R U' R' U' R U R D R' U R D' R2\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"R U R D R' U' R D' R2\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"F U R U2 R' U R U R' F'\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"L U' L' U2 L R U' L' U R'\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R' U2 R U R' U R2 U2 R' U' R U' R'\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"R U R' U' R U' R' F' U' F R U R'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R' U2 R U2 R B' R' B\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"F R' F' R U2 R U2 R'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R U R' U' R' F R F' R U R' U R U2 R'\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"L' U' L U' L' U2 L\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R' U' R U' R2 D' R U2 R' D R2\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"F' L U2 L' F L F' U2 F L'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R' U' R U' R' U2 R F' L' U' L U F\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' R U R U' R'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"R' F R B' R' F' R B\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R U R' U' R' F R2 U' R' U R U R' F'\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R' U2 R U R' U' R U R' U' R U R' U R\"}]}], \"CriticalCubing\": [{\"group\": \"O (2)\", \"algorithms\": [{\"name\": \"O1 (Adjacent Swap)\", \"alg\": \"L' U' L F L' U' L U L F' L2 U L\"}, {\"name\": \"O2 (Diagonal Swap)\", \"alg\": \"F R U' R' U' R U R' F' R U R' U' R' F R F'\"}]}, {\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R U R' U R U L' U R' U' L\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"F U R U' R' U R U' R' F'\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' F R U F U' R U R' U' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U R' U' R' F R2 U R' U' R U R' U' F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"F U R U' R' U R U' R2 F' R U R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U D' R U R' D R2 U' R' U' R2 U2 R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R2 D' R U R' D R U R U' R' U' R\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R U R' U' R U' R' U2 R U' R' U2 R U R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R' F R U' R' U' R U R' F' R U R' U' R' F R F' R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R' F' r U R U' r' F\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' F R U R' U' R' F' R2 U' R' U2 R\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"L' U' L U' L' U2 L R U R' U R U2 R'\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"F R' F' R U2 R U2 R'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"r U R' U' r' F R F' R U R' U R U2 R'\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"r U' r' U' r U r' F' U F\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R2 D R' U R D' R' U R' U' R U' R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U2 R' F R' F' R U' R U' R'\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"R' U L U' R U L'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"F R U R' U' F' R U R' U R U2 R'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U2 R' U' R U' R' U2 R U R' U R U2 R'\"}]}], \"Gilles Roux (Classic)\": [{\"group\": \"O (2)\", \"algorithms\": [{\"name\": \"O1 (Adjacent Swap)\", \"alg\": \"R U R' U' R' F R2 U' R' U' R U R' F'\"}, {\"name\": \"O2 (Diagonal Swap)\", \"alg\": \"F R U' R' U' R U R' F' R U R' U' R' F R F'\"}]}, {\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R U R' U R U L' U R' U' L\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"R U2 R2 F R F' U2 R' F R F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R' U2 R2 U R2 U R2 U2 R'\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' U' F' R U R' U' R' F R2 U2 R' U2 R\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U' R U R' U2 R' F R F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' F2 R U2 R U2 R' F2 U' R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R' U' R U' R' U F' U F R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"L' U' L U' L' U2 L U2 R U' L' U R' U' L\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R U R' U R U2 R' U2 L' U R U' L U R'\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"F R U R' U' F'\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"F R2 D R' U R D' R2 U' F'\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"R U R' U' R' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R2 F2 R U2 R U2 R' F2 R U' R' U R\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R U R' U R U2 R' L' U' L U' L' U2 L\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"L' U2 L U2 L F' L' F\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"R2 D' R U2 R' D R U2 R U R U R' U R U2 R'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R U R' U R U' R D R' U' R D' R2\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"L U' R' U L' U' R\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 R' F R2 U' R' U' R U R' F'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R U' L' U R' U' L U R U R' U R U2 R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U2 R' F R' F' R U' R U' R'\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' R U R U' R'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"L' U R U' L U R' U R U R' U R U2 R'\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R' U' R U' R' U R U' R' U R U' R' U2 R\"}]}]}}, \"zz.json\": {\"ocll\": [{\"name\": \"OCLL: Sune\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"OCLL: Anti-Sune\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"OCLL: H (Double Sune)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"OCLL: Pi (Bruno)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"OCLL: U (Headlights)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"OCLL: T (Chameleon)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"OCLL: L (Bowtie)\", \"alg\": \"F' r U R' U' r' F R\"}], \"epll\": [{\"name\": \"EPLL: Ua Perm (2-Gen RU)\", \"alg\": \"R U' R U R U R U' R' U' R2\"}, {\"name\": \"EPLL: Ub Perm (2-Gen RU)\", \"alg\": \"R2 U R U R' U' R' U' R' U R'\"}, {\"name\": \"EPLL: H Perm (MU)\", \"alg\": \"M2 U M2 U2 M2 U M2\"}, {\"name\": \"EPLL: Z Perm (MU)\", \"alg\": \"M2 U M2 U M' U2 M2 U2 M' U2\"}], \"coll_sets\": {\"Phil Yu (asmallkitten)\": [{\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R U R' U R U L' U R' U' L\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' U' F' R U R' U' R' F R2 U2 R' U2 R\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U R' U' R' F R2 U R' U' R U R' U' F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"F U R U' R' U R U' R2 F' R U R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U D' R U R' D R2 U' R' U' R2 U2 R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"R U R' U F' R U2 R' U2 R' F R\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R2 D' R U R' D R U R U' R' U' R\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R U R' U R U2 R2 U' R U' R' U2 R\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"R U R D R' U' R D' R2\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R' U' R' D' R U R' D R2\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"L U' L' U2 L R U' L' U R'\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R' U2 R U R' U R2 U2 R' U' R U' R'\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F R U' R' U' R U2 R' U' F'\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U R' U R U' R' U R U' R' U R U2 R'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"f R' F' R U2 R U2 R' U2 S'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R2 D' R U' R' D R U' R U R' U R\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R' U' R U' R' U2 R\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R2 D R' U R D' R' U R' U' R U' R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}], \"Zbigniew Zborowski (Classic)\": [{\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R' U' R U' R' U R U' R' U2 R\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"R' F2 R2 U2 R' F2 R U2 R2 F2 R\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"L' U' L U' L' U' R U' L U R'\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R' U2 R2 U R2 U R2 U2 R'\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"F U R U' R' U R U2 R' U' R U R' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U R' U' R' F R2 U R' U' R U R' U' F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' F2 R U2 R U2 R' F2 U' R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U D' R U R' D R2 U' R' U' R2 U2 R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"R U' L' U R' U L U L' U L\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"L' U' L U' L' U2 L U2 R U' L' U R' U' L\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R U R' U R U2 R' U2 L' U R U' L U R'\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R' U2 R F U' R' U' R U F'\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R U R' U' R U' R' U2 R U' R' U2 R U R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R2 F2 R U2 R U2 R' F2 R U' R' U R\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"L' U' L U' L' U2 L R U R' U R U2 R'\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R U' R2 D' r U2 r' D R2 U R'\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"R' F R B' R' F' R B\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"L' U R U' L U R' U R U R' U R U2 R'\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R' U' R U' R' U R U' R' U R U' R' U2 R\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"L' U2 L U L' U L\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"R2 D' R U2 R' D R U2 R U R U R' U R U2 R'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R U R' U R U' R D R' U' R D' R2\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"L U' R' U L' U' R\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"L' U' L U' L' U2 L\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 R' F R2 U' R' U' R U R' F'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R U' L' U R' U' L U R U R' U R U2 R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"R' U L U' R U L'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}], \"Conrad Rider\": [{\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R' F' R U2 R U2 R' F U' R U' R'\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R2 U' R U' R' U2 R\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"F U R U' R' U R U2 R' U' R U R' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U' R U R' U2 r' F R F' M'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' F2 R U2 R U2 R' F2 U' R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R' F' U' F U' R U S' R' U R S\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R U' R' U' R U R D R' U R D' R2\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R' F R U' R' U' R U R' F' R U R' U' R' F R F' R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"F U R U2 R' U R U R' F'\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' F R U R' U' R' F' R2 U' R' U2 R\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R U R' U R U2 R' L' U' L U' L' U2 L\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R' F' R U R' U' R' F R2 U' R' U2 R\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"R' U' R U R' F' R U R' U' R' F R2\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R' U2 R U R' U' R U R' U' R U R' U R\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"f R' F' R U2 R U2 R' U2 S'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"F R' U2 R F' R' F U2 F' R\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R' U R U2 R' U R U2 R D R' U' R D' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 r' F R F' M'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"F' L U2 L' F L F' U2 F L'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}], \"Tao Yu\": [{\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R' F' R U2 R U2 R' F U' R U' R'\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"F U R U' R' U R U2 R' U' R U R' F'\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U2 R' U' R U R' U2 r' F R F' M'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"R' F2 R U2 R U2 R' F2 U' R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U D' R U R' D R2 U' R' U' R2 U2 R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R' U R U R' U' R' D' R U' R' D R2\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R' F' r U R U' r' F\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R U2 R' U' R U' R2 U2 R U R' U R\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R U' R2 D' r U2 r' D R2 U R'\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F R U' R' U' R U2 R' U' F'\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U2 R' U' R U' R' U2 R U R' U R U2 R'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"f R' F' R U2 R U2 R' U2 S'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"r U R' U' r' F R F' R U R' U R U2 R'\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R' U R U2 R' U R U2 R D R' U' R D' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U2 r' F R F' M'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R' U' R U' R' U R' D' R U R' D R2\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}], \"J Perm / CubeSkills (Feliks Zemdegs)\": [{\"group\": \"H (4)\", \"algorithms\": [{\"name\": \"H1 (Columns)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"H2 (Rows)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H3 (Right Bar / Slash)\", \"alg\": \"R U R' U R U L' U R' U' L\"}, {\"name\": \"H4 (Back Bar / Backslash)\", \"alg\": \"F R U' R' U R U2 R' U' R U R' U' F'\"}]}, {\"group\": \"Pi (6)\", \"algorithms\": [{\"name\": \"Pi1 (Right Bar)\", \"alg\": \"R U2 R2 U' R2 U' R2 U2 R\"}, {\"name\": \"Pi2 (Backslash)\", \"alg\": \"R' U' F' R U R' U' R' F R2 U2 R' U2 R\"}, {\"name\": \"Pi3 (X-Checker)\", \"alg\": \"R U R' U' R' F R2 U R' U' R U R' U' F'\"}, {\"name\": \"Pi4 (Forward Slash)\", \"alg\": \"F U R U' R' U R U' R2 F' R U R U' R'\"}, {\"name\": \"Pi5 (Columns)\", \"alg\": \"R U D' R U R' D R2 U' R' U' R2 U2 R\"}, {\"name\": \"Pi6 (Left Bar)\", \"alg\": \"L' U R U' L U' R' U' R U' R'\"}]}, {\"group\": \"U (6)\", \"algorithms\": [{\"name\": \"U1 (Forward Slash)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U2 (Backslash)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U3 (Front Row)\", \"alg\": \"R' U2 R F U' R' U' R U F'\"}, {\"name\": \"U4 (Rows)\", \"alg\": \"R U R' U R U2 R2 U' R U' R' U2 R\"}, {\"name\": \"U5 (X-Checker)\", \"alg\": \"R2 F' R U R' U' R' F R2 U' R' U2 R2 U R' U R\"}, {\"name\": \"U6 (Back Row)\", \"alg\": \"F R U' R' U R U R' U R U' R' F'\"}]}, {\"group\": \"T (6)\", \"algorithms\": [{\"name\": \"T1 (Left Bar)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T2 (Right Bar)\", \"alg\": \"R' F' r U R U' r' F\"}, {\"name\": \"T3 (Rows)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}, {\"name\": \"T4 (Front Row)\", \"alg\": \"R U R' U R U2 R' U' R U2 R' U' R U' R'\"}, {\"name\": \"T5 (Back Row)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T6 (Columns)\", \"alg\": \"F R U R' U' R U' R' U' R U R' F'\"}]}, {\"group\": \"L (6)\", \"algorithms\": [{\"name\": \"L1 (Best / Pure)\", \"alg\": \"F R' F' r U R U' r'\"}, {\"name\": \"L2 (Good)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L3 (Pure Diagonal)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L4 (Front Comm)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}, {\"name\": \"L5 (Back Comm)\", \"alg\": \"r U2 R2 F R F' R U2 r'\"}, {\"name\": \"L6 (Diagonal)\", \"alg\": \"R U R' U R U' R' U R U' R' U R U2 R'\"}]}, {\"group\": \"Sune (6)\", \"algorithms\": [{\"name\": \"S1 (Left Bar)\", \"alg\": \"R U R' U R U2 R'\"}, {\"name\": \"S2 (X-Checker)\", \"alg\": \"R U R' U R2 D R' U2 R D' R2\"}, {\"name\": \"S3 (Forward Slash)\", \"alg\": \"f R' F' R U2 R U2 R' U2 S'\"}, {\"name\": \"S4 (Columns)\", \"alg\": \"R2 D' R U' R' D R U' R U R' U R\"}, {\"name\": \"S5 (Right Bar)\", \"alg\": \"R U' L' U R' U' L\"}, {\"name\": \"S6 (Backslash)\", \"alg\": \"R U R' F' R U R' U R U2 R' F R U' R'\"}]}, {\"group\": \"Anti-Sune (6)\", \"algorithms\": [{\"name\": \"AS1 (Right Bar)\", \"alg\": \"R U2 R' U' R U' R'\"}, {\"name\": \"AS2 (Columns)\", \"alg\": \"R U2 R' U' F' R U R' U' R' F R2 U' R'\"}, {\"name\": \"AS3 (Backslash)\", \"alg\": \"R2 D R' U R D' R' U R' U' R U' R'\"}, {\"name\": \"AS4 (X-Checker)\", \"alg\": \"R U' R' U2 R U' R' U2 R' D' R U R' D R\"}, {\"name\": \"AS5 (Forward Slash)\", \"alg\": \"L' U R U' L U R'\"}, {\"name\": \"AS6 (Left Bar)\", \"alg\": \"F' r U R' U' r' F R U' R U2 R' U' R U' R'\"}]}]}, \"zbll_starter\": [{\"group\": \"H-ZBLL (5)\", \"algorithms\": [{\"name\": \"H-ZBLL 1 (2-Gen Double Sune)\", \"alg\": \"R U R' U R U' R' U R U2 R'\"}, {\"name\": \"H-ZBLL 2 (2-Gen Anti-Double Sune)\", \"alg\": \"R U2 R' U' R U R' U' R U' R'\"}, {\"name\": \"H-ZBLL 3 (2-Gen Back Double Sune)\", \"alg\": \"R' U' R U' R' U R U' R' U2 R\"}, {\"name\": \"H-ZBLL 4 (Triple Sexy F-Trigger)\", \"alg\": \"F R U R' U' R U R' U' R U R' U' F'\"}, {\"name\": \"H-ZBLL 5 (RUL Sune-Niklas)\", \"alg\": \"R U R' U R U L' U R' U' L\"}]}, {\"group\": \"T-ZBLL (5)\", \"algorithms\": [{\"name\": \"T-ZBLL 1 (2-Gen Sune-AntiSune)\", \"alg\": \"R U2 R' U' R U' R2 U2 R U R' U R\"}, {\"name\": \"T-ZBLL 2 (2-Gen Back Sune-AntiSune)\", \"alg\": \"R' U2 R U R' U R2 U2 R' U' R U' R'\"}, {\"name\": \"T-ZBLL 3 (Fat Sledge / Chameleon)\", \"alg\": \"r U R' U' r' F R F'\"}, {\"name\": \"T-ZBLL 4 (RUD Wide-r Commutator)\", \"alg\": \"R' U R2 D r' U2 r D' R2 U' R\"}, {\"name\": \"T-ZBLL 5 (RUL Niklas T)\", \"alg\": \"R' U R U2 R' L' U R U' L\"}]}, {\"group\": \"U-ZBLL (5)\", \"algorithms\": [{\"name\": \"U-ZBLL 1 (2-Gen Back-Sune Combo)\", \"alg\": \"R' U' R U' R' U2 R2 U R' U R U2 R'\"}, {\"name\": \"U-ZBLL 2 (2-Gen Front-Sune Combo)\", \"alg\": \"R U R' U R U2 R2 U' R U' R' U2 R\"}, {\"name\": \"U-ZBLL 3 (RUD Headlights Front)\", \"alg\": \"R2 D R' U2 R D' R' U2 R'\"}, {\"name\": \"U-ZBLL 4 (RUD Headlights Back)\", \"alg\": \"R2 D' R U2 R' D R U2 R\"}, {\"name\": \"U-ZBLL 5 (RUF Antisune-F)\", \"alg\": \"R' U2 R F U' R' U' R U F'\"}]}, {\"group\": \"L-ZBLL (5)\", \"algorithms\": [{\"name\": \"L-ZBLL 1 (2-Gen Triple Sune)\", \"alg\": \"R U R' U R U' R' U R U' R' U R U2 R'\"}, {\"name\": \"L-ZBLL 2 (2-Gen Double-U L-Combo)\", \"alg\": \"R U2 R' U' R U' R' U2 R U R' U R U2 R'\"}, {\"name\": \"L-ZBLL 3 (Inverse Fat Sledge)\", \"alg\": \"F' r U R' U' r' F R\"}, {\"name\": \"L-ZBLL 4 (RUD Bowtie Front)\", \"alg\": \"R U2 R D R' U2 R D' R2\"}, {\"name\": \"L-ZBLL 5 (RUD Bowtie Back)\", \"alg\": \"R' U2 R' D' R U2 R' D R2\"}]}]}}")

_EMBEDDED_HELP = {
    "controls": (
        "3D CUBE TOUCH & DRAG CONTROLS (1 Axis at a Time, Smooth Snap on Release)\n"
        "------------------------------------------------------------------------\n"
        "Drag directly on the 3D Main Cube with one finger (or left mouse button):\n"
        "  • Drag LEFT / RIGHT anywhere   -> Spin horizontally around the vertical Y axis\n"
        "  • Drag UP / DOWN on LEFT half  -> Tilt forward / backward around the X axis\n"
        "  • Drag UP / DOWN on RIGHT half -> Roll clockwise / counter-clockwise around Z\n\n"
        "When you lift your finger, the cube smoothly snaps to the nearest exact 90°\n"
        "face-aligned orientation and updates all 5 Translated Algorithms live.\n\n"
        "RESPONSIVE PC & ANDROID WORKSPACE LAYOUT (v9.3)\n"
        "-----------------------------------------------\n"
        "  • Wide / Landscape Mode (PC, Fullscreen, Android Landscape & Tablets):\n"
        "    Splits cleanly side-by-side — the 3D Cube + Full Playback Bar sit on the\n"
        "    left while the 3 Tabs sit on the right.\n"
        "    - Drag the vertical divider handle between the two panes to resize anywhere\n"
        "      from 30/70 to 70/30 (double-click / double-tap the handle to reset 50/50).\n"
        "    - Or pick a preset (30/70, 40/60, 50/50, 60/40, 70/30) or drag the Split\n"
        "      slider inside the View, Skins & Theme tab.\n"
        "    - On PC, click 'Full' in the top bar or press F11 for Fullscreen (Esc exits).\n\n"
        "  • Portrait Mode (Android Phones held vertically or narrow PC windows):\n"
        "    Automatically stacks the 3D Cube on top, the Full Playback Bar right\n"
        "    underneath, and the 3 Tabs below—preserving your cube & playback live.\n\n"
        "  1. 3D Cube Viewport\n"
        "     Renders 2x2x2 through 7x7x7 cubes using OpenGL ES 2.0 (Kivy GPU Mesh),\n"
        "     with optional Original Position corner inset cube, FRONT / TOP labels,\n"
        "     and Center Letters.\n\n"
        "  2. Full Playback Bar (Always Pinned Below the Cube)\n"
        "     • Play Source selector (Original or any of the 5 Translated outputs)\n"
        "     • Clickable horizontal Move Token strip (tap any move to jump there)\n"
        "     • Full transport buttons: |< Reset, < Step, ◀ Back, ⏸ Pause, Play ▶, Step >\n"
        "     • Setup Case (Apply Inverse), Loop toggle, and stepped TPS slider (0.25–20 TPS)\n\n"
        "  3. Three Workspace Tabs\n"
        "     • Translated   — Live Rotation / Face Mapping + all 5 Translated Algorithm cards\n"
        "     • Algorithm    — Original Position (Front / Top), 629+ Algorithm Browser,\n"
        "                      Favorites, multi-line editor, and Custom library save/delete\n"
        "     • View & Skins — Puzzle size (2x2–7x7), Wide Split (30/70–70/30), View Angles,\n"
        "                      Animation mode, Drag Sensitivity, Image Cube Skins, and 15 Themes"
    ),
    "translation": (
        "ORIGINAL POSITION vs TRANSLATED POSITION\n"
        "----------------------------------------\n"
        "• Original Position (shown in the optional top-right corner inset cube) defines\n"
        "  the starting orientation for your Original Algorithm. Changing Front or Top in\n"
        "  the Algorithm tab updates the inset cube and recalculates translations without\n"
        "  rotating the Main Cube.\n"
        "• Rotating the Main Cube selects the Translated Position (for example, turning\n"
        "  the cube upside down or rotating to any of the 24 orientations). As Current View\n"
        "  updates during rotation, all 5 Translated Algorithms update live.\n\n"
        "ALL 5 TRANSLATED ALGORITHM OUTPUTS\n"
        "----------------------------------\n"
        "  Translated Position (Current View):\n"
        "    1. Re-oriented (Translated Position): Exact same physical turns written from\n"
        "       the Main Cube's current Front & Top.\n"
        "    2. Swapped L/R (Translated Position): Mirrors Left and Right sides in the\n"
        "       Main Cube's view.\n"
        "    3. True Undo / Inverse (Translated Position): Reverses move order AND inverts\n"
        "       every turn in the Main Cube's view.\n\n"
        "  Original Position:\n"
        "    4. Swapped L/R (Original Position): Mirrors Left and Right sides in Original Position.\n"
        "    5. True Undo / Inverse (Original Position): Reverses order AND inverts every\n"
        "       turn in Original Position.\n\n"
        "• Tap the ▶ button on any Translated Algorithm card to switch Play Source and\n"
        "  play it on the 3D cube immediately. Tap Copy to copy it to your clipboard."
    ),
    "notation": (
        "2x2x2 TO 7x7x7 MOVE NOTATION\n"
        "----------------------------\n"
        "• Face Turns: R, L, U, D, F, B (clockwise 90° looking directly at that face).\n"
        "• Modifiers: ' = counter-clockwise 90°  |  2 = 180° double turn.\n"
        "• Wide Turns (2 outer layers): Rw, Lw, Uw, Dw, Fw, Bw (or lowercase r, l, u, d, f, b).\n"
        "• Big Cube Layered Turns (4x4–7x7):\n"
        "  - Numbered inner slice: 2R, 3R (turns ONLY the 2nd or 3rd slice from the R face).\n"
        "  - Numbered wide turns: 2Rw, 3Rw (turns the outer 2 or 3 layers together).\n"
        "• Middle Slices (3x3, 5x5, 7x7): M (follows L), E (follows D), S (follows F).\n"
        "• Whole-Cube Rotations: x (follows R), y (follows U), z (follows F).\n\n"
        "Any move invalid for the active puzzle size (for example, M on a 4x4x4 or 3R on\n"
        "a 3x3x3) is safely ignored and flagged in the warning bar."
    ),
    "library_playback": (
        "ALGORITHM LIBRARY (629+ CASES) & 5-FIELD SEARCH\n"
        "-----------------------------------------------\n"
        "• Built-in Basics, OLL (with 2-Look OLL listed first), PLL (5 sets), Roux\n"
        "  (2-Look CMLL, LSE Essentials, and 5 Full CMLL sets), and ZZ (OCLL + EPLL,\n"
        "  ZBLL Starter, and 5 Full COLL sets) are locked references.\n"
        "• Tap the Algorithm selector button in the Algorithm tab to open the Popup\n"
        "  Algorithm Browser with 5 simultaneous filters (Case/Name, Category, Cuber Set,\n"
        "  Moves such as 14, <=12, or 10-14, and Algorithm text) plus ★ Favorites.\n"
        "• Tap 'Save Copy to Custom' to save editable variations to your personal library.\n"
        "• Import / Export supports JSON, CSV, TXT, and Markdown (.md) library files.\n\n"
        "FULL PLAYBACK BAR CONTROLS\n"
        "--------------------------\n"
        "• Play Source lets you play the Original Algorithm or any of the 5 Translated\n"
        "  algorithms directly on the 3D cube.\n"
        "• Tap any move button in the horizontal Move Token strip to jump straight to\n"
        "  that step.\n"
        "• Playback speed is measured in Turns Per Second (0.25 TPS to 20.0 TPS,\n"
        "  default 3.0 TPS).\n"
        "• Setup Case (Apply Inverse): Applies the inverse of the active sequence so\n"
        "  pressing Play visibly solves the case.\n"
        "• Loop automatically restarts playback after a brief pause."
    ),
    "cube_skins": (
        "CUBE SKINS (Expanded Static Images & Animated GIF / WebP)\n"
        "---------------------------------------------------------\n"
        "v9.3 uses lightweight GPU-textured image skins with no video codecs,\n"
        "keeping startup fast and reliable on both PC and Android.\n\n"
        "SUPPORTED IMAGE FORMATS\n"
        "  • Static images: .png, .jpg, .jpeg, .jpe, .jfif, .bmp, .dib, .tif, .tiff,\n"
        "    .tga, .ico, .ppm, .pgm, .pbm, .pnm, .pcx, .dds\n"
        "    (plus .heic / .heif automatically when pillow-heif is installed)\n"
        "  • Animated images: .gif, .webp (full per-frame animation when Pillow is installed)\n\n"
        "SKIN MODES & OPTIONS\n"
        "  • Picture Cube spans one image across the NxN face—each sticker rotates\n"
        "    accurately as layers turn!\n"
        "  • Repeat Sticker repeats the image on every individual sticker of that face.\n"
        "  • Cube Gaps: Choose 'With Cube Gaps' or 'Span Cube Gaps (Seamless)' globally\n"
        "    or override per face.\n"
        "  • Non-Square Images: Center-Crop to Square or Stretch to Fit.\n"
        "  • Skin Folders: Name files White, Yellow, Green, Blue, Orange, Red (any\n"
        "    supported image extension) to load or save a complete 6-face skin pack.\n"
        "  • Pause / Resume Animated Skins pauses animated GIF/WebP playback anytime\n"
        "    (and automatically pauses when the Android app moves to the background)."
    ),
    "android_tips": (
        "PC, ANDROID & VS CODE TIPS (v9.3)\n"
        "---------------------------------\n"
        "• Running on Windows / PC in VS Code:\n"
        "  Opens at a spacious 1280×800 widescreen window with Fullscreen support\n"
        "  (click 'Full' in the top bar or press F11; press Esc to exit Fullscreen).\n"
        "  Narrow the window anytime to preview Portrait phone layout live.\n"
        "  Tip: Use Python 3.12 with a local .venv (py -3.12 -m venv .venv) so\n"
        "  'pip install kivy pillow' installs pre-built Windows packages cleanly.\n\n"
        "• Running on Android Right Away (Portrait & Landscape, No APK Needed):\n"
        "  Install 'Pydroid 3' on your Android phone, install Kivy & Pillow via\n"
        "  Pydroid's Pip menu, copy rubiks_cube_tool_v93.py onto your phone, and\n"
        "  press Play. Rotate your phone freely to switch between Portrait and\n"
        "  side-by-side Landscape layouts.\n\n"
        "• Packaging a Standalone Android .apk:\n"
        "  Use Buildozer with:\n"
        "    requirements = python3,kivy,pillow\n"
        "    orientation = all\n"
        "  (via WSL in VS Code or Google Colab).\n\n"
        "• Data Storage:\n"
        "  Your settings (including Wide Split ratio), ★ Favorites, and Custom\n"
        "  algorithms are saved safely inside Kivy's user data folder so Android\n"
        "  storage permissions never block saving. Optional data/ overrides beside\n"
        "  the script (themes.json, algorithms/*.json, help/*.txt) also work."
    ),
}


# ==============================================================================
# SECTION 1: cube_data (Constants & External Data Loaders)
# ==============================================================================

APP_NAME = "Rubik's Cube Algorithm Translator 9000 — Basic"
APP_SHORT_TITLE = "Cube Translator v9.3"
APP_VERSION = "9.3"

DEFAULT_SPLIT_RATIO = 0.50
MIN_SPLIT_RATIO = 0.30
MAX_SPLIT_RATIO = 0.70
SPLIT_PRESETS = [30, 40, 50, 60, 70]

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(APP_DIR, "data")
ALG_DATA_DIR = os.path.join(DATA_DIR, "algorithms")
HELP_DATA_DIR = os.path.join(DATA_DIR, "help")
THEMES_FILE = os.path.join(DATA_DIR, "themes.json")

PUZZLES = ["2x2x2", "3x3x3", "4x4x4", "5x5x5", "6x6x6", "7x7x7"]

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


DEFAULT_VIEW_ELEV = 20.0
DEFAULT_VIEW_YAW = -30.0
DEFAULT_PROJECTION = "persp"
DEFAULT_THEME = "Classic Dark"
ZOOM_MULT = 1.18

DEFAULT_ALG_FONT = 14
MIN_ALG_FONT = 10
MAX_ALG_FONT = 22

STATIC_IMAGE_EXTS = (
    ".png", ".jpg", ".jpeg", ".jpe", ".jfif",
    ".bmp", ".dib",
    ".tif", ".tiff",
    ".tga", ".ico",
    ".ppm", ".pgm", ".pbm", ".pnm",
    ".pcx", ".dds",
)
if HAS_HEIF:
    STATIC_IMAGE_EXTS = STATIC_IMAGE_EXTS + (".heic", ".heif")

ANIM_IMAGE_EXTS = (".gif", ".webp")
SKIN_IMAGE_EXTS = STATIC_IMAGE_EXTS + ANIM_IMAGE_EXTS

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
    ("Re-oriented (Translated)", "reoriented"),
    ("Swapped L/R (Translated)", "mirror_sel"),
    ("True Undo / Inverse (Translated)", "undo_sel"),
    ("Swapped L/R (Original)", "mirror_orig"),
    ("True Undo / Inverse (Original)", "undo_orig"),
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
    path = os.path.join(HELP_DATA_DIR, f"{name}.txt")
    try:
        with open(path, "r", encoding="utf-8") as f:
            txt = f.read().strip()
            if txt:
                return txt
    except Exception:
        pass
    return _EMBEDDED_HELP.get(name, fallback)


# ==============================================================================
# SECTION 2: cube_engine (3D Math, Notation Translation, NxN Cube State)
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


# ==============================================================================
# SECTION 3: cube_io (Color Helpers, Settings, Algorithm Library I/O, Filters)
# ==============================================================================

def hex_to_rgb(h):
    h = (h or "").lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return (200, 200, 200)


def hex_to_rgba(h, alpha=1.0):
    r, g, b = hex_to_rgb(h)
    return (r / 255.0, g / 255.0, b / 255.0, float(alpha))


def is_color_dark(hex_col):
    r, g, b = hex_to_rgb(hex_col)
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
    return lum < 0.52


def contrast_fg(bg_hex):
    return "#FFFFFF" if is_color_dark(bg_hex) else "#11111B"


def count_alg_moves(alg_text, puzzle="3x3x3"):
    lines_toks, _ = parse_algorithm_multiline(alg_text or "", puzzle=puzzle)
    return sum(len(ln) for ln in lines_toks)


def matches_move_filter(moves_count, query):
    q = (query or "").strip()
    if not q:
        return True
    m_range = re.match(r"^(\d+)\s*(?:-|\.\.)\s*(\d+)$", q)
    if m_range:
        lo, hi = int(m_range.group(1)), int(m_range.group(2))
        if lo > hi:
            lo, hi = hi, lo
        return lo <= moves_count <= hi
    m_cmp = re.match(r"^(<=|>=|==|<|>|=)\s*(\d+)$", q)
    if m_cmp:
        op, val = m_cmp.group(1), int(m_cmp.group(2))
        if op == "<=": return moves_count <= val
        if op == ">=": return moves_count >= val
        if op == "<":  return moves_count < val
        if op == ">":  return moves_count > val
        return moves_count == val
    if q.isdigit():
        return moves_count == int(q)
    if re.match(r"^(<=|>=|==|<|>|=|\d+\s*-|\d+\s*\.\.?)$", q):
        return True
    return str(moves_count).startswith(q)


def default_settings_dict(user_dir):
    return {
        "alg_dir": user_dir,
        "alg_format": "json",
        "puzzle": "3x3x3",
        "show_ref_cube": True,
        "show_labels": True,
        "show_letters": True,
        "alg_font_size": DEFAULT_ALG_FONT,
        "projection": DEFAULT_PROJECTION,
        "view_angle_deg": DEFAULT_VIEW_ELEV,
        "view_yaw_deg": DEFAULT_VIEW_YAW,
        "anim_mode": "smooth",
        "anim_skin_res": 256,
        "skins_paused": False,
        "mouse_sens": 1.0,
        "settings_version": APP_VERSION,
        "theme": DEFAULT_THEME,
        "favorites": [],
        "last_alg_ref": None,
        "orig_front": "F",
        "orig_top": "U",
        "loop_playback": False,
        "show_welcome": True,
        "play_tps": DEFAULT_TPS,
        "split_ratio": DEFAULT_SPLIT_RATIO,
        "skins": {
            "global_gaps": "gapped",
            "crop_mode": "crop",
            "faces": {f: {"path": "", "mode": "Picture Cube", "gaps": "inherit"} for f in SKIN_FACE_ORDER},
        },
    }


def load_settings_file(path, user_dir):
    d = default_settings_dict(user_dir)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            for k in d:
                if k in loaded:
                    if isinstance(loaded[k], dict) and isinstance(d[k], dict):
                        d[k].update(loaded[k])
                    else:
                        d[k] = loaded[k]
            def_theme = get_default_theme_name()
            if d.get("theme") not in BUILTIN_SCHEMES:
                d["theme"] = def_theme
            if d.get("projection") not in ("iso", "persp"):
                d["projection"] = DEFAULT_PROJECTION
            if d.get("anim_skin_res") not in (256, 512, 768):
                d["anim_skin_res"] = 256
            d["skins_paused"] = bool(d.get("skins_paused", False))
            d["show_ref_cube"] = bool(d.get("show_ref_cube", True))
            d["show_labels"] = bool(d.get("show_labels", True))
            d["show_letters"] = bool(d.get("show_letters", True))
            try:
                fsize = int(d.get("alg_font_size", DEFAULT_ALG_FONT))
            except Exception:
                fsize = DEFAULT_ALG_FONT
            d["alg_font_size"] = max(MIN_ALG_FONT, min(MAX_ALG_FONT, fsize))
            try:
                tps_val = float(d.get("play_tps", DEFAULT_TPS))
            except Exception:
                tps_val = DEFAULT_TPS
            d["play_tps"] = max(TPS_STEPS[0], min(TPS_STEPS[-1], tps_val))
            if not isinstance(d.get("favorites"), list):
                d["favorites"] = []
            else:
                d["favorites"] = [str(x) for x in d["favorites"] if isinstance(x, str)]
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
            try:
                sr = float(d.get("split_ratio", DEFAULT_SPLIT_RATIO))
            except Exception:
                sr = DEFAULT_SPLIT_RATIO
            d["split_ratio"] = max(MIN_SPLIT_RATIO, min(MAX_SPLIT_RATIO, sr))
            d["settings_version"] = APP_VERSION
        except Exception:
            pass
    return d


def save_settings_file(settings, path):
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
        return True, ""
    except Exception as exc:
        return False, str(exc)


def read_library_file(path):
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


# ==============================================================================
# SECTION 4: cube_skins (Expanded Static Images & Animated GIF / WebP Only)
# GPU Textures via Kivy Texture + Pillow (with Kivy CoreImage fallback)
# ==============================================================================

class SkinManager:
    """Manages per-face static & animated image skins (no video support)."""

    MAX_ANIM_FRAMES = 120

    def __init__(self, on_frame_updated=None):
        self.on_frame_updated = on_frame_updated
        self.faces = {
            f: {
                "path": "",
                "media_type": "none",  # "none" | "image" | "anim"
                "mode": "Picture Cube",
                "gaps": "inherit",
                "texture": None,
                "frames": [],          # list of (Texture, delay_sec) for animated GIF/WebP
                "frame_idx": 0,
                "anim_event": None,
                "has_alpha": False,
                "version": 0,
            }
            for f in SKIN_FACE_ORDER
        }
        self.global_gaps = "gapped"
        self.crop_mode = "crop"
        self.static_res = 512
        self.anim_res = 256
        self.user_paused = False
        self.app_paused = False

    def is_effectively_paused(self):
        return self.user_paused or self.app_paused

    def has_any_skin(self):
        return any(self.faces[f]["media_type"] != "none" for f in SKIN_FACE_ORDER)

    def has_any_animated_skin(self):
        return any(self.faces[f]["media_type"] == "anim" for f in SKIN_FACE_ORDER)

    def has_face_skin(self, fkey):
        return self.faces[fkey]["texture"] is not None

    def get_face_texture(self, fkey):
        return self.faces[fkey]["texture"]

    def face_media_label(self, fkey):
        mt = self.faces[fkey]["media_type"]
        return {"none": "", "image": "Image", "anim": "Animated"}.get(mt, "")

    def face_is_seamless(self, fkey):
        g = self.faces[fkey]["gaps"]
        if g == "seamless":
            return True
        if g == "gapped":
            return False
        return self.global_gaps == "seamless"

    def set_anim_res(self, anim_res=256):
        anim_res = int(anim_res) if int(anim_res) in (256, 512, 768) else 256
        if self.anim_res != anim_res:
            self.anim_res = anim_res
            for fkey in SKIN_FACE_ORDER:
                if self.faces[fkey]["media_type"] == "anim" and self.faces[fkey]["path"]:
                    self.load_face_file(fkey, self.faces[fkey]["path"])

    def set_user_paused(self, paused):
        self.user_paused = bool(paused)
        self._sync_anim_timers()

    def set_app_paused(self, paused):
        self.app_paused = bool(paused)
        self._sync_anim_timers()

    def _emit_updated(self, fkey):
        if callable(self.on_frame_updated):
            self.on_frame_updated(fkey)

    def _stop_face_anim(self, fkey):
        info = self.faces[fkey]
        ev = info.get("anim_event")
        if ev is not None:
            try:
                ev.cancel()
            except Exception:
                pass
            info["anim_event"] = None

    def _sync_anim_timers(self):
        paused = self.is_effectively_paused()
        for fkey in SKIN_FACE_ORDER:
            info = self.faces[fkey]
            if info["media_type"] == "anim" and len(info["frames"]) > 1:
                self._stop_face_anim(fkey)
                if not paused:
                    delay = info["frames"][info["frame_idx"]][1]
                    info["anim_event"] = Clock.schedule_once(
                        lambda _dt, k=fkey: self._advance_anim_frame(k), delay
                    )

    def _advance_anim_frame(self, fkey):
        info = self.faces[fkey]
        info["anim_event"] = None
        if self.is_effectively_paused() or info["media_type"] != "anim" or len(info["frames"]) <= 1:
            return
        info["frame_idx"] = (info["frame_idx"] + 1) % len(info["frames"])
        tex, delay = info["frames"][info["frame_idx"]]
        info["texture"] = tex
        self._emit_updated(fkey)
        info["anim_event"] = Clock.schedule_once(
            lambda _dt, k=fkey: self._advance_anim_frame(k), delay
        )

    def _pil_to_texture(self, pil_img, target_size):
        im = pil_img
        if im.mode != "RGBA":
            im = im.convert("RGBA")
        w, h = im.size
        if w <= 0 or h <= 0:
            return None, False
        if self.crop_mode == "crop" and w != h:
            side = min(w, h)
            left = (w - side) // 2
            top = (h - side) // 2
            im = im.crop((left, top, left + side, top + side))
        resample = getattr(PILImage, "Resampling", PILImage).LANCZOS
        if im.size != (target_size, target_size):
            im = im.resize((target_size, target_size), resample)
        # Detect real transparency (alpha < 250)
        alpha_band = im.getchannel("A")
        extrema = alpha_band.getextrema()
        has_alpha = bool(extrema and extrema[0] < 250)

        tex = Texture.create(size=(target_size, target_size), colorfmt="rgba")
        tex.blit_buffer(im.tobytes(), colorfmt="rgba", bufferfmt="ubyte")
        tex.min_filter = "linear"
        tex.mag_filter = "linear"
        return tex, has_alpha

    def load_face_file(self, fkey, path):
        if not path or not os.path.exists(path):
            self.clear_face(fkey)
            return False, "File not found."

        ext = os.path.splitext(path)[1].lower()
        if ext not in SKIN_IMAGE_EXTS:
            return False, f"Unsupported image format ({ext}). Video files are not supported in v{APP_VERSION}."

        self._stop_face_anim(fkey)
        info = self.faces[fkey]

        if HAS_PILLOW:
            try:
                with PILImage.open(path) as img:
                    n_frames = getattr(img, "n_frames", 1)
                    is_anim = (ext in ANIM_IMAGE_EXTS) and (n_frames > 1)
                    if is_anim:
                        frames = []
                        any_alpha = False
                        count = min(int(n_frames), self.MAX_ANIM_FRAMES)
                        for idx, frame in enumerate(PILImageSequence.Iterator(img)):
                            if idx >= count:
                                break
                            delay_ms = frame.info.get("duration", img.info.get("duration", 90))
                            try:
                                delay_s = max(0.025, float(delay_ms) / 1000.0)
                            except Exception:
                                delay_s = 0.09
                            tex, alpha = self._pil_to_texture(frame.copy(), self.anim_res)
                            if tex is not None:
                                frames.append((tex, delay_s))
                                any_alpha = any_alpha or alpha
                        if not frames:
                            self.clear_face(fkey)
                            return False, "Could not decode animated image frames."
                        info["path"] = path
                        info["media_type"] = "anim"
                        info["frames"] = frames
                        info["frame_idx"] = 0
                        info["texture"] = frames[0][0]
                        info["has_alpha"] = any_alpha
                        info["version"] += 1
                        self._emit_updated(fkey)
                        self._sync_anim_timers()
                        return True, f"Loaded animated image ({len(frames)} frames)"

                    # Static image (with EXIF phone camera orientation correction)
                    try:
                        img = PILImageOps.exif_transpose(img)
                    except Exception:
                        pass
                    tex, has_alpha = self._pil_to_texture(img, self.static_res)
                    if tex is None:
                        self.clear_face(fkey)
                        return False, "Could not prepare image texture."
                    info["path"] = path
                    info["media_type"] = "image"
                    info["frames"] = []
                    info["frame_idx"] = 0
                    info["texture"] = tex
                    info["has_alpha"] = has_alpha
                    info["version"] += 1
                    self._emit_updated(fkey)
                    return True, "Loaded static image"
            except Exception as exc:
                # Try Kivy CoreImage fallback (useful for .dds or special formats)
                try:
                    ci = CoreImage(path)
                    if ci.texture is not None:
                        info["path"] = path
                        info["media_type"] = "image"
                        info["frames"] = []
                        info["frame_idx"] = 0
                        info["texture"] = ci.texture
                        info["has_alpha"] = True
                        info["version"] += 1
                        self._emit_updated(fkey)
                        return True, "Loaded image (Kivy native)"
                except Exception:
                    pass
                self.clear_face(fkey)
                return False, str(exc)

        # Fallback when Pillow is not installed (Kivy native CoreImage)
        try:
            ci = CoreImage(path)
            if ci.texture is None:
                self.clear_face(fkey)
                return False, "Kivy could not decode image (install Pillow for full format support)."
            info["path"] = path
            info["media_type"] = "image"
            info["frames"] = []
            info["frame_idx"] = 0
            info["texture"] = ci.texture
            info["has_alpha"] = True
            info["version"] += 1
            self._emit_updated(fkey)
            return True, "Loaded image (Kivy native)"
        except Exception as exc:
            self.clear_face(fkey)
            return False, str(exc)

    def clear_face(self, fkey):
        self._stop_face_anim(fkey)
        info = self.faces[fkey]
        info["path"] = ""
        info["media_type"] = "none"
        info["texture"] = None
        info["frames"] = []
        info["frame_idx"] = 0
        info["has_alpha"] = False
        info["version"] += 1
        self._emit_updated(fkey)

    def clear_all(self):
        for fkey in SKIN_FACE_ORDER:
            self.clear_face(fkey)

    def shutdown(self):
        for fkey in SKIN_FACE_ORDER:
            self._stop_face_anim(fkey)

    def reload_all(self):
        for fkey in SKIN_FACE_ORDER:
            p = self.faces[fkey]["path"]
            if p:
                self.load_face_file(fkey, p)

    def load_from_folder(self, folder):
        cfg_path = os.path.join(folder, "skin_config.json")
        if os.path.exists(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                self.global_gaps = cfg.get("global_gaps", self.global_gaps)
                self.crop_mode = cfg.get("crop_mode", self.crop_mode)
                for fkey, fdata in cfg.get("faces", {}).items():
                    if fkey in self.faces:
                        self.faces[fkey]["mode"] = fdata.get("mode", "Picture Cube")
                        self.faces[fkey]["gaps"] = fdata.get("gaps", "inherit")
            except Exception:
                pass

        files = {}
        try:
            for fn in os.listdir(folder):
                stem, ext = os.path.splitext(fn)
                if ext.lower() in SKIN_IMAGE_EXTS:
                    files[stem.lower()] = os.path.join(folder, fn)
        except Exception:
            pass

        loaded, missing = [], []
        for fkey in SKIN_FACE_ORDER:
            name_low = FACE_DEFS[fkey]["label"].lower()
            if name_low in files:
                ok, _ = self.load_face_file(fkey, files[name_low])
                (loaded if ok else missing).append(FACE_DEFS[fkey]["label"])
            else:
                self.clear_face(fkey)
                missing.append(FACE_DEFS[fkey]["label"])
        return loaded, missing

    def save_to_folder(self, folder):
        saved_faces = []
        try:
            os.makedirs(folder, exist_ok=True)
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


# ==============================================================================
# SECTION 5: cube_renderer (Kivy OpenGL ES 2.0 GPU 3D Cube Viewport)
# ==============================================================================

class Cube3DWidget(Widget):
    """Hardware-accelerated Kivy Canvas/Mesh 3D Cube Viewport for Android & Desktop."""

    def __init__(self, on_press=None, on_drag=None, on_release=None, **kwargs):
        super().__init__(**kwargs)
        self.on_press_cb = on_press
        self.on_drag_cb = on_drag
        self.on_release_cb = on_release
        self._active_touch_uid = None
        self._text_tex_cache = {}

        # Render state supplied by RubiksCubeBasicApp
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

        self.bg_hex = "#1F2230"
        self.fg_hex = "#E6EAF2"
        self.pip_bg_hex = "#161822"
        self.border_hex = "#3A4058"

        self.bind(pos=self._on_geom_change, size=self._on_geom_change)

    def _on_geom_change(self, *_args):
        self.redraw()

    @staticmethod
    def main_center_x_rel(width, show_ref_cube=True):
        return width * (0.43 if show_ref_cube else 0.50)

    def _get_text_texture(self, text, font_px, color_hex, bold=True):
        key = (text, int(font_px), color_hex, bool(bold))
        tex = self._text_tex_cache.get(key)
        if tex is None:
            lbl = CoreLabel(text=text, font_size=max(8, int(font_px)), bold=bold, color=hex_to_rgba(color_hex))
            lbl.refresh()
            tex = lbl.texture
            if len(self._text_tex_cache) > 160:
                self._text_tex_cache.clear()
            self._text_tex_cache[key] = tex
        return tex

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
        self.show_ref_cube = show_ref_cube
        self.redraw()

    # --- Touch / Mouse Events ---
    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        if getattr(touch, "button", "left") not in ("left", None):
            return super().on_touch_down(touch)
        if self._active_touch_uid is not None:
            return True
        self._active_touch_uid = touch.uid
        touch.grab(self)
        lx = float(touch.x - self.x)
        ly = float(touch.y - self.y)
        if callable(self.on_press_cb):
            self.on_press_cb(lx, ly, max(1.0, float(self.width)))
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self or touch.uid != self._active_touch_uid:
            return super().on_touch_move(touch)
        lx = float(touch.x - self.x)
        ly = float(touch.y - self.y)
        if callable(self.on_drag_cb):
            self.on_drag_cb(lx, ly)
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self or touch.uid != self._active_touch_uid:
            return super().on_touch_up(touch)
        touch.ungrab(self)
        self._active_touch_uid = None
        if callable(self.on_release_cb):
            self.on_release_cb()
        return True

    # --- 3D Projection & Drawing (Kivy bottom-left Y-up coordinates) ---
    @staticmethod
    def _project_pt(pt3, cx, cy, scale, is_persp):
        if is_persp:
            cam_dist = 8.5
            persp = cam_dist / (cam_dist - pt3[2])
            return cx + pt3[0] * scale * persp, cy + pt3[1] * scale * persp
        return cx + pt3[0] * scale, cy + pt3[1] * scale

    def _draw_quad_solid(self, pts, rgba):
        Color(*rgba)
        verts = [
            pts[0][0], pts[0][1], 0.0, 0.0,
            pts[1][0], pts[1][1], 0.0, 1.0,
            pts[2][0], pts[2][1], 1.0, 1.0,
            pts[3][0], pts[3][1], 1.0, 0.0,
        ]
        Mesh(vertices=verts, indices=[0, 1, 2, 0, 2, 3], mode="triangles")

    def _draw_quad_textured(self, pts, uvs, texture):
        Color(1.0, 1.0, 1.0, 1.0)
        verts = [
            pts[0][0], pts[0][1], uvs[0][0], uvs[0][1],
            pts[1][0], pts[1][1], uvs[1][0], uvs[1][1],
            pts[2][0], pts[2][1], uvs[2][0], uvs[2][1],
            pts[3][0], pts[3][1], uvs[3][0], uvs[3][1],
        ]
        Mesh(vertices=verts, indices=[0, 1, 2, 0, 2, 3], mode="triangles", texture=texture)

    def _draw_cube(self, cube_state, rot_mat, cx, cy, scale, front_face, top_face,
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
                    if vec_dot(fn_cam, to_cam) <= 0.0:
                        continue
                    depth_key = -(to_cam[0] ** 2 + to_cam[1] ** 2 + to_cam[2] ** 2)
                else:
                    if fn_cam[2] <= 0.0:
                        continue
                    depth_key = fc_cam[2]

                seamless = (
                    use_skins
                    and st is not None
                    and self.skins is not None
                    and self.skins.face_is_seamless(st["orig_face"])
                )

                base_pts = None
                if not (seamless and stickers_only):
                    base_pts = [
                        self._project_pt(
                            (
                                fc_cam[0] + fu_cam[0] * (su * half_cubie) + fv_cam[0] * (sv * half_cubie),
                                fc_cam[1] + fu_cam[1] * (su * half_cubie) + fv_cam[1] * (sv * half_cubie),
                                fc_cam[2] + fu_cam[2] * (su * half_cubie) + fv_cam[2] * (sv * half_cubie),
                            ),
                            cx, cy, scale, is_persp,
                        )
                        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ]

                sticker_info = None
                if st is not None:
                    pad = 0.0 if seamless else (half_cubie * 0.13)
                    s_half = half_cubie - pad
                    sc_cam = (
                        fc_cam[0] + fn_cam[0] * 0.004,
                        fc_cam[1] + fn_cam[1] * 0.004,
                        fc_cam[2] + fn_cam[2] * 0.004,
                    )
                    s_pts = [
                        self._project_pt(
                            (
                                sc_cam[0] + fu_cam[0] * (su * s_half) + fv_cam[0] * (sv * s_half),
                                sc_cam[1] + fu_cam[1] * (su * s_half) + fv_cam[1] * (sv * s_half),
                                sc_cam[2] + fu_cam[2] * (su * s_half) + fv_cam[2] * (sv * s_half),
                            ),
                            cx, cy, scale, is_persp,
                        )
                        for su, sv in ((-1, 1), (-1, -1), (1, -1), (1, 1))
                    ]

                    rot_k = st["rot_steps"] % 4
                    tile_uvs = uv_corners[rot_k:] + uv_corners[:rot_k]

                    lpos = None
                    if st["letter"] and self.show_letters:
                        lpos_cam = sc_cam
                        if self.show_labels and not is_moving:
                            if norm == v_F:
                                lpos_cam = mat_vec(
                                    rot_mat,
                                    vec_add(vec_add(c_pos, vec_scale(norm, half_cubie + 0.004)), vec_scale(v_U, -0.56)),
                                )
                            elif norm == v_U:
                                lpos_cam = mat_vec(
                                    rot_mat,
                                    vec_add(vec_add(c_pos, vec_scale(norm, half_cubie + 0.004)), vec_scale(v_F, -0.56)),
                                )
                        lpos = self._project_pt(lpos_cam, cx, cy, scale, is_persp)

                    sticker_info = {
                        "pts": s_pts,
                        "color": st["color"],
                        "orig_face": st["orig_face"],
                        "col": st["col"],
                        "row": st["row"],
                        "tile_uvs": tile_uvs,
                        "seamless": seamless,
                        "letter": st["letter"],
                        "lpos": lpos,
                    }

                draw_items.append((depth_key, base_pts, sticker_info))

        draw_items.sort(key=lambda it: it[0])

        body_rgba = hex_to_rgba("#11111B")
        outline_rgba = hex_to_rgba("#181926")
        letters = []

        for _d, base_pts, st in draw_items:
            if base_pts is not None:
                self._draw_quad_solid(base_pts, body_rgba)

            if st is not None:
                orig_f = st["orig_face"]
                has_tex = use_skins and self.skins is not None and self.skins.has_face_skin(orig_f)
                has_alpha = has_tex and self.skins.faces[orig_f]["has_alpha"]

                if (not has_tex) or has_alpha:
                    self._draw_quad_solid(st["pts"], hex_to_rgba(st["color"]))

                if has_tex:
                    tex = self.skins.get_face_texture(orig_f)
                    if tex is not None:
                        is_repeat = self.skins.faces[orig_f]["mode"] == "Repeat Sticker" or n == 1
                        if is_repeat:
                            uvs = st["tile_uvs"]
                        else:
                            col, row = st["col"], st["row"]
                            uvs = [((col + u) / n, (row + v) / n) for (u, v) in st["tile_uvs"]]
                        self._draw_quad_textured(st["pts"], uvs, tex)

                if not st["seamless"]:
                    Color(*outline_rgba)
                    p = st["pts"]
                    Line(
                        points=[p[0][0], p[0][1], p[1][0], p[1][1], p[2][0], p[2][1], p[3][0], p[3][1]],
                        close=True,
                        width=1.0,
                    )

                if st["letter"] and st["lpos"] is not None:
                    letters.append((st["lpos"][0], st["lpos"][1], st["letter"]))

        return letters

    def _draw_shadow_text(self, x, y, text, font_px, fill_hex="#FFFFFF"):
        tex_sh = self._get_text_texture(text, font_px, "#000000", bold=True)
        tex_fg = self._get_text_texture(text, font_px, fill_hex, bold=True)
        tw, th = tex_fg.size
        rx = x - tw / 2.0
        ry = y - th / 2.0
        Color(1, 1, 1, 1)
        Rectangle(texture=tex_sh, pos=(rx + 1.0, ry - 1.0), size=(tw, th))
        Rectangle(texture=tex_fg, pos=(rx, ry), size=(tw, th))

    def _draw_face_badge(self, x, y, text, font_px, fg_hex, border_hex, pad_x=6.0, pad_y=2.5, border_w=1.4):
        tex = self._get_text_texture(text, font_px, fg_hex, bold=True)
        tw, th = tex.size
        bw = tw + 2.0 * pad_x
        bh = th + 2.0 * pad_y
        bx = x - bw / 2.0
        by = y - bh / 2.0
        Color(*hex_to_rgba("#11111B", 0.92))
        RoundedRectangle(pos=(bx, by), size=(bw, bh), radius=[dp(3)])
        Color(*hex_to_rgba(border_hex, 1.0))
        Line(rounded_rectangle=(bx, by, bw, bh, dp(3)), width=border_w)
        Color(1, 1, 1, 1)
        Rectangle(texture=tex, pos=(x - tw / 2.0, y - th / 2.0), size=(tw, th))

    def _draw_front_top_badges(self, rot_mat, front_face, top_face, cx, cy, scale, is_persp):
        v_F = FACE_DEFS[front_face]["normal"]
        v_U = FACE_DEFS[top_face]["normal"]
        compact = scale < 68.0
        badge_px = max(9, min(17, int(scale * (0.145 if compact else 0.135))))
        pad_x, pad_y = (dp(4), dp(1.5)) if compact else (dp(6), dp(2.5))
        cam_pos = (0.0, 0.0, 8.5)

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
                    bx, by, text_lbl, badge_px,
                    fg_hex=accent, border_hex=accent,
                    pad_x=pad_x, pad_y=pad_y, border_w=1.0 if compact else 1.4,
                )

    def redraw(self):
        self.canvas.clear()
        if self.main_cube is None or self.ref_cube is None:
            return
        w, h = float(self.width), float(self.height)
        if w < 24 or h < 24:
            return

        x0_w, y0_w = float(self.x), float(self.y)
        is_persp = (self.projection == "persp")
        base_factor = (0.31 if not is_persp else 0.285) * ZOOM_MULT

        show_pip = self.show_ref_cube and w >= dp(230) and h >= dp(155)
        main_cx = x0_w + self.main_center_x_rel(w, show_pip)
        main_cy = y0_w + h * 0.50
        main_scale = min(w * (0.78 if show_pip else 0.88), h * 0.86) * base_factor

        ref_mat = mat_mul(self.view_base_mat, flat_matrix_for(self.orig_f, self.orig_t))
        pip_box = None
        ref_cx = ref_cy = ref_scale = 0.0
        if show_pip:
            pip_w = max(dp(92), min(dp(140), min(w * 0.30, h * 0.56)))
            pip_h = pip_w * 1.04
            pad = dp(6)
            px1 = x0_w + w - pad
            py1 = y0_w + h - pad
            px0 = px1 - pip_w
            py0 = py1 - pip_h
            pip_box = (px0, py0, pip_w, pip_h)
            title_h = dp(18)
            ref_cx = px0 + pip_w / 2.0
            ref_cy = py0 + (pip_h - title_h) / 2.0
            ref_scale = min(pip_w, pip_h - title_h) * (0.30 if not is_persp else 0.275)

        use_skins = self.skins is not None and self.skins.has_any_skin()

        with self.canvas:
            # Panel background + border
            Color(*hex_to_rgba(self.bg_hex))
            Rectangle(pos=(x0_w, y0_w), size=(w, h))
            Color(*hex_to_rgba(self.border_hex))
            Line(rectangle=(x0_w + 0.5, y0_w + 0.5, w - 1.0, h - 1.0), width=1.0)

            # Main 3D Cube
            main_letters = self._draw_cube(
                self.main_cube, self.rot_matrix, main_cx, main_cy, main_scale,
                self.trans_f, self.trans_t, is_persp, self.anim_state, use_skins,
            )
            letter_px = max(9, int(main_scale * 0.14))
            for lx, ly, letter in main_letters:
                self._draw_shadow_text(lx, ly, letter, letter_px)
            if self.show_labels:
                self._draw_front_top_badges(
                    self.rot_matrix, self.trans_f, self.trans_t,
                    main_cx, main_cy, main_scale, is_persp,
                )

            # Optional Original Position PiP Inset Cube (top-right corner)
            if pip_box is not None:
                px0, py0, pip_w, pip_h = pip_box
                Color(*hex_to_rgba(self.pip_bg_hex, 0.94))
                RoundedRectangle(pos=(px0, py0), size=(pip_w, pip_h), radius=[dp(5)])
                Color(*hex_to_rgba(self.border_hex))
                Line(rounded_rectangle=(px0, py0, pip_w, pip_h, dp(5)), width=1.0)

                ref_letters = self._draw_cube(
                    self.ref_cube, ref_mat, ref_cx, ref_cy, ref_scale,
                    self.orig_f, self.orig_t, is_persp, None, False,
                )
                ref_lpx = max(8, int(ref_scale * 0.16))
                for lx, ly, letter in ref_letters:
                    self._draw_shadow_text(lx, ly, letter, ref_lpx)
                if self.show_labels:
                    self._draw_front_top_badges(
                        ref_mat, self.orig_f, self.orig_t,
                        ref_cx, ref_cy, ref_scale, is_persp,
                    )
                title_tex = self._get_text_texture("Original", max(9, int(dp(10))), self.fg_hex, bold=True)
                tw, th = title_tex.size
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=title_tex,
                    pos=(px0 + (pip_w - tw) / 2.0, py0 + pip_h - th - dp(3)),
                    size=(tw, th),
                )


# ==============================================================================
# SECTION 6: Themed Kivy UI Primitives & Dialog Helpers
# ==============================================================================

def paint_bg(widget, bg_hex, border_hex=None, radius=0, border_w=1.0):
    """Attach a dynamic solid/rounded background + optional border to any Kivy widget.

    Uses a dedicated InstructionGroup inserted at index 0 of canvas.before so it
    never clears Kivy's built-in widget or StencilView/ScrollView instructions.
    """
    widget._bg_hex = bg_hex
    widget._border_hex = border_hex
    widget._bg_radius = radius
    widget._bg_border_w = border_w

    group = getattr(widget, "_bg_instruction_group", None)
    if group is None:
        group = InstructionGroup()
        widget._bg_instruction_group = group
        widget.canvas.before.insert(0, group)

    def _redraw(*_args):
        g = widget._bg_instruction_group
        g.clear()
        w, h = widget.width, widget.height
        if w <= 0 or h <= 0:
            return
        r = min(float(widget._bg_radius or 0), w * 0.5, h * 0.5)
        g.add(Color(*hex_to_rgba(widget._bg_hex)))
        if r > 0:
            g.add(RoundedRectangle(pos=widget.pos, size=widget.size, radius=[r]))
        else:
            g.add(Rectangle(pos=widget.pos, size=widget.size))
        if widget._border_hex:
            g.add(Color(*hex_to_rgba(widget._border_hex)))
            if r > 0:
                g.add(
                    Line(
                        rounded_rectangle=(widget.x, widget.y, w, h, r),
                        width=widget._bg_border_w,
                    )
                )
            else:
                g.add(
                    Line(
                        rectangle=(widget.x, widget.y, w, h),
                        width=widget._bg_border_w,
                    )
                )

    if not getattr(widget, "_has_bg_binding", False):
        widget._redraw_bg = _redraw
        widget.bind(pos=widget._redraw_bg, size=widget._redraw_bg)
        widget._has_bg_binding = True
    widget._redraw_bg()


def make_btn(text, scheme, on_release=None, accent=False, font_size=12, **kwargs):
    bg = scheme["accent"] if accent else scheme["panel"]
    fg = contrast_fg(scheme["accent"]) if accent else scheme["fg"]
    b = Button(
        text=text,
        background_normal="",
        background_down="",
        background_color=hex_to_rgba(bg),
        color=hex_to_rgba(fg),
        font_size=sp(font_size),
        bold=accent or kwargs.pop("bold", False),
        **kwargs,
    )
    b._is_accent_btn = accent
    paint_bg(b, bg, border_hex=scheme["accent"] if accent else scheme["border"], radius=dp(4))
    b.background_color = (0, 0, 0, 0)
    if callable(on_release):
        b.bind(on_release=lambda _inst: on_release())
    return b


def style_btn(btn, scheme, accent=None):
    is_acc = getattr(btn, "_is_accent_btn", False) if accent is None else accent
    btn._is_accent_btn = is_acc
    bg = scheme["accent"] if is_acc else scheme["panel"]
    fg = contrast_fg(scheme["accent"]) if is_acc else scheme["fg"]
    btn.color = hex_to_rgba(fg)
    paint_bg(btn, bg, border_hex=scheme["accent"] if is_acc else scheme["border"], radius=dp(4))
    btn.background_color = (0, 0, 0, 0)


def make_spinner(text, values, scheme, on_text=None, font_size=12, **kwargs):
    spn = Spinner(
        text=text,
        values=values,
        background_normal="",
        background_down="",
        background_color=(0, 0, 0, 0),
        color=hex_to_rgba(scheme["input_fg"]),
        font_size=sp(font_size),
        **kwargs,
    )
    paint_bg(spn, scheme["input_bg"], border_hex=scheme["border"], radius=dp(4))
    if callable(on_text):
        spn.bind(text=lambda _inst, val: on_text(val))
    return spn


def style_spinner(spn, scheme):
    spn.color = hex_to_rgba(scheme["input_fg"])
    paint_bg(spn, scheme["input_bg"], border_hex=scheme["border"], radius=dp(4))


def make_text_input(scheme, multiline=False, readonly=False, font_size=13, mono=False, **kwargs):
    ti = TextInput(
        multiline=multiline,
        readonly=readonly,
        font_size=sp(font_size),
        background_normal="",
        background_active="",
        background_color=hex_to_rgba(scheme["input_bg"]),
        foreground_color=hex_to_rgba(scheme["input_fg"]),
        cursor_color=hex_to_rgba(scheme["accent"]),
        selection_color=hex_to_rgba(scheme["accent"], 0.35),
        padding=[dp(8), dp(6), dp(8), dp(6)],
        **kwargs,
    )
    if mono and os.path.exists("/system/fonts/DroidSansMono.ttf"):
        ti.font_name = "/system/fonts/DroidSansMono.ttf"
    return ti


def style_text_input(ti, scheme):
    ti.background_color = hex_to_rgba(scheme["input_bg"])
    ti.foreground_color = hex_to_rgba(scheme["input_fg"])
    ti.cursor_color = hex_to_rgba(scheme["accent"])
    ti.selection_color = hex_to_rgba(scheme["accent"], 0.35)


def make_wrapped_label(text, scheme, font_size=12, bold=False, accent=False, halign="left", **kwargs):
    col = scheme["accent"] if accent else scheme["fg"]
    lbl = Label(
        text=text,
        color=hex_to_rgba(col),
        font_size=sp(font_size),
        bold=bold,
        halign=halign,
        valign="top",
        size_hint_y=None,
        **kwargs,
    )
    lbl.bind(
        width=lambda inst, val: setattr(inst, "text_size", (max(10, val), None)),
        texture_size=lambda inst, ts: setattr(inst, "height", max(dp(18), ts[1] + dp(4))),
    )
    return lbl


def popup_size_hint(wide_w=0.68, wide_h=0.84, port_w=0.94, port_h=0.86):
    """Return balanced popup proportions for wide desktop/landscape vs narrow portrait screens."""
    if Window.width >= Window.height and Window.width >= dp(760):
        return (wide_w, wide_h)
    return (port_w, port_h)


class SplitDividerWidget(Widget):
    """Draggable vertical pane divider (30/70 to 70/30) with double-tap reset to 50/50."""

    def __init__(self, get_host_cb, on_ratio_cb, on_reset_cb, **kwargs):
        super().__init__(size_hint=(None, 1), width=dp(12), **kwargs)
        self._get_host_cb = get_host_cb
        self._on_ratio_cb = on_ratio_cb
        self._on_reset_cb = on_reset_cb
        self._dragging = False
        self._bg_hex = "#1F2230"
        self._grip_hex = "#475569"
        self._accent_hex = "#60A5FA"
        self._last_ratio = DEFAULT_SPLIT_RATIO
        self.bind(pos=self._redraw, size=self._redraw)

    def apply_scheme(self, sc):
        self._bg_hex = sc["bg"]
        self._grip_hex = sc["border"]
        self._accent_hex = sc["accent"]
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.clear()
        if self.width <= 0 or self.height <= 0:
            return
        with self.canvas:
            Color(*hex_to_rgba(self._bg_hex))
            Rectangle(pos=self.pos, size=self.size)
            cx = self.x + self.width * 0.5
            cy = self.y + self.height * 0.5
            bar_w = dp(3) if self._dragging else dp(2)
            bar_h = min(dp(54), max(dp(24), self.height * 0.14))
            col = self._accent_hex if self._dragging else self._grip_hex
            Color(*hex_to_rgba(col))
            RoundedRectangle(
                pos=(cx - bar_w * 0.5, cy - bar_h * 0.5),
                size=(bar_w, bar_h),
                radius=[bar_w * 0.5],
            )
            # Subtle top/bottom grip dots
            dot = dp(3.5)
            for dy in (-bar_h * 0.5 - dp(8), bar_h * 0.5 + dp(8)):
                RoundedRectangle(
                    pos=(cx - dot * 0.5, cy + dy - dot * 0.5),
                    size=(dot, dot),
                    radius=[dot * 0.5],
                )

    def _ratio_from_x(self, tx):
        host = self._get_host_cb() if callable(self._get_host_cb) else None
        if host is None or host.width <= 0:
            return self._last_ratio
        raw = (tx - host.x) / float(host.width)
        return max(MIN_SPLIT_RATIO, min(MAX_SPLIT_RATIO, raw))

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        if getattr(touch, "is_double_tap", False):
            if callable(self._on_reset_cb):
                self._on_reset_cb()
            return True
        self._dragging = True
        touch.grab(self)
        self._redraw()
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self or not self._dragging:
            return super().on_touch_move(touch)
        ratio = self._ratio_from_x(touch.x)
        self._last_ratio = ratio
        if callable(self._on_ratio_cb):
            self._on_ratio_cb(ratio, False)
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_up(touch)
        touch.ungrab(self)
        self._dragging = False
        ratio = self._ratio_from_x(touch.x)
        self._last_ratio = ratio
        self._redraw()
        if callable(self._on_ratio_cb):
            self._on_ratio_cb(ratio, True)
        return True


def show_message_popup(title, message, scheme):
    content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(12))
    paint_bg(content, scheme["bg"])
    sc = ScrollView()
    lbl = make_wrapped_label(message, scheme, font_size=13)
    sc.add_widget(lbl)
    content.add_widget(sc)

    pop_w, _ = popup_size_hint(wide_w=0.48, port_w=0.90)
    pop = Popup(
        title=title,
        content=content,
        size_hint=(pop_w, None),
        height=min(dp(340), Window.height * 0.55),
        auto_dismiss=True,
        title_color=hex_to_rgba(scheme["fg"]),
    )
    btn = make_btn("OK", scheme, on_release=pop.dismiss, accent=True, size_hint_y=None, height=dp(40))
    content.add_widget(btn)
    pop.open()


def show_confirm_popup(title, message, scheme, on_yes):
    content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(12))
    paint_bg(content, scheme["bg"])
    lbl = make_wrapped_label(message, scheme, font_size=13)
    content.add_widget(lbl)

    pop_w, _ = popup_size_hint(wide_w=0.44, port_w=0.88)
    pop = Popup(
        title=title,
        content=content,
        size_hint=(pop_w, None),
        height=dp(210),
        auto_dismiss=True,
        title_color=hex_to_rgba(scheme["fg"]),
    )
    row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
    row.add_widget(make_btn("Cancel", scheme, on_release=pop.dismiss))

    def _yes():
        pop.dismiss()
        if callable(on_yes):
            on_yes()

    row.add_widget(make_btn("Yes", scheme, on_release=_yes, accent=True))
    content.add_widget(row)
    pop.open()


def open_file_browser_popup(
    title,
    scheme,
    on_selected,
    dirselect=False,
    filters=None,
    start_path=None,
    save_filename=None,
):
    """Android & Windows compatible Kivy File/Folder browser popup."""
    if not start_path or not os.path.isdir(start_path):
        if IS_ANDROID:
            for cand in ("/storage/emulated/0/Download", "/storage/emulated/0/Pictures", "/storage/emulated/0", os.path.expanduser("~")):
                if os.path.isdir(cand):
                    start_path = cand
                    break
        else:
            start_path = os.path.expanduser("~")

    root = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
    paint_bg(root, scheme["bg"])

    path_lbl = Label(
        text=start_path,
        color=hex_to_rgba(scheme["fg"]),
        font_size=sp(11),
        size_hint_y=None,
        height=dp(26),
        shorten=True,
        halign="left",
        valign="middle",
    )
    path_lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
    root.add_widget(path_lbl)

    fc = FileChooserListView(
        path=start_path,
        dirselect=dirselect,
        filters=filters or ["*"],
    )
    fc.bind(path=lambda _i, p: setattr(path_lbl, "text", p))
    root.add_widget(fc)

    name_input = None
    if save_filename is not None:
        nrow = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        nrow.add_widget(Label(text="File:", color=hex_to_rgba(scheme["fg"]), size_hint_x=None, width=dp(44)))
        name_input = make_text_input(scheme, text=save_filename, multiline=False, font_size=12)
        nrow.add_widget(name_input)
        root.add_widget(nrow)

    pop = Popup(
        title=title,
        content=root,
        size_hint=popup_size_hint(wide_w=0.68, wide_h=0.84, port_w=0.95, port_h=0.88),
        title_color=hex_to_rgba(scheme["fg"]),
    )

    def _confirm():
        if save_filename is not None and name_input is not None:
            fn = name_input.text.strip()
            if not fn:
                return
            chosen = os.path.join(fc.path, fn)
            pop.dismiss()
            on_selected(chosen)
            return
        if dirselect:
            chosen = fc.selection[0] if (fc.selection and os.path.isdir(fc.selection[0])) else fc.path
            pop.dismiss()
            on_selected(chosen)
            return
        if fc.selection and os.path.isfile(fc.selection[0]):
            chosen = fc.selection[0]
            pop.dismiss()
            on_selected(chosen)

    if not dirselect and save_filename is None:
        fc.bind(on_submit=lambda _i, sel, _t: _confirm())

    btns = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
    btns.add_widget(make_btn("Up", scheme, on_release=lambda: setattr(fc, "path", os.path.dirname(fc.path) or fc.path), size_hint_x=0.25))
    btns.add_widget(make_btn("Cancel", scheme, on_release=pop.dismiss, size_hint_x=0.35))
    btns.add_widget(make_btn("Select" if save_filename is None else "Save", scheme, on_release=_confirm, accent=True, size_hint_x=0.40))
    root.add_widget(btns)
    pop.open()


# ==============================================================================
# SECTION 7: Mobile-Friendly Popups (Welcome, Help, About, Alg Browser, Skins)
# ==============================================================================

def open_welcome_popup(app):
    sc = app.get_active_scheme()
    root = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(12))
    paint_bg(root, sc["bg"])

    hdr = make_wrapped_label(APP_NAME, sc, font_size=15, bold=True, halign="center")
    sub = make_wrapped_label(
        f"Version {APP_VERSION} — Responsive PC & Android Kivy Edition",
        sc, font_size=11, bold=True, accent=True, halign="center",
    )
    root.add_widget(hdr)
    root.add_widget(sub)

    scroll = ScrollView()
    body = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None, padding=[dp(2), dp(4)])
    body.bind(minimum_height=body.setter("height"))

    intro = make_wrapped_label(
        "Rotate the 3D Rubik's Cube to any of the 24 orientations and translate any algorithm "
        "live into Re-oriented, Swapped L/R, and True Undo / Inverse moves—with a responsive "
        "PC widescreen + Fullscreen layout that adapts automatically to Android portrait & landscape.",
        sc, font_size=12,
    )
    body.add_widget(intro)

    feats = [
        "• PC Widescreen, Fullscreen & Responsive Android Split: Opens at 1280×800 on PC with "
        "F11 / Full button Fullscreen support. In Wide / Landscape mode, drag the center divider "
        "(or use the 30/70–70/30 presets & slider in View) to resize the Cube vs Tabs panes; "
        "double-click/tap the divider to snap back to 50/50. Automatically stacks in Portrait.",
        "• 3D Cube + Pinned Full Playback Bar: Play Original or any of the 5 Translated outputs, "
        "tap any move in the token strip to jump there, step forward/backward, apply Setup Case (Inverse), "
        "Loop, and tune playback speed from 0.25 to 20.0 TPS.",
        "• 629+ Built-In Algorithms & 5-Field Search: Browse Basics, 2-Look & Full 57 OLL, 5 PLL sets, "
        "Roux (2-Look CMLL, LSE & 5 Full CMLL sets), and ZZ (OCLL, EPLL, ZBLL Starter & 5 Full COLL sets), "
        "plus ★ Favorites and your own editable Custom library.",
        "• Expanded Image Cube Skins & 15 UI Themes: Apply static images (.png, .jpg, .bmp, .webp, "
        ".tif, .tga, .ico, .ppm, .pcx, .dds, optional .heic) or animated .gif/.webp skins, switch "
        "among 15 UI themes, and practice on 2x2x2–7x7x7 cubes.",
    ]
    for line in feats:
        card = BoxLayout(orientation="vertical", size_hint_y=None, padding=dp(8))
        paint_bg(card, sc["panel"], border_hex=sc["border"], radius=dp(5))
        lbl = make_wrapped_label(line, sc, font_size=11)
        lbl.bind(height=lambda _i, h, c=card: setattr(c, "height", h + dp(16)))
        card.add_widget(lbl)
        body.add_widget(card)

    scroll.add_widget(body)
    root.add_widget(scroll)

    foot = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
    chk_box = BoxLayout(size_hint_x=0.62, spacing=dp(4))
    chk = CheckBox(active=not bool(app.settings.get("show_welcome", True)), size_hint_x=None, width=dp(32))
    chk_lbl = Label(text="Don't show on startup", color=hex_to_rgba(sc["fg"]), font_size=sp(11), halign="left", valign="middle")
    chk_lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
    chk_box.add_widget(chk)
    chk_box.add_widget(chk_lbl)
    foot.add_widget(chk_box)

    pop = Popup(
        title=f"Welcome — v{APP_VERSION}",
        content=root,
        size_hint=popup_size_hint(wide_w=0.64, wide_h=0.82, port_w=0.94, port_h=0.84),
        title_color=hex_to_rgba(sc["fg"]),
    )

    def _close():
        want_show = not chk.active
        if app.settings.get("show_welcome", True) != want_show:
            app.settings["show_welcome"] = want_show
            app.save_settings()
        pop.dismiss()

    foot.add_widget(make_btn("Get Started", sc, on_release=_close, accent=True, size_hint_x=0.38))
    root.add_widget(foot)
    pop.open()


def open_help_popup(app, initial_tab=0):
    sc = app.get_active_scheme()
    root = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
    paint_bg(root, sc["bg"])

    tabs = [
        ("Controls", load_help_text("controls")),
        ("Notation", load_help_text("notation")),
        ("Translation", load_help_text("translation")),
        ("Library", load_help_text("library_playback")),
        ("Skins", load_help_text("cube_skins")),
        ("Android", load_help_text("android_tips")),
    ]

    tab_grid = GridLayout(cols=3, size_hint_y=None, height=dp(72), spacing=dp(4))
    scroll = ScrollView()
    body_lbl = make_wrapped_label("", sc, font_size=12)
    scroll.add_widget(body_lbl)

    tab_btns = []

    def _select_tab(idx):
        app.last_help_tab = idx
        body_lbl.text = tabs[idx][1]
        scroll.scroll_y = 1.0
        for i, b in enumerate(tab_btns):
            style_btn(b, sc, accent=(i == idx))

    for i, (title, _txt) in enumerate(tabs):
        b = make_btn(title, sc, on_release=lambda idx=i: _select_tab(idx), font_size=11)
        tab_btns.append(b)
        tab_grid.add_widget(b)

    root.add_widget(tab_grid)
    root.add_widget(scroll)

    pop = Popup(
        title=f"All Help — v{APP_VERSION}",
        content=root,
        size_hint=popup_size_hint(wide_w=0.68, wide_h=0.86, port_w=0.95, port_h=0.88),
        title_color=hex_to_rgba(sc["fg"]),
    )
    root.add_widget(make_btn("Close", sc, on_release=pop.dismiss, accent=True, size_hint_y=None, height=dp(40)))
    _select_tab(max(0, min(len(tabs) - 1, int(initial_tab))))
    pop.open()


def open_about_popup(app):
    sc = app.get_active_scheme()
    root = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(12))
    paint_bg(root, sc["bg"])

    scroll = ScrollView()
    box = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
    box.bind(minimum_height=box.setter("height"))

    box.add_widget(make_wrapped_label(APP_NAME, sc, font_size=14, bold=True, halign="center"))
    box.add_widget(make_wrapped_label(f"Version {APP_VERSION} (Kivy OpenGL ES 2.0)", sc, font_size=12, bold=True, accent=True, halign="center"))
    box.add_widget(make_wrapped_label("Prompted by: GeeBee_29\nCoded by: Gemini 4 Neon / Claude", sc, font_size=11, halign="center"))

    credits_text = (
        "Algorithm Library Credits (629+ Cases):\n"
        "• Basics: Standard Speedcubing, CFOP & Petrus Fundamentals\n"
        "• OLL (2-Look & Full 57): Speedsolving.com Wiki & Community\n"
        "• PLL (21 Cases — 5 Sets): AI Searched, J Perm, CubeHead, CubeSkills, Yiheng Wang\n"
        "• Roux (2-Look, LSE & Full 42 CMLL — 5 Sets): Kian Mansour, Sean Patrick Villanueva, "
        "Alexander Lau, CriticalCubing, Gilles Roux\n"
        "• ZZ (OCLL, EPLL & Full 40 COLL — 5 Sets): Phil Yu (asmallkitten), Zbigniew Zborowski, "
        "Conrad Rider, Tao Yu, J Perm / CubeSkills\n"
        "• ZBLL Starter Subset: Jabari Nuruddin, Tao Yu & Justin Taylor, SpeedCubeDB"
    )
    box.add_widget(make_wrapped_label(credits_text, sc, font_size=11))

    heif_str = "Enabled" if HAS_HEIF else "Optional (not installed)"
    env_text = (
        f"Platform: {KIVY_PLATFORM}  •  Python {platform.python_version()}\n"
        f"Kivy: {KIVY_VERSION}  •  Pillow: {PILLOW_VERSION}  •  HEIF: {heif_str}\n"
        f"Image Skins Supported: {len(SKIN_IMAGE_EXTS)} formats (no video skins)"
    )
    box.add_widget(make_wrapped_label(env_text, sc, font_size=11, halign="center"))

    scroll.add_widget(box)
    root.add_widget(scroll)

    pop = Popup(
        title=f"About — v{APP_VERSION}",
        content=root,
        size_hint=popup_size_hint(wide_w=0.58, wide_h=0.78, port_w=0.92, port_h=0.78),
        title_color=hex_to_rgba(sc["fg"]),
    )
    root.add_widget(make_btn("OK", sc, on_release=pop.dismiss, accent=True, size_hint_y=None, height=dp(40)))
    pop.open()


def open_algorithm_browser_popup(app):
    """Touch-friendly Popup Algorithm Browser with 5 simultaneous filters, ★ Favorites & 629+ cases."""
    sc = app.get_active_scheme()
    root = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(8))
    paint_bg(root, sc["bg"])

    # Build catalog once for this dialog
    puz = app.puzzle
    catalog = []

    for idx, item in enumerate(app.custom_algs):
        catalog.append({
            "tab": "custom", "sub1": "Custom", "sub2": "Custom",
            "name": item["name"], "category": "Custom", "cuber": "User",
            "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
            "fav_key": app.alg_favorite_key("custom", item["name"], item["alg"]),
            "kind": "custom", "args": (idx,),
        })

    for item in BUILTIN_BASICS:
        catalog.append({
            "tab": "basics", "sub1": "Built-in Basics", "sub2": "Built-in Basics",
            "name": item["name"], "category": "Basics", "cuber": "Standard",
            "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
            "fav_key": app.alg_favorite_key("locked", "Basics", item["name"]),
            "kind": "locked", "args": ("Basics", item["name"], item["alg"]),
        })
    for idx, item in enumerate(app.user_basics):
        catalog.append({
            "tab": "basics", "sub1": "User Basics", "sub2": "User Basics",
            "name": item["name"], "category": "Basics", "cuber": "User",
            "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
            "fav_key": app.alg_favorite_key("user_basic", item["name"], item["alg"]),
            "kind": "user_basic", "args": (idx,),
        })

    for item in TWOLOOK_OLL:
        catalog.append({
            "tab": "oll", "sub1": "2-Look OLL (10)", "sub2": "2-Look OLL",
            "name": item["name"], "category": "OLL • 2-Look", "cuber": "Standard",
            "alg": item["alg"], "moves": count_alg_moves(item["alg"], puz),
            "fav_key": app.alg_favorite_key("locked", "OLL", item["name"]),
            "kind": "locked", "args": ("OLL", item["name"], item["alg"]),
            "is_2look": True,
        })
    for grp_name, cases in OLL_GROUPS:
        for cname, calg in cases:
            catalog.append({
                "tab": "oll", "sub1": grp_name, "sub2": grp_name,
                "name": cname, "category": f"OLL • {grp_name}", "cuber": "Standard",
                "alg": calg, "moves": count_alg_moves(calg, puz),
                "fav_key": app.alg_favorite_key("locked", "OLL", cname),
                "kind": "locked", "args": ("OLL", cname, calg),
            })

    for set_name, alg_list in PLL_SETS.items():
        cat_arg = f"PLL ({set_name})"
        for pname, palg in alg_list:
            catalog.append({
                "tab": "pll", "sub1": set_name, "sub2": set_name,
                "name": pname, "category": "PLL", "cuber": set_name,
                "alg": palg, "moves": count_alg_moves(palg, puz),
                "fav_key": app.alg_favorite_key("locked", cat_arg, pname),
                "kind": "locked", "args": (cat_arg, pname, palg),
            })

    for cname, calg in ROUX_TWOLOOK_CMLL:
        catalog.append({
            "tab": "roux", "sub1": "2-Look CMLL (9)", "sub2": "2-Look CMLL",
            "name": cname, "category": "Roux • 2-Look CMLL", "cuber": "Standard",
            "alg": calg, "moves": count_alg_moves(calg, puz),
            "fav_key": app.alg_favorite_key("locked", "Roux 2-Look CMLL", cname),
            "kind": "locked", "args": ("Roux 2-Look CMLL", cname, calg),
        })
    for cname, calg in ROUX_LSE_ESSENTIALS:
        catalog.append({
            "tab": "roux", "sub1": "LSE Essentials (10)", "sub2": "LSE Essentials",
            "name": cname, "category": "Roux • LSE", "cuber": "Standard",
            "alg": calg, "moves": count_alg_moves(calg, puz),
            "fav_key": app.alg_favorite_key("locked", "Roux LSE", cname),
            "kind": "locked", "args": ("Roux LSE", cname, calg),
        })
    for cuber_name, shape_groups in ROUX_CMLL_SETS.items():
        cat_arg = f"CMLL ({cuber_name})"
        for grp_name, cases in shape_groups:
            for cname, calg in cases:
                catalog.append({
                    "tab": "roux", "sub1": f"CMLL — {cuber_name}", "sub2": grp_name,
                    "name": cname, "category": f"Roux CMLL • {grp_name}", "cuber": cuber_name,
                    "alg": calg, "moves": count_alg_moves(calg, puz),
                    "fav_key": app.alg_favorite_key("locked", cat_arg, cname),
                    "kind": "locked", "args": (cat_arg, cname, calg),
                    "is_full_cmll": True,
                })

    for cname, calg in ZZ_OCLL:
        catalog.append({
            "tab": "zz", "sub1": "OCLL (7) + EPLL (4)", "sub2": "OCLL",
            "name": cname, "category": "ZZ • OCLL", "cuber": "Standard",
            "alg": calg, "moves": count_alg_moves(calg, puz),
            "fav_key": app.alg_favorite_key("locked", "ZZ OCLL", cname),
            "kind": "locked", "args": ("ZZ OCLL", cname, calg),
        })
    for cname, calg in ZZ_EPLL:
        catalog.append({
            "tab": "zz", "sub1": "OCLL (7) + EPLL (4)", "sub2": "EPLL",
            "name": cname, "category": "ZZ • EPLL", "cuber": "Standard",
            "alg": calg, "moves": count_alg_moves(calg, puz),
            "fav_key": app.alg_favorite_key("locked", "ZZ EPLL", cname),
            "kind": "locked", "args": ("ZZ EPLL", cname, calg),
        })
    for grp_name, cases in ZZ_ZBLL_STARTER:
        for cname, calg in cases:
            catalog.append({
                "tab": "zz", "sub1": "ZBLL Starter (20)", "sub2": grp_name,
                "name": cname, "category": f"ZZ ZBLL • {grp_name}", "cuber": "ZBLL Starter",
                "alg": calg, "moves": count_alg_moves(calg, puz),
                "fav_key": app.alg_favorite_key("locked", "ZZ ZBLL Starter", cname),
                "kind": "locked", "args": ("ZZ ZBLL Starter", cname, calg),
            })
    for cuber_name, shape_groups in ZZ_COLL_SETS.items():
        cat_arg = f"COLL ({cuber_name})"
        for grp_name, cases in shape_groups:
            for cname, calg in cases:
                catalog.append({
                    "tab": "zz", "sub1": f"COLL — {cuber_name}", "sub2": grp_name,
                    "name": cname, "category": f"ZZ COLL • {grp_name}", "cuber": cuber_name,
                    "alg": calg, "moves": count_alg_moves(calg, puz),
                    "fav_key": app.alg_favorite_key("locked", cat_arg, cname),
                    "kind": "locked", "args": (cat_arg, cname, calg),
                    "is_full_coll": True,
                })

    # 5-Field Search Inputs (2 compact rows for phones)
    f_row1 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
    in_name = make_text_input(sc, hint_text="Name (T Perm, Sune)", font_size=11)
    in_cat = make_text_input(sc, hint_text="Category (OLL, CMLL)", font_size=11)
    in_cuber = make_text_input(sc, hint_text="Cuber (J Perm, Kian)", font_size=11)
    f_row1.add_widget(in_name)
    f_row1.add_widget(in_cat)
    f_row1.add_widget(in_cuber)
    root.add_widget(f_row1)

    f_row2 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
    in_moves = make_text_input(sc, hint_text="Moves (<=12, 10-14)", font_size=11, size_hint_x=0.34)
    in_alg = make_text_input(sc, hint_text="Alg moves (R U R', M2)", font_size=11, size_hint_x=0.46)
    btn_clear = make_btn("Clear", sc, font_size=11, size_hint_x=0.20)
    f_row2.add_widget(in_moves)
    f_row2.add_widget(in_alg)
    f_row2.add_widget(btn_clear)
    root.add_widget(f_row2)

    # Category Tab Row
    tab_defs = [
        ("favorites", "★ Favs"),
        ("custom", "Custom"),
        ("basics", "Basics"),
        ("oll", "OLL"),
        ("pll", "PLL"),
        ("roux", "Roux"),
        ("zz", "ZZ"),
    ]
    state = {"tab": "favorites" if app.favorites else "basics", "sub1": "", "sub2": ""}
    tab_row = GridLayout(cols=7, size_hint_y=None, height=dp(34), spacing=dp(3))
    tab_btns = {}

    # Sub-filter row (Spinner 1, Spinner 2, Count, + Add button)
    sub_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
    sub_spn1 = make_spinner("All", ["All"], sc, font_size=11, size_hint_x=0.48)
    sub_spn2 = make_spinner("All", ["All"], sc, font_size=11, size_hint_x=0.30)
    count_lbl = Label(text="0", color=hex_to_rgba(sc["fg"]), font_size=sp(11), size_hint_x=0.22)
    sub_row.add_widget(sub_spn1)
    sub_row.add_widget(sub_spn2)
    sub_row.add_widget(count_lbl)

    scroll = ScrollView()
    results_box = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None, padding=[0, dp(2)])
    results_box.bind(minimum_height=results_box.setter("height"))
    scroll.add_widget(results_box)

    pop = Popup(
        title="Algorithm Browser (629+ Cases)",
        content=root,
        size_hint=popup_size_hint(wide_w=0.76, wide_h=0.88, port_w=0.96, port_h=0.92),
        title_color=hex_to_rgba(sc["fg"]),
    )

    def _field_match(val, q):
        ql = q.strip().lower()
        if not ql:
            return True
        vl = val.lower()
        return all(tok in vl for tok in ql.split())

    def _has_search():
        return any(f.text.strip() for f in (in_name, in_cat, in_cuber, in_moves, in_alg))

    def _populate_sub2():
        t = state["tab"]
        s1 = sub_spn1.text
        if t == "roux" and s1.startswith("CMLL"):
            first_c = next(iter(ROUX_CMLL_SETS.values()), [])
            vals = ["All Shapes"] + [g for g, _ in first_c]
            sub_spn2.values = vals
            sub_spn2.text = vals[0]
            sub_spn2.disabled = False
        elif t == "zz" and s1.startswith("COLL"):
            first_c = next(iter(ZZ_COLL_SETS.values()), [])
            vals = ["All Sets"] + [g for g, _ in first_c]
            sub_spn2.values = vals
            sub_spn2.text = vals[0]
            sub_spn2.disabled = False
        elif t == "zz" and s1 == "ZBLL Starter (20)":
            vals = ["All Sets"] + [g for g, _ in ZZ_ZBLL_STARTER]
            sub_spn2.values = vals
            sub_spn2.text = vals[0]
            sub_spn2.disabled = False
        else:
            sub_spn2.values = ["—"]
            sub_spn2.text = "—"
            sub_spn2.disabled = True

    def _populate_sub1():
        t = state["tab"]
        if t == "oll":
            vals = ["All 57 OLL", "2-Look OLL (10)"] + [g for g, _ in OLL_GROUPS]
            sub_spn1.values = vals
            sub_spn1.text = vals[0]
            sub_spn1.disabled = False
        elif t == "pll":
            vals = ["All 5 Sets"] + list(PLL_SETS.keys())
            sub_spn1.values = vals
            sub_spn1.text = vals[0]
            sub_spn1.disabled = False
        elif t == "roux":
            vals = ["2-Look CMLL (9)", "LSE Essentials (10)", "CMLL — All 5"] + [
                f"CMLL — {c}" for c in ROUX_CMLL_SETS.keys()
            ]
            sub_spn1.values = vals
            sub_spn1.text = vals[0]
            sub_spn1.disabled = False
        elif t == "zz":
            vals = ["OCLL (7) + EPLL (4)", "ZBLL Starter (20)", "COLL — All 5"] + [
                f"COLL — {c}" for c in ZZ_COLL_SETS.keys()
            ]
            sub_spn1.values = vals
            sub_spn1.text = vals[0]
            sub_spn1.disabled = False
        else:
            sub_spn1.values = ["All"]
            sub_spn1.text = "All"
            sub_spn1.disabled = True
        _populate_sub2()

    def _get_rows():
        qn, qc, qcb, qm, qa = (
            in_name.text.strip(),
            in_cat.text.strip(),
            in_cuber.text.strip(),
            in_moves.text.strip(),
            in_alg.text.strip(),
        )
        if any((qn, qc, qcb, qm, qa)):
            seen = set()
            out = []
            for e in catalog:
                if e.get("is_2look"):
                    continue
                if qn and not _field_match(e["name"], qn):
                    continue
                if qc and not _field_match(e["category"], qc):
                    continue
                if qcb and not _field_match(e["cuber"], qcb):
                    continue
                if qm and not matches_move_filter(e["moves"], qm):
                    continue
                if qa and not _field_match(e["alg"], qa):
                    continue
                sig = (e["kind"], e["args"])
                if sig not in seen:
                    seen.add(sig)
                    out.append(e)
            out.sort(key=lambda e: (0 if e["fav_key"] in app.favorites else 1, e["name"].lower()))
            return out

        t = state["tab"]
        if t == "favorites":
            seen = set()
            out = []
            for e in catalog:
                if e.get("is_2look"):
                    continue
                if e["fav_key"] in app.favorites and e["fav_key"] not in seen:
                    seen.add(e["fav_key"])
                    out.append(e)
            return out
        if t in ("custom", "basics"):
            return [e for e in catalog if e["tab"] == t]

        s1 = sub_spn1.text
        s2 = sub_spn2.text
        if t == "oll":
            if s1 == "All 57 OLL":
                return [e for e in catalog if e["tab"] == "oll" and not e.get("is_2look")]
            return [e for e in catalog if e["tab"] == "oll" and e["sub1"] == s1]
        if t == "pll":
            if s1 == "All 5 Sets":
                return sorted([e for e in catalog if e["tab"] == "pll"], key=lambda e: (e["name"].lower(), e["cuber"].lower()))
            return [e for e in catalog if e["tab"] == "pll" and e["sub1"] == s1]
        if t == "roux":
            if s1 == "CMLL — All 5":
                out = [e for e in catalog if e.get("is_full_cmll")]
                if s2 and s2 not in ("All Shapes", "—"):
                    out = [e for e in out if e["sub2"] == s2]
                return sorted(out, key=lambda e: (e["sub2"].lower(), e["name"].lower(), e["cuber"].lower()))
            out = [e for e in catalog if e["tab"] == "roux" and e["sub1"] == s1]
            if s1.startswith("CMLL") and s2 and s2 not in ("All Shapes", "—"):
                out = [e for e in out if e["sub2"] == s2]
            return out
        if t == "zz":
            if s1 == "COLL — All 5":
                out = [e for e in catalog if e.get("is_full_coll")]
                if s2 and s2 not in ("All Sets", "—"):
                    out = [e for e in out if e["sub2"] == s2]
                return sorted(out, key=lambda e: (e["sub2"].lower(), e["name"].lower(), e["cuber"].lower()))
            out = [e for e in catalog if e["tab"] == "zz" and e["sub1"] == s1]
            if (s1.startswith("COLL") or s1 == "ZBLL Starter (20)") and s2 and s2 not in ("All Sets", "—"):
                out = [e for e in out if e["sub2"] == s2]
            return out
        return []

    _refresh_ev = [None]

    def _do_refresh(_dt=0):
        _refresh_ev[0] = None
        rows = _get_rows()
        total = len(rows)
        display_limit = 90
        shown = rows[:display_limit]
        count_lbl.text = f"{total} algs" if total <= display_limit else f"{display_limit}/{total}"

        results_box.clear_widgets()
        if not shown:
            results_box.add_widget(make_wrapped_label("No matching algorithms found.", sc, font_size=12, halign="center"))
            return

        for e in shown:
            is_fav = e["fav_key"] in app.favorites
            row_card = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(4), padding=[dp(6), dp(4)])
            paint_bg(row_card, sc["panel"], border_hex=sc["border"], radius=dp(4))

            star_btn = make_btn("★" if is_fav else "☆", sc, font_size=14, size_hint_x=None, width=dp(36))

            def _toggle_star(entry=e, b=star_btn):
                now_fav = app.toggle_favorite_key(entry["fav_key"])
                b.text = "★" if now_fav else "☆"
                if state["tab"] == "favorites" and not _has_search() and not now_fav:
                    _schedule_refresh()

            star_btn.bind(on_release=lambda _i, fn=_toggle_star: fn())
            row_card.add_widget(star_btn)

            info_btn = Button(
                background_normal="",
                background_down="",
                background_color=(0, 0, 0, 0),
                halign="left",
                valign="middle",
                markup=False,
                color=hex_to_rgba(sc["fg"]),
                font_size=sp(11),
            )
            alg_preview = " / ".join(ln.strip() for ln in e["alg"].splitlines() if ln.strip())
            if len(alg_preview) > 58:
                alg_preview = alg_preview[:55] + "..."
            meta = f"{e['name']}  [{e['category']} • {e['cuber']} • {e['moves']}m]\n{alg_preview}"
            info_btn.text = meta
            info_btn.bind(size=lambda i, s: setattr(i, "text_size", (max(20, s[0] - dp(6)), s[1])))

            def _pick(entry=e):
                pop.dismiss()
                app._select_alg_entry(entry["kind"], *entry["args"])

            info_btn.bind(on_release=lambda _i, fn=_pick: fn())
            row_card.add_widget(info_btn)
            results_box.add_widget(row_card)

        if total > display_limit:
            results_box.add_widget(
                make_wrapped_label(
                    f"Showing first {display_limit} of {total} matches — narrow your search filters above.",
                    sc, font_size=11, halign="center",
                )
            )
        scroll.scroll_y = 1.0

    def _schedule_refresh(*_args):
        if _refresh_ev[0] is not None:
            _refresh_ev[0].cancel()
        _refresh_ev[0] = Clock.schedule_once(_do_refresh, 0.08)

    def _switch_tab(tkey):
        state["tab"] = tkey
        for k, b in tab_btns.items():
            style_btn(b, sc, accent=(k == tkey))
        for f in (in_name, in_cat, in_cuber, in_moves, in_alg):
            f.text = ""
        _populate_sub1()
        _do_refresh()

    for k, lbl in tab_defs:
        b = make_btn(lbl, sc, on_release=lambda key=k: _switch_tab(key), accent=(k == state["tab"]), font_size=10)
        tab_btns[k] = b
        tab_row.add_widget(b)

    def _clear_all_filters(*_args):
        for fld in (in_name, in_cat, in_cuber, in_moves, in_alg):
            fld.text = ""
        _do_refresh()

    btn_clear.bind(on_release=_clear_all_filters)
    for fld in (in_name, in_cat, in_cuber, in_moves, in_alg):
        fld.bind(text=_schedule_refresh)

    sub_spn1.bind(text=lambda _i, _v: (_populate_sub2(), _do_refresh()))
    sub_spn2.bind(text=lambda _i, _v: _do_refresh())

    root.add_widget(tab_row)
    root.add_widget(sub_row)
    root.add_widget(scroll)

    foot = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
    foot.add_widget(
        make_btn("+ Add Custom", sc, on_release=lambda: (pop.dismiss(), app._start_add_mode("Custom")), font_size=11)
    )
    foot.add_widget(
        make_btn("+ Add Basic", sc, on_release=lambda: (pop.dismiss(), app._start_add_mode("Basics")), font_size=11)
    )
    foot.add_widget(make_btn("Close", sc, on_release=pop.dismiss, accent=True, font_size=11))
    root.add_widget(foot)

    _populate_sub1()
    _do_refresh()
    pop.open()


def open_skins_popup(app):
    """Static & Animated Image Cube Skins Manager (expanded image formats, no video)."""
    sc = app.get_active_scheme()
    sm = app.skins
    root = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
    paint_bg(root, sc["bg"])

    scroll = ScrollView()
    box = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None, padding=[0, dp(2)])
    box.bind(minimum_height=box.setter("height"))

    exts_preview = ", ".join(SKIN_IMAGE_EXTS)
    info = make_wrapped_label(
        f"Supported Image Formats ({len(SKIN_IMAGE_EXTS)}): {exts_preview}\n"
        f"Animated: .gif, .webp {'(Pillow Active)' if HAS_PILLOW else '(Install Pillow for full animated GIF/WebP & expanded formats)'}\n"
        "Skin Folders: Name files White, Yellow, Green, Blue, Orange, Red.",
        sc, font_size=10,
    )
    box.add_widget(info)

    # Global options row
    opt1 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
    opt1.add_widget(Label(text="Gaps:", color=hex_to_rgba(sc["fg"]), font_size=sp(11), size_hint_x=0.22))
    gap_spn = make_spinner(
        "Seamless" if sm.global_gaps == "seamless" else "With Gaps",
        ["With Gaps", "Seamless"],
        sc, font_size=11, size_hint_x=0.38,
    )
    crop_spn = make_spinner(
        "Stretch" if sm.crop_mode == "stretch" else "Center-Crop",
        ["Center-Crop", "Stretch"],
        sc, font_size=11, size_hint_x=0.40,
    )
    opt1.add_widget(gap_spn)
    opt1.add_widget(crop_spn)
    box.add_widget(opt1)

    def _apply_global(*_args):
        new_gaps = "seamless" if gap_spn.text == "Seamless" else "gapped"
        new_crop = "stretch" if crop_spn.text == "Stretch" else "crop"
        need_reload = (sm.crop_mode != new_crop)
        sm.global_gaps = new_gaps
        sm.crop_mode = new_crop
        if need_reload:
            sm.reload_all()
        app.on_skins_updated()

    gap_spn.bind(text=_apply_global)
    crop_spn.bind(text=_apply_global)

    # Quick action buttons
    act_grid = GridLayout(cols=2, size_hint_y=None, height=dp(80), spacing=dp(6))
    btn_load_folder = make_btn("Load Skin Folder...", sc, font_size=11)
    btn_save_folder = make_btn("Save Skin Folder...", sc, font_size=11)
    btn_pause_anim = make_btn("Pause Animated", sc, font_size=11)
    btn_clear_all = make_btn("Clear All Skins", sc, font_size=11)
    act_grid.add_widget(btn_load_folder)
    act_grid.add_widget(btn_save_folder)
    act_grid.add_widget(btn_pause_anim)
    act_grid.add_widget(btn_clear_all)
    box.add_widget(act_grid)

    face_lbls = {}
    face_modes = {}
    face_gaps = {}

    def _fmt_face(fkey):
        inf = sm.faces[fkey]
        if not inf["path"]:
            return "(Solid Color)"
        tag = sm.face_media_label(fkey)
        base = os.path.basename(inf["path"])
        return f"{base} [{tag}]" if tag else base

    def _refresh_controls():
        btn_save_folder.disabled = not sm.has_any_skin()
        btn_pause_anim.disabled = not sm.has_any_animated_skin()
        btn_pause_anim.text = "Resume Animated" if sm.user_paused else "Pause Animated"
        gap_spn.text = "Seamless" if sm.global_gaps == "seamless" else "With Gaps"
        crop_spn.text = "Stretch" if sm.crop_mode == "stretch" else "Center-Crop"
        for fk in SKIN_FACE_ORDER:
            face_lbls[fk].text = _fmt_face(fk)
            face_modes[fk].text = sm.faces[fk]["mode"]
            face_gaps[fk].text = sm.faces[fk]["gaps"]

    img_filters = [f"*{ext}" for ext in SKIN_IMAGE_EXTS] + [f"*{ext.upper()}" for ext in SKIN_IMAGE_EXTS]

    def _pick_face(fkey):
        def _on_path(path):
            ok, msg = sm.load_face_file(fkey, path)
            if ok:
                app.on_skins_updated()
                _refresh_controls()
            else:
                show_message_popup("Skin Load Error", f"Could not load image:\n{msg}", sc)

        open_file_browser_popup(
            f"Select Image for {FACE_DEFS[fkey]['name']}",
            sc,
            on_selected=_on_path,
            dirselect=False,
            filters=img_filters,
        )

    for fkey in SKIN_FACE_ORDER:
        card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(80), spacing=dp(4), padding=dp(6))
        paint_bg(card, sc["panel"], border_hex=sc["border"], radius=dp(5))

        r_top = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(4))
        swatch = Widget(size_hint_x=None, width=dp(16))
        paint_bg(swatch, FACE_DEFS[fkey]["color"], border_hex=sc["border"], radius=dp(3))
        r_top.add_widget(swatch)

        name_l = Label(
            text=f"{FACE_DEFS[fkey]['label']} ({fkey}):",
            color=hex_to_rgba(sc["fg"]),
            font_size=sp(11),
            bold=True,
            size_hint_x=None,
            width=dp(82),
            halign="left",
            valign="middle",
        )
        name_l.bind(size=lambda i, s: setattr(i, "text_size", s))
        r_top.add_widget(name_l)

        flbl = Label(
            text=_fmt_face(fkey),
            color=hex_to_rgba(sc["fg"]),
            font_size=sp(10),
            shorten=True,
            halign="left",
            valign="middle",
        )
        flbl.bind(size=lambda i, s: setattr(i, "text_size", s))
        face_lbls[fkey] = flbl
        r_top.add_widget(flbl)

        r_top.add_widget(make_btn("Pick", sc, on_release=lambda k=fkey: _pick_face(k), accent=True, font_size=11, size_hint_x=None, width=dp(54)))
        r_top.add_widget(
            make_btn(
                "Clear",
                sc,
                on_release=lambda k=fkey: (sm.clear_face(k), app.on_skins_updated(), _refresh_controls()),
                font_size=11,
                size_hint_x=None,
                width=dp(52),
            )
        )
        card.add_widget(r_top)

        r_bot = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(6))
        m_spn = make_spinner(sm.faces[fkey]["mode"], ["Picture Cube", "Repeat Sticker"], sc, font_size=11, size_hint_x=0.55)
        g_spn = make_spinner(sm.faces[fkey]["gaps"], ["inherit", "gapped", "seamless"], sc, font_size=11, size_hint_x=0.45)

        def _face_opt_changed(k=fkey, ms=m_spn, gs=g_spn):
            sm.faces[k]["mode"] = ms.text
            sm.faces[k]["gaps"] = gs.text
            app.on_skins_updated()

        m_spn.bind(text=lambda _i, _v, fn=_face_opt_changed: fn())
        g_spn.bind(text=lambda _i, _v, fn=_face_opt_changed: fn())
        face_modes[fkey] = m_spn
        face_gaps[fkey] = g_spn
        r_bot.add_widget(m_spn)
        r_bot.add_widget(g_spn)
        card.add_widget(r_bot)
        box.add_widget(card)

    def _on_load_folder():
        def _chosen(folder):
            loaded, missing = sm.load_from_folder(folder)
            app.on_skins_updated()
            _refresh_controls()
            msg = f"Loaded ({len(loaded)}): {', '.join(loaded) if loaded else 'None'}"
            if missing:
                msg += f"\nSolid Color ({len(missing)}): {', '.join(missing)}"
            show_message_popup("Skin Folder Loaded", msg, sc)

        open_file_browser_popup("Select Skin Folder", sc, on_selected=_chosen, dirselect=True)

    def _on_save_folder():
        def _chosen(folder):
            ok, saved, err = sm.save_to_folder(folder)
            if ok:
                show_message_popup(
                    "Custom Skin Saved",
                    f"Saved {len(saved)} face image(s) ({', '.join(saved)}) + skin_config.json to:\n{folder}",
                    sc,
                )
            else:
                show_message_popup("Save Skin Error", f"Could not save skin:\n{err}", sc)

        open_file_browser_popup("Choose Folder to Save Skin", sc, on_selected=_chosen, dirselect=True)

    btn_load_folder.bind(on_release=lambda _i: _on_load_folder())
    btn_save_folder.bind(on_release=lambda _i: _on_save_folder())
    btn_pause_anim.bind(on_release=lambda _i: (app.toggle_skins_paused(), _refresh_controls()))
    btn_clear_all.bind(on_release=lambda _i: (app.clear_all_skins(), _refresh_controls()))

    scroll.add_widget(box)
    root.add_widget(scroll)

    pop = Popup(
        title="Cube Skins (Static & Animated Images)",
        content=root,
        size_hint=popup_size_hint(wide_w=0.72, wide_h=0.88, port_w=0.96, port_h=0.92),
        title_color=hex_to_rgba(sc["fg"]),
    )
    root.add_widget(make_btn("Close", sc, on_release=pop.dismiss, accent=True, size_hint_y=None, height=dp(40)))
    _refresh_controls()
    pop.open()


# ==============================================================================
# SECTION 8: Main Kivy Application (RubiksCubeBasicApp)
# ==============================================================================

class RubiksCubeBasicApp(App):
    title = f"{APP_NAME} (v{APP_VERSION})"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.user_dir = APP_DIR
        self.settings_path = os.path.join(APP_DIR, ".rubiks_cube_tool_v93_settings.json")
        self.settings = {}
        self.favorites = set()
        self.custom_algs = []
        self.user_basics = []
        self.last_help_tab = 0

        self.active_alg_ref = ("locked", "Basics", "Sexy Move", "R U R' U'")
        self._updating_alg_widget = False
        self._updating_combos = False
        self._syncing_ui = False

        self.puzzle = "3x3x3"
        self.orig_front = "F"
        self.orig_top = "U"
        self.show_labels = True
        self.show_letters = True
        self.show_ref_cube = True
        self.alg_font_size = DEFAULT_ALG_FONT
        self.projection = DEFAULT_PROJECTION
        self.view_elev_deg = DEFAULT_VIEW_ELEV
        self.view_yaw_deg = DEFAULT_VIEW_YAW
        self.theme_name = get_default_theme_name()

        self.view_base_mat = build_view_base_matrix(self.view_elev_deg, self.view_yaw_deg)
        self.view_front_dir = mat_vec(self.view_base_mat, (0.0, 0.0, 1.0))
        self.view_top_dir = mat_vec(self.view_base_mat, (0.0, 1.0, 0.0))

        self.nxn_cube = NxNCubeState(3)
        self.ref_cube = NxNCubeState(3)
        self.skins = SkinManager(on_frame_updated=self._on_skin_frame_updated)

        self.play_source_label = PLAY_SOURCES[0][0]
        self.play_tps = DEFAULT_TPS
        self.play_tokens = []
        self.play_frame = ("F", "U")
        self.play_step = 0
        self.loop_playback = False
        self.is_playing = False
        self.play_dir = 1
        self._last_setup_was_inverse = False
        self.anim_state = None
        self._computed_tokens = {}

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

        self.output_collapsed = {k: False for k, _ in OUTPUT_META}
        self.output_cards = {}
        self.output_headers = {}
        self.output_widgets = {}
        self.output_play_btns = {}
        self.output_copy_btns = {}
        self.group_headings = {}

        self._render_ev = None
        self._anim_ev = None
        self._instant_ev = None
        self._snap_ev = None
        self._loop_ev = None
        self._active_bottom_tab = "translated"
        self.split_ratio = DEFAULT_SPLIT_RATIO
        self._layout_mode = None
        self.is_fullscreen = False
        self.split_preset_btns = {}

    # --------------------------------------------------------------------------
    # Kivy App Lifecycle
    # --------------------------------------------------------------------------

    def build(self):
        Window.softinput_mode = "below_target"
        # Writable Android/Desktop storage path
        try:
            self.user_dir = self.user_data_dir
            os.makedirs(self.user_dir, exist_ok=True)
        except Exception:
            self.user_dir = APP_DIR

        self.settings_path = os.path.join(self.user_dir, "rubiks_cube_tool_v93_settings.json")
        if not os.path.exists(self.settings_path):
            legacy_v92 = os.path.join(self.user_dir, "rubiks_cube_tool_v92_settings.json")
            if os.path.exists(legacy_v92):
                try:
                    shutil.copy2(legacy_v92, self.settings_path)
                except Exception:
                    pass
        self.settings = load_settings_file(self.settings_path, self.user_dir)

        self.favorites = set(self.settings.get("favorites", []))
        self.puzzle = self.settings.get("puzzle", "3x3x3")
        if self.puzzle not in PUZZLES:
            self.puzzle = "3x3x3"
        self.orig_front = self.settings.get("orig_front", "F")
        self.orig_top = self.settings.get("orig_top", "U")
        self.show_labels = bool(self.settings.get("show_labels", True))
        self.show_letters = bool(self.settings.get("show_letters", True))
        self.show_ref_cube = bool(self.settings.get("show_ref_cube", True))
        self.alg_font_size = int(self.settings.get("alg_font_size", DEFAULT_ALG_FONT))
        self.projection = self.settings.get("projection", DEFAULT_PROJECTION)
        self.view_elev_deg = float(self.settings.get("view_angle_deg", DEFAULT_VIEW_ELEV))
        self.view_yaw_deg = float(self.settings.get("view_yaw_deg", DEFAULT_VIEW_YAW))
        self.play_tps = TPS_STEPS[nearest_tps_index(self.settings.get("play_tps", DEFAULT_TPS))]
        self.loop_playback = bool(self.settings.get("loop_playback", False))
        self.split_ratio = max(
            MIN_SPLIT_RATIO,
            min(MAX_SPLIT_RATIO, float(self.settings.get("split_ratio", DEFAULT_SPLIT_RATIO))),
        )
        self.theme_name = self.settings.get("theme", get_default_theme_name())
        if self.theme_name not in BUILTIN_SCHEMES:
            self.theme_name = get_default_theme_name()

        self.view_base_mat = build_view_base_matrix(self.view_elev_deg, self.view_yaw_deg)
        self.view_front_dir = mat_vec(self.view_base_mat, (0.0, 0.0, 1.0))
        self.view_top_dir = mat_vec(self.view_base_mat, (0.0, 1.0, 0.0))
        self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)

        n = int(self.puzzle[0])
        self.nxn_cube.set_size(n)
        self.ref_cube.set_size(n)

        self.skins.set_anim_res(self.settings.get("anim_skin_res", 256))
        self.skins.set_user_paused(self.settings.get("skins_paused", False))
        self._restore_skin_settings()

        self._load_custom_library()

        root = self._build_ui()
        self._restore_last_session_alg()
        self._sync_orig_position_combos()
        self._update_outputs()
        self._apply_responsive_layout(force=True)
        self.apply_active_theme()

        Window.bind(size=self._on_window_resize, on_keyboard=self._on_window_keyboard)
        Clock.schedule_once(lambda _dt: self._render_cubes(), 0.08)
        if self.settings.get("show_welcome", True):
            Clock.schedule_once(lambda _dt: open_welcome_popup(self), 0.25)
        return root

    def on_pause(self):
        self._pause_playback(snap_anim=True)
        self.skins.set_app_paused(True)
        self.save_settings()
        return True

    def on_resume(self):
        self.skins.set_app_paused(False)
        self._apply_responsive_layout()
        self._schedule_render()

    def on_stop(self):
        try:
            Window.unbind(size=self._on_window_resize, on_keyboard=self._on_window_keyboard)
        except Exception:
            pass
        self._cancel_all_timers()
        self.skins.shutdown()
        self.save_settings()

    def _cancel_all_timers(self):
        for attr in ("_render_ev", "_anim_ev", "_instant_ev", "_snap_ev", "_loop_ev"):
            ev = getattr(self, attr, None)
            if ev is not None:
                try:
                    ev.cancel()
                except Exception:
                    pass
                setattr(self, attr, None)

    # --------------------------------------------------------------------------
    # Settings, Persistence & Themes
    # --------------------------------------------------------------------------

    def get_active_scheme(self):
        return BUILTIN_SCHEMES.get(self.theme_name, BUILTIN_SCHEMES[get_default_theme_name()])

    def save_settings(self):
        self.settings["settings_version"] = APP_VERSION
        self.settings["puzzle"] = self.puzzle
        self.settings["play_tps"] = round(float(self.play_tps), 2)
        self.settings["show_ref_cube"] = self.show_ref_cube
        self.settings["show_labels"] = self.show_labels
        self.settings["show_letters"] = self.show_letters
        self.settings["alg_font_size"] = self.alg_font_size
        self.settings["projection"] = self.projection
        self.settings["view_angle_deg"] = round(float(self.view_elev_deg), 2)
        self.settings["view_yaw_deg"] = round(float(self.view_yaw_deg), 2)
        self.settings["theme"] = self.theme_name
        self.settings["skins_paused"] = self.skins.user_paused
        self.settings["anim_skin_res"] = self.skins.anim_res
        self.settings["favorites"] = sorted(self.favorites)
        self.settings["orig_front"] = self.orig_front
        self.settings["orig_top"] = self.orig_top
        self.settings["loop_playback"] = self.loop_playback
        self.settings["split_ratio"] = round(float(self.split_ratio), 3)
        ref = getattr(self, "active_alg_ref", None)
        if ref and ref[0] in ("custom", "user_basic", "locked"):
            self.settings["last_alg_ref"] = list(ref)
        save_settings_file(self.settings, self.settings_path)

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
        return os.path.join(self.settings.get("alg_dir", self.user_dir), f"rubiks_algorithms.{ext}")

    def _load_custom_library(self):
        path = self.get_library_filepath()
        if not os.path.exists(path):
            fallback = os.path.join(self.settings.get("alg_dir", self.user_dir), "rubiks_algorithms.json")
            if os.path.exists(fallback):
                path = fallback
            else:
                self.custom_algs = [{"name": "My Example Alg", "alg": "R U R' U'\nR' F R F'"}]
                self.user_basics = []
                return
        ok, c_in, b_in, _err = read_library_file(path)
        if ok:
            self.custom_algs = c_in
            self.user_basics = b_in

    def save_custom_library(self):
        ok, err = write_library_file(self.get_library_filepath(), self.custom_algs, self.user_basics)
        if not ok:
            show_message_popup("Save Error", f"Could not save algorithms:\n{err}", self.get_active_scheme())

    # --------------------------------------------------------------------------
    # UI Construction (Responsive Wide/Landscape 2-Pane + Portrait Stack)
    # --------------------------------------------------------------------------

    def _build_ui(self):
        sc = self.get_active_scheme()
        self.root_box = BoxLayout(orientation="vertical", spacing=dp(5), padding=[dp(6), dp(6), dp(6), dp(6)])
        paint_bg(self.root_box, sc["bg"])
        Window.clearcolor = hex_to_rgba(sc["bg"])

        # 1. Slim Top Header Bar
        self.header_bar = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(5))
        paint_bg(self.header_bar, sc["panel"], border_hex=sc["border"], radius=dp(4))
        self.header_bar.padding = [dp(8), dp(3), dp(5), dp(3)]

        self.title_lbl = Label(
            text=APP_SHORT_TITLE,
            color=hex_to_rgba(sc["accent"]),
            font_size=sp(13),
            bold=True,
            halign="left",
            valign="middle",
            shorten=True,
        )
        self.title_lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
        self.header_bar.add_widget(self.title_lbl)

        self.top_puzzle_spn = make_spinner(
            self.puzzle, PUZZLES, sc,
            on_text=self._on_puzzle_selected,
            font_size=11,
            size_hint_x=None, width=dp(68),
        )
        self.header_bar.add_widget(self.top_puzzle_spn)

        self.btn_hdr_full = None
        if not IS_ANDROID:
            self.btn_hdr_full = make_btn(
                "Full (F11)", sc,
                on_release=self._toggle_fullscreen,
                font_size=11,
                size_hint_x=None, width=dp(74),
            )
            self.header_bar.add_widget(self.btn_hdr_full)

        self.btn_hdr_skins = make_btn("Skins", sc, on_release=lambda: open_skins_popup(self), font_size=11, size_hint_x=None, width=dp(54))
        self.btn_hdr_help = make_btn("Help", sc, on_release=lambda: open_help_popup(self, self.last_help_tab), font_size=11, size_hint_x=None, width=dp(50))
        self.header_bar.add_widget(self.btn_hdr_skins)
        self.header_bar.add_widget(self.btn_hdr_help)
        self.root_box.add_widget(self.header_bar)

        # 2. Main Responsive Host (Horizontal 2-Pane in Wide/Landscape; Vertical Stack in Portrait)
        self.main_area = BoxLayout(orientation="horizontal", spacing=dp(4))
        self.root_box.add_widget(self.main_area)

        self.left_pane = BoxLayout(orientation="vertical", spacing=dp(5))
        self.right_pane = BoxLayout(orientation="vertical", spacing=dp(5))
        self.split_divider = SplitDividerWidget(
            get_host_cb=lambda: self.main_area,
            on_ratio_cb=self._set_split_ratio,
            on_reset_cb=lambda: self._set_split_ratio(DEFAULT_SPLIT_RATIO, save=True),
        )

        # 3D Cube Viewport
        self.viewport = Cube3DWidget(
            on_press=self._on_left_press,
            on_drag=self._on_mouse_drag,
            on_release=self._on_mouse_release,
            size_hint=(1, 1),
        )

        # FULL PLAYBACK BAR (Pinned Directly Below Cube — Always Visible)
        self.play_box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(156), spacing=dp(4), padding=dp(6))
        paint_bg(self.play_box, sc["panel"], border_hex=sc["border"], radius=dp(5))

        # Row 1: Play Source + Step Counter
        pb_r1 = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(6))
        self.lbl_play_src = Label(text="Play:", color=hex_to_rgba(sc["fg"]), font_size=sp(11), bold=True, size_hint_x=None, width=dp(36))
        self.play_source_spn = make_spinner(
            self.play_source_label,
            [lbl for lbl, _ in PLAY_SOURCES],
            sc,
            on_text=self._on_play_source_changed,
            font_size=11,
        )
        self.step_status_lbl = Label(
            text="Step 0 / 0",
            color=hex_to_rgba(sc["accent"]),
            font_size=sp(11),
            bold=True,
            size_hint_x=None,
            width=dp(80),
            halign="right",
            valign="middle",
        )
        self.step_status_lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
        pb_r1.add_widget(self.lbl_play_src)
        pb_r1.add_widget(self.play_source_spn)
        pb_r1.add_widget(self.step_status_lbl)
        self.play_box.add_widget(pb_r1)

        # Row 2: Clickable Horizontal Move Token Strip (framed in plain BoxLayout for ScrollView stencil safety)
        self.token_scroll_frame = BoxLayout(size_hint_y=None, height=dp(36), padding=dp(1))
        paint_bg(self.token_scroll_frame, sc["input_bg"], border_hex=sc["border"], radius=dp(4))
        self.token_scroll = ScrollView(size_hint=(1, 1), do_scroll_x=True, do_scroll_y=False, bar_width=dp(3))
        self.token_strip = BoxLayout(orientation="horizontal", size_hint=(None, 1), spacing=dp(3), padding=[dp(4), dp(3)])
        self.token_strip.bind(minimum_width=self.token_strip.setter("width"))
        self.token_scroll.add_widget(self.token_strip)
        self.token_scroll_frame.add_widget(self.token_scroll)
        self.play_box.add_widget(self.token_scroll_frame)

        # Row 3: Full 6-Button Transport Controls (adaptive compact labels when pane is narrow at 30/70)
        pb_r3 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
        self.transport_btns = []
        self._transport_label_pairs = [
            ("|<", "|<"),
            ("< Step", "<"),
            ("◀ Back", "◀"),
            ("⏸", "⏸"),
            ("Play ▶", "▶"),
            ("Step >", ">"),
        ]
        for (full_lbl, _short_lbl), cb, is_acc in [
            (self._transport_label_pairs[0], self._reset_cube_playback, False),
            (self._transport_label_pairs[1], self._step_backward, False),
            (self._transport_label_pairs[2], self._play_backward, False),
            (self._transport_label_pairs[3], self._pause_playback, False),
            (self._transport_label_pairs[4], self._play_forward, True),
            (self._transport_label_pairs[5], self._step_forward, False),
        ]:
            b = make_btn(full_lbl, sc, on_release=cb, accent=is_acc, font_size=11)
            self.transport_btns.append(b)
            pb_r3.add_widget(b)
        self.play_box.add_widget(pb_r3)

        # Row 4: Setup Case (Inverse), Loop Toggle, Stepped TPS Slider & Readout
        pb_r4 = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(5))
        self.btn_setup_case = make_btn("⟲ Setup", sc, on_release=self._apply_inverse_setup, font_size=11, size_hint_x=None, width=dp(68))
        self.btn_loop = make_btn(
            "Loop: ON" if self.loop_playback else "Loop: OFF",
            sc,
            on_release=self._toggle_loop_playback,
            accent=self.loop_playback,
            font_size=10,
            size_hint_x=None,
            width=dp(72),
        )
        self.tps_slider = Slider(
            min=0,
            max=len(TPS_STEPS) - 1,
            step=1,
            value=nearest_tps_index(self.play_tps),
        )
        self.tps_slider.bind(value=self._on_tps_slider_changed)
        self.speed_lbl = Label(
            text=format_tps_label(self.play_tps),
            color=hex_to_rgba(sc["fg"]),
            font_size=sp(11),
            bold=True,
            size_hint_x=None,
            width=dp(62),
            halign="right",
            valign="middle",
        )
        self.speed_lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
        pb_r4.add_widget(self.btn_setup_case)
        pb_r4.add_widget(self.btn_loop)
        pb_r4.add_widget(self.tps_slider)
        pb_r4.add_widget(self.speed_lbl)
        self.play_box.add_widget(pb_r4)
        self.play_box.bind(width=lambda _i, _w: self._update_playback_compactness())

        # Tab Bar (Translated | Algorithm | View & Skins)
        self.tab_bar = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
        self.bottom_tab_btns = {}
        for tkey, tlabel in [
            ("translated", "Translated (5)"),
            ("algorithm", "Algorithm & Lib"),
            ("settings", "View, Skins & Theme"),
        ]:
            b = make_btn(tlabel, sc, on_release=lambda k=tkey: self._switch_bottom_tab(k), accent=(tkey == self._active_bottom_tab), font_size=11)
            self.bottom_tab_btns[tkey] = b
            self.tab_bar.add_widget(b)

        # Active Tab Content Area
        self.tab_content_host = BoxLayout(orientation="vertical", size_hint=(1, 1))

        self.tab_views = {
            "translated": self._build_translated_tab(sc),
            "algorithm": self._build_algorithm_tab(sc),
            "settings": self._build_settings_tab(sc),
        }
        self._switch_bottom_tab("translated")
        return self.root_box

    # --------------------------------------------------------------------------
    # Responsive Wide / Portrait Layout, Split Ratio (30/70–70/30) & Fullscreen
    # --------------------------------------------------------------------------

    def _is_wide_layout(self):
        return Window.width >= Window.height and Window.width >= dp(640)

    def _detach_widget(self, w):
        if w is not None and w.parent is not None:
            w.parent.remove_widget(w)

    def _apply_responsive_layout(self, force=False):
        want_mode = "wide" if self._is_wide_layout() else "portrait"
        if want_mode != self._layout_mode or force:
            self._layout_mode = want_mode
            self.main_area.clear_widgets()
            self.left_pane.clear_widgets()
            self.right_pane.clear_widgets()
            for w in (self.viewport, self.play_box, self.tab_bar, self.tab_content_host, self.split_divider):
                self._detach_widget(w)

            if want_mode == "wide":
                self.main_area.orientation = "horizontal"
                self.main_area.spacing = dp(2)
                self.viewport.size_hint = (1, 1)
                self.tab_content_host.size_hint = (1, 1)
                self.left_pane.add_widget(self.viewport)
                self.left_pane.add_widget(self.play_box)
                self.right_pane.add_widget(self.tab_bar)
                self.right_pane.add_widget(self.tab_content_host)
                self.left_pane.size_hint = (self.split_ratio, 1)
                self.right_pane.size_hint = (1.0 - self.split_ratio, 1)
                self.main_area.add_widget(self.left_pane)
                self.main_area.add_widget(self.split_divider)
                self.main_area.add_widget(self.right_pane)
            else:
                self.main_area.orientation = "vertical"
                self.main_area.spacing = dp(4)
                self.viewport.size_hint = (1, 0.30)
                self.tab_content_host.size_hint = (1, 0.70)
                self.main_area.add_widget(self.viewport)
                self.main_area.add_widget(self.play_box)
                self.main_area.add_widget(self.tab_bar)
                self.main_area.add_widget(self.tab_content_host)

        elif want_mode == "wide":
            self.left_pane.size_hint = (self.split_ratio, 1)
            self.right_pane.size_hint = (1.0 - self.split_ratio, 1)

        self._sync_split_controls()
        Clock.schedule_once(lambda _dt: self._update_playback_compactness(), 0)
        self._schedule_render()

    def _on_window_resize(self, *_args):
        self._apply_responsive_layout()

    def _on_window_keyboard(self, _window, key, *_args):
        # F11 = 292 (toggle fullscreen on desktop); Esc = 27 (exit fullscreen if active)
        if not IS_ANDROID:
            if key == 292:
                self._toggle_fullscreen()
                return True
            if key == 27 and self.is_fullscreen:
                self._set_fullscreen(False)
                return True
        return False

    def _toggle_fullscreen(self):
        self._set_fullscreen(not self.is_fullscreen)

    def _set_fullscreen(self, enabled):
        if IS_ANDROID:
            return
        self.is_fullscreen = bool(enabled)
        try:
            Window.fullscreen = "auto" if self.is_fullscreen else False
        except Exception:
            self.is_fullscreen = False
        if self.btn_hdr_full is not None:
            self.btn_hdr_full.text = "Exit Full" if self.is_fullscreen else "Full (F11)"
            style_btn(self.btn_hdr_full, self.get_active_scheme(), accent=self.is_fullscreen)
        Clock.schedule_once(lambda _dt: self._apply_responsive_layout(), 0.05)

    def _update_playback_compactness(self):
        if not hasattr(self, "play_box") or not hasattr(self, "transport_btns"):
            return
        compact = self.play_box.width > 0 and self.play_box.width < dp(390)
        for btn, (full_lbl, short_lbl) in zip(self.transport_btns, self._transport_label_pairs):
            want = short_lbl if compact else full_lbl
            if btn.text != want:
                btn.text = want
        self.btn_setup_case.text = "⟲" if compact else "⟲ Setup"
        self.btn_setup_case.width = dp(38) if compact else dp(68)
        self.btn_loop.width = dp(60) if compact else dp(72)
        self.speed_lbl.width = dp(52) if compact else dp(62)

    def _set_split_ratio(self, ratio, save=True):
        clamped = max(MIN_SPLIT_RATIO, min(MAX_SPLIT_RATIO, float(ratio)))
        self.split_ratio = round(clamped, 3)
        if self._layout_mode == "wide":
            self.left_pane.size_hint = (self.split_ratio, 1)
            self.right_pane.size_hint = (1.0 - self.split_ratio, 1)
        self._sync_split_controls()
        Clock.schedule_once(lambda _dt: self._update_playback_compactness(), 0)
        self._schedule_render()
        if save:
            self.save_settings()

    def _on_split_slider_changed(self, _inst, val):
        if self._syncing_ui:
            return
        self._set_split_ratio(float(val) / 100.0, save=True)

    def _sync_split_controls(self):
        pct = int(round(self.split_ratio * 100))
        right_pct = 100 - pct
        if hasattr(self, "lbl_split"):
            mode_note = "" if self._layout_mode == "wide" else " (Landscape/Wide)"
            self.lbl_split.text = f"Wide Split: Cube {pct}% / Panels {right_pct}%{mode_note}"
        if hasattr(self, "split_slider"):
            self._syncing_ui = True
            self.split_slider.value = pct
            self._syncing_ui = False
        sc = self.get_active_scheme()
        for preset_pct, btn in self.split_preset_btns.items():
            style_btn(btn, sc, accent=(abs(pct - preset_pct) <= 1))

    def _switch_bottom_tab(self, tab_key):
        self._active_bottom_tab = tab_key
        sc = self.get_active_scheme()
        for k, b in self.bottom_tab_btns.items():
            style_btn(b, sc, accent=(k == tab_key))
        self.tab_content_host.clear_widgets()
        self.tab_content_host.add_widget(self.tab_views[tab_key])

    # --- TAB 1: Translated Algorithms ---
    def _build_translated_tab(self, sc):
        outer = BoxLayout(orientation="vertical", spacing=dp(5))

        # Compact live orientation bar + Font A- / A+
        self.orient_bar = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(4), padding=[dp(6), dp(3)])
        paint_bg(self.orient_bar, sc["panel"], border_hex=sc["border"], radius=dp(4))

        self.orient_info_lbl = Label(
            text="Start (0°) | Front: Green (F) | Top: White (U)",
            color=hex_to_rgba(sc["fg"]),
            font_size=sp(10),
            halign="left",
            valign="middle",
        )
        self.orient_info_lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
        self.orient_bar.add_widget(self.orient_info_lbl)

        self.btn_font_minus = make_btn("A-", sc, on_release=lambda: self._change_alg_font_size(-1), font_size=11, size_hint_x=None, width=dp(34))
        self.alg_font_lbl = Label(text=f"{self.alg_font_size}pt", color=hex_to_rgba(sc["fg"]), font_size=sp(10), size_hint_x=None, width=dp(34))
        self.btn_font_plus = make_btn("A+", sc, on_release=lambda: self._change_alg_font_size(+1), font_size=11, size_hint_x=None, width=dp(34))
        self.orient_bar.add_widget(self.btn_font_minus)
        self.orient_bar.add_widget(self.alg_font_lbl)
        self.orient_bar.add_widget(self.btn_font_plus)
        outer.add_widget(self.orient_bar)

        scroll = ScrollView()
        inner = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=None, padding=[0, dp(2), 0, dp(8)])
        inner.bind(minimum_height=inner.setter("height"))

        for grp_title, grp_items in OUTPUT_GROUPS:
            glbl = make_wrapped_label(grp_title, sc, font_size=11, bold=True, accent=True)
            self.group_headings[grp_title] = glbl
            inner.add_widget(glbl)

            for key, label in grp_items:
                is_feat = (key == "reoriented")
                card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4), padding=dp(6))
                paint_bg(card, sc["panel"], border_hex=sc["accent"] if is_feat else sc["border"], radius=dp(5), border_w=1.6 if is_feat else 1.0)

                hdr_row = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(4))
                hbtn = Button(
                    text=f"▾ {label} (0)",
                    background_normal="",
                    background_down="",
                    background_color=(0, 0, 0, 0),
                    color=hex_to_rgba(sc["accent"] if is_feat else sc["fg"]),
                    font_size=sp(11),
                    bold=True,
                    halign="left",
                    valign="middle",
                    shorten=True,
                )
                hbtn.bind(size=lambda i, s: setattr(i, "text_size", s))
                hbtn.bind(on_release=lambda _i, k=key: self._toggle_output_collapse(k))
                self.output_headers[key] = hbtn
                hdr_row.add_widget(hbtn)

                pbtn = make_btn("▶", sc, on_release=lambda k=key: self._play_specific_output(k), accent=is_feat, font_size=11, size_hint_x=None, width=dp(34))
                cbtn = make_btn("Copy", sc, on_release=lambda k=key: self._copy_output(k), font_size=11, size_hint_x=None, width=dp(48))
                self.output_play_btns[key] = pbtn
                self.output_copy_btns[key] = cbtn
                hdr_row.add_widget(pbtn)
                hdr_row.add_widget(cbtn)
                card.add_widget(hdr_row)

                ti = make_text_input(sc, multiline=True, readonly=True, font_size=self.alg_font_size, mono=True, size_hint_y=None, height=dp(56))
                card.add_widget(ti)

                self.output_cards[key] = card
                self.output_widgets[key] = ti
                card.height = dp(30) + dp(56) + dp(16)
                inner.add_widget(card)

        scroll.add_widget(inner)
        outer.add_widget(scroll)
        return outer

    # --- TAB 2: Original Position & Algorithm Library ---
    def _build_algorithm_tab(self, sc):
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", spacing=dp(7), size_hint_y=None, padding=[dp(2), dp(4), dp(2), dp(10)])
        box.bind(minimum_height=box.setter("height"))

        # Original Position Card
        self.orig_pos_card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(68), spacing=dp(4), padding=dp(6))
        paint_bg(self.orig_pos_card, sc["panel"], border_hex=sc["border"], radius=dp(5))
        self.lbl_orig_pos_hdr = make_wrapped_label("Original Position (Reference Orientation)", sc, font_size=11, bold=True, accent=True)
        self.orig_pos_card.add_widget(self.lbl_orig_pos_hdr)

        pos_row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
        face_choices = [f"{k} — {FACE_DEFS[k]['label']}" for k in FACE_ORDER]
        self.lbl_front = Label(text="Front:", color=hex_to_rgba(sc["fg"]), font_size=sp(11), size_hint_x=None, width=dp(42))
        self.orig_front_spn = make_spinner(face_choices[0], face_choices, sc, on_text=self._on_orig_front_selected, font_size=11)
        self.lbl_top = Label(text="Top:", color=hex_to_rgba(sc["fg"]), font_size=sp(11), size_hint_x=None, width=dp(34))
        self.orig_top_spn = make_spinner(face_choices[1], face_choices, sc, on_text=self._on_orig_top_selected, font_size=11)
        pos_row.add_widget(self.lbl_front)
        pos_row.add_widget(self.orig_front_spn)
        pos_row.add_widget(self.lbl_top)
        pos_row.add_widget(self.orig_top_spn)
        self.orig_pos_card.add_widget(pos_row)
        box.add_widget(self.orig_pos_card)

        # Algorithm Selector & Editor Card
        self.alg_edit_card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6), padding=dp(6))
        self.alg_edit_card.bind(minimum_height=self.alg_edit_card.setter("height"))
        paint_bg(self.alg_edit_card, sc["panel"], border_hex=sc["border"], radius=dp(5))

        self.lbl_alg_hdr = make_wrapped_label("Original Algorithm & 629+ Library", sc, font_size=11, bold=True, accent=True)
        self.alg_edit_card.add_widget(self.lbl_alg_hdr)

        pick_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(5))
        self.alg_menu_btn = make_btn("Basics ▸ Sexy Move  ▾", sc, on_release=lambda: open_algorithm_browser_popup(self), accent=True, font_size=12)
        self.fav_btn = make_btn("☆", sc, on_release=self._toggle_current_alg_favorite, font_size=16, size_hint_x=None, width=dp(42))
        pick_row.add_widget(self.alg_menu_btn)
        pick_row.add_widget(self.fav_btn)
        self.alg_edit_card.add_widget(pick_row)

        crud_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(5))
        self.save_btn = make_btn("Save Copy to Custom", sc, on_release=self._on_save_or_update_alg, font_size=11)
        self.del_btn = make_btn("Delete", sc, on_release=self._on_delete_alg, font_size=11, size_hint_x=None, width=dp(68))
        crud_row.add_widget(self.save_btn)
        crud_row.add_widget(self.del_btn)
        self.alg_edit_card.add_widget(crud_row)

        name_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        self.lbl_name = Label(text="Name:", color=hex_to_rgba(sc["fg"]), font_size=sp(11), size_hint_x=None, width=dp(48))
        self.name_input = make_text_input(sc, multiline=False, font_size=12)
        self.name_input.bind(text=lambda _i, _v: self._check_dirty_state())
        self.orig_move_count_lbl = Label(text="0 moves", color=hex_to_rgba(sc["accent"]), font_size=sp(11), bold=True, size_hint_x=None, width=dp(66))
        name_row.add_widget(self.lbl_name)
        name_row.add_widget(self.name_input)
        name_row.add_widget(self.orig_move_count_lbl)
        self.alg_edit_card.add_widget(name_row)

        self.alg_text_input = make_text_input(sc, multiline=True, font_size=self.alg_font_size, mono=True, size_hint_y=None, height=dp(96), hint_text="Type or paste moves (e.g. R U R' U')...")
        self.alg_text_input.bind(text=self._on_alg_widget_modified)
        self.alg_edit_card.add_widget(self.alg_text_input)

        self.status_lbl = make_wrapped_label("", sc, font_size=11)
        self.warn_lbl = make_wrapped_label("", sc, font_size=11)
        self.alg_edit_card.add_widget(self.status_lbl)
        self.alg_edit_card.add_widget(self.warn_lbl)

        # Library Import / Export / Reset
        lib_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(5))
        self.btn_imp_lib = make_btn("Import...", sc, on_release=self._import_algs_dialog, font_size=11)
        self.btn_exp_lib = make_btn("Export...", sc, on_release=self._export_algs_dialog, font_size=11)
        self.btn_rst_lib = make_btn("Reset Default", sc, on_release=self._reset_custom_library, font_size=11)
        lib_row.add_widget(self.btn_imp_lib)
        lib_row.add_widget(self.btn_exp_lib)
        lib_row.add_widget(self.btn_rst_lib)
        self.alg_edit_card.add_widget(lib_row)

        box.add_widget(self.alg_edit_card)
        scroll.add_widget(box)
        return scroll

    # --- TAB 3: View, Skins, Themes & Info ---
    def _build_settings_tab(self, sc):
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None, padding=[dp(2), dp(4), dp(2), dp(12)])
        box.bind(minimum_height=box.setter("height"))

        # Card 1: Puzzle, 3D Cube View & Wide Layout Split (30/70–70/30)
        self.view_card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6), padding=dp(8))
        self.view_card.bind(minimum_height=self.view_card.setter("height"))
        paint_bg(self.view_card, sc["panel"], border_hex=sc["border"], radius=dp(5))
        self.lbl_view_hdr = make_wrapped_label("Puzzle, 3D View & Wide Layout Split", sc, font_size=12, bold=True, accent=True)
        self.view_card.add_widget(self.lbl_view_hdr)

        r_puz = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        self.lbl_puz2 = Label(text="Puzzle:", color=hex_to_rgba(sc["fg"]), font_size=sp(11), size_hint_x=None, width=dp(52))
        self.settings_puzzle_spn = make_spinner(self.puzzle, PUZZLES, sc, on_text=self._on_puzzle_selected, font_size=11)
        self.btn_reset_view = make_btn("Reset View", sc, on_release=self._reset_view_only, font_size=11)
        r_puz.add_widget(self.lbl_puz2)
        r_puz.add_widget(self.settings_puzzle_spn)
        r_puz.add_widget(self.btn_reset_view)
        self.view_card.add_widget(r_puz)

        # Toggle buttons row for Labels, Letters, Original Cube
        r_togs = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(4))
        self.btn_tog_labels = make_btn("Labels", sc, on_release=self._toggle_labels, accent=self.show_labels, font_size=10)
        self.btn_tog_letters = make_btn("Letters", sc, on_release=self._toggle_letters, accent=self.show_letters, font_size=10)
        self.btn_tog_ref = make_btn("Orig Cube", sc, on_release=self._toggle_ref_cube, accent=self.show_ref_cube, font_size=10)
        r_togs.add_widget(self.btn_tog_labels)
        r_togs.add_widget(self.btn_tog_letters)
        r_togs.add_widget(self.btn_tog_ref)
        self.view_card.add_widget(r_togs)

        # Projection & Animation Mode
        r_proj = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        self.proj_spn = make_spinner(
            "Isometric" if self.projection == "iso" else "Perspective",
            ["Perspective", "Isometric"],
            sc,
            on_text=self._on_proj_changed,
            font_size=11,
        )
        anim_map = {"smooth": "Smooth (60)", "balanced": "Balanced (30)", "instant": "Instant Snap"}
        self.anim_spn = make_spinner(
            anim_map.get(self.settings.get("anim_mode", "smooth"), "Smooth (60)"),
            ["Smooth (60)", "Balanced (30)", "Instant Snap"],
            sc,
            on_text=self._on_anim_mode_changed,
            font_size=11,
        )
        r_proj.add_widget(self.proj_spn)
        r_proj.add_widget(self.anim_spn)
        self.view_card.add_widget(r_proj)

        # Wide / Landscape Split Controls (30/70 to 70/30, synced with draggable divider)
        init_pct = int(round(self.split_ratio * 100))
        self.lbl_split = make_wrapped_label(
            f"Wide Split: Cube {init_pct}% / Panels {100 - init_pct}%",
            sc, font_size=11, bold=True,
        )
        self.view_card.add_widget(self.lbl_split)

        r_split_presets = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(4))
        self.split_preset_btns = {}
        for p in SPLIT_PRESETS:
            b = make_btn(
                f"{p}/{100 - p}",
                sc,
                on_release=lambda val=p: self._set_split_ratio(val / 100.0, save=True),
                accent=(abs(init_pct - p) <= 1),
                font_size=10,
            )
            self.split_preset_btns[p] = b
            r_split_presets.add_widget(b)
        self.view_card.add_widget(r_split_presets)

        r_split_slider = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(6))
        self.split_slider = Slider(min=30, max=70, step=1, value=init_pct)
        self.split_slider.bind(value=self._on_split_slider_changed)
        r_split_slider.add_widget(self.split_slider)
        self.view_card.add_widget(r_split_slider)

        # Vertical & Horizontal Angle Sliders
        r_elev = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(6))
        self.lbl_elev = Label(text=f"Vert: {self.view_elev_deg:.0f}°", color=hex_to_rgba(sc["fg"]), font_size=sp(11), size_hint_x=None, width=dp(72))
        self.elev_slider = Slider(min=0, max=360, value=self.view_elev_deg)
        self.elev_slider.bind(value=self._on_view_angle_changed)
        r_elev.add_widget(self.lbl_elev)
        r_elev.add_widget(self.elev_slider)
        self.view_card.add_widget(r_elev)

        r_yaw = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(6))
        self.lbl_yaw = Label(text=f"Horiz: {self.view_yaw_deg:.0f}°", color=hex_to_rgba(sc["fg"]), font_size=sp(11), size_hint_x=None, width=dp(72))
        self.yaw_slider = Slider(min=-180, max=180, value=self.view_yaw_deg)
        self.yaw_slider.bind(value=self._on_view_angle_changed)
        r_yaw.add_widget(self.lbl_yaw)
        r_yaw.add_widget(self.yaw_slider)
        self.view_card.add_widget(r_yaw)

        r_sens = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(6))
        cur_sens = float(self.settings.get("mouse_sens", 1.0))
        self.lbl_sens = Label(text=f"Drag: {cur_sens:.2f}x", color=hex_to_rgba(sc["fg"]), font_size=sp(11), size_hint_x=None, width=dp(72))
        self.sens_slider = Slider(min=0.4, max=2.0, value=cur_sens)
        self.sens_slider.bind(value=self._on_sens_changed)
        self.btn_rst_angles = make_btn("Reset Angles", sc, on_release=self._reset_default_angles, font_size=10, size_hint_x=None, width=dp(86))
        r_sens.add_widget(self.lbl_sens)
        r_sens.add_widget(self.sens_slider)
        r_sens.add_widget(self.btn_rst_angles)
        self.view_card.add_widget(r_sens)
        box.add_widget(self.view_card)

        # Card 2: Cube Skins (Expanded Static & Animated Images Only)
        self.skin_card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6), padding=dp(8))
        self.skin_card.bind(minimum_height=self.skin_card.setter("height"))
        paint_bg(self.skin_card, sc["panel"], border_hex=sc["border"], radius=dp(5))
        self.lbl_skin_hdr = make_wrapped_label("Cube Skins (Static Images & Animated GIF/WebP)", sc, font_size=12, bold=True, accent=True)
        self.skin_card.add_widget(self.lbl_skin_hdr)

        r_sk1 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(5))
        self.btn_open_skins = make_btn("Select Cube Skins...", sc, on_release=lambda: open_skins_popup(self), accent=True, font_size=11)
        self.btn_pause_skins = make_btn("Pause Anim", sc, on_release=self.toggle_skins_paused, font_size=11, size_hint_x=None, width=dp(88))
        self.btn_clear_skins = make_btn("Clear", sc, on_release=self.clear_all_skins, font_size=11, size_hint_x=None, width=dp(56))
        r_sk1.add_widget(self.btn_open_skins)
        r_sk1.add_widget(self.btn_pause_skins)
        r_sk1.add_widget(self.btn_clear_skins)
        self.skin_card.add_widget(r_sk1)

        r_sk2 = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
        self.lbl_ares = Label(text="Anim GIF/WebP Res:", color=hex_to_rgba(sc["fg"]), font_size=sp(11), size_hint_x=0.52)
        self.anim_res_spn = make_spinner(
            f"{self.skins.anim_res} px",
            ["256 px", "512 px", "768 px"],
            sc,
            on_text=self._on_anim_res_changed,
            font_size=11,
            size_hint_x=0.48,
        )
        r_sk2.add_widget(self.lbl_ares)
        r_sk2.add_widget(self.anim_res_spn)
        self.skin_card.add_widget(r_sk2)
        box.add_widget(self.skin_card)

        # Card 3: UI Themes (15 Built-in + Live data/themes.json Reload)
        self.theme_card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6), padding=dp(8))
        self.theme_card.bind(minimum_height=self.theme_card.setter("height"))
        paint_bg(self.theme_card, sc["panel"], border_hex=sc["border"], radius=dp(5))
        self.lbl_theme_hdr = make_wrapped_label("UI Themes (15 Built-in)", sc, font_size=12, bold=True, accent=True)
        self.theme_card.add_widget(self.lbl_theme_hdr)

        r_th = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(5))
        self.theme_spn = make_spinner(self.theme_name, list(BUILTIN_SCHEMES.keys()), sc, on_text=self._on_theme_selected, font_size=11)
        self.btn_def_theme = make_btn("Default", sc, on_release=lambda: self._set_theme(get_default_theme_name()), font_size=11, size_hint_x=None, width=dp(64))
        self.btn_rel_theme = make_btn("Reload", sc, on_release=self._reload_themes_from_disk, font_size=11, size_hint_x=None, width=dp(62))
        r_th.add_widget(self.theme_spn)
        r_th.add_widget(self.btn_def_theme)
        r_th.add_widget(self.btn_rel_theme)
        self.theme_card.add_widget(r_th)
        box.add_widget(self.theme_card)

        # Card 4: Help, Welcome & About
        self.info_card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6), padding=dp(8))
        self.info_card.bind(minimum_height=self.info_card.setter("height"))
        paint_bg(self.info_card, sc["panel"], border_hex=sc["border"], radius=dp(5))
        self.lbl_info_hdr = make_wrapped_label("Documentation & Info", sc, font_size=12, bold=True, accent=True)
        self.info_card.add_widget(self.lbl_info_hdr)

        r_inf = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(5))
        self.btn_all_help = make_btn("All Help", sc, on_release=lambda: open_help_popup(self, self.last_help_tab), font_size=11)
        self.btn_welcome = make_btn("Welcome", sc, on_release=lambda: open_welcome_popup(self), font_size=11)
        self.btn_about = make_btn("About", sc, on_release=lambda: open_about_popup(self), font_size=11)
        r_inf.add_widget(self.btn_all_help)
        r_inf.add_widget(self.btn_welcome)
        r_inf.add_widget(self.btn_about)
        self.info_card.add_widget(r_inf)

        self.btn_tog_welcome = make_btn(
            "Startup Welcome: ON" if self.settings.get("show_welcome", True) else "Startup Welcome: OFF",
            sc,
            on_release=self._toggle_show_welcome,
            accent=bool(self.settings.get("show_welcome", True)),
            font_size=11,
            size_hint_y=None,
            height=dp(34),
        )
        self.info_card.add_widget(self.btn_tog_welcome)
        box.add_widget(self.info_card)

        scroll.add_widget(box)
        return scroll

    # --------------------------------------------------------------------------
    # Live Theme Application
    # --------------------------------------------------------------------------

    def _on_theme_selected(self, name):
        if self._syncing_ui or not name:
            return
        self._set_theme(name)

    def _set_theme(self, name):
        if name not in BUILTIN_SCHEMES:
            name = get_default_theme_name()
        self.theme_name = name
        self.settings["theme"] = name
        self._syncing_ui = True
        if hasattr(self, "theme_spn"):
            self.theme_spn.values = list(BUILTIN_SCHEMES.keys())
            self.theme_spn.text = name
        self._syncing_ui = False
        self.save_settings()
        self.apply_active_theme()

    def _reload_themes_from_disk(self):
        count, err = reload_themes()
        if self.theme_name not in BUILTIN_SCHEMES:
            self.theme_name = get_default_theme_name()
        self._set_theme(self.theme_name)
        sc = self.get_active_scheme()
        if err:
            show_message_popup("Reload Themes", f"Warning: {err}\nActive themes: {count}", sc)
        else:
            show_message_popup("Themes Reloaded", f"Loaded {count} UI theme(s).", sc)

    def apply_active_theme(self):
        sc = self.get_active_scheme()
        fg_rgba = hex_to_rgba(sc["fg"])
        acc_rgba = hex_to_rgba(sc["accent"])
        warn_rgba = hex_to_rgba("#F87171" if is_color_dark(sc["panel"]) else "#DC2626")

        Window.clearcolor = hex_to_rgba(sc["bg"])
        paint_bg(self.root_box, sc["bg"])
        paint_bg(self.header_bar, sc["panel"], border_hex=sc["border"], radius=dp(4))
        paint_bg(self.play_box, sc["panel"], border_hex=sc["border"], radius=dp(5))
        paint_bg(self.token_scroll_frame, sc["input_bg"], border_hex=sc["border"], radius=dp(4))
        paint_bg(self.orient_bar, sc["panel"], border_hex=sc["border"], radius=dp(4))

        for card in (self.orig_pos_card, self.alg_edit_card, self.view_card, self.skin_card, self.theme_card, self.info_card):
            paint_bg(card, sc["panel"], border_hex=sc["border"], radius=dp(5))

        for lbl in (self.title_lbl, self.step_status_lbl, self.orig_move_count_lbl,
                    self.lbl_orig_pos_hdr, self.lbl_alg_hdr, self.lbl_view_hdr,
                    self.lbl_skin_hdr, self.lbl_theme_hdr, self.lbl_info_hdr):
            lbl.color = acc_rgba
        for lbl in self.group_headings.values():
            lbl.color = acc_rgba
        for lbl in (self.lbl_play_src, self.speed_lbl, self.orient_info_lbl, self.alg_font_lbl,
                    self.lbl_front, self.lbl_top, self.lbl_name, self.status_lbl,
                    self.lbl_puz2, self.lbl_split, self.lbl_elev, self.lbl_yaw, self.lbl_sens, self.lbl_ares):
            lbl.color = fg_rgba
        self.warn_lbl.color = warn_rgba

        for spn in (self.top_puzzle_spn, self.play_source_spn, self.orig_front_spn, self.orig_top_spn,
                    self.settings_puzzle_spn, self.proj_spn, self.anim_spn, self.anim_res_spn, self.theme_spn):
            style_spinner(spn, sc)

        for ti in (self.name_input, self.alg_text_input):
            style_text_input(ti, sc)

        for b in (self.btn_hdr_skins, self.btn_hdr_help, self.btn_setup_case, self.btn_font_minus,
                  self.btn_font_plus, self.fav_btn, self.save_btn, self.del_btn, self.btn_imp_lib,
                  self.btn_exp_lib, self.btn_rst_lib, self.btn_reset_view, self.btn_rst_angles,
                  self.btn_pause_skins, self.btn_clear_skins, self.btn_def_theme, self.btn_rel_theme,
                  self.btn_all_help, self.btn_welcome, self.btn_about):
            style_btn(b, sc, accent=False)

        if self.btn_hdr_full is not None:
            style_btn(self.btn_hdr_full, sc, accent=self.is_fullscreen)
        if hasattr(self, "split_divider"):
            self.split_divider.apply_scheme(sc)

        for b in (self.alg_menu_btn, self.btn_open_skins):
            style_btn(b, sc, accent=True)

        for b in self.transport_btns:
            style_btn(b, sc)

        style_btn(self.btn_loop, sc, accent=self.loop_playback)
        style_btn(self.btn_tog_labels, sc, accent=self.show_labels)
        style_btn(self.btn_tog_letters, sc, accent=self.show_letters)
        style_btn(self.btn_tog_ref, sc, accent=self.show_ref_cube)
        style_btn(self.btn_tog_welcome, sc, accent=bool(self.settings.get("show_welcome", True)))
        cur_pct = int(round(self.split_ratio * 100))
        for p, b in self.split_preset_btns.items():
            style_btn(b, sc, accent=(abs(cur_pct - p) <= 1))
        for k, b in self.bottom_tab_btns.items():
            style_btn(b, sc, accent=(k == self._active_bottom_tab))

        for k, card in self.output_cards.items():
            is_feat = (k == "reoriented")
            paint_bg(card, sc["panel"], border_hex=sc["accent"] if is_feat else sc["border"], radius=dp(5), border_w=1.6 if is_feat else 1.0)
            self.output_headers[k].color = acc_rgba if is_feat else fg_rgba
            style_btn(self.output_play_btns[k], sc, accent=is_feat)
            style_btn(self.output_copy_btns[k], sc, accent=False)
            style_text_input(self.output_widgets[k], sc)

        self._apply_alg_font_sizes()
        self._update_token_display()
        self._refresh_skin_buttons()
        self._schedule_render()

    def _change_alg_font_size(self, delta):
        new_sz = max(MIN_ALG_FONT, min(MAX_ALG_FONT, self.alg_font_size + delta))
        if new_sz == self.alg_font_size:
            return
        self.alg_font_size = new_sz
        self.alg_font_lbl.text = f"{new_sz}pt"
        self._apply_alg_font_sizes()
        self.save_settings()

    def _apply_alg_font_sizes(self):
        self.alg_text_input.font_size = sp(max(11, min(16, self.alg_font_size)))
        for key, ti in self.output_widgets.items():
            ti.font_size = sp(self.alg_font_size)
            self._resize_output_card(key)

    # --------------------------------------------------------------------------
    # Puzzle, View Angles, Skins & Settings Handlers
    # --------------------------------------------------------------------------

    def _on_puzzle_selected(self, puzzle_str):
        if self._syncing_ui or puzzle_str not in PUZZLES or puzzle_str == self.puzzle:
            return
        self._pause_playback(snap_anim=True)
        self.puzzle = puzzle_str
        self._syncing_ui = True
        self.top_puzzle_spn.text = puzzle_str
        self.settings_puzzle_spn.text = puzzle_str
        self._syncing_ui = False
        n = int(puzzle_str[0])
        self.nxn_cube.set_size(n)
        self.ref_cube.set_size(n)
        self._last_setup_was_inverse = False
        self._update_outputs(reset_cube=True)
        self._render_cubes()
        self.save_settings()

    def _toggle_labels(self):
        self.show_labels = not self.show_labels
        style_btn(self.btn_tog_labels, self.get_active_scheme(), accent=self.show_labels)
        self.save_settings()
        self._schedule_render()

    def _toggle_letters(self):
        self.show_letters = not self.show_letters
        style_btn(self.btn_tog_letters, self.get_active_scheme(), accent=self.show_letters)
        self.save_settings()
        self._schedule_render()

    def _toggle_ref_cube(self):
        self.show_ref_cube = not self.show_ref_cube
        style_btn(self.btn_tog_ref, self.get_active_scheme(), accent=self.show_ref_cube)
        self.save_settings()
        self._render_cubes()

    def _toggle_show_welcome(self):
        cur = not bool(self.settings.get("show_welcome", True))
        self.settings["show_welcome"] = cur
        self.btn_tog_welcome.text = "Startup Welcome: ON" if cur else "Startup Welcome: OFF"
        style_btn(self.btn_tog_welcome, self.get_active_scheme(), accent=cur)
        self.save_settings()

    def _on_proj_changed(self, text):
        if self._syncing_ui:
            return
        self.projection = "iso" if text == "Isometric" else "persp"
        self.save_settings()
        self._render_cubes()

    def _on_anim_mode_changed(self, text):
        if self._syncing_ui:
            return
        rev = {"Smooth (60)": "smooth", "Balanced (30)": "balanced", "Instant Snap": "instant"}
        self.settings["anim_mode"] = rev.get(text, "smooth")
        self.save_settings()

    def _on_view_angle_changed(self, *_args):
        if self._syncing_ui:
            return
        self.view_elev_deg = round(float(self.elev_slider.value), 1)
        self.view_yaw_deg = round(float(self.yaw_slider.value), 1)
        self.lbl_elev.text = f"Vert: {self.view_elev_deg:.0f}°"
        self.lbl_yaw.text = f"Horiz: {self.view_yaw_deg:.0f}°"
        self.view_base_mat = build_view_base_matrix(self.view_elev_deg, self.view_yaw_deg)
        self.view_front_dir = mat_vec(self.view_base_mat, (0.0, 0.0, 1.0))
        self.view_top_dir = mat_vec(self.view_base_mat, (0.0, 1.0, 0.0))
        self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
        self.save_settings()
        self._schedule_render()

    def _reset_default_angles(self):
        self._syncing_ui = True
        self.elev_slider.value = DEFAULT_VIEW_ELEV
        self.yaw_slider.value = DEFAULT_VIEW_YAW
        self.proj_spn.text = "Perspective" if DEFAULT_PROJECTION == "persp" else "Isometric"
        self.projection = DEFAULT_PROJECTION
        self._syncing_ui = False
        self._on_view_angle_changed()

    def _on_sens_changed(self, _inst, val):
        sens = round(float(val), 2)
        self.settings["mouse_sens"] = sens
        self.lbl_sens.text = f"Drag: {sens:.2f}x"
        self.save_settings()

    def _on_anim_res_changed(self, text):
        if self._syncing_ui:
            return
        try:
            px = int(text.split()[0])
        except Exception:
            px = 256
        self.skins.set_anim_res(px)
        self.save_settings()
        self._schedule_render()

    def _refresh_skin_buttons(self):
        if not hasattr(self, "btn_pause_skins"):
            return
        has_anim = self.skins.has_any_animated_skin()
        self.btn_pause_skins.disabled = not has_anim
        self.btn_pause_skins.text = "Resume Anim" if self.skins.user_paused else "Pause Anim"

    def toggle_skins_paused(self):
        self.skins.set_user_paused(not self.skins.user_paused)
        self._refresh_skin_buttons()
        self.save_settings()
        self._render_cubes()

    def clear_all_skins(self):
        self.skins.clear_all()
        self.on_skins_updated()

    def on_skins_updated(self):
        self.save_skin_settings()
        self._refresh_skin_buttons()
        self._render_cubes()

    def _on_skin_frame_updated(self, _fkey):
        self._schedule_render()

    # --------------------------------------------------------------------------
    # Original Position, Algorithm Library CRUD & Favorites
    # --------------------------------------------------------------------------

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
            self.status_lbl.text = "Save this algorithm first to add it to ★ Favorites."
            return
        now_fav = self.toggle_favorite_key(fk)
        self.status_lbl.text = "Added to ★ Favorites." if now_fav else "Removed from ★ Favorites."

    def _update_fav_btn_ui(self):
        if hasattr(self, "fav_btn"):
            fk = self._current_alg_favorite_key()
            self.fav_btn.text = "★" if (fk and fk in self.favorites) else "☆"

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
        self.orig_front_spn.text = f"{self.orig_front} — {FACE_DEFS[self.orig_front]['label']}"
        self._updating_combos = False
        self._update_orig_top_options()

    def _update_orig_top_options(self):
        self._updating_combos = True
        v_F = FACE_DEFS[self.orig_front]["normal"]
        valid_tops = [f for f in FACE_ORDER if vec_dot(FACE_DEFS[f]["normal"], v_F) == 0]
        choices = [f"{f} — {FACE_DEFS[f]['label']}" for f in valid_tops]
        self.orig_top_spn.values = choices
        if self.orig_top not in valid_tops:
            self.orig_top = valid_tops[0]
        self.orig_top_spn.text = f"{self.orig_top} — {FACE_DEFS[self.orig_top]['label']}"
        self._updating_combos = False

    def _on_orig_front_selected(self, text):
        if self._updating_combos or not text:
            return
        self.orig_front = text[0]
        self._update_orig_top_options()
        self._update_outputs(reset_cube=False)
        self._render_cubes()
        self.save_settings()

    def _on_orig_top_selected(self, text):
        if self._updating_combos or not text:
            return
        self.orig_top = text[0]
        self._update_outputs(reset_cube=False)
        self._render_cubes()
        self.save_settings()

    def _start_add_mode(self, target_cat):
        self.active_alg_ref = ("add", target_cat)
        self.alg_menu_btn.text = f"{target_cat} ▸ + New Algorithm  ▾"
        self._update_fav_btn_ui()
        self.name_input.text = ""
        self._set_alg_input_text("")
        self.save_btn.text = f"Add to {target_cat}"
        self.del_btn.disabled = True
        self.status_lbl.text = f"Enter Name & Algorithm, then tap 'Add to {target_cat}'."
        self._switch_bottom_tab("algorithm")
        self._update_outputs()

    def _select_alg_entry(self, kind, *args):
        if kind == "custom":
            idx = args[0]
            item = self.custom_algs[idx]
            self.active_alg_ref = ("custom", idx)
            self.alg_menu_btn.text = f"Custom ▸ {item['name']}  ▾"
            self.name_input.text = item["name"]
            self._set_alg_input_text(item["alg"])
            self.save_btn.text = "Update Alg"
            self.del_btn.disabled = False
            self.status_lbl.text = ""
        elif kind == "user_basic":
            idx = args[0]
            item = self.user_basics[idx]
            self.active_alg_ref = ("user_basic", idx)
            self.alg_menu_btn.text = f"Basics ▸ {item['name']}  ▾"
            self.name_input.text = item["name"]
            self._set_alg_input_text(item["alg"])
            self.save_btn.text = "Update Alg"
            self.del_btn.disabled = False
            self.status_lbl.text = ""
        else:
            cat, name, alg = args
            self.active_alg_ref = ("locked", cat, name, alg)
            self.alg_menu_btn.text = f"{cat} ▸ {name}  ▾"
            self.name_input.text = name
            self._set_alg_input_text(alg)
            self.save_btn.text = "Save Copy to Custom"
            self.del_btn.disabled = True
            self.status_lbl.text = "Built-in (locked). Edit freely or save a copy to Custom."

        self._last_setup_was_inverse = False
        self._update_fav_btn_ui()
        self._update_outputs()
        self.save_settings()

    def _set_alg_input_text(self, val):
        self._updating_alg_widget = True
        self.alg_text_input.text = val
        self._updating_alg_widget = False

    def _on_alg_widget_modified(self, _inst, _val):
        if self._updating_alg_widget:
            return
        self._check_dirty_state()
        self._update_outputs()

    def _check_dirty_state(self):
        ref = self.active_alg_ref
        if ref[0] == "custom" and 0 <= ref[1] < len(self.custom_algs):
            it = self.custom_algs[ref[1]]
            dirty = (self.name_input.text != it["name"]) or (self.alg_text_input.text != it["alg"])
            self.status_lbl.text = "* Unsaved edits — tap 'Update Alg'" if dirty else ""
        elif ref[0] == "user_basic" and 0 <= ref[1] < len(self.user_basics):
            it = self.user_basics[ref[1]]
            dirty = (self.name_input.text != it["name"]) or (self.alg_text_input.text != it["alg"])
            self.status_lbl.text = "* Unsaved edits — tap 'Update Alg'" if dirty else ""

    def _on_save_or_update_alg(self):
        name = self.name_input.text.strip()
        alg = self.alg_text_input.text.strip()
        if not name:
            self.status_lbl.text = "Please enter an algorithm name."
            return
        ref = self.active_alg_ref
        if ref[0] == "add":
            cat = ref[1]
            target = self.user_basics if cat == "Basics" else self.custom_algs
            target.append({"name": name, "alg": alg})
            self.save_custom_library()
            self._select_alg_entry("user_basic" if cat == "Basics" else "custom", len(target) - 1)
            self.status_lbl.text = f"Added '{name}' to {cat}."
        elif ref[0] == "custom" and 0 <= ref[1] < len(self.custom_algs):
            self.custom_algs[ref[1]] = {"name": name, "alg": alg}
            self.save_custom_library()
            self._select_alg_entry("custom", ref[1])
            self.status_lbl.text = f"Updated '{name}'."
        elif ref[0] == "user_basic" and 0 <= ref[1] < len(self.user_basics):
            self.user_basics[ref[1]] = {"name": name, "alg": alg}
            self.save_custom_library()
            self._select_alg_entry("user_basic", ref[1])
            self.status_lbl.text = f"Updated '{name}'."
        elif ref[0] == "locked":
            copy_name = name if name != ref[2] else f"{name} (Custom)"
            self.custom_algs.append({"name": copy_name, "alg": alg})
            self.save_custom_library()
            self._select_alg_entry("custom", len(self.custom_algs) - 1)
            self.status_lbl.text = f"Saved copy '{copy_name}' to Custom."

    def _on_delete_alg(self):
        ref = self.active_alg_ref
        if ref[0] == "custom" and 0 <= ref[1] < len(self.custom_algs):
            target, idx, cat = self.custom_algs, ref[1], "Custom"
        elif ref[0] == "user_basic" and 0 <= ref[1] < len(self.user_basics):
            target, idx, cat = self.user_basics, ref[1], "Basics"
        else:
            return
        item_name = target[idx]["name"]

        def _confirm():
            target.pop(idx)
            self.save_custom_library()
            self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")
            self.status_lbl.text = f"Deleted '{item_name}'."

        show_confirm_popup("Confirm Delete", f"Delete '{item_name}' from {cat}?", self.get_active_scheme(), _confirm)

    def _import_algs_dialog(self):
        sc = self.get_active_scheme()

        def _chosen(path):
            ok, c_in, b_in, err = read_library_file(path)
            if not ok:
                show_message_popup("Import Error", f"Could not read file:\n{err}", sc)
                return
            self.custom_algs.extend(c_in)
            self.user_basics.extend(b_in)
            self.save_custom_library()
            show_message_popup("Import Complete", f"Imported {len(c_in)} Custom and {len(b_in)} Basic algorithm(s).", sc)

        open_file_browser_popup("Import Algorithms", sc, on_selected=_chosen, filters=["*.json", "*.csv", "*.txt", "*.md"])

    def _export_algs_dialog(self):
        sc = self.get_active_scheme()

        def _chosen(path):
            if not os.path.splitext(path)[1]:
                path += ".json"
            ok, err = write_library_file(path, self.custom_algs, self.user_basics)
            if ok:
                show_message_popup("Export Complete", f"Exported algorithms to:\n{path}", sc)
            else:
                show_message_popup("Export Error", f"Could not export:\n{err}", sc)

        open_file_browser_popup("Export Algorithms", sc, on_selected=_chosen, save_filename="rubiks_algorithms.json")

    def _reset_custom_library(self):
        def _confirm():
            self.custom_algs = [{"name": "My Example Alg", "alg": "R U R' U'\nR' F R F'"}]
            self.user_basics = []
            self.save_custom_library()
            self._select_alg_entry("locked", "Basics", "Sexy Move", "R U R' U'")

        show_confirm_popup(
            "Reset Algorithms",
            "Reset your Custom & user-added Basic algorithms back to default?",
            self.get_active_scheme(),
            _confirm,
        )

    # --------------------------------------------------------------------------
    # Live Translation Computation & Collapsible Output Cards
    # --------------------------------------------------------------------------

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

    def _toggle_output_collapse(self, key):
        self.output_collapsed[key] = not self.output_collapsed[key]
        self._resize_output_card(key)
        base_lbl = dict(OUTPUT_META)[key]
        cnt = len(self._computed_tokens[key][0]) if key in self._computed_tokens else 0
        self.output_headers[key].text = f"{'▸' if self.output_collapsed[key] else '▾'} {base_lbl} ({cnt})"

    def _resize_output_card(self, key):
        card = self.output_cards[key]
        ti = self.output_widgets[key]
        if self.output_collapsed[key]:
            ti.opacity = 0.0
            ti.disabled = True
            ti.height = 0
            card.height = dp(30) + dp(12)
        else:
            ti.opacity = 1.0
            ti.disabled = False
            lines = (ti.text or "").splitlines() or [""]
            est = sum(max(1, (len(ln) // 32) + 1) for ln in lines)
            rows = max(2, min(6, est))
            ti_h = dp(rows * (self.alg_font_size + 7) + 16)
            ti.height = ti_h
            card.height = dp(30) + ti_h + dp(16)

    def _update_outputs(self, reset_cube=True, refresh_render=True):
        orig_f = self.orig_front
        orig_t = self.orig_top
        trans_f, trans_t = self._detect_view_faces()
        self._last_trans_face = (trans_f, trans_t)

        rot_seq = relative_orientation_seq(orig_f, orig_t, trans_f, trans_t)
        rot_txt = " ".join(rot_seq) if rot_seq else "Start (0°)"
        orig_slots = orientation_basis(orig_f, orig_t)
        trans_slots = orientation_basis(trans_f, trans_t)
        vec_to_trans = {nv: nf for nf, nv in trans_slots.items()}
        mappings = " ".join(f"{of}→{vec_to_trans[orig_slots[of]]}" for of in FACE_ORDER)
        self.orient_info_lbl.text = (
            f"Rot: {rot_txt}  •  View: {FACE_DEFS[trans_f]['label']}/{FACE_DEFS[trans_t]['label']}\n"
            f"Map: {mappings}"
        )

        lines_tokens, invalid = parse_algorithm_multiline(self.alg_text_input.text, puzzle=self.puzzle)
        self.warn_lbl.text = f"Ignored ({self.puzzle}): {' '.join(invalid)}" if invalid else ""
        orig_cnt = sum(len(ln) for ln in lines_tokens)
        self.orig_move_count_lbl.text = f"{orig_cnt} {'move' if orig_cnt == 1 else 'moves'}"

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
            self.output_widgets[k].text = val
            self._resize_output_card(k)
            cnt = len(self._computed_tokens[k][0])
            arrow = "▸" if self.output_collapsed[k] else "▾"
            self.output_headers[k].text = f"{arrow} {base_labels[k]} ({cnt})"

        self._sync_playback_sequence(reset_cube=reset_cube, refresh_render=refresh_render)

    def _copy_output(self, key):
        text = self.output_widgets[key].text
        try:
            Clipboard.copy(text)
            self.status_lbl.text = f"Copied {dict(OUTPUT_META)[key]} to clipboard."
        except Exception:
            pass

    def _play_specific_output(self, key):
        lbl = KEY_TO_PLAY_LABEL.get(key)
        if not lbl:
            return
        self._syncing_ui = True
        self.play_source_label = lbl
        self.play_source_spn.text = lbl
        self._syncing_ui = False
        self._sync_playback_sequence(reset_cube=True, refresh_render=False)
        self._play_forward()

    # --------------------------------------------------------------------------
    # Full Playback Bar Engine (Clickable Tokens, Step, Play, Inverse, Loop, TPS)
    # --------------------------------------------------------------------------

    def _on_play_source_changed(self, text):
        if self._syncing_ui:
            return
        self.play_source_label = text
        self._sync_playback_sequence(reset_cube=True)

    def _on_tps_slider_changed(self, _inst, val):
        idx = max(0, min(len(TPS_STEPS) - 1, int(round(val))))
        tps = TPS_STEPS[idx]
        if tps != self.play_tps:
            self.play_tps = tps
            self.speed_lbl.text = format_tps_label(tps)
            self.save_settings()

    def _toggle_loop_playback(self):
        self.loop_playback = not self.loop_playback
        self.btn_loop.text = "Loop: ON" if self.loop_playback else "Loop: OFF"
        style_btn(self.btn_loop, self.get_active_scheme(), accent=self.loop_playback)
        self.save_settings()

    def _sync_playback_sequence(self, reset_cube=False, refresh_render=True):
        self._pause_playback(snap_anim=True)
        key = next((k for lbl, k in PLAY_SOURCES if lbl == self.play_source_label), "orig")
        tokens, frame = self._computed_tokens[key]
        self.play_tokens = list(tokens)
        self.play_frame = frame
        if reset_cube:
            self.nxn_cube.reset()
            self.play_step = 0
            self._last_setup_was_inverse = False
        else:
            self.play_step = min(self.play_step, len(self.play_tokens))
        self._update_token_display()
        if refresh_render:
            self._schedule_render()

    def _apply_playback_start_state(self):
        self.nxn_cube.reset()
        if self._last_setup_was_inverse:
            for b, m in reversed(self.play_tokens):
                axis, pred, cw_q, _ = self.nxn_cube.move_spec(
                    b, invert_modifier(m), self.play_frame[0], self.play_frame[1]
                )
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
        sc = self.get_active_scheme()
        n = len(self.play_tokens)
        self.step_status_lbl.text = f"Step {self.play_step} / {n}"
        self.token_strip.clear_widgets()

        if n == 0:
            self.token_strip.add_widget(
                Label(
                    text="(no valid moves)",
                    color=hex_to_rgba(sc["input_fg"], 0.65),
                    font_size=sp(11),
                    size_hint_x=None,
                    width=dp(140),
                )
            )
            return

        dark_in = is_color_dark(sc["input_bg"])
        done_fg = "#4ADE80" if dark_in else "#15803D"
        cur_bg = sc["accent"]
        cur_fg = contrast_fg(cur_bg)

        for idx, (b, m) in enumerate(self.play_tokens):
            tok = f"{b}{m}"
            is_done = idx < self.play_step
            is_cur = idx == self.play_step
            btn_w = max(dp(32), dp(14 + 9 * len(tok)))
            tb = Button(
                text=tok,
                background_normal="",
                background_down="",
                background_color=(0, 0, 0, 0),
                color=hex_to_rgba(cur_fg if is_cur else (done_fg if is_done else sc["input_fg"])),
                font_size=sp(12),
                bold=True,
                size_hint=(None, 1),
                width=btn_w,
            )
            bg_col = cur_bg if is_cur else sc["panel"]
            brd_col = cur_bg if is_cur else sc["border"]
            paint_bg(tb, bg_col, border_hex=brd_col, radius=dp(4))
            tb.bind(on_release=lambda _i, step=idx + 1: self._seek_playback_step(step))
            self.token_strip.add_widget(tb)

    def _apply_inverse_setup(self):
        self._pause_playback(snap_anim=True)
        self._last_setup_was_inverse = True
        self._apply_playback_start_state()
        self.play_step = 0
        self._update_token_display()
        self._render_cubes()
        self.status_lbl.text = "Applied inverse setup — tap Play ▶ to solve the case."

    def _reset_cube_playback(self):
        self._pause_playback(snap_anim=True)
        self._last_setup_was_inverse = False
        self.nxn_cube.reset()
        self.play_step = 0
        self._update_token_display()
        self._render_cubes()

    def _pause_playback(self, snap_anim=False):
        self.is_playing = False
        for attr in ("_instant_ev", "_loop_ev"):
            ev = getattr(self, attr, None)
            if ev is not None:
                ev.cancel()
                setattr(self, attr, None)
        if snap_anim and self.anim_state is not None:
            if self._anim_ev is not None:
                self._anim_ev.cancel()
                self._anim_ev = None
            self._finish_current_anim()

    def _step_forward(self):
        self._pause_playback(snap_anim=True)
        if self.play_step < len(self.play_tokens):
            self._enqueue_step(+1)

    def _step_backward(self):
        self._pause_playback(snap_anim=True)
        if self.play_step > 0:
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

    def _restart_loop_playback(self, _dt=0):
        self._loop_ev = None
        if not self.is_playing or not self.loop_playback or not self.play_tokens:
            return
        if self.play_dir == 1:
            self._apply_playback_start_state()
            self.play_step = 0
        else:
            self._apply_playback_start_state()
            for b, m in self.play_tokens:
                axis, pred, cw_q, _ = self.nxn_cube.move_spec(b, m, self.play_frame[0], self.play_frame[1])
                self.nxn_cube.apply_move(axis, pred, cw_q)
            self.play_step = len(self.play_tokens)
        self._update_token_display()
        self._render_cubes()
        self._advance_autoplay()

    def _advance_autoplay(self, _dt=0):
        self._instant_ev = None
        if not self.is_playing:
            return
        if self.play_dir == 1 and self.play_step < len(self.play_tokens):
            self._enqueue_step(+1)
        elif self.play_dir == -1 and self.play_step > 0:
            self._enqueue_step(-1)
        else:
            if self.loop_playback and self.play_tokens:
                self._loop_ev = Clock.schedule_once(self._restart_loop_playback, 0.55)
            else:
                self.is_playing = False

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
                delay_s = max(0.025, 1.0 / eff_tps)
                self._instant_ev = Clock.schedule_once(self._advance_autoplay, delay_s)
            return

        self.anim_state = {
            "axis": axis, "pred": pred, "cw_q": cw_q,
            "target_angle": target_angle, "current_angle": 0.0,
            "start_time": time.perf_counter(), "duration": 1.0 / eff_tps,
            "next_step": new_step,
            "tick_s": 0.016 if anim_mode == "smooth" else 0.033,
        }
        self._tick_animation()

    def _tick_animation(self, _dt=0):
        self._anim_ev = None
        if self.anim_state is None:
            return
        elapsed = time.perf_counter() - self.anim_state["start_time"]
        dur = self.anim_state["duration"]
        t = min(1.0, elapsed / dur) if dur > 0 else 1.0
        eased = t * t * (3.0 - 2.0 * t)
        self.anim_state["current_angle"] = self.anim_state["target_angle"] * eased
        self._render_cubes()

        if t < 1.0:
            self._anim_ev = Clock.schedule_once(self._tick_animation, self.anim_state["tick_s"])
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
    # Continuous 1-Axis Touch / Mouse Drag + Smooth Snap-on-Release
    # --------------------------------------------------------------------------

    def _reset_view_only(self):
        self._cancel_cube_snap_anim()
        self.cube_orient_mat = flat_matrix_for(self.orig_front, self.orig_top)
        self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
        self._update_outputs(reset_cube=False)
        self._render_cubes()

    def _on_left_press(self, x, y, width):
        self._cancel_cube_snap_anim()
        self.drag_start = (x, y)
        self.last_mouse = (x, y)
        self.drag_axis = None
        self.drag_angle = 0.0
        self.is_dragging = True
        main_cx = self.viewport.main_center_x_rel(width, self.show_ref_cube)
        self.drag_side = "left" if x < main_cx else "right"

    def _on_mouse_drag(self, x, y):
        if not self.is_dragging:
            return
        tot_dx = x - self.drag_start[0]
        tot_dy = y - self.drag_start[1]

        if self.drag_axis is None:
            if abs(tot_dx) < dp(5) and abs(tot_dy) < dp(5):
                return
            if abs(tot_dx) >= abs(tot_dy):
                self.drag_axis = "Y"
            else:
                self.drag_axis = "X" if self.drag_side == "left" else "Z"
            self.last_mouse = (x, y)
            return

        dx = x - self.last_mouse[0]
        dy_kivy = y - self.last_mouse[1]  # Kivy +Y is up; screen-down is -dy_kivy
        self.last_mouse = (x, y)
        sens = 0.0085 * float(self.settings.get("mouse_sens", 1.0))

        if self.drag_axis == "Y":
            self.drag_angle += dx * sens
        elif self.drag_axis == "X":
            self.drag_angle += (-dy_kivy) * sens
        elif self.drag_axis == "Z":
            self.drag_angle += dy_kivy * sens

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
        self._start_snap_release_anim(axis, cur_angle, target_angle)

    def _cancel_cube_snap_anim(self):
        if self._snap_ev is not None:
            self._snap_ev.cancel()
            self._snap_ev = None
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
            "tick_s": 0.016 if anim_mode == "smooth" else 0.033,
        }
        self._tick_snap_release()

    def _tick_snap_release(self, _dt=0):
        self._snap_ev = None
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
            self._snap_ev = Clock.schedule_once(self._tick_snap_release, st["tick_s"])
        else:
            self.cube_anim_state = None
            self.cube_orient_mat = orthonormalize_matrix(mat_mul(rot_fn(st["target"]), st["start_mat"]))
            self.rot_matrix = mat_mul(self.view_base_mat, self.cube_orient_mat)
            self._render_cubes()

    # --------------------------------------------------------------------------
    # Viewport Render Trigger
    # --------------------------------------------------------------------------

    def _schedule_render(self):
        if self._render_ev is None:
            self._render_ev = Clock.schedule_once(lambda _dt: self._do_scheduled_render(), 0)

    def _do_scheduled_render(self):
        self._render_ev = None
        self._render_cubes()

    def _render_cubes(self):
        trans_f, trans_t = self._detect_view_faces()
        if (trans_f, trans_t) != self._last_trans_face:
            self._last_trans_face = (trans_f, trans_t)
            self._update_outputs(reset_cube=False, refresh_render=False)

        sc = self.get_active_scheme()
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
            show_ref_cube=self.show_ref_cube,
        )


def main():
    RubiksCubeBasicApp().run()


if __name__ == "__main__":
    main()
