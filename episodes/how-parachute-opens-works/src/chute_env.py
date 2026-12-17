"""chute_env.py — Mode C 12,000-ft Dropzone Valley + Airfield Runway, Seamless Rayleigh Sky, 3D Cumulus, 5600K Sun & Cessna (<= 350 lines)."""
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
HDRI_ROT_Z_DEG = 24.0
# Crisp 5600K high-altitude 3/4 side-high sunlight (blasts through backlit canopy + punchy visor/grommet speculars!)
SUN_RAY_DIR: tuple[float, float, float] = (-0.560, 0.180, -0.808)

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
    """Expansive gentle 12,000-ft dropzone valley floor sloping softly to horizon (ZERO white Play-Doh mountain wall!)."""
    r_m = math.hypot(x, y - 550.0)
    # Flat airfield apron zone around (-270, 550) transitioning into gentle rolling farmland terrain (+-14m max)
    apron_flat = C.smoothstep(280.0, 740.0, math.hypot(x + 270.0, y - 550.0))
    rolling = (
        9.5 * math.sin(x * 0.0014 + 0.4) * math.cos(y * 0.0012 - 0.5)
        + 5.2 * math.sin(x * 0.0031 - y * 0.0027 + 1.1)
        + 2.8 * math.cos(x * 0.0064 + y * 0.0056 - 0.8)
    ) * apron_flat
    # Subtle earth-curvature drop beyond 5.5km so horizon blends cleanly into bright Rayleigh daytime sky
    curve_drop = -42.0 * C.smoothstep(5200.0, 9200.0, r_m)
    return C.FARMLAND_Z + rolling + curve_drop


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None and obj.parent is None:
        obj.parent = parent
    return obj


def _finalize_bm(col: Any, name: str, bm: Any, mats: Any, parent: Any = None, *, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    mlist = mats if isinstance(mats, (list, tuple)) else [mats]
    for m in mlist:
        if m is not None:
            me.materials.append(m)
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
    """Keep real 4K HDRI sky intact above horizon (`Z > +0.025`) & feather below-horizon rays seamlessly into Rayleigh mist."""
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
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.10, 0.025
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.72, 0.0
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    lp, mul = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath")
    mul.operation, mul.use_clamp = "MULTIPLY", True
    nt.links.new(mr.outputs["Result"], mul.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], mul.inputs[1])

    bg_haze = nt.nodes.new("ShaderNodeBackground")
    bg_haze.inputs["Color"].default_value = (0.34, 0.50, 0.74, 1.0)
    bg_haze.inputs["Strength"].default_value = 1.15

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
                world = cc0.apply_hdri_world(hdri_id, res=res, strength=1.60, rot_z_deg=HDRI_ROT_Z_DEG, exr_path_override=override)
                _lift_world_horizon_haze(world)
                return world
            except Exception:  # noqa: BLE001
                continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Chute_HighAlt_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    return world


def _build_dropzone_airfield(col: Any, mats: dict[str, Any], farm_root: Any) -> Any:
    import chute_airfield as AF
    return AF.build_dropzone_airfield(col, mats, farm_root, valley_height, _finalize_bm)


