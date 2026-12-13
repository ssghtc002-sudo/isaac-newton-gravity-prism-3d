"""hero_sniper.py — Real Blendkit M40 Sniper Rifle, CNC Open-Cutaway Rifled Barrel, Recoil & `.50 BMG` (<= 240 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_sniper_parts as HP
import sniper_contract as C
import studio_animation as SA

# Verified Blendkit M40 native bounds: muzzle at Y=-0.5737, butt at Y=+0.5737, bore at (X=+0.0060, Z=+0.0590).
_SNIPER_CANON_MAT = Matrix(((0.0, -1.0, 0.0, 0.0440), (1.0, 0.0, 0.0, -0.0060), (0.0, 0.0, 1.0, -0.0590), (0.0, 0.0, 0.0, 1.0)))
_BARREL_R_OUT = HP._BARREL_R_OUT


def _set_mat(obj: Any, mat: Any) -> None:
    """Explicitly overwrite ALL material slots (DATA-linked, poly index 0) so ZERO Blendkit mats survive."""
    if mat is None or obj.type not in ("MESH", "FONT", "CURVE"):
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat
    for slot in obj.material_slots:
        slot.link = "DATA"
        slot.material = mat
    if obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.material_index = 0


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent = "PLAIN_AXES", 0.025, loc, parent
    col.objects.link(emp)
    return emp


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
        x0, x1, y0, y1, z0, z1 = HP.mesh_bounds(sh.data)
        # Strip raw Blendkit barrel, inner receiver stub & static trigger blade (replaced by animated Hero_Match_Trigger)
        is_raw_barrel = (x1 > 0.35 and -0.020 < z0 and z1 < 0.020)
        is_raw_rec = (x0 > -0.180 and x1 < 0.010 and -0.012 < z0 and z1 < 0.012 and y0 > -0.012)
        is_static_trig = (x0 > -0.168 and x1 < -0.138 and abs(y1 - y0) < 0.005 and z0 < -0.072 and z1 < -0.052)
        if is_raw_barrel or is_raw_rec or is_static_trig:
            bpy.data.objects.remove(sh, do_unlink=True)
            continue

        if z0 > 0.008:
            sh.data.transform(Matrix.Translation((-0.088, 0.0, 0.0074)))
            sh.name = f"Sniper_Scope_{idx:02d}"
            _set_mat(sh, HP.mat_get(mats, "scope_lens_emerald") if (x1 - x0) < 0.004 else HP.mat_get(mats, "steel_machined"))
        elif y0 < -0.020 and z0 < 0.008:
            sh.data.transform(Matrix.Translation((-0.100, 0.0, 0.0)))
            sh.name = f"Sniper_BoltHandle_{idx:02d}"
            _set_mat(sh, HP.mat_get(mats, "steel_machined"))
        elif z0 < -0.080 and x1 > 0.0:
            for v in sh.data.vertices:
                if v.co.x > -0.270:
                    r_bed = C.lerp(0.0182, 0.0154, C.smoothstep(-0.155, -0.125, v.co.x))
                    ay = abs(v.co.y)
                    z_lim = -math.sqrt(max(0.0, r_bed * r_bed - ay * ay)) if ay < r_bed else -0.0095
                    z_lim = min(z_lim, -0.0095)
                    if v.co.z > z_lim:
                        v.co.z = C.lerp(v.co.z, z_lim, C.smoothstep(-0.270, -0.235, v.co.x))
            sh.name = "Sniper_Chassis_Stock"
            _set_mat(sh, HP.mat_get(mats, "rifle_chassis"))
        else:
            sh.name = f"Sniper_Hardware_{idx:02d}"
            _set_mat(sh, HP.mat_get(mats, "rifle_chassis") if x0 < -0.48 else HP.mat_get(mats, "steel_machined"))
        sh.data.update()
        sh.parent = bk_root
        kept.append(sh)
    return bk_root, kept


def _build_receiver_and_collars(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Cutaway CNC steel receiver (`-Y` window with polished silver milled edge), scope rail & barrel collars."""
    r_rec, r_in = C.BARREL_OUTER_R, 0.0124
    bm_rec = bmesh.new()
    HP.revolve_profile(
        bm_rec, [(-0.286, r_rec), (-0.152, r_rec), (-0.152, r_in), (-0.286, r_in)],
        segs=40, arc=(math.radians(-136.0), math.radians(130.0)), seg_mats=(0, 1, 0, 1), cap_mat=1,
    )
    bmesh.ops.create_cube(bm_rec, size=1.0, matrix=Matrix.Translation((-0.163, 0.0, 0.0168)) @ Matrix.Diagonal((0.190, 0.0210, 0.0032, 1.0)))
    bmesh.ops.create_cube(bm_rec, size=1.0, matrix=Matrix.Translation((-0.155, -0.0165, -0.0120)) @ Matrix.Diagonal((0.078, 0.0062, 0.0074, 1.0)))
    rec = HP.finish_bm(
        "Sniper_Cutaway_Receiver", bm_rec, (HP.mat_get(mats, "steel_machined"), HP.mat_get(mats, "cutaway_silver")),
        col, parent, bevel=0.00035, split_deg=36.0, silver_bevel_idx=1,
    )

    bm_col = bmesh.new()
    HP.revolve_profile(
        bm_col, [(-0.154, r_rec), (-0.135, r_rec), (-0.130, _BARREL_R_OUT + 0.0005), (-0.130, _BARREL_R_OUT - 0.0001),
                 (-0.140, _BARREL_R_OUT - 0.0001), (-0.140, r_in), (-0.154, r_in)], segs=48,
    )
    HP.revolve_profile(
        bm_col, [(0.548, _BARREL_R_OUT + 0.0004), (0.551, 0.0168), (0.562, 0.0168), (0.562, _BARREL_R_OUT - 0.0002),
                 (0.548, _BARREL_R_OUT - 0.0002)], segs=48,
    )
    collars = HP.finish_bm("Sniper_Barrel_Collars", bm_col, HP.mat_get(mats, "steel_machined"), col, parent, bevel=0.00025, split_deg=35.0)
    return [rec, collars]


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
    return HP.finish_bm("Hero_DualBaffle_Muzzle_Brake", bm, HP.mat_get(mats, "muzzle_brake_steel"), col, parent, bevel=0.00045, split_deg=36.0)


