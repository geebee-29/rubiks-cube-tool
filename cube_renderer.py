# cube_renderer.py — Rubik's Cube Algorithm Translator & Solve Playback Machine 9000 (v9.1)
# Section 5: PySide6 QOpenGLWidget GPU Renderer, QPainter Fallback, 2D Skinned Cube Net & Mini 3D Cube.

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QTransform,
)
from PySide6.QtWidgets import QWidget

try:
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
    HAS_QT_OPENGL = True
except ImportError:
    QOpenGLWidget = QWidget
    HAS_QT_OPENGL = False

try:
    import OpenGL
    from OpenGL import GL
    HAS_PYOPENGL = True
    PYOPENGL_VERSION = getattr(OpenGL, "__version__", "Installed")
except ImportError:
    GL = None
    HAS_PYOPENGL = False
    PYOPENGL_VERSION = "Not Installed"

from cube_data import (
    CUBIE_BASIS,
    DEFAULT_PROJECTION,
    DEFAULT_VIEW_ELEV,
    DEFAULT_VIEW_YAW,
    FACE_DEFS,
    FACE_ORDER,
    SKIN_FACE_ORDER,
    ZOOM_MULT,
)
from cube_engine import (
    build_view_base_matrix,
    flat_matrix_for,
    mat_mul,
    mat_vec,
    rotate_axis_angle,
    vec_add,
    vec_dot,
    vec_scale,
)
from cube_io import hex_to_rgb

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
        except Exception:
            self._gl_ready = False
            self._gl_failed = True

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
        base_factor = (0.30 if not is_persp else 0.275) * ZOOM_MULT
        main_cx = self.main_center_x(w, self.show_ref_cube)
        main_cy = h * 0.48 if self.show_ref_cube else h * 0.48
        main_scale = min(w * (0.84 if self.show_ref_cube else 0.90), h * 0.82) * base_factor

        ref_mat = mat_mul(self.view_base_mat, flat_matrix_for(self.orig_f, self.orig_t))
        pip_box = None
        ref_cx = ref_cy = ref_scale = 0.0
        if self.show_ref_cube and w >= 240 and h >= 200:
            pip_w = max(136, min(206, int(min(w * 0.30, h * 0.35))))
            pip_h = int(pip_w * 1.06)
            pad = 12
            x1 = w - pad
            y0 = pad
            x0 = x1 - pip_w
            y1 = y0 + pip_h
            pip_box = (x0, y0, x1, y1)
            ref_cx = (x0 + x1) / 2.0
            ref_cy = y0 + 24 + (pip_h - 24) / 2.0
            ref_scale = min(pip_w, pip_h - 24) * (0.295 if not is_persp else 0.27)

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
                    pr, pg, pb = hex_to_rgb(self.pip_bg_hex)
                    GL.glEnable(GL.GL_SCISSOR_TEST)
                    GL.glScissor(sx, sy, sw, sh)
                    GL.glClearColor(pr / 255.0, pg / 255.0, pb / 255.0, 1.0)
                    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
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
            except Exception:
                try:
                    painter.endNativePainting()
                except Exception:
                    pass
                self._gl_failed = True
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
        main_letter_font = QFont("Segoe UI", max(7, int(main_scale * 0.085)), QFont.Weight.Bold)
        for lx, ly, letter in main_letters:
            self._draw_shadow_text(painter, lx, ly, letter, main_letter_font)
        if self.show_labels:
            self._draw_front_top_badges(
                painter, self.rot_matrix, self.trans_f, self.trans_t,
                main_cx, main_cy, main_scale, is_persp,
            )

        if pip_box is not None:
            x0, y0, x1, y1 = pip_box
            painter.setPen(QPen(QColor(self.border_hex), 1.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(QRectF(x0 + 0.5, y0 + 0.5, (x1 - x0) - 1.0, (y1 - y0) - 1.0))

            ref_letter_font = QFont("Segoe UI", max(6, int(ref_scale * 0.11)), QFont.Weight.Bold)
            for lx, ly, letter in ref_letters:
                self._draw_shadow_text(painter, lx, ly, letter, ref_letter_font)
            if self.show_labels:
                self._draw_front_top_badges(
                    painter, ref_mat, self.orig_f, self.orig_t,
                    ref_cx, ref_cy, ref_scale, is_persp,
                )
            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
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
            painter.fillRect(QRectF(x0, y0, x1 - x0, y1 - y0), QColor(self.pip_bg_hex))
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



