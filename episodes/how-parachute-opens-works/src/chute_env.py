"""chute_env.py — Mode C Photoreal Aerial Valley, Seamless Daytime Horizon, Low Cumulus Deck & Beat 1A Jump Plane (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import parachute_contract as C
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
HDRI_ROT_Z_DEG = 22.0
SUN_RAY_DIR: tuple[float, float, float] = (-0.371, 0.560, -0.741)

ENV_ANCHORS: dict[str, Any] = {
    "skydiver_pos": C.SKYDIVER_POS, "pack_pos": C.PACK_POS,
    "ripcord_pos": C.RIPCORD_POS, "curved_pin_pos": C.CURVED_PIN_POS,
    "riser_top_z": C.RISER_TOP_Z, "slider_top_z": C.SLIDER_TOP_Z,
    "slider_bottom_z": C.SLIDER_BOTTOM_Z, "canopy_base_z": C.CANOPY_BASE_Z,
    "brand_pack_offset": C.BRAND_PACK_OFFSET, "brand_canopy_rib_offset": C.BRAND_CANOPY_RIB_OFFSET,
    "cloud_deck_z": C.CLOUD_DECK_Z, "farmland_z": C.FARMLAND_Z,
    "jump_plane_start": (4.2, 10.5, -0.4), "jump_plane_f96": (6.5, 14.5, 0.5),
    "jump_plane_end": (18.5, 34.0, 11.5), "jump_plane_hide_frame": 296,
    "hdri_rot_z_deg": HDRI_ROT_Z_DEG, "sun_ray_dir": SUN_RAY_DIR,
}


def valley_height(x: float, y: float) -> float:
    """Gentle rolling aerial farmland valley settling smoothly to a flat distant horizon (ZERO curved bowl rim!)."""
    r_m = math.hypot(x, y - 350.0)
    hills = (
        16.0 * math.sin(x * 0.0024 + 0.5) * math.cos(y * 0.0022 - 0.3)
        + 9.0 * math.sin(x * 0.0054 - y * 0.0048 + 1.2)
        + 4.5 * math.cos(x * 0.0102 + y * 0.0088 - 0.7)
    )
    fade_out = 1.0 - C.smoothstep(1800.0, 4400.0, r_m)
    return C.FARMLAND_Z + hills * (0.35 + 0.65 * C.smoothstep(120.0, 1200.0, r_m)) * fade_out


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None and obj.parent is None:
        obj.parent = parent
    return obj


def _finalize_bm(col: Any, name: str, bm: Any, mat: Any, parent: Any = None, *, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    return _link(col, bpy.data.objects.new(name, me), parent)


def _sanitize_glb(root: Any) -> list[Any]:
    meshes: list[Any] = []
    for obj in list(root.children_recursive):
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True)
        elif obj.type == "MESH":
            meshes.append(obj)
    return meshes


def _lift_world_horizon_haze(world: Any) -> None:
    """Blend lower HDRI horizon band into bright Rayleigh sky-blue haze matching terrain haze seamlessly."""
    if world is None or not world.use_nodes or not world.node_tree:
        return
    nt = world.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
    if out is None or not out.inputs["Surface"].is_linked:
        return
    orig_bg_sock = out.inputs["Surface"].links[0].from_socket
    nt.links.remove(out.inputs["Surface"].links[0])

    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.04, 0.16
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.92, 0.0
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    lp, mul = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath")
    mul.operation, mul.use_clamp = "MULTIPLY", True
    nt.links.new(mr.outputs["Result"], mul.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], mul.inputs[1])

    bg_haze = nt.nodes.new("ShaderNodeBackground")
    bg_haze.inputs["Color"].default_value = (0.64, 0.80, 0.97, 1.0)
    bg_haze.inputs["Strength"].default_value = 1.18

    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs["Value"], ms.inputs["Fac"])
    nt.links.new(orig_bg_sock, ms.inputs[1])
    nt.links.new(bg_haze.outputs["Background"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])


def _setup_high_altitude_world() -> Any:
    primary = C.ASSET_IDS.get("hdri_exterior", "kloofendal_48d_partly_cloudy_puresky")
    for hdri_id in (primary, "kloppenheim_06_puresky"):
        for res in ("4k", "2k"):
            exr = cc0.DEFAULT_CACHE_DIR / "hdris" / f"{hdri_id}_{res}.exr"
            override = exr if (exr.is_file() and exr.stat().st_size > 0) else None
            try:
                world = cc0.apply_hdri_world(hdri_id, res=res, strength=1.22, rot_z_deg=HDRI_ROT_Z_DEG, exr_path_override=override)
                _lift_world_horizon_haze(world)
                return world
            except Exception:  # noqa: BLE001
                continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Chute_HighAlt_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    return world


def _build_aerial_valley(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Broad 11.2km x 11.2km high-res aerial patchwork farmland valley dissolving smoothly into Rayleigh horizon."""
    farm_root = _link(col, bpy.data.objects.new("Env_Farmland_Root", None), parent)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=144, y_segments=144, size=1.0)
    uv = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x = 5600.0 * v.co.x
        y = 650.0 + 5600.0 * v.co.y
        v.co = Vector((x, y, valley_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x * 0.004, lp.vert.co.y * 0.004)
    terrain = _finalize_bm(col, "Env_Patchwork_Farmland", bm, mats.get("farmland_patchwork"), farm_root, smooth=True)
    terrain.visible_shadow = False

    kfs = list(range(1, C.TOTAL_FRAMES + 1, 30))
    if kfs[-1] != C.TOTAL_FRAMES:
        kfs.append(C.TOTAL_FRAMES)
    for fi in kfs:
        ff = float(fi)
        z_off = -35.0 + 0.85 * C.env_descent_z_offset(ff)
        glide_u = C.smoothstep(1320.0, float(C.TOTAL_FRAMES), ff)
        y_off = -6.0 * C.clamp((ff - 1.0) / 1320.0, 0.0, 1.0) - 48.0 * glide_u
        farm_root.location = Vector((0.0, y_off, z_off))
        farm_root.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(farm_root, "BEZIER", data_paths=("location",), handle_type="AUTO_CLAMPED")
    return {"farmland_root": farm_root, "farmland": terrain}


def _add_cloud_cluster_bm(bm: Any, cx: float, cy: float, cz: float, rad: float, seed: int, z_squash: float = 0.66) -> None:
    """Sculpted multi-lobe 3D cumulus formation with tall sunlit billowing dome and flat convective cloud base."""
    for li in range(8):
        ang = seed * 1.41 + li * 0.94
        dist = rad * (0.0 if li == 0 else (0.36 + 0.22 * (li % 3)))
        lr = rad * (0.74 if li == 0 else (0.38 + 0.12 * ((li + seed) % 3)))
        ox, oy = cx + dist * math.cos(ang), cy + dist * math.sin(ang) * 0.78
        oz = cz + (lr * 0.34 if li == 0 else (lr * 0.14 if li <= 2 else -lr * 0.05))
        for v in bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)["verts"]:
            p = v.co
            wob = 1.0 + 0.24 * math.sin(p.x * 3.6 + seed) * math.cos(p.y * 3.2 + li) + 0.16 * math.sin(p.z * 4.5 - ang)
            pz = p.z * (z_squash if p.z >= 0.0 else z_squash * 0.52)
            v.co = Vector((ox + p.x * lr * 1.24 * wob, oy + p.y * lr * 1.08 * wob, oz + pz * lr * wob))


