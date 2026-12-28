"""p15_v5_shaders.py — S3-15 V5 Shaders: UV Scoreboards, Pearl Urethane Ball, Oiled-Maple Lane, Scuffed Pins & Porous Core (<= 240L)."""
from __future__ import annotations
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]

import p15_v4_shaders as V4SH, p15_v4_upgrade as V4UP, studio_animation as SA  # type: ignore[import-not-found]

_EP_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _EP_ROOT.parents[1]


def cl(nt: Any, sock: Any) -> None:
    for lk in list(sock.links): nt.links.remove(lk)


def mm(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (nt.links.new(v, nd.inputs[i]) if hasattr(v, "node") else setattr(nd.inputs[i], "default_value", float(v)))
    return nd.outputs["Value"]


def mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp, nd.interpolation_type = True, ("SMOOTHSTEP" if smooth else "LINEAR")
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = float(f0), float(f1)
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]


def mc(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor, nd.clamp_result = "RGBA", blend, True, True
    for i, v in ((0, fac), (6, a), (7, b)):
        (nt.links.new(v, nd.inputs[i]) if hasattr(v, "node") else setattr(nd.inputs[i], "default_value", v))
    return nd.outputs[2]


def set_in(nd: Any, **kw: Any) -> None:
    for k, v in kw.items():
        if k in nd.inputs and not nd.inputs[k].is_linked: nd.inputs[k].default_value = v


def splice_ao(nt: Any, bs: Any, tag: str, dist: float, lo: float, only_local: bool = True) -> None:
    """Multiply local/world AO directly into Base Color (strictly ao.outputs['AO'], NEVER ao.Color)."""
    if nt.nodes.get(tag) is not None: return
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.name, ao.samples, ao.only_local = tag, 8, only_local
    ao.inputs["Distance"].default_value = float(dist)
    bc = bs.inputs["Base Color"]; src = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value)
    cl(nt, bc); nt.links.new(mc(nt, 1.0, src, mr(nt, ao.outputs["AO"], 0.0, 1.0, lo, 1.0, False), "MULTIPLY"), bc)