def _animate_rifle_recoil(hero_root: Any) -> None:
    """Crisp damped-spring `.50 BMG` recoil kick starting at `muzzle_exit=680` (bullet dead-centered at f=685)."""
    hero_root.rotation_mode = "XYZ"
    kfs = sorted({1, 38, 678, 680, *range(682, 770, 2), C.TOTAL_FRAMES})
    for f in kfs:
        u = float(f - 680)
        if u <= 0.0 or f > 768:
            kick = 0.0
        else:
            # Smooth physical inertia ramp (~2.5mm at f=685 so bullet exits dead-center, peaking ~f=702)
            t = u / 22.0
            kick = (t ** 3) * math.exp(3.0 * (1.0 - t)) * (1.0 - C.smoothstep(742.0, 768.0, float(f)))
            kick = C.clamp(kick, 0.0, 1.0)
        dx = -0.0110 * kick
        climb_rad = math.radians(1.15 * kick)
        dz = 0.46 * math.sin(climb_rad)
        hero_root.location = (dx, 0.0, dz)
        hero_root.rotation_euler = (0.0, -climb_rad, 0.0)
        hero_root.keyframe_insert("location", frame=f)
        hero_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(hero_root, interp="LINEAR", data_paths=("location", "rotation_euler"))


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
    _set_mat(obj, HP.mat_get(mats, "brand_white"))
    col.objects.link(obj)
    return obj


def build_hero_sniper(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build real Blendkit M40, CNC Open-Cutaway Rifled Barrel, Animated Trigger/Pin, Recoil & `.50 BMG`."""
    world_hero = local_roots.get("hero")
    hero_root = _make_empty("Hero_Sniper_Root", (0.0, 0.0, 0.0), col, parent=world_hero)
    bk_root, m40_parts = _load_and_prep_m40(col, mats, hero_root)
    rec_collars = _build_receiver_and_collars(col, mats, hero_root)
    barrel_sleeve, rifling_lands = HP.build_cutaway_rifled_barrel(col, mats, hero_root)
    muzzle_brake = _build_muzzle_brake(col, mats, hero_root)
    bolt, spring, firing_pin, trigger = HP.build_trigger_and_firing_pin(col, mats, hero_root)
    casing, primer, bullet = HP.load_and_animate_cart50(col, mats, hero_root, world_hero)
    engraving = _build_brand_engraving(col, mats, hero_root)
    _animate_rifle_recoil(hero_root)
    local_roots["rifle_recoil"] = hero_root
    # Purge orphan Blendkit meshes & materials so ZERO pale/default Blendkit materials remain in bpy.data
    for me in [m for m in bpy.data.meshes if m.users == 0]:
        bpy.data.meshes.remove(me)
    for mt in [m for m in bpy.data.materials if m.users == 0 and not m.name.startswith("Mat_")]:
        bpy.data.materials.remove(mt)
    return {
        "root": hero_root, "bk_root": bk_root, "m40_parts": m40_parts, "receiver": rec_collars[0],
        "collars": rec_collars[1], "crystal_barrel": barrel_sleeve, "rifling_lands": rifling_lands,
        "muzzle_brake": muzzle_brake, "breech_bolt": bolt, "striker_spring": spring,
        "firing_pin": firing_pin, "trigger": trigger, "casing": casing, "primer": primer,
        "bullet": bullet, "engraving": engraving,
    }
