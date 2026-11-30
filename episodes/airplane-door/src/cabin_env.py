"""
cabin_env.py — V14 Commercial Narrow-Body Cabin (Airbus A321 / Boeing 737), Dual-Altitude Sky,
Scrolling Storm Cumulonimbus, 700 ft Runway Approach & Cinema Lighting Rig
for Episode #17: "What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps, 1800 frames).

Public API:
    build_environment(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]

Key V14 Guarantees:
  - Curved cylindrical fuselage (`Y = -4.6..+4.6`, centered `(0, 1.15)`, `R_IN = 1.84m`, `R_OUT = 1.98m`)
    with a genuine parametric cutout on the port (`-X`) side for the Type-I Exit Door (`Y = -0.415..+0.415`,
    `Z = 0.035..1.885`) plus 16 rounded-oval borosilicate passenger windows (Shadow-Ray bypass enabled).
  - Dual-mode `M.make_fuselage_xray_mat(...)` on port exterior skin, livery stripes, interior liner, and
    door-zone overhead bin, animated via `C.fuselage_xray_at(f)` (`0.0 -> 0.92` in Beats 2-3).
  - Multi-part anti-toy interior: woven aisle carpet, ribbed aluminum door threshold kickplate, warm-amber
    floor-path LED strips (`X = +-0.28`), contoured commercial airline seat banks including a dedicated
    port exit-row seat (`Env_SeatRow_Port_Exit`, cushion at `(-1.10, -1.46, 0.44)`, backrest at `Y=-1.68`)
    for `Seated_Passenger_B` while keeping all camera sightlines 100% unobstructed, forward port galley &
    folded crew jumpseat partition (`Y = +1.35`), starboard half-glass cabin divider, curved overhead bins
    with release latches & PSUs, sapphire ceiling cove LEDs, and luminous crimson `"EXIT"` sign at
    `C.EXIT_SIGN_POS = (-1.42, 0.0, 2.04)`.
  - Dual-altitude World sky (true mapped `Generated.Z` horizon gradient for both luminous midnight-sapphire
    storm night & rich 3-stop twilight-apricot-dusk sunset) + backlit storm cumulonimbus banks behind
    Beat 3's 3-Cybertruck sightline (`X = +12..+26, Y = +6..+24, Z = -4..+12`) + sunset-lit puffy cumulus
    banks & glowing amber/white 700 ft runway approach light rows (`Z = -22.0`) visible outside the open door.
  - Sculpted AgX-safe V14 moody Rembrandt cabin lighting (`Env_Cabin_WarmVestibuleKey`, `Env_Porthole_CyanRim`,
    `Env_Doorway_GoldenRim`), animated `0.42m` softbox `Env_Passenger_EyeCatchlight` (`22 W`,
    `diffuse_factor = 0.06`, `specular_factor = 1.65`) quaternion-tracking `C.actor_eyes_world_at(f)`,
    and dedicated `Env_Exterior_Rim_Light` illuminating the 3 stainless-steel Cybertrucks in Beats 2-4.
  - 100% Blender 5.3.0 compliant: materials appended BEFORE `bm.to_mesh(mesh)`, explicit `ShaderNodeMix`
    typed socket indices, `C.iter_action_fcurves()` for Slotted Actions.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_THIS_FILE = Path(__file__).resolve()
_EPISODE_SRC = str(_THIS_FILE.parent)
_REPO_ROOT_SRC = str(_THIS_FILE.parents[3] / "src")
for _p in (_EPISODE_SRC, _REPO_ROOT_SRC):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import airplane_contract as C  # noqa: E402
import airplane_materials as M  # noqa: E402


# ============================================================================
# SHARED COLLECTION, BMESH, FONT & BLENDER 5.3 ANIMATION HELPERS
# ============================================================================
def _link_obj(obj: bpy.types.Object, col: bpy.types.Collection | None = None) -> bpy.types.Object:
    target = col if col is not None else bpy.context.scene.collection
    for c in list(obj.users_collection):
        if c != target:
            c.objects.unlink(obj)
    if obj.name not in target.objects:
        target.objects.link(obj)
    return obj


def _aim_quat(src: tuple[float, float, float], dst: tuple[float, float, float]) -> Quaternion:
    d = Vector(dst) - Vector(src)
    if d.length < 1e-6:
        return Quaternion((1.0, 0.0, 0.0, 0.0))
    return d.normalized().to_track_quat("-Z", "Y")


def _aim_euler(src: tuple[float, float, float], dst: tuple[float, float, float]) -> Euler:
    return _aim_quat(src, dst).to_euler("XYZ")


def _finalize_bmesh(
    bm: bmesh.types.BMesh,
    name: str,
    col: bpy.types.Collection,
    materials: list[bpy.types.Material] | None = None,
    smooth: bool = True,
    recalc_normals: bool = True,
    parent: bpy.types.Object | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Convert BMesh -> Mesh -> Object with V14 material-slot-before-to_mesh rule."""
    if recalc_normals and len(bm.faces) > 0:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if materials:
        for mat in materials:
            mesh.materials.append(mat)

    bm.to_mesh(mesh)
    bm.free()

    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if parent is not None:
        obj.parent = parent
    _link_obj(obj, col)
    return obj


def _set_fcurve_interp(anim_target: Any, interp: str = "LINEAR", prefix: str | None = None) -> None:
    """Set F-curve interpolation using Blender 5.x Slotted Action iterator."""
    ad = getattr(anim_target, "animation_data", None)
    if not ad or not ad.action:
        return
    for fc in C.iter_action_fcurves(ad.action):
        if prefix is not None and not fc.data_path.startswith(prefix):
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def _key_visibility(
    obj: bpy.types.Object,
    visible_ranges: list[tuple[int, int]],
    total_frames: int,
) -> None:
    """Keyframe hide_viewport & hide_render strictly with CONSTANT interpolation."""
    frames = {1, total_frames}
    for s, e in visible_ranges:
        if s > 1:
            frames.add(s - 1)
        frames.add(s)
        frames.add(e)
        if e < total_frames:
            frames.add(e + 1)

    for f in sorted(frames):
        if 1 <= f <= total_frames:
            vis = any(s <= f <= e for s, e in visible_ranges)
            obj.hide_viewport = not vis
            obj.hide_render = not vis
            obj.keyframe_insert("hide_viewport", frame=f)
            obj.keyframe_insert("hide_render", frame=f)

    _set_fcurve_interp(obj, "CONSTANT", prefix="hide_")


def _add_box(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_index: int = 0,
    rot_euler: tuple[float, float, float] | None = None,
    bevel_width: float = 0.0,
    bevel_segments: int = 2,
) -> list[bmesh.types.BMFace]:
    """Create a beveled box (optionally rotated) inside an existing BMesh."""
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=Vector(size), verts=tmp.verts)
    if bevel_width > 0.0:
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=bevel_width,
            segments=bevel_segments,
            affect="EDGES",
            clamp_overlap=True,
        )
    if rot_euler is not None:
        bmesh.ops.rotate(tmp, matrix=Euler(rot_euler, "XYZ").to_matrix(), verts=tmp.verts)
    bmesh.ops.translate(tmp, vec=Vector(center), verts=tmp.verts)

    vert_map = {v: bm.verts.new(v.co) for v in tmp.verts}
    faces = []
    for f in tmp.faces:
        nf = bm.faces.new([vert_map[v] for v in f.verts])
        nf.material_index = mat_index
        faces.append(nf)
    tmp.free()
    return faces


def _add_cyl(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    r0: float,
    r1: float,
    segments: int = 16,
    cap_ends: bool = True,
    mat_index: int = 0,
) -> None:
    """Create a cylinder/frustum segment from p0 to p1 inside an existing BMesh."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-6:
        return
    mid = (v0 + v1) * 0.5
    rot = dv.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    mat = Matrix.Translation(mid) @ rot

    tmp = bmesh.new()
    bmesh.ops.create_cone(
        tmp,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=r0,
        radius2=r1,
        depth=length,
        matrix=mat,
    )
    vert_map = {v: bm.verts.new(v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vert_map[v] for v in f.verts])
        nf.material_index = mat_index
    tmp.free()


def _load_bold_font() -> bpy.types.VectorFont | None:
    """Load bundled DejaVuSans-Bold.ttf for crisp aircraft EXIT signage."""
    candidates = [
        _THIS_FILE.parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        _THIS_FILE.parents[3] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for p in candidates:
        if p.exists():
            try:
                return bpy.data.fonts.load(str(p), check_existing=True)
            except Exception:
                pass
    return None


def _cyl_pt(r: float, theta: float, y: float) -> tuple[float, float, float]:
    """Point on fuselage cylinder centered at (FUSELAGE_CENTER_X, FUSELAGE_CENTER_Z)."""
    return (
        C.FUSELAGE_CENTER_X + r * math.cos(theta),
        y,
        C.FUSELAGE_CENTER_Z + r * math.sin(theta),
    )


def _port_theta_for_z(z: float, r: float = 1.91) -> float:
    """Angle on port (-X) fuselage cylinder (`theta in [pi/2, 3*pi/2]`) for height `z`."""
    s = C.clamp((z - C.FUSELAGE_CENTER_Z) / r, -0.96, 0.96)
    return math.pi - math.asin(s)


def _stbd_theta_for_z(z: float, r: float = 1.91) -> float:
    """Angle on starboard (+X) fuselage cylinder (`theta in [-pi/2, +pi/2]`) for height `z`."""
    s = C.clamp((z - C.FUSELAGE_CENTER_Z) / r, -0.96, 0.96)
    return math.asin(s)


def _merge_sorted_unique(vals: list[float], tol: float = 1e-4) -> list[float]:
    s = sorted(vals)
    out: list[float] = []
    for v in s:
        if not out or abs(v - out[-1]) > tol:
            out.append(v)
    return out


# ============================================================================
# 1. AIRBUS A321 / BOEING 737 FUSELAGE HULL, CUTOUTS, WINDOWS, RIBS & WING
# ============================================================================
WINDOW_Y_CENTERS: tuple[float, ...] = (-3.85, -3.18, -2.52, -1.35, +1.35, +2.10, +2.85, +3.60)
WINDOW_HALF_Y = 0.13
WINDOW_Z_BOT = 1.07
WINDOW_Z_TOP = 1.41
DOOR_CUT_Y_HALF = 0.415
DOOR_CUT_Z_BOT = 0.035
DOOR_CUT_Z_TOP = 1.885
FUSELAGE_Y_MIN = -4.60
FUSELAGE_Y_MAX = +4.60


def _build_fuselage_half(
    col: bpy.types.Collection,
    root: bpy.types.Object,
    side: str,
    materials: list[bpy.types.Material],
) -> bpy.types.Object:
    """
    Build either the port (`side="port"`, X <= 0) or starboard (`side="starboard"`, X >= 0)
    curved cylindrical fuselage shell (`R_IN=1.84m`, `R_OUT=1.98m`) with:
      - Exact precision cutout for the Type-I Exit Door on port (`Y=-0.415..+0.415`, `Z=0.035..1.885`)
      - Exact precision cutouts for 8 passenger windows per side (`WINDOW_Y_CENTERS`)
      - Solid 14 cm bridged jamb/frame thickness around every cutout (zero paper-thin edges!)
      - Multi-material livery: 0=white-silver upper, 1=midnight-navy belly, 2=crimson cheatline,
        3=ivory interior sidewall liner, 4=brushed aluminum cutout jamb/frame.
    """
    r_in = C.FUSELAGE_RADIUS_IN
    r_out = C.FUSELAGE_RADIUS_OUT
    r_mid = 0.5 * (r_in + r_out)

    # Exact Y grid stations including door edges & every passenger window opening
    y_stations = [FUSELAGE_Y_MIN + i * 0.46 for i in range(21)]
    y_stations.extend([-0.55, -DOOR_CUT_Y_HALF, +DOOR_CUT_Y_HALF, +0.55])
    for yc in WINDOW_Y_CENTERS:
        y_stations.extend([yc - WINDOW_HALF_Y, yc + WINDOW_HALF_Y])
    ys = _merge_sorted_unique([C.clamp(y, FUSELAGE_Y_MIN, FUSELAGE_Y_MAX) for y in y_stations], tol=0.015)

    # Exact angular stations including door Z bounds, window Z bounds & livery cheatline bands
    if side == "port":
        t_start = 0.5 * math.pi
        t_end = 1.5 * math.pi
        thetas = [t_start + (t_end - t_start) * i / 36.0 for i in range(37)]
        for z_mark in (DOOR_CUT_Z_BOT, 0.72, 0.84, 0.94, WINDOW_Z_BOT, WINDOW_Z_TOP, DOOR_CUT_Z_TOP):
            thetas.append(_port_theta_for_z(z_mark, r_mid))
        th_door_top = _port_theta_for_z(DOOR_CUT_Z_TOP, r_mid)
        th_door_bot = _port_theta_for_z(DOOR_CUT_Z_BOT, r_mid)
        th_win_top = _port_theta_for_z(WINDOW_Z_TOP, r_mid)
        th_win_bot = _port_theta_for_z(WINDOW_Z_BOT, r_mid)
    else:
        t_start = -0.5 * math.pi
        t_end = 0.5 * math.pi
        thetas = [t_start + (t_end - t_start) * i / 36.0 for i in range(37)]
        for z_mark in (0.72, 0.84, 0.94, WINDOW_Z_BOT, WINDOW_Z_TOP):
            thetas.append(_stbd_theta_for_z(z_mark, r_mid))
        th_door_top = -999.0
        th_door_bot = -999.0
        th_win_bot = _stbd_theta_for_z(WINDOW_Z_BOT, r_mid)
        th_win_top = _stbd_theta_for_z(WINDOW_Z_TOP, r_mid)

    ts = _merge_sorted_unique([C.clamp(t, t_start, t_end) for t in thetas], tol=0.012)
    ny = len(ys)
    nt = len(ts)

    def _is_cutout(iy: int, it: int) -> bool:
        ym = 0.5 * (ys[iy] + ys[iy + 1])
        tm = 0.5 * (ts[it] + ts[it + 1])
        # Port Type-I Exit Door precision cutout
        if side == "port":
            if -DOOR_CUT_Y_HALF < ym < +DOOR_CUT_Y_HALF and th_door_top < tm < th_door_bot:
                return True
            if th_win_top < tm < th_win_bot:
                for yc in WINDOW_Y_CENTERS:
                    if (yc - WINDOW_HALF_Y) < ym < (yc + WINDOW_HALF_Y):
                        return True
        else:
            if th_win_bot < tm < th_win_top:
                for yc in WINDOW_Y_CENTERS:
                    if (yc - WINDOW_HALF_Y) < ym < (yc + WINDOW_HALF_Y):
                        return True
        return False

    def _outer_mat_idx(tm: float) -> int:
        zm = C.FUSELAGE_CENTER_Z + r_out * math.sin(tm)
        if zm < 0.72:
            return 1  # Deep midnight-navy lower fuselage belly
        if 0.72 <= zm < 0.84:
            return 1  # Navy lower cheatline accent
        if 0.84 <= zm <= 0.94:
            return 2  # Crimson airline cheatline stripe
        return 0  # Brushed white-silver upper fuselage skin

    bm = bmesh.new()
    v_out: list[list[bmesh.types.BMVert]] = []
    v_in: list[list[bmesh.types.BMVert]] = []
    for iy in range(ny):
        row_o: list[bmesh.types.BMVert] = []
        row_i: list[bmesh.types.BMVert] = []
        y = ys[iy]
        for it in range(nt):
            th = ts[it]
            row_o.append(bm.verts.new(_cyl_pt(r_out, th, y)))
            row_i.append(bm.verts.new(_cyl_pt(r_in, th, y)))
        v_out.append(row_o)
        v_in.append(row_i)

    # Precompute solid grid mask
    solid: list[list[bool]] = [
        [not _is_cutout(iy, it) for it in range(nt - 1)]
        for iy in range(ny - 1)
    ]

    def _safe_face(verts: list[bmesh.types.BMVert], mat_idx: int) -> None:
        try:
            f = bm.faces.new(verts)
            f.material_index = mat_idx
        except ValueError:
            pass

    for iy in range(ny - 1):
        for it in range(nt - 1):
            if not solid[iy][it]:
                continue
            tm = 0.5 * (ts[it] + ts[it + 1])
            m_out = _outer_mat_idx(tm)
            # Outer skin quad
            _safe_face(
                [v_out[iy][it], v_out[iy + 1][it], v_out[iy + 1][it + 1], v_out[iy][it + 1]],
                m_out,
            )
            # Inner cabin wall quad (reversed winding)
            _safe_face(
                [v_in[iy][it], v_in[iy][it + 1], v_in[iy + 1][it + 1], v_in[iy + 1][it]],
                3,
            )

            # Bridge cutout boundaries cleanly to form machined 14 cm door/window jambs!
            if iy == 0 or not solid[iy - 1][it]:
                _safe_face(
                    [v_out[iy][it], v_out[iy][it + 1], v_in[iy][it + 1], v_in[iy][it]],
                    4,
                )
            if iy == ny - 2 or not solid[iy + 1][it]:
                _safe_face(
                    [v_out[iy + 1][it + 1], v_out[iy + 1][it], v_in[iy + 1][it], v_in[iy + 1][it + 1]],
                    4,
                )
            if it == 0 or not solid[iy][it - 1]:
                _safe_face(
                    [v_out[iy + 1][it], v_out[iy][it], v_in[iy][it], v_in[iy + 1][it]],
                    4,
                )
            if it == nt - 2 or not solid[iy][it + 1]:
                _safe_face(
                    [v_out[iy][it + 1], v_out[iy + 1][it + 1], v_in[iy + 1][it + 1], v_in[iy][it + 1]],
                    4,
                )

    # Remove unused vertices strictly inside cutouts
    orphan = [v for v in bm.verts if len(v.link_faces) == 0]
    if orphan:
        bmesh.ops.delete(bm, geom=orphan, context="VERTS")

    name = "Env_Fuselage_Port" if side == "port" else "Env_Fuselage_Starboard"
    return _finalize_bmesh(bm, name, col, materials=materials, smooth=True, parent=root)


def _build_structural_frames_and_exterior_details(
    col: bpy.types.Collection,
    root: bpy.types.Object,
    mat_alu_bright: bpy.types.Material,
    mat_alu_dark: bpy.types.Material,
    mat_crimson_paint: bpy.types.Material,
    mat_navy_paint: bpy.types.Material,
    mat_wing_skin: bpy.types.Material,
    mat_nav_red: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Build:
      1. `Env_Fuselage_Frames`: Circumferential Z-section aluminum airframe ribs & longitudinal
         stringers inside the 14 cm wall cavity (`R=1.855..1.965`) — dramatically exposed when
         the port skin turns into cyan Fresnel X-ray during Beats 2-3!
      2. `Env_Exterior_Details`: Exterior door surround bezel + painted red rescue outline,
         skin-panel lap-seam rib strips & fastener rows, plus far-aft swept port wing leading edge
         & engine nacelle silhouette for authentic commercial jet scale in exterior shots.
    """
    # ── 1. Internal Airframe Ribs & Stringers (skip doorway opening!) ──
    bm_fr = bmesh.new()
    rib_ys = [-4.20, -3.65, -3.10, -2.55, -2.00, -1.45, -0.95, -0.455, +0.455, +0.95, +1.45, +2.00, +2.55, +3.10, +3.65, +4.20]
    n_seg = 40
    for ry in rib_ys:
        is_door_frame = abs(abs(ry) - 0.455) < 0.02
        rib_w = 0.042 if is_door_frame else 0.024
        r0 = C.FUSELAGE_RADIUS_IN + 0.014
        r1 = C.FUSELAGE_RADIUS_OUT - 0.016
        for i in range(n_seg):
            th0 = 0.55 * math.pi + (0.90 * math.pi) * (i / n_seg)
            th1 = 0.55 * math.pi + (0.90 * math.pi) * ((i + 1) / n_seg)
            tm = 0.5 * (th0 + th1)
            p0 = Vector(_cyl_pt(0.5 * (r0 + r1), th0, ry))
            p1 = Vector(_cyl_pt(0.5 * (r0 + r1), th1, ry))
            seg_len = (p1 - p0).length
            mid = 0.5 * (p0 + p1)
            # Tangent along cylinder perimeter (in XZ plane)
            tang = (p1 - p0).normalized()
            rad = Vector((math.cos(tm), 0.0, math.sin(tm))).normalized()
            # Build crisp rib bar
            mat3 = Matrix((
                (rad.x, 0.0, tang.x),
                (rad.y, 1.0, tang.y),
                (rad.z, 0.0, tang.z),
            ))
            tmp = bmesh.new()
            bmesh.ops.create_cube(tmp, size=1.0)
            bmesh.ops.scale(tmp, vec=Vector((r1 - r0, rib_w, seg_len + 0.008)), verts=tmp.verts)
            bmesh.ops.rotate(tmp, matrix=mat3, verts=tmp.verts)
            bmesh.ops.translate(tmp, vec=mid, verts=tmp.verts)
            vmap = {v: bm_fr.verts.new(v.co) for v in tmp.verts}
            for f in tmp.faces:
                nf = bm_fr.faces.new([vmap[v] for v in f.verts])
                nf.material_index = 0 if is_door_frame else 1
            tmp.free()

    # Longitudinal stringers along port side (stopped cleanly at door frame Y = +-0.44!)
    for z_str in (0.32, 0.62, 0.94, 1.54, 1.78, 2.08):
        th = _port_theta_for_z(z_str, 1.91)
        for y0, y1 in ((FUSELAGE_Y_MIN + 0.1, -0.45), (+0.45, FUSELAGE_Y_MAX - 0.1)):
            p0 = _cyl_pt(1.915, th, y0)
            p1 = _cyl_pt(1.915, th, y1)
            _add_cyl(bm_fr, p0, p1, 0.011, 0.011, segments=8, cap_ends=True, mat_index=1)

    frames_obj = _finalize_bmesh(
        bm_fr,
        "Env_Fuselage_Frames",
        col,
        materials=[mat_alu_bright, mat_alu_dark],
        smooth=False,
        parent=root,
    )

    # ── 2. Exterior Details: Door Surround Bezel, Rivet Seams, Rescue Markings & Swept Port Wing ──
    bm_ex = bmesh.new()
    r_skin = C.FUSELAGE_RADIUS_OUT + 0.004
    th_top = _port_theta_for_z(DOOR_CUT_Z_TOP, 1.91)
    th_bot = _port_theta_for_z(DOOR_CUT_Z_BOT, 1.91)

    # Beveled machined aluminum exterior door bezel & outer crimson rescue-cut outline
    for offset_y, mat_i, thick in ((0.016, 0, 0.012), (0.048, 2, 0.005)):
        # Vertical aft & forward bezel rails along curve
        for sign in (-1.0, 1.0):
            yy = sign * (DOOR_CUT_Y_HALF + offset_y)
            segs = 18
            for k in range(segs):
                a0 = th_top - offset_y * 0.4 + (th_bot - th_top + offset_y * 0.8) * (k / segs)
                a1 = th_top - offset_y * 0.4 + (th_bot - th_top + offset_y * 0.8) * ((k + 1) / segs)
                _add_cyl(bm_ex, _cyl_pt(r_skin, a0, yy), _cyl_pt(r_skin, a1, yy), thick, thick, segments=8, mat_index=mat_i)
        # Top & bottom horizontal bezel rails
        for th_edge in (th_top - offset_y * 0.45, th_bot + offset_y * 0.45):
            y_l = -(DOOR_CUT_Y_HALF + offset_y)
            y_r = +(DOOR_CUT_Y_HALF + offset_y)
            _add_cyl(bm_ex, _cyl_pt(r_skin, th_edge, y_l), _cyl_pt(r_skin, th_edge, y_r), thick, thick, segments=8, mat_index=mat_i)

    # Circumferential fuselage skin lap-joint seam bands + micro-rivet beads outside port skin
    for sy in (-3.22, -2.48, -1.72, -0.92, +0.92, +1.72, +2.48, +3.22):
        segs = 28
        for k in range(segs):
            a0 = 0.60 * math.pi + 0.80 * math.pi * (k / segs)
            a1 = 0.60 * math.pi + 0.80 * math.pi * ((k + 1) / segs)
            _add_cyl(bm_ex, _cyl_pt(r_skin, a0, sy), _cyl_pt(r_skin, a1, sy), 0.0032, 0.0032, segments=6, mat_index=1)

    # Subtle Swept Port Wing Leading Edge & Under-Wing Engine Nacelle (Z <= +0.06, Y <= -1.95 -> 100% clear of all cameras & 5 SUVs!)
    # Wing root chord spans Y = -1.95..-4.95 at X = -1.75, sweeping aft to Y = -5.6..-7.4 at X = -10.5 with +4.5° dihedral
    wing_stations = [
        # (x, y_le, y_te, z_mid, half_thick)
        (-1.75, -1.98, -4.85, -0.26, 0.22),
        (-3.60, -2.85, -5.35, -0.18, 0.17),
        (-6.20, -4.08, -6.10, -0.05, 0.12),
        (-9.40, -5.60, -7.05, +0.12, 0.075),
        (-11.20, -6.45, -7.55, +0.24, 0.048),
    ]
    n_prof = 12
    wing_rings: list[list[bmesh.types.BMVert]] = []
    for wx, yle, yte, wz, ht in wing_stations:
        chord = yle - yte  # positive (> 0)
        ring: list[bmesh.types.BMVert] = []
        for ip in range(n_prof):
            ang = 2.0 * math.pi * ip / n_prof
            # Airfoil-like profile: u in [0..1] from LE (yle) to TE (yte)
            u = 0.5 * (1.0 - math.cos(ang))
            yy = yle - u * chord
            # NACA-inspired camber & taper toward trailing edge
            thick_env = math.sin(ang) * (1.0 - 0.52 * u) * ht
            camber = 0.18 * ht * math.sin(math.pi * u)
            zz = wz + camber + thick_env
            ring.append(bm_ex.verts.new((wx, yy, zz)))
        wing_rings.append(ring)

    for ir in range(len(wing_rings) - 1):
        rA = wing_rings[ir]
        rB = wing_rings[ir + 1]
        for ip in range(n_prof):
            ip2 = (ip + 1) % n_prof
            f = bm_ex.faces.new([rA[ip], rA[ip2], rB[ip2], rB[ip]])
            # Polished metallic leading-edge anti-ice slat on forward-most faces
            f.material_index = 0 if ip in (0, 1, n_prof - 1) else 4
    # Cap wingtip + subtle sharklet winglet
    bm_ex.faces.new(wing_rings[-1]).material_index = 3
    _add_box(bm_ex, (-11.35, -7.12, +0.72), (0.06, 0.82, 1.05), mat_index=3, rot_euler=(-0.22, -0.20, 0.12), bevel_width=0.015)
    # Wingtip red port navigation beacon
    _add_box(bm_ex, (-11.24, -6.46, +0.26), (0.08, 0.14, 0.06), mat_index=5, bevel_width=0.01)

    # Under-wing turbofan engine nacelle silhouette at X = -4.25, Y = -2.75..-4.65, Z = -0.95
    _add_cyl(bm_ex, (-4.25, -2.55, -0.92), (-4.25, -4.55, -0.96), 0.64, 0.54, segments=24, cap_ends=True, mat_index=4)
    _add_cyl(bm_ex, (-4.25, -2.48, -0.92), (-4.25, -2.62, -0.92), 0.65, 0.65, segments=24, cap_ends=False, mat_index=0)
    # Engine pylon strut
    _add_box(bm_ex, (-4.25, -3.35, -0.45), (0.20, 1.45, 0.55), mat_index=4, bevel_width=0.02)

    exterior_obj = _finalize_bmesh(
        bm_ex,
        "Env_Exterior_Details",
        col,
        materials=[mat_alu_bright, mat_alu_dark, mat_crimson_paint, mat_navy_paint, mat_wing_skin, mat_nav_red],
        smooth=True,
        parent=root,
    )
    return frames_obj, exterior_obj


