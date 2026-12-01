"""
armor_cutaway_asset.py — V16 Hero Armor, Anatomical Cutaways & Real Physics Engine
for `bulletproof-jacket-truth`: "How a Bulletproof Jacket Actually Works (The Controversial Truth)".

Builds all 5 non-overlapping spatial armor & cutaway stages (60 fps, 1800 frames, 30.0s):
  1. Stage 1 & 6 (`STAGE_LAB = (0, 0, 0)`):
     - Multi-part beveled NIJ IIIA / Tactical MOLLE Plate Carrier (`Officer_Vest_Root`) aligned to
       `OFFICER_CHEST_WORLD` & `OFFICER_YAW_DEG = -80 deg`, locked to `C.officer_recoil_x_at(f)` with
       4 horizontal MOLLE rows + bar-tacks, contoured shoulder pads, polymer quick-release buckles,
       `"NIJ IIIA"` tactical chest stencil, and f=198 smoking impact crater + curled fray splines.
     - Beat 6 Survivor Cracked SAPI Ceramic Plate (`Beat6_Cracked_Plate`) at `C.OFFICER_PLATE_HOLD_WORLD`
       with spiderweb radial `sic_fracture_core` crack grooves + embedded flattened copper/steel core.
  2. Stage 2 (`STAGE_KEVLAR = (20, 0, 1.35)`, Beat 2):
     - Brushed-steel ballistic test gantry + cutaway `1000D` Cordura outer carrier sliced cleanly via
       `studio_physics.add_live_boolean_cutaway` (`EXACT` solver).
     - `228` real beveled 3D interlocking golden Kevlar aramid spline tubes (ZERO alpha cards!) with
       Shape Key `"TrampolineCatch"` driven by `C.beat2_kevlar_depth_at(f) / 0.058`.
  3. Stage 3 (`STAGE_CLINICAL = (40, 0, 1.35)`, Beat 3):
     - Translucent clinical OR torso cutaway exposing 6 pairs of sculpted anatomical ribs, sternum,
       thoracic spine, backlit pulsing organic heart (`72 bpm` + `f=755` recoil jolt), flexing inner
       Kevlar trauma wall (`"BFD_44mm"` pushing exact `44 mm`), hairline glowing rib #4 fracture crease,
       surface-conforming `TexWave` shockwave cone (`mats["bfd_wave_phase_node"]`), and razor-minimal
       bare white `|<- 44 mm ->|` caliper (`DejaVuSans-Bold.ttf`, ZERO dark plaque!).
  4. Stage 4 (`STAGE_KNIFE = (60, 0, 1.35)`, Beat 4):
     - Heavy brushed-steel ballistic clamp seated at `Z = 1.15m` holding a `210`-strand 3D woven golden
       Kevlar panel: LEFT (`Y = -0.045m`) permanently embeds a stopped mushroomed 9mm copper pancake;
       RIGHT (`Y = +0.030m`) parts `+-14 mm` via `"KnifeSlice"` (`C.beat4_fiber_parting_at(f)`) as
       `28` curly severed golden fiber tips spring out the rear exit face.
  5. Stage 5 (`STAGE_CERAMIC = (80, 0, 1.35)`, Beat 5 Climax `0.08x` Slow-Mo):
     - Cutaway Cordura front wrap + `10 mm` `SiC` shooters-cut ceramic strike plate + `16 mm` white-cyan
       UHMWPE Dyneema backer (`"CatcherBulge"` driven by `C.beat5_uhmwpe_bulge_m_at(f)` + passive collider).
     - Real baked `studio_physics.shatter_mesh_voronoi(..., shard_count=32, seed=108)` with `ACTIVE`
       Bullet RigidBodies (`mass=0.06`, `CONVEX_HULL`, `kinematic_until_frame=1296`), 2-frame radial
       velocity kick (`f=1294->1295`), slow-mo `time_scale=0.14`, plus `40` blazing amber-gold spark streaks!
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_SCRIPT_DIR = Path(__file__).resolve().parent
_EPISODE_DIR = _SCRIPT_DIR.parent
_REPO_ROOT = _EPISODE_DIR.parent.parent
for _p in (str(_SCRIPT_DIR), str(_REPO_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import jacket_contract as C  # noqa: E402
import studio_physics  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# 0. Font, Material, Blender 5.3 Slotted-Action & Pure-bmesh Utilities
# ─────────────────────────────────────────────────────────────────────────────

def _resolve_bold_font() -> bpy.types.VectorFont | None:
    """Load bundled DejaVuSans-Bold.ttf cleanly with multi-path fallback."""
    candidates = (
        _EPISODE_DIR / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        _REPO_ROOT / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    )
    for fp in candidates:
        if fp.is_file():
            try:
                return bpy.data.fonts.load(str(fp), check_existing=True)
            except Exception:
                pass
    return None


def _get_mat(
    mats: dict[str, Any],
    keys: str | tuple[str, ...],
    fallback_name: str,
    rgba: tuple[float, float, float, float] = (0.5, 0.5, 0.5, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.45,
    coat: float = 0.0,
    emission_color: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    """Fetch material from shared `mats` dict (with safe fallback if optional accent key absent)."""
    key_list = (keys,) if isinstance(keys, str) else keys
    for k in key_list:
        m = mats.get(k)
        if m is not None and isinstance(m, bpy.types.Material):
            return m

    existing = bpy.data.materials.get(fallback_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(fallback_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission_color is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def _build_local_accent_mats(mats: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build secondary accent shaders (crisp pure-white stencil ink, singed impact, smoke, copper/lead)."""
    accent: dict[str, bpy.types.Material] = {}
    accent["stencil_ink"] = _get_mat(
        mats,
        ("tactical_stencil", "stencil_ink"),
        "Armor_Mat_TacticalStencil",
        rgba=(0.98, 0.99, 1.0, 1.0),
        metallic=0.0,
        roughness=0.78,
        emission_color=(1.0, 1.0, 1.0, 1.0),
        emission_strength=0.45,
    )
    accent["charred_entry"] = _get_mat(
        mats,
        ("charred_cordura", "gunpowder_scorch"),
        "Armor_Mat_CharredEntry",
        rgba=(0.015, 0.014, 0.016, 1.0),
        metallic=0.05,
        roughness=0.92,
    )
    accent["copper_slug"] = _get_mat(
        mats,
        ("bullet_copper", "copper_jacket", "copper", "brass_casing"),
        "Armor_Mat_CopperSlug",
        rgba=(0.76, 0.36, 0.16, 1.0),
        metallic=0.96,
        roughness=0.22,
        coat=0.10,
    )
    accent["lead_core"] = _get_mat(
        mats,
        ("bullet_lead", "lead_core", "lead"),
        "Armor_Mat_LeadCore",
        rgba=(0.24, 0.25, 0.27, 1.0),
        metallic=0.88,
        roughness=0.44,
    )
    accent["steel_core"] = _get_mat(
        mats,
        ("steel_penetrator", "brushed_steel", "steel"),
        "Armor_Mat_SteelPenetrator",
        rgba=(0.68, 0.70, 0.74, 1.0),
        metallic=0.98,
        roughness=0.18,
    )
    accent["rib_crack_glow"] = _get_mat(
        mats,
        ("rib_fracture_glow", "bfd_fracture_glow"),
        "Armor_Mat_RibFractureGlow",
        rgba=(0.95, 0.18, 0.08, 1.0),
        metallic=0.0,
        roughness=0.35,
        emission_color=(1.0, 0.22, 0.08, 1.0),
        emission_strength=4.2,
    )
    accent["impact_smoke"] = _build_impact_smoke_material()
    return accent


def _build_impact_smoke_material() -> bpy.types.Material:
    """Translucent shadow-bypassing pale impact smoke wisp shader for Beat 1C chest hit."""
    name = "Armor_Mat_ImpactSmokeWisp"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.50, 0.53, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = 0.26

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])

    fade = nt.nodes.new("ShaderNodeMath")
    fade.operation = "MULTIPLY"
    fade.inputs[1].default_value = 0.28
    nt.links.new(inv.outputs["Value"], fade.inputs[0])

    mix_wisp = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fade.outputs["Value"], mix_wisp.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_wisp.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_wisp.inputs[2])

    # Shadow bypass so wisps never darken Officer's face or vest!
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_wisp.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_shad.inputs[2])
    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def _set_fcurve_interpolation(
    id_block: Any,
    interp: str = "CONSTANT",
    data_path_substrs: tuple[str, ...] | None = None,
) -> None:
    """Apply interpolation cleanly across Blender 4.x & 5.3 Slotted Actions via `C.iter_action_fcurves`."""
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in C.iter_action_fcurves(ad.action):
        if data_path_substrs is not None:
            if not any(sub in fc.data_path for sub in data_path_substrs):
                continue
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def _set_visibility_window(
    obj: bpy.types.Object,
    vis_start: int,
    vis_end: int,
    total_frames: int = C.TOTAL_FRAMES,
) -> None:
    """Show `obj` ONLY inside inclusive `[vis_start, vis_end]` via exact CONSTANT keyframes."""
    s = max(1, int(vis_start))
    e = min(int(total_frames), int(vis_end))
    for dp in ("hide_viewport", "hide_render"):
        if s > 1:
            setattr(obj, dp, True)
            obj.keyframe_insert(data_path=dp, frame=1)
            obj.keyframe_insert(data_path=dp, frame=s - 1)
        setattr(obj, dp, False)
        obj.keyframe_insert(data_path=dp, frame=s)
        if e < total_frames:
            obj.keyframe_insert(data_path=dp, frame=e)
            setattr(obj, dp, True)
            obj.keyframe_insert(data_path=dp, frame=e + 1)
    _set_fcurve_interpolation(obj, "CONSTANT", ("hide_viewport", "hide_render"))


def _keyframe_shader_phase(node_or_socket: Any, frame: int, val: float) -> None:
    """Safely keyframe `mats['bfd_wave_phase_node']` whether it is a Value node, Wave node, or Float socket."""
    if node_or_socket is None:
        return
    try:
        # Case 1: NodeSocketFloat directly
        if hasattr(node_or_socket, "default_value") and hasattr(node_or_socket, "keyframe_insert"):
            node_or_socket.default_value = float(val)
            node_or_socket.keyframe_insert(data_path="default_value", frame=int(frame))
            return
        # Case 2: ShaderNodeValue
        if getattr(node_or_socket, "type", "") == "VALUE" and len(node_or_socket.outputs) > 0:
            sock = node_or_socket.outputs[0]
            sock.default_value = float(val)
            sock.keyframe_insert(data_path="default_value", frame=int(frame))
            return
        # Case 3: ShaderNodeTexWave or node with "Phase Offset" input
        inputs = getattr(node_or_socket, "inputs", None)
        if inputs is not None:
            for name in ("Phase Offset", "Phase", "Value", "W", "Fac"):
                if name in inputs:
                    sock = inputs[name]
                    sock.default_value = float(val)
                    sock.keyframe_insert(data_path="default_value", frame=int(frame))
                    return
    except Exception:
        pass


