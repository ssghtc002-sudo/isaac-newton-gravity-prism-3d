"""v21_bath_env.py — S3-11 V21 Modern Architectural Bathroom Environment, 4K HDRI & AgX Cinema Lighting (<= 340 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_PBR_DIR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import studio_compositor as SC  # noqa: E402
import v21_bath_lights as BL  # noqa: E402
import v21_tp_contract as C  # noqa: E402
from v21_bath_lights import _add_light, _gate_light_windows, _setup_hdri_world  # noqa: E402, F401

HALLWAY_BACK_X, DOOR_OPEN_Y0, DOOR_OPEN_Y1, DOOR_OPEN_Z1, WALL_THICK = -2.200, -0.460, 0.460, 0.720, 0.032
MIRROR_BOUNDS = (-0.555, -0.210, 0.240, 0.680, 0.556)


def _pbr_maps(subdir: str) -> dict[str, Path]:
    folder, out = _PBR_DIR / subdir, {}
    if not folder.is_dir(): return out
    tok_map = (("albedo", ("_color", "_diff", "_albedo")), ("roughness", ("_roughness", "_rough")), ("ao", ("_ambientocclusion", "_ao")),
               ("metallic", ("_metalness", "_metallic")), ("arm", ("_arm",)), ("normal", ("_normalgl", "_nor_gl")), ("displacement", ("_displacement", "_disp")))
    for fp in sorted(folder.iterdir()):
        if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr"): continue
        nm = fp.stem.lower()
        for key, toks in tok_map:
            if any(t in nm for t in toks): out[key] = fp; break
    return out


def _make_bsdf_mat(
    name: str, local_root: Any, base_col: tuple[float, float, float, float], rough: float = 0.5, met: float = 0.0,
    coat: float = 0.0, sheen: float = 0.0, n_scale: float = 0.0, b_str: float = 0.0, b_dist: float = 0.001, r_var: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = base_col, rough, met
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = coat
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = sheen
    if n_scale > 0.0 and (b_str > 0.0 or r_var > 0.0):
        tc, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"); tc.object = local_root
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = n_scale, 6.5, 0.62
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        if b_str > 0.0:
            bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dist
            nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        if r_var > 0.0:
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.25, 0.75
            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = max(0.05, rough - r_var), min(0.98, rough + r_var)
            nt.links.new(ns.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.clamp_factor = "RGBA", "MIX", True
            mx.inputs[6].default_value = (base_col[0] * 0.84, base_col[1] * 0.84, base_col[2] * 0.84, 1.0)
            mx.inputs[7].default_value = (min(1.0, base_col[0] * 1.16), min(1.0, base_col[1] * 1.16), min(1.0, base_col[2] * 1.16), 1.0)
            nt.links.new(ns.outputs["Fac"], mx.inputs[0]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat


def _make_emissive_mat(name: str, color: tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = color, strength
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(em.outputs["Emission"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"]); return mat


def _make_frosted_glass_mat(name: str, local_root: Any) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = (0.86, 0.91, 0.92, 1.0), 0.22, 1.46
    if "Transmission Weight" in bsdf.inputs: bsdf.inputs["Transmission Weight"].default_value = 0.80
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object = local_root; ns.inputs["Scale"].default_value = 180.0; bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.03, 0.0002
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    tr, mx1, mx2, lp = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath")
    tr.inputs["Color"].default_value = (0.92, 0.96, 0.96, 1.0); mx1.inputs["Fac"].default_value = 0.24
    nt.links.new(bsdf.outputs["BSDF"], mx1.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx1.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[2])
    nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"]); return mat


def _build_env_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    return {
        "floor": cc0_assets.build_pbr_material("Mat_V21_FloorSlate", _pbr_maps("Tiles138_2K-JPG"), scale=0.68, box_projection=True, box_blend=0.20, normal_strength=0.62, roughness_mult=1.08, tint_rgba=(0.76, 0.77, 0.80, 1.0), coord_object=local_root),
        "wall": cc0_assets.build_pbr_material("Mat_V21_WallSubway", _pbr_maps("Tiles010_2K-JPG"), scale=1.18, box_projection=True, box_blend=0.18, normal_strength=0.52, roughness_mult=0.76, tint_rgba=(0.94, 0.93, 0.91, 1.0), coord_object=local_root),
        "walnut": cc0_assets.build_pbr_material("Mat_V21_VanityWalnut", _pbr_maps("oak_veneer_01_2k"), scale=1.45, box_projection=False, normal_strength=0.18, roughness_mult=0.72, tint_rgba=(0.24, 0.16, 0.11, 1.0)),
        "ceil": _make_bsdf_mat("Mat_V21_CeilingPlaster", local_root, (0.85, 0.83, 0.79, 1.0), 0.86, n_scale=26.0, b_str=0.04, b_dist=0.0008),
        "trav": _make_bsdf_mat("Mat_V21_TravertineTrim", local_root, (0.56, 0.50, 0.43, 1.0), 0.40, coat=0.22, n_scale=18.0, b_str=0.08, b_dist=0.0012),
        "bronze": _make_bsdf_mat("Mat_V21_DarkBronze", local_root, (0.055, 0.045, 0.038, 1.0), 0.26, met=0.88, n_scale=40.0, b_str=0.03, b_dist=0.0003),
        "chrome": _make_bsdf_mat("Mat_V21_BrushedChrome", local_root, (0.84, 0.85, 0.87, 1.0), 0.14, met=0.96, n_scale=55.0, b_str=0.02, b_dist=0.0002),
        "mirror": _make_bsdf_mat("Mat_V21_VanityMirror", local_root, (0.88, 0.90, 0.91, 1.0), 0.014, met=0.98, coat=0.0, n_scale=0.0, b_str=0.0),
        "towel": _make_bsdf_mat("Mat_V21_DarkSlateTowel", local_root, (0.062, 0.074, 0.090, 1.0), 0.90, sheen=0.48, n_scale=180.0, b_str=0.24, b_dist=0.0008),
        "hall": _make_bsdf_mat("Mat_V21_HallwayWarmWall", local_root, (0.19, 0.16, 0.135, 1.0), 0.82, n_scale=18.0, b_str=0.07, b_dist=0.0012, r_var=0.08),
        "led": _make_emissive_mat("Mat_V21_LEDWarm3200K", (1.00, 0.78, 0.50, 1.0), 3.4),
        "led_mirror": _make_emissive_mat("Mat_V21_MirrorLEDWarm3200K", (1.00, 0.66, 0.28, 1.0), 50.0),
        "down": _make_emissive_mat("Mat_V21_DownlightLED", (1.00, 0.88, 0.74, 1.0), 6.5),
        "soap": _make_bsdf_mat("Mat_V21_SoapCharcoal", local_root, (0.042, 0.045, 0.050, 1.0), 0.36, coat=0.14, n_scale=90.0, b_str=0.02, b_dist=0.0003),
        "glass": _make_frosted_glass_mat("Mat_V21_FrostedTumbler", local_root),
        "ceramic": _make_bsdf_mat("Mat_V21_PotCeramic", local_root, (0.88, 0.86, 0.83, 1.0), 0.24, coat=0.35, n_scale=75.0, b_str=0.015, b_dist=0.0002),
        "soil": _make_bsdf_mat("Mat_V21_PottingSoil", local_root, (0.055, 0.040, 0.028, 1.0), 0.92, n_scale=140.0, b_str=0.18, b_dist=0.0010),
        "leaf": _make_bsdf_mat("Mat_V21_SucculentLeaf", local_root, (0.11, 0.27, 0.12, 1.0), 0.44, coat=0.12, n_scale=85.0, b_str=0.04, b_dist=0.0004, r_var=0.06),
    }


def _box_mesh(
    name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    mats: list[bpy.types.Material], col: Any, parent: Any, bevel: float = 0.0, face_mat_fn: Any = None, plank_uv: bool = False,
) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Append BEFORE bm.to_mesh (Blender 5.3)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update(); uv_lay = bm.loops.layers.uv.verify() if plank_uv else None
    for f in bm.faces:
        f.smooth = False
        if face_mat_fn is not None: f.material_index = int(face_mat_fn(f))
        if uv_lay is not None:
            ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
            for lp in f.loops:
                p = lp.vert.co; lp[uv_lay].uv = (p.y, p.z) if (ax >= ay and ax >= az) else ((p.z, p.x) if ay >= az else (p.y, p.x))
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj


def _build_downlight(name: str, pos: tuple[float, float, float], mats: dict[str, Any], col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mats["chrome"]); me.materials.append(mats["down"])
    bm, n, r_o, r_i, h = bmesh.new(), 36, 0.072, 0.052, 0.007
    rings = [[bm.verts.new((rad * math.cos(2 * math.pi * i / n), rad * math.sin(2 * math.pi * i / n), zz)) for i in range(n)] for rad, zz in ((r_o, 0.0), (r_o, -h), (r_i, -h), (r_i, -0.002))]
    for k in range(3):
        for i in range(n):
            j = (i + 1) % n; f = bm.faces.new((rings[k][i], rings[k + 1][i], rings[k + 1][j], rings[k][j])); f.smooth, f.material_index = True, 0
    fd = bm.faces.new(list(reversed(rings[3]))); fd.smooth, fd.material_index = False, 1
    bm.normal_update(); bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.location, obj.parent = Vector(pos), parent; col.objects.link(obj); return obj


def _build_towel_and_bar(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    cx, wy, bar_y, cz = 0.800, C.BATH_SIDE_WALL_Y, 0.534, -0.575
    me_b = bpy.data.meshes.new("Mesh_Env_V21_TowelBar"); me_b.materials.append(mats["chrome"]); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.0065, radius2=0.0065, depth=0.21, matrix=Matrix.Translation((cx, bar_y, cz)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))
    for sx in (-0.088, 0.088):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.0055, radius2=0.0055, depth=(wy - bar_y), matrix=Matrix.Translation((cx + sx, 0.5 * (bar_y + wy), cz)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.014, radius2=0.016, depth=0.006, matrix=Matrix.Translation((cx + sx, wy - 0.003, cz)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
    bm.normal_update()
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me_b); bm.free(); o_bar = bpy.data.objects.new("Env_V21_TowelBar", me_b); o_bar.parent = parent; col.objects.link(o_bar)

    me_t = bpy.data.meshes.new("Mesh_Env_V21_HandTowel"); me_t.materials.append(mats["towel"])
    bm, nx, w_h, r_t, drop = bmesh.new(), 28, 0.074, 0.0115, 0.185
    prof = [(bar_y + r_t + 0.004 * math.sin(k / 9.0 * math.pi), cz - drop * (1.0 - k / 9.0)) for k in range(10)]
    prof += [(bar_y + r_t * math.cos(math.pi * k / 12.0), cz + r_t * math.sin(math.pi * k / 12.0)) for k in range(1, 13)]
    prof += [(bar_y - r_t - 0.006 * math.sin(k / 10.0 * math.pi), cz - drop * 1.04 * (k / 10.0)) for k in range(1, 11)]
    grid = [[bm.verts.new((cx + (ix / (nx - 1) * 2.0 - 1.0) * w_h, py + 0.0035 * math.sin(ix / (nx - 1) * 3.0 * math.pi) * (1.0 if pz < cz else 0.25), pz)) for py, pz in prof] for ix in range(nx)]
    for ix in range(nx - 1):
        for ip in range(len(prof) - 1): bm.faces.new((grid[ix][ip], grid[ix + 1][ip], grid[ix + 1][ip + 1], grid[ix][ip + 1])).smooth = True
    bm.normal_update()  # Populate vertex normals BEFORE solidify (otherwise 0-thickness coplanar Z-fighting!)
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0055); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    rim_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.72]
    if rim_edges: bmesh.ops.bevel(bm, geom=rim_edges, offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces:
        fc = f.calc_center_median(); f.smooth = not ((fc.z < cz - 0.04 and abs(f.normal.z) > 0.78) or abs(f.normal.x) > 0.82)
    bm.to_mesh(me_t); bm.free(); o_twl = bpy.data.objects.new("Env_V21_HandTowel", me_t); o_twl.parent = parent; col.objects.link(o_twl)
    return [o_bar, o_twl]


def _add_lathe(bm: Any, prof: tuple[tuple[float, float], ...], n: int, cx: float, cy: float, z0: float, mat_idx: int, cap_bot: bool = True, cap_top: bool = True) -> None:
    rings = [[bm.verts.new((cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z0 + dz)) for i in range(n)] for r, dz in prof]
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i])); f.smooth, f.material_index = True, mat_idx
    if cap_bot: f = bm.faces.new(list(reversed(rings[0]))); f.smooth, f.material_index = False, mat_idx
    if cap_top: f = bm.faces.new(rings[-1]); f.smooth, f.material_index = False, mat_idx


def _build_vanity_decor(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    """Dress Env_V21_VanityLedge flush on Z=-0.212 with frosted tumbler (-0.46), ceramic succulent (-0.21), soap pump (-0.14)."""
    z0, out = -0.212, []
    def _mk(name: str, ml: list[Any], bm: Any) -> bpy.types.Object:
        me = bpy.data.meshes.new(f"Mesh_{name}")
        for m in ml: me.materials.append(m)  # Append BEFORE bm.to_mesh (Blender 5.3)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); o.parent = parent; col.objects.link(o); return o

    bm, sx_soap = bmesh.new(), -0.140  # 1) Matte-charcoal soap pump dispenser (X=-0.140, off-screen right in 0172 & 0285/0315)
    _add_lathe(bm, ((0.025, 0.0), (0.0295, 0.005), (0.030, 0.018), (0.030, 0.094), (0.026, 0.106), (0.016, 0.115), (0.011, 0.118)), 32, sx_soap, 0.512, z0, 0)
    _add_lathe(bm, ((0.0125, 0.118), (0.0125, 0.134), (0.0045, 0.135), (0.0045, 0.148), (0.0095, 0.149), (0.0095, 0.157), (0.0075, 0.159)), 28, sx_soap, 0.512, z0, 1)
    d_sp = Vector((0.26, -0.96, -0.10)).normalized()
    m_sp = Matrix.Translation((sx_soap + 0.015 * d_sp.x, 0.512 + 0.015 * d_sp.y, z0 + 0.153 + 0.015 * d_sp.z)) @ d_sp.to_track_quat("Z", "Y").to_matrix().to_4x4()
    sp_v = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.0032, radius2=0.0019, depth=0.030, matrix=m_sp)["verts"])
    for f in bm.faces:
        if any(v in sp_v for v in f.verts): f.smooth, f.material_index = True, 1
    out.append(_mk("Env_V21_VanitySoapPump", [mats["soap"], mats["chrome"]], bm))

    bm = bmesh.new()  # 2) Clean frosted-glass tumbler (X=-0.460, clear negative space beneath 0394 floating roll)
    _add_lathe(bm, ((0.023, 0.0), (0.026, 0.004), (0.031, 0.088), (0.0302, 0.092), (0.0282, 0.092), (0.0274, 0.088), (0.0226, 0.009)), 32, -0.460, 0.506, z0, 0)
    out.append(_mk("Env_V21_VanityTumbler", [mats["glass"]], bm))

    bm, px, py = bmesh.new(), -0.210, 0.514  # 3) White ceramic mini-pot + sculpted green succulent (X=-0.21)
    _add_lathe(bm, ((0.022, 0.0), (0.025, 0.003), (0.032, 0.056), (0.031, 0.059), (0.0275, 0.059), (0.0265, 0.056), (0.025, 0.048)), 32, px, py, z0, 0)
    _add_lathe(bm, ((0.026, 0.048), (0.0255, 0.052), (0.016, 0.055), (0.004, 0.056)), 24, px, py, z0, 1)
    for wi, (cnt, r0, ln, wd, th, pitch, ph) in enumerate(((5, 0.004, 0.019, 0.0052, 0.0028, 1.12, 0.2), (7, 0.007, 0.026, 0.0068, 0.0032, 0.76, 0.65), (9, 0.010, 0.032, 0.0076, 0.0034, 0.44, 0.15))):
        for li in range(cnt):
            az = ph + 2.0 * math.pi * li / cnt + 0.18 * math.sin(li * 2.3 + wi)
            u_r, u_t, u_z = Vector((math.cos(az), math.sin(az), 0.0)), Vector((-math.sin(az), math.cos(az), 0.0)), Vector((0.0, 0.0, 1.0))
            p0 = Vector((px, py, z0 + 0.052)) + u_r * r0; d_l = (u_r * math.cos(pitch) + u_z * math.sin(pitch)).normalized(); d_n = (u_t.cross(d_l)).normalized()
            vb, vt, rgs = bm.verts.new(p0), bm.verts.new(p0 + d_l * ln + u_z * 0.003), []
            for tt, ws, hs in ((0.28, 0.74, 0.82), (0.60, 1.00, 1.00), (0.84, 0.60, 0.56)):
                pc = p0 + d_l * (ln * tt) + d_n * (0.0024 * math.sin(math.pi * tt))
                rgs.append([bm.verts.new(pc + u_t * (wd * ws)), bm.verts.new(pc + d_n * (th * hs)), bm.verts.new(pc - u_t * (wd * ws)), bm.verts.new(pc - d_n * (th * hs))])
            for k in range(4):
                kn = (k + 1) % 4
                for pts in ((vb, rgs[0][k], rgs[0][kn]), (rgs[0][k], rgs[1][k], rgs[1][kn], rgs[0][kn]), (rgs[1][k], rgs[2][k], rgs[2][kn], rgs[1][kn]), (rgs[2][k], vt, rgs[2][kn])):
                    f = bm.faces.new(pts); f.smooth, f.material_index = True, 2
    out.append(_mk("Env_V21_VanitySucculent", [mats["ceramic"], mats["soil"], mats["leaf"]], bm))
    return out


def _build_mirror(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    x0, x1, z0, z1, ym, fw = *MIRROR_BOUNDS, 0.015
    objs = [_box_mesh("Env_V21_VanityMirrorGlass", x0 + fw, x1 - fw, ym - 0.002, ym + 0.002, z0 + fw, z1 - fw, [mats["mirror"]], col, parent, bevel=0.001)]
    for tag, fx0, fx1, fz0, fz1 in (("Top", x0, x1, z1 - fw, z1), ("Bot", x0, x1, z0, z0 + fw), ("L", x0, x0 + fw, z0 + fw, z1 - fw), ("R", x1 - fw, x1, z0 + fw, z1 - fw)):
        objs.append(_box_mesh(f"Env_V21_MirrorFrame_{tag}", fx0, fx1, ym - 0.006, ym + 0.008, fz0, fz1, [mats["bronze"]], col, parent, bevel=0.0015))
    # Rear LED cove strips inset 20mm from outer bezel + visible_camera=False (zero exposed neon bar in oblique 0425!)
    for tag, hx0, hx1, hz0, hz1 in (
        ("Top", x0 + 0.020, x1 - 0.020, z1 - 0.026, z1 - 0.020),
        ("Bot", x0 + 0.020, x1 - 0.020, z0 + 0.020, z0 + 0.026),
        ("L", x0 + 0.020, x0 + 0.026, z0 + 0.026, z1 - 0.026),
        ("R", x1 - 0.026, x1 - 0.020, z0 + 0.026, z1 - 0.026),
    ):
        o = _box_mesh(f"Env_V21_MirrorHalo_{tag}", hx0, hx1, ym + 0.008, ym + 0.010, hz0, hz1, [mats["led_mirror"]], col, parent)
        o.visible_camera = False; o.visible_glossy = False; objs.append(o)
    objs.append(_box_mesh("Env_V21_VanityLedge", -0.760, -0.080, 0.440, 0.580, -0.268, -0.212, [mats["walnut"]], col, parent, bevel=0.003, plank_uv=True))
    objs.append(_box_mesh("Env_V21_VanityLedgeCleat", -0.730, -0.110, 0.530, 0.580, -0.286, -0.268, [mats["bronze"]], col, parent, bevel=0.0015))
    return objs + _build_vanity_decor(mats, col, parent)


def setup_v21_bathroom_env(scene: Any, col: Any, hdri_path: str | Path | None = None) -> dict[str, Any]:
    """Build watertight S3-11 V21 Modern Architectural Bathroom + 4K modern_bathroom HDRI + AgX Cinema Rig."""
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter = "CYCLES", True, 0.40
        if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
        scene.view_settings.view_transform = "AgX"
        try: scene.view_settings.look = "AgX - Punchy"
        except Exception: scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.55, glare_size=0.46, glare_strength=0.18, dispersion=0.0, vignette_factor=0.08)
        if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"

    env_root = bpy.data.objects.new("Env_V21_BathroomRoot", None)
    env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True
    col.objects.link(env_root)
    world, mats = BL._setup_hdri_world(scene, hdri_path=hdri_path), _build_env_materials(env_root)
    fz, cz, bx, dx, sy, cy = C.BATH_FLOOR_Z, C.BATH_CEIL_Z, C.BATH_BACK_WALL_X, C.BATH_DOOR_WALL_X, C.BATH_SIDE_WALL_Y, C.BATH_CAM_WALL_Y

    room: list[bpy.types.Object] = [
        _box_mesh("Env_V21_BathFloor", HALLWAY_BACK_X - 0.08, bx + 0.06, cy - 0.05, sy + 0.04, fz - 0.05, fz, [mats["floor"]], col, env_root),
        _box_mesh("Env_V21_BathCeiling", HALLWAY_BACK_X - 0.08, bx + 0.06, cy - 0.05, sy + 0.04, cz, cz + 0.05, [mats["ceil"]], col, env_root),
        _box_mesh("Env_V21_BackWall", bx, bx + 0.06, cy - 0.05, sy + 0.04, fz, cz, [mats["wall"]], col, env_root),
        _box_mesh("Env_V21_SideWall", dx - 0.03, bx + 0.06, sy, sy + 0.06, fz, cz, [mats["wall"]], col, env_root),
        _box_mesh("Env_V21_CamWall", HALLWAY_BACK_X - 0.08, bx + 0.06, cy - 0.06, cy, fz, cz, [mats["wall"]], col, env_root),
        _box_mesh("Env_V21_WainscotBack", bx - 0.012, bx + 0.002, cy, sy, -0.324, -0.276, [mats["trav"]], col, env_root, bevel=0.0025),
        _box_mesh("Env_V21_WainscotSide", -0.760, bx, sy - 0.012, sy + 0.002, -0.324, -0.276, [mats["trav"]], col, env_root, bevel=0.0025),
        _box_mesh("Env_V21_BaseboardBack", bx - 0.010, bx + 0.002, cy, sy, fz, fz + 0.075, [mats["floor"]], col, env_root, bevel=0.0015),
        _box_mesh("Env_V21_BaseboardSide", dx + WALL_THICK, bx, sy - 0.010, sy + 0.002, fz, fz + 0.075, [mats["floor"]], col, env_root, bevel=0.0015),
        _box_mesh("Env_V21_HallwayBackWall", HALLWAY_BACK_X - 0.06, HALLWAY_BACK_X, cy - 0.05, sy + 0.04, fz, cz, [mats["hall"]], col, env_root),
        _box_mesh("Env_V21_HallwaySideWall", HALLWAY_BACK_X - 0.06, dx, sy, sy + 0.06, fz, cz, [mats["hall"]], col, env_root),
        _box_mesh("Env_V21_HallwaySconce", HALLWAY_BACK_X + 0.002, HALLWAY_BACK_X + 0.014, 0.335, 0.385, 0.04, 0.34, [mats["led"]], col, env_root),
    ]
    door_mat_fn = lambda f: 1 if f.normal.x < -0.5 else 0
    for tag, y0, y1, z0, z1 in (("NorthPier", DOOR_OPEN_Y1, sy + 0.04, fz, cz), ("SouthPier", cy - 0.05, DOOR_OPEN_Y0, fz, cz), ("Header", DOOR_OPEN_Y0, DOOR_OPEN_Y1, DOOR_OPEN_Z1, cz)):
        room.append(_box_mesh(f"Env_V21_DoorWall_{tag}", dx, dx + WALL_THICK, y0, y1, z0, z1, [mats["wall"], mats["hall"]], col, env_root, face_mat_fn=door_mat_fn))
    downlights = [_build_downlight(nm, pt, mats, col, env_root) for nm, pt in (("Env_V21_Downlight_Main", (0.14, -0.32, cz)), ("Env_V21_Downlight_Mid", (-0.72, -0.32, cz)), ("Env_V21_Downlight_Hall", (-1.74, -0.05, cz)))]
    mirror_objs, towel_objs = _build_mirror(mats, col, env_root), _build_towel_and_bar(mats, col, env_root)
    lights, lmap = BL.build_v21_bath_lights(col, MIRROR_BOUNDS)
    return {"local_root": env_root, "world": world, "materials": mats, "room_objs": room + downlights, "mirror": mirror_objs, "towel_bar": towel_objs, "lights": lights, "light_map": lmap}
