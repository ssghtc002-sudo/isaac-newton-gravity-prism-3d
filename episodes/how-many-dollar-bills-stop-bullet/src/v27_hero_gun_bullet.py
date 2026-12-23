"""v27_hero_gun_bullet.py — V29 Free-Floating Glock 17, Brass-Past-Lens VFX & Ribbed Mushrooming 1.38x Hero Bullet (<= 340 lines)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR = _EP_SRC.parent / "assets"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import v27_contract as C  # noqa: E402

# Proven native GLB bore calibration (`pistol_glock_9mm.glb` -> Box.001, 24006 verts)
_GLB_Y_MUZZLE, _GLB_X_BORE, _GLB_Z_BORE = -0.2159, 0.06315, 0.01775
_PISTOL_SCALE = (C.GUN_X1 - C.GUN_X0) / 0.2900
_PIVOT_WORLD = Vector(C.GUN_PIVOT_WORLD)
_MUZZLE_LOCAL = Vector((C.GUN_MUZZLE_X, C.Y_AXIS, C.Z_AXIS)) - _PIVOT_WORLD
_BARREL_PIVOT_LOCAL, _TRIG_HINGE_LOCAL, _EJECT_PORT_LOCAL = Vector((-0.020, 0.0, 0.048)), Vector((-0.014, 0.0, 0.025)), Vector((-0.004, -0.0095, 0.056))


def _finish_mesh(name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any = None) -> bpy.types.Object:
    """Blender 5.3 safe mesh creator: append materials BEFORE `bm.to_mesh()`."""
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        if m is not None: me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj)
    return obj


def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for attr, val in vals.items():
        setattr(obj, attr, val); obj.keyframe_insert(attr, frame=fr)


def _bind_mat_local(mat: Any, target_obj: Any) -> None:
    if mat and target_obj and getattr(mat, "use_nodes", False) and mat.node_tree:
        for n in mat.node_tree.nodes:
            if n.type == "TEX_COORD": n.object = target_obj


def _to_pivot_co(v_co: Vector) -> Vector:
    return Vector((-(float(v_co.y) - _GLB_Y_MUZZLE) * _PISTOL_SCALE, +(float(v_co.z) - _GLB_Z_BORE) * _PISTOL_SCALE, +(float(v_co.x) - _GLB_X_BORE) * _PISTOL_SCALE)) + _MUZZLE_LOCAL


def _make_lathe(name: str, rings_pts: list[list[tuple[float, float, float]]], mat: Any, col: Any, parent: Any, closed_u: bool = False) -> bpy.types.Object:
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    nu, nv = len(rings_pts) if closed_u else len(rings_pts) - 1, len(rings_pts[0])
    rings = [[bm.verts.new(p) for p in row] for row in rings_pts]
    for iu in range(nu):
        iun, u0, u1 = (iu + 1) % len(rings_pts), iu / float(nu), (iu + 1) / float(nu)
        for iv in range(nv):
            ivn = (iv + 1) % nv
            f = bm.faces.new((rings[iu][iv], rings[iu][ivn], rings[iun][ivn], rings[iun][iv]))
            f.smooth = True
            for lp, uv in zip(f.loops, ((u0, iv / nv), (u0, (iv + 1) / nv), (u1, (iv + 1) / nv), (u1, iv / nv))):
                lp[uv_l].uv = uv
    return _finish_mesh(name, bm, [mat], col, parent)


def _classify_glock_islands(src_mesh: Any) -> dict[str, set[int]]:
    """Split Glock `Box.001` connected vertex islands into frame, slide, barrel & trigger."""
    bm = bmesh.new(); bm.from_mesh(src_mesh); bm.verts.ensure_lookup_table()
    visited, groups = set(), {"frame": set(), "slide": set(), "barrel": set(), "trigger": set()}
    for v in bm.verts:
        if v.index in visited: continue
        stack, comp = [v], []; visited.add(v.index)
        while stack:
            cur = stack.pop(); comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited: visited.add(ov.index); stack.append(ov)
        xs, ys, zs = [c.co.x for c in comp], [c.co.y for c in comp], [c.co.z for c in comp]
        is_bar = max(math.hypot(c.co.x - _GLB_X_BORE, c.co.z - _GLB_Z_BORE) for c in comp) < 0.0115 and min(ys) < -0.10
        is_sld = (min(xs) >= 0.0452 or (max(xs) >= 0.055 and max(ys) <= -0.205)) and not is_bar
        is_lip = min(xs) >= 0.010 and max(xs) <= 0.013 and min(ys) >= -0.047
        is_trg = not is_sld and not is_bar and not is_lip and (-0.012 <= min(xs) and max(xs) <= 0.032 and -0.078 <= min(ys) and max(ys) <= -0.041 and 0.0130 <= min(zs) and max(zs) <= 0.0220)
        groups["barrel" if is_bar else ("slide" if is_sld else ("trigger" if is_trg else "frame"))].update(c.index for c in comp)
    bm.free()
    return groups


def _build_glock_17(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build free-floating 4-part animated Glock 17 Gen 5 + flush slide-engraved GOYAL S MO (`GUN_VIS_WINDOWS`)."""
    gun_root = bpy.data.objects.new("Hero_V27_GunRoot", None)
    gun_root.empty_display_type, gun_root.empty_display_size, gun_root.location = "PLAIN_AXES", 0.025, _PIVOT_WORLD.copy()
    col.objects.link(gun_root)

    glb, parts = _ASSETS_DIR / C.ASSET_IDS["pistol_glb"], {"frame": None, "slide": None, "barrel": None, "trigger": None}
    if glb.is_file():
        pre = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(glb))
        added = [o for o in bpy.data.objects if o not in pre]
        src = next((o for o in added if o.type == "MESH" and o.name != "Cube"), None)
        if src is not None:
            groups = _classify_glock_islands(src.data)
            for key, name, mat, piv_off in (
                ("frame", "Hero_V27_GlockFrame", mats["pistol_frame"], Vector((0.0, 0.0, 0.0))),
                ("slide", "Hero_V27_GlockSlide", mats["pistol_slide"], Vector((0.0, 0.0, 0.0))),
                ("barrel", "Hero_V27_GlockBarrel", mats["pistol_barrel"], _BARREL_PIVOT_LOCAL),
                ("trigger", "Hero_V27_GlockTrigger", mats["pistol_frame"], _TRIG_HINGE_LOCAL),
            ):
                keep, bm_p = groups[key], bmesh.new()
                bm_p.from_mesh(src.data); bm_p.verts.ensure_lookup_table()
                del_fs = [f for f in bm_p.faces if f.verts[0].index not in keep]
                if del_fs: bmesh.ops.delete(bm_p, geom=del_fs, context="FACES_ONLY")
                loose = [v for v in bm_p.verts if not v.link_faces]
                if loose: bmesh.ops.delete(bm_p, geom=loose, context="VERTS")
                for v in bm_p.verts: v.co = _to_pivot_co(src.matrix_world @ v.co) - piv_off
                bmesh.ops.reverse_faces(bm_p, faces=list(bm_p.faces))
                for f in bm_p.faces: f.smooth = True
                obj = _finish_mesh(name, bm_p, [mat], col, gun_root)
                obj.location = piv_off.copy(); parts[key] = obj
        for o in added:
            if o and o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)

    brand = None
    if parts["slide"] is not None:
        fc = bpy.data.curves.new("Brand_V27_GoyalSMo_Curve", type="FONT")
        fc.body, fc.align_x, fc.align_y, fc.resolution_u = C.BRAND_TEXT, "CENTER", "CENTER", 10
        fc.size, fc.extrude, fc.bevel_depth, fc.space_character, fc.space_word = 0.0062, 0.00014, 0.0, 1.22, 1.35
        brand = bpy.data.objects.new("Brand_V27_GoyalSMo", fc)
        bx_s, bz_s, slide_y = 0.0060, 0.0475, -0.00929
        hit, h_loc, _hn, _fi = parts["slide"].ray_cast(Vector((bx_s, -0.050, bz_s)), Vector((0.0, 1.0, 0.0)))
        if hit: slide_y = float(h_loc.y)
        brand.location = Vector((bx_s, slide_y - (0.00018 - fc.extrude), bz_s))
        brand.rotation_euler, brand.parent, brand.visible_shadow = Euler((0.5 * math.pi, 0.0, 0.0), "XYZ"), parts["slide"], False
        if hasattr(brand, "cycles") and hasattr(brand.cycles, "use_motion_blur"): brand.cycles.use_motion_blur = False
        b_mat = mats.get("brand_engraved") or mats.get("brand_metal")
        if b_mat is not None: brand.data.materials.append(b_mat)
        col.objects.link(brand)

    f_loop = C.EV.get("gun_loop_show", 1208)
    for fr in sorted(set(list(range(1, 58, 2)) + [1, 2, 3, 4, 5, 9, 12, 38, 56, f_loop - 1, f_loop, C.TOTAL_FRAMES])):
        ff = float(fr)
        dx_r, p_deg = C.gun_free_recoil_pose(ff)
        _kf(gun_root, fr, location=_PIVOT_WORLD + Vector((dx_r, 0.0, 0.0)), rotation_euler=Euler((0.0, -math.radians(p_deg), 0.0), "XYZ"))
        s_dx = C.gun_slide_recoil(ff)
        if parts["slide"] is not None: _kf(parts["slide"], fr, location=Vector((s_dx, 0.0, 0.0)))
        if parts["barrel"] is not None:
            tw = C.clamp(abs(s_dx) / 0.0285, 0.0, 1.0) if (3.0 <= ff < float(f_loop)) else 0.0
            _kf(parts["barrel"], fr, rotation_euler=Euler((0.0, -math.radians(2.2 * tw), 0.0), "XYZ"))
        if parts["trigger"] is not None:
            _kf(parts["trigger"], fr, rotation_euler=Euler((0.0, math.radians(10.0 if (ff <= 1.0 or ff >= float(f_loop)) else (24.0 if ff <= 25.0 else 20.0)), 0.0), "XYZ"))

    for o in (gun_root, parts["slide"], parts["barrel"], parts["trigger"]):
        if o is not None: SA.set_fcurve_interp(o, "BEZIER")
    for o in (parts["frame"], parts["slide"], parts["barrel"], parts["trigger"], brand):
        if o is not None: SA.keyframe_visibility(o, list(C.GUN_VIS_WINDOWS), total_frames=C.TOTAL_FRAMES)
    _bind_mat_local(mats.get("pistol_frame"), gun_root)
    _bind_mat_local(mats.get("pistol_slide"), parts["slide"] or gun_root)
    _bind_mat_local(mats.get("pistol_barrel"), parts["barrel"] or gun_root)
    return {"gun_root": gun_root, "brand": brand, **parts}


