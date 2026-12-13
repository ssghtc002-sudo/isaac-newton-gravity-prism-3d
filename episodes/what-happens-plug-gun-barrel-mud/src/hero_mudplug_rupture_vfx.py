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
    if hasattr(obj, "visible_glossy"):
        obj.visible_glossy = False  # ZERO mirror-bar light-stripe reflections on wet mud tray!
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


def _make_mud_droplet(length: float, rad: float) -> Any:
    """Sleek aerodynamic elongated wet mud droplet / splatter streak (zero low-poly boulder silhouette!)."""
    bm = bmesh.new()
    prof = ((-0.55, 0.12), (-0.28, 0.72), (0.05, 1.00), (0.35, 0.78), (0.58, 0.30))
    rings = []
    for xu, ru in prof:
        rings.append([bm.verts.new((xu * length, rad * ru * math.sin(2.0 * math.pi * k / 10), rad * ru * math.cos(2.0 * math.pi * k / 10))) for k in range(10)])
    for i in range(len(rings) - 1):
        for k in range(10):
            kn = (k + 1) % 10
            bm.faces.new([rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]]).smooth = True
    bm.faces.new(list(reversed(rings[0]))).smooth = True
    bm.faces.new(rings[-1]).smooth = True
    return bm


def _make_angular_mud_clod(rad: float, seed: int) -> Any:
    """Small dark irregular angular wet soil clod (`2.5..5.2mm`, crisp fractured silhouette, NOT spherical rock!)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        p = v.co
        ax = 1.0 + 0.42 * math.sin(p.x * 5.3 + seed * 1.7) * math.cos(p.y * 4.7 - seed)
        az = 1.0 + 0.36 * math.cos(p.z * 6.1 + seed * 2.3)
        v.co = Vector((p.x * rad * 1.35 * ax, p.y * rad * 0.78 * ax, p.z * rad * 0.85 * az))
    return bm


def build_rupture_flash_lights(col: Any, vfx_root: Any, rupt_root: Any) -> dict[str, Any]:
    """Camera/glossy-invisible deep molten amber-orange lights (ZERO 0330 white orb, ZERO mud tray stripes!)."""
    f_fire, f_col = C.EV["powder_blast_60k"], C.EV["headon_gas_collision"]
    f_blg, f_pel = C.EV["steel_bulge_groan"], C.EV["banana_peel_rupture"]

    ld_r = bpy.data.lights.new("Light_Rupture_Flash", type="POINT")
    ld_r.color, ld_r.shadow_soft_size = (1.0, 0.28, 0.008), 0.016
    ld_r.use_custom_distance, ld_r.cutoff_distance = True, 0.11
    lo_r = bpy.data.objects.new("Light_Rupture_Flash", ld_r)
    lo_r.rotation_mode = "XYZ"
    lo_r.location = Vector((0.335 - C.PEEL_ZONE_X[0], -0.006, 0.002))
    for attr in ("visible_camera", "visible_glossy", "visible_transmission"):
        if hasattr(lo_r, attr): setattr(lo_r, attr, False)
    col.objects.link(lo_r)
    lo_r.parent = rupt_root
    for fi, watts in (
        (1, 0.0), (f_col - 6, 0.0), (f_col + 2, 2.0), (960, 3.0),
        (f_blg, 5.0), (f_pel - 2, 6.5), (f_pel, 26.0), (f_pel + 10, 22.0),
        (1258, 14.0), (f_pel + 62, 4.5), (f_pel + 92, 0.6), (1326, 0.0), (C.TOTAL_FRAMES, 0.0),
    ):
        ld_r.energy = float(watts)
        ld_r.keyframe_insert("energy", frame=fi)
    SA.set_fcurve_interp(ld_r, interp="BEZIER")

    # Chamber ignition light strictly inside brass cavity & camera/glossy invisible -> ZERO white semi-circle orb!
    ld_c = bpy.data.lights.new("Light_Chamber_Blast_Flash", type="POINT")
    ld_c.color, ld_c.shadow_soft_size = (1.0, 0.30, 0.008), 0.003
    ld_c.use_custom_distance, ld_c.cutoff_distance = True, 0.055
    lo_c = bpy.data.objects.new("Light_Chamber_Blast_Flash", ld_c)
    lo_c.rotation_mode = "XYZ"
    lo_c.location = Vector((-0.112 - PIVOT_X, -0.002, 0.000))
    for attr in ("visible_camera", "visible_glossy", "visible_transmission"):
        if hasattr(lo_c, attr): setattr(lo_c, attr, False)
    col.objects.link(lo_c)
    lo_c.parent = vfx_root
    for fi, watts in (
        (1, 0.0), (f_fire - 4, 0.0), (f_fire + 4, 2.0), (330, 1.6),
        (470, 0.6), (540, 0.0), (C.TOTAL_FRAMES, 0.0),
    ):
        ld_c.energy = float(watts)
        ld_c.keyframe_insert("energy", frame=fi)
    SA.set_fcurve_interp(ld_c, interp="BEZIER")
    return {"rupture_flash": lo_r, "chamber_flash": lo_c}


def build_rupture_climax_vfx(col: Any, mats: dict[str, Any], rupt_root: Any) -> dict[str, Any]:
    """AgX molten amber-gold rupture blast feathered around thick curling steel petals + soot, shrapnel & mud spray."""
    f_col, f_blg, f_pel = C.EV["headon_gas_collision"], C.EV["steel_bulge_groan"], C.EV["banana_peel_rupture"]

    # 1. In-bore Overpressure Fireball ONLY for f<f_pel (keeps locked frame 0960 100% untouched!)
    fb = link_vfx(col, "VFX_Overpressure_Fireball", displaced_organic_blob(0.019, 0.0033, subdiv=5, freq=6.4, amp=0.14), mats["trapped_gas_overpressure"], rupt_root)
    fb.location = Vector((0.340 - C.PEEL_ZONE_X[0], 0.0, 0.0))
    fb_keys = (
        (f_col - 4,  0.22, 0.25, 0.0), (f_col + 12, 0.85, 0.92, 0.0), (960, 0.95, 0.98, 0.0),
        (f_blg, 1.05, 1.00, 0.0), (f_pel - 1, 1.15, 1.02, 0.0),
    )
    for fi, sx, syz, rx in fb_keys:
        fb.scale = (sx, syz, syz); fb.rotation_euler = Euler((rx, 0.0, 0.0), "XYZ")
        fb.keyframe_insert("scale", frame=fi); fb.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(fb, interp="BEZIER")
    SA.keyframe_visibility(fb, ((f_col - 4, f_pel - 1),), total_frames=C.TOTAL_FRAMES)

    # 2. Smooth 3-Shell Feathered AgX Molten Blast Plume (amp<=0.13 so |dot(N,I)|^2.4 feathers to exact 0.0 alpha!)
    seam_jets: list[Any] = []
    shell_specs = (
        ("VFX_BlastFire_InnerCore", "blast_fire_core",  0.038, 0.019, 4.4, 0.09, (0.068,  0.000,  0.000),  0.45),
        ("VFX_BlastFire_MidFlame",  "blast_fire_mid",   0.060, 0.032, 3.8, 0.12, (0.088,  0.002,  0.002), -0.60),
        ("VFX_BlastFire_OuterSoot", "blast_fire_outer", 0.082, 0.046, 3.2, 0.13, (0.106, -0.003,  0.003),  0.75),
    )
    for nm, mkey, rx, ryz, fq, amp, loc0, rot_s in shell_specs:
        sh_f = link_vfx(col, nm, displaced_organic_blob(rx, ryz, subdiv=5, freq=fq, amp=amp), mats[mkey], rupt_root)
        for fi, sc, dx in ((f_pel, 0.22, 0.0), (f_pel + 10, 0.80, 0.010), (1258, 1.06, 0.020), (f_pel + 62, 0.78, 0.034), (f_pel + 84, 0.30, 0.044)):
            sh_f.location = Vector((loc0[0] + dx, loc0[1], loc0[2]))
            sh_f.scale = (sc * 1.08, sc * 0.96, sc * 1.02)
            sh_f.rotation_euler = Euler((rot_s * sc, 0.18 * sc, -0.22 * sc), "XYZ")
            sh_f.keyframe_insert("location", frame=fi); sh_f.keyframe_insert("scale", frame=fi); sh_f.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(sh_f, interp="BEZIER")
        SA.keyframe_visibility(sh_f, ((f_pel, f_pel + 84),), total_frames=C.TOTAL_FRAMES)
        seam_jets.append(sh_f)

    # 2 smooth feathered forward flame tongues venting cleanly through upper/lower petal splits (ZERO hard cutout!)
    for idx, deg in enumerate((22.0, 202.0), start=1):
        phi = math.radians(deg)
        dvec = Vector((0.82, math.sin(phi) * 0.55, math.cos(phi) * 0.55)).normalized()
        bm_p = displaced_organic_blob(0.034, 0.017, subdiv=5, freq=4.2 + 0.5 * idx, amp=0.11)
        puff = link_vfx(col, f"VFX_Rupture_FlameTongue_{idx:02d}", bm_p, mats["blast_fire_mid"], rupt_root)
        puff.rotation_euler = dvec.to_track_quat("X", "Z").to_euler("XYZ")
        base_p = Vector((0.356 - C.PEEL_ZONE_X[0], 0.0, 0.0)) + dvec * 0.016
        for fi in (f_pel, f_pel + 10, 1258, f_pel + 62, f_pel + 84):
            u = C.smoothstep(float(f_pel), float(f_pel + 32), float(fi))
            fade = 1.0 - C.smoothstep(float(f_pel + 44), float(f_pel + 84), float(fi))
            sc = max(0.12, (0.25 + 0.80 * u) * (0.35 + 0.65 * fade))
            puff.location = base_p + dvec * (0.024 * u)
            puff.scale = (sc * 1.12, sc * 0.88, sc * 0.90)
            puff.keyframe_insert("location", frame=fi); puff.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(puff, interp="BEZIER")
        SA.keyframe_visibility(puff, ((f_pel, f_pel + 84),), total_frames=C.TOTAL_FRAMES)
        seam_jets.append(puff)

    # 3. 14 Thin Jagged Torn Steel Shrapnel Slivers (dark gunmetal outer faces + hot sheared perimeter rims)
    shrapnel: list[Any] = []
    shrap_mats = [mats["gunmetal_barrel"], mats["barrel_hot_fracture"]]
    for i in range(14):
        seam_deg = (i % 4) * 90.0 + (((i * 11) % 21) - 10) * 1.4
        phi = math.radians(seam_deg)
        dvec = Vector((0.28 + 0.42 * ((i * 5) % 7) / 6.0, math.sin(phi), math.cos(phi))).normalized()
        rad = 0.0032 + 0.0028 * ((i * 3) % 5) / 4.0
        sh = link_vfx(col, f"VFX_SteelShrapnel_{i + 1:02d}", _make_shrapnel_shard(rad, 0.0014, i + 1), shrap_mats, rupt_root, shadow=True)
        spd = 0.36 + 0.56 * ((i * 7) % 11) / 10.0
        x0 = 0.055 + 0.095 * ((i * 4) % 9) / 8.0
        for fi in (f_pel, f_pel + 10, f_pel + 24, 1258, f_pel + 64, f_pel + 98):
            dt = max(0.0, (fi - f_pel) / 60.0)
            sh.location = Vector((x0, 0.0, 0.0)) + dvec * (0.010 + spd * dt) + Vector((0.0, 0.0, -0.45 * dt * dt))
            sh.rotation_euler = Euler((dt * (14.0 + i), dt * (11.0 - 0.4 * i), dt * (9.5 + 0.6 * i)), "XYZ")
            sh.keyframe_insert("location", frame=fi); sh.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(sh, interp="BEZIER")
        SA.keyframe_visibility(sh, ((f_pel, f_pel + 100),), total_frames=C.TOTAL_FRAMES)
        shrapnel.append(sh)

    # 4. 52 Fine Flying Wet Mud Droplets & Splatter Spray Streaks + 14 Small Dark Angular Mud Clods
    droplets: list[Any] = []
    for i in range(52):
        ang = (i * 2.39996) % (2.0 * math.pi)
        spread = 0.14 + 0.52 * ((i * 7) % 13) / 12.0
        vx = 0.24 + 0.58 * ((i * 5) % 11) / 10.0
        vy, vz = math.sin(ang) * spread * 0.45, math.cos(ang) * spread + 0.08
        dvec = Vector((vx, vy, vz)).normalized()
        dlen, drad = 0.0045 + 0.0075 * ((i * 3) % 7) / 6.0, 0.0009 + 0.0013 * ((i * 9) % 5) / 4.0
        dr = link_vfx(col, f"VFX_MudDroplet_{i + 1:02d}", _make_mud_droplet(dlen, drad), mats["wet_mud_plug"], rupt_root, shadow=False)
        dr.rotation_euler = dvec.to_track_quat("X", "Z").to_euler("XYZ")
        x0 = 0.125 + 0.038 * ((i * 3) % 7) / 6.0
        for fi in (f_pel, f_pel + 14, 1258, f_pel + 64, f_pel + 108):
            dt = max(0.0, (fi - f_pel) / 60.0)
            dr.location = Vector((x0 + vx * dt, vy * dt, vz * dt - 0.52 * dt * dt))
            dr.keyframe_insert("location", frame=fi)
        SA.set_fcurve_interp(dr, interp="BEZIER")
        SA.keyframe_visibility(dr, ((f_pel, f_pel + 112),), total_frames=C.TOTAL_FRAMES)
        droplets.append(dr)

    clumps: list[Any] = []
    for i in range(14):
        ang = (i * 2.39996 + 0.6) % (2.0 * math.pi)
        spd = 0.16 + 0.34 * ((i * 7) % 11) / 10.0
        vx, vy, vz = 0.22 + 0.38 * ((i * 5) % 9) / 8.0, math.sin(ang) * spd * 0.45, math.cos(ang) * spd + 0.10
        rad = 0.0024 + 0.0026 * ((i * 3) % 7) / 6.0
        cl = link_vfx(col, f"VFX_MudClod_{i + 1:02d}", _make_angular_mud_clod(rad, i + 1), mats["splattered_range_mud"], rupt_root, shadow=True)
        for fi in (f_pel, f_pel + 16, 1258, f_pel + 70, f_pel + 112):
            dt = max(0.0, (fi - f_pel) / 60.0)
            cl.location = Vector((0.135 + vx * dt, vy * dt, vz * dt - 0.56 * dt * dt))
            cl.rotation_euler = Euler((dt * 9.0 + i, dt * 7.0, dt * 6.0), "XYZ")
            cl.keyframe_insert("location", frame=fi); cl.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(cl, interp="BEZIER")
        SA.keyframe_visibility(cl, ((f_pel, f_pel + 116),), total_frames=C.TOTAL_FRAMES)
        clumps.append(cl)

    sparks: list[Any] = []
    for i in range(44):
        seam_phi, el = math.radians((i % 4) * 90.0 + ((i * 13) % 19 - 9)), math.radians(-18.0 + 36.0 * ((i * 7) % 11) / 10.0)
        dvec = Vector((math.cos(el) * (0.45 + 0.55 * (i % 5) / 4.0), math.sin(seam_phi), math.cos(seam_phi))).normalized()
        slen, srad = 0.016 + 0.024 * ((i * 5) % 7) / 6.0, 0.00048 + 0.00028 * (i % 3)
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

    # 5 Dark Rolling Charcoal Gunsmoke Tendrils curling from open torn bore mouth (`1258` soot contrast & `1385` trail!)
    smokes: list[Any] = []
    smoke_specs = (
        (0.068,  0.008,  0.008, 0.12, 0.044), (0.092,  0.016,  0.022, 0.18, 0.056),
        (0.114, -0.010,  0.032, 0.24, 0.064), (0.128,  0.012, -0.018, 0.14, 0.048),
        (0.142, -0.014,  0.014, 0.20, 0.054),
    )
    for idx, (dx, dy, dz0, dz_spd, rad) in enumerate(smoke_specs):
        sm = link_vfx(col, f"VFX_Rupture_Smoke_{idx + 1:02d}", displaced_organic_blob(rad, rad * 1.25, subdiv=4, freq=4.2 + 0.5 * idx, amp=0.28), mats["rupture_smoke_plume"], rupt_root)
        for fi in (f_pel + 4, 1258, 1326, 1327, 1385, 1480, C.TOTAL_FRAMES):
            u = C.smoothstep(float(f_pel + 4), float(C.TOTAL_FRAMES), float(fi))
            sc = 0.52 + 1.35 * C.smoothstep(0.0, 0.35, u) + 0.45 * u
            if fi >= 1327:
                # Shift Beat 4A/4B smoke cleanly behind (+Y) & above (+Z) peeled petals so all 4 petals read razor-sharp!
                sm.location = Vector((dx + 0.042 * u + 0.045, max(0.14, dy + 0.175 + 0.015 * idx), dz0 + dz_spd * u + 0.068))
                sm.scale = (sc * 0.84, sc * 0.78, sc * 1.06)
            else:
                sm.location = Vector((dx + 0.042 * u, dy + 0.025 * math.sin(u * 5.0 + idx), dz0 + dz_spd * u))
                sm.scale = (sc, sc, sc * 1.18)
            sm.rotation_euler = Euler((0.0, 0.0, u * 1.4 + idx), "XYZ")
            sm.keyframe_insert("location", frame=fi); sm.keyframe_insert("scale", frame=fi); sm.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(sm, interp="BEZIER")
        if sm.animation_data and sm.animation_data.action:
            for fc in SA.iter_action_fcurves(sm.animation_data.action, getattr(sm.animation_data, "action_slot", None)):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) == 1326:
                        kp.interpolation = "CONSTANT"
        SA.keyframe_visibility(sm, ((f_pel + 4, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        smokes.append(sm)

    return {
        "fireball": fb, "seam_jets": seam_jets, "mach_halo": None, "shrapnel": shrapnel,
        "mud_droplets": droplets, "mud_clumps": clumps, "sparks": sparks, "smokes": smokes,
    }
