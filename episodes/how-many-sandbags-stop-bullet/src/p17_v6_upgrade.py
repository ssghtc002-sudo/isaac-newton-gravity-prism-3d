"""p17_v6_upgrade.py — S3-17 Sandbags V6 Wave-2 Cinema Overhaul (Full-Shell X-Ray, Zero Blue, f/7.1 Bullet-Cam & Headshot Twist; <= 340L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import p17_hero_acting as ACT, p17_v4_upgrade as V4UP, p17_v5_env_props as V5ENV  # noqa: E402
import p17_v5_upgrade as V5UP, p17_xray_sand as XRS, studio_animation as SA, studio_v6_cinema as V6  # noqa: E402

_mn, _mr, _mx = V5ENV._mn, V5ENV._mr, V5ENV._mx
_EXTRA_LENS_KEYS = ("titaniumbezel", "opticrim", "opticalglass", "xray_optic", "xray_titanium", "xray_optical")
_LEGACY_XRAY_HIDE = ("Hero_P17_XRay_BurlapFacade", "Hero_P17_XRay_BurlapShell", "Hero_P17_XRay_SandInterior", "Hero_P17_XRay_QuartzGrains", "Hero_P17_XRay_ForceChains", "Hero_P17_XRay_TitaniumBezel", "Hero_P17_XRay_OpticRim", "Hero_P17_XRay_OpticalGlass", "L_P17_XRayBurlapSun", "L_P17_XRayMicroKey", "L_P17_XRayMicroRim")

def _hide_perm(obj: Any) -> None:
    if obj is None: return
    V6._hide_permanently(obj)
    for ch in getattr(obj, "children_recursive", ()):
        if ch.type != "EMPTY": V6._hide_permanently(ch)
def _kf_sock(sock: Any, keys: list[tuple[int, float]], nt: Any) -> None:
    for fr, v in keys: sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
def _link_pairs(nt: Any, pairs: tuple[tuple[Any, Any], ...]) -> None:
    for a, b in pairs: nt.links.new(a, b)

def _build_full_shell_xray_bag(col_v6: Any, bag_src: Any, vis: tuple[int, int], tf: int) -> bpy.types.Object | None:
    """Clone full plump 3D sandbag with warm sand-tan architectural X-ray shell (ZERO circular lens, ZERO blue!)."""
    if bag_src is None or bag_src.data is None: return None
    me = bag_src.data.copy(); me.name = "Mesh_V6_P17_FullShell_XRayBag"
    pts = None
    if me.shape_keys and "BagSlumpCrease" in me.shape_keys.key_blocks:
        s0, s1 = me.shape_keys.reference_key.data, me.shape_keys.key_blocks["BagSlumpCrease"].data
        pts = [s0[i].co.lerp(s1[i].co, 0.35) for i in range(len(s0))]
    ob = bpy.data.objects.new("V6_P17_FullShell_XRayBag", me); ob.location, ob.visible_shadow = bag_src.location.copy(), False
    if me.shape_keys: ob.shape_key_clear()
    if pts is not None:
        for i, co in enumerate(pts): me.vertices[i].co = co
    me.materials.clear()
    me.materials.append(V6.make_full_shell_xray_material("Mat_V6_P17_FullShellBurlapXRay", tint_rgb=(0.48, 0.36, 0.22), edge_alpha=0.18, core_alpha=0.02))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
    if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    col_v6.objects.link(ob); SA.keyframe_visibility(ob, [vis], total_frames=tf)
    return ob

def _build_full_quartz_cloud(col_v6: Any, bag_root: Any, bul_root: Any, C: Any, vis: tuple[int, int], tf: int) -> bpy.types.Object:
    """Full-sandbag 3D faceted quartz crystal volume with clear bullet sightline & animated radial push."""
    f0, f1 = vis
    prog_keys = [(fr, max(0.0, float(C.force_chain_progress_at(float(fr)))) ** 0.55) for fr in sorted(set(list(range(f0, f1 + 1, 6)) + [f0, int(C.EV["chains_lock"]), int(C.EV["bullet_stop"]), f1]))]
    mat = bpy.data.materials.get("Mat_V6_P17_FullQuartzGrains") or bpy.data.materials.new("Mat_V6_P17_FullQuartzGrains")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bs, vor, ns, tc_o, tc_b, sep_b, dist_b, pv, lp, tr, mxs = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeTexCoord", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeVectorMath", "ShaderNodeValue", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc_b.object, dist_b.operation, dist_b.inputs[1].default_value = bul_root, "DISTANCE", (0.0, 0.012, 0.0)
    vor.feature, vor.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = "F1", 320.0, 140.0, 6.0
    _link_pairs(nt, ((tc_o.outputs["Object"], vor.inputs["Vector"]), (tc_o.outputs["Object"], ns.inputs["Vector"]), (tc_b.outputs["Object"], sep_b.inputs["Vector"]), (tc_b.outputs["Object"], dist_b.inputs[0])))
    _kf_sock(pv.outputs[0], prog_keys, nt)
    reach = _mn(nt, "ADD", 0.018, _mn(nt, "MULTIPLY", pv.outputs[0], 0.125))
    stress = _mn(nt, "MULTIPLY", _mr(nt, sep_b.outputs["Y"], -0.008, 0.016, 0.0, 1.0), _mr(nt, _mn(nt, "SUBTRACT", reach, dist_b.outputs["Value"]), -0.004, 0.036, 0.0, 1.0), True)
    c_q = _mx(nt, "RGBA", vor.outputs["Distance"], (0.76, 0.54, 0.24, 1.0), _mx(nt, "RGBA", ns.outputs["Fac"], (0.58, 0.39, 0.16, 1.0), (0.76, 0.54, 0.24, 1.0)))
    bs.inputs["Base Color"].default_value = (0.76, 0.54, 0.24, 1.0)
    nt.links.new(_mx(nt, "RGBA", _mn(nt, "MULTIPLY", stress, 0.72, True), c_q, (0.92, 0.46, 0.08, 1.0)), bs.inputs["Base Color"])
    for k, v in (("Roughness", 0.78), ("Metallic", 0.0), ("IOR", 1.544), ("Coat Weight", 0.0), ("Transmission Weight", 0.0), ("Specular IOR Level", 0.16), ("Emission Strength", 0.0)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    _link_pairs(nt, ((lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]), (bs.outputs["BSDF"], mxs.inputs[1]), (tr.outputs["BSDF"], mxs.inputs[2]), (mxs.outputs["Shader"], out.inputs["Surface"])))

    rng, zl, yf, yb, y_stp = random.Random(170601), float(C.Z_LINE), float(C.Y_BAG_FRONT), float(C.Y_BAG_BACK), float(C.Y_BULLET_STOP)
    yc, hy, zb, zt = 0.5 * (yf + yb), 0.5 * (yb - yf), float(C.Z_BAG_BASE) + 0.035, float(C.Z_BAG_TOP) - 0.035
    zc, hz, bm, meta = 0.5 * (zb + zt), 0.5 * (zt - zb), bmesh.new(), []
    for gi in range(2100):
        gy, gx = rng.uniform(yf + 0.010, yb - 0.012), rng.uniform(-0.105, 0.095)
        gz = zl + (rng.uniform(-0.075, 0.075) if (gi % 3 == 0) else rng.uniform(-0.175, 0.135))
        if ((gx / 0.175) ** 2 + ((gy - yc) / (hy * 0.88)) ** 2 + ((gz - zc) / (hz * 0.92)) ** 2) > 0.92: continue
        if (gy < y_stp + 0.014 and math.hypot(gx, gz - zl) < 0.0155) or (gx > 0.008 and gy < y_stp + 0.012 and abs(gz - zl) < 0.0165): continue
        rad, v0 = rng.uniform(0.00125, 0.00285), len(bm.verts)
        rot = Matrix.Rotation(rng.uniform(0.0, math.tau), 4, "X") @ Matrix.Rotation(rng.uniform(0.0, math.tau), 4, "Z")
        scl = Matrix.Diagonal((rad * rng.uniform(0.75, 1.25), rad * rng.uniform(0.80, 1.38), rad * rng.uniform(0.74, 1.28), 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=Matrix.Translation((gx, gy, gz)) @ rot @ scl)
        meta.append((v0, len(bm.verts), Vector((gx, gy, gz))))
    me = bpy.data.meshes.new("Mesh_V6_P17_FullQuartzGrains"); me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
    ob = bpy.data.objects.new("V6_P17_FullQuartzGrains", me); ob.parent, ob.visible_shadow = bag_root, False
    if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    col_v6.objects.link(ob); ob.shape_key_add(name="Basis", from_mix=False)
    for zname, y0, y1, fa, fb in (("Push_Early", 0.425, 0.482, 541, 640), ("Push_Mid", 0.482, 0.540, 610, 756), ("Push_Stop", 0.540, 0.625, 696, 828)):
        sk = ob.shape_key_add(name=zname, from_mix=False)
        for v0, v1, c in meta:
            w = SA.smoothstep(y0 - 0.012, y0 + 0.012, c.y) * (1.0 - SA.smoothstep(y1 - 0.012, y1 + 0.012, c.y)) * math.exp(-((c.z - zl) / 0.042) ** 2)
            if w > 0.02:
                off = Vector((0.0, 0.008 * w, (1.0 if c.z >= zl else -1.0) * 0.0075 * w))
                for idx in range(v0, v1): sk.data[idx].co = ob.data.vertices[idx].co + off
        for fr in (f0, max(f0, fa - 2), int(0.5 * (fa + fb)), fb, f1):
            sk.value = SA.smoothstep(float(fa), float(fb), float(fr)); sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(ob.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [vis], total_frames=tf)
    return ob


def _build_full_force_chains(col_v6: Any, bag_root: Any, bul_root: Any, C: Any, vis: tuple[int, int], tf: int) -> bpy.types.Object:
    """Full-frame 3D branching golden-amber quartz friction chains radiating sideways across sandbag (ZERO blue!)."""
    f0, f1 = vis
    prog_keys = [(fr, max(0.0, float(C.force_chain_progress_at(float(fr)))) ** 0.52)
                 for fr in sorted(set(list(range(f0, f1 + 1, 4)) + [f0, int(C.EV["chains_lock"]), int(C.EV["bullet_stop"]), f1]))]
    mat = bpy.data.materials.get("Mat_V6_P17_FullForceChains") or bpy.data.materials.new("Mat_V6_P17_FullForceChains")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bs, lw, ns, dist, sep_b, pv, tc_bu, tc_bg, tr, mx_a, lp, mx_s = (
        nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLayerWeight", "ShaderNodeTexNoise",
                                  "ShaderNodeVectorMath", "ShaderNodeSeparateXYZ", "ShaderNodeValue", "ShaderNodeTexCoord",
                                  "ShaderNodeTexCoord", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader")
    )
    tc_bu.object, tc_bg.object, dist.operation, dist.inputs[1].default_value = bul_root, bag_root, "DISTANCE", (0.0, 0.010, 0.0)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, lw.inputs["Blend"].default_value = 95.0, 5.0, 0.42
    _link_pairs(nt, ((tc_bu.outputs["Object"], dist.inputs[0]), (tc_bu.outputs["Object"], ns.inputs["Vector"]), (tc_bg.outputs["Object"], sep_b.inputs["Vector"])))
    _kf_sock(pv.outputs[0], prog_keys, nt)
    core = _mn(nt, "POWER", _mn(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True), 1.5, True)
    reach = _mn(nt, "ADD", 0.010, _mn(nt, "MULTIPLY", pv.outputs[0], 0.165))
    reveal = _mn(nt, "MULTIPLY", _mr(nt, _mn(nt, "SUBTRACT", reach, dist.outputs["Value"]), -0.004, 0.016, 0.0, 1.0), _mr(nt, pv.outputs[0], 0.0, 0.04, 0.0, 1.0), True)
    in_bag = _mr(nt, sep_b.outputs["Y"], float(C.Y_BAG_FRONT) + 0.002, float(C.Y_BAG_FRONT) + 0.008, 0.0, 1.0)
    hot = _mn(nt, "MULTIPLY", core, _mr(nt, dist.outputs["Value"], 0.010, 0.150, 1.0, 0.32), True)
    bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = (1.0, 0.52, 0.08, 1.0), 0.88, 0.24
    if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.55
    nt.links.new(_mx(nt, "RGBA", hot, (0.46, 0.16, 0.02, 1.0), (1.0, 0.52, 0.08, 1.0)), bs.inputs["Base Color"])
    if "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = (1.0, 0.52, 0.08, 1.0)
        nt.links.new(_mx(nt, "RGBA", hot, (0.88, 0.30, 0.02, 1.0), (1.0, 0.52, 0.08, 1.0)), bs.inputs["Emission Color"])
    if "Emission Strength" in bs.inputs: nt.links.new(_mr(nt, hot, 0.0, 1.0, 0.55, 1.95), bs.inputs["Emission Strength"])
    fac = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", reveal, in_bag, True), _mr(nt, ns.outputs["Fac"], 0.15, 0.85, 0.88, 1.0), True)
    _link_pairs(nt, ((fac, mx_a.inputs["Fac"]), (tr.outputs["BSDF"], mx_a.inputs[1]), (bs.outputs["BSDF"], mx_a.inputs[2]),
                     (lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]), (mx_a.outputs["Shader"], mx_s.inputs[1]),
                     (tr.outputs["BSDF"], mx_s.inputs[2]), (mx_s.outputs["Shader"], out.inputs["Surface"])))

    rng, bm, rings_mid = random.Random(91706), bmesh.new(), []
    def _clamp_bag(v: Vector) -> tuple[Vector, bool]:
        cl = Vector((max(-0.055, min(0.055, v.x)), max(0.002, min(0.130, v.y)), max(-0.155, min(0.130, v.z))))
        return cl, (cl - v).length > 1e-4

    def _branch(p0: Vector, ang_deg: float, length: float, r0: float, r1: float, depth: int, rec: bool = False) -> None:
        n_seg, pts, cur, ang = (9 if depth == 0 else (6 if depth == 1 else 4)), [p0.copy()], p0.copy(), math.radians(ang_deg)
        for s in range(1, n_seg + 1):
            ang = max(-1.46, min(1.46, ang + rng.uniform(-0.22, 0.22))); step = length / float(n_seg)
            nxt, hit = _clamp_bag(Vector((cur.x + rng.uniform(-0.007, 0.007), cur.y + step * math.cos(ang), cur.z + step * math.sin(ang))))
            if (nxt - cur).length < 0.001: break
            cur = nxt; pts.append(cur.copy())
            if rec and s in (3, 6): rings_mid.append((s, cur.copy()))
            if depth < 2 and s in ((3, 5, 7) if depth == 0 else (2, 4)) and rng.random() < (0.90 if depth == 0 else 0.62):
                bmesh.ops.create_icosphere(bm, subdivisions=1, radius=max(SA.lerp(r0, r1, s / float(n_seg)), 0.0008) * 1.45, matrix=Matrix.Translation(cur))
                sgn = 1.0 if (math.sin(ang) >= 0.0 if rng.random() < 0.68 else rng.random() < 0.5) else -1.0
                _branch(cur, max(-84.0, min(84.0, math.degrees(ang) + sgn * rng.uniform(20.0, 42.0))), length * rng.uniform(0.48, 0.68), r0 * 0.70, r1 * 0.68, depth + 1)
            if hit: break
        XRS._sweep_chain(bm, pts, r0, r1, n_rg=(8 if depth == 0 else 6))

    for deg in (-80.0, -64.0, -48.0, -32.0, -16.0, 0.0, 16.0, 32.0, 48.0, 64.0, 80.0):
        ra = math.radians(deg)
        _branch(Vector((rng.uniform(-0.006, 0.006), 0.011 + 0.005 * math.cos(ra), 0.008 * math.sin(ra))), deg, rng.uniform(0.115, 0.148), 0.00175, 0.00058, 0, rec=True)
    for ring_s in (3, 6):
        nodes = sorted([p for rs, p in rings_mid if rs == ring_s], key=lambda v: math.atan2(v.z, v.y))
        for pa, pb in zip(nodes, nodes[1:]):
            if 0.010 < (pb - pa).length < 0.068:
                mid = _clamp_bag(0.5 * (pa + pb) + Vector((rng.uniform(-0.004, 0.004), rng.uniform(0.003, 0.010), rng.uniform(-0.004, 0.004))))[0]
                XRS._sweep_chain(bm, [pa, mid, pb], 0.00095, 0.00075, n_rg=6)

    me = bpy.data.meshes.new("Mesh_V6_P17_FullForceChains"); me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("V6_P17_FullForceChains", me); ob.parent, ob.visible_shadow = bul_root, False
    if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    col_v6.objects.link(ob); SA.keyframe_visibility(ob, [vis], total_frames=tf)
    return ob


def _upgrade_full_shell_teardown_and_bullet(scene: Any, col_v6: Any, props: dict[str, Any], xray: dict[str, Any], gun: dict[str, Any], C: Any) -> dict[str, Any]:
    """Kill circular X-ray lens -> full-frame warm translucent burlap shell + 3D quartz chains + 1.6x copper Hero Bullet."""
    tf, vis = int(C.TOTAL_FRAMES), (int(C.BEATS["3_XRAY_CHAINS"][0]), int(C.BEATS["4_XRAY_STOP"][1]))
    killed = V6.kill_circular_xray_lens(scene, extra_keys=_EXTRA_LENS_KEYS)
    for nm in _LEGACY_XRAY_HIDE: _hide_perm(bpy.data.objects.get(nm))
    bag_src = props.get("sandbag_obj") or bpy.data.objects.get("P17_Sandbag_Main")
    bag_root = xray.get("bag_root") or bpy.data.objects.get("Hero_P17_XRayBagRoot")
    bul_root = xray.get("bullet_root") or bpy.data.objects.get("Hero_P17_XRayBulletRoot")
    shell_o = _build_full_shell_xray_bag(col_v6, bag_src, vis, tf)
    grains_o = _build_full_quartz_cloud(col_v6, bag_root, bul_root, C, vis, tf)
    chains_o = _build_full_force_chains(col_v6, bag_root, bul_root, C, vis, tf)

    b_obj = gun.get("bullet") or bpy.data.objects.get("Hero_P17_Bullet")
    if b_obj is not None:
        if b_obj.animation_data and b_obj.animation_data.action:
            for fc in SA.iter_action_fcurves(b_obj.animation_data.action, getattr(b_obj.animation_data, "action_slot", None)):
                if fc.data_path == "scale":
                    for kp in fc.keyframe_points:
                        if vis[0] <= kp.co.x <= vis[1]: kp.co.y = kp.handle_left.y = kp.handle_right.y = 1.65
                    fc.update()
        for fr, sc in ((vis[0] - 1, float(C.bullet_hero_scale_at(vis[0] - 1))), (vis[0], 1.65), (int(C.EV["chains_lock"]), 1.65), (int(C.EV["bullet_stop"]), 1.65), (vis[1], 1.65), (vis[1] + 1, 1.0)):
            b_obj.scale = Vector((sc, sc, sc)); b_obj.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(b_obj, "CONSTANT", frames=[vis[0] - 1, vis[1]], data_paths=("scale",))
        b_obj.hide_render = b_obj.hide_viewport = True
        for fr in (int(C.EV["headshot_fire"]), tf): b_obj.keyframe_insert("hide_render", frame=fr); b_obj.keyframe_insert("hide_viewport", frame=fr)
        SA.set_fcurve_interp(b_obj, "CONSTANT", data_paths=("hide_render", "hide_viewport"))
        if b_obj.data and b_obj.data.materials and (m_cu := b_obj.data.materials[0]) and m_cu.use_nodes and m_cu.node_tree:
            nt_b = m_cu.node_tree
            if (bs_b := next((n for n in nt_b.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
                for nd in nt_b.nodes:
                    if nd.type == "MIX" and nd.data_type == "RGBA" and nd.blend_type == "MIX": nd.inputs[6].default_value, nd.inputs[7].default_value = (0.95, 0.40, 0.10, 1.0), (0.74, 0.28, 0.06, 1.0)
                [nt_b.links.remove(lk) for k in ("Roughness", "Coat Weight") if k in bs_b.inputs for lk in list(bs_b.inputs[k].links)]
                bs_b.inputs["Base Color"].default_value, bs_b.inputs["Metallic"].default_value, bs_b.inputs["Roughness"].default_value = (0.95, 0.40, 0.10, 1.0), 0.98, 0.14
                for k, v in (("Coat Weight", 0.0), ("Specular Tint", (0.98, 0.60, 0.26, 1.0)), ("Anisotropic", 0.52)):
                    if k in bs_b.inputs: bs_b.inputs[k].default_value = v

    ll_col = bpy.data.collections.get("LL_V6_P17_XRayTeardown") or bpy.data.collections.new("LL_V6_P17_XRayTeardown")
    for o in (shell_o, grains_o, chains_o, b_obj):
        if o is not None and o.name not in ll_col.objects: ll_col.objects.link(o)
    for lnm, loc, tgt, en, kelv, sz in (("L_V6_P17_XRayKey", (0.58, 0.08, 1.56), (0.0, 0.50, 1.13), 15.0, 4800.0, 0.44),
                                        ("L_V6_P17_XRayRim", (0.48, 0.96, 0.96), (0.0, 0.52, 1.14), 9.5, 3400.0, 0.38)):
        ld = bpy.data.lights.new(f"{lnm}_Data", type="AREA"); ld.shape, ld.size, ld.energy, ld.color = "SQUARE", sz, en, (1.0, 0.94, 0.84)
        for k, v in (("use_temperature", True), ("temperature", kelv), ("spread", math.radians(85.0))):
            if hasattr(ld, k): setattr(ld, k, v)
        lo = bpy.data.objects.new(lnm, ld); lo.location, lo.visible_camera, lo.visible_transmission = Vector(loc), False, False
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_col
        col_v6.objects.link(lo); SA.keyframe_visibility(lo, [vis], total_frames=tf)
    return {"killed_lens": killed, "full_shell": shell_o.name if shell_o else "", "grains": grains_o.name, "chains": chains_o.name}


def _purge_blue_and_cool_washes(scene: Any) -> dict[str, Any]:
    """ZERO Blue Effects: purge all blue/cyan VFX, cool rim washes, blue trails & high-Kelvin blue tints."""
    res, warmed = V6.purge_all_blue_effects(scene), 0
    for ob in list(bpy.data.objects):
        if ob.type != "LIGHT" or not ob.data: continue
        nm, ld = ob.name.lower(), ob.data
        if "sky" in nm or "sun" in nm:
            if getattr(ld, "use_temperature", False) and float(getattr(ld, "temperature", 5500.0)) > 5800.0: ld.temperature, warmed = 5600.0, warmed + 1
            continue
        touched = False
        if getattr(ld, "use_temperature", False) and float(getattr(ld, "temperature", 5500.0)) > 5600.0: ld.temperature, touched = 5400.0, True
        if ld.color[2] > ld.color[0] * 1.06 or any(k in nm for k in ("cool", "blue", "cyan", "rewind")): ld.color, touched = (1.0, 0.95, 0.88), True
        warmed += int(touched)
    if (m_mc := bpy.data.materials.get("Mat_P17_MachCone")) and m_mc.node_tree:
        for nd in m_mc.node_tree.nodes:
            if nd.type == "EMISSION": nd.inputs["Color"].default_value = (1.0, 0.95, 0.88, 1.0)
    res["warmed_cool_lights"] = warmed
    return res


def _lock_bulletcam_fstop_71(cam_obj: Any, C: Any) -> int:
    """Lock f_stop = 7.1 across BOTH Bullet-Cam flight windows so brick wall & sandbag ahead are razor-clear."""
    b2_0 = int(C.EV["bullet_cam_2"])
    n = V6.enforce_bulletcam_target_visibility(cam_obj, [(22, 70), (b2_0, 538)], fstop=7.1, restore_fstop=7.1)
    if cam_obj and cam_obj.data and cam_obj.data.animation_data and cam_obj.data.animation_data.action:
        for fc in SA.iter_action_fcurves(cam_obj.data.animation_data.action, getattr(cam_obj.data.animation_data, "action_slot", None)):
            if fc.data_path == "dof.aperture_fstop":
                for kp in fc.keyframe_points:
                    if (22.0 <= float(kp.co.x) <= 72.0) or (float(b2_0) <= float(kp.co.x) <= 540.0): kp.co.y = kp.handle_left.y = kp.handle_right.y = 7.1
                fc.update()
        SA.set_fcurve_interp(cam_obj.data, "CONSTANT", frames=list(C.HARD_CUT_PRE_FRAMES))
    return n


def _build_panicked_climax_and_headshot(scene: Any, col_v6: Any, hero: dict[str, Any], props: dict[str, Any], cam_obj: Any, C: Any) -> dict[str, Any]:
    """Cut old empty-sack tail -> panicked 3/4 MCU ('Now you're dead.') + supersonic aar-paar headshot twist (f1240..1308)."""
    tf, zb, f_shot = int(C.TOTAL_FRAMES), float(C.Z_BENCH), int(C.EV["headshot_fire"])
    _hide_perm(bpy.data.objects.get("V5_P17_PatDustHalo"))
    rig, body = hero["rig"], hero["body"]
    base_pos = tuple((hero.get("pose_info") or {}).get("base_pos") or tuple(rig.location))
    z_bag = V4UP._sample_finger_bag_z(scene, props.get("sandbag_obj") or bpy.data.objects.get("P17_Sandbag_Main"), min(1210, tf), zb + 0.043)
    V4UP._clear_keys_from(rig, 1170)
    if body and body.data.shape_keys: V4UP._clear_keys_from(body.data.shape_keys, 1170)
    fl, pl = (-0.08, -0.996, 0.03), (-0.04, 0.03, -0.999)
    a_br = ACT._ap(0.220, 0.835, zb + 0.030, 0.242, 1.16, 1.07, (-1.0, 1.2, 1.0), fl, pl)
    a_pan_l = ACT._arm((0.232, 0.822, zb + 0.036), (0.258, 1.15, 1.08), (2.5, -1.6, -1.2), (-0.10, -0.992, 0.06), pl)
    a_pan_r = ACT._arm((-0.175, 0.760, max(zb + 0.034, z_bag + 0.024)), (-0.215, 1.08, 1.04), (2.5, 1.6, 1.2), (0.14, -0.986, 0.06), (0.06, -0.05, -0.996))
    a_rec_l = ACT._arm((0.255, 0.880, zb + 0.088), (0.275, 1.24, 1.12), (8.0, -2.5, -2.0), (-0.12, -0.975, 0.18), (-0.06, 0.18, -0.980))
    a_rec_r = ACT._arm((-0.240, 0.875, zb + 0.092), (-0.265, 1.22, 1.11), (8.0, 2.5, 2.0), (0.12, -0.975, 0.18), (0.06, 0.18, -0.980))
    f_drn = {"FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_BrowUp_Inner": 0.74, "FACS_BrowUp_Outer": 0.56, "FACS_JawOpen_Gasp": 0.44, "FACS_LipCornerDown": 0.46, "FACS_NeckTension": 0.54}
    f_pan = {"FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.90, "FACS_BrowUp_Outer": 0.74, "FACS_JawOpen_Gasp": 0.70, "FACS_NostrilFlare": 0.64, "FACS_NeckTension": 0.82, "FACS_LipCornerDown": 0.36}
    f_hit = {"FACS_Blink_Both": 0.0, "FACS_EyeWide_L": 0.90, "FACS_EyeWide_R": 0.90, "FACS_BrowUp_Inner": 0.94, "FACS_BrowUp_Outer": 0.80, "FACS_JawOpen_Gasp": 0.86, "FACS_NostrilFlare": 0.72, "FACS_NeckTension": 0.92}
    f_stn = {"FACS_Blink_Both": 0.0, "FACS_EyeWide_L": 0.90, "FACS_EyeWide_R": 0.90, "FACS_BrowUp_Inner": 0.84, "FACS_BrowUp_Outer": 0.70, "FACS_JawOpen_Gasp": 0.62, "FACS_LipCornerDown": 0.38, "FACS_NostrilFlare": 0.48}
    p_p = dict(spine=(2.6, 0.0, 0.6), neck=(-1.2, 0.0, -0.8), head=(-2.0, 0.6, -2.6), jaw=6.8, eye_p=-1.0, eye_yaw=0.0, lid=(-2.2, 0.0), arm_l=a_pan_l, arm_r=a_pan_r, hand_l="bench_brace", hand_r="sack_edge", leg_l=ACT._BRACE_LEG_L, leg_r=ACT._BRACE_LEG_R, root_off=(0.0, 0.002, -0.008))
    beats = [
        (1170, f_drn, {**p_p, "spine": (4.6, 0.0, 0.4), "head": (8.6, 0.4, 0.8), "eye_p": 8.8, "jaw": 4.2, "arm_l": a_br[0], "arm_r": a_br[1], "breath": -0.50}),
        (1182, f_pan, {**p_p, "spine": (3.2, 0.0, 0.4), "head": (-1.2, 0.4, -1.6), "eye_p": -0.6, "jaw": 6.0, "breath": 0.55}),
        (1200, f_pan, {**p_p, "spine": (1.8, -0.4, 0.8), "head": (-2.6, 0.8, -3.4), "eye_p": -1.2, "jaw": 7.4, "root_off": (0.0, 0.008, -0.010), "breath": -0.85}),
        *ACT._blink(1224, f_pan, {**p_p, "spine": (1.2, -0.5, 1.0), "head": (-3.0, 1.0, -3.8), "jaw": 7.6, "root_off": (0.0, 0.014, -0.012), "breath": 0.60}),
        (1239, f_pan, {**p_p, "spine": (0.8, -0.4, 1.0), "head": (-3.2, 1.0, -3.6), "jaw": 8.0, "root_off": (0.0, 0.016, -0.012), "breath": -0.90}),
        (1242, f_pan, {**p_p, "spine": (0.6, -0.4, 1.0), "head": (-3.4, 1.0, -3.6), "jaw": 8.4, "root_off": (0.0, 0.018, -0.012), "breath": -0.95}),
        (1244, f_hit, {**p_p, "spine": (-3.0, 1.2, -1.2), "neck": (-4.0, 1.8, -2.5), "head": (-9.0, 5.0, -6.8), "jaw": 9.2, "eye_p": -3.5, "lid": (-4.0, 0.0), "hand_l": "recoil_lift", "hand_r": "recoil_lift", "root_off": (0.008, 0.032, -0.018), "breath": -1.0}),
        (1249, f_hit, {**p_p, "spine": (-11.5, 4.2, -5.2), "neck": (-9.5, 5.2, -6.4), "head": (-22.0, 14.0, -14.0), "jaw": 10.0, "eye_p": -6.0, "lid": (-4.0, 0.0), "arm_l": a_rec_l, "arm_r": a_rec_r, "hand_l": "recoil_lift", "hand_r": "recoil_lift", "root_off": (0.024, 0.064, -0.032), "breath": -1.0}),
        (1268, f_stn, {**p_p, "spine": (-9.0, 5.5, -5.8), "neck": (-6.0, 6.0, -6.2), "head": (-14.0, 15.0, -11.5), "jaw": 6.4, "eye_p": -2.0, "lid": (-4.0, 0.0), "arm_l": a_rec_l, "arm_r": a_rec_r, "hand_l": "recoil_lift", "hand_r": "recoil_lift", "root_off": (0.032, 0.092, -0.092), "breath": -0.40}),
        (tf, f_stn, {**p_p, "spine": (-7.5, 6.2, -6.2), "neck": (-4.5, 6.5, -6.5), "head": (-9.0, 16.0, -12.0), "jaw": 5.2, "eye_p": 1.0, "lid": (-4.0, 0.0), "arm_l": a_rec_l, "arm_r": a_rec_r, "hand_l": "recoil_lift", "hand_r": "recoil_lift", "root_off": (0.038, 0.112, -0.140), "breath": -0.20}),
    ]
    with V5UP._fast_rig_ctx(scene, rig, keep_cam=True):
        pq: dict[str, Quaternion] = {}
        for fr, facs, kw in sorted((b for b in beats if b[0] <= tf), key=lambda x: x[0]): ACT._key_beat(rig, body, fr, pq, base_pos, facs, **kw)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
        if body and body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        rom = V5UP._rebalance_forearm_twist_58(rig, C)
    hs_info = V6.build_shocking_headshot_twist(scene, col_v6, rig, C.HERO_HEAD_CENTER, f_shot=f_shot, f_end=tf, cam=cam_obj)
    if body and body.data and body.data.shape_keys:
        V4UP._clear_keys_from(body.data.shape_keys, 1244, ("FACS_Blink_Both", "FACS_Wink_L", "FACS_Wink_R", "FACS_EyeWide_L", "FACS_EyeWide_R"))
        kbs = body.data.shape_keys.key_blocks
        for fr_e in (1244, 1249, 1268, 1294, tf):
            for sk_n, sk_v in (("FACS_Blink_Both", 0.0), ("FACS_Wink_L", 0.0), ("FACS_Wink_R", 0.0), ("FACS_EyeWide_L", 0.90), ("FACS_EyeWide_R", 0.90)):
                if sk_n in kbs: kbs[sk_n].value = sk_v; kbs[sk_n].keyframe_insert("value", frame=fr_e)
        SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    if rig and "head" in rig.pose.bones:
        rig.pose.bones["head"].rotation_mode = "QUATERNION"
        if rig.animation_data and rig.animation_data.action:
            for fc in SA.iter_action_fcurves(rig.animation_data.action, getattr(rig.animation_data, "action_slot", None)):
                if fc.data_path == 'pose.bones["head"].rotation_euler':
                    for i in range(len(fc.keyframe_points) - 1, -1, -1): fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
                    fc.update()
    if (hb := bpy.data.objects.get("V6_Headshot_Bullet")) is not None:
        ll_hb = bpy.data.collections.get("LL_V6_P17_HeadBullet") or bpy.data.collections.new("LL_V6_P17_HeadBullet")
        if hb.name not in ll_hb.objects: ll_hb.objects.link(hb)
        ld = bpy.data.lights.new("L_V6_P17_HeadBulletRim_Data", type="AREA"); ld.shape, ld.size, ld.energy, ld.color = "SQUARE", 0.35, 18.0, (1.0, 0.90, 0.72)
        lo = bpy.data.objects.new("L_V6_P17_HeadBulletRim", ld); hp = Vector(hs_info["head_pos"])
        lo.location, lo.visible_camera, lo.visible_diffuse = hp + Vector((0.35, -0.45, 0.42)), False, False
        lo.rotation_euler = (hp - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_hb
        col_v6.objects.link(lo); SA.keyframe_visibility(lo, [(f_shot, tf)], total_frames=tf)
    hs_info["rom_rebalance"] = rom; return hs_info


def apply_p17_v6_upgrade(
    scene: Any, env: dict[str, Any], gun: dict[str, Any], props: dict[str, Any],
    xray: dict[str, Any], hero: dict[str, Any], cam_obj: Any, C: Any, samples: int = 36,
) -> dict[str, Any]:
    """Master S3-17 V6 Wave-2 Overhaul: Full-Shell X-Ray, Zero Blue, f/7.1 Bullet-Cam & Shock Headshot Twist."""
    _ = (env, samples); tf = int(C.TOTAL_FRAMES); scene.frame_end = tf
    col_v6 = V4UP._ensure_col(scene, "P17_V6_Upgrade")
    xray_res = _upgrade_full_shell_teardown_and_bullet(scene, col_v6, props, xray, gun, C)
    fstop_n = _lock_bulletcam_fstop_71(cam_obj, C)
    hs_res = _build_panicked_climax_and_headshot(scene, col_v6, hero, props, cam_obj, C)
    blue_res = _purge_blue_and_cool_washes(scene)
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(36, int(getattr(scene.cycles, "transparent_max_bounces", 24)))
    audit = V6.audit_v6_scene(scene, f_bulletcam=448, f_xray=int(C.EV["chains_lock"]), f_headshot=int(C.EV["headshot_fire"]))
    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[P17 V6 DONE] audit={audit['passed']} fstop={audit['bulletcam_fstop']} hs_ok={audit['headshot_bullet_ok']} blue={blue_res}", flush=True)
    return {"xray_v6": xray_res, "blue_v6": blue_res, "bulletcam_f71_windows": fstop_n, "headshot_v6": hs_res, "audit_v6": audit}
