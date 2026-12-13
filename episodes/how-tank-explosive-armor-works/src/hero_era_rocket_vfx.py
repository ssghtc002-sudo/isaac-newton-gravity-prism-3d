"""hero_era_rocket_vfx.py — Cheek-Impact PG-7V RPG, Piezo Spark Burst & White-Gold Hypersonic Jet (V2.3, <= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import era_contract as C
import era_mat_vfx as MV
import hero_era_blast_debris as BD
import hero_era_cutaway_rpg as CR
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
YAW_RAD = math.radians(C.RPG_YAW_DEG)


def _make_lathe_x(name: str, profile: tuple[tuple[float, float], ...], mat: Any, col: Any, segs: int = 32, parent: Any = None) -> Any:
    """Smooth X-axis lathe mesh (`profile = ((x, radius), ...)`), >= 24 rings, zero faceting."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for x, r in profile:
        rr = max(1e-4, r)
        ring = [bm.verts.new((x, rr * math.cos(2.0 * math.pi * i / segs), rr * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)]
        rings.append(ring)
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r0[i], r1[i], r1[j], r0[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return BD.link_bm(name, bm, mat, col, parent=parent)


def _weather_pg7v_material(imported: Any) -> None:
    """Darken pale mint-green PG-7V GLB to gritty dark military olive-drab steel + gunmetal piezo nose probe."""
    seen: set[int] = set()
    for ob in [imported] + list(imported.children_recursive):
        if ob.type != "MESH" or ob.data is None:
            continue
        for slot in ob.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.as_pointer() in seen:
                continue
            seen.add(mat.as_pointer())
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            tc = nt.nodes.new("ShaderNodeTexCoord")
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
            nose_mask = MV.map_range(nt, sep.outputs["Y"], 0.110, 0.132, 0.0, 1.0, "SMOOTHSTEP")
            grime = MV.noise(nt, tc.outputs["Object"], 85.0, detail=6.0, rough=0.68).outputs["Fac"]
            bc_inp = bsdf.inputs["Base Color"]
            if bc_inp.is_linked:
                src = bc_inp.links[0].from_socket
                nt.links.remove(bc_inp.links[0])
                hs = nt.nodes.new("ShaderNodeHueSaturation")
                hs.inputs["Hue"].default_value, hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0.485, 0.68, 0.22
                nt.links.new(src, hs.inputs["Color"])
                mx = nt.nodes.new("ShaderNodeMix")
                mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
                mx.inputs[7].default_value = (0.42, 0.48, 0.24, 1.0)
                nt.links.new(hs.outputs["Color"], mx.inputs[6])
                olive_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, grime, 0.30, 0.80, 0.0, 0.30), (0.04, 0.05, 0.03, 1.0), (0.025, 0.028, 0.020, 1.0), a_sock=mx.outputs[2])
            else:
                olive_col = MV.mix_n(nt, "RGBA", grime, (0.045, 0.058, 0.028, 1.0), (0.072, 0.088, 0.042, 1.0))
            nt.links.new(MV.mix_n(nt, "RGBA", nose_mask, (0.05, 0.06, 0.03, 1.0), (0.065, 0.070, 0.078, 1.0), a_sock=olive_col), bc_inp)
            for lk in list(bsdf.inputs["Metallic"].links): nt.links.remove(lk)
            nt.links.new(MV.mix_n(nt, "FLOAT", nose_mask, 0.38, 0.90), bsdf.inputs["Metallic"])
            for lk in list(bsdf.inputs["Roughness"].links): nt.links.remove(lk)
            body_rgh = MV.map_range(nt, grime, 0.20, 0.80, 0.46, 0.66)
            nt.links.new(MV.mix_n(nt, "FLOAT", nose_mask, 0.56, 0.32, a_sock=body_rgh), bsdf.inputs["Roughness"])
            MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.40), (("Coat Weight", "Clearcoat"), 0.0), (("Sheen Weight",), 0.0)))


