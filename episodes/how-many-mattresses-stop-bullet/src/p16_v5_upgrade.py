"""p16_v5_upgrade.py — S3-16 Mattresses V5 Live-Action Cinema Orchestrator: Character, Climax, X-Ray, Arch & Optics (<= 345L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p16_bedroom_env as BENV, p16_v3_lookdev as V3P16, p16_v4_upgrade as V4UP  # noqa: E402
import p16_v5_climax_xray as CLX, p16_v5q2_polish as Q2P, p16_v5q3_climax_lookdev as Q3L, p16_v5q3_cutaway_xray as Q3C  # noqa: E402
import p16_v5q4_climax_hero as Q4H, p16_v5q4_cutaway_xray as Q4C  # noqa: E402
import studio_animation as SA, studio_arch_kit as ARCH  # noqa: E402
import studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN, studio_v4_gun_mount as V4GUN  # noqa: E402
import studio_v5_character as V5CHAR, studio_v5_episode_kit as V5KIT, studio_v5_hard_surface as V5HS  # noqa: E402

_HERO_VIS_WINS: list[tuple[int, int]] = [(79, 162), (337, 504), (561, 672), (1177, 1440)]
_PERM_HIDE = ("short04", "eyebrow002", "eyelashes01", "pocket", "whiteundershirt", "undershirt")
_BEDROOM_BOUNDS = (-2.50, 2.50, -2.60, 2.40, 0.0, 2.90)


def _remove_objs_by_pred(pred: Any) -> int:
    dead_me, cnt = [], 0
    for ob in list(bpy.data.objects):
        if pred(ob):
            if ob.type == "MESH" and ob.data is not None: dead_me.append(ob.data)
            bpy.data.objects.remove(ob, do_unlink=True); cnt += 1
    for me in dead_me:
        if me.users == 0: bpy.data.meshes.remove(me)
    return cnt


def _clean_legacy_p16_hero_nodes(hero: dict[str, Any]) -> dict[str, int]:
    """Strip P16_ScleraAO* (neutralize dark eyelid AO), P16_JetBlackPupil/CorneaClamp & P16_Hair* before V5 character pass."""
    st = {"eye_ao_cleared": 0, "hair_cleaned": 0}
    if (eyes := hero.get("eyes")) is not None and eyes.data:
        for mat in (m for m in eyes.data.materials if m and m.node_tree):
            trees = [mat.node_tree] + [n.node_tree for n in mat.node_tree.nodes if n.type == "GROUP" and n.node_tree]
            for nt in trees:
                if (mul := nt.nodes.get("P16_ScleraAO_Mul")) is not None:
                    src = mul.inputs[6].links[0].from_socket if mul.inputs[6].is_linked else None
                    dsts = [lk.to_socket for lk in list(mul.outputs[2].links)]
                    for ds in dsts:
                        for lk in list(ds.links): nt.links.remove(lk)
                        if src is not None: nt.links.new(src, ds)
                    st["eye_ao_cleared"] += 1
                for nd in list(nt.nodes):
                    if nd.name.startswith(("P16_ScleraAO", "P16_JetBlackPupil_", "P16_CorneaClamp")): nt.nodes.remove(nd)
    h_mats = {m for k in ("hair", "babyhair", "brows", "lashes", "stubble") if (ob := hero.get(k)) and ob.data for m in ob.data.materials if m and m.node_tree}
    for m in h_mats:
        nt = m.node_tree; hp = next((n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED"), None)
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if hp is None or out is None: continue
        for nd in list(nt.nodes):
            if nd.name.startswith(("P16_HairDiff", "P16_HairRootFeather_", "P16_HairRand")): nt.nodes.remove(nd)
        fm = next((n for n in nt.nodes if n.type == "MIX_SHADER" and any(i.is_linked and i.links[0].from_node.type == "BSDF_TRANSPARENT" for i in n.inputs[1:])), None)
        if fm is not None:
            hs = 2 if (fm.inputs[1].is_linked and fm.inputs[1].links[0].from_node.type == "BSDF_TRANSPARENT") else 1
            for lk in list(fm.inputs[hs].links): nt.links.remove(lk)
            nt.links.new(hp.outputs[0], fm.inputs[hs])
            for lk in list(out.inputs["Surface"].links): nt.links.remove(lk)
            nt.links.new(fm.outputs["Shader"], out.inputs["Surface"])
        else:
            for lk in list(out.inputs["Surface"].links): nt.links.remove(lk)
            nt.links.new(hp.outputs[0], out.inputs["Surface"])
        st["hair_cleaned"] += 1
    return st


def _apply_chestnut_wave_and_rolled_cuffs(hero: dict[str, Any]) -> dict[str, int]:
    """Add organic 2.5mm chestnut wave to head hair curves & sculpt rolled-forearm henley cuffs (+clear of skin)."""
    st = {"wave_pts": 0, "cuff_verts": 0}
    if (hair := hero.get("hair")) is not None and hair.type == "CURVES" and not hair.get("_v5_chestnut_wave"):
        pos_d = hair.data.attributes["position"].data
        buf = np.empty(len(pos_d) * 3, dtype=np.float32); pos_d.foreach_get("vector", buf); pts = buf.reshape(-1, 3)
        n_c = len(hair.data.curves); offs = np.empty(n_c + 1, dtype=np.int32); hair.data.curve_offset_data.foreach_get("value", offs)
        lens = np.diff(offs); t_pt = (np.arange(len(pts), dtype=np.float32) - np.repeat(offs[:-1], lens).astype(np.float32)) / np.maximum(1.0, np.repeat(lens - 1, lens).astype(np.float32))
        amp = np.float32(0.0025) * (t_pt ** 1.25)
        pts[:, 0] += amp * np.sin(pts[:, 2] * 22.0 + pts[:, 1] * 16.0)
        pts[:, 1] += amp * np.cos(pts[:, 0] * 24.0 + pts[:, 2] * 18.0) * np.float32(0.75)
        pts[:, 2] += amp * np.sin(pts[:, 0] * 19.0 - pts[:, 1] * 21.0) * np.float32(0.45)
        pos_d.foreach_set("vector", pts.astype(np.float32).ravel()); hair.data.update_tag(); hair["_v5_chestnut_wave"] = True; st["wave_pts"] = len(pts)
    if (shirt := hero.get("shirt")) is not None and shirt.type == "MESH" and not shirt.get("_v5_rolled_cuffs"):
        me, rig = shirt.data, hero.get("rig"); nv = len(me.vertices)
        co = np.empty(nv * 3, dtype=np.float32); me.vertices.foreach_get("co", co); co = co.reshape(nv, 3)
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            b_el, b_wr = (rig.data.bones.get(f"lowerarm01.{s}"), rig.data.bones.get(f"wrist.{s}")) if (rig and rig.type == "ARMATURE") else (None, None)
            p0 = np.array(b_el.head_local if b_el else (0.355 * sgn, -0.020, 1.213), np.float32)
            p1 = np.array(b_wr.head_local if b_wr else (0.486 * sgn, -0.205, 1.088), np.float32)
            dv = p1 - p0; ln = max(1e-5, float(np.linalg.norm(dv))); ax = dv / ln
            d_all = co - p0; t_u = (d_all @ ax) / ln; m_slv = (co[:, 0] * sgn > 0.34) & (t_u > 0.56) & (t_u < 1.08)
            if not np.any(m_slv): continue
            u = t_u[m_slv]; prj = (t_u[m_slv] * ln)[:, None] * ax; rv = d_all[m_slv] - prj; rr = np.maximum(np.float32(1e-5), np.linalg.norm(rv, axis=1))
            roll_lip = np.exp(-(((u - 0.82) / 0.10) ** 2)).astype(np.float32) * np.float32(0.0022)
            co[m_slv] = p0 + prj + rv * ((rr + roll_lip) / rr)[:, None]
            st["cuff_verts"] += int(np.sum(m_slv))
        me.vertices.foreach_set("co", co.reshape(-1)); me.update(); shirt["_v5_rolled_cuffs"] = True
    return st


def _refine_v5_eye_catchlight_and_hero_vis(scene: Any, hero: dict[str, Any], C: Any, tf: int) -> None:
    """Lock hero visibility across all beats (showing undershirt/stubble/babyhair) & refine V5_EyeCatchlight on climb/flop."""
    rig = hero["rig"]; vis_wins = [(a, min(tf, b)) for a, b in _HERO_VIS_WINS]
    all_objs = {o for o in ([rig, hero.get("body"), hero.get("eyes")] + list(hero.get("objects") or ()) + list(hero.get("parts", {}).values()) + list(rig.children_recursive)) if isinstance(o, bpy.types.Object) and o.type != "LIGHT"}
    for o in list(hero.get("parts", {}).get("tear_meniscus") or ()): all_objs.add(o)
    for o in all_objs:
        if any(t in o.name.lower() for t in _PERM_HIDE):
            V5KIT._set_vis(o, [], tf, SA)
        else:
            V5KIT._set_vis(o, vis_wins, tf, SA)
    if (l_eye := bpy.data.objects.get("V5_EyeCatchlight")) is not None and scene.camera is not None:
        l_eye.animation_data_clear(); l_eye.rotation_mode = "QUATERNION"
        el, er, up, pq = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R"), Vector((0.0, 0.0, 1.0)), None
        frs = sorted({79, 90, 126, 162, 337, 392, 442, 472, 504, 561, 612, 672, 1177, 1194, 1248, 1249, 1274, 1296, 1308, 1309, 1314, 1332, 1348, 1366, 1382, 1388, 1396, 1402, 1408, 1415, 1422, 1428, tf})
        with V4UP._fast_eval_scope({"P16_Hero_Acting", "P16_Camera"}, rig=rig):
            for fr in frs:
                scene.frame_set(fr); bpy.context.view_layer.update()
                em = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector(C.HERO_EYES_WORLD)
                v_cam = scene.camera.matrix_world.translation - em; v_xy = Vector((v_cam.x, v_cam.y, 0.0))
                v_xy = v_xy.normalized() if v_xy.length > 1e-4 else Vector((0.6, -0.8, 0.0)).normalized()
                lp = em + v_xy * 0.54 + up.cross(-v_xy).normalized() * 0.24 + Vector((0.0, 0.0, 0.22))
                q = (em - lp).normalized().to_track_quat("-Z", "Y")
                if pq is not None and pq.dot(q) < 0.0: q = -q
                pq, l_eye.location, l_eye.rotation_quaternion = q.copy(), lp, q
                l_eye.keyframe_insert("location", frame=fr); l_eye.keyframe_insert("rotation_quaternion", frame=fr)
        SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED")
        for cf in (162, 504, 672, int(C.TOWER_SWAP_FRAME) - 1, 1308): V4UP._set_cut_const(l_eye, cf)
        SA.keyframe_visibility(l_eye, vis_wins, total_frames=tf)


def _strip_s2_glock_overrides() -> None:
    """Restore direct single-BSDF outputs on Glock mats so V5HS.upgrade_glock_v5_materials cleanly upgrades every surface."""
    for mnm in ("Mat_V37_GlockSlide_DLC", "Mat_V37_GlockFrame_FDE", "Mat_V37_BlackHardware_Steel"):
        if (m := bpy.data.materials.get(mnm)) is None or not m.use_nodes or not m.node_tree: continue
        nt = m.node_tree; nt.nodes.clear()
        out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])


def _build_nightstand_mug_books_and_casings(col: Any, env_root: Any, trim_mat: Any) -> dict[str, Any]:
    """Add grounded ceramic stoneware mug + hardcover book stack on nightstand (Z=0.580) & beveled window casings."""
    m_cer = ARCH._new_pbr("Mat_V5_P16_CeramicMug", (0.20, 0.24, 0.28, 1.0), rough=0.24, coat=0.72, diff_r=0.38)
    m_cof = ARCH._new_pbr("Mat_V5_P16_Coffee", (0.014, 0.007, 0.003, 1.0), rough=0.03, coat=0.85, diff_r=0.10)
    bm, ns = bmesh.new(), 48
    prof = ((0.030, 0.0), (0.035, 0.004), (0.038, 0.016), (0.039, 0.052), (0.0395, 0.088), (0.0385, 0.094), (0.0355, 0.095), (0.034, 0.089), (0.033, 0.014), (0.027, 0.008))
    rgs = [[bm.verts.new((r * math.cos(2.0 * math.pi * i / ns), r * math.sin(2.0 * math.pi * i / ns), z)) for i in range(ns)] for r, z in prof]
    for k in range(len(rgs) - 1): [setattr(bm.faces.new((rgs[k][i], rgs[k][(i + 1) % ns], rgs[k + 1][(i + 1) % ns], rgs[k + 1][i])), "smooth", True) for i in range(ns)]
    bm.faces.new(list(reversed(rgs[0]))).smooth = False; bm.faces.new(rgs[-1]).smooth = False
    hrgs = []
    for s in range(19):
        ang = math.pi * (s / 18.0 - 0.5); cx, cz = -0.038 - 0.021 * math.cos(ang), 0.050 + 0.025 * math.sin(ang); nx, nz = -math.cos(ang), math.sin(ang)
        hrgs.append([bm.verts.new((cx + nx * 0.0046 * math.cos(a), 0.0060 * math.sin(a), cz + nz * 0.0046 * math.cos(a))) for j in range(12) for a in (2.0 * math.pi * j / 12.0,)])
    for s in range(18): [setattr(bm.faces.new((hrgs[s][j], hrgs[s][(j + 1) % 12], hrgs[s + 1][(j + 1) % 12], hrgs[s + 1][j])), "smooth", True) for j in range(12)]
    fc = bm.faces.new([bm.verts.new((0.0335 * math.cos(2.0 * math.pi * i / ns), 0.0335 * math.sin(2.0 * math.pi * i / ns), 0.072)) for i in range(ns)]); fc.smooth, fc.material_index = True, 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me_m = bpy.data.meshes.new("Mesh_Prop_V5_P16_CeramicMug"); me_m.materials.append(m_cer); me_m.materials.append(m_cof); bm.to_mesh(me_m); bm.free()
    mug = bpy.data.objects.new("Prop_V5_P16_CeramicMug", me_m); mug.parent, mug.location, mug.rotation_euler = env_root, Vector((-1.32, 1.35, 0.580)), Euler((0.0, 0.0, math.radians(-26.0)), "XYZ"); col.objects.link(mug)

    m_bk1 = ARCH._new_pbr("Mat_V5_P16_BookCoverA", (0.14, 0.055, 0.042, 1.0), rough=0.72, diff_r=0.78)
    m_bk2 = ARCH._new_pbr("Mat_V5_P16_BookCoverB", (0.045, 0.082, 0.115, 1.0), rough=0.74, diff_r=0.78)
    m_pg = ARCH._new_pbr("Mat_V5_P16_BookPages", (0.86, 0.82, 0.74, 1.0), rough=0.90, diff_r=0.85)
    books = []
    for i, (sz, z0, yaw, mat_c) in enumerate((((0.145, 0.210, 0.026), 0.580, 12.0, m_bk1), ((0.132, 0.192, 0.022), 0.606, -4.0, m_bk2))):
        bmb = bmesh.new(); ARCH._add_box(bmb, (0.0, 0.0, sz[2] * 0.5), sz); bmesh.ops.bevel(bmb, geom=list(bmb.edges), offset=0.002, segments=2, affect="EDGES")
        ARCH._add_box(bmb, (0.003, 0.0, sz[2] * 0.5), (sz[0] - 0.008, sz[1] - 0.010, sz[2] - 0.005))
        for f in bmb.faces: f.material_index = 1 if (abs(f.calc_center_median().x) < sz[0] * 0.48 and f.normal.x > 0.8) else 0
        me_b = bpy.data.meshes.new(f"Mesh_Prop_V5_P16_Book_{i}"); me_b.materials.append(mat_c); me_b.materials.append(m_pg); bmb.normal_update(); bmb.to_mesh(me_b); bmb.free()
        bo = bpy.data.objects.new(f"Prop_V5_P16_Book_{i}", me_b); bo.parent, bo.location, bo.rotation_euler = env_root, Vector((-0.99, 1.58, z0)), Euler((0.0, 0.0, math.radians(yaw)), "XYZ"); col.objects.link(bo); books.append(bo)

    bm_c, cw, cd, xw = bmesh.new(), 0.068, 0.016, -2.50 + 0.008
    for ya, yb in ((0.15, 1.55), (-0.64, -0.06)):
        for loc, sz in (((xw, 0.5 * (ya + yb), 2.38 + cw * 0.5), (cd, (yb - ya) + 2.0 * cw, cw)), ((xw, 0.5 * (ya + yb), 0.88 - cw * 0.5), (cd, (yb - ya) + 2.0 * cw, cw)), ((xw, ya - cw * 0.5, 1.63), (cd, cw, 1.50)), ((xw, yb + cw * 0.5, 1.63), (cd, cw, 1.50))):
            ARCH._add_box(bm_c, loc, sz)
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.002, segments=2, affect="EDGES")
    cas = ARCH._bm_obj("Env_V5_P16_WindowCasings", bm_c, trim_mat, col); cas.parent = env_root
    return {"mug": mug.name, "books": [b.name for b in books], "casings": cas.name}


def _upgrade_env_bevels_and_weathering() -> dict[str, int]:
    """Apply ShaderNodeBevel(3mm), Bevel+WeightedNormal on furniture & Oren-Nayar + corner AO/scuff on Env_* mats."""
    wall_objs = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith(("Env_P16_Wall", "Env_P16_Crown", "Env_V5_P16_")) or o.name in ("Env_P16_Ceiling", "Env_P16_Floor"))]
    st = {"shell_bevels": ARCH.apply_shell_bevel_normal(wall_objs, radius=0.003, samples=4), "furn_wn": 0, "weathered": 0}
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name.startswith(("Prop_P16_Headboard", "Prop_P16_Nightstand", "Prop_P16_BedRail", "Prop_P16_BedFootboard")):
            if not any(m.type == "BEVEL" for m in ob.modifiers):
                bv = ob.modifiers.new("V5_Bevel", "BEVEL"); bv.width, bv.segments, bv.limit_method, bv.angle_limit = 0.0018, 2, "ANGLE", math.radians(32.0)
            if not any(m.type == "WEIGHTED_NORMAL" for m in ob.modifiers):
                wn = ob.modifiers.new("V5_WeightedNormal", "WEIGHTED_NORMAL"); wn.keep_sharp, wn.weight = True, 50
            st["furn_wn"] += 1
    for mnm, dr, ao_lo in (("Mat_P16_WarmPlasterWall", 0.78, 0.72), ("Mat_P16_AlcoveDark", 0.80, 0.72), ("Mat_P16_NightCeiling", 0.84, 0.78), ("Mat_P16_CreamCrown", 0.72, 0.76), ("Mat_P16_WalnutFloor", 0.56, 0.78), ("Mat_P16_BedsideRug", 0.85, 0.76), ("Mat_P16_WalnutWood", 0.58, 0.78)):
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.use_nodes or not mat.node_tree: continue
        nt = mat.node_tree; bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None: continue
        if "Diffuse Roughness" in bs.inputs and not bs.inputs["Diffuse Roughness"].is_linked: bs.inputs["Diffuse Roughness"].default_value = dr
        if nt.nodes.get("V5_EnvCornerAO") is not None: continue
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = "V5_EnvCornerAO", 8, False, 0.28
        tc, sep, mr_ao, mr_z, mul, mx = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMix"))
        mr_ao.clamp, mr_ao.inputs["To Min"].default_value, mr_ao.inputs["To Max"].default_value = True, ao_lo, 1.0
        mr_z.clamp, mr_z.inputs["From Min"].default_value, mr_z.inputs["From Max"].default_value, mr_z.inputs["To Min"].default_value, mr_z.inputs["To Max"].default_value = True, 0.0, 0.32, 0.86, 1.0
        mul.operation, mul.use_clamp, mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value = "MULTIPLY", True, "RGBA", "MULTIPLY", True, 1.0
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"]); nt.links.new(sep.outputs["Z"], mr_z.inputs["Value"])
        nt.links.new(mr_ao.outputs["Result"], mul.inputs[0]); nt.links.new(mr_z.outputs["Result"], mul.inputs[1])
        bc = bs.inputs["Base Color"]
        if bc.is_linked: src = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src, mx.inputs[6])
        else: mx.inputs[6].default_value = tuple(bc.default_value)
        nt.links.new(mul.outputs["Value"], mx.inputs[7]); nt.links.new(mx.outputs[2], bc); st["weathered"] += 1
    return st


def apply_p16_v5_upgrade(scene: Any, env: dict[str, Any], gun: dict[str, Any], props: dict[str, Any], xray: dict[str, Any], hero: dict[str, Any], cam_obj: Any, C: Any, v3_prep: dict[str, Any] | None = None, samples: int = 36) -> dict[str, Any]:
    """Master V5 Live-Action Cinema upgrade for S3-16 Mattresses (Character, 3-Step+Flop Climax, X-Ray, Arch & Optics)."""
    tf, swap_f, col_v5 = int(C.TOTAL_FRAMES), int(C.TOWER_SWAP_FRAME), V4UP._ensure_col(scene, "P16_V5_Upgrade")
    env_root, rig = env.get("env_root"), hero["rig"]

    # 1. Ground GOYAL S MO Glock at Z=0.0 (fixes P4_grounding), remove legacy rest & apply V5 Glock/Bullet Kit
    if isinstance(gun, dict):
        gun["gun_meshes"] = [o for o in (gun.get("gun_meshes") or ()) if o is not None and o.name != "Prop_P16_BallisticRest"]
        gun["ballistic_rest"] = None
    _remove_objs_by_pred(lambda o: o.name == "Prop_P16_BallisticRest")
    gun_root = gun.get("glock_root") or gun.get("gun_root") or bpy.data.objects.get("Hero_V27_GunRoot")
    hands_res = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])], mode="hands", glove_style="bare_casual", table_z=0.0, hide_after_frame=int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))
    gun_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]]
    for ob in hands_res.get("meshes") or (): SA.keyframe_visibility(ob, gun_wins, total_frames=tf)
    if (rl := gun.get("rewind_light") or bpy.data.objects.get("Light_P16_RewindCyanRim")) is not None and rl.data:
        V5KIT._cap_energy(rl, 1.5, SA)
    _strip_s2_glock_overrides()
    glock_kit = V5KIT.apply_v5_glock_and_bullet_kit(scene, col_v5, gun, bullet_cam_windows=[(22, 78), (698, 742)], muzzle_flash_frames=[(2, 6), (680, 684)], total_frames=tf, prefix="P16")
    if (ex_mc := bpy.data.objects.get("VFX_P16_ExitMachStreak")) is not None: V5KIT._set_vis(ex_mc, [(392, 468)], tf, SA)
    shimmer_st = V4CIN.replace_cyan_rewind_rings_with_optical_shimmer(scene)

    # 2. V4 non-redundant physics/debris, horizontal X-ray bullet, stepladder & hero bounce lights
    phys_res = V4UP._upgrade_physics_and_fx(scene, col_v5, env, props, xray, C, tf)
    xray_bul = V4UP._upgrade_xray_bullet_and_cavity_light(col_v5, gun, xray, C, tf)
    if (cav_l := bpy.data.objects.get("L_V4_P16_XRayCavityFill")) is not None: V5KIT._cap_energy(cav_l, 1.15, SA)
    room_v4 = V4UP._upgrade_stepladder_and_bedroom(col_v5, env, props, C, tf)
    light_v4 = V4UP._upgrade_hero_and_wall_lights(col_v5, env, C, tf)

    # 3. Full EV-synced Climax Climb (f1314/1348/1382) + Chest Flop (f1408) + Micro-Motion + 68% Forearm ROM + Rembrandt
    climax_res = CLX.upgrade_climax_climb_and_flop_v5(scene, col_v5, hero, props, C)
    mm1 = V4CHAR.add_v4_living_micro_motion(rig, 79, swap_f - 1, breath_amp=0.80, intensity=0.65, seed=16)
    mm2 = V4CHAR.add_v4_living_micro_motion(rig, swap_f, tf, breath_amp=0.72, intensity=0.55, seed=116)
    V4UP._set_cut_const(rig, swap_f - 1)
    rom_res = CLX.rebalance_forearm_twist_and_rom(rig, C)
    hero_flat = {k: v for k, v in {**hero, **(hero.get("parts") or {})}.items() if k != "eye_catchlight"}
    remb = V4CHAR.apply_v4_rembrandt_face_lighting(scene, (1.12, 0.67, 1.82), key_side=1, warm_temp=(1.0, 0.86, 0.70), rim_rgb=(0.45, 0.72, 1.0), char_objs=hero_flat, frame_start=1177, frame_end=tf)
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    with V4UP._fast_eval_scope({"P16_Hero_Acting"}, rig=rig):
        for fr in (1177, 1212, swap_f - 1, swap_f, 1274, 1296, 1314, 1348, 1382, 1396, 1408, 1415, 1422, tf):
            scene.frame_set(fr); bpy.context.view_layer.update()
            hp = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector((1.12, 0.67, 1.82))
            for k, off in (("key", Vector((0.92, -0.92, 0.68))), ("fill", Vector((-1.18, -0.82, 0.14))), ("rim", Vector((-0.82, 0.96, 0.56)))):
                if (lo := bpy.data.objects.get(remb[k])) is not None:
                    lo.location, lo.rotation_euler = hp + off, (hp - (hp + off)).to_track_quat("-Z", "Y").to_euler("XYZ")
                    lo.keyframe_insert("location", frame=fr); lo.keyframe_insert("rotation_euler", frame=fr)
    for k in ("key", "fill", "rim"):
        if (lo := bpy.data.objects.get(remb[k])) is not None: SA.set_fcurve_interp(lo, "BEZIER", handle_type="AUTO_CLAMPED"); V4UP._set_cut_const(lo, swap_f - 1)

    # 4. V5 Character Master (Rugged Chestnut 3-Day Sleeper: neutralized AO, HUANG chestnut wave, 1.4mm stubble, loose henley, cuffs)
    pre_char = _clean_legacy_p16_hero_nodes(hero_flat)
    char_res = V5CHAR.apply_v5_character_master(hero_flat, archetype="rugged_chestnut_3day", wardrobe_style="sleep_henley", wet_tzone=0.20, eye_target_obj=scene.camera)
    hero["eye_catchlight"] = bpy.data.objects.get("V5_EyeCatchlight")
    wave_cuff = _apply_chestnut_wave_and_rolled_cuffs(hero_flat)
    _refine_v5_eye_catchlight_and_hero_vis(scene, hero_flat, C, tf)

    # 5. Hero Mattresses & X-Ray V5 (tufting, piping, Oren-Nayar ticking, Translucent foam/cotton, spunbond sleeves & M=1.0 coils)
    mx_res = CLX.upgrade_mattresses_and_xray_v5(col_v5, props, xray, C)

    # 6. Bedroom Arch Kit (remove 1-bar baseboards & noise wall art; add 2-step trim, outlets/switches, cords, 2K art, mug, books, FG bokeh)
    _remove_objs_by_pred(lambda o: o.name.startswith(("Env_P16_Base", "Env_P16_Art", "Env_P16_SideArt")))
    if (old_wa := bpy.data.materials.get("Mat_P16_WallArt")) is not None and old_wa.users == 0: bpy.data.materials.remove(old_wa)
    trim_mat = bpy.data.materials.get("Mat_P16_WalnutWood")
    arch_kit = ARCH.dress_room_arch_kit(
        col_v5, _BEDROOM_BOUNDS, trim_mat=trim_mat,
        outlets=[{"pos": (-1.18, 2.395, 0.32), "wall": "back"}, {"pos": (1.28, 2.395, 0.32), "wall": "back"}],
        switches=[{"pos": (-2.495, -1.58, 1.12), "wall": "left", "yaw": 0.5 * math.pi}, {"pos": (1.28, 2.395, 1.18), "wall": "back"}],
        cords=[{"start": (-1.18, 1.62, 0.585), "mid": (-1.18, 1.96, 0.36), "end": (-1.18, 2.37, 0.32), "sag": 0.08, "plug_at": "end"}, {"start": (-1.02, 1.44, 0.585), "end": (-1.16, 2.37, 0.30), "sag": 0.06, "plug_at": "end"}],
        art_specs=[{"pos": (0.0, 2.382, 1.96), "size": (1.26, 0.62), "wall": "back", "style": "landscape", "frame_color": (0.08, 0.048, 0.026, 1.0)}, {"pos": (-2.482, -1.05, 1.42), "size": (0.44, 0.52), "wall": "left", "yaw": 0.5 * math.pi, "style": "botanical", "frame_color": (0.08, 0.048, 0.026, 1.0)}],
    )
    dress_res = _build_nightstand_mug_books_and_casings(col_v5, env_root, trim_mat)
    env_bev = _upgrade_env_bevels_and_weathering()
    for mnm, pr in (("Mat_Goyal_Antique_Brass", "brass"), ("Mat_P16_BrushedBrass", "brass"), ("Mat_P16_DarkBronze", "dlc_gunmetal"), ("Mat_P16_ClockTrim", "steel"), ("Mat_V5_HVACSteel", "steel")):
        if (m := bpy.data.materials.get(mnm)) is not None: V5HS.upgrade_metal_pbr_v5(m, pr, "RADIAL", "Z", bevel_r=0.0005, oil_coat=0.04)
    fg_bokeh = None
    if cam_obj is not None:
        scene.frame_set(580); bpy.context.view_layer.update()
        fg_bokeh = V4CIN.add_foreground_depth_frame(cam_obj, col_v5, name="V5_P16_FG_DoorJambBokeh", side="left", dist=0.44, mat=trim_mat, active_ranges=[C.BEATS["1B_FLIPPED_MATTRESS"], C.BEATS["3_THREE_MATTRESS_STACK"], C.BEATS["6A_SURVIVE_RELIEF"]])
        if fg_bokeh is not None and fg_bokeh.data and fg_bokeh.data.vertices: fg_bokeh.location.x = max(v.co.x for v in fg_bokeh.data.vertices) * 0.145

    # 7. Cinema Polish, Window Portal, Venetian Gobo, Isolated Moonbeam Shaft, Kelvin & Single AgX-Punchy Optics Lock
    scene["_v5_comp_locked"] = True
    cin = V4CIN.apply_v4_cinema_polish(scene, preset="twilight_bedroom", samples=int(samples), hero_pos=(0.15, 1.02, 1.48), rim_offset=(-2.25, 0.36, 0.72), acc_offset=(-1.25, -0.46, 0.30), rim_scale=0.85, acc_scale=0.90, bokeh_points=(v3_prep or {}).get("bokeh_points"))
    V3P16.gate_v3_lights(cin["v3"], C)
    dust = V4CIN.add_atmospheric_dust_motes(scene, center=(0.0, 0.65, 1.35), bounds=(2.4, 2.2, 1.5), count=90, seed=16, color=(0.96, 0.90, 0.80), emission=0.58, col=col_v5)
    for lay in dust["layers"]: SA.keyframe_visibility(lay, [(1, 742), (1177, tf)], total_frames=tf)

    ld_p = bpy.data.lights.new("L_P16_MoonWindowPortal_Data", type="AREA"); ld_p.shape, ld_p.size, ld_p.size_y = "RECTANGLE", 1.36, 1.46
    if hasattr(ld_p, "cycles") and hasattr(ld_p.cycles, "is_portal"): ld_p.cycles.is_portal = True
    ob_p = bpy.data.objects.new("L_P16_MoonWindowPortal", ld_p); ob_p.location = Vector((-2.46, 0.85, 1.63))
    ob_p.rotation_euler = Vector((1.0, 0.0, 0.0)).to_track_quat("-Z", "Y").to_euler("XYZ"); ob_p.visible_camera = ob_p.visible_glossy = False; col_v5.objects.link(ob_p)

    gobo = ARCH.add_spot_gobo_light(col_v5, "L_P16_VenetianGobo", loc=(-2.36, 0.85, 2.04), target=(0.35, 2.28, 1.42), energy=58.0, kelvin=6600.0, pattern="blinds", soft_size=0.032, spot_size_deg=84.0, spot_blend=0.85)
    gobo.visible_camera = gobo.visible_glossy = False
    BENV._kf_energy(gobo, ((1, 58.0), (742, 58.0), (743, 0.0), (1176, 0.0), (1177, 58.0), (tf, 58.0)))

    beam_names = ("L_P16_MoonShaft", "L_P16_VenetianGobo")
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V5_P16_MoonlightShaft", location=(-1.32, 0.84, 1.42), scale=(1.95, 1.30, 1.35), rotation=(0.0, math.radians(-24.0), 0.0), density=0.0058, color=(0.64, 0.78, 1.0), anisotropy=0.72, col=col_v5, beam_light_names=beam_names)
    SA.keyframe_visibility(shaft, [(1, 672), (693, 742), (1177, tf)], total_frames=tf)

    kmap = {
        "L_P16_LampPractical": 2700.0, "L_P16_SideLampPractical": 2700.0, "L_P16_WarmKey": 2700.0, "L_P16_WarmFill": 2850.0,
        "L_P16_GunKey": 2900.0, "L_P16_LadderPracticalFill": 2700.0, "L_P16_FloorLadderBounce": 2700.0, "L_V4_P16_HeroWarmBounce": 2700.0,
        "L_V4_P16_TwilightWallBounce": 2850.0, "V3_CinemaWarmAccent": 2700.0, "Light_P16_MuzzleFlash": 2400.0, "Light_P16_S2MuzzleBounce": 2400.0,
        "L_P16_MoonRim": 6600.0, "L_P16_MoonWinSouth": 6600.0, "L_P16_MoonShaft": 6600.0, "L_P16_VenetianGobo": 6600.0,
        "L_P16_GunMoonRim": 6600.0, "L_P16_HairRim": 6600.0, "L_P16_RightCornerAmbient": 6600.0, "L_P16_TowerBackRim": 6600.0,
        "L_P16_TowerCrownKicker": 2900.0, "L_V4_P16_HeroMoonFill": 6600.0, "V3_CinemaCoolRim": 6600.0, "L_V4_P16_XRayCavityFill": 3400.0,
        "L_V5_P16_XRayBacklight": 3200.0, "L_V5_P16_XRayFacadeKey": 3600.0, "L_P16_XRayMicroKey": 3600.0, "L_P16_XRayMicroRim": 3000.0,
        "V5_EyeCatchlight": 5800.0, "Light_P16_RewindCyanRim": 5600.0,
    }
    opt_res = V5KIT.apply_v5_lighting_and_optics_lock(
        scene, col_v5, hero_head_xyz=(0.0, 1.24, 1.32), cool_rim_pos=(1.22, 1.82, 1.88),
        beam_light_names=beam_names, kelvin_map=kmap, gobo_exclude_hero_names=("L_P16_VenetianGobo",),
        xray_window=(743, 1176), total_frames=tf, mode="cinema", look="AgX - Punchy", samples=int(samples),
        cool_rim_energy=20.0, cool_rim_kelvin=6600.0,
    )
    if (hrim := bpy.data.objects.get("L_V5_HeroCoolRim")) is not None:
        for fr, loc, tgt in ((1, (1.22, 1.82, 1.88), (0.0, 1.24, 1.32)), (swap_f - 1, (1.22, 1.82, 1.88), (0.0, 1.24, 1.32)), (swap_f, (-0.42, 1.95, 2.48), (1.75, 0.74, 1.50)), (1408, (-1.10, 1.92, 2.34), (-0.36, 1.18, 1.54)), (tf, (-1.10, 1.92, 2.34), (-0.36, 1.18, 1.54))):
            hrim.location, hrim.rotation_euler = Vector(loc), (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            hrim.keyframe_insert("location", frame=fr); hrim.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(hrim, "BEZIER", handle_type="AUTO_CLAMPED"); V4UP._set_cut_const(hrim, swap_f - 1)
    # Enforce strictly ONE CompositorNodeTree for C1_cycles53_lock
    for ng in list(bpy.data.node_groups):
        if ng.bl_idname == "CompositorNodeTree" and ng != scene.compositing_node_group:
            bpy.data.node_groups.remove(ng, do_unlink=True)
    # 8. QA Round-2, Round-3 & Round-4 Surgical Polish + Final V5 PBR Hygiene Pass
    q2_res = Q2P.apply_p16_v5q2_polish(scene, col_v5, env, gun, props, xray, hero, C)
    q3_res = {**Q3C.apply_p16_v5q3_cutaway_xray(scene, col_v5, gun, xray, C), **Q3L.apply_p16_v5q3_climax_lookdev(scene, col_v5, env, props, hero, C)}
    q4_res = {**Q4C.apply_p16_v5q4_cutaway_xray(scene, col_v5, gun, xray, C), **Q4H.apply_p16_v5q4_climax_hero(scene, col_v5, env, props, hero, C)}
    hyg_res = V5KIT.sanitize_v5_pbr_hygiene(scene)
    scene.frame_set(1); bpy.context.view_layer.update()
    return {"hands": len(hands_res.get("meshes") or ()), "glock_kit": glock_kit, "shimmer": shimmer_st, "physics": phys_res, "xray_bul": xray_bul, "room_v4": room_v4, "light_v4": light_v4, "climax": climax_res, "micro": (mm1, mm2), "rom": rom_res, "pre_char": pre_char, "char": char_res, "wave_cuff": wave_cuff, "mattress_xray": mx_res, "arch": len(arch_kit), "dress": dress_res, "env_bev": env_bev, "fg_bokeh": getattr(fg_bokeh, "name", None), "optics": opt_res, "q2": q2_res, "q3": q3_res, "q4": q4_res, "hygiene": hyg_res}
