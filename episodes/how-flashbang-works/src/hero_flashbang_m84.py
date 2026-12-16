"""hero_flashbang_m84.py — Pure-BMesh CNC Cutaway M84, Machined Pull Ring, Magnesium Core & Beat-4 Grounding (<= 350 lines)."""
from __future__ import annotations
import math
from pathlib import Path
from typing import Any
import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import flashbang_contract as C
import studio_animation as SA

_ASSETS_DIR, _GLB_CENTER_OFFSET = Path(__file__).resolve().parents[1] / "assets", Vector((0.0088, -0.0115, -0.0544))

def _add_edge_split(obj: Any, angle_deg: float = 34.0) -> None:
    mod = obj.modifiers.get("EdgeSplit") or obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.use_edge_angle, mod.split_angle = True, math.radians(angle_deg)

def _link_mesh(name: str, bm: Any, col: Any, mats_list: list[Any], parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), edge_split: bool = False) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    me.update(); obj = bpy.data.objects.new(name, me); obj.location = loc
    if parent is not None: obj.parent = parent
    if edge_split: _add_edge_split(obj, 34.0)
    col.objects.link(obj); return obj

def _make_highlight_copy(base_mat: Any, name: str, em_rgb: tuple[float, float, float]) -> tuple[Any, Any]:
    mat = base_mat.copy(); mat.name = name
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None and "Emission Strength" in bsdf.inputs:
        if "Emission Color" in bsdf.inputs: bsdf.inputs["Emission Color"].default_value = (*em_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.0; return mat, bsdf.inputs["Emission Strength"]
    return mat, None

def _keyframe_pulse(sock: Any, f_in: int, f_pk: int, f_out: int, peak: float) -> None:
    if sock is None: return
    for f, v in ((1, 0.0), (f_in, 0.0), (f_pk, peak), (f_out, 0.0), (C.TOTAL_FRAMES, 0.0)):
        sock.default_value = float(v); sock.keyframe_insert("default_value", frame=f)

def _add_cnc_cut_caps(bm: Any, x_half: float, z0: float, z1: float, cap_mi: int) -> None:
    for sx in (-1.0, 1.0):
        x = sx * x_half
        vs = (bm.verts.new((x, -0.0145, z0)), bm.verts.new((x, -0.0062, z0)), bm.verts.new((x, -0.0062, z1)), bm.verts.new((x, -0.0145, z1)))
        bm.faces.new(vs if sx > 0 else (vs[0], vs[3], vs[2], vs[1])).material_index = cap_mi
    bm.faces.new((bm.verts.new((-x_half, -0.0195, z0)), bm.verts.new((x_half, -0.0195, z0)), bm.verts.new((x_half, -0.0154, z0)), bm.verts.new((-x_half, -0.0154, z0)))).material_index = cap_mi


def _bisect_box_cutaway(src: Any, root: Any, box: tuple[float, float, float, float, float], keep_inside: bool, name: str, col: Any, parent: Any, mat_outer: Any, mat_cut: Any, add_caps: bool = False) -> Any:
    """Pure bmesh planar-bisect CNC cutaway with crisp 34-deg EdgeSplit machined normals."""
    x0, x1, y_cut, z0, z1 = box
    bm = bmesh.new(); bm.from_mesh(src.data)
    bmesh.ops.transform(bm, matrix=root.matrix_world.inverted() @ src.matrix_world, verts=list(bm.verts))
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-4)
    for p_co, p_no in ((Vector((x0, 0, 0)), Vector((1, 0, 0))), (Vector((x1, 0, 0)), Vector((1, 0, 0))), (Vector((0, y_cut, 0)), Vector((0, 1, 0))), (Vector((0, 0, z0)), Vector((0, 0, 1))), (Vector((0, 0, z1)), Vector((0, 0, 1)))):
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        if geom: bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=p_co, plane_no=p_no, clear_inner=False, clear_outer=False)
    for f in bm.faces: f.material_index = 0
    to_del = [f for f in bm.faces if ((not ((x0 < f.calc_center_median().x < x1) and (f.calc_center_median().y < y_cut) and (z0 < f.calc_center_median().z < z1))) if keep_inside else ((x0 < f.calc_center_median().x < x1) and (f.calc_center_median().y < y_cut) and (z0 < f.calc_center_median().z < z1)))]
    if to_del: bmesh.ops.delete(bm, geom=to_del, context="FACES")
    loose_v = [v for v in bm.verts if not v.link_faces]
    if loose_v: bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    if add_caps and not keep_inside: _add_cnc_cut_caps(bm, x1, z0, min(z1, 0.0542), cap_mi=1)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _link_mesh(name, bm, col, [mat_outer, mat_cut], parent=parent, edge_split=True)


