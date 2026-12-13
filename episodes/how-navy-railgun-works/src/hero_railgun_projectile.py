"""hero_railgun_projectile.py — Brushed Silver Armature, Dark Tungsten Dart & 4 X-Pattern Titanium-Amber Sabot Petals (<= 140 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler  # type: ignore[import-not-found]

import railgun_contract as C
import studio_animation as SA


def _make_sabot_petal(col: Any, name: str, ang_deg: float, mats: dict[str, Any], parent: Any, link_fn: Any) -> Any:
    """Real curved 72deg quarter-cylinder machined titanium-amber sabot shell with 3 dark retention-band grooves."""
    bm = bmesh.new()
    a0, a_span = math.radians(ang_deg), math.radians(72.0)
    r_in, r_out, n_arc = 0.0605, 0.0720, 12
    # Chamfered nose/tail + 3 deep circumferential retention-band grooves matching f=0540 & f=1380 hero sabot!
    xs_r = (
        (0.06, 0.55), (0.09, 1.00), (0.155, 1.00), (0.165, 0.58), (0.185, 0.58), (0.195, 1.00),
        (0.255, 1.00), (0.265, 0.58), (0.285, 0.58), (0.295, 1.00),
        (0.355, 1.00), (0.365, 0.58), (0.385, 0.58), (0.395, 1.00), (0.44, 0.96), (0.46, 0.55),
    )
    shells = []
    for xi, rf in xs_r:
        ro = r_in + (r_out - r_in) * rf
        ring_in, ring_out = [], []
        for k in range(n_arc + 1):
            a = a0 - 0.5 * a_span + a_span * (k / n_arc)
            ring_in.append(bm.verts.new((xi - 0.26, r_in * math.cos(a), r_in * math.sin(a))))
            ring_out.append(bm.verts.new((xi - 0.26, ro * math.cos(a), ro * math.sin(a))))
        shells.append((ring_in, ring_out))
    for i in range(len(shells) - 1):
        ri0, ro0 = shells[i]
        ri1, ro1 = shells[i + 1]
        is_groove = i in (3, 7, 11)
        for k in range(n_arc):
            f_out = bm.faces.new((ro0[k], ro1[k], ro1[k + 1], ro0[k + 1]))
            bm.faces.new((ri0[k + 1], ri1[k + 1], ri1[k], ri0[k]))
            if is_groove:
                f_out.material_index = 1
        bm.faces.new((ri0[0], ri1[0], ro1[0], ro0[0]))
        bm.faces.new((ro0[-1], ro1[-1], ri1[-1], ri0[-1]))
    for end_i, rev in ((0, True), (-1, False)):
        ri, ro = shells[end_i]
        for k in range(n_arc):
            verts = (ri[k], ro[k], ro[k + 1], ri[k + 1])
            bm.faces.new(list(reversed(verts)) if rev else verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mats["sabot_dark_metal"])
    me.materials.append(mats["muzzle_dark_clamp"])
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(32.0)
    return link_fn(col, obj, parent)


def build_armature_and_dart(
    col: Any, mats: dict[str, Any], root: Any, local_roots: dict[str, Any],
    *, link_fn: Any, make_box_fn: Any, import_glb_fn: Any,
) -> dict[str, Any]:
    """Dark-mid brushed aluminum armature (Emission=0.0) + 3.5mm contact strips + tungsten dart + 4 curved sabot shells."""
    sled_root = bpy.data.objects.new("Hero_Armature_Sled_Root", None)
    link_fn(col, sled_root, root)
    arm_m, cs_m = mats["armature_aluminum"], mats["armature_contact_strip"]
    sled_body = make_box_fn(col, "Hero_Armature_Body", (-0.12, 0.10, -0.062, 0.062, -0.064, 0.064), arm_m, sled_root, bevel_w=0.006)
    sled_top = make_box_fn(col, "Hero_Armature_BrushTop", (-0.11, 0.08, -0.056, 0.056, 0.0645, 0.068), cs_m, sled_root, bevel_w=0.001)
    sled_bot = make_box_fn(col, "Hero_Armature_BrushBot", (-0.11, 0.08, -0.056, 0.056, -0.068, -0.0645), cs_m, sled_root, bevel_w=0.001)

    dart_root = local_roots.get("dart") or bpy.data.objects.new("Hero_TungstenDart_Root", None)
    link_fn(col, dart_root, root)
    dart_glb, dart_meshes = import_glb_fn(col, "tungsten_sabot_dart.glb", "Hero_TungstenDart_GLB", dart_root)
    dart_glb.location = (0.34, 0.0, 0.0)
    for idx, mo in enumerate(dart_meshes):
        mo.name = f"Hero_TungstenDart_Mesh_{idx}"
        for p in mo.data.polygons:
            p.use_smooth = True
        mo.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(32.0)
        for i in range(len(mo.material_slots)):
            mo.data.materials[i] = mats["tungsten_dart"]

    petals: list[tuple[Any, float, float]] = []
    for idx, ang_deg in enumerate((45.0, 135.0, 225.0, 315.0)):
        rad = math.radians(ang_deg)
        pt = _make_sabot_petal(col, f"Hero_Sabot_Petal_{idx}", ang_deg, mats, root, link_fn)
        petals.append((pt, math.cos(rad), math.sin(rad)))

    f_lnc, f_exit, f_p1 = C.EV["lorentz_launch_slam"], C.EV["mach7_plasma_crack"], C.EV["armor_plate1_punch"]
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((f_lnc - 2, f_exit + 60), (f_p1 - 4, C.EV["armor_plate3_punch"] + 25)))
    for fi in kfs:
        pk = C.projectile_kinematics(float(fi))
        dart_root.location, sled_root.location = (pk["dart_x"], 0.0, C.BARREL_Z), (pk["sled_x"], 0.0, C.BARREL_Z)
        dart_root.keyframe_insert("location", frame=fi)
        sled_root.keyframe_insert("location", frame=fi)
        sep = pk["sabot_sep_m"]
        for pt, dy, dz in petals:
            pt.location = (pk["dart_x"] + 0.24 - 2.05 * sep, dy * (1.06 * sep), C.BARREL_Z + dz * (1.06 * sep))
            pt.rotation_euler = Euler((0.0, -dz * sep * 1.48, dy * sep * 1.48), "XYZ")
            pt.keyframe_insert("location", frame=fi)
            pt.keyframe_insert("rotation_euler", frame=fi)
    for obj in (dart_root, sled_root, *(p for p, _, _ in petals)):
        SA.set_fcurve_interp(obj, "LINEAR", data_paths=("location", "rotation_euler"))
    for obj in (sled_root, *sled_root.children_recursive):
        SA.keyframe_visibility(obj, ((1, 1520),), total_frames=C.TOTAL_FRAMES)
    for pt, _, _ in petals:
        SA.keyframe_visibility(pt, ((1, 1560),), total_frames=C.TOTAL_FRAMES)

    # Electrical plasma glow restricted strictly to thin 3.5mm contact strips (ZERO glow on armature body!)
    cnt = mats["armature_contact_strip"].node_tree
    ag, ap = cnt.nodes.get("Armature_Glow"), cnt.nodes.get("Armature_Phase")
    if ag and ap:
        for fi in range(1, C.TOTAL_FRAMES + 1, 6):
            ag.outputs[0].default_value = 2.60 * C.electrical_circuit_state(float(fi))["armature_arc"]
            ap.outputs[0].default_value = (fi / 60.0) * 18.0
            ag.outputs[0].keyframe_insert("default_value", frame=fi)
            ap.outputs[0].keyframe_insert("default_value", frame=fi)
    for m_key, vn_nm, peak_h, f_off in (("sabot_dark_metal", "Sabot_Heat", 4.2, f_exit + 95), ("tungsten_dart", "Dart_Nose_Heat", 4.8, C.TOTAL_FRAMES)):
        vn = mats[m_key].node_tree.nodes.get(vn_nm)
        if vn:
            for fi, val in ((1, 0.0), (f_exit - 4, 0.0), (f_exit + 6, peak_h), (f_off, peak_h * 0.60)):
                vn.outputs[0].default_value = val
                vn.outputs[0].keyframe_insert("default_value", frame=min(C.TOTAL_FRAMES, fi))
    return {"sled_root": sled_root, "sled_meshes": [sled_body, sled_top, sled_bot], "dart_root": dart_root, "dart_meshes": dart_meshes, "sabot_petals": [p for p, _, _ in petals]}