def _build_passenger_windows(
    col: bpy.types.Collection,
    root: bpy.types.Object,
    mat_glass: bpy.types.Material,
    mat_trim_alu: bpy.types.Material,
    mat_ivory_reveal: bpy.types.Material,
    mat_shade: bpy.types.Material,
) -> bpy.types.Object:
    """
    Build all 16 rounded-oval commercial passenger windows (8 port + 8 starboard) with:
      - Beveled brushed-aluminum exterior oval bezel
      - Sculpted warm-ivory interior window reveal closing the rounded stadium corners
      - Multi-pane borosilicate glass pane (`M.make_borosilicate_glass`, Shadow-Ray bypass!)
      - Partially-raised pleated window shade at varied heights for natural lived-in realism.
    """
    bm = bmesh.new()
    r_in = C.FUSELAGE_RADIUS_IN
    r_out = C.FUSELAGE_RADIUS_OUT
    r_glass = 0.5 * (r_in + r_out) + 0.025
    zc = 0.5 * (WINDOW_Z_BOT + WINDOW_Z_TOP)
    half_z = 0.5 * (WINDOW_Z_TOP - WINDOW_Z_BOT)  # 0.17m
    half_y = WINDOW_HALF_Y                        # 0.13m

    rng = random.Random(1707)
    n_oval = 24

    for side in ("port", "starboard"):
        sign_x = -1.0 if side == "port" else +1.0
        for idx, yc in enumerate(WINDOW_Y_CENTERS):
            # Rounded stadium / superellipse oval profile (`p=2.6`)
            outer_pts_o: list[bmesh.types.BMVert] = []
            inner_pts_o: list[bmesh.types.BMVert] = []
            outer_pts_i: list[bmesh.types.BMVert] = []
            inner_pts_i: list[bmesh.types.BMVert] = []
            glass_pts: list[bmesh.types.BMVert] = []

            for k in range(n_oval):
                ang = 2.0 * math.pi * k / n_oval
                ca = math.cos(ang)
                sa = math.sin(ang)
                # Superellipse oval (authentic A321 / B737 rounded rectangle-oval)
                sc = math.copysign(abs(ca) ** 0.72, ca)
                ss = math.copysign(abs(sa) ** 0.72, sa)
                dy_in = sc * (half_y - 0.018)
                dz_in = ss * (half_z - 0.018)
                dy_out = sc * (half_y + 0.016)
                dz_out = ss * (half_z + 0.016)

                def _wpt(r: float, dy: float, dz: float) -> tuple[float, float, float]:
                    z = zc + dz
                    th = _port_theta_for_z(z, r) if side == "port" else _stbd_theta_for_z(z, r)
                    return _cyl_pt(r, th, yc + dy)

                outer_pts_o.append(bm.verts.new(_wpt(r_out + 0.006, dy_out, dz_out)))
                inner_pts_o.append(bm.verts.new(_wpt(r_out + 0.004, dy_in, dz_in)))
                outer_pts_i.append(bm.verts.new(_wpt(r_in - 0.005, dy_out, dz_out)))
                inner_pts_i.append(bm.verts.new(_wpt(r_in - 0.004, dy_in, dz_in)))
                glass_pts.append(bm.verts.new(_wpt(r_glass, dy_in * 1.04, dz_in * 1.04)))

            for k in range(n_oval):
                k2 = (k + 1) % n_oval
                # Exterior metallic oval bezel face
                f1 = bm.faces.new([outer_pts_o[k], outer_pts_o[k2], inner_pts_o[k2], inner_pts_o[k]])
                f1.material_index = 1
                # Deep oval reveal wall bridging exterior to interior
                f2 = bm.faces.new([inner_pts_o[k], inner_pts_o[k2], inner_pts_i[k2], inner_pts_i[k]])
                f2.material_index = 2
                # Interior ivory sculpted reveal flange
                f3 = bm.faces.new([inner_pts_i[k], inner_pts_i[k2], outer_pts_i[k2], outer_pts_i[k]])
                f3.material_index = 2

            # Glass pane polygon
            fg = bm.faces.new(glass_pts)
            fg.material_index = 0

            # Partially lowered pull-down window shade on select windows (never fully closed!)
            shade_drop = rng.uniform(0.04, 0.11) if idx % 2 == 0 else 0.045
            z_sh_bot = WINDOW_Z_TOP - shade_drop
            z_sh_mid = 0.5 * (WINDOW_Z_TOP + z_sh_bot)
            th_sh = _port_theta_for_z(z_sh_mid, r_in + 0.02) if side == "port" else _stbd_theta_for_z(z_sh_mid, r_in + 0.02)
            sh_pos = _cyl_pt(r_in + 0.025, th_sh, yc)
            _add_box(bm, sh_pos, (0.008, 2.0 * half_y - 0.03, shade_drop), mat_index=3, bevel_width=0.002)
            # Tiny shade finger-pull tab
            tab_pos = (sh_pos[0] - sign_x * 0.008, yc, z_sh_bot + 0.008)
            _add_box(bm, tab_pos, (0.012, 0.045, 0.012), mat_index=1, bevel_width=0.002)

    return _finalize_bmesh(
        bm,
        "Env_Passenger_Windows",
        col,
        materials=[mat_glass, mat_trim_alu, mat_ivory_reveal, mat_shade],
        smooth=True,
        parent=root,
    )


# ============================================================================
# 2. CABIN FLOOR, WOVEN CARPET, THRESHOLD KICKPLATE & EMERGENCY FLOOR LEDS
# ============================================================================
def _build_cabin_floor(
    col: bpy.types.Collection,
    root: bpy.types.Object,
    mat_carpet_aisle: bpy.types.Material,
    mat_carpet_side: bpy.types.Material,
    mat_vestibule_mat: bpy.types.Material,
    mat_alu_kickplate: bpy.types.Material,
    mat_led_amber: bpy.types.Material,
    mat_dark_trim: bpy.types.Material,
    mat_caution_yellow: bpy.types.Material,
) -> bpy.types.Object:
    """
    Build grounded cabin floor at Z=0.00 (with sub-floor structural deck), textured woven aisle carpet,
    ribbed brushed-aluminum Type-I door threshold kickplate, dark non-slip vestibule standing pad,
    twin metallic seat-track rails, and glowing warm-amber emergency floor-path LED strips at X = +-0.28m.
    """
    bm = bmesh.new()
    y_len = FUSELAGE_Y_MAX - FUSELAGE_Y_MIN

    # Structural sub-floor slab (prevents any light leaks from below)
    _add_box(bm, (0.0, 0.0, -0.14), (3.12, y_len, 0.276), mat_index=5)

    # Side woven dark-slate cabin carpet under seat zones (X = -1.52..-0.29 and +0.29..+1.52)
    _add_box(bm, (-0.905, 0.0, -0.006), (1.23, y_len, 0.012), mat_index=1)
    _add_box(bm, (+0.905, 0.0, -0.006), (1.23, y_len, 0.012), mat_index=1)

    # Center charcoal-blue aisle runner carpet (`X = -0.27..+0.27`)
    _add_box(bm, (0.0, 0.0, -0.004), (0.54, y_len, 0.010), mat_index=0)

    # Recessed non-slip textured vestibule entry pad where passenger stands (`ACTOR_POS = (-0.96, +0.02, 0.00)`)
    _add_box(bm, (-0.75, 0.0, 0.0008), (0.90, 1.18, 0.003), mat_index=2, bevel_width=0.001)

    # Recessed Brushed-Aluminum Door Threshold Kickplate (`X = -1.72..-1.20`, `Y = -0.50..+0.50`)
    _add_box(bm, (-1.46, 0.0, 0.002), (0.54, 1.00, 0.006), mat_index=3, bevel_width=0.0015)
    # 12 machined longitudinal anti-slip metallic tread ribs on kickplate
    for k in range(12):
        rx = -1.68 + k * 0.040
        _add_box(bm, (rx, 0.0, 0.006), (0.012, 0.92, 0.0035), mat_index=3, bevel_width=0.001)
    # High-contrast aviation caution strip along inner edge of threshold kickplate
    _add_box(bm, (-1.195, 0.0, 0.004), (0.024, 0.98, 0.004), mat_index=6, bevel_width=0.001)

    # Twin recessed aluminum seat-track rails on floor (`X = +-0.52, +-1.22`)
    for sx in (-1.22, -0.52, +0.52, +1.22):
        _add_box(bm, (sx, -2.85, 0.002), (0.032, 3.30, 0.004), mat_index=3)
        _add_box(bm, (sx, +2.90, 0.002), (0.032, 3.10, 0.004), mat_index=3)

    # Glowing Warm-Amber Emergency Floor-Path LED Guide Strips along `X = +-0.28m`
    for sx in (-C.CABIN_AISLE_HALF_W, +C.CABIN_AISLE_HALF_W):
        # Extruded dark anodized rail channel
        _add_box(bm, (sx, 0.0, 0.0025), (0.026, y_len - 0.10, 0.005), mat_index=5, bevel_width=0.001)
        # Segmented luminous warm-amber LED diode bars every 0.34m
        y_cur = FUSELAGE_Y_MIN + 0.20
        while y_cur < FUSELAGE_Y_MAX - 0.20:
            _add_box(bm, (sx, y_cur, 0.0055), (0.010, 0.22, 0.0025), mat_index=4, bevel_width=0.0008)
            y_cur += 0.34

    return _finalize_bmesh(
        bm,
        "Env_Cabin_Floor",
        col,
        materials=[
            mat_carpet_aisle,
            mat_carpet_side,
            mat_vestibule_mat,
            mat_alu_kickplate,
            mat_led_amber,
            mat_dark_trim,
            mat_caution_yellow,
        ],
        smooth=False,
        parent=root,
    )


