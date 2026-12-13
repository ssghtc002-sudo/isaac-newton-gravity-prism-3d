"""hero_eod_anatomy_robot.py — Beat 3 Single Clean Mach Front + Dust Scour & Photoreal NIH X-Ray Anatomy (<= 230 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import eod_contract as C
import hero_eod_anatomy_mesh as ANM
import hero_eod_blast_vfx as BV
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]
INNER_EAR_POS: VEC3 = (0.036, -0.052, 1.634)
OPERATOR_SAFE_POS: VEC3 = (0.14, 4.18, 0.0)


def _import_glb_meshes(col: Any, filename: str, root_name: str, parent: Any, loc: VEC3, rot_deg: VEC3, scale: VEC3 | float = 1.0, ground_z0: bool = False) -> tuple[Any, dict[str, Any]]:
    root = cc0.import_3d_asset(ASSETS_DIR / filename, root_name=root_name, collection=col, ground_z0=ground_z0)
    if parent is not None:
        root.parent = parent
    root.location, root.rotation_euler = Vector(loc), Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    root.scale = scale if isinstance(scale, tuple) else (scale, scale, scale)
    meshes, stack = {}, [root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type == "MESH":
            meshes[cur.name] = cur
    return root, meshes


def _build_overpressure_front(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Single hyper-clean supersonic Mach overpressure front (IOR 1.04, op<=0.12) + aggressive concrete dust-scour wave."""
    dome_origin = (C.BOMB_POS[0], C.BOMB_POS[1], 0.0)
    dome_p = BV.mesh_from_bm(col, "VFX_Mach_Dome_Primary", ANM.build_hemispherical_shock_dome_bm(96, 40), [mats["overpressure_ring"]], loc=dome_origin, shadow=False)
    dust_lead = BV.mesh_from_bm(col, "VFX_Mach_Ground_Dust_Sweep", ANM.build_mach_ground_scour_bm(72, 10, r_inner=0.72, z_peak=0.46), [mats["mach_ground_dust"]], loc=dome_origin, shadow=False)
    dust_trail = BV.mesh_from_bm(col, "VFX_Mach_Dust_Scour_Trail", ANM.build_mach_ground_scour_bm(64, 8, r_inner=0.42, z_peak=0.28), [mats["mach_ground_dust"]], loc=dome_origin, shadow=False)

    sh_op = mats["overpressure_ring"].node_tree.nodes.get("Shock_Opacity")
    sh_gl = mats["overpressure_ring"].node_tree.nodes.get("Shock_Glow")
    du_op = mats["mach_ground_dust"].node_tree.nodes.get("Dust_Opacity")
    frames = sorted(set([1, 1039, 1040, 1140, 1238, 1239, 1265, 1320, 1346, 1348, 1680, C.TOTAL_FRAMES] + list(range(1040, 1348, 4))))
    for f in frames:
        pw = C.pressure_wave_state(float(f))
        r_p = max(0.35, C.BOMB_POS[0] - C.clamp(pw["front_x"], -0.45, 2.80))
        dome_p.scale = (r_p, r_p, r_p * 0.94)
        dust_lead.scale = (r_p * 1.04, r_p * 1.04, 0.95 + 0.40 * min(1.0, r_p / 4.2))
        dust_trail.scale = (max(0.25, r_p * 0.92), max(0.25, r_p * 0.92), 0.78 + 0.30 * min(1.0, r_p / 4.2))
        for o in (dome_p, dust_lead, dust_trail):
            o.keyframe_insert("scale", frame=f)
        # Keep milky opacity strictly <= 0.12 for hyper-clean supersonic refractive air-warp arc!
        for nd, val in ((sh_op, 0.115 * pw["opacity"]), (sh_gl, 0.34 * pw["opacity"]), (du_op, 0.88 * pw["dust_op"])):
            if nd is not None:
                nd.outputs[0].default_value = float(val)
                nd.outputs[0].keyframe_insert("default_value", frame=f)

    for o in (dome_p, dust_lead, dust_trail):
        SA.keyframe_visibility(o, [(1040, 1346)], total_frames=C.TOTAL_FRAMES)
    return {"primary": dome_p, "dust_sweep": dust_lead, "dust_trail": dust_trail}


