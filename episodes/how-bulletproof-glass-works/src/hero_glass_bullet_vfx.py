"""hero_glass_bullet_vfx.py — Asymmetric Hammered Lead Core, Torn Copper Jacket Petals, Hertzian Cone & Trapped Shards (<= 245 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import glass_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
from hero_glass_bullet_mesh import build_bullet_cnc_lathe, build_torn_copper_petals  # noqa: E402
from hero_glass_sparks import add_faceted_shard_prism, bm_to_obj, build_impact_flash  # noqa: E402


def _add_bullet_deformation_shapekeys(bullet_obj: Any) -> tuple[Any, Any]:
    """Sculpt (1) initial `Nose_Blunt` for f=218 and (2) asymmetric hammered flattened lead core `Mushroom_Flatten` (ZERO garlic pleats!)."""
    L, R = C.BULLET_LEN, C.BULLET_RADIUS
    verts = bullet_obj.data.vertices
    n_v = len(verts)
    u_vals, lead_vals, scorch_vals, grit_vals = [0.0] * n_v, [0.0] * n_v, [0.0] * n_v, [0.0] * n_v
    bullet_obj.shape_key_add(name="Basis", from_mix=False)
    kb_blunt = bullet_obj.shape_key_add(name="Nose_Blunt", from_mix=False)
    kb_mush = bullet_obj.shape_key_add(name="Mushroom_Flatten", from_mix=False)

    for i, v in enumerate(verts):
        x, y, z = v.co.x, v.co.y, v.co.z
        u = C.clamp((x + L) / max(1e-6, L), 0.0, 1.0)
        theta, r = math.atan2(z, y), math.hypot(y, z)
        rn = C.clamp(r / max(1e-6, R), 0.0, 1.0)
        u_vals[i] = u

        # 1. Slight initial nose blunting & oblique glass-impact flattening by frame_0218
        tip_w = C.smoothstep(0.72, 0.98, u)
        blunt_x = min(x, -0.0055 - 0.0010 * (y / max(1e-5, R)) + 0.0008 * math.sin(2.0 * theta + 0.5))
        bx = C.lerp(x, blunt_x, tip_w)
        b_rad = 1.0 + 0.14 * C.smoothstep(0.68, 0.88, u) * (1.0 - 0.35 * C.smoothstep(0.90, 1.0, u))
        kb_blunt.data[i].co = Vector((bx, y * b_rad, z * b_rad))

        # 2. Heavily flattened, roughened, unevenly extruded metallic lead mushroom core (NO periodic garlic ribs!)
        # Low-order organic eccentricity + asymmetric side smear (lead extrudes unevenly off-axis on oblique glass strike)
        asym_rad = (
            1.0
            + 0.14 * math.sin(theta + 0.55)
            + 0.11 * math.cos(2.0 * theta - 0.92)
            + 0.07 * math.sin(3.0 * theta + 1.65)
            - 0.05 * math.cos(4.0 * theta + 0.30)
        )
        # Compact rear shank (u < 0.44) -> heavily pancaked flattened uneven lead mushroom face (u >= 0.44)
        shank_bulge = 1.0 + 0.18 * C.smoothstep(0.10, 0.44, u)
        core_flare = C.smoothstep(0.36, 0.72, u)
        front_cap = C.smoothstep(0.68, 0.96, u)
        # Wide flattened lead head with slightly lipped irregular shear perimeter
        rim_lip = 1.62 * asym_rad
        cap_rad = 1.46 * asym_rad
        rad_mul = C.lerp(shank_bulge, C.lerp(rim_lip, cap_rad, front_cap * 0.75), core_flare)

        # Heavily hammered flat-canted impact face with organic gouges & 1 oblique shear crease (ZERO sinusoidal pleats!)
        x_shank = x * 0.54
        cant_x = 0.0034 * (y / max(1e-5, R)) * 0.55 - 0.0028 * (z / max(1e-5, R)) * 0.55
        gouge = (
            0.0019 * math.sin(3.0 * theta + 6.5 * rn + 0.8) * math.cos(2.0 * theta - 5.2 * rn)
            + 0.0011 * math.sin(7.0 * rn + 2.0 * theta - 0.4)
        ) * C.smoothstep(0.08, 0.92, rn)
        crease = -0.0024 * math.exp(-(((math.sin(theta + 0.72)) / 0.24) ** 2)) * C.smoothstep(0.14, 0.88, rn)
        x_flat = -0.0065 - 0.0038 * (rn ** 1.9) + cant_x + gouge + crease
        s_nose = C.smoothstep(0.40, 0.82, u)
        x_new = min(-0.0028, C.lerp(x_shank, x_flat, s_nose ** 1.12))

        off_y = 0.0026 * core_flare * (0.35 + 0.65 * front_cap)
        off_z = -0.0030 * core_flare * (0.40 + 0.60 * front_cap)
        kb_mush.data[i].co = Vector((x_new, y * rad_mul + off_y, z * rad_mul + off_z))

        # Exposed dark metallic lead across entire pancaked mushroom core (u > 0.50); rear shank stays copper
        lead_vals[i] = C.clamp(C.smoothstep(0.47, 0.56, u), 0.0, 1.0)
        scorch_vals[i] = C.clamp(C.smoothstep(0.32, 0.50, u) * (1.0 - C.smoothstep(0.60, 0.74, u)), 0.0, 1.0)
        grit_vals[i] = 0.0

    for nm, arr in (("bullet_u", u_vals), ("lead_expose", lead_vals), ("scorch_edge", scorch_vals), ("grit_dust", grit_vals)):
        attr = bullet_obj.data.attributes.new(name=nm, type="FLOAT", domain="POINT")
        attr.data.foreach_set("value", arr)
    kb_blunt.value = 0.0
    kb_mush.value = 0.0
    return kb_blunt, kb_mush


def _build_hertzian_cone(col: Any, parent: Any, stress_mat: Any) -> tuple[Any, Any]:
    """Build subtle organic 48-deg Hertzian refractive shimmer shell (stops cleanly before L5)."""
    bm = bmesh.new()
    n_x, n_ang, x_start, x_end = 40, 96, 0.014, 0.164
    tan_a = math.tan(math.radians(C.HERTZIAN_HALF_ANGLE_DEG))
    rng = random.Random(4807)
    ph = [rng.uniform(0.0, 6.283) for _ in range(6)]
    rings: list[list[Any]] = []
    for ix in range(n_x + 1):
        xv0 = ix / float(n_x)
        row = []
        for ia in range(n_ang + 1):
            a = -0.495 * math.pi + 0.990 * math.pi * (ia / float(n_ang))
            rag = (0.085 * math.sin(7.0 * a + ph[0] + 5.0 * xv0) + 0.050 * math.sin(13.0 * a + ph[1] - 8.0 * xv0)
                   + 0.032 * math.sin(29.0 * a + ph[2] + 11.0 * xv0))
            x_here = min(x_end, C.lerp(x_start, x_end * (0.94 + 0.35 * rag), xv0))
            r_full = (0.018 + max(0.0, x_here - x_start) * tan_a) * (1.0 + rag * (0.4 + 0.8 * xv0))
            row.append(bm.verts.new((x_here, max(0.0015, math.cos(a) * r_full), math.sin(a) * r_full)))
        rings.append(row)
    for ix in range(n_x):
        for ia in range(n_ang):
            bm.faces.new((rings[ix][ia], rings[ix + 1][ia], rings[ix + 1][ia + 1], rings[ix][ia + 1])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = bm_to_obj("Hertzian_Stress_Cone", bm, stress_mat, col, parent)
    obj.shape_key_add(name="Basis", from_mix=False)
    kb = obj.shape_key_add(name="Cone_Collapse", from_mix=False)
    r_seed = C.BULLET_RADIUS * 0.65
    for i, v in enumerate(obj.data.vertices):
        ang = math.atan2(v.co.z, max(1e-5, v.co.y))
        kb.data[i].co = Vector((x_start + 0.14 * (v.co.x - x_start), max(0.0015, math.cos(ang) * r_seed), math.sin(ang) * r_seed))
    kb.value = 1.0
    return obj, kb


def _build_trapped_shard_cloud(col: Any, parent: Any, mats: dict[str, Any]) -> list[tuple[Any, int, float]]:
    """Build faceted crystalline emerald glass shards & micro-flecks trapped along the impact channel."""
    from hero_glass_laminate import _clamp_envelope  # noqa: PLC0415

    rng = random.Random(90011)
    sp_mat = mats.get("shard_sparkle") or mats.get("glass_l1_body")
    du_mat = mats.get("glass_dust") or mats.get("shard_sparkle")
    zone_specs = (
        ("Trapped_Shards_L1", 40, 0.008, 0.068, 0.66, 0.0030, 0.0095, sp_mat, C.EV["outer_impact"] + 4, 0.004),
        ("Trapped_Dust_L1",   54, 0.006, 0.068, 0.48, 0.0012, 0.0028, du_mat, C.EV["outer_impact"] + 3, 0.005),
        ("Trapped_Shards_L3", 46, 0.092, 0.156, 0.78, 0.0034, 0.0110, sp_mat, C.EV["mushroom_peak"] + 16, 0.008),
        ("Trapped_Dust_L3",   56, 0.092, 0.156, 0.60, 0.0014, 0.0032, du_mat, C.EV["mushroom_peak"] + 12, 0.009),
        ("Trapped_Shards_L5", 48, 0.180, 0.236, 0.84, 0.0036, 0.0115, sp_mat, C.L5_CRACK_START + 8,    0.016),
        ("Trapped_Dust_L5",   50, 0.180, 0.236, 0.64, 0.0014, 0.0032, du_mat, C.L5_CRACK_START + 6,    0.016),
        ("Trapped_Spall_L6",  52, 0.241, 0.254, 0.86, 0.0032, 0.0105, sp_mat, C.EV["polycarb_engage"], 0.056),
    )
    x_l7_rest, zones = 0.2560 - 0.0035, []
    for name, count, xa, xb, r_fac, s_lo, s_hi, mat, reveal_f, max_dx in zone_specs:
        bm = bmesh.new()
        is_dust = "Dust" in name
        for _ in range(count):
            xv = C.lerp(xa, xb, rng.uniform(0.05, 0.95))
            r_cap = min(C.CONE_MAX_RADIUS_M * r_fac, C.BULLET_RADIUS * 1.35 + max(0.0, xv - 0.015) * 0.68)
            rr = r_cap * (rng.random() ** (0.85 if is_dust else 0.55))
            ang = rng.uniform(-0.48 * math.pi, 0.48 * math.pi)
            m4 = Euler((rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)), "XYZ").to_matrix().to_4x4()
            m4.translation = Vector((xv, max(0.0025, math.cos(ang) * rr), math.sin(ang) * rr))
            add_faceted_shard_prism(bm, m4, rng.uniform(s_lo * 0.26, s_hi * 0.38), rng.uniform(s_lo * 0.80, s_hi * 1.25), rng.uniform(s_lo * 0.60, s_hi * 1.05), rng)
        for v in bm.verts:
            v.co.x = min(v.co.x, x_l7_rest)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        obj = bm_to_obj(name, bm, mat, col, parent)
        obj.shape_key_add(name="Basis", from_mix=False)
        kb = obj.shape_key_add(name="Trapped_Bulge", from_mix=False)
        for idx, v in enumerate(obj.data.vertices):
            env = _clamp_envelope(v.co.y, v.co.z, 0.215)
            x_lim = 0.2560 + C.POLYCARB_MAX_BULGE_M * env - 0.0040
            kb.data[idx].co = Vector((max(v.co.x, min(v.co.x + max_dx * env, x_lim)), v.co.y, v.co.z))
        kb.value = 0.0
        zones.append((obj, reveal_f, max_dx))
    return zones


def build_hero_bullet_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 9mm FMJ bullet w/ f=218 nose blunting, flattened lead core, 6 torn copper jacket flaps & impact VFX."""
    hero_root, b_root = local_roots.get("hero"), local_roots.get("bullet")
    copper, lead = mats.get("copper_jacket"), mats.get("lead_core")
    bullet_obj = bpy.data.objects.new("Hero_9mm_FMJ_Bullet", build_bullet_cnc_lathe(copper, lead))
    bullet_obj.parent = b_root
    col.objects.link(bullet_obj)
    blunt_kb, mush_kb = _add_bullet_deformation_shapekeys(bullet_obj)
    petals_obj, petal_kb = build_torn_copper_petals(copper, col, b_root)
    cone_obj, cone_kb = _build_hertzian_cone(col, local_roots.get("cone") or hero_root, mats.get("stress_cone"))
    trapped_zones = _build_trapped_shard_cloud(col, hero_root, mats)
    flash_obj, sparks_obj, spray_obj, flash_light = build_impact_flash(col, hero_root, mats)

    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=4, dense_windows=(
        (16, C.EV["outer_impact"] + 14), (200, C.EV["mushroom_peak"] + 16),
        (C.EV["crack_start"] - 4, C.EV["cone_peak"] + 14), (C.EV["trampoline_peak"] - 6, C.EV["slug_trapped"] + 20),
    ))
    for fi in kfs:
        ff = float(fi)
        nx, _rs, _ls, spin = C.bullet_pose(ff)
        mf, cp = C.mushroom_factor(ff), C.hertzian_cone_progress(ff)
        blunt_v = C.smoothstep(74.0, 218.0, ff) * (1.0 - C.smoothstep(275.0, 380.0, ff))
        peel_v = C.smoothstep(248.0, 438.0, ff)
        l7_norm = C.clamp(C.ply_bulge_displacements(ff)["L7_polycarb"] / max(1e-6, C.POLYCARB_MAX_BULGE_M), 0.0, 1.0)
        flight_k = 1.0 - C.smoothstep(float(C.EV["outer_impact"] - 14), float(C.EV["outer_impact"]), ff)
        b_root.location = (nx, 0.0, 0.0)
        b_root.rotation_euler = Euler((spin, math.radians(-2.5 * flight_k), math.radians(1.6 * flight_k)), "XYZ")
        b_root.keyframe_insert("location", frame=fi)
        b_root.keyframe_insert("rotation_euler", frame=fi)
        blunt_kb.value, mush_kb.value, petal_kb.value, cone_kb.value = float(blunt_v), float(mf), float(peel_v), float(1.0 - cp)
        for kb in (blunt_kb, mush_kb, petal_kb, cone_kb):
            kb.keyframe_insert("value", frame=fi)
        for tobj, rev_f, _mdx in trapped_zones:
            tkb = tobj.data.shape_keys.key_blocks["Trapped_Bulge"]
            tkb.value = float(l7_norm)
            tkb.keyframe_insert("value", frame=fi)
            sc_z = 0.16 + 0.84 * C.smoothstep(float(rev_f), float(rev_f + 36), ff)
            tobj.scale = (1.0, sc_z, sc_z)
            tobj.keyframe_insert("scale", frame=fi)

    SA.keyframe_visibility(bullet_obj, [(C.PISTOL_MUZZLE_EXIT - 1, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(petals_obj, [(248, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(cone_obj, [(C.EV["outer_shatter"], C.EV["polycarb_engage"] + 60)], total_frames=C.TOTAL_FRAMES)
    for tobj, rev_f, _mdx in trapped_zones:
        SA.keyframe_visibility(tobj, [(rev_f, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {
        "bullet_root": b_root, "bullet": bullet_obj, "petals": petals_obj,
        "mushroom_kb": mush_kb, "hertzian_cone": cone_obj,
        "trapped_shards": [z[0] for z in trapped_zones], "impact_flash": flash_obj, "impact_sparks": sparks_obj,
        "impact_glass_spray": spray_obj, "impact_light": flash_light,
    }
