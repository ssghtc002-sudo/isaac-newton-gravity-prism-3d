"""v21_bath_props_caddy.py — S3-11 V21 Wall-Mounted TP Holder, Full-Width Ragged Empty Tube & Cantilever Caddy Rail (<= 240 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import studio_animation as SA  # noqa: E402
import v21_bath_env as ENV  # noqa: E402
import v21_tp_contract as C  # noqa: E402


def _solid_mat(name: str, rgba: tuple[float, float, float, float], rough: float, met: float = 0.0, coat: float = 0.0, em_str: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = coat
    if em_str > 0.0 and "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, float(em_str)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat


def _add_subtle_ao(mat: bpy.types.Material, fac: float = 0.35, dist: float = 0.08) -> None:
    """Multiply subtle Cycles Ambient Occlusion into a Principled BSDF Base Color (Blender 5.3 Mix RGBA slots 6/7->2)."""
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or not bsdf.inputs["Base Color"].is_linked: return
    prev = bsdf.inputs["Base Color"].links[0].from_socket
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = float(dist)
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.clamp_factor = "RGBA", "MULTIPLY", True
    mx.inputs[0].default_value = float(fac)
    nt.links.new(prev, mx.inputs[6]); nt.links.new(ao.outputs["Color"], mx.inputs[7]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])


def _make_bevel_box(name: str, dims: tuple[float, float, float], offset: tuple[float, float, float], mat: bpy.types.Material, col: Any, parent: Any, bevel: float = 0.0012, plank_uv: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat)  # Append BEFORE bm.to_mesh (Blender 5.3)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(offset) @ Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0)))
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    if plank_uv:
        uv_lay = bm.loops.layers.uv.verify()
        for f in bm.faces:
            f.smooth = False; ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
            for lp in f.loops:
                p = lp.vert.co; lp[uv_lay].uv = (p.y, p.z) if (ax >= ay and ax >= az) else ((p.z, p.x) if ay >= az else (p.y, p.x))
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj


def _add_hollow_cyl(bm: Any, n: int, r_in: float, r_out: float, half_l: float, axis: str, z_off: float, mat_idx: int) -> None:
    def _pt(rad: float, a: float, s: float) -> tuple[float, float, float]:
        return (s, rad * math.cos(a), z_off + rad * math.sin(a)) if axis == "X" else (rad * math.cos(a), rad * math.sin(a), z_off + s)
    vr = [[bm.verts.new(_pt(rr, 2 * math.pi * k / n, ss)) for k in range(n)] for rr, ss in ((r_out, -half_l), (r_out, half_l), (r_in, -half_l), (r_in, half_l))]
    for k in range(n):
        kn = (k + 1) % n
        for q in ((vr[0][k], vr[1][k], vr[1][kn], vr[0][kn]), (vr[3][k], vr[2][k], vr[2][kn], vr[3][kn]), (vr[0][k], vr[0][kn], vr[2][kn], vr[2][k]), (vr[1][kn], vr[1][k], vr[3][k], vr[3][kn])):
            f = bm.faces.new(q); f.smooth, f.material_index = True, mat_idx


def _add_y_escutcheon(bm: Any, cx: float, y_wall: float, cz: float, r_outer: float, n: int = 48) -> None:
    """Machined circular beveled wall escutcheon flush at y = y_wall (ZERO protrusion past y_wall)."""
    prof = (
        (r_outer, 0.0), (r_outer, -0.0024), (r_outer * 0.92, -0.0048), (r_outer * 0.72, -0.0070),
        (r_outer * 0.48, -0.0082), (r_outer * 0.42, -0.0112), (r_outer * 0.34, -0.0124),
    )
    rings = [[bm.verts.new((cx + r * math.cos(2 * math.pi * k / n), y_wall + dy, cz + r * math.sin(2 * math.pi * k / n))) for k in range(n)] for r, dy in prof]
    for ri in range(len(rings) - 1):
        for k in range(n):
            kn = (k + 1) % n; bm.faces.new((rings[ri][k], rings[ri][kn], rings[ri + 1][kn], rings[ri + 1][k])).smooth = True
    bm.faces.new(list(reversed(rings[0]))).smooth = False
    bm.faces.new(rings[-1]).smooth = False


def _add_swept_rod(bm: Any, pts: list[Vector], radius: float, n_ring: int = 48, dome_end: bool = True) -> None:
    """Sweep a smooth `n_ring`-segment brushed-chrome rod along polyline `pts` via parallel-transport frames."""
    t0 = (pts[1] - pts[0]).normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u_vec = ref.cross(t0).normalized(); v_vec = t0.cross(u_vec).normalized()
    rings: list[list[Any]] = []
    for i, p in enumerate(pts):
        if 0 < i < len(pts) - 1:
            ti = ((pts[i + 1] - p).normalized() + (p - pts[i - 1]).normalized()).normalized()
        else:
            ti = (pts[1] - pts[0]).normalized() if i == 0 else (pts[-1] - pts[-2]).normalized()
        if i > 0:
            rot_q = t0.rotation_difference(ti); u_vec = (rot_q @ u_vec).normalized(); v_vec = ti.cross(u_vec).normalized(); t0 = ti
        rings.append([bm.verts.new(p + radius * (math.cos(2 * math.pi * k / n_ring) * u_vec + math.sin(2 * math.pi * k / n_ring) * v_vec)) for k in range(n_ring)])
    for ri in range(len(rings) - 1):
        for k in range(n_ring):
            kn = (k + 1) % n_ring; bm.faces.new((rings[ri][k], rings[ri][kn], rings[ri + 1][kn], rings[ri + 1][k])).smooth = True
    bm.faces.new(list(reversed(rings[0]))).smooth = False
    if dome_end:
        p_end, prev_ring = pts[-1], rings[-1]
        for s in range(1, 6):
            th = 0.5 * math.pi * (s / 6.0); rr, dz = radius * math.cos(th), radius * math.sin(th)
            cur = [bm.verts.new(p_end + dz * t0 + rr * (math.cos(2 * math.pi * k / n_ring) * u_vec + math.sin(2 * math.pi * k / n_ring) * v_vec)) for k in range(n_ring)]
            for k in range(n_ring):
                kn = (k + 1) % n_ring; bm.faces.new((prev_ring[k], prev_ring[kn], cur[kn], cur[k])).smooth = True
            prev_ring = cur
        tip = bm.verts.new(p_end + radius * t0)
        for k in range(n_ring):
            kn = (k + 1) % n_ring; bm.faces.new((prev_ring[k], prev_ring[kn], tip)).smooth = True
    else:
        bm.faces.new(rings[-1]).smooth = False


def _add_spiral_seam(mat: bpy.types.Material, tube: Any, z_hang: float) -> None:
    """Inject narrow desaturated helical spiral kraft lap seam + dry matte roughness clamp + pulp fiber micro-bump."""
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.14
    mr_r = nt.nodes.new("ShaderNodeMapRange"); mr_r.clamp = True
    mr_r.inputs["From Min"].default_value, mr_r.inputs["From Max"].default_value = 0.0, 1.0
    mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = 0.86, 0.96
    if bsdf.inputs["Roughness"].is_linked: nt.links.new(bsdf.inputs["Roughness"].links[0].from_socket, mr_r.inputs["Value"])
    else: mr_r.inputs["Value"].default_value = 0.5
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])
    if bsdf.inputs["Base Color"].is_linked:
        hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 0.72
        nt.links.new(bsdf.inputs["Base Color"].links[0].from_socket, hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    tc_f, ns_f, bmp_f = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc_f.object = tube; ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, ns_f.inputs["Roughness"].default_value = 460.0, 8.0, 0.65
    bmp_f.inputs["Strength"].default_value, bmp_f.inputs["Distance"].default_value = 0.22, 0.0003
    nt.links.new(tc_f.outputs["Object"], ns_f.inputs["Vector"]); nt.links.new(ns_f.outputs["Fac"], bmp_f.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked: nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, bmp_f.inputs["Normal"])
    nt.links.new(bmp_f.outputs["Normal"], bsdf.inputs["Normal"])
    def _m(op: str, a: Any, b: Any = None) -> Any:
        nd = nt.nodes.new("ShaderNodeMath"); nd.operation = op
        nt.links.new(a, nd.inputs[0]) if hasattr(a, "node") else setattr(nd.inputs[0], "default_value", float(a))
        if b is not None: nt.links.new(b, nd.inputs[1]) if hasattr(b, "node") else setattr(nd.inputs[1], "default_value", float(b))
        return nd.outputs["Value"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc_f.outputs["Object"], sep.inputs["Vector"])
    u_helix = _m("ADD", _m("MULTIPLY", sep.outputs["X"], 26.0), _m("DIVIDE", _m("ARCTAN2", _m("SUBTRACT", sep.outputs["Z"], z_hang), sep.outputs["Y"]), 2.0 * math.pi))
    dist = _m("ABSOLUTE", _m("SUBTRACT", _m("FRACT", u_helix), 0.5))
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp, mr.interpolation_type = True, "SMOOTHSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.482, 0.499; nt.links.new(dist, mr.inputs["Value"])
    if bsdf.inputs["Base Color"].is_linked:
        prev = bsdf.inputs["Base Color"].links[0].from_socket
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.clamp_factor = "RGBA", "MULTIPLY", True
        mx.inputs[7].default_value = (0.68, 0.62, 0.56, 1.0); nt.links.new(mr.outputs["Result"], mx.inputs[0]); nt.links.new(prev, mx.inputs[6]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.invert = True; bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.22, 0.00045
    nt.links.new(mr.outputs["Result"], bmp.inputs["Height"]); nt.links.new(bmp_f.outputs["Normal"], bmp.inputs["Normal"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])


def _tune_crepe_scrap_mat(mat: bpy.types.Material, scrap: Any) -> None:
    """45deg diamond-quilted TP embossed dimple grid + fine crepe bump + 0.92..1.00 dimple albedo + 24% Translucent warmth."""
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None or out is None: return
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.18
    if "Subsurface Weight" in bsdf.inputs: bsdf.inputs["Subsurface Weight"].default_value = 0.12
    if "Subsurface Scale" in bsdf.inputs: bsdf.inputs["Subsurface Scale"].default_value = 0.003
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    tc.object = scrap; mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    vor, ns = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexNoise")
    vor.voronoi_dimensions, vor.feature = "2D", "F1"
    vor.inputs["Scale"].default_value, vor.inputs["Randomness"].default_value = 160.0, 0.08
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 420.0, 8.0, 0.65
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    mr_d = nt.nodes.new("ShaderNodeMapRange"); mr_d.clamp, mr_d.interpolation_type = True, "SMOOTHSTEP"
    mr_d.inputs["From Min"].default_value, mr_d.inputs["From Max"].default_value = 0.06, 0.46
    nt.links.new(vor.outputs["Distance"], mr_d.inputs["Value"])
    mx_h = nt.nodes.new("ShaderNodeMix"); mx_h.data_type, mx_h.clamp_factor = "FLOAT", True; mx_h.inputs[0].default_value = 0.28
    nt.links.new(mr_d.outputs["Result"], mx_h.inputs[2]); nt.links.new(ns.outputs["Fac"], mx_h.inputs[3])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.58, 0.0012
    nt.links.new(mx_h.outputs[0], bmp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked: nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    if bsdf.inputs["Base Color"].is_linked:
        prev_bc = bsdf.inputs["Base Color"].links[0].from_socket
        mr_a = nt.nodes.new("ShaderNodeMapRange"); mr_a.clamp = True
        mr_a.inputs["To Min"].default_value, mr_a.inputs["To Max"].default_value = 0.92, 1.00
        nt.links.new(mr_d.outputs["Result"], mr_a.inputs["Value"])
        mx_a = nt.nodes.new("ShaderNodeMix"); mx_a.data_type, mx_a.blend_type, mx_a.clamp_factor = "RGBA", "MULTIPLY", True
        mx_a.inputs[0].default_value = 1.0
        nt.links.new(prev_bc, mx_a.inputs[6]); nt.links.new(mr_a.outputs["Result"], mx_a.inputs[7]); nt.links.new(mx_a.outputs[2], bsdf.inputs["Base Color"])
    tr, mx_s = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (0.95, 0.94, 0.91, 1.0); nt.links.new(bmp.outputs["Normal"], tr.inputs["Normal"])
    mx_s.inputs["Fac"].default_value = 0.24; nt.links.new(bsdf.outputs["BSDF"], mx_s.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_s.inputs[2])
    nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])


def _build_holder_and_empty_tube(col: Any, local_root: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build precision wall-anchored brushed-chrome L-arm TP holder + dry matte 1.2mm kraft tube + quilted torn scrap."""
    me_h = bpy.data.meshes.new("Mesh_TP_Holder_Chrome"); holder = bpy.data.objects.new("TP_Holder_Chrome", me_h)
    holder.parent, holder.location = local_root, Vector(C.HOLDER_POS)
    m_chr = ENV._make_bsdf_mat("Mat_V21_HolderChrome", holder, (0.89, 0.90, 0.92, 1.0), 0.11, met=0.98, n_scale=95.0, b_str=0.014, b_dist=0.00015)
    bsdf_h = next((n for n in m_chr.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf_h and "Anisotropic" in bsdf_h.inputs: bsdf_h.inputs["Anisotropic"].default_value = 0.45
    me_h.materials.append(m_chr)  # Append BEFORE bm.to_mesh (Blender 5.3)
    dy_wall, xm, r_bar, rb1, x_tip, rb2 = C.BATH_SIDE_WALL_Y - C.HOLDER_POS[1], 0.068, 0.0068, 0.012, -0.058, 0.009
    bm_h = bmesh.new(); _add_y_escutcheon(bm_h, xm, dy_wall, 0.0, 0.022, n=48)
    pts: list[Vector] = [Vector((xm, dy_wall - 0.009, 0.0)), Vector((xm, rb1, 0.0))]
    for s in range(1, 13):
        a = 0.5 * math.pi * (s / 12.0); pts.append(Vector(((xm - rb1) + rb1 * math.cos(a), rb1 - rb1 * math.sin(a), 0.0)))
    pts.extend([Vector((0.0, 0.0, 0.0)), Vector((x_tip, 0.0, 0.0))])
    for s in range(1, 11):
        a = 0.5 * math.pi * (s / 10.0); pts.append(Vector((x_tip - rb2 * math.sin(a), 0.0, rb2 * (1.0 - math.cos(a)))))
    pts.append(Vector((x_tip - rb2, 0.0, rb2 + 0.0085)))
    _add_swept_rod(bm_h, pts, r_bar, n_ring=48, dome_end=True)
    bmesh.ops.recalc_face_normals(bm_h, faces=list(bm_h.faces)); bm_h.normal_update(); bm_h.to_mesh(me_h); bm_h.free(); col.objects.link(holder)

    # Dry matte 1.2mm-wall rib-free kraft empty tube (`Cardboard002_2K-JPG` normal=0.16 + fine pulp bump + spiral seam)
    me = bpy.data.meshes.new("Mesh_Hero_V21_EmptyTube"); tube = bpy.data.objects.new("Hero_V21_EmptyTube", me)
    tube.parent, tube.location = local_root, Vector(C.HOLDER_POS)
    m_card_t = cc0_assets.build_pbr_material("Mat_V21_EmptyTubeCard", ENV._pbr_maps("Cardboard002_2K-JPG"), scale=10.0, box_projection=True, box_blend=0.22, normal_strength=0.16, roughness_mult=1.22, tint_rgba=(0.50, 0.36, 0.24, 1.0), coord_object=tube)
    r_in, r_out, z_hang = 0.0198, 0.0210, -0.0115; _add_spiral_seam(m_card_t, tube, z_hang); me.materials.append(m_card_t)
    bm = bmesh.new(); _add_hollow_cyl(bm, 64, r_in, r_out, 0.0480, "X", z_hang, 0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); col.objects.link(tube)

    # Full-width 92mm (px=-0.046..+0.046) embossed quilted torn paper scrap (`nc=192`, C1 hang-off @u=0.36) + TapFlick
    me_s = bpy.data.meshes.new("Mesh_Hero_V21_EmptyTubeScrap"); scrap = bpy.data.objects.new("Hero_V21_EmptyTubeScrap", me_s); scrap.parent = tube
    m_scr = cc0_assets.build_pbr_material("Mat_V21_EmptyTubeScrapPaper", ENV._pbr_maps("Paper001_2K-JPG"), scale=24.0, box_projection=True, box_blend=0.22, normal_strength=0.45, roughness_mult=1.18, tint_rgba=(0.94, 0.93, 0.90, 1.0), coord_object=scrap)
    _tune_crepe_scrap_mat(m_scr, scrap); me_s.materials.append(m_scr)
    nr, nc, a0_base, a1, rp, tp = 26, 192, -1.14 * math.pi, -0.80 * math.pi, r_out + 0.00018, 0.00022
    y1, z1, ty0, tz0 = rp * math.cos(a1), z_hang + rp * math.sin(a1), -math.sin(a1), math.cos(a1)
    bm_s, fg, bg, uv_meta, uv_co = bmesh.new(), [], [], [], {}
    prev_yz, s_hang = [(y1, z1)] * nc, [0.0] * nc
    for ir in range(nr):
        u, rf, rb = ir / (nr - 1), [], []
        for ic in range(nc):
            v = ic / (nc - 1); px = -0.046 + 0.092 * v
            if u <= 0.36:
                a0_v = a0_base + 0.048 * math.sin(5.0 * math.pi * v + 0.6) + 0.026 * math.cos(11.0 * math.pi * v - 0.4) + 0.012 * math.sin(41.0 * math.pi * v + 0.9) + 0.007 * math.cos(67.0 * math.pi * v - 0.5)
                ang = a0_v + (a1 - a0_v) * (u / 0.36); py, pz, ny, nz, du, s_arc = rp * math.cos(ang), z_hang + rp * math.sin(ang), math.cos(ang), math.sin(ang), 0.0, rp * (ang - a1)
            else:
                du = (u - 0.36) / 0.64; om = 1.0 - du
                diag = 0.0090 + 0.0260 * math.exp(-((v - 0.66) / 0.29) ** 2) + 0.0045 * math.sin(math.pi * v)
                rip = 0.0022 * math.sin(5.0 * math.pi * v + 0.4) + 0.0011 * math.sin(9.0 * math.pi * v - 0.9) + 0.0005 * math.cos(15.0 * math.pi * v + 0.6) + 0.00028 * math.sin(27.0 * math.pi * v - 0.3) + 0.00024 * math.sin(41.0 * math.pi * v + 1.1) + 0.00016 * math.cos(67.0 * math.pi * v - 0.7)
                drop = max(0.006, diag) + rip
                c0y, c0z = y1 + 0.34 * drop * ty0, z1 + 0.34 * drop * tz0
                ye, ze = y1 - (0.0032 + 0.0074 * min(1.0, drop / 0.026)) + 0.0025 * math.sin(2.4 * math.pi * v + 0.3), z1 - drop
                c1y, c1z = ye + 0.0012, ze + 0.32 * drop
                py = (om ** 3) * y1 + 3.0 * (om ** 2) * du * c0y + 3.0 * om * (du ** 2) * c1y + (du ** 3) * ye
                pz = (om ** 3) * z1 + 3.0 * (om ** 2) * du * c0z + 3.0 * om * (du ** 2) * c1z + (du ** 3) * ze
                d_y = 3.0 * (om ** 2) * (c0y - y1) + 6.0 * om * du * (c1y - c0y) + 3.0 * (du ** 2) * (ye - c1y)
                d_z = 3.0 * (om ** 2) * (c0z - z1) + 6.0 * om * du * (c1z - c0z) + 3.0 * (du ** 2) * (ze - c1z)
                ln = max(1e-7, math.hypot(d_y, d_z)); ny, nz = d_z / ln, -d_y / ln
                s_hang[ic] += math.hypot(py - prev_yz[ic][0], pz - prev_yz[ic][1]); prev_yz[ic] = (py, pz); s_arc = s_hang[ic]
            vf, vb = bm_s.verts.new((px, py, pz)), bm_s.verts.new((px, py - tp * ny, pz - tp * nz))
            rf.append(vf); rb.append(vb); uv_meta.append((du, v)); uv_meta.append((du, v)); uv_co[vf] = uv_co[vb] = (px, s_arc)
        fg.append(rf); bg.append(rb)
    for ir in range(nr - 1):
        for ic in range(nc - 1):
            for q in ((fg[ir][ic], fg[ir][ic + 1], fg[ir + 1][ic + 1], fg[ir + 1][ic]), (bg[ir][ic + 1], bg[ir][ic], bg[ir + 1][ic], bg[ir + 1][ic + 1])):
                bm_s.faces.new(q).smooth = True
    for ic in range(nc - 1):
        for q in ((fg[0][ic + 1], fg[0][ic], bg[0][ic], bg[0][ic + 1]), (fg[-1][ic], fg[-1][ic + 1], bg[-1][ic + 1], bg[-1][ic])):
            bm_s.faces.new(q).smooth = False
    for ir in range(nr - 1):
        for q in ((fg[ir][0], fg[ir + 1][0], bg[ir + 1][0], bg[ir][0]), (fg[ir + 1][-1], fg[ir][-1], bg[ir][-1], bg[ir + 1][-1])):
            bm_s.faces.new(q).smooth = False
    uv_lay = bm_s.loops.layers.uv.verify()
    for f in bm_s.faces:
        for lp in f.loops: lp[uv_lay].uv = uv_co[lp.vert]
    bmesh.ops.recalc_face_normals(bm_s, faces=list(bm_s.faces)); bm_s.normal_update(); bm_s.to_mesh(me_s); bm_s.free(); col.objects.link(scrap)

    scrap.shape_key_add(name="Basis", from_mix=False); sk_tap = scrap.shape_key_add(name="TapFlick", from_mix=False)
    for vi, (du, v) in enumerate(uv_meta):
        if du > 0.0:
            p0 = sk_tap.data[vi].co
            sk_tap.data[vi].co = Vector((p0.x, p0.y - 0.0135 * (du ** 1.4) * (0.76 + 0.24 * math.sin(3.5 * math.pi * v)), p0.z + 0.0092 * (du ** 1.5) + 0.0030 * math.sin(5.0 * math.pi * v) * (du ** 1.3)))
    tf = int(C.TOTAL_FRAMES)
    for fr, val in ((1, 0.0), (1239, 0.0), (1240, 0.25), (1242, 0.96), (1244, 0.80), (1246, 0.26), (1247, 0.0), (1253, 0.0), (1254, 0.28), (1256, 1.00), (1258, 0.72), (1260, 0.24), (1262, 0.0), (tf, 0.0)):
        sk_tap.value = float(val); sk_tap.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(scrap.data.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")

    # Tube tap spin: calibrated so f=1244 visibly rocks/spins ~+18.2 deg (16..20 deg target)
    for fr in sorted(set([1, 1238, 1270, tf] + list(range(1239, 1269)))):
        rx = dz = 0.0
        for t0, amp in ((1240.0, 32.0), (1254.0, 36.0)):
            if t0 <= fr <= t0 + 13.5:
                dt = fr - t0; env = math.exp(-0.14 * dt) * (1.0 - C.smoothstep(10.5, 13.5, dt))
                rx += amp * env * math.sin(0.42 * dt); dz += 0.0018 * math.exp(-0.32 * dt) * abs(math.sin(0.55 * dt))
        tube.location, tube.rotation_euler = Vector((C.HOLDER_POS[0], C.HOLDER_POS[1], C.HOLDER_POS[2] + dz)), Euler((math.radians(rx), 0.0, math.radians(0.18 * rx)), "XYZ")
        tube.keyframe_insert("location", frame=fr); tube.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp([tube], interp="BEZIER", handle_type="AUTO_CLAMPED")
    for o in (tube, scrap): SA.keyframe_visibility(o, [(438, tf)], total_frames=tf)
    return ({"root": holder, "bar_pos": C.HOLDER_POS}, {"root": tube, "mesh": tube, "scrap": scrap})


def _build_caddy_deck(
    tag: str, x0: float, x1: float, y0: float, y1: float, z_c: float, th: float,
    m_walnut: bpy.types.Material, m_steel: bpy.types.Material, m_brass: bpy.types.Material,
    bold_font: Any, col: Any, root: Any, vis_win: tuple[int, int], tf: int,
) -> tuple[Any, Any, Any, list[Any]]:
    cx, cy, wy = 0.5 * (x0 + x1), 0.5 * (y0 + y1), y1 - y0
    tray = _make_bevel_box(f"Hero_V21_CaddyTray{tag}", (x1 - x0, wy, th), (cx, cy, z_c), m_walnut, col, root, 0.0018, plank_uv=True)
    apron = _make_bevel_box(f"Hero_V21_CaddyApron{tag}", (x1 - x0, wy + 0.0014, 0.0026), (cx, cy, z_c - 0.5 * th + 0.0008), m_steel, col, root, 0.0005)
    me_tk = bpy.data.meshes.new(f"Mesh_Hero_V21_CaddyTicks{tag}"); me_tk.materials.append(m_brass); bm_tk, y_lip = bmesh.new(), y0 - 0.00035
    for i in range(C.STACK_N + 1):
        tx = min(x1 - 0.0045, max(x0 + 0.0045, C.STACK_X0 + i * C.ROLL_DIAM))
        bmesh.ops.create_cube(bm_tk, size=1.0, matrix=Matrix.Translation((tx, y_lip, z_c + 0.5 * th - 0.0050)) @ Matrix.Diagonal((0.0022, 0.0008, 0.0065, 1.0)))
    bm_tk.normal_update(); bm_tk.to_mesh(me_tk); bm_tk.free()
    ticks = bpy.data.objects.new(f"Hero_V21_CaddyTicks{tag}", me_tk); ticks.parent, ticks.visible_shadow = root, False; col.objects.link(ticks)
    nums: list[bpy.types.Object] = []
    for i in range(C.STACK_N):
        fc = bpy.data.curves.new(f"Text_V21_Tick{tag}_{i + 1:02d}", type="FONT"); fc.body, fc.align_x, fc.align_y, fc.size, fc.extrude = str(i + 1), "CENTER", "CENTER", 0.021, 0.0006
        if bold_font is not None: fc.font = bold_font
        fc.materials.append(m_brass); no = bpy.data.objects.new(f"Hero_V21_CaddyTickNum{tag}_{i + 1:02d}", fc)
        no.parent, no.location, no.rotation_euler, no.visible_shadow = root, Vector((min(x1 - 0.016, C.roll_center_x(i)), y_lip - 0.0002, z_c + 0.0004)), Euler((0.5 * math.pi, 0.0, 0.0), "XYZ"), False
        col.objects.link(no); nums.append(no)
    for o in [tray, apron, ticks] + nums: SA.keyframe_visibility(o, [vis_win], total_frames=tf)
    return (tray, apron, ticks, nums)


def _build_caddy_rail(col: Any, local_root: Any, m_walnut: bpy.types.Material, bold_font: Any) -> dict[str, Any]:
    """Build flush caddy tray (z_c=-0.054, th=0.024 -> top=-0.042 == Roll#16 bottom; x1=0.275 full, 0.294 cut) + vertical floor leg at X=-1.04."""
    root = bpy.data.objects.new("Hero_V21_CaddyRail", None); root.parent = local_root; col.objects.link(root)
    x0, x1_full, th, z_c, tf = -1.100, 0.275, 0.024, -0.054, int(C.TOTAL_FRAMES)
    m_steel = _solid_mat("Mat_V21_CaddySteel", (0.78, 0.80, 0.83, 1.0), 0.20, 0.95)
    m_brass = _solid_mat("Mat_V21_CaddyBrass", (0.94, 0.77, 0.36, 1.0), 0.20, 0.58, em_str=0.38)
    tray, apron, ticks, nums = _build_caddy_deck("", x0, x1_full, -0.046, 0.046, z_c, th, m_walnut, m_steel, m_brass, bold_font, col, root, (458, 875), tf)
    tray_c, apron_c, ticks_c, nums_c = _build_caddy_deck("_Cut", x0, 0.294, -0.004, 0.046, z_c, th, m_walnut, m_steel, m_brass, bold_font, col, root, (876, 1104), tf)
    spine = _make_bevel_box("Hero_V21_CaddySpine", (1.340, 0.026, 0.010), (-0.410, 0.021, -0.063), m_steel, col, root, 0.0008)

    me_b = bpy.data.meshes.new("Mesh_Hero_V21_CaddyBrackets")
    me_b.materials.append(ENV._make_bsdf_mat("Mat_V21_CaddyChrome", root, (0.86, 0.88, 0.90, 1.0), 0.13, met=0.96, n_scale=80.0, b_str=0.015, b_dist=0.00015))
    bm_b, wy, fz = bmesh.new(), C.BATH_SIDE_WALL_Y, C.BATH_FLOOR_Z
    for lx in (-0.420, 0.060):
        _add_y_escutcheon(bm_b, lx, wy, -0.071, 0.022, n=48)
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((lx, wy - 0.006, -0.096)) @ Matrix.Diagonal((0.018, 0.012, 0.056, 1.0)))
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((lx, 0.5 * (0.004 + wy - 0.006), -0.0715)) @ Matrix.Diagonal((0.018, (wy - 0.006) - 0.004, 0.009, 1.0)))
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((lx, 0.024, -0.0688)) @ Matrix.Diagonal((0.042, 0.040, 0.0024, 1.0)))
        p0, p1 = Vector((lx, wy - 0.008, -0.120)), Vector((lx, wy - 0.132, -0.074))
        d_g = p1 - p0; q_g = d_g.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation(0.5 * (p0 + p1)) @ q_g @ Matrix.Diagonal((0.010, 0.008, d_g.length, 1.0)))
    # Clean vertical brushed-chrome left floor leg at X=-1.040 grounded flush on BATH_FLOOR_Z=-1.250 (replaces diagonal brace)
    bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((-1.040, 0.021, -0.0688)) @ Matrix.Diagonal((0.038, 0.034, 0.0036, 1.0)))
    _add_swept_rod(bm_b, [Vector((-1.040, 0.021, fz + 0.006)), Vector((-1.040, 0.021, -0.068))], 0.0095, n_ring=36, dome_end=False)
    ENV._add_lathe(bm_b, ((0.032, 0.0), (0.032, 0.004), (0.028, 0.007), (0.016, 0.010), (0.013, 0.018)), 48, -1.040, 0.021, fz, 0)
    bmesh.ops.recalc_face_normals(bm_b, faces=list(bm_b.faces)); bm_b.normal_update(); bm_b.to_mesh(me_b); bm_b.free()
    legs = bpy.data.objects.new("Hero_V21_CaddyBrackets", me_b); legs.parent = root; col.objects.link(legs)
    for o in (spine, legs): SA.keyframe_visibility(o, [(458, 1104)], total_frames=tf)
    return {"root": root, "tray": tray, "apron": apron, "ticks": ticks, "tick_nums": nums, "tray_cut": tray_c, "apron_cut": apron_c, "ticks_cut": ticks_c, "tick_nums_cut": nums_c, "spine": spine, "legs": legs}
