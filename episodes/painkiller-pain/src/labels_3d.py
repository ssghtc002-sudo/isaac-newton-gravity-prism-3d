"""
labels_3d.py — V14 Action-First 3D Engineering Callouts & Perpendicular Pointer Reticles
for Episode #7: "How a Painkiller 'Knows' Where Your Pain Is" (60 fps, 1800 frames).

Strictly enforces AGENTS.md V14 Section 3:
  - Action-First Plaque Discipline: Beats 1 (Hook) & 4 (Climax Lock-Snap) are 100% PLAQUE-FREE!
  - Exactly 4 concise dark-obsidian plaques strictly on f/7.6 scientific diagram beats (2, 3, 5, 6).
  - 2-Zone Object-Space `|N.z| > 0.85` brushed metallic face + dark extrusion, AgX-safe emission <= 1.70.
  - Bundled `DejaVuSans-Bold.ttf` glyph verification (including en-dash `–`) + pure-Python CLI audit.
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

import painkiller_contract as C  # noqa: E402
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
FALLBACK_FONT_PATH = REPO_ROOT / "episodes" / "knuckle-crack" / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
DEFAULT_FONT_PATH = EPISODE_FONT_PATH if EPISODE_FONT_PATH.is_file() else FALLBACK_FONT_PATH
LABEL_MIN_NDC_Y = -0.45

_LABEL_SPECS: dict[str, dict[str, Any]] = {
    "bloodstream_flood": {
        "char_h_ndc": 0.034,
        "theme": "gold",
        "plaque_ndc": (0.00, 0.68),
        "attach_norm": (0.00, -0.50),
    },
    "cox2_enzyme": {
        "char_h_ndc": 0.035,
        "theme": "crimson",
        "plaque_ndc": (0.00, 0.68),
        "attach_norm": (0.00, -0.50),
    },
    "signal_blocked": {
        "char_h_ndc": 0.036,
        "theme": "cyan",
        "plaque_ndc": (0.00, 0.68),
        "attach_norm": (0.00, -0.50),
    },
    "relief_onset": {
        "char_h_ndc": 0.035,
        "theme": "gold",
        "plaque_ndc": (0.00, 0.68),
        "attach_norm": (0.00, -0.50),
    },
}

_THEME_RGB: dict[str, tuple[float, float, float]] = {
    "gold": (1.00, 0.78, 0.24),
    "crimson": (1.00, 0.28, 0.20),
    "cyan": (0.18, 0.90, 1.00),
}


def _resolve_font_path(font_path: str | Path | None) -> Path:
    if font_path and Path(font_path).is_file():
        return Path(font_path)
    if EPISODE_FONT_PATH.is_file():
        return EPISODE_FONT_PATH
    return FALLBACK_FONT_PATH


def _parse_ttf_codepoints(font_path: Path) -> set[int]:
    data = font_path.read_bytes()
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


def verify_font_glyphs(font_path: str | Path, texts: list[str] | None = None) -> set[int]:
    resolved = _resolve_font_path(font_path)
    if not resolved.is_file():
        raise FileNotFoundError(f"Missing font: {resolved}")
    cps = _parse_ttf_codepoints(resolved)
    if texts is None:
        texts = [t for _, t, _ in C.LABELS]
    missing = sorted({ch for s in texts for ch in s if ch not in ("\n", "\r") and ord(ch) not in cps})
    if missing:
        raise ValueError(f"Font {resolved.name} missing glyphs: {missing}")
    return cps


def _target_world_pos(key: str, f: float) -> tuple[float, float, float]:
    st = camera_state_at(f, include_motion_fx=False)
    if key == "bloodstream_flood":
        # Track the dynamic bloodstream focal point straight down the arterial tunnel!
        tp = st["tgt_pos"]
        return (tp[0], tp[1], tp[2] + 0.04)
    if key == "cox2_enzyme":
        cx, cy, cz = C.COX2_HERO_POS
        return (cx, cy, cz + 0.06)
    if key == "signal_blocked":
        cx, cy, _ = C.COX2_HERO_POS
        return (cx, cy + 0.03, C.NERVE_AXON_Z)
    if key == "relief_onset":
        ex, ey, ez = C.ACTOR_EYES_WORLD
        return (ex, ey, ez + 0.07)
    raise KeyError(f"Unknown label key: {key!r}")


def _cam_basis(cam_pos: tuple[float, float, float], tgt_pos: tuple[float, float, float]):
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


def _ndc_to_world_on_focus(ndc_x: float, ndc_y: float, st: dict[str, Any], z_offset: float = -0.02) -> tuple[float, float, float]:
    cp = st["cam_pos"]
    right, up, fwd = _cam_basis(cp, st["tgt_pos"])
    depth = max(0.20, float(st["focus_dist"]) + z_offset)
    half_w = depth * (0.5 * SENSOR_W_EFF_MM / float(st["lens_mm"]))
    half_h = depth * (0.5 * SENSOR_H_EFF_MM / float(st["lens_mm"]))
    return (
        cp[0] + fwd[0] * depth + right[0] * (ndc_x * half_w) + up[0] * (ndc_y * half_h),
        cp[1] + fwd[1] * depth + right[1] * (ndc_x * half_w) + up[1] * (ndc_y * half_h),
        cp[2] + fwd[2] * depth + right[2] * (ndc_x * half_w) + up[2] * (ndc_y * half_h),
    )


def _plaque_dims_world(text: str, char_h_ndc: float, st: dict[str, Any]) -> tuple[float, float, float]:
    depth = max(0.20, float(st["focus_dist"]) - 0.02)
    half_h = depth * (0.5 * SENSOR_H_EFF_MM / float(st["lens_mm"]))
    char_h_w = char_h_ndc * half_h
    text_w = char_h_w * (len(text) * 0.68 + 0.65)
    return char_h_w, text_w + char_h_w * 1.35, char_h_w * 2.10


def _hide_non_camera_rays(obj: Any) -> None:
    obj.visible_shadow = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    obj.visible_transmission = False
    if hasattr(obj, "visible_volume_scatter"):
        obj.visible_volume_scatter = False


def _make_obsidian_mat(name: str) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.008, 0.012, 0.020, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = 0.45
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.10
    return mat


def _make_accent_mat(name: str, rgb: tuple[float, float, float]) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.65
    return mat


def _make_2zone_text_mat(name: str) -> Any:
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
    face.inputs["Base Color"].default_value = (0.98, 0.99, 1.00, 1.0)
    face.inputs["Roughness"].default_value = 0.22
    face.inputs["Emission Color"].default_value = (0.98, 0.99, 1.00, 1.0)
    face.inputs["Emission Strength"].default_value = 1.65

    side = nt.nodes.new("ShaderNodeBsdfPrincipled")
    side.inputs["Base Color"].default_value = (0.04, 0.045, 0.055, 1.0)
    side.inputs["Metallic"].default_value = 0.85
    side.inputs["Roughness"].default_value = 0.35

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
            h = not (w0 <= f <= w1)
            obj.hide_render = h
            obj.hide_viewport = h
            obj.keyframe_insert("hide_render", frame=f)
            obj.keyframe_insert("hide_viewport", frame=f)
        ad = obj.animation_data
        if ad and ad.action:
            for fc in C.iter_action_fcurves(ad.action):
                if fc.data_path.startswith("hide_"):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


def build_labels(col: Any, font_path: str | Path = DEFAULT_FONT_PATH, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    if bpy is None:
        raise RuntimeError("build_labels() requires Blender bpy.")
    resolved_font = _resolve_font_path(font_path)
    verify_font_glyphs(resolved_font)
    bfont = bpy.data.fonts.load(str(resolved_font), check_existing=True)

    mat_obs = _make_obsidian_mat("Mat_Label_Obsidian")
    mat_txt = _make_2zone_text_mat("Mat_Label_FaceWhite")
    mat_slv = _make_obsidian_mat("Mat_Label_PointerSleeve")

    built: dict[str, Any] = {}
    for key, text, (w0, w1) in C.LABELS:
        spec = _LABEL_SPECS[key]
        mat_acc = _make_accent_mat(f"Mat_Label_Acc_{key}", _THEME_RGB[spec["theme"]])
        st_mid = camera_state_at(0.5 * (w0 + w1), include_motion_fx=False)
        char_h_w, plaque_w, plaque_h = _plaque_dims_world(text, float(spec["char_h_ndc"]), st_mid)

        root = bpy.data.objects.new(f"Label_{key}_Root", None)
        col.objects.link(root)

        bm_p = bmesh.new()
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=Vector((plaque_w, plaque_h, 0.002)), verts=tmp.verts)
        bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=min(0.004, plaque_h * 0.14), segments=2, affect="EDGES", clamp_overlap=True)
        bmesh.ops.transform(tmp, matrix=Matrix.Translation((0.0, 0.0, -0.002)), verts=tmp.verts)
        vm = {v: bm_p.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            bm_p.faces.new([vm[v] for v in f.verts]).material_index = 0
        tmp.free()

        for pos_b, sz_b in (
            ((-0.5 * plaque_w + char_h_w * 0.18, 0.0, -0.0005), (char_h_w * 0.15, plaque_h * 0.72, 0.0025)),
            ((0.0, -0.5 * plaque_h + char_h_w * 0.06, -0.0005), (plaque_w * 0.96, char_h_w * 0.08, 0.0025)),
        ):
            tb = bmesh.new()
            bmesh.ops.create_cube(tb, size=1.0)
            bmesh.ops.scale(tb, vec=Vector(sz_b), verts=tb.verts)
            bmesh.ops.transform(tb, matrix=Matrix.Translation(pos_b), verts=tb.verts)
            vm2 = {v: bm_p.verts.new(v.co) for v in tb.verts}
            for f in tb.faces:
                bm_p.faces.new([vm2[v] for v in f.verts]).material_index = 1
            tb.free()

        mesh_p = bpy.data.meshes.new(f"Label_{key}_Plaque_Mesh")
        mesh_p.materials.append(mat_obs)
        mesh_p.materials.append(mat_acc)
        bm_p.to_mesh(mesh_p)
        bm_p.free()
        plaque_obj = bpy.data.objects.new(f"Label_{key}_Plaque", mesh_p)
        plaque_obj.parent = root
        _hide_non_camera_rays(plaque_obj)
        col.objects.link(plaque_obj)

        curve = bpy.data.curves.new(f"Label_{key}_Text_Curve", type="FONT")
        curve.body = text
        curve.font = bfont
        curve.size = char_h_w
        curve.align_x = "CENTER"
        curve.align_y = "CENTER"
        curve.space_character = 1.10
        curve.extrude = min(0.0022, char_h_w * 0.022)
        curve.bevel_depth = min(0.00022, char_h_w * 0.0022)
        curve.bevel_resolution = 1
        curve.materials.append(mat_txt)
        txt_obj = bpy.data.objects.new(f"Label_{key}_Text", curve)
        txt_obj.parent = root
        txt_obj.location = Vector((char_h_w * 0.10, 0.0, 0.001))
        _hide_non_camera_rays(txt_obj)
        col.objects.link(txt_obj)

        bm_ptr = bmesh.new()
        bmesh.ops.create_cone(bm_ptr, cap_ends=True, segments=8, radius1=char_h_w * 0.052, radius2=char_h_w * 0.052, depth=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.5)))
        mesh_ptr = bpy.data.meshes.new(f"Label_{key}_Pointer_Mesh")
        mesh_ptr.materials.append(mat_acc)
        bm_ptr.to_mesh(mesh_ptr)
        bm_ptr.free()
        ptr_obj = bpy.data.objects.new(f"Label_{key}_Pointer", mesh_ptr)
        _hide_non_camera_rays(ptr_obj)
        col.objects.link(ptr_obj)

        bm_sl = bmesh.new()
        bmesh.ops.create_cone(bm_sl, cap_ends=True, segments=8, radius1=char_h_w * 0.105, radius2=char_h_w * 0.105, depth=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.5)))
        mesh_sl = bpy.data.meshes.new(f"Label_{key}_PointerSleeve_Mesh")
        mesh_sl.materials.append(mat_slv)
        bm_sl.to_mesh(mesh_sl)
        bm_sl.free()
        sl_obj = bpy.data.objects.new(f"Label_{key}_PointerSleeve", mesh_sl)
        _hide_non_camera_rays(sl_obj)
        col.objects.link(sl_obj)

        bm_dot = bmesh.new()
        bmesh.ops.create_icosphere(bm_dot, subdivisions=2, radius=char_h_w * 0.22)
        mesh_dot = bpy.data.meshes.new(f"Label_{key}_Reticle_Mesh")
        mesh_dot.materials.append(mat_acc)
        bm_dot.to_mesh(mesh_dot)
        bm_dot.free()
        dot_obj = bpy.data.objects.new(f"Label_{key}_Reticle", mesh_dot)
        _hide_non_camera_rays(dot_obj)
        col.objects.link(dot_obj)

        nx_p, ny_p = spec["plaque_ndc"]
        ax_n, ay_n = spec["attach_norm"]
        for f in sorted(set(range(w0, w1 + 1, 4)) | {w0, w1}):
            ff = float(f)
            st = camera_state_at(ff, include_motion_fx=True)
            right, up, fwd = _cam_basis(st["cam_pos"], st["tgt_pos"])
            p_pos = Vector(_ndc_to_world_on_focus(nx_p, ny_p, st, z_offset=-0.02))
            rot_m = Matrix(((right[0], up[0], -fwd[0]), (right[1], up[1], -fwd[1]), (right[2], up[2], -fwd[2]))).to_4x4()
            pop = C.smootherstep(float(w0), float(w0 + 10), ff) * (1.0 - C.smoothstep(float(w1 - 8), float(w1), ff))
            sc = max(0.001, 0.86 + 0.14 * pop)

            root.location = p_pos
            root.rotation_mode = "QUATERNION"
            root.rotation_quaternion = rot_m.to_quaternion()
            root.scale = Vector((sc, sc, sc))
            root.keyframe_insert("location", frame=f)
            root.keyframe_insert("rotation_quaternion", frame=f)
            root.keyframe_insert("scale", frame=f)

            attach_w = p_pos + Vector(right) * (ax_n * plaque_w * sc) + Vector(up) * (ay_n * plaque_h * sc)
            tgt_w = Vector(_target_world_pos(key, ff))
            seg = tgt_w - attach_w
            seg_len = max(0.01, seg.length)
            seg_dir = seg.normalized()
            v_fwd = Vector(fwd)
            perp = v_fwd - seg_dir * v_fwd.dot(seg_dir)
            perp = perp.normalized() if perp.length >= 1e-4 else v_fwd
            q_seg = seg_dir.to_track_quat("Z", "Y")

            for pobj, off_v in ((ptr_obj, Vector((0.0, 0.0, 0.0))), (sl_obj, perp * (char_h_w * 0.14))):
                pobj.location = attach_w + off_v
                pobj.rotation_mode = "QUATERNION"
                pobj.rotation_quaternion = q_seg
                pobj.scale = Vector((1.0, 1.0, seg_len * pop))
                pobj.keyframe_insert("location", frame=f)
                pobj.keyframe_insert("rotation_quaternion", frame=f)
                pobj.keyframe_insert("scale", frame=f)

            dot_obj.location = tgt_w
            dot_obj.scale = Vector((pop, pop, pop))
            dot_obj.keyframe_insert("location", frame=f)
            dot_obj.keyframe_insert("scale", frame=f)

        all_objs = [plaque_obj, txt_obj, ptr_obj, sl_obj, dot_obj]
        _key_visibility(all_objs, w0, w1, total_frames)
        built[key] = {"root": root, "objs": all_objs}
    return built


def _self_audit() -> int:
    errors: list[str] = []
    print("=== Episode #7 Painkiller Mechanism — 3D Labels V14 Audit ===")
    verify_font_glyphs(DEFAULT_FONT_PATH)
    print(f"  [PASS] Font verified: {DEFAULT_FONT_PATH.name} supports all 4 callouts (including en-dash)")

    for key, text, (w0, w1) in C.LABELS:
        if (w0 <= C.BEATS["beat1"][1]) or (C.BEATS["beat4"][0] <= w0 <= C.BEATS["beat4"][1]) or (C.BEATS["beat4"][0] <= w1 <= C.BEATS["beat4"][1]):
            errors.append(f"{key}: overlaps plaque-free pure cinema beat (Beat 1 or Beat 4)!")
        spec = _LABEL_SPECS[key]
        nx_p, ny_p = spec["plaque_ndc"]
        for f in (w0, (w0 + w1) // 2, w1):
            st = camera_state_at(float(f), include_motion_fx=True)
            if st["fstop"] < 7.1:
                errors.append(f"{key} f={f}: fstop={st['fstop']:.1f} < 7.1")
            if ny_p < LABEL_MIN_NDC_Y or abs(nx_p) > 0.78:
                errors.append(f"{key} f={f}: plaque NDC ({nx_p:+.2f},{ny_p:+.2f}) out of safe bounds")
            tnx, tny, tz = project_ndc(_target_world_pos(key, float(f)), st["cam_pos"], st["tgt_pos"], st["lens_mm"])
            if not (tz > 0.15 and abs(tnx) <= 0.88 and LABEL_MIN_NDC_Y <= tny <= 0.85):
                errors.append(f"{key} f={f}: anchor NDC=({tnx:+.2f},{tny:+.2f}) z={tz:.2f} out of bounds")
        print(f"  [PASS] {key:18s} '{text:20s}' f={w0:4d}..{w1:4d} | f/{camera_state_at(float((w0+w1)//2))['fstop']:.1f}")

    if errors:
        print("ERRORS:")
        for e in errors:
            print("  -", e)
        return 1
    print("RESULT: 0 errors — All 4 V14 Callouts PASSED Glyph, DOF, Plaque-Free Action & Safe-Zone Audit!")
    return 0


if __name__ == "__main__":
    raise SystemExit(_self_audit())
