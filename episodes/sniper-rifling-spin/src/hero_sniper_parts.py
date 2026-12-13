"""hero_sniper_parts.py — CNC Open Half-Cutaway Barrel, Clipped Rifling Lands, Match Trigger, Cutaway Bolt/Pin & `.50 BMG`."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix  # type: ignore[import-not-found]

import cc0_assets as cc0
import sniper_contract as C
import studio_animation as SA

_BARREL_R_OUT, _BARREL_R_IN = 0.0148, 0.00685
_LAND_R_BASE, _LAND_R_CREST = 0.00688, 0.00626
_CUT_A0, _CUT_A1 = math.radians(-102.0), math.radians(104.0)
_CUT_X0, _CUT_X1 = C.BARREL_START_X + 0.014, C.BARREL_END_X - 0.014
_RIFLING_STEPS = 240
_RAD_PER_M = (2.0 * math.pi * C.RIFLING_TURNS) / C.BARREL_LEN


def mat_get(mats: dict[str, Any], key: str, fallback: str = "steel_machined") -> Any:
    return mats.get(key) or mats.get(fallback)


def mesh_bounds(mesh: Any) -> tuple[float, float, float, float, float, float]:
    xs, ys, zs = ([v.co[i] for v in mesh.vertices] for i in range(3))
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def finish_bm(
    name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None,
    bevel: float = 0.0, split_deg: float = 0.0, shadow: bool = True,
    silver_bevel_idx: int = -1,
) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(34.0)]
        if sharp:
            res = bmesh.ops.bevel(
                bm, geom=sharp, offset=bevel, offset_type="OFFSET",
                segments=2, profile=0.5, affect="EDGES", clamp_overlap=True,
            )
            if silver_bevel_idx >= 0:
                for f in res.get("faces", ()):
                    if any(ef.material_index == silver_bevel_idx for e in f.edges for ef in e.link_faces if ef is not f):
                        f.material_index = silver_bevel_idx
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


def revolve_profile(
    bm: Any, prof: list[tuple[float, float]], segs: int = 48,
    arc: tuple[float, float] | None = None,
    seg_mats: tuple[int, ...] | None = None, cap_mat: int = 0,
) -> None:
    """Revolve closed 2D `(x, r)` profile around +X with optional per-segment & cutaway-cap material indices."""
    m = len(prof)
    a0, a1, closed = (0.0, 2.0 * math.pi, True) if arc is None else (arc[0], arc[1], False)
    n_r = segs if closed else segs + 1
    rings = [
        [bm.verts.new((x, r * math.cos(a0 + (a1 - a0) * k / segs), r * math.sin(a0 + (a1 - a0) * k / segs)))
         for x, r in prof]
        for k in range(n_r)
    ]
    for k in range(segs):
        r0, r1 = rings[k], rings[(k + 1) % segs if closed else k + 1]
        for j in range(m):
            fc = bm.faces.new((r0[j], r1[j], r1[(j + 1) % m], r0[(j + 1) % m]))
            if seg_mats is not None:
                fc.material_index = seg_mats[j % len(seg_mats)]
    if not closed:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f1 = bm.faces.new(rings[-1])
        f0.material_index = cap_mat
        f1.material_index = cap_mat


def build_cutaway_rifled_barrel(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """CNC-milled open half-cutaway dark gunmetal barrel + silver cut rims + 6 clipped broached spiral lands."""
    x0, x1 = C.BARREL_START_X, C.BARREL_END_X
    r_o, r_i = _BARREL_R_OUT, _BARREL_R_IN
    bm = bmesh.new()
    # Solid 360deg end shoulders (`14mm` each) meeting breech & muzzle collars cleanly
    revolve_profile(bm, [(x0, r_o), (_CUT_X0, r_o), (_CUT_X0, r_i), (x0, r_i)], segs=48, seg_mats=(0, 1, 2, 0))
    revolve_profile(bm, [(_CUT_X1, r_o), (x1, r_o), (x1, r_i), (_CUT_X1, r_i)], segs=48, seg_mats=(0, 0, 2, 1))
    # Wide-open half-cutaway dark gunmetal barrel (`-102deg..+104deg` solid back half, 154deg camera window)
    revolve_profile(
        bm, [(_CUT_X0, r_o), (_CUT_X1, r_o), (_CUT_X1, r_i), (_CUT_X0, r_i)],
        segs=44, arc=(_CUT_A0, _CUT_A1), seg_mats=(0, 1, 2, 1), cap_mat=1,
    )
    barrel_mats = (mat_get(mats, "steel_machined"), mat_get(mats, "cutaway_silver"), mat_get(mats, "bore_steel"))
    barrel = finish_bm(
        "Hero_Cutaway_Steel_Barrel", bm, barrel_mats, col, parent,
        bevel=0.00042, split_deg=34.0, shadow=True, silver_bevel_idx=1,
    )

    # 6 broached chrome-steel helical rifling lands clipped cleanly to the solid barrel wall (ZERO floating wires!)
    bm_rif = bmesh.new()
    d_base, d_crest = 0.145, 0.092
    for land_i in range(C.RIFLING_LANDS):
        phi0 = land_i * (2.0 * math.pi / C.RIFLING_LANDS)
        run: list[list[Any]] = []

        def _flush_run(rlist: list[list[Any]]) -> None:
            if len(rlist) < 2:
                return
            for idx in range(len(rlist) - 1):
                for j in range(4):
                    fc = bm_rif.faces.new((rlist[idx][j], rlist[idx + 1][j], rlist[idx + 1][(j + 1) % 4], rlist[idx][(j + 1) % 4]))
                    fc.material_index = 0
            c0 = bm_rif.faces.new(list(reversed(rlist[0])))
            c1 = bm_rif.faces.new(rlist[-1])
            c0.material_index = 1
            c1.material_index = 1

        for s in range(_RIFLING_STEPS + 1):
            x = x0 + (s / float(_RIFLING_STEPS)) * C.BARREL_LEN
            ang = phi0 + _RAD_PER_M * (x - x0)
            ang_w = ((ang + math.pi) % (2.0 * math.pi)) - math.pi
            in_collar = (x <= _CUT_X0 + 0.001) or (x >= _CUT_X1 - 0.001)
            in_solid = in_collar or (_CUT_A0 + 0.015 <= ang_w <= _CUT_A1 - 0.015)
            if in_solid:
                if in_collar:
                    a_pts = (ang - d_base, ang - d_crest, ang + d_crest, ang + d_base)
                else:
                    a_pts = tuple(C.clamp(ang_w + da, _CUT_A0, _CUT_A1) for da in (-d_base, -d_crest, d_crest, d_base))
                run.append([
                    bm_rif.verts.new((x, r * math.cos(a), r * math.sin(a)))
                    for r, a in ((_LAND_R_BASE, a_pts[0]), (_LAND_R_CREST, a_pts[1]),
                                 (_LAND_R_CREST, a_pts[2]), (_LAND_R_BASE, a_pts[3]))
                ])
            else:
                _flush_run(run)
                run = []
        _flush_run(run)

    land_mats = (mat_get(mats, "rifling_land_glow"), mat_get(mats, "cutaway_silver"))
    lands = finish_bm("Hero_Helical_Rifling_Lands", bm_rif, land_mats, col, parent, split_deg=28.0, shadow=False)
    return barrel, lands


def build_trigger_and_firing_pin(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any, Any, Any]:
    """Machined cutaway breech bolt, coiled striker spring, glowing chrome firing pin & animated match trigger."""
    bm_bolt = bmesh.new()
    revolve_profile(
        bm_bolt, [(-0.286, 0.0102), (-0.248, 0.0102), (-0.248, 0.0046), (-0.286, 0.0046)],
        segs=36, arc=(math.radians(-105.0), math.radians(108.0)), seg_mats=(0, 1, 0, 1), cap_mat=1,
    )
    bolt = finish_bm(
        "Hero_Breech_Bolt", bm_bolt, (mat_get(mats, "steel_machined"), mat_get(mats, "cutaway_silver")),
        col, parent, bevel=0.00028, split_deg=35.0, silver_bevel_idx=1,
    )

    # Real 3D coiled chrome striker spring (`10` coils) decompressing forward with the firing pin (`f=20..32`)
    bm_sp = bmesh.new()
    n_s, n_c, turns = 120, 8, 9.5
    r_hel, r_w, sp_len = 0.0033, 0.00046, 0.023
    sp_rings: list[list[Any]] = []
    for i in range(n_s + 1):
        u = i / float(n_s)
        th = 2.0 * math.pi * turns * u
        cx, cy, cz = sp_len * u, r_hel * math.cos(th), r_hel * math.sin(th)
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(n_c):
            ph = 2.0 * math.pi * j / n_c
            dr, dx = r_w * math.cos(ph), r_w * math.sin(ph)
            ring.append(bm_sp.verts.new((cx + dx, cy + dr * ct, cz + dr * st)))
        sp_rings.append(ring)
    for i in range(n_s):
        for j in range(n_c):
            jn = (j + 1) % n_c
            bm_sp.faces.new((sp_rings[i][j], sp_rings[i + 1][j], sp_rings[i + 1][jn], sp_rings[i][jn]))
    spring = finish_bm("Hero_Striker_Spring", bm_sp, mat_get(mats, "cutaway_silver"), col, parent, shadow=False)
    spring.location = (-0.285, 0.0, 0.0)
    for f in sorted({1, 20, 24, 28, 32, 36, C.TOTAL_FRAMES}):
        sx = (sp_len + C.pin_offset_x(float(f))) / sp_len
        spring.scale = (sx, 1.0, 1.0)
        spring.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(spring, interp="LINEAR", data_paths=("scale",))

    # Mirror-chrome stepped firing pin with vivid glowing amber-gold diegetic pulse snapping into primer at f=32
    bm_pin = bmesh.new()
    revolve_profile(
        bm_pin,
        [(-0.286, 0.0028), (-0.264, 0.0028), (-0.261, 0.0020), (-0.258, 0.0013),
         (-0.256, 0.00055), (-0.256, 0.00006), (-0.286, 0.00006)],
        segs=28,
    )
    pin = finish_bm("Hero_Firing_Pin", bm_pin, mat_get(mats, "firing_pin_chrome"), col, parent, bevel=0.00012, split_deg=40.0)
    for f in sorted(set(range(1, 56, 2)) | {1, 20, 26, 30, 32, 34, 38, C.TOTAL_FRAMES}):
        pin.location = (C.pin_offset_x(float(f)), 0.0, 0.0)
        pin.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(pin, interp="LINEAR", data_paths=("location",))

    # Curved CNC-machined match trigger shoe & pivot pin squeezing visibly rearward right before f=32 (`pin_strike`)
    bm_tr = bmesh.new()
    pts = [(0.0028 * math.sin(math.pi * (i / 14.0)) - 0.0018 * (i / 14.0), -0.0245 * (i / 14.0)) for i in range(15)]
    tr_rings = []
    for x_c, z_c in pts:
        w, th = 0.0027, 0.0021
        tr_rings.append([
            bm_tr.verts.new((x_c - th, -w, z_c)), bm_tr.verts.new((x_c + th, -w, z_c)),
            bm_tr.verts.new((x_c + th, w, z_c)), bm_tr.verts.new((x_c - th, w, z_c)),
        ])
    for i in range(len(tr_rings) - 1):
        for j in range(4):
            jn = (j + 1) % 4
            bm_tr.faces.new((tr_rings[i][j], tr_rings[i][jn], tr_rings[i + 1][jn], tr_rings[i + 1][j]))
    bm_tr.faces.new(list(reversed(tr_rings[0])))
    bm_tr.faces.new(tr_rings[-1])
    bmesh.ops.create_cone(
        bm_tr, cap_ends=True, segments=16, radius1=0.0018, radius2=0.0018, depth=0.0082,
        matrix=Matrix.Rotation(math.radians(90.0), 4, "X"),
    )
    trigger = finish_bm("Hero_Match_Trigger", bm_tr, mat_get(mats, "trigger_chrome"), col, parent, bevel=0.00030, split_deg=40.0)
    trigger.location = (-0.1515, 0.0, -0.0562)
    for f in sorted(set(range(1, 44, 2)) | {1, 8, 16, 18, 24, 30, 32, 60, 140, 220, C.TOTAL_FRAMES}):
        stage1 = 0.45 * C.smoothstep(1.0, 16.0, float(f))
        stage2 = 0.55 * C.smoothstep(14.0, 31.0, float(f))
        pull = (stage1 + stage2) * (1.0 - C.smoothstep(140.0, 215.0, float(f)))
        trigger.rotation_euler = (0.0, math.radians(26.0 * pull), 0.0)
        trigger.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(trigger, interp="LINEAR", data_paths=("rotation_euler",))
    return bolt, spring, pin, trigger


def load_and_animate_cart50(col: Any, mats: dict[str, Any], rifle_parent: Any, world_parent: Any) -> tuple[Any, Any, Any]:
    """Load Blendkit `.50 BMG`, slice clean `-Y` cutaway casing window + primer cup & animate zero-slip bullet."""
    c_root = cc0.load_blendkit_model(C.ASSET_IDS["cart50_blendkit_id"], root_name="_Tmp_Cart50_Root", collection=col, ground_z0=False)
    bpy.context.view_layer.update()
    parts = {o.name.lower(): o for o in c_root.children_recursive if o.type == "MESH"}
    cas = next((o for k, o in parts.items() if "cas" in k), None)
    bul = next((o for k, o in parts.items() if "bul" in k), None)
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

    cx0, cx1, _, _, _, _ = mesh_bounds(cas.data)
    c_sx = 0.074 / max(1e-5, cx1 - cx0)
    cas.data.transform(Matrix.Translation((C.PRIMER_X - cx0 * c_sx, 0.0, 0.0)) @ Matrix.Diagonal((c_sx, 1.0, 1.0, 1.0)))
    # Slice precision `-Y` longitudinal cutaway window into brass casing so granular powder ignition shines through!
    bm_cas = bmesh.new()
    bm_cas.from_mesh(cas.data)
    del_f = [f for f in bm_cas.faces
             if (-0.2435 < f.calc_center_median().x < -0.1815
                 and f.calc_center_median().y < -0.0022
                 and abs(f.calc_center_median().z) < 0.0074)]
    if del_f:
        bmesh.ops.delete(bm_cas, geom=del_f, context="FACES")
    cas_me = bpy.data.meshes.new("Hero_Casing_50BMG_Mesh")
    cas_me.materials.append(mat_get(mats, "brass_casing"))
    cas_me.materials.append(mat_get(mats, "brass_cut_rim", "brass_casing"))
    bm_cas.to_mesh(cas_me)
    bm_cas.free()
    cas_me.update()
    cas.data = cas_me
    sol = cas.modifiers.new("Cutaway_Wall", "SOLIDIFY")
    sol.thickness, sol.offset, sol.use_rim, sol.material_offset_rim = 0.0012, -1.0, True, 1
    cas.name, cas.parent = "Hero_Casing_50BMG", rifle_parent

    # Recessed copper `.50` Primer Cup right at X=-0.248 (half-cutaway revealing flash hole)
    bm_pr = bmesh.new()
    revolve_profile(
        bm_pr, [(-0.2485, 0.0040), (-0.2430, 0.0040), (-0.2430, 0.0014), (-0.2485, 0.0014)],
        segs=24, arc=(math.radians(-105.0), math.radians(105.0)),
    )
    primer = finish_bm("Hero_Primer_Cup", bm_pr, mat_get(mats, "copper_engraved"), col, rifle_parent, bevel=0.00012)

    # World-locked spinning `.50 BMG` copper bullet + crisp engraved helical grip bands
    bx0, bx1, _, _, _, _ = mesh_bounds(bul.data)
    bul.data.transform(Matrix.Translation((-0.5 * (bx0 + bx1), 0.0, 0.0)))
    bul.data.update()
    bul.name, bul.parent, bul.rotation_mode = "Hero_Bullet_50BMG", world_parent, "XYZ"
    c_mat = mat_get(mats, "copper_bullet")
    if not bul.data.materials:
        bul.data.materials.append(c_mat)
    else:
        for i in range(len(bul.data.materials)):
            bul.data.materials[i] = c_mat

    bm_g = bmesh.new()
    for i in range(C.RIFLING_LANDS):
        phi0 = i * (2.0 * math.pi / C.RIFLING_LANDS)
        rings = []
        for s in range(19):
            u = s / 18.0
            sx = -0.0176 + 0.0208 * u
            taper = max(0.0, math.sin(math.pi * max(0.02, min(0.98, u)))) ** 0.32
            r_hi = 0.00646 + 0.00014 * taper
            ang = phi0 + _RAD_PER_M * (0.0208 * u)
            rings.append([
                bm_g.verts.new((sx, r * math.cos(th), r * math.sin(th)))
                for r, th in ((0.00638, ang - 0.082), (r_hi, ang - 0.048),
                              (r_hi, ang + 0.048), (0.00638, ang + 0.082))
            ])
        for s in range(18):
            for j in range(4):
                bm_g.faces.new((rings[s][j], rings[s + 1][j], rings[s + 1][(j + 1) % 4], rings[s][(j + 1) % 4]))
        bm_g.faces.new(list(reversed(rings[0])))
        bm_g.faces.new(rings[-1])
    finish_bm("Hero_Bullet_Grip_Bands", bm_g, mat_get(mats, "copper_engraved", "copper_bullet"), col, bul, split_deg=32.0)

    for f in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=4, dense_windows=((34, 70), (225, 260), (665, 710))):
        bx, spin = C.bullet_pose(float(f))
        bul.location, bul.rotation_euler = (bx, 0.0, 0.0), (spin, 0.0, 0.0)
        bul.keyframe_insert("location", frame=f)
        bul.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(bul, interp="LINEAR", data_paths=("location", "rotation_euler"))
    return cas, primer, bul
