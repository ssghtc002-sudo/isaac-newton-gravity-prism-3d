"""p17_v4_upgrade.py — S3-17 Sandbags V4.2: Ransom-Rest, 26-Shard Brick, Jute Burlap, Low Dust & Limp-Sack Finale (<= 350L)."""
from __future__ import annotations
from contextlib import contextmanager
import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import cc0_assets, p17_hero_acting as ACT, studio_animation as SA, studio_rig_ik as RIK  # noqa: E402
import studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN  # noqa: E402
import studio_v4_gun_mount as V4GUN, studio_v4_physics as V4PHYS  # noqa: E402

_PH_CRATE_ID, _PH_BAG_ID, _Q_ID = "wooden_crate_01", "compost_bag_02", Quaternion((1.0, 0.0, 0.0, 0.0))
_FIRE_KEYS = ("shot1_fire", "shot2_fire", "burst_shot_1", "burst_shot_2", "burst_shot_3")
_ARM_BONES = ("upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L", "upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R")
def _ensure_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in scene.collection.children: scene.collection.children.link(col)
    return col
def _cache_roots() -> tuple[Path, ...]: return (Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR))), Path("/tmp/studio_cc0_cache"), Path("/mnt/studio_cache/cc0"))
def _hide_perm(obj: Any) -> None:
    if obj is not None: [(o.animation_data_clear(), setattr(o, "hide_viewport", True), setattr(o, "hide_render", True)) for o in (obj, *getattr(obj, "children_recursive", ()))]
