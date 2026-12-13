"""hero_cannon_xray_vfx.py — High-Contrast X-Ray Bore Molten Gas Jets, 4 Pressure Shock-Rings & 76 Embers (<= 145 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import hero_cannon_blast_vfx as BVFX
import studio_animation as SA


def _build_bore_shock_ring_mesh(name: str, col: Any, mat: Any, parent: Any, r_outer: float = 0.068, width: float = 0.0075) -> Any:
    """Razor-thin hollow golden-amber annular pressure shock ring strictly inside `BORE_R_M=0.074` (ZERO fat white pills)."""
    bm, n_c, n_p = bmesh.new(), 48, 12
    r_t = 0.0036
    r_mid = r_outer - r_t
    rings = [
        [bm.verts.new((width * 0.5 * math.cos(2.0 * math.pi * ip / n_p),
                       (r_mid + r_t * math.sin(2.0 * math.pi * ip / n_p)) * math.cos(2.0 * math.pi * ic / n_c),
                       (r_mid + r_t * math.sin(2.0 * math.pi * ip / n_p)) * math.sin(2.0 * math.pi * ic / n_c)))
         for ip in range(n_p)]
        for ic in range(n_c)
    ]
    for ic in range(n_c):
        ic2 = (ic + 1) % n_c
        for ip in range(n_p):
            ip2 = (ip + 1) % n_p
            bm.faces.new((rings[ic][ip], rings[ic2][ip], rings[ic2][ip2], rings[ic][ip2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return BVFX.mesh_obj(name, bm, col, [mat], parent=parent, loc=(0.25, 0.0, C.BORE_Z), shadow=False)


def _build_bore_flame_jet(name: str, col: Any, mat: Any, parent: Any, seed: float) -> Any:
    """Unit-length [0..1] local-+X roaring molten bore gas + dark smoke column strictly bounded to r <= 0.066m."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        p = v.co
        u = max(0.0, min(1.0, 0.5 * (p.x + 1.0)))
        n1 = math.sin(u * 13.0 + seed) * math.cos(p.y * 5.4 - seed) * math.sin(p.z * 5.6 + seed * 1.4)
        n2 = 0.36 * math.sin(u * 22.0 - p.y * 8.4 + p.z * 7.8 + seed * 2.1)
        env = max(0.26, math.sin(math.pi * (u ** 0.80))) ** 0.32
        r_rad = min(0.066, 0.058 * env * (1.0 + 0.16 * (n1 + n2)))
        v.co = Vector((u, p.y * r_rad, p.z * r_rad))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return BVFX.mesh_obj(name, bm, col, [mat], parent=parent, loc=(0.04, 0.0, C.BORE_Z), shadow=False)


def _build_bore_embers(col: Any, mat: Any, parent: Any) -> Any:
    """84 crisp velocity-stretched incandescent amber ember streaks hurtling inside the transparent bore."""
    bm = bmesh.new()
    for i in range(84):
        ang = (i * 2.399963) % (2.0 * math.pi)
        ux = 0.06 + 0.90 * ((i * 0.618034) % 1.0)
        rr = 0.010 + 0.052 * ((i * 0.754877) % 1.0)
        rad = 0.0014 + 0.0011 * ((i * 0.56984) % 1.0)
        elen = 0.048 + 0.055 * ((i * 0.4317) % 1.0)
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=6, radius1=rad * 0.38, radius2=rad, depth=elen,
            matrix=Matrix.Translation((ux, rr * math.cos(ang), rr * math.sin(ang))) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return BVFX.mesh_obj("VFX_Bore_Embers", bm, col, [mat], parent=parent, loc=(0.04, 0.0, C.BORE_Z), shadow=False)


