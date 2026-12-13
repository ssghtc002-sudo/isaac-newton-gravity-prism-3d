"""sniper_env.py — Episode #3 Golden-Hour Alpine 4K HDRI, Granite Outcrop, Cordura Sandbag & Rim Lighting (<= 340 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import sniper_contract as C


def _wire_hdri_branch(
    nt: Any, exr_img: Any, strength: float, rot_deg: tuple[float, float, float],
    fallback: tuple[float, float, float, float], sat: float | None = None, val: float | None = None,
    warm_tint: tuple[float, float, float, float] | None = None, warm_fac: float = 0.0,
) -> Any:
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    if exr_img is None:
        bg.inputs["Color"].default_value = fallback
        return bg
    tc, mp, env = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
    mp.inputs["Rotation"].default_value, env.image = tuple(math.radians(a) for a in rot_deg), exr_img
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    col_out = env.outputs["Color"]
    if sat is not None or val is not None:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Hue"].default_value = 0.50
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = (1.0 if sat is None else sat), (1.0 if val is None else val)
        nt.links.new(col_out, hsv.inputs["Color"]); col_out = hsv.outputs["Color"]
    if warm_tint is not None and warm_fac > 0.0:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", float(warm_fac), warm_tint
        nt.links.new(col_out, mx.inputs[6]); col_out = mx.outputs[2]
    nt.links.new(col_out, bg.inputs["Color"])
    return bg


def _build_alpine_sky_world() -> Any:
    """Real 4K `.exr` `alps_field` sky graded for dramatic golden-hour alpine peaks & crisp metallic reflections."""
    world = bpy.data.worlds.new("Sniper_AlpineSkyWorld")
    bpy.context.scene.world = world
    if getattr(world, "node_tree", None) is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    exr_img = None
    for asset_id, res in ((C.ASSET_IDS.get("hdri_sky", "alps_field"), "4k"), ("kloppenheim_06_puresky", "2k")):
        try:
            exr_img = bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(asset_id, res=res, fmt="exr")), check_existing=True)
            break
        except Exception:  # noqa: BLE001
            continue
    out, lp, mix_sh = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    bg_ibl = _wire_hdri_branch(nt, exr_img, 0.36, (0.0, 0.0, -108.0), (0.18, 0.28, 0.52, 1.0), sat=1.08, val=0.74, warm_tint=(1.0, 0.88, 0.72, 1.0), warm_fac=0.36)
    bg_cam = _wire_hdri_branch(nt, exr_img, 0.86, (12.0, 0.0, 126.0), (0.26, 0.42, 0.74, 1.0), sat=1.18, val=0.88, warm_tint=(1.0, 0.84, 0.64, 1.0), warm_fac=0.50)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1]); nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(name: str, rgba: tuple[float, float, float, float], rough: float, met: float = 0.0, emit: float = 0.0, coat: float = 0.0) -> Any:
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, emit
    return m


def _rebind_generated_box(mat: Any, scale_xyz: tuple[float, float, float]) -> None:
    """Bind PBR mapping to `Generated` coords for zero-stretch triplanar `box_projection=True`."""
    nt = mat.node_tree
    tc, mp = next((n for n in nt.nodes if n.type == "TEX_COORD"), None), next((n for n in nt.nodes if n.type == "MAPPING"), None)
    if tc is not None and mp is not None:
        for lnk in list(mp.inputs["Vector"].links):
            nt.links.remove(lnk)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); mp.inputs["Scale"].default_value = scale_xyz


def _build_canvas_bag_mat() -> Any:
    """Coarse woven dark tan-brown burlap PBR (`hessian_230` Scale=10.5 + crossed-weave bump, Rough 0.88, dark sheen)."""
    m = bpy.data.materials.new("Mat_Alpine_TacticalBag"); m.use_nodes = True
    nt, bsdf = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = 0.0
    for nm, val in (("Specular IOR Level", 0.06), ("Specular Tint", (0.28, 0.21, 0.14, 1.0)),
                    ("Sheen Weight", 0.08), ("Sheen Roughness", 0.78), ("Sheen Tint", (0.26, 0.18, 0.10, 1.0))):
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = val
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (10.5, 10.5, 10.5); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    # Coarse procedural crossed-weave jute ribs layered over 2K hessian_230 PBR (pops even under mild DoF!)
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value = "BANDS", "X", 26.0
    wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", 26.0
    for w in (wx, wy):
        w.inputs["Distortion"].default_value, w.inputs["Detail"].default_value = 0.65, 2.0
        nt.links.new(mp.outputs["Vector"], w.inputs["Vector"])
    mw = nt.nodes.new("ShaderNodeMix"); mw.data_type, mw.inputs[0].default_value = "FLOAT", 0.5
    nt.links.new(wx.outputs["Fac"], mw.inputs[2]); nt.links.new(wy.outputs["Fac"], mw.inputs[3])

    def _mr(sock: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
        r = nt.nodes.new("ShaderNodeMapRange"); r.clamp, r.interpolation_type = True, interp
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = f0, f1
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = t0, t1
        nt.links.new(sock, r.inputs["Value"]); return r.outputs["Result"]

    try:
        maps = cc0.fetch_polyhaven_pbr(C.ASSET_IDS.get("pbr_burlap", "hessian_230"), res="2k")
    except Exception:  # noqa: BLE001
        maps = {}

    def _img(key: str, nc: bool) -> Any:
        t = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(maps[key]), check_existing=True)
        img.colorspace_settings.name = "Non-Color" if nc else "sRGB"
        t.image = img; nt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); return t.outputs["Color"]

    if "albedo" in maps:
        mt = nt.nodes.new("ShaderNodeMix")
        mt.data_type, mt.blend_type, mt.inputs[0].default_value, mt.inputs[7].default_value = "RGBA", "MULTIPLY", 1.0, (0.28, 0.24, 0.18, 1.0)
        nt.links.new(_img("albedo", False), mt.inputs[6]); col_sock = mt.outputs[2]
        if "ao" in maps:
            ma = nt.nodes.new("ShaderNodeMix"); ma.data_type, ma.blend_type, ma.inputs[0].default_value = "RGBA", "MULTIPLY", 0.90
            nt.links.new(col_sock, ma.inputs[6]); nt.links.new(_img("ao", True), ma.inputs[7]); col_sock = ma.outputs[2]
    else:
        mc = nt.nodes.new("ShaderNodeMix"); mc.data_type = "RGBA"
        mc.inputs[6].default_value, mc.inputs[7].default_value = (0.055, 0.038, 0.022, 1.0), (0.140, 0.105, 0.068, 1.0)
        nt.links.new(mw.outputs[0], mc.inputs[0]); col_sock = mc.outputs[2]

    m_wt = nt.nodes.new("ShaderNodeMix"); m_wt.data_type, m_wt.inputs[6].default_value = "RGBA", (0.020, 0.014, 0.008, 1.0)
    nt.links.new(_mr(mw.outputs[0], 0.10, 0.90, 0.42, 1.0, "SMOOTHSTEP"), m_wt.inputs[0]); nt.links.new(col_sock, m_wt.inputs[7])
    ao_l = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao_l.samples, ao_l.only_local, ao_l.inputs["Distance"].default_value = 8, True, 0.065
    ma2 = nt.nodes.new("ShaderNodeMix"); ma2.data_type, ma2.inputs[6].default_value = "RGBA", (0.010, 0.007, 0.004, 1.0)
    nt.links.new(_mr(ao_l.outputs["AO"], 0.15, 0.90, 0.18, 1.0, "SMOOTHSTEP"), ma2.inputs[0])
    nt.links.new(m_wt.outputs[2], ma2.inputs[7]); nt.links.new(ma2.outputs[2], bsdf.inputs["Base Color"])
    if "roughness" in maps:
        nt.links.new(_mr(_img("roughness", True), 0.18, 0.95, 0.84, 0.93), bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.88
    norm_s = None
    if "normal" in maps:
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.space, nm.inputs["Strength"].default_value = "TANGENT", 2.15
        nt.links.new(_img("normal", True), nm.inputs["Color"]); norm_s = nm.outputs["Normal"]
    if "displacement" in maps:
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.72, 0.0028
        nt.links.new(_img("displacement", True), bp.inputs["Height"])
        if norm_s is not None:
            nt.links.new(norm_s, bp.inputs["Normal"])
        norm_s = bp.outputs["Normal"]
    bp_w = nt.nodes.new("ShaderNodeBump"); bp_w.inputs["Strength"].default_value, bp_w.inputs["Distance"].default_value = 0.42, 0.0016
    nt.links.new(mw.outputs[0], bp_w.inputs["Height"])
    if norm_s is not None:
        nt.links.new(norm_s, bp_w.inputs["Normal"])
    nt.links.new(bp_w.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _build_alpine_bg_materials(root_obj: Any) -> dict[str, Any]:
    """Real 2K PBR `aerial_rocks_04` granite (`Generated` box projection), `hessian_230` burlap bag & far gong shaders."""
    bg: dict[str, Any] = {}
    for key, asset, mname, sc, nstr, rmult, tint, fb, gen_sc in (
        ("granite", C.ASSET_IDS.get("pbr_rock", "aerial_rocks_04"), "Mat_Alpine_GraniteOutcrop", 1.0, 1.10, 0.94,
         (0.14, 0.145, 0.155, 1.0), (0.045, 0.048, 0.055, 1.0), (3.4, 2.4, 1.0)),
        ("timber", "wood_plank_wall", "Mat_Alpine_GongTimber", 2.0, 0.72, 1.05,
         (0.36, 0.27, 0.18, 1.0), (0.10, 0.07, 0.04, 1.0), None),
    ):
        try:
            mat = cc0.build_pbr_material(
                mname, cc0.fetch_polyhaven_pbr(asset, res="2k"), scale=sc, box_projection=True, box_blend=0.35,
                normal_strength=nstr, roughness_mult=rmult, tint_rgba=tint, coord_object=(None if gen_sc else root_obj),
            )
            if gen_sc is not None:
                _rebind_generated_box(mat, gen_sc)
            bg[key] = mat
        except Exception:  # noqa: BLE001
            bg[key] = _simple_mat(mname, fb, 0.84)
    bg["tactical_bag"] = _build_canvas_bag_mat()
    for k, mn, rgba, r, met, emit, coat in (
        ("gong_chain", "Mat_Alpine_GongChain", (0.035, 0.040, 0.048, 1.0), 0.42, 0.88, 0.0, 0.0),
        ("gong_orange", "Mat_Alpine_GongOrange", (0.85, 0.22, 0.03, 1.0), 0.48, 0.30, 0.0, 0.0),
        ("gong_white", "Mat_Alpine_GongWhite", (0.88, 0.90, 0.92, 1.0), 0.44, 0.25, 0.0, 0.0),
        ("snow_mote", "Mat_Alpine_SnowMote", (1.0, 0.92, 0.76, 1.0), 0.10, 0.0, 1.85, 0.90),
    ):
        bg[k] = _simple_mat(mn, rgba, r, met=met, emit=emit, coat=coat)
    return bg


def _link_bg_mesh(col: Any, name: str, bm: Any, mat: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_z: float = 0.0, shadow: bool = False) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler, obj.visible_shadow = Vector(loc), (0.0, 0.0, math.radians(rot_z)), shadow
    col.objects.link(obj)
    return obj


def _build_granite_outcrop(col: Any, mat: Any) -> Any:
    """Organic weathered dark granite perch (`Z=-0.172..-0.35m`, fills lower frame cleanly with ZERO cliff drop)."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        plateau = 1.0 - 0.26 * min(1.0, (nx * nx + ny * ny) ** 1.3)
        crag = 0.014 * math.sin(6.5 * nx + 4.2 * ny) * math.cos(5.1 * ny - 3.7 * nx) + 0.008 * math.cos(12.0 * nx - 9.0 * ny)
        z = (-0.265 + 0.094 * (max(0.0, nz) ** 0.52) * plateau + crag * (0.4 + 0.6 * nz)) if nz >= 0.0 else (-0.265 + 0.105 * nz)
        v.co = Vector((nx * 1.55 + 0.12, ny * 0.95 + 0.10, min(-0.170, z)))
    outcrop = _link_bg_mesh(col, "BG_Alpine_GraniteOutcrop", bm, mat, shadow=True)
    rng = random.Random(3052)
    for idx, (bx, by, bz, rx, ry, rz) in enumerate((
        (-0.82, 0.36, -0.235, 0.24, 0.19, 0.090), (0.72, 0.44, -0.240, 0.28, 0.21, 0.100),
        (-0.22, 0.78, -0.250, 0.32, 0.24, 0.110), (0.38, 0.82, -0.255, 0.30, 0.22, 0.105),
    ), start=1):
        bm_r = bmesh.new(); bmesh.ops.create_icosphere(bm_r, subdivisions=3, radius=1.0)
        for v in bm_r.verts:
            c = 1.0 + 0.18 * math.sin(3.6 * v.co.x + idx) * math.cos(3.1 * v.co.y - idx)
            v.co = Vector((v.co.x * rx * c, v.co.y * ry * c, v.co.z * rz * c))
        _link_bg_mesh(col, f"BG_Alpine_OutcropStone_{idx}", bm_r, mat, (bx, by, bz), rng.uniform(0.0, 360.0), shadow=True)
    return outcrop


