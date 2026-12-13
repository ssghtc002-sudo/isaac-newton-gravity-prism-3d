"""hero_era_rocket_vfx.py — 4.83m Streaking PG-7V RPG, Smoke Trail, Collapsing Copper Cone & Spear (V2, <= 350 lines)."""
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
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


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
                hs.inputs["Hue"].default_value = 0.485
                hs.inputs["Saturation"].default_value = 0.68
                hs.inputs["Value"].default_value = 0.22
                nt.links.new(src, hs.inputs["Color"])
                mx = nt.nodes.new("ShaderNodeMix")
                mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
                mx.inputs[7].default_value = (0.42, 0.48, 0.24, 1.0)
                nt.links.new(hs.outputs["Color"], mx.inputs[6])
                olive_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, grime, 0.30, 0.80, 0.0, 0.30), (0.04, 0.05, 0.03, 1.0), (0.025, 0.028, 0.020, 1.0), a_sock=mx.outputs[2])
            else:
                olive_col = MV.mix_n(nt, "RGBA", grime, (0.045, 0.058, 0.028, 1.0), (0.072, 0.088, 0.042, 1.0))

            final_col = MV.mix_n(nt, "RGBA", nose_mask, (0.05, 0.06, 0.03, 1.0), (0.065, 0.070, 0.078, 1.0), a_sock=olive_col)
            nt.links.new(final_col, bc_inp)

            for inp_name, val in (("Metallic", MV.mix_n(nt, "FLOAT", nose_mask, 0.38, 0.90)),):
                inp = bsdf.inputs[inp_name]
                for lk in list(inp.links):
                    nt.links.remove(lk)
                nt.links.new(val, inp)
            rgh_inp = bsdf.inputs["Roughness"]
            for lk in list(rgh_inp.links):
                nt.links.remove(lk)
            body_rgh = MV.map_range(nt, grime, 0.20, 0.80, 0.46, 0.66)
            nt.links.new(MV.mix_n(nt, "FLOAT", nose_mask, 0.56, 0.32, a_sock=body_rgh), rgh_inp)
            MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.40), (("Coat Weight", "Clearcoat"), 0.0), (("Sheen Weight",), 0.0)))


def _build_rocket_smoke_trail(col: Any, mats: dict[str, Any]) -> list[Any]:
    """10 wind-sheared elongated RPG rocket contrail streaks (ZERO circular cotton balls!)."""
    puffs: list[Any] = []
    f_hit = C.EV["rpg_nose_strike"]
    for idx in range(10):
        f_spawn = 2 + idx * 5
        f_end = min(165, f_spawn + 105)
        x_spawn = C.rpg_nose_x_at(float(f_spawn)) - 0.78
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.055)
        for v in bm.verts:
            p = v.co
            v.co = Vector((p.x * 2.8, p.y * 0.42, p.z * 0.44)) * (1.0 + 0.34 * math.sin(p.x * 26.0 + idx) * math.cos(p.z * 24.0 - idx))
        ob = BD.link_bm(f"VFX_RPG_SmokeTrail_{idx:02d}", bm, mats["blast_smoke_pale"], col)
        ob.visible_shadow = False
        for fr, sc, dx, dz in (
            (f_spawn, 0.35, 0.0, 0.0),
            (min(f_end, f_spawn + 22), 1.15, -0.22, 0.03 + 0.015 * (idx % 3)),
            (f_end, 1.85, -0.52, 0.10 + 0.02 * (idx % 3)),
        ):
            ob.location = Vector((x_spawn + dx, 0.04 + 0.015 * ((idx % 3) - 1), C.JET_AXIS_Z + dz))
            ob.scale = (sc * 1.45, sc * 0.55, sc * 0.55)
            ob.keyframe_insert("location", frame=fr)
            ob.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((f_spawn, min(f_end, f_hit + 95)),), total_frames=C.TOTAL_FRAMES)
        puffs.append(ob)
    return puffs


