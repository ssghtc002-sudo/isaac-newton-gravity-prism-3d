"""p13_v6_upgrade.py — S3-13 Wave-2 V6 Overhaul: Silver MacBooks, 5200K Lighting, Full-Shell X-Ray, 0 Blue & Headshot (<=340L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import goyal_hero_rig_facs as hero_facs, p13_hero_acting as ACT, p13_v4_fixes as FIX  # noqa: E402
import studio_animation as SA, studio_v6_cinema as V6  # noqa: E402

_OLD_6B_HIDE = ("hoistpack", "hoist_pack", "hoist_backpack", "hoist_zipper", "shoulderstrap", "canvasstrap", "openzipperslot", "packsmoke", "straykeycap", "herowaistbelt", "beat6bpackrim", "beat6bfloorrim", "beat6bbootrim")
_DESK_KEEP = ("WorkbenchTop", "BenchApron", "BenchLeg", "BenchFoot", "BenchCrossbar", "BenchModesty", "BenchPlinth", "BenchSide", "DeskLamp", "Notepads", "BooksLeft", "CeramicMug", "Calipers", "office_notepads", "book_encyclopedia", "Arch_Cord")

def _iter_fc(id_blk: Any) -> list[Any]:
    ad = getattr(id_blk, "animation_data", None)
    return list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))) if (ad and ad.action) else []

def _clear_fcurves(id_blk: Any, paths: tuple[str, ...] | None = None, f_min: float | None = None) -> None:
    for fc in _iter_fc(id_blk):
        if paths is not None and not any(fc.data_path == p or fc.data_path.endswith(p) for p in paths): continue
        for kp in reversed(list(fc.keyframe_points)):
            if f_min is None or kp.co.x >= float(f_min) - 0.1: fc.keyframe_points.remove(kp)

def _perm_hide(obj: Any, recursive: bool = True) -> None:
    if obj is None: return
    for o in ([obj, *obj.children_recursive] if recursive else [obj]):
        o.animation_data_clear()
        if o.type == "LIGHT" and o.data: o.data.animation_data_clear(); o.data.energy = 0.0
        V6._hide_permanently(o)

def _rekey_energy(lo: Any, keys: tuple[tuple[int, float], ...], interp: str = "CONSTANT") -> None:
    if lo is None or lo.data is None: return
    _clear_fcurves(lo.data, ("energy",))
    for fr, en in keys: lo.data.energy = float(en); lo.data.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(lo.data, interp, data_paths=("energy",))

def _set_light_kelvin(lo: Any, kelvin: float, rgb: tuple[float, float, float]) -> None:
    if lo is None or lo.data is None: return
    _clear_fcurves(lo.data, ("color", "temperature")); lo.data.color = rgb
    if hasattr(lo.data, "use_temperature"): lo.data.use_temperature, lo.data.temperature = True, min(5600.0, float(kelvin))

def _build_silver_macbook_alu(mat: Any, env_root: Any, rgb: tuple[float, float, float], metal: float = 0.90, rough: float = 0.22, aniso: float = 0.42, bevel_r: float = 0.0012, ao_lo: float = 0.86) -> Any:
    """Sleek brushed Apple Silver MacBook Pro anodized aluminum with chamfered bevel edges & zero dark crush."""
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, mp, ns, rmr, ao, amr, cmx, bv, bmp, tan = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeBevel", "ShaderNodeBump", "ShaderNodeTangent"))
    if env_root is not None: tc.object = env_root
    mp.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = (24.0, 320.0, 320.0), 3.5, 6.0, 0.55
    rmr.clamp, rmr.inputs["From Min"].default_value, rmr.inputs["From Max"].default_value, rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = True, 0.25, 0.78, max(0.10, rough - 0.025), min(0.45, rough + 0.025)
    ao.samples, ao.inputs["Distance"].default_value, amr.clamp, amr.inputs["From Min"].default_value, amr.inputs["From Max"].default_value, amr.inputs["To Min"].default_value, amr.inputs["To Max"].default_value = 8, 0.032, True, 0.0, 1.0, ao_lo, 1.0
    cmx.data_type, cmx.blend_type, cmx.clamp_factor, cmx.inputs[0].default_value, cmx.inputs[6].default_value = "RGBA", "MULTIPLY", True, 1.0, (*rgb, 1.0)
    bv.samples, bv.inputs["Radius"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 4, bevel_r, 0.020, 0.00012
    tan.direction_type, tan.axis, bs.inputs["Metallic"].default_value = "RADIAL", "Z", metal
    for k, v in (("Anisotropic", aniso), ("Specular IOR Level", 0.55), ("Coat Weight", 0.05), ("Coat Roughness", 0.14)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    if "Specular Tint" in bs.inputs:
        st = bs.inputs["Specular Tint"]; st.default_value = (0.96, 0.97, 0.98, 1.0) if hasattr(st.default_value, "__len__") else 1.0
    for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], rmr.inputs["Value"]), (rmr.outputs["Result"], bs.inputs["Roughness"]), (ao.outputs["AO"], amr.inputs["Value"]), (amr.outputs["Result"], cmx.inputs[7]), (cmx.outputs[2], bs.inputs["Base Color"]), (bv.outputs["Normal"], bmp.inputs["Normal"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (tan.outputs["Tangent"], bs.inputs["Tangent"]), (bs.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat

def _restyle_silver_macbooks(lap_info: dict[str, Any], env_root: Any) -> dict[str, int]:
    """Restyle ALL laptop shells/lids/unibodies to sleek bright Silver MacBook aluminum + dark island keyboard contrast."""
    specs = (
        ("Mat_P13_CNC_Aluminum", (0.82, 0.84, 0.86), 0.90, 0.22, 0.42, 0.0012, 0.86),
        ("Mat_P13_DarkBrushedAlu", (0.76, 0.78, 0.81), 0.90, 0.24, 0.38, 0.0010, 0.82),
        ("Mat_P13_TornAluminum", (0.86, 0.88, 0.90), 0.94, 0.18, 0.35, 0.0005, 0.88),
        ("Mat_P13_AluSpall", (0.86, 0.88, 0.90), 0.94, 0.18, 0.35, 0.0004, 0.88),
        ("Mat_P13_DarkAnodized", (0.024, 0.026, 0.030), 0.58, 0.28, 0.28, 0.0008, 0.72),
        ("Mat_P13_SlugCopper", (0.90, 0.48, 0.18), 0.96, 0.20, 0.45, 0.0004, 0.82),
    )
    restyled, forced = 0, 0
    for mnm, rgb, met, rgh, ani, br, ao_lo in specs:
        if (m := bpy.data.materials.get(mnm)) is not None: _build_silver_macbook_alu(m, env_root, rgb, met, rgh, ani, br, ao_lo); restyled += 1
    if (m_alu := bpy.data.materials.get("Mat_P13_CNC_Aluminum")) is not None:
        for lap in list(lap_info.get("shot1_laptops") or ()) + list(lap_info.get("stack_laptops") or ()):
            for ch in lap.children_recursive:
                if ch.type != "MESH" or any(k in ch.name.lower() for k in ("machined", "kbddeck", "lipo", "tear", "entry", "dome", "star", "slug")): continue
                for sl in ch.material_slots:
                    mn = sl.material.name.lower() if sl.material else ""
                    if not any(k in mn for k in ("screen", "key", "dark", "rubber", "pcb", "lipo", "copper", "glass", "scorch")): sl.material = m_alu; forced += 1
        if (dome := bpy.data.objects.get("P13_Shell3_SolidDomePlate")) is not None and dome.material_slots: dome.material_slots[0].material = m_alu
    if (mk := bpy.data.materials.get("Mat_P13_V5_LaptopKeyboard")) is not None and mk.node_tree:
        if (bs := next((n for n in mk.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None: bs.inputs["Base Color"].default_value = (0.014, 0.015, 0.018, 1.0)
    return {"silver_mats": restyled, "forced_slots": forced}

def _upgrade_macbook_studio_lighting(col: Any, lap_info: dict[str, Any], C: Any) -> dict[str, int]:
    """5200K-5400K MacBook softboxes light-linked ONLY to laptops/dock/bag + 0.25x Beat-4B dimming (1.0x at f828/f1026)."""
    tf = int(C.TOTAL_FRAMES)
    ll_col = bpy.data.collections.get("LL_V6_SilverMacBooks") or bpy.data.collections.new("LL_V6_SilverMacBooks")
    for o in list(ll_col.objects): ll_col.objects.unlink(o)
    roots = list(lap_info.get("shot1_laptops") or ()) + list(lap_info.get("stack_laptops") or ()) + list(lap_info.get("shot1_tears") or ()) + list(lap_info.get("stencils") or ())
    for k in ("backpack_shot1", "cradle", "lipo_bay", "lipo_slice", "shell3_dent_obj", "shell3_split_obj", "shell3_slug_obj"):
        if (ob := lap_info.get(k)) is not None: roots.append(ob)
    lap_objs = {ch for rt in roots if rt is not None for ch in [rt, *rt.children_recursive] if ch.type in ("MESH", "FONT")}
    for ob in bpy.data.objects:
        if ob.type in ("MESH", "FONT") and (ob.name in ("P13_Shell3_SolidDomePlate", "P13_Shell3_StarCrackPlate", "P13_Shell3_TrappedPancakeSlug", "Hero_P13_XRay_OuterFacade", "Hero_P13_XRay_LaptopCrossSection", "Hero_P13_XRay_BoreTunnel", "Hero_P13_XRay_PlatePetals", "P13_Lap1_Tear", "P13_Lap2_Tear") or ob.name.startswith(("Hero_P13_XRay_AlumShaving_", "V4_P13_Lap3KeyChip", "V4_P13_Lap3_FracPlate_Shard"))):
            lap_objs.add(ob)
    for ob in lap_objs: ll_col.objects.link(ob)

    def _x4b_keys(e_main: float, e_4b: float | None = None) -> tuple[tuple[int, float], ...]:
        eb = round(e_main * 0.25, 4) if e_4b is None else float(e_4b)
        return ((1, e_main), (828, e_main), (829, eb), (1025, eb), (1026, e_main), (tf, e_main))

    def _mk_area(nm: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], sx: float, sy: float, spr: float, kv: float, rgb: tuple[float, float, float], e_main: float, v_diff: bool) -> Any:
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", sx, sy, rgb, e_main
        if hasattr(ld, "spread"): ld.spread = math.radians(spr)
        if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature = True, kv
        lo = bpy.data.objects.new(nm, ld); lo.location, lo.rotation_euler = Vector(loc), (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera, lo.visible_glossy, lo.visible_diffuse = False, True, v_diff
        if hasattr(lo, "visible_transmission"): lo.visible_transmission = False
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_col
        col.objects.link(lo); _rekey_energy(lo, _x4b_keys(e_main)); return lo

    new_l = [
        _mk_area("L_V6_MacBookOverheadSoftbox", (0.06, 0.42, 1.98), (0.0, 0.78, 1.08), 1.35, 0.90, 78.0, 5200.0, (1.00, 0.96, 0.90), 115.0, True),
        _mk_area("L_V6_MacBookFront34Key", (-0.66, -0.14, 1.46), (0.0, 0.76, 1.08), 1.05, 0.78, 74.0, 5200.0, (1.00, 0.96, 0.91), 95.0, True),
        _mk_area("L_V6_MacBookSilverEdgeRim", (-0.68, 1.32, 1.52), (0.0, 0.78, 1.08), 0.82, 0.58, 76.0, 5400.0, (1.00, 0.98, 0.94), 78.0, True),
        _mk_area("L_V6_MacBookTopEdgeKicker", (0.76, 0.36, 1.68), (0.0, 0.76, 1.14), 0.90, 0.28, 62.0, 5400.0, (1.00, 0.98, 0.95), 58.0, False),
    ]
    for lnm, kv, rgb, keys in (
        ("L_P13_HeroKey", 5200.0, (1.00, 0.96, 0.90), _x4b_keys(24.0)), ("L_P13_WindowDayFill", 5500.0, (1.00, 0.98, 0.95), _x4b_keys(34.0)),
        ("L_P13_StudioFill", 5400.0, (1.00, 0.97, 0.94), _x4b_keys(14.0)), ("L_P13_AfternoonSun", 4900.0, (1.00, 0.93, 0.82), _x4b_keys(1.15)),
        ("L_P13_WallBounceNegXY", 4200.0, (0.98, 0.93, 0.86), _x4b_keys(18.0)), ("L_P13_GunKey", 3400.0, (1.00, 0.93, 0.82), _x4b_keys(7.5)),
        ("L_P13_GunRim", 5400.0, (1.00, 0.97, 0.94), _x4b_keys(18.0)),
        ("L_P13_HeroRim", 5400.0, (1.00, 0.97, 0.93), ((1, 22.0), (198, 22.0), (199, 0.0), (468, 0.0), (469, 22.0), (828, 22.0), (829, 5.5), (1025, 5.5), (1026, 22.0), (tf, 22.0))),
        ("L_V5_HeroCoolRim", 5400.0, (1.00, 0.97, 0.94), _x4b_keys(14.0, 0.0)), ("L_P13_DeskLampWarm", 2800.0, (1.00, 0.72, 0.42), _x4b_keys(20.0, 0.0)),
        ("L_P13_WindowMullionGobo", 5500.0, (1.00, 0.98, 0.95), _x4b_keys(44.0, 0.0)),
    ):
        if (lo := bpy.data.objects.get(lnm)) is not None: _set_light_kelvin(lo, kv, rgb); _rekey_energy(lo, keys)
    if (l_sl := bpy.data.objects.get("L_P13_SlugRim")) is not None:
        _set_light_kelvin(l_sl, 3400.0, (1.0, 0.82, 0.60)); _rekey_energy(l_sl, ((1, 0.0), (1094, 0.0), (1095, 1.25), (tf, 1.25))); FIX.set_vis_clean(l_sl, [(1095, tf)], tf)
    return {"macbook_lights": len(new_l), "ll_objs": len(lap_objs)}

def _upgrade_fullframe_xray_teardown(scene: Any, col: Any, gun_info: dict[str, Any], C: Any) -> dict[str, Any]:
    """Full-shell cool slate-silver X-ray + deep PCB/heatpipes/Li-Po + rich burnished-copper bullet & <=12W bullet-only rim."""
    tf, (b4b0, b4b1) = int(C.TOTAL_FRAMES), C.BEATS["4B_XRAY_FLATTEN"]
    killed = V6.kill_circular_xray_lens(scene, extra_keys=("titaniumbezel", "opticrim", "opticalglass", "xray_titanium", "xray_optic"))
    m_shell = V6.make_full_shell_xray_material("Mat_V6_MacBook_FullShellXRay", tint_rgb=(0.36, 0.38, 0.42), edge_alpha=0.16, core_alpha=0.015)
    m_seam = V6.make_full_shell_xray_material("Mat_V6_MacBook_FullShellXRaySeam", tint_rgb=(0.30, 0.32, 0.36), edge_alpha=0.20, core_alpha=0.020)
    if (fac := bpy.data.objects.get("Hero_P13_XRay_OuterFacade")) is not None and fac.data:
        fac.data.materials.clear(); fac.data.materials.append(m_shell); fac.data.materials.append(m_seam)

    unclipped = 0
    for mat in bpy.data.materials:
        if not mat.name.startswith("Mat_P13_XRay_") or not (mat.use_nodes and mat.node_tree): continue
        for nd in mat.node_tree.nodes:
            if nd.type == "MAP_RANGE" and 0.025 <= float(nd.inputs["From Min"].default_value) <= 0.050 and 0.025 <= float(nd.inputs["From Max"].default_value) <= 0.055 and float(nd.inputs["To Min"].default_value) > 0.5 and float(nd.inputs["To Max"].default_value) < 0.5:
                nd.inputs["To Min"].default_value = nd.inputs["To Max"].default_value = 1.0; unclipped += 1

    for mnm, (rgba, met, rgh) in {
        "Mat_P13_XRay_AlumPlate": ((0.48, 0.50, 0.54, 1.0), 0.94, 0.28), "Mat_P13_XRay_ShearedAlum": ((0.58, 0.60, 0.64, 1.0), 0.94, 0.24),
        "Mat_P13_XRay_BoreBevelRim": ((0.62, 0.64, 0.68, 1.0), 0.94, 0.22), "Mat_P13_XRay_GunmetalCurl": ((0.46, 0.48, 0.52, 1.0), 0.92, 0.26),
        "Mat_P13_XRay_CopperPipe": ((0.88, 0.38, 0.10, 1.0), 0.95, 0.18), "Mat_P13_XRay_ChassisBack": ((0.06, 0.065, 0.075, 1.0), 0.88, 0.38),
    }.items():
        if (m := bpy.data.materials.get(mnm)) is not None and m.node_tree:
            if (bs := next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
                if not bs.inputs["Base Color"].is_linked: bs.inputs["Base Color"].default_value = rgba
                bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = met, rgh
    for mnm, c6, c7, met, rgh in (
        ("Mat_P13_XRay_EmeraldPCB", (0.03, 0.30, 0.12, 1.0), (0.48, 0.34, 0.10, 1.0), 0.0, 0.42),
        ("Mat_P13_XRay_LiPoFoil", (0.14, 0.15, 0.17, 1.0), (0.045, 0.050, 0.058, 1.0), 0.35, 0.38),
    ):
        if (m := bpy.data.materials.get(mnm)) is not None and m.node_tree:
            for nd in m.node_tree.nodes:
                if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA": nd.inputs[6].default_value, nd.inputs[7].default_value = c6, c7
                elif nd.type == "BSDF_PRINCIPLED":
                    nd.inputs["Metallic"].default_value, nd.inputs["Roughness"].default_value = met, rgh
                    if "Emission Strength" in nd.inputs: nd.inputs["Emission Strength"].default_value = 0.0

    if (m_cu := bpy.data.materials.get("Mat_P13_BulletCopperHero")) is not None and m_cu.node_tree:
        for nd in m_cu.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and getattr(nd, "blend_type", "") == "MIX":
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.95, 0.36, 0.08, 1.0), (0.54, 0.17, 0.035, 1.0)
            elif nd.type == "BSDF_PRINCIPLED":
                nd.inputs["Metallic"].default_value = 0.98
                if not nd.inputs["Roughness"].is_linked: nd.inputs["Roughness"].default_value = 0.14
                else:
                    src = nd.inputs["Roughness"].links[0].from_node
                    if src.type == "MAP_RANGE": src.inputs["To Min"].default_value, src.inputs["To Max"].default_value = 0.12, 0.16

    for lnm, e_4b, sz, sy, kv, rgb, v_gl in (("L_P13_XRayMicroKey", 2.4, 0.24, 0.24, 5200.0, (1.00, 0.96, 0.90), True), ("L_P13_XRayMicroRim", 1.2, 0.22, 0.22, 3800.0, (1.00, 0.88, 0.72), True), ("L_P13_XRayFacadeSoftbox", 0.8, 0.44, 0.78, 5400.0, (1.00, 0.98, 0.95), False)):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data:
            lo.data.size, lo.visible_glossy = sz, v_gl
            if lo.data.shape == "RECTANGLE": lo.data.size_y = sy
            _set_light_kelvin(lo, kv, rgb); _rekey_energy(lo, ((1, 0.0), (828, 0.0), (829, e_4b), (1025, e_4b), (1026, 0.0), (tf, 0.0)))
    for lnm, ef, e4, kv, rgb in (("L_P13_BulletGoldKey", 1.80, 2.20, 3400.0, (1.00, 0.82, 0.56)), ("L_P13_BulletTopStrip", 1.50, 1.60, 5400.0, (1.00, 0.98, 0.95)), ("L_P13_BulletCoolRim", 1.00, 1.00, 5400.0, (1.00, 0.98, 0.94))):
        if (lb := bpy.data.objects.get(lnm)) is not None: _set_light_kelvin(lb, kv, rgb); _rekey_energy(lb, ((1, ef), (828, ef), (829, e4), (1025, e4), (1026, ef), (tf, ef)))

    if (old_br := bpy.data.objects.get("L_V6_XRayBulletRim")) is not None: bpy.data.objects.remove(old_br, do_unlink=True)
    if (trk := bpy.data.objects.get("VFX_P13_BulletTrackRoot")) is not None and (ll_b := bpy.data.collections.get("LL_P13_BulletOnly")) is not None:
        ld_br = bpy.data.lights.new("L_V6_XRayBulletRim_Data", type="AREA"); ld_br.shape, ld_br.size, ld_br.size_y, ld_br.color, ld_br.energy = "RECTANGLE", 0.10, 0.06, (1.00, 0.82, 0.54), 0.0
        if hasattr(ld_br, "spread"): ld_br.spread = math.radians(54.0)
        if hasattr(ld_br, "use_temperature"): ld_br.use_temperature, ld_br.temperature = True, 3600.0
        lo_br = bpy.data.objects.new("L_V6_XRayBulletRim", ld_br); lo_br.parent, lo_br.location = trk, Vector((0.18, -0.05, 0.16))
        lo_br.rotation_euler = (-lo_br.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo_br.visible_camera = lo_br.visible_diffuse = False; lo_br.visible_glossy = True
        if hasattr(lo_br, "light_linking"): lo_br.light_linking.receiver_collection = ll_b
        col.objects.link(lo_br); _rekey_energy(lo_br, ((1, 0.0), (828, 0.0), (829, 5.5), (1025, 5.5), (1026, 0.0), (tf, 0.0))); FIX.set_vis_clean(lo_br, [(829, 1025)], tf)

    if (bul := gun_info.get("bullet")) is not None:
        _clear_fcurves(bul, ("scale",), f_min=b4b0)
        for fr in sorted(set(range(b4b0, b4b1 + 1, 2)) | {b4b0, int(C.EV["stack_entry"]), int(C.EV["shell2_hit"]), b4b1}):
            fsx, fsy, fsz = C.bullet_flatten_scale_at(float(fr)); bul.scale = Vector((fsx * 1.55, fsy * 1.55, fsz * 1.55)); bul.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(bul, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",)); SA.set_fcurve_interp(bul, "CONSTANT", frames=(b4b0 - 1, b4b1), data_paths=("scale",))
    return {"killed_lens_objs": killed, "unclipped_nodes": unclipped}

def _purge_blue_and_lock_bulletcam(scene: Any, cam: Any, C: Any) -> dict[str, Any]:
    """Purge all blue/cyan VFX, hide rewind rings/streaks, clamp Kelvin<=5600K & lock Bullet-Cam f/7.1."""
    purge, extra_hid, kv_fix = V6.purge_all_blue_effects(scene), 0, 0
    for ob in list(bpy.data.objects):
        nm = ob.name.lower()
        if any(k in nm for k in ("rewindring", "rewindstreak", "rewindroot", "rewind_ring", "rewind_streak")): _perm_hide(ob, recursive=False); extra_hid += 1
        elif ob.type == "LIGHT" and ob.data:
            if hasattr(ob.data, "use_temperature") and ob.data.use_temperature and float(ob.data.temperature) > 5600.0: ob.data.temperature = 5500.0; kv_fix += 1
            if ob.data.color[2] > ob.data.color[0] * 1.08 and "sky" not in nm and "sun" not in nm: ob.data.color = (1.0, 0.97, 0.93); kv_fix += 1
    if (mc := bpy.data.materials.get("Mat_P13_MachCone")) is not None and mc.node_tree:
        for nd in mc.node_tree.nodes:
            if nd.type == "EMISSION": nd.inputs["Color"].default_value = (0.96, 0.95, 0.93, 1.0)

    bc_wins = [(22, int(C.BEATS["1A_GLOCK_MACRO"][1])), (int(C.EV["bullet_cam_2"]) - 1, int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))]
    if cam and cam.data:
        for fc in _iter_fc(cam.data):
            if fc.data_path == "dof.aperture_fstop":
                for kp in reversed(list(fc.keyframe_points)):
                    if any(a <= kp.co.x <= b for a, b in bc_wins): fc.keyframe_points.remove(kp)
        V6.enforce_bulletcam_target_visibility(cam, bc_wins, fstop=7.1, restore_fstop=6.3)
        for fr in (20, 73, 74, bc_wins[1][0] - 2, bc_wins[1][1] + 1, bc_wins[1][1] + 2):
            cam.data.dof.aperture_fstop = float(C.dof_fstop_at(fr)); cam.data.dof.keyframe_insert("aperture_fstop", frame=fr)
        SA.set_fcurve_interp(cam.data, "LINEAR", data_paths=("dof.aperture_fstop",)); SA.set_fcurve_interp(cam.data, "CONSTANT", frames=(72, bc_wins[1][1]), data_paths=("dof.aperture_fstop",))
    return {**purge, "extra_rewind_hid": extra_hid, "kelvin_clamped": kv_fix}

def _convert_head_quat_to_xyz(rig: Any, f_end: int) -> None:
    """Convert `head` bone quaternion fcurves (f1..f_end) to XYZ Euler so V6 headshot recoil keeps Beat 1-6A acting."""
    pb = rig.pose.bones.get("head") if rig else None
    if pb is None: return
    q_fcs = [fc for fc in _iter_fc(rig) if fc.data_path == 'pose.bones["head"].rotation_quaternion']
    if not q_fcs: pb.rotation_mode = "XYZ"; return
    kf_xs = sorted({int(round(kp.co.x)) for fc in q_fcs for kp in fc.keyframe_points if 1 <= kp.co.x <= f_end} | {1, f_end})
    by_i, samples, prev_e = {fc.array_index: fc for fc in q_fcs}, [], None
    for fr in kf_xs:
        q = Quaternion([by_i[i].evaluate(fr) if i in by_i else (1.0 if i == 0 else 0.0) for i in range(4)]).normalized()
        eu = q.to_euler("XYZ", prev_e) if prev_e is not None else q.to_euler("XYZ"); prev_e = eu.copy(); samples.append((fr, eu))
    _clear_fcurves(rig, ('pose.bones["head"].rotation_quaternion', 'pose.bones["head"].rotation_euler')); pb.rotation_mode = "XYZ"
    for fr, eu in samples: pb.rotation_euler = eu; pb.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=('pose.bones["head"].rotation_euler',)); SA.set_fcurve_interp(rig, "CONSTANT", frames=(774,), data_paths=('pose.bones["head"].rotation_euler',))

def _build_v6_headshot_finale(scene: Any, col: Any, ctx: dict[str, Any], cam: Any, C: Any) -> dict[str, Any]:
    """Cut old backpack tail, keep desk+3 silver MacBooks, center Beat 6B face (NDC X~0..+0.05) + crisp exiting bullet."""
    tf, f_shot, f_st0, (f_xr0, f_xr1), hid_old = int(C.TOTAL_FRAMES), int(C.EV["headshot_fire"]), int(C.BEATS["3_THREE_LAPTOP_STACK"][0]), C.BEATS["4B_XRAY_FLATTEN"], 0
    scene.frame_end = tf
    for ob in list(bpy.data.objects):
        if any(t in ob.name.lower() for t in _OLD_6B_HIDE): _perm_hide(ob, recursive=True); hid_old += 1
        elif any(t in ob.name for t in _DESK_KEEP):
            for ch in [ob, *ob.children_recursive]: FIX.set_vis_clean(ch, [(1, tf)], tf)
        elif ob.name.startswith(("V4_P13_Lap3KeyChip", "V4_P13_Lap3_FracPlate_Shard")): FIX.set_vis_clean(ob, [(1096, tf)], tf)
    if (st := bpy.data.objects.get("P13_Stack_Root")) is not None:
        for o in [st, *st.children_recursive]:
            FIX.set_vis_clean(o, [(1095, tf)] if o.name in ("P13_Shell3_StarCrackPlate", "P13_Shell3_TrappedPancakeSlug") else [(f_st0, f_xr0 - 1), (f_xr1 + 1, tf)], tf)
    if (fg := bpy.data.objects.get("V5_P13_FG_Bokeh")) is not None:
        FIX.set_vis_clean(fg, [C.BEATS["1B_BACKPACK_TWO_LAPTOPS"], C.BEATS["3_THREE_LAPTOP_STACK"], C.BEATS["6A_SURVIVE_RELIEF"]], tf)

    hero = ctx["hero"]; rig, body, base_pos = hero["rig"], hero["body"], tuple(hero["pose_info"]["base_pos"])
    _clear_fcurves(rig, f_min=1235)
    if body and body.data.shape_keys: _clear_fcurves(body.data.shape_keys, f_min=1235)
    for fc in _iter_fc(rig):
        for kp in fc.keyframe_points:
            if abs(kp.co.x - 1236.0) < 0.25: kp.interpolation = "BEZIER"
    scene.frame_set(1234); bpy.context.view_layer.update()
    rig.location, rig.rotation_mode, rig.rotation_euler = Vector(base_pos), "XYZ", Euler((0.0, 0.0, 0.0), "XYZ")
    rig.keyframe_insert("location", frame=1237); rig.keyframe_insert("rotation_euler", frame=1237)
    rig.location = Vector(base_pos) + Vector((-0.055, -0.055, 0.0))
    for fr_h in (f_shot, tf): rig.keyframe_insert("location", frame=fr_h); rig.keyframe_insert("rotation_euler", frame=fr_h)
    for pb in rig.pose.bones: pb.keyframe_insert("rotation_quaternion" if pb.rotation_mode == "QUATERNION" else "rotation_euler", frame=f_shot)
    _convert_head_quat_to_xyz(rig, f_shot)
    hs_res = V6.build_shocking_headshot_twist(scene, col, rig, C.HERO_HEAD_CENTER, f_shot=f_shot, f_end=tf, cam=cam)

    if (hb := bpy.data.objects.get("V6_Headshot_Bullet")) is not None:
        hp0, td = Vector(hs_res["head_pos"]), Vector(hs_res["travel_dir"])
        for fr_b, d_b in ((f_shot + 6, 0.22), (f_shot + 10, 0.32)):
            hb.location = hp0 + td * d_b; hb.keyframe_insert("location", frame=min(tf, fr_b))
        if (m_hb := bpy.data.materials.get("Mat_V6_HeroCopperBullet")) is not None and m_hb.node_tree:
            if (bs_hb := next((n for n in m_hb.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
                bs_hb.inputs["Base Color"].default_value, bs_hb.inputs["Metallic"].default_value, bs_hb.inputs["Roughness"].default_value = (0.95, 0.36, 0.08, 1.0), 0.98, 0.14
        if (l_hb := bpy.data.objects.get("L_V6_HeadBulletRim")) is not None and l_hb.data:
            ll_hb = bpy.data.collections.get("LL_V6_HeadshotBulletOnly") or bpy.data.collections.new("LL_V6_HeadshotBulletOnly")
            for o in list(ll_hb.objects): ll_hb.objects.unlink(o)
            ll_hb.objects.link(hb); l_hb.data.energy, l_hb.data.color = 10.0, (1.00, 0.84, 0.56)
            if hasattr(l_hb, "light_linking"): l_hb.light_linking.receiver_collection = ll_hb

    pq: dict[str, Any] = {}
    f_relf = {"FACS_Smile_Big": 0.34, "FACS_Smirk_Cheeky": 0.28, "FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_BrowUp_Inner": 0.16}
    f_shk = {"FACS_BrowUp_Inner": 0.88, "FACS_BrowUp_Outer": 0.72, "FACS_JawOpen_Gasp": 0.78, "FACS_NeckTension": 0.86, "FACS_NostrilFlare": 0.56, "FACS_EyeWide_L": 0.10, "FACS_EyeWide_R": 0.10}
    f_stn = {"FACS_BrowUp_Inner": 0.76, "FACS_BrowUp_Outer": 0.60, "FACS_JawOpen_Gasp": 0.62, "FACS_NeckTension": 0.72, "FACS_NostrilFlare": 0.42, "FACS_EyeWide_L": 0.08, "FACS_EyeWide_R": 0.08}
    for fr, facs, (sx, sy, sz), nk, jaw, ep, lu in (
        (f_shot, f_relf, (2.2, 0.0, 0.0), (1.5, 0.0, 1.5), 0.6, 9.8, 0.8), (f_shot + 4, f_shk, (-2.6, 0.9, -1.4), (-2.2, 1.1, -1.4), 6.8, 4.5, 0.4),
        (f_shot + 10, f_shk, (-4.4, 1.4, -2.2), (-3.4, 1.8, -2.0), 10.8, 2.0, 0.4), (f_shot + 26, f_stn, (-3.2, 1.0, -1.6), (-2.5, 1.3, -1.5), 8.6, 3.0, 0.6),
        (f_shot + 48, f_stn, (-2.6, 0.9, -1.3), (-2.0, 1.1, -1.2), 7.8, 3.5, 0.8), (tf, f_stn, (-2.4, 0.8, -1.2), (-1.8, 1.0, -1.1), 7.4, 3.8, 0.8),
    ):
        for bn, rx, ry, rz in (("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28, sy * 0.25, sz * 0.25), ("spine03", sx * 0.26, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18, sy * 0.20, sz * 0.20), ("neck01", *nk), ("jaw", jaw, 0.0, 0.0), ("eye.L", ep, 0.0, -2.0), ("eye.R", ep, 0.0, -0.4), ("orbicularis03.L", lu, 0.0, 0.0), ("orbicularis03.R", lu, 0.0, 0.0)):
            ACT._set_q(rig, bn, rx, ry, rz, fr, pq)
        hero_facs.keyframe_facs_values(body, {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(774, 1237))
    if body and body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    if (l_eye := bpy.data.objects.get("L_P13_EyeCatchlight")) is not None:
        _clear_fcurves(l_eye, f_min=1236.5); el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
        for fr in (1237, f_shot, f_shot + 10, f_shot + 30, tf):
            scene.frame_set(fr); bpy.context.view_layer.update()
            em = ((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5 if (el and er) else Vector(C.HERO_EYES_WORLD)
            cloc, ctgt = Vector(C.camera_pose_tuple(fr)[0]), Vector(C.camera_pose_tuple(fr)[1])
            vc, cf = (cloc - em).normalized(), (ctgt - cloc).normalized()
            cr = cf.cross(Vector((0.0, 0.0, 1.0))).normalized(); cu = cr.cross(cf).normalized()
            n10 = (vc - 0.22 * cr + 0.26 * cu).normalized(); ldir = (2.0 * n10.dot(vc) * n10 - vc).normalized()
            l_eye.location, l_eye.rotation_euler = em + ldir * 0.65, (em - (em + ldir * 0.65)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            l_eye.keyframe_insert("location", frame=fr); l_eye.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(l_eye, "CONSTANT", frames=(1237,))
    return {"hid_old_6b": hid_old, "headshot": hs_res}

def apply_p13_v6_upgrade(scene: Any, col: Any, C: Any, ctx: dict[str, Any], cam: Any = None) -> dict[str, Any]:
    """Master S3-13 Wave-2 V6 Overhaul: Silver MacBooks + 5200K Lighting + Full-Shell X-Ray + 0 Blue + Headshot Twist."""
    cam = cam or scene.camera; scene.frame_end = int(C.TOTAL_FRAMES)
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 28)
    if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    mac_st, lgt_st = _restyle_silver_macbooks(ctx["laptops"], ctx.get("env_root")), _upgrade_macbook_studio_lighting(col, ctx["laptops"], C)
    xr_st, bl_st = _upgrade_fullframe_xray_teardown(scene, col, ctx["gun"], C), _purge_blue_and_lock_bulletcam(scene, cam, C)
    fin_st = _build_v6_headshot_finale(scene, col, ctx, cam, C)
    audit = V6.audit_v6_scene(scene, f_bulletcam=42, f_xray=930, f_headshot=int(C.EV["headshot_fire"]))
    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[V6 S3-13 PASS={audit['passed']}] silver={mac_st} | light={lgt_st} | xray={len(xr_st['killed_lens_objs'])}/{xr_st['unclipped_nodes']} | blue={bl_st} | audit={audit}", flush=True)
    return {"silver": mac_st, "lighting": lgt_st, "xray": xr_st, "blue_cam": bl_st, "finale": fin_st, "audit": audit}
