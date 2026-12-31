"""p30_env_props_teardown.py — S3-30 Science Lab Set, Exposure-Balanced Lights, Manifold Lathe & BG Glassware (<= 175L)."""
from __future__ import annotations

import math
from typing import Any, Sequence

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import p30_shaders_optics as P30SH  # type: ignore[import-not-found]
import p30_water_dish_fx as P30WD  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]
import studio_wave4_sets as W4SET  # type: ignore[import-not-found]


def make_mesh(
    col: Any, name: str, bm: Any, mats: Sequence[Any], *,
    smooth: bool = True, loc: Sequence[float] = (0.0, 0.0, 0.0), parent: Any = None,
) -> Any:
    if (old := bpy.data.objects.get(name)) is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats:
        me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh()
    for f in bm.faces:
        f.smooth = bool(smooth)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me)
    ob.parent = parent
    ob.location = Vector(loc)
    col.objects.link(ob)
    return ob


def lathe_manifold(bm: Any, prof: Sequence[tuple[float, float]], segs: int = 64) -> None:
    """Build 100% watertight manifold lathed vessel with clean center pole closure (zero open holes, crisp normals)."""
    pts = [(float(r), float(z)) for r, z in prof]
    rings = [[bm.verts.new((r * math.cos(math.tau * i / segs), r * math.sin(math.tau * i / segs), z)) for i in range(segs)] for r, z in pts]
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(segs):
            bm.faces.new((r0[i], r0[(i + 1) % segs], r1[(i + 1) % segs], r1[i]))
    v_bot = bm.verts.new((0.0, 0.0, pts[0][1]))
    v_end = bm.verts.new((0.0, 0.0, pts[-1][1]))
    for i in range(segs):
        bm.faces.new((rings[0][(i + 1) % segs], rings[0][i], v_bot))
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % segs], v_end))


def wall_rings(r: float, z0: float, z1: float, n: int = 8) -> list[tuple[float, float]]:
    """Support-looped vertical wall profile keeping all smooth vertex normals strictly horizontal (nz == 0.000)."""
    e = min(0.0022, 0.06 * abs(z1 - z0))
    zs = [z0, z0 + e] + [z0 + (z1 - z0) * (k / float(n)) for k in range(1, n)] + [z1 - e, z1]
    return [(r, z) for z in zs]


def build_starburst_crack(col: Any, name: str, loc: Sequence[float], mat: Any, **kw: Any) -> Any:
    return P30WD.build_starburst_crack(col, name, loc, mat, make_mesh, **kw)


def _add_box(bm: Any, loc: Sequence[float], sz: Sequence[float], rot: Sequence[float] = (0.0, 0.0, 0.0), mi: int = 0) -> None:
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*sz, 1.0))
    vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts):
            f.material_index = mi


