"""hero_launcher_grenade.py — 40x46mm M406 Transparent X-Ray Shell, High-Low Glow & Centrifugal Spin-Arming Fuze (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import grenade_contract as C
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
BREECH_CUT_WINS = ((111, 863), (1051, 1257))
WARHEAD_CUT_WINS = ((111, 863), (1051, 1467))
INTACT_LAUNCH_WINS = ((1, 110), (864, 1050))


def _make_mesh(col: Any, name: str, bm: Any, mat_list: list[Any], parent: Any = None, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me); bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_lathe_arc(bm: Any, prof_out: list[tuple[float, float]], prof_in: list[tuple[float, float]], deg0: float = -18.0, deg1: float = 198.0, segs: int = 44, m_out: int = 0, m_in: int = 1, m_cut: int = 2) -> None:
    a0, a1, n = math.radians(deg0), math.radians(deg1), len(prof_out)
    vo = [[bm.verts.new((x, r * math.cos(C.lerp(a0, a1, s / segs)), r * math.sin(C.lerp(a0, a1, s / segs)))) for s in range(segs + 1)] for x, r in prof_out]
    vi = [[bm.verts.new((x, r * math.cos(C.lerp(a0, a1, s / segs)), r * math.sin(C.lerp(a0, a1, s / segs)))) for s in range(segs + 1)] for x, r in prof_in]
    for i in range(n - 1):
        for s in range(segs):
            bm.faces.new((vo[i][s], vo[i + 1][s], vo[i + 1][s + 1], vo[i][s + 1])).material_index = m_out
            bm.faces.new((vi[i][s + 1], vi[i + 1][s + 1], vi[i + 1][s], vi[i][s])).material_index = m_in
        bm.faces.new((vi[i][0], vi[i + 1][0], vo[i + 1][0], vo[i][0])).material_index = m_cut
        bm.faces.new((vo[i][segs], vo[i + 1][segs], vi[i + 1][segs], vi[i][segs])).material_index = m_cut
    for s in range(segs):
        bm.faces.new((vi[0][s], vo[0][s], vo[0][s + 1], vi[0][s + 1])).material_index = m_cut
        bm.faces.new((vo[-1][s], vi[-1][s], vi[-1][s + 1], vo[-1][s + 1])).material_index = m_cut
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))


def _build_helix_z_bm(r_coil: float = 0.0017, r_wire: float = 0.00042, turns: float = 6.0, seg_t: int = 14, nom_len: float = 0.0063) -> Any:
    bm, n, prev = bmesh.new(), int(turns * seg_t), None
    for i in range(n + 1):
        u = i / float(n)
        ang = 2.0 * math.pi * turns * u
        c = Vector((r_coil * math.cos(ang), r_coil * math.sin(ang), (u - 0.5) * nom_len))
        rad, ax = Vector((math.cos(ang), math.sin(ang), 0.0)), Vector((0.0, 0.0, 1.0))
        ring = [bm.verts.new(c + r_wire * (math.cos(2.0 * math.pi * k / 6) * rad + math.sin(2.0 * math.pi * k / 6) * ax)) for k in range(6)]
        if prev is not None:
            for k in range(6):
                nk = (k + 1) % 6
                bm.faces.new((prev[k], ring[k], ring[nk], prev[nk]))
        prev = ring
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _build_outward_arrow_bm(sign_z: float) -> Any:
    """Sleek 3D centrifugal outward force arrow along +/-Z (shaft + cone tip, 5.2mm tall)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.00042, radius2=0.00042, depth=0.0030, matrix=Matrix.Translation((0.0, 0.0, sign_z * 0.0015)))
    m_tip = Matrix.Translation((0.0, 0.0, sign_z * 0.0040)) @ (Matrix.Identity(4) if sign_z > 0 else Matrix.Rotation(math.pi, 4, "X"))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.00115, radius2=0.00005, depth=0.0022, matrix=m_tip)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _set_mat_node_val(mat: Any, node_name: str, keyframes: list[tuple[int, float]]) -> None:
    if mat is None or not mat.use_nodes:
        return
    node = mat.node_tree.nodes.get(node_name)
    if node is None:
        return
    sock = node.outputs[0]
    for f, v in keyframes:
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=int(f))


