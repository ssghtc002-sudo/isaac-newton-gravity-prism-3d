"""hero_smoke_vfx.py — Local-Space Fuse Sparks, Cool 485C Ember Wave, Dye Sublimation, 4-Port Vents & Emerald Smoke Wall (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import smoke_contract as C
import studio_animation as SA

VEC3 = tuple[float, float, float]


def _key_val(mat: Any, node_name: str, pairs: list[tuple[int, float]]) -> None:
    n = mat.node_tree.nodes.get(node_name) if (mat and mat.use_nodes and mat.node_tree) else None
    if n is None:
        return
    sock = n.outputs[0]
    for f, v in pairs:
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=int(f))


def _mesh_from_bm(col: Any, name: str, bm: Any, mat: Any, smooth: bool = True, parent: Any = None, loc: VEC3 = (0.0, 0.0, 0.0)) -> Any:
    me = bpy.data.meshes.new(name)
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.rotation_mode, obj.location = "XYZ", Vector(loc)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_point_light(col: Any, name: str, loc: VEC3, color: VEC3, soft_r: float, parent: Any) -> tuple[Any, Any]:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = color, soft_r, 0.0
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_mode, obj.parent, obj.location = "XYZ", parent, Vector(loc)
    col.objects.link(obj)
    return obj, ld


def _open_lathe_plume_bm(
    segs: int, rings_n: int, h: float, r_base: float, r_top: float,
    bulge: float = 0.0, ripple: float = 0.14, phase: float = 0.0,
) -> Any:
    """Build smooth open-ended turbulent lathe plume/veil mesh (ZERO solid caps, smooth feathered silhouette)."""
    bm = bmesh.new()
    rows = []
    for iz in range(rings_n + 1):
        u = iz / float(rings_n)
        z = u * h
        r0 = C.lerp(r_base, r_top, u) + bulge * math.sin(math.pi * u)
        row = []
        for ia in range(segs):
            a = 2.0 * math.pi * (ia / float(segs))
            w = 1.0 + ripple * (math.sin(3.0 * a + u * 6.5 + phase) * 0.6 + math.cos(5.0 * a - u * 9.0 + phase * 1.3) * 0.4)
            r = max(0.0005, r0 * w)
            swirl_x = 0.12 * r0 * math.sin(u * 4.5 + phase)
            swirl_y = 0.12 * r0 * math.cos(u * 4.0 + phase * 0.8)
            row.append(bm.verts.new((swirl_x + r * math.cos(a), swirl_y + r * math.sin(a), z)))
        rows.append(row)
    for iz in range(rings_n):
        for ia in range(segs):
            ia2 = (ia + 1) % segs
            bm.faces.new((rows[iz][ia], rows[iz][ia2], rows[iz + 1][ia2], rows[iz + 1][ia]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _build_fuse_sparks_and_column(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Beat 1C primer spark spray + downward-burning slow pyrotechnic delay fuse column (`Z=0.126->0.098m`)."""
    # 1. Delay Fuse Pyrotechnic Column inside cutaway tube
    bm_col = bmesh.new()
    bmesh.ops.create_cone(
        bm_col, cap_ends=True, cap_tris=False, segments=32, radius1=0.0036, radius2=0.0036,
        depth=(C.DELAY_FUSE_Z[1] - C.DELAY_FUSE_Z[0]),
        matrix=Matrix.Translation((0.0, 0.0, 0.5 * (C.DELAY_FUSE_Z[0] + C.DELAY_FUSE_Z[1]))),
    )
    fuse_col = _mesh_from_bm(col, "VFX_Delay_Fuse_Column", bm_col, mats.get("delay_fuse_ember_column"), True, root)
    SA.keyframe_visibility(fuse_col, [(201, 1263)], C.TOTAL_FRAMES)

    prog_pairs, glow_pairs = [(1, 0.0), (252, 0.0)], [(1, 0.0), (252, 0.0)]
    for f in sorted(set(list(range(254, 455, 8)) + [C.EV["fuse_sizzle"], 270, 340, 395, 420, 450, 510])):
        st = C.smoke_mechanism_state(float(f))
        fp = st["fuse_burn_progress"]
        prog_pairs.append((f, fp))
        glow_pairs.append((f, 8.5 * C.smoothstep(252.0, 264.0, float(f)) * (1.0 - 0.82 * C.smoothstep(410.0, 465.0, float(f)))))
    _key_val(mats.get("delay_fuse_ember_column"), "Fuse_Progress", prog_pairs)
    _key_val(mats.get("delay_fuse_ember_column"), "Fuse_Glow_Strength", glow_pairs)

    # 2. Fine Tapered Molten Amber-Gold Spark Streaks (ZERO blunt white bars!)
    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=2, radius=0.0014)
    for k in range(24):
        az = k * (2.0 * math.pi / 24.0) + 0.14
        el = -0.32 + 0.92 * ((k % 5) / 4.0)
        d = Vector((math.cos(az) * math.cos(el), -abs(math.sin(az)) * 0.65 - 0.28, math.sin(el))).normalized()
        ln = 0.014 + 0.018 * ((k * 7) % 5) / 4.0
        mr = d.to_track_quat("Z", "X").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_sp, cap_ends=True, cap_tris=False, segments=6, radius1=0.00024, radius2=0.00002, depth=ln, matrix=Matrix.Translation(d * (0.002 + 0.5 * ln)) @ mr)
    sparks = _mesh_from_bm(col, "VFX_Delay_Fuse_Sparks", bm_sp, mats.get("delay_fuse_sparks"), True, root, (0.0, -0.004, C.PRIMER_POS[2]))
    sp_l, sp_ld = _make_point_light(col, "Light_Smoke_Fuse_Spark", (0.0, -0.014, C.PRIMER_POS[2]), (1.0, 0.42, 0.04), 0.010, root)

    sp_str = [(1, 0.0), (230, 0.0)]
    for f in sorted(set(list(range(232, 438, 4)) + [235, 255, 270, 320, 395, 425, 436])):
        u_hit = C.smoothstep(232.0, 240.0, float(f)) * (1.0 - C.smoothstep(405.0, 434.0, float(f)))
        fz = C.lerp(C.DELAY_FUSE_Z[1], C.DELAY_FUSE_Z[0], C.smoke_mechanism_state(float(f))["fuse_burn_progress"])
        pulse = 0.78 + 0.28 * abs(math.sin(f * 0.55))
        sc = (0.25 + 0.95 * u_hit) * pulse
        sparks.location, sparks.scale, sparks.rotation_euler = Vector((0.0, -0.0045, fz)), (sc, sc, sc), Euler((f * 0.24, f * 0.32, f * 0.19), "XYZ")
        sparks.keyframe_insert("location", frame=f); sparks.keyframe_insert("scale", frame=f); sparks.keyframe_insert("rotation_euler", frame=f)
        sp_l.location = Vector((0.0, -0.015, fz)); sp_l.keyframe_insert("location", frame=f)
        sp_ld.energy = 4.5 * u_hit * pulse; sp_ld.keyframe_insert("energy", frame=f)
        sp_str.append((f, 14.0 * u_hit * pulse))
    _key_val(mats.get("delay_fuse_sparks"), "Fuse_Spark_Strength", [*sp_str, (440, 0.0)])
    SA.keyframe_visibility(sparks, [(232, 436)], C.TOTAL_FRAMES)
    return {"fuse_col": fuse_col, "sparks": sparks, "spark_light": sp_l}


