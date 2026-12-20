"""hero_anatomy_vfx.py — V5 Cortical Bone Shards (12), Razor-Thin Single-Plane Trauma Arcs & Cutaway Torso (<= 135 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import armor_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, recalc: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def build_bone_splinters(
    col: Any, mats: dict[str, Any], torso_root: Any, fracture_ribs: tuple[tuple[float, float, float], ...],
) -> Any:
    """15 crisp jagged cortical ivory shards (5/rib, `0.0` pink emission!) bursting cleanly around gap rims without blocking marrow view."""
    bm_s = bmesh.new()
    rng = random.Random(94623)
    splinter_dirs: list[Vector] = []
    # Deterministic upper/lower/anterior-lateral burst offsets around each fracture gap (NEVER bridging gap center!)
    burst_slots = (
        (-0.0020, -0.0042, +0.0075, +0.0035, -0.0085, +0.0078),
        (+0.0045, -0.0048, -0.0078, +0.0082, -0.0072, -0.0080),
        (+0.0012, -0.0055, +0.0062, +0.0065, -0.0110, +0.0055),
        (+0.0055, -0.0040, +0.0085, +0.0105, -0.0065, +0.0092),
        (-0.0010, -0.0050, -0.0068, +0.0042, -0.0098, -0.0068),
    )
    for ri, (xr, yr, zr) in enumerate(fracture_ribs):
        for ox, oy, oz, px, py, pz in burst_slots:
            res = bmesh.ops.create_cone(
                bm_s, cap_ends=True, cap_tris=True, segments=3,
                radius1=rng.uniform(0.0011, 0.0018), radius2=0.00022, depth=rng.uniform(0.0055, 0.0095),
            )["verts"]
            vset = set(res)
            ctr = Vector((xr + ox + rng.uniform(-0.0010, 0.0010), yr + oy, zr + oz + rng.uniform(-0.0010, 0.0010)))
            ax = Vector((rng.uniform(-0.7, 0.9), rng.uniform(-0.8, 0.5), rng.uniform(-1.0, 1.0))).normalized()
            ay = ax.cross(Vector((0.0, 0.0, 1.0)))
            if ay.length < 1e-3:
                ay = Vector((1.0, 0.0, 0.0))
            ay.normalize()
            az = ax.cross(ay).normalized()
            pop = Vector((px + (0.0015 if ri == 2 else 0.0), py, pz))
            for v in res:
                v.co = ctr + ax * v.co.x + ay * (v.co.y * 0.42) + az * v.co.z
                splinter_dirs.append(pop)
            for f in bm_s.faces:
                if all(v in vset for v in f.verts):
                    f.material_index, f.smooth = 0, False
    splinters = _finish_mesh("Hero_Rib_Bone_Splinters", bm_s, [mats["rib_shard"]], col, torso_root)
    splinters.shape_key_add(name="Basis", from_mix=False)
    sk_sp = splinters.shape_key_add(name="SplinterPop", from_mix=False)
    for idx, v in enumerate(sk_sp.data):
        v.co += splinter_dirs[idx]
    for f in (1, 924, 946, 972, 995, C.TOTAL_FRAMES):
        sk_sp.value = C.rib_crack_factor(f)
        sk_sp.keyframe_insert("value", frame=f)
    SA.keyframe_visibility(splinters, [(928, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return splinters


def build_trauma_shockwave_arcs(col: Any, mats: dict[str, Any], torso_root: Any) -> list[Any]:
    """4 thin razor-crisp single-plane deep-crimson shockwave fronts (`hw=2.3mm`, NO triple-tilt stacking!)."""
    waves: list[Any] = []
    for wi in range(4):
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        n_arc, rad_base, hw = 44, 0.029, 0.0023
        ct, st = math.cos(math.radians(8.0)), math.sin(math.radians(8.0))
        rows = []
        for ia in range(n_arc):
            v_u = ia / float(n_arc - 1)
            ang = C.lerp(-math.radians(62.0), math.radians(62.0), v_u)
            ca, sa = math.cos(ang), math.sin(ang)
            r_in, r_out = rad_base - hw, rad_base + hw
            p_in = Vector((r_in * ca, -0.018 - r_in * sa * st * 0.32, r_in * sa * ct))
            p_out = Vector((r_out * ca, -0.018 - r_out * sa * st * 0.32, r_out * sa * ct))
            rows.append((bm.verts.new(p_in), bm.verts.new(p_out)))
        for ia in range(n_arc - 1):
            va, vb = ia / float(n_arc - 1), (ia + 1) / float(n_arc - 1)
            f = bm.faces.new((rows[ia][0], rows[ia][1], rows[ia + 1][1], rows[ia + 1][0]))
            f.material_index, f.smooth = 0, True
            for lp, uvc in zip(f.loops, ((0.0, va), (1.0, va), (1.0, vb), (0.0, vb))):
                lp[uv_layer].uv = uvc

        wobj = _finish_mesh(f"Hero_Trauma_Wave_{wi}", bm, [mats["trauma_wave"]], col, torso_root, recalc=False)
        SA.keyframe_visibility(wobj, [(858, 1058)], total_frames=C.TOTAL_FRAMES)
        f_start = 862 + wi * 20
        for f in range(858, 1059, 4):
            u = C.clamp((f - f_start) / 76.0, 0.0, 1.0)
            sc = C.lerp(0.38, 1.24, u ** 0.78)
            wobj.location = (C.lerp(0.016, 0.056, u), C.lerp(-0.010, -0.058, u), 0.008)
            wobj.scale = (sc, sc, sc)
            wobj.keyframe_insert("location", frame=f)
            wobj.keyframe_insert("scale", frame=f)
        waves.append(wobj)
    return waves


def build_anatomical_cutaway_torso(col: Any, mats: dict[str, Any], torso_root: Any) -> Any:
    """Sculpted anatomical human upper-torso contour for Beat 2B cutaway ONLY (hidden in Beat 3!)."""
    bm = bmesh.new()
    n_u, n_z = 48, 44
    rings: list[list[Any]] = []
    for iz in range(n_z):
        vz = iz / float(n_z - 1)
        z = C.lerp(C.TORSO_Z0, C.TORSO_Z1, vz)
        waist = 0.78 + 0.24 * C.smoothstep(0.0, 0.54, vz)
        shoulder_dome = 1.0 - 0.62 * (C.smoothstep(0.76, 1.0, vz) ** 1.35)
        rx = 0.102 * waist * (1.0 - 0.44 * (C.smoothstep(0.78, 1.0, vz) ** 1.3))
        ry = C.TORSO_HALF_Y * waist * shoulder_dome
        xc = 0.5 * (C.TORSO_X0 + C.TORSO_X1)
        row = []
        for iu in range(n_u):
            ang = 2.0 * math.pi * iu / float(n_u)
            ca, sa = math.cos(ang), math.sin(ang)
            pec = -0.008 * max(0.0, -ca) * math.exp(-(((vz - 0.58) / 0.20) ** 2)) * (1.0 - 0.65 * math.exp(-((sa / 0.22) ** 2)))
            spine = -0.006 * max(0.0, ca) * math.exp(-((sa / 0.18) ** 2))
            row.append(bm.verts.new((xc + rx * ca + pec + spine, ry * sa, z)))
        rings.append(row)
    for iz in range(n_z - 1):
        r0, r1 = rings[iz], rings[iz + 1]
        for iu in range(n_u):
            un = (iu + 1) % n_u
            f = bm.faces.new((r0[iu], r0[un], r1[un], r1[iu]))
            f.material_index, f.smooth = 0, True
    top_ctr = bm.verts.new((0.5 * (C.TORSO_X0 + C.TORSO_X1), 0.0, C.TORSO_Z1 + 0.010))
    for iu in range(n_u):
        un = (iu + 1) % n_u
        f = bm.faces.new((rings[-1][iu], rings[-1][un], top_ctr))
        f.material_index, f.smooth = 0, True
    torso = _finish_mesh("Hero_Ballistic_Gel_Torso", bm, [mats["gel_torso"]], col, torso_root)
    SA.keyframe_visibility(torso, [(841, 1060)], total_frames=C.TOTAL_FRAMES)
    return torso
