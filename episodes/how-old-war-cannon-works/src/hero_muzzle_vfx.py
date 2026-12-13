"""hero_muzzle_vfx.py — Solid-Muzzle AgX Molten Fireball, Volcanic-Black Soot Torus & Beat 4 Curling Smoke (<= 220 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import hero_cannon_blast_vfx as BVFX
import studio_animation as SA


def _jagged_flame_tongue(name: str, length_x: float, r_base: float, seed: float, col: Any, mat: Any, parent: Any, loc: tuple[float, float, float], rot_deg: tuple[float, float, float]) -> Any:
    """High-subdiv (4) billowing radial fireball lobe erupting from muzzle mouth (ZERO conical spear!)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        p = v.co
        u = max(0.0, min(1.0, 0.5 * (p.x + 1.0)))
        ang = math.atan2(p.z, p.y)
        billow = 1.0 + 0.34 * math.sin(ang * 4.0 + u * 9.5 + seed) + 0.22 * math.cos(ang * 7.0 - u * 14.0 + seed * 1.7)
        # Wide billowing spherical crown flaring right off muzzle mouth & curling organically (zero sharp spear tip)
        crown = (0.52 + 0.68 * math.sin(math.pi * min(0.98, 0.10 + 0.85 * u))) * billow
        lx = max(0.0, u * length_x * (0.92 + 0.20 * math.sin(ang * 3.0 + u * 6.0 + seed)))
        v.co = Vector((lx, p.y * r_base * crown, p.z * r_base * crown))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = BVFX.mesh_obj(name, bm, col, [mat], parent=parent, loc=loc, shadow=False)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    return obj


