"""hero_muzzle_vfx.py — Solid-Muzzle AgX Molten Fireball, Volcanic-Black Soot Torus & Beat 4 Curling Smoke (<= 220 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import hero_cannon_blast_vfx as BVFX
import studio_animation as SA


def _concentric_flame_shell(
    name: str, x_start: float, x_end: float, r_mid: float, r_rear: float, r_tip: float,
    billow_amp: float, seed: float, col: Any, mat: Any, parent: Any, loc: tuple[float, float, float],
) -> Any:
    """Single smooth subdiv-4 concentric directional ovoid/envelope with gentle low-freq swells (ZERO X-veins)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    span = max(0.05, x_end - x_start)
    for v in bm.verts:
        p = v.co
        u = max(0.0, min(1.0, 0.5 * (p.x + 1.0)))
        ang = math.atan2(p.z, p.y)
        r_unit = math.hypot(p.y, p.z)
        sw = 1.0 + billow_amp * (0.65 * math.sin(ang * 3.0 + u * 5.2 + seed) + 0.35 * math.cos(ang * 5.0 - u * 7.4 + seed * 1.4))
        # Smooth organic bell-ovoid profile: flares off muzzle lip, swells wide at mid-blast, cups smoothly around ball rear
        bell = math.sin(math.pi * (u ** 0.78))
        r_prof = (r_rear * (1.0 - u) + r_tip * u) * 0.32 + r_mid * (bell ** 0.68)
        lx = x_start + span * u * (1.0 + 0.05 * billow_amp * math.sin(ang * 2.0 + seed))
        scale_yz = (r_prof * sw / max(1e-4, r_unit)) * r_unit if r_unit > 1e-4 else 0.0
        v.co = Vector((lx, (p.y / max(1e-4, r_unit)) * scale_yz if r_unit > 1e-4 else 0.0,
                       (p.z / max(1e-4, r_unit)) * scale_yz if r_unit > 1e-4 else 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return BVFX.mesh_obj(name, bm, col, [mat], parent=parent, loc=loc, shadow=False)


def _gunsmoke_collar_torus(
    name: str, r_maj: float, r_min: float, seed: float, col: Any, mat: Any, parent: Any, loc: tuple[float, float, float],
) -> Any:
    """Billowing low-frequency displaced black-powder gunsmoke ring expanding radially around the gunport/muzzle."""
    bm, n_c, n_p = bmesh.new(), 56, 24
    rings = []
    for ic in range(n_c):
        th = 2.0 * math.pi * ic / float(n_c)
        row = []
        for ip in range(n_p):
            ph = 2.0 * math.pi * ip / float(n_p)
            billow = 1.0 + 0.22 * math.sin(th * 4.0 + ph * 2.0 + seed) + 0.14 * math.cos(th * 6.0 - ph * 2.0 + seed * 1.3)
            rr = r_maj + r_min * billow * math.cos(ph)
            lx = r_min * 1.15 * billow * (0.28 + 0.72 * math.sin(ph))
            row.append(bm.verts.new((lx, rr * math.cos(th), rr * math.sin(th))))
        rings.append(row)
    for ic in range(n_c):
        ic2 = (ic + 1) % n_c
        for ip in range(n_p):
            ip2 = (ip + 1) % n_p
            bm.faces.new((rings[ic][ip], rings[ic2][ip], rings[ic2][ip2], rings[ic][ip2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return BVFX.mesh_obj(name, bm, col, [mat], parent=parent, loc=loc, shadow=False)


def _curling_smoke_wisp(name: str, height_z: float, drift_x: float, drift_y: float, r_base: float, r_top: float, seed: float, col: Any, mat: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    """Wispy layered curling sunlit gunsmoke ribbon rising organically from hot muzzle mouth or touch-hole vent."""
    bm, n_s = bmesh.new(), 26
    pts, rads = [], []
    for i in range(n_s):
        u = i / float(n_s - 1)
        curl_x = drift_x * (u ** 1.25) + 0.075 * u * math.sin(u * 7.2 + seed)
        curl_y = drift_y * (u ** 1.15) + 0.055 * u * math.cos(u * 6.0 - seed * 0.8)
        pts.append(Vector((curl_x, curl_y, height_z * u)))
        rads.append((r_base + (r_top - r_base) * (u ** 0.72)) * (0.38 + 0.62 * math.sin(math.pi * min(0.96, 0.08 + 0.88 * u))))
    BVFX._add_tube_along(bm, pts, rads, n_rad=12, twist=0.26)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return BVFX.mesh_obj(name, bm, col, [mat], parent=parent, loc=loc, shadow=False)


def build_layered_muzzle_and_outro_vfx(col: Any, mats: dict[str, Any], hero_root: Any, env_root: Any, m_exit: int) -> dict[str, Any]:
    """3 organic concentric muzzle blast shells (Core, Mid Fire-Gas Envelope, Outer Gunsmoke Collar) + Beat 4 wisps."""
    mx0 = C.MUZZLE_X - 0.04  # Align cleanly with solid recoiled muzzle mouth at f=1054 (rx ~ -0.036)

    # Shell 1 — Inner Molten Flame Core: stretched forward along bore axis (+X) toward cannonball wake
    m_core = _concentric_flame_shell(
        "VFX_Muzzle_GoldCore", -0.02, 0.64, 0.20, 0.12, 0.055, 0.16, 2.3,
        col, mats["muzzle_core"], env_root, (mx0, 0.0, C.BORE_Z),
    )

    # Shell 2 — Mid Turbulent Fiery Flame Envelope: stretches forward right into rear slipstream of cannonball
    m_env = _concentric_flame_shell(
        "VFX_Muzzle_FireEnvelope", -0.04, 0.80, 0.31, 0.16, 0.095, 0.20, 5.7,
        col, mats["muzzle_flame"], env_root, (mx0, 0.0, C.BORE_Z),
    )

    # Shell 3 — Outer Translucent Dark Charcoal-Slate Gunpowder Smoke Halo rolling around upper/lower/rear blast fringes
    soot_torus = _gunsmoke_collar_torus("VFX_Muzzle_SootTorus", 0.37, 0.165, 4.7, col, mats["volcanic_soot"], env_root, (mx0 - 0.03, 0.06, C.BORE_Z))
    puff_specs = (
        ((-0.02,  0.14,  0.35), (0.24, 0.20, 0.21), 2.1),
        ((-0.02,  0.14, -0.34), (0.24, 0.20, 0.21), 5.8),
        (( 0.18,  0.16,  0.34), (0.26, 0.21, 0.21), 9.4),
        (( 0.18,  0.16, -0.33), (0.25, 0.20, 0.20), 13.2),
        ((-0.08,  0.12,  0.16), (0.20, 0.18, 0.18), 16.9),
        ((-0.08,  0.12, -0.17), (0.20, 0.18, 0.18), 20.5),
    )
    soot_puffs = [
        BVFX._organic_lobe(f"VFX_Muzzle_SootPuff_{i}", 4, rads, 0.24, sd, col, mats["volcanic_soot"], env_root,
                           (mx0 + ox, oy, C.BORE_Z + oz))
        for i, ((ox, oy, oz), rads, sd) in enumerate(puff_specs)
    ]

    # 88 true 3D conical ballistic fiery embers centered on cannon bore axis (+/-24 deg ABOVE & BELOW cannonball)
    rng = random.Random(17761054)
    bm_ms = bmesh.new()
    for i in range(88):
        # Guaranteed 50/50 upper & lower hemisphere balance around bore axis (+X), completely uncorrelated with distance
        az = rng.uniform(0.08, math.pi - 0.08) + (math.pi if (i % 2) else 0.0)
        theta = math.radians(3.0 + 21.0 * (rng.random() ** 0.65))
        vel_var = rng.uniform(0.76, 1.26)
        dx = (0.14 + 1.28 * (rng.random() ** 0.85)) * vel_var
        r_cone = 0.055 + dx * math.tan(theta)
        droop = -0.042 * (dx ** 1.65)
        ey = r_cone * 0.78 * math.cos(az)
        ez = r_cone * math.sin(az) + droop
        # Keep clear of cannonball interior around local dx~0.68 at f=1054
        if abs(dx - 0.68) < 0.11 and math.hypot(ey, ez) < 0.11:
            ez += 0.14 if ez >= 0.0 else -0.14
        vdir = Vector((1.0, 0.78 * math.tan(theta) * math.cos(az), math.tan(theta) * math.sin(az) - 0.068 * (dx ** 0.65))).normalized()
        rot_m = vdir.to_track_quat("Z", "Y").to_matrix().to_4x4()
        r_head = 0.0034 * rng.uniform(0.4, 1.4)
        e_len = 0.044 * rng.uniform(0.4, 1.4)
        bmesh.ops.create_cone(
            bm_ms, cap_ends=True, cap_tris=False, segments=6, radius1=r_head * 0.36, radius2=r_head,
            depth=e_len, matrix=Matrix.Translation((dx, ey, ez)) @ rot_m,
        )
    m_ember_mat = mats.get("muzzle_ember") or mats["spark_amber"]
    m_sparks = BVFX.mesh_obj("VFX_Muzzle_Sparks", bm_ms, col, [m_ember_mat], parent=env_root, loc=(mx0 + 0.04, 0.0, C.BORE_Z), shadow=False)

    # AgX warm molten amber-gold muzzle flash + crisp grazing orange rim-light on rear/left of pitted cast-iron ball
    mlight = BVFX._point_light("Light_Muzzle_Blast", (mx0 + 0.28, -0.24, C.BORE_Z + 0.05), (1.0, 0.44, 0.04), 0.18, col, env_root)
    rim_light = BVFX._point_light("Light_Ball_BlastRim", (mx0 + 0.25, 0.02, C.BORE_Z + 0.03), (1.0, 0.46, 0.04), 0.10, col, env_root)

    kfs = sorted(set(range(m_exit - 2, m_exit + 86, 3)) | {m_exit - 1, m_exit, 1050, 1053, 1054, 1055, m_exit + 18, m_exit + 45, m_exit + 84})
    for f in kfs:
        u = C.smoothstep(float(m_exit - 1), float(m_exit + 20), float(f))
        fade = 1.0 - C.smoothstep(float(m_exit + 18), float(m_exit + 82), float(f))
        _, bx = C.cannonball_pose(float(f))

        mlight.data.energy = 128.0 * C.smoothstep(float(m_exit - 1), float(m_exit + 3), float(f)) * fade
        mlight.data.keyframe_insert("energy", frame=f)

        rim_fade = C.smoothstep(float(m_exit + 1), float(m_exit + 5), float(f)) * (1.0 - C.smoothstep(float(m_exit + 16), float(m_exit + 34), float(f)))
        rim_light.location = (max(mx0 + 0.08, bx - 0.16), 0.02, C.BORE_Z + 0.03)
        rim_light.data.energy = 74.0 * rim_fade
        rim_light.keyframe_insert("location", frame=f)
        rim_light.data.keyframe_insert("energy", frame=f)

        core_sc = max(0.04, (0.76 + 0.42 * u) * (0.16 + 0.84 * fade))
        m_core.scale = (core_sc * (1.04 + 0.16 * u), core_sc * 0.96, core_sc * 0.96)
        m_core.keyframe_insert("scale", frame=f)

        # Mid envelope stretches cleanly right up to rear hemisphere of cannonball at f=1054
        env_sc = max(0.04, (0.78 + 0.44 * u) * (0.14 + 0.86 * fade))
        m_env.scale = (env_sc * (1.04 + 0.16 * u), env_sc * 0.98, env_sc * 0.98)
        m_env.keyframe_insert("scale", frame=f)

        s_u = C.smoothstep(float(m_exit), float(m_exit + 54), float(f))
        soot_torus.location = (mx0 - 0.03 + 0.34 * s_u, 0.06, C.BORE_Z + 0.04 * s_u)
        soot_torus.scale = (0.76 + 0.78 * s_u, 0.88 + 1.24 * s_u, 0.88 + 1.24 * s_u)
        soot_torus.keyframe_insert("location", frame=f)
        soot_torus.keyframe_insert("scale", frame=f)

        for i, pf in enumerate(soot_puffs):
            ox, oy, oz = puff_specs[i][0]
            pf.location = (mx0 + ox * (0.78 + 0.96 * s_u) + 0.18 * s_u, oy * (0.86 + 0.92 * s_u), C.BORE_Z + oz * (0.84 + 1.04 * s_u) + 0.04 * s_u)
            p_sc = max(0.06, (0.76 + 0.96 * s_u) * (0.30 + 0.70 * fade))
            pf.scale = (p_sc, p_sc, p_sc)
            pf.keyframe_insert("location", frame=f)
            pf.keyframe_insert("scale", frame=f)

        dt_sp = max(0.0, (float(f) - float(m_exit)) / float(C.FPS))
        su = C.smoothstep(float(m_exit), float(m_exit + 52), float(f))
        m_sparks.location = (mx0 + 0.04 + 1.55 * dt_sp, 0.0, C.BORE_Z)
        sp_sc = max(0.08, 0.76 + 0.84 * su)
        m_sparks.scale = (sp_sc, sp_sc, sp_sc)
        m_sparks.keyframe_insert("location", frame=f)
        m_sparks.keyframe_insert("scale", frame=f)

    SA.set_fcurve_interp([m_core, m_env, soot_torus, *soot_puffs, m_sparks, mlight.data, rim_light, rim_light.data], interp="BEZIER", handle_type="AUTO_CLAMPED")
    for obj in (m_core, m_env, soot_torus, *soot_puffs, m_sparks, mlight, rim_light):
        SA.keyframe_visibility(obj, [(m_exit - 1, m_exit + 82)], total_frames=C.TOTAL_FRAMES)

    # 6. Beat 4 (f=1267..1560) visible curling sunlit grey-white gunsmoke ribbons rising from BOTH muzzle mouth & touch-hole vent!
    outro_wisps: list[Any] = []
    wisp_specs = (
        ("VFX_ResidualSmoke_Muzzle_0", (C.MUZZLE_X + 0.02,  0.00, C.BORE_Z + 0.01), 1.48, 0.32,  0.14, 0.064, 0.19, 1.4),
        ("VFX_ResidualSmoke_Muzzle_1", (C.MUZZLE_X + 0.04, -0.02, C.BORE_Z + 0.02), 1.12, 0.20, -0.10, 0.048, 0.15, 4.7),
        ("VFX_ResidualSmoke_Muzzle_2", (C.MUZZLE_X + 0.01,  0.02, C.BORE_Z + 0.03), 1.72, 0.42,  0.20, 0.054, 0.21, 8.1),
        ("VFX_ResidualSmoke_Vent_0",   (C.TOUCHHOLE_X,      0.00, C.TOUCHHOLE_TOP_Z + 0.012), 1.15, 0.24,  0.10, 0.028, 0.115, 11.3),
        ("VFX_ResidualSmoke_Vent_1",   (C.TOUCHHOLE_X + 0.01, -0.01, C.TOUCHHOLE_TOP_Z + 0.014), 0.86, 0.16, -0.08, 0.022, 0.092, 14.9),
    )
    for nm, loc, hz, dx, dy, rb, rt, sd in wisp_specs:
        wp = _curling_smoke_wisp(nm, hz, dx, dy, rb, rt, sd, col, mats["residual_smoke"], hero_root, loc)
        for f in sorted(set(range(1267, C.TOTAL_FRAMES + 1, 14)) | {1267, 1478, 1485, C.TOTAL_FRAMES}):
            u = C.smoothstep(1267.0, float(C.TOTAL_FRAMES), float(f))
            wp.scale = (0.78 + 0.42 * u, 0.78 + 0.42 * u, 0.72 + 0.52 * u)
            wp.rotation_euler = Euler((0.0, 0.0, 0.24 * math.sin(u * 5.0 + sd)), "XYZ")
            wp.keyframe_insert("scale", frame=f)
            wp.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(wp, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(wp, [(1267, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        outro_wisps.append(wp)

    return {
        "muzzle_core": m_core, "muzzle_fire": [m_env], "soot_torus": soot_torus,
        "soot_puffs": soot_puffs, "muzzle_sparks": m_sparks, "smokes": outro_wisps,
    }