def _build_aerial_valley(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Expansive 18km x 18km (`128x128`) dropzone farmland valley + conformed airfield fading seamlessly into daytime sky."""
    farm_root = _link(col, bpy.data.objects.new("Env_Farmland_Root", None), parent)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x = 9000.0 * v.co.x
        y = 1100.0 + 9000.0 * v.co.y
        v.co = Vector((x, y, valley_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x * 0.002, lp.vert.co.y * 0.002)
    terrain = _finalize_bm(col, "Env_Patchwork_Farmland", bm, mats.get("farmland_patchwork"), farm_root, smooth=True)
    terrain.visible_shadow = False
    airfield = _build_dropzone_airfield(col, mats, farm_root)

    kfs = list(range(1, C.TOTAL_FRAMES + 1, 30))
    if kfs[-1] != C.TOTAL_FRAMES:
        kfs.append(C.TOTAL_FRAMES)
    for fi in kfs:
        ff = float(fi)
        z_off = -25.0 + 0.80 * C.env_descent_z_offset(ff)
        glide_u = C.smoothstep(1320.0, float(C.TOTAL_FRAMES), ff)
        y_off = -6.0 * C.clamp((ff - 1.0) / 1320.0, 0.0, 1.0) - 52.0 * glide_u
        farm_root.location = Vector((0.0, y_off, z_off))
        farm_root.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(farm_root, "BEZIER", data_paths=("location",), handle_type="AUTO_CLAMPED")
    return {"farmland_root": farm_root, "farmland": terrain, "airfield": airfield}


def _add_cloud_cluster_bm(bm: Any, cx: float, cy: float, cz: float, rad: float, seed: int, z_squash: float = 0.82) -> None:
    """Sculpted tall multi-lobe 3D cumulus puff (genuinely volumetric silhouette, ZERO flat stamped ground pancake!)."""
    for li in range(9):
        ang = seed * 1.47 + li * 0.84
        dist = rad * (0.0 if li == 0 else (0.36 + 0.24 * (li % 3)))
        lr = rad * (0.76 if li == 0 else (0.40 + 0.14 * ((li + seed) % 3)))
        ox, oy = cx + dist * math.cos(ang), cy + dist * math.sin(ang) * 0.84
        oz = cz + (lr * 0.44 if li == 0 else (lr * 0.22 if li <= 3 else -lr * 0.06))
        for v in bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)["verts"]:
            p = v.co
            wob = 1.0 + 0.22 * math.sin(p.x * 3.4 + seed) * math.cos(p.y * 3.0 + li) + 0.16 * math.sin(p.z * 4.2 - ang)
            pz = p.z * (z_squash if p.z >= 0.0 else z_squash * 0.56)
            v.co = Vector((ox + p.x * lr * 1.16 * wob, oy + p.y * lr * 1.06 * wob, oz + pz * lr * wob))


def _build_cumulus_cloud_deck(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Depth-separated 3D cumulus puffs placed on wide lateral valley flanks (ZERO clouds behind slider/wingtips/diver!)."""
    croot = _link(col, bpy.data.objects.new("Env_CloudDeck_Root", None), parent)
    bm_deck = bmesh.new()
    # Verified peripheral flank coordinates so hero silhouettes ALWAYS pop against clean blue sky or crisp farmland
    deck_clusters = (
        (-520.0, 290.0, -198.0, 34.0), (560.0, 320.0, -206.0, 36.0),
        (-980.0, 620.0, -212.0, 44.0), (1120.0, 680.0, -216.0, 44.0),
        (-1650.0, 1180.0, -222.0, 52.0), (1950.0, 1260.0, -226.0, 52.0),
    )
    for ci, (cx, cy, cz, rad) in enumerate(deck_clusters):
        _add_cloud_cluster_bm(bm_deck, cx, cy, cz, rad, ci, z_squash=0.82)
    puffs = _finalize_bm(col, "Env_Sunlit_CumulusPuffs", bm_deck, mats.get("cumulus_cloud_sunlit"), croot, smooth=True)
    puffs.visible_shadow = False
    for fi in (*range(1, C.TOTAL_FRAMES + 1, 60), C.TOTAL_FRAMES):
        ff = float(fi)
        puffs.location = Vector((0.0, -24.0 * C.smoothstep(1320.0, float(C.TOTAL_FRAMES), ff), -15.0 + 0.45 * C.env_descent_z_offset(ff)))
        puffs.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(puffs, "BEZIER", data_paths=("location",), handle_type="AUTO_CLAMPED")
    return {"cloud_root": croot, "cumulus_deck": puffs, "cloud_wisps": []}


def _stage_jump_plane(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Stage Cessna 172 with glossy riveted white/navy/orange livery, reflective tinted cockpit glass & crisp spinning prop blur."""
    glb_path = ASSETS_DIR / "jump_plane_cessna172.glb"
    if not glb_path.is_file():
        return None
    plane_root = cc0.import_3d_asset(glb_path, root_name="Env_JumpPlane_Cessna172", collection=col, ground_z0=False)
    plane_root.parent = parent
    prop_hidden: list[Any] = []
    for mo in _sanitize_glb(plane_root):
        low = mo.name.lower()
        if "tire" in low: rep = mats.get("rubber_gasket")
        elif "glass" in low: rep = mats.get("aircraft_cockpit_glass")
        elif low == "engine" or low.startswith("engine."):
            mo.hide_render = mo.hide_viewport = True; prop_hidden.append(mo); continue
        elif "engine2" in low or "detail" in low: rep = mats.get("aircraft_metal_prop")
        else: rep = mats.get("aircraft_fuselage_white")
        if rep is not None:
            if not mo.data.materials: mo.data.materials.append(rep)
            else:
                for i in range(len(mo.data.materials)): mo.data.materials[i] = rep
        mo.visible_shadow = False

    bm_p, segs, r_prop = bmesh.new(), 40, 0.98
    ctr = bm_p.verts.new((0.0, 0.0, 0.0))
    ring = [bm_p.verts.new((r_prop * math.cos(2.0 * math.pi * k / segs), 0.0, r_prop * math.sin(2.0 * math.pi * k / segs))) for k in range(segs)]
    for k in range(segs):
        bm_p.faces.new((ctr, ring[k], ring[(k + 1) % segs]))
    prop_disc = _finalize_bm(col, "Env_JumpPlane_PropBlurDisc", bm_p, mats.get("aircraft_prop_blur"), plane_root, smooth=True)
    prop_disc.location, prop_disc.visible_shadow = Vector((0.0, -3.77, 0.183)), False
    for fi, ang in ((1, 0.0), (295, math.radians(14400.0))):
        prop_disc.rotation_euler = Euler((0.0, ang, 0.0), "XYZ"); prop_disc.keyframe_insert("rotation_euler", frame=fi)

    plane_root.scale = (0.68, 0.68, 0.68)
    for fi, loc, rot in ((1, ENV_ANCHORS["jump_plane_start"], (8.0, -18.0, 128.0)), (96, ENV_ANCHORS["jump_plane_f96"], (12.0, -24.0, 122.0)), (295, ENV_ANCHORS["jump_plane_end"], (18.0, -32.0, 110.0))):
        plane_root.location, plane_root.rotation_euler = Vector(loc), Euler(tuple(math.radians(a) for a in rot), "XYZ")
        plane_root.keyframe_insert("location", frame=fi); plane_root.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(plane_root, "BEZIER", data_paths=("location", "rotation_euler"), handle_type="AUTO_CLAMPED")
    for obj in [plane_root, *plane_root.children_recursive]:
        if obj in prop_hidden: obj.hide_render = obj.hide_viewport = True; continue
        SA.keyframe_visibility(obj, ((1, 295),), total_frames=C.TOTAL_FRAMES)
    return plane_root


def _add_area_fill(col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], sx: float, sy: float, spread_deg: float, parent: Any) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size, ld.size_y = float(energy), color, "RECTANGLE", float(sx), float(sy)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0, 0, 0), "XYZ")
    for attr in ("visible_camera", "visible_glossy", "visible_transmission"):
        if hasattr(obj, attr): setattr(obj, attr, False)
    return _link(col, obj, parent)


def _build_mode_c_lighting(col: Any, parent: Any) -> dict[str, Any]:
    lroot = _link(col, bpy.data.objects.new("Env_Lights_Root", None), parent)
    sun_d = bpy.data.lights.new("Env_HighAlt_Sun_Key", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 9.6, (1.0, 0.968, 0.91), math.radians(0.85)
    sun = _link(col, bpy.data.objects.new("Env_HighAlt_Sun_Key", sun_d), lroot)
    sun.rotation_euler = Vector(SUN_RAY_DIR).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    return {
        "lights_root": lroot, "sun": sun,
        "cloud_bounce": _add_area_fill(col, "Env_CloudBounce_UnderFill", (-1.8, -6.5, -3.2), (0.0, 0.0, 1.2), 440.0, (0.94, 0.97, 1.00), 10.0, 6.0, 110.0, lroot),
        "sky_front": _add_area_fill(col, "Env_Sky_FrontLeftFill", (-6.2, -9.5, 5.2), (0.0, 0.0, 2.0), 395.0, (0.78, 0.90, 1.00), 10.0, 5.5, 108.0, lroot),
        "face_fill": _add_area_fill(col, "Env_Face_WarmSkyFill", (0.6, -2.6, 0.25), (0.0, 0.0, 0.38), 64.0, (1.00, 0.95, 0.89), 2.4, 1.8, 95.0, lroot),
    }


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    world = _setup_high_altitude_world()
    root = _link(col, (local_roots or {}).get("env") or bpy.data.objects.new("Env_HighAltitude_Root", None))
    if local_roots is not None: local_roots.setdefault("env", root)
    out: dict[str, Any] = {"world": world, "env_root": root, "anchors": ENV_ANCHORS}
    out.update(_build_aerial_valley(col, mats, root)); out.update(_build_cumulus_cloud_deck(col, mats, root))
    out["jump_plane"] = _stage_jump_plane(col, mats, root); out.update(_build_mode_c_lighting(col, root))
    print("[Env V2.6] Rectilinear 2K PBR Farmland + Recessed Corrugated Hangars + Feathered Verges + 3D Trees ready.", flush=True)
    return out
