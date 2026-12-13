"""hero_bullet_barrel.py — Solid CNC Gunmetal Breech, Captive Spring, Striker & Crisp 6-Groove Rifling."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bullet_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

BARREL_SEGS = 56


def _add_cnc_bevel(obj: Any, width: float = 0.0006, segs: int = 2) -> None:
    mod = obj.modifiers.new("CNC_Bevel", "BEVEL")
    mod.width, mod.segments = float(width), int(segs)
    mod.limit_method, mod.angle_limit, mod.use_clamp_overlap = "ANGLE", math.radians(32.0), True


def _build_revolved_steel(
    name: str,
    outer_pts: list[tuple[float, float]],
    inner_pts: list[tuple[float, float]],
    mats: list[Any],
    col: Any,
    segs: int = BARREL_SEGS,
    bevel_w: float = 0.0006,
) -> Any:
    """Watertight 180-deg CNC half-section steel cylinder (`Y >= 0`, mat 0=ext, 1=bore, 2=cut)."""
    mesh = bpy.data.meshes.new(name)
    for m in mats:
        mesh.materials.append(m)

    bm = bmesh.new()
    n_p = len(outer_pts)
    o_grid: list[list[Any]] = []
    i_grid: list[list[Any]] = []
    for k in range(segs + 1):
        phi = math.pi * (k / float(segs))
        sp, cp = math.sin(phi), math.cos(phi)
        o_grid.append([bm.verts.new((x, r * sp, r * cp)) for x, r in outer_pts])
        i_grid.append([bm.verts.new((x, r * sp, r * cp)) for x, r in inner_pts])

    def _face(vs: list[Any], midx: int, smooth: bool) -> None:
        try:
            f = bm.faces.new(vs)
            f.material_index, f.smooth = midx, smooth
        except ValueError:
            pass

    for k in range(segs):
        for i in range(n_p - 1):
            _face([o_grid[k][i], o_grid[k][i + 1], o_grid[k + 1][i + 1], o_grid[k + 1][i]], 0, True)
            _face([i_grid[k][i + 1], i_grid[k][i], i_grid[k + 1][i], i_grid[k + 1][i + 1]], 1, True)
        _face([o_grid[k][0], o_grid[k + 1][0], i_grid[k + 1][0], i_grid[k][0]], 0, False)
        _face([o_grid[k + 1][-1], o_grid[k][-1], i_grid[k][-1], i_grid[k + 1][-1]], 0, False)

    for i in range(n_p - 1):
        _face([o_grid[0][i + 1], o_grid[0][i], i_grid[0][i], i_grid[0][i + 1]], 2, False)
        _face([o_grid[segs][i], o_grid[segs][i + 1], i_grid[segs][i + 1], i_grid[segs][i]], 2, False)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if bevel_w > 0.0:
        _add_cnc_bevel(obj, width=bevel_w, segs=2)
    return obj


def _build_breech_and_barrel(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Solid CNC breech block (housing captive spring at X <= -0.255), chamber & 900mm cutaway barrel."""
    r_ch_in, r_ch_out = C.CHAMBER_INNER_R, C.CHAMBER_OUTER_R
    r_groove = C.BULLET_RADIUS + 0.0022  # Deep dark blued groove floor; bright honed lands protrude boldly inward
    r_b_out = C.BARREL_OUTER_R
    r_breech_in = 0.0205
    r_striker_port = C.PIN_RADIUS + 0.0022  # Tight front breech-face port capturing spring inside bore

    # 1. Rear CNC Cutaway Breech Block (X = -0.3040 .. -0.2510, front shoulder retains spring at X <= -0.255)
    breech_o = [(-0.3040, r_ch_out + 0.004), (-0.2540, r_ch_out + 0.004), (-0.2510, r_ch_out)]
    breech_i = [(-0.3040, r_breech_in), (-0.2550, r_breech_in), (-0.2510, r_striker_port)]
    breech = _build_revolved_steel(
        "Steel_Breech_Block", breech_o, breech_i,
        [mats["barrel_ext"], mats["barrel_bore"], mats["barrel_cut"]], col, bevel_w=0.0007,
    )

    # 2. Heavy Chamber + Throat + 0.900m Cutaway Barrel (X = -0.1922 .. +0.9200)
    outer = [
        (-0.1922, r_ch_out), (-0.0150, r_ch_out), (0.0080, r_b_out + 0.002),
        (C.BARREL_START_X, r_b_out), (0.3200, r_b_out - 0.0010), (0.6800, r_b_out - 0.0020),
        (C.BARREL_END_X - 0.014, r_b_out - 0.0025), (C.BARREL_END_X - 0.004, r_b_out - 0.0045),
        (C.BARREL_END_X, r_b_out - 0.0065),
    ]
    inner = [
        (-0.1922, r_ch_in), (-0.0150, r_ch_in), (0.0020, r_ch_in - 0.0012),
        (C.BARREL_START_X, r_groove), (0.3200, r_groove), (0.6800, r_groove),
        (C.BARREL_END_X - 0.014, r_groove), (C.BARREL_END_X - 0.004, r_groove + 0.0014),
        (C.BARREL_END_X, r_groove + 0.0048),  # 11-deg recessed target muzzle crown
    ]
    barrel = _build_revolved_steel(
        "Steel_Rifled_Barrel_Cutaway", outer, inner,
        [mats["barrel_ext"], mats["barrel_bore"], mats["barrel_cut"]], col, bevel_w=0.00075,
    )

    # 3. Machined Barrel Locking Lug & Chamber Hood Step (forward of breech face for clean f=420 subtitle margin)
    mesh_l = bpy.data.meshes.new("Steel_Chamber_Locking_Lug")
    mesh_l.materials.append(mats["barrel_ext"])
    mesh_l.materials.append(mats["barrel_cut"])
    bm = bmesh.new()
    bmesh.ops.create_cube(
        bm, size=1.0,
        matrix=Matrix.Translation((-0.082, 0.036, -0.080)) @ Matrix.Diagonal((0.144, 0.070, 0.016, 1.0)),
    )
    bmesh.ops.create_cube(
        bm, size=1.0,
        matrix=Matrix.Translation((-0.088, 0.032, 0.081)) @ Matrix.Diagonal((0.156, 0.064, 0.015, 1.0)),
    )
    for f in bm.faces:
        f.material_index = 1 if f.normal.y < -0.7 else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh_l)
    bm.free()
    lug = bpy.data.objects.new("Steel_Chamber_Locking_Lug", mesh_l)
    col.objects.link(lug)
    _add_cnc_bevel(lug, width=0.0014, segs=2)

    # 4. Crisp Laser-Etched Machined Engraving `"GOYAL S MO • 9MM"` cleanly framed inside bounds (ZERO edge clipping)
    fcurve = bpy.data.curves.new("Collar_Brand_Engraving", type="FONT")
    fcurve.body = C.COLLAR_BRAND_TEXT
    fcurve.size = 0.0052
    fcurve.extrude = 0.00016
    fcurve.bevel_depth = 0.00004
    fcurve.align_x = "CENTER"
    fcurve.align_y = "CENTER"
    fcurve.materials.append(mats["stencil_brand"])
    collar_txt = bpy.data.objects.new("Steel_Collar_Branding", fcurve)
    collar_txt.location = C.COLLAR_BRAND_POS
    collar_txt.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    col.objects.link(collar_txt)

    return {"breech": breech, "barrel": barrel, "lug": lug, "collar_brand": collar_txt}


