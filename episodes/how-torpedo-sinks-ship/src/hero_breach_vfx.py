"""hero_breach_vfx.py — V2.4 Breach Ocean Geyser, Dark-Teal Flooding Cascades, Sea-Spray Wisps, Irregular Cavitation Air-Burst Plume & Clamped UV16x12 Bubbles (<= 235 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_vfx_bubbles as BUB
import studio_animation as SA
import torpedo_contract as C


def _add_erupting_column(
    bm: Any, uv_l: Any, x0: float, y0: float, z0: float, height: float, r_base: float, r_top: float,
    lean_x: float, seed: float, sr: int = 28, sz: int = 20,
) -> None:
    """Build tall organic upward-erupting liquid geyser/spray plume with ragged scalloped top/bottom."""
    rings = []
    for iz in range(sz + 1):
        uz = iz / float(sz)
        rad_base = C.lerp(r_base, r_top, uz ** 0.72) * (0.86 + 0.18 * math.sin(uz * 7.0 + seed))
        xc, zc = x0 + lean_x * (uz ** 1.35), z0 + height * uz
        ring = []
        for ir in range(sr):
            ang = 2.0 * math.pi * ir / float(sr)
            flute = 1.0 + 0.24 * math.sin(5.0 * ang + seed + uz * 2.4) + 0.14 * math.cos(8.0 * ang - seed * 1.7)
            rr = rad_base * flute
            z_jag = 0.55 * (1.0 - uz) * math.sin(4.0 * ang + seed) + 0.75 * uz * math.cos(6.0 * ang - seed)
            ring.append(bm.verts.new((xc + rr * math.cos(ang), y0 + rr * 0.76 * math.sin(ang), zc + z_jag)))
        rings.append(ring)
    for iz in range(sz):
        u0, u1 = iz / float(sz), (iz + 1) / float(sz)
        for ir in range(sr):
            ir2 = (ir + 1) % sr
            f = bm.faces.new((rings[iz][ir], rings[iz][ir2], rings[iz + 1][ir2], rings[iz + 1][ir]))
            for lp, uv in zip(f.loops, ((ir / sr, u0), ((ir + 1) / sr, u0), ((ir + 1) / sr, u1), (ir / sr, u1))):
                lp[uv_l].uv = uv


def _add_flooding_cascade(
    bm: Any, uv_l: Any, x_start: float, sign_x: float, z_top: float, width_y: float, seed: float,
) -> None:
    """Build frothy dark-teal seawater sheet pouring violently into the flooded midship hull compartments."""
    nu, nv = 16, 12
    grid = []
    for iu in range(nu + 1):
        u = iu / float(nu)
        row = []
        for iv in range(nv + 1):
            v = iv / float(nv)
            px = x_start + sign_x * (u * 5.8)
            pz = z_top - 6.4 * (u ** 1.35) + 0.45 * math.sin(v * 6.0 + seed) * (0.35 + 0.65 * u)
            py = C.lerp(-width_y, width_y * 0.65, v) + 0.55 * math.cos(u * 5.0 + seed)
            row.append(bm.verts.new((px, py, pz)))
        grid.append(row)
    for iu in range(nu):
        u0, u1 = iu / float(nu), (iu + 1) / float(nu)
        for iv in range(nv):
            v0, v1 = iv / float(nv), (iv + 1) / float(nv)
            f = bm.faces.new((grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv + 1], grid[iu][iv + 1]))
            for lp, uv in zip(f.loops, ((v0, u0), (v0, u1), (v1, u1), (v1, u0))):
                lp[uv_l].uv = uv


def _add_spray_wisp_ribbon(
    bm: Any, p0: Vector, vel: Vector, length: float, width: float, seed: float,
) -> None:
    """V2.6 (1840): Soft billowing irregular sea-spray mist puff (ZERO straight diagonal needle spikes!)."""
    fwd = vel.normalized() if vel.length > 1e-5 else Vector((0.0, 0.0, 1.0))
    ref = Vector((0.0, 1.0, 0.0)) if abs(fwd.y) < 0.85 else Vector((1.0, 0.0, 0.0))
    right = fwd.cross(ref).normalized()
    up = right.cross(fwd).normalized()
    nu, nv = 10, 7
    rx, ry, rz = width * 0.85, width * 0.68, length * 0.52
    top_v = bm.verts.new(p0 + fwd * rz)
    bot_v = bm.verts.new(p0 - fwd * rz)
    rings = []
    for iv in range(1, nv):
        phi = math.pi * iv / float(nv)
        sp, cp = math.sin(phi), math.cos(phi)
        row = []
        for iu in range(nu):
            th = 2.0 * math.pi * iu / float(nu)
            puff = 1.0 + 0.22 * math.sin(2.0 * th + seed + phi * 1.8) + 0.14 * math.cos(3.0 * th - seed * 1.4)
            pt = p0 + right * (rx * puff * sp * math.cos(th)) + up * (ry * puff * sp * math.sin(th)) + fwd * (rz * cp)
            row.append(bm.verts.new(pt))
        rings.append(row)
    for iu in range(nu):
        iu2 = (iu + 1) % nu
        bm.faces.new((top_v, rings[0][iu], rings[0][iu2]))
        bm.faces.new((bot_v, rings[-1][iu2], rings[-1][iu]))
    for iv in range(len(rings) - 1):
        for iu in range(nu):
            iu2 = (iu + 1) % nu
            bm.faces.new((rings[iv][iu], rings[iv + 1][iu], rings[iv + 1][iu2], rings[iv][iu2]))


def _build_irregular_cavitation_plume_bm() -> Any:
    """V2.6 (1740/1840): Single continuous high-res organically displaced billowing cavitation plume (ZERO clustered cotton-ball spheres!)."""
    bm = bmesh.new()
    nu, nv = 56, 40
    z_mid, hz = -14.0, 8.8
    top_v = bm.verts.new((0.15, 0.55, z_mid + hz * 0.94))
    bot_v = bm.verts.new((-0.25, 0.65, z_mid - hz * 1.02))
    rings = []
    for iv in range(1, nv):
        v = iv / float(nv)
        phi = math.pi * v
        sp, cp = math.sin(phi), math.cos(phi)
        u_top = 0.5 * (1.0 + cp)
        prof = 0.94 + 0.20 * math.sin(u_top * math.pi) - 0.14 * (1.0 - u_top)
        rx_b, ry_b = 6.35 * prof, 4.35 * prof
        cx = 0.58 * math.sin(phi * 2.1 + 0.65) - 0.34 * math.cos(phi * 1.35)
        cy = 0.55 + 0.32 * math.sin(phi * 1.75 - 0.45)
        zc_base = z_mid + hz * cp
        row = []
        for iu in range(nu):
            th = 2.0 * math.pi * iu / float(nu)
            d1 = 0.14 * math.sin(2.0 * th + 1.8 * phi + 0.5) + 0.11 * math.cos(3.0 * th - 2.3 * phi + 1.1)
            d2 = 0.075 * math.sin(5.0 * th + 3.5 * phi - 0.8) + 0.05 * math.cos(7.0 * th - 4.7 * phi + 2.0)
            d3 = 0.035 * math.sin(9.0 * th + 6.1 * phi + 1.4)
            r_mod = 1.0 + (d1 + d2 + d3) * (0.28 + 0.72 * sp)
            px = cx + rx_b * sp * r_mod * math.cos(th)
            py = cy + ry_b * sp * r_mod * math.sin(th)
            dz = 0.62 * sp * (0.62 * math.sin(3.0 * th + 2.1 * phi) + 0.38 * math.cos(5.0 * th - 3.1 * phi))
            pz = min(-5.25, zc_base + dz)
            row.append(bm.verts.new((px, py, pz)))
        rings.append(row)
    for iu in range(nu):
        iu2 = (iu + 1) % nu
        bm.faces.new((top_v, rings[0][iu], rings[0][iu2]))
        bm.faces.new((bot_v, rings[-1][iu2], rings[-1][iu]))
    for iv in range(len(rings) - 1):
        for iu in range(nu):
            iu2 = (iu + 1) % nu
            bm.faces.new((rings[iv][iu], rings[iv + 1][iu], rings[iv + 1][iu2], rings[iv][iu2]))
    return bm


def _build_horizon_mist_veil(col: Any, mats: dict[str, Any]) -> Any:
    """V2.5 (1840): Soft feathered sea-mist veil behind upper deck geyser spray softening the straight ocean-horizon edge."""
    bm = bmesh.new(); uv_m = bm.loops.layers.uv.new("UVMap")
    nx, nz = 12, 8
    grid = []
    for ix in range(nx + 1):
        u = ix / float(nx)
        row = []
        for iz in range(nz + 1):
            v = iz / float(nz)
            px = C.lerp(-13.5, 13.5, u)
            py = 9.8 + 1.8 * math.cos((u - 0.5) * math.pi)
            pz = C.lerp(-1.4, 6.2, v)
            row.append(bm.verts.new((px, py, pz)))
        grid.append(row)
    for ix in range(nx):
        u0, u1 = ix / float(nx), (ix + 1) / float(nx)
        for iz in range(nz):
            v0, v1 = iz / float(nz), (iz + 1) / float(nz)
            f = bm.faces.new((grid[ix][iz], grid[ix + 1][iz], grid[ix + 1][iz + 1], grid[ix][iz + 1]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_m].uv = uv
    return BUB.make_smooth_vfx_mesh("VFX_Breach_HorizonMist", bm, mats.get("horizon_mist", mats["spray_drop"]), col, None)


def build_breach_air_plume(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """V2.6 (1740/1840): Geyser + flooding cascades + wispy mist puffs + steam volume + single continuous displaced cavitation plume + rich micro-bubbles."""
    snap_f = int(C.EV["keel_snap"])
    btex = bpy.data.textures.new("Tex_Breach_Foam", type="CLOUDS"); btex.noise_scale, btex.noise_depth = 0.44, 4
    ptex = bpy.data.textures.new("Tex_Breach_PlumeBillow", type="CLOUDS"); ptex.noise_scale, ptex.noise_depth = 0.92, 5

    bm_gey = bmesh.new(); uv_g = bm_gey.loops.layers.uv.new("UVMap")
    _add_erupting_column(bm_gey, uv_g, -0.4, 0.2, -3.5, 13.4, 1.65, 3.30, -1.4, 0.7)
    _add_erupting_column(bm_gey, uv_g,  1.3, 0.8, -2.8, 11.0, 1.35, 2.80,  1.9, 2.3)
    _add_erupting_column(bm_gey, uv_g, -1.8, 0.6, -2.4,  8.8, 1.15, 2.40, -2.3, 4.1)
    geyser = BUB.make_smooth_vfx_mesh("VFX_Breach_WhitewaterSpray", bm_gey, mats.get("geyser_spray", mats["spray_breakup"]), col, None)
    gdisp = geyser.modifiers.new("GeyserChurn", "DISPLACE"); gdisp.texture, gdisp.strength = btex, 0.42
    gsub = geyser.modifiers.new("SmoothGeyser", "SUBSURF"); gsub.levels, gsub.render_levels = 1, 1

    bm_fl = bmesh.new(); uv_f = bm_fl.loops.layers.uv.new("UVMap")
    _add_flooding_cascade(bm_fl, uv_f,  0.6, +1.0,  1.6, 3.4, 1.1)
    _add_flooding_cascade(bm_fl, uv_f, -0.6, -1.0,  1.4, 3.4, 2.9)
    _add_flooding_cascade(bm_fl, uv_f,  1.4, +1.0, -1.2, 2.8, 4.3)
    _add_flooding_cascade(bm_fl, uv_f, -1.4, -1.0, -1.4, 2.8, 5.7)
    flood_casc = BUB.make_smooth_vfx_mesh("VFX_Breach_FloodCascades", bm_fl, mats.get("flooding_cascade", mats["geyser_spray"]), col, None)
    fdisp = flood_casc.modifiers.new("FloodChurn", "DISPLACE"); fdisp.texture, fdisp.strength = btex, 0.36
    fsub = flood_casc.modifiers.new("SmoothFlood", "SUBSURF"); fsub.levels, fsub.render_levels = 1, 1

    bm_air = bmesh.new()
    for i in range(74):
        h1, h2 = BUB.hash01(i * 1.73 + 0.2), BUB.hash01(i * 3.17 + 1.4)
        h3, h4 = BUB.hash01(i * 5.29 + 2.7), BUB.hash01(i * 7.91 + 0.9)
        ang = h1 * 2.0 * math.pi
        elev = max(0.0, h2) ** 0.82
        rad = (1.1 + 5.2 * (max(0.0, elev) ** 0.78)) * (0.45 + 0.65 * h3)
        px = rad * math.cos(ang) * 1.05
        py = rad * 0.48 * math.sin(ang) + 0.9
        pz = -1.0 + 11.2 * elev - 2.9 * (max(0.0, elev) ** 2.1) + 0.85 * (h4 - 0.5)
        vel = Vector((px * 0.22, py * 0.16, 1.8 - 0.6 * elev))
        puff_len = 0.85 + 0.95 * h4
        puff_w = 0.48 + 0.68 * BUB.hash01(i * 9.43)
        _add_spray_wisp_ribbon(bm_air, Vector((px, py, pz)), vel, puff_len, puff_w, i * 1.9)
    air_spray = BUB.make_smooth_vfx_mesh("VFX_Breach_AirSpray", bm_air, mats["spray_drop"], col, None)

    bm_sm = bmesh.new(); bmesh.ops.create_icosphere(bm_sm, subdivisions=3, radius=1.0)
    smoke_plume = BUB.make_smooth_vfx_mesh("VFX_Breach_SmokePlume", bm_sm, mats["breach_smoke"], col, None)

    subsea_foam = BUB.make_smooth_vfx_mesh("VFX_Breach_SubseaFoam", _build_irregular_cavitation_plume_bm(), mats["breach_subsea_foam"], col, None)
    sf_disp = subsea_foam.modifiers.new("SubseaFoamChurn", "DISPLACE"); sf_disp.texture, sf_disp.strength = ptex, 1.05
    sf_sub = subsea_foam.modifiers.new("SmoothSubseaFoam", "SUBSURF"); sf_sub.levels, sf_sub.render_levels = 1, 1

    horizon_mist = _build_horizon_mist_veil(col, mats)

    bm_bub = bmesh.new()
    b_centers: list[tuple[float, float, float, float]] = []
    for ci in range(48):
        h1, h2, h3 = BUB.hash01(ci * 1.91 + 0.3), BUB.hash01(ci * 3.31 + 1.1), BUB.hash01(ci * 4.77 + 2.2)
        h4 = BUB.hash01(ci * 6.73 + 0.7)
        u = max(0.0, h1) ** 0.86
        ang = 2.0 * math.pi * h2
        if ci < 28:
            spread = 1.6 + 8.6 * (max(0.0, u) ** 0.72)
            cx = spread * math.cos(ang) * (0.48 + 0.65 * h3)
            cz = C.lerp(-23.0, -9.8, u)
            cy = C.lerp(-3.8, 2.4, h4) if cz < -12.6 else C.lerp(0.2, 2.6, h4)
        else:
            spread = 3.2 + 9.4 * h2
            cx = spread * math.cos(ang) * (0.55 + 0.55 * h3)
            cz = C.lerp(-27.5, -13.5, h3)
            cy = C.lerp(-3.6, 2.8, h4)
        b_centers.append((cx, cy, cz, 0.80 + 1.25 * BUB.hash01(ci * 8.19)))
    BUB.add_micro_bubble_clusters(
        bm_bub, b_centers, per_cluster=11, r_min=0.025, r_max=0.11, seed_base=1840.0,
        z_max_fn=lambda x: -7.8 if abs(x) < 3.0 else (-10.6 + (abs(x) - 3.0) * 0.22),
        y_min_near_top=0.0, top_band_m=2.4,
    )
    bubble_cloud = BUB.make_smooth_vfx_mesh("VFX_Breach_BubbleCloud", bm_bub, mats["subsea_micro_bubble"], col, None)

    for fi in sorted(set(range(snap_f, C.TOTAL_FRAMES + 1, 8)) | {snap_f, 1740, 1840, C.TOTAL_FRAMES}):
        dt = (fi - snap_f) / float(C.FPS)
        buoy = C.smoothstep(0.0, 2.3, dt)
        burst = C.smoothstep(0.0, 0.55, dt)
        geyser.location = Vector((0.0, 0.2, -2.4 + 1.0 * buoy))
        geyser.scale = Vector((0.72 + 0.42 * buoy, 0.72 + 0.36 * buoy, 0.62 + 0.56 * buoy))
        geyser.keyframe_insert("location", frame=fi); geyser.keyframe_insert("scale", frame=fi)

        flood_casc.location = Vector((0.0, -0.2, -1.6 - 2.4 * buoy))
        flood_casc.scale = Vector((0.75 + 0.48 * buoy, 0.85 + 0.25 * buoy, 0.72 + 0.45 * buoy))
        flood_casc.keyframe_insert("location", frame=fi); flood_casc.keyframe_insert("scale", frame=fi)

        air_spray.location = Vector((0.0, 0.3, -1.0 + 1.7 * buoy))
        a_s = 0.58 + 0.50 * buoy
        air_spray.scale = Vector((a_s, a_s, a_s))
        air_spray.keyframe_insert("location", frame=fi); air_spray.keyframe_insert("scale", frame=fi)

        smoke_plume.location = Vector((0.6 + 1.6 * buoy, 2.4, 4.2 + 6.4 * buoy))
        smoke_plume.scale = Vector((4.8 + 5.6 * buoy, 4.2 + 4.4 * buoy, 5.4 + 9.2 * buoy))
        smoke_plume.rotation_euler = Euler((0.0, 0.08 * buoy, 0.12 * dt), "XYZ")
        smoke_plume.keyframe_insert("location", frame=fi); smoke_plume.keyframe_insert("scale", frame=fi); smoke_plume.keyframe_insert("rotation_euler", frame=fi)

        subsea_foam.location = Vector((0.0, 0.4, -1.4 - 1.8 * buoy))
        subsea_foam.scale = Vector((0.92 + 0.24 * burst + 0.18 * buoy, 0.88 + 0.18 * burst + 0.12 * buoy, 0.90 + 0.22 * burst + 0.18 * buoy))
        subsea_foam.keyframe_insert("location", frame=fi); subsea_foam.keyframe_insert("scale", frame=fi)

        b_scl = 0.90 + 0.28 * buoy
        bubble_cloud.location = Vector((0.0, 0.3, -2.0 - 1.4 * buoy))
        bubble_cloud.scale = Vector((b_scl, b_scl, b_scl))
        bubble_cloud.keyframe_insert("location", frame=fi); bubble_cloud.keyframe_insert("scale", frame=fi)

    for o in (geyser, flood_casc, air_spray, smoke_plume, subsea_foam, bubble_cloud):
        SA.keyframe_visibility(o, [(snap_f, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(horizon_mist, [(1720, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {
        "spray_sheets": geyser, "flood_cascades": flood_casc, "air_spray": air_spray,
        "smoke_plume": smoke_plume, "subsea_foam": subsea_foam, "horizon_mist": horizon_mist, "bubble_cloud": bubble_cloud,
    }
