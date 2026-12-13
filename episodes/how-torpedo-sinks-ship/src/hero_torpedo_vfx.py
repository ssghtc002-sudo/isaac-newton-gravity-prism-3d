"""hero_torpedo_vfx.py — Crisp Micro-Bubble Wake, Clean Dipole Flux, Feathered Detonation & Breach Spray/Smoke (V2.2, <= 335 lines)."""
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
    """1,100 crisp multi-scale helical propeller cavitation micro-bubbles + silky aerated slipstream cone + marine snow."""
    det_end = int(C.EV["warhead_detonate"]) + 2
    trail_root = bpy.data.objects.new("VFX_Cavitation_Root", None)
    trail_root.parent = torp_root
    col.objects.link(trail_root)

    bm_bub = bmesh.new()
    n_tot = 1100
    for i in range(n_tot):
        u_raw = C.clamp((i + _hash01(i * 1.37)) / float(n_tot), 0.0, 1.0)
        u = u_raw ** 1.18
        px = -2.80 - 11.8 * (u ** 1.22) + 0.18 * (_hash01(i * 2.71) - 0.5)
        # 60% locked into 4 crisp helical pump-jet blade tip-vortex ribbons; 40% fine dispersed cavitation wake
        if i % 5 < 3:
            blade_ang = (i % 4) * (0.5 * math.pi)
            ang = blade_ang + 11.5 * u + 0.32 * (_hash01(i * 4.53) - 0.5) * (0.35 + u)
            rad_h = (0.14 + 0.42 * (u ** 0.92)) * (0.82 + 0.36 * _hash01(i * 3.19))
        else:
            ang = 2.0 * math.pi * _hash01(i * 4.53) + 6.0 * u
            rad_h = (0.04 + 0.54 * (u ** 1.05)) * (_hash01(i * 3.19) ** 0.65)
        py = rad_h * math.cos(ang) + 0.10 * u * (_hash01(i * 5.87) - 0.5)
        pz = rad_h * math.sin(ang) + 0.38 * (u ** 1.35) + 0.08 * (_hash01(i * 6.41) - 0.5)
        r_bub = 0.006 + 0.030 * (_hash01(i * 7.91) ** 2.15) * (1.0 - 0.18 * u)
        bmesh.ops.create_icosphere(bm_bub, subdivisions=1, radius=C.clamp(r_bub, 0.006, 0.036), matrix=Matrix.Translation((px, py, pz)))
    bubbles = make_vfx_mesh("VFX_Cavitation_Bubbles", bm_bub, mats["cavitation_bubble"], col, trail_root)

    # Silky feathered inner slipstream mist cone
    bm_cone = bmesh.new(); uv_c = bm_cone.loops.layers.uv.new("UVMap")
    cr, cx = 32, 26
    for r0, r1, l_len in ((0.11, 0.30, 8.6), (0.18, 0.58, 11.4)):
        c_rings = []
        for ix in range(cx + 1):
            u = ix / float(cx)
            px = -2.82 - l_len * (u ** 1.24)
            rad = r0 + (r1 - r0) * (u ** 0.82) * (1.0 + 0.10 * math.sin(u * 14.0))
            zc = 0.36 * (u ** 1.35)
            c_rings.append([bm_cone.verts.new((px, rad * math.cos(2.0 * math.pi * ir / cr), zc + rad * math.sin(2.0 * math.pi * ir / cr))) for ir in range(cr)])
        for ix in range(cx):
            u0, u1 = ix / float(cx), (ix + 1) / float(cx)
            for ir in range(cr):
                ir2 = (ir + 1) % cr
                f = bm_cone.faces.new((c_rings[ix][ir], c_rings[ix][ir2], c_rings[ix + 1][ir2], c_rings[ix + 1][ir]))
                for lp, uv in zip(f.loops, ((ir / cr, u0), ((ir + 1) / cr, u0), ((ir + 1) / cr, u1), (ir / cr, u1))):
                    lp[uv_c].uv = uv
    cone = make_vfx_mesh("VFX_Cavitation_Cone", bm_cone, mats.get("cavitation_cone", mats["surface_foam"]), col, trail_root)
    ctex = bpy.data.textures.new("Tex_Cavitation_Slipstream", type="CLOUDS"); ctex.noise_scale, ctex.noise_depth = 0.34, 3
    cdisp = cone.modifiers.new("WakeChurn", "DISPLACE"); cdisp.texture, cdisp.strength = ctex, 0.06
    csub = cone.modifiers.new("SmoothWake", "SUBSURF"); csub.levels, csub.render_levels = 1, 1

    # Subtle pelagic underwater marine snow specks around Beat 1 depth corridor
    bm_ms = bmesh.new()
    for i in range(220):
        sx = C.lerp(-38.0, 6.0, _hash01(i * 1.73 + 0.4))
        sy = C.lerp(-8.0, 12.0, _hash01(i * 3.11 + 1.2))
        if abs(sy) < 1.6:
            sy += 2.2 if sy >= 0.0 else -2.2
        sz = C.lerp(-15.5, -5.5, _hash01(i * 5.29 + 2.1))
        rb = 0.009 + 0.015 * (_hash01(i * 8.43) ** 1.6)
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


