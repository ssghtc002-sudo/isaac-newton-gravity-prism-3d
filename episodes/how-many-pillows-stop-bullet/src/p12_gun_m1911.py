"""p12_gun_m1911.py — S3-12 QA4 Grounded Ransom-Rest GOYAL S MO ZEV/TTI Glock 9mm, Guide Rod & 9mm FMJ (<= 350 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import asset_bank, studio_animation as SA  # noqa: E402

# Barrel crown local coordinates inside Hero_V27_GlockBarrel (verified against Hero_V37_GoldBarrelMuzzle)
_BARREL_PIVOT_LOCAL, _BARREL_CROWN_IN_BARREL = Vector((-0.020, 0.0, 0.048)), Vector((0.1017, 0.0, 0.0))
_DEFAULT_GUN_VIS_WINS: tuple[tuple[int, int], ...] = ((1, 78), (446, 468), (619, 646))

def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for attr, val in vals.items(): setattr(obj, attr, val); obj.keyframe_insert(attr, frame=int(fr))

def _set_blur(obj: Any, on: bool) -> None:
    if obj is not None and hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = bool(on)

def _math(nt: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b, c)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]

def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp = True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = float(f0), float(f1)
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]

def _mix_rgba(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    setattr(nd.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, nd.inputs[0])
    for idx, val in ((6, a), (7, b)): (setattr(nd.inputs[idx], "default_value", val) if isinstance(val, tuple) else nt.links.new(val, nd.inputs[idx]))
    return nd.outputs[2]

def _make_metal_mat(
    name: str, ref_obj: Any, col_a: tuple[float, ...], col_b: tuple[float, ...],
    met: float, r0: float, r1: float, n_sc: float, bmp_s: float, bmp_d: float, aniso: float = 0.42, ao_d: float = 0.015,
) -> bpy.types.Material:
    """Local-space CNC machined metal shader (anodized black aluminum / brushed stainless steel)."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord"); tc.object = ref_obj
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = n_sc, 6.0, 0.56
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.only_local, ao.inputs["Distance"].default_value = True, ao_d
    nt.links.new(_mix_rgba(nt, ns.outputs["Fac"], col_a, col_b), ao.inputs["Color"])
    nt.links.new(_mix_rgba(nt, 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.62, 1.0), "MULTIPLY"), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = met; nt.links.new(_mr(nt, ns.outputs["Fac"], 0.2, 0.8, r0, r1), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = aniso
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, bmp_d
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def _patch_glock_slide_dlc(slide: Any) -> None:
    """Replace blotchy grey marble noise on Mat_V37_GlockSlide_DLC with crisp satin black DLC steel."""
    mat = bpy.data.materials.get("Mat_V37_GlockSlide_DLC")
    if mat is None: return
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    if slide is not None: tc.object = slide
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = (0.016, 0.017, 0.020, 1.0), 0.88, 0.24
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.32
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 650.0, 6.0, 0.55
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.04, 0.00008
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

def _bm_box(bm: Any, c: tuple[float, float, float], s: tuple[float, float, float], bev: float, mi: int, rot_z: float = 0.0) -> None:
    xf = Matrix.Translation(c) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
    vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=xf)["verts"])
    es = [e for e in bm.edges if e.verts[0] in vs and e.verts[1] in vs]
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index = mi
    if bev > 0.0:
        for f in bmesh.ops.bevel(bm, geom=es, offset=bev, segments=2, affect="EDGES", clamp_overlap=True).get("faces", ()): f.material_index, f.smooth = mi, True

def _bm_cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int, mi: int) -> None:
    v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0; ln = dv.length
    if ln < 1e-6: return
    xf = Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
    vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=ln, matrix=xf)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)

