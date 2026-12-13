"""hero_torpedo_vfx.py — Glassy Micro-Bubble Wake, Silky Cyan Dipole Flux, AgX Blast & Breach Foam (<= 295 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_torpedo_vfx2 as VFX2  # noqa: E402
import studio_animation as SA  # noqa: E402
import torpedo_contract as C  # noqa: E402


def make_vfx_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _hash01(seed: float) -> float:
    v = math.sin(seed * 12.9898 + 78.233) * 43758.5453
    return v - math.floor(v)


def _build_cavitation_trail(col: Any, mats: dict[str, Any], torp_root: Any) -> dict[str, Any]:
    """740 multi-scale streaming wake bubbles + dual churning cavitation cones + subtle Beat-1 marine snow."""
    det_end = int(C.EV["warhead_detonate"]) + 2
    trail_root = bpy.data.objects.new("VFX_Cavitation_Root", None)
    trail_root.parent = torp_root
    col.objects.link(trail_root)

    bm_bub = bmesh.new()
    n_tot = 740
    for i in range(n_tot):
        u_raw = C.clamp((i + _hash01(i * 1.37)) / float(n_tot), 0.0, 1.0)
        u = u_raw ** 1.28
        px = -2.82 - 12.2 * (u ** 1.26) + 0.24 * (_hash01(i * 2.71) - 0.5)
        rad_h = (0.055 + 0.62 * (u ** 1.06)) * (0.18 + 0.96 * (_hash01(i * 3.19) ** 0.72))
        ang = 2.0 * math.pi * _hash01(i * 4.53) + 6.4 * u
        py = rad_h * math.cos(ang) + 0.14 * u * (_hash01(i * 5.87) - 0.5)
        pz = rad_h * math.sin(ang) + 0.42 * (u ** 1.38) + 0.10 * (_hash01(i * 6.41) - 0.5)
        r_bub = 0.014 + 0.064 * (_hash01(i * 7.91) ** 1.85) * (1.0 - 0.18 * u)
        bmesh.ops.create_icosphere(bm_bub, subdivisions=1, radius=C.clamp(r_bub, 0.014, 0.078), matrix=Matrix.Translation((px, py, pz)))
    bubbles = make_vfx_mesh("VFX_Cavitation_Bubbles", bm_bub, mats["cavitation_bubble"], col, trail_root)

    # Dual concentric churning slipstream cones (dense bright inner vortex core + wider feathered mist wake)
    bm_cone = bmesh.new()
    uv_c = bm_cone.loops.layers.uv.new("UVMap")
    cr, cx = 36, 28
    for r0, r1, l_len in ((0.12, 0.34, 9.2), (0.20, 0.72, 12.2)):
        c_rings = []
        for ix in range(cx + 1):
            u = ix / float(cx)
            px = -2.82 - l_len * (u ** 1.25)
            rad = r0 + (r1 - r0) * (u ** 0.80) * (1.0 + 0.12 * math.sin(u * 14.0))
            zc = 0.40 * (u ** 1.38)
            c_rings.append([bm_cone.verts.new((px, rad * math.cos(2.0 * math.pi * ir / cr), zc + rad * math.sin(2.0 * math.pi * ir / cr))) for ir in range(cr)])
        for ix in range(cx):
            u0, u1 = ix / float(cx), (ix + 1) / float(cx)
            for ir in range(cr):
                ir2 = (ir + 1) % cr
                f = bm_cone.faces.new((c_rings[ix][ir], c_rings[ix][ir2], c_rings[ix + 1][ir2], c_rings[ix + 1][ir]))
                for lp, uv in zip(f.loops, ((ir / cr, u0), ((ir + 1) / cr, u0), ((ir + 1) / cr, u1), (ir / cr, u1))):
                    lp[uv_c].uv = uv
    cone = make_vfx_mesh("VFX_Cavitation_Cone", bm_cone, mats.get("cavitation_cone", mats["surface_foam"]), col, trail_root)
    ctex = bpy.data.textures.new("Tex_Cavitation_Slipstream", type="CLOUDS")
    ctex.noise_scale, ctex.noise_depth = 0.34, 3
    cdisp = cone.modifiers.new("WakeChurn", "DISPLACE"); cdisp.texture, cdisp.strength = ctex, 0.08
    csub = cone.modifiers.new("SmoothWake", "SUBSURF"); csub.levels, csub.render_levels = 1, 1

    # Subtle pelagic underwater marine snow specks drifting around Beat 1 depth corridor (strictly ray-clear & shadowless)
    bm_ms = bmesh.new()
    for i in range(240):
        sx = C.lerp(-38.0, 6.0, _hash01(i * 1.73 + 0.4))
        sy = C.lerp(-8.0, 12.0, _hash01(i * 3.11 + 1.2))
        if abs(sy) < 1.6:
            sy += 2.2 if sy >= 0.0 else -2.2
        sz = C.lerp(-15.5, -5.5, _hash01(i * 5.29 + 2.1))
        rb = 0.010 + 0.016 * (_hash01(i * 8.43) ** 1.6)
        bmesh.ops.create_icosphere(bm_ms, subdivisions=1, radius=rb, matrix=Matrix.Translation((sx, sy, sz)))
    marine_snow = make_vfx_mesh("VFX_Subsea_MarineSnow", bm_ms, mats.get("marine_snow", mats["cavitation_bubble"]), col, None)
    marine_snow.location = Vector((0.0, 0.0, 0.0)); marine_snow.keyframe_insert("location", frame=1)
    marine_snow.location = Vector((-1.4, 0.2, 0.6)); marine_snow.keyframe_insert("location", frame=660)
    SA.set_fcurve_interp(marine_snow, "LINEAR", data_paths=("location",))

    for fi in range(1, det_end + 1, 6):
        trail_root.rotation_euler = Euler((fi * 0.24, 0.0, 0.0), "XYZ")
        trail_root.keyframe_insert("rotation_euler", frame=fi)
    SA.keyframe_visibility(bubbles, [(1, det_end)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(cone, [(1, det_end)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(marine_snow, [(1, 660)], total_frames=C.TOTAL_FRAMES)
    return {"root": trail_root, "bubbles": bubbles, "cone": cone, "marine_snow": marine_snow}


def _build_magnetic_flux_arcs(col: Any, mats: dict[str, Any], torp_root: Any) -> dict[str, Any]:
    """14 curved tapered dipole arcs (0.004..0.007m, clamped z<=keel_dz-0.06) + boosted keel aura & concentric lock ring."""
    f0, f1 = 410, int(C.EV["warhead_detonate"])
    flux_root = bpy.data.objects.new("VFX_MagneticFlux_Root", None)
    flux_root.parent, flux_root.location = torp_root, Vector((1.76, -0.02, 0.06))
    col.objects.link(flux_root)

    keel_dz = (-7.02) - (C.TORPEDO_DET_Z + 0.06)
    z_cap = keel_dz - 0.06
    arc_objs: list[Any] = []
    dipole_specs = (
        (-0.30, -1.70, -0.38, -1.05, -0.18, 0.0044), (-0.22, -1.18, -0.60, -0.64, -0.22, 0.0054),
        (-0.14, -0.68, -0.76, -0.30, -0.16, 0.0062), ( 0.00,  0.00, -0.84,  0.00, -0.14, 0.0068),
        ( 0.14,  0.68, -0.76,  0.30, -0.16, 0.0062), ( 0.22,  1.18, -0.60,  0.64, -0.22, 0.0054),
        ( 0.30,  1.70, -0.38,  1.05, -0.18, 0.0044), (-0.26, -1.42,  0.48, -0.78,  0.18, 0.0045),
        (-0.12, -0.58,  0.68, -0.24,  0.16, 0.0056), ( 0.12,  0.58,  0.68,  0.24,  0.16, 0.0056),
        ( 0.26,  1.42,  0.48,  0.78,  0.18, 0.0045), ( 0.00,  0.00,  0.74,  0.00,  0.14, 0.0060),
        (-0.18, -0.92, -0.34, -0.46, -0.08, 0.0050), ( 0.18,  0.92, -0.34,  0.46, -0.08, 0.0050),
    )
    n_pts = 18
    for idx, (sx, bx, by, ex, ey, rad) in enumerate(dipole_specs):
        cd = bpy.data.curves.new(f"MagFlux_Dipole_{idx}", "CURVE")
        cd.dimensions, cd.bevel_depth, cd.bevel_resolution = "3D", rad, 4
        sp = cd.splines.new("BEZIER")
        sp.bezier_points.add(n_pts - 1)
        for i in range(n_pts):
            t = i / float(n_pts - 1)
            bow = max(0.0, math.sin(math.pi * t)) ** 0.90
            x = C.lerp(sx, ex, t ** 0.85) + (bx - C.lerp(sx, ex, 0.5)) * bow * 0.88
            y = C.lerp(-0.04, ey, t) + by * bow
            z = min(z_cap, z_cap * (0.08 * t + 0.92 * (max(0.0, math.sin(t * math.pi * 0.5)) ** 1.12)))
            bp = sp.bezier_points[i]
            bp.co = (x, y, z)
            bp.radius = (0.36 + 0.64 * math.sin(math.pi * t)) * (1.0 - 0.62 * (t ** 3.2))
            bp.handle_left_type = bp.handle_right_type = "AUTO"
        cd.materials.append(mats["magnetic_flux"])
        ao = bpy.data.objects.new(f"VFX_MagFlux_Dipole_{idx}", cd)
        ao.visible_shadow, ao.parent = False, flux_root
        col.objects.link(ao); arc_objs.append(ao)

    # Boosted radial cyan-amber ferromagnetic lock aura + concentric 3D lock rings seated on matte keel underside
    bm_aura = bmesh.new(); uv_l = bm_aura.loops.layers.uv.new("UVMap")
    r_au, z_au = 2.85, keel_dz - 0.052
    f_au = bm_aura.faces.new((
        bm_aura.verts.new((-r_au, -r_au * 0.78, z_au)), bm_aura.verts.new(( r_au, -r_au * 0.78, z_au)),
        bm_aura.verts.new(( r_au,  r_au * 0.78, z_au)), bm_aura.verts.new((-r_au,  r_au * 0.78, z_au)),
    ))
    for lp, uv in zip(f_au.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))): lp[uv_l].uv = uv
    aura = make_vfx_mesh("VFX_MagFlux_KeelAura", bm_aura, mats["magnetic_aura"], col, flux_root)

    ring_objs: list[Any] = []
    for r_idx, (rr, bev) in enumerate(((0.82, 0.0065), (1.48, 0.0052))):
        rc = bpy.data.curves.new(f"MagFlux_LockRing_{r_idx}", "CURVE")
        rc.dimensions, rc.bevel_depth, rc.bevel_resolution = "3D", bev, 4
        sp = rc.splines.new("POLY"); sp.use_cyclic_u = True; n_r = 40; sp.points.add(n_r - 1)
        for k in range(n_r):
            a = 2.0 * math.pi * k / float(n_r)
            sp.points[k].co = (rr * math.cos(a), rr * 0.76 * math.sin(a), keel_dz - 0.058, 1.0)
        rc.materials.append(mats["magnetic_flux"])
        ro = bpy.data.objects.new(f"VFX_MagFlux_LockRing_{r_idx}", rc)
        ro.visible_shadow, ro.parent = False, flux_root
        col.objects.link(ro); ring_objs.append(ro)

    flux_mats = [m for m in (mats.get("magnetic_flux"), mats.get("magnetic_aura")) if m is not None and m.node_tree is not None]
    for fi in sorted(set(range(f0, f1 + 1, 5)) | {f0, 450, 454, 495, 510, 636, 661, f1}):
        s = C.magnetic_flux_strength(float(fi))
        grow = 1.0 if fi >= 450 else C.smoothstep(float(f0), 450.0, float(fi))
        flux_root.scale = Vector((0.55 + 0.45 * grow, 0.55 + 0.45 * grow, 0.14 + 0.86 * grow))
        flux_root.keyframe_insert("scale", frame=fi)
        sc = 0.92 + 0.16 * math.sin((fi - f0) * 0.16)
        aura.scale = Vector((sc, sc, 1.0)); aura.keyframe_insert("scale", frame=fi)
        for r_i, ro in enumerate(ring_objs):
            rsc = 0.90 + 0.14 * math.sin((fi - f0) * 0.18 + r_i * 1.4)
            ro.scale = Vector((rsc, rsc, 1.0)); ro.keyframe_insert("scale", frame=fi)
        phase = ((fi - f0) / float(C.FPS)) * 1.15
        amb = C.smoothstep(460.0, 670.0, float(fi))
        for m in flux_mats:
            for nm, val in (("FluxStrength", s), ("FluxPhase", phase), ("TriggerAmber", amb)):
                nd = m.node_tree.nodes.get(nm)
                if nd is not None:
                    nd.outputs[0].default_value = val; nd.outputs[0].keyframe_insert("default_value", frame=fi)
    for o in (*arc_objs, aura, *ring_objs):
        SA.keyframe_visibility(o, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    return {"root": flux_root, "arcs": arc_objs, "aura": aura, "rings": ring_objs}


def _build_detonation_flash(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """1.4x billowing multi-lobe AgX molten blast + soft acoustic ripple (alpha<=0.22) + churning cavitation clouds (ZERO needles!)."""
    det_f, end_f = int(C.EV["warhead_detonate"]), int(C.EV["warhead_detonate"]) + 94
    bm_core = bmesh.new()
    for ox, oy, oz, lr in ((0.0, 0.0, 0.0, 1.0), (0.52, -0.20, -0.06, 0.72), (-0.54, 0.18, -0.10, 0.70), (0.20, 0.42, 0.04, 0.64), (-0.24, -0.38, -0.16, 0.62)):
        bmesh.ops.create_icosphere(bm_core, subdivisions=4, radius=lr, matrix=Matrix.Translation((ox, oy, oz)))
    for v in bm_core.verts:
        if v.co.z > 0.25:
            fl = 1.0 + 0.34 * ((v.co.z - 0.25) / 0.75)
            v.co.x *= fl; v.co.y *= fl; v.co.z = 0.25 + (v.co.z - 0.25) * 0.34
    core = make_vfx_mesh("VFX_Subsea_Detonation_Core", bm_core, mats["subsea_blast"], col, None)
    tex = bpy.data.textures.new("Tex_Blast_Turbulence", type="CLOUDS"); tex.noise_scale, tex.noise_depth = 0.44, 4
    disp = core.modifiers.new("OrganicDisplace", "DISPLACE"); disp.texture, disp.strength = tex, 0.36
    sub = core.modifiers.new("SmoothBlast", "SUBSURF"); sub.levels, sub.render_levels = 1, 1

    # Soft-feathered acoustic pressure ripple (low displace = smooth wave, alpha<=0.22 in shader)
    bm_comp = bmesh.new(); bmesh.ops.create_icosphere(bm_comp, subdivisions=4, radius=1.0)
    for v in bm_comp.verts:
        if v.co.z > 0.20:
            fl = 1.0 + 0.36 * ((v.co.z - 0.20) / 0.80)
            v.co.x *= fl; v.co.y *= fl; v.co.z = 0.20 + (v.co.z - 0.20) * 0.32
    comp = make_vfx_mesh("VFX_Detonation_CompressionShell", bm_comp, mats["blast_compression"], col, None)
    cdisp = comp.modifiers.new("ShockRipple", "DISPLACE"); cdisp.texture, cdisp.strength = tex, 0.07
    csub = comp.modifiers.new("SmoothShock", "SUBSURF"); csub.levels, csub.render_levels = 1, 1

    # Dense churning turbulent cavitation clouds replacing spiky burst needles
    bm_cav = bmesh.new()
    for i in range(12):
        th = 2.0 * math.pi * (i / 12.0) + 0.25 * math.sin(i * 2.3)
        rr = 0.65 + 0.45 * _hash01(i * 3.17)
        oz = C.lerp(-0.48, 0.24, _hash01(i * 5.41))
        rad_c = 0.36 + 0.28 * _hash01(i * 7.13)
        bmesh.ops.create_icosphere(bm_cav, subdivisions=3, radius=rad_c, matrix=Matrix.Translation((rr * math.cos(th), rr * 0.78 * math.sin(th), oz)))
    cav_clouds = make_vfx_mesh("VFX_Detonation_CavClouds", bm_cav, mats["toroid_froth"], col, None)
    cvdisp = cav_clouds.modifiers.new("CavCloudChurn", "DISPLACE"); cvdisp.texture, cvdisp.strength = tex, 0.28
    cvsub = cav_clouds.modifiers.new("SmoothCavCloud", "SUBSURF"); cvsub.levels, cvsub.render_levels = 1, 1

    for fi in sorted(set(range(det_f - 1, end_f + 1, 2)) | {det_f - 1, det_f, det_f + 4, 785, end_f}):
        ff = float(fi); inten = C.detonation_flash_intensity(ff); keel_z = VFX2._midships_keel_z(ff)
        u = C.clamp((fi - det_f) / 94.0, 0.0, 1.0)
        rc = (2.0 + 11.8 * (u ** 0.44)) * (0.55 + 0.45 * inten)
        sz_c = min(rc * 0.68, 7.2)
        cz_c = min(C.TORPEDO_DET_Z + 0.6, (keel_z - 0.18) - 0.72 * sz_c)
        core.location = Vector((0.0, 0.0, cz_c))
        core.scale, core.rotation_euler = Vector((rc * 1.12, rc * 1.00, sz_c)), Euler((0.0, 0.0, u * 1.2), "XYZ")
        core.keyframe_insert("location", frame=fi); core.keyframe_insert("scale", frame=fi); core.keyframe_insert("rotation_euler", frame=fi)

        rs = 2.4 + 17.0 * (u ** 0.56); sz_s = min(rs * 0.54, 6.6)
        cz_s = min(C.TORPEDO_DET_Z, (keel_z - 0.25) - 0.64 * sz_s)
        comp.location, comp.scale = Vector((0.0, 0.0, cz_s)), Vector((rs * 1.15, rs * 0.96, sz_s))
        comp.keyframe_insert("location", frame=fi); comp.keyframe_insert("scale", frame=fi)

        cc_r = 2.4 + 13.0 * (u ** 0.48); sz_cc = min(cc_r * 0.62, 6.4)
        cav_clouds.location = Vector((0.0, 0.15, min(C.TORPEDO_DET_Z, (keel_z - 0.28) - 0.58 * sz_cc)))
        cav_clouds.scale, cav_clouds.rotation_euler = Vector((cc_r * 1.16, cc_r * 0.90, sz_cc)), Euler((0.0, 0.0, -u * 0.8), "XYZ")
        cav_clouds.keyframe_insert("location", frame=fi); cav_clouds.keyframe_insert("scale", frame=fi); cav_clouds.keyframe_insert("rotation_euler", frame=fi)

    SA.keyframe_visibility(core, [(det_f, end_f)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(comp, [(det_f, det_f + 46)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(cav_clouds, [(det_f, det_f + 64)], total_frames=C.TOTAL_FRAMES)
    return {"core": core, "compression": comp, "cav_clouds": cav_clouds}


def _build_breach_air_plume(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Brief 10f snap cavitation burst (f=1704..1714) + asymmetric multi-scale underwater breach clouds confined below waterline."""
    snap_f = int(C.EV["keel_snap"])
    btex = bpy.data.textures.new("Tex_Breach_Foam", type="CLOUDS"); btex.noise_scale, btex.noise_depth = 0.34, 4

    # 1. Brief 10-frame cyan-white cavitation burst right at spine snap (f=1704..1714)
    bm_sb = bmesh.new()
    for ox, oy, oz, rr in ((0.0, -0.4, 0.0, 1.0), (-0.7, -0.2, 0.3, 0.68), (0.8, 0.1, -0.2, 0.72), (0.1, 0.5, 0.5, 0.62)):
        bmesh.ops.create_icosphere(bm_sb, subdivisions=3, radius=rr, matrix=Matrix.Translation((ox, oy, oz)))
    snap_burst = make_vfx_mesh("VFX_Snap_CavitationBurst", bm_sb, mats["spray_breakup"], col, None)
    sb_d = snap_burst.modifiers.new("SnapBurstChurn", "DISPLACE"); sb_d.texture, sb_d.strength = btex, 0.26
    for fi in range(snap_f, snap_f + 11):
        u = (fi - snap_f) / 10.0
        kz = C.SHIP_KEEL_Z + float(C.ship_hull_state(float(fi))["heave_z"])
        snap_burst.location = Vector((0.0, -0.5, kz + 1.8))
        snap_burst.scale = Vector((2.6 + 6.8 * u, 2.2 + 4.4 * u, 2.4 + 5.2 * u))
        snap_burst.keyframe_insert("location", frame=fi); snap_burst.keyframe_insert("scale", frame=fi)
    SA.keyframe_visibility(snap_burst, [(snap_f, snap_f + 10)], total_frames=C.TOTAL_FRAMES)

    # 2. Multi-scale asymmetric underwater air-bubble clouds strictly confined at/below waterline (ZERO rigid vertical cylinder!)
    bm_fc = bmesh.new()
    for i in range(16):
        u = i / 15.0
        ox = C.lerp(-1.2, 1.3, _hash01(i * 2.17 + 0.3)) * (0.45 + 0.85 * u)
        oy = C.lerp(-0.65, 0.85, _hash01(i * 4.31 + 1.1))
        oz = 0.05 + 0.68 * (u ** 0.88)
        rx = (0.34 + 0.44 * _hash01(i * 6.13)) * (0.75 + 0.55 * u)
        rz = (0.14 + 0.16 * _hash01(i * 8.27)) * (1.0 - 0.35 * u)
        xf = Matrix.Translation((ox, oy, oz)) @ Matrix.Diagonal((rx, rx * 0.78, rz, 1.0))
        bmesh.ops.create_icosphere(bm_fc, subdivisions=3, radius=1.0, matrix=xf)
    cloud = make_vfx_mesh("VFX_Breach_FoamCloud", bm_fc, mats["toroid_froth"], col, None)
    bdisp = cloud.modifiers.new("BreachChurn", "DISPLACE"); bdisp.texture, bdisp.strength = btex, 0.24
    bsub = cloud.modifiers.new("SmoothBreach", "SUBSURF"); bsub.levels, bsub.render_levels = 1, 1

    bm = bmesh.new()
    for i in range(340):
        u = C.clamp((i + _hash01(i * 1.91)) / 340.0, 0.0, 1.0)
        spread = 1.2 + 6.4 * (u ** 0.76)
        ang = 2.0 * math.pi * _hash01(i * 3.31)
        px = spread * math.cos(ang) * (0.45 + 0.65 * _hash01(i * 4.17))
        py = spread * 0.56 * math.sin(ang) + 0.25
        rb = 0.07 + 0.20 * (_hash01(i * 6.73) ** 1.55)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rb, matrix=Matrix.Translation((px, py, u)))
    plume = make_vfx_mesh("VFX_Breach_AirPlume", bm, mats["cavitation_bubble"], col, None)

    for fi in sorted(set(range(snap_f, C.TOTAL_FRAMES + 1, 8)) | {snap_f, 1740, 1840, C.TOTAL_FRAMES}):
        dt = (fi - snap_f) / float(C.FPS)
        keel_z = C.SHIP_KEEL_Z + float(C.ship_hull_state(float(fi))["heave_z"])
        buoy = C.smoothstep(0.0, 0.90, dt)
        z_bot = keel_z + 1.2
        max_h = max(2.4, (C.WATERLINE_Z - 0.35) - z_bot)
        cloud.location = Vector((0.0, 0.2, z_bot))
        cloud.scale = Vector((4.0 + 6.2 * buoy, 3.0 + 3.6 * buoy, min(max_h, 4.5 + 8.5 * buoy)))
        cloud.keyframe_insert("location", frame=fi); cloud.keyframe_insert("scale", frame=fi)
        plume.location = Vector((0.0, 0.1, z_bot - 0.4))
        plume.scale = Vector((0.95 + 0.65 * buoy, 0.90 + 0.50 * buoy, max(2.2, (C.WATERLINE_Z - 0.15) - (z_bot - 0.4))))
        plume.keyframe_insert("location", frame=fi); plume.keyframe_insert("scale", frame=fi)
    SA.keyframe_visibility(cloud, [(snap_f, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(plume, [(snap_f, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"snap_burst": snap_burst, "cloud": cloud, "plume": plume}


def build_hero_torpedo_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], torp_root: Any) -> dict[str, Any]:
    """Assemble all subsea VFX across both modular files (`hero_torpedo_vfx` + `hero_torpedo_vfx2`)."""
    out = {
        "cavitation": _build_cavitation_trail(col, mats, torp_root),
        "magnetic_flux": _build_magnetic_flux_arcs(col, mats, torp_root),
        "detonation": _build_detonation_flash(col, mats),
        "breach_plume": _build_breach_air_plume(col, mats),
    }
    out.update(VFX2.build_bubble_collapse_and_jet_vfx(col, mats, local_roots))
    return out
