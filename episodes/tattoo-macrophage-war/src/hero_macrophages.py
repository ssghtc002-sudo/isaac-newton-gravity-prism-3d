"""
hero_macrophages.py — V4 Atlas Amoebic Macrophages & Electron-Microscope Ink Agglomerates
Episode: `tattoo-macrophage-war` (Stage 2, X = +40 m, Blender 5.3.0 Cycles AgX, <= 350 lines).
V4: lavender-pink SSS cytoplasm + H&E nucleus + amber/pink lysosomes + ink phagosomes (`mat_stage2_cells`,
local `mats` override) and 28-32 fine tapered filopodia on the hero cells M1/M2 (parented to their roots).
"""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as sa, tmw_contract as C  # noqa: E402
import mat_stage2_cells as S2M  # noqa: E402

BG_INK_SPECS = (  # V4: ~1.25x bigger + 4 deeper clumps (Y <= 0.17, clear of patrols, lymph & mid collagen plane)
    ((39.88, 0.06, 0.105), 0.021, 21), ((40.12, 0.07, 0.125), 0.019, 22),
    ((39.92, 0.08, 0.145), 0.0175, 23), ((40.10, 0.08, 0.085), 0.020, 24),
    ((39.78, 0.17, 0.020), 0.018, 25), ((40.24, 0.17, 0.200), 0.016, 26),
    ((39.82, 0.16, 0.250), 0.015, 27), ((40.31, 0.15, 0.000), 0.022, 28),
)
PATROL_SPECS = (
    ("TMW_Macrophage_M3", (39.90, 0.095, 0.165), 0.036, 31),
    ("TMW_Macrophage_M4", (40.14, 0.120, 0.162), 0.038, 32),
    ("TMW_Macrophage_M5", (39.85, 0.135, 0.068), 0.035, 33),
)


