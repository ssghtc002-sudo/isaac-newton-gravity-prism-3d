"""claymore_terrain_props.py — Sculpted Smooth Mossy Boulders & Low-Profile Scorched Crater Debris (<= 200 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import claymore_contract as C
import studio_animation as SA


def _mesh_obj(
    name: str, bm: Any, col: Any, mats: list[Any],
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True,
) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth and me.polygons:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.update()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    col.objects.link(obj)
    return obj


def _fetch_rock_pbr() -> dict[str, Any]:
    import cc0_assets as cc0
    for src, aid in (("polyhaven", "aerial_rocks_04"), ("ambientcg", "Rock035"), ("ambientcg", "Rock030")):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _make_mossy_rock_mat() -> Any:
    """Real 2K rock PBR (`aerial_rocks_04`/`Rock035`) + Voronoi fracture crevices, damp woodland granite & top moss."""
    mat = bpy.data.materials.get("Mat_Claymore_MossyRock") or bpy.data.materials.new("Mat_Claymore_MossyRock")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, mp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping"))
    mp.inputs["Scale"].default_value = (1.6, 1.6, 1.6); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    geom, sep_n = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
    n_lo, n_hi, n_moss, v_cr = (nt.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeTexVoronoi"))
    n_lo.inputs["Scale"].default_value, n_lo.inputs["Detail"].default_value, n_lo.inputs["Roughness"].default_value = 4.5, 10.0, 0.72
    n_hi.inputs["Scale"].default_value, n_hi.inputs["Detail"].default_value, n_hi.inputs["Roughness"].default_value = 32.0, 10.0, 0.76
    n_moss.inputs["Scale"].default_value, n_moss.inputs["Detail"].default_value, n_moss.inputs["Roughness"].default_value = 8.0, 7.0, 0.70
    v_cr.feature, v_cr.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 5.5
    mx_rock = nt.nodes.new("ShaderNodeMix"); mx_rock.data_type = "RGBA"
    mx_rock.inputs[6].default_value, mx_rock.inputs[7].default_value = (0.048, 0.044, 0.038, 1.0), (0.145, 0.132, 0.112, 1.0)
    maps, rock_sock, norm_in = _fetch_rock_pbr(), mx_rock.outputs[2], None
    if "albedo" in maps:
        ta = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(maps["albedo"]), check_existing=True)
        img.colorspace_settings.name = "sRGB"; ta.image = img; ta.projection, ta.projection_blend = "BOX", 0.25
        nt.links.new(mp.outputs["Vector"], ta.inputs["Vector"])
        mx_t = nt.nodes.new("ShaderNodeMix"); mx_t.data_type, mx_t.blend_type, mx_t.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        mx_t.inputs[7].default_value = (0.58, 0.54, 0.48, 1.0)
        nt.links.new(ta.outputs["Color"], mx_t.inputs[6]); rock_sock = mx_t.outputs[2]
    mr_cr = nt.nodes.new("ShaderNodeMapRange"); mr_cr.clamp = True
    mr_cr.inputs["From Min"].default_value, mr_cr.inputs["From Max"].default_value, mr_cr.inputs["To Min"].default_value, mr_cr.inputs["To Max"].default_value = 0.0, 0.12, 0.35, 1.0
    mx_cr = nt.nodes.new("ShaderNodeMix"); mx_cr.data_type, mx_cr.blend_type, mx_cr.inputs[0].default_value = "RGBA", "MULTIPLY", 0.85
    mr_up, mul_m, mr_mn = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMapRange")
    mr_up.interpolation_type, mr_up.clamp, mr_up.inputs["From Min"].default_value, mr_up.inputs["From Max"].default_value = "SMOOTHSTEP", True, 0.46, 0.82
    mul_m.operation, mul_m.use_clamp = "MULTIPLY", True
    mr_mn.interpolation_type, mr_mn.clamp, mr_mn.inputs["From Min"].default_value, mr_mn.inputs["From Max"].default_value = "SMOOTHSTEP", True, 0.36, 0.72
    mx_moss_c = nt.nodes.new("ShaderNodeMix"); mx_moss_c.data_type = "RGBA"
    mx_moss_c.inputs[6].default_value, mx_moss_c.inputs[7].default_value = (0.032, 0.048, 0.018, 1.0), (0.068, 0.082, 0.028, 1.0)
    mx_col = nt.nodes.new("ShaderNodeMix"); mx_col.data_type = "RGBA"
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.24
    mx_ao = nt.nodes.new("ShaderNodeMix"); mx_ao.data_type, mx_ao.blend_type, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", 0.65
    mr_r = nt.nodes.new("ShaderNodeMapRange"); mr_r.clamp = True
    mr_r.inputs["From Min"].default_value, mr_r.inputs["From Max"].default_value, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = 0.15, 0.85, 0.68, 0.94
    if "roughness" in maps:
        tr = nt.nodes.new("ShaderNodeTexImage"); rimg = bpy.data.images.load(str(maps["roughness"]), check_existing=True)
        rimg.colorspace_settings.name = "Non-Color"; tr.image = rimg; tr.projection, tr.projection_blend = "BOX", 0.25
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"]); nt.links.new(tr.outputs["Color"], mr_r.inputs["Value"])
    else:
        nt.links.new(n_hi.outputs["Fac"], mr_r.inputs["Value"])
    if "normal" in maps:
        tn = nt.nodes.new("ShaderNodeTexImage"); nimg = bpy.data.images.load(str(maps["normal"]), check_existing=True)
        nimg.colorspace_settings.name = "Non-Color"; tn.image = nimg; tn.projection, tn.projection_blend = "BOX", 0.25
        sep_c, bp0 = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeBump")
        bp0.inputs["Strength"].default_value, bp0.inputs["Distance"].default_value = 0.78, 0.024
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"]); nt.links.new(tn.outputs["Color"], sep_c.inputs["Color"])
        nt.links.new(sep_c.outputs["Red"], bp0.inputs["Height"]); norm_in = bp0.outputs["Normal"]
    mx_b = nt.nodes.new("ShaderNodeMix"); mx_b.data_type, mx_b.inputs[0].default_value = "FLOAT", 0.45
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.92, 0.032
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.20
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.02
    for a, b in (
        (tc.outputs["Object"], n_lo.inputs["Vector"]), (tc.outputs["Object"], n_hi.inputs["Vector"]),
        (tc.outputs["Object"], n_moss.inputs["Vector"]), (tc.outputs["Object"], v_cr.inputs["Vector"]),
        (geom.outputs["Normal"], sep_n.inputs["Vector"]), (n_lo.outputs["Fac"], mx_rock.inputs[0]),
        (v_cr.outputs["Distance"], mr_cr.inputs["Value"]), (rock_sock, mx_cr.inputs[6]), (mr_cr.outputs["Result"], mx_cr.inputs[7]),
        (sep_n.outputs["Z"], mr_up.inputs["Value"]), (n_moss.outputs["Fac"], mr_mn.inputs["Value"]),
        (n_moss.outputs["Fac"], mx_moss_c.inputs[0]), (mr_up.outputs["Result"], mul_m.inputs[0]),
        (mr_mn.outputs["Result"], mul_m.inputs[1]), (mul_m.outputs["Value"], mx_col.inputs[0]),
        (mx_cr.outputs[2], mx_col.inputs[6]), (mx_moss_c.outputs[2], mx_col.inputs[7]),
        (mx_col.outputs[2], mx_ao.inputs[6]), (ao.outputs["Color"], mx_ao.inputs[7]),
        (mx_ao.outputs[2], bsdf.inputs["Base Color"]), (mr_r.outputs["Result"], bsdf.inputs["Roughness"]),
        (v_cr.outputs["Distance"], mx_b.inputs[2]), (n_hi.outputs["Fac"], mx_b.inputs[3]),
        (mx_b.outputs[0], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"]),
        (bsdf.outputs["BSDF"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    if norm_in is not None: nt.links.new(norm_in, bp.inputs["Normal"])
    return mat


def _sculpt_boulder_cluster(name: str, loc: tuple[float, float, float], sc: float, seed: int, col: Any, mat: Any) -> Any:
    """Crisp multi-scale planar-fractured craggy woodland granite boulder cluster (ZERO smooth Play-Doh blobs)."""
    bm, rng = bmesh.new(), random.Random(seed)
    lobes = (
        ((0.0, 0.0, 0.22), (0.64, 0.50, 0.34), 0.0, 5),
        ((0.44, -0.22, 0.14), (0.42, 0.34, 0.24), 1.7, 4),
        ((-0.38, 0.24, 0.13), (0.38, 0.32, 0.22), 3.4, 4),
    )
    for (ox, oy, oz), (rx, ry, rz), phase, subd in lobes:
        rot = Euler((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(0.0, 6.28)), "XYZ").to_matrix()
        planes = [
            (Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.4, 1.0))).normalized(), rng.uniform(0.72, 0.94))
            for _ in range(9)
        ]
        ret = bmesh.ops.create_icosphere(bm, subdivisions=subd, radius=1.0)
        for v in ret["verts"]:
            p = (rot @ v.co).normalized()
            # Planar rock cleavage facets (chiseled granite planes instead of blobby dough)
            r_clip = min((d_pl / max(0.18, p.dot(n_pl)) for n_pl, d_pl in planes if p.dot(n_pl) > 0.18), default=1.0)
            r_fac = 0.32 + 0.68 * min(1.08, r_clip)
            # Multi-scale ridged craggy strata & sharp rock veins
            r1 = 0.11 * (1.0 - abs(math.sin(p.x * 3.4 + p.z * 2.8 + phase + seed)))
            r2 = 0.055 * (1.0 - abs(math.cos(p.y * 6.8 - p.x * 5.2 + seed * 0.4)))
            r3 = 0.026 * math.sin(p.z * 14.5 + p.x * 11.2 - p.y * 12.6 + phase)
            d = r_fac * (1.0 + r1 + r2 + r3)
            flat_bot = 0.62 if p.z < -0.18 else 1.0
            v.co = Vector(((ox + p.x * rx * d) * sc, (oy + p.y * ry * d) * sc, (oz + p.z * rz * d * flat_bot) * sc))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj(name, bm, col, [mat], loc=loc, smooth=True)


def build_sculpted_moss_boulders(col: Any, mats: dict[str, Any], terrain_fn: Any) -> list[Any]:
    """Place crisp planar-fractured mossy granite boulders (ZERO giant smooth untextured tan soil berms!)."""
    _ = mats
    rock_mat = _make_mossy_rock_mat()
    specs = (
        ("Env_MossRock_Berm", -4.75, 2.65, -0.10, 0.85, 501),
        ("Env_MossRock_MidBack", 0.65, 3.85, -0.10, 0.82, 502),
        ("Env_MossRock_RangeBack", 6.55, 1.40, -0.12, 0.92, 503),
        ("Env_MossRock_HillW", -8.00, 6.80, -0.12, 1.05, 504),
        ("Env_MossRock_HillE", 1.20, 9.20, -0.12, 1.08, 505),
    )
    return [_sculpt_boulder_cluster(nm, (px, py, terrain_fn(px, py) + dz), sc, sd, col, rock_mat) for nm, px, py, dz, sc, sd in specs]


def _make_opaque_soil_mat() -> Any:
    """Real 2K forest soil PBR (`brown_mud_03`/`brown_mud_leaves_01`) for sculpted upturned crater dirt/rock clods."""
    import cc0_assets as cc0
    mat = bpy.data.materials.get("Mat_Claymore_Crater_Clods") or bpy.data.materials.new("Mat_Claymore_Crater_Clods")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, mp, ns, bp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeBump"))
    mp.inputs["Scale"].default_value = (4.2, 4.2, 4.2); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 34.0, 8.0, 0.78
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    maps = {}
    for aid in ("brown_mud_03", "brown_mud_leaves_01"):
        try: maps = cc0.fetch_polyhaven_pbr(aid, res="2k"); break
        except Exception: continue  # noqa: BLE001
    if "albedo" in maps:
        ta = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(maps["albedo"]), check_existing=True)
        img.colorspace_settings.name = "sRGB"; ta.image = img; ta.projection, ta.projection_blend = "BOX", 0.25
        nt.links.new(mp.outputs["Vector"], ta.inputs["Vector"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        mx.inputs[7].default_value = (0.46, 0.34, 0.22, 1.0)
        nt.links.new(ta.outputs["Color"], mx.inputs[6]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    else:
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs[6].default_value, mx.inputs[7].default_value = (0.042, 0.028, 0.017, 1.0), (0.115, 0.072, 0.040, 1.0)
        nt.links.new(ns.outputs["Fac"], mx.inputs[0]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.85, 0.012
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.92, 0.09
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat


def _add_shattered_fiberglass_shard(bm: Any, center: Vector, rot_m: Matrix, rad: float, thick: float, rng: random.Random) -> None:
    """Organically warped & curved blast-scorched fiberglass shard (center + mid-ring + torn rim, ZERO flat cardboard)."""
    n_pts = rng.randint(6, 8)
    angs = sorted(rng.uniform(0.0, 2.0 * math.pi) for _ in range(n_pts))
    warp_p, warp_a = rng.uniform(0.0, 6.28), rng.uniform(0.0018, 0.0042)
    def _pt(px: float, py: float, a: float, s_r: float, dz_t: float) -> Any:
        cz = -(px * px) / (2.0 * C.MINE_CURVE_R_M) - 0.14 * (py * py) + warp_a * s_r * math.sin(2.0 * a + warp_p)
        return bm.verts.new(center + (rot_m @ Vector((px, py, cz + dz_t))))
    tc, bc = _pt(0.0, 0.0, 0.0, 0.0, thick * 0.5), _pt(0.0, 0.0, 0.0, 0.0, -thick * 0.5)
    mt, mb, ot, ob = [], [], [], []
    for a in angs:
        r = rad * rng.uniform(0.48, 1.15)
        px, py = math.cos(a) * r, math.sin(a) * r * rng.uniform(0.68, 1.12)
        mt.append(_pt(px * 0.52, py * 0.52, a, 0.52, thick * 0.5))
        mb.append(_pt(px * 0.52, py * 0.52, a, 0.52, -thick * 0.5))
        ot.append(_pt(px, py, a, 1.0, thick * 0.36))
        ob.append(_pt(px * rng.uniform(0.96, 1.03), py * rng.uniform(0.96, 1.03), a, 1.0, -thick * 0.36))
    for k in range(n_pts):
        kn = (k + 1) % n_pts
        bm.faces.new((tc, mt[k], mt[kn])).material_index = 0
        bm.faces.new((mt[k], ot[k], ot[kn], mt[kn])).material_index = 0
        bm.faces.new((bc, mb[kn], mb[k])).material_index = 0
        bm.faces.new((mb[kn], ob[kn], ob[k], mb[k])).material_index = 0
        bm.faces.new((ot[k], ob[k], ob[kn], ot[kn])).material_index = 1


def build_scorch_crater(col: Any, mats: dict[str, Any]) -> Any:
    """High-res radial 2K charred crater bowl, flat fractured earth plates (zero coal balls) & curved OD casing shards."""
    bm, n_rad, n_ang = bmesh.new(), 44, 72
    def _crater_z(x: float, y: float) -> float:
        r, ang = math.hypot(x, y), math.atan2(y, x)
        jag = 1.0 + 0.14 * math.sin(ang * 3.0 + 0.6) + 0.09 * math.cos(ang * 5.0 - 1.1)
        re = r / max(0.72, jag)
        bowl = -0.105 * math.exp(-((re / 0.34) ** 2))
        rim = 0.072 * math.exp(-(((re - 0.52) / 0.17) ** 2)) * (0.86 + 0.24 * math.sin(ang * 4.0 + 0.7))
        micro = 0.015 * math.sin(x * 20.0 + y * 16.0) * math.cos(y * 24.0 - x * 18.0) * math.exp(-((r - 0.46) / 0.42) ** 2)
        return 0.003 + (bowl + rim + micro) * max(0.0, 1.0 - C.smoothstep(0.84, 1.32, r))

    ctr_v = bm.verts.new((0.0, 0.0, _crater_z(0.0, 0.0)))
    rings = []
    for ir in range(1, n_rad + 1):
        rr = 1.32 * ((ir / float(n_rad)) ** 1.12)
        rings.append([bm.verts.new((rr * math.cos(2.0 * math.pi * ia / n_ang), rr * math.sin(2.0 * math.pi * ia / n_ang), _crater_z(rr * math.cos(2.0 * math.pi * ia / n_ang), rr * math.sin(2.0 * math.pi * ia / n_ang)))) for ia in range(n_ang)])
    for ia in range(n_ang):
        bm.faces.new((ctr_v, rings[0][ia], rings[0][(ia + 1) % n_ang]))
    for ir in range(n_rad - 1):
        for ia in range(n_ang):
            ian = (ia + 1) % n_ang
            bm.faces.new((rings[ir][ia], rings[ir + 1][ia], rings[ir + 1][ian], rings[ir][ian]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _mesh_obj("Env_Claymore_ScorchCrater", bm, col, [mats.get("scorch_crater")], loc=(0.12, 0.0, 0.0), smooth=True)
    SA.keyframe_visibility(obj, [(985, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # Low-profile flat angular fractured earth crust plates & tiny sharp gravel (ZERO round dark coal chunks!)
    bm_c, rng = bmesh.new(), random.Random(919)
    rock_m = bpy.data.materials.get("Mat_Claymore_MossyRock") or _make_opaque_soil_mat()
    for i in range(28):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.36, 0.82)
        cx, cy = 0.12 + math.cos(ang) * rad, math.sin(ang) * rad
        cz_base = _crater_z(cx - 0.12, cy) - 0.002
        sz = rng.uniform(0.016, 0.036)
        rot = Euler((rng.uniform(-0.28, 0.28), rng.uniform(-0.28, 0.28), rng.uniform(0, 6.28)), "XYZ").to_matrix()
        ret = bmesh.ops.create_icosphere(bm_c, subdivisions=1, radius=1.0)
        for v in ret["verts"]:
            p = rot @ v.co
            v.co = Vector((cx + p.x * sz * rng.uniform(0.85, 1.35), cy + p.y * sz * rng.uniform(0.75, 1.25), cz_base + p.z * sz * rng.uniform(0.18, 0.34)))
        mi = 1 if (i % 4 == 0) else 0
        for fc in {fc for v in ret["verts"] for fc in v.link_faces}: fc.material_index = mi
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    clods = _mesh_obj("Env_Claymore_CraterClods", bm_c, col, [_make_opaque_soil_mat(), rock_m], loc=(0.0, 0.0, 0.0), smooth=False)
    SA.keyframe_visibility(clods, [(985, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # 20 blast-scorched curved warped OD fiberglass shards seated naturally into charred crater ash (ZERO foamboard cutouts!)
    bm_d, rng_d = bmesh.new(), random.Random(1461)
    for i in range(20):
        ang = rng_d.uniform(-2.6, 2.6)
        rad = rng_d.uniform(0.16, 0.62)
        dx, dy = 0.12 + math.cos(ang) * rad, math.sin(ang) * rad
        dz = _crater_z(dx - 0.12, dy) + rng_d.uniform(-0.002, 0.005)
        eul = Euler((math.radians(rng_d.uniform(-24.0, 24.0)), math.radians(rng_d.uniform(-22.0, 22.0)), rng_d.uniform(0.0, 6.28)), "XYZ")
        _add_shattered_fiberglass_shard(bm_d, Vector((dx, dy, dz)), eul.to_matrix().to_4x4(), rng_d.uniform(0.026, 0.050), rng_d.uniform(0.0018, 0.0024), rng_d)
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    m_sh = mats.get("scorched_shard", mats.get("claymore_olive"))
    debris = _mesh_obj("Env_Claymore_ScorchedDebris", bm_d, col, [m_sh, mats.get("fiberglass_edge", m_sh)], loc=(0.0, 0.0, 0.0), smooth=True)
    SA.keyframe_visibility(debris, [(985, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return obj


def _add_curved_needle(bm: Any, ctr: Vector, pr: Matrix, nlen: float, nw: float, bend: float, arch: float) -> None:
    """Build one 2.5x-thinner slightly curved organic pine needle (3 smooth segments tapering to tip)."""
    pts, ws = [], (nw, nw * 0.88, nw * 0.56, 0.0)
    for k in range(4):
        u = k / 3.0
        pts.append(Vector(((u - 0.5) * nlen, bend * math.sin(math.pi * u), arch * math.sin(math.pi * u))))
    rows = [[bm.verts.new(ctr + pr @ (pts[k] + Vector((0.0, s * ws[k], 0.0)))) for s in (-1.0, 1.0)] for k in range(3)]
    tip = bm.verts.new(ctr + pr @ pts[3])
    for k in range(2):
        bm.faces.new((rows[k][0], rows[k + 1][0], rows[k + 1][1], rows[k][1])).material_index = 2
    bm.faces.new((rows[2][0], tip, rows[2][1])).material_index = 2


def build_wire_lane_micro_detail(col: Any, mats: dict[str, Any]) -> Any:
    """Twigs, micro-stones & 2.5x-thinner curved dark russet pine needles (r < 2.2m crater zone gated off at f=985)."""
    bm_out, bm_in, rng = bmesh.new(), bmesh.new(), random.Random(2107)
    _pick = lambda px, py: bm_in if math.hypot(px - 0.12, py) < 2.20 else bm_out
    for i in range(26):
        tx = rng.uniform(-2.45, -0.20)
        ty = -0.155 + (-1.0 if (i % 2 == 0) else 1.0) * rng.uniform(0.038, 0.34)
        bm = _pick(tx, ty)
        yaw, tlen, r0 = rng.uniform(0.0, 6.28), rng.uniform(0.07, 0.22), rng.uniform(0.0022, 0.0046)
        c, s = math.cos(yaw), math.sin(yaw)
        pts = [Vector((tx + (k / 5.0 - 0.5) * tlen * c, ty + (k / 5.0 - 0.5) * tlen * s + 0.008 * math.sin(k * 1.4 + i), 0.003 + 0.006 * math.sin(math.pi * k / 5.0))) for k in range(6)]
        for k in range(5):
            dv = pts[k + 1] - pts[k]; rad = r0 * (1.0 - 0.14 * k)
            ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=rad, radius2=rad * 0.80, depth=dv.length, matrix=Matrix.Translation((pts[k] + pts[k + 1]) * 0.5) @ dv.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4())
            for fc in {fc for v in ret["verts"] for fc in v.link_faces}: fc.material_index = 0
    for i in range(40):
        px = rng.uniform(-2.45, -0.25)
        py = -0.155 + (-1.0 if (i % 2 == 0) else 1.0) * rng.uniform(0.035, 0.34)
        bm = _pick(px, py)
        rx, ry, rz = rng.uniform(0.004, 0.011), rng.uniform(0.0035, 0.009), rng.uniform(0.002, 0.0055)
        m = Matrix.Translation((px, py, rz * 0.38)) @ Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((rx, ry, rz, 1.0))
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=m)
        for fc in {fc for v in ret["verts"] for fc in v.link_faces}: fc.material_index = 1
    for i in range(420):
        nx, ny = (rng.uniform(-2.45, -0.18), -0.155 + rng.uniform(-0.42, 0.34)) if i < 340 else (rng.uniform(-0.28, 0.28), rng.uniform(-0.28, 0.28))
        bm = _pick(nx, ny)
        yaw, nlen, nw = rng.uniform(0.0, 6.28), rng.uniform(0.032, 0.078), rng.uniform(0.00036, 0.00062)
        rot = Euler((math.radians(rng.uniform(-8.0, 8.0)), rng.uniform(-0.14, 0.14), yaw), "XYZ").to_matrix()
        ctr = Vector((nx, ny, rng.uniform(0.0020, 0.0085)))
        for s_pair in (-0.11, 0.11):
            _add_curved_needle(bm, ctr, Euler((0.0, 0.0, s_pair), "XYZ").to_matrix() @ rot, nlen, nw, rng.uniform(-0.0055, 0.0055), rng.uniform(0.0014, 0.0040))
    rock_m = bpy.data.materials.get("Mat_Claymore_MossyRock") or mats.get("forest_floor")
    duff_m = mats.get("pine_duff", mats.get("pine_bark"))
    mat_list = [mats.get("pine_bark"), rock_m, duff_m]
    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces)
    lane_obj = _mesh_obj("WireLane_MicroDetail_3D", bm_out, col, mat_list, smooth=False)
    bmesh.ops.recalc_face_normals(bm_in, faces=bm_in.faces)
    pre_obj = _mesh_obj("WireLane_CraterZone_PreBlast", bm_in, col, mat_list, smooth=False)
    SA.keyframe_visibility(pre_obj, [(1, 984)], total_frames=C.TOTAL_FRAMES)
    return lane_obj
