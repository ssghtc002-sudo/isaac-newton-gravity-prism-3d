"""p20_cards_and_clamp.py — S3-20 2K Cards, Pocket Welt, Grounded Feed Tray, 2K Brushed Clamp & Deck #8 Stop (<=348L)."""
from __future__ import annotations
import math, subprocess, sys; from pathlib import Path; from typing import Any
_EP_SRC = Path(__file__).resolve().parent; _EP_ASSETS = _EP_SRC.parent / "assets"; [sys.path.insert(0, str(_p)) for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")) if _p.exists() and str(_p) not in sys.path]
_cbez = lambda p0, p1, p2, p3, n=12: [(((1 - t)**3 * p0[0] + 3 * (1 - t)**2 * t * p1[0] + 3 * (1 - t) * t**2 * p2[0] + t**3 * p3[0]), ((1 - t)**3 * p0[1] + 3 * (1 - t)**2 * t * p1[1] + 3 * (1 - t) * t**2 * p2[1] + t**3 * p3[1])) for t in (i / float(n) for i in range(n))]
def _spade_pts(cx: float, cy: float, sc: float, inv: bool = False) -> list[tuple[float, float]]:
    sg, rh = (-1.0 if inv else 1.0), [*_cbez((0.0, -1.02), (0.16, -0.72), (0.86, -0.18), (0.84, 0.24), 14), *_cbez((0.84, 0.24), (0.82, 0.62), (0.32, 0.68), (0.09, 0.34), 12), *_cbez((0.09, 0.34), (0.10, 0.64), (0.20, 0.84), (0.36, 0.96), 8), (0.36, 0.96)]
    return [(cx + x * sc, cy + sg * y * sc) for x, y in rh + [(-x, y) for x, y in reversed(rh[:-1])]]
_diamond_pts = lambda cx, cy, sc: [(cx + x * sc, cy + y * sc) for x, y in ((0.0, -1.04), (0.27, -0.50), (0.74, 0.0), (0.27, 0.50), (0.0, 1.04), (-0.27, 0.50), (-0.74, 0.0), (-0.27, -0.50))]
def ensure_card_textures(assets_dir: Path | None = None, force: bool = False) -> dict[str, Path]:
    """Generate crisp 1024x1434 2K playing card PNGs (`2S`, `7D`, crimson/gold casino back) via PIL."""
    out_dir = Path(assets_dir) if assets_dir is not None else _EP_ASSETS; out_dir.mkdir(parents=True, exist_ok=True)
    paths = {k: out_dir / fn for k, fn in (("2s", "card_2s_2k.png"), ("7d", "card_7d_2k.png"), ("back", "card_back_2k.png"))}
    if not force and all(p.is_file() and p.stat().st_size > 10000 for p in paths.values()): return paths
    import numpy as np; from PIL import Image, ImageDraw, ImageFont
    w, h, ink_blk, ink_red = 1024, 1434, (18, 20, 25), (186, 22, 32)
    fnt = next((ImageFont.truetype(str(fp), size=126) for fp in (Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if fp.is_file()), ImageFont.load_default())
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); weave = 2.2 * np.sin(xx * 0.52) * np.cos(yy * 0.52) + 1.1 * np.sin((xx + yy) * 0.22)
    _linen = lambda bg: Image.fromarray(np.stack([np.clip(float(c) + weave, 0, 255).astype(np.uint8) for c in bg], axis=-1), mode="RGB")
    def _stamp(img: Any, rank: str, suit: str, col_rgb: tuple[int, int, int]) -> None:
        cr = Image.new("RGBA", (220, 320), (0, 0, 0, 0)); dr = ImageDraw.Draw(cr); bb = dr.textbbox((0, 0), rank, font=fnt)
        dr.text((92 - 0.5 * (bb[2] - bb[0]) - bb[0], 54 - bb[1]), rank, fill=(*col_rgb, 255), font=fnt); dr.polygon(_spade_pts(92, 224, 42.0) if suit == "S" else _diamond_pts(92, 224, 44.0), fill=(*col_rgb, 255))
        img.paste(cr, (0, 0), cr); img.paste(cr.rotate(180), (w - 220, h - 320), cr.rotate(180))
    im2 = _linen((246, 242, 232)); d2 = ImageDraw.Draw(im2); d2.rounded_rectangle((28, 28, w - 28, h - 28), radius=34, outline=(222, 214, 198), width=3); [d2.polygon(_spade_pts(w * 0.5, py, 128.0, inv), fill=ink_blk) for py, inv in ((355, False), (h - 355, True))]; _stamp(im2, "2", "S", ink_blk); im2.save(paths["2s"], format="PNG", optimize=True)
    im7 = _linen((246, 242, 232)); d7 = ImageDraw.Draw(im7); d7.rounded_rectangle((28, 28, w - 28, h - 28), radius=34, outline=(222, 214, 198), width=3); [d7.polygon(_diamond_pts(px, py, 102.0), fill=ink_red) for px, py in ((326, 314), (698, 314), (512, 514), (326, 717), (698, 717), (326, 1120), (698, 1120))]; _stamp(im7, "7", "D", ink_red); im7.save(paths["7d"], format="PNG", optimize=True)
    imb = _linen((245, 241, 231)); db = ImageDraw.Draw(imb); crim, crim_dk, gold, ivory = (146, 18, 28), (104, 10, 18), (218, 174, 88), (244, 236, 218)
    db.rounded_rectangle((56, 56, w - 56, h - 56), radius=26, fill=crim, outline=gold, width=8); db.rounded_rectangle((76, 76, w - 76, h - 76), radius=18, outline=ivory, width=4); iw, ih, step = w - 200, h - 200, 48; lat = Image.new("RGB", (iw, ih), crim_dk); dl = ImageDraw.Draw(lat)
    [dl.line((off, 0, off + ih, ih), fill=gold, width=2) or dl.line((off, ih, off + ih, 0), fill=gold, width=2) for off in range(-ih, iw + ih, step)]; [dl.polygon(_diamond_pts(gx, gy, 10.5), fill=ivory, outline=gold) for gx in range(step // 2, iw, step) for gy in range(step // 2, ih, step)]
    imb.paste(lat, (100, 100)); db.rounded_rectangle((98, 98, w - 98, h - 98), radius=10, outline=gold, width=6); cx, cy = w * 0.5, h * 0.5
    db.ellipse((cx - 210, cy - 310, cx + 210, cy + 310), fill=crim, outline=gold, width=8); db.ellipse((cx - 184, cy - 284, cx + 184, cy + 284), outline=ivory, width=4); [db.line((cx + 38 * math.cos(k * math.pi / 8.0), cy + 56 * math.sin(k * math.pi / 8.0), cx + 158 * math.cos(k * math.pi / 8.0), cy + 242 * math.sin(k * math.pi / 8.0)), fill=gold, width=4) for k in range(16)]
    db.polygon(_diamond_pts(cx, cy, 86.0), fill=crim_dk, outline=gold); db.polygon(_diamond_pts(cx, cy, 48.0), fill=gold, outline=ivory); [db.ellipse((rx - 36, ry - 36, rx + 36, ry + 36), fill=crim, outline=gold, width=5) or db.polygon(_diamond_pts(rx, ry, 20.0), fill=ivory) for rx, ry in ((148, 148), (w - 148, 148), (148, h - 148), (w - 148, h - 148))]
    imb.save(paths["back"], format="PNG", optimize=True); return paths
_card_outline_2d = lambda hw, hh, r, segs=5: [(cx + r * math.cos(a0 + 0.5 * math.pi * k / segs), cz + r * math.sin(a0 + 0.5 * math.pi * k / segs)) for cx, cz, a0 in ((hw - r, hh - r, 0.0), (-hw + r, hh - r, 0.5 * math.pi), (-hw + r, -hh + r, math.pi), (hw - r, -hh + r, 1.5 * math.pi)) for k in range(segs + 1)]
def _mk_empty(name: str, col: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    import bpy; o = bpy.data.objects.new(name, None); o.empty_display_type, o.empty_display_size, o.location = "PLAIN_AXES", 0.03, loc; col.objects.link(o); o.parent = parent; return o
def _bm_obj(bm: Any, name: str, col: Any, mats: list[Any], parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    import bmesh, bpy; mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(mesh); bm.free(); mesh.update()
    o = bpy.data.objects.new(name, mesh); o.location = loc; col.objects.link(o); o.parent = parent; return o
def _add_box(bm: Any, sz: tuple[float, float, float], ctr: tuple[float, float, float], bw: float = 0.0014, segs: int = 2, mi: int = 0) -> None:
    import bmesh; from mathutils import Matrix; prev = set(bm.faces); ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(ctr) @ Matrix.Diagonal((*sz, 1.0)))
    if bw > 0.0: bmesh.ops.bevel(bm, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=bw, segments=segs, affect="EDGES", clamp_overlap=True)
    bm.normal_update(); [setattr(f, "material_index", mi) or setattr(f, "smooth", bw > 0.0 and max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.96) for f in [x for x in bm.faces if x not in prev]]
def _add_cyl(bm: Any, rad: float, length: float, ctr: tuple[float, float, float], axis: str = "Y", segs: int = 20, mi: int = 0) -> None:
    import bmesh; from mathutils import Matrix; prev = set(bm.faces); rot = Matrix.Rotation(0.5 * math.pi, 4, "X") if axis == "Y" else (Matrix.Rotation(0.5 * math.pi, 4, "Y") if axis == "X" else Matrix.Identity(4))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=length, matrix=Matrix.Translation(ctr) @ rot)
    [setattr(f, "material_index", mi) or setattr(f, "smooth", True) for f in [x for x in bm.faces if x not in prev]]
def _mk_slug_mesh(name: str, col: Any, mats: list[Any], parent: Any, loc: tuple[float, float, float], rad: float, y0: float, ylen: float, copper_front: bool) -> Any:
    """Shared flattened 9mm copper-jacketed mushroom slug (`copper_front`: True for -Y camera face, False for +Y Deck #8)."""
    import bmesh; bm, ns, nr = bmesh.new(), 48, 14
    rgs = [[bm.verts.new(((rad * math.sin((ir / float(nr - 1)) * 0.70 * math.pi) + 0.0018 * (1.0 - ir / float(nr - 1))) * (1.0 + 0.16 * math.cos(5.0 * a)) * math.cos(a), y0 + ylen * (ir / float(nr - 1)), (rad * math.sin((ir / float(nr - 1)) * 0.70 * math.pi) + 0.0018 * (1.0 - ir / float(nr - 1))) * (1.0 + 0.14 * math.sin(4.0 * a)) * math.sin(a))) for a in (math.tau * k / ns for k in range(ns))] for ir in range(nr)]
    for ir in range(nr - 1):
        mi = (0 if ir < 10 else 1) if copper_front else (0 if ir >= 3 else 1)
        for k in range(ns): f = bm.faces.new((rgs[ir][k], rgs[ir][(k + 1) % ns], rgs[ir + 1][(k + 1) % ns], rgs[ir + 1][k])); f.material_index, f.smooth = mi, True
    f0 = bm.faces.new(list(reversed(rgs[0]))); f0.material_index, f0.smooth = (0 if copper_front else 1), True
    f1 = bm.faces.new(rgs[-1]); f1.material_index, f1.smooth = (1 if copper_front else 0), True; return _bm_obj(bm, name, col, mats, parent=parent, loc=loc)
def _load_packed_card_images() -> dict[str, Any]:
    import bpy; target = next((d for d in (_EP_ASSETS, Path("/opt/newton_repo/episodes/how-many-playing-cards-stop-bullet/assets")) if all((d / fn).is_file() for fn in ("card_2s_2k.png", "card_7d_2k.png", "card_back_2k.png"))), None)
    if target is None:
        try: ensure_card_textures(_EP_ASSETS)
        except ImportError: subprocess.run(["python3", str(Path(__file__).resolve()), "--gen-textures", str(_EP_ASSETS)], check=True)
        target = _EP_ASSETS
    imgs: dict[str, Any] = {}
    for key, fn in (("2s", "card_2s_2k.png"), ("7d", "card_7d_2k.png"), ("back", "card_back_2k.png")):
        im = bpy.data.images.load(str(target / fn), check_existing=True); im.name, im.colorspace_settings.name = f"P20_CardTex_{key}", "sRGB"
        try: im.pack()
        except Exception: pass
        imgs[key] = im
    return imgs
def _build_materials(root: Any, C: Any) -> dict[str, Any]:
    import bpy, cc0_assets; imgs = _load_packed_card_images()
    def _card_mat(name: str, img: Any) -> Any:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out, bs, tc, tex, noi, wx, wy, mul_w, mx_b, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexImage", "ShaderNodeTexNoise", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMath", "ShaderNodeMix", "ShaderNodeBump"))
        tc.object, tex.image, tex.interpolation, tex.extension, noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value, noi.inputs["Roughness"].default_value = root, img, "Cubic", "EXTEND", 400.0, 5.5, 0.56
        wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value, wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value, mul_w.operation, mx_b.data_type, mx_b.inputs[0].default_value = "BANDS", "X", 40.0, "BANDS", "Y", 56.0, "MULTIPLY", "FLOAT", 0.48
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value, bs.inputs["Roughness"].default_value, bs.inputs["Specular IOR Level"].default_value = 0.08, 0.00020, 0.33, 0.52
        [setattr(bs.inputs[k], "default_value", v) for k, v in (("Coat Weight", 0.58), ("Coat Roughness", 0.13), ("Subsurface Weight", 0.04)) if k in bs.inputs]
        [nt.links.new(a, b) for a, b in ((tc.outputs["UV"], tex.inputs["Vector"]), (tex.outputs["Color"], bs.inputs["Base Color"]), (tc.outputs["UV"], wx.inputs["Vector"]), (tc.outputs["UV"], wy.inputs["Vector"]), (wx.outputs["Fac"], mul_w.inputs[0]), (wy.outputs["Fac"], mul_w.inputs[1]), (tc.outputs["Object"], noi.inputs["Vector"]), (mul_w.outputs["Value"], mx_b.inputs[2]), (noi.outputs["Fac"], mx_b.inputs[3]), (mx_b.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"]))]; return m
    def _proc(name: str, rgba: tuple[float, ...], metal: float, rough: float, scale: float = 90.0, bstr: float = 0.10, coat: float = 0.0, aniso: float = 0.0, sheen: float = 0.0, stretch: tuple[float, float, float] | None = None) -> Any:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out, bs, tc, noi, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
        tc.object, noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = root, scale, 6.0, bstr, 0.0004
        bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = rgba, metal, rough
        [setattr(bs.inputs[k], "default_value", v) for k, v in (("Coat Weight", coat), ("Anisotropic", aniso), ("Sheen Weight", sheen)) if k in bs.inputs]
        src = tc.outputs["Object"]
        if stretch is not None: mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; nt.links.new(src, mp.inputs["Vector"]); src = mp.outputs["Vector"]
        [nt.links.new(a, b) for a, b in ((src, noi.inputs["Vector"]), (noi.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"]))]; return m
    def _brushed_steel(name: str, c_lo: tuple[float, ...], c_hi: tuple[float, ...], metal: float = 0.90, rough: float = 0.24) -> Any:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out, bs, tc, mp, noi, mx, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump"))
        tc.object, mp.inputs["Scale"].default_value, noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value, noi.inputs["Roughness"].default_value = root, (2.2, 28.0, 2.2), 22.0, 7.0, 0.58
        mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", "MIX", True, c_lo, c_hi
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.12, 0.00028
        bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = tuple(0.5 * (a + b) for a, b in zip(c_lo, c_hi)), metal, rough
        [setattr(bs.inputs[k], "default_value", v) for k, v in (("Anisotropic", 0.55), ("Coat Weight", 0.14), ("Coat Roughness", 0.16), ("Specular IOR Level", 0.58)) if k in bs.inputs]
        try:
            maps = cc0_assets.fetch_ambientcg_pbr("Metal032", res="2K-JPG")
            if maps and "normal" in maps:
                tn, mp2, nm = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeNormalMap")
                im = bpy.data.images.load(str(maps["normal"]), check_existing=True); im.colorspace_settings.name = "Non-Color"
                tn.image, tn.projection, tn.projection_blend, mp2.inputs["Scale"].default_value, nm.inputs["Strength"].default_value = im, "BOX", 0.25, (6.0, 6.0, 6.0), 0.30
                [nt.links.new(a, b) for a, b in ((tc.outputs["Object"], mp2.inputs["Vector"]), (mp2.outputs["Vector"], tn.inputs["Vector"]), (tn.outputs["Color"], nm.inputs["Color"]), (nm.outputs["Normal"], bmp.inputs["Normal"]))]
        except Exception: pass
        [nt.links.new(a, b) for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], noi.inputs["Vector"]), (noi.outputs["Fac"], mx.inputs[0]), (mx.outputs[2], bs.inputs["Base Color"]), (noi.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"]))]; return m
    m_edge = bpy.data.materials.new("P20_Card_DeckEdge"); m_edge.use_nodes = True; nt = m_edge.node_tree; nt.nodes.clear()
    out, bs, tc, sep, mp_n, noi, ao = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeAmbientOcclusion"))
    mp_n.inputs["Scale"].default_value, noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value, ao.samples, ao.inputs["Distance"].default_value = (0.8, 68.0, 0.8), 6.0, 6.0, 12, 0.015
    [nt.links.new(a, b) for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (tc.outputs["Object"], mp_n.inputs["Vector"]), (mp_n.outputs["Vector"], noi.inputs["Vector"]))]
    def _math(op: str, a: Any, b: Any = None, cl: bool = False) -> Any:
        nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, cl
        [setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]) for i, v in enumerate((a, b)) if v is not None]; return nd.outputs["Value"]
    def _mr(v: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
        nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp, nd.interpolation_type = True, "SMOOTHSTEP"
        nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = f0, f1, t0, t1; nt.links.new(v, nd.inputs["Value"]); return nd.outputs["Result"]
    y_rel = _math("ADD", sep.outputs["Y"], 0.5 * float(C.DECK_THICK_CLAMP))
    fine, seam = _mr(_math("SINE", _math("ADD", _math("MULTIPLY", y_rel, math.tau / 0.000288), _math("MULTIPLY", noi.outputs["Fac"], 0.85))), -0.82, 0.82, 0.0, 1.0), _mr(_math("PINGPONG", y_rel, 0.5 * float(C.DECK_THICK_CLAMP)), 0.00028, 0.00125, 0.0, 1.0)
    mf, ms, ma, bmp = (nt.nodes.new(t) for t in ("ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump"))
    for mx, bt in ((mf, "MIX"), (ms, "MIX"), (ma, "MULTIPLY")): mx.data_type, mx.blend_type, mx.clamp_factor = "RGBA", bt, True
    mf.inputs[6].default_value, mf.inputs[7].default_value, ms.inputs[6].default_value, ma.inputs[0].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = (0.32, 0.27, 0.22, 1.0), (0.93, 0.89, 0.81, 1.0), (0.09, 0.072, 0.056, 1.0), 0.78, 0.68, 0.00048
    [nt.links.new(a, b) for a, b in ((_math("MULTIPLY", fine, _mr(noi.outputs["Fac"], 0.16, 0.86, 0.54, 1.0), True), mf.inputs[0]), (seam, ms.inputs[0]), (mf.outputs[2], ms.inputs[7]), (ms.outputs[2], ma.inputs[6]), (ao.outputs["Color"], ma.inputs[7]), (ma.outputs[2], bs.inputs["Base Color"]), (_mr(fine, 0.0, 1.0, 0.68, 0.46), bs.inputs["Roughness"]), (_math("ADD", _math("MULTIPLY", fine, 0.52), _math("MULTIPLY", seam, 0.48)), bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"]))]
    m_walnut = None
    try:
        maps = cc0_assets.fetch_ambientcg_pbr("Wood099", res="2K-JPG")
        if maps and "albedo" in maps: m_walnut = cc0_assets.build_pbr_material("P20_Walnut_Rack", maps, scale=2.2, box_projection=True, box_blend=0.25, normal_strength=0.45, roughness_mult=0.72, tint_rgba=(0.24, 0.13, 0.07, 1.0), coord_object=root)
    except Exception: pass
    return {"2s": _card_mat("P20_Card_2S", imgs["2s"]), "7d": _card_mat("P20_Card_7D", imgs["7d"]), "back": _card_mat("P20_Card_Back", imgs["back"]), "edge": m_edge, "walnut": m_walnut or _proc("P20_Walnut_Rack", (0.14, 0.068, 0.032, 1.0), 0.0, 0.38, scale=24.0, bstr=0.14, coat=0.24), "steel": _brushed_steel("P20_Clamp_Steel", (0.36, 0.38, 0.40, 1.0), (0.43, 0.44, 0.44, 1.0), 0.90, 0.24), "dark_steel": _brushed_steel("P20_Clamp_DarkSteel", (0.32, 0.33, 0.35, 1.0), (0.38, 0.39, 0.41, 1.0), 0.90, 0.24), "brass": _proc("P20_Clamp_Brass", (0.78, 0.58, 0.22, 1.0), 0.96, 0.22, scale=200.0, bstr=0.05, aniso=0.50), "copper": _proc("P20_Slug_Copper", (0.88, 0.44, 0.17, 1.0), 0.96, 0.18, scale=150.0, bstr=0.14, aniso=0.35), "lead": _proc("P20_Slug_Lead", (0.26, 0.27, 0.30, 1.0), 0.88, 0.38, scale=120.0, bstr=0.18), "scorch": _proc("P20_Crater_Scorch", (0.048, 0.034, 0.026, 1.0), 0.0, 0.90, scale=260.0, bstr=0.34), "torn_paper": _proc("P20_Torn_Cardstock", (0.84, 0.79, 0.70, 1.0), 0.0, 0.82, scale=320.0, bstr=0.26), "pocket_fabric": _proc("P20_Pocket_WeltFabric", (0.036, 0.050, 0.070, 1.0), 0.0, 0.86, scale=140.0, bstr=0.18, sheen=0.42, stretch=(1.6, 1.4, 0.9))}
def _build_deck_mesh(name: str, col: Any, mats: list[Any], hw: float, hh: float, thk: float, r: float, parent: Any, loc: tuple[float, float, float], grid_faces: int = 0, ny_segs: int = 1, chamfer: float = 0.0) -> Any:
    """Rounded-corner poker deck (`mats=[front_-Y, back_+Y, side_edge]`), optional layered Y-side & seam V-chamfer."""
    import bmesh; bm = bmesh.new(); uv_lay = bm.loops.layers.uv.new("UVMap"); ring = _card_outline_2d(hw, hh, r, 12 if grid_faces == 2 else 5); hy, n = 0.5 * thk, len(ring)
    cs = max(0.92, 1.0 - chamfer / max(hw, hh)) if chamfer > 0.0 else 1.0
    ys_sc = [(-hy, cs), (-hy + chamfer, 1.0), (hy - chamfer, 1.0), (hy, cs)] if chamfer > 0.0 else [(-hy + thk * (k / float(max(1, ny_segs))), 1.0) for k in range(max(1, ny_segs) + 1)]
    rings = [[bm.verts.new((x * sc, yv, z * sc)) for x, z in ring] for yv, sc in ys_sc]
    def _fill(vo: list[Any], yv: float, mi: int, fu: bool, rev: bool, nr: int) -> None:
        _uv = lambda f: [setattr(lp[uv_lay], "uv", ((1.0 - (lp.vert.co.x + hw) / (2.0 * hw)) if fu else ((lp.vert.co.x + hw) / (2.0 * hw)), (lp.vert.co.z + hh) / (2.0 * hh))) for lp in f.loops]
        if nr <= 1: f = bm.faces.new(list(reversed(vo)) if rev else vo); f.material_index, f.smooth = mi, False; _uv(f); return
        rv = [[bm.verts.new((x * (ir / float(nr)), yv, z * (ir / float(nr)))) for x, z in ring] for ir in range(1, nr)] + [vo]
        if not (grid_faces == 1 and name.startswith("P20_FiveDeck_")):
            ctr = bm.verts.new((0.0, yv, 0.0)); [setattr(f, "material_index", mi) or setattr(f, "smooth", True) or _uv(f) for s in range(n) for f in (bm.faces.new((ctr, rv[0][(s + 1) % n], rv[0][s]) if rev else (ctr, rv[0][s], rv[0][(s + 1) % n])),)]
        for ir in range(nr - 1):
            for s in range(n): f = bm.faces.new((rv[ir][s], rv[ir][(s + 1) % n], rv[ir + 1][(s + 1) % n], rv[ir + 1][s]) if rev else (rv[ir][s], rv[ir + 1][s], rv[ir + 1][(s + 1) % n], rv[ir][(s + 1) % n])); f.material_index, f.smooth = mi, True; _uv(f)
    _fill(rings[0], -hy, 0, False, True, 7 if grid_faces == 1 else 1); _fill(rings[-1], hy, 1, True, False, 16 if grid_faces == 2 else (7 if grid_faces == 1 else 1))
    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        for i in range(n): fs = bm.faces.new((ra[i], ra[(i + 1) % n], rb[(i + 1) % n], rb[i])); fs.material_index, fs.smooth = 2, True; [setattr(lp[uv_lay], "uv", ((lp.vert.co.y + hy) / thk, float(i) / float(n))) for lp in fs.loops]
    return _bm_obj(bm, name, col, mats, parent=parent, loc=loc)
def _add_torn_crater_collar(name: str, parent: Any, col: Any, mats: dict[str, Any], f_hit: int, f_end: int, tf: int, loc: tuple[float, float, float], hy: float, seed: float, f_heal: tuple[int, int] | None = None, entry_only: bool = False) -> Any:
    """Physical jagged torn cardstock crater + charred scorch core + splayed paper petals on struck decks."""
    import bmesh, studio_animation as SA; bm, ns = bmesh.new(), 18
    for sg, r_in, r_out, flare in (((-1.0, 0.0085, 0.016, 0.009),) if entry_only else ((-1.0, 0.0075, 0.015, 0.009), (1.0, 0.0095, 0.022, 0.018))):
        y0 = sg * (hy + 0.0005); c_v = bm.verts.new((0.0, y0 - sg * 0.0055, 0.0))
        ri = [bm.verts.new((r_in * (0.88 + 0.20 * math.sin(5.0 * a + seed)) * math.cos(a), y0 + sg * 0.0012, r_in * (0.88 + 0.20 * math.cos(3.0 * a + seed)) * math.sin(a))) for k in range(ns) for a in (math.tau * k / ns,)]
        ro = [bm.verts.new((r_out * (0.80 + 0.34 * abs(math.sin(4.5 * a + seed))) * math.cos(a), y0 + sg * flare * (0.55 + 0.45 * abs(math.cos(3.5 * a + seed))), r_out * (0.80 + 0.34 * abs(math.cos(4.0 * a + seed))) * math.sin(a))) for k in range(ns) for a in (math.tau * k / ns,)]
        for k in range(ns): kn = (k + 1) % ns; fp = bm.faces.new((ri[k], ro[k], ro[kn], ri[kn]) if sg > 0 else (ri[k], ri[kn], ro[kn], ro[k])); fp.material_index, fp.smooth = (1 if k % 3 != 0 else 2), False; (setattr(bm.faces.new((c_v, ri[kn], ri[k])), "material_index", 0) if entry_only else None)
    o = _bm_obj(bm, name, col, [mats["scorch"], mats["torn_paper"], mats["back"]], parent=parent, loc=loc)
    for fr, sc in [(max(1, f_hit - 1), 0.02), (f_hit, 0.90), (min(f_end, f_hit + 3), 1.0)] + ([(f_heal[0] - 1, 1.0), (f_heal[1], 0.02)] if f_heal else []):
        if 1 <= fr <= tf: o.scale = (sc, sc, sc); o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [(f_hit, f_heal[1] if f_heal else f_end)], total_frames=tf); return o
def _add_deck_shred_leaves(prefix: str, parent: Any, col: Any, mats: dict[str, Any], f_hit: int, f_end: int, tf: int, n_leaves: int, hw: float, hh: float, seed: float = 0.0, f_heal: tuple[int, int] | None = None) -> list[Any]:
    """Organic bent/torn cardstock shards with per-deck hash seed (ZERO identical cloned confetti rows)."""
    import bmesh, studio_animation as SA; from mathutils import Euler
    objs, mc, _h = [], (mats["2s"], mats["7d"], mats["back"], mats["torn_paper"]), lambda idx, s: abs(math.sin((idx + 1.0) * 12.9898 + seed * 78.233 + s * 37.719) * 43758.5453) % 1.0
    for k in range(n_leaves):
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); h1, h2, h3, h4, h5 = _h(k, 1.1), _h(k, 2.3), _h(k, 3.7), _h(k, 5.1), _h(k, 7.9)
        cw, ch, bd = hw * (0.20 + 0.34 * h1), hh * (0.18 + 0.36 * h2), (0.004 + 0.009 * h3) * (1.0 if h4 > 0.5 else -1.0)
        v = [bm.verts.new(p) for p in ((-cw, 0.0, -ch), (0.0, bd, -ch * (0.78 + 0.25 * h5)), (cw * (0.8 + 0.25 * h3), -0.3 * bd, -ch * 0.65), (cw, 0.2 * bd, ch * (0.72 + 0.3 * h1)), (-0.1 * cw, bd * 1.15, ch), (-cw * (0.75 + 0.3 * h2), -0.25 * bd, ch * 0.68))]
        for q in ((v[0], v[1], v[4], v[5]), (v[1], v[2], v[3], v[4])): f = bm.faces.new(q); f.material_index, f.smooth = 0, True; [setattr(lp[uv], "uv", ((lp.vert.co.x + cw) / max(1e-4, 2.0 * cw), (lp.vert.co.z + ch) / max(1e-4, 2.0 * ch))) for lp in f.loops]
        o = _bm_obj(bm, f"{prefix}_Leaf_{k + 1}", col, [mc[int(h5 * 4.0) % 4]], parent=parent)
        ang, rad = math.tau * ((k + 0.72 * h1) / float(max(1, n_leaves))) + seed * 1.37, 0.040 + 0.145 * h2
        dx, dy, dz = rad * math.cos(ang), (0.055 + 0.175 * h3) * (1.0 if h4 > 0.22 else -0.42), rad * math.sin(ang) + (0.012 + 0.045 * h5)
        if "Pocket" in prefix: dx, dy, dz = 0.030 + abs(rad * math.cos(ang)) * 0.95, -(0.065 + 0.140 * h3), abs(rad * math.sin(ang)) * 0.85 + 0.020 * h5
        rx, ry, rz = (1.8 + 4.2 * h1) * (1 if k % 2 == 0 else -1), (2.4 + 3.8 * h2) * math.sin(ang), (2.2 + 4.0 * h4) * math.cos(ang)
        for fr, u in [(f_hit - 1, 0.0), (f_hit + 2, 0.42), (min(f_end, f_hit + 24), 1.0)] + ([(f_heal[0] - 1, 1.0), (f_heal[0], 0.90), (f_heal[1], 0.0)] if f_heal else []):
            if 1 <= fr <= tf: z_u = dz * u - (0.045 + 0.03 * h3) * u * u; o.location, o.rotation_euler, o.scale = (dx * u, dy * u, (max(-0.026, z_u) if "Five" in prefix else z_u)), Euler((rx * u, ry * u, rz * u), "XYZ"), ((1.0, 1.0, 1.0) if u > 0.01 else (0.02, 0.02, 0.02)); [o.keyframe_insert(p, frame=fr) for p in ("location", "rotation_euler", "scale")]
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [(f_hit, f_heal[1] if f_heal else f_end)], total_frames=tf); objs.append(o)
    return objs
def _build_five_deck_rack(col: Any, parent: Any, C: Any, mats: dict[str, Any]) -> Any:
    import bmesh; bm, zt, zc = bmesh.new(), float(C.Z_TABLE), float(C.Z_LINE) - float(C.CARD_HALF_Z)
    y0, y1 = float(C.FIVE_DECK_YS[0]) - 0.065, float(C.FIVE_DECK_YS[-1]) + 0.065; ym, yl, ch = 0.5 * (y0 + y1), y1 - y0, (zc - 0.024) - (zt + 0.032)
    _add_box(bm, (0.148, yl, 0.032), (0.0, ym, zt + 0.016), 0.0025, 2, 0); _add_box(bm, (0.082, yl - 0.024, 0.024), (0.0, ym, zc - 0.012), 0.002, 2, 0)
    [_add_box(bm, (0.046, 0.030, ch), (0.0, ry, zt + 0.032 + 0.5 * ch), 0.002, 2, 0) for ry in (y0 + 0.024, y1 - 0.024)]
    [_add_cyl(bm, 0.006, 0.006, (sx, ry, zt + 0.035), "Z", 12, 2) for ry in (y0 + 0.024, y1 - 0.024) for sx in (-0.056, 0.056)]
    [_add_box(bm, (0.008, 0.022, 0.018), (sx, float(dy), zc + 0.007), 0.001, 1, 2) for dy in C.FIVE_DECK_YS for sx in (-float(C.CARD_HALF_X) - 0.004, float(C.CARD_HALF_X) + 0.004)]
    return _bm_obj(bm, "P20_FiveDeck_WalnutRack", col, [mats["walnut"], mats["dark_steel"], mats["brass"]], parent=parent)
def _build_grounded_c_clamp(col: Any, parent: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """2K brushed-steel twin-bolt C-clamp (+X fully OPEN for X-ray/Deck #8) + Beat 3 grounded horizontal feed tray."""
    import bmesh, studio_animation as SA; from mathutils import Euler
    zt, zl, hx, hz, yf, yb = float(C.Z_TABLE), float(C.Z_LINE), float(C.CARD_HALF_X), float(C.CARD_HALF_Z), float(C.Y_STACK_FRONT), float(C.Y_STACK_BACK)
    ym, zb, ztop = 0.5 * (yf + yb), zl - hz, zl + hz; ph, lh = (zb - 0.026) - (zt + 0.024), (zb - 0.020) - (zt + 0.018)
    bm = bmesh.new(); _add_box(bm, (0.190, 0.250, 0.024), (-0.008, ym, zt + 0.012), 0.0028, 3, 1)
    [_add_cyl(bm, 0.0085, 0.007, (sx, sy, zt + 0.0275), "Z", 6, 2) for sx in (-0.082, 0.068) for sy in (ym - 0.098, ym + 0.098)]
    [_add_box(bm, (0.058, 0.028, ph), (-0.010, py, zt + 0.024 + 0.5 * ph), 0.0026, 3, 1) for py in (ym - 0.066, ym + 0.066)]
    _add_box(bm, (0.104, 0.236, 0.026), (-0.004, ym, zb - 0.013), 0.0012, 2, 0); _add_box(bm, (0.104, 0.236, 0.026), (-0.004, ym, ztop + 0.015), 0.0012, 2, 0)
    [_add_cyl(bm, 0.0115, 0.018, (0.0, sy, sz), "Y", 20, 2) for sy in (yf - 0.044, yb + 0.044) for sz in (zb - 0.013, ztop + 0.015)]
    frame_o = _bm_obj(bm, "P20_Clamp_Frame", col, [mats["steel"], mats["dark_steel"], mats["brass"]], parent=parent)
    bt = bmesh.new(); _add_box(bt, (0.180, yb - yf, 0.010), (0.120, ym, zb - 0.005), 0.0014, 2, 0); _add_box(bt, (0.174, yb - yf - 0.008, 0.012), (0.120, ym, zb - 0.015), 0.0016, 2, 3)
    [_add_box(bt, (0.172, 0.006, 0.012), (0.120, gy, zb + 0.003), 0.0010, 2, 0) for gy in (yf - 0.003, yb + 0.003)]
    lx = 0.176; _add_box(bt, (0.064, 0.148, 0.018), (lx, ym, zt + 0.009), 0.0016, 2, 1); [_add_box(bt, (0.026, 0.024, lh), (lx, ly, zt + 0.018 + 0.5 * lh), 0.0014, 2, 3) for ly in (ym - 0.046, ym + 0.046)]; [_add_cyl(bt, 0.0055, 0.006, (bx, ly, zt + 0.021), "Z", 6, 2) for ly in (ym - 0.046, ym + 0.046) for bx in (lx - 0.022, lx + 0.022)]
    feed_tray = _bm_obj(bt, "P20_Clamp_FeedTray_Steel", col, [mats["steel"], mats["dark_steel"], mats["brass"], mats["walnut"]], parent=parent)
    def _mk_jaw(name: str, sg: float) -> Any:
        jb = bmesh.new(); [_add_box(jb, (2.0 * hx + 0.016, 0.010, 0.012), (0.0, 0.0, dz), 0.0012, 2, 0) for dz in (hz - 0.002, -hz + 0.002)]
        ([_add_box(jb, (0.014, 0.010, 0.020), (-(hx + 0.001), 0.0, gz), 0.0014, 2, 1) for gz in (hz - 0.012, -hz + 0.012)] if sg < 0.0 else _add_box(jb, (0.014, 0.010, 2.0 * hz - 0.012), (-(hx + 0.001), 0.0, 0.0), 0.0014, 2, 1)); [_add_box(jb, (0.020, 0.016, 0.016), (0.0, sg * 0.008, dz), 0.0014, 2, 2) for dz in (hz + 0.015, -hz - 0.013)]
        return _bm_obj(jb, name, col, [mats["steel"], mats["dark_steel"], mats["brass"]], parent=parent)
    jaw_f, jaw_b, bolts = _mk_jaw("P20_Clamp_JawFront", -1.0), _mk_jaw("P20_Clamp_JawRear", 1.0), []
    for bi, bz in enumerate((ztop + 0.015, zb - 0.013)):
        bb = bmesh.new(); _add_cyl(bb, 0.0062, 0.088, (0.0, -0.044, 0.0), "Y", 20, 1); [_add_cyl(bb, 0.0074, 0.0018, (0.0, -0.010 - k * 0.0065, 0.0), "Y", 18, 0) for k in range(10)]
        _add_cyl(bb, 0.0105, 0.014, (0.0, -0.090, 0.0), "Y", 18, 2); _add_cyl(bb, 0.0044, 0.068, (0.0, -0.090, 0.0), "X", 16, 0)
        bolts.append(_bm_obj(bb, f"P20_Clamp_Bolt_{bi + 1}", col, [mats["steel"], mats["dark_steel"], mats["brass"]], parent=parent, loc=(0.0, yf - 0.006, bz)))
    for fr in sorted({469, int(C.EV["stack_lock"]) - 1, *range(int(C.EV["stack_lock"]), int(C.EV["clamp_lock"]) + 4, 4), int(C.EV["clamp_lock"]), 1222}):
        comp = float(C.clamp_compression_at(fr)); gap = 0.022 * (1.0 - comp)
        jaw_f.location, jaw_b.location = (0.0, yf - 0.005 - gap, zl), (0.0, yb + 0.005 + gap, zl); jaw_f.keyframe_insert("location", frame=fr); jaw_b.keyframe_insert("location", frame=fr)
        for bi, (bo, bz) in enumerate(zip(bolts, (ztop + 0.015, zb - 0.013))):
            bo.location, bo.rotation_euler = (0.0, yf - 0.005 - gap, bz), Euler((0.0, comp * 4.0 * math.pi * (1.0 if bi == 0 else -1.0), 0.0), "XYZ"); bo.keyframe_insert("location", frame=fr); bo.keyframe_insert("rotation_euler", frame=fr)
    import bpy; from mathutils import Vector; ld = bpy.data.lights.new("L_P20_ClampWarmFill", type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", 0.22, (1.0, 0.80, 0.54), 8.5
    lo = bpy.data.objects.new("L_P20_ClampWarmFill", ld); lo.parent, lo.location, lo.visible_camera, lo.visible_glossy, lo.visible_transmission = parent, (0.40, 0.26, 1.38), False, True, False; lo.rotation_euler = (Vector((-0.02, 0.58, 1.14)) - Vector((0.40, 0.26, 1.38))).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo); SA.keyframe_visibility(lo, [(469, 1222)], total_frames=int(C.TOTAL_FRAMES))
    SA.set_fcurve_interp([jaw_f, jaw_b, *bolts], "BEZIER", handle_type="AUTO_CLAMPED")
    return {"frame": frame_o, "feed_tray": feed_tray, "jaw_front": jaw_f, "jaw_rear": jaw_b, "bolts": bolts, "warm_fill": lo}
def _card_ray_pt(a: float, hw: float, hh: float, r: float) -> tuple[float, float]:
    ca, sa = math.cos(a), math.sin(a); t = min(hw / max(abs(ca), 1e-6), hh / max(abs(sa), 1e-6)); x, z = t * ca, t * sa; ax, az = max(0.0, abs(x) - (hw - r)), max(0.0, abs(z) - (hh - r)); dc = math.hypot(ax, az)
    return (math.copysign((hw - r) + ax * (r / dc), x), math.copysign((hh - r) + az * (r / dc), z)) if dc > r and dc > 1e-6 else (x, z)
def _build_deck8_dead_stop(col: Any, clamp_root: Any, C: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Beat 5 (`f985..1222`): Smooth non-intersecting 64-seg exit dome + 6 outward-flaring petals around proud copper 9mm nose."""
    import bmesh, studio_animation as SA; from mathutils import Vector
    hw, hh, cr, yb, zl, tf = float(C.CARD_HALF_X), float(C.CARD_HALF_Z), float(C.CARD_CORNER_R), float(C.Y_STACK_BACK), float(C.Z_LINE), int(C.TOTAL_FRAMES)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); ns, nr, n_lay, vmeta, pmeta = 64, 12, 5, [], []
    perim = [_card_ray_pt(math.tau * k / float(ns), hw, hh, cr) for k in range(ns)]
    _set_uv = lambda f: [setattr(lp[uv], "uv", (1.0 - (lp.vert.co.x + hw) / (2.0 * hw), (lp.vert.co.z + hh) / (2.0 * hh))) for lp in f.loops]
    for li in range(n_lay):
        u_l, y_base, mi, rgs = float(li) / float(n_lay - 1), -0.0036 + 0.0040 * (float(li) / float(n_lay - 1)), (0 if li == n_lay - 1 else (1 if li % 2 == 0 else 2)), []
        for ir in range(nr + 1):
            t, rg = (ir / float(nr)) ** 1.30, []
            for k in range(ns):
                a, (ox, oz) = math.tau * k / float(ns), perim[k]; rin = 0.0094 * (1.0 + 0.05 * math.sin(6.0 * a + 0.5 * u_l))
                vx, vz = SA.lerp(rin * math.cos(a), ox, t), SA.lerp(rin * math.sin(a), oz, t); rg.append(bm.verts.new((vx, y_base, vz))); vmeta.append((vx, vz, y_base, u_l, t, a))
            rgs.append(rg)
        for ir in range(nr):
            fmi = 3 if ir == 0 else (1 if ir == 1 else mi)
            for k in range(ns): f = bm.faces.new((rgs[ir][k], rgs[ir][(k + 1) % ns], rgs[ir + 1][(k + 1) % ns], rgs[ir + 1][k])); f.material_index, f.smooth = fmi, True; _set_uv(f)
    # 6 smooth subdivided petals opening strictly OUTWARD & BACKWARD so mushroomed copper nose gleams completely unobstructed!
    for pi in range(6):
        am, ph, nu, nv, pg = math.tau * pi / 6.0 + 0.26, 0.5 + 0.5 * math.sin(pi * 2.4), 8, 9, []
        for iv in range(nv + 1):
            v, row = iv / float(nv), []; ha = (math.pi / 8.2) * (1.0 - 0.42 * (v ** 1.35))
            r_b, r_t = 0.0094 + 0.0018 * v, 0.0096 + (0.0115 + 0.0022 * ph) * (v ** 0.88) + 0.0026 * (v ** 2.0)
            y_t = 0.0118 + (0.0068 + 0.0016 * ph) * math.sin(v * 0.72 * math.pi) - 0.0046 * (v ** 2.2)
            for iu in range(nu + 1):
                u = (iu / float(nu)) * 2.0 - 1.0; ang = am + u * ha; cup = 0.0006 * (1.0 - u * u) * v
                row.append(bm.verts.new((r_b * math.cos(ang), 0.0005, r_b * math.sin(ang)))); pmeta.append(((r_t + cup) * math.cos(ang), y_t + 0.0004 * (u * u) * v, (r_t + cup) * math.sin(ang)))
            pg.append(row)
        for iv in range(nv):
            for iu in range(nu): f = bm.faces.new((pg[iv][iu], pg[iv][iu + 1], pg[iv + 1][iu + 1], pg[iv + 1][iu])); f.material_index, f.smooth = (3 if iv == 0 else (1 if iv < 3 else 0)), True; _set_uv(f)
    splay = _bm_obj(bm, "P20_Deck8_SplayCards", col, [mats["7d"], mats["torn_paper"], mats["back"], mats["scorch"]], parent=clamp_root, loc=(0.0, yb, zl))
    splay.shape_key_add(name="Basis", from_mix=False); sk_sp = splay.shape_key_add(name="Bulge", from_mix=False)
    for vi, (vx, vz, y_base, u_l, t, a) in enumerate(vmeta):
        rr, pin = math.hypot(vx, vz), max(0.0, 1.0 - SA.smoothstep(hh * 0.68, hh * 0.96, abs(vz)))
        dome = (0.0055 + 0.0072 * u_l) * math.exp(-((rr / 0.025) ** 2.0)) * pin
        dr = (0.0018 + 0.0024 * u_l) * ((1.0 - t) ** 1.8)
        sk_sp.data[vi].co = Vector((vx + math.cos(a) * dr, y_base + dome, vz + math.sin(a) * dr * 1.08))
    nv0 = len(vmeta); [setattr(sk_sp.data[nv0 + i], "co", Vector(pt)) for i, pt in enumerate(pmeta)]
    lodged = _mk_slug_mesh("P20_Deck8_LodgedSlug", col, [mats["copper"], mats["lead"]], clamp_root, (0.0, yb - 0.002, zl), 0.0080, -0.006, 0.0155, False)
    for fr in sorted({984, *range(985, int(C.EV["bullet_stop"]) + 4, 3), int(C.EV["bullet_stop"]), 1222}):
        b = float(C.deck8_bulge_at(fr)); sk_sp.value = b; sk_sp.keyframe_insert("value", frame=fr); lodged.location, lodged.scale = (0.0, yb - 0.002 + 0.0195 * b, zl), (0.30 + 0.78 * b,) * 3; lodged.keyframe_insert("location", frame=fr); lodged.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(splay.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(lodged, "BEZIER", handle_type="AUTO_CLAMPED")
    [SA.keyframe_visibility(o, [(985, int(C.BEATS["6A_HERO_RELIEF"][1]))], total_frames=tf) for o in (splay, lodged)]; return splay, lodged
def _build_crumpled_pocket_hand(col: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Beat 6B/6C torn/crumpled 2S & 7D cards with jagged scorched crater & gleaming copper slug; flush felt drop."""
    if "cards_drop" not in getattr(C, "EV", {}): return {}
    import bmesh, studio_animation as SA; from mathutils import Euler
    hw, hh, r, tf = float(C.CARD_HALF_X), float(C.CARD_HALF_Z), float(C.CARD_CORNER_R), int(C.TOTAL_FRAMES); root = _mk_empty("P20_PocketHand_Root", col, loc=C.CARD_REVEAL_WORLD)
    def _crumpled_card(name: str, mf: Any, dx: float, dy: float, dz: float, ry: float, cx: float, cz: float, sd: float) -> Any:
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); nx, nz, thk, gf, gb = 22, 28, 0.00040, [], []
        for iz in range(nz + 1):
            rf, rb, vz = [], [], -hh + 2.0 * hh * (iz / float(nz))
            for ix in range(nx + 1):
                vx = -hw + 2.0 * hw * (ix / float(nx)); ax, az = max(0.0, abs(vx) - (hw - r)), max(0.0, abs(vz) - (hh - r)); dc = math.hypot(ax, az)
                if dc > r and dc > 1e-6: vx, vz = math.copysign((hw - r) + ax * (r / dc), vx), math.copysign((hh - r) + az * (r / dc), vz)
                rad, ang = math.hypot(vx - cx, vz - cz), math.atan2(vz - cz, vx - cx)
                cy = 0.0052 * math.exp(-((rad / 0.0105) ** 2)) - 0.0044 * (0.65 + 0.35 * math.cos(6.0 * ang + sd)) * math.exp(-(((rad - 0.0115) / 0.0055) ** 2)) + 0.0018 * math.sin(vx * 55.0 + vz * 38.0 + sd) * math.exp(-rad * 16.0) + 0.0024 * ((vx / hw) ** 2 + 0.4 * (vz / hh) ** 2) * (-1.0 if sd < 0 else 0.7)
                rf.append(bm.verts.new((vx, cy - 0.5 * thk, vz))); rb.append(bm.verts.new((vx, cy + 0.5 * thk, vz)))
            gf.append(rf); gb.append(rb)
        for iz in range(nz):
            for ix in range(nx):
                f1 = bm.faces.new((gf[iz][ix], gf[iz + 1][ix], gf[iz + 1][ix + 1], gf[iz][ix + 1])); f1.material_index, f1.smooth = 0, True; [setattr(lp[uv], "uv", ((lp.vert.co.x + hw) / (2.0 * hw), (lp.vert.co.z + hh) / (2.0 * hh))) for lp in f1.loops]
                f2 = bm.faces.new((gb[iz][ix], gb[iz][ix + 1], gb[iz + 1][ix + 1], gb[iz + 1][ix])); f2.material_index, f2.smooth = 1, True; [setattr(lp[uv], "uv", (1.0 - (lp.vert.co.x + hw) / (2.0 * hw), (lp.vert.co.z + hh) / (2.0 * hh))) for lp in f2.loops]
        o = _bm_obj(bm, name, col, [mf, mats["back"]], parent=root, loc=(dx, dy, dz)); o.rotation_euler = Euler((0.0, math.radians(ry), 0.0), "XYZ"); return o
    c2s, c7d = _crumpled_card("P20_RevealCard_2S", mats["2s"], -0.015, -0.0012, 0.002, -8.5, 0.0155, -0.001, -1.0), _crumpled_card("P20_RevealCard_7D", mats["7d"], 0.016, 0.0016, -0.002, 9.0, -0.015, 0.003, 1.0)
    bm_c = bmesh.new(); nsc = 20; vc0 = bm_c.verts.new((0.0, 0.0022, 0.0))
    rc0 = [bm_c.verts.new((0.0084 * (0.90 + 0.16 * math.cos(5.0 * a)) * math.cos(a), -0.0005, 0.0084 * (0.90 + 0.16 * math.sin(4.0 * a)) * math.sin(a))) for k in range(nsc) for a in (math.tau * k / nsc,)]
    rc1 = [bm_c.verts.new((0.0145 * (0.76 + 0.34 * abs(math.sin(4.5 * a))) * math.cos(a), -0.0046 * (0.55 + 0.45 * abs(math.cos(4.0 * a))), 0.0145 * (0.76 + 0.34 * abs(math.cos(3.5 * a))) * math.sin(a))) for k in range(nsc) for a in (math.tau * k / nsc,)]
    for k in range(nsc): kn = (k + 1) % nsc; bm_c.faces.new((vc0, rc0[kn], rc0[k])).material_index = 0; f_r = bm_c.faces.new((rc0[k], rc0[kn], rc1[kn], rc1[k])); f_r.material_index, f_r.smooth = (0 if k % 3 == 0 else 1), False
    crater, slug = _bm_obj(bm_c, "P20_Reveal_TornCrater", col, [mats["scorch"], mats["torn_paper"]], parent=root, loc=(0.001, -0.0012, 0.001)), _mk_slug_mesh("P20_Reveal_EmbeddedSlug", col, [mats["copper"], mats["lead"]], root, (0.001, -0.0014, 0.001), 0.0082, -0.0042, 0.0082, True)
    max_ly = max(max(v.co.y + obj.location.y for v in obj.data.vertices) for obj in (c2s, c7d, crater, slug)); p0, p1, f_drop = C.CARD_REVEAL_WORLD, (float(C.CARD_DROP_WORLD[0]), float(C.CARD_DROP_WORLD[1]), float(C.Z_TABLE) + max_ly + 0.0005), int(C.EV["cards_drop"])
    def _hand_traj(fr: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        if fr < f_drop: u = SA.smoothstep(1223.0, 1348.0, fr); return ((p0[0] + 0.003 * math.sin(u * math.pi), p0[1], p0[2] + 0.004 * math.sin(u * math.pi * 2.0)), (math.radians(-6.0 + 3.0 * u), math.radians(2.0 * math.sin(u * math.pi)), math.radians(24.0 - 4.0 * u)))
        t = SA.clamp((fr - float(f_drop)) / 24.0, 0.0, 1.0); bn = 0.007 * math.exp(-7.0 * max(0.0, (fr - (f_drop + 24.0)) / 14.0)) * abs(math.sin((fr - (f_drop + 24.0)) * 0.45)) if fr > f_drop + 24.0 else 0.0
        return ((SA.lerp(p0[0], p1[0], t), SA.lerp(p0[1], p1[1], t), SA.lerp(p0[2], p1[2], t * t) + bn), (math.radians(SA.lerp(-6.0, -90.0, SA.smoothstep(0.0, 0.92, t))), math.radians(8.0 * math.sin(t * math.pi) * (1.0 - t)), math.radians(SA.lerp(20.0, 14.0, t))))
    SA.animate_world_handoff(root, _hand_traj, sorted({1223, 1236, 1265, 1300, 1332, f_drop - 1, *range(f_drop, f_drop + 32, 2), f_drop + 36, tf}), interp="BEZIER", total_frames=tf)
    [SA.keyframe_visibility(o, [(1223, tf)], total_frames=tf) for o in (root, c2s, c7d, crater, slug)]; return {"root": root, "card_2s": c2s, "card_7d": c7d, "crater": crater, "slug": slug}
def _apply_shred_sk(dk: Any, z_off: float, seed: float) -> Any:
    from mathutils import Vector; dk.shape_key_add(name="Basis", from_mix=False); sk = dk.shape_key_add(name="Shred", from_mix=False)
    for i, v in enumerate(dk.data.vertices):
        dz = v.co.z - z_off; rr, ang = math.hypot(v.co.x, dz), math.atan2(dz, v.co.x); jag = 0.68 + 0.44 * math.cos(5.0 * ang + seed) * math.sin(3.0 * ang - seed)
        if rr < 0.0015: sk.data[i].co = Vector((-0.024, v.co.y * 0.4, z_off)); continue
        open_r = 0.0155 * math.exp(-((rr / 0.015) ** 2)) * (0.80 + 0.30 * abs(math.sin(3.0 * ang + seed)))
        ring_m = 1.0 - math.exp(-((rr / 0.0085) ** 2))
        cy = (-0.009 * jag * math.exp(-(((rr - 0.014) / 0.008) ** 2)) * ring_m) if v.co.y < -0.002 else (0.022 * jag * math.exp(-(((rr - 0.013) / 0.014) ** 2)) * ring_m if v.co.y > 0.002 else 0.005 * jag * math.sin(v.co.y * 280.0 + seed))
        fan = (0.008 + 0.006 * math.sin(v.co.y * 340.0 + seed)) * max(0.0, (v.co.z + 0.045) / 0.090)
        sk.data[i].co = Vector((v.co.x + math.cos(ang) * open_r + math.copysign(fan, v.co.x) * (abs(v.co.x) / 0.032), v.co.y + cy + 0.004 * max(0.0, v.co.z / 0.044), v.co.z + math.sin(ang) * open_r + fan * 0.72 * (1.0 if dz >= 0 else -0.35)))
    return sk
def build_cards_and_clamp(col: Any, scene: Any = None, C: Any = None) -> dict[str, Any]:
    """Build 2K cards, Beat 1B tucked pocket deck, Beat 1C 5-deck rack, Beat 3-6A tray+clamp+Deck #8 stop & Beat 6B/6C."""
    import bmesh, p20_contract as _C, studio_animation as SA; from mathutils import Euler, Vector
    C = _C if C is None else C; tf, hw, hh, cr = int(C.TOTAL_FRAMES), float(C.CARD_HALF_X), float(C.CARD_HALF_Z), float(C.CARD_CORNER_R)
    master_root = _mk_empty("P20_CardsClamp_Root", col); mats = _build_materials(master_root, C); p_root = _mk_empty("P20_PocketDeck_Root", col, loc=(-0.074, 1.088, 1.092), parent=master_root)
    for fr, loc, rot in ((75, (-0.074, 1.088, 1.092), (-20.0, 2.0, 13.0)), (126, (-0.074, 1.089, 1.093), (-20.0, 2.0, 13.0)), (132, (-0.088, 1.168, 1.102), (-28.0, 3.0, 14.0)), (140, (-0.088, 1.194, 1.106), (-30.0, 3.0, 14.0)), (154, (-0.086, 1.162, 1.099), (-27.0, 3.0, 14.0)), (166, (-0.085, 1.158, 1.097), (-26.0, 3.0, 14.0))):
        p_root.location, p_root.rotation_euler = loc, Euler(tuple(math.radians(a) for a in rot), "XYZ"); p_root.keyframe_insert("location", frame=fr); p_root.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(p_root, "BEZIER", handle_type="AUTO_CLAMPED"); f_d1 = int(C.EV["deck1_hit"]); p_deck = _build_deck_mesh("P20_PocketDeck", col, [mats["2s"], mats["back"], mats["edge"]], hw, hh, float(C.DECK_THICK_LOOSE), cr, p_root, (0.0, 0.0, 0.0), grid_faces=1, ny_segs=4)
    p_sk = _apply_shred_sk(p_deck, z_off=0.015, seed=1.3); bm_w = bmesh.new()
    _add_box(bm_w, (2.0 * hw + 0.012, 0.0055, hh + 0.008), (0.0, -0.5 * float(C.DECK_THICK_LOOSE) - 0.0028, -0.5 * hh - 0.002), 0.0014, 2, 0); _add_box(bm_w, (2.0 * hw + 0.014, 0.0075, 0.0065), (0.0, -0.5 * float(C.DECK_THICK_LOOSE) - 0.0032, 0.0015), 0.0015, 2, 0); p_welt = _bm_obj(bm_w, "P20_PocketDeck_Welt", col, [mats["pocket_fabric"]], parent=p_root)
    for fr, val in ((22, 0.0), (75, 0.0), (f_d1 - 2, 0.0), (f_d1, 0.88), (f_d1 + 3, 1.0), (166, 1.0)): p_sk.value = val; p_sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(p_deck.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); p_crater = _add_torn_crater_collar("P20_PocketDeck_Crater", p_root, col, mats, f_d1, 166, tf, (0.0, 0.0, 0.015), 0.5 * float(C.DECK_THICK_LOOSE), 1.3, entry_only=True)
    p_leaves = _add_deck_shred_leaves("P20_PocketShred", p_root, col, mats, f_d1, 166, tf, 16, hw, hh, seed=3.1); [SA.keyframe_visibility(o, [(22, int(C.BEATS["1B_POCKET_DECK_SHRED"][1]))], total_frames=tf) for o in (p_root, p_welt)]; SA.keyframe_visibility(p_deck, [(75, int(C.BEATS["1B_POCKET_DECK_SHRED"][1]))], total_frames=tf)
    five_root = _mk_empty("P20_FiveDecks_Root", col, parent=master_root); walnut_rack = _build_five_deck_rack(col, five_root, C, mats); five_decks, five_leaves = [], []
    for i, (dy, (fm, bk)) in enumerate(zip(C.FIVE_DECK_YS, (("back", "2s"), ("2s", "back"), ("back", "7d"), ("7d", "back"), ("back", "2s")))):
        dk = _build_deck_mesh(f"P20_FiveDeck_{i + 1}", col, [mats[fm], mats[bk], mats["edge"]], hw, hh, float(C.DECK_THICK_LOOSE), cr, five_root, (0.0, float(dy), float(C.Z_LINE)), grid_faces=1, ny_segs=4)
        sk = _apply_shred_sk(dk, z_off=0.0, seed=(i + 1) * 2.37); fh, f_rw = int(C.EV[f"five_deck_{i + 1}"]), int(round(396.0 + 22.0 * (0.960 - float(dy)) / (0.960 - 0.180)))
        for fr, val in ((167, 0.0), (fh - 2, 0.0), (fh, 1.0), (f_rw - 1, 1.0), (f_rw + 7, 0.0), (468, 0.0)): sk.value = val; sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(dk.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); _add_torn_crater_collar(f"P20_FiveCrater_{i + 1}", dk, col, mats, fh, 395, tf, (0.0, 0.0, 0.0), 0.5 * float(C.DECK_THICK_LOOSE), (i + 1) * 2.37, f_heal=(f_rw, f_rw + 8))
        five_leaves.extend(_add_deck_shred_leaves(f"P20_FiveShred_{i + 1}", dk, col, mats, fh, 395, tf, 7, hw, hh, seed=(i + 1) * 17.3, f_heal=(f_rw, f_rw + 8))); five_decks.append(dk)
    [SA.keyframe_visibility(o, [(C.BEATS["1C_FIVE_DECKS_SHRED"][0], C.BEATS["2_REWIND_TRACK"][1])], total_frames=tf) for o in (five_root, walnut_rack, *five_decks)]
    clamp_root = _mk_empty("P20_ClampStack_Root", col, parent=master_root); clamp_parts = _build_grounded_c_clamp(col, clamp_root, C, mats); stack_decks, deck8_sk = [], None
    kfs_st = sorted({469, *range(int(C.EV["stack_start"]), int(C.EV["clamp_lock"]) + 4, 4), int(C.EV["clamp_lock"]), 1222})
    for i in range(int(C.N_CLAMP_DECKS)):
        is_last = (i == int(C.N_CLAMP_DECKS) - 1); fm, bk = ("back", "7d") if is_last else (("back", "2s") if i % 2 == 0 else ("2s", "back"))
        dk = _build_deck_mesh(f"P20_ClampDeck_{i + 1}", col, [mats[fm], mats[bk], mats["edge"]], hw, hh, float(C.DECK_THICK_CLAMP), cr, clamp_root, C.stack_deck_pos_at(i, 469), grid_faces=(2 if is_last else 0), chamfer=0.00055)
        SA.animate_world_handoff(dk, lambda fr, idx=i: C.stack_deck_pos_at(idx, fr), kfs_st, interp="BEZIER", total_frames=tf)
        if is_last:
            dk.shape_key_add(name="Basis", from_mix=False); deck8_sk = dk.shape_key_add(name="Bulge", from_mix=False)
            for vi, v in enumerate(dk.data.vertices):
                rr, ang = math.hypot(v.co.x, v.co.z), math.atan2(v.co.z, v.co.x); pin = 1.0 - SA.smoothstep(hh * 0.65, hh * 0.96, abs(v.co.z))
                if v.co.y > 0.002: deck8_sk.data[vi].co = Vector((v.co.x + 0.0028 * math.cos(ang) * math.exp(-((rr / 0.018) ** 2)), v.co.y + 0.0135 * math.exp(-((rr / 0.023) ** 2.0)) * pin, v.co.z + 0.0028 * math.sin(ang) * math.exp(-((rr / 0.018) ** 2))))
                elif v.co.y > -0.002: deck8_sk.data[vi].co = Vector((v.co.x * (1.0 + 0.05 * pin), v.co.y + 0.0032 * pin, v.co.z))
            for fr in sorted({469, 984, *range(985, int(C.EV["bullet_stop"]) + 4, 3), int(C.EV["bullet_stop"]), 1222}): deck8_sk.value = float(C.deck8_bulge_at(fr)); deck8_sk.keyframe_insert("value", frame=fr)
            SA.set_fcurve_interp(dk.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        stack_decks.append(dk)
    deck8_splay, deck8_slug = _build_deck8_dead_stop(col, clamp_root, C, mats); SA.keyframe_visibility(clamp_parts["feed_tray"], [(C.BEATS["3_EIGHT_DECK_CLAMP"][0], 622)], total_frames=tf); pocket_hand = _build_crumpled_pocket_hand(col, C, mats)
    [SA.keyframe_visibility(o, [(C.BEATS["3_EIGHT_DECK_CLAMP"][0], C.BEATS["6A_HERO_RELIEF"][1])], total_frames=tf) for o in (clamp_root, clamp_parts["frame"], clamp_parts["jaw_front"], clamp_parts["jaw_rear"], *clamp_parts["bolts"], *stack_decks)]
    return {"root": master_root, "materials": mats, "pocket_root": p_root, "pocket_deck": p_deck, "pocket_welt": p_welt, "pocket_crater": p_crater, "pocket_leaves": p_leaves, "five_root": five_root, "walnut_rack": walnut_rack, "five_decks": five_decks, "five_leaves": five_leaves, "clamp_root": clamp_root, "clamp_parts": clamp_parts, "feed_tray": clamp_parts["feed_tray"], "stack_decks": stack_decks, "deck8_bulge_sk": deck8_sk, "deck8_splay": deck8_splay, "deck8_slug": deck8_slug, "pocket_hand": pocket_hand}
if __name__ == "__main__": print(f"[p20_cards_and_clamp] {ensure_card_textures(Path(sys.argv[2]) if len(sys.argv) >= 3 and sys.argv[1] == '--gen-textures' else _EP_ASSETS, force=True)}")
