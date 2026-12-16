"""hero_cannon_charge_vfx.py — Thick Cloth Powder Bag, 340 Granules, Fibrous Hemp Wad, Ball & Ramrod (<= 230 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import hero_cannon_blast_vfx as BVFX
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def _build_powder_bag_and_grains(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Solidify 3mm crimson cloth cartridge bag, twine ties, recessed charcoal bed + 340 matte granules + burn wave."""
    half_l, r_bag = C.BAG_LEN_M * 0.5, C.BAG_R_M
    bm, n_x, n_a = bmesh.new(), 24, 36
    rings = []
    for ix in range(n_x + 1):
        u = ix / float(n_x)
        x = -half_l + C.BAG_LEN_M * u
        pinch = max(0.0, math.sin(math.pi * u)) ** 0.30 if 0.0 < u < 1.0 else 0.16
        pleat = 1.0 + 0.032 * math.sin(u * 24.0)
        row = []
        for ia in range(n_a + 1):
            v = ia / float(n_a)
            phi = math.radians(-112.0 + 224.0 * v)
            is_seam = ia in (0, n_a)
            fray_r = (0.0018 * math.sin(u * 46.0 + ia * 1.7)) if is_seam else 0.0
            fray_a = (0.025 * math.cos(u * 52.0 - ia)) if is_seam else 0.0
            rr = r_bag * pinch * pleat + fray_r
            row.append(bm.verts.new((x, rr * math.cos(phi + fray_a), rr * math.sin(phi + fray_a))))
        rings.append(row)
    for ix in range(n_x):
        for ia in range(n_a):
            bm.faces.new((rings[ix][ia], rings[ix + 1][ia], rings[ix + 1][ia + 1], rings[ix][ia + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bag = BVFX.mesh_obj("Cannon_PowderBag", bm, col, [mats["cloth_bag"]], parent=hero_root, loc=(C.BAG_SEATED_X, 0.0, C.BORE_Z))
    sol = bag.modifiers.new("ClothWall_3mm", type="SOLIDIFY")
    sol.thickness, sol.offset, sol.use_rim = 0.003, -1.0, True

    # Organically displaced charcoal-black powder bed + 1,450 dense overlapping corned granules (ZERO flat grey plate!)
    bm_g = bmesh.new()
    bx_n, ba_n, r_bed, y_cut = 30, 24, r_bag * 0.85, -r_bag * 0.28
    b_rings = []
    for ix in range(bx_n + 1):
        u = ix / float(bx_n)
        xx = -half_l * 0.86 + C.BAG_LEN_M * 0.86 * u
        rr = r_bed * (max(0.05, math.sin(math.pi * (0.06 + 0.88 * u))) ** 0.24)
        row = []
        for ia in range(ba_n):
            phi = math.radians(-108.0 + 216.0 * (ia / float(ba_n - 1)))
            py, pz = rr * math.cos(phi), rr * math.sin(phi)
            if py < y_cut:
                rough_d = 0.0042 * math.sin(xx * 68.0 + pz * 74.0) + 0.0028 * math.cos(xx * 145.0 - pz * 130.0)
                py = y_cut + 0.004 + rough_d
            row.append(bm_g.verts.new((xx, py, pz)))
        b_rings.append(row)
    for ix in range(bx_n):
        for ia in range(ba_n - 1):
            bm_g.faces.new((b_rings[ix][ia], b_rings[ix + 1][ia], b_rings[ix + 1][ia + 1], b_rings[ix][ia + 1]))
        bm_g.faces.new((b_rings[ix][-1], b_rings[ix + 1][-1], b_rings[ix + 1][0], b_rings[ix][0]))
    bm_g.faces.new(b_rings[0][::-1])
    bm_g.faces.new(b_rings[-1])

    for idx in range(1450):
        ux = (idx * 0.6180339) % 1.0
        uz = (idx * 0.7548776) % 1.0
        gx = -half_l * 0.84 + C.BAG_LEN_M * 0.84 * ux
        env_r = r_bed * (max(0.18, math.sin(math.pi * (0.06 + 0.88 * ux))) ** 0.25)
        gz = (uz * 2.0 - 1.0) * env_r * 0.90
        gy_front = y_cut - 0.002 + 0.009 * ((idx * 0.56984) % 1.0) + 0.004 * (abs(gz) / max(0.01, env_r))
        r_gr = 0.0022 + 0.0020 * ((idx * 0.4317) % 1.0)
        sx, sy, sz = 0.78 + 0.48 * ((idx * 0.317) % 1.0), 0.75 + 0.42 * ((idx * 0.713) % 1.0), 0.78 + 0.46 * ((idx * 0.911) % 1.0)
        bmesh.ops.create_icosphere(bm_g, subdivisions=1, radius=r_gr,
                                   matrix=Matrix.Translation((gx, gy_front, gz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    grains = BVFX.mesh_obj("Cannon_PowderGrains", bm_g, col, [mats["black_powder"]], parent=bag, smooth=False)

    # Multi-turn cinched hemp twine ties around both pinched ends of cartridge bag
    bm_t = bmesh.new()
    for tx_base in (-half_l * 0.84, half_l * 0.84):
        for turn in (-1, 0, 1):
            tx = tx_base + turn * 0.0055
            r_tw = r_bag * 0.68
            pts = [Vector((tx + 0.0015 * math.sin(k * 0.8), r_tw * math.cos(2.0 * math.pi * k / 24), r_tw * math.sin(2.0 * math.pi * k / 24))) for k in range(25)]
            BVFX._add_tube_along(bm_t, pts, [0.0032] * 25, n_rad=8)
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    twine = BVFX.mesh_obj("Cannon_PowderBag_Twine", bm_t, col, [mats.get("hemp_rope_uv") or mats["hemp_rope"]], parent=bag)

    for f in sorted(set(range(1, 210, 4)) | {1, 18, 174, 182, 190, 450, 1002, 1008}):
        bag.location = (C.powder_bag_x(float(f)), 0.0, C.BORE_Z)
        bag.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(bag, interp="BEZIER", handle_type="AUTO_CLAMPED")
    for o in (bag, grains, twine):
        SA.keyframe_visibility(o, [(1, 1008)], total_frames=C.TOTAL_FRAMES)

    # Propagating local-X ignition front (AgX-calibrated molten ember glow 5.2..7.5, ZERO white washout)
    m_bp = mats["black_powder"]
    if m_bp and m_bp.use_nodes:
        gn = m_bp.node_tree.nodes.get("Powder_Ignition_Glow")
        fn = m_bp.node_tree.nodes.get("Powder_Burn_Front_X")
        if gn is not None:
            for f, val in ((1, 0.0), (740, 0.0), (765, 5.2), (840, 6.4), (940, 7.2), (1002, 7.5), (1015, 0.0)):
                gn.outputs[0].default_value = val
                gn.outputs[0].keyframe_insert("default_value", frame=f)
        if fn is not None:
            for f, xf in ((1, -0.25), (744, -0.14), (790, -0.05), (840, 0.03), (915, 0.12), (988, 0.18), (1005, 0.20)):
                fn.outputs[0].default_value = xf
                fn.outputs[0].keyframe_insert("default_value", frame=f)
    return {"bag": bag, "grains": grains, "twine": twine}


def _import_or_build_cannonball(col: Any, mat: Any, env_root: Any) -> Any:
    """Import real staged `iron_cannonball.glb` (+ Subsurf lvl 2) scaled to BALL_R_M, with 48-seg fallback."""
    glb_path, ball = _ASSETS_DIR / "iron_cannonball.glb", None
    if glb_path.is_file():
        before = set(bpy.data.objects.keys())
        bpy.ops.import_scene.gltf(filepath=str(glb_path))
        added = [bpy.data.objects[n] for n in sorted(set(bpy.data.objects.keys()) - before)]
        meshes = [o for o in added if o.type == "MESH"]
        for o in added:
            if o not in meshes:
                bpy.data.objects.remove(o, do_unlink=True)
        if meshes:
            ball = meshes[0]
            ball.name = "Cannon_IronBall_24lb"
            for c in list(ball.users_collection):
                c.objects.unlink(ball)
            col.objects.link(ball)
            xs, ys, zs = [v.co.x for v in ball.data.vertices], [v.co.y for v in ball.data.vertices], [v.co.z for v in ball.data.vertices]
            ctr = Vector((0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))))
            sc = C.BALL_R_M / max(1e-4, 0.5 * max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)))
            for v in ball.data.vertices:
                v.co = (v.co - ctr) * sc
            ball.data.update()
            ball.location, ball.rotation_euler, ball.scale = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)
            if ball.data.materials:
                for i in range(len(ball.data.materials)):
                    ball.data.materials[i] = mat
            else:
                ball.data.materials.append(mat)
            sub = ball.modifiers.new("SmoothBall", type="SUBSURF")
            sub.levels, sub.render_levels = 2, 2
            ball.parent = env_root
            if ball.data.polygons:
                ball.data.polygons.foreach_set("use_smooth", [True] * len(ball.data.polygons))
                ball.data.update()
    if ball is None:
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=C.BALL_R_M)
        ball = BVFX.mesh_obj("Cannon_IronBall_24lb", bm, col, [mat], parent=env_root)
    return ball


