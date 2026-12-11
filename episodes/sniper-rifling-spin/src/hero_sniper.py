"""hero_sniper.py — Real Blendkit M40 Sniper Rifle, Crystal-Sapphire Rifled Barrel & .50 BMG (<= 325 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix  # type: ignore[import-not-found]

import cc0_assets as cc0
import sniper_contract as C
import studio_animation as SA

# Verified Blendkit M40 native bounds: muzzle at Y=-0.5737, butt at Y=+0.5737, bore at (X=+0.0060, Z=+0.0590).
# Right-handed canonical transform (det=+1): Xw = -yn + 0.0440 ([-0.530..+0.618]), Yw = xn - 0.0060, Zw = zn - 0.0590.
_SNIPER_CANON_MAT = Matrix(((0.0, -1.0, 0.0, 0.0440), (1.0, 0.0, 0.0, -0.0060), (0.0, 0.0, 1.0, -0.0590), (0.0, 0.0, 0.0, 1.0)))
_BARREL_R_OUT, _BARREL_R_IN = 0.0145, 0.0068
_LAND_R_BASE, _LAND_R_CREST = 0.00682, 0.00634
_RIFLING_STEPS = 200
_RAD_PER_M = (2.0 * math.pi * C.RIFLING_TURNS) / C.BARREL_LEN


def _mat(mats: dict[str, Any], key: str, fallback: str = "steel_machined") -> Any:
    return mats.get(key) or mats.get(fallback)

def _set_mat(obj: Any, mat: Any) -> None:
    if mat is None or obj.type not in ("MESH", "FONT", "CURVE"):
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat

def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent = "PLAIN_AXES", 0.025, loc, parent
    col.objects.link(emp)
    return emp

def _bounds(mesh: Any) -> tuple[float, float, float, float, float, float]:
    xs, ys, zs = ([v.co[i] for v in mesh.vertices] for i in range(3))
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

def _finish_bm(
    name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None,
    bevel: float = 0.0, split_deg: float = 0.0, shadow: bool = True,
) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(32.0)]
        if sharp:
            bmesh.ops.bevel(bm, geom=sharp, offset=bevel, offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    if split_deg > 0.0:
        ang = math.radians(split_deg)
        sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > ang]
        if sharp:
            bmesh.ops.split_edges(bm, edges=sharp)
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    # Blender 5.3 rule: append ALL materials BEFORE bm.to_mesh(mesh)
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.visible_shadow = parent, shadow
    col.objects.link(obj)
    return obj

def _revolve(bm: Any, prof: list[tuple[float, float]], segs: int = 48, arc: tuple[float, float] | None = None) -> None:
    """Revolve closed 2D `(x, r)` profile around +X (full 360 or open cutaway arc in radians)."""
    m = len(prof)
    a0, a1, closed = (0.0, 2.0 * math.pi, True) if arc is None else (arc[0], arc[1], False)
    n_r = segs if closed else segs + 1
    rings = [[bm.verts.new((x, r * math.cos(a0 + (a1 - a0) * k / segs), r * math.sin(a0 + (a1 - a0) * k / segs))) for x, r in prof] for k in range(n_r)]
    for k in range(segs):
        r0, r1 = rings[k], rings[(k + 1) % segs if closed else k + 1]
        for j in range(m):
            bm.faces.new((r0[j], r1[j], r1[(j + 1) % m], r0[(j + 1) % m]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])


def _load_and_prep_m40(col: Any, mats: dict[str, Any], hero_parent: Any) -> tuple[Any, list[Any]]:
    """Load Blendkit M40, clear shape keys/actions, align bore along +X (`Z=0`), bed stock & scope flush."""
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["sniper_blendkit_id"], root_name="Sniper_BK_Root", collection=col, ground_z0=False)
    bpy.context.view_layer.update()
    bk_meshes = [o for o in bk_root.children_recursive if o.type == "MESH"]
    main_obj = max(bk_meshes, key=lambda o: len(o.data.vertices))
    main_obj.animation_data_clear()
    main_obj.shape_key_clear()
    bpy.context.view_layer.update()
    main_xf = main_obj.matrix_world.copy()
    main_obj.parent, main_obj.matrix_parent_inverse, main_obj.matrix_world = None, Matrix.Identity(4), main_xf
    for extra in list(bk_root.children_recursive):
        bpy.data.objects.remove(extra, do_unlink=True)

    pre = set(bpy.data.objects)
    bpy.ops.object.select_all(action="DESELECT")
    main_obj.select_set(True)
    bpy.context.view_layer.objects.active = main_obj
    for op in (lambda: bpy.ops.object.mode_set(mode="EDIT"), lambda: bpy.ops.mesh.select_all(action="SELECT"),
               lambda: bpy.ops.mesh.separate(type="LOOSE"), lambda: bpy.ops.object.mode_set(mode="OBJECT")):
        op()

    shells = [o for o in bpy.data.objects if (o == main_obj or o not in pre) and o.type == "MESH"]
    bk_root.parent, bk_root.location, bk_root.rotation_euler, bk_root.scale = hero_parent, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)
    kept: list[Any] = []
    for idx, sh in enumerate(shells):
        if sh.name not in col.objects:
            col.objects.link(sh)
        sh.animation_data_clear()
        sh.shape_key_clear()
        xf = _SNIPER_CANON_MAT @ sh.matrix_world
        sh.parent, sh.matrix_parent_inverse, sh.matrix_world = None, Matrix.Identity(4), Matrix.Identity(4)
        sh.data.transform(xf)
        sh.data.update()
        x0, x1, y0, _, z0, z1 = _bounds(sh.data)
        if (x1 > 0.35 and -0.020 < z0 and z1 < 0.020) or (x0 > -0.180 and x1 < 0.010 and -0.012 < z0 and z1 < 0.012 and y0 > -0.012):
            bpy.data.objects.remove(sh, do_unlink=True)
            continue

        if z0 > 0.008:  # Tactical scope, rings & rail: seated flush on receiver rail (centerline Z=+0.042m)
            sh.data.transform(Matrix.Translation((-0.088, 0.0, 0.0074)))
            sh.name = f"Sniper_Scope_{idx:02d}"
            _set_mat(sh, _mat(mats, "scope_lens_emerald", "crystal_rifled_barrel") if (x1 - x0) < 0.004 else _mat(mats, "steel_machined"))
        elif y0 < -0.020 and z0 < 0.008:  # External bolt handle aligned cleanly to rear breech bolt
            sh.data.transform(Matrix.Translation((-0.100, 0.0, 0.0)))
            sh.name = f"Sniper_BoltHandle_{idx:02d}"
            _set_mat(sh, _mat(mats, "steel_machined"))
        elif z0 < -0.080 and x1 > 0.0:  # Main M40 stock: sculpted cylindrical bedding flush under receiver & barrel
            for v in sh.data.vertices:
                if v.co.x > -0.270:
                    r_bed = C.lerp(0.0180, 0.0150, C.smoothstep(-0.155, -0.125, v.co.x))
                    ay = abs(v.co.y)
                    z_lim = -math.sqrt(max(0.0, r_bed * r_bed - ay * ay)) if ay < r_bed else -0.0095
                    z_lim = min(z_lim, -0.0095)
                    if v.co.z > z_lim:
                        v.co.z = C.lerp(v.co.z, z_lim, C.smoothstep(-0.270, -0.235, v.co.x))
            sh.name = "Sniper_Chassis_Stock"
            _set_mat(sh, _mat(mats, "rifle_chassis"))
        else:
            sh.name = f"Sniper_Hardware_{idx:02d}"
            _set_mat(sh, _mat(mats, "rifle_chassis") if x0 < -0.48 else _mat(mats, "steel_machined"))
        sh.data.update()
        sh.parent = bk_root
        kept.append(sh)
    return bk_root, kept


def _build_receiver_and_collars(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Cutaway CNC steel receiver (`-Y` window open to camera), cantilevered scope rail & barrel collars."""
    r_rec, r_in = C.BARREL_OUTER_R, 0.0124
    bm_rec = bmesh.new()
    # Solid bottom (-Z bedded in stock), back (+Y) & top (+Z under rail); open -Y window shows .50 BMG chamber
    _revolve(bm_rec, [(-0.266, r_rec), (-0.152, r_rec), (-0.152, r_in), (-0.266, r_in)], segs=40, arc=(math.radians(-142.0), math.radians(136.0)))
    # Cantilevered CNC steel Picatinny rail base anchoring both scope rings flush to receiver (ZERO gap)
    bmesh.ops.create_cube(bm_rec, size=1.0, matrix=Matrix.Translation((-0.163, 0.0, 0.0168)) @ Matrix.Diagonal((0.190, 0.0210, 0.0032, 1.0)))
    # Lower-cheek CNC engraving boss right beneath cutaway window for `GOYAL S MO • .50` (generous machined margins)
    bmesh.ops.create_cube(bm_rec, size=1.0, matrix=Matrix.Translation((-0.155, -0.0165, -0.0120)) @ Matrix.Diagonal((0.078, 0.0062, 0.0074, 1.0)))
    rec = _finish_bm("Sniper_Cutaway_Receiver", bm_rec, _mat(mats, "steel_machined"), col, parent, bevel=0.00035, split_deg=36.0)

    bm_col = bmesh.new()
    _revolve(bm_col, [(-0.154, r_rec), (-0.135, r_rec), (-0.130, _BARREL_R_OUT + 0.0005), (-0.130, _BARREL_R_OUT - 0.0001),
                      (-0.140, _BARREL_R_OUT - 0.0001), (-0.140, r_in), (-0.154, r_in)], segs=48)
    _revolve(bm_col, [(0.548, _BARREL_R_OUT + 0.0004), (0.551, 0.0168), (0.562, 0.0168), (0.562, _BARREL_R_OUT - 0.0002),
                      (0.548, _BARREL_R_OUT - 0.0002)], segs=48)
    collars = _finish_bm("Sniper_Barrel_Collars", bm_col, _mat(mats, "steel_machined"), col, parent, bevel=0.00025, split_deg=35.0)
    return [rec, collars]


