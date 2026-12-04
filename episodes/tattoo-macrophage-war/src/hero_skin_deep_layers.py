"""
hero_skin_deep_layers.py — V4 'Anatomical Atlas' Deep Skin Layers (cut face `Y = C.SKIN_CUT_Y`).

Hypodermis: ~150-180 densely packed, slightly polyhedral adipocyte lobules (radical-plane flattened icospheres,
half-relief on the cut face, gap-filling deeper lobules) + thin rose septa traced along the lobule seams.
NEW below it: deep fascia membrane (Z -0.084..-0.080), skeletal muscle slab (Z -0.128..-0.084) with 40-70 wavy
fibre bundle tubes + perimysium lines, and a deep fat sliver (Z -0.144..-0.128) with ~40 packed lobules.

Attribute contract: lobule meshes carry FLOAT POINT `tmw_cell` (0..1, constant per lobule).
Material keys consumed: `adipocyte`→`hypodermis_fat`, `hypodermis_septa`→`collagen_fiber`, `deep_fascia`→
`collagen_fiber`, `muscle_fiber`→`dermis_tissue`, `perimysium`→`deep_fascia`→`collagen_fiber`.
Episode: `tattoo-macrophage-war` (Blender 5.3.0 Cycles AgX Standard, <= 350 lines).
"""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Callable, Sequence

import bmesh  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_skin_cutaway as hsc  # noqa: E402  (helpers only; hsc imports this module lazily)
import studio_animation as sa  # noqa: E402
import tmw_contract as C  # noqa: E402

CUT_Y = float(C.SKIN_CUT_Y)
X_LIM = float(C.SKIN_X_HALF) - 0.003
KX, KZ = 1.10, 0.92  # lobule X/Z elongation — packing runs in unit space (u = x/KX, w = z/KZ)
HYPO_Z_LO, FASCIA_Z, MUSCLE_Z, DEEP_FAT_Z = -0.078, (-0.084, -0.080), (-0.128, -0.084), (-0.144, -0.128)

Cell = tuple[float, float, float]  # (u, w, r) in unit space


# ── Deterministic Variable-Radius Poisson Packing (XZ) + Inflate-to-Touch ─────

def _clearance(u: float, w: float, r: float, z_lo: float, z_hi_fn: Callable[[float], float]) -> float:
    """Signed clearance of circle (u, w, r) against the X walls and the Z floor/ceiling (unit space)."""
    return min(X_LIM / KX - abs(u) - r, (w * KZ - z_lo) / KZ - r, z_hi_fn(u * KX) / KZ - w - r)


def pack_lobules(seed: int, z_lo: float, z_hi_fn: Callable[[float], float], r_min: float, r_max: float,
                 tries: int = 320, overlap: float = 1.18, fill: float = 0.62) -> list[Cell]:
    """Area-budgeted radii (skewed small, placed big-first, `tries` darts each), then inflate to touch."""
    rng, cells, radii, acc = random.Random(seed), [], [], 0.0
    w_min, w_max = z_lo / KZ, max(z_hi_fn(x) for x in (-0.2, 0.0, 0.2)) / KZ + 0.01
    area = 2.0 * X_LIM * (sum(z_hi_fn(sa.lerp(-X_LIM, X_LIM, q / 20.0)) for q in range(21)) / 21.0 - z_lo)
    while acc < fill * area:
        radii.append(0.86 * (r_min + (r_max - r_min) * rng.random() ** 2.6))
        acc += math.pi * radii[-1] ** 2 * KX * KZ
    for r in sorted(radii, reverse=True):
        for _ in range(tries):
            u, w = rng.uniform(-X_LIM / KX, X_LIM / KX), rng.uniform(w_min, w_max)
            if _clearance(u, w, r, z_lo, z_hi_fn) >= 0.0 and all(
                    (u - cu) ** 2 + (w - cw) ** 2 >= ((r + cr) * 0.95) ** 2 for cu, cw, cr in cells):
                cells.append((u, w, r))
                break
    for _ in range(5):
        for i, (u, w, r) in enumerate(cells):
            gap = _clearance(u, w, r, z_lo, z_hi_fn)
            for j, (cu, cw, cr) in enumerate(cells):
                if j != i:
                    gap = min(gap, math.hypot(u - cu, w - cw) - r - cr)
            if gap > 0.0:
                cells[i] = (u, w, min(r_max * 1.12, r + 0.5 * gap))
    return [(u, w, r * overlap) for u, w, r in cells]


