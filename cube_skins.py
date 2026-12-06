# cube_skins.py — Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 (v8.0)
# Section 4: Static Images, Animated GIF/WebP (QMovie) & Looping Video Skins (QtMultimedia).

import json
import os
import shutil
import time

from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QImage, QMovie

try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
    HAS_MULTIMEDIA = True
except ImportError:
    QAudioOutput = QMediaPlayer = QVideoSink = None
    HAS_MULTIMEDIA = False

from cube_data import (
    ANIM_IMAGE_EXTS,
    FACE_DEFS,
    SKIN_FACE_ORDER,
    SKIN_MEDIA_EXTS,
    VIDEO_EXTS,
)

# ==============================================================================
# SECTION 4: cube_skins (Static Images + Animated GIF/WebP + MP4 Video Skins)
# Uses Qt native QImage, QMovie, and QMediaPlayer + QVideoSink.
# ==============================================================================

class SkinManager(QObject):
    """Manages per-face static images, animated GIF/WebP (QMovie), and looping videos (QMediaPlayer)."""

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
        self.anim_res = 512
        self.anim_fps = 30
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

    def set_anim_settings(self, anim_res=512, anim_fps=30):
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
        if not path or not os.path.exists(path):
            self.clear_face(fkey)
            return False, "File not found."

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

        # 2. Potentially animated image (.gif, .webp)
        if ext in ANIM_IMAGE_EXTS:
            movie = QMovie(path, parent=self)
            if movie.isValid() and movie.frameCount() != 1:
                movie.setCacheMode(QMovie.CacheMode.CacheNone)
                info["path"] = path
                info["media_type"] = "gif"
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

        # 3. Static image (.jpg, .png, .bmp, single-frame .gif/.webp)
        raw = QImage(path)
        if raw.isNull():
            self.clear_face(fkey)
            return False, "Unsupported or corrupted image file."

        info["path"] = path
        info["media_type"] = "image"
        info["version"] += 1
        ok = self._store_frame_image(fkey, raw, self.static_res, smooth=True, check_alpha=True)
        if not ok:
            self.clear_face(fkey)
            return False, "Failed to prepare image."
        return True, "Loaded image"

    def _on_gif_frame(self, fkey):
        info = self.faces[fkey]
        movie = info["movie"]
        if movie is None:
            return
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
        for fn in os.listdir(folder):
            stem, ext = os.path.splitext(fn)
            if ext.lower() in SKIN_MEDIA_EXTS:
                files[stem.lower()] = os.path.join(folder, fn)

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


