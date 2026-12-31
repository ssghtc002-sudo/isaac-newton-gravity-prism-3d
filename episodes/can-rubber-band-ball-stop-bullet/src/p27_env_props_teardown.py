"""p27_env_props_teardown.py — S3-27 Maker Workshop, Deep Matte Latex Shaders & Continuous V-Cradles (<= 310L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets, studio_animation as SA, studio_wave4_sets as W4SET, studio_wave4_shaders as W4SH  # noqa: E402

# Deep realistic matte latex rubber palette (crepe-tan dominant, strictly linear albedo <= 0.225, ZERO pastel wash!)
BAND_PALETTE: tuple[tuple[str, tuple[float, float, float]], ...] = (
    ("CrepeA", (0.215, 0.128, 0.048)),
    ("CrepeB", (0.172, 0.098, 0.036)),
    ("MutedRed", (0.178, 0.022, 0.018)),
    ("SlateBlue", (0.018, 0.052, 0.148)),
    ("CrepeC", (0.195, 0.118, 0.042)),
    ("OchreGold", (0.215, 0.124, 0.016)),
    ("ForestGreen", (0.020, 0.102, 0.032)),
)


def finish_mesh(
    col: Any, name: str, bm: Any, mats: Sequence[Any], loc: Sequence[float] = (0.0, 0.0, 0.0), smooth: bool = True,
) -> Any:
    if (old := bpy.data.objects.get(name)) is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats:
        me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh!
    for f in bm.faces:
        f.smooth = bool(smooth)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = Vector(loc); col.objects.link(ob)
    return ob


def add_flat_ribbon_pts(bm: Any, pts: Sequence[Vector], w: float, t: float, mi: int, closed: bool = False) -> None:
    """Extrude a realistic flat rectangular latex ribbon along 3D points `pts`."""
    n = len(pts)
    if n < 2:
        return
    rings, hw, ht, prev_u = [], 0.5 * w, 0.5 * t, None
    for i, p in enumerate(pts):
        tang = (pts[(i + 1) % n] - pts[(i - 1) % n]) if closed else (
            pts[1] - pts[0] if i == 0 else (pts[-1] - pts[-2] if i == n - 1 else pts[i + 1] - pts[i - 1])
        )
        tang = tang.normalized() if tang.length > 1e-6 else Vector((0.0, 1.0, 0.0))
        rad = p.normalized() if p.length > 1e-5 else Vector((0.0, 0.0, 1.0))
        u = rad - tang * rad.dot(tang)
        u = u.normalized() if u.length > 1e-5 else tang.cross(
            Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        ).normalized()
        if prev_u is not None and u.dot(prev_u) < 0.0:
            u = -u
        prev_u = u; v = tang.cross(u).normalized()
        rings.append([bm.verts.new(p + u * (su * ht) + v * (sv * hw)) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for i in range(n if closed else n - 1):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for k in range(4):
            bm.faces.new((r0[k], r1[k], r1[(k + 1) % 4], r0[(k + 1) % 4])).material_index = mi
    if not closed:
        bm.faces.new(list(reversed(rings[0]))).material_index = mi
        bm.faces.new(rings[-1]).material_index = mi


def add_sphere_band(
    bm: Any, rad: float, w: float, t: float, rmat: Matrix, segs: int, mi: int, x_clip: int = 0,
) -> None:
    """Wrap a 3D flat-ribbon latex band around sphere radius `rad`; x_clip: 0=full, -1=X<=0, +1=X>=0."""
    raw = [rmat @ Vector((rad * math.cos(math.tau * i / segs), rad * math.sin(math.tau * i / segs), 0.0)) for i in range(segs)]
    if x_clip == 0:
        add_flat_ribbon_pts(bm, raw, w, t, mi, closed=True); return
    keep = [(p.x <= 0.0005 if x_clip < 0 else p.x >= -0.0005) for p in raw]
    if all(keep):
        add_flat_ribbon_pts(bm, raw, w, t, mi, closed=True); return
    if not any(keep):
        return
    start, arc = next((i for i in range(segs) if keep[i] and not keep[(i - 1) % segs]), 0), []
    for k in range(segs):
        idx = (start + k) % segs
        if keep[idx]:
            arc.append(raw[idx])
        elif len(arc) >= 3:
            add_flat_ribbon_pts(bm, arc, w, t, mi, closed=False); arc = []
    if len(arc) >= 3:
        add_flat_ribbon_pts(bm, arc, w, t, mi, closed=False)


def _make_latex_band_mat(name: str, rgb: tuple[float, float, float], ref_obj: Any = None) -> Any:
    """Dusty matte vulcanized latex shader: deep linear albedo, strong crevice AO, zero pastel wash."""
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    n_mac = W4SH._noise(nt, vec, 22.0, 5.0, 0.58)
    n_talc = W4SH._noise(nt, vec, 280.0, 6.0, 0.65)
    base = W4SH._mix_rgb(nt, n_mac, W4SH._rgba(rgb, 0.76), W4SH._rgba(rgb, 1.06))
    col_ao, _ = W4SH._ao_mul(nt, base, dist=0.015, ao_lo=0.22)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, W4SH._mix_flt(nt, 0.45, n_mac, n_talc), 0.18, 0.82, 0.62, 0.74), bsdf.inputs["Roughness"])
    bev_n, _ = W4SH._bevel_wear(nt, vec, radius=0.00045, wear_scale=30.0)
    nt.links.new(W4SH._bump(nt, W4SH._mix_flt(nt, 0.45, n_talc, W4SH._voronoi(nt, vec, 540.0).outputs["Distance"]), 0.24, 0.00045, normal=bev_n), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{
        "Metallic": 0.0, "IOR": 1.52, "Specular IOR Level": 0.24, "Diffuse Roughness": 0.84,
        "Coat Weight": 0.0, "Sheen Weight": 0.03, "Sheen Roughness": 0.72,
        "Subsurface Weight": 0.015, "Subsurface Scale": 0.002,
    })
    return mat


def _make_walnut_mat(name: str, ref_obj: Any = None) -> Any:
    """Rich oiled walnut timber shader for sculpted heavy V-cradle cheeks."""
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", "Y"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 9.5, 4.2, 5.0
    nt.links.new(vec, wv.inputs["Vector"])
    gr = W4SH._mix_flt(nt, 0.30, wv.outputs["Factor"], W4SH._noise(nt, vec, 45.0, 5.0, 0.60))
    col_ao, _ = W4SH._ao_mul(nt, W4SH._mix_rgb(nt, gr, (0.055, 0.025, 0.011), (0.125, 0.064, 0.028)), dist=0.028, ao_lo=0.38)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, gr, 0.15, 0.85, 0.36, 0.52), bsdf.inputs["Roughness"])
    bev_n, _ = W4SH._bevel_wear(nt, vec, radius=0.0012, wear_scale=22.0)
    nt.links.new(W4SH._bump(nt, gr, 0.18, 0.0008, normal=bev_n), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{"Metallic": 0.0, "IOR": 1.50, "Specular IOR Level": 0.42, "Diffuse Roughness": 0.68, "Coat Weight": 0.10, "Coat Roughness": 0.24})
    return mat


def _make_trough_rubber_mat(name: str, ref_obj: Any = None) -> Any:
    """Deep shadowed cut rubber-band trough wall (BaseColor ~0.04,0.032,0.026, deep strata bump + strong AO)."""
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", "Y"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 155.0, 3.2, 6.0
    nt.links.new(vec, wv.inputs["Vector"])
    ns = W4SH._noise(nt, vec, 72.0, 6.0, 0.65)
    fac = W4SH._mix_flt(nt, 0.42, wv.outputs["Fac"], ns)
    base = W4SH._mix_rgb(nt, fac, (0.022, 0.017, 0.014, 1.0), (0.052, 0.042, 0.034, 1.0))
    col_ao, _ = W4SH._ao_mul(nt, base, dist=0.018, ao_lo=0.14)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, fac, 0.15, 0.85, 0.82, 0.93), bsdf.inputs["Roughness"])
    nt.links.new(W4SH._bump(nt, fac, 0.56, 0.0012), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{"Metallic": 0.0, "IOR": 1.52, "Specular IOR Level": 0.14, "Diffuse Roughness": 0.90, "Coat Weight": 0.0})
    return mat


def _make_materials(ref_obj: Any = None) -> dict[str, Any]:
    bands = [_make_latex_band_mat(f"Mat_P27_Latex_{tag}", rgb, ref_obj=ref_obj) for tag, rgb in BAND_PALETTE]
    m_inner = _make_latex_band_mat("Mat_P27_LatexInnerCore", (0.052, 0.032, 0.016), ref_obj=ref_obj)
    m_char = W4SH.build_vulcanized_rubber_mat("Mat_P27_CoreChar", (0.014, 0.010, 0.009), ref_obj=ref_obj)
    if (bs_c := next((n for n in m_char.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
        W4SH._set(bs_c, **{"Specular IOR Level": 0.12, "Diffuse Roughness": 0.90})
    m_trough = _make_trough_rubber_mat("Mat_P27_TroughRubber", ref_obj=ref_obj)
    m_gun = W4SH.build_aniso_metal_mat("Mat_P27_DarkGunmetal", (0.028, 0.032, 0.038), rough=0.28, aniso=0.52, ref_obj=ref_obj)
    m_cut = W4SH.build_aniso_metal_mat("Mat_P27_CutFaceSteel", (0.145, 0.152, 0.165), rough=0.24, aniso=0.58, ref_obj=ref_obj)
    return {
        "bands": bands,
        "inner_core": m_inner,
        "core_char": m_char,
        "trough_rubber": m_trough,
        "pad": W4SH.build_vulcanized_rubber_mat("Mat_P27_ClampPad", (0.016, 0.017, 0.020), ref_obj=ref_obj),
        "steel": m_gun,
        "cut_steel": m_cut,
        "walnut": _make_walnut_mat("Mat_P27_WalnutCradle", ref_obj=ref_obj),
        "peg": W4SH.build_vulcanized_rubber_mat("Mat_P27_PegBoard", (0.19, 0.13, 0.072), ref_obj=ref_obj),
    }


def _build_maker_studio(scene: Any, col_env: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    env = W4SET.build_wave4_room_shell(
        scene, col_env, preset="toy_room",
        room_bounds=(C.ROOM_X_MIN, C.ROOM_X_MAX, C.ROOM_Y_MIN, C.ROOM_Y_MAX, C.ROOM_Z_MIN, C.ROOM_Z_MAX),
        bench_z=C.Z_BENCH, bench_rgb=(0.22, 0.135, 0.072), wall_rgb=(0.22, 0.25, 0.29), floor_rgb=(0.14, 0.11, 0.08),
        hdri_name="brown_photostudio_02", hdri_str=0.66, key_kelvin=3200.0, rim_kelvin=6400.0, key_w=118.0, rim_w=54.0,
        key_pos=(-1.05, -0.80, 2.15), rim_pos=(1.20, 1.05, 2.05), target_pos=C.P_GIANT, is_outdoor=False,
    )
    # Tame wooden bench specular glare so overhead lights never create a white circular desk hotspot in Act 6
    if (bmat := bpy.data.materials.get("Mat_Env_W4_Bench")) is not None and bmat.use_nodes and bmat.node_tree:
        if (bbs := next((n for n in bmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            W4SH._set(bbs, **{"Specular IOR Level": 0.20, "Coat Weight": 0.0})
            if not bbs.inputs["Roughness"].is_linked:
                bbs.inputs["Roughness"].default_value = max(0.62, float(bbs.inputs["Roughness"].default_value))
            else:
                src_r = bbs.inputs["Roughness"].links[0].from_socket
                mr_r = bmat.node_tree.nodes.new("ShaderNodeMapRange"); mr_r.clamp = True
                mr_r.inputs["From Min"].default_value, mr_r.inputs["From Max"].default_value = 0.0, 1.0
                mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = 0.56, 0.88
                bmat.node_tree.links.remove(bbs.inputs["Roughness"].links[0])
                bmat.node_tree.links.new(src_r, mr_r.inputs["Value"])
                bmat.node_tree.links.new(mr_r.outputs["Result"], bbs.inputs["Roughness"])
    # 1. Hide pale-green metal_toolbox during cutaway f=564..1056 (kills M7 stray box at 4-5 o'clock behind ball!).
    # 2. Clamp coral architect lamp FLUSH onto -X bench edge (-0.916, -0.560, Z_BENCH-0.140).
    # 3. Shelves on rear-left wall for workshop depth.
    cut_hide_wins = [(1, C.BEATS["4A_SHOT2_BULLET_CAM"][1]), (C.BEATS["6A_SMUG_REVEAL"][0], C.STACK_DROP_FRAME)]
    for aid, res, loc, rot_z, dim in (
        ("desk_lamp_arm_01", "2k", (-0.916, -0.340, C.Z_BENCH - 0.140), -math.pi * 0.5, 0.72),
        ("metal_toolbox", "1k", (-0.68, 0.12, C.Z_BENCH), 0.32, 0.34),
        ("steel_frame_shelves_01", "2k", (-1.38, 1.68, 0.0), 0.12, 1.75),
    ):
        try:
            ob = cc0_assets.load_polyhaven_model(aid, res=res, root_name=f"Env_P27_{aid}", collection=col_env, target_max_dim_m=dim, ground_z0=True)
            ob.location, ob.rotation_euler = Vector(loc), Euler((0.0, 0.0, rot_z), "XYZ")
            if aid in ("metal_toolbox", "desk_lamp_arm_01"):
                for ch in [ob] + list(ob.children_recursive):
                    SA.keyframe_visibility(ch, cut_hide_wins, total_frames=C.STACK_DROP_FRAME)
        except Exception:
            pass

    # Back-wall pegboard (+Y) AND matching side-wall pegboard (-X) so cutaway shots see the EXACT SAME lit workshop!
    bm_peg = bmesh.new()
    W4SET._add_box(bm_peg, (0.0, C.ROOM_Y_MAX - 0.03, 1.48), (1.76, 0.024, 0.92), mi=0)
    for ox, sz in ((-0.89, (0.035, 0.04, 0.96)), (0.89, (0.035, 0.04, 0.96)), (0.0, (1.82, 0.04, 0.035))):
        W4SET._add_box(bm_peg, (ox, C.ROOM_Y_MAX - 0.02, 1.96 if sz[0] > 1.0 else 1.48), sz, mi=1)
    for hx in (-0.64, -0.32, 0.32, 0.64):
        W4SET._add_box(bm_peg, (hx, C.ROOM_Y_MAX - 0.075, 1.62), (0.008, 0.07, 0.008), mi=1)
    # Side-wall (-X) pegboard & floating timber shelf (background behind cutaway ball!)
    W4SET._add_box(bm_peg, (C.ROOM_X_MIN + 0.03, -0.10, 1.42), (0.024, 1.68, 0.86), mi=0)
    for oy, sz in ((-0.95, (0.04, 0.035, 0.90)), (0.75, (0.04, 0.035, 0.90)), (-0.10, (0.04, 1.74, 0.035))):
        W4SET._add_box(bm_peg, (C.ROOM_X_MIN + 0.02, oy, 1.88 if sz[1] > 1.0 else 1.42), sz, mi=1)
    W4SET._add_box(bm_peg, (C.ROOM_X_MIN + 0.14, -0.10, 0.96), (0.24, 1.56, 0.032), mi=2)
    bmesh.ops.bevel(bm_peg, geom=list(bm_peg.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
    finish_mesh(col_env, "Env_P27_Pegboard", bm_peg, [mats["peg"], mats["steel"], mats["walnut"]], smooth=False)

    # Gentle motivated side-wall workshop wash so cutaway background matches the warm lit room (ZERO black void!)
    env["lights"]["side_wall_wash"] = W4SET._add_kelvin_light(
        col_env, "L_P27_SideWallWash", "AREA", (C.ROOM_X_MIN + 1.15, -0.10, 2.08),
        (C.ROOM_X_MIN, -0.10, 1.38), energy=72.0, kelvin=3600.0, sx=2.20, sy=1.10, spread_deg=110.0,
        glossy=False, spec_fac=0.0, diff_fac=1.0,
    )

    rng, bm_sc = random.Random(2701), bmesh.new()
    for i in range(20):
        ang = rng.uniform(0.0, math.tau)
        px = rng.choice((-1.0, 1.0)) * rng.uniform(0.26, 0.72)
        py = rng.uniform(-0.82, -0.16) if px < 0 else rng.uniform(-0.82, 0.18)
        rad = rng.uniform(0.022, 0.036)
        pts = [
            Vector((px + (rad + 0.004 * math.sin(2.0 * a + i)) * math.cos(a + ang),
                    py + (rad * 0.78 + 0.003 * math.cos(3.0 * a)) * math.sin(a + ang),
                    C.Z_BENCH + 0.0018 + 0.0004 * (i % 3)))
            for k in range(36) for a in (math.tau * k / 36,)
        ]
        add_flat_ribbon_pts(bm_sc, pts, 0.0052, 0.0014, i % len(mats["bands"]), closed=True)
    finish_mesh(col_env, "Env_P27_BenchLooseBands", bm_sc, mats["bands"], smooth=True)
    return env


def _add_vcradle_geom(bm: Any, C: Any, half_cut: bool = False) -> None:
    """Build exact sculpted walnut + gunmetal V-cradle; tangent at R=0.152m (ZERO ball clipping!)."""
    bz = C.Z_BENCH
    if half_cut:
        # Solid X<=0 half of the EXACT SAME base plate + machined X=0 cut cap
        W4SET._add_box(bm, (-0.075, 0.0, bz + 0.010), (0.150, 0.240, 0.020), mi=0)
        W4SET._add_box(bm, (-0.0012, 0.0, bz + 0.010), (0.0024, 0.2404, 0.0204), mi=3)
        sides = (-1.0,)
    else:
        W4SET._add_box(bm, (0.0, 0.0, bz + 0.010), (0.300, 0.240, 0.020), mi=0)
        sides = (-1.0, 1.0)
    # Tangent V-cheeks: horizontal plates tilted by -sx*36deg so inner rubber face sits flush (~1.5mm) tangent to R=0.150m!
    ang = math.radians(36.0)
    for sx in sides:
        nx, nz = -sx * math.sin(ang), math.cos(ang)  # inward normal from cradle pad toward ball center
        p_pad = Vector((0.0, 0.0, C.Z_LINE)) - Vector((nx, 0.0, nz)) * 0.1585
        p_wood = Vector((0.0, 0.0, C.Z_LINE)) - Vector((nx, 0.0, nz)) * 0.1795
        W4SET._add_box(bm, (p_pad.x, 0.0, p_pad.z), (0.102, 0.176, 0.014), (0.0, -sx * ang, 0.0), mi=1)
        W4SET._add_box(bm, (p_wood.x, 0.0, p_wood.z), (0.122, 0.194, 0.028), (0.0, -sx * ang, 0.0), mi=2)
        for sy in (-0.088, 0.088):
            W4SET._add_box(bm, (sx * 0.124, sy, bz + 0.052), (0.032, 0.014, 0.072), mi=0)
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0072, radius2=0.0068, depth=0.010, matrix=Matrix.Translation((sx * 0.132, sy * 1.12, bz + 0.024)))
    # Transverse walnut cradle tie-beam underneath (sliced cleanly at X=0 in half_cut!)
    if half_cut:
        W4SET._add_box(bm, (-0.052, 0.0, bz + 0.038), (0.104, 0.180, 0.036), mi=2)
        W4SET._add_box(bm, (-0.0012, 0.0, bz + 0.038), (0.0024, 0.1804, 0.0364), mi=3)
    else:
        W4SET._add_box(bm, (0.0, 0.0, bz + 0.038), (0.208, 0.180, 0.036), mi=2)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)


def _build_cradles(col_props: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    tf = C.STACK_DROP_FRAME
    # 1. Machined dark-gunmetal twin-jaw clamp stand for 90mm small ball (replaces glossy candlestick pedestal!)
    bm_r = bmesh.new()
    W4SET._add_box(bm_r, (0.0, 0.0, C.Z_BENCH + 0.008), (0.118, 0.118, 0.016), mi=0)
    for sx in (-0.044, 0.044):
        for sy in (-0.044, 0.044):
            bmesh.ops.create_cone(bm_r, cap_ends=True, segments=6, radius1=0.0055, radius2=0.0052, depth=0.008, matrix=Matrix.Translation((sx, sy, C.Z_BENCH + 0.019)))
    bmesh.ops.create_cone(bm_r, cap_ends=True, segments=36, radius1=0.024, radius2=0.020, depth=0.026, matrix=Matrix.Translation((0.0, 0.0, C.Z_BENCH + 0.029)))
    bmesh.ops.create_cone(bm_r, cap_ends=True, segments=36, radius1=0.0135, radius2=0.0125, depth=0.144, matrix=Matrix.Translation((0.0, 0.0, C.Z_BENCH + 0.112)))
    W4SET._add_box(bm_r, (0.0, 0.0, C.Z_LINE - C.R_SMALL - 0.010), (0.068, 0.036, 0.014), mi=0)
    for sx in (-1.0, 1.0):  # Twin rubber-padded clamping jaws hugging lower hemisphere of 90mm ball
        W4SET._add_box(bm_r, (sx * 0.038, 0.0, C.Z_LINE - C.R_SMALL + 0.009), (0.010, 0.030, 0.032), (0.0, sx * math.radians(22.0), 0.0), mi=0)
        W4SET._add_box(bm_r, (sx * 0.032, 0.0, C.Z_LINE - C.R_SMALL + 0.011), (0.005, 0.026, 0.026), (0.0, sx * math.radians(22.0), 0.0), mi=1)
    bmesh.ops.bevel(bm_r, geom=list(bm_r.edges), offset=0.0012, segments=2, affect="EDGES", clamp_overlap=True)
    riser = finish_mesh(col_props, "P27_SmallBall_Riser", bm_r, [mats["steel"], mats["pad"]], smooth=False)
    SA.keyframe_visibility(riser, [(1, C.BEATS["3A_REWIND_BANK"][1])], total_frames=tf)

    # 2. Full sculpted walnut/steel V-cradle (f=403..563 & 1057..end)
    bm_v = bmesh.new(); _add_vcradle_geom(bm_v, C, half_cut=False)
    vcradle = finish_mesh(col_props, "P27_Giant_VCradle", bm_v, [mats["steel"], mats["pad"], mats["walnut"], mats["cut_steel"]], smooth=False)
    SA.keyframe_visibility(vcradle, [(C.BEATS["3B_GIANT_BALL_DROP"][0], C.BEATS["4A_SHOT2_BULLET_CAM"][1]), (C.BEATS["6A_SMUG_REVEAL"][0], tf)], total_frames=tf)

    # 3. EXACT SAME sculpted walnut/steel V-cradle cleanly half-sectioned at X=0 (f=564..1056 — ZERO hollow box teleport!)
    bm_hc = bmesh.new(); _add_vcradle_geom(bm_hc, C, half_cut=True)
    cut_cradle = finish_mesh(col_props, "P27_Giant_VCradle_HalfCut", bm_hc, [mats["steel"], mats["pad"], mats["walnut"], mats["cut_steel"]], smooth=False)
    SA.keyframe_visibility(cut_cradle, [(C.BEATS["4B_SOLID_CUTAWAY_SNAP"][0], C.BEATS["5_CORE_DEAD_STOP"][1])], total_frames=tf)
    return {"riser": riser, "vcradle": vcradle, "cut_cradle": cut_cradle}


def build_p27_env_props_teardown(scene: Any, col_env: Any, col_props: Any, C: Any) -> dict[str, Any]:
    """Assemble S3-27 maker studio, continuous walnut/steel V-cradles, dense rubber balls & dynamic 3D cutaway."""
    import p27_cutaway_and_balls as P27_BALLS  # noqa: E402

    mats = _make_materials(None)
    env = _build_maker_studio(scene, col_env, C, mats)
    cradles = _build_cradles(col_props, C, mats)
    small = P27_BALLS.build_small_ball_and_detonation(col_props, C, mats)
    giant = P27_BALLS.build_giant_intact_ball(col_props, C, mats)
    cut = P27_BALLS.build_giant_solid_cutaway(col_props, C, mats)
    return {"env": env, "mats": mats, "cradles": cradles, "small": small, **giant, "cutaway": cut}
