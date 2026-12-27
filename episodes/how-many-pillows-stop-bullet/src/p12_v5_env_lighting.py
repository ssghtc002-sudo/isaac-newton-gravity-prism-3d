"""p12_v5_env_lighting.py — S3-12 V5 Architectural Kit, Shell Bevels, Ceramic Mug, 2K Art, Kelvin/Gobo & FG Bokeh (<= 320L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA, studio_arch_kit as ARCH, studio_v4_cinema as V4CIN  # noqa: E402

_BEDROOM_BOUNDS = (-2.40, 2.40, -2.56, 2.40, 0.0, 2.85)


def _apply_bevels_and_env_weathering() -> dict[str, int]:
    """Apply ShaderNodeBevel(3mm) on walls/ceiling, Bevel+WeightedNormal on furniture & Oren-Nayar/AO/scuff on Env_*."""
    st = {"shell_bevels": 0, "furniture_wn": 0, "env_weathered": 0}
    wall_objs = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith("Env_P12_Wall") or o.name in ("Env_P12_Ceiling", "Env_P12_Floor", "Env_P12_CrownBack", "Env_P12_CrownFront", "Env_P12_CrownLeft", "Env_P12_CrownRight"))]
    st["shell_bevels"] = ARCH.apply_shell_bevel_normal(wall_objs, radius=0.003, samples=4)

    for ob in bpy.data.objects:
        if ob.type != "MESH": continue
        if ob.name.startswith(("Prop_P12_Headboard", "Prop_P12_Nightstand", "Prop_P12_BedRail", "Prop_P12_BedFootboard")):
            if "V5_Bevel" not in ob.modifiers and not any(m.type == "BEVEL" for m in ob.modifiers):
                bv = ob.modifiers.new("V5_Bevel", "BEVEL"); bv.width, bv.segments, bv.limit_method, bv.angle_limit = 0.0018, 2, "ANGLE", math.radians(32.0)
            if "V5_WeightedNormal" not in ob.modifiers and not any(m.type == "WEIGHTED_NORMAL" for m in ob.modifiers):
                wn = ob.modifiers.new("V5_WeightedNormal", "WEIGHTED_NORMAL"); wn.keep_sharp, wn.weight = True, 50
            st["furniture_wn"] += 1

    # Splice Oren-Nayar Diffuse Roughness + corner AO dirt (0.28m) + Z=0..0.32m floor scuff gradient onto Env_* surfaces
    for mnm, dr, ao_lo in (("Mat_P12_WarmPlasterWall", 0.78, 0.72), ("Mat_P12_HallwayPlaster", 0.80, 0.70), ("Mat_P12_NightCeiling", 0.84, 0.78), ("Mat_P12_CreamCrown", 0.72, 0.74), ("Mat_P12_WalnutFloor", 0.56, 0.78), ("Mat_P12_BedsideRug", 0.85, 0.76), ("Mat_P12_WalnutTrim", 0.58, 0.78)):
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.use_nodes or not mat.node_tree: continue
        nt = mat.node_tree
        if (bs := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is None: continue
        if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = dr
        if nt.nodes.get("V5_EnvCornerAO") is not None: continue
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = "V5_EnvCornerAO", 8, False, 0.28
        tc, ns, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeSeparateXYZ")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 9.0, 5.0
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        mr_ao, mr_z = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMapRange")
        mr_ao.clamp, mr_ao.inputs["To Min"].default_value, mr_ao.inputs["To Max"].default_value = True, ao_lo, 1.0
        mr_z.clamp, mr_z.inputs["From Min"].default_value, mr_z.inputs["From Max"].default_value, mr_z.inputs["To Min"].default_value, mr_z.inputs["To Max"].default_value = True, 0.0, 0.32, 0.86, 1.0
        m_mul, mx = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMix")
        m_mul.operation, m_mul.use_clamp = "MULTIPLY", True
        mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
        nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"]); nt.links.new(sep.outputs["Z"], mr_z.inputs["Value"])
        nt.links.new(mr_ao.outputs["Result"], m_mul.inputs[0]); nt.links.new(mr_z.outputs["Result"], m_mul.inputs[1])
        bc = bs.inputs["Base Color"]
        if bc.is_linked: src = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src, mx.inputs[6])
        else: mx.inputs[6].default_value = tuple(bc.default_value)
        nt.links.new(m_mul.outputs["Value"], mx.inputs[7]); nt.links.new(mx.outputs[2], bc); st["env_weathered"] += 1
    return st


def _build_nightstand_ceramic_mug(col: Any, parent: Any) -> bpy.types.Object:
    """Sculpt grounded 48-seg glazed stoneware ceramic mug + coffee meniscus on walnut nightstand (-1.135, 1.375, 0.580)."""
    if (ex := bpy.data.objects.get("Prop_P12_CeramicMug")) is not None: return ex
    m_cer = bpy.data.materials.new("Mat_V5_P12_CeramicMug"); m_cer.use_nodes = True; nt = m_cer.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Roughness"].default_value = 0.24
    for k, v in (("Coat Weight", 0.72), ("Coat Roughness", 0.06), ("Diffuse Roughness", 0.35), ("Specular IOR Level", 0.48)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    tc, ns, mx, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 180.0, 6.0; mx.data_type, mx.clamp_factor = "RGBA", True
    mx.inputs[6].default_value, mx.inputs[7].default_value = (0.16, 0.20, 0.24, 1.0), (0.28, 0.31, 0.34, 1.0)
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.05, 0.00025
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], mx.inputs[0]); nt.links.new(mx.outputs[2], bs.inputs["Base Color"])
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])

    m_cof = bpy.data.materials.new("Mat_V5_P12_CoffeeSurface"); m_cof.use_nodes = True
    bc = next(n for n in m_cof.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bc.inputs["Base Color"].default_value, bc.inputs["Roughness"].default_value = (0.014, 0.007, 0.003, 1.0), 0.03
    if "Coat Weight" in bc.inputs: bc.inputs["Coat Weight"].default_value, bc.inputs["Coat Roughness"].default_value = 0.85, 0.02

    bm, n_seg = bmesh.new(), 48
    prof = ((0.031, 0.000), (0.036, 0.004), (0.039, 0.016), (0.040, 0.052), (0.0405, 0.088), (0.0395, 0.094), (0.0365, 0.095), (0.0350, 0.089), (0.0340, 0.014), (0.028, 0.008))
    rgs = [[bm.verts.new((r * math.cos(2.0 * math.pi * i / n_seg), r * math.sin(2.0 * math.pi * i / n_seg), z)) for i in range(n_seg)] for r, z in prof]
    for k in range(len(rgs) - 1):
        for i in range(n_seg): bm.faces.new((rgs[k][i], rgs[k][(i + 1) % n_seg], rgs[k + 1][(i + 1) % n_seg], rgs[k + 1][i])).smooth = True
    bm.faces.new(list(reversed(rgs[0]))).smooth = False; bm.faces.new(rgs[-1]).smooth = False
    # Smooth C-handle on -X side (18 path steps x 12 tube segs)
    h_rgs = []
    for s in range(19):
        u = s / 18.0; ang = math.pi * (u - 0.5)
        cx, cz = -0.039 - 0.022 * math.cos(ang), 0.050 + 0.026 * math.sin(ang)
        tx, tz = math.sin(ang), math.cos(ang); nx, nz = -tz, tx
        h_rgs.append([bm.verts.new((cx + nx * 0.0048 * math.cos(a), 0.0062 * math.sin(a), cz + nz * 0.0048 * math.cos(a))) for j in range(12) for a in (2.0 * math.pi * j / 12.0,)])
    for s in range(18):
        for j in range(12): bm.faces.new((h_rgs[s][j], h_rgs[s][(j + 1) % 12], h_rgs[s + 1][(j + 1) % 12], h_rgs[s + 1][j])).smooth = True
    # Coffee liquid disc inside mug at Z=0.072m
    c_vs = [bm.verts.new((0.0345 * math.cos(2.0 * math.pi * i / n_seg), 0.0345 * math.sin(2.0 * math.pi * i / n_seg), 0.072)) for i in range(n_seg)]
    fc = bm.faces.new(c_vs); fc.smooth, fc.material_index = True, 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new("Mesh_Prop_P12_CeramicMug"); me.materials.append(m_cer); me.materials.append(m_cof)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Prop_P12_CeramicMug", me)
    ob.parent, ob.location, ob.rotation_euler = parent, Vector((-1.135, 1.375, 0.580)), Euler((0.0, 0.0, math.radians(-28.0)), "XYZ")
    col.objects.link(ob); return ob


def _cleanup_dead_v2_objects() -> int:
    """Remove unused Prop_P12_BallisticRest, legacy Prop_P12_Clock555* & replaced 1-bar V2 baseboards/noise art."""
    removed = 0
    has_cc0_clk = bpy.data.objects.get("V4_P12_Clock314_Asset") is not None
    dead_exact = {"Prop_P12_BallisticRest", "Env_P12_BaseBack", "Env_P12_BaseLeft", "Env_P12_BaseRight", "Env_P12_BaseDoorW", "Env_P12_BaseDoorE",
                  "Env_P12_ArtFrame_Top", "Env_P12_ArtFrame_Bot", "Env_P12_ArtFrame_L", "Env_P12_ArtFrame_R", "Env_P12_ArtMat", "Env_P12_ArtCanvas"}
    if has_cc0_clk:
        dead_exact.update({"Prop_P12_ClockBody", "Prop_P12_ClockSnooze", "Prop_P12_ClockBtnL", "Prop_P12_ClockBtnR1", "Prop_P12_ClockBtnR2", "Prop_P12_ClockAcrylic"})
    dead_meshes: list[Any] = []
    for ob in list(bpy.data.objects):
        if ob.name in dead_exact or ob.name.startswith("Prop_P12_Clock555"):
            if ob.type == "MESH" and ob.data is not None: dead_meshes.append(ob.data)
            bpy.data.objects.remove(ob, do_unlink=True); removed += 1
        elif ob.type == "MESH" and "jeans" in ob.name.lower():
            ob.hide_viewport = ob.hide_render = True  # Under duvet across all beats; kills posed hip-crease spike on 1240/0350
    for me in dead_meshes:
        if me.users == 0: bpy.data.meshes.remove(me)
    for mat in list(bpy.data.materials):
        if mat.users == 0 and (mat.name == "Mat_P12_MinimalistArt" or mat.name.startswith(("Mat_P12_Rest", "Mat_P12_Clock555"))):
            bpy.data.materials.remove(mat)
    return removed


def _upgrade_lampshade_and_clock_seal(col: Any) -> dict[str, Any]:
    """Cap Prop_P12_LampShade emission <=0.70 with woven 2K linen bump (0.34) & add matte-black light-seal under Clock314."""
    res: dict[str, Any] = {"shade_capped": False, "clock_seal": None}
    if (sh := bpy.data.objects.get("Prop_P12_LampShade")) is not None and sh.data and sh.data.materials and (mat := sh.data.materials[0]) and mat.use_nodes:
        nt = mat.node_tree; n = nt.nodes.new
        if (bs := next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
            for k, v in (("Roughness", 0.88), ("Diffuse Roughness", 0.80), ("Specular IOR Level", 0.08), ("Sheen Weight", 0.50), ("Subsurface Weight", 0.25)):
                if k in bs.inputs:
                    for lk in list(bs.inputs[k].links): nt.links.remove(lk)
                    bs.inputs[k].default_value = v
            if (bmp := nt.nodes.get("V5_LampLinenBump")) is None:
                tc, wx, wy, ns, mx1, mx2, bmp = (n(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump"))
                bmp.name, wx.wave_type, wy.wave_type, wx.bands_direction, wy.bands_direction = "V5_LampLinenBump", "BANDS", "BANDS", "X", "Y"
                wx.inputs["Scale"].default_value, wy.inputs["Scale"].default_value, wx.inputs["Distortion"].default_value, wy.inputs["Distortion"].default_value = 130.0, 150.0, 0.6, 0.6
                ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 65.0, 6.0
                mx1.data_type, mx1.inputs[0].default_value, mx2.data_type, mx2.inputs[0].default_value = "FLOAT", 0.5, "FLOAT", 0.28
                for src, dst in ((tc.outputs["UV"], wx.inputs["Vector"]), (tc.outputs["UV"], wy.inputs["Vector"]), (tc.outputs["UV"], ns.inputs["Vector"]), (wx.outputs["Fac"], mx1.inputs[2]), (wy.outputs["Fac"], mx1.inputs[3]), (mx1.outputs[0], mx2.inputs[2]), (ns.outputs["Fac"], mx2.inputs[3]), (mx2.outputs[0], bmp.inputs["Height"])): nt.links.new(src, dst)
                if bs.inputs["Normal"].is_linked: prev = bs.inputs["Normal"].links[0].from_socket; nt.links.remove(bs.inputs["Normal"].links[0]); nt.links.new(prev, bmp.inputs["Normal"])
                nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
            bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.34, 0.0006
        for nd in nt.nodes:
            if nd.type == "VALTORGB" and len(nd.color_ramp.elements) >= 3:
                nd.color_ramp.elements[0].color, nd.color_ramp.elements[1].color, nd.color_ramp.elements[-1].color = (1.00, 0.62, 0.26, 1.0), (0.94, 0.44, 0.13, 1.0), (0.68, 0.26, 0.07, 1.0)
            elif nd.type == "MAP_RANGE" and float(nd.inputs["To Min"].default_value) > 1.02:
                nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.68, 0.24
        if (em := next((x for x in nt.nodes if x.type == "EMISSION"), None)) is not None:
            if (cap := nt.nodes.get("V5_LampEmCap")) is None:
                cap = n("ShaderNodeMath"); cap.name, cap.operation, cap.use_clamp = "V5_LampEmCap", "MINIMUM", False
                s_in = em.inputs["Strength"]
                if s_in.is_linked: prev = s_in.links[0].from_socket; nt.links.remove(s_in.links[0]); nt.links.new(prev, cap.inputs[0])
                else: cap.inputs[0].default_value = min(float(s_in.default_value), 0.70)
                nt.links.new(cap.outputs["Value"], s_in)
            cap.inputs[1].default_value = 0.70; res["shade_capped"] = True
    if (mb := bpy.data.materials.get("Mat_P12_LampBulb")) is not None and mb.use_nodes:
        for nd in mb.node_tree.nodes:
            if nd.type == "EMISSION": nd.inputs["Strength"].default_value = min(float(nd.inputs["Strength"].default_value), 4.2)
    if (clk_root := bpy.data.objects.get("Prop_P12_AlarmClockRoot")) is not None:
        m_seal = ARCH._new_pbr("Mat_V5_ClockBottomSeal", (0.004, 0.004, 0.005, 1.0), rough=0.92, diff_r=0.85)
        if (bs_s := next((x for x in m_seal.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) and "Specular IOR Level" in bs_s.inputs: bs_s.inputs["Specular IOR Level"].default_value = 0.04
        bm = bmesh.new(); ARCH._add_box(bm, (0.0, -0.006, 0.00825), (0.114, 0.106, 0.0145)); bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES")
        seal = ARCH._bm_obj("V5_P12_ClockBottomSeal", bm, m_seal, col); seal.parent = clk_root; res["clock_seal"] = seal.name
    return res


def _setup_arch_kit_and_fg_bokeh(scene: Any, col: Any, C: Any, env_root: Any) -> dict[str, Any]:
    """Dress bedroom with 2-step baseboards, outlets, switches, HVAC, rear-routed cords, 2K wall art, mug & trimmed FG bokeh."""
    trim_mat = bpy.data.materials.get("Mat_P12_WalnutTrim")
    outlets = [{"pos": (-1.05, 2.395, 0.32), "wall": "back"}, {"pos": (1.18, 2.395, 0.32), "wall": "back"}]
    switches = [{"pos": (1.18, 2.395, 1.18), "wall": "back"}, {"pos": (0.62, -2.555, 1.18), "wall": "front"}]
    cords = [
        {"start": (-1.04, 1.62, 0.585), "mid": (-1.04, 1.85, 0.35), "end": (-1.04, 2.37, 0.32), "sag": 0.08, "plug_at": "end"},
        {"start": (-0.90, 1.44, 0.588), "end": (-1.06, 2.37, 0.30), "sag": 0.06, "plug_at": "end"},
    ]
    art_specs = [{"pos": (0.0, 2.382, 1.91), "size": (1.28, 0.64), "wall": "back", "style": "landscape", "frame_color": (0.075, 0.044, 0.024, 1.0)}]
    kit = ARCH.dress_room_arch_kit(col, _BEDROOM_BOUNDS, trim_mat=trim_mat, outlets=outlets, switches=switches, cords=cords, art_specs=art_specs)
    mug = _build_nightstand_ceramic_mug(col, env_root)
    shade_seal = _upgrade_lampshade_and_clock_seal(col)

    fg_ob = None
    if (cam := getattr(scene, "camera", None)) is not None:
        prev_f = int(scene.frame_current); scene.frame_set(540); bpy.context.view_layer.update()
        fg_ranges = [C.BEATS["1B_BED_PANIC_SINGLE"], C.BEATS["3_SEVEN_PILLOW_STACK"], C.BEATS["6A_STARE_BULGE"]]
        fg_ob = V4CIN.add_foreground_depth_frame(cam, col, name="V5_P12_FG_Bokeh", side="left", dist=0.42, mat=trim_mat, active_ranges=fg_ranges)
        if fg_ob is not None and fg_ob.data and fg_ob.data.vertices: fg_ob.location.x = max(v.co.x for v in fg_ob.data.vertices) * 0.145
        scene.frame_set(prev_f)
    return {"arch_kit": kit, "mug": mug.name, "shade_seal": shade_seal, "fg_bokeh": fg_ob.name if fg_ob else None}


def _clear_light_color_fcurves() -> None:
    """Clear legacy RGB color keyframes on lights so Blender 5.3 native Kelvin temperature owns color temperature."""
    for ld in bpy.data.lights:
        if (ad := getattr(ld, "animation_data", None)) is None or ad.action is None: continue
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path == "color":
                for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)


def _scale_light_energy(name: str, factor: float) -> bool:
    """Scale static + animated energy fcurves (including Bezier handles) on light `name` once cleanly."""
    if (lo := bpy.data.objects.get(name)) is None or lo.type != "LIGHT" or not lo.data or lo.data.get("_v5_r2_scaled"): return False
    f = float(factor); lo.data.energy = float(lo.data.energy) * f
    if (ad := getattr(lo.data, "animation_data", None)) is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path == "energy":
                for kp in fc.keyframe_points: kp.co.y *= f; kp.handle_left.y *= f; kp.handle_right.y *= f
                fc.update()
    lo.data["_v5_r2_scaled"] = True; return True


def _rekey_light_energy(name: str, keys: tuple[tuple[int, float], ...], interp: str = "CONSTANT", const_frames: tuple[int, ...] = ()) -> bool:
    """Replace energy keyframes cleanly on light `name` with deterministic per-beat wattages."""
    if (lo := bpy.data.objects.get(name)) is None or lo.type != "LIGHT" or not lo.data: return False
    ld = lo.data
    if (ad := getattr(ld, "animation_data", None)) is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path == "energy":
                for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
    for fr, en in keys:
        ld.energy = float(en); ld.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(ld, interp, data_paths=("energy",))
    if const_frames: SA.set_fcurve_interp(ld, "CONSTANT", frames=const_frames, data_paths=("energy",))
    ld.energy = float(keys[0][1]); ld["_v5_r2_scaled"] = True; return True


def _add_cool_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], size: tuple[float, float],
    e_main: float, e_6c: float, spread_deg: float, b4b0: int, b4b1: int, b6b1: int, tf: int, *, vis_glossy: bool, spec_fac: float, kelvin: float = 6800.0, keys: tuple[tuple[int, float], ...] | None = None,
) -> Any:
    """Create a cool moonlight fill/rim AREA light (visible_volume_scatter=False, zero spill during Beat 4B X-ray)."""
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new(f"{name}_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", float(size[0]), float(size[1]), float(e_main)
    if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature, ld.color = True, float(kelvin), (1.0, 1.0, 1.0)
    if hasattr(ld, "spread"): ld.spread = math.radians(float(spread_deg))
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    ob = bpy.data.objects.new(name, ld); ob.location, ob.rotation_euler = Vector(loc), (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    ob.visible_camera, ob.visible_glossy = False, bool(vis_glossy)
    for attr in ("visible_transmission", "visible_volume_scatter"):
        if hasattr(ob, attr): setattr(ob, attr, False)
    col.objects.link(ob)
    for fr, en in (keys or ((1, e_main), (b4b0 - 1, e_main), (b4b0, 0.0), (b4b1, 0.0), (b4b1 + 1, e_main), (b6b1, e_main), (b6b1 + 1, e_6c), (tf, e_6c))):
        ld.energy = float(en); ld.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",)); return ob


def _setup_kelvin_portal_gobo_and_shaft(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Balance S3-12 Kelvin lighting (2600K warm vs 7600-7800K cool), kill forehead clip, add wall Gobos & cool rims."""
    tf, (_, b1a1), (b4a0, b4a1) = int(C.TOTAL_FRAMES), C.BEATS["1A_GLOCK_MACRO"], C.BEATS["4A_SHOT2_BULLET_CAM"]
    (b4b0, b4b1), (b6b0, b6b1) = C.BEATS["4B_XRAY_SNOWBALL"], C.BEATS["6B_CLOCK_555"]
    _clear_light_color_fcurves()
    if (old_p := bpy.data.objects.get("L_P12_MoonWindowPortal")) is not None: bpy.data.objects.remove(old_p, do_unlink=True)
    ld_p = bpy.data.lights.new("L_P12_MoonWindowPortal_Data", type="AREA"); ld_p.shape, ld_p.size, ld_p.size_y = "RECTANGLE", 1.32, 1.46
    if hasattr(ld_p, "cycles") and hasattr(ld_p.cycles, "is_portal"): ld_p.cycles.is_portal = True
    ob_p = bpy.data.objects.new("L_P12_MoonWindowPortal", ld_p)
    ob_p.location, ob_p.rotation_euler = Vector((-2.36, 0.875, 1.60)), Vector((1.0, 0.0, 0.0)).to_track_quat("-Z", "Y").to_euler("XYZ")
    ob_p.visible_camera = ob_p.visible_glossy = False; col.objects.link(ob_p)

    # Wide organic Venetian-blind SPOT Gobo (62W Beats 1-6B, 40W Beat 6C, 7600K; EXCLUDE Hero_Driver_Body so forehead never clips)
    gobo = ARCH.add_spot_gobo_light(col, "L_P12_VenetianGobo", loc=(-2.26, 0.88, 2.02), target=(0.35, 2.28, 1.45), energy=62.0, kelvin=7600.0, pattern="blinds", soft_size=0.035, spot_size_deg=84.0, spot_blend=0.85)
    gobo.visible_camera = gobo.visible_glossy = False
    if (hb := bpy.data.objects.get("Hero_Driver_Body")) is not None and hasattr(gobo, "light_linking"):
        ll_vg = bpy.data.collections.get("LL_V5_VenetianExclHero") or bpy.data.collections.new("LL_V5_VenetianExclHero")
        for o in list(ll_vg.objects): ll_vg.objects.unlink(o)
        ll_vg.objects.link(hb)
        for co in ll_vg.collection_objects: co.light_linking.link_state = "EXCLUDE"
        gobo.light_linking.receiver_collection = ll_vg
    _rekey_light_energy("L_P12_VenetianGobo", ((1, 62.0), (b4b0 - 1, 62.0), (b4b0, 0.0), (b4b1, 0.0), (b4b1 + 1, 62.0), (b6b1, 62.0), (b6b1 + 1, 40.0), (tf, 40.0)))

    # Subtle diagonal 7400K Venetian SPOT Gobo on WallWin_S behind Glock in Shots 1A & 4A (0004/0630, zero Glock/vol spill)
    g_gobo = ARCH.add_spot_gobo_light(col, "L_P12_GlockWallGobo", loc=(-0.75, -0.45, 2.22), target=(-2.38, -0.58, 1.12), energy=45.0, kelvin=7400.0, pattern="blinds", soft_size=0.032, spot_size_deg=86.0, spot_blend=0.85)
    g_gobo.visible_camera = g_gobo.visible_glossy = False
    for attr in ("visible_transmission", "visible_volume_scatter"):
        if hasattr(g_gobo, attr): setattr(g_gobo, attr, False)
    if g_gobo.data and g_gobo.data.node_tree:
        for nd in g_gobo.data.node_tree.nodes:
            if nd.type == "MAPPING": nd.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-26.0))
            elif nd.type == "TEX_WAVE": nd.inputs["Scale"].default_value = 5.5
    _rekey_light_energy("L_P12_GlockWallGobo", ((1, 45.0), (b1a1, 45.0), (b1a1 + 1, 0.0), (b4a0 - 1, 0.0), (b4a0, 45.0), (b4a1, 45.0), (b4a1 + 1, 0.0), (tf, 0.0)))

    # Kill gun blowout & -X forehead clip: slash Gun/Shooter/Hair/SpecStrip, unlink GlockFrame from SpecStrip, rebalance WarmKey/Lamp/MoonRim
    for lnm, fac in (("L_P12_GunKey", 6.0 / 13.5), ("L_P12_GunMoonRim", 16.0 / 66.0), ("L_P12_GlockSpecStrip", 4.5 / 8.5), ("L_P12_ShooterMoonRim", 8.0 / 18.0), ("L_P12_HairRim", 7.5 / 65.0), ("L_P12_HairFront6C", 0.10), ("L_P12_HairMoon6C", 0.10), ("L_P12_HairMoonRight6C", 0.10), ("L_P12_WarmFill", 0.55), ("L_P12_ClockRedBounce", 0.55)):
        _scale_light_energy(lnm, fac)
    if (ll_g := bpy.data.collections.get("LL_P12_GlockSpecOnly")) is not None and (gf := bpy.data.objects.get("Hero_V27_GlockFrame")) is not None and gf.name in ll_g.objects:
        ll_g.objects.unlink(gf)
    _rekey_light_energy("L_P12_LampPractical", ((1, 10.5), (b1a1, 10.5), (b1a1 + 1, 5.8), (b4a0 - 1, 5.8), (b4a0, 10.5), (b4b0 - 1, 10.5), (b4b0, 2.8), (b4b1, 2.8), (b4b1 + 1, 10.5), (1115, 10.5), (1135, 6.8), (b6b0 - 1, 6.8), (b6b0, 22.88), (b6b1, 22.88), (b6b1 + 1, 5.8), (tf, 5.8)), interp="LINEAR", const_frames=(b1a1, b4a0 - 1, b4b0 - 1, b4b1, b6b0 - 1, b6b1))
    _rekey_light_energy("L_P12_WarmKey", ((1, 8.5), (b1a1, 8.5), (b1a1 + 1, 3.6), (b4a0 - 1, 3.6), (b4a0, 8.5), (b4b0 - 1, 8.5), (b4b0, 2.2), (b4b1, 2.2), (b4b1 + 1, 8.5), (1115, 8.5), (1135, 4.2), (b6b0 - 1, 4.2), (b6b0, 7.5), (b6b1, 7.5), (b6b1 + 1, 3.2), (tf, 3.2)), interp="LINEAR", const_frames=(b1a1, b4a0 - 1, b4b0 - 1, b4b1, b6b0 - 1, b6b1))
    _rekey_light_energy("L_P12_MoonRim", ((1, 28.0), (b4b0 - 1, 28.0), (b4b0, 3.36), (b4b1, 3.36), (b4b1 + 1, 28.0), (b6b1, 28.0), (b6b1 + 1, 20.0), (tf, 20.0)))

    # Cool bed bounce (protects 0036/0664) + true camera-right (+X) back 7800K hero moonlight rim (excludes high-poly eyes!)
    bed_b = _add_cool_area_light(col, "L_P12_CoolBedBounce", (-1.65, -0.55, 1.55), (0.05, 0.35, 0.58), (1.40, 0.90), 16.0, 12.0, 65.0, b4b0, b4b1, b6b1, tf, vis_glossy=False, spec_fac=0.15, kelvin=6800.0)
    hrim = _add_cool_area_light(col, "L_P12_HeroCoolRim", (1.18, 1.78, 1.82), (0.0, 1.24, 1.22), (0.55, 0.85), 22.0, 14.0, 82.0, b4b0, b4b1, b6b1, tf, vis_glossy=True, spec_fac=0.85, kelvin=7800.0, keys=((1, 22.0), (b1a1, 22.0), (b1a1 + 1, 20.0), (b4a0 - 1, 20.0), (b4a0, 22.0), (b4b0 - 1, 22.0), (b4b0, 0.0), (b4b1, 0.0), (b4b1 + 1, 22.0), (b6b1, 22.0), (b6b1 + 1, 14.0), (tf, 14.0)))
    ll_rim = bpy.data.collections.get("LL_V5_HeroCoolRim") or bpy.data.collections.new("LL_V5_HeroCoolRim")
    for ob in list(ll_rim.objects): ll_rim.objects.unlink(ob)
    for ob in bpy.data.objects:
        low = ob.name.lower()
        if ob.type in ("MESH", "CURVES") and not ob.hide_render and any(k in low for k in ("hero_driver_body", "hero_mpfb", "hero_goyal", "goyalhero")) and any(t in low for t in ("driver_body", "hair", "scalp", "shirt", "brow", "stubble")) and not any(x in low for x in ("eye", "high-poly", "tear", "lash", "teeth", "tongue", "jeans", "boot", "glock", "bullet")):
            ll_rim.objects.link(ob)
    if hasattr(hrim, "light_linking"): hrim.light_linking.receiver_collection = ll_rim

    kmap = {
        "L_P12_LampPractical": 2600.0, "L_P12_WarmKey": 2700.0, "L_P12_WarmFill": 2900.0, "L_P12_HallDim": 2600.0, "L_P12_GunKey": 2900.0,
        "V3_CinemaWarmAccent": 2700.0, "Light_P12_MuzzleFlash": 2400.0, "L_P12_XRayChamberKey": 3200.0, "L_P12_XRayBacklight": 3200.0,
        "L_P12_MoonRim": 7800.0, "L_P12_GunMoonRim": 6800.0, "L_P12_ShooterMoonRim": 6800.0, "L_P12_HairRim": 7600.0, "L_P12_HairFront6C": 6800.0,
        "L_P12_HairMoon6C": 6800.0, "L_P12_HairMoonRight6C": 6800.0, "L_P12_ShoulderRimRight6C": 6800.0, "V3_CinemaCoolRim": 6800.0,
        "L_P12_XRayChamberFill": 6500.0, "L_P12_VenetianGobo": 7600.0, "L_P12_GlockWallGobo": 7400.0, "L_P12_CoolBedBounce": 6800.0, "L_P12_HeroCoolRim": 7800.0,
        "L_P12_BulletGoldKey": 3200.0, "L_P12_BulletTopStrip": 5600.0, "L_P12_BulletCoolRim": 6800.0, "L_P12_EyeCatchlight": 5800.0, "V4_EyeCatchlight": 5800.0, "V5_EyeCatchlight": 5800.0,
    }
    applied = ARCH.apply_kelvin_to_lights(kelvin_map=kmap, default_warm=2700.0, default_cool=6800.0)
    if (clk_l := bpy.data.objects.get("L_P12_ClockRedBounce")) is not None and clk_l.data:
        clk_l.data.use_temperature, clk_l.data.color = False, (1.00, 0.06, 0.02)
        clk_l.location, clk_l.visible_camera, clk_l.visible_glossy = Vector((0.0, -0.070, 0.046)), False, False

    for lnm, deg in (("L_P12_WarmKey", 98.0), ("L_P12_MoonRim", 95.0), ("L_P12_GunKey", 85.0), ("L_P12_GunMoonRim", 85.0), ("L_P12_ShooterMoonRim", 95.0), ("V3_CinemaCoolRim", 95.0), ("V3_CinemaWarmAccent", 100.0)):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data and hasattr(lo.data, "spread"):
            rad_d = math.radians(deg)
            if (ad := getattr(lo.data, "animation_data", None)) and ad.action:
                for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                    if fc.data_path == "spread":
                        for kp in fc.keyframe_points: kp.co.y = kp.handle_left.y = kp.handle_right.y = rad_d
                        fc.update()
            lo.data.spread = rad_d
    for lnm in ("L_P12_WarmFill", "L_P12_WarmKey", "L_P12_HallDim"):
        if (lo := bpy.data.objects.get(lnm)) is not None:
            lo.visible_glossy = False
            if hasattr(lo, "visible_transmission"): lo.visible_transmission = False
    if bpy.data.objects.get("V5_EyeCatchlight") is not None:
        for old_c in ("L_P12_EyeCatchlight", "V4_EyeCatchlight"):
            if (oc := bpy.data.objects.get(old_c)) is not None:
                oc.hide_viewport = oc.hide_render = True
                if oc.data: oc.data.energy = 0.0

    beam_names = ("L_P12_MoonRim", "L_P12_VenetianGobo")
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V4_P12_MoonlightShaft", (-1.48, 0.96, 1.56), (1.55, 1.15, 0.95), rotation=(0.0, math.radians(-24.0), math.radians(-12.0)), density=0.0055, color=(0.76, 0.86, 1.0), anisotropy=0.74, col=col, beam_light_names=beam_names)
    SA.keyframe_visibility(shaft, [(1, b4b0 - 1), (max(int(b4b1), 960) + 1, tf)], total_frames=tf)
    for ob in bpy.data.objects:
        if ob.type == "LIGHT" and hasattr(ob, "visible_volume_scatter"): ob.visible_volume_scatter = ob.name in beam_names
    return {"portal": ob_p.name, "gobo": gobo.name, "glock_gobo": g_gobo.name, "cool_bed": bed_b.name, "hero_rim": hrim.name, "kelvin_lights": len(applied), "shaft": shaft.name}


def apply_p12_v5_env_lighting(scene: Any, col: Any, C: Any, env_root: Any = None) -> dict[str, Any]:
    """Master V5 bedroom environment, arch kit, mug, 2K art, FG bokeh & Kelvin/Gobo/Portal lighting pass."""
    return {"removed_dead": _cleanup_dead_v2_objects(), "bevels": _apply_bevels_and_env_weathering(), "arch": _setup_arch_kit_and_fg_bokeh(scene, col, C, env_root), "lighting": _setup_kelvin_portal_gobo_and_shaft(scene, col, C)}