def _build_crystal_rifled_barrel(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """Precision Crystal-Sapphire barrel sleeve (48 segs) + 6 swept helical trapezoidal rifling lands (200 steps)."""
    x0, x1 = C.BARREL_START_X, C.BARREL_END_X
    bm_slv = bmesh.new()
    _revolve(bm_slv, [(x0, _BARREL_R_OUT), (x1, _BARREL_R_OUT), (x1, _BARREL_R_IN), (x0, _BARREL_R_IN)], segs=48)
    sleeve = _finish_bm("Hero_Crystal_Sapphire_Barrel", bm_slv, _mat(mats, "crystal_rifled_barrel"), col, parent, bevel=0.00025, shadow=False)

    bm_rif = bmesh.new()
    d_base, d_crest = 0.138, 0.088
    for land_i in range(C.RIFLING_LANDS):
        phi0 = land_i * (2.0 * math.pi / C.RIFLING_LANDS)
        rings = []
        for s in range(_RIFLING_STEPS + 1):
            x = x0 + (s / float(_RIFLING_STEPS)) * C.BARREL_LEN
            ang = phi0 + _RAD_PER_M * (x - x0)
            rings.append([bm_rif.verts.new((x, r * math.cos(a), r * math.sin(a)))
                          for r, a in ((_LAND_R_BASE, ang - d_base), (_LAND_R_CREST, ang - d_crest),
                                       (_LAND_R_CREST, ang + d_crest), (_LAND_R_BASE, ang + d_base))])
        for s in range(_RIFLING_STEPS):
            for j in range(4):
                bm_rif.faces.new((rings[s][j], rings[s + 1][j], rings[s + 1][(j + 1) % 4], rings[s][(j + 1) % 4]))
        bm_rif.faces.new(list(reversed(rings[0])))
        bm_rif.faces.new(rings[-1])
    lands = _finish_bm("Hero_Helical_Rifling_Lands", bm_rif, _mat(mats, "rifling_land_glow"), col, parent, split_deg=30.0, shadow=False)
    return sleeve, lands


def _build_muzzle_brake(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Machined heavy dual-baffle `.50` muzzle brake (`X=+0.56..+0.62`) with open twin +/-Y side gas vents."""
    bm = bmesh.new()
    x0, x1, w_y, r_bore = C.MUZZLE_BRAKE_START_X, C.MUZZLE_BRAKE_END_X, 0.0220, 0.0074
    for sz in (-1.0, 1.0):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.0, sz * 0.0128)) @ Matrix.Diagonal((x1 - x0, 2.0 * w_y, 0.0054, 1.0)))
    for xa, xb, tilt in ((0.560, 0.570, 0.0), (0.588, 0.594, -0.0022), (0.612, 0.620, -0.0020)):
        segs, r_out_z = 32, 0.0104
        in_a, in_b, out_a, out_b = [], [], [], []
        for k in range(segs):
            th = 2.0 * math.pi * k / segs
            ct, st = math.cos(th), math.sin(th)
            sc = 1.0 / max(abs(ct) / w_y, abs(st) / r_out_z, 1e-6)
            oy, oz = ct * sc, st * sc
            dx_t = tilt * (abs(oy) / w_y)
            in_a.append(bm.verts.new((xa, r_bore * ct, r_bore * st)))
            in_b.append(bm.verts.new((xb, r_bore * ct, r_bore * st)))
            out_a.append(bm.verts.new((xa + dx_t, oy, oz)))
            out_b.append(bm.verts.new((xb + dx_t, oy, oz)))
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((in_a[k], out_a[k], out_a[kn], in_a[kn]))
            bm.faces.new((in_b[kn], out_b[kn], out_b[k], in_b[k]))
            bm.faces.new((out_a[k], out_b[k], out_b[kn], out_a[kn]))
            bm.faces.new((in_a[kn], in_b[kn], in_b[k], in_a[k]))
    return _finish_bm("Hero_DualBaffle_Muzzle_Brake", bm, _mat(mats, "steel_machined"), col, parent, bevel=0.00045, split_deg=36.0)


def _build_breech_bolt_and_pin(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """Machined breech bolt (`X=-0.264..-0.248`) & animated firing pin striking forward at f=32."""
    bm_bolt = bmesh.new()
    _revolve(bm_bolt, [(-0.264, 0.0102), (-0.248, 0.0102), (-0.248, 0.0032), (-0.264, 0.0032)], segs=36)
    bolt = _finish_bm("Hero_Breech_Bolt", bm_bolt, _mat(mats, "steel_machined"), col, parent, bevel=0.00025, split_deg=35.0)

    bm_pin = bmesh.new()
    _revolve(bm_pin, [(-0.278, 0.0026), (-0.262, 0.0026), (-0.258, 0.0014), (-0.256, 0.0006), (-0.256, 0.00005), (-0.278, 0.00005)], segs=24)
    pin = _finish_bm("Hero_Firing_Pin", bm_pin, _mat(mats, "rifling_land_glow"), col, parent, bevel=0.00012, split_deg=40.0)
    for f in sorted(set(range(1, 56, 2)) | {1, 20, 26, 30, 32, 34, 38, C.TOTAL_FRAMES}):
        pin.location = (C.pin_offset_x(float(f)), 0.0, 0.0)
        pin.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(pin, interp="LINEAR", data_paths=("location",))
    return bolt, pin


def _load_and_animate_cart50(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """Load real Blendkit `.50 BMG` (`Casing` + `Bullet`), add 6 spin grip bands & animate zero-slip spin."""
    c_root = cc0.load_blendkit_model(C.ASSET_IDS["cart50_blendkit_id"], root_name="_Tmp_Cart50_Root", collection=col, ground_z0=False)
    bpy.context.view_layer.update()
    parts = {o.name.lower(): o for o in c_root.children_recursive if o.type == "MESH"}
    cas, bul = next((o for k, o in parts.items() if "cas" in k), None), next((o for k, o in parts.items() if "bul" in k), None)
    if cas is None or bul is None:
        raise RuntimeError(f"Expected Bullet & Casing in cart50 asset, got {list(parts)}")
    rot_x = Matrix(((0.0, 0.0, 1.0, 0.0), (0.0, 1.0, 0.0, 0.0), (-1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    for obj in (cas, bul):
        obj.animation_data_clear()
        obj.shape_key_clear()
        xf = rot_x @ obj.matrix_world
        obj.parent, obj.matrix_parent_inverse, obj.matrix_world = None, Matrix.Identity(4), Matrix.Identity(4)
        obj.data.transform(xf)
        obj.data.update()
    for extra in [c_root, *list(c_root.children_recursive)]:
        if extra not in (cas, bul):
            bpy.data.objects.remove(extra, do_unlink=True)
    cx0, cx1, _, _, _, _ = _bounds(cas.data)
    c_sx = 0.074 / max(1e-5, cx1 - cx0)
    cas.data.transform(Matrix.Translation((C.PRIMER_X - cx0 * c_sx, 0.0, 0.0)) @ Matrix.Diagonal((c_sx, 1.0, 1.0, 1.0)))
    cas.data.update()
    cas.name, cas.parent = "Hero_Casing_50BMG", parent
    _set_mat(cas, _mat(mats, "brass_casing"))
    bx0, bx1, _, _, _, _ = _bounds(bul.data)
    bul.data.transform(Matrix.Translation((-0.5 * (bx0 + bx1), 0.0, 0.0)))
    bul.data.update()
    bul.name, bul.parent, bul.rotation_mode = "Hero_Bullet_50BMG", parent, "XYZ"
    _set_mat(bul, _mat(mats, "copper_bullet"))
    bm_g = bmesh.new()
    for i in range(C.RIFLING_LANDS):
        phi0 = i * (2.0 * math.pi / C.RIFLING_LANDS)
        rings = []
        for s in range(17):
            u = s / 16.0
            sx = -0.0172 + 0.0202 * u
            taper = max(0.0, math.sin(math.pi * max(0.02, min(0.98, u)))) ** 0.35
            r_hi = 0.00642 + 0.00010 * taper
            ang = phi0 + _RAD_PER_M * (0.0202 * u)
            rings.append([bm_g.verts.new((sx, r * math.cos(th), r * math.sin(th)))
                          for r, th in ((0.00638, ang - 0.072), (r_hi, ang - 0.044),
                                        (r_hi, ang + 0.044), (0.00638, ang + 0.072))])
        for s in range(16):
            for j in range(4):
                bm_g.faces.new((rings[s][j], rings[s + 1][j], rings[s + 1][(j + 1) % 4], rings[s][(j + 1) % 4]))
        bm_g.faces.new(list(reversed(rings[0])))
        bm_g.faces.new(rings[-1])
    _finish_bm("Hero_Bullet_Grip_Bands", bm_g, _mat(mats, "copper_engraved", "copper_bullet"), col, bul, split_deg=34.0)
    for f in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=4, dense_windows=((34, 70), (225, 260), (665, 710))):
        bx, spin = C.bullet_pose(float(f))
        bul.location, bul.rotation_euler = (bx, 0.0, 0.0), (spin, 0.0, 0.0)
        bul.keyframe_insert("location", frame=f)
        bul.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(bul, interp="LINEAR", data_paths=("location", "rotation_euler"))
    return cas, bul

def _build_brand_engraving(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """3D diegetic steel engraving `GOYAL S MO • .50` flush on lower receiver cheek (ZERO 2D overlay)."""
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True)
                 for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    cu = bpy.data.curves.new("Engraving_GoyalSMo_Curve", "FONT")
    cu.body, cu.size, cu.extrude, cu.bevel_depth, cu.bevel_resolution = C.ENGRAVING_TEXT, 0.0044, 0.00026, 0.00005, 2
    cu.align_x, cu.align_y, cu.space_character = "CENTER", "CENTER", 1.07
    if font is not None:
        cu.font = font
    obj = bpy.data.objects.new("Engraving_GoyalSMo", cu)
    obj.location, obj.rotation_euler, obj.parent = (C.ENGRAVING_POS[0], -0.01975, -0.0120), Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), parent
    _set_mat(obj, _mat(mats, "brand_white"))
    col.objects.link(obj)
    return obj

def build_hero_sniper(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build real Blendkit M40, Crystal-Sapphire Rifled Barrel, Dual-Baffle Brake, Firing Pin & `.50 BMG`."""
    hero_root = _make_empty("Hero_Sniper_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    bk_root, m40_parts = _load_and_prep_m40(col, mats, hero_root)
    rec_collars = _build_receiver_and_collars(col, mats, hero_root)
    barrel_sleeve, rifling_lands = _build_crystal_rifled_barrel(col, mats, hero_root)
    muzzle_brake = _build_muzzle_brake(col, mats, hero_root)
    bolt, firing_pin = _build_breech_bolt_and_pin(col, mats, hero_root)
    casing, bullet = _load_and_animate_cart50(col, mats, hero_root)
    engraving = _build_brand_engraving(col, mats, hero_root)
    return {
        "root": hero_root, "bk_root": bk_root, "m40_parts": m40_parts, "receiver": rec_collars[0],
        "collars": rec_collars[1], "crystal_barrel": barrel_sleeve, "rifling_lands": rifling_lands,
        "muzzle_brake": muzzle_brake, "breech_bolt": bolt, "firing_pin": firing_pin,
        "casing": casing, "bullet": bullet, "engraving": engraving,
    }
