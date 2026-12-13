"""hero_glass_bullet_vfx.py — 9mm FMJ Bullet Mushroom, 48° Hertzian Cone, Trapped Shards & Micro Flash (<= 320 lines)."""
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
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import glass_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
from hero_glass_bullet_mesh import build_bullet_cnc_lathe, try_import_real_bullet_mesh  # noqa: E402
from hero_glass_sparks import add_faceted_shard_prism, bm_to_obj, build_impact_flash  # noqa: E402


def _add_mushroom_shapekey(bullet_obj: Any) -> Any:
    """Store rest `bullet_u` & sculpt sharp jagged torn thin copper strips curling around dark battered lead core."""
    L, R = C.BULLET_LEN, C.BULLET_RADIUS
    sc_l = L / 0.1520
    u_attr = bullet_obj.data.attributes.new(name="bullet_u", type="FLOAT", domain="POINT")
    u_attr.data.foreach_set("value", [C.clamp((v.co.x + L) / max(1e-6, L), 0.0, 1.0) for v in bullet_obj.data.vertices])
    bullet_obj.shape_key_add(name="Basis", from_mix=False)
    kb = bullet_obj.shape_key_add(name="Mushroom_Flatten", from_mix=False)
    for i, v in enumerate(bullet_obj.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        u = C.clamp((x + L) / max(1e-6, L), 0.0, 1.0)
        theta, r = math.atan2(z, y), math.hypot(y, z)
        rn = C.clamp(r / max(1e-6, R), 0.0, 1.0)
        s_nose = C.smoothstep(0.42, 1.0, u)
        s7, s15 = math.sin(7.0 * theta + 0.30), math.sin(15.0 * theta - 0.72)
        jag = math.cos(23.0 * theta + 0.45)
        lobe = (max(0.0, s7) ** 0.48) + 0.38 * (max(0.0, s15) ** 0.90) + 0.14 * max(0.0, jag)
        split = (max(0.0, -s7) ** 1.85) + 0.65 * (max(0.0, -s15) ** 2.20)
        # Battered hammered lead core pitting on front mushroom head
        hammer_tex = sc_l * (
            0.0038 * math.sin(9.0 * theta + 16.0 * rn) * math.cos(7.0 * theta - 4.0 * rn)
            + 0.0022 * math.sin(19.0 * theta - 23.0 * rn)
        ) * C.smoothstep(0.08, 0.92, rn)
        x_crushed = sc_l * (-0.0045 - 0.0125 * (rn ** 2.1)) + hammer_tex
        # Razor-thin jagged copper petal band peeling & curling back sharply around the collar
        petal_band = C.smoothstep(0.40, 0.50, u) * (1.0 - C.smoothstep(0.58, 0.72, u))
        thin_pinch = sc_l * 0.0075 * petal_band * (u - 0.54)
        peel_curl = sc_l * 0.0360 * petal_band * (0.20 + 0.80 * rn) * (1.52 * lobe - 0.92 * split)
        x_new = C.lerp(x * C.BULLET_MUSHROOM_LEN_MIN, x_crushed, s_nose ** 1.22) - peel_curl - thin_pinch
        flare_env = C.smoothstep(0.18, 0.84, u)
        petal = 1.0 + (0.52 * lobe - 0.48 * split + 0.08 * jag) * C.smoothstep(0.14, 0.68, rn) * (0.25 + 0.75 * petal_band)
        rad_mul = C.lerp(1.01, C.BULLET_MUSHROOM_RAD_MAX * petal, flare_env)
        kb.data[i].co = Vector((x_new, y * rad_mul, z * rad_mul))
    kb.value = 0.0
    return kb


def _build_hertzian_cone(col: Any, parent: Any, stress_mat: Any) -> tuple[Any, Any]:
    """Build organic ragged 48-deg Hertzian cone shell (`40x96`, noise-broken rim, zero clean geometric triangle)."""
    bm = bmesh.new()
    n_x, n_ang, x_start, x_end = 40, 96, 0.036, 0.226
    tan_a = math.tan(math.radians(C.HERTZIAN_HALF_ANGLE_DEG))
    rng = random.Random(4807)
    ph = [rng.uniform(0.0, 6.283) for _ in range(6)]
    rings: list[list[Any]] = []
    for ix in range(n_x + 1):
        xv0 = ix / float(n_x)
        row = []
        for ia in range(n_ang + 1):
            a = -0.495 * math.pi + 0.990 * math.pi * (ia / float(n_ang))
            rag = (0.075 * math.sin(7.0 * a + ph[0] + 5.0 * xv0) + 0.045 * math.sin(13.0 * a + ph[1] - 8.0 * xv0)
                   + 0.030 * math.sin(29.0 * a + ph[2] + 11.0 * xv0))
            x_here = C.lerp(x_start, x_end * (0.93 + 0.5 * rag), xv0)
            r_full = (0.020 + max(0.0, x_here - x_start) * tan_a) * (1.0 + rag * (0.4 + 0.9 * xv0))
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
    """Build progressive depth zones of faceted transparent emerald-crystal shards trapped inside `L1..L7`."""
    from hero_glass_laminate import _clamp_envelope  # noqa: PLC0415

    rng = random.Random(90011)
    sp_mat = mats.get("shard_sparkle") or mats.get("glass_l1_body")
    du_mat = mats.get("glass_dust") or mats.get("shard_sparkle")
    zone_specs = (
        ("Trapped_Shards_L1", 32, 0.012, 0.068, 0.66, 0.0034, 0.0105, sp_mat, C.EV["outer_shatter"] - 4, 0.004),
        ("Trapped_Dust_L1",   14, 0.014, 0.068, 0.58, 0.0010, 0.0022, du_mat, C.EV["outer_shatter"] - 4, 0.004),
        ("Trapped_Shards_L3", 38, 0.092, 0.156, 0.82, 0.0038, 0.0120, sp_mat, C.EV["crack_start"],       0.008),
        ("Trapped_Dust_L3",   14, 0.094, 0.156, 0.74, 0.0010, 0.0024, du_mat, C.EV["crack_start"],       0.008),
        ("Trapped_Shards_L5", 42, 0.180, 0.236, 0.88, 0.0040, 0.0130, sp_mat, C.EV["pvb_engage"],        0.016),
        ("Trapped_Spall_L6",  46, 0.241, 0.254, 0.90, 0.0036, 0.0115, sp_mat, C.EV["polycarb_engage"],   0.056),
    )
    x_l7_rest, zones = 0.2560 - 0.0035, []
    for name, count, xa, xb, r_fac, s_lo, s_hi, mat, reveal_f, max_dx in zone_specs:
        bm = bmesh.new()
        for _ in range(count):
            xv = C.lerp(xa, xb, rng.uniform(0.06, 0.94))
            rr = min(C.CONE_MAX_RADIUS_M * r_fac, C.BULLET_RADIUS * 1.45 + max(0.0, xv - 0.025) * 0.72) * (rng.random() ** 0.52)
            ang = rng.uniform(-0.48 * math.pi, 0.48 * math.pi)
            m4 = Euler((rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)), "XYZ").to_matrix().to_4x4()
            m4.translation = Vector((xv, max(0.003, math.cos(ang) * rr), math.sin(ang) * rr))
            add_faceted_shard_prism(bm, m4, rng.uniform(s_lo * 0.22, s_hi * 0.30), rng.uniform(s_lo * 0.85, s_hi * 1.35), rng.uniform(s_lo * 0.65, s_hi * 1.15), rng)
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
    """Assemble smooth CNC lathe 9mm FMJ bullet (launched from Glock bore at f=17), 48 deg cone, emerald shards & sparks."""
    hero_root, b_root = local_roots.get("hero"), local_roots.get("bullet")
    copper, lead = mats.get("copper_jacket"), mats.get("lead_core")
    bullet_obj = bpy.data.objects.new("Hero_9mm_FMJ_Bullet", build_bullet_cnc_lathe(copper, lead))
    bullet_obj.parent = b_root
    col.objects.link(bullet_obj)
    mush_kb = _add_mushroom_shapekey(bullet_obj)
    cone_obj, cone_kb = _build_hertzian_cone(col, local_roots.get("cone") or hero_root, mats.get("stress_cone"))
    trapped_zones = _build_trapped_shard_cloud(col, hero_root, mats)
    flash_obj, sparks_obj, spray_obj, flash_light = build_impact_flash(col, hero_root, mats)

    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=4, dense_windows=(
        (16, C.EV["outer_impact"] + 14), (C.EV["tip_crunch"] - 6, C.EV["mushroom_peak"] + 16),
        (C.EV["crack_start"] - 4, C.EV["cone_peak"] + 14), (C.EV["trampoline_peak"] - 6, C.EV["slug_trapped"] + 20),
    ))
    for fi in kfs:
        ff = float(fi)
        nx, _rs, _ls, spin = C.bullet_pose(ff)
        mf, cp = C.mushroom_factor(ff), C.hertzian_cone_progress(ff)
        l7_norm = C.clamp(C.ply_bulge_displacements(ff)["L7_polycarb"] / max(1e-6, C.POLYCARB_MAX_BULGE_M), 0.0, 1.0)
        flight_k = 1.0 - C.smoothstep(float(C.EV["outer_impact"] - 14), float(C.EV["outer_impact"]), ff)
        b_root.location = (nx, 0.0, 0.0)
        b_root.rotation_euler = Euler((spin, math.radians(-2.5 * flight_k), math.radians(1.6 * flight_k)), "XYZ")
        b_root.keyframe_insert("location", frame=fi)
        b_root.keyframe_insert("rotation_euler", frame=fi)
        mush_kb.value, cone_kb.value = float(mf), float(1.0 - cp)
        mush_kb.keyframe_insert("value", frame=fi)
        cone_kb.keyframe_insert("value", frame=fi)
        for tobj, rev_f, _mdx in trapped_zones:
            tkb = tobj.data.shape_keys.key_blocks["Trapped_Bulge"]
            tkb.value = float(l7_norm)
            tkb.keyframe_insert("value", frame=fi)
            sc_z = 0.08 + 0.92 * C.smoothstep(float(rev_f), float(rev_f + 42), ff)
            tobj.scale = (1.0, sc_z, sc_z)
            tobj.keyframe_insert("scale", frame=fi)

    SA.keyframe_visibility(bullet_obj, [(C.PISTOL_MUZZLE_EXIT - 1, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(cone_obj, [(C.EV["mushroom_peak"] - 4, C.EV["polycarb_engage"])], total_frames=C.TOTAL_FRAMES)
    for tobj, rev_f, _mdx in trapped_zones:
        SA.keyframe_visibility(tobj, [(rev_f, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {
        "bullet_root": b_root, "bullet": bullet_obj, "mushroom_kb": mush_kb, "hertzian_cone": cone_obj,
        "trapped_shards": [z[0] for z in trapped_zones], "impact_flash": flash_obj, "impact_sparks": sparks_obj,
        "impact_glass_spray": spray_obj, "impact_light": flash_light,
    }
