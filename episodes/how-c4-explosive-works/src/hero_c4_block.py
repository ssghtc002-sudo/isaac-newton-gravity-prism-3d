"""hero_c4_block.py — M112 C-4 Putty, Olive Wrapper + Stencil, Blowtorch, Sledgehammer, RDX Lattice & M6 Cap (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import c4_contract as C
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
FONT_BOLD = Path(__file__).resolve().parent.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
VEC3 = tuple[float, float, float]


def _mat_val(mat: Any, node_name: str) -> Any:
    if mat and mat.use_nodes and mat.node_tree:
        n = mat.node_tree.nodes.get(node_name)
        return n.outputs[0] if n is not None else None
    return None

def _key_val(mat: Any, node_name: str, pairs: list[tuple[int, float]]) -> None:
    sock = _mat_val(mat, node_name)
    if sock is None:
        return
    for f, v in pairs:
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=int(f))

def _mesh_from_bm(col: Any, name: str, bm: Any, mat_list: list[Any], smooth: bool = True, parent: Any = None, loc: VEC3 = (0.0, 0.0, 0.0)) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mat_list:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_baseplate(col: Any, mats: dict[str, Any], root: Any) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.9224)) @ Matrix.Diagonal((0.330, 0.105, 0.0036, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0010, segments=2, affect="EDGES", clamp_overlap=True)
    plate = _mesh_from_bm(col, "Hero_C4_BasePlate", bm, [mats.get("parkerized_steel")], False, root)
    bm_b = bmesh.new()
    for sx in (-0.148, 0.148):
        for sy in (-0.038, 0.038):
            bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=6, radius1=0.0055, radius2=0.0055, depth=0.0038, matrix=Matrix.Translation((sx, sy, 0.92615)))
    _mesh_from_bm(col, "Hero_C4_BaseBolts", bm_b, [mats.get("brushed_steel_rig")], False, root)
    return plate


def _build_c4_putty_and_cutaway(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Sculpted white M112 C-4 putty (`280x51x38 mm`) + 7mm `Hammer_Dent` shape key + solid CNC cutaway."""
    hx, hy, hz = C.C4_DIMS_M[0] * 0.5, C.C4_DIMS_M[1] * 0.5, C.C4_DIMS_M[2] * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=14, use_grid_fill=True)
    for v in bm.verts:
        nx, ny, nz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0
        r_edge = max(0.0, (abs(nx) ** 4 + abs(ny) ** 4 + abs(nz) ** 4) ** 0.25 - 1.0)
        soft = 1.0 - 0.085 * min(1.0, r_edge)
        x_exp = C.smoothstep(-0.012, 0.022, nx * hx)
        knead = (0.00045 + 0.00105 * x_exp) * math.sin(nx * 14.0 + ny * 6.0) * math.cos(nz * 8.0)
        vz = max(0.9252, C.C4_POS[2] + nz * hz * soft + knead)
        v.co = Vector((nx * hx * soft, ny * hy * soft + knead * 0.42, vz))
    putty = _mesh_from_bm(col, "Hero_C4_Putty", bm, [mats.get("c4_putty")], True, root)

    # Shape key: 7.0mm flat-bottomed dent + 3.2mm lateral clay lip extrusion + raised shoulders (Z_floor=0.9568m)
    putty.shape_key_add(name="Basis")
    sk = putty.shape_key_add(name="Hammer_Dent")
    sx0, sz_top = 0.052, C.C4_POS[2] + hz
    for v, kv in zip(putty.data.vertices, sk.data):
        dx, dy = (v.co.x - sx0) / 0.058, v.co.y / 0.068
        if v.co.z > C.C4_POS[2] - 0.004 and v.co.x > -0.016 and abs(dx) < 1.85:
            zf = C.clamp((v.co.z - (C.C4_POS[2] - 0.004)) / max(1e-4, sz_top - (C.C4_POS[2] - 0.004)), 0.0, 1.0)
            dep = math.exp(-0.92 * (dx ** 6) - 0.35 * (dy ** 2)) * 0.0078 * zf
            sh_l = math.exp(-((v.co.x + 0.004) / 0.010) ** 2) * C.smoothstep(-0.016, -0.008, v.co.x)
            sh_r = math.exp(-((v.co.x - 0.114) / 0.014) ** 2)
            ridge = (sh_l + sh_r) * 0.0028 * zf if (v.co.x < 0.001 or v.co.x > 0.103) else 0.0
            z_def = v.co.z - dep + ridge
            if 0.002 <= v.co.x <= 0.102 and v.co.z > 0.955:
                z_def = min(z_def, 0.9568)
            if v.co.z > 0.955:
                z_def = max(0.9564, z_def)
            bx = math.exp(-1.15 * (((v.co.x - sx0) / 0.052) ** 4)) * C.smoothstep(-0.015, -0.004, v.co.x)
            bz = C.smoothstep(0.928, 0.952, v.co.z)
            sy = 1.0 if v.co.y >= 0.0 else -1.0
            y_def = v.co.y + sy * (0.0032 * bx * bz * (C.clamp(abs(v.co.y) / hy, 0.0, 1.0) ** 0.7))
            kv.co = Vector((v.co.x, y_def, z_def))
    for f, val in ((1, 0.0), (293, 0.0), (294, 0.0), (295, 0.26), (296, 0.64), (297, 0.89), (298, 0.94), (299, 0.98), (300, 1.0), (301, 1.0), (440, 1.0), (1362, 1.0)):
        sk.value = val; sk.keyframe_insert("value", frame=f)

    # Boolean solid CNC cutaway cutter (`Z=[0.9300, 0.9550]`, opens Beat 2B f=445, seals 100% by f=1339)
    bm_c = bmesh.new()
    bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((0.064, -0.012, 0.9425)) @ Matrix.Diagonal((0.136, 0.052, 0.025, 1.0)))
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.0018, segments=3, affect="EDGES", clamp_overlap=True)
    cutter = _mesh_from_bm(col, "Hero_C4_Cutaway_Cutter", bm_c, [], True, root)
    cutter.hide_render = cutter.hide_viewport = True
    mod = putty.modifiers.new("Beat2B_Solid_Cutaway", "BOOLEAN")
    mod.operation, mod.object, mod.solver = "DIFFERENCE", cutter, "EXACT"
    for f, on in ((1, False), (444, False), (445, True), (1338, True), (1339, False), (1680, False)):
        mod.show_render = mod.show_viewport = on
        mod.keyframe_insert("show_render", frame=f); mod.keyframe_insert("show_viewport", frame=f)
    SA.set_fcurve_interp(putty, "CONSTANT", data_paths=('modifiers["Beat2B_Solid_Cutaway"].show_render', 'modifiers["Beat2B_Solid_Cutaway"].show_viewport'))
    for f in (444, 445, 456, 469, 1311, 1326, 1338, 1339):
        u = C.molecular_cutaway_state(float(f))["cutaway"]
        cutter.location = Vector((0.0, C.lerp(-0.044, 0.0, u), 0.0))
        cutter.keyframe_insert("location", frame=f)

    # Clean dark-beveled FLUSH machined interior wall lip recessed inside cutout (ZERO boxy picture-frame bars!)
    bm_r = bmesh.new()
    for px, pz, sx, sz in ((0.064, 0.9547, 0.136, 0.0014), (0.064, 0.9303, 0.136, 0.0014), (-0.0038, 0.9425, 0.0015, 0.0254), (0.1318, 0.9425, 0.0015, 0.0254)):
        bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Translation((px, -0.0205, pz)) @ Matrix.Diagonal((sx, 0.0032, sz, 1.0)))
    bmesh.ops.bevel(bm_r, geom=list(bm_r.edges), offset=0.00045, segments=3, affect="EDGES", clamp_overlap=True)
    rim = _mesh_from_bm(col, "Hero_C4_Cutaway_Rim", bm_r, [mats.get("c4_putty_cutaway_rim")], True, root)

    bm_o = bmesh.new()
    for px, py, pz, sx, sy, sz in (
        (0.0640,  0.0130, 0.9425, 0.1310, 0.0010, 0.0210),
        (0.0715, -0.0045, 0.9544, 0.1160, 0.0320, 0.0008),
        (0.0640, -0.0045, 0.9306, 0.1310, 0.0320, 0.0008),
        (-0.0032, -0.0045, 0.9425, 0.0008, 0.0320, 0.0210),
        (0.1312, -0.0045, 0.9425, 0.0008, 0.0320, 0.0210),
    ):
        bmesh.ops.create_cube(bm_o, size=1.0, matrix=Matrix.Translation((px, py, pz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    obsidian = _mesh_from_bm(col, "Hero_C4_Cutaway_Obsidian", bm_o, [mats.get("cutaway_chamber_obsidian")], False, root)

    SA.keyframe_visibility(putty, [(1, C.EV["c4_detonation_boom"] - 1)], C.TOTAL_FRAMES)
    for o in (rim, obsidian):
        SA.keyframe_visibility(o, [(C.EV["cutaway_open"], C.EV["cutaway_close"] - 1)], C.TOTAL_FRAMES)
    _key_val(mats.get("c4_putty"), "Putty_Scorch", [(1, 0.0), (36, 0.0), (90, 0.42), (137, 0.72), (168, 0.88), (222, 0.92), (1680, 0.92)])
    return {"putty": putty, "cutter": cutter, "rim": rim, "obsidian": obsidian}


def _build_wrapper_and_stencil(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Matte olive-drab M112 sleeve (`X=[-0.1422, -0.0230]`) + flush non-emissive `'M112 // GOYAL S MO'` stencil."""
    bm = bmesh.new()
    walls = (
        (-0.0826, -0.0271, 0.9455, 0.1192, 0.0014, 0.0414),
        (-0.0826,  0.0271, 0.9455, 0.1192, 0.0014, 0.0414),
        (-0.0826,  0.0000, 0.9657, 0.1192, 0.0556, 0.0014),
        (-0.0826,  0.0000, 0.9249, 0.1192, 0.0556, 0.0008),
        (-0.1419,  0.0000, 0.9455, 0.0014, 0.0556, 0.0414),
    )
    for px, py, pz, sx, sy, sz in walls:
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((px, py, pz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.0232, 0.0, 0.9686)) @ Matrix.Rotation(math.radians(-24.0), 4, "Y") @ Matrix.Diagonal((0.0085, 0.054, 0.0012, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.0235, -0.0295, 0.946)) @ Matrix.Rotation(math.radians(22.0), 4, "Z") @ Matrix.Diagonal((0.0080, 0.0012, 0.038, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00035, segments=2, affect="EDGES", clamp_overlap=True)
    for v in bm.verts:
        if v.co.x > -0.0245:
            t_tear = C.smoothstep(-0.0245, -0.018, v.co.x)
            v.co.z += 0.0014 * t_tear * abs(math.sin(v.co.y * 140.0 + v.co.x * 90.0))
            v.co.y -= 0.0010 * t_tear * abs(math.cos(v.co.z * 160.0))
    wrapper = _mesh_from_bm(col, "Hero_C4_Wrapper", bm, [mats.get("c4_wrapper_olive")], True, root)

    fc = bpy.data.curves.new("Hero_C4_Brand_Stencil_Curve", type="FONT")
    fc.body, fc.size, fc.extrude, fc.bevel_depth = C.BRAND_MARK, 0.0098, 0.00035, 0.00008
    fc.align_x, fc.align_y, fc.space_character = "CENTER", "CENTER", 1.02
    if FONT_BOLD.is_file():
        try:
            fc.font = bpy.data.fonts.load(str(FONT_BOLD), check_existing=True)
        except Exception:  # noqa: BLE001
            pass
    tmp = bpy.data.objects.new("Hero_C4_Brand_Tmp", fc)
    col.objects.link(tmp)
    bpy.context.view_layer.update()
    me_st = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.curves.remove(fc, do_unlink=True)
    if mats.get("c4_wrapper_stencil") is not None:
        me_st.materials.append(mats["c4_wrapper_stencil"])
    xs = [v.co.x for v in me_st.vertices] or [-0.05, 0.05]
    sx_fit = min(1.0, 0.106 / max(1e-4, max(xs) - min(xs)))
    stencil = bpy.data.objects.new("Hero_C4_Brand_Stencil", me_st)
    stencil.parent, stencil.location = root, Vector(C.BRAND_LOCAL_OFFSET)
    stencil.rotation_euler, stencil.scale = Euler((math.radians(90.0), 0.0, 0.0), "XYZ"), (sx_fit, 1.0, 1.0)
    col.objects.link(stencil)
    for o in (wrapper, stencil):
        SA.keyframe_visibility(o, [(1, C.EV["c4_detonation_boom"] - 1)], C.TOTAL_FRAMES)
    return {"wrapper": wrapper, "stencil": stencil}


def _add_shell(bm: Any, rings: int, segs: int, pt_fn: Any) -> None:
    rv = [[bm.verts.new(pt_fn(ri / float(rings), 2.0 * math.pi * si / segs)) for si in range(segs)] for ri in range(rings + 1)]
    for ri in range(rings):
        for si in range(segs):
            s2 = (si + 1) % segs
            bm.faces.new((rv[ri][si], rv[ri][s2], rv[ri + 1][s2], rv[ri + 1][si]))


def _build_blowtorch_and_flames(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Beat 1A-1B real `propane_blowtorch.glb` + sharp inner lance + putty heat-wrap + clean 7.5 wax flame."""
    torch_root = bpy.data.objects.new("Hero_Propane_Blowtorch_Rig", None)
    torch_root.parent = root
    col.objects.link(torch_root)

    bm_cl = bmesh.new()
    bmesh.ops.create_cube(bm_cl, size=1.0, matrix=Matrix.Translation((0.44, 0.0, 0.924)) @ Matrix.Diagonal((0.085, 0.075, 0.006, 1.0)))
    bmesh.ops.create_cube(bm_cl, size=1.0, matrix=Matrix.Translation((0.44, 0.0, 0.9685)) @ Matrix.Diagonal((0.022, 0.024, 0.083, 1.0)))
    bmesh.ops.bevel(bm_cl, geom=list(bm_cl.edges), offset=0.0012, segments=2, affect="EDGES", clamp_overlap=True)
    clamp_obj = _mesh_from_bm(col, "Hero_Torch_Clamp", bm_cl, [mats.get("parkerized_steel")], False, torch_root)

    ang = math.radians(-87.324)
    p_tip = Matrix.Rotation(ang, 4, "Y") @ Vector((-0.0321, 0.0, 0.3228))
    base_pos = Vector(C.TORCH_NOZZLE_POS) - p_tip
    torch_glb = cc0.import_3d_asset(ASSETS_DIR / "propane_blowtorch.glb", root_name="Hero_Propane_Blowtorch", collection=col, ground_z0=True)
    torch_glb.parent, torch_glb.location, torch_glb.rotation_euler = torch_root, base_pos, Euler((0.0, ang, 0.0), "XYZ")
    for f in (1, 122, 148, 168, 222):
        torch_root.location = Vector((0.115 * C.smoothstep(122.0, 162.0, float(f)), 0.0, 0.0))
        torch_root.keyframe_insert("location", frame=f)

    p0, p1 = Vector(C.TORCH_NOZZLE_POS), Vector(C.TORCH_IMPACT_POS)
    f_dir = p1 - p0
    f_len = f_dir.length
    bm_tf = bmesh.new()
    _add_shell(bm_tf, 20, 28, lambda u, a: (u * f_len, (0.0022 + 0.0086 * math.sin(math.pi * (u ** 0.72)) * (1.0 - 0.16 * u) * (1.0 + 0.09 * math.sin(3.0 * a + 9.0 * u))) * math.cos(a), (0.0022 + 0.0086 * math.sin(math.pi * (u ** 0.72)) * (1.0 - 0.16 * u) * (1.0 + 0.09 * math.cos(2.0 * a - 7.0 * u))) * math.sin(a)))
    _add_shell(bm_tf, 16, 22, lambda u, a: (u * f_len * 0.58, (0.0014 + 0.0028 * math.sin(math.pi * (u ** 0.62)) * (1.0 - 0.62 * u)) * math.cos(a), (0.0014 + 0.0028 * math.sin(math.pi * (u ** 0.62)) * (1.0 - 0.62 * u)) * math.sin(a)))
    torch_flame = _mesh_from_bm(col, "VFX_Torch_Flame_Blue", bm_tf, [mats.get("torch_flame_blue")], True, torch_root, tuple(p0))
    torch_flame.rotation_euler = f_dir.normalized().to_track_quat("X", "Z").to_euler("XYZ")

    # Tight organic surface-licking amber/blue heat-wrap glow hugging putty top (1.5mm above contact patch)
    bm_hw = bmesh.new()
    _add_shell(bm_hw, 14, 28, lambda u, a: ((-0.004 * u + (0.003 + 0.021 * math.sin(math.pi * 0.5 * u)) * (1.0 + 0.18 * math.sin(3.0 * a + 4.0 * u)) * math.cos(a)), (0.003 + 0.017 * math.sin(math.pi * 0.5 * u)) * (1.0 + 0.14 * math.cos(4.0 * a)) * math.sin(a), 0.0015 + 0.0075 * math.sin(math.pi * (1.0 - u) ** 0.85) * (1.0 + 0.22 * math.sin(2.0 * a + 3.0 * u))))
    heat_wrap = _mesh_from_bm(col, "VFX_Torch_Heat_Wrap", bm_hw, [mats.get("torch_heat_wrap")], True, root, C.TORCH_IMPACT_POS)

    bm_wf = bmesh.new()
    def _wax_pt(u: float, a: float, h: float, rmax: float, phase: float) -> VEC3:
        prof = (0.0018 + rmax * math.sin(math.pi * (u ** 0.58)) * ((1.0 - u) ** 0.52))
        tongue = 1.0 + 0.22 * math.sin(3.0 * a + u * 6.5 + phase) + 0.12 * math.cos(5.0 * a - u * 9.0) * (u ** 0.7)
        return (0.0080 * math.sin(u * 4.4 + phase) * (u ** 1.35) + prof * tongue * math.cos(a), 0.0042 * math.cos(u * 3.6 - phase) * (u ** 1.45) + prof * tongue * math.sin(a), u * h)
    _add_shell(bm_wf, 24, 32, lambda u, a: _wax_pt(u, a, 0.078, 0.0175, 0.4))
    _add_shell(bm_wf, 16, 24, lambda u, a: _wax_pt(u, a, 0.045, 0.0095, 1.2))
    wax_flame = _mesh_from_bm(col, "VFX_Wax_Flame_Calm", bm_wf, [mats.get("wax_flame_calm")], True, root, C.TORCH_IMPACT_POS)

    bm_ws = bmesh.new()
    _add_shell(bm_ws, 16, 22, lambda u, a: (0.011 * math.sin(u * 4.5 + 0.4) + (0.006 + 0.025 * u) * math.cos(a), (0.006 + 0.025 * u) * math.sin(a), 0.056 + u * 0.145))
    wax_smoke = _mesh_from_bm(col, "VFX_Wax_Smoke_Wisp", bm_ws, [mats.get("wax_smoke_wisp")], True, root, C.TORCH_IMPACT_POS)

    ld = bpy.data.lights.new("Light_C4_Torch_Wax", type="POINT")
    ld.color, ld.shadow_soft_size = (1.0, 0.62, 0.22), 0.035
    fl_light = bpy.data.objects.new("Light_C4_Torch_Wax", ld)
    fl_light.parent, fl_light.location = root, Vector((C.TORCH_IMPACT_POS[0], -0.015, C.TORCH_IMPACT_POS[2] + 0.045))
    col.objects.link(fl_light)

    tf_pairs, hw_pairs, wf_pairs = [], [], []
    for f in range(1, 223, 4):
        st = C.torch_and_wax_burn_state(float(f))
        tc, wf, flk = st["torch_cone"], st["wax_flame"], st["wax_flicker"]
        torch_flame.scale = (max(0.01, tc), max(0.01, tc * flk), max(0.01, tc * flk))
        torch_flame.keyframe_insert("scale", frame=f)
        heat_wrap.scale = (max(0.01, tc * (0.94 + 0.08 * flk)), max(0.01, tc), max(0.01, tc * flk))
        heat_wrap.keyframe_insert("scale", frame=f)
        wax_flame.scale = (max(0.01, wf * (0.93 + 0.07 * flk)), max(0.01, wf), max(0.01, wf * flk))
        wax_flame.rotation_euler = Euler((math.radians(3.5 * math.cos(f * 0.22)), math.radians(7.5 * math.sin(f * 0.19)), 0.0), "XYZ")
        wax_flame.keyframe_insert("scale", frame=f); wax_flame.keyframe_insert("rotation_euler", frame=f)
        wax_smoke.scale = (max(0.01, wf), max(0.01, wf), max(0.01, wf))
        wax_smoke.rotation_euler = Euler((0.0, 0.0, f * 0.02), "XYZ")
        wax_smoke.keyframe_insert("scale", frame=f); wax_smoke.keyframe_insert("rotation_euler", frame=f)
        ld.energy = (6.5 * tc + 6.2 * wf) * flk
        ld.keyframe_insert("energy", frame=f)
        tf_pairs.append((f, 8.8 * tc * flk)); hw_pairs.append((f, 7.2 * tc * flk)); wf_pairs.append((f, 7.5 * wf * flk))
    ld.energy = 0.0; ld.keyframe_insert("energy", frame=223)
    _key_val(mats.get("torch_flame_blue"), "Torch_Flame_Strength", tf_pairs + [(149, 0.0), (223, 0.0)])
    _key_val(mats.get("torch_heat_wrap"), "Torch_Wrap_Strength", hw_pairs + [(149, 0.0), (223, 0.0)])
    _key_val(mats.get("wax_flame_calm"), "Wax_Flame_Strength", wf_pairs + [(223, 0.0)])

    for o in (clamp_obj, torch_glb, *[c for c in torch_glb.children_recursive]):
        SA.keyframe_visibility(o, [(1, 222)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(torch_flame, [(12, 148)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(heat_wrap, [(14, 148)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(wax_flame, [(36, 222)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(wax_smoke, [(75, 222)], C.TOTAL_FRAMES)
    return {"torch_glb": torch_glb, "torch_flame": torch_flame, "heat_wrap": heat_wrap, "wax_flame": wax_flame, "wax_smoke": wax_smoke, "light": fl_light}


def _build_sledgehammer(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Beat 2A real `heavy_sledgehammer.glb` striking DEAD-FLUSH into 7mm dent across f=297..301."""
    pivot_loc = Vector(C.HAMMER_PIVOT_POS)
    bm_st = bmesh.new()
    bmesh.ops.create_cube(bm_st, size=1.0, matrix=Matrix.Translation((pivot_loc.x + 0.016, 0.0, 0.540)) @ Matrix.Diagonal((0.070, 0.095, 1.080, 1.0)))
    bmesh.ops.create_cone(bm_st, cap_ends=True, cap_tris=False, segments=24, radius1=0.036, radius2=0.036, depth=0.110, matrix=Matrix.Translation(pivot_loc) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    bmesh.ops.bevel(bm_st, geom=list(bm_st.edges), offset=0.0025, segments=2, affect="EDGES", clamp_overlap=True)
    stanchion = _mesh_from_bm(col, "Hero_Hammer_Stanchion", bm_st, [mats.get("parkerized_steel")], True, root)

    piv = bpy.data.objects.new("Hero_Sledgehammer_Pivot", None)
    piv.parent, piv.location = root, pivot_loc
    col.objects.link(piv)
    ham = cc0.import_3d_asset(ASSETS_DIR / "heavy_sledgehammer.glb", root_name="Hero_Heavy_Sledgehammer", collection=col, ground_z0=True)
    ham.parent, ham.location = piv, Vector((0.0, 0.0, 0.0))

    f_imp, f_dw_end = C.EV["hammer_impact"], C.EV["hammer_impact"] + 4
    for f in sorted(set(list(range(223, 441, 4)) + list(range(292, 326)) + [223, 245, 440])):
        st = C.hammer_impact_state(float(f))
        if f < f_imp:
            deg = C.lerp(28.0, 0.042, C.clamp((62.0 - st["swing_deg"]) / 62.0, 0.0, 1.0))
        elif f <= f_dw_end:
            # 0.70mm clay compression settle across f=297..300 -> dead-flush 0.0 deg at f=300..301
            deg = 0.042 * (1.0 - C.smoothstep(float(f_imp), float(f_imp + 3), float(f)))
        else:
            dt_r = (f - f_dw_end) / float(C.FPS)
            kick = 4.6 * math.sin(min(math.pi * 2.0, dt_r * 22.0)) * math.exp(-dt_r * 8.5)
            lift = 24.0 * C.smoothstep(355.0, 436.0, float(f))
            deg = max(0.0, st["rebound_deg"] * 1.25 + kick + lift)
        piv.rotation_euler = Euler((0.0, math.radians(-90.0 + deg), 0.0), "XYZ")
        piv.keyframe_insert("rotation_euler", frame=f)

    import hero_c4_aftermath as AFT
    imp_vfx = AFT.build_hammer_impact_vfx(col, mats, root)

    for o in (stanchion, ham, *[c for c in ham.children_recursive]):
        SA.keyframe_visibility(o, [(223, 440)], C.TOTAL_FRAMES)
    return {"pivot": piv, "hammer": ham, "stanchion": stanchion, **imp_vfx}


def build_hero_c4_block(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build Hero M112 C-4 Putty, Olive Wrapper + Stencil, Blowtorch, Sledgehammer, RDX Lattice & M6 Cap."""
    import hero_c4_rdx_cap

    _ = local_roots
    root = bpy.data.objects.new("Hero_C4_Master_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.08
    col.objects.link(root)

    plate = _build_baseplate(col, mats, root)
    putty_info = _build_c4_putty_and_cutaway(col, mats, root)
    wrap_info = _build_wrapper_and_stencil(col, mats, root)
    torch_info = _build_blowtorch_and_flames(col, mats, root)
    ham_info = _build_sledgehammer(col, mats, root)
    rdx_info = hero_c4_rdx_cap.build_rdx_lattice_and_cap(col, mats, root)

    print("[Hero_C4_Block] Built M112 C-4 putty + olive wrapper/stencil + blowtorch + sledgehammer + 16x RDX lattice + M6 cap.", flush=True)
    return {
        "root": root, "baseplate": plate, **putty_info, **wrap_info,
        "torch": torch_info, "hammer": ham_info, "rdx": rdx_info,
    }