def gap_fill(cells: Sequence[Cell], seed: int, z_lo: float, z_hi_fn: Callable[[float], float],
             step: float = 0.0040, r_cap: float = 0.0055) -> list[Cell]:
    """Small deeper lobules seeded wherever a jittered grid point is not covered by the front packing."""
    rng, extras = random.Random(seed), []
    w = z_lo / KZ + 0.002
    while w * KZ < max(z_hi_fn(x) for x in (-0.2, 0.0, 0.2)):
        u = -X_LIM / KX + 0.002
        while u < X_LIM / KX - 0.002:
            pu, pw = u + rng.uniform(-0.3, 0.3) * step, w + rng.uniform(-0.3, 0.3) * step
            if _clearance(pu, pw, 0.0, z_lo, z_hi_fn) > 0.0015:
                cl = min(math.hypot(pu - cu, pw - cw) - cr for cu, cw, cr in (*cells, *extras))
                if cl > 0.0024:
                    extras.append((pu, pw, min(r_cap, cl + 0.0016)))
            u += step
        w += step
    return extras


# ── Polyhedral Lobule Mesh (radical-plane flattening + `tmw_cell` attribute) ──

def _neighbours(cells: Sequence[Cell], flags: Sequence[bool]) -> list[list[tuple[float, float, float, float]]]:
    """Per cell: (du, dw, s, h) unit direction to touching neighbour, radical-plane offset s, chord half-length h."""
    out: list[list[tuple[float, float, float, float]]] = [[] for _ in cells]
    for i, (ui, wi, ri) in enumerate(cells):
        for j in range(i + 1, len(cells)):
            uj, wj, rj = cells[j]
            d = math.hypot(uj - ui, wj - wi)
            if flags[i] != flags[j] or d >= ri + rj or d < 1e-6:
                continue
            du, dw, s = (uj - ui) / d, (wj - wi) / d, (d * d + ri * ri - rj * rj) / (2.0 * d)
            h = math.sqrt(max(ri * ri - s * s, 0.0))
            out[i].append((du, dw, s, h)); out[j].append((-du, -dw, d - s, h))
    return out


def build_lobule_mesh(name: str, mat: Any, cells: Sequence[Cell], deep: Sequence[bool], seed: int,
                      z_lo: float, z_hi_fn: Callable[[float], float]) -> Any:
    """Low-poly (subdiv 2, 42 v) noisy icospheres, flattened against neighbours → packed rounded polyhedra."""
    bm, rng = bmesh.new(), random.Random(seed)
    lay, nbrs = bm.verts.layers.float.new("tmw_cell"), _neighbours(cells, deep)
    for i, (u, w, r) in enumerate(cells):
        ys = rng.uniform(0.55, 0.65) * (0.80 if deep[i] else 1.0)
        yc, cv, ph = CUT_Y + (0.0030 if deep[i] else 0.0012), rng.random(), rng.uniform(0.0, math.tau)
        for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)["verts"]:
            vx, vy, vz = v.co.x, v.co.y, v.co.z
            n = 1.0 + 0.07 * math.sin(3.1 * vx + ph) * math.cos(2.6 * vz - ph) + 0.03 * math.sin(5.0 * vy + 2.0 * ph)
            ou, ow, oy = vx * r * n, vz * r * n, vy * r * n
            for du, dw, s, _h in nbrs[i]:
                ex = ou * du + ow * dw - (s - 0.00022)
                if ex > 0.0:
                    ou, ow, oy = ou - du * ex, ow - dw * ex, oy * max(0.50, 1.0 - 1.3 * ex / r)
            x = sa.clamp((u + ou) * KX, -X_LIM - 0.0025, X_LIM + 0.0025)
            z = sa.clamp((w + ow) * KZ, z_lo - 0.0008, z_hi_fn(x) + 0.0008)
            v.co = Vector((x, yc + oy * ys, z))
            v[lay] = cv
    return hsc._finalize_mesh(name, bm, [mat], smooth=True)