def _build_c_channel(name: str, r_out: float, r_in: float, h: float, a0_deg: float, a1_deg: float, segs: int, mats_list: list[Any], col: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    bm = bmesh.new()
    for i in range(segs + 1):
        ang = math.radians(a0_deg + (a1_deg - a0_deg) * (i / segs)); ca, sa = math.cos(ang), math.sin(ang)
        for rad, zz in ((r_out, -h * 0.5), (r_out, h * 0.5), (r_in, h * 0.5), (r_in, -h * 0.5)): bm.verts.new((rad * ca, rad * sa, zz))
    bm.verts.ensure_lookup_table()
    for k in range(segs):
        b0, b1 = k * 4, (k + 1) * 4
        for j in range(4):
            jn = (j + 1) % 4; bm.faces.new((bm.verts[b0 + j], bm.verts[b1 + j], bm.verts[b1 + jn], bm.verts[b0 + jn])).material_index = 0
    cap_mi, e = (1 if len(mats_list) > 1 else 0), segs * 4
    bm.faces.new((bm.verts[0], bm.verts[3], bm.verts[2], bm.verts[1])).material_index = cap_mi
    bm.faces.new((bm.verts[e], bm.verts[e + 1], bm.verts[e + 2], bm.verts[e + 3])).material_index = cap_mi
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _link_mesh(name, bm, col, mats_list, parent=parent, loc=loc, edge_split=True)


def _build_stencil_mesh(name: str, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    """Crisp 3D extruded bevel stencil 'M84 // GOYAL S MO' (`size=0.0030`) on solid upper hex collar."""
    curve = bpy.data.curves.new(f"{name}_Font", type="FONT")
    curve.body, curve.align_x, curve.align_y = "M84\nGOYAL S MO", "CENTER", "CENTER"
    curve.size, curve.space_line, curve.space_character = 0.0030, 1.08, 1.02
    curve.extrude, curve.bevel_depth, curve.bevel_resolution = 0.00030, 0.00005, 1
    tmp = bpy.data.objects.new(f"{name}_Tmp", curve); col.objects.link(tmp); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.name = f"{name}_Mesh"; me.materials.append(mat)
    bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.curves.remove(curve)
    obj = bpy.data.objects.new(name, me); obj.parent, obj.location, obj.visible_shadow = parent, loc, False
    obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ"); col.objects.link(obj); return obj


def _build_machined_pull_pin(pin_piv: Any, col: Any, mat: Any) -> list[Any]:
    """Stamped flat steel ring-pull (rectangular cross-section R=13mm, w=2.2mm, t=1.2mm) + cotter pin."""
    bm_r, r_maj, u_s = bmesh.new(), 0.0130, 56
    prof = ((-0.0011, -0.0006), (0.0011, -0.0006), (0.0011, 0.0006), (-0.0011, 0.0006))
    for i in range(u_s):
        u = 2.0 * math.pi * i / u_s; cu, su = math.cos(u), math.sin(u)
        for dr, dy in prof: bm_r.verts.new(((r_maj + dr) * cu, dy, (r_maj + dr) * su))
    bm_r.verts.ensure_lookup_table()
    for i in range(u_s):
        ni = (i + 1) % u_s
        for j in range(4):
            nj = (j + 1) % 4; bm_r.faces.new((bm_r.verts[i * 4 + j], bm_r.verts[ni * 4 + j], bm_r.verts[ni * 4 + nj], bm_r.verts[i * 4 + nj]))
    bmesh.ops.bevel(bm_r, geom=list(bm_r.edges), offset=0.00018, segments=2, affect="EDGES")
    bmesh.ops.recalc_face_normals(bm_r, faces=list(bm_r.faces))
    ring = _link_mesh("M84_Stamped_PullRing", bm_r, col, [mat], parent=pin_piv, loc=(-0.025, -0.007, 0.066), edge_split=True)
    ring.rotation_euler = Euler((math.radians(14.0), 0.0, math.radians(-35.0)), "XYZ")
    bm_c, rot_y = bmesh.new(), Matrix.Rotation(math.radians(90.0), 4, "Y")
    bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=16, radius1=0.0013, radius2=0.0012, depth=0.026, matrix=Matrix.Translation((0.0, 0.0, 0.0008)) @ rot_y)
    bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=16, radius1=0.0012, radius2=0.0011, depth=0.025, matrix=Matrix.Translation((0.0, 0.0, -0.0008)) @ rot_y)
    bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=0.0024, matrix=Matrix.Translation((-0.0135, 0.0, 0.0)))
    return [ring, _link_mesh("M84_Machined_CotterPin", bm_c, col, [mat], parent=pin_piv, loc=(-0.003, -0.005, 0.066), edge_split=True)]


