"""hero_bullet_vfx.py — V4 Real 9mm FMJ, Fine Tapered Embers + Gunsmoke, Torn Copper-Lead Pancake & Curved Arcing Impact Sparks (<= 320 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import armor_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_mach_wake_and_trail_embers(col: Any, mats: dict[str, Any], bullet_obj: Any, bullet_root: Any) -> list[Any]:
    """Sleek Mach wake + wispy gunsmoke + non-spinning conical fine propellant ember streaks."""
    bm = bmesh.new()
    for r0, r1, x0, x1 in ((0.0050, 0.0148, -0.003, -0.112), (0.0064, 0.0210, -0.006, -0.095)):
        n_u, n_v = 16, 32
        rings = []
        for iu in range(n_u + 1):
            u = iu / float(n_u)
            x, rad = C.lerp(x0, x1, u), C.lerp(r0, r1, u ** 0.78)
            rings.append([bm.verts.new((x, rad * math.cos(2 * math.pi * iv / n_v), rad * math.sin(2 * math.pi * iv / n_v))) for iv in range(n_v)])
        for iu in range(n_u):
            ra, rb = rings[iu], rings[iu + 1]
            for iv in range(n_v):
                vn = (iv + 1) % n_v
                f = bm.faces.new((ra[iv], ra[vn], rb[vn], rb[iv]))
                f.material_index, f.smooth = 0, True
    wake = _finish_mesh("Hero_Bullet_Mach_Wake", bm, [mats["mach_wake"]], col, bullet_obj)
    SA.keyframe_visibility(wake, [(1, C.EV["bullet_plate_impact"] - 1)], total_frames=C.TOTAL_FRAMES)

    # Subtle wispy propellant gunsmoke trail behind bullet tail in Shot 1A (f=1..78)
    bm_sm = bmesh.new()
    n_u, n_v = 12, 24
    sm_rings = []
    for iu in range(n_u + 1):
        u = iu / float(n_u)
        x = C.lerp(-0.015, -0.068, u)
        rad = C.lerp(0.0034, 0.0115, u ** 0.70)
        sm_rings.append([bm_sm.verts.new((x, rad * math.cos(2 * math.pi * iv / n_v), rad * math.sin(2 * math.pi * iv / n_v))) for iv in range(n_v)])
    for iu in range(n_u):
        ra, rb = sm_rings[iu], sm_rings[iu + 1]
        for iv in range(n_v):
            vn = (iv + 1) % n_v
            f = bm_sm.faces.new((ra[iv], ra[vn], rb[vn], rb[iv]))
            f.material_index, f.smooth = 0, True
    smoke = _finish_mesh("Hero_Bullet_Gunsmoke", bm_sm, [mats["gunsmoke_wisp"]], col, bullet_obj)
    SA.keyframe_visibility(smoke, [(1, 78)], total_frames=C.TOTAL_FRAMES)

    # Non-spinning translation-only empty tracking bullet_nose_x(f) with rot_x = 0 (ZERO radial spin-smear!)
    ember_anchor = bpy.data.objects.new("Hero_Bullet_Ember_Anchor", None)
    ember_anchor.parent = bullet_root
    ember_anchor.hide_render, ember_anchor.hide_viewport = True, True
    ember_anchor.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    col.objects.link(ember_anchor)
    for f in (1, 18, 36, 54, 78):
        ember_anchor.location = (C.bullet_nose_x(f), 0.0, 0.0)
        ember_anchor.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(ember_anchor, interp="LINEAR", data_paths=("location",))

    # 24 fine needle-tapered propellant embers in conical scatter (`cone_r=1..9mm`, `x0=-17..-62mm`)
    bm_e = bmesh.new()
    uv_l = bm_e.loops.layers.uv.new("UVMap")
    rng = random.Random(36047)
    for _ in range(24):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        x0 = rng.uniform(-0.062, -0.017)
        u_t = (-x0 - 0.017) / 0.045
        cone_r = rng.uniform(0.0010, 0.0020 + 0.0070 * u_t)
        ln = rng.uniform(0.008, 0.017)
        hw = rng.uniform(0.00005, 0.000085)
        cy, cz = cone_r * math.cos(ang), cone_r * math.sin(ang)
        vy, vz = rng.uniform(-0.0006, 0.0006), rng.uniform(-0.0006, 0.0006)
        for dy, dz in ((hw, 0.0), (0.0, hw)):
            v0 = bm_e.verts.new((x0 - ln, cy + vy - dy * 0.14, cz + vz - dz * 0.14))
            v1 = bm_e.verts.new((x0 - ln, cy + vy + dy * 0.14, cz + vz + dz * 0.14))
            v2 = bm_e.verts.new((x0, cy + dy, cz + dz))
            v3 = bm_e.verts.new((x0, cy - dy, cz - dz))
            fc = bm_e.faces.new((v0, v1, v2, v3))
            fc.material_index, fc.smooth = 0, False
            for lp, uvc in zip(fc.loops, ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0))):
                lp[uv_l].uv = uvc
    embers = _finish_mesh("Hero_Bullet_Trail_Embers", bm_e, [mats["trail_ember"]], col, ember_anchor)
    SA.keyframe_visibility(embers, [(1, 78)], total_frames=C.TOTAL_FRAMES)
    return [wake, smoke, embers]


def _build_pancake_copper_petals(col: Any, mats: dict[str, Any], bullet_obj: Any) -> Any:
    """Dark tarnished smashed lead core + 7 slim organic curled copper-jacket strips (`SUBSURF(1)` + `Solidify 0.48mm`)."""
    bm = bmesh.new()
    rng = random.Random(33691)
    res_d = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)["verts"]
    dset = set(res_d)
    for v in res_d:
        ang = math.atan2(v.co.z, v.co.y)
        r_norm = math.hypot(v.co.y, v.co.z)
        ruffle = 1.0 + 0.19 * math.sin(ang * 3.0 + 0.8) + 0.12 * math.cos(ang * 7.0 - 0.5) + 0.06 * math.sin(ang * 11.0)
        dish_back = -0.0028 * (r_norm ** 2)
        v.co = Vector((v.co.x * 0.0018 - 0.0018 + dish_back, v.co.y * 0.0082 * ruffle, v.co.z * 0.0082 * ruffle))
    for f in bm.faces:
        if all(v in dset for v in f.verts):
            f.material_index, f.smooth = 1, True

    # 7 slim irregular torn & curled copper-jacket strips (`curl_x=1.8..3.8mm`)
    base_angles = [0.18, 0.96, 1.92, 2.74, 3.68, 4.55, 5.42]
    for ang0 in base_angles:
        ang0 += rng.uniform(-0.14, 0.14)
        p_len = rng.uniform(0.76, 1.28)
        curl_x = rng.uniform(0.0018, 0.0038)
        w0 = rng.uniform(0.22, 0.40)
        w1 = w0 * rng.uniform(0.32, 0.68)
        skew = rng.uniform(-0.18, 0.18)
        n_u, n_w = 8, 6
        grid = []
        for iu in range(n_u):
            u = iu / float(n_u - 1)
            px = -0.0010 - curl_x * (u ** 1.25)
            pr = 0.0044 + 0.0086 * u * p_len
            h_arc = C.lerp(w0, w1, u)
            row = []
            for iw in range(n_w):
                vw = (iw / float(n_w - 1)) * 2.0 - 1.0
                jag = 1.0 + (0.09 * math.sin(iw * 2.7 + ang0 * 3.0) if iu == n_u - 1 else 0.0)
                ang = ang0 + vw * h_arc + skew * (u * u)
                row.append(bm.verts.new((px, pr * jag * math.cos(ang), pr * jag * math.sin(ang))))
            grid.append(row)
        for iu in range(n_u - 1):
            for iw in range(n_w - 1):
                f = bm.faces.new((grid[iu][iw], grid[iu + 1][iw], grid[iu + 1][iw + 1], grid[iu][iw + 1]))
                f.material_index, f.smooth = 0, True

    petals = _finish_mesh("Hero_Bullet_Pancake_Petals", bm, [mats["copper_petal"], mats["lead_smashed"]], col, bullet_obj)
    sub = petals.modifiers.new("SmoothPetals", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1
    sol = petals.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness, sol.offset = 0.00048, 0.0
    SA.keyframe_visibility(petals, [(C.EV["bullet_plate_impact"] + 2, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for f in sorted(set(list(range(192, 345, 6)) + [192, 194, 240, 290, 336, C.TOTAL_FRAMES])):
        pf = C.bullet_pancake_factor(f)
        sc = C.lerp(0.08, 1.14, pf ** 0.80)
        petals.scale = (sc, sc, sc)
        petals.keyframe_insert("scale", frame=f)
    return petals


def _build_impact_spark_streaks(col: Any, mats: dict[str, Any], plate_root: Any) -> list[Any]:
    """48 varied-length tapered gravity-arcing molten sparks around dent splash zone + tight AgX amber-gold surface flash."""
    rng = random.Random(19273)
    streaks: list[Any] = []
    f_imp = C.EV["bullet_plate_impact"]

    # Tight surface-seated AgX amber-gold impact flash disc directly on steel face (f=192..200, ZERO pale peach blob!)
    bm_fc = bmesh.new()
    bmesh.ops.create_icosphere(bm_fc, subdivisions=3, radius=0.0092)
    for f in bm_fc.faces:
        f.material_index, f.smooth = 0, True
    fcore = _finish_mesh("Hero_Impact_Flash_Core", bm_fc, [mats["impact_flash"]], col, plate_root)
    fcore.location = (-0.0025, 0.0, 0.0)
    SA.keyframe_visibility(fcore, [(f_imp, f_imp + 8)], total_frames=C.TOTAL_FRAMES)
    for fk, sc in ((f_imp, 0.50), (f_imp + 2, 1.10), (f_imp + 4, 0.88), (f_imp + 6, 0.45), (f_imp + 8, 0.12)):
        fcore.scale = (sc * 0.34, sc, sc)
        fcore.keyframe_insert("scale", frame=fk)
    streaks.append(fcore)

    # 48 curved, tapered, organic gravity-drooping molten spark streaks concentrated around dent splash zone!
    cluster_centers = (0.45, 2.25, 3.72, 5.45)
    n_seg = 7
    for i in range(48):
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        az = (cluster_centers[i % len(cluster_centers)] + rng.gauss(0.0, 0.42)) if i < 36 else rng.uniform(0.0, 2.0 * math.pi)
        tier = rng.random()
        if tier > 0.78:
            speed, length, hw = rng.uniform(0.15, 0.23), rng.uniform(0.032, 0.056), rng.uniform(0.00085, 0.0013)
        elif tier > 0.36:
            speed, length, hw = rng.uniform(0.08, 0.15), rng.uniform(0.017, 0.034), rng.uniform(0.00055, 0.00095)
        else:
            speed, length, hw = rng.uniform(0.035, 0.08), rng.uniform(0.008, 0.017), rng.uniform(0.00042, 0.00072)

        back_x = rng.uniform(-0.52, -0.10)
        dir_v = Vector((back_x, math.cos(az), math.sin(az))).normalized()
        side = dir_v.cross(Vector((0.0, 1.0, 0.0)))
        if side.length < 1e-4:
            side = dir_v.cross(Vector((0.0, 0.0, 1.0)))
        side.normalize()
        up_v = dir_v.cross(side).normalized()
        arc_drop = rng.uniform(0.28, 0.48) * length
        curl_lat = rng.uniform(-0.14, 0.14) * length

        for perp in (side, up_v):
            rows = []
            for s in range(n_seg + 1):
                u = s / float(n_seg)
                pt = dir_v * (u * length) + Vector((0.0, 0.0, -arc_drop * (u * u))) + side * (curl_lat * (u * u))
                w = hw * C.lerp(0.12, 1.0, u ** 0.72) * (1.0 - 0.58 * max(0.0, (u - 0.80) / 0.20))
                rows.append((bm.verts.new(pt - perp * w), bm.verts.new(pt + perp * w)))
            for s in range(n_seg):
                ua, ub = s / float(n_seg), (s + 1) / float(n_seg)
                fc = bm.faces.new((rows[s][0], rows[s][1], rows[s + 1][1], rows[s + 1][0]))
                fc.material_index, fc.smooth = 0, False
                for lp, uvc in zip(fc.loops, ((ua, 0.0), (ua, 1.0), (ub, 1.0), (ub, 0.0))):
                    lp[uv_layer].uv = uvc

        sobj = _finish_mesh(f"Hero_Impact_Spark_{i:02d}", bm, [mats["spark_streak"]], col, plate_root)
        f_s = f_imp + rng.choice((0, 0, 0, 1, 2))
        f_end = f_s + rng.randint(14, 42)
        SA.keyframe_visibility(sobj, [(f_s, f_end)], total_frames=C.TOTAL_FRAMES)
        for fk in sorted(set([f_s, f_s + 2, f_s + 4, f_s + 10, f_s + 20, f_end])):
            u = C.clamp((fk - f_s) / max(1.0, float(f_end - f_s)), 0.0, 1.0)
            dist = speed * (u ** 0.62)
            grav = -0.068 * (u * u)
            sobj.location = (dir_v.x * dist - 0.002, dir_v.y * dist, dir_v.z * dist + grav)
            sc = (1.0 - 0.55 * u) * C.smoothstep(0.0, 0.04, u + 0.015)
            sobj.scale = (sc, sc, sc)
            sobj.keyframe_insert("location", frame=fk)
            sobj.keyframe_insert("scale", frame=fk)
        streaks.append(sobj)
    return streaks


def build_hero_bullet_and_vfx(col: Any, mats: dict[str, Any], roots: dict[str, Any]) -> dict[str, Any]:
    """Import real `bullet_9mm_parabellum.glb` (`bullet` ONLY!), dark oxidized lead base, torn pancake & arcing sparks."""
    glb = _EP_ASSETS / C.ASSET_IDS["bullet_glb"]
    if not glb.is_file():
        raise FileNotFoundError(f"Missing required 9mm bullet asset: {glb}")

    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    added = [o for o in bpy.data.objects if o not in pre]
    src = next((o for o in added if o.type == "MESH" and o.name.lower() == "bullet"), None)
    if src is None:
        src = next((o for o in added if o.type == "MESH" and "bullet" in o.name.lower()), None)
    if src is None:
        raise RuntimeError(f"Could not find 'bullet' sub-mesh inside {glb}")

    bm = bmesh.new()
    bm.from_mesh(src.data)
    pts = [src.matrix_world @ v.co for v in bm.verts]
    z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
    rmax = max(math.hypot(p.x, p.y) for p in pts) or 0.0045
    sx, sr = C.BULLET_LEN / max(1e-5, z1 - z0), C.BULLET_RADIUS / rmax
    for v in bm.verts:
        p = src.matrix_world @ v.co
        v.co = Vector(((p.z - z1) * sx, p.x * sr, p.y * sr))
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)

    for v in bm.verts:
        if v.co.x < -C.BULLET_LEN * 0.960 and math.hypot(v.co.y, v.co.z) < 0.78 * C.BULLET_RADIUS:
            v.co.x += 0.0005
    for f in bm.faces:
        c = f.calc_center_median()
        f.material_index = 1 if (c.x < -C.BULLET_LEN * 0.935 and math.hypot(c.y, c.z) < 0.80 * C.BULLET_RADIUS) else 0
        f.smooth = True

    for o in added:
        bpy.data.objects.remove(o, do_unlink=True)

    bullet_obj = _finish_mesh("Hero_Bullet_9mm", bm, [mats["copper_fmj"], mats["lead_base"]], col, roots["bullet"])
    sub = bullet_obj.modifiers.new("SmoothSubdiv", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1

    bullet_obj.shape_key_add(name="Basis", from_mix=False)
    sk = bullet_obj.shape_key_add(name="PancakeFlatten", from_mix=False)
    for v in sk.data:
        u_len = C.clamp((v.co.x + C.BULLET_LEN) / C.BULLET_LEN, 0.0, 1.0)
        ang = math.atan2(v.co.z, v.co.y)
        ruffle = 1.0 + 0.14 * math.sin(ang * 3.0 + 0.5) + 0.09 * math.cos(ang * 7.0)
        rad_mul = C.lerp(1.36, 1.94, u_len ** 0.72) * ruffle
        ny_v, nz_v = v.co.y * rad_mul, v.co.z * rad_mul
        r_new = math.hypot(ny_v, nz_v)
        dish_back = -0.0030 * ((r_new / 0.0095) ** 2)
        v.co.x = -0.0034 * (1.0 - u_len) + dish_back
        v.co.y, v.co.z = ny_v, nz_v

    kf_list = sorted(set(
        list(range(1, 220, 3)) + list(range(220, 350, 6)) + list(range(550, 675, 4))
        + [1, 78, 79, 191, 192, 216, 217, 336, 534, 556, 644, 668, 840, 841, 1060, 1061, C.TOTAL_FRAMES]
    ))
    for f in kf_list:
        loc, rot_deg = C.pancake_world_pose(f)
        bullet_obj.location = loc
        bullet_obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        bullet_obj.keyframe_insert("location", frame=f)
        bullet_obj.keyframe_insert("rotation_euler", frame=f)
        sk.value = C.bullet_pancake_factor(f)
        sk.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(bullet_obj, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(bullet_obj, [(1, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    vn = mats["val_nodes"]
    for f in (1, 191, 192, 194, 196, 198, 200, 260, 336, 410, 520, C.TOTAL_FRAMES):
        vn["bullet_smear"].outputs[0].default_value = C.bullet_pancake_factor(f)
        vn["bullet_smear"].outputs[0].keyframe_insert("default_value", frame=f)
        pg = C.smoothstep(194.0, 230.0, f) * (1.0 - C.smoothstep(350.0, 440.0, f))
        vn["petal_glow"].outputs[0].default_value = pg
        vn["petal_glow"].outputs[0].keyframe_insert("default_value", frame=f)
        fc_i = C.smoothstep(191.5, 193.0, f) * (1.0 - C.smoothstep(195.5, 200.0, f))
        vn["flash_core_int"].outputs[0].default_value = fc_i
        vn["flash_core_int"].outputs[0].keyframe_insert("default_value", frame=f)

    wake_objs = _build_mach_wake_and_trail_embers(col, mats, bullet_obj, roots["bullet"])
    petals = _build_pancake_copper_petals(col, mats, bullet_obj)
    sparks = _build_impact_spark_streaks(col, mats, roots["plate"])
    return {"bullet": bullet_obj, "wake": wake_objs, "petals": petals, "sparks": sparks}
