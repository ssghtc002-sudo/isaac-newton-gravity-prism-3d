"""v36_funeral_payoff.py — V36 Sculpted Luxury Mahogany 3D Funeral Coffin Gag ('$10,000' Brass Plate) (<= 330 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import v35_contract as C  # noqa: E402

# Sleek luxury miniature hexagonal casket (22.0cm long x 9.0cm shoulder width x 6.4cm deep)
_HALF_L, _HW_HEAD, _HW_SHLD, _HW_FOOT, _Z_SHLD = 0.110, 0.026, 0.045, 0.020, 0.038

# Settled pose (f=1095..1162): upper-left of stack [X>=0.16] & hero [0.32..0.52], scaled 0.88x (+40% billboard size)
# so all 8 corners sit strictly inside NDC X[-0.88,-0.34], Y[-0.02,+0.56] with a crisp >=14px blue-grid gap above/left of $600 stack.
COFFIN_BASE_POS = Vector((0.130, 0.065, 0.080))
COFFIN_BASE_ROT = (math.radians(4.0), 0.0, -math.radians(18.0))
COFFIN_BASE_SCALE = 0.88
COFFIN_VIS_WINDOW: tuple[int, int] = (1075, 1169)


def _hex_profile(scale_xz: float = 1.0) -> list[tuple[float, float]]:
    """Return 6-point clockwise hexagonal casket cross-section in local (X, Z)."""
    pts = (
        (-_HW_HEAD, _HALF_L), (_HW_HEAD, _HALF_L), (_HW_SHLD, _Z_SHLD),
        (_HW_FOOT, -_HALF_L), (-_HW_FOOT, -_HALF_L), (-_HW_SHLD, _Z_SHLD),
    )
    return [(x * scale_xz, z * scale_xz) for x, z in pts]


def _add_hex_tier(
    bm: bmesh.types.BMesh, y_back: float, y_front: float, sc_b: float, sc_f: float,
    mat_idx: int, bevel_off: float = 0.0018, bevel_segs: int = 3,
    cap_back: bool = True, cap_front: bool = True,
) -> None:
    """Build a watertight tapered hexagonal prism tier with smooth beveled edges."""
    vb = [bm.verts.new((x, y_back, z)) for x, z in _hex_profile(sc_b)]
    vf = [bm.verts.new((x, y_front, z)) for x, z in _hex_profile(sc_f)]
    n = len(vb)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vf[j], vf[i]))
    if cap_back:
        bm.faces.new(tuple(reversed(vb)))
    if cap_front:
        bm.faces.new(tuple(vf))
    vset = set(vb) | set(vf)
    edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
    bev = bmesh.ops.bevel(bm, geom=edges, offset=bevel_off, segments=bevel_segs, affect="EDGES", clamp_overlap=True)
    all_v = vset | set(bev.get("verts", []))
    bm.normal_update()
    for f in bm.faces:
        if all(v in all_v for v in f.verts):
            f.material_index = mat_idx
            f.smooth = abs(f.normal.y) < 0.96


def _basis_mat(x_axis: Vector, y_axis: Vector, z_axis: Vector, loc: Vector) -> Matrix:
    return Matrix.Translation(loc) @ Matrix((
        (x_axis.x, y_axis.x, z_axis.x, 0.0),
        (x_axis.y, y_axis.y, z_axis.y, 0.0),
        (x_axis.z, y_axis.z, z_axis.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))


def _add_turned_handle(bm: bmesh.types.BMesh, p_a: Vector, p_b: Vector, out_n: Vector, mat_idx: int) -> None:
    """Add a sculpted brushed-gold carry handle (turned central grip bar + 2 rosettes + standoffs)."""
    axis = (p_b - p_a).normalized()
    span = (p_b - p_a).length
    side_v = out_n.cross(axis).normalized()
    mid = 0.5 * (p_a + p_b)
    bar_ctr = mid + out_n * 0.0056

    bar = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.0017, radius2=0.0017,
        depth=span * 0.94, matrix=_basis_mat(out_n, side_v, axis, bar_ctr),
    )
    extra_v: set[Any] = set(bar["verts"])
    for v in bar["verts"]:
        lz = (v.co - bar_ctr).dot(axis)
        t = min(1.0, abs(lz) / max(1e-5, 0.47 * span))
        swell = 1.0 + 0.24 * max(0.0, 1.0 - t * t)
        v.co = bar_ctr + axis * lz + ((v.co - bar_ctr) - axis * lz) * swell

    for frac in (-0.34, 0.34):
        anc = mid + axis * (span * frac)
        ros = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.0034, radius2=0.0026,
            depth=0.0018, matrix=_basis_mat(axis, side_v, out_n, anc + out_n * 0.0007),
        )
        pin = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.0011, radius2=0.0011,
            depth=0.0058, matrix=_basis_mat(axis, side_v, out_n, anc + out_n * 0.0032),
        )
        extra_v.update(ros["verts"])
        extra_v.update(pin["verts"])

    bm.normal_update()
    for f in bm.faces:
        if all(v in extra_v for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _add_handles_trim_and_plate(bm: bmesh.types.BMesh, gold_idx: int, bronze_idx: int) -> None:
    """Attach 6 brushed-gold side handles, crown framing inlay & bolted brass '$10,000' nameplate."""
    prof = _hex_profile(1.0)
    side_specs = (
        (prof[1], prof[2], (0.50,), 0.44), (prof[2], prof[3], (0.28, 0.72), 0.24),
        (prof[5], prof[0], (0.50,), 0.44), (prof[4], prof[5], (0.28, 0.72), 0.24),
    )
    for p0, p1, centers, half_f in side_specs:
        v0, v1 = Vector((p0[0], 0.005, p0[1])), Vector((p1[0], 0.005, p1[1]))
        dv = v1 - v0
        out_n = Vector((dv.z, 0.0, -dv.x)).normalized()
        if out_n.x * (0.5 * (p0[0] + p1[0])) < 0.0:
            out_n = -out_n
        for cf in centers:
            _add_turned_handle(bm, v0.lerp(v1, max(0.08, cf - half_f * 0.5)), v0.lerp(v1, min(0.92, cf + half_f * 0.5)), out_n, gold_idx)

    # Raised lid gold framing inlay rail
    _add_hex_tier(bm, -0.0212, -0.0230, 0.88, 0.86, gold_idx, bevel_off=0.0005, bevel_segs=2, cap_back=False, cap_front=False)

    # Beveled gold nameplate frame + dark engraved antique-bronze backing + 4 corner bolts
    z_ctr, y_lid, pw, ph, pt = 0.028, -0.0315, 0.058, 0.027, 0.0024
    vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.scale(bm, vec=(pw, pt, ph), verts=vs)
    bmesh.ops.translate(bm, vec=(0.0, y_lid - 0.5 * pt, z_ctr), verts=vs)
    vset = set(vs)
    edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
    bev = bmesh.ops.bevel(bm, geom=edges, offset=0.0008, segments=3, affect="EDGES", clamp_overlap=True)
    all_v = vset | set(bev.get("verts", []))
    bm.normal_update()
    for f in bm.faces:
        if all(v in all_v for v in f.verts):
            f.material_index, f.smooth = gold_idx, (abs(f.normal.y) < 0.92)

    vs2 = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.scale(bm, vec=(pw - 0.0044, 0.0008, ph - 0.0044), verts=vs2)
    bmesh.ops.translate(bm, vec=(0.0, y_lid - pt - 0.0003, z_ctr), verts=vs2)
    vset2 = set(vs2)
    bm.normal_update()
    for f in bm.faces:
        if all(v in vset2 for v in f.verts):
            f.material_index, f.smooth = bronze_idx, False

    bolt_rot = Matrix.Rotation(math.radians(90.0), 4, "X")
    bolt_v: set[Any] = set()
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            res_b = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.0012, radius2=0.0008, depth=0.0014,
                matrix=Matrix.Translation((sx * (0.5 * pw - 0.0036), y_lid - pt - 0.0006, z_ctr + sz * (0.5 * ph - 0.0036))) @ bolt_rot,
            )
            bolt_v.update(res_b["verts"])
    bm.normal_update()
    for f in bm.faces:
        if all(v in bolt_v for v in f.verts):
            f.material_index, f.smooth = gold_idx, True


def _build_coffin_materials(coffin_root: bpy.types.Object) -> tuple[bpy.types.Material, ...]:
    """Build local-space rich dark mahogany walnut, brushed gold, dark antique bronze & bold bright gold text mats."""
    m_wood = bpy.data.materials.new("Mat_V36_CoffinMahogany")
    m_wood.use_nodes = True
    nt = m_wood.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    tc.object = coffin_root
    mp.inputs["Scale"].default_value = (15.0, 15.0, 3.0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "X"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 4.2, 5.2
    wave.inputs["Detail"].default_value, wave.inputs["Detail Scale"].default_value = 6.0, 1.6
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value, noise.inputs["Roughness"].default_value = 26.0, 8.0, 0.56
    mix_f, mix_c = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix")
    mix_f.data_type, mix_f.inputs[0].default_value = "FLOAT", 0.35
    mix_c.data_type = "RGBA"
    mix_c.inputs[6].default_value, mix_c.inputs[7].default_value = (0.014, 0.0032, 0.0009, 1.0), (0.044, 0.011, 0.0032, 1.0)
    r_map = nt.nodes.new("ShaderNodeMapRange"); r_map.clamp = True
    r_map.inputs["From Min"].default_value, r_map.inputs["From Max"].default_value = 0.0, 1.0
    r_map.inputs["To Min"].default_value, r_map.inputs["To Max"].default_value = 0.62, 0.68
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.055, 0.0005

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mix_f.inputs[2])
    nt.links.new(noise.outputs["Fac"], mix_f.inputs[3])
    nt.links.new(mix_f.outputs[0], mix_c.inputs[0])
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(mix_f.outputs[0], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(mix_f.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.65, 0.05
    bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.0, 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def _metal(name: str, col_rgba: tuple[float, float, float, float], met: float, rough: float,
               coat: float = 0.0, em_col: tuple[float, float, float, float] | None = None,
               em_str: float = 0.0, spec_ior: float | None = None) -> bpy.types.Material:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        pb = mat.node_tree.nodes["Principled BSDF"]
        pb.inputs["Base Color"].default_value = col_rgba
        pb.inputs["Metallic"].default_value = met
        pb.inputs["Roughness"].default_value = rough
        pb.inputs["Coat Weight"].default_value = coat
        if spec_ior is not None:
            pb.inputs["Specular IOR Level"].default_value = spec_ior
        if em_col is not None and em_str > 0.0:
            pb.inputs["Emission Color"].default_value = em_col
            pb.inputs["Emission Strength"].default_value = em_str
        return mat

    m_gold = _metal("Mat_V36_CoffinGold", (0.92, 0.60, 0.14, 1.0), 0.92, 0.30, 0.0, (0.92, 0.60, 0.14, 1.0), 0.06)
    m_bronze = _metal("Mat_V36_CoffinBronzePlate", (0.022, 0.011, 0.005, 1.0), 0.25, 0.68, 0.0, spec_ior=0.08)
    m_txt = _metal("Mat_V36_CoffinGoldText", (1.0, 0.78, 0.22, 1.0), 0.92, 0.20, 0.0, (1.0, 0.78, 0.22, 1.0), 0.55)
    return (m_wood, m_gold, m_bronze, m_txt)


def _build_price_text_obj(col: Any, parent: bpy.types.Object, mat_txt: bpy.types.Material) -> bpy.types.Object:
    """Build physical 3D extruded '$10,000' lettering mounted squarely onto the brass nameplate."""
    curve = bpy.data.curves.new("Hero_V36_CoffinPrice_Curve", type="FONT")
    curve.body, curve.align_x, curve.align_y = "$10,000", "CENTER", "CENTER"
    curve.size, curve.space_character = 0.0142, 0.93
    curve.extrude, curve.bevel_depth, curve.bevel_resolution = 0.0011, 0.00024, 2
    for fp in (
        _EP_SRC.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"),
    ):
        if fp.exists():
            try:
                curve.font = bpy.data.fonts.load(str(fp), check_existing=True)
                break
            except Exception:
                continue
    curve.materials.append(mat_txt)
    txt_obj = bpy.data.objects.new("Hero_V36_CoffinPrice", curve)
    txt_obj.location = (0.0, -0.0351, 0.0280)
    txt_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    txt_obj.parent = parent
    col.objects.link(txt_obj)
    return txt_obj


def _coffin_pose_at(frame: float) -> tuple[Vector, Euler, Vector]:
    """Snappy pop-up (f=1075..1095), wink recoil (f=1142..1162), super-fast drop-out (f=1162..1170), hidden (1170..1188)."""
    ff = float(frame)
    bx, by, bz = COFFIN_BASE_POS.x, COFFIN_BASE_POS.y, COFFIN_BASE_POS.z
    rx0, ry0, rz0 = COFFIN_BASE_ROT
    dx = dy = dz = drx = dry = drz = 0.0
    sc = 1.0

    if ff < 1075.0 or ff >= 1170.0:
        s_min = 0.15 * COFFIN_BASE_SCALE
        return (Vector((bx, by, bz - 0.26)), Euler((rx0 + math.radians(12.0), ry0, rz0), "XYZ"), Vector((s_min, s_min, s_min)))
    if ff <= 1095.0:
        u = (ff - 1075.0) / 20.0
        dz = -0.26 * (1.0 - SA.ease_anticipation_overshoot(u, anticipate=0.0, overshoot=0.046))
        sc = 0.15 + 0.85 * SA.ease_anticipation_overshoot(u, anticipate=0.0, overshoot=0.047)
        tw = 1.0 - SA.ease_anticipation_overshoot(u, anticipate=0.0, overshoot=0.08)
        drx, drz = math.radians(12.0) * tw, math.radians(10.0) * tw
    elif ff <= 1142.0:
        ph = 2.0 * math.pi * (ff - 1095.0) / 47.0
        dz, drz = 0.0020 * math.sin(ph), math.radians(1.1) * math.sin(ph)
    elif ff <= 1162.0:
        imp = SA.recoil_impulse(ff - 1142.0, peak_frame=7.0, settle_frames=20.0, back_overshoot=0.14)
        dry, drz, dx, dz = -math.radians(3.8) * imp, math.radians(2.8) * imp, -0.0015 * imp, 0.0018 * imp
    else:
        u = (ff - 1162.0) / 8.0
        sm = SA.smootherstep(0.0, 1.0, u)
        dz = -0.26 * SA.ease_anticipation_overshoot(u, anticipate=0.05, overshoot=0.0)
        sc, drx = SA.lerp(1.0, 0.15, sm), -math.radians(14.0) * sm

    s = sc * COFFIN_BASE_SCALE
    return (Vector((bx + dx, by + dy, bz + dz)), Euler((rx0 + drx, ry0 + dry, rz0 + drz), "XYZ"), Vector((s, s, s)))


def build_v36_funeral_payoff(scene: Any, col: Any, local_root: Any) -> dict[str, Any]:
    """Build & animate the sculpted luxury mahogany 3D funeral coffin gag ('Hero_V36_FuneralCoffin')."""
    mesh = bpy.data.meshes.new("Hero_V36_FuneralCoffin_Mesh")
    coffin_obj = bpy.data.objects.new("Hero_V36_FuneralCoffin", mesh)
    if local_root is not None and hasattr(local_root, "matrix_world"):
        coffin_obj.parent = local_root
    col.objects.link(coffin_obj)

    m_wood, m_gold, m_bronze, m_txt = _build_coffin_materials(coffin_obj)
    for mat in (m_wood, m_gold, m_bronze):
        mesh.materials.append(mat)  # Append BEFORE bm.to_mesh(mesh) (Blender 5.3 law)

    bm = bmesh.new()
    _add_hex_tier(bm, 0.0320, 0.0245, 1.05, 1.02, 0, bevel_off=0.0016, bevel_segs=3)
    _add_hex_tier(bm, 0.0245, -0.0120, 0.96, 1.00, 0, bevel_off=0.0020, bevel_segs=3)
    _add_hex_tier(bm, -0.0120, -0.0155, 1.026, 1.026, 1, bevel_off=0.0006, bevel_segs=2)
    _add_hex_tier(bm, -0.0155, -0.0215, 1.055, 1.045, 0, bevel_off=0.0018, bevel_segs=3)
    _add_hex_tier(bm, -0.0215, -0.0315, 0.86, 0.76, 0, bevel_off=0.0020, bevel_segs=3)
    _add_handles_trim_and_plate(bm, gold_idx=1, bronze_idx=2)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    price_obj = _build_price_text_obj(col, coffin_obj, m_txt)
    total_f = int(getattr(C, "TOTAL_FRAMES", 1188))
    kfs = sorted({
        fr for fr in (
            [1, 1074] + list(range(1075, 1096)) + list(range(1096, 1142, 4)) + [1142]
            + list(range(1143, 1163)) + list(range(1163, 1171)) + [total_f]
        ) if 1 <= fr <= total_f
    })
    for fr in kfs:
        loc, rot, scl = _coffin_pose_at(float(fr))
        coffin_obj.location, coffin_obj.rotation_euler, coffin_obj.scale = loc, rot, scl
        coffin_obj.keyframe_insert("location", frame=fr)
        coffin_obj.keyframe_insert("rotation_euler", frame=fr)
        coffin_obj.keyframe_insert("scale", frame=fr)

    SA.set_fcurve_interp(coffin_obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(coffin_obj, interp="CONSTANT", frames=[1, 1074, 1170])
    for obj in (coffin_obj, price_obj):
        SA.keyframe_visibility(obj, [COFFIN_VIS_WINDOW], total_frames=total_f)

    return {
        "coffin": coffin_obj,
        "price_text": price_obj,
        "materials": {"mahogany": m_wood, "gold": m_gold, "bronze": m_bronze, "gold_text": m_txt},
        "vis_window": COFFIN_VIS_WINDOW,
        "base_pos": tuple(COFFIN_BASE_POS),
    }
