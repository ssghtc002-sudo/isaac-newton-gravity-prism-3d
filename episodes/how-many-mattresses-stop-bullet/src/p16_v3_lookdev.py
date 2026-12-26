"""p16_v3_lookdev.py — S3-16 V3 Hollywood Twilight Bedroom Plaster, Practicals, PolyHaven Dressing & Look-Dev (<= 260L)."""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets  # type: ignore[import-not-found]
import p16_bedroom_env as BENV  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]
import studio_cinema_lookdev as V3LOOK  # type: ignore[import-not-found]


def _find_cached_ph_gltf(asset_id: str, res: str = "2k") -> Path | None:
    sub = f"{asset_id}_{res}"
    ec = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    roots = (
        ec / "models_ph" / sub,
        Path("/tmp/studio_cc0_cache/models_ph") / sub,
        Path("/mnt/studio_cache/cc0/models_ph") / sub,
    )
    for d in roots:
        if d.is_dir():
            for fp in sorted(d.glob("*.gltf")) + sorted(d.glob("*.glb")):
                if fp.is_file():
                    return fp
    return None


def _load_ph_prop(
    asset_id: str,
    root_name: str,
    col: Any,
    parent: Any,
    loc: tuple[float, float, float],
    rot_z_deg: float,
    max_dim: float,
    res: str = "2k",
) -> Any | None:
    """Load cached PolyHaven glTF prop offline-first (zero network hit when cached), grounded at `loc`."""
    try:
        local = _find_cached_ph_gltf(asset_id, res=res)
        if local is not None:
            root = cc0_assets.import_3d_asset(local, root_name=root_name, collection=col, target_max_dim_m=max_dim, ground_z0=True)
        else:
            root = cc0_assets.load_polyhaven_model(asset_id, res=res, root_name=root_name, collection=col, target_max_dim_m=max_dim, ground_z0=True)
        if root is None:
            return None
        root.parent = parent
        root.location = Vector(loc)
        root.rotation_euler = Euler((0.0, 0.0, math.radians(float(rot_z_deg))), "XYZ")
        return root
    except Exception as exc:
        print(f"[P16 V3 WARN] Could not load PH prop {asset_id}: {exc}", flush=True)
        return None