def _clear_keys_from(id_block: Any, f_min: int, path_sub: tuple[str, ...] | None = None) -> None:
    ad = getattr(id_block, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if path_sub and not any(t in fc.data_path for t in path_sub): continue
            [fc.keyframe_points.remove(fc.keyframe_points[i], fast=True) for i in range(len(fc.keyframe_points) - 1, -1, -1) if float(fc.keyframe_points[i].co.x) >= float(f_min) - 0.1]
            fc.update()
@contextmanager
def _iso_hero(scene: Any, rig: Any):
    rbw = getattr(scene, "rigidbody_world", None); prev_rbw = bool(rbw.enabled) if rbw else False
    excl = [(lc, lc.exclude) for lc in bpy.context.view_layer.layer_collection.children if lc.collection.name != "P17_Hero_Acting"]
    saved = [(o, o.hide_viewport) for o in rig.children_recursive if o.type in ("MESH", "CURVES")]
    try:
        if rbw: rbw.enabled = False
        for lc, _ in excl: lc.exclude = True
        for o, _ in saved: o.hide_viewport = True
        yield
    finally:
        for o, hv in saved: o.hide_viewport = hv
        for lc, prev in excl: lc.exclude = prev
        if rbw: rbw.enabled = prev_rbw

def _make_terracotta_mat() -> bpy.types.Material:
    mat = bpy.data.materials.get("Mat_V4_P17_TerracottaInner") or bpy.data.materials.new("Mat_V4_P17_TerracottaInner")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, n1, n2, mix, ao, aom, bmp = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeBump"))
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 95.0, 9.0, 260.0, 8.0
    mix.data_type, mix.clamp_factor, mix.inputs[6].default_value, mix.inputs[7].default_value = "RGBA", True, (0.010, 0.003, 0.0015, 1.0), (0.026, 0.008, 0.004, 1.0)
    ao.samples, ao.inputs["Distance"].default_value, aom.data_type, aom.blend_type, aom.clamp_factor, aom.inputs[0].default_value = 8, 0.035, "RGBA", "MULTIPLY", True, 0.72
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.96, 0.0, 0.95, 0.0028
    for k, v in (("Specular IOR Level", 0.03), ("Diffuse Roughness", 0.92)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    [nt.links.new(a, b) for a, b in ((tc.outputs["Object"], n1.inputs["Vector"]), (tc.outputs["Object"], n2.inputs["Vector"]), (n1.outputs["Fac"], mix.inputs[0]), (mix.outputs[2], aom.inputs[6]), (ao.outputs["Color"], aom.inputs[7]), (aom.outputs[2], bsdf.inputs["Base Color"]), (n2.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"]))]
    return mat

def _make_chipped_brick_meshes(m_terra: bpy.types.Material, m_ext: bpy.types.Material) -> list[bpy.types.Mesh]:
    """6 rough multi-faceted irregular fractured terracotta brick chunks (flat-resting, zero tetrahedrons/origami)."""
    meshes: list[bpy.types.Mesh] = []
    for k, (rx, ry, rz) in enumerate(((0.014, 0.011, 0.0068), (0.019, 0.013, 0.0082), (0.016, 0.012, 0.0074), (0.022, 0.014, 0.0092), (0.012, 0.010, 0.0062), (0.025, 0.016, 0.0104))):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for vi, v in enumerate(bm.verts):
            p = v.co; jag = 0.72 + 0.34 * math.sin(3.7 * p.x + 2.9 * p.y + k * 1.7) + 0.24 * math.cos(5.3 * p.z - 4.1 * p.x + k * 2.3) + 0.14 * math.sin(9.1 * p.y + vi * 0.6)
            v.co = Vector((p.x * rx * jag, p.y * ry * jag, max(-rz * 0.78, min(rz * 0.85, p.z * rz * jag))))
        for f in bm.faces: f.smooth = False; f.material_index = 1 if (f.normal.y < -0.58 and k % 2 == 0) else 0
        me = bpy.data.meshes.new(f"Mesh_V4_P17_BrickChunk_{k}"); me.materials.append(m_terra); me.materials.append(m_ext)
        bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); meshes.append(me)
    return meshes

def _make_quartz_clump_meshes() -> list[bpy.types.Mesh]:
    mat = bpy.data.materials.get("Mat_V4_P17_QuartzSand") or bpy.data.materials.new("Mat_V4_P17_QuartzSand")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, oi, vor, mix, bmp = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeObjectInfo", "ShaderNodeTexVoronoi", "ShaderNodeMix", "ShaderNodeBump"))
    vor.inputs["Scale"].default_value, mix.data_type, mix.clamp_factor, mix.inputs[6].default_value, mix.inputs[7].default_value = 520.0, "RGBA", True, (0.16, 0.125, 0.072, 1.0), (0.34, 0.268, 0.160, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.94, 0.0, 0.68, 0.0005
    [setattr(bsdf.inputs[k], "default_value", v) for k, v in (("Specular IOR Level", 0.08), ("Coat Weight", 0.0), ("Diffuse Roughness", 0.90)) if k in bsdf.inputs]
    [nt.links.new(a, b) for a, b in ((tc.outputs["Object"], vor.inputs["Vector"]), (oi.outputs["Random"], mix.inputs[0]), (mix.outputs[2], bsdf.inputs["Base Color"]), (vor.outputs["Distance"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"]))]
    meshes: list[bpy.types.Mesh] = []
    for k in range(4):
        bm, r0 = bmesh.new(), 0.00125 + 0.00028 * k
        for gi in range(3):
            off = Vector((math.cos(gi * 2.1 + k) * r0 * 0.52, math.sin(gi * 2.1 - k) * r0 * 0.48, (gi - 1) * r0 * 0.40))
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r0 * (0.85 if gi == 0 else 0.64), matrix=Matrix.Translation(off) @ Matrix.Diagonal((1.0 + 0.20 * (k % 2), 0.88, 0.78 + 0.14 * (gi % 2), 1.0)))
        for f in bm.faces: f.smooth = False
        me = bpy.data.meshes.new(f"Mesh_V4_P17_SandClump_{k}"); me.materials.append(mat); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); meshes.append(me)
    return meshes

def _upgrade_jute_burlap_and_range_pbr(props: dict[str, Any], env: dict[str, Any]) -> None:
    """Dark golden-brown coarse woven jute burlap PBR, dark matte roof-beam timber & rougher fractured brick craters."""
    bag = props.get("sandbag_obj") or bpy.data.objects.get("P17_Sandbag_Main")
    b_mat = (props.get("materials") or {}).get("burlap_outer") or bpy.data.materials.get("P17_Mat_Burlap")
    if b_mat and b_mat.node_tree and (bsdf := next((nd for nd in b_mat.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)):
        nt, n = b_mat.node_tree, b_mat.node_tree.nodes.new
        tc, wx, wy, mw, mc, ao, aom, bm_j = (n(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeBump"))
        if bag is not None: tc.object = bag
        wx.wave_type = wy.wave_type = "BANDS"; wx.bands_direction, wy.bands_direction = "X", "Y"
        for w, sc, ds in ((wx, 46.0, 2.2), (wy, 44.0, 2.0)): w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value, w.inputs["Detail"].default_value = sc, ds, 4.0
        mw.data_type, mw.inputs[0].default_value, mc.data_type, mc.clamp_factor = "FLOAT", 0.50, "RGBA", True
        mc.inputs[6].default_value, mc.inputs[7].default_value = (0.062, 0.040, 0.020, 1.0), (0.175, 0.120, 0.064, 1.0)
        ao.samples, ao.inputs["Distance"].default_value, aom.data_type, aom.blend_type, aom.clamp_factor, aom.inputs[0].default_value = 8, 0.055, "RGBA", "MULTIPLY", True, 0.65
        bm_j.inputs["Strength"].default_value, bm_j.inputs["Distance"].default_value = 0.45, 0.0024
        [nt.links.new(a, b) for a, b in ((tc.outputs["Object"], wx.inputs["Vector"]), (tc.outputs["Object"], wy.inputs["Vector"]), (wx.outputs["Fac"], mw.inputs[2]), (wy.outputs["Fac"], mw.inputs[3]), (mw.outputs[0], mc.inputs[0]), (mc.outputs[2], aom.inputs[6]), (ao.outputs["Color"], aom.inputs[7]), (mw.outputs[0], bm_j.inputs["Height"]))]
        bc, dm = bsdf.inputs["Base Color"], n("ShaderNodeMix"); dm.data_type, dm.blend_type, dm.clamp_factor, dm.inputs[0].default_value = "RGBA", "MIX", True, 0.76
        if bc.is_linked:
            src_c = bc.links[0].from_socket; nt.links.remove(bc.links[0]); tp = n("ShaderNodeMix")
            tp.data_type, tp.blend_type, tp.clamp_factor, tp.inputs[0].default_value, tp.inputs[7].default_value = "RGBA", "MULTIPLY", True, 1.0, (0.42, 0.36, 0.28, 1.0)
            nt.links.new(src_c, tp.inputs[6]); nt.links.new(tp.outputs[2], dm.inputs[6])
        else: dm.inputs[6].default_value = (0.14, 0.095, 0.052, 1.0)
        nt.links.new(aom.outputs[2], dm.inputs[7]); nt.links.new(dm.outputs[2], bc)
        if (tv := nt.nodes.get("P17_BagTearVal")) is not None:
            for fr, v in ((536, 0.65), (540, 0.82)): tv.outputs[0].default_value = v; tv.outputs[0].keyframe_insert("default_value", frame=fr)
            vc, sp, rm, rc = (n(k) for k in ("ShaderNodeVertexColor", "ShaderNodeSeparateColor", "ShaderNodeMath", "ShaderNodeMix"))
            vc.layer_name, rm.operation, rm.use_clamp, rc.data_type, rc.clamp_factor, rc.inputs[7].default_value = "TearMask", "MULTIPLY", True, "RGBA", True, (0.014, 0.009, 0.004, 1.0)
            cur_s = bc.links[0].from_socket; nt.links.remove(bc.links[0])
            [nt.links.new(a, b) for a, b in ((vc.outputs["Color"], sp.inputs["Color"]), (sp.outputs["Green"], rm.inputs[0]), (tv.outputs[0], rm.inputs[1]), (rm.outputs["Value"], rc.inputs[0]), (cur_s, rc.inputs[6]), (rc.outputs[2], bc))]
        if bsdf.inputs["Normal"].is_linked: pn = bsdf.inputs["Normal"].links[0].from_socket; nt.links.remove(bsdf.inputs["Normal"].links[0]); nt.links.new(pn, bm_j.inputs["Normal"])
        nt.links.new(bm_j.outputs["Normal"], bsdf.inputs["Normal"]); [nt.links.remove(lk) for lk in list(bsdf.inputs["Roughness"].links)]; bsdf.inputs["Roughness"].default_value = 0.94
        [setattr(bsdf.inputs[k], "default_value", v) for k, v in (("Specular IOR Level", 0.08), ("Sheen Weight", 0.14), ("Sheen Roughness", 0.78), ("Sheen Tint", (0.28, 0.19, 0.10, 1.0))) if k in bsdf.inputs]
    env_root = env.get("env_root")
    for m_nm in ("Mat_P17_BallisticBaffle", "Mat_P17_RangeTimberPost"):
        if (tm := bpy.data.materials.get(m_nm)) and tm.node_tree:
            nt, n = tm.node_tree, tm.node_tree.nodes.new; nt.nodes.clear()
            out, bs, tc, mp, wv, ns, cm, bmp = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump"))
            if env_root is not None: tc.object = env_root
            mp.inputs["Scale"].default_value, wv.wave_type, wv.bands_direction = (0.45, 2.8, 2.8), "BANDS", "Z"
            wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 6.5, 4.2, 5.0, 24.0, 6.0
            cm.data_type, cm.clamp_factor, cm.inputs[6].default_value, cm.inputs[7].default_value = "RGBA", True, (0.028, 0.019, 0.013, 1.0), (0.062, 0.044, 0.029, 1.0)
            bs.inputs["Roughness"].default_value, bs.inputs["Metallic"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.88, 0.0, 0.36, 0.0025
            if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.07
            [nt.links.new(a, b) for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], wv.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (wv.outputs["Fac"], cm.inputs[0]), (cm.outputs[2], bs.inputs["Base Color"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"]))]
    if (pier := props.get("brick_pier") or bpy.data.objects.get("P17_Brick_Pier")) and pier.data:
        pier.data.polygons.foreach_set("use_smooth", [False] * len(pier.data.polygons))
        if pier.data.shape_keys:
            base_pts = pier.data.shape_keys.reference_key.data
            for ki, r_lim in enumerate((0.056, 0.084, 0.106, 0.126), start=1):
                if (sk := pier.data.shape_keys.key_blocks.get(f"Chip_Hit{ki}")) is None: continue
                for vi, v0 in enumerate(base_pts):
                    if v0.co.y > -0.065: continue
                    dx, dz = float(v0.co.x) + 0.012, float(v0.co.z) - 0.276; rr, ang = math.hypot(dx, dz), math.atan2(dz, dx)
                    jag = 1.0 + 0.18 * math.sin(7.0 * ang + 0.5) + 0.13 * math.cos(13.0 * ang - 0.9) + 0.09 * math.sin(21.0 * ang + 1.4)
                    if rr < r_lim * jag:
                        rw = SA.smoothstep(0.35, 0.96, rr / max(1e-4, r_lim * jag)) * (1.0 - SA.smoothstep(0.96, 1.08, rr / max(1e-4, r_lim * jag)))
                        sk.data[vi].co.y += max(-0.0025, (0.0045 * math.sin(11.0 * ang + 42.0 * v0.co.x) + 0.0032 * math.cos(17.0 * ang - 55.0 * v0.co.z)) * (0.45 + 0.85 * rw))
        pier.data.update()

def _upgrade_gun_hands(scene: Any, gun: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    rest_obj = gun.get("ballistic_rest") or bpy.data.objects.get("Prop_P17_BallisticRest"); _hide_perm(rest_obj)
    gun_root = gun.get("glock_root") or gun.get("gun_root") or bpy.data.objects.get("Hero_V27_GunRoot")
    res = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV[k]) for k in _FIRE_KEYS], mode="hands", glove_style="tan_range", hide_after_frame=int(C.BEATS["5_REPEAT_HOLE"][1]))
    vis_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2_BULLET_CAM"], C.BEATS["5_REPEAT_HOLE"]]
    [SA.keyframe_visibility(ob, vis_wins, total_frames=tf) for ob in list(res.get("meshes") or ()) + [g for g in (gun.get("gun_meshes") or ()) if g != rest_obj] if ob is not None]
    return res
def _add_box_collider(name: str, loc: tuple[float, float, float], dims: tuple[float, float, float], fric: float, rest: float, col: Any) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0)))
    me = bpy.data.meshes.new(f"Mesh_{name}"); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me)
    ob.location, ob.hide_render, ob.visible_camera, ob.visible_shadow = Vector(loc), True, False, False
    col.objects.link(ob); V4PHYS.ensure_passive_collider(ob, friction=fric, restitution=rest, shape="BOX"); return ob

def _upgrade_physics_and_fx(scene: Any, col_v4: Any, props: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    col_rb = _ensure_col(scene, "P17_V4_RigidBodies")
    for nm, loc, dims, fric, rest in (("V4_P17_BenchTopCollider", (-0.15, 0.53, float(C.Z_BENCH) - 0.028), (2.40, 0.70, 0.056), 0.88, 0.08), ("V4_P17_BenchShelfCollider", (-0.15, 0.53, 0.240), (2.12, 0.53, 0.030), 0.75, 0.14), ("V4_P17_GroundCollider", (0.0, 0.50, -0.030), (10.0, 9.0, 0.060), 0.84, 0.10)):
        _add_box_collider(nm, loc, dims, fric, rest, col_rb)
    [_hide_perm(bpy.data.objects.get(f"P17_BrickChunk_{ci:02d}")) for ci in range(30)]
    m_terra = _make_terracotta_mat(); m_ext = (props.get("materials") or {}).get("brick_ext") or bpy.data.materials.get("P17_Mat_BrickExt") or m_terra
    brick_meshes, shards, f_bh1 = _make_chipped_brick_meshes(m_terra, m_ext), [], int(C.EV["brick_hit_1"])
    for wi, (ek, cnt, spd, spr, ox, oz) in enumerate((("brick_hit_1", 6, 0.52, 0.58, 0.0, 0.0), ("brick_hit_2", 7, 0.56, 0.62, 0.018, 0.014), ("brick_hit_3", 7, 0.60, 0.65, -0.018, -0.012), ("brick_shatter", 10, 0.66, 0.70, 0.004, 0.004))):
        fw = int(C.EV[ek])
        wave = V4PHYS.spawn_rigidbody_burst_items(lambda idx, _r, _w=wi: brick_meshes[(idx + _w) % len(brick_meshes)], (float(C.X_BRICK) + ox, float(C.Y_BRICK_FRONT) - 0.014, float(C.Z_LINE) + oz), (0.14, -0.48, 0.34), fw, count=cnt, speed=spd, spread=spr, mass=0.048, angular_vel=9.5, restitution=0.05, seed=17 + wi * 31, col=col_rb, name_prefix=f"V4_P17_BrickRubbleW{wi}")
        for sh in wave:
            if sh.rigid_body: sh.rigid_body.linear_damping, sh.rigid_body.angular_damping, sh.rigid_body.friction = 0.22, 0.36, 0.90
            SA.keyframe_visibility(sh, [(fw, 540), (865, tf)], total_frames=tf)
        shards.extend(wave)
    sandbag_obj, sk_bulge = (props.get("sandbag_obj") or bpy.data.objects.get("P17_Sandbag_Main")), None
    if (seams_o := bpy.data.objects.get("P17_Sandbag_Seams")) is not None: SA.keyframe_visibility(seams_o, [(1, 540), (865, 1038)], total_frames=tf)
    if (fringe_o := bpy.data.objects.get("P17_Bag_TearFringe")) is not None: SA.keyframe_visibility(fringe_o, [(172, 378), (536, 540), (865, tf)], total_frames=tf)
    if sandbag_obj is not None:
        scene.frame_set(940); bpy.context.view_layer.update()
        sk_bulge = V4PHYS.add_soft_impact_bulge(sandbag_obj, (float(C.X_BAG), float(C.Y_BAG_FRONT), float(C.Z_LINE)), (0.0, 1.0, 0.0), radius=0.22, depth=0.068, start_frame=int(C.EV["burst_shot_1"]), peak_frame=int(C.EV["sand_pour_peak"]), settle_frame=int(C.EV["sack_collapse_end"]), residual=0.92)
        if sk_bulge is not None: sk_bulge.value = 0.92; sk_bulge.keyframe_insert("value", frame=tf)
        sk_fold = sandbag_obj.shape_key_add(name="V4_SackFolds", from_mix=False)
        for vi, v in enumerate(sandbag_obj.data.shape_keys.reference_key.data):
            sk_fold.data[vi].co = Vector((v.co.x, v.co.y, max(0.0005, v.co.z + (0.0085 * math.sin(19.0 * v.co.x - 14.0 * v.co.y + 0.4) + 0.0055 * math.cos(28.0 * v.co.x + 21.0 * v.co.y - 0.8)) * SA.smoothstep(0.05, 0.20, float(v.co.z)))))
        for fr, fv in ((1, 0.0), (1048, 0.0), (1120, 0.55), (1176, 1.0), (tf, 1.0)): sk_fold.value = fv; sk_fold.keyframe_insert("value", frame=fr)
        for fr, sc in ((1, (1.0, 1.0, 1.0)), (1040, (1.0, 1.0, 1.0)), (1076, (1.03, 1.04, 0.92)), (1122, (1.07, 1.08, 0.84)), (1162, (1.10, 1.12, 0.78)), (1174, (1.13, 1.14, 0.75)), (1192, (1.13, 1.14, 0.76)), (1240, (1.13, 1.14, 0.76)), (1244, (1.148, 1.158, 0.71)), (1252, (1.13, 1.14, 0.76)), (tf, (1.13, 1.14, 0.76))):
            sandbag_obj.scale = Vector(sc); sandbag_obj.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(sandbag_obj, "BEZIER", handle_type="AUTO_CLAMPED")
        if (sk_hw := sandbag_obj.data.shape_keys.key_blocks.get("HoleWiden")) is not None:
            for fr, v in ((536, 0.82), (540, 0.92)): sk_hw.value = v; sk_hw.keyframe_insert("value", frame=fr)
    if (pile := props.get("sand_pile") or bpy.data.objects.get("P17_Sand_Pile")) is not None:
        for fr, sc in ((1, (0.18, 0.18, 0.14)), (1044, (0.18, 0.18, 0.14)), (1074, (0.50, 0.48, 0.62)), (1108, (0.82, 0.80, 1.08)), (1176, (1.14, 1.12, 1.48)), (tf, (1.14, 1.12, 1.48))):
            pile.scale = Vector(sc); pile.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(pile, "BEZIER", handle_type="AUTO_CLAMPED")
    clump_meshes, sand_items = _make_quartz_clump_meshes(), []
    for wi, (f_w, dz_w, cnt_w, spd_w, spr_w) in enumerate(((1046, -0.015, 36, 0.28, 0.28), (1078, -0.072, 38, 0.30, 0.30), (1112, -0.142, 34, 0.24, 0.30))):
        wave = V4PHYS.spawn_rigidbody_burst_items(lambda idx, _r: clump_meshes[idx % len(clump_meshes)], (float(C.X_BAG), float(C.Y_BAG_FRONT) - 0.022, float(C.Z_LINE) + dz_w), (0.0, -0.24, -0.97), f_w, count=cnt_w, speed=spd_w, spread=spr_w, mass=0.006, angular_vel=7.0, restitution=0.02, seed=170 + wi * 19, col=col_rb, name_prefix=f"V4_P17_SandPourW{wi}")
        for ob in wave:
            if ob.rigid_body: ob.rigid_body.linear_damping, ob.rigid_body.angular_damping, ob.rigid_body.friction = 0.45, 0.60, 0.94
        sand_items.extend(wave)
    plumes = [
        V4PHYS.spawn_volumetric_smoke_plume("V4_P17_MuzzleSmoke1", (0.0, float(C.Y_MUZZLE) + 0.025, float(C.Z_LINE)), (0.0, 1.0, 0.16), 2, 9, 24, scale_end=0.14, color=(0.86, 0.82, 0.74), density=2.0, emission_hot=2.0, col=col_v4),
        V4PHYS.spawn_volumetric_smoke_plume("V4_P17_BrickImpactPlume", (float(C.X_BRICK), float(C.Y_BRICK_FRONT) - 0.035, float(C.Z_LINE)), (0.15, -0.58, 0.62), f_bh1, f_bh1 + 22, f_bh1 + 86, scale_end=0.28, color=(0.20, 0.062, 0.030), density=1.75, emission_hot=0.0, col=col_v4),
        V4PHYS.spawn_volumetric_smoke_plume("V4_P17_SandDust_Main", (0.0, float(C.Y_BAG_FRONT) - 0.095, float(C.Z_BENCH) + 0.028), (0.04, -0.92, 0.14), 1044, 1106, 1176, scale_end=0.16, color=(0.68, 0.56, 0.34), density=1.15, emission_hot=0.0, col=col_v4),
        V4PHYS.spawn_volumetric_smoke_plume("V4_P17_SandDust_Billow", (-0.055, float(C.Y_BAG_FRONT) - 0.085, float(C.Z_BENCH) + 0.032), (-0.55, -0.82, 0.12), 1066, 1120, 1176, scale_end=0.13, color=(0.72, 0.60, 0.36), density=0.95, emission_hot=0.0, col=col_v4),
    ]
    excl, pruned = [(lc, lc.exclude) for lc in bpy.context.view_layer.layer_collection.children if lc.collection.name not in (col_rb.name, "RigidBodyWorld")], set()
    try:
        for lc, _ in excl: lc.exclude = True
        V4PHYS.bake_v4_physics(scene, frame_start=1, frame_end=tf)
        if getattr(scene, "rigidbody_world", None) and scene.rigidbody_world.point_cache.is_baked:
            for fr in sorted({f for f in (330, 336, 356, 372, 1064, 1090, 1106, 1128, 1158, 1200, 1260, tf) if f <= tf}):
                scene.frame_set(fr); bpy.context.view_layer.update()
                for ob in sand_items:
                    if ob.name not in pruned and ((p := ob.matrix_world.translation).z < float(C.Z_BENCH) - 0.012 or p.y < 0.205 or p.y > 0.72): pruned.add(ob.name); _hide_perm(ob)
                for sh in shards:
                    if sh.name not in pruned and ((ps := sh.matrix_world.translation).y > 0.88 or ps.y < 0.205 or ps.z < float(C.Z_BENCH) - 0.030): pruned.add(sh.name); _hide_perm(sh)
    finally:
        for lc, prev in excl: lc.exclude = prev
    return {"voronoi_shards": len(shards), "sand_clumps": len(sand_items) - len(pruned), "plumes": len(plumes), "bulge": bool(sk_bulge)}

def _load_ph_1k(asset_id: str, name: str, col: Any, dim: float) -> Any:
    gltf = next((fp for r in _cache_roots() if (d := r / "models_ph" / f"{asset_id}_1k").is_dir() for fp in sorted(d.glob("*.gltf")) + sorted(d.glob("*.glb")) if fp.is_file()), None)
    return cc0_assets.import_3d_asset(gltf, root_name=name, collection=col, target_max_dim_m=dim, ground_z0=True) if gltf else cc0_assets.load_polyhaven_model(asset_id, res="1k", root_name=name, collection=col, target_max_dim_m=dim, ground_z0=True)
def _clone_hierarchy(src_root: Any, name: str, col: Any, parent: Any, loc: tuple[float, float, float], rot_z_deg: float, scale_mul: float = 1.0) -> Any:
    rt = bpy.data.objects.new(name, None); rt.empty_display_type, rt.empty_display_size = "PLAIN_AXES", 0.05
    rt.parent, rt.location, rt.rotation_euler, rt.scale = parent, Vector(loc), Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ"), Vector(src_root.scale) * float(scale_mul); col.objects.link(rt)
    for idx, ch in enumerate(src_root.children_recursive):
        if ch.type == "MESH" and ch.data is not None: cp = bpy.data.objects.new(f"{name}_M{idx}", ch.data); cp.parent, cp.matrix_local = rt, (src_root.matrix_world.inverted() @ ch.matrix_world); col.objects.link(cp)
    return rt
def _dress_v4_range_props(col_v4: Any, env: dict[str, Any], props: dict[str, Any]) -> dict[str, Any]:
    env_root, crates, bags, bm = env.get("env_root"), [], [], ((props.get("materials") or {}).get("burlap_outer") or bpy.data.materials.get("P17_Mat_Burlap"))
    if (c0 := _load_ph_1k(_PH_CRATE_ID, "V4_P17_Crate_MidL", col_v4, 0.66)) is not None:
        c0.parent, c0.location, c0.rotation_euler = env_root, Vector((-1.58, 1.18, 0.0)), Euler((0.0, 0.0, math.radians(14.0)), "XYZ"); crates.append(c0.name)
        crates.extend(_clone_hierarchy(c0, nm, col_v4, env_root, loc, rz, sm).name for nm, loc, rz, sm in (("V4_P17_Crate_MidR", (1.44, 1.82, 0.0), -18.0, 1.03), ("V4_P17_Crate_FgR", (1.54, -0.35, 0.0), 24.0, 0.85)))
    if (b0 := _load_ph_1k(_PH_BAG_ID, "V4_P17_RangeBag_L1", col_v4, 0.58)) is not None:
        if bm is not None:
            for ch in (o for o in (b0, *b0.children_recursive) if o.type == "MESH" and o.data is not None):
                ch.data.materials.append(bm) if not ch.data.materials else [ch.data.materials.__setitem__(mi, bm) for mi in range(len(ch.data.materials))]
        b0.parent, b0.location, b0.rotation_euler = env_root, Vector((-1.42, 0.62, 0.0)), Euler((0.0, 0.0, math.radians(18.0)), "XYZ"); bags.append(b0.name)
        bags.extend(_clone_hierarchy(b0, nm, col_v4, env_root, loc, rz, sm).name for nm, loc, rz, sm in (("V4_P17_RangeBag_L2", (-1.38, 0.66, 0.16), -14.0, 0.94), ("V4_P17_RangeBag_MidR", (1.38, 1.28, 0.0), -26.0, 1.04), ("V4_P17_RangeBag_RearL", (-1.95, 2.38, 0.0), 30.0, 1.06)))
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True); return {"crates": crates, "bags": bags}
def _sample_finger_bag_z(scene: Any, bag: Any, fr: int, fallback: float, xy: tuple[float, float] = (-0.136, 0.645)) -> float:
    if bag is None: return fallback
    rbw = getattr(scene, "rigidbody_world", None); prev = bool(rbw.enabled) if rbw else False
    if rbw: rbw.enabled = False
    try:
        scene.frame_set(int(fr)); bpy.context.view_layer.update(); eb = bag.evaluated_get(bpy.context.evaluated_depsgraph_get()); mb = eb.to_mesh()
        bvh = BVHTree.FromPolygons([eb.matrix_world @ v.co for v in mb.vertices], [list(p.vertices) for p in mb.polygons], all_triangles=False); eb.to_mesh_clear()
        return float(ht.z) if (ht := bvh.ray_cast(Vector((xy[0], xy[1], 1.4)), Vector((0.0, 0.0, -1.0)), 1.0)[0]) is not None else fallback
    finally:
        if rbw: rbw.enabled = prev
def _upgrade_climax_empty_sack_acting(scene: Any, col_hero: Any, hero: dict[str, Any], env: dict[str, Any], z_bag: float, C: Any) -> dict[str, Any]:
    rig, body, tf, zb, z_rw = hero["rig"], hero["body"], int(C.TOTAL_FRAMES), float(C.Z_BENCH), float(z_bag) + 0.024
    base_pos = tuple((hero.get("pose_info") or {}).get("base_pos") or tuple(rig.location)); _clear_keys_from(rig, 1039)
    if body.data.shape_keys: _clear_keys_from(body.data.shape_keys, 1039)
    fl, pl = (-0.08, -0.996, 0.03), (-0.04, 0.03, -0.999)
    a_brace = ACT._ap(0.220, 0.835, zb + 0.030, 0.240, 1.16, 1.07, (-1.0, 1.2, 1.0), fl, pl)
    a_7l_open = ACT._arm((0.315, 0.678, zb + 0.044), (0.335, 1.04, 1.04), (-4.5, -5.0, -2.5), (0.10, -0.992, 0.07), pl)
    a_7l_tuck = ACT._arm((0.160, 0.660, z_rw + 0.014), (0.255, 1.02, 1.04), (-4.8, -5.2, -2.6), (-0.20, -0.978, 0.06), pl)
    a_7r_mid = ACT._arm((-0.162, 0.745, z_rw + 0.010), (-0.195, 1.05, 1.00), (-3.0, 1.5, 1.2), (0.14, -0.986, 0.05), (0.06, -0.05, -0.996))
    a_7r_flat = ACT._arm((-0.148, 0.725, z_rw), (-0.185, 1.03, 0.99), (-3.0, 1.6, 1.3), (0.16, -0.984, 0.04), (0.06, -0.05, -0.996))
    f_tuck = {"FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_Blink_Both": 0.12, "FACS_BrowFurrow": 0.44, "FACS_LipPress": 0.30, "FACS_NeckTension": 0.42}
    f_drain = {"FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02, "FACS_Blink_Both": 0.15, "FACS_BrowUp_Inner": 0.68, "FACS_BrowUp_Outer": 0.50, "FACS_JawOpen_Gasp": 0.30, "FACS_LipCornerDown": 0.28, "FACS_NeckTension": 0.40}
    f_exposed = {"FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_Blink_Both": 0.14, "FACS_BrowUp_Inner": 0.62, "FACS_BrowUp_Outer": 0.48, "FACS_LipCornerDown": 0.22, "FACS_JawOpen_Gasp": 0.18}
    f_skeptic = {"FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_BrowUp_Inner": 0.34, "FACS_BrowUp_Outer": 0.40, "FACS_BrowFurrow": 0.20, "FACS_LipPress": 0.18, "FACS_LipCornerDown": 0.0}
    f_wry = {"FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_BrowUp_Outer": 0.34, "FACS_BrowUp_Inner": 0.14, "FACS_Smirk_Cheeky": 0.38, "FACS_Smile_Big": 0.10, "FACS_LipPress": 0.10, "FACS_LipCornerDown": 0.0}
    p_tuck = dict(spine=(4.5, 0.0, 0.4), neck=(-0.2, 0.0, 0.4), head=(4.2, 0.2, 0.8), jaw=1.4, eye_p=7.2, eye_yaw=0.4, lid=(3.2, 0.0), arm_l=a_brace[0], arm_r=a_brace[1], hand_l="bench_brace", hand_r="bench_brace", leg_l=ACT._BRACE_LEG_L, leg_r=ACT._BRACE_LEG_R, root_off=(0.0, 0.008, -0.010))
    p_exp = dict(spine=(9.0, 0.0, 0.2), neck=(-2.0, 0.0, 0.0), head=(7.0, 0.4, 0.6), jaw=1.0, eye_p=8.6, eye_yaw=0.0, lid=(-1.4, 0.0), arm_l=a_7l_open, arm_r=a_7r_mid, hand_l="sack_rest", hand_r="sack_edge", leg_l=ACT._CROUCH_LEG_L, leg_r=ACT._CROUCH_LEG_R, root_off=(0.0, -0.078, -0.020))
    p_brk = dict(spine=(9.0, -0.4, -3.2), neck=(-1.6, 0.0, -7.8), head=(1.0, -0.9, -21.0), jaw=0.4, eye_p=6.6, eye_yaw=-12.2, eye_conv=0.6, lid=(-1.4, 0.0), arm_l=a_7l_tuck, arm_r=a_7r_flat, hand_l="sack_rest", hand_r="sack_rest", leg_l=ACT._CROUCH_LEG_L, leg_r=ACT._CROUCH_LEG_R, root_off=(0.0, -0.082, -0.022))
    p_fin = dict(spine=(9.4, -0.2, -2.2), neck=(-2.2, 0.0, -4.4), head=(-1.6, 0.6, -9.2), jaw=0.0, eye_p=1.2, eye_yaw=-2.4, eye_conv=0.5, lid=(-1.6, 0.0), arm_l=a_7l_tuck, arm_r=a_7r_flat, hand_l="sack_rest", hand_r="sack_rest", leg_l=ACT._CROUCH_LEG_L, leg_r=ACT._CROUCH_LEG_R, root_off=(0.0, -0.082, -0.022))
    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        (1044, f_tuck, {**p_tuck, "breath": -0.55}), (1092, f_drain, {**p_tuck, "head": (6.2, 0.3, 0.8), "eye_p": 8.6, "jaw": 3.0, "root_off": (0.0, 0.006, -0.010), "breath": 0.45}),
        (1144, f_drain, {**p_tuck, "head": (8.0, 0.2, 0.8), "eye_p": 9.8, "jaw": 3.4, "root_off": (0.0, 0.004, -0.010), "breath": -0.50}),
        (1174, f_exposed, {**p_tuck, "head": (9.8, 0.5, 1.0), "eye_p": 10.2, "jaw": 3.0, "root_off": (0.0, 0.002, -0.010), "breath": -0.35}), (1182, f_exposed, {**p_tuck, "head": (10.2, 0.6, 1.0), "eye_p": 10.2, "jaw": 2.6, "root_off": (0.0, 0.002, -0.010), "breath": 0.35}),
        (1214, f_exposed, {**p_exp, "jaw": 2.0, "breath": -0.45}), (1236, f_exposed, {**p_exp, "spine": (8.8, 0.0, -0.4), "head": (7.4, 0.2, -0.8), "jaw": 2.2, "arm_r": a_7r_flat, "hand_r": "sack_rest", "breath": 0.40}),
        *ACT._blink(1252, f_skeptic, {**p_exp, "spine": (9.0, -0.2, -1.2), "head": (7.0, -0.3, -2.4), "jaw": 0.4, "arm_r": a_7r_flat, "hand_r": "sack_rest", "breath": -0.35}),
        (1284, f_skeptic, {**p_exp, "spine": (9.0, -0.4, -2.2), "neck": (-1.6, 0.0, -4.4), "head": (4.4, -0.7, -10.5), "eye_p": 7.0, "eye_yaw": -9.5, "jaw": 0.2, "arm_l": a_7l_tuck, "arm_r": a_7r_flat, "hand_r": "sack_rest", "breath": 0.35}),
        (1297, f_skeptic, {**p_brk, "head": (1.6, -0.8, -18.0), "neck": (-1.6, 0.0, -6.5), "eye_yaw": -11.8, "breath": -0.35}), (1324, f_skeptic, {**p_brk, "head": (0.8, -1.0, -21.5), "breath": 0.45}),
        (1344, {**f_skeptic, "FACS_BrowUp_Outer": 0.56, "FACS_Smirk_Cheeky": 0.16}, {**p_brk, "head": (-0.2, -0.5, -16.5), "eye_p": 5.0, "eye_yaw": -7.0, "jaw": 0.6, "breath": -0.45}),
        (1366, f_wry, {**p_fin, "spine": (9.0, -0.2, -2.4), "head": (-2.0, 0.4, -10.4), "eye_p": 1.6, "eye_yaw": -3.2, "breath": 0.40}),
        (1386, {**f_wry, "FACS_Smirk_Cheeky": 0.44}, {**p_fin, "spine": (9.8, -0.2, -2.1), "head": (2.6, 0.8, -8.8), "eye_p": 0.6, "eye_yaw": -2.0, "breath": -0.35}),
        *ACT._blink(1394, {**f_wry, "FACS_Smirk_Cheeky": 0.46}, {**p_fin, "spine": (9.5, -0.2, -2.0), "head": (0.6, 0.9, -8.4), "eye_p": 0.8, "eye_yaw": -1.8, "breath": 0.20}),
        (1406, {**f_wry, "FACS_BrowUp_Outer": 0.46, "FACS_Smirk_Cheeky": 0.48}, {**p_fin, "spine": (8.9, -0.1, -1.8), "head": (-3.0, 1.1, -7.8), "eye_p": 1.8, "eye_yaw": -1.6, "breath": 0.48}),
        *ACT._blink(1418, {**f_wry, "FACS_Smirk_Cheeky": 0.44}, {**p_fin, "spine": (9.7, -0.2, -1.8), "head": (1.2, 1.2, -7.4), "eye_p": 0.8, "eye_yaw": -1.5, "breath": -0.30}),
        (tf, {**f_wry, "FACS_BrowUp_Outer": 0.42, "FACS_Smirk_Cheeky": 0.42}, {**p_fin, "spine": (9.3, -0.2, -1.6), "head": (-1.4, 1.0, -7.0), "eye_p": 1.4, "eye_yaw": -1.4, "breath": 0.32}),
    ]
    with _iso_hero(scene, rig):
        bpy.context.view_layer.update(); pq: dict[str, Quaternion] = {}
        [ACT._key_beat(rig, body, fr, pq, base_pos, facs, **kw) for fr, facs, kw in sorted(beats, key=lambda x: x[0]) if fr <= tf]
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
        if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        tgt_eyes = (float(C.HERO_EYES_WORLD[0]), float(C.HERO_EYES_WORLD[1]), float(C.HERO_EYES_WORLD[2]) + ACT._HERO_EYE_LIFT_Z)
        ACT._configure_eye_catchlight(scene, col_hero, rig, tgt_eyes, hero.get("eyes"), list((hero.get("parts") or {}).get("tear_meniscus") or ()), env.get("eye_catchlight"), env.get("eyes_only_col"), tf)
    return {"climax_keyframes": len(beats), "z_bag": round(z_bag, 4), "double_blink_frames": (1394, 1418)}
def _relock_beat7_arms(scene: Any, rig: Any, z_bag: float, zb: float, tf: int) -> None:
    _clear_keys_from(rig, 1230, _ARM_BONES); z_rw = float(z_bag) + 0.024
    r_tgt, r_pol, r_hf = (-0.148, 0.725, z_rw), (-0.185, 1.07, 1.00), ((0.16, -0.984, 0.04), (0.06, -0.05, -0.996))
    l_open, l_tuck = ((0.215, 0.785, zb + 0.028), (0.280, 1.10, 1.03), (-0.10, -0.994, 0.03)), ((0.205, 0.750, zb + 0.028), (0.285, 1.09, 1.02), (-0.14, -0.990, 0.03))
    with _iso_hero(scene, rig):
        pq: dict[str, Quaternion] = {}
        for fr in sorted({f for f in (1236, 1248, 1260, 1272, 1284, 1297, tf) if f <= tf}):
            scene.frame_set(fr); bpy.context.view_layer.update(); u = SA.smoothstep(1264.0, 1292.0, float(fr))
            lt, lp, lf = (tuple(SA.lerp(l_open[k][i], l_tuck[k][i], u) for i in range(3)) for k in range(3))
            for side, tgt, pole, hf in (("R", r_tgt, r_pol, r_hf), ("L", lt, lp, (lf, (-0.04, 0.03, -0.999)))):
                up, u2, lo, l2, wr = f"upperarm01.{side}", f"upperarm02.{side}", f"lowerarm01.{side}", f"lowerarm02.{side}", f"wrist.{side}"
                [setattr(pb, "rotation_quaternion", _Q_ID.copy()) for bn in (up, u2, lo, l2, wr) if (pb := rig.pose.bones.get(bn)) is not None]
                bpy.context.view_layer.update(); RIK.solve_two_bone_ik_world(rig, up, lo, wr, Vector(tgt), Vector(pole), twist_names=(u2, l2), prev_quats=None, frame=None)
                bpy.context.view_layer.update(); ACT._orient_wrist_frame(rig, side, Vector(hf[0]), Vector(hf[1]))
                [ACT._set_q_local(rig, bn, pb.rotation_quaternion.copy(), fr, pq) for bn in (up, u2, lo, l2, wr) if (pb := rig.pose.bones.get(bn)) is not None]
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
def _track_rembrandt(scene: Any, remb: dict[str, Any], rig: Any, tf: int) -> None:
    specs, el, er = (("key", Vector((0.92, -0.92, 0.68))), ("fill", Vector((-1.18, -0.82, 0.14))), ("rim", Vector((-0.82, 0.96, 0.56)))), rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    with _iso_hero(scene, rig):
        for fr in sorted({f for f in (1039, 1104, 1177, 1236, 1280, tf) if f <= tf}):
            scene.frame_set(fr); bpy.context.view_layer.update(); hp = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector((0.0, 1.01, 1.44))
            for k, off in specs:
                if (lo := bpy.data.objects.get(remb[k])) is not None:
                    lo.location, lo.rotation_euler = hp + off, (hp - (hp + off)).to_track_quat("-Z", "Y").to_euler("XYZ"); lo.keyframe_insert("location", frame=fr); lo.keyframe_insert("rotation_euler", frame=fr)
    [SA.set_fcurve_interp(lo, "BEZIER", handle_type="AUTO_CLAMPED") for k, _ in specs if (lo := bpy.data.objects.get(remb[k])) is not None]
    if (dup_cl := bpy.data.objects.get(remb.get("catchlight", "V4_EyeCatchlight"))) is not None: _hide_perm(dup_cl)
def apply_p17_v4_upgrade(scene: Any, env: dict[str, Any], gun: dict[str, Any], props: dict[str, Any], xray: dict[str, Any], hero: dict[str, Any], cam_obj: Any, C: Any, samples: int = 36) -> dict[str, Any]:
    """Master V4.2 upgrade hook for S3-17 Sandbags (Ransom-Rest, Voronoi brick, jute burlap, low dust & Beat 7 polish)."""
    _ = (xray, cam_obj); tf, col_v4 = int(C.TOTAL_FRAMES), _ensure_col(scene, "P17_V4_Upgrade"); col_hero = bpy.data.collections.get("P17_Hero_Acting") or col_v4
    hands_res = _upgrade_gun_hands(scene, gun, C, tf); _upgrade_jute_burlap_and_range_pbr(props, env)
    phys_res, prop_res = _upgrade_physics_and_fx(scene, col_v4, props, C, tf), _dress_v4_range_props(col_v4, env, props)
    bag_obj = props.get("sandbag_obj") or bpy.data.objects.get("P17_Sandbag_Main"); z_bag = _sample_finger_bag_z(scene, bag_obj, min(1220, tf), float(C.Z_BENCH) + 0.043)
    act_res, rig = _upgrade_climax_empty_sack_acting(scene, col_hero, hero, env, z_bag, C), hero["rig"]
    hero_flat = {"rig": rig, "body": hero.get("body"), "eyes": hero.get("eyes"), **(hero.get("parts") or {}), "objects": list({rig, *rig.children_recursive})}
    vis_wins = list((hero.get("pose_info") or {}).get("visible_windows") or [(73, 216), (865, tf)])
    skin_res, ward_res = V4CHAR.upgrade_v4_photoreal_skin_and_eyes(scene, hero_flat, drenched=False), V4CHAR.apply_v4_wardrobe_variety(scene, hero_flat, style="range_tactical")
    remb = V4CHAR.apply_v4_rembrandt_face_lighting(scene, C.HERO_HEAD_CENTER, key_side=1, warm_temp=(1.0, 0.88, 0.72), rim_rgb=(0.48, 0.76, 1.0), char_objs=hero_flat, frame_start=1039, frame_end=tf)
    _track_rembrandt(scene, remb, rig, tf)
    mm = (V4CHAR.add_v4_living_micro_motion(rig, 73, 216, breath_amp=0.80, intensity=0.65, seed=17), V4CHAR.add_v4_living_micro_motion(rig, 865, 1176, breath_amp=0.85, intensity=0.68, seed=117), V4CHAR.add_v4_living_micro_motion(rig, 1177, 1388, breath_amp=0.55, intensity=0.38, seed=217))
    _relock_beat7_arms(scene, rig, z_bag, float(C.Z_BENCH), tf)
    cin = V4CIN.apply_v4_cinema_polish(scene, preset="golden_outdoor", samples=max(1, int(samples)), hero_pos=tuple(float(v) for v in C.HERO_HEAD_CENTER), rim_scale=0.65, acc_scale=0.55)
    [(setattr(lo, "visible_camera", False), SA.keyframe_visibility(lo, [(1, 540), (865, tf)], total_frames=tf)) for lk in ("rim", "accent") if (lo := (cin.get("v3") or {}).get(lk)) is not None]
    dust = V4CIN.add_atmospheric_dust_motes(scene, center=(0.0, 0.55, 1.35), bounds=(2.4, 2.2, 1.4), count=96, seed=17, color=(1.0, 0.90, 0.72), emission=0.72, col=col_v4)
    [SA.keyframe_visibility(lay, [(1, 540), (865, tf)], total_frames=tf) for lay in dust["layers"]]
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V4_P17_GoldenSunsetShaft", location=(-1.05, 0.65, 1.55), scale=(2.30, 1.65, 1.60), rotation=(0.0, math.radians(-28.0), math.radians(18.0)), density=0.0055, color=(1.0, 0.84, 0.56), anisotropy=0.68, col=col_v4)
    SA.keyframe_visibility(shaft, [(73, 378), (865, tf)], total_frames=tf); hair_res = V4CHAR.lock_v4_cuda_safe_espresso_hair(scene, hero_flat, wet=False)
    if (bh := hero_flat.get("babyhair")) is not None: SA.keyframe_visibility(bh, vis_wins, total_frames=tf)
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(28, int(getattr(scene.cycles, "transparent_max_bounces", 28)))
    scene.frame_set(1); bpy.context.view_layer.update()
    return {"hands": len(hands_res.get("meshes") or ()), "physics": phys_res, "props": prop_res, "acting": act_res, "skin": skin_res, "wardrobe": ward_res, "hair": hair_res, "rembrandt": remb, "micro_motion": mm, "cinema": cin["preset"], "dust": dust["count"], "shaft": shaft.name}
