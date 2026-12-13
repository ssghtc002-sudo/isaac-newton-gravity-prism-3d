"""hero_vfx_bubbles.py — Smooth UV 16x12 Micro-Bubble Clusters, Deformed Keel Clamping & Pre-Snap Churn (V2.4, <= 190 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA
import torpedo_contract as C


def hash01(seed: float) -> float:
    v = math.sin(seed * 12.9898 + 78.233) * 43758.5453
    return v - math.floor(v)


def curl3(x: float, y: float, z: float) -> tuple[float, float, float]:
    """Deterministic divergence-free 3D curl perturbation for natural ocean turbulence."""
    cx = math.sin(y * 1.45 + 0.5) * math.cos(z * 1.25 - 0.4) - math.cos(z * 1.65 + 1.1) * math.sin(y * 1.05)
    cy = math.sin(z * 1.35 - 0.8) * math.cos(x * 1.15 + 0.6) - math.cos(x * 1.55 - 0.3) * math.sin(z * 1.15)
    cz = math.sin(x * 1.25 + 1.3) * math.cos(y * 1.30 - 0.5) - math.cos(y * 1.60 + 0.2) * math.sin(x * 0.95)
    return cx, cy, cz


def keel_z_at(x: float, f: float) -> float:
    """Exact world Z of deformed destroyer keel underside at longitudinal coordinate `x` and frame `f`."""
    st = C.ship_hull_state(f)
    if not st["fractured"]:
        g = math.exp(-((x / 32.0) ** 2))
        dz_h = 3.40 * g - 1.35 * (1.0 - g)
        r_hinge, v_tan = 5.5, math.tan(math.radians(9.5))
        dz_s = -3.80 + (math.hypot(x, r_hinge) - r_hinge) * v_tan
        return C.SHIP_KEEL_Z + float(st["heave_z"]) + dz_h * float(st["hog_u"]) + dz_s * float(st["sag_u"])
    gap_x = float(st["bow_loc"][0])
    sink_z = float(st["bow_loc"][2])
    pitch = float(st["bow_pitch_rad"])
    dx = max(0.0, abs(x) - gap_x)
    return C.SHIP_KEEL_Z + sink_z + dx * math.tan(pitch)


def make_smooth_vfx_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any = None) -> Any:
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


def _build_unit_uvsphere(u_seg: int = 14, v_seg: int = 10) -> tuple[tuple[tuple[float, float, float], ...], tuple[tuple[int, ...], ...]]:
    verts: list[tuple[float, float, float]] = [(0.0, 0.0, 1.0)]
    for iv in range(1, v_seg):
        phi = math.pi * iv / float(v_seg)
        sp, cp = math.sin(phi), math.cos(phi)
        for iu in range(u_seg):
            th = 2.0 * math.pi * iu / float(u_seg)
            verts.append((sp * math.cos(th), sp * math.sin(th), cp))
    verts.append((0.0, 0.0, -1.0))
    bot = len(verts) - 1
    faces: list[tuple[int, ...]] = []
    for iu in range(u_seg):
        iu2 = (iu + 1) % u_seg
        faces.append((0, 1 + iu, 1 + iu2))
        r_last = 1 + (v_seg - 2) * u_seg
        faces.append((bot, r_last + iu2, r_last + iu))
    for iv in range(v_seg - 2):
        r0, r1 = 1 + iv * u_seg, 1 + (iv + 1) * u_seg
        for iu in range(u_seg):
            iu2 = (iu + 1) % u_seg
            faces.append((r0 + iu, r1 + iu, r1 + iu2, r0 + iu2))
    return tuple(verts), tuple(faces)


_UNIT_SPH_V, _UNIT_SPH_F = _build_unit_uvsphere(14, 10)


def add_smooth_micro_bubble(bm: Any, pos: tuple[float, float, float], radius: float) -> None:
    """Add a smooth UV 14x10 sphere micro-bubble in O(1) directly via bm.verts/faces (ZERO O(N^2) bmesh.ops overhead!)."""
    px, py, pz, r = float(pos[0]), float(pos[1]), float(pos[2]), float(radius)
    vs = [bm.verts.new((px + vx * r, py + vy * r, pz + vz * r)) for vx, vy, vz in _UNIT_SPH_V]
    for fi in _UNIT_SPH_F:
        bm.faces.new(tuple(vs[i] for i in fi))


def add_micro_bubble_clusters(
    bm: Any,
    centers: list[tuple[float, float, float, float]],
    per_cluster: int,
    r_min: float,
    r_max: float,
    seed_base: float,
    z_max_fn: Callable[[float], float] | None = None,
    y_min_near_top: float | None = None,
    top_band_m: float = 2.4,
) -> None:
    """Populate varied organic smooth UV 16x12 micro-bubble clusters strictly clamped below `z_max_fn(x)`."""
    idx = 0
    for ci, (cx, cy, cz, spread) in enumerate(centers):
        for j in range(per_cluster):
            s = seed_base + ci * 31.7 + j * 4.31
            th = 2.0 * math.pi * hash01(s + 0.13)
            cos_p = C.lerp(-1.0, 1.0, hash01(s + 1.47))
            sin_p = math.sqrt(max(0.0, 1.0 - cos_p * cos_p))
            rr = spread * (hash01(s + 2.83) ** 0.62)
            px = cx + rr * sin_p * math.cos(th)
            py = cy + rr * 0.72 * sin_p * math.sin(th)
            pz = cz + rr * 0.85 * cos_p
            dx, dy, dz = curl3(px * 0.45, py * 0.45, pz * 0.45)
            px += dx * spread * 0.18
            py += dy * spread * 0.14
            pz += dz * spread * 0.16
            if z_max_fn is not None:
                z_lim = z_max_fn(px)
                if pz > z_lim:
                    pz = z_lim - 0.12 - 0.65 * hash01(s + 5.19)
                if y_min_near_top is not None and pz > (z_lim - top_band_m) and py < y_min_near_top:
                    py = y_min_near_top + 0.35 + 1.4 * hash01(s + 7.73)
            rb = r_min + (r_max - r_min) * (hash01(s + 9.41) ** 2.35)
            add_smooth_micro_bubble(bm, (px, py, pz), rb)
            idx += 1


def add_debris_wake_ribbon(bm: Any, uv_l: Any, length: float, width: float, seed: float) -> None:
    """V2.6 (1740/1840): Organic undulating feathered cavitation foam trail behind tumbling debris (ZERO stiff plank edges!)."""
    nr, nz = 12, 14
    rings = []
    for iz in range(nz + 1):
        u = iz / float(nz)
        taper = max(0.0, math.sin(math.pi * C.clamp(u, 0.0, 1.0))) ** 0.72
        rad = width * (0.12 + 0.88 * taper) * (0.78 + 0.24 * math.sin(u * 7.5 + seed))
        cx = 0.28 * length * (math.sin(u * 4.8 + seed) * 0.65 + math.cos(u * 2.6 - seed) * 0.35) * u
        cy = 0.20 * length * math.cos(u * 3.9 - seed * 1.3) * u
        cz = 0.20 + length * u
        row = []
        for ir in range(nr):
            a = 2.0 * math.pi * ir / float(nr)
            fl = 1.0 + 0.30 * math.sin(3.0 * a + u * 5.8 + seed) + 0.16 * math.cos(5.0 * a - u * 4.2)
            row.append(bm.verts.new((cx + rad * fl * math.cos(a), cy + rad * fl * 0.78 * math.sin(a), cz)))
        rings.append(row)
    for iz in range(nz):
        u0, u1 = iz / float(nz), (iz + 1) / float(nz)
        for ir in range(nr):
            ir2 = (ir + 1) % nr
            f = bm.faces.new((rings[iz][ir], rings[iz][ir2], rings[iz + 1][ir2], rings[iz + 1][ir]))
            for lp, uv in zip(f.loops, ((ir / nr, u0), ((ir + 1) / nr, u0), ((ir + 1) / nr, u1), (ir / nr, u1))):
                lp[uv_l].uv = uv


def build_imploding_vortex_bm(segs: int = 64, t_segs: int = 36) -> Any:
    """V2.4 (1290 LOCKED): Asymmetric inward-imploding toroidal vortex cavity with deep concave bottom jet-entry funnel."""
    bm, loops = bmesh.new(), []
    for s in range(segs):
        th = 2.0 * math.pi * s / segs
        ct, st = math.cos(th), math.sin(th)
        asym_r = 1.0 + 0.22 * math.sin(th + 0.4) + 0.14 * math.cos(2.0 * th - 0.9) + 0.08 * math.sin(3.0 * th + 1.3)
        asym_z = 0.14 * math.sin(th - 0.6) + 0.08 * math.cos(2.0 * th + 0.8)
        ring_r = 0.88 * asym_r
        tube_r = 0.52 * (0.86 + 0.24 * math.cos(th - 0.5) + 0.14 * math.sin(3.0 * th + 0.7))
        loop = []
        for t in range(t_segs):
            ph = 2.0 * math.pi * t / t_segs
            inward = max(0.0, -math.cos(ph)) ** 1.35
            up_dimple = 0.62 * inward * (0.85 + 0.25 * math.sin(2.0 * th + 0.5))
            fold = 1.0 + 0.22 * math.sin(4.0 * ph + 3.0 * th) + 0.12 * math.cos(6.0 * ph - 2.0 * th)
            rr = max(0.24, ring_r + tube_r * fold * math.cos(ph))
            zz = tube_r * fold * 0.82 * math.sin(ph) + up_dimple + asym_z
            loop.append(bm.verts.new((rr * ct, rr * 0.82 * st, zz)))
        loops.append(loop)
    for s in range(segs):
        s2 = (s + 1) % segs
        for t in range(t_segs):
            t2 = (t + 1) % t_segs
            bm.faces.new((loops[s][t], loops[s2][t], loops[s2][t2], loops[s][t2]))
    return bm


def build_vortex_collar_bm() -> Any:
    """V2.5 (1440): Wide, softly feathered asymmetric collapsing vortex base collar around the liquid-hammer jet root."""
    bm = bmesh.new()
    specs = (
        (-2.8, 0.5,  0.3, 4.2, 2.8, 1.8,  0.18), ( 3.4, 0.7, -0.2, 4.6, 3.0, 1.9, -0.22),
        ( 0.4, 0.4, -0.6, 5.2, 3.4, 2.2,  0.08), (-5.6, 0.9,  0.8, 3.4, 2.2, 1.5,  0.32),
        ( 6.1, 0.8,  0.4, 3.2, 2.2, 1.4, -0.28), (-1.4, 0.6, -1.8, 3.8, 2.6, 1.7, -0.14),
        ( 2.2, 0.5, -1.5, 3.6, 2.4, 1.6,  0.16),
    )
    for lx, ly, lz, rx, ry, rz, tilt in specs:
        xf = Matrix.Translation((lx, ly, lz)) @ Matrix.Rotation(tilt, 4, "Y") @ Matrix.Diagonal((rx, ry, rz, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0, matrix=xf)
    return bm


def build_presnap_churn_vfx(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """V2.5 (1700): Asymmetric swept turbulent cavitation foam wisps & wispy micro-bubble turbulence streaks (ZERO symmetric 5-sphere cloud!)."""
    f0, f1 = 1520, 1720
    # 1. Asymmetric, ragged, swept cavitation foam ribbons & wisps drifting irregularly into the dark ocean
    bm_m = bmesh.new()
    wisp_specs = (
        (-6.4, 0.5, -1.4, 4.8, 1.8, 1.15,  0.34,  0.18), (-2.1, 0.3, -2.2, 4.2, 2.0, 1.35, -0.26,  0.10),
        ( 3.9, 0.6, -1.7, 5.4, 1.9, 1.20, -0.38, -0.16), ( 7.8, 0.9, -1.2, 3.6, 1.6, 1.05, -0.44,  0.22),
        (-4.8, 0.7, -3.9, 3.9, 1.7, 1.25,  0.42, -0.18), ( 1.4, 0.4, -4.3, 4.6, 2.1, 1.45, -0.22,  0.14),
        ( 5.8, 0.8, -3.5, 3.3, 1.6, 1.10, -0.48,  0.20), (-8.2, 1.0, -2.5, 3.1, 1.5, 0.95,  0.52, -0.12),
        (-1.2, 0.5, -6.2, 3.4, 1.7, 1.30,  0.28,  0.16), ( 3.1, 0.6, -5.8, 2.8, 1.5, 1.20, -0.35, -0.22),
        (-3.9, 0.8, -5.6, 2.5, 1.4, 1.05,  0.46,  0.12), ( 0.6, 0.7, -7.8, 2.4, 1.4, 1.15, -0.30,  0.18),
        ( 4.9, 1.1, -5.1, 2.2, 1.3, 0.92, -0.52, -0.15), (-5.9, 0.9, -4.8, 2.3, 1.3, 0.95,  0.58,  0.10),
    )
    for lx, ly, lz, rx, ry, rz, ry_t, rz_t in wisp_specs:
        xf = Matrix.Translation((lx, ly, lz)) @ Matrix.Rotation(rz_t, 4, "Z") @ Matrix.Rotation(ry_t, 4, "Y") @ Matrix.Diagonal((rx, ry, rz, 1.0))
        bmesh.ops.create_icosphere(bm_m, subdivisions=3, radius=1.0, matrix=xf)
    churn_mist = make_smooth_vfx_mesh(
        "VFX_PreSnap_CavitationChurn", bm_m, mats.get("presnap_churn", mats["breach_subsea_foam"]), col, None,
    )
    cdrv = bpy.data.objects.new("VFX_PreSnap_ChurnDriver", None)
    cdrv.hide_render = cdrv.hide_viewport = True
    col.objects.link(cdrv)
    ctex = bpy.data.textures.new("Tex_PreSnap_Churn", type="CLOUDS")
    ctex.noise_scale, ctex.noise_depth = 0.62, 5
    cdisp = churn_mist.modifiers.new("PreSnapChurn", "DISPLACE")
    cdisp.texture, cdisp.texture_coords, cdisp.texture_coords_object, cdisp.strength = ctex, "OBJECT", cdrv, 0.92
    csub = churn_mist.modifiers.new("SmoothPreSnap", "SUBSURF")
    csub.levels, csub.render_levels = 1, 1

    # 2. Asymmetric curved micro-bubble turbulence streaks fading smoothly into the dark ocean
    bm_b = bmesh.new()
    centers: list[tuple[float, float, float, float]] = []
    for ci in range(34):
        h1, h2, h3 = hash01(ci * 2.17 + 0.4), hash01(ci * 4.31 + 1.3), hash01(ci * 7.19 + 2.1)
        streak_t = (ci % 7) / 6.0
        arm = (ci // 7)
        cx = C.lerp(-10.8, 10.6, h1) + 1.8 * math.sin(arm * 1.9 + streak_t * 3.1)
        cy = C.lerp(-0.3, 3.8, h2)
        cz = C.lerp(-9.6, -1.0, (h3 ** 0.72)) - 1.2 * streak_t * (0.4 + 0.6 * hash01(arm * 5.1))
        centers.append((cx, cy, cz, 0.55 + 0.85 * hash01(ci * 9.83)))
    add_micro_bubble_clusters(
        bm_b, centers, per_cluster=9, r_min=0.018, r_max=0.064, seed_base=410.0,
        z_max_fn=lambda x: -0.65 + abs(x) * math.tan(math.radians(9.5)) * 0.65,
        y_min_near_top=-0.2, top_band_m=2.0,
    )
    churn_bubs = make_smooth_vfx_mesh(
        "VFX_PreSnap_MicroBubbles", bm_b, mats.get("subsea_micro_bubble", mats["cavitation_bubble"]), col, None,
    )

    for fi in sorted(set(range(f0, f1 + 1, 6)) | {f0, 1620, 1660, 1700, 1704, f1}):
        ff = float(fi)
        kz = keel_z_at(0.0, min(ff, 1703.0))
        u_in = C.smoothstep(float(f0), 1595.0, ff)
        u_out = 1.0 - C.smoothstep(1704.0, float(f1), ff)
        w = max(0.08, u_in * u_out)
        churn_mist.location = Vector((0.35 * math.sin((ff - f0) * 0.025), 0.5, kz - 0.35))
        churn_mist.scale = Vector((0.92 + 0.22 * w, 0.84 + 0.18 * w, 0.80 + 0.24 * w))
        churn_mist.keyframe_insert("location", frame=fi)
        churn_mist.keyframe_insert("scale", frame=fi)
        cdrv.location = Vector((0.40 * math.sin((ff - f0) * 0.04), 0.0, -2.8 * ((ff - f0) / float(C.FPS))))
        cdrv.keyframe_insert("location", frame=fi)

        churn_bubs.location = Vector((0.0, 0.3, kz - 0.45 + 0.35 * math.sin((ff - f0) * 0.05)))
        churn_bubs.scale = Vector((0.94 + 0.16 * w, 0.94 + 0.16 * w, 0.94 + 0.16 * w))
        churn_bubs.keyframe_insert("location", frame=fi)
        churn_bubs.keyframe_insert("scale", frame=fi)

    SA.keyframe_visibility(churn_mist, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(churn_bubs, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    return {"churn_mist": churn_mist, "churn_bubs": churn_bubs}
