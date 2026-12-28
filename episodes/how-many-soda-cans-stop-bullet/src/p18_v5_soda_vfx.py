"""p18_v5_soda_vfx.py — S3-18 V5 Hero Soda Cans (2K Metallic/Coat + Runnels + 2-Tier Dew), Beer-Lambert Cola & 8-Seg Tendrils (<=345L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ROOT, _REPO_ROOT = _EP_SRC.parent, _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA, studio_v5_hard_surface as V5HS  # noqa: E402


def _resolve_decal(fn: str) -> Path:
    for p in (_REPO_ROOT / "assets" / "v4_decals" / fn, _EP_ROOT / "assets" / fn, Path("/opt/newton_repo/assets/v4_decals") / fn):
        if p.is_file(): return p
    return _REPO_ROOT / "assets" / "v4_decals" / fn


def _load_img(fp: Path, name: str, cs: str = "Non-Color") -> Any | None:
    if not fp.is_file(): return None
    im = bpy.data.images.load(str(fp), check_existing=True)
    im.name, im.colorspace_settings.name = name, cs
    try: im.pack()
    except Exception: pass
    return im


def _cl(nt: Any, sock: Any) -> None:
    if sock is not None:
        for lk in list(sock.links): nt.links.remove(lk)


def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = float(f0), float(f1)
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]


def _mm(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in ((0, a), (1, b)):
        if v is not None:
            if hasattr(v, "node"): nt.links.new(v, nd.inputs[i])
            else: nd.inputs[i].default_value = float(v)
    return nd.outputs["Value"]


def _mix_f(nt: Any, fac: Any, a: Any, b: Any) -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor, nd.clamp_result = "FLOAT", True, True
    if hasattr(fac, "node"): nt.links.new(fac, nd.inputs[0])
    else: nd.inputs[0].default_value = float(fac)
    for i, v in ((2, a), (3, b)):
        if hasattr(v, "node"): nt.links.new(v, nd.inputs[i])
        else: nd.inputs[i].default_value = float(v)
    return nd.outputs[0]


def _mix_sh(nt: Any, fac: Any, s1: Any, s2: Any) -> Any:
    nd = nt.nodes.new("ShaderNodeMixShader")
    if hasattr(fac, "node"): nt.links.new(fac, nd.inputs["Fac"])
    else: nd.inputs["Fac"].default_value = float(fac)
    nt.links.new(s1, nd.inputs[1]); nt.links.new(s2, nd.inputs[2]); return nd.outputs["Shader"]


def _upgrade_can_lacquer_mat(mat: Any, im_met: Any, im_coat: Any) -> bool:
    """Wire 2K metallic/coat maps (dielectric Nutrition/barcode M=0, candy-red M=0.92, Coat=0.88) + glossy vertical runnels."""
    if not (mat and mat.use_nodes and mat.node_tree): return False
    nt = mat.node_tree
    bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bs is None: return False
    n = nt.nodes.new
    for nd in [x for x in list(nt.nodes) if x.name.startswith("V5_Can_")]: nt.nodes.remove(nd)
    tc = next((x for x in nt.nodes if x.type == "TEX_COORD" and x.object is None), None) or n("ShaderNodeTexCoord")
    uv_s, obj_s = tc.outputs["UV"], tc.outputs["Object"]
    if im_met is not None:
        tm = n("ShaderNodeTexImage"); tm.name, tm.image, tm.interpolation = "V5_Can_MetTex", im_met, "Cubic"
        nt.links.new(uv_s, tm.inputs["Vector"]); _cl(nt, bs.inputs["Metallic"])
        nt.links.new(_mr(nt, tm.outputs["Color"], 0.0, 1.0, 0.0, 0.92, False), bs.inputs["Metallic"])
    # Glossy vertical condensation runnel trails (R 0.30 -> 0.06) layered over 2K coat lacquer mask (0.0..0.88)
    mp_r, ns_r, ns_w = n("ShaderNodeMapping"), n("ShaderNodeTexNoise"), n("ShaderNodeTexNoise")
    mp_r.name, ns_r.name, ns_w.name = "V5_Can_RunMap", "V5_Can_RunNoise", "V5_Can_RunWarp"
    mp_r.inputs["Scale"].default_value = (15.0, 15.0, 1.35)
    ns_r.inputs["Scale"].default_value, ns_r.inputs["Detail"].default_value, ns_r.inputs["Roughness"].default_value = 4.2, 5.5, 0.56
    ns_w.inputs["Scale"].default_value, ns_w.inputs["Detail"].default_value = 32.0, 4.0
    nt.links.new(obj_s, mp_r.inputs["Vector"]); nt.links.new(mp_r.outputs["Vector"], ns_r.inputs["Vector"]); nt.links.new(obj_s, ns_w.inputs["Vector"])
    runnel = _mm(nt, "MULTIPLY", _mr(nt, ns_r.outputs["Fac"], 0.54, 0.68, 0.0, 1.0), _mr(nt, ns_w.outputs["Fac"], 0.22, 0.78, 0.45, 1.0), clamp=True)
    _cl(nt, bs.inputs["Roughness"])
    nt.links.new(_mix_f(nt, runnel, _mr(nt, ns_w.outputs["Fac"], 0.20, 0.80, 0.26, 0.32), 0.06), bs.inputs["Roughness"])
    if "Coat Weight" in bs.inputs:
        _cl(nt, bs.inputs["Coat Weight"])
        if im_coat is not None:
            tct = n("ShaderNodeTexImage"); tct.name, tct.image, tct.interpolation = "V5_Can_CoatTex", im_coat, "Cubic"
            nt.links.new(uv_s, tct.inputs["Vector"])
            base_c = _mr(nt, tct.outputs["Color"], 0.0, 1.0, 0.0, 0.88, False)
            nt.links.new(_mm(nt, "MAXIMUM", base_c, _mm(nt, "MULTIPLY", runnel, 0.96, True), True), bs.inputs["Coat Weight"])
        else:
            nt.links.new(_mix_f(nt, runnel, 0.88, 0.96), bs.inputs["Coat Weight"])
    if "Coat Roughness" in bs.inputs:
        _cl(nt, bs.inputs["Coat Roughness"]); nt.links.new(_mix_f(nt, runnel, 0.085, 0.014), bs.inputs["Coat Roughness"])
    if "Coat IOR" in bs.inputs: bs.inputs["Coat IOR"].default_value = 1.333
    if "Tangent" in bs.inputs:
        _cl(nt, bs.inputs["Tangent"]); tan = n("ShaderNodeTangent"); tan.name, tan.direction_type, tan.axis = "V5_Can_TanZ", "RADIAL", "Z"
        nt.links.new(tan.outputs["Tangent"], bs.inputs["Tangent"])
    for k, v in (("Anisotropic", 0.48), ("Specular IOR Level", 0.54), ("Specular Tint", (0.98, 0.92, 0.90, 1.0))):
        if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
    bmp = n("ShaderNodeBump"); bmp.name, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "V5_Can_RunBmp", 0.16, 0.00024
    nt.links.new(runnel, bmp.inputs["Height"])
    if bs.inputs["Normal"].is_linked:
        prev_n = bs.inputs["Normal"].links[0].from_socket; nt.links.remove(bs.inputs["Normal"].links[0]); nt.links.new(prev_n, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    return True


def upgrade_hero_soda_cans_and_dew(col: Any, soda: dict[str, Any], held_can: Any, C: Any, tf: int) -> dict[str, Any]:
    """Wire 2K metallic/coat maps + vertical runnels + Gabor radial aluminum chimes + 2-tier 0.9-1.8mm dew on Can #12."""
    im_met = _load_img(_resolve_decal("v5_goyal_cola_metallic_2k.png"), "V5_GoyalCola_Metallic_2K", "Non-Color")
    im_coat = _load_img(_resolve_decal("v5_goyal_cola_coat_2k.png"), "V5_GoyalCola_Coat_2K", "Non-Color")
    lac_cnt, alu_cnt = 0, 0
    for mat in list(bpy.data.materials):
        if not (mat and mat.use_nodes and mat.node_tree): continue
        nm = mat.name
        if "Can_Body_Lacquer" in nm or "Can12_Held_Lacquer" in nm:
            if _upgrade_can_lacquer_mat(mat, im_met, im_coat): lac_cnt += 1
        elif "Can_Raw_Aluminum" in nm or nm in ("Mat_P18_Can11_SilverAlum", "Mat_P18_XRay_Silver"):
            r_rng = (0.12, 0.23) if "Raw_Aluminum" in nm else (0.18, 0.30)
            f0_ov = None if "Raw_Aluminum" in nm else (0.58, 0.54, 0.49)
            V5HS.upgrade_metal_pbr_v5(mat, "aluminum_6061", "RADIAL", "Z", bevel_r=0.00035, oil_coat=0.04, r_range=r_rng, aniso=0.58, gabor_scale=175.0, f0_override=f0_ov)
            alu_cnt += 1
        elif nm in ("Mat_P18_Can11_RedAlum", "Mat_P18_XRay_Red"):
            V5HS.upgrade_metal_pbr_v5(mat, "aluminum_6061", "RADIAL", "Z", bevel_r=0.0004, oil_coat=0.0, r_range=(0.16, 0.26), aniso=0.50, f0_override=(0.56, 0.014, 0.012), f82_override=(0.94, 0.52, 0.46))
            if (bs := next((x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
                bs.inputs["Metallic"].default_value = 0.92
                if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value = 0.88
            alu_cnt += 1
        elif "Can_Dark_Interior" in nm or nm in ("Mat_P18_Can11_InnerDarkAlum", "Mat_P18_XRay_InnerDarkAlum"):
            V5HS.upgrade_metal_pbr_v5(mat, "aluminum_6061", "RADIAL", "Z", bevel_r=0.0004, oil_coat=0.0, r_range=(0.30, 0.44), aniso=0.38, f0_override=(0.14, 0.11, 0.085), f82_override=(0.45, 0.40, 0.36))
            alu_cnt += 1
        elif nm == "Mat_P18_XRay_TitaniumBezel":
            V5HS.upgrade_metal_pbr_v5(mat, "steel", "RADIAL", "X", bevel_r=0.0005, oil_coat=0.06, r_range=(0.16, 0.26), aniso=0.55, f0_override=(0.24, 0.26, 0.30))
            alu_cnt += 1
        elif nm == "Mat_P18_XRay_Seam" and (bs := next((x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
            bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = 0.0, 0.88
            if "Anisotropic" in bs.inputs: bs.inputs["Anisotropic"].default_value = 0.0
    # 2-tier condensation dew (Tier 1: 96 teardrops 0.9-1.8mm diam; Tier 2: 340 micro-mist 0.22-0.52mm diam)
    for old_nm in ("V4_P18_Can12_MicroDew", "V4_P18_Can12Held_MicroDew", "P18_Can12_Condensation", "P18_Can12_Held_P18_Can12_Condensation"):
        if (ob := bpy.data.objects.get(old_nm)) is not None: ob.animation_data_clear(); ob.hide_viewport = ob.hide_render = True
    m_dew = bpy.data.materials.get("Mat_V5_P18_CondensationDew") or bpy.data.materials.new("Mat_V5_P18_CondensationDew")
    m_dew.use_nodes = True; nt_d = m_dew.node_tree; nt_d.nodes.clear()
    od, bsd, trd, lpd = (nt_d.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath"))
    bsd.inputs["Base Color"].default_value, bsd.inputs["Metallic"].default_value, bsd.inputs["Roughness"].default_value, bsd.inputs["IOR"].default_value = (0.995, 0.998, 1.0, 1.0), 0.0, 0.015, 1.333
    for k, v in (("Transmission Weight", 0.98), ("Specular IOR Level", 0.55), ("Coat Weight", 0.0)):
        if k in bsd.inputs: bsd.inputs[k].default_value = v
    nt_d.links.new(_mix_sh(nt_d, lpd.outputs["Is Shadow Ray"], bsd.outputs["BSDF"], trd.outputs["BSDF"]), od.inputs["Surface"])
    bm, rng, r_can = bmesh.new(), random.Random(1855), float(C.CAN_RAD)
    run_angs = [rng.uniform(-1.85, 1.25) for _ in range(14)]
    for k in range(436):
        is_drop = k < 96
        ang = (run_angs[k % len(run_angs)] + rng.uniform(-0.07, 0.07)) if (is_drop and k < 64) else (rng.uniform(-1.95, 1.35) if k < 320 else rng.uniform(-math.pi, math.pi))
        z0 = rng.uniform(0.017, 0.104)
        rad = rng.uniform(0.00045, 0.00090) if is_drop else rng.uniform(0.00011, 0.00026)
        sag = (1.34 + 0.24 * ((rad - 0.00045) / 0.00045)) if is_drop else 1.04
        nx, ny = math.cos(ang), math.sin(ang); tx, ty, cx, cy = -ny, nx, (r_can - 0.12 * rad) * nx, (r_can - 0.12 * rad) * ny
        segs = (10, 6) if is_drop else (8, 5)
        for v in bmesh.ops.create_uvsphere(bm, u_segments=segs[0], v_segments=segs[1], radius=1.0)["verts"]:
            vx, vy, vz = float(v.co.x), float(v.co.y), float(v.co.z)
            tap = (0.76 + 0.24 * max(0.0, min(1.0, (0.5 - vy)))) if is_drop else 1.0
            dn = (0.64 * vz if vz >= 0.0 else 0.10 * vz) * rad
            v.co = Vector((cx + tx * vx * rad * tap + nx * dn, cy + ty * vx * rad * tap + ny * dn, z0 + vy * rad * sag))
    for f in bm.faces: f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me_dew = bpy.data.meshes.new("Mesh_V5_P18_TwoTierDew"); me_dew.materials.append(m_dew); bm.to_mesh(me_dew); bm.free(); me_dew.update()
    cans = list(soda.get("cans") or ()) if isinstance(soda, dict) else []
    f_6b = int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0])
    for nm, par, vis in (("V5_P18_Can12_Dew", cans[11] if len(cans) >= 12 else None, [(1, f_6b - 1)]), ("V5_P18_Can12Held_Dew", held_can, [(f_6b, tf)])):
        if par is None: continue
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        ob = bpy.data.objects.new(nm, me_dew); ob.parent, ob.matrix_parent_inverse, ob.visible_shadow = par, Matrix.Identity(4), False
        col.objects.link(ob); SA.keyframe_visibility(ob, vis, total_frames=tf)
    return {"lacquer_mats": lac_cnt, "aluminum_mats": alu_cnt, "dew_count": 436}


def _apply_beer_lambert_cola_mat(mat: Any, density: float, is_cutaway: bool = False) -> bool:
    """Colorless-surface Beer-Lambert cola (Base=0.99, IOR=1.340, Coat=0 + Volume Absorption(0.88,0.42,0.04) D=75..105)."""
    if not (mat and mat.use_nodes and mat.node_tree): return False
    nt = mat.node_tree
    bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bs is None or out is None: return False
    for k, v in (("Base Color", (0.99, 0.99, 0.99, 1.0)), ("Metallic", 0.0), ("Roughness", 0.022), ("IOR", 1.340), ("Transmission Weight", 0.98), ("Specular IOR Level", 0.52), ("Coat Weight", 0.0), ("Coat Roughness", 0.02), ("Subsurface Weight", 0.0)):
        if k in bs.inputs: _cl(nt, bs.inputs[k]); bs.inputs[k].default_value = v
    if not is_cutaway:
        _cl(nt, out.inputs["Surface"]); lp, tr = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (0.94, 0.84, 0.72, 1.0)
        nt.links.new(_mix_sh(nt, lp.outputs["Is Shadow Ray"], bs.outputs["BSDF"], tr.outputs["BSDF"]), out.inputs["Surface"])
    va = next((n for n in nt.nodes if n.type == "VOLUME_ABSORPTION"), None)
    if va is None:
        va = nt.nodes.new("ShaderNodeVolumeAbsorption"); nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    va.inputs["Color"].default_value = (0.88, 0.42, 0.04, 1.0)
    if va.inputs["Density"].is_linked:
        src_nd = va.inputs["Density"].links[0].from_node
        if src_nd.type == "MATH" and src_nd.operation == "MULTIPLY": src_nd.inputs[1].default_value = float(density)
    else:
        va.inputs["Density"].default_value = float(density)
    return True


def _apply_submerged_bubble_tir(mat: Any) -> bool:
    """Fix submerged CO2 bubbles to physically exact relative IOR=0.746 (1.0/1.340 air-in-cola silvery TIR fizz!)."""
    if not (mat and mat.use_nodes and mat.node_tree): return False
    nt = mat.node_tree
    bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bs is None: return False
    for k, v in (("Base Color", (0.995, 0.995, 0.995, 1.0)), ("Metallic", 0.0), ("Roughness", 0.015), ("IOR", 0.746), ("Transmission Weight", 0.98), ("Specular IOR Level", 0.55), ("Coat Weight", 0.0)):
        if k in bs.inputs: _cl(nt, bs.inputs[k]); bs.inputs[k].default_value = v
    return True


def upgrade_cola_beer_lambert_bubbles_and_tendrils(col: Any, C: Any, tf: int) -> dict[str, int]:
    """Beer-Lambert cola shaders, relative IOR=0.746 TIR CO2 bubbles & closed 8-seg tapered liquid tendrils replacing 3-vert ribbons."""
    _ = (col, C, tf)
    cola_cnt, bub_cnt, tendril_cnt = 0, 0, 0
    for mat in list(bpy.data.materials):
        nm = mat.name
        if nm in ("Mat_P18_XRay_DarkCola", "Mat_P18_Can11_DarkCola"):
            if _apply_beer_lambert_cola_mat(mat, 80.0, is_cutaway=True): cola_cnt += 1
        elif nm in ("Mat_P18_ColaDroplets", "Mat_P18_Can11_EntrySplashCola", "P18_Soda_Amber_Liquid") or (nm.startswith("V4_P18_ColaSpray") and (nm.endswith("_LiquidMat") or nm.endswith("_MistMat"))):
            if _apply_beer_lambert_cola_mat(mat, 96.0, is_cutaway=False): cola_cnt += 1
        elif nm in ("Mat_P18_Can11_CO2Bubbles", "Mat_P18_XRay_CO2Bubbles", "Mat_P18_WakeBubbles"):
            if _apply_submerged_bubble_tir(mat): bub_cnt += 1
    # Replace flat 3-vert spray ribbons (`V42_P18_ColaArcs_01..09`) with closed 8-seg tapered liquid tendrils!
    m_cola = bpy.data.materials.get("Mat_P18_ColaDroplets")
    for idx in range(9):
        ob = bpy.data.objects.get(f"V42_P18_ColaArcs_{idx + 1:02d}")
        if ob is None or ob.type != "MESH": continue
        bm, rng, n_seg = bmesh.new(), random.Random(5200 + idx), 8
        for k in range(11):
            az, elev, spd, r0 = math.tau * (k + rng.uniform(-0.22, 0.22)) / 11.0 + 0.35 * idx, rng.uniform(0.32, 1.26), rng.uniform(0.15, 0.28), rng.uniform(0.0018, 0.0038)
            ca, sa, ce, se = math.cos(az), math.sin(az), math.cos(elev), math.sin(elev)
            pts, rgs = [], []
            for iu in range(11):
                u = iu / 10.0; t = 0.12 + 0.88 * u
                pts.append(Vector((ca * ce * spd * t, sa * ce * spd * t + 0.022 * t, se * spd * t - 0.064 * t * t + 0.012)))
            for iu, p in enumerate(pts):
                u = iu / 10.0
                tan = (pts[min(10, iu + 1)] - pts[max(0, iu - 1)]).normalized()
                ref = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.92 else Vector((1.0, 0.0, 0.0))
                b1 = tan.cross(ref).normalized(); b2 = tan.cross(b1).normalized()
                rr = r0 * (0.38 + 0.62 * math.sin(math.pi * (0.08 + 0.86 * u))) * (1.0 - 0.38 * u) * (1.0 + 0.18 * math.sin(10.0 * u + k))
                rgs.append([bm.verts.new(p + (b1 * math.cos(a) + b2 * math.sin(a)) * rr) for j in range(n_seg) for a in (math.tau * j / float(n_seg),)])
            for iu in range(10):
                for j in range(n_seg):
                    j1 = (j + 1) % n_seg
                    bm.faces.new((rgs[iu][j], rgs[iu][j1], rgs[iu + 1][j1], rgs[iu + 1][j])).smooth = True
            t0, t1 = (pts[1] - pts[0]).normalized(), (pts[-1] - pts[-2]).normalized()
            v0, v1 = bm.verts.new(pts[0] - t0 * (r0 * 0.55)), bm.verts.new(pts[-1] + t1 * (r0 * 0.45))
            for j in range(n_seg):
                j1 = (j + 1) % n_seg
                bm.faces.new((v0, rgs[0][j1], rgs[0][j])).smooth = True; bm.faces.new((rgs[-1][j], rgs[-1][j1], v1)).smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        me = ob.data
        if m_cola is not None and not len(me.materials): me.materials.append(m_cola)
        bm.to_mesh(me); bm.free(); me.update(); tendril_cnt += 1
    return {"cola_mats": cola_cnt, "bubble_tir_mats": bub_cnt, "tendril_clusters": tendril_cnt}
