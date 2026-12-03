"""
hero_macrophages_laser.py — Stage 2 Macrophage Swarm, Relay & Picosecond Laser Shatter
Episode: `tattoo-macrophage-war` (Blender 5.3.0 Cycles AgX Standard, <= 335 lines).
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

import cc0_assets as cc0, studio_animation as sa, studio_physics as phys, studio_vfx as vfx, tmw_contract as C  # noqa: E402

NOZZLE_ID = C.ASSET_IDS.get("blendkit_laser_nozzle", "86116550-5fbb-4891-b3a2-34323383250b")
BG_INK_SPECS = (((39.88, 0.06, 0.105), 0.017, 21), ((40.12, 0.07, 0.125), 0.015, 22), ((39.92, 0.08, 0.145), 0.014, 23), ((40.10, 0.08, 0.085), 0.016, 24))
PATROL_SPECS = (("TMW_Macrophage_M3", (39.90, 0.095, 0.165), 0.036, 31), ("TMW_Macrophage_M4", (40.14, 0.120, 0.162), 0.038, 32), ("TMW_Macrophage_M5", (39.85, 0.135, 0.068), 0.035, 33))


def _bm_obj(name: str, bm: Any, mats_list: list[Any], col: Any, smooth: bool = True, shadow: bool = True) -> Any:
    """Append materials BEFORE `bm.to_mesh()` (mandatory Blender 5.3 rule) and link object."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        if m is not None: mesh.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces: f.smooth = smooth
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = shadow; col.objects.link(obj)
    return obj

