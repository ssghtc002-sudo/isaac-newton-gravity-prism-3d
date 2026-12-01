"""
ballistics_weapons_asset.py — Hero Weapons & Ballistics Asset TD Module for
`how-bulletproof-jacket-works-explained` (V16 Forensic Native-4K Standard, 2700 frames / 45.0 s).

Exports:
    build_weapons(col: bpy.types.Collection, mats: dict[str, Any], total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]

Includes:
  1. Hero Glock 19 Gen 5 (`Glock19_Root` at `C.GUN_GRIP_WORLD`, Beats 1 & 7):
     - Multi-part beveled ergonomic Gen-5 polymer frame: sweeping curved beavertail,
       proud `0.35 mm` RTF4 stippled grip panels (`glock_polymer_stipple`), recessed
       thumb-rest memory ledges w/ stipple pads, rounded-undercut `2.8 mm` trigger guard
       w/ front micro-serrations, 3-slot MIL-STD-1913 Picatinny dust cover, inlaid brushed
       stainless serial plate (`glock_stainless`), 3 recessed cross-pins in beveled circular
       bores, checkered mag catch, bilateral serrated takedown tabs, contoured ambidextrous
       slide-stop lever w/ Gen-5 guard shroud, slotted Safe-Action trigger + independently
       pivoting safety blade (`EV["trigger_squeeze"]=48`, `EV["gun_fire"]=60`).
     - Monolithic CNC-milled Gen-5 nDLC steel slide (`glock_ndlc_steel`): `0.45 mm` slide-to-frame
       rail gap, signature `2.4 mm` longitudinal top chamfers + 6-station bullnose, 6 front + 7 rear
       chamfer-shouldered precision serrations, beveled ejection port + Marksman barrel hood +
       recessed angled extractor + stainless LCI pip + slide-stop notch cut, micro-relief
       `"G19 Gen5"` / `"9x19"` right-flank markings, dovetailed steel sights w/ white rings
       (`tritium_dot`) + glowing emerald-green tritium vials (`tritium_green`), true hollow
       `9.01 mm` polygonal-rifled target-crowned Marksman barrel + dual-captive recoil guide rod.
     - Crisp `11 mm` chamber press-check (`EV["slide_press_check"]=18`), full `36 mm` slide blowback
       (`C.glock_slide_travel_m_at(f)`), Browning short-recoil barrel tilt, recoil kick & muzzle flip
       (`C.glock_recoil_offset_at(f)`), 3-layer volumetric muzzle flash (`f=60..66`, `muzzle_flame`
       + hot amber sparks + smoke puff), and World-Space ballistic brass casing ejection
       (`EV["casing_eject"]=64`), locking back to exact Frame-1 state in Beat 7 (`f=2700 == f=1`).
  2. Stage 1 Spinning `9mm` FMJ Bullet (`f=60..204`, Beats 1A–1C):
     - Follows `C.bullet_9mm_stage1_world_at(f)` aligned to the muzzle-to-chest flight vector,
       with rapid rifled spin, open-ended ribbed cyan Mach slipstream, and 6 wavy hollow cyan
       vortex rings (`vortex_cyan`) for the Beat 1B bullet-ride camera.
  3. Stage 3 Progressive Mushrooming `9mm` Slug (`f=721..1680`, Beats 3 & 4):
     - Placed at `STAGE3_ORIGIN` (`X = C.stage3_bullet_x_at(f)`), `72x30` macro copper-jacketed +
       lead-core rifled slug with smooth Shape Key `"MushroomPancake"` driven by
       `C.stage3_mushroom_factor_at(f)` (flattening from aerodynamic ogive into a wide 6-petal
       flared mushroom disc as it stretches the 3D Kevlar web and compresses into NIJ clay).
  4. Stage 4A, 4B, 4C Rifle `5.56mm` NATO M855 Green-Tip Projectiles + AR500 Spall + Ceramic Dwell:
     - 4A (`f=1681..1875`): Razor-sharp `5.56mm` (`copper_jacket` + `rifle_green_tip` + cyan Mach
       cone & vortex rings) slicing cleanly through soft Kevlar along `C.stage4a_556_x_at(f)`.
     - 4B (`f=1876..2070`): Second `5.56mm` slamming raw AR500 steel at `EV["steel_spall_hit"]=1944`
       -> instantly spawning 48 razor-sharp beveled glowing copper/lead spall fragments + 32 fiery
       streak sparks spraying violently UPWARD (`+Z`) along the plate plane straight past the
       witness ballistic mannequin's neck/chin (`EV["steel_spall_neck_pass"]=1992`).
     - 4C (`f=2071..2520`): Third `5.56mm` hitting Level IV SiC Ceramic at `EV["ceramic_dwell_start"]=2148`
       -> visible Dwell & Tip Erosion (`"DwellBlunt"` driven by `C.stage4c_dwell_factor_at(f)` +
       tight ring of 36 white-hot plasma dwell sparks) before shattering (`"ShatterCrush"` + 24
       pulverized fragments trapped cleanly inside UHMWPE) at `EV["ceramic_shatter_hit"]=2178`.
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


def _fallback_plasma_material(name: str = "WeaponFallback_dwell_plasma") -> bpy.types.Material:
    """White-hot ceramic dwell plasma shader with Fresnel falloff and shadow-ray bypass."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.94, 0.80, 1.0)
    em.inputs["Strength"].default_value = 28.0
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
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
) -> bpy.types.Object:
    """
    3-Layer Volumetric Muzzle Flash at `C.MUZZLE_WORLD` anchored to `EV["gun_fire"] = 60`:
      - Layer 1: Sculpted organic multi-tongue open flame + 5 licks + 4 exhaust petals (`f=60..66`).
      - Layer 2: 20 directional hot amber burning-powder spark streaks (`f=60..67`).
      - Layer 3: Billowing translucent propellant smoke puff (`f=60..72`, clearing cleanly before f=84).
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

    f_fire = C.EV["gun_fire"]  # 60
    fx_root = _create_empty("Glock19_MuzzleFX_Root", col, location=C.MUZZLE_WORLD, size=0.04)

    # ── Layer 1: Sculpted Organic Multi-Tongue Open Flame (`f=60..66`) ──
    bm_fl = bmesh.new()

    def _add_jagged_flame_tube(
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
            ring: list[bmesh.types.BMVert] = []
            sweep_vec = Vector((fwd_sweep_x * (s * s), 0.0, 0.0))
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                ang_s = ang + swirl_rad * s
                tongue = (
                    0.50 * math.cos(lobes_a * ang_s + phase)
                    + 0.32 * math.sin(lobes_b * ang_s - 1.3 * phase + 0.7)
                    + 0.18 * math.cos(max(3, lobes_a - 2) * ang_s + 1.9 + 0.5 * phase)
                )
                ripple = 1.0 + 0.08 * math.sin(s * 10.5 + 3.0 * ang + phase)
                rr = max(0.00030, rad * (1.0 + f_amp * tongue) * ripple)
                d_eff = length * s * (1.0 + tip_jag * (s ** 1.25) * tongue)
                pt = (
                    origin
                    + ax * d_eff
                    + sweep_vec
                    + u_vec * (math.cos(ang) * rr * r_scale_u)
                    + v_vec * (math.sin(ang) * rr * r_scale_v)
                )
                if pt.x < min_x_clamp:
                    pt.x = min_x_clamp
                ring.append(bm_fl.verts.new(pt))
            rings.append(ring)

        for k in range(len(rings) - 1):
            ra, rb = rings[k], rings[k + 1]
            for i in range(segs):
                ni = (i + 1) % segs
                f = bm_fl.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
                f.material_index = 0
                f.smooth = True

    primary_profile = [
        (0.00, 0.0038, 0.05),
        (0.08, 0.0068, 0.14),
        (0.18, 0.0108, 0.28),
        (0.30, 0.0136, 0.42),
        (0.44, 0.0126, 0.50),
        (0.58, 0.0102, 0.56),
        (0.71, 0.0074, 0.60),
        (0.82, 0.0046, 0.62),
        (0.91, 0.0024, 0.55),
        (0.97, 0.0010, 0.40),
        (1.00, 0.00035, 0.20),
    ]
    _add_jagged_flame_tube(
        origin=Vector((0.005, 0.0, 0.0)),
        axis_dir=Vector((1.0, 0.0, 0.0)),
        length=0.120,
        axial_profile=primary_profile,
        lobes_a=7,
        lobes_b=11,
        segs=32,
        phase=0.30,
        tip_jag=0.16,
        swirl_rad=0.30,
        min_x_clamp=0.0045,
    )

    lick_profile = [
        (0.00, 0.0004, 0.10),
        (0.18, 0.0026, 0.25),
        (0.42, 0.0038, 0.36),
        (0.68, 0.0028, 0.42),
        (0.88, 0.0013, 0.35),
        (1.00, 0.0003, 0.15),
    ]
    for k in range(5):
        ang_k = 0.28 + k * (2.0 * math.pi / 5.0)
        x0_l = 0.042 + 0.006 * (k % 3)
        r0_l = 0.0115 + 0.0025 * (k % 2)
        tilt = 0.19 + 0.05 * (k % 3)
        l_len = 0.062 + 0.010 * ((k * 2 + 1) % 3)
        _add_jagged_flame_tube(
            origin=Vector((x0_l, math.cos(ang_k) * r0_l, math.sin(ang_k) * r0_l)),
            axis_dir=Vector((1.0, math.cos(ang_k) * tilt, math.sin(ang_k) * tilt)),
            length=l_len,
            axial_profile=lick_profile,
            lobes_a=5,
            lobes_b=7,
            segs=12,
            phase=1.3 * k,
            tip_jag=0.14,
            swirl_rad=0.22,
            min_x_clamp=0.0060,
        )

    petal_profile = [
        (0.00, 0.0022, 0.08),
        (0.12, 0.0046, 0.20),
        (0.28, 0.0064, 0.34),
        (0.48, 0.0058, 0.44),
        (0.68, 0.0042, 0.50),
        (0.84, 0.0023, 0.48),
        (0.95, 0.0010, 0.35),
        (1.00, 0.0003, 0.18),
    ]
    petal_specs = [
        (0.0, 1.0, 0.48, 0.086, 0.25),
        (0.0, -1.0, 0.45, 0.080, 1.80),
        (1.0, 0.0, 0.50, 0.090, 3.20),
        (-1.0, 0.0, 0.46, 0.076, 4.75),
    ]
    for dy, dz, fwd_x, p_len, p_phase in petal_specs:
        _add_jagged_flame_tube(
            origin=Vector((0.010, dy * 0.0042, dz * 0.0042)),
            axis_dir=Vector((fwd_x, dy, dz)),
            length=p_len,
            axial_profile=petal_profile,
            r_scale_u=1.05,
            r_scale_v=0.58,
            lobes_a=5,
            lobes_b=9,
            segs=16,
            phase=p_phase,
            tip_jag=0.18,
            swirl_rad=0.15,
            fwd_sweep_x=0.010,
            min_x_clamp=0.0045,
        )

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
    flame_obj = _create_mesh_obj(
        "MuzzleFlash_Flame",
        bm_fl,
        col,
        [mat_flame],
        parent=flame_parent,
        location=flame_loc,
        smooth=True,
        visible_shadow=False,
    )
    subsurf = flame_obj.modifiers.new(name="MuzzleFlash_Subsurf", type="SUBSURF")
    subsurf.levels = 1
    subsurf.render_levels = 2
    if hasattr(subsurf, "boundary_smooth"):
        subsurf.boundary_smooth = "ALL"

    scale_mult = 0.64
    flame_scales = {
        f_fire + 0: (0.85 * scale_mult, 0.80 * scale_mult, 0.80 * scale_mult),
        f_fire + 1: (1.28 * scale_mult, 1.18 * scale_mult, 1.18 * scale_mult),
        f_fire + 2: (1.12 * scale_mult, 1.02 * scale_mult, 1.02 * scale_mult),
        f_fire + 3: (0.82 * scale_mult, 0.74 * scale_mult, 0.74 * scale_mult),
        f_fire + 4: (0.54 * scale_mult, 0.48 * scale_mult, 0.48 * scale_mult),
        f_fire + 5: (0.30 * scale_mult, 0.26 * scale_mult, 0.26 * scale_mult),
        f_fire + 6: (0.14 * scale_mult, 0.12 * scale_mult, 0.12 * scale_mult),
    }
    for fr, sc in flame_scales.items():
        flame_obj.scale = sc
        flame_obj.rotation_euler = (0.42 + 0.19 * (fr - f_fire), 0.0, 0.0)
        flame_obj.keyframe_insert(data_path="scale", frame=fr)
        flame_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
    _set_visibility_windows(flame_obj, [(f_fire, f_fire + 6)], total_frames=total_frames)

    # ── Layer 2: 20 Hot Amber Directional Burning-Powder Sparks (`f=60..67`) ──
    bm_sp = bmesh.new()
    for i in range(20):
        phi = i * 2.3999632
        cone_r = 0.016 + 0.070 * ((i % 7) / 6.0)
        dist = 0.018 + 0.098 * (((i * 5 + 3) % 20) / 19.0)
        vy = math.cos(phi) * cone_r
        vz = math.sin(phi) * cone_r + 0.008 * (dist / 0.116)
        dir_v = Vector((dist, vy, vz)).normalized()
        streak_len = 1.32 * (0.014 + 0.015 * ((i % 4) / 3.0))
        center = Vector((dist, vy, vz)) + dir_v * (0.25 * streak_len)
        r_sp = 0.00085 + 0.00042 * (i % 2)
        res = bmesh.ops.create_cone(
            bm_sp,
            cap_ends=True,
            cap_tris=False,
            segments=6,
            radius1=r_sp * 0.20,
            radius2=r_sp,
            depth=streak_len,
        )
        verts = res["verts"]
        rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(dir_v).to_matrix().to_4x4()
        bmesh.ops.transform(bm_sp, matrix=Matrix.Translation(center) @ rot_q, verts=verts)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = 0

    sparks_obj = _create_mesh_obj(
        "MuzzleFlash_Sparks",
        bm_sp,
        col,
        [mat_spark],
        parent=fx_root,
        smooth=True,
        visible_shadow=False,
    )
    for fr in range(f_fire, f_fire + 8):
        t = (fr - f_fire) / 7.0
        e = 1.0 - (1.0 - t) ** 1.75
        sc = 0.34 + 1.25 * e
        sparks_obj.scale = (sc * 1.12, sc, sc)
        sparks_obj.location = (0.004 + 0.050 * e, 0.0, 0.018 * e)
        sparks_obj.keyframe_insert(data_path="scale", frame=fr)
        sparks_obj.keyframe_insert(data_path="location", frame=fr)
    _set_visibility_windows(sparks_obj, [(f_fire, f_fire + 7)], total_frames=total_frames)

    # ── Layer 3: Expanding Translucent Propellant Smoke Puff (`f=60..72`) ──
    bm_sm = bmesh.new()
    res = bmesh.ops.create_icosphere(bm_sm, subdivisions=3, radius=0.052)
    for v in res["verts"]:
        p = v.co
        disp = (
            1.0
            + 0.24 * math.sin(p.x * 52.0 + p.y * 38.0)
            + 0.18 * math.cos(p.z * 61.0 - p.x * 44.0)
            + 0.12 * math.sin(p.y * 74.0 + p.z * 49.0)
        )
        v.co = Vector((p.x * 1.45 * disp + 0.045, p.y * disp, p.z * disp))
    for f in bm_sm.faces:
        f.material_index = 0
        f.smooth = True

    smoke_obj = _create_mesh_obj(
        "MuzzleFlash_Smoke",
        bm_sm,
        col,
        [mat_smoke],
        parent=fx_root,
        smooth=True,
        visible_shadow=False,
    )
    for fr in range(f_fire, f_fire + 13):
        t = (fr - f_fire) / 12.0
        sc = 0.24 + 1.42 * C.smoothstep(t)
        smoke_obj.scale = (sc * 1.15, sc, sc)
        smoke_obj.location = (0.15 * t, 0.0, 0.028 * t)
        smoke_obj.rotation_euler = (0.25 * t, 0.12 * t, 0.18 * t)
        smoke_obj.keyframe_insert(data_path="scale", frame=fr)
        smoke_obj.keyframe_insert(data_path="location", frame=fr)
        smoke_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
    _set_visibility_windows(smoke_obj, [(f_fire, f_fire + 12)], total_frames=total_frames)
    _set_visibility_windows(fx_root, [(f_fire, f_fire + 12)], total_frames=total_frames)

    return fx_root


def _build_ejecting_brass_casing(
    col: bpy.types.Collection,
    mat_brass: bpy.types.Material,
    total_frames: int,
) -> bpy.types.Object:
    """
    Unparented World-Space hollow 9x19mm brass shell casing with extractor groove & primer pocket.
    Launches from `C.EJECTION_PORT_WORLD` at `EV["casing_eject"] = 64` along a ballistic arc
    upward & toward the `-Y` camera with ~42 rad/s tumbling spin; hidden outside `f=64..156`.
    """
    bm = bmesh.new()
    sc = 1.15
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
    segs = 28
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

    f0 = C.EV["casing_eject"]  # 64
    f_end = 156
    x0, y0, z0 = C.EJECTION_PORT_WORLD
    vx, vy, vz = -0.34, -1.30, 1.84
    g = 9.81
    floor_z = C.RANGE_FLOOR_Z + 0.006

    for fr in range(f0, f_end + 1, 2):
        t = (fr - f0) / float(C.FPS)
        x = x0 + vx * t
        y = y0 + vy * t
        z = z0 + vz * t - 0.5 * g * t * t
        if z < floor_z:
            disc = vz * vz + 2.0 * g * (z0 - floor_z)
            t_hit = (vz + math.sqrt(max(0.0, disc))) / g
            dt_b = max(0.0, t - t_hit)
            v_bounce = 0.42 * (g * t_hit - vz)
            z = max(floor_z, floor_z + v_bounce * dt_b - 0.5 * g * dt_b * dt_b)
        casing.location = (x, y, z)
        casing.rotation_euler = (42.0 * t, 27.0 * t, 19.0 * t)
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

    # ── Animate Safe-Action Trigger & Pivoting Safety Blade (`EV["trigger_squeeze"]=48`, `EV["gun_fire"]=60`) ──
    # Positive Ry rotates downward trigger shoe & central safety blade rearward (-X) into frame!
    f_sq = C.EV["trigger_squeeze"]  # 48
    f_fire = C.EV["gun_fire"]       # 60
    trig_keys = [
        (1, 0.0, 0.0),
        (f_sq - 4, 0.0, 0.0),
        (f_sq, 3.2, +11.5),       # Central safety blade pressed cleanly flush into 2.8mm channel!
        (f_sq + 5, 11.5, +12.0),
        (f_fire - 2, 20.5, +12.0),
        (f_fire, 24.5, +12.0),    # Crisp Safe-Action break at EV["gun_fire"]=60!
        (f_fire + 7, 24.5, +12.0),
        (f_fire + 18, 0.0, 0.0),  # Reset forward
        (300, 0.0, 0.0),
        (2521, 0.0, 0.0),
        (total_frames, 0.0, 0.0), # Exact Frame-1 seamless loop lock!
    ]
    for fr, t_deg, s_deg in trig_keys:
        trig_obj.rotation_euler = (0.0, math.radians(t_deg), 0.0)
        trig_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        safe_obj.rotation_euler = (0.0, math.radians(s_deg), 0.0)
        safe_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

    # ── Animate Slide Press-Check (`f=18..36`) & Firing Blowback (`f=60..76`) via `C.glock_slide_travel_m_at` ──
    f_pc = C.EV["slide_press_check"]  # 18
    slide_frames = sorted(
        set(
            [1, f_pc - 1]
            + list(range(f_pc, f_pc + 20))
            + [f_fire - 1]
            + list(range(f_fire, f_fire + 19))
            + [96, 300, 2521, 2640, total_frames]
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
        set([1, f_fire - 1] + list(range(f_fire, f_fire + 26)) + [96, 300, 2521, 2640, total_frames])
    )
    gx0, gy0, gz0 = C.GUN_GRIP_WORLD
    for fr in recoil_frames:
        dx, dy, pitch_deg = C.glock_recoil_offset_at(fr)
        glock_root.location = (gx0 + dx, gy0 + dy, gz0)
        # Negative Ry rotates +X muzzle UPWARD (+Z)
        glock_root.rotation_euler = (0.0, -math.radians(pitch_deg), 0.0)
        glock_root.keyframe_insert(data_path="location", frame=fr)
        glock_root.keyframe_insert(data_path="rotation_euler", frame=fr)

    # Glock visible strictly in Beat 1 (`1..300`) & Beat 7 (`2521..2700`, seamless loop back to Frame 1!)
    _set_hierarchy_visibility(glock_root, [(1, 300), (2521, total_frames)], total_frames=total_frames)
    # Chambered brass hides cleanly at EV["casing_eject"]=64, reappears in Beat 7 so f=2700 == f=1!
    _set_visibility_windows(
        chamber_brass,
        [(1, C.EV["casing_eject"] - 1), (2521, total_frames)],
        total_frames=total_frames,
    )

    muzzle_fx_root = _build_muzzle_flash_and_smoke(col, mats, total_frames=total_frames, glock_root=glock_root)
    brass_casing = _build_ejecting_brass_casing(col, mat_brass, total_frames=total_frames)

    return {
        "glock_root": glock_root,
        "glock_frame": frame_obj,
        "glock_slide": slide_obj,
        "glock_barrel": barrel_obj,
        "glock_guiderod": guiderod_obj,
        "glock_trigger": trig_obj,
        "glock_trigger_safety": safe_obj,
        "glock_muzzle_fx_root": muzzle_fx_root,
        "brass_casing": brass_casing,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 2. Shared High-Res 9mm FMJ & 5.56mm NATO M855 Green-Tip BMesh Builders
# ─────────────────────────────────────────────────────────────────────────────

def _build_9mm_slug_bmesh(
    scale: float,
    radial_segs: int = 48,
    axial_rings: int = 24,
    include_lead_base: bool = True,
    tip_at_zero: bool = True,
) -> bmesh.types.BMesh:
    """
    Build a detailed copper-jacketed 9mm FMJ projectile pointing strictly along `+X`
    with 6 helical rifling lands/grooves, crimp cannelure, and recessed silver-grey lead base.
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
                r -= 0.045 * r_max * math.cos((dc / 0.025) * math.pi * 0.5)
        else:
            u = (s - 0.48) / 0.52
            r = max(r_max * math.sqrt(max(0.0, 1.0 - u * u)), 0.00022 * scale)

        rifle_env = 0.0
        if 0.06 <= s <= 0.50:
            rifle_env = min(1.0, math.sin(C.clamp((s - 0.06) / 0.44) * math.pi) * 2.2)

        ring = []
        for i in range(radial_segs):
            ang = 2.0 * math.pi * i / radial_segs
            r_eff = r
            if rifle_env > 0.0:
                twist = ang + s * 0.85
                groove = math.tanh(2.4 * math.cos(6.0 * twist))
                r_eff -= (0.026 * r_max) * rifle_env * (0.5 - 0.5 * groove)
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