def _create_empty(
    name: str,
    col: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.empty_display_size = 0.05
    emp.location = location
    emp.rotation_euler = rotation
    col.objects.link(emp)
    if parent is not None:
        emp.parent = parent
    return emp


def _finalize_bmesh(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list[bpy.types.Material],
    col: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    smooth: bool = True,
    shadow: bool = True,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    """
    Finalize a `bmesh` into a Blender 5.3 mesh object.
    STRICT BLENDER 5.3 RULE: Always append ALL materials to `mesh.materials` BEFORE `bm.to_mesh(mesh)`!
    """
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if smooth:
        for f in bm.faces:
            f.smooth = True

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    if hasattr(obj, "visible_shadow"):
        obj.visible_shadow = bool(shadow)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _add_beveled_box(
    bm: bmesh.types.BMesh,
    size: tuple[float, float, float],
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.002,
    segs: int = 2,
    mat_idx: int = 0,
    smooth: bool = False,
    rot_z: float = 0.0,
) -> list[bmesh.types.BMFace]:
    """Append a centered, beveled box into `bm` and return its created faces."""
    sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
    mat_xf = Matrix.Translation(Vector(center))
    if abs(rot_z) > 1e-6:
        mat_xf = mat_xf @ Matrix.Rotation(float(rot_z), 4, "Z")
    mat_xf = mat_xf @ Matrix.Diagonal((sx, sy, sz, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_xf)
    verts = res["verts"]
    vset = set(verts)
    edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    if bevel > 0.0 and edges:
        bev = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=float(bevel),
            segments=int(segs),
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        faces = list(set(faces) | set(bev.get("faces", [])))
    for f in faces:
        if f.is_valid:
            f.material_index = int(mat_idx)
            f.smooth = bool(smooth)
    return faces


def _add_tube_along_points(
    bm: bmesh.types.BMesh,
    pts: list[Vector],
    radii: float | list[float] | list[tuple[float, float]],
    sides: int = 6,
    mat_idx: int = 0,
    cap_ends: bool = True,
    smooth: bool = True,
    up_hint: Vector | None = None,
) -> list[bmesh.types.BMVert]:
    """
    Sweep a parallel-transport cylindrical/elliptical tube along `pts` inside `bm`.
    Zero gimbal-lock twists, ultra-fast bmesh batching for 220+ Kevlar splines & anatomical ribs!
    """
    n = len(pts)
    if n < 2:
        return []

    tangents: list[Vector] = []
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-8:
            t = Vector((1.0, 0.0, 0.0))
        else:
            t.normalize()
        tangents.append(t)

    # Initial frame via parallel transport
    ref = up_hint.normalized() if up_hint is not None else Vector((0.0, 0.0, 1.0))
    if abs(tangents[0].dot(ref)) > 0.94:
        ref = Vector((1.0, 0.0, 0.0))
    binorm = tangents[0].cross(ref).normalized()
    norm = binorm.cross(tangents[0]).normalized()

    rings: list[list[bmesh.types.BMVert]] = []
    all_verts: list[bmesh.types.BMVert] = []

    for i in range(n):
        if i > 0:
            t_prev = tangents[i - 1]
            t_curr = tangents[i]
            axis = t_prev.cross(t_curr)
            if axis.length > 1e-7:
                ang = math.acos(max(-1.0, min(1.0, t_prev.dot(t_curr))))
                q_mat = Matrix.Rotation(ang, 3, axis.normalized())
                norm = (q_mat @ norm).normalized()
                binorm = t_curr.cross(norm).normalized()
                norm = binorm.cross(t_curr).normalized()

        if isinstance(radii, (int, float)):
            rx = ry = float(radii)
        else:
            rv = radii[i]
            if isinstance(rv, (tuple, list)):
                rx, ry = float(rv[0]), float(rv[1])
            else:
                rx = ry = float(rv)

        ring: list[bmesh.types.BMVert] = []
        p = pts[i]
        for s in range(sides):
            ang = math.tau * s / float(sides)
            off = norm * (math.cos(ang) * rx) + binorm * (math.sin(ang) * ry)
            v = bm.verts.new(p + off)
            ring.append(v)
            all_verts.append(v)
        rings.append(ring)

    for i in range(n - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for s in range(sides):
            s_next = (s + 1) % sides
            try:
                f = bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))
                f.material_index = int(mat_idx)
                f.smooth = bool(smooth)
            except ValueError:
                pass

    if cap_ends and sides >= 3:
        for cap_ring, rev in ((rings[0], True), (rings[-1], False)):
            verts_cap = list(reversed(cap_ring)) if rev else cap_ring
            try:
                fc = bm.faces.new(verts_cap)
                fc.material_index = int(mat_idx)
                fc.smooth = False
            except ValueError:
                pass

    return all_verts


def _add_sapi_plate_bmesh(
    bm: bmesh.types.BMesh,
    width_y: float = 0.22,
    height_z: float = 0.26,
    thickness_x: float = 0.010,
    corner_cut: float = 0.045,
    bevel: float = 0.0015,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat_idx: int = 0,
    smooth: bool = False,
) -> list[bmesh.types.BMFace]:
    """
    Build an authentic beveled NIJ/SAPI shooters-cut ballistic ceramic plate centered at `center`
    with face normal along X (thickness along X, width along Y, height along Z).
    """
    cx, cy, cz = center
    hy = width_y * 0.5
    hz = height_z * 0.5
    hx = thickness_x * 0.5
    cc = min(corner_cut, hy * 0.6, hz * 0.4)

    # Shooters-cut 6-vertex silhouette in (Y, Z) plane
    poly_yz = [
        (-hy, -hz),
        (+hy, -hz),
        (+hy, +hz - cc),
        (+hy - cc, +hz),
        (-hy + cc, +hz),
        (-hy, +hz - cc),
    ]

    front_v = [bm.verts.new((cx - hx, cy + py, cz + pz)) for py, pz in poly_yz]
    back_v = [bm.verts.new((cx + hx, cy + py, cz + pz)) for py, pz in poly_yz]
    created_faces: list[bmesh.types.BMFace] = []

    f_front = bm.faces.new(list(reversed(front_v)))
    f_back = bm.faces.new(back_v)
    created_faces.extend([f_front, f_back])

    nv = len(poly_yz)
    for i in range(nv):
        j = (i + 1) % nv
        created_faces.append(bm.faces.new((front_v[i], front_v[j], back_v[j], back_v[i])))

    vset = set(front_v) | set(back_v)
    edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
    if bevel > 0.0 and edges:
        bev = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=float(bevel),
            segments=2,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        created_faces = list(set(created_faces) | set(bev.get("faces", [])))

    for f in created_faces:
        if f.is_valid:
            f.material_index = int(mat_idx)
            f.smooth = bool(smooth)
    return created_faces


def _add_mushroomed_9mm_bmesh(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    copper_mat_idx: int = 0,
    lead_mat_idx: int = 1,
    radius_m: float = 0.0095,
    thickness_m: float = 0.0055,
    seed: int = 77,
) -> None:
    """
    Build a hyper-detailed flattened mushroomed 9mm FMJ copper-jacket pancake with scalloped petals
    curling back around an exposed dull lead core (facing -X along bullet flight axis).
    """
    rng = random.Random(seed)
    cx, cy, cz = center
    # Flattened irregular copper disc with 6 peeled petals
    rings = 5
    segs = 24
    ring_verts: list[list[bmesh.types.BMVert]] = []
    for r_i in range(rings + 1):
        t = r_i / float(rings)
        ring: list[bmesh.types.BMVert] = []
        for s_i in range(segs):
            ang = math.tau * s_i / float(segs)
            petal = 1.0 + 0.16 * math.sin(ang * 6.0 + 0.35) * (t ** 1.5) + rng.uniform(-0.025, 0.025) * t
            rad = max(0.0005, radius_m * t * petal)
            # Front dome slightly convex in +X, edges curling slightly back toward -X like real mushrooming!
            x_off = thickness_m * (0.45 * (1.0 - t * t) - 0.32 * (t ** 2.6) * (0.7 + 0.3 * math.cos(ang * 6.0)))
            ring.append(bm.verts.new((cx + x_off, cy + rad * math.cos(ang), cz + rad * math.sin(ang))))
        ring_verts.append(ring)

    # Rear base ring (cylinder stub of copper base pointing -X)
    rear_r = radius_m * 0.48
    rear_ring = [
        bm.verts.new((cx - thickness_m * 0.72, cy + rear_r * math.cos(math.tau * s / segs), cz + rear_r * math.sin(math.tau * s / segs)))
        for s in range(segs)
    ]

    for r_i in range(rings):
        r0 = ring_verts[r_i]
        r1 = ring_verts[r_i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = lead_mat_idx if r_i < 2 else copper_mat_idx
            f.smooth = True

    outer = ring_verts[-1]
    for s in range(segs):
        sn = (s + 1) % segs
        f = bm.faces.new((outer[s], rear_ring[s], rear_ring[sn], outer[sn]))
        f.material_index = copper_mat_idx
        f.smooth = True

    try:
        fc_front = bm.faces.new(ring_verts[0])
        fc_front.material_index = lead_mat_idx
        fc_front.smooth = True
    except ValueError:
        pass
    try:
        fc_rear = bm.faces.new(list(reversed(rear_ring)))
        fc_rear.material_index = copper_mat_idx
        fc_rear.smooth = False
    except ValueError:
        pass


def _add_hex_bolt(
    bm: bmesh.types.BMesh,
    pos: tuple[float, float, float],
    axis: str = "X",
    radius: float = 0.0045,
    height: float = 0.0040,
    mat_idx: int = 0,
) -> None:
    """Append a crisp chamfered hexagonal socket-head bolt at `pos` aligned along `axis`."""
    mat = Matrix.Translation(Vector(pos))
    if axis == "X":
        mat = mat @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
    elif axis == "Y":
        mat = mat @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=6,
        radius1=radius,
        radius2=radius * 0.94,
        depth=height,
        matrix=mat,
    )
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = False


def _create_3d_woven_kevlar_panel(
    name: str,
    col: bpy.types.Collection,
    mat_kevlar: bpy.types.Material,
    center_world: tuple[float, float, float],
    width_y: float,
    height_z: float,
    n_plies: int = 3,
    n_warp_per_ply: int = 38,
    n_weft_per_ply: int = 38,
    strand_radius: float = 0.0014,
    ply_spacing_x: float = 0.0056,
    longitudinal_segs: int = 18,
    parent: bpy.types.Object | None = None,
    pouch_pocket_yz: tuple[float, float, float, float] | None = None,
) -> tuple[bpy.types.Object, int]:
    """
    Build a high-precision multi-ply interlocking 3D golden Kevlar woven aramid mesh (ZERO alpha cards!).
    - Warp strands run along Z; weft strands run along Y, undulating over/under each other in authentic
      plain-weave basket interlock across `n_plies` staggered X layers (`X = 0.0 .. (n_plies-1)*ply_spacing_x`).
    - Optional `pouch_pocket_yz = (py, pz, rad, depth_x)` molds an intact permanent bullet-catch pocket!
    Returns `(obj, strand_count)`.
    """
    bm = bmesh.new()
    hy = width_y * 0.5
    hz = height_z * 0.5
    crimp_amp = strand_radius * 0.72
    strand_count = 0

    for ply in range(n_plies):
        x_base = ply * ply_spacing_x
        phase_shift = ply * math.pi * 0.5  # Stagger alternate plies like real 30-layer ballistic aramid!

        # 1. Warp strands (running vertically along Z, spaced across Y)
        for i in range(n_warp_per_ply):
            ty = (i + 0.5) / float(n_warp_per_ply)
            y_pos = -hy + ty * width_y
            pts: list[Vector] = []
            for s in range(longitudinal_segs + 1):
                tz = s / float(longitudinal_segs)
                z_pos = -hz + tz * height_z
                # Over-under interlock wave frequency synced to weft pitch
                undul = math.sin(tz * n_weft_per_ply * math.pi + i * math.pi + phase_shift) * crimp_amp
                x_p = x_base + undul
                if pouch_pocket_yz is not None:
                    py, pz, prad, pdepth = pouch_pocket_yz
                    dr = math.hypot(y_pos - py, z_pos - pz)
                    if dr < prad * 1.45:
                        x_p += pdepth * math.exp(-((dr / prad) ** 2))
                pts.append(Vector((x_p, y_pos, z_pos)))
            _add_tube_along_points(
                bm,
                pts,
                radii=strand_radius,
                sides=6,
                mat_idx=0,
                cap_ends=False,
                smooth=True,
                up_hint=Vector((1.0, 0.0, 0.0)),
            )
            strand_count += 1

        # 2. Weft strands (running horizontally along Y, spaced across Z)
        for j in range(n_weft_per_ply):
            tz = (j + 0.5) / float(n_weft_per_ply)
            z_pos = -hz + tz * height_z
            pts = []
            for s in range(longitudinal_segs + 1):
                ty = s / float(longitudinal_segs)
                y_pos = -hy + ty * width_y
                undul = -math.sin(ty * n_warp_per_ply * math.pi + j * math.pi + phase_shift) * crimp_amp
                x_p = x_base + undul
                if pouch_pocket_yz is not None:
                    py, pz, prad, pdepth = pouch_pocket_yz
                    dr = math.hypot(y_pos - py, z_pos - pz)
                    if dr < prad * 1.45:
                        x_p += pdepth * math.exp(-((dr / prad) ** 2))
                pts.append(Vector((x_p, y_pos, z_pos)))
            _add_tube_along_points(
                bm,
                pts,
                radii=strand_radius,
                sides=6,
                mat_idx=0,
                cap_ends=False,
                smooth=True,
                up_hint=Vector((1.0, 0.0, 0.0)),
            )
            strand_count += 1

    obj = _finalize_bmesh(
        name,
        bm,
        [mat_kevlar],
        col,
        location=center_world,
        parent=parent,
        smooth=True,
        shadow=True,
    )
    return obj, strand_count


# ─────────────────────────────────────────────────────────────────────────────
# 1. Stage 1 & 6 — Hero Officer Tactical Vest + Beat 6 Cracked SAPI Plate
# ─────────────────────────────────────────────────────────────────────────────

def _build_officer_vest_and_beat6_plate(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    accent: dict[str, bpy.types.Material],
    bold_font: bpy.types.VectorFont | None,
    total_frames: int,
) -> dict[str, Any]:
    """
    Build `Officer_Vest_Root` (Stage 1 & 6) centered on the Officer's torso axis
    `(C.OFFICER_POS[0], C.OFFICER_POS[1], C.OFFICER_CHEST_WORLD[2])` facing `C.OFFICER_YAW_DEG = -80 deg`
    synced to `C.officer_recoil_x_at(f)` + Beat 6 `Beat6_Cracked_Plate` at `C.OFFICER_PLATE_HOLD_WORLD`.
    """
    mat_cordura = _get_mat(mats, "cordura_1000d", "Fallback_Cordura1000D", (0.045, 0.048, 0.055, 1.0), 0.0, 0.80)
    mat_polymer = _get_mat(mats, "glock_polymer", "Fallback_Polymer", (0.032, 0.034, 0.038, 1.0), 0.05, 0.42)
    mat_kevlar = _get_mat(mats, "kevlar_gold", "Fallback_KevlarGold", (0.76, 0.56, 0.14, 1.0), 0.15, 0.36)
    mat_sic = _get_mat(mats, "sic_ceramic", "Fallback_SiC", (0.075, 0.080, 0.088, 1.0), 0.12, 0.24, coat=0.25)
    mat_frac = _get_mat(mats, "sic_fracture_core", "Fallback_SiCFrac", (0.48, 0.52, 0.58, 1.0), 0.35, 0.16, coat=0.45)

    # ── A. Officer_Vest_Root (Centered on Officer torso axis (1.10, 0.00, 1.35), yaw = -80 deg) ──
    # In torso-centered local space (MPFB2 rest -Y forward, +Y back, +-X lateral ribs, Z vertical):
    #   MPFB2 athletic male chest + knit sweater extends roughly +-0.205m laterally & +-0.165m front-to-back.
    #   - Front ballistic panel: 0.028m thick, outer = -0.188m, inner = -0.160m (ZERO chest poke-through!)
    #   - Rear ballistic panel:  0.028m thick, outer = +0.175m, inner = +0.147m (ZERO back poke-through!)
    #   - Closed contoured side cummerbund wraps: 0.024m thick around +-0.215m lateral ribs (ZERO side gaps!)
    #   - Contoured shoulder pads: 0.028m thick arching Z = +0.23..+0.26m with 0.10m neck cutout!
    bx = float(C.OFFICER_POS[0])
    by = float(C.OFFICER_POS[1])
    bz = float(C.OFFICER_CHEST_WORLD[2])
    vest_root = _create_empty(
        "Officer_Vest_Root",
        col,
        location=(bx, by, bz),
        rotation=(0.0, 0.0, math.radians(C.OFFICER_YAW_DEG)),
        parent=root,
    )

    bm_vest = bmesh.new()
    # Material slots: 0=cordura_1000d (jet-black tactical Cordura carrier), 1=glock_polymer (VDI-30 MOLLE/hardware)
    front_curve = 0.024
    rear_curve = 0.024
    panel_w = 0.36
    panel_top_w = 0.30
    panel_h = 0.44  # Z: -0.22 .. +0.22 m around chest center!

    # 1. Contoured Front Ballistic Panel (thickness 0.028m: outer -0.188m, inner -0.160m, 0.36m -> 0.30m shooters-cut)
    _add_contoured_carrier_panel(
        bm_vest,
        y_outer=-0.188,
        y_inner=-0.160,
        width_x=panel_w,
        top_width_x=panel_top_w,
        height_z=panel_h,
        curve_depth=front_curve,
        facing_sign=-1.0,
        neck_scoop_z=0.018,
        mat_idx=0,
    )
    # 2. Contoured Rear Ballistic Panel (thickness 0.028m: outer +0.175m, inner +0.147m, 0.36m -> 0.30m upper taper)
    _add_contoured_carrier_panel(
        bm_vest,
        y_outer=+0.175,
        y_inner=+0.147,
        width_x=panel_w,
        top_width_x=panel_top_w,
        height_z=panel_h,
        curve_depth=rear_curve,
        facing_sign=+1.0,
        neck_scoop_z=0.012,
        mat_idx=0,
    )

    # 3. 4 Horizontal Front MOLLE Webbing Rows + Bar-Tack Dividers (`glock_polymer` contrast on jet-black Cordura!)
    molle_zs = (-0.168, -0.118, -0.068, -0.018)
    hx_ref = panel_w * 0.5
    for mz in molle_zs:
        n_cols = 8
        span_x = 0.304
        dx_col = span_x / float(n_cols)
        for c_i in range(n_cols):
            x_c = -span_x * 0.5 + (c_i + 0.5) * dx_col
            tx = x_c / hx_ref
            curve_y = front_curve * (tx * tx)
            # Match tangent slope of curved front ballistic panel so straps hug flush!
            slope_rad = math.atan2(2.0 * front_curve * x_c / (hx_ref * hx_ref), 1.0)
            _add_beveled_box(
                bm_vest,
                size=(dx_col - 0.0035, 0.0068, 0.025),
                center=(x_c, -0.1895 + curve_y, mz),
                bevel=0.0012,
                segs=1,
                mat_idx=1,
                smooth=False,
                rot_z=slope_rad,
            )
            # Raised vertical bar-tack stitch rib between PALS/MOLLE loops
            if c_i < n_cols - 1:
                x_bt = x_c + dx_col * 0.5
                tx_bt = x_bt / hx_ref
                bt_curve = front_curve * (tx_bt * tx_bt)
                bt_slope = math.atan2(2.0 * front_curve * x_bt / (hx_ref * hx_ref), 1.0)
                _add_beveled_box(
                    bm_vest,
                    size=(0.0044, 0.0086, 0.027),
                    center=(x_bt, -0.1908 + bt_curve, mz),
                    bevel=0.0008,
                    segs=1,
                    mat_idx=1,
                    smooth=False,
                    rot_z=bt_slope,
                )

    # 3B. 3 Horizontal Rear MOLLE Webbing Rows on Back Carrier (`glock_polymer`)
    for mz in (-0.155, -0.100, -0.045):
        n_cols_r = 6
        span_xr = 0.276
        dx_r = span_xr / float(n_cols_r)
        for c_i in range(n_cols_r):
            x_c = -span_xr * 0.5 + (c_i + 0.5) * dx_r
            tx = x_c / hx_ref
            curve_y = -rear_curve * (tx * tx)
            slope_rad = math.atan2(-2.0 * rear_curve * x_c / (hx_ref * hx_ref), 1.0)
            _add_beveled_box(
                bm_vest,
                size=(dx_r - 0.004, 0.0060, 0.024),
                center=(x_c, +0.1765 + curve_y, mz),
                bevel=0.0010,
                segs=1,
                mat_idx=1,
                smooth=False,
                rot_z=slope_rad,
            )

    # 4. Contoured Upper Chest Velcro Loop Panel (local z = +0.066 .. +0.152, follows panel curve cleanly!)
    _add_contoured_carrier_panel(
        bm_vest,
        y_outer=-0.1945,
        y_inner=-0.1865,
        width_x=0.205,
        top_width_x=0.195,
        height_z=0.086,
        curve_depth=front_curve * ((0.1025 / hx_ref) ** 2),
        facing_sign=-1.0,
        z_center=+0.108,
        neck_scoop_z=0.0,
        mat_idx=1,
    )

    # 5. Closed Contoured Side Cummerbund Wraps (`0.024m` thick around `+-0.215m` lateral ribs) + Buckles
    for side in (-1.0, 1.0):
        # Solid seamless contoured cummerbund wall closing front (-0.166) -> lateral ribs (+-0.216) -> rear (+0.153)
        _add_contoured_cummerbund_wrap(
            bm_vest,
            side=side,
            y_front=-0.166,
            y_back=+0.153,
            x_edge_mid=0.168,
            x_rib_mid=0.216,
            thickness=0.024,
            z_bot=-0.214,
            z_top_end=+0.068,
            z_top_axilla=+0.036,
            mat_idx=0,
        )
        # 3 contoured side MOLLE webbing bands hugging the outer cummerbund wall (`glock_polymer`)
        for sz in (-0.158, -0.098, -0.038):
            _add_contoured_cummerbund_wrap(
                bm_vest,
                side=side,
                y_front=-0.132,
                y_back=+0.120,
                x_edge_mid=0.189,
                x_rib_mid=0.2305,
                thickness=0.0055,
                z_bot=sz - 0.0125,
                z_top_end=sz + 0.0125,
                z_top_axilla=sz + 0.0125,
                mat_idx=1,
            )

        # Heavy ROC quick-release matte VDI-30 polymer side buckle + raised pull tab (`glock_polymer`)
        _add_beveled_box(
            bm_vest,
            size=(0.020, 0.052, 0.072),
            center=(side * 0.203, -0.128, -0.098),
            bevel=0.0035,
            segs=2,
            mat_idx=1,
            smooth=False,
            rot_z=side * math.radians(-22.0),
        )
        _add_beveled_box(
            bm_vest,
            size=(0.012, 0.022, 0.032),
            center=(side * 0.216, -0.136, -0.098),
            bevel=0.0022,
            segs=2,
            mat_idx=1,
            smooth=False,
            rot_z=side * math.radians(-22.0),
        )

        # 6. Thick Contoured Shoulder Pads (`0.028m` thick arching Z=+0.23..+0.26m ABOVE shoulders, 0.10m neck cutout!)
        _add_contoured_shoulder_pad(
            bm_vest,
            side=side,
            y_front=-0.175,
            y_back=+0.162,
            z_end_bot=+0.188,
            z_apex_bot=+0.230,
            thickness_z=0.028,
            x_neck_half=0.050,
            pad_width=0.084,
            mat_idx=0,
        )
        # Matte VDI-30 polymer top load-bearing reinforcement strap over each shoulder pad
        _add_contoured_shoulder_pad(
            bm_vest,
            side=side,
            y_front=-0.178,
            y_back=+0.165,
            z_end_bot=+0.214,
            z_apex_bot=+0.256,
            thickness_z=0.0055,
            x_neck_half=0.070,
            pad_width=0.044,
            mat_idx=1,
        )
        # Front shoulder polymer D-ring buckle + keeper loop (`glock_polymer`)
        sh_x = side * 0.095
        sh_curve = front_curve * ((sh_x / hx_ref) ** 2)
        sh_slope = math.atan2(2.0 * front_curve * sh_x / (hx_ref * hx_ref), 1.0)
        _add_beveled_box(
            bm_vest,
            size=(0.052, 0.016, 0.030),
            center=(sh_x, -0.191 + sh_curve, +0.186),
            bevel=0.0028,
            segs=2,
            mat_idx=1,
            smooth=False,
            rot_z=sh_slope,
        )
        # Recessed inner D-ring latch bar
        _add_beveled_box(
            bm_vest,
            size=(0.036, 0.010, 0.012),
            center=(sh_x, -0.197 + sh_curve, +0.174),
            bevel=0.0020,
            segs=2,
            mat_idx=1,
            smooth=False,
            rot_z=sh_slope,
        )

    vest_mesh_obj = _finalize_bmesh(
        "Officer_Tactical_Carrier",
        bm_vest,
        [mat_cordura, mat_polymer],
        col,
        parent=vest_root,
        smooth=False,
        shadow=True,
    )

    # 7. Crisp Bold Pure-White `"NIJ IIIA"` Tactical Chest Velcro Lettering (Emission 0.45 matte stencil!)
    stencil_curve = bpy.data.curves.new("Officer_Vest_NIJ_Stencil_Curve", type="FONT")
    stencil_curve.body = "NIJ IIIA"
    if bold_font is not None:
        stencil_curve.font = bold_font
    stencil_curve.size = 0.032
    stencil_curve.space_character = 1.08
    stencil_curve.align_x = "CENTER"
    stencil_curve.align_y = "CENTER"
    stencil_curve.extrude = 0.0012
    stencil_curve.bevel_depth = 0.00028
    stencil_curve.bevel_resolution = 1
    stencil_curve.materials.append(accent["stencil_ink"])

    stencil_obj = bpy.data.objects.new("Officer_Vest_NIJ_Stencil", stencil_curve)
    # In vest_root local space, front face faces -Y => rotate +90 deg X so +Z text normal faces -Y!
    # Proud 1.5mm in front of the contoured upper chest Velcro patch (y_outer = -0.1945)
    stencil_obj.location = (0.0, -0.1960, +0.108)
    stencil_obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    stencil_obj.parent = vest_root
    if hasattr(stencil_obj, "visible_shadow"):
        stencil_obj.visible_shadow = False
    col.objects.link(stencil_obj)

    # 8. Darkened Charred f=198 Center-Chest Bullet Impact Crater + Curled Black Cordura & Golden Kevlar Frays!
    crater_root = _create_empty(
        "Officer_Impact_Crater_Root",
        col,
        location=(0.0, -0.1888, +0.030),  # Flush on expanded front outer carrier (-0.188m), World Z = 1.38!
        parent=vest_root,
    )
    bm_crater = bmesh.new()
    # Material slots: 0=charred_entry, 1=cordura_1000d, 2=kevlar_gold, 3=lead_core
    # Darkened gunpowder-scorched circular bullet entry cavity + puckered raised Cordura collar
    c_segs = 22
    c_rings = [
        (0.0012, +0.0075, 3),  # Inner flattened lead smudge at crater bottom
        (0.0068, +0.0060, 0),  # Deep darkened scorched cavity core
        (0.0125, -0.0018, 0),  # Charred blackened bullet rim
        (0.0190, -0.0036, 1),  # Puckered raised jet-black Cordura entry lip
        (0.0290, +0.0008, 0),  # Outer gunpowder soot halo blending flush into carrier panel
    ]
    cr_ring_verts: list[list[bmesh.types.BMVert]] = []
    rng_cr = random.Random(198)
    for r_rad, y_off, _mi in c_rings:
        ring = []
        for s in range(c_segs):
            ang = math.tau * s / float(c_segs)
            jit = 1.0 + rng_cr.uniform(-0.10, 0.10) if r_rad > 0.004 else 1.0
            ring.append(bm_crater.verts.new((r_rad * jit * math.cos(ang), y_off, r_rad * jit * math.sin(ang))))
        cr_ring_verts.append(ring)
    for r_i in range(len(c_rings) - 1):
        mi = c_rings[r_i][2]
        for s in range(c_segs):
            sn = (s + 1) % c_segs
            f = bm_crater.faces.new((cr_ring_verts[r_i][s], cr_ring_verts[r_i][sn], cr_ring_verts[r_i + 1][sn], cr_ring_verts[r_i + 1][s]))
            f.material_index = mi
            f.smooth = True
    try:
        fc = bm_crater.faces.new(cr_ring_verts[0])
        fc.material_index = 3
        fc.smooth = True
    except ValueError:
        pass

    # 24 curled 3D torn jet-black Cordura fray splines + 12 subtle golden Kevlar frayed edges peeking out!
    for idx in range(36):
        ang = math.tau * idx / 36.0 + rng_cr.uniform(-0.10, 0.10)
        is_kev = (idx % 3 == 0)
        base_r = 0.0078 if is_kev else 0.0118
        length = rng_cr.uniform(0.013, 0.023) if is_kev else rng_cr.uniform(0.012, 0.025)
        curl = rng_cr.uniform(0.004, 0.010)
        pts = []
        for s in range(6):
            t = s / 5.0
            rad_s = base_r + length * t * (0.68 if is_kev else 0.74)
            y_s = -0.0018 - (length * t * (0.52 if is_kev else 0.56)) + curl * math.sin(t * math.pi * 1.45)
            swirl = ang + 0.35 * t * (1.0 if idx % 2 == 0 else -1.0)
            pts.append(Vector((rad_s * math.cos(swirl), y_s, rad_s * math.sin(swirl))))
        rads = [(0.00105 if is_kev else 0.00095) * (1.0 - 0.52 * (s / 5.0)) for s in range(6)]
        _add_tube_along_points(
            bm_crater,
            pts,
            radii=rads,
            sides=5,
            mat_idx=2 if is_kev else 1,
            cap_ends=True,
            smooth=True,
        )

    crater_obj = _finalize_bmesh(
        "Officer_Vest_ImpactCrater",
        bm_crater,
        [accent["charred_entry"], mat_cordura, mat_kevlar, accent["lead_core"]],
        col,
        parent=crater_root,
        smooth=True,
        shadow=False,
    )
    _set_visibility_window(crater_obj, C.EV["vest_hit_9mm"], total_frames, total_frames)

    # 3 subtle rising translucent smoke curls drifting upward from the chest impact (f=198..300)
    smoke_objs: list[bpy.types.Object] = []
    for w_i in range(3):
        bm_sm = bmesh.new()
        w_pts = []
        for s in range(10):
            t = s / 9.0
            ang = t * math.pi * 2.2 + w_i * 2.1
            w_pts.append(
                Vector(
                    (
                        0.009 * math.sin(ang) * t + (w_i - 1) * 0.005,
                        -0.014 - 0.018 * t,
                        0.008 + 0.095 * t,
                    )
                )
            )
        w_rads = [0.003 + 0.012 * math.sin(math.pi * (s / 9.0)) for s in range(10)]
        _add_tube_along_points(bm_sm, w_pts, radii=w_rads, sides=7, mat_idx=0, cap_ends=True, smooth=True)
        sm_obj = _finalize_bmesh(
            f"Officer_ImpactSmoke_{w_i:02d}",
            bm_sm,
            [accent["impact_smoke"]],
            col,
            parent=crater_root,
            smooth=True,
            shadow=False,
        )
        _set_visibility_window(sm_obj, C.EV["vest_hit_9mm"], 300, total_frames)
        # Animate gentle upward drift & bloom
        for f in range(C.EV["vest_hit_9mm"], 301, 6):
            dt = (f - C.EV["vest_hit_9mm"]) / 102.0
            sc = 0.25 + 1.35 * C.smoothstep(dt * 1.4)
            sm_obj.location = (0.0, -0.006 * dt, 0.065 * dt)
            sm_obj.scale = (sc, sc, sc)
            sm_obj.keyframe_insert(data_path="location", frame=f)
            sm_obj.keyframe_insert(data_path="scale", frame=f)
        smoke_objs.append(sm_obj)

    # Animate `Officer_Vest_Root` locked 100% to `C.officer_recoil_x_at(f)` + Beat 1C chest pitch & Beat 6 gentle turn!
    sample_frames = sorted(
        set(
            [1, 135, 195, 196, 197, 198, 299, 300, 301, 1531, 1595, 1620, 1740, 1755, total_frames]
            + list(range(198, 276, 2))
            + list(range(276, 301, 5))
            + list(range(1531, 1801, 15))
        )
    )
    for f in sample_frames:
        rx = C.officer_recoil_x_at(f)
        recoil_norm = rx / 0.065 if 0.065 > 0.0 else 0.0
        # In vest_root local coords (-Y forward, +X left), negative Rx pitches chest backward in sync with torso!
        pitch_deg = -3.2 * recoil_norm
        yaw_off_deg = 1.8 * recoil_norm
        if f >= C.EV["lab_finale_cut"]:
            # Subtle Beat 6 survivor turn tracking Officer's gentle +torso_rz toward -Y lens
            u_turn = C.smootherstep((f - 1596.0) / 28.0) * (1.0 - 0.5 * C.smootherstep((f - 1755.0) / 45.0))
            yaw_off_deg = 1.2 + 1.8 * u_turn
        vest_root.location = (bx + rx, by, bz)
        vest_root.rotation_euler = (math.radians(pitch_deg), 0.0, math.radians(C.OFFICER_YAW_DEG + yaw_off_deg))
        vest_root.keyframe_insert(data_path="location", frame=f)
        vest_root.keyframe_insert(data_path="rotation_euler", frame=f)

    # ── B. Beat 6 Survivor Cracked Ceramic Plate (`Beat6_Cracked_Plate`) ──
    bm_p6 = bmesh.new()
    # Material slots: 0=sic_ceramic, 1=sic_fracture_core, 2=copper_slug, 3=steel_core
    # 0.25m wide (Y) x 0.30m tall (Z) x 0.018m thick (X) shooters-cut beveled SAPI plate
    _add_sapi_plate_bmesh(
        bm_p6,
        width_y=0.25,
        height_z=0.30,
        thickness_x=0.018,
        corner_cut=0.052,
        bevel=0.0024,
        center=(0.0, 0.0, 0.0),
        mat_idx=0,
        smooth=False,
    )

    # Spiderweb radial crack grooves + concentric annular fracture rings on front (-X = -0.009m) face
    rng_p6 = random.Random(606)
    imp_y, imp_z = 0.006, 0.016
    front_x = -0.0092
    n_rays = 13
    for r_idx in range(n_rays):
        base_ang = math.tau * r_idx / float(n_rays) + rng_p6.uniform(-0.14, 0.14)
        ray_len = rng_p6.uniform(0.065, 0.118)
        pts: list[Vector] = []
        rads: list[float] = []
        steps = 8
        for s in range(steps + 1):
            t = s / float(steps)
            rad_s = 0.009 + ray_len * t
            ang_j = base_ang + rng_p6.uniform(-0.08, 0.08) * t
            py = max(-0.115, min(0.115, imp_y + rad_s * math.cos(ang_j)))
            pz = max(-0.138, min(0.132, imp_z + rad_s * math.sin(ang_j)))
            # Keep inside top shooters-cut bevels
            if abs(py) + max(0.0, pz - 0.088) > 0.125:
                break
            pts.append(Vector((front_x - 0.0005 * (1.0 - 0.4 * t), py, pz)))
            rads.append(0.0017 * (1.0 - 0.58 * t))
        if len(pts) >= 2:
            _add_tube_along_points(bm_p6, pts, radii=rads, sides=5, mat_idx=1, cap_ends=True, smooth=False)

    # 2 concentric jagged spiderweb ring cracks around crater
    for ring_rad in (0.032, 0.062):
        ring_pts: list[Vector] = []
        n_seg = 18
        for s in range(n_seg + 1):
            ang = math.tau * (s % n_seg) / float(n_seg)
            rr = ring_rad * (1.0 + 0.10 * math.sin(ang * 5.0 + ring_rad * 40.0))
            ring_pts.append(Vector((front_x - 0.0004, imp_y + rr * math.cos(ang), imp_z + rr * math.sin(ang))))
        _add_tube_along_points(bm_p6, ring_pts, radii=0.0011, sides=4, mat_idx=1, cap_ends=False, smooth=False)

    # Crushed bright crystalline ceramic impact crater halo
    crater_pts = [
        Vector((front_x - 0.0007, imp_y + 0.015 * math.cos(math.tau * s / 14), imp_z + 0.015 * math.sin(math.tau * s / 14)))
        for s in range(15)
    ]
    _add_tube_along_points(bm_p6, crater_pts, radii=0.0032, sides=5, mat_idx=1, cap_ends=False, smooth=False)

    # Embedded flattened mushroomed copper jacket + shattered steel core lodged dead-center!
    _add_mushroomed_9mm_bmesh(
        bm_p6,
        center=(front_x - 0.0018, imp_y, imp_z),
        copper_mat_idx=2,
        lead_mat_idx=3,
        radius_m=0.0105,
        thickness_m=0.0052,
        seed=616,
    )

    # Orient local strike face +40 deg toward -Y Beat 6 camera while pinning lower-outer rear rim
    # within 1.8 mm of Officer's left hand (`characters.py` l_plate_tgt = (+0.010, -0.058, -0.108))!
    bmesh.ops.transform(
        bm_p6,
        matrix=Matrix.Translation(Vector((-0.048, 0.0, 0.0))) @ Matrix.Rotation(math.radians(40.0), 4, "Z"),
        verts=bm_p6.verts[:],
    )

    beat6_plate = _finalize_bmesh(
        "Beat6_Cracked_Plate",
        bm_p6,
        [mat_sic, mat_frac, accent["copper_slug"], accent["steel_core"]],
        col,
        location=C.OFFICER_PLATE_HOLD_WORLD,
        rotation=(math.radians(6.0), math.radians(-8.0), math.radians(-24.0)),
        parent=root,
        smooth=False,
        shadow=True,
    )
    # Visible strictly during Beat 6 (`f = 1531..1800`) via CONSTANT keyframes!
    _set_visibility_window(beat6_plate, 1531, total_frames, total_frames)

    # Gentle hero reveal tilt toward Beat 6 camera during f=1565..1740
    px0, py0, pz0 = C.OFFICER_PLATE_HOLD_WORLD
    for f in sorted(set([1531, 1560, 1565, 1620, 1680, 1740, 1780, total_frames] + list(range(1565, 1741, 15)))):
        t_rev = C.smoothstep((f - 1565.0) / 55.0)
        sway = math.sin((f - 1565.0) * 0.045) * t_rev
        beat6_plate.location = (px0 - 0.020 * t_rev, py0 - 0.015 * t_rev, pz0 + 0.036 * t_rev + 0.005 * sway)
        beat6_plate.rotation_euler = (
            math.radians(6.0 + 4.0 * sway),
            math.radians(-8.0 + 13.0 * t_rev),
            math.radians(-24.0 + 16.0 * t_rev + 3.0 * sway),
        )
        beat6_plate.keyframe_insert(data_path="location", frame=f)
        beat6_plate.keyframe_insert(data_path="rotation_euler", frame=f)

    return {
        "officer_vest_root": vest_root,
        "officer_carrier_mesh": vest_mesh_obj,
        "officer_impact_crater": crater_obj,
        "officer_impact_smoke": smoke_objs,
        "beat6_cracked_plate": beat6_plate,
    }


def _add_contoured_carrier_panel(
    bm: bmesh.types.BMesh,
    y_outer: float,
    y_inner: float,
    width_x: float,
    height_z: float,
    curve_depth: float,
    facing_sign: float,
    mat_idx: int = 0,
    top_width_x: float | None = None,
    z_center: float = 0.0,
    neck_scoop_z: float = 0.0,
) -> None:
    """
    Build a contoured, ergonomic beveled ballistic vest front or rear panel wrapping around a torso.
    `facing_sign = -1.0` for front panel (outer face toward -Y), `+1.0` for rear panel (+Y).
    """
    hx = width_x * 0.5
    top_hx = (top_width_x * 0.5) if top_width_x is not None else (hx * 0.8333)
    hz = height_z * 0.5
    nx = 10
    nz = 10

    # Smooth upper shooters-cut taper (e.g. 0.36m chest -> 0.30m upper sternum!)
    def _half_width_at_z(tz: float) -> float:
        if tz > 0.64:
            t_top = C.smoothstep((tz - 0.64) / 0.36)
            return hx + (top_hx - hx) * t_top
        return hx

    outer_grid: list[list[bmesh.types.BMVert]] = []
    inner_grid: list[list[bmesh.types.BMVert]] = []

    for j in range(nz + 1):
        tz = j / float(nz)
        z_base = z_center - hz + tz * height_z
        hw = _half_width_at_z(tz)
        row_o: list[bmesh.types.BMVert] = []
        row_i: list[bmesh.types.BMVert] = []
        for i in range(nx + 1):
            tx = (i / float(nx)) * 2.0 - 1.0  # -1..+1
            x = tx * hw
            # Subtle ergonomic neck U-scoop strictly inside central neck cutout (`|x| < 0.056m`) near top edge
            z = z_base
            if neck_scoop_z > 0.0 and tz > 0.78 and abs(x) < 0.056:
                u_n = 1.0 - (abs(x) / 0.056) ** 2
                u_z = C.smoothstep((tz - 0.78) / 0.22)
                z -= neck_scoop_z * u_n * u_z
            # Wrap edges smoothly inward toward torso centerline along full chest width reference `hx`
            tx_curve = x / max(1e-4, hx)
            bend = -facing_sign * curve_depth * (tx_curve * tx_curve)
            row_o.append(bm.verts.new((x, y_outer + bend, z)))
            row_i.append(bm.verts.new((x, y_inner + bend, z)))
        outer_grid.append(row_o)
        inner_grid.append(row_i)

    created_faces: list[bmesh.types.BMFace] = []
    surface_faces: list[bmesh.types.BMFace] = []
    for j in range(nz):
        for i in range(nx):
            f_o = bm.faces.new((outer_grid[j][i], outer_grid[j][i + 1], outer_grid[j + 1][i + 1], outer_grid[j + 1][i]))
            f_i = bm.faces.new((inner_grid[j][i + 1], inner_grid[j][i], inner_grid[j + 1][i], inner_grid[j + 1][i + 1]))
            created_faces.extend([f_o, f_i])
            surface_faces.extend([f_o, f_i])

    # Stitch perimeter side walls cleanly into a watertight manifold ballistic slab
    for i in range(nx):
        created_faces.append(bm.faces.new((outer_grid[0][i + 1], outer_grid[0][i], inner_grid[0][i], inner_grid[0][i + 1])))
        created_faces.append(bm.faces.new((outer_grid[nz][i], outer_grid[nz][i + 1], inner_grid[nz][i + 1], inner_grid[nz][i])))
    for j in range(nz):
        created_faces.append(bm.faces.new((outer_grid[j][0], outer_grid[j + 1][0], inner_grid[j + 1][0], inner_grid[j][0])))
        created_faces.append(bm.faces.new((outer_grid[j + 1][nx], outer_grid[j][nx], inner_grid[j][nx], inner_grid[j + 1][nx])))

    # Crisp tactical chamfer along outer/inner perimeter corners of thick ballistic carrier panels
    thick = abs(y_outer - y_inner)
    if thick >= 0.012:
        perim_v: set[bmesh.types.BMVert] = set()
        for i in range(nx + 1):
            perim_v.update((outer_grid[0][i], outer_grid[nz][i], inner_grid[0][i], inner_grid[nz][i]))
        for j in range(nz + 1):
            perim_v.update((outer_grid[j][0], outer_grid[j][nx], inner_grid[j][0], inner_grid[j][nx]))
        perim_edges = [
            e for e in bm.edges
            if e.verts[0] in perim_v and e.verts[1] in perim_v
            and abs(e.verts[0].co.y - e.verts[1].co.y) < thick * 0.55
        ]
        if perim_edges:
            bev = bmesh.ops.bevel(
                bm,
                geom=perim_edges,
                offset=min(0.0032, thick * 0.22),
                segments=2,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
            created_faces = list(set(created_faces) | set(bev.get("faces", [])))

    surf_set = set(surface_faces)
    for f in created_faces:
        if f.is_valid:
            f.material_index = int(mat_idx)
            f.smooth = f in surf_set


def _add_contoured_cummerbund_wrap(
    bm: bmesh.types.BMesh,
    side: float,
    y_front: float,
    y_back: float,
    x_edge_mid: float,
    x_rib_mid: float,
    thickness: float,
    z_bot: float,
    z_top_end: float,
    z_top_axilla: float,
    mat_idx: int = 0,
) -> None:
    """
    Build a watertight contoured side cummerbund wrap arching cleanly around `+-x_rib_mid` lateral ribs
    and tucking seamlessly into the front (`y_front`) and rear (`y_back`) ballistic panels (ZERO shirt gaps!).
    """
    ny = 12
    nz = 6
    ht = thickness * 0.5
    outer_grid: list[list[bmesh.types.BMVert]] = []
    inner_grid: list[list[bmesh.types.BMVert]] = []

    for j in range(nz + 1):
        tz = j / float(nz)
        row_o: list[bmesh.types.BMVert] = []
        row_i: list[bmesh.types.BMVert] = []
        for i in range(ny + 1):
            ty = i / float(ny)
            y = y_front + (y_back - y_front) * ty
            # Full generous lateral rib arch peaking cleanly outside +-0.205m ribs + knit sweater!
            arch = math.sin(ty * math.pi) ** 0.72
            x_mid = x_edge_mid + (x_rib_mid - x_edge_mid) * arch
            x_out = side * (x_mid + ht)
            x_in = side * (x_mid - ht)
            # Ergonomic low-cut armhole scoop at mid-axilla while staying tall at front/rear junctions
            z_top = z_top_end + (z_top_axilla - z_top_end) * (math.sin(ty * math.pi) ** 1.4)
            z = z_bot + (z_top - z_bot) * tz
            row_o.append(bm.verts.new((x_out, y, z)))
            row_i.append(bm.verts.new((x_in, y, z)))
        outer_grid.append(row_o)
        inner_grid.append(row_i)

    created_faces: list[bmesh.types.BMFace] = []
    surface_faces: list[bmesh.types.BMFace] = []
    for j in range(nz):
        for i in range(ny):
            f_o = bm.faces.new((outer_grid[j][i], outer_grid[j][i + 1], outer_grid[j + 1][i + 1], outer_grid[j + 1][i]))
            f_i = bm.faces.new((inner_grid[j][i + 1], inner_grid[j][i], inner_grid[j + 1][i], inner_grid[j + 1][i + 1]))
            created_faces.extend([f_o, f_i])
            surface_faces.extend([f_o, f_i])

    for i in range(ny):
        created_faces.append(bm.faces.new((outer_grid[0][i + 1], outer_grid[0][i], inner_grid[0][i], inner_grid[0][i + 1])))
        created_faces.append(bm.faces.new((outer_grid[nz][i], outer_grid[nz][i + 1], inner_grid[nz][i + 1], inner_grid[nz][i])))
    for j in range(nz):
        created_faces.append(bm.faces.new((outer_grid[j][0], outer_grid[j + 1][0], inner_grid[j + 1][0], inner_grid[j][0])))
        created_faces.append(bm.faces.new((outer_grid[j + 1][ny], outer_grid[j][ny], inner_grid[j][ny], inner_grid[j + 1][ny])))

    surf_set = set(surface_faces)
    for f in created_faces:
        if f.is_valid:
            f.material_index = int(mat_idx)
            f.smooth = f in surf_set


def _add_contoured_shoulder_pad(
    bm: bmesh.types.BMesh,
    side: float,
    y_front: float,
    y_back: float,
    z_end_bot: float,
    z_apex_bot: float,
    thickness_z: float,
    x_neck_half: float,
    pad_width: float,
    mat_idx: int = 0,
) -> None:
    """
    Build a thick, contoured beveled tactical shoulder pad arching cleanly ABOVE shoulder tops
    (`z_apex_bot .. z_apex_bot + thickness_z`, e.g. `+0.230 .. +0.258m`) with exact `2 * x_neck_half`
    (`0.10m`) neck cutout width and zero width/height axis swap!
    """
    n_seg = 14
    cham_x = min(0.008, pad_width * 0.14)
    cham_z = min(0.0055, thickness_z * 0.24)
    rings: list[list[bmesh.types.BMVert]] = []

    for i in range(n_seg + 1):
        t = i / float(n_seg)
        y = y_front + (y_back - y_front) * t
        arch = math.sin(t * math.pi) ** 0.78
        zb = z_end_bot + (z_apex_bot - z_end_bot) * arch
        zt = zb + thickness_z
        # Maintain exact 0.10m neck cutout at front/back panel junctions + gentle +12mm trapezius clearance at mid-neck!
        x_in = x_neck_half + 0.012 * math.sin(t * math.pi)
        x_out = x_in + pad_width

        # 8-vertex chamfered rectangular pad cross-section in (X, Z) plane
        prof_xz = [
            (x_in + cham_x, zb),
            (x_out - cham_x, zb),
            (x_out, zb + cham_z),
            (x_out, zt - cham_z),
            (x_out - cham_x, zt),
            (x_in + cham_x, zt),
            (x_in, zt - cham_z),
            (x_in, zb + cham_z),
        ]
        if side < 0.0:
            prof_xz = [(-px, pz) for px, pz in reversed(prof_xz)]
        rings.append([bm.verts.new((px, y, pz)) for px, pz in prof_xz])

    n_p = len(rings[0])
    created_faces: list[bmesh.types.BMFace] = []
    for i in range(n_seg):
        r0 = rings[i]
        r1 = rings[i + 1]
        for s in range(n_p):
            sn = (s + 1) % n_p
            created_faces.append(bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])))

    try:
        created_faces.append(bm.faces.new(list(reversed(rings[0]))))
    except ValueError:
        pass
    try:
        created_faces.append(bm.faces.new(rings[-1]))
    except ValueError:
        pass

    for f in created_faces:
        if f.is_valid:
            f.material_index = int(mat_idx)
            f.smooth = True