def _build_recoil_guide_rod(col: Any, gun_root: Any, mat_ss: bpy.types.Material) -> bpy.types.Object:
    """Machined stainless recoil spring guide rod (r=0.0038m) directly beneath gold barrel inside dust cover."""
    bm, gz = bmesh.new(), 0.0375
    _bm_cyl(bm, (0.004, 0.0, gz), (0.0748, 0.0, gz), 0.0038, 0.0038, 32, 0)
    _bm_cyl(bm, (0.0748, 0.0, gz), (0.0764, 0.0, gz), 0.0038, 0.0030, 32, 0)
    for k in range(11):
        x0 = 0.039 + 0.0030 * k; _bm_cyl(bm, (x0, 0.0, gz), (x0 + 0.0014, 0.0, gz), 0.00395, 0.00395, 24, 0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new("Mesh_Hero_P12_RecoilGuideRod"); me.materials.append(mat_ss)  # Append BEFORE bm.to_mesh()
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("Hero_P12_RecoilGuideRod", me); obj.parent, obj.location, obj.visible_shadow = gun_root, Vector((0.0, 0.0, 0.0)), True
    _set_blur(obj, False); col.objects.link(obj); return obj

def _build_ballistic_rest(col: Any, glock_pos: tuple[float, float, float], z_line: float) -> tuple[bpy.types.Object, bpy.types.Material]:
    """Grounded CNC Ransom-Rest pistol vise (clamps ONLY magwell base Z<=Z_LINE-0.105m) + steel tripod column to Z=0.0."""
    z_top, z_mag = z_line - 0.1055, z_line - 0.1195  # 1.0695m <= 1.070m; magwell bottom at 1.0561m
    jh, jcz, bm = z_top - (z_mag - 0.001), z_mag - 0.001 + 0.5 * (z_top - (z_mag - 0.001)), bmesh.new()
    for c, s, bev, mi in (  # CNC vise saddle, magwell cheek jaws (Z<=1.0695m), heel/toe lips & recoil pivot clevis
        ((0.0, 0.0, z_mag - 0.010), (0.044, 0.062, 0.020), 0.0022, 0), ((-0.0165, 0.0, jcz), (0.0102, 0.054, jh), 0.0016, 0),
        ((0.0165, 0.0, jcz), (0.0102, 0.054, jh), 0.0016, 0), ((0.0, -0.0285, z_mag + 0.0035), (0.032, 0.006, 0.009), 0.0012, 0),
        ((0.0, 0.0265, z_mag + 0.0035), (0.032, 0.006, 0.009), 0.0012, 0), ((-0.0185, 0.0, 1.012), (0.009, 0.042, 0.048), 0.0018, 0),
        ((0.0185, 0.0, 1.012), (0.009, 0.042, 0.048), 0.0018, 0), ((0.0, 0.0, 0.998), (0.026, 0.038, 0.060), 0.0020, 0),
    ): _bm_box(bm, c, s, bev, mi)
    for p0, p1, r0, r1, sg, mi in (  # Stainless bolts/knob/pivot axle + telescoping steel column + pedestal hub at Z=0.0
        ((-0.0245, -0.015, z_mag - 0.010), (0.0245, -0.015, z_mag - 0.010), 0.0036, 0.0036, 20, 1),
        ((-0.0245, 0.015, z_mag - 0.010), (0.0245, 0.015, z_mag - 0.010), 0.0036, 0.0036, 20, 1),
        ((0.022, 0.0, z_mag - 0.010), (0.027, 0.0, z_mag - 0.010), 0.0052, 0.0052, 24, 1),
        ((0.027, 0.0, z_mag - 0.010), (0.034, 0.0, z_mag - 0.010), 0.0082, 0.0078, 28, 1),
        ((-0.027, 0.0, 1.006), (0.027, 0.0, 1.006), 0.0072, 0.0072, 28, 1), ((-0.023, 0.0, 1.006), (-0.0285, 0.0, 1.006), 0.0102, 0.0096, 28, 1),
        ((0.023, 0.0, 1.006), (0.0285, 0.0, 1.006), 0.0102, 0.0096, 28, 1), ((0.0, -0.029, 0.992), (0.0, -0.019, 0.992), 0.0125, 0.0125, 28, 1),
        ((0.0, 0.0, 0.954), (0.0, 0.0, 0.970), 0.026, 0.024, 36, 0), ((0.0, 0.0, 0.880), (0.0, 0.0, 0.956), 0.0165, 0.0165, 32, 1),
        ((0.0, 0.0, 0.848), (0.0, 0.0, 0.884), 0.028, 0.027, 36, 0), ((0.0, 0.0, 0.861), (0.0, 0.0, 0.870), 0.0295, 0.0295, 36, 1),
        ((0.026, 0.0, 0.866), (0.044, 0.0, 0.866), 0.0036, 0.0036, 18, 1), ((0.0, 0.0, 0.400), (0.0, 0.0, 0.850), 0.0225, 0.0225, 36, 0),
        ((0.0, 0.0, 0.372), (0.0, 0.0, 0.404), 0.0305, 0.0295, 36, 0), ((0.0, 0.0, 0.040), (0.0, 0.0, 0.375), 0.0265, 0.0265, 36, 0),
        ((0.0, 0.0, 0.000), (0.0, 0.0, 0.014), 0.056, 0.058, 48, 0), ((0.0, 0.0, 0.014), (0.0, 0.0, 0.048), 0.060, 0.048, 48, 0),
    ): _bm_cyl(bm, p0, p1, r0, r1, sg, mi)
    for deg in (30.0, 150.0, 270.0):
        ang = math.radians(deg); ca, sa = math.cos(ang), math.sin(ang)
        _bm_box(bm, (0.125 * ca, 0.125 * sa, 0.024), (0.205, 0.028, 0.022), 0.0032, 0, rot_z=ang)
        _bm_cyl(bm, (0.225 * ca, 0.225 * sa, 0.000), (0.225 * ca, 0.225 * sa, 0.015), 0.027, 0.024, 32, 1)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new("Mesh_Prop_P12_BallisticRest"); obj = bpy.data.objects.new("Prop_P12_BallisticRest", me)
    mat_blk = _make_metal_mat("Mat_P12_RestAnodizedBlack", obj, (0.016, 0.018, 0.022, 1.0), (0.026, 0.028, 0.033, 1.0), 0.84, 0.28, 0.36, 520.0, 0.05, 0.00012, 0.30, 0.02)
    mat_ss = _make_metal_mat("Mat_P12_RestStainlessSteel", obj, (0.52, 0.55, 0.59, 1.0), (0.64, 0.67, 0.71, 1.0), 0.96, 0.18, 0.25, 220.0, 0.04, 0.00010, 0.52, 0.01)
    me.materials.append(mat_blk); me.materials.append(mat_ss)  # Blender 5.3: append materials BEFORE bm.to_mesh()
    bm.to_mesh(me); bm.free(); obj.location, obj.visible_shadow = Vector((glock_pos[0], glock_pos[1] - 0.077, 0.0)), True
    _set_blur(obj, False); col.objects.link(obj); return obj, mat_ss

def _make_bullet_mats(bullet_obj: Any) -> list[bpy.types.Material]:
    """Local-space photoreal 9mm FMJ copper-brass jacket & dark oxidized metallic pewter-lead rear core."""
    m_cu = bpy.data.materials.new("Mat_P12_BulletCopperJacket"); m_cu.use_nodes = True; nt = m_cu.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    tc.object, mp.inputs["Scale"].default_value = bullet_obj, (1.8, 30.0, 30.0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns_b = nt.nodes.new("ShaderNodeTexNoise"); ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value, ns_b.inputs["Roughness"].default_value = 135.0, 7.0, 0.58
    ns_w = nt.nodes.new("ShaderNodeTexNoise"); ns_w.inputs["Scale"].default_value, ns_w.inputs["Detail"].default_value, ns_w.inputs["Roughness"].default_value = 34.0, 5.0, 0.60
    nt.links.new(mp.outputs["Vector"], ns_b.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns_w.inputs["Vector"])
    mix_f = _math(nt, "MULTIPLY_ADD", ns_w.outputs["Fac"], 0.65, _math(nt, "MULTIPLY", ns_b.outputs["Fac"], 0.35), clamp=True)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.only_local, ao.inputs["Distance"].default_value = True, 0.004
    nt.links.new(_mix_rgba(nt, mix_f, (0.98, 0.68, 0.22, 1.0), (0.76, 0.44, 0.12, 1.0)), ao.inputs["Color"])
    nt.links.new(_mix_rgba(nt, 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.68, 1.0), "MULTIPLY"), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.94; nt.links.new(_mr(nt, mix_f, 0.15, 0.85, 0.13, 0.24), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.48
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.09, 0.00008
    nt.links.new(ns_b.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Matte dark oxidized charcoal-lead rear core (kills pale-white rim bounce at f0660-0690!)
    m_ld = bpy.data.materials.new("Mat_P12_BulletLeadCore"); m_ld.use_nodes = True; nt2 = m_ld.node_tree; nt2.nodes.clear()
    out2, bsdf2 = nt2.nodes.new("ShaderNodeOutputMaterial"), nt2.nodes.new("ShaderNodeBsdfPrincipled")
    tc2, sep2 = nt2.nodes.new("ShaderNodeTexCoord"), nt2.nodes.new("ShaderNodeSeparateXYZ"); tc2.object = bullet_obj; nt2.links.new(tc2.outputs["Object"], sep2.inputs["Vector"])
    rad2 = _math(nt2, "SQRT", _math(nt2, "MAXIMUM", _math(nt2, "ADD", _math(nt2, "MULTIPLY", sep2.outputs["Y"], sep2.outputs["Y"]), _math(nt2, "MULTIPLY", sep2.outputs["Z"], sep2.outputs["Z"])), 1e-8))
    rings_h = _mr(nt2, _math(nt2, "SINE", _math(nt2, "MULTIPLY", rad2, 4200.0)), -1.0, 1.0, 0.0, 1.0)
    ns2 = nt2.nodes.new("ShaderNodeTexNoise"); ns2.inputs["Scale"].default_value, ns2.inputs["Detail"].default_value, ns2.inputs["Roughness"].default_value = 180.0, 7.0, 0.64
    vor2 = nt2.nodes.new("ShaderNodeTexVoronoi"); vor2.inputs["Scale"].default_value = 320.0
    nt2.links.new(tc2.outputs["Object"], ns2.inputs["Vector"]); nt2.links.new(tc2.outputs["Object"], vor2.inputs["Vector"])
    grain = _math(nt2, "MULTIPLY_ADD", rings_h, 0.36, _math(nt2, "MULTIPLY_ADD", ns2.outputs["Fac"], 0.42, _math(nt2, "MULTIPLY", vor2.outputs["Distance"], 0.22)), clamp=True)
    ao2 = nt2.nodes.new("ShaderNodeAmbientOcclusion"); ao2.only_local, ao2.inputs["Distance"].default_value = True, 0.003
    nt2.links.new(_mix_rgba(nt2, grain, (0.012, 0.013, 0.016, 1.0), (0.028, 0.030, 0.036, 1.0)), ao2.inputs["Color"])
    nt2.links.new(_mix_rgba(nt2, 1.0, ao2.outputs["Color"], _mr(nt2, ao2.outputs["AO"], 0.0, 1.0, 0.58, 1.0), "MULTIPLY"), bsdf2.inputs["Base Color"])
    bsdf2.inputs["Metallic"].default_value = 0.08; nt2.links.new(_mr(nt2, grain, 0.15, 0.85, 0.86, 0.95), bsdf2.inputs["Roughness"])
    if "Anisotropic" in bsdf2.inputs: bsdf2.inputs["Anisotropic"].default_value = 0.10
    if "Specular IOR Level" in bsdf2.inputs: bsdf2.inputs["Specular IOR Level"].default_value = 0.05
    bmp2 = nt2.nodes.new("ShaderNodeBump"); bmp2.inputs["Strength"].default_value, bmp2.inputs["Distance"].default_value = 0.22, 0.00012
    nt2.links.new(grain, bmp2.inputs["Height"]); nt2.links.new(bmp2.outputs["Normal"], bsdf2.inputs["Normal"]); nt2.links.new(bsdf2.outputs["BSDF"], out2.inputs["Surface"])
    return [m_cu, m_ld]

def _upgrade_bullet_9mm_mesh(bullet: Any, C: Any) -> None:
    """Replace bullet mesh with authentic 9x19mm FMJ: smooth copper jacket + brass base rim + oxidized lead core."""
    L, R, n_seg, twist = float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)), 96, 2.0 * math.pi / 0.25
    prof: list[tuple[float, float, int]] = [
        (-0.968 * L, 0.14 * R, 1), (-0.972 * L, 0.36 * R, 1), (-0.977 * L, 0.56 * R, 1), (-0.980 * L, 0.68 * R, 1),
        (-0.992 * L, 0.70 * R, 0), (-1.000 * L, 0.72 * R, 0), (-1.000 * L, 0.84 * R, 0), (-0.996 * L, 0.91 * R, 0),
        (-0.986 * L, 0.96 * R, 0), (-0.968 * L, 0.992 * R, 0), (-0.935 * L, 1.000 * R, 0), (-0.800 * L, 1.000 * R, 0),
        (-0.675 * L, 1.000 * R, 0), (-0.668 * L, 0.984 * R, 0), (-0.658 * L, 0.984 * R, 0), (-0.651 * L, 1.000 * R, 0),
        (-0.500 * L, 1.000 * R, 0), (-0.365 * L, 1.000 * R, 0), (-0.348 * L, 0.990 * R, 0),
    ]
    for u in (0.10, 0.22, 0.34, 0.46, 0.58, 0.69, 0.79, 0.88, 0.94, 0.98, 1.00):
        prof.append((-0.348 * L * (1.0 - u), max(0.025, 0.990 * (max(0.0, 1.0 - (u ** 2.12)) ** 0.49)) * R, 0))
    bm, rings = bmesh.new(), []
    for xv, base_r, _mi in prof:
        rw = (SA.smoothstep(-0.930 * L, -0.890 * L, xv) * (1.0 - SA.smoothstep(-0.395 * L, -0.365 * L, xv))) if base_r >= 0.995 * R else 0.0
        rings.append([bm.verts.new((xv, rad * math.cos(ang), rad * math.sin(ang))) for s in range(n_seg) for ang in (2.0 * math.pi * s / float(n_seg),)
                      for rad in (base_r + rw * (-0.000045 * SA.smoothstep(0.25, 0.55, math.cos(6.0 * (ang - twist * (xv + L))))),)])
    c_base, c_nose = bm.verts.new((-0.966 * L, 0.0, 0.0)), bm.verts.new((0.0, 0.0, 0.0))
    for s in range(n_seg):
        f = bm.faces.new((c_base, rings[0][(s + 1) % n_seg], rings[0][s])); f.smooth, f.material_index = True, 1
        fn = bm.faces.new((rings[-1][s], rings[-1][(s + 1) % n_seg], c_nose)); fn.smooth, fn.material_index = True, 0
    for i in range(len(rings) - 1):
        mi = prof[i][2] if prof[i][2] == prof[i + 1][2] else prof[i + 1][2]
        for s in range(n_seg):
            sn = (s + 1) % n_seg; f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s])); f.smooth, f.material_index = True, mi
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    mats = _make_bullet_mats(bullet); new_me = bpy.data.meshes.new("Mesh_Hero_P12_Bullet9mmFMJ")
    for m in mats: new_me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh()
    bm.to_mesh(new_me); bm.free(); old_me = bullet.data; bullet.data = new_me
    if old_me is not None and old_me.users == 0: bpy.data.meshes.remove(old_me)

