"""hero_vector_sparks.py — Live Beat 2 Stripping .45 ACP Cartridge & Pooled Molten Muzzle Sparks (<= 140 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA
import vector_contract as C

_SPARK_POOL = 4


def build_feed_cartridge(
    col: Any, mats: dict[str, Any], revolve_fn: Any, key_fn: Any,
) -> Any:
    """Live brass+copper .45 ACP cartridge stripping out of angled mag into cutaway chamber during Beat 2 rebound (f=415!)."""
    prof = (
        (-0.0114, 0.0, 0), (-0.0114, 0.0058, 0), (-0.0102, 0.0061, 0), (-0.0096, 0.0050, 0),
        (-0.0082, 0.0050, 0), (-0.0076, 0.0060, 0), (0.0112, 0.0059, 0), (0.0112, 0.0057, 1),
        (0.0155, 0.0055, 1), (0.0192, 0.0044, 1), (0.0218, 0.0026, 1), (0.0234, 0.0, 1),
    )
    brass = mats.get("brass_casing")
    copper = mats.get("copper_bullet")
    obj = revolve_fn("VFX_Feed_Cartridge_45ACP", prof, 32, (brass, copper), col, cast_shadow=True)
    for f in range(358, 492, 2):
        ff = float(f)
        if ff < 378.0:
            u = SA.smoothstep(358.0, 378.0, ff)
            loc = (C.lerp(0.006, -0.009, u), -0.005, C.lerp(-0.025, -0.017, u))
            pitch = math.radians(C.lerp(-8.0, -18.0, u))
        elif ff < 452.0:
            u = SA.smoothstep(378.0, 452.0, ff)
            loc = (C.lerp(-0.009, 0.002, u), C.lerp(-0.005, 0.0, u * u), C.lerp(-0.017, -0.001, u))
            pitch = math.radians(C.lerp(-18.0, -2.5, u * u))
        else:
            u = SA.smoothstep(452.0, 474.0, ff)
            loc = (0.002, 0.0, C.lerp(-0.001, 0.0, u))
            pitch = math.radians(C.lerp(-2.5, 0.0, u))
        key_fn(obj, f, loc=loc, rot=(0.0, pitch, 0.0))
    key_fn(obj, 491, loc=(0.002, 0.0, 0.0), rot=(0.0, 0.0, 0.0))
    SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(obj, ((358, 491),), total_frames=C.TOTAL_FRAMES)
    return obj


def build_muzzle_sparks(
    col: Any, mats: dict[str, Any], finish_fn: Any, key_fn: Any, interp_fn: Any,
) -> list[Any]:
    """4 pooled multi-needle streaking molten unburned-powder sparks bursting cleanly inside |NDC X| <= 0.85."""
    tf = C.TOTAL_FRAMES
    sp_mat = mats.get("muzzle_spark_molten") or mats.get("blast_fire_vol")
    slot_shots: list[list[tuple[int, float]]] = [[] for _ in range(_SPARK_POOL)]
    for idx, _, f_exit, _ in C.SHOT_SPECS:
        slot = (
            (idx % _SPARK_POOL) if idx < C.B1_SHOT_COUNT
            else (3 if idx == C.HERO_SLOWMO_IDX else (idx - C.BURST_START_IDX) % _SPARK_POOL)
        )
        slot_shots[slot].append((idx, f_exit))

    sparks: list[Any] = []
    for s_idx, assigned in enumerate(slot_shots):
        bm = bmesh.new()
        for k in range(10):
            ang = 2.0 * math.pi * (k / 10.0) + s_idx * 0.7
            cone = 0.16 + 0.28 * ((k * 37 % 11) / 10.0)
            dist0 = 0.008 + 0.022 * ((k * 19 % 7) / 6.0)
            slen = 0.009 + 0.011 * ((k * 23 % 9) / 8.0)
            v_dir = Vector((math.cos(cone), math.sin(cone) * math.cos(ang), math.sin(cone) * math.sin(ang))).normalized()
            p0 = v_dir * dist0
            q = Vector((0.0, 0.0, 1.0)).rotation_difference(v_dir).to_matrix().to_4x4()
            bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.00022, radius2=0.00068, depth=slen,
                matrix=Matrix.Translation(p0 + v_dir * (0.5 * slen)) @ q,
            )
        obj = finish_fn(f"VFX_Muzzle_Sparks_P{s_idx:02d}", bm, sp_mat, col, cast_shadow=False)
        wins, jumps = [], set()
        for idx, f_exit in assigned:
            dur = 26 if idx == C.HERO_SLOWMO_IDX else (12 if idx < C.B1_SHOT_COUNT else 8)
            f0, f1 = max(1, int(math.floor(f_exit))), min(tf, int(math.floor(f_exit)) + dur)
            wins.append((f0, f1))
            if f0 > 1:
                jumps.add(f0 - 1)
                key_fn(obj, f0 - 1, loc=(C.MUZZLE_X + 0.004, 0.0, 0.0), rot=(0.0, 0.0, 0.0), scale=(0.15, 0.15, 0.15))
            for f in range(f0, f1 + 1):
                u = SA.clamp((float(f) - f_exit) / max(1.0, float(dur)), 0.0, 1.0)
                fade = 1.0 - SA.smoothstep(0.55, 1.0, u)
                sx = max(0.08, SA.lerp(0.65, 1.85, math.sqrt(u)) * max(0.18, fade))
                syz = max(0.08, SA.lerp(0.55, 1.55, u) * max(0.15, fade))
                key_fn(
                    obj, f,
                    loc=(C.MUZZLE_X + 0.004 + 0.032 * u, 0.0, 0.006 * u),
                    rot=(1.2 * idx + 0.12 * (f - f0), 0.0, 0.0),
                    scale=(sx, syz, syz),
                )
        interp_fn(obj, jumps, ("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, wins, total_frames=tf)
        sparks.append(obj)
    return sparks