def _build_breech_high_low_case(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """40x46mm Aluminum Low-Pressure Case + Front X-Ray Glass + Blazing 35k PSI Copper Cup + 6 Glowing Vents."""
    bm_c = bmesh.new()
    prof_out = [(0.000, 0.0216), (0.0032, 0.0216), (0.0036, 0.0199), (0.007, 0.0199), (0.046, 0.0199)]
    prof_in = [(0.000, 0.0176), (0.0032, 0.0176), (0.0036, 0.0176), (0.007, 0.0182), (0.046, 0.0182)]
    _build_lathe_arc(bm_c, prof_out, prof_in, -105.0, 105.0, 44, m_out=0, m_in=0, m_cut=1)
    _build_lathe_arc(bm_c, [(0.000, 0.01755), (0.0034, 0.01755)], [(0.000, 0.00395), (0.0034, 0.00395)], -105.0, 105.0, 44, m_out=0, m_in=0, m_cut=1)
    case_obj = _make_mesh(col, "M406_Case_LowPress_Cutaway", bm_c, [mats["aluminum_casing"], mats["cnc_cutaway_steel"]], parent=parent)

    # Crystal-clear front -Y Fresnel Transparent X-Ray Casing Shell (deg 108..252 -> 0 BVH overlap!)
    bm_cx = bmesh.new()
    _build_lathe_arc(bm_cx, [(0.0040, 0.0198), (0.0458, 0.0198)], [(0.0040, 0.0183), (0.0458, 0.0183)], 108.0, 252.0, 32, m_out=0, m_in=0, m_cut=0)
    case_xray = _make_mesh(col, "M406_XRay_CaseGlass", bm_cx, [mats["xray_glass"]], parent=parent)

    bm_cu = bmesh.new()
    cu_out = [(0.0035, 0.0088), (0.0252, 0.0088), (0.0282, 0.0074), (0.0282, 0.0022)]
    cu_in = [(0.0060, 0.0064), (0.0240, 0.0064), (0.0258, 0.0052), (0.0258, 0.0022)]
    _build_lathe_arc(bm_cu, cu_out, cu_in, -102.0, 102.0, 36, m_out=0, m_in=0, m_cut=1)
    cup_obj = _make_mesh(col, "M406_Copper_35kPSI_Cup", bm_cu, [mats["copper_cup"], mats["cnc_cutaway_steel"]], parent=parent)

    bm_v = bmesh.new()
    for orig, dvec in C.vent_port_poses():
        m_pos = Matrix.Translation(orig) @ Vector(dvec).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r_i, r_o, dz, ns = 0.00062, 0.00142, 0.0011, 16
        rings_v = [[bm_v.verts.new(m_pos @ Vector((r * math.cos(2 * math.pi * k / ns), r * math.sin(2 * math.pi * k / ns), z))) for k in range(ns)] for r, z in ((r_i, -dz), (r_o, -dz), (r_o, dz), (r_i, dz))]
        for k in range(ns):
            nk = (k + 1) % ns
            for j in range(4):
                nj = (j + 1) % 4
                bm_v.faces.new((rings_v[j][k], rings_v[j][nk], rings_v[nj][nk], rings_v[nj][k]))
    bmesh.ops.recalc_face_normals(bm_v, faces=list(bm_v.faces))
    vents_obj = _make_mesh(col, "M406_VentPorts_6x", bm_v, [mats["pulse_emit_amber"]], parent=parent)

    bm_pr = bmesh.new()
    rot_y = Matrix.Rotation(math.radians(90.0), 4, "Y")
    bmesh.ops.create_cone(bm_pr, cap_ends=True, segments=24, radius1=0.0038, radius2=0.0038, depth=0.0042, matrix=Matrix.Translation((0.0021, 0.0, 0.0)) @ rot_y)
    primer_obj = _make_mesh(col, "M406_Brass_Primer", bm_pr, [mats["brass_mechanism"]], parent=parent)

    bm_dk = bmesh.new()
    bmesh.ops.create_cone(bm_dk, cap_ends=True, segments=28, radius1=0.0057, radius2=0.0057, depth=0.0006, matrix=Matrix.Translation((0.0246, 0.0, 0.0)) @ rot_y)
    disk_obj = _make_mesh(col, "M406_Copper_RuptureDisk", bm_dk, [mats["copper_cup"]], parent=parent)

    for obj in (case_obj, case_xray, cup_obj, vents_obj, primer_obj, disk_obj):
        SA.keyframe_visibility(obj, BREECH_CUT_WINS, total_frames=C.TOTAL_FRAMES)

    for f in (1, C.EV["vent_gas_bleed"] - 20, C.EV["vent_gas_bleed"], C.EV["vent_gas_bleed"] + 16, C.TOTAL_FRAMES):
        ro = C.high_pressure_cup_state(float(f))["rupture_disk_open"]
        disk_obj.scale = (1.0, max(0.05, 1.0 - 0.92 * ro), max(0.05, 1.0 - 0.92 * ro))
        disk_obj.location = Vector((0.0006 * ro, 0.0, 0.0))
        disk_obj.keyframe_insert("scale", frame=f); disk_obj.keyframe_insert("location", frame=f)

    # Blazing orange-gold 35k PSI copper cup -> electric cyan-amber vent ports & low-pressure aluminum expansion chamber
    _set_mat_node_val(mats["copper_cup"], "Cup_Heat_Glow", [
        (1, 0.0), (C.EV["firing_pin_ignite"], 0.65), (210, 2.25), (C.EV["high_pressure_spike"], 3.80),
        (420, 3.45), (520, 2.55), (C.EV["low_chamber_fill"], 1.15), (C.EV["low_pressure_3000"], 0.55), (C.EV["cutaway_close"], 0.0),
    ])
    _set_mat_node_val(mats["aluminum_casing"], "LP_Chamber_Glow", [
        (1, 0.0), (508, 0.0), (540, 0.42), (C.EV["low_chamber_fill"], 0.82), (C.EV["low_pressure_3000"], 0.92), (845, 0.52), (C.EV["cutaway_close"], 0.0),
    ])
    _set_mat_node_val(mats["pulse_emit_amber"], "Pulse_Emit", [
        (1, 0.0), (C.EV["vent_gas_bleed"] - 20, 0.0), (C.EV["vent_gas_bleed"] + 12, 3.85),
        (C.EV["low_chamber_fill"], 3.20), (C.EV["low_pressure_3000"], 1.95), (C.EV["cutaway_close"], 0.0),
    ])
    return {"case": case_obj, "case_xray": case_xray, "cup": cup_obj, "vents": vents_obj, "primer": primer_obj, "disk": disk_obj}


def _import_intact_m406(col: Any, mats: dict[str, Any], name: str, parent: Any, local_x_shift: float) -> Any:
    root = cc0.import_3d_asset(ASSETS_DIR / "m406_40mm_grenade.glb", root_name=name, collection=col, ground_z0=False)
    root.parent, root.rotation_euler, root.location = parent, Euler((0.0, 0.0, math.radians(90.0)), "XYZ"), Vector((local_x_shift, 0.0, 0.0))
    slot_map = {"M406_Aluminum_Case": mats["aluminum_casing"], "M406_Olive_Body": mats["olive_grenade_body"], "M406_Gold_Ogive": mats["gold_ogive_nose"]}
    stack = [root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type == "MESH" and cur.data is not None:
            for idx, m in enumerate(cur.data.materials):
                if m is not None and m.name in slot_map:
                    cur.data.materials[idx] = slot_map[m.name]
    return root


def _build_warhead_cutaway_and_fuze(col: Any, mats: dict[str, Any], flight_root: Any) -> dict[str, Any]:
    """40mm M406 cutaway warhead + Front Transparent X-Ray Ogive/Body Glass + glowing spin-arming weights & outward arrows."""
    bm_ob = bmesh.new()
    ob_out = [(-0.024, 0.0178), (-0.0214, 0.0178), (-0.0208, 0.0193), (0.002, 0.0193), (0.006, 0.0189)]
    ob_in = [(-0.024, 0.0156), (-0.0214, 0.0156), (-0.0208, 0.0158), (0.002, 0.0158), (0.006, 0.0158)]
    _build_lathe_arc(bm_ob, ob_out, ob_in, -102.0, 102.0, 44, m_out=0, m_in=1, m_cut=1)
    olive_cut = _make_mesh(col, "M406_Warhead_OliveCutaway", bm_ob, [mats["olive_grenade_body"], mats["cnc_cutaway_steel"]], parent=flight_root)

    bm_og = bmesh.new()
    og_out = [(0.006, 0.0189), (0.016, 0.0176), (0.026, 0.0138), (0.034, 0.0078), (0.0385, 0.0018)]
    og_in = [(0.006, 0.0158), (0.016, 0.0144), (0.026, 0.0108), (0.033, 0.0052), (0.0360, 0.0014)]
    _build_lathe_arc(bm_og, og_out, og_in, -102.0, 102.0, 44, m_out=0, m_in=1, m_cut=1)
    ogive_cut = _make_mesh(col, "M406_Warhead_GoldOgiveCutaway", bm_og, [mats["gold_ogive_nose"], mats["cnc_cutaway_steel"]], parent=flight_root)

    # Crystal-clear front -Y Fresnel Transparent X-Ray Warhead Shell (deg 105..255 -> 0 BVH overlap!)
    bm_wx = bmesh.new()
    _build_lathe_arc(bm_wx, ob_out + og_out[1:], ob_in + og_in[1:], 105.0, 255.0, 32, m_out=0, m_in=0, m_cut=0)
    warhead_xray = _make_mesh(col, "M406_XRay_WarheadGlass", bm_wx, [mats["xray_glass"]], parent=flight_root)

    bm_cb = bmesh.new()
    cb_out = [(-0.020, 0.0154), (-0.002, 0.0154), (0.0015, 0.0135)]
    cb_in = [(-0.018, 0.0038), (-0.002, 0.0038), (0.0015, 0.0038)]
    _build_lathe_arc(bm_cb, cb_out, cb_in, -98.0, 98.0, 32, m_out=0, m_in=0, m_cut=0)
    comp_b = _make_mesh(col, "M406_CompB_Fill", bm_cb, [mats["comp_b_fill"]], parent=flight_root, smooth=False)

    spin_band_root = bpy.data.objects.new("M406_SpinBand_Root", None)
    spin_band_root.parent = flight_root
    col.objects.link(spin_band_root)
    bm_sb, rot_y = bmesh.new(), Matrix.Rotation(math.radians(90.0), 4, "Y")
    bmesh.ops.create_cone(bm_sb, cap_ends=False, segments=36, radius1=0.01925, radius2=0.01925, depth=0.0075, matrix=Matrix.Translation((-0.015, 0.0, 0.0)) @ rot_y)
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        bmesh.ops.create_cube(bm_sb, size=1.0, matrix=Matrix.Translation((-0.015, 0.01926 * math.cos(a), 0.01926 * math.sin(a))) @ Matrix.Rotation(a, 4, "X") @ Matrix.Diagonal((0.0072, 0.00036, 0.0011, 1.0)))
    spin_band = _make_mesh(col, "M406_Copper_RotatingBand", bm_sb, [mats["copper_cup"]], parent=spin_band_root)

    fx = 0.0085
    bm_bp = bmesh.new()
    bmesh.ops.create_cube(bm_bp, size=1.0, matrix=Matrix.Translation((fx + 0.0006, 0.0046, 0.0)) @ Matrix.Diagonal((0.0124, 0.0012, 0.0244, 1.0)))
    fuze_backplate = _make_mesh(col, "M406_Fuze_Backplate", bm_bp, [mats["fuze_backplate"]], parent=flight_root, smooth=False)

    bm_gr = bmesh.new()
    for dx_r in (-0.0022, 0.0022):
        bmesh.ops.create_cone(bm_gr, cap_ends=True, segments=12, radius1=0.00042, radius2=0.00042, depth=0.0255, matrix=Matrix.Translation((fx + dx_r, 0.0024, 0.0)))
    bmesh.ops.create_cone(bm_gr, cap_ends=True, segments=16, radius1=0.0010, radius2=0.0003, depth=0.0078, matrix=Matrix.Translation((fx + 0.0102, 0.0, 0.0)) @ Matrix.Rotation(math.radians(-90.0), 4, "Y"))
    guide_rails = _make_mesh(col, "M406_Fuze_GuideRails", bm_gr, [mats["spring_steel"]], parent=flight_root)

    rotor_piv = bpy.data.objects.new("M406_Detonator_RotorPivot", None)
    rotor_piv.location, rotor_piv.parent = Vector((fx, 0.0, 0.0)), flight_root
    col.objects.link(rotor_piv)
    bm_rt = bmesh.new()
    bmesh.ops.create_cone(bm_rt, cap_ends=True, segments=28, radius1=0.00355, radius2=0.00355, depth=0.0040, matrix=Matrix.Rotation(math.radians(90.0), 4, "X"))
    bmesh.ops.bevel(bm_rt, geom=list(bm_rt.edges), offset=0.00032, segments=2, affect="EDGES")
    rotor_obj = _make_mesh(col, "M406_Detonator_Rotor", bm_rt, [mats["brass_mechanism"]], parent=rotor_piv)

    bm_det = bmesh.new()
    bmesh.ops.create_cone(bm_det, cap_ends=True, segments=18, radius1=0.00118, radius2=0.00118, depth=0.0042, matrix=Matrix.Translation((0.0, -0.0021, 0.0)))
    for f in bm_det.faces:
        f.material_index = 0
    for sz_c in (-0.00275, 0.00275):
        for v in bmesh.ops.create_cone(bm_det, cap_ends=True, segments=16, radius1=0.00110, radius2=0.00110, depth=0.0010, matrix=Matrix.Translation((0.0, -0.0022, sz_c)))["verts"]:
            for fc in v.link_faces:
                fc.material_index = 1
    for dx_ch in (-0.00148, 0.00148):
        for v in bmesh.ops.create_cube(bm_det, size=1.0, matrix=Matrix.Translation((dx_ch, -0.00205, 0.0)) @ Matrix.Diagonal((0.00046, 0.00055, 0.0060, 1.0)))["verts"]:
            for fc in v.link_faces:
                fc.material_index = 2
    det_core = _make_mesh(col, "M406_Detonator_CoreGlow", bm_det, [mats["rotor_primer_red"], mats["pulse_emit_cyan"], mats["obsidian_liner"]], parent=rotor_piv)

    weights, springs, arrows = [], [], []
    for tag, sign_z in (("Top", 1.0), ("Bot", -1.0)):
        bm_w = bmesh.new()
        bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Diagonal((0.0056, 0.0036, 0.0028, 1.0)))
        bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((0.0, -0.0010, 0.0)) @ Matrix.Diagonal((0.0032, 0.0022, 0.0018, 1.0)))
        bmesh.ops.bevel(bm_w, geom=list(bm_w.edges), offset=0.0004, segments=2, affect="EDGES")
        weights.append((_make_mesh(col, f"M406_SafetyWeight_{tag}", bm_w, [mats["brass_mechanism"]], parent=flight_root), sign_z))
        springs.append((_make_mesh(col, f"M406_SafetySpring_{tag}", _build_helix_z_bm(), [mats["spring_steel"]], parent=flight_root), sign_z))
        arr = _make_mesh(col, f"VFX_SpinOutwardArrow_{tag}", _build_outward_arrow_bm(sign_z), [mats["flow_arrow_amber_cyan"]], parent=flight_root)
        SA.keyframe_visibility(arr, ((C.EV["safety_weights_fling"] - 4, 1452),), total_frames=C.TOTAL_FRAMES)
        arrows.append((arr, sign_z))

    ld_f = bpy.data.lights.new("Light_Fuze_MicroFill", type="AREA")
    ld_f.color, ld_f.size, ld_f.energy = (1.0, 0.96, 0.90), 0.045, 0.0
    fuze_light = bpy.data.objects.new("Light_Fuze_MicroFill", ld_f)
    # Off-axis 42deg key lights gold weights/springs cleanly while specular bounce misses flat -Y dark charcoal backplate
    fl_pos = Vector((fx - 0.032, -0.060, 0.052))
    fuze_light.location, fuze_light.parent = fl_pos, flight_root
    fuze_light.rotation_euler = (Vector((fx, 0.0, 0.0)) - fl_pos).to_track_quat("-Z", "Y").to_euler()
    fuze_light.visible_camera = False
    col.objects.link(fuze_light)
    for f_l, e_l in ((1, 0.0), (1260, 0.0), (1262, 0.36), (1448, 0.36), (1467, 0.0), (C.TOTAL_FRAMES, 0.0)):
        ld_f.energy = e_l; ld_f.keyframe_insert("energy", frame=f_l)

    cut_parts = [olive_cut, ogive_cut, warhead_xray, comp_b, spin_band, fuze_backplate, guide_rails, rotor_obj, det_core, *[w for w, _ in weights], *[s for s, _ in springs]]
    for obj in cut_parts:
        SA.keyframe_visibility(obj, WARHEAD_CUT_WINS, total_frames=C.TOTAL_FRAMES)

    arm_frames = sorted(set([1, 1260, 1298] + list(range(1300, 1425, 2)) + [1468, 1495, C.TOTAL_FRAMES]))
    for f in arm_frames:
        ast = C.safety_weights_arming_state(float(f))
        z_ctr = 0.0055 + ast["weight_offset_mm"] * (0.0060 / 6.2)
        sp_len, sp_mid = max(0.0005, (z_ctr - 0.0014) - 0.0038), 0.5 * (0.0038 + z_ctr - 0.0014)
        fling_u = C.clamp(ast["weight_offset_mm"] / 6.2, 0.0, 1.0)
        for w_obj, sz in weights:
            w_obj.location = Vector((fx, -0.0006, sz * z_ctr)); w_obj.keyframe_insert("location", frame=f)
        for sp_obj, sz in springs:
            sp_obj.location, sp_obj.scale = Vector((fx, -0.0004, sz * sp_mid)), (1.0, 1.0, sp_len / 0.0063)
            sp_obj.keyframe_insert("location", frame=f); sp_obj.keyframe_insert("scale", frame=f)
        for a_obj, sz in arrows:
            a_obj.location = Vector((fx + 0.0046, -0.0022, sz * (0.0042 + 0.0032 * fling_u)))
            a_obj.scale = (0.75 + 0.35 * fling_u, 0.75 + 0.35 * fling_u, 0.55 + 0.75 * fling_u)
            a_obj.keyframe_insert("location", frame=f); a_obj.keyframe_insert("scale", frame=f)
        rotor_piv.rotation_euler = Euler((0.0, math.radians(ast["rotor_deg"]), 0.0), "XYZ")
        rotor_piv.keyframe_insert("rotation_euler", frame=f)

    _set_mat_node_val(mats["brass_mechanism"], "Pulse_Emit", [(1, 0.0), (1260, 0.0), (1296, 0.55), (C.EV["safety_weights_fling"] + 10, 1.95), (C.EV["arming_click_15m"], 2.65), (1440, 1.25), (1467, 0.0)])
    _set_mat_node_val(mats["pulse_emit_cyan"], "Pulse_Emit", [(1, 0.0), (C.EV["arming_click_15m"] - 8, 0.0), (C.EV["arming_click_15m"] + 4, 3.6), (1450, 1.8), (1468, 0.0)])
    _set_mat_node_val(mats["comp_b_fill"], "Pulse_Emit", [(1, 0.0), (1400, 0.0), (1435, 0.65), (1467, 0.0)])
    return {
        "cut_parts": cut_parts, "olive_cut": olive_cut, "ogive_cut": ogive_cut, "warhead_xray": warhead_xray,
        "spin_band": spin_band, "spin_band_root": spin_band_root, "rotor_piv": rotor_piv, "rotor": rotor_obj,
        "det_core": det_core, "weights": [w for w, _ in weights], "springs": [s for s, _ in springs], "fuze_light": fuze_light,
    }


