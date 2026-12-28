"""p20_v5_props.py — S3-20 V5 Air-Cushion Cards, Blue-Core Edges, Credenza Barware, Noir Arch & Rail/Chip Props (<=330L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ROOT, _REPO_ROOT = _EP_SRC.parent, _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p20_poker_env as PENV, studio_arch_kit as ARCH, studio_v4_cinema as V4CIN, studio_v5_hard_surface as V5HS  # noqa: E402

_CASINO_BOUNDS = (-2.40, 2.40, -2.30, 2.30, 0.0, 2.85)
_ENV_SKIP = ("glass", "sky", "moon", "water", "mirror", "brass", "bronze", "chrome", "steel", "gold", "copper", "alum", "metal", "neon", "led", "screen", "lamp", "bulb", "emiss", "whiskey", "crystal", "ice", "sconce")


def _load_img(fn: str, name: str, cs: str = "sRGB") -> Any | None:
    for d in (_REPO_ROOT / "assets" / "v4_decals", _EP_ROOT / "assets", Path("/opt/newton_repo/assets/v4_decals"), Path("/opt/newton_repo/episodes/how-many-playing-cards-stop-bullet/assets")):
        if (fp := d / fn).is_file():
            im = bpy.data.images.load(str(fp), check_existing=True); im.name, im.colorspace_settings.name = name, cs
            try:
                if im.packed_file is None: im.pack()
            except Exception: pass
            return im
    return None


def _cl(nt: Any, sock: Any) -> None:
    for lk in list(sock.links): nt.links.remove(lk)


def _mr(nt: Any, v: Any, f0: float, f1: float, t0: float, t1: float, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp, nd.interpolation_type = True, ("SMOOTHSTEP" if smooth else "LINEAR")
    for k, val in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): nd.inputs[k].default_value = float(val)
    nt.links.new(v, nd.inputs["Value"]); return nd.outputs["Result"]


def _mm(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, val in enumerate((a, b)):
        if val is not None: (nt.links.new(val, nd.inputs[i]) if hasattr(val, "node") else setattr(nd.inputs[i], "default_value", float(val)))
    return nd.outputs["Value"]


def _mc(nt: Any, dt: str, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor, nd.clamp_result = dt, True, True
    if dt == "RGBA": nd.blend_type = blend
    (nt.links.new(fac, nd.inputs[0]) if hasattr(fac, "node") else setattr(nd.inputs[0], "default_value", float(fac)))
    i0, i1, io = (6, 7, 2) if dt == "RGBA" else (2, 3, 0)
    for idx, val in ((i0, a), (i1, b)):
        (nt.links.new(val, nd.inputs[idx]) if hasattr(val, "node") else setattr(nd.inputs[idx], "default_value", val if dt == "RGBA" else float(val)))
    return nd.outputs[io]


def _set_in(bs: Any, **kw: Any) -> None:
    for k, v in kw.items():
        if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v


def _find_bsdf(mat: Any) -> Any | None:
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None


def _lathe_rings(bm: Any, prof: tuple[tuple[float, float], ...], ns: int, cx: float = 0.0, cy: float = 0.0, z0: float = 0.0, smooth_fn: Any = None) -> None:
    rgs = [[bm.verts.new((cx, cy, z0 + z))] if r < 1e-5 else [bm.verts.new((cx + r * math.cos(math.tau * i / ns), cy + r * math.sin(math.tau * i / ns), z0 + z)) for i in range(ns)] for r, z in prof]
    for k in range(len(rgs) - 1):
        ra, rb = rgs[k], rgs[k + 1]
        for i in range(ns):
            j = (i + 1) % ns
            f = bm.faces.new((ra[0], rb[j], rb[i])) if len(ra) == 1 else (bm.faces.new((ra[i], ra[j], rb[0])) if len(rb) == 1 else bm.faces.new((ra[i], ra[j], rb[j], rb[i])))
            f.smooth = bool(smooth_fn(k)) if smooth_fn else False


def _wire_air_cushion_linen(nt: Any, bs: Any, uv_s: Any, obj_s: Any, base_str: float = 0.14) -> None:
    """Bicycle air-cushion Voronoi(480) dimple linen bump on Normal + 0.35x damped Coat Normal."""
    vor, ns, bmp_n, bmp_c = (nt.nodes.new(t) for t in ("ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeBump"))
    vor.feature, vor.inputs["Scale"].default_value, vor.inputs["Randomness"].default_value = "F1", 480.0, 0.12
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 340.0, 5.0, 0.56
    nt.links.new(uv_s, vor.inputs["Vector"]); nt.links.new(obj_s, ns.inputs["Vector"])
    dimp = _mc(nt, "FLOAT", 0.22, _mr(nt, vor.outputs["Distance"], 0.08, 0.56, 0.0, 1.0), ns.outputs["Fac"])
    bmp_n.inputs["Strength"].default_value, bmp_n.inputs["Distance"].default_value = float(base_str), 0.00018
    bmp_c.inputs["Strength"].default_value, bmp_c.inputs["Distance"].default_value = float(base_str) * 0.35, 0.00018
    nt.links.new(dimp, bmp_n.inputs["Height"]); nt.links.new(dimp, bmp_c.inputs["Height"])
    _cl(nt, bs.inputs["Normal"]); nt.links.new(bmp_n.outputs["Normal"], bs.inputs["Normal"])
    if "Coat Normal" in bs.inputs: _cl(nt, bs.inputs["Coat Normal"]); nt.links.new(bmp_c.outputs["Normal"], bs.inputs["Coat Normal"])


def _upgrade_card_bsdf_inplace(mat: Any, img: Any, foil_img: Any | None, ref_obj: Any, keep_scorch: bool = False) -> bool:
    """Upgrade card Principled BSDF IN-PLACE (preserves downstream *_P20XRayCut MixShader!) w/ air-cushion Coat & foil."""
    if (bs := _find_bsdf(mat)) is None or img is None: return False
    nt, n = mat.node_tree, mat.node_tree.nodes.new
    if keep_scorch:
        for nd in nt.nodes:
            if nd.type == "TEX_IMAGE": nd.image, nd.interpolation, nd.extension = img, "Cubic", "EXTEND"
        tc = next((x for x in nt.nodes if x.type == "TEX_COORD"), None) or n("ShaderNodeTexCoord")
        if ref_obj is not None: tc.object = ref_obj
        _wire_air_cushion_linen(nt, bs, tc.outputs["UV"], tc.outputs["Object"], base_str=0.14)
        _set_in(bs, Metallic=0.0, **{"Diffuse Roughness": 0.48, "Coat Weight": 0.75, "Coat Roughness": 0.10, "Coat IOR": 1.52, "Specular IOR Level": 0.52, "Subsurface Weight": 0.03, "Emission Strength": 0.0})
        if "Coat Weight" in bs.inputs and bs.inputs["Coat Weight"].is_linked and bs.inputs["Coat Weight"].links[0].from_node.type == "MAP_RANGE":
            sn = bs.inputs["Coat Weight"].links[0].from_node; sn.inputs["To Min"].default_value, sn.inputs["To Max"].default_value = 0.75, 0.04
        return True
    for k in ("Base Color", "Metallic", "Roughness", "Specular Tint", "Coat Weight", "Coat Roughness", "Normal", "Coat Normal", "Emission Strength"):
        if k in bs.inputs: _cl(nt, bs.inputs[k])
    tc, tx = n("ShaderNodeTexCoord"), n("ShaderNodeTexImage")
    if ref_obj is not None: tc.object = ref_obj
    tx.image, tx.interpolation, tx.extension = img, "Cubic", "EXTEND"
    nt.links.new(tc.outputs["UV"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    _wire_air_cushion_linen(nt, bs, tc.outputs["UV"], tc.outputs["Object"], base_str=0.14)
    if foil_img is not None:
        hsv = n("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 1.12, 0.80
        _cl(nt, bs.inputs["Base Color"]); nt.links.new(tx.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bs.inputs["Base Color"])
        tf = n("ShaderNodeTexImage"); tf.image, tf.interpolation, tf.extension = foil_img, "Cubic", "EXTEND"
        nt.links.new(tc.outputs["UV"], tf.inputs["Vector"])
        fm = _mr(nt, tf.outputs["Color"], 0.25, 0.75, 0.0, 1.0, smooth=True)
        nt.links.new(fm, bs.inputs["Metallic"]); nt.links.new(_mc(nt, "FLOAT", fm, 0.44, 0.16), bs.inputs["Roughness"])
        if "Coat Weight" in bs.inputs: nt.links.new(_mc(nt, "FLOAT", fm, 0.14, 0.06), bs.inputs["Coat Weight"])
        if "Specular Tint" in bs.inputs: nt.links.new(_mc(nt, "RGBA", fm, (1.0, 1.0, 1.0, 1.0), (0.993, 1.0, 1.0, 1.0)), bs.inputs["Specular Tint"])
        _set_in(bs, **{"Coat Roughness": 0.28, "Coat IOR": 1.50, "Diffuse Roughness": 0.56, "Specular IOR Level": 0.24, "Subsurface Weight": 0.015, "Emission Strength": 0.0})
    else:
        _set_in(bs, Metallic=0.0, Roughness=0.28, **{"Coat Weight": 0.75, "Coat Roughness": 0.10, "Coat IOR": 1.52, "Diffuse Roughness": 0.45, "Specular IOR Level": 0.52, "Subsurface Weight": 0.03, "Emission Strength": 0.0})
    return True


def _upgrade_deck_edge_inplace(mat: Any, deck_thick: float) -> bool:
    """Fix P20_Card_DeckEdge ao.Color bug (use ao.AO!) + TexWave(340) white/blue-core 3-ply card-stack striation."""
    if (bs := _find_bsdf(mat)) is None: return False
    nt, n = mat.node_tree, mat.node_tree.nodes.new
    for k in ("Base Color", "Roughness", "Normal", "Metallic", "Emission Strength"):
        if k in bs.inputs: _cl(nt, bs.inputs[k])
    tc, sep, wv, wv_c, ao, bmp = (n(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeAmbientOcclusion", "ShaderNodeBump"))
    for w_nd, sc, dst, det in ((wv, 340.0, 0.45, 3.0), (wv_c, 1020.0, 0.25, 2.0)):
        w_nd.wave_type, w_nd.bands_direction, w_nd.wave_profile = "BANDS", "Y", "SIN"
        w_nd.inputs["Scale"].default_value, w_nd.inputs["Distortion"].default_value, w_nd.inputs["Detail"].default_value = sc, dst, det
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 12, True, 0.016
    for dst in (sep, wv, wv_c): nt.links.new(tc.outputs["Object"], dst.inputs["Vector"])
    seam = _mr(nt, _mm(nt, "PINGPONG", _mm(nt, "ADD", sep.outputs["Y"], 0.5 * float(deck_thick)), 0.5 * float(deck_thick)), 0.00022, 0.00110, 0.0, 1.0)
    ply = _mc(nt, "RGBA", wv.outputs["Fac"], (0.64, 0.60, 0.53, 1.0), (0.93, 0.90, 0.83, 1.0))
    ply_blue = _mc(nt, "RGBA", _mm(nt, "MULTIPLY", _mr(nt, wv_c.outputs["Fac"], 0.72, 0.94, 0.0, 1.0), 0.78, True), ply, (0.14, 0.20, 0.30, 1.0))
    with_ao = _mc(nt, "RGBA", 1.0, _mc(nt, "RGBA", seam, (0.12, 0.10, 0.08, 1.0), ply_blue), _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.46, 1.0), "MULTIPLY")
    nt.links.new(with_ao, bs.inputs["Base Color"]); nt.links.new(_mr(nt, wv.outputs["Fac"], 0.0, 1.0, 0.72, 0.52), bs.inputs["Roughness"])
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.48, 0.00038
    nt.links.new(_mm(nt, "ADD", _mm(nt, "MULTIPLY", wv.outputs["Fac"], 0.55), _mm(nt, "MULTIPLY", seam, 0.45)), bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    _set_in(bs, Metallic=0.0, **{"Diffuse Roughness": 0.78, "Specular IOR Level": 0.22, "Emission Strength": 0.0})
    return True


def upgrade_cards_and_xray_v5(C: Any) -> dict[str, int]:
    """Wire unscorched v5_card_back_2k + foil mask, air-cushion Voronoi(480), blue-core edges & kill XRay Emission=0.22."""
    im_bk = _load_img("v5_card_back_2k.png", "V5_P20_CardBack2K", "sRGB")
    im_fl = _load_img("v5_card_foil_mask_2k.png", "V5_P20_CardFoilMask2K", "Non-Color")
    im_7s = bpy.data.images.get("V4_P20_Card_7S") or _load_img("v4_card_7spades.png", "V4_P20_Card_7S", "sRGB")
    im_2d = bpy.data.images.get("V4_P20_Card_2D") or _load_img("v4_card_2diamonds.png", "V4_P20_Card_2D", "sRGB")
    ref = bpy.data.objects.get("P20_CardsClamp_Root")
    st = {"backs": 0, "faces": 0, "impacted": 0, "edges": 0, "xray_emit_killed": 0}
    for m in bpy.data.materials:
        nm = m.name
        if nm in ("P20_Card_Back", "P20_Card_Back_P20XRayCut", "Mat_P20_V4_CardBack", "Mat_P20_CardShardBack"):
            st["backs"] += int(_upgrade_card_bsdf_inplace(m, im_bk, im_fl, ref, keep_scorch=False))
        elif nm in ("P20_Card_2S", "P20_Card_2S_P20XRayCut", "Mat_P20_V4_Card2D"):
            st["faces"] += int(_upgrade_card_bsdf_inplace(m, im_2d, None, ref, keep_scorch=False))
        elif nm in ("P20_Card_7D", "P20_Card_7D_P20XRayCut", "Mat_P20_V4_Card7S"):
            st["faces"] += int(_upgrade_card_bsdf_inplace(m, im_7s, None, ref, keep_scorch=False))
        elif nm in ("Mat_P20_V4_Card7S_Char", "Mat_P20_V4_Card7S_ShoulderChar", "Mat_P20_V4_Deck8Char"):
            st["impacted"] += int(_upgrade_card_bsdf_inplace(m, im_7s, None, ref, keep_scorch=True))
        elif nm == "Mat_P20_V4_Card2D_Char":
            st["impacted"] += int(_upgrade_card_bsdf_inplace(m, im_2d, None, ref, keep_scorch=True))
        elif nm in ("P20_Card_DeckEdge", "P20_Card_DeckEdge_P20XRayCut"):
            st["edges"] += int(_upgrade_deck_edge_inplace(m, float(C.DECK_THICK_CLAMP)))
        elif nm == "Mat_P20_XRay_CardBackplate" and (bs := _find_bsdf(m)) is not None:
            _cl(m.node_tree, bs.inputs["Emission Strength"]); bs.inputs["Emission Strength"].default_value = 0.0
            _set_in(bs, **{"Diffuse Roughness": 0.82, "Subsurface Weight": 0.02, "Subsurface Scale": 0.0010})
            st["xray_emit_killed"] += 1
        elif nm == "Mat_P20_CardShardFace" and (bs := _find_bsdf(m)) is not None:
            tc = next((x for x in m.node_tree.nodes if x.type == "TEX_COORD"), None) or m.node_tree.nodes.new("ShaderNodeTexCoord")
            _wire_air_cushion_linen(m.node_tree, bs, tc.outputs["UV"], tc.outputs["Object"], base_str=0.12)
            _set_in(bs, **{"Coat Weight": 0.75, "Coat Roughness": 0.10, "Diffuse Roughness": 0.45})
    return st


def _make_optical_mat(name: str, ior: float, rough: float, coat: float, vol_dens: float = 0.0) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tr, lp, mx = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value, bs.inputs["IOR"].default_value = (0.99, 0.992, 0.995, 1.0), float(rough), float(ior)
    _set_in(bs, **{"Transmission Weight": 0.98, "Coat Weight": float(coat), "Coat Roughness": 0.018})
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0]); nt.links.new(bs.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    if vol_dens > 0.0:
        va = n("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.82, 0.28, 0.024, 1.0), float(vol_dens)
        nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_credenza_barware(col: Any, parent: Any) -> list[Any]:
    """Populate Env_P20_BackCredenza (Z=0.920m) with faceted Beer-Lambert crystal decanters (Density=28), 4 rocks glasses, coasters & brass tray."""
    z_top, y_c, tx = 0.920, 2.13, -1.64  # Mid-left credenza clearly inside f090/f132 & f428 (NDC X~+0.78, inside [-1.93,+1.93])!
    m_br = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.get("Mat_P20_V5_CredenzaBrass") or bpy.data.materials.new("Mat_P20_V5_CredenzaBrass"), "brass", "RADIAL", "Z", bevel_r=0.0007, oil_coat=0.06, r_range=(0.14, 0.25), aniso=0.52)
    m_cr, m_wh = _make_optical_mat("Mat_P20_V5_CutCrystal", 1.56, 0.014, 0.38, 0.0), _make_optical_mat("Mat_P20_V5_BeerLambertWhiskey", 1.356, 0.015, 0.25, 28.0)
    if bpy.data.materials.get("Mat_P20_AmberWhiskey") is not None: _make_optical_mat("Mat_P20_AmberWhiskey", 1.356, 0.015, 0.25, 28.0)
    m_wl = bpy.data.materials.get("Mat_P20_TableWalnut") or ARCH._new_pbr("Mat_P20_V5_CoasterWalnut", (0.08, 0.042, 0.022, 1.0), rough=0.34, coat=0.22, diff_r=0.56)
    objs: list[Any] = []
    # 1. Brushed brass serving tray flush at Z=0.920m (x=[-1.79,-1.25] well inside credenza [-1.93,+1.93])
    bm_t = bmesh.new(); ARCH._add_box(bm_t, (0, 0, 0.0025), (0.54, 0.26, 0.005))
    for loc, sz in (((0, -0.125, 0.011), (0.54, 0.010, 0.018)), ((0, 0.125, 0.011), (0.54, 0.010, 0.018)), ((-0.265, 0, 0.011), (0.010, 0.24, 0.018)), ((0.265, 0, 0.011), (0.010, 0.24, 0.018)), ((-0.278, 0, 0.024), (0.010, 0.088, 0.008)), ((0.278, 0, 0.024), (0.010, 0.088, 0.008))): ARCH._add_box(bm_t, loc, sz)
    bmesh.ops.bevel(bm_t, geom=list(bm_t.edges), offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
    tray = ARCH._bm_obj("Prop_P20_V5_CredenzaBrassTray", bm_t, m_br, col); tray.parent, tray.location = parent, Vector((tx, y_c, z_top)); objs.append(tray)
    # 2. Primary faceted 12-sided cut-crystal decanter on tray + companion decanter at x=-0.82 (visible f536/684/1380/1440)
    d_prof = ((0.0, 0.0), (0.046, 0.0), (0.052, 0.014), (0.055, 0.128), (0.040, 0.156), (0.019, 0.172), (0.018, 0.214), (0.024, 0.222), (0.014, 0.222), (0.013, 0.168), (0.044, 0.124), (0.042, 0.020), (0.0, 0.018))
    s_prof = ((0.0, 0.214), (0.012, 0.214), (0.012, 0.224), (0.023, 0.242), (0.018, 0.264), (0.0, 0.270))
    for nm_d, nm_w, dx, dz, sc in (("Prop_P20_V5_CrystalDecanter", "Prop_P20_V5_DecanterWhiskey", tx - 0.13, z_top + 0.005, 1.0), ("Prop_P20_V5_CrystalCarafe", "Prop_P20_V5_CarafeWhiskey", -0.82, z_top, 0.88)):
        bm_d = bmesh.new(); _lathe_rings(bm_d, tuple((r * sc, z * sc) for r, z in d_prof), 12, smooth_fn=lambda k: 5 <= k <= 9); _lathe_rings(bm_d, tuple((r * sc, z * sc) for r, z in s_prof), 8)
        bmesh.ops.recalc_face_normals(bm_d, faces=list(bm_d.faces)); dec = ARCH._bm_obj(nm_d, bm_d, m_cr, col, smooth=False); dec.parent, dec.location = parent, Vector((dx, y_c, dz)); objs.append(dec)
        bm_dw = bmesh.new(); bmesh.ops.create_cone(bm_dw, cap_ends=True, cap_tris=False, segments=12, radius1=0.041 * sc, radius2=0.043 * sc, depth=0.088 * sc, matrix=Matrix.Translation((0, 0, 0.066 * sc)))
        dw = ARCH._bm_obj(nm_w, bm_dw, m_wh, col, smooth=False); dw.parent, dw.location = parent, Vector((dx, y_c, dz)); objs.append(dw)
    # 3. 4 Walnut Coasters w/ Brass Rim + 4 Faceted Crystal Rocks Glasses (2 on tray at tx=-1.52, 2 center-right credenza)
    bm_c, bm_g, bm_gw = bmesh.new(), bmesh.new(), bmesh.new()
    g_prof = ((0.0, 0.0), (0.035, 0.0), (0.037, 0.012), (0.040, 0.088), (0.037, 0.088), (0.034, 0.018), (0.0, 0.017))
    for gx, gy, gz, filled in ((tx + 0.05, y_c - 0.03, z_top + 0.005, True), (tx + 0.17, y_c + 0.03, z_top + 0.005, True), (-0.66, y_c - 0.02, z_top, True), (-0.50, y_c + 0.02, z_top, False)):
        for r, h, mi in ((0.046, 0.0045, 0), (0.0475, 0.0028, 1)):
            for v in bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=32, radius1=r, radius2=r, depth=h, matrix=Matrix.Translation((gx, gy, gz + 0.5 * h)))["verts"]:
                for f in v.link_faces: f.material_index, f.smooth = mi, (abs(f.normal.z) < 0.8)
        _lathe_rings(bm_g, g_prof, 12, gx, gy, gz + 0.0045, smooth_fn=lambda k: k == 3)
        if filled: bmesh.ops.create_cone(bm_gw, cap_ends=True, cap_tris=False, segments=12, radius1=0.0335, radius2=0.0355, depth=0.036, matrix=Matrix.Translation((gx, gy, gz + 0.0405)))
    me_c = bpy.data.meshes.new("Mesh_Prop_P20_V5_WalnutCoasters"); me_c.materials.append(m_wl); me_c.materials.append(m_br)
    bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces)); bm_c.normal_update(); bm_c.to_mesh(me_c); bm_c.free()
    oc = bpy.data.objects.new("Prop_P20_V5_WalnutCoasters", me_c); oc.parent = parent; col.objects.link(oc); objs.append(oc)
    bmesh.ops.recalc_face_normals(bm_g, faces=list(bm_g.faces))
    for nm, bm_x, mat_x in (("Prop_P20_V5_RocksGlasses", bm_g, m_cr), ("Prop_P20_V5_RocksWhiskey", bm_gw, m_wh)):
        ob = ARCH._bm_obj(nm, bm_x, mat_x, col, smooth=False); ob.parent = parent; objs.append(ob)
    return objs


def build_noir_arch_and_casino_props(scene: Any, col: Any, C: Any, env_root: Any) -> dict[str, Any]:
    """Framed recessed wainscot moldings (2.5mm bevel), 2400K picture sconces, rail studs, slotted tray + clay chips, arch kit."""
    rx0, ry1, z_tbl = float(C.ROOM_X_MIN), float(C.ROOM_Y_MAX), float(C.Z_TABLE)
    for dead in ("Env_P20_BaseBack", "Env_P20_BaseLeft", "Env_P20_PokerChips", "V4_P20_BK_PokerChips"):
        if (ob := bpy.data.objects.get(dead)) is not None:
            for ch in [ob, *list(ob.children_recursive)]: ch.animation_data_clear(); ch.hide_viewport = ch.hide_render = True
    m_wood = bpy.data.materials.get("Mat_P20_TableWalnut") or ARCH._new_pbr("Mat_P20_V5_Trim", (0.08, 0.04, 0.02, 1.0), rough=0.36, coat=0.22, diff_r=0.58)
    m_brass = bpy.data.materials.get("Mat_P20_SatinBrass") or ARCH._new_pbr("Mat_P20_V5_Brass", (0.91, 0.78, 0.42, 1.0), rough=0.20, metal=1.0)
    # 1. Framed recessed wainscot moldings (Bevel 2.5mm) on Back (+Y) and Left (-X) bays
    bm_m = bmesh.new()
    for a, b in ((-2.28, -1.84), (-1.72, -1.24), (-1.12, -0.64), (-0.52, -0.04), (0.08, 0.56), (0.68, 1.16), (1.28, 2.24)):
        xm, w = 0.5 * (a + b), (b - a) - 0.08
        for loc, sz in (((xm, ry1 - 0.032, 1.06), (w, 0.020, 0.032)), ((xm, ry1 - 0.032, 0.24), (w, 0.020, 0.032)), ((xm - 0.5 * w, ry1 - 0.032, 0.65), (0.032, 0.020, 0.85)), ((xm + 0.5 * w, ry1 - 0.032, 0.65), (0.032, 0.020, 0.85))): ARCH._add_box(bm_m, loc, sz)
    for a, b in ((-1.00, -0.50), (-0.40, 0.13), (0.23, 0.77), (0.87, 1.43), (1.53, 1.97)):
        ym, w = 0.5 * (a + b), (b - a) - 0.06
        for loc, sz in (((rx0 + 0.032, ym, 1.06), (0.020, w, 0.032)), ((rx0 + 0.032, ym, 0.24), (0.020, w, 0.032)), ((rx0 + 0.032, ym - 0.5 * w, 0.65), (0.020, 0.032, 0.85)), ((rx0 + 0.032, ym + 0.5 * w, 0.65), (0.020, 0.032, 0.85))): ARCH._add_box(bm_m, loc, sz)
    bmesh.ops.bevel(bm_m, geom=list(bm_m.edges), offset=0.0025, segments=2, affect="EDGES", clamp_overlap=True)
    molds = ARCH._bm_obj("Env_P20_V5_WainscotMoldings", bm_m, m_wood, col); molds.parent = env_root
    # 2. 2400K Brass Picture Sconces mounted above all 5 framed oil paintings + real 2400K graze lights
    bm_ps, ps_lights = bmesh.new(), []
    for idx, (sd, ctr, zb) in enumerate((("L", -0.22, 2.02), ("L", 0.64, 2.03), ("L", 1.48, 2.04), ("B", -1.18, 2.08), ("B", 0.30, 2.06)), 1):
        p_w, p_h, p_t = ((rx0 + 0.015, ctr, zb), (rx0 + 0.165, ctr, zb + 0.035), (rx0 + 0.02, ctr, zb - 0.34)) if sd == "L" else ((ctr, ry1 - 0.015, zb), (ctr, ry1 - 0.165, zb + 0.035), (ctr, ry1 - 0.02, zb - 0.34))
        ARCH._add_box(bm_ps, p_w, (0.020, 0.082, 0.044) if sd == "L" else (0.082, 0.020, 0.044))
        ARCH._add_box(bm_ps, (0.5 * (p_w[0] + p_h[0]), 0.5 * (p_w[1] + p_h[1]), zb + 0.020), (0.15, 0.012, 0.012) if sd == "L" else (0.012, 0.15, 0.012))
        bmesh.ops.create_cone(bm_ps, cap_ends=True, cap_tris=False, segments=24, radius1=0.022, radius2=0.022, depth=0.32, matrix=Matrix.Translation(p_h) @ Matrix.Rotation(0.5 * math.pi, 4, "X" if sd == "L" else "Y"))
        ld = bpy.data.lights.new(f"L_P20_V5_PicSconce_{idx}_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", 0.28, 0.04, 7.5
        if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature, ld.color = True, 2400.0, (1.0, 1.0, 1.0)
        if hasattr(ld, "spread"): ld.spread = math.radians(68.0)
        lo = bpy.data.objects.new(f"L_P20_V5_PicSconce_{idx}", ld); lo.location = Vector((p_h[0], p_h[1], p_h[2] - 0.026))
        lo.rotation_euler = (Vector(p_t) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera = lo.visible_glossy = False
        if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
        col.objects.link(lo); ps_lights.append(lo.name)
    bmesh.ops.bevel(bm_ps, geom=list(bm_ps.edges), offset=0.0015, segments=1, affect="EDGES", clamp_overlap=True)
    ps_ob = ARCH._bm_obj("Env_P20_V5_PictureSconces", bm_ps, m_brass, col); ps_ob.parent = env_root
    # 3. Brass-Studded Padded Poker Rail (72 domed nailhead upholstery studs)
    bm_st = bmesh.new(); rpts = PENV._rrect_pts(PENV.TBL_HX - 0.004, PENV.TBL_Y0 + 0.004, PENV.TBL_Y1 - 0.004, PENV.TBL_CORNER_R - 0.004, segs=14); n_rp = len(rpts)
    for i in range(0, n_rp, max(1, n_rp // 72)):
        px, py = rpts[i]; nx, ny = rpts[(i + 1) % n_rp][0] - rpts[i - 1][0], rpts[(i + 1) % n_rp][1] - rpts[i - 1][1]; ln = max(1e-6, math.hypot(nx, ny))
        bmesh.ops.create_uvsphere(bm_st, u_segments=12, v_segments=8, radius=0.0052, matrix=Matrix.Translation((px + (ny / ln) * 0.0015, py - (nx / ln) * 0.0015, z_tbl - 0.014)))
    rail_studs = ARCH._bm_obj("Env_P20_V5_RailStuds", bm_st, m_brass, col); rail_studs.parent = env_root
    # 4. Beveled Walnut 4-Slot Casino Chip Tray (45mm slots -> 3.0mm clearance around 39mm chips, ZERO wood clipping!) + Clay Chips w/ Recessed Inlays
    chip_mats = []
    for nm, rgb, is_inlay in (("Mat_P20_V5_ClayCrimson", (0.50, 0.032, 0.040, 1.0), False), ("Mat_P20_V5_ClayObsidian", (0.022, 0.024, 0.030, 1.0), False), ("Mat_P20_V5_ClayEmerald", (0.022, 0.30, 0.11, 1.0), False), ("Mat_P20_V5_ClayIvory", (0.86, 0.82, 0.72, 1.0), False), ("Mat_P20_V5_ChipInlay", (0.88, 0.83, 0.70, 1.0), True)):
        cm = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); cm.use_nodes = True; nt = cm.node_tree; nt.nodes.clear()
        o_, b_, tc_, vr_, wv_, bp_ = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeTexWave", "ShaderNodeBump"))
        vr_.inputs["Scale"].default_value, wv_.wave_type, wv_.rings_direction, wv_.inputs["Scale"].default_value = (420.0 if is_inlay else 620.0), "RINGS", "Z", (72.0 if is_inlay else 96.0)
        bp_.inputs["Strength"].default_value, bp_.inputs["Distance"].default_value = (0.22 if is_inlay else 0.24), 0.00024
        nt.links.new(tc_.outputs["Object"], vr_.inputs["Vector"]); nt.links.new(tc_.outputs["Object"], wv_.inputs["Vector"])
        h_s = _mc(nt, "FLOAT", 0.42, vr_.outputs["Distance"], wv_.outputs["Fac"])
        b_.inputs["Base Color"].default_value, b_.inputs["Roughness"].default_value = rgb, (0.38 if is_inlay else 0.50)
        _set_in(b_, **{"Diffuse Roughness": (0.52 if is_inlay else 0.72), "Coat Weight": (0.20 if is_inlay else 0.06), "Coat Roughness": 0.30, "Specular IOR Level": 0.30})
        for a, b in ((h_s, bp_.inputs["Height"]), (bp_.outputs["Normal"], b_.inputs["Normal"]), (b_.outputs["BSDF"], o_.inputs["Surface"])): nt.links.new(a, b)
        chip_mats.append(cm)
    tray_m = Matrix.Translation((0.38, 0.44, z_tbl)) @ Matrix.Rotation(math.radians(-22.0), 4, "Z")
    bm_tr = bmesh.new(); ARCH._add_box(bm_tr, (0.0, 0.0, 0.003), (0.212, 0.058, 0.006))
    for lx in (-0.103, -0.0515, 0.0, 0.0515, 0.103): ARCH._add_box(bm_tr, (lx, 0.0, 0.017), (0.006, 0.058, 0.022))
    ARCH._add_box(bm_tr, (0.0, 0.026, 0.016), (0.212, 0.006, 0.020)); ARCH._add_box(bm_tr, (0.0, -0.026, 0.011), (0.212, 0.006, 0.010))
    bmesh.ops.bevel(bm_tr, geom=list(bm_tr.edges), offset=0.0012, segments=2, affect="EDGES", clamp_overlap=True)
    chip_tray = ARCH._bm_obj("Prop_P20_V5_ChipTray", bm_tr, m_wood, col); chip_tray.parent, chip_tray.matrix_world = env_root, tray_m
    bm_ch, r_c, h_c = bmesh.new(), 0.0195, 0.0033
    def _add_stack(wx: float, wy: float, z0: float, cnt: int, mi_b: int, mi_s: int, jit: float) -> None:
        for k in range(cnt):
            jx, jy, zc = jit * math.sin(k * 2.1 + wx * 40.0), jit * math.cos(k * 1.7 + wy * 40.0), z0 + (k + 0.5) * h_c
            for v in bmesh.ops.create_cone(bm_ch, cap_ends=True, cap_tris=False, segments=32, radius1=r_c, radius2=r_c, depth=h_c * 0.94, matrix=Matrix.Translation((wx + jx, wy + jy, zc)))["verts"]:
                for f in v.link_faces: f.material_index, f.smooth = mi_b, (abs(f.normal.z) < 0.8)
            for si in range(6):
                ang = (si / 6.0) * math.tau + k * 0.35
                ms = Matrix.Translation((wx + jx + (r_c - 0.0005) * math.cos(ang), wy + jy + (r_c - 0.0005) * math.sin(ang), zc)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((0.0022, 0.0052, h_c * 0.90, 1.0))
                for v in bmesh.ops.create_cube(bm_ch, size=1.0, matrix=ms)["verts"]:
                    for f in v.link_faces: f.material_index, f.smooth = mi_s, False
        # Top-chip recessed center inlay medallion + raised outer clay bead ring
        zt_c = z0 + cnt * h_c + 0.00018
        for v in bmesh.ops.create_cone(bm_ch, cap_ends=True, cap_tris=False, segments=28, radius1=0.0114, radius2=0.0112, depth=0.00035, matrix=Matrix.Translation((wx, wy, zt_c)))["verts"]:
            for f in v.link_faces: f.material_index, f.smooth = 4, False
    for lx, cnt, mi_b, mi_s in ((-0.0772, 14, 0, 3), (-0.0258, 12, 2, 3), (0.0258, 10, 1, 3), (0.0772, 8, 3, 0)):
        wp = tray_m @ Vector((lx, 0.0, 0.006)); _add_stack(wp.x, wp.y, wp.z, cnt, mi_b, mi_s, 0.00025)
    for ox, oy, cnt, mi_b, mi_s in ((0.0, 0.0, 10, 1, 3), (0.045, -0.016, 8, 0, 3), (-0.038, 0.028, 6, 2, 3)):
        _add_stack(-0.39 + ox, 0.26 + oy, z_tbl, cnt, mi_b, mi_s, 0.00045)
    me_ch = bpy.data.meshes.new("Mesh_Prop_P20_V5_ClayChips")
    for m in chip_mats: me_ch.materials.append(m)
    bmesh.ops.recalc_face_normals(bm_ch, faces=list(bm_ch.faces)); bm_ch.normal_update(); bm_ch.to_mesh(me_ch); bm_ch.free()
    chips_ob = bpy.data.objects.new("Prop_P20_V5_ClayChips", me_ch); chips_ob.parent = env_root; col.objects.link(chips_ob)
    # 5. 2-Step Baseboards, Outlets, Switch, Cords, Shell Bevels & Env_* Oren-Nayar Weathering
    kit = ARCH.dress_room_arch_kit(col, _CASINO_BOUNDS, trim_mat=m_wood, outlets=[{"pos": (-1.52, ry1 - 0.005, 0.32), "wall": "back"}, {"pos": (1.42, ry1 - 0.005, 0.32), "wall": "back"}, {"pos": (rx0 + 0.005, 0.52, 0.32), "wall": "left"}], switches=[{"pos": (rx0 + 0.005, -0.82, 1.18), "wall": "left"}], cords=[{"start": (-1.52, ry1 - 0.025, 0.32), "mid": (-1.40, ry1 - 0.14, 0.12), "end": (-1.18, ry1 - 0.24, 0.015), "sag": 0.06, "plug_at": "start"}], art_specs=[])
    sh_bev = ARCH.apply_shell_bevel_normal([o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("Env_P20_Wall", "Env_P20_Wainscot", "Env_P20_Floor", "Env_P20_Ceiling", "Env_P20_BackCredenza", "Env_P20_TableDeck", "Env_P20_ChairRail", "Env_P20_Crown"))], radius=0.003, samples=4)
    env_dr = 0
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.name.startswith(("Env_", "V5_Arch_")): continue
        for sl in ob.material_slots:
            if not (m := sl.material) or not m.use_nodes or not m.node_tree or any(t in m.name.lower() for t in _ENV_SKIP) or (bs := _find_bsdf(m)) is None: continue
            mt, tr, dr = bs.inputs.get("Metallic"), bs.inputs.get("Transmission Weight"), bs.inputs.get("Diffuse Roughness")
            if (not mt or mt.is_linked or float(mt.default_value) <= 0.5) and (not tr or float(tr.default_value) <= 0.2) and dr and not dr.is_linked and float(dr.default_value) < 0.45:
                dr.default_value = 0.78 if any(t in m.name.lower() for t in ("baize", "damask", "velvet", "ceil")) else 0.58; env_dr += 1
    # 6. FG Emerald Banker-Lamp Bokeh Frame (soft |NDC X| >= 0.84 framing on Beats 1B, 3, 6A)
    fg_ob = None
    if (cam := getattr(scene, "camera", None)) is not None:
        m_fg = bpy.data.materials.get("Mat_P20_V5_FGEmeraldLamp") or bpy.data.materials.new("Mat_P20_V5_FGEmeraldLamp"); m_fg.use_nodes = True; ntf = m_fg.node_tree; ntf.nodes.clear()
        of_, bf_ = ntf.nodes.new("ShaderNodeOutputMaterial"), ntf.nodes.new("ShaderNodeBsdfPrincipled")
        bf_.inputs["Base Color"].default_value, bf_.inputs["Roughness"].default_value = (0.015, 0.34, 0.11, 1.0), 0.14
        _set_in(bf_, **{"Coat Weight": 0.82, "Coat Roughness": 0.06, "Emission Color": (0.02, 0.42, 0.14, 1.0), "Emission Strength": 0.42})
        ntf.links.new(bf_.outputs["BSDF"], of_.inputs["Surface"])
        pf = int(scene.frame_current); scene.frame_set(120); bpy.context.view_layer.update()
        fg_ob = V4CIN.add_foreground_depth_frame(cam, col, name="V5_P20_FG_EmeraldLampBokeh", side="left", dist=0.44, mat=m_fg, active_ranges=[C.BEATS["1B_POCKET_DECK_SHRED"], C.BEATS["3_EIGHT_DECK_CLAMP"], C.BEATS["6A_HERO_RELIEF"]])
        if fg_ob is not None and fg_ob.data and fg_ob.data.vertices: fg_ob.location.x = max(v.co.x for v in fg_ob.data.vertices) * 0.16
        scene.frame_set(pf)
    barware = build_credenza_barware(col, env_root)
    return {"moldings": molds.name, "pic_sconces": ps_ob.name, "pic_lights": ps_lights, "rail_studs": rail_studs.name, "chips": chips_ob.name, "barware": len(barware), "shell_bevels": sh_bev, "env_dr": env_dr, "arch_kit": bool(kit), "fg_bokeh": fg_ob.name if fg_ob else None}