def _build_ember_wave_and_sublimation(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Beat 2A/2B gentle 485C flameless ember wave (0.50W tight r=0.008m light) + rising sublimating dye vapor wisps."""
    bm_ew = bmesh.new()
    segs, ring_o, ring_i = 36, [], []
    for k in range(segs + 1):
        a = C.lerp(math.radians(-10.0), math.radians(190.0), k / float(segs))
        ca, sa, dz = math.cos(a), math.sin(a), 0.0014 * math.sin(a * 5.0)
        ring_o.append(bm_ew.verts.new((0.0274 * ca, 0.0274 * sa, dz)))
        ring_i.append(bm_ew.verts.new((0.0072 * ca, 0.0072 * sa, dz + 0.0008)))
    for k in range(segs):
        bm_ew.faces.new((ring_i[k], ring_o[k], ring_o[k + 1], ring_i[k + 1]))
    bmesh.ops.recalc_face_normals(bm_ew, faces=list(bm_ew.faces))
    ember_wave = _mesh_from_bm(col, "VFX_Chem_Ember_Wave", bm_ew, mats.get("chem_ember_wave"), True, root, (0.0, -0.002, 0.086))
    em_l, em_ld = _make_point_light(col, "Light_Smoke_Chem_Ember", (0.0, -0.022, 0.080), (1.0, 0.34, 0.01), 0.008, root)

    ew_str, ew_ph = [(1, 0.0), (468, 0.0)], [(468, 0.0)]
    for f in sorted(set(list(range(472, 1262, 10)) + [C.EV["chem_burn_start"], 510, 688, 738, 948, 1146, 1260])):
        u_burn = C.smoothstep(float(C.EV["chem_burn_start"]), 1235.0, float(f))
        wz = C.lerp(0.087, 0.023, u_burn)
        glow = C.smoke_mechanism_state(float(f))["chem_ember_glow"] * (1.0 - C.smoothstep(1235.0, 1262.0, float(f)))
        ember_wave.location = Vector((0.0, -0.002, wz)); ember_wave.keyframe_insert("location", frame=f)
        em_l.location = Vector((0.0, -0.022, wz)); em_l.keyframe_insert("location", frame=f)
        em_ld.energy = 0.50 * glow; em_ld.keyframe_insert("energy", frame=f)
        ew_str.append((f, 4.2 * glow)); ew_ph.append((f, -0.022 * (f - 468)))
    _key_val(mats.get("chem_ember_wave"), "Ember_Wave_Strength", [*ew_str, (1264, 0.0)])
    _key_val(mats.get("chem_ember_wave"), "Ember_Wave_Phase", ew_ph)
    SA.keyframe_visibility(ember_wave, [(470, 1262)], C.TOTAL_FRAMES)

    bm_vap = bmesh.new()
    for idx, (ox, oy, oz, hh, r0, r1, ph) in enumerate(((0.0, 0.0, 0.030, 0.078, 0.0028, 0.0058, 0.0), (0.0, 0.0, 0.088, 0.023, 0.0055, 0.0210, 1.8), (-0.011, 0.0, 0.095, 0.017, 0.0038, 0.0092, 3.1), (0.011, 0.0, 0.095, 0.017, 0.0038, 0.0092, 4.6))):
        sub = _open_lathe_plume_bm(24, 14, hh, r0, r1, bulge=0.0014, ripple=0.14, phase=ph)
        bmesh.ops.translate(sub, verts=list(sub.verts), vec=Vector((ox, oy, oz)))
        me_tmp = bpy.data.meshes.new(f"_tmp_v_{idx}")
        sub.to_mesh(me_tmp); sub.free(); bm_vap.from_mesh(me_tmp); bpy.data.meshes.remove(me_tmp)
    vapor = _mesh_from_bm(col, "VFX_Sublimating_Vapor", bm_vap, mats.get("sublimating_dye_vapor"), True, root)

    v_op, v_gl, v_ph = [(1, 0.0), (668, 0.0)], [(1, 0.0), (668, 0.0)], [(668, 0.0)]
    for f in sorted(set(list(range(672, 1262, 10)) + [C.EV["dye_sublimate"], 738, 855, 912, 948, 1260])):
        s = C.smoke_mechanism_state(float(f))["dye_sublimation"] * (1.0 - C.smoothstep(1238.0, 1262.0, float(f)))
        vapor.scale = (0.78 + 0.24 * s, 0.78 + 0.24 * s, 0.50 + 0.54 * s); vapor.keyframe_insert("scale", frame=f)
        v_op.append((f, 0.28 * s)); v_gl.append((f, 0.72 * s)); v_ph.append((f, -0.105 * (f - 668)))
    _key_val(mats.get("sublimating_dye_vapor"), "Subl_Vapor_Opacity", [*v_op, (1264, 0.0)])
    _key_val(mats.get("sublimating_dye_vapor"), "Subl_Vapor_Glow", [*v_gl, (1264, 0.0)])
    _key_val(mats.get("sublimating_dye_vapor"), "Subl_Vapor_Phase", v_ph)
    SA.keyframe_visibility(vapor, [(668, 1262)], C.TOTAL_FRAMES)
    return {"ember_wave": ember_wave, "ember_light": em_l, "vapor": vapor}


def _build_condensed_dye_specks_burst(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Beat 3B real 3D microscopic condensed emerald dye dust specks (260 sunlit crystals bursting f=1058..1240)."""
    bm, n_specks, v_spans = bmesh.new(), 260, []
    ga = 2.399963229728653
    for i in range(n_specks):
        u = (i + 0.5) / float(n_specks)
        ang = i * ga
        rad = 0.00050 + 0.00075 * ((i * 37) % 19) / 18.0
        p0 = Vector(((0.006 + 0.017 * math.sqrt(u)) * math.cos(ang), (0.006 + 0.017 * math.sqrt(u)) * math.sin(ang), 0.146 + 0.042 * ((i * 13) % 23) / 22.0))
        ang1 = ang + 1.35 + 0.85 * ((i % 7) / 6.0)
        r1 = 0.012 + 0.056 * (u ** 0.72)
        p1 = Vector((r1 * math.cos(ang1), r1 * math.sin(ang1), 0.162 + 0.102 * ((i * 17) % 29) / 28.0))
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad, matrix=Matrix.Translation(p0))
        vs = ret["verts"]
        for v in vs:
            v.co = p0 + Vector(((v.co.x - p0.x) * 1.25, (v.co.y - p0.y) * 0.88, (v.co.z - p0.z) * 1.15))
        v_spans.append((len(vs), p1 - p0))
    specks = _mesh_from_bm(col, "VFX_Condensed_Dye_Specks", bm, mats.get("condensed_dye_specks"), False, root)
    specks.shape_key_add(name="Basis", from_mix=False)
    sk_burst = specks.shape_key_add(name="Burst", from_mix=False)
    vi = 0
    for cnt, delta in v_spans:
        for _ in range(cnt):
            sk_burst.data[vi].co = specks.data.vertices[vi].co + delta
            vi += 1
    sp_gl = [(1, 0.0), (1054, 0.0)]
    for f in sorted(set(list(range(1056, 1246, 6)) + [1058, 1118, 1146, 1210, 1242])):
        ub = C.smoothstep(1056.0, 1188.0, float(f))
        fade = C.smoothstep(1056.0, 1086.0, float(f)) * (1.0 - C.smoothstep(1218.0, 1244.0, float(f)))
        sk_burst.value = C.clamp(ub, 0.0, 1.0); sk_burst.keyframe_insert("value", frame=f)
        specks.rotation_euler = Euler((0.0, 0.0, 0.016 * (f - 1056)), "XYZ"); specks.keyframe_insert("rotation_euler", frame=f)
        sp_gl.append((f, 0.96 * fade))
    _key_val(mats.get("condensed_dye_specks"), "Dye_Speck_Glow", [*sp_gl, (1248, 0.0)])
    SA.keyframe_visibility(specks, [(1056, 1244)], C.TOTAL_FRAMES)
    return specks