# ============================================================================
# 3. CONTOURED COMMERCIAL AIRLINE SEATS (ZERO PRIMITIVE BOXES, CAMERA-SAFE!)
# ============================================================================
def _add_airline_seat_bank(
    bm: bmesh.types.BMesh,
    row_y: float,
    side: str,
    # Material indices: 0=navy fabric, 1=white antimacassar, 2=shell plastic,
    # 3=brushed alu, 4=armrest dark leather, 5=chrome buckle
) -> None:
    """
    Build a detailed 3-abreast commercial narrow-body airline seat bank at `row_y` facing +Y:
      - Aluminum floor legs, mounting cleats & under-seat baggage crossbar (exact Z=0.00 contact!)
      - Contoured cushioned seat pan with waterfall front bolster
      - Reclined sculpted backrest (`10 deg` aft) with side bolsters, rear composite shell,
        recessed folding tray table & rotating metallic twist-latch
      - Winged headrest draped with crisp white woven antimacassar cover
      - Padded armrests + metallic seatbelt buckles.
    """
    sign = -1.0 if side == "port" else +1.0
    # 3 seat centers across X = 0.56, 0.99, 1.42 (0.43m pitch, clear of aisle X = +-0.28!)
    seat_xs = [sign * 0.57, sign * 1.00, sign * 1.43]
    x_aisle_end = sign * 0.35
    x_wall_end = sign * 1.62
    x_mid = 0.5 * (x_aisle_end + x_wall_end)
    bank_w = abs(x_wall_end - x_aisle_end)

    # Structural under-seat twin horizontal support beams + baggage retention bar
    _add_box(bm, (x_mid, row_y - 0.08, 0.34), (bank_w - 0.08, 0.055, 0.055), mat_index=3, bevel_width=0.008)
    _add_box(bm, (x_mid, row_y + 0.14, 0.34), (bank_w - 0.08, 0.048, 0.048), mat_index=3, bevel_width=0.008)
    _add_cyl(bm, (x_aisle_end + sign * 0.05, row_y + 0.16, 0.11), (x_wall_end - sign * 0.05, row_y + 0.16, 0.11), 0.012, 0.012, segments=10, mat_index=3)

    # Twin angled aluminum A-frame legs anchored directly onto floor seat-track rails at Z=0.00
    for lx in (sign * 0.52, sign * 1.22):
        # Floor track cleat (grounded contact shadow!)
        _add_box(bm, (lx, row_y - 0.02, 0.016), (0.048, 0.42, 0.028), mat_index=3, bevel_width=0.004)
        # Front & rear diagonal leg struts
        _add_cyl(bm, (lx, row_y + 0.15, 0.025), (lx, row_y + 0.12, 0.34), 0.018, 0.018, segments=10, mat_index=3)
        _add_cyl(bm, (lx, row_y - 0.18, 0.025), (lx, row_y - 0.09, 0.34), 0.018, 0.018, segments=10, mat_index=3)

    # Individual sculpted seats
    for sx in seat_xs:
        # Seat cushion pan (contoured beveled bolster + waterfall front)
        _add_box(bm, (sx, row_y + 0.02, 0.415), (0.395, 0.44, 0.095), mat_index=0, rot_euler=(0.06, 0.0, 0.0), bevel_width=0.032)
        _add_box(bm, (sx, row_y + 0.225, 0.395), (0.39, 0.075, 0.082), mat_index=0, rot_euler=(0.45, 0.0, 0.0), bevel_width=0.026)
        # Lower seat pan polymer shroud
        _add_box(bm, (sx, row_y + 0.01, 0.365), (0.40, 0.42, 0.026), mat_index=2, bevel_width=0.006)

        # Reclined contoured seatback (`-11 deg` tilt around X -> leans aft toward -Y)
        tilt = -0.19
        _add_box(bm, (sx, row_y - 0.19, 0.74), (0.385, 0.078, 0.62), mat_index=0, rot_euler=(tilt, 0.0, 0.0), bevel_width=0.028)
        # Left & right sculpted lumbar side bolsters
        for bside in (-0.165, +0.165):
            _add_box(bm, (sx + bside, row_y - 0.165, 0.72), (0.068, 0.075, 0.50), mat_index=0, rot_euler=(tilt, 0.0, 0.0), bevel_width=0.024)

        # Hard composite rear seat shell + recessed folding tray table + metallic twist-latch
        _add_box(bm, (sx, row_y - 0.232, 0.73), (0.395, 0.024, 0.60), mat_index=2, rot_euler=(tilt, 0.0, 0.0), bevel_width=0.008)
        # Folding tray table panel
        _add_box(bm, (sx, row_y - 0.246, 0.735), (0.335, 0.016, 0.265), mat_index=2, rot_euler=(tilt, 0.0, 0.0), bevel_width=0.005)
        # Metallic rotating tray-table twist latch (unmistakable airline cabin micro-detail!)
        _add_box(bm, (sx, row_y - 0.268, 0.878), (0.042, 0.016, 0.018), mat_index=3, rot_euler=(tilt, 0.0, 0.0), bevel_width=0.003)

        # Sculpted winged headrest (`Z = 0.96..1.14`)
        _add_box(bm, (sx, row_y - 0.235, 1.035), (0.34, 0.082, 0.175), mat_index=0, rot_euler=(tilt * 0.7, 0.0, 0.0), bevel_width=0.028)
        # Angled headrest side wings
        for wside in (-1.0, 1.0):
            _add_box(
                bm,
                (sx + wside * 0.155, row_y - 0.208, 1.035),
                (0.055, 0.075, 0.155),
                mat_index=0,
                rot_euler=(tilt * 0.7, 0.0, -wside * 0.35),
                bevel_width=0.018,
            )

        # Crisp White Woven Antimacassar Headrest Cover (draped front + top fold + rear flap!)
        _add_box(bm, (sx, row_y - 0.190, 1.035), (0.285, 0.012, 0.165), mat_index=1, rot_euler=(tilt * 0.7, 0.0, 0.0), bevel_width=0.004)
        _add_box(bm, (sx, row_y - 0.236, 1.124), (0.285, 0.088, 0.012), mat_index=1, rot_euler=(tilt * 0.7, 0.0, 0.0), bevel_width=0.004)
        _add_box(bm, (sx, row_y - 0.280, 1.055), (0.285, 0.012, 0.125), mat_index=1, rot_euler=(tilt * 0.7, 0.0, 0.0), bevel_width=0.004)

        # Metallic Seatbelt Buckle & Webbing Strap resting on seat cushion
        _add_box(bm, (sx - 0.08, row_y - 0.05, 0.466), (0.14, 0.042, 0.007), mat_index=4, bevel_width=0.002)
        _add_box(bm, (sx + 0.07, row_y - 0.05, 0.466), (0.14, 0.042, 0.007), mat_index=4, bevel_width=0.002)
        _add_box(bm, (sx, row_y - 0.05, 0.471), (0.052, 0.048, 0.014), mat_index=5, bevel_width=0.003)

    # 4 Padded Armrests (aisle side, 2 interior dividers, wall side)
    arm_xs = [sign * 0.365, sign * 0.785, sign * 1.215, sign * 1.61]
    for ax in arm_xs:
        # Armrest pivot stanchion
        _add_box(bm, (ax, row_y - 0.15, 0.50), (0.038, 0.09, 0.24), mat_index=2, bevel_width=0.006)
        # Padded top armrest bar
        _add_box(bm, (ax, row_y + 0.02, 0.615), (0.046, 0.36, 0.044), mat_index=4, bevel_width=0.014)
        # Brushed aluminum trim accent on aisle armrest endcap
        if abs(abs(ax) - 0.365) < 0.02:
            _add_box(bm, (ax - sign * 0.024, row_y + 0.06, 0.59), (0.006, 0.18, 0.022), mat_index=3, bevel_width=0.001)


def _add_port_exit_row_seat(
    bm: bmesh.types.BMesh,
    # Material indices: 0=navy fabric, 1=white antimacassar, 2=shell plastic,
    # 3=brushed alu, 4=armrest dark leather, 5=chrome buckle
) -> None:
    """
    Build an authentic 2-seat Airbus A321 / Boeing 737 port exit-row airline seat bank
    cleanly positioned underneath `C.COPAX_POS = (-1.10, -1.42, 0.0)` facing +Y:
      - Primary Co-Passenger seat cushion centered at `(-1.10, -1.46, 0.44)`
      - Companion outboard window seat centered at `(-1.51, -1.46, 0.44)`
      - Reclined slimline backrest centered at `Y = -1.68` (compact headrest `Z_top <= 1.05m`
        so `Seated_Passenger_B` sits naturally with zero clipping while Shot 1B/1C/2A cameras
        and the aisle/starboard corridor `X > -0.84` remain 100% unobstructed!)
    """
    seat_xs = (-1.10, -1.51)
    cy = -1.46
    cz = 0.44
    by = -1.68

    # Under-seat aluminum structural crossbars + baggage bar (strictly outboard of X = -0.86!)
    _add_box(bm, (-1.30, cy - 0.06, 0.35), (0.76, 0.052, 0.052), mat_index=3, bevel_width=0.008)
    _add_box(bm, (-1.30, cy + 0.12, 0.35), (0.76, 0.046, 0.046), mat_index=3, bevel_width=0.008)
    _add_cyl(bm, (-0.94, cy + 0.14, 0.11), (-1.62, cy + 0.14, 0.11), 0.011, 0.011, segments=10, mat_index=3)

    # Twin grounded A-frame floor legs anchored at exact Z = 0.00 on floor rails
    for lx in (-0.95, -1.22, -1.52):
        _add_box(bm, (lx, cy - 0.02, 0.016), (0.046, 0.40, 0.028), mat_index=3, bevel_width=0.004)
        _add_cyl(bm, (lx, cy + 0.13, 0.025), (lx, cy + 0.11, 0.35), 0.017, 0.017, segments=10, mat_index=3)
        _add_cyl(bm, (lx, cy - 0.18, 0.025), (lx, cy - 0.08, 0.35), 0.017, 0.017, segments=10, mat_index=3)

    tilt = -0.14  # Sleek exit-row non-reclining safety angle (`-8 deg`)
    for sx in seat_xs:
        # Contoured seat cushion centered exactly at (sx, -1.46, 0.44) + waterfall front bolster
        _add_box(bm, (sx, cy, cz), (0.40, 0.43, 0.090), mat_index=0, rot_euler=(0.05, 0.0, 0.0), bevel_width=0.030)
        _add_box(bm, (sx, cy + 0.205, cz - 0.020), (0.39, 0.072, 0.080), mat_index=0, rot_euler=(0.45, 0.0, 0.0), bevel_width=0.024)
        # Lower seat pan polymer shroud
        _add_box(bm, (sx, cy - 0.01, cz - 0.055), (0.40, 0.41, 0.026), mat_index=2, bevel_width=0.006)

        # Contoured backrest centered at Y = -1.68 (Z = 0.45..0.97)
        _add_box(bm, (sx, by, 0.72), (0.385, 0.072, 0.54), mat_index=0, rot_euler=(tilt, 0.0, 0.0), bevel_width=0.026)
        for bside in (-0.162, +0.162):
            _add_box(bm, (sx + bside, by + 0.024, 0.70), (0.064, 0.068, 0.44), mat_index=0, rot_euler=(tilt, 0.0, 0.0), bevel_width=0.022)

        # Hard composite rear seat shell + recessed folding tray table + twist-latch
        _add_box(bm, (sx, by - 0.040, 0.71), (0.395, 0.022, 0.53), mat_index=2, rot_euler=(tilt, 0.0, 0.0), bevel_width=0.008)
        _add_box(bm, (sx, by - 0.054, 0.715), (0.33, 0.015, 0.24), mat_index=2, rot_euler=(tilt, 0.0, 0.0), bevel_width=0.005)
        _add_box(bm, (sx, by - 0.072, 0.845), (0.040, 0.014, 0.016), mat_index=3, rot_euler=(tilt, 0.0, 0.0), bevel_width=0.003)

        # Compact slimline winged headrest (`Z_top <= 1.05m`, never blocks Shot 1C/2A!)
        _add_box(bm, (sx, by - 0.032, 0.965), (0.33, 0.074, 0.145), mat_index=0, rot_euler=(tilt * 0.7, 0.0, 0.0), bevel_width=0.024)
        for wside in (-1.0, 1.0):
            _add_box(
                bm,
                (sx + wside * 0.150, by - 0.008, 0.965),
                (0.050, 0.068, 0.130),
                mat_index=0,
                rot_euler=(tilt * 0.7, 0.0, -wside * 0.32),
                bevel_width=0.016,
            )
        # Crisp white woven antimacassar headrest cover
        _add_box(bm, (sx, by + 0.008, 0.965), (0.275, 0.011, 0.138), mat_index=1, rot_euler=(tilt * 0.7, 0.0, 0.0), bevel_width=0.004)
        _add_box(bm, (sx, by - 0.032, 1.038), (0.275, 0.078, 0.011), mat_index=1, rot_euler=(tilt * 0.7, 0.0, 0.0), bevel_width=0.004)
        _add_box(bm, (sx, by - 0.072, 0.980), (0.275, 0.011, 0.105), mat_index=1, rot_euler=(tilt * 0.7, 0.0, 0.0), bevel_width=0.004)

        # Seatbelt buckle webbing on companion window seat (leave -1.10 top clean under Seated_Passenger_B)
        if abs(sx - (-1.51)) < 0.05:
            _add_box(bm, (sx - 0.07, cy - 0.05, cz + 0.050), (0.13, 0.040, 0.007), mat_index=4, bevel_width=0.002)
            _add_box(bm, (sx + 0.07, cy - 0.05, cz + 0.050), (0.13, 0.040, 0.007), mat_index=4, bevel_width=0.002)
            _add_box(bm, (sx, cy - 0.05, cz + 0.055), (0.050, 0.046, 0.014), mat_index=5, bevel_width=0.003)

    # 3 Padded Armrests (`X = -0.88` aisle edge, `-1.305` center divider, `-1.69` wall side)
    for ax in (-0.88, -1.305, -1.69):
        _add_box(bm, (ax, by + 0.04, 0.52), (0.036, 0.085, 0.22), mat_index=2, bevel_width=0.006)
        _add_box(bm, (ax, cy + 0.01, 0.625), (0.044, 0.35, 0.042), mat_index=4, bevel_width=0.014)
        if abs(ax - (-0.88)) < 0.02:
            _add_box(bm, (ax + 0.023, cy + 0.05, 0.60), (0.006, 0.17, 0.022), mat_index=3, bevel_width=0.001)


def _build_cabin_seats(
    col: bpy.types.Collection,
    root: bpy.types.Object,
    mat_seat_fabric: bpy.types.Material,
    mat_antimacassar: bpy.types.Material,
    mat_seat_shell: bpy.types.Material,
    mat_alu: bpy.types.Material,
    mat_armrest: bpy.types.Material,
    mat_chrome: bpy.types.Material,
) -> list[bpy.types.Object]:
    """
    Build contoured commercial airline seat banks with 100% camera sightline safety:
      - Starboard (+X): aft rows at Y = -3.15, -2.25, -1.35 + forward rows at Y = +1.95, +2.85, +3.75
      - Port (-X): aft rows at Y = -4.30, -3.50, -2.68 + dedicated 2-seat Exit Row (`Env_SeatRow_Port_Exit`)
        centered directly under `C.COPAX_POS = (-1.10, -1.42, 0.0)` (`cushion=(-1.10, -1.46, 0.44)`,
        `backrest Y=-1.68`) + forward rows at Y = +2.15, +3.05 (behind forward galley partition at Y=+1.35).
    """
    mats = [mat_seat_fabric, mat_antimacassar, mat_seat_shell, mat_alu, mat_armrest, mat_chrome]
    seat_objs: list[bpy.types.Object] = []

    row_specs = [
        ("Stbd", "starboard", (-3.15, -2.25, -1.35, +1.95, +2.85, +3.75)),
        ("Port", "port", (-4.30, -3.50, -2.68, +2.15, +3.05)),
    ]
    for label, side, ys in row_specs:
        for idx, ry in enumerate(ys, start=1):
            bm = bmesh.new()
            _add_airline_seat_bank(bm, ry, side)
            obj = _finalize_bmesh(
                bm,
                f"Env_SeatRow_{label}_{idx:02d}",
                col,
                materials=mats,
                smooth=True,
                parent=root,
            )
            seat_objs.append(obj)

    # Dedicated Port Exit-Row Seat Bank directly underneath C.COPAX_POS = (-1.10, -1.42, 0.0)
    bm_exit = bmesh.new()
    _add_port_exit_row_seat(bm_exit)
    exit_seat_obj = _finalize_bmesh(
        bm_exit,
        "Env_SeatRow_Port_Exit",
        col,
        materials=mats,
        smooth=True,
        parent=root,
    )
    seat_objs.append(exit_seat_obj)
    return seat_objs


