"""flashbang_tactical_gear.py — Real Tactical Helmet (`helmet_real.glb`), 3D Eyebrows & Sculpted Combat Boots (<= 280 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import flashbang_contract as C
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
_MHCLO_DIR = _ASSETS_DIR / "mhclo"


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def _build_kevlar_and_hw_mats() -> tuple[Any, Any]:
    """Dark pebbled matte charcoal/OD Kevlar (`(0.011,0.014,0.010)`, Rough 0.82-0.86, Sheen 0, Noise 460 + Voronoi 800)."""
    m_k = bpy.data.materials.new("Mat_FB_Helmet_Kevlar"); m_k.use_nodes = True; nt = m_k.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    n1, n2, vor = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = 42.0, 7.0, 0.72
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value, n2.inputs["Roughness"].default_value = 460.0, 8.0, 0.78
    vor.feature, vor.inputs["Scale"].default_value = "F1", 800.0
    for nd in (n1, n2, vor):
        nt.links.new(tc.outputs["Object"], nd.inputs["Vector"])
    mx_c = nt.nodes.new("ShaderNodeMix"); mx_c.data_type = "RGBA"
    mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = (0.0045, 0.0062, 0.0042, 1.0), (0.0115, 0.0145, 0.0102, 1.0)
    nt.links.new(n1.outputs["Fac"], mx_c.inputs[0])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.045
    mx_ao = nt.nodes.new("ShaderNodeMix"); mx_ao.data_type = "RGBA"
    mx_ao.inputs[6].default_value = (0.0018, 0.0024, 0.0016, 1.0)
    nt.links.new(ao.outputs["AO"], mx_ao.inputs[0]); nt.links.new(mx_c.outputs[2], mx_ao.inputs[7]); nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"])
    rm = nt.nodes.new("ShaderNodeMapRange"); rm.clamp = True
    rm.inputs["From Min"].default_value, rm.inputs["From Max"].default_value, rm.inputs["To Min"].default_value, rm.inputs["To Max"].default_value = 0.20, 0.82, 0.82, 0.86
    nt.links.new(n1.outputs["Fac"], rm.inputs["Value"]); nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
    mx_b = nt.nodes.new("ShaderNodeMix"); mx_b.data_type = "FLOAT"; mx_b.inputs[0].default_value = 0.45
    nt.links.new(n2.outputs["Fac"], mx_b.inputs[2]); nt.links.new(vor.outputs["Distance"], mx_b.inputs[3])
    mb_r = nt.nodes.new("ShaderNodeMapRange"); mb_r.clamp = True
    mb_r.inputs["From Min"].default_value, mb_r.inputs["From Max"].default_value = 0.24, 0.76
    nt.links.new(mx_b.outputs[0], mb_r.inputs["Value"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.82, 0.0012
    nt.links.new(mb_r.outputs["Result"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    _set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", 0.08), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    m_hw = bpy.data.materials.new("Mat_FB_Helmet_Hardware"); m_hw.use_nodes = True; nth = m_hw.node_tree; nth.nodes.clear()
    outh, bh = nth.nodes.new("ShaderNodeOutputMaterial"), nth.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bh, (("Base Color", (0.007, 0.010, 0.006, 1.0)), ("Metallic", 0.24), ("Roughness", 0.72), ("Specular IOR Level", 0.14), ("Sheen Weight", 0.0)))
    nth.links.new(bh.outputs["BSDF"], outh.inputs["Surface"])
    return m_k, m_hw


def equip_tactical_helmet(arm: Any, col: Any) -> list[Any]:
    """Import high-cut FAST/MICH `helmet_real.glb`, strip floating shards, force dark pebbled Kevlar & seat flush OD side retention bolts."""
    hp = _ASSETS_DIR / "helmet_real.glb"
    if not hp.is_file(): return []
    kev_mat, hw_mat = _build_kevlar_and_hw_mats()
    before, h_objs = set(bpy.data.objects.keys()), []
    bpy.ops.import_scene.gltf(filepath=str(hp))
    for name in sorted(set(bpy.data.objects.keys()) - before):
        obj = bpy.data.objects[name]
        for c in list(obj.users_collection): c.objects.unlink(obj)
        col.objects.link(obj)
        if obj.type != "MESH": continue
        is_hw, mw = "hardware" in obj.name.lower(), obj.matrix_world.copy()
        bm = bmesh.new(); bm.from_mesh(obj.data)
        for v in bm.verts: v.co = mw @ v.co
        bm.verts.ensure_lookup_table(); visited: set[int] = set(); kill: list[Any] = []
        for v in bm.verts:
            if v.index in visited: continue
            st, comp = [v], []; visited.add(v.index)
            while st:
                cur = st.pop(); comp.append(cur)
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if nb.index not in visited: visited.add(nb.index); st.append(nb)
            if len(comp) < (120 if is_hw else 500): kill.extend(comp)
        if kill: bmesh.ops.delete(bm, geom=kill, context="VERTS")
        for v in bm.verts: v.co = Vector((-v.co.y, v.co.z, -v.co.x))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces: f.material_index = 0
        mat = hw_mat if is_hw else kev_mat
        if obj.data.materials:
            for i in range(len(obj.data.materials)): obj.data.materials[i] = mat
            while len(obj.data.materials) > 1: obj.data.materials.pop()
        else: obj.data.materials.append(mat)
        bm.to_mesh(obj.data); bm.free()
        for p in obj.data.polygons: p.material_index = 0; p.use_smooth = True
        obj.data.update(); obj.parent, obj.parent_type, obj.parent_bone = arm, "BONE", "DEF-spine.006"
        obj.matrix_parent_inverse, obj.rotation_mode = Matrix.Identity(4), "XYZ"
        obj.location, obj.rotation_euler, obj.scale = (0.0, -0.068, -0.008), Euler((math.radians(7.0), 0.0, 0.0), "XYZ"), (0.95, 0.95, 0.95)
        SA.keyframe_visibility(obj, [(1, 1033), (1315, 1430), (1651, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        h_objs.append(obj)
    # Seat flush matte dark-OD domed retention bolts inside exact left/right helmet shell bolt holes (zero open black holes!)
    bm_b = bmesh.new()
    for ctr, nrm in ((Vector((-0.0797, 0.0107, 0.0728)), Vector((-0.885, 0.198, 0.422))), (Vector((0.0796, 0.0106, 0.0729)), Vector((0.888, 0.198, 0.414)))):
        q = nrm.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=24, radius1=0.0056, radius2=0.0052, depth=0.0055, matrix=Matrix.Translation(ctr - nrm.normalized() * 0.0022) @ q)
        bmesh.ops.create_uvsphere(bm_b, u_segments=24, v_segments=12, radius=0.0058, matrix=Matrix.Translation(ctr + nrm.normalized() * 0.0002) @ q @ Matrix.Diagonal((1.0, 1.0, 0.36, 1.0)))
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    me_b = bpy.data.meshes.new("Dummy_Helmet_SideBolts_Mesh"); me_b.materials.append(hw_mat); bm_b.to_mesh(me_b); bm_b.free()
    for p in me_b.polygons: p.use_smooth = True
    bolts = bpy.data.objects.new("Dummy_Helmet_SideBolts", me_b); col.objects.link(bolts)
    bolts.parent, bolts.parent_type, bolts.parent_bone = arm, "BONE", "DEF-spine.006"
    bolts.matrix_parent_inverse, bolts.rotation_mode = Matrix.Identity(4), "XYZ"
    bolts.location, bolts.rotation_euler, bolts.scale = (0.0, -0.068, -0.008), Euler((math.radians(7.0), 0.0, 0.0), "XYZ"), (0.95, 0.95, 0.95)
    SA.keyframe_visibility(bolts, [(1, 1033), (1315, 1430), (1651, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    h_objs.append(bolts)
    return h_objs


def _add_curved_plate(bm: Any, y_surf: float, z0: float, z1: float, x_half: float, thick: float, sign_y: float, mat_idx: int, nx: int = 8, nz: int = 6) -> None:
    """Snug curved ballistic SAPI plate hugging torso contour with upper shooter's-cut chamfer."""
    g_in, g_out = [], []
    for iz in range(nz + 1):
        vz = iz / nz; z = z0 + (z1 - z0) * vz; wt = 1.0 - 0.18 * C.smoothstep(0.68, 1.0, vz)
        r_in, r_out = [], []
        for ix in range(nx + 1):
            u = (ix / nx) * 2.0 - 1.0; yi = y_surf - sign_y * 0.018 * (u * u)
            r_in.append(bm.verts.new((u * x_half * wt, yi, z))); r_out.append(bm.verts.new((u * x_half * wt, yi + sign_y * thick, z)))
        g_in.append(r_in); g_out.append(r_out)
    for iz in range(nz):
        for ix in range(nx):
            q1, q2 = (g_out[iz][ix], g_out[iz][ix + 1], g_out[iz + 1][ix + 1], g_out[iz + 1][ix]), (g_in[iz][ix], g_in[iz + 1][ix], g_in[iz + 1][ix + 1], g_in[iz][ix + 1])
            bm.faces.new(q1 if sign_y > 0 else tuple(reversed(q1))).material_index = mat_idx
            bm.faces.new(q2 if sign_y > 0 else tuple(reversed(q2))).material_index = mat_idx
    for ix in range(nx):
        bm.faces.new((g_in[0][ix], g_in[0][ix + 1], g_out[0][ix + 1], g_out[0][ix])).material_index = mat_idx
        bm.faces.new((g_in[nz][ix], g_out[nz][ix], g_out[nz][ix + 1], g_in[nz][ix + 1])).material_index = mat_idx
    for iz in range(nz):
        bm.faces.new((g_in[iz][0], g_out[iz][0], g_out[iz + 1][0], g_in[iz + 1][0])).material_index = mat_idx
        bm.faces.new((g_in[iz][nx], g_in[iz + 1][nx], g_out[iz + 1][nx], g_out[iz][nx])).material_index = mat_idx


