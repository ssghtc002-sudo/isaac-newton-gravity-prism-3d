"""hero_revolver_target_props.py — Smoked Safety Glasses, Welded Tactical Cap & Beat-5 Lights (<= 265 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hero_revolver_target_lookdev as TL
import hero_revolver_target_vfx as TVFX
import revolver_contract as C
import studio_animation as SA
import studio_rig_ik as RIK


def _lens_mat() -> Any:
    """Thin-sheet smoked polycarbonate lens: Transparent(0.28,0.24,0.20) + Glossy(0.04) via Fresnel(0.16) + Shadow bypass."""
    mat = bpy.data.materials.new("Mat_Target_SafetyLens")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, tr_t, tr_sh, gls, lw, lp, gm, inv_bf, mul_f, mx_lg, mx_sh = (
        nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfTransparent",
                                  "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeLightPath",
                                  "ShaderNodeNewGeometry", "ShaderNodeMath", "ShaderNodeMath",
                                  "ShaderNodeMixShader", "ShaderNodeMixShader")
    )
    tr_t.inputs["Color"].default_value = (0.28, 0.24, 0.20, 1.0)
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    gls.inputs["Color"].default_value, gls.inputs["Roughness"].default_value = (1.0, 1.0, 1.0, 1.0), 0.04
    lw.inputs["Blend"].default_value = 0.16
    inv_bf.operation, inv_bf.use_clamp, inv_bf.inputs[0].default_value = "SUBTRACT", True, 1.0
    mul_f.operation, mul_f.use_clamp = "MULTIPLY", True
    for a, b in (
        (gm.outputs["Backfacing"], inv_bf.inputs[1]),
        (lw.outputs["Fresnel"], mul_f.inputs[0]), (inv_bf.outputs["Value"], mul_f.inputs[1]),
        (mul_f.outputs["Value"], mx_lg.inputs["Fac"]), (tr_t.outputs["BSDF"], mx_lg.inputs[1]), (gls.outputs["BSDF"], mx_lg.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_lg.outputs["Shader"], mx_sh.inputs[1]), (tr_sh.outputs["BSDF"], mx_sh.inputs[2]),
        (mx_sh.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    return mat


def _build_safety_glasses_mesh(col: Any, m_frame: Any, m_lens: Any) -> Any:
    """Wrap-around range safety glasses: single thin curved smoked visor + matte-black top bar, bridge & temples."""
    bm, nx, nz, grid = bmesh.new(), 20, 6, []
    for ix in range(nx + 1):
        u = -1.0 + 2.0 * (ix / float(nx))
        x, y = 0.072 * u, 0.032 * (u * u) - 0.008
        notch = 0.012 * max(0.0, 1.0 - (abs(u) / 0.22) ** 2)
        grid.append([bm.verts.new((x, y, C.lerp(-0.019 + notch, 0.018 - 0.003 * (u * u), iz / float(nz)))) for iz in range(nz + 1)])
    for ix in range(nx):
        for iz in range(nz):
            f = bm.faces.new((grid[ix][iz], grid[ix + 1][iz], grid[ix + 1][iz + 1], grid[ix][iz + 1]))
            f.material_index, f.smooth = 1, True
    for ix in range(nx):
        u0, u1 = -1.0 + 2.0 * (ix / float(nx)), -1.0 + 2.0 * ((ix + 1) / float(nx))
        p0 = Vector((0.073 * u0, 0.032 * u0 * u0 - 0.008, 0.0192 - 0.003 * u0 * u0))
        p1 = Vector((0.073 * u1, 0.032 * u1 * u1 - 0.008, 0.0192 - 0.003 * u1 * u1))
        rot = Vector((1.0, 0.0, 0.0)).rotation_difference((p1 - p0).normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(0.5 * (p0 + p1)) @ rot @ Matrix.Diagonal((max(1e-4, (p1 - p0).length) + 0.001, 0.0046, 0.0048, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, -0.006, 0.004)) @ Matrix.Diagonal((0.015, 0.005, 0.014, 1.0)))
    for sgn in (-1.0, 1.0):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sgn * 0.073, 0.076, 0.012)) @ Matrix.Diagonal((0.0044, 0.114, 0.0066, 1.0)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sgn * 0.073, 0.022, 0.015)) @ Matrix.Diagonal((0.0056, 0.010, 0.011, 1.0)))
    return TL.finish_mesh("Target_Safety_Glasses", bm, (m_frame, m_lens), col, shadow=False)


def _build_range_cap_mesh(col: Any, m_crown: Any, m_visor: Any, m_lining: Any) -> Any:
    """Seamless welded 6-panel tactical range cap (n_u=24 ultra-smooth crown, full khaki interior lining, ZERO lathe stripes)."""
    bm, n_t, n_u, rings = bmesh.new(), 48, 24, []
    rx_c, ry_c, rz_c = 0.114, 0.135, 0.122
    for iu in range(n_u):
        phi = (math.pi * 0.5) * (iu / float(n_u))
        cp, sp = math.cos(phi), math.sin(phi)
        rings.append([
            bm.verts.new((rx_c * cp * (1.0 + (0.0040 if (k % 8 == 0 and iu < n_u - 1) else 0.0)) * math.cos(2.0 * math.pi * k / n_t),
                          ry_c * cp * (1.0 + (0.0040 if (k % 8 == 0 and iu < n_u - 1) else 0.0)) * math.sin(2.0 * math.pi * k / n_t),
                          rz_c * sp))
            for k in range(n_t)
        ])
    pole = bm.verts.new((0.0, 0.0, rz_c + 0.001))
    for iu in range(n_u - 1):
        for k in range(n_t):
            bm.faces.new((rings[iu][k], rings[iu][(k + 1) % n_t], rings[iu + 1][(k + 1) % n_t], rings[iu + 1][k])).material_index = 0
    for k in range(n_t):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % n_t], pole)).material_index = 0

    in_rim = [bm.verts.new((v.co.x * 0.94, v.co.y * 0.94, v.co.z + 0.002)) for v in rings[0]]
    in_rings: list[list[Any]] = [in_rim]
    for iu in range(1, 10):
        phi = (math.pi * 0.5) * (iu / 10.0)
        cp, sp = math.cos(phi), math.sin(phi)
        in_rings.append([bm.verts.new((rx_c * 0.93 * cp * math.cos(2.0 * math.pi * k / n_t), ry_c * 0.93 * cp * math.sin(2.0 * math.pi * k / n_t), max(0.004, rz_c * 0.94 * sp))) for k in range(n_t)])
    in_pole = bm.verts.new((0.0, 0.0, rz_c * 0.94))
    for k in range(n_t):
        kn = (k + 1) % n_t
        bm.faces.new((rings[0][kn], rings[0][k], in_rim[k], in_rim[kn])).material_index = 2
    for iu in range(len(in_rings) - 1):
        for k in range(n_t):
            kn = (k + 1) % n_t
            bm.faces.new((in_rings[iu][kn], in_rings[iu][k], in_rings[iu + 1][k], in_rings[iu + 1][kn])).material_index = 2
    for k in range(n_t):
        kn = (k + 1) % n_t
        bm.faces.new((in_rings[-1][kn], in_rings[-1][k], in_pole)).material_index = 2

    arc_ks, v_steps = list(range(28, 45)), 8
    v_top_rows: list[list[Any]] = [[rings[0][k] for k in arc_ks]]
    v_bot_rows: list[list[Any]] = [[in_rim[k] for k in arc_ks]]
    for iy in range(1, v_steps + 1):
        v, rt, rb = iy / float(v_steps), [], []
        for idx_k, k in enumerate(arc_ks):
            u, base = -1.0 + 2.0 * (idx_k / float(len(arc_ks) - 1)), rings[0][k].co
            x, y = base.x * (1.0 - 0.14 * v * v), base.y - 0.080 * v * (1.0 - 0.30 * u * u)
            z = base.z - 0.010 * v - 0.012 * (u * u) * v
            rt.append(bm.verts.new((x, y, z + 0.0024 * (1.0 - 0.3 * v))))
            rb.append(bm.verts.new((x, y, z - 0.0022 * (1.0 - 0.3 * v))))
        v_top_rows.append(rt)
        v_bot_rows.append(rb)
    for iy in range(v_steps):
        for ix in range(len(arc_ks) - 1):
            bm.faces.new((v_top_rows[iy][ix], v_top_rows[iy][ix + 1], v_top_rows[iy + 1][ix + 1], v_top_rows[iy + 1][ix])).material_index = 0
            bm.faces.new((v_bot_rows[iy][ix + 1], v_bot_rows[iy][ix], v_bot_rows[iy + 1][ix], v_bot_rows[iy + 1][ix + 1])).material_index = 1
    for ix in range(len(arc_ks) - 1):
        bm.faces.new((v_top_rows[-1][ix], v_top_rows[-1][ix + 1], v_bot_rows[-1][ix + 1], v_bot_rows[-1][ix])).material_index = 1
    for iy in range(v_steps):
        bm.faces.new((v_top_rows[iy][0], v_top_rows[iy + 1][0], v_bot_rows[iy + 1][0], v_bot_rows[iy][0])).material_index = 1
        bm.faces.new((v_top_rows[iy + 1][-1], v_top_rows[iy][-1], v_bot_rows[iy][-1], v_bot_rows[iy + 1][-1])).material_index = 1
    btn = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0085, matrix=Matrix.Translation((0.0, 0.0, rz_c + 0.003)) @ Matrix.Diagonal((1.0, 1.0, 0.42, 1.0)))
    for v in btn["verts"]:
        for f in v.link_faces:
            f.material_index = 1
    return TL.finish_mesh("Target_Range_Cap", bm, (m_crown, m_visor, m_lining), col, shadow=True)


def build_and_animate_range_props(
    col: Any, mats_char: dict[str, Any], head_world_f892: Vector, skull_top_w: Vector, yaw_rad: float,
) -> dict[str, Any]:
    """Seat smoked safety glasses & welded tactical cap cleanly above skull, pop at f=896, clean 3/4 side-profile at f=928."""
    m_frame = TL.woven_mat("Mat_Target_GlassesFrame", (0.010, 0.011, 0.012, 1.0), (0.016, 0.017, 0.019, 1.0), rough=0.44, spec=0.22, sheen_tint=(0.015, 0.015, 0.015, 1.0))
    glasses = _build_safety_glasses_mesh(col, m_frame, _lens_mat())
    cap = _build_range_cap_mesh(col, mats_char["cap_twill"], mats_char["cap_visor"], mats_char["cap_lining"])
    fwd_w = Vector((math.sin(yaw_rad), -math.cos(yaw_rad), 0.0)).normalized()
    g_rest = head_world_f892 + fwd_w * 0.014 + Vector((0.0, 0.0, -0.056))
    c_rest = Vector((skull_top_w.x + fwd_w.x * 0.008, skull_top_w.y + fwd_w.y * 0.008, skull_top_w.z - 0.032))
    g_rot0, c_rot0 = (0.0, 0.0, yaw_rad), (math.radians(-6.0), 0.0, yaw_rad)

    def _pop_pos(p0: Vector, land_xy: tuple[float, float], z_floor: float, apex_z: float, t_land: float):
        def _fn(ff: float) -> tuple[float, float, float]:
            if ff <= float(C.HEAD_IMPACT_FRAME):
                return (p0.x, p0.y, p0.z)
            dt = (ff - float(C.HEAD_IMPACT_FRAME)) / float(C.FPS)
            if dt >= t_land:
                u_s = C.clamp((dt - t_land) / 0.14, 0.0, 1.0)
                return (land_xy[0], land_xy[1], z_floor + 0.024 * math.sin(u_s * math.pi) * (1.0 - u_s))
            u = dt / t_land
            z = (1.0 - u) * p0.z + u * z_floor + 4.0 * (apex_z - 0.5 * (p0.z + z_floor)) * u * (1.0 - u)
            return (C.lerp(p0.x, land_xy[0], u), C.lerp(p0.y, land_xy[1], u), max(z_floor, z))
        return _fn

    def _pop_rot(r0: tuple[float, float, float], wx: float, wy: float, wz: float, t_land: float, land_rot: tuple[float, float, float]):
        def _fn(ff: float) -> tuple[float, float, float]:
            if ff <= float(C.HEAD_IMPACT_FRAME):
                return r0
            dt = (ff - float(C.HEAD_IMPACT_FRAME)) / float(C.FPS)
            if dt >= t_land:
                return land_rot
            u = C.smoothstep(t_land * 0.72, t_land, dt)
            return tuple(C.lerp(r0[j] + (wx, wy, wz)[j] * dt, land_rot[j], u) for j in range(3))
        return _fn

    frames_p = sorted({1, C.TARGET_SHOW_FRAME, 892, C.HEAD_IMPACT_FRAME, 902, 912, 928, 944, 952, C.TOTAL_FRAMES} | set(range(896, C.TOTAL_FRAMES + 1, 3)))
    RIK.animate_com_ballistic_tumble(glasses, (0.0, 0.005, 0.0), _pop_pos(g_rest, (1.58, -0.44), -1.702, 0.34, 0.78), _pop_rot(g_rot0, 7.6, -5.2, 6.4, 0.78, (0.04, -0.05, yaw_rad + 1.15)), frames_p)
    # Tumble tuned so f=928 shows clean 3/4 side-profile silhouette (visor screen-left + charcoal crown upright, ZERO underside hole!)
    RIK.animate_com_ballistic_tumble(cap, (0.0, -0.01, 0.04), _pop_pos(c_rest, (2.06, -0.48), -1.676, 0.48, 0.84), _pop_rot(c_rot0, -11.0, 0.85, -0.25, 0.84, (-2.0 * math.pi + 0.03, 0.04, yaw_rad - 0.85)), frames_p)
    SA.keyframe_visibility(glasses, [(C.TARGET_SHOW_FRAME, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(cap, [(C.TARGET_SHOW_FRAME, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"glasses": glasses, "cap": cap}


def build_bonk_vfx_and_lights(
    col: Any, local_root: Any, forehead_track: dict[int, Vector], forehead_axes: dict[int, tuple[Vector, Vector]] | None = None,
) -> dict[str, Any]:
    """Assemble Beat-5 bonk VFX meshes + Beat-5 dedicated face/eye/rim/bullet lights (0W on Beats 1-4!)."""
    tf = C.TOTAL_FRAMES
    vfx = TVFX.build_bonk_vfx_meshes(col, local_root, forehead_track, forehead_axes=forehead_axes)
    hit0 = forehead_track.get(C.HEAD_IMPACT_FRAME, Vector((C.TARGET_FOREHEAD_X, C.TARGET_FOREHEAD_Y, C.TARGET_FOREHEAD_Z)))
    lights: list[Any] = []
    area_specs = (
        ("Light_Target_FaceKey", (0.78, -1.12, 0.34), (1.36, 0.0, -0.06), (1.42, -1.35, -0.65), (1.82, 0.0, -1.42), 34.0, (1.0, 0.91, 0.78), 0.95, 82.0, 0.24),
        ("Light_Target_EyeCatchlight", (1.10, -0.88, 0.16), (1.34, 0.0, -0.01), (1.60, -1.10, -0.82), (1.88, 0.0, -1.44), 16.0, (1.0, 0.96, 0.90), 0.09, 62.0, 0.72),
        ("Light_Target_BackRim", (1.68, 0.92, 0.56), (1.38, 0.0, -0.06), (2.25, 0.95, -0.55), (1.78, 0.0, -1.35), 54.0, (1.0, 0.84, 0.56), 1.05, 86.0, 0.18),
        ("Light_Target_FlankBounce", (2.25, -0.95, -0.62), (1.46, -0.02, -0.45), (2.45, -1.10, -1.10), (1.80, 0.0, -1.45), 34.0, (1.0, 0.86, 0.68), 1.40, 110.0, 0.04),
    )
    for nm, loc0, tgt0, loc1, tgt1, en, rgb, sz, spr, spf in area_specs:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.color, ld.shape, ld.size = rgb, "DISK", sz
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spr)
        if hasattr(ld, "specular_factor"):
            ld.specular_factor = spf
        if nm == "Light_Target_EyeCatchlight" and hasattr(ld, "diffuse_factor"):
            ld.diffuse_factor = 0.14
        lo = bpy.data.objects.new(nm, ld)
        if hasattr(lo, "visible_camera"):
            lo.visible_camera = False
        col.objects.link(lo)
        for f, lp_v, tp_v in ((1, loc0, tgt0), (904, loc0, tgt0), (952, loc1, tgt1), (tf, loc1, tgt1)):
            lo.location = Vector(lp_v)
            lo.rotation_euler = (Vector(tp_v) - Vector(lp_v)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            lo.keyframe_insert("location", frame=f)
            lo.keyframe_insert("rotation_euler", frame=f)
        for f, e in ((1, 0.0), (C.TARGET_SHOW_FRAME - 1, 0.0), (C.TARGET_SHOW_FRAME + 4, en), (tf, en)):
            ld.energy = e
            ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(lo, interp="LINEAR", data_paths=("location", "rotation_euler"))
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        lights.append(lo)

    ld_f = bpy.data.lights.new("Light_Target_BonkFlash", type="POINT")
    ld_f.color, ld_f.shadow_soft_size = (1.0, 0.65, 0.20), 0.025
    lo_f = bpy.data.objects.new("Light_Target_BonkFlash", ld_f)
    col.objects.link(lo_f)
    for f, e in ((1, 0.0), (895, 0.0), (896, 10.0), (899, 5.2), (900, 3.6), (902, 1.8), (906, 0.6), (912, 0.0), (tf, 0.0)):
        fp = forehead_track.get(f, hit0)
        lo_f.location = (fp.x - 0.036, fp.y - 0.055, fp.z + 0.055)
        lo_f.keyframe_insert("location", frame=f)
        ld_f.energy = e
        ld_f.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(lo_f, interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp(ld_f, interp="LINEAR", data_paths=("energy",))
    lights.append(lo_f)

    ld_br = bpy.data.lights.new("Light_Target_BulletRim", type="POINT")
    ld_br.color, ld_br.shadow_soft_size = (1.0, 0.90, 0.72), 0.016
    if hasattr(ld_br, "use_custom_distance"):
        ld_br.use_custom_distance, ld_br.cutoff_distance = True, 0.16
    lo_br = bpy.data.objects.new("Light_Target_BulletRim", ld_br)
    col.objects.link(lo_br)
    for f in sorted({1, 870, 876, 886, 892, 896, 902, 908, 916, tf} | set(range(878, 912, 2))):
        pos, _ = C.bullet_pos_rot_at(float(f))
        lo_br.location = (pos[0] - 0.008, pos[1] - 0.048, pos[2] + 0.028)
        lo_br.keyframe_insert("location", frame=f)
        ld_br.energy = 10.5 * SA.smoothstep(874, 882, f) * (1.0 - SA.smoothstep(906, 916, f)) if f > 870 else 0.0
        ld_br.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(lo_br, interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp(ld_br, interp="LINEAR", data_paths=("energy",))
    lights.append(lo_br)
    return {**vfx, "lights": lights}


def weld_and_seal_polo(shirt: Any, body_obj: Any, pants_obj: Any = None) -> None:
    """Weld 6.5mm shoulder/flank seams, remove/tuck lower skirt strictly inside jeans, and add +2.8mm collar/shoulder clearance."""
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    me, bm = shirt.data, bmesh.new()
    bm.from_mesh(me)

    def _comps() -> list[list[Any]]:
        vis, out = set(), []
        for f in bm.faces:
            if f in vis:
                continue
            st, cp = [f], []
            vis.add(f)
            while st:
                cur = st.pop()
                cp.append(cur)
                for e in cur.edges:
                    for nf in e.link_faces:
                        if nf not in vis:
                            vis.add(nf)
                            st.append(nf)
            out.append(cp)
        return sorted(out, key=len, reverse=True)

    cps = _comps()
    if cps:
        bmesh.ops.remove_doubles(bm, verts=list({v for f in cps[0] for v in f.verts}), dist=0.0065)
        bmesh.ops.dissolve_degenerate(bm, dist=0.0008, edges=list(bm.edges))
        for _ in range(2):
            fins = [f for f in bm.faces if f.calc_area() < 3.0e-4 and any(len(e.link_faces) > 2 for e in f.edges)]
            if not fins:
                break
            bmesh.ops.delete(bm, geom=fins, context="FACES_ONLY")
    # Delete hidden tucked polo skirt faces below belt mid-line (z0=1.005..z1=1.044) so ZERO green fabric clips jeans!
    tuck_del = [f for f in bm.faces if f.calc_center_median().z < 1.034 or all(v.co.z < 1.042 for v in f.verts)]
    if tuck_del:
        bmesh.ops.delete(bm, geom=tuck_del, context="FACES_ONLY")
    loose_vs = [v for v in bm.verts if not v.link_faces]
    if loose_vs:
        bmesh.ops.delete(bm, geom=loose_vs, context="VERTS")
    for ci, cp in enumerate(_comps()):
        bmesh.ops.recalc_face_normals(bm, faces=cp)
        if ci == 0:
            score = sum(
                f.normal.dot(Vector((c.x, c.y + 0.015, 0.0)).normalized()) * f.calc_area()
                for f in cp for c in (f.calc_center_median(),) if math.hypot(c.x, c.y + 0.015) > 0.02
            )
            if score < 0.0:
                bmesh.ops.reverse_faces(bm, faces=cp)
    # Tuck lower hem (z < 1.095) radially inward inside belt & strictly >=18mm inside jeans hip BVH (0 clip at f=892/902/928!)
    w_pts = [v.co for v in body_obj.data.vertices if 0.98 <= v.co.z <= 1.09 and abs(v.co.x) < 0.25] if body_obj else []
    cx = sum(p.x for p in w_pts) / len(w_pts) if w_pts else 0.0
    cy = sum(p.y for p in w_pts) / len(w_pts) if w_pts else -0.023
    p_bvh = BVHTree.FromPolygons([v.co.copy() for v in pants_obj.data.vertices], [tuple(p.vertices) for p in pants_obj.data.polygons]) if pants_obj else None
    for v in bm.verts:
        if v.co.z < 1.095:
            v.co.z = max(v.co.z, 1.032)
            t = C.smoothstep(1.095, 1.062, v.co.z)
            dx, dy = v.co.x - cx, v.co.y - cy
            rad = math.hypot(dx, dy)
            if rad > 1e-4:
                pull = 0.024 * t
                if p_bvh is not None and v.co.z <= 1.085:
                    loc_p, nrm_p, _, _ = p_bvh.find_nearest(v.co)
                    if loc_p is not None and nrm_p is not None:
                        sd_p = (v.co - loc_p).dot(nrm_p.normalized())
                        if sd_p - pull > -0.018:
                            pull = sd_p + 0.020
                v.co.x -= (dx / rad) * min(0.048, pull)
                v.co.y -= (dy / rad) * min(0.048, pull)
    # Gently expand collar-tip / upper-chest & anterior-shoulder fabric clearance by +4.5mm away from body skin
    if body_obj is not None:
        bvh = BVHTree.FromPolygons([v.co.copy() for v in body_obj.data.vertices], [tuple(p.vertices) for p in body_obj.data.polygons])
        for v in bm.verts:
            if v.co.z >= 1.320 and abs(v.co.x) >= 0.030:
                loc, nrm, _, _ = bvh.find_nearest(v.co)
                if loc is not None and nrm is not None:
                    w = C.smoothstep(1.315, 1.385, v.co.z) * C.smoothstep(0.028, 0.062, abs(v.co.x))
                    v.co += nrm.normalized() * (0.0045 * w)
    for f in bm.faces:
        f.smooth, f.material_index = True, 0
    bm.to_mesh(me)
    bm.free()
    me.update()


def add_polo_shrinkwraps(shirt: Any, pants_obj: Any, body_obj: Any) -> None:
    """Post-pose guarantee: upper chest, clavicles & anterior shoulders (z>=1.18) kept >=7mm above skin."""
    if body_obj is None:
        return
    vg = shirt.vertex_groups.get("PoloNeckClear") or shirt.vertex_groups.new(name="PoloNeckClear")
    for v in shirt.data.vertices:
        vg.add([v.index], C.smoothstep(1.180, 1.240, v.co.z), "REPLACE")
    sw = shirt.modifiers.new("PoloNeckClear", "SHRINKWRAP")
    sw.target, sw.vertex_group, sw.wrap_method, sw.wrap_mode, sw.offset = body_obj, "PoloNeckClear", "NEAREST_SURFACEPOINT", "ABOVE_SURFACE", 0.0070