def _build_fibrous_wadding(col: Any, mat: Any, env_root: Any) -> Any:
    """Organically displaced, frayed, fibrous matted hemp-tow wad (strictly clear of bag & ball)."""
    bm, n_x, n_a = bmesh.new(), 7, 36
    half_x = C.WADDING_LEN_M * 0.45
    rings = []
    for ix in range(n_x + 1):
        u = ix / float(n_x)
        x0 = -half_x + 2.0 * half_x * u
        edge_taper = 0.86 + 0.14 * math.sin(math.pi * u)
        row = []
        for ia in range(n_a):
            ang = 2.0 * math.pi * ia / float(n_a)
            lump = 1.0 + 0.055 * math.sin(ang * 5.0 + u * 9.0) + 0.032 * math.cos(ang * 11.0 - u * 14.0)
            rr = min(0.072, 0.066 * edge_taper * lump)
            xj = max(-half_x, min(half_x, x0 + 0.0022 * math.sin(ang * 7.0 + u * 5.0)))
            row.append(bm.verts.new((xj, rr * math.cos(ang), rr * math.sin(ang))))
        rings.append(row)
    for ix in range(n_x):
        for ia in range(n_a):
            ia2 = (ia + 1) % n_a
            bm.faces.new((rings[ix][ia], rings[ix + 1][ia], rings[ix + 1][ia2], rings[ix][ia2]))
    c0, c1 = bm.verts.new((-half_x * 0.92, 0.0, 0.0)), bm.verts.new((half_x * 0.92, 0.0, 0.0))
    for ia in range(n_a):
        ia2 = (ia + 1) % n_a
        bm.faces.new((c0, rings[0][ia2], rings[0][ia]))
        bm.faces.new((c1, rings[-1][ia], rings[-1][ia2]))
    for k in range(30):
        ang = k * 2.39996
        r_st = 0.052 + 0.015 * ((k * 0.618) % 1.0)
        x_st = -half_x * 0.72 + (1.44 * half_x) * ((k * 0.7548) % 1.0)
        p0 = Vector((x_st, r_st * math.cos(ang), r_st * math.sin(ang)))
        p1 = Vector((max(-half_x, min(half_x, x_st + 0.004 * math.sin(k * 2.1))), min(0.0725, r_st + 0.005) * math.cos(ang + 0.14), min(0.0725, r_st + 0.005) * math.sin(ang + 0.14)))
        p2 = Vector((max(-half_x, min(half_x, x_st + 0.007 * math.cos(k * 1.7))), min(0.0725, r_st + 0.008) * math.cos(ang + 0.28), min(0.0725, r_st + 0.008) * math.sin(ang + 0.28)))
        BVFX._add_tube_along(bm, [p0, p1, p2], [0.0022, 0.0017, 0.0009], n_rad=5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return BVFX.mesh_obj("Cannon_Hemp_Wadding", bm, col, [mat], parent=env_root)


def _build_ball_wadding_ramrod(col: Any, mats: dict[str, Any], hero_root: Any, env_root: Any) -> dict[str, Any]:
    m_exit = C.EV["muzzle_exit"]
    m_ball = mats.get("hero_iron_ball") or mats["iron_ball"]
    ball = _import_or_build_cannonball(col, m_ball, env_root)
    ball_kfs = sorted(
        set(range(236, 408, 4)) | set(range(1000, 1224, 3)) | set(range(1224, 1245)) | set(range(1245, 1270, 2))
        | {236, 240, 396, 1002, 1003, m_exit, 1050, 1054, 1194, 1226, 1235, 1236, 1237, 1266, 1270}
    )
    for f in ball_kfs:
        _, bx = C.cannonball_pose(float(f))
        by, bz = C.cannonball_yz(float(f))
        wx = bx + (C.carriage_recoil_x(float(f)) if f <= m_exit else 0.0)
        ball.location = (wx, by, bz)
        spin = (bx - C.BALL_SEATED_X) / C.BALL_R_M
        ball.rotation_euler = Euler((0.0, spin * 0.65, 0.15 * spin), "XYZ")
        sc = 1.0 + 0.16 * C.smoothstep(float(m_exit + 1), float(m_exit + 8), float(f))
        ball.scale = (sc, sc, sc)
        ball.keyframe_insert("location", frame=f)
        ball.keyframe_insert("rotation_euler", frame=f)
        ball.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(ball, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(ball, [(236, 1270)], total_frames=C.TOTAL_FRAMES)

    if m_ball and m_ball.use_nodes:
        rn = m_ball.node_tree.nodes.get("Ball_Scorch_Rim")
        if rn is not None:
            for f, val in ((1, 0.0), (1002, 0.0), (1028, 0.42), (1046, 0.65), (1054, 0.72), (1134, 0.34), (1196, 0.26), (1218, 0.0), (1270, 0.0)):
                rn.outputs[0].default_value = val
                rn.outputs[0].keyframe_insert("default_value", frame=f)
        dn = m_ball.node_tree.nodes.get("Ball_Impact_Darken")
        if dn is not None:
            for f, val in ((1, 0.0), (1036, 0.0), (1046, 1.0), (1270, 1.0)):
                dn.outputs[0].default_value = val
                dn.outputs[0].keyframe_insert("default_value", frame=f)
        sn = m_ball.node_tree.nodes.get("Ball_Sky_Rim")
        if sn is not None:
            for f, val in ((1, 0.0), (1215, 0.0), (1224, 0.85), (1236, 1.15), (1266, 0.0)):
                sn.outputs[0].default_value = val
                sn.outputs[0].keyframe_insert("default_value", frame=f)

    wad = _build_fibrous_wadding(col, mats["hemp_rope"], env_root)
    for f in sorted(set(range(236, 404, 6)) | set(range(1000, m_exit + 24, 3)) | {236, 396, 1002, m_exit, 1054, m_exit + 18}):
        _, bx = C.cannonball_pose(float(f))
        dt_w = max(0.0, (f - m_exit) / float(C.FPS))
        wx = (bx - C.BALL_R_M - C.WADDING_GAP_BALL_M) + (C.carriage_recoil_x(float(f)) if f <= m_exit else -1.55 * dt_w)
        wad.location = (wx, -0.26 * dt_w, C.BORE_Z - 0.55 * dt_w)
        wad.rotation_euler = Euler((8.5 * dt_w, 12.0 * dt_w, 6.0 * dt_w), "XYZ") if f > m_exit else Euler((0.0, 0.0, 0.0), "XYZ")
        wad.keyframe_insert("location", frame=f)
        wad.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(wad, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(wad, [(236, m_exit + 18)], total_frames=C.TOTAL_FRAMES)

    bm_r = bmesh.new()
    bmesh.ops.create_cone(bm_r, cap_ends=True, cap_tris=False, segments=32, radius1=0.058, radius2=0.056, depth=0.145,
                          matrix=Matrix.Translation((0.0725, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    bmesh.ops.create_cone(bm_r, cap_ends=True, cap_tris=False, segments=24, radius1=0.022, radius2=0.021, depth=3.15,
                          matrix=Matrix.Translation((1.70, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    ramrod = BVFX.mesh_obj("Cannon_Ash_Ramrod", bm_r, col, [mats["ramrod_wood"]], parent=hero_root, loc=(2.2, 0.0, C.BORE_Z))
    for f in sorted(set(range(10, 450, 4)) | set(range(232, 241)) | {10, 18, 174, 396, 448}):
        ramrod.location = (C.ramrod_head_x(float(f))[1], 0.0, C.BORE_Z)
        ramrod.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(ramrod, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(ramrod, [(10, 448)], total_frames=C.TOTAL_FRAMES)
    return {"ball": ball, "wadding": wad, "ramrod": ramrod}


def build_hero_charge_and_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    hero_root, env_root = local_roots.get("hero"), local_roots.get("env")
    return {
        **_build_powder_bag_and_grains(col, mats, hero_root),
        **_build_ball_wadding_ramrod(col, mats, hero_root, env_root),
        **BVFX.build_linstock_and_ignition(col, mats, hero_root),
        **BVFX.build_breech_muzzle_and_sonic_vfx(col, mats, hero_root, env_root),
    }
