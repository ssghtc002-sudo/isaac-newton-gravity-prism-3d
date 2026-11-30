"""
labels_3d.py — V14 Action-First 3D Engineering Callouts & Perpendicular Pointer Reticles
for Episode #17: "What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps, 1800 frames).

Strictly enforces AGENTS.md V14 Section 3 + Anti-Clip Foreground Plane Architecture:
  - Action-First Plaque Discipline: Beats 1 (Hook), 4 (2023 Twist), 5B/5C/5D (Climax Door Pop,
    170-mph Hurricane & Extreme Panic), and 6 (Finale Showcase) are 100% PLAQUE-FREE!
  - Anti-Clip Foreground Safe Plane: Every plaque floats strictly IN FRONT of all scene geometry
    (`plane_dist = max(min_d, focus_dist * mult)`, well closer to the camera than the door plane
    `X = -1.68` and opaque fuselage shell) so door/fuselage mesh clipping is mathematically impossible!
  - Exactly 3 chamfered dark-obsidian plaques strictly on f/7.5–f/8.0 explanatory windows (`C.LABELS`):
      1. `plug_door`      (f=340..565,  Beat 2):  "WEDGE PLUG DOOR" / "OPENS INWARD FIRST"
         `NDC=(0.00, +0.66)`, `plane_dist = max(0.55, focus_dist * 0.52)`
      2. `pressure_lock`  (f=635..875,  Beat 3):  "20,000 LBS = 3 CYBERTRUCKS" / "8.2 PSI  vs  150 LBS PULL"
         `NDC=(0.00, +0.66)`, `plane_dist = max(1.80, focus_dist * 0.58)`
      3. `low_alt_unlock` (f=1215..1280, Beat 5A): "700 FT  \u2022  0.1 PSI" / "AIR LOCK VANISHES"
         `NDC=(0.00, +0.62)`, `plane_dist = max(0.55, focus_dist * 0.56)`
  - 2-Zone Object-Space `|N.z| > 0.85` crisp metallic face (AgX-safe emission 1.62–1.82) vs dark
    obsidian-bronze extrusion, bundled `DejaVuSans-Bold.ttf` glyph audit, dynamic foreground-plane
    scaling, perspective-compensated pointers, hard-cut `CONSTANT` motion-blur protection, and
    full 3D anti-clip + Circle-of-Confusion CLI self-audit.
"""
from __future__ import annotations

import math
import struct
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
EPISODE_DIR = SCRIPT_DIR.parent
REPO_ROOT = EPISODE_DIR.parent.parent
for _p in (str(REPO_ROOT / "src"), str(SCRIPT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import airplane_contract as C  # noqa: E402
from cinema_camera import (  # noqa: E402
    SENSOR_H_EFF_MM,
    SENSOR_W_EFF_MM,
    camera_state_at,
    project_ndc,
)

try:
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]
    from mathutils import Matrix, Vector  # type: ignore[import-not-found]
except ImportError:
    bmesh = None  # type: ignore[assignment]
    bpy = None  # type: ignore[assignment]
    Matrix = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]

EPISODE_FONT_PATH = EPISODE_DIR / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
FALLBACK_FONT_PATH = REPO_ROOT / "episodes" / "painkiller-pain" / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
DEFAULT_FONT_PATH = EPISODE_FONT_PATH if EPISODE_FONT_PATH.is_file() else FALLBACK_FONT_PATH

LABEL_MIN_NDC_Y = -0.45
MAX_PLAQUE_NDC_X = 0.86
MIN_CHAR_H_NDC = 0.032
TEXT_TRACKING = 1.09
CLIMAX_PLAQUE_FREE_START = 1285  # Beat 5B door-pop climax begins immediately after Shot 5A

# Anti-clip geometric clearance & optical sharpness guardrails
MIN_FOREGROUND_SEP_M = 0.35      # Plaque plane strictly >= 0.35m closer to camera than focus_dist
MIN_DOOR_CLEARANCE_M = 0.35      # Minimum 3D distance from plaque center + 4 corners to door plane / door box
MIN_FUSELAGE_CLEARANCE_M = 0.35  # Minimum radial clearance from opaque fuselage shell [r_in, r_out]
MIN_CYBERTRUCK_CLEARANCE_M = 0.60
MAX_COC_CHAR_RATIO = 0.38        # Circle-of-confusion diameter <= 38% of glyph height (razor-sharp @ f/7.5-8.0)

# Solid Type-I door + doorframe bounding volume (for exact 3D anti-clip verification)
_DOOR_AABB_MIN = (-1.80, -0.55, 0.00)
_DOOR_AABB_MAX = (-1.53, +0.55, 2.02)

# Camera hard-cut pre-cut frames (also supplemented dynamically via _detect_internal_pre_cuts)
_CAMERA_PRE_CUTS: frozenset[int] = frozenset({95, 198, 300, 450, 600, 900, 1065, 1200, 1285, 1420, 1530})

_LABEL_SPECS: dict[str, dict[str, Any]] = {
    "plug_door": {
        "sub_text": "OPENS INWARD FIRST",
        "char_h_ndc": 0.037,
        "sub_char_h_ndc": 0.022,
        "theme": "cyan",
        "plaque_ndc": (0.00, 0.66),
        "attach_norm": (0.00, -0.50),
        "plane_dist_mult": 0.52,
        "plane_dist_min_m": 0.55,
    },
    "pressure_lock": {
        "sub_text": "8.2 PSI  vs  150 LBS PULL",
        "char_h_ndc": 0.034,
        "sub_char_h_ndc": 0.021,
        "theme": "amber",
        "plaque_ndc": (0.00, 0.66),
        "attach_norm": (0.00, -0.50),
        "plane_dist_mult": 0.58,
        "plane_dist_min_m": 1.80,
    },
    "low_alt_unlock": {
        "sub_text": "AIR LOCK VANISHES",
        "char_h_ndc": 0.037,
        "sub_char_h_ndc": 0.022,
        "theme": "amber",
        "plaque_ndc": (0.00, 0.62),
        "attach_norm": (0.00, -0.50),
        "plane_dist_mult": 0.56,
        "plane_dist_min_m": 0.55,
    },
}

