"""hero_cutaway_vfx.py — 3D CNC Cutaway + Chamfer, Feathered Core Impact Flash, Single Shockwave Shell & 132 Sparks (<= 255 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import random
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import collide_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish(
    name: str, bm: Any, mats: tuple[Any, ...], col: Any, parent: Any,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), no_shadow: bool = False,
) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = loc, parent
    if no_shadow:
        obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _add_oblate_shell(
    bm: Any, rx: float, ryz: float, n_u: int, n_v: int, mat_idx: int, burst_amp: float = 0.0,
) -> None:
    """Organic radial star/burst feathered oblate spheroid core flash (solid core, ZERO flat fried-egg circles!)."""
    rings: list[list[Any]] = []
    for iv in range(n_v + 1):
        phi = -0.5 * math.pi + math.pi * (iv / float(n_v))
        cp, sp = math.cos(phi), math.sin(phi)
        xv = rx * sp
        row = []
        for iu in range(n_u):
            ang = 2.0 * math.pi * iu / float(n_u)
            star = 1.0
            if burst_amp > 0.0:
                star += burst_amp * (
                    0.32 * math.sin(11.0 * ang + 0.7) * math.cos(phi)
                    + 0.28 * math.cos(15.0 * ang - 1.3)
                    + 0.24 * math.sin(19.0 * ang + 2.1) * math.cos(2.0 * phi)
                    + 0.16 * math.cos(23.0 * ang - 0.5)
                ) * (max(0.0, cp) ** 0.7)
            r_ring = max(1e-5, ryz * cp * star)
            row.append(bm.verts.new((xv, math.cos(ang) * r_ring, math.sin(ang) * r_ring)))
        rings.append(row)
    for iv in range(n_v):
        r0, r1 = rings[iv], rings[iv + 1]
        for iu in range(n_u):
            un = (iu + 1) % n_u
            f = bm.faces.new((r0[iu], r0[un], r1[un], r1[iu]))
            f.smooth, f.material_index = True, mat_idx


def _build_cutaway_interface_assembly(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Beat 2 3D machined CNC half-section with chamfered bevel rim & tapered copper cross-section (ZERO 2D surfboard!)."""
    f0, f1 = int(C.EV["cutaway_open_start"]) + 6, int(C.EV["cutaway_close_end"]) - 4
    R_lead = C.PANCAKE_RADIUS * 0.96
    T_half = C.PANCAKE_HALF_T * 0.94
    z_top = R_lead * C.pancake_rim_lobe(0.5 * math.pi)
    z_bot = -R_lead * C.pancake_rim_lobe(-0.5 * math.pi)

    # 1. Thick blunted mushroom cross-section face at Y=-0.00025 + real 45deg CNC metallic bevel collar back into Y=+0.0007
    bm_l = bmesh.new()
    n_x, n_z = 44, 60
    grid: list[list[Any]] = []
    for iz in range(n_z + 1):
        vz = -1.0 + 2.0 * (iz / float(n_z))
        z_pt = vz * z_top if vz >= 0.0 else (-vz) * z_bot
        r_norm = C.clamp(abs(vz), 0.0, 1.0)
        x_lim = max(0.00025, C.pancake_half_x(r_norm, T_half))
        row = []
        for ix in range(n_x + 1):
            vx = -1.0 + 2.0 * (ix / float(n_x))
            # Subtle 0.7mm CNC perimeter chamfer recessing cleanly into the 3D rear bullet mass!
            edge_u = max(abs(vx), r_norm)
            y_chamfer = -0.00025 + 0.00095 * (C.smoothstep(0.92, 1.0, edge_u) ** 1.4)
            row.append(bm_l.verts.new((vx * x_lim, y_chamfer, z_pt)))
        grid.append(row)
    for iz in range(n_z):
        for ix in range(n_x):
            f = bm_l.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
            f.smooth, f.material_index = True, 0
    lead_face = _finish("Hero_Cutaway_Lead_Face", bm_l, (mats["cutaway_lead"],), col, parent)
    SA.keyframe_visibility(lead_face, [(f0, f1)], total_frames=C.TOTAL_FRAMES)

    # 2. Thin (0.55mm) machined copper jacket cross-section tapering seamlessly into 3D curled copper petals behind cut!
    bm_c = bmesh.new()
    n_cz = 48
    x_rim_mush = C.LUMP_BASE_EXTENT - 0.00035
    for sign_x in (-1.0, 1.0):
        c_rows = []
        for iz in range(n_cz + 1):
            vz = -0.84 + 1.68 * (iz / float(n_cz))
            z_pt = vz * z_top if vz >= 0.0 else (-vz) * z_bot
            r_norm = C.clamp(abs(vz), 0.0, 0.92)
            # Taper thickness cleanly toward petal tips so tips blend organically into 3D curled petals behind cut!
            tip_fade = 1.0 - 0.65 * C.smoothstep(0.68, 0.84, abs(vz))
            thick = 0.00062 * tip_fade
            if abs(z_pt) <= C.BULLET_RADIUS * 1.04:
                u_b = C.clamp(abs(z_pt) / max(1e-5, C.BULLET_RADIUS * 1.04), 0.0, 1.0)
                x_out = sign_x * C.lerp(x_rim_mush, T_half + 0.0012, u_b ** 1.4)
                x_in = x_out - sign_x * thick
            else:
                curl = 0.0016 * C.smoothstep(0.66, 0.84, abs(vz))
                x_in = sign_x * (C.pancake_half_x(r_norm, T_half) + 0.00018 + curl)
                x_out = x_in + sign_x * thick
            y_front = -0.00028 + 0.0011 * C.smoothstep(0.70, 0.84, abs(vz))
            v0 = bm_c.verts.new((x_in, y_front, z_pt))
            v1 = bm_c.verts.new((x_out, y_front, z_pt))
            v2 = bm_c.verts.new((x_out, 0.0018, z_pt))
            v3 = bm_c.verts.new((x_in, 0.0018, z_pt))
            c_rows.append((v0, v1, v2, v3))
        for iz in range(n_cz):
            a, b = c_rows[iz], c_rows[iz + 1]
            for k in range(4):
                kn = (k + 1) % 4
                vf = (a[k], a[kn], b[kn], b[k]) if sign_x > 0 else (a[kn], a[k], b[k], b[kn])
                f = bm_c.faces.new(vf)
                f.smooth, f.material_index = True, 0
    copper_rim = _finish("Hero_Cutaway_Copper_Rim", bm_c, (mats["cutaway_copper"],), col, parent)
    SA.keyframe_visibility(copper_rim, [(f0, f1)], total_frames=C.TOTAL_FRAMES)

    # 3. Ultra-fine hairline molten-gold lattice shimmer ribbon along X=0 at f=834 (ZERO milky haze!)
    bm_w = bmesh.new()
    res = bmesh.ops.create_cone(bm_w, cap_ends=True, cap_tris=False, segments=20, radius1=0.0009, radius2=0.0009, depth=(z_top - z_bot) * 0.94)
    z_mid = 0.5 * (z_top + z_bot)
    for v in res["verts"]:
        v.co = Vector((v.co.x, v.co.y * 0.20 - 0.0005, v.co.z + z_mid))
    for f in bm_w.faces:
        f.smooth = True
    weld_ribbon = _finish("VFX_ColdWeld_Seam_Flash", bm_w, (mats["weld_seam_flash"],), col, parent, no_shadow=True)
    f_w = int(C.EV["weld_lock"])
    SA.keyframe_visibility(weld_ribbon, [(f_w - 4, f_w + 26)], total_frames=C.TOTAL_FRAMES)
    for fi, sx in ((f_w - 4, 0.25), (f_w, 1.10), (f_w + 8, 0.80), (f_w + 18, 0.40), (f_w + 26, 0.10)):
        weld_ribbon.scale = (sx, 1.0, 1.0)
        weld_ribbon.keyframe_insert("scale", frame=fi)

    return {"lead_face": lead_face, "copper_rim": copper_rim, "weld_ribbon": weld_ribbon}


