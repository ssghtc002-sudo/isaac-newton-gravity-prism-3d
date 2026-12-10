"""silencer_range_bg.py — Real-PBR 3D Outdoor Tactical Ballistics Range Background (<= 220 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0


def _make_box(
    col: Any,
    name: str,
    size: tuple[float, float, float],
    loc: tuple[float, float, float],
    mat: Any,
    rot_z_deg: float = 0.0,
    bevel: float = 0.008,
    shadow: bool = False,
) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    obj.visible_shadow = shadow
    col.objects.link(obj)
    return obj


def _make_cyl(
    col: Any,
    name: str,
    radius: float,
    depth: float,
    loc: tuple[float, float, float],
    mat: Any,
    rot_xyz_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    segs: int = 24,
) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=depth,
    )
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_xyz_deg)
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _build_bg_materials() -> dict[str, Any]:
    mats: dict[str, Any] = {}
    # 1. Real Poly Haven 2K Concrete Range Deck & Berm
    try:
        conc_maps = cc0.fetch_polyhaven_pbr("concrete_floor_worn_001", res="2k")
        mats["concrete"] = cc0.build_pbr_material(
            "Mat_BG_Concrete", conc_maps, uv_scale=(4.4, 4.4, 4.4),
            box_projection=True, box_blend=0.25, roughness_scale=1.10,
            normal_strength=0.80, base_color_tint=(0.30, 0.32, 0.34),
        )
    except Exception:  # noqa: BLE001
        m = bpy.data.materials.new("Mat_BG_Concrete")
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.09, 0.10, 0.11, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.86
        mats["concrete"] = m

    # 2. Real Poly Haven 2K Weathered Timber Target Posts
    try:
        wood_maps = cc0.fetch_polyhaven_pbr("wood_plank_wall", res="2k")
        mats["timber"] = cc0.build_pbr_material(
            "Mat_BG_Timber", wood_maps, uv_scale=(2.2, 2.2, 2.2),
            box_projection=True, box_blend=0.25, roughness_scale=1.10,
            normal_strength=0.75, base_color_tint=(0.56, 0.44, 0.34),
        )
    except Exception:  # noqa: BLE001
        m = bpy.data.materials.new("Mat_BG_Timber")
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.16, 0.10, 0.06, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.78
        mats["timber"] = m

    # 3. Dark Tactical Steel I-Beams & Acoustic Backstop Trap
    def _simple(name: str, col4: tuple[float, float, float, float], rough: float, met: float = 0.0, emit: float = 0.0) -> Any:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = col4
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met
        if emit > 0.0:
            bsdf.inputs["Emission Color"].default_value = col4
            bsdf.inputs["Emission Strength"].default_value = emit
        return m

    mats["steel"] = _simple("Mat_BG_Steel", (0.028, 0.034, 0.042, 1.0), 0.42, met=0.82)
    mats["rubber_berm"] = _simple("Mat_BG_RubberTrap", (0.022, 0.026, 0.032, 1.0), 0.92)
    mats["lane_stripe"] = _simple("Mat_BG_LaneStripe", (0.58, 0.44, 0.12, 1.0), 0.72)
    mats["target_card"] = _simple("Mat_BG_TargetCard", (0.54, 0.50, 0.42, 1.0), 0.86)
    mats["target_sil"] = _simple("Mat_BG_TargetSilhouette", (0.030, 0.036, 0.046, 1.0), 0.82)
    mats["target_bull"] = _simple("Mat_BG_TargetBull", (0.78, 0.08, 0.05, 1.0), 0.56)
    mats["bokeh_lamp"] = _simple("Mat_BG_BokehLamp", (1.0, 0.64, 0.24, 1.0), 0.15, emit=10.5)
    mats["dust_mote"] = _simple("Mat_BG_DustMote", (1.0, 0.86, 0.64, 1.0), 0.25, emit=1.15)
    return mats


def _build_target_stand(
    col: Any, idx: int, x: float, y: float, z_base: float, scale: float, mats: dict[str, Any]
) -> None:
    """Timber-framed ballistic silhouette target with crimson bullseye."""
    post_h = 1.45 * scale
    post_w = 0.065 * scale
    span = 0.62 * scale
    _make_box(col, f"BG_Target_{idx}_PostL", (post_w, post_w, post_h), (x - span * 0.5, y, z_base + post_h * 0.5), mats["timber"])
    _make_box(col, f"BG_Target_{idx}_PostR", (post_w, post_w, post_h), (x + span * 0.5, y, z_base + post_h * 0.5), mats["timber"])
    _make_box(col, f"BG_Target_{idx}_Rail", (span + post_w, post_w, post_w), (x, y, z_base + post_h * 0.92), mats["timber"])
    cz = z_base + post_h * 0.68
    _make_box(col, f"BG_Target_{idx}_Board", (span * 0.90, 0.022 * scale, 0.78 * scale), (x, y, cz), mats["target_card"], bevel=0.003)
    _make_box(col, f"BG_Target_{idx}_Sil", (span * 0.56, 0.028 * scale, 0.54 * scale), (x, y - 0.008 * scale, cz - 0.02 * scale), mats["target_sil"], bevel=0.005)
    _make_cyl(
        col, f"BG_Target_{idx}_Bull", radius=0.075 * scale, depth=0.014 * scale,
        loc=(x, y - 0.022 * scale, cz + 0.04 * scale), mat=mats["target_bull"], rot_xyz_deg=(90.0, 0.0, 0.0),
    )


def _build_sunlit_dust_motes(col: Any, mat: Any) -> Any:
    """Delicate backlit sunlit range dust motes drifting softly in bullet-time."""
    rng = random.Random(9011)
    me = bpy.data.meshes.new("BG_Sunlit_DustMotes")
    me.materials.append(mat)
    bm = bmesh.new()
    for _ in range(34):
        px = rng.uniform(-0.42, 0.68)
        py = rng.uniform(0.52, 1.95)
        pz = rng.uniform(-0.24, 0.38)
        r = rng.uniform(0.0009, 0.0018)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation((px, py, pz)))
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("BG_Sunlit_DustMotes", me)
    obj.visible_shadow = False
    col.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)
    obj.keyframe_insert(data_path="location", frame=1)
    obj.location = (0.032, 0.012, 0.038)
    obj.keyframe_insert(data_path="location", frame=960)
    return obj


def build_tactical_range_bg(col: Any, local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble shallow-DoF outdoor tactical ballistics range bay behind pistol & glass silencer."""
    del local_roots
    mats = _build_bg_materials()

    # 1. Grounded weathered dark concrete firing deck + lane hazard markings + dark rubber mat
    _make_box(col, "BG_Range_ConcreteDeck", (16.0, 14.0, 0.24), (1.2, 6.2, -1.02), mats["concrete"], bevel=0.02)
    _make_box(col, "BG_Range_RubberMat", (12.0, 2.20, 0.03), (0.8, 2.60, -0.89), mats["rubber_berm"], bevel=0.004)
    _make_box(col, "BG_Range_SafetyLine", (12.0, 0.09, 0.015), (0.8, 3.85, -0.895), mats["lane_stripe"], bevel=0.002)
    # Grounded concrete shooting bay bench BEHIND the steel pillar line (zero pillar clipping!)
    _make_box(col, "BG_Range_Bench", (6.5, 0.72, 0.14), (0.20, 2.45, -0.72), mats["concrete"], bevel=0.012)
    _make_box(col, "BG_Range_BenchBase", (6.5, 0.56, 0.34), (0.20, 2.48, -0.92), mats["steel"], bevel=0.008)

    # 2. Downrange concrete ballistic wall + dark acoustic rubber impact trap right behind silencer line
    _make_box(col, "BG_Range_BackstopConcrete", (18.0, 0.65, 1.55), (1.8, 9.2, -0.18), mats["concrete"], bevel=0.02)
    _make_box(col, "BG_Range_AcousticTrap", (17.5, 0.14, 0.66), (1.8, 8.82, 0.06), mats["rubber_berm"], bevel=0.01)

    # 3. Grounded range shelter steel I-beam columns + overhead canopy beam + warm amber bokeh lamps
    for idx, px in enumerate((-1.55, 0.65, 2.65), start=1):
        _make_box(col, f"BG_Bay_Pillar_{idx}", (0.14, 0.16, 2.75), (px, 2.55, 0.35), mats["steel"], bevel=0.008)
        _make_cyl(
            col, f"BG_Bay_BokehLamp_{idx}", radius=0.036, depth=0.028,
            loc=(px, 2.44, 0.78), mat=mats["bokeh_lamp"], rot_xyz_deg=(90.0, 0.0, 0.0),
        )
    _make_box(col, "BG_Bay_RoofBeam", (9.5, 0.38, 0.18), (0.75, 2.55, 1.42), mats["steel"], bevel=0.01)

    # 4. Staggered downrange ballistic silhouette target stands (real shooting-range context in bokeh)
    _build_target_stand(col, 1, x=-0.45, y=3.55, z_base=-0.92, scale=0.88, mats=mats)
    _build_target_stand(col, 2, x=0.92, y=4.65, z_base=-0.92, scale=0.98, mats=mats)
    _build_target_stand(col, 3, x=2.35, y=6.10, z_base=-0.92, scale=1.10, mats=mats)

    # 5. Subtle floating golden backlit dust motes
    motes = _build_sunlit_dust_motes(col, mats["dust_mote"])
    print("[Env BG] Built polished real-PBR 3D Outdoor Tactical Ballistics Range + 3 target stands + bokeh lamps", flush=True)
    return {"mats": mats, "motes": motes}
