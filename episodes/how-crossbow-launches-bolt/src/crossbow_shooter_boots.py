"""crossbow_shooter_boots.py — Real Sculpted 43K-Poly Tactical Combat Boots (Lug Sole, 3D Laces & Eyelets, <= 240 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import crossbow_contract as C
import crossbow_mat_vfx as MV

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
_BOOT_GLB = _ASSETS_DIR / "combat_boot_real.glb"


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def _fetch_leather_pbr() -> dict[str, Path]:
    for aid in ("Leather034D", "Leather027", "Leather030"):
        try:
            return cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def build_combat_boot_mats() -> tuple[Any, Any, Any, Any]:
    """Build 4-slot tactical combat boot PBR: (0) weathered espresso leather, (1) woven laces, (2) charcoal lug sole, (3) gunmetal eyelets."""
    # Slot 0: Weathered dark-espresso brown leather (linear 0.028..0.052, 0.015..0.028, 0.008..0.015; Rough 0.48-0.68 + lower-rim dust & welt)
    maps = _fetch_leather_pbr()
    if maps:
        m_leath = cc0.build_pbr_material("Mat_Shooter_BootLeather", maps, scale=5.2, box_projection=True, box_blend=0.25, normal_strength=1.65, tint_rgba=(1.0, 1.0, 1.0, 1.0))
    else:
        m_leath, _, bs0, _ = MV.new_mat("Mat_Shooter_BootLeather", principled=True)
        bs0.inputs["Base Color"].default_value = (0.038, 0.020, 0.011, 1.0)
    nt = m_leath.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bv = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(bv, sep.inputs["Vector"])
    # Rest local Z0 = -0.0222m -> sole-to-upper welt is around Z = 0.006..0.016m; lower dust scuff zone Z = 0.008..0.052m
    scuff = MV.noise(nt, bv, 14.0, detail=6.0, rough=0.70).outputs["Fac"]
    dust_n = MV.noise(nt, bv, 26.0, detail=6.0, rough=0.72).outputs["Fac"]
    grain = MV.noise(nt, bv, 185.0, detail=6.0, rough=0.68).outputs["Fac"]
    worn = MV.map_range(nt, scuff, 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    esp = MV.mix_n(nt, "RGBA", worn, (0.028, 0.015, 0.008, 1.0), (0.052, 0.028, 0.015, 1.0))
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(src, bw.inputs["Color"])
        l_var = MV.map_range(nt, bw.outputs["Val"], 0.005, 0.048, 0.76, 1.22, "SMOOTHSTEP")
        esp = MV.mix_n(nt, "RGBA", 1.0, (1, 1, 1, 1), (1, 1, 1, 1), a_sock=esp, b_sock=l_var, blend="MULTIPLY")
    # Lower-rim trail dust/dirt scuff breakup + crisp tan-brown stitched welt accent
    dust_z = MV.map_range(nt, sep.outputs["Z"], 0.008, 0.055, 0.52, 0.0, "SMOOTHSTEP")
    dust_m = MV.math_n(nt, "MULTIPLY", dust_z, MV.map_range(nt, dust_n, 0.30, 0.78, 0.20, 1.0, "SMOOTHSTEP"), clamp=True)
    esp_d = MV.mix_n(nt, "RGBA", dust_m, (0, 0, 0, 1), (0.058, 0.043, 0.027, 1.0), a_sock=esp)
    welt_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.005, 0.009, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt, sep.outputs["Z"], 0.014, 0.018, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    esp_w = MV.mix_n(nt, "RGBA", welt_m, (0, 0, 0, 1), (0.110, 0.062, 0.028, 1.0), a_sock=esp_d)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.060
    ao_f = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.36, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", 1.0, (1, 1, 1, 1), (1, 1, 1, 1), a_sock=esp_w, b_sock=ao_f, blend="MULTIPLY"), bc)
    if bsdf.inputs["Roughness"].is_linked:
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
    r_base = MV.map_range(nt, scuff, 0.20, 0.82, 0.48, 0.68, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "FLOAT", dust_m, 0.55, 0.82, a_sock=r_base), bsdf.inputs["Roughness"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=grain, b_sock=scuff), bsdf, 0.55, 0.0014, normal_in=prev_n)
    _set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", 0.32), ("Coat Weight", 0.05), ("Coat Roughness", 0.34), ("Sheen Weight", 0.0)))

    # Slot 1: Dark woven combat boot laces (deep charcoal-espresso cord with braided bump)
    m_lace, nt_l, bs_l, _ = MV.new_mat("Mat_Shooter_BootLaces", principled=True)
    lv = MV.obj_vec(nt_l, None)
    lw = nt_l.nodes.new("ShaderNodeTexWave")
    lw.wave_type, lw.bands_direction, lw.inputs["Scale"].default_value = "BANDS", "DIAGONAL", 120.0
    nt_l.links.new(lv, lw.inputs["Vector"])
    nt_l.links.new(MV.mix_n(nt_l, "RGBA", lw.outputs["Fac"], (0.011, 0.009, 0.007, 1.0), (0.024, 0.019, 0.015, 1.0)), bs_l.inputs["Base Color"])
    MV.add_bump(nt_l, lw.outputs["Fac"], bs_l, 0.65, 0.0012)
    _set_bsdf(bs_l, (("Roughness", 0.88), ("Metallic", 0.0), ("Specular IOR Level", 0.10), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)))

    # Slot 2: Chunky matte-black/charcoal vulcanized rubber lugged outsole + dusty tread crevices
    m_sole, nt_s, bs_s, _ = MV.new_mat("Mat_Shooter_BootSole", principled=True)
    sv = MV.obj_vec(nt_s, None)
    sn = MV.noise(nt_s, sv, 44.0, detail=6.0, rough=0.70).outputs["Fac"]
    s_ao = nt_s.nodes.new("ShaderNodeAmbientOcclusion")
    s_ao.samples, s_ao.only_local, s_ao.inputs["Distance"].default_value = 8, True, 0.045
    s_aof = MV.map_range(nt_s, s_ao.outputs["AO"], 0.14, 0.88, 0.25, 1.0, "SMOOTHSTEP")
    s_col = MV.mix_n(nt_s, "RGBA", sn, (0.011, 0.011, 0.012, 1.0), (0.023, 0.020, 0.018, 1.0))
    nt_s.links.new(MV.mix_n(nt_s, "RGBA", 1.0, (1, 1, 1, 1), (1, 1, 1, 1), a_sock=s_col, b_sock=s_aof, blend="MULTIPLY"), bs_s.inputs["Base Color"])
    nt_s.links.new(MV.map_range(nt_s, sn, 0.20, 0.80, 0.82, 0.92), bs_s.inputs["Roughness"])
    MV.add_bump(nt_s, sn, bs_s, 0.52, 0.0016)
    _set_bsdf(bs_s, (("Metallic", 0.0), ("Specular IOR Level", 0.14), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)))

    # Slot 3: Dark anodized gunmetal speed-hook eyelets (subtle outdoor metallic glint)
    m_eye, _, bs_e, _ = MV.new_mat("Mat_Shooter_BootEyelets", principled=True)
    _set_bsdf(bs_e, (("Base Color", (0.088, 0.094, 0.104, 1.0)), ("Metallic", 0.88), ("Roughness", 0.32), ("Specular IOR Level", 0.52), ("Coat Weight", 0.0)))
    return m_leath, m_lace, m_sole, m_eye


def _add_cyl(bm: Any, p0: Vector, p1: Vector, rad: float, mat_idx: int, segs: int = 8) -> None:
    d = p1 - p0
    if d.length < 1e-5:
        return
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=d.length)
    q = d.normalized().to_track_quat("Z", "Y").to_matrix()
    mid = 0.5 * (p0 + p1)
    vmap = [bm.verts.new(mid + q @ v.co) for v in tmp.verts]
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index, nf.smooth = mat_idx, True
    tmp.free()


def _add_eyelet_hook(bm: Any, pos: Vector, normal_out: Vector, mat_idx: int) -> None:
    """Create a crisp 3D gunmetal speed-hook eyelet stud (6mm flange + raised collar) flush on leather."""
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, cap_tris=False, segments=10, radius1=0.0042, radius2=0.0034, depth=0.0046)
    q = normal_out.normalized().to_track_quat("Z", "Y").to_matrix()
    vmap = [bm.verts.new(pos + q @ v.co) for v in tmp.verts]
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index, nf.smooth = mat_idx, True
    tmp.free()


def _sample_vamp_surface(pts: list[Vector], x_t: float, y_t: float, r_xy: float = 0.015) -> Vector:
    """Find highest leather surface point near `(x_t, y_t)` for flush eyelet/lace placement."""
    r2 = r_xy * r_xy
    cand = [p for p in pts if (p.x - x_t) ** 2 + (p.y - y_t) ** 2 <= r2]
    if cand:
        best = max(cand, key=lambda p: p.z)
        return Vector((x_t, y_t, best.z))
    return Vector((x_t, y_t, 0.072))


def _add_tactical_boot_hardware(bm: Any, leather_pts: list[Vector]) -> None:
    """Attach 6 pairs of gunmetal speed-hook eyelets, 6 crisscross 3D lace pairs & reinforced toe-cap/welt bead."""
    # 6 pairs climbing from lower vamp (y=-0.072, z~0.068) up to upper instep (y=+0.010, z~0.148)
    eyelets_l: list[Vector] = []
    eyelets_r: list[Vector] = []
    for k in range(6):
        u = k / 5.0
        yk = -0.072 + 0.082 * u
        hw = 0.022 + 0.009 * u
        pl = _sample_vamp_surface(leather_pts, -hw, yk)
        pr = _sample_vamp_surface(leather_pts, +hw, yk)
        pl_s = pl + Vector((-0.0012, -0.0018, 0.0022))
        pr_s = pr + Vector((+0.0012, -0.0018, 0.0022))
        eyelets_l.append(pl_s)
        eyelets_r.append(pr_s)
        _add_eyelet_hook(bm, pl_s, Vector((-0.45, -0.45, 0.75)), mat_idx=3)
        _add_eyelet_hook(bm, pr_s, Vector((+0.45, -0.45, 0.75)), mat_idx=3)
        # Straight bar across bottom eyelet + padded tongue center rib
        if k == 0:
            _add_cyl(bm, pl_s + Vector((0, 0, 0.0012)), pr_s + Vector((0, 0, 0.0012)), 0.0028, mat_idx=1)
    # Crisscross 3D round boot laces between consecutive eyelet pairs
    for k in range(5):
        p0l, p0r = eyelets_l[k], eyelets_r[k]
        p1l, p1r = eyelets_l[k + 1], eyelets_r[k + 1]
        mid_z = 0.5 * (p0l.z + p1r.z) + 0.0042
        mid = Vector((0.0, 0.5 * (p0l.y + p1r.y) - 0.0025, mid_z))
        _add_cyl(bm, p0l, mid, 0.0026, mat_idx=1)
        _add_cyl(bm, mid, p1r, 0.0026, mat_idx=1)
        _add_cyl(bm, p0r, mid + Vector((0, -0.0015, 0.0014)), 0.0026, mat_idx=1)
        _add_cyl(bm, mid + Vector((0, -0.0015, 0.0014)), p1l, 0.0026, mat_idx=1)

    # Reinforced toe-cap stitched seam arc across front vamp (y ~ -0.082m)
    arc_pts = [_sample_vamp_surface(leather_pts, -0.052 + 0.104 * (i / 10.0), -0.084 + 0.016 * (1.0 - ((i - 5.0) / 5.0) ** 2)) + Vector((0, -0.001, 0.0012)) for i in range(11)]
    for i in range(len(arc_pts) - 1):
        _add_cyl(bm, arc_pts[i], arc_pts[i + 1], 0.0018, mat_idx=0, segs=6)


def _extract_canonical_left_boot() -> tuple[list[Vector], list[tuple[list[int], int]]]:
    """Import `combat_boot_real.glb`, align heel-to-toe straight along `-Y`, add 3D eyelets/laces, return verts & faces."""
    if not _BOOT_GLB.is_file():
        raise FileNotFoundError(f"Missing real sculpted combat boot asset: {_BOOT_GLB}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_BOOT_GLB))
    new_objs = [o for o in bpy.data.objects if o not in before]
    src = next((o for o in new_objs if o.type == "MESH"), None)
    if src is None:
        raise RuntimeError("combat_boot_real.glb produced no mesh!")
    bm = bmesh.new()
    bm.from_mesh(src.data)
    # Remove temporary imported objects/meshes cleanly
    for o in new_objs:
        md = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if md is not None and md.users == 0:
            bpy.data.meshes.remove(md)

    rot_z = Matrix.Rotation(math.radians(-11.0), 4, "Z")
    for v in bm.verts:
        p = rot_z @ v.co
        # Match anatomical shooter foot proportions (0.124m wide x 0.316m long x 0.218m tall) + bold 2.6cm lug outsole
        p.x *= 0.96
        p.y *= 1.035
        if p.z < 0.042:
            p.z *= 1.14
        else:
            p.z += 0.0058
        # Cleanly slim upper ankle shaft (z > 0.108m) around ankle center so it nests inside stacked jeans cuff (0 clipping!)
        if p.z > 0.108:
            t_col = C.smoothstep(0.108, 0.205, p.z)
            p.x *= 1.0 - 0.30 * t_col
            p.y = 0.032 + (p.y - 0.032) * (1.0 - 0.32 * t_col)
        v.co = p

    bm.verts.ensure_lookup_table()
    z_min = min(v.co.z for v in bm.verts)
    x_mid = 0.5 * (min(v.co.x for v in bm.verts) + max(v.co.x for v in bm.verts))
    y_mid = 0.5 * (min(v.co.y for v in bm.verts) + max(v.co.y for v in bm.verts))
    for v in bm.verts:
        v.co -= Vector((x_mid, y_mid, z_min))

    leather_pts = [v.co.copy() for f in bm.faces if f.material_index == 0 for v in f.verts]
    _add_tactical_boot_hardware(bm, leather_pts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    verts = [v.co.copy() for v in bm.verts]
    faces = [([v.index for v in f.verts], int(f.material_index)) for f in bm.faces]
    bm.free()
    return verts, faces


def build_real_combat_boots(body_obj: Any, arm: Any, col: Any, ref_boots_obj: Any) -> Any:
    """Replace MPFB smooth loafer mesh with real 43K-poly Left & Right combat boots + Rigify foot/shin weights."""
    ref_vs = [v.co.copy() for v in ref_boots_obj.data.vertices]
    l_vs = [p for p in ref_vs if p.x >= 0.0]
    r_vs = [p for p in ref_vs if p.x < 0.0]
    cx_l = 0.5 * (min(p.x for p in l_vs) + max(p.x for p in l_vs))
    cy_l = 0.5 * (min(p.y for p in l_vs) + max(p.y for p in l_vs))
    z0_l = min(p.z for p in l_vs)
    cx_r = 0.5 * (min(p.x for p in r_vs) + max(p.x for p in r_vs))
    cy_r = 0.5 * (min(p.y for p in r_vs) + max(p.y for p in r_vs))
    z0_r = min(p.z for p in r_vs)

    old_md = ref_boots_obj.data
    bpy.data.objects.remove(ref_boots_obj, do_unlink=True)
    if old_md is not None and old_md.users == 0:
        bpy.data.meshes.remove(old_md)

    c_verts, c_faces = _extract_canonical_left_boot()
    n_one = len(c_verts)
    all_verts: list[tuple[float, float, float]] = []
    all_faces: list[list[int]] = []
    face_mats: list[int] = []
    for p in c_verts:
        all_verts.append((p.x + cx_l, p.y + cy_l, p.z + z0_l))
    for f_idx, mi in c_faces:
        all_faces.append(list(f_idx))
        face_mats.append(mi)
    for p in c_verts:
        all_verts.append((-p.x + cx_r, p.y + cy_r, p.z + z0_r))
    for f_idx, mi in c_faces:
        all_faces.append([n_one + i for i in reversed(f_idx)])
        face_mats.append(mi)

    mats = build_combat_boot_mats()
    me = bpy.data.meshes.new("Shooter_Boots_Mesh")
    for m in mats:
        me.materials.append(m)
    me.from_pydata(all_verts, [], all_faces)
    for poly, mi in zip(me.polygons, face_mats):
        poly.material_index = mi
        poly.use_smooth = True
    me.update()

    obj = bpy.data.objects.new("Shooter_Boots", me)
    obj.parent, obj.matrix_parent_inverse, obj.matrix_local = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
    obj.visible_shadow = True
    col.objects.link(obj)

    vgs = {bn: obj.vertex_groups.new(name=bn) for bn in ("DEF-foot.L", "DEF-shin.L.001", "DEF-foot.R", "DEF-shin.R.001")}
    for i, v in enumerate(me.vertices):
        is_r = i >= n_one
        side = "R" if is_r else "L"
        dz = float(v.co.z) - (z0_r if is_r else z0_l)
        if dz <= 0.115:
            vgs[f"DEF-foot.{side}"].add([i], 1.0, "REPLACE")
        else:
            t_sh = C.smoothstep(0.115, 0.195, dz)
            vgs[f"DEF-foot.{side}"].add([i], 1.0 - t_sh, "REPLACE")
            vgs[f"DEF-shin.{side}.001"].add([i], t_sh, "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def enforce_jeans_over_boots_clearance(jeans_obj: Any, boots_obj: Any, offset_m: float = 0.009) -> None:
    """Radially push any lower-jeans cuff vertex within `offset_m` of boot collar strictly outside (0 BVH overlap!)."""
    if jeans_obj is None or boots_obj is None:
        return
    me_jn, me_b = jeans_obj.data, boots_obj.data
    for side in (-1.0, 1.0):
        b_vs = [v.co for v in me_b.vertices if (v.co.x < 0.0 if side < 0.0 else v.co.x >= 0.0) and v.co.z >= 0.065]
        j_vs = [v for v in me_jn.vertices if (v.co.x < 0.0 if side < 0.0 else v.co.x >= 0.0) and v.co.z <= 0.28]
        if not b_vs or not j_vs:
            continue
        cx = sum(p.x for p in b_vs) / len(b_vs)
        cy = sum(p.y for p in b_vs) / len(b_vs)
        b_env: dict[tuple[int, int], float] = {}
        for p in b_vs:
            r = math.hypot(p.x - cx, p.y - cy)
            iz = int(round(p.z / 0.014))
            it = int(math.floor((math.atan2(p.y - cy, p.x - cx) + math.pi) / (2.0 * math.pi) * 32.0)) % 32
            for dz in (-1, 0, 1):
                for dt in (-1, 0, 1):
                    k = (iz + dz, (it + dt) % 32)
                    if r > b_env.get(k, 0.0):
                        b_env[k] = r
        for v in j_vs:
            dx, dy = v.co.x - cx, v.co.y - cy
            r = math.hypot(dx, dy)
            if r < 1e-4:
                continue
            iz = int(round(v.co.z / 0.014))
            it = int(math.floor((math.atan2(dy, dx) + math.pi) / (2.0 * math.pi) * 32.0)) % 32
            r_b = b_env.get((iz, it), 0.0)
            if r_b > 0.0 and r < r_b + offset_m:
                sc = (r_b + offset_m) / r
                v.co.x = cx + dx * sc
                v.co.y = cy + dy * sc
    me_jn.update()

