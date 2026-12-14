"""hero_tank_recoil.py — Clean Hydraulic Blue Oil + Chevrons, Translucent Golden-Amber N2 Gas & Matte-Black Pressure Gauge (<= 260 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_DIR = _EP_SRC.parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
from hero_tank_basket import build_stub_catcher_basket  # noqa: E402, F401
import tank_contract as C  # noqa: E402

ASSETS_DIR = _EP_DIR / "assets"
HYD_Y, HYD_Z = -0.045, -0.175     # Lower cylinder: translucent golden-amber pressurized nitrogen recuperator
NITRO_Y, NITRO_Z = -0.015, 0.182  # Upper cylinder: clean translucent hydraulic cyan-blue oil buffer
CYL_X0, CYL_X1 = 0.360, 1.340
PISTON_REST_X = 0.960


def _set_smooth(mesh: Any) -> None:
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _add_bevel(obj: Any, width: float = 0.0022, segments: int = 2) -> None:
    mod = obj.modifiers.new("CNC_Bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method = float(width), int(segments), "ANGLE"
    mod.angle_limit, mod.harden_normals = math.radians(32.0), False


def _make_box(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat: Any, col: Any, parent: Any, bevel_w: float = 0.003) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    xf = Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    if bevel_w > 0.0:
        _add_bevel(obj, bevel_w, 2)
    return obj


def _make_cyl_x(name: str, x0: float, x1: float, y: float, z: float, r: float, mat: Any, col: Any, parent: Any, segs: int = 40) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    xf = Matrix.Translation((0.5 * (x0 + x1), y, z)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=(x1 - x0), matrix=xf)
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_cutaway_cyl(name: str, x0: float, x1: float, cy: float, cz: float, r_in: float, r_out: float, mats_list: list[Any], col: Any, parent: Any) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats_list:
        mesh.materials.append(m)
    bm = bmesh.new()
    n_arc, a0, a1 = 40, -78.0, 78.0
    st = [(x0, r_in, r_out), (x0 + 0.04, r_in, r_out), (x1 - 0.04, r_in, r_out), (x1, r_in, r_out)]
    rings_in, rings_out = [], []
    for x, ri_r, ro_r in st:
        ri, ro = [], []
        for j in range(n_arc + 1):
            ang = math.radians(a0 + (a1 - a0) * (j / float(n_arc)))
            ca, sa = math.cos(ang), math.sin(ang)
            ri.append(bm.verts.new((x, cy + ri_r * ca, cz + ri_r * sa)))
            ro.append(bm.verts.new((x, cy + ro_r * ca, cz + ro_r * sa)))
        rings_in.append(ri)
        rings_out.append(ro)
    cut_i = 1 if len(mats_list) > 1 else 0
    bore_i = 2 if len(mats_list) > 2 else cut_i
    for i in range(len(st) - 1):
        for j in range(n_arc):
            bm.faces.new((rings_out[i][j], rings_out[i + 1][j], rings_out[i + 1][j + 1], rings_out[i][j + 1])).material_index = 0
            bm.faces.new((rings_in[i][j + 1], rings_in[i + 1][j + 1], rings_in[i + 1][j], rings_in[i][j])).material_index = bore_i
        bm.faces.new((rings_in[i][n_arc], rings_out[i][n_arc], rings_out[i + 1][n_arc], rings_in[i + 1][n_arc])).material_index = cut_i
        bm.faces.new((rings_out[i][0], rings_in[i][0], rings_in[i + 1][0], rings_out[i + 1][0])).material_index = cut_i
    for j in range(n_arc):
        bm.faces.new((rings_out[0][j], rings_out[0][j + 1], rings_in[0][j + 1], rings_in[0][j])).material_index = cut_i
        bm.faces.new((rings_in[-1][j], rings_in[-1][j + 1], rings_out[-1][j + 1], rings_out[-1][j])).material_index = cut_i
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    _add_bevel(obj, 0.0018, 2)
    return obj


def _make_unit_cyl_x(name: str, y: float, z: float, r: float, mat: Any, col: Any, parent: Any, origin_at_min_x: bool = True) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    xc = 0.5 if origin_at_min_x else -0.5
    xf = Matrix.Translation((xc, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=40, radius1=r, radius2=r, depth=1.0, matrix=xf)
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.location, obj.visible_shadow = parent, (0.0, y, z), False
    col.objects.link(obj)
    return obj


def _build_hyd_chevrons_and_bubbles(col: Any, mat: Any, cradle_root: Any) -> list[Any]:
    """Build 3 rigid unscaled V-chevrons (animated along X only) & unscaled micro-bubbles inside blue oil."""
    n_seg, r_in, r_out, half_deg = 20, 0.0245, 0.0305, 58.0
    chevrons: list[Any] = []
    for idx in range(3):
        mesh = bpy.data.meshes.new(f"Hyd_Compression_Chevron_{idx}")
        mesh.materials.append(mat)
        bm = bmesh.new()
        strip_f, strip_b = [], []
        for j in range(n_seg + 1):
            t = -1.0 + 2.0 * (j / float(n_seg))
            ang = math.radians(half_deg * t)
            x_tip = 0.022 * (1.0 - abs(t)) - 0.011
            ca, sa = math.cos(ang), math.sin(ang)
            strip_f.append((bm.verts.new((x_tip + 0.006, -r_out * ca, r_out * sa)), bm.verts.new((x_tip - 0.006, -r_out * ca, r_out * sa))))
            strip_b.append((bm.verts.new((x_tip + 0.006, -r_in * ca, r_in * sa)), bm.verts.new((x_tip - 0.006, -r_in * ca, r_in * sa))))
        for j in range(n_seg):
            bm.faces.new((strip_f[j][0], strip_f[j][1], strip_f[j + 1][1], strip_f[j + 1][0]))
            bm.faces.new((strip_b[j + 1][0], strip_b[j + 1][1], strip_b[j][1], strip_b[j][0]))
            bm.faces.new((strip_f[j][0], strip_f[j + 1][0], strip_b[j + 1][0], strip_b[j][0]))
            bm.faces.new((strip_b[j][1], strip_b[j + 1][1], strip_f[j + 1][1], strip_f[j][1]))
        bm.faces.new((strip_f[0][1], strip_f[0][0], strip_b[0][0], strip_b[0][1]))
        bm.faces.new((strip_f[-1][0], strip_f[-1][1], strip_b[-1][1], strip_b[-1][0]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
        obj = bpy.data.objects.new(f"Hyd_Compression_Chevron_{idx}", mesh)
        obj.parent, obj.location, obj.visible_shadow = cradle_root, (CYL_X0 + 0.08 + 0.14 * idx, NITRO_Y, NITRO_Z), False
        col.objects.link(obj)
        chevrons.append(obj)
    bub_me = bpy.data.meshes.new("Hyd_MicroBubbles"); bub_me.materials.append(mat); bm = bmesh.new()
    for k in range(14):
        bx = CYL_X0 + 0.05 + 0.16 * ((k * 37 % 100) / 100.0)
        ang = math.radians(-62.0 + 124.0 * ((k * 53 % 100) / 100.0))
        rad = 0.024 + 0.010 * ((k * 29 % 100) / 100.0)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0014, matrix=Matrix.Translation((bx, NITRO_Y - rad * math.cos(ang), NITRO_Z + rad * math.sin(ang))))
    bm.to_mesh(bub_me); bm.free(); _set_smooth(bub_me)
    bub_obj = bpy.data.objects.new("Hyd_MicroBubbles", bub_me)
    bub_obj.parent, bub_obj.visible_shadow = cradle_root, False
    col.objects.link(bub_obj)
    return chevrons


def _make_gauge_mat(name: str, rgba: tuple[float, float, float, float], emit: float, rough: float, spec: float = 0.06) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = rgba, float(rough)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = float(emit)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_gauge_glass_mat() -> Any:
    """Rim-only ultra-clear shadow-bypassed optical gauge glass (0.03 glossy mix -> true jet-black matte dial)."""
    mat = bpy.data.materials.get("Mat_Gauge_ClearGlass") or bpy.data.materials.new("Mat_Gauge_ClearGlass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr, gl, lp = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeLightPath")
    lw, pw, mul = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    mx_g, mx_s = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.90, 0.94, 1.0, 1.0), 0.02
    lw.inputs["Blend"].default_value = 0.12
    pw.operation, pw.use_clamp = "POWER", True
    pw.inputs[1].default_value = 2.6
    mul.operation, mul.use_clamp = "MULTIPLY", True
    mul.inputs[1].default_value = 0.03
    nt.links.new(lw.outputs["Fresnel"], pw.inputs[0])
    nt.links.new(pw.outputs["Value"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], mx_g.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx_g.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mx_g.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"])
    nt.links.new(mx_g.outputs["Shader"], mx_s.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx_s.inputs[2])
    nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_flat_gauge_disc(name: str, x_pos: float, radius: float, mat: Any, col: Any, parent: Any, shadow: bool = True) -> Any:
    """Clean 64-seg flat disc facing -X (toward camera) with ZERO custom split normals or pole shading."""
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm = bmesh.new()
    n_seg = 64
    verts = [bm.verts.new((x_pos, radius * math.cos(2.0 * math.pi * j / n_seg), radius * math.sin(2.0 * math.pi * j / n_seg))) for j in range(n_seg)]
    bm.faces.new(list(reversed(verts)))  # normal points strictly (-1, 0, 0) toward camera
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.visible_shadow = parent, shadow
    col.objects.link(obj)
    return obj


def _patch_single_gauge(gr: Any, mats: dict[str, Any], col: Any) -> Any | None:
    """Replace GLB dial/glass with jet-black dial, rim-only glass, AgX crimson needle & outer-bezel redline arc."""
    mat_face = _make_gauge_mat("Mat_Gauge_UltraMatteBlack", (0.004, 0.004, 0.005, 1.0), 0.0, 0.98, 0.005)
    mat_ticks = _make_gauge_mat("Mat_Gauge_LuminousTicks", (0.98, 0.94, 0.84, 1.0), 1.85, 0.30, 0.10)
    mat_needle = _make_gauge_mat("Mat_Gauge_SignalRedNeedle", (1.0, 0.020, 0.002, 1.0), 1.05, 0.25, 0.12)
    mat_redline = _make_gauge_mat("Mat_Gauge_RedlineZone", (0.95, 0.012, 0.002, 1.0), 0.80, 0.28, 0.06)
    mat_glass = _make_gauge_glass_mat()

    pointer = None
    for ch in gr.children_recursive:
        if ch.type != "MESH":
            continue
        if "pointer" in ch.name.lower():
            pointer = ch
            if len(ch.data.materials) == 0:
                ch.data.materials.append(mat_needle)
            else:
                for si in range(len(ch.data.materials)):
                    ch.data.materials[si] = mat_needle
            continue
        drop_slots: set[int] = set()
        for idx, m in enumerate(list(ch.data.materials)):
            if m is None:
                continue
            low = m.name.lower()
            if "ziffernblat" in low or "glas" in low:
                drop_slots.add(idx)
            elif "ziffern" in low:
                ch.data.materials[idx] = mat_ticks
            elif "steel" in low or "messing" in low:
                ch.data.materials[idx] = mats["gunmetal_dark"]
        # Strip triangulated custom-normal GLB dial disc & glass polygons cleanly while preserving steel bezel + 3D ticks!
        if drop_slots:
            bm = bmesh.new()
            bm.from_mesh(ch.data)
            del_f = [f for f in bm.faces if f.material_index in drop_slots]
            if del_f:
                bmesh.ops.delete(bm, geom=del_f, context="FACES")
            bm.to_mesh(ch.data)
            bm.free()

    # Clean procedural flat dial disc (lX=-0.0346) & rim-only crystal glass disc (lX=-0.0374) with ZERO custom normals
    _make_flat_gauge_disc("Gauge_DialFace_Clean", -0.0346, 0.0332, mat_face, col, gr, shadow=True)
    _make_flat_gauge_disc("Gauge_ClearGlass_Clean", -0.0374, 0.0298, mat_glass, col, gr, shadow=False)

    # Outer bezel redline arc (r0=0.0274, r1=0.0308, lX=-0.0349) completely outside "300"/"400" numerals (280-400 bar)
    arc_me = bpy.data.meshes.new("Gauge_Redline_Arc")
    arc_me.materials.append(mat_redline)
    bm = bmesh.new()
    n_seg, r0, r1 = 24, 0.0274, 0.0308
    pts_in, pts_out = [], []
    for j in range(n_seg + 1):
        ang = math.radians(150.0 + 90.0 * (j / float(n_seg)))
        pts_in.append(bm.verts.new((-0.0349, r0 * math.cos(ang), r0 * math.sin(ang))))
        pts_out.append(bm.verts.new((-0.0349, r1 * math.cos(ang), r1 * math.sin(ang))))
    for j in range(n_seg):
        bm.faces.new((pts_in[j], pts_in[j + 1], pts_out[j + 1], pts_out[j]))
    bm.to_mesh(arc_me); bm.free()
    arc_me.polygons.foreach_set("use_smooth", [False] * len(arc_me.polygons))
    arc_obj = bpy.data.objects.new("Gauge_Redline_Arc", arc_me)
    arc_obj.parent, arc_obj.visible_shadow = gr, False
    col.objects.link(arc_obj)
    return pointer


def build_recoil_and_nitrogen(col: Any, mats: dict[str, Any], cradle_root: Any, recoil_root: Any) -> dict[str, Any]:
    """Build cutaway hydraulic cyan-blue buffer (upper) + translucent golden-amber N2 recuperator (lower) + matte-black gauge."""
    steel, chrome, dark, bore = mats["breech_steel"], mats["chrome_piston"], mats["gunmetal_dark"], mats["bore_steel"]
    _make_box("Cradle_Spine_Rear", C.RECOIL_CYL_X0, C.RECOIL_CYL_X1, 0.138, 0.225, -0.235, 0.235, mats["turret_interior"], col, cradle_root, 0.006)
    _make_box("Cradle_Front_Trunnion_L", 1.18, 1.38, -0.220, -0.130, -0.235, 0.235, steel, col, cradle_root, 0.006)
    _make_box("Cradle_Front_Trunnion_R", 1.18, 1.38, 0.130, 0.220, -0.235, 0.235, steel, col, cradle_root, 0.006)
    _make_box("Recoil_Breech_Yoke", 0.070, 0.155, -0.135, 0.160, -0.225, -0.125, steel, col, recoil_root, 0.005)
    _make_box("Recoil_Upper_Yoke", 0.070, 0.155, -0.095, 0.145, 0.125, 0.230, steel, col, recoil_root, 0.005)

    # 1. LOWER NITROGEN RECUPERATOR — Translucent golden-amber pressurized gas (Fresnel falloff + piston-face glow)
    _build_cutaway_cyl("Hyd_Buffer_Cutaway", CYL_X0, CYL_X1, HYD_Y, HYD_Z, 0.044, 0.058, [steel, chrome, bore], col, cradle_root)
    for gx in (CYL_X0, CYL_X1):
        _make_cyl_x(f"Hyd_Gland_{gx:.2f}", gx - 0.024, gx + 0.024, HYD_Y, HYD_Z, 0.065, dark, col, cradle_root, 40)
        _make_cyl_x(f"Hyd_GlandRing_{gx:.2f}", gx - 0.008, gx + 0.008, HYD_Y, HYD_Z, 0.067, chrome, col, cradle_root, 40)
    _make_cyl_x("Hyd_Buffer_Rod", 0.100, PISTON_REST_X + 0.28, HYD_Y, HYD_Z, 0.021, chrome, col, recoil_root, 40)
    _make_cyl_x("Hyd_Piston_Head", PISTON_REST_X - 0.042, PISTON_REST_X + 0.042, HYD_Y, HYD_Z, 0.0425, chrome, col, recoil_root, 44)
    for ox in (-0.028, 0.028):
        _make_cyl_x(f"Hyd_Piston_Seal_{ox:+.3f}", PISTON_REST_X + ox - 0.006, PISTON_REST_X + ox + 0.006, HYD_Y, HYD_Z, 0.0436, dark, col, recoil_root, 40)
    hyd_fluid_l = _make_unit_cyl_x("Nitro_AmberGas_Rear", HYD_Y, HYD_Z, 0.040, mats["nitrogen_glow"], col, cradle_root, True)
    hyd_fluid_r = _make_unit_cyl_x("Nitro_AmberGas_Front", HYD_Y, HYD_Z, 0.040, mats["nitrogen_glow"], col, cradle_root, False)
    hyd_fluid_l.location.x, hyd_fluid_r.location.x = CYL_X0 + 0.024, CYL_X1 - 0.024

    # 2. UPPER HYDRAULIC RECOIL BUFFER — Crystal-clear deep navy-cyan oil + high-contrast compression chevrons
    _build_cutaway_cyl("Nitro_Recup_Cutaway", CYL_X0, CYL_X1, NITRO_Y, NITRO_Z, 0.044, 0.058, [steel, chrome, bore], col, cradle_root)
    for gx in (CYL_X0, CYL_X1):
        _make_cyl_x(f"Nitro_Gland_{gx:.2f}", gx - 0.024, gx + 0.024, NITRO_Y, NITRO_Z, 0.065, dark, col, cradle_root, 40)
        _make_cyl_x(f"Nitro_GlandRing_{gx:.2f}", gx - 0.008, gx + 0.008, NITRO_Y, NITRO_Z, 0.067, chrome, col, cradle_root, 40)
    _make_cyl_x("Nitro_Recup_Rod", 0.100, PISTON_REST_X + 0.04, NITRO_Y, NITRO_Z, 0.021, chrome, col, recoil_root, 40)
    _make_cyl_x("Nitro_Piston_Head", PISTON_REST_X - 0.036, PISTON_REST_X + 0.036, NITRO_Y, NITRO_Z, 0.0425, chrome, col, recoil_root, 44)
    _make_cyl_x("Nitro_Piston_Seal", PISTON_REST_X - 0.010, PISTON_REST_X + 0.010, NITRO_Y, NITRO_Z, 0.0436, dark, col, recoil_root, 40)
    nitro_gas = _make_unit_cyl_x("Hyd_BlueOil_Chamber", NITRO_Y, NITRO_Z, 0.040, mats["hydraulic_blue"], col, cradle_root, True)
    nitro_gas.location.x = CYL_X0 + 0.024
    hyd_chevrons = _build_hyd_chevrons_and_bubbles(col, mats["hyd_chevron"], cradle_root)

    # 3. SINGLE DIEGETIC ULTRA-MATTE BLACK PRESSURE GAUGE (X=0.52: 100% off-screen at f=565, centered above cylinder at f=810 & f=1265!)
    gauge_pointer = None
    _make_box("Gauge_Manifold_Stem", 0.50, 0.54, -0.065, -0.010, NITRO_Z + 0.046, NITRO_Z + 0.082, dark, col, cradle_root, 0.002)
    _make_box("Gauge_Manifold_Nut", 0.494, 0.546, -0.070, -0.020, NITRO_Z + 0.056, NITRO_Z + 0.068, chrome, col, cradle_root, 0.002)
    gauge_path = ASSETS_DIR / "pressure_gauge_400bar.glb"
    if gauge_path.is_file():
        gr = cc0_assets.import_3d_asset(gauge_path, root_name="Recoil_Pressure_Gauge", collection=col, target_max_dim_m=0.116, ground_z0=False)
        gr.parent, gr.location, gr.rotation_euler = cradle_root, (0.52, -0.052, NITRO_Z + 0.098), (0.0, 0.0, math.pi * 0.5)
        gauge_pointer = _patch_single_gauge(gr, mats, col)

    return {
        "hyd_fluid_l": hyd_fluid_l, "hyd_fluid_r": hyd_fluid_r,
        "nitro_gas": nitro_gas, "hyd_chevrons": hyd_chevrons, "gauge_pointer": gauge_pointer,
    }