def _bm_obj(name: str, bm: Any, mats_list: list[Any], col: Any, smooth: bool = True, shadow: bool = True) -> Any:
    """Append materials BEFORE `bm.to_mesh()` (mandatory Blender 5.3 rule) and link object."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        if m is not None:
            mesh.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = smooth
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = shadow
    col.objects.link(obj)
    return obj


def _key_xform(obj: Any, fi: int, loc: Any = None, rot: Any = None, sc: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", sc)):
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=fi)


def _fin(objs: Sequence[Any], wins: list[tuple[int, int]], paths: tuple[str, ...] = ()) -> None:
    for obj in objs:
        if paths:
            sa.set_fcurve_interp(obj, interp="LINEAR", data_paths=paths)
        sa.keyframe_visibility(obj, wins, C.TOTAL_FRAMES)


def _key_mat_val(mat: Any, node_name: str, pairs: Sequence[tuple[int, float]]) -> None:
    if mat is None or not getattr(mat, "use_nodes", False) or mat.node_tree is None:
        return
    node = mat.node_tree.nodes.get(node_name)
    if node is None or not node.outputs:
        return
    sock = node.outputs[0]
    for fi, val in pairs:
        sock.default_value = float(val)
        sock.keyframe_insert("default_value", frame=int(fi))
    sa.set_fcurve_interp(mat.node_tree, interp="LINEAR")


def _key_sk(sk: Any, pairs: Sequence[tuple[int, float]]) -> None:
    for fi, val in pairs:
        sk.value = float(val)
        sk.keyframe_insert("value", frame=int(fi))


def _unit_dirs(count: int, seed: int) -> list[Vector]:
    rng, out = random.Random(seed), []
    for i in range(count):
        z = sa.clamp(sa.lerp(-0.86, 0.86, (i + 0.5) / float(max(1, count))) + rng.uniform(-0.12, 0.12), -0.96, 0.96)
        r_xy, phi = math.sqrt(max(0.0, 1.0 - z * z)), i * 2.3999632 + rng.uniform(-0.34, 0.34)
        out.append(Vector((r_xy * math.cos(phi), r_xy * math.sin(phi), z)).normalized())
    return out


def _build_ink_agglomerate(name: str, pos: Sequence[float], radius: float, mat: Any, col: Any, seed: int, subdivs: int = 3) -> Any:
    """Smooth electron-microscope carbon pigment clump: central core + 10 fused nano-granules."""
    bm, rng = bmesh.new(), random.Random(seed)
    core_r = float(radius) * 0.72
    core_verts = bmesh.ops.create_icosphere(bm, subdivisions=subdivs, radius=core_r)["verts"]
    core_lobes = [(d, rng.uniform(0.08, 0.16)) for d in _unit_dirs(6, seed + 5)]
    for v in core_verts:
        u = v.co.normalized()
        dimp = (1.0 + 0.065 * math.sin(5.2 * u.x + seed) * math.cos(4.7 * u.y - seed)
                + 0.040 * math.sin(8.1 * u.z + 1.3 * seed) * math.cos(6.4 * u.x)
                + sum(a * (max(0.0, u.dot(ld)) ** 3) for ld, a in core_lobes))
        v.co = Vector((u.x * core_r * dimp * 1.08, u.y * core_r * dimp * 0.92, u.z * core_r * dimp * 0.98))

    gran_sub = max(2, subdivs - 1)
    for k, d in enumerate(_unit_dirs(10, seed + 31)):
        gr, ph = float(radius) * rng.uniform(0.32, 0.48), seed * 1.7 + k * 2.3
        off = Vector((d.x * radius * rng.uniform(0.46, 0.66) * 1.08,
                      d.y * radius * rng.uniform(0.42, 0.60) * 0.90,
                      d.z * radius * rng.uniform(0.44, 0.64) * 0.98))
        ax, ay, az = rng.uniform(0.88, 1.14), rng.uniform(0.86, 1.10), rng.uniform(0.88, 1.12)
        for v in bmesh.ops.create_icosphere(bm, subdivisions=gran_sub, radius=gr)["verts"]:
            u = v.co.normalized()
            micro = 1.0 + 0.055 * math.sin(6.3 * u.x + ph) * math.cos(5.9 * u.y - ph) + 0.035 * math.sin(9.4 * u.z + ph)
            v.co = Vector((u.x * gr * ax * micro, u.y * gr * ay * micro, u.z * gr * az * micro)) + off

    obj = _bm_obj(name, bm, [mat], col, smooth=True, shadow=True)
    obj.location = Vector((float(pos[0]), float(pos[1]), float(pos[2])))
    return obj


def _build_filopodia(name: str, mem: Any, root: Any, radius: float, mat: Any, col: Any, count: int, seed: int) -> Any:
    """`count` fine tapered filopodia (bevel curve `0.8 -> 0.3 mm` radius) rooted on the basis membrane, parented to root."""
    cu = bpy.data.curves.new(f"{name}_Curve", "CURVE"); cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", 0.0008, 1, 4
    if mat is not None: cu.materials.append(mat)
    rng, verts = random.Random(seed), mem.data.vertices
    for d in _unit_dirs(count, seed + 211):
        base = verts[max(range(len(verts)), key=lambda i: verts[i].co.normalized().dot(d))].co.copy(); n = base.normalized()
        side = n.cross(Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized()
        a = rng.uniform(0.0, math.tau); side = side * math.cos(a) + n.cross(side) * math.sin(a)
        ln, bend, wig = radius * rng.uniform(0.35, 0.85), rng.uniform(0.15, 0.45), rng.uniform(0.02, 0.06)
        sp = cu.splines.new("POLY"); sp.points.add(6)
        for i, pt in enumerate(sp.points):
            t = i / 6.0; pos = base * 0.96 + n * ln * t + side * bend * ln * t * t + n.cross(side) * wig * ln * math.sin(math.pi * t * 1.5)
            pt.co, pt.radius = (pos.x, pos.y, pos.z, 1.0), sa.lerp(1.0, 0.375, t)
    obj = bpy.data.objects.new(name, cu); obj.visible_shadow = False; col.objects.link(obj); obj.parent = root
    return obj


def _build_macrophage(
    name: str, radius: float, mat_mem: Any, mat_nuc: Any, mat_lyso: Any, col: Any,
    seed: int = 10, approach_sign: float = 1.0, subdivs: int = 4, add_bleb_sk: bool = False,
    mat_phago: Any = None, n_filo: int = 0,
) -> dict[str, Any]:
    """Amoebic macrophage: 14 pseudopods + 3 shape keys + bi-lobed H&E nucleus + 22 lysosomes/phagosomes (+ filopodia)."""
    root = bpy.data.objects.new(f"{name}_Root", None)
    root.rotation_mode = "XYZ"
    col.objects.link(root)

    bm, rng = bmesh.new(), random.Random(seed)
    bmesh.ops.create_icosphere(bm, subdivisions=subdivs, radius=float(radius))
    arms = [(d, rng.uniform(0.18, 0.38), rng.choice((4, 5, 6))) for d in _unit_dirs(14, seed)]
    reach_arms = [
        Vector((approach_sign * 0.90, 0.30, 0.30)).normalized(),
        Vector((approach_sign * 0.92, -0.28, 0.26)).normalized(),
        Vector((approach_sign * 0.88, 0.24, -0.36)).normalized(),
        Vector((approach_sign * 0.90, -0.32, -0.26)).normalized(),
        Vector((approach_sign * 0.98, 0.04, 0.08)).normalized(),
    ]
    blebs = [(d, rng.uniform(0.28, 0.48)) for d in _unit_dirs(16, seed + 97)]

    u_cache: list[Vector] = []
    for v in bm.verts:
        u = v.co.normalized()
        u_cache.append(u.copy())
        ruffle = (0.055 * math.sin(5.5 * u.x + seed) * math.cos(5.1 * u.z - seed)
                  + 0.032 * math.sin(9.2 * u.y + 0.7 * seed) * math.cos(8.3 * u.x))
        r_cur = radius * (0.90 + ruffle + sum(amp * (max(0.0, u.dot(ad)) ** p) for ad, amp, p in arms))
        v.co = Vector((u.x * r_cur * 1.04, u.y * r_cur * 0.86, u.z * r_cur * 0.98))

    mem = _bm_obj(f"{name}_Membrane", bm, [mat_mem], col, smooth=True, shadow=False)
    mem.parent = root
    mem.shape_key_add(name="Basis", from_mix=False)
    sk_reach = mem.shape_key_add(name="Pseudopod_Reach", from_mix=False)
    sk_engulf = mem.shape_key_add(name="Engulf_Wrap", from_mix=False)
    sk_reach.value = sk_engulf.value = 0.0
    sk_bleb = mem.shape_key_add(name="Apop_Bleb", from_mix=False) if add_bleb_sk else None
    if sk_bleb is not None:
        sk_bleb.value = 0.0

    for idx, u in enumerate(u_cache):
        fwd, r_perp = max(0.0, u.x * approach_sign), math.sqrt(max(0.0, u.y * u.y + u.z * u.z))
        # 1. Pseudopod_Reach: 5 sinuous grasping arms reaching forward toward the ink boulder
        rext = sum(0.68 * (max(0.0, u.dot(rd)) ** 7) for rd in reach_arms)
        cy = -0.012 * u.y * rext * (1.0 + 0.45 * math.sin(7.0 * u.z + seed))
        cz = -0.012 * u.z * rext * (1.0 + 0.45 * math.cos(7.0 * u.y - seed))
        rr = radius * (0.92 + 0.14 * fwd + sum(amp * 0.85 * (max(0.0, u.dot(ad)) ** p) for ad, amp, p in arms))
        sk_reach.data[idx].co = Vector((u.x * rr + approach_sign * radius * (0.95 * rext + 0.18 * fwd), u.y * rr * 0.86 + cy, u.z * rr * 0.96 + cz))
        # 2. Engulf_Wrap: phagocytic cup hugging ink boulder + undulating ruffled rim ridges
        rim = 0.12 * math.exp(-(((u.x * approach_sign) - 0.35) * 3.4) ** 2) * (0.6 + 0.4 * math.sin(10.0 * math.atan2(u.z, u.y) + seed))
        cup_r = radius * (1.06 + 0.16 * r_perp + 0.14 * fwd + rim + sum(0.20 * (max(0.0, u.dot(ad)) ** 4) for ad, _, _ in arms))
        sk_engulf.data[idx].co = Vector((u.x * cup_r * 1.10 + approach_sign * 0.004 * fwd, u.y * cup_r * 0.92, u.z * cup_r * 1.05))
        # 3. Apop_Bleb: dramatic surface blebbing & swelling during apoptosis
        if sk_bleb is not None:
            rb = radius * (1.10 + 0.05 * math.sin(12.0 * u.x + seed) + sum(ba * (max(0.0, u.dot(bd)) ** 7) for bd, ba in blebs))
            sk_bleb.data[idx].co = Vector((u.x * rb, u.y * rb * 0.95, u.z * rb))

    # Glowing bi-lobed kidney macrophage nucleus
    bm_n, nr = bmesh.new(), radius * 0.35
    bmesh.ops.create_icosphere(bm_n, subdivisions=3, radius=nr)
    for v in bm_n.verts:
        nx, ny, nz = v.co.x / max(1e-5, nr), v.co.y / max(1e-5, nr), v.co.z / max(1e-5, nr)
        isthmus = 1.0 - 0.36 * math.exp(-((nz * 2.5) ** 2)) * (0.45 + 0.55 * max(0.0, nx * approach_sign))
        bulge = 1.0 + 0.18 * math.exp(-((abs(nz) - 0.65) * 2.6) ** 2)
        chrom = 1.0 + 0.04 * math.sin(7.0 * nx + seed) * math.cos(6.5 * ny)
        v.co = Vector((v.co.x * 0.84 * isthmus * chrom - 0.32 * approach_sign * nr * nz * nz, v.co.y * 0.68 * bulge * chrom, v.co.z * 1.32 * bulge))
    nuc = _bm_obj(f"{name}_Nucleus", bm_n, [mat_nuc], col, smooth=True, shadow=False)
    nuc.parent, nuc.location = root, Vector((-0.34 * approach_sign * radius, 0.08 * radius, 0.14 * radius))

    # 22 varied-size amber/pink lysosomes (slot 0) + every 3rd = larger ink-laden phagosome (slot 1)
    bm_v = bmesh.new()
    v_mats = [mat_lyso or mat_nuc] + ([mat_phago] if mat_phago is not None else [])
    for k, d in enumerate(_unit_dirs(22, seed + 53)):
        sr, vr = rng.uniform(0.48, 0.78), radius * rng.uniform(0.036, 0.088) * (1.25 if len(v_mats) > 1 and k % 3 == 0 else 1.0)
        off = Vector((d.x * radius * sr, d.y * radius * sr * 0.76, d.z * radius * sr * 0.90))
        prev_nf = len(bm_v.faces)
        res = bmesh.ops.create_icosphere(bm_v, subdivisions=2, radius=vr)
        sx, sy, sz = rng.uniform(0.85, 1.20), rng.uniform(0.85, 1.15), rng.uniform(0.85, 1.18)
        for v in res["verts"]:
            v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz)) + off
        if len(v_mats) > 1 and (k % 3 == 0):
            bm_v.faces.ensure_lookup_table()
            for fi_idx in range(prev_nf, len(bm_v.faces)):
                bm_v.faces[fi_idx].material_index = 1
    ves = _bm_obj(f"{name}_Vesicles", bm_v, v_mats, col, smooth=True, shadow=False)
    ves.parent = root
    filo = _build_filopodia(f"{name}_Filopodia", mem, root, radius, mat_mem, col, n_filo, seed) if n_filo > 0 else None
    return {"root": root, "membrane": mem, "nucleus": nuc, "vesicles": ves, "filopodia": filo, "sk_reach": sk_reach, "sk_engulf": sk_engulf, "sk_bleb": sk_bleb}


def _animate_m1_and_apop_vesicles(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Animate M1 dying relay macrophage (601..1074) + 16 dispersing apoptotic vesicles (1035..1130)."""
    m1_mat = mats["macrophage_m1_membrane"]
    m1 = _build_macrophage("TMW_Macrophage_M1", C.MACROPHAGE_RADIUS, m1_mat, mats["macrophage_nucleus"], mats.get("macrophage_lysosome"), col, seed=11, approach_sign=1.0, subdivs=4, add_bleb_sk=True, mat_phago=mats.get("macrophage_phagosome_ink"), n_filo=28)
    root, mem, nuc, ves, fil = m1["root"], m1["membrane"], m1["nucleus"], m1["vesicles"], m1["filopodia"]
    for fi, s_f in ((601, 1.0), (945, 1.0), (1035, 0.55), (1074, 0.30)):  # filopodia retract during apoptosis
        _key_xform(fil, fi, sc=(s_f, s_f, s_f))
    reach_p, eng_p, bleb_p, apop_p, alpha_p = [], [], [], [], []
    kfs = sorted(set(range(601, 1076, 4)) | {601, 610, 665, 700, 745, 785, 860, 945, 995, 1035, 1055, 1073, 1074})
    for fi in kfs:
        st, apop_t = C.m1_state_at(fi), sa.smootherstep(945.0, 1035.0, float(fi))
        reach_t = sa.smootherstep(612.0, 695.0, float(fi)) * (1.0 - sa.smootherstep(705.0, 775.0, float(fi)))
        sc, ft, wob = float(st["scale"]), float(st["fade_t"]), 0.05 * math.sin(0.07 * (fi - 601))
        _key_xform(root, fi, Vector(st["pos"]), Euler((wob * 0.6, wob, 0.10 * math.sin(0.04 * (fi - 601))), "XYZ"), (sc, sc, sc))
        reach_p.append((fi, reach_t)); eng_p.append((fi, float(st["engulf_t"]) * (1.0 - 0.35 * ft)))
        bleb_p.append((fi, apop_t + 0.30 * ft)); apop_p.append((fi, apop_t)); alpha_p.append((fi, float(st["alpha"])))
        if fi >= 1035:
            ns = max(0.04, 1.0 - 0.96 * ft)
            _key_xform(nuc, fi, sc=(ns, ns, ns)); _key_xform(ves, fi, sc=(ns, ns, ns))
    for obj in (nuc, ves):
        _key_xform(obj, 601, sc=(1.0, 1.0, 1.0)); _key_xform(obj, 1034, sc=(1.0, 1.0, 1.0))
    _key_sk(m1["sk_reach"], reach_p); _key_sk(m1["sk_engulf"], eng_p); _key_sk(m1["sk_bleb"], bleb_p)
    sa.set_fcurve_interp(mem.data.shape_keys, interp="LINEAR")
    _key_mat_val(m1_mat, "M1_ApopMix", apop_p); _key_mat_val(m1_mat, "M1_Alpha", alpha_p)
    _fin((root, mem, nuc, ves, fil), [(601, 1074)], ("location", "rotation_euler", "scale"))

    apop_mat = m1_mat.copy() if m1_mat is not None else None
    if apop_mat is not None:
        apop_mat.name = "TMW_M1_ApopVesicle_Mat"
        _key_mat_val(apop_mat, "M1_ApopMix", [(1035, 1.0), (1130, 1.0)])
        _key_mat_val(apop_mat, "M1_Alpha", [(1035, 0.94), (1072, 0.84), (1129, 0.0)])
    rng, vesicles, f_b = random.Random(1035), [], C.EV["m1_burst_release"]
    v_kfs = sorted(set(range(f_b, f_b + 96, 5)) | {f_b, f_b + 4, f_b + 16, f_b + 95})
    for idx, d in enumerate(_unit_dirs(16, 1035)):
        bm_av = bmesh.new()
        bmesh.ops.create_icosphere(bm_av, subdivisions=2, radius=rng.uniform(0.0040, 0.0085))
        bmesh.ops.scale(bm_av, vec=(rng.uniform(1.05, 1.24), rng.uniform(0.84, 0.98), rng.uniform(0.88, 1.04)), verts=bm_av.verts[:])
        av = _bm_obj(f"TMW_M1_ApopVesicle_{idx:02d}", bm_av, [apop_mat or m1_mat], col, smooth=True, shadow=False)
        r0, r1 = rng.uniform(0.034, 0.048), rng.uniform(0.095, 0.152)
        spin = (rng.uniform(-4.5, 4.5), rng.uniform(-4.5, 4.5), rng.uniform(-4.5, 4.5))
        for fi in v_kfs:
            u = sa.clamp((fi - float(f_b)) / 95.0, 0.0, 1.0)
            pos = Vector(C.HERO_INK_POS) + d * sa.lerp(r0, r1, 1.0 - ((1.0 - u) ** 2.3)) + Vector((0.0, 0.0, 0.014 * math.sin(math.pi * u)))
            sc = sa.lerp(0.32, 1.0, sa.smoothstep(0.0, 0.14, u)) * sa.lerp(1.0, 0.06, sa.smoothstep(0.55, 1.0, u))
            _key_xform(av, fi, pos, Euler((spin[0] * u, spin[1] * u, spin[2] * u), "XYZ"), (sc, sc, sc))
        _fin((av,), [(f_b, f_b + 95)], ("location", "rotation_euler", "scale")); vesicles.append(av)
    return {"m1": m1, "apop_vesicles": vesicles}


