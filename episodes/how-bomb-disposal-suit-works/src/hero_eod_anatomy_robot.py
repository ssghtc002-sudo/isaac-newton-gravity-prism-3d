"""hero_eod_anatomy_robot.py — Beat 3 Fresnel Mach Veil + Full-Suit In-Place X-Ray + Real Z-Anatomy Thorax & Inner Ear (<= 280 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import eod_contract as C
import hero_eod_anatomy_mesh as ANM
import hero_eod_blast_vfx as BV
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]
INNER_EAR_POS: VEC3 = (-0.016, -0.072, 1.648)
OPERATOR_SAFE_POS: VEC3 = (0.14, 4.18, 0.0)

_ZANAT_KEEP_MATS: dict[str, str] = {
    "ZAnat_Bone": "ribcage_xray",
    "ZAnat_CoverBone": "cartilage_xray",
    "ZAnat_Cartilage": "cartilage_xray",
    "ZAnat_CoverCartilage": "cartilage_xray",
    "ZAnat_Lung": "lung_tissue",
    "ZAnat_Heart": "heart_tissue",
    "ZAnat_Coronary": "heart_tissue",
    "ZAnat_Aorta": "vessel_tissue",
    "ZAnat_Vena": "vessel_tissue",
}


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


def _mesh_centroid(obj: Any) -> Vector:
    pts = [obj.matrix_basis @ v.co for v in obj.data.vertices]
    if not pts:
        return Vector((0.0, 0.0, 0.0))
    return Vector((
        0.5 * (min(p.x for p in pts) + max(p.x for p in pts)),
        0.5 * (min(p.y for p in pts) + max(p.y for p in pts)),
        0.5 * (min(p.z for p in pts) + max(p.z for p in pts)),
    ))


def _import_zanatomy_thorax(col: Any, suit_root: Any, lungs_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Import real sculpted Z-Anatomy ribs, sternum, costal cartilage, lungs & heart inside the full EOD suit."""
    z_path = ASSETS_DIR / "zanatomy_thorax.glb"
    thorax_root = bpy.data.objects.new("Hero_ZAnatomy_Thorax_Root", None)
    thorax_root.parent = suit_root
    thorax_root.location = Vector((0.012, 0.0, 0.010))
    thorax_root.rotation_euler = Euler((0.0, 0.0, math.radians(90.0)), "XYZ")
    thorax_root.scale = (1.02, 1.02, 1.02)
    col.objects.link(thorax_root)

    heart_pivot = bpy.data.objects.new("Hero_ZAnat_Heart_Pivot", None)
    heart_pivot.parent = thorax_root
    col.objects.link(heart_pivot)

    lung_meshes: dict[str, Any] = {}
    heart_meshes: list[Any] = []
    skeleton_meshes: list[Any] = []
    if not z_path.is_file():
        raise FileNotFoundError(f"Missing required Z-Anatomy thorax GLB: {z_path}")

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(z_path))
    new_objs = [o for o in bpy.data.objects if o not in before]
    non_mesh_objs = [o for o in new_objs if o.type != "MESH"]
    kept: dict[str, Any] = {}
    for obj in [o for o in new_objs if o.type == "MESH"]:
        base_nm = obj.name.split(".")[0]
        if base_nm not in _ZANAT_KEEP_MATS:
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        mw = obj.matrix_world.copy()
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
        obj.parent, obj.matrix_parent_inverse, obj.matrix_basis = thorax_root, Matrix.Identity(4), mw
        obj.visible_shadow = False
        BV.set_mat(obj, mats[_ZANAT_KEEP_MATS[base_nm]])
        for p in obj.data.polygons:
            p.use_smooth = True
        kept[base_nm] = obj
    for obj in non_mesh_objs:
        bpy.data.objects.remove(obj, do_unlink=True)

    if "ZAnat_Lung" in kept:
        lo = kept["ZAnat_Lung"]
        rot_m = Matrix.Rotation(math.radians(90.0), 4, "Z") @ Matrix.Diagonal((1.02, 1.02, 1.02, 1.0))
        lc = _mesh_centroid(lo)
        lo.parent, lo.matrix_parent_inverse = lungs_root, Matrix.Identity(4)
        lo.matrix_basis = rot_m @ Matrix.Translation(-lc) @ lo.matrix_basis
        lung_meshes["ZAnat_Lung"] = lo

    if "ZAnat_Heart" in kept:
        hc = _mesh_centroid(kept["ZAnat_Heart"])
        heart_pivot.location = hc
        for k in ("ZAnat_Heart", "ZAnat_Coronary"):
            if k in kept:
                ho = kept[k]
                ho.parent, ho.matrix_parent_inverse = heart_pivot, Matrix.Identity(4)
                ho.matrix_basis = Matrix.Translation(-hc) @ ho.matrix_basis
                heart_meshes.append(ho)

    # Augment with real NIH HuBMAP HRA trachea & full branching bronchial tree (`hra_human_lungs.glb`)
    trach_path = ASSETS_DIR / "hra_human_lungs.glb"
    if trach_path.is_file():
        _, t_m = _import_glb_meshes(col, "hra_human_lungs.glb", "Hero_HRA_BronchialTree", lungs_root, (0.0, 0.0, 0.032), (0.0, 0.0, 90.0), 0.96, ground_z0=False)
        for nm, o in t_m.items():
            if any(k in nm.lower() for k in ("bronch", "trachea", "cartilage")):
                o.visible_shadow = False
                BV.set_mat(o, mats["bronchial_cartilage"])
                skeleton_meshes.append(o)
            else:
                o.hide_render = o.hide_viewport = True

    hra_h_path = ASSETS_DIR / "hra_human_heart.glb"
    if hra_h_path.is_file() and not heart_meshes:
        _, h_m = _import_glb_meshes(col, "hra_human_heart.glb", "Hero_HRA_Heart", heart_pivot, (0.0, 0.0, 0.0), (0.0, 0.0, 90.0), 1.0, ground_z0=False)
        for o in h_m.values():
            o.visible_shadow = False
            BV.set_mat(o, mats["heart_tissue"])
            heart_meshes.append(o)

    for k in ("ZAnat_Bone", "ZAnat_CoverBone", "ZAnat_Cartilage", "ZAnat_CoverCartilage", "ZAnat_Aorta", "ZAnat_Vena"):
        if k in kept:
            skeleton_meshes.append(kept[k])

    return {
        "thorax_root": thorax_root, "heart_pivot": heart_pivot,
        "lung_meshes": lung_meshes, "heart_meshes": heart_meshes, "skeleton_meshes": skeleton_meshes,
    }