def _build_internal_fuze_and_core(root: Any, col: Any, mats: dict[str, Any], delay_hl_mat: Any) -> dict[str, Any]:
    """Machined M201A1 striker, primer, brass C-channel delay column, pressed-powder heap, subdiv-5 molten Mg core & 14 sparks."""
    striker_piv = bpy.data.objects.new("M84_Striker_Pivot", None); striker_piv.parent, striker_piv.location = root, (0.0072, 0.0, 0.064); col.objects.link(striker_piv)
    bm_st = bmesh.new()
    bmesh.ops.create_cube(bm_st, size=1.0, matrix=Matrix.Rotation(math.radians(44.0), 4, "Y") @ Matrix.Translation((-0.0076, 0.0, 0.0)) @ Matrix.Diagonal((0.0152, 0.0052, 0.0040, 1.0)))
    bmesh.ops.create_cone(bm_st, cap_ends=True, cap_tris=False, segments=24, radius1=0.0024, radius2=0.0024, depth=0.0076, matrix=Matrix.Rotation(math.radians(90.0), 4, "X"))
    bmesh.ops.bevel(bm_st, geom=list(bm_st.edges), offset=0.00045, segments=2, affect="EDGES")
    striker = _link_mesh("M84_Internal_Striker", bm_st, col, [delay_hl_mat], parent=striker_piv, edge_split=True)

    bm_pr = bmesh.new(); bmesh.ops.create_cone(bm_pr, cap_ends=True, cap_tris=False, segments=28, radius1=0.0046, radius2=0.0042, depth=0.0042)
    primer = _link_mesh("M84_Internal_Primer", bm_pr, col, [delay_hl_mat], parent=root, loc=(0.0, 0.0, 0.053), edge_split=True)
    delay_tube = _build_c_channel("M84_Delay_Column_Housing", 0.0056, 0.0034, 0.054, -30.0, 210.0, 28, [delay_hl_mat, mats["m84_cut"]], col, root, (0.0, 0.0, 0.025))
    bm_pw = bmesh.new(); bmesh.ops.create_cone(bm_pw, cap_ends=True, cap_tris=False, segments=24, radius1=0.0030, radius2=0.0030, depth=0.050, matrix=Matrix.Translation((0.0, 0.0, 0.025)))
    delay_powder = _link_mesh("M84_Delay_Powder_Train", bm_pw, col, [mats["mg_powder"]], parent=root)

    # Flush-packed flash powder embedded 0.3mm into submunition floor & +10% radius into inner alu wall (ZERO void gaps!)
    bm_flr = bmesh.new()
    bmesh.ops.create_cone(bm_flr, cap_ends=True, cap_tris=False, segments=40, radius1=0.0144, radius2=0.0144, depth=0.0028, matrix=Matrix.Translation((0.0, 0.0, -0.0398)))
    sub_floor = _link_mesh("M84_Submunition_Floor", bm_flr, col, [mats["alu_core"]], parent=root, edge_split=True)

    bm_bed, nz_b, na_b, rings_b = bmesh.new(), 22, 48, []
    def _men_z(xx: float, yy: float) -> float:
        rc = math.hypot(xx, yy - 0.0018)
        return 0.0167 + 0.0026 * math.exp(-((rc / 0.0095) ** 2)) + 0.00028 * math.sin(xx * 680.0 + yy * 540.0)
    for iz in range(nz_b + 1):
        t = iz / nz_b; z = -0.0243 + 0.0410 * t; top_w = C.smoothstep(0.86, 1.0, t)
        row = []
        for ia in range(na_b):
            a = 2.0 * math.pi * ia / na_b; x, y = 0.0138 * math.cos(a), 0.0138 * math.sin(a)
            if y < -0.0030: y = -0.0030 + 0.00014 * math.sin(x * 920.0 + z * 780.0)
            row.append(bm_bed.verts.new((x, y, C.lerp(z, _men_z(x, y), top_w))))
        rings_b.append(row)
    for iz in range(nz_b):
        for ia in range(na_b): na = (ia + 1) % na_b; bm_bed.faces.new((rings_b[iz][ia], rings_b[iz][na], rings_b[iz + 1][na], rings_b[iz + 1][ia]))
    bm_bed.faces.new(list(reversed(rings_b[0])))
    cap_prev = rings_b[-1]
    for kr in range(1, 5):
        s_in = 1.0 - kr / 5.0
        c_row = [bm_bed.verts.new((v.co.x * s_in, C.lerp(0.0022, v.co.y, s_in), _men_z(v.co.x * s_in, C.lerp(0.0022, v.co.y, s_in)))) for v in rings_b[-1]]
        for ia in range(na_b): na = (ia + 1) % na_b; bm_bed.faces.new((cap_prev[ia], cap_prev[na], c_row[na], c_row[ia]))
        cap_prev = c_row
    v_apex = bm_bed.verts.new((0.0, 0.0022, _men_z(0.0, 0.0022) + 0.0002))
    for ia in range(na_b): na = (ia + 1) % na_b; bm_bed.faces.new((cap_prev[ia], cap_prev[na], v_apex))
    for gi in range(60):
        ga = gi * 2.39996; gr = 0.0112 * math.sqrt((gi + 0.5) / 60.0)
        gx, gy = gr * math.cos(ga), max(-0.0026, gr * math.sin(ga) + 0.0018)
        if math.hypot(gx, gy) > 0.0126: continue
        rad_g = 0.00034 + 0.00028 * abs(math.sin(gi * 3.71))
        rot_g = Euler((gi * 1.1, gi * 1.7, gi * 2.3), "XYZ").to_matrix().to_4x4()
        bmesh.ops.create_icosphere(bm_bed, subdivisions=1, radius=rad_g, matrix=Matrix.Translation((gx, gy, _men_z(gx, gy) + rad_g * 0.42)) @ rot_g @ Matrix.Diagonal((1.15, 0.85, 0.72, 1.0)))
    bmesh.ops.recalc_face_normals(bm_bed, faces=list(bm_bed.faces))
    mg_bed = _link_mesh("M84_Magnesium_Powder_Bed", bm_bed, col, [mats["mg_powder"]], parent=root, loc=(0.0, 0.0, -0.0145), edge_split=True)

    bm_em = bmesh.new(); bmesh.ops.create_icosphere(bm_em, subdivisions=4, radius=0.0044)
    ember = _link_mesh("M84_Fuse_Ember", bm_em, col, [mats["fuse_spark"]], parent=root, loc=(0.0, -0.002, 0.052)); ember.visible_shadow = False
    ld_sp = bpy.data.lights.new("Light_Fuse_Spark", type="POINT"); ld_sp.color, ld_sp.energy, ld_sp.shadow_soft_size = (1.0, 0.64, 0.16), 0.0, 0.006
    l_sp = bpy.data.objects.new("Light_Fuse_Spark", ld_sp); l_sp.parent, l_sp.location = root, (0.0, -0.008, 0.052); col.objects.link(l_sp)

    # Multi-shell feathered volumetric combustion core (nested incandescent gas shells) + 3 rising plasma wisps inside chamber
    bm_mg = bmesh.new()
    for rad_s, z_sc, amp_s, ph_s in ((0.0076, 1.55, 0.10, 0.0), (0.0112, 1.78, 0.14, 1.4), (0.0142, 2.05, 0.18, 2.7)):
        res = bmesh.ops.create_icosphere(bm_mg, subdivisions=4, radius=rad_s)
        for v in res["verts"]:
            v.co.z *= z_sc; v.co *= 1.0 + amp_s * math.sin(v.co.x * 230.0 + v.co.y * 195.0 + ph_s) * math.cos(v.co.z * 170.0 - ph_s)
    mg_core = _link_mesh("M84_Magnesium_Core_Glow", bm_mg, col, [mats["magnesium_flash"]], parent=root, loc=(0.0, -0.003, -0.012)); mg_core.visible_shadow = False
    bm_ws = bmesh.new()
    for wi, (ox, oy, z0, ht, r0, r1, twist) in enumerate((
        (-0.0042, -0.0035, -0.024, 0.054, 0.0052, 0.0022, 1.2),
        ( 0.0046, -0.0030, -0.022, 0.058, 0.0048, 0.0019, -1.5),
        ( 0.0004, -0.0052, -0.018, 0.062, 0.0058, 0.0024, 0.8),
    )):
        nwz, nwa, w_rings = 22, 18, []
        for iz in range(nwz + 1):
            tw = iz / nwz; zw = z0 + ht * tw
            rw = C.lerp(r0, r1, tw ** 0.85) * (0.72 + 0.42 * math.sin(math.pi * tw))
            cx = ox + 0.0032 * math.sin(tw * 4.4 + twist) * tw; cy = oy + 0.0022 * math.cos(tw * 3.8 + wi) * tw
            w_rings.append([bm_ws.verts.new((cx + rw * math.cos(2.0 * math.pi * ia / nwa), cy + rw * math.sin(2.0 * math.pi * ia / nwa), zw)) for ia in range(nwa)])
        for iz in range(nwz):
            for ia in range(nwa): na_w = (ia + 1) % nwa; bm_ws.faces.new((w_rings[iz][ia], w_rings[iz][na_w], w_rings[iz + 1][na_w], w_rings[iz + 1][ia]))
    bmesh.ops.recalc_face_normals(bm_ws, faces=list(bm_ws.faces))
    mg_wisp = _link_mesh("M84_Magnesium_FlameWisps", bm_ws, col, [mats["magnesium_wisp"]], parent=root, loc=(0.0, 0.0, 0.0)); mg_wisp.visible_shadow = False
    mg_sparks: list[Any] = []
    for si in range(54):
        bm_s = bmesh.new(); bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=0.00068)
        sp = _link_mesh(f"M84_MgSpark_{si:02d}", bm_s, col, [mats["mg_spark"]], parent=root); sp.visible_shadow = False; mg_sparks.append(sp)
    ld_mg = bpy.data.lights.new("Light_M84_7MCd_Flash", type="POINT"); ld_mg.color, ld_mg.energy, ld_mg.shadow_soft_size = (1.0, 0.40, 0.03), 0.0, 0.008
    l_mg = bpy.data.objects.new("Light_M84_7MCd_Flash", ld_mg); l_mg.parent, l_mg.location = root, (0.0, -0.004, -0.008)
    if hasattr(l_mg, "visible_camera"): l_mg.visible_camera = False
    col.objects.link(l_mg)
    bm_sr = bmesh.new()
    for i in range(48):
        a0 = 2.0 * math.pi * i / 48
        bm_sr.verts.new((0.0238 * math.cos(a0), 0.0238 * math.sin(a0), -0.0020)); bm_sr.verts.new((0.0238 * math.cos(a0), 0.0238 * math.sin(a0), 0.0020))
    bm_sr.verts.ensure_lookup_table()
    for i in range(48):
        j = (i + 1) % 48; bm_sr.faces.new((bm_sr.verts[i * 2], bm_sr.verts[j * 2], bm_sr.verts[j * 2 + 1], bm_sr.verts[i * 2 + 1]))
    bmesh.ops.recalc_face_normals(bm_sr, faces=list(bm_sr.faces))
    stress_ring = _link_mesh("M84_Steel_Intact_Pulse", bm_sr, col, [mats["fuse_spark"]], parent=root, loc=(0.0, 0.0, -0.002)); stress_ring.visible_shadow = False
    import hero_flashbang_vfx as HVFX
    return {"striker_piv": striker_piv, "striker": striker, "primer": primer, "delay_tube": delay_tube, "delay_powder": delay_powder, "sub_floor": sub_floor, "mg_bed": mg_bed, "ember": ember, "light_spark": l_sp, "mg_core": mg_core, "mg_wisp": mg_wisp, "mg_sparks": mg_sparks, "light_flash": l_mg, "stress_ring": stress_ring, "smokes": HVFX.build_beat4_post_smoke(col, mats)}


