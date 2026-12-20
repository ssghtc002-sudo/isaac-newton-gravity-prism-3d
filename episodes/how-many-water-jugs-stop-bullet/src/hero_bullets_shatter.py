"""hero_bullets_shatter.py — Sleek 5.56mm Spitzer, 6-Petal Peeled Mushroom 9mm + Silver Lead Core & Bright Shatter Shards (<= 315 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import waterjugs_contract as C  # noqa: E402


def _build_lathe_projectile(
    name: str, profile_xr: list[tuple[float, float]], n_seg: int,
    mat_copper: Any, mat_lead: Any, col: Any, parent: Any,
    rifling_band: tuple[float, float], cannelure_band: tuple[float, float],
) -> Any:
    """Build smooth 48-seg fired projectile oriented along +X with subtle rifling land grooves & fine knurled cannelure."""
    bm = bmesh.new()
    v_rings: list[list[Any]] = []
    for x, r in profile_xr:
        in_rifle = rifling_band[0] <= x <= rifling_band[1]
        in_cann = cannelure_band[0] <= x <= cannelure_band[1]
        ring = []
        for i in range(n_seg):
            th = (2.0 * math.pi * i) / n_seg
            rr = r
            if in_cann:
                rr *= 1.0 - 0.016 * (0.5 + 0.5 * math.cos(24.0 * th))
            elif in_rifle:
                rr *= 1.0 - 0.014 * max(0.0, math.sin(6.0 * th + x * 46.0))
            ring.append(bm.verts.new((x, rr * math.cos(th), rr * math.sin(th))))
        v_rings.append(ring)

    for k in range(len(v_rings) - 1):
        r0, r1 = v_rings[k], v_rings[k + 1]
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index, f.smooth = 0, True

    c_base = bm.verts.new((profile_xr[0][0], 0.0, 0.0))
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        f = bm.faces.new((c_base, v_rings[0][ni], v_rings[0][i]))
        f.material_index, f.smooth = 1, False

    c_tip = bm.verts.new((profile_xr[-1][0] + 0.0003, 0.0, 0.0))
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        f = bm.faces.new((c_tip, v_rings[-1][i], v_rings[-1][ni]))
        f.material_index, f.smooth = 0, True

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat_copper)
    mesh.materials.append(mat_lead)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_556_rifle_bullet(col: Any, mats: dict[str, Any], root_556: Any) -> Any:
    """Sleek authentic 5.56x45mm boat-tail spire-point FMJ (ZERO peanut waist, fine knurled cannelure, satin copper)."""
    L, R = C.B556_LEN, C.B556_RADIUS
    profile = [
        (-L * 1.000, R * 0.80), (-L * 0.865, R * 0.995), (-L * 0.650, R * 1.000),
        (-L * 0.625, R * 0.984), (-L * 0.595, R * 0.984), (-L * 0.575, R * 1.000),
        (-L * 0.480, R * 0.995), (-L * 0.370, R * 0.915), (-L * 0.255, R * 0.740),
        (-L * 0.145, R * 0.495), (-L * 0.055, R * 0.225), (-L * 0.004, R * 0.038),
    ]
    obj = _build_lathe_projectile(
        "Hero_Bullet_556_Spitzer", profile, 48, mats["copper_556"], mats["lead_core"],
        col, root_556, rifling_band=(-L * 0.85, -L * 0.49), cannelure_band=(-L * 0.628, -L * 0.592),
    )

    key_frames = sorted(set(
        list(range(1, C.EV["rifle_shatter"] + 1, 5))
        + [1, 36, 118, 150, 151, 185, 340, 355, 384, 385, 564, 576, 583, 586, 592, 618, 619, 680, 760, 780, 910, C.EV["rifle_shatter"] - 1, C.EV["rifle_shatter"]]
    ))
    for fi in key_frames:
        p = C.rifle_bullet_pose(float(fi))
        root_556.location = Vector((p["x"], p["y"], p["z"]))
        root_556.rotation_euler = Euler((0.0, math.radians(p["pitch_deg"]), math.radians(p["yaw_deg"])), "XYZ")
        root_556.keyframe_insert("location", frame=fi)
        root_556.keyframe_insert("rotation_euler", frame=fi)
        obj.rotation_euler = Euler((fi * 0.36, 0.0, 0.0), "XYZ")
        obj.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(root_556, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(obj, [(1, C.EV["rifle_shatter"] - 1)], total_frames=C.TOTAL_FRAMES)
    return obj


def _build_9mm_mushroom_flower(col: Any, mats: dict[str, Any], root_9mm: Any) -> tuple[Any, Any, Any]:
    """Unmistakable 6-petal peeled gleaming copper mushroom + bright silver-lead face + focused specular glint (`f>=940`)!"""
    R, L = C.B9MM_RADIUS, C.B9MM_LEN
    # 1. Six discrete deeply-separated curled satin-copper petals fanning radially around nose
    bm_p = bmesh.new()
    for p_i in range(6):
        ang0 = (p_i * 2.0 * math.pi / 6.0) + 0.26
        nu, nv = 5, 8
        grid = []
        for iv in range(nv + 1):
            v = iv / float(nv)  # 0 at lead-core rim, 1 at curled-back copper petal tip
            r_cur = R * (0.64 + 1.72 * math.sin(0.5 * math.pi * (v ** 0.82)))
            x_cur = -L * 0.10 - L * 0.44 * (v ** 1.60) + 0.0032 * math.sin(math.pi * v)
            w_ang = 0.29 * (1.0 - 0.28 * (v ** 1.35))  # Crisp sunlit gaps between all 6 petals!
            row = []
            for iu in range(nu + 1):
                u = (iu / float(nu)) - 0.5
                th = ang0 + u * w_ang * 2.0
                cup = 0.0018 * (1.0 - 4.0 * u * u) * v
                row.append(bm_p.verts.new((x_cur + cup, r_cur * math.cos(th), r_cur * math.sin(th))))
            grid.append(row)
        for iv in range(nv):
            for iu in range(nu):
                f_bm = bm_p.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
                f_bm.material_index, f_bm.smooth = 0, True
    bmesh.ops.solidify(bm_p, geom=list(bm_p.faces), thickness=0.0028)
    for f_bm in bm_p.faces:
        f_bm.material_index, f_bm.smooth = 0, True
    bmesh.ops.recalc_face_normals(bm_p, faces=list(bm_p.faces))
    m_pet = bpy.data.meshes.new("Hero_Bullet_9mm_MushroomPetals_Mesh")
    m_pet.materials.append(mats["copper_9mm_petal"])
    bm_p.to_mesh(m_pet)
    bm_p.free()
    pet_obj = bpy.data.objects.new("Hero_Bullet_9mm_MushroomPetals", m_pet)
    pet_obj.parent = root_9mm
    col.objects.link(pet_obj)

    # 2. Bright flattened metallic silver-lead core face protruding cleanly at mushroom center!
    bm_l = bmesh.new()
    n_seg, n_rings = 32, 6
    v_rings = []
    for k in range(n_rings):
        u = k / float(n_rings - 1)
        r_c = R * (1.30 * u)
        x_c = -L * 0.03 - L * 0.12 * (u ** 1.75)
        ring = []
        for i in range(n_seg):
            th = (2.0 * math.pi * i) / n_seg
            peen = 1.0 + 0.05 * math.cos(6.0 * th) * u
            ring.append(bm_l.verts.new((x_c + 0.0008 * math.sin(6.0 * th) * u, r_c * peen * math.cos(th), r_c * peen * math.sin(th))))
        v_rings.append(ring)
    c_nose = bm_l.verts.new((-L * 0.015, 0.0, 0.0))
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        bm_l.faces.new((c_nose, v_rings[1][i], v_rings[1][ni])).smooth = True
    for k in range(1, n_rings - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm_l.faces.new((v_rings[k][i], v_rings[k][ni], v_rings[k + 1][ni], v_rings[k + 1][i])).smooth = True
    bmesh.ops.recalc_face_normals(bm_l, faces=list(bm_l.faces))
    m_lead = bpy.data.meshes.new("Hero_Bullet_9mm_LeadFace_Mesh")
    m_lead.materials.append(mats["lead_9mm_face"])
    bm_l.to_mesh(m_lead)
    bm_l.free()
    lead_obj = bpy.data.objects.new("Hero_Bullet_9mm_LeadFace", m_lead)
    lead_obj.parent = root_9mm
    col.objects.link(lead_obj)

    for obj in (pet_obj, lead_obj):
        SA.keyframe_visibility(obj, [(540, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        for fi in (540, 620, 760, 910, 1035, 1158, 1245, 1340, 1410, C.TOTAL_FRAMES):
            m = C.pistol_bullet_pose(float(fi))["mush"]
            sc_r = C.lerp(0.18, 1.28, m ** 0.65)
            sc_x = C.lerp(0.25, 1.10, m ** 0.72)
            obj.scale = (sc_x, sc_r, sc_r)
            obj.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED")

    # 3. Focused sunlit metallic glint light aimed onto mushroom face (`energy=0` for f<=920 -> ZERO locked-frame impact!)
    ld = bpy.data.lights.new("Key_9mmMushroomGlint", type="POINT")
    ld.shadow_soft_size, ld.color, ld.energy = 0.050, (1.00, 0.95, 0.86), 0.0
    glint_o = bpy.data.objects.new("Key_9mmMushroomGlint", ld)
    glint_o.parent = root_9mm
    glint_o.location = Vector((0.068, -0.052, 0.048))
    glint_o.visible_camera = False
    glint_o.visible_transmission = False
    col.objects.link(glint_o)
    for fi, en in ((1, 0.0), (920, 0.0), (955, 7.5), (1035, 9.5), (1245, 10.5), (1410, 12.5), (C.TOTAL_FRAMES, 12.5)):
        ld.energy = en
        ld.keyframe_insert("energy", frame=fi)
    SA.set_fcurve_interp(ld, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return pet_obj, lead_obj, glint_o


def _build_9mm_pistol_bullet(col: Any, mats: dict[str, Any], root_9mm: Any) -> dict[str, Any]:
    """Authentic rounded 9mm FMJ copper slug + 6-petal peeled copper mushroom & bright silver-lead face."""
    L, R = C.B9MM_LEN, C.B9MM_RADIUS
    profile = [
        (-L * 1.000, R * 0.95), (-L * 0.910, R * 1.00), (-L * 0.620, R * 1.00),
        (-L * 0.595, R * 0.986), (-L * 0.565, R * 0.986), (-L * 0.545, R * 1.00),
        (-L * 0.420, R * 0.98), (-L * 0.280, R * 0.88), (-L * 0.160, R * 0.70),
        (-L * 0.070, R * 0.46), (-L * 0.018, R * 0.22), (-L * 0.002, R * 0.05),
    ]
    obj = _build_lathe_projectile(
        "Hero_Bullet_9mm_FMJ", profile, 48, mats["copper_9mm"], mats["lead_core"],
        col, root_9mm, rifling_band=(-L * 0.88, -L * 0.46), cannelure_band=(-L * 0.598, -L * 0.562),
    )

    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="Mushroom", from_mix=False)
    for i, v in enumerate(obj.data.vertices):
        co = v.co
        u = C.clamp((co.x + L) / L, 0.0, 1.0)
        rad_k = 1.0 + 0.36 * (u ** 1.4)
        x_new = co.x * (1.0 - 0.26 * (u ** 1.3)) - 0.004 * (u ** 2.0)
        sk.data[i].co = Vector((x_new, co.y * rad_k, co.z * rad_k))

    pet_obj, lead_obj, glint_o = _build_9mm_mushroom_flower(col, mats, root_9mm)
    col_9mm = bpy.data.collections.new("LL_9mm_Hero")
    for _o in (obj, pet_obj, lead_obj):
        col_9mm.objects.link(_o)
    glint_o.light_linking.receiver_collection = col_9mm

    key_frames = sorted(set(
        list(range(1, C.TOTAL_FRAMES + 1, 8))
        + [1, 36, 118, 150, 151, 290, 384, 385, 468, 490, 583, 618, 619, 696, 720, 910, 916, 940, 1035, 1150, 1158, 1159, 1205, 1245, 1306, 1320, 1350, 1370, 1380, 1385, 1395, 1404, 1410, C.TOTAL_FRAMES]
    ))
    for fi in key_frames:
        p = C.pistol_bullet_pose(float(fi))
        root_9mm.location = Vector((p["x"], p["y"], p["z"]))
        # Keep exact V6 roll for f<=1245; smoothly settle onto flat 2-petal floor stance (+42deg) for f>1245!
        roll = (fi * 0.16) if fi <= 910 else (910 * 0.16 + 0.045 * (fi - 910) * (1.0 - 0.72 * C.smoothstep(910.0, 1395.0, float(fi))))
        if fi > 1245:
            roll += math.radians(42.0) * C.smoothstep(1245.0, 1392.0, float(fi))
        root_9mm.rotation_euler = Euler((roll, math.radians(p["pitch_deg"]), math.radians(p["yaw_deg"])), "XYZ")
        root_9mm.keyframe_insert("location", frame=fi)
        root_9mm.keyframe_insert("rotation_euler", frame=fi)
        sk.value = p["mush"]
        sk.keyframe_insert("value", frame=fi)
    SA.set_fcurve_interp(root_9mm, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(obj.data.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"obj": obj, "mushroom_sk": sk, "petals": pet_obj, "lead_face": lead_obj, "glint": glint_o}


def _build_556_shatter_fragments(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """20 gleaming curled copper-jacket shards & bright specular lead chunks + 36 sparkling shatter bubbles in Top Jug #3."""
    frags: list[Any] = []
    f0 = C.EV["rifle_shatter"]
    for idx in range(C.N_FRAGMENTS):
        bm = bmesh.new()
        is_jacket = (idx % 2 == 0)
        if is_jacket:
            nu, nv = 4, 5
            sx, sy = 0.0215, 0.0138
            grid = []
            for iv in range(nv + 1):
                v = (iv / float(nv)) - 0.5
                row = []
                for iu in range(nu + 1):
                    u = (iu / float(nu)) - 0.5
                    jag = 1.0 + 0.42 * math.sin(u * 9.0 + idx * 1.9) * math.cos(v * 7.5 - idx)
                    curl = 0.0072 * (u * u + 0.65 * v * v)
                    row.append(bm.verts.new((u * sx * jag, v * sy * jag, curl)))
                grid.append(row)
            for iv in range(nv):
                for iu in range(nu):
                    f_bm = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
                    f_bm.material_index, f_bm.smooth = 0, True
            bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0020)
            for f_bm in bm.faces:
                f_bm.material_index, f_bm.smooth = 0, True
        else:
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
            sx, sy, sz = 0.0135, 0.0108, 0.0092
            seed = idx * 1.91 + 0.3
            for v in bm.verts:
                p = v.co
                jag = 1.0 + 0.38 * math.sin(p.x * 5.6 + seed) * math.cos(p.y * 5.1 - seed)
                v.co = Vector((p.x * sx * jag, p.y * sy * jag, p.z * sz * jag))
            for f_bm in bm.faces:
                f_bm.material_index, f_bm.smooth = 1, False

        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        mesh = bpy.data.meshes.new(f"Hero_Frag556_{idx:02d}_Mesh")
        mesh.materials.append(mats["copper_shard"])
        mesh.materials.append(mats["lead_core"])
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Hero_Frag556_{idx:02d}", mesh)
        obj.parent = parent
        col.objects.link(obj)
        SA.keyframe_visibility(obj, [(f0, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

        key_fs = sorted(set([f0, f0 + 4, f0 + 10, f0 + 20, f0 + 36, f0 + 60, f0 + 96, f0 + 140, 1158, 1245, 1280, 1320, 1360, 1390, 1410, C.TOTAL_FRAMES]))
        for fi in key_fs:
            if fi > C.TOTAL_FRAMES:
                continue
            fp = C.rifle_fragment_pose(idx, float(fi))
            obj.location, obj.rotation_euler = Vector(fp["pos"]), Euler(fp["rot"], "XYZ")
            obj.keyframe_insert("location", frame=fi)
            obj.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
        frags.append(obj)

    # 36 crisp sparkling rising micro-bubbles surrounding Top Jug #3 shatter burst!
    for b_i in range(36):
        bm_b = bmesh.new()
        r = 0.0026 + 0.0034 * ((b_i % 5) / 4.0)
        bmesh.ops.create_icosphere(bm_b, subdivisions=1, radius=r)
        for f_bm in bm_b.faces:
            f_bm.smooth = True
        bmesh.ops.recalc_face_normals(bm_b, faces=list(bm_b.faces))
        mb = bpy.data.meshes.new(f"Hero_FragBubble_{b_i:02d}_Mesh")
        mb.materials.append(mats["micro_bubble"])
        bm_b.to_mesh(mb)
        bm_b.free()
        bub = bpy.data.objects.new(f"Hero_FragBubble_{b_i:02d}", mb)
        bub.parent = parent
        col.objects.link(bub)
        fb = f0 + (b_i % 9) * 2
        SA.keyframe_visibility(bub, [(fb, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        fp_ref = C.rifle_fragment_pose(b_i % C.N_FRAGMENTS, float(f0 + 45))["pos"]
        p_start = Vector((0.326 + 0.018 * ((b_i % 3) - 1), fp_ref[1] * 0.50, C.Z_TOP_LINE + 0.012 * ((b_i % 5) - 2)))
        for df in (0, 20, 60, 140, 300, 470):
            fi = min(C.TOTAL_FRAMES, fb + df)
            u = min(1.0, df / 380.0)
            z_rise = min(C.Z_TOP_SHELF + 0.194, p_start.z + u * (0.058 + 0.036 * (b_i % 3)))
            bub.location = Vector((C.lerp(p_start.x, fp_ref[0], min(1.0, df / 55.0)), fp_ref[1] * 0.88, z_rise))
            bub.keyframe_insert("location", frame=fi)
        SA.set_fcurve_interp(bub, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return frags


def build_hero_bullets_and_shatter(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble sleek 5.56mm spitzer, 6-petal peeled mushroom 9mm + lead core & 20 gleaming copper/lead shards."""
    b556 = _build_556_rifle_bullet(col, mats, local_roots["bullet_556"])
    b9mm = _build_9mm_pistol_bullet(col, mats, local_roots["bullet_9mm"])
    frags = _build_556_shatter_fragments(col, mats, local_roots["vfx"])
    return {"bullet_556": b556, "bullet_9mm": b9mm, "fragments": frags}
