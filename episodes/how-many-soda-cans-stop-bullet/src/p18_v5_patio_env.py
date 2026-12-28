"""p18_v5_patio_env.py — S3-18 V5 Patio Arch: Scored Concrete, Jittered Cedar Fences, Pergola, Cooler w/ Ice & FG Foliage (<=345L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_ROOT = _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p18_v5_soda_vfx as V5SD, studio_animation as SA  # noqa: E402
import studio_arch_kit as ARCH, studio_v5_hard_surface as V5HS  # noqa: E402


def _score_concrete_patio(pad: Any) -> bool:
    """Rebuild Env_P18_PatioPad with 8mm beveled V-groove concrete expansion joints + dirt AO."""
    if pad is None or pad.type != "MESH": return False
    xh, yh, z0, z1, gw, gd = 2.55, 2.35, -0.08, 0.0, 0.004, 0.0055
    xs = [-xh, -1.25 - gw, -1.25, -1.25 + gw, -gw, 0.0, gw, 1.25 - gw, 1.25, 1.25 + gw, xh]
    ys = [-yh, -1.15 - gw, -1.15, -1.15 + gw, -gw, 0.0, gw, 1.15 - gw, 1.15, 1.15 + gw, yh]
    gxi, gyi = {2, 5, 8}, {2, 5, 8}
    bm = bmesh.new()
    top = [[bm.verts.new((x, y, z1 - (gd if (ix in gxi or iy in gyi) else 0.0))) for ix, x in enumerate(xs)] for iy, y in enumerate(ys)]
    bot = [[bm.verts.new((x, y, z0)) for x in xs] for y in ys]
    nx, ny = len(xs) - 1, len(ys) - 1
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((top[iy][ix], top[iy][ix + 1], top[iy + 1][ix + 1], top[iy + 1][ix])).smooth = False
            bm.faces.new((bot[iy][ix + 1], bot[iy][ix], bot[iy + 1][ix], bot[iy + 1][ix + 1])).smooth = False
    for ix in range(nx):
        bm.faces.new((bot[0][ix], bot[0][ix + 1], top[0][ix + 1], top[0][ix]))
        bm.faces.new((top[ny][ix], top[ny][ix + 1], bot[ny][ix + 1], bot[ny][ix]))
    for iy in range(ny):
        bm.faces.new((top[iy][0], top[iy + 1][0], bot[iy + 1][0], bot[iy][0]))
        bm.faces.new((bot[iy][nx], bot[iy + 1][nx], top[iy + 1][nx], top[iy][nx]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    bm.to_mesh(pad.data); bm.free(); pad.data.update()
    if pad.data.materials and (mat := pad.data.materials[0]) and mat.use_nodes and (bs := next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)):
        nt = mat.node_tree
        if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = 0.78
        if nt.nodes.get("V5_ConcreteGrooveAO") is None:
            ao, mx = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeMix")
            ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = "V5_ConcreteGrooveAO", 8, True, 0.048
            mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
            bc = bs.inputs["Base Color"]
            if bc.is_linked: src = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src, mx.inputs[6])
            else: mx.inputs[6].default_value = tuple(bc.default_value)
            nt.links.new(V5SD._mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.42, 1.0), mx.inputs[7]); nt.links.new(mx.outputs[2], bc)
    return True


def _jitter_cedar_fences(fence_specs: tuple[tuple[str, tuple[float, float], tuple[float, float]], ...]) -> int:
    """Rebuild rear/left cedar fences with per-board ±1.4deg tilt + v5_board_rand attribute driving ±12% hue/value."""
    rebuilt = 0
    for idx_f, (nm, p0, p1) in enumerate(fence_specs):
        ob = bpy.data.objects.get(nm)
        if ob is None or ob.type != "MESH": continue
        bm, rng, h = bmesh.new(), random.Random(1880 + idx_f), 2.08
        v0, span = Vector((p0[0], p0[1], 0.0)), Vector((p1[0] - p0[0], p1[1] - p0[1], 0.0))
        length, tan = span.length, span.normalized(); nrm = Vector((-tan.y, tan.x, 0.0))
        rot_base = Matrix(((tan.x, nrm.x, 0.0, 0.0), (tan.y, nrm.y, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
        attr_f = bm.verts.layers.float.new("v5_board_rand")
        def _add(u0: float, u1: float, n0: float, n1: float, z0: float, z1: float, r_val: float, tilt: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
            c = v0 + tan * (0.5 * (u0 + u1)) + nrm * (0.5 * (n0 + n1)) + Vector((0.0, 0.0, 0.5 * (z0 + z1)))
            rm = rot_base @ Euler(tilt, "XYZ").to_matrix().to_4x4()
            vs = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ rm @ Matrix.Diagonal((abs(u1 - u0), abs(n1 - n0), abs(z1 - z0), 1.0)))["verts"]
            for v in vs: v[attr_f] = float(r_val)
        n_b, gap = max(1, int(length / 0.148)), 0.0035; bw = (length - gap * (n_b - 1)) / n_b
        for i in range(n_b):
            t_deg = (math.radians(rng.uniform(-1.4, 1.4)), math.radians(rng.uniform(-1.4, 1.4)), math.radians(rng.uniform(-0.9, 0.9)))
            _add(i * (bw + gap), i * (bw + gap) + bw, -0.011, 0.011, 0.0, h - 0.036 + rng.uniform(-0.006, 0.006), rng.random(), t_deg)
        _add(0.0, length, 0.011, 0.022, 0.0, h - 0.036, 0.35)
        for rz in (0.28, 1.04, h - 0.24): _add(0.0, length, 0.022, 0.062, rz - 0.042, rz + 0.042, 0.42)
        _add(-0.02, length + 0.02, -0.028, 0.076, h - 0.036, h + 0.010, 0.50)
        n_p = max(2, int(round(length / 1.80)) + 1)
        for i in range(n_p): pu = length * (i / (n_p - 1)); _add(pu - 0.052, pu + 0.052, 0.008, 0.108, 0.0, h + 0.045, 0.45)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0025, segments=1, affect="EDGES", clamp_overlap=True)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        bm.to_mesh(ob.data); bm.free(); ob.data.update(); rebuilt += 1
    if (mf := bpy.data.materials.get("Mat_P18_CedarFence")) is not None and mf.use_nodes and (bs := next((n for n in mf.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)):
        nt = mf.node_tree
        if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = 0.72
        if nt.nodes.get("V5_FenceBoardAttr") is None:
            at, hsv = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeHueSaturation")
            at.name, at.attribute_name, hsv.name = "V5_FenceBoardAttr", "v5_board_rand", "V5_FenceBoardHSV"
            nt.links.new(V5SD._mr(nt, at.outputs["Fac"], 0.0, 1.0, 0.486, 0.514, False), hsv.inputs["Hue"])
            nt.links.new(V5SD._mr(nt, at.outputs["Fac"], 0.0, 1.0, 0.90, 1.12, False), hsv.inputs["Saturation"])
            nt.links.new(V5SD._mr(nt, at.outputs["Fac"], 0.0, 1.0, 0.88, 1.12, False), hsv.inputs["Value"])
            bc = bs.inputs["Base Color"]
            if bc.is_linked: src = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src, hsv.inputs["Color"])
            else: hsv.inputs["Color"].default_value = tuple(bc.default_value)
            nt.links.new(hsv.outputs["Color"], bc)
    return rebuilt


def _make_fg_foliage_sprig(name: str, cam: Any, col: Any, m_lf: Any, leaves: tuple[tuple[float, float, float, float], ...], win: tuple[int, int], tf: int) -> Any:
    """Single-sided out-of-focus upper-left FG canopy bokeh sprig calibrated to Beat lens (|NDC X|=0.88..1.02)."""
    bm_f = bmesh.new()
    for cx, cy, sc, ang in leaves:
        rot = Euler((0.08, -0.12, ang), "XYZ").to_matrix().to_4x4()
        vs = [bm_f.verts.new(Vector((cx, cy, -0.46)) + (rot @ Vector((px * sc, py * sc, pz * sc)))) for px, py, pz in ((0.0, -0.55, 0.0), (-0.34, -0.06, 0.04), (0.0, 0.58, 0.01), (0.34, -0.06, 0.04))]
        bm_f.faces.new(vs).smooth = True
    bmesh.ops.recalc_face_normals(bm_f, faces=list(bm_f.faces)); bm_f.normal_update()
    me_f = bpy.data.meshes.new(f"Mesh_{name}"); me_f.materials.append(m_lf); bm_f.to_mesh(me_f); bm_f.free()
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    ob = bpy.data.objects.new(name, me_f); ob.parent, ob.matrix_parent_inverse = cam, Matrix.Identity(4)
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    col.objects.link(ob); SA.keyframe_visibility(ob, [win], total_frames=tf)
    return ob


def _build_pergola_cooler_and_fg_foliage(scene: Any, col: Any, env_root: Any, C: Any) -> dict[str, Any]:
    """Overhead slatted cedar pergola (posts grounded Z=0), beveled red cooler w/ IOR=1.31 ice & calibrated FG foliage bokeh."""
    m_ced = bpy.data.materials.get("Mat_P18_CedarFence") or ARCH._new_pbr("Mat_V5_PergolaCedar", (0.28, 0.17, 0.09, 1.0), 0.72, 0.0, 0.0, 0.72)
    bm_p = bmesh.new()
    for px in (-2.42, 2.42):
        for py in (-1.95, 2.25): ARCH._add_box(bm_p, (px, py, 1.26), (0.11, 0.11, 2.52))
        ARCH._add_box(bm_p, (px, 0.15, 2.48), (0.12, 4.60, 0.14))
    for py in (-1.95, 0.15, 2.25): ARCH._add_box(bm_p, (0.0, py, 2.52), (5.20, 0.10, 0.14))
    for i in range(15): ARCH._add_box(bm_p, (0.0, -1.90 + i * 0.295, 2.60), (5.00, 0.046, 0.095))
    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.004, segments=1, affect="EDGES", clamp_overlap=True)
    perg = ARCH._bm_obj("Env_V5_CedarPergola", bm_p, m_ced, col); perg.parent = env_root
    # Beveled red cooler with propped open white lid, stainless latches & faceted IOR=1.31 ice cubes (grounded Z=0)
    m_red = ARCH._new_pbr("Mat_V5_CoolerRed", (0.58, 0.018, 0.016, 1.0), rough=0.32, coat=0.38, diff_r=0.45)
    m_wht = ARCH._new_pbr("Mat_V5_CoolerWhite", (0.86, 0.85, 0.82, 1.0), rough=0.38, coat=0.20, diff_r=0.52)
    m_lat = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.new("Mat_V5_CoolerLatchSteel"), "steel", "RADIAL", "Z", bevel_r=0.0006, r_range=(0.14, 0.24), aniso=0.48)
    m_ice = bpy.data.materials.new("Mat_V5_CoolerIce"); m_ice.use_nodes = True; nti = m_ice.node_tree; nti.nodes.clear()
    oi, bsi, tri, lpi = (nti.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath"))
    bsi.inputs["Base Color"].default_value, bsi.inputs["Metallic"].default_value, bsi.inputs["Roughness"].default_value, bsi.inputs["IOR"].default_value = (0.95, 0.98, 1.0, 1.0), 0.0, 0.06, 1.31
    for k, v in (("Transmission Weight", 0.96), ("Subsurface Weight", 0.08), ("Specular IOR Level", 0.50), ("Coat Weight", 0.0)):
        if k in bsi.inputs: bsi.inputs[k].default_value = v
    nti.links.new(V5SD._mix_sh(nti, lpi.outputs["Is Shadow Ray"], bsi.outputs["BSDF"], tri.outputs["BSDF"]), oi.inputs["Surface"])
    bm_c = bmesh.new()
    for loc, sz, mi in (((0, 0, 0.020), (0.58, 0.36, 0.040), 1), ((0, -0.165, 0.205), (0.58, 0.032, 0.33), 0), ((0, 0.165, 0.205), (0.58, 0.032, 0.33), 0), ((-0.274, 0, 0.205), (0.032, 0.30, 0.33), 0), ((0.274, 0, 0.205), (0.032, 0.30, 0.33), 0), ((-0.295, 0, 0.27), (0.018, 0.12, 0.022), 1), ((0.295, 0, 0.27), (0.018, 0.12, 0.022), 1), ((-0.15, -0.184, 0.34), (0.034, 0.014, 0.048), 2), ((0.15, -0.184, 0.34), (0.034, 0.014, 0.048), 2)):
        prev = set(bm_c.faces); ARCH._add_box(bm_c, loc, sz)
        for f in bm_c.faces:
            if f not in prev: f.material_index = mi
    prev = set(bm_c.faces); ARCH._add_box(bm_c, (0.0, 0.035, 0.435), (0.60, 0.38, 0.055), rot=(math.radians(-24.0), 0.0, 0.0))
    for f in bm_c.faces:
        if f not in prev: f.material_index = 1
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.005, segments=2, affect="EDGES", clamp_overlap=True)
    rng_i = random.Random(1831)
    for _ in range(34):
        prev = set(bm_c.faces); s = rng_i.uniform(0.028, 0.048)
        ARCH._add_box(bm_c, (rng_i.uniform(-0.21, 0.21), rng_i.uniform(-0.11, 0.11), rng_i.uniform(0.28, 0.355)), (s, s * rng_i.uniform(0.8, 1.2), s * rng_i.uniform(0.7, 1.1)), rot=(rng_i.uniform(-0.6, 0.6), rng_i.uniform(-0.6, 0.6), rng_i.uniform(0, 3.14)))
        for f in bm_c.faces:
            if f not in prev: f.material_index = 3
    for f in bm_c.faces: f.smooth = True
    bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces)); bm_c.normal_update()
    me_c = bpy.data.meshes.new("Mesh_Prop_V5_PatioCooler")
    for m in (m_red, m_wht, m_lat, m_ice): me_c.materials.append(m)
    bm_c.to_mesh(me_c); bm_c.free()
    cooler = bpy.data.objects.new("Prop_V5_PatioCooler", me_c); cooler.parent = env_root
    cooler.location, cooler.rotation_euler = Vector((-1.32, 1.68, 0.0)), Euler((0.0, 0.0, math.radians(-26.0)), "XYZ"); col.objects.link(cooler)
    fg_names: list[str] = []
    if (cam := getattr(scene, "camera", None)) is not None:
        m_lf = bpy.data.materials.get("Mat_P18_LeafFallback") or ARCH._new_pbr("Mat_V5_FoliageBokeh", (0.06, 0.18, 0.03, 1.0), 0.48, 0.0, 0.0, 0.60)
        tf = int(C.TOTAL_FRAMES)
        l_1b = ((-0.182, 0.220, 0.044, 0.35), (-0.172, 0.155, 0.038, -0.25), (-0.188, 0.095, 0.042, 0.55), (-0.176, 0.030, 0.036, -0.40))
        l_6b = ((-0.075, 0.092, 0.020, 0.35), (-0.070, 0.064, 0.018, -0.25), (-0.077, 0.038, 0.019, 0.50), (-0.072, 0.014, 0.016, -0.35))
        fg_names.append(_make_fg_foliage_sprig("V5_P18_FG_Foliage1B", cam, col, m_lf, l_1b, C.BEATS["1B_TWELVE_CANS_LINEUP"], tf).name)
        fg_names.append(_make_fg_foliage_sprig("V5_P18_FG_Foliage6B", cam, col, m_lf, l_6b, C.BEATS["6B_DRENCHED_HERO_PAYOFF"], tf).name)
    return {"pergola": perg.name, "cooler": cooler.name, "fg_foliage": fg_names}


def upgrade_patio_env_v5(scene: Any, col: Any, env_root: Any, C: Any, tf: int) -> dict[str, Any]:
    """Rename bench stretcher rails, score concrete joints, jitter cedar fences, build pergola/cooler/FG foliage & V5 metals."""
    _ = tf
    renamed = 0
    for suf in ("L", "R", "F", "B"):
        if (ob := bpy.data.objects.get(f"Env_P18_BenchStretch{suf}")) is not None: ob.name = f"Env_P18_BenchRailStretch{suf}"; renamed += 1
    pad_ok = _score_concrete_patio(bpy.data.objects.get("Env_P18_PatioPad"))
    fences = _jitter_cedar_fences((("Env_P18_RearCedarFence", (-5.40, 3.65), (5.40, 3.65)), ("Env_P18_LeftCedarFence", (-3.45, -3.60), (-3.45, 3.67))))
    props = _build_pergola_cooler_and_fg_foliage(scene, col, env_root, C)
    sh_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("Env_P18_BenchPlank", "Env_P18_PatioCurb", "Env_P18_Planter"))]
    bev_n = ARCH.apply_shell_bevel_normal(sh_objs, radius=0.0025, samples=4)
    metals = 0
    for mnm, pr, tm, ax, rng, an in (("Mat_P18_GuideRailSteel", "steel", "UV_MAP", "Y", (0.16, 0.28), 0.52), ("Mat_P18_BenchHardware", "dlc_gunmetal", "UV_MAP", "Z", (0.24, 0.36), 0.42), ("Mat_P18_BulletCopper", "copper", "RADIAL", "Y", (0.10, 0.20), 0.54), ("Mat_P18_BulletGroove", "brass", "RADIAL", "Y", (0.24, 0.36), 0.44), ("Mat_P18_BulletLeadBase", "steel", "RADIAL", "Y", (0.36, 0.50), 0.32)):
        if (m := bpy.data.materials.get(mnm)) is not None:
            kw = {"f0_override": (0.12, 0.125, 0.135), "f82_override": (0.44, 0.46, 0.50)} if "LeadBase" in mnm else ({"f0_override": (0.34, 0.18, 0.055), "f82_override": (0.70, 0.54, 0.30)} if "Groove" in mnm else {})
            V5HS.upgrade_metal_pbr_v5(m, pr, tm, ax, bevel_r=0.0005, oil_coat=0.06, r_range=rng, aniso=an, **kw); metals += 1
    for mnm, dr in (("Mat_P18_PatioCurb", 0.76), ("Mat_P18_SunlitLawn", 0.84), ("Mat_P18_TreeBark", 0.82), ("Mat_P18_CedarBench", 0.62)):
        if (m := bpy.data.materials.get(mnm)) is not None and m.use_nodes and (bs := next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None and "Diffuse Roughness" in bs.inputs:
            bs.inputs["Diffuse Roughness"].default_value = dr
    return {"rails_renamed": renamed, "concrete_scored": pad_ok, "fences_jittered": fences, "shell_bevels": bev_n, "metals_v5": metals, **props}
