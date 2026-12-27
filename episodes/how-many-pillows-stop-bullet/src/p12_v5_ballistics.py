"""p12_v5_ballistics.py — S3-12 V5 R2 X-Ray Cotton Chamber/Snowball/Facade, Plush Weave, 48mm P7 Bulge & Slice (<= 340L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA, studio_physics as SPHYS, studio_v5_hard_surface as V5HS  # noqa: E402

_IVORY_SSS = (1.0, 0.96, 0.88)


def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (nt.links.new(v, nd.inputs[i]) if hasattr(v, "node") else setattr(nd.inputs[i], "default_value", float(v)))
    return nd.outputs["Value"]


def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp, nd.interpolation_type = True, ("SMOOTHSTEP" if smooth else "LINEAR")
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = float(f0), float(f1)
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]


def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    for i, v in ((0, fac), (6, a), (7, b)): (nt.links.new(v, nd.inputs[i]) if hasattr(v, "node") else setattr(nd.inputs[i], "default_value", v))
    return nd.outputs[2]


def _clear_links(nt: Any, sock: Any) -> None:
    for lk in list(sock.links): nt.links.remove(lk)


def _clear_fcurves(id_data: Any, data_paths: tuple[str, ...]) -> None:
    ad = getattr(id_data, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))):
        if fc.data_path in data_paths:
            for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)


def _splice_ao(nt: Any, bs: Any, tag: str, dist: float, lo: float, only_local: bool = True) -> None:
    if nt.nodes.get(tag) is not None: return
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = tag, 8, only_local, float(dist)
    bc = bs.inputs["Base Color"]; src = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value)
    if bc.is_linked: nt.links.remove(bc.links[0])
    nt.links.new(_mix_c(nt, 1.0, src, _mr(nt, ao.outputs["AO"], 0.0, 1.0, lo, 1.0, smooth=False), "MULTIPLY"), bc)


def _rad_yz(nt: Any, ref_obj: Any) -> Any:
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"); tc.object = ref_obj; nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    return _math(nt, "SQRT", _math(nt, "MAXIMUM", _math(nt, "ADD", _math(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]), _math(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])), 1e-8))


def _upgrade_xray_cotton_backlit(col: Any, C: Any) -> dict[str, int]:
    """Deep warm-taupe X-ray chamber (Translucent=0.03, Emission=0) & warm-ivory AO cotton batting/layers/web/wisps."""
    _ = col; lr = float(getattr(C, "XRAY_LENS_RAD", 0.036))
    lens_root, facade_root = bpy.data.objects.get("Hero_P12_XRayLensRoot"), bpy.data.objects.get("Hero_P12_XRayFacadeRoot")
    st = {"chamber": 0, "batting": 0}
    if (m_ch := bpy.data.materials.get("Mat_P12_XRay_CottonChamber")) is not None and m_ch.node_tree:
        nt = m_ch.node_tree
        if (bs := next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)) is not None:
            for k in ("Base Color", "Normal", "Emission Strength", "Emission Color"):
                if k in bs.inputs: _clear_links(nt, bs.inputs[k])
            tc_f, ns_m, ns_b, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
            tc_f.object, ns_m.inputs["Scale"].default_value, ns_m.inputs["Detail"].default_value, ns_m.inputs["Roughness"].default_value = facade_root, 35.0, 7.0, 0.65
            ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value, ns_b.inputs["Roughness"].default_value = 260.0, 8.0, 0.68
            bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.45, 0.00040
            nt.links.new(tc_f.outputs["Object"], ns_m.inputs["Vector"]); nt.links.new(tc_f.outputs["Object"], ns_b.inputs["Vector"])
            nt.links.new(ns_b.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
            col_t = _mix_c(nt, ns_m.outputs["Fac"], (0.16, 0.135, 0.11, 1.0), (0.28, 0.24, 0.20, 1.0))
            nt.links.new(_mix_c(nt, 1.0, col_t, _mr(nt, _rad_yz(nt, lens_root), lr * 0.42, lr * 1.12, 1.0, 0.64), "MULTIPLY"), bs.inputs["Base Color"])
            if hasattr(bs, "subsurface_method"): bs.subsurface_method = "RANDOM_WALK"
            for k, v in (("Emission Strength", 0.0), ("Roughness", 0.94), ("Diffuse Roughness", 0.85), ("Sheen Weight", 0.36), ("Sheen Tint", (0.84, 0.78, 0.70, 1.0)), ("Specular IOR Level", 0.03), ("Subsurface Weight", 0.10), ("Subsurface Scale", 0.004), ("Subsurface Radius", _IVORY_SSS)):
                if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
            if (trl_nd := nt.nodes.get("V5_ChamberTranslucent")) is None:
                outs = list(bs.outputs["BSDF"].links); trl, mx = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader")
                trl.name, trl.inputs["Color"].default_value, mx.name, mx.inputs["Fac"].default_value = "V5_ChamberTranslucent", (0.84, 0.77, 0.67, 1.0), "V5_ChamberTrlMix", 0.03
                nt.links.new(bs.outputs["BSDF"], mx.inputs[1]); nt.links.new(trl.outputs["BSDF"], mx.inputs[2])
                for lk in outs: dst = lk.to_socket; nt.links.remove(lk); nt.links.new(mx.outputs["Shader"], dst)
            else:
                trl_nd.inputs["Color"].default_value = (0.84, 0.77, 0.67, 1.0)
                if (mx := nt.nodes.get("V5_ChamberTrlMix")) is not None: mx.inputs["Fac"].default_value = 0.03
            st["chamber"] = 1
    for mnm in ("Mat_P12_XRay_CottonBattingBack", "Mat_P12_XRay_CottonBattingEdge", "Mat_P12_XRayCottonWall_A", "Mat_P12_XRayCottonWall_B", "Mat_P12_XRay_FiberWeb", "Mat_P12_TornCottonWisp"):
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.node_tree: continue
        nt = mat.node_tree
        for nd in nt.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                if hasattr(nd, "subsurface_method"): nd.subsurface_method = "RANDOM_WALK"
                _clear_links(nt, nd.inputs["Base Color"]); nd.inputs["Base Color"].default_value = (0.76, 0.72, 0.66, 1.0)
                _splice_ao(nt, nd, "V5_CottonAO", 0.015, 0.56, only_local=True)
                for k, v in (("Roughness", 0.92), ("Diffuse Roughness", 0.85), ("Sheen Weight", 0.68), ("Specular IOR Level", 0.04), ("Subsurface Weight", 0.18), ("Subsurface Scale", 0.004), ("Subsurface Radius", _IVORY_SSS), ("Emission Strength", 0.0)):
                    if k in nd.inputs and not nd.inputs[k].is_linked: nd.inputs[k].default_value = v
                st["batting"] += 1
            elif nd.type == "MIX_SHADER" and any(lk.from_node.type == "BSDF_TRANSLUCENT" for lk in nd.inputs[2].links): nd.inputs["Fac"].default_value = 0.15
            elif mnm == "Mat_P12_XRay_CottonBattingBack" and nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Max"].default_value) - 0.22) < 0.03:
                nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Max"].default_value = 0.28, 0.72, 0.68
            elif mnm.startswith("Mat_P12_XRayCottonWall_") and nd.type == "MAP_RANGE":
                if abs(float(nd.inputs["To Max"].default_value) - 0.58) < 0.03: nd.inputs["To Max"].default_value = 0.82
                elif abs(float(nd.inputs["From Min"].default_value) - 0.30) < 0.03: nd.inputs["From Min"].default_value = 0.22
            elif mnm == "Mat_P12_XRay_FiberWeb" and nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Max"].default_value) - 0.16) < 0.03: nd.inputs["To Max"].default_value = 0.34
    if (m_rg := bpy.data.materials.get("Mat_P12_XRay_GoldRing")) is not None and m_rg.node_tree:
        for nd in m_rg.node_tree.nodes:
            if nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Max"].default_value) - 4.4) < 0.3: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.85, 2.40
    return st


def _upgrade_pillows_and_feathers() -> dict[str, int]:
    """Deep 2K plush cotton weave bump (Str=0.35, Rough=0.86..0.94, DiffuseRough=0.80), Ø8mm piping & translucent feathers."""
    st = {"pillows": 0, "piping_objs": 0, "feathers": 0}
    for mnm in ["Mat_P12_SingleCotton"] + [f"Mat_P12_StackCotton_{i:02d}" for i in range(1, 8)] + ["Mat_P12_SleepPillowCotton", "Mat_P12_SparePillowCotton", "Mat_P12_NavyCharcoalDuvet", "Mat_P12_DuvetCuffSlate"]:
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.node_tree: continue
        nt = mat.node_tree
        if (bs := next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)) is None: continue
        if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = 0.80
        for k, v in (("Sheen Tint", (0.80, 0.78, 0.75, 1.0)), ("Sheen Roughness", 0.56), ("Specular IOR Level", 0.04)):
            if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
        r_in = bs.inputs["Roughness"]
        if r_in.is_linked and nt.nodes.get("V5_PlushRough") is None:
            src = r_in.links[0].from_socket; nt.links.remove(r_in.links[0]); mr_r = nt.nodes.new("ShaderNodeMapRange"); mr_r.name, mr_r.clamp = "V5_PlushRough", True
            mr_r.inputs["From Min"].default_value, mr_r.inputs["From Max"].default_value, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = 0.0, 1.0, 0.86, 0.94
            nt.links.new(src, mr_r.inputs["Value"]); nt.links.new(mr_r.outputs["Result"], r_in)
        elif not r_in.is_linked: r_in.default_value = 0.90
        if nt.nodes.get("V5_PlushWeave") is None:
            tc, wx, wy, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexNoise"); wx.name = "V5_PlushWeave"
            for wv, dr in ((wx, "X"), (wy, "Y")): wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", dr, 118.0, 0.55; nt.links.new(tc.outputs["UV"], wv.inputs["Vector"])
            ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 54.0, 6.0, 0.65; nt.links.new(tc.outputs["UV"], ns.inputs["Vector"])
            wh = _math(nt, "ADD", _math(nt, "MULTIPLY", _math(nt, "ADD", wx.outputs["Fac"], wy.outputs["Fac"]), 0.36), _math(nt, "MULTIPLY", ns.outputs["Fac"], 0.28), True)
            bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.35, 0.00065; nt.links.new(wh, bmp.inputs["Height"])
            if bs.inputs["Normal"].is_linked: prev = bs.inputs["Normal"].links[0].from_socket; nt.links.remove(bs.inputs["Normal"].links[0]); nt.links.new(prev, bmp.inputs["Normal"])
            nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
        if "Sheen Weight" in bs.inputs and nt.nodes.get("V5_SheenAO") is None:
            ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = "V5_SheenAO", 8, False, 0.14
            sh_ao, sw = _mr(nt, ao.outputs["AO"], 0.18, 1.0, 0.14, 0.52, smooth=False), bs.inputs["Sheen Weight"]
            if sw.is_linked: prev = sw.links[0].from_socket; nt.links.remove(sw.links[0]); nt.links.new(_math(nt, "MULTIPLY", sh_ao, _math(nt, "DIVIDE", prev, 0.56, True), True), sw)
            else: nt.links.new(sh_ao, sw)
        st["pillows"] += 1
    for onm in ["Hero_P12_SinglePillow"] + [f"Hero_P12_StackPillow_{i:02d}" for i in range(1, 8)]:
        if (ob := bpy.data.objects.get(onm)) is None or ob.type != "MESH" or ob.get("_v5_piping8mm"): continue
        me = ob.data; pip_vs = {vi for p in me.polygons if p.material_index == 1 for vi in p.vertices}
        if pip_vs:
            for vi in pip_vs:
                d = me.vertices[vi].normal * 0.00040; me.vertices[vi].co += d
                if me.shape_keys: [setattr(kb.data[vi], "co", kb.data[vi].co + d) for kb in me.shape_keys.key_blocks]
            me.update(); ob["_v5_piping8mm"] = True; st["piping_objs"] += 1
    for mnm in ["Mat_P12_SinglePiping", "Mat_P12_SleepPillowPiping"] + [f"Mat_P12_StackPiping_{i:02d}" for i in range(1, 8)]:
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.node_tree: continue
        nt = mat.node_tree
        if (bs := next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)) is None: continue
        for k, v in (("Diffuse Roughness", 0.72), ("Sheen Weight", 0.52), ("Sheen Tint", (0.72, 0.70, 0.68, 1.0))):
            if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
        if nt.nodes.get("V5_PipingCord") is None:
            tc, wv, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeBump")
            wv.name, wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "V5_PipingCord", "BANDS", "DIAGONAL", 260.0, 1.2
            bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.24, 0.00045; nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], bmp.inputs["Height"])
            if bs.inputs["Normal"].is_linked: prev = bs.inputs["Normal"].links[0].from_socket; nt.links.remove(bs.inputs["Normal"].links[0]); nt.links.new(prev, bmp.inputs["Normal"])
            nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    for mnm in ("Mat_P12_DownFeather", "Mat_P12_SettledDownFeather"):
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.node_tree: continue
        nt = mat.node_tree
        if (bs := next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)) is None: continue
        tan = nt.nodes.get("V5_FeatherTangent") or nt.nodes.new("ShaderNodeTangent"); tan.name, tan.direction_type = "V5_FeatherTangent", "UV_MAP"
        if "Tangent" in bs.inputs: nt.links.new(tan.outputs["Tangent"], bs.inputs["Tangent"])
        for k, v in (("Anisotropic", 0.55), ("Roughness", 0.48), ("Diffuse Roughness", 0.58), ("Sheen Weight", 0.50), ("Sheen Tint", (0.94, 0.92, 0.88, 1.0))):
            if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
        if "Anisotropic Rotation" in bs.inputs and not bs.inputs["Anisotropic Rotation"].is_linked:
            tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
            nt.links.new(_mr(nt, _math(nt, "SUBTRACT", sep.outputs["X"], 0.5) if "Settled" in mnm else sep.outputs["X"], -0.05, 0.05, -0.14, 0.14, smooth=False), bs.inputs["Anisotropic Rotation"])
        for nd in nt.nodes:
            if nd.type == "MIX_SHADER" and any(lk.from_node.type == "BSDF_TRANSLUCENT" for lk in nd.inputs[2].links): nd.inputs["Fac"].default_value = 0.38
            elif nd.type == "BSDF_TRANSLUCENT": nd.inputs["Color"].default_value = (0.95, 0.93, 0.88, 1.0)
        st["feathers"] += 1
    return st


def _upgrade_mach_cone_refraction(C: Any) -> int:
    """Replace cyan-emissive MachCone & BulletWakeShimmer with Camera-Ray-only Schlieren Refraction (IOR=1.03)."""
    mat = V5HS.make_camera_ray_mach_cone_mat(name="Mat_P12_MachCone_V5", ior=1.03, roughness=0.015)
    if (mp := mat.node_tree.nodes.get("V5_MachScroll")) is not None:
        b1a_1, b4a_1, f_p1, f_hx = int(C.BEATS["1A_GLOCK_MACRO"][1]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]), int(C.EV.get("single_pillow_hit", 296)), int(C.EV.get("head_exit", 358))
        for fr, yv in ((22, 0.0), (b1a_1, -5.8), (f_p1 - 12, 0.0), (f_hx + 10, -4.6), (642, 0.0), (b4a_1, -5.2)): mp.inputs["Location"].default_value = (0.0, yv, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=int(fr))
        SA.set_fcurve_interp(mat.node_tree, "LINEAR")
    replaced = 0
    for onm in ("VFX_P12_MachCone", "VFX_P12_BulletWakeShimmer"):
        if (ob := bpy.data.objects.get(onm)) is None or ob.type != "MESH": continue
        if len(ob.data.materials) > 0: ob.data.materials[0] = mat
        else: ob.data.materials.append(mat)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False; ob.visible_camera = True
        if hasattr(ob, "visible_volume_scatter"): ob.visible_volume_scatter = False
        replaced += 1
    return replaced


def _add_3stage_impact_morphs(scene: Any, C: Any) -> dict[str, int]:
    """3-stage impact Shape Keys on Single/Stack01 + unified active V5_P7_ClimaxBulge reaching Y=1.135m at f1098."""
    tf, drop_f = int(C.TOTAL_FRAMES), int(getattr(C, "STACK_DROP_FRAME", 1260))
    f_p1_in, f_p1, f_ent, f_stp = 262, int(C.EV["pillow1_hit"]), int(C.EV["stack_entry"]), int(C.EV["bullet_stop"])
    dz_s, dz_stk, st = float(C.Z_LINE) - 1.080, float(C.Z_LINE) - float(C.Z_STACK_CENTER), {"single_3stage": 0, "stack1_3stage": 0, "p7_bulge48mm": 0}
    def _kf_sk(kb: Any, keys: list[tuple[int, float]]) -> None:
        for fr, v in keys: kb.value = float(v); kb.keyframe_insert("value", frame=int(fr))
    def _build_3stage(ob: Any, dz: float, k_el: list[tuple[int, float]], k_pl: list[tuple[int, float]], k_ex: list[tuple[int, float]], rear_depth: float) -> bool:
        if ob is None or ob.type != "MESH": return False
        if ob.data.shape_keys is None: ob.shape_key_add(name="Basis", from_mix=False)
        for old in ("PierceEntry", "PierceExit", "FrontEntryDimple"):
            if (kb := ob.data.shape_keys.key_blocks.get(old)) is not None: kb.mute, kb.value = True, 0.0
        ref = ob.data.shape_keys.reference_key.data
        sk_el, sk_pl, sk_ex = (ob.data.shape_keys.key_blocks.get(nm) or ob.shape_key_add(name=nm, from_mix=False) for nm in ("SK_ElasticDent", "SK_PlasticCrater", "SK_ExitPetal"))
        for i, p in enumerate(ref):
            co = p.co; dx, dz_v = co.x, co.z - dz; r, ang = math.hypot(dx, dz_v), math.atan2(dz_v, dx); rx, rz = dx / max(1e-4, r), dz_v / max(1e-4, r)
            if co.y < -0.003:
                env = SA.smoothstep(0.003, 0.015, -co.y); g_el, g_pl = math.exp(-((r / 0.044) ** 2.0)), math.exp(-((r / 0.028) ** 2.0))
                pois, lip = -0.0042 * math.exp(-(((r - 0.048) / 0.016) ** 2.0)), -0.0036 * math.exp(-(((r - 0.022) / 0.010) ** 2.0)) * (1.0 + 0.30 * math.cos(6.0 * ang))
                sk_el.data[i].co = Vector((co.x - rx * 0.0035 * g_el * env, co.y + (0.024 * g_el + pois) * env, co.z - rz * 0.0035 * g_el * env))
                sk_pl.data[i].co = Vector((co.x - rx * 0.0055 * g_pl * env, co.y + (0.030 * g_pl + lip) * env, co.z - rz * 0.0055 * g_pl * env)); sk_ex.data[i].co = co.copy()
            elif co.y > 0.003:
                env = SA.smoothstep(0.003, 0.015, co.y); g_ex = math.exp(-((r / 0.042) ** 2.0))
                dy = (rear_depth * g_ex * (1.0 + 0.18 * math.cos(5.0 * ang + 0.35)) - 0.015 * math.exp(-((r / 0.0095) ** 2.0))) * env
                sk_ex.data[i].co = Vector((co.x + rx * 0.010 * g_ex * env, co.y + dy, co.z + rz * 0.010 * g_ex * env)); sk_el.data[i].co = sk_pl.data[i].co = co.copy()
            else: sk_el.data[i].co = sk_pl.data[i].co = sk_ex.data[i].co = co.copy()
        _kf_sk(sk_el, k_el); _kf_sk(sk_pl, k_pl); _kf_sk(sk_ex, k_ex); SA.set_fcurve_interp(ob.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); return True
    if _build_3stage(bpy.data.objects.get("Hero_P12_SinglePillow"), dz_s, [(1, 0.0), (f_p1_in - 4, 0.0), (f_p1_in - 1, 1.0), (f_p1_in + 4, 0.25), (418, 0.25), (422, 0.70), (426, 0.0), (tf, 0.0)], [(1, 0.0), (f_p1_in - 1, 0.0), (f_p1_in + 2, 1.0), (418, 1.0), (426, 0.0), (tf, 0.0)], [(1, 0.0), (f_p1 - 3, 0.0), (f_p1, 0.72), (f_p1 + 3, 1.0), (410, 1.0), (420, 0.0), (tf, 0.0)], 0.044): st["single_3stage"] = 1
    if _build_3stage(bpy.data.objects.get("Hero_P12_StackPillow_01"), dz_stk, [(1, 0.0), (686, 0.0), (692, 1.0), (700, 0.25), (drop_f, 0.25)], [(1, 0.0), (690, 0.0), (698, 1.0), (drop_f, 1.0)], [(1, 0.0), (f_ent - 4, 0.0), (f_ent + 2, 1.0), (drop_f, 1.0)], 0.028): st["stack1_3stage"] = 1
    if (p7 := bpy.data.objects.get("Hero_P12_StackPillow_07")) is not None and p7.data.shape_keys:
        for old in ("Bulge_Stop", "Bulge_Ripple", "V4_ImpactBulge", "SK_V5_ClimaxBulge48mm"):
            if (kb := p7.data.shape_keys.key_blocks.get(old)) is not None: kb.mute, kb.value = True, 0.0
        scene.frame_set(f_stp); bpy.context.view_layer.update()
        mw, inv3, ref = p7.matrix_world.copy(), p7.matrix_world.inverted().to_3x3(), p7.data.shape_keys.reference_key.data
        v_ap = min((p for p in ref if p.co.y > 0.008), key=lambda p: math.hypot((mw @ p.co).x, (mw @ p.co).z - float(C.Z_LINE)))
        dy_need = max(0.048, 1.137 - float((mw @ v_ap.co).y))  # Pre-Subsurf 1.137 -> exact 1.135m evaluated apex!
        sk_b = p7.data.shape_keys.key_blocks.get("V5_P7_ClimaxBulge") or p7.shape_key_add(name="V5_P7_ClimaxBulge", from_mix=False)
        sk_r = p7.data.shape_keys.key_blocks.get("SK_V5_ConcentricRipple") or p7.shape_key_add(name="SK_V5_ConcentricRipple", from_mix=False)
        sk_b.mute, sk_r.mute, sk_b.slider_max, sk_r.slider_min, sk_r.slider_max = False, False, 1.15, -1.0, 1.0
        for i, p in enumerate(ref):
            co = p.co
            if co.y <= 0.002: sk_b.data[i].co = sk_r.data[i].co = co.copy(); continue
            pw = mw @ co; dx, dz_v = float(pw.x), float(pw.z) - float(C.Z_LINE)
            r, ang, env = math.hypot(dx, dz_v), math.atan2(dz_v, dx), SA.smoothstep(0.002, 0.015, co.y)
            tent = 0.78 * math.exp(-((r / 0.056) ** 1.95)) * (1.0 - SA.smoothstep(0.072, 0.130, r)) + 0.22 * math.exp(-((r / 0.015) ** 2.1))
            star = 0.0036 * (0.68 * math.cos(8.0 * ang + 0.25) + 0.32 * math.cos(12.0 * ang + 0.50)) * SA.smoothstep(0.012, 0.028, r) * (1.0 - SA.smoothstep(0.072, 0.125, r))
            pull = -0.0058 * SA.smoothstep(0.012, 0.030, r) * math.exp(-((r / 0.082) ** 2.0)) * env
            sk_b.data[i].co = co + (inv3 @ Vector(((dx / max(1e-4, r)) * pull, (dy_need * tent + star) * env, (dz_v / max(1e-4, r)) * pull)))
            sk_r.data[i].co = co + (inv3 @ Vector((0.0, 0.0044 * math.sin(2.0 * math.pi * (r - 0.016) / 0.034) * SA.smoothstep(0.012, 0.026, r) * math.exp(-((r / 0.078) ** 2.0)) * env, 0.0)))
        _kf_sk(sk_b, [(1, 0.0), (960, 0.0), (1020, 0.16), (1070, 0.58), (1088, 0.84), (f_stp, 1.00), (1103, 0.94), (1109, 0.98), (1118, 0.96), (1212, 0.95), (drop_f, 0.52)])
        _kf_sk(sk_r, [(1, 0.0), (1087, 0.0), (1092, 0.36), (f_stp, 1.00), (1102, -0.68), (1107, 0.44), (1112, -0.22), (1118, 0.0), (tf, 0.0)])
        SA.set_fcurve_interp(p7.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); st["p7_bulge48mm"] = 1
    return st


def _apply_bullettime_and_shutter(scene: Any, C: Any) -> dict[str, Any]:
    """Animate rbw.time_scale (1.0->0.025->1.0) & adaptive shutter across Beat 1C/5 slow-mo feather bursts."""
    tf, b = int(C.TOTAL_FRAMES), C.BEATS
    rbw = SPHYS.setup_rigidbody_world(frame_start=1, frame_end=tf, substeps_per_frame=20, solver_iterations=20); rbw.use_split_impulse = True
    if rbw.collection is not None:
        for ob in rbw.collection.objects:
            if (rb := getattr(ob, "rigid_body", None)) is not None: rb.use_margin, rb.collision_margin = True, (0.0004 if rb.type == "ACTIVE" else 0.001)
    for fr, ts in ((1, 1.0), (292, 1.0), (298, 0.025), (320, 0.025), (328, 1.0), (1086, 1.0), (1094, 0.025), (1114, 0.025), (1122, 1.0), (tf, 1.0)): rbw.time_scale = float(ts); rbw.keyframe_insert("time_scale", frame=int(fr))
    SA.set_fcurve_interp(scene, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("rigidbody_world.time_scale",))
    keep = set(rbw.collection.objects) if rbw.collection else set()
    for o in list(keep):
        p = o.parent
        while p is not None: keep.add(p); p = p.parent
    saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep and not o.hide_viewport]
    saved_ss = [(m, m.show_viewport) for o in keep for m in getattr(o, "modifiers", ()) if m.type == "SUBSURF" and m.show_viewport]
    for o, _ in saved_hv: o.hide_viewport = True
    for m, _ in saved_ss: m.show_viewport = False
    try:
        try: bpy.ops.ptcache.free_bake_all()
        except Exception: pass
        SPHYS.bake_all_simulations(frame_start=1, frame_end=tf)
    finally:
        for m, sv in saved_ss: m.show_viewport = sv
        for o, hv in saved_hv: o.hide_viewport = hv
    _clear_fcurves(scene, ("render.motion_blur_shutter",))
    b1a, b2, b3, b4a, b4b = (b[k] for k in ("1A_GLOCK_MACRO", "2_REWIND_TRACK", "3_SEVEN_PILLOW_STACK", "4A_SHOT2_BULLET_CAM", "4B_XRAY_SNOWBALL"))
    sh_keys = ((1, 0.45), (12, 0.45), (22, 0.26), (b1a[1], 0.26), (b1a[1] + 1, 0.45), (292, 0.45), (298, 0.12), (320, 0.12), (328, 0.45), (b2[0] - 1, 0.45), (b2[0], 0.18), (b2[1], 0.18), (b3[0], 0.45), (b3[1], 0.45), (b4a[0], 0.45), (633, 0.45), (643, 0.26), (b4a[1], 0.26), (b4b[0], 0.08), (b4b[1], 0.08), (b4b[1] + 1, 0.45), (1086, 0.45), (1094, 0.12), (1114, 0.12), (1122, 0.45), (tf, 0.45))
    scene.render.use_motion_blur = True
    for fr, sh in sh_keys: scene.render.motion_blur_shutter = float(sh); scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("render.motion_blur_shutter",))
    SA.set_fcurve_interp(scene, "CONSTANT", frames=[b1a[1], b2[0] - 1, b2[1], b4a[1], b4b[1]], data_paths=("render.motion_blur_shutter",))
    return {"substeps": 20, "split_impulse": True, "bt_windows": [(296, 328), (1092, 1122)]}


def _upgrade_xray_ghost_slice(col: Any, C: Any) -> dict[str, Any]:
    """Beat 4B XRay_SlicePlane cleanly cuts exterior stack pillows behind x_back (-0.020) -> zero diagonal lens sliver."""
    tf, (b4b0, b4b1) = int(C.TOTAL_FRAMES), C.BEATS.get("4B_XRAY_SNOWBALL", (697, 936))
    cs, lens_root = (-1.0 if float(getattr(C, "XRAY_CAM_SIDE", 1)) < 0.0 else 1.0), bpy.data.objects.get("Hero_P12_XRayLensRoot")
    sp = bpy.data.objects.get("XRay_SlicePlane")
    if sp is None:
        sp = bpy.data.objects.new("XRay_SlicePlane", None); sp.empty_display_type, sp.empty_display_size, sp.hide_render, sp.hide_viewport = "SINGLE_ARROW", 0.05, True, True; col.objects.link(sp)
    sp.parent, sp.rotation_euler = lens_root, Euler((0.0, cs * 0.5 * math.pi, 0.0), "XYZ"); _clear_fcurves(sp, ("location",))
    for fr, xo in ((1, cs * 0.30), (b4b0 - 1, cs * 0.30), (b4b0, -cs * 0.020), (b4b1, -cs * 0.020), (min(tf, b4b1 + 1), cs * 0.30), (tf, cs * 0.30)): sp.location = Vector((xo, 0.0, 0.0)); sp.keyframe_insert("location", frame=int(fr))
    SA.set_fcurve_interp(sp, "CONSTANT", data_paths=("location",)); upgraded = 0
    for i in range(1, 8):
        for mnm in (f"Mat_P12_StackCotton_{i:02d}", f"Mat_P12_StackPiping_{i:02d}"):
            if (mat := bpy.data.materials.get(mnm)) is None or not mat.node_tree: continue
            nt = mat.node_tree
            if nt.nodes.get("V5_GhostSlicePlane") is not None: continue
            v_x, out = nt.nodes.get("XRayCut"), next((nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL"), None)
            if v_x is None or out is None or not out.inputs["Surface"].is_linked: continue
            old_mx = out.inputs["Surface"].links[0].from_node
            if old_mx.type != "MIX_SHADER" or not old_mx.inputs[1].is_linked: continue
            solid_surf = old_mx.inputs[1].links[0].from_socket
            tc, sep, geom, lp, tr = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeNewGeometry", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent"))
            tc.name, tc.object = "V5_GhostSlicePlane", sp; nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
            cut_m = _math(nt, "MAXIMUM", _mr(nt, sep.outputs["Z"], -0.002, 0.002, 0.0, 1.0, smooth=True), _math(nt, "MAXIMUM", geom.outputs["Backfacing"], lp.outputs["Is Shadow Ray"], True), True)
            mx_out = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(_math(nt, "MULTIPLY", v_x.outputs[0], cut_m, True), mx_out.inputs["Fac"])
            nt.links.new(solid_surf, mx_out.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_out.inputs[2]); nt.links.new(mx_out.outputs["Shader"], out.inputs["Surface"]); upgraded += 1
    return {"slice_plane": sp.name, "materials_sliced": upgraded}


def apply_p12_v5_ballistics(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Master V5 R2 ballistics pass: taupe X-ray/snowball/2K facade, plush weave, Mach, P7 1.135m bulge, BT & clean slice."""
    return {
        "xray_cotton": _upgrade_xray_cotton_backlit(col, C),
        "pillows_feathers": _upgrade_pillows_and_feathers(),
        "mach_refraction": _upgrade_mach_cone_refraction(C),
        "impact_morphs": _add_3stage_impact_morphs(scene, C),
        "bullet_time": _apply_bullettime_and_shutter(scene, C),
        "ghost_slice": _upgrade_xray_ghost_slice(col, C),
    }