def _build_556_m855_bmesh(
    scale: float,
    radial_segs: int = 56,
    axial_steps: int = 32,
) -> tuple[bmesh.types.BMesh, float, float]:
    """
    Build a razor-sharp `5.56x45mm NATO M855` spitzer boat-tail rifle projectile pointing
    strictly along `+X` with exact tip at `local X = 0.0` (`-L .. 0.0`).
    Material slots: 0=copper_jacket, 1=rifle_green_tip (front 28%), 2=lead_core (boat-tail base).
    Returns `(bm, L, r_max)`.
    """
    bm = bmesh.new()
    L = 0.0230 * scale
    r_max = 0.00285 * scale  # 5.70mm OD
    rings: list[list[bmesh.types.BMVert]] = []
    ring_s: list[float] = []

    for s_l, r_l in [(0.008, 0.00025 * scale), (0.006, r_max * 0.58), (0.001, r_max * 0.72)]:
        ring = []
        for i in range(radial_segs):
            ang = 2.0 * math.pi * i / radial_segs
            ring.append(bm.verts.new((-L + s_l * L, r_l * math.cos(ang), r_l * math.sin(ang))))
        rings.append(ring)
        ring_s.append(-1.0)

    for k in range(axial_steps + 1):
        s = k / float(axial_steps)
        x = -L + s * L
        if s < 0.14:
            u = s / 0.14
            r = r_max * (0.76 + 0.24 * u)
        elif s <= 0.44:
            r = r_max
            dc = abs(s - 0.34)
            if dc < 0.022:
                r -= 0.055 * r_max * math.cos((dc / 0.022) * math.pi * 0.5)
        else:
            u = (s - 0.44) / 0.56
            r = max(r_max * ((1.0 - u ** 1.72) ** 0.68), 0.00018 * scale)

        rifle_env = 0.0
        if 0.15 <= s <= 0.45:
            rifle_env = min(1.0, math.sin(C.clamp((s - 0.15) / 0.30) * math.pi) * 2.4)

        ring = []
        for i in range(radial_segs):
            ang = 2.0 * math.pi * i / radial_segs
            r_eff = r
            if rifle_env > 0.0:
                twist = ang + s * 1.15
                groove = math.tanh(2.5 * math.cos(6.0 * twist))
                r_eff -= (0.028 * r_max) * rifle_env * (0.5 - 0.5 * groove)
            ring.append(bm.verts.new((x, r_eff * math.cos(ang), r_eff * math.sin(ang))))
        rings.append(ring)
        ring_s.append(s)

    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        s_mid = 0.5 * (ring_s[k] + ring_s[k + 1])
        if ring_s[k] < 0.0:
            m_idx = 2
        elif s_mid >= 0.72:
            m_idx = 1  # Emerald-green painted M855 penetrator tip
        else:
            m_idx = 0  # Copper jacket
        for i in range(radial_segs):
            ni = (i + 1) % radial_segs
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = m_idx
            f.smooth = True

    f_tip = bm.faces.new(rings[-1])
    f_tip.material_index = 1
    f_tip.smooth = True
    f_base = bm.faces.new(list(reversed(rings[0])))
    f_base.material_index = 2
    f_base.smooth = True
    return bm, L, r_max