def _build_collapsing_copper_cone(col: Any, mats: dict[str, Any]) -> Any:
    """Shaped-charge hollow copper liner cone collapsing into Mach-25 molten spear at f=55..108."""
    prof = ((-0.26, 0.038), (-0.23, 0.034), (-0.19, 0.025), (-0.14, 0.015), (-0.09, 0.006), (-0.05, 0.002))
    cone = _make_lathe_x("Hero_RPG_CopperCone", prof, mats["copper_spear"], col, segs=32)
    cone.location = Vector((0.0, 0.0, C.JET_AXIS_Z))
    cone.shape_key_add(name="Basis", from_mix=False)
    sk = cone.shape_key_add(name="JetCollapse", from_mix=False)
    for v in sk.data:
        u = C.clamp((v.co.x + 0.26) / 0.21, 0.0, 1.0)
        v.co.y *= 0.18
        v.co.z *= 0.18
        v.co.x = C.lerp(-0.26, 0.04, u)
    for f, val in ((54, 0.0), (62, 0.08), (82, 0.55), (101, 0.96), (110, 1.0)):
        sk.value = float(val)
        sk.keyframe_insert("value", frame=f)
    SA.keyframe_visibility(cone, ((56, 110),), total_frames=C.TOTAL_FRAMES)
    return cone


