"""p13_v5_upgrade.py — S3-13 Laptops Ballistics V5 Live-Action Cinema Orchestrator (Blender 5.3.0, <= 345L)."""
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

import p13_v4_fixes as FIX, p13_v4_upgrade as V4UP  # noqa: E402
import studio_animation as SA, studio_arch_kit as ARCH  # noqa: E402
import studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN, studio_v4_gun_mount as V4GUN  # noqa: E402
import studio_v5_character as V5CHAR, studio_v5_episode_kit as V5KIT, studio_v5_hard_surface as V5HS  # noqa: E402

_STUDIO_BOUNDS = (-2.40, 2.40, -2.55, 2.324, 0.0, 2.90)
_PERM_HIDE_V5 = ("short04", "eyebrow002", "eyelashes01", "shirtpockets")


def _resolve_decal(filename: str) -> Path:
    for p in (_REPO_ROOT / "assets" / "v4_decals" / filename, _EP_ROOT / "assets" / filename, Path("/opt/newton_repo/assets/v4_decals") / filename):
        if p.is_file(): return p
    return _REPO_ROOT / "assets" / "v4_decals" / filename


def _build_v5_screen_and_keyboard_mats() -> tuple[bpy.types.Material, bpy.types.Material]:
    """V5 AR-glass sub-pixel laptop display (`STOP COUNT: 3 UNITS`) + charcoal PBT keyboard (`v5_laptop_keyboard_emit.png`)."""
    m_scr = bpy.data.materials.get("Mat_P13_V5_LaptopScreen") or bpy.data.materials.new("Mat_P13_V5_LaptopScreen")
    m_scr.use_nodes = True; nt = m_scr.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, tx, mp_px, wx, wy, mx_px, mr_px, mul_c, ns_sm, mr_r, mr_cr, bmp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexImage", "ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeBump"))
    if (scr_p := _resolve_decal("v4_laptop_screen.png")).is_file():
        tx.image = bpy.data.images.load(str(scr_p), check_existing=True); tx.image.colorspace_settings.name = "sRGB"
    mp_px.inputs["Scale"].default_value = (420.0, 240.0, 1.0)
    wx.wave_type = wy.wave_type = "BANDS"; wx.bands_direction, wy.bands_direction = "X", "Y"
    wx.inputs["Scale"].default_value = wy.inputs["Scale"].default_value = 3.0
    mx_px.operation, mr_px.clamp, mr_px.inputs["To Min"].default_value, mr_px.inputs["To Max"].default_value = "MULTIPLY", True, 0.94, 1.04
    mul_c.data_type, mul_c.blend_type, mul_c.clamp_factor, mul_c.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
    ns_sm.inputs["Scale"].default_value, ns_sm.inputs["Detail"].default_value, ns_sm.inputs["Roughness"].default_value = 9.5, 4.0, 0.55
    for mr, lo, hi in ((mr_r, 0.038, 0.088), (mr_cr, 0.020, 0.095)):
        mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.28, 0.76, lo, hi
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.015, 0.00015
    for a, b in ((tc.outputs["UV"], tx.inputs["Vector"]), (tc.outputs["UV"], mp_px.inputs["Vector"]), (mp_px.outputs["Vector"], wx.inputs["Vector"]), (mp_px.outputs["Vector"], wy.inputs["Vector"]), (wx.outputs["Fac"], mx_px.inputs[0]), (wy.outputs["Fac"], mx_px.inputs[1]), (mx_px.outputs["Value"], mr_px.inputs["Value"]), (tx.outputs["Color"], mul_c.inputs[6]), (mr_px.outputs["Result"], mul_c.inputs[7]), (mul_c.outputs[2], bs.inputs["Emission Color"]), (tc.outputs["UV"], ns_sm.inputs["Vector"]), (ns_sm.outputs["Fac"], mr_r.inputs["Value"]), (ns_sm.outputs["Fac"], mr_cr.inputs["Value"]), (ns_sm.outputs["Fac"], bmp.inputs["Height"]), (mr_r.outputs["Result"], bs.inputs["Roughness"]), (mr_cr.outputs["Result"], bs.inputs["Coat Roughness"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(a, b)
    for k, v in (("Base Color", (0.008, 0.010, 0.014, 1.0)), ("Metallic", 0.0), ("IOR", 1.52), ("Specular IOR Level", 0.50), ("Coat Weight", 0.85), ("Coat IOR", 1.52), ("Emission Strength", 0.72)):
        if k in bs.inputs: bs.inputs[k].default_value = v

    m_kbd = bpy.data.materials.get("Mat_P13_V5_LaptopKeyboard") or bpy.data.materials.new("Mat_P13_V5_LaptopKeyboard")
    m_kbd.use_nodes = True; ntk = m_kbd.node_tree; ntk.nodes.clear(); nk = ntk.nodes.new
    ok, bsk, tck, tx_em, bw_em, mul_em, ns_oil, mr_ko, ns_gr, bmp_k = (nk(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexImage", "ShaderNodeRGBToBW", "ShaderNodeMath", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeTexNoise", "ShaderNodeBump"))
    if (em_p := _resolve_decal("v5_laptop_keyboard_emit.png")).is_file():
        tx_em.image = bpy.data.images.load(str(em_p), check_existing=True); tx_em.image.colorspace_settings.name = "sRGB"
    mul_em.operation, mul_em.inputs[1].default_value = "MULTIPLY", 0.90
    ns_oil.inputs["Scale"].default_value, ns_oil.inputs["Detail"].default_value = 11.0, 5.0
    mr_ko.clamp, mr_ko.inputs["From Min"].default_value, mr_ko.inputs["From Max"].default_value, mr_ko.inputs["To Min"].default_value, mr_ko.inputs["To Max"].default_value = True, 0.25, 0.75, 0.22, 0.52
    ns_gr.inputs["Scale"].default_value, ns_gr.inputs["Detail"].default_value, bmp_k.inputs["Strength"].default_value, bmp_k.inputs["Distance"].default_value = 320.0, 6.0, 0.14, 0.00035
    h_src = ns_gr.outputs["Fac"]
    if (kb_p := _resolve_decal("v4_laptop_keyboard.png")).is_file():
        tx_kb, mx_kb = nk("ShaderNodeTexImage"), nk("ShaderNodeMix")
        tx_kb.image = bpy.data.images.load(str(kb_p), check_existing=True); tx_kb.image.colorspace_settings.name = "Non-Color"
        mx_kb.data_type, mx_kb.inputs[0].default_value = "FLOAT", 0.35
        ntk.links.new(tck.outputs["UV"], tx_kb.inputs["Vector"]); ntk.links.new(tx_kb.outputs["Color"], mx_kb.inputs[2]); ntk.links.new(ns_gr.outputs["Fac"], mx_kb.inputs[3]); h_src = mx_kb.outputs[0]
    for a, b in ((tck.outputs["UV"], tx_em.inputs["Vector"]), (tx_em.outputs["Color"], bsk.inputs["Emission Color"]), (tx_em.outputs["Color"], bw_em.inputs["Color"]), (bw_em.outputs["Val"], mul_em.inputs[0]), (mul_em.outputs["Value"], bsk.inputs["Emission Strength"]), (tck.outputs["UV"], ns_oil.inputs["Vector"]), (ns_oil.outputs["Fac"], mr_ko.inputs["Value"]), (mr_ko.outputs["Result"], bsk.inputs["Roughness"]), (tck.outputs["UV"], ns_gr.inputs["Vector"]), (h_src, bmp_k.inputs["Height"]), (bmp_k.outputs["Normal"], bsk.inputs["Normal"]), (bsk.outputs["BSDF"], ok.inputs["Surface"])):
        ntk.links.new(a, b)
    for k, v in (("Base Color", (0.015, 0.016, 0.018, 1.0)), ("Metallic", 0.0), ("Diffuse Roughness", 0.62), ("Specular IOR Level", 0.36), ("Coat Weight", 0.06), ("Coat Roughness", 0.18)):
        if k in bsk.inputs: bsk.inputs[k].default_value = v
    return m_scr, m_kbd


def _upgrade_metals_and_decals_v5(col: Any, lap_info: dict[str, Any], C: Any) -> dict[str, Any]:
    """Wire V5 screen/keyboard decals, open Shot-1 bag, upgrade 6061 Al/SlugCopper/SlugLead & binary X-ray metals."""
    m_scr, m_kbd = _build_v5_screen_and_keyboard_mats()
    tf, hero_wired = int(C.TOTAL_FRAMES), 0
    f_st0, f_xr0, f_xr1 = int(C.BEATS["3_THREE_LAPTOP_STACK"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][1])
    for lap in list(lap_info.get("shot1_laptops") or ()) + list(lap_info.get("stack_laptops") or ()):
        for c in lap.children_recursive:
            if c.type == "MESH" and "screen" in c.name.lower() and len(c.material_slots) >= 2:
                c.material_slots[1].material = m_scr; hero_wired += 1
        ko = V4UP._uv_quad(f"{lap.name}_V4_KbdDeck2K", ((-0.132, 0.0020, -0.078), (0.132, 0.0020, -0.078), (0.132, 0.0020, 0.068), (-0.132, 0.0020, 0.068)), m_kbd, lap, col)
        wins = [(1, int(C.BEATS["2B_REWIND_TRACK"][1]))] if lap in (lap_info.get("shot1_laptops") or ()) else [(f_st0, f_xr0 - 1), (f_xr1 + 1, 1236)]
        SA.keyframe_visibility(ko, wins, total_frames=tf)
    bag_st = FIX.expose_shot1_laptops_and_open_bag(lap_info, C)

    metal_specs: tuple[tuple[str, str, str, str, float, float, dict[str, Any]], ...] = (
        ("Mat_P13_CNC_Aluminum", "aluminum_6061", "UV_MAP", "Z", 0.0008, 0.0, {"f0_override": (0.45, 0.49, 0.56), "f82_override": (0.76, 0.80, 0.86), "r_range": (0.29, 0.39), "aniso": 0.22, "gabor_scale": 420.0, "bump_strength": 0.016, "ao_lo": 0.66}),
        ("Mat_P13_DarkBrushedAlu", "aluminum_6061", "UV_MAP", "Z", 0.0008, 0.0, {"f0_override": (0.30, 0.34, 0.40), "f82_override": (0.62, 0.66, 0.72), "r_range": (0.28, 0.38), "aniso": 0.24, "gabor_scale": 420.0, "bump_strength": 0.016, "ao_lo": 0.62}),
        ("Mat_P13_TornAluminum", "aluminum_6061", "UV_MAP", "Z", 0.0005, 0.0, {"f0_override": (0.68, 0.72, 0.78), "f82_override": (0.90, 0.93, 0.96), "r_range": (0.18, 0.28), "aniso": 0.35}),
        ("Mat_P13_AluSpall", "aluminum_6061", "RADIAL", "Z", 0.0004, 0.0, {"r_range": (0.14, 0.24), "aniso": 0.42}),
        ("Mat_P13_SlugCopper", "copper", "RADIAL", "Y", 0.0004, 0.08, {"r_range": (0.13, 0.24), "aniso": 0.44}),
        ("Mat_P13_SlugLead", "steel", "RADIAL", "Y", 0.0004, 0.04, {"f0_override": (0.24, 0.25, 0.27), "f82_override": (0.64, 0.66, 0.70), "r_range": (0.26, 0.40), "aniso": 0.28}),
        ("Mat_P13_DarkAnodized", "dlc_gunmetal", "UV_MAP", "Z", 0.0008, 0.04, {"f0_override": (0.042, 0.046, 0.055), "f82_override": (0.38, 0.41, 0.46), "r_range": (0.24, 0.38), "aniso": 0.38}),
        ("Mat_P13_YKK_Zipper", "steel", "RADIAL", "Z", 0.0005, 0.04, {"r_range": (0.16, 0.26), "aniso": 0.52}),
        ("Mat_P13_CopperPipe", "copper", "RADIAL", "X", 0.0005, 0.04, {"r_range": (0.14, 0.24), "aniso": 0.52}),
        ("Mat_P13_MatteSteel", "dlc_gunmetal", "UV_MAP", "Z", 0.0010, 0.04, {"r_range": (0.26, 0.38), "aniso": 0.36}),
        ("Mat_P13_BrushedBrass", "brass", "RADIAL", "Z", 0.0006, 0.06, {"r_range": (0.16, 0.28), "aniso": 0.48}),
    )
    up_m = 0
    for mnm, pr, tm, ax, br, oc, kw in metal_specs:
        if (m := bpy.data.materials.get(mnm)) is not None:
            V5HS.upgrade_metal_pbr_v5(m, pr, tm, ax, bevel_r=br, oil_coat=oc, **kw); up_m += 1
    if (ml := bpy.data.materials.get("Mat_P13_LiPo_Foil")) is not None and ml.node_tree:
        if (bs := next((x for x in ml.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
            bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = (0.028, 0.032, 0.038, 1.0), 0.0, 0.48
            if "Anisotropic" in bs.inputs: bs.inputs["Anisotropic"].default_value = 0.0
    if (mg := bpy.data.materials.get("Mat_P13_CrackedDarkGlass")) is not None and mg.node_tree:
        if (bs := next((x for x in mg.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
            bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = 0.0, 0.05
            for k, v in (("IOR", 1.52), ("Coat Weight", 0.95), ("Coat IOR", 1.52)):
                if k in bs.inputs: bs.inputs[k].default_value = v
    for mnm, mv in (("Mat_P13_XRay_OuterSeam", 1.0), ("Mat_P13_XRay_ChassisBack", 1.0), ("Mat_P13_XRay_SiliconIC", 0.0), ("Mat_P13_XRay_ShearedBore", 1.0), ("Mat_P13_XRay_ShearedAlum", 1.0)):
        if (mx := bpy.data.materials.get(mnm)) is not None and mx.node_tree:
            if (bs := next((x for x in mx.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None and not bs.inputs["Metallic"].is_linked:
                bs.inputs["Metallic"].default_value = mv
    return {"screen_mat": m_scr.name, "kbd_mat": m_kbd.name, "hero_wired": hero_wired, "metals_v5": up_m, **bag_st}


def _build_bench_mug_and_calipers(col: Any, parent: Any, z_desk: float) -> list[bpy.types.Object]:
    """Sculpt grounded stoneware ceramic mug + stainless steel vernier calipers seated flush at `z_desk`."""
    m_cer = ARCH._new_pbr("Mat_V5_P13_CeramicMug", (0.14, 0.16, 0.19, 1.0), rough=0.26, coat=0.68, diff_r=0.40)
    m_cof = ARCH._new_pbr("Mat_V5_P13_Coffee", (0.012, 0.006, 0.003, 1.0), rough=0.03, coat=0.85, diff_r=0.20)
    bm, n_s = bmesh.new(), 48
    prof = ((0.031, 0.0), (0.036, 0.004), (0.039, 0.016), (0.040, 0.052), (0.0405, 0.088), (0.0395, 0.094), (0.0365, 0.095), (0.0350, 0.089), (0.0340, 0.014), (0.028, 0.008))
    rgs = [[bm.verts.new((r * math.cos(2.0 * math.pi * i / n_s), r * math.sin(2.0 * math.pi * i / n_s), z)) for i in range(n_s)] for r, z in prof]
    for k in range(len(rgs) - 1):
        for i in range(n_s): bm.faces.new((rgs[k][i], rgs[k][(i + 1) % n_s], rgs[k + 1][(i + 1) % n_s], rgs[k + 1][i])).smooth = True
    bm.faces.new(list(reversed(rgs[0]))).smooth = False; bm.faces.new(rgs[-1]).smooth = False
    h_rgs = [[bm.verts.new((-0.039 - 0.022 * math.cos(ang) - math.cos(ang) * 0.0048 * math.cos(a), 0.0060 * math.sin(a), 0.050 + 0.026 * math.sin(ang) + math.sin(ang) * 0.0048 * math.cos(a))) for j in range(12) for a in (2.0 * math.pi * j / 12.0,)] for s in range(19) for ang in (math.pi * (s / 18.0 - 0.5),)]
    for s in range(18):
        for j in range(12): bm.faces.new((h_rgs[s][j], h_rgs[s][(j + 1) % 12], h_rgs[s + 1][(j + 1) % 12], h_rgs[s + 1][j])).smooth = True
    fc = bm.faces.new([bm.verts.new((0.0345 * math.cos(2.0 * math.pi * i / n_s), 0.0345 * math.sin(2.0 * math.pi * i / n_s), 0.072)) for i in range(n_s)]); fc.smooth, fc.material_index = True, 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new("Mesh_Prop_P13_CeramicMug"); me.materials.append(m_cer); me.materials.append(m_cof); bm.to_mesh(me); bm.free()
    mug = bpy.data.objects.new("Prop_P13_CeramicMug", me); mug.parent, mug.location, mug.rotation_euler = parent, Vector((-0.58, 0.82, z_desk)), Euler((0.0, 0.0, math.radians(34.0)), "XYZ"); col.objects.link(mug)

    m_st = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.new("Mat_V5_P13_CaliperSteel"), "steel", "UV_MAP", "Z", bevel_r=0.0005, oil_coat=0.06, r_range=(0.14, 0.24), aniso=0.55)
    m_hs = ARCH._new_pbr("Mat_V5_P13_CaliperHousing", (0.016, 0.018, 0.022, 1.0), rough=0.44, diff_r=0.52)
    bm_c = bmesh.new()
    for loc, sz, mi in (((0.0, 0.0, 0.0022), (0.210, 0.016, 0.0044), 0), ((-0.095, -0.022, 0.0022), (0.018, 0.044, 0.0044), 0), ((-0.095, 0.014, 0.0022), (0.012, 0.022, 0.0044), 0), ((-0.056, -0.022, 0.0022), (0.016, 0.044, 0.0044), 0), ((-0.056, 0.014, 0.0022), (0.010, 0.022, 0.0044), 0), ((-0.036, 0.0, 0.0068), (0.064, 0.034, 0.0086), 1)):
        prev = set(bm_c.faces); ret = bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*sz, 1.0)))
        bmesh.ops.bevel(bm_c, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=0.0006, segments=2, affect="EDGES", clamp_overlap=True)
        for f in bm_c.faces:
            if f not in prev: f.material_index, f.smooth = mi, True
    bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces)); bm_c.normal_update()
    me_c = bpy.data.meshes.new("Mesh_Prop_P13_Calipers"); me_c.materials.append(m_st); me_c.materials.append(m_hs); bm_c.to_mesh(me_c); bm_c.free()
    cal = bpy.data.objects.new("Prop_P13_Calipers", me_c); cal.parent, cal.location, cal.rotation_euler = parent, Vector((0.48, 0.68, z_desk)), Euler((0.0, 0.0, math.radians(-22.0)), "XYZ"); col.objects.link(cal)
    return [mug, cal]


def _setup_arch_env_and_fg_bokeh(scene: Any, col: Any, C: Any, env_root: Any) -> dict[str, Any]:
    """Shell bevels, Oren-Nayar Env_* weathering, 2-step baseboards, outlets, cords, 2K art, bench props & FG bokeh."""
    tf, z_desk = int(C.TOTAL_FRAMES), float(C.Z_DESK)
    for dead in ("Env_P13_BaseBack", "Env_P13_BaseLeft", "Env_P13_BaseRight", "V3_P13_SlatBiasBar", "V3_P13_DeskBiasBar", "L_P13_V3_SlatBiasWash"):
        if (ob := bpy.data.objects.get(dead)) is not None: bpy.data.objects.remove(ob, do_unlink=True)
    shell_objs = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith("Env_P13_Wall") or o.name in ("Env_P13_Floor", "Env_P13_Ceiling", "Env_P13_BackFelt", "Env_P13_OakSlatWall", "Env_P13_WorkbenchTop", "Env_P13_BenchModestyF"))]
    sh_bev = ARCH.apply_shell_bevel_normal(shell_objs, radius=0.003, samples=4)
    for mnm, dr in (("Mat_P13_StudioPlaster", 0.78), ("Mat_P13_StudioOakFloor", 0.56), ("Mat_P13_WorkbenchOak", 0.58), ("Mat_P13_WallOakSlat", 0.58), ("Mat_P13_AcousticFelt", 0.88), ("Mat_P13_StudioCeiling", 0.84)):
        if (mat := bpy.data.materials.get(mnm)) is not None and mat.node_tree:
            if (bs := next((x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None and "Diffuse Roughness" in bs.inputs:
                bs.inputs["Diffuse Roughness"].default_value = dr
    trim_mat = bpy.data.materials.get("Mat_P13_WallOakSlat")
    outlets = [{"pos": (-2.395, 0.72, 0.32), "wall": "left"}, {"pos": (-1.12, 2.318, 0.32), "wall": "back"}, {"pos": (1.28, 2.318, 0.32), "wall": "back"}]
    switches = [{"pos": (-2.395, 1.66, 1.18), "wall": "left"}]
    cords = [{"start": (-0.82, 0.99, z_desk + 0.005), "mid": (-0.84, 1.06, 0.72), "end": (-1.12, 2.30, 0.32), "sag": 0.10, "plug_at": "end"}, {"start": (0.86, 1.00, z_desk + 0.004), "mid": (0.94, 1.06, 0.68), "end": (1.28, 2.30, 0.32), "sag": 0.11, "plug_at": "end"}]
    art_specs = [{"pos": (-1.15, 2.310, 1.88), "size": (0.64, 0.48), "wall": "back", "style": "architectural", "frame_color": (0.032, 0.035, 0.042, 1.0)}, {"pos": (1.18, 2.310, 1.88), "size": (0.64, 0.48), "wall": "back", "style": "modern", "frame_color": (0.032, 0.035, 0.042, 1.0)}]
    kit = ARCH.dress_room_arch_kit(col, _STUDIO_BOUNDS, trim_mat=trim_mat, outlets=outlets, switches=switches, cords=cords, art_specs=art_specs)
    bench_props = _build_bench_mug_and_calipers(col, env_root, z_desk)
    for ob in list(bench_props) + list(kit.get("cords") or ()):
        FIX.set_vis_clean(ob, [(1, 1236)], tf)
        for ch in ob.children_recursive: FIX.set_vis_clean(ch, [(1, 1236)], tf)
    fg_ob = None
    if (cam := getattr(scene, "camera", None)) is not None:
        cam.data.sensor_fit = "VERTICAL"
        prev_f = int(scene.frame_current); scene.frame_set(120); bpy.context.view_layer.update()
        fg_ranges = [C.BEATS["1B_BACKPACK_TWO_LAPTOPS"], C.BEATS["3_THREE_LAPTOP_STACK"], C.BEATS["6A_SURVIVE_RELIEF"]]
        fg_ob = V4CIN.add_foreground_depth_frame(cam, col, name="V5_P13_FG_Bokeh", side="left", dist=0.42, mat=trim_mat, active_ranges=fg_ranges)
        if fg_ob is not None and fg_ob.data and fg_ob.data.vertices: fg_ob.location.x = max(v.co.x for v in fg_ob.data.vertices) * 0.150
        scene.frame_set(prev_f)
    return {"shell_bevels": sh_bev, "bench_props": [o.name for o in bench_props], "art": len(kit["art"]), "fg_bokeh": fg_ob.name if fg_ob else None}


def _rekey_energy(lo: Any, keys: tuple[tuple[int, float], ...], interp: str = "CONSTANT") -> None:
    if lo is None or lo.data is None: return
    V5KIT._clear_fc(lo.data, ("energy",), SA)
    for fr, en in keys: lo.data.energy = float(en); lo.data.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(lo.data, interp, data_paths=("energy",))


def _setup_v5_lighting_and_xray(scene: Any, col: Any, C: Any, zip_world: tuple[float, float, float], samples: int) -> dict[str, Any]:
    """Window portal, mullion SPOT Gobo, bounded sun dust shaft, crisp Beat-4B X-ray, Beat-5 slug rim & V5KIT lock."""
    tf, (b4b0, b4b1), (_, b5_1) = int(C.TOTAL_FRAMES), C.BEATS["4B_XRAY_FLATTEN"], C.BEATS["5_SHELL3_DENT_TRAP"]
    V5KIT._remove_light(bpy, "L_P13_WindowPortal")
    ld_p = bpy.data.lights.new("L_P13_WindowPortal_Data", type="AREA"); ld_p.shape, ld_p.size, ld_p.size_y = "RECTANGLE", 2.20, 1.15
    if hasattr(ld_p, "cycles") and hasattr(ld_p.cycles, "is_portal"): ld_p.cycles.is_portal = True
    ob_p = bpy.data.objects.new("L_P13_WindowPortal", ld_p); ob_p.location = Vector((-2.36, 0.20, 2.05))
    ob_p.rotation_euler = Vector((1.0, 0.0, 0.0)).to_track_quat("-Z", "Y").to_euler("XYZ")
    ob_p.visible_camera = ob_p.visible_glossy = False; col.objects.link(ob_p)

    gobo = ARCH.add_spot_gobo_light(col, "L_P13_WindowMullionGobo", loc=(-2.28, 0.20, 2.28), target=(0.20, 1.55, 1.12), energy=46.0, kelvin=6400.0, pattern="mullions", soft_size=0.040, spot_size_deg=78.0, spot_blend=0.85)
    gobo.visible_camera = gobo.visible_glossy = False
    _rekey_energy(gobo, ((1, 46.0), (b4b0 - 1, 46.0), (b4b0, 0.0), (b4b1, 0.0), (b4b1 + 1, 46.0), (1236, 46.0), (1237, 24.0), (tf, 24.0)))

    beam_names = ("L_P13_WindowMullionGobo", "L_P13_PackSmoke_VolumetricBeam")
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V5_P13_SunDustShaft", (-1.15, 0.62, 1.66), (2.05, 1.35, 1.15), rotation=(0.0, math.radians(28.0), math.radians(10.0)), density=0.0055, color=(1.0, 0.94, 0.84), anisotropy=0.72, col=col, beam_light_names=beam_names)
    SA.keyframe_visibility(shaft, [(1, b4b0 - 1), (b5_1 + 1, tf)], total_frames=tf)
    b2b0, b2b1 = C.BEATS["2B_REWIND_TRACK"]
    motes = V4CIN.add_atmospheric_dust_motes(scene, (0.0, 0.65, 1.28), (1.8, 2.2, 1.1), count=88, seed=13, color=(1.0, 0.94, 0.84), emission=0.22, col=col, total_frames=tf)
    for ob in list(motes.get("layers", ())): SA.keyframe_visibility(ob, [(1, b2b0 - 1), (b2b1 + 1, b4b0 - 1), (b5_1 + 1, tf)], total_frames=tf)

    if (l_lamp := bpy.data.objects.get("L_P13_DeskLampWarm")) is not None:
        _rekey_energy(l_lamp, ((1, 20.0), (b4b0 - 1, 20.0), (b4b0, 0.0), (b4b1, 0.0), (b4b1 + 1, 20.0), (1236, 20.0), (1237, 0.0), (tf, 0.0)))
    if (l_hr := bpy.data.objects.get("L_P13_HeroRim")) is not None: V5KIT._cap_energy(l_hr, 22.0, SA)
    if (l_pr := bpy.data.objects.get("L_P13_Beat6BPackRim")) is not None and l_pr.data:
        zw = Vector(zip_world); l_pr.location = Vector((0.88, min(2.24, zw.y + 0.52), zw.z + 0.24))
        l_pr.rotation_euler = (zw - l_pr.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        _rekey_energy(l_pr, ((1, 0.0), (1236, 0.0), (1237, 30.0), (tf, 30.0)))
    V5KIT._remove_light(bpy, "L_P13_SlugRim")
    if (slug_o := bpy.data.objects.get("P13_Shell3_TrappedPancakeSlug")) is not None:
        ld_s = bpy.data.lights.new("L_P13_SlugRim_Data", type="AREA"); ld_s.shape, ld_s.size, ld_s.energy = "SQUARE", 0.14, 0.0
        if hasattr(ld_s, "spread"): ld_s.spread = math.radians(78.0)
        lo_s = bpy.data.objects.new("L_P13_SlugRim", ld_s); lo_s.location = Vector((0.20, float(C.Y_STACK_BACK) + 0.24, float(C.Z_LINE) + 0.14))
        lo_s.rotation_euler = (Vector((0.0, float(C.Y_STACK_BACK) + 0.015, float(C.Z_LINE))) - lo_s.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo_s.visible_camera = lo_s.visible_transmission = False; col.objects.link(lo_s)
        ll_s = V5KIT._reset_ll_col(bpy, "LL_P13_SlugOnly", [slug_o])
        if hasattr(lo_s, "light_linking"): lo_s.light_linking.receiver_collection = ll_s
        _rekey_energy(lo_s, ((1, 0.0), (1094, 0.0), (1095, 0.78), (1236, 0.78), (1237, 0.0), (tf, 0.0)))
        SA.keyframe_visibility(lo_s, [(1095, 1236)], total_frames=tf)

    for lnm, cap_w in (("L_P13_XRayMicroKey", 1.15), ("L_P13_XRayMicroRim", 0.62), ("L_P13_XRayFacadeSoftbox", 0.55)):
        if (lx := bpy.data.objects.get(lnm)) is not None: V5KIT._cap_energy(lx, cap_w, SA)
    for lnm, e_full, e_4b in (("L_P13_BulletGoldKey", 1.60, 0.42), ("L_P13_BulletTopStrip", 1.30, 0.34), ("L_P13_BulletCoolRim", 0.90, 0.26)):
        if (lb := bpy.data.objects.get(lnm)) is not None:
            _rekey_energy(lb, ((1, e_full), (b4b0 - 1, e_full), (b4b0, e_4b), (b4b1, e_4b), (b4b1 + 1, e_full), (tf, e_full)))

    kmap = {
        "L_P13_DeskLampWarm": 2800.0, "L_P13_AfternoonSun": 4800.0, "L_P13_HeroKey": 5200.0, "L_P13_WindowDayFill": 6400.0,
        "L_P13_WindowMullionGobo": 6400.0, "L_P13_StudioFill": 6200.0, "L_P13_WallBounceNegXY": 4200.0, "L_P13_HeroRim": 7200.0,
        "L_P13_Beat6BPackRim": 6400.0, "L_P13_Beat6BFloorRim": 5600.0, "L_P13_PackSmoke_VolumetricBeam": 5600.0,
        "L_P13_GunKey": 3200.0, "L_P13_GunRim": 6600.0, "L_P13_GlockSpecStrip": 5400.0, "Light_P13_MuzzleFlash": 2400.0,
        "Light_P13_LiPoFire": 2500.0, "L_P13_V4_LiPoMacroFlare": 2500.0, "Light_P13_ShortSpark": 3400.0, "L_P13_SlugRim": 3400.0,
        "L_P13_XRayMicroKey": 5200.0, "L_P13_XRayMicroRim": 3400.0, "L_P13_XRayFacadeSoftbox": 5600.0,
        "L_P13_BulletGoldKey": 3400.0, "L_P13_BulletTopStrip": 5600.0, "L_P13_BulletCoolRim": 6800.0, "V5_EyeCatchlight": 5800.0,
    }
    lock = V5KIT.apply_v5_lighting_and_optics_lock(
        scene, col, hero_head_xyz=(0.0, 1.24, 1.42), cool_rim_pos=(1.15, 1.85, 1.88),
        beam_light_names=beam_names, kelvin_map=kmap, gobo_exclude_hero_names=("L_P13_WindowMullionGobo",),
        xray_window=C.BEATS["4B_XRAY_FLATTEN"], total_frames=tf, mode="cinema",
        look="AgX - Medium High Contrast", samples=int(samples), cool_rim_energy=16.0, cool_rim_kelvin=7200.0,
    )
    scene.view_settings.exposure = 0.0
    if hasattr(scene, "cycles"): scene.cycles.sample_clamp_indirect, scene.cycles.sample_clamp_direct = 6.0, 10.0
    return {"portal": ob_p.name, "gobo": gobo.name, "shaft": shaft.name, "dust": motes["count"], "lock": lock}


def apply_p13_v5_upgrade(scene: Any, col: Any, C: Any, ctx: dict[str, Any], samples: int = 36) -> dict[str, Any]:
    """Master S3-13 V5 pipeline: floor Ransom-Rest, decals/metals, Beat-5 dome+slug, Beat-6B+RB, V5 Hero, R3 polish & Optics."""
    import p13_r3_polish as R3
    env_root, lap_info, gun_info, hero_info, tf = ctx.get("env_root"), ctx["laptops"], ctx["gun"], ctx["hero"], int(C.TOTAL_FRAMES)
    f_st0, f_xr0, f_xr1 = int(C.BEATS["3_THREE_LAPTOP_STACK"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][1])

    if (old_r := gun_info.get("ballistic_rest") or bpy.data.objects.get("Prop_P13_BallisticRest")) is not None:
        old_r.animation_data_clear(); old_r.hide_render = old_r.hide_viewport = True
    gun_root = gun_info.get("gun_root") or gun_info.get("glock_root")
    gun_res = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])], mode="ransom_rest", table_z=0.0, hide_after_frame=int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))
    if (th := gun_res.get("trigger_hook")) is not None and th.type == "MESH":
        for v in th.data.vertices:
            if v.co.z < -0.004: v.co.z -= 0.014
        th.data.update()
    if (rb := gun_res.get("base")) is not None and rb.type == "MESH":
        for v in rb.data.vertices:
            if v.co.z > -0.065:
                t = SA.smoothstep(-0.065, -0.015, float(v.co.z)); v.co.z += 0.0040 * t; v.co.x -= 0.0030 * t
        rb.data.update()
    gun_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2B_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]]
    for m in gun_res.get("meshes", ()): SA.keyframe_visibility(m, gun_wins, total_frames=tf)

    dec_met = _upgrade_metals_and_decals_v5(col, lap_info, C)
    pack_fx = V4UP._upgrade_beat6b_comedy_ending(scene, col, hero_info, lap_info, C)
    _orig_dome_fix, _orig_bake = V4UP._fix_shell3_smooth_bulge, V4UP.V4PHYS.bake_v4_physics
    def _fast_bake(sc: Any = None, frame_start: int = 1, frame_end: int = 1500) -> None:
        import studio_physics as SPHYS
        s0 = sc or scene; rb_col = s0.rigidbody_world.collection if s0.rigidbody_world else None
        keep = set(rb_col.objects) if rb_col else set()
        for o in list(keep):
            while (o := o.parent) is not None: keep.add(o)
        unlinked = []
        for c in [s0.collection, *s0.collection.children_recursive]:
            for o in list(c.objects):
                if o not in keep: c.objects.unlink(o); unlinked.append((c, o))
        try:
            SPHYS.setup_rigidbody_world(frame_start=frame_start, frame_end=frame_end, substeps_per_frame=4, solver_iterations=10)
            SPHYS.bake_all_simulations(frame_start=frame_start, frame_end=frame_end)
            s0.frame_set(frame_start); bpy.context.view_layer.update()
        finally:
            for c, o in unlinked: c.objects.link(o)
    V4UP._fix_shell3_smooth_bulge, V4UP.V4PHYS.bake_v4_physics = (lambda *a, **kw: 1), _fast_bake
    try: phys_res = V4UP._build_v4_physics_shatter_and_smoke(scene, col, lap_info, gun_info, C, pack_fx["zip_world"])
    finally: V4UP._fix_shell3_smooth_bulge, V4UP.V4PHYS.bake_v4_physics = _orig_dome_fix, _orig_bake

    FIX.set_vis_clean(bpy.data.objects.get("P13_Shell3_SolidDomePlate"), [(f_st0, f_xr0 - 1), (f_xr1 + 1, 1236)], tf)
    FIX.set_vis_clean(bpy.data.objects.get("P13_Shell3_StarCrackPlate"), [(1095, 1236)], tf); FIX.set_vis_clean(bpy.data.objects.get("P13_Shell3_TrappedPancakeSlug"), [(1095, 1236)], tf)
    FIX.set_vis_clean(gun_info.get("bullet"), [(2, int(C.EV["rewind_end"])), (int(C.EV["shot2_fire"]), f_xr1)], tf); FIX.set_vis_clean(gun_info.get("bullet_mushroom_lip"), [(int(C.EV["stack_entry"]) + 16, f_xr1)], tf)
    bcam_wins = [(22, int(C.BEATS["1A_GLOCK_MACRO"][1])), (int(C.EV["bullet_cam_2"]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))]
    mf_wins = [(int(C.EV["shot1_fire"]), int(C.EV["shot1_fire"]) + 3), (int(C.EV["shot2_fire"]), int(C.EV["shot2_fire"]) + 3)]
    glock_kit = V5KIT.apply_v5_glock_and_bullet_kit(scene, col, gun_info, bullet_cam_windows=bcam_wins, muzzle_flash_frames=mf_wins, total_frames=tf, prefix="P13")
    for mnm, is_out in (("Mat_P13_Muzzle2Core", False), ("Mat_P13_Muzzle2Outer", True)):
        if (fm := bpy.data.materials.get(mnm)) is not None: V5KIT._upgrade_muzzle_fire_mat(fm, gun_info.get("muzzle_root"), is_out, SA)
    shimmer = V4CIN.replace_cyan_rewind_rings_with_optical_shimmer(scene); rig = hero_info["rig"]
    V4CHAR.add_v4_living_micro_motion(rig, start_frame=1, end_frame=tf, breath_amp=0.80, intensity=0.58, seed=13); SA.set_fcurve_interp(rig, "CONSTANT", frames=(774, 1236))
    hero_flat = {**(hero_info.get("parts") or {}), **hero_info}
    char_st = V5CHAR.apply_v5_character_master(hero_flat, archetype="rugged_espresso_3day", wardrobe_style="sleep_henley", wet_tzone=0.06, eye_target_obj=scene.camera)
    if (sh_o := hero_flat.get("shirt")) is not None and sh_o.type == "MESH" and not sh_o.get("_p13_v5_cuff_ease"):
        me_s = sh_o.data; co_s = np.empty(len(me_s.vertices) * 3, np.float32); me_s.vertices.foreach_get("co", co_s); co_s = co_s.reshape(-1, 3)
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            b_lo, b_wr = rig.data.bones.get(f"lowerarm02.{s}"), rig.data.bones.get(f"wrist.{s}")
            if b_lo is None or b_wr is None: continue
            p0, p1 = np.array(b_lo.head_local, np.float32), np.array(b_wr.head_local, np.float32)
            ax_v = (p1 - p0) / max(1e-6, float(np.linalg.norm(p1 - p0))); d_a = co_s - p0; t_a = d_a @ ax_v; mc = ((co_s[:, 0] * sgn) > 0.39) & (t_a > 0.02)
            if np.any(mc):
                prj = t_a[mc, None] * ax_v; rv = d_a[mc] - prj; rr = np.linalg.norm(rv, axis=1); wc = np.clip((t_a[mc] - 0.02) / 0.08, 0.0, 1.0); wc = wc * wc * (3.0 - 2.0 * wc)
                co_s[mc] = p0 + prj + rv * ((rr + 0.0042 * wc) / np.maximum(rr, np.float32(1e-6)))[:, None]
        me_s.vertices.foreach_set("co", co_s.reshape(-1)); me_s.update(); sh_o["_p13_v5_cuff_ease"] = True
        for m in sh_o.modifiers:
            if m.type == "SOLIDIFY": m.offset = 1.0
    b1c, b2b, b4b, b5 = (C.BEATS[k] for k in ("1C_LAPTOP2_BATTERY_SLICE", "2B_REWIND_TRACK", "4B_XRAY_FLATTEN", "5_SHELL3_DENT_TRAP"))
    hero_wins = [(1, int(b1c[0]) - 1), (int(b1c[1]) + 1, int(b2b[0]) - 1), (int(b2b[1]) + 1, int(b4b[0]) - 1), (int(b5[1]) + 1, tf)]
    vis_set = {o for o in ([rig, hero_info.get("body"), hero_info.get("eyes")] + list(rig.children_recursive) + [v for v in (hero_info.get("parts") or {}).values() if isinstance(v, bpy.types.Object)] + list((hero_info.get("parts") or {}).get("tear_meniscus") or ())) if o is not None}
    for o in vis_set:
        if any(t in o.name.lower() for t in _PERM_HIDE_V5): o.animation_data_clear(); o.hide_render = o.hide_viewport = True
        else: FIX.set_vis_clean(o, hero_wins, tf)
    import p13_r4_fixes as R4
    r3_st = R3.apply_p13_r3_polish(scene, col, C, ctx, pack_fx, hero_wins)
    arch_st, light_st = _setup_arch_env_and_fg_bokeh(scene, col, C, env_root), _setup_v5_lighting_and_xray(scene, col, C, pack_fx["zip_world"], samples=samples)
    r4_st, hyg_st = R4.apply_p13_r4_fixes(scene, col, C, ctx, pack_fx), V5KIT.sanitize_v5_pbr_hygiene(scene)
    active_comp = getattr(scene, "compositing_node_group", None)
    for ng in list(bpy.data.node_groups):
        if ng.bl_idname == "CompositorNodeTree" and ng != active_comp and ng.users == 0: bpy.data.node_groups.remove(ng)
    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[V5 S3-13 R4 PASS] mount={len(gun_res.get('meshes', ()))} | metals={dec_met['metals_v5']} | glock={glock_kit['glock_mats']} | r4={r4_st} | hyg={hyg_st}", flush=True)
    return {"gun": gun_res, "decals_metals": dec_met, "pack_fx": pack_fx, "physics": phys_res, "glock_kit": glock_kit, "shimmer": shimmer, "character": char_st, "r3": r3_st, "r4": r4_st, "arch": arch_st, "lighting": light_st, "hygiene": hyg_st}