def _build_cumulus_cloud_deck(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Layered 3D volumetric-feel cumulus clouds at realistic altitude offset above patchwork farmland."""
    croot = _link(col, bpy.data.objects.new("Env_CloudDeck_Root", None), parent)
    bm_deck = bmesh.new()
    deck_clusters = (
        (-210.0, 260.0, -96.0, 38.0), (225.0, 290.0, -102.0, 40.0), (-360.0, 480.0, -86.0, 52.0),
        (375.0, 510.0, -90.0, 48.0), (-155.0, 620.0, -104.0, 44.0), (165.0, 660.0, -98.0, 46.0),
        (-460.0, 240.0, -110.0, 50.0), (470.0, 260.0, -108.0, 48.0), (40.0, 880.0, -82.0, 64.0),
        (-340.0, 860.0, -80.0, 60.0), (440.0, 920.0, -84.0, 58.0),
    )
    for ci, (cx, cy, cz, rad) in enumerate(deck_clusters):
        _add_cloud_cluster_bm(bm_deck, cx, cy, cz, rad, ci, z_squash=0.66)
    puffs = _finalize_bm(col, "Env_Sunlit_CumulusPuffs", bm_deck, mats.get("cumulus_cloud_sunlit"), croot, smooth=True)
    puffs.visible_shadow = False

    for fi in range(1, C.TOTAL_FRAMES + 1, 60):
        ff = float(fi)
        puffs.location = Vector((0.0, -22.0 * C.smoothstep(1320.0, float(C.TOTAL_FRAMES), ff), -20.0 + 0.50 * C.env_descent_z_offset(ff)))
        puffs.keyframe_insert("location", frame=fi)
    puffs.location = Vector((0.0, -22.0, -20.0 + 0.50 * C.env_descent_z_offset(float(C.TOTAL_FRAMES))))
    puffs.keyframe_insert("location", frame=C.TOTAL_FRAMES)
    SA.set_fcurve_interp(puffs, "BEZIER", data_paths=("location",), handle_type="AUTO_CLAMPED")

    layer_specs = (
        ((-42.0, 46.0, -22.0, 8.2), (46.0, 52.0, -34.0, 9.0), (-60.0, 82.0, 4.0, 11.5), (58.0, 90.0, -40.0, 12.0)),
        ((40.0, 42.0, -28.0, 7.6), (-48.0, 60.0, -10.0, 9.4), (64.0, 86.0, 8.0, 11.5), (-52.0, 100.0, -32.0, 12.5)),
    )
    passing_objs: list[Any] = []
    span_z, z_lo = 148.0, -96.0
    for li, clusters in enumerate(layer_specs):
        bm_p = bmesh.new()
        for ci, (cx, cy, cz, rad) in enumerate(clusters):
            _add_cloud_cluster_bm(bm_p, cx, cy, cz, rad, li * 10 + ci, z_squash=0.62)
        obj = _finalize_bm(col, f"Env_Cloud_RushLayer_{li}", bm_p, mats.get("cumulus_cloud_sunlit"), croot, smooth=True)
        obj.visible_shadow = False

        cum_z = (li / 2.0) * span_z
        wrap_pre: set[int] = set()
        prev_wz = z_lo + (cum_z % span_z)
        obj.location = Vector((0.0, 0.0, prev_wz))
        obj.keyframe_insert("location", frame=1)
        for fi in range(2, 1290):
            st = C.slider_and_canopy_state(float(fi))
            cum_z += (44.0 * (st["airspeed_mph"] / C.TERMINAL_VEL_MPH) ** 1.35) / float(C.FPS)
            wz = z_lo + (cum_z % span_z)
            if wz < prev_wz - 40.0:
                obj.location = Vector((0.0, 0.0, prev_wz)); obj.keyframe_insert("location", frame=fi - 1)
                wrap_pre.add(fi - 1)
                obj.location = Vector((0.0, 0.0, wz)); obj.keyframe_insert("location", frame=fi)
            elif fi % 6 == 0 or fi == 1289:
                obj.location = Vector((0.0, 0.0, wz)); obj.keyframe_insert("location", frame=fi)
            prev_wz = wz
        ad = getattr(obj, "animation_data", None)
        if ad is not None and ad.action is not None:
            for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT" if int(round(kp.co.x)) in wrap_pre else "LINEAR"
        SA.keyframe_visibility(obj, ((1, 1280),), C.TOTAL_FRAMES)
        passing_objs.append(obj)
    return {"cloud_root": croot, "cumulus_deck": puffs, "cloud_wisps": passing_objs}


def _stage_jump_plane(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Stage Cessna 172 with glossy white/navy/orange livery, brushed aluminum struts/gear, dark glass & spinning prop blur."""
    glb_path = ASSETS_DIR / "jump_plane_cessna172.glb"
    if not glb_path.is_file():
        return None
    plane_root = cc0.import_3d_asset(glb_path, root_name="Env_JumpPlane_Cessna172", collection=col, ground_z0=False)
    plane_root.parent = parent
    prop_hidden: list[Any] = []
    for mo in _sanitize_glb(plane_root):
        low = mo.name.lower()
        if "tire" in low:
            rep = mats.get("rubber_gasket")
        elif "glass" in low:
            rep = mats.get("aircraft_cockpit_glass")
        elif low == "engine" or low.startswith("engine."):
            mo.hide_render = mo.hide_viewport = True
            prop_hidden.append(mo)
            continue
        elif "engine2" in low or "detail" in low:
            rep = mats.get("aircraft_metal_prop")
        else:
            rep = mats.get("aircraft_fuselage_white")
        if rep is not None:
            if not mo.data.materials:
                mo.data.materials.append(rep)
            else:
                for i in range(len(mo.data.materials)):
                    mo.data.materials[i] = rep
        mo.visible_shadow = False

    # Semi-transparent spinning motion-blurred propeller disc at exact prop hub (0.0, -3.77, 0.183)
    bm_p = bmesh.new()
    segs, r_prop = 36, 0.96
    ctr = bm_p.verts.new((0.0, 0.0, 0.0))
    ring = [bm_p.verts.new((r_prop * math.cos(2.0 * math.pi * k / segs), 0.0, r_prop * math.sin(2.0 * math.pi * k / segs))) for k in range(segs)]
    for k in range(segs):
        bm_p.faces.new((ctr, ring[k], ring[(k + 1) % segs]))
    prop_disc = _finalize_bm(col, "Env_JumpPlane_PropBlurDisc", bm_p, mats.get("aircraft_prop_blur"), plane_root, smooth=True)
    prop_disc.location = Vector((0.0, -3.77, 0.183))
    prop_disc.visible_shadow = False
    for fi, ang in ((1, 0.0), (295, math.radians(14400.0))):
        prop_disc.rotation_euler = Euler((0.0, ang, 0.0), "XYZ")
        prop_disc.keyframe_insert("rotation_euler", frame=fi)

    plane_root.scale = (0.64, 0.64, 0.64)
    for fi, loc, rot in (
        (1, ENV_ANCHORS["jump_plane_start"], (8.0, -18.0, 128.0)),
        (96, ENV_ANCHORS["jump_plane_f96"], (12.0, -24.0, 122.0)),
        (295, ENV_ANCHORS["jump_plane_end"], (18.0, -32.0, 110.0)),
    ):
        plane_root.location = Vector(loc)
        plane_root.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ")
        plane_root.keyframe_insert("location", frame=fi)
        plane_root.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(plane_root, "BEZIER", data_paths=("location", "rotation_euler"), handle_type="AUTO_CLAMPED")
    for obj in [plane_root, *plane_root.children_recursive]:
        if obj in prop_hidden:
            obj.hide_render = obj.hide_viewport = True
            continue
        SA.keyframe_visibility(obj, ((1, 295),), total_frames=C.TOTAL_FRAMES)
    return plane_root


def _add_area_fill(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], sx: float, sy: float, spread_deg: float, parent: Any,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size, ld.size_y = float(energy), color, "RECTANGLE", float(sx), float(sy)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0, 0, 0), "XYZ")
    for attr in ("visible_camera", "visible_glossy", "visible_transmission"):
        if hasattr(obj, attr):
            setattr(obj, attr, False)
    return _link(col, obj, parent)


