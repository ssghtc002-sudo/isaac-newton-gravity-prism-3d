"""v21_tp_cutaway_fx.py — S3-11 V21 Paper/Kraft/Pulp/Dust Materials, Conical Rewind Burst, CoreIntact Plugs & Cutaway FX (<= 340 lines, Blender 5.3)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent; _EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA, v21_tp_contract as C  # type: ignore[import-not-found]  # noqa: E402

_TF, _FPS, _ROLL_RAD, _CORE_RAD, _CORE_IN = int(C.TOTAL_FRAMES), float(C.FPS), float(C.ROLL_RAD), float(C.CORE_RAD), float(C.CORE_RAD) - 0.0020
_clamp, _lerp, _smooth = C.clamp, C.lerp, C.smoothstep

def kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(obj, a, v); obj.keyframe_insert(a, frame=fr)
def set_blur(obj: Any, enabled: bool) -> None:
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = enabled
def _pbr_file(folder: str, tokens: tuple[str, ...]) -> Path | None:
    d = _EP_PBR / folder
    return next((fp for fp in sorted(d.iterdir()) if fp.is_file() and fp.suffix.lower() in (".jpg", ".png") and any(t in fp.name.lower() for t in tokens)), None) if d.is_dir() else None
def _box_tex(nt: Any, vec: Any, fp: Path, nc: bool = False) -> Any:
    tx, img = nt.nodes.new("ShaderNodeTexImage"), bpy.data.images.load(str(fp), check_existing=True); img.colorspace_settings.name = "Non-Color" if nc else "sRGB"
    tx.image, tx.projection, tx.projection_blend = img, "BOX", 0.25; nt.links.new(vec, tx.inputs["Vector"]); return tx.outputs["Color"]
def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mix_rgba(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.clamp_factor = "RGBA", blend, True
    for i, v in ((0, fac), (6, a), (7, b)): (setattr(mx.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, mx.inputs[i]))
    return mx.outputs[2]
def _mr(nt: Any, sock: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    m = nt.nodes.new("ShaderNodeMapRange"); m.clamp, m.interpolation_type = True, "SMOOTHSTEP"
    m.inputs["From Min"].default_value, m.inputs["From Max"].default_value, m.inputs["To Min"].default_value, m.inputs["To Max"].default_value = f0, f1, t0, t1
    nt.links.new(sock, m.inputs["Value"]); return m.outputs["Result"]
def _bump(nt: Any, h: Any, strength: float, dist: float, prev: Any = None, inv: bool = False) -> Any:
    b = nt.nodes.new("ShaderNodeBump"); b.invert, b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = inv, strength, dist
    nt.links.new(h, b.inputs["Height"])
    if prev is not None: nt.links.new(prev, b.inputs["Normal"])
    return b.outputs["Normal"]
def cyl_uv(x: float, y: float, z: float, hh: float) -> tuple[float, float]:
    a = math.atan2(y, x); return ((a if a >= 0.0 else a + 2.0 * math.pi) / (2.0 * math.pi), 0.50 * (z + hh) / max(1e-5, 2.0 * hh))

def finish_mesh(name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any = None, weld: bool = True, recalc: bool = True, split_sharp: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if weld: bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if split_sharp:
        bm.normal_update()
        se = [e for e in bm.edges if len(e.link_faces) == 2 and (e.link_faces[0].smooth != e.link_faces[1].smooth or e.calc_face_angle(0.0) > math.radians(35.0))]
        if se: bmesh.ops.split_edges(bm, edges=se)
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj

def _make_ragged_strip(name: str, ln: float, wd: float, crl: float, tw: float, n_seg: int, seed: int, mat: Any, col: Any, parent: Any, shadow: bool = False, blur: bool = True) -> bpy.types.Object:
    """Asymmetric deckled-edge torn tissue strip with organic lengthwise crumple and fold crease."""
    rng, bm = random.Random(seed), bmesh.new(); ph1, ph2, ph3 = rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28); vs = []
    for i in range(n_seg + 1):
        s = i / float(n_seg); env = 1.0 - 0.72 * (abs(2.0 * s - 1.0) ** 1.45); cx = (s - 0.5) * ln
        cz = crl * (math.sin(2.1 * math.pi * s + ph1) + 0.38 * math.cos(4.3 * math.pi * s + ph2)); row = []
        for sgn, p_e in ((-1.0, ph2), (1.0, ph3)):
            hw = max(0.00035, 0.5 * wd * env * (0.55 + 0.45 * rng.uniform(0.55, 1.35) * (1.0 + 0.34 * math.sin(11.0 * s + p_e))))
            ang = tw * s + 0.25 * math.sin(5.0 * s + ph1)
            row.append(bm.verts.new((cx + rng.uniform(-0.0005, 0.0005) * ln * 12.0, sgn * hw * math.cos(ang), cz + sgn * hw * math.sin(ang))))
        vs.append(row)
    for i in range(n_seg): bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1])).smooth = True
    o = finish_mesh(name, bm, [mat], col, parent, weld=False, split_sharp=False); o.visible_shadow = shadow; set_blur(o, blur); return o

def make_torn_flake(name: str, rx: float, ry: float, cup: float, seed: int, mat: Any, col: Any, parent: Any, shadow: bool = False, blur: bool = True) -> bpy.types.Object:
    """Irregular 7-to-9-sided deckled torn 1-ply paper confetti flake with subtle 3D saddle curl."""
    rng, bm = random.Random(seed), bmesh.new(); n_s, ph = rng.randint(7, 9), rng.uniform(0.0, 6.28); vc = bm.verts.new((0.0, 0.0, cup * 0.45)); rim = []
    for k in range(n_s):
        a = 2.0 * math.pi * k / float(n_s) + rng.uniform(-0.22, 0.22); jag = rng.uniform(0.62, 1.32)
        rim.append(bm.verts.new((rx * jag * math.cos(a), ry * jag * math.sin(a), cup * (math.cos(2.0 * a + ph) - 0.25))))
    for k in range(n_s): bm.faces.new((vc, rim[k], rim[(k + 1) % n_s])).smooth = True
    o = finish_mesh(name, bm, [mat], col, parent, weld=False, split_sharp=False); o.visible_shadow = shadow; set_blur(o, blur); return o

def build_materials() -> dict[str, bpy.types.Material]:
    """V21 PBR 2-ply/1-ply paper (220 micro-crepe, lifted cutaway AO, bevel-faded cap bump), spiral kraft core, off-white wad, shadowed shred & dust puff."""
    mats: dict[str, bpy.types.Material] = {}
    p1_c, p1_r = _pbr_file("Paper001_2K-JPG", ("_color",)), _pbr_file("Paper001_2K-JPG", ("_disp", "_roughness"))
    p3_c, p3_r = _pbr_file("Paper003_2K-JPG", ("_color",)), _pbr_file("Paper003_2K-JPG", ("_disp", "_roughness"))
    for key, name, is_2ply, bore_sh, tint, pc, pr in (
        ("tp_2ply", "Mat_V21_TP_2PlyQuilted", True, False, (0.94, 0.91, 0.85, 1.0), p1_c, p1_r),
        ("tp_1ply", "Mat_V21_TP_1PlyDense", False, False, (0.87, 0.83, 0.77, 1.0), p3_c or p1_c, p3_r or p1_r),
        ("tp_1ply_cut", "Mat_V21_TP_1PlyCutaway", False, True, (0.87, 0.83, 0.77, 1.0), p3_c or p1_c, p3_r or p1_r),
    ):
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, bsdf, tc, mp, sep_uv, wv, ns = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeTexWave", "ShaderNodeTexNoise"))
        mp.inputs["Scale"].default_value = (13.5, 13.5, 13.5) if is_2ply else (24.0, 24.0, 24.0)
        for s_o, d_i in ((tc.outputs["Object"], mp.inputs["Vector"]), (tc.outputs["UV"], sep_uv.inputs["Vector"]), (tc.outputs["UV"], wv.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"])): nt.links.new(s_o, d_i)
        wv.wave_type, wv.bands_direction = "BANDS", "X"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = (34.0 if is_2ply else 6.0), (0.42 if is_2ply else 0.30)
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = (138.0 if is_2ply else 480.0), (8.0 if is_2ply else 9.0)
        cap_m = _mr(nt, sep_uv.outputs["Y"], 0.70, 0.84, 0.0, 1.0); side_m = _math(nt, "SUBTRACT", 1.0, cap_m, True)
        rings = _mr(nt, wv.outputs["Fac"], 0.16, 0.84, 0.0, 1.0); cap_eff = _math(nt, "MULTIPLY", cap_m, _mr(nt, sep_uv.outputs["X"], 0.76, 0.96, 1.0, 0.14), True)
        base = _mix_rgba(nt, 1.0, _box_tex(nt, mp.outputs["Vector"], pc, False), tint, "MULTIPLY") if pc else tint
        if not is_2ply:
            ao = n("ShaderNodeAmbientOcclusion"); ao.only_local, ao.inputs["Distance"].default_value = False, 0.018
            base = _mix_rgba(nt, 1.0, base, _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.72 if bore_sh else 0.62, 1.0), "MULTIPLY")
        col_c = _mix_rgba(nt, _math(nt, "MULTIPLY", cap_eff, 0.34 if is_2ply else 0.60, True), base, _mix_rgba(nt, rings, base, (0.58, 0.54, 0.48, 1.0) if is_2ply else (0.44, 0.39, 0.33, 1.0), "MULTIPLY"))
        nor = _bump(nt, ns.outputs["Fac"], 0.18 if is_2ply else 0.38, 0.00055 if is_2ply else 0.00032)
        if pr: nor = _bump(nt, _box_tex(nt, mp.outputs["Vector"], pr, True), 0.18 if is_2ply else 0.24, 0.00065 if is_2ply else 0.00045, nor)
        if is_2ply:
            mpq, vor = n("ShaderNodeMapping"), n("ShaderNodeTexVoronoi"); mpq.inputs["Rotation"].default_value, mpq.inputs["Scale"].default_value = (0.0, 0.0, 0.7854), (2.53, 1.575, 1.0)
            vor.feature, vor.inputs["Scale"].default_value, vor.inputs["Randomness"].default_value = "DISTANCE_TO_EDGE", 8.0, 0.025
            nt.links.new(tc.outputs["UV"], mpq.inputs["Vector"]); nt.links.new(mpq.outputs["Vector"], vor.inputs["Vector"])
            col_c = _mix_rgba(nt, _math(nt, "MULTIPLY", _mr(nt, vor.outputs["Distance"], 0.0, 0.12, 0.28, 0.0), side_m, True), col_c, (0.76, 0.71, 0.63, 1.0))
            nor = _bump(nt, _math(nt, "MULTIPLY", _mr(nt, vor.outputs["Distance"], 0.0, 0.14, 0.0, 1.0), side_m, True), 0.34, 0.00055, nor)
        else:
            perf, crp = n("ShaderNodeTexWave"), n("ShaderNodeTexWave")
            perf.wave_type, perf.bands_direction, perf.inputs["Scale"].default_value, perf.inputs["Distortion"].default_value = "BANDS", "X", 3.0, 0.02
            crp.wave_type, crp.bands_direction, crp.inputs["Scale"].default_value, crp.inputs["Distortion"].default_value, crp.inputs["Detail"].default_value = "BANDS", "Y", 64.0, 3.2, 6.0
            nt.links.new(tc.outputs["UV"], perf.inputs["Vector"]); nt.links.new(tc.outputs["UV"], crp.inputs["Vector"])
            nor = _bump(nt, _math(nt, "MULTIPLY", _mr(nt, perf.outputs["Fac"], 0.94, 0.995, 0.0, 1.0), side_m, True), 0.24, 0.00055, nor)
            nor = _bump(nt, _math(nt, "MULTIPLY", crp.outputs["Fac"], side_m, True), 0.28, 0.00028, nor)
            if not bore_sh:
                lap_m = _math(nt, "MULTIPLY", _mr(nt, _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep_uv.outputs["X"], 0.25)), 0.0, 0.012, 1.0, 0.0), side_m, True)
                col_c = _mix_rgba(nt, _math(nt, "MULTIPLY", lap_m, 0.58, True), col_c, (0.44, 0.39, 0.33, 1.0)); nor = _bump(nt, lap_m, 0.72, 0.0016, nor, inv=True)
                col_c = _mix_rgba(nt, 1.0, col_c, _mr(nt, n("ShaderNodeObjectInfo").outputs["Random"], 0.0, 1.0, 0.88, 1.05), "MULTIPLY")
        nor = _bump(nt, _math(nt, "MULTIPLY", rings, cap_eff, True), 0.28 if is_2ply else (0.36 if bore_sh else 0.40), 0.0012, nor)
        if bore_sh:
            sep_o = n("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep_o.inputs["Vector"])
            bm_yz = _math(nt, "MULTIPLY", _mr(nt, sep_o.outputs["Y"], 0.0006, 0.0042, 0.0, 1.0), _mr(nt, _math(nt, "ABSOLUTE", sep_o.outputs["Z"]), 0.0205, 0.0135, 0.0, 1.0), True)
            bore_m = _math(nt, "MULTIPLY", bm_yz, _mr(nt, sep_uv.outputs["Y"], 0.902, 0.916, 0.0, 1.0), True)
            col_c = _mix_rgba(nt, bore_m, col_c, _mix_rgba(nt, ns.outputs["Fac"], (0.58, 0.53, 0.46, 1.0), (0.72, 0.67, 0.60, 1.0)))
            nor = _bump(nt, _math(nt, "MULTIPLY", ns.outputs["Fac"], bore_m, True), 0.48, 0.0012, nor); bsdf.inputs["Roughness"].default_value = 0.89
        else: bsdf.inputs["Roughness"].default_value = 0.87 if is_2ply else 0.85
        nt.links.new(col_c, bsdf.inputs["Base Color"]); nt.links.new(nor, bsdf.inputs["Normal"])
        for k, v in (("Specular IOR Level", 0.14), ("Subsurface Weight", 0.28 if is_2ply else 0.14), ("Subsurface Scale", 0.005), ("Sheen Weight", 0.60 if is_2ply else 0.32)):
            if k in bsdf.inputs: bsdf.inputs[k].default_value = v
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); mats[key] = mat
    for key, name, c_ml, c_dk, rg, bs in (("core", "Mat_V21_TP_CardboardCore", (0.52, 0.43, 0.32, 1.0), (0.39, 0.31, 0.22, 1.0), 0.86, 0.20), ("core_breach", "Mat_V21_TP_CoreBreach", (0.34, 0.26, 0.18, 1.0), (0.22, 0.16, 0.10, 1.0), 0.93, 0.42)):
        mk = bpy.data.materials.new(name); mk.use_nodes = True; knt = mk.node_tree; knt.nodes.clear()
        ko, kb, kt, km, kn, sep_k = (knt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeSeparateXYZ"))
        km.inputs["Scale"].default_value, kn.inputs["Scale"].default_value, kn.inputs["Detail"].default_value = (8.0, 8.0, 8.0), 190.0, 8.0
        for s_o, d_i in ((kt.outputs["Object"], km.inputs["Vector"]), (kt.outputs["Object"], kn.inputs["Vector"]), (kt.outputs["Object"], sep_k.inputs["Vector"])): knt.links.new(s_o, d_i)
        k_tex = _mix_rgba(knt, 1.0, _box_tex(knt, km.outputs["Vector"], p3_c, False), c_ml, "MULTIPLY") if p3_c else c_ml
        k_col = _mix_rgba(knt, _mr(knt, kn.outputs["Fac"], 0.25, 0.78, 0.15, 0.42), k_tex, c_dk)
        knor = _bump(knt, kn.outputs["Fac"], bs, 0.0008); knor = _bump(knt, _box_tex(knt, km.outputs["Vector"], p3_r, True), 0.20, 0.0007, knor) if p3_r else knor
        if key == "core":
            u_hel = _math(knt, "ADD", _math(knt, "MULTIPLY", sep_k.outputs["Z"], 24.0), _math(knt, "DIVIDE", _math(knt, "ARCTAN2", sep_k.outputs["Y"], sep_k.outputs["X"]), 2.0 * math.pi))
            seam = _mr(knt, _math(knt, "ABSOLUTE", _math(knt, "SUBTRACT", _math(knt, "FRACT", u_hel), 0.5)), 0.465, 0.498, 0.0, 1.0)
            k_col = _mix_rgba(knt, _math(knt, "MULTIPLY", seam, 0.52, True), k_col, (0.31, 0.24, 0.17, 1.0)); knor = _bump(knt, seam, 0.24, 0.0006, knor, inv=True)
        knt.links.new(k_col, kb.inputs["Base Color"]); kb.inputs["Roughness"].default_value = rg
        if "Specular IOR Level" in kb.inputs: kb.inputs["Specular IOR Level"].default_value = 0.12
        knt.links.new(knor, kb.inputs["Normal"]); knt.links.new(kb.outputs["BSDF"], ko.inputs["Surface"]); mats[key] = mk
    for key, name, c_hi, c_lo, rg, sss, em, bs, ao_min in (
        ("pulp_plug", "Mat_V21_TP_PulpPlug", (0.86, 0.82, 0.75, 1.0), (0.58, 0.52, 0.43, 1.0), 0.89, 0.18, 0.0, 0.62, 0.50),
        ("cavity", "Mat_V21_TP_CavityDark", (0.48, 0.43, 0.36, 1.0), (0.33, 0.28, 0.22, 1.0), 0.92, 0.14, 0.0, 0.48, 0.50),
        ("shred", "Mat_V21_TP_ShredRibbon", (0.91, 0.88, 0.82, 1.0), (0.50, 0.46, 0.41, 1.0), 0.86, 0.14, 0.0, 0.32, 0.45),
        ("cut_shred", "Mat_V21_TP_CutawayShred", (0.68, 0.64, 0.58, 1.0), (0.58, 0.54, 0.48, 1.0), 0.95, 0.04, 0.0, 0.42, 0.55),
        ("lint", "Mat_V21_TP_LintFleck", (0.95, 0.93, 0.88, 1.0), (0.88, 0.84, 0.78, 1.0), 0.84, 0.30, 0.02, 0.26, 0.0),
    ):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        o, b, t, ns = (nt.nodes.new(x) for x in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise"))
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = (210.0 if key in ("pulp_plug", "cavity") else 160.0), 9.0; nt.links.new(t.outputs["Object"], ns.inputs["Vector"])
        col_s, h_s = _mix_rgba(nt, ns.outputs["Fac"], c_lo, c_hi), ns.outputs["Fac"]
        if key == "pulp_plug":
            mp_p, wv_p = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexWave")
            mp_p.inputs["Scale"].default_value = (36.0, 36.0, 36.0); wv_p.wave_type, wv_p.bands_direction = "BANDS", "X"
            wv_p.inputs["Scale"].default_value, wv_p.inputs["Distortion"].default_value, wv_p.inputs["Detail"].default_value, wv_p.inputs["Detail Scale"].default_value = 9.0, 2.4, 4.0, 0.6
            nt.links.new(t.outputs["Object"], mp_p.inputs["Vector"]); nt.links.new(mp_p.outputs["Vector"], wv_p.inputs["Vector"])
            folds = _mr(nt, wv_p.outputs["Fac"], 0.14, 0.86, 0.0, 1.0)
            col_s = _mix_rgba(nt, _math(nt, "MULTIPLY", folds, 0.68, True), col_s, c_lo)
            h_s = _math(nt, "ADD", _math(nt, "MULTIPLY", ns.outputs["Fac"], 0.32), _math(nt, "MULTIPLY", folds, 0.68), True)
        if ao_min > 0.0:
            ao_p = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao_p.only_local, ao_p.inputs["Distance"].default_value = (key not in ("cut_shred", "shred")), 0.014
            col_s = _mix_rgba(nt, 1.0, col_s, _mr(nt, ao_p.outputs["AO"], 0.0, 1.0, ao_min, 1.0), "MULTIPLY")
        nt.links.new(col_s, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rg
        for k, v in (("Specular IOR Level", 0.03 if key == "cut_shred" else 0.12), ("Subsurface Weight", sss), ("Sheen Weight", 0.55 if key in ("lint", "pulp_plug") else (0.28 if key == "shred" else (0.15 if key == "cut_shred" else 0.35)))):
            if k in b.inputs: b.inputs[k].default_value = v
        if em > 0.0 and "Emission Color" in b.inputs: b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = c_hi, em
        nor_m = _bump(nt, h_s, bs, 0.0012 if key == "pulp_plug" else 0.0011); nt.links.new(nor_m, b.inputs["Normal"])
        if key == "shred":
            tl, mxs = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader"); tl.inputs["Color"].default_value, mxs.inputs["Fac"].default_value = (0.88, 0.84, 0.78, 1.0), 0.03
            nt.links.new(nor_m, tl.inputs["Normal"]); nt.links.new(b.outputs["BSDF"], mxs.inputs[1]); nt.links.new(tl.outputs["BSDF"], mxs.inputs[2]); nt.links.new(mxs.outputs["Shader"], o.inputs["Surface"])
        else: nt.links.new(b.outputs["BSDF"], o.inputs["Surface"])
        mats[key] = m

    # Feathered translucent cellulose dust puff: abs(dot(N,I))^2.0 * domain-warped noise, alpha <= 0.06 + shadow_bypass
    md = bpy.data.materials.new("Mat_V21_CelluloseDustPuff"); md.use_nodes = True; dnt = md.node_tree; dnt.nodes.clear(); dn = dnt.nodes.new
    do, dtc, dnw, dsc, dwarp, dns, dgeo, ddot = (dn(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeNewGeometry", "ShaderNodeVectorMath"))
    dnw.inputs["Scale"].default_value, dnw.inputs["Detail"].default_value, dsc.operation, dsc.inputs["Scale"].default_value, dwarp.operation = 18.0, 4.0, "SCALE", 0.009, "ADD"
    for s_o, d_i in ((dtc.outputs["Object"], dnw.inputs["Vector"]), (dnw.outputs["Color"], dsc.inputs[0]), (dtc.outputs["Object"], dwarp.inputs[0]), (dsc.outputs["Vector"], dwarp.inputs[1]), (dwarp.outputs["Vector"], dns.inputs["Vector"])): dnt.links.new(s_o, d_i)
    dns.inputs["Scale"].default_value, dns.inputs["Detail"].default_value, dns.inputs["Roughness"].default_value, ddot.operation = 44.0, 7.0, 0.65, "DOT_PRODUCT"
    dnt.links.new(dgeo.outputs["Normal"], ddot.inputs[0]); dnt.links.new(dgeo.outputs["Incoming"], ddot.inputs[1])
    core_f = _math(dnt, "POWER", _math(dnt, "MAXIMUM", _math(dnt, "ABSOLUTE", ddot.outputs["Value"], True), 1e-4), 2.0, True)
    alf = _math(dnt, "MULTIPLY", _math(dnt, "MULTIPLY", core_f, _mr(dnt, dns.outputs["Fac"], 0.30, 0.78, 0.0, 1.0), True), 0.06, True)
    dbsdf, dtr, dmx, dlp, dsh = (dn(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    dbsdf.inputs["Base Color"].default_value, dbsdf.inputs["Roughness"].default_value = (0.95, 0.93, 0.89, 1.0), 0.95
    if "Specular IOR Level" in dbsdf.inputs: dbsdf.inputs["Specular IOR Level"].default_value = 0.02
    dnt.links.new(alf, dmx.inputs["Fac"]); dnt.links.new(dtr.outputs["BSDF"], dmx.inputs[1]); dnt.links.new(dbsdf.outputs["BSDF"], dmx.inputs[2])
    dnt.links.new(dlp.outputs["Is Shadow Ray"], dsh.inputs["Fac"]); dnt.links.new(dmx.outputs["Shader"], dsh.inputs[1]); dnt.links.new(dtr.outputs["BSDF"], dsh.inputs[2]); dnt.links.new(dsh.outputs["Shader"], do.inputs["Surface"])
    mats["dust_puff"] = md; return mats

def build_single_shred_burst(col: Any, root: Any, mats: dict[str, Any]) -> tuple[list[bpy.types.Object], bpy.types.Object]:
    """20 ragged strips + 72 torn 1-ply flakes (r0>=0.018, coax-clear 241..335, tapered conical rewind 0..0.140m) + compact Y+14mm dust puff."""
    rng, pieces, t_frz = random.Random(21092), [], (260.0 - 168.0) / _FPS
    frs = sorted(set(list(range(170, 200, 2)) + list(range(200, 236, 6)) + [236, 240, 241, 260, 285, 315, 335, 336, 342, 358, 374] + list(range(376, 416, 2)) + [415]))
    for k in range(92):
        is_strip = k < 20
        if is_strip:
            ob = _make_ragged_strip(f"Hero_V21_SingleBurstStrip_{k:02d}", rng.uniform(0.017, 0.036), rng.uniform(0.0024, 0.0064), rng.uniform(0.0024, 0.0058), rng.uniform(1.0, 2.5) * (1.0 if k % 2 == 0 else -1.0), 11, 21100 + k, mats["shred"], col, root, shadow=True, blur=True)
            ang, r0, vx, vr, s_cone = (2.0 * math.pi * k / 20.0) + rng.uniform(-0.18, 0.18), rng.uniform(0.018, 0.025), rng.uniform(0.30, 0.88), rng.uniform(0.30, 0.64), (k + rng.uniform(0.02, 0.80)) / 20.0
        else:
            fi = k - 20
            ob = make_torn_flake(f"Hero_V21_SingleBurstFlake_{fi:02d}", rng.uniform(0.0024, 0.0058), rng.uniform(0.0016, 0.0044), rng.uniform(0.0005, 0.0014), 21200 + fi, mats["shred"], col, root, shadow=True, blur=True)
            ang, r0, vx, vr, s_cone = (2.0 * math.pi * fi / 72.0) + rng.uniform(-0.26, 0.26), rng.uniform(0.018, 0.026), rng.uniform(0.18, 1.12), rng.uniform(0.22, 0.76), (fi + rng.uniform(0.02, 0.85)) / 72.0
        if abs(math.atan2(math.sin(ang - math.pi), math.cos(ang - math.pi))) < 0.32: ang += 0.34 if (k % 2 == 0) else -0.34
        sw, r_jit, spn = rng.uniform(3.8, 8.6) * (1.0 if k % 2 == 0 else -1.0), rng.uniform(0.55, 1.08), Vector((rng.uniform(-18, 18), rng.uniform(-18, 18), rng.uniform(-18, 18)))
        for fr in frs:
            ff = float(fr); t_eff = (ff - 168.0) / _FPS if ff <= 260.0 else (t_frz if ff <= 336.0 else (_lerp(t_frz, 0.52 * t_frz, _smooth(336.0, 374.0, ff)) if ff <= 374.0 else 0.52 * t_frz * (1.0 - _smooth(374.0, 412.0, ff))))
            drag, w_rw, rp = (1.0 - math.exp(-7.2 * max(0.0, t_eff))) / 7.2, _smooth(368.0, 382.0, ff), Vector(C.single_roll_pos(ff))
            bx_o, ang_b = vx * drag, ang + sw * drag * 0.48
            by_o, bz_o = r0 * math.cos(ang) + vr * drag * math.cos(ang_b), r0 * math.sin(ang) + vr * drag * math.sin(ang_b) - 0.032 * drag * drag
            u_suck = _clamp((ff - 382.0) / 24.0, 0.0, 1.0); l_cone = 0.255 * (1.0 - (u_suck ** 1.35))
            dx_cone = l_cone * (max(0.0, s_cone) ** 1.15); u_c = _clamp(dx_cone / 0.140, 0.0, 1.25)
            r_cone, ang_rw = (0.005 + 0.040 * (u_c ** 1.15)) * r_jit, ang + sw * (0.48 * drag + 2.10 * (1.0 - _clamp(u_c, 0.0, 1.0)) * _smooth(382.0, 406.0, ff))
            dx_o, py, pz = _lerp(0.002 + bx_o, dx_cone, w_rw), rp.y + _lerp(by_o, r_cone * math.cos(ang_rw), w_rw), rp.z + _lerp(bz_o, r_cone * math.sin(ang_rw), w_rw)
            w_coax = _smooth(236.0, 241.0, ff) * (1.0 - _smooth(335.0, 342.0, ff))
            if w_coax > 0.0:
                r_cur, r_min = math.hypot(py, pz), (0.044 if is_strip else 0.036)
                if r_cur < r_min:
                    r_t = _lerp(r_cur, r_min, w_coax); ca_c, sa_c = ((py / r_cur, pz / r_cur) if r_cur > 1e-5 else (math.cos(ang), math.sin(ang))); py, pz = r_t * ca_c, r_t * sa_c
            sc = _smooth(169.0, 172.0, ff) * (1.0 - _smooth(402.0, 408.0, ff))
            kf(ob, fr, location=Vector((rp.x + _ROLL_RAD + dx_o, py, pz)), rotation_euler=Euler((spn.x * drag, spn.y * drag, spn.z * drag), "XYZ"), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(170, 240), (366, 415)], total_frames=_TF); pieces.append(ob)
    bm_d = bmesh.new()
    for sx, rx, ry, rz, ph in ((0.004, 0.014, 0.018, 0.018, 0.3), (0.016, 0.018, 0.018, 0.018, 2.2)):
        for v in bmesh.ops.create_uvsphere(bm_d, u_segments=26, v_segments=16, radius=1.0)["verts"]:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); th = math.atan2(uz, uy)
            bm_m = 1.0 + 0.14 * math.sin(3.0 * th + 2.4 * ux + ph) + 0.08 * math.cos(5.0 * th - 3.1 * ux)
            v.co = Vector((sx + rx * ux * bm_m, ry * uy * bm_m, rz * uz * bm_m))
    for f in bm_d.faces: f.smooth = True
    puff = finish_mesh("Hero_V21_CelluloseDustPuff", bm_d, [mats["dust_puff"]], col, root, weld=False, split_sharp=False)
    puff.visible_shadow = puff.visible_glossy = puff.visible_transmission = False; set_blur(puff, True)
    for nd in mats["dust_puff"].node_tree.nodes:
        if nd.type == "TEX_COORD": nd.object = puff
    for fr in sorted(set([169, 170, 172, 176, 184, 200, 230, 240, 336, 360, 374, 384, 394, 404, 410])):
        ff = float(fr); t_eff = (ff - 168.0) / _FPS if ff <= 260.0 else (t_frz if ff <= 336.0 else (_lerp(t_frz, 0.52 * t_frz, _smooth(336.0, 374.0, ff)) if ff <= 374.0 else 0.52 * t_frz * (1.0 - _smooth(374.0, 408.0, ff))))
        drag, rp = (1.0 - math.exp(-7.2 * max(0.0, t_eff))) / 7.2, Vector(C.single_roll_pos(ff))
        sc = (0.35 + 0.65 * min(1.0, drag / 0.085)) * _smooth(169.0, 172.0, ff) * (1.0 - _smooth(398.0, 410.0, ff))
        kf(puff, fr, location=Vector((rp.x + _ROLL_RAD + 0.002 + 0.08 * drag, rp.y + 0.014, rp.z)), scale=Vector((sc * 1.05, sc, sc)))
    SA.set_fcurve_interp(puff, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(puff, [(169, 240), (366, 410)], total_frames=_TF); return pieces, puff

def build_core_intact_plug(name: str, sx: float, f_hide: int, mat: Any, col: Any, parent: Any, r_hole: float = 0.0128) -> bpy.types.Object:
    """Flush vertical-column cylindrical kraft plug (nz==0.000) sealing pre-cut bore until CONSTANT hide on breach."""
    bm, nh, r_co, r_ci = bmesh.new(), 12, _CORE_RAD - 0.00018, _CORE_IN; uv_l = bm.loops.layers.uv.verify()
    def _af(vs: tuple[Any, ...], sm: bool = True) -> None:
        f = bm.faces.new(vs); f.smooth = sm
        for lp in f.loops: lp[uv_l].uv = (0.05, 0.15)
    def _patch(r: float, out: bool) -> tuple[Any, Any]:
        rev, bo, to = (out ^ (sx > 0.0)), [], []
        for k in range(nh):
            th = -0.5 * math.pi + 0.5 * math.pi * (k / float(nh))
            yv, zv = (0.0 if k == 0 else r_hole * math.cos(th)), (-r_hole if k == 0 else r_hole * math.sin(th))
            xv = sx * math.sqrt(max(1e-9, r * r - yv * yv)); bo.append(bm.verts.new((xv, yv, zv))); to.append(bm.verts.new((xv, yv, -zv)))
        vm = bm.verts.new((sx * math.sqrt(max(1e-9, r * r - r_hole * r_hole)), r_hole, 0.0))
        for k in range(nh - 1): _af(tuple(reversed((bo[k], bo[k + 1], to[k + 1], to[k]))) if rev else (bo[k], bo[k + 1], to[k + 1], to[k]))
        _af(tuple(reversed((bo[-1], vm, to[-1]))) if rev else (bo[-1], vm, to[-1])); return bo[0], to[0]
    bo_o, to_o = _patch(r_co, True); bo_i, to_i = _patch(r_ci, False)
    vs_y0 = (bo_o, to_o, to_i, bo_i); _af(vs_y0 if sx > 0.0 else tuple(reversed(vs_y0)), sm=False)
    o = finish_mesh(name, bm, [mat], col, parent, weld=False, recalc=False, split_sharp=True); o.visible_shadow = True; set_blur(o, False)
    SA.keyframe_visibility(o, [(876, f_hide - 1)] if f_hide > 876 else [], total_frames=_TF); return o

def build_core_breach(name: str, ri: int, sx: float, f_show: int, mat: Any, col: Any, parent: Any) -> bpy.types.Object:
    """3-4 sparse, asymmetric, thin (0.25-0.32mm), flat-shaded jagged ripped kraft flaps separated by open V-notches."""
    bm, rng, rh, r_base = bmesh.new(), random.Random(21700 + ri * 7 + (1 if sx > 0.0 else 0)), 0.0128, (_CORE_IN if sx < 0.0 else _CORE_RAD - 0.00018)
    n_t = rng.randint(3, 4); w_f = [rng.uniform(0.11, 0.21) for _ in range(n_t)]
    g_f = [rng.uniform(0.03, 0.08)] + [rng.uniform(0.07, 0.17) for _ in range(n_t - 1)] + [rng.uniform(0.03, 0.08)]
    sc_u, cur, spans = 0.92 / (sum(w_f) + sum(g_f)), 0.04, []
    for k in range(n_t): cur += g_f[k] * sc_u; u0 = cur; cur += w_f[k] * sc_u; spans.append((u0, cur))
    lens = [rng.uniform(0.0012, 0.0020), rng.uniform(0.0032, 0.0048), rng.uniform(0.0056, 0.0075)] if n_t == 3 else [rng.uniform(0.0012, 0.0019), rng.uniform(0.0025, 0.0039), rng.uniform(0.0048, 0.0062), rng.uniform(0.0058, 0.0075)]
    rng.shuffle(lens)
    def _pf(vs: tuple[Any, ...]) -> None:
        try: bm.faces.new(vs).smooth = False
        except ValueError: pass
    for (u0, u1), fl_max in zip(spans, lens):
        um, taper, thk, dr_tab = _lerp(u0, u1, rng.uniform(0.24, 0.76)), rng.uniform(0.28, 0.60), rng.uniform(0.00025, 0.00032), rng.uniform(-0.0009, 0.0013)
        jags, go, gi = [rng.uniform(0.48, 0.84), rng.uniform(0.88, 1.12), rng.uniform(0.62, 1.08), rng.uniform(0.38, 0.76)], [], []
        for s in (0.0, 0.46, 1.0):
            ro, ri_r = [], []
            for iu in range(4):
                ua = _lerp(u0 + (u1 - u0) * (iu / 3.0), um, taper * s); th = -0.5 * math.pi + math.pi * ua
                dx, rr = fl_max * jags[iu] * (s ** 1.08), _clamp(rh + dr_tab * s + 0.00035 * s * (jags[iu] - 0.8), 0.0119, _CORE_IN - 0.0005 if sx < 0.0 else 0.0144)
                r_i = rr - thk; yo, zo, yi, zi = rr * math.cos(th), rr * math.sin(th), r_i * math.cos(th), r_i * math.sin(th)
                xr = sx * math.sqrt(max(1e-6, r_base * r_base - (rh * math.cos(th)) ** 2)) + dx
                xo = max(xr, -math.sqrt(max(1e-6, r_base * r_base - yo * yo))) if sx < 0.0 else xr
                ro.append(bm.verts.new((xo, yo, zo))); ri_r.append(bm.verts.new((xo, yi, zi)))
            go.append(ro); gi.append(ri_r)
        for is_ in range(2):
            for iu in range(3): _pf((go[is_][iu], go[is_][iu + 1], go[is_ + 1][iu + 1], go[is_ + 1][iu])); _pf((gi[is_][iu], gi[is_ + 1][iu], gi[is_ + 1][iu + 1], gi[is_][iu + 1]))
            _pf((go[is_][0], gi[is_][0], gi[is_ + 1][0], go[is_ + 1][0])); _pf((go[is_][3], go[is_ + 1][3], gi[is_ + 1][3], gi[is_][3]))
        for iu in range(3): _pf((go[2][iu], go[2][iu + 1], gi[2][iu + 1], gi[2][iu])); _pf((go[0][iu], gi[0][iu], gi[0][iu + 1], go[0][iu + 1]))
    o = finish_mesh(name, bm, [mat], col, parent, weld=False, recalc=True, split_sharp=False); o.visible_shadow = True; set_blur(o, False)
    SA.keyframe_visibility(o, [(max(876, f_show), 1104)], total_frames=_TF); return o

def build_cutaway_shreds(col: Any, stack_root: Any, mats: dict[str, Any], breach_events: list[tuple[int, float]]) -> list[bpy.types.Object]:
    """Crisp matte wood-pulp wake chips (blur=False, 9..10/breach) strictly in open wake behind bullet (f1<=1038)."""
    rng_s, shreds, idx = random.Random(21876), [], 0
    for f0, x_loc in breach_events:
        if f0 > 1014: continue
        for _ in range(rng_s.randint(9, 10)):
            f_start = min(1016, f0 + rng_s.randint(0, 1)); f1 = min(1038, f_start + rng_s.randint(20, 30))
            if f1 <= f_start + 3: continue
            rx_f = rng_s.uniform(0.0014, 0.0024)
            sh_o = make_torn_flake(f"Hero_V21_CutawayShred_{idx:03d}", rx_f, rx_f * rng_s.uniform(0.42, 0.72), rng_s.uniform(0.00022, 0.00052), 21900 + idx, mats["cut_shred"], col, stack_root, shadow=True, blur=False); idx += 1
            r_sp, th_r, x_off = rng_s.uniform(0.0070, 0.0165), rng_s.uniform(-0.48 * math.pi, 0.48 * math.pi), rng_s.uniform(0.004, 0.022)
            p0 = Vector((_clamp(x_loc + x_off, float(C.STACK_X0) + 0.006, float(C.STACK_X1) - 0.012), rng_s.uniform(-0.008, 0.003), _clamp(r_sp * math.sin(th_r), -0.022, 0.022)))
            vel, spn = Vector((rng_s.uniform(-0.065, 0.045), rng_s.uniform(-0.032, 0.004), rng_s.uniform(-0.13, 0.13))), Vector((rng_s.uniform(-18, 18), rng_s.uniform(-18, 18), rng_s.uniform(-18, 18)))
            for fr in sorted(set(list(range(f_start, f1 + 1, 2)) + [f_start + 1, f1])):
                t, u = (fr - f_start) / _FPS, _clamp((fr - f_start) / float(max(1, f1 - f_start)), 0.0, 1.0)
                dr, sc = (1.0 - math.exp(-5.4 * t)) / 5.4, (0.48 + 0.52 * _smooth(0.0, 0.14, u)) * (1.0 - _smooth(0.72, 1.0, u))
                bx_e = C.bullet_x(float(fr)) - C.stack_kick_x(float(fr))
                pos = p0 + vel * dr + Vector((0.0, 0.0, -0.14 * t * t)); pos.x, pos.y, pos.z = min(pos.x, bx_e - 0.006), _clamp(pos.y, -0.020, 0.006), _clamp(pos.z, -0.034, 0.034)
                if abs(pos.x - (bx_e - 0.011)) < 0.015 and math.hypot(pos.y, pos.z) < 0.0148:
                    rc = max(1e-4, math.hypot(pos.y, pos.z)); pos.y, pos.z = _clamp(pos.y * (0.0152 / rc), -0.020, 0.006), _clamp(pos.z * (0.0152 / rc), -0.034, 0.034)
                kf(sh_o, fr, location=pos, rotation_euler=Euler((spn.x * t + th_r, spn.y * t, spn.z * t), "XYZ"), scale=Vector((sc, sc, sc)))
            SA.set_fcurve_interp(sh_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sh_o, [(f_start, f1)], total_frames=_TF); shreds.append(sh_o)
    return shreds

def build_pulp_plug(col: Any, stack_root: Any, mats: dict[str, Any]) -> bpy.types.Object:
    """Deeply folded & crinkled layered tissue-sheet wad seated 0.0mm flush onto mushroomed bullet nose (6-8 layered folds)."""
    bm, n_seg, rings = bmesh.new(), 48, []
    prof = ((-0.0022, 0.0056, 0.08), (-0.0014, 0.0102, 0.11), (-0.0006, 0.0118, 0.14), (0.0002, 0.0104, 0.12), (0.0010, 0.0120, 0.14),
            (0.0018, 0.0102, 0.12), (0.0026, 0.0114, 0.13), (0.0034, 0.0090, 0.10), (0.0040, 0.0072, 0.09), (0.0045, 0.0040, 0.08))
    for k, (xp, rp, w_a) in enumerate(prof):
        rings.append([bm.verts.new((xp + 0.00055 * math.cos(6.0 * th + 1.1 * k) * (1.0 - abs(k - 4) / 7.0), rp * fold * math.cos(th), rp * fold * math.sin(th)))
                      for i in range(n_seg) for th in (2.0 * math.pi * i / float(n_seg),) for fold in (1.0 + w_a * (0.65 * math.sin(5.0 * th + 0.9 * k) + 0.45 * math.cos(9.0 * th - 0.7 * k)),)])
    for k in range(len(rings) - 1):
        for i in range(n_seg): bm.faces.new((rings[k][i], rings[k][(i + 1) % n_seg], rings[k + 1][(i + 1) % n_seg], rings[k + 1][i])).smooth = True
    vb, vf = bm.verts.new((-0.0016, 0.0, 0.0)), bm.verts.new((0.0047, 0.0, 0.0))
    for i in range(n_seg): bm.faces.new((vb, rings[0][(i + 1) % n_seg], rings[0][i])).smooth = bm.faces.new((vf, rings[-1][i], rings[-1][(i + 1) % n_seg])).smooth = True
    plug = finish_mesh("Hero_V21_PulpPlug", bm, [mats["pulp_plug"]], col, stack_root, weld=False, split_sharp=False); plug.visible_shadow = True; set_blur(plug, True)
    for fr in sorted(set(list(range(876, 1068, 2)) + [876, 885, 915, 942, 975, 1005, 1008, 1042, 1062, 1080, 1104])):
        ff = float(fr); gr, sq = 0.72 + 0.28 * _smooth(876.0, 1028.0, ff), 1.0 - 0.18 * _smooth(1018.0, 1046.0, ff); tp, ty = C.bullet_tilt_rad(ff)
        kf(plug, fr, location=Vector((min(C.bullet_x(ff) - 0.0038, float(C.BULLET_PEAK_X) - 0.0034) - C.stack_kick_x(ff), 0.0, 0.0)), rotation_euler=Euler((0.0, tp, ty), "XYZ"), scale=Vector((gr * sq, gr, gr)))
    SA.set_fcurve_interp(plug, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(plug, [(876, 1104)], total_frames=_TF); return plug
