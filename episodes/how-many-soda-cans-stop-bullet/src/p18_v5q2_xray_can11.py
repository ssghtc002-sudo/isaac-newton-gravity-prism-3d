"""p18_v5q2_xray_can11.py — S3-18 V5Q4 Backlit Amber X-Ray Cola, Clean Breaches & Can #11 Lighting Orchestrator (<=220L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_ROOT = _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p18_v5_soda_vfx as V5SD, p18_v5q4_can11_cnc as Q4C11, studio_animation as SA, studio_v5_hard_surface as V5HS  # noqa: E402


def _mk_area_ll(
    col: Any, nm: str, par: Any, loc: tuple[float, float, float], aim: tuple[float, float, float],
    rgb: tuple[float, float, float], pwr: float, sz: float, vis: tuple[int, int], tf: int,
    ll_nm: str, recs: list[Any], glossy: bool = False,
) -> Any:
    if par is None: return None
    if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new(nm, "AREA"); ld.shape, ld.size, ld.color, ld.energy = "DISK", sz, rgb, pwr
    if hasattr(ld, "use_shadow"): ld.use_shadow = False
    lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location = par, Vector(loc)
    lo.rotation_euler = Vector(aim).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera = lo.visible_volume_scatter = lo.visible_transmission = False
    lo.visible_glossy = bool(glossy)
    col.objects.link(lo); SA.keyframe_visibility(lo, [vis], total_frames=tf)
    ll = bpy.data.collections.get(ll_nm) or bpy.data.collections.new(ll_nm)
    for o in list(ll.objects): ll.objects.unlink(o)
    [ll.objects.link(o) for o in recs if o is not None and o.name not in ll.objects]
    if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll
    return lo


def _upgrade_xray_backlit_cola_bubbles_and_breach(col: Any, xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Deep amber X-ray cola (0 seam ghost patch!), TIR bubbles, opaque metallic torn breach petals & glare-free Can #11 lights."""
    for mnm, dens, ior_v, vol_c, base_c in (
        ("Mat_P18_XRay_DarkCola", 48.0, 1.05, (0.62, 0.16, 0.014, 1.0), (0.76, 0.34, 0.07, 1.0)),
        ("Mat_P18_Can11_DarkCola", 26.0, 1.03, (0.74, 0.24, 0.025, 1.0), (0.86, 0.44, 0.10, 1.0)),
        ("Mat_P18_Can11_EntrySplashCola", 38.0, 1.06, (0.62, 0.16, 0.014, 1.0), (0.76, 0.34, 0.07, 1.0)),
    ):
        if (m := bpy.data.materials.get(mnm)) is None or not m.use_nodes or not m.node_tree: continue
        for nd in m.node_tree.nodes:
            if nd.type == "VOLUME_ABSORPTION":
                nd.inputs["Color"].default_value = vol_c
                if nd.inputs["Density"].is_linked and nd.inputs["Density"].links[0].from_node.type == "MATH":
                    nd.inputs["Density"].links[0].from_node.inputs[1].default_value = float(dens)
                else: nd.inputs["Density"].default_value = float(dens)
            elif nd.type == "BSDF_PRINCIPLED":
                nd.inputs["Base Color"].default_value = base_c
                if "Transmission Weight" in nd.inputs: nd.inputs["Transmission Weight"].default_value = 0.98
                nd.inputs["Roughness"].default_value, nd.inputs["IOR"].default_value = 0.022, float(ior_v)
            elif nd.type == "BSDF_TRANSPARENT": nd.inputs["Color"].default_value = (0.86, 0.54, 0.20, 1.0)
    if (m_xi := bpy.data.materials.get("Mat_P18_XRay_InnerDarkAlum")) is not None:
        V5HS.upgrade_metal_pbr_v5(m_xi, "aluminum_6061", "RADIAL", "Z", bevel_r=0.0004, oil_coat=0.0, r_range=(0.24, 0.38), aniso=0.45, f0_override=(0.18, 0.10, 0.045), f82_override=(0.42, 0.28, 0.15))
    if (m_c11i := bpy.data.materials.get("Mat_P18_Can11_InnerDarkAlum")) is not None:
        V5HS.upgrade_metal_pbr_v5(m_c11i, "aluminum_6061", "RADIAL", "Z", bevel_r=0.0004, oil_coat=0.0, r_range=(0.26, 0.40), aniso=0.45, f0_override=(0.36, 0.22, 0.095), f82_override=(0.68, 0.48, 0.26))
    if (m_xs := bpy.data.materials.get("Mat_P18_XRay_Silver")) is not None:
        V5HS.upgrade_metal_pbr_v5(m_xs, "aluminum_6061", "RADIAL", "Z", bevel_r=0.00035, oil_coat=0.0, r_range=(0.18, 0.28), aniso=0.52, f0_override=(0.72, 0.74, 0.78), f82_override=(0.95, 0.96, 0.98))
    bub_upd = 0
    for mnm in ("Mat_P18_XRay_CO2Bubbles", "Mat_P18_WakeBubbles", "Mat_P18_Can11_CO2Bubbles"):
        if (m := bpy.data.materials.get(mnm)) is None or not m.use_nodes or not m.node_tree: continue
        nt = m.node_tree; bs = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
        if bs is None or nt.nodes.get("V5Q2_BubbleTIR") is not None: continue
        for k, v in (("Base Color", (0.995, 0.998, 1.0, 1.0)), ("Metallic", 0.0), ("Roughness", 0.012), ("IOR", 0.746), ("Transmission Weight", 0.98), ("Specular IOR Level", 0.65), ("Coat Weight", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        dsts = [lk.to_socket for lk in list(bs.outputs["BSDF"].links)]
        if dsts:
            [nt.links.remove(lk) for lk in list(bs.outputs["BSDF"].links)]
            lw, gl = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeBsdfGlossy")
            lw.name, lw.inputs["Blend"].default_value = "V5Q2_BubbleTIR", 0.38
            gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.98, 0.99, 1.0, 1.0), 0.014
            rim = V5SD._mm(nt, "MULTIPLY", V5SD._mm(nt, "POWER", V5SD._mm(nt, "MAXIMUM", lw.outputs["Fresnel"], 1e-4), 1.65, True), 0.92, True)
            sh = V5SD._mix_sh(nt, rim, bs.outputs["BSDF"], gl.outputs["BSDF"])
            for d in dsts: nt.links.new(sh, d)
        bub_upd += 1
    for bnm in ("Hero_P18_XRay_CO2Bubbles", "Hero_P18_XRay_WakeBubbles", "Hero_P18_Can11_CO2Bubbles", "VFX_P18_Can11_WakeBubbles"):
        if (bo := bpy.data.objects.get(bnm)) is not None and bo.type == "MESH" and bo.data and (nv := len(bo.data.vertices)):
            me = bo.data; dr = np.float32(0.00028 if "Wake" in bnm else 0.00020)
            co = np.empty(nv * 3, np.float32); nrm = np.empty(nv * 3, np.float32)
            me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", nrm); me.vertices.foreach_set("co", (co + nrm * dr))
            if me.shape_keys:
                kbuf = np.empty(nv * 3, np.float32)
                for kb in me.shape_keys.key_blocks: kb.data.foreach_get("co", kbuf); kb.data.foreach_set("co", (kbuf + nrm * dr))
            me.update()
    for mnm, ca, cb, em_s, max_a in (("Mat_P18_CavCore", (0.92, 0.88, 0.80, 1.0), (1.0, 0.99, 0.95, 1.0), 2.2, 0.48), ("Mat_P18_CavWake", (0.82, 0.72, 0.56, 1.0), (0.98, 0.95, 0.88, 1.0), 1.45, 0.34), ("Mat_P18_Can11_CavWake", (0.90, 0.84, 0.72, 1.0), (1.0, 0.98, 0.92, 1.0), 1.65, 0.32)):
        if (mc := bpy.data.materials.get(mnm)) is None or not mc.use_nodes or not mc.node_tree: continue
        for nd in mc.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA": nd.inputs[6].default_value, nd.inputs[7].default_value = ca, cb
            elif nd.type == "MATH" and nd.operation == "MULTIPLY":
                if not nd.inputs[1].is_linked and 0.20 <= float(nd.inputs[1].default_value) <= 0.42: nd.inputs[1].default_value = float(max_a)
                elif not nd.inputs[0].is_linked and 1.2 <= float(nd.inputs[0].default_value) <= 3.5: nd.inputs[0].default_value = float(em_s)
            elif nd.type == "EMISSION" and not nd.inputs["Strength"].is_linked: nd.inputs["Strength"].default_value = float(em_s)
    for lnm, cap_e, kill_gloss in (("L_P18_XRayColaPrevFill", 0.32, False), ("L_P18_Can11BackGlow", 0.14, True)):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data:
            if kill_gloss: lo.visible_glossy = False
            lo.data.energy = min(float(lo.data.energy), cap_e)
            if lo.data.animation_data and lo.data.animation_data.action:
                for fc in SA.iter_action_fcurves(lo.data.animation_data.action, getattr(lo.data.animation_data, "action_slot", None)):
                    if fc.data_path == "energy":
                        for kp in fc.keyframe_points: kp.co.y = min(float(kp.co.y), cap_e)
                        fc.update()
    vis4, vis5 = (int(C.BEATS["4A_XRAY_SHOCKWAVE"][0]), int(C.BEATS["4B_XRAY_MUSHROOM_DRAG"][1])), (int(C.BEATS["5_CAN11_DEAD_STOP"][0]), int(C.BEATS["5_CAN11_DEAD_STOP"][1]))
    lr, c11_rt, row_rt = bpy.data.objects.get("Hero_P18_XRayLensRoot"), bpy.data.objects.get("Hero_P18_Can11CutawayRoot"), xray.get("row_root") or bpy.data.objects.get("Hero_P18_XRayRowRoot")
    b_obj = bpy.data.objects.get("Hero_P18_Bullet")
    walls_o = xray.get("xray_walls") or bpy.data.objects.get("Hero_P18_XRay_CanWalls")
    breach_sk = 0
    if walls_o is not None and walls_o.type == "MESH" and walls_o.data:
        z0, r, h, zl, wt = float(C.Z_TABLE_TOP), float(C.CAN_RAD), float(C.CAN_HEIGHT), float(C.Z_LINE), 0.0012
        bm_w = bmesh.new(); n_seg = 64
        z_bot = [0.0, 0.007, 0.018, 0.032, 0.046, zl - z0 - 0.010, zl - z0 - 0.004, zl - z0]
        z_top = [zl - z0, zl - z0 + 0.004, zl - z0 + 0.010, 0.076, 0.090, 0.106, h - 0.006, h]
        _rad_z = lambda dz: SA.lerp(r * 0.84, r, dz / 0.007) if dz < 0.007 else (SA.lerp(r * 0.88, r * 0.82, (dz - (h - 0.006)) / 0.006) if dz > h - 0.006 else r)
        v_side: list[tuple[Any, int]] = []
        for i in range(11):
            yc = float(C.can_center_y(i))
            for zs_band, side_sgn in ((z_bot, -1), (z_top, 1)):
                out_r, in_r = [], []
                for dz in zs_band:
                    rr = _rad_z(dz); ro, ri = [], []
                    for s in range(n_seg + 1):
                        a = 0.5 * math.pi + math.pi * s / float(n_seg)
                        vo = bm_w.verts.new((rr * math.cos(a), yc + rr * math.sin(a), z0 + dz))
                        vi = bm_w.verts.new((max(0.003, rr - wt) * math.cos(a), yc + max(0.003, rr - wt) * math.sin(a), z0 + max(0.0035, dz)))
                        v_side.append((vo, side_sgn)); v_side.append((vi, side_sgn)); ro.append(vo); ri.append(vi)
                    out_r.append(ro); in_r.append(ri)
                for k in range(len(zs_band) - 1):
                    for s in range(n_seg):
                        bm_w.faces.new((out_r[k][s], out_r[k][s + 1], out_r[k + 1][s + 1], out_r[k + 1][s])).material_index = 0
                        bm_w.faces.new((in_r[k][s + 1], in_r[k][s], in_r[k + 1][s], in_r[k + 1][s + 1])).material_index = 3
                    for end_s, rev in ((0, False), (n_seg, True)):
                        q = (out_r[k][end_s], out_r[k + 1][end_s], in_r[k + 1][end_s], in_r[k][end_s]); bm_w.faces.new(q if rev else q[::-1]).material_index = 1
                if side_sgn == -1:
                    vc_b = bm_w.verts.new((-0.0005, yc, z0 + 0.0082))
                    for s in range(n_seg):
                        bm_w.faces.new((out_r[0][s + 1], out_r[0][s], in_r[0][s], in_r[0][s + 1])).material_index = 1
                        bm_w.faces.new((vc_b, in_r[0][s], in_r[0][s + 1])).material_index = 1
                else:
                    for s in range(n_seg): bm_w.faces.new((out_r[-1][s], out_r[-1][s + 1], in_r[-1][s + 1], in_r[-1][s])).material_index = 1
            if i < 10:
                yg = yc + r + 0.0010
                bv = [bm_w.verts.new(p) for p in ((-0.0315, yg - 0.0030, z0 + 0.005), (-0.0315, yg + 0.0030, z0 + 0.005), (-0.0315, yg + 0.0030, z0 + h - 0.006), (-0.0315, yg - 0.0030, z0 + h - 0.006))]
                bm_w.faces.new(bv).material_index = 3
        bm_w.verts.index_update(); side_map = {v.index: sg for v, sg in v_side}
        bmesh.ops.recalc_face_normals(bm_w, faces=list(bm_w.faces))
        for f in bm_w.faces: f.smooth = True
        bm_w.normal_update(); me_w = walls_o.data; walls_o.shape_key_clear(); bm_w.to_mesh(me_w); bm_w.free(); me_w.update()
        walls_o.shape_key_add(name="Basis", from_mix=False); nv_w = len(me_w.vertices)
        co_w = np.empty(nv_w * 3, np.float32); me_w.vertices.foreach_get("co", co_w); co_w = co_w.reshape(-1, 3)
        sg_w = np.where(co_w[:, 2] >= zl, 1.0, -1.0).astype(np.float32)
        for vi, sg in side_map.items():
            if vi < nv_w: sg_w[vi] = float(sg)
        _ss = lambda a, b, x: (t := np.clip((x - a) / max(1e-8, b - a), 0.0, 1.0)) * t * (3.0 - 2.0 * t)
        wall_ys = [(f"WallEnt_{i:02d}", float(C.can_center_y(i)) - r) for i in range(11)] + [(f"WallExt_{i:02d}", float(C.can_center_y(i)) + r) for i in range(10)]
        for sk_nm, yw in wall_ys:
            f_hit = next((fr for fr in range(vis4[0], vis4[1] + 1) if float(C.bullet_pos_at(float(fr))[1]) >= yw + 0.0012), vis4[1] + 5)
            if f_hit > vis4[1]: continue
            sk = walls_o.shape_key_add(name=sk_nm, from_mix=False); breach_sk += 1
            dyw, dz = np.abs(co_w[:, 1] - yw), co_w[:, 2] - zl
            mask = (dyw < 0.0058) & (np.abs(dz) < 0.0086) & (co_w[:, 0] > -0.018)
            out_co = co_w.copy()
            if np.any(mask):
                w = (1.0 - _ss(0.0008, 0.0058, dyw[mask])) * (1.0 - _ss(0.0020, 0.0086, np.abs(dz[mask])))
                out_co[mask, 0] += 0.0012 * w; out_co[mask, 1] += 0.0046 * w; out_co[mask, 2] += sg_w[mask] * 0.0058 * w
            sk.data.foreach_set("co", out_co.ravel())
            for fr in sorted({vis4[0], max(vis4[0], f_hit - 1), min(vis4[1], f_hit + 4), vis4[1]}):
                sk.value = SA.smoothstep(float(f_hit - 1), float(f_hit + 4), float(fr)); sk.keyframe_insert("value", frame=fr)
        if me_w.shape_keys: SA.set_fcurve_interp(me_w.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    petals_n = Q4C11.build_xray_metallic_breach_petals(col, row_rt, walls_o, C, vis4, tf)
    # Recess X-ray soda front plane to x=-0.0014 (NO seam box bridges -> 0 orange ghost patch, opaque metal sits cleanly in front!)
    soda_xr = xray.get("xray_soda") or bpy.data.objects.get("Hero_P18_XRay_SodaLiquid")
    if soda_xr is not None and soda_xr.type == "MESH" and soda_xr.data:
        for v in soda_xr.data.vertices:
            if float(v.co.x) > -0.0014: v.co.x = -0.0014
        soda_xr.data.update()
    xr_recs = [bpy.data.objects.get(k) for k in ("Hero_P18_XRay_CanWalls", "Hero_P18_XRay_BreachPetals", "Hero_P18_XRay_SodaLiquid", "Hero_P18_XRay_CO2Bubbles", "Hero_P18_XRay_WakeBubbles", "Hero_P18_Bullet")]
    _mk_area_ll(col, "L_P18_V5Q2_XRayAmberBacklight", lr, (0.095, -0.015, 0.012), (-1.0, 0.12, -0.10), (1.0, 0.52, 0.12), 1.85, 0.14, vis4, tf, "LL_P18_V5Q2_XRayAmber", xr_recs, glossy=True)
    _mk_area_ll(col, "L_P18_V5Q2_XRayRimSparkle", lr, (0.075, 0.065, 0.045), (-0.8, -0.6, -0.3), (1.0, 0.86, 0.62), 1.15, 0.065, vis4, tf, "LL_P18_V5Q2_XRayAmber", xr_recs, glossy=True)
    c11_recs = [bpy.data.objects.get(k) for k in ("Hero_P18_Can11_CutawayShell", "Hero_P18_Can11_SodaInterior", "Hero_P18_Can11_CO2Bubbles", "VFX_P18_Can11_WakeBubbles", "Hero_P18_Can11_EntryPetals")]
    _mk_area_ll(col, "L_P18_V5Q2_Can11AmberBacklight", c11_rt, (0.110, -0.012, 0.072), (-1.0, 0.08, -0.32), (1.0, 0.56, 0.16), 2.15, 0.11, vis5, tf, "LL_P18_V5Q2_Can11Amber", c11_recs, glossy=False)
    _mk_area_ll(col, "L_P18_V5Q4_Can11LowerFill", c11_rt, (0.095, 0.006, 0.022), (-1.0, -0.04, 0.12), (1.0, 0.60, 0.18), 1.35, 0.08, vis5, tf, "LL_P18_V5Q2_Can11Amber", c11_recs, glossy=False)
    _mk_area_ll(col, "L_P18_V5Q3_Can11BulletRim", c11_rt, (0.118, -0.008, 0.088), (-1.0, 0.28, -0.28), (1.0, 0.78, 0.36), 16.5, 0.048, vis5, tf, "LL_P18_V5Q3_Can11Bullet", [b_obj], glossy=True)
    _mk_area_ll(col, "L_P18_V5Q4_Can11BulletTopKey", c11_rt, (0.092, 0.042, 0.112), (-0.82, -0.18, -0.54), (1.0, 0.90, 0.72), 11.5, 0.040, vis5, tf, "LL_P18_V5Q3_Can11Bullet", [b_obj], glossy=True)
    return {"bubbles_upgraded": bub_upd, "breach_keys": breach_sk, "metallic_petals": petals_n}


def apply_p18_v5q2_xray_and_can11(col: Any, xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Apply V5Q4 zero-ghost-patch X-ray breaches, zero-zipper CNC Can #11, glare-free label & crisp trapped copper bullet."""
    st_xray = _upgrade_xray_backlit_cola_bubbles_and_breach(col, xray, C, tf)
    st_c11 = Q4C11.rebuild_can11_cnc_cutaway(xray, C, tf)
    return {"xray_backlit": st_xray, "can11_cnc": st_c11}
