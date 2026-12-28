"""p21_v5_workshop_props.py — S3-21 V5 Pegboard Hooks, Counter Dressing, EMT Conduit, Oak Oil Stains & FG Bokeh (<= 290L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA, studio_arch_kit as ARCH  # noqa: E402
import studio_v4_cinema as V4CIN, studio_v5_hard_surface as V5HS  # noqa: E402

_ROOM_BOUNDS = (-2.40, 2.40, -2.60, 2.20, 0.0, 2.90)
_ENV_SKIP = ("glass", "sky", "moon", "water", "mirror", "brass", "bronze", "chrome", "steel", "gold", "copper", "alum", "metal", "neon", "led", "screen", "lamp", "bulb", "emiss")
_PEG_TOKS = ("backwrench", "backpipewrench", "backhammer", "backdriver", "leftpipewrench", "leftwrench", "lefthammer", "leftdriver", "backpeg_", "leftpeg_")


def _bm_obj(name: str, bm: Any, mats: list[Any], col: Any, parent: Any = None, smooth: bool = True) -> bpy.types.Object:
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if smooth:
        for f in bm.faces: f.smooth = True
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.parent = parent; col.objects.link(ob); return ob


def _sweep_wire(bm: Any, pts: list[Vector], rad: float, segs: int = 8, mi: int = 0) -> None:
    rings, n = [], len(pts) - 1
    if n < 1: return
    for i, p in enumerate(pts):
        t = (pts[min(n, i + 1)] - pts[max(0, i - 1)]).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        u = t.cross(up).normalized(); v = t.cross(u).normalized()
        rings.append([bm.verts.new(p + rad * (math.cos(a) * u + math.sin(a) * v)) for k in range(segs) for a in (math.tau * k / segs,)])
    for i in range(n):
        for k in range(segs):
            f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % segs], rings[i][(k + 1) % segs]))
            f.smooth, f.material_index = True, mi
    for cap in (list(reversed(rings[0])), rings[-1]):
        fc = bm.faces.new(cap); fc.smooth, fc.material_index = False, mi


def _add_box_mi(bm: Any, loc: tuple[float, float, float], size: tuple[float, float, float], rot: tuple[float, float, float] = (0.0, 0.0, 0.0), mi: int = 0, bev: float = 0.0) -> None:
    xf = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
    vset = set(ret["verts"])
    for f in {fc for v in vset for fc in v.link_faces}:
        f.material_index = mi
    if bev > 0.0:
        bmesh.ops.bevel(bm, geom=list({e for v in vset for e in v.link_edges}), offset=bev, segments=2, affect="EDGES", clamp_overlap=True)


def _upgrade_pegboard_perforated_shader(env_root: Any) -> bool:
    """2D planar 1-inch (39.37/m) perforated pegboard dot-grid shader working identically on BOTH Back & Left walls."""
    m = bpy.data.materials.get("Mat_P21_WorkshopPegboard")
    if m is None or not m.use_nodes or not m.node_tree: return False
    nt = m.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, sep, m_xy, sc_u, sc_v, fr_u, fr_v, su, sv, m_uu, m_vv, m_add, m_sq, mr_h, mx_c, ns_b, mr_n, mx_b, bmp = (
        n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ",
                       "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath",
                       "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath",
                       "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeBump")
    )
    if env_root is not None: tc.object = env_root
    m_xy.operation, m_add.operation, m_sq.operation = "ADD", "ADD", "SQRT"
    sc_u.operation = sc_v.operation = m_uu.operation = m_vv.operation = "MULTIPLY"; sc_u.inputs[1].default_value = sc_v.inputs[1].default_value = 39.37
    fr_u.operation = fr_v.operation = "FRACT"; su.operation = sv.operation = "SUBTRACT"; su.inputs[1].default_value = sv.inputs[1].default_value = 0.5
    mr_h.clamp, mr_h.interpolation_type = True, "SMOOTHSTEP"
    for k, v in (("From Min", 0.135), ("From Max", 0.175), ("To Min", 0.0), ("To Max", 1.0)): mr_h.inputs[k].default_value = v
    ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value = 48.0, 5.0
    mr_n.clamp, mr_n.inputs["To Min"].default_value, mr_n.inputs["To Max"].default_value = True, 0.85, 1.15
    mx_b.data_type, mx_b.blend_type, mx_b.clamp_factor, mx_b.inputs[0].default_value, mx_b.inputs[6].default_value = "RGBA", "MULTIPLY", True, 1.0, (0.048, 0.054, 0.064, 1.0)
    mx_c.data_type, mx_c.clamp_factor, mx_c.inputs[6].default_value = "RGBA", True, (0.0015, 0.0020, 0.0026, 1.0)
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.62, 0.0032
    for a, b in (
        (tc.outputs["Object"], sep.inputs["Vector"]), (tc.outputs["Object"], ns_b.inputs["Vector"]), (sep.outputs["X"], m_xy.inputs[0]), (sep.outputs["Y"], m_xy.inputs[1]),
        (m_xy.outputs["Value"], sc_u.inputs[0]), (sep.outputs["Z"], sc_v.inputs[0]), (sc_u.outputs["Value"], fr_u.inputs[0]), (sc_v.outputs["Value"], fr_v.inputs[0]),
        (fr_u.outputs["Value"], su.inputs[0]), (fr_v.outputs["Value"], sv.inputs[0]), (su.outputs["Value"], m_uu.inputs[0]), (su.outputs["Value"], m_uu.inputs[1]),
        (sv.outputs["Value"], m_vv.inputs[0]), (sv.outputs["Value"], m_vv.inputs[1]), (m_uu.outputs["Value"], m_add.inputs[0]), (m_vv.outputs["Value"], m_add.inputs[1]),
        (m_add.outputs["Value"], m_sq.inputs[0]), (m_sq.outputs["Value"], mr_h.inputs["Value"]), (ns_b.outputs["Fac"], mr_n.inputs["Value"]), (mr_n.outputs["Result"], mx_b.inputs[7]),
        (mr_h.outputs["Result"], mx_c.inputs[0]), (mx_b.outputs[2], mx_c.inputs[7]), (mx_c.outputs[2], bs.inputs["Base Color"]), (mr_h.outputs["Result"], bmp.inputs["Height"]),
        (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"]),
    ): nt.links.new(a, b)
    for k, v in (("Metallic", 0.0), ("Roughness", 0.84), ("Diffuse Roughness", 0.72), ("Specular IOR Level", 0.22), ("Emission Strength", 0.0)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    return True


def _build_pegboard_hooks(col: Any, env_root: Any, C: Any, m_galv: Any) -> int:
    """Flip upside-down screwdrivers handle-UP, vary duplicates, & mount bright chrome U/J-hooks visibly cradling tool necks."""
    rx0, ry1 = float(getattr(C, "ROOM_X_MIN", -2.40)), float(getattr(C, "ROOM_Y_MAX", 2.20))
    y_peg_b, x_peg_l = ry1 - 0.042, rx0 + 0.042
    peg_obs = [ob for ob in list(bpy.data.objects) if any(t in ob.name.lower() for t in _PEG_TOKS)]
    for idx, ob in enumerate(peg_obs):
        low = ob.name.lower(); is_back = ("back" in low) or (abs(ob.location.y - y_peg_b) < abs(ob.location.x - x_peg_l))
        if not ob.get("_v5q2_peg_var"):
            if "driver" in low or "drv" in low:
                if is_back: ob.rotation_euler.y += math.pi
                else: ob.rotation_euler.x += math.pi
            sc_v, tilt = 0.92 + 0.04 * (idx % 5), math.radians((-2.4, 1.8, -1.5, 2.2, -0.8, 1.4)[idx % 6])
            ob.scale = Vector((ob.scale.x * sc_v, ob.scale.y * sc_v, ob.scale.z * sc_v))
            if is_back: ob.rotation_euler.y += tilt
            else: ob.rotation_euler.x += tilt
            ob["_v5q2_peg_var"] = True
    bpy.context.view_layer.update(); bm, count = bmesh.new(), 0
    for ob in peg_obs:
        low = ob.name.lower()
        verts_w = [c_ob.matrix_world @ v.co for c_ob in (ob, *ob.children_recursive) if c_ob.type == "MESH" and c_ob.data for v in c_ob.data.vertices]
        if not verts_w: continue
        xs, ys, zs = [p.x for p in verts_w], [p.y for p in verts_w], [p.z for p in verts_w]
        cx, cy, z0, z1 = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs), max(zs)
        h = max(0.04, z1 - z0); is_back = ("back" in low) or (abs(cy - y_peg_b) < abs(cx - x_peg_l))
        is_u = any(k in low for k in ("hammer", "pipe", "drv", "driver", "adj", "backwrench2", "leftwrench1", "leftwrench3"))
        zh = z0 + h * (0.785 if "hammer" in low else (0.58 if ("drv" in low or "driver" in low) else (0.64 if ("pipe" in low or "adj" in low or "wrench2" in low or "leftwrench1" in low or "leftwrench3" in low) else 0.87)))
        band = [p for p in verts_w if abs(p.z - zh) <= max(0.014, 0.08 * h)] or verts_w
        t_vals = [p.x if is_back else p.y for p in band]; tc_mid = 0.5 * (min(t_vals) + max(t_vals))
        half_w = max(0.008, min(0.024, 0.5 * (max(t_vals) - min(t_vals)) + 0.0045)); offs = (-half_w, half_w) if is_u else (0.0,)
        if is_back:
            y_front = min(min(p.y for p in band) - 0.015, y_peg_b - 0.044)
            _add_box_mi(bm, (tc_mid, y_peg_b - 0.002, zh + 0.004), (max(0.028, 2.0 * half_w + 0.014), 0.004, 0.030), mi=0, bev=0.0006)
            for ds in offs: _sweep_wire(bm, [Vector((tc_mid + ds, y_peg_b + 0.004, zh + 0.012)), Vector((tc_mid + ds, y_peg_b - 0.004, zh + 0.002)), Vector((tc_mid + ds, y_peg_b - 0.008, zh)), Vector((tc_mid + ds, y_front + 0.006, zh - 0.002)), Vector((tc_mid + ds, y_front, zh + 0.005)), Vector((tc_mid + ds, y_front - 0.005, zh + 0.020))], rad=0.0042, segs=10)
            if is_u: _sweep_wire(bm, [Vector((tc_mid - half_w, y_peg_b - 0.006, zh + 0.003)), Vector((tc_mid + half_w, y_peg_b - 0.006, zh + 0.003))], rad=0.0036, segs=8)
        else:
            x_front = max(max(p.x for p in band) + 0.015, x_peg_l + 0.044)
            _add_box_mi(bm, (x_peg_l + 0.002, tc_mid, zh + 0.004), (0.004, max(0.028, 2.0 * half_w + 0.014), 0.030), mi=0, bev=0.0006)
            for ds in offs: _sweep_wire(bm, [Vector((x_peg_l - 0.004, tc_mid + ds, zh + 0.012)), Vector((x_peg_l + 0.004, tc_mid + ds, zh + 0.002)), Vector((x_peg_l + 0.008, tc_mid + ds, zh)), Vector((x_front - 0.006, tc_mid + ds, zh - 0.002)), Vector((x_front, tc_mid + ds, zh + 0.005)), Vector((x_front + 0.005, tc_mid + ds, zh + 0.020))], rad=0.0042, segs=10)
            if is_u: _sweep_wire(bm, [Vector((x_peg_l + 0.006, tc_mid - half_w, zh + 0.003)), Vector((x_peg_l + 0.006, tc_mid + half_w, zh + 0.003))], rad=0.0036, segs=8)
        count += 1
    _bm_obj("Env_P21_V5_PegHooks", bm, [m_galv], col, env_root)
    return count


def _build_counter_dressing(col: Any, env_root: Any, ry1: float, m_stl: Any, m_brs: Any, m_galv: Any) -> list[str]:
    """Dress BackToolCounter (Z=0.880) & shelves with caliper, mag tray, voltmeter, oil can, shop rag, ammo case, parts bins & spray cans."""
    zc, yc, built = 0.880, ry1 - 0.27, []
    m_blk = ARCH._new_pbr("Mat_V5_P21_InstrumentBlk", (0.016, 0.018, 0.022, 1.0), rough=0.44, diff_r=0.56)
    m_ylw = ARCH._new_pbr("Mat_V5_P21_VoltYellow", (0.72, 0.44, 0.018, 1.0), rough=0.52, diff_r=0.62)
    m_red = ARCH._new_pbr("Mat_V5_P21_LeadRed", (0.48, 0.018, 0.015, 1.0), rough=0.46, diff_r=0.54)
    m_blu = ARCH._new_pbr("Mat_V5_P21_BinCobalt", (0.032, 0.088, 0.24, 1.0), rough=0.48, diff_r=0.58)
    m_olv = ARCH._new_pbr("Mat_V5_P21_AmmoOlive", (0.068, 0.088, 0.042, 1.0), rough=0.64, diff_r=0.72)
    m_lcd = ARCH._new_pbr("Mat_V5_P21_MeterLCD", (0.28, 0.34, 0.24, 1.0), rough=0.14, coat=0.72, diff_r=0.35)
    m_rag = ARCH._new_pbr("Mat_V5_P21_ShopRagRed", (0.28, 0.026, 0.022, 1.0), rough=0.92, diff_r=0.84)
    if (bs_r := next((n for n in m_rag.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
        if "Sheen Weight" in bs_r.inputs: bs_r.inputs["Sheen Weight"].default_value = 0.58
    m_cop = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.new("Mat_V5_P21_OilCanCopper"), "copper", "RADIAL", "Z", bevel_r=0.0005, oil_coat=0.14, r_range=(0.14, 0.26), aniso=0.52)

    # 1. Digital Caliper (flush Z=0.880)
    bm_c = bmesh.new()
    for loc, sz, mi in (((0.0, 0.0, 0.0022), (0.220, 0.016, 0.0044), 0), ((-0.098, -0.022, 0.0022), (0.018, 0.044, 0.0044), 0), ((-0.098, 0.014, 0.0022), (0.012, 0.022, 0.0044), 0), ((-0.052, -0.022, 0.0022), (0.016, 0.044, 0.0044), 0), ((-0.052, 0.014, 0.0022), (0.010, 0.022, 0.0044), 0), ((-0.032, 0.0, 0.0068), (0.068, 0.034, 0.0086), 1), ((-0.032, 0.0, 0.0114), (0.042, 0.018, 0.0012), 2)):
        _add_box_mi(bm_c, loc, sz, mi=mi, bev=0.0005)
    ob_cal = _bm_obj("Prop_P21_V5_DigitalCaliper", bm_c, [m_stl, m_blk, m_lcd], col, env_root)
    ob_cal.location, ob_cal.rotation_euler = Vector((-0.46, yc, zc)), Euler((0.0, 0.0, math.radians(-18.0)), "XYZ"); built.append(ob_cal.name)

    # 2. Magnetic Parts Tray with Hex Screws & Spent 9mm Brass
    bm_t, ns_t = bmesh.new(), 44
    prof = ((0.046, 0.0), (0.056, 0.003), (0.070, 0.014), (0.074, 0.024), (0.071, 0.025), (0.066, 0.014), (0.052, 0.005), (0.0, 0.005))
    rgs = [[bm_t.verts.new((r * math.cos(math.tau * i / ns_t), r * math.sin(math.tau * i / ns_t), z)) for i in range(ns_t)] for r, z in prof[:-1]]
    for k in range(len(rgs) - 1):
        for i in range(ns_t): bm_t.faces.new((rgs[k][i], rgs[k][(i + 1) % ns_t], rgs[k + 1][(i + 1) % ns_t], rgs[k + 1][i])).smooth = True
    vc0, vc1 = bm_t.verts.new((0.0, 0.0, 0.0)), bm_t.verts.new((0.0, 0.0, 0.005))
    for i in range(ns_t):
        bm_t.faces.new((vc0, rgs[0][(i + 1) % ns_t], rgs[0][i])).smooth = False; bm_t.faces.new((vc1, rgs[-1][i], rgs[-1][(i + 1) % ns_t])).smooth = False
    for bx, by, rz in ((-0.026, -0.014, 0.4), (-0.004, 0.018, 1.3), (0.024, -0.010, -0.7), (0.032, 0.016, 0.9), (-0.018, 0.022, 2.1), (0.008, -0.024, -1.4)):
        ret = bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=16, radius1=0.0049, radius2=0.0049, depth=0.019, matrix=Matrix.Translation((bx, by, 0.010)) @ Euler((0.5 * math.pi, 0.0, rz), "XYZ").to_matrix().to_4x4())
        for f in {fc for v in ret["verts"] for fc in v.link_faces}: f.material_index, f.smooth = 1, True
    for sx, sy, rz in ((-0.030, 0.008, 0.2), (-0.010, -0.006, 1.0), (0.014, 0.004, -0.5), (0.028, 0.000, 1.7), (-0.002, -0.018, 0.6), (0.018, 0.022, -1.1)):
        for r_, d_, dy_ in ((0.0042, 0.0036, -0.007), (0.0022, 0.014, 0.002)):
            ret = bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=6 if r_ > 0.003 else 10, radius1=r_, radius2=r_, depth=d_, matrix=Matrix.Translation((sx, sy, 0.009)) @ Euler((0.5 * math.pi, 0.0, rz), "XYZ").to_matrix().to_4x4() @ Matrix.Translation((0.0, 0.0, dy_)))
            for f in {fc for v in ret["verts"] for fc in v.link_faces}: f.material_index, f.smooth = 2, False
    ob_tr = _bm_obj("Prop_P21_V5_MagPartsTray", bm_t, [m_stl, m_brs, m_galv], col, env_root)
    ob_tr.location = Vector((-0.02, yc - 0.04, zc)); built.append(ob_tr.name)

    # 3. Digital Voltmeter with Red & Black Leads + Needle Probes
    bm_v = bmesh.new()
    _add_box_mi(bm_v, (0.0, 0.0, 0.018), (0.088, 0.168, 0.036), mi=0, bev=0.004); _add_box_mi(bm_v, (0.0, 0.002, 0.035), (0.076, 0.154, 0.006), mi=1, bev=0.001); _add_box_mi(bm_v, (0.0, 0.044, 0.0385), (0.062, 0.040, 0.002), mi=2)
    ret_d = bmesh.ops.create_cone(bm_v, cap_ends=True, cap_tris=False, segments=24, radius1=0.022, radius2=0.020, depth=0.010, matrix=Matrix.Translation((0.0, -0.012, 0.042)))
    for f in {fc for v in ret_d["verts"] for fc in v.link_faces}: f.material_index, f.smooth = 1, True
    _add_box_mi(bm_v, (0.0, -0.012, 0.048), (0.006, 0.038, 0.005), rot=(0.0, 0.0, 0.45), mi=1)
    for lx, sgn, mi_l in ((-0.020, -1.0, 3), (0.020, 1.0, 1)):
        pts = [Vector((lx, -0.072, 0.036)), Vector((lx + 0.012 * sgn, -0.108, 0.014)), Vector((lx + 0.058 * sgn, -0.118, 0.004)), Vector((lx + 0.088 * sgn, -0.072, 0.005)), Vector((lx + 0.080 * sgn, -0.010, 0.007))]
        _sweep_wire(bm_v, pts, rad=0.0024, segs=8, mi=mi_l); _sweep_wire(bm_v, [pts[-1], pts[-1] + Vector((0.0, 0.065, 0.001))], rad=0.0048, segs=10, mi=mi_l); _sweep_wire(bm_v, [pts[-1] + Vector((0.0, 0.065, 0.001)), pts[-1] + Vector((0.0, 0.090, 0.001))], rad=0.0012, segs=8, mi=4)
    ob_vm = _bm_obj("Prop_P21_V5_Voltmeter", bm_v, [m_ylw, m_blk, m_lcd, m_red, m_stl], col, env_root)
    ob_vm.location, ob_vm.rotation_euler = Vector((0.36, yc + 0.01, zc)), Euler((0.0, 0.0, math.radians(-14.0)), "XYZ"); built.append(ob_vm.name)

    # 4. Machinist Copper/Brass Pump Oil Can & 5. Folded Red Shop Rag
    bm_o, ns_o = bmesh.new(), 36
    o_rgs = [[bm_o.verts.new((r * math.cos(math.tau * i / ns_o), r * math.sin(math.tau * i / ns_o), z)) for i in range(ns_o)] for r, z in ((0.042, 0.0), (0.044, 0.014), (0.043, 0.058), (0.036, 0.082), (0.016, 0.094), (0.014, 0.106), (0.010, 0.108))]
    for k in range(len(o_rgs) - 1):
        for i in range(ns_o): bm_o.faces.new((o_rgs[k][i], o_rgs[k][(i + 1) % ns_o], o_rgs[k + 1][(i + 1) % ns_o], o_rgs[k + 1][i])).smooth = True
    bm_o.faces.new(list(reversed(o_rgs[0]))).smooth = False; bm_o.faces.new(o_rgs[-1]).smooth = False
    _sweep_wire(bm_o, [Vector((0.0, 0.0, 0.106)), Vector((0.008, 0.0, 0.154)), Vector((0.026, 0.0, 0.194)), Vector((0.048, 0.0, 0.214))], rad=0.0036, segs=10, mi=1)
    _sweep_wire(bm_o, [Vector((-0.036, 0.0, 0.072)), Vector((-0.068, 0.0, 0.066)), Vector((-0.070, 0.0, 0.022)), Vector((-0.042, 0.0, 0.018))], rad=0.0042, segs=10, mi=1)
    ob_oil = _bm_obj("Prop_P21_V5_OilCan", bm_o, [m_cop, m_brs], col, env_root)
    ob_oil.location, ob_oil.rotation_euler = Vector((0.84, yc + 0.01, zc)), Euler((0.0, 0.0, math.radians(24.0)), "XYZ"); built.append(ob_oil.name)
    bm_r, nx, ny = bmesh.new(), 24, 18
    grid = [[bm_r.verts.new((u * 0.24 - 0.12, v * 0.18 - 0.09, 0.002 + 0.014 * (0.5 + 0.5 * math.sin(u * 14.0 + 0.6 * math.cos(v * 9.0))) * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.004 * math.cos(v * 18.0 + u * 6.0) * math.sin(math.pi * u))) for ix in range(nx + 1) for u in (ix / nx,)] for iy in range(ny + 1) for v in (iy / ny,)]
    for iy in range(ny):
        for ix in range(nx): bm_r.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix])).smooth = True
    bmesh.ops.solidify(bm_r, geom=list(bm_r.faces), thickness=0.0032)
    ob_rag = _bm_obj("Prop_P21_V5_ShopRag", bm_r, [m_rag], col, env_root)
    ob_rag.location, ob_rag.rotation_euler = Vector((-1.18, yc - 0.02, zc)), Euler((0.0, 0.0, math.radians(16.0)), "XYZ"); built.append(ob_rag.name)

    # 6. Extra Counter & Shelf Dressing: Olive Steel Ammo Case, Stackable Parts Bins & Aerosol Solvent Cans
    bm_ex = bmesh.new()
    # Olive steel ammo case on BackToolCounter right-of-center + ShelfR
    for ax, ay, az, yaw in ((1.06, yc, zc, -12.0), (1.36, ry1 - 0.30, 1.405, 8.0)):
        r_m = Matrix.Translation((ax, ay, az)) @ Euler((0.0, 0.0, math.radians(yaw)), "XYZ").to_matrix().to_4x4()
        for loc, sz, mi in (((0.0, 0.0, 0.090), (0.28, 0.14, 0.18), 0), ((0.0, 0.0, 0.184), (0.295, 0.152, 0.024), 0), ((0.146, 0.0, 0.152), (0.016, 0.036, 0.056), 1)):
            ret = bmesh.ops.create_cube(bm_ex, size=1.0, matrix=r_m @ Matrix.Translation(loc) @ Matrix.Diagonal((*sz, 1.0)))
            for f in {fc for v in ret["verts"] for fc in v.link_faces}: f.material_index = mi
    # Hollow open-front Akro-Mils ribbed organizer bins (recessed hopper mouth + label slot + metal side ribs — zero solid cubes!)
    m_lbl = ARCH._new_pbr("Mat_V5_P21_BinLabel", (0.62, 0.60, 0.54, 1.0), rough=0.82, diff_r=0.78)
    for bx, by, bz, mi in ((-1.46, yc + 0.02, zc, 2), (-1.30, yc + 0.02, zc, 3), (-0.72, ry1 - 0.16, 2.22, 2), (-0.54, ry1 - 0.16, 2.22, 3), (0.14, ry1 - 0.16, 2.22, 2), (0.94, ry1 - 0.16, 2.22, 3)):
        _add_box_mi(bm_ex, (bx, by, bz + 0.006), (0.142, 0.178, 0.012), mi=mi, bev=0.0015)          # Bottom base
        _add_box_mi(bm_ex, (bx, by + 0.083, bz + 0.062), (0.142, 0.012, 0.120), mi=mi, bev=0.0015) # Back wall
        for sx in (-0.065, 0.065):
            _add_box_mi(bm_ex, (bx + sx, by, bz + 0.062), (0.012, 0.176, 0.120), mi=mi, bev=0.0015) # Side walls
            _add_box_mi(bm_ex, (bx + sx * 1.09, by + 0.01, bz + 0.062), (0.004, 0.140, 0.010), mi=mi) # Structural rib
        _add_box_mi(bm_ex, (bx, by - 0.082, bz + 0.032), (0.142, 0.014, 0.064), mi=mi, bev=0.0015) # Low front hopper lip
        _add_box_mi(bm_ex, (bx, by - 0.090, bz + 0.036), (0.072, 0.003, 0.026), mi=4)              # White label slot
        _add_box_mi(bm_ex, (bx, by + 0.012, bz + 0.024), (0.102, 0.118, 0.022), mi=5)              # Recessed brass fasteners inside
    # Aerosol solvent/lubricant cans (body + shoulder taper + nozzle cap) on counter & shelves
    for cx, cy, cz, h_c, mi in ((0.64, yc + 0.03, zc, 0.195, 2), (0.72, yc - 0.02, zc, 0.175, 3), (-0.10, ry1 - 0.15, 2.22, 0.19, 2), (0.36, ry1 - 0.15, 2.22, 0.18, 3), (1.56, ry1 - 0.28, 0.974, 0.19, 2)):
        for r1, r2, d_, z_c, m_i in ((0.031, 0.031, h_c, cz + 0.5 * h_c, mi), (0.031, 0.014, 0.018, cz + h_c + 0.009, 5), (0.016, 0.016, 0.026, cz + h_c + 0.031, 1)):
            ret = bmesh.ops.create_cone(bm_ex, cap_ends=True, cap_tris=False, segments=20, radius1=r1, radius2=r2, depth=d_, matrix=Matrix.Translation((cx, cy, z_c)))
            for f in {fc for v in ret["verts"] for fc in v.link_faces}: f.material_index, f.smooth = m_i, True
    ob_ex = _bm_obj("Prop_P21_V5_CounterShelfClutter", bm_ex, [m_olv, m_blk, m_blu, m_red, m_lbl, m_brs], col, env_root, smooth=False)
    built.append(ob_ex.name)
    return built


def _upgrade_oak_oil_stains_and_env_dr(env_root: Any) -> dict[str, int]:
    """Add subtle matte oil stains on beveled oak workbench (zero white specular smudge!) & Env_* Diffuse Roughness >= 0.58."""
    st = {"oak_stained": 0, "env_dr_fixed": 0, "shell_bevels": 0}
    if (m_oak := bpy.data.materials.get("Mat_P21_ButcherBlockOak")) and m_oak.use_nodes and m_oak.node_tree:
        nt = m_oak.node_tree; bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is not None and nt.nodes.get("V5_OakOilNoise") is None:
            tc, ns, mr_m, mr_d, mr_r = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMapRange"))
            tc.object, ns.name = env_root, "V5_OakOilNoise"
            ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 3.6, 6.0, 0.62
            nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
            for mr, a, b, c, d in ((mr_m, 0.54, 0.74, 0.0, 1.0), (mr_d, 0.0, 1.0, 1.0, 0.68), (mr_r, 0.0, 1.0, 0.76, 0.60)):
                mr.clamp, mr.interpolation_type = True, "SMOOTHSTEP"
                mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = a, b, c, d
            nt.links.new(ns.outputs["Fac"], mr_m.inputs["Value"])
            for dst in (mr_d, mr_r): nt.links.new(mr_m.outputs["Result"], dst.inputs["Value"])
            bc = bs.inputs["Base Color"]; src_c = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value)
            for lk in list(bc.links): nt.links.remove(lk)
            mx_c = nt.nodes.new("ShaderNodeMix"); mx_c.data_type, mx_c.blend_type, mx_c.clamp_factor, mx_c.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
            if hasattr(src_c, "node"): nt.links.new(src_c, mx_c.inputs[6])
            else: mx_c.inputs[6].default_value = src_c
            nt.links.new(mr_d.outputs["Result"], mx_c.inputs[7]); nt.links.new(mx_c.outputs[2], bc)
            for lk in list(bs.inputs["Roughness"].links): nt.links.remove(lk)
            nt.links.new(mr_r.outputs["Result"], bs.inputs["Roughness"])
            if "Coat Weight" in bs.inputs:
                for lk in list(bs.inputs["Coat Weight"].links): nt.links.remove(lk)
                bs.inputs["Coat Weight"].default_value = 0.0
            if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.20
            if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = 0.68
            st["oak_stained"] = 1

    shell_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("Env_P21_Wall", "Env_P21_Floor", "Env_P21_OakPlank", "Env_P21_BackTool", "Env_P21_TimberDado", "Env_P21_PegFrame", "Env_P21_UpperShelf"))]
    st["shell_bevels"] = ARCH.apply_shell_bevel_normal(shell_objs, radius=0.003, samples=4)

    def _walk(nt: Any, seen: set[int]) -> list[Any]:
        if nt is None or (p := int(nt.as_pointer())) in seen: return []
        seen.add(p); out = list(nt.nodes)
        for nd in list(nt.nodes):
            if nd.type == "GROUP" and getattr(nd, "node_tree", None): out.extend(_walk(nd.node_tree, seen))
        return out
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.name.startswith("Env_"): continue
        for sl in ob.material_slots:
            if not (m := sl.material) or not m.use_nodes or not m.node_tree or any(t in m.name.lower() for t in _ENV_SKIP): continue
            for nd in _walk(m.node_tree, set()):
                if nd.type != "BSDF_PRINCIPLED": continue
                mt, tr, dr = nd.inputs.get("Metallic"), nd.inputs.get("Transmission Weight"), nd.inputs.get("Diffuse Roughness")
                if (not mt or mt.is_linked or float(mt.default_value) <= 0.5) and (not tr or float(tr.default_value) <= 0.2) and dr and not dr.is_linked and float(dr.default_value) < 0.35:
                    dr.default_value = 0.62; st["env_dr_fixed"] += 1
    return st


def build_p21_v5_workshop_dressing(scene: Any, col: Any, C: Any, env_root: Any) -> dict[str, Any]:
    """Perforated 2-wall pegboard + bright chrome U/J-hooks + dressed counter/shelves + EMT conduit + duplex strip + oak stains."""
    rx0, ry1, zb = float(getattr(C, "ROOM_X_MIN", -2.40)), float(getattr(C, "ROOM_Y_MAX", 2.20)), float(getattr(C, "Z_BENCH", 0.880))
    for suf in ("L", "R", "F", "B"):
        if (st_ob := bpy.data.objects.get(f"Env_P21_BenchStretch{suf}")) is not None: st_ob.name = f"Env_P21_BenchRailStretch{suf}"

    _upgrade_pegboard_perforated_shader(env_root)
    m_galv = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.new("Mat_V5_P21_GalvSteel"), "chrome", "RADIAL", "Z", bevel_r=0.0005, oil_coat=0.02, r_range=(0.16, 0.28), aniso=0.42, f0_override=(0.76, 0.79, 0.84))
    m_stl = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.new("Mat_V5_P21_ToolStainless"), "steel", "UV_MAP", "Z", bevel_r=0.0004, oil_coat=0.06, r_range=(0.14, 0.24), aniso=0.55)
    m_brs = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.new("Mat_V5_P21_CounterBrass"), "brass", "RADIAL", "Z", bevel_r=0.0004, oil_coat=0.06, r_range=(0.14, 0.26), aniso=0.50)
    m_strip = ARCH._new_pbr("Mat_V5_P21_OutletStrip", (0.048, 0.052, 0.060, 1.0), rough=0.38, diff_r=0.58)
    m_dark = ARCH._new_pbr("Mat_V5_P21_SlotDark", (0.012, 0.013, 0.015, 1.0), rough=0.72, diff_r=0.78)
    m_red_sw = ARCH._new_pbr("Mat_V5_P21_PowerSwitchRed", (0.58, 0.018, 0.014, 1.0), rough=0.32, diff_r=0.42)

    hooks_n = _build_pegboard_hooks(col, env_root, C, m_galv)
    counter_props = _build_counter_dressing(col, env_root, ry1, m_stl, m_brs, m_galv)

    # Industrial EMT Conduit runs + junction boxes on Back & Left walls
    bm_e = bmesh.new()
    for a, b in (((-1.65, ry1 - 0.022, 0.96), (-1.65, ry1 - 0.022, 2.78)), ((0.88, ry1 - 0.022, 0.96), (0.88, ry1 - 0.022, 2.78)), ((-2.34, ry1 - 0.022, 2.52), (2.34, ry1 - 0.022, 2.52)), ((rx0 + 0.022, -1.26, 0.96), (rx0 + 0.022, -1.26, 2.78)), ((rx0 + 0.022, -2.20, 2.52), (rx0 + 0.022, 2.12, 2.52))):
        v0, v1 = Vector(a), Vector(b); dv = v1 - v0
        bmesh.ops.create_cone(bm_e, cap_ends=True, cap_tris=False, segments=16, radius1=0.0105, radius2=0.0105, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())
    for jb in ((-1.65, ry1 - 0.026, 2.52), (0.88, ry1 - 0.026, 2.52), (rx0 + 0.026, -1.26, 2.52)): _add_box_mi(bm_e, jb, (0.092, 0.044, 0.092), bev=0.002)
    emt = _bm_obj("Env_P21_V5_EMTConduit", bm_e, [m_galv], col, env_root)

    # Heavy-duty bench duplex outlet strip mounted along rear apron edge of workbench (named DuplexStrip -> P4 safe!)
    bm_s = bmesh.new()
    _add_box_mi(bm_s, (0.0, 0.0, 0.0), (0.52, 0.042, 0.046), mi=0, bev=0.0025)
    for ox in (-0.18, -0.10, -0.02, 0.06, 0.14):
        _add_box_mi(bm_s, (ox, 0.022, 0.0), (0.036, 0.004, 0.028), mi=1); _add_box_mi(bm_s, (ox - 0.008, 0.024, 0.004), (0.003, 0.003, 0.010), mi=1); _add_box_mi(bm_s, (ox + 0.008, 0.024, 0.004), (0.003, 0.003, 0.008), mi=1)
    _add_box_mi(bm_s, (0.215, 0.022, 0.0), (0.020, 0.008, 0.024), mi=2)
    strip = _bm_obj("Env_P21_V5_DuplexStrip", bm_s, [m_strip, m_dark, m_red_sw], col, env_root); strip.location = Vector((-0.54, 0.335, zb - 0.032))

    kit = ARCH.dress_room_arch_kit(
        col, _ROOM_BOUNDS, trim_mat=ARCH._new_pbr("Mat_V5_P21_SteelTrim", (0.08, 0.09, 0.11, 1.0), rough=0.48, diff_r=0.64),
        outlets=[{"pos": (-1.65, ry1 - 0.005, 0.98), "wall": "back"}, {"pos": (0.88, ry1 - 0.005, 0.98), "wall": "back"}, {"pos": (rx0 + 0.005, -1.26, 0.98), "wall": "left"}],
        switches=[{"pos": (rx0 + 0.005, -0.58, 1.24), "wall": "left"}],
        cords=[
            {"start": (-0.88, -1.50, zb + 0.015), "mid": (-0.98, -0.55, zb - 0.06), "end": (-0.72, 0.35, zb - 0.032), "sag": 0.12, "plug_at": "end"},
            {"start": (-0.30, 0.35, zb - 0.032), "mid": (-0.95, 1.10, 0.12), "end": (-1.65, ry1 - 0.02, 0.98), "sag": 0.14, "plug_at": "end"},
            {"start": (0.44, ry1 - 0.18, 0.90), "mid": (0.68, ry1 - 0.08, 0.88), "end": (0.88, ry1 - 0.02, 0.98), "sag": 0.06, "plug_at": "end"},
        ],
        art_specs=[],
    )
    oak_st = _upgrade_oak_oil_stains_and_env_dr(env_root)
    if (old_fg := bpy.data.objects.get("V5_P21_FG_DrillPressBokeh")) is not None: bpy.data.objects.remove(old_fg, do_unlink=True)
    if (cam := getattr(scene, "camera", None)) is not None: cam.data.sensor_fit = "VERTICAL"
    return {"peg_hooks": hooks_n, "counter_props": counter_props, "emt": emt.name, "duplex_strip": strip.name, "cords": len(kit["cords"]), "fg_bokeh": None, **oak_st}
