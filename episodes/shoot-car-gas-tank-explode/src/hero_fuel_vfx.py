"""hero_fuel_vfx.py — 9mm GLB Bullet, Mach-Rim, Impact Sparks, Clear Petrol, Wall-to-Wall Vapor & Cavitation Wake (<= 285 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import random
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import gastank_contract as C  # noqa: E402
import hero_vfx_leak as VL  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _set_bezier(block: Any) -> None:
    ad = getattr(block, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def _build_bullet_and_mach_wake(col: Any, mats: dict[str, Any], b_root: Any, w_root: Any) -> dict[str, Any]:
    """Import real `bullet_9mm_parabellum.glb`, animate spinning flight + non-spinning wake root + Shot 1A Mach-rim."""
    glb = _EP_ASSETS / C.ASSET_IDS["bullet_glb"]
    bm = bmesh.new()
    if glb.is_file():
        pre = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        added = [o for o in bpy.data.objects if o not in pre]
        meshes = [o for o in added if o.type == "MESH"]
        if meshes:
            src = next((o for o in meshes if "bullet" in o.name.lower()), max(meshes, key=lambda o: len(o.data.polygons)))
            bm.from_mesh(src.data)
            mw = src.matrix_world.copy()
            for v in bm.verts:
                v.co = mw @ v.co
            spans = tuple(max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts) for i in range(3))
            long_ax = spans.index(max(spans))
            rot = Matrix.Rotation(-math.pi * 0.5, 4, "Z") if long_ax == 1 else (Matrix.Rotation(math.pi * 0.5, 4, "Y") if long_ax == 2 else Matrix.Identity(4))
            for v in bm.verts:
                v.co = rot @ v.co
            xs = [v.co.x for v in bm.verts]
            mid_x, x_span = 0.5 * (min(xs) + max(xs)), max(xs) - min(xs)
            r_hi = max((math.hypot(v.co.y, v.co.z) for v in bm.verts if v.co.x > mid_x + 0.30 * x_span), default=1.0)
            r_lo = max((math.hypot(v.co.y, v.co.z) for v in bm.verts if v.co.x < mid_x - 0.30 * x_span), default=1.0)
            if r_hi > r_lo:
                flip = Matrix.Rotation(math.pi, 4, "Z")
                for v in bm.verts:
                    v.co = flip @ v.co
            xs, ys, zs = [v.co.x for v in bm.verts], [v.co.y for v in bm.verts], [v.co.z for v in bm.verts]
            cx_max, cy_mid, cz_mid = max(xs), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))
            sx = C.BULLET_LEN / max(1e-6, max(xs) - min(xs))
            sr = C.BULLET_RADIUS / max(1e-6, max(math.hypot(v.co.y - cy_mid, v.co.z - cz_mid) for v in bm.verts))
            for v in bm.verts:
                v.co = Vector(((v.co.x - cx_max) * sx, (v.co.y - cy_mid) * sr, (v.co.z - cz_mid) * sr))
            for f in bm.faces:
                fc = f.calc_center_median()
                f.material_index = 1 if (fc.x < -0.94 * C.BULLET_LEN and math.hypot(fc.y, fc.z) < 0.78 * C.BULLET_RADIUS) else 0
                f.smooth = (f.material_index == 0)
        for o in added:
            bpy.data.objects.remove(o, do_unlink=True)
    else:
        n_s, L, R = 48, C.BULLET_LEN, C.BULLET_RADIUS
        prof = [(-L, 0.0004), (-L, R * 0.88), (-L * 0.55, R), (-L * 0.30, R * 0.85), (-L * 0.12, R * 0.52), (0.0, 0.0004)]
        rings = [[bm.verts.new((xv, math.cos(2 * math.pi * s / n_s) * rv, math.sin(2 * math.pi * s / n_s) * rv)) for s in range(n_s)] for xv, rv in prof]
        for i in range(len(rings) - 1):
            for s in range(n_s):
                bm.faces.new((rings[i][s], rings[i][(s + 1) % n_s], rings[i + 1][(s + 1) % n_s], rings[i + 1][s])).smooth = True

    bullet_obj = _finish("Hero_Bullet_9mm_FMJ", bm, [mats["bullet_copper"], mats["bullet_lead"]], col, b_root)
    kframes = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 6)) + list(range(1, 82, 2)) + list(range(118, 150, 2)) + list(range(618, 764, 3)) + [C.TOTAL_FRAMES]))
    vis_events, prev_vis = [], None
    for fi in kframes:
        pos, spin, vis = C.bullet_pose(float(fi))
        b_root.location, b_root.rotation_euler = pos, (spin, 0.0, 0.0)
        w_root.location, w_root.rotation_euler = pos, (0.0, 0.0, 0.0)
        b_root.keyframe_insert("location", frame=fi)
        b_root.keyframe_insert("rotation_euler", frame=fi)
        w_root.keyframe_insert("location", frame=fi)
        if vis != prev_vis:
            vis_events.append((fi, vis))
            prev_vis = vis
    _set_bezier(b_root)
    _set_bezier(w_root)
    if vis_events:
        SA.keyframe_visibility(bullet_obj, vis_events)

    # Shot 1A ultra-thin POINTED Mach bow-wave cone (razor-sharp apex tangent to bullet nose, ZERO blunt cap!)
    bm_m, n_s, nu = bmesh.new(), 56, 28
    m_rings = []
    for iu in range(nu + 1):
        u = iu / float(nu)
        xv = 0.0004 - u * 0.132
        rv = 0.0001 + 0.056 * (u ** 0.88)
        m_rings.append([bm_m.verts.new((xv, math.cos(2 * math.pi * s / n_s) * rv, math.sin(2 * math.pi * s / n_s) * rv)) for s in range(n_s)])
    for iu in range(nu):
        for s in range(n_s):
            bm_m.faces.new((m_rings[iu][s], m_rings[iu][(s + 1) % n_s], m_rings[iu + 1][(s + 1) % n_s], m_rings[iu + 1][s])).smooth = True
    mach_obj = _finish("Hero_Mach_Rim", bm_m, [mats["mach_rim"]], col, w_root)
    mach_obj.visible_shadow = False
    SA.keyframe_visibility(mach_obj, [(1, False), (6, True), (79, False)])

    # Subtle aerodynamic slipstream wake + 6 fine slipstream streak filaments behind bullet base (Shot 1A)
    bm_w = bmesh.new()
    w_rings = []
    for iu in range(24):
        u = iu / 23.0
        xv = -C.BULLET_LEN - u * 0.155
        rv = C.BULLET_RADIUS * (0.82 + 0.95 * (u ** 0.80)) * (1.0 + 0.09 * math.sin(u * 18.0))
        w_rings.append([bm_w.verts.new((xv, math.cos(2 * math.pi * s / 32) * rv, math.sin(2 * math.pi * s / 32) * rv)) for s in range(32)])
    for iu in range(23):
        for s in range(32):
            bm_w.faces.new((w_rings[iu][s], w_rings[iu][(s + 1) % 32], w_rings[iu + 1][(s + 1) % 32], w_rings[iu + 1][s])).smooth = True
    for k in range(6):
        ang = (2.0 * math.pi * k / 6.0) + 0.3
        r_s = C.BULLET_RADIUS * (1.18 + 0.35 * (k % 2))
        s_rings = []
        for iu in range(14):
            u = iu / 13.0
            xv = -C.BULLET_LEN * 0.45 - u * 0.140
            cy, cz = math.cos(ang + u * 0.3) * (r_s + u * 0.012), math.sin(ang + u * 0.3) * (r_s + u * 0.012)
            rr = 0.00055 * (1.0 - 0.65 * u)
            s_rings.append([bm_w.verts.new((xv, cy + math.cos(2 * math.pi * j / 6) * rr, cz + math.sin(2 * math.pi * j / 6) * rr)) for j in range(6)])
        for iu in range(13):
            for j in range(6):
                bm_w.faces.new((s_rings[iu][j], s_rings[iu][(j + 1) % 6], s_rings[iu + 1][(j + 1) % 6], s_rings[iu + 1][j])).smooth = True
    mwake_obj = _finish("Hero_Muzzle_Wake", bm_w, [mats["muzzle_wake"]], col, w_root)
    mwake_obj.visible_shadow = False
    SA.keyframe_visibility(mwake_obj, [(1, False), (6, True), (79, False)])
    return {"bullet": bullet_obj, "mach_rim": mach_obj, "muzzle_wake": mwake_obj}


def _build_sloshing_gasoline_and_meniscus(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """High-res 64x28 crystal-clear golden-amber petrol volume + smooth continuous meniscus (ZERO floating hump!)."""
    bm, nx, ny = bmesh.new(), 64, 28
    x0, x1 = C.TANK_X0 + 0.011, C.TANK_X1 - 0.011
    y0, y1 = C.TANK_Y0 + 0.012, C.TANK_Y1 - 0.011
    zb, zt = C.FUEL_Z_BOT, C.FUEL_Z_TOP
    top_g, bot_g = [], []
    for iy in range(ny + 1):
        vy = C.lerp(y0, y1, iy / float(ny))
        t_row, b_row = [], []
        for ix in range(nx + 1):
            vx = C.lerp(x0, x1, ix / float(nx))
            dz0 = 0.0014 * math.sin(vx * 18.0 + 0.4) * math.cos(vy * 14.0) + 0.0009 * math.cos(vx * 31.0 - vy * 22.0)
            t_row.append(bm.verts.new((vx, vy, zt + dz0)))
            b_row.append(bm.verts.new((vx, vy, zb)))
        top_g.append(t_row)
        bot_g.append(b_row)
    for iy in range(ny):
        for ix in range(nx):
            f_t = bm.faces.new((top_g[iy][ix], top_g[iy][ix + 1], top_g[iy + 1][ix + 1], top_g[iy + 1][ix]))
            f_t.material_index, f_t.smooth = 1, True
            f_b = bm.faces.new((bot_g[iy][ix], bot_g[iy + 1][ix], bot_g[iy + 1][ix + 1], bot_g[iy][ix + 1]))
            f_b.material_index, f_b.smooth = 0, False
    for ix in range(nx):
        bm.faces.new((bot_g[0][ix], bot_g[0][ix + 1], top_g[0][ix + 1], top_g[0][ix])).smooth = False
        bm.faces.new((bot_g[ny][ix], top_g[ny][ix], top_g[ny][ix + 1], bot_g[ny][ix + 1])).smooth = False
    for iy in range(ny):
        bm.faces.new((bot_g[iy][0], top_g[iy][0], top_g[iy + 1][0], bot_g[iy + 1][0])).smooth = False
        bm.faces.new((bot_g[iy][nx], bot_g[iy + 1][nx], top_g[iy + 1][nx], top_g[iy][nx])).smooth = False

    liq_obj = _finish("Hero_Gasoline_Liquid", bm, [mats["gasoline_liquid"], mats["gasoline_meniscus"]], col, parent)
    liq_obj.shape_key_add(name="Basis", from_mix=False)
    sk_a = liq_obj.shape_key_add(name="Slosh_A", from_mix=False)
    sk_b = liq_obj.shape_key_add(name="Slosh_B", from_mix=False)
    sk_pl = liq_obj.shape_key_add(name="Bullet_Plunge_Swell", from_mix=False)
    for i, v in enumerate(liq_obj.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        if z > zb + 0.05:
            da = 0.0032 * math.sin(x * 15.5 + 0.6) * math.cos(y * 9.0) + 0.0017 * math.cos(x * 27.0 + y * 16.0) + 0.0009 * math.sin(x * 42.0 - y * 24.0)
            db = 0.0030 * math.cos(x * 19.0 - 0.9) * math.sin(y * 11.5) + 0.0016 * math.sin(x * 33.0 - y * 18.0) + 0.0009 * math.cos(x * 46.0 + y * 21.0)
            dp = 0.0022 * math.sin(x * 24.0 - 1.1) * math.cos(y * 14.0) + 0.0010 * math.cos(x * 38.0 + y * 20.0)
            sk_a.data[i].co = Vector((x, y, z + da))
            sk_b.data[i].co = Vector((x, y, z + db))
            sk_pl.data[i].co = Vector((x, y, z + dp))
    for fi in range(1, C.TOTAL_FRAMES + 1, 8):
        t = fi / float(C.FPS)
        sk_a.value = 0.55 * (0.5 + 0.5 * math.sin(t * 2.8))
        sk_b.value = 0.55 * (0.5 + 0.5 * math.cos(t * 2.1 + 1.1))
        sk_pl.value = C.smoothstep(640.0, 695.0, fi) * (1.0 - C.smoothstep(735.0, 775.0, fi))
        sk_a.keyframe_insert("value", frame=fi)
        sk_b.keyframe_insert("value", frame=fi)
        sk_pl.keyframe_insert("value", frame=fi)
    _set_bezier(liq_obj.data.shape_keys)
    return {"liquid": liq_obj}


def _build_wall_to_wall_vapor_and_cavitation(col: Any, mats: dict[str, Any], tank_root: Any, w_root: Any) -> list[Any]:
    """7 organic noise-feathered hydrocarbon vapor sheets + sharp fluted cavitation cone + 85 vortex micro-bubbles."""
    objs: list[Any] = []
    y_layers = (-0.165, -0.115, -0.065, -0.015, 0.038, 0.090, 0.140)
    x0, x1 = C.TANK_X0 + 0.010, C.TANK_X1 - 0.010
    z0, z1 = C.FUEL_Z_TOP - 0.015, C.VAPOR_Z_TOP  # Extend below meniscus so noise-feathered bottom NEVER clips!
    nx, nz = 40, 16
    for li, yl in enumerate(y_layers):
        bm = bmesh.new()
        ph = li * 1.15
        grid = []
        for iz in range(nz + 1):
            vz_n = iz / float(nz)
            vz = C.lerp(z0, z1, vz_n)
            row = []
            for ix in range(nx + 1):
                vx = C.lerp(x0, x1, ix / float(nx))
                dy = 0.015 * math.sin(vx * 11.5 + ph) * math.cos(vz_n * math.pi + ph * 0.5)
                dz = 0.006 * math.sin(vx * 15.0 - ph) * math.sin(vz_n * math.pi)
                row.append(bm.verts.new((vx, C.clamp(yl + dy, C.TANK_Y0 + 0.014, C.TANK_Y1 - 0.014), C.clamp(vz + dz, z0, z1))))
            grid.append(row)
        for iz in range(nz):
            for ix in range(nx):
                bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix])).smooth = True
        v_obj = _finish(f"Hero_Vapor_Sheet_{li}", bm, [mats["vapor_shimmer"]], col, tank_root)
        v_obj.visible_shadow = False
        # Gentle wave-disturbed swirl motion during f=640..750 so vapor stays visibly alive in 0695!
        v_obj.shape_key_add(name="Basis", from_mix=False)
        sk_sw = v_obj.shape_key_add(name="Wave_Disturb", from_mix=False)
        for idx, v in enumerate(v_obj.data.vertices):
            sk_sw.data[idx].co = Vector((v.co.x + 0.008 * math.sin(v.co.z * 40.0 + ph), v.co.y, v.co.z + 0.008 * math.sin(v.co.x * 12.0 - ph)))
        for fi in (320, 540, 640, 695, 760):
            sk_sw.value = 0.35 + 0.65 * C.smoothstep(635.0, 695.0, fi)
            sk_sw.keyframe_insert("value", frame=fi)
        _set_bezier(v_obj.data.shape_keys)
        SA.keyframe_visibility(v_obj, [(1, False), (C.EV["cutaway_open_start"] + 10, True), (C.EV["cutaway_close_end"] - 8, False)])
        objs.append(v_obj)

    # Turbulent organically displaced fluted cavitation cone directly off bullet base (grows cleanly from entry hole!)
    bm_c, nu, ns = bmesh.new(), 64, 48
    c_rings = []
    for iu in range(nu + 1):
        u = iu / float(nu)
        xv = -C.BULLET_LEN + 0.001 - u * 0.295
        u_env = min(1.0, u * 3.8)
        base_r = C.BULLET_RADIUS * (1.02 + 1.90 * (u ** 0.72)) * (1.0 - 0.38 * (u ** 2.3))
        ring = []
        for s in range(ns):
            ang = 2.0 * math.pi * s / float(ns)
            flute = (
                1.0
                + 0.20 * u_env * math.sin(ang * 3.0 + u * 26.0)
                + 0.14 * u_env * math.cos(ang * 5.0 - u * 38.0)
                + 0.09 * u_env * math.sin(ang * 8.0 + u * 54.0)
            )
            ry = math.cos(ang) * base_r * flute
            rz = math.sin(ang) * base_r * flute + 0.009 * (u ** 1.45)
            ring.append(bm_c.verts.new((xv, ry, rz)))
        c_rings.append(ring)
    for iu in range(nu):
        for s in range(ns):
            bm_c.faces.new((c_rings[iu][s], c_rings[iu][(s + 1) % ns], c_rings[iu + 1][(s + 1) % ns], c_rings[iu + 1][s])).smooth = True
    c_obj = _finish("Hero_Cavitation_Wake", bm_c, [mats["cavitation_wake"]], col, w_root)
    c_obj.visible_shadow = False
    SA.keyframe_visibility(c_obj, [(1, False), (620, True), (758, False)])
    objs.append(c_obj)

    # 220 denser sparkling silvery-white/champagne refractive micro-bubbles trailing back toward the left entry hole!
    rng, bm_b = random.Random(31099), bmesh.new()
    for i in range(220):
        u = (rng.random() ** 0.78) if i < 120 else (0.12 + 0.88 * rng.random())
        xv = -C.BULLET_LEN - 0.002 - u * 0.340
        cone_r = C.BULLET_RADIUS * (1.04 + 2.05 * (u ** 0.74))
        fil_ang = (i % 4) * (0.5 * math.pi) + u * 11.5 + rng.uniform(-0.62, 0.62)
        rr = cone_r * (rng.uniform(0.32, 1.08) if i < 120 else rng.uniform(0.20, 1.38))
        by = math.cos(fil_ang) * rr
        bz = math.sin(fil_ang) * rr + 0.013 * (u ** 1.35) + rng.uniform(-0.003, 0.005)
        rad = rng.uniform(0.00055, 0.0017) if rng.random() < 0.66 else rng.uniform(0.0017, 0.0028)
        bv = bmesh.ops.create_uvsphere(bm_b, u_segments=12, v_segments=8, radius=rad)["verts"]
        for v in bv:
            v.co += Vector((xv, by, bz))
    for f in bm_b.faces:
        f.smooth = True
    bub_obj = _finish("Hero_Cavitation_MicroBubbles", bm_b, [mats["cavitation_bubble"]], col, w_root)
    bub_obj.visible_shadow = False
    SA.keyframe_visibility(bub_obj, [(1, False), (620, True), (758, False)])
    # Clamp cavitation wake & bubble trail inside left tank wall as bullet penetrates & advances across tank!
    for fi in range(620, 761, 5):
        bx = C.bullet_pose(float(fi))[0][0]
        avail = max(0.015, bx - (C.TANK_X0 + 0.016) - C.BULLET_LEN)
        c_obj.scale = (C.clamp(avail / 0.295, 0.04, 1.0), 1.0, 1.0)
        bub_obj.scale = (C.clamp(avail / 0.340, 0.04, 1.0), 1.0, 1.0)
        c_obj.keyframe_insert("scale", frame=fi)
        bub_obj.keyframe_insert("scale", frame=fi)
    _set_bezier(c_obj)
    _set_bezier(bub_obj)
    objs.append(bub_obj)
    return objs


def build_hero_fuel_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble hero 9mm bullet, pointed Mach-rim, 50-streak sparks, clear petrol, vapor, cavitation & leak."""
    b_info = _build_bullet_and_mach_wake(col, mats, local_roots["bullet"], local_roots["wake"])
    sparks = VL.build_impact_sparks_and_chips(col, mats, local_roots["tank"])
    liq = _build_sloshing_gasoline_and_meniscus(col, mats, local_roots["tank"])
    vap = _build_wall_to_wall_vapor_and_cavitation(col, mats, local_roots["tank"], local_roots["wake"])
    leak = VL.build_leak_stream_and_wet_puddle(col, mats, local_roots["puddle"])
    return {**b_info, "sparks": sparks, **liq, "vapor_and_cavitation": vap, **leak}