def _build_suit_xray_and_anatomy(col: Any, suit_info: dict[str, Any], mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Photoreal NIH Anatomical X-Ray: translucent cranium, translucent ribs, wet rose-crimson lungs, ear canal & tympanic flex."""
    suit_root = suit_info["suit_root"]
    xray_objs: list[Any] = []
    for src in suit_info.get("xray_source_objs", []):
        cp = src.copy()
        cp.data = src.data.copy()
        cp.name = f"XRay_{src.name}"
        cp.parent = src.parent
        cp.matrix_basis = src.matrix_basis.copy()
        cp.scale = tuple(s * 1.004 for s in cp.scale)
        cp.visible_shadow = False
        BV.set_mat(cp, mats["suit_xray_shell"])
        col.objects.link(cp)
        xray_objs.append(cp)

    # Subtle translucent anatomical cranium outline (`Facing^3.8`, ZERO dark-grey head ball!) + soft thoracic backing behind spine
    cranium_outline = ANM.build_translucent_cranium_outline(col, suit_root, mats["cranium_xray"])
    bm_bk = bmesh.new()
    bmesh.ops.create_uvsphere(bm_bk, u_segments=22, v_segments=14, radius=1.0)
    bmesh.ops.delete(bm_bk, geom=[v for v in bm_bk.verts if v.co.y < -0.05], context="VERTS")
    for v in bm_bk.verts:
        v.co = Vector((-0.09 + v.co.x * 0.21, 0.16 + v.co.y * 0.08, 1.33 + v.co.z * 0.25))
    bk_thorax = BV.mesh_from_bm(col, "VFX_Thoracic_Clinical_Backing", bm_bk, [mats["clinical_backing"]], suit_root, shadow=False)

    for o in suit_info["opaque_suit_objs"] + suit_info["mannequin_objs"]:
        SA.keyframe_visibility(o, [(1, 1347), (1676, 1680)], total_frames=C.TOTAL_FRAMES)
    for o in xray_objs + [cranium_outline, bk_thorax]:
        SA.keyframe_visibility(o, [(1348, 1675)], total_frames=C.TOTAL_FRAMES)

    # Wet richly vascularized deep rose-crimson NIH HuBMAP lungs + visible bronchial tree + translucent ribcage
    lungs_root = local_roots.get("lungs") or bpy.data.objects.new("Hero_NIH_Lungs_Root", None)
    if lungs_root.name not in col.objects:
        col.objects.link(lungs_root)
    lungs_root.parent, lungs_root.location = suit_root, Vector(C.TECH_LUNGS_POS)
    lungs_root.hide_render = lungs_root.hide_viewport = False
    _, lung_meshes = _import_glb_meshes(col, "hra_human_lungs.glb", "Hero_NIH_Lungs_GLB", lungs_root, (0.0, 0.0, 0.0), (0.0, 0.0, 90.0), 1.15, ground_z0=False)
    for nm, o in lung_meshes.items():
        BV.set_mat(o, mats["lung_tissue"] if "lung" in nm.lower() else mats["bronchial_cartilage"])

    ribcage = ANM.build_translucent_ribcage(col, lungs_root, mats["ribcage_xray"])
    thorax_waves = ANM.build_directional_thorax_waves(col, lungs_root, mats["lung_pressure_glow"])

    # Photoreal anatomical ear canal + glistening translucent tympanic membrane + ossicles (ZERO cartoon pretzel/dartboard!)
    ear_root = local_roots.get("inner_ear") or bpy.data.objects.new("Hero_InnerEar_Root", None)
    if ear_root.name not in col.objects:
        col.objects.link(ear_root)
    ear_root.parent, ear_root.location = suit_root, Vector(INNER_EAR_POS)
    ear_root.rotation_euler, ear_root.scale = Euler((0.0, 0.0, math.radians(-100.0)), "XYZ"), (1.22, 1.22, 1.22)
    ear_root.hide_render = ear_root.hide_viewport = False
    _, ear_meshes = _import_glb_meshes(col, "inner_ear_labyrinth_zanatomy.glb", "Hero_ZAnatomy_InnerEar", ear_root, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 1.0, ground_z0=False)
    drum_obj, ossicles = None, []
    for nm, o in ear_meshes.items():
        if "tympanic" in nm.lower():
            BV.set_mat(o, mats["inner_ear_tissue"])
            drum_obj = o
        else:
            BV.set_mat(o, mats["inner_ear_bone"])
            if any(k in nm.lower() for k in ("malleus", "incus", "stapes")):
                ossicles.append(o)
    ear_canal, ear_waves = ANM.build_anatomical_ear_canal_and_waves(col, ear_root, mats)

    ld_a = bpy.data.lights.new("Light_EOD_Xray_Anatomy", type="AREA")
    ld_a.color, ld_a.energy, ld_a.size = (0.98, 0.94, 0.90), 0.0, 0.72
    anat_light = bpy.data.objects.new("Light_EOD_Xray_Anatomy", ld_a)
    anat_light.location = Vector((0.72, -0.88, 1.56))
    anat_light.rotation_euler = (Vector(C.TECH_LUNGS_POS) - anat_light.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(anat_light, "visible_camera"):
        anat_light.visible_camera = False
    col.objects.link(anat_light)

    xr_str = mats["suit_xray_shell"].node_tree.nodes.get("Xray_Shell_Strength")
    cr_str = mats["cranium_xray"].node_tree.nodes.get("Cranium_Xray_Strength")
    lg_str = mats["lung_pressure_glow"].node_tree.nodes.get("Lung_Stress_Glow")
    lt_gl = mats["lung_tissue"].node_tree.nodes.get("Lung_Tissue_Glow")
    er_str = mats["ear_stress_glow"].node_tree.nodes.get("Ear_Stress_Glow")
    et_gl = mats["inner_ear_tissue"].node_tree.nodes.get("Ear_Tissue_Glow")

    a_frames = sorted(set([1, 1347, 1348, 1380, 1515, 1532, 1554, 1621, 1665, 1675, 1676, 1680, C.TOTAL_FRAMES] + list(range(1348, 1676, 3)) + list(range(1540, 1670, 2))))
    for f in a_frames:
        ff = float(f)
        xf, lc, ev = C.suit_xray_factor(ff), C.lung_compression(ff), C.eardrum_vibration(ff)
        lungs_root.scale = (1.0 - 0.34 * lc, 1.0 - 0.34 * lc, 1.0 - 0.18 * lc)
        lungs_root.keyframe_insert("scale", frame=f)
        # Sweep directional translucent pressure wavefront sheets continuously +X -> -X across thorax!
        for idx, tw in enumerate(thorax_waves):
            ph = ((ff * 0.022 + idx / 3.0) % 1.0)
            tw.location = Vector((C.lerp(0.16, -0.15, ph), 0.0, 0.0))
            tw.keyframe_insert("location", frame=f)
        ear_amp = C.smoothstep(1505.0, 1545.0, ff) * (1.0 - C.smoothstep(1660.0, 1676.0, ff))
        for nd, val in (
            (xr_str, 1.15 * xf), (cr_str, 1.35 * xf), (lg_str, (0.65 + 1.55 * lc) * xf),
            (lt_gl, 0.62 * lc * xf), (er_str, (1.10 + 2.40 * abs(ev)) * ear_amp), (et_gl, 0.45 * abs(ev) * ear_amp),
        ):
            if nd is not None:
                nd.outputs[0].default_value = float(val)
                nd.outputs[0].keyframe_insert("default_value", frame=f)
        if drum_obj is not None:
            # Violent inward tympanic membrane flex under acoustic overpressure!
            drum_obj.location = Vector((-0.0038 * ev, 0.0, 0.0))
            drum_obj.scale = (1.0 + 0.24 * abs(ev), 1.0 + 0.10 * ev, 1.0 + 0.10 * ev)
            drum_obj.keyframe_insert("location", frame=f)
            drum_obj.keyframe_insert("scale", frame=f)
        for idx, oss in enumerate(ossicles):
            ev_lag = C.eardrum_vibration(ff - idx * 1.2)
            oss.rotation_euler = Euler((math.radians(16.0 * ev_lag), math.radians(12.0 * ev_lag), 0.0), "XYZ")
            oss.keyframe_insert("rotation_euler", frame=f)
        for idx, ew in enumerate(ear_waves):
            ph_e = ((ff * 0.045 + idx / 3.0) % 1.0)
            ew.location = Vector((C.lerp(0.042, 0.011, ph_e), 0.0, 0.0))
            ew.keyframe_insert("location", frame=f)
        anat_light.data.energy = float(6.2 * xf)
        anat_light.data.keyframe_insert("energy", frame=f)

    for o in list(lung_meshes.values()) + [ribcage, ear_canal] + thorax_waves + list(ear_meshes.values()) + ear_waves:
        SA.keyframe_visibility(o, [(1348, 1675)], total_frames=C.TOTAL_FRAMES)
    return {
        "xray_objs": xray_objs, "cranium": cranium_outline, "lungs_root": lungs_root, "lung_meshes": lung_meshes,
        "ear_root": ear_root, "ear_meshes": ear_meshes, "ear_rings": ear_waves, "anat_light": anat_light,
    }


def build_hero_eod_anatomy_robot(col: Any, suit_info: dict[str, Any], mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Beat 3 single clean Mach shock front + photoreal NIH anatomy + Beat 4 multi-material EOD robot."""
    import hero_eod_robot_payoff as RP

    wave = _build_overpressure_front(col, mats)
    anat = _build_suit_xray_and_anatomy(col, suit_info, mats, local_roots)
    payoff = RP.build_robot_and_safe_operator(col, mats, local_roots)
    print(f"[AnatomyRobot] Built single Mach front + concrete scour, NIH translucent anatomy & multi-material EOD robot.", flush=True)
    return {"wave": wave, "anatomy": anat, "payoff": payoff}