def _build_mode_c_lighting(col: Any, parent: Any) -> dict[str, Any]:
    """Crisp 0.7 deg front-3/4 high-altitude `SUN` (`-Y -> +Y`) + sky/cloud-bounce `AREA` fills."""
    lroot = _link(col, bpy.data.objects.new("Env_Lights_Root", None), parent)
    sun_d = bpy.data.lights.new("Env_HighAlt_Sun_Key", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 5.6, (1.0, 0.96, 0.89), math.radians(0.70)
    sun = bpy.data.objects.new("Env_HighAlt_Sun_Key", sun_d)
    sun.rotation_euler = Vector(SUN_RAY_DIR).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    _link(col, sun, lroot)
    return {
        "lights_root": lroot, "sun": sun,
        "cloud_bounce": _add_area_fill(col, "Env_CloudBounce_UnderFill", (-2.6, -8.8, -4.4), (0.0, 0.0, 2.2), 1450.0, (0.92, 0.96, 1.00), 14.0, 8.0, 118.0, lroot),
        "sky_front": _add_area_fill(col, "Env_Sky_FrontLeftFill", (-6.4, -10.5, 6.2), (0.0, 0.0, 2.4), 1280.0, (0.80, 0.91, 1.00), 12.0, 6.0, 115.0, lroot),
        "slider_fill": _add_area_fill(col, "Env_Slider_MacroSoftFill", (2.0, -4.2, 5.4), (0.0, 0.0, 3.45), 340.0, (0.98, 0.97, 1.00), 4.2, 2.8, 100.0, lroot),
    }


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Mode C high-altitude sky, patchwork farmland valley, 3D cumulus deck & Cessna 172 with livery/prop blur."""
    world = _setup_high_altitude_world()
    root = (local_roots or {}).get("env") or bpy.data.objects.new("Env_HighAltitude_Root", None)
    _link(col, root)
    if local_roots is not None:
        local_roots.setdefault("env", root)
    out: dict[str, Any] = {"world": world, "env_root": root, "anchors": ENV_ANCHORS}
    out.update(_build_aerial_valley(col, mats, root))
    out.update(_build_cumulus_cloud_deck(col, mats, root))
    out["jump_plane"] = _stage_jump_plane(col, mats, root)
    out.update(_build_mode_c_lighting(col, root))
    print("[Env V2.2] Mode C Patchwork Farmland Valley + Rayleigh Horizon + 3D Cumulus + Cessna 172 Livery/PropBlur ready.", flush=True)
    return out