def _rebuild_plaster_in_place(
    mat_name: str,
    local_root: Any,
    tint_lo: tuple[float, float, float, float],
    tint_hi: tuple[float, float, float, float],
    ao_dist: float = 0.58,
    ao_min: float = 0.28,
    scale: float = 0.85,
    norm_str: float = 0.82,
) -> bool:
    """Replace flat procedural grey plaster with cached 2K `white_plaster_02` + moody warm-taupe tint + corner AO."""
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return False
    maps = BENV.resolve_pbr_maps("white_plaster_02", source="ph", res="2k", drop_metallic=True)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n = nt.nodes.new
    out, bsdf, tc, mp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping")
    if local_root is not None:
        tc.object = local_root
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # Warm moody slate-taupe plaster base with subtle large-scale tonal richness
    n_var = n("ShaderNodeTexNoise")
    n_var.inputs["Scale"].default_value, n_var.inputs["Detail"].default_value = 1.6, 4.0
    nt.links.new(tc.outputs["Object"], n_var.inputs["Vector"])
    m_tint = n("ShaderNodeMix")
    m_tint.data_type, m_tint.blend_type, m_tint.clamp_factor = "RGBA", "MIX", True
    m_tint.inputs[6].default_value, m_tint.inputs[7].default_value = tint_lo, tint_hi
    nt.links.new(n_var.outputs["Fac"], m_tint.inputs[0])
    col_sock: Any = m_tint.outputs[2]

    def _box_img(key: str, non_color: bool) -> Any | None:
        fp = maps.get(key)
        if not fp or not Path(fp).is_file():
            return None
        ti = n("ShaderNodeTexImage")
        ti.image = bpy.data.images.load(str(fp), check_existing=True)
        ti.image.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
        ti.projection, ti.projection_blend = "BOX", 0.25
        nt.links.new(mp.outputs["Vector"], ti.inputs["Vector"])
        return ti.outputs["Color"]

    if (alb := _box_img("albedo", False)) is not None:
        hsv = n("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.25, 1.05
        mx_a = n("ShaderNodeMix")
        mx_a.data_type, mx_a.blend_type, mx_a.clamp_factor, mx_a.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
        nt.links.new(alb, hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], mx_a.inputs[6])
        nt.links.new(col_sock, mx_a.inputs[7])
        col_sock = mx_a.outputs[2]

    # Deep architectural AmbientOcclusion corner & molding shadows
    ao = n("ShaderNodeAmbientOcclusion")
    ao.name, ao.samples, ao.inputs["Distance"].default_value = "V3_WallCornerAO", 12, float(ao_dist)
    mr_ao = n("ShaderNodeMapRange")
    mr_ao.clamp = True
    mr_ao.inputs["To Min"].default_value, mr_ao.inputs["To Max"].default_value = float(ao_min), 1.0
    mx_ao = n("ShaderNodeMix")
    mx_ao.data_type, mx_ao.blend_type, mx_ao.clamp_factor, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.85
    nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])
    nt.links.new(col_sock, mx_ao.inputs[6])
    nt.links.new(mr_ao.outputs["Result"], mx_ao.inputs[7])
    nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"])

    if (rgh := _box_img("roughness", True)) is not None:
        mr_r = n("ShaderNodeMapRange")
        mr_r.clamp = True
        mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = 0.70, 0.88
        nt.links.new(rgh, mr_r.inputs["Value"])
        nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.80

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.26

    norm_prev: Any = None
    if (nrm := _box_img("normal", True)) is not None:
        nm = n("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = float(norm_str)
        nt.links.new(nrm, nm.inputs["Color"])
        norm_prev = nm.outputs["Normal"]
    ns_b, bmp = n("ShaderNodeTexNoise"), n("ShaderNodeBump")
    ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value = 28.0, 6.0
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.14, 0.0018
    nt.links.new(tc.outputs["Object"], ns_b.inputs["Vector"])
    nt.links.new(ns_b.outputs["Fac"], bmp.inputs["Height"])
    if norm_prev is not None:
        nt.links.new(norm_prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return True


def _upgrade_lamp_curtain_and_lights(col: Any, env: dict[str, Any], C: Any) -> dict[str, Any]:
    """Boost 2700K warm amber lamp shade halation, 7800K moonlight sheer curtain glow, and moody wall wash."""
    for m_nm, boost in (("Mat_P16_LampShade", 1.85), ("Mat_P16_SideLampShade", 1.70)):
        if (m := bpy.data.materials.get(m_nm)) and m.use_nodes:
            for nd in m.node_tree.nodes:
                if nd.type == "MAP_RANGE" and nd.inputs["To Min"].default_value > 1.0:
                    nd.inputs["To Min"].default_value *= boost
                    nd.inputs["To Max"].default_value *= boost
                elif nd.type == "VALTORGB":
                    elems = nd.color_ramp.elements
                    if len(elems) >= 2:
                        elems[0].color = (1.00, 0.62, 0.18, 1.0)
                        elems[-1].color = (0.86, 0.30, 0.06, 1.0)
    if (mc := bpy.data.materials.get("Mat_P16_SheerCurtain")) and mc.use_nodes:
        for nd in mc.node_tree.nodes:
            if nd.type == "BSDF_TRANSLUCENT":
                nd.inputs["Color"].default_value = (0.34, 0.58, 1.00, 1.0)
            elif nd.type == "BSDF_PRINCIPLED":
                nd.inputs["Base Color"].default_value = (0.50, 0.58, 0.72, 1.0)

    lmap = env.get("light_map") or {}
    for lk, rgb, en_mul in (
        ("lamp", (1.00, 0.50, 0.15), 1.45),
        ("side_lamp", (1.00, 0.52, 0.16), 1.60),
        ("warm_key", (1.00, 0.64, 0.28), 0.92),
        ("warm_fill", (1.00, 0.70, 0.40), 0.55),
        ("moon_rim", (0.34, 0.60, 1.00), 0.85),
        ("moon_shaft", (0.38, 0.64, 1.00), 1.05),
        ("moon_win_south", (0.32, 0.58, 1.00), 0.95),
    ):
        if (lo := lmap.get(lk)) is not None and lo.data is not None:
            lo.data.color = rgb
            ad = lo.data.animation_data
            if ad and ad.action:
                for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                    if fc.data_path == "energy":
                        for kp in fc.keyframe_points:
                            kp.co.y *= en_mul
                            kp.handle_left.y *= en_mul
                            kp.handle_right.y *= en_mul
            else:
                lo.data.energy *= en_mul

    # Warm 2700K amber headboard plaster wall wash + corner desk-lamp glow pool
    wash = BENV._add_light(
        "L_P16_V3_AmberWallPool", col, "AREA", (-1.12, 1.42, 1.38), (-0.85, 2.38, 1.65),
        38.0, (1.00, 0.52, 0.16), 0.55, 0.55, 82.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.15,
    )
    desk_pt = BENV._add_light(
        "L_P16_V3_DeskLampGlow", col, "POINT", (-1.50, 1.98, 1.44), None,
        32.0, (1.00, 0.54, 0.18), 0.08, 0.08, 85.0, vis_glossy=True, vis_diffuse=True, spec_fac=0.45,
    )
    tf = int(getattr(C, "TOTAL_FRAMES", 1440))
    for lo, en in ((wash, 38.0), (desk_pt, 32.0)):
        BENV._kf_energy(lo, ((1, en), (672, en), (673, en * 0.15), (692, en * 0.15), (693, en), (tf, en)))
    return {"amber_wall_pool": wash, "desk_lamp_glow": desk_pt}


def _add_bedroom_dressing(col: Any, env_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Add walnut corner dresser, floating bookshelf, cached PolyHaven lamp & books, and warm Edison string lights."""
    walnut = mats.get("walnut") or bpy.data.materials.get("Mat_P16_WalnutWood")
    brass = mats.get("brass") or bpy.data.materials.get("Mat_P16_BrushedBrass")
    furn: list[Any] = []
    if walnut is not None:
        # Grounded walnut corner dresser in back-left bokeh alcove (X=-2.18..-1.40, Y=1.84..2.34, Z=0..1.08)
        specs = (
            ("V3_DresserTop", -2.20, -1.38, 1.82, 2.36, 1.052, 1.080, 0.003),
            ("V3_DresserBody", -2.18, -1.40, 1.84, 2.34, 0.100, 1.052, 0.0025),
            ("V3_DresserLegFL", -2.16, -2.11, 1.86, 1.91, 0.000, 0.100, 0.002),
            ("V3_DresserLegFR", -1.47, -1.42, 1.86, 1.91, 0.000, 0.100, 0.002),
            ("V3_DresserLegBL", -2.16, -2.11, 2.27, 2.32, 0.000, 0.100, 0.002),
            ("V3_DresserLegBR", -1.47, -1.42, 2.27, 2.32, 0.000, 0.100, 0.002),
            ("V3_WallShelf", -1.40, -0.76, 2.15, 2.39, 1.620, 1.656, 0.003),
        )
        furn.extend(BENV.box_mesh(nm, x0, x1, y0, y1, z0, z1, [walnut], col, env_root, bevel=bv, plank_uv=True) for nm, x0, x1, y0, y1, z0, z1, bv in specs)
        if brass is not None:
            for kz in (0.34, 0.62, 0.88):
                furn.append(BENV.box_mesh(f"V3_DresserPull_{int(kz * 100)}", -1.87, -1.71, 1.824, 1.842, kz, kz + 0.014, [brass], col, env_root, bevel=0.002))

    # Real cached PolyHaven 3D bedroom props in soft twilight bokeh
    desk_lamp = _load_ph_prop("desk_lamp_arm_01", "Prop_P16_V3_DeskLamp", col, env_root, (-1.54, 2.02, 1.080), -46.0, 0.52)
    books_dresser = _load_ph_prop("book_encyclopedia_set_01", "Prop_P16_V3_BooksDresser", col, env_root, (-1.94, 2.12, 1.080), 14.0, 0.38)
    books_shelf = _load_ph_prop("book_encyclopedia_set_01", "Prop_P16_V3_BooksShelf", col, env_root, (-1.08, 2.26, 1.656), 6.0, 0.34)
    string_lights = V3LOOK.add_cinema_string_lights(
        "V3_P16_BedroomStringLights", (-2.12, 2.28, 2.82), (1.18, 2.28, 2.82),
        count=9, sag=0.09, rgb=(1.0, 0.60, 0.20), energy=18.0,
    )
    return {"furniture": furn, "desk_lamp": desk_lamp, "books_dresser": books_dresser, "books_shelf": books_shelf, "string_lights": string_lights}


def _add_single_entry_tear_and_tufts(col: Any, C: Any) -> dict[str, Any]:
    """Build visible ragged -Y entry hole + dark throat + wispy white cotton tufts on Mattress #1 (active through f0532)."""
    import bmesh  # noqa: PLC0415

    f_in, tf, origin = int(C.EV["mattress1_entry"]), int(C.TOTAL_FRAMES), Vector((0.0, float(C.Y_SINGLE_FRONT) - 0.003, float(C.Z_LINE)))
    m_tear = bpy.data.materials.get("Mat_P16_ExitTearTicking") or bpy.data.materials.get("Mat_P16_SingleTicking")
    m_void, m_cot = bpy.data.materials.get("Mat_P16_ExitThroatDark"), bpy.data.materials.get("Mat_P16_CottonBatting")
    if m_void is None:
        m_void = bpy.data.materials.new("Mat_P16_EntryThroatDark"); m_void.use_nodes = True
        if (bv := V3LOOK._find_principled(m_void)) is not None: bv.inputs["Base Color"].default_value, bv.inputs["Roughness"].default_value = (0.010, 0.009, 0.008, 1.0), 0.96
    bm, ns_r, nr_r = bmesh.new(), 28, 5
    rgs = [[bm.verts.new((rr * math.cos(a), yy, rr * math.sin(a))) for i in range(ns_r) for a in (2.0 * math.pi * i / ns_r,) for jag in (1.0 + (0.26 if j <= 2 else 0.08) * math.sin(5.0 * a + 1.1) + 0.14 * math.cos(8.0 * a - 0.6),) for rr in ((0.003, 0.015, 0.025, 0.044, 0.072)[j] * jag,) for yy in ((0.022, 0.008, -0.014 - 0.005 * math.sin(6.0 * a), -0.007, 0.005)[j],)] for j in range(nr_r)]
    for j in range(nr_r - 1):
        for i in range(ns_r):
            f = bm.faces.new((rgs[j][i], rgs[j + 1][i], rgs[j + 1][(i + 1) % ns_r], rgs[j][(i + 1) % ns_r])); f.smooth, f.material_index = True, (1 if j < 2 else 0)
    for p in range(8):
        a0, plen = 2.0 * math.pi * (p + 0.18 * math.sin(p * 3.1)) / 8.0, 0.020 + 0.012 * ((p * 7) % 4) / 3.0; ca, sa = math.cos(a0), math.sin(a0)
        pr = [[bm.verts.new(((0.019 + (0.014 + 0.55 * plen) * (u ** 1.3)) * ca + k * (0.011 - 0.009 * (u ** 1.2)) * (-sa), -0.006 - plen * math.sin(min(math.pi * 0.72, u * 1.95)) - 0.002 * abs(k), (0.019 + (0.014 + 0.55 * plen) * (u ** 1.3)) * sa + k * (0.011 - 0.009 * (u ** 1.2)) * ca)) for k in (-1.0, 0.0, 1.0)] for s in range(4) for u in (s / 3.0,)]
        for s in range(3):
            for k in (0, 1): f = bm.faces.new((pr[s][k], pr[s + 1][k], pr[s + 1][k + 1], pr[s][k + 1])); f.smooth, f.material_index = True, 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new("P16_Single_EntryTear_Mesh")
    me.materials.append(m_tear or m_void); me.materials.append(m_void); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    tear_o = bpy.data.objects.new("P16_Single_EntryTear", me); tear_o.location, tear_o.visible_shadow = origin, False; col.objects.link(tear_o)
    for fr, sc in ((f_in, 0.10), (f_in + 4, 1.06), (f_in + 10, 1.0), (534, 1.0), (542, 0.45), (546, 0.06)): tear_o.scale = Vector((sc, sc, sc)); tear_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(tear_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(tear_o, [(f_in, 546)], total_frames=tf)

    bm_c = bmesh.new()
    for k in range(10):
        a, r_k, dy_k = 2.0 * math.pi * k / 10.0 + 0.25 * math.sin(k * 2.3), 0.014 + 0.022 * ((k * 5) % 4) / 3.0, -0.008 - 0.036 * ((k * 3) % 5) / 4.0
        ctr, rr, res = Vector((r_k * math.cos(a), dy_k, r_k * math.sin(a))), 0.008 + 0.006 * ((k * 7) % 3) / 2.0, bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=1.0)
        for v in res["verts"]:
            w = 0.54 + 0.46 * abs(math.sin(2.8 * v.co.x + 2.1 * v.co.y + k) * math.cos(3.0 * v.co.z - 2.3 * v.co.x + k * 0.7))
            v.co = ctr + Vector((rr * v.co.x * w, rr * 1.35 * v.co.y * w, rr * v.co.z * w))
    for f in bm_c.faces: f.smooth = True
    me_c = bpy.data.meshes.new("P16_Entry_CottonTufts_Mesh"); me_c.materials.append(m_cot or m_tear or m_void); bm_c.normal_update(); bm_c.to_mesh(me_c); bm_c.free(); me_c.update()
    cot_o = bpy.data.objects.new("P16_Entry_CottonTufts", me_c); cot_o.location, cot_o.visible_shadow = origin, False; col.objects.link(cot_o)
    for fr, sc in ((f_in, 0.08), (f_in + 6, 1.0), (526, 0.92), (532, 1.08), (538, 0.65), (546, 0.05)): cot_o.scale = Vector((sc, sc, sc)); cot_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(cot_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(cot_o, [(f_in, 546)], total_frames=tf)
    return {"entry_tear": tear_o, "entry_cotton": cot_o}


def prepare_p16_v3_bedroom(scene: Any, col: Any, env: dict[str, Any], C: Any) -> dict[str, Any]:
    """Upgrade bedroom plaster (white_plaster_02_2k + corner AO), 2700K/7800K practicals, PH dressing & entry tear."""
    _ = scene
    env_root = env.get("env_root") if isinstance(env, dict) else None
    mats = env.get("materials") if isinstance(env, dict) else {}
    wall_ok = _rebuild_plaster_in_place("Mat_P16_WarmPlasterWall", env_root, (0.145, 0.118, 0.098, 1.0), (0.195, 0.162, 0.136, 1.0), ao_dist=0.58, ao_min=0.26, scale=0.82, norm_str=0.84)
    ceil_ok = _rebuild_plaster_in_place("Mat_P16_NightCeiling", env_root, (0.115, 0.098, 0.088, 1.0), (0.155, 0.134, 0.120, 1.0), ao_dist=0.68, ao_min=0.28, scale=0.72, norm_str=0.62)
    lights_v3 = _upgrade_lamp_curtain_and_lights(col, env if isinstance(env, dict) else {}, C)
    dressing = _add_bedroom_dressing(col, env_root, mats if isinstance(mats, dict) else {})
    entry_vfx = _add_single_entry_tear_and_tufts(col, C)

    # Pre-upgrade boots explicitly so leather shader is never caught by jeans multi-slot material order
    if (bm := bpy.data.materials.get("Mat_Goyal_Espresso_Boots")) is not None and (bs := V3LOOK._find_principled(bm)) is not None:
        V3LOOK._splice_micro_bump(bm.node_tree, bs, "V3_LeatherBump", 240.0, 48.0, 0.22, 0.0018, wave=False)
        V3LOOK._splice_ao_base(bm.node_tree, bs, dist=0.14, strength=0.40)
        if not bs.inputs["Roughness"].is_linked:
            bs.inputs["Roughness"].default_value = 0.44
        if "Coat Weight" in bs.inputs:
            bs.inputs["Coat Weight"].default_value = 0.12

    bokeh_pts = [
        (-1.18, 1.55, 0.960, 0.036, (1.00, 0.62, 0.22), 24.0),   # Nightstand bedside lamp bulb glow
        (-2.22, -1.16, 0.905, 0.032, (1.00, 0.60, 0.20), 18.0),  # South side-table lamp bulb glow
        (-1.50, 1.98, 1.440, 0.025, (1.00, 0.64, 0.24), 24.0),   # Articulated PolyHaven desk lamp bulb glow
        (-3.08, 0.68, 1.960, 0.078, (0.70, 0.84, 1.00), 9.5),    # Moon orb outside sheer window alcove
        (-3.08, 1.28, 1.420, 0.034, (1.00, 0.72, 0.34), 14.0),   # Distant warm twilight exterior bokeh
    ]
    return {"wall_plaster_2k": wall_ok, "ceil_plaster_2k": ceil_ok, "lights": lights_v3, "dressing": dressing, "entry_vfx": entry_vfx, "bokeh_points": bokeh_pts}


def gate_v3_lights(v3_info: dict[str, Any], C: Any) -> None:
    """Gate V3 room rim/accent during Shot-2 dark Glock muzzle window & macro X-ray beats to preserve contrast."""
    tf = int(getattr(C, "TOTAL_FRAMES", 1440))
    for lo in (v3_info.get("rim"), v3_info.get("accent")):
        if lo is not None and lo.data is not None:
            base_e = float(lo.data.energy)
            BENV._kf_energy(lo, ((1, base_e), (672, base_e), (673, base_e * 0.12), (692, base_e * 0.12), (693, base_e), (742, base_e), (743, base_e * 0.18), (1176, base_e * 0.18), (1177, base_e), (tf, base_e)))