def _build_helical_rifling_lands(col: Any, mats: dict[str, Any]) -> Any:
    """Build 6 sharp, unmistakable CNC beveled helical 1:10 RH rifling lands inside dark gunmetal bore."""
    mesh = bpy.data.meshes.new("Steel_Helical_Rifling_Lands")
    mesh.materials.append(mats["barrel_bore"])   # 0: groove flank
    mesh.materials.append(mats["barrel_land"])   # 1: bright honed land crest & beveled shoulders
    mesh.materials.append(mats["barrel_cut"])    # 2: cutaway end caps

    bm = bmesh.new()
    rad_per_m = (2.0 * math.pi * C.RIFLING_TURNS) / C.BARREL_LEN
    r_base = C.BULLET_RADIUS + 0.0024   # Seated deep into dark blued groove floor
    r_shld = C.BULLET_RADIUS + 0.0001   # Crisp beveled chamfer shoulder catching specular rim light
    r_crest = C.BULLET_RADIUS - 0.0009  # Honed bright steel land crest biting deep into copper bearing belt
    hw_base, hw_shld, hw_crest = 0.225, 0.185, 0.156
    n_steps = 240
    eps_phi = 0.008

    for k in range(C.RIFLING_LANDS):
        phi0 = k * (math.tau / C.RIFLING_LANDS)
        ring_prev: list[Any] | None = None

        for s in range(n_steps + 1):
            x = SA.lerp(C.BARREL_START_X + 0.002, C.BARREL_END_X - 0.008, s / float(n_steps))
            phi_c = (phi0 - rad_per_m * (x - C.BARREL_START_X)) % math.tau
            if phi_c > math.tau - hw_base:
                phi_c -= math.tau
            p_lo, p_hi = phi_c - hw_base, phi_c + hw_base

            if not ((p_hi > eps_phi) and (p_lo < math.pi - eps_phi)):
                if ring_prev is not None:
                    try:
                        bm.faces.new(ring_prev).material_index = 2
                    except ValueError:
                        pass
                    ring_prev = None
                continue

            cs = [
                SA.clamp(phi_c - hw_base, eps_phi, math.pi - eps_phi),
                SA.clamp(phi_c - hw_shld, eps_phi, math.pi - eps_phi),
                SA.clamp(phi_c - hw_crest, eps_phi, math.pi - eps_phi),
                SA.clamp(phi_c + hw_crest, eps_phi, math.pi - eps_phi),
                SA.clamp(phi_c + hw_shld, eps_phi, math.pi - eps_phi),
                SA.clamp(phi_c + hw_base, eps_phi, math.pi - eps_phi),
            ]
            if (cs[-1] - cs[0]) < 0.025:
                ring_prev = None
                continue

            rs = (r_base, r_shld, r_crest, r_crest, r_shld, r_base)
            ring = [bm.verts.new((x, r * math.sin(c), r * math.cos(c))) for c, r in zip(cs, rs)]
            if ring_prev is None:
                try:
                    bm.faces.new(list(reversed(ring))).material_index = 2
                except ValueError:
                    pass
            else:
                for j in range(6):
                    jn = (j + 1) % 6
                    try:
                        f = bm.faces.new([ring_prev[j], ring_prev[jn], ring[jn], ring[j]])
                        # Honed bright steel on beveled shoulders + land crest (j=1,2,3); dark steel on flanks
                        f.material_index = 1 if j in (1, 2, 3) else 0
                        f.smooth = (j == 2)
                    except ValueError:
                        pass
            ring_prev = ring

        if ring_prev is not None:
            try:
                bm.faces.new(ring_prev).material_index = 2
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Steel_Helical_Rifling_Lands", mesh)
    col.objects.link(obj)
    return obj


