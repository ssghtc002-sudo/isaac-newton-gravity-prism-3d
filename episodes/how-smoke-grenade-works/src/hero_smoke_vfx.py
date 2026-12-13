"""hero_smoke_vfx.py — Parabolic Motion-Blurred Sparks, Primer Bloom, Delay Column, Vapor & Volumetric Clouds (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_smoke_clouds as CLOUDS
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
    bm.to_mesh(me)
    bm.free()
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
    """Build smooth open-ended turbulent lathe vapor veil mesh for internal Beat 2B sublimation flue."""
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


def _add_parabolic_filament(
    bm: Any, v0: Vector, t_tail: float, t_head: float, r_mid: float, n_seg: int = 5, n_sides: int = 5,
) -> list[Any]:
    """Append one ultra-thin (`0.35-0.55mm`) curved parabolic incandescent spark filament along ballistic arc."""
    grav = Vector((0.0, 0.0, -9.8))
    rings, all_v = [], []
    for i in range(n_seg + 1):
        u = i / float(n_seg)
        t = C.lerp(t_tail, t_head, u)
        pos = v0 * t + grav * (0.5 * t * t)
        tang = (v0 + grav * t).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        b1 = tang.cross(up).normalized()
        b2 = tang.cross(b1).normalized()
        # Smooth needle taper at both tail & head (peak diameter 0.36-0.54 mm)
        rad = max(0.00003, r_mid * math.sin(math.pi * C.clamp(0.06 + 0.88 * u, 0.0, 1.0)))
        ring = []
        for s in range(n_sides):
            ang = 2.0 * math.pi * (s / float(n_sides))
            v = bm.verts.new(pos + (b1 * math.cos(ang) + b2 * math.sin(ang)) * rad)
            ring.append(v)
            all_v.append(v)
        rings.append(ring)
    for i in range(n_seg):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_sides):
            s2 = (s + 1) % n_sides
            bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))
    return all_v


def _build_ballistic_spark_wave(
    col: Any, name: str, mat: Any, root: Any, wave_idx: int, n_sparks: int,
    cycles: tuple[tuple[int, int], ...],
) -> Any:
    """Build one wave of ultra-thin curved parabolic spark streaks with ballistic outward shape-key motion blur."""
    bm, spans = bmesh.new(), []
    ga = 2.399963229728653
    for k in range(n_sparks):
        idx = wave_idx * 41 + k
        # Fan outward in front-3/4 hemisphere around open fuze cutaway (-Y / +/-X / +Z)
        az = -math.pi * 0.5 + C.lerp(-1.38, 1.38, ((idx * 17) % 31) / 30.0) + 0.14 * math.sin(idx * ga)
        el = C.lerp(-0.18, 1.18, ((idx * 13) % 23) / 22.0)
        spd = 0.65 + 1.35 * (((idx * 29) % 19) / 18.0)
        v0 = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * spd
        r_mid = 0.00017 + 0.00011 * ((idx * 7) % 11) / 10.0  # 0.34-0.56 mm diameter!
        dt_len = 0.0065 + 0.0055 * ((idx * 11) % 7) / 6.0
        t0 = 0.0012 + 0.0020 * ((idx % 5) / 4.0)
        t1 = 0.022 + 0.024 * (((idx * 5) % 9) / 8.0)

        verts = _add_parabolic_filament(bm, v0, t0, t0 + dt_len * 0.65, r_mid)
        # Target positions at end of ballistic flight (exact parabolic arc displacement for Cycles motion blur!)
        grav = Vector((0.0, 0.0, -9.8))
        p_start = v0 * t0 + grav * (0.5 * t0 * t0)
        p_end = v0 * t1 + grav * (0.5 * t1 * t1)
        spans.append((len(verts), p_end - p_start))

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = _mesh_from_bm(col, name, bm, mat, True, root, (0.0, -0.0028, C.PRIMER_POS[2] + 0.0005))
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_fly = obj.shape_key_add(name="Fly", from_mix=False)
    vi = 0
    for cnt, delta in spans:
        for _ in range(cnt):
            sk_fly.data[vi].co = obj.data.vertices[vi].co + delta
            vi += 1

    vis_wins: list[tuple[int, int]] = []
    for f0, f1 in cycles:
        vis_wins.append((f0, f1))
        for f in range(f0, f1 + 1):
            u = C.clamp((f - f0) / max(1.0, float(f1 - f0)), 0.0, 1.0)
            sk_fly.value = u
            sk_fly.keyframe_insert("value", frame=f)
            sc = C.smoothstep(0.0, 0.14, u) * (1.0 - 0.55 * C.smoothstep(0.74, 1.0, u))
            obj.scale = (max(0.05, sc), max(0.05, sc), max(0.05, sc))
            obj.keyframe_insert("scale", frame=f)
        # Constant reset between cycles so motion blur never smears backward!
        ad = obj.data.shape_keys.animation_data if (obj.data.shape_keys and obj.data.shape_keys.animation_data) else None
        if ad and ad.action:
            for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) == f1:
                        kp.interpolation = "CONSTANT"
    SA.keyframe_visibility(obj, vis_wins, C.TOTAL_FRAMES)
    return obj


def _build_fuse_sparks_and_column(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Beat 1C 54 parabolic motion-blurred spark streaks + primer flash bloom + ignition puff + delay column."""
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
    for f in sorted(set(list(range(254, 465, 8)) + [C.EV["fuse_sizzle"], 270, 340, 395, 420, 455, 510])):
        fp = C.smoke_mechanism_state(float(f))["fuse_burn_progress"]
        prog_pairs.append((f, fp))
        glow_pairs.append((f, 10.5 * C.smoothstep(252.0, 264.0, float(f)) * (1.0 - 0.78 * C.smoothstep(415.0, 470.0, float(f)))))
    _key_val(mats.get("delay_fuse_ember_column"), "Fuse_Progress", prog_pairs)
    _key_val(mats.get("delay_fuse_ember_column"), "Fuse_Glow_Strength", glow_pairs)

    # 2. Three staggered waves of 18 ultra-thin parabolic ballistic spark streaks (54 total glowing filaments!)
    sp_mat = mats.get("delay_fuse_sparks")
    w0 = _build_ballistic_spark_wave(col, "VFX_Delay_Fuse_Sparks_W0", sp_mat, root, 0, 18, ((234, 256), (262, 286), (296, 326), (344, 376)))
    w1 = _build_ballistic_spark_wave(col, "VFX_Delay_Fuse_Sparks_W1", sp_mat, root, 1, 18, ((246, 278), (284, 314), (324, 356), (368, 400)))
    w2 = _build_ballistic_spark_wave(col, "VFX_Delay_Fuse_Sparks_W2", sp_mat, root, 2, 18, ((264, 290), (306, 338), (354, 386)))

    sp_str = [(1, 0.0), (232, 0.0)]
    for f in sorted(set(list(range(234, 412, 4)) + [235, 255, 270, 320, 395, 410])):
        u_hit = C.smoothstep(233.0, 240.0, float(f)) * (1.0 - C.smoothstep(382.0, 408.0, float(f)))
        pulse = 0.88 + 0.18 * abs(math.sin(f * 0.62))
        sp_str.append((f, 24.5 * u_hit * pulse))
    _key_val(sp_mat, "Fuse_Spark_Strength", [*sp_str, (414, 0.0)])

    # 3. Tiny feathered primer-anvil flash bloom + primer spark point light + wispy grey-amber ignition puff
    bm_fl = bmesh.new()
    bmesh.ops.create_icosphere(bm_fl, subdivisions=3, radius=0.0046)
    flash = _mesh_from_bm(col, "VFX_Primer_Flash_Bloom", bm_fl, mats.get("primer_flash_bloom"), True, root, (0.0, -0.0032, C.PRIMER_POS[2] + 0.0006))
    fl_str = [(1, 0.0), (232, 0.0)]
    sp_l, sp_ld = _make_point_light(col, "Light_Smoke_Fuse_Spark", (0.0, -0.014, C.PRIMER_POS[2]), (1.0, 0.48, 0.06), 0.008, root)
    for f in sorted(set(list(range(233, 415, 4)) + [235, 240, 255, 270, 295, 340, 395, 412])):
        u_hit = C.smoothstep(233.0, 240.0, float(f)) * (1.0 - C.smoothstep(365.0, 410.0, float(f)))
        u_fl = C.smoothstep(233.0, 238.0, float(f)) * (1.0 - C.smoothstep(284.0, 330.0, float(f)))
        fz = C.lerp(C.DELAY_FUSE_Z[1], C.DELAY_FUSE_Z[0], C.smoke_mechanism_state(float(f))["fuse_burn_progress"])
        pulse = 0.85 + 0.22 * abs(math.sin(f * 0.72))
        fl_str.append((f, 20.0 * u_fl * pulse))
        sc_f = 0.45 + 0.72 * u_fl * pulse
        flash.scale = (sc_f, sc_f, sc_f)
        flash.keyframe_insert("scale", frame=f)
        sp_l.location = Vector((0.0, -0.014, fz))
        sp_l.keyframe_insert("location", frame=f)
        sp_ld.energy = 3.8 * u_hit * pulse
        sp_ld.keyframe_insert("energy", frame=f)
    _key_val(mats.get("primer_flash_bloom"), "Primer_Flash_Strength", [*fl_str, (335, 0.0)])
    SA.keyframe_visibility(flash, [(233, 332)], C.TOTAL_FRAMES)
    puff = CLOUDS.build_primer_ignition_puff(col, mats, root)
    return {"fuse_col": fuse_col, "sparks": [w0, w1, w2], "primer_flash": flash, "ignition_puff": puff, "spark_light": sp_l}


