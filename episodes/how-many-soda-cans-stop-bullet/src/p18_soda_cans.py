"""p18_soda_cans.py — 12x 12oz GOYAL COLA Cans, 2K Label, Cylindrical Ruptures, Can 11 Entry/Exit & Can 12 Drops (<=350L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p18_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

def _mk_mat(name: str, types: tuple[str, ...]) -> tuple[Any, Any, list[Any]]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    return m, nt, [nt.nodes.new(t) for t in types]

def _wire(nt: Any, links: tuple[tuple[Any, Any], ...]) -> None:
    for s, d in links: nt.links.new(s, d)

def _set_in(node: Any, kvs: dict[str, Any]) -> None:
    for k, v in kvs.items():
        if k in node.inputs: node.inputs[k].default_value = v

def _add_face(bm: Any, verts: tuple[Any, ...], mat_idx: int = 0) -> None:
    f = bm.faces.new(verts); f.smooth, f.material_index = True, mat_idx

def _new_mesh_obj(name: str, bm: Any, mats: list[Any], col: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh); obj.location = loc
    if parent is not None: obj.parent = parent
    col.objects.link(obj); return obj

def _load_label_image() -> Any:
    """Load & pack crisp 2048x1024 PIL-rendered GOYAL COLA label PNG from episode assets."""
    cands = (_EP_SRC.parent / "assets" / "goyal_cola_label_2k.png", Path("/opt/newton_repo/episodes/how-many-soda-cans-stop-bullet/assets/goyal_cola_label_2k.png"))
    for p in cands:
        if p.is_file():
            img = bpy.data.images.load(str(p), check_existing=True)
            img.name, img.colorspace_settings.name = "P18_GoyalCola_Label_2K", "sRGB"
            try: img.pack()
            except Exception: pass
            return img
    raise FileNotFoundError(f"Missing 2K label texture goyal_cola_label_2k.png in {[str(p) for p in cands]}")


def _build_feathered_fluid_mat(name: str, rgba: tuple[float, ...], rough: float, trans: float, sss: float, nsc: float, lwb: float, bmps: float) -> Any:
    """Backlit translucent liquid/foam shader with Facing+Noise feathered edges & Is Shadow Ray bypass."""
    m, nt, (out, bsdf, tr, lp, lw, tc, noi, mr, mul, mxa, mxs, bmp) = _mk_mat(name, (
        "ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath",
        "ShaderNodeLayerWeight", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange",
        "ShaderNodeMath", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeBump",
    ))
    _set_in(bsdf, {"Base Color": rgba, "Roughness": rough, "IOR": 1.34, "Subsurface Weight": sss})
    if trans > 0.0: _set_in(bsdf, {"Transmission Weight": trans, "Coat Weight": 0.55, "Coat Roughness": 0.04})
    _set_in(lw, {"Blend": lwb}); _set_in(noi, {"Scale": nsc, "Detail": 6.0}); mr.clamp = True
    _set_in(mr, {"From Min": 0.20, "From Max": 0.92, "To Min": 0.04, "To Max": 0.90})
    mul.operation, mul.use_clamp = "MULTIPLY", True; _set_in(bmp, {"Strength": bmps, "Distance": 0.0013})
    _wire(nt, (
        (tc.outputs["Object"], noi.inputs["Vector"]), (noi.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]),
        (lw.outputs["Facing"], mr.inputs["Value"]), (mr.outputs["Result"], mul.inputs[0]), (noi.outputs["Fac"], mul.inputs[1]),
        (mul.outputs["Value"], mxa.inputs["Fac"]), (bsdf.outputs["BSDF"], mxa.inputs[1]), (tr.outputs["BSDF"], mxa.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]), (mxa.outputs["Shader"], mxs.inputs[1]), (tr.outputs["BSDF"], mxs.inputs[2]), (mxs.outputs["Shader"], out.inputs["Surface"]),
    ))
    return m


def _build_materials() -> dict[str, Any]:
    """Create 2K GOYAL COLA crimson anodized aluminum + Voronoi(95) cold condensation drops, brushed alum, soda & foam."""
    m_body, nt, (out, bsdf, tc, tex, noi, mr, bmp, mp, vor, dmr, cmr, crm, rmx, dbmp) = _mk_mat("P18_Can_Body_Lacquer", (
        "ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexImage", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeBump",
        "ShaderNodeMapping", "ShaderNodeTexVoronoi", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeBump",
    ))
    tex.image, tex.interpolation = _load_label_image(), "Cubic"
    _set_in(bsdf, {"Metallic": 0.88, "Roughness": 0.20, "Coat Weight": 0.72, "Coat Roughness": 0.03, "Anisotropic": 0.50, "Specular IOR Level": 0.58})
    _set_in(noi, {"Scale": 180.0, "Detail": 5.0}); _set_in(mr, {"From Min": 0.25, "From Max": 0.75, "To Min": 0.175, "To Max": 0.225}); _set_in(bmp, {"Strength": 0.035, "Distance": 0.00018})
    mp.inputs["Scale"].default_value = (2.2, 2.2, 1.75); _set_in(vor, {"Scale": 95.0}); vor.feature = "F1"
    dmr.interpolation_type, dmr.clamp = "SMOOTHSTEP", True; _set_in(dmr, {"From Min": 0.02, "From Max": 0.36, "To Min": 1.0, "To Max": 0.0})
    cmr.clamp, crm.clamp = True, True; _set_in(cmr, {"To Min": 0.24, "To Max": 1.0}); _set_in(crm, {"To Min": 0.14, "To Max": 0.018})
    rmx.data_type, rmx.clamp_factor, rmx.inputs[3].default_value = "FLOAT", True, 0.028; _set_in(dbmp, {"Strength": 0.42, "Distance": 0.00085})
    _wire(nt, (
        (tc.outputs["UV"], tex.inputs["Vector"]), (tex.outputs["Color"], bsdf.inputs["Base Color"]),
        (tc.outputs["Object"], noi.inputs["Vector"]), (noi.outputs["Fac"], mr.inputs["Value"]), (noi.outputs["Fac"], bmp.inputs["Height"]),
        (tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], vor.inputs["Vector"]), (vor.outputs["Distance"], dmr.inputs["Value"]),
        (dmr.outputs["Result"], cmr.inputs["Value"]), (cmr.outputs["Result"], bsdf.inputs["Coat Weight"]),
        (dmr.outputs["Result"], crm.inputs["Value"]), (crm.outputs["Result"], bsdf.inputs["Coat Roughness"]),
        (dmr.outputs["Result"], rmx.inputs[0]), (mr.outputs["Result"], rmx.inputs[2]), (rmx.outputs[0], bsdf.inputs["Roughness"]),
        (dmr.outputs["Result"], dbmp.inputs["Height"]), (bmp.outputs["Normal"], dbmp.inputs["Normal"]), (dbmp.outputs["Normal"], bsdf.inputs["Normal"]),
        (bsdf.outputs["BSDF"], out.inputs["Surface"]),
    ))
    m_alu, nt, (out, bsdf, tc, noi, bmp) = _mk_mat("P18_Can_Raw_Aluminum", ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
    _set_in(bsdf, {"Base Color": (0.90, 0.92, 0.94, 1.0), "Metallic": 0.96, "Roughness": 0.14, "Anisotropic": 0.58}); _set_in(noi, {"Scale": 240.0, "Detail": 6.0}); _set_in(bmp, {"Strength": 0.05, "Distance": 0.00018})
    _wire(nt, ((tc.outputs["Object"], noi.inputs["Vector"]), (noi.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])))
    m_in, nt, (out, bsdf, tc, noi, bmp) = _mk_mat("P18_Can_Dark_Interior", ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
    _set_in(bsdf, {"Base Color": (0.065, 0.048, 0.040, 1.0), "Metallic": 0.78, "Roughness": 0.42, "Anisotropic": 0.35}); _set_in(noi, {"Scale": 180.0, "Detail": 5.0}); _set_in(bmp, {"Strength": 0.06, "Distance": 0.0002})
    _wire(nt, ((tc.outputs["Object"], noi.inputs["Vector"]), (noi.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])))
    m_drop, nt, (out, bsdf, tr, lp, mxs) = _mk_mat("P18_Condensation_Water", ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    _set_in(bsdf, {"Base Color": (0.99, 0.995, 1.0, 1.0), "IOR": 1.333, "Roughness": 0.02, "Transmission Weight": 0.98, "Specular IOR Level": 0.55})
    _wire(nt, ((lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]), (bsdf.outputs["BSDF"], mxs.inputs[1]), (tr.outputs["BSDF"], mxs.inputs[2]), (mxs.outputs["Shader"], out.inputs["Surface"])))
    return {
        "can_body": m_body, "can_alu": m_alu, "can_inner": m_in, "water_drop": m_drop,
        "soda_amber": _build_feathered_fluid_mat("P18_Soda_Amber_Liquid", (0.55, 0.16, 0.015, 1.0), 0.08, 0.88, 0.15, 26.0, 0.34, 0.22),
        "soda_foam": _build_feathered_fluid_mat("P18_Soda_Foam", (0.88, 0.75, 0.56, 1.0), 0.42, 0.0, 0.45, 48.0, 0.44, 0.34),
    }
def _add_pull_tab(bm: Any, mat_idx: int = 1) -> None:
    """Riveted beveled aluminum pull-tab loop seated flush on recessed top lid (`z=0.1176`)."""
    zl = 0.1176
    rb = [bm.verts.new((0.0022 * math.cos(2.0 * math.pi * k / 12), 0.0022 * math.sin(2.0 * math.pi * k / 12), zl)) for k in range(12)]
    rt = [bm.verts.new((0.0019 * math.cos(2.0 * math.pi * k / 12), 0.0019 * math.sin(2.0 * math.pi * k / 12), zl + 0.0014)) for k in range(12)]
    for k in range(12): _add_face(bm, (rb[k], rb[(k + 1) % 12], rt[(k + 1) % 12], rt[k]), mat_idx)
    _add_face(bm, tuple(rt), mat_idx)
    nt, rob, rot, rib, rit = 20, [], [], [], []
    for k in range(nt):
        ca, sa = math.cos(2.0 * math.pi * k / nt), math.sin(2.0 * math.pi * k / nt)
        xo, yo, xi, yi = 0.0055 + 0.0110 * ca, 0.0068 * sa, 0.0072 + 0.0062 * ca, 0.0038 * sa
        lo, li = max(0.0, (xo - 0.002) * 0.06), max(0.0, (xi - 0.002) * 0.06)
        rob.append(bm.verts.new((xo, yo, zl + 0.0005 + lo))); rot.append(bm.verts.new((xo * 0.985, yo * 0.96, zl + 0.0015 + lo)))
        rib.append(bm.verts.new((xi, yi, zl + 0.0005 + li))); rit.append(bm.verts.new((xi * 1.01, yi * 1.03, zl + 0.0015 + li)))
    for k in range(nt):
        nk = (k + 1) % nt
        for q in ((rob[k], rob[nk], rot[nk], rot[k]), (rot[k], rot[nk], rit[nk], rit[k]), (rit[k], rit[nk], rib[nk], rib[k]), (rib[k], rib[nk], rob[nk], rob[k])): _add_face(bm, q, mat_idx)


def _build_can_object(idx: int, mats: dict[str, Any], col: Any) -> tuple[Any, dict[int, tuple[int, int, float]]]:
    """48-seg 12oz can (`Ø66x122mm`, Z=0 grounded) with per-can UV yaw, dark interior & smooth torn petals."""
    n_seg, n_sec, split_p, rf = 48, 8, idx < 11, C.CAN_RAD
    spp, z_lo, z_hi, z_mid = n_seg // n_sec, 0.0240, 0.0940, C.Z_LINE - C.Z_TABLE_TOP
    pillars = {3, 7} if idx < 9 else ({0, 3, 4, 7} if idx == 9 else {3, 4, 7})  # Can 10 keeps smooth +X side; tears on +Y/-Y!
    bot_p = [(0.0072, 0.0155, 1), (0.0018, 0.0238, 1), (0.0000, 0.0256, 1), (0.0012, 0.0278, 1), (0.0062, 0.0315, 0), (0.0110, rf, 0), (0.0175, rf, 0), (z_lo, rf, 0)]
    top_p = [(z_hi, rf, 0), (0.1010, rf, 0), (0.1060, 0.0326, 0), (0.1110, 0.0308, 0), (0.1155, 0.0282, 0), (0.1176, 0.0270, 1), (0.1194, 0.0268, 1), (0.1214, 0.0278, 1), (0.1220, 0.0268, 1), (0.1210, 0.0255, 1), (0.1173, 0.0250, 1), (0.1171, 0.0218, 1), (0.1175, 0.0135, 1)]
    bm, p_verts = bmesh.new(), []

    def _lathe(prof: list[tuple[float, float, int]], cs: float | None, ce: float | None) -> None:
        rs = [[bm.verts.new((r * math.cos(2.0 * math.pi * k / n_seg), r * math.sin(2.0 * math.pi * k / n_seg), z)) for k in range(n_seg)] for z, r, _ in prof]
        for ri in range(len(rs) - 1):
            for k in range(n_seg): _add_face(bm, (rs[ri][k], rs[ri][(k + 1) % n_seg], rs[ri + 1][(k + 1) % n_seg], rs[ri + 1][k]), prof[ri + 1][2])
        if cs is not None:
            c0 = bm.verts.new((0.0, 0.0, cs))
            for k in range(n_seg): _add_face(bm, (c0, rs[0][(k + 1) % n_seg], rs[0][k]), prof[0][2])
        if ce is not None:
            c1 = bm.verts.new((0.0, 0.0, ce))
            for k in range(n_seg): _add_face(bm, (c1, rs[-1][k], rs[-1][(k + 1) % n_seg]), prof[-1][2])

    _lathe(bot_p, 0.0076, None); _lathe(top_p, None, 0.1176)
    if split_p:
        for p in range(n_sec):
            if p in pillars:
                pr = []
                for rzi in range(11):
                    uz, row = rzi / 10.0, []
                    for s in range(spp + 1):
                        ang = 2.0 * math.pi * ((p * spp + s) % n_seg) / n_seg
                        zt = z_mid + 0.0065 * math.sin(3.0 * ang + 0.9 * idx) + 0.0035 * math.cos(5.0 * ang - 0.5 * idx)
                        z = (z_lo + (zt - z_lo) * (rzi / 5.0)) if (idx < 9 and rzi <= 5) else ((zt + (z_hi - zt) * ((rzi - 5) / 5.0)) if idx < 9 else (z_lo + (z_hi - z_lo) * uz))
                        row.append(bm.verts.new((rf * math.cos(ang), rf * math.sin(ang), z)))
                    p_verts.extend((v, p, 2, uz) for v in row); pr.append(row)
                for ri in range(10):
                    for s in range(spp): _add_face(bm, (pr[ri][s], pr[ri][s + 1], pr[ri + 1][s + 1], pr[ri + 1][s]), 0)
            else:
                for hid in (0, 1):
                    pr = []
                    for rzi in range(6):
                        row = []
                        for s in range(spp + 1):
                            ang = 2.0 * math.pi * ((p * spp + s) % n_seg) / n_seg
                            zt = z_mid + 0.0065 * math.sin(3.0 * ang + 0.9 * idx) + 0.0035 * math.cos(5.0 * ang - 0.5 * idx)
                            th, z = (rzi / 5.0, z_lo + (zt - z_lo) * (rzi / 5.0)) if hid == 0 else ((5 - rzi) / 5.0, zt + (z_hi - zt) * (rzi / 5.0))
                            v = bm.verts.new((rf * math.cos(ang), rf * math.sin(ang), z)); p_verts.append((v, p, hid, th)); row.append(v)
                        pr.append(row)
                    for ri in range(5):
                        for s in range(spp): _add_face(bm, (pr[ri][s], pr[ri][s + 1], pr[ri + 1][s + 1], pr[ri + 1][s]), 0)
    else:
        _lathe([(z_lo + (z_hi - z_lo) * (k / 10.0), rf, 0) for k in range(11)], None, None)

    _add_pull_tab(bm, 1)
    if not split_p: bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
    bm.verts.index_update(); pmap = {v.index: (p, hid, th) for v, p, hid, th in p_verts}
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    uv_lay, inv_h = bm.loops.layers.uv.verify(), 1.0 / (0.114 - 0.011)
    yaw_off = math.radians(idx * 47.0) if 0 < idx < 11 else 0.0  # Keep Can 1 & Can 12 locked at 0 deg; distinct yaw on Cans 2-11!
    for f in bm.faces:
        us = [((math.atan2(l.vert.co.y, l.vert.co.x) + yaw_off + math.pi) % math.tau) / math.tau for l in f.loops]
        wrap = (max(us) - min(us)) > 0.5
        for l, u in zip(f.loops, us): l[uv_lay].uv = (u + 1.0 if (wrap and u < 0.5) else u, max(0.0, min(1.0, (l.vert.co.z - 0.011) * inv_h)))
    obj = _new_mesh_obj(f"P18_SodaCan_{idx + 1:02d}", bm, [mats["can_body"], mats["can_alu"], mats["can_inner"]], col, C.can_pos(idx))
    if split_p: obj.modifiers.new("WeldSeams", "WELD").merge_threshold = 0.00022
    ms = obj.modifiers.new("CanWallThickness", "SOLIDIFY")
    ms.thickness, ms.offset, ms.material_offset, ms.material_offset_rim = 0.0009, -1.0, 2, 1
    return obj, pmap


def _apply_burst_shapekey(obj: Any, idx: int, pmap: dict[int, tuple[int, int, float]]) -> None:
    """Cylindrical red/silver petal rupture (Cans 1-9 full Pass-1 / subtle X-ray swell; Can 10 smooth +Y exit petals)."""
    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="Burst", from_mix=False); sk.slider_min, sk.slider_max = 0.0, 1.0
    rng, z_mid = random.Random(1800 + idx), C.Z_LINE - C.Z_TABLE_TOP
    y_max_c10 = (C.Y_CAN11_FRONT - 0.0025) - C.can_center_y(9)  # +0.0325m -> strictly < Y_CAN11_FRONT - 2.5mm!
    if idx < 9:
        curl_r, skew_r = [rng.uniform(0.86, 1.24) for _ in range(16)], [rng.uniform(-0.24, 0.24) for _ in range(16)]
        for vi, kv in enumerate(sk.data):
            x, y, z = kv.co.x, kv.co.y, kv.co.z
            if vi in pmap:
                p, hid, t = pmap[vi]; ang = math.atan2(y, x); nx, ny = math.cos(ang), math.sin(ang)
                if hid == 2:
                    blg = 0.0038 * math.sin(math.pi * t); xx, yy, zz = x + nx * blg, y + ny * blg, z
                elif t > 0.001:
                    jag = 1.0 + 0.20 * abs(math.sin(3.0 * (ang - 2.0 * math.pi * (p + 0.5) / 8.0) + 0.5 * idx))
                    curl, th = curl_r[p + 8 * hid] * jag, t ** 1.75
                    dr = (0.0135 * curl * th + 0.0032 * t) * (1.28 if abs(nx) > 0.55 else 0.92)
                    dz, sw = (0.0095 * curl * th) * (1.0 if hid == 1 else -0.85), skew_r[p + 8 * hid] * th * 0.0085
                    xx, yy, zz = x + nx * dr - ny * sw, y + ny * dr + nx * sw, max(0.002, min(0.114, z + dz))
                else: xx, yy, zz = x, y, z
            else:
                dome = 0.0014 * max(0.0, 1.0 - math.hypot(x, y) / 0.025) if z > 0.116 else 0.0
                xx, yy, zz = x, y, z + dome
            kv.co = Vector((xx, max(-0.0365, min(0.0365, yy)), zz))
    elif idx == 9:
        z_span = max(1e-5, 0.0940 - 0.0240)
        for vi, kv in enumerate(sk.data):
            x, y, z = kv.co.x, kv.co.y, kv.co.z; ang = math.atan2(y, x); nx, ny = math.cos(ang), math.sin(ang); xx, yy, zz = x, y, z
            if vi in pmap:
                p, hid, t = pmap[vi]; uz = max(0.0, min(1.0, (z - 0.0240) / z_span)); env_z = math.sin(math.pi * uz)
                blg = 0.0024 * env_z * math.exp(-((z - z_mid) / 0.028) ** 2)
                if hid == 2:
                    cr = 0.0022 * env_z * SA.smoothstep(0.55, 0.72, ny) * math.exp(-((z - z_mid) / 0.022) ** 2)
                    xx, yy = x + nx * (blg + cr), y + ny * blg
                elif t > 0.001:
                    # Seamless organic curled star-torn aluminum petals on +Y exit / -Y entry (ZERO rectangular steps!)
                    az_w = SA.smoothstep(0.708, 0.86, abs(ny)); th = (t ** 1.50) * az_w * env_z
                    jag = 0.78 + 0.36 * math.sin(5.0 * ang + 0.8 * hid) + 0.16 * math.cos(7.0 * ang - 0.6)
                    curl_x = (1.0 if x >= 0.0 else -1.0) * (0.0135 if ny > 0.0 else 0.0080) * th * jag
                    dz = (0.0155 if hid == 1 else -0.0145) * th * jag
                    dy = (0.0046 if ny > 0.0 else -0.0055) * th * jag
                    xx, yy, zz = max(-0.043, min(0.043, x + nx * blg + curl_x)), y + ny * blg + dy, max(0.005, min(0.112, z + dz))
            kv.co = Vector((xx, min(yy, y_max_c10), zz))
    elif idx == 10:
        y_max_c11 = (C.Y_CAN12_FRONT - 0.0005) - C.can_center_y(10)
        for vi, kv in enumerate(sk.data):
            x, y, z = kv.co.x, kv.co.y, kv.co.z; ang = math.atan2(y, x); nx, ny = math.cos(ang), math.sin(ang); xx, yy, zz = x, y, z
            if vi in pmap:
                p, hid, t = pmap[vi]
                if hid == 2:
                    blg = 0.0032 * math.sin(math.pi * t) * math.exp(-((z - z_mid) / 0.032) ** 2); xx, yy = x + nx * blg, y + ny * blg
                elif t > 0.001:
                    th, jag = t ** 1.65, 0.82 + 0.34 * abs(math.sin(4.0 * ang + 1.1 * hid))
                    if p in (5, 6):
                        crater = math.exp(-((math.hypot(x, z - z_mid) / 0.0115) ** 2))
                        xx, yy, zz = x + nx * 0.0055 * th * jag * (1.0 - 0.65 * crater), y + 0.0130 * crater * th - 0.0045 * (1.0 - crater) * th, z + (0.0065 if hid == 1 else -0.0065) * th * jag
                    elif p in (0, 1, 2):
                        bulge = math.exp(-((math.hypot(x, z - z_mid) / 0.015) ** 2))
                        peel_x = (0.0125 * th * jag + 0.0035 * bulge) * (1.0 if x >= 0.0 else -1.0)
                        xx, yy, zz = x + peel_x, y + 0.0018 * bulge - 0.0028 * (1.0 - bulge) * th, z + (0.0085 if hid == 1 else -0.0080) * th * jag
            elif y < -0.015 and (df := math.hypot(x, z - z_mid)) < 0.018: yy = y + 0.0075 * math.exp(-((df / 0.009) ** 2))
            elif y > 0.015 and (dr := math.hypot(x, z - z_mid)) < 0.022: yy = y + 0.0016 * math.exp(-((dr / 0.010) ** 2))
            kv.co = Vector((xx, min(yy, y_max_c11), max(0.001, zz)))
    frames = sorted({1, 200, 432, 436, 526, 536, 620, 636, 637, 1014, 1015, 1020, 1024, 1131, 1182, 1196, 1254, C.TOTAL_FRAMES} | set(range(202, 530, 2)) | set(range(622, 1140, 2)))
    for fr in frames:
        w = float(C.can_burst_weight(idx, fr))
        val = (min(1.0, w / 0.35) if idx == 10 else (0.0 if (idx < 9 and 637 <= fr <= 1014) else w))
        sk.value = val; sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(obj.data.shape_keys, "CONSTANT", frames=[636, 1014])


def _add_can12_condensation(can12: Any, mat_drop: Any, col: Any) -> Any:
    """Populate 280 multi-scale refractive water droplets (hero teardrops + micro-mist) clinging flush on Can #12."""
    bm, rng, r_can, nu, nv = bmesh.new(), random.Random(1812), C.CAN_RAD, 12, 6
    for k in range(280):
        hero = k < 75; ang = rng.uniform(-1.80, 1.15) if k < 210 else rng.uniform(-math.pi, math.pi)
        z0, rad = rng.uniform(0.017, 0.102), (rng.uniform(0.00110, 0.00205) if hero else rng.uniform(0.00045, 0.00098))
        sag, nx, ny = ((1.28 + 0.28 * (rad / 0.00205)) if hero else 1.12), math.cos(ang), math.sin(ang)
        tx, ty, cx, cy = -ny, nx, (r_can - 0.15 * rad) * nx, (r_can - 0.15 * rad) * ny
        rs = [[bm.verts.new((cx + tx * rad * (1.0 - (0.18 * max(0.0, math.sin(a)) if hero else 0.0)) * math.cos(p) * math.cos(a) + nx * rad * 0.74 * math.sin(p), cy + ty * rad * (1.0 - (0.18 * max(0.0, math.sin(a)) if hero else 0.0)) * math.cos(p) * math.cos(a) + ny * rad * 0.74 * math.sin(p), z0 + rad * sag * math.cos(p) * math.sin(a))) for a in (2.0 * math.pi * iu / nu for iu in range(nu))] for p in (0.5 * math.pi * iv / float(nv) for iv in range(nv))]
        tip = bm.verts.new((cx + nx * rad * 0.74, cy + ny * rad * 0.74, z0 - 0.18 * rad))
        for iv in range(nv - 1):
            for iu in range(nu): _add_face(bm, (rs[iv][iu], rs[iv][(iu + 1) % nu], rs[iv + 1][(iu + 1) % nu], rs[iv + 1][iu]))
        for iu in range(nu): _add_face(bm, (rs[-1][iu], rs[-1][(iu + 1) % nu], tip))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _new_mesh_obj("P18_Can12_Condensation", bm, [mat_drop], col, parent=can12)


