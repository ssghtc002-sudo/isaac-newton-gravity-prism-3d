"""hero_landmine_boots.py — 3-Slot Combat Boots (Lug Sole/Heel/Laces) & Matte Dusty Forearm Skin (<= 220 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_MHCLO_DIR = Path(__file__).resolve().parents[1] / "assets" / "mhclo"


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def _unlink_inputs(nt: Any, bsdf: Any, names: tuple[str, ...]) -> None:
    for nm in names:
        if nm in bsdf.inputs:
            for lk in list(bsdf.inputs[nm].links):
                nt.links.remove(lk)


def grade_matte_battle_skin(body_obj: Any) -> None:
    """Matte proving-ground skin (Roughness ~0.50-0.64, zero shiny wax) + subtle forearm/face battle dust & soot."""
    if not (body_obj and body_obj.material_slots and body_obj.material_slots[0].material):
        return
    mat = body_obj.material_slots[0].material = body_obj.material_slots[0].material.copy()
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    _unlink_inputs(nt, bsdf, ("Roughness", "Specular IOR Level", "Specular", "Coat Weight", "Clearcoat", "Sheen Weight"))
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Warm AgX skin grading + subtle battle dust & charcoal soot mottling on forearms/hands/face
    bc = bsdf.inputs["Base Color"]
    skin_src = None
    if bc.is_linked:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
        gam.inputs["Gamma"].default_value = 1.08
        hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.502, 0.84, 0.84
        nt.links.new(src, gam.inputs["Color"])
        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
        skin_src = hsv.outputs["Color"]

    n_dust = nt.nodes.new("ShaderNodeTexNoise")
    n_dust.inputs["Scale"].default_value, n_dust.inputs["Detail"].default_value, n_dust.inputs["Roughness"].default_value = 9.5, 6.0, 0.68
    nt.links.new(tc.outputs["Object"], n_dust.inputs["Vector"])
    dust_mr = nt.nodes.new("ShaderNodeMapRange"); dust_mr.clamp = True
    dust_mr.inputs["From Min"].default_value, dust_mr.inputs["From Max"].default_value = 0.44, 0.82
    dust_mr.inputs["To Min"].default_value, dust_mr.inputs["To Max"].default_value = 0.0, 0.28
    nt.links.new(n_dust.outputs["Fac"], dust_mr.inputs["Value"])

    n_soot = nt.nodes.new("ShaderNodeTexNoise")
    n_soot.inputs["Scale"].default_value, n_soot.inputs["Detail"].default_value, n_soot.inputs["Roughness"].default_value = 24.0, 5.0, 0.65
    nt.links.new(tc.outputs["Object"], n_soot.inputs["Vector"])
    soot_mr = nt.nodes.new("ShaderNodeMapRange"); soot_mr.clamp = True
    soot_mr.inputs["From Min"].default_value, soot_mr.inputs["From Max"].default_value = 0.58, 0.88
    soot_mr.inputs["To Min"].default_value, soot_mr.inputs["To Max"].default_value = 0.0, 0.18
    nt.links.new(n_soot.outputs["Fac"], soot_mr.inputs["Value"])

    if skin_src is not None:
        m_d = nt.nodes.new("ShaderNodeMix"); m_d.data_type, m_d.inputs[7].default_value = "RGBA", (0.125, 0.098, 0.072, 1.0)
        nt.links.new(dust_mr.outputs["Result"], m_d.inputs[0]); nt.links.new(skin_src, m_d.inputs[6])
        m_s = nt.nodes.new("ShaderNodeMix"); m_s.data_type, m_s.inputs[7].default_value = "RGBA", (0.032, 0.028, 0.025, 1.0)
        nt.links.new(soot_mr.outputs["Result"], m_s.inputs[0]); nt.links.new(m_d.outputs[2], m_s.inputs[6])
        nt.links.new(m_s.outputs[2], bc)

    # Matte forearm & skin roughness (0.48..0.64, pushed rougher on dusty patches) + subtle pore bump
    r_mr = nt.nodes.new("ShaderNodeMapRange"); r_mr.clamp = True
    r_mr.inputs["From Min"].default_value, r_mr.inputs["From Max"].default_value = 0.25, 0.80
    r_mr.inputs["To Min"].default_value, r_mr.inputs["To Max"].default_value = 0.48, 0.64
    nt.links.new(n_dust.outputs["Fac"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    n_pore = nt.nodes.new("ShaderNodeTexNoise")
    n_pore.inputs["Scale"].default_value, n_pore.inputs["Detail"].default_value, n_pore.inputs["Roughness"].default_value = 260.0, 6.0, 0.65
    nt.links.new(tc.outputs["Object"], n_pore.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.14, 0.0004
    nt.links.new(n_pore.outputs["Fac"], bp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        prev_n = bsdf.inputs["Normal"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Normal"].links[0])
        nt.links.new(prev_n, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    _set_bsdf(bsdf, (("Specular IOR Level", 0.22), ("Coat Weight", 0.0), ("Sheen Weight", 0.0),
                     ("Subsurface Weight", 0.16), ("Subsurface Scale", 0.0035), ("Subsurface Radius", (1.0, 0.40, 0.24))))


def build_combat_boot_materials(z_min: float = 0.0, y_toe: float = -0.24, y_heel: float = 0.04) -> tuple[Any, Any, Any]:
    """3-slot combat boot PBR: (0) deep dusty coyote-tan suede with toe/welt/heel grime, (1) black lug sole, (2) dark laces."""
    m_up = bpy.data.materials.new("Mat_Dummy_BootUpper"); m_up.use_nodes = True; nt = m_up.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    bl = max(0.18, y_heel - y_toe)

    n_sc = nt.nodes.new("ShaderNodeTexNoise"); n_sc.inputs["Scale"].default_value, n_sc.inputs["Detail"].default_value, n_sc.inputs["Roughness"].default_value = 16.0, 6.0, 0.70
    nt.links.new(tc.outputs["Object"], n_sc.inputs["Vector"])
    mr_c = nt.nodes.new("ShaderNodeMapRange"); mr_c.clamp = True
    mr_c.inputs["From Min"].default_value, mr_c.inputs["From Max"].default_value, mr_c.inputs["To Min"].default_value, mr_c.inputs["To Max"].default_value = 0.24, 0.78, 0.0, 1.0
    nt.links.new(n_sc.outputs["Fac"], mr_c.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value, mx.inputs[7].default_value = (0.044, 0.029, 0.015, 1.0), (0.088, 0.060, 0.032, 1.0)
    nt.links.new(mr_c.outputs["Result"], mx.inputs[0])

    # Anatomical darkened welt seam (low Z), scuffed toe cap (min Y) & heel counter (max Y) + blast soot mottling
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    welt = nt.nodes.new("ShaderNodeMapRange"); welt.clamp, welt.interpolation_type = True, "SMOOTHSTEP"
    welt.inputs["From Min"].default_value, welt.inputs["From Max"].default_value, welt.inputs["To Min"].default_value, welt.inputs["To Max"].default_value = z_min + 0.014, z_min + 0.052, 0.66, 0.0
    nt.links.new(sep.outputs["Z"], welt.inputs["Value"])
    toe = nt.nodes.new("ShaderNodeMapRange"); toe.clamp, toe.interpolation_type = True, "SMOOTHSTEP"
    toe.inputs["From Min"].default_value, toe.inputs["From Max"].default_value, toe.inputs["To Min"].default_value, toe.inputs["To Max"].default_value = y_toe + 0.02 * bl, y_toe + 0.25 * bl, 0.54, 0.0
    nt.links.new(sep.outputs["Y"], toe.inputs["Value"])
    heel = nt.nodes.new("ShaderNodeMapRange"); heel.clamp, heel.interpolation_type = True, "SMOOTHSTEP"
    heel.inputs["From Min"].default_value, heel.inputs["From Max"].default_value, heel.inputs["To Min"].default_value, heel.inputs["To Max"].default_value = y_heel - 0.24 * bl, y_heel - 0.02 * bl, 0.0, 0.50
    nt.links.new(sep.outputs["Y"], heel.inputs["Value"])
    n_soot = nt.nodes.new("ShaderNodeTexNoise"); n_soot.inputs["Scale"].default_value, n_soot.inputs["Detail"].default_value, n_soot.inputs["Roughness"].default_value = 12.0, 6.0, 0.72
    nt.links.new(tc.outputs["Object"], n_soot.inputs["Vector"])
    m_th = nt.nodes.new("ShaderNodeMath"); m_th.operation, m_th.use_clamp = "MAXIMUM", True
    nt.links.new(toe.outputs["Result"], m_th.inputs[0]); nt.links.new(heel.outputs["Result"], m_th.inputs[1])
    m_gr = nt.nodes.new("ShaderNodeMath"); m_gr.operation, m_gr.use_clamp = "MAXIMUM", True
    nt.links.new(welt.outputs["Result"], m_gr.inputs[0]); nt.links.new(m_th.outputs["Value"], m_gr.inputs[1])
    mr_s = nt.nodes.new("ShaderNodeMapRange"); mr_s.clamp = True
    mr_s.inputs["From Min"].default_value, mr_s.inputs["From Max"].default_value, mr_s.inputs["To Min"].default_value, mr_s.inputs["To Max"].default_value = 0.24, 0.80, 0.45, 1.0
    nt.links.new(n_soot.outputs["Fac"], mr_s.inputs["Value"])
    m_fin = nt.nodes.new("ShaderNodeMath"); m_fin.operation, m_fin.use_clamp = "MULTIPLY", True
    nt.links.new(m_gr.outputs["Value"], m_fin.inputs[0]); nt.links.new(mr_s.outputs["Result"], m_fin.inputs[1])
    mx_soot = nt.nodes.new("ShaderNodeMix"); mx_soot.data_type = "RGBA"; mx_soot.inputs[7].default_value = (0.018, 0.013, 0.008, 1.0)
    nt.links.new(m_fin.outputs["Value"], mx_soot.inputs[0]); nt.links.new(mx.outputs[2], mx_soot.inputs[6])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.08
    ao_mr = nt.nodes.new("ShaderNodeMapRange"); ao_mr.clamp = True
    ao_mr.inputs["From Min"].default_value, ao_mr.inputs["From Max"].default_value, ao_mr.inputs["To Min"].default_value, ao_mr.inputs["To Max"].default_value = 0.14, 0.90, 0.28, 1.0
    nt.links.new(ao.outputs["AO"], ao_mr.inputs["Value"])
    mx_ao = nt.nodes.new("ShaderNodeMix"); mx_ao.data_type = "RGBA"; mx_ao.blend_type = "MULTIPLY"; mx_ao.inputs[0].default_value = 1.0
    nt.links.new(mx_soot.outputs[2], mx_ao.inputs[6]); nt.links.new(ao_mr.outputs["Result"], mx_ao.inputs[7])
    nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"])

    rm = nt.nodes.new("ShaderNodeMapRange"); rm.clamp = True
    rm.inputs["From Min"].default_value, rm.inputs["From Max"].default_value, rm.inputs["To Min"].default_value, rm.inputs["To Max"].default_value = 0.22, 0.80, 0.88, 0.95
    nt.links.new(n_sc.outputs["Fac"], rm.inputs["Value"]); nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])

    norm_s = None
    norm_p = _MHCLO_DIR / "boots_combat" / "BootsAnkle-norm.png"
    if norm_p.is_file():
        tn = nt.nodes.new("ShaderNodeTexImage"); ni = bpy.data.images.load(str(norm_p), check_existing=True); ni.colorspace_settings.name = "Non-Color"; tn.image = ni
        nt.links.new(tc.outputs["UV"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.05
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); norm_s = nm.outputs["Normal"]
    n_gr = nt.nodes.new("ShaderNodeTexNoise"); n_gr.inputs["Scale"].default_value, n_gr.inputs["Detail"].default_value, n_gr.inputs["Roughness"].default_value = 195.0, 7.0, 0.74
    nt.links.new(tc.outputs["Object"], n_gr.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.54, 0.0014
    nt.links.new(n_gr.outputs["Fac"], bp.inputs["Height"])
    if norm_s is not None: nt.links.new(norm_s, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    suede_tint = (0.085, 0.058, 0.030, 1.0)
    _set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", 0.08), ("Specular Tint", suede_tint),
                     ("Sheen Weight", 0.04), ("Sheen Roughness", 0.84), ("Sheen Tint", suede_tint), ("Coat Weight", 0.0)))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 1. Deep matte charcoal-black vulcanized rubber lug sole + heel
    m_sole = bpy.data.materials.new("Mat_Dummy_BootSole"); m_sole.use_nodes = True; nts = m_sole.node_tree; nts.nodes.clear()
    outs, bs, tcs = nts.nodes.new("ShaderNodeOutputMaterial"), nts.nodes.new("ShaderNodeBsdfPrincipled"), nts.nodes.new("ShaderNodeTexCoord")
    ns = nts.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 48.0, 6.0
    nts.links.new(tcs.outputs["Object"], ns.inputs["Vector"])
    mxs = nts.nodes.new("ShaderNodeMix"); mxs.data_type = "RGBA"
    mxs.inputs[6].default_value, mxs.inputs[7].default_value = (0.010, 0.010, 0.011, 1.0), (0.022, 0.019, 0.016, 1.0)
    nts.links.new(ns.outputs["Fac"], mxs.inputs[0]); nts.links.new(mxs.outputs[2], bs.inputs["Base Color"])
    bps = nts.nodes.new("ShaderNodeBump"); bps.inputs["Strength"].default_value, bps.inputs["Distance"].default_value = 0.45, 0.0014
    nts.links.new(ns.outputs["Fac"], bps.inputs["Height"]); nts.links.new(bps.outputs["Normal"], bs.inputs["Normal"])
    _set_bsdf(bs, (("Roughness", 0.88), ("Metallic", 0.0), ("Specular IOR Level", 0.10), ("Specular Tint", (0.06, 0.06, 0.06, 1.0)), ("Sheen Weight", 0.0), ("Coat Weight", 0.0)))
    nts.links.new(bs.outputs["BSDF"], outs.inputs["Surface"])

    # 2. Dark woven combat boot laces, eyelets & recessed tongue strip
    m_lc = bpy.data.materials.new("Mat_Dummy_BootLaces"); m_lc.use_nodes = True; ntl = m_lc.node_tree; ntl.nodes.clear()
    outl, bl_n = ntl.nodes.new("ShaderNodeOutputMaterial"), ntl.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bl_n, (("Base Color", (0.016, 0.013, 0.010, 1.0)), ("Roughness", 0.90), ("Metallic", 0.0), ("Specular IOR Level", 0.08), ("Sheen Weight", 0.0)))
    ntl.links.new(bl_n.outputs["BSDF"], outl.inputs["Surface"])
    return m_up, m_sole, m_lc


def _add_box(bm: Any, center: Vector, size: tuple[float, float, float], mat_idx: int, bev: float = 0.0025) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    sx, sy, sz = size
    for v in tmp.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=min(bev, 0.25 * min(size)), segments=2, affect="EDGES", clamp_overlap=True)
    vmap = [bm.verts.new(v.co + center) for v in tmp.verts]
    for f in tmp.faces:
        bm.faces.new([vmap[v.index] for v in f.verts]).material_index = mat_idx
    tmp.free()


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
        bm.faces.new([vmap[v.index] for v in f.verts]).material_index = mat_idx
    tmp.free()


def _add_contoured_sole(bm: Any, foot_vs: list[Vector], z0: float, mat_idx: int) -> tuple[float, float, float]:
    """Build tightly-fitted contoured rubber lug outsole hugging actual foot slices (ZERO overhanging sandal tray!)."""
    sole_vs = [p for p in foot_vs if p.z <= z0 + 0.044] or foot_vs
    y_toe, y_heel = min(p.y for p in sole_vs), max(p.y for p in sole_vs)
    bl = max(0.20, y_heel - y_toe)
    n_sl = 7
    rings_bot: list[tuple[Any, Any]] = []
    rings_top: list[tuple[Any, Any]] = []
    slice_info: list[tuple[float, float, float]] = []
    for i in range(n_sl):
        u = i / float(n_sl - 1)
        yi = y_toe + 0.004 + (bl - 0.008) * u
        band = [p.x for p in sole_vs if abs(p.y - yi) <= bl * 0.14] or [p.x for p in sole_vs]
        pad = 0.0015 if (i == 0 or i == n_sl - 1) else 0.0028
        xa, xb = min(band) - pad, max(band) + pad
        # Slight heel drop at rear (u>0.68), subtle recessed arch at midfoot (0.48..0.66)
        zb = z0 - (0.009 if u > 0.68 else (0.002 if 0.48 <= u <= 0.66 else 0.006))
        zt = z0 + 0.015
        rings_bot.append((bm.verts.new((xa, yi, zb)), bm.verts.new((xb, yi, zb))))
        rings_top.append((bm.verts.new((xa, yi, zt)), bm.verts.new((xb, yi, zt))))
        slice_info.append((0.5 * (xa + xb), xb - xa, yi))
    for i in range(n_sl - 1):
        bl0, br0 = rings_bot[i]; bl1, br1 = rings_bot[i + 1]
        tl0, tr0 = rings_top[i]; tl1, tr1 = rings_top[i + 1]
        for q in ((tl0, tr0, tr1, tl1), (bl0, bl1, br1, br0), (bl0, tl0, tl1, bl1), (br0, br1, tr1, tr0)):
            bm.faces.new(q).material_index = mat_idx
    bm.faces.new((rings_bot[0][0], rings_bot[0][1], rings_top[0][1], rings_top[0][0])).material_index = mat_idx
    bm.faces.new((rings_bot[-1][1], rings_bot[-1][0], rings_top[-1][0], rings_top[-1][1])).material_index = mat_idx
    # Compact recessed rubber tread lugs strictly inside contoured footprint
    for idx in (1, 2, 3, 5):
        cx_s, w_s, yi = slice_info[idx]
        _add_box(bm, Vector((cx_s, yi, z0 - 0.009)), (w_s * 0.84, 0.014, 0.007), mat_idx=mat_idx, bev=0.0018)
    cx_mid = sum(p.x for p in sole_vs) / float(len(sole_vs))
    return cx_mid, y_toe, bl


def upgrade_soldier_boots(boots_obj: Any, body_obj: Any, arm: Any, col: Any, pants_obj: Any = None) -> Any:
    """Apply 3-slot dusty coyote suede PBR + flush contoured lug outsole + recessed dark tongue & lower-vamp laces."""
    me = boots_obj.data
    vs = me.vertices
    if not vs:
        return None
    z_min = min(v.co.z for v in vs)
    y_toe = min(v.co.y for v in vs)
    y_heel = max(v.co.y for v in vs)
    m_up, m_sole, m_lc = build_combat_boot_materials(z_min=z_min, y_toe=y_toe, y_heel=y_heel)
    if me.materials:
        me.materials[0] = m_up
    else:
        me.materials.append(m_up)
    while len(me.materials) > 1:
        me.materials.pop()
    for m in (m_sole, m_lc):
        me.materials.append(m)

    for poly in me.polygons:
        poly.material_index = 1 if poly.center.z < z_min + 0.019 else 0
    me.update()

    p_vs = pants_obj.data.vertices if (pants_obj is not None and pants_obj.type == "MESH") else []
    bm = bmesh.new()
    for sgn in (-1.0, 1.0):
        bvs = [v.co for v in vs if (v.co.x * sgn) > 0.02]
        if not bvs:
            continue
        z0 = min(p.z for p in bvs)
        cx, y_t, bl = _add_contoured_sole(bm, bvs, z0, mat_idx=1)

        # Measure exact trouser hem front-Y on this leg so laces & dark tongue stay 100% forward of cuff!
        leg_p = [v.co for v in p_vs if (v.co.x * sgn) > 0.02]
        hem_z = min((p.z for p in leg_p), default=z0 + 0.060)
        hem_y_front = min((p.y for p in leg_p if p.z < hem_z + 0.055), default=y_t + bl * 0.44)
        y_l0 = y_t + bl * 0.24
        y_l1 = min(y_t + bl * 0.37, hem_y_front - 0.018)
        # 3 compact criss-cross boot lace bars + dark recessed tongue pad & eyelets strictly on exposed lower vamp
        for k in range(3):
            u = k / 2.0
            ly = y_l0 + (y_l1 - y_l0) * u
            vamp_pts = [p.z for p in bvs if abs(p.y - ly) < 0.016 and abs(p.x - cx) < 0.024]
            vz = (max(vamp_pts) + 0.0018) if vamp_pts else (z0 + 0.058 + 0.014 * u)
            hw = 0.015 + 0.003 * u
            _add_box(bm, Vector((cx, ly, vz - 0.0012)), (hw * 1.95, 0.014, 0.0030), mat_idx=2, bev=0.0008)
            _add_cyl(bm, Vector((cx - hw, ly - 0.003, vz - 0.0005)), Vector((cx + hw, ly + 0.003, vz + 0.003)), 0.0024, mat_idx=2)
            _add_cyl(bm, Vector((cx + hw, ly - 0.003, vz - 0.0005)), Vector((cx - hw, ly + 0.003, vz + 0.003)), 0.0024, mat_idx=2)
            for ex in (-hw, hw):
                _add_box(bm, Vector((cx + ex, ly, vz + 0.0008)), (0.0052, 0.0052, 0.0038), mat_idx=1, bev=0.001)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_hw = bpy.data.meshes.new("Dummy_Boot_Hardware_Mesh")
    for m in (m_up, m_sole, m_lc):
        me_hw.materials.append(m)
    bm.to_mesh(me_hw)
    bm.free()
    for p in me_hw.polygons:
        p.use_smooth = True
    me_hw.update()

    hw_obj = bpy.data.objects.new("Dummy_Boot_Hardware", me_hw)
    hw_obj.parent, hw_obj.matrix_parent_inverse, hw_obj.matrix_local = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
    col.objects.link(hw_obj)

    src_vgs = {g.index: g.name for g in boots_obj.vertex_groups}
    src_pts = [(v.co, [(src_vgs[g.group], g.weight) for g in v.groups if g.group in src_vgs and g.weight > 0.01]) for v in vs]
    dst_vgs: dict[str, Any] = {}
    for v in me_hw.vertices:
        best_w = min(src_pts, key=lambda item: (item[0] - v.co).length_squared)[1]
        for gn, wt in best_w:
            vg = dst_vgs.get(gn) or hw_obj.vertex_groups.new(name=gn)
            dst_vgs[gn] = vg
            vg.add([v.index], min(1.0, wt), "REPLACE")
    hw_obj.modifiers.new("Armature", "ARMATURE").object = arm
    return hw_obj