def _make_flame_plume(name: str, cx: float, rx: float, ry: float, rz: float, ay: float, az_: float, turb: float, ph: float, mat: Any, col: Any, parent: Any) -> bpy.types.Object:
    """Organic billowing turbulent flame plume on 32x24 smooth UV sphere (ZERO sharp geometric pyramid tips!)."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=1.0)
    for v in bm.verts:
        ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z)
        ang, u01 = math.atan2(uz, uy), 0.5 * (ux + 1.0)
        t_rad = 1.0 + turb * (0.48 * math.sin(3.0 * ang + 3.4 * ux + ph) + 0.32 * math.cos(5.0 * ang - 4.8 * ux + 1.7 * ph) + 0.22 * math.sin(7.0 * ang + 6.2 * ux - 0.9 * ph) + 0.16 * math.cos(2.0 * ang + 8.5 * ux + 2.3 * ph))
        t_lon = 1.0 + turb * 0.52 * (0.55 * math.sin(2.5 * ang + 2.2 * ux + 1.1 * ph) + 0.35 * math.cos(4.0 * ang - 3.6 * ux + 0.6 * ph))
        env_r = 0.88 + 0.28 * math.sin(math.pi * (u01 ** 0.78)) - 0.18 * (u01 ** 2.2)
        v.co = Vector((cx + rx * ux * t_lon, ay * (u01 ** 1.4) + ry * uy * env_r * t_rad, az_ * (u01 ** 1.3) + 0.0022 * math.sin(4.2 * u01 + ph) * u01 + rz * uz * env_r * t_rad))
    for f in bm.faces: f.smooth = True
    return _finish_mesh(name, bm, [mat], col, parent)


def _build_muzzle_vfx_and_brass(col: Any, mats: dict[str, Any], gun_root: Any) -> dict[str, Any]:
    """Build 3 organic flame plumes, boosted warm amber floor-glow light, shock ring, smoke wisps (f=6..28), brass & glints."""
    flashes = [
        _make_flame_plume("Hero_V27_MuzzleFlashCore", 0.019, 0.020, 0.0125, 0.0120, 0.0008, 0.0012, 0.19, 0.4, mats["muzzle_flash_core"], col, gun_root),
        _make_flame_plume("Hero_V27_MuzzleFlashJet", 0.028, 0.022, 0.014, 0.015, -0.0020, 0.0032, 0.26, 2.1, mats["muzzle_flash_outer"], col, gun_root),
        _make_flame_plume("Hero_V27_MuzzleFlashCollar", 0.011, 0.013, 0.019, 0.019, 0.0014, -0.0016, 0.28, 4.3, mats["muzzle_flash_outer"], col, gun_root),
    ]
    for idx, fl in enumerate(flashes):
        fl.location, fl.visible_shadow, fl.visible_diffuse = _MUZZLE_LOCAL.copy(), False, False
        for fr, sc in ((2, 0.68), (3, 0.85), (4, 0.76), (5, 0.42)):
            s = sc * (1.0 + 0.04 * idx); _kf(fl, fr, scale=Vector((s, s * 0.96, s * 0.96)))
        SA.set_fcurve_interp(fl, "BEZIER"); SA.keyframe_visibility(fl, [(2, 5)], total_frames=C.TOTAL_FRAMES)

    # Boosted warm amber burst (f=2..5, 0W at f=1 & f>=6) casting dramatic orange floor-glow on electric-blue cyclorama
    ld = bpy.data.lights.new("Light_V27_MuzzleFlash_Data", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.44, 0.08), 0.045, 0.0
    m_light = bpy.data.objects.new("Light_V27_MuzzleFlash", ld)
    m_light.parent, m_light.location = gun_root, _MUZZLE_LOCAL + Vector((0.048, 0.0, -0.012))
    col.objects.link(m_light)
    for fr, en in ((1, 0.0), (2, 180.0), (3, 280.0), (4, 150.0), (5, 55.0), (6, 0.0), (C.TOTAL_FRAMES, 0.0)):
        _kf(ld, fr, energy=en)
    SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(m_light, [(2, 5)], total_frames=C.TOTAL_FRAMES)

    sr_pts = [[(0.010 + 0.0024 * math.sin(2.0 * math.pi * iv / 18.0), (0.017 + 0.0024 * math.cos(2.0 * math.pi * iv / 18.0)) * math.cos(2.0 * math.pi * iu / 48.0), (0.017 + 0.0024 * math.cos(2.0 * math.pi * iv / 18.0)) * math.sin(2.0 * math.pi * iu / 48.0)) for iv in range(18)] for iu in range(48)]
    shock = _make_lathe("Hero_V27_MuzzleShockRing", sr_pts, mats["muzzle_shock"], col, gun_root, closed_u=True)
    shock.visible_shadow = shock.visible_diffuse = False
    for fr, sc, dx in ((2, 0.45, 0.003), (3, 1.42, 0.022), (4, 2.35, 0.044)):
        _kf(shock, fr, location=_MUZZLE_LOCAL + Vector((dx, 0.0, 0.0)), scale=Vector((1.0, sc, sc)))
    SA.set_fcurve_interp(shock, "BEZIER"); SA.keyframe_visibility(shock, [(2, 4)], total_frames=C.TOTAL_FRAMES)

    wisps = []
    for wi, orig in enumerate((_MUZZLE_LOCAL + Vector((0.010, 0.0, 0.004)), _MUZZLE_LOCAL + Vector((0.018, -0.003, -0.002)), _EJECT_PORT_LOCAL)):
        pts = [[(0.022 * u * (1.0 - 0.35 * wi) + 0.005 * math.sin(u * 5.2 + wi * 1.9) + (0.0042 * math.sin(math.pi * u) * (0.75 + 0.45 * u) + 0.00025) * math.cos(2.0 * math.pi * iv / 12.0), 0.004 * math.cos(u * 4.6 + wi * 2.1) + (0.0042 * math.sin(math.pi * u) * (0.75 + 0.45 * u) + 0.00025) * math.sin(2.0 * math.pi * iv / 12.0), 0.046 * u + 0.003 * math.sin(u * 6.0 + wi)) for iv in range(12)] for u in (iu / 26.0 for iu in range(27))]
        w_obj = _make_lathe(f"Hero_V27_SmokeWisp_{wi}", pts, mats["gun_smoke_wisp"], col, gun_root)
        w_obj.visible_shadow = False
        for fr, sc, dz, rx in ((6, 0.25, 0.0, 0.0), (13, 1.05, 0.014, 0.28), (22, 1.30, 0.030, 0.58), (28, 0.05, 0.040, 0.80)):
            _kf(w_obj, fr, location=orig + Vector((0.008 * dz, 0.0, dz)), scale=Vector((sc, sc, sc)), rotation_euler=Euler((0.0, 0.0, rx * (1 if wi % 2 == 0 else -1)), "XYZ"))
        SA.set_fcurve_interp(w_obj, "BEZIER"); SA.keyframe_visibility(w_obj, [(6, 28)], total_frames=C.TOTAL_FRAMES)
        wisps.append(w_obj)

    casing = _build_brass_casing(col, mats)
    rng, sp_mat, glints = random.Random(27009), mats.get("agx_spark") or mats["muzzle_flash_core"], []
    for k in range(8):
        bm_s = bmesh.new()
        bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=8, radius1=0.00038, radius2=0.00008, depth=rng.uniform(0.0045, 0.0082))
        sp = _finish_mesh(f"Hero_V27_PowderGlint_{k:02d}", bm_s, [sp_mat], col, gun_root)
        sp.visible_shadow = sp.visible_diffuse = False
        az, cone, spd = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.10, 0.56), rng.uniform(0.60, 1.25)
        vel = Vector((math.cos(cone), math.sin(cone) * math.cos(az), math.sin(cone) * math.sin(az))) * spd
        sp.rotation_euler, f_end = vel.to_track_quat("Z", "Y").to_euler("XYZ"), min(14, 9 + (k % 6))
        for fr in (2, 6, f_end):
            _kf(sp, fr, location=_MUZZLE_LOCAL + vel * ((fr - 2) / float(C.FPS)))
        SA.set_fcurve_interp(sp, "BEZIER"); SA.keyframe_visibility(sp, [(2, f_end)], total_frames=C.TOTAL_FRAMES)
        glints.append(sp)

    for mk in ("muzzle_flash_core", "muzzle_flash_outer", "muzzle_shock", "gun_smoke_wisp"):
        _bind_mat_local(mats.get(mk), gun_root)
    return {"muzzle_flashes": flashes, "muzzle_light": m_light, "shock_ring": shock, "smoke_wisps": wisps, "casing": casing, "powder_glints": glints}


def _build_brass_casing(col: Any, mats: dict[str, Any]) -> bpy.types.Object:
    """Import real 'Casing' mesh from bullet_9mm_parabellum.glb, sweeping past upper-right foreground past camera lens (f=4..28)."""
    glb, bm = _ASSETS_DIR / C.ASSET_IDS["bullet_glb"], bmesh.new()
    if glb.is_file():
        pre = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(glb))
        added = [o for o in bpy.data.objects if o not in pre]
        src = next((o for o in added if o.type == "MESH" and "casing" in o.name.lower()), None)
        if src is not None:
            bm.from_mesh(src.data); pts = [src.matrix_world @ v.co for v in bm.verts]
            zc = 0.5 * (min(p.z for p in pts) + max(p.z for p in pts))
            for v in bm.verts: p = src.matrix_world @ v.co; v.co = Vector((p.z - zc, p.x, p.y))
            for f in bm.faces: f.smooth = True
        for o in added:
            if o and o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
    if len(bm.verts) == 0: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=0.00495, radius2=0.00480, depth=0.01915)
    casing = _finish_mesh("Hero_V27_BrassCasing", bm, [mats["brass_casing"]], col, None)
    _bind_mat_local(mats.get("brass_casing"), casing)
    orig, vel = _PIVOT_WORLD + _EJECT_PORT_LOCAL, Vector((-1.12, -0.52, 0.78))
    for fr in range(4, 30, 2):
        dt = (fr - 4) / float(C.FPS)
        t_eff = dt if fr <= 12 else (8.0 / float(C.FPS) + (fr - 12) * 0.55 / float(C.FPS))
        spin = 26.0 * 2.0 * math.pi * t_eff
        _kf(casing, fr, location=orig + vel * t_eff + Vector((0.0, 0.0, -1.55 * t_eff * t_eff)), rotation_euler=Euler((0.4 + 0.38 * spin, 0.3 + spin, 0.6 - 0.52 * spin), "XYZ"))
    SA.set_fcurve_interp(casing, "BEZIER"); SA.keyframe_visibility(casing, [(4, 28)], total_frames=C.TOTAL_FRAMES)
    return casing

def _build_hero_9mm_bullet(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """V29 144-seg 1.38x ribbed golden-brass bullet (3 deep grooves, 6-flute rifling, rebated heel, tarnished base, +20% MushroomDeform, ZERO MachCone)."""
    L, R, n_seg, bm = C.BULLET_LEN, C.BULLET_RADIUS, 144, bmesh.new()
    uv_l, twist, hw_g, bv_g, gd_g = bm.loops.layers.uv.verify(), 2.0 * math.pi / 0.32, 0.00024, 0.00007, 0.00038
    prof: list[tuple[float, float, int]] = [
        (-1.000 * L, 0.785 * R, 0), (-0.997 * L, 0.818 * R, 0), (-0.989 * L, 0.848 * R, 0), (-0.975 * L, 0.868 * R, 0),
        (-0.940 * L, 0.878 * R, 0), (-0.902 * L, 0.879 * R, 0), (-0.895 * L, 0.896 * R, 0), (-0.887 * L, 0.946 * R, 0),
        (-0.879 * L, 0.988 * R, 0), (-0.872 * L, 1.000 * R, 0), (-0.830 * L, 1.000 * R, 0),
    ]
    for g_frac, x_mid in ((-0.78, -0.700), (-0.62, -0.535), (-0.45, -0.390)):
        gc = g_frac * L
        prof.extend([(gc - hw_g - bv_g, R, 0), (gc - hw_g, R - 0.00005, 2), (gc - hw_g * 0.72, R - gd_g, 2),
                     (gc + hw_g * 0.72, R - gd_g, 2), (gc + hw_g, R - 0.00005, 0), (gc + hw_g + bv_g, R, 0), (x_mid * L, R, 0)])
    prof.extend([(-0.346 * L, 1.000 * R, 0), (-0.340 * L, 0.986 * R, 0)] +
                [(-0.340 * L * (1.0 - u), max(0.025, 0.986 * (max(0.0, 1.0 - (u ** 2.15)) ** 0.48)) * R, 0) for u in (0.12, 0.25, 0.38, 0.50, 0.62, 0.73, 0.83, 0.91, 0.96, 0.99, 1.00)])
    rings = []
    for xv, base_r, _mi in prof:
        rw = (C.smoothstep(-0.870 * L, -0.845 * L, xv) * (1.0 - C.smoothstep(-0.370 * L, -0.346 * L, xv))) if base_r >= (R - 0.00006) else 0.0
        rings.append([bm.verts.new((xv, rad * math.cos(a), rad * math.sin(a))) for s in range(n_seg) for a in (2.0 * math.pi * s / float(n_seg),)
                      for cs in (math.cos(6.0 * (a - twist * (xv + L))),)
                      for rad in (base_r + rw * (-0.00012 * C.smoothstep(0.20, 0.46, cs) + 0.000022 * math.exp(-((cs - 0.15) / 0.10) ** 2.0)),)])
    for i in range(len(rings) - 1):
        u0, u1, mi = C.clamp((prof[i][0] + L) / L, 0.0, 1.0), C.clamp((prof[i + 1][0] + L) / L, 0.0, 1.0), prof[i][2]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.smooth, f.material_index = True, mi
            for lp, uv in zip(f.loops, ((u0, s / n_seg), (u0, (s + 1) / n_seg), (u1, (s + 1) / n_seg), (u1, s / n_seg))): lp[uv_l].uv = uv
    bm.faces.new(rings[-1]).smooth = True
    base_rings = [rings[0]] + [[bm.verts.new((-L, rad * math.cos(2.0 * math.pi * s / n_seg), rad * math.sin(2.0 * math.pi * s / n_seg))) for s in range(n_seg)] for rad in (0.72 * R, 0.48 * R, 0.22 * R)]
    for i in range(len(base_rings) - 1):
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((base_rings[i][sn], base_rings[i][s], base_rings[i + 1][s], base_rings[i + 1][sn]))
            f.smooth, f.material_index = True, 1
    f_cap = bm.faces.new(list(reversed(base_rings[-1]))); f_cap.smooth, f_cap.material_index = True, 1

    cu_mat, ld_mat = mats.get("bullet_copper_hero") or mats["bullet_copper"], mats.get("bullet_lead_base") or mats["bullet_lead"]
    gr_mat = mats.get("bullet_groove_dark") or ld_mat
    bullet = _finish_mesh("Hero_V27_Bullet", bm, [cu_mat, ld_mat, gr_mat], col, None)
    for m in (cu_mat, ld_mat, gr_mat): _bind_mat_local(m, bullet)

    bullet.shape_key_add(name="Basis", from_mix=False)
    sk_mush = bullet.shape_key_add(name="MushroomDeform", from_mix=False)
    for idx, v in enumerate(bullet.data.vertices):
        vx, vy, vz = float(v.co.x), float(v.co.y), float(v.co.z)
        ang, rad_n = math.atan2(vz, vy), C.clamp(math.hypot(vy, vz) / R, 0.0, 1.0)
        t_nose, w_flare = C.smoothstep(-0.41 * L, 0.0, vx), C.smoothstep(-0.435 * L, -0.22 * L, vx)
        petal = 0.085 * math.sin(5.0 * ang + 0.7) + 0.055 * math.cos(7.0 * ang - 1.4) + 0.028 * math.sin(11.0 * ang + 2.1)
        dx = -0.0030 * (t_nose ** 1.32) * (1.0 + rad_n * (0.09 * math.sin(5.0 * ang + 1.2) + 0.06 * math.cos(7.0 * ang - 0.8)))
        r_sc = 1.0 + 0.20 * w_flare * (1.0 + petal)
        sk_mush.data[idx].co = Vector((vx + dx, vy * r_sc, vz * r_sc))
    for fr in sorted(set([1, 92, 634, 635] + list(range(638, 918, 4)) + list(range(918, 974, 2)) + [838, 858, 885, 942, 950, 1024, 1025, C.TOTAL_FRAMES])):
        sk_mush.value = C.bullet_mushroom_factor(float(fr)); sk_mush.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(bullet.data.shape_keys, "BEZIER")

    bx_fn, ms_fn, tilt_fn = getattr(C, "bullet_x", C.v27_bullet_x), getattr(C, "bullet_mushroom_scale", None), getattr(C, "bullet_tilt_rad", None)
    f_swap, max_spin = max(1025.0, float(C.EV.get("bank_swap_start", 1025))), 0.0
    bullet_kfs = sorted(set(
        list(range(1, 226, 2)) + list(range(160, 186, 1)) + list(range(226, 606, 12)) + list(range(606, 662, 1))
        + list(range(662, 820, 2)) + list(range(820, 866, 1)) + list(range(866, 918, 4)) + list(range(918, 973, 1)) + list(range(974, 1031, 4))
        + [1, 2, 4, 6, 54, 56, 58, 92, 116, 118, 120, 138, 160, 178, 225, 612, 619, 626, 705, 740, 795, 819, 820, 838, 846, 858, 885, 918, 942, 948, 950, 954, 972, 1020, 1024, 1025, 1030, C.TOTAL_FRAMES]
    ))
    for fr in bullet_kfs:
        ff = float(fr); bx, by, bz, spin = C.bullet_pose(ff)
        if fr < 820:
            max_spin, dx_world = max(max_spin, float(spin)), bx + C.stack_recoil_dx(ff)
            wob = math.radians(1.4) * C.smoothstep(118.0, 126.0, ff) * (1.0 - C.smoothstep(154.0, 160.0, ff))
            rot, sc = Euler((spin, wob * math.sin(spin * 0.5), wob * math.cos(spin * 0.5)), "XYZ"), Vector((1.0, 1.0, 1.0))
        else:
            bx = float(bx_fn(ff)); max_spin = max(max_spin, float(spin)) if fr <= 942 else max_spin
            dx_world = bx + C.stack_recoil_dx(ff) + (C.bank_swap_offsets(ff)[0] if ff >= f_swap else 0.0)
            ms = ms_fn(ff) if callable(ms_fn) else (1.0 - 0.24 * C.smoothstep(918.0, 942.0, ff), 1.0 + 0.34 * C.smoothstep(918.0, 942.0, ff), 1.0 + 0.34 * C.smoothstep(918.0, 942.0, ff))
            sc = Vector((float(ms[0]), float(ms[1]), float(ms[2] if len(ms) >= 3 else ms[1]))) if isinstance(ms, (tuple, list)) else Vector((max(0.66, 1.0 - 0.65 * max(0.0, float(ms) - 1.0)), float(ms), float(ms)))
            tr = tilt_fn(ff) if callable(tilt_fn) else (math.radians(6.5) * C.smoothstep(926.0, 954.0, ff), math.radians(4.2) * C.smoothstep(926.0, 954.0, ff))
            pitch, yaw = ((float(tr[0]), float(tr[1])) if len(tr) == 2 else (float(tr[1]), float(tr[2]))) if isinstance(tr, (tuple, list)) else (float(tr), 0.65 * float(tr))
            rot = Euler((max_spin, pitch, yaw), "XYZ")
        _kf(bullet, fr, location=Vector((dx_world, by, bz)), rotation_euler=rot, scale=sc)
    SA.set_fcurve_interp(bullet, "BEZIER"); SA.keyframe_visibility(bullet, [(2, 1024)], total_frames=C.TOTAL_FRAMES)
    return {"bullet": bullet}

def build_v27_gun_and_bullet(scene: Any, col: Any, mats: dict[str, Any], local_root: Any) -> dict[str, Any]:
    """Build V29 Free-Floating Glock 17, Brass-Past-Lens VFX & Ribbed Mushrooming 1.38x Hero Bullet."""
    _ = (scene, local_root); gun = _build_glock_17(col, mats)
    return {**gun, **_build_muzzle_vfx_and_brass(col, mats, gun["gun_root"]), **_build_hero_9mm_bullet(col, mats)}
