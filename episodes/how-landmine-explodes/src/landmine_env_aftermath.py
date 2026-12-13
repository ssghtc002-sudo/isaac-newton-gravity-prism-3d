"""landmine_env_aftermath.py — Organic Rocky Blast Crater & Glitch-Free Concrete Slab (f>=1188 ONLY, <= 220 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import landmine_contract as C
import landmine_mat_vfx as MV
import studio_animation as SA

CRATER_X, CRATER_Y = 1.42, 1.85


def _fetch_ground_pbr() -> dict[str, Any]:
    for aid in ("aerial_rocks_04", "sandy_gravel_02"):
        try:
            maps = cc0.fetch_polyhaven_pbr(aid, res="2k")
            if maps:
                return maps
        except Exception:
            continue
    return {}


def _build_charred_crater_mat(env_root: Any) -> Any:
    """Rocky `aerial_rocks_04` blast crater matched 1:1 to terrain UVs + radial charcoal scorch rays & noise-feathered skirt."""
    mat, nt, out = MV.new_mat("Mat_Mine_BlastCrater_Charred")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    ov = MV.obj_vec(nt, env_root)
    rel = MV.vmath(nt, "SUBTRACT", ov, vec1=(CRATER_X, CRATER_Y, 0.0))
    rel_xy = MV.vmath(nt, "MULTIPLY", rel, vec1=(1.0, 1.0, 0.0))
    r_xy = MV.vmath(nt, "LENGTH", rel_xy)

    # World-aligned rocky ground PBR matching Env_Terrain_Sealed (UV = (x*0.32, y*0.32), Scale 1.35)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.35, 1.35, 1.35)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    maps = _fetch_ground_pbr()
    soil_col = None
    norm_s = None
    if "albedo" in maps:
        ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(str(maps["albedo"]), check_existing=True)
        nt.links.new(mp.outputs["Vector"], ta.inputs["Vector"])
        macro = MV.map_range(nt, MV.noise(nt, ov, 0.28, detail=5.0, rough=0.62).outputs["Fac"], 0.22, 0.78, 0.72, 1.15, "SMOOTHSTEP")
        tinted = MV.mix_n(nt, "RGBA", 1.0, (0.18, 0.13, 0.085, 1.0), (0.56, 0.46, 0.35, 1.0), a_sock=ta.outputs["Color"]); tinted.node.blend_type = "MULTIPLY"
        soil_col = MV.mix_n(nt, "RGBA", 1.0, (0.18, 0.13, 0.085, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=tinted, b_sock=macro); soil_col.node.blend_type = "MULTIPLY"
    if "normal" in maps:
        tn = nt.nodes.new("ShaderNodeTexImage"); ni = bpy.data.images.load(str(maps["normal"]), check_existing=True); ni.colorspace_settings.name = "Non-Color"; tn.image = ni
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.05
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); norm_s = nm.outputs["Normal"]

    # Radial blast scorch streaks + multi-scale rocky breakup so outer skirt blends organically into yellow-brown dirt
    rdir = MV.vmath(nt, "NORMALIZE", rel_xy)
    ray_n = MV.noise(nt, MV.vmath(nt, "SCALE", rdir, scale=6.5), 2.8, detail=6.0, rough=0.70).outputs["Fac"]
    warp_lo = MV.map_range(nt, MV.noise(nt, ov, 3.2, detail=6.0, rough=0.68).outputs["Fac"], 0.0, 1.0, -0.22, 0.26)
    warp_hi = MV.map_range(nt, MV.noise(nt, ov, 14.0, detail=7.0, rough=0.72).outputs["Fac"], 0.0, 1.0, -0.10, 0.12)
    r_scorch = MV.math_n(nt, "ADD", r_xy, MV.math_n(nt, "ADD", warp_lo, MV.map_range(nt, ray_n, 0.18, 0.86, -0.28, 0.16)))
    r_alpha = MV.math_n(nt, "ADD", r_xy, MV.math_n(nt, "ADD", warp_lo, warp_hi))

    # Carbonized soot-black pit (r<0.42) -> scorched rocky rim with radial soot streaks (0.42..1.20) -> 1:1 terrain soil
    pit_t = MV.map_range(nt, r_scorch, 0.28, 0.68, 0.0, 1.0, "SMOOTHSTEP")
    streak_mul = MV.map_range(nt, r_scorch, 0.44, 1.24, 0.14, 1.0, "SMOOTHSTEP")
    fine_n = MV.noise(nt, ov, 22.0, detail=7.0, rough=0.74).outputs["Fac"]
    pit_c = MV.mix_n(nt, "RGBA", fine_n, (0.005, 0.0045, 0.004, 1.0), (0.015, 0.012, 0.009, 1.0))
    scorched_soil = MV.mix_n(nt, "RGBA", 1.0, (0.14, 0.10, 0.06, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=soil_col, b_sock=streak_mul)
    scorched_soil.node.blend_type = "MULTIPLY"
    nt.links.new(MV.mix_n(nt, "RGBA", pit_t, (0.008, 0.007, 0.006, 1.0), (0.14, 0.10, 0.06, 1.0), a_sock=pit_c, b_sock=scorched_soil), bsdf.inputs["Base Color"])

    rock_h = MV.mix_n(nt, "FLOAT", 0.55, 0.5, 0.5, a_sock=fine_n, b_sock=MV.noise(nt, ov, 52.0, detail=7.0, rough=0.76).outputs["Fac"])
    MV.add_bump(nt, rock_h, bsdf, 0.72, 0.009, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.92), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Coat Weight", "Clearcoat"), 0.0)))

    # Noise-broken feathered radial alpha + shadow bypass on outer skirt so ZERO smooth grey disc edge appears!
    alpha = MV.map_range(nt, r_alpha, 0.78, 1.36, 1.0, 0.0, "SMOOTHSTEP")
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr, mx_a, mx_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx_a.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]); nt.links.new(mx_a.outputs["Shader"], mx_sh.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_sh.inputs[2])
    nt.links.new(mx_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_charred_blast_crater(col: Any, env_root: Any, base_terrain_fn: Any, clod_mat: Any) -> list[Any]:
    """High-res rocky sculpted charred blast crater with world-aligned UVs & 36 ejecta dirt clods (visible f>=1385)."""
    mat_cr = _build_charred_crater_mat(env_root)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    n_ang, n_rad = 64, 22
    r_max = 1.48
    v_ctr = bm.verts.new((CRATER_X, CRATER_Y, base_terrain_fn(CRATER_X, CRATER_Y) - 0.155))
    rings = []
    for ir in range(1, n_rad + 1):
        u = ir / float(n_rad)
        rad = r_max * (u ** 1.08)
        ring = []
        for ia in range(n_ang):
            ang = 2.0 * math.pi * ia / float(n_ang)
            ang_w = 1.0 + 0.15 * math.sin(5.0 * ang + 0.7) + 0.09 * math.cos(9.0 * ang - 1.2) + 0.05 * math.sin(13.0 * ang + 0.3)
            r_loc = rad * ang_w
            x, y = CRATER_X + r_loc * math.cos(ang), CRATER_Y + r_loc * math.sin(ang)
            pit = -0.155 * math.exp(-((rad / 0.36) ** 2.2))
            lip = 0.072 * math.exp(-(((rad - 0.62) / 0.16) ** 2)) * (0.76 + 0.34 * math.sin(7.0 * ang + 0.4) + 0.20 * math.cos(13.0 * ang))
            rough_z = (0.018 * math.sin(x * 13.0 + y * 11.0) * math.cos(x * 9.0 - y * 15.0) + 0.008 * math.sin(x * 27.0 - y * 23.0)) * (1.0 - C.smoothstep(0.88, 1.42, rad))
            # Flush apron tapering gently below terrain (-0.003m) at outermost ring so zero floating edge ever appears
            skirt = 0.005 * (1.0 - C.smoothstep(0.82, 1.30, rad)) - 0.003 * C.smoothstep(1.24, 1.46, rad)
            z = base_terrain_fn(x, y) + pit + lip + rough_z + skirt
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for ia in range(n_ang):
        ian = (ia + 1) % n_ang
        fc = bm.faces.new((v_ctr, rings[0][ia], rings[0][ian]))
        for lp in fc.loops: lp[uv_l].uv = (lp.vert.co.x * 0.32, lp.vert.co.y * 0.32)
    for r0, r1 in zip(rings, rings[1:]):
        for ia in range(n_ang):
            ian = (ia + 1) % n_ang
            fc = bm.faces.new((r0[ia], r1[ia], r1[ian], r0[ian]))
            for lp in fc.loops: lp[uv_l].uv = (lp.vert.co.x * 0.32, lp.vert.co.y * 0.32)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Env_BlastCrater_Charred"); me.materials.append(mat_cr)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    crater_obj = bpy.data.objects.new("Env_BlastCrater_Charred", me); col.objects.link(crater_obj)
    SA.keyframe_visibility(crater_obj, [(1385, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # 36 scattered charred dirt & rocky ejecta clods breaking up the crater rim & outer apron organically
    bm_d = bmesh.new()
    for i in range(36):
        h1 = (math.sin(i * 12.9898 + 3.7) * 43758.5453) % 1.0
        h2 = (math.sin(i * 78.233 + 8.1) * 43758.5453) % 1.0
        ang = 2.0 * math.pi * (i + 0.42 * h1) / 36.0
        dist = C.lerp(0.42, 1.36, h2)
        cx, cy = CRATER_X + dist * math.cos(ang), CRATER_Y + dist * math.sin(ang)
        rad_c = C.lerp(0.018, 0.054, h1) * (1.0 - 0.30 * C.smoothstep(0.95, 1.36, dist))
        tmp = bmesh.new(); bmesh.ops.create_icosphere(tmp, subdivisions=2, radius=rad_c)
        for v in tmp.verts:
            p = v.co.normalized()
            d = 1.0 + 0.32 * math.sin(p.x * 5.2 + i) * math.cos(p.y * 4.7 - i)
            v.co = Vector((cx + v.co.x * 1.28 * d, cy + v.co.y * 0.96 * d, base_terrain_fn(cx, cy) + 0.048 * math.exp(-(((dist - 0.62) / 0.18) ** 2)) + v.co.z * 0.54 * d))
        vmap = [bm_d.verts.new(v.co) for v in tmp.verts]
        for f in tmp.faces: bm_d.faces.new([vmap[v.index] for v in f.verts]).material_index = 1 if (i % 2 == 0 or dist > 0.90) else 0
        tmp.free()
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    me_d = bpy.data.meshes.new("Env_BlastCrater_Rubble")
    me_d.materials.append(mat_cr); me_d.materials.append(clod_mat or mat_cr)
    bm_d.to_mesh(me_d); bm_d.free()
    for p in me_d.polygons: p.use_smooth = True
    rubble_obj = bpy.data.objects.new("Env_BlastCrater_Rubble", me_d); col.objects.link(rubble_obj)
    SA.keyframe_visibility(rubble_obj, [(1385, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return [crater_obj, rubble_obj]


def build_clean_concrete_slab(col: Any, name: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], mat: Any) -> Any:
    """100% convex, beveled, flat-shaded quad precast concrete wall with explicit planar UVs (ZERO black corner glitch!)."""
    bm = bmesh.new()
    # Strictly convex tapered precast concrete blast wall: 1.58m wide x 0.30m base -> 0.24m top x 1.04m tall
    hw = 0.79
    prof = [(-0.15, 0.00), (0.15, 0.00), (0.12, 1.04), (-0.12, 1.04)]
    r_l = [bm.verts.new((-hw, y, z)) for y, z in prof]
    r_r = [bm.verts.new((+hw, y, z)) for y, z in prof]
    bm.faces.new(list(reversed(r_l)))
    bm.faces.new(r_r)
    for i in range(4):
        inext = (i + 1) % 4
        bm.faces.new((r_l[i], r_r[i], r_r[inext], r_l[inext]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.018, segments=3, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Explicit clean planar UV projection so concrete PBR never hits box-projection normal seams!
    uv_l = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            p = lp.vert.co
            if ay >= ax and ay >= az:
                lp[uv_l].uv = (p.x * 0.70 + 0.5, p.z * 0.70)
            elif ax >= az:
                lp[uv_l].uv = (p.y * 0.70 + 0.5, p.z * 0.70)
            else:
                lp[uv_l].uv = (p.x * 0.70 + 0.5, p.y * 0.70 + 0.5)

    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    # Flat shading on planar faces + 3-segment bevels guarantees ZERO smooth-normal shadow-terminator black corners!
    for p in me.polygons:
        p.use_smooth = False
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if hasattr(obj, "shadow_terminator_geometry_offset"):
        obj.shadow_terminator_geometry_offset = 0.1
    col.objects.link(obj)
    return obj