def _key_xform(obj: Any, fi: int, loc: Any = None, rot: Any = None, sc: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", sc)):
        if val is not None: setattr(obj, attr, val); obj.keyframe_insert(attr, frame=fi)

def _fin(objs: Sequence[Any], wins: list[tuple[int, int]], paths: tuple[str, ...] = ()) -> None:
    for obj in objs:
        if paths: sa.set_fcurve_interp(obj, interp="LINEAR", data_paths=paths)
        sa.keyframe_visibility(obj, wins, C.TOTAL_FRAMES)

def _key_mat_val(mat: Any, node_name: str, pairs: Sequence[tuple[int, float]]) -> None:
    if mat is None or not getattr(mat, "use_nodes", False) or mat.node_tree is None: return
    node = mat.node_tree.nodes.get(node_name)
    if node is None or not node.outputs: return
    sock = node.outputs[0]
    for fi, val in pairs: sock.default_value = float(val); sock.keyframe_insert("default_value", frame=int(fi))
    sa.set_fcurve_interp(mat.node_tree, interp="LINEAR")

def _key_sk(sk: Any, pairs: Sequence[tuple[int, float]]) -> None:
    for fi, val in pairs: sk.value = float(val); sk.keyframe_insert("value", frame=int(fi))

def _unit_dirs(count: int, seed: int) -> list[Vector]:
    rng = random.Random(seed)
    return [Vector((math.sqrt(max(0.0, 1.0 - z * z)) * math.cos(p), math.sqrt(max(0.0, 1.0 - z * z)) * math.sin(p), z)).normalized()
            for i in range(count) for z in (sa.clamp(sa.lerp(-0.85, 0.85, (i + 0.5) / float(count)) + rng.uniform(-0.12, 0.12), -0.96, 0.96),)
            for p in (i * 2.399963 + rng.uniform(-0.35, 0.35),)]


def _build_craggy_boulder(name: str, pos: Sequence[float], radius: float, mat: Any, col: Any, seed: int, subdivs: int = 3) -> Any:
    """Faceted obsidian mineral ink boulder with sharp volcanic cleavage planes."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivs, radius=float(radius))
    planes = [(d, random.Random(seed + k).uniform(0.76, 0.94)) for k, d in enumerate(_unit_dirs(8, seed))]
    lobes = [(d, random.Random(seed + 40 + k).uniform(0.10, 0.22)) for k, d in enumerate(_unit_dirs(6, seed + 17))]
    for v in bm.verts:
        u = v.co.normalized()
        bump = 1.0 + 0.08 * math.sin(4.1 * u.x + seed) * math.cos(3.7 * u.y - seed) + sum(a * (max(0.0, u.dot(ld)) ** 3) for ld, a in lobes)
        p = u * (radius * bump)
        for pn, lim in planes:
            if (proj := p.dot(pn)) > (cap := radius * lim):
                p -= pn * (proj - cap) * 0.72
        v.co = Vector((p.x * 1.08, p.y * 0.88, p.z * 0.96))
    obj = _bm_obj(name, bm, [mat], col, smooth=False, shadow=True)
    obj.location = Vector((float(pos[0]), float(pos[1]), float(pos[2])))
    return obj


def _build_macrophage(
    name: str, radius: float, mat_mem: Any, mat_nuc: Any, col: Any,
    seed: int = 10, approach_sign: float = 1.0, subdivs: int = 4, add_bleb_sk: bool = False,
) -> dict[str, Any]:
    """Amoebic macrophage: 7-lobe membrane + Engulf_Stretch/Apop_Bleb keys + lobed nucleus + 8 vesicles."""
    root = bpy.data.objects.new(f"{name}_Root", None)
    root.rotation_mode = "XYZ"; col.objects.link(root)

    bm, rng = bmesh.new(), random.Random(seed)
    bmesh.ops.create_icosphere(bm, subdivisions=subdivs, radius=float(radius))
    lobes, blebs = _unit_dirs(7, seed), _unit_dirs(10, seed + 99)
    lobe_amps, u_cache = [rng.uniform(0.14, 0.24) for _ in lobes], []
    for v in bm.verts:
        u = v.co.normalized(); u_cache.append(u.copy())
        r_cur = radius * (0.94 + 0.05 * math.sin(3.3 * u.x + seed) * math.cos(3.1 * u.z - seed) + sum(a * (max(0.0, u.dot(ld)) ** 4) for ld, a in zip(lobes, lobe_amps)))
        v.co = Vector((u.x * r_cur, u.y * r_cur * 0.86, u.z * r_cur * 0.98))

    mem = _bm_obj(f"{name}_Membrane", bm, [mat_mem], col, smooth=True, shadow=False); mem.parent = root
    mem.shape_key_add(name="Basis", from_mix=False)
    sk_eng = mem.shape_key_add(name="Engulf_Stretch", from_mix=False); sk_eng.value = 0.0
    sk_bleb = mem.shape_key_add(name="Apop_Bleb", from_mix=False) if add_bleb_sk else None
    if sk_bleb is not None:
        sk_bleb.value = 0.0
    for idx, u in enumerate(u_cache):
        fwd, rwrap = max(0.0, u.x * approach_sign), math.sqrt(max(0.0, 1.0 - u.x * u.x))
        re = radius * (1.06 + 0.14 * rwrap + 0.16 * fwd + sum(0.24 * (max(0.0, u.dot(ld)) ** 3) for ld in lobes))
        sk_eng.data[idx].co = Vector((u.x * re * 1.08 + approach_sign * 0.004 * fwd, u.y * re * 0.90, u.z * re * 1.04))
        if sk_bleb is not None:
            rb = radius * (1.08 + sum(0.36 * (max(0.0, u.dot(bd)) ** 6) for bd in blebs))
            sk_bleb.data[idx].co = Vector((u.x * rb, u.y * rb * 0.94, u.z * rb))

    bm_n, nr = bmesh.new(), radius * 0.31
    bmesh.ops.create_icosphere(bm_n, subdivisions=3, radius=nr)
    for v in bm_n.verts:
        nx, nz = v.co.x / max(1e-5, nr), v.co.z / max(1e-5, nr)
        pinch = 1.0 - 0.24 * math.exp(-((nz * 2.2) ** 2)) * max(0.0, nx * approach_sign)
        v.co = Vector((v.co.x * 0.84 * pinch - 0.26 * approach_sign * nr * nz * nz, v.co.y * 0.66, v.co.z * 1.28))
    nuc = _bm_obj(f"{name}_Nucleus", bm_n, [mat_nuc], col, smooth=True, shadow=False)
    nuc.parent, nuc.location = root, Vector((-0.34 * approach_sign * radius, 0.08 * radius, 0.16 * radius))

    bm_v = bmesh.new()
    for d in _unit_dirs(8, seed + 53):
        off = Vector((d.x * radius * 0.68, d.y * radius * 0.54, d.z * radius * 0.68))
        for v in bmesh.ops.create_icosphere(bm_v, subdivisions=1, radius=radius * rng.uniform(0.055, 0.095))["verts"]:
            v.co += off
    ves = _bm_obj(f"{name}_Vesicles", bm_v, [mat_nuc], col, smooth=True, shadow=False); ves.parent = root
    return {"root": root, "membrane": mem, "nucleus": nuc, "vesicles": ves, "sk_engulf": sk_eng, "sk_bleb": sk_bleb}


def _animate_m1_and_apop_vesicles(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Animate M1 dying relay macrophage (601..1074) + 14 apoptotic burst vesicles (1035..1130)."""
    m1_mat = mats["macrophage_m1_membrane"]
    m1 = _build_macrophage("TMW_Macrophage_M1", C.MACROPHAGE_RADIUS, m1_mat, mats["macrophage_nucleus"], col, seed=11, approach_sign=1.0, subdivs=4, add_bleb_sk=True)
    root, mem, nuc, ves = m1["root"], m1["membrane"], m1["nucleus"], m1["vesicles"]
    eng_p, bleb_p, apop_p, alpha_p = [], [], [], []
    for fi in sorted(set(range(601, 1076, 4)) | {601, 610, 700, 785, 860, 945, 1035, 1055, 1073, 1075}):
        st, apop_t = C.m1_state_at(fi), sa.smootherstep(945.0, 1035.0, float(fi))
        sc, ft, wob = float(st["scale"]), float(st["fade_t"]), 0.05 * math.sin(0.07 * (fi - 601))
        _key_xform(root, fi, Vector(st["pos"]), Euler((wob * 0.6, wob, 0.10 * math.sin(0.04 * (fi - 601))), "XYZ"), (sc, sc, sc))
        eng_p.append((fi, float(st["engulf_t"]) * (1.0 - 0.35 * ft))); bleb_p.append((fi, apop_t + 0.35 * ft))
        apop_p.append((fi, apop_t)); alpha_p.append((fi, float(st["alpha"])))
        if fi >= 1035:
            ns = max(0.04, 1.0 - 0.96 * ft)
            _key_xform(nuc, fi, sc=(ns, ns, ns)); _key_xform(ves, fi, sc=(ns, ns, ns))
    for obj in (nuc, ves):
        _key_xform(obj, 601, sc=(1.0, 1.0, 1.0)); _key_xform(obj, 1034, sc=(1.0, 1.0, 1.0))
    _key_sk(m1["sk_engulf"], eng_p); _key_sk(m1["sk_bleb"], bleb_p)
    _key_mat_val(m1_mat, "M1_ApopMix", apop_p); _key_mat_val(m1_mat, "M1_Alpha", alpha_p)
    _fin((root, mem, nuc, ves), [(601, 1074)], ("location", "rotation_euler", "scale"))

    apop_mat = m1_mat.copy() if m1_mat is not None else None
    if apop_mat is not None:
        apop_mat.name = "TMW_M1_ApopVesicle_Mat"
        _key_mat_val(apop_mat, "M1_ApopMix", [(1035, 1.0), (1130, 1.0)])
        _key_mat_val(apop_mat, "M1_Alpha", [(1035, 0.92), (1070, 0.85), (1128, 0.0)])
    rng, vesicles, f_b = random.Random(1035), [], C.EV["m1_burst_release"]
    v_kfs = sorted(set(range(f_b, f_b + 96, 5)) | {f_b, f_b + 4, f_b + 15, f_b + 95})
    for idx, d in enumerate(_unit_dirs(14, 1035)):
        bm_av = bmesh.new()
        bmesh.ops.create_icosphere(bm_av, subdivisions=2, radius=rng.uniform(0.0042, 0.0082))
        bmesh.ops.scale(bm_av, vec=(1.15, 0.90, 0.95), verts=bm_av.verts[:])
        av = _bm_obj(f"TMW_M1_ApopVesicle_{idx:02d}", bm_av, [apop_mat or m1_mat], col, smooth=True, shadow=False)
        r0, r1 = rng.uniform(0.036, 0.048), rng.uniform(0.095, 0.145)
        for fi in v_kfs:
            u = sa.clamp((fi - float(f_b)) / 95.0, 0.0, 1.0)
            pos = Vector(C.HERO_INK_POS) + d * sa.lerp(r0, r1, 1.0 - ((1.0 - u) ** 2.2)) + Vector((0.0, 0.0, 0.012 * math.sin(math.pi * u)))
            sc = sa.lerp(0.35, 1.0, sa.smoothstep(0.0, 0.14, u)) * sa.lerp(1.0, 0.08, sa.smoothstep(0.55, 1.0, u))
            _key_xform(av, fi, pos, sc=(sc, sc, sc))
        _fin((av,), [(f_b, f_b + 95)], ("location", "scale")); vesicles.append(av)
    return {"m1": m1, "apop_vesicles": vesicles}


def _animate_m2_and_patrols(col: Any, mats: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Animate M2 recapture macrophage (1045..1716) + 3 living patrol macrophages (601..1716)."""
    m2_mat = mats["macrophage_m2_membrane"]
    m2 = _build_macrophage("TMW_Macrophage_M2", C.MACROPHAGE_RADIUS, m2_mat, mats["macrophage_nucleus"], col, seed=29, approach_sign=-1.0, subdivs=4)
    root, eng_p, alpha_p = m2["root"], [], []
    for fi in sorted(set(range(1045, 1717, 4)) | {1045, 1055, 1140, 1338, 1348, 1360, 1545, 1605, 1665, 1716}):
        st = C.m2_state_at(fi)
        sc, sw, wob = float(st["scale"]), float(st["sweep_t"]), 0.04 * math.sin(0.065 * (fi - 1045))
        _key_xform(root, fi, Vector(st["pos"]), Euler((wob, math.radians(-14.0 * sw) + wob * 0.5, 0.06 * math.cos(0.05 * (fi - 1045))), "XYZ"), (sc * (1.0 + 0.14 * sw), sc, sc * (1.0 - 0.10 * sw)))
        eng_p.append((fi, float(st["engulf_t"]) * (1.0 - 0.45 * sw))); alpha_p.append((fi, float(st["alpha"])))
    _key_sk(m2["sk_engulf"], eng_p); _key_mat_val(m2_mat, "M2_Alpha", alpha_p)
    _fin((root, m2["membrane"], m2["nucleus"], m2["vesicles"]), [(1045, 1716)], ("location", "rotation_euler", "scale"))

    patrol_mat = mats.get("macrophage_patrol") or mats.get("macrophage_patrol_membrane") or m2_mat
    patrols, p_kfs = [], sorted(set(range(601, 1717, 15)) | {601, 1530, 1605, 1716})
    for idx, (pname, bpos, rad, seed) in enumerate(PATROL_SPECS):
        pm = _build_macrophage(pname, rad, patrol_mat, mats["macrophage_nucleus"], col, seed=seed, approach_sign=1.0 if idx != 1 else -1.0, subdivs=3)
        pr = pm["root"]
        for fi in p_kfs:
            ph = 0.018 * (fi - 601) + idx * 1.9
            p = Vector((bpos[0] + 0.008 * math.sin(ph), bpos[1] + 0.005 * math.cos(ph * 0.7), bpos[2] + 0.007 * math.cos(ph * 1.1)))
            if idx == 0 and fi >= 1530:
                p = p.lerp(Vector((40.15, 0.045, 0.055)), sa.smootherstep(1530.0, 1716.0, float(fi)))
            sc = 1.0 + 0.04 * math.sin(ph * 1.4)
            _key_xform(pr, fi, p, Euler((0.08 * math.sin(ph), 0.06 * math.cos(ph), 0.12 * math.sin(ph * 0.5)), "XYZ"), (sc, sc, sc))
        _fin((pr, pm["membrane"], pm["nucleus"], pm["vesicles"]), [(601, 1716)], ("location", "rotation_euler", "scale"))
        patrols.append(pm)
    return m2, patrols


def _build_fallback_laser_nozzle(col: Any, mats: dict[str, Any]) -> Any:
    """Clean lathe-turned clinical picosecond laser handpiece fallback (tip at local Z = -0.055)."""
    root = bpy.data.objects.new("TMW_LaserNozzleRoot", None); col.objects.link(root)
    mat = mats.get("laser_nozzle_body") or mats.get("needle_steel") or mats["tattoo_ink_boulder"]
    bm, segs = bmesh.new(), 32
    prof = [(-0.055, 0.007), (-0.048, 0.012), (-0.032, 0.014), (-0.020, 0.021), (0.012, 0.022), (0.020, 0.026), (0.052, 0.026), (0.062, 0.022), (0.085, 0.020)]
    rings = [[bm.verts.new((r * math.cos(math.tau * k / segs), r * math.sin(math.tau * k / segs), z)) for k in range(segs)] for z, r in prof]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segs):
            bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    _bm_obj("TMW_LaserNozzleBody", bm, [mat], col, smooth=True, shadow=True).parent = root
    return root


def _build_laser_nozzle_and_beam(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    """Load Blendkit laser handpiece at LASER_NOZZLE_POS + razor-straight 1064 nm core & halo rays."""
    try:
        nozzle = cc0.load_blendkit_model(NOZZLE_ID, root_name="TMW_LaserNozzleRoot", collection=col, target_max_dim_m=0.14, ground_z0=False)
    except Exception:
        nozzle = _build_fallback_laser_nozzle(col, mats)
    for ch in list(nozzle.children_recursive):
        if ch.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(ch, do_unlink=True)
    bpy.context.view_layer.update()
    if meshes := [o for o in nozzle.children_recursive if o.type == "MESH"]:
        pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        dx, dy, dz = (max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))
        if dx > max(dy, dz):
            for c in nozzle.children: c.rotation_euler.y += math.pi * 0.5
        elif dy > max(dx, dz):
            for c in nozzle.children: c.rotation_euler.x += math.pi * 0.5
        bpy.context.view_layer.update()
        p2 = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        shift = Vector((-0.5 * (max(p.x for p in p2) + min(p.x for p in p2)), -0.5 * (max(p.y for p in p2) + min(p.y for p in p2)), -0.055 - min(p.z for p in p2)))
        for c in nozzle.children:
            c.location += shift

    base_pos, f_fire = Vector(C.LASER_NOZZLE_POS), float(C.EV["laser_fire"])
    nozzle.location = base_pos
    for fi in sorted(set(range(1201, 1531, 12)) | {1201, 1337, 1338, 1341, 1346, 1354, 1368, 1530}):
        _key_xform(nozzle, fi, base_pos + Vector((0.0, 0.0, 0.0032 * sa.recoil_impulse(fi - f_fire, peak_frame=3.0, settle_frames=20.0, back_overshoot=0.14))))
    _fin((nozzle, *nozzle.children_recursive), [(1201, 1530)], ("location",))

    p_start, p_end, beam_mat = (40.0, 0.0, 0.315), C.HERO_INK_POS, mats["laser_beam_1064"]
    core = vfx.build_straight_optical_ray("TMW_LaserBeamCore", p_start, p_end, radius_m=0.0055, mat=beam_mat, collection=col)
    halo = vfx.build_straight_optical_ray("TMW_LaserBeamHalo", p_start, p_end, radius_m=0.012, mat=beam_mat, collection=col)
    beam_len = float((Vector(p_end) - Vector(p_start)).length)
    b_kfs = sorted(set(range(1218, 1370, 2)) | {1, 1219, 1220, 1337, 1338, 1348, 1354, 1366, 1368, 1800})
    _key_mat_val(beam_mat, "Laser_Strength", [(fi, 18.0 * C.laser_pulse_intensity_at(fi)) for fi in b_kfs])
    for fi in b_kfs:
        rs = sa.lerp(0.32, 1.15, sa.clamp(C.laser_pulse_intensity_at(fi), 0.0, 1.0))
        _key_xform(core, fi, sc=(rs, rs, beam_len)); _key_xform(halo, fi, sc=(rs * 1.12, rs * 1.12, beam_len))
    _fin((core, halo), [(1220, 1368)], ("scale",))
    return nozzle, core, halo


def _build_voronoi_shatter_and_shockwave(col: Any, mats: dict[str, Any], hero_boulder: Any) -> tuple[list[Any], Any]:
    """Voronoi-shatter hero ink boulder into 36 beveled micro-fragments + expanding shockwave torus."""
    ink_mat, rng = mats["tattoo_ink_boulder"], random.Random(42)
    bpy.context.view_layer.update()
    shards = phys.shatter_mesh_voronoi(hero_boulder, shard_count=36, bevel_width=0.0008, inner_material=ink_mat, seed=42, collection=col)
    while len(shards) < 36:
        d = _unit_dirs(1, 200 + len(shards))[0]
        shards.append(_build_craggy_boulder(f"TMW_InkShard_Extra_{len(shards):02d}", Vector(C.HERO_INK_POS) + d * rng.uniform(0.006, 0.026), rng.uniform(0.0038, 0.0068), ink_mat, col, seed=300 + len(shards), subdivs=1))

    f_shat, hero_c, lv0, lv1 = C.EV["ink_shatter"], Vector(C.HERO_INK_POS), Vector(C.LYMPH_VESSEL_START), Vector(C.LYMPH_VESSEL_END)
    s_kfs = sorted(set(range(f_shat, f_shat + 48, 3)) | set(range(f_shat + 48, 1717, 6)) | {f_shat, f_shat + 1, 1530, 1531, 1605, 1716})
    for idx, sh in enumerate(shards):
        p0, dv = sh.location.copy(), sh.location - hero_c
        dir_v = dv.normalized() if dv.length > 1e-5 else _unit_dirs(1, 500 + idx)[0]
        burst_d, swirl = rng.uniform(0.015, 0.095), Vector((rng.uniform(-0.010, 0.010), rng.uniform(-0.008, 0.008), rng.uniform(-0.010, 0.012)))
        om, stagger, lu_off = tuple(rng.uniform(-14.0, 14.0) for _ in range(3)), rng.uniform(0.0, 0.22), rng.uniform(-0.08, 0.14)
        m2_off, p_end = Vector((rng.uniform(-0.018, 0.018), rng.uniform(-0.012, 0.012), rng.uniform(-0.016, 0.016))), p0 + dir_v * burst_d + swirl
        sh.rotation_mode = "XYZ"
        for fi in s_kfs:
            prog = C.shatter_progress_at(fi)
            if fi <= 1530:
                e = sa.clamp(prog / 0.70, 0.0, 1.0)
                pos, sc, rmul = p0 + dir_v * (burst_d * e) + swirl * (e * e), sa.lerp(1.0, 0.72, e), e
            else:
                se = sa.smootherstep(stagger, 1.0, sa.clamp((prog - 0.70) / 0.30, 0.0, 1.0))
                vp = lv0.lerp(lv1, sa.clamp((fi - 1605.0) / 111.0 + lu_off, 0.0, 1.0)) + m2_off * 0.45
                tgt = (Vector(C.macrophage_m2_pos_at(fi)) + m2_off * sa.lerp(1.0, 0.55, se)).lerp(vp, sa.smoothstep(1600.0, 1716.0, float(fi)) * 0.55)
                pos, sc, rmul = p_end.lerp(tgt, se), sa.lerp(0.72, 0.42, se), 1.0 + 0.5 * se
            _key_xform(sh, fi, pos, Euler((om[0] * rmul, om[1] * rmul, om[2] * rmul), "XYZ"), (sc, sc, sc))
        _fin((sh,), [(f_shat, 1716)], ("location", "rotation_euler", "scale"))

    bm_t, maj_s, min_s, r_min = bmesh.new(), 48, 14, 0.055
    t_rings = [[bm_t.verts.new(((1.0 + r_min * math.cos(math.tau * j / min_s)) * math.cos(math.tau * i / maj_s),
                                (1.0 + r_min * math.cos(math.tau * j / min_s)) * math.sin(math.tau * i / maj_s),
                                r_min * math.sin(math.tau * j / min_s))) for j in range(min_s)] for i in range(maj_s)]
    for i in range(maj_s):
        for j in range(min_s):
            bm_t.faces.new((t_rings[i][j], t_rings[(i + 1) % maj_s][j], t_rings[(i + 1) % maj_s][(j + 1) % min_s], t_rings[i][(j + 1) % min_s]))
    shock_mat = mats["shockwave_ring"]
    ring = _bm_obj("TMW_ShockwaveRing", bm_t, [shock_mat], col, smooth=True, shadow=False)
    ring.location, ring.rotation_euler = hero_c, Euler((math.radians(74.0), math.radians(8.0), 0.0), "XYZ")
    shock_pairs = [(f_shat - 1, 0.0)]
    for fi in sorted(set(range(f_shat, f_shat + 51, 2)) | {f_shat, f_shat + 4, f_shat + 50}):
        u = sa.clamp((fi - float(f_shat)) / 50.0, 0.0, 1.0)
        rad = sa.lerp(0.01, 0.16, 1.0 - ((1.0 - u) ** 2.2))
        _key_xform(ring, fi, sc=(rad, rad, rad * sa.lerp(1.15, 0.45, u)))
        shock_pairs.append((fi, 12.0 * (1.0 - sa.smootherstep(0.06, 1.0, u))))
    _key_mat_val(shock_mat, "Shock_Strength", shock_pairs)
    _fin((ring,), [(f_shat, f_shat + 50)], ("scale",))
    return shards, ring


def build_hero_macrophages_and_laser(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build Stage 2 (X = +40 m) ink boulders, macrophages (M1..M5), 1064 nm laser & Voronoi shatter."""
    ink_mat = mats["tattoo_ink_boulder"]
    hero_boulder = _build_craggy_boulder("TMW_HeroInkBoulder", C.HERO_INK_POS, C.HERO_INK_RADIUS, ink_mat, col, seed=7, subdivs=3)
    bg_clusters = [_build_craggy_boulder(f"TMW_BgInkCluster_{i:02d}", p, r, ink_mat, col, seed=sd, subdivs=2) for i, (p, r, sd) in enumerate(BG_INK_SPECS)]
    _fin(bg_clusters, [(601, 1716)])
    ink_shards, shockwave_ring = _build_voronoi_shatter_and_shockwave(col, mats, hero_boulder)
    _fin((hero_boulder,), [(601, C.EV["ink_shatter"] - 1)])
    m1_pack, (m2_pack, patrols) = _animate_m1_and_apop_vesicles(col, mats), _animate_m2_and_patrols(col, mats)
    nozzle, beam_core, beam_halo = _build_laser_nozzle_and_beam(col, mats)
    if isinstance(local_roots, dict):
        for k, v in (("hero_ink", hero_boulder), ("m1", m1_pack["m1"]["root"]), ("m2", m2_pack["root"]), ("laser_nozzle", nozzle), ("laser_beam", beam_core), ("shockwave_ring", shockwave_ring)):
            local_roots.setdefault(k, v)
    return {
        "hero_ink_boulder": hero_boulder, "bg_ink_clusters": bg_clusters,
        "m1_root": m1_pack["m1"]["root"], "m1_membrane": m1_pack["m1"]["membrane"],
        "m1_nucleus": m1_pack["m1"]["nucleus"], "m1_apop_vesicles": m1_pack["apop_vesicles"],
        "m2_root": m2_pack["root"], "m2_membrane": m2_pack["membrane"], "m2_nucleus": m2_pack["nucleus"],
        "patrol_macrophages": [p["root"] for p in patrols],
        "laser_nozzle_root": nozzle, "laser_beam_core": beam_core, "laser_beam_halo": beam_halo,
        "ink_shards": ink_shards, "shockwave_ring": shockwave_ring,
    }