def _build_impact_flare_and_ring(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Organic star-burst core impact flash (ZERO flat fried-egg circles!) & razor-thin Schlieren shockwave shell."""
    f_imp = int(C.EV["impact_slam"])
    f_end = f_imp + 24

    # 1. Crisp molten-amber multi-shell incandescent core flash tightly hugging the nose-to-nose contact disc at X=0!
    bm_fl = bmesh.new()
    _add_oblate_shell(bm_fl, rx=0.0052, ryz=0.0155, n_u=64, n_v=24, mat_idx=0, burst_amp=0.14)
    _add_oblate_shell(bm_fl, rx=0.0028, ryz=0.0080, n_u=56, n_v=18, mat_idx=1, burst_amp=0.08)
    flare_obj = _finish("VFX_Impact_Radial_Flare", bm_fl, (mats["impact_flare_outer"], mats["impact_flare_core"]), col, parent, no_shadow=True)
    SA.keyframe_visibility(flare_obj, [(f_imp, f_end)], total_frames=C.TOTAL_FRAMES)
    for fi, sc in ((f_imp, 0.55), (f_imp + 2, 1.05), (f_imp + 6, 0.85), (f_imp + 14, 0.42), (f_end, 0.12)):
        flare_obj.scale = (sc, sc, sc)
        flare_obj.keyframe_insert("scale", frame=fi)

    # 2. Single razor-thin curved Schlieren shockwave shell in Y-Z plane (ONE crisp leading wave front!)
    bm_rg, n_u, n_r = bmesh.new(), 72, 16
    r_in, r_out = 0.018, 0.044
    rings_rg: list[list[Any]] = []
    for ir in range(n_r + 1):
        u = ir / float(n_r)
        rr = C.lerp(r_in, r_out, u)
        xb = 0.0022 * math.sin(math.pi * u)
        rings_rg.append([
            bm_rg.verts.new((xb, math.cos(2.0 * math.pi * iu / n_u) * rr, math.sin(2.0 * math.pi * iu / n_u) * rr))
            for iu in range(n_u)
        ])
    for ir in range(n_r):
        r0, r1 = rings_rg[ir], rings_rg[ir + 1]
        for iu in range(n_u):
            un = (iu + 1) % n_u
            bm_rg.faces.new((r0[iu], r0[un], r1[un], r1[iu])).smooth = True
    ring_obj = _finish("VFX_Pressure_Shock_Ring", bm_rg, (mats["pressure_ring"],), col, parent, no_shadow=True)
    tc_r = mats["pressure_ring"].node_tree.nodes.get("RingLocalCoord")
    if tc_r is not None:
        tc_r.object = ring_obj
    SA.keyframe_visibility(ring_obj, [(f_imp, f_imp + 34)], total_frames=C.TOTAL_FRAMES)
    for fi, sc in ((f_imp, 0.55), (f_imp + 2, 1.38), (f_imp + 8, 2.20), (f_imp + 18, 3.40), (f_imp + 34, 4.45)):
        ring_obj.scale = (1.0 + 0.15 * (sc - 0.5), sc, sc)
        ring_obj.keyframe_insert("scale", frame=fi)

    return {"flare": flare_obj, "ring": ring_obj}


def _add_spark_streak(
    name: str, p_init: Vector, vel: Vector, s_len: float, s_rad: float, f0: int, dur: int,
    mat: Any, col: Any, parent: Any,
) -> Any:
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=s_rad, radius2=s_rad * 0.18, depth=s_len)
    for v in res["verts"]:
        v.co = Vector((v.co.x, v.co.y, v.co.z - s_len * 0.45))
    for f in bm.faces:
        f.smooth = True
    so = _finish(name, bm, (mat,), col, parent, no_shadow=True)
    so.rotation_mode = "QUATERNION"
    f_end = min(C.TOTAL_FRAMES - 2, f0 + dur)
    SA.keyframe_visibility(so, [(f0, f_end)], total_frames=C.TOTAL_FRAMES)
    prev_q = None
    for fi in range(f0, f_end + 1, 3):
        t_s = (fi - f0) / float(C.FPS)
        pos = p_init + vel * t_s + Vector((0.0, 0.0, -0.5 * 0.35 * t_s * t_s))
        v_now = vel + Vector((0.0, 0.0, -0.35 * t_s))
        q = v_now.normalized().to_track_quat("Z", "Y")
        if prev_q is not None and q.dot(prev_q) < 0.0:
            q = -q
        prev_q = q.copy()
        so.location = pos
        so.rotation_quaternion = q
        fade_sc = max(0.14, 1.0 - 0.84 * ((fi - f0) / max(1.0, float(dur))))
        so.scale = (1.0, 1.0, fade_sc)
        so.keyframe_insert("location", frame=fi)
        so.keyframe_insert("rotation_quaternion", frame=fi)
        so.keyframe_insert("scale", frame=fi)
    return so


def _build_radial_spark_streaks(col: Any, mat: Any, parent: Any) -> list[Any]:
    """108 razor-thin molten impact sparks at f=224 + 52 crisp mid-crush radial spall flecks bursting at f=385!"""
    f_imp = int(C.EV["impact_slam"])
    rng, sparks = random.Random(304222), []

    n_imp = 108
    for i in range(n_imp):
        ang = (2.0 * math.pi * i / float(n_imp)) + rng.uniform(-0.08, 0.08)
        dir_v = Vector((rng.uniform(-0.24, 0.24), math.cos(ang), math.sin(ang))).normalized()
        r0 = rng.uniform(0.007, 0.036)
        vel = dir_v * rng.uniform(0.55, 1.85)
        s_len = rng.uniform(0.009, 0.034)
        s_rad = rng.uniform(0.00009, 0.00019)
        dur = rng.randint(18, 46)
        sparks.append(_add_spark_streak(f"VFX_Spark_{i:03d}", dir_v * r0, vel, s_len, s_rad, f_imp, dur, mat, col, parent))

    # P0 #3: 52 crisp hot spall flecks bursting radially from the mid-crush seam right through f=385!
    n_spall = 52
    for j in range(n_spall):
        ang = (2.0 * math.pi * j / float(n_spall)) + rng.uniform(-0.12, 0.12)
        dir_v = Vector((rng.uniform(-0.22, 0.22), math.cos(ang), math.sin(ang))).normalized()
        f_start = rng.randint(342, 384)
        r0 = rng.uniform(0.018, 0.029)
        vel = dir_v * rng.uniform(0.22, 0.72)
        s_len = rng.uniform(0.005, 0.017)
        s_rad = rng.uniform(0.00011, 0.00020)
        dur = rng.randint(26, 56)
        sparks.append(_add_spark_streak(f"VFX_CrushSpall_{j:02d}", dir_v * r0, vel, s_len, s_rad, f_start, dur, mat, col, parent))
    return sparks


def build_hero_cutaway_vfx(col: Any, mats: dict[str, Any], roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Beat 2 3D CNC cutaway + lattice flash AND Beat 1C dead-center core impact VFX & spall sparks."""
    cut = _build_cutaway_interface_assembly(col, mats, roots["crush"])
    imp = _build_impact_flare_and_ring(col, mats, roots["crush"])
    sparks = _build_radial_spark_streaks(col, mats["kinetic_spark"], roots["crush"])
    return {"cutaway": cut, "impact": imp, "sparks": sparks}
