"""p29_env_props_teardown.py — S3-29 Daylight Auto Garage Bay, Grounded Curved-Saddle Racks & CNC Cutaway Props (<= 290L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
import p29_shaders_and_tires as P29T  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_wave4_sets as W4SETS  # noqa: E402


def _add_garage_bay_fixtures_and_lighting(tcol: Any, env: dict[str, Any], C: Any, M: dict[str, Any]) -> list[Any]:
    """Re-tune W4 lights to kill 150 W/m2 tire blowout + add practical overhead LED shop fixtures & -X bay wall wash."""
    lights = env.get("lights") or {}
    # 1. Kill tight 44deg 138W/72W spotlight blowout on tires -> wide balanced garage daylight!
    if (lk := lights.get("key")) is not None and lk.data:
        lk.data.energy = 42.0
        for a, v in (("spread", math.radians(88.0)), ("temperature", 4800.0), ("specular_factor", 0.25)):
            if hasattr(lk.data, a): setattr(lk.data, a, v)
        lk.visible_glossy = False
    if (lr := lights.get("rim")) is not None and lr.data:
        lr.data.energy = 22.0
        for a, v in (("spread", math.radians(74.0)), ("temperature", 6200.0), ("specular_factor", 0.22)):
            if hasattr(lr.data, a): setattr(lr.data, a, v)
        lr.visible_glossy = False
    if (lf := lights.get("fill")) is not None and lf.data:
        lf.data.energy = 34.0
        for a, v in (("spread", math.radians(112.0)), ("temperature", 5600.0), ("specular_factor", 0.0)):
            if hasattr(lf.data, a): setattr(lf.data, a, v)
        lf.visible_glossy = False
    if (bw := lights.get("back_wall_wash")) is not None and bw.data:
        # Push strictly behind Hero (Y=1.96) so the area light plane NEVER slices across Hero's right shoulder at f1245..1332!
        bw.location = Vector((0.0, 2.44, 2.08))
        bw.rotation_euler = (Vector((0.0, 3.20, 2.05)) - bw.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        bw.data.energy = 115.0
        for a, v in (("temperature", 5200.0), ("specular_factor", 0.0)):
            if hasattr(bw.data, a): setattr(bw.data, a, v)
    if (hb := lights.get("hero_back_glow")) is not None and hb.data:
        hb.location = Vector((0.0, 2.48, 1.88))
        hb.rotation_euler = (Vector((0.0, 3.20, 1.65)) - hb.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        hb.data.energy = 78.0
        for a, v in (("temperature", 5200.0), ("specular_factor", 0.0)):
            if hasattr(hb.data, a): setattr(hb.data, a, v)

    # 2. Practical Overhead LED Garage Bay Shop Fixtures (glossy OFF on fixtures & overhead lights -> ZERO bench glare L4!)
    m_led = bpy.data.materials.get("Mat_P29_ShopLEDTube") or bpy.data.materials.new("Mat_P29_ShopLEDTube")
    m_led.use_nodes = True; nt_l = m_led.node_tree; nt_l.nodes.clear()
    ol, el = nt_l.nodes.new("ShaderNodeOutputMaterial"), nt_l.nodes.new("ShaderNodeEmission")
    el.inputs["Color"].default_value, el.inputs["Strength"].default_value = (0.95, 0.97, 1.0, 1.0), 4.2
    nt_l.links.new(el.outputs["Emission"], ol.inputs["Surface"])

    bay_lights: list[Any] = []
    for fi, fy in enumerate((-0.85, 0.65, 2.05)):
        bm_fx = bmesh.new()
        P29T.add_box(bm_fx, (0.0, fy, 3.19), (1.35, 0.24, 0.055), mi=0)
        P29T.add_box(bm_fx, (0.0, fy, 3.155), (1.26, 0.16, 0.018), mi=1)
        fx_ob = P29T.bm_obj(tcol, f"Env_P29_ShopLightFixture_{fi}", bm_fx, [M["steel"], m_led], smooth=False, mb=False)
        fx_ob.visible_glossy = False
        lo = W4SETS._add_kelvin_light(
            tcol, f"L_P29_ShopBayOverhead_{fi}", "AREA", (0.0, fy, 3.10), (0.0, fy, 0.0),
            energy=34.0, kelvin=5400.0, sx=1.30, sy=0.35, spread_deg=126.0, glossy=False, spec_fac=0.0, diff_fac=1.0,
        )
        bay_lights.append(lo)

    # 3. Dedicated -X Garage Wall Wash + Right-Side Bay Fill
    bay_lights.append(W4SETS._add_kelvin_light(
        tcol, "L_P29_LeftWallBayWash", "AREA", (-0.85, 0.65, 2.25), (-2.75, 0.65, 1.15),
        energy=68.0, kelvin=5200.0, sx=2.80, sy=1.10, spread_deg=122.0, glossy=False, spec_fac=0.0, diff_fac=1.0,
    ))
    bay_lights.append(W4SETS._add_kelvin_light(
        tcol, "L_P29_RightBayFill", "AREA", (1.65, 0.45, 2.35), (0.15, 0.95, 1.10),
        energy=28.0, kelvin=5600.0, sx=1.80, sy=1.20, spread_deg=118.0, glossy=False, spec_fac=0.0, diff_fac=1.0,
    ))
    # 4. Steep Raking Shot-2 Tire #1 Front-Tread Rim + Subtle Fill (strictly f536..563 -> rich dark black rubber, ZERO pale-grey wash!)
    for nm, pos, en, kelv, gl, sf, df, sx, sy, spr in (
        ("L_P29_T1FrontTreadKey", (0.76, -0.32, 1.66), 11.5, 5000.0, True, 0.34, 0.30, 0.36, 0.24, 52.0),
        ("L_P29_T1FrontTreadFill", (-0.74, -0.44, 1.38), 4.0, 6000.0, False, 0.0, 0.45, 0.42, 0.28, 58.0),
    ):
        lo_t = W4SETS._add_kelvin_light(
            tcol, nm, "AREA", pos, (0.0, C.Y_T1_FRONT, C.Z_LINE),
            energy=0.0, kelvin=kelv, sx=sx, sy=sy, spread_deg=spr, glossy=gl, spec_fac=sf, diff_fac=df,
        )
        for fr_e, ev in ((1, 0.0), (535, 0.0), (536, en), (563, en), (564, 0.0), (C.TOTAL_FRAMES, 0.0)):
            lo_t.data.energy = ev; lo_t.data.keyframe_insert("energy", frame=fr_e)
        SA.set_fcurve_interp(lo_t.data, "CONSTANT", data_paths=("energy",))
        SA.keyframe_visibility(lo_t, [(536, 563)], total_frames=C.STACK_DROP_FRAME)
        bay_lights.append(lo_t)
    return bay_lights


def _build_garage_bay_dressing(tcol: Any, C: Any, M: dict[str, Any]) -> dict[str, Any]:
    """Build matte powder-coated steel shooting bench, two-post lift, red tool chest, bay stripes & -X garage tire rack."""
    m_red = P29T.make_pbr("Mat_P29_ToolChestRed", (0.28, 0.016, 0.014), rough=0.28, coat=0.35, dr=0.45, spec=0.38)
    m_blue = P29T.make_pbr("Mat_P29_LiftBlue", (0.028, 0.115, 0.300), rough=0.40, coat=0.14, dr=0.55, spec=0.32)
    m_yel = P29T.make_pbr("Mat_P29_SafetyYellow", (0.38, 0.22, 0.014), rough=0.52, dr=0.68, spec=0.26)
    m_dado = P29T.make_pbr("Mat_P29_WallDadoGray", (0.16, 0.18, 0.21), rough=0.72, dr=0.80, spec=0.18)
    m_peg = P29T.make_pbr("Mat_P29_Pegboard", (0.24, 0.22, 0.19), rough=0.78, dr=0.84, spec=0.16)

    # Heavy Matte Powder-Coated Glock Shooting Bench (Y=-1.82..-1.04, top Z=0.780m -> ZERO overhead glossy glare L4!)
    bm_gb = bmesh.new(); P29T.add_box(bm_gb, (0.0, -1.43, C.Z_BENCH - 0.022), (1.04, 0.78, 0.044))
    for sx in (-0.44, 0.44):
        for sy in (-1.74, -1.12): P29T.add_box(bm_gb, (sx, sy, 0.5 * (C.Z_BENCH - 0.044)), (0.052, 0.052, C.Z_BENCH - 0.044))
    bmesh.ops.bevel(bm_gb, geom=list(bm_gb.edges), offset=0.003, segments=2, affect="EDGES", clamp_overlap=True)
    gun_bench = P29T.bm_obj(tcol, "Env_P29_GlockSteelBench", bm_gb, [M["bench"]], smooth=False, mb=False)

    # Two-Post Hydraulic Lift on +Y Back Bay
    bm_lf = bmesh.new()
    for sx in (-1.68, 1.68):
        P29T.add_box(bm_lf, (sx, 2.68, 0.014), (0.44, 0.42, 0.028))
        P29T.add_box(bm_lf, (sx, 2.68, 1.56), (0.22, 0.18, 3.12))
        P29T.add_box(bm_lf, (sx * 0.90, 2.52, 0.74), (0.26, 0.34, 0.42))
    P29T.add_box(bm_lf, (0.0, 2.68, 3.06), (3.58, 0.14, 0.14))
    bmesh.ops.bevel(bm_lf, geom=list(bm_lf.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
    P29T.bm_obj(tcol, "Env_P29_HydraulicLift", bm_lf, [m_blue], smooth=False, mb=False)

    # Red Rolling Tool Chest (+Y left corner)
    bm_tc = bmesh.new(); P29T.add_box(bm_tc, (0.0, 0.0, 0.50), (0.90, 0.46, 0.84), mi=0)
    for sx in (-0.38, 0.38):
        for sy in (-0.17, 0.17): P29T.add_box(bm_tc, (sx, sy, 0.04), (0.055, 0.055, 0.08), mi=2)
    for di in range(6): P29T.add_box(bm_tc, (0.0, -0.236, 0.16 + di * 0.128), (0.80, 0.016, 0.022), mi=1)
    P29T.add_box(bm_tc, (0.0, 0.0, 0.928), (0.91, 0.47, 0.016), mi=2)
    P29T.bm_obj(tcol, "Env_P29_RedToolChest", bm_tc, [m_red, M["chrome"], M["rubber"]], smooth=False, loc=(-1.42, 2.12, 0.0), rot=(0.0, 0.0, math.radians(20.0)), mb=False)

    # Grounded Dark Steel Garage Tire-Storage Rack + Dado Wall Band & Pegboard along -X Wall
    bm_lr = bmesh.new()
    for ry in (-0.45, 0.65, 1.75):
        for rx in (-2.58, -1.96):
            P29T.add_box(bm_lr, (rx, ry, 1.04), (0.048, 0.048, 2.08), mi=0)
            P29T.add_box(bm_lr, (rx, ry, 0.012), (0.10, 0.10, 0.024), mi=0)
    for rz in (0.48, 1.24, 1.98):
        for rx in (-2.54, -2.00): P29T.add_box(bm_lr, (rx, 0.65, rz), (0.042, 2.26, 0.052), mi=0)
        for ry in (-0.45, 0.65, 1.75): P29T.add_box(bm_lr, (-2.27, ry, rz), (0.62, 0.042, 0.046), mi=0)
    P29T.add_box(bm_lr, (-2.74, 0.60, 0.56), (0.03, 5.20, 1.12), mi=1)
    P29T.add_box(bm_lr, (-2.73, 0.60, 1.14), (0.035, 5.20, 0.075), mi=2)
    P29T.add_box(bm_lr, (-2.73, 0.65, 1.66), (0.03, 2.60, 0.78), mi=3)
    P29T.add_box(bm_lr, (-2.38, 0.65, 0.44), (0.56, 1.95, 0.04), mi=4)
    P29T.bm_obj(tcol, "Env_P29_LeftWallTireRack", bm_lr, [M["steel"], m_dado, m_yel, m_peg, m_red], smooth=False, mb=False)

    for idx_r, (ry, rz) in enumerate(((-0.15, 0.84), (0.35, 0.84), (0.85, 0.84), (1.35, 0.84), (0.10, 1.60), (0.95, 1.60))):
        P29T.build_sculpted_radial_tire(tcol, f"Env_P29_RackTire_{idx_r}", M, C, loc=(-2.27, ry, rz), rot=(0.0, 0.0, 0.5 * math.pi))

    bm_st = bmesh.new()
    for sx in (-1.28, 1.28): P29T.add_box(bm_st, (sx, 0.40, 0.0015), (0.075, 4.40, 0.003))
    P29T.bm_obj(tcol, "Env_P29_FloorBayStripes", bm_st, [m_yel], smooth=False, mb=False)
    for bi in range(2):
        P29T.build_sculpted_radial_tire(tcol, f"Env_P29_BgSpareTire_{bi + 1}", M, C, loc=(1.58, 2.18, 0.1125 + bi * 0.226), rot=(0.0, 0.5 * math.pi, 0.0))
    return {"gun_bench": gun_bench, "m_yel": m_yel}


def _build_3tire_curved_cradle(tcol: Any, C: Any, M: dict[str, Any]) -> Any:
    """Build grounded welded steel 3-tire cradle with smooth continuous curved steel saddles (zero prongs; clears hero legs)."""
    bm_cr = bmesh.new()
    for sx in (-0.098, 0.098):
        P29T.add_box(bm_cr, (sx, 0.64, C.Z_CRADLE - 0.024), (0.044, 2.12, 0.048))
        for ly in (-0.34, 0.66, 1.56):
            P29T.add_box(bm_cr, (sx * 1.58, ly, 0.5 * (C.Z_CRADLE - 0.048)), (0.048, 0.048, C.Z_CRADLE - 0.048))
            P29T.add_box(bm_cr, (sx * 1.58, ly, 0.010), (0.11, 0.11, 0.020))
            P29T.add_box(bm_cr, (0.0, ly, 0.22), (0.31, 0.036, 0.036))
    for cy in (-0.020, 0.660, 1.340):
        P29T.add_curved_saddle_arc(bm_cr, (0.0, cy, C.Z_LINE), r_in=0.344, thick=0.015, width=0.236, deg_max=22.0, segs=16, axis="X")
    bmesh.ops.bevel(bm_cr, geom=list(bm_cr.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
    cradle_ob = P29T.bm_obj(tcol, "Prop_P29_TireTestCradle", bm_cr, [M["steel"]], smooth=False, mb=False)
    SA.keyframe_visibility(cradle_ob, [(396, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)
    return cradle_ob


def build_p29_env_and_props(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Assemble bright daylight Auto Garage Bay, sculpted matte charcoal tires, curved racks & solid CNC cutaway."""
    tcol, tf = col or scene.collection, int(C.TOTAL_FRAMES)
    env = W4SETS.build_wave4_room_shell(
        scene, tcol, preset="garage",
        room_bounds=(C.ROOM_X_MIN, C.ROOM_X_MAX, C.ROOM_Y_MIN, C.ROOM_Y_MAX, C.ROOM_Z_MIN, C.ROOM_Z_MAX),
        bench_z=C.Z_BENCH, wall_rgb=(0.30, 0.33, 0.37), floor_rgb=(0.18, 0.20, 0.22),
        hdri_name="skylit_garage", hdri_str=0.82, key_kelvin=4800.0, rim_kelvin=6000.0,
        key_w=42.0, rim_w=22.0, key_pos=(-1.15, -0.75, 2.45), rim_pos=(1.35, 1.35, 2.55),
        target_pos=(0.0, 0.55, C.Z_LINE), is_outdoor=False,
    )
    for old_nm in ("Env_W4_BenchTop", "Env_W4_BenchFrame", "Env_W4_Outlet_Back", "Env_W4_Outlet_Left"):
        P29T.rm_obj(old_nm)
    if (m_fl := bpy.data.materials.get("Mat_Env_W4_Floor")) and m_fl.node_tree:
        if (bs_fl := next((n for n in m_fl.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) and "Coat Weight" in bs_fl.inputs:
            bs_fl.inputs["Coat Weight"].default_value, bs_fl.inputs["Coat Roughness"].default_value = 0.18, 0.22

    M = P29T.make_tire_materials()
    bay_lights = _add_garage_bay_fixtures_and_lighting(tcol, env, C, M)
    dress = _build_garage_bay_dressing(tcol, C, M)

    # ACT 1: Inflated 32 PSI Mounted Wheel + Satin Gunmetal 5-Spoke Rim + Smooth-Saddle Stand + Blowout Plumes
    act1_tire = P29T.build_sculpted_radial_tire(
        tcol, "Hero_P29_Act1Tire", M, C, loc=C.ACT1_TIRE_HUB, rot=(0.0, 0.0, 0.5 * math.pi), add_deflate_sk=True,
    )
    sk_def = act1_tire.data.shape_keys.key_blocks["Deflate"]
    for fr, v in ((1, 0.0), (111, 0.0), (132, 0.44), (180, 0.86), (240, 1.0), (347, 1.0), (391, 0.0), (395, 0.0)):
        sk_def.value = v; sk_def.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(act1_tire.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    act1_parts, _plume_root = P29T.build_act1_wheel_stand_and_blowout(tcol, C, M)
    # Dedicated light-linked grazing fill on Act-1 5-spoke satin gunmetal alloy rim + rotor (crisp metallic spokes!)
    ll_rim = bpy.data.collections.get("LL_P29_Act1RimOnly") or bpy.data.collections.new("LL_P29_Act1RimOnly")
    for ob in act1_parts[:3]:
        if ob is not None and ob.name not in ll_rim.objects: ll_rim.objects.link(ob)
    l_rim = W4SETS._add_kelvin_light(
        tcol, "L_P29_Act1RimFill", "AREA", (0.76, -0.78, 1.05), C.ACT1_TIRE_HUB,
        energy=28.0, kelvin=5400.0, sx=0.80, sy=0.52, spread_deg=85.0, glossy=True, spec_fac=1.15, diff_fac=0.85,
    )
    if hasattr(l_rim, "light_linking"): l_rim.light_linking.receiver_collection = ll_rim
    SA.keyframe_visibility(l_rim, [(1, 395)], total_frames=C.STACK_DROP_FRAME); bay_lights.append(l_rim)

    SA.keyframe_visibility(act1_tire, [(1, 395)], total_frames=C.STACK_DROP_FRAME)
    for ob in act1_parts:
        if "Act1Hole_" not in ob.name:
            SA.keyframe_visibility(ob, [(1, 395)], total_frames=C.STACK_DROP_FRAME)
    W4SETS.build_shatter_debris_burst(tcol, "VFX_P29_Act1ChipF", (0.0, C.Y_SIDEWALL_FRONT - 0.01, C.Z_LINE), 14, mat=M["rubber"], f_impact=112, f_end=347, vel_dir=(0.0, -1.0, 0.2), spread=0.72, size_range=(0.005, 0.014), seed=291)
    W4SETS.build_shatter_debris_burst(tcol, "VFX_P29_Act1ChipR", (0.0, C.Y_SIDEWALL_REAR + 0.01, C.Z_LINE), 18, mat=M["rubber"], f_impact=152, f_end=347, vel_dir=(0.0, 1.0, 0.15), spread=0.68, size_range=(0.006, 0.016), seed=292)

    # ACT 2-4: Curved-Saddle 3-Tire Cradle + T1..T3 Drops WITH Mounted 5-Spoke Metallic Alloy Rims + Solid Multi-Layer CNC Cutaways
    cradle_ob = _build_3tire_curved_cradle(tcol, C, M)
    intact_tires, stack_rims, cut_tires = [], [], []
    ll_srim = bpy.data.collections.get("LL_P29_StackRimsOnly") or bpy.data.collections.new("LL_P29_StackRimsOnly")
    rr_s, hw_s, ry90 = float(C.TIRE_RIM_RAD), 0.098, Matrix.Rotation(0.5 * math.pi, 4, "Y")
    for ti, ctr in enumerate(C.STACK_TIRE_CENTERS):
        t_in = P29T.build_sculpted_radial_tire(tcol, f"Hero_P29_Tire{ti + 1}_Intact", M, C, loc=ctr)
        f_vis0 = C.tire_stack_vis_start(ti)
        f_hit = C.STACK_HIT_FRAMES[ti]
        kfs = sorted(set(range(f_vis0, min(520, f_hit + 22), 2)) | {f_vis0, f_hit - 1, f_hit, f_hit + 2, f_hit + 6, f_hit + 16, 520})
        for fr in kfs:
            t_in.location = Vector((ctr[0], ctr[1], C.tire_stack_z_at(ti, float(fr))))
            t_in.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(t_in, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(t_in, [(f_vis0, 563), (1123, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)
        intact_tires.append(t_in)

        # Machined 5-spoke satin gunmetal alloy rim + chrome lugs + recessed cast-iron rotor backing parented rigidly to Tire #1..3!
        bm_sr = bmesh.new()
        bmesh.ops.create_cone(bm_sr, cap_ends=False, segments=64, radius1=rr_s, radius2=rr_s, depth=2.0 * hw_s, matrix=ry90)
        bmesh.ops.create_cone(bm_sr, cap_ends=False, segments=64, radius1=rr_s - 0.014, radius2=rr_s - 0.014, depth=2.0 * hw_s - 0.010, matrix=ry90)
        bmesh.ops.create_cone(bm_sr, cap_ends=True, segments=36, radius1=0.056, radius2=0.050, depth=0.072, matrix=Matrix.Translation((0.022, 0.0, 0.0)) @ ry90)
        for si in range(5):
            a = math.tau * si / 5.0
            for off in (-0.013, 0.013):
                P29T.add_box(bm_sr, (0.048, 0.128 * math.cos(a) - off * math.sin(a), 0.128 * math.sin(a) + off * math.cos(a)), (0.022, 0.162, 0.016), (a, 0.0, 0.0), mi=0)
            P29T.add_box(bm_sr, (-0.048, 0.128 * math.cos(a), 0.128 * math.sin(a)), (0.020, 0.156, 0.026), (a, 0.0, 0.0), mi=0)
            pf_lug = set(bm_sr.faces)
            bmesh.ops.create_cone(bm_sr, cap_ends=True, segments=6, radius1=0.0095, radius2=0.0085, depth=0.026, matrix=Matrix.Translation((0.048, 0.036 * math.cos(a + 0.31), 0.036 * math.sin(a + 0.31))) @ ry90)
            for f in bm_sr.faces:
                if f not in pf_lug: f.material_index = 1
        pf_rot = set(bm_sr.faces)
        bmesh.ops.create_cone(bm_sr, cap_ends=True, segments=48, radius1=0.172, radius2=0.172, depth=0.024, matrix=Matrix.Translation((-0.014, 0.0, 0.0)) @ ry90)
        for f in bm_sr.faces:
            if f not in pf_rot: f.material_index = 2
        srim_ob = P29T.bm_obj(tcol, f"Prop_P29_StackRim_T{ti + 1}", bm_sr, [M["alloy"], M["chrome"], M["iron"]], smooth=True, mb=True)
        srim_ob.parent = t_in; srim_ob.matrix_parent_inverse.identity(); srim_ob.location = Vector((0.0, 0.0, 0.0))
        SA.keyframe_visibility(srim_ob, [(f_vis0, 563), (1123, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)
        if srim_ob.name not in ll_srim.objects: ll_srim.objects.link(srim_ob)
        stack_rims.append(srim_ob)

        t_ct = P29T.build_sculpted_radial_tire(tcol, f"Hero_P29_Tire{ti + 1}_Cutaway", M, C, half_section=True, loc=ctr)
        SA.keyframe_visibility(t_ct, [(564, 1122)], total_frames=C.STACK_DROP_FRAME)
        cut_tires.append(t_ct)

    l_srim = W4SETS._add_kelvin_light(
        tcol, "L_P29_StackRimFill", "AREA", (1.35, -0.35, 1.48), (0.0, 0.66, C.Z_LINE),
        energy=0.0, kelvin=5400.0, sx=1.40, sy=0.52, spread_deg=86.0, glossy=True, spec_fac=1.15, diff_fac=0.80,
    )
    if hasattr(l_srim, "light_linking"): l_srim.light_linking.receiver_collection = ll_srim
    for fr_e, ev in ((1, 0.0), (395, 0.0), (396, 26.0), (563, 26.0), (564, 0.0), (tf, 0.0)):
        l_srim.data.energy = ev; l_srim.data.keyframe_insert("energy", frame=fr_e)
    SA.set_fcurve_interp(l_srim.data, "CONSTANT", data_paths=("energy",))
    SA.keyframe_visibility(l_srim, [(396, 563)], total_frames=C.STACK_DROP_FRAME); bay_lights.append(l_srim)

    bm_mk = bmesh.new(); P29T.add_box(bm_mk, (0.0, 0.0, 0.0), (0.042, 0.028, 0.003))
    tire3_top = P29T.bm_obj(tcol, "Prop_P29_Tire3ChalkMark", bm_mk, [dress["m_yel"]], smooth=False, loc=(0.0, C.STACK_TIRE_CENTERS[2][1], C.Z_LINE + C.TIRE_RAD + 0.004), mb=False)
    SA.keyframe_visibility(tire3_top, [(492, 563), (1123, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)

    import p29_cutaway_vfx as P29VFX  # noqa: E402
    cut_fx = P29VFX.build_cutaway_steel_and_bores(tcol, C, M)
    W4SETS.build_shatter_debris_burst(tcol, "VFX_P29_CutChip12", (0.005, C.Y_SEAM_12 + 0.012, C.Z_LINE), 14, mat=M["rubber"], f_impact=740, f_end=918, vel_dir=(0.40, 1.0, 0.14), spread=0.62, size_range=(0.004, 0.010), seed=293)
    W4SETS.build_shatter_debris_burst(tcol, "VFX_P29_CutChip23", (0.005, C.Y_SEAM_23 + 0.010, C.Z_LINE - 0.007), 16, mat=M["rubber"], f_impact=948, f_end=1054, vel_dir=(0.48, 0.88, 0.12), spread=0.65, size_range=(0.004, 0.010), seed=294)

    return {
        "env": env, "materials": M, "bay_lights": bay_lights, "gun_bench": dress["gun_bench"],
        "act1_tire": act1_tire, "cradle": cradle_ob, "intact_tires": intact_tires, "stack_rims": stack_rims, "cut_tires": cut_tires,
        "tire3_top": tire3_top, "steel_belts": cut_fx["steel_belts"], "peel_wires": cut_fx["peel_wires"],
        "cut_bores": cut_fx["cut_bores"], "wire_sparks": cut_fx["wire_sparks"], "total_frames": tf,
    }


def apply_beat5a_face_fill_sculpt(tf: int) -> None:
    """Lower frontal/right-side face fill ~35% strictly across Beat 5A (f1123..1200) for warm 3:1 skin modeling; preserve f1248..tf."""
    for l_nm, mult in (("L_W4_WideFill", 0.48), ("L_P29_RightBayFill", 0.48), ("L_P29_ShopBayOverhead_1", 0.56), ("L_W4_CoolRim", 0.62)):
        lo = bpy.data.objects.get(l_nm)
        if lo is None or lo.data is None: continue
        e0 = float(lo.data.energy)
        for fr, ev in ((1, e0), (1122, e0), (1123, e0 * mult), (1200, e0 * mult), (1248, e0), (tf, e0)):
            lo.data.energy = ev; lo.data.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(lo.data, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(lo.data, "CONSTANT", frames={1122})
