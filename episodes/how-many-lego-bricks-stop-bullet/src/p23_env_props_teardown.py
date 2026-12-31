"""p23_env_props_teardown.py — S3-23 Sunlit LEGO Maker Workshop, Deep Glossy ABS Shaders & Anti-Wash Lighting (<= 230L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets, p23_lego_mechanics as P23M, studio_animation as SA, studio_wave4_sets as W4SET  # noqa: E402


def _build_melted_abs_mat(ref_obj: Any, C: Any, *, name: str = "Mat_P23_MeltedABS", charred_bore: bool = False) -> Any:
    """Dark charred obsidian-ABS scorched rim shader (subtle ember glow, zero salmon blob, 100% local Object coords)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, mp, n_sm, n_bl, mx_c, mr_r, bmp, gv, m_em = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeBump", "ShaderNodeValue", "ShaderNodeMath"))
    tc.object, mp.inputs["Scale"].default_value, gv.name, m_em.operation = ref_obj, (48.0, 9.0, 48.0), f"P23_Glow_{'Bore' if charred_bore else 'Collar'}", "MULTIPLY"
    n_sm.inputs["Scale"].default_value, n_sm.inputs["Detail"].default_value, n_bl.inputs["Scale"].default_value, n_bl.inputs["Detail"].default_value = (42.0 if charred_bore else 36.0), 6.0, 190.0, 5.0
    mx_c.data_type, mx_c.clamp_factor = "RGBA", True
    mx_c.inputs[6].default_value = (0.006, 0.005, 0.005, 1.0)
    mx_c.inputs[7].default_value = (0.020, 0.012, 0.009, 1.0) if charred_bore else (0.048, 0.015, 0.004, 1.0)
    mr_r.clamp, mr_r.inputs["From Min"].default_value, mr_r.inputs["From Max"].default_value = True, 0.22, 0.78
    mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = (0.64, 0.86) if charred_bore else (0.24, 0.44)
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = (0.48 if charred_bore else 0.38), 0.0011
    for k, v in (("Metallic", 0.0), ("IOR", 1.54), ("Specular IOR Level", 0.22 if charred_bore else 0.36), ("Coat Weight", 0.0 if charred_bore else 0.16), ("Coat Roughness", 0.12), ("Emission Color", (1.0, 0.24, 0.008, 1.0))):
        if k in bs.inputs: bs.inputs[k].default_value = v
    for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], n_sm.inputs["Vector"]), (tc.outputs["Object"], n_bl.inputs["Vector"]), (n_sm.outputs["Fac"], mx_c.inputs[0]), (mx_c.outputs[2], bs.inputs["Base Color"]), (n_bl.outputs["Fac"], mr_r.inputs["Value"]), (mr_r.outputs["Result"], bs.inputs["Roughness"]), (n_sm.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (n_sm.outputs["Fac"], m_em.inputs[0]), (gv.outputs[0], m_em.inputs[1]), (m_em.outputs["Value"], bs.inputs["Emission Strength"]), (bs.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(a, b)
    glow_mult = 0.0 if charred_bore else 0.32
    for fr in (1, 645, 655, 720, 760, 828, 934, 1020, 1076, 1134, 1135, C.TOTAL_FRAMES):
        gv.outputs[0].default_value = float(C.melt_glow_at(fr)) * glow_mult; gv.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED"); return mat


def _build_pegboard_mat(ref_obj: Any) -> Any:
    """Matte warm-slate maker workshop pegboard shader (kills blinding white glare behind hero on f1135..1222)."""
    mat = bpy.data.materials.get("Mat_P23_Pegboard") or bpy.data.materials.new("Mat_P23_Pegboard")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, sep, sx, sz, fx, fz, subx, subz, mx2, mz2, add, sq, mr, mxc, bmp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeBump"))
    tc.object, bs.inputs["Roughness"].default_value = ref_obj, 0.86
    if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.16
    sx.operation = sz.operation = mx2.operation = mz2.operation = "MULTIPLY"; sx.inputs[1].default_value = sz.inputs[1].default_value = 39.37
    fx.operation = fz.operation = "FRACT"; subx.operation = subz.operation = "SUBTRACT"; subx.inputs[1].default_value = subz.inputs[1].default_value = 0.5
    add.operation, sq.operation, mr.clamp, mr.interpolation_type = "ADD", "SQRT", True, "SMOOTHSTEP"
    for k, v in (("From Min", 0.14), ("From Max", 0.19), ("To Min", 0.0), ("To Max", 1.0)): mr.inputs[k].default_value = v
    mxc.data_type, mxc.clamp_factor, mxc.inputs[6].default_value, mxc.inputs[7].default_value = "RGBA", True, (0.008, 0.009, 0.010, 1.0), (0.078, 0.082, 0.088, 1.0)
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.52, 0.0028
    for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], sx.inputs[0]), (sep.outputs["Z"], sz.inputs[0]), (sx.outputs["Value"], fx.inputs[0]), (sz.outputs["Value"], fz.inputs[0]), (fx.outputs["Value"], subx.inputs[0]), (fz.outputs["Value"], subz.inputs[0]), (subx.outputs["Value"], mx2.inputs[0]), (subx.outputs["Value"], mx2.inputs[1]), (subz.outputs["Value"], mz2.inputs[0]), (subz.outputs["Value"], mz2.inputs[1]), (mx2.outputs["Value"], add.inputs[0]), (mz2.outputs["Value"], add.inputs[1]), (add.outputs["Value"], sq.inputs[0]), (sq.outputs["Value"], mr.inputs["Value"]), (mr.outputs["Result"], mxc.inputs[0]), (mxc.outputs[2], bs.inputs["Base Color"]), (mr.outputs["Result"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat


def _try_load_ph(
    col: Any, asset_id: str, res: str, name: str, loc: Sequence[float],
    rot_z_deg: float, max_dim: float, *, rot_xy_deg: tuple[float, float] = (0.0, 0.0),
) -> Any:
    try:
        ob = cc0_assets.load_polyhaven_model(asset_id, res=res, root_name=name, collection=col, target_max_dim_m=max_dim, ground_z0=True)
        ob.location = Vector(loc)
        ob.rotation_euler = Euler((math.radians(rot_xy_deg[0]), math.radians(rot_xy_deg[1]), math.radians(rot_z_deg)), "XYZ")
        if abs(rot_xy_deg[0]) > 1e-3 or abs(rot_xy_deg[1]) > 1e-3:
            bpy.context.view_layer.update()
            zs: list[float] = []
            stack = [ob]
            while stack:
                cur = stack.pop()
                if cur.type == "MESH" and cur.data:
                    zs.extend(float((cur.matrix_world @ Vector(c)).z) for c in cur.bound_box)
                stack.extend(list(cur.children))
            if zs:
                ob.location.z += float(loc[2]) - min(zs)
                bpy.context.view_layer.update()
        return ob
    except Exception:
        return None


def _build_ao_bevel_mat(
    name: str, rgb: Sequence[float], ref_obj: Any, *, n_sc: float, ao_d: float, ao_lo: float,
    bev_r: float, bmp_s: float, bmp_d: float, bsdf_vals: Sequence[tuple[str, Any]],
    rough_range: tuple[float, float] | None = None,
) -> Any:
    """Local-space AO + Bevel + micro-bump Principled PBR builder for deep glossy ABS & machined dark gunmetal."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, ns, ao, mr_ao, mx_c, bev, bmp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeBevel", "ShaderNodeBump"))
    tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = ref_obj, n_sc, 5.0
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, ao_d
    mr_ao.clamp, mr_ao.inputs["To Min"].default_value, mr_ao.inputs["To Max"].default_value = True, ao_lo, 1.0
    mx_c.data_type, mx_c.blend_type, mx_c.clamp_factor, mx_c.clamp_result = "RGBA", "MULTIPLY", True, True
    mx_c.inputs[0].default_value, mx_c.inputs[6].default_value = 1.0, (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bev.samples, bev.inputs["Radius"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 4, bev_r, bmp_s, bmp_d
    for k, v in bsdf_vals:
        if k in bs.inputs: bs.inputs[k].default_value = v
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ao.outputs["AO"], mr_ao.inputs["Value"]), (mr_ao.outputs["Result"], mx_c.inputs[7]), (mx_c.outputs[2], bs.inputs["Base Color"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bev.outputs["Normal"], bmp.inputs["Normal"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(a, b)
    if rough_range is not None:
        mr_rg = n("ShaderNodeMapRange"); mr_rg.clamp = True
        mr_rg.inputs["From Min"].default_value, mr_rg.inputs["From Max"].default_value = 0.25, 0.75
        mr_rg.inputs["To Min"].default_value, mr_rg.inputs["To Max"].default_value = float(rough_range[0]), float(rough_range[1])
        nt.links.new(ns.outputs["Fac"], mr_rg.inputs["Value"]); nt.links.new(mr_rg.outputs["Result"], bs.inputs["Roughness"])
    return mat


def _build_p23_abs_mat(name: str, rgb: Sequence[float], ref_obj: Any) -> Any:
    """Deep glossy injection-molded primary LEGO ABS (Rough=0.14, Coat=0.60/0.04, IOR=1.54, rich AO crevice depth)."""
    return _build_ao_bevel_mat(
        name, rgb, ref_obj, n_sc=140.0, ao_d=0.010, ao_lo=0.38, bev_r=0.00035, bmp_s=0.022, bmp_d=0.00008,
        bsdf_vals=(("Metallic", 0.0), ("Roughness", 0.14), ("IOR", 1.54), ("Specular IOR Level", 0.55), ("Subsurface Weight", 0.0), ("Coat Weight", 0.60), ("Coat Roughness", 0.04), ("Coat IOR", 1.54)),
        rough_range=(0.115, 0.165),
    )


def _key_light_steps(lo: Any, steps: Sequence[tuple[int, float]], tf: int) -> None:
    if lo is None or lo.data is None: return
    for fr, en in steps:
        lo.data.energy = float(en); lo.data.keyframe_insert("energy", frame=max(1, min(tf, int(fr))))
    SA.set_fcurve_interp(lo.data, "CONSTANT", data_paths=("energy",))


def _key_light_dim(lo: Any, normal_w: float, cut_w: float, f_td0: int, f_td1: int, tf: int) -> None:
    """Dim broad frontal room fills during macro cutaway so hollow primary ABS bricks hold deep glossy saturation."""
    _key_light_steps(lo, ((1, normal_w), (f_td0 - 1, normal_w), (f_td0, cut_w), (f_td1, cut_w), (f_td1 + 1, normal_w), (tf, normal_w)), tf)


def _build_workshop_and_clamp(scene: Any, env_col: Any, prop_col: Any, lego_mats: list[Any], ref_root: Any, C: Any) -> dict[str, Any]:
    """Sunlit maker workshop (anti-wash sculptural Kelvin lighting + warm -X wall bounce), vise & flat grounded tools."""
    env = W4SET.build_wave4_room_shell(
        scene, env_col, preset="toy_room",
        room_bounds=(C.ROOM_X_MIN, C.ROOM_X_MAX, C.ROOM_Y_MIN, C.ROOM_Y_MAX, C.ROOM_Z_MIN, C.ROOM_Z_MAX),
        bench_z=C.Z_BENCH, bench_rgb=(0.36, 0.22, 0.11), wall_rgb=(0.44, 0.42, 0.39), floor_rgb=(0.22, 0.15, 0.10),
        hdri_name="empty_workshop", hdri_str=0.46, key_kelvin=3100.0, rim_kelvin=6200.0, key_w=54.0, rim_w=38.0,
        key_pos=(-1.22, -0.58, 2.18), rim_pos=(1.25, 1.05, 2.25), target_pos=(0.0, 0.0, C.Z_LINE), is_outdoor=False,
    )
    f_td0, f_td1, tf = int(C.BEATS["4B_CUTAWAY_CRUSH"][0]), int(C.BEATS["5_STUD14_DEAD_STOP"][1]), int(C.TOTAL_FRAMES)
    for lk, deg, en, dfac, sfac in (
        ("key", 58.0, 52.0, 0.80, 1.05), ("rim", 56.0, 36.0, 0.70, 1.00),
        ("fill", 66.0, 8.5, 0.65, 0.0), ("hero_base_key", 54.0, 16.0, 0.72, 0.0),
    ):
        if (lo_k := env["lights"].get(lk)) is not None and lo_k.data is not None:
            lo_k.data.energy = float(en)
            for attr, val in (("spread", math.radians(deg)), ("diffuse_factor", dfac), ("specular_factor", sfac)):
                if hasattr(lo_k.data, attr): setattr(lo_k.data, attr, val)
    if (hbk := env["lights"].get("hero_base_key")) is not None:
        hbk.location = Vector((-0.70, -1.18, 2.04))
        hbk.rotation_euler = (Vector(C.HERO_HEAD_CENTER) - hbk.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        _key_light_dim(hbk, 16.0, 5.0, f_td0, f_td1, tf)
    _key_light_dim(env["lights"].get("fill"), 8.5, 3.0, f_td0, f_td1, tf)
    _key_light_dim(env["lights"].get("key"), 52.0, 30.0, f_td0, f_td1, tf)
    # Keep moody workshop tone behind hero on f1135..1222 while preserving 100% bright clean wall behind f1223..1296 ched!
    _key_light_steps(env["lights"].get("back_wall_wash"), ((1, 88.0), (1134, 88.0), (1135, 68.0), (1222, 68.0), (1223, 135.0), (tf, 135.0)), tf)
    _key_light_steps(env["lights"].get("hero_back_glow"), ((1, 52.0), (1134, 52.0), (1135, 38.0), (1222, 38.0), (1223, 85.0), (tf, 85.0)), tf)

    # Soft warm -X workshop wall bounce (kills #000000 upper wall on f0115..0900 & dark pre-flash on f0551; protects f1..6!)
    lb_d = bpy.data.lights.new("L_P23_LeftWallBounce_Data", "AREA")
    lb_d.shape, lb_d.size, lb_d.size_y, lb_d.energy = "RECTANGLE", 3.4, 1.65, 95.0
    for attr, val in (("use_temperature", True), ("temperature", 3600.0), ("color", (1.0, 1.0, 1.0)), ("spread", math.radians(118.0)), ("diffuse_factor", 1.0), ("specular_factor", 0.0)):
        if hasattr(lb_d, attr): setattr(lb_d, attr, val)
    lb_o = bpy.data.objects.new("L_P23_LeftWallBounce", lb_d); env_col.objects.link(lb_o)
    lb_o.location = Vector((-0.45, -0.55, 1.86))
    lb_o.rotation_euler = (Vector((C.ROOM_X_MIN, -0.55, 1.56)) - lb_o.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lb_o.visible_camera = lb_o.visible_glossy = lb_o.visible_transmission = False
    if hasattr(lb_o, "visible_volume_scatter"): lb_o.visible_volume_scatter = False
    _key_light_steps(lb_o, ((1, 48.0), (66, 48.0), (67, 92.0), (550, 92.0), (551, 110.0), (597, 110.0), (598, 92.0), (1134, 92.0), (1135, 42.0), (tf, 42.0)), tf)

    m_bench, m_steel = env["bench_top"].data.materials[0], env["bench_frame"].data.materials[0]
    m_vise = _build_ao_bevel_mat("Mat_P23_GunmetalVise", (0.032, 0.036, 0.042), ref_root, n_sc=95.0, ao_d=0.016, ao_lo=0.45, bev_r=0.0009, bmp_s=0.045, bmp_d=0.00018, bsdf_vals=(("Metallic", 0.90), ("Roughness", 0.32), ("Anisotropic", 0.45), ("Coat Weight", 0.0)))
    m_bolt = _build_ao_bevel_mat("Mat_P23_ViseBoltSteel", (0.10, 0.11, 0.13), ref_root, n_sc=110.0, ao_d=0.012, ao_lo=0.45, bev_r=0.0006, bmp_s=0.035, bmp_d=0.00014, bsdf_vals=(("Metallic", 0.92), ("Roughness", 0.26), ("Anisotropic", 0.50), ("Coat Weight", 0.0)))
    zb, zbase = float(C.Z_BENCH), float(C.Z_WALL_BASE)

    # Flush-joined oak workbench extension (-1.64..-1.14) so Glock Ransom Rest @ Y=-1.327 sits 100% grounded!
    bm_ex = bmesh.new(); P23M.box(bm_ex, (0.0, -1.39, zb - 0.028), (1.84, 0.50, 0.056), mi=0)
    for sx in (-0.835, 0.835):
        P23M.box(bm_ex, (sx, -1.56, 0.008), (0.076, 0.076, 0.016), mi=1); P23M.box(bm_ex, (sx, -1.56, 0.016 + 0.5 * (zb - 0.072)), (0.052, 0.052, zb - 0.072), mi=1)
        P23M.box(bm_ex, (sx, -1.35, zb - 0.085), (0.036, 0.44, 0.058), mi=1)
    P23M.box(bm_ex, (0.0, -1.56, zb - 0.085), (1.67, 0.036, 0.058), mi=1)
    P23M.bm_obj(env_col, "Env_P23_BenchExtension", bm_ex, [m_bench, m_steel])

    # Slim CNC-machined dark gunmetal bench vise (flush Z_BENCH -> Z_WALL_BASE) with beveled jaws, bolts & leadscrew
    bm_cl = bmesh.new()
    P23M.box(bm_cl, (0.0, 0.0, zb + 0.007), (0.114, 0.140, 0.014), mi=0)
    P23M.box(bm_cl, (0.0, 0.0, 0.5 * (zb + 0.014 + zbase - 0.032)), (0.042, 0.092, zbase - zb - 0.046), mi=0)
    P23M.box(bm_cl, (0.0, 0.0, zb + 0.075), (0.076, 0.026, 0.016), mi=0)
    P23M.box(bm_cl, (0.0, 0.0, zbase - 0.019), (0.094, 0.128, 0.026), mi=0)
    for sx in (-0.0475, 0.0475): P23M.box(bm_cl, (sx, 0.0, zbase - 0.004), (0.010, 0.122, 0.025), mi=0)
    bmesh.ops.bevel(bm_cl, geom=list(bm_cl.edges), offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
    for sx in (-0.034, 0.034):
        for sy in (-0.046, 0.046):
            P23M.cyl(bm_cl, (sx, sy, 0.5 * (zb + 0.014 + zbase - 0.032)), 0.0075, zbase - zb - 0.046, segs=16, mi=1)
            P23M.cyl(bm_cl, (sx * 1.32, sy * 1.24, zb + 0.0165), 0.0052, 0.005, segs=6, mi=1)
    for sx in (-0.0535, 0.0535):
        for sy in (-0.038, 0.038): P23M.cyl(bm_cl, (sx, sy, zbase - 0.003), 0.0042, 0.0055, segs=6, mi=1, axis="X")
    P23M.cyl(bm_cl, (0.060, 0.0, zbase - 0.020), 0.0062, 0.028, segs=16, mi=1, axis="X")
    P23M.cyl(bm_cl, (0.078, 0.0, zbase - 0.020), 0.0102, 0.011, segs=18, mi=0, axis="X")
    P23M.cyl(bm_cl, (0.078, 0.0, zbase - 0.020), 0.0036, 0.054, segs=12, mi=1, axis="Y")
    P23M.box(bm_cl, (0.0, 0.0, zbase - 0.0031), (C.WALL_W + 0.008, 0.118, 0.0062), mi=2)
    clamp_ob = P23M.bm_obj(prop_col, "Prop_P23_BenchClamp", bm_cl, [m_vise, m_bolt, lego_mats[3]])

    # Rear warm-slate maker pegboard + oak shelf + 5 deep-primary color-sorted glossy LEGO storage bins (colorful BG bokeh!)
    peg_root = bpy.data.objects.new("Env_P23_PegboardRoot", None); env_col.objects.link(peg_root)
    bm_bg = bmesh.new(); P23M.box(bm_bg, (0.0, C.ROOM_Y_MAX - 0.025, 1.56), (2.40, 0.022, 1.12), mi=0); P23M.box(bm_bg, (0.0, C.ROOM_Y_MAX - 0.11, 1.24), (1.92, 0.18, 0.026), mi=1)
    P23M.bm_obj(env_col, "Env_P23_MakerPegboard", bm_bg, [_build_pegboard_mat(peg_root), m_bench], parent=peg_root)
    bm_bn = bmesh.new()
    for bi in range(5):
        bx = -0.68 + bi * 0.34; P23M.box(bm_bn, (bx, C.ROOM_Y_MAX - 0.11, 1.335), (0.26, 0.15, 0.16), mi=bi); P23M.box(bm_bn, (bx, C.ROOM_Y_MAX - 0.18, 1.32), (0.14, 0.016, 0.055), mi=4)
    P23M.bm_obj(env_col, "Env_P23_ColorBins", bm_bn, lego_mats, parent=peg_root)

    # Scattered spare 2x4 LEGO bricks on oak bench + grounded desk lamp (clear of wall top!) + FLAT grounded hand tools!
    bm_sp, rng = bmesh.new(), random.Random(2307)
    for idx in range(18):
        P23M.add_lego_brick_bm(bm_sp, rng.choice((-1.0, 1.0)) * rng.uniform(0.24, 0.62), rng.uniform(-0.75, 0.24), zb, 4, 2, idx % 5, C, studs=True, hollow=False, stud_segs=10)
    P23M.bm_obj(prop_col, "Prop_P23_BenchSpareBricks", bm_sp, lego_mats)
    lamp_ob = _try_load_ph(env_col, "desk_lamp_arm_01", "2k", "Env_P23_DeskLamp", C.LAMP_POS, 138.0, 0.44)
    _try_load_ph(env_col, "adjustable_wrench", "1k", "Env_P23_Wrench", (0.58, -0.32, zb), 24.0, 0.22, rot_xy_deg=(90.0, 0.0))
    _try_load_ph(env_col, "flathead_screwdriver", "1k", "Env_P23_Driver", (0.64, -0.14, zb), -18.0, 0.22, rot_xy_deg=(90.0, 0.0))
    _try_load_ph(env_col, "cross_pein_hammer", "1k", "Env_P23_Hammer", (-0.68, 0.16, zb), 34.0, 0.30, rot_xy_deg=(90.0, 0.0))

    # Gentle warm practical desk-lamp pool onto oak bench (zero hot-spot on LEGO wall or room walls!)
    ld = bpy.data.lights.new("L_P23_DeskLampSpot_Data", "SPOT")
    ld.energy, ld.spot_size, ld.spot_blend, ld.shadow_soft_size = 4.0, math.radians(62.0), 0.72, 0.08
    if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature = True, 2950.0
    lo = bpy.data.objects.new("L_P23_DeskLampSpot", ld); env_col.objects.link(lo)
    lo.location = Vector((C.LAMP_POS[0] - 0.12, C.LAMP_POS[1] - 0.10, zb + 0.40))
    lo.rotation_euler = (Vector((0.36, -0.14, zb + 0.04)) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    return {"env": env, "clamp": clamp_ob, "lamp": lamp_ob, "lamp_light": lo, "left_wall_bounce": lb_o}


def build_lego_world_and_props(scene: Any, env_col: Any, prop_col: Any, fx_col: Any, C: Any) -> dict[str, Any]:
    """Assemble sunlit LEGO workshop, machined gunmetal vise, dynamic collapse thin wall & hollow CNC cutaway."""
    ref_root = bpy.data.objects.new("Ref_P23_LegoLocalRoot", None); prop_col.objects.link(ref_root)
    lego_mats = [_build_p23_abs_mat(f"Mat_P23_LEGO_{k}", C.LEGO_PALETTE[k], ref_root) for k in C.LEGO_COLOR_ORDER]
    m_melt = _build_melted_abs_mat(ref_root, C, name="Mat_P23_MeltedABS", charred_bore=False)
    m_char = _build_melted_abs_mat(ref_root, C, name="Mat_P23_CharredBore", charred_bore=True)
    ws = _build_workshop_and_clamp(scene, env_col, prop_col, lego_mats, ref_root, C)
    thin = P23M.build_thin_wall_and_shrapnel(prop_col, fx_col, lego_mats, C)
    thick = P23M.build_thick_wall_and_cnc_cutaway(prop_col, fx_col, lego_mats, m_melt, m_char, C)
    return {**ws, **thin, **thick, "lego_mats": lego_mats, "melt_mat": m_melt, "char_mat": m_char, "ref_root": ref_root}