def _build_vent_jets_and_condensation(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Beat 3A collimated 4-port jets (f=912..1020) -> Beat 3B delayed condense cloud (f=1015+) & 3D dye specks burst."""
    jets = []
    for idx, (vx, vy, vz) in enumerate(C.VENT_PORTS):
        bm_j = _open_lathe_plume_bm(28, 22, 0.22, 0.0040, 0.0165, bulge=0.0045, ripple=0.14, phase=idx * 1.57)
        jet = _mesh_from_bm(col, f"VFX_Vent_Jet_{idx}", bm_j, mats.get("vent_jet_plume"), True, root, (vx, vy, vz + 0.0018))
        jet.rotation_euler = Euler((math.radians(-6.5 if vy > 0 else 6.5), math.radians(6.5 if vx > 0 else -6.5), idx * 0.75), "XYZ")
        for f in sorted(set(list(range(908, 1300, 12)) + [908, 912, 918, 948, 1020, 1058, 1146, 1266, 1296])):
            jp = C.smoke_mechanism_state(float(f))["vent_jet_power"]
            w_exp = 0.72 + 0.56 * C.smoothstep(1015.0, 1145.0, float(f))
            jet.scale = (w_exp * (0.42 + 0.68 * jp), w_exp * (0.42 + 0.68 * jp), max(0.05, jp))
            jet.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(jet, [(910, 1296)], C.TOTAL_FRAMES)
        jets.append(jet)

    j_op, j_ph = [(1, 0.0), (910, 0.0)], [(910, 0.0)]
    for f in sorted(set(list(range(911, 1300, 12)) + [912, 922, 948, 1020, 1146, 1265, 1296])):
        jp = C.smoke_mechanism_state(float(f))["vent_jet_power"] * (1.0 - C.smoothstep(1262.0, 1296.0, float(f)))
        j_op.append((f, 0.96 * C.clamp(jp, 0.0, 1.0))); j_ph.append((f, -0.24 * (f - 910)))
    _key_val(mats.get("vent_jet_plume"), "Vent_Jet_Opacity", [*j_op, (1300, 0.0)])
    _key_val(mats.get("vent_jet_plume"), "Vent_Jet_Phase", j_ph)

    # 2. Delayed Emerald Condensation Lobes (start f=1015 so f=948 shows 4 crisp distinct jets & ruptured foil ports!)
    base_wall = mats.get("emerald_smoke_wall_core")
    cond_mat = base_wall.copy() if base_wall is not None else mats.get("cool_air_condense_boundary")
    if cond_mat is not None and base_wall is not None:
        cond_mat.name = "Mat_Smoke_Macro_Condense_Cloud"
        gf = cond_mat.node_tree.nodes.get("Ground_Feather_Enable")
        if gf is not None:
            gf.outputs[0].default_value = 0.0
    cloud_specs: tuple[tuple[VEC3, VEC3, VEC3, float, float], ...] = (
        ((-0.020,  0.016, 0.162), (-0.036,  0.022, 0.200), (0.038, 0.034, 0.042), 0.00, 1.1),
        (( 0.020,  0.016, 0.162), ( 0.038,  0.022, 0.204), (0.040, 0.036, 0.044), 0.05, 2.3),
        ((-0.016, -0.008, 0.168), (-0.026, -0.006, 0.218), (0.038, 0.034, 0.044), 0.10, 3.7),
        (( 0.018, -0.008, 0.168), ( 0.030, -0.004, 0.222), (0.042, 0.036, 0.046), 0.15, 4.9),
        (( 0.000,  0.014, 0.180), ( 0.004,  0.020, 0.242), (0.054, 0.044, 0.052), 0.22, 6.2),
        (( 0.010,  0.024, 0.192), ( 0.022,  0.032, 0.256), (0.060, 0.048, 0.056), 0.28, 7.5),
    )
    cond_clouds = []
    for ci, (p0, p1, msc, du, seed) in enumerate(cloud_specs):
        cobj = _mesh_from_bm(col, f"VFX_Condense_Cloud_{ci}", _cauliflower_lobe_bm(3, seed), cond_mat, True, root, p0)
        for f in sorted(set(list(range(1012, 1300, 12)) + [1014, 1015, 1034, 1058, 1118, 1146, 1265, 1296])):
            u_grow = C.smoothstep(1015.0 + du * 42.0, 1152.0 + du * 30.0, float(f))
            s_u = 0.08 + 0.92 * u_grow
            cobj.location, cobj.scale = Vector(C.lerp3(p0, p1, u_grow)), (msc[0] * s_u, msc[1] * s_u, msc[2] * s_u)
            cobj.rotation_euler = Euler((0.22 * u_grow * math.sin(seed), 0.20 * u_grow * math.cos(seed), 0.40 * u_grow), "XYZ")
            cobj.keyframe_insert("location", frame=f); cobj.keyframe_insert("scale", frame=f); cobj.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(cobj, [(1015, 1296)], C.TOTAL_FRAMES)
        cond_clouds.append(cobj)
    if cond_mat is not None and base_wall is not None:
        mc_op, mc_ph = [(1, 0.0), (1014, 0.0)], [(1014, 0.0)]
        for f in sorted(set(list(range(1015, 1300, 12)) + [1015, 1058, 1118, 1146, 1265, 1296])):
            u_c = C.smoothstep(1015.0, 1095.0, float(f)) * (1.0 - C.smoothstep(1262.0, 1296.0, float(f)))
            mc_op.append((f, 0.88 * u_c)); mc_ph.append((f, -0.048 * (f - 1014)))
        _key_val(cond_mat, "Smoke_Wall_Opacity", [*mc_op, (1300, 0.0)])
        _key_val(cond_mat, "Smoke_Wall_Phase", mc_ph)

    # 3. Cool-Air Condensation Boundary Veil + Real 3D Microscopic Condensed Dye Specks Burst
    veil = _mesh_from_bm(col, "VFX_Cool_Air_Condense_Veil", _open_lathe_plume_bm(36, 18, 0.092, 0.022, 0.056, bulge=0.012, ripple=0.20, phase=0.9), mats.get("cool_air_condense_boundary"), True, root, (0.0, 0.0, 0.148))
    v_op = [(1, 0.0), (1012, 0.0)]
    for f in sorted(set(list(range(1014, 1310, 14)) + [C.EV["cool_air_condense"], C.EV["dust_condense_burst"], 1146, 1265, 1300])):
        cd = C.smoothstep(1015.0, 1120.0, float(f)) * (1.0 - C.smoothstep(1262.0, 1296.0, float(f)))
        veil.scale, veil.rotation_euler = (0.65 + 0.52 * cd, 0.65 + 0.52 * cd, 0.65 + 0.48 * cd), Euler((0.0, 0.0, 0.014 * (f - 1012)), "XYZ")
        veil.keyframe_insert("scale", frame=f); veil.keyframe_insert("rotation_euler", frame=f)
        v_op.append((f, 0.68 * cd))
    _key_val(mats.get("cool_air_condense_boundary"), "Condense_Boundary_Opacity", [*v_op, (1305, 0.0)])
    SA.keyframe_visibility(veil, [(1014, 1300)], C.TOTAL_FRAMES)
    specks = _build_condensed_dye_specks_burst(col, mats, root)
    return {"vent_jets": jets, "condense_clouds": cond_clouds, "condense_veil": veil, "dye_specks": specks}


def _cauliflower_lobe_bm(subdiv: int, seed: float) -> Any:
    """High-subdivision soft-billowing cumulus plume lobe (ZERO sharp creases, ZERO Principled Volume)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        p = v.co
        d1 = 0.16 * math.sin(p.x * 2.8 + seed) * math.cos(p.y * 2.6 - seed * 0.7) * math.sin(p.z * 3.0 + seed * 1.1)
        d2 = 0.06 * math.cos(p.x * 5.6 - p.z * 5.2 + seed * 1.9) * math.sin(p.y * 5.4 + seed)
        d3 = 0.02 * math.sin((p.x + p.y - p.z) * 9.0 + seed * 2.4)
        v.co = p * (1.0 + d1 + d2 + d3)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _build_emerald_smoke_wall(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Beat 4 Payoff: 32-lobe anchored opaque rolling emerald smoke bank (4 vent-stem + 18 core wall + 10 wisp lobes)."""
    core_objs, wisp_objs = [], []
    for name, mode, p0, tpos, msc, delay_u, seed in C.SMOKE_WALL_SPECS:
        is_wisp = (mode == "wisp")
        mat = mats.get("emerald_smoke_wall_wisp" if is_wisp else "emerald_smoke_wall_core")
        obj = _mesh_from_bm(col, f"VFX_SmokeWall_{name}", _cauliflower_lobe_bm(4 if mode == "core" else 3, seed), mat, True, root, p0)
        for f in sorted(set(list(range(1258, C.TOTAL_FRAMES + 1, 12)) + [1258, 1266, 1275, 1314, 1383, 1476, C.TOTAL_FRAMES])):
            if mode == "stem":
                g = 0.62 + 0.38 * C.smoothstep(1260.0, 1460.0, float(f))
                obj.location = Vector(C.lerp3(p0, tpos, g))
                obj.scale = (msc[0] * g, msc[1] * g, msc[2] * g)
            else:
                g = C.clamp(0.24 + 0.76 * C.smoothstep(1258.0 + delay_u * 65.0, 1482.0, float(f)), 0.0, 1.0)
                breeze_x = (0.14 + 0.16 * tpos[2]) * g * g
                obj.location = Vector((C.lerp(p0[0], tpos[0], g) + breeze_x, C.lerp(p0[1], tpos[1], g), C.lerp(p0[2], tpos[2], g)))
                sc_u = 0.16 + 0.84 * g
                obj.scale = (msc[0] * sc_u, msc[1] * sc_u, msc[2] * sc_u)
            obj.rotation_euler = Euler((0.15 * g * math.sin(seed), 0.18 * g * math.cos(seed), 0.28 * g * (-1.0 if is_wisp else 1.0)), "XYZ")
            obj.keyframe_insert("location", frame=f); obj.keyframe_insert("scale", frame=f); obj.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(obj, [(1260, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        (wisp_objs if is_wisp else core_objs).append(obj)

    cw_op, cw_ph, ww_op, ww_ph = [(1, 0.0), (1258, 0.0)], [(1258, 0.0)], [(1, 0.0), (1258, 0.0)], [(1258, 0.0)]
    for f in sorted(set(list(range(1262, C.TOTAL_FRAMES + 1, 14)) + [1266, 1275, 1314, 1383, 1476, C.TOTAL_FRAMES])):
        u = C.smoothstep(1260.0, 1298.0, float(f))
        cw_op.append((f, 0.99 * u)); cw_ph.append((f, -0.020 * (f - 1258)))
        ww_op.append((f, 0.84 * u)); ww_ph.append((f, -0.026 * (f - 1258)))
    _key_val(mats.get("emerald_smoke_wall_core"), "Smoke_Wall_Opacity", cw_op)
    _key_val(mats.get("emerald_smoke_wall_core"), "Smoke_Wall_Phase", cw_ph)
    _key_val(mats.get("emerald_smoke_wall_wisp"), "Smoke_Wisp_Opacity", ww_op)
    _key_val(mats.get("emerald_smoke_wall_wisp"), "Smoke_Wisp_Phase", ww_ph)
    return {"wall_core": core_objs, "wall_wisp": wisp_objs}


def build_smoke_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble all local-space AgX VFX systems for Ep S2-29 `how-smoke-grenade-works`."""
    can_root = local_roots["canister"]
    fuse = _build_fuse_sparks_and_column(col, mats, can_root)
    chem = _build_ember_wave_and_sublimation(col, mats, can_root)
    vents = _build_vent_jets_and_condensation(col, mats, can_root)
    wall = _build_emerald_smoke_wall(col, mats, can_root)
    print("[Smoke_VFX] Built fuse sparks/col(8.5) + 0.50W ember + 4 collimated jets + 260 3D dye specks + 32-lobe opaque emerald wall.", flush=True)
    return {**fuse, **chem, **vents, **wall}
