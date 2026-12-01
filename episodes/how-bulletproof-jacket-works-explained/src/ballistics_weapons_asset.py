"""
ballistics_weapons_asset.py — Hero Weapons & Ballistics Asset TD Module (v2.0) for
`how-bulletproof-jacket-works-explained` (V16 Forensic Native-4K Standard, 2100 frames / 35.0 s).

Exports:
    build_weapons(col: bpy.types.Collection, mats: dict[str, Any], total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]

Includes:
  1. Hero Glock 19 Gen 5 (`Glock19_Root` at `C.GUN_GRIP_WORLD`, Beats 1–3 & 7, exact `f=2100 == f=1` loop):
     - Full v3 Gen-5 polymer frame: sweeping curved beavertail, proud `0.35 mm` RTF4 stippled grip
       panels (`glock_polymer_stipple`), recessed thumb-rest memory ledges, rounded-undercut `2.8 mm`
       trigger guard w/ front micro-serrations, 3-slot MIL-STD-1913 Picatinny dust cover, inlaid
       brushed stainless serial plate (`glock_stainless`), 3 recessed cross-pins, checkered mag catch,
       bilateral serrated takedown tabs, contoured ambidextrous slide-stop lever w/ shroud, slotted
       Safe-Action trigger + independently pivoting safety blade driven via `C.glock_trigger_pull_at(f)`.
     - Full v3 monolithic CNC-milled Gen-5 nDLC steel slide (`glock_ndlc_steel`): `0.45 mm` rail gap,
       6 front + 7 rear chamfer-shouldered serrations, 6-station bullnose, `"G19 Gen5"` / `"9x19"`
       markings, dovetailed steel tritium sights (`tritium_dot` + `tritium_green`), polygonal-rifled
       Marksman barrel + dual-captive guide rod, cycling smoothly via `C.glock_slide_travel_m_at(f)`
       with Browning short-recoil barrel tilt and crisp recoil flip (`C.glock_recoil_offset_at(f)`).
     - Upgraded Mast Explosive Gunshot FX (`EV["gun_fire"]=68`):
       * 3-Layer Volumetric Muzzle Fireball (`muzzle_flame`, `f=68..75`): bright white-hot inner
         core + sculpted jagged star-petal flame tongues + forward supersonic gas jet cone.
       * Glowing Muzzle Shockwave Ring (`f=68..84`): expanding translucent blast torus erupting
         from the barrel crown.
       * 36 Hot Directional Powder Sparks (`spark_amber`, `f=68..115`): streaking forward & radially
         in ballistic arcs with velocity drag and staggered burnout.
       * Expanding Barrel & Ejection-Port Smoke Plume (`smoke_volume`, `f=69..270`).
       * Spinning Golden Brass Casing (`brass_casing`, `EV["casing_eject"]=72`, `f=72..240`)
         ejecting up-and-toward camera in dramatic slow-mo bokeh.
  2. Epic 5-Second Slow-Mo Tracked Bullet (`Stage1_Bullet_Root`, `f=68..600`, Beats 1–3):
     - High-detail `72x30` gleaming rifled copper-jacketed FMJ bullet (`copper_jacket` + `lead_core`,
       real engraved polygonal rifling lands) flying along `C.bullet_9mm_stage1_world_at(f)` with
       crisp rifled spin, surrounded by 8 sculpted spiraling translucent cyan Mach/air-vortex shock
       rings (`vortex_cyan`) and a subtle trailing heated-air slipstream cone for Beat 2 (`f=271..570`).
  3. Stage 2 Continuous Layer-Tracking Mushrooming Bullet (`Stage2_Bullet_Root`, `f=811..1860`, Beats 4–6):
     - Same `72x30` rifled copper FMJ at `(C.stage2_bullet_x_at(f), 0.0, 1.35)`, rotating cleanly with
       `C.stage2_bullet_spin_rad_at(f)` (spinning fast through Cordura & TPU, decelerating to 0 inside
       golden Kevlar), with smooth `"MushroomPancake"` Shape Key driven by `C.stage2_mushroom_factor_at(f)`
       flattening into a dramatic 6-petal curled copper mushroom stopped dead against the UHMWPE backer,
       plus flying black Cordura/TPU/spark micro-flecks bursting at `EV["layer1_cordura_rip"]=885` and
       `EV["layer2_tpu_pierce"]=1010`.
  4. Beat 7 Funny Plucked Flattened Bullet (`Beat7_Plucked_Bullet`, `f=1861..2045`):
     - Pre-flattened mushroomed copper/lead pancake bullet (exact match to Stage 2 stopped slug)
       following `C.beat7_plucked_bullet_world_at(f)` with `0.000 mm` lock: sits lodged in Operator's
       smoking chest vest (`1861..1925`) -> plucked cleanly into right hand (`1925..1972`) -> tumbles
       & spins playfully off-screen when flicked (`1972..2045`).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Matrix, Vector

_THIS_DIR = Path(__file__).resolve().parent
_REPO_SRC = _THIS_DIR.parent.parent.parent / "src"
for _path_str in (str(_THIS_DIR), str(_REPO_SRC)):
    if _path_str not in sys.path:
        sys.path.insert(0, _path_str)

import explainer_contract as C  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# 0. Blender 5.3.0 Safe Helpers (Materials BEFORE bm.to_mesh, Slotted FCurves)
# ─────────────────────────────────────────────────────────────────────────────

def _fallback_material(
    name: str,
    rgba: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.4,
    emission_rgba: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
    coat: float = 0.0,
    shadow_bypass: bool = False,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if coat > 0.0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
            if "Coat Roughness" in bsdf.inputs:
                bsdf.inputs["Coat Roughness"].default_value = 0.08
        if emission_rgba is not None and emission_strength > 0.0:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = emission_rgba
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission_strength
        if shadow_bypass and out is not None:
            lp = nt.nodes.new("ShaderNodeLightPath")
            transp = nt.nodes.new("ShaderNodeBsdfTransparent")
            mix_sh = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
            nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
            nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
            nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _mat(
    mats: dict[str, Any],
    key: str,
    rgba: tuple[float, float, float, float] = (0.5, 0.5, 0.5, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.4,
    emission_rgba: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
    coat: float = 0.0,
    shadow_bypass: bool = False,
) -> bpy.types.Material:
    m = mats.get(key)
    if m is not None:
        return m
    return _fallback_material(
        f"WeaponFallback_{key}",
        rgba=rgba,
        metallic=metallic,
        roughness=roughness,
        emission_rgba=emission_rgba,
        emission_strength=emission_strength,
        coat=coat,
        shadow_bypass=shadow_bypass,
    )


def _fallback_glock_stipple() -> bpy.types.Material:
    """Object-space RTF4 pyramidal stippled polymer fallback if `mats['glock_polymer_stipple']` is absent."""
    name = "WeaponFallback_glock_polymer_stipple"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.012, 0.014, 0.017, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.58
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.49
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.04

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 2200.0
    if "Randomness" in vor.inputs:
        vor.inputs["Randomness"].default_value = 0.08
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.62
    bump.inputs["Distance"].default_value = 0.0007
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_muzzle_shockwave_mat(name: str = "WeaponFX_MuzzleShockwaveRing") -> bpy.types.Material:
    """Translucent incandescent shockwave pressure-ring shader with Facing rim & Shadow-Ray Bypass."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_air = nt.nodes.new("ShaderNodeTexNoise")
    n_air.inputs["Scale"].default_value = 26.0
    n_air.inputs["Detail"].default_value = 5.0
    n_air.inputs["Distortion"].default_value = 0.45
    nt.links.new(tc.outputs["Object"], n_air.inputs["Vector"])

    mr_air = nt.nodes.new("ShaderNodeMapRange")
    mr_air.clamp = True
    mr_air.inputs["From Min"].default_value = 0.22
    mr_air.inputs["From Max"].default_value = 0.85
    mr_air.inputs["To Min"].default_value = 0.30
    mr_air.inputs["To Max"].default_value = 1.0
    nt.links.new(n_air.outputs["Fac"], mr_air.inputs["Value"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    inv_bf = nt.nodes.new("ShaderNodeMath")
    inv_bf.operation = "SUBTRACT"
    inv_bf.use_clamp = True
    inv_bf.inputs[0].default_value = 1.0
    nt.links.new(geom.outputs["Backfacing"], inv_bf.inputs[1])

    lp = nt.nodes.new("ShaderNodeLightPath")
    cam_or_gloss = nt.nodes.new("ShaderNodeMath")
    cam_or_gloss.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Camera Ray"], cam_or_gloss.inputs[0])
    nt.links.new(lp.outputs["Is Glossy Ray"], cam_or_gloss.inputs[1])

    gate = nt.nodes.new("ShaderNodeMath")
    gate.operation = "MULTIPLY"
    nt.links.new(cam_or_gloss.outputs["Value"], gate.inputs[0])
    nt.links.new(inv_bf.outputs["Value"], gate.inputs[1])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(lw.outputs["Facing"], m1.inputs[0])
    nt.links.new(mr_air.outputs["Result"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(gate.outputs["Value"], m2.inputs[1])

    em_str = nt.nodes.new("ShaderNodeMath")
    em_str.operation = "MULTIPLY"
    em_str.inputs[1].default_value = 4.2
    nt.links.new(m2.outputs["Value"], em_str.inputs[0])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.86, 0.62, 1.0)
    nt.links.new(em_str.outputs["Value"], em.inputs["Strength"])

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(add_sh.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _create_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    col: bpy.types.Collection,
    materials: list[bpy.types.Material],
    parent: bpy.types.Object | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    smooth: bool | None = True,
    visible_shadow: bool = True,
) -> bpy.types.Object:
    """Blender 5.3.0 rule: ALWAYS append materials to `mesh.materials` BEFORE `bm.to_mesh(mesh)`."""
    mesh = bpy.data.meshes.new(name)
    for m in materials:
        if m is not None:
            mesh.materials.append(m)
    if smooth is not None:
        for face in bm.faces:
            face.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = location
    obj.rotation_euler = rotation
    if parent is not None:
        obj.parent = parent
    obj.visible_shadow = visible_shadow
    return obj


def _create_empty(
    name: str,
    col: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    size: float = 0.08,
) -> bpy.types.Object:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.empty_display_size = size
    col.objects.link(emp)
    emp.location = location
    if parent is not None:
        emp.parent = parent
    return emp


def _add_box_to_bm(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    mat_idx: int = 0,
    bevel_offset: float = 0.0,
    bevel_segments: int = 2,
) -> list[bmesh.types.BMFace]:
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    mat_xf = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=mat_xf, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
    if bevel_offset > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bev = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel_offset,
            offset_type="OFFSET",
            segments=bevel_segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        for f in bev.get("faces", []):
            f.material_index = mat_idx
        faces = list(set(faces) | set(bev.get("faces", [])))
    return faces


def _add_x_cylinder_to_bm(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    cy: float,
    cz: float,
    r0: float,
    r1: float,
    segs: int = 24,
    cap_ends: bool = True,
    mat_idx: int = 0,
) -> list[bmesh.types.BMFace]:
    """Create a cylinder/frustum aligned along `+X` from `x0` to `x1`."""
    length = abs(x1 - x0)
    cx = 0.5 * (x0 + x1)
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=length,
    )
    verts = res["verts"]
    rot = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    xf = Matrix.Translation((cx, cy, cz)) @ rot
    bmesh.ops.transform(bm, matrix=xf, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
    return faces


def _add_y_cylinder_to_bm(
    bm: bmesh.types.BMesh,
    cx: float,
    y0: float,
    y1: float,
    cz: float,
    radius: float,
    segs: int = 16,
    mat_idx: int = 0,
) -> None:
    length = abs(y1 - y0)
    cy = 0.5 * (y0 + y1)
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius,
        radius2=radius,
        depth=length,
    )
    verts = res["verts"]
    rot = Matrix.Rotation(math.pi * 0.5, 4, "X")
    xf = Matrix.Translation((cx, cy, cz)) @ rot
    bmesh.ops.transform(bm, matrix=xf, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_idx
        f.smooth = True


def _set_visibility_windows(
    obj: bpy.types.Object,
    windows: list[tuple[int, int]],
    total_frames: int = C.TOTAL_FRAMES,
) -> None:
    """
    Strictly keyframe `hide_viewport` & `hide_render` with CONSTANT interpolation so `obj` is
    ONLY visible inside the inclusive frame windows `[(start, end), ...]` and hidden everywhere else.
    """
    clean_wins = sorted((max(1, int(a)), min(total_frames, int(b))) for a, b in windows if b >= a)
    events: dict[int, bool] = {1: True, total_frames: True}
    for s, e in clean_wins:
        if s > 1 and (s - 1) not in events:
            events[s - 1] = True
        events[s] = False
        if e < total_frames:
            events[e + 1] = True
        else:
            events[total_frames] = False

    def _is_hidden(fr: int) -> bool:
        return not any(s <= fr <= e for s, e in clean_wins)

    for fr in sorted(events.keys()):
        hid = _is_hidden(fr)
        obj.hide_viewport = hid
        obj.hide_render = hid
        obj.keyframe_insert(data_path="hide_viewport", frame=fr)
        obj.keyframe_insert(data_path="hide_render", frame=fr)

    if obj.animation_data and obj.animation_data.action:
        for fc in C.iter_action_fcurves(obj.animation_data.action):
            if fc.data_path in ("hide_viewport", "hide_render"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def _set_hierarchy_visibility(
    root: bpy.types.Object,
    windows: list[tuple[int, int]],
    total_frames: int = C.TOTAL_FRAMES,
) -> None:
    """Apply CONSTANT visibility keyframes to `root` and every descendant mesh/object."""
    stack = [root]
    seen: set[int] = set()
    while stack:
        cur = stack.pop()
        if id(cur) in seen:
            continue
        seen.add(id(cur))
        _set_visibility_windows(cur, windows, total_frames=total_frames)
        stack.extend(list(cur.children))


def _set_action_interp(
    obj: bpy.types.Object,
    data_paths: tuple[str, ...],
    interp: str = "LINEAR",
) -> None:
    if obj.animation_data and obj.animation_data.action:
        for fc in C.iter_action_fcurves(obj.animation_data.action):
            if any(fc.data_path.startswith(dp) for dp in data_paths):
                for kp in fc.keyframe_points:
                    kp.interpolation = interp


def _create_wavy_vortex_ring(
    name: str,
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    major_r: float,
    minor_r: float,
    wave_amp_r: float,
    wave_amp_x: float,
    wave_freq: int = 5,
    phase: float = 0.0,
    major_segs: int = 64,
    minor_segs: int = 14,
    parent: bpy.types.Object | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Build a hollow wavy-displaced vortex torus oriented perpendicular to the `+X` flight axis."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(major_segs):
        u = 2.0 * math.pi * i / major_segs
        cu, su = math.cos(u), math.sin(u)
        w1 = math.sin(wave_freq * u + phase)
        w2 = math.cos((wave_freq + 2) * u - 0.7 * phase)
        r_local = major_r + wave_amp_r * (0.72 * w1 + 0.28 * w2)
        x_center = wave_amp_x * (0.65 * w2 + 0.35 * math.sin((wave_freq - 1) * u + phase))
        tube_r = minor_r * (1.0 + 0.24 * w1)
        ring: list[bmesh.types.BMVert] = []
        for j in range(minor_segs):
            v = 2.0 * math.pi * j / minor_segs
            cv, sv = math.cos(v), math.sin(v)
            rr = r_local + tube_r * cv
            x = x_center + tube_r * sv
            y = rr * cu
            z = rr * su
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for i in range(major_segs):
        r_a = rings[i]
        r_b = rings[(i + 1) % major_segs]
        for j in range(minor_segs):
            jn = (j + 1) % minor_segs
            f = bm.faces.new((r_a[j], r_b[j], r_b[jn], r_a[jn]))
            f.material_index = 0
            f.smooth = True

    return _create_mesh_obj(
        name,
        bm,
        col,
        [mat],
        parent=parent,
        location=location,
        smooth=True,
        visible_shadow=False,
    )


def _create_open_mach_cone(
    name: str,
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    ring_specs: list[tuple[float, float, float]],
    radial_segs: int = 32,
    rib_count: int = 8,
    parent: bpy.types.Object | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Build an open-ended (`end_fill_type="NOTHING"`) ribbed supersonic Mach slipstream shell."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for wx, wr, rib_amp in ring_specs:
        ring: list[bmesh.types.BMVert] = []
        for i in range(radial_segs):
            ang = 2.0 * math.pi * i / radial_segs
            rib = 1.0 + rib_amp * math.cos(float(rib_count) * ang + wx * 14.0)
            rr = wr * rib
            ring.append(bm.verts.new((wx, rr * math.cos(ang), rr * math.sin(ang))))
        rings.append(ring)

    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        for i in range(radial_segs):
            ni = (i + 1) % radial_segs
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = 0
            f.smooth = True

    return _create_mesh_obj(
        name,
        bm,
        col,
        [mat],
        parent=parent,
        location=location,
        smooth=True,
        visible_shadow=False,
    )


# ─────────────────────────────────────────────────────────────────────────────
# 1. Hero Firearm — Cinema-Grade Glock 19 Gen 5 (`STAGE1_ORIGIN`, Beats 1 & 7)
# ─────────────────────────────────────────────────────────────────────────────

def _resolve_bold_font() -> bpy.types.VectorFont | None:
    """Load bundled `DejaVuSans-Bold.ttf` cleanly with multi-path fallback."""
    candidates = (
        _THIS_DIR.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        _THIS_DIR.parents[2] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    )
    for fp in candidates:
        if fp.is_file():
            try:
                return bpy.data.fonts.load(str(fp), check_existing=True)
            except Exception:
                pass
    return None


def _add_swept_xz_tube(
    bm: bmesh.types.BMesh,
    path_xz: list[tuple[float, float]],
    prof_uv: list[tuple[float, float]],
    mat_idx: int = 0,
    smooth_flags: list[bool] | None = None,
    cap_ends: bool = True,
) -> None:
    """
    Sweep a closed 2D cross-section `(u_along_normal_in_xz, v_along_y)` cleanly along a
    polyline `path_xz` in the XZ plane using clamped miter normals. Produces a watertight solid.
    """
    m = len(path_xz)
    n_p = len(prof_uv)
    if m < 2 or n_p < 3:
        return

    seg_t: list[tuple[float, float]] = []
    for k in range(m - 1):
        dx = path_xz[k + 1][0] - path_xz[k][0]
        dz = path_xz[k + 1][1] - path_xz[k][1]
        ln = math.hypot(dx, dz)
        seg_t.append((dx / ln, dz / ln) if ln > 1e-8 else (1.0, 0.0))

    rings: list[list[bmesh.types.BMVert]] = []
    for k in range(m):
        if k == 0:
            tx, tz = seg_t[0]
            nx, nz = -tz, tx
        elif k == m - 1:
            tx, tz = seg_t[-1]
            nx, nz = -tz, tx
        else:
            t0x, t0z = seg_t[k - 1]
            t1x, t1z = seg_t[k]
            n0x, n0z = -t0z, t0x
            n1x, n1z = -t1z, t1x
            ax, az = n0x + n1x, n0z + n1z
            al = math.hypot(ax, az)
            if al > 1e-6:
                ax, az = ax / al, az / al
                dot = max(0.68, ax * n0x + az * n0z)
                miter = min(1.32, 1.0 / dot)
                nx, nz = ax * miter, az * miter
            else:
                nx, nz = n0x, n0z

        px, pz = path_xz[k]
        ring: list[bmesh.types.BMVert] = []
        for u, v in prof_uv:
            ring.append(bm.verts.new((px + u * nx, v, pz + u * nz)))
        rings.append(ring)

    for k in range(m - 1):
        ra, rb = rings[k], rings[k + 1]
        for j in range(n_p):
            jn = (j + 1) % n_p
            f = bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
            f.material_index = mat_idx
            f.smooth = True if smooth_flags is None else smooth_flags[j]

    if cap_ends:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.material_index = mat_idx
        f0.smooth = False
        f1 = bm.faces.new(rings[-1])
        f1.material_index = mat_idx
        f1.smooth = False


def _add_recessed_frame_pin(
    bm: bmesh.types.BMesh,
    cx: float,
    cz: float,
    y_wall: float,
    pin_r: float,
    mat_steel_idx: int,
    mat_cavity_idx: int,
    mat_poly_idx: int,
    segs: int = 24,
) -> None:
    """
    Build a machined steel frame cross-pin recessed cleanly inside beveled circular polymer
    pin bores on BOTH `-Y` and `+Y` flanks, with chamfered steel rim & concentric lathe dimple.
    """
    r_col_out = pin_r + 0.00105
    r_col_in = pin_r + 0.00028
    bore_depth = 0.00050
    pin_recess = 0.00030

    for sy in (-1.0, 1.0):
        col_prof = [
            (r_col_out, -0.00040, mat_poly_idx, False),
            (r_col_out, +0.00018, mat_poly_idx, True),
            (r_col_in + 0.00032, +0.00018, mat_poly_idx, True),
            (r_col_in, -0.00016, mat_cavity_idx, True),
            (r_col_in, -bore_depth, mat_cavity_idx, True),
            (0.00018, -bore_depth, mat_cavity_idx, False),
        ]
        c_rings: list[list[bmesh.types.BMVert]] = []
        for rad, y_off, _mi, _sm in col_prof:
            ring = []
            yy = sy * (y_wall + y_off)
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                ring.append(bm.verts.new((cx + rad * math.cos(ang), yy, cz + rad * math.sin(ang))))
            c_rings.append(ring)

        for k in range(len(c_rings) - 1):
            ra, rb = c_rings[k], c_rings[k + 1]
            mi = col_prof[k + 1][2]
            sm = col_prof[k + 1][3]
            for i in range(segs):
                ni = (i + 1) % segs
                quad = (ra[i], ra[ni], rb[ni], rb[i]) if sy > 0 else (ra[ni], ra[i], rb[i], rb[ni])
                f = bm.faces.new(quad)
                f.material_index = mi
                f.smooth = sm
        f_back = bm.faces.new(list(reversed(c_rings[0])) if sy > 0 else c_rings[0])
        f_back.material_index = mat_poly_idx
        f_cap = bm.faces.new(c_rings[-1] if sy > 0 else list(reversed(c_rings[-1])))
        f_cap.material_index = mat_cavity_idx

        p_prof = [
            (pin_r, -0.0020),
            (pin_r, -pin_recess - 0.00028),
            (pin_r - 0.00030, -pin_recess),
            (pin_r * 0.42, -pin_recess),
            (0.00018, -pin_recess - 0.00014),
        ]
        p_rings: list[list[bmesh.types.BMVert]] = []
        for rad, y_off in p_prof:
            ring = []
            yy = sy * (y_wall + y_off)
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                ring.append(bm.verts.new((cx + rad * math.cos(ang), yy, cz + rad * math.sin(ang))))
            p_rings.append(ring)

        for k in range(len(p_rings) - 1):
            ra, rb = p_rings[k], p_rings[k + 1]
            for i in range(segs):
                ni = (i + 1) % segs
                quad = (ra[i], ra[ni], rb[ni], rb[i]) if sy > 0 else (ra[ni], ra[i], rb[i], rb[ni])
                f = bm.faces.new(quad)
                f.material_index = mat_steel_idx
                f.smooth = (k != 2)
        bm.faces.new(list(reversed(p_rings[0])) if sy > 0 else p_rings[0]).material_index = mat_steel_idx
        bm.faces.new(p_rings[-1] if sy > 0 else list(reversed(p_rings[-1]))).material_index = mat_steel_idx


def _add_tritium_sight_lamp(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    axis: str,
    sign: float,
    r_bezel: float,
    r_white: float,
    r_green: float,
    depth: float,
    mat_cavity_idx: int,
    mat_white_idx: int,
    mat_green_idx: int,
    segs: int = 20,
) -> None:
    """
    Build an authentic recessed dark steel bezel -> bright white photoluminescent outer ring
    (`mat_white_idx`) -> glowing emerald-green tritium glass vial core (`mat_green_idx`).
    """
    cx, cy, cz = center

    def _pt(rad: float, ang: float, axial_off: float) -> tuple[float, float, float]:
        ca, sa = math.cos(ang), math.sin(ang)
        if axis == "X":
            return (cx + sign * axial_off, cy + rad * ca, cz + rad * sa)
        return (cx + rad * ca, cy + sign * axial_off, cz + rad * sa)

    def _add_disc(rad: float, ax0: float, ax1: float, mat_idx: int) -> None:
        r0 = [bm.verts.new(_pt(rad, 2.0 * math.pi * i / segs, ax0)) for i in range(segs)]
        r1 = [bm.verts.new(_pt(rad, 2.0 * math.pi * i / segs, ax1)) for i in range(segs)]
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = mat_idx
            f.smooth = True
        fb = bm.faces.new(list(reversed(r0)))
        fb.material_index = mat_idx
        fb.smooth = False
        ff = bm.faces.new(r1)
        ff.material_index = mat_idx
        ff.smooth = False

    _add_disc(r_bezel, -depth, +0.00008, mat_cavity_idx)
    _add_disc(r_white, -depth * 0.5, +0.00022, mat_white_idx)
    _add_disc(r_green, -depth * 0.2, +0.00036, mat_green_idx)


def _build_glock_polymer_frame(
    col: bpy.types.Collection,
    parent: bpy.types.Object,
    mat_poly: bpy.types.Material,
    mat_stipple: bpy.types.Material,
    mat_steel: bpy.types.Material,
    mat_stainless: bpy.types.Material,
    mat_cavity: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    """
    Build film-prop photorealistic Glock 19 Gen 5 ergonomic polymer frame:
      - Sweeping curved beavertail tang, flat Gen-5 frontstrap, organic curved backstrap swell,
        flared beveled magwell + dual-bevel magazine floorplate separated by a crisp 0.6mm seam gap.
      - Dedicated 0.35mm proud RTF4 stippled grip panels (`mat_stipple`) on both flanks,
        frontstrap, and backstrap, plus sculpted recessed thumb-rest memory ledges above trigger guard.
      - Authentic slim `2.8mm` rounded-undercut trigger guard with curved front bow & micro-serrations.
      - 3-slot MIL-STD-1913 beveled Picatinny dust cover + recessed brushed stainless serial plate.
      - Recessed steel cross-pins in beveled circular bores, checkered mag catch, serrated bilateral
        takedown tabs, contoured ambidextrous slide-stop lever w/ polymer guard shroud.
      - Slotted ergonomic Safe-Action trigger (`Glock19_Trigger`) + independently pivoting central
        Safe-Action safety blade (`Glock19_TriggerSafety`) hinged inside the recessed slot.
    Local coords: `(0, 0, 0)` = grip center (`C.GUN_GRIP_WORLD`), `(+0.180, 0, +0.050)` = muzzle (`C.MUZZLE_WORLD`).
    Material slots: 0=mat_poly, 1=mat_stipple, 2=mat_steel, 3=mat_stainless, 4=mat_cavity.
    """
    bm = bmesh.new()
    tan18 = math.tan(math.radians(18.0))

    # ── A. Parametric Ergonomic 18° Gen-5 Grip, Curved Backstrap Swell, Beavertail & Flared Magwell ──
    grip_table = [
        (-0.0560, 0.0274, 0.0286, 0.0168),
        (-0.0532, 0.0268, 0.0279, 0.0164),
        (-0.0485, 0.0252, 0.0262, 0.0156),
        (-0.0420, 0.0242, 0.0252, 0.0150),
        (-0.0310, 0.0240, 0.0267, 0.0152),
        (-0.0190, 0.0239, 0.0274, 0.0152),
        (-0.0060, 0.0238, 0.0256, 0.0149),
        (+0.0060, 0.0238, 0.0232, 0.0145),
        (+0.0155, 0.0242, 0.0218, 0.0141),
        (+0.0230, 0.0256, 0.0246, 0.0138),
        (+0.0285, 0.0270, 0.0312, 0.0136),
        (+0.0324, 0.0278, 0.0358, 0.0134),
        (+0.0344, 0.0278, 0.0310, 0.0132),
        (+0.0358, 0.0272, 0.0158, 0.0130),
    ]

    def _interp_grip_dims(z: float) -> tuple[float, float, float, float]:
        xc = z * tan18
        if z <= grip_table[0][0]:
            _, hf, hb, hy = grip_table[0]
            return xc, hf, hb, hy
        if z >= grip_table[-1][0]:
            _, hf, hb, hy = grip_table[-1]
            return xc, hf, hb, hy
        for idx in range(len(grip_table) - 1):
            z0, hf0, hb0, hy0 = grip_table[idx]
            z1, hf1, hb1, hy1 = grip_table[idx + 1]
            if z0 <= z <= z1:
                t = (z - z0) / max(1e-6, z1 - z0)
                return (
                    xc,
                    hf0 + (hf1 - hf0) * t,
                    hb0 + (hb1 - hb0) * t,
                    hy0 + (hy1 - hy0) * t,
                )
        _, hf, hb, hy = grip_table[-1]
        return xc, hf, hb, hy

    prof_half_pos = [
        (1.000, 0.000),
        (1.000, 0.340),
        (0.985, 0.620),
        (0.915, 0.815),
        (0.790, 0.935),
        (0.610, 0.985),
        (0.320, 1.000),
        (0.000, 1.000),
        (-0.340, 0.992),
        (-0.620, 0.940),
        (-0.815, 0.820),
        (-0.935, 0.615),
        (-0.988, 0.340),
        (-1.000, 0.000),
    ]
    grip_prof = prof_half_pos + [(px, -py) for px, py in reversed(prof_half_pos[1:-1])]
    n_gprof = len(grip_prof)

    def _grip_pt(z: float, px: float, py: float) -> tuple[float, float, float]:
        xc, hf, hb, hy = _interp_grip_dims(z)
        dx = (px * hf) if px >= 0.0 else (px * hb)
        return (xc + dx, py * hy, z)

    grip_rings: list[list[bmesh.types.BMVert]] = []
    for z, _hf, _hb, _hy in grip_table:
        ring = [bm.verts.new(_grip_pt(z, px, py)) for px, py in grip_prof]
        grip_rings.append(ring)

    for k in range(len(grip_rings) - 1):
        ra, rb = grip_rings[k], grip_rings[k + 1]
        for i in range(n_gprof):
            ni = (i + 1) % n_gprof
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = 0
            f.smooth = True

    # Flared beveled magwell inner funnel
    xc0, hf0, hb0, hy0 = _interp_grip_dims(-0.0560)
    funnel_lip = [
        bm.verts.new((xc0 + (px * (hf0 - 0.0014) if px >= 0 else px * (hb0 - 0.0014)), py * (hy0 - 0.0014), -0.0558))
        for px, py in grip_prof
    ]
    funnel_deep = [
        bm.verts.new((xc0 + (px * (hf0 - 0.0030) if px >= 0 else px * (hb0 - 0.0030)), py * (hy0 - 0.0028), -0.0526))
        for px, py in grip_prof
    ]
    for i in range(n_gprof):
        ni = (i + 1) % n_gprof
        f_rim = bm.faces.new((grip_rings[0][ni], grip_rings[0][i], funnel_lip[i], funnel_lip[ni]))
        f_rim.material_index = 0
        f_rim.smooth = True
        f_in = bm.faces.new((funnel_lip[ni], funnel_lip[i], funnel_deep[i], funnel_deep[ni]))
        f_in.material_index = 4
        f_in.smooth = True
    f_fcap = bm.faces.new(list(reversed(funnel_deep)))
    f_fcap.material_index = 4
    f_gtop = bm.faces.new(grip_rings[-1])
    f_gtop.material_index = 0

    # ── B. Dedicated Proud (0.35mm) RTF4 Stippled Grip Panels (`mat_idx = 1`) ──
    def _add_conformal_rtf4_patch(
        z_rows: list[float],
        u_eval: Any,
        proud: float = 0.00035,
        sink: float = 0.00038,
    ) -> None:
        nr = len(z_rows)
        nc = u_eval("len", 0)
        in_grid: list[list[bmesh.types.BMVert]] = []
        out_grid: list[list[bmesh.types.BMVert]] = []
        for r_i, z in enumerate(z_rows):
            xc, hf, hb, hy = _interp_grip_dims(z)
            in_row: list[bmesh.types.BMVert] = []
            out_row: list[bmesh.types.BMVert] = []
            for c_i in range(nc):
                px, py = u_eval(z, c_i)
                x = xc + (px * hf if px >= 0.0 else px * hb)
                y = py * hy
                nx = px / max(1e-5, hf if px >= 0.0 else hb)
                ny = py / max(1e-5, hy)
                nl = math.hypot(nx, ny)
                nx, ny = (nx / nl, ny / nl) if nl > 1e-6 else (0.0, 1.0)
                is_border = (r_i == 0 or r_i == nr - 1 or c_i == 0 or c_i == nc - 1)
                off_out = proud * (0.55 if is_border else 1.0)
                in_row.append(bm.verts.new((x - sink * nx, y - sink * ny, z)))
                out_row.append(bm.verts.new((x + off_out * nx, y + off_out * ny, z)))
            in_grid.append(in_row)
            out_grid.append(out_row)

        for r_i in range(nr - 1):
            for c_i in range(nc - 1):
                fo = bm.faces.new((
                    out_grid[r_i][c_i], out_grid[r_i][c_i + 1],
                    out_grid[r_i + 1][c_i + 1], out_grid[r_i + 1][c_i],
                ))
                fo.material_index = 1
                fo.smooth = True
                fi = bm.faces.new((
                    in_grid[r_i][c_i + 1], in_grid[r_i][c_i],
                    in_grid[r_i + 1][c_i], in_grid[r_i + 1][c_i + 1],
                ))
                fi.material_index = 1
                fi.smooth = True
        for c_i in range(nc - 1):
            bm.faces.new((in_grid[0][c_i], in_grid[0][c_i + 1], out_grid[0][c_i + 1], out_grid[0][c_i])).material_index = 1
            bm.faces.new((out_grid[-1][c_i], out_grid[-1][c_i + 1], in_grid[-1][c_i + 1], in_grid[-1][c_i])).material_index = 1
        for r_i in range(nr - 1):
            bm.faces.new((in_grid[r_i + 1][0], in_grid[r_i][0], out_grid[r_i][0], out_grid[r_i + 1][0])).material_index = 1
            bm.faces.new((out_grid[r_i + 1][-1], out_grid[r_i][-1], in_grid[r_i][-1], in_grid[r_i + 1][-1])).material_index = 1

    for sy in (-1.0, 1.0):
        z_top_side = +0.0065 if sy < 0.0 else +0.0115
        side_zs = [-0.0445, -0.0360, -0.0250, -0.0140, -0.0030, z_top_side]
        px_cols = [-0.56, -0.28, 0.00, 0.28, 0.56]

        def _side_eval(z_arg: Any, j: int, _sy: float = sy, _cols: list[float] = px_cols) -> Any:
            if z_arg == "len":
                return len(_cols)
            px = _cols[j]
            py_abs = 0.996 - 0.14 * (px * px)
            return (px, _sy * py_abs)

        _add_conformal_rtf4_patch(side_zs, _side_eval, proud=0.00035, sink=0.00038)

    front_zs = [-0.0445, -0.0350, -0.0245, -0.0145, -0.0055]
    front_pys = [-0.46, -0.24, 0.00, 0.24, 0.46]

    def _front_eval(z_arg: Any, j: int, _pys: list[float] = front_pys) -> Any:
        if z_arg == "len":
            return len(_pys)
        py = _pys[j]
        px = 1.000 - 0.04 * (py * py)
        return (px, py)

    _add_conformal_rtf4_patch(front_zs, _front_eval, proud=0.00035, sink=0.00038)

    back_zs = [-0.0445, -0.0350, -0.0240, -0.0130, -0.0010, +0.0115]
    back_pts = [(-0.885, -0.68), (-0.968, -0.36), (-1.000, 0.00), (-0.968, 0.36), (-0.885, 0.68)]

    def _back_eval(z_arg: Any, j: int, _pts: list[tuple[float, float]] = back_pts) -> Any:
        if z_arg == "len":
            return len(_pts)
        return _pts[j]

    _add_conformal_rtf4_patch(back_zs, _back_eval, proud=0.00035, sink=0.00038)

    # ── C. Dual-Bevel Magazine Floorplate w/ 0.6mm Dark Polymer Seam Gap ──
    mag_neck_xc = -0.0550 * tan18
    _add_box_to_bm(
        bm,
        mag_neck_xc - 0.0242, mag_neck_xc + 0.0242,
        -0.0134, +0.0134,
        -0.0574, -0.0532,
        mat_idx=4,
        bevel_offset=0.0006,
        bevel_segments=1,
    )
    fp_stations = [
        (-0.0566, 0.0008, 0.93),
        (-0.0579, 0.0022, 1.00),
        (-0.0604, 0.0032, 1.01),
        (-0.0624, 0.0028, 0.99),
        (-0.0642, 0.0014, 0.89),
    ]
    fp_rings: list[list[bmesh.types.BMVert]] = []
    for fz, xf_ex, sc in fp_stations:
        xc_m = fz * tan18
        ring = []
        for px, py in grip_prof:
            dx = (px * (0.0268 * sc + xf_ex)) if px >= 0.0 else (px * 0.0276 * sc)
            dy = py * (0.0156 * sc)
            ring.append(bm.verts.new((xc_m + dx, dy, fz)))
        fp_rings.append(ring)
    for k in range(len(fp_rings) - 1):
        ra, rb = fp_rings[k], fp_rings[k + 1]
        for i in range(n_gprof):
            ni = (i + 1) % n_gprof
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = 0
            f.smooth = (k in (0, 3))
    bm.faces.new(fp_rings[0]).material_index = 0
    bm.faces.new(list(reversed(fp_rings[-1]))).material_index = 0
    _add_box_to_bm(
        bm,
        -0.0642 * tan18 - 0.0024, -0.0642 * tan18 + 0.0024,
        -0.0024, +0.0024,
        -0.06435, -0.0638,
        mat_idx=4,
        bevel_offset=0.0005,
        bevel_segments=2,
    )

    # ── D. Contoured Upper Polymer Frame Chassis + Recessed Thumb-Rest Ledges + Bullnose Chin ──
    z_fr_top = +0.03580  # Leaves exact 0.45mm rail gap below slide bottom (+0.03625)
    chassis_xs = [
        -0.0042, +0.0040, +0.0400, +0.0960,
        +0.0985, +0.1012, +0.1248, +0.1275,
        +0.1345, +0.1670,
        +0.1700, +0.1726, +0.1745, +0.1755,
    ]
    ch_rings: list[list[bmesh.types.BMVert]] = []
    for cx in chassis_xs:
        t_bn = C.clamp((cx - 0.1670) / 0.0085)
        bn_curve = t_bn * t_bn
        yo = 0.01350 - 0.00245 * bn_curve
        z_bot_c = 0.02260 if cx < 0.1150 else (0.02000 + 0.00260 * bn_curve)
        if 0.1010 <= cx <= 0.1250:
            rec = 0.00125
        elif 0.0985 < cx < 0.1010:
            rec = 0.00125 * C.smoothstep((cx - 0.0985) / 0.0025)
        elif 0.1250 < cx < 0.1275:
            rec = 0.00125 * (1.0 - C.smoothstep((cx - 0.1250) / 0.0025))
        else:
            rec = 0.0

        pts_yz = [
            (-yo + 0.0010, z_bot_c),
            (-yo, z_bot_c + 0.0010),
            (-yo, 0.0246),
            (-(yo - rec), 0.0255),
            (-(yo - rec), 0.0312),
            (-yo, 0.0321),
            (-yo, z_fr_top - 0.00085),
            (-yo + 0.00085, z_fr_top),
            (+yo - 0.00085, z_fr_top),
            (+yo, z_fr_top - 0.00085),
            (+yo, 0.0321),
            (+(yo - rec), 0.0312),
            (+(yo - rec), 0.0255),
            (+yo, 0.0246),
            (+yo, z_bot_c + 0.0010),
            (+yo - 0.0010, z_bot_c),
        ]
        ch_rings.append([bm.verts.new((cx, yy, zz)) for yy, zz in pts_yz])

    n_ch = len(ch_rings[0])
    for k in range(len(ch_rings) - 1):
        ra, rb = ch_rings[k], ch_rings[k + 1]
        for j in range(n_ch):
            jn = (j + 1) % n_ch
            f = bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
            f.material_index = 0
            f.smooth = (j in (0, 2, 4, 6, 8, 10, 12, 14)) or (k >= 9)
    bm.faces.new(list(reversed(ch_rings[0]))).material_index = 0
    bm.faces.new(ch_rings[-1]).material_index = 0

    for sy in (-1.0, 1.0):
        y_floor = sy * (0.01350 - 0.00125)
        y_pad = sy * (0.01350 - 0.00102)
        _add_box_to_bm(
            bm,
            +0.1022, +0.1238,
            min(y_floor, y_pad), max(y_floor, y_pad),
            +0.0260, +0.0306,
            mat_idx=1,
            bevel_offset=0.00020,
            bevel_segments=1,
        )

    # Dark internal slide-rail spine + 4 embedded steel slide guide tabs peeking inside the 0.45mm gap
    _add_box_to_bm(bm, +0.0010, +0.1680, -0.0084, +0.0084, +0.0342, +0.0384, mat_idx=4)
    for rx0, rx1 in ((+0.006, +0.020), (+0.102, +0.118)):
        for sy in (-1.0, 1.0):
            _add_box_to_bm(
                bm,
                rx0, rx1,
                min(sy * 0.0080, sy * 0.0098), max(sy * 0.0080, sy * 0.0098),
                +0.0354, +0.0369,
                mat_idx=2,
            )

    # ── E. 3-Slot MIL-STD-1913 Picatinny Dust Cover w/ Chamfered 45° Rail Lips ──
    pic_lugs = [
        (+0.1350, +0.1425),
        (+0.1471, +0.1538),
        (+0.1584, +0.1651),
        (+0.1697, +0.1746),
    ]
    stem_xs = [+0.1350, +0.1746]
    stem_prof = [(-0.0095, +0.0226), (-0.0095, +0.0205), (+0.0095, +0.0205), (+0.0095, +0.0226)]
    s_rings = [[bm.verts.new((xx, yy, zz)) for yy, zz in stem_prof] for xx in stem_xs]
    for j in range(4):
        jn = (j + 1) % 4
        bm.faces.new((s_rings[0][j], s_rings[0][jn], s_rings[1][jn], s_rings[1][j])).material_index = 0
    bm.faces.new(list(reversed(s_rings[0]))).material_index = 0
    bm.faces.new(s_rings[1]).material_index = 0

    pic_prof_yz = [
        (-0.0095, +0.0218),
        (-0.0114, +0.0202),
        (-0.0114, +0.0195),
        (-0.0098, +0.0182),
        (-0.0022, +0.0182),
        (0.0000, +0.0190),
        (+0.0022, +0.0182),
        (+0.0098, +0.0182),
        (+0.0114, +0.0195),
        (+0.0114, +0.0202),
        (+0.0095, +0.0218),
    ]
    for lx0, lx1 in pic_lugs:
        ch = 0.00038
        lug_xs = [(lx0, 0.94), (lx0 + ch, 1.00), (lx1 - ch, 1.00), (lx1, 0.94)]
        l_rings = []
        for lx, sc in lug_xs:
            ring = []
            for yy, zz in pic_prof_yz:
                dz = (zz - 0.0200) * sc + 0.0200
                ring.append(bm.verts.new((lx, yy * sc, dz)))
            l_rings.append(ring)
        np_p = len(pic_prof_yz)
        for k in range(len(l_rings) - 1):
            ra, rb = l_rings[k], l_rings[k + 1]
            for j in range(np_p):
                jn = (j + 1) % np_p
                f = bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
                f.material_index = 0
                f.smooth = False
        bm.faces.new(list(reversed(l_rings[0]))).material_index = 0
        bm.faces.new(l_rings[-1]).material_index = 0

    # ── F. Inlaid Brushed Stainless Steel Serial-Number Plate (`mat_idx = 3`) ──
    _add_box_to_bm(bm, +0.1168, +0.1342, -0.0056, +0.0056, +0.0197, +0.0216, mat_idx=4, bevel_offset=0.00025, bevel_segments=1)
    _add_box_to_bm(bm, +0.1175, +0.1335, -0.0049, +0.0049, +0.01955, +0.0212, mat_idx=3, bevel_offset=0.00022, bevel_segments=2)
    _add_box_to_bm(bm, +0.1195, +0.1315, -0.0007, +0.0007, +0.01948, +0.01968, mat_idx=4)

    # ── G. Smooth Rounded-Undercut Trigger Guard (`2.8mm` Wall + 6 Front Micro-Serrations) ──
    tg_path_xz = [
        (+0.0275, +0.0165),
        (+0.0295, +0.0120),
        (+0.0320, +0.0075),
        (+0.0352, +0.0038),
        (+0.0392, +0.0010),
        (+0.0442, -0.0009),
        (+0.0505, -0.0018),
        (+0.0680, -0.0019),
        (+0.0860, -0.0019),
        (+0.1025, -0.0018),
        (+0.1072, -0.0011),
        (+0.1108, +0.0006),
        (+0.1132, +0.0034),
        (+0.1144, +0.0068),
        (+0.1140, +0.0108),
        (+0.1144, +0.0148),
        (+0.1154, +0.0185),
        (+0.1165, +0.0218),
        (+0.1174, +0.0245),
    ]
    ht = 0.00140
    hw = 0.00680
    cb = 0.00058
    tg_prof_uv = [
        (-ht, -hw + cb),
        (-ht + cb, -hw),
        (+ht - cb, -hw),
        (+ht, -hw + cb),
        (+ht, +hw - cb),
        (+ht - cb, +hw),
        (-ht + cb, +hw),
        (-ht, +hw - cb),
    ]
    _add_swept_xz_tube(
        bm,
        tg_path_xz,
        tg_prof_uv,
        mat_idx=0,
        smooth_flags=[True, False, True, False, True, False, True, False],
        cap_ends=True,
    )
    for i_s in range(6):
        sz = 0.0054 + i_s * 0.00185
        bow_x = 0.1144 - 0.00045 * math.sin(C.clamp((sz - 0.0054) / 0.0095) * math.pi)
        _add_box_to_bm(
            bm,
            bow_x + 0.0010, bow_x + 0.0020,
            -0.0061, +0.0061,
            sz - 0.00048, sz + 0.00048,
            mat_idx=0,
            bevel_offset=0.00022,
            bevel_segments=1,
        )

    # ── H. Machined Steel Cross-Pins & Polymer Controls ──
    _add_recessed_frame_pin(bm, cx=+0.0720, cz=+0.0262, y_wall=0.01350, pin_r=0.00205, mat_steel_idx=2, mat_cavity_idx=4, mat_poly_idx=0)
    _add_recessed_frame_pin(bm, cx=+0.0805, cz=+0.0315, y_wall=0.01350, pin_r=0.00155, mat_steel_idx=2, mat_cavity_idx=4, mat_poly_idx=0)
    _add_recessed_frame_pin(bm, cx=+0.0115, cz=+0.0285, y_wall=0.01350, pin_r=0.00165, mat_steel_idx=2, mat_cavity_idx=4, mat_poly_idx=0)

    # Checkered magazine catch (`-Y` camera side + flush reverse tail)
    _add_box_to_bm(bm, +0.0246, +0.0354, -0.0148, -0.0134, +0.0074, +0.0210, mat_idx=4, bevel_offset=0.0003, bevel_segments=1)
    _add_box_to_bm(bm, +0.0255, +0.0345, -0.0166, -0.0136, +0.0082, +0.0202, mat_idx=0, bevel_offset=0.00055, bevel_segments=2)
    for i_m in range(6):
        mz = 0.0094 + i_m * 0.00188
        _add_box_to_bm(bm, +0.0263, +0.0337, -0.01705, -0.0163, mz - 0.00042, mz + 0.00042, mat_idx=0, bevel_offset=0.00018, bevel_segments=1)
    _add_box_to_bm(bm, +0.0258, +0.0342, +0.0135, +0.0146, +0.0085, +0.0198, mat_idx=0, bevel_offset=0.00035, bevel_segments=1)

    # Bilateral serrated takedown lock tabs
    for sy in (-1.0, 1.0):
        _add_box_to_bm(
            bm, +0.0922, +0.1003,
            min(sy * 0.0128, sy * 0.0138), max(sy * 0.0128, sy * 0.0138),
            +0.0250, +0.0312, mat_idx=4, bevel_offset=0.00025, bevel_segments=1,
        )
        _add_box_to_bm(
            bm, +0.0932, +0.0993,
            min(sy * 0.0130, sy * 0.0150), max(sy * 0.0130, sy * 0.0150),
            +0.0256, +0.0306, mat_idx=2, bevel_offset=0.00038, bevel_segments=2,
        )
        for i_td in range(4):
            tx = 0.0940 + i_td * 0.00145
            _add_box_to_bm(
                bm, tx - 0.00036, tx + 0.00036,
                min(sy * 0.0146, sy * 0.01545), max(sy * 0.0146, sy * 0.01545),
                +0.0260, +0.0302, mat_idx=2, bevel_offset=0.00014, bevel_segments=1,
            )

    # Contoured ambidextrous Gen-5 slide-stop lever + polymer guard shroud
    for sy in (-1.0, 1.0):
        _add_box_to_bm(
            bm, +0.0395, +0.0685,
            min(sy * 0.0132, sy * 0.0154), max(sy * 0.0132, sy * 0.0154),
            +0.0298, +0.0320, mat_idx=0, bevel_offset=0.00055, bevel_segments=2,
        )
        _add_box_to_bm(
            bm, +0.0410, +0.0705,
            min(sy * 0.0128, sy * 0.0137), max(sy * 0.0128, sy * 0.0137),
            +0.0320, +0.0358, mat_idx=4,
        )
        _add_box_to_bm(
            bm, +0.0550, +0.0702,
            min(sy * 0.0132, sy * 0.0153), max(sy * 0.0132, sy * 0.0153),
            +0.0323, +0.0361, mat_idx=2, bevel_offset=0.00042, bevel_segments=2,
        )
        _add_box_to_bm(
            bm, +0.0415, +0.0565,
            min(sy * 0.0134, sy * 0.0169), max(sy * 0.0134, sy * 0.0169),
            +0.0324, +0.0368, mat_idx=2, bevel_offset=0.00055, bevel_segments=2,
        )
        for i_ss in range(4):
            sx = 0.0432 + i_ss * 0.0032
            _add_box_to_bm(
                bm, sx - 0.0007, sx + 0.0007,
                min(sy * 0.0162, sy * 0.01715), max(sy * 0.0162, sy * 0.01715),
                +0.0332, +0.0366, mat_idx=2, bevel_offset=0.00018, bevel_segments=1,
            )

    frame_obj = _create_mesh_obj(
        "Glock19_Frame",
        bm,
        col,
        [mat_poly, mat_stipple, mat_steel, mat_stainless, mat_cavity],
        parent=parent,
        smooth=None,
    )

    # ── I. Contoured Slotted Safe-Action Trigger + Independently Pivoting Safety Blade ──
    bm_trig = bmesh.new()

    def _extrude_xz_polygon(
        bm_t: bmesh.types.BMesh,
        pts_xz: list[tuple[float, float]],
        y0: float,
        y1: float,
        mat_idx: int = 0,
        bevel_off: float = 0.00032,
    ) -> None:
        v0 = [bm_t.verts.new((px, y0, pz)) for px, pz in pts_xz]
        v1 = [bm_t.verts.new((px, y1, pz)) for px, pz in pts_xz]
        f0 = bm_t.faces.new(list(reversed(v0)))
        f1 = bm_t.faces.new(v1)
        f0.material_index = mat_idx
        f1.material_index = mat_idx
        edges = list(f0.edges) + list(f1.edges)
        for i in range(len(pts_xz)):
            ni = (i + 1) % len(pts_xz)
            fq = bm_t.faces.new((v0[i], v0[ni], v1[ni], v1[i]))
            fq.material_index = mat_idx
        if bevel_off > 0.0:
            bev = bmesh.ops.bevel(
                bm_t,
                geom=list(set(edges)),
                offset=bevel_off,
                offset_type="OFFSET",
                segments=2,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
            for fb in bev.get("faces", []):
                fb.material_index = mat_idx
                fb.smooth = True

    cheek_pts = [
        (+0.0002, -0.0018),
        (+0.0044, -0.0058),
        (+0.0076, -0.0102),
        (+0.0102, -0.0155),
        (+0.0114, -0.0208),
        (+0.0080, -0.0222),
        (+0.0056, -0.0166),
        (+0.0024, -0.0108),
        (-0.0028, -0.0032),
    ]
    _extrude_xz_polygon(bm_trig, cheek_pts, -0.0037, -0.0014, mat_idx=0, bevel_off=0.00032)
    _extrude_xz_polygon(bm_trig, cheek_pts, +0.0014, +0.0037, mat_idx=0, bevel_off=0.00032)

    spine_pts = [
        (-0.0005, -0.0020),
        (+0.0036, -0.0058),
        (+0.0050, -0.0105),
        (+0.0072, -0.0160),
        (+0.0088, -0.0216),
        (+0.0074, -0.0220),
        (+0.0052, -0.0165),
        (+0.0020, -0.0108),
        (-0.0028, -0.0032),
    ]
    _extrude_xz_polygon(bm_trig, spine_pts, -0.0016, +0.0016, mat_idx=0, bevel_off=0.00022)
    _add_box_to_bm(bm_trig, -0.0035, +0.0015, -0.0022, +0.0022, -0.0035, +0.0018, mat_idx=1, bevel_offset=0.0003, bevel_segments=1)

    trig_obj = _create_mesh_obj(
        "Glock19_Trigger",
        bm_trig,
        col,
        [mat_poly, mat_steel],
        parent=parent,
        location=(+0.072, 0.0, +0.025),
        smooth=True,
    )

    bm_safe = bmesh.new()
    blade_pts = [
        (-0.0008, +0.0012),
        (+0.0022, +0.0006),
        (+0.0048, -0.0036),
        (+0.0074, -0.0086),
        (+0.0084, -0.0124),
        (+0.0054, -0.0132),
        (+0.0026, -0.0082),
        (+0.0002, -0.0032),
        (-0.0012, -0.0004),
    ]
    _extrude_xz_polygon(bm_safe, blade_pts, -0.00110, +0.00110, mat_idx=0, bevel_off=0.00022)
    _add_y_cylinder_to_bm(bm_safe, cx=+0.0004, y0=-0.0038, y1=+0.0038, cz=0.0, radius=0.00065, segs=12, mat_idx=1)

    safe_obj = _create_mesh_obj(
        "Glock19_TriggerSafety",
        bm_safe,
        col,
        [mat_poly, mat_steel],
        parent=trig_obj,
        location=(+0.0046, 0.0, -0.0068),
        smooth=True,
    )
    return frame_obj, trig_obj, safe_obj


def _build_glock_slide_and_sights(
    col: bpy.types.Collection,
    parent: bpy.types.Object,
    mat_steel: bpy.types.Material,
    mat_tritium: bpy.types.Material,
    mat_tritium_green: bpy.types.Material,
    mat_stainless: bpy.types.Material,
    mat_cavity: bpy.types.Material,
    mat_etch: bpy.types.Material,
) -> bpy.types.Object:
    """
    Build monolithic CNC-milled Glock 19 Gen 5 nDLC steel slide (`183.2mm L x 25.5mm W x 29.75mm H`):
      - Exact `0.45mm` slide-to-frame rail gap (`Z_bot = +0.03625` vs frame `+0.03580`).
      - Signature Gen-5 `2.4mm` longitudinal top bevel flats + 3-segment smooth radius fillets.
      - Smooth 6-station tapered Gen-5 front bullnose (`X = +0.1670 .. +0.1782`).
      - 6 front + 7 rear recessed precision serrations w/ `45°` chamfered vertical shoulders.
      - Precision beveled right-side (`-Y`) & top ejection port w/ curved lower lip & breech face.
      - Recessed angled steel extractor bar, raised LCI pip, & bilateral slide-stop catch notches.
      - Watertight dual-aperture machined front muzzle face (barrel bushing + guide-rod hood).
      - Dovetailed steel Tritium Night Sights (white outer rings + glowing green tritium vials).
      - Micro-relief laser-etched `"G19 Gen5"` / `"9x19"` right-flank slide markings.
    """
    bm = bmesh.new()

    x_rear = -0.0050
    x_port0 = +0.0628
    x_port1 = +0.0982
    x_front = +0.1782
    x_bn0 = +0.1670

    z_bot = +0.03625
    z_serr_bot = +0.03725
    z_serr_top = +0.06105
    z_cham0 = +0.06115
    z_top = +0.06600
    z_port_lip = +0.04720
    z_in_top = +0.06120

    y_out = 0.01275
    y_in = 0.00855

    rear_serr = [0.0065 + i * 0.0048 for i in range(7)]
    front_serr = [0.1275 + i * 0.0048 for i in range(6)]

    def _build_serration_stations(
        xa: float,
        xb: float,
        serr_xs: list[float],
        extra_xs: list[float] | None = None,
    ) -> list[tuple[float, float]]:
        raw: list[tuple[float, float]] = [(xa, 0.0), (xb, 0.0)]
        gw = 0.00215
        gd = 0.00115
        ch_x = 0.00028
        ch_d = 0.00024
        for gx in sorted(serr_xs):
            g0 = gx - 0.5 * gw
            g1 = gx + 0.5 * gw
            if g0 <= xa + 0.0009 or g1 >= xb - 0.0009:
                continue
            raw.extend([
                (g0 - 0.00035, 0.0),
                (g0, 0.0),
                (g0 + ch_x, ch_d),
                (g0 + ch_x + 0.00026, gd),
                (g1 - ch_x - 0.00026, gd),
                (g1 - ch_x, ch_d),
                (g1, 0.0),
                (g1 + 0.00035, 0.0),
            ])
        if extra_xs:
            for ex in extra_xs:
                if xa + 1e-4 < ex < xb - 1e-4:
                    if all(abs(ex - gx) > 0.5 * gw + 0.0005 for gx in serr_xs):
                        raw.append((ex, 0.0))
        raw.sort(key=lambda t: t[0])
        clean: list[tuple[float, float]] = []
        for x, d in raw:
            if not clean or (x - clean[-1][0]) >= 2e-5:
                clean.append((x, d))
        return clean

    def _bullnose_offsets(x: float) -> tuple[float, float]:
        if x <= x_bn0:
            return (0.0, 0.0)
        u = C.clamp((x - x_bn0) / (x_front - x_bn0))
        c_y = (u ** 1.75) * 0.00265
        c_z = (max(0.0, (u - 0.15) / 0.85) ** 1.85) * 0.00165
        return (c_y, c_z)

    def _inverted_u_section(
        x: float,
        d_r: float,
        d_l: float,
        port_bevel: float = 0.0,
    ) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
        bn_y, bn_z = _bullnose_offsets(x)
        yo = y_out - bn_y
        zt = z_top - bn_z - port_bevel * 0.55
        zc0 = z_cham0 - bn_z * 0.45

        def _half_side(s: float, d_serr: float) -> list[tuple[float, float]]:
            pb = port_bevel if s < 0.0 else 0.0
            y_w = yo - pb * 0.55
            return [
                (s * (y_w - 0.00045), z_bot),
                (s * y_w, z_bot + 0.00045),
                (s * y_w, z_serr_bot),
                (s * (y_w - d_serr), z_serr_bot + 0.00036),
                (s * (y_w - d_serr), z_serr_top - 0.00038),
                (s * y_w, z_serr_top),
                (s * (y_w - 0.00010), zc0 + 0.00050),
                (s * (y_w - 0.00034), zc0 + 0.00098),
                (s * (y_w - 0.00242), zt - 0.00102),
                (s * (y_w - 0.00296), zt - 0.00046),
                (s * (y_w - 0.00362), zt - 0.00012),
                (s * (y_w - 0.00425), zt),
            ]

        r_pts = _half_side(-1.0, d_r)
        l_pts = list(reversed(_half_side(+1.0, d_l)))
        outer = r_pts + l_pts
        y_in_eff = min(y_in, yo - 0.0020)
        z_it_eff = min(z_in_top, zt - 0.0034)
        inner = [
            (+y_in_eff, z_bot),
            (+y_in_eff, z_it_eff),
            (-y_in_eff, z_it_eff),
            (-y_in_eff, z_bot),
        ]
        return outer, inner

    def _cap_inverted_u_ring(ring: list[bmesh.types.BMVert], flip: bool, mat_idx: int = 0) -> None:
        def _mk(vs: tuple[bmesh.types.BMVert, ...]) -> None:
            f = bm.faces.new(list(reversed(vs)) if flip else list(vs))
            f.material_index = mat_idx
            f.smooth = False

        _mk((ring[27], ring[0], ring[1], ring[2]))
        _mk((ring[27], ring[2], ring[3], ring[4], ring[26]))
        _mk((ring[26], ring[4], ring[5], ring[6], ring[7]))
        _mk((ring[26], ring[7], ring[8], ring[9], ring[10], ring[11]))
        _mk((ring[26], ring[11], ring[12], ring[25]))
        _mk((ring[25], ring[12], ring[13], ring[14], ring[15], ring[16]))
        _mk((ring[25], ring[16], ring[17], ring[18], ring[19]))
        _mk((ring[25], ring[19], ring[20], ring[21], ring[24]))
        _mk((ring[24], ring[21], ring[22], ring[23]))

    def _build_monolithic_slide_zone(
        stations: list[tuple[float, float]],
        bevel_start_port: bool = False,
        bevel_end_port: bool = False,
    ) -> None:
        rings: list[list[bmesh.types.BMVert]] = []
        for idx, (xx, gd) in enumerate(stations):
            pb = 0.0
            if bevel_start_port and idx == 0:
                pb = 0.00055
            elif bevel_end_port and idx == len(stations) - 1:
                pb = 0.00055
            outer, inner = _inverted_u_section(xx, gd, gd, port_bevel=pb)
            rings.append([bm.verts.new((xx, yy, zz)) for yy, zz in (outer + inner)])

        n_r = len(rings[0])
        smooth_edge_idxs = {5, 6, 8, 9, 10, 12, 13, 14, 16, 17}
        for k in range(len(rings) - 1):
            ra, rb = rings[k], rings[k + 1]
            in_bn = (stations[k][0] >= x_bn0 - 1e-4)
            for j in range(n_r):
                jn = (j + 1) % n_r
                f = bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
                f.material_index = 0
                f.smooth = (j in smooth_edge_idxs) or (in_bn and j < 24)
        _cap_inverted_u_ring(rings[0], flip=True, mat_idx=0)
        _cap_inverted_u_ring(rings[-1], flip=False, mat_idx=0)

    rear_stations = _build_serration_stations(
        x_rear, x_port0, rear_serr,
        extra_xs=[x_rear + 0.0006, x_port0 - 0.00065],
    )
    _build_monolithic_slide_zone(rear_stations, bevel_start_port=False, bevel_end_port=True)

    bn_xs = [x_bn0 + (x_front - x_bn0) * (k / 6.0) for k in range(1, 6)]
    front_stations = _build_serration_stations(
        x_port1, x_front, front_serr,
        extra_xs=[x_port1 + 0.00065, x_bn0] + bn_xs,
    )
    _build_monolithic_slide_zone(front_stations, bevel_start_port=True, bevel_end_port=False)

    # Ejection port left upper bridge
    l_port_xs = [x_port0, x_port0 + 0.0012, x_port1 - 0.0012, x_port1]
    l_port_rings: list[list[bmesh.types.BMVert]] = []
    for px in l_port_xs:
        outer, _inner = _inverted_u_section(px, 0.0, 0.0, port_bevel=0.0)
        l_pts = list(outer[12:24]) + [(+y_in, z_bot), (+y_in, z_top - 0.0014)]
        l_port_rings.append([bm.verts.new((px, yy, zz)) for yy, zz in l_pts])
    nl_p = len(l_port_rings[0])
    for k in range(len(l_port_rings) - 1):
        ra, rb = l_port_rings[k], l_port_rings[k + 1]
        for j in range(nl_p):
            jn = (j + 1) % nl_p
            f = bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
            f.material_index = 0
            f.smooth = (j in (0, 1, 2, 4, 5))
    bm.faces.new(list(reversed(l_port_rings[0]))).material_index = 0
    bm.faces.new(l_port_rings[-1]).material_index = 0

    # Right (-Y) low-cut beveled ejection port rail
    r_port_specs = [
        (x_port0, z_port_lip + 0.0016),
        (x_port0 + 0.0022, z_port_lip + 0.0002),
        (x_port0 + 0.0065, z_port_lip - 0.0004),
        (x_port1 - 0.0065, z_port_lip - 0.0004),
        (x_port1 - 0.0022, z_port_lip + 0.0002),
        (x_port1, z_port_lip + 0.0016),
    ]
    r_port_rings: list[list[bmesh.types.BMVert]] = []
    for px, zlip in r_port_specs:
        r_pts = [
            (-y_in, z_bot),
            (-y_out + 0.00045, z_bot),
            (-y_out, z_bot + 0.00045),
            (-y_out, zlip - 0.00065),
            (-y_out + 0.00075, zlip),
            (-y_in, zlip - 0.00110),
        ]
        r_port_rings.append([bm.verts.new((px, yy, zz)) for yy, zz in r_pts])
    for k in range(len(r_port_rings) - 1):
        ra, rb = r_port_rings[k], r_port_rings[k + 1]
        for j in range(6):
            jn = (j + 1) % 6
            f = bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
            f.material_index = 0
            f.smooth = (j in (1, 3, 4))
    bm.faces.new(list(reversed(r_port_rings[0]))).material_index = 0
    bm.faces.new(r_port_rings[-1]).material_index = 0

    # Bilateral Gen-5 slide-stop engagement notch recesses along lower slide skirt (`X=+0.0560..+0.0620`)
    for sy in (-1.0, 1.0):
        _add_box_to_bm(
            bm,
            +0.0562, +0.0618,
            min(sy * (y_out - 0.0011), sy * (y_out + 0.0001)),
            max(sy * (y_out - 0.0011), sy * (y_out + 0.0001)),
            z_bot - 0.00005, z_bot + 0.0028,
            mat_idx=3,
            bevel_offset=0.00018,
            bevel_segments=1,
        )

    # Solid inner breech face wall + rear slide cover plate
    _add_box_to_bm(bm, x_rear + 0.0012, x_port0 - 0.0004, -y_in - 0.0002, +y_in + 0.0002, z_bot + 0.0025, z_in_top + 0.0006, mat_idx=3)
    _add_box_to_bm(bm, x_rear - 0.0001, x_rear + 0.0016, -0.0092, +0.0092, z_bot + 0.0026, z_top - 0.0032, mat_idx=3)
    _add_box_to_bm(bm, x_rear - 0.00045, x_rear + 0.0012, -0.0086, +0.0086, z_bot + 0.0032, z_top - 0.0038, mat_idx=0, bevel_offset=0.00045, bevel_segments=2)

    # Recessed angled steel extractor bar & Loaded-Chamber Indicator (LCI) pip (`-Y` flank)
    _add_box_to_bm(bm, +0.0430, +0.0630, -y_out - 0.00015, -y_out + 0.0012, +0.0518, +0.0580, mat_idx=3)
    ext_xs = [
        (+0.0436, -y_out - 0.00005),
        (+0.0442, -y_out - 0.00028),
        (+0.0584, -y_out - 0.00048),
        (+0.0590, -y_out - 0.00095),
        (+0.0622, -y_out - 0.00095),
        (+0.0628, -y_out - 0.00025),
    ]
    ext_rings: list[list[bmesh.types.BMVert]] = []
    for ex, ey_out in ext_xs:
        e_pts = [
            (-y_out + 0.0010, +0.0522),
            (ey_out + 0.00025, +0.0522),
            (ey_out, +0.05255),
            (ey_out, +0.05725),
            (ey_out + 0.00025, +0.0576),
            (-y_out + 0.0010, +0.0576),
        ]
        ext_rings.append([bm.verts.new((ex, yy, zz)) for yy, zz in e_pts])
    for k in range(len(ext_rings) - 1):
        ra, rb = ext_rings[k], ext_rings[k + 1]
        for j in range(6):
            jn = (j + 1) % 6
            f = bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
            f.material_index = 0
            f.smooth = (j in (1, 3))
    bm.faces.new(list(reversed(ext_rings[0]))).material_index = 0
    bm.faces.new(ext_rings[-1]).material_index = 0
    _add_box_to_bm(bm, +0.0594, +0.0620, -y_out - 0.00105, -y_out - 0.00080, +0.0532, +0.0566, mat_idx=4, bevel_offset=0.00014, bevel_segments=1)

    # Dual-aperture CNC front muzzle face (barrel bushing + guide-rod hood)
    r_b_hole = 0.00725
    r_b_cham = 0.00768
    z_bc = +0.0500
    b_segs = 32
    y_muzzle_lim = 0.00995
    z_muzzle_lo = +0.04175
    z_muzzle_hi = +0.06375

    def _ray_to_muzzle_box(dy: float, dz: float) -> tuple[float, float]:
        t_lim = 99.0
        if abs(dy) > 1e-6:
            t_lim = min(t_lim, y_muzzle_lim / abs(dy))
        if dz > 1e-6:
            t_lim = min(t_lim, (z_muzzle_hi - z_bc) / dz)
        elif dz < -1e-6:
            t_lim = min(t_lim, (z_bc - z_muzzle_lo) / (-dz))
        yy = dy * t_lim
        zz = z_bc + dz * t_lim
        if zz > 0.0595 and abs(yy) > 0.0058:
            over = (abs(yy) - 0.0058) + (zz - 0.0595)
            if over > 0.0044:
                scale = 0.0044 / over
                yy = math.copysign(0.0058 + (abs(yy) - 0.0058) * scale, yy)
                zz = 0.0595 + (zz - 0.0595) * scale
        return (yy, zz)

    m_rings: list[list[bmesh.types.BMVert]] = [[], [], [], [], []]
    for i in range(b_segs):
        ang = 2.0 * math.pi * i / b_segs
        ca, sa = math.cos(ang), math.sin(ang)
        oy, oz = _ray_to_muzzle_box(ca, sa)
        m_rings[0].append(bm.verts.new((x_front - 0.00008, oy, oz)))
        m_rings[1].append(bm.verts.new((x_front - 0.00008, r_b_cham * ca, z_bc + r_b_cham * sa)))
        m_rings[2].append(bm.verts.new((x_front - 0.00058, r_b_hole * ca, z_bc + r_b_hole * sa)))
        m_rings[3].append(bm.verts.new((x_front - 0.00540, r_b_hole * ca, z_bc + r_b_hole * sa)))
        m_rings[4].append(bm.verts.new((x_front - 0.00540, oy, oz)))

    ring_strip_meta = [
        (0, 1, 0, False),
        (1, 2, 0, True),
        (2, 3, 3, True),
        (3, 4, 3, False),
        (4, 0, 0, False),
    ]
    for idx_a, idx_b, mi, sm in ring_strip_meta:
        ra, rb = m_rings[idx_a], m_rings[idx_b]
        for i in range(b_segs):
            ni = (i + 1) % b_segs
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = mi
            f.smooth = sm

    r_g_hole = 0.00425
    r_g_cham = 0.00462
    z_gc = +0.03650
    g_segs = 16
    g_rings: list[list[bmesh.types.BMVert]] = [[], [], [], [], []]
    for i in range(g_segs + 1):
        ang = math.pi * (i / float(g_segs))
        ca, sa = math.cos(ang), math.sin(ang)
        t_lim = 99.0
        if abs(ca) > 1e-6:
            t_lim = min(t_lim, y_muzzle_lim / abs(ca))
        if sa > 1e-6:
            t_lim = min(t_lim, (z_muzzle_lo + 0.00010 - z_gc) / sa)
        oy = ca * t_lim
        oz = max(z_bot + 0.00008, z_gc + sa * t_lim)
        g_rings[0].append(bm.verts.new((x_front - 0.00008, oy, oz)))
        g_rings[1].append(bm.verts.new((x_front - 0.00008, r_g_cham * ca, max(z_bot + 0.00008, z_gc + r_g_cham * sa))))
        g_rings[2].append(bm.verts.new((x_front - 0.00048, r_g_hole * ca, max(z_bot + 0.00008, z_gc + r_g_hole * sa))))
        g_rings[3].append(bm.verts.new((x_front - 0.00540, r_g_hole * ca, max(z_bot + 0.00008, z_gc + r_g_hole * sa))))
        g_rings[4].append(bm.verts.new((x_front - 0.00540, oy, oz)))

    for idx_a, idx_b, mi, sm in ring_strip_meta:
        ra, rb = g_rings[idx_a], g_rings[idx_b]
        for i in range(g_segs):
            f = bm.faces.new((ra[i], ra[i + 1], rb[i + 1], rb[i]))
            f.material_index = mi
            f.smooth = sm
    for end_i, rev in ((0, True), (g_segs, False)):
        end_vs = [g_rings[k][end_i] for k in range(5)]
        f_e = bm.faces.new(list(reversed(end_vs)) if rev else end_vs)
        f_e.material_index = 0

    # Dovetailed steel Tritium Night Sights (Rear U-notch + Front Post)
    _add_box_to_bm(bm, +0.0038, +0.0140, -0.0086, +0.0086, z_top - 0.00025, z_top + 0.00045, mat_idx=3)
    _add_box_to_bm(bm, +0.0044, +0.0134, -0.0083, +0.0083, z_top + 0.00025, z_top + 0.0020, mat_idx=0, bevel_offset=0.00038, bevel_segments=2)
    for sy in (-1.0, 1.0):
        y_in_s, y_out_s = (0.00195, 0.0082) if sy > 0 else (-0.0082, -0.00195)
        y_top_out = 0.0072 if sy > 0 else -0.0072
        y_top_in = 0.00205 if sy > 0 else -0.00205
        b_ring = [
            bm.verts.new((+0.0048, y_in_s, z_top + 0.0018)),
            bm.verts.new((+0.0130, y_in_s, z_top + 0.0018)),
            bm.verts.new((+0.0130, y_out_s, z_top + 0.0018)),
            bm.verts.new((+0.0048, y_out_s, z_top + 0.0018)),
        ]
        t_ring = [
            bm.verts.new((+0.0056, y_top_in, z_top + 0.0063)),
            bm.verts.new((+0.0124, y_top_in, z_top + 0.0063)),
            bm.verts.new((+0.0124, y_top_out, z_top + 0.0063)),
            bm.verts.new((+0.0056, y_top_out, z_top + 0.0063)),
        ]
        if sy < 0:
            b_ring = list(reversed(b_ring))
            t_ring = list(reversed(t_ring))
        w_faces = [bm.faces.new(list(reversed(b_ring))), bm.faces.new(t_ring)]
        for i in range(4):
            ni = (i + 1) % 4
            w_faces.append(bm.faces.new((b_ring[i], b_ring[ni], t_ring[ni], t_ring[i])))
        for wf in w_faces:
            wf.material_index = 0
        w_edges = list({e for wf in w_faces for e in wf.edges})
        bev = bmesh.ops.bevel(
            bm, geom=w_edges, offset=0.00038, offset_type="OFFSET",
            segments=2, profile=0.5, affect="EDGES", clamp_overlap=True,
        )
        for fb in bev.get("faces", []):
            fb.material_index = 0
            fb.smooth = True

        _add_tritium_sight_lamp(
            bm, center=(+0.0051, sy * 0.0048, z_top + 0.0043),
            axis="X", sign=-1.0,
            r_bezel=0.00142, r_white=0.00126, r_green=0.00072, depth=0.0007,
            mat_cavity_idx=3, mat_white_idx=1, mat_green_idx=2,
        )
    _add_tritium_sight_lamp(
        bm, center=(+0.0090, -0.00765, z_top + 0.0042),
        axis="Y", sign=-1.0,
        r_bezel=0.00105, r_white=0.00090, r_green=0.00052, depth=0.0005,
        mat_cavity_idx=3, mat_white_idx=1, mat_green_idx=2,
    )
    _add_box_to_bm(bm, +0.0045, +0.0054, -0.0033, +0.0033, z_top + 0.0019, z_top + 0.00265, mat_idx=1, bevel_offset=0.00014, bevel_segments=1)

    # Front dovetailed post sight
    _add_box_to_bm(bm, +0.1616, +0.1714, -0.0029, +0.0029, z_top - 0.00030, z_top + 0.00045, mat_idx=3)
    _add_box_to_bm(bm, +0.1620, +0.1710, -0.0025, +0.0025, z_top + 0.00025, z_top + 0.0014, mat_idx=0, bevel_offset=0.00028, bevel_segments=2)
    fb_ring = [
        bm.verts.new((+0.1624, -0.00195, z_top + 0.0012)),
        bm.verts.new((+0.1708, -0.00195, z_top + 0.0012)),
        bm.verts.new((+0.1708, +0.00195, z_top + 0.0012)),
        bm.verts.new((+0.1624, +0.00195, z_top + 0.0012)),
    ]
    ft_ring = [
        bm.verts.new((+0.1628, -0.00172, z_top + 0.00635)),
        bm.verts.new((+0.1698, -0.00172, z_top + 0.00635)),
        bm.verts.new((+0.1698, +0.00172, z_top + 0.00635)),
        bm.verts.new((+0.1628, +0.00172, z_top + 0.00635)),
    ]
    ff_faces = [bm.faces.new(list(reversed(fb_ring))), bm.faces.new(ft_ring)]
    for i in range(4):
        ni = (i + 1) % 4
        ff_faces.append(bm.faces.new((fb_ring[i], fb_ring[ni], ft_ring[ni], ft_ring[i])))
    for ff_f in ff_faces:
        ff_f.material_index = 0
    ff_edges = list({e for ff_f in ff_faces for e in ff_f.edges})
    bev_f = bmesh.ops.bevel(
        bm, geom=ff_edges, offset=0.00032, offset_type="OFFSET",
        segments=2, profile=0.5, affect="EDGES", clamp_overlap=True,
    )
    for fb in bev_f.get("faces", []):
        fb.material_index = 0
        fb.smooth = True

    _add_tritium_sight_lamp(
        bm, center=(+0.1625, 0.0, z_top + 0.0041),
        axis="X", sign=-1.0,
        r_bezel=0.00148, r_white=0.00132, r_green=0.00076, depth=0.0007,
        mat_cavity_idx=3, mat_white_idx=1, mat_green_idx=2,
    )
    for sy in (-1.0, 1.0):
        _add_tritium_sight_lamp(
            bm, center=(+0.1665, sy * 0.00182, z_top + 0.0041),
            axis="Y", sign=sy,
            r_bezel=0.00125, r_white=0.00112, r_green=0.00064, depth=0.0006,
            mat_cavity_idx=3, mat_white_idx=1, mat_green_idx=2,
        )

    slide_obj = _create_mesh_obj(
        "Glock19_Slide",
        bm,
        col,
        [mat_steel, mat_tritium, mat_tritium_green, mat_cavity, mat_stainless],
        parent=parent,
        smooth=None,
    )

    # Micro-relief laser-etched right-flank (`-Y`) slide markings: `"G19 Gen5"` / `"9x19"`
    bold_font = _resolve_bold_font()
    markings = [
        ("Glock19_SlideMark_Model", "G19 Gen5", (+0.1128, -y_out - 0.00004, +0.0522), 0.0043),
        ("Glock19_SlideMark_Caliber", "9x19", (+0.1128, -y_out - 0.00004, +0.0456), 0.0033),
    ]
    for m_name, m_text, m_loc, m_size in markings:
        curve = bpy.data.curves.new(f"{m_name}_Curve", type="FONT")
        curve.body = m_text
        if bold_font is not None:
            curve.font = bold_font
        curve.size = m_size
        curve.space_character = 1.06
        curve.align_x = "CENTER"
        curve.align_y = "CENTER"
        curve.extrude = 0.000125
        curve.bevel_depth = 0.000032
        curve.bevel_resolution = 1
        curve.materials.append(mat_etch)

        mark_obj = bpy.data.objects.new(m_name, curve)
        col.objects.link(mark_obj)
        mark_obj.parent = slide_obj
        mark_obj.location = m_loc
        mark_obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        mark_obj.visible_shadow = False

    return slide_obj


def _build_glock_barrel_and_guiderod(
    col: bpy.types.Collection,
    parent: bpy.types.Object,
    mat_steel: bpy.types.Material,
    mat_stainless: bpy.types.Material,
    mat_brass: bpy.types.Material,
    mat_cavity: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    """
    Build tilting Glock 19 Gen 5 Marksman barrel (`9.01mm` ID polygonal rifled + target crown),
    recessed dual-captive telescopic recoil guide rod, and chambered brass cartridge rim.
    """
    bm = bmesh.new()

    hood_xs = [+0.0636, +0.0642, +0.0968, +0.0976]
    hood_yz = [
        (-0.0076, +0.0432),
        (-0.0085, +0.0442),
        (-0.0085, +0.0628),
        (-0.0067, +0.06560),
        (+0.0067, +0.06560),
        (+0.0085, +0.0628),
        (+0.0085, +0.0442),
        (+0.0076, +0.0432),
    ]
    h_rings: list[list[bmesh.types.BMVert]] = []
    for hx in hood_xs:
        sc = 0.96 if hx in (hood_xs[0], hood_xs[-1]) else 1.0
        ring = []
        for yy, zz in hood_yz:
            dz = (zz - 0.0540) * sc + 0.0540
            ring.append(bm.verts.new((hx, yy * sc, dz)))
        h_rings.append(ring)
    for k in range(len(h_rings) - 1):
        ra, rb = h_rings[k], h_rings[k + 1]
        for j in range(len(hood_yz)):
            jn = (j + 1) % len(hood_yz)
            f = bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
            f.material_index = 0
            f.smooth = (j in (0, 2, 4, 6))
    bm.faces.new(list(reversed(h_rings[0]))).material_index = 0
    bm.faces.new(h_rings[-1]).material_index = 0

    _add_box_to_bm(bm, +0.0635, +0.0662, -0.0014, +0.0014, +0.0648, +0.06575, mat_idx=1)
    _add_box_to_bm(bm, +0.0660, +0.0940, -0.0054, +0.0054, +0.0384, +0.0442, mat_idx=0, bevel_offset=0.0005, bevel_segments=2)
    _add_x_cylinder_to_bm(bm, +0.0955, +0.1025, 0.0, +0.0500, 0.00745, 0.00690, segs=36, mat_idx=0)

    r_od = 0.00690
    r_id = 0.004505  # Exact 9.01mm bore diameter
    lathe_spec: list[tuple[float, float, bool, int, bool]] = [
        (+0.0980, r_od, False, 0, True),
        (+0.1782, r_od, False, 0, True),
        (+0.1794, r_od - 0.00018, False, 0, True),
        (+0.1800, r_od - 0.00062, False, 0, True),
        (+0.1800, r_id + 0.00095, False, 0, False),
        (+0.1794, r_id + 0.00042, False, 2, True),
        (+0.1786, r_id, True, 0, True),
    ]
    for s_i in range(1, 13):
        bx = 0.1786 - (0.0676 * (s_i / 12.0))
        lathe_spec.append((bx, r_id, True, 0 if s_i < 10 else 1, True))
    lathe_spec.append((+0.1100, 0.00025, False, 1, False))

    segs = 48
    b_rings: list[list[bmesh.types.BMVert]] = []
    for x, r, is_rifled, _mi, _sm in lathe_spec:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            r_eff = r
            if is_rifled:
                twist = 6.0 * (ang + (0.1786 - x) * (2.0 * math.pi / 0.250))
                flute = 0.5 + 0.5 * math.tanh(1.65 * math.cos(twist))
                r_eff -= 0.00024 * flute
            ring.append(bm.verts.new((x, r_eff * math.cos(ang), +0.0500 + r_eff * math.sin(ang))))
        b_rings.append(ring)

    for k in range(len(b_rings) - 1):
        ra, rb = b_rings[k], b_rings[k + 1]
        mi = lathe_spec[k + 1][3]
        sm = lathe_spec[k + 1][4]
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = mi
            f.smooth = sm
    bm.faces.new(b_rings[-1]).material_index = 1

    barrel_obj = _create_mesh_obj(
        "Glock19_Barrel",
        bm,
        col,
        [mat_steel, mat_cavity, mat_stainless],
        parent=parent,
        smooth=None,
    )

    # Dual-captive recoil-spring guide rod
    bm_gr = bmesh.new()
    _add_x_cylinder_to_bm(bm_gr, +0.096, +0.1725, 0.0, +0.0365, 0.00355, 0.00355, segs=24, mat_idx=2)
    for ic in range(14):
        cx0 = 0.099 + ic * 0.0051
        _add_x_cylinder_to_bm(bm_gr, cx0, cx0 + 0.0032, 0.0, +0.0365, 0.00405, 0.00405, segs=24, mat_idx=0)
    _add_x_cylinder_to_bm(bm_gr, +0.1722, +0.1750, 0.0, +0.0365, 0.00395, 0.00370, segs=28, mat_idx=0)
    _add_x_cylinder_to_bm(bm_gr, +0.1738, +0.17515, 0.0, +0.0365, 0.00265, 0.00265, segs=24, mat_idx=2)
    _add_x_cylinder_to_bm(bm_gr, +0.1730, +0.1756, 0.0, +0.0365, 0.00195, 0.00195, segs=24, mat_idx=1)
    _add_x_cylinder_to_bm(bm_gr, +0.1756, +0.1760, 0.0, +0.0365, 0.00195, 0.00150, segs=24, mat_idx=1)
    _add_x_cylinder_to_bm(bm_gr, +0.1759, +0.17605, 0.0, +0.0365, 0.00055, 0.00055, segs=16, mat_idx=2)

    guiderod_obj = _create_mesh_obj(
        "Glock19_GuideRod",
        bm_gr,
        col,
        [mat_steel, mat_stainless, mat_cavity],
        parent=parent,
        smooth=True,
    )

    # Chambered 9x19mm brass cartridge visible during press-check (`f=18..36`) and opening breech!
    bm_ch = bmesh.new()
    _add_x_cylinder_to_bm(bm_ch, +0.0625, +0.0642, -0.0008, +0.0505, 0.00496, 0.00496, segs=24, mat_idx=0)
    _add_x_cylinder_to_bm(bm_ch, +0.0642, +0.0660, -0.0008, +0.0505, 0.00415, 0.00415, segs=24, mat_idx=0)
    _add_x_cylinder_to_bm(bm_ch, +0.0660, +0.0860, -0.0008, +0.0505, 0.00496, 0.00485, segs=24, mat_idx=0)
    chamber_brass = _create_mesh_obj(
        "Glock19_ChamberBrass",
        bm_ch,
        col,
        [mat_brass],
        parent=parent,
        smooth=True,
    )

    return barrel_obj, guiderod_obj, chamber_brass


def _build_muzzle_flash_and_smoke(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
    glock_root: bpy.types.Object | None = None,
) -> dict[str, Any]:
    """
    UPGRADED Mast Explosive Gunshot FX anchored to `EV["gun_fire"] = 68`:
      1. 3-Layer Volumetric Muzzle Fireball (`muzzle_flame`, `f=68..75`):
         - Layer 1A: Bright white-hot inner plasma core (`MuzzleFlash_Core`)
         - Layer 1B: Sculpted jagged star-petal flame tongues (`MuzzleFlash_StarPetals`)
         - Layer 1C: Forward supersonic gas jet cone (`MuzzleFlash_GasJetCone`)
      2. Glowing Muzzle Shockwave Ring (`MuzzleFlash_ShockwaveRing`, `f=68..84`):
         - Expanding translucent incandescent blast torus erupting from the barrel crown.
      3. 36 Hot Directional Powder Sparks (`MuzzleFlash_Spark_00..35`, `spark_amber`, `f=68..115`):
         - High-speed forward & radial ballistic streak arcs with drag and staggered burnout.
      4. Expanding Barrel & Ejection-Port Smoke Plume (`MuzzleFlash_Smoke_00..05`, `smoke_volume`, `f=69..270`):
         - 4 layered billowing barrel-crown clouds + 2 wispy ejection-port plumes.
    """
    mat_flame = _mat(
        mats,
        "muzzle_flame",
        rgba=(1.0, 0.65, 0.15, 1.0),
        roughness=0.2,
        emission_rgba=(1.0, 0.58, 0.10, 1.0),
        emission_strength=18.0,
        shadow_bypass=True,
    )
    mat_spark = _mat(
        mats,
        "spark_amber",
        rgba=(1.0, 0.78, 0.25, 1.0),
        roughness=0.1,
        emission_rgba=(1.0, 0.68, 0.16, 1.0),
        emission_strength=24.0,
        shadow_bypass=True,
    )
    mat_smoke = _mat(
        mats,
        "smoke_volume",
        rgba=(0.76, 0.78, 0.80, 1.0),
        roughness=0.95,
        shadow_bypass=True,
    )
    mat_shock = _make_muzzle_shockwave_mat()

    f_fire = C.EV["gun_fire"]       # 68
    f_eject = C.EV["casing_eject"]  # 72
    fx_root = _create_empty("Glock19_MuzzleFX_Root", col, location=C.MUZZLE_WORLD, size=0.04)

    flame_parent = glock_root if glock_root is not None else fx_root
    flame_loc = (
        (
            C.MUZZLE_WORLD[0] - C.GUN_GRIP_WORLD[0],
            C.MUZZLE_WORLD[1] - C.GUN_GRIP_WORLD[1],
            C.MUZZLE_WORLD[2] - C.GUN_GRIP_WORLD[2],
        )
        if glock_root is not None
        else (0.0, 0.0, 0.0)
    )

    def _add_jagged_flame_tube(
        bm_target: bmesh.types.BMesh,
        origin: Vector,
        axis_dir: Vector,
        length: float,
        axial_profile: list[tuple[float, float, float]],
        r_scale_u: float = 1.0,
        r_scale_v: float = 1.0,
        lobes_a: int = 7,
        lobes_b: int = 11,
        segs: int = 28,
        phase: float = 0.0,
        tip_jag: float = 0.16,
        swirl_rad: float = 0.28,
        fwd_sweep_x: float = 0.0,
        min_x_clamp: float = 0.0040,
    ) -> None:
        ax = axis_dir.normalized()
        if abs(ax.x) < 0.92:
            u_vec = ax.cross(Vector((1.0, 0.0, 0.0))).normalized()
            v_vec = ax.cross(u_vec).normalized()
        else:
            u_vec = ax.cross(Vector((0.0, 0.0, 1.0))).normalized()
            v_vec = ax.cross(u_vec).normalized()

        rings: list[list[bmesh.types.BMVert]] = []
        for s, rad, f_amp in axial_profile:
            s_pos = max(0.0, s)
            ring: list[bmesh.types.BMVert] = []
            sweep_vec = Vector((fwd_sweep_x * (s_pos * s_pos), 0.0, 0.0))
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                ang_s = ang + swirl_rad * s_pos
                tongue = (
                    0.50 * math.cos(lobes_a * ang_s + phase)
                    + 0.32 * math.sin(lobes_b * ang_s - 1.3 * phase + 0.7)
                    + 0.18 * math.cos(max(3, lobes_a - 2) * ang_s + 1.9 + 0.5 * phase)
                )
                ripple = 1.0 + 0.08 * math.sin(s_pos * 10.5 + 3.0 * ang + phase)
                rr = max(0.00030, rad * (1.0 + f_amp * tongue) * ripple)
                d_eff = length * s_pos * (1.0 + tip_jag * (s_pos ** 1.25) * tongue)
                pt = (
                    origin
                    + ax * d_eff
                    + sweep_vec
                    + u_vec * (math.cos(ang) * rr * r_scale_u)
                    + v_vec * (math.sin(ang) * rr * r_scale_v)
                )
                if pt.x < min_x_clamp:
                    pt.x = min_x_clamp
                ring.append(bm_target.verts.new(pt))
            rings.append(ring)

        for k in range(len(rings) - 1):
            ra, rb = rings[k], rings[k + 1]
            for i in range(segs):
                ni = (i + 1) % segs
                f = bm_target.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
                f.material_index = 0
                f.smooth = True

    # ── Layer 1A: Bright White-Hot Inner Core (`muzzle_flame`, double-nested additive plasma bulb) ──
    bm_core = bmesh.new()
    core_outer_prof = [
        (0.00, 0.0036, 0.06),
        (0.14, 0.0095, 0.12),
        (0.34, 0.0155, 0.18),
        (0.58, 0.0148, 0.22),
        (0.78, 0.0102, 0.24),
        (0.92, 0.0046, 0.18),
        (1.00, 0.0005, 0.08),
    ]
    core_inner_prof = [
        (0.00, 0.0026, 0.04),
        (0.20, 0.0072, 0.08),
        (0.48, 0.0108, 0.12),
        (0.76, 0.0078, 0.14),
        (0.94, 0.0028, 0.10),
        (1.00, 0.0004, 0.05),
    ]
    _add_jagged_flame_tube(
        bm_core,
        origin=Vector((0.0035, 0.0, 0.0)),
        axis_dir=Vector((1.0, 0.0, 0.0)),
        length=0.056,
        axial_profile=core_outer_prof,
        lobes_a=6,
        lobes_b=10,
        segs=28,
        phase=0.15,
        tip_jag=0.10,
        swirl_rad=0.18,
        min_x_clamp=0.0030,
    )
    _add_jagged_flame_tube(
        bm_core,
        origin=Vector((0.0040, 0.0, 0.0)),
        axis_dir=Vector((1.0, 0.0, 0.0)),
        length=0.040,
        axial_profile=core_inner_prof,
        lobes_a=5,
        lobes_b=8,
        segs=22,
        phase=1.20,
        tip_jag=0.08,
        swirl_rad=0.12,
        min_x_clamp=0.0032,
    )
    core_obj = _create_mesh_obj(
        "MuzzleFlash_Core",
        bm_core,
        col,
        [mat_flame],
        parent=flame_parent,
        location=flame_loc,
        smooth=True,
        visible_shadow=False,
    )

    # ── Layer 1B: Sculpted Jagged Star-Petal Flame Tongues (`muzzle_flame`) ──
    bm_petals = bmesh.new()
    petal_profile = [
        (0.00, 0.0026, 0.08),
        (0.12, 0.0062, 0.22),
        (0.28, 0.0092, 0.38),
        (0.48, 0.0086, 0.48),
        (0.68, 0.0060, 0.56),
        (0.84, 0.0032, 0.54),
        (0.95, 0.0014, 0.38),
        (1.00, 0.00035, 0.18),
    ]
    petal_specs = [
        (0.00, +1.00, 0.42, 0.105, 0.25),
        (0.00, -1.00, 0.40, 0.098, 1.80),
        (+1.00, 0.00, 0.44, 0.108, 3.20),
        (-1.00, 0.00, 0.40, 0.094, 4.75),
        (+0.707, +0.707, 0.56, 0.082, 0.95),
        (-0.707, +0.707, 0.52, 0.078, 2.45),
        (+0.707, -0.707, 0.54, 0.080, 3.90),
        (-0.707, -0.707, 0.50, 0.074, 5.40),
    ]
    for dy, dz, fwd_x, p_len, p_phase in petal_specs:
        _add_jagged_flame_tube(
            bm_petals,
            origin=Vector((0.009, dy * 0.0044, dz * 0.0044)),
            axis_dir=Vector((fwd_x, dy, dz)),
            length=p_len,
            axial_profile=petal_profile,
            r_scale_u=1.08,
            r_scale_v=0.56,
            lobes_a=5,
            lobes_b=9,
            segs=16,
            phase=p_phase,
            tip_jag=0.20,
            swirl_rad=0.16,
            fwd_sweep_x=0.012,
            min_x_clamp=0.0042,
        )

    lick_profile = [
        (0.00, 0.0005, 0.10),
        (0.18, 0.0032, 0.26),
        (0.42, 0.0048, 0.40),
        (0.68, 0.0036, 0.46),
        (0.88, 0.0016, 0.38),
        (1.00, 0.00035, 0.15),
    ]
    for k in range(6):
        ang_k = 0.25 + k * (2.0 * math.pi / 6.0)
        x0_l = 0.036 + 0.007 * (k % 3)
        r0_l = 0.0125 + 0.0028 * (k % 2)
        tilt = 0.20 + 0.06 * (k % 3)
        l_len = 0.072 + 0.012 * ((k * 2 + 1) % 3)
        _add_jagged_flame_tube(
            bm_petals,
            origin=Vector((x0_l, math.cos(ang_k) * r0_l, math.sin(ang_k) * r0_l)),
            axis_dir=Vector((1.0, math.cos(ang_k) * tilt, math.sin(ang_k) * tilt)),
            length=l_len,
            axial_profile=lick_profile,
            lobes_a=5,
            lobes_b=7,
            segs=14,
            phase=1.25 * k,
            tip_jag=0.16,
            swirl_rad=0.24,
            min_x_clamp=0.0055,
        )

    petals_obj = _create_mesh_obj(
        "MuzzleFlash_StarPetals",
        bm_petals,
        col,
        [mat_flame],
        parent=flame_parent,
        location=flame_loc,
        smooth=True,
        visible_shadow=False,
    )
    subsurf_p = petals_obj.modifiers.new(name="MuzzlePetals_Subsurf", type="SUBSURF")
    subsurf_p.levels = 1
    subsurf_p.render_levels = 2
    if hasattr(subsurf_p, "boundary_smooth"):
        subsurf_p.boundary_smooth = "ALL"

    # ── Layer 1C: Forward Supersonic Gas Jet Cone (`muzzle_flame`) ──
    bm_jet = bmesh.new()
    jet_profile = [
        (0.00, 0.0044, 0.05),
        (0.08, 0.0092, 0.14),
        (0.18, 0.0156, 0.28),
        (0.32, 0.0202, 0.40),
        (0.48, 0.0188, 0.48),
        (0.64, 0.0142, 0.56),
        (0.78, 0.0090, 0.60),
        (0.90, 0.0042, 0.52),
        (0.97, 0.0015, 0.36),
        (1.00, 0.0004, 0.16),
    ]
    _add_jagged_flame_tube(
        bm_jet,
        origin=Vector((0.005, 0.0, 0.0)),
        axis_dir=Vector((1.0, 0.0, 0.0)),
        length=0.168,
        axial_profile=jet_profile,
        lobes_a=7,
        lobes_b=13,
        segs=36,
        phase=0.45,
        tip_jag=0.18,
        swirl_rad=0.36,
        min_x_clamp=0.0045,
    )
    jet_obj = _create_mesh_obj(
        "MuzzleFlash_GasJetCone",
        bm_jet,
        col,
        [mat_flame],
        parent=flame_parent,
        location=flame_loc,
        smooth=True,
        visible_shadow=False,
    )
    subsurf_j = jet_obj.modifiers.new(name="MuzzleJet_Subsurf", type="SUBSURF")
    subsurf_j.levels = 1
    subsurf_j.render_levels = 2
    if hasattr(subsurf_j, "boundary_smooth"):
        subsurf_j.boundary_smooth = "ALL"

    # Explosive 3-layer fireball expansion across `f=68..75`!
    core_scales = {
        f_fire + 0: (0.95, 0.90, 0.90),
        f_fire + 1: (1.35, 1.28, 1.28),
        f_fire + 2: (1.24, 1.18, 1.18),
        f_fire + 3: (0.94, 0.88, 0.88),
        f_fire + 4: (0.64, 0.58, 0.58),
        f_fire + 5: (0.38, 0.34, 0.34),
        f_fire + 6: (0.18, 0.16, 0.16),
        f_fire + 7: (0.06, 0.05, 0.05),
    }
    petal_scales = {
        f_fire + 0: (0.68, 0.72, 0.72),
        f_fire + 1: (1.10, 1.18, 1.18),
        f_fire + 2: (1.18, 1.24, 1.24),
        f_fire + 3: (0.98, 1.02, 1.02),
        f_fire + 4: (0.72, 0.74, 0.74),
        f_fire + 5: (0.46, 0.46, 0.46),
        f_fire + 6: (0.24, 0.22, 0.22),
        f_fire + 7: (0.10, 0.08, 0.08),
    }
    jet_scales = {
        f_fire + 0: (0.58, 0.64, 0.64),
        f_fire + 1: (1.02, 0.96, 0.96),
        f_fire + 2: (1.28, 1.06, 1.06),
        f_fire + 3: (1.18, 0.92, 0.92),
        f_fire + 4: (0.90, 0.68, 0.68),
        f_fire + 5: (0.62, 0.44, 0.44),
        f_fire + 6: (0.34, 0.24, 0.24),
        f_fire + 7: (0.14, 0.10, 0.10),
    }
    for fr in range(f_fire, f_fire + 8):
        dt_f = fr - f_fire
        core_obj.scale = core_scales[fr]
        core_obj.rotation_euler = (0.35 + 0.22 * dt_f, 0.0, 0.0)
        core_obj.keyframe_insert(data_path="scale", frame=fr)
        core_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

        petals_obj.scale = petal_scales[fr]
        petals_obj.rotation_euler = (0.42 + 0.18 * dt_f, 0.0, 0.0)
        petals_obj.keyframe_insert(data_path="scale", frame=fr)
        petals_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

        jet_obj.scale = jet_scales[fr]
        jet_obj.rotation_euler = (-0.25 - 0.20 * dt_f, 0.0, 0.0)
        jet_obj.keyframe_insert(data_path="scale", frame=fr)
        jet_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

    _set_visibility_windows(core_obj, [(f_fire, f_fire + 7)], total_frames=total_frames)
    _set_visibility_windows(petals_obj, [(f_fire, f_fire + 7)], total_frames=total_frames)
    _set_visibility_windows(jet_obj, [(f_fire, f_fire + 7)], total_frames=total_frames)

    # ── 2. Glowing Muzzle Shockwave Ring (`f=68..84`) ──
    shock_ring = _create_wavy_vortex_ring(
        "MuzzleFlash_ShockwaveRing",
        col,
        mat_shock,
        major_r=0.036,
        minor_r=0.0046,
        wave_amp_r=0.0024,
        wave_amp_x=0.0018,
        wave_freq=7,
        phase=0.4,
        major_segs=64,
        minor_segs=16,
        parent=fx_root,
        location=(0.008, 0.0, 0.0),
    )
    f_shock_end = f_fire + 16  # 84
    for fr in range(f_fire, f_shock_end + 1):
        u = C.clamp((fr - f_fire) / float(f_shock_end - f_fire))
        u_exp = 1.0 - (max(0.0, 1.0 - u) ** 1.9)
        sc_rad = 0.24 + 3.45 * u_exp
        sc_x = max(0.14, 0.78 * (1.0 - 0.80 * u))
        shock_ring.location = (0.008 + 0.118 * u_exp, 0.0, 0.0)
        shock_ring.scale = (sc_x, sc_rad, sc_rad)
        shock_ring.rotation_euler = (0.14 * (fr - f_fire), 0.0, 0.0)
        shock_ring.keyframe_insert(data_path="location", frame=fr)
        shock_ring.keyframe_insert(data_path="scale", frame=fr)
        shock_ring.keyframe_insert(data_path="rotation_euler", frame=fr)
    _set_visibility_windows(shock_ring, [(f_fire, f_shock_end)], total_frames=total_frames)

    # ── 3. 36 Hot Directional Powder Sparks (`spark_amber`, `f=68..115`) ──
    f_sparks_max = f_fire + 47  # 115
    sparks_list: list[bpy.types.Object] = []
    for i in range(36):
        u1 = ((i * 29 + 7) % 36) / 35.0
        u2 = ((i * 17 + 11) % 36) / 35.0
        u3 = ((i * 13 + 3) % 36) / 35.0
        phi = i * 2.3999632 + 0.18 * math.sin(i * 1.9)

        # Forward-biased high-speed powder jet cone + radial muzzle blast scatter
        fwd_dist = 0.18 + 0.68 * u1
        rad_dist = 0.045 + 0.235 * (max(0.0, u2) ** 0.85)
        vy = math.cos(phi) * rad_dist
        vz = math.sin(phi) * rad_dist + 0.024 * u3
        dir_v = Vector((fwd_dist, vy, vz)).normalized()

        streak_len = 0.015 + 0.024 * u3
        r_sp = 0.00068 + 0.00048 * (i % 3) * 0.5

        bm_sp = bmesh.new()
        res = bmesh.ops.create_cone(
            bm_sp,
            cap_ends=True,
            cap_tris=False,
            segments=6,
            radius1=r_sp * 0.16,
            radius2=r_sp,
            depth=streak_len,
        )
        rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(dir_v).to_matrix().to_4x4()
        bmesh.ops.transform(bm_sp, matrix=rot_q, verts=res["verts"])
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = 0

        sp_obj = _create_mesh_obj(
            f"MuzzleFlash_Spark_{i:02d}",
            bm_sp,
            col,
            [mat_spark],
            parent=fx_root,
            smooth=True,
            visible_shadow=False,
        )

        # Staggered spark lifetime: fast burnout `f=88..115`
        life_frames = int(round(20 + 27 * ((i * 11 + 5) % 36) / 35.0))
        f_sp_end = min(f_sparks_max, f_fire + life_frames)
        sp_frames = sorted(
            set(
                list(range(f_fire, min(f_sp_end, f_fire + 10), 2))
                + list(range(f_fire + 10, f_sp_end + 1, 4))
                + [f_fire, f_sp_end]
            )
        )
        for fr in sp_frames:
            u = C.clamp((fr - f_fire) / float(max(1, f_sp_end - f_fire)))
            e = 1.0 - (max(0.0, 1.0 - u) ** 2.15)
            lx = 0.008 + fwd_dist * e
            ly = vy * e
            lz = vz * e - 0.042 * (u * u)
            # Crisp bright launch streak tapering down cleanly as ember cools
            sc_s = (0.45 + 0.95 * math.sin(min(1.0, u * 2.6) * math.pi * 0.5)) * max(0.08, 1.0 - 0.90 * (u ** 1.7))
            sp_obj.location = (lx, ly, lz)
            sp_obj.scale = (sc_s, sc_s, sc_s)
            sp_obj.keyframe_insert(data_path="location", frame=fr)
            sp_obj.keyframe_insert(data_path="scale", frame=fr)

        _set_visibility_windows(sp_obj, [(f_fire, f_sp_end)], total_frames=total_frames)
        sparks_list.append(sp_obj)

    # ── 4. Expanding Layered Barrel & Ejection-Port Smoke Plume (`smoke_volume`, `f=69..270`) ──
    def _build_smoke_puff(
        name: str,
        radius: float,
        seed: int,
        parent_obj: bpy.types.Object,
    ) -> bpy.types.Object:
        bm_sm = bmesh.new()
        res = bmesh.ops.create_icosphere(bm_sm, subdivisions=3, radius=radius)
        ph = float(seed) * 1.37
        for v in res["verts"]:
            p = v.co
            disp = (
                1.0
                + 0.22 * math.sin(p.x * 48.0 + p.y * 36.0 + ph)
                + 0.16 * math.cos(p.z * 58.0 - p.x * 42.0 - ph * 0.7)
                + 0.10 * math.sin(p.y * 72.0 + p.z * 46.0 + ph * 1.4)
            )
            v.co = Vector((p.x * 1.25 * disp, p.y * disp, p.z * disp))
        for f in bm_sm.faces:
            f.material_index = 0
            f.smooth = True
        return _create_mesh_obj(
            name,
            bm_sm,
            col,
            [mat_smoke],
            parent=parent_obj,
            smooth=True,
            visible_shadow=False,
        )

    smoke_objs: list[bpy.types.Object] = []
    # 4 staggered barrel-crown billowing smoke puffs (`f=69..270`)
    muzzle_puff_specs = [
        # (spawn_f, end_f, base_r, loc_start, loc_end, sc_start, sc_end, rot_rate)
        (f_fire + 1, 270, 0.044, (0.022,  0.000,  0.004), (0.265,  0.032,  0.115), 0.32, 2.35, (0.18, 0.12, 0.14)),
        (f_fire + 3, 270, 0.048, (0.034,  0.008,  0.010), (0.310,  0.055,  0.165), 0.28, 2.65, (-0.15, 0.16, 0.11)),
        (f_fire + 6, 270, 0.042, (0.018, -0.006,  0.008), (0.175, -0.022,  0.145), 0.26, 2.15, (0.14, -0.14, 0.18)),
        (f_fire + 10, 270, 0.036, (0.012,  0.004,  0.012), (0.095,  0.018,  0.130), 0.22, 1.85, (-0.12, 0.10, -0.15)),
    ]
    for idx, (fs, fe, rad, l0, l1, s0, s1, rr) in enumerate(muzzle_puff_specs):
        sm_obj = _build_smoke_puff(f"MuzzleFlash_Smoke_{idx:02d}", rad, idx + 1, fx_root)
        sm_frames = sorted(
            set(
                list(range(fs, min(fe, fs + 20), 4))
                + list(range(fs + 20, fe + 1, 12))
                + [fs, fe]
            )
        )
        for fr in sm_frames:
            u = C.clamp((fr - fs) / float(max(1, fe - fs)))
            # Rapid initial muzzle blast expansion transitioning into gentle slow-mo drift
            e_pos = 1.0 - (max(0.0, 1.0 - u) ** 1.65)
            e_sc = 1.0 - (max(0.0, 1.0 - u) ** 1.45)
            sc = C.lerp(s0, s1, e_sc)
            sm_obj.location = (
                C.lerp(l0[0], l1[0], e_pos),
                C.lerp(l0[1], l1[1], e_pos),
                C.lerp(l0[2], l1[2], e_pos),
            )
            sm_obj.scale = (sc * 1.15, sc, sc)
            sm_obj.rotation_euler = (rr[0] * u * 2.4, rr[1] * u * 2.4, rr[2] * u * 2.4)
            sm_obj.keyframe_insert(data_path="location", frame=fr)
            sm_obj.keyframe_insert(data_path="scale", frame=fr)
            sm_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        _set_visibility_windows(sm_obj, [(fs, fe)], total_frames=total_frames)
        smoke_objs.append(sm_obj)

    # 2 wispy ejection-port smoke puffs rising from `C.EJECTION_PORT_WORLD` (`f=72..245`)
    ep_rel = C.v_sub(C.EJECTION_PORT_WORLD, C.MUZZLE_WORLD)
    port_puff_specs = [
        (f_eject,     245, 0.028, (ep_rel[0], ep_rel[1] - 0.004, ep_rel[2] + 0.006), (ep_rel[0] - 0.025, ep_rel[1] - 0.055, ep_rel[2] + 0.135), 0.24, 1.90),
        (f_eject + 5, 255, 0.024, (ep_rel[0], ep_rel[1] - 0.002, ep_rel[2] + 0.008), (ep_rel[0] + 0.012, ep_rel[1] - 0.035, ep_rel[2] + 0.115), 0.20, 1.65),
    ]
    for p_i, (fs, fe, rad, l0, l1, s0, s1) in enumerate(port_puff_specs):
        sm_obj = _build_smoke_puff(f"MuzzleFlash_Smoke_{4 + p_i:02d}", rad, 10 + p_i, fx_root)
        sm_frames = sorted(
            set(
                list(range(fs, min(fe, fs + 18), 4))
                + list(range(fs + 18, fe + 1, 14))
                + [fs, fe]
            )
        )
        for fr in sm_frames:
            u = C.clamp((fr - fs) / float(max(1, fe - fs)))
            e = 1.0 - (max(0.0, 1.0 - u) ** 1.55)
            sc = C.lerp(s0, s1, e)
            sm_obj.location = (
                C.lerp(l0[0], l1[0], e),
                C.lerp(l0[1], l1[1], e),
                C.lerp(l0[2], l1[2], e),
            )
            sm_obj.scale = (sc, sc, sc * 1.15)
            sm_obj.rotation_euler = (0.35 * u, -0.28 * u, 0.42 * u)
            sm_obj.keyframe_insert(data_path="location", frame=fr)
            sm_obj.keyframe_insert(data_path="scale", frame=fr)
            sm_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        _set_visibility_windows(sm_obj, [(fs, fe)], total_frames=total_frames)
        smoke_objs.append(sm_obj)

    _set_visibility_windows(fx_root, [(f_fire, 270)], total_frames=total_frames)

    return {
        "glock_muzzle_fx_root": fx_root,
        "glock_muzzle_core": core_obj,
        "glock_muzzle_petals": petals_obj,
        "glock_muzzle_jet": jet_obj,
        "glock_muzzle_shockwave": shock_ring,
        "glock_muzzle_sparks": sparks_list,
        "glock_muzzle_smoke": smoke_objs,
    }


def _build_ejecting_brass_casing(
    col: bpy.types.Collection,
    mat_brass: bpy.types.Material,
    total_frames: int,
) -> bpy.types.Object:
    """
    Unparented World-Space hollow 9x19mm golden brass shell casing with extractor groove & primer pocket.
    Launches from `C.EJECTION_PORT_WORLD` at `EV["casing_eject"] = 72` up-and-toward the `-Y` camera
    in dramatic slow-mo bokeh (`f=72..240`) with crisp multi-axis tumbling spin!
    """
    bm = bmesh.new()
    sc = 1.18
    L = 0.01915 * sc
    r_mouth = 0.00482 * sc
    r_base = 0.00496 * sc
    r_groove = 0.00415 * sc
    wall = 0.00055 * sc
    profile = [
        (-0.5 * L + 0.0005 * sc, 0.0002),
        (-0.5 * L + 0.0002 * sc, 0.0022 * sc),
        (-0.5 * L, 0.0024 * sc),
        (-0.5 * L, r_base - 0.0003 * sc),
        (-0.5 * L + 0.0003 * sc, r_base),
        (-0.5 * L + 0.0014 * sc, r_base),
        (-0.5 * L + 0.0017 * sc, r_groove),
        (-0.5 * L + 0.0029 * sc, r_groove),
        (-0.5 * L + 0.0034 * sc, r_base),
        (+0.5 * L, r_mouth),
        (+0.5 * L, r_mouth - wall),
        (-0.5 * L + 0.0040 * sc, r_mouth - wall),
        (-0.5 * L + 0.0038 * sc, 0.0002),
    ]
    segs = 32
    rings = []
    for x, r in profile:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            ring.append(bm.verts.new((x, r * math.cos(ang), r * math.sin(ang))))
        rings.append(ring)

    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = 0
            f.smooth = True

    casing = _create_mesh_obj(
        "BrassCasing_World",
        bm,
        col,
        [mat_brass],
        parent=None,
        location=C.EJECTION_PORT_WORLD,
        smooth=True,
    )

    f0 = C.EV["casing_eject"]  # 72
    f_end = 240
    x0, y0, z0 = C.EJECTION_PORT_WORLD
    # Slow-mo ejection arc up-and-toward camera (-Y) into soft f/1.95 bokeh without hitting camera (y=-0.94)
    vx, vy, vz = +0.055, -0.235, +0.255
    g_eff = 0.245

    sample_frames = sorted(set(list(range(f0, f_end + 1, 3)) + [f0, f_end]))
    for fr in sample_frames:
        t = (fr - f0) / float(C.FPS)
        x = x0 + vx * t
        y = y0 + vy * t
        z = max(C.RANGE_FLOOR_Z + 0.008, z0 + vz * t - 0.5 * g_eff * t * t)
        casing.location = (x, y, z)
        casing.rotation_euler = (7.4 * t + 0.25, 4.9 * t - 0.15, 3.6 * t + 0.40)
        casing.keyframe_insert(data_path="location", frame=fr)
        casing.keyframe_insert(data_path="rotation_euler", frame=fr)

    _set_visibility_windows(casing, [(f0, f_end)], total_frames=total_frames)
    return casing


def _build_glock19_hero(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    mat_poly = _mat(mats, "glock_polymer", rgba=(0.013, 0.015, 0.017, 1.0), metallic=0.0, roughness=0.44, coat=0.04)
    mat_stipple = mats.get("glock_polymer_stipple") or _fallback_glock_stipple()
    mat_steel = _mat(mats, "glock_ndlc_steel", rgba=(0.022, 0.025, 0.030, 1.0), metallic=0.96, roughness=0.22, coat=0.24)
    mat_stainless = mats.get("glock_stainless") or _mat(
        mats, "brushed_steel", rgba=(0.68, 0.70, 0.73, 1.0), metallic=1.0, roughness=0.20
    )
    mat_tritium = _mat(
        mats,
        "tritium_dot",
        rgba=(0.95, 0.96, 0.98, 1.0),
        roughness=0.16,
        emission_rgba=(0.95, 0.96, 0.98, 1.0),
        emission_strength=0.65,
    )
    mat_tritium_green = _mat(
        mats,
        "tritium_green",
        rgba=(0.12, 0.95, 0.32, 1.0),
        roughness=0.10,
        emission_rgba=(0.12, 0.95, 0.32, 1.0),
        emission_strength=5.5,
    )
    mat_brass = _mat(mats, "brass_casing", rgba=(0.86, 0.66, 0.28, 1.0), metallic=0.98, roughness=0.18)
    mat_cavity = _fallback_material("Glock19_InnerCavity", rgba=(0.004, 0.0045, 0.0055, 1.0), metallic=0.35, roughness=0.72)
    mat_etch = _fallback_material("Glock19_LaserEtch", rgba=(0.13, 0.14, 0.16, 1.0), metallic=0.88, roughness=0.36)

    glock_root = _create_empty("Glock19_Root", col, location=C.GUN_GRIP_WORLD, size=0.05)

    frame_obj, trig_obj, safe_obj = _build_glock_polymer_frame(
        col, glock_root, mat_poly, mat_stipple, mat_steel, mat_stainless, mat_cavity
    )
    slide_obj = _build_glock_slide_and_sights(
        col, glock_root, mat_steel, mat_tritium, mat_tritium_green, mat_stainless, mat_cavity, mat_etch
    )
    barrel_obj, guiderod_obj, chamber_brass = _build_glock_barrel_and_guiderod(
        col, glock_root, mat_steel, mat_stainless, mat_brass, mat_cavity
    )

    f_pc = C.EV["slide_press_check"]  # 20
    f_sq = C.EV["trigger_squeeze"]    # 46
    f_fire = C.EV["gun_fire"]         # 68

    # ── Animate Safe-Action Trigger & Pivoting Safety Blade via `C.glock_trigger_pull_at(f)` ──
    trig_frames = sorted(
        set(
            [1, f_sq - 2]
            + list(range(f_sq, f_fire + 20, 2))
            + [f_fire, f_fire + 18, 270, 810, 1861, total_frames]
        )
    )
    for fr in trig_frames:
        pull = C.glock_trigger_pull_at(fr)
        t_deg = 24.5 * pull
        # Central Safe-Action blade depresses flush in the first ~26% of trigger squeeze
        s_deg = 12.0 * C.clamp(pull * 3.8, 0.0, 1.0)
        trig_obj.rotation_euler = (0.0, math.radians(t_deg), 0.0)
        trig_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        safe_obj.rotation_euler = (0.0, math.radians(s_deg), 0.0)
        safe_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

    # ── Animate Slide Press-Check (`20..38`) & Recoil Blowback (`68..88`) via `C.glock_slide_travel_m_at(f)` ──
    slide_frames = sorted(
        set(
            [1, f_pc - 1]
            + list(range(f_pc, f_pc + 20))
            + [f_fire - 1]
            + list(range(f_fire, f_fire + 22))
            + [104, 270, 810, 1861, total_frames]
        )
    )
    for fr in slide_frames:
        travel = C.glock_slide_travel_m_at(fr)
        slide_obj.location = (-travel, 0.0, 0.0)
        slide_obj.keyframe_insert(data_path="location", frame=fr)

        # Authentic Browning short-recoil barrel tilt & rear cam drop while slide unlocks
        if travel > 1e-4 and fr >= f_fire:
            t_b = C.clamp(travel / 0.036)
            barrel_obj.location = (-0.004 * t_b, 0.0, 0.0)
            barrel_obj.rotation_euler = (0.0, -math.radians(2.3 * t_b), 0.0)
        elif travel > 0.003 and f_pc <= fr <= f_pc + 18:
            t_p = C.clamp(travel / 0.011)
            barrel_obj.location = (-0.0012 * t_p, 0.0, 0.0)
            barrel_obj.rotation_euler = (0.0, -math.radians(0.6 * t_p), 0.0)
        else:
            barrel_obj.location = (0.0, 0.0, 0.0)
            barrel_obj.rotation_euler = (0.0, 0.0, 0.0)
        barrel_obj.keyframe_insert(data_path="location", frame=fr)
        barrel_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

    # ── Animate Glock Recoil Pitch & Blowback (`C.glock_recoil_offset_at(f)`) ──
    recoil_frames = sorted(
        set([1, f_fire - 1] + list(range(f_fire, f_fire + 32)) + [108, 270, 810, 1861, total_frames])
    )
    gx0, gy0, gz0 = C.GUN_GRIP_WORLD
    for fr in recoil_frames:
        dx, dy, pitch_deg = C.glock_recoil_offset_at(fr)
        glock_root.location = (gx0 + dx, gy0 + dy, gz0)
        # Negative Ry rotates +X muzzle UPWARD (+Z)
        glock_root.rotation_euler = (0.0, -math.radians(pitch_deg), 0.0)
        glock_root.keyframe_insert(data_path="location", frame=fr)
        glock_root.keyframe_insert(data_path="rotation_euler", frame=fr)

    # Glock visible strictly in Beats 1–3 (`1..810`) & Beat 7 (`1861..2100`, exact `f=2100 == f=1` loop!)
    _set_hierarchy_visibility(glock_root, [(1, 810), (1861, total_frames)], total_frames=total_frames)
    # Chambered brass hides cleanly at EV["casing_eject"]=72, reappears in Beat 7 so f=2100 == f=1!
    _set_visibility_windows(
        chamber_brass,
        [(1, C.EV["casing_eject"] - 1), (1861, total_frames)],
        total_frames=total_frames,
    )

    fx_dict = _build_muzzle_flash_and_smoke(col, mats, total_frames=total_frames, glock_root=glock_root)
    brass_casing = _build_ejecting_brass_casing(col, mat_brass, total_frames=total_frames)

    out: dict[str, Any] = {
        "glock_root": glock_root,
        "glock_frame": frame_obj,
        "glock_slide": slide_obj,
        "glock_barrel": barrel_obj,
        "glock_guiderod": guiderod_obj,
        "glock_trigger": trig_obj,
        "glock_trigger_safety": safe_obj,
        "brass_casing": brass_casing,
    }
    out.update(fx_dict)
    return out


# ─────────────────────────────────────────────────────────────────────────────
# 2. Shared High-Detail `72x30` Rifled 9mm FMJ & Clamped Mushroom Math
# ─────────────────────────────────────────────────────────────────────────────

def _build_9mm_slug_bmesh(
    scale: float,
    radial_segs: int = 72,
    axial_rings: int = 30,
    include_lead_base: bool = True,
    tip_at_zero: bool = True,
) -> bmesh.types.BMesh:
    """
    Build a high-detail `72x30` gleaming copper-jacketed 9mm FMJ projectile pointing strictly
    along `+X` with 6 engraved polygonal helical rifling lands/grooves, machined crimp cannelure,
    and recessed silver-grey lead base.
    Material slots: 0=copper_jacket, 1=lead_core.
    """
    bm = bmesh.new()
    L = 0.0155 * scale
    r_max = 0.00451 * scale  # 9.02mm OD
    x_off = -L if tip_at_zero else -0.5 * L

    s_vals = [k / float(axial_rings) for k in range(axial_rings + 1)]
    rings: list[list[bmesh.types.BMVert]] = []

    if include_lead_base:
        lead_steps = [
            (0.012, 0.00025 * scale),
            (0.012, r_max * 0.48),
            (0.010, r_max * 0.80),
            (0.002, r_max * 0.84),
        ]
        for s_l, r_l in lead_steps:
            ring = []
            for i in range(radial_segs):
                ang = 2.0 * math.pi * i / radial_segs
                ring.append(bm.verts.new((x_off + s_l * L, r_l * math.cos(ang), r_l * math.sin(ang))))
            rings.append(ring)

    for s in s_vals:
        x = x_off + s * L
        if s < 0.04:
            r = r_max * (0.86 + 0.14 * (s / 0.04))
        elif s <= 0.48:
            r = r_max
            dc = abs(s - 0.22)
            if dc < 0.025:
                r -= 0.048 * r_max * math.cos((dc / 0.025) * math.pi * 0.5)
        else:
            u = C.clamp((s - 0.48) / 0.52, 0.0, 1.0)
            r = max(r_max * math.sqrt(max(0.0, 1.0 - u * u)), 0.00022 * scale)

        rifle_env = 0.0
        if 0.05 <= s <= 0.52:
            rifle_env = min(1.0, math.sin(C.clamp((s - 0.05) / 0.47) * math.pi) * 2.4)

        ring = []
        for i in range(radial_segs):
            ang = 2.0 * math.pi * i / radial_segs
            r_eff = r
            if rifle_env > 0.0:
                twist = ang + s * 0.95
                groove = math.tanh(2.8 * math.cos(6.0 * twist))
                r_eff -= (0.032 * r_max) * rifle_env * (0.5 - 0.5 * groove)
            ring.append(bm.verts.new((x, r_eff * math.cos(ang), r_eff * math.sin(ang))))
        rings.append(ring)

    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        m_idx = 1 if (include_lead_base and k < 3) else 0
        for i in range(radial_segs):
            ni = (i + 1) % radial_segs
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = m_idx
            f.smooth = True

    f_nose = bm.faces.new(rings[-1])
    f_nose.material_index = 0
    f_nose.smooth = True
    f_rear = bm.faces.new(list(reversed(rings[0])))
    f_rear.material_index = 1 if include_lead_base else 0
    f_rear.smooth = True
    return bm


def _compute_mushroom_co(
    x: float,
    y: float,
    z: float,
    L: float,
    r_base: float,
) -> tuple[float, float, float]:
    """
    Compute dramatic 6-petal curled copper mushroom pancake vertex coordinates for a `tip_at_zero=True`
    9mm slug (`x in [-L, 0.0]`). Strictly clamps ALL fractional power bases `>= 0.0` so ZERO `complex`
    float errors can ever occur!
    Shared identically by Stage 2's `"MushroomPancake"` Shape Key and Beat 7's plucked bullet!
    """
    s = C.clamp(1.0 + x / max(1e-6, L), 0.0, 1.0)
    r = math.hypot(y, z)
    theta = math.atan2(z, y)

    petal_wave = max(
        0.0,
        0.5 + 0.5 * math.cos(
            6.0 * theta + 0.34 * math.sin(2.0 * theta) + 0.16 * math.cos(3.0 * theta - 0.45)
        ),
    )
    asym = 1.0 + 0.09 * math.sin(2.0 * theta + 0.55) + 0.05 * math.cos(3.0 * theta - 0.75)

    # Compress axially to 0.40x length while anchoring front flattened anvil cleanly at local X = 0.0
    if s <= 0.70:
        x_new = x * 0.40
    else:
        u_nose = C.clamp((s - 0.70) / 0.30, 0.0, 1.0)
        x_new = (-0.30 * L * 0.40) * (max(0.0, 1.0 - u_nose) ** 1.65)
        petal_curl_back = -(0.145 * L) * (max(0.0, petal_wave) ** 1.45) * math.sin(u_nose * math.pi) * asym
        x_new += petal_curl_back

    # Radial mushrooming flare up to 1.85x radius with 6 dramatic curled copper jacket petals
    flare_env = C.smootherstep(C.clamp((s - 0.08) / 0.54, 0.0, 1.0))
    if r > 1e-4:
        rim_bell = max(0.0, math.sin(C.clamp((s - 0.12) / 0.86, 0.0, 1.0) * math.pi)) ** 0.72
        petal_mult = 1.0 + flare_env * rim_bell * (0.48 + 0.40 * (max(0.0, petal_wave) ** 1.15)) * (0.94 + 0.06 * asym)
        if s <= 0.56:
            r_new = r * petal_mult
        else:
            u_disk = C.clamp((s - 0.56) / 0.44, 0.0, 1.0)
            rim_r = r_base * (1.48 + 0.38 * (max(0.0, petal_wave) ** 1.15)) * (0.94 + 0.06 * asym)
            r_new = rim_r * (max(0.0, 1.0 - u_disk * 0.94) ** 0.76)
        r_new = min(r_new, 1.85 * r_base * (0.97 + 0.03 * asym))
        y_new = r_new * math.cos(theta)
        z_new = r_new * math.sin(theta)
    else:
        y_new, z_new = y, z

    return (float(x_new), float(y_new), float(z_new))


# ─────────────────────────────────────────────────────────────────────────────
# 3. EPIC 5-Second Slow-Mo Tracked Bullet (`Stage1_Bullet_Root`, `f=68..600`)
# ─────────────────────────────────────────────────────────────────────────────

def _build_stage1_bullet_and_trails(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Hero `72x30` gleaming rifled copper-jacketed FMJ bullet (`Stage1_Bullet_Root`, `f=68..600`)
    flying along `C.bullet_9mm_stage1_world_at(f)` with crisp rifled spin, surrounded by
    8 sculpted spiraling translucent cyan Mach/air-vortex shock rings (`vortex_cyan`) and a
    subtle trailing heated-air slipstream cone for the 5-second Beat 2 tracking shot (`f=271..570`)!
    """
    mat_copper = _mat(mats, "copper_jacket", rgba=(0.86, 0.42, 0.20, 1.0), metallic=1.0, roughness=0.18)
    mat_lead = _mat(mats, "lead_core", rgba=(0.24, 0.25, 0.27, 1.0), metallic=0.85, roughness=0.45)
    mat_vortex = _mat(
        mats,
        "vortex_cyan",
        rgba=(0.24, 0.88, 1.00, 1.0),
        roughness=0.15,
        emission_rgba=(0.24, 0.88, 1.00, 1.0),
        emission_strength=3.5,
        shadow_bypass=True,
    )

    f_start = C.EV["gun_fire"]      # 68
    f_hit = C.EV["vest_hit_9mm"]    # 600

    # Align bullet root cleanly along MUZZLE_WORLD -> OPERATOR_CHEST_WORLD trajectory vector
    flight_vec = C.v_sub(C.OPERATOR_CHEST_WORLD, C.MUZZLE_WORLD)
    pitch_rad = -math.atan2(flight_vec[2], max(1e-6, flight_vec[0]))

    b1_root = _create_empty("Stage1_Bullet_Root", col, location=C.MUZZLE_WORLD, size=0.04)
    b1_root.rotation_euler = (0.0, pitch_rad, 0.0)

    # High-detail `72x30` gleaming rifled copper-jacketed FMJ bullet (base 2.0x; scaled 0.49x at barrel exit -> 0.94x macro!)
    bm_slug = _build_9mm_slug_bmesh(
        scale=2.0,
        radial_segs=72,
        axial_rings=30,
        include_lead_base=True,
        tip_at_zero=True,
    )
    b1_bullet = _create_mesh_obj(
        "Stage1_Bullet9mm",
        bm_slug,
        col,
        [mat_copper, mat_lead],
        parent=b1_root,
        smooth=True,
    )

    # Subtle trailing open-ended ribbed heated-air Mach slipstream cone (`end_fill_type="NOTHING"`)
    wake_specs = [
        (+0.001, 0.0084, 0.05),
        (-0.028, 0.0145, 0.12),
        (-0.085, 0.0225, 0.16),
        (-0.172, 0.0315, 0.20),
        (-0.285, 0.0405, 0.23),
        (-0.420, 0.0495, 0.25),
    ]
    b1_slipstream = _create_open_mach_cone(
        "Stage1_Slipstream",
        col,
        mat_vortex,
        ring_specs=wake_specs,
        radial_segs=36,
        rib_count=8,
        parent=b1_root,
    )

    # 8 Sculpted Spiraling Translucent Cyan Mach / Air-Vortex Shock Rings (`vortex_cyan`)
    ring_specs = [
        # (dx,   maj_r, min_r,  war,    wax,    wf, ph)
        (-0.026, 0.015, 0.0019, 0.0018, 0.0022, 5, 0.0),
        (-0.064, 0.022, 0.0021, 0.0026, 0.0030, 6, 0.85),
        (-0.112, 0.030, 0.0024, 0.0036, 0.0038, 5, 1.75),
        (-0.168, 0.039, 0.0027, 0.0046, 0.0048, 7, 2.65),
        (-0.232, 0.049, 0.0030, 0.0058, 0.0058, 6, 3.55),
        (-0.302, 0.061, 0.0033, 0.0072, 0.0070, 8, 4.45),
        (-0.378, 0.074, 0.0036, 0.0086, 0.0082, 6, 5.35),
        (-0.458, 0.088, 0.0040, 0.0102, 0.0096, 7, 6.15),
    ]
    b1_rings: list[bpy.types.Object] = []
    muzzle_x = C.MUZZLE_WORLD[0]
    for idx, (dx, maj_r, min_r, war, wax, wf, ph) in enumerate(ring_specs):
        r_obj = _create_wavy_vortex_ring(
            f"Stage1_VortexRing_{idx:02d}",
            col,
            mat_vortex,
            major_r=maj_r,
            minor_r=min_r,
            wave_amp_r=war,
            wave_amp_x=wax,
            wave_freq=wf,
            phase=ph,
            major_segs=56,
            minor_segs=14,
            parent=b1_root,
            location=(dx, 0.0, 0.0),
        )
        # Only reveal each vortex ring once its world X clears the Glock muzzle crown!
        ring_appear = f_hit
        for fr in range(f_start, f_hit + 1):
            bx = C.bullet_9mm_stage1_world_at(fr)[0]
            if bx + dx >= muzzle_x + 0.012:
                ring_appear = fr
                break
        spin_dir = (0.16 + 0.018 * (idx % 3)) * (1.0 if idx % 2 == 0 else -1.0)
        r_frames = sorted(set(list(range(ring_appear, f_hit + 1, 8)) + [ring_appear, f_hit]))
        for fr in r_frames:
            dt_r = fr - ring_appear
            pulse = 1.0 + 0.055 * math.sin(0.11 * dt_r + idx * 0.9)
            r_obj.scale = (1.0, pulse, pulse)
            r_obj.rotation_euler = (spin_dir * dt_r, 0.0, 0.0)
            r_obj.keyframe_insert(data_path="scale", frame=fr)
            r_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        _set_visibility_windows(r_obj, [(ring_appear, f_hit)], total_frames=total_frames)
        b1_rings.append(r_obj)

    sample_frames = sorted(
        set(
            list(range(f_start, f_start + 24, 2))
            + list(range(f_start + 24, 270, 5))
            + [270, 271]
            + list(range(271, 570, 5))
            + [570, 571]
            + list(range(571, f_hit + 1, 2))
            + [f_hit]
        )
    )
    for fr in sample_frames:
        pos = C.bullet_9mm_stage1_world_at(fr)
        b1_root.location = pos
        b1_root.keyframe_insert(data_path="location", frame=fr)

        # Exact 1:1 9mm bore fit while clearing the barrel (`f=68..74`), smoothly blooming to 1.88x hero macro!
        if fr <= f_start + 6:
            b_sc = 0.49
        elif fr <= f_start + 56:
            b_sc = C.lerp(0.49, 0.94, C.smootherstep((fr - (f_start + 6)) / 50.0))
        else:
            b_sc = 0.94
        b1_bullet.scale = (b_sc, b_sc, b_sc)
        b1_bullet.rotation_euler = (0.82 * (fr - f_start), 0.0, 0.0)
        b1_bullet.keyframe_insert(data_path="scale", frame=fr)
        b1_bullet.keyframe_insert(data_path="rotation_euler", frame=fr)

        dist_from_muzzle = max(0.012, pos[0] - muzzle_x)
        sx = C.clamp(dist_from_muzzle / 0.420, 0.04, 1.0)
        b1_slipstream.scale = (sx, 0.50 + 0.50 * sx, 0.50 + 0.50 * sx)
        b1_slipstream.rotation_euler = (-0.20 * (fr - f_start), 0.0, 0.0)
        b1_slipstream.keyframe_insert(data_path="scale", frame=fr)
        b1_slipstream.keyframe_insert(data_path="rotation_euler", frame=fr)

    _set_action_interp(b1_root, ("location",), interp="LINEAR")
    _set_visibility_windows(b1_root, [(f_start, f_hit)], total_frames=total_frames)
    _set_visibility_windows(b1_bullet, [(f_start, f_hit)], total_frames=total_frames)
    _set_visibility_windows(b1_slipstream, [(f_start + 2, f_hit)], total_frames=total_frames)

    return {
        "stage1_bullet_root": b1_root,
        "stage1_bullet": b1_bullet,
        "stage1_slipstream": b1_slipstream,
        "stage1_vortex_rings": b1_rings,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4. Stage 2 Continuous Layer-Tracking Mushrooming Bullet (`f=811..1860`)
# ─────────────────────────────────────────────────────────────────────────────

def _build_micro_fleck_bmesh(seed_idx: int, is_spark: bool = False) -> bmesh.types.BMesh:
    """Build a crisp tiny jagged Cordura/TPU shred flake or elongated micro-spark fleck."""
    bm = bmesh.new()
    h1 = math.sin(seed_idx * 12.9898 + 1.7) * 43758.5453
    r1 = h1 - math.floor(h1)
    h2 = math.sin(seed_idx * 78.233 + 3.1) * 43758.5453
    r2 = h2 - math.floor(h2)
    h3 = math.sin(seed_idx * 39.425 + 6.4) * 43758.5453
    r3 = h3 - math.floor(h3)

    if is_spark:
        r_sp = 0.00055 + 0.00045 * r1
        l_sp = 0.0065 + 0.0090 * r2
        res = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=6,
            radius1=r_sp * 0.2,
            radius2=r_sp,
            depth=l_sp,
        )
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=res["verts"])
        for f in bm.faces:
            f.material_index = 0
            f.smooth = True
        return bm

    # Jagged torn fabric / membrane micro-shred (~2.5..6.0 mm wide, ~0.7..1.4 mm thick)
    rad_a = 0.0022 + 0.0036 * r1
    rad_b = 0.0014 + 0.0024 * r2
    thk = 0.00055 + 0.00070 * r3
    n_pts = 5
    vf: list[bmesh.types.BMVert] = []
    vb: list[bmesh.types.BMVert] = []
    for k in range(n_pts):
        ang = 2.0 * math.pi * k / n_pts + 0.40 * math.sin(seed_idx * 2.9 + k * 1.7)
        jag = 0.55 + 0.65 * abs(math.sin(seed_idx * 4.3 + k * 2.1))
        yy = math.cos(ang) * rad_a * jag
        zz = math.sin(ang) * rad_b * jag
        vf.append(bm.verts.new((+0.5 * thk, yy, zz)))
        vb.append(bm.verts.new((-0.5 * thk, yy * 0.80, zz * 0.82)))
    bm.faces.new(vf).material_index = 0
    bm.faces.new(list(reversed(vb))).material_index = 0
    for k in range(n_pts):
        kn = (k + 1) % n_pts
        bm.faces.new((vf[k], vb[k], vb[kn], vf[kn])).material_index = 0
    for f in bm.faces:
        f.smooth = False
    return bm


def _spawn_layer_pierce_flecks(
    col: bpy.types.Collection,
    root_name: str,
    prefix: str,
    origin_world: tuple[float, float, float],
    f_burst: int,
    f_end: int,
    n_debris: int,
    n_sparks: int,
    mat_debris: bpy.types.Material,
    mat_spark: bpy.types.Material,
    seed_offset: int,
    total_frames: int,
) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Spawn directional fabric/membrane micro-flecks & friction spark embers at a Stage 2 layer rip."""
    burst_root = _create_empty(root_name, col, location=origin_world, size=0.025)
    objs: list[bpy.types.Object] = []
    total_count = n_debris + n_sparks
    sample_f = sorted(
        set(
            list(range(f_burst, min(f_end, f_burst + 16), 2))
            + list(range(f_burst + 16, f_end + 1, 5))
            + [f_burst, f_end]
        )
    )
    for i in range(total_count):
        is_sp = i >= n_debris
        u1 = ((i * 23 + 7 + seed_offset) % max(1, total_count)) / float(max(1, total_count - 1))
        u2 = ((i * 13 + 3 + seed_offset) % max(1, total_count)) / float(max(1, total_count - 1))
        ang = 2.0 * math.pi * i / float(max(1, total_count)) + 0.35 * math.sin(i * 2.7 + seed_offset)

        # Forward + radial spray clearing out from the puncture hole
        dx_max = (0.042 + 0.055 * u1) if is_sp else (0.024 + 0.042 * u1)
        rad_max = (0.048 + 0.052 * u2) if is_sp else (0.028 + 0.048 * u2)
        dy_max = rad_max * math.cos(ang)
        dz_max = rad_max * math.sin(ang)

        bm_f = _build_micro_fleck_bmesh(seed_offset + i, is_spark=is_sp)
        f_obj = _create_mesh_obj(
            f"{prefix}_{i:02d}",
            bm_f,
            col,
            [mat_spark if is_sp else mat_debris],
            parent=burst_root,
            smooth=is_sp,
            visible_shadow=not is_sp,
        )

        # Align sparks along velocity; tumble fabric/TPU shreds naturally
        dir_v = Vector((dx_max, dy_max, dz_max)).normalized()
        spark_rot = Vector((1.0, 0.0, 0.0)).rotation_difference(dir_v).to_euler()
        wx = (16.0 + 22.0 * u1) * (1.0 if i % 2 == 0 else -1.0)
        wy = (14.0 + 19.0 * u2) * (1.0 if i % 3 == 0 else -1.0)
        wz = (18.0 + 24.0 * u1) * (1.0 if i % 5 == 0 else -1.0)

        f_obj_end = min(f_end, f_burst + int(round((f_end - f_burst) * (0.55 + 0.45 * u2)))) if is_sp else f_end
        for fr in sample_f:
            if fr > f_obj_end:
                continue
            u = C.clamp((fr - f_burst) / float(max(1, f_obj_end - f_burst)))
            e = 1.0 - (max(0.0, 1.0 - u) ** 2.0)
            f_obj.location = (0.002 + dx_max * e, dy_max * e, dz_max * e - 0.012 * (u * u))
            if is_sp:
                f_obj.rotation_euler = spark_rot
                sc = max(0.08, 1.0 - 0.88 * (u ** 1.6))
                f_obj.scale = (sc, sc, sc)
                f_obj.keyframe_insert(data_path="scale", frame=fr)
            else:
                f_obj.rotation_euler = (wx * u * 0.55, wy * u * 0.55, wz * u * 0.55)
            f_obj.keyframe_insert(data_path="location", frame=fr)
            f_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

        _set_visibility_windows(f_obj, [(f_burst, f_obj_end)], total_frames=total_frames)
        objs.append(f_obj)

    _set_visibility_windows(burst_root, [(f_burst, f_end)], total_frames=total_frames)
    return burst_root, objs


def _build_stage2_mushrooming_bullet(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Stage 2 Continuous Layer-Tracking Mushrooming Bullet (`Stage2_Bullet_Root`, `f=811..1860`):
      - SAME `72x30` high-detail rifled copper FMJ at `(C.stage2_bullet_x_at(f), 0.0, 1.35)` (`scale=2.2`).
      - Rotates cleanly via `C.stage2_bullet_spin_rad_at(f)` (spins fast through Cordura & TPU,
        visibly decelerates to 0 inside golden Kevlar!).
      - Smooth `"MushroomPancake"` Shape Key driven by `C.stage2_mushroom_factor_at(f)` flattening
        into a dramatic 6-petal curled copper mushroom stopped dead against Layer 4 UHMWPE backer!
      - 3 subtle approach cyan Mach rings (`f=811..1168`) dissolving cleanly upon Kevlar hit (`1140`).
      - Flying black Cordura/spark micro-flecks at `EV["layer1_cordura_rip"]=885` and waterproof TPU/spark
        micro-flecks at `EV["layer2_tpu_pierce"]=1010`!
    """
    mat_copper = _mat(mats, "copper_jacket", rgba=(0.86, 0.42, 0.20, 1.0), metallic=1.0, roughness=0.18)
    mat_lead = _mat(mats, "lead_core", rgba=(0.24, 0.25, 0.27, 1.0), metallic=0.85, roughness=0.45)
    mat_vortex = _mat(
        mats,
        "vortex_cyan",
        rgba=(0.24, 0.88, 1.00, 1.0),
        roughness=0.15,
        emission_rgba=(0.24, 0.88, 1.00, 1.0),
        emission_strength=3.5,
        shadow_bypass=True,
    )
    mat_cordura = _mat(mats, "cordura_1000d", rgba=(0.012, 0.014, 0.017, 1.0), roughness=0.84)
    mat_tpu = _mat(mats, "ripstop_sleeve", rgba=(0.08, 0.11, 0.14, 1.0), roughness=0.35)
    mat_spark = _mat(
        mats,
        "spark_amber",
        rgba=(1.0, 0.78, 0.25, 1.0),
        roughness=0.1,
        emission_rgba=(1.0, 0.68, 0.16, 1.0),
        emission_strength=24.0,
        shadow_bypass=True,
    )

    scale_fac = 2.2
    L = 0.0155 * scale_fac        # 34.10 mm macro length
    r_base = 0.00451 * scale_fac  # 9.92 mm radius (19.84 mm OD -> ~36.7 mm flared 6-petal pancake!)

    sy, sz = C.STAGE2_ORIGIN[1], C.STAGE2_ORIGIN[2]
    s2_root = _create_empty("Stage2_Bullet_Root", col, location=(C.stage2_bullet_x_at(811), sy, sz), size=0.04)

    bm = _build_9mm_slug_bmesh(
        scale=scale_fac,
        radial_segs=72,
        axial_rings=30,
        include_lead_base=True,
        tip_at_zero=True,
    )
    s2_bullet = _create_mesh_obj(
        "Stage2_Bullet9mm_Mushroom",
        bm,
        col,
        [mat_copper, mat_lead],
        parent=s2_root,
        smooth=True,
    )

    # Real Blender Shape Key `"MushroomPancake"` driven by `C.stage2_mushroom_factor_at(f)`
    s2_bullet.shape_key_add(name="Basis", from_mix=False)
    sk_mush = s2_bullet.shape_key_add(name="MushroomPancake", from_mix=False)
    for idx, v in enumerate(s2_bullet.data.vertices):
        nx, ny, nz = _compute_mushroom_co(v.co.x, v.co.y, v.co.z, L, r_base)
        sk_mush.data[idx].co = Vector((nx, ny, nz))

    # 3 Subtle incoming cyan Mach vortex rings (`f=811..1168`) dissolving smoothly as bullet hits Kevlar (`1140`)
    f_l1 = C.EV["layer1_cordura_rip"]    # 885
    f_l2 = C.EV["layer2_tpu_pierce"]     # 1010
    f_l3 = C.EV["layer3_kevlar_hit"]     # 1140
    f_mush = C.EV["bullet_mushroom_peak"]  # 1470
    f_l4 = C.EV["layer4_uhmwpe_stop"]    # 1575
    f_v_end = f_l3 + 28                  # 1168

    s2_vortices: list[bpy.types.Object] = []
    s2_v_specs = [
        (-0.032, 0.015, 0.0015, 0.0016, 0.0020, 5, 0.4),
        (-0.068, 0.023, 0.0018, 0.0024, 0.0028, 6, 1.9),
        (-0.112, 0.033, 0.0021, 0.0034, 0.0038, 5, 3.6),
    ]
    for idx, (dx, maj_r, min_r, war, wax, wf, ph) in enumerate(s2_v_specs):
        v_obj = _create_wavy_vortex_ring(
            f"Stage2_ApproachVortex_{idx:02d}",
            col,
            mat_vortex,
            major_r=maj_r,
            minor_r=min_r,
            wave_amp_r=war,
            wave_amp_x=wax,
            wave_freq=wf,
            phase=ph,
            major_segs=48,
            minor_segs=12,
            parent=s2_root,
            location=(dx, 0.0, 0.0),
        )
        s_dir = 1.0 if idx % 2 == 0 else -1.0
        v_frames = sorted(
            set(
                list(range(811, f_l3, 10))
                + list(range(f_l3, f_v_end + 1, 3))
                + [811, f_l3, f_v_end]
            )
        )
        for fr in v_frames:
            if fr <= f_l3:
                v_obj.scale = (1.0, 1.0, 1.0)
                v_obj.location = (dx, 0.0, 0.0)
            else:
                u = C.clamp((fr - f_l3) / float(f_v_end - f_l3))
                sc_r = 1.0 + 1.35 * C.smoothstep(u)
                v_obj.scale = (max(0.06, 1.0 - 0.92 * u), sc_r, sc_r)
                v_obj.location = (dx * (1.0 - 0.45 * u), 0.0, 0.0)
            v_obj.rotation_euler = (s_dir * 0.15 * (fr - 811), 0.0, 0.0)
            v_obj.keyframe_insert(data_path="scale", frame=fr)
            v_obj.keyframe_insert(data_path="location", frame=fr)
            v_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        _set_visibility_windows(v_obj, [(811, f_v_end)], total_frames=total_frames)
        s2_vortices.append(v_obj)

    # Animate Stage 2 bullet position, monotonically decelerating spin (`stage2_bullet_spin_rad_at`), & mushrooming!
    sample_frames = sorted(
        set(
            list(range(811, f_l1, 5))
            + list(range(f_l1, f_l1 + 24, 2))
            + list(range(f_l1 + 24, f_l2, 5))
            + list(range(f_l2, f_l2 + 24, 2))
            + list(range(f_l2 + 24, f_l3, 5))
            + list(range(f_l3, f_mush + 1, 4))
            + list(range(f_mush, f_l4 + 1, 4))
            + list(range(f_l4, 1861, 8))
            + [811, f_l1, f_l2, f_l3, f_mush, f_l4, 1860]
        )
    )
    for fr in sample_frames:
        s2_root.location = (C.stage2_bullet_x_at(fr), sy, sz)
        s2_root.keyframe_insert(data_path="location", frame=fr)

        s2_bullet.rotation_euler = (C.stage2_bullet_spin_rad_at(fr), 0.0, 0.0)
        s2_bullet.keyframe_insert(data_path="rotation_euler", frame=fr)

        sk_mush.value = C.stage2_mushroom_factor_at(fr)
        sk_mush.keyframe_insert(data_path="value", frame=fr)

    _set_visibility_windows(s2_root, [(811, 1860)], total_frames=total_frames)
    _set_visibility_windows(s2_bullet, [(811, 1860)], total_frames=total_frames)

    # Flying black Cordura & spark micro-flecks at Layer 1 (`EV["layer1_cordura_rip"] = 885`)
    x_l1 = C.SIX_LAYERS["cordura_1000d"]["world_x"]
    l1_fleck_root, l1_flecks = _spawn_layer_pierce_flecks(
        col=col,
        root_name="Stage2_CorduraFlecks_Root",
        prefix="Stage2_CorduraFleck",
        origin_world=(x_l1, sy, sz),
        f_burst=f_l1,
        f_end=f_l1 + 110,
        n_debris=18,
        n_sparks=6,
        mat_debris=mat_cordura,
        mat_spark=mat_spark,
        seed_offset=101,
        total_frames=total_frames,
    )

    # Flying waterproof TPU & spark micro-flecks at Layer 2 (`EV["layer2_tpu_pierce"] = 1010`)
    x_l2 = C.SIX_LAYERS["ripstop_tpu"]["world_x"]
    l2_fleck_root, l2_flecks = _spawn_layer_pierce_flecks(
        col=col,
        root_name="Stage2_TPUFlecks_Root",
        prefix="Stage2_TPUFleck",
        origin_world=(x_l2, sy, sz),
        f_burst=f_l2,
        f_end=f_l2 + 115,
        n_debris=14,
        n_sparks=6,
        mat_debris=mat_tpu,
        mat_spark=mat_spark,
        seed_offset=211,
        total_frames=total_frames,
    )

    return {
        "stage2_bullet_root": s2_root,
        "stage2_bullet": s2_bullet,
        "stage2_vortex_rings": s2_vortices,
        "stage2_cordura_flecks_root": l1_fleck_root,
        "stage2_cordura_flecks": l1_flecks,
        "stage2_tpu_flecks_root": l2_fleck_root,
        "stage2_tpu_flecks": l2_flecks,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 5. Beat 7 Funny Plucked Flattened Bullet (`Beat7_Plucked_Bullet`, `f=1861..2045`)
# ─────────────────────────────────────────────────────────────────────────────

def _build_beat7_plucked_bullet(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Pre-flattened mushroomed copper/lead pancake bullet (`Beat7_Plucked_Bullet`, `f=1861..2045`) —
    EXACT visual match to Stage 2's stopped 6-petal copper mushroom!
    Follows `C.beat7_plucked_bullet_world_at(f)` with `0.000 mm` lock:
      - `f=1861..1925`: lodged visibly in Operator's smoking chest vest (`1.222, 0.0, 1.350`)
      - `f=1925..1972`: plucked cleanly into right gloved hand, rotating mushroom anvil toward camera!
      - `f=1972..2045`: flicked playfully away, tumbling & spinning rapidly off-screen!
    """
    mat_copper = _mat(mats, "copper_jacket", rgba=(0.86, 0.42, 0.20, 1.0), metallic=1.0, roughness=0.18)
    mat_lead = _mat(mats, "lead_core", rgba=(0.24, 0.25, 0.27, 1.0), metallic=0.85, roughness=0.45)
    mat_smoke = _mat(mats, "smoke_volume", rgba=(0.76, 0.78, 0.80, 1.0), roughness=0.95, shadow_bypass=True)

    f_start = C.EV["finale_cut"]          # 1861
    f_pluck = C.EV["funny_pluck_bullet"]  # 1925
    f_flick = C.EV["funny_flick_away"]    # 1972
    f_end = C.EV["loop_whip_start"]       # 2045

    scale_fac = 2.0
    L = 0.0155 * scale_fac
    r_base = 0.00451 * scale_fac

    bm = _build_9mm_slug_bmesh(
        scale=scale_fac,
        radial_segs=72,
        axial_rings=30,
        include_lead_base=True,
        tip_at_zero=True,
    )
    # Bake exact Stage 2 `"MushroomPancake"` deformation onto vertices & center centroid at local (0, 0, 0)
    x_center_shift = 0.5 * 0.40 * L
    for v in bm.verts:
        nx, ny, nz = _compute_mushroom_co(v.co.x, v.co.y, v.co.z, L, r_base)
        v.co = Vector((nx + x_center_shift, ny, nz))

    plucked_obj = _create_mesh_obj(
        "Beat7_Plucked_Bullet",
        bm,
        col,
        [mat_copper, mat_lead],
        parent=None,
        location=C.beat7_plucked_bullet_world_at(f_start),
        smooth=True,
    )

    # Sample densely (`step=2` + exact event frames) for 0.000 mm lock to `C.beat7_plucked_bullet_world_at(f)`!
    sample_frames = sorted(
        set(
            list(range(f_start, f_pluck, 8))
            + list(range(f_pluck, f_end + 1, 2))
            + [f_start, f_pluck, f_flick, f_end]
        )
    )
    # Rest pose lodged in vest: flattened copper anvil pointing +X into vest, rifled base facing -X
    rot_lodged = (0.25, 0.0, 0.0)
    # Held pose at pinch_pt: turned smoothly toward `-Y` camera so 6-petal copper mushroom face gleams clearly!
    rot_held = (0.65, -0.35, -1.35)

    for fr in sample_frames:
        plucked_obj.location = C.beat7_plucked_bullet_world_at(fr)
        if fr <= f_pluck:
            plucked_obj.rotation_euler = rot_lodged
        elif fr <= f_flick:
            u = C.smootherstep((fr - f_pluck) / float(f_flick - f_pluck))
            plucked_obj.rotation_euler = (
                C.lerp(rot_lodged[0], rot_held[0], u),
                C.lerp(rot_lodged[1], rot_held[1], u),
                C.lerp(rot_lodged[2], rot_held[2], u),
            )
        else:
            dt_s = max(0.0, (fr - f_flick) / float(C.FPS))
            plucked_obj.rotation_euler = (
                rot_held[0] + 28.0 * dt_s,
                rot_held[1] - 19.5 * dt_s,
                rot_held[2] + 34.0 * dt_s,
            )
        plucked_obj.keyframe_insert(data_path="location", frame=fr)
        plucked_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

    _set_action_interp(plucked_obj, ("location",), interp="LINEAR")
    _set_visibility_windows(plucked_obj, [(f_start, f_end)], total_frames=total_frames)

    # Subtle curling vest smoke wisp rising from the lodged chest bullet (`f=1861..1940`)
    bm_wisp = bmesh.new()
    res_w = bmesh.ops.create_icosphere(bm_wisp, subdivisions=3, radius=0.026)
    for v in res_w["verts"]:
        p = v.co
        d = 1.0 + 0.24 * math.sin(p.z * 80.0 + p.x * 55.0) + 0.16 * math.cos(p.y * 72.0 - p.z * 60.0)
        v.co = Vector((p.x * d, p.y * d, p.z * 1.45 * d))
    for f in bm_wisp.faces:
        f.material_index = 0
        f.smooth = True

    chest_pt = C.beat7_plucked_bullet_world_at(f_start)
    vest_smoke = _create_mesh_obj(
        "Beat7_VestBulletSmoke",
        bm_wisp,
        col,
        [mat_smoke],
        parent=None,
        location=(chest_pt[0] - 0.014, chest_pt[1], chest_pt[2] + 0.022),
        smooth=True,
        visible_shadow=False,
    )
    f_wisp_end = f_pluck + 16  # 1941
    for fr in sorted(set(list(range(f_start, f_wisp_end + 1, 6)) + [f_start, f_pluck, f_wisp_end])):
        u = C.clamp((fr - f_start) / float(f_wisp_end - f_start))
        sc = 0.55 + 1.25 * C.smoothstep(u)
        vest_smoke.location = (
            chest_pt[0] - 0.016 - 0.018 * u,
            chest_pt[1] - 0.010 * math.sin(u * math.pi),
            chest_pt[2] + 0.022 + 0.088 * u,
        )
        vest_smoke.scale = (sc, sc, sc * 1.35)
        vest_smoke.rotation_euler = (0.0, 0.15 * u, 0.85 * u)
        vest_smoke.keyframe_insert(data_path="location", frame=fr)
        vest_smoke.keyframe_insert(data_path="scale", frame=fr)
        vest_smoke.keyframe_insert(data_path="rotation_euler", frame=fr)
    _set_visibility_windows(vest_smoke, [(f_start, f_wisp_end)], total_frames=total_frames)

    return {
        "beat7_plucked_bullet": plucked_obj,
        "beat7_vest_smoke": vest_smoke,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Public Entry Point
# ─────────────────────────────────────────────────────────────────────────────

def build_weapons(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build all hero firearms, explosive gunshot FX, 5-second slow-mo tracked 9mm bullet +
    8 spiraling Mach vortex rings, Stage 2 continuous layer-tracking mushrooming bullet +
    Cordura/TPU micro-flecks, and Beat 7 funny plucked pancake bullet (`2100` frames / `35.0 s`).
    """
    result: dict[str, Any] = {}
    result.update(_build_glock19_hero(col, mats, total_frames=total_frames))
    result.update(_build_stage1_bullet_and_trails(col, mats, total_frames=total_frames))
    result.update(_build_stage2_mushrooming_bullet(col, mats, total_frames=total_frames))
    result.update(_build_beat7_plucked_bullet(col, mats, total_frames=total_frames))
    return result