# ============================================================================
# 4. FORWARD GALLEY / JUMPSEAT PARTITION & STARBOARD CABIN DIVIDER (Y = +1.35)
# ============================================================================
def _build_bulkhead_and_galley(
    col: bpy.types.Collection,
    root: bpy.types.Object,
    mat_bulkhead_ivory: bpy.types.Material,
    mat_alu_bright: bpy.types.Material,
    mat_alu_dark: bpy.types.Material,
    mat_jumpseat_crimson: bpy.types.Material,
    mat_divider_glass: bpy.types.Material,
    mat_accent_amber: bpy.types.Material,
) -> list[bpy.types.Object]:
    """
    Build forward cabin architecture at Y = +1.35 (creating rich commercial-jet background bokeh
    behind the passenger in Beats 1, 4B, 5A/5B, and authentic interior depth in Beats 5C/6A):
      1. Port Forward Galley & Folded Crew Jumpseat Partition (`X = -1.68..-0.40`, `Y = +1.35`)
         with stainless galley storage doors, quarter-turn latches, folded crimson jumpseat & harness.
      2. Starboard Half-Height Glass Cabin Divider (`X = +0.36..+1.68`, `Y = +1.28`) allowing clear
         views through to the forward starboard seats when exterior cameras peer through the open door.
    """
    mats = [
        mat_bulkhead_ivory,
        mat_alu_bright,
        mat_alu_dark,
        mat_jumpseat_crimson,
        mat_divider_glass,
        mat_accent_amber,
    ]
    out_objs: list[bpy.types.Object] = []

    # ── 1. Port Galley / Jumpseat Bulkhead at Y = +1.35 ──
    bm_p = bmesh.new()
    # Main composite partition wall sculpted to stay inside fuselage curve
    _add_box(bm_p, (-1.00, +1.38, 1.06), (1.18, 0.085, 2.12), mat_index=0, bevel_width=0.012)
    # Brushed-aluminum vertical aisle edge trim + handrail grip
    _add_box(bm_p, (-0.405, +1.38, 1.06), (0.032, 0.095, 2.12), mat_index=1, bevel_width=0.006)
    _add_cyl(bm_p, (-0.43, +1.30, 0.85), (-0.43, +1.30, 1.48), 0.015, 0.015, segments=12, mat_index=1)
    # Kickplate strip at bottom of bulkhead
    _add_box(bm_p, (-0.98, +1.334, 0.08), (1.12, 0.010, 0.16), mat_index=2, bevel_width=0.002)

    # Folded Crimson-Fabric Flight-Attendant Jumpseat mounted on aft face (`Y = +1.29`)
    _add_box(bm_p, (-0.96, +1.315, 0.78), (0.48, 0.055, 0.66), mat_index=2, bevel_width=0.010)
    # Crimson cushioned jumpseat backrest & folded-up seat pan
    _add_box(bm_p, (-0.96, +1.280, 0.86), (0.42, 0.048, 0.44), mat_index=3, bevel_width=0.018)
    _add_box(bm_p, (-0.96, +1.268, 0.56), (0.42, 0.065, 0.24), mat_index=3, rot_euler=(0.12, 0.0, 0.0), bevel_width=0.020)
    # Jumpseat padded headrest
    _add_box(bm_p, (-0.96, +1.288, 1.18), (0.28, 0.052, 0.15), mat_index=3, bevel_width=0.016)
    # 4-point crew harness webbing & chrome rotary buckle
    for hx in (-1.05, -0.87):
        _add_box(bm_p, (hx, +1.250, 0.90), (0.038, 0.008, 0.34), mat_index=2, bevel_width=0.002)
    _add_cyl(bm_p, (-0.96, +1.242, 0.76), (-0.96, +1.254, 0.76), 0.028, 0.028, segments=14, mat_index=1)

    # Upper Galley Stowage Locker Doors (`Z = 1.38..2.02`) + Quarter-Turn Silver Latches
    for gx in (-1.22, -0.72):
        _add_box(bm_p, (gx, +1.332, 1.68), (0.44, 0.018, 0.52), mat_index=1, bevel_width=0.004)
        # Recessed latch handle & quarter-turn tab
        _add_box(bm_p, (gx, +1.318, 1.48), (0.065, 0.014, 0.028), mat_index=2, bevel_width=0.003)
        _add_box(bm_p, (gx, +1.312, 1.90), (0.022, 0.018, 0.048), mat_index=2, bevel_width=0.003)
    # Subtle warm galley call-panel LED accent strip
    _add_box(bm_p, (-0.54, +1.332, 1.24), (0.08, 0.008, 0.024), mat_index=5, bevel_width=0.002)

    out_objs.append(_finalize_bmesh(bm_p, "Env_Bulkhead_PortGalley", col, materials=mats, smooth=True, parent=root))

    # ── 2. Starboard Half-Height Glass Cabin Divider at Y = +1.28 ──
    bm_s = bmesh.new()
    # Lower composite bulkhead wall (`Z = 0.00..1.08`)
    _add_box(bm_s, (+0.98, +1.28, 0.54), (1.22, 0.070, 1.08), mat_index=0, bevel_width=0.012)
    # Brushed aluminum top capping rail & aisle post
    _add_box(bm_s, (+0.98, +1.28, 1.095), (1.24, 0.082, 0.036), mat_index=1, bevel_width=0.006)
    _add_box(bm_s, (+0.37, +1.28, 0.92), (0.036, 0.082, 1.84), mat_index=1, bevel_width=0.006)
    # Upper clear tinted borosilicate cabin divider pane (`Z = 1.12..1.80`, Shadow-Ray bypass!)
    _add_box(bm_s, (+0.98, +1.28, 1.46), (1.14, 0.014, 0.66), mat_index=4)
    # Top glass frame bar
    _add_box(bm_s, (+0.98, +1.28, 1.80), (1.18, 0.042, 0.032), mat_index=1, bevel_width=0.005)
    # Literature pocket on aft face of lower divider
    _add_box(bm_s, (+0.98, +1.238, 0.62), (0.68, 0.024, 0.24), mat_index=2, bevel_width=0.005)

    out_objs.append(_finalize_bmesh(bm_s, "Env_Bulkhead_StbdDivider", col, materials=mats, smooth=True, parent=root))
    return out_objs


# ============================================================================
# 5. CURVED OVERHEAD LUGGAGE BINS, PSUs, CEILING COVE LEDS & CRIMSON "EXIT" SIGN
# ============================================================================
def _build_overhead_and_exit_sign(
    col: bpy.types.Collection,
    root: bpy.types.Object,
    mat_bin_solid: bpy.types.Material,
    mat_bin_port_xray: bpy.types.Material,
    mat_alu_latch: bpy.types.Material,
    mat_dark_psu: bpy.types.Material,
    mat_cove_blue: bpy.types.Material,
    mat_reading_warm: bpy.types.Material,
    mat_exit_crimson: bpy.types.Material,
    mat_exit_white: bpy.types.Material,
) -> tuple[list[bpy.types.Object], bpy.types.Object]:
    """
    Build:
      1. Curved overhead stowage bins (with recessed brushed-metal release latches & panel seams),
         Passenger Service Units (air nozzles + warm reading lights), acoustic ceiling vault,
         and recessed 7800K sapphire-blue mood cove LED strips along `X = +-0.46, Z = 2.35`.
         Port-side bins around the door use `mat_bin_port_xray` so Beats 2-3 X-ray stays clean!
      2. Hero Glowing Crimson `"EXIT"` Sign mounted cleanly at `C.EXIT_SIGN_POS = (-1.42, 0.0, 2.04)`
         with beveled brushed-aluminum housing, ceiling drop-struts, luminous crimson diffuser bar,
         and crisp double-sided 3D `"EXIT"` lettering readable dead-on from Shot 1B!
    """
    overhead_objs: list[bpy.types.Object] = []

    def _add_bin_bay(bm: bmesh.types.BMesh, sign: float, y0: float, y1: float, z_bot: float = 1.84) -> None:
        """Build a curved sculpted overhead stowage bin door bay from y0 to y1."""
        yc = 0.5 * (y0 + y1)
        bay_len = (y1 - y0) - 0.018
        if bay_len < 0.25:
            return
        # Curved profile cross-section extruded along Y (0=bin composite, 1=alu latch, 2=dark recess)
        # Profile points in (|X|, Z) from lower outboard hull curving inward to aisle lip and up to ceiling
        prof_xz = [
            (1.62, z_bot + 0.06),
            (1.12, z_bot),
            (0.66, z_bot + 0.04),
            (0.50, z_bot + 0.16),
            (0.46, z_bot + 0.34),
            (0.54, 2.36),
            (1.28, 2.38),
        ]
        # Build front & back rings and skin faces
        ya = yc - 0.5 * bay_len
        yb = yc + 0.5 * bay_len
        ring_a = [bm.verts.new((sign * px, ya, pz)) for px, pz in prof_xz]
        ring_b = [bm.verts.new((sign * px, yb, pz)) for px, pz in prof_xz]
        np = len(prof_xz)
        for i in range(np):
            i2 = (i + 1) % np
            if sign > 0:
                f = bm.faces.new([ring_a[i], ring_b[i], ring_b[i2], ring_a[i2]])
            else:
                f = bm.faces.new([ring_a[i], ring_a[i2], ring_b[i2], ring_b[i]])
            f.material_index = 0
        # End caps
        bm.faces.new(ring_a if sign < 0 else list(reversed(ring_a))).material_index = 0
        bm.faces.new(ring_b if sign > 0 else list(reversed(ring_b))).material_index = 0

        # Recessed dark latch bezel + brushed-aluminum release paddle on aisle-facing curved door
        _add_box(bm, (sign * 0.485, yc, z_bot + 0.22), (0.020, 0.24, 0.056), mat_index=2, rot_euler=(0.0, -sign * 0.28, 0.0), bevel_width=0.004)
        _add_box(bm, (sign * 0.474, yc, z_bot + 0.22), (0.014, 0.19, 0.032), mat_index=1, rot_euler=(0.0, -sign * 0.28, 0.0), bevel_width=0.004)

        # Lower continuous handrail lip trim
        _add_cyl(bm, (sign * 0.62, ya + 0.02, z_bot + 0.035), (sign * 0.62, yb - 0.02, z_bot + 0.035), 0.014, 0.014, segments=10, mat_index=1)

    # ── Port Overhead Bins (X-ray capable!) — arched higher over door alcove (`Y=-0.56..+0.56`) ──
    bm_bp = bmesh.new()
    for y0, y1 in ((-4.50, -3.35), (-3.35, -2.20), (-2.20, -1.05), (-1.05, -0.56), (+0.56, +1.55), (+1.55, +2.70), (+2.70, +3.85), (+3.85, +4.50)):
        _add_bin_bay(bm_bp, -1.0, y0, y1, z_bot=1.84)
    # Recessed high header soffit above exit door (`Z = 2.18..2.38`, leaves `EXIT` sign at `Z = 2.04` 100% clear!)
    _add_bin_bay(bm_bp, -1.0, -0.56, +0.56, z_bot=2.18)

    overhead_objs.append(
        _finalize_bmesh(
            bm_bp,
            "Env_OverheadBins_Port",
            col,
            materials=[mat_bin_port_xray, mat_alu_latch, mat_dark_psu],
            smooth=True,
            parent=root,
        )
    )

    # ── Starboard Overhead Bins, PSUs & Curved Acoustic Ceiling Vault + Sapphire Cove LEDs ──
    bm_bs = bmesh.new()
    for y0, y1 in ((-4.50, -3.35), (-3.35, -2.20), (-2.20, -1.05), (-1.05, +0.10), (+0.10, +1.25), (+1.25, +2.40), (+2.40, +3.55), (+3.55, +4.50)):
        _add_bin_bay(bm_bs, +1.0, y0, y1, z_bot=1.84)

    # Curved overhead acoustic ceiling arch (`X = -0.54..+0.54`, `Z = 2.38..2.48`)
    n_arch = 12
    arch_a = []
    arch_b = []
    for i in range(n_arch + 1):
        u = -1.0 + 2.0 * (i / n_arch)
        ax = 0.56 * u
        az = C.CABIN_CEILING_Z - 0.11 * (u * u)
        arch_a.append(bm_bs.verts.new((ax, FUSELAGE_Y_MIN, az)))
        arch_b.append(bm_bs.verts.new((ax, FUSELAGE_Y_MAX, az)))
    for i in range(n_arch):
        f = bm_bs.faces.new([arch_a[i], arch_a[i + 1], arch_b[i + 1], arch_b[i]])
        f.material_index = 0
    # Transverse ceiling panel reveal ribs every 1.15m
    for ry in (-3.45, -2.30, -1.15, 0.0, +1.15, +2.30, +3.45):
        _add_box(bm_bs, (0.0, ry, C.CABIN_CEILING_Z - 0.015), (0.98, 0.018, 0.014), mat_index=1)

    # Recessed 7800K Sapphire-Blue Ceiling Cove Mood LED Strips (`X = +-0.47, Z = 2.345`)
    for sx in (-0.47, +0.47):
        _add_box(bm_bs, (sx, 0.0, 2.352), (0.028, FUSELAGE_Y_MAX - FUSELAGE_Y_MIN - 0.15, 0.014), mat_index=3, bevel_width=0.002)

    # Passenger Service Units (PSUs): Air nozzles + warm reading lights beneath bins over seat rows
    for side_sign, row_ys in ((+1.0, (-3.15, -2.25, -1.35, +1.95, +2.85, +3.75)), (-1.0, (-4.30, -3.50, -2.68, +2.15, +3.05))):
        for ry in row_ys:
            # PSU recessed housing panel
            _add_box(bm_bs, (side_sign * 0.96, ry, 1.832), (0.52, 0.18, 0.018), mat_index=2, bevel_width=0.003)
            # 3 gimballed air-conditioning eyeball nozzles + 3 warm LED reading light lenses
            for nx in (0.76, 0.96, 1.16):
                _add_cyl(bm_bs, (side_sign * nx, ry + 0.04, 1.825), (side_sign * nx, ry + 0.04, 1.805), 0.016, 0.011, segments=10, mat_index=1)
                _add_cyl(bm_bs, (side_sign * nx, ry - 0.04, 1.824), (side_sign * nx, ry - 0.04, 1.816), 0.013, 0.013, segments=10, mat_index=4)

    overhead_objs.append(
        _finalize_bmesh(
            bm_bs,
            "Env_OverheadBins_Ceiling",
            col,
            materials=[mat_bin_solid, mat_alu_latch, mat_dark_psu, mat_cove_blue, mat_reading_warm],
            smooth=True,
            parent=root,
        )
    )

    # ── Hero Glowing Overhead Crimson "EXIT" Sign at C.EXIT_SIGN_POS = (-1.42, 0.0, 2.04) ──
    # Oriented transverse across the port vestibule facing -Y (aft toward passengers & Shot 1B!)
    # and +Y (double-sided), matching real Airbus A321 / Boeing 737 exit locator signs!
    ex_x, ex_y, ex_z = C.EXIT_SIGN_POS
    bm_ex = bmesh.new()
    # Beveled brushed-aluminum sign housing
    _add_box(bm_ex, (0.0, 0.0, 0.0), (0.31, 0.056, 0.106), mat_index=0, bevel_width=0.008)
    # Dark anodized outer frame trim lip (front -Y & rear +Y)
    _add_box(bm_ex, (0.0, -0.028, 0.0), (0.285, 0.008, 0.086), mat_index=1, bevel_width=0.002)
    _add_box(bm_ex, (0.0, +0.028, 0.0), (0.285, 0.008, 0.086), mat_index=1, bevel_width=0.002)
    # Luminous crimson acrylic diffuser panels on BOTH -Y and +Y faces + subtle bottom down-glow bar
    _add_box(bm_ex, (0.0, -0.031, 0.0), (0.268, 0.006, 0.072), mat_index=2, bevel_width=0.0015)
    _add_box(bm_ex, (0.0, +0.031, 0.0), (0.268, 0.006, 0.072), mat_index=2, bevel_width=0.0015)
    _add_box(bm_ex, (0.0, 0.0, -0.052), (0.240, 0.022, 0.006), mat_index=2, bevel_width=0.001)
    # Twin brushed-aluminum ceiling drop-mount struts up to door alcove header (`+0.15m`)
    for sx in (-0.10, +0.10):
        _add_cyl(bm_ex, (sx, 0.0, 0.052), (sx, 0.0, 0.185), 0.007, 0.007, segments=10, mat_index=0)
        _add_cyl(bm_ex, (sx, 0.0, 0.175), (sx, 0.0, 0.190), 0.018, 0.018, segments=12, mat_index=0)

    exit_sign_obj = _finalize_bmesh(
        bm_ex,
        "Env_Cabin_ExitSign",
        col,
        materials=[mat_alu_latch, mat_dark_psu, mat_exit_crimson],
        smooth=True,
        parent=root,
        location=(ex_x, ex_y, ex_z),
    )

    # Crisp 3D White "EXIT" Typography on both -Y (aft-facing for Shot 1B!) and +Y faces
    bold_font = _load_bold_font()
    for suffix, y_off, rot_z in (("Aft", -0.036, 0.0), ("Fwd", +0.036, math.pi)):
        curve = bpy.data.curves.new(f"Env_ExitText_{suffix}_Curve", type="FONT")
        curve.body = "EXIT"
        curve.size = 0.060
        curve.align_x = "CENTER"
        curve.align_y = "CENTER"
        curve.space_character = 1.14
        curve.extrude = 0.0022
        curve.bevel_depth = 0.0003
        if bold_font is not None:
            curve.font = bold_font
        curve.materials.append(mat_exit_white)

        txt_obj = bpy.data.objects.new(f"Env_ExitText_{suffix}", curve)
        txt_obj.parent = exit_sign_obj
        txt_obj.location = Vector((0.0, y_off, -0.002))
        txt_obj.rotation_euler = Euler((0.5 * math.pi, 0.0, rot_z), "XYZ")
        txt_obj.visible_shadow = False
        _link_obj(txt_obj, col)

    return overhead_objs, exit_sign_obj