def _glock_recoil_state(ff: float, f_s1: int, f_s2: int, C: Any) -> tuple[float, float, float, float]:
    """Return `(slide_dx, kick_pitch_deg, kick_dx, barrel_tilt_deg)` — coaxial f0..f0+2, blowback f0+3+ clamped -0.026m."""
    _ = C; sl_dx, kp_sum, kx_sum = 0.0, 0.0, 0.0
    for f0 in (f_s1, f_s2):
        dt = ff - (float(f0) + 2.5)  # Strictly 0.0 on f0..f0+2 (f2,f4,f626,f628); blowback initiates on f0+3 (f5,f629)!
        if 0.0 < dt <= 24.5:
            if dt <= 1.5: sl_dx += -0.026 * (1.0 - (1.0 - max(0.0, min(1.0, dt / 1.5))) ** 2.6)
            elif dt <= 21.5: sl_dx += -0.026 * (1.0 - SA.smoothstep(1.5, 21.5, dt))
            if dt <= 4.5: u = SA.smoothstep(0.0, 4.5, dt); kp_sum += u; kx_sum += u
            else:
                u = (dt - 4.5) / 20.0; d = math.exp(-3.2 * u) * math.cos(math.pi * 1.10 * u) * (1.0 - u)
                kp_sum += max(-0.10, d); kx_sum += max(-0.06, d)
    sl_dx = max(-0.026, min(0.0, sl_dx))
    return sl_dx, 3.2 * kp_sum, -0.0055 * kx_sum, 1.6 * SA.smoothstep(0.004, 0.026, abs(sl_dx))

