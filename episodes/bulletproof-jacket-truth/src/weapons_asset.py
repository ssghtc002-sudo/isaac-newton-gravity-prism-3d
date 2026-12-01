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
# 1. Hero Firearm — Hyper-Real Glock 19 Gen 5 (`STAGE_LAB`, Beats 1 & 6)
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
    pin bores on BOTH `-Y` and `+Y` flanks, with chamfered steel rim & subtle lathe center dimple.
    """
    r_col_out = pin_r + 0.00105
    r_col_in = pin_r + 0.00028
    bore_depth = 0.00050
    pin_recess = 0.00030

    for sy in (-1.0, 1.0):
        # 1. Beveled circular polymer pin-bore collar + dark cylindrical bore recess wall
        # Profile in (r, y_offset_from_wall): positive = outward, negative = recessed inward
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

        # 2. Machined chamfered steel cross-pin recessed cleanly inside bore
        p_prof = [
            (pin_r, -0.0020),
            (pin_r, -pin_recess - 0.00028),
            (pin_r - 0.00030, -pin_recess),
            (pin_r * 0.42, -pin_recess),
            (0.00018, -pin_recess - 0.00014),  # Subtle concentric lathe dimple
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
    `axis` is `'X'` or `'Y'`, `sign` is `+1.0` or `-1.0` (outward facing normal direction).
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

    # Outer dark steel housing rim, bright white photoluminescent ring, proud emerald tritium vial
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
    Local coords: (0, 0, 0) = grip center (`GUN_GRIP_WORLD`), (+0.180, 0, +0.050) = muzzle (`MUZZLE_WORLD`).
    Material slots: 0=mat_poly, 1=mat_stipple, 2=mat_steel, 3=mat_stainless, 4=mat_cavity.
    """
    bm = bmesh.new()
    tan18 = math.tan(math.radians(18.0))

    # ── A. Parametric Ergonomic 18° Gen-5 Grip, Curved Backstrap Swell, Beavertail & Flared Magwell ──
    # Table: (z, hx_front, hx_back, hy, flat_side_taper)
    grip_table = [
        (-0.0560, 0.0274, 0.0286, 0.0168),  # Flared beveled Gen-5 magwell bottom lip
        (-0.0532, 0.0268, 0.0279, 0.0164),
        (-0.0485, 0.0252, 0.0262, 0.0156),  # Magwell flare transition
        (-0.0420, 0.0242, 0.0252, 0.0150),  # Lower grip shaft
        (-0.0310, 0.0240, 0.0267, 0.0152),  # Lower palm swell rising
        (-0.0190, 0.0239, 0.0274, 0.0152),  # Organic curved backstrap palm swell apex
        (-0.0060, 0.0238, 0.0256, 0.0149),  # Grip center (`GUN_GRIP_WORLD`)
        (+0.0060, 0.0238, 0.0232, 0.0145),  # Upper grip tapering into knuckle undercut
        (+0.0155, 0.0242, 0.0218, 0.0141),  # Concave web-of-hand throat
        (+0.0230, 0.0256, 0.0246, 0.0138),  # Beavertail root flare
        (+0.0285, 0.0270, 0.0312, 0.0136),  # Sweeping beavertail arcing rearward (-X)
        (+0.0324, 0.0278, 0.0358, 0.0134),  # Beavertail tang apex (`x_back ≈ -0.0253` cradling hand!)
        (+0.0344, 0.0278, 0.0310, 0.0132),  # Smooth upper tang roll forward
        (+0.0358, 0.0272, 0.0158, 0.0130),  # Frame-to-slide rear rail junction (`x_back ≈ -0.0042`)
    ]

    def _interp_grip_dims(z: float) -> tuple[float, float, float, float]:
        """Smoothly interpolate `(xc, hx_f, hx_b, hy)` at any grip Z height."""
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

    # 28-point sculpted Gen-5 grip cross-section: flat frontstrap (+X), subtle chamfered side flats,
    # organic rounded backstrap (-X), symmetric across Y=0.
    prof_half_pos = [
        (1.000, 0.000),  # Frontstrap center (+X)
        (1.000, 0.340),  # Flat Gen-5 frontstrap edge
        (0.985, 0.620),  # Front chamfer start
        (0.915, 0.815),
        (0.790, 0.935),
        (0.610, 0.985),  # Front-side corner radius complete
        (0.320, 1.000),  # Flat-contoured side flank forward
        (0.000, 1.000),  # Side flank center
        (-0.340, 0.992), # Side flank rear taper
        (-0.620, 0.940), # Rear-side chamfer shoulder
        (-0.815, 0.820),
        (-0.935, 0.615), # Rounded backstrap swell
        (-0.988, 0.340),
        (-1.000, 0.000), # Backstrap spine (-X)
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

    # Flared beveled magwell inner funnel (`Z = -0.0560 -> -0.0528` inset cleanly into dark cavity!)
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

    # ── B. Dedicated Proud (0.35mm) RTF4 Textured Grip Panels (`mat_idx = 1` -> `glock_polymer_stipple`) ──
    def _add_conformal_rtf4_patch(
        z_rows: list[float],
        u_eval: Any,
        proud: float = 0.00035,
        sink: float = 0.00038,
    ) -> None:
        """
        Build a watertight, chamfer-bordered 3D RTF4 stipple panel conforming directly to the
        curved grip surface with exact `0.35mm` outward proud relief and `0.38mm` inner anchor.
        `u_eval(z, j)` returns `(px, py)` on `grip_prof` contour along each Z row.
        """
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
                # Outward surface normal approx in XY plane
                nx = px / max(1e-5, hf if px >= 0.0 else hb)
                ny = py / max(1e-5, hy)
                nl = math.hypot(nx, ny)
                nx, ny = (nx / nl, ny / nl) if nl > 1e-6 else (0.0, 1.0)
                # Subtle edge chamfer: perimeter vertices sit slightly less proud so borders catch light!
                is_border = (r_i == 0 or r_i == nr - 1 or c_i == 0 or c_i == nc - 1)
                off_out = proud * (0.55 if is_border else 1.0)
                in_row.append(bm.verts.new((x - sink * nx, y - sink * ny, z)))
                out_row.append(bm.verts.new((x + off_out * nx, y + off_out * ny, z)))
            in_grid.append(in_row)
            out_grid.append(out_row)

        # Outer stippled faces & inner anchored backing faces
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
        # Stitch all 4 perimeter bevel skirts watertight!
        for c_i in range(nc - 1):
            f_bot = bm.faces.new((in_grid[0][c_i], in_grid[0][c_i + 1], out_grid[0][c_i + 1], out_grid[0][c_i]))
            f_bot.material_index = 1
            f_top = bm.faces.new((
                out_grid[-1][c_i], out_grid[-1][c_i + 1],
                in_grid[-1][c_i + 1], in_grid[-1][c_i],
            ))
            f_top.material_index = 1
        for r_i in range(nr - 1):
            f_l = bm.faces.new((in_grid[r_i + 1][0], in_grid[r_i][0], out_grid[r_i][0], out_grid[r_i + 1][0]))
            f_l.material_index = 1
            f_r = bm.faces.new((
                out_grid[r_i + 1][-1], out_grid[r_i][-1],
                in_grid[r_i][-1], in_grid[r_i + 1][-1],
            ))
            f_r.material_index = 1

    # B1. Right (-Y, camera-facing!) & Left (+Y) RTF4 Grip Side Flank Panels
    for sy in (-1.0, 1.0):
        # Notched cleanly underneath the mag catch button on the -Y side!
        z_top_side = +0.0065 if sy < 0.0 else +0.0115
        side_zs = [-0.0445, -0.0360, -0.0250, -0.0140, -0.0030, z_top_side]
        px_cols = [-0.56, -0.28, 0.00, 0.28, 0.56]

        def _side_eval(z_arg: Any, j: int, _sy: float = sy, _cols: list[float] = px_cols) -> Any:
            if z_arg == "len":
                return len(_cols)
            px = _cols[j]
            # Follow side contour `py` accurately near the flat flank
            py_abs = 0.996 - 0.14 * (px * px)
            return (px, _sy * py_abs)

        _add_conformal_rtf4_patch(side_zs, _side_eval, proud=0.00035, sink=0.00038)

    # B2. Flat Frontstrap (+X) RTF4 Stipple Panel (terminating cleanly below rounded undercut!)
    front_zs = [-0.0445, -0.0350, -0.0245, -0.0145, -0.0055]
    front_pys = [-0.46, -0.24, 0.00, 0.24, 0.46]

    def _front_eval(z_arg: Any, j: int, _pys: list[float] = front_pys) -> Any:
        if z_arg == "len":
            return len(_pys)
        py = _pys[j]
        px = 1.000 - 0.04 * (py * py)
        return (px, py)

    _add_conformal_rtf4_patch(front_zs, _front_eval, proud=0.00035, sink=0.00038)

    # B3. Curved Backstrap (-X) RTF4 Stipple Panel conforming around palm swell!
    back_zs = [-0.0445, -0.0350, -0.0240, -0.0130, -0.0010, +0.0115]
    back_pts = [(-0.885, -0.68), (-0.968, -0.36), (-1.000, 0.00), (-0.968, 0.36), (-0.885, 0.68)]

    def _back_eval(z_arg: Any, j: int, _pts: list[tuple[float, float]] = back_pts) -> Any:
        if z_arg == "len":
            return len(_pts)
        return _pts[j]

    _add_conformal_rtf4_patch(back_zs, _back_eval, proud=0.00035, sink=0.00038)

    # ── C. Dual-Bevel Magazine Floorplate w/ Crisp 0.6mm Dark Polymer Seam Gap (`Z = -0.0566..-0.0642`) ──
    # Dark recessed magazine tube neck bridging cleanly inside flared magwell -> razor-sharp 0.6mm seam gap!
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
    # 5-ring sculpted dual-bevel floorplate (upper lip bevel -> perimeter band + front toe -> bottom bevel)
    fp_stations = [
        # (z, x_front_extra, scale_xy)
        (-0.0566, 0.0008, 0.93),  # Top edge right under crisp 0.6mm seam gap!
        (-0.0579, 0.0022, 1.00),  # Upper bevel shoulder
        (-0.0604, 0.0032, 1.01),  # Forward pinky-ledge overhang + full perimeter
        (-0.0624, 0.0028, 0.99),  # Lower bevel knee
        (-0.0642, 0.0014, 0.89),  # Bottom chamfered flat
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
    # Subtle circular magazine floorplate locking insert dimple on bottom face
    _add_box_to_bm(
        bm,
        -0.0642 * tan18 - 0.0024, -0.0642 * tan18 + 0.0024,
        -0.0024, +0.0024,
        -0.06435, -0.0638,
        mat_idx=4,
        bevel_offset=0.0005,
        bevel_segments=2,
    )

    # ── D. Contoured Upper Polymer Frame Chassis + Recessed Thumb-Rest Memory Ledges + Bullnose Chin ──
    # Frame top sits at Z=+0.03580 leaving a RAZOR-REAL 0.45mm dark rail gap below slide bottom (+0.03625)!
    z_fr_top = +0.03580
    chassis_xs = [
        -0.0042, +0.0040, +0.0400, +0.0960,
        # Recessed thumb-rest memory ledge smooth bevel ramp (`X = +0.0985 .. +0.1275`)!
        +0.0985, +0.1012, +0.1248, +0.1275,
        +0.1345, +0.1670,
        # Smooth 4-station Gen-5 tapered front bullnose chin (`X = +0.1670 .. +0.1755`)
        +0.1700, +0.1726, +0.1745, +0.1755,
    ]
    ch_rings: list[list[bmesh.types.BMVert]] = []
    for cx in chassis_xs:
        # Smooth bullnose chin inward taper (`|Y|: 0.0135 -> 0.0110`)
        t_bn = C.clamp((cx - 0.1670) / 0.0085)
        bn_curve = t_bn * t_bn
        yo = 0.01350 - 0.00245 * bn_curve
        z_bot_c = 0.02260 if cx < 0.1150 else (0.02000 + 0.00260 * bn_curve)
        # Thumb-rest memory ledge inward scallop (`1.25mm` recessed on both flanks at X=0.101..0.125!)
        if 0.1010 <= cx <= 0.1250:
            rec = 0.00125
        elif 0.0985 < cx < 0.1010:
            rec = 0.00125 * C.smoothstep((cx - 0.0985) / 0.0025)
        elif 0.1250 < cx < 0.1275:
            rec = 0.00125 * (1.0 - C.smoothstep((cx - 0.1250) / 0.0025))
        else:
            rec = 0.0

        # 16-vertex contoured cross-section with top chamfer, sculpted thumb-ledge recess, bottom chamfer
        pts_yz = [
            (-yo + 0.0010, z_bot_c),
            (-yo, z_bot_c + 0.0010),
            (-yo, 0.0246),
            (-(yo - rec), 0.0255),          # Lower memory-ledge inner floor
            (-(yo - rec), 0.0312),          # Upper memory-ledge inner floor
            (-yo, 0.0321),
            (-yo, z_fr_top - 0.00085),      # Subtle chamfered top-rail shoulder
            (-yo + 0.00085, z_fr_top),      # Frame top rail deck (`0.45mm` below slide!)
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
            # Smooth chamfers & thumb-ledge bevel transitions; keep flat side rails crisp!
            f.smooth = (j in (0, 2, 4, 6, 8, 10, 12, 14)) or (k >= 9)
    bm.faces.new(list(reversed(ch_rings[0]))).material_index = 0
    bm.faces.new(ch_rings[-1]).material_index = 0

    # Micro-stippled RTF4 thumb index pads nestled cleanly inside BOTH recessed memory ledges!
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

    # Dark internal slide-rail spine + 4 embedded steel slide guide tabs peeking inside the 0.45mm gap!
    _add_box_to_bm(
        bm,
        +0.0010, +0.1680,
        -0.0084, +0.0084,
        +0.0342, +0.0384,
        mat_idx=4,
    )
    for rx0, rx1 in ((+0.006, +0.020), (+0.102, +0.118)):
        for sy in (-1.0, 1.0):
            _add_box_to_bm(
                bm,
                rx0, rx1,
                min(sy * 0.0080, sy * 0.0098), max(sy * 0.0080, sy * 0.0098),
                +0.0354, +0.0369,
                mat_idx=2,
            )

    # ── E. 3-Slot MIL-STD-1913 Picatinny Dust Cover w/ Chamfered 45° Rail Lips (`X = +0.135..+0.1748`) ──
    # Authentic beveled Picatinny cross-section + 3 recessed cross-slots (`4.6mm` wide, chamfered walls)!
    pic_lugs = [
        (+0.1350, +0.1425),
        (+0.1471, +0.1538),
        (+0.1584, +0.1651),
        (+0.1697, +0.1746),
    ]
    # Continuous recessed rail stem (narrow waist with 45° top shoulder into dust cover)
    stem_xs = [+0.1350, +0.1746]
    stem_prof = [
        (-0.0095, +0.0226), (-0.0095, +0.0205), (+0.0095, +0.0205), (+0.0095, +0.0226),
    ]
    s_rings = [[bm.verts.new((xx, yy, zz)) for yy, zz in stem_prof] for xx in stem_xs]
    for j in range(4):
        jn = (j + 1) % 4
        bm.faces.new((s_rings[0][j], s_rings[0][jn], s_rings[1][jn], s_rings[1][j])).material_index = 0
    bm.faces.new(list(reversed(s_rings[0]))).material_index = 0
    bm.faces.new(s_rings[1]).material_index = 0

    # 4 MIL-STD-1913 beveled dovetail lugs defining 3 crisp slots + central underside V-relief!
    pic_prof_yz = [
        (-0.0095, +0.0218),  # Upper waist
        (-0.0114, +0.0202),  # 45° upper rail lip bevel
        (-0.0114, +0.0195),  # Crisp outer Picatinny lip edge
        (-0.0098, +0.0182),  # 45° lower rail lip bevel
        (-0.0022, +0.0182),  # Bottom left flat
        (0.0000, +0.0190),   # Longitudinal underside relief V-groove
        (+0.0022, +0.0182),  # Bottom right flat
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

    # ── F. Inlaid Brushed Stainless Steel Serial-Number Plate (`mat_idx = 3`, Dust Cover Underside) ──
    # Recessed polymer border pocket right ahead of the trigger guard (`X = +0.1170 .. +0.1340`)
    _add_box_to_bm(
        bm,
        +0.1168, +0.1342,
        -0.0056, +0.0056,
        +0.0197, +0.0216,
        mat_idx=4,
        bevel_offset=0.00025,
        bevel_segments=1,
    )
    # Brushed stainless steel inlaid serial plate sitting cleanly recessed inside underside pocket!
    _add_box_to_bm(
        bm,
        +0.1175, +0.1335,
        -0.0049, +0.0049,
        +0.01955, +0.0212,
        mat_idx=3,
        bevel_offset=0.00022,
        bevel_segments=2,
    )
    # Subtle dark laser-etched serial groove line down center of stainless tag
    _add_box_to_bm(
        bm,
        +0.1195, +0.1315,
        -0.0007, +0.0007,
        +0.01948, +0.01968,
        mat_idx=4,
    )

    # ── G. Authentic Rounded-Undercut Trigger Guard (`2.8mm` Wall Thickness + Front Micro-Serrations) ──
    # Smooth 26-station centerline tracing rear knuckle undercut -> sleek 2.8mm bottom bow ->
    # radiused front corner -> subtly curved front bow -> dust-cover fillet!
    tg_path_xz = [
        (+0.0275, +0.0165),  # Embedded cleanly inside upper frontstrap
        (+0.0295, +0.0120),
        (+0.0320, +0.0075),  # Smooth concave rear knuckle undercut curve!
        (+0.0352, +0.0038),
        (+0.0392, +0.0010),
        (+0.0442, -0.0009),
        (+0.0505, -0.0018),  # Sleek horizontal bottom bow (`Z = -0.0032..-0.0004`, exact 2.8mm wall!)
        (+0.0680, -0.0019),
        (+0.0860, -0.0019),
        (+0.1025, -0.0018),
        (+0.1072, -0.0011),  # Smooth radiused front-lower corner
        (+0.1108, +0.0006),
        (+0.1132, +0.0034),
        (+0.1144, +0.0068),  # Curved front bow rising cleanly toward dust cover
        (+0.1140, +0.0108),  # Subtle Gen-5 ergonomic concave front finger rest!
        (+0.1144, +0.0148),
        (+0.1154, +0.0185),
        (+0.1165, +0.0218),
        (+0.1174, +0.0245),  # Blended cleanly inside dust cover underside
    ]
    # 12-vertex chamfered rectangular section: exact 2.8mm thickness (`u = ±0.0014`) x 13.6mm width (`v = ±0.0068`)
    ht = 0.00140  # 2.80 mm exact wall thickness!
    hw = 0.00680  # 13.60 mm exact Glock trigger-guard width!
    cb = 0.00058  # Crisp 0.58mm edge bevels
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
    # 6 crisp horizontal micro-serrations along the curved front trigger-guard bow (`Z = 0.0052..0.0148`)
    for i_s in range(6):
        sz = 0.0054 + i_s * 0.00185
        # Follow subtle front bow curvature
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

    # ── H. Real Machined Steel Hardware & Polymer Controls ──
    # 1. Machined Steel Frame Cross-Pins recessed in beveled circular pin bores on BOTH flanks!
    #    Trigger pin (`X=+0.0720, Z=+0.0262`) + Locking block pin (`X=+0.0805, Z=+0.0315`) + Rear pin (`X=+0.0115`)
    _add_recessed_frame_pin(bm, cx=+0.0720, cz=+0.0262, y_wall=0.01350, pin_r=0.00205, mat_steel_idx=2, mat_cavity_idx=4, mat_poly_idx=0)
    _add_recessed_frame_pin(bm, cx=+0.0805, cz=+0.0315, y_wall=0.01350, pin_r=0.00155, mat_steel_idx=2, mat_cavity_idx=4, mat_poly_idx=0)
    _add_recessed_frame_pin(bm, cx=+0.0115, cz=+0.0285, y_wall=0.01350, pin_r=0.00165, mat_steel_idx=2, mat_cavity_idx=4, mat_poly_idx=0)

    # 2. Checkered Polymer Magazine Catch (`-Y` camera side w/ recessed frame surround + 6 crisp 3D grooves!)
    _add_box_to_bm(
        bm,
        +0.0246, +0.0354,
        -0.0148, -0.0134,
        +0.0074, +0.0210,
        mat_idx=4,
        bevel_offset=0.0003,
        bevel_segments=1,
    )
    _add_box_to_bm(
        bm,
        +0.0255, +0.0345,
        -0.0166, -0.0136,
        +0.0082, +0.0202,
        mat_idx=0,
        bevel_offset=0.00055,
        bevel_segments=2,
    )
    # 6 crisp 3D checkering grip ribs on the camera-facing magazine release pad
    for i_m in range(6):
        mz = 0.0094 + i_m * 0.00188
        _add_box_to_bm(
            bm,
            +0.0263, +0.0337,
            -0.01705, -0.0163,
            mz - 0.00042, mz + 0.00042,
            mat_idx=0,
            bevel_offset=0.00018,
            bevel_segments=1,
        )
    # Subtle flush reverse mag-catch tail on +Y side
    _add_box_to_bm(
        bm,
        +0.0258, +0.0342,
        +0.0135, +0.0146,
        +0.0085, +0.0198,
        mat_idx=0,
        bevel_offset=0.00035,
        bevel_segments=1,
    )

    # 3. Crisp Bilateral Takedown Lock Slide Tabs (`±Y` recessed pocket + 4 vertical steel serration ribs!)
    for sy in (-1.0, 1.0):
        # Dark recessed vertical frame pocket
        _add_box_to_bm(
            bm,
            +0.0922, +0.1003,
            min(sy * 0.0128, sy * 0.0138), max(sy * 0.0128, sy * 0.0138),
            +0.0250, +0.0312,
            mat_idx=4,
            bevel_offset=0.00025,
            bevel_segments=1,
        )
        # Machined steel takedown lock body
        _add_box_to_bm(
            bm,
            +0.0932, +0.0993,
            min(sy * 0.0130, sy * 0.0150), max(sy * 0.0130, sy * 0.0150),
            +0.0256, +0.0306,
            mat_idx=2,
            bevel_offset=0.00038,
            bevel_segments=2,
        )
        # 4 vertical tactile serration ribs across each takedown tab
        for i_td in range(4):
            tx = 0.0940 + i_td * 0.00145
            _add_box_to_bm(
                bm,
                tx - 0.00036, tx + 0.00036,
                min(sy * 0.0146, sy * 0.01545), max(sy * 0.0146, sy * 0.01545),
                +0.0260, +0.0302,
                mat_idx=2,
                bevel_offset=0.00014,
                bevel_segments=1,
            )

    # 4. Contoured Ambidextrous Slide-Stop Lever (`±Y`, total width 34.0mm!) + Gen-5 Polymer Guard Shroud
    for sy in (-1.0, 1.0):
        # Signature Gen-5 molded polymer protective guard shroud directly beneath lever
        _add_box_to_bm(
            bm,
            +0.0395, +0.0685,
            min(sy * 0.0132, sy * 0.0154), max(sy * 0.0132, sy * 0.0154),
            +0.0298, +0.0320,
            mat_idx=0,
            bevel_offset=0.00055,
            bevel_segments=2,
        )
        # Dark recessed frame slot behind lever
        _add_box_to_bm(
            bm,
            +0.0410, +0.0705,
            min(sy * 0.0128, sy * 0.0137), max(sy * 0.0128, sy * 0.0137),
            +0.0320, +0.0358,
            mat_idx=4,
        )
        # Forward stamped steel pivot arm emerging from recess
        _add_box_to_bm(
            bm,
            +0.0550, +0.0702,
            min(sy * 0.0132, sy * 0.0153), max(sy * 0.0132, sy * 0.0153),
            +0.0323, +0.0361,
            mat_idx=2,
            bevel_offset=0.00042,
            bevel_segments=2,
        )
        # Swept ergonomic rear thumb-ledge paddle (`|Y| = 0.0170` -> exact 34.0mm overall width!)
        _add_box_to_bm(
            bm,
            +0.0415, +0.0565,
            min(sy * 0.0134, sy * 0.0169), max(sy * 0.0134, sy * 0.0169),
            +0.0324, +0.0368,
            mat_idx=2,
            bevel_offset=0.00055,
            bevel_segments=2,
        )
        # 4 crisp horizontal/diagonal thumb traction ridges on the paddle shelf
        for i_ss in range(4):
            sx = 0.0432 + i_ss * 0.0032
            _add_box_to_bm(
                bm,
                sx - 0.0007, sx + 0.0007,
                min(sy * 0.0162, sy * 0.01715), max(sy * 0.0162, sy * 0.01715),
                +0.0332, +0.0366,
                mat_idx=2,
                bevel_offset=0.00018,
                bevel_segments=1,
            )

    frame_obj = _create_mesh_obj(
        "Glock19_Frame",
        bm,
        col,
        [mat_poly, mat_stipple, mat_steel, mat_stainless, mat_cavity],
        parent=parent,
        smooth=None,  # Respect per-face crisp flat vs smooth contoured normals!
    )

    # ── I. Contoured Slotted Safe-Action Trigger (`Glock19_Trigger`) + Pivoting Safety Blade ──
    # Pivot locked cleanly at trigger cross-pin: local (+0.072, 0.0, +0.025)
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

    # Curved full-profile trigger shoe cheeks (Left & Right of the 2.8mm central safety-blade slot!)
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
    # Right (-Y) and Left (+Y) curved cheeks enclosing a genuine 2.8mm recessed center slot (`Y = -0.0014..+0.0014`)!
    _extrude_xz_polygon(bm_trig, cheek_pts, -0.0037, -0.0014, mat_idx=0, bevel_off=0.00032)
    _extrude_xz_polygon(bm_trig, cheek_pts, +0.0014, +0.0037, mat_idx=0, bevel_off=0.00032)

    # Curved rear spine & solid upper pivot housing bridging the two cheeks behind the slot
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
    # Upper steel trigger-bar connector tab peeking inside housing gap (`mat_idx = 1`)
    _add_box_to_bm(
        bm_trig,
        -0.0035, +0.0015,
        -0.0022, +0.0022,
        -0.0035, +0.0018,
        mat_idx=1,
        bevel_offset=0.0003,
        bevel_segments=1,
    )

    trig_obj = _create_mesh_obj(
        "Glock19_Trigger",
        bm_trig,
        col,
        [mat_poly, mat_steel],
        parent=parent,
        location=(+0.072, 0.0, +0.025),
        smooth=True,
    )

    # Independently Pivoting Central Safe-Action Trigger Safety Blade (`Glock19_TriggerSafety`)
    # Hinged cleanly at upper slot `(+0.0046, 0.0, -0.0068)`: protrudes ~2.2mm forward at rest,
    # pivots flush (+13.5° Ry -> rearward -X!) inside the central trigger channel on squeeze!
    bm_safe = bmesh.new()
    blade_pts = [
        (-0.0008, +0.0012),
        (+0.0022, +0.0006),
        (+0.0048, -0.0036),
        (+0.0074, -0.0086),
        (+0.0084, -0.0124),  # Proud central blade tip (2.2mm ahead of trigger shoe front face!)
        (+0.0054, -0.0132),
        (+0.0026, -0.0082),
        (+0.0002, -0.0032),
        (-0.0012, -0.0004),
    ]
    _extrude_xz_polygon(bm_safe, blade_pts, -0.00110, +0.00110, mat_idx=0, bevel_off=0.00022)
    # Tiny steel safety-blade cross hinge pin (`mat_idx = 1`) visible on both sides of trigger cheek!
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
      - Visible `0.45mm` slide-to-frame rail gap (`Z_bot = +0.03625` vs frame `+0.03580`).
      - Signature Gen-5 `2.4mm` longitudinal top bevel flats + 3-segment smooth radius fillets!
      - Smooth 6-station tapered Gen-5 front bullnose (`X = +0.1670 .. +0.1782`).
      - 6 front + 7 rear recessed precision serrations w/ `45°` chamfered vertical shoulders.
      - Precision beveled right-side (`-Y`) & top ejection port w/ curved lower lip & breech face.
      - Recessed angled steel extractor bar & raised loaded-chamber indicator (LCI) tab.
      - Watertight dual-aperture machined front muzzle face (barrel bushing + guide-rod hood).
      - Dovetailed steel Tritium Night Sights (bright white outer rings + glowing green tritium vials).
      - Subtle `0.25mm` micro-relief laser-etched `"G19 Gen5"` / `"9x19"` right-flank slide markings.
    Material slots: 0=mat_steel, 1=mat_tritium, 2=mat_tritium_green, 3=mat_cavity, 4=mat_stainless.
    """
    bm = bmesh.new()

    x_rear = -0.0050
    x_port0 = +0.0628
    x_port1 = +0.0982
    x_front = +0.1782
    x_bn0 = +0.1670

    z_bot = +0.03625       # Exact 0.45mm rail gap above polymer frame top (+0.03580)!
    z_serr_bot = +0.03725  # Crisp 1.0mm un-serrated lower slide skirt
    z_serr_top = +0.06105  # Serrations feather cleanly below top chamfer shoulder!
    z_cham0 = +0.06115
    z_top = +0.06600
    z_port_lip = +0.04720
    z_in_top = +0.06120

    y_out = 0.01275
    y_in = 0.00855

    # 7 rear serrations (`X = 0.0065 .. 0.0353`, pitch 4.8mm) & 6 front serrations (`X = 0.1275 .. 0.1515`)
    rear_serr = [0.0065 + i * 0.0048 for i in range(7)]
    front_serr = [0.1275 + i * 0.0048 for i in range(6)]

    def _build_serration_stations(
        xa: float,
        xb: float,
        serr_xs: list[float],
        extra_xs: list[float] | None = None,
    ) -> list[tuple[float, float]]:
        """
        Build strictly increasing `(x, groove_depth)` stations with `0.28mm` 45° chamfered
        vertical shoulders around every recessed serration groove (and guard loops for clean Pointiness!).
        """
        raw: list[tuple[float, float]] = [(xa, 0.0), (xb, 0.0)]
        gw = 0.00215   # 2.15mm groove mouth width
        gd = 0.00115   # 1.15mm machined groove depth
        ch_x = 0.00028 # 45° vertical shoulder chamfer catching bright nDLC edge highlights!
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
                    # Only insert extra stations outside serration grooves
                    if all(abs(ex - gx) > 0.5 * gw + 0.0005 for gx in serr_xs):
                        raw.append((ex, 0.0))
        raw.sort(key=lambda t: t[0])
        clean: list[tuple[float, float]] = []
        for x, d in raw:
            if not clean or (x - clean[-1][0]) >= 2e-5:
                clean.append((x, d))
        return clean

    def _bullnose_offsets(x: float) -> tuple[float, float]:
        """Smooth elliptical Gen-5 front bullnose side taper & top deck drop (`X = +0.1670..+0.1782`)."""
        if x <= x_bn0:
            return (0.0, 0.0)
        u = C.clamp((x - x_bn0) / (x_front - x_bn0))
        # Smooth organic curvature accelerating cleanly into the nose crown
        c_y = (u ** 1.75) * 0.00265
        c_z = (max(0.0, (u - 0.15) / 0.85) ** 1.85) * 0.00165
        return (c_y, c_z)

    def _inverted_u_section(
        x: float,
        d_r: float,
        d_l: float,
        port_bevel: float = 0.0,
    ) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
        """
        Return `(outer_24_yz, inner_4_yz)` for the monolithic chamfered slide inverted-U billet:
          - 0.45mm bottom skirt bevel
          - Flat vertical flanks with recessed chamfer-shouldered serration band
          - 3-segment smooth lower chamfer fillet -> signature `2.4mm` angled flat -> 3-segment smooth upper fillet!
          - Flat CNC top deck (`|Y| <= 0.0085`)
        """
        bn_y, bn_z = _bullnose_offsets(x)
        yo = y_out - bn_y
        zt = z_top - bn_z - port_bevel * 0.55
        zc0 = z_cham0 - bn_z * 0.45

        def _half_side(s: float, d_serr: float) -> list[tuple[float, float]]:
            # Right side (-1) runs bottom->top; Left side (+1) will be reversed top->bottom
            pb = port_bevel if s < 0.0 else 0.0
            y_w = yo - pb * 0.55
            return [
                (s * (y_w - 0.00045), z_bot),                         # 0: bottom skirt chamfer start
                (s * y_w, z_bot + 0.00045),                           # 1: lower skirt corner
                (s * y_w, z_serr_bot),                                # 2: serration bottom runout start
                (s * (y_w - d_serr), z_serr_bot + 0.00036),           # 3: serrated wall bottom
                (s * (y_w - d_serr), z_serr_top - 0.00038),           # 4: serrated wall top
                (s * y_w, z_serr_top),                                # 5: serration top runout end
                (s * (y_w - 0.00010), zc0 + 0.00050),                 # 6: 3-seg lower fillet pt 1
                (s * (y_w - 0.00034), zc0 + 0.00098),                 # 7: 3-seg lower fillet pt 2
                (s * (y_w - 0.00242), zt - 0.00102),                  # 8: signature 2.4mm angled chamfer flat!
                (s * (y_w - 0.00296), zt - 0.00046),                  # 9: 3-seg upper fillet pt 1
                (s * (y_w - 0.00362), zt - 0.00012),                  # 10: 3-seg upper fillet pt 2
                (s * (y_w - 0.00425), zt),                            # 11: flat top deck shoulder
            ]

        r_pts = _half_side(-1.0, d_r)
        l_pts = list(reversed(_half_side(+1.0, d_l)))
        outer = r_pts + l_pts  # 24 vertices: 0..11 right (-Y, bot->top), 12..23 left (+Y, top->bot)
        y_in_eff = min(y_in, yo - 0.0020)
        z_it_eff = min(z_in_top, zt - 0.0034)
        inner = [
            (+y_in_eff, z_bot),       # 24: inner left bottom
            (+y_in_eff, z_it_eff),    # 25: inner left top
            (-y_in_eff, z_it_eff),    # 26: inner right top
            (-y_in_eff, z_bot),       # 27: inner right bottom
        ]
        return outer, inner

    def _cap_inverted_u_ring(ring: list[bmesh.types.BMVert], flip: bool, mat_idx: int = 0) -> None:
        """Cap the 28-vertex inverted-U slide ring using 100% convex non-overlapping quads/tris."""
        # ring[0..11] = right outer (bot->top), ring[12..23] = left outer (top->bot)
        # ring[24] = (+y_in, bot), ring[25] = (+y_in, top), ring[26] = (-y_in, top), ring[27] = (-y_in, bot)
        def _mk(vs: tuple[bmesh.types.BMVert, ...]) -> None:
            f = bm.faces.new(list(reversed(vs)) if flip else list(vs))
            f.material_index = mat_idx
            f.smooth = False

        # Right vertical leg -> fan cleanly against inner right wall (ring[27], ring[26])
        _mk((ring[27], ring[0], ring[1], ring[2]))
        _mk((ring[27], ring[2], ring[3], ring[4], ring[26]))
        _mk((ring[26], ring[4], ring[5], ring[6], ring[7]))
        # Right shoulder & top deck -> span cleanly across inner ceiling (ring[26], ring[25])
        _mk((ring[26], ring[7], ring[8], ring[9], ring[10], ring[11]))
        _mk((ring[26], ring[11], ring[12], ring[25]))
        _mk((ring[25], ring[12], ring[13], ring[14], ring[15], ring[16]))
        # Left vertical leg -> fan cleanly against inner left wall (ring[25], ring[24])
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

        n_r = len(rings[0])  # 28
        # Smooth ONLY the 3-segment longitudinal chamfer fillets (edges 5-6-7, 8-9-10-11, 12-13-14-15, 16-17-18)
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

    # 1. Zone 1: Rear Monolithic Slide w/ 7 Chamfered Serrations + Beveled Rear Ejection Port Edge
    rear_stations = _build_serration_stations(
        x_rear, x_port0, rear_serr,
        extra_xs=[x_rear + 0.0006, x_port0 - 0.00065],
    )
    _build_monolithic_slide_zone(rear_stations, bevel_start_port=False, bevel_end_port=True)

    # 2. Zone 3: Front Monolithic Slide w/ 6 Chamfered Serrations + 6-Station Smooth Gen-5 Bullnose!
    bn_xs = [x_bn0 + (x_front - x_bn0) * (k / 6.0) for k in range(1, 6)]
    front_stations = _build_serration_stations(
        x_port1, x_front, front_serr,
        extra_xs=[x_port1 + 0.00065, x_bn0] + bn_xs,
    )
    _build_monolithic_slide_zone(front_stations, bevel_start_port=True, bevel_end_port=False)

    # 3. Zone 2: Precision Beveled Ejection Port Bridges (`X = +0.0628 .. +0.0982`)
    # 3a. Seamless Left (+Y) upper slide bridge matching Zone 1 & Zone 3 chamfer profile identically!
    l_port_xs = [x_port0, x_port0 + 0.0012, x_port1 - 0.0012, x_port1]
    l_port_rings: list[list[bmesh.types.BMVert]] = []
    for px in l_port_xs:
        outer, _inner = _inverted_u_section(px, 0.0, 0.0, port_bevel=0.0)
        # Left outer half is outer[12..23] (top deck -> left bottom), close cleanly along inner left wall +y_in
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

    # 3b. Right (-Y, camera-facing!) Low-Cut Beveled Ejection Port Rail w/ Curved Relief & Corner Fillets!
    r_port_specs = [
        (x_port0, z_port_lip + 0.0016),          # Smooth rear corner fillet
        (x_port0 + 0.0022, z_port_lip + 0.0002),
        (x_port0 + 0.0065, z_port_lip - 0.0004), # Graceful subtle Gen-5 lowered port dip
        (x_port1 - 0.0065, z_port_lip - 0.0004),
        (x_port1 - 0.0022, z_port_lip + 0.0002),
        (x_port1, z_port_lip + 0.0016),          # Smooth front corner fillet
    ]
    r_port_rings: list[list[bmesh.types.BMVert]] = []
    for px, zlip in r_port_specs:
        r_pts = [
            (-y_in, z_bot),
            (-y_out + 0.00045, z_bot),
            (-y_out, z_bot + 0.00045),
            (-y_out, zlip - 0.00065),            # Crisp outer beveled ejection lip
            (-y_out + 0.00075, zlip),            # 35° angled top ejection bevel!
            (-y_in, zlip - 0.00110),             # Sloped inward brass deflection lip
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

    # 4. Solid Inner Breech Face Wall + Recessed Firing-Pin Dimple + Slide Rear Backplate Cover
    # Darkened breech face right behind barrel hood (`X = x_port0 - 0.0006`)
    _add_box_to_bm(
        bm,
        x_rear + 0.0012, x_port0 - 0.0004,
        -y_in - 0.0002, +y_in + 0.0002,
        z_bot + 0.0025, z_in_top + 0.0006,
        mat_idx=3,
    )
    # Recessed dark backplate border groove (`X = x_rear - 0.0001 .. x_rear + 0.0014`)
    _add_box_to_bm(
        bm,
        x_rear - 0.0001, x_rear + 0.0016,
        -0.0092, +0.0092,
        z_bot + 0.0026, z_top - 0.0032,
        mat_idx=3,
    )
    # Machined Slide Rear Cover Plate w/ crisp 0.35mm perimeter recess seam & subtle horizontal ribs
    _add_box_to_bm(
        bm,
        x_rear - 0.00045, x_rear + 0.0012,
        -0.0086, +0.0086,
        z_bot + 0.0032, z_top - 0.0038,
        mat_idx=0,
        bevel_offset=0.00045,
        bevel_segments=2,
    )

    # 5. Recessed Angled Steel Extractor Bar & Loaded-Chamber Indicator (LCI) Tab (`-Y` Flank behind Port!)
    # Dark milled extractor pocket shadow border (`X = +0.0430 .. +0.0630, Z = +0.0518 .. +0.0580`)
    _add_box_to_bm(
        bm,
        +0.0430, +0.0630,
        -y_out - 0.00015, -y_out + 0.0012,
        +0.0518, +0.0580,
        mat_idx=3,
    )
    # Angled machined steel extractor bar flaring subtly outward toward ejection port
    ext_xs = [
        (+0.0436, -y_out - 0.00005),
        (+0.0442, -y_out - 0.00028),
        (+0.0584, -y_out - 0.00048),
        (+0.0590, -y_out - 0.00095),  # Raised tactile Loaded-Chamber Indicator (LCI) step!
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
    # Subtle stainless LCI tactile highlight pip on the front step edge of extractor (`mat_idx = 4`)
    _add_box_to_bm(
        bm,
        +0.0594, +0.0620,
        -y_out - 0.00105, -y_out - 0.00080,
        +0.0532, +0.0566,
        mat_idx=4,
        bevel_offset=0.00014,
        bevel_segments=1,
    )

    # 6. Watertight Dual-Aperture CNC Front Muzzle Face (`X = +0.1728 .. +0.1782`)
    # 6a. Upper Circular Barrel Bushing Plate centered at `(Y=0, Z=+0.0500, r=0.00725)` w/ chamfered rim!
    r_b_hole = 0.00725
    r_b_cham = 0.00768
    z_bc = +0.0500
    b_segs = 32
    y_muzzle_lim = 0.00995
    z_muzzle_lo = +0.04175
    z_muzzle_hi = +0.06375

    def _ray_to_muzzle_box(dy: float, dz: float) -> tuple[float, float]:
        """Project unit ray `(dy, dz)` from `(0, z_bc)` onto the bullnose outer muzzle boundary."""
        t_lim = 99.0
        if abs(dy) > 1e-6:
            t_lim = min(t_lim, y_muzzle_lim / abs(dy))
        if dz > 1e-6:
            t_lim = min(t_lim, (z_muzzle_hi - z_bc) / dz)
        elif dz < -1e-6:
            t_lim = min(t_lim, (z_bc - z_muzzle_lo) / (-dz))
        yy = dy * t_lim
        zz = z_bc + dz * t_lim
        # Clip top corners cleanly along the bullnose chamfer line (`|Y| + (Z - 0.0560) <= 0.0148`)
        if zz > 0.0595 and abs(yy) > 0.0058:
            over = (abs(yy) - 0.0058) + (zz - 0.0595)
            if over > 0.0044:
                scale = 0.0044 / over
                yy = math.copysign(0.0058 + (abs(yy) - 0.0058) * scale, yy)
                zz = 0.0595 + (zz - 0.0595) * scale
        return (yy, zz)

    # Build 5-ring closed toroidal manifold bushing block:
    # outer_front -> inner_chamfer_front -> inner_bore_front -> inner_bore_back -> outer_back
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
        (0, 1, 0, False),  # Flat machined muzzle front face (`mat_steel`)
        (1, 2, 0, True),   # Crisp 45° chamfered circular barrel bushing lip!
        (2, 3, 3, True),   # Deep dark cylindrical bore pocket (`mat_cavity`)
        (3, 4, 3, False),  # Rear inner face
        (4, 0, 0, False),  # Outer perimeter (enclosed cleanly inside bullnose)
    ]
    for idx_a, idx_b, mi, sm in ring_strip_meta:
        ra, rb = m_rings[idx_a], m_rings[idx_b]
        for i in range(b_segs):
            ni = (i + 1) % b_segs
            f = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            f.material_index = mi
            f.smooth = sm

    # 6b. Lower Semicircular Guide-Rod Hood Arch (`Z = +0.03635 .. +0.04185`, around `Z_g=+0.0365, r=0.00425`)
    r_g_hole = 0.00425
    r_g_cham = 0.00462
    z_gc = +0.03650
    g_segs = 16
    g_rings: list[list[bmesh.types.BMVert]] = [[], [], [], [], []]
    for i in range(g_segs + 1):
        ang = math.pi * (i / float(g_segs))  # 0 (+Y) -> pi (-Y) upper semicircle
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
    # Cap both bottom arch ends cleanly (`i=0` and `i=g_segs`)
    for end_i, rev in ((0, True), (g_segs, False)):
        end_vs = [g_rings[k][end_i] for k in range(5)]
        f_e = bm.faces.new(list(reversed(end_vs)) if rev else end_vs)
        f_e.material_index = 0

    # 7. Dovetailed Steel Tritium Night Sights (White Outer Rings `mat_idx=1` + Glowing Green Vials `mat_idx=2`)
    # 7a. Rear Transverse Dovetail Cut Seam + Trapezoidal Undercut Foot (`X = +0.0038 .. +0.0140`)
    _add_box_to_bm(
        bm,
        +0.0038, +0.0140,
        -0.0086, +0.0086,
        z_top - 0.00025, z_top + 0.00045,
        mat_idx=3,
    )
    # Trapezoidal dovetail base + beveled U-notch rear sight wings (`Y = -0.00195..+0.00195` notch!)
    _add_box_to_bm(
        bm,
        +0.0044, +0.0134,
        -0.0083, +0.0083,
        z_top + 0.00025, z_top + 0.0020,
        mat_idx=0,
        bevel_offset=0.00038,
        bevel_segments=2,
    )
    for sy in (-1.0, 1.0):
        # Swept trapezoidal anti-glare rear sight tower wing
        y_in_s, y_out_s = (0.00195, 0.0082) if sy > 0 else (-0.0082, -0.00195)
        y_top_out = 0.0072 if sy > 0 else -0.0072
        y_top_in = 0.00205 if sy > 0 else -0.00205
        # Loft 2-station beveled trapezoidal wing (base -> narrower chamfered top!)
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

        # Rear-facing (`-X`) authentic white outer ring + glowing emerald-green tritium vial!
        _add_tritium_sight_lamp(
            bm,
            center=(+0.0051, sy * 0.0048, z_top + 0.0043),
            axis="X",
            sign=-1.0,
            r_bezel=0.00142,
            r_white=0.00126,
            r_green=0.00072,
            depth=0.0007,
            mat_cavity_idx=3,
            mat_white_idx=1,
            mat_green_idx=2,
        )
    # Side-visible tritium sight pip on camera-facing `-Y` rear sight flank for Beat 1A 3/4 depth!
    _add_tritium_sight_lamp(
        bm,
        center=(+0.0090, -0.00765, z_top + 0.0042),
        axis="Y",
        sign=-1.0,
        r_bezel=0.00105,
        r_white=0.00090,
        r_green=0.00052,
        depth=0.0005,
        mat_cavity_idx=3,
        mat_white_idx=1,
        mat_green_idx=2,
    )
    # Glock classic crisp white lower U-notch outline bar
    _add_box_to_bm(
        bm,
        +0.0045, +0.0054,
        -0.0033, +0.0033,
        z_top + 0.0019, z_top + 0.00265,
        mat_idx=1,
        bevel_offset=0.00014,
        bevel_segments=1,
    )

    # 7b. Front Dovetailed Steel Post Sight (`X = +0.1618 .. +0.1712`) + Hero White/Green Tritium Lamp!
    _add_box_to_bm(
        bm,
        +0.1616, +0.1714,
        -0.0029, +0.0029,
        z_top - 0.00030, z_top + 0.00045,
        mat_idx=3,
    )
    _add_box_to_bm(
        bm,
        +0.1620, +0.1710,
        -0.0025, +0.0025,
        z_top + 0.00025, z_top + 0.0014,
        mat_idx=0,
        bevel_offset=0.00028,
        bevel_segments=2,
    )
    # Tapered anti-glare trapezoidal front steel blade matching bullnose rake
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

    # Rear-facing (`-X`) authentic bright white ring + glowing green tritium vial
    _add_tritium_sight_lamp(
        bm,
        center=(+0.1625, 0.0, z_top + 0.0041),
        axis="X",
        sign=-1.0,
        r_bezel=0.00148,
        r_white=0.00132,
        r_green=0.00076,
        depth=0.0007,
        mat_cavity_idx=3,
        mat_white_idx=1,
        mat_green_idx=2,
    )
    # Bilateral (`-Y` camera-facing & `+Y`) high-vis white outer ring + glowing emerald tritium vial
    # so Shot 1A's front-3/4 macro catches razor-crisp white+green tritium night-sight glow!
    for sy in (-1.0, 1.0):
        _add_tritium_sight_lamp(
            bm,
            center=(+0.1665, sy * 0.00182, z_top + 0.0041),
            axis="Y",
            sign=sy,
            r_bezel=0.00125,
            r_white=0.00112,
            r_green=0.00064,
            depth=0.0006,
            mat_cavity_idx=3,
            mat_white_idx=1,
            mat_green_idx=2,
        )

    slide_obj = _create_mesh_obj(
        "Glock19_Slide",
        bm,
        col,
        [mat_steel, mat_tritium, mat_tritium_green, mat_cavity, mat_stainless],
        parent=parent,
        smooth=None,  # Respect crisp flat CNC slide planes + smooth 3-segment top chamfers & bullnose!
    )

    # 8. Subtle Micro-Relief Laser-Etched Right-Flank (`-Y`) Slide Markings (`"G19 Gen5"` / `"9x19"`)
    # Parented cleanly to `Glock19_Slide` so markings reciprocate rigidly during slide blowback!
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
        # Subtle 0.25mm micro-relief etched look (`extrude` extends ±0.125mm => 0.25mm total depth)
        curve.extrude = 0.000125
        curve.bevel_depth = 0.000032
        curve.bevel_resolution = 1
        curve.materials.append(mat_etch)

        mark_obj = bpy.data.objects.new(m_name, curve)
        col.objects.link(mark_obj)
        mark_obj.parent = slide_obj
        mark_obj.location = m_loc
        # Rotate +90° around X so text reads left-to-right (+X), upright (+Z), facing -Y camera!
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
    Build tilting Glock 19 Gen 5 Marksman barrel (`Glock19_Barrel`) & recessed dual-captive
    recoil guide rod (`Glock19_GuideRod`):
      - Sculpted chamfered square Marksman chamber hood recessed `0.35mm` inside the beveled
        ejection port with crisp breech face, loaded-chamber sight-cut notch, & lower locking lug.
      - True hollow `9.01mm` ID target-crowned barrel with 6 deep helical polygonal rifling flutes.
      - Deeply recessed steel dual-captive telescopic recoil-spring guide rod + coiled spring assembly.
      - Chambered brass casing peeking inside breech (`f=1..61`, handing off cleanly at `f=62`).
    """
    bm = bmesh.new()

    # 1. Sculpted Chamfered Square Marksman Barrel Hood (`X = +0.0636 .. +0.0975`, recessed 0.35mm inside port!)
    hood_xs = [+0.0636, +0.0642, +0.0968, +0.0976]
    # Chamfered upper corners mirroring slide contour, recessed cleanly (`Z_top = +0.06560` vs slide `+0.06600`)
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

    # Authentic top-rear loaded-chamber sight-cut notch (`X = +0.0636..+0.0662`) & lower tilting locking lug
    _add_box_to_bm(
        bm,
        +0.0635, +0.0662,
        -0.0014, +0.0014,
        +0.0648, +0.06575,
        mat_idx=1,
    )
    _add_box_to_bm(
        bm,
        +0.0660, +0.0940,
        -0.0054, +0.0054,
        +0.0384, +0.0442,
        mat_idx=0,
        bevel_offset=0.0005,
        bevel_segments=2,
    )
    # Cylindrical chamber-to-barrel transition collar (`X = +0.0960 .. +0.1025`)
    _add_x_cylinder_to_bm(bm, +0.0955, +0.1025, 0.0, +0.0500, 0.00745, 0.00690, segs=36, mat_idx=0)

    # 2. Hollow Cylindrical Marksman Barrel (`X = +0.098 .. +0.180`, OD=13.80mm, ID=9.01mm, 6 Polygonal Flutes!)
    r_od = 0.00690
    r_id = 0.004505  # Exact 9.01mm bore diameter!
    # Lathe stations: (x, r, is_rifled, mat_idx, smooth)
    lathe_spec: list[tuple[float, float, bool, int, bool]] = [
        (+0.0980, r_od, False, 0, True),
        (+0.1782, r_od, False, 0, True),
        (+0.1794, r_od - 0.00018, False, 0, True),
        (+0.1800, r_od - 0.00062, False, 0, True),       # Crisp outer muzzle chamfer
        (+0.1800, r_id + 0.00095, False, 0, False),      # Flat brushed muzzle face rim
        (+0.1794, r_id + 0.00042, False, 2, True),       # Subtle machined 11° Marksman target crown bevel!
        (+0.1786, r_id, True, 0, True),                  # Crown throat entry into 9.01mm bore
    ]
    # 12 axial rings running 68mm deep inside hollow bore for smooth 6-flute right-hand polygonal twist!
    for s_i in range(1, 13):
        bx = 0.1786 - (0.0676 * (s_i / 12.0))
        lathe_spec.append((bx, r_id, True, 0 if s_i < 10 else 1, True))
    lathe_spec.append((+0.1100, 0.00025, False, 1, False))  # Deep pitch-black breech plug

    segs = 48
    b_rings: list[list[bmesh.types.BMVert]] = []
    for x, r, is_rifled, _mi, _sm in lathe_spec:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            r_eff = r
            if is_rifled:
                # 6-flute Glock Marksman right-hand polygonal rifling (`1:9.84"` = 250mm/rev twist!)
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

    # 3. Deeply Recessed Steel Dual-Captive Recoil-Spring Guide Rod (`Z = +0.0365`, `X = +0.096..+0.1758`)
    bm_gr = bmesh.new()
    # Coiled flat-wire recoil spring ridges along concealed shank (visible when slide blows back 36mm!)
    _add_x_cylinder_to_bm(bm_gr, +0.096, +0.1725, 0.0, +0.0365, 0.00355, 0.00355, segs=24, mat_idx=2)
    for ic in range(14):
        cx0 = 0.099 + ic * 0.0051
        _add_x_cylinder_to_bm(bm_gr, cx0, cx0 + 0.0032, 0.0, +0.0365, 0.00405, 0.00405, segs=24, mat_idx=0)
    # Recessed outer steel bushing cap (`X = +0.1722 .. +0.1750`, recessed 3.2mm behind bullnose!)
    _add_x_cylinder_to_bm(bm_gr, +0.1722, +0.1750, 0.0, +0.0365, 0.00395, 0.00370, segs=28, mat_idx=0)
    # Dark annular recess groove surrounding inner captive guide-rod stud (`mat_idx = 2`)
    _add_x_cylinder_to_bm(bm_gr, +0.1738, +0.17515, 0.0, +0.0365, 0.00265, 0.00265, segs=24, mat_idx=2)
    # Brushed stainless dual-captive telescopic inner rod stud (`mat_idx = 1`) w/ chamfered tip & center dimple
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

    # 4. Chambered Brass Casing Peek inside Breech (visible when slide opens f=58..61, hands off at f=62!)
    bm_ch = bmesh.new()
    _add_x_cylinder_to_bm(bm_ch, +0.066, +0.086, -0.0008, +0.0505, 0.00496, 0.00485, segs=24, mat_idx=0)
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