def _build_firing_pin(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Slim hardened dark-steel cylindrical striker + captive spring strictly inside breech (`X <= -0.255`)."""
    rp = C.PIN_RADIUS
    # Exact C1 smooth hemispherical nose at local X=0.000 (ZERO 45-deg pencil cone!); shaft back to -0.140
    profile: list[tuple[float, float]] = [
        (-0.1400, 0.0135), (-0.1180, 0.0135), (-0.1140, rp + 0.0003), (-rp, rp),
    ]
    for s in range(1, 13):
        ang = (math.pi * 0.5) * (s / 12.0)
        x_tip = -rp + rp * math.sin(ang)
        r_tip = max(0.0004, rp * math.cos(ang))
        profile.append((x_tip, r_tip))

    mesh = bpy.data.meshes.new("Hardened_Firing_Pin")
    mesh.materials.append(mats["firing_pin"])
    bm = bmesh.new()
    segs = 48
    rings = [
        [bm.verts.new((x, r * math.sin(math.tau * k / segs), r * math.cos(math.tau * k / segs))) for k in range(segs)]
        for x, r in profile
    ]
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new([rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]])
            f.smooth = (i >= 3)
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    pin = bpy.data.objects.new("Hardened_Firing_Pin", mesh)
    col.objects.link(pin)

    # Captive helical return spring seated 100% INSIDE dark steel breech bore (X_world in [-0.296, -0.256])
    crv = bpy.data.curves.new("Firing_Pin_Spring", type="CURVE")
    crv.dimensions, crv.bevel_depth, crv.bevel_resolution = "3D", 0.0018, 4
    crv.materials.append(mats["firing_pin"])
    sp = crv.splines.new("POLY")
    n_pts = 96
    sp.points.add(n_pts - 1)
    for idx in range(n_pts):
        u = idx / float(n_pts - 1)
        ang = u * 6.5 * math.tau
        r_s = rp + 0.0062
        # Local origin at front breech shoulder (X_world = -0.256); extends backward (-0.040 .. 0.000)
        sp.points[idx].co = (SA.lerp(-0.040, 0.0, u), r_s * math.sin(ang), r_s * math.cos(ang), 1.0)
    spring = bpy.data.objects.new("Firing_Pin_Spring", crv)
    spring.location = (-0.2560, 0.0, 0.0)
    col.objects.link(spring)

    kfs = SA.collect_adaptive_keyframes(
        C.TOTAL_FRAMES, base_step=8,
        dense_windows=((C.EV["pin_cock"] - 2, C.EV["primer_crush"] + 10), (C.EV["pellet_pinch"] - 4, C.EV["primer_spark"] + 8)),
    )
    for f in kfs:
        px = C.firing_pin_x(float(f))
        pin.location = (px, 0.0, 0.0)
        pin.keyframe_insert("location", frame=f)
        # Compress captive spring strictly inside breech bore [-0.296, -0.256] (NEVER exits X=-0.255!)
        comp = SA.clamp((px - C.PIN_COCKED_X) / max(1e-6, C.PIN_STRIKE_X - C.PIN_COCKED_X), 0.0, 1.0)
        spring.scale = (SA.lerp(1.0, 0.64, comp), 1.0, 1.0)
        spring.keyframe_insert("scale", frame=f)
    return {"pin": pin, "spring": spring}


def build_hero_barrel(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble cutaway gunmetal breech, chamber, 6-groove beveled rifled barrel & captive-spring striker."""
    steel = _build_breech_and_barrel(col, mats)
    lands = _build_helical_rifling_lands(col, mats)
    striker = _build_firing_pin(col, mats)
    return {**steel, "rifling_lands": lands, **striker}
