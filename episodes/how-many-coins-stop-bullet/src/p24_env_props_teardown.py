"""p24_env_props_teardown.py — S3-24 Armored Mint Vault Set, Unblocked Stand, Open Top-Loading Vise & CNC Cutaway (<= 315L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence

if str(_SRC := Path(__file__).resolve().parents[3] / "src") not in sys.path:
    sys.path.insert(0, str(_SRC))

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import p24_coins_geometry as GEO  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_wave4_sets as W4SET  # noqa: E402


def _build_vault_dressing(col: Any, C: Any, mats: dict[str, Any]) -> list[Any]:
    """Armored US Mint Vault panels, circular door, warm wall sconces, baize pad, crimped $10 kraft rolls & quarters."""
    out, zt = [], float(C.Z_TABLE)
    bm_pad = bmesh.new()
    GEO.add_box(bm_pad, (0.0, -0.58, zt + 0.0018), (1.68, 1.36, 0.0036), mi=0)
    for lx, ly, sx, sy in ((-0.85, -0.58, 0.024, 1.40), (0.85, -0.58, 0.024, 1.40), (0.0, -1.27, 1.72, 0.024), (0.0, 0.11, 1.72, 0.024)):
        GEO.add_box(bm_pad, (lx, ly, zt + 0.0030), (sx, sy, 0.0060), mi=1)
    bmesh.ops.bevel(bm_pad, geom=list(bm_pad.edges), offset=0.0010, segments=2, affect="EDGES", clamp_overlap=True)
    out.append(GEO.finish_mesh(col, "Env_P24_BaizeCountingPad", bm_pad, [mats["baize"], mats["steel"]], smooth=False))

    # Full-perimeter armored US Mint Vault panels (+Y back, -X left, +X right) + circular vault door + brass rails
    bm_vd = bmesh.new()
    # +Y back armored wall (Y=2.34) — uses lit architectural vault_panel (mi=3) so ZERO black void!
    GEO.add_box(bm_vd, (0.0, 2.34, 1.45), (4.76, 0.10, 2.75), mi=3)
    for px in (-1.95, -1.30, -0.65, 1.30, 1.95):
        GEO.add_box(bm_vd, (px, 2.28, 1.45), (0.048, 0.06, 2.65), mi=0)
    for pz in (0.76, 1.38, 2.02):
        GEO.add_box(bm_vd, (0.0, 2.28, pz), (4.66, 0.036, 0.026), mi=2)
    # -X left & +X right armored vault walls (full pan arc Y=-2.35..+2.35 -> kills f=180..315, f=370..478 & f=526..1054 void!)
    for sx_w, sgn in ((-2.34, 1.0), (2.34, -1.0)):
        GEO.add_box(bm_vd, (sx_w, -0.05, 1.45), (0.10, 4.80, 2.75), mi=3)
        for py in (-1.90, -1.20, -0.50, 0.20, 0.90, 1.60, 2.15):
            GEO.add_box(bm_vd, (sx_w + 0.06 * sgn, py, 1.45), (0.055, 0.048, 2.65), mi=0)
        for pz in (0.76, 1.38, 2.02):
            GEO.add_box(bm_vd, (sx_w + 0.055 * sgn, -0.05, pz), (0.036, 4.70, 0.026), mi=2)
    # Circular armored Mint Vault door on +Y back wall
    GEO.add_cyl(bm_vd, (0.28, 2.25, 1.42), 0.84, 0.09, segs=48, mi=0, axis="Y")
    GEO.add_cyl(bm_vd, (0.28, 2.20, 1.42), 0.72, 0.04, segs=48, mi=1, axis="Y")
    GEO.add_cyl(bm_vd, (0.28, 2.12, 1.42), 0.085, 0.14, segs=24, mi=2, axis="Y")
    for k in range(6):
        a = math.tau * k / 6.0
        GEO.add_box(bm_vd, (0.28 + 0.18 * math.cos(a), 2.08, 1.42 + 0.18 * math.sin(a)), (0.34, 0.022, 0.024), mi=2, rot=(0.0, -a, 0.0))
    for k in range(12):
        a = math.tau * k / 12.0
        GEO.add_cyl(bm_vd, (0.28 + 0.77 * math.cos(a), 2.21, 1.42 + 0.77 * math.sin(a)), 0.022, 0.07, segs=12, mi=2, axis="Y")
    out.append(GEO.finish_mesh(col, "Env_P24_MintVaultDoor", bm_vd, [mats["vault_steel"], mats["steel"], mats["brass"], mats["vault_panel"]], smooth=True))

    # Warm architectural brass Mint Vault sconces along +Y back wall AND -X left wall (bokeh depth for ALL shots!)
    bm_scn = bmesh.new()
    sconce_specs = (
        ("Back_FL", (-1.66, 2.25, 1.32), (-1.66, 1.98, 1.32), (0.09, 0.04, 0.22), (0.0, -0.05, 0.0), 26.0),
        ("Back_L", (-1.02, 2.25, 1.64), (-1.02, 1.98, 1.64), (0.09, 0.04, 0.24), (0.0, -0.05, 0.0), 24.0),
        ("Back_R", (1.48, 2.25, 1.64), (1.48, 1.98, 1.64), (0.09, 0.04, 0.24), (0.0, -0.05, 0.0), 24.0),
        ("Left_A", (-2.25, -0.78, 1.42), (-2.00, -0.78, 1.42), (0.04, 0.09, 0.22), (0.05, 0.0, 0.0), 22.0),
        ("Left_B", (-2.25, -0.08, 1.42), (-2.00, -0.08, 1.42), (0.04, 0.09, 0.22), (0.05, 0.0, 0.0), 28.0),
        ("Left_C", (-2.25, 0.85, 1.42), (-2.00, 0.85, 1.42), (0.04, 0.09, 0.22), (0.05, 0.0, 0.0), 28.0),
        ("Left_D", (-2.25, 1.72, 1.42), (-2.00, 1.72, 1.42), (0.04, 0.09, 0.22), (0.05, 0.0, 0.0), 28.0),
    )
    for tag, bp, lp, bsz, coff, en in sconce_specs:
        GEO.add_box(bm_scn, bp, bsz, mi=0)
        GEO.add_cyl(bm_scn, (bp[0] + coff[0], bp[1] + coff[1], bp[2]), 0.036, 0.18, segs=24, mi=1, axis="Z")
        ld = bpy.data.lights.new(f"L_P24_VaultSconce_{tag}_Data", type="POINT")
        ld.energy, ld.shadow_soft_size = float(en), 0.26
        if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature, ld.color = True, 2950.0, (1.0, 1.0, 1.0)
        lo = bpy.data.objects.new(f"L_P24_VaultSconce_{tag}", ld)
        lo.location, lo.visible_camera, lo.visible_glossy = Vector(lp), False, False
        if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
        col.objects.link(lo); out.append(lo)
    out.append(GEO.finish_mesh(col, "Env_P24_VaultSconces", bm_scn, [mats["brass"], mats["sconce"]], smooth=True))

    # Dedicated -X left vault wall wash AREA lights (aimed strictly -X away from Glock/coins -> zero front spill!)
    for tag, wy, en in (("A", -0.22, 58.0), ("B", 1.25, 68.0)):
        ld = bpy.data.lights.new(f"L_P24_LeftVaultWash_{tag}_Data", type="AREA")
        ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", 1.75, 1.10, float(en)
        for k, v in (("use_temperature", True), ("temperature", 3600.0), ("color", (1.0, 1.0, 1.0)), ("spread", math.radians(110.0)), ("diffuse_factor", 1.0), ("specular_factor", 0.0)):
            if hasattr(ld, k): setattr(ld, k, v)
        lo = bpy.data.objects.new(f"L_P24_LeftVaultWash_{tag}", ld)
        lo.location = Vector((-1.22, wy, 1.76))
        lo.rotation_euler = (Vector((-2.36, wy, 1.32)) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
        if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
        col.objects.link(lo); out.append(lo)

    # 6 dressed crimped matte brown kraft-paper $10 quarter rolls on counting desk (left trio tucked clear of f=0540 BL!)
    for idx, (px, py, pz, yaw) in enumerate((
        (-0.48, -0.52, zt + 0.0165, 0.18), (-0.44, -0.47, zt + 0.0165, 0.14), (-0.46, -0.495, zt + 0.040, 0.16),
        (0.42, -0.18, zt + 0.0165, -0.32), (0.48, -0.14, zt + 0.0165, -0.26), (0.45, -0.16, zt + 0.040, -0.29),
    )):
        bm_r = GEO.build_kraft_quarter_roll_bmesh(C.COIN_RAD, 0.070, segs=36, show_coins=6)
        ro = GEO.finish_mesh(col, f"Prop_P24_DeskKraftRoll_{idx + 1:02d}", bm_r, [mats["kraft"], mats["quarter_face"], mats["copper"]], loc=(px, py, pz), smooth=True)
        ro.rotation_euler = Euler((0.0, 0.0, yaw + 0.5 * math.pi), "XYZ"); out.append(ro)

    bm_sc, rng = bmesh.new(), random.Random(2407)
    for _ in range(18):
        px, py = rng.choice((-1.0, 1.0)) * rng.uniform(0.24, 0.54), rng.uniform(-0.46, 0.04)
        vs = set(bmesh.ops.create_cone(bm_sc, cap_ends=True, segments=32, radius1=0.01213, radius2=0.01213, depth=0.00175, matrix=Matrix.Translation((px, py, zt + 0.0046)))["verts"])
        for f in bm_sc.faces:
            if all(v in vs for v in f.verts): f.material_index = 1 if abs(f.normal.z) < 0.45 else 0
    out.append(GEO.finish_mesh(col, "Prop_P24_LooseQuarters", bm_sc, [mats["silver"], mats["copper"]], smooth=True))
    return out


def _add_bounce_area(col: Any, nm: str, loc: Sequence[float], tgt: Sequence[float], sz: tuple[float, float], en: float, kelv: float, wins: list[tuple[int, int]], tf: int, *, glossy: bool = False, spr: float = 120.0, ll_col: Any = None) -> Any:
    ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", sz[0], sz[1], float(en)
    for k, v in (("use_temperature", True), ("temperature", float(kelv)), ("color", (1.0, 1.0, 1.0)), ("spread", math.radians(spr)), ("diffuse_factor", 1.0 if not glossy else 0.18), ("specular_factor", 1.4 if glossy else 0.0)):
        if hasattr(ld, k): setattr(ld, k, v)
    lo = bpy.data.objects.new(nm, ld); lo.location = Vector(loc)
    lo.rotation_euler = (Vector(tgt) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera = lo.visible_transmission = False; lo.visible_glossy = bool(glossy)
    if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
    if ll_col is not None and hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_col
    col.objects.link(lo); SA.keyframe_visibility(lo, wins, total_frames=tf)
    return lo


def _build_single_coin_stand(col: Any, C: Any, mats: dict[str, Any]) -> Any:
    """Sleek dark-gunmetal precision coin stand strictly BELOW coin bottom rim (ZERO post blocking coin face!)."""
    bm = bmesh.new()
    z_base_top, z_coin_bot = C.Z_TABLE + 0.016, C.Z_LINE - C.COIN_RAD
    stem_h = max(0.04, (z_coin_bot - 0.0075) - z_base_top)
    GEO.add_box(bm, (0.0, C.Y_COIN1, C.Z_TABLE + 0.008), (0.064, 0.052, 0.016), mi=0)
    GEO.add_cyl(bm, (0.0, C.Y_COIN1, z_base_top + 0.5 * stem_h), 0.0052, stem_h, segs=48, mi=1, axis="Z")
    GEO.add_box(bm, (0.0, C.Y_COIN1, z_coin_bot - 0.0042), (0.018, 0.010, 0.0068), mi=1)
    GEO.add_box(bm, (0.0, C.Y_COIN1 - 0.0028, z_coin_bot - 0.0003), (0.010, 0.0022, 0.0018), mi=2)
    GEO.add_box(bm, (0.0, C.Y_COIN1 + 0.0028, z_coin_bot - 0.0003), (0.010, 0.0022, 0.0018), mi=2)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0005, segments=2, affect="EDGES", clamp_overlap=True)
    return GEO.finish_mesh(col, "Prop_P24_SingleCoinClip", bm, [mats["vault_steel"], mats["steel"], mats["brass"]], smooth=False)


def _build_open_top_vise(col: Any, C: Any, mats: dict[str, Any], tf: int) -> tuple[Any, Any]:
    """Real OPEN top-loading vise with +1.3mm jaw clearance & clear end-stop spacing for 0.00mm drop clipping."""
    ym, sl, z_line, z_tbl = C.Y_STACK_MID, C.STACK_LEN, C.Z_LINE, C.Z_TABLE
    z_cradle_top = z_line - C.COIN_RAD - 0.0010
    ped_h = max(0.05, (z_cradle_top - 0.014) - (z_tbl + 0.022))

    bm = bmesh.new()
    GEO.add_box(bm, (0.0, ym, z_tbl + 0.011), (0.136, sl + 0.072, 0.022), mi=0)
    GEO.add_box(bm, (0.0, ym, z_tbl + 0.022 + 0.5 * ped_h), (0.074, sl + 0.036, ped_h), mi=0)
    for dy in (-0.5 * sl - 0.012, 0.5 * sl + 0.012):
        GEO.add_box(bm, (0.0, ym + dy, z_tbl + 0.022 + 0.5 * ped_h), (0.092, 0.012, ped_h * 0.94), mi=1)
    GEO.add_box(bm, (0.004, ym, z_cradle_top - 0.0075), (0.100, sl + 0.036, 0.015), mi=1)
    GEO.add_box(bm, (-0.0218, ym, z_line + 0.001), (0.015, sl + 0.034, 0.028), mi=1)  # Inner face X=-0.0143m (1.3mm clear!)
    for sy in (-0.5 * sl - 0.0055, 0.5 * sl + 0.0055):
        GEO.add_box(bm, (-0.016, ym + sy, z_cradle_top + 0.005), (0.014, 0.005, 0.012), mi=2)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0007, segments=2, affect="EDGES", clamp_overlap=True)
    vise_base = GEO.finish_mesh(col, "Prop_P24_ViseIntact", bm, [mats["vault_steel"], mats["steel"], mats["brass"]], smooth=False)

    bm_j = bmesh.new()
    GEO.add_box(bm_j, (0.0208, ym, z_line - 0.0035), (0.013, sl + 0.030, 0.019), mi=1)  # Inner face X=+0.0143m closed / +0.0343m open!
    GEO.add_cyl(bm_j, (0.044, ym, z_line - 0.005), 0.0046, 0.040, segs=24, mi=2, axis="X")
    GEO.add_cyl(bm_j, (0.066, ym, z_line - 0.005), 0.0102, 0.012, segs=32, mi=2, axis="X")
    bmesh.ops.bevel(bm_j, geom=list(bm_j.edges), offset=0.0006, segments=2, affect="EDGES", clamp_overlap=True)
    jaw_ob = GEO.finish_mesh(col, "Prop_P24_ViseMovableJaw", bm_j, [mats["vault_steel"], mats["steel"], mats["brass"]], smooth=False)
    for fr, dx in ((370, 0.020), (446, 0.020), (464, 0.0008), (468, 0.0), (525, 0.0)):
        jaw_ob.location = Vector((dx, 0.0, 0.0)); jaw_ob.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(jaw_ob, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(vise_base, [(370, 525)], total_frames=tf)
    SA.keyframe_visibility(jaw_ob, [(370, 525)], total_frames=tf)
    return vise_base, jaw_ob


def _build_cnc_half_vise(col: Any, C: Any, mats: dict[str, Any], tf: int) -> Any:
    """Dark machined gunmetal X<=0 solid CNC cutaway vise fixture framing bright silvery quarters."""
    bm = bmesh.new()
    ym, sl, z_line, z_tbl = C.Y_STACK_MID, C.STACK_LEN, C.Z_LINE, C.Z_TABLE
    ped_h = max(0.05, (z_line - 0.022) - z_tbl)
    GEO.add_box(bm, (-0.028, ym, z_tbl + 0.012), (0.096, sl + 0.070, 0.024), mi=0)
    GEO.add_box(bm, (-0.028, ym, z_tbl + 0.024 + 0.5 * ped_h), (0.036, sl + 0.044, ped_h), mi=0)
    GEO.add_box(bm, (-0.024, ym, z_line - 0.0190), (0.048, sl + 0.030, 0.012), mi=1)
    GEO.add_box(bm, (-0.024, ym, z_line + 0.0190), (0.048, sl + 0.030, 0.010), mi=1)
    GEO.add_box(bm, (-0.021, ym, z_line), (0.015, sl + 0.030, 0.030), mi=1)
    GEO.add_box(bm, (-0.0014, ym, z_line - 0.0190), (0.0028, sl + 0.031, 0.0125), mi=3)
    GEO.add_box(bm, (-0.0014, ym, z_line + 0.0190), (0.0028, sl + 0.031, 0.0105), mi=3)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0007, segments=2, affect="EDGES", clamp_overlap=True)
    ob = GEO.finish_mesh(col, "Prop_P24_ViseCNCHalf", bm, [mats["vault_steel"], mats["steel"], mats["brass"], mats["cnc_cut"]], smooth=False)
    SA.keyframe_visibility(ob, [(526, 1054)], total_frames=tf)
    return ob


def _build_micro_spark_streaks(
    col: Any, name: str, origin: Sequence[float], count: int, mat: Any, *,
    f0: int, f1: int, main_dir: Sequence[float], speed_range: tuple[float, float], seed: int, tf: int,
    spread_range: tuple[float, float] = (0.14, 0.65), rad_range: tuple[float, float] = (0.00010, 0.00018),
    len_range: tuple[float, float] = (0.0038, 0.0078), immediate_n: int = 0,
) -> list[Any]:
    """Fine tapered bi-cone spindle micro-sparks strictly inside impact plane (ZERO blunt thick bars!)."""
    rng, orig = random.Random(seed), Vector(origin)
    fwd = Vector(main_dir).normalized()
    u_ax = fwd.cross(Vector((0.0, 0.0, 1.0)) if abs(fwd.z) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized()
    v_ax = u_ax.cross(fwd).normalized()
    out: list[Any] = []
    for i in range(count):
        bm = bmesh.new()
        ln, rd = rng.uniform(*len_range), rng.uniform(*rad_range)
        # Tapered sharp spindle profile along +Y (zero flat blunt ends!)
        prof = ((-0.50, rd * 0.10), (-0.18, rd * 0.65), (0.18, rd), (0.42, rd * 0.55), (0.50, rd * 0.08))
        rgs = [[bm.verts.new((rr * math.cos(math.tau * s / 6.0), uy * ln, rr * math.sin(math.tau * s / 6.0))) for s in range(6)] for uy, rr in prof]
        for k in range(len(prof) - 1):
            for s in range(6): bm.faces.new((rgs[k][s], rgs[k][(s + 1) % 6], rgs[k + 1][(s + 1) % 6], rgs[k + 1][s]))
        ob = GEO.finish_mesh(col, f"{name}_{i:02d}", bm, [mat], loc=orig, smooth=True)
        ob.visible_shadow = ob.visible_diffuse = False
        if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = True
        ang = (math.tau * i / float(max(1, count))) + rng.uniform(-0.28, 0.28)
        spr = rng.uniform(*spread_range)
        d_vec = (fwd + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * spr).normalized()
        spd = rng.uniform(*speed_range)
        ob.rotation_euler = d_vec.to_track_quat("Y", "Z").to_euler("XYZ")
        fa = f0 if i < immediate_n else (f0 + rng.randint(0, max(1, (f1 - f0) // 3)))
        fb = min(f1, fa + rng.randint(6, 13))
        for fr in (fa, (fa + fb) // 2, fb):
            u = (fr - fa) / float(max(1, fb - fa))
            p = orig + d_vec * (0.0022 + spd * u) + Vector((0.0, 0.0, -0.005 * u * u))
            sc = 1.0 - 0.68 * (u * u)
            ob.location, ob.scale = p, Vector((sc, 0.85 + 0.55 * u, sc))
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(fa, fb)], total_frames=tf)
        out.append(ob)
    return out


def build_p24_env_and_props(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Assemble Armored Mint Vault set, metallic single quarter, open top-loading vise + kraft rolls, CNC cutaway & cone."""
    tf = int(C.TOTAL_FRAMES)
    room = W4SET.build_wave4_room_shell(
        scene, col, preset="gold_vault", room_bounds=C.ROOM_BOUNDS, bench_z=C.Z_TABLE,
        bench_rgb=(0.045, 0.115, 0.068), wall_rgb=(0.13, 0.145, 0.17), floor_rgb=(0.10, 0.11, 0.125),
        hdri_name="studio_small_09", hdri_str=0.86, key_kelvin=3100.0, rim_kelvin=6600.0,
        key_w=135.0, rim_w=76.0, key_pos=(-1.05, -0.80, 2.08), rim_pos=(1.22, 1.05, 1.98),
        target_pos=(0.0, -0.18, C.Z_LINE), is_outdoor=False,
    )
    mats = GEO.build_p24_materials(C.COIN_RAD)
    if (fmat := bpy.data.materials.get("Mat_Env_W4_Floor")) is not None and fmat.use_nodes and (fnt := fmat.node_tree):
        for nd in list(fnt.nodes):
            if nd.type == "MIX" and getattr(nd, "blend_type", "") == "MULTIPLY":
                if nd.name == "V3_CreviceAOMix": nd.inputs[0].default_value = 0.24
                elif not nd.inputs[7].is_linked and max(nd.inputs[7].default_value[:3]) < 0.30:
                    nd.inputs[7].default_value = (0.92, 1.02, 1.08, 1.0)
                    if nd.inputs[6].is_linked:
                        src_s = nd.inputs[6].links[0].from_socket; fnt.links.remove(nd.inputs[6].links[0])
                        gm = fnt.nodes.new("ShaderNodeGamma"); gm.inputs["Gamma"].default_value = 0.42
                        fnt.links.new(src_s, gm.inputs["Color"]); fnt.links.new(gm.outputs["Color"], nd.inputs[6])
    dressing = _build_vault_dressing(col, C, mats)
    # Soft diffuse-only studio wall/floor bounce fills (visible_glossy=False) killing dark voids in f=179..525!
    dressing.extend([
        _add_bounce_area(col, "L_P24_LowCornerBounce", (-0.42, 0.42, 0.94), (-2.15, 1.85, 0.36), (2.20, 1.25), 145.0, 3800.0, [(179, 315)], tf),
        _add_bounce_area(col, "L_P24_RearFloorBounce", (-0.90, 1.25, 1.15), (-1.35, 1.75, 0.00), (2.20, 1.80), 85.0, 3800.0, [(179, 525)], tf, spr=100.0),
        _add_bounce_area(col, "L_P24_RewindWallFill", (-0.52, -1.08, 1.72), (-2.34, -1.78, 1.62), (2.40, 1.65), 165.0, 3700.0, [(316, 369)], tf),
        _add_bounce_area(col, "L_P24_RewindBackFill", (0.20, -1.45, 1.76), (-0.75, -2.42, 1.58), (2.20, 1.50), 125.0, 3700.0, [(316, 369)], tf),
    ])

    # 1. Act-1 Unblocked Stand + Realistic 238-Seg Metallic Cupronickel Single Quarter (f=1..369)
    clip_ob = _build_single_coin_stand(col, C, mats)
    SA.keyframe_visibility(clip_ob, [(1, 369)], total_frames=tf)

    c1_ob = GEO.finish_mesh(col, "Hero_P24_SingleQuarter", GEO.build_single_perforated_quarter_bmesh(C.COIN_RAD, C.COIN_THICK, 238, C.COIN_REEDS), [mats["quarter_face"], mats["copper"]], loc=(0.0, C.Y_COIN1, C.Z_LINE))
    es = c1_ob.modifiers.new("FlatCoinFace", "EDGE_SPLIT"); es.use_edge_angle, es.split_angle = True, math.radians(38.0)
    c1_dent, c1_rip = GEO.add_single_quarter_rip_shapekey(c1_ob, C.COIN_RAD)
    for fr in sorted(set(range(1, 370, 4)) | set(range(112, 146)) | set(range(315, 344, 2)) | {315, 336, 364, 369}):
        p1, r1, w_rip_raw = C.single_coin_pose_at(float(fr))
        w_dent = (C.smoothstep(113.0, 118.0, float(fr)) * (1.0 - 0.72 * C.smoothstep(120.0, 134.0, float(fr)))) if fr <= 315 else (0.28 * w_rip_raw)
        w_rip = C.smoothstep(118.0, 134.0, float(fr)) if fr <= 315 else w_rip_raw
        c1_ob.location, c1_ob.rotation_euler, c1_dent.value, c1_rip.value = Vector(p1), Euler(r1, "XYZ"), float(w_dent), float(w_rip)
        c1_ob.keyframe_insert("location", frame=fr); c1_ob.keyframe_insert("rotation_euler", frame=fr)
        c1_dent.keyframe_insert("value", frame=fr); c1_rip.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp([c1_ob, c1_ob.data.shape_keys], "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(c1_ob, [(1, 369)], total_frames=tf)

    # Cool silver grazing rim strictly light-linked to single quarter (f=79..315) + golden impact glint (f=116..125)
    ll_c1 = bpy.data.collections.get("LL_P24_SingleQuarterOnly") or bpy.data.collections.new("LL_P24_SingleQuarterOnly")
    if c1_ob.name not in ll_c1.objects: ll_c1.objects.link(c1_ob)
    dressing.append(_add_bounce_area(col, "L_P24_Coin1MetalRim", (-0.16, C.Y_COIN1 - 0.18, C.Z_LINE + 0.14), (0.0, C.Y_COIN1, C.Z_LINE), (0.20, 0.14), 7.5, 6200.0, [(79, 315)], tf, glossy=True, spr=56.0, ll_col=ll_c1))
    gl_d = bpy.data.lights.new("L_P24_Coin1ImpactGlint_Data", type="POINT"); gl_d.shadow_soft_size = 0.012
    if hasattr(gl_d, "use_temperature"): gl_d.use_temperature, gl_d.temperature, gl_d.color = True, 2700.0, (1.0, 1.0, 1.0)
    gl_o = bpy.data.objects.new("L_P24_Coin1ImpactGlint", gl_d); gl_o.location = Vector((0.008, C.Y_SINGLE_FRONT - 0.014, C.Z_LINE + 0.005))
    gl_o.visible_camera = False; col.objects.link(gl_o)
    for fr_g, eg in ((1, 0.0), (115, 0.0), (116, 7.5), (118, 6.0), (122, 2.8), (126, 0.0), (tf, 0.0)):
        gl_d.energy = float(eg); gl_d.keyframe_insert("energy", frame=fr_g)
    SA.set_fcurve_interp(gl_d, "CONSTANT", data_paths=("energy",)); SA.keyframe_visibility(gl_o, [(116, 126)], total_frames=tf); dressing.append(gl_o)

    # 2. Act-2 Open Top-Loading Vise + 3 Zero-Clip Matte Kraft Rolls with Coin-Face Relief Ends (f=370..525)
    vise_intact, vise_jaw = _build_open_top_vise(col, C, mats, tf)
    seg_len = (C.STACK_LEN / 3.0) - 0.0024  # 1.0mm clean Y gap between adjacent crimped rolls (ZERO clipping!)
    stack_rolls: list[Any] = []
    for si, (f_show, f_drop0, f_land) in enumerate(((370, 370, 370), (376, 376, 408), (412, 412, 442))):
        cy = C.Y_STACK_FRONT + (si + 0.5) * (C.STACK_LEN / 3.0)
        bm_sr = GEO.build_kraft_quarter_roll_bmesh(C.COIN_RAD, seg_len, segs=48, show_coins=10)
        ro = GEO.finish_mesh(col, f"Prop_P24_KraftRollSeg_{si + 1:02d}", bm_sr, [mats["kraft"], mats["quarter_face"], mats["copper"]], loc=(0.0, cy, C.Z_LINE), smooth=True)
        es_r = ro.modifiers.new("FlatRollEnds", "EDGE_SPLIT"); es_r.use_edge_angle, es_r.split_angle = True, math.radians(38.0)
        if si == 0:
            ro.location = Vector((0.0, cy, C.Z_LINE)); ro.keyframe_insert("location", frame=370); ro.keyframe_insert("location", frame=525)
        else:
            x_drop = 0.0028
            for fr in range(f_drop0, f_land + 5):
                u = (fr - f_drop0) / float(max(1, f_land - f_drop0)) if fr <= f_land else 1.0
                dz = (0.24 * ((1.0 - u) ** 2.0)) if fr <= f_land else (0.0016 * math.sin(math.pi * ((fr - f_land) / 4.0)) * (1.0 - (fr - f_land) / 4.0))
                ro.location = Vector((x_drop, cy, C.Z_LINE + dz)); ro.keyframe_insert("location", frame=fr)
            for fr_c, xc in ((450, x_drop), (464, 0.0004), (468, 0.0), (525, 0.0)):
                ro.location = Vector((xc, cy, C.Z_LINE)); ro.keyframe_insert("location", frame=fr_c)
        SA.set_fcurve_interp(ro, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ro, [(f_show, 525)], total_frames=tf); stack_rolls.append(ro)

    # 3. Act-3 & 4: High-Subdiv 64-Seg Silvery Cupronickel CNC Cutaway + Torn Kraft Sleeve + Solid Exit Bulge Dome!
    vise_cnc = _build_cnc_half_vise(col, C, mats, tf)
    torn_kraft = GEO.build_torn_kraft_cnc_half_wrapper(col, C, mats); SA.keyframe_visibility(torn_kraft, [(526, 1054)], total_frames=tf)

    cnc_coins, cnc_kfs = [], sorted(set(range(526, 1012, 6)) | {526, 702, 738, 739, 864, 960, 989, 1001, 1054})
    for i in range(C.N_COINS):
        co = GEO.finish_mesh(col, f"Hero_P24_CNCCoin_{i + 1:02d}", GEO.build_cnc_half_quarter_bmesh(C.COIN_RAD, C.COIN_THICK, 64, C.COIN_REEDS), [mats["silver"], mats["copper"]], loc=(0.0, C.coin_stack_y(i), C.Z_LINE))
        sk = GEO.add_cnc_coin_cup_shapekey(co, i, C.N_COINS, C.COIN_RAD)
        for fr in cnc_kfs: sk.value = float(C.coin_cup_weight_at(i, float(fr))); sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(co.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(co, [(526, 1054)], total_frames=tf); cnc_coins.append(co)

    # Solid metallic cupronickel exit dome overlapped 2.5mm deeper inside Coin #30 & -0.12mm X recessed (ZERO slit / z-fight!)
    weld_cap, weld_sk = GEO.build_welded_nose_cap(col, mats)
    for fr in sorted(set(range(910, 1055, 6)) | {915, 930, 960, 989, 1001, 1054}):
        weld_cap.location = Vector((-0.00012, C.Y_STACK_BACK - 0.0039, C.Z_LINE))
        weld_sk.value = float(C.smoothstep(918.0, 1001.0, float(fr)) ** 0.85)
        weld_cap.keyframe_insert("location", frame=fr); weld_sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp([weld_cap, weld_cap.data.shape_keys], "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(weld_cap, [(918, 1054)], total_frames=tf)

    # 4. Crisp Tapered Golden-Amber Impact Sparks (f=116..135 front+exit; f=526..548 bullet nose!) + 1.25x Climax Cone Trophy
    sh1 = W4SET.build_shatter_debris_burst(col, "VFX_P24_FoilShards", (0.0, C.Y_COIN1 + 0.005, C.Z_LINE), 10, mat=mats["copper"], f_impact=C.EV["coin1_hit"], f_end=220, vel_dir=(0.0, 1.0, 0.14), spread=0.52, size_range=(0.0018, 0.0042), seed=241)
    sp1_f = _build_micro_spark_streaks(col, "VFX_P24_Coin1FrontSparks", (0.0, C.Y_SINGLE_FRONT - 0.0012, C.Z_LINE), 14, mats["spark_fine"], f0=116, f1=136, main_dir=(0.22, -0.35, 0.14), speed_range=(0.026, 0.078), seed=244, tf=tf, spread_range=(0.55, 1.45), rad_range=(0.00014, 0.00024), len_range=(0.0042, 0.0092), immediate_n=10)
    sp1_b = _build_micro_spark_streaks(col, "VFX_P24_Coin1ExitSparks", (0.0, C.Y_SINGLE_BACK + 0.0015, C.Z_LINE), 10, mats["spark_fine"], f0=120, f1=142, main_dir=(0.18, 0.88, 0.24), speed_range=(0.042, 0.115), seed=248, tf=tf, spread_range=(0.25, 0.82), rad_range=(0.00013, 0.00022), len_range=(0.0045, 0.0095), immediate_n=4)
    sp2 = _build_micro_spark_streaks(col, "VFX_P24_CNCEntrySparks", (0.002, C.Y_STACK_FRONT + 0.0105, C.Z_LINE), 14, mats["spark_fine"], f0=526, f1=548, main_dir=(0.45, -0.45, 0.22), speed_range=(0.008, 0.022), seed=245, tf=tf, spread_range=(0.35, 1.15), rad_range=(0.00007, 0.00013), len_range=(0.0028, 0.0056), immediate_n=6)
    sp3 = _build_micro_spark_streaks(col, "VFX_P24_CNCShearSparks", (0.003, C.Y_STACK_MID + 0.006, C.Z_LINE), 8, mats["spark_fine"], f0=860, f1=880, main_dir=(0.30, -0.78, 0.35), speed_range=(0.012, 0.030), seed=246, tf=tf, rad_range=(0.00008, 0.00014), len_range=(0.0030, 0.0062))

    payoff_root, pay_mesh = GEO.build_payoff_welded_cone(col, C, mats, hero_scale=1.25)
    SA.keyframe_visibility(pay_mesh, [(1055, int(C.STACK_DROP_FRAME))], total_frames=int(C.STACK_DROP_FRAME))

    return {
        "room": room, "mats": mats, "dressing": dressing, "single_clip": clip_ob, "single_quarter": c1_ob,
        "vise_intact": vise_intact, "vise_jaw": vise_jaw, "stack_intact": stack_rolls, "vise_cnc": vise_cnc,
        "torn_kraft": torn_kraft, "cnc_coins": cnc_coins, "welded_cap": weld_cap,
        "shards": sh1 + sp1_f + sp1_b + sp2 + sp3, "payoff_cone": payoff_root, "payoff_mesh": pay_mesh,
    }