_THEME_RGB: dict[str, tuple[float, float, float]] = {
    "cyan": (0.16, 0.90, 1.00),
    "amber": (1.00, 0.72, 0.18),
}

_SUB_FACE_RGB: dict[str, tuple[float, float, float]] = {
    "cyan": (0.74, 0.96, 1.00),
    "amber": (1.00, 0.88, 0.60),
}


def _resolve_font_path(font_path: str | Path | None) -> Path:
    if font_path and Path(font_path).is_file():
        return Path(font_path)
    if EPISODE_FONT_PATH.is_file():
        return EPISODE_FONT_PATH
    return FALLBACK_FONT_PATH


def _parse_ttf_codepoints(font_path: Path) -> set[int]:
    data = font_path.read_bytes()
    if len(data) < 12:
        raise ValueError(f"Font truncated: {font_path}")
    num_tables = struct.unpack(">H", data[4:6])[0]
    cmap_off = None
    for i in range(num_tables):
        off = 12 + i * 16
        if data[off : off + 4] == b"cmap":
            cmap_off = struct.unpack(">I", data[off + 8 : off + 12])[0]
            break
    if cmap_off is None:
        raise ValueError(f"No cmap table in {font_path}")
    nsub = struct.unpack(">H", data[cmap_off + 2 : cmap_off + 4])[0]
    cps: set[int] = set()
    for i in range(nsub):
        rec = cmap_off + 4 + i * 8
        _, _, sub_off = struct.unpack(">HHI", data[rec : rec + 8])
        st = cmap_off + sub_off
        fmt = struct.unpack(">H", data[st : st + 2])[0]
        if fmt == 4:
            sc = struct.unpack(">H", data[st + 6 : st + 8])[0] // 2
            ends = struct.unpack(f">{sc}H", data[st + 14 : st + 14 + 2 * sc])
            starts = struct.unpack(f">{sc}H", data[st + 16 + 2 * sc : st + 16 + 4 * sc])
            for s, e in zip(starts, ends):
                if s != 0xFFFF:
                    cps.update(range(s, e + 1))
        elif fmt == 12:
            ng = struct.unpack(">I", data[st + 12 : st + 16])[0]
            for g in range(ng):
                s, e, _ = struct.unpack(">III", data[st + 16 + g * 12 : st + 28 + g * 12])
                cps.update(range(s, e + 1))
    return cps


def verify_font_glyphs(font_path: str | Path = DEFAULT_FONT_PATH, texts: list[str] | None = None) -> set[int]:
    resolved = _resolve_font_path(font_path)
    if not resolved.is_file():
        raise FileNotFoundError(f"Missing font: {resolved}")
    cps = _parse_ttf_codepoints(resolved)
    if texts is None:
        texts = []
        for key, main_text, _ in C.LABELS:
            texts.append(main_text)
            if key in _LABEL_SPECS and _LABEL_SPECS[key].get("sub_text"):
                texts.append(str(_LABEL_SPECS[key]["sub_text"]))
    missing = sorted({ch for s in texts for ch in s if ch not in ("\n", "\r") and ord(ch) not in cps})
    if missing:
        raise ValueError(f"Font {resolved.name} missing glyphs: {missing}")
    return cps


def _target_world_pos(key: str, f: float) -> tuple[float, float, float]:
    """Return 3D world-space anchor point for each engineering callout's pointer reticle."""
    if key == "plug_door":
        # Upper wedge bevel & top titanium stop zone — cleanly below plaque and above door center
        return (C.DOOR_X_CLOSED, C.DOOR_Y_CENTER, 1.38)
    if key == "pressure_lock":
        # Tracks smoothly from door-face pressure zone to upper crown of the 3-Cybertruck stack
        u = C.smootherstep(635.0, 744.0, f)
        return (C.lerp(-2.85, -4.05, u), C.lerp(0.00, 0.25, u), C.lerp(1.62, 2.85, u))
    if key == "low_alt_unlock":
        # Tracks the crimson handle grip bar live as it snaps upward at 700 ft!
        gx, gy, gz = C.handle_grip_world_at(f)
        return (gx, gy, gz + 0.04)
    raise KeyError(f"Unknown label key: {key!r}")


def _cam_basis(
    cam_pos: tuple[float, float, float],
    tgt_pos: tuple[float, float, float],
) -> tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]:
    dx, dy, dz = tgt_pos[0] - cam_pos[0], tgt_pos[1] - cam_pos[1], tgt_pos[2] - cam_pos[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz) or 1e-9
    fwd = (dx / L, dy / L, dz / L)
    rx, ry = fwd[1], -fwd[0]
    rL = math.sqrt(rx * rx + ry * ry) or 1e-9
    right = (rx / rL, ry / rL, 0.0)
    up = (
        right[1] * fwd[2] - right[2] * fwd[1],
        right[2] * fwd[0] - right[0] * fwd[2],
        right[0] * fwd[1] - right[1] * fwd[0],
    )
    return right, up, fwd


def _plaque_plane_depth(spec: dict[str, Any], st: dict[str, Any]) -> float:
    """Place every plaque strictly IN FRONT of all door/fuselage geometry along the view ray."""
    fd = float(st["focus_dist"])
    mult = float(spec["plane_dist_mult"])
    min_d = float(spec["plane_dist_min_m"])
    return max(min_d, fd * mult)


