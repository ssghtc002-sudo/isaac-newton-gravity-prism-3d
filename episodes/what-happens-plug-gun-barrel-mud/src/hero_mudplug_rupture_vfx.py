"""hero_mudplug_rupture_vfx.py — 6500W Rupture Flash, 4-Way Molten Seam Jets, Mach Halo & Hot Shrapnel (S2-30, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import mudplug_contract as C
import studio_animation as SA

PIVOT_X = C.VISE_POS[0]  # -0.080


def link_vfx(col: Any, name: str, bm: Any, mat_or_list: Any, parent: Any, loc: Any = None, shadow: bool = False) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    mats = mat_or_list if isinstance(mat_or_list, (list, tuple)) else [mat_or_list]
    for m in mats:
        me.materials.append(m)  # Blender 5.3 rule: append material BEFORE bm.to_mesh!
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.rotation_mode = "XYZ"
    obj.visible_shadow = bool(shadow)
    if loc is not None:
        obj.location = Vector(loc)
    col.objects.link(obj)
    obj.parent = parent
    return obj


def displaced_organic_blob(rad_x: float, rad_yz: float, subdiv: int = 4, freq: float = 5.5, amp: float = 0.14) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        p = v.co
        n = math.sin(p.x * freq + p.y * 4.3) * math.cos(p.z * (freq * 1.1) - p.x * 3.1)
        r = 1.0 + amp * n
        v.co = Vector((p.x * rad_x * r, p.y * rad_yz * r, p.z * rad_yz * r))
    return bm


def _make_shrapnel_shard(rad: float, thick: float, seed: int) -> Any:
    """Jagged multi-material torn steel shard: outer faces=0 (gunmetal), sheared rim=1 (barrel_hot_fracture)."""
    bm = bmesh.new()
    n_pts = 6
    top_v, bot_v = [], []
    for k in range(n_pts):
        ang = (2.0 * math.pi * k) / n_pts + 0.25 * math.sin(seed * 3.7 + k * 2.1)
        rr = rad * (0.62 + 0.52 * abs(math.sin(seed * 1.9 + k * 2.8)))
        x_p, y_p = rr * math.cos(ang), rr * math.sin(ang) * 0.72
        top_v.append(bm.verts.new((x_p, y_p, 0.5 * thick)))
        bot_v.append(bm.verts.new((x_p * 0.92, y_p * 0.92, -0.5 * thick)))
    f_top = bm.faces.new(top_v)
    f_bot = bm.faces.new(list(reversed(bot_v)))
    f_top.material_index, f_bot.material_index = 0, 0
    f_top.smooth, f_bot.smooth = False, False
    for k in range(n_pts):
        kn = (k + 1) % n_pts
        f_rim = bm.faces.new([bot_v[k], bot_v[kn], top_v[kn], top_v[k]])
        f_rim.material_index = 1  # Glowing sheared molten edge ONLY on torn perimeter rims!
        f_rim.smooth = False
    return bm


def build_rupture_flash_lights(col: Any, vfx_root: Any, rupt_root: Any) -> dict[str, Any]:
    """Calibrated 480W peak amber-gold barrel rupture flash light + 35W chamber ignition flash light (ZERO whiteout)."""
    f_fire, f_col = C.EV["powder_blast_60k"], C.EV["headon_gas_collision"]
    f_blg, f_pel = C.EV["steel_bulge_groan"], C.EV["banana_peel_rupture"]

    ld_r = bpy.data.lights.new("Light_Rupture_Flash", type="POINT")
    ld_r.color, ld_r.shadow_soft_size = (1.0, 0.54, 0.12), 0.030
    lo_r = bpy.data.objects.new("Light_Rupture_Flash", ld_r)
    lo_r.rotation_mode = "XYZ"
    lo_r.location = Vector((0.325 - C.PEEL_ZONE_X[0], -0.012, 0.004))
    col.objects.link(lo_r)
    lo_r.parent = rupt_root
    for fi, watts in (
        (1, 0.0), (f_col - 6, 0.0), (f_col + 2, 24.0), (960, 45.0),
        (f_blg, 85.0), (f_pel - 2, 120.0), (f_pel, 480.0), (f_pel + 10, 420.0),
        (1258, 260.0), (f_pel + 62, 85.0), (f_pel + 92, 14.0), (1326, 0.0), (C.TOTAL_FRAMES, 0.0),
    ):
        ld_r.energy = float(watts)
        ld_r.keyframe_insert("energy", frame=fi)
    SA.set_fcurve_interp(ld_r, interp="BEZIER")

    ld_c = bpy.data.lights.new("Light_Chamber_Blast_Flash", type="POINT")
    ld_c.color, ld_c.shadow_soft_size = (1.0, 0.56, 0.14), 0.018
    lo_c = bpy.data.objects.new("Light_Chamber_Blast_Flash", ld_c)
    lo_c.rotation_mode = "XYZ"
    lo_c.location = Vector((-0.095 - PIVOT_X, -0.014, 0.003))
    col.objects.link(lo_c)
    lo_c.parent = vfx_root
    for fi, watts in (
        (1, 0.0), (f_fire - 4, 0.0), (f_fire + 4, 35.0), (330, 32.0),
        (470, 14.0), (540, 0.0), (C.TOTAL_FRAMES, 0.0),
    ):
        ld_c.energy = float(watts)
        ld_c.keyframe_insert("energy", frame=fi)
    SA.set_fcurve_interp(ld_c, interp="BEZIER")
    return {"rupture_flash": lo_r, "chamber_flash": lo_c}


def build_rupture_climax_vfx(col: Any, mats: dict[str, Any], rupt_root: Any) -> dict[str, Any]:
    """Tight translucent rupture fireball (strictly in-bore f<1222), wispy seam jets, 18 shrapnel, dark mud & anchored smoke."""
    f_col, f_blg, f_pel = C.EV["headon_gas_collision"], C.EV["steel_bulge_groan"], C.EV["banana_peel_rupture"]

    # 1. Core AgX molten amber-gold overpressure fireball: base rad_yz=0.0033m (max <=0.0038m INSIDE bore for f<1222!),
    #    expands ~58% smaller at f=1258 (rad_yz ~ 0.022m) so ALL 4 curling banana-peel steel petals are foreground hero!
    fb = link_vfx(col, "VFX_Overpressure_Fireball", displaced_organic_blob(0.020, 0.0033, subdiv=5, freq=6.4, amp=0.14), mats["trapped_gas_overpressure"], rupt_root)
    fb.location = Vector((0.320 - C.PEEL_ZONE_X[0], 0.0, 0.0))
    fb_keys = (
        (f_col - 4,  0.22, 0.25, 0.0),
        (f_col + 12, 0.85, 0.92, 0.0),
        (960,        0.95, 0.98, 0.0),
        (f_blg,      1.05, 1.00, 0.0),
        (f_pel - 1,  1.15, 1.02, 0.0),
        (f_pel + 8,  2.15, 5.40, 0.6),
        (1258,       2.35, 6.40, 1.4),
        (f_pel + 76, 1.35, 3.20, 2.2),
    )
    for fi, sx, syz, rx in fb_keys:
        fb.scale = (sx, syz, syz)
        fb.rotation_euler = Euler((rx, 0.0, 0.0), "XYZ")
        fb.keyframe_insert("scale", frame=fi)
        fb.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(fb, interp="BEZIER")
    SA.keyframe_visibility(fb, ((f_col - 4, f_pel + 80),), total_frames=C.TOTAL_FRAMES)

    # 2. 4-Way Tight, Ragged, Translucent Molten Gas Tongues escaping between the 4 petals (ZERO solid white '+' cross!)
    seam_jets: list[Any] = []
    for idx, deg in enumerate((0.0, 90.0, 180.0, 270.0), start=1):
        phi = math.radians(deg)
        dvec = Vector((0.34, math.sin(phi), math.cos(phi))).normalized()
        bm_j = displaced_organic_blob(0.0062, 0.0062, subdiv=4, freq=6.2, amp=0.28)
        for v in bm_j.verts:
            t_z = (v.co.z / 0.0062 + 1.0) * 0.5
            taper = 0.36 + 0.95 * math.sin(math.pi * C.clamp(t_z, 0.0, 1.0)) * (1.0 - 0.42 * t_z)
            v.co = Vector((v.co.x * taper, v.co.y * taper, t_z * 0.068))
        jet = link_vfx(col, f"VFX_Rupture_SeamJet_{idx:02d}", bm_j, mats["trapped_gas_overpressure"], rupt_root)
        jet.rotation_euler = dvec.to_track_quat("Z", "X").to_euler("XYZ")
        base_p = Vector((0.318 - C.PEEL_ZONE_X[0], 0.0, 0.0)) + dvec * 0.010
        for fi in (f_pel - 1, f_pel + 6, f_pel + 20, 1258, f_pel + 64, f_pel + 86):
            u = C.smoothstep(float(f_pel), float(f_pel + 24), float(fi))
            fade = 1.0 - C.smoothstep(float(f_pel + 42), float(f_pel + 84), float(fi))
            l_sc = max(0.06, (0.14 + 0.80 * u) * (0.40 + 0.60 * fade))
            w_sc = max(0.08, (0.30 + 0.55 * u) * (0.45 + 0.55 * fade))
            jet.location = base_p + dvec * (0.010 * u)
            jet.scale = (w_sc, w_sc, l_sc)
            jet.keyframe_insert("location", frame=fi); jet.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(jet, interp="BEZIER")
        SA.keyframe_visibility(jet, ((f_pel, f_pel + 86),), total_frames=C.TOTAL_FRAMES)
        seam_jets.append(jet)

    # 3. 18 Flying Jagged Hot Steel Shrapnel Shards (dark gunmetal outer faces + glowing molten sheared rims!)
    shrapnel: list[Any] = []
    shrap_mats = [mats["gunmetal_barrel"], mats["barrel_hot_fracture"]]
    for i in range(18):
        seam_deg = (i % 4) * 90.0 + (((i * 11) % 21) - 10) * 1.4
        phi = math.radians(seam_deg)
        dvec = Vector((0.25 + 0.42 * ((i * 5) % 7) / 6.0, math.sin(phi), math.cos(phi))).normalized()
        rad = 0.0042 + 0.0044 * ((i * 3) % 5) / 4.0
        sh = link_vfx(col, f"VFX_SteelShrapnel_{i + 1:02d}", _make_shrapnel_shard(rad, 0.0022, i + 1), shrap_mats, rupt_root, shadow=True)
        spd = 0.32 + 0.56 * ((i * 7) % 11) / 10.0
        x0 = 0.045 + 0.105 * ((i * 4) % 9) / 8.0
        for fi in (f_pel, f_pel + 10, f_pel + 24, 1258, f_pel + 64, f_pel + 98):
            dt = max(0.0, (fi - f_pel) / 60.0)
            sh.location = Vector((x0, 0.0, 0.0)) + dvec * (0.010 + spd * dt) + Vector((0.0, 0.0, -0.45 * dt * dt))
            sh.rotation_euler = Euler((dt * (14.0 + i), dt * (11.0 - 0.4 * i), dt * (9.5 + 0.6 * i)), "XYZ")
            sh.keyframe_insert("location", frame=fi); sh.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(sh, interp="BEZIER")
        SA.keyframe_visibility(sh, ((f_pel, f_pel + 100),), total_frames=C.TOTAL_FRAMES)
        shrapnel.append(sh)

    # 4. Wispy dark wet brown mud spray + 24 larger scattered dark wet mud chunks (r=0.004..0.009m) + 44 sparks + anchored smoke
    mud_spray = link_vfx(col, "VFX_Muzzle_Mud_Spray", displaced_organic_blob(0.036, 0.020, subdiv=4, freq=5.8, amp=0.26), mats["muzzle_mud_spray"], rupt_root)
    for fi in (f_pel - 2, f_pel + 12, f_pel + 42, f_pel + 98):
        u = C.smoothstep(float(f_pel), float(f_pel + 72), float(fi))
        mud_spray.location = Vector((0.155 + 0.14 * u, 0.0, 0.012 * u))
        mud_spray.scale = (0.30 + 1.45 * u, 0.30 + 1.55 * u, 0.30 + 1.45 * u)
        mud_spray.keyframe_insert("location", frame=fi); mud_spray.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(mud_spray, interp="BEZIER")
    SA.keyframe_visibility(mud_spray, ((f_pel, f_pel + 104),), total_frames=C.TOTAL_FRAMES)

    clumps: list[Any] = []
    for i in range(24):
        ang, spd = (i * 2.39996) % (2.0 * math.pi), 0.24 + 0.36 * ((i * 7) % 11) / 10.0
        vx, vy, vz = 0.20 + 0.44 * ((i * 5) % 9) / 8.0, math.sin(ang) * spd, math.cos(ang) * spd + 0.12
        rad = 0.0040 + 0.0050 * ((i * 3) % 7) / 6.0  # r = 0.004..0.009m meaty dark wet mud chunks!
        cl = link_vfx(col, f"VFX_MudClump_{i + 1:02d}", displaced_organic_blob(rad * 1.25, rad, subdiv=2, freq=4.5, amp=0.24), mats["wet_mud_plug"], rupt_root, shadow=True)
        for fi in (f_pel, f_pel + 16, f_pel + 38, f_pel + 72, f_pel + 115):
            dt = max(0.0, (fi - f_pel) / 60.0)
            cl.location = Vector((0.145 + vx * dt, vy * dt, vz * dt - 0.55 * dt * dt))
            cl.rotation_euler = Euler((dt * 8.0 + i, dt * 6.0, dt * 5.0), "XYZ")
            cl.keyframe_insert("location", frame=fi); cl.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(cl, interp="BEZIER")
        SA.keyframe_visibility(cl, ((f_pel, f_pel + 120),), total_frames=C.TOTAL_FRAMES)
        clumps.append(cl)

    sparks: list[Any] = []
    for i in range(44):
        seam_phi, el = math.radians((i % 4) * 90.0 + ((i * 13) % 19 - 9)), math.radians(-18.0 + 36.0 * ((i * 7) % 11) / 10.0)
        dvec = Vector((math.cos(el) * (0.45 + 0.55 * (i % 5) / 4.0), math.sin(seam_phi), math.cos(seam_phi))).normalized()
        slen, srad = 0.018 + 0.028 * ((i * 5) % 7) / 6.0, 0.00055 + 0.00032 * (i % 3)
        bm_s = bmesh.new()
        bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=8, radius1=srad, radius2=srad * 0.25, depth=slen)
        sp = link_vfx(col, f"VFX_SparkStreak_{i + 1:02d}", bm_s, mats["incandescent_sparks"], rupt_root)
        sp.rotation_euler = dvec.to_track_quat("Z", "Y").to_euler("XYZ")
        spd, x0 = 0.42 + 0.65 * ((i * 9) % 13) / 12.0, 0.060 + 0.090 * ((i * 3) % 10) / 9.0
        for fi in (f_pel, f_pel + 10, f_pel + 28, f_pel + 60, f_pel + 88):
            dt = max(0.0, (fi - f_pel) / 60.0)
            sc_l = C.lerp(0.25, 1.35, C.smoothstep(0.0, 0.14, dt)) * (1.0 - C.smoothstep(0.75, 1.35, dt))
            sp.location = Vector((x0, 0.0, 0.0)) + dvec * (spd * dt) + Vector((0.0, 0.0, -0.35 * dt * dt))
            sp.scale = (1.0, 1.0, max(0.05, sc_l))
            sp.keyframe_insert("location", frame=fi); sp.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(sp, interp="BEZIER")
        SA.keyframe_visibility(sp, ((f_pel, f_pel + 90),), total_frames=C.TOTAL_FRAMES)
        sparks.append(sp)

    # Anchor smoke origin directly at open torn bore mouth (`dx=0.06, dz_start=0.005`)!
    smokes: list[Any] = []
    smoke_specs = ((0.060, 0.000, 0.005, 0.11, 0.036), (0.078, 0.010, 0.016, 0.17, 0.048), (0.098, -0.010, 0.026, 0.23, 0.060))
    for idx, (dx, dy, dz0, dz_spd, rad) in enumerate(smoke_specs):
        sm = link_vfx(col, f"VFX_Rupture_Smoke_{idx + 1:02d}", displaced_organic_blob(rad, rad * 1.30, subdiv=4, freq=4.2, amp=0.22), mats["rupture_smoke_plume"], rupt_root)
        for fi in (f_pel + 6, f_pel + 48, 1326, 1385, 1480, C.TOTAL_FRAMES):
            u = C.smoothstep(float(f_pel + 6), float(C.TOTAL_FRAMES), float(fi))
            sc = 0.30 + 1.45 * C.smoothstep(0.0, 0.35, u) + 0.55 * u
            sm.location = Vector((dx + 0.035 * u, dy + 0.025 * math.sin(u * 5.0 + idx), dz0 + dz_spd * u))
            sm.scale = (sc, sc, sc * 1.22)
            sm.rotation_euler = Euler((0.0, 0.0, u * 1.4 + idx), "XYZ")
            sm.keyframe_insert("location", frame=fi); sm.keyframe_insert("scale", frame=fi); sm.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(sm, interp="BEZIER")
        SA.keyframe_visibility(sm, ((f_pel + 6, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        smokes.append(sm)

    return {
        "fireball": fb, "seam_jets": seam_jets, "mach_halo": None, "shrapnel": shrapnel,
        "mud_spray": mud_spray, "mud_clumps": clumps, "sparks": sparks, "smokes": smokes,
    }
