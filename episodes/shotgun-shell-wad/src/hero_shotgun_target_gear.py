"""hero_shotgun_target_gear.py — Beat-4 Real .mhclo Tactical Wardrobe, 2K Twill PBR, De-Glossed Skin & Fitted Plate Carrier."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_shotgun_mhclo as MH

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def _clear_links(nt: Any, sock: Any) -> None:
    for lk in list(sock.links):
        nt.links.remove(lk)


def _set_vals(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def _build_2k_twill_pbr_mat(
    name: str, coord_obj: Any, tint_rgb: tuple[float, float, float, float], sheen_tint: tuple[float, float, float, float],
    rough_lo: float, rough_hi: float, uv_scale: float = 16.0, normal_str: float = 0.40, rot_deg: float = 28.0,
    sheen_wt: float = 0.35, twill_bump: float = 0.0,
) -> Any:
    """Real 2K Poly Haven twill/ripstop PBR (`Roughness 0.80-0.92`, `Sheen 0.35-0.40` w/ DARK Sheen Tint + twill bump)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    if coord_obj is not None:
        tc.object = coord_obj
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    if abs(rot_deg) > 1e-3:
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_deg))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.065
    try:
        maps = cc0.fetch_polyhaven_pbr("hessian_230", res="2k")
    except Exception:  # noqa: BLE001
        maps = {}

    if maps.get("albedo") and maps.get("normal"):
        def _img_box(fp: Path, non_color: bool) -> Any:
            tex = nt.nodes.new("ShaderNodeTexImage")
            img = bpy.data.images.load(str(fp), check_existing=True)
            img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
            tex.image, tex.projection, tex.projection_blend = img, "BOX", 0.25
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
            return tex

        t_alb, t_nrm = _img_box(maps["albedo"], False), _img_box(maps["normal"], True)
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.15, 1.35
        tint_mx, ao_mx, nmap = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeNormalMap")
        tint_mx.data_type, tint_mx.blend_type, tint_mx.inputs[0].default_value, tint_mx.inputs[7].default_value = "RGBA", "MULTIPLY", 1.0, tint_rgb
        ao_mx.data_type, ao_mx.blend_type, ao_mx.inputs[0].default_value = "RGBA", "MULTIPLY", 0.55
        nmap.inputs["Strength"].default_value = normal_str
        for a, b in (
            (t_alb.outputs["Color"], hsv.inputs["Color"]), (hsv.outputs["Color"], tint_mx.inputs[6]),
            (tint_mx.outputs[2], ao_mx.inputs[6]), (ao.outputs["Color"], ao_mx.inputs[7]),
            (ao_mx.outputs[2], bsdf.inputs["Base Color"]), (t_nrm.outputs["Color"], nmap.inputs["Color"]),
        ):
            nt.links.new(a, b)
        if twill_bump > 0.0:
            tw, bp = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeBump")
            tw.wave_type, tw.bands_direction = "BANDS", "DIAGONAL"
            tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value = 185.0, 1.4
            bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = twill_bump, 0.0012
            nt.links.new(tc.outputs["Object"], tw.inputs["Vector"])
            nt.links.new(tw.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(nmap.outputs["Normal"], bp.inputs["Normal"])
            nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        if maps.get("roughness"):
            t_rgh, mr = _img_box(maps["roughness"], True), nt.nodes.new("ShaderNodeMapRange")
            mr.clamp = True
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 1.0
            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = rough_lo, rough_hi
            nt.links.new(t_rgh.outputs["Color"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        else:
            bsdf.inputs["Roughness"].default_value = 0.5 * (rough_lo + rough_hi)
    else:
        wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
        wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value = "BANDS", "X", 220.0
        wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", 220.0
        mx_w, ao_mx, bp = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
        mx_w.data_type, mx_w.inputs[0].default_value = "FLOAT", 0.5
        ao_mx.data_type, ao_mx.blend_type, ao_mx.inputs[0].default_value, ao_mx.inputs[6].default_value = "RGBA", "MULTIPLY", 0.55, tint_rgb
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = max(0.28, twill_bump), 0.0009
        for a, b in (
            (mp.outputs["Vector"], wx.inputs["Vector"]), (mp.outputs["Vector"], wy.inputs["Vector"]),
            (wx.outputs["Fac"], mx_w.inputs[2]), (wy.outputs["Fac"], mx_w.inputs[3]),
            (ao.outputs["Color"], ao_mx.inputs[7]), (ao_mx.outputs[2], bsdf.inputs["Base Color"]),
            (mx_w.outputs[0], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"]),
        ):
            nt.links.new(a, b)
        bsdf.inputs["Roughness"].default_value = 0.5 * (rough_lo + rough_hi)

    _set_vals(bsdf, (
        ("Metallic", 0.0), ("Specular IOR Level", 0.14), ("Specular Tint", (0.14, 0.15, 0.13, 1.0)),
        ("Sheen Weight", sheen_wt), ("Sheen Roughness", 0.65), ("Sheen Tint", sheen_tint), ("Coat Weight", 0.0),
    ))
    return mat


def _build_leather_mat(
    name: str, coord_obj: Any, col_a: tuple[float, float, float, float], col_b: tuple[float, float, float, float],
    rough: float, spec: float = 0.26, vor_scale: float = 380.0, bump_str: float = 0.34,
) -> Any:
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc, vor, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexNoise")
    if coord_obj is not None:
        tc.object = coord_obj
    vor.feature, vor.inputs["Scale"].default_value = "F1", vor_scale
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 95.0, 6.0
    c_mx, bp = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    c_mx.data_type, c_mx.inputs[6].default_value, c_mx.inputs[7].default_value = "RGBA", col_a, col_b
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump_str, 0.0006
    for a, b in (
        (tc.outputs["Object"], vor.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]),
        (ns.outputs["Fac"], c_mx.inputs[0]), (c_mx.outputs[2], bsdf.inputs["Base Color"]),
        (vor.outputs["Distance"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"]),
    ):
        nt.links.new(a, b)
    _set_vals(bsdf, (("Roughness", rough), ("Metallic", 0.0), ("Specular IOR Level", spec), ("Coat Weight", 0.0)))
    return mat


def _wire_matte_warm_skin(nt: Any, bsdf: Any) -> None:
    """De-glossed warm AgX skin (Rough=0.57, Spec=0.28, Coat=0.0, pore Noise 1800/0.035) + dark buzzcut."""
    bc, skin_sock = bsdf.inputs["Base Color"], None
    if bc.is_linked:
        src = bc.links[0].from_socket; _clear_links(nt, bc)
        gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
        gam.inputs["Gamma"].default_value = 1.16
        hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.08, 0.80
        nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
        skin_sock = hsv.outputs["Color"]
    attr, tc = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeTexCoord")
    attr.attribute_name = "ScalpBuzzMask"
    pn, bn = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    pn.inputs["Scale"].default_value, pn.inputs["Detail"].default_value = 1800.0, 8.0
    bn.inputs["Scale"].default_value, bn.inputs["Detail"].default_value = 1800.0, 9.0
    nt.links.new(tc.outputs["Object"], pn.inputs["Vector"]); nt.links.new(tc.outputs["Object"], bn.inputs["Vector"])
    buzz_col, col_mx, r_mx, bp = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    buzz_col.data_type, col_mx.data_type, r_mx.data_type = "RGBA", "RGBA", "FLOAT"
    buzz_col.inputs[6].default_value, buzz_col.inputs[7].default_value = (0.004, 0.003, 0.0025, 1.0), (0.008, 0.006, 0.005, 1.0)
    r_mx.inputs[2].default_value, r_mx.inputs[3].default_value = 0.54, 0.82
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.035, 0.0004
    nt.links.new(bn.outputs["Fac"], buzz_col.inputs[0])
    nt.links.new(attr.outputs["Fac"], col_mx.inputs[0]); nt.links.new(attr.outputs["Fac"], r_mx.inputs[0])
    if skin_sock is not None:
        nt.links.new(skin_sock, col_mx.inputs[6])
    else:
        col_mx.inputs[6].default_value = (0.19, 0.10, 0.06, 1.0)
    nt.links.new(buzz_col.outputs[2], col_mx.inputs[7]); nt.links.new(col_mx.outputs[2], bc)
    nt.links.new(r_mx.outputs[0], bsdf.inputs["Roughness"])
    _clear_links(nt, bsdf.inputs["Normal"])
    nt.links.new(pn.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    _set_vals(bsdf, (
        ("Specular IOR Level", 0.30), ("Coat Weight", 0.0), ("Subsurface Weight", 0.22),
        ("Subsurface Scale", 0.009), ("Subsurface Radius", (1.0, 0.35, 0.20)),
    ))
    if hasattr(bsdf, "subsurface_method"):
        try:
            bsdf.subsurface_method = "RANDOM_WALK_SKIN"
        except Exception:  # noqa: BLE001
            pass


def _load_tactical_plate_carrier(body_obj: Any, arm: Any, actor_root: Any, col: Any, mat_vest: Any, mat_liner: Any, shirt_obj: Any) -> list[Any]:
    """Snug `vest_real.glb` fit onto shirt torso + collarbone traps + inner cummerbund + DataTransfer ARMATURE weights."""
    vp = ASSETS_DIR / "vest_real.glb"
    if not vp.is_file():
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(vp))
    added = [o for o in bpy.data.objects if o not in before]
    arm_vgs = {g.index for g in shirt_obj.vertex_groups if any(k in g.name.lower() for k in ("upper_arm", "forearm", "hand"))} if shirt_obj else set()
    shirt_torso = [v.co.copy() for v in shirt_obj.data.vertices if 1.06 <= v.co.z <= 1.565 and abs(v.co.x) <= 0.19 and sum(g.weight for g in v.groups if g.group in arm_vgs) < 0.20] if shirt_obj else []
    bins: dict[int, list[Vector]] = {}
    for p in shirt_torso:
        bins.setdefault(int(p.z * 40.0), []).append(p)
    vest_meshes: list[Any] = []
    for o in added:
        if o.name not in col.objects:
            col.objects.link(o)
        for oc in list(o.users_collection):
            if oc is not col:
                oc.objects.unlink(o)
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True); continue
        for v in o.data.vertices:
            z = 1.32 + (v.co.z - 1.32) * (0.91 if v.co.z > 1.32 else 0.96)
            t_low = max(0.0, min(1.0, (1.36 - z) / 0.22))
            t_top = max(0.0, min(1.0, (z - 1.38) / 0.16))
            x = v.co.x * (0.86 - 0.07 * t_low)
            y_mid, y_sc = -0.036 + 0.022 * t_top, 0.96 - 0.16 * t_top
            y = y_mid + (v.co.y - 0.073) * y_sc
            v.co = Vector((x, y, z))
        if shirt_torso:
            for v in o.data.vertices:
                bi = int(v.co.z * 40.0)
                z_band = bins.get(bi, []) + bins.get(bi - 1, []) + bins.get(bi + 1, [])
                rv = Vector((v.co.x, v.co.y + 0.028))
                if z_band and rv.length >= 1e-4:
                    rd = rv.normalized()
                    near = [p.x * rd.x + (p.y + 0.028) * rd.y for p in z_band
                            if (p.x * rd.x + (p.y + 0.028) * rd.y) > 0.04 and abs(p.x * (-rd.y) + (p.y + 0.028) * rd.x) < 0.038]
                    if near and rv.length < max(near) + 0.0095:
                        mr = max(near) + 0.0095
                        v.co.x, v.co.y = rd.x * mr, -0.028 + rd.y * mr
                if v.co.z > 1.46 and 0.055 <= abs(v.co.x) <= 0.17:
                    sh_n = [p.z for p in shirt_torso if abs(p.x - v.co.x) < 0.026 and abs(p.y - v.co.y) < 0.035 and p.z > 1.44]
                    if sh_n and v.co.z < max(sh_n) + 0.006:
                        v.co.z = max(sh_n) + 0.006
        o.data.update()
        for p in o.data.polygons:
            p.use_smooth = True
        while len(o.data.materials) > 1:
            o.data.materials.pop()
        if o.data.materials:
            o.data.materials[0] = mat_vest
        else:
            o.data.materials.append(mat_vest)
        o.rotation_mode, o.visible_shadow = "XYZ", True
        MH.bind_vest_armature_datatransfer(o, body_obj, arm, actor_root)
        vest_meshes.append(o)
    if shirt_torso:
        vest_meshes.append(MH.build_inner_cummerbund_liner(shirt_torso, body_obj, arm, actor_root, col, mat_liner))
    return vest_meshes


def delete_suit_and_equip_tactical_gear(meshes: list[Any], body_obj: Any, arm: Any, actor_root: Any, col: Any) -> list[Any]:
    """Purge suit/old shoes, keep Human 100% skin-only, equip real .mhclo shirt/cargo pants/boots + 3D belt + fitted vest."""
    kept, removed = [], []
    for obj in list(meshes):
        if "suit" in obj.name.lower() or "shoes04" in obj.name.lower():
            removed.append(obj.name); md = obj.data if obj.type == "MESH" else None
            obj.hide_render = obj.hide_viewport = True; bpy.data.objects.remove(obj, do_unlink=True)
            if md is not None and md.users == 0:
                bpy.data.meshes.remove(md)
            continue
        kept.append(obj)

    mat_shirt = _build_2k_twill_pbr_mat("Mat_Target_CombatShirt_2K", actor_root, (0.022, 0.029, 0.019, 1.0), (0.018, 0.025, 0.015, 1.0), 0.83, 0.88, 18.0, 0.42, 18.0, sheen_wt=0.40, twill_bump=0.30)
    mat_pants = _build_2k_twill_pbr_mat("Mat_Target_CargoPants_2K", actor_root, (0.072, 0.060, 0.044, 1.0), (0.058, 0.048, 0.036, 1.0), 0.84, 0.92, 15.0, 0.42, 34.0)
    mat_vest = _build_2k_twill_pbr_mat("Mat_Target_PlateCarrier_2K", actor_root, (0.034, 0.039, 0.025, 1.0), (0.030, 0.035, 0.023, 1.0), 0.82, 0.90, 12.0, 0.52, 0.0)
    mat_liner = _build_2k_twill_pbr_mat("Mat_Target_VestLiner_2K", actor_root, (0.018, 0.021, 0.014, 1.0), (0.016, 0.019, 0.012, 1.0), 0.88, 0.94, 22.0, 0.35, 12.0)
    mat_belt = _build_leather_mat("Mat_Target_TacticalBelt", actor_root, (0.012, 0.009, 0.007, 1.0), (0.020, 0.015, 0.011, 1.0), 0.52, 0.28, 420.0, 0.30)
    mat_buckle = bpy.data.materials.new("Mat_Target_BeltBuckle"); mat_buckle.use_nodes = True
    _set_vals(mat_buckle.node_tree.nodes["Principled BSDF"], (("Base Color", (0.14, 0.145, 0.15, 1.0)), ("Metallic", 0.92), ("Roughness", 0.34), ("Coat Weight", 0.0)))
    mat_boot = _build_leather_mat("Mat_Target_EspressoBoots", actor_root, (0.024, 0.015, 0.009, 1.0), (0.038, 0.024, 0.014, 1.0), 0.50, 0.28, 360.0, 0.38)
    mat_sole = _build_leather_mat("Mat_Target_BootSoles", actor_root, (0.008, 0.008, 0.009, 1.0), (0.014, 0.014, 0.015, 1.0), 0.86, 0.12, 520.0, 0.28)

    for obj in kept:
        low = obj.name.lower()
        if any(k in low for k in ("default simple", "eye", "eyelash")):
            obj.visible_shadow = False
        for slot in obj.material_slots:
            mat = slot.material
            if not mat or not mat.use_nodes or not mat.node_tree:
                continue
            nt, mlow = mat.node_tree, mat.name.lower()
            if "tiny sclera" in mlow or "tiny iris" in mlow:
                grp = next((n for n in nt.nodes if n.type == "GROUP"), None)
                if grp is not None:
                    vals = ((("Sclera", (0.95, 0.92, 0.89, 1.0)), ("Specular", 0.85), ("Roughness (Cornea)", 0.0), ("Opacity", 0.34))
                            if "sclera" in mlow else (("Colour", (0.045, 0.022, 0.008, 1.0)), ("Bottom glow", 0.82), ("Top shadow", 0.16), ("Contrast", 1.25)))
                    for k, v in vals:
                        if k in grp.inputs:
                            grp.inputs[k].default_value = v
                continue
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None and ("body" in mlow or low == "human"):
                _wire_matte_warm_skin(nt, bsdf)

    shirt_obj, del_s = MH.load_mhclo_garment("shirt_tactical", body_obj, arm, actor_root, col, "Target_MHCLO_CombatShirt", [mat_shirt], 1, tuck_waist_z=1.095)
    pants_obj, del_p = MH.load_mhclo_garment("pants_cargo", body_obj, arm, actor_root, col, "Target_MHCLO_CargoPants", [mat_pants], 1, flare_cuff_z=0.35)
    boots_obj, del_b = MH.load_mhclo_garment("boots_tactical", body_obj, arm, actor_root, col, "Target_MHCLO_TacticalBoots", [mat_boot, mat_sole], 0, taper_boot_shaft_z=0.13, sole_split_z=0.032)
    belt_obj = MH.build_3d_buckled_belt(pants_obj, arm, actor_root, col, mat_belt, mat_buckle)
    vest_meshes = _load_tactical_plate_carrier(body_obj, arm, actor_root, col, mat_vest, mat_liner, shirt_obj)
    skin_stats = MH.apply_underclothes_shrink_and_mask(body_obj, del_s | del_p | del_b)
    kept.extend([shirt_obj, pants_obj, boots_obj, belt_obj, *vest_meshes])
    print(f"[TargetGear] Purged={removed} | SkinStats={skin_stats} | MHCLO=[shirt:{len(shirt_obj.data.vertices)}v, pants:{len(pants_obj.data.vertices)}v, boots:{len(boots_obj.data.vertices)}v] | Belt=1 | PlateCarrier+Liner={len(vest_meshes)}", flush=True)
    return kept