def _half_extents_on_plane(spec: dict[str, Any], st: dict[str, Any]) -> tuple[float, float, float]:
    depth = _plaque_plane_depth(spec, st)
    half_w = depth * (0.5 * SENSOR_W_EFF_MM / float(st["lens_mm"]))
    half_h = depth * (0.5 * SENSOR_H_EFF_MM / float(st["lens_mm"]))
    return depth, half_w, half_h


def _ndc_to_world_on_plane(
    ndc_x: float,
    ndc_y: float,
    spec: dict[str, Any],
    st: dict[str, Any],
) -> tuple[float, float, float]:
    cp = st["cam_pos"]
    right, up, fwd = _cam_basis(cp, st["tgt_pos"])
    depth, half_w, half_h = _half_extents_on_plane(spec, st)
    return (
        cp[0] + fwd[0] * depth + right[0] * (ndc_x * half_w) + up[0] * (ndc_y * half_h),
        cp[1] + fwd[1] * depth + right[1] * (ndc_x * half_w) + up[1] * (ndc_y * half_h),
        cp[2] + fwd[2] * depth + right[2] * (ndc_x * half_w) + up[2] * (ndc_y * half_h),
    )


def _estimate_text_units(text: str) -> float:
    """Calibrated width of `DejaVuSans-Bold` string in `char_h_w` units with `TEXT_TRACKING`."""
    units = 0.0
    for ch in text:
        if ch in (" ", ",", ".", "\u2022", "I", "1"):
            units += 0.39
        elif ch in ("W", "M"):
            units += 0.96
        elif ch in ("s", "v", "=", "L", "T", "F", "P"):
            units += 0.67
        elif ch.isdigit():
            units += 0.70
        else:
            units += 0.78
    return units * TEXT_TRACKING


def _plaque_dims_world(
    main_text: str,
    sub_text: str,
    spec: dict[str, Any],
    st: dict[str, Any],
) -> tuple[float, float, float, float]:
    """Return `(char_h_w, sub_char_h_w, plaque_w, plaque_h)` in meters on the foreground safe plane."""
    _, _, half_h = _half_extents_on_plane(spec, st)
    char_h_w = float(spec["char_h_ndc"]) * half_h
    sub_char_h_w = float(spec["sub_char_h_ndc"]) * half_h
    main_w = char_h_w * _estimate_text_units(main_text)
    sub_w = sub_char_h_w * _estimate_text_units(sub_text) if sub_text else 0.0
    content_w = max(main_w, sub_w)
    plaque_w = content_w + char_h_w * 2.25
    plaque_h = char_h_w * 3.10 if sub_text else char_h_w * 2.10
    return char_h_w, sub_char_h_w, plaque_w, plaque_h


def _plaque_world_sample_pts(
    center: tuple[float, float, float],
    right: tuple[float, float, float],
    up: tuple[float, float, float],
    plaque_w: float,
    plaque_h: float,
) -> list[tuple[float, float, float]]:
    """Return the plaque's 3D world center plus all 4 outer corner points."""
    pts = [center]
    for sx in (-0.5, 0.5):
        for sy in (-0.5, 0.5):
            pts.append(
                (
                    center[0] + right[0] * (sx * plaque_w) + up[0] * (sy * plaque_h),
                    center[1] + right[1] * (sx * plaque_w) + up[1] * (sy * plaque_h),
                    center[2] + right[2] * (sx * plaque_w) + up[2] * (sy * plaque_h),
                )
            )
    return pts


def _dist_point_to_aabb(
    pt: tuple[float, float, float],
    bmin: tuple[float, float, float],
    bmax: tuple[float, float, float],
) -> float:
    dx = max(bmin[0] - pt[0], 0.0, pt[0] - bmax[0])
    dy = max(bmin[1] - pt[1], 0.0, pt[1] - bmax[1])
    dz = max(bmin[2] - pt[2], 0.0, pt[2] - bmax[2])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _dist_point_to_fuselage_shell(pt: tuple[float, float, float]) -> float:
    """Radial distance from `pt` to the fuselage wall cylinder `[r_in=1.84m, r_out=1.98m]`."""
    r_fus = math.hypot(pt[0] - C.FUSELAGE_CENTER_X, pt[2] - C.FUSELAGE_CENTER_Z)
    return max(C.FUSELAGE_RADIUS_IN - r_fus, 0.0, r_fus - C.FUSELAGE_RADIUS_OUT)


def _coc_diameter_px_1080p(lens_mm: float, fstop: float, focus_dist_m: float, plane_dist_m: float) -> float:
    """Thin-lens Circle-of-Confusion diameter in 1080x1920 pixels at `plane_dist_m`."""
    fl = lens_mm / 1000.0
    coc_m = abs(plane_dist_m - focus_dist_m) / max(1e-4, plane_dist_m) * (
        (fl * fl) / max(1e-6, fstop * max(1e-4, focus_dist_m - fl))
    )
    return (coc_m * 1000.0) / SENSOR_H_EFF_MM * 1920.0


def _detect_internal_pre_cuts(w0: int, w1: int) -> set[int]:
    """Detect any camera hard cuts inside `[w0, w1)` so motion blur never smears plaques across cuts."""
    cuts = {fc for fc in _CAMERA_PRE_CUTS if w0 <= fc < w1}
    prev = camera_state_at(float(w0), include_motion_fx=False)
    for f in range(w0 + 1, w1 + 1):
        cur = camera_state_at(float(f), include_motion_fx=False)
        dp = math.sqrt(sum((cur["cam_pos"][i] - prev["cam_pos"][i]) ** 2 for i in range(3)))
        dt = math.sqrt(sum((cur["tgt_pos"][i] - prev["tgt_pos"][i]) ** 2 for i in range(3)))
        if dp > 0.35 or dt > 0.35:
            cuts.add(f - 1)
        prev = cur
    return cuts


def _hide_non_camera_rays(obj: Any) -> None:
    obj.visible_shadow = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    obj.visible_transmission = False
    if hasattr(obj, "visible_volume_scatter"):
        obj.visible_volume_scatter = False