def _build_rocket_smoke_trail(col: Any, mats: dict[str, Any]) -> list[Any]:
    """10 feathered wind-sheared RPG contrail wisps trailing cleanly along angled 30-deg flight ray."""
    puffs: list[Any] = []
    dx, dy, _ = C.RPG_DIR
    for idx in range(10):
        f_spawn = 2 + idx * 5
        f_end = min(268, f_spawn + 190)
        nx, ny, nz = C.rpg_nose_pos_at(float(f_spawn))
        px, py = nx - 0.82 * dx, ny - 0.82 * dy
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.065)
        for v in bm.verts:
            p = v.co
            v.co = Vector((p.x * 2.4, p.y * 0.65, p.z * 0.65))
        ob = BD.link_bm(f"VFX_RPG_SmokeTrail_{idx:02d}", bm, mats["blast_smoke_pale"], col)
        ob.rotation_euler = Euler((0.0, 0.0, YAW_RAD), "XYZ")
        ob.visible_shadow = False
        for fr, sc, back, dz in (
            (f_spawn, 0.45, 0.0, 0.0),
            (min(f_end, f_spawn + 35), 1.15, 0.22, 0.03 + 0.015 * (idx % 3)),
            (f_end, 1.85, 0.50, 0.10 + 0.02 * (idx % 3)),
        ):
            ob.location = Vector((px - back * dx, py - back * dy, nz + dz))
            ob.scale = (sc * 1.45, sc * 0.68, sc * 0.68)
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((f_spawn, f_end),), total_frames=C.TOTAL_FRAMES)
        puffs.append(ob)
    return puffs


