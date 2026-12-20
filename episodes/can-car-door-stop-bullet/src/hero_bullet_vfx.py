"""hero_bullet_vfx.py — Locked Glock 9mm, Bullet #1 + Mach Cone, Hammered Pancake Coin & Precision Sparks (<= 295 lines)."""
from __future__ import annotations

import math
import random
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

import cardoor_contract as C  # noqa: E402
import hero_vfx_sparks as HVS  # noqa: E402


def _build_pistol_rig(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Import real `pistol_glock_9mm.glb` (100% LOCKED for frame_0024.png — DO NOT REGRESS!)."""
    glb = _EP_ASSETS / C.ASSET_IDS["pistol_glb"]
    if not glb.is_file():
        raise FileNotFoundError(f"Missing real Glock 9mm asset: {glb}")
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    added = [o for o in bpy.data.objects if o not in pre]
    src_obj = max([o for o in added if o.type == "MESH"], key=lambda o: len(o.data.polygons))

    bm = bmesh.new()
    bm.from_mesh(src_obj.data)
    rot = Euler(tuple(math.radians(a) for a in C.PISTOL_ALIGN_EULER_DEG), "XYZ").to_matrix().to_4x4()
    mw0 = Matrix.Scale(C.PISTOL_MACRO_SCALE, 4) @ rot @ src_obj.matrix_world
    pts = [mw0 @ v.co for v in bm.verts]
    xmax = max(p.x for p in pts)
    front_pts = [p for p in pts if p.x > xmax - 0.04]
    y_mid = 0.5 * (min(p.y for p in front_pts) + max(p.y for p in front_pts))
    z_top = max(p.z for p in front_pts)
    xf = Matrix.Translation(Vector((C.PISTOL_MUZZLE_X - xmax, -y_mid, C.DOOR_HIT_Z - (z_top - 0.022)))) @ mw0
    for v in bm.verts:
        v.co = xf @ v.co
    for f in bm.faces:
        f.material_index = 0 if f.calc_center_median().z > (C.DOOR_HIT_Z - 0.025) else 1
        f.smooth = True
    pistol_obj = HVS.finish_bm("Hero_Glock_9mm", bm, (mats["pistol_slide"], mats["pistol_polymer"]), col, parent)
    for o in added:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    for fi in range(1, 60, 2):
        pistol_obj.location = (C.pistol_slide_dx(float(fi)) * 0.25, 0.0, 0.0)
        pistol_obj.keyframe_insert("location", frame=fi)

    bm_st = bmesh.new()
    px = C.PISTOL_MUZZLE_X - 0.16
    for pos, dim in (((px, 0.0, 0.022), (0.34, 0.34, 0.044)), ((px, 0.0, 0.42), (0.055, 0.055, 0.78)), ((px, 0.0, 0.805), (0.14, 0.09, 0.045))):
        r = bmesh.ops.create_cube(bm_st, size=1.0)
        bmesh.ops.scale(bm_st, vec=dim, verts=r["verts"])
        bmesh.ops.translate(bm_st, vec=pos, verts=r["verts"])
    bmesh.ops.bevel(bm_st, geom=list(bm_st.edges), offset=0.003, segments=2, affect="EDGES")
    for f in bm_st.faces:
        f.smooth = True
    stand_obj = HVS.finish_bm("Hero_Pistol_Test_Stand", bm_st, (mats["test_rig_steel"],), col, parent)
    es = stand_obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.split_angle = math.radians(30.0)

    bm_c = bmesh.new()
    res = bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=24, radius1=0.0068, radius2=0.0068, depth=0.024)
    bmesh.ops.rotate(bm_c, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "Y"), verts=res["verts"])
    for f in bm_c.faces:
        f.smooth = True
    casing_obj = HVS.finish_bm("Hero_Ejected_Brass_Casing", bm_c, (mats["brass_casing"],), col, parent)
    for fi in range(1, 95, 2):
        vis = 18 <= fi <= 82
        HVS.kf_vis(casing_obj, vis, fi)
        if vis:
            pos, rot_e = C.casing_pose(float(fi))
            casing_obj.location, casing_obj.rotation_euler = pos, rot_e
            casing_obj.keyframe_insert("location", frame=fi)
            casing_obj.keyframe_insert("rotation_euler", frame=fi)
    HVS.const_vis(casing_obj)

    bm_mf = bmesh.new()
    HVS.add_radial_jet_spike(bm_mf, (0.000, 0.0, 0.0), (1.0, 0.0, 0.0), 0.072, 0.0115, 0.3, 0)
    HVS.add_radial_jet_spike(bm_mf, (0.000, 0.0, 0.0), (1.0, 0.0, 0.0), 0.044, 0.0062, 1.1, 1)
    for k in range(6):
        ang = math.radians(k * 60.0 + 18.0)
        dy, dz = math.cos(ang), math.sin(ang)
        HVS.add_radial_jet_spike(bm_mf, (0.004, dy * 0.002, dz * 0.002), (0.48, dy * 0.88, dz * 0.88), 0.036 + 0.008 * (k % 2), 0.0062, 0.8 + k * 1.1, 0)
        HVS.add_radial_jet_spike(bm_mf, (0.003, dy * 0.001, dz * 0.001), (0.55, dy * 0.82, dz * 0.82), 0.022, 0.0036, 1.9 + k * 0.9, 1)
    flash_obj = HVS.finish_bm(
        "Hero_Muzzle_Flash", bm_mf, (mats["muzzle_flash"], mats["muzzle_flash_core"]),
        col, pistol_obj, (C.PISTOL_MUZZLE_X, 0.0, C.DOOR_HIT_Z), no_shadow=True,
    )
    for fi, sx, syz in ((1, 0.05, 0.05), (13, 0.05, 0.05), (14, 1.15, 1.12), (17, 1.08, 1.02), (21, 0.96, 0.88), (24, 0.88, 0.78), (27, 0.05, 0.05), (C.TOTAL_FRAMES, 0.05, 0.05)):
        HVS.kf_vis(flash_obj, 14 <= fi <= 26, fi)
        flash_obj.scale = (sx, syz, syz)
        flash_obj.keyframe_insert("scale", frame=fi)
    HVS.const_vis(flash_obj)

    bm_sm = bmesh.new()
    HVS.add_fire_lobe(bm_sm, (0.058, 0.006, 0.024), (0.044, 0.024, 0.022), 0.8, 0, 0.15)
    HVS.add_fire_lobe(bm_sm, (0.088, -0.010, 0.036), (0.042, 0.026, 0.026), 2.5, 0, 0.10)
    smoke_obj = HVS.finish_bm("VFX_Muzzle_Smoke", bm_sm, (mats["muzzle_smoke"],), col, parent, (C.PISTOL_MUZZLE_X, 0.0, C.DOOR_HIT_Z), no_shadow=True)
    for fi in (1, 14, 15, 24, 36, 52, 54, C.TOTAL_FRAMES):
        vis = 15 <= fi <= 52
        HVS.kf_vis(smoke_obj, vis, fi)
        if vis:
            u = C.clamp((fi - 15.0) / 37.0, 0.0, 1.0)
            smoke_obj.location = (C.PISTOL_MUZZLE_X + 0.045 * u, -0.01 * u, C.DOOR_HIT_Z + 0.045 * u)
            sc = 0.50 + 1.20 * u
            smoke_obj.scale = (sc, sc, sc)
            smoke_obj.keyframe_insert("location", frame=fi)
            smoke_obj.keyframe_insert("scale", frame=fi)
    HVS.const_vis(smoke_obj)
    return {"pistol": pistol_obj, "stand": stand_obj, "casing": casing_obj, "flash": flash_obj, "smoke": smoke_obj}


def _build_deformable_9mm_mesh(name: str, mat_copper: Any, mat_lead: Any) -> Any:
    """Build 72-seg CNC-lathed 9x19mm FMJ projectile with rolled copper jacket perimeter & dark hammered lead core."""
    bm, n_seg, L, R = bmesh.new(), 72, C.BULLET_LEN, C.BULLET_RADIUS
    profile = (
        (-L, 0.0004), (-L, R * 0.50), (-L, R * 0.84), (-L * 0.94, R * 0.98),
        (-L * 0.85, R), (-L * 0.72, R), (-L * 0.58, R), (-L * 0.45, R * 0.97),
        (-L * 0.34, R * 0.90), (-L * 0.24, R * 0.78), (-L * 0.16, R * 0.62),
        (-L * 0.10, R * 0.44), (-L * 0.06, R * 0.30), (-L * 0.03, R * 0.18), (-L * 0.012, R * 0.09), (0.0, 0.0004),
    )
    rings = [[bm.verts.new((xv, math.cos(2.0 * math.pi * s / n_seg) * rad, math.sin(2.0 * math.pi * s / n_seg) * rad)) for s in range(n_seg)] for xv, rad in profile]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            u_f = (f.calc_center_median().x + L) / max(1e-6, L)
            # Exposed hammered dark lead core on flattened impact face (u_f > 0.60); torn rolled copper around rim!
            f.material_index, f.smooth = (1 if (u_f < 0.05 or u_f > 0.60) else 0), True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_copper)
    mesh.materials.append(mat_lead)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _load_real_door_bullet(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Extract ONLY the fired 9mm FMJ 'bullet' projectile sub-mesh from `bullet_9mm_parabellum.glb` (LOCKED 0024!)."""
    glb = _EP_ASSETS / C.ASSET_IDS["bullet_glb"]
    if glb.is_file():
        pre = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        added = [o for o in bpy.data.objects if o not in pre]
        src = next((o for o in added if o.type == "MESH" and "bullet" in o.name.lower()), None)
        if src is not None:
            bm = bmesh.new()
            bm.from_mesh(src.data)
            pts = [src.matrix_world @ v.co for v in bm.verts]
            z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
            rmax = max(math.hypot(p.x, p.y) for p in pts) or 0.0045
            sx, sr = C.BULLET_LEN / max(1e-5, z1 - z0), C.BULLET_RADIUS / rmax
            for v in bm.verts:
                p = src.matrix_world @ v.co
                v.co = Vector(((p.z - z1) * sx, p.x * sr, p.y * sr))
            for f in bm.faces:
                c = f.calc_center_median()
                f.material_index = 1 if (c.x < -C.BULLET_LEN * 0.94 and math.hypot(c.y, c.z) < 0.78 * C.BULLET_RADIUS) else 0
                f.smooth = (f.material_index == 0)
            obj = HVS.finish_bm("Hero_Bullet_Door", bm, (mats["bullet_copper"], mats["bullet_lead"]), col, parent)
            sub = obj.modifiers.new("SmoothSubdiv", "SUBSURF")
            sub.levels, sub.render_levels = 1, 1
            for o in added:
                if o.name in bpy.data.objects:
                    bpy.data.objects.remove(o, do_unlink=True)
            return obj
        for o in added:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
    mesh = _build_deformable_9mm_mesh("Hero_Bullet_Door_Mesh", mats["bullet_copper"], mats["bullet_lead"])
    obj = bpy.data.objects.new("Hero_Bullet_Door", mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_door_hit_paint_chips(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Tiny crimson paint-chip puff right at the `0092` bullet-to-skin strike zone (f = 82..106)."""
    rng, chips = random.Random(92), []
    orig = Vector((C.DOOR_X_OUTER - 0.015, -0.004, C.DOOR_HIT_Z))
    for i in range(14):
        bm = bmesh.new()
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(rng.uniform(0.0006, 0.0012), rng.uniform(0.0022, 0.0048), rng.uniform(0.0020, 0.0042)), verts=r["verts"])
        co = HVS.finish_bm(f"VFX_DoorHit_PaintChip_{i:02d}", bm, (mats["door_paint_outer"] if i % 3 != 0 else mats["door_primer_dark"],), col, parent)
        ang = rng.uniform(0.0, 2.0 * math.pi)
        vel = Vector((-rng.uniform(0.14, 0.42), math.cos(ang) * rng.uniform(0.08, 0.30) - 0.06, math.sin(ang) * rng.uniform(0.08, 0.32)))
        spin = Vector((rng.uniform(-16.0, 16.0), rng.uniform(-16.0, 16.0), rng.uniform(-16.0, 16.0)))
        for fi in (1, 81, 82, 87, 92, 99, 106, 108):
            vis = 82 <= fi <= 106
            HVS.kf_vis(co, vis, fi)
            if vis:
                t = (fi - 82.0) / float(C.FPS)
                co.location = orig + vel * t + Vector((0.0, 0.0, -0.85 * t * t))
                co.rotation_euler = (spin.x * t, spin.y * t, spin.z * t)
                co.keyframe_insert("location", frame=fi)
                co.keyframe_insert("rotation_euler", frame=fi)
        HVS.const_vis(co)
        chips.append(co)
    return chips


def build_hero_bullet_vfx(col: Any, mats: dict[str, Any], roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Locked Glock, Bullet #1, Thin Hammered Ballistic Pancake Coin & Connected V6 Spark/Glow VFX."""
    pistol = _build_pistol_rig(col, mats, roots["pistol"])
    b1_root = roots["bullet_door"]
    b1_obj = _load_real_door_bullet(col, mats, b1_root)
    wake_obj = HVS.build_curved_mach_ring(col, mats["wake_cone"], b1_root)

    for fi in range(1, C.TOTAL_FRAMES + 1, 2):
        bp = C.door_bullet_pose(float(fi))
        b1_root.location = (bp["nose_x"], 0.0, C.DOOR_HIT_Z)
        b1_root.keyframe_insert("location", frame=fi)
        b1_obj.rotation_euler = (bp["spin"], 0.0, 0.0)
        b1_obj.keyframe_insert("rotation_euler", frame=fi)
        HVS.kf_vis(b1_obj, bp["visible"], fi)
        HVS.kf_vis(wake_obj, bp["visible"] and (fi <= int(C.EV["door_outer_hit"] + 4) or fi >= int(C.EV["door_inner_exit"])), fi)
    HVS.const_vis(b1_obj)
    HVS.const_vis(wake_obj)

    b2_root = roots["bullet_engine"]
    b2_mesh = _build_deformable_9mm_mesh("Hero_Bullet_Engine_Mesh", mats["bullet_copper_scorched"], mats["bullet_lead_coin"])
    b2_obj = bpy.data.objects.new("Hero_Bullet_Engine", b2_mesh)
    b2_obj.parent = b2_root
    col.objects.link(b2_obj)
    b2_obj.shape_key_add(name="Basis", from_mix=False)
    sk_coin = b2_obj.shape_key_add(name="MushroomCoin", from_mix=False)
    L, R = C.BULLET_LEN, C.BULLET_RADIUS
    # Asymmetric ballistic jacket tear angles (radians), notch widths & depths -> irregular torn copper petals (ZERO pie crust!)
    tear_specs = ((0.18, 0.16, 0.24), (1.22, 0.13, 0.19), (2.06, 0.19, 0.28), (3.34, 0.14, 0.22), (4.48, 0.17, 0.26), (5.56, 0.12, 0.18))
    raw_pts: list[Vector] = []
    for v in b2_mesh.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        u = C.clamp((x + L) / max(1e-6, L), 0.0, 1.0)
        ang, r_cur = math.atan2(z, y), math.hypot(y, z)
        # Compute sharp irregular jacket split notches around the outer copper rim
        notch = 0.0
        for ta, tw, td in tear_specs:
            da = math.atan2(math.sin(ang - ta), math.cos(ang - ta))
            notch += td * math.exp(-((da / tw) ** 2))
        petal_lobe = 1.0 + 0.08 * math.sin(2.0 * ang + 0.5) - 0.05 * math.cos(5.0 * ang - 0.7) - min(0.32, notch)
        # True ballistic 9mm flattened radius: target ~10.3mm max radius (~20.6mm dia, strictly <= 22.0mm!)
        r_target_max = 0.0103
        r_frac = r_cur / max(1e-5, R)
        if u < 0.62:
            # Torn, curled-back dark-copper jacket perimeter petals (r = 7.4..10.4mm)
            r_out = r_target_max * (0.64 + 0.36 * (u / 0.62)) * petal_lobe
            r_new = r_out * (0.25 + 0.75 * r_frac)
        else:
            # Exposed hammered dark-lead core spanning center (r = 0..7.8mm)
            lead_r = 0.0078 * (1.0 - 0.92 * ((u - 0.62) / 0.38))
            r_new = lead_r * (1.0 + 0.06 * math.sin(3.0 * ang + 1.1))
        # Thickness ~3.0mm (`x in [0.0000, 0.0031]`): flat underside at 0.0, hammered dome & torn upturned copper lips on top
        x_base = 0.0029 * (u ** 0.85)
        curl_up = 0.00055 * math.sin(math.pi * C.clamp((u - 0.18) / 0.44, 0.0, 1.0)) * max(0.0, petal_lobe - 0.78)
        hammer_dent = 0.00032 * math.sin(19.0 * u + 4.0 * ang) * math.cos(6.0 * ang - 0.9) if u > 0.58 else 0.0
        xv_coin = max(0.0, x_base + curl_up + hammer_dent)
        raw_pts.append(Vector((xv_coin, math.cos(ang) * r_new, math.sin(ang) * r_new)))
    # Shift local X so exact bottom rests at x = 0.0000 (guarantees `min_z == ENGINE_TRAY_Z` when rotated flat!)
    min_xc = min(p.x for p in raw_pts)
    for v_idx, pt in enumerate(raw_pts):
        sk_coin.data[v_idx].co = Vector((pt.x - min_xc, pt.y, pt.z))

    for fi in range(1, C.TOTAL_FRAMES + 1, 2):
        ep = C.engine_bullet_pose(float(fi))
        b2_root.location, b2_obj.rotation_euler, sk_coin.value = ep["pos"], ep["rot"], float(ep["mushroom"])
        b2_root.keyframe_insert("location", frame=fi)
        b2_obj.keyframe_insert("rotation_euler", frame=fi)
        sk_coin.keyframe_insert("value", frame=fi)
        HVS.kf_vis(b2_obj, ep["visible"], fi)
    HVS.const_vis(b2_obj)

    vfx_root = roots["env"]
    flashes = {
        "door_hit": HVS.build_impact_flash("VFX_Impact_Flash_Door", (C.DOOR_X_OUTER - 0.015, 0.0, C.DOOR_HIT_Z), C.EV["door_outer_hit"], C.EV["door_outer_hit"] + 22, 0.80, mats["impact_flash"], mats["impact_flash_core"], col, vfx_root, ring_mode=False),
        # Soft feathered Fresnel amber-gold contact glow (`r <= 24mm`, Emission 10.5, ZERO hard jagged foil!)
        "v8_hit": HVS.build_soft_contact_glow("VFX_Impact_Flash_V8", (C.ENGINE_HIT_X - 0.004, C.ENGINE_HIT_Y, C.ENGINE_HIT_Z), C.EV["engine_impact"], C.EV["engine_impact"] + 12, mats["v8_contact_glow"], col, vfx_root),
    }
    header_avoid = ((1.88, -0.14, 0.985), (2.28, 0.42, 1.28))
    sparks = {
        "muzzle": HVS.build_incandescent_spark_streaks("VFX_Sparks_Muzzle", (C.PISTOL_MUZZLE_X + 0.008, 0.0, C.DOOR_HIT_Z), C.EV["gun_fire"], 18, (1.0, -0.10, 0.06), 16, 1.55, 55, mats["spark_amber"], col, vfx_root, (0.015, 0.036), (0.00022, 0.00040)),
        "door_hit": HVS.build_incandescent_spark_streaks("VFX_Sparks_DoorHit", (C.DOOR_X_OUTER - 0.016, -0.004, C.DOOR_HIT_Z), C.EV["door_outer_hit"], 26, (-1.0, -0.30, 0.20), 22, 1.30, 101, mats["spark_amber"], col, vfx_root, (0.016, 0.040), (0.00022, 0.00042)),
        # Connected secondary burst at f=84..100 right at the 0092 bullet-to-skin strike zone!
        "door_hit_secondary": HVS.build_incandescent_spark_streaks("VFX_Sparks_DoorHit_Sec", (C.DOOR_X_OUTER - 0.015, -0.004, C.DOOR_HIT_Z), 84, 16, (-0.85, -0.32, 0.22), 18, 0.44, 192, mats["spark_amber"], col, vfx_root, (0.011, 0.026), (0.00020, 0.00038)),
        # Compact entry cone starting f=258 clamped strictly to x <= 0.042 (ZERO sparks piled on intact glass!)
        "door_entry": HVS.build_incandescent_spark_streaks("VFX_Sparks_DoorEntry", (C.DOOR_X_OUTER + 0.002, 0.004, C.DOOR_HIT_Z), 258, 20, (0.74, -0.18, 0.14), 16, 0.26, 202, mats["spark_amber"], col, vfx_root, (0.010, 0.022), (0.00020, 0.00036), x_clamp=(C.DOOR_X_OUTER + 0.002, 0.042)),
        # Vivid exit sparks starting f=682 at 0.45-0.95 m/s erupting right behind bullet in 0695!
        "door_exit": HVS.build_incandescent_spark_streaks("VFX_Sparks_DoorExit", (C.DOOR_X_INNER + 0.014, 0.004, C.DOOR_HIT_Z), 682, 30, (1.0, -0.14, 0.14), 28, 0.70, 303, mats["spark_amber"], col, vfx_root, (0.015, 0.036), (0.00022, 0.00040)),
        # Connected 2-wave 360-deg radial spark fan + molten micro-droplets erupting directly from V8 contact rim!
        "engine_climax": HVS.build_incandescent_spark_streaks("VFX_Sparks_EngineClimax", (C.ENGINE_HIT_X - 0.006, C.ENGINE_HIT_Y, C.ENGINE_HIT_Z), C.EV["engine_impact"], 30, (-0.88, -0.55, -0.10), 34, 1.35, 404, mats["spark_amber"], col, vfx_root, (0.013, 0.030), (0.00020, 0.00036), avoid_aabb=header_avoid, spread_xyz=(0.45, 0.72, 0.72)),
        "engine_climax_rim": HVS.build_incandescent_spark_streaks("VFX_Sparks_EngineRim", (C.ENGINE_HIT_X - 0.004, C.ENGINE_HIT_Y, C.ENGINE_HIT_Z), C.EV["engine_impact"] + 3, 18, (-0.65, -0.40, 0.0), 38, 0.56, 495, mats["spark_amber"], col, vfx_root, (0.008, 0.024), (0.00018, 0.00034), avoid_aabb=header_avoid, radial_360=True),
        "engine_droplets": HVS.build_molten_droplets("VFX_V8_Molten_Drops", (C.ENGINE_HIT_X - 0.004, C.ENGINE_HIT_Y, C.ENGINE_HIT_Z), C.EV["engine_impact"] + 2, 16, 24, 948, mats["spark_amber"], mats["bullet_lead"], col, vfx_root, avoid_aabb=header_avoid),
        "door_hit_chips": _build_door_hit_paint_chips(col, mats, vfx_root),
    }
    return {"pistol": pistol, "bullet_door": b1_obj, "bullet_engine": b2_obj, "coin_sk": sk_coin, "flashes": flashes, "sparks": sparks}
