"""p21_v5_r4_nokia_vfx.py — S3-21 QA-R4 Fixes: Debris Cull, Dark Ovals/Latches, Flush Left Jaw, Bore Sparks, f782 Splinters & AgX Muzzle (<=335L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p21_v5_nokia_optics as P21OPT, p21_v5_r3_nokia_vfx as P21R3N, studio_animation as SA, studio_v5_hard_surface as V5HS  # noqa: E402

_FIND_BSDF = P21R3N._FIND_BSDF


def _clear_vis_and_rekey(obj: Any, wins: list[tuple[int, int]], tf: int) -> None:
    """Clear ALL existing hide_render/hide_viewport fcurves before re-keying visibility (prevents stale f4/f648 keys!)."""
    ad = getattr(obj, "animation_data", None)
    if ad and ad.action:
        for fc in list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))):
            if fc.data_path in ("hide_render", "hide_viewport"):
                for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
                fc.update()
    SA.keyframe_visibility(obj, wins, total_frames=tf)


def _hide_perm(obj: Any) -> None:
    if obj is None: return
    obj.animation_data_clear(); obj.hide_render = obj.hide_viewport = True


def _cull_vise_debris_darken_shards_and_fix_halo(scene: Any, nokia: dict[str, Any], C: Any) -> dict[str, int]:
    """Cull vise-clipping/jaw-levitating Shot-1 shards, darken ALL shard mats (no pastel!) & add 35deg EdgeSplit+WeightedNormal on blown shell."""
    st = {"culled_rb": 0, "culled_vfx": 0, "mats_dark": 0, "halo_mods": 0}
    rb_shards = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith("V4_P21_Shot1_FracPlate_Shard_") or o.name.startswith("V4_P21_Shot1KeyChip_"))]
    bad_rb: set[Any] = set()
    for fr in (242, 270, 300, 362, 420, 460):
        scene.frame_set(fr); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
        for o in rb_shards:
            if o in bad_rb or o.hide_render: continue
            ev = o.evaluated_get(deps); pts = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
            x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
            y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
            z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
            in_vise = (x1 >= -0.145 and x0 <= 0.305 and y1 >= -0.135 and y0 <= 0.135 and z1 > 0.892)
            floating_later = (fr >= 300 and (z0 > 0.892 or z1 > 0.916))
            if in_vise or floating_later: bad_rb.add(o)
    for o in bad_rb: _hide_perm(o); st["culled_rb"] += 1

    # Also verify VFX_P21_NokiaShard_* never clips vise body during f242..420
    vfx_shards = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("VFX_P21_NokiaShard_")]
    bad_vfx: set[Any] = set()
    for fr in (242, 300, 362, 420):
        scene.frame_set(fr); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
        for o in vfx_shards:
            if o in bad_vfx or o.hide_render: continue
            ev = o.evaluated_get(deps); pts = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
            x0, x1, y0, y1, z0, z1 = min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts)
            if x1 >= -0.105 and x0 <= 0.295 and y1 >= -0.110 and y0 <= 0.110 and z0 <= 1.095 and z1 >= 0.880: bad_vfx.add(o)
    for o in bad_vfx: _hide_perm(o); st["culled_vfx"] += 1

    # Darken ALL shard polycarbonate/PCB/glass materials (incl. linked MIX nodes on Mat_P21_Nokia_PCB!)
    navy_rgba, pcb_rgba, pcb_trc = (0.018, 0.028, 0.055, 1.0), (0.015, 0.048, 0.022, 1.0), (0.20, 0.14, 0.05, 1.0)
    for m in bpy.data.materials:
        if not (m and m.use_nodes and m.node_tree): continue
        mn, bs = m.name, _FIND_BSDF(m)
        if bs is None: continue
        if any(mn.startswith(p) for p in ("Mat_P21_Nokia_NavyPolycarb", "Mat_P21_DebrisNavy", "Mat_P21_Nokia_StressPolycarb", "Mat_P21_V4_KeypadPill")):
            V5HS._unlink(m.node_tree, bs, ("Base Color", "Metallic", "Coat Weight"))
            bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value = navy_rgba, 0.0
            if not bs.inputs["Roughness"].is_linked: bs.inputs["Roughness"].default_value = 0.46
            for k, v in (("Coat Weight", 0.04), ("Specular IOR Level", 0.34), ("Emission Strength", 0.0)):
                if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
            st["mats_dark"] += 1
        elif any(mn.startswith(p) for p in ("Mat_P21_Nokia_PCB", "Mat_P21_DebrisPCB", "Mat_P21_V4_CrackedLCDChip")):
            if not bs.inputs["Base Color"].is_linked: bs.inputs["Base Color"].default_value = pcb_rgba
            for nd in m.node_tree.nodes:
                if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
                    if not nd.inputs[6].is_linked: nd.inputs[6].default_value = pcb_rgba
                    if not nd.inputs[7].is_linked: nd.inputs[7].default_value = pcb_trc if "nokia_pcb" in mn.lower() else (0.010, 0.036, 0.016, 1.0)
            if "Coat Weight" in bs.inputs and not bs.inputs["Coat Weight"].is_linked: bs.inputs["Coat Weight"].default_value = 0.08
            st["mats_dark"] += 1

    # Transfer undamaged smooth custom normals onto P21_Single_Nokia_Shell_Blown outer shell loops (kills f0362 white radial pinch halo!)
    sh_ok, sb = nokia["single_nokia"].get("shell"), bpy.data.objects.get("P21_Single_Nokia_Shell_Blown")
    if sb is not None and sb.type == "MESH" and sh_ok is not None and sh_ok.type == "MESH":
        for mnm in ("R4_EdgeSplit35", "R4_WeightedNormal", "R5_SmoothTransfer"):
            if (old := sb.modifiers.get(mnm)) is not None: sb.modifiers.remove(old)
        from mathutils.bvhtree import BVHTree  # noqa: PLC0415
        me_ok, me_bl = sh_ok.data, sb.data
        bvh_ok = BVHTree.FromPolygons([v.co for v in me_ok.vertices], [p.vertices[:] for p in me_ok.polygons])
        v_nrm_ok = [v.normal.copy() for v in me_ok.vertices]
        loop_nrms: list[tuple[float, float, float]] = [(0.0, 1.0, 0.0)] * len(me_bl.loops)
        for poly in me_bl.polygons:
            if poly.material_index in (0, 3):
                poly.use_smooth = True
                for li in poly.loop_indices:
                    vco = me_bl.vertices[me_bl.loops[li].vertex_index].co
                    _, pnrm, pidx, _ = bvh_ok.find_nearest(vco)
                    if pidx is not None and pidx < len(me_ok.polygons):
                        op = me_ok.polygons[pidx]
                        w_sum, n_acc = 0.0, Vector((0.0, 0.0, 0.0))
                        for ovi in op.vertices:
                            w = 1.0 / max(1e-5, (me_ok.vertices[ovi].co - vco).length)
                            n_acc += v_nrm_ok[ovi] * w; w_sum += w
                        nn = n_acc.normalized() if n_acc.length > 1e-6 else pnrm.normalized()
                        loop_nrms[li] = (nn.x, nn.y, nn.z)
                    else:
                        loop_nrms[li] = (poly.normal.x, poly.normal.y, poly.normal.z)
            else:
                poly.use_smooth = False
                for li in poly.loop_indices:
                    loop_nrms[li] = (poly.normal.x, poly.normal.y, poly.normal.z)
        me_bl.normals_split_custom_set(loop_nrms); me_bl.update()
        st["halo_mods"] = 1
    return st


def _darken_all_nokia_side_ovals_and_latches(nokia: dict[str, Any], xray: dict[str, Any]) -> dict[str, int]:
    """Assign ALL Nokia side oval buttons, rear/bottom battery latches & top trim to deep charcoal-navy (0.008,0.010,0.014)."""
    for old_xc in [m for m in bpy.data.materials if m.name.startswith("Mat_P21_Nokia_DarkTrim_P21XRayCut")]:
        bpy.data.materials.remove(old_xc, do_unlink=True)
    m_trim = bpy.data.materials.get("Mat_P21_Nokia_DarkTrim") or bpy.data.materials.new("Mat_P21_Nokia_DarkTrim")
    m_trim.use_nodes = True; nt = m_trim.node_tree; nt.nodes.clear()
    out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = (0.008, 0.010, 0.014, 1.0), 0.0, 0.80
    for k, v in (("Specular IOR Level", 0.12), ("Diffuse Roughness", 0.80), ("Coat Weight", 0.0), ("Emission Strength", 0.0)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])

    # Also darken R3_SideOvalMask fallback color inside Mat_P21_Nokia3310_BK* materials
    img_col = None
    for m in bpy.data.materials:
        if not (m and m.use_nodes and m.node_tree and "nokia3310_bk" in m.name.lower()): continue
        for nd in m.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image and "basecolor" in nd.image.name.lower(): img_col = nd.image
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[7].is_linked:
                c7 = tuple(nd.inputs[7].default_value)
                if 0.015 < c7[0] < 0.09 and 0.015 < c7[1] < 0.09: nd.inputs[7].default_value = (0.008, 0.010, 0.014, 1.0)

    arr = np.array(img_col.pixels[:], dtype=np.float32).reshape(img_col.size[1], img_col.size[0], 4) if img_col else None
    w, h = (img_col.size[0], img_col.size[1]) if img_col else (0, 0)
    shells = [
        (nokia["single_nokia"]["shell"], False),
        (bpy.data.objects.get("P21_Single_Nokia_Shell_Blown"), False),
        *[(ph["shell"], True) for ph in nokia["stack_nokias"]],
    ]
    st = {"shells": 0, "polys_reassigned": 0}
    stack_to_cut: list[Any] = []
    for sh, is_stack in shells:
        if sh is None or sh.type != "MESH" or not sh.data: continue
        me = sh.data; uv_l = me.uv_layers.active
        mi_trim = me.materials.find(m_trim.name)
        if mi_trim < 0: me.materials.append(m_trim); mi_trim = len(me.materials) - 1
        cnt = 0
        for poly in me.polygons:
            if poly.material_index != 0: continue
            c = poly.center
            is_side_oval = (abs(c.x) >= 0.0190 and c.y >= -0.0052 and -0.036 <= c.z <= -0.004)
            is_rear_latch = (c.y >= -0.0042 and c.z <= -0.044) or (c.y >= 0.0025 and not (abs(c.x) <= 0.0075 and 0.034 <= c.z <= 0.042))
            is_top_cap = (c.z >= 0.0525 and c.y >= -0.0068)
            if not (is_side_oval or is_rear_latch or is_top_cap): continue
            if arr is not None and uv_l is not None:
                u = sum(uv_l.data[li].uv.x for li in poly.loop_indices) / len(poly.loop_indices)
                v = sum(uv_l.data[li].uv.y for li in poly.loop_indices) / len(poly.loop_indices)
                r, g, b = arr[max(0, min(h - 1, int(v * h))), max(0, min(w - 1, int(u * w))), :3]
                val = max(r, g, b); sat = (val - min(r, g, b)) / max(1e-5, val)
                in_exact_pocket = (abs(c.x) >= 0.0214 and c.y >= -0.0040 and -0.031 <= c.z <= -0.007) or (c.y >= 0.0072 and -0.053 <= c.z <= -0.046)
                if not ((val > 0.28 and sat < 0.20) if in_exact_pocket else (val > 0.45 and sat < 0.12)): continue
            poly.material_index = mi_trim; cnt += 1
        me.update(); st["shells"] += 1; st["polys_reassigned"] += cnt
        if is_stack: stack_to_cut.append(sh)
    if stack_to_cut and callable(xray.get("apply_nokia_cutout")): xray["apply_nokia_cutout"](stack_to_cut)
    return st


def _flush_left_vise_jaw(scene: Any, col: Any) -> dict[str, Any]:
    """Attach solid beveled brushed-steel jaw plate to bench_vice_clamp so left jaw closes 0.0mm flush onto Phone #1 (-0.0233m)."""
    clamp = bpy.data.objects.get("bench_vice_clamp")
    jaw_mat = bpy.data.materials.get("Mat_P21_ViceJawSteel")
    if clamp is None or jaw_mat is None: return {"created": False}
    if (old := bpy.data.objects.get("bench_vice_clamp_jaw_flush")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    scene.frame_set(584); bpy.context.view_layer.update()
    inv_mw = clamp.matrix_world.inverted()
    bm = bmesh.new()
    m_box = Matrix.Translation((-0.03605, 0.0, 1.0735)) @ Matrix.Diagonal((0.0255, 0.1410, 0.0280, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=inv_mw @ m_box)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
    for by in (-0.046, 0.0, 0.046):
        m_bolt = inv_mw @ Matrix.Translation((-0.0360, by, 1.0898))
        hv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0052, radius2=0.0052, depth=0.0050, matrix=m_bolt)["verts"]
        bmesh.ops.bevel(bm, geom=list({e for u in hv for e in u.link_edges}), offset=0.00075, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces: f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new("Mesh_bench_vice_clamp_jaw_flush"); me.materials.append(jaw_mat); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new("bench_vice_clamp_jaw_flush", me); ob.parent = clamp; col.objects.link(ob)
    if (ll_v := bpy.data.collections.get("LL_P21_ViseMetal")) is not None and ob.name not in ll_v.objects: ll_v.objects.link(ob)
    return {"created": True, "obj": ob.name, "flush_x": -0.0233}


def _fix_f0842_sparks_bullet_tip_and_f0782_splinters(col: Any, gun: dict[str, Any], xray: dict[str, Any], C: Any) -> dict[str, Any]:
    """Kill matte peach blob at f0842, shade expanding metallic copper/lead tip, bore-clamp sparks <=14mm & add f0782 splinters."""
    tf, z_ln = int(C.TOTAL_FRAMES), float(C.Z_LINE)
    _hide_perm(bpy.data.objects.get("VFX_P21_Q2_XRayImpactPlasma"))

    if (m_cu := bpy.data.materials.get("Mat_P21_BulletCopperHero")) is not None and m_cu.use_nodes and m_cu.node_tree:
        for nd in m_cu.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[6].is_linked:
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.96, 0.52, 0.19, 1.0), (0.56, 0.28, 0.10, 1.0)
            elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Max"].default_value) - 0.24) < 0.03:
                nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.10, 0.20
    if (m_lb := bpy.data.materials.get("Mat_P21_BulletLeadBase")) is not None and m_lb.use_nodes and m_lb.node_tree:
        for nd in m_lb.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[6].is_linked:
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.58, 0.34, 0.15, 1.0), (0.34, 0.22, 0.14, 1.0)
            elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Max"].default_value) - 0.44) < 0.05:
                nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.20, 0.30
    if (bul := gun.get("bullet")) is not None and bul.type == "MESH" and bul.data:
        m_tip = bpy.data.materials.get("Mat_P21_BulletMushroomLead") or bpy.data.materials.new("Mat_P21_BulletMushroomLead")
        m_tip.use_nodes = True; ntt = m_tip.node_tree; ntt.nodes.clear()
        to, tb = ntt.nodes.new("ShaderNodeOutputMaterial"), ntt.nodes.new("ShaderNodeBsdfPrincipled")
        tb.inputs["Base Color"].default_value, tb.inputs["Metallic"].default_value, tb.inputs["Roughness"].default_value = (0.62, 0.54, 0.44, 1.0), 0.96, 0.22
        if "Anisotropic" in tb.inputs: tb.inputs["Anisotropic"].default_value = 0.0
        ntt.links.new(tb.outputs["BSDF"], to.inputs["Surface"])
        mi_tip = bul.data.materials.find(m_tip.name)
        if mi_tip < 0: bul.data.materials.append(m_tip); mi_tip = len(bul.data.materials) - 1
        for poly in bul.data.polygons:
            if poly.center.y > -0.0014: poly.material_index = mi_tip
        bul.data.update()
    if (xrim := bpy.data.objects.get("L_P21_XRayBulletRim")) is not None and xrim.data and xrim.data.animation_data and xrim.data.animation_data.action:
        for fc in SA.iter_action_fcurves(xrim.data.animation_data.action, getattr(xrim.data.animation_data, "action_slot", None)):
            if fc.data_path == "energy":
                for kp in fc.keyframe_points: kp.co.y *= 1.65; kp.handle_left.y *= 1.65; kp.handle_right.y *= 1.65

    clamped = 0
    for o in bpy.data.objects:
        if not o.name.startswith(("VFX_P21_SteelSpark_", "VFX_P21_MoltenChip_")): continue
        if o.name.startswith("VFX_P21_SteelSpark_") and o.type == "MESH" and o.data and not o.get("_r4_short"):
            for v in o.data.vertices: v.co.x *= 0.80; v.co.y *= 0.34; v.co.z *= 0.80
            o.data.update(); o["_r4_short"] = True
        if not (o.animation_data and o.animation_data.action): continue
        fcs = {fc.array_index: fc for fc in SA.iter_action_fcurves(o.animation_data.action, getattr(o.animation_data, "action_slot", None)) if fc.data_path == "location"}
        if 0 in fcs and 1 in fcs and 2 in fcs:
            for kp in fcs[0].keyframe_points:
                kp.co.y = min(0.0106, max(-0.008, float(kp.co.y))); kp.handle_left.y = kp.handle_right.y = kp.co.y
            for kp in fcs[2].keyframe_points:
                kp.co.y = max(z_ln - 0.0052, min(z_ln + 0.0052, float(kp.co.y))); kp.handle_left.y = kp.handle_right.y = kp.co.y
            for kp in fcs[1].keyframe_points:
                by_f = float(C.bullet_pos_at(float(kp.co.x))[1])
                kp.co.y = max(by_f - 0.0110, min(by_f + 0.0005, float(kp.co.y))); kp.handle_left.y = kp.handle_right.y = kp.co.y
            for fc in fcs.values(): fc.update()
            clamped += 1
    if (msp := bpy.data.materials.get("Mat_P21_SteelSparks")) is not None and msp.use_nodes and msp.node_tree:
        for nd in msp.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[6].is_linked:
                nd.inputs[6].default_value, nd.inputs[7].default_value = (1.0, 0.24, 0.003, 1.0), (1.0, 0.54, 0.014, 1.0)

    for o in list(bpy.data.objects):
        if o.name.startswith("VFX_P21_R4_Frac782_"): bpy.data.objects.remove(o, do_unlink=True)
    m_s_nv = bpy.data.materials.get("Mat_P21_DebrisNavy") or bpy.data.materials.get("Mat_P21_Nokia_NavyPolycarb")
    m_s_pc = bpy.data.materials.get("Mat_P21_DebrisPCB") or bpy.data.materials.get("Mat_P21_Nokia_PCB")
    rng, splinters = random.Random(7824), []
    y_frac = float(C.Y_STACK_FRONT) + float(C.NOKIA_THICK)
    ll_xr = bpy.data.collections.get("LL_P21_XRayInterior")
    for k in range(10):
        bm = bmesh.new(); sx, sy, sz = rng.uniform(0.0014, 0.0026), rng.uniform(0.0016, 0.0036), rng.uniform(0.0014, 0.0032)
        vs = [bm.verts.new((rng.uniform(-sx, sx), rng.uniform(-sy, sy), rng.uniform(-sz, sz))) for _ in range(5)]
        for tri in ((0, 1, 2), (1, 3, 2), (3, 0, 2), (0, 4, 1), (1, 4, 3), (3, 4, 0)): bm.faces.new((vs[tri[0]], vs[tri[1]], vs[tri[2]])).smooth = False
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00018, segments=1, affect="EDGES", clamp_overlap=True)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        me = bpy.data.meshes.new(f"Mesh_VFX_P21_R4_Frac782_{k:02d}"); me.materials.append(m_s_pc if k % 2 == 0 else m_s_nv)
        bm.to_mesh(me); bm.free(); so = bpy.data.objects.new(f"VFX_P21_R4_Frac782_{k:02d}", me)
        so.visible_shadow = False; col.objects.link(so)
        if ll_xr is not None and so.name not in ll_xr.objects: ll_xr.objects.link(so)
        ang = math.tau * k / 10.0 + rng.uniform(-0.22, 0.22); dz_m = (0.0042 + 0.0024 * (k % 3)) * math.sin(ang)
        dy_m = 0.0028 + 0.0052 * ((k * 3) % 5) / 4.0; x0_s = 0.0055 + 0.0048 * ((k * 7) % 5) / 4.0
        for fr, u in ((768, 0.0), (776, 0.35), (782, 0.65), (796, 0.92), (814, 1.0)):
            sc = SA.smoothstep(768.0, 774.0, float(fr)) * (1.0 - SA.smoothstep(802.0, 814.0, float(fr)))
            so.location = Vector((x0_s + 0.0018 * u, y_frac - 0.0020 + dy_m * u, z_ln + dz_m * (0.25 + 0.75 * u)))
            so.rotation_euler = Euler((1.4 * k + 5.0 * u, -1.1 * k + 4.0 * u, 0.8 * k + 6.0 * u), "XYZ")
            so.scale = Vector((sc, sc, sc)); so.keyframe_insert("location", frame=fr); so.keyframe_insert("rotation_euler", frame=fr); so.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(so, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(so, [(768, 814)], total_frames=tf); splinters.append(so)
    return {"sparks_clamped": clamped, "splinters_782": len(splinters)}


def _fix_muzzle_flash_rewind_rim_and_clamp(scene: Any, col: Any, gun: dict[str, Any], C: Any) -> dict[str, Any]:
    """True smoke delay, billowing non-cone molten amber-gold AgX muzzle flash, rear bullet rim & 6.0/2.0 firefly clamp."""
    tf, f_rw0, f_rw1 = int(C.TOTAL_FRAMES), int(C.BEATS["3A_REWIND_TRACK"][0]), int(C.BEATS["3A_REWIND_TRACK"][1])
    smoke_n = 0
    for snm, wins in (("V4_P21_MuzzleSmoke1", [(7, 38)]), ("V4_P21_MuzzleSmoke2", [(651, 682)]),
                      ("VFX_P21_MuzzleSmokeMain", [(7, 20), (651, 664)]), ("VFX_P21_MuzzleSmokeWisp", [(7, 20), (651, 664)])):
        if (so := bpy.data.objects.get(snm)) is not None: _clear_vis_and_rekey(so, wins, tf); smoke_n += 1

    # Resculpt MuzzleCore/Jet/SideFlare with rounded turbulent flame lobes (ZERO pole-pinched cone spike!)
    for nm, off, rx, ry, rz, tb, ph in (
        ("VFX_P21_MuzzleCore",      0.014, 0.0105, 0.0155, 0.0105, 0.28, 0.6),
        ("VFX_P21_MuzzleJet",       0.022, 0.0145, 0.0215, 0.0145, 0.34, 2.3),
        ("VFX_P21_MuzzleSideFlare", 0.010, 0.0185, 0.0125, 0.0185, 0.32, 4.1),
    ):
        if (fl := bpy.data.objects.get(nm)) is None or fl.type != "MESH" or not fl.data: continue
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, ux), max(0.0, 0.5 * (uy + 1.0))
            lobes = 1.0 + tb * (0.46 * math.sin(4.0 * ang + 3.2 * uy + ph) + 0.34 * math.cos(7.0 * ang - 3.8 * uy + ph) + 0.20 * math.sin(11.0 * ang + 2.4 * uy))
            env = 0.72 + 0.28 * math.sin(math.pi * u01)  # Rounded billowing plume (no double-zero needle pinch!)
            v.co = Vector((rx * ux * env * lobes, off + ry * uy * (0.86 + 0.14 * lobes), rz * uz * env * lobes))
        for f in bm.faces: f.smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(fl.data); bm.free(); fl.data.update()
    for m_nm, lo, hi, al in (("Mat_P21_MuzzleCore", 4.8, 7.6, 0.56), ("Mat_P21_MuzzleJet", 3.2, 5.8, 0.42), ("Mat_P21_MuzzleOuter", 2.0, 4.0, 0.28)):
        if bpy.data.materials.get(m_nm) is not None:
            m_pl = P21R3N._make_hot_amber_plasma(m_nm, gun.get("muzzle_root"), lo, hi, al, pw_val=2.8)
            for nd in m_pl.node_tree.nodes:
                if nd.type == "TEX_NOISE":
                    nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = 140.0, 7.0, 0.68
                    if "Distortion" in nd.inputs: nd.inputs["Distortion"].default_value = 0.85
                elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["From Min"].default_value) - 0.30) < 0.05 and float(nd.inputs["To Max"].default_value) <= 1.05:
                    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = 0.38, 0.78
                elif nd.type == "VALTORGB":
                    els = nd.color_ramp.elements
                    els[0].position, els[0].color = 0.36, (1.0, 0.14, 0.001, 1.0)
                    els[1].position, els[1].color = 0.58, (1.0, 0.34, 0.008, 1.0)
                    els[-1].position, els[-1].color = 0.80, (1.0, 0.65, 0.028, 1.0)

    trk, bul = gun.get("bullet_tracker"), gun.get("bullet")
    rw_rim = P21R3N._new_light(col, "L_P21_R3_RewindBulletRim", "AREA", (0.11, -0.15, 0.055), (0.0, -0.0155, 0.0), 0.0, 3300.0, sz=0.18, sy=0.14, spread=72.0, glossy=True, diff=0.55, spec=1.80)
    if trk is not None:
        rw_rim.parent = trk; rw_rim.location = Vector((0.11, -0.15, 0.055))
        rw_rim.rotation_euler = (Vector((0.0, -0.0155, 0.0)) - rw_rim.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    P21R3N._link_light_only(rw_rim, "LL_P21_R3_RewindBullet", [bul])
    P21OPT.rekey_energy(rw_rim, ((1, 0.0), (f_rw0 - 1, 0.0), (f_rw0, 28.0), (f_rw1, 28.0), (f_rw1 + 1, 0.0), (tf, 0.0)))
    SA.keyframe_visibility(rw_rim, [(f_rw0, f_rw1)], total_frames=tf)

    if hasattr(scene, "cycles"):
        scene.cycles.sample_clamp_direct = 6.0
        scene.cycles.sample_clamp_indirect = 2.0
    return {"smoke_rekeyed": smoke_n, "rewind_rim": rw_rim.name, "clamp_direct": 6.0, "clamp_indirect": 2.0}


def apply_p21_r4_nokia_vfx_fixes(scene: Any, col: Any, C: Any, ctx: dict[str, Any]) -> dict[str, Any]:
    """Master S3-21 QA-R4 Debris/Halo, Dark Side Ovals/Latches, Flush Left Jaw, Bore Sparks, f782 Splinters & AgX Muzzle Pass."""
    d_st = _cull_vise_debris_darken_shards_and_fix_halo(scene, ctx["nokia"], C)
    o_st = _darken_all_nokia_side_ovals_and_latches(ctx["nokia"], ctx["xray"])
    j_st = _flush_left_vise_jaw(scene, col)
    x_st = _fix_f0842_sparks_bullet_tip_and_f0782_splinters(col, ctx["gun"], ctx["xray"], C)
    m_st = _fix_muzzle_flash_rewind_rim_and_clamp(scene, col, ctx["gun"], C)
    print(f"[V5R4-NOKIA PASS] debris={d_st} | ovals={o_st} | jaw={j_st} | xray={x_st} | muzzle={m_st}", flush=True)
    return {"debris": d_st, "ovals": o_st, "jaw": j_st, "xray": x_st, "muzzle": m_st}