def build_tactical_chest_rig(arm: Any, col: Any, jacket_obj: Any = None, body_obj: Any = None) -> list[Any]:
    """Snug dark charcoal/OD Cordura plate carrier weighted 100% EXCLUSIVELY to DEF-spine.002/003 (ZERO arm/neck/back detachment!)."""
    if jacket_obj is None or body_obj is None or not jacket_obj.data.vertices:
        return []
    m_rig = bpy.data.materials.new("Mat_FB_TacticalRig"); m_rig.use_nodes = True; nt = m_rig.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    ns, wx, wz = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 72.0, 6.0, 0.72
    wx.bands_direction, wz.bands_direction, wx.inputs["Scale"].default_value, wz.inputs["Scale"].default_value = "X", "Z", 210.0, 210.0
    mx_w = nt.nodes.new("ShaderNodeMath"); mx_w.operation, mx_w.use_clamp = "MAXIMUM", True
    mx_c = nt.nodes.new("ShaderNodeMix"); mx_c.data_type = "RGBA"
    mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = (0.0055, 0.0070, 0.0050, 1.0), (0.014, 0.017, 0.013, 1.0)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.050
    mx_ao = nt.nodes.new("ShaderNodeMix"); mx_ao.data_type = "RGBA"; mx_ao.inputs[6].default_value = (0.0020, 0.0024, 0.0018, 1.0)
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.48, 0.00055
    _set_bsdf(bsdf, (("Metallic", 0.0), ("Roughness", 0.88), ("Specular IOR Level", 0.05), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)))
    for a, b in (
        (tc.outputs["Object"], ns.inputs["Vector"]), (tc.outputs["Object"], wx.inputs["Vector"]), (tc.outputs["Object"], wz.inputs["Vector"]),
        (wx.outputs["Fac"], mx_w.inputs[0]), (wz.outputs["Fac"], mx_w.inputs[1]),
        (ns.outputs["Fac"], mx_c.inputs[0]), (ao.outputs["AO"], mx_ao.inputs[0]), (mx_c.outputs[2], mx_ao.inputs[7]),
        (mx_ao.outputs[2], bsdf.inputs["Base Color"]), (mx_w.outputs["Value"], bp.inputs["Height"]),
        (bp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    m_bkl = bpy.data.materials.new("Mat_FB_RigBuckle"); m_bkl.use_nodes = True; ntb = m_bkl.node_tree; ntb.nodes.clear()
    outb, bb = ntb.nodes.new("ShaderNodeOutputMaterial"), ntb.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bb, (("Base Color", (0.006, 0.007, 0.008, 1.0)), ("Metallic", 0.30), ("Roughness", 0.56), ("Specular IOR Level", 0.16), ("Sheen Weight", 0.0)))
    ntb.links.new(bb.outputs["BSDF"], outb.inputs["Surface"])

    # Measure core trunk envelope strictly inside |x|<0.14 (never sleeves!) in rest space (-Y front, +Y back)
    jvs = [v.co for v in jacket_obj.data.vertices]
    torso = [p for p in jvs if abs(p.x) < 0.15]
    if not torso:
        return []
    z_min_t, z_max_t = min(p.z for p in torso), max(p.z for p in torso)
    z_lo, z_hi = z_min_t + 0.38 * (z_max_t - z_min_t), z_min_t + 0.78 * (z_max_t - z_min_t)
    z_mid = 0.5 * (z_lo + z_hi)
    mid_core = [p for p in torso if z_lo <= p.z <= z_hi and abs(p.x) < 0.11] or torso
    y_fr, y_bk = min(p.y for p in mid_core), max(p.y for p in mid_core)
    x_rib = min(0.162, max(abs(p.x) for p in torso if z_lo <= p.z <= z_mid) + 0.006)
    y_mid = 0.5 * (y_fr + y_bk)

    bm = bmesh.new()
    _add_curved_plate(bm, y_fr - 0.003, z_lo, z_hi, 0.116, 0.017, -1.0, mat_idx=0)
    _add_curved_plate(bm, y_bk + 0.003, z_lo + 0.010, z_hi + 0.005, 0.112, 0.015, 1.0, mat_idx=0)
    # Compact snug side cummerbunds & short collar tabs strictly hugging ribcage contour (ZERO protruding rods/fins!)
    for sx in (-1.0, 1.0):
        _add_box(bm, Vector((sx * x_rib, y_mid, z_mid - 0.036)), (0.014, (y_bk - y_fr) * 0.86, 0.074), mat_idx=0, bev=0.003)
        _add_box(bm, Vector((sx * 0.088, y_fr - 0.016, z_hi - 0.014)), (0.030, 0.010, 0.024), mat_idx=1, bev=0.002)
    for px in (-0.072, 0.0, 0.072):
        _add_box(bm, Vector((px, y_fr - 0.028, z_mid - 0.042)), (0.056, 0.022, 0.094), mat_idx=0, bev=0.004)
        _add_box(bm, Vector((px, y_fr - 0.040, z_mid - 0.004)), (0.048, 0.006, 0.018), mat_idx=1, bev=0.002)
    for mz in (z_mid + 0.018, z_mid + 0.046, z_mid + 0.074):
        _add_box(bm, Vector((0.0, y_fr - 0.021, mz)), (0.19, 0.005, 0.012), mat_idx=1, bev=0.0012)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Dummy_TacticalChestRig_Mesh")
    me.materials.append(m_rig); me.materials.append(m_bkl)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    rig = bpy.data.objects.new("Dummy_TacticalChestRig", me)
    rig.parent, rig.matrix_parent_inverse, rig.matrix_local = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
    col.objects.link(rig)
    es = rig.modifiers.new("EdgeSplit", "EDGE_SPLIT"); es.use_edge_angle, es.split_angle = True, math.radians(38.0)

    # STRICT spine-only vertex weights (`DEF-spine.003` chest + `DEF-spine.002` lower ribs) -> ZERO arm/shoulder/neck distortion!
    bnames = {b.name for b in arm.data.bones}
    b_hi = next((n for n in ("DEF-spine.003", "ORG-spine.003", "chest", "DEF-spine.002") if n in bnames), None)
    b_lo = next((n for n in ("DEF-spine.002", "ORG-spine.002", "DEF-spine.001", b_hi) if n and n in bnames), b_hi)
    if b_hi:
        vg_hi, vg_lo = rig.vertex_groups.new(name=b_hi), (rig.vertex_groups.new(name=b_lo) if (b_lo and b_lo != b_hi) else None)
        for v in me.vertices:
            w_hi = C.smoothstep(z_lo - 0.01, z_mid + 0.03, v.co.z)
            if vg_lo is not None: vg_hi.add([v.index], max(0.35, w_hi), "REPLACE"); vg_lo.add([v.index], max(0.0, 1.0 - max(0.35, w_hi)), "REPLACE")
            else: vg_hi.add([v.index], 1.0, "REPLACE")
    rig.modifiers.new("Armature", "ARMATURE").object = arm
    SA.keyframe_visibility(rig, [(1, 1033), (1651, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return [rig]

def _add_box(bm: Any, center: Vector, size: tuple[float, float, float], mat_idx: int, bev: float = 0.0022) -> None:
    tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1.0); sx, sy, sz = size
    for v in tmp.verts: v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=min(bev, 0.25 * min(size)), segments=2, affect="EDGES", clamp_overlap=True)
    vmap = [bm.verts.new(v.co + center) for v in tmp.verts]
    for f in tmp.faces: bm.faces.new([vmap[v.index] for v in f.verts]).material_index = mat_idx
    tmp.free()

def _add_cyl(bm: Any, p0: Vector, p1: Vector, rad: float, mat_idx: int, segs: int = 8) -> None:
    d = p1 - p0
    if d.length < 1e-5: return
    tmp = bmesh.new(); bmesh.ops.create_cone(tmp, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=d.length)
    q, mid = d.normalized().to_track_quat("Z", "Y").to_matrix(), 0.5 * (p0 + p1)
    vmap = [bm.verts.new(mid + q @ v.co) for v in tmp.verts]
    for f in tmp.faces: bm.faces.new([vmap[v.index] for v in f.verts]).material_index = mat_idx
    tmp.free()

def upgrade_tactical_combat_boots(boots_obj: Any, body_obj: Any, arm: Any, col: Any, pants_obj: Any = None) -> Any:
    """3-slot sculpted matte-black leather combat boots (`BootsAnkle-norm.png` + dark charcoal lug sole + laces/eyelets)."""
    me, vs = boots_obj.data, boots_obj.data.vertices
    if not vs: return None
    z_min, y_toe, y_heel = min(v.co.z for v in vs), min(v.co.y for v in vs), max(v.co.y for v in vs)
    m_up = bpy.data.materials.new("Mat_FB_BootUpper"); m_up.use_nodes = True; nt = m_up.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    n_sc = nt.nodes.new("ShaderNodeTexNoise"); n_sc.inputs["Scale"].default_value, n_sc.inputs["Detail"].default_value = 22.0, 6.0
    nt.links.new(tc.outputs["Object"], n_sc.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value, mx.inputs[7].default_value = (0.006, 0.006, 0.007, 1.0), (0.015, 0.014, 0.013, 1.0)
    ao_b = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao_b.samples, ao_b.only_local, ao_b.inputs["Distance"].default_value = 8, True, 0.035
    mx_ab = nt.nodes.new("ShaderNodeMix"); mx_ab.data_type = "RGBA"; mx_ab.inputs[6].default_value = (0.002, 0.002, 0.0025, 1.0)
    nt.links.new(n_sc.outputs["Fac"], mx.inputs[0]); nt.links.new(ao_b.outputs["AO"], mx_ab.inputs[0])
    nt.links.new(mx.outputs[2], mx_ab.inputs[7]); nt.links.new(mx_ab.outputs[2], bsdf.inputs["Base Color"])
    norm_s, norm_p = None, _MHCLO_DIR / "boots_combat" / "BootsAnkle-norm.png"
    if norm_p.is_file():
        tn = nt.nodes.new("ShaderNodeTexImage"); ni = bpy.data.images.load(str(norm_p), check_existing=True); ni.colorspace_settings.name = "Non-Color"; tn.image = ni
        nt.links.new(tc.outputs["UV"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.20
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); norm_s = nm.outputs["Normal"]
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.44, 0.0010
    nt.links.new(n_sc.outputs["Fac"], bp.inputs["Height"])
    if norm_s is not None: nt.links.new(norm_s, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    _set_bsdf(bsdf, (("Roughness", 0.78), ("Specular IOR Level", 0.10), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    m_sole = bpy.data.materials.new("Mat_FB_BootSole"); m_sole.use_nodes = True; nts = m_sole.node_tree; nts.nodes.clear()
    outs, bs = nts.nodes.new("ShaderNodeOutputMaterial"), nts.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bs, (("Base Color", (0.0035, 0.0035, 0.0040, 1.0)), ("Roughness", 0.84), ("Specular IOR Level", 0.06), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)))
    nts.links.new(bs.outputs["BSDF"], outs.inputs["Surface"])

    m_lc = bpy.data.materials.new("Mat_FB_BootLaces"); m_lc.use_nodes = True; ntl = m_lc.node_tree; ntl.nodes.clear()
    outl, bl = ntl.nodes.new("ShaderNodeOutputMaterial"), ntl.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bl, (("Base Color", (0.005, 0.005, 0.005, 1.0)), ("Roughness", 0.88), ("Specular IOR Level", 0.05), ("Sheen Weight", 0.0)))
    ntl.links.new(bl.outputs["BSDF"], outl.inputs["Surface"])

    if me.materials: me.materials[0] = m_up
    else: me.materials.append(m_up)
    while len(me.materials) > 1: me.materials.pop()
    for m in (m_sole, m_lc): me.materials.append(m)
    for p in me.polygons: p.material_index = 1 if p.center.z < z_min + 0.022 else 0
    me.update()

    p_vs = pants_obj.data.vertices if (pants_obj is not None and pants_obj.type == "MESH") else []
    bm = bmesh.new()
    for sgn in (-1.0, 1.0):
        bvs = [v.co for v in vs if (v.co.x * sgn) > 0.02]
        if not bvs: continue
        z0 = min(p.z for p in bvs); sole_vs = [p for p in bvs if p.z <= z0 + 0.044] or bvs
        yt, yh = min(p.y for p in sole_vs), max(p.y for p in sole_vs); blen = max(0.20, yh - yt)
        rb, rt, sl_info = [], [], []
        for i in range(7):
            u = i / 6.0; yi = yt + 0.004 + (blen - 0.008) * u
            band = [p.x for p in sole_vs if abs(p.y - yi) <= blen * 0.14] or [p.x for p in sole_vs]
            pad = 0.0018 if i in (0, 6) else 0.0032
            xa, xb = min(band) - pad, max(band) + pad
            zb = z0 - (0.010 if u > 0.68 else (0.002 if 0.48 <= u <= 0.66 else 0.007))
            rb.append((bm.verts.new((xa, yi, zb)), bm.verts.new((xb, yi, zb))))
            rt.append((bm.verts.new((xa, yi, z0 + 0.016)), bm.verts.new((xb, yi, z0 + 0.016))))
            sl_info.append((0.5 * (xa + xb), xb - xa, yi))
        for i in range(6):
            for q in ((rt[i][0], rt[i][1], rt[i + 1][1], rt[i + 1][0]), (rb[i][0], rb[i + 1][0], rb[i + 1][1], rb[i][1]), (rb[i][0], rt[i][0], rt[i + 1][0], rb[i + 1][0]), (rb[i][1], rb[i + 1][1], rt[i + 1][1], rt[i][1])):
                bm.faces.new(q).material_index = 1
        bm.faces.new((rb[0][0], rb[0][1], rt[0][1], rt[0][0])).material_index = 1
        bm.faces.new((rb[-1][1], rb[-1][0], rt[-1][0], rt[-1][1])).material_index = 1
        for idx in (1, 2, 3, 5):
            cx_s, w_s, yi = sl_info[idx]
            _add_box(bm, Vector((cx_s, yi, z0 - 0.010)), (w_s * 0.86, 0.015, 0.008), mat_idx=1, bev=0.0018)
        cx_m = sum(p.x for p in sole_vs) / float(len(sole_vs))
        leg_p = [v.co for v in p_vs if (v.co.x * sgn) > 0.02]
        hem_z = min((p.z for p in leg_p), default=z0 + 0.060)
        hem_y = min((p.y for p in leg_p if p.z < hem_z + 0.055), default=yt + blen * 0.44)
        yl0, yl1 = yt + blen * 0.24, min(yt + blen * 0.37, hem_y - 0.016)
        for k in range(3):
            u = k / 2.0; ly = yl0 + (yl1 - yl0) * u
            vp = [p.z for p in bvs if abs(p.y - ly) < 0.016 and abs(p.x - cx_m) < 0.024]
            vz = (max(vp) + 0.0020) if vp else (z0 + 0.058 + 0.014 * u); hw = 0.015 + 0.003 * u
            _add_box(bm, Vector((cx_m, ly, vz - 0.0012)), (hw * 1.95, 0.014, 0.0030), mat_idx=2, bev=0.0008)
            _add_cyl(bm, Vector((cx_m - hw, ly - 0.003, vz - 0.0005)), Vector((cx_m + hw, ly + 0.003, vz + 0.003)), 0.0024, mat_idx=2)
            _add_cyl(bm, Vector((cx_m + hw, ly - 0.003, vz - 0.0005)), Vector((cx_m - hw, ly + 0.003, vz + 0.003)), 0.0024, mat_idx=2)
            for ex in (-hw, hw): _add_box(bm, Vector((cx_m + ex, ly, vz + 0.0008)), (0.0052, 0.0052, 0.0038), mat_idx=1, bev=0.001)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_hw = bpy.data.meshes.new("Dummy_Boot_Hardware_Mesh")
    for m in (m_up, m_sole, m_lc): me_hw.materials.append(m)
    bm.to_mesh(me_hw); bm.free()
    for p in me_hw.polygons: p.use_smooth = True
    me_hw.update()
    hw_obj = bpy.data.objects.new("Dummy_Boot_Hardware", me_hw)
    hw_obj.parent, hw_obj.matrix_parent_inverse, hw_obj.matrix_local = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
    col.objects.link(hw_obj)
    es_b = hw_obj.modifiers.new("EdgeSplit", "EDGE_SPLIT"); es_b.use_edge_angle, es_b.split_angle = True, math.radians(38.0)
    src_vgs = {g.index: g.name for g in boots_obj.vertex_groups}
    src_pts = [(v.co, [(src_vgs[g.group], g.weight) for g in v.groups if g.group in src_vgs and g.weight > 0.01]) for v in vs]
    dst_vgs: dict[str, Any] = {}
    for v in me_hw.vertices:
        best_w = min(src_pts, key=lambda item: (item[0] - v.co).length_squared)[1]
        for gn, wt in best_w:
            vg = dst_vgs.get(gn) or hw_obj.vertex_groups.new(name=gn); dst_vgs[gn] = vg; vg.add([v.index], min(1.0, wt), "REPLACE")
    hw_obj.modifiers.new("Armature", "ARMATURE").object = arm
    return hw_obj
