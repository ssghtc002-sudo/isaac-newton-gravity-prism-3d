"""p19_v5_vault_set.py — S3-19 V5 24K Gold/Stamp/X-Ray PBR & Vault Plates, Numbered Safe-Deposit Bank, Cart & Bokeh (<=300L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ROOT, _REPO_ROOT = _EP_SRC.parent, _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_arch_kit as ARCH, studio_v4_cinema as V4CIN, studio_v5_hard_surface as V5HS  # noqa: E402

_GOLD_F0, _GOLD_F82 = (1.000, 0.755, 0.310), (1.000, 0.890, 0.620)
_GOLD_SHEAR_F0 = (1.000, 0.800, 0.340)


def _resolve_stamp_height() -> Path:
    for p in (_EP_ROOT / "assets" / "v5_gold_stamp_height_2k.png", Path("/opt/newton_repo/episodes/can-gold-bar-stop-bullet/assets/v5_gold_stamp_height_2k.png"), _REPO_ROOT / "assets" / "v4_decals" / "v5_gold_stamp_height_2k.png", Path("/opt/newton_repo/assets/v4_decals/v5_gold_stamp_height_2k.png")):
        if p.is_file(): return p
    raise FileNotFoundError("Missing episodes/can-gold-bar-stop-bullet/assets/v5_gold_stamp_height_2k.png")


def _ensure_box_uv(obj: Any) -> bool:
    if obj is None or getattr(obj, "type", "") != "MESH" or obj.data is None or len(obj.data.uv_layers) > 0: return False
    me = obj.data; uvl = me.uv_layers.new(name="UVMap").data; verts, loops = me.vertices, me.loops
    for p in me.polygons:
        nx, ny, nz = abs(p.normal.x), abs(p.normal.y), abs(p.normal.z)
        for li in p.loop_indices:
            co = verts[loops[li].vertex_index].co
            uvl[li].uv = (co.y * 4.0 + 0.5, co.z * 4.0 + 0.5) if (nx >= ny and nx >= nz) else ((co.x * 4.0 + 0.5, co.z * 4.0 + 0.5) if (ny >= nz) else (co.x * 4.0 + 0.5, co.y * 4.0 + 0.5))
    me.update(); return True


def _set_mr(nd: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd.clamp = True; nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1); return nd


def _mul(nt: Any, a: Any, b: Any) -> Any: return V5HS._math(nt, "MULTIPLY", a, b, clamp=True)


def _upgrade_gold_cast_mat_v5(mat: Any, stamp_img: Any) -> bool:
    """In-place V5 24K cast gold (M=1, Coat=0, rich 24K F0/F82, clean crater lip AO, pour waviness & 400 OZ concave stamp)."""
    if mat is None or not mat.use_nodes or mat.node_tree is None: return False
    nt, bs = V5HS._ensure_principled(mat, clear_if_direct=False)
    if bs is None: return False
    V5HS._unlink(nt, bs, ("Base Color", "Metallic", "Roughness", "Specular Tint", "Specular IOR Level", "Anisotropic", "Tangent", "Normal", "Coat Weight", "Coat Roughness", "Emission Strength"))
    V5HS._prune_unused(nt)
    n = nt.nodes.new; tc = n("ShaderNodeTexCoord"); ov = tc.outputs["Object"]
    sep, cmb, v_len = n("ShaderNodeSeparateXYZ"), n("ShaderNodeCombineXYZ"), n("ShaderNodeVectorMath"); v_len.operation = "LENGTH"
    mr_y, mr_rad, mr_br = _set_mr(n("ShaderNodeMapRange"), -0.0205, -0.0125, 0.0, 1.0), _set_mr(n("ShaderNodeMapRange"), 0.015, 0.0085, 0.0, 1.0), _set_mr(n("ShaderNodeMapRange"), 0.0052, 0.0030, 0.0, 1.0)
    for a, b in ((ov, sep.inputs["Vector"]), (sep.outputs["X"], cmb.inputs["X"]), (sep.outputs["Z"], cmb.inputs["Z"]), (cmb.outputs["Vector"], v_len.inputs[0]), (v_len.outputs["Value"], mr_rad.inputs["Value"]), (v_len.outputs["Value"], mr_br.inputs["Value"]), (sep.outputs["Y"], mr_y.inputs["Value"])): nt.links.new(a, b)
    m_cr, m_bore = _mul(nt, mr_y.outputs["Result"], mr_rad.outputs["Result"]), _mul(nt, mr_y.outputs["Result"], mr_br.outputs["Result"])

    # Concave Non-Color 2K heightmap stamp projection on front face (-Y), ZERO RGB drop-shadows
    m_u, m_v, m_fy = _set_mr(n("ShaderNodeMapRange"), -0.0285, 0.0285, 0.0, 1.0), _set_mr(n("ShaderNodeMapRange"), 0.042, 0.105, 0.0, 1.0), _set_mr(n("ShaderNodeMapRange"), -0.0246, -0.0214, 1.0, 0.0)
    m_x0, m_x1, m_z0, m_z1 = _set_mr(n("ShaderNodeMapRange"), -0.0288, -0.0272, 0.0, 1.0), _set_mr(n("ShaderNodeMapRange"), 0.0272, 0.0288, 1.0, 0.0), _set_mr(n("ShaderNodeMapRange"), 0.0415, 0.0432, 0.0, 1.0), _set_mr(n("ShaderNodeMapRange"), 0.1035, 0.1055, 1.0, 0.0)
    cb_uv, tex, m_rec = n("ShaderNodeCombineXYZ"), n("ShaderNodeTexImage"), _set_mr(n("ShaderNodeMapRange"), 0.05, 0.95, 1.0, 0.0)
    tex.name, tex.image, tex.extension, tex.interpolation = "V5_GoldStamp_Height", stamp_img, "CLIP", "Cubic"
    for a, b in ((sep.outputs["X"], m_u.inputs["Value"]), (sep.outputs["Z"], m_v.inputs["Value"]), (sep.outputs["Y"], m_fy.inputs["Value"]), (sep.outputs["X"], m_x0.inputs["Value"]), (sep.outputs["X"], m_x1.inputs["Value"]), (sep.outputs["Z"], m_z0.inputs["Value"]), (sep.outputs["Z"], m_z1.inputs["Value"]), (m_u.outputs["Result"], cb_uv.inputs["X"]), (m_v.outputs["Result"], cb_uv.inputs["Y"]), (cb_uv.outputs["Vector"], tex.inputs["Vector"]), (tex.outputs["Color"], m_rec.inputs["Value"])): nt.links.new(a, b)
    rec_m = _mul(nt, _mul(nt, m_fy.outputs["Result"], _mul(nt, _mul(nt, m_x0.outputs["Result"], m_x1.outputs["Result"]), _mul(nt, m_z0.outputs["Result"], m_z1.outputs["Result"]))), m_rec.outputs["Result"])

    gabor, (bev_n, edge_w) = V5HS._add_gabor_micro(nt, ov, scale=115.0, freq=2.1, aniso=0.88), V5HS._add_bevel_edge_mask(nt, ov, bevel_r=0.0008)
    n_rip, n_pit = V5HS._noise(nt, ov, 24.0, 4.5, 0.50), V5HS._noise(nt, ov, 120.0, 6.0, 0.62)
    vor = n("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 195.0; nt.links.new(ov, vor.inputs["Vector"])
    pit_h = V5HS._mr(nt, vor.outputs["Distance"], 0.0, 0.18, 0.0, 1.0)
    mx_b, mx_e, mx_c, mx_br, mx_st = (n("ShaderNodeMix") for _ in range(5))
    for mx in (mx_b, mx_e, mx_c, mx_br, mx_st): mx.data_type, mx.clamp_factor, mx.clamp_result = "RGBA", True, True
    mx_b.inputs[6].default_value, mx_b.inputs[7].default_value, mx_e.inputs[7].default_value, mx_c.inputs[7].default_value, mx_br.inputs[7].default_value = V5HS._rgba(_GOLD_F0, 0.90), V5HS._rgba(_GOLD_F0, 1.04), V5HS._rgba(_GOLD_SHEAR_F0), V5HS._rgba(_GOLD_SHEAR_F0), (0.32, 0.19, 0.045, 1.0)
    mx_st.blend_type, mx_st.inputs[7].default_value = "MULTIPLY", (0.50, 0.42, 0.28, 1.0)
    for a, b in ((gabor, mx_b.inputs[0]), (edge_w, mx_e.inputs[0]), (mx_b.outputs[2], mx_e.inputs[6]), (m_cr, mx_c.inputs[0]), (mx_e.outputs[2], mx_c.inputs[6]), (m_bore, mx_br.inputs[0]), (mx_c.outputs[2], mx_br.inputs[6]), (rec_m, mx_st.inputs[0]), (mx_br.outputs[2], mx_st.inputs[6])): nt.links.new(a, b)
    col_ao, ao_val = V5HS._add_direct_ao_multiply(nt, mx_st.outputs[2], dist=0.011, ao_lo=0.74)
    nt.links.new(col_ao, bs.inputs["Base Color"])

    r_cast, _ = V5HS._add_3layer_roughness(nt, ov, gabor, edge_w, 0.14, 0.26, ao_sock=ao_val)
    r_rec = V5HS._mr(nt, n_pit, 0.22, 0.78, 0.32, 0.44)
    mx_rc, mx_rs = n("ShaderNodeMix"), n("ShaderNodeMix")
    mx_rc.data_type = mx_rs.data_type = "FLOAT"; mx_rc.clamp_factor = mx_rs.clamp_factor = True; mx_rc.inputs[3].default_value = 0.075
    for a, b in ((m_cr, mx_rc.inputs[0]), (r_cast, mx_rc.inputs[2]), (rec_m, mx_rs.inputs[0]), (mx_rc.outputs[0], mx_rs.inputs[2]), (r_rec, mx_rs.inputs[3]), (mx_rs.outputs[0], bs.inputs["Roughness"])): nt.links.new(a, b)

    b_rip, b_pit, b_st = (n("ShaderNodeBump") for _ in range(3))
    b_rip.inputs["Strength"].default_value, b_rip.inputs["Distance"].default_value = 0.068, 0.00036
    b_pit.inputs["Strength"].default_value, b_pit.inputs["Distance"].default_value = 0.092, 0.00024
    b_st.invert, b_st.inputs["Strength"].default_value, b_st.inputs["Distance"].default_value = True, 0.65, 0.00055
    for a, b in ((n_rip, b_rip.inputs["Height"]), (bev_n, b_rip.inputs["Normal"]), (pit_h, b_pit.inputs["Height"]), (b_rip.outputs["Normal"], b_pit.inputs["Normal"]), (rec_m, b_st.inputs["Height"]), (b_pit.outputs["Normal"], b_st.inputs["Normal"]), (b_st.outputs["Normal"], bs.inputs["Normal"])): nt.links.new(a, b)
    tan = n("ShaderNodeTangent"); tan.direction_type = "UV_MAP"; nt.links.new(tan.outputs["Tangent"], bs.inputs["Tangent"])
    for k, v in (("Metallic", 1.0), ("Specular Tint", V5HS._rgba(_GOLD_F82)), ("Specular IOR Level", 0.50), ("Anisotropic", 0.38), ("Coat Weight", 0.0), ("Emission Strength", 0.0)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    return True


def _upgrade_xray_cavity_and_atoms_v5() -> dict[str, int]:
    """Keep luminous 24k gold X-ray interior & dense FCC crystal spheres M=1.0, Coat=0, F0/F82 & UV Tangent."""
    st = {"xray_interior": 0, "xray_atoms": 0}
    if (m_int := bpy.data.materials.get("Mat_P19_XRay_GoldInterior")) is not None and m_int.use_nodes and (bs := next((x for x in m_int.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
        nt = m_int.node_tree; V5HS._unlink(nt, bs, ("Emission Strength", "Emission Color", "Coat Weight", "Coat Roughness", "Metallic", "Specular Tint", "Anisotropic", "Tangent"))
        for k, v in (("Metallic", 1.0), ("Specular Tint", V5HS._rgba(_GOLD_F82)), ("Specular IOR Level", 0.50), ("Anisotropic", 0.32), ("Coat Weight", 0.0), ("Emission Strength", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        tan = nt.nodes.new("ShaderNodeTangent"); tan.name, tan.direction_type = "V5_XRayGoldTan", "UV_MAP"; nt.links.new(tan.outputs["Tangent"], bs.inputs["Tangent"])
        st["xray_interior"] = 1
    if (ma := bpy.data.materials.get("Mat_P19_XRay_GoldLattice")) is not None and ma.use_nodes and (bs := next((x for x in ma.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
        nt = ma.node_tree; V5HS._unlink(nt, bs, ("Emission Strength", "Emission Color", "Coat Weight", "Coat Roughness", "Metallic", "Specular Tint"))
        for k, v in (("Metallic", 1.0), ("Roughness", 0.22), ("Specular Tint", V5HS._rgba(_GOLD_F82)), ("Specular IOR Level", 0.50), ("Coat Weight", 0.0), ("Emission Strength", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        for nd in nt.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked: nd.inputs[6].default_value, nd.inputs[7].default_value = (1.0, 0.86, 0.42, 1.0), (1.0, 0.76, 0.26, 1.0)
        st["xray_atoms"] += 1
    return st


def upgrade_gold_xray_and_metals_v5(bar: dict[str, Any], xray: dict[str, Any], gun: dict[str, Any], env_root: Any) -> dict[str, Any]:
    """Upgrade 24K cast gold, 400 OZ concave stamp, unified steel ref UV/PBR, warm gold X-ray baffle & vault metals."""
    uv_added = sum(_ensure_box_uv(o) for o in (bar.get("gold_bar"), bar.get("steel_ref"), bar.get("petals"), bar.get("scratch_groove"), bar.get("scratch_curl"), bar.get("chest_bar"), bar.get("chest_petals"), bpy.data.objects.get("V4_P19_DroppedGoldBar"), bpy.data.objects.get("V5_P19_DroppedCradle"), (xray or {}).get("gold_interior")))
    stamp_img = bpy.data.images.load(str(_resolve_stamp_height()), check_existing=True); stamp_img.name, stamp_img.colorspace_settings.name = "V5_GoldStamp_Height_2K", "Non-Color"
    try: stamp_img.pack()
    except Exception: pass
    cast_up = sum(1 for m in bpy.data.materials if m.name.startswith("P19_Gold_24k_Cast") and _upgrade_gold_cast_mat_v5(m, stamp_img))
    shear_up = sum(1 for m in bpy.data.materials if m.name.startswith("P19_Gold_24k_Sheared") and V5HS.upgrade_metal_pbr_v5(m, "24k_gold", "UV_MAP", "Z", bevel_r=0.0004, oil_coat=0.0, r_range=(0.06, 0.13), aniso=0.52, f0_override=_GOLD_F0, f82_override=_GOLD_F82, ao_lo=0.76))
    xray_st = _upgrade_xray_cavity_and_atoms_v5()
    specs = (
        ("Mat_P19_GoldShaving", "24k_gold", "RADIAL", "Z", 0.0003, 0.0, (0.08, 0.16), 0.36, _GOLD_SHEAR_F0, _GOLD_F82),
        ("Mat_P19_VaultBgBullion24k", "24k_gold", "UV_MAP", "Z", 0.0008, 0.0, (0.14, 0.26), 0.40, _GOLD_F0, _GOLD_F82),
        ("P19_Copper_Slug", "copper", "RADIAL", "Y", 0.0004, 0.06, (0.11, 0.22), 0.48, None, None),
        ("P19_Lead_Core", "steel", "RADIAL", "Y", 0.0004, 0.0, (0.34, 0.48), 0.24, (0.16, 0.165, 0.18), (0.48, 0.50, 0.54)),
        ("P19_MildSteel_Ref", "steel", "UV_MAP", "Z", 0.0014, 0.0, (0.24, 0.34), 0.0, (0.46, 0.49, 0.54), None),
        ("P19_ToolSteel_Dark", "dlc_gunmetal", "UV_MAP", "Z", 0.0009, 0.08, (0.24, 0.36), 0.46, (0.085, 0.095, 0.112), None),
        ("P19_Cradle_Gunmetal", "dlc_gunmetal", "UV_MAP", "Z", 0.0009, 0.08, (0.24, 0.36), 0.46, (0.048, 0.055, 0.066), None),
        ("Mat_P19_XRay_SteelBezel", "steel", "RADIAL", "X", 0.0005, 0.06, (0.16, 0.26), 0.56, (0.22, 0.24, 0.28), None),
        ("Mat_P19_XRay_MountGunmetal", "dlc_gunmetal", "UV_MAP", "Z", 0.0007, 0.06, (0.22, 0.32), 0.50, (0.032, 0.038, 0.046), None),
        ("Mat_P19_XRay_InnerBaffle", "24k_gold", "RADIAL", "X", 0.0005, 0.0, (0.18, 0.28), 0.36, (0.94, 0.66, 0.18), _GOLD_F82),
        ("Mat_P19_VaultArmorSteel", "steel", "UV_MAP", "Z", 0.0040, 0.0, (0.26, 0.42), 0.46, (0.16, 0.185, 0.225), None),
        ("Mat_P19_VaultDarkSteel", "dlc_gunmetal", "UV_MAP", "Z", 0.0020, 0.06, (0.24, 0.38), 0.46, (0.065, 0.074, 0.088), None),
        ("Mat_P19_VaultBrushedBrass", "brass", "UV_MAP", "Z", 0.0010, 0.04, (0.22, 0.34), 0.46, None, None),
        ("Mat_P19_BallisticBenchSteel", "steel", "UV_MAP", "Z", 0.0014, 0.06, (0.18, 0.32), 0.54, (0.44, 0.47, 0.52), None),
        ("Mat_Goyal_Antique_Brass", "brass", "RADIAL", "Z", 0.0005, 0.04, (0.16, 0.28), 0.44, None, None),
    )
    met_n = sum(1 for mnm, pr, tm, ax, br, oil, rng, an, f0, f82 in specs if (m := bpy.data.materials.get(mnm)) is not None and V5HS.upgrade_metal_pbr_v5(m, pr, tm, ax, bevel_r=br, oil_coat=oil, r_range=rng, aniso=an, f0_override=f0, f82_override=f82, ref_obj=env_root if "Vault" in mnm else None))
    if (bul := (gun or {}).get("bullet")) is not None and bul.data:
        for m in bul.data.materials:
            if m is None: continue
            ml = m.name.lower()
            if "groove" in ml or "cannel" in ml: V5HS.upgrade_metal_pbr_v5(m, "brass", "RADIAL", "Y", 0.0003, 0.0, r_range=(0.24, 0.38), aniso=0.44, f0_override=(0.34, 0.18, 0.055)); met_n += 1
            elif "lead" in ml or "base" in ml: V5HS.upgrade_metal_pbr_v5(m, "steel", "RADIAL", "Y", 0.0003, 0.0, r_range=(0.34, 0.46), aniso=0.30, f0_override=(0.15, 0.155, 0.165)); met_n += 1
            elif "copper" in ml or "jacket" in ml or "bullet" in ml: V5HS.upgrade_metal_pbr_v5(m, "copper", "RADIAL", "Y", 0.0004, 0.08, r_range=(0.10, 0.20), aniso=0.54); met_n += 1
    return {"uv_added": uv_added, "gold_cast": cast_up, "gold_sheared": shear_up, "metals": met_n, **xray_st}


def _make_numbered_brass_mat() -> Any:
    """Muted satin antique brass w/ packed 1024x1024 engraved Non-Color atlas (zero blown-out white glare at f996!)."""
    mat = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.get("Mat_V5_VaultNumberedBrass") or bpy.data.materials.new("Mat_V5_VaultNumberedBrass"), "brass", "UV_MAP", "Z", bevel_r=0.0006, oil_coat=0.0, r_range=(0.38, 0.50), aniso=0.38, f0_override=(0.56, 0.44, 0.20))
    nt, bs = mat.node_tree, next(x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    img = bpy.data.images.get("V5_SafeDepositNums_1K")
    if img is None:
        try:
            from PIL import Image, ImageDraw, ImageFont  # type: ignore[import-not-found]
            im = Image.new("L", (1024, 1024), 255); dr = ImageDraw.Draw(im)
            fnt = next((ImageFont.truetype(p, 64) for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf") if Path(p).is_file()), ImageFont.load_default())
            for r in range(5):
                for c in range(4):
                    x0, y0, x1, y1 = c * 256, (4 - r) * 204, (c + 1) * 256, (5 - r) * 204
                    dr.rectangle((x0 + 14, y0 + 16, x1 - 14, y1 - 16), outline=40, width=6)
                    dr.text(((x0 + x1) // 2, (y0 + y1) // 2), f"{101 + r * 4 + c}", fill=12, font=fnt, anchor="mm")
            fp = Path("/tmp/v5_safe_deposit_nums_1k.png"); im.save(fp, "PNG")
            img = bpy.data.images.load(str(fp), check_existing=True); img.name, img.colorspace_settings.name = "V5_SafeDepositNums_1K", "Non-Color"; img.pack()
        except Exception:
            img = None
    if img is not None:
        tc, tx, mr, bmp, mc = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexImage", "ShaderNodeMapRange", "ShaderNodeBump", "ShaderNodeMix"))
        tx.image, bmp.invert, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = img, True, 0.55, 0.00038
        _set_mr(mr, 0.08, 0.92, 1.0, 0.0); mc.data_type, mc.blend_type, mc.clamp_factor, mc.inputs[7].default_value = "RGBA", "MULTIPLY", True, (0.28, 0.22, 0.12, 1.0)
        prev_c, prev_n = bs.inputs["Base Color"].links[0].from_socket, bs.inputs["Normal"].links[0].from_socket
        nt.links.remove(bs.inputs["Base Color"].links[0]); nt.links.remove(bs.inputs["Normal"].links[0])
        for a, b in ((tc.outputs["UV"], tx.inputs["Vector"]), (tx.outputs["Color"], mr.inputs["Value"]), (mr.outputs["Result"], mc.inputs[0]), (prev_c, mc.inputs[6]), (mc.outputs[2], bs.inputs["Base Color"]), (mr.outputs["Result"], bmp.inputs["Height"]), (prev_n, bmp.inputs["Normal"]), (bmp.outputs["Normal"], bs.inputs["Normal"])): nt.links.new(a, b)
    return mat


def _make_velvet_mat(name: str) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, ns, bmp, ao, mr_a, mx = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 340.0, 6.0, 0.65
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 0.24, 0.00035, 8, True, 0.06
    _set_mr(mr_a, 0.0, 1.0, 0.45, 1.0); mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value, mx.inputs[6].default_value = "RGBA", "MULTIPLY", True, 1.0, (0.012, 0.022, 0.056, 1.0)
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (ao.outputs["AO"], mr_a.inputs["Value"]), (mr_a.outputs["Result"], mx.inputs[7]), (mx.outputs[2], bs.inputs["Base Color"]), (bs.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
    for k, v in (("Metallic", 0.0), ("Roughness", 0.90), ("Diffuse Roughness", 0.86), ("Specular IOR Level", 0.08), ("Sheen Weight", 0.82), ("Sheen Roughness", 0.58), ("Sheen Tint", (0.24, 0.36, 0.68, 1.0)), ("Coat Weight", 0.0)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    return mat


def _build_vault_wall_plates(col: Any, parent: Any, m_plate: Any, m_bolt: Any) -> Any:
    bm, fm = bmesh.new(), []
    def _tag(verts: list[Any], mi: int) -> None:
        for f in {f for v in verts for f in v.link_faces}: fm.append((f, mi))
    for yi in range(4):
        yc = -1.65 + yi * 1.15
        for zi in range(2):
            zc = 0.72 + zi * 1.24; _tag(ARCH._add_box(bm, (-2.388, yc, zc), (0.016, 1.11, 1.20)), 0)
            for dy in (-0.50, 0.0, 0.50):
                for dz in (-0.54, 0.54): _tag(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.011, radius2=0.010, depth=0.012, matrix=Matrix.Translation((-2.374, yc + dy, zc + dz)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))["verts"], 1)
    for xc in (-1.92, 1.92):
        for zc in (0.68, 1.92):
            _tag(ARCH._add_box(bm, (xc, 2.488, zc), (0.86, 0.016, 1.18)), 0)
            for dx in (-0.36, 0.36):
                for dz in (-0.52, 0.52): _tag(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.011, radius2=0.010, depth=0.012, matrix=Matrix.Translation((xc + dx, 2.474, zc + dz)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))["verts"], 1)
    for f, mi in fm: f.material_index, f.smooth = mi, (mi == 1)
    me = bpy.data.meshes.new("Mesh_Env_V5_VaultWallPlates"); me.materials.append(m_plate); me.materials.append(m_bolt)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Env_V5_VaultWallPlates", me); ob.parent = parent; col.objects.link(ob); _ensure_box_uv(ob); return ob


def _build_safe_deposit_bank(col: Any, parent: Any, m_st: Any, m_br: Any, m_nb: Any, m_dk: Any) -> Any:
    """Brushed 4x5 safe-deposit drawer bank on left wall above credenza w/ numbered brass plates (101..120) & dual keyholes."""
    bm, fm = bmesh.new(), []; uv_l = bm.loops.layers.uv.new("UVMap")
    def _bx(loc: tuple[float, float, float], sz: tuple[float, float, float], mi: int) -> list[Any]:
        fs = list({f for v in ARCH._add_box(bm, loc, sz) for f in v.link_faces})
        for f in fs: fm.append((f, mi))
        return fs
    _bx((-2.33, 0.43, 1.82), (0.10, 1.24, 1.12), 3)
    for ci in range(4):
        yc = -0.02 + ci * 0.30
        for ri in range(5):
            zc = 1.38 + ri * 0.22
            _bx((-2.268, yc, zc), (0.022, 0.282, 0.204), 0)
            pfs = _bx((-2.254, yc - 0.055, zc + 0.050), (0.005, 0.088, 0.032), 2)
            for f in pfs:
                for lp in f.loops:
                    co = lp.vert.co; u = (ci + max(0.0, min(1.0, (co.y - (yc - 0.099)) / 0.088))) / 4.0; v = (ri + max(0.0, min(1.0, (co.z - (zc + 0.034)) / 0.032))) / 5.0
                    lp[uv_l].uv = (u, v)
            _bx((-2.251, yc + 0.072, zc - 0.040), (0.010, 0.044, 0.014), 1)
            for ky in (0.042, 0.092):
                for f in {f for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.011, radius2=0.011, depth=0.008, matrix=Matrix.Translation((-2.254, yc + ky, zc + 0.042)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))["verts"] for f in v.link_faces}: fm.append((f, 1))
                _bx((-2.249, yc + ky, zc + 0.042), (0.004, 0.003, 0.011), 3)
    for f, mi in fm: f.material_index, f.smooth = mi, False
    me = bpy.data.meshes.new("Mesh_Env_V5_DepositDrawerWallPanel")
    for m in (m_st, m_br, m_nb, m_dk): me.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Env_V5_DepositDrawerWallPanel", me); ob.parent = parent; col.objects.link(ob); return ob


def _build_bullion_cart(col: Any, parent: Any, m_st: Any, m_vel: Any, m_au: Any, m_rub: Any) -> Any:
    """Grounded stainless bullion cart (Z=0.000) w/ navy velvet tray (Sheen=0.82) & 3 stacked 24K display bars."""
    bm, fm = bmesh.new(), []
    def _bx(loc: tuple[float, float, float], sz: tuple[float, float, float], mi: int, rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
        for f in {f for v in ARCH._add_box(bm, loc, sz, rot) for f in v.link_faces}: fm.append((f, mi))
    for sx in (-0.24, 0.24):
        for sy in (-0.15, 0.15):
            for f in {f for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.036, radius2=0.036, depth=0.022, matrix=Matrix.Translation((sx, sy, 0.036)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))["verts"] for f in v.link_faces}: fm.append((f, 3))
            _bx((sx, sy, 0.068), (0.028, 0.034, 0.036), 0); _bx((sx, sy, 0.440), (0.022, 0.022, 0.720), 0)
    _bx((0.0, 0.0, 0.200), (0.52, 0.34, 0.020), 0); _bx((0.0, 0.0, 0.775), (0.56, 0.36, 0.024), 0)
    for loc, sz in (((0.0, -0.175, 0.805), (0.56, 0.012, 0.042)), ((0.0, 0.175, 0.805), (0.56, 0.012, 0.042)), ((-0.274, 0.0, 0.805), (0.012, 0.36, 0.042)), ((0.274, 0.0, 0.805), (0.012, 0.36, 0.042)), ((-0.30, 0.0, 0.865), (0.018, 0.34, 0.018))): _bx(loc, sz, 0)
    for sy in (-0.15, 0.15): _bx((-0.27, sy, 0.825), (0.065, 0.018, 0.085), 0)
    _bx((0.0, 0.0, 0.793), (0.528, 0.332, 0.014), 1)
    for ix, iy, iz, yaw in ((-0.10, 0.01, 0.822, 6.0), (0.10, -0.02, 0.822, -8.0), (0.0, 0.0, 0.866, 2.5)): _bx((ix, iy, iz), (0.165, 0.072, 0.044), 2, (0.0, 0.0, math.radians(yaw)))
    for f, mi in fm: f.material_index, f.smooth = mi, (mi == 3)
    me = bpy.data.meshes.new("Mesh_Prop_V5_BullionCart")
    for m in (m_st, m_vel, m_au, m_rub): me.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Prop_V5_BullionCart", me)
    ob.parent, ob.location, ob.rotation_euler = parent, Vector((-1.18, 0.62, 0.0)), Euler((0.0, 0.0, math.radians(24.0)), "XYZ")
    col.objects.link(ob); _ensure_box_uv(ob); return ob


def _build_emt_and_downlights(col: Any, parent: Any, m_st: Any, m_dk: Any, m_em: Any) -> tuple[Any, Any]:
    bm_c = bmesh.new()
    for p0, p1 in (((-2.372, -2.10, 2.48), (-2.372, 2.35, 2.48)), ((-2.372, -2.10, 2.54), (-2.372, 2.35, 2.54)), ((-1.80, 2.465, 2.52), (1.80, 2.465, 2.52))):
        v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0
        bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=12, radius1=0.011, radius2=0.011, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())
    for py in (-1.45, -0.25, 0.95, 2.05): ARCH._add_box(bm_c, (-2.372, py, 2.51), (0.028, 0.044, 0.11))
    conduit = ARCH._bm_obj("Env_V5_VaultEMTConduit", bm_c, m_st, col); conduit.parent = parent; _ensure_box_uv(conduit)
    bm_d, fm = bmesh.new(), []
    for cx, cy in ((-1.15, 0.35), (0.0, -0.35), (0.0, 0.95), (1.15, 0.35), (-0.85, 1.65), (0.85, 1.65)):
        for r1, r2, dp, dz, mi in ((0.068, 0.064, 0.014, 2.893, 0), (0.052, 0.046, 0.022, 2.886, 1), (0.042, 0.042, 0.006, 2.878, 2)):
            for f in {f for v in bmesh.ops.create_cone(bm_d, cap_ends=True, cap_tris=False, segments=24, radius1=r1, radius2=r2, depth=dp, matrix=Matrix.Translation((cx, cy, dz)))["verts"] for f in v.link_faces}: fm.append((f, mi))
    for f, mi in fm: f.material_index, f.smooth = mi, True
    me_d = bpy.data.meshes.new("Mesh_Env_V5_VaultDownlights")
    for m in (m_dk, m_st, m_em): me_d.materials.append(m)
    bmesh.ops.recalc_face_normals(bm_d, faces=list(bm_d.faces)); bm_d.normal_update(); bm_d.to_mesh(me_d); bm_d.free()
    dl = bpy.data.objects.new("Env_V5_VaultDownlights", me_d); dl.parent = parent; col.objects.link(dl); return conduit, dl


def build_vault_arch_and_props_v5(scene: Any, col: Any, camera: Any, env_root: Any, C: Any) -> dict[str, Any]:
    """Build bolted 4mm-bevel wall plates, lit brushed safe-deposit bank, bullion cart w/ velvet tray & EMT/downlights."""
    m_plate = bpy.data.materials.get("Mat_P19_VaultArmorSteel")
    m_st = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.get("Mat_V5_VaultBrushedStainless") or bpy.data.materials.new("Mat_V5_VaultBrushedStainless"), "steel", "UV_MAP", "Z", bevel_r=0.0012, oil_coat=0.02, r_range=(0.36, 0.48), aniso=0.42, f0_override=(0.46, 0.49, 0.54))
    m_br, m_nb = bpy.data.materials.get("Mat_P19_VaultBrushedBrass") or ARCH._new_pbr("Mat_V5_VaultBrass", (0.91, 0.78, 0.42, 1.0), 0.20, 1.0), _make_numbered_brass_mat()
    m_dk = bpy.data.materials.get("Mat_P19_VaultDarkSteel") or ARCH._new_pbr("Mat_V5_VaultRecess", (0.02, 0.022, 0.026, 1.0), 0.72, 0.0)
    m_au, m_vel = bpy.data.materials.get("Mat_P19_VaultBgBullion24k") or bpy.data.materials.get("P19_Gold_24k_Cast"), _make_velvet_mat("Mat_V5_NavyVelvetTray")
    m_rub = ARCH._new_pbr("Mat_V5_CartCasterRubber", (0.014, 0.015, 0.018, 1.0), rough=0.72, metal=0.0, diff_r=0.76)
    m_em = bpy.data.materials.get("Mat_P19_TrackSpot3200K") or ARCH._new_pbr("Mat_V5_Downlight3000K", (1.0, 0.76, 0.44, 1.0), 0.2, 0.0)
    plates, bank = _build_vault_wall_plates(col, env_root, m_plate, m_st), _build_safe_deposit_bank(col, env_root, m_st, m_br, m_nb, m_dk)
    cart, (conduit, downlights) = _build_bullion_cart(col, env_root, m_st, m_vel, m_au, m_rub), _build_emt_and_downlights(col, env_root, m_st, m_dk, m_em)
    shell_objs = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith(("Env_P19_Wall", "Env_P19_ArchPier", "Env_P19_ArchHeader", "Env_P19_Pilaster", "Env_P19_Floor", "Env_P19_Ceiling", "Env_P19_LeftSafeCredenza", "Env_P19_BenchTop")) or o == plates)]
    bev_n = ARCH.apply_shell_bevel_normal(shell_objs, radius=0.004, samples=4)
    for mnm, dr in (("Mat_P19_VaultConcreteArch", 0.80), ("Mat_P19_BenchRubberMat", 0.74), ("Mat_P19_VaultGraniteFloor", 0.42), ("P19_Tactical_Nylon", 0.78)):
        if (mt := bpy.data.materials.get(mnm)) is not None and mt.use_nodes and (bs := next((x for x in mt.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None and "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = dr
    if camera is not None: camera.data.sensor_fit = "VERTICAL"
    return {"plates": plates.name, "drawer_bank": bank.name, "bullion_cart": cart.name, "conduit": conduit.name, "downlights": downlights.name, "shell_bevels_4mm": bev_n}


def patch_ransom_trigger_wire_and_vfx(scene: Any) -> dict[str, int]:
    """Route Ransom-Rest trigger wire outside guard, darken Glock grip to neutral charcoal, boost f004 flash, Mach & f405 rings."""
    st = {"trig_wire": 0, "grip": 0, "vfx": 0}
    if (th := bpy.data.objects.get("V4_RansomRest_TrigHook")) is not None and th.type == "MESH" and th.data:
        bm = bmesh.new()
        pts = [Vector((-0.020, -0.0180, -0.072)), Vector((-0.020, -0.0175, 0.013)), Vector((-0.0195, -0.006, 0.013)), Vector((-0.0195, 0.0025, 0.013))]
        for p0, p1 in zip(pts[:-1], pts[1:]):
            dv = p1 - p0
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.0014, radius2=0.0014, depth=dv.length, matrix=Matrix.Translation(0.5 * (p0 + p1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(th.data); bm.free(); th.data.update(); st["trig_wire"] = 1
    if (mn := bpy.data.materials.get("Mat_V4_RansomRest_Neoprene")) is not None and mn.use_nodes and (bs := next((x for x in mn.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
        bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (0.008, 0.008, 0.010, 1.0), 0.78
    if (mg := bpy.data.materials.get("Mat_V37_GlockFrame_FDE")) is not None and mg.use_nodes:
        for nd in mg.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                if "Specular IOR Level" in nd.inputs: nd.inputs["Specular IOR Level"].default_value = 0.16
                if not nd.inputs["Base Color"].is_linked: nd.inputs["Base Color"].default_value = (0.0045, 0.0049, 0.0058, 1.0)
            elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and getattr(nd, "blend_type", "") == "MIX" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.0038, 0.0042, 0.0052, 1.0), (0.0062, 0.0068, 0.0082, 1.0); st["grip"] = 1
            elif nd.type == "MAP_RANGE" and 0.45 <= float(nd.inputs["To Min"].default_value) <= 0.65: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.62, 0.74
    for mnm, em_v in (("Mat_P19_MuzzleCore", 14.5), ("Mat_P19_MuzzleOuter", 9.8)):
        if (mm := bpy.data.materials.get(mnm)) is not None and mm.use_nodes:
            for nd in mm.node_tree.nodes:
                if nd.type == "EMISSION": nd.inputs["Strength"].default_value = em_v; st["vfx"] += 1
    if (mc := bpy.data.materials.get("Mat_P19_MachCone_V5")) is not None and mc.use_nodes:
        for nd in mc.node_tree.nodes:
            if nd.type == "EMISSION": nd.inputs["Strength"].default_value = 2.4
            elif nd.type == "MATH" and nd.operation == "POWER": nd.inputs[1].default_value = 2.5
            elif nd.type == "MATH" and nd.operation == "MULTIPLY" and 0.05 < float(nd.inputs[1].default_value) < 0.25: nd.inputs[1].default_value = 0.22; st["vfx"] += 1
    if (mrw := bpy.data.materials.get("Mat_P19_RewindCyanRing")) is not None and mrw.use_nodes:
        for nd in mrw.node_tree.nodes:
            if nd.type == "EMISSION": nd.inputs["Color"].default_value, nd.inputs["Strength"].default_value = (1.0, 0.94, 0.80, 1.0), 3.4
            elif nd.type == "MATH" and nd.operation == "POWER": nd.inputs[1].default_value = 1.6
            elif nd.type == "MATH" and nd.operation == "MULTIPLY" and 0.04 < float(nd.inputs[1].default_value) < 0.42: nd.inputs[1].default_value = 0.44; st["vfx"] += 1
    return st
