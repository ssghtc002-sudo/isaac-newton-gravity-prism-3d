"""p22_env_props_teardown.py — S3-22 Arctic Cryo-Lab, Clean Wall Sightlines, Gunmetal Vise & Crystal Ice (<= 240L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any, Sequence

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import p22_ice_fracture as P22FRAC  # noqa: E402
import p22_ice_shaders as P22SH  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_wave4_sets as W4SET  # noqa: E402
import studio_wave4_shaders as W4SH  # noqa: E402


def _add_box(bm: Any, loc: Sequence[float], size: Sequence[float], rot: Sequence[float] = (0.0, 0.0, 0.0), mi: int = 0) -> None:
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0))
    vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index = mi


def _add_cyl(bm: Any, loc: Sequence[float], rad: float, depth: float, rot: Sequence[float] = (0.0, 0.0, 0.0), segs: int = 32, mi: int = 0) -> None:
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=depth, matrix=m)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index = mi


def _finish_bm(col: Any, name: str, bm: Any, mats: Sequence[Any], smooth: bool | None = True, loc: Sequence[float] = (0.0, 0.0, 0.0)) -> Any:
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if smooth is not None:
        for f in bm.faces: f.smooth = bool(smooth)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = Vector(loc)
    col.objects.link(ob)
    return ob


def _clean_room_sightlines() -> None:
    """Remove stray bright white wall-switch/outlet panels behind Glock (f1..4, 414..416, 525..530) & cutaway left edge."""
    for nm in ("Env_W4_LightSwitch", "Env_W4_Outlet_Left", "Env_W4_Outlet_Back"):
        if (ob := bpy.data.objects.get(nm)) is not None:
            bpy.data.objects.remove(ob, do_unlink=True)
    for mnm, rgb in (("Mat_Env_W4_Trim", (0.12, 0.15, 0.19, 1.0)), ("Mat_Env_W4_WallPlate", (0.05, 0.06, 0.075, 1.0))):
        if (mat := bpy.data.materials.get(mnm)) is not None and mat.node_tree:
            for nd in mat.node_tree.nodes:
                if nd.type == "BSDF_PRINCIPLED" and not nd.inputs["Base Color"].is_linked:
                    nd.inputs["Base Color"].default_value = rgb
                elif nd.type == "MIX" and nd.data_type == "RGBA" and not nd.inputs[6].is_linked:
                    nd.inputs[6].default_value = rgb


def _build_cryo_bench_and_vise(col: Any, C: Any, m_bench: Any, m_gun: Any, m_hw: Any, m_rub: Any) -> dict[str, Any]:
    """Dark brushed cryo-steel bench (Y=-1.56..+0.52, Z=0.880) + dark gunmetal cryo-vise (generous rear hand clearance)."""
    for nm in ("Env_W4_BenchTop", "Env_W4_BenchFrame"):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    bz, bw, y0, y1 = float(C.Z_BENCH), 0.90, -1.56, 0.52
    cy, bd, top_t = 0.5 * (y0 + y1), y1 - y0, 0.050

    bm_top = bmesh.new()
    _add_box(bm_top, (0.0, cy, bz - 0.5 * top_t), (bw, bd, top_t), mi=0)
    for sx in (-1.0, 1.0): _add_box(bm_top, (sx * (0.5 * bw - 0.008), cy, bz + 0.002), (0.014, bd - 0.02, 0.004), mi=1)
    for sy in (y0 + 0.008, y1 - 0.008): _add_box(bm_top, (0.0, sy, bz + 0.002), (bw - 0.02, 0.014, 0.004), mi=1)
    bmesh.ops.bevel(bm_top, geom=list(bm_top.edges), offset=0.0025, segments=2, affect="EDGES", clamp_overlap=True)
    bench_top = _finish_bm(col, "Env_P22_CryoBenchTop", bm_top, [m_bench, m_hw], smooth=False)

    bm_fr = bmesh.new()
    lx, ly0, ly1, leg_h = 0.5 * bw - 0.075, y0 + 0.09, y1 - 0.09, bz - top_t - 0.018
    for sx in (-lx, lx):
        for sy in (ly0, 0.5 * (ly0 + ly1), ly1):
            _add_box(bm_fr, (sx, sy, 0.009), (0.072, 0.072, 0.018), mi=1)
            _add_box(bm_fr, (sx, sy, 0.018 + 0.5 * leg_h), (0.048, 0.048, leg_h), mi=0)
        _add_box(bm_fr, (sx, cy, bz - top_t - 0.030), (0.036, ly1 - ly0, 0.060), mi=0)
        _add_box(bm_fr, (sx, cy, 0.21), (0.032, ly1 - ly0, 0.036), mi=0)
    for sy in (ly0, ly1):
        _add_box(bm_fr, (0.0, sy, bz - top_t - 0.030), (2.0 * lx, 0.036, 0.060), mi=0)
        _add_box(bm_fr, (0.0, sy, 0.21), (2.0 * lx, 0.032, 0.036), mi=0)
    bmesh.ops.bevel(bm_fr, geom=list(bm_fr.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
    bench_frame = _finish_bm(col, "Env_P22_CryoBenchFrame", bm_fr, [m_gun, m_rub], smooth=False)

    bm_v = bmesh.new()
    _add_box(bm_v, (0.0, 0.155, bz + 0.012), (0.410, 0.696, 0.024), mi=0)
    _add_box(bm_v, (0.0, 0.155, bz + 0.056), (0.310, 0.626, 0.064), mi=0)
    _add_box(bm_v, (0.0, 0.155, bz + 0.0915), (0.302, 0.614, 0.007), mi=1)  # Dark neoprene saddle top at Z=0.975 exact
    for sx in (-0.182, 0.182): _add_cyl(bm_v, (sx, 0.155, bz + 0.048), 0.011, 0.680, rot=(0.5 * math.pi, 0.0, 0.0), segs=24, mi=2)
    for bx in (-0.178, 0.178):
        for by in (-0.16, 0.155, 0.47): _add_cyl(bm_v, (bx, by, bz + 0.027), 0.009, 0.008, segs=6, mi=2)
    _add_box(bm_v, (-0.166, 0.155, bz + 0.105), (0.026, 0.560, 0.036), mi=0)
    _add_box(bm_v, (-0.153, 0.155, bz + 0.105), (0.004, 0.540, 0.030), mi=1)
    bmesh.ops.bevel(bm_v, geom=list(bm_v.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
    vise_base = _finish_bm(col, "Prop_P22_CryoViseBase", bm_v, [m_gun, m_rub, m_hw], smooth=False)

    bm_r = bmesh.new()
    _add_box(bm_r, (0.0, C.Y_SLAB6_CTR, 0.985), (0.268, 0.164, 0.020), mi=1)
    for sx in (-0.140, 0.140): _add_box(bm_r, (sx, C.Y_SLAB6_CTR, 1.015), (0.018, 0.150, 0.056), mi=0)
    bmesh.ops.bevel(bm_r, geom=list(bm_r.edges), offset=0.0015, segments=2, affect="EDGES", clamp_overlap=True)
    slab_cradle = _finish_bm(col, "Prop_P22_Slab6Cradle", bm_r, [m_gun, m_rub], smooth=False)
    SA.keyframe_visibility(slab_cradle, [(1, 416)], total_frames=C.STACK_DROP_FRAME)

    bm_j = bmesh.new()
    _add_box(bm_j, (0.0, 0.155, bz + 0.105), (0.024, 0.520, 0.034), mi=0)
    _add_cyl(bm_j, (0.044, 0.155, bz + 0.105), 0.008, 0.080, rot=(0.0, 0.5 * math.pi, 0.0), segs=20, mi=1)
    _add_cyl(bm_j, (0.084, 0.155, bz + 0.105), 0.006, 0.092, rot=(0.5 * math.pi, 0.0, 0.0), segs=18, mi=1)
    bmesh.ops.bevel(bm_j, geom=list(bm_j.edges), offset=0.0015, segments=2, affect="EDGES", clamp_overlap=True)
    vise_jaw = _finish_bm(col, "Prop_P22_CryoViseJawR", bm_j, [m_gun, m_hw], smooth=False)
    for fr in (417, 446, 470, 496, 516, 574, 1115, C.TOTAL_FRAMES):
        vise_jaw.location = Vector((0.205 - 0.043 * C.vise_clamp_progress(float(fr)), 0.0, 0.0))
        vise_jaw.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(vise_jaw, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(vise_jaw, [(417, 574), (1115, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)
    return {"bench_top": bench_top, "bench_frame": bench_frame, "vise_objs": [vise_base, slab_cradle, vise_jaw]}


def _build_cryo_lab_dressing(col: Any, m_bench: Any, m_hw: Any, m_rub: Any, m_ice: Any) -> dict[str, Any]:
    """Rear cryo-freezer door + right-wall cryo gauge (ZERO LEDs behind hero cheek/neck!) + subtle -X wall cryo ribs."""
    m_led = P22SH.make_emissive_mat("Mat_P22_CryoLED", (0.20, 0.78, 1.0), 0.95)
    m_glow = P22SH.make_emissive_mat("Mat_P22_FreezerInterior", (0.16, 0.50, 0.85), 0.65)
    m_dark = W4SH.build_vulcanized_rubber_mat("Mat_P22_GaugeFace", (0.010, 0.014, 0.018))

    bm_d = bmesh.new()
    for loc, sz, mi in (
        ((0.82, 2.31, 1.09), (1.06, 0.06, 2.18), 1), ((0.82, 2.27, 1.09), (0.96, 0.08, 2.08), 0),
        ((0.82, 2.226, 0.28), (0.92, 0.010, 0.42), 2), ((0.42, 2.20, 1.06), (0.055, 0.055, 0.28), 2),
    ):
        _add_box(bm_d, loc, sz, mi=mi)
    _add_cyl(bm_d, (0.42, 2.16, 1.06), 0.014, 0.22, segs=20, mi=2)
    for hz in (0.42, 1.08, 1.74): _add_box(bm_d, (1.28, 2.22, hz), (0.14, 0.045, 0.055), mi=2)
    for py, rd, dp, mi in ((2.23, 0.165, 0.022, 1), (2.235, 0.140, 0.012, 3), (2.248, 0.132, 0.008, 4)):
        _add_cyl(bm_d, (0.82, py, 1.56), rd, dp, rot=(0.5 * math.pi, 0.0, 0.0), segs=36, mi=mi)
    bmesh.ops.bevel(bm_d, geom=list(bm_d.edges), offset=0.0025, segments=2, affect="EDGES", clamp_overlap=True)
    freezer = _finish_bm(col, "Env_P22_CryoFreezerDoor", bm_d, [m_bench, m_rub, m_hw, m_ice, m_glow], smooth=False)

    # Relocated to X=+1.68 (beside freezer door) -> 100% clear of hero cheek/neck/ear on f75..126, 417..524, 1115..1284!
    bm_g = bmesh.new()
    _add_box(bm_g, (1.68, 2.30, 1.56), (0.34, 0.07, 0.24), mi=0)
    _add_box(bm_g, (1.68, 2.262, 1.58), (0.28, 0.012, 0.13), mi=1)
    for i in range(6): _add_box(bm_g, (1.58 + i * 0.036, 2.254, 1.58), (0.022, 0.004, 0.030 + 0.008 * i), mi=3)
    _add_cyl(bm_g, (1.98, 2.29, 1.56), 0.072, 0.045, rot=(0.5 * math.pi, 0.0, 0.0), segs=32, mi=2)
    _add_cyl(bm_g, (1.98, 2.265, 1.56), 0.060, 0.006, rot=(0.5 * math.pi, 0.0, 0.0), segs=32, mi=1)
    _add_box(bm_g, (1.98, 2.259, 1.578), (0.006, 0.004, 0.044), rot=(0.0, 0.45, 0.0), mi=3)
    for px in (1.60, 1.76, 1.98): _add_cyl(bm_g, (px, 2.30, 2.24), 0.016, 1.24, segs=20, mi=2)
    bmesh.ops.bevel(bm_g, geom=list(bm_g.edges), offset=0.0015, segments=2, affect="EDGES", clamp_overlap=True)
    gauge = _finish_bm(col, "Env_P22_CryoGaugeUnit", bm_g, [m_bench, m_dark, m_hw, m_led], smooth=False)

    # Subtle industrial cryo-wall structural ribs & overhead coolant pipe along -X wall (gives clean depth on Rewind f405 & Cutaway)
    bm_w = bmesh.new()
    for py in (-2.05, -1.25, -0.45, 0.35, 1.15, 1.95):
        _add_box(bm_w, (-2.385, py, 1.45), (0.030, 0.055, 2.74), mi=0)
    for pz in (0.92, 2.24):
        _add_box(bm_w, (-2.382, -0.12, pz), (0.024, 4.70, 0.042), mi=1)
    _add_cyl(bm_w, (-2.34, -0.12, 2.38), 0.026, 4.70, rot=(0.5 * math.pi, 0.0, 0.0), segs=20, mi=1)
    bmesh.ops.bevel(bm_w, geom=list(bm_w.edges), offset=0.0018, segments=1, affect="EDGES", clamp_overlap=True)
    west_wall = _finish_bm(col, "Env_P22_WestCryoWallTrim", bm_w, [m_bench, m_hw], smooth=False)
    return {"freezer_objs": [freezer], "gauge_objs": [gauge], "west_wall_objs": [west_wall]}


def _balance_room_lights_for_ice(col: Any, env: dict[str, Any], C: Any) -> Any:
    """Keep studio/clamp/wall lighting brightly matched to f=574 across f=575..1114 (zero 2-stop drop & zero ice glare cards!)."""
    lights = env.get("lights") or {}
    specs = (("key", 92.0, 0.14), ("rim", 54.0, 0.35), ("fill", 11.0, 0.0), ("hero_base_key", 24.0, 0.0))
    for key, e_main, spec_fac in specs:
        ob = lights.get(key)
        if ob is None or ob.data is None: continue
        ob.visible_transmission = False
        ob.visible_glossy = False
        if hasattr(ob.data, "specular_factor"): ob.data.specular_factor = float(spec_fac)
        ob.data.energy = float(e_main)
    if (bw := bpy.data.objects.get("L_W4_BackWallWash")) is not None and bw.data is not None:
        bw.visible_transmission = bw.visible_glossy = False
        bw.data.energy = 22.0

    # Soft diffuse-only cool arctic wash on -X cryo wall (ZERO specular glare card; crisp concrete read through optical ice!)
    nm = "L_P22_WestWallCryoWash"
    if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new(f"{nm}_Data", type="AREA")
    ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", 2.8, 1.4, 28.0
    for a, v in (("use_temperature", True), ("temperature", 6600.0), ("color", (1.0, 1.0, 1.0)),
                 ("spread", math.radians(92.0)), ("diffuse_factor", 1.0), ("specular_factor", 0.0)):
        if hasattr(ld, a): setattr(ld, a, v)
    lo = bpy.data.objects.new(nm, ld)
    loc, tgt = Vector((-0.85, -0.30, 1.95)), Vector((-2.38, -0.30, 1.25))
    lo.location, lo.rotation_euler = loc, (tgt - loc).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
    if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
    col.objects.link(lo)
    # Cutaway-only (+1.5 EV on f=575..612) diffuse wall boost & studio fill: 0W/hidden outside f=575..1114 (ZERO impact on locked Act 1/Act 6!)
    cut_lights: list[Any] = [lo]
    for c_nm, szx, szy, kelv, spr, loc_v, tgt_v, e_kfs in (
        ("L_P22_CutawayWallBoost", 3.6, 1.8, 6600.0, 105.0, (-0.45, 0.15, 1.72), (-2.38, 0.15, 1.25),
         ((1, 0.0), (574, 0.0), (575, 96.0), (612, 96.0), (656, 68.0), (1114, 68.0), (1115, 0.0), (C.TOTAL_FRAMES, 0.0))),
        ("L_P22_CutawayStudioFill", 2.2, 1.4, 5600.0, 82.0, (1.35, -0.55, 1.85), (0.0, 0.15, 1.05),
         ((1, 0.0), (574, 0.0), (575, 48.0), (612, 48.0), (660, 22.0), (1114, 22.0), (1115, 0.0), (C.TOTAL_FRAMES, 0.0))),
    ):
        if (old_c := bpy.data.objects.get(c_nm)) is not None: bpy.data.objects.remove(old_c, do_unlink=True)
        ld_c = bpy.data.lights.new(f"{c_nm}_Data", type="AREA")
        ld_c.shape, ld_c.size, ld_c.size_y, ld_c.energy = "RECTANGLE", szx, szy, 0.0
        for a, v in (("use_temperature", True), ("temperature", kelv), ("color", (1.0, 1.0, 1.0)),
                     ("spread", math.radians(spr)), ("diffuse_factor", 1.0), ("specular_factor", 0.0)):
            if hasattr(ld_c, a): setattr(ld_c, a, v)
        lo_c = bpy.data.objects.new(c_nm, ld_c)
        lo_c.location = Vector(loc_v)
        lo_c.rotation_euler = (Vector(tgt_v) - Vector(loc_v)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo_c.visible_camera = lo_c.visible_glossy = lo_c.visible_transmission = False
        if hasattr(lo_c, "visible_volume_scatter"): lo_c.visible_volume_scatter = False
        col.objects.link(lo_c)
        for fr, en in e_kfs:
            ld_c.energy = float(en); ld_c.keyframe_insert("energy", frame=int(fr))
        SA.set_fcurve_interp(ld_c, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(ld_c, "CONSTANT", frames=[574, 1114])
        SA.keyframe_visibility(lo_c, [(575, 1114)], total_frames=C.STACK_DROP_FRAME)
        cut_lights.append(lo_c)
    return cut_lights


def build_p22_env_props_teardown(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Assemble S3-22 dark arctic cryo-lab, gunmetal vise, ultra-clear optical ice, gritty slush & 3D glass fractures."""
    env = W4SET.build_wave4_room_shell(
        scene, col, preset="cold_storage",
        room_bounds=(C.ROOM_X_MIN, C.ROOM_X_MAX, C.ROOM_Y_MIN, C.ROOM_Y_MAX, C.ROOM_Z_MIN, C.ROOM_Z_MAX),
        bench_z=C.Z_BENCH, bench_rgb=(0.04, 0.05, 0.06), wall_rgb=(0.048, 0.074, 0.108), floor_rgb=(0.030, 0.036, 0.045),
        hdri_name="studio_small_09", hdri_str=0.30, key_kelvin=4800.0, rim_kelvin=7200.0,
        key_w=92.0, rim_w=54.0, key_pos=(-1.05, -0.72, 2.08), rim_pos=(1.32, 1.05, 1.98),
        target_pos=(0.0, C.Y_BLOCK24_CTR, C.Z_LINE), is_outdoor=False,
    )
    _clean_room_sightlines()
    west_wash = _balance_room_lights_for_ice(col, env, C)
    ref = bpy.data.objects.new("Ref_P22_CryoLocalRoot", None); col.objects.link(ref)
    m_bench = P22SH.make_dark_gunmetal_mat("Mat_P22_CryoBenchSteel", (0.034, 0.040, 0.048), metallic=0.92, rough=0.38, aniso=0.45, ref_obj=ref)
    m_gun = P22SH.make_dark_gunmetal_mat("Mat_P22_GunmetalVise", (0.028, 0.032, 0.038), metallic=0.92, rough=0.32, aniso=0.45, ref_obj=ref)
    m_hw = P22SH.make_dark_gunmetal_mat("Mat_P22_DarkChromeHW", (0.14, 0.16, 0.19), metallic=0.92, rough=0.24, aniso=0.38, ref_obj=ref)
    m_rub = W4SH.build_vulcanized_rubber_mat("Mat_P22_CryoNeoprene", (0.010, 0.012, 0.015), ref_obj=ref)
    m_ice6 = P22SH.make_arctic_ice_mat("Mat_P22_IceSlab6", ref, density=1.9, vol_rgb=(0.42, 0.84, 1.0))
    m_ice24 = P22SH.make_arctic_ice_mat("Mat_P22_IceBlock24", ref, density=1.9, vol_rgb=(0.42, 0.84, 1.0))
    m_ice_cut = P22SH.make_cutaway_deep_ice_mat("Mat_P22_IceBlock24CutRim", ref)
    m_cut_deep = P22SH.make_cutaway_deep_ice_mat("Mat_P22_IceCutDeepCore", ref)
    m_bore = P22SH.make_slab6_bore_mat("Mat_P22_Slab6RefractiveBore", ref)
    m_snow = P22SH.make_snowplug_mat("Mat_P22_IceSnowPlug", ref)
    m_crack = P22SH.make_crystal_cleavage_mat("Mat_P22_IceCrackFins", ref)
    m_crack_cut = P22SH.make_glass_crack_fresnel_mat("Mat_P22_CutawayGlassCrack", ref)

    bench = _build_cryo_bench_and_vise(col, C, m_bench, m_gun, m_hw, m_rub)
    dress = _build_cryo_lab_dressing(col, m_bench, m_hw, m_rub, m_ice6)
    slab = P22FRAC.build_slab6_and_shatter(col, C, m_ice6, m_bore, m_crack)
    blk = P22FRAC.build_block24_and_cutaway(col, C, m_ice24, m_ice_cut, m_cut_deep, m_snow, m_crack_cut)
    return {"env": env, "local_root": ref, "west_wash": west_wash, **bench, **dress, **slab, **blk, "keep_prop_objs": [blk["block24_intact"]]}