def _build_soda_plumes(mats: dict[str, Any], col: Any) -> list[Any]:
    """Backlit feathered amber soda geysers + fizzy foam crowns for Cans #1-#9 synced 1:1 to burst/rewind."""
    plumes: list[Any] = []
    for idx in range(9):
        rng, bm_l, bm_f = random.Random(2800 + idx), bmesh.new(), bmesh.new()
        hj, nr, ns = rng.uniform(0.18, 0.25), 14, 22
        rs = []
        for ir in range(nr):
            u = ir / float(nr - 1); br = 0.022 + 0.048 * (u ** 0.75) * (1.0 - 0.42 * (u ** 2.4))
            rs.append([bm_l.verts.new((br * (1.0 + 0.30 * math.sin(5.0 * a + 10.0 * u + idx) + 0.20 * math.cos(7.0 * a - 8.0 * u)) * math.cos(a), br * (1.0 + 0.30 * math.sin(5.0 * a + 10.0 * u + idx) + 0.20 * math.cos(7.0 * a - 8.0 * u)) * math.sin(a) + 0.024 * u, -0.015 + u * hj)) for a in (2.0 * math.pi * k / ns for k in range(ns))])
        for ir in range(nr - 1):
            for k in range(ns): _add_face(bm_l, (rs[ir][k], rs[ir][(k + 1) % ns], rs[ir + 1][(k + 1) % ns], rs[ir + 1][k]))
        for wf in range(4):
            az, elev, wlen = 2.0 * math.pi * (wf + rng.uniform(-0.18, 0.18)) / 4.0 + 0.4 * idx, rng.uniform(0.35, 0.95), rng.uniform(0.085, 0.135)
            ca, sa = math.cos(az), math.sin(az)
            frw = [[bm_l.verts.new((ca * (0.016 + su * wlen) - sa * tu * (0.012 + 0.026 * math.sin(math.pi * su)), sa * (0.016 + su * wlen) + ca * tu * (0.012 + 0.026 * math.sin(math.pi * su)) + 0.018 * su, 0.010 + su * wlen * math.sin(elev) - 0.025 * su * su + 0.008 * math.sin(6.0 * su + 3.0 * tu + wf))) for tu in ((sc - 2) / 2.0 for sc in range(5))] for su in (sr / 6.0 for sr in range(7))]
            for sr in range(6):
                for sc in range(4): _add_face(bm_l, (frw[sr][sc], frw[sr][sc + 1], frw[sr + 1][sc + 1], frw[sr + 1][sc]))
        bmesh.ops.recalc_face_normals(bm_l, faces=list(bm_l.faces))
        for _ in range(18):
            az, fu = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.45, 1.04)
            frad = rng.uniform(0.022, 0.072) * (0.6 + 0.6 * fu)
            cx, cy, cz = frad * math.cos(az), frad * math.sin(az) + 0.020 * fu, fu * hj + rng.uniform(-0.015, 0.025)
            sx, sy, sz = rng.uniform(0.008, 0.024), rng.uniform(0.006, 0.018), rng.uniform(0.010, 0.028)
            vs = [bm_f.verts.new(p) for p in ((cx - sx, cy, cz), (cx + sx, cy + 0.3 * sy, cz + 0.2 * sz), (cx + 0.2 * sx, cy + sy, cz + sz), (cx - 0.4 * sx, cy - sy, cz + 0.6 * sz), (cx, cy + 0.2 * sy, cz - 0.7 * sz))]
            for t in ((0, 1, 2), (1, 3, 2), (3, 0, 2), (0, 4, 1), (1, 4, 3), (3, 4, 0)): _add_face(bm_f, (vs[t[0]], vs[t[1]], vs[t[2]]))
        bmesh.ops.recalc_face_normals(bm_f, faces=list(bm_f.faces))

        by = C.can_center_y(idx)
        p_obj = _new_mesh_obj(f"P18_SodaPlume_{idx + 1:02d}", bm_l, [mats["soda_amber"]], col, (0.0, by, C.Z_LINE))
        f_obj = _new_mesh_obj(f"P18_SodaFoam_{idx + 1:02d}", bm_f, [mats["soda_foam"]], col, parent=p_obj)
        act, in_s, ss, emax = [], False, 1, (636 if idx == 0 else 530)
        for fr in range(200, emax + 1):
            vis = float(C.can_burst_weight(idx, fr)) > 0.005 and (fr <= 528 or (idx == 0 and 624 <= fr <= 636))
            if vis and not in_s: in_s, ss = True, fr
            elif (not vis) and in_s: act.append((ss, fr - 1)); in_s = False
        if in_s: act.append((ss, emax))
        SA.keyframe_visibility(p_obj, act, total_frames=C.TOTAL_FRAMES); SA.keyframe_visibility(f_obj, act, total_frames=C.TOTAL_FRAMES)
        kfs = sorted({200, 432, 436, 526, 530, 624, 636} | set(range(202, 530, 2)) | (set(range(622, 637, 2)) if idx == 0 else set()))
        for fr in kfs:
            w = max(0.0, float(C.can_burst_weight(idx, fr)))
            sxy, sz = 0.08 + 0.96 * (w ** 0.72), 0.06 + 1.06 * (w ** 0.85)
            p_obj.scale, p_obj.location, p_obj.rotation_euler = (sxy, sxy, sz), (0.0, by, C.Z_LINE + 0.022 * w), (0.0, 0.0, (0.18 if idx % 2 == 0 else -0.18) * w)
            for prop in ("scale", "location", "rotation_euler"): p_obj.keyframe_insert(prop, frame=fr)
        plumes.append(p_obj)
    return plumes


def build_soda_cans(scene: Any, col: Any, **extra: Any) -> dict[str, Any]:
    """Build 12x GOYAL COLA cans (visible across X-ray Beats 4A/4B!), smooth Can 10 petals & Can 12 condensation."""
    _ = scene, extra
    mats, cans = _build_materials(), []
    for idx in range(C.N_CANS):
        can_obj, pmap = _build_can_object(idx, mats, col)
        if idx < 11: _apply_burst_shapekey(can_obj, idx, pmap)
        vis = [(1, 1014), (1183, C.TOTAL_FRAMES)] if idx == 10 else [(1, C.TOTAL_FRAMES)]
        SA.keyframe_visibility(can_obj, vis, total_frames=C.TOTAL_FRAMES)
        cans.append(can_obj)
    can12_hero = cans[11]
    _add_can12_condensation(can12_hero, mats["water_drop"], col)
    return {"cans": cans, "can12_hero": can12_hero, "soda_plumes": _build_soda_plumes(mats, col), "materials": mats}