def _build_piezo_and_jet_impact_sparks(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Crisp piezoelectric nose-impact spark burst (`f=54`) + radial molten copper sparks (`f=120`) off cheek!"""
    bm_m = bmesh.new(); bmesh.ops.create_icosphere(bm_m, subdivisions=1, radius=1.0)
    for v in bm_m.verts:
        pinch = 0.24 + 0.76 * math.sin(math.pi * C.clamp(0.5 * (v.co.x + 1.0), 0.0, 1.0))
        v.co = Vector((v.co.x * 5.2, v.co.y * pinch, v.co.z * pinch))
    me = bpy.data.meshes.new("Mesh_Beat1_ImpactSpark"); me.materials.append(mats["deflection_sparks"])
    bm_m.normal_update(); bm_m.to_mesh(me); bm_m.free()
    for p in me.polygons: p.use_smooth = True

    sparks: list[Any] = []
    hit_v = Vector(C.BEAT1_HIT_PT) - Vector(C.RPG_DIR) * 0.012
    n_chk = Vector((-0.30, -0.84, 0.45)).normalized()
    t1 = Vector((-0.86, 0.34, 0.06)).normalized()
    t2 = n_chk.cross(t1).normalized()
    for idx in range(36):
        is_piezo = idx < 16
        ang = 2.0 * math.pi * ((idx % 16) / 16.0 if is_piezo else ((idx - 16) / 20.0)) + (0.25 if not is_piezo else 0.0)
        d_vec = (n_chk * (0.48 + 0.25 * (idx % 3)) + t1 * math.cos(ang) * 0.92 + t2 * math.sin(ang) * 0.92).normalized()
        spd = (1.50 + 1.05 * ((idx * 5) % 7) / 6.0) if is_piezo else (1.05 + 0.90 * ((idx * 7) % 9) / 8.0)
        f0 = (53 + (idx % 2)) if is_piezo else (102 + (idx % 6) * 5)
        f1 = (f0 + 18) if is_piezo else min(260, f0 + 46)
        ob = bpy.data.objects.new(f"VFX_Beat1_Spark_{idx:02d}", me)
        r = 0.0011 + 0.0006 * (idx % 3)
        ob.scale, ob.visible_shadow = (r * 3.8, r * 0.60, r * 0.60), False
        col.objects.link(ob)
        rot_e = d_vec.to_track_quat("X", "Z").to_euler("XYZ")
        for fr in (f0, (f0 + f1) // 2, f1):
            dt = (fr - f0) / float(C.FPS)
            ob.location = hit_v + d_vec * (spd * dt) + Vector((0.0, 0.0, -1.8 * dt * dt))
            ob.rotation_euler = rot_e
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((f0, f1),), total_frames=C.TOTAL_FRAMES)
        sparks.append(ob)
    return sparks


def _build_rpg_assembly(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """PG-7V warhead streaking INTO sloped turret cheek (`f=1..74` intact GLB, `f=75..268` CNC shaped-charge cutaway!)."""
    rpg_root = bpy.data.objects.new("Hero_RPG_Root", None)
    rpg_root.empty_display_type, rpg_root.empty_display_size = "PLAIN_AXES", 0.06
    rpg_root.location = Vector(C.rpg_nose_pos_at(1.0))
    col.objects.link(rpg_root)

    warhead_glb = ASSETS_DIR / "pg7v_warhead_textured.glb"
    full_glb = ASSETS_DIR / "pg7vm_rocket_full.glb"
    use_path = warhead_glb if warhead_glb.is_file() else full_glb
    nose_offset = 0.190 if use_path == warhead_glb else 0.4625

    imported = cc0.import_3d_asset(use_path, root_name="Hero_RPG_Warhead_GLB", collection=col, ground_z0=False)
    for ch in list(imported.children_recursive):
        if ch.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(ch, do_unlink=True)
    _weather_pg7v_material(imported)
    imported.parent = rpg_root
    imported.location = Vector((-nose_offset, 0.0, 0.0))
    imported.rotation_euler = Euler((0.0, 0.0, -0.5 * math.pi), "XYZ")

    tail_obj = None
    if use_path == warhead_glb:
        prof = ((-0.650, 0.017), (-0.615, 0.022), (-0.430, 0.022), (-0.400, 0.017), (-0.384, 0.017))
        tail_obj = _make_lathe_x("Hero_RPG_BoosterTail", prof, mats["rpg_gunmetal"], col, segs=24, parent=rpg_root)
        bm_f = bmesh.new(); bm_f.from_mesh(tail_obj.data)
        for fi in range(4):
            ang = math.radians(45.0 + 90.0 * fi)
            res = bmesh.ops.create_cube(bm_f, size=1.0)
            m_fin = Matrix.Rotation(ang, 4, "X") @ Matrix.Translation((-0.585, 0.043, 0.0)) @ Matrix.Diagonal((0.112, 0.052, 0.0024, 1.0))
            bmesh.ops.transform(bm_f, matrix=m_fin, verts=res["verts"])
        bm_f.normal_update(); bm_f.to_mesh(tail_obj.data); bm_f.free()

    # NO jagged glowing sawtooth ring (`Hero_RPG_CopperLinerRing` deleted!) — clean gunmetal fuze collar only
    fuze_ring = _make_lathe_x("Hero_RPG_FuzeCollar", ((-0.036, 0.013), (-0.020, 0.014), (-0.004, 0.009)), mats["rpg_gunmetal"], col, segs=24, parent=rpg_root)
    ex_prof = ((-1.46, 0.056), (-1.16, 0.046), (-0.88, 0.034), (-0.68, 0.022), (-0.652, 0.015))
    exhaust = _make_lathe_x("VFX_RPG_Exhaust", ex_prof, mats["rpg_rocket_exhaust"], col, segs=24, parent=rpg_root)
    exhaust.visible_shadow = False

    # Spin during approach (`1..55`), then lock roll cleanly to 360 deg (0 deg mod 360) by f=74 so cutaway faces -Y camera!
    rpg_frames = sorted(set(list(range(1, 35, 2)) + list(range(34, 57)) + [64, 74, 80, 100, 120, 160, 220, 268]))
    for f in rpg_frames:
        rpg_root.location = Vector(C.rpg_nose_pos_at(float(f)))
        roll_deg = 360.0 * C.clamp((float(f) - 1.0) / 73.0, 0.0, 1.0)
        rpg_root.rotation_euler = Euler((math.radians(roll_deg), 0.0, YAW_RAD), "XYZ")
        rpg_root.keyframe_insert("location", frame=f); rpg_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(rpg_root, interp="BEZIER", handle_type="AUTO_CLAMPED")

    for fr, sx, syz in ((1, 1.0, 1.0), (54, 1.0, 1.0), (100, 0.85, 0.90), (120, 0.72, 0.80), (200, 0.50, 0.62), (268, 0.30, 0.44)):
        exhaust.scale = (sx, syz, syz); exhaust.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(exhaust, interp="BEZIER", handle_type="AUTO_CLAMPED")

    # Intact PG-7V GLB visible during flight & piezo strike (`1..74`), replaced in-place by CNC cutaway (`75..268`, hero `0120`)!
    for ob in [imported] + list(imported.children_recursive):
        if ob.type == "MESH":
            SA.keyframe_visibility(ob, ((1, 74),), total_frames=C.TOTAL_FRAMES)
    for ob in ([tail_obj] if tail_obj else []) + [fuze_ring]:
        SA.keyframe_visibility(ob, ((1, 268),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(exhaust, ((1, 268),), total_frames=C.TOTAL_FRAMES)
    cutaway = CR.build_rpg_shaped_charge_cutaway(col, rpg_root, mats)
    return {
        "root": rpg_root, "warhead": imported, "tail": tail_obj, "exhaust": exhaust,
        "smoke_trail": _build_rocket_smoke_trail(col, mats), "cutaway": cutaway,
        "impact_sparks": _build_piezo_and_jet_impact_sparks(col, mats),
    }


def _spear_radius(u: float, r_core: float) -> float:
    """Slender hypersonic needle-tip & plasma-tail profile (ZERO rigid thick bronze knitting needle!)."""
    if u < 0.30:
        return r_core * (0.06 + 0.76 * C.smoothstep(0.0, 0.30, u))
    if u < 0.88:
        return r_core * C.lerp(0.82, 1.00, (u - 0.30) / 0.58)
    return r_core * (0.08 + 0.92 * (1.0 - C.smoothstep(0.88, 1.00, u)))


def _build_copper_spear(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Slender white-hot/molten-gold Mach-25 hypersonic jet + feathered plasma boundary sheath + micro-droplet wake."""
    n_pts = 28
    prof = tuple((-1.0 + i / (n_pts - 1), _spear_radius(i / (n_pts - 1), 0.0044)) for i in range(n_pts))
    spear = _make_lathe_x("Hero_Copper_Spear", prof, mats["copper_spear"], col, segs=32)

    glow_prof = tuple((-1.02 + 1.03 * (i / (n_pts - 1)), _spear_radius(i / (n_pts - 1), 0.0094)) for i in range(n_pts))
    bow = _make_lathe_x("VFX_Copper_BowGlow", glow_prof, mats["copper_jet_glow"], col, segs=24, parent=spear)
    bow.visible_shadow = False

    bm_w = bmesh.new()
    for i in range(18):
        u = -0.10 - 0.82 * (i / 17.0)
        ang = i * 2.39996
        rr = 0.0072 + 0.0048 * ((i * 5) % 7) / 6.0
        res = bmesh.ops.create_icosphere(bm_w, subdivisions=1, radius=1.0)
        m_d = Matrix.Translation((u, rr * math.cos(ang), rr * math.sin(ang))) @ Matrix.Diagonal((0.022 + 0.014 * (i % 3), 0.0011, 0.0011, 1.0))
        bmesh.ops.transform(bm_w, matrix=m_d, verts=res["verts"])
    wake = BD.link_bm("VFX_Copper_MicroWake", bm_w, mats["deflection_sparks"], col, parent=spear)
    wake.visible_shadow = False

    f_det = C.EV["era_detonate"]
    key_frames = sorted(set(
        list(range(96, 269, 8)) + [96, 101, 120, 268, 269, 300, 316, 326, 342, 360, 410, 478]
        + list(range(840, 1311, 10)) + [900, 901, 951, 981, f_det, 1008, 1108, 1188]
    ))
    hit_v, dir_v = Vector(C.BEAT1_HIT_PT), Vector(C.RPG_DIR)
    for f in key_frames:
        kin = C.copper_spear_kinematics(float(f))
        if f <= 268:
            spear.location = hit_v + dir_v * kin["tip_x"]
            spear.rotation_euler = Euler((0.0, 0.0, YAW_RAD), "XYZ")
        elif f <= 478:
            # Centered cleanly INSIDE the 36.5mm-deep carved semicircular RHA cutaway channel (`y = 0.018`)!
            spear.location = Vector((kin["tip_x"], 0.018, C.JET_AXIS_Z))
            spear.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        else:
            spear.location = Vector((kin["tip_x"], 0.0, C.JET_AXIS_Z))
            spear.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        if f <= 1240:
            spear.scale = (max(0.10, kin["jet_len"]), 1.0, 1.0)
        else:
            # Taper & extinguish incoming beam cleanly across f=1240..1310 as flyer plate clears JET_AXIS_Z (100% gone by f=1410!)
            u_ext = C.smoothstep(1240.0, 1310.0, float(f))
            syz = C.lerp(1.0, 0.01, u_ext)
            spear.scale = (C.lerp(max(0.10, kin["jet_len"]), 0.04, u_ext), syz, syz)
        spear.keyframe_insert("location", frame=f); spear.keyframe_insert("rotation_euler", frame=f); spear.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(spear, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(spear, interp="CONSTANT", frames=C.HARD_CUT_PRE_FRAMES)
    for ob in (spear, bow, wake):
        SA.keyframe_visibility(ob, ((96, 478), (848, 1310)), total_frames=C.TOTAL_FRAMES)
    return {"spear": spear, "bow": bow, "wake": wake}


def build_hero_era_rocket_vfx(col: Any, brick_info: dict[str, Any], mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble cheek-striking PG-7V RPG + CNC cutaway, hypersonic jet, deflected kinked jet & feathered blast VFX."""
    rpg = _build_rpg_assembly(col, mats)
    spear = _build_copper_spear(col, mats)
    deflected = CR.build_deflected_kinked_jet(col, mats)
    debris = BD.build_chopped_rods_and_sparks(col, mats)
    vfx = BD.build_blast_and_scorch_vfx(col, mats, brick_info)
    return {"rpg": rpg, "spear": spear, "deflected": deflected, "debris": debris, "vfx": vfx}