def _animate_m2_and_patrols(col: Any, mats: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Animate M2 recapture macrophage (1045..1716) + 3 living patrol macrophages (601..1716)."""
    m2_mat, lyso_mat, phago = mats["macrophage_m2_membrane"], mats.get("macrophage_lysosome"), mats.get("macrophage_phagosome_ink")
    m2 = _build_macrophage("TMW_Macrophage_M2", C.MACROPHAGE_RADIUS, m2_mat, mats["macrophage_nucleus"], lyso_mat, col, seed=29, approach_sign=-1.0, subdivs=4, mat_phago=phago, n_filo=32)
    root, reach_p, eng_p, alpha_p = m2["root"], [], [], []
    kfs = sorted(set(range(1045, 1717, 4)) | {1045, 1055, 1090, 1140, 1338, 1348, 1360, 1545, 1605, 1665, 1716})
    for fi in kfs:
        st = C.m2_state_at(fi)
        sc, sw, wob = float(st["scale"]), float(st["sweep_t"]), 0.04 * math.sin(0.065 * (fi - 1045))
        reach_t = sa.smootherstep(1048.0, 1092.0, float(fi)) * (1.0 - sa.smootherstep(1098.0, 1140.0, float(fi)))
        sw_reach = 0.45 * sa.smootherstep(1540.0, 1590.0, float(fi)) * (1.0 - 0.4 * sa.smoothstep(1660.0, 1716.0, float(fi)))
        _key_xform(root, fi, Vector(st["pos"]), Euler((wob, math.radians(-14.0 * sw) + wob * 0.5, 0.06 * math.cos(0.05 * (fi - 1045))), "XYZ"), (sc * (1.0 + 0.14 * sw), sc, sc * (1.0 - 0.10 * sw)))
        reach_p.append((fi, max(reach_t, sw_reach))); eng_p.append((fi, float(st["engulf_t"]) * (1.0 - 0.48 * sw))); alpha_p.append((fi, float(st["alpha"])))
    _key_sk(m2["sk_reach"], reach_p); _key_sk(m2["sk_engulf"], eng_p)
    sa.set_fcurve_interp(m2["membrane"].data.shape_keys, interp="LINEAR")
    _key_mat_val(m2_mat, "M2_Alpha", alpha_p)
    _fin((root, m2["membrane"], m2["nucleus"], m2["vesicles"], m2["filopodia"]), [(1045, 1716)], ("location", "rotation_euler", "scale"))

    patrol_mat = mats.get("macrophage_patrol") or mats.get("macrophage_patrol_membrane") or m2_mat
    patrols, p_kfs = [], sorted(set(range(601, 1717, 15)) | {601, 1530, 1605, 1716})
    for idx, (pname, bpos, rad, seed) in enumerate(PATROL_SPECS):
        pm = _build_macrophage(pname, rad, patrol_mat, mats["macrophage_nucleus"], lyso_mat, col, seed=seed, approach_sign=1.0 if idx != 1 else -1.0, subdivs=3, mat_phago=phago)
        pr, pr_reach = pm["root"], []
        for fi in p_kfs:
            ph = 0.018 * (fi - 601) + idx * 1.9
            p = Vector((bpos[0] + 0.008 * math.sin(ph), bpos[1] + 0.005 * math.cos(ph * 0.7), bpos[2] + 0.007 * math.cos(ph * 1.1)))
            if idx == 0 and fi >= 1530:
                p = p.lerp(Vector((40.15, 0.045, 0.055)), sa.smootherstep(1530.0, 1716.0, float(fi)))
            sc = 1.0 + 0.04 * math.sin(ph * 1.4)
            _key_xform(pr, fi, p, Euler((0.08 * math.sin(ph), 0.06 * math.cos(ph), 0.12 * math.sin(ph * 0.5)), "XYZ"), (sc, sc, sc))
            pr_reach.append((fi, 0.18 + 0.14 * math.sin(ph * 1.1)))
        _key_sk(pm["sk_reach"], pr_reach); sa.set_fcurve_interp(pm["membrane"].data.shape_keys, interp="LINEAR")
        _fin((pr, pm["membrane"], pm["nucleus"], pm["vesicles"]), [(601, 1716)], ("location", "rotation_euler", "scale"))
        patrols.append(pm)
    return m2, patrols


def build_macrophages_and_ink(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build Stage 2 (X = +40 m) smooth EM ink clumps & living amoebic macrophages (M1..M5)."""
    mats = {**mats, **S2M.build_macrophage_mats()}  # V4 local override (shared facade dict untouched)
    ink_mat = mats["tattoo_ink_boulder"]
    hero_boulder = _build_ink_agglomerate("TMW_HeroInkBoulder", C.HERO_INK_POS, C.HERO_INK_RADIUS, ink_mat, col, seed=7, subdivs=3)
    bg_clusters = [_build_ink_agglomerate(f"TMW_BgInkCluster_{i:02d}", p, r, ink_mat, col, seed=sd, subdivs=2) for i, (p, r, sd) in enumerate(BG_INK_SPECS)]
    _fin(bg_clusters, [(601, 1716)]); _fin((hero_boulder,), [(601, C.EV["ink_shatter"] - 1)])

    m1_pack, (m2_pack, patrols) = _animate_m1_and_apop_vesicles(col, mats), _animate_m2_and_patrols(col, mats)
    if isinstance(local_roots, dict):
        for k, v in (("hero_ink", hero_boulder), ("m1", m1_pack["m1"]["root"]), ("m2", m2_pack["root"])):
            local_roots.setdefault(k, v)
    return {
        "hero_ink_boulder": hero_boulder, "bg_ink_clusters": bg_clusters,
        "m1_root": m1_pack["m1"]["root"], "m1_membrane": m1_pack["m1"]["membrane"],
        "m1_nucleus": m1_pack["m1"]["nucleus"], "m1_vesicles": m1_pack["m1"]["vesicles"],
        "m1_apop_vesicles": m1_pack["apop_vesicles"],
        "m2_root": m2_pack["root"], "m2_membrane": m2_pack["membrane"],
        "m2_nucleus": m2_pack["nucleus"], "m2_vesicles": m2_pack["vesicles"],
        "patrol_macrophages": [p["root"] for p in patrols],
    }