def _build_rpg_assembly(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Import 2K PG-7V warhead, animate 4.83m dynamic streak + sharp slow-mo f=35..55 into bare M1A2 turret cheek."""
    rpg_root = bpy.data.objects.new("Hero_RPG_Root", None)
    rpg_root.empty_display_type, rpg_root.empty_display_size = "PLAIN_AXES", 0.06
    rpg_root.location = Vector((C.RPG_START_X, 0.0, C.JET_AXIS_Z))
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
        prof = ((-0.640, 0.016), (-0.610, 0.020), (-0.430, 0.020), (-0.400, 0.016), (-0.384, 0.016))
        tail_obj = _make_lathe_x("Hero_RPG_BoosterTail", prof, mats["rpg_gunmetal"], col, segs=24, parent=rpg_root)
        bm_f = bmesh.new()
        bm_f.from_mesh(tail_obj.data)
        for fi in range(4):
            ang = math.radians(45.0 + 90.0 * fi)
            res = bmesh.ops.create_cube(bm_f, size=1.0)
            m_fin = Matrix.Rotation(ang, 4, "X") @ Matrix.Translation((-0.580, 0.041, 0.0)) @ Matrix.Diagonal((0.105, 0.048, 0.0020, 1.0))
            bmesh.ops.transform(bm_f, matrix=m_fin, verts=res["verts"])
        bm_f.normal_update(); bm_f.to_mesh(tail_obj.data); bm_f.free()

    liner_ring = _make_lathe_x("Hero_RPG_CopperLinerRing", ((-0.210, 0.044), (-0.192, 0.046), (-0.175, 0.044)), mats["copper_spear"], col, segs=32, parent=rpg_root)
    fuze_ring = _make_lathe_x("Hero_RPG_FuzeCollar", ((-0.032, 0.011), (-0.018, 0.012), (-0.004, 0.009)), mats["rpg_gunmetal"], col, segs=24, parent=rpg_root)

    ex_prof = ((-1.48, 0.056), (-1.18, 0.046), (-0.90, 0.034), (-0.68, 0.022), (-0.642, 0.014))
    exhaust = _make_lathe_x("VFX_RPG_Exhaust", ex_prof, mats["rpg_rocket_exhaust"], col, segs=24, parent=rpg_root)
    exhaust.visible_shadow = False

    # Dense 1f slow-mo keyframes across f=34..56 so warhead + copper liner ring stay 100% razor-sharp!
    rpg_frames = sorted(set(list(range(1, 35, 2)) + list(range(34, 57)) + [62, 74, 88, 104]))
    for f in rpg_frames:
        rpg_root.location = Vector((C.rpg_nose_x_at(float(f)), 0.0, C.JET_AXIS_Z))
        rpg_root.rotation_euler = Euler((math.radians(float(f) * 8.0), 0.0, 0.0), "XYZ")
        rpg_root.keyframe_insert("location", frame=f)
        rpg_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(rpg_root, interp="BEZIER", handle_type="AUTO_CLAMPED")

    all_rpg = [imported] + list(imported.children_recursive) + ([tail_obj] if tail_obj else []) + [liner_ring, fuze_ring]
    for ob in all_rpg:
        if ob.type == "MESH":
            SA.keyframe_visibility(ob, ((1, 102),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(exhaust, ((1, 66),), total_frames=C.TOTAL_FRAMES)
    smoke_trail = _build_rocket_smoke_trail(col, mats)
    copper_cone = _build_collapsing_copper_cone(col, mats)
    return {"root": rpg_root, "warhead": imported, "tail": tail_obj, "exhaust": exhaust, "smoke_trail": smoke_trail, "copper_cone": copper_cone}


def _spear_radius(u: float, r_core: float) -> float:
    """Smooth needle-tip & sharp plasma-tail taper (ZERO blunt square cap at either end!)."""
    if u < 0.36:
        return r_core * (0.07 + 0.78 * C.smoothstep(0.0, 0.36, u))
    if u < 0.90:
        return r_core * C.lerp(0.85, 1.00, (u - 0.36) / 0.54)
    return r_core * (0.09 + 0.91 * (1.0 - C.smoothstep(0.90, 1.00, u)))


def _build_copper_spear(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Searing needle-tapered Mach-25 (8,500 m/s) molten copper spear + feathered bow-shock sheath."""
    n_pts = 28
    prof = tuple((-1.0 + i / (n_pts - 1), _spear_radius(i / (n_pts - 1), 0.0062)) for i in range(n_pts))
    spear = _make_lathe_x("Hero_Copper_Spear", prof, mats["copper_spear"], col, segs=32)

    glow_prof = tuple((-1.01 + 1.02 * (i / (n_pts - 1)), _spear_radius(i / (n_pts - 1), 0.0098)) for i in range(n_pts))
    bow = _make_lathe_x("VFX_Copper_BowGlow", glow_prof, mats["copper_jet_glow"], col, segs=24, parent=spear)
    bow.visible_shadow = False

    f_det, f_chp, f_cl = C.EV["era_detonate"], C.EV["copper_jet_chop"], C.EV["cutaway_close"]
    key_frames = sorted(set(
        list(range(96, 269, 8)) + [96, 101, 268, 269, 300, 316, 326, 342, 360, 410, 478]
        + list(range(840, 1525, 10)) + [900, 901, 951, 981, f_det, 1008, 1108, 1188, f_chp, 1410, 1524]
    ))
    for f in key_frames:
        kin = C.copper_spear_kinematics(float(f))
        spear.location = Vector((kin["tip_x"], 0.0, C.JET_AXIS_Z))
        spear.scale = (max(0.10, kin["jet_len"]), 1.0, 1.0)
        spear.keyframe_insert("location", frame=f)
        spear.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(spear, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(spear, interp="CONSTANT", frames=C.HARD_CUT_PRE_FRAMES)
    SA.keyframe_visibility(spear, ((96, 478), (848, 1524)), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(bow, ((96, 478), (848, 1524)), total_frames=C.TOTAL_FRAMES)
    return {"spear": spear, "bow": bow}


def build_hero_era_rocket_vfx(col: Any, brick_info: dict[str, Any], mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 4.83m streaking PG-7V RPG, smoke trail, collapsing copper cone, Mach-25 spear & blast VFX."""
    rpg = _build_rpg_assembly(col, mats)
    spear = _build_copper_spear(col, mats)
    debris = BD.build_chopped_rods_and_sparks(col, mats)
    vfx = BD.build_blast_and_scorch_vfx(col, mats, brick_info)
    return {"rpg": rpg, "spear": spear, "debris": debris, "vfx": vfx}