# ─────────────────────────────────────────────────────────────────────────────
# 2. Stage 2 — Beat 2 Kevlar Macro Cutaway Rig (228 3D Splines + EXACT Boolean)
# ─────────────────────────────────────────────────────────────────────────────

def _build_stage2_kevlar_macro(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 2 (`STAGE_KEVLAR = (20, 0, 1.35)`, `f = 301..600`):
      - Brushed-steel ballistic test frame (low-profile open `-Y` viewing window)
      - Dark `1000D` Cordura outer carrier sliced cleanly open via `studio_physics.add_live_boolean_cutaway` (`EXACT`)
      - `228` real beveled 3D interlocking golden Kevlar splines (ZERO alpha cards!) with `"TrampolineCatch"`
        Shape Key driven by `C.beat2_kevlar_depth_at(f) / 0.058`.
    """
    sx, sy, sz = C.STAGE_KEVLAR
    stage_root = _create_empty("Stage2_KevlarMacro_Root", col, location=(sx, sy, sz), parent=root)

    mat_steel = _get_mat(mats, "brushed_steel", "Fallback_BrushedSteel", (0.62, 0.64, 0.68, 1.0), 0.94, 0.24)
    mat_cordura = _get_mat(mats, "cordura_1000d", "Fallback_Cordura1000D", (0.045, 0.048, 0.055, 1.0), 0.0, 0.80)
    mat_kevlar = _get_mat(mats, "kevlar_gold", "Fallback_KevlarGold", (0.76, 0.56, 0.14, 1.0), 0.15, 0.36)
    mat_polymer = _get_mat(mats, "glock_polymer", "Fallback_Polymer", (0.032, 0.034, 0.038, 1.0), 0.05, 0.42)

    # A. Heavy Brushed-Steel Ballistic Test Frame (open on -Y side so camera has 100% ray-clear view!)
    bm_frame = bmesh.new()
    # Top & bottom horizontal clamping rails spanning Y = -0.135 .. +0.145
    for z_rail in (-0.132, +0.132):
        _add_beveled_box(bm_frame, (0.048, 0.280, 0.022), (0.012, +0.005, z_rail), bevel=0.0022, segs=2, mat_idx=0)
        # Inner dark polymer grip liner
        _add_beveled_box(bm_frame, (0.034, 0.244, 0.008), (0.010, +0.002, z_rail - math.copysign(0.011, z_rail)), bevel=0.001, segs=1, mat_idx=1)
        # 5 stainless hex clamping bolts along each rail
        for b_i in range(5):
            by = -0.10 + b_i * 0.05
            _add_hex_bolt(bm_frame, (-0.013, by, z_rail), axis="X", radius=0.0048, height=0.0045, mat_idx=0)
    # Heavy rear (+Y = +0.136) vertical structural column (completely out of -Y camera sightline!)
    _add_beveled_box(bm_frame, (0.052, 0.024, 0.288), (0.012, +0.136, 0.0), bevel=0.0025, segs=2, mat_idx=0)
    # Compact -Y corner tension gussets (keeps Y = -0.12, Z = -0.095..+0.095 wide open!)
    for z_g in (-0.118, +0.118):
        _add_beveled_box(bm_frame, (0.044, 0.018, 0.032), (0.010, -0.128, z_g), bevel=0.002, segs=2, mat_idx=0)
    # Support stem descending to studio floor
    _add_beveled_box(bm_frame, (0.046, 0.046, 1.24), (0.016, +0.136, -0.75), bevel=0.003, segs=2, mat_idx=0)

    frame_obj = _finalize_bmesh(
        "Stage2_Steel_TestFrame",
        bm_frame,
        [mat_steel, mat_polymer],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )

    # B. Outer Dark `1000D` Cordura Carrier Sliced Cleanly via `studio_physics.add_live_boolean_cutaway` (`EXACT`)
    bm_car = bmesh.new()
    # Thick outer ballistic sleeve framing the 3-ply Kevlar interior (X = -0.008 .. +0.026)
    _add_beveled_box(bm_car, (0.034, 0.244, 0.244), (0.009, 0.0, 0.0), bevel=0.0025, segs=2, mat_idx=0)
    carrier_obj = _finalize_bmesh(
        "Stage2_Cordura_Carrier_Cutaway",
        bm_car,
        [mat_cordura, mat_kevlar],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )

    # Cutter volume carving a sweeping front-and-camera-side (`-X, -Y`) window revealing the golden spiderweb!
    bm_cut = bmesh.new()
    # Main central viewing cutout (leaves crisp 22mm Cordura border at top, bottom & +Y rear!)
    _add_beveled_box(bm_cut, (0.095, 0.220, 0.200), (0.008, -0.025, 0.0), bevel=0.006, segs=2, mat_idx=0)
    cutter_obj = _finalize_bmesh(
        "Stage2_Cordura_BooleanCutter",
        bm_cut,
        [mat_kevlar],
        col,
        parent=stage_root,
        smooth=False,
        shadow=False,
    )
    studio_physics.add_live_boolean_cutaway(
        carrier_obj,
        cutter_obj,
        inner_cap_material=mat_kevlar,
        bevel_cut_m=0.0012,
    )

    # C. 228 Real Beveled 3D Golden Kevlar Splines (`3 plies x (38 warp + 38 weft) = 228 tubes`)
    kevlar_obj, strand_count = _create_3d_woven_kevlar_panel(
        name="Stage2_Kevlar_3D_Weave_228",
        col=col,
        mat_kevlar=mat_kevlar,
        center_world=(0.0, 0.0, 0.0),
        width_y=0.22,
        height_z=0.22,
        n_plies=3,
        n_warp_per_ply=38,
        n_weft_per_ply=38,
        strand_radius=0.0014,
        ply_spacing_x=0.0068,
        longitudinal_segs=18,
        parent=stage_root,
    )

    # Shape Key `"TrampolineCatch"`: realistic Gaussian trampoline cone (+0.058m in +X) + radial yarn tension pull!
    kevlar_obj.shape_key_add(name="Basis", from_mix=False)
    sk_catch = kevlar_obj.shape_key_add(name="TrampolineCatch", from_mix=False)
    sk_catch.slider_min = 0.0
    sk_catch.slider_max = 1.4

    max_depth = 0.058
    r_cone = 0.085
    mesh_k = kevlar_obj.data
    for idx, v in enumerate(mesh_k.vertices):
        p = v.co.copy()
        r = math.hypot(p.y, p.z)
        if r < r_cone:
            # Smooth Gaussian trampoline cone clamped cleanly to 0 at r = 0.085m
            env = math.exp(-((r / 0.044) ** 2)) * (1.0 - C.smoothstep(r / r_cone))
            # Slightly deeper catch on front ply (x ≈ 0) compressing softly against back ply (x ≈ 0.014)
            ply_t = C.clamp(p.x / 0.018, 0.0, 1.0)
            depth_here = max_depth * (1.0 - 0.14 * ply_t) * env
            p.x += depth_here
            # Radial tension pull drawing stretched warp & weft threads slightly inward toward impact center
            if r > 1e-5:
                pull = 0.0105 * env * math.sin(math.pi * C.clamp(r / r_cone))
                p.y -= (p.y / r) * pull
                p.z -= (p.z / r) * pull
        sk_catch.data[idx].co = p

    # Drive `"TrampolineCatch"` in 100% physical lockstep with `C.beat2_kevlar_depth_at(f) / 0.058`!
    b2_frames = sorted(
        set(
            [1, 301, 344, 345, 465, 600]
            + list(range(345, 475, 3))
            + list(range(475, 601, 5))
        )
    )
    for f in b2_frames:
        sk_catch.value = C.beat2_kevlar_depth_at(f) / max_depth
        sk_catch.keyframe_insert(data_path="value", frame=f)

    return {
        "stage2_root": stage_root,
        "stage2_frame": frame_obj,
        "stage2_cordura_cutaway": carrier_obj,
        "stage2_kevlar_weave": kevlar_obj,
        "stage2_kevlar_strand_count": strand_count,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 3. Stage 3 — Beat 3 Clinical Anatomical Ribcage + 44mm BFD Cutaway
# ─────────────────────────────────────────────────────────────────────────────

def _build_stage3_clinical_bfd(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    accent: dict[str, bpy.types.Material],
    bold_font: bpy.types.VectorFont | None,
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 3 (`STAGE_CLINICAL = (40, 0, 1.35)`, `f = 601..900`):
      - Translucent anatomical torso cutaway shell (`clinical_skin_xray`), open on front/-Y for high-key OR view
      - 6 pairs of sculpted anatomical ribs + contoured sternum + thoracic spine (`clinical_bone`) with `"RibBFD_Flex"`
      - Backlit glossy pulsing organic heart (`clinical_heart`) at `(40.085, +0.02, 1.33)` (72 bpm + f=755 recoil!)
      - Flexible inner Kevlar trauma wall (`"BFD_44mm"` pushing exact `44 mm` into sternum/ribs!)
      - Hairline glowing fracture crease on Rib #4 (`f = 750..900`)
      - Surface-conforming `TexWave` shockwave cone (`mats["bfd_shockwave_ring"]` + `mats["bfd_wave_phase_node"]`)
      - Razor-minimal bare white `|<- 44 mm ->|` caliper spanning exact `X = 40.000..40.044` (ZERO dark box!).
    """
    sx, sy, sz = C.STAGE_CLINICAL
    stage_root = _create_empty("Stage3_ClinicalBFD_Root", col, location=(sx, sy, sz), parent=root)

    mat_xray = _get_mat(mats, "clinical_skin_xray", "Fallback_ClinicalXRay", (0.72, 0.85, 0.96, 1.0), 0.0, 0.25)
    mat_bone = _get_mat(mats, "clinical_bone", "Fallback_ClinicalBone", (0.58, 0.55, 0.50, 1.0), 0.0, 0.52)
    mat_heart = _get_mat(mats, "clinical_heart", "Fallback_ClinicalHeart", (0.48, 0.09, 0.11, 1.0), 0.0, 0.24, coat=0.78)
    mat_kevlar = _get_mat(mats, "kevlar_gold", "Fallback_KevlarGold", (0.76, 0.56, 0.14, 1.0), 0.15, 0.36)
    mat_cordura = _get_mat(mats, "cordura_1000d", "Fallback_Cordura1000D", (0.045, 0.048, 0.055, 1.0), 0.0, 0.80)
    mat_shock = _get_mat(
        mats,
        "bfd_shockwave_ring",
        "Fallback_BFDShockwave",
        (0.95, 0.24, 0.12, 1.0),
        0.0,
        0.2,
        emission_color=(1.0, 0.28, 0.14, 1.0),
        emission_strength=3.2,
    )
    mat_caliper = _get_mat(
        mats,
        "caliper_white",
        "Fallback_CaliperWhite",
        (0.98, 0.99, 1.0, 1.0),
        0.0,
        0.15,
        emission_color=(1.0, 1.0, 1.0, 1.0),
        emission_strength=1.85,
    )
    phase_node = mats.get("bfd_wave_phase_node")

    # A. Translucent Clinical Anatomical Torso Shell (cut cleanly open on -X chest & -Y camera side!)
    bm_torso = bmesh.new()
    nz_t = 16
    na_t = 20
    t_grid: list[list[bmesh.types.BMVert]] = []
    # Sweep rear & +Y lateral half-shell from angle -28 deg (+X/-Y posterior) around +X/+Y to +142 deg
    ang_start = math.radians(-35.0)
    ang_end = math.radians(+135.0)
    for j in range(nz_t + 1):
        tz = j / float(nz_t)
        z_local = -0.22 + tz * 0.44  # World Z = 1.13 .. 1.57
        # Natural human thoracic taper (wider at chest/shoulders, tapered at waist)
        scale_y = 0.165 + 0.025 * math.sin(tz * math.pi * 0.85)
        scale_x = 0.120 + 0.012 * math.sin(tz * math.pi)
        row: list[bmesh.types.BMVert] = []
        for i in range(na_t + 1):
            ta = i / float(na_t)
            ang = ang_start + ta * (ang_end - ang_start)
            px = 0.095 + scale_x * math.cos(ang)
            py = scale_y * math.sin(ang)
            row.append(bm_torso.verts.new((px, py, z_local)))
        t_grid.append(row)
    for j in range(nz_t):
        for i in range(na_t):
            f = bm_torso.faces.new((t_grid[j][i], t_grid[j][i + 1], t_grid[j + 1][i + 1], t_grid[j + 1][i]))
            f.material_index = 0
            f.smooth = True

    torso_obj = _finalize_bmesh(
        "Stage3_Clinical_Torso_XRayShell",
        bm_torso,
        [mat_xray],
        col,
        parent=stage_root,
        smooth=True,
        shadow=False,
    )

    # B. Sculpted Anatomical Ribcage (6 Pairs of Curved Ribs + Contoured Sternum + Thoracic Spine)
    bm_bone = bmesh.new()
    # 1. Contoured Sternum (Manubrium + Body + Xiphoid Process along X = 0.032..0.042, Z = -0.095..+0.120)
    sternum_profile = [
        # (z_local, half_width_y, half_thick_x, x_center)
        (+0.118, 0.025, 0.0065, 0.036),  # Manubrium top
        (+0.088, 0.020, 0.0060, 0.033),  # Sternal angle (Louis)
        (+0.045, 0.017, 0.0055, 0.031),  # Body upper (Ribs #2-#3)
        (+0.000, 0.018, 0.0055, 0.031),  # Body mid (Rib #4 — primary BFD impact zone!)
        (-0.048, 0.016, 0.0050, 0.033),  # Body lower (Rib #5)
        (-0.082, 0.010, 0.0042, 0.036),  # Xiphoid neck
        (-0.102, 0.004, 0.0030, 0.039),  # Xiphoid tip
    ]
    st_rings: list[list[bmesh.types.BMVert]] = []
    st_sides = 10
    for zl, hwy, htx, xc in sternum_profile:
        ring = []
        for s in range(st_sides):
            ang = math.tau * s / float(st_sides)
            ring.append(bm_bone.verts.new((xc + htx * math.cos(ang), hwy * math.sin(ang), zl)))
        st_rings.append(ring)
    for k in range(len(st_rings) - 1):
        for s in range(st_sides):
            sn = (s + 1) % st_sides
            f = bm_bone.faces.new((st_rings[k][s], st_rings[k][sn], st_rings[k + 1][sn], st_rings[k + 1][s]))
            f.material_index = 0
            f.smooth = True
    try:
        bm_bone.faces.new(list(reversed(st_rings[0]))).smooth = True
        bm_bone.faces.new(st_rings[-1]).smooth = True
    except ValueError:
        pass

    # 2. 6 Thoracic Vertebrae (Spine column along X = +0.155, Y = 0.0, Z = -0.11..+0.13)
    for v_i in range(6):
        vz = +0.115 - v_i * 0.042
        # Vertebral body (short smooth oval drum)
        v_pts = [Vector((0.155, 0.0, vz - 0.013)), Vector((0.155, 0.0, vz + 0.013))]
        _add_tube_along_points(bm_bone, v_pts, radii=[(0.014, 0.017), (0.014, 0.017)], sides=10, mat_idx=0, cap_ends=True, smooth=True)
        # Posterior spinous process sloping slightly down toward +X
        sp_pts = [Vector((0.165, 0.0, vz + 0.003)), Vector((0.186, 0.0, vz - 0.012))]
        _add_tube_along_points(bm_bone, sp_pts, radii=[(0.0045, 0.0055), (0.0028, 0.0038)], sides=6, mat_idx=0, cap_ends=True, smooth=True)
        # Left & right transverse processes
        for side in (-1.0, 1.0):
            tp_pts = [Vector((0.162, side * 0.010, vz)), Vector((0.168, side * 0.028, vz + 0.002))]
            _add_tube_along_points(bm_bone, tp_pts, radii=[0.0045, 0.0035], sides=6, mat_idx=0, cap_ends=True, smooth=True)

    # 3. 6 Pairs of Sculpted Curved Anatomical Ribs (Ribs #1 .. #6, organic elliptical flat bone tubes!)
    rib_specs = [
        # (z_post, z_ant, max_y_radius, x_front, x_back)
        (+0.125, +0.105, 0.105, 0.036, 0.155),  # Rib 1 (narrower upper arch)
        (+0.088, +0.068, 0.124, 0.032, 0.156),  # Rib 2
        (+0.050, +0.028, 0.136, 0.030, 0.157),  # Rib 3 (upper BFD impact zone!)
        (+0.010, -0.012, 0.140, 0.030, 0.158),  # Rib 4 (primary BFD crack rib!)
        (-0.030, -0.052, 0.138, 0.032, 0.157),  # Rib 5
        (-0.070, -0.090, 0.130, 0.036, 0.155),  # Rib 6 (subcostal arch)
    ]
    rib4_crack_anchor: list[Vector] = []
    for r_num, (z_post, z_ant, max_y, x_fr, x_bk) in enumerate(rib_specs, start=1):
        cx_rib = 0.5 * (x_fr + x_bk)
        rx_rib = 0.5 * (x_bk - x_fr)
        for side in (-1.0, 1.0):
            pts: list[Vector] = []
            radii: list[tuple[float, float]] = []
            n_rib_seg = 18
            for s in range(n_rib_seg + 1):
                t = s / float(n_rib_seg)
                # Sweep smoothly from posterior spine (theta=0) around lateral flank (theta=pi/2) to sternum (theta=pi)
                theta = t * math.pi * 0.94 + 0.06
                px = cx_rib + rx_rib * math.cos(theta)
                # Slightly wider anatomical bell outward laterally, tucking cleanly into sternum at t=1
                py = side * (0.014 + (max_y - 0.014) * (math.sin(theta) ** 0.82))
                # Authentic anatomical downward anterior slope with slight mid-flank dip
                pz = z_post + (z_ant - z_post) * t - 0.010 * math.sin(t * math.pi)
                pts.append(Vector((px, py, pz)))
                # Elliptical cross-section: tall & flat vertically (height ~10mm, thickness ~4.8mm)
                taper = 0.85 + 0.25 * math.sin(t * math.pi)
                radii.append((0.0028 * taper, 0.0056 * taper))
            _add_tube_along_points(
                bm_bone,
                pts,
                radii=radii,
                sides=8,
                mat_idx=0,
                cap_ends=True,
                smooth=True,
                up_hint=Vector((0.0, 0.0, 1.0)),
            )
            if r_num == 4 and side < 0.0:
                # Save anterior-lateral -Y camera-facing rib #4 anchor points for glowing hairline fracture!
                rib4_crack_anchor = pts[11:16]

    ribcage_obj = _finalize_bmesh(
        "Stage3_Anatomical_Ribcage_Sternum",
        bm_bone,
        [mat_bone],
        col,
        parent=stage_root,
        smooth=True,
        shadow=True,
    )

    # Shape Key `"RibBFD_Flex"`: flexes anterior sternum + Ribs #2-#5 inward (+X up to 22mm) at peak 44mm BFD!
    ribcage_obj.shape_key_add(name="Basis", from_mix=False)
    sk_rib = ribcage_obj.shape_key_add(name="RibBFD_Flex", from_mix=False)
    for idx, v in enumerate(ribcage_obj.data.vertices):
        p = v.co.copy()
        # Only anterior half of ribcage flexes inward; thoracic spine stays 100% anchored!
        if p.x < 0.115:
            r_imp = math.hypot(p.y * 0.85, p.z - 0.00)
            x_w = C.smoothstep((0.115 - p.x) / 0.085)
            flex = 0.022 * math.exp(-((r_imp / 0.072) ** 2)) * x_w
            p.x += flex
            # Subtle lateral outward splay of mid-ribs as chest compresses front-to-back!
            if abs(p.y) > 0.020:
                p.y += math.copysign(0.0045 * flex / 0.022, p.y)
        sk_rib.data[idx].co = p

    # C. Hairline Glowing Fracture Crease on Rib #4 (visible f=750..900, synced to rib flex!)
    bm_crack = bmesh.new()
    if len(rib4_crack_anchor) >= 3:
        c_mid = rib4_crack_anchor[2]
    else:
        c_mid = Vector((0.042, -0.056, -0.015))
    # Main jagged diagonal hairline crack + 2 micro-branches across the outer cortex of Rib #4
    crack_paths = [
        [
            c_mid + Vector((-0.0038, -0.004, +0.0085)),
            c_mid + Vector((-0.0042, -0.001, +0.0035)),
            c_mid + Vector((-0.0045, +0.002, -0.0015)),
            c_mid + Vector((-0.0040, +0.000, -0.0075)),
        ],
        [
            c_mid + Vector((-0.0042, -0.001, +0.0035)),
            c_mid + Vector((-0.0034, -0.010, +0.0055)),
            c_mid + Vector((-0.0028, -0.016, +0.0030)),
        ],
        [
            c_mid + Vector((-0.0045, +0.002, -0.0015)),
            c_mid + Vector((-0.0036, +0.011, -0.0040)),
        ],
    ]
    for path in crack_paths:
        _add_tube_along_points(bm_crack, path, radii=0.0011, sides=5, mat_idx=0, cap_ends=True, smooth=True)
    rib_crack_obj = _finalize_bmesh(
        "Stage3_Rib4_HairlineFracture",
        bm_crack,
        [accent["rib_crack_glow"]],
        col,
        parent=stage_root,
        smooth=True,
        shadow=False,
    )
    # Match Rib #4 flex displacement so the crack stays glued to the cortex!
    rib_crack_obj.shape_key_add(name="Basis", from_mix=False)
    sk_crack = rib_crack_obj.shape_key_add(name="RibBFD_Flex", from_mix=False)
    for idx, v in enumerate(rib_crack_obj.data.vertices):
        p = v.co.copy()
        r_imp = math.hypot(p.y * 0.85, p.z)
        x_w = C.smoothstep((0.115 - p.x) / 0.085)
        flex = 0.022 * math.exp(-((r_imp / 0.072) ** 2)) * x_w
        p.x += flex
        if abs(p.y) > 0.020:
            p.y += math.copysign(0.0045 * flex / 0.022, p.y)
        sk_crack.data[idx].co = p
    _set_visibility_window(rib_crack_obj, 750, 900, total_frames)

    # D. Backlit Glossy Pulsing Organic Heart at World (40.085, +0.02, 1.33) -> local (0.085, +0.02, -0.02)
    bm_heart = bmesh.new()
    # Sculpted organic dual-ventricle myocardial body (tilted apex down-forward-left)
    res_h = bmesh.ops.create_icosphere(bm_heart, subdivisions=3, radius=0.042)
    for v in res_h["verts"]:
        co = v.co
        # Elongate vertically & taper into anatomical cardiac apex pointing (-X, +Y, -Z)
        z_n = co.z / 0.042
        taper = 1.0 - 0.36 * max(0.0, -z_n)
        co.x *= 0.88 * taper
        co.y *= 0.96 * taper
        co.z *= 1.28
        # Slight anterior interventricular sulcus & anatomical tilt
        sulcus = 0.0032 * math.exp(-(((co.y - 0.006) / 0.012) ** 2)) * (1.0 if co.x < 0 else 0.3)
        co.x += sulcus
        if co.z < 0.0:
            co.x -= 0.012 * (-co.z / 0.054)
            co.y += 0.014 * (-co.z / 0.054)
    for f in bm_heart.faces:
        f.material_index = 0
        f.smooth = True

    # Right & left atrial domes
    for ax, ay, az, ar in ((+0.010, -0.022, +0.036, 0.022), (+0.014, +0.022, +0.034, 0.020)):
        r_a = bmesh.ops.create_icosphere(bm_heart, subdivisions=2, radius=ar, matrix=Matrix.Translation((ax, ay, az)))
        vset = set(r_a["verts"])
        for f in bm_heart.faces:
            if all(vv in vset for vv in f.verts):
                f.material_index = 0
                f.smooth = True

    # Curving Aortic Arch rising superiorly and sweeping posteriorly toward thoracic spine
    aorta_pts = [
        Vector((-0.002, +0.002, +0.034)),
        Vector((-0.006, -0.004, +0.062)),
        Vector((+0.006, +0.008, +0.080)),
        Vector((+0.026, +0.016, +0.072)),
        Vector((+0.036, +0.014, +0.042)),
        Vector((+0.038, +0.010, -0.025)),
    ]
    _add_tube_along_points(bm_heart, aorta_pts, radii=[0.0115, 0.0110, 0.0105, 0.0098, 0.0092, 0.0088], sides=10, mat_idx=0, cap_ends=True, smooth=True)
    # 3 Superior arch vessel stubs (brachiocephalic, left common carotid, left subclavian)
    for bx, by, bz in ((-0.001, -0.002, +0.074), (+0.007, +0.006, +0.079), (+0.017, +0.012, +0.076)):
        _add_tube_along_points(
            bm_heart,
            [Vector((bx, by, bz)), Vector((bx - 0.002, by, bz + 0.022))],
            radii=[0.0042, 0.0036],
            sides=7,
            mat_idx=0,
            cap_ends=True,
            smooth=True,
        )
    # Pulmonary Trunk + Superior Vena Cava
    _add_tube_along_points(
        bm_heart,
        [Vector((-0.016, +0.006, +0.028)), Vector((-0.012, +0.018, +0.056)), Vector((+0.004, +0.036, +0.058))],
        radii=[0.0095, 0.0090, 0.0082],
        sides=8,
        mat_idx=0,
        cap_ends=True,
        smooth=True,
    )
    _add_tube_along_points(
        bm_heart,
        [Vector((+0.012, -0.024, +0.038)), Vector((+0.014, -0.026, +0.082))],
        radii=[0.0088, 0.0085],
        sides=8,
        mat_idx=0,
        cap_ends=True,
        smooth=True,
    )

    heart_obj = _finalize_bmesh(
        "Stage3_Clinical_PulsingHeart",
        bm_heart,
        [mat_heart],
        col,
        location=(0.085, +0.020, -0.020),  # World = (40.085, +0.02, 1.33)
        parent=stage_root,
        smooth=True,
        shadow=True,
    )

    # Animate 72 bpm (`1.2 Hz`, 50-frame cardiac cycle) organic lub-dub pulse + sharp f=755 trauma recoil jolt!
    h_base = Vector((0.085, +0.020, -0.020))
    for f in range(601, 901, 3):
        cyc = ((f - 601) % 50) / 50.0
        # Double-peak systole lub-dub pulse
        lub = math.exp(-(((cyc - 0.14) / 0.075) ** 2))
        dub = 0.55 * math.exp(-(((cyc - 0.34) / 0.085) ** 2))
        pulse = 1.0 + 0.055 * (lub + dub)

        # Sharp compressive blunt-trauma shock jolt peaking at f=755 (`rib_crack_peak`)
        jolt = math.exp(-(((f - C.EV["rib_crack_peak"]) / 11.0) ** 2)) if f >= C.EV["bfd_slam_start"] else 0.0
        sx_h = pulse * (1.0 - 0.14 * jolt)
        sy_h = pulse * (1.0 + 0.08 * jolt)
        sz_h = pulse * (1.0 + 0.06 * jolt)
        heart_obj.scale = (sx_h, sy_h, sz_h)
        heart_obj.location = (h_base.x + 0.011 * jolt, h_base.y, h_base.z - 0.004 * jolt)
        heart_obj.keyframe_insert(data_path="scale", frame=f)
        heart_obj.keyframe_insert(data_path="location", frame=f)

    # E. Flexible Inner Kevlar Trauma Wall (`X = 40.000`, `"BFD_44mm"` pushing EXACT +0.044m into sternum/ribs!)
    # Clean architectural cross-section sliced at Y = -0.006m so `-Y` clinical OR camera has a razor-clear
    # unobstructed view of the 44mm crater driving straight into the sternum, cracking rib #4, and pulsing heart!
    bm_wall = bmesh.new()
    # Material slots: 0=kevlar_gold (inner trauma face), 1=cordura_1000d (outer vest face)
    ny_w = 18
    nz_w = 24
    y_min_w, y_max_w = -0.006, +0.120
    z_min_w, z_max_w = -0.125, +0.125
    w_thick = 0.011  # Laminated outer (-0.011) to inner face (0.000 -> World X = 40.000!)
    in_grid: list[list[bmesh.types.BMVert]] = []
    out_grid: list[list[bmesh.types.BMVert]] = []
    for j in range(nz_w + 1):
        tz = j / float(nz_w)
        zl = z_min_w + tz * (z_max_w - z_min_w)
        row_in: list[bmesh.types.BMVert] = []
        row_out: list[bmesh.types.BMVert] = []
        for i in range(ny_w + 1):
            ty = i / float(ny_w)
            yl = y_min_w + ty * (y_max_w - y_min_w)
            # Gentle vest wrap curving slightly +X toward +Y flank
            wrap_x = 0.022 * ((max(0.0, yl) / y_max_w) ** 2.2)
            row_in.append(bm_wall.verts.new((wrap_x, yl, zl)))
            row_out.append(bm_wall.verts.new((wrap_x - w_thick, yl, zl)))
        in_grid.append(row_in)
        out_grid.append(row_out)

    for j in range(nz_w):
        for i in range(ny_w):
            fi = bm_wall.faces.new((in_grid[j][i], in_grid[j][i + 1], in_grid[j + 1][i + 1], in_grid[j + 1][i]))
            fi.material_index = 0
            fi.smooth = True
            fo = bm_wall.faces.new((out_grid[j][i + 1], out_grid[j][i], out_grid[j + 1][i], out_grid[j + 1][i + 1]))
            fo.material_index = 1
            fo.smooth = True
    # Stitch laminated cross-section perimeter walls (gives crisp solid 11mm cut edge on Y = -0.006!)
    for j in range(nz_w):
        f_cut = bm_wall.faces.new((out_grid[j][0], in_grid[j][0], in_grid[j + 1][0], out_grid[j + 1][0]))
        f_cut.material_index = 0
        f_cut.smooth = False
        f_far = bm_wall.faces.new((in_grid[j][ny_w], out_grid[j][ny_w], out_grid[j + 1][ny_w], in_grid[j + 1][ny_w]))
        f_far.material_index = 1
        f_far.smooth = False
    for i in range(ny_w):
        f_bot = bm_wall.faces.new((in_grid[0][i], out_grid[0][i], out_grid[0][i + 1], in_grid[0][i + 1]))
        f_bot.material_index = 1
        f_top = bm_wall.faces.new((out_grid[nz_w][i], in_grid[nz_w][i], in_grid[nz_w][i + 1], out_grid[nz_w][i + 1]))
        f_top.material_index = 1

    trauma_wall = _finalize_bmesh(
        "Stage3_InnerKevlar_TraumaWall",
        bm_wall,
        [mat_kevlar, mat_cordura],
        col,
        parent=stage_root,
        smooth=True,
        shadow=True,
    )

    # Shape Key `"BFD_44mm"`: exact 0.044 m (44 mm) inward backface crater dome at (Y=0, Z=0)!
    trauma_wall.shape_key_add(name="Basis", from_mix=False)
    sk_bfd = trauma_wall.shape_key_add(name="BFD_44mm", from_mix=False)
    sk_bfd.slider_min = 0.0
    sk_bfd.slider_max = 1.2
    for idx, v in enumerate(trauma_wall.data.vertices):
        p = v.co.copy()
        r = math.hypot(p.y, p.z)
        if r < 0.088:
            cone = math.exp(-((r / 0.040) ** 2)) * (1.0 - C.smoothstep(r / 0.088))
            p.x += 0.044 * cone
        sk_bfd.data[idx].co = p

    # Embedded flattened 9mm slug riding inside the front pocket of the 44mm BFD crater!
    bm_b3_slug = bmesh.new()
    _add_mushroomed_9mm_bmesh(
        bm_b3_slug,
        center=(0.0, 0.0, 0.0),
        copper_mat_idx=0,
        lead_mat_idx=1,
        radius_m=0.0088,
        thickness_m=0.0052,
        seed=303,
    )
    b3_slug = _finalize_bmesh(
        "Stage3_Stopped9mm_InCrater",
        bm_b3_slug,
        [accent["copper_slug"], accent["lead_core"]],
        col,
        location=(-0.011, 0.004, 0.0),
        parent=stage_root,
        smooth=True,
        shadow=False,
    )

    # F. Surface-Conforming Dual-Layer `TexWave` Shockwave Shell Wrapping Cleanly Across Front of Sternum & Ribs #2-#5!
    # Anchored at local (0.025, -0.005, -0.004) -> wraps 4..9mm IN FRONT OF flexed sternum & ribs #2-#5 at f=755,
    # keeping local `LENGTH(TexCoord.Object)` inside 0.002..0.115m (< shader r_front=0.143m at f=755!) for bold rings!
    bm_cone = bmesh.new()
    c_rings_sw = 14
    c_segs_sw = 32
    for x_layer_off in (0.0, 0.0028):
        sw_verts: list[list[bmesh.types.BMVert]] = []
        for ri in range(c_rings_sw + 1):
            t = ri / float(c_rings_sw)
            r_frac = 0.02 + 0.98 * (t ** 0.92)
            ring = []
            for si in range(c_segs_sw):
                ang = math.tau * si / float(c_segs_sw)
                ca = math.cos(ang)
                sa = math.sin(ang)
                # Sweep generously across camera-facing -Y rib arches (`0.112m`) & medial +Y sternum (`0.072m`)
                y_span = 0.112 if ca < 0.0 else 0.072
                yl = r_frac * y_span * ca
                zl = r_frac * 0.088 * sa
                # Hug anterior ribcage contour cleanly in front of outer bone cortex across sternum + Ribs #2-#5
                xl = x_layer_off + 0.022 * ((abs(yl) / 0.112) ** 2.2) + 0.003 * ((abs(zl) / 0.088) ** 2.0)
                ring.append(bm_cone.verts.new((xl, yl, zl)))
            sw_verts.append(ring)
        for ri in range(c_rings_sw):
            for si in range(c_segs_sw):
                sn = (si + 1) % c_segs_sw
                f = bm_cone.faces.new((sw_verts[ri][si], sw_verts[ri][sn], sw_verts[ri + 1][sn], sw_verts[ri + 1][si]))
                f.material_index = 0
                f.smooth = True
        try:
            f_cap = bm_cone.faces.new(sw_verts[0])
            f_cap.material_index = 0
            f_cap.smooth = True
        except ValueError:
            pass

    # Strictly orient EVERY shockwave face normal outward toward -X/-Y Beat 3 camera (`Backfacing == 0.0`!)
    bm_cone.normal_update()
    for f in bm_cone.faces:
        if f.normal.x > 0.0:
            f.normal_flip()

    shockwave_obj = _finalize_bmesh(
        "Stage3_BFD_ShockwaveCone",
        bm_cone,
        [mat_shock],
        col,
        location=(0.025, -0.005, -0.004),  # World = (40.025, -0.005, 1.346), cleanly in front of sternum & ribs #2-#5!
        parent=stage_root,
        smooth=True,
        shadow=False,
        recalc_normals=False,
    )
    _set_visibility_window(shockwave_obj, C.EV["bfd_slam_start"], 900, total_frames)

    # Drive `"BFD_44mm"`, `"RibBFD_Flex"`, slug pocket, shockwave scale & `bfd_wave_phase_node`!
    b3_frames = sorted(
        set(
            [1, 601, 694, 695, 750, 755, 900]
            + list(range(695, 780, 3))
            + list(range(780, 901, 6))
        )
    )
    for f in b3_frames:
        bfd_mm = C.beat3_bfd_mm_at(f)
        bfd_norm = bfd_mm / 44.0
        sk_bfd.value = bfd_norm
        sk_bfd.keyframe_insert(data_path="value", frame=f)

        sk_rib.value = bfd_norm
        sk_rib.keyframe_insert(data_path="value", frame=f)

        sk_crack.value = bfd_norm
        sk_crack.keyframe_insert(data_path="value", frame=f)

        b3_slug.location = (-0.011 + bfd_mm * 0.001, 0.004, 0.0)
        b3_slug.keyframe_insert(data_path="location", frame=f)

        ph = C.beat3_shockwave_phase_at(f)
        # Reaches generous 1.31x span at f=755 (ph=0.46) wrapping cleanly across sternum & Ribs #2-#5!
        sw_sc = 0.48 + 0.88 * C.smoothstep(ph * 1.85)
        shockwave_obj.scale = (sw_sc, sw_sc, sw_sc)
        shockwave_obj.keyframe_insert(data_path="scale", frame=f)
        _keyframe_shader_phase(phase_node, f, ph)

    # G. Razor-Minimal Bare White Caliper (`|<- 44 mm ->|`, ZERO dark box plaque, ZERO sternum/rib intersection!)
    # Exact span: X = 40.000 to X = 40.044 cleanly ABOVE sternum Manubrium (z<=+0.118) & Rib #1 (z<=+0.109)
    # at local (0.0, -0.036, +0.128) => World Z = 1.478m (`+11mm` bone clearance in both Y and Z!)
    caliper_root = _create_empty("Stage3_Caliper_44mm_Root", col, location=(0.0, -0.036, +0.128), parent=stage_root)
    bm_cal = bmesh.new()
    cal_r = 0.0012  # Crisp 2.4 mm diameter bold surgical-white caliper lines
    # Left witness tick at local x = 0.000 (World 40.000, open clinical air above Kevlar cut edge)
    _add_tube_along_points(bm_cal, [Vector((0.000, 0.0, -0.014)), Vector((0.000, 0.0, +0.008))], radii=cal_r, sides=6, mat_idx=0)
    # Right witness tick at local x = 0.044 (World 40.044, z_bot = +0.120 cleanly ABOVE Manubrium +0.118 & Rib #1!)
    _add_tube_along_points(bm_cal, [Vector((0.044, 0.0, -0.008)), Vector((0.044, 0.0, +0.008))], radii=cal_r, sides=6, mat_idx=0)
    # Horizontal measurement bar spanning exact 0.000 -> 0.044
    _add_tube_along_points(bm_cal, [Vector((0.000, 0.0, +0.002)), Vector((0.044, 0.0, +0.002))], radii=cal_r, sides=6, mat_idx=0)
    # Crisp minimal left & right arrowheads (`<-` and `->`)
    _add_tube_along_points(
        bm_cal,
        [Vector((0.007, 0.0, +0.008)), Vector((0.000, 0.0, +0.002)), Vector((0.007, 0.0, -0.004))],
        radii=cal_r,
        sides=6,
        mat_idx=0,
    )
    _add_tube_along_points(
        bm_cal,
        [Vector((0.037, 0.0, +0.008)), Vector((0.044, 0.0, +0.002)), Vector((0.037, 0.0, -0.004))],
        radii=cal_r,
        sides=6,
        mat_idx=0,
    )

    caliper_lines = _finalize_bmesh(
        "Stage3_Caliper_44mm_Lines",
        bm_cal,
        [mat_caliper],
        col,
        parent=caliper_root,
        smooth=True,
        shadow=False,
    )
    _set_visibility_window(caliper_lines, C.EV["bfd_slam_start"], 900, total_frames)

    # Bare white extruded `"44 mm"` font curve directly above the caliper (NO dark box plaque, ZERO sternum overlap!)
    cal_font_curve = bpy.data.curves.new("Stage3_Caliper_44mm_Text_Curve", type="FONT")
    cal_font_curve.body = "44 mm"
    if bold_font is not None:
        cal_font_curve.font = bold_font
    cal_font_curve.size = 0.021
    cal_font_curve.space_character = 1.04
    cal_font_curve.align_x = "CENTER"
    cal_font_curve.align_y = "BOTTOM"
    cal_font_curve.extrude = 0.0012
    cal_font_curve.bevel_depth = 0.00028
    cal_font_curve.bevel_resolution = 1
    cal_font_curve.materials.append(mat_caliper)

    cal_text_obj = bpy.data.objects.new("Stage3_Caliper_44mm_Text", cal_font_curve)
    # Local (+0.022, 0.0, +0.011) => World (40.022, -0.036, 1.489); rot +90 X, -26 Z => dead-on Beat 3 camera!
    cal_text_obj.location = (0.022, 0.0, +0.011)
    cal_text_obj.rotation_euler = (math.pi * 0.5, 0.0, math.radians(-26.0))
    cal_text_obj.parent = caliper_root
    if hasattr(cal_text_obj, "visible_shadow"):
        cal_text_obj.visible_shadow = False
    col.objects.link(cal_text_obj)
    _set_visibility_window(cal_text_obj, C.EV["bfd_slam_start"], 900, total_frames)

    return {
        "stage3_root": stage_root,
        "stage3_torso_xray": torso_obj,
        "stage3_ribcage": ribcage_obj,
        "stage3_rib_crack": rib_crack_obj,
        "stage3_heart": heart_obj,
        "stage3_trauma_wall": trauma_wall,
        "stage3_shockwave_cone": shockwave_obj,
        "stage3_caliper_root": caliper_root,
        "stage3_caliper_text": cal_text_obj,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4. Stage 4 — Beat 4 Side-by-Side Knife-vs-Stopped-Bullet Paradox Rig
# ─────────────────────────────────────────────────────────────────────────────

def _build_stage4_knife_paradox(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    accent: dict[str, bpy.types.Material],
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 4 (`STAGE_KNIFE = (60, 0, 1.35)`, `f = 901..1200`):
      - Heavy cantilevered brushed-steel ballistic clamp seated cleanly on Mode D satin deck (`Z = 1.15m`)
        with zero `-Y` vertical post so camera rays to stopped 9mm & knife slice stay 100% unobstructed!
      - `210`-strand real beveled 3D golden Kevlar woven panel (`0.24m x 0.16m`):
        * LEFT zone (`Y = -0.045m`): permanently embedded stopped mushroomed 9mm copper pancake in intact pouch!
        * RIGHT zone (`Y = +0.030m`): Shape Key `"KnifeSlice"` parting 3D yarns `+-14 mm` around blade slit
          driven by `C.beat4_fiber_parting_at(f)` + `28` severed curly golden fiber tips springing out rear exit!
    """
    sx, sy, sz = C.STAGE_KNIFE
    stage_root = _create_empty("Stage4_KnifeParadox_Root", col, location=(sx, sy, sz), parent=root)

    mat_steel = _get_mat(mats, "brushed_steel", "Fallback_BrushedSteel", (0.62, 0.64, 0.68, 1.0), 0.94, 0.24)
    mat_polymer = _get_mat(mats, "glock_polymer", "Fallback_Polymer", (0.032, 0.034, 0.038, 1.0), 0.05, 0.42)
    mat_kevlar = _get_mat(mats, "kevlar_gold", "Fallback_KevlarGold", (0.76, 0.56, 0.14, 1.0), 0.15, 0.36)

    # A. Heavy Cantilevered Brushed-Steel Ballistic Clamp Seated on Satin Deck (`Z = 1.15m` => local `z = -0.200m`)
    bm_clamp = bmesh.new()
    # Base plate resting solidly at local z = -0.200 .. -0.172 (World Z = 1.150 .. 1.178)
    _add_beveled_box(bm_clamp, (0.128, 0.320, 0.024), (0.012, 0.0, -0.184), bevel=0.0028, segs=2, mat_idx=0)
    # 4 matte-polymer isolation feet touching exact Z = 1.150 (crisp contact shadow on satin deck!)
    for fx in (-0.042, +0.066):
        for fy in (-0.136, +0.136):
            _add_beveled_box(bm_clamp, (0.028, 0.032, 0.005), (fx, fy, -0.1975), bevel=0.001, segs=1, mat_idx=1)

    # Heavy rear (`+Y = +0.138`) C-frame structural tower (far side away from `-Y` camera => ZERO ray block!)
    _add_beveled_box(bm_clamp, (0.060, 0.032, 0.292), (0.011, +0.138, -0.030), bevel=0.0028, segs=2, mat_idx=0)
    _add_beveled_box(bm_clamp, (0.034, 0.008, 0.168), (0.011, +0.121, 0.0), bevel=0.001, segs=1, mat_idx=1)
    # Low-profile `-Y` pedestal riser strictly BELOW lower jaw (`z = -0.172 .. -0.106`, never blocks Kevlar window!)
    _add_beveled_box(bm_clamp, (0.052, 0.028, 0.072), (0.011, -0.126, -0.140), bevel=0.0025, segs=2, mat_idx=0)

    # Top & bottom cantilevered clamping jaws gripping top (`z = +0.08..+0.106`) & bottom (`z = -0.106..-0.08`)
    for z_jaw in (-0.094, +0.094):
        _add_beveled_box(bm_clamp, (0.046, 0.296, 0.024), (0.011, +0.006, z_jaw), bevel=0.0022, segs=2, mat_idx=0)
        _add_beveled_box(bm_clamp, (0.032, 0.244, 0.006), (0.011, 0.0, z_jaw - math.copysign(0.012, z_jaw)), bevel=0.001, segs=1, mat_idx=1)
        # 6 hex socket bolts along front clamping bar
        for b_i in range(6):
            by = -0.105 + b_i * 0.042
            _add_hex_bolt(bm_clamp, (-0.013, by, z_jaw), axis="X", radius=0.0044, height=0.0042, mat_idx=0)

    # Top knurled tension thumb-knob on rear C-frame tower + cantilevered front end-cap
    _add_hex_bolt(bm_clamp, (0.011, +0.138, +0.124), axis="Z", radius=0.012, height=0.018, mat_idx=1)
    _add_beveled_box(bm_clamp, (0.048, 0.012, 0.026), (0.011, -0.138, +0.094), bevel=0.002, segs=2, mat_idx=1)

    clamp_obj = _finalize_bmesh(
        "Stage4_BrushedSteel_BallisticClamp",
        bm_clamp,
        [mat_steel, mat_polymer],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )

    # B. Wide `0.24m x 0.16m` Golden 3D Woven Kevlar Panel (`3 plies x (38 warp + 32 weft) = 210 tubes`)
    # Front face at local X = 0.000 (World 60.000), rear exit face at local X ≈ +0.020 (World 60.020)
    # LEFT zone (`Y = -0.045m`): molded permanent catch pocket holding the stopped mushroomed 9mm!
    kevlar_obj, strand_count = _create_3d_woven_kevlar_panel(
        name="Stage4_Kevlar_3D_Weave_210",
        col=col,
        mat_kevlar=mat_kevlar,
        center_world=(0.002, 0.0, 0.0),
        width_y=0.24,
        height_z=0.16,
        n_plies=3,
        n_warp_per_ply=38,
        n_weft_per_ply=32,
        strand_radius=0.00135,
        ply_spacing_x=0.0078,
        longitudinal_segs=20,
        parent=stage_root,
        pouch_pocket_yz=(-0.045, 0.0, 0.024, 0.016),
    )

    # C. LEFT Zone (`Y = -0.045m`): Permanently Embedded Stopped Mushroomed 9mm Copper Pancake!
    bm_stopped = bmesh.new()
    _add_mushroomed_9mm_bmesh(
        bm_stopped,
        center=(0.0055, -0.045, 0.0),
        copper_mat_idx=0,
        lead_mat_idx=1,
        radius_m=0.0102,
        thickness_m=0.0056,
        seed=404,
    )
    stopped_9mm_obj = _finalize_bmesh(
        "Stage4_Stopped9mm_CopperPancake",
        bm_stopped,
        [accent["copper_slug"], accent["lead_core"]],
        col,
        parent=stage_root,
        smooth=True,
        shadow=True,
    )

    # D. RIGHT Zone (`Y = +0.030m`): Shape Key `"KnifeSlice"` parting 3D yarns `+-14 mm` around blade slit!
    kevlar_obj.shape_key_add(name="Basis", from_mix=False)
    sk_slice = kevlar_obj.shape_key_add(name="KnifeSlice", from_mix=False)
    sk_slice.slider_min = 0.0
    sk_slice.slider_max = 1.2

    slit_y = +0.030
    slit_z = 0.0
    for idx, v in enumerate(kevlar_obj.data.vertices):
        p = v.co.copy()
        dy = p.y - slit_y
        dz = p.z - slit_z
        # Keep LEFT stopped-9mm zone (`Y = -0.045`) 100% locked & intact (`dy > -0.052` cutoff!)
        dist_ellip = math.hypot(dy / 0.036, dz / 0.042)
        if dist_ellip < 1.35:
            fall = math.exp(-(dist_ellip ** 2)) * (1.0 - C.smoothstep(dist_ellip / 1.35))
            # Wedge yarns cleanly +-14mm outward laterally in Y & Z around the plunging steel blade!
            sign_y = 1.0 if dy >= 0.0 else -1.0
            sign_z = 1.0 if dz >= 0.0 else -1.0
            part_y = 0.0145 * sign_y * fall * (0.45 + 0.55 * math.exp(-((dy / 0.015) ** 2)))
            part_z = 0.0140 * sign_z * fall * (0.40 + 0.60 * math.exp(-((dz / 0.018) ** 2)))
            # Drag slit rims slightly along +X in the blade's piercing wake
            drag_x = 0.0175 * math.exp(-(((dy / 0.018) ** 2) + ((dz / 0.022) ** 2)))
            p.y += part_y
            p.z += part_z
            p.x += drag_x
        sk_slice.data[idx].co = p

    # E. `28` Severed Curly Golden Fiber Tips springing outward from rear exit face (`X = +0.022m, Y = +0.030m`)!
    bm_sev = bmesh.new()
    rng_sev = random.Random(428)
    n_severed = 28
    # Store per-vertex spring-out targets so Shape Key `"SpringOut"` uncurls them from flat inside the weave!
    sev_rest_targets: list[tuple[Vector, Vector]] = []
    for f_i in range(n_severed):
        ang = math.tau * f_i / float(n_severed) + rng_sev.uniform(-0.10, 0.10)
        # Distribute around the vertical/elliptical blade slit perimeter at rear face
        ry0 = 0.008 * math.cos(ang)
        rz0 = 0.013 * math.sin(ang)
        base_pt = Vector((0.020, slit_y + ry0, slit_z + rz0))
        length = rng_sev.uniform(0.020, 0.042)
        curl_amp = rng_sev.uniform(0.004, 0.010)
        curl_dir = 1.0 if f_i % 2 == 0 else -1.0

        pts_full: list[Vector] = []
        rads: list[float] = []
        for s in range(7):
            t = s / 6.0
            px = base_pt.x + length * (t ** 0.85) * 0.92
            rad_expand = 0.015 * (t ** 1.15)
            py = base_pt.y + math.cos(ang) * rad_expand + curl_amp * math.sin(t * math.pi * 1.65) * (-math.sin(ang) * curl_dir)
            pz = base_pt.z + math.sin(ang) * rad_expand + curl_amp * math.sin(t * math.pi * 1.65) * (math.cos(ang) * curl_dir)
            pts_full.append(Vector((px, py, pz)))
            rads.append(0.00125 * (1.0 - 0.58 * t))

        verts_created = _add_tube_along_points(bm_sev, pts_full, radii=rads, sides=5, mat_idx=0, cap_ends=True, smooth=True)
        for v in verts_created:
            # Tucked flat basis position vs full sprung-out curl position
            t_along = C.clamp((v.co.x - base_pt.x) / max(1e-4, length))
            tucked = base_pt.lerp(v.co, 0.12 * (1.0 - 0.5 * t_along))
            sev_rest_targets.append((tucked, v.co.copy()))

    severed_obj = _finalize_bmesh(
        "Stage4_Severed_Kevlar_Fibers_28",
        bm_sev,
        [mat_kevlar],
        col,
        parent=stage_root,
        smooth=True,
        shadow=True,
    )
    # Build `"SpringOut"` Shape Key (Basis = tucked, SpringOut = full sprung curly golden tips!)
    severed_obj.shape_key_add(name="Basis", from_mix=False)
    sk_sev_basis = severed_obj.data.shape_keys.key_blocks["Basis"]
    sk_sev_out = severed_obj.shape_key_add(name="SpringOut", from_mix=False)
    for idx, (tucked_co, sprung_co) in enumerate(sev_rest_targets):
        if idx < len(sk_sev_basis.data):
            sk_sev_basis.data[idx].co = tucked_co
            sk_sev_out.data[idx].co = sprung_co

    # Hide severed exit tips until knife pierces the rear exit face (~f=995), visible through f=1200!
    _set_visibility_window(severed_obj, 995, 1200, total_frames)

    # Animate `"KnifeSlice"` & `"SpringOut"` locked to `C.beat4_fiber_parting_at(f)`!
    b4_frames = sorted(
        set(
            [1, 901, 964, 965, 985, 995, 1040, 1095, 1120, 1200]
            + list(range(965, 1130, 4))
        )
    )
    for f in b4_frames:
        part = C.beat4_fiber_parting_at(f)
        sk_slice.value = part
        sk_slice.keyframe_insert(data_path="value", frame=f)

        # Exit curly fibers burst outward right as blade tip clears exit weave (`f=995 -> 1110`)
        out_t = C.smootherstep((f - 995.0) / 85.0)
        sk_sev_out.value = out_t
        sk_sev_out.keyframe_insert(data_path="value", frame=f)

    return {
        "stage4_root": stage_root,
        "stage4_clamp": clamp_obj,
        "stage4_kevlar_weave": kevlar_obj,
        "stage4_kevlar_strand_count": strand_count,
        "stage4_stopped_9mm": stopped_9mm_obj,
        "stage4_severed_fibers": severed_obj,
        "stage4_severed_count": n_severed,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 5. Stage 5 — Beat 5 Level IV SiC Ceramic Plate Real Baked Voronoi Shatter
# ─────────────────────────────────────────────────────────────────────────────

def _build_stage5_ceramic_voronoi(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 5 (`STAGE_CERAMIC = (80, 0, 1.35)`, `f = 1201..1530`):
      - Heavy steel ballistic test gantry (passive collider shelf + unobstructed `-Y` cutaway sightline)
      - Cutaway Cordura front wrap (`cordura_1000d`, `EXACT` boolean open viewing window)
      - `10 mm` Silicon-Carbide (`SiC`) ceramic strike plate (`X = 80.000..80.010m`, `0.22m x 0.26m`)
        shattered via REAL `studio_physics.shatter_mesh_voronoi(..., shard_count=32, bevel_width=0.0008,
        inner_material=mats["sic_fracture_core"], seed=108, hide_original_at_frame=1296)`!
      - Every shard attached with `studio_physics.add_rigidbody(..., body_type="ACTIVE", mass=0.06,
        shape="CONVEX_HULL", kinematic_until_frame=1296)` + 2-frame pre-release radial velocity kick
        (`f = 1294 -> 1295`) tuned for `0.08x` slow-mo (`rbw.time_scale = 0.14` during Beat 5)!
      - `16 mm` white-cyan UHMWPE Dyneema backer (`X = 80.012..80.028m`) with Shape Key `"CatcherBulge"`
        driven by `C.beat5_uhmwpe_bulge_m_at(f)` + `PASSIVE` RigidBody catcher collider!
      - `40` hot glowing amber-gold pulverized steel-core spark streaks (`spark_amber`, `f = 1296..1440`).
    """
    sx, sy, sz = C.STAGE_CERAMIC
    hit_f = C.EV["ceramic_shatter_hit"]  # 1296
    stage_root = _create_empty("Stage5_CeramicVoronoi_Root", col, location=(sx, sy, sz), parent=root)

    mat_steel = _get_mat(mats, "brushed_steel", "Fallback_BrushedSteel", (0.62, 0.64, 0.68, 1.0), 0.94, 0.24)
    mat_polymer = _get_mat(mats, "glock_polymer", "Fallback_Polymer", (0.032, 0.034, 0.038, 1.0), 0.05, 0.42)
    mat_cordura = _get_mat(mats, "cordura_1000d", "Fallback_Cordura1000D", (0.045, 0.048, 0.055, 1.0), 0.0, 0.80)
    mat_sic = _get_mat(mats, "sic_ceramic", "Fallback_SiC", (0.075, 0.080, 0.088, 1.0), 0.12, 0.24, coat=0.25)
    mat_frac = _get_mat(mats, "sic_fracture_core", "Fallback_SiCFrac", (0.48, 0.52, 0.58, 1.0), 0.35, 0.16, coat=0.45)
    mat_uhmwpe = _get_mat(mats, "uhmwpe_backer", "Fallback_UHMWPE", (0.76, 0.86, 0.90, 1.0), 0.0, 0.42, coat=0.14)
    mat_spark = _get_mat(
        mats,
        "spark_amber",
        "Fallback_SparkAmber",
        (1.0, 0.62, 0.14, 1.0),
        0.0,
        0.15,
        emission_color=(1.0, 0.58, 0.10, 1.0),
        emission_strength=14.0,
    )

    # A. Steel Ballistic Test Gantry (open on `-Y` viewing side so all 3 armor layers read clearly!)
    bm_gan = bmesh.new()
    # Lower horizontal support shelf (`local z = -0.148`, World Z = 1.202)
    _add_beveled_box(bm_gan, (0.110, 0.300, 0.024), (0.032, +0.008, -0.148), bevel=0.0025, segs=2, mat_idx=0)
    # Top clamping crossbar (`local z = +0.148`, World Z = 1.498)
    _add_beveled_box(bm_gan, (0.072, 0.300, 0.024), (0.022, +0.008, +0.148), bevel=0.0025, segs=2, mat_idx=0)
    # Heavy rear (`+Y = +0.140`) steel upright + floor leg descending cleanly to Z = 0.0
    _add_beveled_box(bm_gan, (0.064, 0.032, 0.320), (0.026, +0.140, 0.0), bevel=0.0025, segs=2, mat_idx=0)
    _add_beveled_box(bm_gan, (0.056, 0.056, 1.22), (0.036, +0.140, -0.76), bevel=0.003, segs=2, mat_idx=0)
    _add_beveled_box(bm_gan, (0.056, 0.056, 1.22), (0.036, -0.132, -0.76), bevel=0.003, segs=2, mat_idx=0)
    # Rear bracing collar behind UHMWPE backer (`X = +0.048..+0.064`)
    _add_beveled_box(bm_gan, (0.018, 0.250, 0.030), (0.056, +0.008, -0.115), bevel=0.002, segs=2, mat_idx=1)
    _add_beveled_box(bm_gan, (0.018, 0.250, 0.030), (0.056, +0.008, +0.115), bevel=0.002, segs=2, mat_idx=1)
    # Compact `-Y` upper/lower corner retainers (keeps middle `-Y` side 100% unobstructed!)
    for zr in (-0.130, +0.130):
        _add_beveled_box(bm_gan, (0.052, 0.018, 0.030), (0.020, -0.130, zr), bevel=0.002, segs=2, mat_idx=0)
    for b_i in range(4):
        by = -0.095 + b_i * 0.068
        _add_hex_bolt(bm_gan, (-0.015, by, +0.148), axis="X", radius=0.0048, height=0.0045, mat_idx=0)
        _add_hex_bolt(bm_gan, (-0.024, by, -0.148), axis="X", radius=0.0048, height=0.0045, mat_idx=0)

    gantry_obj = _finalize_bmesh(
        "Stage5_Steel_TestGantry",
        bm_gan,
        [mat_steel, mat_polymer],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )

    # Invisible passive RigidBody catcher shelf at the lower gantry top so falling shards bounce physically!
    bm_shelf = bmesh.new()
    _add_beveled_box(bm_shelf, (0.140, 0.340, 0.024), (0.0, 0.0, 0.0), bevel=0.0, segs=1, mat_idx=0)
    shelf_col_obj = _finalize_bmesh(
        "Stage5_GantryShelf_Collider",
        bm_shelf,
        [mat_steel],
        col,
        location=(sx + 0.032, sy + 0.008, sz - 0.148),
        smooth=False,
        shadow=False,
    )
    shelf_col_obj.hide_render = True
    if hasattr(shelf_col_obj, "visible_camera"):
        shelf_col_obj.visible_camera = False

    # B. Cutaway Cordura Front Wrap (`cordura_1000d`, peeled cleanly open on front & `-Y` side via EXACT Boolean!)
    bm_wrap = bmesh.new()
    _add_beveled_box(bm_wrap, (0.038, 0.238, 0.278), (0.014, 0.0, 0.0), bevel=0.0025, segs=2, mat_idx=0)
    wrap_obj = _finalize_bmesh(
        "Stage5_Cordura_FrontWrap_Cutaway",
        bm_wrap,
        [mat_cordura, mat_polymer],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    bm_wcut = bmesh.new()
    # Carve wide open front (`-X`) & `-Y` cutaway revealing SiC ceramic strike tile + UHMWPE laminate edge!
    _add_beveled_box(bm_wcut, (0.074, 0.236, 0.240), (0.002, -0.026, 0.0), bevel=0.004, segs=2, mat_idx=0)
    wcut_obj = _finalize_bmesh(
        "Stage5_Cordura_WrapCutter",
        bm_wcut,
        [mat_polymer],
        col,
        parent=stage_root,
        smooth=False,
        shadow=False,
    )
    studio_physics.add_live_boolean_cutaway(wrap_obj, wcut_obj, inner_cap_material=mat_polymer, bevel_cut_m=0.0010)

    # C. `16 mm` White-Cyan UHMWPE Dyneema Backer (`X = 80.012 .. 80.028m`, `0.22m x 0.26m`)
    # Built as a dense subdivided shooters-cut grid so `"CatcherBulge"` forms a silky smooth dome!
    uhmwpe_obj = _build_subdivided_uhmwpe_backer(
        name="Stage5_UHMWPE_Dyneema_Backer",
        col=col,
        mat_uhmwpe=mat_uhmwpe,
        location=(sx + 0.020, sy, sz),  # World X = 80.012 .. 80.028m!
        width_y=0.22,
        height_z=0.26,
        thickness_x=0.016,
        corner_cut=0.045,
    )

    # Shape Key `"CatcherBulge"` (+0.018m dome in +X driven by `C.beat5_uhmwpe_bulge_m_at(f) / 0.018`)
    uhmwpe_obj.shape_key_add(name="Basis", from_mix=False)
    sk_bulge = uhmwpe_obj.shape_key_add(name="CatcherBulge", from_mix=False)
    sk_bulge.slider_min = 0.0
    sk_bulge.slider_max = 1.4
    for idx, v in enumerate(uhmwpe_obj.data.vertices):
        p = v.co.copy()
        r = math.hypot(p.y, p.z)
        if r < 0.092:
            env = math.exp(-((r / 0.046) ** 2)) * (1.0 - C.smoothstep(r / 0.092))
            p.x += 0.018 * env
        sk_bulge.data[idx].co = p

    b5_frames = sorted(
        set(
            [1, 1201, hit_f - 1, hit_f, C.EV["uhmwpe_catch_peak"], 1530]
            + list(range(hit_f, 1430, 4))
            + list(range(1430, 1531, 10))
        )
    )
    for f in b5_frames:
        sk_bulge.value = C.beat5_uhmwpe_bulge_m_at(f) / 0.018
        sk_bulge.keyframe_insert(data_path="value", frame=f)

    # D. `10 mm` Silicon-Carbide (`SiC`) Ceramic Strike Plate (`X = 80.000 .. 80.010m`, `0.22m x 0.26m`)
    # Placed directly in World Space at `(80.005, 0.0, 1.35)` so `shatter_mesh_voronoi` creates exact world shards!
    bm_sic = bmesh.new()
    _add_sapi_plate_bmesh(
        bm_sic,
        width_y=0.22,
        height_z=0.26,
        thickness_x=0.010,
        corner_cut=0.045,
        bevel=0.0014,
        center=(0.0, 0.0, 0.0),
        mat_idx=0,
        smooth=False,
    )
    sic_plate = _finalize_bmesh(
        "Stage5_SiC_Ceramic_Plate",
        bm_sic,
        [mat_sic, mat_frac],
        col,
        location=(sx + 0.005, sy, sz),  # World X = 80.000 .. 80.010m!
        smooth=False,
        shadow=True,
    )

    # CRITICAL: Update view layer so `sic_plate.matrix_world` is exact before `shatter_mesh_voronoi`!
    bpy.context.view_layer.update()

    # Configure deterministic Bullet RigidBody World with `0.08x` dramatic high-speed `time_scale = 0.14` in Beat 5!
    rbw = studio_physics.setup_rigidbody_world(frame_start=1, frame_end=total_frames, substeps_per_frame=10, solver_iterations=20)
    scene = bpy.context.scene
    try:
        for f_ts, ts_val in ((1, 1.0), (1200, 1.0), (1201, 0.14), (1530, 0.14), (1531, 1.0)):
            rbw.time_scale = float(ts_val)
            scene.keyframe_insert(data_path="rigidbody_world.time_scale", frame=f_ts)
        _set_fcurve_interpolation(scene, "CONSTANT", ("rigidbody_world.time_scale",))
    except Exception:
        # Fallback if scene action animation isn't available: lock gentle slow-mo scale directly
        rbw.time_scale = 0.14

    # Passive RigidBody colliders for UHMWPE Dyneema backer & steel gantry lower shelf!
    studio_physics.add_rigidbody(
        uhmwpe_obj,
        body_type="PASSIVE",
        mass=10.0,
        shape="BOX",
        friction=0.62,
        restitution=0.26,
        collision_margin=0.0005,
    )
    studio_physics.add_rigidbody(
        shelf_col_obj,
        body_type="PASSIVE",
        mass=50.0,
        shape="BOX",
        friction=0.58,
        restitution=0.24,
        collision_margin=0.0005,
    )

    # REAL BAKED `studio_physics.shatter_mesh_voronoi` (`32` beveled ceramic shards, seed=108!)
    shard_objs = studio_physics.shatter_mesh_voronoi(
        sic_plate,
        shard_count=32,
        bevel_width=0.0008,
        inner_material=mat_frac,
        seed=108,
        collection=col,
        hide_original_at_frame=hit_f,
    )
    _set_fcurve_interpolation(sic_plate, "CONSTANT", ("hide_viewport", "hide_render"))

    # Attach ACTIVE Bullet RigidBody + 2-frame pre-release radial velocity kick (`f = hit-2 -> hit-1`) to all 32 shards!
    impact_center = Vector((sx + 0.005, sy, sz))
    rng_sh = random.Random(108)
    for idx, shard in enumerate(shard_objs):
        _set_fcurve_interpolation(shard, "CONSTANT", ("hide_viewport", "hide_render"))

        rb = studio_physics.add_rigidbody(
            shard,
            body_type="ACTIVE",
            mass=0.06,
            shape="CONVEX_HULL",
            friction=0.52,
            restitution=0.32,
            collision_margin=0.0004,
            kinematic_until_frame=hit_f,
        )
        rb.linear_damping = 0.14
        rb.angular_damping = 0.10
        _set_fcurve_interpolation(shard, "CONSTANT", ("rigid_body.kinematic",))

        rest_loc = shard.location.copy()
        rel = rest_loc - impact_center
        r_yz = math.hypot(rel.y, rel.z)
        if r_yz > 1e-4:
            uy, uz = rel.y / r_yz, rel.z / r_yz
        else:
            ang_fb = math.tau * idx / max(1, len(shard_objs))
            uy, uz = math.cos(ang_fb), math.sin(ang_fb)

        # Inner impact-crater shards burst faster; outer ring shards peel open radially in a photogenic cone!
        # Tuned to ~2.4..5.2 mm/frame so at QA frame f=1325 (+29f after hit), shards form an iconic 3D bloom!
        proximity = math.exp(-((r_yz / 0.078) ** 2))
        radial_step = 0.0020 + 0.0030 * proximity + rng_sh.uniform(-0.0003, 0.0006)

        # Split X impulse: front spall blast (-X) vs rear fracture cone (+X colliding off UHMWPE passive backer!)
        if idx % 3 == 0 and r_yz < 0.075:
            x_step = +0.0016 + 0.0014 * proximity  # Slams into UHMWPE backer and physically ricochets!
        else:
            x_step = -(0.0018 + 0.0026 * proximity + rng_sh.uniform(0.0, 0.0009))  # Dramatic -X spall cloud!

        kick_step = Vector((x_step, uy * radial_step, uz * radial_step + 0.0006 * proximity))
        rot_step = Euler(
            (
                rng_sh.uniform(-0.055, 0.055),
                rng_sh.uniform(-0.065, 0.065),
                rng_sh.uniform(-0.055, 0.055),
            ),
            "XYZ",
        )

        # 2-frame pre-release kinematic velocity kick (`hit-2` -> `hit-1`, LINEAR interp => crisp exact velocity!)
        shard.location = rest_loc
        shard.rotation_euler = (0.0, 0.0, 0.0)
        shard.keyframe_insert(data_path="location", frame=1)
        shard.keyframe_insert(data_path="rotation_euler", frame=1)
        shard.keyframe_insert(data_path="location", frame=hit_f - 2)
        shard.keyframe_insert(data_path="rotation_euler", frame=hit_f - 2)

        shard.location = rest_loc + kick_step
        shard.rotation_euler = rot_step
        shard.keyframe_insert(data_path="location", frame=hit_f - 1)
        shard.keyframe_insert(data_path="rotation_euler", frame=hit_f - 1)
        _set_fcurve_interpolation(shard, "LINEAR", ("location", "rotation_euler"))

    # E. `40` Hot Glowing Amber-Gold Pulverized Steel-Core Spark Streaks (`f = 1296 .. 1440`)
    spark_objs: list[bpy.types.Object] = []
    rng_sp = random.Random(556)
    for sp_i in range(40):
        az = math.tau * sp_i / 40.0 + rng_sp.uniform(-0.15, 0.15)
        cone_pitch = rng_sp.uniform(0.18, 1.18)  # Radiate across front spall cone & radial YZ halo
        # Unit direction vector pointing mostly radially + backward (-X) out of shattered ceramic crater
        dir_x = -math.cos(cone_pitch) * (0.95 if sp_i % 4 != 0 else -0.15)
        dir_y = math.sin(cone_pitch) * math.cos(az)
        dir_z = math.sin(cone_pitch) * math.sin(az)
        v_dir = Vector((dir_x, dir_y, dir_z)).normalized()

        streak_len = rng_sp.uniform(0.016, 0.038)
        streak_rad = rng_sp.uniform(0.00075, 0.00145)
        bm_sp = bmesh.new()
        pts_sp = [
            Vector((0.0, 0.0, 0.0)),
            v_dir * (streak_len * 0.35),
            v_dir * (streak_len * 0.78),
            v_dir * streak_len,
        ]
        _add_tube_along_points(
            bm_sp,
            pts_sp,
            radii=[streak_rad * 0.25, streak_rad, streak_rad * 0.85, streak_rad * 0.12],
            sides=5,
            mat_idx=0,
            cap_ends=True,
            smooth=True,
        )
        sp_obj = _finalize_bmesh(
            f"Stage5_CeramicSpark_{sp_i:02d}",
            bm_sp,
            [mat_spark],
            col,
            location=(0.004, 0.0, 0.0),
            parent=stage_root,
            smooth=True,
            shadow=False,
        )
        _set_visibility_window(sp_obj, hit_f, 1440, total_frames)

        # Ballistic high-speed slow-mo arc (`f=1296..1440`, blazing brightly through QA frame f=1325!)
        speed_dist = rng_sp.uniform(0.14, 0.34)
        delay = rng_sp.randint(0, 6)
        for f in (hit_f, hit_f + 12, hit_f + 29, hit_f + 65, hit_f + 108, 1440):
            dt_n = C.clamp((f - (hit_f + delay)) / float(1440 - hit_f))
            # Decelerating drag curve + subtle slow-mo gravity droop
            dist = speed_dist * (1.0 - (1.0 - dt_n) ** 1.85)
            pos = Vector((0.004, 0.0, 0.0)) + v_dir * dist + Vector((0.0, 0.0, -0.055 * (dt_n ** 2)))
            # Clamp any rear-traveling spark cleanly in front of UHMWPE backer (`x <= 0.011`)
            if pos.x > 0.011:
                pos.x = 0.011
            # Scale swells explosively on impact (peak at f=1310..1345) and shrinks to ember pinpoint by f=1440
            sc = max(0.06, math.sin(min(1.0, dt_n * 1.15) * math.pi) * 1.15) if f > hit_f else 0.15
            sp_obj.location = pos
            sp_obj.scale = (sc, sc, sc)
            sp_obj.keyframe_insert(data_path="location", frame=f)
            sp_obj.keyframe_insert(data_path="scale", frame=f)
        spark_objs.append(sp_obj)

    return {
        "stage5_root": stage_root,
        "stage5_gantry": gantry_obj,
        "stage5_cordura_wrap": wrap_obj,
        "stage5_sic_plate": sic_plate,
        "stage5_sic_shards": shard_objs,
        "stage5_uhmwpe_backer": uhmwpe_obj,
        "stage5_sparks": spark_objs,
    }


def _build_subdivided_uhmwpe_backer(
    name: str,
    col: bpy.types.Collection,
    mat_uhmwpe: bpy.types.Material,
    location: tuple[float, float, float],
    width_y: float = 0.22,
    height_z: float = 0.26,
    thickness_x: float = 0.016,
    corner_cut: float = 0.045,
) -> bpy.types.Object:
    """
    Build a dense subdivided shooters-cut `16 mm` UHMWPE Dyneema catcher plate so Shape Key
    `"CatcherBulge"` forms a silky smooth spherical back-bulge with zero faceted triangle artifacts!
    """
    bm = bmesh.new()
    hy = width_y * 0.5
    hz = height_z * 0.5
    hx = thickness_x * 0.5
    ny = 20
    nz = 24

    def _y_limit(z_val: float) -> float:
        top_cut_z = hz - corner_cut
        if z_val > top_cut_z:
            return max(0.02, hy - (z_val - top_cut_z))
        return hy

    f_grid: list[list[bmesh.types.BMVert]] = []
    b_grid: list[list[bmesh.types.BMVert]] = []
    for j in range(nz + 1):
        tz = j / float(nz)
        z = -hz + tz * height_z
        yl = _y_limit(z)
        row_f: list[bmesh.types.BMVert] = []
        row_b: list[bmesh.types.BMVert] = []
        for i in range(ny + 1):
            ty = (i / float(ny)) * 2.0 - 1.0
            y = ty * yl
            row_f.append(bm.verts.new((-hx, y, z)))
            row_b.append(bm.verts.new((+hx, y, z)))
        f_grid.append(row_f)
        b_grid.append(row_b)

    for j in range(nz):
        for i in range(ny):
            ff = bm.faces.new((f_grid[j][i + 1], f_grid[j][i], f_grid[j + 1][i], f_grid[j + 1][i + 1]))
            ff.material_index = 0
            ff.smooth = True
            fb = bm.faces.new((b_grid[j][i], b_grid[j][i + 1], b_grid[j + 1][i + 1], b_grid[j + 1][i]))
            fb.material_index = 0
            fb.smooth = True

    # Stitch laminated side perimeter
    for i in range(ny):
        bm.faces.new((f_grid[0][i], f_grid[0][i + 1], b_grid[0][i + 1], b_grid[0][i])).material_index = 0
        bm.faces.new((b_grid[nz][i], b_grid[nz][i + 1], f_grid[nz][i + 1], f_grid[nz][i])).material_index = 0
    for j in range(nz):
        bm.faces.new((b_grid[j][0], b_grid[j + 1][0], f_grid[j + 1][0], f_grid[j][0])).material_index = 0
        bm.faces.new((f_grid[j][ny], f_grid[j + 1][ny], b_grid[j + 1][ny], b_grid[j][ny])).material_index = 0

    return _finalize_bmesh(
        name,
        bm,
        [mat_uhmwpe],
        col,
        location=location,
        smooth=True,
        shadow=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# 6. Public Entrypoint
# ─────────────────────────────────────────────────────────────────────────────

def build_armor_and_cutaways(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build all 5 spatial stages of ballistic armor, 220+ 3D Kevlar aramid splines, clinical anatomical
    44mm BFD ribcage/heart cutaway, knife-vs-bullet paradox rig, and real baked 32-shard Voronoi SiC shatter!
    """
    armor_root = _create_empty("Hero_Armor_Cutaways_Root", col)
    bold_font = _resolve_bold_font()
    accent = _build_local_accent_mats(mats)

    res: dict[str, Any] = {"armor_root": armor_root}
    res.update(_build_officer_vest_and_beat6_plate(armor_root, col, mats, accent, bold_font, total_frames))
    res.update(_build_stage2_kevlar_macro(armor_root, col, mats, total_frames))
    res.update(_build_stage3_clinical_bfd(armor_root, col, mats, accent, bold_font, total_frames))
    res.update(_build_stage4_knife_paradox(armor_root, col, mats, accent, total_frames))
    res.update(_build_stage5_ceramic_voronoi(armor_root, col, mats, total_frames))

    print(
        f"[armor_cutaway_asset] Built all 5 stages: "
        f"Stage2={res['stage2_kevlar_strand_count']} 3D Kevlar strands (EXACT Boolean), "
        f"Stage3=6-pair Ribcage+Heart+44mm BFD+Caliper, "
        f"Stage4={res['stage4_kevlar_strand_count']} strands+{res['stage4_severed_count']} severed tips, "
        f"Stage5={len(res['stage5_sic_shards'])} Voronoi SiC RigidBody shards + {len(res['stage5_sparks'])} sparks.",
        flush=True,
    )
    return res