def _build_bg_lab_props(col: Any, C: Any, m_glass: Any, m_steel: Any, m_powder: Any) -> list[Any]:
    """Crystal-clear borosilicate BG glassware (Erlenmeyer flasks, test tubes, cornstarch jar & -X cutaway bokeh)."""
    bz, out = float(C.Z_BENCH), []
    m_teal = P30SH.build_clear_water_mat("Mat_P30_ReagentTeal", None, ior=1.333, rough=0.008, vol_rgb=(0.24, 0.78, 0.88), vol_d=14.0, tint=(0.86, 0.97, 0.99))
    m_amber = P30SH.build_clear_water_mat("Mat_P30_ReagentAmber", None, ior=1.333, rough=0.008, vol_rgb=(0.90, 0.52, 0.12), vol_d=12.0, tint=(0.98, 0.92, 0.82))
    flask_p = [
        (0.008, 0.0), (0.042, 0.0), (0.045, 0.004), (0.046, 0.016), (0.036, 0.052), (0.022, 0.094),
        (0.016, 0.146), (0.019, 0.156), (0.014, 0.156), (0.013, 0.144), (0.013, 0.094),
        (0.032, 0.050), (0.041, 0.014), (0.038, 0.007), (0.008, 0.006),
    ]
    for nm, loc, m_liq in (
        ("Env_P30_Flask_L", (-0.54, 0.19, bz), m_teal),
        ("Env_P30_Flask_R", (0.72, 0.21, bz), m_amber),
        ("Env_P30_Flask_CutBG", (-0.78, -0.18, bz), m_teal),
    ):
        bm = bmesh.new(); lathe_manifold(bm, flask_p, segs=48)
        out.append(make_mesh(col, nm, bm, [m_glass], smooth=True, loc=loc))
        bml = bmesh.new(); lathe_manifold(bml, [(0.008, 0.0065), (0.038, 0.007), (0.0413, 0.014), (0.0335, 0.048), (0.030, 0.047), (0.008, 0.047)], segs=44)
        out.append(make_mesh(col, f"{nm}_Liq", bml, [m_liq], smooth=True, loc=loc))

    bmj = bmesh.new()
    lathe_manifold(bmj, [(0.010, 0.0), (0.054, 0.0)] + wall_rings(0.056, 0.003, 0.152, 6) + [(0.050, 0.164), (0.046, 0.164)] + list(reversed(wall_rings(0.051, 0.008, 0.150, 6))) + [(0.010, 0.007)], segs=48)
    out.append(make_mesh(col, "Env_P30_CornstarchJar", bmj, [m_glass], smooth=True, loc=(-0.72, 0.12, bz)))
    bmp = bmesh.new(); lathe_manifold(bmp, [(0.008, 0.008), (0.049, 0.009), (0.049, 0.118), (0.030, 0.126), (0.008, 0.128)], segs=40)
    out.append(make_mesh(col, "Env_P30_CornstarchPowder", bmp, [m_powder], smooth=True, loc=(-0.72, 0.12, bz)))

    bmr = bmesh.new()
    _add_box(bmr, (0.0, 0.0, 0.006), (0.19, 0.056, 0.012)); _add_box(bmr, (0.0, 0.0, 0.088), (0.19, 0.052, 0.008))
    for sx in (-0.088, 0.088):
        _add_box(bmr, (sx, 0.0, 0.048), (0.008, 0.048, 0.084))
    bmesh.ops.bevel(bmr, geom=list(bmr.edges), offset=0.0012, segments=2, affect="EDGES", clamp_overlap=True)
    out.append(make_mesh(col, "Env_P30_TubeRack", bmr, [m_steel], smooth=False, loc=(0.56, 0.22, bz)))
    for i in range(5):
        bmt = bmesh.new()
        lathe_manifold(bmt, [(0.002, 0.014), (0.0075, 0.020)] + wall_rings(0.008, 0.024, 0.142, 4) + [(0.0092, 0.148), (0.0070, 0.148)] + list(reversed(wall_rings(0.0066, 0.024, 0.142, 4))) + [(0.002, 0.017)], segs=32)
        out.append(make_mesh(col, f"Env_P30_TestTube_{i}", bmt, [m_glass], smooth=True, loc=(0.49 + 0.035 * i, 0.22, bz)))
    return out


