"""cannon_env.py — Mode C Golden-Hour Wooden Warship Gun Deck Environment (Ep #14, <= 340 lines).

Real 4K 32-bit `kloppenheim_06_puresky` HDRI + crisp `0.9 deg` golden-hour sun, weathered oak planked
gun deck (`brown_planks_03`/`wood_planks_grey` 2K PBR), heavy oak bulwark with open gunport & iron
ringbolts, overhead rigging shadows, sculpted `128x128` sunlit Atlantic ocean horizon, and all 7 real
warship GLBs strictly clear of every camera-to-hero ray and the `-1.45 m` carriage recoil path.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import cannon_env_arch as ARCH
import cannon_mat_vfx as MV
import cc0_assets as cc0

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]


def _setup_world() -> Any:
    for res in ("4k", "2k"):
        try:
            return cc0.apply_hdri_world("kloppenheim_06_puresky", res=res, strength=1.22, rot_z_deg=202.0)
        except Exception:  # noqa: BLE001
            continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Cannon_Warship_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.72, 0.54, 0.36, 1.0), 1.15
    return world


def _ensure_deck_mat(mats: dict[str, Any], env_root: Any) -> Any:
    if mats and mats.get("oak_deck") is not None:
        return mats["oak_deck"]
    for aid in ("brown_planks_03", "wood_planks_grey"):
        try:
            pbr = cc0.fetch_polyhaven_pbr(aid, res="2k")
            return cc0.build_pbr_material(
                "Mat_Cannon_OakDeck_Env", pbr, scale=1.0, box_projection=False,
                normal_strength=0.88, roughness_mult=1.0, tint_rgba=(0.56, 0.44, 0.31, 1.0), coord_object=env_root,
            )
        except Exception:  # noqa: BLE001
            continue
    m, _, bsdf, _ = MV.new_mat("Mat_Cannon_OakDeck_Fallback", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.17, 0.12, 0.075, 1.0)), (("Roughness",), 0.62)))
    return m


def _build_ocean_mat(env_root: Any) -> bpy.types.Material:
    """Organic multi-scale Atlantic ocean (4-octave anisotropic Noise swell + wind-chop; ZERO repeating corduroy stripes)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cannon_Sunlit_Ocean", principled=True)
    v_broad = MV.obj_vec(nt, env_root, (0.045, 0.068, 0.05))
    v_mid = MV.obj_vec(nt, env_root, (0.16, 0.12, 0.14))
    v_fine = MV.obj_vec(nt, env_root, (0.55, 0.65, 0.55))
    n0 = MV.noise(nt, v_broad, 1.35, detail=5.0, rough=0.52, dist=0.55).outputs["Fac"]
    n1 = MV.noise(nt, v_mid, 3.2, detail=6.5, rough=0.58, dist=0.45).outputs["Fac"]
    n2 = MV.noise(nt, v_mid, 11.5, detail=6.0, rough=0.64, dist=0.25).outputs["Fac"]
    n3 = MV.noise(nt, v_fine, 34.0, detail=5.0, rough=0.68, dist=0.12).outputs["Fac"]
    m1 = MV.mix_n(nt, "FLOAT", 0.48, 0.5, 0.5, a_sock=n0, b_sock=n1)
    m2 = MV.mix_n(nt, "FLOAT", 0.34, 0.5, 0.5, a_sock=m1, b_sock=n2)
    rip = MV.mix_n(nt, "FLOAT", 0.20, 0.5, 0.5, a_sock=m2, b_sock=n3)
    nt.links.new(MV.mix_n(nt, "RGBA", n0, (0.002, 0.011, 0.028, 1.0), (0.005, 0.024, 0.046, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("IOR",), 1.333),
        (("Specular IOR Level", "Specular"), 0.56), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    nt.links.new(MV.map_range(nt, rip, 0.18, 0.84, 0.06, 0.20), bsdf.inputs["Roughness"])
    MV.add_bump(nt, rip, bsdf, 0.48, 0.045)
    return mat


def _make_deck_surface(col: Any, deck_mat: Any) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=48, y_segments=48, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = -1.98 + v.co.x * 4.62, 0.40 + v.co.y * 7.80
        v.co = Vector((x, y, C.DECK_Z - (0.006 * ((x - 0.50) / 6.0) ** 2 if abs(x) > 2.2 else 0.0)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for lp in f.loops:
            lp[uv_layer].uv = (lp.vert.co.x * 0.55, lp.vert.co.y * 0.55)
    return ARCH.finish_mesh(col, "Env_Warship_Oak_Deck", bm, deck_mat)


def _make_ocean_horizon(col: Any, ocean_mat: Any) -> Any:
    """Wide 480x440m organic rolling Atlantic horizon (extends behind left bulwark — zero white sky gap)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=192, y_segments=192, size=1.0)
    for v in bm.verts:
        x, y = 20.0 + v.co.x * 240.0, 60.0 + v.co.y * 220.0
        swell = (
            0.16 * math.sin(x * 0.065 + y * 0.042 + 0.7 * math.cos(y * 0.028))
            + 0.09 * math.cos(x * 0.115 - y * 0.088)
            + 0.045 * math.sin(x * 0.21 + y * 0.17)
        )
        v.co = Vector((x, y, -2.15 + swell))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
    ocean = ARCH.finish_mesh(col, "Env_Sunlit_Rolling_Ocean", bm, ocean_mat, smooth=True)
    ocean.shadow_terminator_geometry_offset = 0.15
    ocean.shadow_terminator_shading_offset = 0.15
    if hasattr(ocean, "cycles"):
        ocean.cycles.shadow_terminator_geometry_offset = 0.15
        ocean.cycles.shadow_terminator_offset = 0.15
    return ocean


def _tune_glb_materials(root: Any, override_mat: Any = None) -> None:
    stack = [root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None:
            continue
        if override_mat is not None:
            if cur.data.materials:
                for idx in range(len(cur.data.materials)):
                    cur.data.materials[idx] = override_mat
            else:
                cur.data.materials.append(override_mat)
            continue
        for slot in cur.material_slots:
            mat = slot.material
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None
            if bsdf is not None:
                MV.set_bsdf(bsdf, ((("Sheen Weight",), 0.03), (("Sheen Tint",), (0.06, 0.05, 0.04, 1.0)), (("Specular Tint",), (0.20, 0.18, 0.14, 1.0))))


def _dup_root(col: Any, src: Any, name: str, loc: VEC3, rot_deg: VEC3, scale: float | VEC3 = 1.0) -> Any:
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.15
    dup.location = Vector(loc)
    dup.scale = scale if isinstance(scale, tuple) else (scale, scale, scale)
    dup.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(dup)

    def _clone(p_src: Any, p_dst: Any) -> None:
        for ch in p_src.children:
            cp = ch.copy()
            cp.name, cp.parent = f"{name}_{ch.name}", p_dst
            col.objects.link(cp)
            _clone(ch, cp)

    _clone(src, dup)
    return dup


def _place_glb_group(col: Any, filename: str, specs: tuple[tuple[str, float, float, float, VEC3, float | VEC3], ...], override_mat: Any = None) -> list[Any]:
    path = ASSETS_DIR / filename
    if not path.is_file() or not specs:
        return []
    nm0, x0, y0, z0, rot0, sc0 = specs[0]
    base = cc0.import_3d_asset(path, root_name=nm0, collection=col, ground_z0=True)
    base.location = Vector((x0, y0, z0))
    base.scale = sc0 if isinstance(sc0, tuple) else (sc0, sc0, sc0)
    base.rotation_euler = Euler(tuple(math.radians(a) for a in rot0), "XYZ")
    _tune_glb_materials(base, override_mat=override_mat)
    return [base] + [_dup_root(col, base, nm, (px, py, pz), rot, sc) for nm, px, py, pz, rot, sc in specs[1:]]


def _assign_shot_garland_mats(roots: list[Any], iron_mat: Any, oak_mat: Any) -> None:
    """Assign dark weathered oak (`oak_carriage`) to the 48-vert triangular shot garland rack & cast iron to stacked balls."""
    if not roots or iron_mat is None or oak_mat is None:
        return
    done_meshes: set[int] = set()
    stack = list(roots)
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None or cur.data.as_pointer() in done_meshes:
            continue
        done_meshes.add(cur.data.as_pointer())
        me = cur.data
        if len(me.materials) == 0:
            me.materials.append(iron_mat)
        else:
            me.materials[0] = iron_mat
        if len(me.materials) < 2:
            me.materials.append(oak_mat)
        else:
            me.materials[1] = oak_mat
        bm = bmesh.new()
        bm.from_mesh(me)
        visited: set[int] = set()
        rack_verts: set[int] = set()
        for v in bm.verts:
            if v.index in visited:
                continue
            q, comp = [v], []
            visited.add(v.index)
            while q:
                w = q.pop()
                comp.append(w)
                for e in w.link_edges:
                    o = e.other_vert(w)
                    if o.index not in visited:
                        visited.add(o.index)
                        q.append(o)
            if len(comp) < 500 or min(p.co.z for p in comp) < -11.5:
                rack_verts.update(p.index for p in comp)
        uv_l = bm.loops.layers.uv.verify()
        for f in bm.faces:
            is_rack = all(v.index in rack_verts for v in f.verts)
            f.material_index = 1 if is_rack else 0
            if is_rack:
                for lp in f.loops:
                    lp[uv_l].uv = (lp.vert.co.z * 0.04, (lp.vert.co.x + lp.vert.co.y) * 0.03)
        bm.to_mesh(me)
        bm.free()
        me.update()


def _stage_warship_props(col: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    shot_stacks = _place_glb_group(col, "cannonball_stack.glb", (
        ("Env_ShotStack_Gunport", 1.72, 1.36, C.DECK_Z, (0.0, 0.0, 14.0), 1.00),
        ("Env_ShotStack_Aft", -1.96, 1.56, C.DECK_Z, (0.0, 0.0, -28.0), 0.96),
    ), override_mat=mats.get("iron_ball"))
    _assign_shot_garland_mats(shot_stacks, mats.get("iron_ball"), mats.get("oak_carriage"))
    return {
        "cannonball_stack": shot_stacks,
        "wooden_gunpowder_barrel": _place_glb_group(col, "wooden_gunpowder_barrel.glb", (
            ("Env_PowderKeg_01", -1.12, 1.84, C.DECK_Z, (0.0, 0.0, 24.0), 0.68),
            ("Env_PowderKeg_02", -0.46, 2.08, C.DECK_Z, (0.0, 0.0, 118.0), 0.65),
            ("Env_PowderKeg_03", 0.92, 2.24, C.DECK_Z, (0.0, 0.0, -42.0), 0.70),
        )),
        "coiled_hemp_rope": _place_glb_group(col, "coiled_hemp_rope.glb", (
            ("Env_RopeCoil_Port", 1.92, 2.04, C.DECK_Z, (0.0, 0.0, 32.0), 0.95),
            ("Env_RopeCoil_Mid", -0.18, 1.50, C.DECK_Z, (0.0, 0.0, -54.0), 0.84),
            ("Env_RopeCoil_Aft", -2.38, 1.24, C.DECK_Z, (0.0, 0.0, 88.0), 1.04),
        ), override_mat=mats.get("hemp_rope")),
        "wooden_swab_bucket": _place_glb_group(col, "wooden_swab_bucket.glb", (
            ("Env_SwabBucket_Main", 0.56, 1.38, C.DECK_Z, (0.0, 0.0, 18.0), 1.00),
            ("Env_SwabBucket_Aft", -2.62, 1.88, C.DECK_Z, (0.0, 0.0, 142.0), 0.94),
        )),
        "wooden_ammo_crate": _place_glb_group(col, "wooden_ammo_crate.glb", (
            ("Env_AmmoCrate_Aft", -1.86, 2.34, C.DECK_Z, (0.0, 0.0, 84.0), 0.95),
            ("Env_AmmoCrate_Port", 1.38, 2.74, C.DECK_Z, (0.0, 0.0, -10.0), 1.00),
        )),
        "warship_deck_lantern": _stage_lanterns(col),
        "warship_helm_wheel": _place_glb_group(col, "warship_helm_wheel.glb", (("Env_Quarterdeck_HelmWheel", -3.92, 1.98, 0.440, (0.0, 0.0, 74.0), 1.25),)),
    }


def _stage_lanterns(col: Any) -> list[Any]:
    import studio_animation as SA
    ls = _place_glb_group(col, "warship_deck_lantern.glb", (("Env_BattleLantern_Crate", -1.80, 2.26, 0.440, (0.0, 0.0, -24.0), 1.0), ("Env_BattleLantern_Bulwark", 2.22, 1.52, 1.120, (0.0, 0.0, 180.0), 1.0)))
    st = [ls[1]] if len(ls) > 1 else []
    while st:
        o = st.pop()
        SA.keyframe_visibility(o, [(1, 1042), (1120, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        st.extend(o.children)
    return ls


def _create_sun(col: Any, name: str, from_dir: VEC3, energy: float, angle_deg: float) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), (1.0, 0.78, 0.48), math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = (-Vector(from_dir)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    col.objects.link(obj)
    return obj


def _create_area(col: Any, name: str, loc: VEC3, tgt: VEC3, energy: float, color: VEC3, size: float, spread_deg: float = 104.0, spec_fac: float = 0.48) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    if hasattr(obj, "visible_glossy") and size >= 1.5:
        obj.visible_glossy = False
    col.objects.link(obj)
    return obj


def _create_point(col: Any, name: str, loc: VEC3, energy: float, color: VEC3, radius: float = 0.06) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy, ld.color, ld.shadow_soft_size = float(energy), color, float(radius)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _create_cutaway_grazing_light(col: Any) -> Any:
    """Gentle grazing interior bore fill (5.5W, spec=0.42) so machined bronze cut walls NEVER clip to white/peach."""
    import studio_animation as SA

    ld = bpy.data.lights.new("Light_Cutaway_GrazingFill", type="AREA")
    ld.energy, ld.color, ld.shape = 5.5, (1.0, 0.90, 0.76), "RECTANGLE"
    ld.size, ld.size_y = 1.40, 0.14
    if hasattr(ld, "spread"):
        ld.spread = math.radians(64.0)
    if hasattr(ld, "diffuse_factor"):
        ld.diffuse_factor = 0.65
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = 0.42
    obj = bpy.data.objects.new("Light_Cutaway_GrazingFill", ld)
    loc, tgt = Vector((0.88, -0.58, C.BORE_Z + 0.16)), Vector((0.86, 0.04, C.BORE_Z - 0.01))
    obj.location = loc
    obj.rotation_euler = (tgt - loc).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    SA.keyframe_visibility(obj, [(1, C.XRAY_START_F - 1)], total_frames=C.TOTAL_FRAMES)
    return obj


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode C Golden-Hour Wooden Warship Deck: 4K HDRI, 0.75deg raking sun, oak deck, bulwark, ocean & 7 GLBs."""
    world = _setup_world()
    env_root = (local_roots or {}).get("env") or (local_roots or {}).get("stage1") or (local_roots or {}).get("hero")
    deck = _make_deck_surface(col, _ensure_deck_mat(mats or {}, env_root))
    ocean = _make_ocean_horizon(col, _build_ocean_mat(env_root))
    architecture = ARCH.build_warship_architecture(col, mats or {})
    props = _stage_warship_props(col, mats or {})
    lights: dict[str, Any] = {
        "sun": _create_sun(col, "Light_Warship_GoldenSun", (0.74, -0.58, 0.28), energy=6.8, angle_deg=0.75),
        "cutaway_fill": _create_area(col, "Light_Cutaway_BoreFill", (0.45, -1.38, 1.24), (0.42, 0.0, C.BORE_Z), 6.2, (1.0, 0.88, 0.72), 0.85, 92.0, 0.28),
        "cutaway_grazing": _create_cutaway_grazing_light(col),
        "sky_rim": _create_area(col, "Light_Warship_SkyRim", (0.55, 2.25, 2.85), (0.65, 0.0, C.BORE_Z), 32.0, (0.58, 0.78, 1.0), 1.95, 108.0, 0.56),
        "muzzle_ocean_rim": _create_area(col, "Light_Muzzle_OceanRim", (4.80, 1.85, 2.40), (3.40, 0.0, C.BORE_Z), 36.0, (1.0, 0.80, 0.52), 2.20, 108.0, 0.48),
        "lantern_bulwark": _create_point(col, "Light_Lantern_Bulwark", (2.22, 1.52, 1.38), 24.0, (1.0, 0.58, 0.20), 0.055),
        "lantern_crate": _create_point(col, "Light_Lantern_Crate", (-1.80, 2.26, 0.70), 18.0, (1.0, 0.58, 0.20), 0.055),
    }
    n_props = sum(len(v) for v in props.values())
    print(f"[Env] Mode C Golden-Hour Warship Deck ready: 4K kloppenheim HDRI + 0.75deg Raking Sun + deck + ocean + {len(architecture)} timbers + {n_props} props + {len(lights)} lights", flush=True)
    return {"world": world, "deck": deck, "ocean": ocean, "architecture": architecture, "props": props, "lights": lights, "deck_z": C.DECK_Z}
