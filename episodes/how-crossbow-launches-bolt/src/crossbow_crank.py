"""crossbow_crank.py — V40 Integrated Side-Mount Silent Crank Cocking Device (ACUdraw-style, <= 350 lines).

Real mechanism (zero myth): the marksman winds a side crank; a spool inside the stock reels in two braided cords whose
J-hooks grab the bowstring either side of the flight rail and drag it back to the steel latch. The bolt is loaded only
AFTER the string is latched (see `crossbow_contract.bolt_pose_at`). Hooks/cords detach at `HOOKS_DETACH_F` (cut).
All geometry is smooth (>= 24-48 segment rings), beveled and watertight; animation is keyed every 2 frames.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import crossbow_contract as C
import crossbow_mat_vfx as MV
import studio_animation as SA

CORD_EXIT_Z, CORD_R, HOOK_ARC_R = 1.3925, 0.00125, 0.0043
SHANK_OFS: tuple[float, float, float] = (-0.021, 0.0, 0.0042)


def _mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any = None, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        me.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
        obj.matrix_parent_inverse = parent.matrix_world.inverted()
    return obj


def _lathe_y(bm: Any, profile: list[tuple[float, float]], center: Vector, segs: int = 48, mat_idx: int = 0) -> None:
    """Revolve (radius, y) profile around a +Y axis through `center`, capped (watertight)."""
    profile = [p for p in profile if p[0] > 1e-6]
    rings = []
    for r, y in profile:
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ring.append(bm.verts.new(center + Vector((r * math.cos(a), y, r * math.sin(a)))))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            f.material_index = mat_idx
    for ring in (rings[0], rings[-1]):
        f = bm.faces.new(ring); f.material_index = mat_idx


def _tube(bm: Any, pts: list[Vector], rad: float, segs: int = 16, caps: bool = True) -> None:
    rings = []
    for i, p in enumerate(pts):
        tang = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        ref = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.9 else Vector((1.0, 0.0, 0.0))
        side = tang.cross(ref).normalized(); bi = side.cross(tang).normalized()
        rings.append([bm.verts.new(p + side * (rad * math.cos(2 * math.pi * k / segs)) + bi * (rad * math.sin(2 * math.pi * k / segs))) for k in range(segs)])
    for i in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]))
    if caps:
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])


def _cord_material() -> Any:
    """Braided black Dyneema cocking cord (local-space braid bump, Rough 0.62, zero flat colour)."""
    mat, nt, out = MV.new_mat("Mat_Crank_BraidedCord")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    v = MV.obj_vec(nt, None)
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type, wave.bands_direction = "BANDS", "DIAGONAL"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 260.0, 0.6
    nt.links.new(v, wave.inputs["Vector"])
    fib = MV.noise(nt, v, 900.0, detail=4.0, rough=0.6).outputs["Fac"]
    h = MV.mix_n(nt, "FLOAT", 0.3, 0.5, 0.5, a_sock=wave.outputs["Fac"], b_sock=fib)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, h, 0.2, 0.8, 0.0, 1.0), (0.010, 0.010, 0.011, 1.0), (0.034, 0.033, 0.030, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.62), (("Sheen Weight",), 0.30), (("Specular IOR Level",), 0.30)))
    MV.add_bump(nt, h, bsdf, 0.6, 0.0006)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _sk_limb_pose(draw: float) -> tuple[float, float, float]:
    """Exact `(tip_x, tip_y, str_x)` of `Crossbow_Dyneema_Bowstring` shape-key mesh (0, 1/3, 2/3, 1)."""
    def _lp(d: float) -> tuple[float, float, float]:
        ang = math.radians(C.lerp(C.LIMB_ANGLE_BRACE_DEG, C.LIMB_ANGLE_DRAWN_DEG, d))
        ch = C.lerp(C.LIMB_CHORD_BRACE_M, C.LIMB_CHORD_DRAWN_M, C.clamp(d, 0.0, 1.0))
        tx, ty = C.RISER_X - ch * math.sin(ang), C.LIMB_ROOT_Y + ch * math.cos(ang)
        return tx, ty, tx - math.sqrt(max(0.0, C.STRING_HALF_LEN_M * C.STRING_HALF_LEN_M - ty * ty))
    d = C.clamp(float(draw), 0.0, 1.0)
    k = 0 if d <= 1.0 / 3.0 else (1 if d <= 2.0 / 3.0 else 2)
    a, b, t = _lp(k / 3.0), _lp((k + 1) / 3.0), (d - k / 3.0) * 3.0
    return (C.lerp(a[0], b[0], t), C.lerp(a[1], b[1], t), C.lerp(a[2], b[2], t))


def _string_point_at_hook(f: float, side: int) -> Vector:
    """Exact point on the rendered shape-key bowstring mesh at |y| = HOOK_Y (0.00 mm gap)."""
    tip_x, tip_y, sx = _sk_limb_pose(C.draw_progress(f))
    return Vector((sx + (tip_x - sx) * (C.HOOK_Y / max(1e-4, tip_y)), side * C.HOOK_Y, C.RAIL_Z))


def _build_spool_and_crank(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    ax, ay, az = C.CRANK_AXIS_POS
    hub_c = Vector((ax, ay, az))
    bm = bmesh.new()
    # Machined spool housing: chamfered 40 mm disc + raised bearing boss (radius, y-offset toward -Y)
    _lathe_y(bm, [(0.0, 0.0010), (0.0196, 0.0010), (0.0206, 0.0002), (0.0206, -0.0072), (0.0194, -0.0090),
                  (0.0112, -0.0090), (0.0102, -0.0104), (0.0102, -0.0112), (0.0, -0.0112)], hub_c, segs=48)
    # Six hex socket screws around the housing face
    for k in range(6):
        a = 2.0 * math.pi * (k + 0.5) / 6.0
        sc = hub_c + Vector((0.0152 * math.cos(a), -0.0090, 0.0152 * math.sin(a)))
        _lathe_y(bm, [(0.0, 0.0), (0.0019, 0.0), (0.0019, -0.0008), (0.0012, -0.0011), (0.0, -0.0011)], sc, segs=24, mat_idx=1)
    housing = _mesh(col, "Crossbow_Crank_SpoolHousing", bm, [mats["anodized_gunmetal"], mats["hardened_steel_sear"]], parent)
    bev = housing.modifiers.new("Bevel", "BEVEL"); bev.width, bev.segments, bev.limit_method = 0.0004, 2, "ANGLE"

    # Rotating crank arm (origin at hub, rotates about +Y) with polymer knob sticking out toward -Y
    arm_obj = bpy.data.objects.new("Crossbow_Crank_Arm", None)
    arm_obj.empty_display_type, arm_obj.empty_display_size = "ARROWS", 0.03
    col.objects.link(arm_obj)
    arm_obj.parent = parent
    arm_obj.matrix_parent_inverse = parent.matrix_world.inverted()
    arm_obj.location = Vector((ax, ay - 0.0112, az))
    bm = bmesh.new()
    w, segs, L = 0.0062, 24, C.CRANK_ARM_M
    outline = [Vector((w * math.cos(math.pi / 2 + math.pi * k / segs), 0.0, w * math.sin(math.pi / 2 + math.pi * k / segs))) for k in range(segs + 1)]
    outline += [Vector((L + w * math.cos(-math.pi / 2 + math.pi * k / segs), 0.0, w * math.sin(-math.pi / 2 + math.pi * k / segs))) for k in range(segs + 1)]
    front = [bm.verts.new(p) for p in outline]
    back = [bm.verts.new(p + Vector((0.0, -0.0052, 0.0))) for p in outline]
    n = len(outline)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((front[k], front[k2], back[k2], back[k]))
    bm.faces.new(list(reversed(front))); bm.faces.new(back)
    _lathe_y(bm, [(0.0, -0.0052), (0.0060, -0.0052), (0.0060, -0.0072), (0.0, -0.0072)], Vector((0.0, 0.0, 0.0)), segs=32, mat_idx=0)
    bar = _mesh(col, "Crossbow_Crank_ArmBar", bm, [mats["brushed_aluminum_rail"]], None)
    bev2 = bar.modifiers.new("Bevel", "BEVEL"); bev2.width, bev2.segments, bev2.limit_method = 0.0008, 3, "ANGLE"
    bar.parent = arm_obj
    bm = bmesh.new()
    kl, kr = C.CRANK_KNOB_LEN_M, 0.0105
    prof = [(0.0, -0.0052), (0.0042, -0.0052), (0.0042, -0.0082)]
    for i in range(7):  # ergonomic grip rings along the knob
        y0 = -0.0082 - i * (kl - 0.006) / 7.0
        prof += [(kr - 0.0008, y0), (kr, y0 - 0.0016), (kr, y0 - 0.0050), (kr - 0.0008, y0 - (kl - 0.006) / 7.0)]
    prof += [(kr - 0.0012, -0.0052 - kl), (0.0072, -0.0052 - kl - 0.0016), (0.0, -0.0052 - kl - 0.0018)]
    _lathe_y(bm, prof, Vector((L, 0.0, 0.0)), segs=40)
    knob = _mesh(col, "Crossbow_Crank_Knob", bm, [mats["tactical_polymer"]], None)
    knob.parent = arm_obj
    return housing, arm_obj


def _build_hook(col: Any, mats: dict[str, Any], side: int) -> Any:
    bm = bmesh.new()
    r = HOOK_ARC_R
    pts = [Vector(SHANK_OFS) + Vector((0.004 * i / 3.0, 0.0, 0.0)) for i in range(4)]
    pts += [Vector((-0.012 + 0.008 * i / 4.0, 0.0, 0.0042 + 0.0001 * i)) for i in range(1, 5)]
    pts += [Vector((r * math.cos(math.radians(a)), 0.0, r * math.sin(math.radians(a)))) for a in range(100, -71, -10)]
    _tube(bm, pts, 0.0016, segs=18)
    # Machined hook body / cord ferrule (smooth 32-seg barrel)
    for i, x0 in enumerate((SHANK_OFS[0] - 0.006,)):
        c0 = Vector((x0, 0.0, SHANK_OFS[2]))
        ring_pts = [c0 + Vector((0.0015 * j, 0.0, 0.0)) for j in range(5)]
        _tube(bm, ring_pts, 0.0026, segs=32)
    obj = _mesh(col, f"Crossbow_Crank_StringHook_{'L' if side > 0 else 'R'}", bm, [mats["hardened_steel_sear"]], None)
    return obj


def _build_cord(col: Any, mat: Any, side: int) -> Any:
    bm = bmesh.new()
    _tube(bm, [Vector((i / 8.0, 0.0, 0.0)) for i in range(9)], CORD_R, segs=14)
    return _mesh(col, f"Crossbow_Crank_Cord_{'L' if side > 0 else 'R'}", bm, [mat], None)


def _build_fairleads(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    bm = bmesh.new()
    for side in (1, -1):
        c = Vector((C.CORD_EXIT_X - 0.004, side * 0.0238, CORD_EXIT_Z))
        for k in range(1):
            ring = [c + Vector((0.0, 0.0034 * math.cos(2 * math.pi * j / 32), 0.0034 * math.sin(2 * math.pi * j / 32))) for j in range(33)]
            _tube(bm, ring, 0.0011, segs=12, caps=False)
        _lathe_y(bm, [(0.0, 0.0), (0.0030, 0.0), (0.0030, -side * 0.0040), (0.0, -side * 0.0040)], c + Vector((0.0, -side * 0.0010, -0.0060)), segs=24)
    return _mesh(col, "Crossbow_Crank_CordFairleads", bm, [mats["brushed_aluminum_rail"]], parent)


def build_crank_cocking_device(col: Any, mats: dict[str, Any], crossbow_info: dict[str, Any]) -> dict[str, Any]:
    """Assemble + bake the side crank, spool, fairleads, braided cords and string hooks (Beat 1 cocking)."""
    hero_root = crossbow_info["hero_root"]
    housing, arm_obj = _build_spool_and_crank(col, mats, hero_root)
    fairleads = _build_fairleads(col, mats, hero_root)
    cord_mat = _cord_material()
    hooks = {s: _build_hook(col, mats, s) for s in (1, -1)}
    cords = {s: _build_cord(col, cord_mat, s) for s in (1, -1)}
    f_det = int(C.HOOKS_DETACH_F)
    frames = sorted(set(list(range(1, f_det, 2)) + [f_det - 1]))
    for f in frames:
        ff = float(f)
        arm_obj.rotation_euler = Euler((0.0, -math.radians(C.crank_angle_deg(ff)), 0.0), "XYZ")
        arm_obj.keyframe_insert("rotation_euler", frame=f)
        for s in (1, -1):
            hp = _string_point_at_hook(ff, s)
            hooks[s].location = hp
            hooks[s].keyframe_insert("location", frame=f)
            a = Vector((C.CORD_EXIT_X, s * 0.0238, CORD_EXIT_Z))
            b = hp + Vector(SHANK_OFS) + Vector((-0.006, 0.0, 0.0))
            d = b - a
            L = max(0.001, d.length)
            cords[s].location = a
            cords[s].rotation_euler = Euler((0.0, -math.asin(max(-1.0, min(1.0, d.z / L))), math.atan2(d.y, d.x)), "XYZ")
            cords[s].scale = Vector((L, 1.0, 1.0))
            for path in ("location", "rotation_euler", "scale"):
                cords[s].keyframe_insert(path, frame=f)
    for o in (arm_obj, *hooks.values(), *cords.values()):
        SA.set_fcurve_interp(o, interp="LINEAR", handle_type="AUTO_CLAMPED")
    for o in (*hooks.values(), *cords.values(), *arm_obj.children):
        SA.keyframe_visibility(o, ((1, f_det - 1),), total_frames=C.TOTAL_FRAMES)
    print(f"[Crank] Side-mount crank + spool + 2 braided cords + J-hooks baked on {len(frames)} keys ({C.CRANK_TURNS:.0f} turns)", flush=True)
    return {"housing": housing, "arm": arm_obj, "fairleads": fairleads, "hooks": list(hooks.values()), "cords": list(cords.values())}