def _build_shooting_sandbags(col: Any, mat: Any) -> list[Any]:
    """Gravity-slouched stitched `hessian_230` burlap sandbag with metric UVs & sewn end flanges cradling M40 forend."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=14, use_grid_fill=True)
    sx, sy, sz = 0.174, 0.122, 0.134
    uv_lay = bm.loops.layers.uv.verify()
    # Assign exact metric face-projected UVs BEFORE deformation so `Scale=18` burlap weave & tangent normals are crisp
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            vx, vy, vz = lp.vert.co.x * sx, lp.vert.co.y * sy, lp.vert.co.z * sz
            lp[uv_lay].uv = (vx, vy) if az >= max(ax, ay) else ((vx, vz) if ay >= ax else (vy, vz))
    for v in bm.verts:
        nx, ny, nz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0
        slouch = 1.0 + 0.17 * (1.0 - nz * nz) + 0.10 * max(0.0, -nz) - 0.12 * (nx * nx * ny * ny)
        px, py, pz = nx * (sx * 0.5) * slouch, ny * (sy * 0.5) * slouch, nz * (sz * 0.5)
        if nz > 0.15:
            pz -= 0.016 * math.exp(-((ny * 2.2) ** 2)) * ((nz - 0.15) / 0.85)
        # Pronounced sewn burlap end-seam welts + recessed stitch grooves + heavier gravity folds (ZERO marshmallow!)
        seam_welt = 0.0042 * math.exp(-((abs(nx) - 0.90) / 0.075) ** 2) * (1.0 - 0.25 * abs(nz))
        stitch_groove = -0.0020 * math.exp(-((abs(nx) - 0.80) / 0.055) ** 2)
        crease = 0.0038 * math.sin(6.5 * nx + 5.5 * nz) * math.cos(5.5 * ny - 4.5 * nz) + 0.0018 * math.cos(13.0 * ny + 9.0 * nz)
        sgn = 1.0 if nx >= 0.0 else -1.0
        v.co = Vector((px + sgn * (seam_welt + stitch_groove) + crease, py + crease * 0.85, pz + crease * 0.45))
    return [_link_bg_mesh(col, "BG_Tactical_FrontBag", bm, mat, (0.115, 0.0, -0.107), shadow=True)]


def _build_ballistic_gong(col: Any, bg: dict[str, Any]) -> None:
    """Far-downrange subtle steel ballistic gong silhouette (`X=+14.0m, Y=+9.0m`, along `+X` line of fire)."""
    base, rot_m, yaw = Vector((14.0, 9.0, -0.75)), Matrix.Rotation(math.radians(-32.0), 4, "Z"), -32.0
    for name, sz, off, mk in (
        ("BG_Gong_PostL", (0.075, 0.075, 1.32), (-0.42, 0.0, 0.66), "timber"),
        ("BG_Gong_PostR", (0.075, 0.075, 1.32), (0.42, 0.0, 0.66), "timber"),
        ("BG_Gong_Beam", (0.98, 0.080, 0.080), (0.0, 0.0, 1.24), "timber"),
        ("BG_Gong_ChainL", (0.018, 0.018, 0.34), (-0.14, 0.0, 1.05), "gong_chain"),
        ("BG_Gong_ChainR", (0.018, 0.018, 0.34), (0.14, 0.0, 1.05), "gong_chain"),
    ):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(sz), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(sz) * 0.08, segments=2, affect="EDGES")
        _link_bg_mesh(col, name, bm, bg[mk], tuple(base + (rot_m @ Vector(off))), yaw)
    plate_pos = base + (rot_m @ Vector((0.0, 0.0, 0.78)))
    for sfx, rad, dep, y_off, mk in (("OuterOrange", 0.25, 0.022, 0.0, "gong_orange"), ("InnerWhite", 0.17, 0.026, -0.004, "gong_white"), ("BullOrange", 0.055, 0.029, -0.007, "gong_orange")):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=rad, radius2=rad, depth=dep, matrix=Matrix.Rotation(math.radians(90.0), 4, "X"))
        _link_bg_mesh(col, f"BG_Gong_{sfx}", bm, bg[mk], tuple(plate_pos + (rot_m @ Vector((0.0, y_off, 0.0)))), yaw)


def _build_alpine_snow_motes(col: Any, mat: Any) -> Any:
    """36 crisp floating golden-hour sunlit alpine ice/dust motes drifting softly (`Y = +0.5..+2.2m`)."""
    rng, bm = random.Random(3050), bmesh.new()
    for _ in range(36):
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.0008, 0.0017), matrix=Matrix.Translation((rng.uniform(-0.45, 1.65), rng.uniform(0.50, 2.20), rng.uniform(-0.18, 0.36))))
    obj = _link_bg_mesh(col, "BG_Alpine_SnowMotes", bm, mat)
    for f, pos in ((1, (0.0, 0.0, 0.0)), (C.TOTAL_FRAMES, (0.048, 0.018, -0.032))):
        obj.location = pos; obj.keyframe_insert(data_path="location", frame=f)
    return obj


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 108.0,
    specular_factor: float = 0.45, diffuse_factor: float = 1.0,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    for attr, val in (("spread", math.radians(spread_deg)), ("specular_factor", float(specular_factor)), ("diffuse_factor", float(diffuse_factor))):
        if hasattr(ld, attr):
            setattr(ld, attr, val)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj); return obj


def _animate_tracking_light(obj: Any, x_off: float, y_pos: float, z_pos: float, min_x: float = 0.08) -> None:
    """Glide barrel-to-flight key/rim smoothly with `.50` bullet from rifling throat to alpine flight."""
    for f in sorted({*range(1, C.TOTAL_FRAMES + 1, 20), C.TOTAL_FRAMES}):
        tx = max(min_x, C.bullet_pose(f)[0])
        obj.location = Vector((tx + x_off, y_pos, z_pos))
        obj.rotation_euler = (Vector((tx, 0.0, 0.0)) - obj.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        obj.keyframe_insert(data_path="location", frame=f); obj.keyframe_insert(data_path="rotation_euler", frame=f)


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Golden-Hour 4K `alps_field` HDRI, granite outcrop, `hessian_230` burlap bag & calibrated alpine lighting."""
    del mats
    world = _build_alpine_sky_world()
    root_bg = next(iter(local_roots.values()), None) if isinstance(local_roots, dict) else None
    bg_mats = _build_alpine_bg_materials(root_bg)
    ridge = _build_granite_outcrop(col, bg_mats["granite"])
    bags = _build_shooting_sandbags(col, bg_mats["tactical_bag"])
    _build_ballistic_gong(col, bg_mats)
    motes = _build_alpine_snow_motes(col, bg_mats["snow_mote"])

    sun_d = bpy.data.lights.new("Light_Alpine_Sun", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 2.4, (1.0, 0.80, 0.54), math.radians(0.75)
    sun_obj = bpy.data.objects.new("Light_Alpine_Sun", sun_d)
    sun_obj.rotation_euler = tuple(math.radians(a) for a in (36.0, -34.0, -18.0))
    col.objects.link(sun_obj)

    lights: dict[str, Any] = {
        "sun": sun_obj,
        "snow_bounce": _create_area_light(col, "Light_Alpine_SnowBounce", (-0.05, -0.62, -0.78), (0.05, 0.0, -0.02), 1.1, (0.76, 0.88, 1.0), 1.75, 118.0, 0.08),
        "sky_rim": _create_area_light(col, "Light_Alpine_SkyRim", (-0.12, 0.82, 0.94), (-0.08, 0.0, 0.0), 7.2, (0.50, 0.78, 1.0), 1.60, 102.0, 0.36),
        "hero_key": _create_area_light(col, "Light_Alpine_HeroKey", (-0.42, -0.84, 0.86), (-0.12, 0.0, 0.0), 2.2, (1.0, 0.88, 0.72), 1.45, 108.0, 0.22),
        "track_key": _create_area_light(col, "Light_Alpine_TrackKey", (0.20, -0.84, 0.86), (0.08, 0.0, 0.0), 2.6, (1.0, 0.86, 0.68), 1.35, 102.0, 0.25),
        "track_rim": _create_area_light(col, "Light_Alpine_TrackRim", (0.22, 0.72, 0.62), (0.08, 0.0, 0.0), 15.0, (1.0, 0.74, 0.36), 1.05, 78.0, 1.35),
        "bore_spec": _create_area_light(col, "Light_Alpine_BoreSpecKey", (-0.12, -0.52, 0.22), (-0.10, 0.0, 0.0), 2.4, (1.0, 0.86, 0.60), 0.24, 38.0, 1.25, diffuse_factor=0.02),
    }
    _animate_tracking_light(lights["track_key"], x_off=0.14, y_pos=-0.84, z_pos=0.86)
    _animate_tracking_light(lights["track_rim"], x_off=0.18, y_pos=0.72, z_pos=0.62)
    _animate_tracking_light(lights["bore_spec"], x_off=-0.04, y_pos=-0.52, z_pos=0.22, min_x=-0.18)
    rim_d = lights["track_rim"].data
    for f, pwr in ((1, 15.0), (660, 18.0), (720, 38.0), (960, 42.0)):
        rim_d.energy = float(pwr); rim_d.keyframe_insert("energy", frame=f)
    print(f"[Env] Built Golden-Hour 4K Alps HDRI + granite outcrop + coarse burlap bag + {len(lights)} lights", flush=True)
    return {"world": world, "lights": lights, "ridge": ridge, "bags": bags, "motes": motes, "bg_mats": bg_mats}