def build_xray_bore_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build molten amber bore fire + smoke jets, 3 thin hollow shock rings, 84 embers & warm flash (f=995..1042)."""
    hero_root = local_roots.get("hero")
    f0, f1 = C.XRAY_START_F, C.XRAY_END_F

    jets = [
        _build_bore_flame_jet(f"VFX_Bore_FlameJet_{i}", col, mats["bore_jet"], hero_root, 3.1 + i * 4.3)
        for i in range(2)
    ]
    embers = _build_bore_embers(col, mats["spark_amber"], hero_root)
    rings = [
        _build_bore_shock_ring_mesh(f"VFX_Bore_ShockRing_{i}", col, mats["bore_shock_ring"], hero_root)
        for i in range(3)
    ]
    bore_light = BVFX._point_light("Light_Bore_InteriorFlash", (0.35, -0.02, C.BORE_Z), (1.0, 0.36, 0.03), 0.055, col, hero_root)

    kfs = sorted(set(range(f0, f1 + 1, 2)) | {f0, 1002, 1003, 1028, f1})
    for f in kfs:
        _, bx = C.cannonball_pose(float(f))
        tip_x = min(C.MUZZLE_X - 0.04, max(0.36, bx - C.BALL_R_M - C.WADDING_GAP_BALL_M - 0.012))
        fade = 1.0 - C.smoothstep(float(f1 - 4), float(f1), float(f))
        ramp = C.smoothstep(float(f0), 1004.0, float(f))
        jet_len = max(0.28, tip_x - 0.04)

        for idx, jet in enumerate(jets):
            rad_sc = (0.96 + 0.06 * idx) * (0.45 + 0.55 * fade) * (0.72 + 0.28 * ramp)
            jet.location = (0.04 + 0.02 * idx, 0.0, C.BORE_Z)
            jet.scale = (max(0.10, jet_len * (1.0 - 0.03 * idx)), max(0.05, rad_sc), max(0.05, rad_sc))
            jet.rotation_euler = (0.20 * (f - f0) * (1.0 if idx == 0 else -1.0), 0.0, 0.0)
            jet.keyframe_insert("location", frame=f)
            jet.keyframe_insert("scale", frame=f)
            jet.keyframe_insert("rotation_euler", frame=f)

        embers.location = (0.04, 0.0, C.BORE_Z)
        embers.scale = (max(0.12, jet_len), max(0.05, 0.96 * fade), max(0.05, 0.96 * fade))
        embers.keyframe_insert("location", frame=f)
        embers.keyframe_insert("scale", frame=f)

        bore_light.location = (min(C.MUZZLE_X - 0.06, max(0.22, tip_x - 0.06)), -0.04, C.BORE_Z + 0.02)
        bore_light.data.energy = 110.0 * (0.50 + 0.50 * ramp) * fade
        bore_light.keyframe_insert("location", frame=f)
        bore_light.data.keyframe_insert("energy", frame=f)

        for idx, ring in enumerate(rings):
            # 3 thin hollow golden-amber pressure shock rings cleanly spaced behind wad in 3/4 elliptical perspective
            frac = 0.34 + 0.58 * (idx / 2.0)
            rx = 0.12 + max(0.22, tip_x - 0.14) * frac
            pulse = 0.92 + 0.08 * math.sin((f - 1000) * 0.45 + idx * 1.4)
            r_sc = max(0.02, pulse * (0.35 + 0.65 * fade) * C.smoothstep(1000.0 + idx * 2.5, 1005.0 + idx * 2.5, float(f)))
            ring.location = (min(C.MUZZLE_X - 0.06, rx), 0.0, C.BORE_Z)
            ring.scale = (1.0, r_sc, r_sc)
            ring.keyframe_insert("location", frame=f)
            ring.keyframe_insert("scale", frame=f)

    SA.set_fcurve_interp([*jets, embers, *rings, bore_light, bore_light.data], interp="BEZIER", handle_type="AUTO_CLAMPED")
    for obj in (*jets, embers, *rings, bore_light):
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    return {"bore_jets": jets, "bore_embers": embers, "bore_rings": rings, "bore_light": bore_light}