def _make_obsidian_mat(name: str) -> Any:
    """V14 chamfered dark obsidian plaque shader (>15:1 contrast, zero specular washout)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.008, 0.012, 0.020, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.06
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.10
    return mat


def _make_accent_mat(name: str, rgb: tuple[float, float, float], emission_strength: float = 1.72) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def _make_2zone_text_mat(
    name: str,
    face_rgb: tuple[float, float, float] = (0.98, 0.99, 1.00),
    emission_strength: float = 1.82,
) -> Any:
    """V14 2-Zone Object-Space `|N.z| > 0.85` crisp bright face vs dark obsidian-bronze extrusion."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    vxf = nt.nodes.new("ShaderNodeVectorTransform")
    vxf.vector_type = "NORMAL"
    vxf.convert_from = "WORLD"
    vxf.convert_to = "OBJECT"
    nt.links.new(geom.outputs["Normal"], vxf.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vxf.outputs["Vector"], sep.inputs["Vector"])

    abz = nt.nodes.new("ShaderNodeMath")
    abz.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["Z"], abz.inputs[0])

    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.85
    nt.links.new(abz.outputs["Value"], gt.inputs[0])

    face = nt.nodes.new("ShaderNodeBsdfPrincipled")
    face.inputs["Base Color"].default_value = (*face_rgb, 1.0)
    face.inputs["Roughness"].default_value = 0.22
    face.inputs["Emission Color"].default_value = (*face_rgb, 1.0)
    face.inputs["Emission Strength"].default_value = emission_strength

    # Dark obsidian-bronze metallic extrusion sides for razor-sharp 3D glyph readability
    side = nt.nodes.new("ShaderNodeBsdfPrincipled")
    side.inputs["Base Color"].default_value = (0.055, 0.048, 0.042, 1.0)
    side.inputs["Metallic"].default_value = 0.88
    side.inputs["Roughness"].default_value = 0.34

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(gt.outputs["Value"], mix_s.inputs["Fac"])
    nt.links.new(side.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(face.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _key_visibility(objs: list[Any], w0: int, w1: int, total_frames: int) -> None:
    frames = sorted({f for f in (1, w0 - 1, w0, w1, w1 + 1, total_frames) if 1 <= f <= total_frames})
    for obj in objs:
        for f in frames:
            hidden = not (w0 <= f <= w1)
            obj.hide_render = hidden
            obj.hide_viewport = hidden
            obj.keyframe_insert("hide_render", frame=f)
            obj.keyframe_insert("hide_viewport", frame=f)
        ad = obj.animation_data
        if ad and ad.action:
            for fc in C.iter_action_fcurves(ad.action):
                if fc.data_path.startswith("hide_"):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


def _set_cut_constant_interp(objs: list[Any], cut_frames: set[int]) -> None:
    if not cut_frames:
        return
    for obj in objs:
        ad = obj.animation_data
        if ad and ad.action:
            for fc in C.iter_action_fcurves(ad.action):
                if not fc.data_path.startswith("hide_"):
                    for kp in fc.keyframe_points:
                        if int(round(kp.co.x)) in cut_frames:
                            kp.interpolation = "CONSTANT"


def build_labels(
    col: Any,
    total_frames: int = C.TOTAL_FRAMES,
    font_path: str | Path = DEFAULT_FONT_PATH,
) -> dict[str, Any]:
    """Build all 3 V14 dark-obsidian 3D engineering plaques with perpendicular pointer reticles."""
    if bpy is None:
        raise RuntimeError("build_labels() requires Blender bpy.")
    resolved_font = _resolve_font_path(font_path)
    verify_font_glyphs(resolved_font)
    bfont = bpy.data.fonts.load(str(resolved_font), check_existing=True)

    mat_obs = _make_obsidian_mat("Mat_Label_Obsidian")
    mat_slv = _make_obsidian_mat("Mat_Label_PointerSleeve")
    mat_txt_main = _make_2zone_text_mat("Mat_Label_FaceWhite", (0.98, 0.99, 1.00), emission_strength=1.82)

    built: dict[str, Any] = {}
    for key, main_text, (w0, w1) in C.LABELS:
        spec = _LABEL_SPECS[key]
        sub_text = str(spec["sub_text"])
        theme = str(spec["theme"])
        mat_acc = _make_accent_mat(f"Mat_Label_Acc_{key}", _THEME_RGB[theme], emission_strength=1.74)
        mat_txt_sub = _make_2zone_text_mat(
            f"Mat_Label_Sub_{key}",
            _SUB_FACE_RGB[theme],
            emission_strength=1.62,
        )

        st_ref = camera_state_at(0.5 * (w0 + w1), include_motion_fx=False)
        _, _, half_h_ref = _half_extents_on_plane(spec, st_ref)
        char_h_w, sub_char_h_w, plaque_w, plaque_h = _plaque_dims_world(
            main_text,
            sub_text,
            spec,
            st_ref,
        )

        root = bpy.data.objects.new(f"Label_{key}_Root", None)
        col.objects.link(root)

        # ── Chamfered Dark-Obsidian Plaque Backing + Glowing Cyan/Amber Rim Trim ──
        plaque_depth = min(0.0045, max(0.0018, char_h_w * 0.045))
        bm_p = bmesh.new()
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=Vector((plaque_w, plaque_h, plaque_depth)), verts=tmp.verts)
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=min(0.0045, plaque_h * 0.12),
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
        bmesh.ops.transform(tmp, matrix=Matrix.Translation((0.0, 0.0, -0.55 * plaque_depth)), verts=tmp.verts)
        vm = {v: bm_p.verts.new(v.co) for v in tmp.verts}
        for face in tmp.faces:
            bm_p.faces.new([vm[v] for v in face.verts]).material_index = 0
        tmp.free()

        # Left glowing pillar + crisp top & bottom glowing rim trim bars
        rim_z = -0.45 * plaque_depth
        rim_t = plaque_depth * 0.92
        for pos_b, sz_b in (
            ((-0.5 * plaque_w + char_h_w * 0.16, 0.0, rim_z), (char_h_w * 0.13, plaque_h * 0.78, rim_t)),
            ((0.0, +0.5 * plaque_h - char_h_w * 0.055, rim_z), (plaque_w * 0.96, char_h_w * 0.065, rim_t)),
            ((0.0, -0.5 * plaque_h + char_h_w * 0.055, rim_z), (plaque_w * 0.96, char_h_w * 0.065, rim_t)),
        ):
            tb = bmesh.new()
            bmesh.ops.create_cube(tb, size=1.0)
            bmesh.ops.scale(tb, vec=Vector(sz_b), verts=tb.verts)
            bmesh.ops.transform(tb, matrix=Matrix.Translation(pos_b), verts=tb.verts)
            vm2 = {v: bm_p.verts.new(v.co) for v in tb.verts}
            for face in tb.faces:
                bm_p.faces.new([vm2[v] for v in face.verts]).material_index = 1
            tb.free()

        # Append materials BEFORE bm.to_mesh(mesh) (Blender 5.3 rule!)
        mesh_p = bpy.data.meshes.new(f"Label_{key}_Plaque_Mesh")
        mesh_p.materials.append(mat_obs)
        mesh_p.materials.append(mat_acc)
        bm_p.to_mesh(mesh_p)
        bm_p.free()
        plaque_obj = bpy.data.objects.new(f"Label_{key}_Plaque", mesh_p)
        plaque_obj.parent = root
        _hide_non_camera_rays(plaque_obj)
        col.objects.link(plaque_obj)

        # ── Main Headline 3D Text Curve ──
        extrude_main = min(0.0022, char_h_w * 0.024)
        curve_main = bpy.data.curves.new(f"Label_{key}_Text_Curve", type="FONT")
        curve_main.body = main_text
        curve_main.font = bfont
        curve_main.size = char_h_w
        curve_main.align_x = "CENTER"
        curve_main.align_y = "CENTER"
        curve_main.space_character = TEXT_TRACKING
        curve_main.extrude = extrude_main
        curve_main.bevel_depth = min(0.00022, char_h_w * 0.0022)
        curve_main.bevel_resolution = 1
        curve_main.materials.append(mat_txt_main)
        txt_obj = bpy.data.objects.new(f"Label_{key}_Text", curve_main)
        txt_obj.parent = root
        txt_obj.location = Vector((char_h_w * 0.08, char_h_w * 0.42, extrude_main * 0.65))
        _hide_non_camera_rays(txt_obj)
        col.objects.link(txt_obj)

        # ── Secondary Telemetry Sub-Line 3D Text Curve ──
        extrude_sub = min(0.0018, sub_char_h_w * 0.022)
        curve_sub = bpy.data.curves.new(f"Label_{key}_SubText_Curve", type="FONT")
        curve_sub.body = sub_text
        curve_sub.font = bfont
        curve_sub.size = sub_char_h_w
        curve_sub.align_x = "CENTER"
        curve_sub.align_y = "CENTER"
        curve_sub.space_character = TEXT_TRACKING
        curve_sub.extrude = extrude_sub
        curve_sub.bevel_depth = min(0.00018, sub_char_h_w * 0.0020)
        curve_sub.bevel_resolution = 1
        curve_sub.materials.append(mat_txt_sub)
        sub_obj = bpy.data.objects.new(f"Label_{key}_SubText", curve_sub)
        sub_obj.parent = root
        sub_obj.location = Vector((char_h_w * 0.08, -char_h_w * 0.62, extrude_sub * 0.65))
        _hide_non_camera_rays(sub_obj)
        col.objects.link(sub_obj)

        # ── Perspective-Compensated Glowing Pointer Shaft + Dark Obsidian Sleeve + Reticle Dot ──
        # Slight widening from foreground plane (radius1) to target depth (radius2) keeps screen stroke uniform.
        bm_ptr = bmesh.new()
        bmesh.ops.create_cone(
            bm_ptr,
            cap_ends=True,
            segments=8,
            radius1=char_h_w * 0.048,
            radius2=char_h_w * 0.082,
            depth=1.0,
            matrix=Matrix.Translation((0.0, 0.0, 0.5)),
        )
        mesh_ptr = bpy.data.meshes.new(f"Label_{key}_Pointer_Mesh")
        mesh_ptr.materials.append(mat_acc)
        bm_ptr.to_mesh(mesh_ptr)
        bm_ptr.free()
        ptr_obj = bpy.data.objects.new(f"Label_{key}_Pointer", mesh_ptr)
        _hide_non_camera_rays(ptr_obj)
        col.objects.link(ptr_obj)

        bm_sl = bmesh.new()
        bmesh.ops.create_cone(
            bm_sl,
            cap_ends=True,
            segments=8,
            radius1=char_h_w * 0.098,
            radius2=char_h_w * 0.155,
            depth=1.0,
            matrix=Matrix.Translation((0.0, 0.0, 0.5)),
        )
        mesh_sl = bpy.data.meshes.new(f"Label_{key}_PointerSleeve_Mesh")
        mesh_sl.materials.append(mat_slv)
        bm_sl.to_mesh(mesh_sl)
        bm_sl.free()
        sl_obj = bpy.data.objects.new(f"Label_{key}_PointerSleeve", mesh_sl)
        _hide_non_camera_rays(sl_obj)
        col.objects.link(sl_obj)

        bm_dot = bmesh.new()
        bmesh.ops.create_icosphere(bm_dot, subdivisions=2, radius=char_h_w * 0.20)
        mesh_dot = bpy.data.meshes.new(f"Label_{key}_Reticle_Mesh")
        mesh_dot.materials.append(mat_acc)
        bm_dot.to_mesh(mesh_dot)
        bm_dot.free()
        dot_obj = bpy.data.objects.new(f"Label_{key}_Reticle", mesh_dot)
        _hide_non_camera_rays(dot_obj)
        col.objects.link(dot_obj)

        # ── Build Keyframe Schedule (Including Dynamic Hard-Cut Boundaries & Impulse Windows) ──
        internal_pre_cuts = _detect_internal_pre_cuts(w0, w1)
        kfs = set(range(w0, w1 + 1, 4)) | {w0, w1}
        for fc in internal_pre_cuts:
            kfs.add(fc)
            kfs.add(fc + 1)
        if key == "pressure_lock":
            for ev_name in ("truck_lock_1", "truck_lock_2", "truck_lock_3"):
                if ev_name in C.EV:
                    ev_f = C.EV[ev_name]
                    kfs.update(f for f in range(ev_f - 1, ev_f + 24, 2) if w0 <= f <= w1)
            kfs.update({730, 731})
        elif key == "low_alt_unlock":
            # Dense 2-frame sampling across brief 65-frame Beat 5A unlock window
            kfs.update(range(w0, w1 + 1, 2))

        nx_p, ny_p = spec["plaque_ndc"]
        ax_n, ay_n = spec["attach_norm"]
        prev_q_root = None
        prev_q_seg = None

        for f in sorted(kfs):
            if (f - 1) in internal_pre_cuts:
                prev_q_root = None
                prev_q_seg = None

            ff = float(f)
            st = camera_state_at(ff, include_motion_fx=True)
            right, up, fwd = _cam_basis(st["cam_pos"], st["tgt_pos"])
            depth_f, _, half_h_f = _half_extents_on_plane(spec, st)
            dyn_scale = half_h_f / max(1e-5, half_h_ref)

            p_pos = Vector(_ndc_to_world_on_plane(nx_p, ny_p, spec, st))
            rot_m = Matrix(
                (
                    (right[0], up[0], -fwd[0]),
                    (right[1], up[1], -fwd[1]),
                    (right[2], up[2], -fwd[2]),
                )
            ).to_4x4()
            q_root = rot_m.to_quaternion()
            if prev_q_root is not None and prev_q_root.dot(q_root) < 0.0:
                q_root = -q_root
            prev_q_root = q_root

            fade_in = C.smootherstep(float(w0), float(w0 + 8), ff)
            fade_out = 1.0 - C.smoothstep(float(w1 - 6), float(w1), ff)
            pop = fade_in * fade_out
            sc = max(0.001, dyn_scale * (0.88 + 0.12 * pop))

            root.location = p_pos
            root.rotation_mode = "QUATERNION"
            root.rotation_quaternion = q_root
            root.scale = Vector((sc, sc, sc))
            root.keyframe_insert("location", frame=f)
            root.keyframe_insert("rotation_quaternion", frame=f)
            root.keyframe_insert("scale", frame=f)

            attach_w = p_pos + Vector(right) * (ax_n * plaque_w * sc) + Vector(up) * (ay_n * plaque_h * sc)
            tgt_w = Vector(_target_world_pos(key, ff))
            seg = tgt_w - attach_w
            seg_len = max(0.01, seg.length)
            seg_dir = seg.normalized()

            # Perpendicular dark contrast sleeve offset (AGENTS.md V14 Section 3)
            v_fwd = Vector(fwd)
            perp = v_fwd - seg_dir * v_fwd.dot(seg_dir)
            perp = perp.normalized() if perp.length >= 1e-4 else v_fwd

            q_seg = seg_dir.to_track_quat("Z", "Y")
            if prev_q_seg is not None and prev_q_seg.dot(q_seg) < 0.0:
                q_seg = -q_seg
            prev_q_seg = q_seg

            rad_sc = max(0.001, dyn_scale)
            for pobj, off_v in (
                (ptr_obj, Vector((0.0, 0.0, 0.0))),
                (sl_obj, perp * (char_h_w * dyn_scale * 0.14)),
            ):
                pobj.location = attach_w + off_v
                pobj.rotation_mode = "QUATERNION"
                pobj.rotation_quaternion = q_seg
                pobj.scale = Vector((rad_sc, rad_sc, max(0.001, seg_len * pop)))
                pobj.keyframe_insert("location", frame=f)
                pobj.keyframe_insert("rotation_quaternion", frame=f)
                pobj.keyframe_insert("scale", frame=f)

            tgt_depth = max(0.15, (tgt_w - Vector(st["cam_pos"])).dot(v_fwd))
            dot_sc = max(0.001, dyn_scale * (tgt_depth / max(0.15, depth_f)) * pop)
            dot_obj.location = tgt_w
            dot_obj.scale = Vector((dot_sc, dot_sc, dot_sc))
            dot_obj.keyframe_insert("location", frame=f)
            dot_obj.keyframe_insert("scale", frame=f)

        _set_cut_constant_interp([root, ptr_obj, sl_obj, dot_obj], internal_pre_cuts)
        all_objs = [plaque_obj, txt_obj, sub_obj, ptr_obj, sl_obj, dot_obj]
        _key_visibility(all_objs, w0, w1, total_frames)
        built[key] = {"root": root, "objs": all_objs}

    return built


def _windows_overlap(a0: int, a1: int, b0: int, b1: int) -> bool:
    return not (a1 < b0 or a0 > b1)


def _self_audit() -> int:
    errors: list[str] = []
    print("=== Episode #17 Airplane Exit Door — 3D Labels V14 Anti-Clip Audit ===")

    if len(C.LABELS) != 3:
        errors.append(f"Expected exactly 3 plaques in C.LABELS, found {len(C.LABELS)}")

    resolved_font = _resolve_font_path(DEFAULT_FONT_PATH)
    verify_font_glyphs(resolved_font)
    print(f"  [PASS] Font verified: {resolved_font.name} supports all 3 plaques + sub-lines (incl. U+2022 bullet)")

    plaque_free_ranges = (
        ("Beat 1 (Hook)", C.BEATS["beat1"][0], C.BEATS["beat1"][1]),
        ("Beat 4 (2023 Twist)", C.BEATS["beat4"][0], C.BEATS["beat4"][1]),
        ("Beat 5B/5C/5D (Climax Door Pop & Panic)", CLIMAX_PLAQUE_FREE_START, C.BEATS["beat5"][1]),
        ("Beat 6 (Finale)", C.BEATS["beat6"][0], C.BEATS["beat6"][1]),
    )

    for key, main_text, (w0, w1) in C.LABELS:
        if key not in _LABEL_SPECS:
            errors.append(f"{key}: missing spec in _LABEL_SPECS")
            continue
        spec = _LABEL_SPECS[key]
        sub_text = str(spec["sub_text"])
        char_h_ndc = float(spec["char_h_ndc"])
        nx_p, ny_p = spec["plaque_ndc"]

        if char_h_ndc < MIN_CHAR_H_NDC:
            errors.append(f"{key}: char_h_ndc={char_h_ndc:.3f} < {MIN_CHAR_H_NDC:.3f}")

        for beat_name, b0, b1 in plaque_free_ranges:
            if _windows_overlap(w0, w1, b0, b1):
                errors.append(f"{key} ({w0}..{w1}): overlaps plaque-free {beat_name} ({b0}..{b1})!")

        if key == "low_alt_unlock" and w1 >= CLIMAX_PLAQUE_FREE_START:
            errors.append(f"{key}: w1={w1} must hide strictly before f={CLIMAX_PLAQUE_FREE_START}!")

        internal_cuts = _detect_internal_pre_cuts(w0, w1)
        sample_frames = sorted(
            set(range(w0, w1 + 1, 2))
            | {w0, (w0 + w1) // 2, w1}
            | ({420} if w0 <= 420 <= w1 else set())
            | internal_cuts
            | {fc + 1 for fc in internal_cuts if w0 <= fc + 1 <= w1}
        )

        min_fg_sep = 999.0
        min_door_clr = 999.0
        min_fus_clr = 999.0
        max_coc_px = 0.0
        max_half_pw_ndc = 0.0
        min_depth_m = 999.0
        max_depth_m = 0.0

        for f in sample_frames:
            ff = float(f)
            st = camera_state_at(ff, include_motion_fx=True)
            if st["fstop"] < 7.1:
                errors.append(f"{key} f={f}: fstop={st['fstop']:.1f} < 7.1")

            depth, half_w, half_h = _half_extents_on_plane(spec, st)
            min_depth_m = min(min_depth_m, depth)
            max_depth_m = max(max_depth_m, depth)
            fg_sep = float(st["focus_dist"]) - depth
            min_fg_sep = min(min_fg_sep, fg_sep)
            if fg_sep < MIN_FOREGROUND_SEP_M:
                errors.append(
                    f"{key} f={f}: foreground separation focus_dist({st['focus_dist']:.2f}) - "
                    f"plane_dist({depth:.2f}) = {fg_sep:.3f}m < {MIN_FOREGROUND_SEP_M:.2f}m"
                )

            # Circle-of-Confusion optical sharpness check
            coc_px = _coc_diameter_px_1080p(float(st["lens_mm"]), float(st["fstop"]), float(st["focus_dist"]), depth)
            max_coc_px = max(max_coc_px, coc_px)
            char_h_px = char_h_ndc * 960.0
            if (coc_px / max(1.0, char_h_px)) > MAX_COC_CHAR_RATIO:
                errors.append(
                    f"{key} f={f}: CoC={coc_px:.1f}px ({coc_px / char_h_px:.2f}x char_h) exceeds "
                    f"{MAX_COC_CHAR_RATIO:.2f}x razor-sharp budget at f/{st['fstop']:.1f}"
                )

            _, _, plaque_w, plaque_h = _plaque_dims_world(main_text, sub_text, spec, st)
            half_pw_ndc = (0.5 * plaque_w) / half_w
            half_ph_ndc = (0.5 * plaque_h) / half_h
            max_half_pw_ndc = max(max_half_pw_ndc, half_pw_ndc)

            if (ny_p - half_ph_ndc) < LABEL_MIN_NDC_Y or (ny_p + half_ph_ndc) > 0.88:
                errors.append(
                    f"{key} f={f}: plaque Y span [{ny_p - half_ph_ndc:+.2f}, {ny_p + half_ph_ndc:+.2f}] out of safe bounds"
                )
            if abs(nx_p) + half_pw_ndc > MAX_PLAQUE_NDC_X:
                errors.append(
                    f"{key} f={f}: plaque X span [{nx_p - half_pw_ndc:+.2f}, {nx_p + half_pw_ndc:+.2f}] "
                    f"exceeds safe margin ±{MAX_PLAQUE_NDC_X:.2f}"
                )

            # 3D Anti-Clip Verification on plaque center + ALL 4 corners!
            right, up, _ = _cam_basis(st["cam_pos"], st["tgt_pos"])
            center_w = _ndc_to_world_on_plane(nx_p, ny_p, spec, st)
            corners = _plaque_world_sample_pts(center_w, right, up, plaque_w, plaque_h)
            xray = C.fuselage_xray_at(ff)

            for pt in corners:
                door_box_d = _dist_point_to_aabb(pt, _DOOR_AABB_MIN, _DOOR_AABB_MAX)
                door_plane_d = abs(pt[0] - C.DOOR_X_CLOSED)
                fus_d = _dist_point_to_fuselage_shell(pt)

                if key == "low_alt_unlock":
                    # Inside cabin vestibule: strictly >= 0.35m from door plane X=-1.68 AND fuselage inner shell!
                    min_door_clr = min(min_door_clr, door_plane_d)
                    min_fus_clr = min(min_fus_clr, fus_d)
                    if door_plane_d < MIN_DOOR_CLEARANCE_M:
                        errors.append(
                            f"{key} f={f}: corner X={pt[0]:+.3f} within {door_plane_d:.3f}m < {MIN_DOOR_CLEARANCE_M:.2f}m "
                            f"of door plane X={C.DOOR_X_CLOSED:+.2f}"
                        )
                    if pt[0] <= (-1.53 + 0.18):
                        errors.append(
                            f"{key} f={f}: corner X={pt[0]:+.3f} encroaches on interior handle/door trim (X=-1.53)"
                        )
                elif key == "plug_door":
                    # Solid door + doorframe 3D box must stay >= 0.35m clear on EVERY frame (zero Screenshot 1 clipping!)
                    min_door_clr = min(min_door_clr, door_box_d)
                    if door_box_d < MIN_DOOR_CLEARANCE_M:
                        errors.append(
                            f"{key} f={f}: corner {tuple(round(v, 3) for v in pt)} within {door_box_d:.3f}m < "
                            f"{MIN_DOOR_CLEARANCE_M:.2f}m of solid door/doorframe volume!"
                        )
                    # On settled exterior door-facing frames (incl. Screenshot 1 f=420 and all Shot 2B) or door-span Y,
                    # enforce >= 0.35m from the infinite door plane X=-1.68 as well.
                    if (abs(pt[1]) <= 0.65 or f >= 410) and door_plane_d < MIN_DOOR_CLEARANCE_M:
                        errors.append(
                            f"{key} f={f}: corner X={pt[0]:+.3f} within {door_plane_d:.3f}m < {MIN_DOOR_CLEARANCE_M:.2f}m "
                            f"of door plane X={C.DOOR_X_CLOSED:+.2f}"
                        )
                else:  # pressure_lock
                    min_door_clr = min(min_door_clr, min(door_box_d, door_plane_d))
                    min_fus_clr = min(min_fus_clr, fus_d)
                    if door_box_d < MIN_DOOR_CLEARANCE_M or door_plane_d < MIN_DOOR_CLEARANCE_M:
                        errors.append(
                            f"{key} f={f}: corner within {min(door_box_d, door_plane_d):.3f}m of door!"
                        )
                    if fus_d < MIN_FUSELAGE_CLEARANCE_M:
                        errors.append(
                            f"{key} f={f}: corner within {fus_d:.3f}m < {MIN_FUSELAGE_CLEARANCE_M:.2f}m of fuselage shell!"
                        )
                    for idx, (cx, cy, cz, _lf) in enumerate(C.CYBERTRUCK_FORMATIONS):
                        if C.truck_visibility_at(ff, idx) > 0.01:
                            ct_d = _dist_point_to_aabb(
                                pt,
                                (cx - 1.50, cy - 0.85, cz - 0.65),
                                (cx + 1.50, cy + 0.85, cz + 0.65),
                            )
                            if ct_d < MIN_CYBERTRUCK_CLEARANCE_M:
                                errors.append(
                                    f"{key} f={f}: corner within {ct_d:.3f}m < {MIN_CYBERTRUCK_CLEARANCE_M:.2f}m "
                                    f"of Cybertruck #{idx + 1}!"
                                )

                # Whenever fuselage is opaque (not in X-ray mode), all 5 points must stay >= 0.35m clear of shell
                if xray < 0.5:
                    min_fus_clr = min(min_fus_clr, fus_d)
                    if fus_d < MIN_FUSELAGE_CLEARANCE_M:
                        errors.append(
                            f"{key} f={f}: corner within {fus_d:.3f}m < {MIN_FUSELAGE_CLEARANCE_M:.2f}m "
                            f"of opaque fuselage shell!"
                        )

            tnx, tny, tz = project_ndc(_target_world_pos(key, ff), st["cam_pos"], st["tgt_pos"], st["lens_mm"])
            if not (tz > 0.15 and abs(tnx) <= 0.88 and LABEL_MIN_NDC_Y <= tny <= 0.85):
                errors.append(f"{key} f={f}: anchor NDC=({tnx:+.2f},{tny:+.2f}) z={tz:.2f}m out of safe bounds")
            if tny >= (ny_p - half_ph_ndc - 0.04):
                errors.append(
                    f"{key} f={f}: anchor Y={tny:+.2f} encroaches on plaque bottom Y={ny_p - half_ph_ndc:+.2f}"
                )

        st_mid = camera_state_at(0.5 * (w0 + w1), include_motion_fx=False)
        fus_str = f"{min_fus_clr:.2f}m" if min_fus_clr < 100.0 else "X-Ray"
        print(
            f"  [PASS] {key:15s} '{main_text:26s}' | f={w0:4d}..{w1:4d} | f/{st_mid['fstop']:.1f} | "
            f"d={min_depth_m:.2f}..{max_depth_m:.2f}m (fg>={min_fg_sep:.2f}m) | "
            f"door>={min_door_clr:.2f}m fus={fus_str:>5s} | CoC<={max_coc_px:.1f}px | "
            f"NDC=({nx_p:+.2f},{ny_p:+.2f}) ±X={max_half_pw_ndc:.2f}"
        )

    if errors:
        print("ERRORS:")
        for e in errors[:25]:
            print("  -", e)
        if len(errors) > 25:
            print(f"  ... ({len(errors) - 25} more errors)")
        return 1
    print("RESULT: 0 errors — All 3 V14 Callouts PASSED Anti-Clip, Door/Fuselage Clearance, CoC, Glyph & Safe-Zone Audit!")
    return 0


if __name__ == "__main__":
    raise SystemExit(_self_audit())