def build_hero_grenade(col: Any, mats: dict[str, Any], recoil_root: Any, local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    breech_case = _build_breech_high_low_case(col, mats, recoil_root)

    flight_root = bpy.data.objects.new("Grenade_Flight_Root", None)
    flight_root.empty_display_type, flight_root.empty_display_size = "PLAIN_AXES", 0.05
    flight_root.location = Vector((0.068, 0.0, 1.42))
    col.objects.link(flight_root)
    if local_roots is not None:
        local_roots["grenade"] = flight_root

    intact_glb = _import_intact_m406(col, mats, "M406_Intact_LaunchGLB", flight_root, local_x_shift=-0.0155)
    for obj in [intact_glb] + list(intact_glb.children_recursive):
        SA.keyframe_visibility(obj, INTACT_LAUNCH_WINS, total_frames=C.TOTAL_FRAMES)

    warhead = _build_warhead_cutaway_and_fuze(col, mats, flight_root)

    flt_frames = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, hard_cut_pre_frames=(*C.HARD_CUT_PRE_FRAMES, 1050), base_step=4, dense_windows=((518, 870), (932, 1052), (1055, 1262), (1261, 1472)))
    for f in flt_frames:
        if f <= 1494:
            st = C.grenade_flight_spin_state(float(f))
            rx = C.recoil_and_launch_state(float(f))["recoil_x_m"] if f < C.EV["thoomp_launch"] else 0.0
            px, py, pz = st["pos"]
            flight_root.location = Vector((px + rx, py, pz))
            flight_root.rotation_euler = Euler((0.0, math.radians(-st["pitch_deg"]), 0.0), "XYZ")
            warhead["spin_band_root"].rotation_euler = Euler((st["roll_rad"], 0.0, 0.0), "XYZ")
        else:
            flight_root.location, flight_root.rotation_euler = Vector((22.0, 0.0, 0.95)), Euler((0.0, 0.0, 0.0), "XYZ")
            warhead["spin_band_root"].rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        flight_root.keyframe_insert("location", frame=f); flight_root.keyframe_insert("rotation_euler", frame=f)
        warhead["spin_band_root"].keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp((flight_root, warhead["spin_band_root"]), interp="CONSTANT", frames=(*C.HARD_CUT_PRE_FRAMES, 1050))

    dud_root = bpy.data.objects.new("Grenade_Dud_5m_Root", None)
    dud_root.empty_display_type, dud_root.empty_display_size = "PLAIN_AXES", 0.05
    col.objects.link(dud_root)
    dud_glb = _import_intact_m406(col, {**mats, "aluminum_casing": mats["anodized_steel"], "gold_ogive_nose": mats.get("dud_scuffed_gold_ogive", mats["gold_ogive_nose"])}, "M406_Dud_5m_GLB", dud_root, local_x_shift=0.0)
    bpy.context.view_layer.update()
    inv_d = dud_root.matrix_world.inverted()
    d_max_x = max((inv_d @ o.matrix_world @ Vector(c)).x for o in dud_glb.children_recursive if o.type == "MESH" for c in o.bound_box)
    dud_glb.location.x = 0.0495 - d_max_x
    bm_db = bmesh.new()
    bmesh.ops.create_cone(bm_db, cap_ends=False, segments=36, radius1=0.02045, radius2=0.02045, depth=0.0078, matrix=Matrix.Translation((0.0035, 0.0, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
    dud_band = _make_mesh(col, "M406_Dud_CopperBand", bm_db, [mats["copper_cup"]], parent=dud_root)
    for obj in [dud_root, dud_glb, dud_band] + list(dud_glb.children_recursive):
        SA.keyframe_visibility(obj, ((1495, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    for f in sorted(set([1, 1494] + list(range(1495, C.TOTAL_FRAMES + 1, 2)) + [C.EV["plywood_bonk_dud"], C.TOTAL_FRAMES])):
        dg = C.close_range_dud_and_sandbag_state(float(f))["dud_grenade"]
        dud_root.location, dud_root.rotation_euler = Vector(dg["pos"]), Euler((dg["roll_rad"], math.radians(-dg["pitch_deg"]), math.radians(dg.get("yaw_deg", 0.0))), "XYZ")
        dud_root.keyframe_insert("location", frame=f); dud_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(dud_root, interp="CONSTANT", frames=(1494,))
    return {"breech_case": breech_case, "flight_root": flight_root, "intact_glb": intact_glb, "warhead": warhead, "dud_root": dud_root, "dud_glb": dud_glb}
