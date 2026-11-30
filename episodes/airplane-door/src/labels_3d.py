"""
labels_3d.py — V14 Action-First 3D Engineering Callouts & Perpendicular Pointer Reticles
for Episode #17: "What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps, 1800 frames).

Strictly enforces AGENTS.md V14 Section 3:
  - Action-First Plaque Discipline: Beats 1 (Hook), 4 (2023 Twist), 5B/5C (Climax Door Pop &
    170-mph Hurricane), and 6 (Finale Showcase) are 100% PLAQUE-FREE!
  - Exactly 3 chamfered dark-obsidian plaques strictly on f/7.5+ explanatory windows (`C.LABELS`):
      1. `plug_door`      (f=340..565,  Beat 2,  f/7.5): "WEDGE PLUG DOOR" / "OPENS INWARD FIRST"
      2. `pressure_lock`  (f=635..875,  Beat 3,  f/7.6): "20,000 LBS  =  5 SUVs" / "8.2 PSI  vs  150 LBS PULL"
      3. `low_alt_unlock` (f=1215..1280, Beat 5A, f/7.5): "700 FT  \u2022  0.1 PSI" / "AIR LOCK VANISHES"
  - 2-Zone Object-Space `|N.z| > 0.85` crisp metallic face (AgX-safe emission 1.60–1.80) vs dark
    obsidian-bronze extrusion, bundled `DejaVuSans-Bold.ttf` glyph audit, dynamic focus-plane scaling
    (`focus_dist ± 0.10m`), hard-cut `CONSTANT` motion-blur protection, and pure-Python CLI self-test.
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
MIN_CHAR_H_NDC = 0.032
FOCUS_PLANE_OFFSET_M = -0.02  # Strictly inside focus_dist ± 0.10m
MAX_FOCUS_DELTA_M = 0.10
TEXT_TRACKING = 1.09
CLIMAX_PLAQUE_FREE_START = 1285  # Beat 5B door-pop climax begins immediately after Shot 5A

# Camera hard-cut pre-cut frames (must match cinema_camera.py to prevent motion-blur smear)
_CAMERA_PRE_CUTS: frozenset[int] = frozenset({95, 198, 300, 450, 600, 900, 1065, 1200, 1285, 1420, 1530})

_LABEL_SPECS: dict[str, dict[str, Any]] = {
    "plug_door": {
        "sub_text": "OPENS INWARD FIRST",
        "char_h_ndc": 0.037,
        "sub_char_h_ndc": 0.022,
        "theme": "cyan",
        "plaque_ndc": (0.00, 0.52),
        "attach_norm": (0.00, -0.50),
    },
    "pressure_lock": {
        "sub_text": "8.2 PSI  vs  150 LBS PULL",
        "char_h_ndc": 0.035,
        "sub_char_h_ndc": 0.021,
        "theme": "amber",
        "plaque_ndc": (0.00, 0.62),
        "attach_norm": (0.00, -0.50),
    },
    "low_alt_unlock": {
        "sub_text": "AIR LOCK VANISHES",
        "char_h_ndc": 0.037,
        "sub_char_h_ndc": 0.022,
        "theme": "amber",
        "plaque_ndc": (0.00, 0.56),
        "attach_norm": (0.00, -0.50),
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
        # Tracks smoothly from door-face pressure zone to upper apex of the 5-SUV stack as camera pulls back
        u = C.smootherstep(635.0, 735.0, f)
        return (C.lerp(-2.85, -3.95, u), 0.00, C.lerp(1.62, 2.28, u))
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


def _focus_plane_depth(st: dict[str, Any], z_offset: float = FOCUS_PLANE_OFFSET_M) -> float:
    return max(0.22, float(st["focus_dist"]) + z_offset)


def _half_extents_on_focus(st: dict[str, Any], z_offset: float = FOCUS_PLANE_OFFSET_M) -> tuple[float, float, float]:
    depth = _focus_plane_depth(st, z_offset)
    half_w = depth * (0.5 * SENSOR_W_EFF_MM / float(st["lens_mm"]))
    half_h = depth * (0.5 * SENSOR_H_EFF_MM / float(st["lens_mm"]))
    return depth, half_w, half_h


def _ndc_to_world_on_focus(
    ndc_x: float,
    ndc_y: float,
    st: dict[str, Any],
    z_offset: float = FOCUS_PLANE_OFFSET_M,
) -> tuple[float, float, float]:
    cp = st["cam_pos"]
    right, up, fwd = _cam_basis(cp, st["tgt_pos"])
    depth, half_w, half_h = _half_extents_on_focus(st, z_offset)
    return (
        cp[0] + fwd[0] * depth + right[0] * (ndc_x * half_w) + up[0] * (ndc_y * half_h),
        cp[1] + fwd[1] * depth + right[1] * (ndc_x * half_w) + up[1] * (ndc_y * half_h),
        cp[2] + fwd[2] * depth + right[2] * (ndc_x * half_w) + up[2] * (ndc_y * half_h),
    )


def _estimate_text_units(text: str) -> float:
    """Approximate width of `DejaVuSans-Bold` string in `char_h_w` units with `TEXT_TRACKING`."""
    units = 0.0
    for ch in text:
        if ch in (" ", ",", ".", "\u2022", "I", "1"):
            units += 0.38
        elif ch in ("W", "M"):
            units += 0.90
        elif ch in ("s", "v", "=", "L", "T", "F", "P"):
            units += 0.65
        else:
            units += 0.74
    return units * TEXT_TRACKING


def _plaque_dims_world(
    main_text: str,
    sub_text: str,
    char_h_ndc: float,
    sub_char_h_ndc: float,
    st: dict[str, Any],
) -> tuple[float, float, float, float]:
    """Return `(char_h_w, sub_char_h_w, plaque_w, plaque_h)` in meters on the reference focus plane."""
    _, _, half_h = _half_extents_on_focus(st)
    char_h_w = char_h_ndc * half_h
    sub_char_h_w = sub_char_h_ndc * half_h
    main_w = char_h_w * _estimate_text_units(main_text)
    sub_w = sub_char_h_w * _estimate_text_units(sub_text) if sub_text else 0.0
    content_w = max(main_w, sub_w)
    plaque_w = content_w + char_h_w * 2.15
    plaque_h = char_h_w * 3.10 if sub_text else char_h_w * 2.10
    return char_h_w, sub_char_h_w, plaque_w, plaque_h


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
        _, _, half_h_ref = _half_extents_on_focus(st_ref)
        char_h_w, sub_char_h_w, plaque_w, plaque_h = _plaque_dims_world(
            main_text,
            sub_text,
            float(spec["char_h_ndc"]),
            float(spec["sub_char_h_ndc"]),
            st_ref,
        )

        root = bpy.data.objects.new(f"Label_{key}_Root", None)
        col.objects.link(root)

        # ── Chamfered Dark-Obsidian Plaque Backing + Glowing Cyan/Amber Rim Trim ──
        plaque_depth = min(0.0045, max(0.0020, char_h_w * 0.045))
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

        # ── Glowing Pointer Shaft + Perpendicular Dark Obsidian Contrast Sleeve + Reticle Dot ──
        bm_ptr = bmesh.new()
        bmesh.ops.create_cone(
            bm_ptr,
            cap_ends=True,
            segments=8,
            radius1=char_h_w * 0.048,
            radius2=char_h_w * 0.048,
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
            radius2=char_h_w * 0.098,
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

        # ── Build Keyframe Schedule (Including Hard-Cut Boundaries & Impulse Windows) ──
        internal_pre_cuts = {fc for fc in _CAMERA_PRE_CUTS if w0 <= fc < w1}
        kfs = set(range(w0, w1 + 1, 4)) | {w0, w1}
        for fc in internal_pre_cuts:
            kfs.add(fc)
            kfs.add(fc + 1)
        if key == "pressure_lock":
            kfs.update(f for f in range(C.EV["suv_lock_1"] - 1, C.EV["suv_lock_1"] + 32, 2) if w0 <= f <= w1)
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
            _, _, half_h_f = _half_extents_on_focus(st)
            dyn_scale = half_h_f / max(1e-5, half_h_ref)

            p_pos = Vector(_ndc_to_world_on_focus(nx_p, ny_p, st, z_offset=FOCUS_PLANE_OFFSET_M))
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

            dot_sc = max(0.001, dyn_scale * pop)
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
    print("=== Episode #17 Airplane Exit Door — 3D Labels V14 Audit ===")

    if len(C.LABELS) != 3:
        errors.append(f"Expected exactly 3 plaques in C.LABELS, found {len(C.LABELS)}")

    resolved_font = _resolve_font_path(DEFAULT_FONT_PATH)
    verify_font_glyphs(resolved_font)
    print(f"  [PASS] Font verified: {resolved_font.name} supports all 3 plaques + sub-lines (incl. U+2022 bullet)")

    plaque_free_ranges = (
        ("Beat 1 (Hook)", C.BEATS["beat1"][0], C.BEATS["beat1"][1]),
        ("Beat 4 (2023 Twist)", C.BEATS["beat4"][0], C.BEATS["beat4"][1]),
        ("Beat 5B/5C (Climax Door Pop)", CLIMAX_PLAQUE_FREE_START, C.BEATS["beat5"][1]),
        ("Beat 6 (Finale)", C.BEATS["beat6"][0], C.BEATS["beat6"][1]),
    )

    for key, main_text, (w0, w1) in C.LABELS:
        if key not in _LABEL_SPECS:
            errors.append(f"{key}: missing spec in _LABEL_SPECS")
            continue
        spec = _LABEL_SPECS[key]
        sub_text = str(spec["sub_text"])
        char_h_ndc = float(spec["char_h_ndc"])
        sub_char_h_ndc = float(spec["sub_char_h_ndc"])
        nx_p, ny_p = spec["plaque_ndc"]

        if char_h_ndc < MIN_CHAR_H_NDC:
            errors.append(f"{key}: char_h_ndc={char_h_ndc:.3f} < {MIN_CHAR_H_NDC:.3f}")

        for beat_name, b0, b1 in plaque_free_ranges:
            if _windows_overlap(w0, w1, b0, b1):
                errors.append(f"{key} ({w0}..{w1}): overlaps plaque-free {beat_name} ({b0}..{b1})!")

        if key == "low_alt_unlock" and w1 >= CLIMAX_PLAQUE_FREE_START:
            errors.append(f"{key}: w1={w1} must hide strictly before f={CLIMAX_PLAQUE_FREE_START}!")

        sample_frames = sorted(
            set(range(w0, w1 + 1, 15))
            | {w0, (w0 + w1) // 2, w1}
            | {fc for fc in _CAMERA_PRE_CUTS if w0 <= fc <= w1}
            | {fc + 1 for fc in _CAMERA_PRE_CUTS if w0 <= fc + 1 <= w1}
        )
        for f in sample_frames:
            ff = float(f)
            st = camera_state_at(ff, include_motion_fx=True)
            if st["fstop"] < 7.1:
                errors.append(f"{key} f={f}: fstop={st['fstop']:.1f} < 7.1")

            depth, half_w, half_h = _half_extents_on_focus(st)
            focus_delta = abs(depth - float(st["focus_dist"]))
            if focus_delta > MAX_FOCUS_DELTA_M:
                errors.append(f"{key} f={f}: |depth - focus_dist|={focus_delta:.3f}m > {MAX_FOCUS_DELTA_M:.2f}m")

            _, _, plaque_w, plaque_h = _plaque_dims_world(main_text, sub_text, char_h_ndc, sub_char_h_ndc, st)
            half_pw_ndc = (0.5 * plaque_w) / half_w
            half_ph_ndc = (0.5 * plaque_h) / half_h
            if (ny_p - half_ph_ndc) < LABEL_MIN_NDC_Y or (ny_p + half_ph_ndc) > 0.88:
                errors.append(
                    f"{key} f={f}: plaque Y span [{ny_p - half_ph_ndc:+.2f}, {ny_p + half_ph_ndc:+.2f}] out of safe bounds"
                )
            if abs(nx_p) + half_pw_ndc > 0.88:
                errors.append(
                    f"{key} f={f}: plaque X span [{nx_p - half_pw_ndc:+.2f}, {nx_p + half_pw_ndc:+.2f}] clips 9:16 edge"
                )

            tnx, tny, tz = project_ndc(_target_world_pos(key, ff), st["cam_pos"], st["tgt_pos"], st["lens_mm"])
            if not (tz > 0.15 and abs(tnx) <= 0.88 and LABEL_MIN_NDC_Y <= tny <= 0.85):
                errors.append(f"{key} f={f}: anchor NDC=({tnx:+.2f},{tny:+.2f}) z={tz:.2f}m out of safe bounds")
            if tny >= (ny_p - half_ph_ndc - 0.04):
                errors.append(
                    f"{key} f={f}: anchor Y={tny:+.2f} encroaches on plaque bottom Y={ny_p - half_ph_ndc:+.2f}"
                )

        st_mid = camera_state_at(0.5 * (w0 + w1), include_motion_fx=False)
        _, half_w_m, half_h_m = _half_extents_on_focus(st_mid)
        _, _, pw_m, ph_m = _plaque_dims_world(main_text, sub_text, char_h_ndc, sub_char_h_ndc, st_mid)
        print(
            f"  [PASS] {key:15s} '{main_text:21s}' / '{sub_text:25s}' | "
            f"f={w0:4d}..{w1:4d} | f/{st_mid['fstop']:.1f} | "
            f"NDC=({nx_p:+.2f},{ny_p:+.2f}) W={pw_m / half_w_m:.2f} H={ph_m / half_h_m:.2f} | "
            f"char_h={char_h_ndc:.3f}"
        )

    if errors:
        print("ERRORS:")
        for e in errors:
            print("  -", e)
        return 1
    print("RESULT: 0 errors — All 3 V14 Callouts PASSED Glyph, DOF, Focus-Plane, Plaque-Free & Safe-Zone Audit!")
    return 0


if __name__ == "__main__":
    raise SystemExit(_self_audit())