def _make_scoreboard_glass_mat(
    name: str, img: Any, em_keys: tuple[tuple[int, float], ...], const_fs: tuple[int, ...] = (),
    img_pre: Any = None, switch_f: int | None = None, tf: int = 1440,
) -> Any:
    """V5 AR smudge-glass bowling scoreboard with optional pre-shot 7-10 SPLIT -> SPARE! live switch at f1305."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, tex, cd, wx, wy, ns = (
        n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexImage", "ShaderNodeCameraData", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise")
    )
    tex.image, tex.extension = img, "CLIP"
    wx.wave_type = wy.wave_type = "BANDS"; wx.bands_direction, wy.bands_direction = "X", "Y"
    wx.inputs["Scale"].default_value, wy.inputs["Scale"].default_value = 210.0, 210.0
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 14.0, 5.0, 0.58
    for dst in (tex, wx, wy, ns): nt.links.new(tc.outputs["UV"], dst.inputs["Vector"])
    src_col = tex.outputs["Color"]
    if img_pre is not None and switch_f is not None:
        tex_p, val_s = n("ShaderNodeTexImage"), n("ShaderNodeValue")
        tex_p.image, tex_p.extension = img_pre, "CLIP"; nt.links.new(tc.outputs["UV"], tex_p.inputs["Vector"])
        for fr, vv in ((1, 0.0), (int(switch_f) - 1, 0.0), (int(switch_f), 1.0), (int(tf), 1.0)):
            val_s.outputs[0].default_value = vv; val_s.outputs[0].keyframe_insert("default_value", frame=fr)
        src_col = mc(nt, val_s.outputs[0], tex_p.outputs["Color"], tex.outputs["Color"])
    pix_vis = mr(nt, cd.outputs["View Z Depth"], 0.65, 2.80, 0.14, 0.0)
    pix_grid = mm(nt, "MULTIPLY", mr(nt, wx.outputs["Fac"], 0.15, 0.85, 0.78, 1.0), mr(nt, wy.outputs["Fac"], 0.15, 0.85, 0.78, 1.0), True)
    disp = mc(nt, pix_vis, src_col, mc(nt, 1.0, src_col, pix_grid, "MULTIPLY"))
    nt.links.new(mc(nt, 1.0, disp, (0.28, 0.28, 0.28, 1.0), "MULTIPLY"), bs.inputs["Base Color"])
    nt.links.new(mr(nt, ns.outputs["Fac"], 0.22, 0.78, 0.24, 0.36), bs.inputs["Roughness"])
    set_in(bs, Metallic=0.0, **{"Specular IOR Level": 0.44, "Coat Weight": 0.68, "Coat IOR": 1.52})
    if "Coat Roughness" in bs.inputs: nt.links.new(mr(nt, ns.outputs["Fac"], 0.25, 0.78, 0.04, 0.15), bs.inputs["Coat Roughness"])
    if "Emission Color" in bs.inputs: nt.links.new(disp, bs.inputs["Emission Color"])
    if "Emission Strength" in bs.inputs and em_keys:
        es = bs.inputs["Emission Strength"]
        for fr, val in em_keys: es.default_value = float(val); es.keyframe_insert("default_value", frame=int(fr))
        SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
        if const_fs: SA.set_fcurve_interp(nt, "CONSTANT", frames=const_fs)
    if img_pre is not None and switch_f is not None:
        SA.set_fcurve_interp(nt, "CONSTANT", frames=(1, int(switch_f) - 1, int(switch_f)))
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return mat


def _load_sb_img(fname: str) -> Any | None:
    cands = (
        _EP_ROOT / "assets" / fname, _REPO_ROOT / "assets/v4_decals" / fname,
        Path("/opt/newton_repo/episodes/can-bowling-ball-stop-bullet/assets") / fname,
        Path("/opt/newton_repo/assets/v4_decals") / fname,
    )
    png = next((p for p in cands if p.is_file()), None)
    if png is None: return None
    img = bpy.data.images.load(str(png), check_existing=True); img.colorspace_settings.name = "sRGB"
    try: img.pack()
    except Exception: pass
    return img


def upgrade_scoreboards_v5(C: Any) -> dict[str, int]:
    """Show live '7-10 SPLIT' cleanly during f1..1304 -> '7-10 SPLIT -> SPARE!' at f1305 on hero & overhead ScoreMons."""
    img_spare = _load_sb_img("v4_alley_scoreboard.png")
    if img_spare is None: return {"overhead_uv": 0}
    img_split = _load_sb_img("v5_alley_scoreboard_split.png") or img_spare
    tf, f_on, f_hit, f_sp = int(C.TOTAL_FRAMES), int(V4SH.SCOREBOARD_ON_F), int(C.EV["pins_hit"]), int(C.EV["spare_glow"])
    m_over = _make_scoreboard_glass_mat("Mat_V5_OverheadScoreboard", img_spare, ((1, 1.85), (f_on - 1, 1.85), (f_on, 2.85), (f_hit, 3.15), (f_sp, 3.30), (tf, 2.95)), img_pre=img_split, switch_f=f_on, tf=tf)
    m_hero = _make_scoreboard_glass_mat("Mat_V5_HeroScoreboard", img_spare, ((1, 0.0), (f_on - 1, 0.0), (f_on, 3.25), (f_hit, 3.60), (f_sp, 3.85), (tf, 3.35)), const_fs=(1, f_on - 1))
    m_split = _make_scoreboard_glass_mat("Mat_V5_HeroScoreboard_Split", img_split, ((1, 2.25), (f_on - 1, 2.25), (f_on, 0.0), (tf, 0.0)), const_fs=(1, f_on - 1, f_on))
    uv_cnt = 0
    for i in range(4):
        for rm_nm in (f"V4_SideMon_{i}_Standby", f"V4_SideMon_{i}"):
            if (old := bpy.data.objects.get(rm_nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        if (hdr := bpy.data.objects.get(f"Env_P15_ScoreMon{i}_Header")) is not None: V4UP._hide_perm(hdr)
        if (scr := bpy.data.objects.get(f"Env_P15_ScoreMon{i}_Screen")) is None or scr.type != "MESH": continue
        scr.animation_data_clear(); scr.hide_render = scr.hide_viewport = False; scr.visible_glossy = False
        me = scr.data; uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
        xs, zs = [v.co.x for v in me.vertices], [v.co.z for v in me.vertices]
        x0, dx, z0, dz = min(xs), max(1e-5, max(xs) - min(xs)), min(zs), max(1e-5, max(zs) - min(zs))
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co; uvl.data[li].uv = ((co.x - x0) / dx, (co.z - z0) / dz)
        if len(me.materials): me.materials[0] = m_over
        else: me.materials.append(m_over)
        me.update(); uv_cnt += 1
    for nm_ob, mat_sb in (("V4_HeroScoreboard_Screen", m_hero), ("V4_HeroScoreboard_Standby", m_split)):
        if (hs := bpy.data.objects.get(nm_ob)) is not None and hs.data:
            if len(hs.data.materials): hs.data.materials[0] = mat_sb
            else: hs.data.materials.append(mat_sb)
    return {"overhead_uv": uv_cnt, "split_live": 1}


def build_pearl_urethane_mat(mat: Any, ref_obj: Any = None, with_ao: bool = False) -> None:
    """Fix banned M=0.34 -> M=0.0 pearl urethane: marble swirl + SSS=0.22 + ThinFilm=420nm + lane micro-scuff roughness breakup."""
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, nw, vs, va, ns, lw, mf, rmp, mp_s, ns_s, ns_f, bmp, bev = (
        n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeLayerWeight", "ShaderNodeMix", "ShaderNodeValToRGB", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeBevel")
    )
    if ref_obj is not None: tc.object = ref_obj
    vec = tc.outputs["Object"]
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value, nw.inputs["Distortion"].default_value = 3.2, 6.0, 1.9
    vs.operation, vs.inputs["Scale"].default_value, va.operation = "SCALE", 0.24, "ADD"
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = 5.2, 9.0, 0.56, 3.1
    lw.inputs["Blend"].default_value, mf.data_type, mf.clamp_factor, mf.inputs[0].default_value = 0.24, "FLOAT", True, 0.20
    cr = rmp.color_ramp; cr.elements[0].position, cr.elements[0].color = 0.18, (0.004, 0.012, 0.068, 1.0); cr.elements[1].position, cr.elements[1].color = 0.42, (0.012, 0.075, 0.340, 1.0)
    cr.elements.new(0.60).color, cr.elements.new(0.76).color, cr.elements.new(0.90).color = (0.010, 0.230, 0.215, 1.0), (0.145, 0.025, 0.310, 1.0), (0.280, 0.520, 0.680, 1.0)
    mp_s.inputs["Scale"].default_value = (1.6, 26.0, 26.0)
    ns_s.inputs["Scale"].default_value, ns_s.inputs["Detail"].default_value, ns_s.inputs["Roughness"].default_value = 46.0, 9.0, 0.68
    ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, ns_f.inputs["Roughness"].default_value = 120.0, 6.0, 0.64
    bev.samples, bev.inputs["Radius"].default_value = 4, 0.0006
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.036, 0.00022
    for a, b in (
        (vec, nw.inputs["Vector"]), (nw.outputs["Color"], vs.inputs[0]), (vec, va.inputs[0]), (vs.outputs["Vector"], va.inputs[1]),
        (va.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], mf.inputs[2]), (lw.outputs["Facing"], mf.inputs[3]),
        (mf.outputs[0], rmp.inputs["Fac"]), (vec, mp_s.inputs["Vector"]), (mp_s.outputs["Vector"], ns_s.inputs["Vector"]),
        (vec, ns_f.inputs["Vector"]), (mm(nt, "ADD", mm(nt, "MULTIPLY", ns_s.outputs["Fac"], 0.65), mm(nt, "MULTIPLY", ns_f.outputs["Fac"], 0.35), True), bmp.inputs["Height"]),
        (bev.outputs["Normal"], bmp.inputs["Normal"]), (bmp.outputs["Normal"], bs.inputs["Normal"]),
        (mr(nt, ns_s.outputs["Fac"], 0.24, 0.78, 0.055, 0.155), bs.inputs["Roughness"]),
        (rmp.outputs["Color"], bs.inputs["Base Color"]), (bs.outputs["BSDF"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    if with_ao: splice_ao(nt, bs, "V5_CovAO", 0.020, 0.58, only_local=True)
    if hasattr(bs, "subsurface_method"): bs.subsurface_method = "RANDOM_WALK"
    set_in(bs, Metallic=0.0, **{"Specular IOR Level": 0.62, "IOR": 1.54, "Subsurface Weight": 0.22, "Subsurface Scale": 0.0045, "Subsurface Radius": (0.35, 0.65, 1.0), "Thin Film Thickness": 420.0, "Thin Film IOR": 1.54, "Coat Weight": 1.0, "Coat Roughness": 0.025, "Coat IOR": 1.56})
    if "Coat Roughness" in bs.inputs: nt.links.new(mr(nt, ns_s.outputs["Fac"], 0.48, 0.84, 0.025, 0.095), bs.inputs["Coat Roughness"])


def upgrade_ball_lane_pins_and_core(env: dict[str, Any], xray: dict[str, Any], C: Any) -> dict[str, int]:
    """Pearl urethane coverstock, Y-axis oiled-maple lane gradient, scuffed pins, porous resin/graphite core & f1305/1307 chips."""
    _ = C
    st = {"cover": 0, "lane": 0, "pins": 0, "core": 0, "chips_synced": 0}
    env_root, ball_root = env.get("env_root"), xray.get("ball_root")
    if (m_cov := bpy.data.materials.get("Mat_P15_Coverstock")) is not None: build_pearl_urethane_mat(m_cov, None, False); st["cover"] += 1
    if (m_xcov := bpy.data.materials.get("Mat_P15_XRay_Coverstock")) is not None: build_pearl_urethane_mat(m_xcov, ball_root, True); st["cover"] += 1
    for m in bpy.data.materials:
        if m.name.startswith("Mat_V4_HouseBall_") and m.use_nodes and (bs := next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
            if hasattr(bs, "subsurface_method"): bs.subsurface_method = "RANDOM_WALK"
            set_in(bs, Metallic=0.0, Roughness=0.075, **{"Subsurface Weight": 0.18, "Subsurface Scale": 0.004, "Thin Film Thickness": 410.0, "Thin Film IOR": 1.54, "Coat Weight": 1.0, "Coat Roughness": 0.030, "Coat IOR": 1.56})
            st["cover"] += 1
    if (m_ln := bpy.data.materials.get("Mat_P15_OiledMapleLane")) is not None and m_ln.use_nodes and (bs := next((x for x in m_ln.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
        nt = m_ln.node_tree; tc, sep, ns_o = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeTexNoise")
        tc.object, ns_o.inputs["Scale"].default_value, ns_o.inputs["Detail"].default_value = env_root, 6.5, 5.0
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns_o.inputs["Vector"])
        r_y = mr(nt, sep.outputs["Y"], 3.8, 7.2, 0.12, 0.26)
        r_fin = mr(nt, mm(nt, "ADD", r_y, mr(nt, ns_o.outputs["Fac"], 0.25, 0.78, -0.022, 0.028)), 0.10, 0.30, 0.10, 0.30, False)
        cl(nt, bs.inputs["Roughness"]); nt.links.new(r_fin, bs.inputs["Roughness"])
        if "Coat Roughness" in bs.inputs: cl(nt, bs.inputs["Coat Roughness"]); nt.links.new(mr(nt, sep.outputs["Y"], 3.8, 7.2, 0.032, 0.115), bs.inputs["Coat Roughness"])
        splice_ao(nt, bs, "V5_LaneAO", 0.24, 0.76, only_local=False); st["lane"] = 1
    for mnm in ("Mat_P15_PinWhite", "Mat_P15_PinRed"):
        if (m_p := bpy.data.materials.get(mnm)) is None or not m_p.use_nodes: continue
        nt = m_p.node_tree
        if (bs := next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)) is None: continue
        tc, sep, ns_sc, bmp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeBump"))
        ns_sc.inputs["Scale"].default_value, ns_sc.inputs["Detail"].default_value, ns_sc.inputs["Roughness"].default_value = 95.0, 8.0, 0.68
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.085, 0.00025
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns_sc.inputs["Vector"])
        belly = mm(nt, "MULTIPLY", mr(nt, sep.outputs["Z"], -0.14, -0.06, 0.0, 1.0), mr(nt, sep.outputs["Z"], 0.02, 0.12, 1.0, 0.0), True)
        scuff = mm(nt, "MULTIPLY", belly, mr(nt, ns_sc.outputs["Fac"], 0.42, 0.78, 0.0, 1.0), True)
        cl(nt, bs.inputs["Roughness"]); nt.links.new(mr(nt, scuff, 0.0, 1.0, 0.14, 0.34), bs.inputs["Roughness"])
        set_in(bs, Metallic=0.0, **{"Coat Weight": 0.85, "Coat IOR": 1.54, "Diffuse Roughness": 0.35})
        if "Coat Roughness" in bs.inputs: cl(nt, bs.inputs["Coat Roughness"]); nt.links.new(mr(nt, scuff, 0.0, 1.0, 0.035, 0.18), bs.inputs["Coat Roughness"])
        nt.links.new(scuff, bmp.inputs["Height"])
        if bs.inputs["Normal"].is_linked: prev = bs.inputs["Normal"].links[0].from_socket; cl(nt, bs.inputs["Normal"]); nt.links.new(prev, bmp.inputs["Normal"])
        nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"]); st["pins"] += 1
    for mnm, is_wt, is_sh in (("Mat_P15_FillerLayer", False, False), ("Mat_P15_WeightCore", True, False), ("Mat_V4_ShardResinInner", False, True)):
        if (m_c := bpy.data.materials.get(mnm)) is not None:
            _rebuild_split_core_mat(m_c, is_wt=is_wt, is_shard=is_sh); st["core"] += 1
    for mnm, is_wt in (("Mat_P15_XRay_ResinCore", False), ("Mat_P15_XRay_WeightBlock", True)):
        if (m_c := bpy.data.materials.get(mnm)) is None or not m_c.use_nodes: continue
        nt = m_c.node_tree
        if (bs := next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)) is None: continue
        cl(nt, bs.inputs["Metallic"]); bs.inputs["Metallic"].default_value = 0.0
        set_in(bs, **{"Diffuse Roughness": 0.74 if is_wt else 0.84, "Coat Weight": 0.0, "Specular IOR Level": 0.24 if is_wt else 0.18})
        if nt.nodes.get("V5_PorousVor") is None:
            tc, vor, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeBump")
            if ball_root is not None: tc.object = ball_root
            vor.name, vor.feature, vor.inputs["Scale"].default_value = "V5_PorousVor", "F1", 320.0 if is_wt else 260.0
            bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = (0.48, 0.0008) if is_wt else (0.58, 0.0012)
            nt.links.new(tc.outputs["Object"], vor.inputs["Vector"]); nt.links.new(vor.outputs["Distance"], bmp.inputs["Height"])
            if bs.inputs["Normal"].is_linked: prev = bs.inputs["Normal"].links[0].from_socket; cl(nt, bs.inputs["Normal"]); nt.links.new(prev, bmp.inputs["Normal"])
            nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
        st["core"] += 1
    if (m_cr := bpy.data.materials.get("Mat_P15_XRay_UrethaneCraterRim")) is not None and m_cr.use_nodes and (bs := next((x for x in m_cr.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
        bs.inputs["Metallic"].default_value = 0.0
    if (m_md := bpy.data.materials.get("Mat_P15_MapleDust")) is not None and m_md.use_nodes and (bs := next((x for x in m_md.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
        set_in(bs, **{"Diffuse Roughness": 0.74, "Roughness": 0.74})
    for ob in bpy.data.objects:
        if ob.name.startswith("P15_PinBurst_") and getattr(ob, "animation_data", None) and ob.animation_data.action:
            shift = -1.0 if ob.name.startswith("P15_PinBurst_0_") else 1.0
            for fc in SA.iter_action_fcurves(ob.animation_data.action, getattr(ob.animation_data, "action_slot", None)):
                for kp in fc.keyframe_points:
                    if 1300.0 <= kp.co.x <= 1360.0: kp.co.x += shift; kp.handle_left.x += shift; kp.handle_right.x += shift
                fc.update()
            st["chips_synced"] += 1
    return st


def _rebuild_split_core_mat(mat: Any, is_wt: bool = False, is_shard: bool = False) -> None:
    """Deep charcoal-slate filler (0.018..0.038) & dark iron-graphite core (0.008..0.016) + 0.90 rock-fracture & radial shatter."""
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, ns_c, vor, ns_f, bmp_m, bmp_f = (
        n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeBump")
    )
    ov = tc.outputs["Object"]
    ns_c.inputs["Scale"].default_value, ns_c.inputs["Detail"].default_value, ns_c.inputs["Roughness"].default_value, ns_c.inputs["Distortion"].default_value = (24.0 if is_wt else 19.0), 12.0, 0.78, 0.54
    vor.feature, vor.inputs["Scale"].default_value = "F1", (68.0 if is_wt else (46.0 if is_shard else 54.0))
    ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, ns_f.inputs["Roughness"].default_value = (200.0 if is_wt else 155.0), 10.0, 0.82
    for dst in (ns_c, vor, ns_f): nt.links.new(ov, dst.inputs["Vector"])
    c_lo, c_hi, c_fl = ((0.007, 0.008, 0.010, 1.0), (0.014, 0.015, 0.018, 1.0), (0.024, 0.026, 0.032, 1.0)) if is_wt else ((0.0055, 0.0065, 0.0085, 1.0), (0.0095, 0.0110, 0.0138, 1.0), (0.0105, 0.0120, 0.0140, 1.0))
    f_pat = mm(nt, "ADD", mm(nt, "MULTIPLY", ns_c.outputs["Fac"], 0.54), mm(nt, "MULTIPLY", vor.outputs["Distance"], 0.46), True)
    col = mc(nt, mr(nt, ns_f.outputs["Fac"], 0.62, 0.86, 0.0, 0.30 if is_wt else 0.18), mc(nt, f_pat, c_lo, c_hi), c_fl)
    rgh = mr(nt, ns_f.outputs["Fac"], 0.22, 0.78, 0.80 if is_wt else 0.91, 0.88 if is_wt else 0.95)
    crack_m = None
    if not is_shard:
        sep, cmb, vor_r = n("ShaderNodeSeparateXYZ"), n("ShaderNodeCombineXYZ"), n("ShaderNodeTexVoronoi")
        nt.links.new(ov, sep.inputs["Vector"]); vor_r.feature, vor_r.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 2.8
        ang_w = mm(nt, "ADD", mm(nt, "MULTIPLY", mm(nt, "ARCTAN2", sep.outputs["Z"], sep.outputs["Y"]), 1.85), mm(nt, "MULTIPLY", ns_c.outputs["Fac"], 0.95))
        rad_w = mm(nt, "SQRT", mm(nt, "ADD", mm(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]), mm(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
        nt.links.new(ang_w, cmb.inputs["X"]); nt.links.new(mm(nt, "MULTIPLY", rad_w, 4.5), cmb.inputs["Y"]); nt.links.new(cmb.outputs["Vector"], vor_r.inputs["Vector"])
        rad_cr = mm(nt, "MULTIPLY", mr(nt, vor_r.outputs["Distance"], 0.015, 0.115, 1.0, 0.0), mr(nt, rad_w, 0.008, 0.025, 0.35, 1.0), True)
        bore_sc = mm(nt, "MULTIPLY", mr(nt, mm(nt, "ABSOLUTE", sep.outputs["Z"]), 0.004, 0.024, 1.0, 0.0), mr(nt, ns_c.outputs["Fac"], 0.24, 0.76, 0.55, 1.0), True)
        crack_m = mm(nt, "MAXIMUM", rad_cr, mm(nt, "MULTIPLY", bore_sc, 0.85, True), True)
        col = mc(nt, mm(nt, "MULTIPLY", crack_m, 0.82, True), col, (0.003, 0.003, 0.004, 1.0))
        rgh = mm(nt, "MAXIMUM", rgh, mm(nt, "MULTIPLY", crack_m, 0.96, True), True)
    nt.links.new(col, bs.inputs["Base Color"]); nt.links.new(rgh, bs.inputs["Roughness"])
    splice_ao(nt, bs, "V5_SplitCoreAO", 0.032, 0.26 if is_wt else 0.32, only_local=True)
    h_base = mm(nt, "ADD", mm(nt, "ADD", mm(nt, "MULTIPLY", ns_c.outputs["Fac"], 0.44), mm(nt, "MULTIPLY", vor.outputs["Distance"], 0.40)), mm(nt, "MULTIPLY", ns_f.outputs["Fac"], 0.16), True)
    h_rock = mm(nt, "SUBTRACT", h_base, mm(nt, "MULTIPLY", crack_m, 0.48, True), True) if crack_m is not None else h_base
    bmp_m.inputs["Strength"].default_value, bmp_m.inputs["Distance"].default_value = (0.90 if not is_shard else 0.78), (0.012 if not is_shard else 0.007)
    bmp_f.inputs["Strength"].default_value, bmp_f.inputs["Distance"].default_value = (0.46 if is_wt else 0.38), 0.0020
    nt.links.new(h_rock, bmp_m.inputs["Height"]); nt.links.new(ns_f.outputs["Fac"], bmp_f.inputs["Height"])
    nt.links.new(bmp_m.outputs["Normal"], bmp_f.inputs["Normal"]); nt.links.new(bmp_f.outputs["Normal"], bs.inputs["Normal"])
    if is_wt:
        nt.links.new(mr(nt, ns_f.outputs["Fac"], 0.64, 0.78, 0.0, 0.90), bs.inputs["Metallic"])  # ~25% iron-graphite flecks (S3-safe)
        set_in(bs, **{"Diffuse Roughness": 0.84, "Specular IOR Level": 0.34, "Coat Weight": 0.0})
    else:
        set_in(bs, Metallic=0.0, **{"Diffuse Roughness": 0.94, "Specular IOR Level": 0.05, "Coat Weight": 0.0})
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])

