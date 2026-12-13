"""hero_revolver_target_clothes.py — Real MakeHuman .mhclo Garments, 3D Belt, Short Hair & UnderClothes_Shrink (<= 320 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0

_ASSETS_MHCLO_DIR = Path(__file__).resolve().parents[1] / "assets" / "mhclo"


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def _find_img(folder: Path, stems: tuple[str, ...], non_color: bool = False) -> Any:
    for stem in stems:
        for ext in (".png", ".jpg", ".jpeg"):
            p = folder / f"{stem}{ext}"
            if p.is_file():
                img = bpy.data.images.load(str(p), check_existing=True)
                img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
                return img
    return None


def _build_garment_pbr_mat(
    name: str, folder: Path, diff_stems: tuple[str, ...], norm_stems: tuple[str, ...],
    tint_rgba: tuple[float, float, float, float], mix_fac: float, rough: float,
    sheen_weight: float, sheen_tint: tuple[float, float, float, float],
    weave_scale: float = 280.0, bump_str: float = 0.24, spec: float = 0.16, coat: float = 0.0,
    multiply_tint: bool = False, diag_twill: bool = False, norm_str: float = 0.85,
    proc_col_b: tuple[float, float, float, float] | None = None,
) -> Any:
    """Blender 5.3 Cycles PBR garment shader: baked .mhclo diffuse/normal + woven/pique micro-bump & dark Sheen Tint."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    diff_img, norm_img = _find_img(folder, diff_stems, False), _find_img(folder, norm_stems, True)
    if diff_img is not None:
        tex_d, hsv, mix_c = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeMix")
        tex_d.image = diff_img
        if multiply_tint:
            hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.50, 0.12, 1.05
            mix_c.data_type, mix_c.blend_type, mix_c.inputs[0].default_value, mix_c.inputs[7].default_value = "RGBA", "MULTIPLY", 1.0, tint_rgba
        else:
            hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.50, 0.35, 0.55
            mix_c.data_type, mix_c.blend_type, mix_c.inputs[0].default_value, mix_c.inputs[7].default_value = "RGBA", "MIX", mix_fac, tint_rgba
        for a, b in ((tex_d.outputs["Color"], hsv.inputs["Color"]), (hsv.outputs["Color"], mix_c.inputs[6]), (mix_c.outputs[2], bsdf.inputs["Base Color"])):
            nt.links.new(a, b)
    else:
        bsdf.inputs["Base Color"].default_value = tint_rgba

    prev_nrm = None
    if norm_img is not None:
        tex_n, nmap = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
        tex_n.image, nmap.inputs["Strength"].default_value = norm_img, norm_str
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        prev_nrm = nmap.outputs["Normal"]
    if bump_str > 0.0:
        tc, mp, wx, wy, ns, mx1, mx2, bp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump"))
        mp.inputs["Rotation"].default_value = (0.0, math.radians(45.0), math.radians(45.0)) if diag_twill else (0.0, 0.0, 0.0)
        wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value = "BANDS", "X", weave_scale
        wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", ("DIAGONAL" if diag_twill else "Y"), weave_scale
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = weave_scale * 2.0, 6.0
        mx1.data_type, mx1.inputs[0].default_value, mx2.data_type, mx2.inputs[0].default_value = "FLOAT", (0.68 if diag_twill else 0.50), "FLOAT", 0.32
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump_str, 0.0005
        for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], wx.inputs["Vector"]), (mp.outputs["Vector"], wy.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]), (wx.outputs["Fac"], mx1.inputs[2]), (wy.outputs["Fac"], mx1.inputs[3]), (mx1.outputs[0], mx2.inputs[2]), (ns.outputs["Fac"], mx2.inputs[3]), (mx2.outputs[0], bp.inputs["Height"])):
            nt.links.new(a, b)
        if diff_img is None and proc_col_b is not None:
            pc = nt.nodes.new("ShaderNodeMix")
            pc.data_type, pc.inputs[6].default_value, pc.inputs[7].default_value = "RGBA", tint_rgba, proc_col_b
            nt.links.new(mx2.outputs[0], pc.inputs[0])
            nt.links.new(pc.outputs[2], bsdf.inputs["Base Color"])
        if prev_nrm is not None:
            nt.links.new(prev_nrm, bp.inputs["Normal"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    elif prev_nrm is not None:
        nt.links.new(prev_nrm, bsdf.inputs["Normal"])

    _set_bsdf(bsdf, (("Roughness", rough), ("Specular IOR Level", spec), ("Specular Tint", (0.10, 0.10, 0.10, 1.0)), ("Sheen Weight", sheen_weight), ("Sheen Roughness", 0.72), ("Sheen Tint", sheen_tint), ("Coat Weight", coat), ("Coat Roughness", 0.32)))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_hair_pbr_mat(name: str, folder: Path, alpha_stems: tuple[str, ...]) -> Any:
    """Deep matte espresso hair (Rough=0.94, Spec=0.03, Sheen=0, Coat=0, Met=0) + directional strand bump & alpha."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf, tc, mp, ns, bp, lp, tr, mx_s = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    _set_bsdf(bsdf, (("Base Color", (0.010, 0.006, 0.004, 1.0)), ("Roughness", 0.94), ("Specular IOR Level", 0.03), ("Specular Tint", (0.04, 0.03, 0.02, 1.0)), ("Sheen Weight", 0.0), ("Coat Weight", 0.0), ("Metallic", 0.0), ("IOR", 1.01)))
    mp.inputs["Scale"].default_value = (1.0, 1.0, 0.22)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 220.0, 8.0, 0.65
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.35, 0.002
    for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"]), (lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]), (bsdf.outputs["BSDF"], mx_s.inputs[1]), (tr.outputs["BSDF"], mx_s.inputs[2]), (mx_s.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    alpha_img = _find_img(folder, alpha_stems, False)
    if alpha_img is not None:
        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = alpha_img
        nt.links.new(tex_a.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


def _parse_obj(obj_path: Path) -> tuple[list[tuple[float, float, float]], list[tuple[float, float]], list[list[tuple[int, int]]]]:
    verts, uvs, faces = [], [], []
    for raw in obj_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if line.startswith("v "):
            p = line.split()
            verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif line.startswith("vt "):
            p = line.split()
            uvs.append((float(p[1]), float(p[2])))
        elif line.startswith("f "):
            face = [(int(s[0]) - 1, int(s[1]) - 1 if (len(s) > 1 and s[1]) else -1) for s in (tok.split("/") for tok in line.split()[1:])]
            if len(face) >= 3:
                faces.append(face)
    return verts, uvs, faces


def _parse_mhclo(mhclo_path: Path) -> tuple[str, dict[str, tuple[int, int, float]], list[tuple[Any, ...]]]:
    obj_file, scales, mappings, in_verts = "", {}, [], False
    for raw in mhclo_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        toks = line.split()
        if not in_verts:
            if toks[0] == "obj_file" and len(toks) >= 2:
                obj_file = toks[1]
            elif toks[0] in ("x_scale", "y_scale", "z_scale") and len(toks) >= 4:
                scales[toks[0]] = (int(toks[1]), int(toks[2]), float(toks[3]))
            elif toks[0] == "verts":
                in_verts = True
        elif line.startswith("delete_verts"):
            break
        elif len(toks) == 1:
            mappings.append((int(toks[0]),))
        elif len(toks) >= 9:
            mappings.append((int(toks[0]), int(toks[1]), int(toks[2]), *(float(x) for x in toks[3:9])))
    return obj_file, scales, mappings


def load_mhclo_garment(
    mhclo_path: Path, body_obj: Any, arm: Any, col: Any, name: str, mat: Any,
    normal_inflate_m: float = 0.0, scalp_offset_m: float = 0.0, shadow: bool = True,
    body_normal_inflate: bool = False,
) -> Any:
    """Fit a real MakeHuman `.mhclo` + `.obj` garment onto the 19,158-vert `Human` mesh & bind Rigify weights."""
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    obj_file, scales, mappings = _parse_mhclo(mhclo_path)
    raw_verts, uvs, faces = _parse_obj(mhclo_path.parent / obj_file)
    base_vs, n_base = body_obj.data.vertices, len(body_obj.data.vertices)
    def _sc(k: str, ax: int) -> float:
        va, vb, ref = scales.get(k, (n_base, n_base, 0.0))
        return abs(base_vs[vb].co[ax] - base_vs[va].co[ax]) / abs(ref) if (va < n_base and vb < n_base and abs(ref) > 1e-6) else 0.104
    sx, sy, sz = _sc("x_scale", 0), _sc("y_scale", 2), _sc("z_scale", 1)
    fitted = [
        base_vs[m[0]].co.copy() if (len(m) == 1 and m[0] < n_base)
        else (base_vs[m[0]].co * m[3] + base_vs[m[1]].co * m[4] + base_vs[m[2]].co * m[5] + Vector((m[6] * sx, -m[8] * sz, m[7] * sy)) if (len(m) == 9 and max(m[0], m[1], m[2]) < n_base)
              else Vector((rv[0] * sx, -rv[2] * sz, rv[1] * sy)))
        for i, rv in enumerate(raw_verts) for m in (mappings[i] if i < len(mappings) else (),)
    ]

    if scalp_offset_m > 0.0:
        bvh = BVHTree.FromPolygons([v.co.copy() for v in body_obj.data.vertices], [tuple(p.vertices) for p in body_obj.data.polygons])
        head_ctr = Vector((0.0, -0.032, 1.702))
        for _ in range(4):
            for i, p in enumerate(fitted):
                loc, nrm, _, _ = bvh.find_nearest(p)
                d_rad = (p - head_ctr).normalized() if (p - head_ctr).length > 1e-4 else Vector((0.0, 0.0, 1.0))
                if loc is not None and nrm is not None:
                    nn = nrm.normalized()
                    signed, target_clr = (p - loc).dot(nn), scalp_offset_m + 0.0020
                    if signed < target_clr:
                        push_dir = (nn * 0.90 + d_rad * 0.10).normalized()
                        if push_dir.dot(nn) < 0.25:
                            push_dir = nn
                        fitted[i] = p + push_dir * ((target_clr - signed) / max(0.35, push_dir.dot(nn)))
                else:
                    fitted[i] = p + d_rad * scalp_offset_m

    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    me.from_pydata([tuple(p) for p in fitted], [], [[vi for vi, _ in f] for f in faces])
    if uvs:
        uv_layer, li = me.uv_layers.new(name="UVMap"), 0
        for f in faces:
            for _, ti in f:
                if li < len(uv_layer.data) and 0 <= ti < len(uvs):
                    uv_layer.data[li].uv = uvs[ti]
                li += 1
    for poly in me.polygons:
        poly.use_smooth = True
    me.update()
    if normal_inflate_m != 0.0:
        for i, v in enumerate(me.vertices):
            dn = v.normal
            if body_normal_inflate and i < len(mappings):
                m = mappings[i]
                if len(m) == 1 and m[0] < n_base:
                    dn = base_vs[m[0]].normal
                elif len(m) == 9 and max(m[0], m[1], m[2]) < n_base:
                    bn = base_vs[m[0]].normal * m[3] + base_vs[m[1]].normal * m[4] + base_vs[m[2]].normal * m[5]
                    if bn.length > 1e-6:
                        dn = bn.normalized()
            v.co = v.co + dn * normal_inflate_m
        me.update()

    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.matrix_parent_inverse, obj.matrix_local, obj.visible_shadow = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy(), bool(shadow)
    col.objects.link(obj)

    base_vgs, dst_vgs = {vg.index: vg.name for vg in body_obj.vertex_groups}, {}
    for i in range(min(len(me.vertices), len(mappings))):
        m = mappings[i]
        refs = ((m[0], 1.0),) if len(m) == 1 else ((m[0], max(0.0, m[3])), (m[1], max(0.0, m[4])), (m[2], max(0.0, m[5])))
        wsum = sum(w for _, w in refs)
        if wsum <= 1e-6:
            refs, wsum = ((m[0], 1.0),), 1.0
        acc: dict[str, float] = {}
        for bvi, bw in refs:
            if bvi < n_base and bw > 0.0:
                for ge in base_vs[bvi].groups:
                    gn = base_vgs.get(ge.group)
                    if gn and not gn.startswith(("UnderClothes", "Delete")):
                        acc[gn] = acc.get(gn, 0.0) + ge.weight * (bw / wsum)
        for gn, wt in acc.items():
            if wt > 0.004:
                dvg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn)
                dst_vgs[gn] = dvg
                dvg.add([i], min(1.0, wt), "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def build_3d_buckled_belt(body_obj: Any, arm: Any, col: Any, mat_leather: Any, mat_brass: Any) -> Any:
    """Build real 3D solid leather waist belt + brass frame buckle & keeper loop rigged to Rigify waist."""
    z0, z1, n_seg = 1.005, 1.044, 48
    waist_pts = [v.co for v in body_obj.data.vertices if z0 - 0.025 <= v.co.z <= z1 + 0.025 and abs(v.co.x) < 0.25]
    cx, cy = sum(p.x for p in waist_pts) / max(1, len(waist_pts)), sum(p.y for p in waist_pts) / max(1, len(waist_pts))
    bm, in_b, out_b, in_t, out_t, front_y = bmesh.new(), [], [], [], [], -0.145
    for k in range(n_seg):
        th = 2.0 * math.pi * k / n_seg
        dx, dy, r_max = math.cos(th), math.sin(th), 0.145
        for p in waist_pts:
            ang_d = abs(math.atan2(p.y - cy, p.x - cx) - math.atan2(dy, dx))
            if (ang_d if ang_d <= math.pi else 2.0 * math.pi - ang_d) < 0.14:
                r_max = max(r_max, math.hypot(p.x - cx, p.y - cy))
        r_in, r_out = r_max + 0.0085, r_max + 0.0150
        if dy < -0.92:
            front_y = min(front_y, cy + dy * r_out)
        in_b.append(bm.verts.new((cx + dx * r_in, cy + dy * r_in, z0)))
        out_b.append(bm.verts.new((cx + dx * r_out, cy + dy * r_out, z0)))
        in_t.append(bm.verts.new((cx + dx * r_in, cy + dy * r_in, z1)))
        out_t.append(bm.verts.new((cx + dx * r_out, cy + dy * r_out, z1)))
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        for q in ((out_b[k], out_b[kn], out_t[kn], out_t[k]), (in_t[k], in_t[kn], in_b[kn], in_b[k]), (out_t[k], out_t[kn], in_t[kn], in_t[k]), (in_b[k], in_b[kn], out_b[kn], out_b[k])):
            f = bm.faces.new(q)
            f.material_index, f.smooth = 0, True
    zc = 0.5 * (z0 + z1)
    for pos, scl, mi in (
        ((0.0, front_y - 0.004, z1 + 0.002), (0.058, 0.009, 0.007), 1), ((0.0, front_y - 0.004, z0 - 0.002), (0.058, 0.009, 0.007), 1),
        ((-0.026, front_y - 0.004, zc), (0.007, 0.009, 0.050), 1), ((0.026, front_y - 0.004, zc), (0.007, 0.009, 0.050), 1),
        ((0.002, front_y - 0.007, zc), (0.030, 0.004, 0.005), 1), ((0.044, front_y - 0.002, zc), (0.011, 0.014, 0.046), 0),
    ):
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(pos) @ Matrix.Diagonal((*scl, 1.0)))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index, f.smooth = mi, False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Target_Belt_3D_Mesh")
    for m in (mat_leather, mat_brass):
        me.materials.append(m)
    bm.to_mesh(me); bm.free(); me.update()
    belt = bpy.data.objects.new("Target_Belt_3D", me)
    belt.parent, belt.matrix_parent_inverse, belt.matrix_local = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
    col.objects.link(belt)
    belt.vertex_groups.new(name="DEF-spine.001" if "DEF-spine.001" in body_obj.vertex_groups else "DEF-spine").add(list(range(len(me.vertices))), 1.0, "REPLACE")
    belt.modifiers.new("Armature", "ARMATURE").object = arm
    return belt


def apply_target_underclothes_shrink(body_obj: Any) -> Any:
    """Apply `UnderClothes_Shrink (-0.018)` DISPLACE BEFORE `ARMATURE` on clothed torso/clavicles/shoulders/legs."""
    if body_obj is None or body_obj.type != "MESH":
        return None
    inc = ("spine", "pelvis", "breast", "shoulder", "upper_arm", "thigh", "shin", "hip")
    exc = ("forearm", "wrist", "hand", "finger", "thumb", "neck", "head", "jaw", "eye", "face", "foot", "toe", "spine.005", "spine.006")
    sel = {g.index for g in body_obj.vertex_groups if any(t in g.name.lower() for t in inc) and not any(e in g.name.lower() for e in exc)}
    vg = body_obj.vertex_groups.get("UnderClothes_Shrink") or body_obj.vertex_groups.new(name="UnderClothes_Shrink")
    for v in body_obj.data.vertices:
        ax = abs(v.co.x)
        z_max = 1.565 if ax >= 0.060 else (1.530 if ax >= 0.045 else 1.510)
        if v.co.z > z_max or v.co.z < 0.055 or (v.co.z > 1.05 and ax > 0.340):
            continue
        w = 1.0 if (1.32 <= v.co.z <= z_max and ax >= 0.055) else sum(g.weight for g in v.groups if g.group in sel)
        if w > 0.12:
            vg.add([v.index], min(1.0, w), "REPLACE")
    mod = body_obj.modifiers.get("UnderClothes_Shrink") or body_obj.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
    mod.vertex_group, mod.strength, mod.mid_level = vg.name, -0.018, 0.0
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
    cur_idx = next((i for i, m in enumerate(body_obj.modifiers) if m == mod), None)
    if arm_idx is not None and cur_idx is not None and cur_idx > arm_idx:
        body_obj.modifiers.move(cur_idx, arm_idx)
    return mod


def equip_real_mhclo_wardrobe(body_obj: Any, arm: Any, col: Any, mats_char: dict[str, Any]) -> list[Any]:
    """Equip real sculpted 3D .mhclo range polo (welded & tucked), denim jeans, leather boots, belt & matte espresso hair."""
    import hero_revolver_target_props as TP
    if not _ASSETS_MHCLO_DIR.is_dir():
        cc0.ensure_makehuman_packs(("shirts01", "pants02", "shoes01"))
    m_shirt = _build_garment_pbr_mat("Mat_Target_MHCLO_RangePolo", _ASSETS_MHCLO_DIR / "shirt_polo", (), (), (0.056, 0.074, 0.040, 1.0), 1.0, 0.88, 0.24, (0.048, 0.064, 0.035, 1.0), 380.0, 0.16, spec=0.08, proc_col_b=(0.070, 0.090, 0.050, 1.0))
    m_pants = _build_garment_pbr_mat("Mat_Target_MHCLO_DenimJeans", _ASSETS_MHCLO_DIR / "pants_jeans", ("male-classic-jeans",), ("male-classic-jeans-norm",), (0.022, 0.042, 0.088, 1.0), 1.0, 0.88, 0.35, (0.018, 0.036, 0.078, 1.0), 420.0, 0.32, spec=0.08, multiply_tint=True, diag_twill=True)
    m_boots = _build_garment_pbr_mat("Mat_Target_MHCLO_TacticalBoots", _ASSETS_MHCLO_DIR / "boots_ankle", ("BootsAnkleM",), ("BootsAnkle-norm",), (0.048, 0.028, 0.015, 1.0), 0.82, 0.72, 0.04, (0.030, 0.020, 0.012, 1.0), 420.0, 0.18, spec=0.12, coat=0.0)
    m_hair = _build_hair_pbr_mat("Mat_Target_MHCLO_ShortHair", _ASSETS_MHCLO_DIR / "hair_short04", ("short04_diffuse",))
    m_brass = bpy.data.materials.new("Mat_Target_BeltBrass")
    m_brass.use_nodes = True
    _set_bsdf(m_brass.node_tree.nodes["Principled BSDF"], (("Base Color", (0.52, 0.36, 0.14, 1.0)), ("Metallic", 0.94), ("Roughness", 0.28)))
    shirt = load_mhclo_garment(_ASSETS_MHCLO_DIR / "shirt_polo" / "namuhekam_male_polo_shirt.mhclo", body_obj, arm, col, "Target_MHCLO_Shirt", m_shirt, normal_inflate_m=0.0055, body_normal_inflate=True)
    pants = load_mhclo_garment(_ASSETS_MHCLO_DIR / "pants_jeans" / "punkduck_male_classic_jeans.mhclo", body_obj, arm, col, "Target_MHCLO_Pants", m_pants, normal_inflate_m=0.0028)
    TP.weld_and_seal_polo(shirt, body_obj, pants)
    vg_sm = shirt.vertex_groups.new(name="PoloSeamSmooth")
    vg_sm.add([v.index for v in shirt.data.vertices if (1.064 <= v.co.z < 1.48) or (v.co.z < 1.535 and abs(v.co.x) > 0.10)], 1.0, "REPLACE")
    sm = shirt.modifiers.new("PoloSeamSmooth", "SMOOTH")
    sm.vertex_group, sm.factor, sm.iterations = vg_sm.name, 0.55, 4
    shirt.modifiers.move(len(shirt.modifiers) - 1, 0)
    cs = shirt.modifiers.new("RibSmooth", "CORRECTIVE_SMOOTH")
    cs.factor, cs.iterations, cs.smooth_type = 0.55, 6, "LENGTH_WEIGHTED"
    TP.add_polo_shrinkwraps(shirt, pants, body_obj)
    boots = load_mhclo_garment(_ASSETS_MHCLO_DIR / "boots_ankle" / "toigo_ankle_boots_male.mhclo", body_obj, arm, col, "Target_MHCLO_Boots", m_boots, normal_inflate_m=0.0020)
    hair = load_mhclo_garment(_ASSETS_MHCLO_DIR / "hair_short04" / "short04.mhclo", body_obj, arm, col, "Target_MHCLO_Hair", m_hair, scalp_offset_m=0.0090, shadow=False)
    for si in range(len(hair.data.materials)): hair.data.materials[si] = m_hair
    belt = build_3d_buckled_belt(body_obj, arm, col, mats_char["belt"], m_brass)
    apply_target_underclothes_shrink(body_obj)
    return [shirt, pants, boots, hair, belt]
