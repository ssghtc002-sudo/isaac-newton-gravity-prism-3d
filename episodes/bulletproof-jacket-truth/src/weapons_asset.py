"""
weapons_asset.py — Weapons & Ballistics Assets for `bulletproof-jacket-truth` (V16 Forensic Native-4K)

Exports:
    build_weapons(col, mats: dict, total_frames: int = 1800) -> dict[str, Any]

Includes:
  1. Hero Glock 19 Gen 5 (`STAGE_LAB`, Beats 1 & 6):
     - Multi-part beveled polymer frame (18° Gen-5 grip w/ flat frontstrap, flared magwell,
       inserted magazine baseplate, undercut rectangular trigger guard w/ front grooves,
       3-slot Picatinny accessory rail, ambidextrous slide-stop, mag release, frame pins,
       Safe-Action trigger + central safety blade squeezed f=44..58).
     - Reciprocating nDLC steel slide w/ Gen-5 chamfered bullnose, 6 front + 7 rear real 3D
       serration grooves, open right-side (-Y) ejection port, external extractor claw,
       white U-notch 3-dot tritium sights, animated via `C.glock_slide_travel_m_at(f)`.
     - Tilting Marksman barrel w/ hollow 9.01mm ID muzzle crown & recessed recoil guide rod.
     - Recoil pitch/blowback driven by `C.glock_recoil_offset_at(f)`.
     - 3-layer volumetric muzzle flash (open starburst flame cone, hot amber sparks,
       expanding translucent smoke puff, CONSTANT hidden outside f=57..68).
     - World-space ejecting brass 9x19mm hollow shell casing (`f=62..145`, ~40 rad/s spin).
  2. Beat 1 9mm FMJ Slug + Ribbed Cyan Slipstream + 5 Wavy Vortex Rings (`STAGE_LAB`, f=58..201).
  3. Beat 2 Macro Progressive-Mushrooming 9mm Slug (`STAGE_KEVLAR`, f=301..600):
     - 3.5x macro scale copper-jacketed FMJ w/ exposed lead base, 6 helical rifling lands,
       and real Blender Shape Key `"Mushroom"` compressing X to 0.42x while flaring 6 curled
       petals radially to 1.78x via `C.beat2_bullet_mushroom_at(f)`.
  4. Beat 4 Real CC0 Poly Haven `fish_knife` (`STAGE_KNIFE`, f=901..1200):
     - Auto-oriented strictly along +X with sharp tip anchored to `local X = 0.0`,
       polished blade specular edge for Mode D dark satin rim lighting, driven by
       `C.beat4_knife_tip_x_at(f)`, with full multi-part beveled stainless fallback if offline.
  5. Beat 5 5.56mm NATO M855 Green-Tip Rifle Round + 6 Macro Vortex Tori (`STAGE_CERAMIC`, f=1201..1530):
     - 3.2x macro spitzer boat-tail copper jacket + emerald-green painted tip + internal
       hardened steel penetrator core, crushing/eroding (`scale_x: 1.0 -> 0.25`) on ceramic
       impact at f=1296 (`ceramic_shatter_hit`), trailed by 6 wavy hollow cyan vortex tori.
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

import cc0_assets  # noqa: E402
import jacket_contract as C  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# 0. Blender 5.3 Safe Helpers (Materials BEFORE bm.to_mesh, Slotted FCurves)
# ─────────────────────────────────────────────────────────────────────────────

def _fallback_material(
    name: str,
    rgba: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.4,
    emission_rgba: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
    coat: float = 0.0,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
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
    )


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
    """Blender 5.3 rule: ALWAYS append materials to `mesh.materials` BEFORE `bm.to_mesh(mesh)`."""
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


def _bevel_sharp(
    bm: bmesh.types.BMesh,
    offset: float = 0.0009,
    segments: int = 2,
    angle_deg: float = 28.0,
) -> None:
    """Safely bevel manifold edges exceeding `angle_deg` with `clamp_overlap=True`."""
    bm.edges.ensure_lookup_table()
    thresh = math.radians(angle_deg)
    edges = []
    for e in bm.edges:
        if len(e.link_faces) == 2:
            if e.calc_face_angle(0.0) >= thresh:
                edges.append(e)
    if edges:
        bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=offset,
            offset_type="OFFSET",
            segments=segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )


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
    """Create a cylinder/frustum aligned along +X from `x0` to `x1`."""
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
    # Default cone runs along Z from -length/2 (r0) to +length/2 (r1); Ry(+90°) maps +Z -> +X.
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

    # Re-evaluate each frame in events accurately against all windows so overlapping edges are exact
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
    """Build a hollow wavy-displaced vortex torus oriented perpendicular to +X flight axis."""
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


# ─────────────────────────────────────────────────────────────────────────────
# 1. Hero Firearm — Glock 19 Gen 5 (`STAGE_LAB`, Beats 1 & 6)
# ─────────────────────────────────────────────────────────────────────────────

def _build_glock_polymer_frame(
    col: bpy.types.Collection,
    parent: bpy.types.Object,
    mat_poly: bpy.types.Material,
    mat_steel: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    """
    Build multi-part beveled Glock 19 Gen 5 polymer lower frame, inserted magazine baseplate,
    controls (ambidextrous slide stop, mag release, takedown tabs, frame pins), and
    Safe-Action trigger + central safety blade.
    Local coords: (0, 0, 0) = grip center (`GUN_GRIP_WORLD`), (+0.180, 0, +0.050) = muzzle (`MUZZLE_WORLD`).
    """
    bm = bmesh.new()

    # ── A. Ergonomic 18° Gen-5 Grip (flat frontstrap, zero finger grooves, flared magwell) ──
    # tan(18°) = 0.32492; top tang at Z=+0.035, grip center Z=0.000, flared magwell Z=-0.056
    tan18 = math.tan(math.radians(18.0))
    grip_z_stations = [
        # (z, half_x_front, half_x_back, half_y, corner_round, magwell_flare)
        (-0.0560, 0.0268, 0.0280, 0.0168, 0.0040, 1.0),  # Flared Gen-5 magwell bottom lip
        (-0.0510, 0.0256, 0.0268, 0.0160, 0.0042, 0.5),
        (-0.0440, 0.0242, 0.0252, 0.0151, 0.0045, 0.0),
        (-0.0240, 0.0238, 0.0258, 0.0153, 0.0046, 0.0),  # Subtle Gen-5 palm swell on backstrap
        (-0.0040, 0.0238, 0.0248, 0.0150, 0.0046, 0.0),  # Grip center (`GUN_GRIP_WORLD`)
        (+0.0140, 0.0238, 0.0236, 0.0145, 0.0044, 0.0),  # Trigger-guard undercut waist
        (+0.0240, 0.0250, 0.0255, 0.0140, 0.0040, 0.0),
        (+0.0325, 0.0275, 0.0315, 0.0138, 0.0032, 0.0),  # Beavertail tang sweep rearward
        (+0.0360, 0.0265, 0.0260, 0.0136, 0.0028, 0.0),  # Frame-to-slide rail junction
    ]
    # 16-vertex rounded rectangular profile (flat frontstrap on +X, ergonomic backstrap on -X)
    profile_angles = [
        (1.0, 0.35), (1.0, 0.72), (0.78, 0.96), (0.35, 1.0),
        (-0.35, 1.0), (-0.75, 0.94), (-0.97, 0.68), (-1.0, 0.28),
        (-1.0, -0.28), (-0.97, -0.68), (-0.75, -0.94), (-0.35, -1.0),
        (0.35, -1.0), (0.78, -0.96), (1.0, -0.72), (1.0, -0.35),
    ]
    grip_rings: list[list[bmesh.types.BMVert]] = []
    for z, hx_f, hx_b, hy, _cr, _fl in grip_z_stations:
        xc = z * tan18  # +Z shifts forward +X, -Z shifts rearward -X at 18°
        ring: list[bmesh.types.BMVert] = []
        for px, py in profile_angles:
            dx = (px * hx_f) if px >= 0.0 else (px * hx_b)
            dy = py * hy
            ring.append(bm.verts.new((xc + dx, dy, z)))
        grip_rings.append(ring)

    n_prof = len(profile_angles)
    for k in range(len(grip_rings) - 1):
        ra, rb = grip_rings[k], grip_rings[k + 1]
        for i in range(n_prof):
            inext = (i + 1) % n_prof
            f = bm.faces.new((ra[i], ra[inext], rb[inext], rb[i]))
            f.material_index = 0
            f.smooth = True
    # Cap top & bottom of grip
    f_bot = bm.faces.new(list(reversed(grip_rings[0])))
    f_bot.material_index = 0
    f_top = bm.faces.new(grip_rings[-1])
    f_top.material_index = 0

    # Subtle raised RTF side grip texture panels on both -Y and +Y grip flats
    for sy in (-1.0, 1.0):
        p_verts = []
        for (px, pz) in [
            (-0.017, -0.042), (+0.016, -0.042),
            (+0.022, +0.008), (-0.012, +0.008),
        ]:
            xc = pz * tan18
            p_verts.append((xc + px, sy * 0.0148, pz))
        # Extrude thin 0.7mm recessed-border stipple pad
        base_v = [bm.verts.new(p) for p in p_verts]
        out_v = [bm.verts.new((p[0], p[1] + sy * 0.0008, p[2])) for p in p_verts]
        if sy > 0:
            bm.faces.new(out_v).material_index = 0
            bm.faces.new(list(reversed(base_v))).material_index = 0
        else:
            bm.faces.new(list(reversed(out_v))).material_index = 0
            bm.faces.new(base_v).material_index = 0
        for i in range(4):
            ni = (i + 1) % 4
            quad = (base_v[i], base_v[ni], out_v[ni], out_v[i]) if sy > 0 else (base_v[ni], base_v[i], out_v[i], out_v[ni])
            bm.faces.new(quad).material_index = 0

    # ── B. Inserted Magazine Baseplate (`Z = -0.056 .. -0.0635`, angled along 18° heel) ──
    mag_xc = -0.0595 * tan18
    _add_box_to_bm(
        bm,
        mag_xc - 0.0265, mag_xc + 0.0285,
        -0.0152, +0.0152,
        -0.0632, -0.0558,
        mat_idx=0,
        bevel_offset=0.0011,
        bevel_segments=2,
    )
    # Forward magazine floorplate lip
    _add_box_to_bm(
        bm,
        mag_xc + 0.0240, mag_xc + 0.0305,
        -0.0138, +0.0138,
        -0.0630, -0.0588,
        mat_idx=0,
        bevel_offset=0.0007,
        bevel_segments=2,
    )

    # ── C. Upper Polymer Frame Chassis & Dust Cover (`X = -0.004 .. +0.175`, `Z = +0.0225 .. +0.0365`) ──
    _add_box_to_bm(
        bm,
        -0.003, +0.1745,
        -0.0138, +0.0138,
        +0.0230, +0.0364,
        mat_idx=0,
        bevel_offset=0.0014,
        bevel_segments=2,
    )
    # Front tapered bullnose chin matching Gen-5 slide contour
    _add_box_to_bm(
        bm,
        +0.165, +0.1760,
        -0.0124, +0.0124,
        +0.0242, +0.0358,
        mat_idx=0,
        bevel_offset=0.0014,
        bevel_segments=2,
    )

    # ── D. 3-Slot Picatinny Accessory Rail under Dust Cover (`X = +0.118 .. +0.172`) ──
    # Upper rail stem + 4 Picatinny cross lugs defining 3 crisp recessed slots!
    _add_box_to_bm(
        bm,
        +0.117, +0.172,
        -0.0102, +0.0102,
        +0.0195, +0.0238,
        mat_idx=0,
        bevel_offset=0.0006,
        bevel_segments=2,
    )
    # 4 raised Picatinny lugs -> 3 crisp 4.2mm cross slots at X=0.128, 0.144, 0.160
    lug_ranges = [
        (0.117, 0.126),
        (0.1305, 0.1415),
        (0.1460, 0.1570),
        (0.1615, 0.1720),
    ]
    for lx0, lx1 in lug_ranges:
        _add_box_to_bm(
            bm,
            lx0, lx1,
            -0.0114, +0.0114,
            +0.0160, +0.0204,
            mat_idx=0,
            bevel_offset=0.0007,
            bevel_segments=2,
        )

    # ── E. Undercut Rectangular Trigger Guard w/ Front Traction Grooves ──
    # Bottom horizontal bar (`X = +0.034 .. +0.116`, `Z = -0.0038 .. +0.0010`)
    _add_box_to_bm(
        bm,
        +0.034, +0.116,
        -0.0074, +0.0074,
        -0.0038, +0.0010,
        mat_idx=0,
        bevel_offset=0.0010,
        bevel_segments=2,
    )
    # Front vertical squared bar (`X = +0.110 .. +0.1165`, `Z = -0.0035 .. +0.0235`)
    _add_box_to_bm(
        bm,
        +0.1100, +0.1165,
        -0.0074, +0.0074,
        -0.0035, +0.0238,
        mat_idx=0,
        bevel_offset=0.0010,
        bevel_segments=2,
    )
    # 3 crisp horizontal front traction grooves/ribs on front trigger guard face
    for gz in (+0.0035, +0.0095, +0.0155):
        _add_box_to_bm(
            bm,
            +0.1155, +0.1178,
            -0.0068, +0.0068,
            gz - 0.0012, gz + 0.0012,
            mat_idx=0,
            bevel_offset=0.0004,
            bevel_segments=2,
        )
    # Rear undercut bridge connecting guard to grip frontstrap
    _add_box_to_bm(
        bm,
        +0.028, +0.044,
        -0.0078, +0.0078,
        -0.0032, +0.0085,
        mat_idx=0,
        bevel_offset=0.0012,
        bevel_segments=2,
    )

    # ── F. Steel Hardware & Ambidextrous Controls (`mat_idx = 1` -> `glock_ndlc_steel`) ──
    # Ambidextrous Gen-5 Slide-Stop Lever on BOTH -Y (camera side) and +Y (total width = 34mm!)
    for sy in (-1.0, 1.0):
        y_in = sy * 0.0135
        y_out = sy * 0.0170  # ±17.0 mm => 34.0 mm exact Gen-5 overall width!
        _add_box_to_bm(
            bm,
            +0.042, +0.062,
            min(y_in, y_out), max(y_in, y_out),
            +0.0315, +0.0372,
            mat_idx=1,
            bevel_offset=0.0006,
            bevel_segments=2,
        )
        # Serrated thumb paddle ridge on slide stop
        _add_box_to_bm(
            bm,
            +0.043, +0.055,
            min(sy * 0.0155, sy * 0.0172), max(sy * 0.0155, sy * 0.0172),
            +0.0330, +0.0366,
            mat_idx=1,
            bevel_offset=0.0004,
            bevel_segments=2,
        )
        # Takedown slide lock tab
        _add_box_to_bm(
            bm,
            +0.094, +0.100,
            min(sy * 0.0134, sy * 0.0152), max(sy * 0.0134, sy * 0.0152),
            +0.0255, +0.0305,
            mat_idx=1,
            bevel_offset=0.0004,
            bevel_segments=2,
        )

    # Reversible Gen-5 Magazine Release Button on camera side (-Y) + subtle recess on +Y
    _add_box_to_bm(
        bm,
        +0.0255, +0.0345,
        -0.0166, -0.0138,
        +0.0075, +0.0205,
        mat_idx=0,
        bevel_offset=0.0006,
        bevel_segments=2,
    )
    # 2 Gen-5 Steel Frame Pins (trigger axis pin + rear housing pin)
    _add_y_cylinder_to_bm(bm, cx=+0.072, y0=-0.0142, y1=+0.0142, cz=+0.0265, radius=0.0022, mat_idx=1)
    _add_y_cylinder_to_bm(bm, cx=+0.012, y0=-0.0140, y1=+0.0140, cz=+0.0285, radius=0.0018, mat_idx=1)

    frame_obj = _create_mesh_obj(
        "Glock19_Frame",
        bm,
        col,
        [mat_poly, mat_steel],
        parent=parent,
        smooth=None,
    )

    # ── G. Safe-Action Trigger (`Glock19_Trigger`) + Central Safety Blade (`Glock19_TriggerSafety`) ──
    # Pivot located directly at the trigger pin: local (+0.072, 0.0, +0.025)
    bm_trig = bmesh.new()
    # Curved Gen-5 trigger shoe descending from (0, 0, 0) down to (+0.013, 0, -0.022)
    trig_pts = [
        (0.000, -0.002),
        (0.004, -0.006),
        (0.0085, -0.011),
        (0.0115, -0.0165),
        (0.0125, -0.0215),
        (0.0080, -0.0225),
        (0.0055, -0.0165),
        (0.0020, -0.0105),
        (-0.0030, -0.003),
    ]
    half_w = 0.0036
    v_neg = [bm_trig.verts.new((px, -half_w, pz)) for px, pz in trig_pts]
    v_pos = [bm_trig.verts.new((px, +half_w, pz)) for px, pz in trig_pts]
    bm_trig.faces.new(list(reversed(v_neg))).material_index = 0
    bm_trig.faces.new(v_pos).material_index = 0
    for i in range(len(trig_pts)):
        ni = (i + 1) % len(trig_pts)
        bm_trig.faces.new((v_neg[i], v_neg[ni], v_pos[ni], v_pos[i])).material_index = 0
    _bevel_sharp(bm_trig, offset=0.0005, segments=2, angle_deg=30.0)

    trig_obj = _create_mesh_obj(
        "Glock19_Trigger",
        bm_trig,
        col,
        [mat_poly],
        parent=parent,
        location=(+0.072, 0.0, +0.025),
        smooth=True,
    )

    # Central Safe-Action Trigger Safety Blade (pivots near upper shoe (+0.006, 0, -0.007))
    bm_safe = bmesh.new()
    _add_box_to_bm(
        bm_safe,
        +0.0018, +0.0072,
        -0.0012, +0.0012,
        -0.0125, +0.0005,
        mat_idx=0,
        bevel_offset=0.00035,
        bevel_segments=2,
    )
    safe_obj = _create_mesh_obj(
        "Glock19_TriggerSafety",
        bm_safe,
        col,
        [mat_poly],
        parent=trig_obj,
        location=(+0.0055, 0.0, -0.0070),
        smooth=True,
    )
    return frame_obj, trig_obj, safe_obj


def _add_serrated_slide_wall(
    bm: bmesh.types.BMesh,
    x_start: float,
    x_end: float,
    y_inner: float,
    y_outer_base: float,
    z_bot: float,
    z_top: float,
    serration_xs: list[float],
    groove_w: float = 0.0020,
    groove_d: float = 0.0011,
    bullnose_start: float | None = None,
    mat_idx: int = 0,
) -> None:
    """
    Build a watertight continuous beveled side wall along X with real recessed 3D serration grooves
    and optional Gen-5 front chamfered bullnose taper.
    `y_outer_base` carries the sign (-0.01275 for -Y right side, +0.01275 for +Y left side).
    """
    sign_y = 1.0 if y_outer_base > 0.0 else -1.0
    abs_out = abs(y_outer_base)
    abs_in = abs(y_inner)

    # Construct ordered (x, abs_y_outer) stations along X
    stations: list[tuple[float, float]] = [(x_start, abs_out)]
    for gx in sorted(serration_xs):
        g0 = gx - 0.5 * groove_w
        g1 = gx + 0.5 * groove_w
        if g0 <= x_start + 0.0005 or g1 >= x_end - 0.0005:
            continue
        cham = 0.00030
        stations.append((g0, abs_out))
        stations.append((g0 + cham, abs_out - groove_d))
        stations.append((g1 - cham, abs_out - groove_d))
        stations.append((g1, abs_out))

    if bullnose_start is not None and bullnose_start < x_end:
        stations.append((bullnose_start, abs_out))
        stations.append((x_end, abs_out - 0.0026))
    else:
        stations.append((x_end, abs_out))

    # Build extruded rectangular-section rings at each X station
    rings: list[list[bmesh.types.BMVert]] = []
    for x, yo in stations:
        # 4-vertex cross-section (inner-bot, outer-bot, outer-top, inner-top)
        v_ib = bm.verts.new((x, sign_y * abs_in, z_bot))
        v_ob = bm.verts.new((x, sign_y * yo, z_bot))
        v_ot = bm.verts.new((x, sign_y * yo, z_top))
        v_it = bm.verts.new((x, sign_y * abs_in, z_top))
        rings.append([v_ib, v_ob, v_ot, v_it] if sign_y > 0 else [v_it, v_ot, v_ob, v_ib])

    for i in range(len(rings) - 1):
        ra, rb = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            f = bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
            f.material_index = mat_idx
    bm.faces.new(list(reversed(rings[0]))).material_index = mat_idx
    bm.faces.new(rings[-1]).material_index = mat_idx


def _build_glock_slide_and_sights(
    col: bpy.types.Collection,
    parent: bpy.types.Object,
    mat_steel: bpy.types.Material,
    mat_tritium: bpy.types.Material,
) -> bpy.types.Object:
    """
    Build reciprocating nDLC steel Glock 19 Gen 5 slide (`183mm L x 25.5mm W x 30mm H`),
    6 crisp front + 7 crisp rear real recessed 3D serrations, open right-side (-Y) ejection port,
    chamfered Gen-5 bullnose, rear cover plate, external steel extractor claw, and white U-notch
    3-dot tritium sights.
    """
    bm = bmesh.new()

    x_rear = -0.0050
    x_port0 = +0.0630
    x_port1 = +0.0980
    x_front = +0.1780
    x_bullnose = +0.1700

    z_bot = +0.0362
    z_port_lip = +0.0472
    z_shoulder = +0.0622
    z_top = +0.0660

    y_out = 0.01275
    y_in = 0.00860

    # 7 rear serration centers (`X = 0.008 .. 0.0368`, pitch 4.8mm)
    rear_serr = [0.0080 + i * 0.0048 for i in range(7)]
    # 6 front serration centers (`X = 0.130 .. 0.154`, pitch 4.8mm)
    front_serr = [0.1300 + i * 0.0048 for i in range(6)]

    # 1. Left (+Y) continuous full-height wall with 7 rear + 6 front serrations + bullnose
    _add_serrated_slide_wall(
        bm,
        x_start=x_rear,
        x_end=x_front,
        y_inner=+y_in,
        y_outer_base=+y_out,
        z_bot=z_bot,
        z_top=z_shoulder,
        serration_xs=rear_serr + front_serr,
        bullnose_start=x_bullnose,
        mat_idx=0,
    )

    # 2. Right (-Y, camera-facing!) split cleanly around the open ejection port (`0.063..0.098`)
    # 2a. Rear right wall with 7 crisp serrations
    _add_serrated_slide_wall(
        bm,
        x_start=x_rear,
        x_end=x_port0,
        y_inner=-y_in,
        y_outer_base=-y_out,
        z_bot=z_bot,
        z_top=z_shoulder,
        serration_xs=rear_serr,
        bullnose_start=None,
        mat_idx=0,
    )
    # 2b. Low-cut ejection port lower rail (`Z = 0.0362 .. 0.0472`) exposing brass chamber!
    _add_box_to_bm(
        bm,
        x_port0 - 0.0005, x_port1 + 0.0005,
        -y_out, -y_in,
        z_bot, z_port_lip,
        mat_idx=0,
        bevel_offset=0.0006,
        bevel_segments=2,
    )
    # 2c. Front right wall with 6 crisp serrations + Gen-5 bullnose
    _add_serrated_slide_wall(
        bm,
        x_start=x_port1,
        x_end=x_front,
        y_inner=-y_in,
        y_outer_base=-y_out,
        z_bot=z_bot,
        z_top=z_shoulder,
        serration_xs=front_serr,
        bullnose_start=x_bullnose,
        mat_idx=0,
    )

    # 3. Chamfered Top Deck (split cleanly before & after ejection port!)
    def _add_chamfered_top_deck(xa: float, xb: float, bullnose_x: float | None = None) -> None:
        xs = [xa, bullnose_x, xb] if (bullnose_x is not None and bullnose_x < xb) else [xa, xb]
        rings = []
        for x in xs:
            t_nose = 1.0 if (bullnose_x is not None and x >= xb - 1e-5) else 0.0
            yo = y_out - 0.0026 * t_nose
            yt = 0.0094 - 0.0020 * t_nose
            zt = z_top - 0.0022 * t_nose
            ring = [
                bm.verts.new((x, -yo, z_shoulder - 0.0004)),
                bm.verts.new((x, -yt, zt)),
                bm.verts.new((x, +yt, zt)),
                bm.verts.new((x, +yo, z_shoulder - 0.0004)),
                bm.verts.new((x, +y_in, z_shoulder - 0.0026)),
                bm.verts.new((x, -y_in, z_shoulder - 0.0026)),
            ]
            rings.append(ring)
        for i in range(len(rings) - 1):
            ra, rb = rings[i], rings[i + 1]
            for j in range(6):
                jn = (j + 1) % 6
                bm.faces.new((ra[j], ra[jn], rb[jn], rb[j])).material_index = 0
        bm.faces.new(list(reversed(rings[0]))).material_index = 0
        bm.faces.new(rings[-1]).material_index = 0

    _add_chamfered_top_deck(x_rear, x_port0 + 0.0005, bullnose_x=None)
    _add_chamfered_top_deck(x_port1 - 0.0005, x_front, bullnose_x=x_bullnose)

    # Left-side narrow top bridge running beside ejection port (+Y edge)
    _add_box_to_bm(
        bm,
        x_port0 - 0.001, x_port1 + 0.001,
        +0.0084, +0.0112,
        z_shoulder - 0.001, z_top - 0.0006,
        mat_idx=0,
        bevel_offset=0.0008,
        bevel_segments=2,
    )

    # 4. Rear Breech Solid Block & Slightly Recessed Backplate Cover
    _add_box_to_bm(
        bm,
        x_rear + 0.0006, x_port0 - 0.001,
        -y_in - 0.0005, +y_in + 0.0005,
        z_bot + 0.002, z_shoulder - 0.001,
        mat_idx=0,
        bevel_offset=0.0006,
        bevel_segments=2,
    )
    # Recessed rear backplate cap
    _add_box_to_bm(
        bm,
        x_rear - 0.0005, x_rear + 0.0018,
        -0.0088, +0.0088,
        z_bot + 0.003, z_top - 0.004,
        mat_idx=0,
        bevel_offset=0.0005,
        bevel_segments=2,
    )

    # 5. Front Muzzle Face Frame around Hollow Barrel (`Z=0.050, r=0.0072`) & Guide Rod (`Z=0.0365`)
    # Top bridge over muzzle, left/right cheek faces, bottom chin
    _add_box_to_bm(
        bm,
        x_front - 0.006, x_front - 0.0005,
        -0.0095, +0.0095,
        +0.0570, +0.0628,
        mat_idx=0,
        bevel_offset=0.0008,
        bevel_segments=2,
    )
    _add_box_to_bm(
        bm,
        x_front - 0.006, x_front - 0.0005,
        -0.0095, +0.0095,
        +0.0402, +0.0432,
        mat_idx=0,
        bevel_offset=0.0005,
        bevel_segments=2,
    )

    # 6. External Steel Extractor Claw on Right Side (-Y) right behind Ejection Port!
    _add_box_to_bm(
        bm,
        +0.0445, +0.0635,
        -0.0131, -0.0110,
        +0.0522, +0.0574,
        mat_idx=0,
        bevel_offset=0.0004,
        bevel_segments=2,
    )

    # 7. White U-Notch Rear Dovetail Sight & Front Post Sight + 3 Tritium Dots (`mat_idx = 1`)
    # Rear sight base + left/right wings forming crisp center U-notch (`Y = -0.0020 .. +0.0020`)
    _add_box_to_bm(
        bm,
        +0.0045, +0.0145,
        -0.0085, +0.0085,
        z_top - 0.0004, z_top + 0.0018,
        mat_idx=0,
        bevel_offset=0.0004,
        bevel_segments=2,
    )
    for sy in (-1.0, 1.0):
        y0, y1 = (0.0020, 0.0082) if sy > 0 else (-0.0082, -0.0020)
        _add_box_to_bm(
            bm,
            +0.0052, +0.0138,
            y0, y1,
            z_top + 0.0015, z_top + 0.0062,
            mat_idx=0,
            bevel_offset=0.00045,
            bevel_segments=2,
        )
        # Rear tritium dot (2 dots flanking U-notch, visible from rear & 3/4)
        _add_x_cylinder_to_bm(
            bm,
            x0=+0.0047, x1=+0.0058,
            cy=sy * 0.0048, cz=z_top + 0.0042,
            r0=0.0011, r1=0.0011,
            segs=16,
            mat_idx=1,
        )
    # Glock classic white U-notch lower bar
    _add_box_to_bm(
        bm,
        +0.0048, +0.0056,
        -0.0034, +0.0034,
        z_top + 0.0017, z_top + 0.0026,
        mat_idx=1,
        bevel_offset=0.00015,
        bevel_segments=1,
    )

    # Front post sight (`X = +0.163 .. +0.172`) + Front glowing Tritium dot
    _add_box_to_bm(
        bm,
        +0.1630, +0.1720,
        -0.0019, +0.0019,
        z_top - 0.0005, z_top + 0.0060,
        mat_idx=0,
        bevel_offset=0.0004,
        bevel_segments=2,
    )
    _add_x_cylinder_to_bm(
        bm,
        x0=+0.1626, x1=+0.1642,
        cy=0.0, cz=z_top + 0.0040,
        r0=0.00125, r1=0.00125,
        segs=16,
        mat_idx=1,
    )
    # Side white tritium bead highlight on front post so Beat 1A side-3/4 macro catches bright contrast!
    _add_y_cylinder_to_bm(
        bm,
        cx=+0.1675, y0=-0.0021, y1=+0.0021,
        cz=z_top + 0.0040,
        radius=0.00095,
        segs=16,
        mat_idx=1,
    )

    slide_obj = _create_mesh_obj(
        "Glock19_Slide",
        bm,
        col,
        [mat_steel, mat_tritium],
        parent=parent,
        smooth=False,  # Crisp flat machined slide faces + smooth beveled edges
    )
    return slide_obj


def _build_glock_barrel_and_guiderod(
    col: bpy.types.Collection,
    parent: bpy.types.Object,
    mat_steel: bpy.types.Material,
    mat_brass: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    """
    Build tilting Glock Marksman barrel with TRUE hollow `9.01mm` ID muzzle crown,
    visible chamber hood in ejection port, recessed recoil guide rod, and chambered brass round.
    """
    bm = bmesh.new()

    # 1. Squared Chamber Hood visible right inside the open -Y/top ejection port (`X = 0.064..0.097`)
    _add_box_to_bm(
        bm,
        +0.0640, +0.0975,
        -0.0084, +0.0084,
        +0.0435, +0.0642,
        mat_idx=0,
        bevel_offset=0.0008,
        bevel_segments=2,
    )

    # 2. Hollow Cylindrical Marksman Barrel (`X = 0.096 .. 0.180`, OD=13.8mm, ID=9.01mm hollow crown!)
    # Lathe profile around bore center (Y=0, Z=0.050):
    r_od = 0.00690
    r_id = 0.004505  # Exact 9.01mm bore diameter!
    # Profile loops from rear outer -> muzzle outer -> 11° chamfered crown -> deep hollow bore -> closed breech plug
    lathe_xz = [
        (+0.0960, r_od),
        (+0.1782, r_od),
        (+0.1800, r_od - 0.0007),      # Outer muzzle chamfer
        (+0.1800, r_id + 0.0008),      # Muzzle face rim
        (+0.1788, r_id),               # 11° recessed target crown
        (+0.1150, r_id),               # Deep dark hollow bore (65mm deep!)
        (+0.1140, 0.0003),             # Dark breech stop inside bore
    ]
    segs = 36
    rings: list[list[bmesh.types.BMVert]] = []
    for x, r in lathe_xz:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            # Subtle 6-land polygonal rifling ridges inside the hollow bore
            r_eff = r
            if abs(r - r_id) < 1e-4:
                r_eff -= 0.00018 * (0.5 + 0.5 * math.cos(6.0 * ang + x * 24.0))
            ring.append(bm.verts.new((x, r_eff * math.cos(ang), 0.050 + r_eff * math.sin(ang))))
        rings.append(ring)

    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = 0
            f.smooth = True
    bm.faces.new(rings[-1]).material_index = 0

    barrel_obj = _create_mesh_obj(
        "Glock19_Barrel",
        bm,
        col,
        [mat_steel],
        parent=parent,
        smooth=True,
    )

    # 3. Recessed Dual-Spring Steel Recoil Guide Rod beneath muzzle (`Z = 0.0368`, `X = 0.095..0.1755`)
    bm_gr = bmesh.new()
    _add_x_cylinder_to_bm(bm_gr, +0.095, +0.1735, 0.0, +0.0368, 0.0042, 0.0042, segs=24, mat_idx=0)
    _add_x_cylinder_to_bm(bm_gr, +0.1735, +0.1758, 0.0, +0.0368, 0.0023, 0.0020, segs=20, mat_idx=0)
    guiderod_obj = _create_mesh_obj(
        "Glock19_GuideRod",
        bm_gr,
        col,
        [mat_steel],
        parent=parent,
        smooth=True,
    )

    # 4. Chambered Brass Casing Peek inside Breech (visible when slide opens f=58..61, hands off at f=62!)
    bm_ch = bmesh.new()
    _add_x_cylinder_to_bm(bm_ch, +0.068, +0.087, -0.001, +0.051, 0.0050, 0.0049, segs=20, mat_idx=0)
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
    3-Layer Volumetric Muzzle Flash at `C.MUZZLE_WORLD` (strictly hidden via CONSTANT outside f=57..68):
      - Layer 1: Open-ended (`end_fill_type="NOTHING"`) 3D star-burst flame cone (`f=57..63`),
        anchored to `glock_root` muzzle crown so it tracks recoil cleanly.
      - Layer 2: 18 directional hot amber sparks spraying forward in World Space (`f=58..65`).
      - Layer 3: Expanding translucent volumetric smoke puff in World Space (`f=57..68`).
    """
    mat_flame = _mat(
        mats,
        "muzzle_flame",
        rgba=(1.0, 0.65, 0.15, 1.0),
        roughness=0.2,
        emission_rgba=(1.0, 0.58, 0.10, 1.0),
        emission_strength=18.0,
    )
    mat_spark = _mat(
        mats,
        "spark_amber",
        rgba=(1.0, 0.78, 0.25, 1.0),
        roughness=0.1,
        emission_rgba=(1.0, 0.68, 0.16, 1.0),
        emission_strength=24.0,
    )
    mat_smoke = _mat(
        mats,
        "smoke_volume",
        rgba=(0.76, 0.78, 0.80, 1.0),
        roughness=0.95,
    )

    fx_root = _create_empty("Glock19_MuzzleFX_Root", col, location=C.MUZZLE_WORLD, size=0.04)

    # ── Layer 1: Sculpted Organic Multi-Tongue Muzzle Flame (`f=57..63`, open ends + Subsurf) ──
    # Tightened to 0.62x overall scale (~0.11m forward jet + 4 thin radial crown exhaust petals)
    # with smooth subdivided jagged flame tongues so `mats["muzzle_flame"]` renders fiery
    # orange-gold combustion without fat cone silhouettes or obscuring the slide crown.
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
        """
        Build a pure-quad, open-ended (`end_fill_type="NOTHING"`) jagged flame tongue/jet
        ready for Catmull-Clark SUBSURF smoothing.
        `axial_profile` holds `(s in [0..1], base_radius, flute_amp)` stations.
        For radial side petals, `v_vec` lies in the `(axis_dir, +X)` plane so `r_scale_v < 1`
        flattens the petal into a sleek blade-thin exhaust fin along the barrel axis.
        """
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
                # Multi-harmonic asymmetric combustion flutes -> organic jagged flame tongues
                tongue = (
                    0.50 * math.cos(lobes_a * ang_s + phase)
                    + 0.32 * math.sin(lobes_b * ang_s - 1.3 * phase + 0.7)
                    + 0.18 * math.cos(max(3, lobes_a - 2) * ang_s + 1.9 + 0.5 * phase)
                )
                ripple = 1.0 + 0.08 * math.sin(s * 10.5 + 3.0 * ang + phase)
                rr = max(0.00030, rad * (1.0 + f_amp * tongue) * ripple)
                # Axial jagged extension: flame crests spear forward while troughs recess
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

        # Pure-quad walls with strictly open ends (end_fill_type="NOTHING") — zero cap artifacts!
        for k in range(len(rings) - 1):
            ra, rb = rings[k], rings[k + 1]
            for i in range(segs):
                ni = (i + 1) % segs
                f = bm_fl.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
                f.material_index = 0
                f.smooth = True

    # 1a. Primary sleek supersonic forward jet (`~0.11m` world length at f=59 peak, single shell
    #     so additive `mats["muzzle_flame"]` keeps rich orange-gold gradient instead of white clip)
    primary_profile = [
        (0.00, 0.0038, 0.05),   # Tight 9mm bore exit (strictly inside 6.9mm barrel OD)
        (0.08, 0.0068, 0.14),
        (0.18, 0.0108, 0.28),
        (0.30, 0.0136, 0.42),   # Sleek supersonic waist (less than half Round-1 fat cone)
        (0.44, 0.0126, 0.50),
        (0.58, 0.0102, 0.56),
        (0.71, 0.0074, 0.60),   # Deep jagged fiery-orange flame flutes
        (0.82, 0.0046, 0.62),
        (0.91, 0.0024, 0.55),
        (0.97, 0.0010, 0.40),
        (1.00, 0.00035, 0.20),  # Open razor needle tip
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

    # 1b. 5 thin outer flickering flame tongues peeling off the mid-jet (pure fiery-orange zone)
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

    # 1c. 4 blade-thin radial side exhaust petals right past the muzzle crown (zero slide occlusion!)
    petal_profile = [
        (0.00, 0.0022, 0.08),
        (0.12, 0.0046, 0.20),
        (0.28, 0.0064, 0.34),   # Thin sleek crown exhaust fin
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
            r_scale_v=0.58,      # Flattened along barrel axis => crisp thin Mach-crown fins
            lobes_a=5,
            lobes_b=9,
            segs=16,
            phase=p_phase,
            tip_jag=0.18,
            swirl_rad=0.15,
            fwd_sweep_x=0.010,
            min_x_clamp=0.0045,  # Strictly ahead of muzzle face & slide crown!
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
    # Catmull-Clark Subdivision Surface for silky-smooth volumetric Fresnel edges in 4K
    subsurf = flame_obj.modifiers.new(name="MuzzleFlash_Subsurf", type="SUBSURF")
    subsurf.levels = 1
    subsurf.render_levels = 2
    if hasattr(subsurf, "boundary_smooth"):
        subsurf.boundary_smooth = "ALL"

    # Tighten overall scale to 0.62x (~0.11m forward jet + crisp thin radial petals at f=59 peak)
    scale_mult = 0.62
    flame_scales = {
        57: (0.45 * scale_mult, 0.45 * scale_mult, 0.45 * scale_mult),
        58: (1.12 * scale_mult, 1.05 * scale_mult, 1.05 * scale_mult),
        59: (1.28 * scale_mult, 1.18 * scale_mult, 1.18 * scale_mult),
        60: (1.05 * scale_mult, 0.95 * scale_mult, 0.95 * scale_mult),
        61: (0.72 * scale_mult, 0.65 * scale_mult, 0.65 * scale_mult),
        62: (0.42 * scale_mult, 0.38 * scale_mult, 0.38 * scale_mult),
        63: (0.18 * scale_mult, 0.16 * scale_mult, 0.16 * scale_mult),
    }
    for fr, sc in flame_scales.items():
        flame_obj.scale = sc
        # 44.7° X-starburst alignment at f=59 with controlled combustion flicker (avoids blur smearing)
        flame_obj.rotation_euler = (0.42 + 0.18 * (fr - 57), 0.0, 0.0)
        flame_obj.keyframe_insert(data_path="scale", frame=fr)
        flame_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
    _set_visibility_windows(flame_obj, [(57, 63)], total_frames=total_frames)

    # ── Layer 2: 18 Hot Amber Directional Sparks (`f=58..65`, +30% streak length!) ──
    bm_sp = bmesh.new()
    for i in range(18):
        # Deterministic pseudo-random cone distribution framed cleanly across Beat 1A on f=59
        phi = i * 2.3999632  # Golden angle
        cone_r = 0.018 + 0.068 * ((i % 7) / 6.0)
        dist = 0.018 + 0.094 * (((i * 5 + 3) % 18) / 17.0)
        vy = math.cos(phi) * cone_r
        vz = math.sin(phi) * cone_r + 0.008 * (dist / 0.112)
        dir_v = Vector((dist, vy, vz)).normalized()
        # +30% length boost so glowing burning-powder streaks pop with crisp motion blur on f=59
        streak_len = 1.30 * (0.014 + 0.015 * ((i % 4) / 3.0))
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
    for fr in range(58, 66):
        t = (fr - 58) / 7.0
        # High-initial-velocity ballistic drag ease-out for authentic motion-blurred spray on f=59
        e = 1.0 - (1.0 - t) ** 1.75
        sc = 0.34 + 1.25 * e
        sparks_obj.scale = (sc * 1.12, sc, sc)
        sparks_obj.location = (0.004 + 0.046 * e, 0.0, 0.018 * e)
        sparks_obj.keyframe_insert(data_path="scale", frame=fr)
        sparks_obj.keyframe_insert(data_path="location", frame=fr)
    _set_visibility_windows(sparks_obj, [(58, 65)], total_frames=total_frames)

    # ── Layer 3: Expanding Translucent Smoke Puff (`f=57..68`) ──
    bm_sm = bmesh.new()
    res = bmesh.ops.create_icosphere(bm_sm, subdivisions=3, radius=0.055)
    for v in res["verts"]:
        p = v.co
        # Billowing organic displacement so smoke looks like a turbulent propellant cloud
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
    for fr in range(57, 69):
        t = (fr - 57) / 11.0
        sc = 0.22 + 1.38 * C.smoothstep(t)
        smoke_obj.scale = (sc * 1.15, sc, sc)
        smoke_obj.location = (0.14 * t, 0.0, 0.025 * t)
        smoke_obj.rotation_euler = (0.25 * t, 0.12 * t, 0.18 * t)
        smoke_obj.keyframe_insert(data_path="scale", frame=fr)
        smoke_obj.keyframe_insert(data_path="location", frame=fr)
        smoke_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
    _set_visibility_windows(smoke_obj, [(57, 68)], total_frames=total_frames)
    _set_visibility_windows(fx_root, [(57, 68)], total_frames=total_frames)

    return fx_root


def _build_ejecting_brass_casing(
    col: bpy.types.Collection,
    mat_brass: bpy.types.Material,
    total_frames: int,
) -> bpy.types.Object:
    """
    Unparented World-Space hollow 9x19mm brass shell casing with extractor groove & primer pocket.
    Launches from `C.EJECTION_PORT_WORLD` at `EV["casing_eject"] = 62` along an exact ballistic arc
    upward & toward the `-Y` camera with ~40 rad/s tumbling spin; hidden outside `f=62..145`.
    """
    bm = bmesh.new()
    # Slight 1.15x boost (22.0mm L x 11.4mm OD) — fits cleanly in 36mm port and gleams in 4K!
    sc = 1.15
    L = 0.01915 * sc
    r_mouth = 0.00482 * sc
    r_base = 0.00496 * sc
    r_groove = 0.00415 * sc
    wall = 0.00055 * sc
    # Lathe profile along X centered near midpoint (-L/2 .. +L/2):
    # Starts at primer pocket center -> rim -> extractor groove -> tapered wall -> hollow mouth -> deep interior!
    profile = [
        (-0.5 * L + 0.0005 * sc, 0.0002),          # Dented firing-pin dimple center
        (-0.5 * L + 0.0002 * sc, 0.0022 * sc),     # Recessed primer cup
        (-0.5 * L, 0.0024 * sc),                   # Case head flat
        (-0.5 * L, r_base - 0.0003 * sc),          # Rim bevel
        (-0.5 * L + 0.0003 * sc, r_base),
        (-0.5 * L + 0.0014 * sc, r_base),          # Rim thickness
        (-0.5 * L + 0.0017 * sc, r_groove),        # Extractor groove rear
        (-0.5 * L + 0.0029 * sc, r_groove),        # Extractor groove front
        (-0.5 * L + 0.0034 * sc, r_base),          # Case web shoulder
        (+0.5 * L, r_mouth),                       # Outer mouth rim
        (+0.5 * L, r_mouth - wall),                # Inner mouth lip
        (-0.5 * L + 0.0040 * sc, r_mouth - wall),  # Deep hollow interior cavity!
        (-0.5 * L + 0.0038 * sc, 0.0002),          # Interior floor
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
        parent=None,  # Strictly unparented in World Space!
        location=C.EJECTION_PORT_WORLD,
        smooth=True,
    )

    f0 = C.EV["casing_eject"]  # 62
    f_end = 145
    x0, y0, z0 = C.EJECTION_PORT_WORLD
    vx, vy, vz = -0.34, -1.32, 1.85
    g = 9.81
    floor_z = C.LAB_FLOOR_Z + 0.006

    # Exact ballistic arc with realistic floor bounce if it reaches floor before f=145
    for fr in range(f0, f_end + 1, 2):
        t = (fr - f0) / float(C.FPS)
        x = x0 + vx * t
        y = y0 + vy * t
        z = z0 + vz * t - 0.5 * g * t * t
        if z < floor_z:
            # Time of first floor impact: z0 + vz*ti - 0.5*g*ti^2 = floor_z
            disc = vz * vz + 2.0 * g * (z0 - floor_z)
            t_hit = (vz + math.sqrt(max(0.0, disc))) / g
            dt_b = max(0.0, t - t_hit)
            v_bounce = 0.42 * (g * t_hit - vz)
            z = max(floor_z, floor_z + v_bounce * dt_b - 0.5 * g * dt_b * dt_b)
        casing.location = (x, y, z)
        casing.rotation_euler = (42.0 * t, 27.0 * t, 19.0 * t)
        casing.keyframe_insert(data_path="location", frame=fr)
        casing.keyframe_insert(data_path="rotation_euler", frame=fr)

    # Ensure exact end frame key
    t_end = (f_end - f0) / float(C.FPS)
    casing.location = (x0 + vx * t_end, y0 + vy * t_end, max(floor_z, z0 + vz * t_end - 0.5 * g * t_end * t_end))
    casing.rotation_euler = (42.0 * t_end, 27.0 * t_end, 19.0 * t_end)
    casing.keyframe_insert(data_path="location", frame=f_end)
    casing.keyframe_insert(data_path="rotation_euler", frame=f_end)

    _set_visibility_windows(casing, [(f0, f_end)], total_frames=total_frames)
    return casing


def _build_glock19_hero(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    mat_poly = _mat(mats, "glock_polymer", rgba=(0.045, 0.048, 0.052, 1.0), metallic=0.0, roughness=0.44, coat=0.08)
    mat_steel = _mat(mats, "glock_ndlc_steel", rgba=(0.085, 0.092, 0.102, 1.0), metallic=0.92, roughness=0.26, coat=0.18)
    mat_tritium = _mat(
        mats,
        "tritium_dot",
        rgba=(0.95, 0.98, 0.96, 1.0),
        roughness=0.18,
        emission_rgba=(0.90, 1.00, 0.92, 1.0),
        emission_strength=3.5,
    )
    mat_brass = _mat(mats, "brass_casing", rgba=(0.86, 0.66, 0.28, 1.0), metallic=0.98, roughness=0.18)

    glock_root = _create_empty("Glock19_Root", col, location=C.GUN_GRIP_WORLD, size=0.05)

    frame_obj, trig_obj, safe_obj = _build_glock_polymer_frame(col, glock_root, mat_poly, mat_steel)
    slide_obj = _build_glock_slide_and_sights(col, glock_root, mat_steel, mat_tritium)
    barrel_obj, guiderod_obj, chamber_brass = _build_glock_barrel_and_guiderod(col, glock_root, mat_steel, mat_brass)

    # ── Animate Trigger Squeeze (`f=44..58`, reset `f=66..76`) ──
    trig_keys = [
        (1, 0.0, 0.0),
        (44, 0.0, 0.0),
        (46, 2.5, -10.0),   # EV["trigger_squeeze"] = 46 — safety blade pressed flush!
        (50, 9.5, -14.0),
        (55, 19.0, -14.0),
        (58, 24.5, -14.0),  # EV["gun_fire"] = 58 — crisp break!
        (65, 24.5, -14.0),
        (76, 0.0, 0.0),     # Reset forward
    ]
    for fr, t_deg, s_deg in trig_keys:
        trig_obj.rotation_euler = (0.0, math.radians(t_deg), 0.0)
        trig_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        safe_obj.rotation_euler = (0.0, math.radians(s_deg), 0.0)
        safe_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

    # ── Animate Slide Cycling (`-X` via `C.glock_slide_travel_m_at(f)` + micro chamber click at f=16) ──
    slide_frames = sorted(
        set([1, 10, 12, 14, 16, 18, 56, 57] + list(range(58, 76)) + [96, 300, 1531, 1800])
    )
    for fr in slide_frames:
        travel = C.glock_slide_travel_m_at(fr)
        # Subtle 8mm chamber press-check closing crisply at EV["slide_rack"] = 16
        if fr in (12, 13, 14):
            travel = 0.0085 * (1.0 - abs(fr - 13) * 0.45)
        slide_obj.location = (-travel, 0.0, 0.0)
        slide_obj.keyframe_insert(data_path="location", frame=fr)

        # Authentic Browning short-recoil barrel tilt while slide is back
        if travel > 1e-4 and fr >= 58:
            t_b = C.clamp(travel / 0.036)
            barrel_obj.location = (-0.004 * t_b, 0.0, 0.0)
            barrel_obj.rotation_euler = (0.0, -math.radians(2.2 * t_b), 0.0)
        else:
            barrel_obj.location = (0.0, 0.0, 0.0)
            barrel_obj.rotation_euler = (0.0, 0.0, 0.0)
        barrel_obj.keyframe_insert(data_path="location", frame=fr)
        barrel_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

    # ── Animate Glock Recoil Pitch & Blowback (`C.glock_recoil_offset_at(f)`) ──
    recoil_frames = sorted(set([1, 56, 57] + list(range(58, 97)) + [100, 300, 1531, 1800]))
    gx0, gy0, gz0 = C.GUN_GRIP_WORLD
    for fr in recoil_frames:
        dx, dy, pitch_deg = C.glock_recoil_offset_at(fr)
        glock_root.location = (gx0 + dx, gy0 + dy, gz0)
        # Negative Ry rotates +X muzzle UPWARD (+Z)!
        glock_root.rotation_euler = (0.0, -math.radians(pitch_deg), 0.0)
        glock_root.keyframe_insert(data_path="location", frame=fr)
        glock_root.keyframe_insert(data_path="rotation_euler", frame=fr)

    # Glock visible strictly in Beats 1 & 6 (`1..300`, `1531..1800`)
    _set_hierarchy_visibility(glock_root, [(1, 300), (1531, 1800)], total_frames=total_frames)
    # Chambered brass hides cleanly at f=62 when World-Space brass casing ejects!
    _set_visibility_windows(chamber_brass, [(1, C.EV["casing_eject"] - 1)], total_frames=total_frames)

    muzzle_fx_root = _build_muzzle_flash_and_smoke(col, mats, total_frames=total_frames, glock_root=glock_root)
    brass_casing = _build_ejecting_brass_casing(col, mat_brass, total_frames=total_frames)

    return {
        "glock_root": glock_root,
        "glock_frame": frame_obj,
        "glock_slide": slide_obj,
        "glock_barrel": barrel_obj,
        "glock_guiderod": guiderod_obj,
        "glock_trigger": trig_obj,
        "glock_muzzle_fx_root": muzzle_fx_root,
        "brass_casing": brass_casing,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 2. Beat 1 `9mm` FMJ Bullet + Ribbed Slipstream + 5 Wavy Vortex Rings (f=58..201)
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
    If `tip_at_zero=True`, nose tip sits at `local X = 0.0` and rear base sits at `-L`.
    """
    bm = bmesh.new()
    L = 0.0155 * scale
    r_max = 0.00451 * scale  # 9.02mm OD
    x_off = -L if tip_at_zero else -0.5 * L

    # Build axial profile parameter s in [0.0 (rear base) .. 1.0 (nose tip)]
    s_vals: list[float] = []
    # Rear copper rolled base rim + cylinder + cannelure + smooth tangent ogive
    for k in range(axial_rings + 1):
        s_vals.append(k / float(axial_rings))

    rings: list[list[bmesh.types.BMVert]] = []
    ring_mats: list[int] = []

    # Optional recessed lead core base rings (`mat_idx = 1`)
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
            ring_mats.append(1)

    for s in s_vals:
        x = x_off + s * L
        # Outer jacket radius profile: tiny rear bevel -> cylindrical bearing band -> tangent ogive
        if s < 0.04:
            r = r_max * (0.86 + 0.14 * (s / 0.04))
        elif s <= 0.48:
            r = r_max
            # Crisp crimp cannelure groove at s ≈ 0.22
            dc = abs(s - 0.22)
            if dc < 0.025:
                r -= 0.045 * r_max * math.cos((dc / 0.025) * math.pi * 0.5)
        else:
            # Smooth tangent ogive nose (`u = 0..1` from shoulder to tip)
            u = (s - 0.48) / 0.52
            r = r_max * math.sqrt(max(0.0, 1.0 - u * u))
            r = max(r, 0.00022 * scale)

        # 6 helical land/groove rifling marks along bearing band (`s in [0.06, 0.50]`)
        rifle_env = 0.0
        if 0.06 <= s <= 0.50:
            rifle_env = math.sin(C.clamp((s - 0.06) / 0.44) * math.pi)
            rifle_env = min(1.0, rifle_env * 2.2)

        ring = []
        for i in range(radial_segs):
            ang = 2.0 * math.pi * i / radial_segs
            r_eff = r
            if rifle_env > 0.0:
                twist = ang + s * 0.85  # Helical right-hand rifling twist
                # Crisp trapezoidal 6-groove rifling profile
                groove = math.tanh(2.4 * math.cos(6.0 * twist))
                r_eff -= (0.026 * r_max) * rifle_env * (0.5 - 0.5 * groove)
            ring.append(bm.verts.new((x, r_eff * math.cos(ang), r_eff * math.sin(ang))))
        rings.append(ring)
        ring_mats.append(0)

    # Connect all rings with quad strips
    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        m_idx = 1 if (include_lead_base and k < 3) else 0
        for i in range(radial_segs):
            ni = (i + 1) % radial_segs
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = m_idx
            f.smooth = True

    # Cap nose pole and base pole
    f_nose = bm.faces.new(rings[-1])
    f_nose.material_index = 0
    f_nose.smooth = True
    f_rear = bm.faces.new(list(reversed(rings[0])))
    f_rear.material_index = 1 if include_lead_base else 0
    f_rear.smooth = True

    return bm


def _build_beat1_bullet_and_trails(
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
    )

    f_start = C.EV["gun_fire"]       # 58
    f_hit = C.EV["vest_hit_9mm"]     # 198
    f_end = 201

    b1_root = _create_empty("Beat1_Bullet9mm_Root", col, location=C.MUZZLE_WORLD, size=0.04)

    # 1.8x Hero-boosted spinning rifled 9mm FMJ slug
    bm_slug = _build_9mm_slug_bmesh(scale=1.8, radial_segs=36, axial_rings=18, include_lead_base=True, tip_at_zero=True)
    b1_bullet = _create_mesh_obj(
        "Beat1_Bullet9mm",
        bm_slug,
        col,
        [mat_copper, mat_lead],
        parent=b1_root,
        smooth=True,
    )

    # Open-ended ribbed glowing cyan slipstream wake (`end_fill_type="NOTHING"`)
    bm_wake = bmesh.new()
    w_segs = 32
    w_rings_spec = [
        (+0.002, 0.0085, 0.06),
        (-0.025, 0.0135, 0.14),
        (-0.085, 0.0210, 0.18),
        (-0.175, 0.0295, 0.22),
        (-0.290, 0.0380, 0.24),
        (-0.420, 0.0450, 0.26),
    ]
    w_rings = []
    for wx, wr, rib_amp in w_rings_spec:
        ring = []
        for i in range(w_segs):
            ang = 2.0 * math.pi * i / w_segs
            # 8 longitudinal aerodynamic slipstream ribs + gentle helical swirl
            rib = 1.0 + rib_amp * math.cos(8.0 * ang + wx * 12.0)
            rr = wr * rib
            ring.append(bm_wake.verts.new((wx, rr * math.cos(ang), rr * math.sin(ang))))
        w_rings.append(ring)
    for k in range(len(w_rings) - 1):
        ra, rb = w_rings[k], w_rings[k + 1]
        for i in range(w_segs):
            ni = (i + 1) % w_segs
            f = bm_wake.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = 0
            f.smooth = True

    b1_slipstream = _create_mesh_obj(
        "Beat1_Slipstream",
        bm_wake,
        col,
        [mat_vortex],
        parent=b1_root,
        smooth=True,
        visible_shadow=False,
    )

    # 5 Spaced wavy hollow cyan vortex rings trailing behind the bullet
    ring_specs = [
        # (dx_behind, major_r, minor_r, wave_amp_r, wave_amp_x, wave_freq, phase)
        (-0.048, 0.017, 0.0022, 0.0024, 0.0030, 5, 0.0),
        (-0.112, 0.025, 0.0025, 0.0035, 0.0040, 6, 1.1),
        (-0.188, 0.034, 0.0028, 0.0048, 0.0052, 5, 2.3),
        (-0.278, 0.044, 0.0031, 0.0062, 0.0065, 7, 3.5),
        (-0.378, 0.056, 0.0034, 0.0078, 0.0080, 6, 4.7),
    ]
    b1_rings: list[bpy.types.Object] = []
    muzzle_x = C.MUZZLE_WORLD[0]
    for idx, (dx, maj_r, min_r, war, wax, wf, ph) in enumerate(ring_specs):
        r_obj = _create_wavy_vortex_ring(
            f"Beat1_VortexRing_{idx}",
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
            parent=b1_root,
            location=(dx, 0.0, 0.0),
        )
        # Only reveal each vortex ring once its world X clears the Glock muzzle (`x > muzzle_x + 0.01`)!
        ring_appear = f_end
        for fr in range(f_start, f_end + 1):
            bx = C.beat1_bullet_pos_at(fr)[0]
            if bx + dx >= muzzle_x + 0.010:
                ring_appear = fr
                break
        for fr in range(ring_appear, f_end + 1, 6):
            dt = fr - ring_appear
            r_obj.rotation_euler = ((0.16 if idx % 2 == 0 else -0.14) * dt, 0.0, 0.0)
            r_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        r_obj.rotation_euler = ((0.16 if idx % 2 == 0 else -0.14) * (f_end - ring_appear), 0.0, 0.0)
        r_obj.keyframe_insert(data_path="rotation_euler", frame=f_end)
        _set_visibility_windows(r_obj, [(ring_appear, f_end)], total_frames=total_frames)
        b1_rings.append(r_obj)

    # Animate Beat 1 bullet position, rapid X spin, and muzzle-clamped slipstream length
    sample_frames = sorted(set(list(range(f_start, f_start + 16)) + list(range(f_start, f_end + 1, 4)) + [f_hit, f_end]))
    for fr in sample_frames:
        pos = C.beat1_bullet_pos_at(fr)
        b1_root.location = pos
        b1_root.keyframe_insert(data_path="location", frame=fr)

        # Rapid rifling spin on X (creates realistic copper specular motion-blur streaks)
        b1_bullet.rotation_euler = (1.35 * (fr - f_start), 0.0, 0.0)
        b1_bullet.keyframe_insert(data_path="rotation_euler", frame=fr)

        # Clamp slipstream length so it emerges cleanly out of the muzzle without poking behind slide!
        dist_from_muzzle = max(0.015, pos[0] - muzzle_x)
        sx = C.clamp(dist_from_muzzle / 0.42, 0.04, 1.0)
        b1_slipstream.scale = (sx, 0.55 + 0.45 * sx, 0.55 + 0.45 * sx)
        b1_slipstream.rotation_euler = (-0.22 * (fr - f_start), 0.0, 0.0)
        b1_slipstream.keyframe_insert(data_path="scale", frame=fr)
        b1_slipstream.keyframe_insert(data_path="rotation_euler", frame=fr)

    _set_action_interp(b1_root, ("location",), interp="LINEAR")
    _set_visibility_windows(b1_root, [(f_start, f_end)], total_frames=total_frames)
    _set_visibility_windows(b1_bullet, [(f_start, f_end)], total_frames=total_frames)
    _set_visibility_windows(b1_slipstream, [(f_start, f_end)], total_frames=total_frames)

    return {
        "beat1_bullet_root": b1_root,
        "beat1_bullet": b1_bullet,
        "beat1_slipstream": b1_slipstream,
        "beat1_vortex_rings": b1_rings,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 3. Beat 2 Macro Progressive-Mushrooming `9mm` Slug (`STAGE_KEVLAR`, f=301..600)
# ─────────────────────────────────────────────────────────────────────────────

def _build_beat2_macro_mushroom_slug(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Ultra-detailed 3.5x macro scale 9mm FMJ (~31.6mm dia, ~54.3mm L) with exposed lead core base,
    6 helical rifling lands/grooves, and a real Blender Shape Key `"Mushroom"` that compresses X
    to `0.42x` while flaring & petaling the copper nose radially outward to `1.78x` radius with
    6 organic curled copper petals!
    """
    mat_copper = _mat(mats, "copper_jacket", rgba=(0.82, 0.42, 0.18, 1.0), metallic=0.96, roughness=0.20)
    mat_lead = _mat(mats, "lead_core", rgba=(0.36, 0.38, 0.41, 1.0), metallic=0.88, roughness=0.42)

    scale_fac = 3.5
    L = 0.0155 * scale_fac        # 0.05425 m
    r_base = 0.00451 * scale_fac  # 0.015785 m (~31.57 mm dia!)

    b2_root = _create_empty("Beat2_Bullet9mm_Root", col, location=C.beat2_bullet_world_at(301), size=0.05)

    # High-res 72 x 28 macro mesh for razor-sharp 4K rifling grooves & curled copper petals!
    bm = _build_9mm_slug_bmesh(
        scale=scale_fac,
        radial_segs=72,
        axial_rings=28,
        include_lead_base=True,
        tip_at_zero=True,  # Nose tip sits at local X = 0.000 => kisses Kevlar front face at X=20.000!
    )
    b2_bullet = _create_mesh_obj(
        "Beat2_Bullet9mm_Macro",
        bm,
        col,
        [mat_copper, mat_lead],
        parent=b2_root,
        smooth=True,
    )

    # ── Create Real Blender Shape Key `"Mushroom"` ──
    b2_bullet.shape_key_add(name="Basis", from_mix=False)
    sk_mush = b2_bullet.shape_key_add(name="Mushroom", from_mix=False)

    mesh_data = b2_bullet.data
    for idx, v in enumerate(mesh_data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        # Normalized axial coordinate: s=0 at rear base (-L), s=1 at front nose tip (0.0)
        s = C.clamp(1.0 + x / L, 0.0, 1.0)
        r = math.hypot(y, z)
        theta = math.atan2(z, y)

        # 6 irregular organic mushroom petals around circumference
        petal_wave = 0.5 + 0.5 * math.cos(
            6.0 * theta + 0.32 * math.sin(2.0 * theta) + 0.18 * math.cos(3.0 * theta - 0.5)
        )
        asym = 1.0 + 0.10 * math.sin(2.0 * theta + 0.6) + 0.06 * math.cos(3.0 * theta - 0.8)

        # 1. Axial compression to 0.42x while keeping front face anchored near X = 0.000 against Kevlar!
        if s <= 0.72:
            # Rear base compresses forward from -L to -0.42*L smoothly
            x_new = x * 0.42
        else:
            # Ogive nose flattens into a broad mushroom anvil right against Kevlar front face
            u_nose = (s - 0.72) / 0.28  # 0..1
            x_new = (-0.28 * L * 0.42) * (1.0 - u_nose) ** 1.65
            # Slight concave Kevlar fabric pocket dimple at very center + petals curling backward (-X)
            petal_curl_back = -0.0068 * (petal_wave ** 1.5) * math.sin(u_nose * math.pi) * asym
            x_new += petal_curl_back

        # 2. Radial flaring up to 1.78x radius on the 6 curled mushroom petals!
        # Radial bell curve peaks cleanly on the flared copper shoulder/rim (`s ~ 0.50..0.78`)
        flare_env = C.smootherstep(C.clamp((s - 0.10) / 0.55))
        if r > 1e-4:
            rim_bell = math.sin(C.clamp((s - 0.14) / 0.84) * math.pi) ** 0.75
            # 6 distinct curled petals: valley ~1.44x, petal peaks reach full 1.78x!
            petal_mult = 1.0 + flare_env * rim_bell * (0.44 + 0.36 * (petal_wave ** 1.15)) * (0.94 + 0.06 * asym)
            if s <= 0.58:
                # Cylindrical bearing band + lower ogive shoulder flares smoothly outward
                r_new = r * petal_mult
            else:
                # Upper ogive flattens radially into broad mushroom anvil disk tapering smoothly toward center
                u_disk = (s - 0.58) / 0.42  # 0 at peak petal rim -> 1 at nose center
                rim_r = r_base * (1.42 + 0.36 * (petal_wave ** 1.15)) * (0.94 + 0.06 * asym)
                r_new = rim_r * ((1.0 - u_disk * 0.94) ** 0.78)
            r_new = min(r_new, 1.78 * r_base * (0.97 + 0.03 * asym))
            y_new = r_new * math.cos(theta)
            z_new = r_new * math.sin(theta)
        else:
            y_new, z_new = y, z

        sk_mush.data[idx].co = Vector((x_new, y_new, z_new))

    # ── Animate Position, Decelerating Rifling Spin, and Shape Key `"Mushroom"` (`f=301..600`) ──
    f_catch = C.EV["kevlar_catch_start"]      # 345
    f_peak = C.EV["bullet_mushroom_peak"]     # 465

    # Integrate angular spin frame-by-frame so spin decelerates smoothly as Kevlar catches the slug!
    spin_angle = 0.0
    spin_by_frame: dict[int, float] = {301: 0.0}
    for fr in range(302, 601):
        m = C.beat2_bullet_mushroom_at(fr)
        omega = 0.52 * ((1.0 - m) ** 1.85)  # Rapid spin during approach, arrests cleanly as it mushrooms!
        spin_angle += omega
        spin_by_frame[fr] = spin_angle

    sample_frames = sorted(
        set(
            list(range(301, f_catch, 4))
            + list(range(f_catch, f_peak + 1, 2))
            + list(range(f_peak, 601, 4))
            + [301, f_catch, f_peak, 600]
        )
    )
    for fr in sample_frames:
        b2_root.location = C.beat2_bullet_world_at(fr)
        b2_root.keyframe_insert(data_path="location", frame=fr)

        b2_bullet.rotation_euler = (spin_by_frame[fr], 0.0, 0.0)
        b2_bullet.keyframe_insert(data_path="rotation_euler", frame=fr)

        sk_mush.value = C.beat2_bullet_mushroom_at(fr)
        sk_mush.keyframe_insert(data_path="value", frame=fr)

    _set_visibility_windows(b2_root, [(301, 600)], total_frames=total_frames)
    _set_visibility_windows(b2_bullet, [(301, 600)], total_frames=total_frames)
    return b2_root, b2_bullet


# ─────────────────────────────────────────────────────────────────────────────
# 4. Beat 4 Real CC0 Steel Knife (`STAGE_KNIFE`, f=901..1200)
# ─────────────────────────────────────────────────────────────────────────────

def _collect_descendant_meshes(root: bpy.types.Object) -> list[bpy.types.Object]:
    out: list[bpy.types.Object] = []
    stack = [root]
    seen: set[int] = set()
    while stack:
        cur = stack.pop()
        if id(cur) in seen:
            continue
        seen.add(id(cur))
        if cur.type == "MESH":
            out.append(cur)
        stack.extend(list(cur.children))
    return out


def _world_verts(meshes: list[bpy.types.Object]) -> list[Vector]:
    pts: list[Vector] = []
    for m_obj in meshes:
        mw = m_obj.matrix_world
        for v in m_obj.data.vertices:
            pts.append(mw @ v.co)
    return pts


def _polish_cc0_knife_blade_materials(meshes: list[bpy.types.Object]) -> None:
    """
    Boost specular edge polish ONLY on blade meshes (keeping handle wood/polymer realistic!)
    so the stainless steel catches a razor-sharp Mode D rim highlight on the dark satin stage.
    """
    blade_meshes = [m for m in meshes if "blade" in m.name.lower()]
    if not blade_meshes:
        # Single-mesh knife: gently polish without destroying non-metallic areas
        blade_meshes = meshes

    for m_obj in blade_meshes:
        is_dedicated_blade = "blade" in m_obj.name.lower()
        for slot in m_obj.material_slots:
            orig_mat = slot.material
            if orig_mat is None or not orig_mat.use_nodes or orig_mat.node_tree is None:
                continue
            mat = orig_mat.copy()
            mat.name = f"{orig_mat.name}_PolishedBlade"
            slot.material = mat
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue

            # Polish Roughness -> lower/glossier steel glint
            rough_in = bsdf.inputs.get("Roughness")
            if rough_in is not None:
                if rough_in.is_linked:
                    src = rough_in.links[0].from_socket
                    n_mul = nt.nodes.new("ShaderNodeMath")
                    n_mul.operation = "MULTIPLY"
                    n_mul.use_clamp = True
                    n_mul.inputs[1].default_value = 0.36 if is_dedicated_blade else 0.62
                    nt.links.new(src, n_mul.inputs[0])
                    n_max = nt.nodes.new("ShaderNodeMath")
                    n_max.operation = "MAXIMUM"
                    n_max.inputs[1].default_value = 0.065
                    nt.links.new(n_mul.outputs["Value"], n_max.inputs[0])
                    nt.links.new(n_max.outputs["Value"], rough_in)
                else:
                    rough_in.default_value = 0.11 if is_dedicated_blade else max(0.14, float(rough_in.default_value) * 0.5)

            # Ensure high Metallic on dedicated blade mesh
            if is_dedicated_blade:
                met_in = bsdf.inputs.get("Metallic")
                if met_in is not None:
                    if met_in.is_linked:
                        src = met_in.links[0].from_socket
                        n_m = nt.nodes.new("ShaderNodeMath")
                        n_m.operation = "MAXIMUM"
                        n_m.use_clamp = True
                        n_m.inputs[1].default_value = 0.92
                        nt.links.new(src, n_m.inputs[0])
                        nt.links.new(n_m.outputs["Value"], met_in)
                    else:
                        met_in.default_value = 0.95

                # Subtle bright steel value lift so blade bevel pops against dark Mode D satin stage
                col_in = bsdf.inputs.get("Base Color")
                if col_in is not None and col_in.is_linked:
                    src = col_in.links[0].from_socket
                    n_hsv = nt.nodes.new("ShaderNodeHueSaturation")
                    n_hsv.inputs["Saturation"].default_value = 0.85
                    n_hsv.inputs["Value"].default_value = 1.28
                    nt.links.new(src, n_hsv.inputs["Color"])
                    nt.links.new(n_hsv.outputs["Color"], col_in)

                if "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 0.45
                if "Coat Roughness" in bsdf.inputs:
                    bsdf.inputs["Coat Roughness"].default_value = 0.05
                if "Anisotropic" in bsdf.inputs:
                    bsdf.inputs["Anisotropic"].default_value = 0.45


def _auto_orient_cc0_knife_to_plus_x(
    knife_root: bpy.types.Object,
    cc0_root: bpy.types.Object,
) -> None:
    """
    Inspect the imported CC0 knife bounding box & blade/handle geometry and automatically rotate
    `cc0_root` inside `knife_root` so:
      1. Sharp blade point faces strictly **`+X`**
      2. Thin blade flat faces **`±Y`** (broad specular face directly facing `-Y` camera!)
      3. Spine faces **`+Z`**, razor cutting edge faces **`-Z`**
      4. Exact sharp blade tip sits at **`knife_root` local `(0.0, 0.0, 0.0)`**!
    """
    cc0_root.parent = knife_root
    bpy.context.view_layer.update()

    meshes = _collect_descendant_meshes(cc0_root)
    if not meshes:
        return
    all_pts = _world_verts(meshes)
    if not all_pts:
        return

    min_v = Vector((min(p.x for p in all_pts), min(p.y for p in all_pts), min(p.z for p in all_pts)))
    max_v = Vector((max(p.x for p in all_pts), max(p.y for p in all_pts), max(p.z for p in all_pts)))
    dims = max_v - min_v
    spans = [dims.x, dims.y, dims.z]

    max_axis = spans.index(max(spans))
    min_axis = spans.index(min(spans))
    if min_axis == max_axis:
        min_axis = (max_axis + 1) % 3
    width_axis = 3 - max_axis - min_axis

    # Determine which end of `max_axis` is the sharp blade tip (+1 or -1)
    blade_meshes = [m for m in meshes if "blade" in m.name.lower()]
    handle_meshes = [m for m in meshes if "handle" in m.name.lower()]
    if blade_meshes and handle_meshes:
        b_pts = _world_verts(blade_meshes)
        h_pts = _world_verts(handle_meshes)
        b_mean = sum(p[max_axis] for p in b_pts) / max(1, len(b_pts))
        h_mean = sum(p[max_axis] for p in h_pts) / max(1, len(h_pts))
        tip_sign = 1.0 if b_mean >= h_mean else -1.0
    else:
        # Fallback: compare cross-sectional spread in top 15% vs bottom 15% (sharp tip is narrower!)
        lo, hi = min_v[max_axis], max_v[max_axis]
        span_l = max(1e-6, hi - lo)
        lo_pts = [p for p in all_pts if p[max_axis] <= lo + 0.15 * span_l]
        hi_pts = [p for p in all_pts if p[max_axis] >= hi - 0.15 * span_l]

        def _area(pts_sub: list[Vector]) -> float:
            if len(pts_sub) < 2:
                return 1e9
            s1 = max(p[min_axis] for p in pts_sub) - min(p[min_axis] for p in pts_sub)
            s2 = max(p[width_axis] for p in pts_sub) - min(p[width_axis] for p in pts_sub)
            return s1 * s2

        tip_sign = 1.0 if _area(hi_pts) <= _area(lo_pts) else -1.0

    # Determine which side of `width_axis` is the thicker spine (+Z) vs sharp cutting edge (-Z)
    ref_pts = _world_verts(blade_meshes) if blade_meshes else all_pts
    r_lo = min(p[max_axis] for p in ref_pts)
    r_hi = max(p[max_axis] for p in ref_pts)
    r_mid = [p for p in ref_pts if r_lo + 0.35 * (r_hi - r_lo) <= p[max_axis] <= r_lo + 0.78 * (r_hi - r_lo)]
    spine_sign = 1.0
    if len(r_mid) >= 8:
        w_min = min(p[width_axis] for p in r_mid)
        w_max = max(p[width_axis] for p in r_mid)
        w_span = max(1e-6, w_max - w_min)
        pos_edge = [p for p in r_mid if p[width_axis] >= w_max - 0.18 * w_span]
        neg_edge = [p for p in r_mid if p[width_axis] <= w_min + 0.18 * w_span]
        t_pos = (max(p[min_axis] for p in pos_edge) - min(p[min_axis] for p in pos_edge)) if pos_edge else 0.0
        t_neg = (max(p[min_axis] for p in neg_edge) - min(p[min_axis] for p in neg_edge)) if neg_edge else 0.0
        # Thicker side is spine -> map to +Z; sharper thin side -> -Z!
        spine_sign = 1.0 if t_pos >= t_neg else -1.0

    def _axis_vec(axis_i: int, sgn: float) -> Vector:
        v = [0.0, 0.0, 0.0]
        v[axis_i] = sgn
        return Vector(v)

    e_tip = _axis_vec(max_axis, tip_sign)        # Maps to +X
    e_spine = _axis_vec(width_axis, spine_sign)  # Maps to +Z
    e_flat = e_spine.cross(e_tip).normalized()   # Maps to +Y (right-handed: +Z x +X = +Y)

    # Row matrix R maps: R @ e_tip = (1,0,0), R @ e_flat = (0,1,0), R @ e_spine = (0,0,1), det(R)=+1
    rot_mat = Matrix((
        (e_tip.x, e_tip.y, e_tip.z),
        (e_flat.x, e_flat.y, e_flat.z),
        (e_spine.x, e_spine.y, e_spine.z),
    ))
    cc0_root.rotation_euler = rot_mat.to_euler("XYZ")
    bpy.context.view_layer.update()

    # Pin the exact sharp blade tip vertex to `knife_root` local `(0.0, 0.0, 0.0)`!
    tip_candidates = _world_verts(blade_meshes) if blade_meshes else _world_verts(meshes)
    if tip_candidates:
        tip_pt = max(tip_candidates, key=lambda p: p.x)
        cc0_root.location = Vector(cc0_root.location) - Vector((tip_pt.x, tip_pt.y, tip_pt.z))
        bpy.context.view_layer.update()


def _build_fallback_tactical_knife(
    col: bpy.types.Collection,
    parent: bpy.types.Object,
    mats: dict[str, Any],
) -> bpy.types.Object:
    """High-detail beveled 280mm stainless combat/kitchen knife fallback (tip at exact local X=0.0)."""
    mat_blade = _mat(mats, "knife_steel", rgba=(0.82, 0.85, 0.88, 1.0), metallic=0.96, roughness=0.11, coat=0.40)
    mat_handle = _mat(mats, "glock_polymer", rgba=(0.055, 0.052, 0.050, 1.0), metallic=0.0, roughness=0.48)
    mat_rivet = _mat(mats, "brass_casing", rgba=(0.82, 0.72, 0.45, 1.0), metallic=0.95, roughness=0.22)

    bm = bmesh.new()

    # 1. Drop-point hollow-ground stainless blade (`X = -0.158 .. 0.000`, tip at exact 0.000!)
    # Cross-section stations along X: (x, z_edge, z_grind, z_spine, half_t_edge, half_t_grind, half_t_spine)
    blade_stations = [
        (-0.158, -0.0155, -0.0020, +0.0125, 0.0018, 0.0018, 0.0018),  # Ricasso choil
        (-0.146, -0.0165, -0.0025, +0.0125, 0.00018, 0.0015, 0.0018),
        (-0.105, -0.0160, -0.0020, +0.0124, 0.00015, 0.0014, 0.0017),
        (-0.060, -0.0140, -0.0012, +0.0116, 0.00013, 0.0012, 0.0015),
        (-0.025, -0.0085, -0.0005, +0.0078, 0.00010, 0.0008, 0.0010),
        (-0.006, -0.0026, -0.0002, +0.0026, 0.00007, 0.0004, 0.0005),
        (0.000,   0.0000,  0.0000,  0.0000, 0.00004, 0.0001, 0.0001),  # Exact sharp tip at (0,0,0)!
    ]
    b_rings = []
    for x, ze, zg, zs, te, tg, ts in blade_stations:
        ring = [
            bm.verts.new((x, -te, ze)),
            bm.verts.new((x, +te, ze)),
            bm.verts.new((x, +tg, zg)),
            bm.verts.new((x, +ts, zs)),
            bm.verts.new((x, -ts, zs)),
            bm.verts.new((x, -tg, zg)),
        ]
        b_rings.append(ring)
    for k in range(len(b_rings) - 1):
        ra, rb = b_rings[k], b_rings[k + 1]
        for j in range(6):
            jn = (j + 1) % 6
            f = bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
            f.material_index = 0
            f.smooth = False
    bm.faces.new(list(reversed(b_rings[0]))).material_index = 0
    bm.faces.new(b_rings[-1]).material_index = 0

    # 2. Stainless Bolster / Finger Guard (`X = -0.168 .. -0.156`)
    _add_box_to_bm(bm, -0.168, -0.156, -0.0082, +0.0082, -0.0210, +0.0145, mat_idx=0, bevel_offset=0.0012, bevel_segments=2)

    # 3. Contoured Ergonomic Handle (`X = -0.280 .. -0.166`, total length = 280mm!)
    h_stations = [
        (-0.280, -0.0135, +0.0110, 0.0078),
        (-0.264, -0.0165, +0.0130, 0.0094),
        (-0.232, -0.0145, +0.0142, 0.0098),
        (-0.195, -0.0135, +0.0130, 0.0090),
        (-0.166, -0.0140, +0.0128, 0.0080),
    ]
    h_rings = []
    for x, zb, zt, hy in h_stations:
        zm = 0.5 * (zb + zt)
        hz = 0.5 * (zt - zb)
        ring = []
        for i in range(12):
            ang = 2.0 * math.pi * i / 12
            ring.append(bm.verts.new((x, hy * math.cos(ang), zm + hz * math.sin(ang))))
        h_rings.append(ring)
    for k in range(len(h_rings) - 1):
        ra, rb = h_rings[k], h_rings[k + 1]
        for i in range(12):
            ni = (i + 1) % 12
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = 1
            f.smooth = True
    bm.faces.new(list(reversed(h_rings[0]))).material_index = 1
    bm.faces.new(h_rings[-1]).material_index = 1

    # 4. Three Full-Tang Rivets along Handle
    for rx in (-0.256, -0.224, -0.192):
        _add_y_cylinder_to_bm(bm, cx=rx, y0=-0.0101, y1=+0.0101, cz=0.000, radius=0.0028, segs=16, mat_idx=2)

    return _create_mesh_obj(
        "HeroKnife_Fallback",
        bm,
        col,
        [mat_blade, mat_handle, mat_rivet],
        parent=parent,
        smooth=True,
    )


def _build_beat4_cc0_knife(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> tuple[bpy.types.Object, bpy.types.Object, bool]:
    """
    Beat 4 Real CC0 Poly Haven `fish_knife` oriented strictly along `+X` with tip at `local X = 0.0`,
    driven along `(C.beat4_knife_tip_x_at(f), STAGE_KNIFE[1] + 0.030, STAGE_KNIFE[2])` across f=901..1200.
    """
    knife_root = _create_empty("Knife_Root", col, location=(0.0, 0.0, 0.0), size=0.05)
    used_cc0 = False

    try:
        cc0_knife = cc0_assets.load_polyhaven_model(
            "fish_knife",
            res="2k",
            root_name="HeroKnife_CC0",
            collection=col,
            target_max_dim_m=0.28,
            ground_z0=False,
        )
        _auto_orient_cc0_knife_to_plus_x(knife_root, cc0_knife)
        _polish_cc0_knife_blade_materials(_collect_descendant_meshes(cc0_knife))
        child_root = cc0_knife
        used_cc0 = True
    except Exception as exc:  # noqa: BLE001
        print(f"[weapons_asset] Poly Haven fish_knife unavailable ({exc}); building beveled tactical fallback.")
        child_root = _build_fallback_tactical_knife(col, knife_root, mats)

    # Animate `Knife_Root` across Beat 4 (`f=901..1200`), slicing beside the stopped 9mm (`Y + 0.030`)
    sy = C.STAGE_KNIFE[1] + 0.030
    sz = C.STAGE_KNIFE[2]
    f_touch = C.EV["knife_touch"]          # 965
    f_slice = C.EV["fiber_slice_through"]  # 1040
    f_exit = C.EV["knife_full_exit"]       # 1120

    sample_frames = sorted(
        set(
            list(range(901, f_touch, 4))
            + list(range(f_touch, f_exit + 1, 2))
            + list(range(f_exit, 1201, 5))
            + [901, f_touch, f_slice, f_exit, 1200]
        )
    )
    for fr in sample_frames:
        tip_x = C.beat4_knife_tip_x_at(fr)
        knife_root.location = (tip_x, sy, sz)
        # Subtle realistic slicing pressure roll around the anchored tip (zero tip X drift!)
        if f_touch <= fr <= f_exit:
            u = (fr - f_touch) / float(f_exit - f_touch)
            roll_deg = 2.4 * math.sin(u * math.pi)
            pitch_deg = -1.2 * math.sin(u * math.pi)
        else:
            roll_deg = 0.0
            pitch_deg = 0.0
        knife_root.rotation_euler = (math.radians(roll_deg), math.radians(pitch_deg), 0.0)
        knife_root.keyframe_insert(data_path="location", frame=fr)
        knife_root.keyframe_insert(data_path="rotation_euler", frame=fr)

    _set_hierarchy_visibility(knife_root, [(901, 1200)], total_frames=total_frames)
    return knife_root, child_root, used_cc0


# ─────────────────────────────────────────────────────────────────────────────
# 5. Beat 5 `5.56mm NATO` Green-Tip Rifle Round + 6 Macro Vortex Tori (f=1201..1530)
# ─────────────────────────────────────────────────────────────────────────────

def _build_beat5_rifle_round_and_vortices(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Sleek 3.2x macro `5.56x45mm NATO M855` spitzer boat-tail rifle projectile:
      - Copper jacket (`mats["copper_jacket"]`) + emerald-green painted penetrator tip
        (`mats["rifle_green_tip"]`) + internal hardened steel penetrator core visible on erosion.
      - Driven along `C.beat5_rifle_round_world_at(f)` with rapid spin + 6 spaced wavy hollow
        cyan vortex tori (`mats["vortex_cyan"]`, outer ring reaching macro bokeh foreground!).
      - At `f=1296` (`ceramic_shatter_hit`), nose crushes/erodes (`scale_x: 1.0 -> 0.25`) +
        radial splay shape key as it pulverizes into the SiC ceramic fracture cone!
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
    )

    scale_fac = 3.2
    L = 0.0230 * scale_fac        # 73.6 mm macro length
    r_max = 0.00285 * scale_fac   # 18.24 mm macro OD

    b5_root = _create_empty("Beat5_Rifle556_Root", col, location=C.beat5_rifle_round_world_at(1201), size=0.05)

    # ── A. Outer M855 Spitzer Boat-Tail Jacket + Emerald-Green Tip (`local X = -L .. 0.0`) ──
    bm_j = bmesh.new()
    rad_segs = 56
    ax_steps = 32
    rings = []
    ring_s: list[float] = []

    # Rear recessed lead base at boat-tail (`mat_idx = 2`)
    for s_l, r_l in [(0.008, 0.00025 * scale_fac), (0.006, r_max * 0.58), (0.001, r_max * 0.72)]:
        ring = []
        for i in range(rad_segs):
            ang = 2.0 * math.pi * i / rad_segs
            ring.append(bm_j.verts.new((-L + s_l * L, r_l * math.cos(ang), r_l * math.sin(ang))))
        rings.append(ring)
        ring_s.append(-1.0)  # sentinel for lead base

    for k in range(ax_steps + 1):
        s = k / float(ax_steps)
        x = -L + s * L
        if s < 0.14:
            # 9° tapered boat-tail (`0.76 * r_max -> 1.00 * r_max`)
            u = s / 0.14
            r = r_max * (0.76 + 0.24 * u)
        elif s <= 0.44:
            # Cylindrical bearing band + machined crimp cannelure at s ≈ 0.34
            r = r_max
            dc = abs(s - 0.34)
            if dc < 0.022:
                r -= 0.055 * r_max * math.cos((dc / 0.022) * math.pi * 0.5)
        else:
            # Sleek needle-sharp secant/tangent spitzer ogive (`s = 0.44..1.00`)
            u = (s - 0.44) / 0.56
            r = r_max * ((1.0 - u ** 1.72) ** 0.68)
            r = max(r, 0.00018 * scale_fac)

        # 6 crisp helical rifling grooves along bearing band (`s in [0.15, 0.45]`)
        rifle_env = 0.0
        if 0.15 <= s <= 0.45:
            rifle_env = min(1.0, math.sin(C.clamp((s - 0.15) / 0.30) * math.pi) * 2.4)

        ring = []
        for i in range(rad_segs):
            ang = 2.0 * math.pi * i / rad_segs
            r_eff = r
            if rifle_env > 0.0:
                twist = ang + s * 1.15
                groove = math.tanh(2.5 * math.cos(6.0 * twist))
                r_eff -= (0.028 * r_max) * rifle_env * (0.5 - 0.5 * groove)
            ring.append(bm_j.verts.new((x, r_eff * math.cos(ang), r_eff * math.sin(ang))))
        rings.append(ring)
        ring_s.append(s)

    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        s_mid = 0.5 * (ring_s[k] + ring_s[k + 1])
        if ring_s[k] < 0.0:
            m_idx = 2  # Lead base
        elif s_mid >= 0.72:
            m_idx = 1  # Unmistakable M855 emerald-green painted penetrator tip (front 28%)!
        else:
            m_idx = 0  # Copper jacket
        for i in range(rad_segs):
            ni = (i + 1) % rad_segs
            f = bm_j.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = m_idx
            f.smooth = True

    f_tip = bm_j.faces.new(rings[-1])
    f_tip.material_index = 1
    f_tip.smooth = True
    f_base = bm_j.faces.new(list(reversed(rings[0])))
    f_base.material_index = 2
    f_base.smooth = True

    b5_jacket = _create_mesh_obj(
        "Beat5_Rifle556_Jacket",
        bm_j,
        col,
        [mat_copper, mat_green, mat_lead],
        parent=b5_root,
        smooth=True,
    )

    # Subtle `"ErodeSplay"` Shape Key on outer jacket so copper flares/strips open as it crushes!
    b5_jacket.shape_key_add(name="Basis", from_mix=False)
    sk_erode = b5_jacket.shape_key_add(name="ErodeSplay", from_mix=False)
    for idx, v in enumerate(b5_jacket.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        s = C.clamp(1.0 + x / L, 0.0, 1.0)
        r = math.hypot(y, z)
        ang = math.atan2(z, y)
        if s > 0.30 and r > 1e-4:
            u = (s - 0.30) / 0.70
            shred = 1.0 + 0.52 * (u ** 1.2) * (0.65 + 0.35 * math.cos(5.0 * ang + 0.4 * math.sin(2.0 * ang)))
            sk_erode.data[idx].co = Vector((x * (1.0 - 0.35 * u), y * shred, z * shred))
        else:
            sk_erode.data[idx].co = Vector((x, y, z))

    # ── B. Internal Hardened Steel Penetrator Core (`visible as jacket erodes at f=1296!`) ──
    bm_core = bmesh.new()
    core_profile = [
        (-0.48 * L, 0.0002),
        (-0.48 * L, 0.62 * r_max),
        (-0.26 * L, 0.62 * r_max),
        (-0.08 * L, 0.28 * r_max),
        (-0.015 * L, 0.0005 * scale_fac),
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

    b5_core = _create_mesh_obj(
        "Beat5_Rifle556_SteelCore",
        bm_core,
        col,
        [mat_steel],
        parent=b5_root,
        smooth=True,
    )

    # ── C. 6 Spaced Wavy-Displaced Hollow Cyan Vortex Tori (nearest ring ~0.28m from camera for bokeh!) ──
    vortex_specs = [
        # (dx_behind, major_r, minor_r, wave_amp_r, wave_amp_x, wave_freq, phase)
        (-0.048, 0.022, 0.0022, 0.0026, 0.0030, 5, 0.0),
        (-0.102, 0.036, 0.0026, 0.0044, 0.0045, 6, 1.0),
        (-0.168, 0.056, 0.0031, 0.0068, 0.0060, 5, 2.1),
        (-0.244, 0.084, 0.0036, 0.0098, 0.0080, 7, 3.2),
        (-0.335, 0.122, 0.0043, 0.0140, 0.0105, 6, 4.3),
        (-0.440, 0.175, 0.0052, 0.0195, 0.0135, 8, 5.4),  # Foreground bokeh Mach ring!
    ]
    b5_rings: list[bpy.types.Object] = []
    f_hit = C.EV["ceramic_shatter_hit"]  # 1296
    f_sil = C.EV["bgm_silence_start"]    # 1275
    f_vortex_end = 1326

    for idx, (dx, maj_r, min_r, war, wax, wf, ph) in enumerate(vortex_specs):
        r_obj = _create_wavy_vortex_ring(
            f"Beat5_VortexRing_{idx}",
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
            parent=b5_root,
            location=(dx, 0.0, 0.0),
        )
        # Spin steadily during supersonic flight, then expand & dissipate upon ceramic impact (f=1296..1326)!
        dir_s = 1.0 if idx % 2 == 0 else -1.0
        for fr in sorted(set(list(range(1201, f_hit + 1, 6)) + list(range(f_hit, f_vortex_end + 1, 3)) + [f_sil, f_hit, f_vortex_end])):
            if fr <= f_hit:
                sc = 1.0 + 0.06 * math.sin(0.14 * (fr - 1201) + idx)
                r_obj.scale = (1.0, sc, sc)
                r_obj.location = (dx, 0.0, 0.0)
                r_obj.rotation_euler = (dir_s * 0.18 * (fr - 1201), 0.0, 0.0)
            else:
                u = (fr - f_hit) / float(f_vortex_end - f_hit)
                sc_rad = 1.0 + 1.45 * C.smoothstep(u)
                sc_x = max(0.08, 1.0 - 0.85 * u)
                r_obj.scale = (sc_x, sc_rad, sc_rad)
                r_obj.location = (dx * (1.0 - 0.55 * u), 0.0, 0.0)
                r_obj.rotation_euler = (dir_s * (0.18 * (f_hit - 1201) + 0.06 * (fr - f_hit)), 0.0, 0.0)
            r_obj.keyframe_insert(data_path="scale", frame=fr)
            r_obj.keyframe_insert(data_path="location", frame=fr)
            r_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

        _set_visibility_windows(r_obj, [(1201, f_vortex_end)], total_frames=total_frames)
        b5_rings.append(r_obj)

    # ── D. Animate Rifle Round Trajectory, 0.08x Slow-Mo Spin & Impact Crush (`scale_x: 1.0 -> 0.25`) ──
    spin_ang = 0.0
    spin_map: dict[int, float] = {1201: 0.0}
    for fr in range(1202, 1531):
        if fr < f_sil:
            omega = 0.82
        elif fr <= f_hit:
            # Dramatic 0.08x slow-mo spin ramp during BGM silence drop (f=1275..1296)!
            u = (fr - f_sil) / float(f_hit - f_sil)
            omega = 0.82 * (1.0 - 0.72 * C.smoothstep(u))
        else:
            u = C.clamp((fr - f_hit) / 24.0)
            omega = 0.22 * ((1.0 - u) ** 2.0)
        spin_ang += omega
        spin_map[fr] = spin_ang

    sample_frames = sorted(
        set(
            list(range(1201, f_sil, 4))
            + list(range(f_sil, f_hit + 32, 2))
            + list(range(f_hit + 32, 1531, 6))
            + [1201, f_sil, f_hit, f_hit + 24, 1530]
        )
    )
    for fr in sample_frames:
        b5_root.location = C.beat5_rifle_round_world_at(fr)
        b5_root.keyframe_insert(data_path="location", frame=fr)

        if fr <= f_hit:
            sx_j = 1.0
            syz_j = 1.0
            erode_v = 0.0
            sx_c = 1.0
            syz_c = 1.0
            cx_off = 0.0
        else:
            u = C.smootherstep((fr - f_hit) / 26.0)
            # Outer copper/green-tip jacket rapidly crushes/erodes: scale_x 1.0 -> 0.25!
            sx_j = 1.0 - 0.75 * u
            syz_j = 1.0 + 0.42 * u
            erode_v = u
            # Hardened internal steel penetrator protrudes & blunts against ceramic fracture cone!
            sx_c = 1.0 - 0.45 * u
            syz_c = 1.0 + 0.22 * u
            cx_off = 0.008 * u

        b5_jacket.scale = (sx_j, syz_j, syz_j)
        b5_jacket.rotation_euler = (spin_map[fr], 0.0, 0.0)
        b5_jacket.keyframe_insert(data_path="scale", frame=fr)
        b5_jacket.keyframe_insert(data_path="rotation_euler", frame=fr)

        sk_erode.value = erode_v
        sk_erode.keyframe_insert(data_path="value", frame=fr)

        b5_core.location = (cx_off, 0.0, 0.0)
        b5_core.scale = (sx_c, syz_c, syz_c)
        b5_core.rotation_euler = (spin_map[fr], 0.0, 0.0)
        b5_core.keyframe_insert(data_path="location", frame=fr)
        b5_core.keyframe_insert(data_path="scale", frame=fr)
        b5_core.keyframe_insert(data_path="rotation_euler", frame=fr)

    _set_visibility_windows(b5_root, [(1201, 1530)], total_frames=total_frames)
    _set_visibility_windows(b5_jacket, [(1201, 1530)], total_frames=total_frames)
    _set_visibility_windows(b5_core, [(1201, 1530)], total_frames=total_frames)

    return {
        "beat5_rifle_root": b5_root,
        "beat5_rifle_jacket": b5_jacket,
        "beat5_rifle_core": b5_core,
        "beat5_vortex_rings": b5_rings,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Public Entry Point
# ─────────────────────────────────────────────────────────────────────────────

def build_weapons(col: bpy.types.Collection, mats: dict, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """
    Build all hero firearms, projectiles, ballistic trails, volumetric muzzle FX,
    progressive mushrooming 9mm, real CC0 steel knife, and 5.56mm NATO green-tip round.
    """
    result: dict[str, Any] = {}
    result.update(_build_glock19_hero(col, mats, total_frames=total_frames))
    result.update(_build_beat1_bullet_and_trails(col, mats, total_frames=total_frames))

    b2_root, b2_bullet = _build_beat2_macro_mushroom_slug(col, mats, total_frames=total_frames)
    result["beat2_bullet_root"] = b2_root
    result["beat2_bullet"] = b2_bullet

    knife_root, knife_cc0_root, used_cc0 = _build_beat4_cc0_knife(col, mats, total_frames=total_frames)
    result["knife_root"] = knife_root
    result["knife_cc0_root"] = knife_cc0_root
    result["knife_used_cc0"] = used_cc0

    result.update(_build_beat5_rifle_round_and_vortices(col, mats, total_frames=total_frames))
    return result
