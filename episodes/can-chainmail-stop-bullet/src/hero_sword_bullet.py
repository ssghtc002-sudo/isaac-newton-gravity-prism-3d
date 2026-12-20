"""hero_sword_bullet.py — Forged Medieval Broadsword, Matte Charcoal Glock, Rifled/Mushroomed 9mm Bullet & VFX Wiring (<= 290 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import chainmail_contract as C  # noqa: E402
import hero_ballistics_vfx as HBV  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, recalc_normals: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_fullered_broadsword(col: Any, mats: dict[str, Any], sword_root: Any) -> Any:
    """Forged medieval arming sword: origin at crossguard, broad diamond bevel & dark fuller facing -Y, cutting edge on +X."""
    bm, n_len, rings = bmesh.new(), 28, []
    for i in range(n_len):
        u = i / (n_len - 1)
        z = u * 0.34
        if u < 0.80:
            w, t, ful = C.lerp(0.024, 0.015, u / 0.80), C.lerp(0.0052, 0.0028, u / 0.80), 0.0024 * (1.0 - C.smoothstep(0.58, 0.72, u))
        else:
            p = (u - 0.80) / 0.20
            w, t, ful = max(0.0004, 0.015 * (1.0 - p * p)), max(0.0003, 0.0028 * (1.0 - p)), 0.0
        pts = (
            (w, 0.0), (w * 0.54, t * 0.54), (w * 0.24, t), (0.0, t - ful),
            (-w * 0.24, t), (-w * 0.54, t * 0.54), (-w, 0.0), (-w * 0.54, -t * 0.54),
            (-w * 0.24, -t), (0.0, -(t - ful)), (w * 0.24, -t), (w * 0.54, -t * 0.54),
        )
        rings.append([bm.verts.new((px, py, z)) for px, py in pts])

    fuller_segs = {2, 3, 8, 9}
    for i in range(n_len - 1):
        r0, r1, in_ful_z = rings[i], rings[i + 1], (i / (n_len - 1)) < 0.68
        for s in range(len(r0)):
            f = bm.faces.new((r0[s], r0[(s + 1) % len(r0)], r1[(s + 1) % len(r0)], r1[s]))
            in_ful = in_ful_z and (s in fuller_segs)
            f.material_index, f.smooth = (1 if in_ful else 0), in_ful
    bm.faces.new(list(reversed(rings[0]))).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0

    # Tapered forged-steel crossguard along +/-X with curved quillons
    n_qg, q_rings = 15, []
    for k in range(n_qg):
        q = (k / (n_qg - 1)) * 2.0 - 1.0
        x, az = q * 0.074, -0.005 + 0.011 * (q * q)
        hy, hz = C.lerp(0.0105, 0.0065, abs(q)), C.lerp(0.0098, 0.0056, abs(q))
        q_rings.append([bm.verts.new((x, dy, az + dz)) for dy, dz in (
            (hy, hz * 0.5), (hy * 0.55, hz), (-hy * 0.55, hz), (-hy, hz * 0.5),
            (-hy, -hz * 0.5), (-hy * 0.55, -hz), (hy * 0.55, -hz), (hy, -hz * 0.5),
        )])
    for k in range(n_qg - 1):
        r0, r1 = q_rings[k], q_rings[k + 1]
        for s in range(len(r0)):
            f = bm.faces.new((r0[s], r0[(s + 1) % len(r0)], r1[(s + 1) % len(r0)], r1[s]))
            f.material_index, f.smooth = 2, True
    for cap in (list(reversed(q_rings[0])), q_rings[-1]):
        fc = bm.faces.new(cap)
        fc.material_index, fc.smooth = 2, False

    # Sculpted cord-ribbed stitched dark espresso leather grip (z = -0.012..-0.125m)
    n_gl, n_gs, g_rings = 22, 18, []
    for k in range(n_gl):
        u = k / (n_gl - 1)
        z = -0.012 - u * 0.114
        wm = (1.0 + 0.15 * math.exp(-(((u - 0.48) / 0.08) ** 2))) * (1.0 + 0.025 * math.sin(u * 26.0 * math.pi))
        rx, ry = C.lerp(0.016, 0.013, u) * wm, C.lerp(0.0115, 0.0095, u) * wm
        g_rings.append([bm.verts.new((rx * math.cos(2.0 * math.pi * s / n_gs), ry * math.sin(2.0 * math.pi * s / n_gs), z)) for s in range(n_gs)])
    for k in range(n_gl - 1):
        r0, r1 = g_rings[k], g_rings[k + 1]
        for s in range(n_gs):
            f = bm.faces.new((r0[s], r1[s], r1[(s + 1) % n_gs], r0[(s + 1) % n_gs]))
            f.material_index, f.smooth = 3, True
    bm.faces.new(list(reversed(g_rings[0]))).material_index = 3
    bm.faces.new(g_rings[-1]).material_index = 3

    # Chamfered forged-steel wheel pommel at z = -0.142m
    p_res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.022, radius2=0.022, depth=0.018)
    p_vset = set(p_res["verts"])
    for v in p_res["verts"]:
        v.co = Vector((v.co.x, v.co.z, v.co.y - 0.142))
    pb = bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(v in p_vset for v in e.verts)], offset=0.0032, segments=2, affect="EDGES", clamp_overlap=True)
    p_vset.update(pb.get("verts", ()))
    for f in bm.faces:
        if all(v in p_vset for v in f.verts):
            f.material_index, f.smooth = 2, True

    sword = _finish_mesh("Hero_Fullered_Broadsword", bm, [mats["sword_blade"], mats["sword_fuller"], mats["sword_guard"], mats["leather_grip"]], col, sword_root)
    SA.keyframe_visibility(sword, windows=[(105, 405)], total_frames=C.TOTAL_FRAMES)
    for f in sorted(set(list(range(105, 406, 3)) + [105, 135, 212, 228, 265, 295, 340, 385, 405])):
        _, loc, rot_deg = C.sword_pose_at(f)
        sword.location, sword.rotation_euler = loc, Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        sword.keyframe_insert("location", frame=f)
        sword.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(sword, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler"))
    return sword


def _import_glock_pistol(col: Any, mats: dict[str, Any], pistol_root: Any) -> list[Any]:
    """Import `pistol_glock_9mm.glb`, purge all GLB mats, and force-override 100% of polygons to Tenifer slide & VDI-30 charcoal."""
    glb = _EP_ASSETS / C.ASSET_IDS["pistol_glb"]
    if not glb.is_file():
        raise FileNotFoundError(f"Missing required pistol asset: {glb}")
    pre_objs, pre_mats = set(bpy.data.objects), set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    added = [o for o in bpy.data.objects if o not in pre_objs]
    meshes = [o for o in added if o.type == "MESH" and len(o.data.polygons) > 12]
    src = max(meshes, key=lambda o: len(o.data.polygons))

    bm = bmesh.new()
    bm.from_mesh(src.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    rot = Euler(tuple(math.radians(a) for a in C.PISTOL_ALIGN_EULER_DEG), "XYZ").to_matrix().to_4x4()
    mw = Matrix.Scale(C.PISTOL_SCALE, 4) @ rot @ src.matrix_world
    pts = [mw @ v.co for v in bm.verts]
    x_max = max(p.x for p in pts)
    y_mid = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
    z_top = max(p.z for p in pts)
    xf = Matrix.Translation(Vector((C.PISTOL_MUZZLE_X - x_max, -y_mid, 0.018 - z_top))) @ mw
    for v in bm.verts:
        v.co = xf @ v.co

    # Classify EVERY Glock island: lower receiver/grip/trigger/mag -> Mat_CM_Pistol_Poly (1); slide/barrel/sights -> Tenifer (0)
    bm.faces.ensure_lookup_table()
    vis: set[int] = set()
    for f in bm.faces:
        if f.index in vis:
            continue
        stack, isl = [f], []
        vis.add(f.index)
        while stack:
            cf = stack.pop()
            isl.append(cf)
            for e in cf.edges:
                for nf in e.link_faces:
                    if nf.index not in vis:
                        vis.add(nf.index)
                        stack.append(nf)
        iz0 = min(v.co.z for fc in isl for v in fc.verts)
        ix0 = min(v.co.x for fc in isl for v in fc.verts)
        ix1 = max(v.co.x for fc in isl for v in fc.verts)
        is_sight = (iz0 > 0.010) and (ix1 < -0.30 or ix0 > -0.17)
        mat_idx = 1 if (iz0 < -0.0225 and not is_sight) else 0
        bmesh.ops.recalc_face_normals(bm, faces=isl)
        for fc in isl:
            fc.material_index = mat_idx
            fc.smooth = True

    sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(34.0)]
    if sharp:
        bmesh.ops.split_edges(bm, edges=sharp)
    for o in added:
        bpy.data.objects.remove(o, do_unlink=True)
    for m_new in list(bpy.data.materials):
        if m_new not in pre_mats:
            bpy.data.materials.remove(m_new, do_unlink=True)

    pistol = _finish_mesh("Hero_Pistol_Glock9mm", bm, [mats["pistol_slide"], mats["pistol_poly"]], col, pistol_root, recalc_normals=False)
    for attr in list(pistol.data.color_attributes):
        pistol.data.color_attributes.remove(attr)
    SA.keyframe_visibility(pistol, windows=[(535, 606)], total_frames=C.TOTAL_FRAMES)
    for f in (535, 550, 552, 556, 566, 580, 588, 606):
        recoil = C.smoothstep(551.0, 556.0, f) * (1.0 - C.smoothstep(562.0, 594.0, f))
        pistol.location = (-0.012 * recoil, 0.0, 0.005 * recoil)
        pistol.rotation_euler = Euler((0.0, math.radians(-7.5 * recoil), 0.0), "XYZ")
        pistol.keyframe_insert("location", frame=f)
        pistol.keyframe_insert("rotation_euler", frame=f)

    plume_objs = HBV.build_muzzle_plume_system(col, mats, pistol_root)
    return [pistol, *plume_objs]


def _build_mushroom_petals(col: Any, mats: dict[str, Any], bullet_obj: Any) -> Any:
    """Sculpt 5 bold curled-back copper jacket petals (~22mm OD) flaring around a satin dark-grey mushroomed lead core."""
    bm = bmesh.new()
    # Broad flattened satin dark-grey mushroomed lead nose core (material_index = 1 -> Mat_CM_Lead_Mushroom)
    res_c = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)["verts"]
    cset = set(res_c)
    for v in res_c:
        v.co = Vector((v.co.x * 0.0046 - 0.0012, v.co.y * 0.0086, v.co.z * 0.0086))
    for f in bm.faces:
        if all(v in cset for v in f.verts):
            f.material_index, f.smooth = 1, True

    # 5 bold curled-back peeled gleaming copper jacket petals flaring cleanly to ~22mm OD with hooked tips!
    for p_i in range(5):
        base_ang = p_i * (2.0 * math.pi / 5.0) + math.radians(18.0)
        n_u, n_w = 12, 8
        grid: list[list[Any]] = []
        for iu in range(n_u):
            u = iu / (n_u - 1)
            px = 0.0004 - 0.0112 * (u ** 1.05) + 0.0018 * (u ** 3.0)
            pr = 0.0056 + 0.0072 * math.sin(u * math.pi * 0.74) + 0.0022 * u
            half_arc = C.lerp(0.52, 0.28, u)
            row = []
            for iw in range(n_w):
                vw = (iw / (n_w - 1)) * 2.0 - 1.0
                ang = base_ang + vw * half_arc
                r_off = pr + 0.0009 * (1.0 - vw * vw)
                row.append(bm.verts.new((px, r_off * math.cos(ang), r_off * math.sin(ang))))
            grid.append(row)
        for iu in range(n_u - 1):
            for iw in range(n_w - 1):
                f = bm.faces.new((grid[iu][iw], grid[iu + 1][iw], grid[iu + 1][iw + 1], grid[iu][iw + 1]))
                f.material_index, f.smooth = 0, True

    petals = _finish_mesh("Hero_Bullet_Mushroom_Petals", bm, [mats["copper_fmj"], mats["lead_mushroom"]], col, bullet_obj)
    sol = petals.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0014, 0.0
    # Show full 5-petal gel mushroom ONLY after gel entry (f>=855) so 0772 shows authentic gouged ogive nose!
    SA.keyframe_visibility(petals, windows=[(855, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for f, sc in ((855, 0.20), (885, 0.78), (930, 1.18), (995, 1.38), (C.TOTAL_FRAMES, 1.38)):
        petals.scale = (sc, sc, sc)
        petals.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(petals, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))
    return petals


def _import_bullet_9mm(col: Any, mats: dict[str, Any], bullet_root: Any) -> tuple[Any, Any, Any]:
    """Import real copper 9mm ogive, add oxidized lead base, sharp asymmetric steel-wire scrape gouges & 5-petal mushroom."""
    glb = _EP_ASSETS / C.ASSET_IDS["bullet_glb"]
    if not glb.is_file():
        raise FileNotFoundError(f"Missing required bullet asset: {glb}")
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    added = [o for o in bpy.data.objects if o not in pre]
    meshes = [o for o in added if o.type == "MESH"]
    src = next((o for o in meshes if "bullet" in o.name.lower()), None)
    if src is None:
        raise RuntimeError(f"No `bullet` projectile sub-mesh found in {glb}: {[m.name for m in meshes]}")

    bm = bmesh.new()
    bm.from_mesh(src.data)
    pts = [src.matrix_world @ v.co for v in bm.verts]
    z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
    r_max = max(1e-5, max(math.hypot(p.x, p.y) for p in pts))
    sx, sr = C.BULLET_LEN / max(1e-5, z1 - z0), C.BULLET_RADIUS / r_max
    for v in bm.verts:
        p = src.matrix_world @ v.co
        v.co = Vector(((p.z - z1) * sx, p.x * sr, p.y * sr))
    for f in bm.faces:
        c = f.calc_center_median()
        is_base = (c.x < -C.BULLET_LEN * 0.94 and math.hypot(c.y, c.z) < 0.78 * C.BULLET_RADIUS)
        f.material_index, f.smooth = (1 if is_base else 0), (not is_base)
    for o in added:
        bpy.data.objects.remove(o, do_unlink=True)

    bullet = _finish_mesh("Hero_Bullet_9mm", bm, [mats["copper_fmj"], mats["lead_core"]], col, bullet_root)
    sub = bullet.modifiers.new("SmoothSubdiv", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1

    # Deep asymmetric longitudinal steel-wire scrape gouges + canted nose flattening unmistakable at f>=740 (0 at 0036/0588!)
    bullet.shape_key_add(name="Basis")
    sk = bullet.shape_key_add(name="Mushroom")
    gouge_angs = (0.35, 1.92, 3.65, 5.10)
    for idx_v, v in enumerate(bullet.data.vertices):
        u_nose = C.smoothstep(-C.BULLET_LEN * 0.72, 0.0, v.co.x)
        ang = math.atan2(v.co.z, v.co.y)
        gouge = 0.0
        for ga in gouge_angs:
            da = math.atan2(math.sin(ang - ga), math.cos(ang - ga))
            gouge += -0.32 * math.exp(-((da / 0.22) ** 2)) + 0.14 * math.exp(-(((abs(da) - 0.30) / 0.13) ** 2))
        dx = -0.0044 * (u_nose ** 1.10) * (0.85 + 0.38 * math.cos(ang - 0.55) + 0.22 * math.sin(2.0 * ang + 1.1))
        r_asym = 1.0 + (0.20 + 0.16 * math.sin(3.0 * ang + 0.4) + 0.10 * math.cos(5.0 * ang - 1.2)) * (u_nose ** 1.25) + gouge * u_nose
        sk.data[idx_v].co = Vector((v.co.x + dx, v.co.y * r_asym, v.co.z * r_asym))
    for f, val in ((1, 0.0), (584, 0.0), (695, 0.34), (772, 0.94), (870, 1.0), (C.TOTAL_FRAMES, 1.0)):
        sk.value = val
        sk.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(bullet.data.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")

    SA.keyframe_visibility(bullet, windows=[(1, 78), (552, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    kframes = sorted(set(list(range(1, 79, 3)) + list(range(552, C.TOTAL_FRAMES + 1, 3)) + [
        1, 36, 78, 552, 566, 588, 606, 695, 740, 772, 852, 870, 890, 960, 995, C.TOTAL_FRAMES,
    ]))
    for f in kframes:
        bullet.location = (C.bullet_nose_x(f), 0.0, 0.0)
        bullet.rotation_euler = Euler((C.bullet_spin_rad(f), 0.0, 0.0), "XYZ")
        bullet.keyframe_insert("location", frame=f)
        bullet.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(bullet, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler"))

    petals = _build_mushroom_petals(col, mats, bullet)
    shock = HBV.build_bullet_shock_wake(col, mats["shock_wake"], bullet)
    return bullet, petals, shock


def build_hero_sword_and_bullet(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble forged medieval broadsword, tactical Glock + amber muzzle flash, scraped 9mm & anchored/varied sparks."""
    sword = _build_fullered_broadsword(col, mats, local_roots["sword"])
    pistol_objs = _import_glock_pistol(col, mats, local_roots["pistol"])
    bullet, petals, shock = _import_bullet_9mm(col, mats, local_roots["bullet"])
    # Blade strike sparks strictly anchored on camera-facing blade-to-mail contact edge (ZERO sparks on gorget!)
    blade_sparks = HBV.build_tapered_spark_burst(
        "Hero_Blade_Spark", (-0.018, -0.068, 0.032), C.EV["blade_strike"], 286, 32, 0.145, 20261,
        col, mats["spark_amber"], local_roots["env"], z_bounds=(-0.04, 0.095),
    )
    slam_sparks = HBV.build_tapered_spark_burst(
        "Hero_Slam_Spark", (-0.004, 0.0, 0.0), 579, 608, 20, 0.105, 20263, col, mats["spark_amber"], local_roots["bullet"],
    )
    rivet_sparks = HBV.build_tapered_spark_burst(
        "Hero_Rivet_Spark", (-0.001, 0.003, 0.002), 740, 816, 26, 0.066, 20262,
        col, mats["spark_amber"], local_roots["bullet"], multi_cone=True, short_flecks=10,
    )
    return {
        "sword": sword, "pistol": pistol_objs, "bullet": bullet, "mushroom_petals": petals, "shock_wake": shock,
        "blade_sparks": blade_sparks, "slam_sparks": slam_sparks, "rivet_sparks": rivet_sparks,
    }
