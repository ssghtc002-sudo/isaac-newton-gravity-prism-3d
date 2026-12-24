"""v21_bath_props.py — S3-11 V21 Real Sculpted Bathroom Hero Props (Toilet 102deg, Door 108deg+Oak PBR+Splinters, Bulk Box+Tape, Phone, <= 220 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR = _EP_SRC.parent / "assets"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import studio_animation as SA  # noqa: E402
import v21_bath_env as ENV  # noqa: E402
import v21_tp_contract as C  # noqa: E402
from v21_bath_props_caddy import (  # noqa: E402
    _add_hollow_cyl, _add_subtle_ao, _build_caddy_rail, _build_holder_and_empty_tube, _make_bevel_box, _solid_mat,
)


def _append_blend(fname: str, col: Any) -> list[bpy.types.Object]:
    bp = _ASSETS_DIR / fname
    if not bp.is_file(): raise FileNotFoundError(f"Missing V21 bathroom asset: {bp}")
    with bpy.data.libraries.load(str(bp), link=False) as (src, dst): dst.objects = list(src.objects)
    kept: list[bpy.types.Object] = []
    for o in dst.objects:
        if o is None: continue
        if o.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"): bpy.data.objects.remove(o, do_unlink=True); continue
        col.objects.link(o); cc0_assets._patch_imported_cycles_glass(o); kept.append(o)
    return kept


def _by_base(objs: list[bpy.types.Object]) -> dict[str, bpy.types.Object]:
    return {o.name.split(".")[0]: o for o in objs}


def _set_obj_mat(obj: Any, mat: bpy.types.Material) -> None:
    if obj.type != "MESH" or not obj.data: return
    if len(obj.data.materials):
        for i in range(len(obj.data.materials)): obj.data.materials[i] = mat
    else: obj.data.materials.append(mat)


def _load_bold_font() -> Any:
    for p in (_EP_SRC.parent / "subtitles/fonts/DejaVuSans-Bold.ttf", _EP_SRC.parents[2] / "subtitles/fonts/DejaVuSans-Bold.ttf",
              Path("/opt/newton_repo/subtitles/fonts/DejaVuSans-Bold.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if p.is_file():
            try: return bpy.data.fonts.load(str(p), check_existing=True)
            except Exception: pass
    return None


def _make_packing_tape_mat(local_root: Any) -> bpy.types.Material:
    """Translucent semi-gloss warm kraft packing tape with shadow bypass (zero black shadow seam)."""
    mat = bpy.data.materials.new("Mat_V21_PackingTape"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.58, 0.44, 0.27, 1.0), 0.24
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.45
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object = local_root; ns.inputs["Scale"].default_value = 120.0; bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.03, 0.0002
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    tr, mx1, mx2, lp = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath")
    tr.inputs["Color"].default_value = (0.88, 0.78, 0.62, 1.0); mx1.inputs["Fac"].default_value = 0.34
    nt.links.new(bsdf.outputs["BSDF"], mx1.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx1.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[2])
    nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"]); return mat


def _build_toilet(col: Any, local_root: Any) -> dict[str, Any]:
    objs = _append_blend("toilet_hero.blend", col); by = _by_base(objs)
    root, lid_piv = by["Toilet_Hero_Root"], by.get("Toilet_Lid_Hinge_Pivot")
    root.parent, root.location, root.rotation_euler = local_root, Vector((C.TOILET_POS[0] + 0.012, C.TOILET_POS[1], C.TOILET_POS[2])), Euler((0.0, 0.0, 0.0), "XYZ")
    if lid_piv is not None: lid_piv.rotation_euler = Euler((0.0, math.radians(102.0), 0.0), "XYZ")
    m_porc, m_chr = _solid_mat("Mat_V21_Porcelain", (0.88, 0.87, 0.85, 1.0), 0.08, 0.0, 0.55), _solid_mat("Mat_V21_ToiletChrome", (0.86, 0.87, 0.89, 1.0), 0.13, 0.96)
    for base, obj in by.items(): _set_obj_mat(obj, m_chr if any(k in base for k in ("Flush", "Hinge")) else m_porc)
    return {"root": root, "lid_pivot": lid_piv, "objects": objs}


def _clean_open_door_leaf(leaf: Any) -> None:
    """Remove wall-protruding latch handle islands and flush-align front panel so horizontal rails cannot overhang SideWall."""
    if leaf is None or leaf.type != "MESH" or not leaf.data: return
    black_slots = {si for si, sm in enumerate(leaf.data.materials) if sm and "black" in sm.name.lower()}
    bm_l = bmesh.new(); bm_l.from_mesh(leaf.data)
    del_f = [f for f in bm_l.faces if f.material_index in black_slots]
    if del_f: bmesh.ops.delete(bm_l, geom=del_f, context="FACES")
    orphan_v = [v for v in bm_l.verts if not v.link_faces]
    if orphan_v: bmesh.ops.delete(bm_l, geom=orphan_v, context="VERTS")
    for v in bm_l.verts:
        if -0.0175 <= v.co.y <= -0.0145 and -0.650 <= v.co.x <= -0.095:
            v.co.y += 0.0147
            if v.co.z < 0.12: v.co.z = 0.095
            elif v.co.z > 1.82: v.co.z = 1.845
    bmesh.ops.recalc_face_normals(bm_l, faces=list(bm_l.faces)); bm_l.normal_update(); bm_l.to_mesh(leaf.data); bm_l.free()


def _build_door_and_splinters(col: Any, local_root: Any, m_oak: bpy.types.Material) -> dict[str, Any]:
    objs = _append_blend("door_hero.blend", col); by = _by_base(objs)
    root, leaf, frame = by["Door_Hero_Root"], by["Door_Leaf_And_Handle"], by.get("Door_Frame")
    root.parent, root.location, root.rotation_euler = local_root, Vector((C.BATH_DOOR_WALL_X, 0.0, C.BATH_FLOOR_Z)), Euler((0.0, 0.0, 0.5 * math.pi), "XYZ")
    leaf.rotation_euler = Euler((0.0, 0.0, math.radians(108.0)), "XYZ")
    m_door = cc0_assets.build_pbr_material(
        "Mat_V21_DoorSmokedWalnut", ENV._pbr_maps("oak_veneer_01_2k"),
        scale=1.2, box_projection=True, normal_strength=0.35, roughness_mult=0.78,
        tint_rgba=(0.15, 0.10, 0.075, 1.0), coord_object=local_root,
    )
    m_hinge = _solid_mat("Mat_V21_DoorHingeBronze", (0.48, 0.31, 0.14, 1.0), 0.28, 0.88)
    bsdf_h = next((n for n in m_hinge.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf_h and "Anisotropic" in bsdf_h.inputs: bsdf_h.inputs["Anisotropic"].default_value = 0.55
    if frame is not None and frame.type == "MESH" and frame.data:
        if not len(frame.data.materials): frame.data.materials.append(m_door)
        for si, sm in enumerate(frame.data.materials):
            sn = (sm.name if sm else "").lower()
            frame.data.materials[si] = m_hinge if any(k in sn for k in ("hinge", "chrome", "metal", "steel")) else m_door
    _clean_open_door_leaf(leaf)
    if leaf is not None and leaf.type == "MESH" and leaf.data:
        for si, sm in enumerate(leaf.data.materials):
            sn = (sm.name if sm else "").lower()
            if any(k in sn for k in ("hinge", "chrome", "metal", "steel")): leaf.data.materials[si] = m_hinge
            elif any(k in sn for k in ("oak", "glass", "frost", "panel", "frame")): leaf.data.materials[si] = m_door
    spl_root = bpy.data.objects.new("Hero_V21_DoorSplinters", None); spl_root.parent = local_root; col.objects.link(spl_root)
    splinters, tf = [], int(C.TOTAL_FRAMES)
    for i in range(18):
        me = bpy.data.meshes.new(f"Mesh_V21_Splinter_{i:02d}"); me.materials.append(m_oak)  # Append BEFORE bm.to_mesh (Blender 5.3)
        bm, is_chip, n_seg = bmesh.new(), (i % 3 == 2), 8
        dx = (0.0065 + 0.0045 * ((i * 5) % 4) / 3.0) if is_chip else (0.015 + 0.016 * ((i * 37) % 11) / 10.0)
        dy = (0.0013 + 0.0007 * (i % 3) / 2.0) if is_chip else (0.0010 + 0.0010 * (i % 3) / 2.0)
        dz = (0.0008 + 0.0006 * (i % 2)) if is_chip else (0.0008 + 0.0008 * (i % 2))
        rings = []
        for k in range(n_seg + 1):
            t = k / n_seg; x = (t - 0.5) * dx
            pr = (0.04 + 0.96 * (max(0.0, math.sin(math.pi * t)) ** 0.55)) if is_chip else (0.04 + 0.96 * (max(0.0, math.sin(math.pi * t)) ** 0.65))
            ky = (0.00018 if not is_chip else 0.00008) * math.sin(2.4 * math.pi * t + 0.9 * i)
            kz = (0.00012 if not is_chip else 0.00006) * math.cos(2.1 * math.pi * t + 1.3 * i)
            hy, hz = 0.5 * dy * pr, 0.5 * dz * pr
            jag = tuple(0.76 + 0.48 * abs(math.sin(3.7 * k + 1.9 * i + 0.8 * c)) for c in range(4))
            rings.append([bm.verts.new((x, ky + sy * hy * jag[ci], kz + sz * hz * jag[ci])) for ci, (sy, sz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)))])
        for k in range(n_seg):
            for c in range(4):
                cn = (c + 1) % 4; bm.faces.new((rings[k][c], rings[k][cn], rings[k + 1][cn], rings[k + 1][c])).smooth = False
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
        so = bpy.data.objects.new(f"Hero_V21_DoorSplinter_{i:02d}", me); so.parent = spl_root; col.objects.link(so)
        ang, wake_f = (i / 18.0) * 2.0 * math.pi + 0.31 * i, 0.78 + 0.18 * (((i * 7 + 3) % 18) / 17.0)
        rad_m = 0.018 + 0.034 * (((i * 5 + 2) % 9) / 8.0)
        dy_m, dz_m = rad_m * math.cos(ang), rad_m * math.sin(ang)
        if abs(dz_m) < 0.015 and abs(dy_m) < 0.022: dz_m = math.copysign(max(abs(dz_m), 0.017), dz_m or 1.0)
        for df in (0, 5, 12, 20, 28, 36, 45):
            fr, dt = 2 + df, df / 60.0
            prog = min(1.0, max(0.0, C.bullet_x(fr) - (-1.315)) / 0.22)
            dist = max(0.0, C.bullet_x(fr) - (-1.315)) * wake_f
            so.location = Vector((-1.315 + dist, dy_m * prog, dz_m * prog - 0.020 * dt * dt))
            so.rotation_euler = Euler((ang + 16.0 * dt, 22.0 * dt * (1 if i % 2 else -1), 13.0 * dt), "XYZ")
            so.keyframe_insert("location", frame=fr); so.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp([so], interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(so, [(2, 47)], total_frames=tf); splinters.append(so)
    return {"root": root, "leaf": leaf, "frame": frame, "splinters_root": spl_root, "splinters": splinters, "objects": objs}


def _build_bulk_box(col: Any, local_root: Any, m_card: bpy.types.Material, m_paper: bpy.types.Material, bold_font: Any) -> dict[str, Any]:
    sx, sy, sz, t, tf = *C.BULK_BOX_SIZE, 0.0055, int(C.TOTAL_FRAMES)
    root = bpy.data.objects.new("Hero_V21_BulkBox", None); root.parent, root.location = local_root, Vector(C.BULK_BOX_POS); col.objects.link(root)
    walls = [_make_bevel_box(nm, dm, off, m_card, col, root, 0.0025) for nm, dm, off in (
        ("Hero_V21_BulkBox_Bot", (sx, sy, t), (0.0, 0.0, 0.5 * t)), ("Hero_V21_BulkBox_Front", (sx, t, sz), (0.0, -0.5 * sy + 0.5 * t, 0.5 * sz)),
        ("Hero_V21_BulkBox_Back", (sx, t, sz), (0.0, 0.5 * sy - 0.5 * t, 0.5 * sz)), ("Hero_V21_BulkBox_Left", (t, sy - 2 * t, sz), (-0.5 * sx + 0.5 * t, 0.0, 0.5 * sz)),
        ("Hero_V21_BulkBox_Right", (t, sy - 2 * t, sz), (0.5 * sx - 0.5 * t, 0.0, 0.5 * sz)),
    )]
    # Flush-pivoted non-coplanar flaps (z_out=sz, ZERO 0455 slit; Left=-152deg clears 0885; Back/Right relax off-screen in X-ray)
    z_in, z_out, flaps, kfs = sz - 0.5 * t, sz, [], sorted(set([1, 446, 524, 645, 875, tf] + list(range(448, 521, 3))))
    for tag, hloc, fdims, foff, axis, deg_open, is_in in (
        ("Front", (0.0, -0.5 * sy, z_out), (sx - 0.004, 0.496 * sy, t), (0.0, 0.248 * sy, 0.5 * t), "X", 104.0, False),
        ("Back", (0.0, 0.5 * sy, z_out), (sx - 0.004, 0.496 * sy, t), (0.0, -0.248 * sy, 0.5 * t), "X", -98.0, False),
        ("Left", (-0.5 * sx + t, 0.0, z_in), (0.46 * sx, sy - 2 * t - 0.004, t), (0.23 * sx, 0.0, 0.0), "Y", -152.0, True),
        ("Right", (0.5 * sx - t, 0.0, z_in), (0.46 * sx, sy - 2 * t - 0.004, t), (-0.23 * sx, 0.0, 0.0), "Y", 115.0, True),
    ):
        fp = _make_bevel_box(f"Hero_V21_BulkFlap_{tag}", fdims, foff, m_card, col, root, 0.0014); fp.location = Vector(hloc)
        for fr in kfs:
            op = C.smoothstep(451.0, 476.0, float(fr)) if is_in else C.box_lid_open(fr)
            if tag in ("Back", "Right") and fr >= 875: op = 0.0
            bnc = 0.06 * math.exp(-0.09 * (fr - 474.0)) * math.sin(0.35 * (fr - 474.0)) if 474 <= fr <= 520 else 0.0
            ang = math.radians(deg_open * max(0.0, op + bnc))
            fp.rotation_euler = Euler((ang, 0.0, 0.0) if axis == "X" else (0.0, ang, 0.0), "XYZ"); fp.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp([fp], interp="BEZIER", handle_type="AUTO_CLAMPED"); flaps.append(fp)

    # Translucent kraft packing tape strip sealing top seam before f=448 (top strip + folded left/right side tabs)
    m_tape = _make_packing_tape_mat(root)
    me_tp = bpy.data.meshes.new("Mesh_Hero_V21_BulkBox_Tape"); me_tp.materials.append(m_tape); bm_tp = bmesh.new()
    z_tp = z_out + t + 0.0005
    bmesh.ops.create_cube(bm_tp, size=1.0, matrix=Matrix.Translation((0.0, 0.0, z_tp)) @ Matrix.Diagonal((sx + 0.0014, 0.048, 0.0007, 1.0)))
    for sgn in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_tp, size=1.0, matrix=Matrix.Translation((sgn * (0.5 * sx + 0.0005), 0.0, z_tp - 0.017)) @ Matrix.Diagonal((0.0007, 0.048, 0.034, 1.0)))
    bmesh.ops.recalc_face_normals(bm_tp, faces=list(bm_tp.faces)); bm_tp.normal_update(); bm_tp.to_mesh(me_tp); bm_tp.free()
    tape = bpy.data.objects.new("Hero_V21_BulkBox_Tape", me_tp); tape.parent = root; col.objects.link(tape)
    SA.keyframe_visibility(tape, [(1, 447)], total_frames=tf)

    fc = bpy.data.curves.new("Text_V21_Bulk1Ply", type="FONT")
    fc.body, fc.align_x, fc.align_y, fc.size, fc.extrude, fc.bevel_depth = "BULK 1-PLY", "CENTER", "CENTER", 0.052, 0.0004, 0.00008
    if bold_font is not None: fc.font = bold_font
    stencil = bpy.data.objects.new("Hero_V21_BulkStencil", fc)
    stencil.parent, stencil.location, stencil.rotation_euler, stencil.visible_shadow = root, Vector((0.0, -0.5 * sy - 0.0012, 0.190)), Euler((0.5 * math.pi, 0.0, 0.0), "XYZ"), False
    stencil.data.materials.append(_solid_mat("Mat_V21_StencilNavy", (0.014, 0.026, 0.068, 1.0), 0.72)); col.objects.link(stencil)

    box_rolls: list[bpy.types.Object] = []
    for idx in range(8):
        me_r = bpy.data.meshes.new(f"Mesh_V21_BoxRoll_{idx:02d}"); me_r.materials.append(m_paper); me_r.materials.append(m_card)
        bm = bmesh.new(); _add_hollow_cyl(bm, 32, C.CORE_RAD, C.ROLL_RAD, C.ROLL_HALF_H, "Z", 0.0, 0); _add_hollow_cyl(bm, 32, C.CORE_RAD - 0.002, C.CORE_RAD, C.ROLL_HALF_H, "Z", 0.0, 1)
        bm.normal_update(); bm.to_mesh(me_r); bm.free()
        ro = bpy.data.objects.new(f"Hero_V21_BoxRoll_{idx:02d}", me_r); ro.parent, ro.location = root, Vector((((idx % 4) - 1.5) * 0.092, ((idx // 4) - 0.5) * 0.112, sz - 0.070))
        col.objects.link(ro); SA.keyframe_visibility(ro, [(450, int(474 + idx * 14))], total_frames=tf); box_rolls.append(ro)
    return {"root": root, "walls": walls, "flaps": flaps, "tape": tape, "stencil": stencil, "box_rolls": box_rolls}


def _build_phone(col: Any, local_root: Any) -> dict[str, Any]:
    objs = _append_blend("phone_hero.blend", col); root = _by_base(objs)["Phone_Hero_Root"]; root.parent = local_root
    m_scr = bpy.data.materials.get("Screen Image")
    if m_scr is not None:
        m_scr.use_nodes = True; nt = m_scr.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None: nt.nodes.clear(); out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        tc, sep, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.12, (0.95, 0.88, 0.78, 1.0)
        ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.88, (0.55, 0.76, 0.94, 1.0)
        ramp.color_ramp.elements.new(0.50).color = (0.96, 0.62, 0.44, 1.0)
        nt.links.new(tc.outputs["UV"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.92, 0.88, 0.82, 1.0), 0.12
        if "Emission Color" in bsdf.inputs: nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs: bsdf.inputs["Emission Strength"].default_value = 1.6
    base_pos, tf, rx0, rz0 = Vector((0.182, 0.0, -0.505)), int(C.TOTAL_FRAMES), math.radians(-38.0), 0.5 * math.pi
    for fr in sorted(set([1, 15, 30, 48, 56, 64, 72, 76, 80, 84, 88, 92, 98, 104, 108, tf])):
        if fr <= 84:
            sw, jt = math.sin((fr - 48) * 0.18), C.smoothstep(74.0, 84.0, float(fr))
            root.location, root.rotation_euler = base_pos + Vector((0.0, 0.002 * sw, 0.003 * sw + 0.014 * jt)), Euler((rx0 - math.radians(8.0 * jt), math.radians(2.0 * sw), rz0), "XYZ")
        else:
            u = C.smoothstep(84.0, 106.0, float(fr))
            root.location = Vector((base_pos.x + 0.110 * u, base_pos.y - 0.045 * u, (base_pos.z + 0.014) - 0.420 * (u * u) + (0.030 * 4.0 * u * (1.0 - u) if u < 0.35 else 0.0)))
            root.rotation_euler = Euler((rx0 + math.radians(84.0 * u), math.radians(26.0 * u), rz0 + math.radians(18.0 * u)), "XYZ")
        root.keyframe_insert("location", frame=fr); root.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp([root], interp="BEZIER", handle_type="AUTO_CLAMPED")
    for o in objs:
        if o.type == "MESH": SA.keyframe_visibility(o, [(1, 108)], total_frames=tf)
    return {"root": root, "objects": objs}


def build_v21_bathroom_props(scene: Any, col: Any, local_root: Any) -> dict[str, Any]:
    """Load & animate all S3-11 V21 sculpted bathroom hero props."""
    _ = scene; bold_font = _load_bold_font()
    m_card = cc0_assets.build_pbr_material("Mat_V21_Cardboard", ENV._pbr_maps("Cardboard002_2K-JPG"), scale=2.6, box_projection=True, box_blend=0.22, normal_strength=0.88, roughness_mult=1.05, tint_rgba=(0.70, 0.55, 0.38, 1.0), coord_object=local_root)
    _add_subtle_ao(m_card, fac=0.35, dist=0.08)
    m_paper = cc0_assets.build_pbr_material("Mat_V21_BoxPaper1Ply", ENV._pbr_maps("Paper001_2K-JPG"), scale=6.0, box_projection=True, box_blend=0.22, normal_strength=0.42, roughness_mult=1.08, coord_object=local_root)
    m_oak = cc0_assets.build_pbr_material("Mat_V21_OakSplinter", ENV._pbr_maps("oak_veneer_01_2k"), scale=4.5, box_projection=True, box_blend=0.22, normal_strength=0.50, tint_rgba=(0.68, 0.48, 0.30, 1.0), coord_object=local_root)
    m_walnut = cc0_assets.build_pbr_material("Mat_V21_CaddyWalnut", ENV._pbr_maps("oak_veneer_01_2k"), scale=1.55, box_projection=False, normal_strength=0.16, roughness_mult=0.82, tint_rgba=(0.24, 0.16, 0.10, 1.0))
    toilet, door = _build_toilet(col, local_root), _build_door_and_splinters(col, local_root, m_oak)
    holder, empty_tube = _build_holder_and_empty_tube(col, local_root)
    return {"toilet": toilet, "door": door, "holder": holder, "empty_tube": empty_tube, "bulk_box": _build_bulk_box(col, local_root, m_card, m_paper, bold_font), "caddy_rail": _build_caddy_rail(col, local_root, m_walnut, bold_font), "phone": _build_phone(col, local_root)}