# ============================================================================
# 6. DUAL-ALTITUDE SKY WORLD, 3D CUMULONIMBUS CLOUDS & 700 FT RUNWAY LIGHTS
# ============================================================================
def _make_dual_altitude_cloud_mat(
    name: str,
) -> tuple[bpy.types.Material, bpy.types.Node, bpy.types.Node]:
    """
    Dual-altitude sculpted cumulonimbus shader returning `(mat, sunset_val_node, lightning_val_node)`:
      - Beats 1-3 (`sunset = 0.0`): luminous moonlit-backlit storm-indigo billow with cool silver-cobalt
        rim glow (so Beat 3's 3-Cybertruck sky NEVER looks dark!) + electric-cobalt internal lightning flash!
      - Beats 4-6 (`sunset -> 1.0`): rich warm apricot-gold sunset-lit puffy cumulus rims!
      - Blender 5.3 explicit `ShaderNodeMix` indices (`inputs[6]`, `inputs[7]`, `outputs[2]` for RGBA).
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.42
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.28

    sunset_node = nt.nodes.new("ShaderNodeValue")
    sunset_node.label = "CloudSunsetBlend"
    sunset_node.outputs[0].default_value = 0.0

    light_node = nt.nodes.new("ShaderNodeValue")
    light_node.label = "CloudLightningFlash"
    light_node.outputs[0].default_value = 0.0

    # Object-space billow variation
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n3d = nt.nodes.new("ShaderNodeTexNoise")
    n3d.inputs["Scale"].default_value = 0.55
    n3d.inputs["Detail"].default_value = 7.0
    n3d.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n3d.inputs["Vector"])

    # Storm cloud base color (rich midnight storm-slate -> moonlit sapphire-blue ridges)
    mix_storm = nt.nodes.new("ShaderNodeMix")
    mix_storm.data_type = "RGBA"
    nt.links.new(n3d.outputs["Fac"], mix_storm.inputs[0])
    mix_storm.inputs[6].default_value = (0.032, 0.056, 0.115, 1.0)
    mix_storm.inputs[7].default_value = (0.115, 0.185, 0.310, 1.0)

    # Golden-hour sunset cloud color (warm dusk plum-violet -> glowing apricot-gold puffy crown)
    mix_sun = nt.nodes.new("ShaderNodeMix")
    mix_sun.data_type = "RGBA"
    nt.links.new(n3d.outputs["Fac"], mix_sun.inputs[0])
    mix_sun.inputs[6].default_value = (0.28, 0.17, 0.24, 1.0)
    mix_sun.inputs[7].default_value = (0.98, 0.56, 0.26, 1.0)

    # Blend storm -> sunset via sunset_node
    mix_base = nt.nodes.new("ShaderNodeMix")
    mix_base.data_type = "RGBA"
    nt.links.new(sunset_node.outputs[0], mix_base.inputs[0])
    nt.links.new(mix_storm.outputs[2], mix_base.inputs[6])
    nt.links.new(mix_sun.outputs[2], mix_base.inputs[7])
    nt.links.new(mix_base.outputs[2], bsdf.inputs["Base Color"])

    # Rim & internal backlight emission (moonlit storm rim + lightning flash + warm sunset rim)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.44

    # (1.0 - sunset) factor for storm-only moonlit rim
    inv_sun = nt.nodes.new("ShaderNodeMath")
    inv_sun.operation = "SUBTRACT"
    inv_sun.inputs[0].default_value = 1.0
    nt.links.new(sunset_node.outputs[0], inv_sun.inputs[1])

    # Persistent moonlit backlit storm rim = (1 - sunset) * (0.12 + 0.38 * Facing * (0.45 + 0.9 * noise))
    ma_bn = nt.nodes.new("ShaderNodeMath")
    ma_bn.operation = "MULTIPLY_ADD"
    nt.links.new(n3d.outputs["Fac"], ma_bn.inputs[0])
    ma_bn.inputs[1].default_value = 0.90
    ma_bn.inputs[2].default_value = 0.45

    mul_m1 = nt.nodes.new("ShaderNodeMath")
    mul_m1.operation = "MULTIPLY"
    nt.links.new(lw.outputs["Facing"], mul_m1.inputs[0])
    nt.links.new(ma_bn.outputs["Value"], mul_m1.inputs[1])

    ma_m2 = nt.nodes.new("ShaderNodeMath")
    ma_m2.operation = "MULTIPLY_ADD"
    nt.links.new(mul_m1.outputs["Value"], ma_m2.inputs[0])
    ma_m2.inputs[1].default_value = 0.38
    ma_m2.inputs[2].default_value = 0.12

    mul_moon = nt.nodes.new("ShaderNodeMath")
    mul_moon.operation = "MULTIPLY"
    nt.links.new(inv_sun.outputs["Value"], mul_moon.inputs[0])
    nt.links.new(ma_m2.outputs["Value"], mul_moon.inputs[1])

    # Storm lightning emission strength = lightning_flash * (0.20 + 1.85 * noise)
    ma_l = nt.nodes.new("ShaderNodeMath")
    ma_l.operation = "MULTIPLY_ADD"
    nt.links.new(n3d.outputs["Fac"], ma_l.inputs[0])
    ma_l.inputs[1].default_value = 1.85
    ma_l.inputs[2].default_value = 0.20

    mul_l = nt.nodes.new("ShaderNodeMath")
    mul_l.operation = "MULTIPLY"
    nt.links.new(light_node.outputs[0], mul_l.inputs[0])
    nt.links.new(ma_l.outputs["Value"], mul_l.inputs[1])

    # Sunset warm edge rim strength = sunset_blend * (0.18 + 0.82 * Facing)
    ma_s1 = nt.nodes.new("ShaderNodeMath")
    ma_s1.operation = "MULTIPLY_ADD"
    nt.links.new(lw.outputs["Facing"], ma_s1.inputs[0])
    ma_s1.inputs[1].default_value = 0.82
    ma_s1.inputs[2].default_value = 0.18

    mul_s2 = nt.nodes.new("ShaderNodeMath")
    mul_s2.operation = "MULTIPLY"
    nt.links.new(sunset_node.outputs[0], mul_s2.inputs[0])
    nt.links.new(ma_s1.outputs["Value"], mul_s2.inputs[1])

    add_storm_em = nt.nodes.new("ShaderNodeMath")
    add_storm_em.operation = "ADD"
    nt.links.new(mul_moon.outputs["Value"], add_storm_em.inputs[0])
    nt.links.new(mul_l.outputs["Value"], add_storm_em.inputs[1])

    add_em_s = nt.nodes.new("ShaderNodeMath")
    add_em_s.operation = "ADD"
    nt.links.new(add_storm_em.outputs["Value"], add_em_s.inputs[0])
    nt.links.new(mul_s2.outputs["Value"], add_em_s.inputs[1])

    # Emission color transitions from moonlit storm-cobalt -> warm sunset apricot-gold
    mix_em_c = nt.nodes.new("ShaderNodeMix")
    mix_em_c.data_type = "RGBA"
    nt.links.new(sunset_node.outputs[0], mix_em_c.inputs[0])
    mix_em_c.inputs[6].default_value = (0.28, 0.56, 0.96, 1.0)
    mix_em_c.inputs[7].default_value = (1.0, 0.54, 0.22, 1.0)

    if "Emission Color" in bsdf.inputs:
        nt.links.new(mix_em_c.outputs[2], bsdf.inputs["Emission Color"])
    if "Emission Strength" in bsdf.inputs:
        nt.links.new(add_em_s.outputs["Value"], bsdf.inputs["Emission Strength"])

    # Soft cloud surface micro-bump
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.22
    bmp.inputs["Distance"].default_value = 0.18
    nt.links.new(n3d.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, sunset_node, light_node


def _build_clouds_and_runway(
    col: bpy.types.Collection,
    root: bpy.types.Object,
    total_frames: int,
) -> tuple[
    bpy.types.Object,
    list[bpy.types.Object],
    bpy.types.Object,
    list[bpy.types.Object],
    list[bpy.types.Node],
    list[bpy.types.Node],
]:
    """
    Build:
      1. 14 port-side multi-lobe 3D cumulonimbus cloud banks (`X = -16..-48`) scrolling past along `-Y`.
      2. 8 glowing backlit storm cumulonimbus cloud banks directly behind Beat 3's 3-Cybertruck camera
         sightline (`X = +12..+26, Y = +6..+24, Z = -4..+12`) giving Beat 3 rich stormy cloud depth!
      3. 9 sunset-lit puffy cumulus cloud banks framed cleanly outside the open doorway (`-X/+Y`) and
         exterior horizon (`+X/+Y`) during Beats 5-6 (`f = 1040..1800`)!
      4. Wide textured dusk coastal/airport terrain grid plane (`Z = -22.0`) with bright glowing amber &
         white Runway Approach Light Rows visible directly outside the open doorway (Beat 5B) AND
         stretching below the fuselage on final approach (Beats 5C-6A)!
    """
    mat_cloud, cloud_sunset_node, cloud_light_node = _make_dual_altitude_cloud_mat("Mat_Env_StormCloud")
    mat_ground_dusk = M.make_3layer_pbr(
        "Mat_Env_DuskTerrain",
        (0.052, 0.064, 0.094),
        (0.088, 0.098, 0.128),
        rough_lo=0.76,
        rough_hi=0.94,
        noise_scale=0.14,
        bump_scale=1.6,
        bump_strength=0.20,
    )
    mat_rwy_asphalt = M.make_3layer_pbr(
        "Mat_Env_RunwayAsphalt",
        (0.044, 0.048, 0.058),
        (0.072, 0.076, 0.088),
        rough_lo=0.58,
        rough_hi=0.84,
        noise_scale=2.5,
        bump_scale=18.0,
        bump_strength=0.14,
    )
    mat_rwy_white = M.make_emissive_mat("Mat_Env_RunwayWhite", (1.0, 0.92, 0.74), strength=16.0)
    mat_rwy_amber = M.make_emissive_mat("Mat_Env_RunwayAmber", (1.0, 0.62, 0.14), strength=18.0)
    mat_rwy_red = M.make_emissive_mat("Mat_Env_RunwayRed", (1.0, 0.14, 0.06), strength=18.0)
    mat_rwy_green = M.make_emissive_mat("Mat_Env_RunwayGreen", (0.14, 1.0, 0.38), strength=16.0)

    cloud_root = bpy.data.objects.new("Env_CloudDeck_Root", None)
    cloud_root.parent = root
    _link_obj(cloud_root, col)

    rng = random.Random(35000)
    clouds: list[bpy.types.Object] = []

    def _create_cloud_mesh(
        name: str,
        loc: tuple[float, float, float],
        sx: float,
        sy: float,
        sz: float,
        lobes: int = 5,
    ) -> bpy.types.Object:
        bm_c = bmesh.new()
        for _ in range(lobes):
            tmp = bmesh.new()
            bmesh.ops.create_icosphere(tmp, subdivisions=2, radius=1.0)
            lx = rng.uniform(-0.38, 0.38) * sx
            ly = rng.uniform(-0.46, 0.46) * sy
            lz = rng.uniform(-0.24, 0.34) * sz
            ls = rng.uniform(0.58, 1.06)
            phase = rng.uniform(0.0, 6.28)
            for v in tmp.verts:
                p = v.co
                disp = (
                    1.0
                    + 0.24 * math.sin(p.x * 2.8 + phase) * math.cos(p.y * 2.4 - phase)
                    + 0.18 * math.cos(p.z * 3.3 + p.x * 2.1)
                )
                v.co = Vector((
                    p.x * sx * ls * 0.55 * disp + lx,
                    p.y * sy * ls * 0.55 * disp + ly,
                    p.z * sz * ls * 0.55 * disp + lz,
                ))
            vmap = {v: bm_c.verts.new(v.co) for v in tmp.verts}
            for f in tmp.faces:
                nf = bm_c.faces.new([vmap[v] for v in f.verts])
                nf.material_index = 0
            tmp.free()

        cobj = _finalize_bmesh(
            bm_c,
            name,
            col,
            materials=[mat_cloud],
            smooth=True,
            parent=cloud_root,
            location=loc,
        )
        cobj.visible_shadow = False
        return cobj

    # ── 1. Port-Side Sculpted 3D Cumulonimbus Cloud Banks (`X = -16..-48`) ──
    cloud_specs = [
        # (x, y_base, z_base, sx, sy, sz, scroll_speed)
        (-17.5, +10.0, +1.5, 4.8, 7.2, 2.6, 0.18),
        (-19.0, -8.5, -1.8, 5.4, 8.0, 3.0, 0.17),
        (-22.5, +24.0, +3.2, 6.2, 9.5, 3.4, 0.15),
        (-24.0, +1.5, -4.5, 7.0, 10.2, 3.2, 0.14),
        (-26.0, -21.0, +2.4, 6.4, 8.8, 3.6, 0.14),
        (-29.5, +14.0, -2.5, 8.0, 11.5, 4.2, 0.12),
        (-31.0, -12.0, +5.5, 7.5, 11.0, 4.0, 0.12),
        (-34.0, +30.0, -1.0, 8.8, 12.5, 4.5, 0.11),
        (-36.5, -28.0, +1.0, 9.2, 13.0, 4.8, 0.10),
        (-39.0, +4.0, +6.8, 10.5, 14.5, 5.2, 0.095),
        (-41.0, -16.0, -6.2, 11.0, 15.0, 4.6, 0.090),
        (-43.5, +20.0, -4.5, 11.5, 16.0, 5.0, 0.085),
        (-45.5, -4.0, +10.2, 12.5, 17.5, 5.8, 0.080),
        (-47.0, +36.0, +4.0, 12.0, 16.5, 5.4, 0.080),
    ]

    for idx, (cx, cy0, cz0, sx, sy, sz, spd) in enumerate(cloud_specs, start=1):
        cobj = _create_cloud_mesh(f"Env_StormCloud_{idx:02d}", (cx, cy0, cz0), sx, sy, sz, lobes=5)

        wrap_span = 76.0
        prev_y = cy0
        wrap_frames: set[int] = set()
        for f in range(1, total_frames + 1, 10):
            ff = float(f)
            dive_u = C.smootherstep(900.0, 1200.0, ff)
            y_raw = cy0 - spd * ff * 0.72
            y_wrapped = ((y_raw + 38.0) % wrap_span) - 38.0
            if f > 1 and abs(y_wrapped - prev_y) > 30.0:
                wrap_frames.add(f - 10)
            prev_y = y_wrapped
            # Modest +6.8m rise on descent keeps upper cloud rim framing the doorway in Beats 5-6!
            z_cur = cz0 + 6.8 * dive_u
            cobj.location = Vector((cx, y_wrapped, z_cur))
            cobj.keyframe_insert("location", frame=f)
        y_raw = cy0 - spd * float(total_frames) * 0.72
        y_wrapped = ((y_raw + 38.0) % wrap_span) - 38.0
        cobj.location = Vector((cx, y_wrapped, cz0 + 6.8))
        cobj.keyframe_insert("location", frame=total_frames)

        ad = getattr(cobj, "animation_data", None)
        if ad and ad.action:
            for fc in C.iter_action_fcurves(ad.action):
                if fc.data_path.startswith("location"):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT" if int(round(kp.co.x)) in wrap_frames else "LINEAR"
        clouds.append(cobj)

    # ── 2. Backlit Storm Cumulonimbus Cloud Banks Behind Beat 3 Sightline (`X=+12..+26, Y=+6..+24, Z=-4..+12`) ──
    # Beat 3 camera sits at (-9.3, -5.6, 1.92) looking along (+X, +Y) across the fuselage & 3 Cybertrucks!
    beat3_storm_specs = [
        # (x, y, z, sx, sy, sz, drift_spd)
        (+12.8, +12.5, +4.2, 5.8, 7.6, 3.6, 0.018),
        (+15.5, +7.2, -1.8, 6.4, 8.2, 3.4, 0.016),
        (+16.2, +19.5, +8.8, 7.2, 9.4, 4.2, 0.015),
        (+19.0, +15.0, +1.5, 7.8, 10.5, 4.4, 0.014),
        (+21.5, +9.0, +10.8, 8.4, 11.2, 4.6, 0.013),
        (+22.5, +22.5, -3.4, 8.8, 11.8, 4.2, 0.012),
        (+25.0, +17.5, +5.8, 9.6, 12.4, 5.0, 0.011),
        (+25.8, +23.8, +11.6, 10.2, 13.0, 4.8, 0.010),
    ]
    for idx, (cx, cy0, cz0, sx, sy, sz, spd) in enumerate(beat3_storm_specs, start=1):
        cobj = _create_cloud_mesh(f"Env_Beat3StormCloud_{idx:02d}", (cx, cy0, cz0), sx, sy, sz, lobes=6)
        # Subtle slow atmospheric drift so cloud banks stay right behind Beat 3 & Beats 5C-6!
        for f in range(1, total_frames + 1, 30):
            ff = float(f)
            dive_u = C.smootherstep(900.0, 1200.0, ff)
            y_cur = cy0 - spd * (ff - 750.0)
            z_cur = cz0 + 2.8 * dive_u
            cobj.location = Vector((cx, y_cur, z_cur))
            cobj.keyframe_insert("location", frame=f)
        cobj.location = Vector((cx, cy0 - spd * (float(total_frames) - 750.0), cz0 + 2.8))
        cobj.keyframe_insert("location", frame=total_frames)
        _set_fcurve_interp(cobj, "LINEAR", prefix="location")
        clouds.append(cobj)

    # ── 3. Rich 3D Sunset-Lit Puffy Cumulus Banks Right Outside Open Doorway (Beats 5-6) ──
    # Shot 5B looks out the open door along (-X, +Y); Shots 5C & 6A look across (+X, +Y).
    sunset_cumulus_specs = [
        # Open-doorway sightline (-X, +Y) puffy golden cumulus clouds
        (-16.5, +19.5, +3.6, 5.2, 6.8, 2.8, 0.025),
        (-21.0, +27.5, +6.4, 6.8, 8.4, 3.6, 0.022),
        (-26.0, +16.5, +1.6, 6.2, 8.0, 3.0, 0.020),
        (-29.5, +33.0, +9.2, 8.2, 10.4, 4.2, 0.018),
        (-34.0, +23.5, +4.4, 8.8, 11.2, 4.0, 0.016),
        (-20.0, +11.0, +8.2, 5.8, 7.2, 3.0, 0.020),
        # Exterior showcase (+X, +Y) horizon puffy sunset clouds
        (+15.0, +16.5, +3.4, 6.0, 7.8, 3.0, 0.018),
        (+22.0, +25.0, +6.8, 7.6, 9.6, 3.6, 0.015),
        (+28.5, +19.0, +2.0, 8.4, 10.6, 3.8, 0.014),
    ]
    for idx, (cx, cy0, cz0, sx, sy, sz, spd) in enumerate(sunset_cumulus_specs, start=1):
        cobj = _create_cloud_mesh(f"Env_SunsetCumulus_{idx:02d}", (cx, cy0, cz0), sx, sy, sz, lobes=6)
        for f in range(1040, total_frames + 1, 20):
            ff = float(f)
            cobj.location = Vector((cx, cy0 - spd * (ff - 1350.0), cz0))
            cobj.keyframe_insert("location", frame=f)
        cobj.location = Vector((cx, cy0 - spd * (float(total_frames) - 1350.0), cz0))
        cobj.keyframe_insert("location", frame=total_frames)
        _set_fcurve_interp(cobj, "LINEAR", prefix="location")
        _key_visibility(cobj, [(1040, total_frames)], total_frames)
        clouds.append(cobj)

    # ── 4. Textured Dusk Terrain & Bright Runway Approach Light Grid (`Z = -22.0`, Beats 4B-6) ──
    runway_root = bpy.data.objects.new("Env_RunwayApproach_Root", None)
    runway_root.parent = root
    _link_obj(runway_root, col)

    bm_rwy = bmesh.new()
    rwy_z = -22.0

    # Broad textured dusk coastal/city terrain plane (`240m x 240m`, covers BOTH -X and +X horizons!)
    _add_box(bm_rwy, (0.0, +12.0, rwy_z - 0.55), (240.0, 240.0, 0.7), mat_index=0)

    # Primary Airport Runway & Approach Light Rows centered at `X = -24.5` (DEAD-ON Shot 5B doorway sightline!)
    rwy1_x = -24.5
    _add_box(bm_rwy, (rwy1_x, +16.0, rwy_z - 0.12), (14.5, 165.0, 0.28), mat_index=1)

    for i in range(-18, 30):
        ly = i * 3.2
        m_edge = 2 if i > 4 else 3  # Warm amber near approach end, crisp bright white down runway
        _add_box(bm_rwy, (rwy1_x + 7.1, ly, rwy_z + 0.24), (0.62, 0.62, 0.46), mat_index=m_edge)
        _add_box(bm_rwy, (rwy1_x - 7.1, ly, rwy_z + 0.24), (0.62, 0.62, 0.46), mat_index=m_edge)
        if i >= 4:
            _add_box(bm_rwy, (rwy1_x, ly, rwy_z + 0.20), (0.48, 0.90, 0.34), mat_index=2)
        else:
            # Bright ALSF-2 5-lamp amber approach light barrettes leading right into the runway threshold!
            for bx in (-2.6, -1.3, 0.0, +1.3, +2.6):
                _add_box(bm_rwy, (rwy1_x + bx, ly, rwy_z + 0.26), (0.46, 0.46, 0.38), mat_index=3)

    # Green runway threshold bar (`Y = +12.8`) + Crimson/White PAPI glide-slope cluster
    for tx in range(-6, 7):
        _add_box(bm_rwy, (rwy1_x + tx * 1.15, +12.8, rwy_z + 0.30), (0.52, 0.52, 0.40), mat_index=5)
    for px_i in range(4):
        m_papi = 4 if px_i < 2 else 2
        _add_box(bm_rwy, (rwy1_x + 9.2 + px_i * 1.6, +16.8, rwy_z + 0.34), (0.66, 0.66, 0.50), mat_index=m_papi)

    # Parallel Secondary Runway / Approach Light Row on `+X` side (`X = +26.0`, visible in Shots 5C & 6A!)
    rwy2_x = +26.0
    _add_box(bm_rwy, (rwy2_x, +18.0, rwy_z - 0.12), (12.0, 155.0, 0.28), mat_index=1)
    for i in range(-14, 28):
        ly = i * 3.4
        m_edge = 3 if i < 6 else 2
        _add_box(bm_rwy, (rwy2_x - 5.8, ly, rwy_z + 0.24), (0.58, 0.58, 0.44), mat_index=m_edge)
        _add_box(bm_rwy, (rwy2_x + 5.8, ly, rwy_z + 0.24), (0.58, 0.58, 0.44), mat_index=m_edge)
        if i % 2 == 0:
            _add_box(bm_rwy, (rwy2_x, ly, rwy_z + 0.20), (0.46, 0.85, 0.34), mat_index=2)

    # Glowing Dusk City Street-Grid & Taxiway Avenue Light Rows (both -X and +X quadrants!)
    for gx in (-52.0, -40.0, -10.5, +10.5, +42.0, +56.0):
        for gy in range(-44, 86, 6):
            m_st = 3 if (int(abs(gx) + abs(gy)) % 3 != 0) else 2
            _add_box(bm_rwy, (gx, float(gy), rwy_z + 0.10), (0.48, 0.48, 0.34), mat_index=m_st)
    for gy_cross in (-22.0, +4.0, +28.0, +52.0, +74.0):
        for gx_pt in range(-72, 76, 6):
            if abs(gx_pt - rwy1_x) < 9.0 or abs(gx_pt - rwy2_x) < 8.0:
                continue
            m_cr = 3 if (abs(gx_pt) % 12 == 0) else 2
            _add_box(bm_rwy, (float(gx_pt), gy_cross, rwy_z + 0.08), (0.46, 0.46, 0.32), mat_index=m_cr)

    # Scattered dusk airport/city bokeh clusters across full terrain
    rng_city = random.Random(700)
    for _ in range(110):
        cx = rng_city.uniform(-85.0, +85.0)
        cy = rng_city.uniform(-55.0, +88.0)
        if abs(cx - rwy1_x) < 9.5 or abs(cx - rwy2_x) < 8.5:
            continue
        m_c = 3 if rng_city.random() < 0.64 else (2 if rng_city.random() < 0.86 else 4)
        sz = rng_city.uniform(0.36, 0.72)
        _add_box(bm_rwy, (cx, cy, rwy_z + 0.02), (sz, sz, sz * 0.72), mat_index=m_c)

    rwy_obj = _finalize_bmesh(
        bm_rwy,
        "Env_RunwayApproach_Lights",
        col,
        materials=[mat_ground_dusk, mat_rwy_asphalt, mat_rwy_white, mat_rwy_amber, mat_rwy_red, mat_rwy_green],
        smooth=False,
        parent=runway_root,
    )
    rwy_obj.visible_shadow = False

    # Animate runway scrolling smoothly aft right around Z = -22.0 during final approach (`f = 1040..1800`)
    for f in range(1040, total_frames + 1, 10):
        u = C.smootherstep(1040.0, float(total_frames), float(f))
        rwy_obj.location = Vector((0.0, C.lerp(+18.0, -22.0, u), C.lerp(-2.2, +0.6, u)))
        rwy_obj.keyframe_insert("location", frame=f)
    rwy_obj.location = Vector((0.0, -22.0, +0.6))
    rwy_obj.keyframe_insert("location", frame=total_frames)
    _set_fcurve_interp(rwy_obj, "LINEAR", prefix="location")

    # Strictly hidden above 35,000 ft storm deck (`f=1..1039`), visible on descent & approach (`f=1040..1800`)
    _key_visibility(rwy_obj, [(1040, total_frames)], total_frames)

    return (
        cloud_root,
        clouds,
        runway_root,
        [rwy_obj],
        [cloud_sunset_node],
        [cloud_light_node],
    )


def _build_dynamic_world(
    sunset_nodes: list[bpy.types.Node],
    lightning_nodes: list[bpy.types.Node],
) -> bpy.types.World:
    """
    Build dual-altitude procedural World sky (`Env_Airplane_Sky_World`) with true `Generated.Z` horizon
    mapping (`Z in [-0.40, +0.60] -> [0.0, 1.0]`, so `Z = 0.0` sits cleanly at `0.40` instead of clamping!):
      - Beats 1-3 (`35,000 ft` Storm Night): Luminous midnight-sapphire atmospheric horizon gradient
        (`(0.015, 0.035, 0.085)` zenith -> `(0.055, 0.115, 0.220)` horizon glow, Strength `0.98`) +
        subtle layered high-altitude cloud bands + cobalt lightning flashes (ZERO pitch-black void!).
      - Beats 4-6 (`700 ft` Golden-Hour Sunset Approach): Rich 3-stop vertical horizon gradient:
        deep twilight cobalt-violet zenith (`Z > 0.35`) -> blazing sunset apricot-gold horizon glow
        (`Z = 0.00..0.18`) -> misty dusk city/ground terrain tint below horizon (`Z < 0.0`,
        `(0.060, 0.075, 0.110)` — NEVER flat tan or pitch black!) + horizontal cloud wisps & sun halo!
    """
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Env_Airplane_Sky_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vnorm = nt.nodes.new("ShaderNodeVectorMath")
    vnorm.operation = "NORMALIZE"
    nt.links.new(tc.outputs["Generated"], vnorm.inputs[0])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vnorm.outputs["Vector"], sep.inputs["Vector"])

    # Map World ray elevation Z in [-0.40, +0.60] -> [0.0, 1.0] so true horizon Z=0.0 lands at Fac=0.40!
    mr_z = nt.nodes.new("ShaderNodeMapRange")
    mr_z.clamp = True
    mr_z.inputs["From Min"].default_value = -0.40
    mr_z.inputs["From Max"].default_value = +0.60
    mr_z.inputs["To Min"].default_value = 0.0
    mr_z.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr_z.inputs["Value"])

    # Horizontal-stretched atmospheric sky cloud-band noise (eliminates flat solid sky bands!)
    mp_atm = nt.nodes.new("ShaderNodeMapping")
    mp_atm.inputs["Scale"].default_value = (1.8, 1.8, 7.5)
    nt.links.new(vnorm.outputs["Vector"], mp_atm.inputs["Vector"])

    n_atm = nt.nodes.new("ShaderNodeTexNoise")
    n_atm.inputs["Scale"].default_value = 2.6
    n_atm.inputs["Detail"].default_value = 6.0
    n_atm.inputs["Roughness"].default_value = 0.62
    nt.links.new(mp_atm.outputs["Vector"], n_atm.inputs["Vector"])

    # ── Branch A: 35,000 ft Luminous Midnight-Sapphire Storm Night ──
    cr_storm = nt.nodes.new("ShaderNodeValToRGB")
    cr_storm.color_ramp.elements[0].position = 0.00
    cr_storm.color_ramp.elements[0].color = (0.020, 0.042, 0.095, 1.0)     # Z <= -0.40 (storm under-deck)
    cr_storm.color_ramp.elements[1].position = 1.00
    cr_storm.color_ramp.elements[1].color = (0.015, 0.035, 0.085, 1.0)     # Z >= +0.60 (midnight zenith)
    cr_storm.color_ramp.elements.new(0.28).color = (0.038, 0.080, 0.165, 1.0)  # Z = -0.12 (lower mist)
    cr_storm.color_ramp.elements.new(0.42).color = (0.055, 0.115, 0.220, 1.0)  # Z = +0.02 (horizon glow!)
    cr_storm.color_ramp.elements.new(0.72).color = (0.024, 0.054, 0.128, 1.0)  # Z = +0.32 (upper storm)
    nt.links.new(mr_z.outputs["Result"], cr_storm.inputs["Fac"])

    # Subtle high-altitude storm cloud wisps modulated by n_atm
    mul_st_n = nt.nodes.new("ShaderNodeMath")
    mul_st_n.operation = "MULTIPLY"
    nt.links.new(n_atm.outputs["Fac"], mul_st_n.inputs[0])
    mul_st_n.inputs[1].default_value = 0.24

    mix_storm_wisp = nt.nodes.new("ShaderNodeMix")
    mix_storm_wisp.data_type = "RGBA"
    nt.links.new(mul_st_n.outputs["Value"], mix_storm_wisp.inputs[0])
    nt.links.new(cr_storm.outputs["Color"], mix_storm_wisp.inputs[6])
    mix_storm_wisp.inputs[7].default_value = (0.095, 0.175, 0.320, 1.0)

    # Lightning flash additive tint in storm sky
    world_light_node = nt.nodes.new("ShaderNodeValue")
    world_light_node.label = "WorldLightningFlash"
    world_light_node.outputs[0].default_value = 0.0
    lightning_nodes.append(world_light_node)

    mix_storm_flash = nt.nodes.new("ShaderNodeMix")
    mix_storm_flash.data_type = "RGBA"
    mul_lf = nt.nodes.new("ShaderNodeMath")
    mul_lf.operation = "MULTIPLY"
    mul_lf.use_clamp = True
    nt.links.new(world_light_node.outputs[0], mul_lf.inputs[0])
    mul_lf.inputs[1].default_value = 0.68
    nt.links.new(mul_lf.outputs["Value"], mix_storm_flash.inputs[0])
    nt.links.new(mix_storm_wisp.outputs[2], mix_storm_flash.inputs[6])
    mix_storm_flash.inputs[7].default_value = (0.38, 0.70, 1.0, 1.0)

    # ── Branch B: 700 ft Golden-Hour Sunset Approach (True 3-Stop Horizon Gradient) ──
    cr_sunset = nt.nodes.new("ShaderNodeValToRGB")
    cr_sunset.color_ramp.elements[0].position = 0.00
    cr_sunset.color_ramp.elements[0].color = (0.060, 0.075, 0.110, 1.0)    # Z < 0.0: misty dusk terrain tint
    cr_sunset.color_ramp.elements[1].position = 1.00
    cr_sunset.color_ramp.elements[1].color = (0.038, 0.068, 0.205, 1.0)    # Z > 0.35: twilight cobalt-violet zenith
    cr_sunset.color_ramp.elements.new(0.28).color = (0.145, 0.125, 0.175, 1.0)  # Z = -0.12: dusk mauve-slate haze
    cr_sunset.color_ramp.elements.new(0.41).color = (1.12, 0.50, 0.17, 1.0)     # Z = +0.01: sunset apricot-gold horizon
    cr_sunset.color_ramp.elements.new(0.56).color = (0.86, 0.38, 0.22, 1.0)     # Z = +0.16: upper apricot-peach band
    cr_sunset.color_ramp.elements.new(0.76).color = (0.14, 0.12, 0.28, 1.0)     # Z = +0.36: deep twilight violet
    nt.links.new(mr_z.outputs["Result"], cr_sunset.inputs["Fac"])

    # Soft horizontal sunset cirrus cloud streaks (only above horizon Z > -0.05!)
    mr_above = nt.nodes.new("ShaderNodeMapRange")
    mr_above.clamp = True
    mr_above.inputs["From Min"].default_value = -0.05
    mr_above.inputs["From Max"].default_value = +0.25
    mr_above.inputs["To Min"].default_value = 0.0
    mr_above.inputs["To Max"].default_value = 0.26
    nt.links.new(sep.outputs["Z"], mr_above.inputs["Value"])

    mul_sun_w = nt.nodes.new("ShaderNodeMath")
    mul_sun_w.operation = "MULTIPLY"
    nt.links.new(n_atm.outputs["Fac"], mul_sun_w.inputs[0])
    nt.links.new(mr_above.outputs["Result"], mul_sun_w.inputs[1])

    mix_sun_wisp = nt.nodes.new("ShaderNodeMix")
    mix_sun_wisp.data_type = "RGBA"
    nt.links.new(mul_sun_w.outputs["Value"], mix_sun_wisp.inputs[0])
    nt.links.new(cr_sunset.outputs["Color"], mix_sun_wisp.inputs[6])
    mix_sun_wisp.inputs[7].default_value = (1.18, 0.58, 0.26, 1.0)

    # Directional golden sun-disc halo framed cleanly outside port doorway (`dir = normalize(-0.74, +0.64, +0.11)`)
    vdot = nt.nodes.new("ShaderNodeVectorMath")
    vdot.operation = "DOT_PRODUCT"
    nt.links.new(vnorm.outputs["Vector"], vdot.inputs[0])
    vdot.inputs[1].default_value = (-0.752, 0.650, 0.112)

    mr_halo = nt.nodes.new("ShaderNodeMapRange")
    mr_halo.clamp = True
    mr_halo.inputs["From Min"].default_value = 0.82
    mr_halo.inputs["From Max"].default_value = 0.996
    mr_halo.inputs["To Min"].default_value = 0.0
    mr_halo.inputs["To Max"].default_value = 1.0
    nt.links.new(vdot.outputs["Value"], mr_halo.inputs["Value"])

    pw_halo = nt.nodes.new("ShaderNodeMath")
    pw_halo.operation = "POWER"
    nt.links.new(mr_halo.outputs["Result"], pw_halo.inputs[0])
    pw_halo.inputs[1].default_value = 2.8

    mix_sun_halo = nt.nodes.new("ShaderNodeMix")
    mix_sun_halo.data_type = "RGBA"
    nt.links.new(pw_halo.outputs["Value"], mix_sun_halo.inputs[0])
    nt.links.new(mix_sun_wisp.outputs[2], mix_sun_halo.inputs[6])
    mix_sun_halo.inputs[7].default_value = (1.75, 0.92, 0.38, 1.0)

    # ── Master Storm <-> Sunset Blend driven by C.sky_sunset_blend_at(f) ──
    world_sunset_node = nt.nodes.new("ShaderNodeValue")
    world_sunset_node.label = "WorldSunsetBlend"
    world_sunset_node.outputs[0].default_value = 0.0
    sunset_nodes.append(world_sunset_node)

    mix_sky = nt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    nt.links.new(world_sunset_node.outputs[0], mix_sky.inputs[0])
    nt.links.new(mix_storm_flash.outputs[2], mix_sky.inputs[6])
    nt.links.new(mix_sun_halo.outputs[2], mix_sky.inputs[7])

    # Dynamic Background Strength: 0.98 (luminous storm night) + 1.35 * lightning -> 1.20 (golden-hour sunset)
    mix_str = nt.nodes.new("ShaderNodeMix")
    mix_str.data_type = "FLOAT"
    nt.links.new(world_sunset_node.outputs[0], mix_str.inputs[0])
    mix_str.inputs[2].default_value = 0.98
    mix_str.inputs[3].default_value = 1.20

    ma_str = nt.nodes.new("ShaderNodeMath")
    ma_str.operation = "MULTIPLY_ADD"
    nt.links.new(world_light_node.outputs[0], ma_str.inputs[0])
    ma_str.inputs[1].default_value = 1.35
    nt.links.new(mix_str.outputs[0], ma_str.inputs[2])

    nt.links.new(mix_sky.outputs[2], bg.inputs["Color"])
    nt.links.new(ma_str.outputs["Value"], bg.inputs["Strength"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if scene.render.engine == "CYCLES":
        scene.cycles.transparent_max_bounces = max(18, scene.cycles.transparent_max_bounces)

    return world


# ============================================================================
# 7. V14 WARM/COOL CINEMA LIGHTING RIG + MANDATORY 0.42m SOFTBOX EYE CATCHLIGHT
# ============================================================================
def _build_lighting_rig(
    col: bpy.types.Collection,
    root: bpy.types.Object,
    total_frames: int,
) -> dict[str, bpy.types.Object]:
    """
    Build sculpted AgX-safe V14 Warm/Cool cinema lighting rig (moody contrast, zero blown-out skin!):
      1. `eye_catchlight`: Mandatory 0.42m AREA softbox (`22 W`, `diffuse_factor=0.06`,
         `specular_factor=1.65`) smoothly quaternion-tracking `C.actor_eyes_world_at(f)`!
      2. `cabin_warm_key`: Warm 3900K dramatic 3/4 Rembrandt vestibule key (`(-0.35, -0.75, 2.15)`,
         `18 W -> 11.5 W`) sculpting cheekbones, nose bridge, brow furrow & handle without washout.
      3. `cabin_cool_rim`: Controlled 8200K sapphire-blue ceiling cove rim (`18 W -> 11 W`).
      4. `cabin_aisle_fill`: Subtle cabin aisle depth fill (`14 W`) keeping seat rows readable.
      5. `porthole_cyan_rim`: Subtle cool cyan-blue rim light from the oval porthole
         (`(-1.72, 0.0, 1.48)`) active during Beats 1-3 (`14 W` + storm lightning pulse).
      6. `storm_lightning`: Tamed 9500K cobalt exterior lightning AREA light (`C.lightning_flash_at(f)`).
      7. `sunset_sun`: Directional SUN transitioning from cool storm moonlight -> 3600K golden sunset.
      8. `doorway_sunset_shaft` + `doorway_golden_rim`: Warm golden-amber rim shaft pouring through
         the porthole (Beat 4B) and open exit doorway (Beats 5-6).
      9. `exterior_rim_light` (`Env_Exterior_Rim_Light`): Dedicated Exterior Moonlight / Rim Key active
         during Beats 2-4 (`f=301..1060`) illuminating the 3 stainless-steel Cybertrucks, exterior
         fuselage skin, and backlit storm clouds with crisp metallic specular reflections!
     10. `exterior_hero_key`: Exterior front-3/4 key sculpting the 3 Cybertrucks (Beats 2-3) and
         open-door survivor showcase (Beats 5C-6).
    """
    def _add_area(
        name: str,
        loc: tuple[float, float, float],
        target: tuple[float, float, float],
        energy: float,
        color: tuple[float, float, float],
        size: float,
        diffuse_fac: float = 1.0,
        specular_fac: float = 1.0,
        spread_deg: float | None = None,
    ) -> bpy.types.Object:
        ld = bpy.data.lights.new(f"{name}_Data", type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = size
        if hasattr(ld, "diffuse_factor"):
            ld.diffuse_factor = diffuse_fac
        if hasattr(ld, "specular_factor"):
            ld.specular_factor = specular_fac
        if spread_deg is not None and hasattr(ld, "spread"):
            ld.spread = math.radians(spread_deg)
        obj = bpy.data.objects.new(name, ld)
        obj.location = Vector(loc)
        obj.rotation_euler = _aim_euler(loc, target)
        obj.visible_camera = False
        obj.parent = root
        _link_obj(obj, col)
        return obj

    # 1. MANDATORY V14 0.42m Softbox Eye Catchlight (`22 W`, `diffuse=0.06`, `specular=1.65`)
    # Crisp bright dual cornea catchlights with virtually ZERO diffuse wash onto skin,
    # smoothly quaternion-aimed at `C.actor_eyes_world_at(f)` across all 1800 frames!
    eye_loc = (-1.42, -0.44, 1.74)
    eye_catch = _add_area(
        "Env_Passenger_EyeCatchlight",
        loc=eye_loc,
        target=C.actor_eyes_world_at(1.0),
        energy=22.0,
        color=(1.0, 0.96, 0.92),
        size=0.42,
        diffuse_fac=0.06,
        specular_fac=1.65,
    )
    eye_catch.rotation_mode = "QUATERNION"
    eye_track_frames = sorted(
        {1, *range(1, total_frames + 1, 20), *range(1312, 1388, 4), total_frames}
    )
    prev_eq: Quaternion | None = None
    for f in eye_track_frames:
        if 1 <= f <= total_frames:
            q_eye = _aim_quat(eye_loc, C.actor_eyes_world_at(float(f)))
            if prev_eq is not None and prev_eq.dot(q_eye) < 0.0:
                q_eye = -q_eye
            prev_eq = q_eye
            eye_catch.rotation_quaternion = q_eye
            eye_catch.keyframe_insert("rotation_quaternion", frame=f)
    _set_fcurve_interp(eye_catch, "LINEAR", prefix="rotation_quaternion")

    # 2. Warm 3900K Dramatic 3/4 Rembrandt Cabin Vestibule Key (`18 W`, ~41% of old 44 W)
    cabin_warm_key = _add_area(
        "Env_Cabin_WarmVestibuleKey",
        loc=(-0.35, -0.75, 2.15),
        target=(-1.14, +0.04, 1.38),
        energy=18.0,
        color=(1.0, 0.80, 0.56),
        size=0.62,
        diffuse_fac=0.88,
        specular_fac=0.72,
        spread_deg=88.0,
    )

    # 3. Cool Sapphire Cabin Ceiling Cove Rim (`8200K`, dialed back for moody contrast)
    cabin_cool_rim = _add_area(
        "Env_Cabin_CoolCoveRim",
        loc=(+0.46, +0.52, 2.24),
        target=(-1.05, +0.00, 1.24),
        energy=18.0,
        color=(0.38, 0.70, 1.0),
        size=1.35,
        diffuse_fac=0.72,
        specular_fac=0.95,
    )

    # 4. Subtle Cabin Aisle & Seat-Row Depth Fill (keeps co-passenger & seats readable without washout)
    cabin_aisle_fill = _add_area(
        "Env_Cabin_AisleFill",
        loc=(+0.14, -2.05, 2.16),
        target=(+0.05, +0.40, 0.85),
        energy=14.0,
        color=(0.90, 0.88, 0.86),
        size=1.45,
        diffuse_fac=0.80,
        specular_fac=0.35,
    )

    # 5. Subtle Cool Cyan-Blue Rim Light from Oval Porthole (`(-1.72, 0.0, 1.48)`) — Beats 1-3!
    porthole_cyan_rim = _add_area(
        "Env_Porthole_CyanRim",
        loc=(-1.72, 0.00, 1.48),
        target=(-0.96, +0.02, 1.54),
        energy=14.0,
        color=(0.30, 0.74, 1.0),
        size=0.30,
        diffuse_fac=0.62,
        specular_fac=1.40,
        spread_deg=78.0,
    )

    # 6. Exterior Cobalt Storm Lightning AREA Light outside oval porthole (`C.lightning_flash_at(f)`)
    storm_lightning = _add_area(
        "Env_Storm_LightningFlash",
        loc=(-4.60, -0.22, 1.62),
        target=(-1.02, +0.02, 1.38),
        energy=10.0,
        color=(0.44, 0.76, 1.0),
        size=2.60,
        diffuse_fac=0.85,
        specular_fac=1.25,
    )

    # 7. Dynamic Directional SUN (Cool Storm Moonlight -> 3600K Golden-Hour Sunset)
    sun_data = bpy.data.lights.new("Env_Sunset_Sun_Data", type="SUN")
    sun_data.energy = 0.75
    sun_data.color = (0.46, 0.68, 1.0)
    sun_data.angle = math.radians(2.8)
    sunset_sun = bpy.data.objects.new("Env_Sunset_Sun", sun_data)
    sunset_sun.location = Vector((-12.0, 4.0, 5.0))
    sunset_sun.rotation_euler = _aim_euler((-12.0, -3.5, 3.2), (0.0, 0.0, 1.0))
    sunset_sun.parent = root
    _link_obj(sunset_sun, col)

    # 8A. Golden-Hour Doorway Sunset Shaft (`3600K`, floods porthole in Beat 4B & open doorway in Beats 5-6!)
    doorway_sunset = _add_area(
        "Env_Doorway_SunsetShaft",
        loc=(-3.45, -0.32, 1.38),
        target=(-0.62, +0.16, 1.12),
        energy=0.0,
        color=(1.0, 0.62, 0.24),
        size=1.50,
        diffuse_fac=0.88,
        specular_fac=1.15,
    )

    # 8B. Focused Warm Golden-Amber Rim Shaft right at Open Doorway Edge — Beats 5-6!
    doorway_golden_rim = _add_area(
        "Env_Doorway_GoldenRim",
        loc=(-1.74, -0.06, 1.54),
        target=(-0.74, +0.02, 1.46),
        energy=0.0,
        color=(1.0, 0.64, 0.24),
        size=0.55,
        diffuse_fac=0.45,
        specular_fac=1.45,
        spread_deg=76.0,
    )

    # 9. Dedicated Exterior Moonlight / Rim Key (`Env_Exterior_Rim_Light`) — Beats 2-4 (`f=301..1060`)!
    # Rakes across all 3 stainless-steel Cybertrucks, exterior fuselage skin & backlit storm clouds!
    ext_rim_light = _add_area(
        "Env_Exterior_Rim_Light",
        loc=(-2.20, +5.80, 6.40),
        target=(-3.85, 0.00, 1.55),
        energy=0.0,
        color=(0.68, 0.86, 1.0),
        size=5.80,
        diffuse_fac=0.82,
        specular_fac=1.70,
    )

    # 10. Exterior Front-3/4 Hero Engineering Key (illuminates Cybertrucks in Beats 2-3 & open door in 5C-6)
    ext_hero_key = _add_area(
        "Env_Exterior_HeroKey",
        loc=(-7.20, -4.40, 4.50),
        target=(-3.30, 0.00, 1.50),
        energy=0.0,
        color=(0.76, 0.90, 1.0),
        size=4.60,
        diffuse_fac=0.90,
        specular_fac=1.20,
    )

    # ── Animate Storm Lightning & Porthole Cyan Rim (dense around every storm strike!) ──
    lightning_frames: set[int] = {1, 900, 960, 1050, 1185, total_frames}
    for f in range(1, 1185, 6):
        lightning_frames.add(f)
    for peak in (18, 29, 144, 156, 268, 520):
        for df in range(-12, 13):
            if 1 <= peak + df <= total_frames:
                lightning_frames.add(peak + df)

    for f in sorted(lightning_frames):
        lf = C.lightning_flash_at(float(f))
        sb = C.sky_sunset_blend_at(float(f))
        storm_mask = 1.0 - sb
        storm_lightning.data.energy = (10.0 + 260.0 * lf) * storm_mask
        storm_lightning.data.keyframe_insert("energy", frame=f)
        porthole_cyan_rim.data.energy = (14.0 + 36.0 * lf) * storm_mask
        porthole_cyan_rim.data.keyframe_insert("energy", frame=f)
    _set_fcurve_interp(storm_lightning.data, "LINEAR")
    _set_fcurve_interp(porthole_cyan_rim.data, "LINEAR")

    # ── Animate Dual-Altitude Sun, Golden Doorway Rim/Shaft & Sculpted Cabin Key Balance ──
    for f in range(1, total_frames + 1, 12):
        ff = float(f)
        sb = C.sky_sunset_blend_at(ff)
        door_open_u = C.smootherstep(1292.0, 1385.0, ff)

        # Sun transitions smoothly from storm moonlight -> golden sunset
        sun_data.energy = C.lerp(0.75, 3.80, sb)
        sun_data.color = (
            C.lerp(0.46, 1.00, sb),
            C.lerp(0.68, 0.62, sb),
            C.lerp(1.00, 0.28, sb),
        )
        sun_data.keyframe_insert("energy", frame=f)
        sun_data.keyframe_insert("color", frame=f)

        # Golden doorway shaft + focused warm amber doorway rim in Beats 5-6
        doorway_sunset.data.energy = sb * (48.0 + 135.0 * door_open_u)
        doorway_sunset.data.keyframe_insert("energy", frame=f)
        doorway_golden_rim.data.energy = sb * 34.0 * door_open_u
        doorway_golden_rim.data.keyframe_insert("energy", frame=f)

        # Sculpted Rembrandt cabin key & cool rim dial back as warm golden doorway shaft opens
        cabin_warm_key.data.energy = C.lerp(18.0, 11.5, door_open_u)
        cabin_warm_key.data.keyframe_insert("energy", frame=f)
        cabin_cool_rim.data.energy = C.lerp(18.0, 11.0, sb)
        cabin_cool_rim.data.keyframe_insert("energy", frame=f)

    # Exact final frame 1800 keys
    for f_end in (total_frames,):
        sun_data.energy = 3.80
        sun_data.color = (1.00, 0.62, 0.28)
        sun_data.keyframe_insert("energy", frame=f_end)
        sun_data.keyframe_insert("color", frame=f_end)
        doorway_sunset.data.energy = 183.0
        doorway_sunset.data.keyframe_insert("energy", frame=f_end)
        doorway_golden_rim.data.energy = 34.0
        doorway_golden_rim.data.keyframe_insert("energy", frame=f_end)
        cabin_warm_key.data.energy = 11.5
        cabin_warm_key.data.keyframe_insert("energy", frame=f_end)
        cabin_cool_rim.data.energy = 11.0
        cabin_cool_rim.data.keyframe_insert("energy", frame=f_end)

    # Dedicated Exterior Moonlight / Rim Light schedule (strictly active during Beats 2-4 `f=301..1060`!)
    for f, energy, col_rgb in (
        (1, 0.0, (0.68, 0.86, 1.0)),
        (296, 0.0, (0.68, 0.86, 1.0)),
        (301, 420.0, (0.68, 0.86, 1.0)),
        (335, 680.0, (0.68, 0.86, 1.0)),
        (920, 680.0, (0.72, 0.88, 1.0)),
        (1015, 320.0, (0.95, 0.78, 0.56)),
        (1060, 120.0, (1.00, 0.72, 0.44)),
        (1070, 0.0, (1.00, 0.72, 0.44)),
        (total_frames, 0.0, (1.00, 0.72, 0.44)),
    ):
        ext_rim_light.data.energy = energy
        ext_rim_light.data.color = col_rgb
        ext_rim_light.data.keyframe_insert("energy", frame=f)
        ext_rim_light.data.keyframe_insert("color", frame=f)

    # Exterior Hero Key schedule (off during interior Beat 1 & 4B; crisp steel-blue in Beats 2-3;
    # warm golden-neutral during exterior Beats 5C-6!)
    for f, energy, col_rgb in (
        (1, 0.0, (0.76, 0.90, 1.0)),
        (295, 0.0, (0.76, 0.90, 1.0)),
        (335, 340.0, (0.76, 0.90, 1.0)),
        (910, 340.0, (0.76, 0.90, 1.0)),
        (1060, 160.0, (1.0, 0.80, 0.56)),
        (1080, 0.0, (1.0, 0.80, 0.56)),
        (1405, 0.0, (1.0, 0.80, 0.56)),
        (1430, 175.0, (1.0, 0.82, 0.60)),
        (total_frames, 175.0, (1.0, 0.82, 0.60)),
    ):
        ext_hero_key.data.energy = energy
        ext_hero_key.data.color = col_rgb
        ext_hero_key.data.keyframe_insert("energy", frame=f)
        ext_hero_key.data.keyframe_insert("color", frame=f)

    for ld in (
        sun_data,
        doorway_sunset.data,
        doorway_golden_rim.data,
        cabin_warm_key.data,
        cabin_cool_rim.data,
        ext_rim_light.data,
        ext_hero_key.data,
    ):
        _set_fcurve_interp(ld, "LINEAR")

    return {
        "eye_catchlight": eye_catch,
        "cabin_warm_key": cabin_warm_key,
        "cabin_cool_rim": cabin_cool_rim,
        "cabin_aisle_fill": cabin_aisle_fill,
        "porthole_cyan_rim": porthole_cyan_rim,
        "storm_lightning": storm_lightning,
        "sunset_sun": sunset_sun,
        "doorway_sunset_shaft": doorway_sunset,
        "doorway_golden_rim": doorway_golden_rim,
        "exterior_rim_light": ext_rim_light,
        "exterior_hero_key": ext_hero_key,
    }


# ============================================================================
# 8. SHADER NODE ANIMATION DRIVERS (X-RAY, SUNSET BLEND, LIGHTNING FLASH)
# ============================================================================
def _animate_env_shader_nodes(
    xray_nodes: list[bpy.types.Node],
    sunset_nodes: list[bpy.types.Node],
    lightning_nodes: list[bpy.types.Node],
    total_frames: int,
) -> None:
    """Keyframe all environment ShaderNodeValue drivers via Blender 5.x Slotted Actions."""
    # 1. Fuselage & Port Bin X-Ray Cutaway (`C.fuselage_xray_at(f)`)
    xr_frames = sorted(
        {
            1, 298, *range(301, 360, 3), 600, 900,
            *range(912, 1026, 4), total_frames,
        }
    )
    for node in xray_nodes:
        for f in xr_frames:
            if 1 <= f <= total_frames:
                node.outputs[0].default_value = C.fuselage_xray_at(float(f))
                node.outputs[0].keyframe_insert("default_value", frame=f)
        _set_fcurve_interp(node.id_data, "LINEAR")

    # 2. Sky & Cloud Golden-Hour Sunset Transition (`C.sky_sunset_blend_at(f)`)
    sun_frames = sorted({1, 925, *range(930, 1188, 6), 1200, total_frames})
    for node in sunset_nodes:
        for f in sun_frames:
            if 1 <= f <= total_frames:
                node.outputs[0].default_value = C.sky_sunset_blend_at(float(f))
                node.outputs[0].keyframe_insert("default_value", frame=f)
        _set_fcurve_interp(node.id_data, "LINEAR")

    # 3. Storm World & Cloud Internal Lightning Flashes (`C.lightning_flash_at(f)`)
    lt_frames: set[int] = {1, 900, 960, total_frames}
    for peak in (18, 29, 144, 156, 268, 520):
        for df in range(-10, 11):
            if 1 <= peak + df <= total_frames:
                lt_frames.add(peak + df)
    for node in lightning_nodes:
        for f in sorted(lt_frames):
            val = C.lightning_flash_at(float(f)) * (1.0 - C.sky_sunset_blend_at(float(f)))
            node.outputs[0].default_value = val
            node.outputs[0].keyframe_insert("default_value", frame=f)
        _set_fcurve_interp(node.id_data, "LINEAR")


# ============================================================================
# PUBLIC ENTRYPOINT
# ============================================================================
def build_environment(
    col: bpy.types.Collection,
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build the complete Episode #17 Commercial Airliner Cabin & Dual-Altitude Sky Environment.
    Returns a structured dict containing all objects, lights, world, X-ray nodes & materials.
    """
    if col is None:
        col = bpy.context.scene.collection

    env_root = bpy.data.objects.new("Env_Cabin_Root", None)
    env_root.empty_display_type = "PLAIN_AXES"
    env_root.empty_display_size = 0.75
    env_root.location = Vector((0.0, 0.0, 0.0))
    _link_obj(env_root, col)

    xray_value_nodes: list[bpy.types.Node] = []
    sunset_value_nodes: list[bpy.types.Node] = []
    lightning_value_nodes: list[bpy.types.Node] = []

    # ── Materials (V14 3-Layer Procedural PBR + Dual-Mode X-Ray + Shadow-Ray Bypass) ──
    mat_port_white, xr_pw = M.make_fuselage_xray_mat(
        "Mat_Env_PortSkin_White",
        (0.84, 0.87, 0.90),
        (0.72, 0.76, 0.81),
        rough_lo=0.20,
        rough_hi=0.36,
        metallic=0.32,
        xray_rgb=(0.14, 0.88, 1.0),
        rim_power=3.3,
        xray_strength=1.85,
    )
    mat_port_navy, xr_pn = M.make_fuselage_xray_mat(
        "Mat_Env_PortSkin_Navy",
        (0.032, 0.062, 0.135),
        (0.018, 0.038, 0.090),
        rough_lo=0.22,
        rough_hi=0.38,
        metallic=0.38,
        xray_rgb=(0.12, 0.84, 1.0),
        rim_power=3.4,
        xray_strength=1.75,
    )
    mat_port_crimson, xr_pc = M.make_fuselage_xray_mat(
        "Mat_Env_PortSkin_Crimson",
        (0.66, 0.055, 0.065),
        (0.48, 0.032, 0.042),
        rough_lo=0.22,
        rough_hi=0.36,
        metallic=0.22,
        xray_rgb=(0.16, 0.90, 1.0),
        rim_power=3.4,
        xray_strength=1.75,
    )
    mat_port_liner, xr_pl = M.make_fuselage_xray_mat(
        "Mat_Env_PortCabin_IvoryLiner",
        (0.76, 0.74, 0.70),
        (0.66, 0.64, 0.60),
        rough_lo=0.38,
        rough_hi=0.58,
        metallic=0.04,
        xray_rgb=(0.14, 0.86, 1.0),
        rim_power=3.6,
        xray_strength=1.55,
    )
    mat_port_bin_xr, xr_pb = M.make_fuselage_xray_mat(
        "Mat_Env_PortBin_XRay",
        (0.78, 0.76, 0.72),
        (0.68, 0.66, 0.62),
        rough_lo=0.34,
        rough_hi=0.52,
        metallic=0.05,
        xray_rgb=(0.14, 0.86, 1.0),
        rim_power=3.6,
        xray_strength=1.45,
    )
    xray_value_nodes.extend([xr_pw, xr_pn, xr_pc, xr_pl, xr_pb])

    # Solid starboard fuselage & cabin interior materials
    mat_stbd_white = M.make_3layer_pbr(
        "Mat_Env_StbdSkin_White", (0.84, 0.87, 0.90), (0.72, 0.76, 0.81),
        rough_lo=0.20, rough_hi=0.36, metallic=0.32, coat=0.24, noise_scale=9.0, bump_strength=0.06,
    )
    mat_stbd_navy = M.make_3layer_pbr(
        "Mat_Env_StbdSkin_Navy", (0.032, 0.062, 0.135), (0.018, 0.038, 0.090),
        rough_lo=0.22, rough_hi=0.38, metallic=0.38, coat=0.22, noise_scale=10.0, bump_strength=0.06,
    )
    mat_stbd_crimson = M.make_3layer_pbr(
        "Mat_Env_StbdSkin_Crimson", (0.66, 0.055, 0.065), (0.48, 0.032, 0.042),
        rough_lo=0.22, rough_hi=0.36, metallic=0.22, coat=0.22, noise_scale=10.0, bump_strength=0.05,
    )
    mat_cabin_ivory = M.make_3layer_pbr(
        "Mat_Env_Cabin_IvoryComposite", (0.78, 0.76, 0.72), (0.68, 0.66, 0.62),
        rough_lo=0.36, rough_hi=0.56, metallic=0.04, coat=0.08, noise_scale=14.0, bump_scale=110.0, bump_strength=0.05,
    )
    mat_alu_bright = M.make_brushed_metal_pbr(
        "Mat_Env_BrushedAlu_Bright", (0.62, 0.66, 0.70), (0.48, 0.52, 0.57),
        rough_lo=0.16, rough_hi=0.32, metallic=0.94, coat=0.18,
    )
    mat_alu_dark = M.make_brushed_metal_pbr(
        "Mat_Env_BrushedAlu_Dark", (0.16, 0.18, 0.21), (0.10, 0.11, 0.14),
        rough_lo=0.22, rough_hi=0.40, metallic=0.90, coat=0.14,
    )
    mat_wing_skin = M.make_brushed_metal_pbr(
        "Mat_Env_WingSkin", (0.68, 0.71, 0.75), (0.54, 0.58, 0.63),
        rough_lo=0.22, rough_hi=0.38, metallic=0.84, coat=0.16, stretch_axis=(14.0, 2.0, 1.0),
    )
    mat_window_glass = M.make_borosilicate_glass(
        "Mat_Env_PassengerWindowGlass", tint_rgb=(0.90, 0.96, 1.0), roughness=0.024, transmission=0.94, bump_strength=0.008,
    )
    mat_divider_glass = M.make_borosilicate_glass(
        "Mat_Env_CabinDividerGlass", tint_rgb=(0.82, 0.90, 0.96), roughness=0.06, transmission=0.88, bump_strength=0.015,
    )
    mat_shade = M.make_3layer_pbr(
        "Mat_Env_WindowShade", (0.72, 0.70, 0.66), (0.62, 0.60, 0.56),
        rough_lo=0.52, rough_hi=0.72, noise_scale=18.0, bump_scale=120.0, bump_strength=0.08,
    )
    mat_carpet_aisle = M.make_3layer_pbr(
        "Mat_Env_Carpet_Aisle", (0.048, 0.072, 0.118), (0.030, 0.046, 0.080),
        rough_lo=0.82, rough_hi=0.96, noise_scale=28.0, bump_scale=220.0, bump_strength=0.18,
    )
    mat_carpet_side = M.make_3layer_pbr(
        "Mat_Env_Carpet_Side", (0.034, 0.044, 0.066), (0.022, 0.028, 0.044),
        rough_lo=0.84, rough_hi=0.97, noise_scale=24.0, bump_scale=200.0, bump_strength=0.16,
    )
    mat_vestibule_mat = M.make_3layer_pbr(
        "Mat_Env_Vestibule_RubberMat", (0.024, 0.026, 0.030), (0.014, 0.016, 0.019),
        rough_lo=0.68, rough_hi=0.86, noise_scale=32.0, bump_scale=180.0, bump_strength=0.16,
    )
    mat_caution_yellow = M.make_3layer_pbr(
        "Mat_Env_CautionYellow", (0.82, 0.56, 0.04), (0.64, 0.42, 0.02),
        rough_lo=0.34, rough_hi=0.54, metallic=0.12, noise_scale=16.0, bump_strength=0.07,
    )
    mat_seat_fabric = M.make_3layer_pbr(
        "Mat_Env_SeatFabric_Navy", (0.038, 0.074, 0.145), (0.022, 0.046, 0.098),
        rough_lo=0.72, rough_hi=0.90, noise_scale=26.0, bump_scale=210.0, bump_strength=0.14,
    )
    mat_antimacassar = M.make_3layer_pbr(
        "Mat_Env_Antimacassar_White", (0.86, 0.86, 0.84), (0.76, 0.76, 0.74),
        rough_lo=0.76, rough_hi=0.92, noise_scale=24.0, bump_scale=180.0, bump_strength=0.11,
    )
    mat_seat_shell = M.make_3layer_pbr(
        "Mat_Env_SeatShell_Slate", (0.14, 0.15, 0.17), (0.09, 0.10, 0.12),
        rough_lo=0.38, rough_hi=0.56, metallic=0.08, noise_scale=16.0, bump_scale=120.0, bump_strength=0.06,
    )
    mat_armrest = M.make_3layer_pbr(
        "Mat_Env_Armrest_Charcoal", (0.036, 0.038, 0.044), (0.022, 0.024, 0.028),
        rough_lo=0.44, rough_hi=0.66, noise_scale=20.0, bump_scale=140.0, bump_strength=0.09,
    )
    mat_jumpseat_crimson = M.make_3layer_pbr(
        "Mat_Env_Jumpseat_Crimson", (0.48, 0.045, 0.055), (0.32, 0.028, 0.036),
        rough_lo=0.68, rough_hi=0.86, noise_scale=22.0, bump_scale=190.0, bump_strength=0.13,
    )
    mat_chrome = M.make_brushed_metal_pbr(
        "Mat_Env_ChromeBuckle", (0.84, 0.86, 0.88), (0.72, 0.74, 0.78),
        rough_lo=0.08, rough_hi=0.18, metallic=0.98, coat=0.25, bump_strength=0.03,
    )
    mat_led_amber = M.make_emissive_mat("Mat_Env_FloorLED_Amber", (1.0, 0.62, 0.14), strength=2.9)
    mat_cove_blue = M.make_emissive_mat("Mat_Env_CoveLED_Sapphire", (0.28, 0.62, 1.0), strength=2.1)
    mat_reading_warm = M.make_emissive_mat("Mat_Env_ReadingLight_Warm", (1.0, 0.88, 0.68), strength=1.75)
    mat_exit_crimson = M.make_emissive_mat("Mat_Env_ExitSign_Crimson", (1.0, 0.065, 0.045), strength=4.6)
    mat_exit_white = M.make_emissive_mat("Mat_Env_ExitSign_White", (1.0, 0.98, 0.96), strength=2.2)
    mat_nav_red = M.make_emissive_mat("Mat_Env_WingNavRed", (1.0, 0.08, 0.05), strength=8.0)

    # ── 1. Fuselage Hull (Port X-Ray + Starboard Solid), Internal Ribs & Exterior Wing/Details ──
    fuselage_port = _build_fuselage_half(
        col,
        env_root,
        "port",
        materials=[mat_port_white, mat_port_navy, mat_port_crimson, mat_port_liner, mat_alu_bright],
    )
    fuselage_stbd = _build_fuselage_half(
        col,
        env_root,
        "starboard",
        materials=[mat_stbd_white, mat_stbd_navy, mat_stbd_crimson, mat_cabin_ivory, mat_alu_bright],
    )
    frames_obj, exterior_obj = _build_structural_frames_and_exterior_details(
        col,
        env_root,
        mat_alu_bright,
        mat_alu_dark,
        mat_stbd_crimson,
        mat_stbd_navy,
        mat_wing_skin,
        mat_nav_red,
    )
    window_panes = _build_passenger_windows(
        col,
        env_root,
        mat_window_glass,
        mat_alu_bright,
        mat_cabin_ivory,
        mat_shade,
    )

    # ── 2. Cabin Floor, Carpet, Kickplate & Floor-Path LEDs ──
    cabin_floor = _build_cabin_floor(
        col,
        env_root,
        mat_carpet_aisle,
        mat_carpet_side,
        mat_vestibule_mat,
        mat_alu_bright,
        mat_led_amber,
        mat_alu_dark,
        mat_caution_yellow,
    )

    # ── 3. Contoured Commercial Airline Seats (11 3-abreast rows, 100% camera-safe!) ──
    seats = _build_cabin_seats(
        col,
        env_root,
        mat_seat_fabric,
        mat_antimacassar,
        mat_seat_shell,
        mat_alu_bright,
        mat_armrest,
        mat_chrome,
    )

    # ── 4. Forward Port Galley/Jumpseat Partition & Starboard Half-Glass Divider ──
    bulkheads = _build_bulkhead_and_galley(
        col,
        env_root,
        mat_cabin_ivory,
        mat_alu_bright,
        mat_alu_dark,
        mat_jumpseat_crimson,
        mat_divider_glass,
        mat_led_amber,
    )

    # ── 5. Curved Overhead Luggage Bins, PSUs, Sapphire Cove LEDs & Crimson "EXIT" Sign ──
    overhead_bins, exit_sign = _build_overhead_and_exit_sign(
        col,
        env_root,
        mat_cabin_ivory,
        mat_port_bin_xr,
        mat_alu_bright,
        mat_alu_dark,
        mat_cove_blue,
        mat_reading_warm,
        mat_exit_crimson,
        mat_exit_white,
    )

    # ── 6. 3D Cumulonimbus Storm Clouds, 700 ft Runway Approach & Dynamic Dual-Altitude World ──
    cloud_root, clouds, runway_root, runway_lights, c_sun_nodes, c_lt_nodes = _build_clouds_and_runway(
        col, env_root, total_frames
    )
    sunset_value_nodes.extend(c_sun_nodes)
    lightning_value_nodes.extend(c_lt_nodes)
    world = _build_dynamic_world(sunset_value_nodes, lightning_value_nodes)

    # ── 7. V14 Warm/Cool Cinema Lighting Rig + Mandatory 0.42m Softbox Eye Catchlight ──
    lights = _build_lighting_rig(col, env_root, total_frames)

    # ── 8. Animate X-Ray, Sunset & Lightning Shader Nodes ──
    _animate_env_shader_nodes(
        xray_value_nodes,
        sunset_value_nodes,
        lightning_value_nodes,
        total_frames,
    )

    return {
        "root": env_root,
        "fuselage_port": fuselage_port,
        "fuselage_starboard": fuselage_stbd,
        "fuselage_frames": frames_obj,
        "exterior_details": exterior_obj,
        "window_panes": window_panes,
        "cabin_floor": cabin_floor,
        "seats": seats,
        "bulkheads": bulkheads,
        "overhead_bins": overhead_bins,
        "exit_sign": exit_sign,
        "cloud_root": cloud_root,
        "clouds": clouds,
        "runway_root": runway_root,
        "runway_lights": runway_lights,
        "world": world,
        "lights": lights,
        "xray_value_nodes": xray_value_nodes,
        "sunset_value_nodes": sunset_value_nodes,
        "lightning_value_nodes": lightning_value_nodes,
        "materials": {
            "port_white_xray": mat_port_white,
            "port_navy_xray": mat_port_navy,
            "port_crimson_xray": mat_port_crimson,
            "port_liner_xray": mat_port_liner,
            "port_bin_xray": mat_port_bin_xr,
            "stbd_white": mat_stbd_white,
            "cabin_ivory": mat_cabin_ivory,
            "alu_bright": mat_alu_bright,
            "alu_dark": mat_alu_dark,
            "window_glass": mat_window_glass,
            "carpet_aisle": mat_carpet_aisle,
            "seat_fabric": mat_seat_fabric,
            "antimacassar": mat_antimacassar,
            "exit_crimson": mat_exit_crimson,
            "cove_blue": mat_cove_blue,
            "led_amber": mat_led_amber,
        },
    }