def _septa_splines(cells: Sequence[Cell], deep: Sequence[bool]) -> list[list[tuple[float, float, float, float]]]:
    """Thin rose fibres traced along every front-lobule contact chord (sits in the seam valleys)."""
    splines, done = [], set()
    nb = _neighbours(cells, deep)
    for i, (u, w, r) in enumerate(cells):
        if deep[i]:
            continue
        for du, dw, s, h in nb[i]:
            pu, pw = u + du * s, w + dw * s
            key = (round(pu, 4), round(pw, 4))
            if h < 0.0015 or key in done:
                continue
            done.add(key)
            tu, tw, yc = -dw, du, CUT_Y + 0.0012
            pts = [((pu + tu * h * t) * KX, yc - 0.32 * h * (1.0 - t * t) - 0.0002, (pw + tw * h * t) * KZ, 1.0)
                   for t in (-0.92, -0.45, 0.0, 0.45, 0.92)]
            splines.append(pts)
    return splines


# ── Skeletal Muscle Fibre Bundles (wavy fascicles) + Perimysium ───────────────

def _muscle_wave(x: float) -> float:
    return 0.0022 * math.sin(11.0 * x + 0.4) + 0.0009 * math.sin(27.0 * x + 1.3)


def _muscle_splines(seed: int, n_fasc: int = 5) -> tuple[list[list[tuple[float, float, float, float]]], list[list[tuple[float, float, float, float]]]]:
    """5 fascicles × 9-13 spindle fibres (r 2.5-4.5 mm, half relief) + 4 perimysium lines between fascicles."""
    rng, (z0, z1) = random.Random(seed), MUSCLE_Z
    hb, fibres, peri = (z1 - z0) / n_fasc, [], []
    bands = [(z0 + hb * (b + 0.5), rng.uniform(13.0, 21.0), rng.uniform(0.0, math.tau)) for b in range(n_fasc)]

    def band_z(b: int, x: float) -> float:
        zc, k, ph = bands[b]
        return zc + _muscle_wave(x) + 0.0007 * math.sin(k * x + ph)

    for b in range(n_fasc):
        for _f in range(rng.randint(9, 13)):
            r = rng.uniform(0.0025, 0.0045)
            length = rng.uniform(0.18, 0.52)
            xa = rng.uniform(-X_LIM - 0.04, X_LIM + 0.04 - length)
            xa, xb = max(-X_LIM, xa), min(X_LIM, xa + length)
            if xb - xa < 0.08:
                xa, xb = -X_LIM, X_LIM
            zoff, yc = rng.uniform(-1.0, 1.0) * max(0.0, 0.5 * hb - 0.6 * r), CUT_Y + r * rng.uniform(0.35, 0.60)
            k2, p2, n_pts = rng.uniform(30.0, 55.0), rng.uniform(0.0, math.tau), max(8, int((xb - xa) / 0.010))
            pts = []
            for q in range(n_pts + 1):
                t = q / n_pts
                x = sa.lerp(xa, xb, t)
                z = sa.clamp(band_z(b, x) + zoff + 0.0005 * math.sin(k2 * x + p2), z0 + 0.8 * r, z1 - 0.8 * r)
                taper = 1.0 if (xa <= -X_LIM + 1e-6 and t < 0.5) or (xb >= X_LIM - 1e-6 and t > 0.5) else max(0.0, math.sin(math.pi * t)) ** 0.35
                pts.append((x, yc, z, max(0.25, taper) * r / 0.001))
            fibres.append(pts)
    for b in range(n_fasc - 1):
        peri.append([(x, CUT_Y - 0.0012, 0.5 * (band_z(b, x) + band_z(b + 1, x)), 1.0)
                     for x in (sa.lerp(-X_LIM, X_LIM, q / 60.0) for q in range(61))])
    return fibres, peri