def _build_keel_eddy_highlight(col: Any, mats: dict[str, Any], flux_root: Any, keel_dz: float) -> Any:
    """V2.3 (0495): Curved keel-hugging cyan eddy-current induction patch seated cleanly beneath crimson hull belly."""
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.new("UVMap")
    nx, ny = 20, 14
    grid = []
    for ix in range(nx + 1):
        u = ix / float(nx)
        px = C.lerp(-1.95, 1.95, u)
        row = []
        for iy in range(ny + 1):
            v = iy / float(ny)
            py = C.lerp(-1.35, 1.35, v)
            # Gentle concave upward curve following destroyer bilge curvature — zero flat disc or clipping!
            pz = (keel_dz - 0.14) + 0.13 * (py * py)
            row.append(bm.verts.new((px, py, pz)))
        grid.append(row)
    for ix in range(nx):
        u0, u1 = ix / float(nx), (ix + 1) / float(nx)
        for iy in range(ny):
            v0, v1 = iy / float(ny), (iy + 1) / float(ny)
            f = bm.faces.new((grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv
    return make_vfx_mesh("VFX_Keel_EddyHighlight", bm, mats["magnetic_aura"], col, flux_root)


def _build_magnetic_flux_arcs(col: Any, mats: dict[str, Any], torp_root: Any) -> dict[str, Any]:
    """V2.3 (0495): 10 soft-feathered electromagnetic dipole field loops + coaxial bloom halos + curved keel eddy highlight (ZERO stiff whisk wires!)."""
    f0, f1 = 410, int(C.EV["warhead_detonate"])
    flux_root = bpy.data.objects.new("VFX_MagneticFlux_Root", None)
    flux_root.parent, flux_root.location = torp_root, Vector((1.76, -0.02, 0.06))
    col.objects.link(flux_root)

    keel_dz = (-7.02) - (C.TORPEDO_DET_Z + 0.06)
    z_cap = keel_dz - 0.16
    arc_objs: list[Any] = []
    # Graceful asymmetric 3D dipole loops curving from coils up to kiss overhead steel keel & curling smoothly back
    dipole_specs = (
        (-0.28, -1.55, -0.34, -0.82, -0.14, 0.015), (-0.20, -1.04, -0.56, -0.44, -0.18, 0.018),
        (-0.10, -0.52, -0.72, -0.18, -0.14, 0.020), ( 0.00,  0.02, -0.78,  0.00, -0.12, 0.022),
        ( 0.10,  0.54, -0.70,  0.20, -0.14, 0.020), ( 0.20,  1.06, -0.54,  0.46, -0.18, 0.018),
        ( 0.28,  1.56, -0.32,  0.84, -0.14, 0.015), (-0.18, -0.86,  0.48, -0.36,  0.14, 0.017),
        ( 0.18,  0.88,  0.48,  0.38,  0.14, 0.017), ( 0.00,  0.00,  0.64,  0.00,  0.12, 0.019),
    )
    n_pts = 20
    halo_mat = mats.get("magnetic_flux_halo", mats["magnetic_flux"])
    for idx, (sx, bx, by, ex, ey, rad) in enumerate(dipole_specs):
        for layer, (rmul, mat_use, suffix) in enumerate(((1.0, mats["magnetic_flux"], "Core"), (3.2, halo_mat, "Halo"))):
            cd = bpy.data.curves.new(f"MagFlux_Dipole_{idx}_{suffix}", "CURVE")
            cd.dimensions, cd.bevel_depth, cd.bevel_resolution = "3D", rad * rmul, 5
            sp = cd.splines.new("BEZIER")
            sp.bezier_points.add(n_pts - 1)
            for i in range(n_pts):
                t = i / float(n_pts - 1)
                bow = max(0.0, math.sin(math.pi * t)) ** 0.88
                x = C.lerp(sx, ex, t ** 0.85) + (bx - C.lerp(sx, ex, 0.5)) * bow * 0.86
                y = C.lerp(-0.04, ey, t) + by * bow
                z = min(z_cap, z_cap * (0.06 * t + 0.94 * (max(0.0, math.sin(t * math.pi * 0.5)) ** 1.08)))
                bp = sp.bezier_points[i]
                bp.co = (x, y, z)
                bp.radius = (0.28 + 0.72 * math.sin(math.pi * t)) * (1.0 - 0.74 * (t ** 2.4))
                bp.handle_left_type = bp.handle_right_type = "AUTO"
            cd.materials.append(mat_use)
            ao = bpy.data.objects.new(f"VFX_MagFlux_Dipole_{idx}_{suffix}", cd)
            ao.visible_shadow, ao.parent = False, flux_root
            col.objects.link(ao); arc_objs.append(ao)

    eddy_patch = _build_keel_eddy_highlight(col, mats, flux_root, keel_dz)
    arc_objs.append(eddy_patch)

    flux_mats = [mats.get("magnetic_flux"), mats.get("magnetic_flux_halo"), mats.get("magnetic_aura")]
    for fi in sorted(set(range(f0, f1 + 1, 5)) | {f0, 450, 454, 495, 510, 636, 661, f1}):
        s = C.magnetic_flux_strength(float(fi))
        grow = 1.0 if fi >= 450 else C.smoothstep(float(f0), 450.0, float(fi))
        flux_root.scale = Vector((0.55 + 0.45 * grow, 0.55 + 0.45 * grow, 0.14 + 0.86 * grow))
        flux_root.keyframe_insert("scale", frame=fi)
        phase = ((fi - f0) / float(C.FPS)) * 1.15
        amb = C.smoothstep(460.0, 670.0, float(fi))
        for fm in flux_mats:
            if fm is not None and fm.node_tree is not None:
                for nm, val in (("FluxStrength", s), ("FluxPhase", phase), ("TriggerAmber", amb)):
                    nd = fm.node_tree.nodes.get(nm)
                    if nd is not None:
                        nd.outputs[0].default_value = val; nd.outputs[0].keyframe_insert("default_value", frame=fi)
    for o in arc_objs:
        SA.keyframe_visibility(o, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    return {"root": flux_root, "arcs": arc_objs, "eddy_patch": eddy_patch}


def _build_detonation_flash(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """V2.5 (0785): Rich AgX amber-gold multi-lobe plasma + wide feathered outer cavitation mist shroud (strictly below keel) + radiating UV16x12 micro-bubbles."""
    import hero_vfx_bubbles as BUB

    det_f, end_f = int(C.EV["warhead_detonate"]), int(C.EV["warhead_detonate"]) + 88

    # 1. Multi-lobe turbulent plasma fireball cluster (asymmetric billowing lobes -> rich molten AgX amber-gold core)
    bm_core = bmesh.new()
    lobe_specs = (
        ( 0.00,  0.00,  0.00, 0.72), (-0.48,  0.14,  0.12, 0.62), ( 0.52, -0.10,  0.10, 0.64),
        ( 0.16, -0.32, -0.30, 0.58), (-0.32, -0.20, -0.36, 0.56), ( 0.38,  0.24, -0.28, 0.54),
        (-0.66, -0.08, -0.10, 0.48), ( 0.68,  0.14, -0.12, 0.50), ( 0.04,  0.28,  0.18, 0.48),
        (-0.18, -0.16, -0.56, 0.46), ( 0.26, -0.06, -0.54, 0.44),
    )
    for lx, ly, lz, lr in lobe_specs:
        bmesh.ops.create_icosphere(bm_core, subdivisions=3, radius=lr, matrix=Matrix.Translation((lx, ly, lz)))
    core = make_vfx_mesh("VFX_Subsea_Detonation_Core", bm_core, mats["subsea_blast"], col, None)
    tex = bpy.data.textures.new("Tex_Blast_Turbulence", type="CLOUDS"); tex.noise_scale, tex.noise_depth = 0.44, 4
    disp = core.modifiers.new("SoftPlasmaWave", "DISPLACE"); disp.texture, disp.strength = tex, 0.44
    sub = core.modifiers.new("SmoothBlast", "SUBSURF"); sub.levels, sub.render_levels = 1, 1

    # 2. Wide irregular feathered boiling outer cavitation mist shell (ZERO tight geode rock outline!)
    bm_shroud = bmesh.new()
    shroud_lobes = (
        ( 0.00,  0.00, -0.12, 1.05), (-0.68,  0.12, -0.02, 0.84), ( 0.72, -0.10, -0.04, 0.86),
        (-0.42, -0.18, -0.56, 0.78), ( 0.46,  0.16, -0.52, 0.76), ( 0.02,  0.14, -0.78, 0.68),
        (-0.98,  0.20, -0.24, 0.62), ( 1.02, -0.16, -0.26, 0.64), (-0.24,  0.22, -0.92, 0.56),
        ( 0.32, -0.14, -0.88, 0.54),
    )
    for lx, ly, lz, lr in shroud_lobes:
        bmesh.ops.create_icosphere(bm_shroud, subdivisions=3, radius=lr, matrix=Matrix.Translation((lx, ly, lz)))
    shock_ring = make_vfx_mesh("VFX_Detonation_ShockRing", bm_shroud, mats["blast_compression"], col, None)
    stex = bpy.data.textures.new("Tex_Blast_SteamShroud", type="CLOUDS"); stex.noise_scale, stex.noise_depth = 0.56, 5
    sdisp = shock_ring.modifiers.new("SteamShroudChurn", "DISPLACE"); sdisp.texture, sdisp.strength = stex, 0.62
    ssub = shock_ring.modifiers.new("SmoothSteamShroud", "SUBSURF"); ssub.levels, ssub.render_levels = 1, 1

    # 3. Sparse radiating smooth UV 16x12 micro-bubbles around the detonation (strictly below keel, legible at wide-shot scale!)
    bm_ms = bmesh.new()
    centers: list[tuple[float, float, float, float]] = []
    for ci in range(28):
        th = 2.0 * math.pi * _hash01(ci * 2.13 + 0.3)
        cos_ph = C.lerp(-0.96, 0.36, _hash01(ci * 6.71 + 1.1))
        sin_ph = math.sqrt(max(0.0, 1.0 - cos_ph * cos_ph))
        rr = 0.92 + 0.95 * (_hash01(ci * 4.37 + 0.7) ** 0.72)
        centers.append((rr * sin_ph * math.cos(th), rr * 0.68 * sin_ph * math.sin(th) + 0.14, rr * cos_ph - 0.18, 0.24 + 0.22 * _hash01(ci * 9.1)))
    BUB.add_micro_bubble_clusters(
        bm_ms, centers, per_cluster=8, r_min=0.011, r_max=0.036, seed_base=785.0,
        z_max_fn=lambda _x: 0.32, y_min_near_top=-0.10, top_band_m=0.38,
    )
    micro_swarm = make_vfx_mesh("VFX_Detonation_MicroSwarm", bm_ms, mats.get("subsea_micro_bubble", mats["cavitation_bubble"]), col, None)

    fl_node = mats["subsea_blast"].node_tree.nodes.get("FlashIntensity") if mats.get("subsea_blast") else None
    bz_node = mats["blast_compression"].node_tree.nodes.get("BlastMaxZ") if mats.get("blast_compression") else None
    for fi in sorted(set(range(det_f - 1, end_f + 1, 2)) | {det_f - 1, det_f, det_f + 4, 785, end_f}):
        ff = float(fi); inten = C.detonation_flash_intensity(ff); keel_z = BUB.keel_z_at(0.0, ff)
        u = C.clamp((fi - det_f) / 88.0, 0.0, 1.0)
        rc = (2.5 + 8.6 * (u ** 0.42)) * (0.54 + 0.46 * inten)
        sz_c = min(rc * 0.80, 5.4)
        cz_c = min(C.TORPEDO_DET_Z - 0.5, (keel_z - 0.78) - 0.72 * sz_c)
        core.location = Vector((0.0, 0.2, cz_c))
        core.scale = Vector((rc * 1.15, rc * 0.90, sz_c))
        core.rotation_euler = Euler((0.18 * u, -0.14 * u, u * 1.15), "XYZ")
        core.keyframe_insert("location", frame=fi); core.keyframe_insert("scale", frame=fi); core.keyframe_insert("rotation_euler", frame=fi)

        rs = (4.8 + 13.8 * (u ** 0.44)) * (0.64 + 0.36 * inten)
        sz_s = min(rs * 0.72, 7.6)
        shock_ring.location = Vector((0.0, 0.35, min(C.TORPEDO_DET_Z - 1.1, (keel_z - 0.85) - 0.68 * sz_s)))
        shock_ring.scale = Vector((rs * 1.24, rs * 0.86, sz_s))
        shock_ring.rotation_euler = Euler((-0.12 * u, 0.16 * u, -u * 0.85), "XYZ")
        shock_ring.keyframe_insert("location", frame=fi); shock_ring.keyframe_insert("scale", frame=fi); shock_ring.keyframe_insert("rotation_euler", frame=fi)

        rm = 3.2 + 9.4 * (u ** 0.50)
        cz_m = min(keel_z - 0.65 - 0.48 * rm * 0.82, C.TORPEDO_DET_Z - 0.9)
        micro_swarm.location = Vector((0.0, 0.3, cz_m))
        micro_swarm.scale = Vector((rm, rm * 0.84, rm * 0.82))
        micro_swarm.keyframe_insert("location", frame=fi); micro_swarm.keyframe_insert("scale", frame=fi)

        if fl_node is not None:
            fl_node.outputs[0].default_value = max(0.08, inten * 1.04)
            fl_node.outputs[0].keyframe_insert("default_value", frame=fi)
        if bz_node is not None:
            bz_node.outputs[0].default_value = keel_z - 0.28
            bz_node.outputs[0].keyframe_insert("default_value", frame=fi)

    SA.keyframe_visibility(core, [(det_f, end_f)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(shock_ring, [(det_f, det_f + 56)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(micro_swarm, [(det_f, det_f + 78)], total_frames=C.TOTAL_FRAMES)
    return {"core": core, "shock_ring": shock_ring, "micro_swarm": micro_swarm}


def build_hero_torpedo_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], torp_root: Any) -> dict[str, Any]:
    """Assemble all subsea & split-level VFX across modular files (`hero_torpedo_vfx`, `hero_torpedo_vfx2`, `hero_breach_vfx`)."""
    import hero_breach_vfx as BREACH

    out = {
        "cavitation": _build_cavitation_trail(col, mats, torp_root),
        "magnetic_flux": _build_magnetic_flux_arcs(col, mats, torp_root),
        "detonation": _build_detonation_flash(col, mats),
        "breach_plume": BREACH.build_breach_air_plume(col, mats),
    }
    out.update(VFX2.build_bubble_collapse_and_jet_vfx(col, mats, local_roots))
    return out