def _volcanic_soot_torus(name: str, r_maj: float, r_min: float, seed: float, col: Any, mat: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    """Thick rolling volcanic-black/charcoal gunpowder soot vortex torus expanding radially right off the solid muzzle lip."""
    bm, n_c, n_p = bmesh.new(), 56, 22
    rings = []
    for ic in range(n_c):
        th = 2.0 * math.pi * ic / float(n_c)
        row = []
        for ip in range(n_p):
            ph = 2.0 * math.pi * ip / float(n_p)
            billow = 1.0 + 0.32 * math.sin(th * 5.0 + ph * 2.0 + seed) + 0.20 * math.cos(th * 9.0 - ph * 3.0 + seed * 1.4)
            rr = r_maj + r_min * billow * math.cos(ph)
            lx = max(-0.05, r_min * 1.32 * billow * (0.45 + 0.55 * math.sin(ph)))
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
    """Solid-muzzle AgX molten amber-gold fireball + thick volcanic-black soot torus/puffs + 80 sparks & Beat 4 wisps."""
    mx0 = C.MUZZLE_X - 0.04  # Align cleanly with solid recoiled muzzle mouth at f=1054 (rx ~ -0.055)

    # 1. Blazing incandescent AgX molten amber-gold throat core surging out of solid muzzle mouth
    m_core = _jagged_flame_tongue("VFX_Muzzle_GoldCore", 0.48, 0.168, 2.3, col, mats["muzzle_core"], env_root, (mx0, 0.0, C.BORE_Z), (0.0, 0.0, 0.0))

    # 2. 6 volumetric billowing molten fireball plumes flaring forward & radially (stops 0.18m clear before ball at X=3.35m)
    tongue_specs = (
        (0.60, 0.195, (0.00,  0.00,  0.00), ( 0.0,   0.0,   0.0), 5.1),
        (0.48, 0.175, (0.01, -0.02,  0.08), ( 0.0, -26.0, -10.0), 8.4),
        (0.48, 0.175, (0.01,  0.02, -0.08), ( 0.0,  26.0,  10.0), 11.7),
        (0.42, 0.162, (0.02, -0.05, -0.05), ( 0.0,  18.0, -18.0), 15.0),
        (0.44, 0.165, (0.02,  0.06,  0.06), ( 0.0, -18.0,  20.0), 18.3),
        (0.36, 0.185, (-0.01, -0.04, 0.02), ( 0.0,  -6.0, -12.0), 21.6),
    )
    m_tongues = [
        _jagged_flame_tongue(f"VFX_Muzzle_FlameTongue_{i}", lx, rb, sd, col, mats["muzzle_flame"], env_root,
                             (mx0 + ox, oy, C.BORE_Z + oz), rot)
        for i, (lx, rb, (ox, oy, oz), rot, sd) in enumerate(tongue_specs)
    ]

    # 3. Open-front backlit volcanic gunsmoke collar framing the golden fireball (ZERO near-side -Y blob occluding fire!)
    soot_torus = _volcanic_soot_torus("VFX_Muzzle_SootTorus", 0.30, 0.155, 4.7, col, mats["volcanic_soot"], env_root, (mx0 - 0.02, 0.04, C.BORE_Z))
    puff_specs = (
        ((0.04,  0.04,  0.29), (0.22, 0.18, 0.20), 2.1),
        ((0.06,  0.05, -0.28), (0.23, 0.18, 0.19), 5.8),
        ((0.20,  0.14,  0.22), (0.24, 0.19, 0.20), 9.4),
        ((0.18,  0.12, -0.22), (0.22, 0.18, 0.19), 13.2),
        ((0.10,  0.22,  0.02), (0.24, 0.20, 0.22), 16.5),
        ((0.00, -0.04, -0.24), (0.18, 0.14, 0.16), 19.9),
    )
    soot_puffs = [
        BVFX._organic_lobe(f"VFX_Muzzle_SootPuff_{i}", 4, rads, 0.32, sd, col, mats["volcanic_soot"], env_root,
                           (mx0 + ox, oy, C.BORE_Z + oz))
        for i, ((ox, oy, oz), rads, sd) in enumerate(puff_specs)
    ]

    # 4. 80 crisp hot streaking amber sparks spraying past the tumbling wad & dark cast-iron ball
    bm_ms = bmesh.new()
    for i in range(80):
        ang = (i * 2.399963) % (2.0 * math.pi)
        dx = 0.08 + 1.08 * (((i * 0.618034) % 1.0) ** 1.05)
        spr = (0.04 + 0.42 * ((i * 0.7548) % 1.0)) * (0.28 + 0.72 * min(1.0, dx))
        vdir = Vector((dx, spr * math.cos(ang), spr * math.sin(ang))).normalized()
        rot_m = vdir.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_ms, cap_ends=True, cap_tris=False, segments=6, radius1=0.0009, radius2=0.0017,
                              depth=0.038 + 0.050 * ((i * 0.431) % 1.0), matrix=Matrix.Translation((dx, spr * math.cos(ang), spr * math.sin(ang))) @ rot_m)
    m_sparks = BVFX.mesh_obj("VFX_Muzzle_Sparks", bm_ms, col, [mats["spark_amber"]], parent=env_root, loc=(mx0 + 0.05, 0.0, C.BORE_Z), shadow=False)

    # 5. AgX warm molten amber-gold muzzle flash + riding golden rim-light behind the dark cast-iron ball
    mlight = BVFX._point_light("Light_Muzzle_Blast", (mx0 + 0.28, -0.22, C.BORE_Z + 0.06), (1.0, 0.56, 0.07), 0.16, col, env_root)
    rim_light = BVFX._point_light("Light_Ball_BlastRim", (mx0 + 0.25, -0.12, C.BORE_Z + 0.05), (1.0, 0.66, 0.10), 0.10, col, env_root)

    kfs = sorted(set(range(m_exit - 2, m_exit + 86, 3)) | {m_exit - 1, m_exit, 1050, 1054, m_exit + 18, m_exit + 45, m_exit + 84})
    for f in kfs:
        u = C.smoothstep(float(m_exit - 1), float(m_exit + 22), float(f))
        fade = 1.0 - C.smoothstep(float(m_exit + 18), float(m_exit + 82), float(f))
        _, bx = C.cannonball_pose(float(f))

        mlight.data.energy = 195.0 * C.smoothstep(float(m_exit - 1), float(m_exit + 3), float(f)) * fade
        mlight.data.keyframe_insert("energy", frame=f)

        rim_fade = C.smoothstep(float(m_exit + 1), float(m_exit + 5), float(f)) * (1.0 - C.smoothstep(float(m_exit + 16), float(m_exit + 34), float(f)))
        rim_light.location = (max(mx0 + 0.08, bx - 0.20), -0.10, C.BORE_Z + 0.05)
        rim_light.data.energy = 92.0 * rim_fade
        rim_light.keyframe_insert("location", frame=f)
        rim_light.data.keyframe_insert("energy", frame=f)

        core_sc = max(0.02, (0.68 + 0.44 * u) * (0.15 + 0.85 * fade))
        m_core.scale = (core_sc * (0.94 + 0.14 * u), core_sc * 1.06, core_sc * 1.06)
        m_core.keyframe_insert("scale", frame=f)

        for i, tg in enumerate(m_tongues):
            t_sc = max(0.02, (0.64 + 0.48 * u) * (0.12 + 0.88 * fade))
            tg.scale = (t_sc * (0.92 + 0.14 * u), t_sc * (1.02 + 0.12 * (i % 2)), t_sc * 1.04)
            tg.keyframe_insert("scale", frame=f)

        s_u = C.smoothstep(float(m_exit), float(m_exit + 54), float(f))
        soot_torus.location = (mx0 - 0.02 + 0.46 * s_u, 0.04, C.BORE_Z + 0.07 * s_u)
        soot_torus.scale = (0.74 + 0.88 * s_u, 0.84 + 1.44 * s_u, 0.84 + 1.44 * s_u)
        soot_torus.keyframe_insert("location", frame=f)
        soot_torus.keyframe_insert("scale", frame=f)

        for i, pf in enumerate(soot_puffs):
            ox, oy, oz = puff_specs[i][0]
            pf.location = (mx0 + ox * (0.75 + 1.12 * s_u) + 0.28 * s_u, oy * (0.85 + 1.08 * s_u), C.BORE_Z + oz * (0.82 + 1.24 * s_u) + 0.06 * s_u)
            p_sc = max(0.05, (0.74 + 1.12 * s_u) * (0.25 + 0.75 * fade))
            pf.scale = (p_sc, p_sc, p_sc)
            pf.keyframe_insert("location", frame=f)
            pf.keyframe_insert("scale", frame=f)

        su = C.smoothstep(float(m_exit), float(m_exit + 58), float(f))
        m_sparks.scale = (max(0.05, 0.45 + 1.05 * su), max(0.05, 0.38 + 0.95 * su), max(0.05, 0.38 + 0.95 * su))
        m_sparks.keyframe_insert("scale", frame=f)

    SA.set_fcurve_interp([m_core, *m_tongues, soot_torus, *soot_puffs, m_sparks, mlight.data, rim_light, rim_light.data], interp="BEZIER", handle_type="AUTO_CLAMPED")
    for obj in (m_core, *m_tongues, soot_torus, *soot_puffs, m_sparks, mlight, rim_light):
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
        "muzzle_core": m_core, "muzzle_fire": m_tongues, "soot_torus": soot_torus,
        "soot_puffs": soot_puffs, "muzzle_sparks": m_sparks, "smokes": outro_wisps,
    }
