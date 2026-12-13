"""hero_hp_gun.py — Real Blendkit Glock 19, Split-Slide Blowback, Slide Engraving, AgX Muzzle Flash & Ejecting Brass (<= 290 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import hollowpoint_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

# Native Glock 19 (`Box.001`) geometry constants measured in asset local space:
# Forward muzzle = -Y (-0.216), Top/Up = +X (+0.078), Bore centerline = (X=0.0645, Z=0.0175).
_NATIVE_BORE_X, _NATIVE_MUZZLE_Y, _NATIVE_MID_Z = 0.0645, -0.216, 0.0175
_GLOCK_ROT_MAT = Matrix(((0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (1.0, 0.0, 0.0)))


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size = "PLAIN_AXES", 0.020
    emp.location, emp.parent, emp.rotation_mode = loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def _finish_bm(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, shadow: bool = True, smooth: bool = True) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth:
        for f in bm.faces:
            f.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(shadow)
    col.objects.link(obj)
    return obj


def _split_glock_slide_and_frame(glock_mesh_obj: Any, mats: dict[str, Any], col: Any, frame_parent: Any, slide_parent: Any) -> tuple[Any, Any]:
    """Split Blendkit Glock 19 `Box.001` into dark charcoal polymer Frame + parkerized gunmetal Barrel/Slide."""
    src_mesh = glock_mesh_obj.data
    m_metal, m_poly = mats.get("glock_gunmetal"), mats.get("glock_polymer")
    bm_all = bmesh.new()
    bm_all.from_mesh(src_mesh)
    bm_all.verts.ensure_lookup_table()

    visited: set[int] = set()
    slide_vert_ids: set[int] = set()
    frame_metal_ids: set[int] = set()
    for v in bm_all.verts:
        if v.index in visited:
            continue
        stack, comp = [v], []
        while stack:
            cur = stack.pop()
            if cur.index in visited:
                continue
            visited.add(cur.index)
            comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    stack.append(ov)
        xs, ys = [c.co.x for c in comp], [c.co.y for c in comp]
        mn_x, mx_x, mn_y, mx_y = min(xs), max(xs), min(ys), max(ys)
        is_barrel = (mn_x >= 0.048 and mn_y <= -0.212 and mx_y <= -0.045 and len(comp) > 400)
        is_recoil_rod = (0.034 <= mn_x <= 0.040 and mx_x <= 0.050 and mx_y <= -0.150)
        is_slide_part = (
            (mn_x >= 0.030 and not is_barrel and not is_recoil_rod and mx_y >= -0.212)
            and (mx_x >= 0.068 or (mn_x >= 0.044 and mn_y >= 0.045))
        )
        if is_slide_part:
            for c in comp:
                slide_vert_ids.add(c.index)
        elif is_barrel or is_recoil_rod or len(comp) < 300:
            for c in comp:
                frame_metal_ids.add(c.index)
    bm_all.free()

    def _extract(keep_slide: bool, out_name: str, parent: Any) -> Any:
        bm = bmesh.new()
        bm.from_mesh(src_mesh)
        bm.verts.ensure_lookup_table()
        metal_set = set() if keep_slide else frame_metal_ids
        if not keep_slide:
            for f in bm.faces:
                f.material_index = 1 if any(v.index in metal_set for v in f.verts) else 0
        else:
            for f in bm.faces:
                f.material_index = 0
        del_verts = [v for v in bm.verts if (v.index in slide_vert_ids) != keep_slide]
        if del_verts:
            bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
        mesh = bpy.data.meshes.new(f"{out_name}_Mesh")
        for m in ((m_metal,) if keep_slide else (m_poly, m_metal)):
            if m is not None:
                mesh.materials.append(m)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new(out_name, mesh)
        obj.parent, obj.rotation_mode = parent, "XYZ"
        col.objects.link(obj)
        return obj

    return _extract(False, "Glock19_Frame_Barrel", frame_parent), _extract(True, "Glock19_Slide", slide_parent)


def _build_slide_engraving(col: Any, mats: dict[str, Any], slide_anim_root: Any) -> Any:
    """Crisp in-world laser-etched `GOYAL S MO 9MM` centered cleanly on smooth flat Glock slide panel."""
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True)
                 for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("Glock_Brand_Curve", "FONT")
    curve.body = C.GLOCK_BRAND_MARK
    curve.size = 0.0082
    curve.extrude = 0.00040
    curve.align_x, curve.align_y = "CENTER", "CENTER"
    if font is not None:
        curve.font = font
    obj = bpy.data.objects.new("Glock19_Slide_Engraving", curve)
    obj.parent = slide_anim_root
    obj.location = (-0.134, -0.0156, -0.006)
    obj.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    if mats.get("brand_white") is not None:
        obj.data.materials.append(mats["brand_white"])
    col.objects.link(obj)
    return obj


def _build_muzzle_flash(col: Any, mats: dict[str, Any], gun_pivot: Any) -> tuple[Any, Any, list[Any]]:
    """Turbulent 3D AgX fiery molten amber-gold muzzle blast + 36 dense radial golden sparks + controlled amber flash light."""
    mat_mf, mat_spk = mats.get("muzzle_flash"), mats.get("impact_spark")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        th = math.atan2(nz, ny)
        u = C.clamp(0.5 * (nx + 1.0), 0.0, 1.0)
        lobe = (0.38 + 0.62 * (max(0.0, math.cos(5.0 * th + 2.1 * u)) ** 1.8)) * (0.62 + 0.38 * math.cos(3.0 * th - 2.6 * u))
        crown = math.exp(-((u - 0.22) / 0.14) ** 2) * (0.45 + 1.25 * (max(0.0, math.cos(6.0 * th)) ** 2.4))
        turb = 1.0 + 0.30 * math.sin(11.0 * nx + 7.5 * ny) * math.cos(9.0 * nz) + 0.16 * math.cos(15.0 * u + 5.0 * th)
        rx = (0.102 * (u ** 0.84)) * turb
        jet_env = (u ** 0.40) * ((1.0 - u) ** 1.02)
        ryz = (0.024 * (0.20 + 1.22 * jet_env * lobe + 0.92 * crown)) * turb
        v.co = Vector((rx, ny * ryz, nz * ryz))
    flash_obj = _finish_bm("VFX_Glock_Muzzle_Flash", bm, mat_mf, col, parent=gun_pivot, shadow=False, smooth=True)
    flash_obj.location = (0.168, 0.0, 0.075)

    ld = bpy.data.lights.new("Light_Glock_Muzzle_Flash", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.28, 0.004), 0.024, 0.0
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = 0.22
    if hasattr(ld, "diffuse_factor"):
        ld.diffuse_factor = 0.38
    light_obj = bpy.data.objects.new("Light_Glock_Muzzle_Flash", ld)
    light_obj.parent, light_obj.location = gun_pivot, (0.215, -0.026, 0.078)
    col.objects.link(light_obj)

    val_node = mat_mf.node_tree.nodes.get("MuzzleStrength") if (mat_mf and mat_mf.use_nodes and mat_mf.node_tree) else None
    for f in range(10, 30):
        mt = C.muzzle_flash_t(float(f))
        s = max(0.04, 0.24 + 0.94 * mt)
        flash_obj.scale = (s * (1.0 + 0.24 * mt), s, s)
        flash_obj.rotation_euler = (0.38 * (f - 12), 0.0, 0.0)
        flash_obj.keyframe_insert("scale", frame=f)
        flash_obj.keyframe_insert("rotation_euler", frame=f)
        ld.energy = 62.0 * mt
        ld.keyframe_insert("energy", frame=f)
        if val_node is not None:
            val_node.outputs[0].default_value = 9.5 * mt
            val_node.outputs[0].keyframe_insert("default_value", frame=f)
    for f0 in (1, 10, 30, C.TOTAL_FRAMES):
        ld.energy = 0.0
        ld.keyframe_insert("energy", frame=f0)
        if val_node is not None:
            val_node.outputs[0].default_value = 0.0
            val_node.outputs[0].keyframe_insert("default_value", frame=f0)
    SA.set_fcurve_interp(flash_obj, interp="LINEAR", data_paths=("scale", "rotation_euler"))
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    if val_node is not None and mat_mf.node_tree is not None:
        SA.set_fcurve_interp(mat_mf.node_tree, interp="LINEAR")
    SA.keyframe_visibility(flash_obj, [(11, 28)], total_frames=C.TOTAL_FRAMES)

    # 36 dense crisp radial molten-gold gunpowder sparks bursting outward from the muzzle at f=12..26
    sparks: list[Any] = []
    for i in range(36):
        bm_s = bmesh.new()
        bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=1.0)
        slen = 0.0052 + 0.0060 * ((i * 5) % 9) / 8.0
        for v in bm_s.verts:
            v.co = Vector((v.co.x * slen, v.co.y * 0.00062, v.co.z * 0.00062))
        so = _finish_bm(f"VFX_Muzzle_Spark_{i:02d}", bm_s, mat_spk, col, parent=gun_pivot, shadow=False, smooth=True)
        phi = (i * 2.39996 + 0.15) % (2.0 * math.pi)
        cone = 0.10 + 0.80 * ((i * 3) % 11) / 10.0
        spd = 0.55 + 0.90 * ((i * 7) % 10) / 9.0
        vx, vy, vz = spd * math.cos(cone), spd * math.sin(cone) * math.cos(phi), spd * math.sin(cone) * math.sin(phi)
        rot_e = Vector((vx, vy, vz)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
        for f in (12, 14, 18, 22, 26):
            dt = (f - 12.0) / 60.0
            sc = max(0.06, (1.0 - (f - 12.0) / 16.0) ** 0.78)
            so.location = (0.172 + vx * (0.008 + 0.92 * dt), vy * (0.008 + 0.92 * dt), 0.075 + vz * (0.008 + 0.92 * dt))
            so.rotation_euler, so.scale = rot_e, (sc, sc, sc)
            for attr in ("location", "rotation_euler", "scale"):
                so.keyframe_insert(attr, frame=f)
        SA.set_fcurve_interp(so, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(so, [(12, 26)], total_frames=C.TOTAL_FRAMES)
        sparks.append(so)
    return flash_obj, light_obj, sparks


def _build_ejecting_brass(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Gleaming 9x19mm brass casing spinning out of the Glock ejection port at f=16..95."""
    s, bm, segs = C.HERO_DISPLAY_SCALE * 0.92, bmesh.new(), 36
    prof = (
        (0.0, 0.0), (0.0, 0.0049 * s), (0.0012 * s, 0.0049 * s), (0.0016 * s, 0.0042 * s),
        (0.0029 * s, 0.0042 * s), (0.0033 * s, 0.0049 * s), (0.0191 * s, 0.0048 * s),
        (0.0191 * s, 0.0043 * s), (0.0050 * s, 0.0043 * s), (0.0050 * s, 0.0),
    )
    step = 2.0 * math.pi / segs
    rings = [([bm.verts.new((x, 0.0, 0.0))] if r <= 1e-6 else [bm.verts.new((x, r * math.cos(k * step), r * math.sin(k * step))) for k in range(segs)]) for x, r in prof]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r0[0], r1[kn], r1[k]) if len(r0) == 1 else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k]))).smooth = True
    cas = _finish_bm("Glock19_Ejecting_Brass", bm, mats.get("brass_casing"), col, parent=parent, shadow=True, smooth=True)
    x0, y0, z0 = C.MUZZLE_X - 0.140, -0.014, C.BORE_Z + 0.012
    for f in range(16, 110, 2):
        dt = (f - 16.0) / float(C.FPS)
        cas.location = (x0 - 0.28 * dt, y0 - 0.34 * dt, z0 + 1.05 * dt - 2.6 * dt * dt)
        cas.rotation_euler = (dt * 24.0, dt * 31.0, dt * 19.0)
        cas.keyframe_insert("location", frame=f)
        cas.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(cas, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(cas, [(16, 108)], total_frames=C.TOTAL_FRAMES)
    return cas


def build_hero_glock(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Load real Blendkit Glock 19, align bore strictly to +X at `MUZZLE_X`, split slide & animate fire."""
    hero_parent = local_roots.get("hero")
    imported_root = cc0_assets.load_blendkit_model(
        C.ASSET_IDS["glock_blendkit_id"], root_name="Glock19_RawImport",
        collection=col, target_max_dim_m=None, ground_z0=False,
    )
    src_obj = next((o for o in imported_root.children_recursive if o.type == "MESH"), None)
    if src_obj is None:
        raise RuntimeError("Blendkit Glock 19 import produced no mesh object!")

    pivot_loc = (C.MUZZLE_X - 0.165, C.BORE_Y, C.BORE_Z - 0.075)
    gun_pivot = _make_empty("Glock19_Recoil_Pivot", pivot_loc, col, parent=hero_parent)

    bore_world_offset = _GLOCK_ROT_MAT @ Vector((_NATIVE_BORE_X, _NATIVE_MUZZLE_Y, _NATIVE_MID_Z))
    align_loc = (
        (C.MUZZLE_X - pivot_loc[0]) - bore_world_offset.x,
        (C.BORE_Y - pivot_loc[1]) - bore_world_offset.y,
        (C.BORE_Z - pivot_loc[2]) - bore_world_offset.z,
    )
    align_rot = _GLOCK_ROT_MAT.to_euler("XYZ")

    frame_align = _make_empty("Glock19_Frame_Align", align_loc, col, parent=gun_pivot)
    frame_align.rotation_euler = align_rot

    slide_anim = _make_empty("Glock19_Slide_Anim", (0.165, 0.0, 0.075), col, parent=gun_pivot)
    slide_align = _make_empty("Glock19_Slide_Align", (-bore_world_offset.x, -bore_world_offset.y, -bore_world_offset.z), col, parent=slide_anim)
    slide_align.rotation_euler = align_rot

    frame_obj, slide_obj = _split_glock_slide_and_frame(src_obj, mats, col, frame_align, slide_align)
    for obj in list(imported_root.children_recursive) + [imported_root]:
        bpy.data.objects.remove(obj, do_unlink=True)

    engraving = _build_slide_engraving(col, mats, slide_anim)
    flash_obj, flash_light, muzzle_sparks = _build_muzzle_flash(col, mats, gun_pivot)
    brass_obj = _build_ejecting_brass(col, mats, hero_parent)

    for f in sorted(set(range(1, 75, 2)) | {1, 12, 16, 18, 20, 24, 28, 36, 48, 72, C.TOTAL_FRAMES}):
        ff = float(f)
        gun_pivot.rotation_euler = (0.0, -math.radians(C.gun_recoil_pitch_deg(ff)), 0.0)
        gun_pivot.keyframe_insert("rotation_euler", frame=f)
        slide_anim.location = (0.165 + C.slide_recoil_x(ff), 0.0, 0.075)
        slide_anim.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(gun_pivot, interp="LINEAR", data_paths=("rotation_euler",))
    SA.set_fcurve_interp(slide_anim, interp="LINEAR", data_paths=("location",))
    return {
        "gun_pivot": gun_pivot, "frame": frame_obj, "slide": slide_obj,
        "engraving": engraving, "muzzle_flash": flash_obj, "muzzle_light": flash_light,
        "muzzle_sparks": muzzle_sparks, "ejecting_brass": brass_obj,
    }