def _animate_m84_mechanics(parts: dict[str, Any], internal: dict[str, Any], mats: dict[str, Any], hl_socks: dict[str, Any]) -> None:
    """Keyframe pin yank, spoon ping-off, striker, fuse burn, Mg core/wisps/sparks, cutaway seal & Beat-4 grounding."""
    root = parts["root"]
    b4_rot, z_rot = Euler((math.radians(90.0), math.radians(18.0), math.radians(-26.0)), "XYZ"), Euler((0.0, 0.0, 0.0), "XYZ")
    for f, loc, rot, sc in ((1, C.GRENADE_POS, z_rot, 1.0), (1033, C.GRENADE_POS, z_rot, 1.0), (1650, C.GRENADE_POS, z_rot, 1.0), (1651, C.M84_BEAT4_POS, b4_rot, 1.42), (C.TOTAL_FRAMES, C.M84_BEAT4_POS, b4_rot, 1.42)):
        root.location, root.rotation_euler, root.scale = loc, rot, (sc, sc, sc)
        root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f); root.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(root, interp="CONSTANT")
    _keyframe_pulse(hl_socks.get("pin"), 42, 75, 118, 2.2); _keyframe_pulse(hl_socks.get("lever"), 122, 152, 196, 1.8); _keyframe_pulse(hl_socks.get("delay"), 188, 290, 382, 0.85)
    pin_piv = parts["pin_pivot"]
    for f in sorted({1, 55, 57, 68, 75, 86, 102, 114, 140, 175, C.TOTAL_FRAMES}):
        dx = C.pin_pull_offset_x(float(f)) * 0.68
        pin_piv.location, pin_piv.rotation_euler = (dx, dx * 0.16, -dx * 0.06), Euler((0.0, math.radians(-dx * 80.0), math.radians(dx * 95.0)), "XYZ")
        pin_piv.keyframe_insert("location", frame=f); pin_piv.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(pin_piv, interp="BEZIER", handle_type="AUTO_CLAMPED")
    for obj in parts["pin_objs"]: SA.keyframe_visibility(obj, [(1, 185)], total_frames=C.TOTAL_FRAMES)
    lever_piv = parts["lever_pivot"]
    for f in sorted(set([1, 139, 141] + list(range(142, 236, 3)) + [236, C.TOTAL_FRAMES])):
        _, wloc, wrot = C.lever_spoon_pose(float(f))
        lever_piv.location, lever_piv.rotation_euler = Vector(wloc) - Vector(C.GRENADE_POS), Euler(wrot, "XYZ")
        lever_piv.keyframe_insert("location", frame=f); lever_piv.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(lever_piv, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(parts["lever_obj"], [(1, 235)], total_frames=C.TOTAL_FRAMES)
    st_piv = internal["striker_piv"]
    for f in (1, 189, 190, 194, 198, 202, 206, 212, C.TOTAL_FRAMES):
        st_piv.rotation_euler = Euler((0.0, -math.radians(C.striker_angle_deg(float(f))), 0.0), "XYZ"); st_piv.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(st_piv, interp="BEZIER", handle_type="AUTO_CLAMPED")
    ember, powder, l_sp = internal["ember"], internal["delay_powder"], internal["light_spark"]; l_sp.data.color = (1.0, 0.46, 0.06)
    for f in sorted(set([1, 218, 220] + list(range(222, 378, 4)) + [376, 382, C.TOTAL_FRAMES])):
        prog, ez, active = C.fuse_burn_progress(float(f)), C.fuse_ember_z(float(f)) - C.GRENADE_POS[2], (1.0 if 219 <= f <= 378 else 0.0)
        jitter, sc = 0.0007 * math.sin(f * 1.9) * active, (0.85 + 0.28 * abs(math.sin(f * 1.35))) * (1.0 if active > 0.5 else 0.01)
        ember.location, ember.scale = (jitter, -0.0028, ez), (sc, sc, sc); ember.keyframe_insert("location", frame=f); ember.keyframe_insert("scale", frame=f)
        powder.scale = (1.0, 1.0, max(0.02, 1.0 - prog)); powder.keyframe_insert("scale", frame=f)
        l_sp.location, l_sp.data.energy = (jitter, -0.010, ez), (0.28 + 0.08 * math.sin(f * 1.7)) * active
        l_sp.keyframe_insert("location", frame=f); l_sp.data.keyframe_insert("energy", frame=f)
    SA.keyframe_visibility(ember, [(218, 382)], total_frames=C.TOTAL_FRAMES)

    door_piv = parts["door_pivot"]
    for f in sorted(set([1, 718, 720] + list(range(722, 775, 2)) + [774, C.TOTAL_FRAMES])):
        op = C.cutaway_open_ratio(float(f)); door_piv.location = (-0.18 * op, -0.03 * op, 0.01 * op); door_piv.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(door_piv, interp="BEZIER", handle_type="AUTO_CLAMPED")
    for obj in parts["cutaway_objs"] + [internal["striker"], internal["primer"], internal["delay_tube"], internal["delay_powder"], internal["sub_floor"]]:
        SA.keyframe_visibility(obj, [(1, 773)], total_frames=C.TOTAL_FRAMES)
    mg_bed = internal["mg_bed"]
    for f, scxy, scz in ((1, 1.0, 1.0), (470, 1.0, 1.0), (484, 0.88, 0.42), (620, 0.80, 0.28), (773, 0.78, 0.22)):
        mg_bed.scale = (scxy, scxy, scz); mg_bed.keyframe_insert("scale", frame=f)
    SA.keyframe_visibility(mg_bed, [(1, 773)], total_frames=C.TOTAL_FRAMES)
    for obj in parts["door_objs"]: SA.keyframe_visibility(obj, [(719, 773)], total_frames=C.TOTAL_FRAMES)
    for obj in parts["sealed_objs"]: SA.keyframe_visibility(obj, [(774, 1033), (1651, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    mg_core, mg_wisp, l_fl, sring = internal["mg_core"], internal["mg_wisp"], internal["light_flash"], internal["stress_ring"]
    fg_node, wg_node = mats["magnesium_flash"].node_tree.nodes.get("FlashGain"), mats["magnesium_wisp"].node_tree.nodes.get("WispGain")
    flash_kfs = sorted(set([1, 468, 472] + list(range(476, 786, 8)) + [773, 774, 798, 801, 802, 804, 808, 816, 830, 860, 910, 960, 1020, 1033, 1034, C.TOTAL_FRAMES]))
    for f in flash_kfs:
        mi = C.magnesium_flash_intensity(float(f)); mg_s = 0.62 + 0.44 * mi if f <= 773 else 0.01
        mg_core.scale, mg_wisp.scale = (mg_s, mg_s, mg_s), (mg_s * 1.04, mg_s * 1.04, mg_s * (1.06 + 0.08 * math.sin(f * 0.4)))
        mg_core.keyframe_insert("scale", frame=f); mg_wisp.keyframe_insert("scale", frame=f)
        l_fl.location = (0.0, -0.004, -0.008) if f <= 773 else (0.045, 0.024, 0.004); l_fl.keyframe_insert("location", frame=f)
        l_fl.data.energy = (76.0 * mi) if f <= 773 else ((24.0 * mi) if (802 <= f <= 1033) else 0.0); l_fl.data.keyframe_insert("energy", frame=f)
        if fg_node is not None: fg_node.outputs[0].default_value = float(C.clamp(0.45 + 0.55 * mi, 0.0, 1.0)); fg_node.outputs[0].keyframe_insert("default_value", frame=f)
        if wg_node is not None: wg_node.outputs[0].default_value = float(C.clamp(0.48 + 0.52 * mi, 0.0, 1.0)); wg_node.outputs[0].keyframe_insert("default_value", frame=f)
    SA.keyframe_visibility(mg_core, [(468, 773)], total_frames=C.TOTAL_FRAMES); SA.keyframe_visibility(mg_wisp, [(468, 773)], total_frames=C.TOTAL_FRAMES)
    for si, sp in enumerate(internal["mg_sparks"]):
        ang = si * 2.39996; sx = (0.003 + 0.012 * abs(math.cos(ang))) * (1.0 if si % 2 == 0 else -1.0)
        sy, sz = -0.005 - 0.016 * (0.35 + 0.65 * abs(math.sin(ang))), 0.012 + 0.028 * abs(math.sin(si * 1.37))
        sp.rotation_euler = Vector((sx, sy, sz)).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
        for f in range(472, 722, 6):
            cyc = ((f - 472 + si * 3) % 20) / 19.0; sc = max(0.14, 1.25 - 0.90 * cyc)
            sp.location, sp.scale = (0.003 * math.sin(si * 2.1) + sx * cyc, -0.004 + sy * cyc, -0.020 + sz * cyc - 0.006 * cyc * cyc), (sc * 0.52, sc * 0.52, sc * 3.8)
            sp.keyframe_insert("location", frame=f); sp.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(sp, [(472, 720)], total_frames=C.TOTAL_FRAMES)
    for f in (545, 560, 601, 645, 705):
        u = max(0.0, 1.0 - abs(f - 601.0) / 72.0); sring.scale = (1.0 + 0.08 * u, 1.0 + 0.08 * u, 1.0); sring.keyframe_insert("scale", frame=f)
    SA.keyframe_visibility(sring, [(545, 705)], total_frames=C.TOTAL_FRAMES)


def _set_mat0(obj: Any, mat: Any) -> None:
    if obj.data.materials: obj.data.materials[0] = mat
    else: obj.data.materials.append(mat)

def build_hero_flashbang_m84(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Import M84 GLB, build machined pull ring + pure-bmesh CNC cutaway + Mg ignition core & Beat-4 grounding."""
    root = local_roots.get("grenade") or bpy.data.objects.new("Root_M84_Grenade", None)
    if root.name not in col.objects: col.objects.link(root)
    root.location, root.hide_render, root.hide_viewport = C.GRENADE_POS, False, False
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / "m84_flashbang_real.glb"))
    by_name: dict[str, Any] = {}
    for obj in [o for o in bpy.data.objects if o not in before]:
        if obj.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(obj, do_unlink=True); continue
        if obj.name not in col.objects: col.objects.link(obj)
        if obj.parent is None: obj.parent, obj.location = root, Vector(obj.location) + _GLB_CENTER_OFFSET
        if obj.type == "MESH": by_name[obj.name] = obj
    bpy.context.view_layer.update()
    pin_hl_mat, pin_hl_s = _make_highlight_copy(mats["m84_steel"], "Mat_FB_Pin_HL", (1.0, 0.72, 0.14))
    lev_hl_mat, lev_hl_s = _make_highlight_copy(mats["m84_steel"], "Mat_FB_Lever_HL", (1.0, 0.56, 0.10))
    del_hl_mat, del_hl_s = _make_highlight_copy(mats["brass_fuze"], "Mat_FB_Delay_HL", (1.0, 0.62, 0.12))
    body, fuze, core, lever = by_name["M84_Hex_Steel_Body"], by_name["M84_M201A1_Fuze_Head"], by_name["M84_Aluminum_Charge_Core"], by_name["M84_Safety_Spoon_Lever"]
    for obj, m in ((body, mats["m84_steel"]), (lever, lev_hl_mat), (core, mats["alu_core"]), (fuze, mats["brass_fuze"])):
        _set_mat0(obj, m); _add_edge_split(obj, 34.0)
    for k in ("M84_Primary_Pull_Ring", "M84_Triangle_Pull_Ring", "M84_Cotter_Pin_Lower", "M84_Cotter_Pin_Upper"):
        if k in by_name: bpy.data.objects.remove(by_name[k], do_unlink=True)
    pin_piv = bpy.data.objects.new("M84_Pin_Yank_Pivot", None); pin_piv.parent = root; col.objects.link(pin_piv)
    pin_objs = _build_machined_pull_pin(pin_piv, col, pin_hl_mat)
    import hero_flashbang_vfx as HVFX
    smooth_caps = HVFX.build_smooth_caps_and_fasteners(root, col, mats)
    for sc_o in smooth_caps: SA.keyframe_visibility(sc_o, [(1, 1033), (1651, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    lever_piv = bpy.data.objects.new("M84_Lever_Pivot", None); lever_piv.parent, lever_piv.location = root, Vector(C.LEVER_HINGE_POS) - Vector(C.GRENADE_POS)
    col.objects.link(lever_piv); bpy.context.view_layer.update()
    mw_lv = lever.matrix_world.copy(); lever.parent = lever_piv; lever.matrix_world = mw_lv
    cut_box = (-0.0144, 0.0144, -0.0036, -0.0410, 0.0680)
    body_cut = _bisect_box_cutaway(body, root, cut_box, False, "M84_Hex_Body_Cutaway", col, root, mats["m84_steel"], mats["m84_cut"], add_caps=True)
    fuze_cut = _bisect_box_cutaway(fuze, root, cut_box, False, "M84_Fuze_Head_Cutaway", col, root, mats["brass_fuze"], mats["m84_cut"], add_caps=False)
    core_cut = _build_c_channel("M84_Core_Cutaway", 0.0146, 0.0124, 0.075, -24.0, 204.0, 36, [mats["alu_core"], mats["m84_cut"]], col, root, (0.0, 0.0, -0.0035))
    door_piv = bpy.data.objects.new("M84_Cutaway_Door_Pivot", None); door_piv.parent = root; col.objects.link(door_piv)
    body_door = _bisect_box_cutaway(body, root, cut_box, True, "M84_Hex_Body_Door", col, door_piv, mats["m84_steel"], mats["m84_cut"])
    fuze_door = _bisect_box_cutaway(fuze, root, cut_box, True, "M84_Fuze_Head_Door", col, door_piv, mats["brass_fuze"], mats["m84_cut"])
    stencil_loc = (C.BRAND_POS[0], C.BRAND_POS[1], C.BRAND_POS[2] - C.GRENADE_POS[2])
    st_door, st_seal = _build_stencil_mesh("M84_Stencil_Door", mats["stencil_brand"], col, door_piv, stencil_loc), _build_stencil_mesh("M84_Stencil_Sealed", mats["stencil_brand"], col, root, stencil_loc)
    internal = _build_internal_fuze_and_core(root, col, mats, del_hl_mat)
    parts = {"root": root, "body": body, "fuze": fuze, "core": core, "lever_obj": lever, "smooth_caps": smooth_caps, "pin_pivot": pin_piv, "pin_objs": pin_objs, "lever_pivot": lever_piv, "door_pivot": door_piv, "cutaway_objs": [body_cut, fuze_cut, core_cut], "door_objs": [body_door, fuze_door, st_door], "sealed_objs": [body, fuze, core, st_seal], "internal": internal, "stencil": st_seal}
    _animate_m84_mechanics(parts, internal, mats, {"pin": pin_hl_s, "lever": lev_hl_s, "delay": del_hl_s})
    print(f"[M84] Built CNC cutaway + flush gunmetal flash powder + molten gold core/wisps/sparks + '{C.BRAND_MARK}'.", flush=True)
    return parts