# ── Public Builder ────────────────────────────────────────────────────────────

def build_deep_layers(col: Any, mats: dict[str, Any], root: Any, hypo_z: Callable[[float, float], float],
                      vis: Sequence[tuple[int, int]]) -> dict[str, Any]:
    """Hypodermis lobules + septa, deep fascia, skeletal muscle (+fibres, perimysium) and deep fat sliver."""
    m_fat = hsc._mat(mats, "adipocyte", "hypodermis_fat")
    m_muscle = hsc._mat(mats, "muscle_fiber", "dermis_tissue")
    m_fascia = hsc._mat(mats, "deep_fascia", "collagen_fiber")
    hypo_top = lambda x: hypo_z(x, CUT_Y) - 0.002  # noqa: E731

    front = pack_lobules(4101, HYPO_Z_LO, hypo_top, 0.006, 0.014)
    extras = gap_fill(front, 4102, HYPO_Z_LO, hypo_top)
    cells, deep = [*front, *extras], [False] * len(front) + [True] * len(extras)
    lobules = hsc._new_obj("TMW_Hypodermis_FatLobules",
                           build_lobule_mesh("TMW_FatLobules_Mesh", m_fat, cells, deep, 4103, HYPO_Z_LO, hypo_top), col, root)
    septa = hsc._make_curve_obj("TMW_Hypodermis_Septa", hsc._mat(mats, "hypodermis_septa", "collagen_fiber"), 0.0006,
                                col, root, _septa_splines(cells, deep), bevel_res=2, res_u=3)

    fascia = hsc._new_obj("TMW_DeepFascia", hsc._build_flat_slab("TMW_DeepFascia_Mesh", 32, 8, 1, lambda _x, _y: FASCIA_Z[0],
                                                                 lambda _x, _y: FASCIA_Z[1], [m_fascia]), col, root)
    muscle = hsc._new_obj("TMW_Muscle", hsc._build_flat_slab("TMW_Muscle_Mesh", 32, 8, 3, lambda _x, _y: MUSCLE_Z[0],
                                                             lambda _x, _y: MUSCLE_Z[1], [m_muscle]), col, root)
    fib_pts, peri_pts = _muscle_splines(4201)
    fibres = hsc._make_curve_obj("TMW_Muscle_Fibres", m_muscle, 0.001, col, root, fib_pts, bevel_res=3, res_u=3, shadow=True)
    peri = hsc._make_curve_obj("TMW_Muscle_Perimysium", hsc._mat(mats, "perimysium", "deep_fascia", "collagen_fiber"),
                               0.0007, col, root, peri_pts, bevel_res=2, res_u=3)

    deep_top = lambda _x: DEEP_FAT_Z[1] - 0.0005  # noqa: E731
    deep_fat = hsc._new_obj("TMW_DeepFat", hsc._build_flat_slab("TMW_DeepFat_Mesh", 32, 8, 2, lambda _x, _y: DEEP_FAT_Z[0],
                                                                lambda _x, _y: DEEP_FAT_Z[1], [m_fat]), col, root)
    d_cells = pack_lobules(4301, DEEP_FAT_Z[0] + 0.0005, deep_top, 0.0045, 0.0085, tries=400)
    deep_lob = hsc._new_obj("TMW_DeepFat_Lobules", build_lobule_mesh("TMW_DeepFatLobules_Mesh", m_fat, d_cells, [False] * len(d_cells),
                                                                     4302, DEEP_FAT_Z[0] + 0.0005, deep_top), col, root)
    out = {"fat_lobules": lobules, "hypodermis_septa": septa, "deep_fascia": fascia, "muscle_slab": muscle,
           "muscle_fibres": fibres, "muscle_perimysium": peri, "deep_fat": deep_fat, "deep_fat_lobules": deep_lob}
    for obj in out.values():
        sa.keyframe_visibility(obj, list(vis), C.TOTAL_FRAMES)
    return out