def _build_ember_light_and_sublimation(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Beat 2A/2B localized ember/starter lights (ZERO stray horizontal ring mesh!) + rising sublimating dye vapor."""
    em_l, em_ld = _make_point_light(col, "Light_Smoke_Chem_Ember", (0.0, -0.020, 0.082), (1.0, 0.36, 0.012), 0.008, root)
    st_l, st_ld = _make_point_light(col, "Light_Smoke_Starter_Ignite", (0.0, -0.012, 0.0958), (1.0, 0.42, 0.015), 0.006, root)

    for f in sorted(set(list(range(445, 1262, 10)) + [479, 510, 560, 688, 738, 948, 1146, 1260])):
        u_burn = C.smoothstep(float(C.EV["chem_burn_start"]), 1235.0, float(f))
        wz = C.lerp(0.086, 0.022, u_burn)
        glow = C.smoke_mechanism_state(float(f))["chem_ember_glow"] * (1.0 - C.smoothstep(1235.0, 1262.0, float(f)))
        em_l.location = Vector((0.0, -0.020, wz))
        em_l.keyframe_insert("location", frame=f)
        em_ld.energy = 0.62 * glow
        em_ld.keyframe_insert("energy", frame=f)
        st_u = C.smoothstep(445.0, 488.0, float(f)) * (1.0 - C.smoothstep(548.0, 665.0, float(f)))
        st_ld.energy = 1.45 * st_u
        st_ld.keyframe_insert("energy", frame=f)

    bm_vap = bmesh.new()
    for idx, (ox, oy, oz, hh, r0, r1, ph) in enumerate((
        (0.0, 0.0, 0.030, 0.078, 0.0028, 0.0058, 0.0),
        (0.0, 0.0, 0.088, 0.023, 0.0055, 0.0210, 1.8),
        (-0.011, 0.0, 0.095, 0.017, 0.0038, 0.0092, 3.1),
        (0.011, 0.0, 0.095, 0.017, 0.0038, 0.0092, 4.6),
    )):
        sub = _open_lathe_plume_bm(24, 14, hh, r0, r1, bulge=0.0014, ripple=0.14, phase=ph)
        bmesh.ops.translate(sub, verts=list(sub.verts), vec=Vector((ox, oy, oz)))
        me_tmp = bpy.data.meshes.new(f"_tmp_v_{idx}")
        sub.to_mesh(me_tmp)
        sub.free()
        bm_vap.from_mesh(me_tmp)
        bpy.data.meshes.remove(me_tmp)
    vapor = _mesh_from_bm(col, "VFX_Sublimating_Vapor", bm_vap, mats.get("sublimating_dye_vapor"), True, root)

    v_op, v_gl, v_ph = [(1, 0.0), (668, 0.0)], [(1, 0.0), (668, 0.0)], [(668, 0.0)]
    for f in sorted(set(list(range(672, 1262, 10)) + [C.EV["dye_sublimate"], 738, 855, 912, 948, 1260])):
        s = C.smoke_mechanism_state(float(f))["dye_sublimation"] * (1.0 - C.smoothstep(1238.0, 1262.0, float(f)))
        vapor.scale = (0.78 + 0.24 * s, 0.78 + 0.24 * s, 0.50 + 0.54 * s)
        vapor.keyframe_insert("scale", frame=f)
        v_op.append((f, 0.26 * s))
        v_gl.append((f, 0.62 * s))
        v_ph.append((f, -0.105 * (f - 668)))
    _key_val(mats.get("sublimating_dye_vapor"), "Subl_Vapor_Opacity", [*v_op, (1264, 0.0)])
    _key_val(mats.get("sublimating_dye_vapor"), "Subl_Vapor_Glow", [*v_gl, (1264, 0.0)])
    _key_val(mats.get("sublimating_dye_vapor"), "Subl_Vapor_Phase", v_ph)
    SA.keyframe_visibility(vapor, [(668, 1262)], C.TOTAL_FRAMES)
    return {"ember_light": em_l, "starter_light": st_l, "vapor": vapor}


def build_smoke_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble all local-space AgX & Cycles `Principled Volume` VFX systems for Ep S2-29."""
    can_root = local_roots["canister"]
    fuse = _build_fuse_sparks_and_column(col, mats, can_root)
    chem = _build_ember_light_and_sublimation(col, mats, can_root)
    vent_vol = CLOUDS.build_beat3_vent_volume(col, mats, can_root)
    specks = CLOUDS.build_condensed_dye_specks_burst(col, mats, can_root)
    wall_vol = CLOUDS.build_beat4_smoke_wall_volume(col, mats, can_root)
    print(
        "[Smoke_VFX] Built 54 parabolic spark streaks + primer bloom/puff + unified Principled Volume Beat3 vents & Beat4 smoke wall + 320 fine core motes.",
        flush=True,
    )
    return {**fuse, **chem, "beat3_vent_vol": vent_vol, "dye_specks": specks, "beat4_wall_vol": wall_vol}