# ─────────────────────────────────────────────────────────────────────────────
# 3. Stage 1 Spinning `9mm` FMJ Bullet + Mach Slipstream & Vortex Rings (f=60..204)
# ─────────────────────────────────────────────────────────────────────────────

def _build_stage1_bullet_and_trails(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    mat_copper = _mat(mats, "copper_jacket", rgba=(0.82, 0.42, 0.18, 1.0), metallic=0.96, roughness=0.20)
    mat_lead = _mat(mats, "lead_core", rgba=(0.36, 0.38, 0.41, 1.0), metallic=0.88, roughness=0.42)
    mat_vortex = _mat(
        mats,
        "vortex_cyan",
        rgba=(0.18, 0.88, 1.00, 1.0),
        roughness=0.15,
        emission_rgba=(0.12, 0.85, 1.00, 1.0),
        emission_strength=6.5,
        shadow_bypass=True,
    )

    f_start = C.EV["gun_fire"]      # 60
    f_hit = C.EV["vest_hit_9mm"]    # 204
    f_end = f_hit + 2               # 206

    # Align bullet root cleanly along MUZZLE_WORLD -> OPERATOR_CHEST_WORLD trajectory vector
    flight_vec = C.v_sub(C.OPERATOR_CHEST_WORLD, C.MUZZLE_WORLD)
    pitch_rad = -math.atan2(flight_vec[2], max(1e-6, flight_vec[0]))

    b1_root = _create_empty("Stage1_Bullet9mm_Root", col, location=C.MUZZLE_WORLD, size=0.04)
    b1_root.rotation_euler = (0.0, pitch_rad, 0.0)

    # 1.85x Hero-scaled rifled 9mm FMJ copper-jacketed slug
    bm_slug = _build_9mm_slug_bmesh(scale=1.85, radial_segs=40, axial_rings=20, include_lead_base=True, tip_at_zero=True)
    b1_bullet = _create_mesh_obj(
        "Stage1_Bullet9mm",
        bm_slug,
        col,
        [mat_copper, mat_lead],
        parent=b1_root,
        smooth=True,
    )

    # Open-ended ribbed glowing cyan supersonic Mach slipstream
    wake_specs = [
        (+0.002, 0.0086, 0.06),
        (-0.026, 0.0140, 0.14),
        (-0.088, 0.0220, 0.18),
        (-0.182, 0.0305, 0.22),
        (-0.300, 0.0395, 0.24),
        (-0.435, 0.0470, 0.26),
    ]
    b1_slipstream = _create_open_mach_cone(
        "Stage1_Slipstream",
        col,
        mat_vortex,
        ring_specs=wake_specs,
        radial_segs=32,
        rib_count=8,
        parent=b1_root,
    )

    # 6 Spaced wavy hollow cyan vortex rings trailing behind the bullet for Beat 1B bullet-ride
    ring_specs = [
        (-0.046, 0.017, 0.0022, 0.0024, 0.0030, 5, 0.0),
        (-0.108, 0.025, 0.0025, 0.0035, 0.0040, 6, 1.1),
        (-0.182, 0.035, 0.0028, 0.0048, 0.0052, 5, 2.3),
        (-0.270, 0.046, 0.0031, 0.0062, 0.0065, 7, 3.5),
        (-0.372, 0.059, 0.0035, 0.0078, 0.0080, 6, 4.7),
        (-0.488, 0.075, 0.0039, 0.0096, 0.0095, 8, 5.8),
    ]
    b1_rings: list[bpy.types.Object] = []
    muzzle_x = C.MUZZLE_WORLD[0]
    for idx, (dx, maj_r, min_r, war, wax, wf, ph) in enumerate(ring_specs):
        r_obj = _create_wavy_vortex_ring(
            f"Stage1_VortexRing_{idx}",
            col,
            mat_vortex,
            major_r=maj_r,
            minor_r=min_r,
            wave_amp_r=war,
            wave_amp_x=wax,
            wave_freq=wf,
            phase=ph,
            major_segs=52,
            minor_segs=12,
            parent=b1_root,
            location=(dx, 0.0, 0.0),
        )
        ring_appear = f_end
        for fr in range(f_start, f_end + 1):
            bx = C.bullet_9mm_stage1_world_at(fr)[0]
            if bx + dx >= muzzle_x + 0.012:
                ring_appear = fr
                break
        spin_dir = 0.17 if idx % 2 == 0 else -0.15
        for fr in range(ring_appear, f_end + 1, 6):
            r_obj.rotation_euler = (spin_dir * (fr - ring_appear), 0.0, 0.0)
            r_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        r_obj.rotation_euler = (spin_dir * (f_end - ring_appear), 0.0, 0.0)
        r_obj.keyframe_insert(data_path="rotation_euler", frame=f_end)
        _set_visibility_windows(r_obj, [(ring_appear, f_end)], total_frames=total_frames)
        b1_rings.append(r_obj)

    sample_frames = sorted(set(list(range(f_start, f_start + 16)) + list(range(f_start, f_end + 1, 3)) + [f_hit, f_end]))
    for fr in sample_frames:
        pos = C.bullet_9mm_stage1_world_at(fr)
        b1_root.location = pos
        b1_root.keyframe_insert(data_path="location", frame=fr)

        b1_bullet.rotation_euler = (1.40 * (fr - f_start), 0.0, 0.0)
        b1_bullet.keyframe_insert(data_path="rotation_euler", frame=fr)

        dist_from_muzzle = max(0.015, pos[0] - muzzle_x)
        sx = C.clamp(dist_from_muzzle / 0.435, 0.04, 1.0)
        b1_slipstream.scale = (sx, 0.55 + 0.45 * sx, 0.55 + 0.45 * sx)
        b1_slipstream.rotation_euler = (-0.22 * (fr - f_start), 0.0, 0.0)
        b1_slipstream.keyframe_insert(data_path="scale", frame=fr)
        b1_slipstream.keyframe_insert(data_path="rotation_euler", frame=fr)

    _set_action_interp(b1_root, ("location",), interp="LINEAR")
    _set_visibility_windows(b1_root, [(f_start, f_end)], total_frames=total_frames)
    _set_visibility_windows(b1_bullet, [(f_start, f_end)], total_frames=total_frames)
    _set_visibility_windows(b1_slipstream, [(f_start, f_end)], total_frames=total_frames)

    return {
        "stage1_bullet_root": b1_root,
        "stage1_bullet": b1_bullet,
        "stage1_slipstream": b1_slipstream,
        "stage1_vortex_rings": b1_rings,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4. Stage 3 Progressive Mushrooming `9mm` Slug (`STAGE3_ORIGIN`, f=721..1680)
# ─────────────────────────────────────────────────────────────────────────────

def _build_stage3_mushrooming_9mm(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Stage 3 Macro `9mm` FMJ slug (`f=721..1680`, Beats 3 & 4) at `STAGE3_ORIGIN`:
      - `2.2x` macro scale (`19.8mm` OD -> flares radially `1.82x` to `~36.1mm` mushroom disc,
        fits cleanly inside the `34mm` Roma Plastilina #1 clay cavity & `250mm` Kevlar web!).
      - Smooth Shape Key `"MushroomPancake"` driven by `C.stage3_mushroom_factor_at(f)`:
        flattens from aerodynamic rifled ogive into a wide 6-petal curled copper-jacketed
        + lead-core pancake anvil.
      - Subtle approach cyan Mach rings (`f=721..796`) dissolving cleanly upon Kevlar contact.
    """
    mat_copper = _mat(mats, "copper_jacket", rgba=(0.82, 0.42, 0.18, 1.0), metallic=0.96, roughness=0.20)
    mat_lead = _mat(mats, "lead_core", rgba=(0.36, 0.38, 0.41, 1.0), metallic=0.88, roughness=0.42)
    mat_vortex = _mat(
        mats,
        "vortex_cyan",
        rgba=(0.18, 0.88, 1.00, 1.0),
        roughness=0.15,
        emission_rgba=(0.12, 0.85, 1.00, 1.0),
        emission_strength=6.5,
        shadow_bypass=True,
    )

    scale_fac = 2.2
    L = 0.0155 * scale_fac        # 34.10 mm macro length
    r_base = 0.00451 * scale_fac  # 9.92 mm radius (19.84 mm OD -> 36.1 mm flared pancake!)

    sy, sz = C.STAGE3_ORIGIN[1], C.STAGE3_ORIGIN[2]
    s3_root = _create_empty("Stage3_Bullet9mm_Root", col, location=(C.stage3_bullet_x_at(721), sy, sz), size=0.04)

    bm = _build_9mm_slug_bmesh(
        scale=scale_fac,
        radial_segs=72,
        axial_rings=30,
        include_lead_base=True,
        tip_at_zero=True,
    )
    s3_bullet = _create_mesh_obj(
        "Stage3_Bullet9mm_Mushroom",
        bm,
        col,
        [mat_copper, mat_lead],
        parent=s3_root,
        smooth=True,
    )

    # Real Blender Shape Key `"MushroomPancake"` driven by `C.stage3_mushroom_factor_at(f)`
    s3_bullet.shape_key_add(name="Basis", from_mix=False)
    sk_mush = s3_bullet.shape_key_add(name="MushroomPancake", from_mix=False)

    for idx, v in enumerate(s3_bullet.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        s = C.clamp(1.0 + x / L, 0.0, 1.0)
        r = math.hypot(y, z)
        theta = math.atan2(z, y)

        petal_wave = 0.5 + 0.5 * math.cos(
            6.0 * theta + 0.34 * math.sin(2.0 * theta) + 0.16 * math.cos(3.0 * theta - 0.45)
        )
        asym = 1.0 + 0.09 * math.sin(2.0 * theta + 0.55) + 0.05 * math.cos(3.0 * theta - 0.75)

        # Compress axially to 0.40x length while anchoring front anvil cleanly at local X = 0.0
        pw_pos = max(0.0, petal_wave)
        if s <= 0.70:
            x_new = x * 0.40
        else:
            u_nose = C.clamp((s - 0.70) / 0.30)
            x_new = (-0.30 * L * 0.40) * (max(0.0, 1.0 - u_nose) ** 1.65)
            petal_curl_back = -0.0046 * (pw_pos ** 1.45) * math.sin(u_nose * math.pi) * asym
            x_new += petal_curl_back

        # Radial mushrooming flare to 1.82x radius with 6 curled organic copper jacket petals
        flare_env = C.smootherstep(C.clamp((s - 0.08) / 0.54))
        if r > 1e-4:
            rim_bell = max(0.0, math.sin(C.clamp((s - 0.12) / 0.86) * math.pi)) ** 0.72
            petal_mult = 1.0 + flare_env * rim_bell * (0.46 + 0.38 * (pw_pos ** 1.15)) * (0.94 + 0.06 * asym)
            if s <= 0.56:
                r_new = r * petal_mult
            else:
                u_disk = C.clamp((s - 0.56) / 0.44)
                rim_r = r_base * (1.46 + 0.36 * (pw_pos ** 1.15)) * (0.94 + 0.06 * asym)
                r_new = rim_r * (max(0.0, 1.0 - u_disk * 0.94) ** 0.76)
            r_new = min(r_new, 1.82 * r_base * (0.97 + 0.03 * asym))
            y_new = r_new * math.cos(theta)
            z_new = r_new * math.sin(theta)
        else:
            y_new, z_new = y, z

        sk_mush.data[idx].co = Vector((float(x_new), float(y_new), float(z_new)))

    # 3 Subtle incoming cyan Mach vortex rings (`f=721..796`) dissolving cleanly as bullet hits Kevlar (`f=780`)
    f_touch = C.EV["stage3_kevlar_touch"]  # 780
    f_v_end = 796
    s3_vortices: list[bpy.types.Object] = []
    s3_v_specs = [
        (-0.036, 0.015, 0.0016, 0.0018, 0.0022, 5, 0.4),
        (-0.078, 0.024, 0.0019, 0.0028, 0.0032, 6, 1.9),
        (-0.128, 0.036, 0.0022, 0.0040, 0.0044, 5, 3.6),
    ]
    for idx, (dx, maj_r, min_r, war, wax, wf, ph) in enumerate(s3_v_specs):
        v_obj = _create_wavy_vortex_ring(
            f"Stage3_ApproachVortex_{idx}",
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
            parent=s3_root,
            location=(dx, 0.0, 0.0),
        )
        s_dir = 1.0 if idx % 2 == 0 else -1.0
        for fr in sorted(set(list(range(721, f_touch + 1, 5)) + list(range(f_touch, f_v_end + 1, 2)) + [f_touch, f_v_end])):
            if fr <= f_touch:
                v_obj.scale = (1.0, 1.0, 1.0)
                v_obj.location = (dx, 0.0, 0.0)
            else:
                u = (fr - f_touch) / float(f_v_end - f_touch)
                sc_r = 1.0 + 1.35 * C.smoothstep(u)
                v_obj.scale = (max(0.08, 1.0 - 0.90 * u), sc_r, sc_r)
                v_obj.location = (dx * (1.0 - 0.45 * u), 0.0, 0.0)
            v_obj.rotation_euler = (s_dir * 0.22 * (fr - 721), 0.0, 0.0)
            v_obj.keyframe_insert(data_path="scale", frame=fr)
            v_obj.keyframe_insert(data_path="location", frame=fr)
            v_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        _set_visibility_windows(v_obj, [(721, f_v_end)], total_frames=total_frames)
        s3_vortices.append(v_obj)

    # Integrate smooth decelerating rifling spin across f=721..1680
    spin_angle = 0.0
    spin_by_frame: dict[int, float] = {721: 0.0}
    for fr in range(722, 1681):
        m = C.stage3_mushroom_factor_at(fr)
        omega = 0.56 * ((1.0 - m) ** 2.0)
        spin_angle += omega
        spin_by_frame[fr] = spin_angle

    f_cone_max = C.EV["kevlar_cone_max"]  # 1170
    f_mush_pk = C.EV["mushroom_peak"]     # 1350
    f_clay_pk = C.EV["clay_dent_peak"]    # 1500
    sample_frames = sorted(
        set(
            list(range(721, f_touch, 4))
            + list(range(f_touch, f_touch + 40, 2))
            + list(range(f_touch + 40, 1231, 5))
            + [1230, 1231]
            + list(range(1231, f_mush_pk + 1, 3))
            + list(range(f_mush_pk, f_clay_pk + 1, 5))
            + list(range(f_clay_pk, 1681, 10))
            + [721, f_touch, f_cone_max, f_mush_pk, f_clay_pk, 1680]
        )
    )
    for fr in sample_frames:
        s3_root.location = (C.stage3_bullet_x_at(fr), sy, sz)
        s3_root.keyframe_insert(data_path="location", frame=fr)

        s3_bullet.rotation_euler = (spin_by_frame[fr], 0.0, 0.0)
        s3_bullet.keyframe_insert(data_path="rotation_euler", frame=fr)

        sk_mush.value = C.stage3_mushroom_factor_at(fr)
        sk_mush.keyframe_insert(data_path="value", frame=fr)

    _set_visibility_windows(s3_root, [(721, 1680)], total_frames=total_frames)
    _set_visibility_windows(s3_bullet, [(721, 1680)], total_frames=total_frames)

    return {
        "stage3_bullet_root": s3_root,
        "stage3_bullet": s3_bullet,
        "stage3_vortex_rings": s3_vortices,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 5. Stage 4A: `5.56mm` M855 Green-Tip Slicing Through Soft Kevlar (f=1681..1875)
# ─────────────────────────────────────────────────────────────────────────────

def _build_stage4a_556_soft_pierce(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Stage 4A (`STAGE4_SOFT_ORIGIN = (75.00, 0.00, 1.35)`, `f=1681..1875`):
    Razor-sharp `5.56mm` NATO M855 Green-Tip projectile (`copper_jacket` + `rifle_green_tip`
    + open cyan Mach cone + 4 wavy hollow cyan vortex rings) slicing cleanly through soft Kevlar
    along `C.stage4a_556_x_at(f)` with zero blunting!
    """
    mat_copper = _mat(mats, "copper_jacket", rgba=(0.82, 0.42, 0.18, 1.0), metallic=0.96, roughness=0.20)
    mat_green = _mat(mats, "rifle_green_tip", rgba=(0.04, 0.56, 0.16, 1.0), metallic=0.12, roughness=0.24, coat=0.75)
    mat_lead = _mat(mats, "lead_core", rgba=(0.36, 0.38, 0.41, 1.0), metallic=0.88, roughness=0.42)
    mat_vortex = _mat(
        mats,
        "vortex_cyan",
        rgba=(0.18, 0.88, 1.00, 1.0),
        roughness=0.15,
        emission_rgba=(0.12, 0.85, 1.00, 1.0),
        emission_strength=6.5,
        shadow_bypass=True,
    )

    sy, sz = C.STAGE4_SOFT_ORIGIN[1], C.STAGE4_SOFT_ORIGIN[2]
    r4a_root = _create_empty("Stage4A_Rifle556_Root", col, location=(C.stage4a_556_x_at(1681), sy, sz), size=0.04)

    bm_j, _L, _rmax = _build_556_m855_bmesh(scale=2.5, radial_segs=52, axial_steps=30)
    r4a_bullet = _create_mesh_obj(
        "Stage4A_Rifle556_Bullet",
        bm_j,
        col,
        [mat_copper, mat_green, mat_lead],
        parent=r4a_root,
        smooth=True,
    )

    # Sleek supersonic open Mach shock cone trailing M855 tip
    mach_specs = [
        (-0.004, 0.0045, 0.04),
        (-0.032, 0.0125, 0.10),
        (-0.082, 0.0225, 0.15),
        (-0.155, 0.0345, 0.18),
        (-0.245, 0.0465, 0.22),
    ]
    r4a_mach = _create_open_mach_cone(
        "Stage4A_MachCone",
        col,
        mat_vortex,
        ring_specs=mach_specs,
        radial_segs=32,
        rib_count=10,
        parent=r4a_root,
    )

    # 4 Spaced wavy hollow cyan vortex rings trailing behind
    v_specs = [
        (-0.045, 0.018, 0.0018, 0.0022, 0.0025, 5, 0.2),
        (-0.105, 0.030, 0.0022, 0.0036, 0.0038, 6, 1.5),
        (-0.178, 0.046, 0.0026, 0.0052, 0.0050, 5, 2.9),
        (-0.265, 0.066, 0.0030, 0.0072, 0.0065, 7, 4.2),
    ]
    r4a_rings: list[bpy.types.Object] = []
    for idx, (dx, maj_r, min_r, war, wax, wf, ph) in enumerate(v_specs):
        r_obj = _create_wavy_vortex_ring(
            f"Stage4A_VortexRing_{idx}",
            col,
            mat_vortex,
            major_r=maj_r,
            minor_r=min_r,
            wave_amp_r=war,
            wave_amp_x=wax,
            wave_freq=wf,
            phase=ph,
            major_segs=52,
            minor_segs=12,
            parent=r4a_root,
            location=(dx, 0.0, 0.0),
        )
        s_dir = 0.22 if idx % 2 == 0 else -0.20
        for fr in range(1681, 1876, 8):
            r_obj.rotation_euler = (s_dir * (fr - 1681), 0.0, 0.0)
            r_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        r_obj.rotation_euler = (s_dir * (1875 - 1681), 0.0, 0.0)
        r_obj.keyframe_insert(data_path="rotation_euler", frame=1875)
        r4a_rings.append(r_obj)

    f_pierce = C.EV["soft_kevlar_pierce"]  # 1764
    f_exit = C.EV["soft_kevlar_exit"]      # 1818
    sample_frames = sorted(
        set(
            list(range(1681, f_pierce, 4))
            + list(range(f_pierce, f_exit + 1, 2))
            + list(range(f_exit, 1876, 4))
            + [1681, f_pierce, f_exit, 1875]
        )
    )
    for fr in sample_frames:
        r4a_root.location = (C.stage4a_556_x_at(fr), sy, sz)
        r4a_root.keyframe_insert(data_path="location", frame=fr)

        r4a_bullet.rotation_euler = (1.15 * (fr - 1681), 0.0, 0.0)
        r4a_bullet.keyframe_insert(data_path="rotation_euler", frame=fr)

        r4a_mach.rotation_euler = (-0.28 * (fr - 1681), 0.0, 0.0)
        r4a_mach.keyframe_insert(data_path="rotation_euler", frame=fr)

    _set_action_interp(r4a_root, ("location",), interp="LINEAR")
    _set_hierarchy_visibility(r4a_root, [(1681, 1875)], total_frames=total_frames)

    return {
        "stage4a_rifle_root": r4a_root,
        "stage4a_rifle_bullet": r4a_bullet,
        "stage4a_mach_cone": r4a_mach,
        "stage4a_vortex_rings": r4a_rings,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 6. Stage 4B: `5.56mm` AR500 Steel Hit + 48 Razor-Sharp Upward Spall Shards (f=1876..2070)
# ─────────────────────────────────────────────────────────────────────────────

def _build_spall_shard_bmesh(seed_idx: int, mat_count: int = 2) -> bmesh.types.BMesh:
    """
    Build a deterministic razor-sharp jagged flat metallic spall shard (copper/lead/glowing edge)
    with crisp polygonal facets so specular highlights glint violently in 4K motion blur.
    """
    bm = bmesh.new()
    # Deterministic pseudo-random aspect ratio (thin razor blade/flake silhouette)
    h1 = math.sin(seed_idx * 12.9898 + 1.23) * 43758.5453
    r1 = h1 - math.floor(h1)
    h2 = math.sin(seed_idx * 78.233 + 4.56) * 43758.5453
    r2 = h2 - math.floor(h2)
    h3 = math.sin(seed_idx * 39.425 + 7.89) * 43758.5453
    r3 = h3 - math.floor(h3)

    # Shard size ~5mm..13mm long, razor-thin 1.2..2.6mm thick
    len_z = 0.0055 + 0.0078 * r1
    wid_y = 0.0024 + 0.0046 * r2
    thk_x = 0.0009 + 0.0014 * r3

    # 6-point jagged shard polygon extruded along X with tapered razor edges
    n_pts = 6
    pts_front: list[bmesh.types.BMVert] = []
    pts_back: list[bmesh.types.BMVert] = []
    for k in range(n_pts):
        ang = 2.0 * math.pi * k / n_pts + 0.35 * math.sin(seed_idx * 3.1 + k * 2.3)
        jag = 0.58 + 0.62 * abs(math.sin(seed_idx * 5.7 + k * 1.9))
        yy = math.cos(ang) * wid_y * jag
        zz = math.sin(ang) * len_z * jag
        t_local = thk_x * (0.35 if k % 2 == 0 else 1.0)
        pts_front.append(bm.verts.new((+0.5 * t_local, yy, zz)))
        pts_back.append(bm.verts.new((-0.5 * t_local, yy * 0.82, zz * 0.88)))

    f_fr = bm.faces.new(pts_front)
    f_bk = bm.faces.new(list(reversed(pts_back)))
    f_fr.material_index = 0
    f_bk.material_index = 0
    f_fr.smooth = False
    f_bk.smooth = False

    for k in range(n_pts):
        kn = (k + 1) % n_pts
        fq = bm.faces.new((pts_front[k], pts_back[k], pts_back[kn], pts_front[kn]))
        # Give glowing molten edges to a fraction of the jagged faces when mat_count > 1!
        fq.material_index = 1 if (mat_count > 1 and (k + seed_idx) % 3 == 0) else 0
        fq.smooth = False

    return bm


def _build_stage4b_556_and_steel_spall(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Stage 4B (`STAGE4_STEEL_ORIGIN = (75.00, +0.90, 1.35)`, `f=1876..2070`):
      - Second `5.56mm` M855 green-tip round slamming angled raw AR500 steel at `EV["steel_spall_hit"]=1944`
        along `C.stage4b_556_x_at(f)` -> instantly flattens/splashes (`f=1944..1954`) and detonates into:
      - **48 razor-sharp glowing copper/lead spall fragments** (`Stage4B_SpallShard_00..47`) driven by
        `C.stage4b_spall_progress_at(f)`, spraying violently **UPWARD (`+Z`)** along the slightly angled
        steel plate plane straight past the witness ballistic mannequin's neck/chin
        (`STAGE4_MANNEQUIN_NECK_WORLD = (75.02, 0.90, 1.56)`) right at `EV["steel_spall_neck_pass"]=1992`!
      - **32 elongated fiery spark streaks** (`Stage4B_SpallSpark_00..31`) + incandescent impact splash flash
        (`Stage4B_SpallFlash`, `f=1944..1956`) lighting the AR500 strike zone!
    """
    mat_copper = _mat(mats, "copper_jacket", rgba=(0.82, 0.42, 0.18, 1.0), metallic=0.96, roughness=0.20)
    mat_green = _mat(mats, "rifle_green_tip", rgba=(0.04, 0.56, 0.16, 1.0), metallic=0.12, roughness=0.24, coat=0.75)
    mat_lead = _mat(mats, "lead_core", rgba=(0.36, 0.38, 0.41, 1.0), metallic=0.88, roughness=0.42)
    mat_vortex = _mat(
        mats,
        "vortex_cyan",
        rgba=(0.18, 0.88, 1.00, 1.0),
        roughness=0.15,
        emission_rgba=(0.12, 0.85, 1.00, 1.0),
        emission_strength=6.5,
        shadow_bypass=True,
    )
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
        emission_strength=26.0,
        shadow_bypass=True,
    )

    sx, sy, sz = C.STAGE4_STEEL_ORIGIN
    f_hit = C.EV["steel_spall_hit"]         # 1944
    f_neck = C.EV["steel_spall_neck_pass"]  # 1992

    # ── A. Incoming 5.56mm M855 Projectile (`f=1876..1954`) ──
    r4b_root = _create_empty("Stage4B_Rifle556_Root", col, location=(C.stage4b_556_x_at(1876), sy, sz), size=0.04)
    bm_j, L_4b, _rmax_4b = _build_556_m855_bmesh(scale=2.4, radial_segs=48, axial_steps=28)
    r4b_bullet = _create_mesh_obj(
        "Stage4B_Rifle556_Bullet",
        bm_j,
        col,
        [mat_copper, mat_green, mat_lead],
        parent=r4b_root,
        smooth=True,
    )
    r4b_bullet.shape_key_add(name="Basis", from_mix=False)
    sk_splash = r4b_bullet.shape_key_add(name="SteelSplash", from_mix=False)
    for idx, v in enumerate(r4b_bullet.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        s = C.clamp(1.0 + x / L_4b, 0.0, 1.0)
        # Violently pancakes & flares radially against the hard AR500 steel face
        fl = 1.0 + 1.85 * (s ** 1.1)
        sk_splash.data[idx].co = Vector((x * 0.14, y * fl, z * fl))

    r4b_mach = _create_open_mach_cone(
        "Stage4B_MachCone",
        col,
        mat_vortex,
        ring_specs=[
            (-0.005, 0.0044, 0.04),
            (-0.034, 0.0120, 0.10),
            (-0.088, 0.0220, 0.16),
            (-0.168, 0.0340, 0.20),
        ],
        radial_segs=28,
        rib_count=8,
        parent=r4b_root,
    )

    for fr in sorted(set(list(range(1876, f_hit, 4)) + list(range(f_hit, f_hit + 11)))):
        r4b_root.location = (C.stage4b_556_x_at(fr), sy, sz)
        r4b_root.keyframe_insert(data_path="location", frame=fr)
        r4b_bullet.rotation_euler = (1.15 * (fr - 1876), 0.0, 0.0)
        r4b_bullet.keyframe_insert(data_path="rotation_euler", frame=fr)
        r4b_mach.rotation_euler = (-0.25 * (fr - 1876), 0.0, 0.0)
        r4b_mach.keyframe_insert(data_path="rotation_euler", frame=fr)

        if fr <= f_hit:
            sk_splash.value = 0.0
            r4b_bullet.scale = (1.0, 1.0, 1.0)
            r4b_mach.scale = (1.0, 1.0, 1.0)
        else:
            u = C.clamp((fr - f_hit) / 8.0)
            sk_splash.value = C.smoothstep(u)
            r4b_bullet.scale = (max(0.10, 1.0 - 0.88 * u), 1.0 + 0.95 * u, 1.0 + 0.95 * u)
            r4b_mach.scale = (max(0.05, 1.0 - 0.92 * u), 1.0 + 0.8 * u, 1.0 + 0.8 * u)
        sk_splash.keyframe_insert(data_path="value", frame=fr)
        r4b_bullet.keyframe_insert(data_path="scale", frame=fr)
        r4b_mach.keyframe_insert(data_path="scale", frame=fr)

    _set_action_interp(r4b_root, ("location",), interp="LINEAR")
    _set_visibility_windows(r4b_root, [(1876, f_hit + 10)], total_frames=total_frames)
    _set_visibility_windows(r4b_bullet, [(1876, f_hit + 10)], total_frames=total_frames)
    _set_visibility_windows(r4b_mach, [(1876, f_hit + 6)], total_frames=total_frames)

    # ── B. Incandescent AR500 Strike Splash Flash (`f=1944..1956`) ──
    spall_root = _create_empty("Stage4B_SpallSpray_Root", col, location=(sx - 0.002, sy, sz), size=0.04)

    bm_sf = bmesh.new()
    sf_segs = 32
    sf_rings = []
    # Open starburst splash disc flattened tightly along the steel strike face (YZ plane, biased upward +Z)
    for r_sf, x_sf, jag_a in [(0.004, -0.001, 0.05), (0.022, -0.004, 0.28), (0.048, -0.007, 0.45), (0.072, -0.009, 0.55)]:
        ring = []
        for i in range(sf_segs):
            ang = 2.0 * math.pi * i / sf_segs
            # Bias splash upward (+Z = sin(ang) > 0) along plate!
            up_bias = 1.0 + 0.55 * max(0.0, math.sin(ang))
            jag = 1.0 + jag_a * (0.6 * math.cos(9.0 * ang) + 0.4 * math.sin(13.0 * ang + 0.8))
            rr = r_sf * jag * up_bias
            ring.append(bm_sf.verts.new((x_sf, rr * math.cos(ang), rr * math.sin(ang))))
        sf_rings.append(ring)
    for k in range(len(sf_rings) - 1):
        ra, rb = sf_rings[k], sf_rings[k + 1]
        for i in range(sf_segs):
            ni = (i + 1) % sf_segs
            f = bm_sf.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = 0
            f.smooth = True

    spall_flash = _create_mesh_obj(
        "Stage4B_SpallFlash",
        bm_sf,
        col,
        [mat_flame],
        parent=spall_root,
        smooth=True,
        visible_shadow=False,
    )
    for fr in range(f_hit, f_hit + 13):
        u = (fr - f_hit) / 12.0
        sc = (0.35 + 1.35 * math.sin(min(1.0, u * 1.45) * math.pi * 0.5)) * (1.0 - 0.72 * (u ** 1.8))
        spall_flash.scale = (max(0.15, sc), max(0.15, sc), max(0.15, sc * 1.20))
        spall_flash.rotation_euler = (0.35 * u, 0.0, 0.0)
        spall_flash.keyframe_insert(data_path="scale", frame=fr)
        spall_flash.keyframe_insert(data_path="rotation_euler", frame=fr)
    _set_visibility_windows(spall_flash, [(f_hit, f_hit + 12)], total_frames=total_frames)

    # ── C. 48 Razor-Sharp Glowing Copper/Lead Spall Fragments Spraying Violently UPWARD (+Z) ──
    # Match exact +9° AR500 strike-plate tilt (`tan(9°) = 0.1584`) with -5mm front-of-plate clearance
    # so spall skims cleanly across the strike face (zero steel clipping!) straight past the witness chin/neck!
    plate_slope_x_per_z = math.tan(math.radians(9.0))

    spall_shards: list[bpy.types.Object] = []
    sample_spall_frames = sorted(
        set(
            list(range(f_hit, f_hit + 18, 2))
            + list(range(f_hit + 18, f_neck + 24, 3))
            + list(range(f_neck + 24, 2071, 5))
            + [f_hit, f_neck, 2060, 2070]
        )
    )

    for idx in range(48):
        # Deterministic pseudo-random values per shard
        u1 = ((idx * 37 + 11) % 48) / 47.0
        u2 = ((idx * 19 + 5) % 48) / 47.0
        u3 = ((idx * 53 + 23) % 48) / 47.0

        # Alternate copper jacket + molten edge, lead core + molten edge, and incandescent hot shards
        if idx % 3 == 0:
            shard_mats = [mat_copper, mat_spark]
        elif idx % 3 == 1:
            shard_mats = [mat_lead, mat_spark]
        else:
            shard_mats = [mat_spark, mat_copper]

        bm_sh = _build_spall_shard_bmesh(idx, mat_count=2)
        sh_obj = _create_mesh_obj(
            f"Stage4B_SpallShard_{idx:02d}",
            bm_sh,
            col,
            shard_mats,
            parent=spall_root,
            smooth=False,
        )

        # 38 of 48 shards blast violently UPWARD (+Z) past the witness neck/chin; 10 splash laterally/downward
        if idx < 38:
            # Upward lethal fan: angle around +Z in YZ plane (-32°..+32°, core concentrated ±14° toward neck!)
            fan_norm = (idx / 37.0) * 2.0 - 1.0  # -1 .. +1
            fan_ang = (0.24 * fan_norm + 0.32 * (fan_norm ** 3))  # Concentrated core + wide lethal edge
            # Speed tuned so main wave crosses Z=1.56 (dz=+0.21m) right at f=1992 (p=0.414)!
            speed_m = 0.44 + 0.22 * u1
            dy_max = speed_m * math.sin(fan_ang)
            dz_max = speed_m * math.cos(fan_ang)
            # Skim strictly in front of the +9° AR500 strike face (`-0.005..-0.022m` clearance -> zero clipping!)
            dx_max = plate_slope_x_per_z * dz_max - (0.005 + 0.017 * u2)
        else:
            # Authentic secondary side/downward splash along plate face
            side_sign = 1.0 if idx % 2 == 0 else -1.0
            ang_side = math.radians(100.0 + 70.0 * u1) * side_sign
            speed_m = 0.26 + 0.16 * u2
            dy_max = speed_m * math.sin(ang_side)
            dz_max = speed_m * math.cos(ang_side)
            dx_max = -0.016 - 0.024 * u3

        wx_rot = (22.0 + 30.0 * u1) * (1.0 if idx % 2 == 0 else -1.0)
        wy_rot = (18.0 + 28.0 * u2) * (1.0 if idx % 3 == 0 else -1.0)
        wz_rot = (25.0 + 32.0 * u3) * (1.0 if idx % 5 == 0 else -1.0)

        for fr in sample_spall_frames:
            p = C.stage4b_spall_progress_at(fr)
            # High-initial-velocity explosive burst easing slightly with aerodynamic drag
            e = 0.72 * p + 0.28 * (1.0 - (1.0 - p) ** 1.8)
            dt_s = max(0.0, (fr - f_hit) / float(C.FPS))
            lx = dx_max * e
            ly = dy_max * e
            lz = dz_max * e - 0.25 * dt_s * dt_s  # Subtle gravity arc on slow-mo timescale
            sh_obj.location = (lx, ly, lz)
            sh_obj.rotation_euler = (wx_rot * dt_s, wy_rot * dt_s, wz_rot * dt_s)
            sh_obj.keyframe_insert(data_path="location", frame=fr)
            sh_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

        _set_visibility_windows(sh_obj, [(f_hit, 2070)], total_frames=total_frames)
        spall_shards.append(sh_obj)

    # ── D. 32 Elongated Fiery Spark Streaks Whipping Upward Past Witness Mannequin Neck (`f=1944..2058`) ──
    spall_sparks: list[bpy.types.Object] = []
    for idx in range(32):
        u1 = ((idx * 29 + 7) % 32) / 31.0
        u2 = ((idx * 17 + 13) % 32) / 31.0
        fan_norm = (idx / 31.0) * 2.0 - 1.0
        fan_ang = 0.28 * fan_norm + 0.34 * (fan_norm ** 3)
        speed_m = 0.52 + 0.28 * u1
        dy_max = speed_m * math.sin(fan_ang)
        dz_max = speed_m * math.cos(fan_ang)
        dx_max = plate_slope_x_per_z * dz_max - (0.004 + 0.014 * u2)

        dir_v = Vector((dx_max, dy_max, dz_max)).normalized()
        streak_len = 0.022 + 0.028 * u2
        r_sp = 0.00075 + 0.00050 * (idx % 3) * 0.5

        bm_sk = bmesh.new()
        res = bmesh.ops.create_cone(
            bm_sk,
            cap_ends=True,
            cap_tris=False,
            segments=6,
            radius1=r_sp * 0.18,
            radius2=r_sp,
            depth=streak_len,
        )
        rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(dir_v).to_matrix().to_4x4()
        bmesh.ops.transform(bm_sk, matrix=rot_q, verts=res["verts"])
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = 0

        sk_obj = _create_mesh_obj(
            f"Stage4B_SpallSpark_{idx:02d}",
            bm_sk,
            col,
            [mat_spark],
            parent=spall_root,
            smooth=True,
            visible_shadow=False,
        )
        for fr in sample_spall_frames:
            if fr > 2058:
                continue
            p = C.stage4b_spall_progress_at(fr)
            e = 0.65 * p + 0.35 * (1.0 - (1.0 - p) ** 2.1)
            sk_obj.location = (dx_max * e, dy_max * e, dz_max * e)
            # Streak elongates dynamically at launch then burns out cleanly
            s_len = (0.35 + 1.15 * math.sin(min(1.0, p * 1.6) * math.pi * 0.5)) * max(0.10, 1.0 - 0.85 * (p ** 1.9))
            sk_obj.scale = (s_len, s_len, s_len)
            sk_obj.keyframe_insert(data_path="location", frame=fr)
            sk_obj.keyframe_insert(data_path="scale", frame=fr)

        _set_visibility_windows(sk_obj, [(f_hit, 2058)], total_frames=total_frames)
        spall_sparks.append(sk_obj)

    _set_visibility_windows(spall_root, [(f_hit, 2070)], total_frames=total_frames)

    return {
        "stage4b_rifle_root": r4b_root,
        "stage4b_rifle_bullet": r4b_bullet,
        "stage4b_spall_root": spall_root,
        "stage4b_spall_flash": spall_flash,
        "stage4b_spall_shards": spall_shards,
        "stage4b_spall_sparks": spall_sparks,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 7. Stage 4C: CLIMAX `5.56mm` Level IV SiC Ceramic Dwell, Tip Erosion & Shatter (f=2071..2520)
# ─────────────────────────────────────────────────────────────────────────────

def _build_stage4c_556_ceramic_dwell_and_shatter(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Stage 4C (`STAGE4_CERAMIC_ORIGIN = (75.00, -0.95, 1.35)`, `f=2071..2520`, Beat 6 CLIMAX):
      - Third `5.56mm` NATO M855 Green-Tip round (`2.6x` macro scale) + internal hardened steel
        penetrator core + 6 wavy hollow cyan vortex rings (`vortex_cyan`) approaching along
        `C.stage4c_556_x_at(f)` with dramatic 0.08x bullet-time slowdown into `f=2160..2178`.
      - Phase 1 — **Dwell & Tip Erosion (`EV["ceramic_dwell_start"]=2148 .. EV["ceramic_shatter_hit"]=2178`)**:
        Driven by `C.stage4c_dwell_factor_at(f)`:
          * Shape Key `"DwellBlunt"` grinds the pointed green tip flat into a mushroomed anvil
            at `X = 75.000` while peeling back the copper shoulder.
          * `Stage4C_DwellPlasma_Root` erupts a blazing white-hot plasma contact corona +
            36 tight radial plasma dwell spark streaks right at the SiC strike interface!
      - Phase 2 — **Voronoi Shatter & Pulverized Catch (`EV["ceramic_shatter_hit"]=2178 .. EV["uhmwpe_catch_peak"]=2280`)**:
        * Shape Key `"ShatterCrush"` + axial crush (`scale_x: 1.0 -> 0.26`) strips the copper
          jacket, exposing the blunted steel penetrator core, and launches 24 pulverized
          copper/lead/steel fragments that arrest cleanly inside the UHMWPE catcher (`X <= 75.028`)!
    """
    mat_copper = _mat(mats, "copper_jacket", rgba=(0.82, 0.42, 0.18, 1.0), metallic=0.96, roughness=0.20)
    mat_green = _mat(mats, "rifle_green_tip", rgba=(0.04, 0.56, 0.16, 1.0), metallic=0.12, roughness=0.24, coat=0.75)
    mat_lead = _mat(mats, "lead_core", rgba=(0.36, 0.38, 0.41, 1.0), metallic=0.88, roughness=0.42)
    mat_steel = _mat(mats, "glock_ndlc_steel", rgba=(0.35, 0.38, 0.42, 1.0), metallic=0.96, roughness=0.18)
    mat_vortex = _mat(
        mats,
        "vortex_cyan",
        rgba=(0.18, 0.88, 1.00, 1.0),
        roughness=0.15,
        emission_rgba=(0.12, 0.85, 1.00, 1.0),
        emission_strength=6.5,
        shadow_bypass=True,
    )
    mat_spark = _mat(
        mats,
        "spark_amber",
        rgba=(1.0, 0.78, 0.25, 1.0),
        roughness=0.1,
        emission_rgba=(1.0, 0.68, 0.16, 1.0),
        emission_strength=26.0,
        shadow_bypass=True,
    )
    mat_plasma = _fallback_plasma_material()

    sx, sy, sz = C.STAGE4_CERAMIC_ORIGIN
    f_dwell = C.EV["ceramic_dwell_start"]  # 2148
    f_sil = C.EV["bgm_silence_start"]      # 2160
    f_hit = C.EV["ceramic_shatter_hit"]    # 2178
    f_catch = C.EV["uhmwpe_catch_peak"]    # 2280

    scale_fac = 2.6
    r4c_root = _create_empty("Stage4C_Rifle556_Root", col, location=(C.stage4c_556_x_at(2071), sy, sz), size=0.04)

    # ── A. Outer M855 Jacket w/ Dual Shape Keys (`"DwellBlunt"` + `"ShatterCrush"`) ──
    bm_j, L_4c, r_max_4c = _build_556_m855_bmesh(scale=scale_fac, radial_segs=56, axial_steps=32)
    r4c_jacket = _create_mesh_obj(
        "Stage4C_Rifle556_Jacket",
        bm_j,
        col,
        [mat_copper, mat_green, mat_lead],
        parent=r4c_root,
        smooth=True,
    )

    r4c_jacket.shape_key_add(name="Basis", from_mix=False)
    sk_dwell = r4c_jacket.shape_key_add(name="DwellBlunt", from_mix=False)
    sk_crush = r4c_jacket.shape_key_add(name="ShatterCrush", from_mix=False)

    for idx, v in enumerate(r4c_jacket.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        s = C.clamp(1.0 + x / L_4c, 0.0, 1.0)
        r = math.hypot(y, z)
        ang = math.atan2(z, y)

        # 1. `"DwellBlunt"`: grinds the sharp green tip flat at X = -0.003..0.000 & flares tip rim!
        if s > 0.62:
            u_d = (s - 0.62) / 0.38
            # Flattens front 38% right onto the hard SiC ceramic face!
            x_d = -0.38 * L_4c * (1.0 - 0.86 * (u_d ** 0.70))
            fl_d = 1.0 + 0.58 * (u_d ** 0.85) * (0.82 + 0.18 * math.cos(6.0 * ang))
            if r > 1e-4:
                r_d = max(r * fl_d, r_max_4c * 0.78 * (1.0 - 0.85 * (u_d ** 2.2)))
                y_d, z_d = r_d * math.cos(ang), r_d * math.sin(ang)
            else:
                y_d, z_d = y, z
            sk_dwell.data[idx].co = Vector((x_d, y_d, z_d))
        else:
            sk_dwell.data[idx].co = Vector((x, y, z))

        # 2. `"ShatterCrush"`: violently shreds & splays jacket petals radially into ceramic cone!
        if s > 0.25 and r > 1e-4:
            u_c = (s - 0.25) / 0.75
            shred = 1.0 + 0.68 * (u_c ** 1.15) * (0.62 + 0.38 * math.cos(5.0 * ang + 0.4 * math.sin(2.0 * ang)))
            sk_crush.data[idx].co = Vector((x * (1.0 - 0.42 * u_c), y * shred, z * shred))
        else:
            sk_crush.data[idx].co = Vector((x, y, z))

    # ── B. Internal Hardened Steel Penetrator Core (`visible as green tip erodes!`) ──
    bm_core = bmesh.new()
    core_profile = [
        (-0.50 * L_4c, 0.0002),
        (-0.50 * L_4c, 0.62 * r_max_4c),
        (-0.26 * L_4c, 0.62 * r_max_4c),
        (-0.08 * L_4c, 0.30 * r_max_4c),
        (-0.015 * L_4c, 0.0005 * scale_fac),
    ]
    c_segs = 28
    c_rings = []
    for cx, cr in core_profile:
        c_rings.append([
            bm_core.verts.new((cx, cr * math.cos(2.0 * math.pi * i / c_segs), cr * math.sin(2.0 * math.pi * i / c_segs)))
            for i in range(c_segs)
        ])
    for k in range(len(c_rings) - 1):
        ra, rb = c_rings[k], c_rings[k + 1]
        for i in range(c_segs):
            ni = (i + 1) % c_segs
            f = bm_core.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = 0
            f.smooth = True
    bm_core.faces.new(c_rings[-1]).material_index = 0

    r4c_core = _create_mesh_obj(
        "Stage4C_Rifle556_SteelCore",
        bm_core,
        col,
        [mat_steel],
        parent=r4c_root,
        smooth=True,
    )

    # ── C. 6 Spaced Wavy Hollow Cyan Vortex Tori (outer ring reaches bokeh foreground!) ──
    vortex_specs = [
        (-0.044, 0.019, 0.0020, 0.0024, 0.0028, 5, 0.0),
        (-0.096, 0.032, 0.0024, 0.0040, 0.0042, 6, 1.0),
        (-0.158, 0.050, 0.0029, 0.0062, 0.0056, 5, 2.1),
        (-0.232, 0.076, 0.0034, 0.0090, 0.0074, 7, 3.2),
        (-0.320, 0.112, 0.0040, 0.0128, 0.0098, 6, 4.3),
        (-0.422, 0.162, 0.0048, 0.0180, 0.0125, 8, 5.4),
    ]
    r4c_rings: list[bpy.types.Object] = []
    f_vortex_end = 2212

    for idx, (dx, maj_r, min_r, war, wax, wf, ph) in enumerate(vortex_specs):
        r_obj = _create_wavy_vortex_ring(
            f"Stage4C_VortexRing_{idx}",
            col,
            mat_vortex,
            major_r=maj_r,
            minor_r=min_r,
            wave_amp_r=war,
            wave_amp_x=wax,
            wave_freq=wf,
            phase=ph,
            major_segs=64,
            minor_segs=14,
            parent=r4c_root,
            location=(dx, 0.0, 0.0),
        )
        dir_s = 1.0 if idx % 2 == 0 else -1.0
        v_frames = sorted(
            set(
                list(range(2071, f_dwell, 6))
                + list(range(f_dwell, f_vortex_end + 1, 3))
                + [f_dwell, f_sil, f_hit, f_vortex_end]
            )
        )
        for fr in v_frames:
            if fr <= f_hit:
                sc = 1.0 + 0.05 * math.sin(0.14 * (fr - 2071) + idx)
                r_obj.scale = (1.0, sc, sc)
                r_obj.location = (dx, 0.0, 0.0)
                r_obj.rotation_euler = (dir_s * 0.16 * (fr - 2071), 0.0, 0.0)
            else:
                u = (fr - f_hit) / float(f_vortex_end - f_hit)
                sc_rad = 1.0 + 1.45 * C.smoothstep(u)
                sc_x = max(0.08, 1.0 - 0.86 * u)
                r_obj.scale = (sc_x, sc_rad, sc_rad)
                r_obj.location = (dx * (1.0 - 0.55 * u), 0.0, 0.0)
                r_obj.rotation_euler = (dir_s * (0.16 * (f_hit - 2071) + 0.05 * (fr - f_hit)), 0.0, 0.0)
            r_obj.keyframe_insert(data_path="scale", frame=fr)
            r_obj.keyframe_insert(data_path="location", frame=fr)
            r_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        _set_visibility_windows(r_obj, [(2071, f_vortex_end)], total_frames=total_frames)
        r4c_rings.append(r_obj)

    # ── D. Tight Ring of White-Hot Plasma Dwell Sparks (`f=2148..2215`, driven by `stage4c_dwell_factor_at`) ──
    dwell_root = _create_empty("Stage4C_DwellPlasma_Root", col, location=(sx - 0.001, sy, sz), size=0.04)

    # D1. Blazing white-hot radial plasma corona torus right at the SiC dwell contact point
    bm_cor = bmesh.new()
    c_maj = 36
    c_min = 12
    c_ring_grid = []
    for i in range(c_maj):
        u = 2.0 * math.pi * i / c_maj
        jag = 1.0 + 0.24 * math.cos(7.0 * u) + 0.14 * math.sin(11.0 * u + 0.6)
        r_maj = 0.0115 * jag
        r_tub = 0.0028 * (0.85 + 0.25 * math.sin(5.0 * u))
        ring = []
        for j in range(c_min):
            v = 2.0 * math.pi * j / c_min
            rr = r_maj + r_tub * math.cos(v)
            xx = -0.0015 + r_tub * 0.65 * math.sin(v)
            ring.append(bm_cor.verts.new((xx, rr * math.cos(u), rr * math.sin(u))))
        c_ring_grid.append(ring)
    for i in range(c_maj):
        ra, rb = c_ring_grid[i], c_ring_grid[(i + 1) % c_maj]
        for j in range(c_min):
            jn = (j + 1) % c_min
            f = bm_cor.faces.new((ra[j], rb[j], rb[jn], ra[jn]))
            f.material_index = 0
            f.smooth = True

    dwell_corona = _create_mesh_obj(
        "Stage4C_DwellPlasmaCorona",
        bm_cor,
        col,
        [mat_plasma],
        parent=dwell_root,
        smooth=True,
        visible_shadow=False,
    )

    # D2. 36 Tight Radial White-Hot Plasma Erosion Sparks spraying outward in the YZ strike plane!
    bm_dsp = bmesh.new()
    for i in range(36):
        ang = 2.0 * math.pi * i / 36.0 + 0.11 * math.sin(i * 3.7)
        u_r = ((i * 17 + 5) % 36) / 35.0
        rad_start = 0.009 + 0.014 * u_r
        s_len = 0.016 + 0.032 * (((i * 11 + 3) % 36) / 35.0)
        # Radial outward + slight rearward (-X) erosion splash off 2,800 HV SiC face!
        back_tilt = -0.22 - 0.26 * (i % 4) / 3.0
        dir_v = Vector((back_tilt, math.cos(ang), math.sin(ang))).normalized()
        center = Vector((-0.002, math.cos(ang) * rad_start, math.sin(ang) * rad_start)) + dir_v * (0.45 * s_len)
        r_sp = 0.00055 + 0.00040 * (i % 2)
        res = bmesh.ops.create_cone(
            bm_dsp,
            cap_ends=True,
            cap_tris=False,
            segments=6,
            radius1=r_sp * 0.15,
            radius2=r_sp,
            depth=s_len,
        )
        rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(dir_v).to_matrix().to_4x4()
        bmesh.ops.transform(bm_dsp, matrix=Matrix.Translation(center) @ rot_q, verts=res["verts"])
        m_i = 0 if (i % 3 != 0) else 1  # 2/3 white-hot plasma + 1/3 incandescent amber erosion sparks
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = m_i

    dwell_sparks = _create_mesh_obj(
        "Stage4C_DwellPlasmaSparks",
        bm_dsp,
        col,
        [mat_plasma, mat_spark],
        parent=dwell_root,
        smooth=True,
        visible_shadow=False,
    )

    f_dwell_end = 2215
    for fr in range(f_dwell, f_dwell_end + 1, 2):
        df = C.stage4c_dwell_factor_at(fr)
        flicker = 0.90 + 0.18 * math.sin((fr - f_dwell) * 1.45)
        sc_cor = max(0.05, df * (1.10 + 0.25 * flicker))
        dwell_corona.scale = (sc_cor, sc_cor, sc_cor)
        dwell_corona.rotation_euler = (0.32 * (fr - f_dwell), 0.0, 0.0)
        dwell_corona.keyframe_insert(data_path="scale", frame=fr)
        dwell_corona.keyframe_insert(data_path="rotation_euler", frame=fr)

        # Sparks expand rapidly during dwell and flare widest right at ceramic shatter!
        burst = 0.35 + 1.25 * df + (0.45 * C.smoothstep((fr - f_hit) / 28.0) if fr > f_hit else 0.0)
        dwell_sparks.scale = (max(0.05, burst * df), max(0.05, burst * df), max(0.05, burst * df))
        dwell_sparks.rotation_euler = (-0.28 * (fr - f_dwell), 0.0, 0.0)
        dwell_sparks.keyframe_insert(data_path="scale", frame=fr)
        dwell_sparks.keyframe_insert(data_path="rotation_euler", frame=fr)

    _set_visibility_windows(dwell_root, [(f_dwell, f_dwell_end)], total_frames=total_frames)
    _set_visibility_windows(dwell_corona, [(f_dwell, f_dwell_end)], total_frames=total_frames)
    _set_visibility_windows(dwell_sparks, [(f_dwell, f_dwell_end)], total_frames=total_frames)

    # ── E. 24 Pulverized Bullet Copper/Lead/Steel Fragments Arresting Inside UHMWPE (`f=2178..2520`) ──
    pulv_root = _create_empty("Stage4C_PulverizedFrags_Root", col, location=(sx + 0.002, sy, sz), size=0.04)
    pulv_frags: list[bpy.types.Object] = []
    pulv_frames = sorted(
        set(
            list(range(f_hit, f_hit + 24, 2))
            + list(range(f_hit + 24, f_catch + 1, 4))
            + [f_hit, f_catch, 2520]
        )
    )
    for idx in range(24):
        u1 = ((idx * 19 + 3) % 24) / 23.0
        u2 = ((idx * 11 + 7) % 24) / 23.0
        ang = 2.0 * math.pi * idx / 24.0 + 0.18 * math.sin(idx * 2.1)

        if idx % 3 == 0:
            p_mats = [mat_copper, mat_spark]
        elif idx % 3 == 1:
            p_mats = [mat_lead, mat_copper]
        else:
            p_mats = [mat_steel, mat_spark]

        bm_pf = _build_spall_shard_bmesh(idx + 100, mat_count=2)
        bmesh.ops.scale(bm_pf, vec=Vector((0.72, 0.72, 0.72)), verts=list(bm_pf.verts))
        pf_obj = _create_mesh_obj(
            f"Stage4C_PulvFrag_{idx:02d}",
            bm_pf,
            col,
            p_mats,
            parent=pulv_root,
            smooth=False,
        )

        # Fragments expand forward into the 60° SiC fracture cone and STOP DEAD inside UHMWPE (`dx <= 0.025m`)!
        dx_stop = 0.008 + 0.017 * u1
        rad_stop = 0.016 + 0.036 * u2
        dy_stop = rad_stop * math.cos(ang)
        dz_stop = rad_stop * math.sin(ang)
        rx_f = (14.0 + 22.0 * u1) * (1.0 if idx % 2 == 0 else -1.0)
        ry_f = (12.0 + 18.0 * u2) * (1.0 if idx % 3 == 0 else -1.0)

        for fr in pulv_frames:
            u = C.smootherstep(C.clamp((fr - f_hit) / float(f_catch - f_hit)))
            pf_obj.location = (dx_stop * u, dy_stop * u, dz_stop * u)
            pf_obj.rotation_euler = (rx_f * u * 0.45, ry_f * u * 0.45, ang * 0.3 * u)
            pf_obj.keyframe_insert(data_path="location", frame=fr)
            pf_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        _set_visibility_windows(pf_obj, [(f_hit, 2520)], total_frames=total_frames)
        pulv_frags.append(pf_obj)
    _set_visibility_windows(pulv_root, [(f_hit, 2520)], total_frames=total_frames)

    # ── F. Animate Stage 4C Rifle Trajectory, 0.08x Slow-Mo Spin, Dwell Erosion & Shatter Crush ──
    spin_ang = 0.0
    spin_map: dict[int, float] = {2071: 0.0}
    for fr in range(2072, 2521):
        if fr < f_dwell:
            omega = 0.85
        elif fr <= f_hit:
            # Dramatic 0.08x slow-mo during dwell & 320ms BGM silence (f=2160..2178)
            u = (fr - f_dwell) / float(f_hit - f_dwell)
            omega = 0.85 * (1.0 - 0.82 * C.smoothstep(u))
        else:
            u = C.clamp((fr - f_hit) / 28.0)
            omega = 0.15 * ((1.0 - u) ** 2.2)
        spin_ang += omega
        spin_map[fr] = spin_ang

    sample_frames = sorted(
        set(
            list(range(2071, f_dwell, 4))
            + list(range(f_dwell, f_hit + 36, 2))
            + list(range(f_hit + 36, f_catch + 1, 4))
            + list(range(f_catch, 2521, 10))
            + [2071, f_dwell, f_sil, f_hit, f_catch, 2520]
        )
    )
    for fr in sample_frames:
        r4c_root.location = (C.stage4c_556_x_at(fr), sy, sz)
        r4c_root.keyframe_insert(data_path="location", frame=fr)

        # Phase 1: Dwell tip blunting driven directly by `C.stage4c_dwell_factor_at(f)` (locks at 1.0 after hit!)
        if fr < f_dwell:
            dwell_v = 0.0
        elif fr <= f_hit:
            dwell_v = C.clamp(C.stage4c_dwell_factor_at(fr))
        else:
            dwell_v = 1.0

        # Phase 2: Shatter crush & erosion at `EV["ceramic_shatter_hit"] = 2178`
        if fr <= f_hit:
            crush_v = 0.0
            sx_j = 1.0 - 0.14 * dwell_v
            syz_j = 1.0 + 0.12 * dwell_v
            sx_c = 1.0 - 0.10 * dwell_v
            syz_c = 1.0 + 0.06 * dwell_v
            cx_off = 0.002 * dwell_v
        else:
            u_c = C.smootherstep(C.clamp((fr - f_hit) / 36.0))
            crush_v = u_c
            sx_j = 0.86 - 0.60 * u_c      # Compresses cleanly down to 0.26x crushed remnant
            syz_j = 1.12 + 0.38 * u_c     # Flares radially to 1.50x
            sx_c = 0.90 - 0.42 * u_c      # Hardened steel penetrator blunts & arrests inside UHMWPE
            syz_c = 1.06 + 0.22 * u_c
            cx_off = 0.002 + 0.007 * u_c

        r4c_jacket.scale = (sx_j, syz_j, syz_j)
        r4c_jacket.rotation_euler = (spin_map[fr], 0.0, 0.0)
        r4c_jacket.keyframe_insert(data_path="scale", frame=fr)
        r4c_jacket.keyframe_insert(data_path="rotation_euler", frame=fr)

        sk_dwell.value = dwell_v
        sk_dwell.keyframe_insert(data_path="value", frame=fr)
        sk_crush.value = crush_v
        sk_crush.keyframe_insert(data_path="value", frame=fr)

        r4c_core.location = (cx_off, 0.0, 0.0)
        r4c_core.scale = (sx_c, syz_c, syz_c)
        r4c_core.rotation_euler = (spin_map[fr], 0.0, 0.0)
        r4c_core.keyframe_insert(data_path="location", frame=fr)
        r4c_core.keyframe_insert(data_path="scale", frame=fr)
        r4c_core.keyframe_insert(data_path="rotation_euler", frame=fr)

    _set_visibility_windows(r4c_root, [(2071, 2520)], total_frames=total_frames)
    _set_visibility_windows(r4c_jacket, [(2071, 2520)], total_frames=total_frames)
    _set_visibility_windows(r4c_core, [(2071, 2520)], total_frames=total_frames)

    return {
        "stage4c_rifle_root": r4c_root,
        "stage4c_rifle_jacket": r4c_jacket,
        "stage4c_rifle_core": r4c_core,
        "stage4c_vortex_rings": r4c_rings,
        "stage4c_dwell_plasma_root": dwell_root,
        "stage4c_dwell_corona": dwell_corona,
        "stage4c_dwell_sparks": dwell_sparks,
        "stage4c_pulverized_frags": pulv_frags,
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
    Build all hero firearms, spinning ballistic projectiles, Mach/vortex trails,
    3-layer volumetric muzzle FX, progressive mushrooming 9mm slug, AR500 steel
    upward spall spray (48 shards + 32 sparks), and Level IV SiC ceramic dwell
    erosion + pulverized shatter FX across all 4 stages (`2700` frames / `45.0 s`).
    """
    result: dict[str, Any] = {}
    result.update(_build_glock19_hero(col, mats, total_frames=total_frames))
    result.update(_build_stage1_bullet_and_trails(col, mats, total_frames=total_frames))
    result.update(_build_stage3_mushrooming_9mm(col, mats, total_frames=total_frames))
    result.update(_build_stage4a_556_soft_pierce(col, mats, total_frames=total_frames))
    result.update(_build_stage4b_556_and_steel_spall(col, mats, total_frames=total_frames))
    result.update(_build_stage4c_556_ceramic_dwell_and_shatter(col, mats, total_frames=total_frames))
    return result