def _build_chart_mat(name: str) -> Any:
    """Clean procedural laboratory rheology & periodic grid poster texture (zero gibberish text, muted scientific palette)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, sep, brick, wave, m_bg, m_ln = (n(t) for t in (
        "ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ",
        "ShaderNodeTexBrick", "ShaderNodeTexWave", "ShaderNodeMix", "ShaderNodeMix",
    ))
    brick.inputs["Scale"].default_value, brick.inputs["Mortar Size"].default_value = 9.0, 0.045
    brick.inputs["Color1"].default_value = (0.16, 0.28, 0.38, 1.0)
    brick.inputs["Color2"].default_value = (0.24, 0.36, 0.44, 1.0)
    brick.inputs["Mortar"].default_value = (0.58, 0.60, 0.58, 1.0)
    wave.wave_type, wave.bands_direction, wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = "BANDS", "DIAGONAL", 6.0, 1.6
    m_bg.data_type, m_bg.clamp_factor = "RGBA", True
    m_bg.inputs[6].default_value, m_bg.inputs[7].default_value = (0.54, 0.55, 0.52, 1.0), (0.18, 0.34, 0.46, 1.0)
    m_ln.data_type, m_ln.clamp_factor = "RGBA", True
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.48, 0.25
    if "Diffuse Roughness" in bsdf.inputs:
        bsdf.inputs["Diffuse Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(tc.outputs["Generated"], brick.inputs["Vector"])
    nt.links.new(tc.outputs["Generated"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], m_bg.inputs[0])
    # Top half: periodic grid blocks; Bottom half: shear-rate curve panel
    m_split = n("ShaderNodeMapRange"); m_split.clamp = True
    m_split.inputs["From Min"].default_value, m_split.inputs["From Max"].default_value = 0.46, 0.50
    nt.links.new(sep.outputs["Z"], m_split.inputs["Value"])
    nt.links.new(m_split.outputs["Result"], m_ln.inputs[0])
    nt.links.new(m_bg.outputs[2], m_ln.inputs[6])
    nt.links.new(brick.outputs["Color"], m_ln.inputs[7])
    nt.links.new(m_ln.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_back_wall_lab_dressing(
    col: Any, C: Any, m_glass: Any, m_steel: Any, m_teal: Any, m_amber: Any, m_powder: Any,
) -> list[Any]:
    """Motivated science-lab back wall dressing (Y=2.195): 2-tier reagent shelf, framed chart, cabinet & steel conduit."""
    yw, out = float(C.ROOM_Y_MAX) - 0.005, []
    m_cab = P30SH.build_dark_anodized_mat("Mat_P30_LabCabinetGrey", ref_obj=None)
    if (bs := next((n for n in m_cab.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
        bs.inputs["Metallic"].default_value = 0.0
        bs.inputs["Roughness"].default_value = 0.56
        if "Diffuse Roughness" in bs.inputs:
            bs.inputs["Diffuse Roughness"].default_value = 0.72
        if not bs.inputs["Base Color"].is_linked:
            bs.inputs["Base Color"].default_value = (0.14, 0.16, 0.19, 1.0)
    m_chart = _build_chart_mat("Mat_P30_LabRheologyChart")

    # 1. Left-Back 2-Tier Anodized Lab Reagent Shelf (X=0.06, Z=1.58 & 1.94) + Grounded Beakers & Reagent Bottles
    bms = bmesh.new()
    for sz_z in (1.58, 1.94):
        _add_box(bms, (0.06, yw - 0.095, sz_z), (0.76, 0.19, 0.022))
        for bx in (-0.24, 0.36):
            _add_box(bms, (bx, yw - 0.014, sz_z - 0.075), (0.022, 0.024, 0.15))
            _add_box(bms, (bx, yw - 0.090, sz_z - 0.022), (0.020, 0.155, 0.020))
    bmesh.ops.bevel(bms, geom=list(bms.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
    out.append(make_mesh(col, "Env_P30_WallReagentShelf", bms, [m_steel], smooth=False))

    beak_p = [(0.006, 0.0), (0.036, 0.0)] + wall_rings(0.038, 0.004, 0.120, 5) + [(0.034, 0.124)] + list(reversed(wall_rings(0.034, 0.008, 0.118, 5))) + [(0.006, 0.007)]
    bot_p = [(0.006, 0.0), (0.034, 0.0)] + wall_rings(0.036, 0.004, 0.110, 4) + [(0.016, 0.134), (0.016, 0.165), (0.012, 0.165), (0.012, 0.132)] + list(reversed(wall_rings(0.032, 0.008, 0.106, 4))) + [(0.006, 0.007)]
    for nm, prof, loc, m_l in (
        ("Env_P30_ShelfBeaker_1", beak_p, (-0.18, yw - 0.09, 1.591), m_teal),
        ("Env_P30_ShelfBottle_2", bot_p, (0.02, yw - 0.10, 1.591), m_amber),
        ("Env_P30_ShelfBottle_3", bot_p, (0.22, yw - 0.09, 1.591), m_powder),
        ("Env_P30_ShelfBeaker_4", beak_p, (-0.10, yw - 0.09, 1.951), m_amber),
        ("Env_P30_ShelfBottle_5", bot_p, (0.14, yw - 0.10, 1.951), m_teal),
    ):
        bmv = bmesh.new(); lathe_manifold(bmv, prof, segs=36)
        out.append(make_mesh(col, nm, bmv, [m_glass], smooth=True, loc=loc))
        bml = bmesh.new(); lathe_manifold(bml, [(0.006, 0.008), (0.031, 0.009), (0.031, 0.072), (0.006, 0.072)], segs=32)
        out.append(make_mesh(col, f"{nm}_Fill", bml, [m_l], smooth=True, loc=loc))

    # 2. Right-Back Framed Laboratory Rheology / Periodic Chart (X=1.38, Z=1.74, mounted flush on back wall)
    bmf = bmesh.new()
    cw, ch, ft = 0.56, 0.72, 0.026
    for loc_f, sz_f in (
        ((0.0, -0.014, 0.5 * ch), (cw + ft, 0.028, ft)), ((0.0, -0.014, -0.5 * ch), (cw + ft, 0.028, ft)),
        ((-0.5 * cw, -0.014, 0.0), (ft, 0.028, ch + ft)), ((0.5 * cw, -0.014, 0.0), (ft, 0.028, ch + ft)),
    ):
        _add_box(bmf, loc_f, sz_f)
    bmesh.ops.bevel(bmf, geom=list(bmf.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
    out.append(make_mesh(col, "Env_P30_WallChartFrame", bmf, [m_steel], smooth=False, loc=(1.38, yw, 1.74)))
    bmp_c = bmesh.new(); _add_box(bmp_c, (0.0, -0.008, 0.0), (cw - 0.012, 0.006, ch - 0.012))
    out.append(make_mesh(col, "Env_P30_WallChartPoster", bmp_c, [m_chart], smooth=False, loc=(1.38, yw, 1.74)))

    # 3. Right-Back Wall Lab Supply Cabinet (X=1.38, Z=1.06) + Left Stainless Utility Conduit Pipe (X=-0.36)
    bmc = bmesh.new()
    _add_box(bmc, (0.0, -0.14, 0.0), (0.64, 0.28, 0.44), mi=0)
    for sx in (-0.155, 0.155):
        _add_box(bmc, (sx, -0.286, 0.0), (0.295, 0.016, 0.405), mi=0)
        _add_box(bmc, (sx * 0.18, -0.304, 0.0), (0.014, 0.022, 0.115), mi=1)
    bmesh.ops.bevel(bmc, geom=list(bmc.edges), offset=0.0022, segments=2, affect="EDGES", clamp_overlap=True)
    out.append(make_mesh(col, "Env_P30_WallLabCabinet", bmc, [m_cab, m_steel], smooth=False, loc=(1.38, yw, 1.06)))

    bmu = bmesh.new()
    lathe_manifold(bmu, [(0.006, 0.05), (0.016, 0.06)] + wall_rings(0.016, 0.08, 2.84, 8) + [(0.006, 2.86)], segs=24)
    for cz in (0.70, 1.45, 2.20):
        _add_box(bmu, (0.0, 0.020, cz), (0.054, 0.036, 0.024))
    out.append(make_mesh(col, "Env_P30_WallUtilityPipe", bmu, [m_steel], smooth=True, loc=(-0.38, yw - 0.036, 0.0)))
    return out


def build_oobleck_env_props(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Assemble S3-30 science lab set, exposure-balanced lights, crystal water cylinder & Beat-2 shallow dish."""
    tcol, tf = col or scene.collection, int(C.TOTAL_FRAMES)
    env = W4SET.build_wave4_room_shell(
        scene, tcol, preset="lab_clean",
        room_bounds=(C.ROOM_X_MIN, C.ROOM_X_MAX, C.ROOM_Y_MIN, C.ROOM_Y_MAX, C.ROOM_Z_MIN, C.ROOM_Z_MAX),
        bench_z=C.Z_BENCH, bench_rgb=(0.08, 0.10, 0.12), wall_rgb=(0.24, 0.29, 0.35), floor_rgb=(0.15, 0.17, 0.20),
        hdri_name="hospital_room_2", hdri_str=0.58, key_kelvin=5600.0, rim_kelvin=7000.0,
        key_w=92.0, rim_w=54.0, key_pos=(-0.95, -0.80, 2.25), rim_pos=(1.25, 1.05, 2.05),
        target_pos=(0.0, 0.0, C.Z_LINE), is_outdoor=False,
    )
    if (kl := env.get("lights", {}).get("key")) is not None:
        kl.visible_glossy = False
        # Preserve Act-1 (1..182) & Rewind (377..444) at 92W; tone down Beat-2 (183..376) & Beat-6 (1143..1344) for rich skin!
        for fr, en in (
            (1, 92.0), (182, 92.0), (183, 42.0), (376, 42.0), (377, 92.0), (444, 92.0),
            (445, 52.0), (593, 52.0), (594, 22.0), (1142, 22.0), (1143, 38.0), (1271, 38.0), (1272, 34.0), (tf, 34.0),
        ):
            kl.data.energy = en; kl.data.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(kl.data, "CONSTANT", data_paths=("energy",))

    bw_l = W4SET._add_kelvin_light(
        tcol, "L_P30_WarmBenchAccent", "AREA", (-0.64, -0.36, 1.56), (0.0, 0.04, C.Z_LINE),
        energy=12.0, kelvin=3400.0, sx=0.42, sy=0.32, spread_deg=48.0, glossy=False, spec_fac=0.0,
    )
    for fr, ev in (
        (1, 12.0), (182, 12.0), (183, 3.8), (376, 3.8), (377, 12.0), (444, 12.0),
        (445, 6.0), (593, 6.0), (594, 1.2), (1142, 1.2), (1143, 4.2), (tf, 4.2),
    ):
        bw_l.data.energy = ev; bw_l.data.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(bw_l.data, "CONSTANT", data_paths=("energy",))
    env["lights"]["bench_warm"] = bw_l

    # Dedicated -X left lab wall wash (kills #000000 cutaway backdrop across f=594..1142!)
    env["lights"]["left_wall_wash"] = W4SET._add_kelvin_light(
        tcol, "L_P30_LeftWallLabWash", "AREA", (-0.85, 0.05, 1.92), (-2.38, 0.05, 1.38),
        energy=95.0, kelvin=5600.0, sx=2.40, sy=1.20, spread_deg=110.0, glossy=False, spec_fac=0.0,
    )
    # Dedicated Rewind -Y/+X lab wall & bench lift (kills luma=12.8 pitch-black rewind crush f=377..444!)
    rw_fill = W4SET._add_kelvin_light(
        tcol, "L_P30_RewindLabFill", "AREA", (-0.45, 0.25, 1.95), (1.15, -2.15, 1.15),
        energy=0.0, kelvin=5500.0, sx=2.20, sy=1.20, spread_deg=115.0, glossy=False, spec_fac=0.0,
    )
    for fr, ev in ((1, 0.0), (376, 0.0), (377, 145.0), (444, 145.0), (445, 0.0), (tf, 0.0)):
        rw_fill.data.energy = ev; rw_fill.data.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(rw_fill.data, "CONSTANT", data_paths=("energy",))
    env["lights"]["rewind_fill"] = rw_fill

    mats = {
        "steel": P30SH.build_dark_anodized_mat("Mat_P30_LabStainless", ref_obj=env["bench_top"]),
        "acrylic": P30SH.build_clear_borosilicate_mat("Mat_P30_ClearAcrylic", env["bench_top"], ior=1.49, rough=0.005, trans=1.0, tint=(0.985, 0.996, 1.0), arch_mix=0.08),
        "glass": P30SH.build_clear_borosilicate_mat("Mat_P30_LabGlass", env["bench_top"], ior=1.47, rough=0.005, trans=1.0, tint=(0.985, 0.996, 1.0), arch_mix=0.06),
        "water": P30SH.build_clear_water_mat("Mat_P30_ClearWater", env["bench_top"], ior=1.333, rough=0.005, vol_rgb=(0.88, 0.97, 1.0), vol_d=0.35),
        "cav": P30SH.build_cavitation_bubble_mat("Mat_P30_Cavitation", env["bench_top"]),
        "crack": P30SH.build_glass_crack_mat("Mat_P30_GlassCrack", env["bench_top"]),
        "chalk": P30SH.build_oobleck_chalk_solid_mat("Mat_P30_CornstarchPowder", ref_obj=env["bench_top"]),
        "teal": P30SH.build_clear_water_mat("Mat_P30_ReagentTeal", None, ior=1.333, rough=0.008, vol_rgb=(0.24, 0.78, 0.88), vol_d=14.0, tint=(0.86, 0.97, 0.99)),
        "amber": P30SH.build_clear_water_mat("Mat_P30_ReagentAmber", None, ior=1.333, rough=0.008, vol_rgb=(0.90, 0.52, 0.12), vol_d=12.0, tint=(0.98, 0.92, 0.82)),
    }
    helpers = (make_mesh, lathe_manifold, wall_rings)
    bg_props = _build_bg_lab_props(tcol, C, mats["glass"], mats["steel"], mats["chalk"])
    bg_props.extend(_build_back_wall_lab_dressing(tcol, C, mats["glass"], mats["steel"], mats["teal"], mats["amber"], mats["chalk"]))
    water_jar = P30WD.build_act1_water_jar(tcol, C, mats, helpers)
    dish = P30WD.build_beat2_oobleck_dish(tcol, C, mats["glass"], helpers)
    return {"env": env, "bg_props": bg_props, "water_jar": water_jar, "dish": dish, "mats": mats}