def _make_crown_pos_fn(glock_pos: tuple[float, float, float], rot_z: float, f_s1: int, f_s2: int, C: Any) -> Any:
    """Exact deterministic world-space barrel crown center `(x, y, z)` including live recoil & barrel tilt."""
    m_glock = Matrix.Translation(glock_pos) @ Euler((0.0, 0.0, rot_z), "XYZ").to_matrix().to_4x4()
    def _crown_world(f: float) -> tuple[float, float, float]:
        _sl, p_deg, kx, t_deg = _glock_recoil_state(float(f), f_s1, f_s2, C)
        m_gun = Matrix.Translation((kx, 0.0, 0.0012 * max(0.0, p_deg / 3.2))) @ Euler((0.0, -math.radians(p_deg), 0.0), "XYZ").to_matrix().to_4x4()
        m_bar = Matrix.Translation(_BARREL_PIVOT_LOCAL) @ Euler((0.0, -math.radians(t_deg), 0.0), "XYZ").to_matrix().to_4x4()
        p = m_glock @ m_gun @ m_bar @ _BARREL_CROWN_IN_BARREL; return (float(p.x), float(p.y), float(p.z))
    return _crown_world

def _animate_glock_cycle(gun_root: Any, slide: Any, barrel: Any, trigger: Any, C: Any, tf: int) -> None:
    """Drive trigger squeeze (f1, f625), delayed slide blowback (f0+3+, max -0.026m), barrel tilt & recoil kick."""
    f_s1, f_s2 = int(C.EV.get("shot1_fire", 2)), int(C.EV.get("shot2_fire", 626))
    slide_rest = Vector(slide.location) if slide is not None else Vector((0.0, 0.0, 0.0))
    barrel_rest = Euler(barrel.rotation_euler, "XYZ") if barrel is not None else Euler((0.0, 0.0, 0.0), "XYZ")
    trig_rest_y = float(trigger.rotation_euler.y) if trigger is not None else math.radians(10.0)
    kfs: set[int] = {1, tf}
    for f0 in (f_s1, f_s2): kfs.update(range(max(1, f0 - 4), min(tf, f0 + 30) + 1))
    for fr in sorted(kfs):
        sl_dx, p_deg, kx, t_deg = _glock_recoil_state(float(fr), f_s1, f_s2, C)
        _kf(gun_root, fr, location=Vector((kx, 0.0, 0.0012 * max(0.0, p_deg / 3.2))), rotation_euler=Euler((0.0, -math.radians(p_deg), 0.0), "XYZ"))
        if slide is not None: _kf(slide, fr, location=slide_rest + Vector((sl_dx, 0.0, 0.0)))
        if barrel is not None: _kf(barrel, fr, rotation_euler=Euler((barrel_rest.x, barrel_rest.y - math.radians(t_deg), barrel_rest.z), "XYZ"))
        if trigger is not None:
            sq = max((((0.62 if fr == f0 - 1 else SA.smoothstep(f0 - 3, f0, fr)) * (1.0 - SA.smoothstep(f0 + 6, f0 + 16, fr))) if f0 - 3 <= fr <= f0 + 16 else 0.0) for f0 in (f_s1, f_s2))
            _kf(trigger, fr, rotation_euler=Euler((0.0, trig_rest_y + math.radians(15.0 * sq), 0.0), "XYZ"))
    anim_objs = [o for o in (gun_root, slide, barrel, trigger) if o is not None]
    SA.set_fcurve_interp(anim_objs, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(anim_objs, "CONSTANT", frames=[f_s1 + 30, max(1, f_s2 - 4)])

def _animate_bullet_9mm(bullet: Any, C: Any, tf: int) -> Any:
    """Unparent Hero_V27_Bullet into World Space on exact bore axis Z=C.Z_LINE, spinning axially along C.bullet_pos_at."""
    bullet.parent = None; bullet.matrix_parent_inverse.identity()
    bullet.scale, bullet.rotation_mode, bullet.visible_shadow = Vector((1.0, 1.0, 1.0)), "XYZ", True; _set_blur(bullet, True)
    f_s1, f_s2 = int(C.EV.get("shot1_fire", 2)), int(C.EV.get("shot2_fire", 626))
    f_p1, f_hx = int(C.EV.get("single_pillow_hit", 296)), int(C.EV.get("head_exit", 358))
    f_rw0, f_rw1 = int(C.EV.get("rewind_start", 382)), int(C.EV.get("rewind_end", 460))
    f_ent, f_stp = int(C.EV.get("stack_entry", 704)), int(C.EV.get("bullet_stop", 1098))
    spin_rad, prev_y, spin_map, vis_list = 0.0, float(C.bullet_pos_at(1.0)[1]), {1: 0.0}, []
    for fr in range(1, tf + 1):
        py = float(C.bullet_pos_at(float(fr))[1]); dy, prev_y = py - prev_y, py
        if fr > 1 and abs(dy) < 0.75: spin_rad += dy * (2.0 * math.pi / 0.10)
        spin_map[fr] = spin_rad; vis_list.append((fr, bool(C.bullet_visible_at(fr))))
    kfs: set[int] = set(range(1, tf + 1, 2)) | {1, tf} | {min(tf, int(c) + o) for c in getattr(C, "HARD_CUT_PRE_FRAMES", ()) for o in (0, 1)}
    for a, b in ((1, min(tf, f_s1 + 24)), (max(1, f_p1 - 12), min(tf, f_hx + 18)), (max(1, f_rw0 - 4), min(tf, f_rw1 + 8)),
                 (max(1, f_s2 - 2), min(tf, f_ent + 12)), (max(1, f_stp - 48), min(tf, f_stp + 16))): kfs.update(range(a, b + 1))
    for fr in sorted(kfs):
        px, py, pz = C.bullet_pos_at(float(fr))
        _kf(bullet, fr, location=Vector((float(px), float(py), float(pz))), rotation_euler=Euler((spin_map[fr], 0.0, 0.5 * math.pi), "XYZ"))
    SA.set_fcurve_interp(bullet, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(bullet, "CONSTANT", frames=[max(1, f_s1 - 1), f_rw1, max(1, f_s2 - 1)])
    SA.keyframe_visibility(bullet, [(fr, v) for i, (fr, v) in enumerate(vis_list) if i == 0 or v != vis_list[i - 1][1]], total_frames=tf)
    return bullet

def _animate_brass_casing(casing: Any, eject_world: tuple[float, float, float], C: Any, fps: int, tf: int) -> Any:
    """Unparent Hero_V27_BrassCasing and eject spinning 9mm brass from port starting strictly at f0+3 (f5, f629)."""
    casing.parent = None; casing.matrix_parent_inverse.identity()
    casing.scale, casing.rotation_mode, casing.visible_shadow = Vector((1.0, 1.0, 1.0)), "XYZ", True; _set_blur(casing, True)
    f_s1, f_s2 = int(C.EV.get("shot1_fire", 2)), int(C.EV.get("shot2_fire", 626))
    f_bc2 = int(C.EV.get("bullet_cam_2", f_s2 + 18))
    wins = [(f_s1 + 3, min(tf, f_s1 + 26)), (f_s2 + 3, min(tf, max(f_s2 + 16, f_bc2)))]
    ej = Vector(eject_world)
    for si, (f0, f1) in enumerate(wins):
        vel = Vector((0.46, -0.18, 0.94)) if si == 0 else Vector((0.50, -0.16, 0.98))
        for off in range(0, f1 - f0 + 1):
            t = off / float(fps); ang = 12.0 * 2.0 * math.pi * t
            _kf(casing, f0 + off, location=ej + vel * t + Vector((0.0, 0.0, -4.9 * t * t)),
                rotation_euler=Euler((0.35 + 0.78 * ang, -0.25 + 0.52 * ang, 0.55 - 0.88 * ang), "XYZ"))
    SA.set_fcurve_interp(casing, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(casing, "CONSTANT", frames=[wins[0][1], max(1, wins[1][0] - 1)])
    SA.keyframe_visibility(casing, wins, total_frames=tf); return casing

def build_m1911_and_bullet(scene: Any, col: Any, C: Any, env_root: Any = None) -> dict[str, Any]:
    """Load GOYAL S MO ZEV/TTI Glock 9mm + grounded Ransom-Rest + stainless guide rod + upgraded 9mm FMJ & brass."""
    _ = env_root; fps, tf = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1440))
    y_muz, z_line = float(getattr(C, "Y_MUZZLE", -1.350)), float(getattr(C, "Z_LINE", 1.175))
    glock_pos = tuple(float(v) for v in getattr(C, "GLOCK_ROOT_POS", (0.0, y_muz - 0.077, z_line - 0.048)))
    rot_z, f_s1, f_s2 = math.radians(float(getattr(C, "GLOCK_ROOT_ROT_Z_DEG", 90.0))), int(C.EV.get("shot1_fire", 2)), int(C.EV.get("shot2_fire", 626))
    glock = asset_bank.load_goyal_glock(scene, location=glock_pos, rotation=(0.0, 0.0, rot_z))
    glock_root, by_name, gun_col = glock["root"], glock["by_name"], glock.get("collection") or col or scene.collection
    gun_root, slide, barrel = by_name.get("Hero_V27_GunRoot", glock_root), by_name.get("Hero_V27_GlockSlide"), by_name.get("Hero_V27_GlockBarrel")
    trigger, brand, bullet, casing = by_name.get("Hero_V27_GlockTrigger"), by_name.get("Brand_V27_GoyalSMo"), glock["bullet"], glock["casing"]
    for act in list(bpy.data.actions):
        if "V27_" in act.name or "V37_" in act.name: bpy.data.actions.remove(act, do_unlink=True)
    gun_meshes: list[Any] = []
    for o in glock["objects"]:
        o.animation_data_clear()
        if getattr(o, "data", None) is not None and hasattr(o.data, "animation_data_clear"): o.data.animation_data_clear()
        sk = getattr(getattr(o, "data", None), "shape_keys", None)
        if sk is not None:
            sk.animation_data_clear()
            for kb in sk.key_blocks:
                if kb.name != "Basis": kb.value = 0.0
        if "PowderGlint" in o.name: o.hide_render = o.hide_viewport = True; continue
        if o in (bullet, casing): continue
        if o.type in ("MESH", "FONT"): o.hide_render = o.hide_viewport = False; _set_blur(o, False); gun_meshes.append(o)
    _patch_glock_slide_dlc(slide)
    rest_obj, mat_ss = _build_ballistic_rest(gun_col, glock_pos, z_line)
    guide_rod = _build_recoil_guide_rod(gun_col, gun_root, mat_ss)
    gun_meshes.extend([rest_obj, guide_rod])
    _animate_glock_cycle(gun_root, slide, barrel, trigger, C, tf)
    gun_vis_wins = [(int(a), int(b)) for a, b in getattr(C, "GUN_VIS_WINDOWS", _DEFAULT_GUN_VIS_WINS)]
    for o in gun_meshes: SA.keyframe_visibility(o, gun_vis_wins, total_frames=tf)
    _upgrade_bullet_9mm_mesh(bullet, C); _animate_bullet_9mm(bullet, C, tf)
    eject_world = (0.011, y_muz - 0.088, z_line + 0.008); _animate_brass_casing(casing, eject_world, C, fps, tf)
    crown_pos_fn = _make_crown_pos_fn(glock_pos, rot_z, f_s1, f_s2, C)
    return {
        "gun_root": gun_root, "glock_root": glock_root, "slide": slide, "slide_mesh": slide, "barrel": barrel,
        "trigger": trigger, "bullet": bullet, "brass": casing, "brand": brand, "brands": [brand] if brand else [],
        "ballistic_rest": rest_obj, "guide_rod": guide_rod, "glove_hand": None, "gun_meshes": gun_meshes,
        "muzzle_loc": crown_pos_fn(1.0), "crown_pos_fn": crown_pos_fn, "eject_port_world": eject_world,
    }