def _build_overpressure_front(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Single feathered optical Mach shockfront + billowing rooster-tail dust plumes + Mach collar + 72 gravel chips."""
    dome_origin = (C.BOMB_POS[0], C.BOMB_POS[1], 0.0)
    dome_p = BV.mesh_from_bm(col, "VFX_Mach_Dome_Primary", ANM.build_hemispherical_shock_dome_bm(96, 40), [mats["overpressure_ring"]], loc=dome_origin, shadow=False)
    puff_root = bpy.data.objects.new("VFX_Mach_DustPuff_Root", None)
    puff_root.location = Vector(dome_origin)
    col.objects.link(puff_root)
    dust_puffs, cond_puffs = ANM.build_mach_dust_puffs(col, puff_root, mats)
    gravel_chips = ANM.build_mach_gravel_chips(col, mats)

    haze_lobes = ((0.0, 0.0, 0.0, 0.85), (-0.42, 0.22, 0.28, 0.65), (0.36, -0.18, 0.44, 0.62))
    haze_obj = BV.mesh_from_bm(col, "VFX_Mach_RightEdge_Haze", BV._build_billowing_cloud_bm(haze_lobes, subdiv=3, sink_floor_z=-0.05), [mats["clearing_smoke"]], loc=(3.25, 0.85, 0.92), shadow=False)
    haze_obj.scale = (1.65, 1.25, 1.35)
    SA.keyframe_visibility(haze_obj, [(1040, 1346)], total_frames=C.TOTAL_FRAMES)

    sh_op = mats["overpressure_ring"].node_tree.nodes.get("Shock_Opacity")
    sh_gl = mats["overpressure_ring"].node_tree.nodes.get("Shock_Glow")
    du_op = mats["mach_ground_dust"].node_tree.nodes.get("Dust_Opacity")
    dv_op = mats["mach_dust_veil"].node_tree.nodes.get("Dust_Opacity")
    frames = sorted(set([1, 1039, 1040, 1140, 1238, 1239, 1265, 1320, 1346, 1348, 1680, C.TOTAL_FRAMES] + list(range(1040, 1348, 4))))
    for f in frames:
        pw = C.pressure_wave_state(float(f))
        r_p = max(0.35, C.BOMB_POS[0] - C.clamp(pw["front_x"], -0.45, 2.80))
        dome_p.scale = (r_p, r_p, r_p * 0.94)
        puff_root.scale = (r_p * 1.02, r_p * 1.02, 1.15 + 0.42 * min(1.0, r_p / 4.2))
        for o in (dome_p, puff_root):
            o.keyframe_insert("scale", frame=f)
        for nd, val in ((sh_op, 0.13 * pw["opacity"]), (sh_gl, 0.28 * pw["opacity"]), (du_op, 0.90 * pw["dust_op"]), (dv_op, 0.34 * pw["dust_op"])):
            if nd is not None:
                nd.outputs[0].default_value = float(val)
                nd.outputs[0].keyframe_insert("default_value", frame=f)

    for o in [dome_p] + dust_puffs + cond_puffs:
        SA.keyframe_visibility(o, [(1040, 1346)], total_frames=C.TOTAL_FRAMES)
    return {"primary": dome_p, "dust_puffs": dust_puffs, "cond_puffs": cond_puffs, "gravel": gravel_chips, "right_haze": haze_obj}


def _build_suit_xray_and_anatomy(col: Any, suit_info: dict[str, Any], mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Razor-sharp Z-Anatomy thorax/heart/lungs/bronchi + real translucent skull + golden cochlea + thin shock ripples."""
    suit_root = suit_info["suit_root"]
    xray_objs: list[Any] = []
    for src in suit_info.get("xray_source_objs", []):
        if src is None or src.type != "MESH" or src.data is None:
            continue
        if src.name == "EOD_Torso_Backpack":
            import hero_eod_suit_parts as SP
            bm_tx = bmesh.new()
            SP.add_tapered_seg(bm_tx, (-0.008, 0.0, 0.82), (0.016, 0.0, 1.45), (0.148, 0.198), (0.168, 0.232), segs=44, rings=24, bulge=0.055, flat_fac=0.04, baffle_grooves=0)
            bmesh.ops.recalc_face_normals(bm_tx, faces=list(bm_tx.faces))
            cp = SP.add_subsurf(BV.mesh_from_bm(col, "XRay_EOD_Torso_Backpack", bm_tx, [mats["suit_xray_shell"]], src.parent, tuple(src.location), shadow=False), 1)
            xray_objs.append(cp)
            continue
        cp = src.copy()
        cp.data = src.data.copy()
        cp.name = f"XRay_{src.name}"
        cp.parent = src.parent
        cp.matrix_basis = src.matrix_basis.copy()
        cp.visible_shadow = False
        BV.set_mat(cp, mats["suit_xray_shell"])
        col.objects.link(cp)
        xray_objs.append(cp)

    skull_objs = ANM.load_xray_anatomical_skull(col, suit_root, mats["cranium_xray"])
    for o in suit_info["opaque_suit_objs"] + suit_info["mannequin_objs"]:
        if o.name == "EOD_Arm_Glove_L":
            SA.keyframe_visibility(o, [(1, 1347), (1676, 1680)], total_frames=C.TOTAL_FRAMES)
        elif o.name == "EOD_Arm_Glove_L_Beat4Fist":
            SA.keyframe_visibility(o, [(1681, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        else:
            SA.keyframe_visibility(o, [(1, 1347), (1676, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for o in xray_objs + skull_objs:
        SA.keyframe_visibility(o, [(1348, 1675)], total_frames=C.TOTAL_FRAMES)

    lungs_root = local_roots.get("lungs") or bpy.data.objects.new("Hero_NIH_Lungs_Root", None)
    if lungs_root.name not in col.objects:
        col.objects.link(lungs_root)
    lungs_root.parent, lungs_root.location = suit_root, Vector(C.TECH_LUNGS_POS)
    lungs_root.hide_render = lungs_root.hide_viewport = False
    z_info = _import_zanatomy_thorax(col, suit_root, lungs_root, mats)
    lung_meshes, heart_meshes, heart_pivot = z_info["lung_meshes"], z_info["heart_meshes"], z_info["heart_pivot"]
    baro_waves = ANM.build_barotrauma_pressure_waves(col, suit_root, mats)
    trachea_stem = ANM.build_xray_trachea_stem(col, suit_root, mats["trachea_cartilage"])

    # Real Z-Anatomy Inner Ear (luminous golden-amber cochlea/semicircular canals + flexing crimson eardrum!)
    ear_root = local_roots.get("inner_ear") or bpy.data.objects.new("Hero_InnerEar_Root", None)
    if ear_root.name not in col.objects:
        col.objects.link(ear_root)
    ear_root.parent, ear_root.location = suit_root, Vector(INNER_EAR_POS)
    ear_root.rotation_euler, ear_root.scale = Euler((0.0, 0.0, math.radians(-90.0)), "XYZ"), (1.88, 1.88, 1.88)
    ear_root.hide_render = ear_root.hide_viewport = False
    _, ear_meshes = _import_glb_meshes(col, "inner_ear_labyrinth_zanatomy.glb", "Hero_ZAnatomy_InnerEar", ear_root, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 1.0, ground_z0=False)
    drum_obj, ossicles = None, []
    for nm, o in ear_meshes.items():
        o.visible_shadow = False
        if "tympanic" in nm.lower():
            BV.set_mat(o, mats["inner_ear_tissue"])
            drum_obj = o
        else:
            BV.set_mat(o, mats["inner_ear_bone"])
            if any(k in nm.lower() for k in ("malleus", "incus", "stapes")):
                ossicles.append(o)
    ear_canal, ear_waves = ANM.build_anatomical_ear_canal_and_waves(col, ear_root, mats)

    ld_a = bpy.data.lights.new("Light_EOD_Xray_Anatomy", type="AREA")
    ld_a.color, ld_a.energy, ld_a.size = (1.0, 0.96, 0.92), 0.0, 1.25
    anat_light = bpy.data.objects.new("Light_EOD_Xray_Anatomy", ld_a)
    anat_light.location = Vector((0.92, -1.12, 1.56))
    anat_light.rotation_euler = (Vector(C.TECH_LUNGS_POS) - anat_light.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    for attr in ("visible_camera", "visible_glossy", "visible_transmission"):
        if hasattr(anat_light, attr):
            setattr(anat_light, attr, False)
    col.objects.link(anat_light)

    xr_str = mats["suit_xray_shell"].node_tree.nodes.get("Xray_Shell_Strength")
    ec_cstr = mats["ear_canal_xray"].node_tree.nodes.get("EarCanal_Xray_Strength")
    bw_str = mats["barotrauma_wave"].node_tree.nodes.get("Barotrauma_Wave_Glow")
    lt_gl = mats["lung_tissue"].node_tree.nodes.get("Lung_Tissue_Glow")
    ht_gl = mats["heart_tissue"].node_tree.nodes.get("Heart_Tissue_Glow")
    vs_gl = mats["vessel_tissue"].node_tree.nodes.get("Vessel_Tissue_Glow")
    br_gl = mats["bronchial_cartilage"].node_tree.nodes.get("Bronchi_Glow")
    tr_gl = mats["trachea_cartilage"].node_tree.nodes.get("Trachea_Glow")
    er_str = mats["ear_stress_glow"].node_tree.nodes.get("Ear_Stress_Glow")
    et_gl = mats["inner_ear_tissue"].node_tree.nodes.get("Ear_Tissue_Glow")
    ec_gl = mats["inner_ear_bone"].node_tree.nodes.get("Ear_Cochlea_Glow")

    a_frames = sorted(set([1, 1347, 1348, 1380, 1515, 1532, 1554, 1621, 1665, 1675, 1676, 1680, C.TOTAL_FRAMES] + list(range(1348, 1676, 3)) + list(range(1540, 1670, 2))))
    for f in a_frames:
        ff = float(f)
        xf, lc, ev = C.suit_xray_factor(ff), C.lung_compression(ff), C.eardrum_vibration(ff)
        lungs_root.scale = (1.0 - 0.14 * lc, 1.0 - 0.14 * lc, 1.0 - 0.08 * lc)
        lungs_root.keyframe_insert("scale", frame=f)
        beat = 1.0 + 0.055 * max(0.0, math.sin(ff * 0.125) ** 4)
        heart_pivot.scale = (beat, beat, beat)
        heart_pivot.keyframe_insert("scale", frame=f)
        for idx, bw in enumerate(baro_waves):
            if idx < 4:
                ph = ((ff * 0.022 + idx * 0.25) % 1.0)
                bw.location = Vector((C.lerp(0.096, -0.016, ph), 0.0, 1.320))
            else:
                ph_e = ((ff * 0.034 + (idx - 4) * 0.50) % 1.0)
                bw.location = Vector((C.lerp(0.08, -0.02, ph_e), -0.072, 1.648))
            bw.keyframe_insert("location", frame=f)
        ear_amp = C.smoothstep(1465.0, 1515.0, ff) * (1.0 - C.smoothstep(1660.0, 1676.0, ff))
        for nd, val in (
            (xr_str, 1.18 * xf), (ec_cstr, 0.72 * xf), (bw_str, (3.1 + 1.3 * lc) * xf),
            (lt_gl, (1.15 + 0.55 * lc) * xf), (ht_gl, (1.35 + 0.75 * lc) * xf), (vs_gl, 0.36 * xf),
            (br_gl, 1.18 * xf), (tr_gl, 0.85 * xf), (er_str, (4.4 + 2.8 * abs(ev)) * ear_amp),
            (et_gl, (1.85 + 1.45 * abs(ev)) * xf), (ec_gl, (1.60 + 0.65 * abs(ev)) * xf),
        ):
            if nd is not None:
                nd.outputs[0].default_value = float(val)
                nd.outputs[0].keyframe_insert("default_value", frame=f)
        if drum_obj is not None:
            drum_obj.location = Vector((-0.0046 * ev, 0.0, 0.0))
            drum_obj.scale = (1.0 + 0.30 * abs(ev), 1.0 + 0.12 * ev, 1.0 + 0.12 * ev)
            drum_obj.keyframe_insert("location", frame=f)
            drum_obj.keyframe_insert("scale", frame=f)
        for idx, oss in enumerate(ossicles):
            ev_lag = C.eardrum_vibration(ff - idx * 1.2)
            oss.rotation_euler = Euler((math.radians(14.0 * ev_lag), math.radians(10.0 * ev_lag), 0.0), "XYZ")
            oss.keyframe_insert("rotation_euler", frame=f)
        for idx, ew in enumerate(ear_waves):
            ph_e = ((ff * 0.042 + idx / 3.0) % 1.0)
            ew.location = Vector((C.lerp(0.034, 0.011, ph_e), 0.0, 0.0))
            ew.keyframe_insert("location", frame=f)
        anat_light.data.energy = float(64.0 * xf)
        anat_light.data.keyframe_insert("energy", frame=f)

    anat_all = list(lung_meshes.values()) + heart_meshes + z_info["skeleton_meshes"] + [trachea_stem, ear_canal] + baro_waves + list(ear_meshes.values()) + ear_waves
    for o in anat_all:
        SA.keyframe_visibility(o, [(1348, 1675)], total_frames=C.TOTAL_FRAMES)
    return {
        "xray_objs": xray_objs, "cranium": skull_objs[0], "skull_objs": skull_objs, "lungs_root": lungs_root, "lung_meshes": lung_meshes,
        "heart_meshes": heart_meshes, "ear_root": ear_root, "ear_meshes": ear_meshes, "ear_rings": ear_waves, "baro_waves": baro_waves, "anat_light": anat_light,
    }


def build_hero_eod_anatomy_robot(col: Any, suit_info: dict[str, Any], mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Beat 3 Single Feathered Mach Front + Real X-Ray Skull/Thorax/Ear + Beat 4 clearing smoke payoff."""
    import hero_eod_robot_payoff as RP

    wave = _build_overpressure_front(col, mats)
    anat = _build_suit_xray_and_anatomy(col, suit_info, mats, local_roots)
    payoff = RP.build_robot_and_safe_operator(col, mats, local_roots)
    print(f"[AnatomyRobot] Built V2.6 X-ray ({len(anat['xray_objs'])} shells, {len(anat['skull_objs'])} skull parts) + Z-Anatomy Thorax & Golden Cochlea.", flush=True)
    return {"wave": wave, "anatomy": anat, "payoff": payoff}
