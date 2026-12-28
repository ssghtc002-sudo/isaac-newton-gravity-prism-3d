"""p21_nokia_stack.py — Blendkit Real Nokia 3310, Glowing Green Boot LCD, Shatter & Battle-Damaged Stack (<= 350L)."""
from __future__ import annotations
import math, random, sys
from pathlib import Path
from typing import Any
try:
    import bmesh, bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
except ImportError: bmesh = bpy = Vector = BVHTree = None  # type: ignore[assignment]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import p21_contract as _C_DEFAULT, studio_animation as SA  # noqa: E402
_FONT_PATH, _BK_NOKIA_UUID, _P4_B5_SPREAD_Y = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "63808777-3a75-430f-88a2-b767b64bc5e0", 0.0232
def generate_lcd_textures(assets_dir: Path | None = None, force: bool = False) -> tuple[Path, Path]:
    """Generate crisp 1024x768 olive-green idle & vivid lime-green #8CE642 4-bar 100% boot Nokia 3310 LCD PNGs."""
    ad = (_EP_SRC.parent / "assets") if assets_dir is None else Path(assets_dir); p_idle, p_boot = ad / "nokia_lcd_idle_2k.png", ad / "nokia_lcd_boot_2k.png"
    if not force:
        for base in (ad, Path("/opt/newton_repo/episodes/can-nokia-3310-stop-bullet/assets")):
            if (base / "nokia_lcd_idle_2k.png").is_file() and (base / "nokia_lcd_boot_2k.png").is_file(): return base / "nokia_lcd_idle_2k.png", base / "nokia_lcd_boot_2k.png"
    from PIL import Image, ImageDraw, ImageFont
    ad.mkdir(parents=True, exist_ok=True); w, h = 1024, 768
    def _fnt(sz: int) -> Any:
        try: return ImageFont.truetype(_FONT_PATH, sz)
        except Exception: return ImageFont.load_default()
    def _grid(d: Any, rgb: tuple[int, int, int]) -> None:
        for x in range(0, w, 8): d.line([(x, 0), (x, h)], fill=rgb, width=1)
        for y in range(0, h, 8): d.line([(0, y), (w, y)], fill=rgb, width=1)
    def _sig(d: Any, ink: tuple[int, int, int], x0: int, y0: int) -> None:
        d.rectangle([x0 + 18, y0 - 44, x0 + 30, y0 + 26], fill=ink); d.polygon([(x0, y0 - 44), (x0 + 48, y0 - 44), (x0 + 24, y0 - 16)], fill=ink)
        for k, bw in enumerate((84, 68, 52, 36)): d.rectangle([x0, y0 + 44 + k * 78, x0 + bw, y0 + 96 + k * 78], fill=ink)
    f_logo, f_pct, f_sm = _fnt(138), _fnt(144), _fnt(60); im_i = Image.new("RGB", (w, h), (134, 158, 86)); di = ImageDraw.Draw(im_i); _grid(di, (120, 144, 74)); ink_i = (22, 32, 12); di.rectangle([10, 10, w - 11, h - 11], outline=(78, 96, 46), width=10); _sig(di, ink_i, 46, 96)
    for k, bw in enumerate((84, 68, 52, 36)): di.rectangle([w - 46 - bw, 140 + k * 78, w - 46, 192 + k * 78], fill=ink_i)
    di.rectangle([w - 102, 54, w - 46, 114], outline=ink_i, width=8); di.rectangle([w - 86, 42, w - 62, 54], fill=ink_i); di.text((w - 322, 46), "12:00", fill=ink_i, font=f_sm); di.text((w // 2, 315), "NOKIA", fill=ink_i, font=f_logo, anchor="mm"); di.rectangle([280, 566, 744, 578], fill=ink_i); di.text((w // 2, 650), "Menu", fill=ink_i, font=f_sm, anchor="mm"); im_i.save(p_idle, "PNG", optimize=True)
    im_b = Image.new("RGB", (w, h), (140, 230, 66)); db = ImageDraw.Draw(im_b); db.rectangle([26, 26, w - 27, h - 27], fill=(154, 240, 76)); db.rectangle([72, 72, w - 73, h - 73], fill=(166, 248, 88)); _grid(db, (128, 212, 58)); ink_b = (8, 18, 4); db.rectangle([8, 8, w - 9, h - 9], outline=(36, 86, 14), width=12); _sig(db, ink_b, 44, 102); db.text((w // 2 + 28, 128), "NOKIA", fill=ink_b, font=f_logo, anchor="mm")
    bx0, by0, bx1, by1, pad, gap = 236, 256, 756, 466, 30, 18; db.rectangle([bx0, by0, bx1, by1], outline=ink_b, width=16); db.rectangle([bx1, by0 + 54, bx1 + 44, by1 - 54], fill=ink_b); bar_w = (bx1 - bx0 - 2 * pad - 3 * gap) // 4
    for b in range(4): xa = bx0 + pad + b * (bar_w + gap); db.rectangle([xa, by0 + pad, xa + bar_w, by1 - pad], fill=ink_b)
    db.text((w // 2 + 28, 608), "100%", fill=ink_b, font=f_pct, anchor="mm"); im_b.save(p_boot, "PNG", optimize=True); return p_idle, p_boot
def _load_packed_img(path: Path, name: str) -> Any:
    img = bpy.data.images.load(str(path), check_existing=True); img.name, img.colorspace_settings.name = name, "sRGB"
    try: img.pack()
    except Exception: pass
    return img
def _mk_mat(name: str, types: tuple[str, ...]) -> tuple[Any, Any, list[Any]]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt, [nt.nodes.new(t) for t in types]
def _wire(nt: Any, links: tuple[tuple[Any, Any], ...]) -> None:
    for a, b in links: nt.links.new(a, b)
def _set_in(node: Any, kvs: dict[str, Any]) -> None:
    for k, v in kvs.items():
        if k in node.inputs: node.inputs[k].default_value = v
def _build_materials(env_root: Any, img_idle: Any, img_boot: Any, C: Any) -> dict[str, Any]:
    """Local-space Blender 5.3 PBR materials for Nokia 3310 damage, PCB, NiMH, copper-lead slug & glowing boot LCD."""
    def _pbr(nm: str, rgba: tuple[float, ...], met: float, rgh: float, ani: float = 0.0, ct: float = 0.0, sc: float = 160.0, bs: float = 0.12, bd: float = 0.00045, ior: float = 1.49, vor: bool = False) -> Any:
        m, nt, (out, bsdf, tc, noi, mr, bmp) = _mk_mat(nm, ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeBump"))
        tc.object, mr.clamp = env_root, True; _set_in(bsdf, {"Base Color": rgba, "Metallic": met, "IOR": ior, "Anisotropic": ani, "Coat Weight": ct, "Coat Roughness": 0.06, "Specular IOR Level": 0.48})
        _set_in(noi, {"Scale": sc, "Detail": 6.0, "Roughness": 0.62}); _set_in(mr, {"From Min": 0.25, "From Max": 0.78, "To Min": max(0.04, rgh - 0.04), "To Max": min(0.96, rgh + 0.05)}); _set_in(bmp, {"Strength": bs, "Distance": bd})
        if vor:
            vn, mx = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeMath"); _set_in(vn, {"Scale": sc * 2.2}); mx.operation, mx.use_clamp = "MULTIPLY", True
            _wire(nt, ((tc.outputs["Object"], vn.inputs["Vector"]), (noi.outputs["Fac"], mx.inputs[0]), (vn.outputs["Distance"], mx.inputs[1]), (mx.outputs["Value"], bmp.inputs["Height"])))
        else: _wire(nt, ((noi.outputs["Fac"], bmp.inputs["Height"]),))
        _wire(nt, ((tc.outputs["Object"], noi.inputs["Vector"]), (noi.outputs["Fac"], mr.inputs["Value"]), (mr.outputs["Result"], bsdf.inputs["Roughness"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"]))); return m
    m_pcb, nt, (out, bsdf, tc, w1, w2, mxw, mr, mc, mm, mrg, bmp) = _mk_mat("Mat_P21_Nokia_PCB", ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeBump"))
    tc.object, w1.bands_direction, w2.bands_direction, mxw.operation = env_root, "X", "Z", "MAXIMUM"; mr.clamp = mm.clamp = mrg.clamp = True
    _set_in(w1, {"Scale": 240.0, "Distortion": 0.34}); _set_in(w2, {"Scale": 210.0, "Distortion": 0.28}); _set_in(mr, {"From Min": 0.90, "From Max": 0.96}); mc.data_type, mc.inputs[6].default_value, mc.inputs[7].default_value = "RGBA", (0.010, 0.064, 0.024, 1.0), (0.62, 0.44, 0.14, 1.0)
    _set_in(bsdf, {"Coat Weight": 0.22, "Coat Roughness": 0.14, "Specular IOR Level": 0.44}); _set_in(mm, {"To Min": 0.0, "To Max": 0.94}); _set_in(mrg, {"To Min": 0.42, "To Max": 0.22}); _set_in(bmp, {"Strength": 0.14, "Distance": 0.00018})
    _wire(nt, ((tc.outputs["Object"], w1.inputs["Vector"]), (tc.outputs["Object"], w2.inputs["Vector"]), (w1.outputs["Fac"], mxw.inputs[0]), (w2.outputs["Fac"], mxw.inputs[1]), (mxw.outputs["Value"], mr.inputs["Value"]), (mr.outputs["Result"], mc.inputs[0]), (mr.outputs["Result"], mm.inputs["Value"]), (mr.outputs["Result"], mrg.inputs["Value"]), (mr.outputs["Result"], bmp.inputs["Height"]), (mc.outputs[2], bsdf.inputs["Base Color"]), (mm.outputs["Result"], bsdf.inputs["Metallic"]), (mrg.outputs["Result"], bsdf.inputs["Roughness"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])))
    m_lens, nt, (out, tr, gl, lw, lp, mx1, mx2) = _mk_mat("Mat_P21_Nokia_AcrylicLens", ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    _set_in(tr, {"Color": (0.98, 0.99, 0.98, 1.0)}); _set_in(gl, {"Color": (0.96, 0.99, 1.0, 1.0), "Roughness": 0.03}); _set_in(lw, {"Blend": 0.14})
    _wire(nt, ((lw.outputs["Fresnel"], mx1.inputs[0]), (tr.outputs["BSDF"], mx1.inputs[1]), (gl.outputs["BSDF"], mx1.inputs[2]), (lp.outputs["Is Shadow Ray"], mx2.inputs[0]), (mx1.outputs["Shader"], mx2.inputs[1]), (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"])))
    def _mk_lcd(nm: str, ia: Any, ib: Any | None = None, ev: float = 0.25) -> tuple[Any, Any, Any]:
        m, nt, (out, bsdf, tc, ta) = _mk_mat(nm, ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexImage"))
        ta.image, ta.interpolation = ia, "Linear"; _set_in(bsdf, {"Roughness": 0.22, "Specular IOR Level": 0.36, "Coat Weight": 0.85, "Coat Roughness": 0.035, "Emission Strength": ev}); _wire(nt, ((tc.outputs["UV"], ta.inputs["Vector"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])))
        if ib is None: _wire(nt, ((ta.outputs["Color"], bsdf.inputs["Base Color"]), (ta.outputs["Color"], bsdf.inputs["Emission Color"]))); return m, None, bsdf.inputs["Emission Strength"]
        tb, mx = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeMix"); tb.image, tb.interpolation, mx.data_type, mx.clamp_factor, mx.inputs[0].default_value = ib, "Linear", "RGBA", True, 0.0
        _wire(nt, ((tc.outputs["UV"], tb.inputs["Vector"]), (ta.outputs["Color"], mx.inputs[6]), (tb.outputs["Color"], mx.inputs[7]), (mx.outputs[2], bsdf.inputs["Base Color"]), (mx.outputs[2], bsdf.inputs["Emission Color"]))); return m, mx.inputs[0], bsdf.inputs["Emission Strength"]
    m_lcd_s, _, em_s = _mk_lcd("Mat_P21_Nokia_LCD_Single", img_idle, None, 0.30)
    for fr, ev in ((1, 0.30), (int(C.EV["single_nokia_hit"]) - 1, 0.30), (int(C.EV["single_nokia_hit"]) + 2, 0.0), (513, 0.0), (519, 0.30), (542, 0.30)): em_s.default_value = ev; em_s.keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(m_lcd_s.node_tree, "LINEAR"); m_lcd_st, _, _ = _mk_lcd("Mat_P21_Nokia_LCD_StackIdle", img_idle, None, 0.0); m_lcd_h, mix_h, em_h = _mk_lcd("Mat_P21_Nokia_LCD_HeroBoot", img_idle, img_boot, 0.0); f_on = 1268
    for fr, mv, ev in ((1, 0.0, 0.0), (f_on - 1, 0.0, 0.0), (f_on, 1.0, 1.22), (1338, 1.0, 1.22), (1339, 1.0, 0.92), (int(C.TOTAL_FRAMES), 1.0, 0.92)): mix_h.default_value, em_h.default_value = mv, ev; mix_h.keyframe_insert("default_value", frame=fr); em_h.keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(m_lcd_h.node_tree, "CONSTANT")
    return {
        "polycarb": _pbr("Mat_P21_Nokia_NavyPolycarb", (0.016, 0.026, 0.056, 1.0), 0.0, 0.34, ct=0.14, sc=210.0, bs=0.14, bd=0.00045, ior=1.49, vor=True), "stress": _pbr("Mat_P21_Nokia_StressPolycarb", (0.065, 0.086, 0.138, 1.0), 0.0, 0.56, sc=280.0, bs=0.40, bd=0.00065, vor=True),
        "bezel": _pbr("Mat_P21_Nokia_SilverBezel", (0.64, 0.67, 0.72, 1.0), 0.70, 0.22, ani=0.35, ct=0.35, sc=180.0, bs=0.06, bd=0.0002), "steel": _pbr("Mat_P21_Nokia_SteelFrame", (0.78, 0.81, 0.84, 1.0), 0.96, 0.21, ani=0.55, sc=220.0, bs=0.10, bd=0.00022),
        "battery": _pbr("Mat_P21_Nokia_BMC3_Battery", (0.34, 0.37, 0.42, 1.0), 0.90, 0.26, ani=0.48, sc=160.0, bs=0.14, bd=0.00032), "ic": _pbr("Mat_P21_Nokia_IC_Black", (0.016, 0.018, 0.022, 1.0), 0.04, 0.44, sc=220.0, bs=0.08, bd=0.0002),
        "copper": _pbr("Mat_P21_Nokia_CopperSlug", (0.92, 0.46, 0.16, 1.0), 0.98, 0.16, ani=0.40, sc=140.0, bs=0.22, bd=0.00045), "lead": _pbr("Mat_P21_Nokia_LeadCore", (0.26, 0.28, 0.31, 1.0), 0.82, 0.36, sc=190.0, bs=0.28, bd=0.00045),
        "char": _pbr("Mat_P21_Nokia_CharredEdge", (0.010, 0.010, 0.011, 1.0), 0.04, 0.92, sc=180.0, bs=0.40, bd=0.0008), "pcb": m_pcb, "lens": m_lens, "lcd_single": m_lcd_s, "lcd_stack": m_lcd_st, "lcd_hero": m_lcd_h,
    }
def _mk_empty(name: str, col: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    o = bpy.data.objects.new(name, None); o.empty_display_type, o.empty_display_size, o.location, o.parent = "PLAIN_AXES", 0.025, loc, parent; col.objects.link(o); return o
def _bm_to_obj(bm: Any, name: str, col: Any, mats: list[Any], parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), recalc: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free(); mesh.update(); o = bpy.data.objects.new(name, mesh); o.location, o.parent = loc, parent; col.objects.link(o); return o
def _add_plate(bm: Any, sz: tuple[float, float, float], ctr: tuple[float, float, float], mi: int, p: float = 0.42, nu: int = 16) -> None:
    hx, hy, hz, (cx, cy, cz) = 0.5 * sz[0], 0.5 * sz[1], 0.5 * sz[2], ctr; rf, rb = [], []
    for k in range(nu):
        ca, sa = math.cos(2.0 * math.pi * k / nu), math.sin(2.0 * math.pi * k / nu); sx, sz_ = math.copysign(abs(ca) ** p, ca), math.copysign(abs(sa) ** p, sa)
        rf.append(bm.verts.new((cx + hx * sx, cy - hy, cz + hz * sz_))); rb.append(bm.verts.new((cx + hx * sx, cy + hy, cz + hz * sz_)))
    cf, cb = bm.verts.new((cx, cy - hy, cz)), bm.verts.new((cx, cy + hy, cz))
    for k in range(nu):
        kn = (k + 1) % nu
        for vs in ((cf, rf[k], rf[kn]), (cb, rb[kn], rb[k]), (rf[k], rb[k], rb[kn], rf[kn])): f = bm.faces.new(vs); f.smooth, f.material_index = True, mi
def _load_blendkit_nokia_template(C: Any) -> tuple[Any | None, Any | None]:
    """Load real Blendkit Nokia 3310 (16k verts + 4K PBR), normalize to exact 48x22x113mm centered at origin."""
    try:
        import cc0_assets  # noqa: E402
        tmp_col = bpy.data.collections.new("_Tmp_BK_Nokia3310"); root = cc0_assets.load_blendkit_model(_BK_NOKIA_UUID, collection=tmp_col)
        src = next((o for o in (root, *root.children_recursive) if o.type == "MESH" and len(o.data.vertices) > 500), None)
        if src is None: raise RuntimeError("Blendkit Nokia 3310 mesh missing")
        mw, tpl = src.matrix_world.copy(), src.data.copy(); tpl.name = "P21_Nokia3310_BK_Template"; pts = [mw @ v.co for v in tpl.vertices]
        xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]; cx, cy, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))
        sx, sy, sz = float(C.NOKIA_W) / max(1e-5, max(xs) - min(xs)), float(C.NOKIA_THICK) / max(1e-5, max(ys) - min(ys)), float(C.NOKIA_H) / max(1e-5, max(zs) - min(zs))
        for v, p in zip(tpl.vertices, pts): v.co = Vector(((p.x - cx) * sx, (p.y - cy) * sy, (p.z - cz) * sz))
        tpl.update(); bk_mat = tpl.materials[0].copy() if tpl.materials and tpl.materials[0] else None
        if bk_mat is not None:
            bk_mat.name = "Mat_P21_Nokia3310_BK"
            for nd in (bk_mat.node_tree.nodes if bk_mat.node_tree else ()):
                if nd.type == "BSDF_PRINCIPLED" and "Coat Weight" in nd.inputs: nd.inputs["Coat Weight"].default_value = 0.14
                elif nd.type == "TEX_IMAGE" and nd.image:
                    try: nd.image.pack()
                    except Exception: pass
            tpl.materials[0] = bk_mat
        for o in list(tmp_col.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(tmp_col); return tpl, bk_mat
    except Exception as exc: print(f"[p21_nokia_stack] Blendkit Nokia 3310 fallback ({exc})", flush=True); return None, None
def _subdivide_rear_zone(mesh: Any, rad: float = 0.024, cuts: int = 3) -> None:
    bm = bmesh.new(); bm.from_mesh(mesh); es = [e for e in bm.edges if all(v.co.y > 0.0035 and math.hypot(v.co.x, v.co.z) < rad for v in e.verts)]
    if es: bmesh.ops.subdivide_edges(bm, edges=es, cuts=cuts, use_grid_fill=True)
    bm.to_mesh(mesh); bm.free(); mesh.update()
def _fallback_shell_bm(C: Any) -> Any:
    bm, hw0, ht0, hh0, nu, rings = bmesh.new(), C.NOKIA_HALF_X, C.NOKIA_HALF_Y, C.NOKIA_HALF_Z, 36, []
    for zn in (-0.98, -0.84, -0.62, -0.34, -0.10, 0.0, 0.10, 0.28, 0.48, 0.72, 0.90, 0.995):
        z, cap = zn * hh0, math.sqrt(max(0.06, 1.0 - max(0.0, (abs(zn) - 0.76) / 0.25) ** 2)) if abs(zn) > 0.76 else 1.0; rx, ry = hw0 * cap, ht0 * (0.62 + 0.38 * cap)
        rings.append([bm.verts.new((rx * math.copysign(abs(math.cos(a)) ** 0.56, math.cos(a)), (-0.0080 if ry * math.copysign(abs(math.sin(a)) ** 0.58, math.sin(a)) < -0.004 and abs(rx * math.copysign(abs(math.cos(a)) ** 0.56, math.cos(a))) < 0.0155 and 0.004 < z < 0.0265 else ry * math.copysign(abs(math.sin(a)) ** 0.58, math.sin(a))), z)) for a in (2.0 * math.pi * k / nu for k in range(nu))])
    cb, ct = bm.verts.new((0.0, 0.0, -hh0)), bm.verts.new((0.0, 0.0, hh0))
    for i in range(len(rings) - 1):
        for k in range(nu): kn = (k + 1) % nu; bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])).smooth = True
    for k in range(nu): kn = (k + 1) % nu; bm.faces.new((cb, rings[0][kn], rings[0][k])).smooth = bm.faces.new((ct, rings[-1][k], rings[-1][kn])).smooth = True
    return bm
def _build_nokia_unit(name: str, col: Any, C: Any, mats: dict[str, Any], lcd_mat: Any, parent: Any, loc: tuple[float, float, float], tpl_mesh: Any = None, subdiv_rear: bool = False, exposed_single: bool = False) -> dict[str, Any]:
    root = _mk_empty(name, col, loc=loc, parent=parent)
    if tpl_mesh is not None:
        m_sh = tpl_mesh.copy(); m_sh.name = f"{name}_Shell_Mesh"; m_sh.materials.append(mats["stress"]); m_sh.materials.append(mats["char"])
        if subdiv_rear: _subdivide_rear_zone(m_sh, rad=0.024, cuts=3)
        shell = bpy.data.objects.new(f"{name}_Shell", m_sh); shell.parent = root; col.objects.link(shell)
    else: shell = _bm_to_obj(_fallback_shell_bm(C), f"{name}_Shell", col, [mats["polycarb"], mats["stress"], mats["char"]], parent=root)
    bm_l = bmesh.new(); uv_l = bm_l.loops.layers.uv.new("UVMap"); fl = bm_l.faces.new([bm_l.verts.new(p) for p in ((-0.0148, -0.00912, 0.0048), (0.0148, -0.00912, 0.0048), (0.0148, -0.00872, 0.0258), (-0.0148, -0.00872, 0.0258))]); fl.smooth = False
    for lp, uv in zip(fl.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))): lp[uv_l].uv = uv
    lcd = _bm_to_obj(bm_l, f"{name}_LCD", col, [lcd_mat], parent=root, recalc=False); lcd.visible_shadow = False; bm_st = bmesh.new(); _add_plate(bm_st, (0.036, 0.0020, 0.088), (0.0, -0.0052, 0.0), 0, p=0.45, nu=16); steel = _bm_to_obj(bm_st, f"{name}_SteelMidFrame", col, [mats["steel"]], parent=root); bm_pcb, bm_bt = bmesh.new(), bmesh.new()
    if exposed_single:
        _add_plate(bm_pcb, (0.026, 0.0018, 0.056), (0.0, 0.0074, 0.002), 0, p=0.42, nu=16)
        for sz, ctr, mi in (((0.018, 0.0012, 0.014), (0.001, 0.0082, 0.005), 0), ((0.0055, 0.0010, 0.0055), (-0.003, 0.0089, 0.0055), 1), ((0.0045, 0.0010, 0.007), (0.0055, 0.0089, 0.0045), 2), ((0.013, 0.0007, 0.0015), (0.001, 0.0090, 0.0095), 3), ((0.012, 0.0007, 0.0014), (0.001, 0.0090, 0.0010), 3), ((0.0015, 0.0007, 0.011), (0.002, 0.0090, 0.0055), 3)): _add_plate(bm_pcb, sz, ctr, mi, p=0.20, nu=10)
        _add_plate(bm_bt, (0.024, 0.0042, 0.022), (-0.001, 0.0071, -0.0130), 0, p=0.35, nu=16); _add_plate(bm_bt, (0.012, 0.0012, 0.0022), (0.001, 0.0093, -0.0026), 1, p=0.20, nu=10)
    else:
        _add_plate(bm_pcb, (0.034, 0.0018, 0.084), (0.0, -0.0022, -0.001), 0, p=0.42, nu=16)
        for sz, ctr, mi in (((0.010, 0.0014, 0.010), (0.0, -0.0010, 0.007), 1), ((0.009, 0.0014, 0.014), (-0.007, -0.0010, -0.013), 2), ((0.012, 0.0012, 0.009), (0.0, -0.0010, -0.028), 3)): _add_plate(bm_pcb, sz, ctr, mi, p=0.25, nu=10)
        _add_plate(bm_bt, (0.030, 0.0068, 0.048), (0.0, 0.0028, -0.009), 0, p=0.38, nu=16)
    pcb = _bm_to_obj(bm_pcb, f"{name}_EmeraldPCB", col, [mats["pcb"], mats["ic"], mats["steel"], mats["copper"]], parent=root); batt = _bm_to_obj(bm_bt, f"{name}_NiMHBattery", col, [mats["battery"], mats["copper"]], parent=root)
    return {"root": root, "shell": shell, "lcd": lcd, "lens": lcd, "steel": steel, "pcb": pcb, "battery": batt}
def _build_blown_single_shell(shell_src: Any, parent: Any, col: Any) -> Any:
    """True jagged cut-open rear exit cavity (hole_r~11.5mm) + 2.2mm fracture rim & dark 5.2mm front entry hole."""
    me = shell_src.data.copy(); me.name = "P21_Single_Nokia_Shell_Blown_Mesh"; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    _rr = lambda a: 0.0118 * (1.0 + 0.13 * math.sin(3.0 * a + 0.4) + 0.10 * math.cos(5.0 * a - 0.7) + 0.08 * math.sin(9.0 * a + 1.2) + 0.05 * math.cos(13.0 * a))
    _rf = lambda a: 0.0052 * (1.0 + 0.14 * math.sin(5.0 * a + 0.3) + 0.09 * math.cos(7.0 * a - 0.6))
    del_f = [f for f in bm.faces if (f.calc_center_median().y > 0.0025 and math.hypot(f.calc_center_median().x / 1.08, f.calc_center_median().z) < _rr(math.atan2(f.calc_center_median().z, f.calc_center_median().x))) or (f.calc_center_median().y < -0.0025 and math.hypot(f.calc_center_median().x, f.calc_center_median().z) < _rf(math.atan2(f.calc_center_median().z, f.calc_center_median().x)))]
    if del_f: bmesh.ops.delete(bm, geom=del_f, context="FACES")
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z; r, a = math.hypot(x / (1.08 if y > 0.0 else 1.0), z), math.atan2(z, x)
        if y > 0.0025 and (_rr(a) - 0.001 <= r < _rr(a) + 0.0044): v.co.y += (0.0011 + 0.0015 * (0.5 + 0.5 * math.sin(7.0 * a + 0.3))) * (max(0.0, 1.0 - max(0.0, r - _rr(a)) / 0.0044) ** 2)
        elif y < -0.0025 and (_rf(a) - 0.001 <= r < _rf(a) + 0.0032): v.co.y += 0.0014 * (max(0.0, 1.0 - max(0.0, r - _rf(a)) / 0.0032) ** 2)
    for is_rear, dy, rlim, mi in ((True, -0.0022, 0.0185, 1), (False, 0.0022, 0.0095, 2)):
        es = [e for e in bm.edges if e.is_boundary and ((e.verts[0].co.y > 0.0025) if is_rear else (e.verts[0].co.y < -0.0025)) and math.hypot(0.5 * (e.verts[0].co.x + e.verts[1].co.x), 0.5 * (e.verts[0].co.z + e.verts[1].co.z)) < rlim]
        if not es: continue
        for g in bmesh.ops.extrude_edge_only(bm, edges=es)["geom"]:
            if isinstance(g, bmesh.types.BMVert): g.co.y += dy; g.co.x *= 0.97; g.co.z *= 0.97
            elif isinstance(g, bmesh.types.BMFace): g.material_index = mi; g.smooth = False
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); ob = bpy.data.objects.new("P21_Single_Nokia_Shell_Blown", me); ob.parent = parent; col.objects.link(ob); return ob
def _add_crater_key(shell: Any, key_name: str, y_side: float, rad: float, push_y: float, widen: float, kfs: list[tuple[int, float]], mode: str = "crater") -> Any:
    if not shell.data.shape_keys: shell.shape_key_add(name="Basis", from_mix=False)
    sk = shell.shape_key_add(name=key_name, from_mix=False)
    for v in shell.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z; r = math.hypot(x, z)
        if not (((y_side < 0.0 and y < -0.0025) or (y_side > 0.0 and y > 0.0025)) and r < rad): continue
        u, ang = 1.0 - r / rad, math.atan2(z, x)
        if mode == "bulge": w, sp = (u * u * (3.0 - 2.0 * u)) * (0.90 + 0.16 * math.cos(5.0 * ang + 0.3)), max(0.0, 1.0 - r / (0.44 * rad)); sk.data[v.index].co = (x + widen * sp * math.cos(ang), y + push_y * w, z + widen * sp * math.sin(ang))
        else: w = (u * u * (3.0 - 2.0 * u)) * (1.0 + 0.25 * math.sin(7.0 * ang + 0.5)); sk.data[v.index].co = (x + widen * w * math.cos(ang), y + push_y * w, z + widen * w * math.sin(ang))
    for fr, val in kfs: sk.value = val; sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(shell.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); return sk
def _build_front_shatter(name: str, parent: Any, col: Any, mats: dict[str, Any], seed: int, kfs_scale: list[tuple[int, float]], include_lcd_cracks: bool = True) -> Any:
    rng, bm = random.Random(seed), bmesh.new()
    for k in range(10):
        a = 2.0 * math.pi * k / 10.0 + rng.uniform(-0.16, 0.16); ca, sa = math.cos(a), math.sin(a); r0, r1, wd = 0.0050, rng.uniform(0.0076, 0.0112), rng.uniform(0.0010, 0.0022)
        f = bm.faces.new([bm.verts.new(p) for p in ((r0 * ca - wd * sa, -0.0096, r0 * sa + wd * ca), (r0 * ca + wd * sa, -0.0096, r0 * sa - wd * ca), (r1 * ca + 0.4 * wd * sa, -0.0110 - rng.uniform(0.0005, 0.0018), r1 * sa - 0.4 * wd * ca), (r1 * ca - 0.4 * wd * sa, -0.0110 - rng.uniform(0.0005, 0.0018), r1 * sa + 0.4 * wd * ca))]); f.smooth, f.material_index = False, (0 if k % 3 == 0 else (1 if k % 3 == 1 else 2))
    if include_lcd_cracks:
        for cx0, cz0, cx1, cz1, w_ in ((-0.001, 0.0048, -0.0140, 0.0225, 0.00042), (0.001, 0.0048, 0.0144, 0.0246, 0.00045), (0.0, 0.0048, -0.0048, 0.0255, 0.00044), (0.002, 0.0048, 0.0088, 0.0252, 0.00038), (-0.0125, 0.0135, 0.0138, 0.0168, 0.00034), (-0.0095, 0.0085, 0.0115, 0.0110, 0.00034), (-0.0105, 0.0205, 0.0118, 0.0224, 0.00032)):
            dx, dz = cx1 - cx0, cz1 - cz0; ln = max(1e-5, math.hypot(dx, dz)); nx, nz = -dz / ln * w_, dx / ln * w_; y0, y1 = -0.00936 + 0.018 * (cz0 - 0.0048), -0.00936 + 0.018 * (cz1 - 0.0048)
            f = bm.faces.new([bm.verts.new(p) for p in ((cx0 - nx, y0, cz0 - nz), (cx0 + nx, y0, cz0 + nz), (cx1 + nx, y1, cz1 + nz), (cx1 - nx, y1, cz1 - nz))]); f.smooth, f.material_index = False, 0
        for px, pz, rx, rz, tilt in ((-0.007, 0.011, 0.0042, 0.0052, -0.0014), (0.005, 0.015, 0.0048, 0.0042, -0.0018), (-0.002, 0.020, 0.0044, 0.0036, -0.0012), (0.009, 0.010, 0.0038, 0.0042, -0.0015), (-0.009, 0.019, 0.0036, 0.0038, -0.0010), (0.002, 0.008, 0.0040, 0.0035, -0.0016)):
            f = bm.faces.new([bm.verts.new(p) for p in ((px - rx, -0.00948, pz), (px + rx, -0.00930 + tilt, pz - rz * 0.5), (px + 0.25 * rx, -0.00970 + tilt * 0.6, pz + rz))]); f.smooth, f.material_index = False, 3
    obj = _bm_to_obj(bm, name, col, [mats["char"], mats["stress"], mats["polycarb"], mats["lens"]], parent=parent); obj.visible_shadow = False
    for fr, sc in kfs_scale: obj.scale = (sc, sc, sc); obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED"); return obj
def _build_single_blowout_and_shards(single_root: Any, col: Any, mats: dict[str, Any]) -> tuple[Any, list[Any]]:
    rng, bm = random.Random(2101), bmesh.new()
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0 + rng.uniform(-0.18, 0.18); ca, sa = math.cos(ang), math.sin(ang); r0, r1, wd, oy = rng.uniform(0.0110, 0.0124), rng.uniform(0.0126, 0.0144), rng.uniform(0.0012, 0.0020), rng.uniform(0.0108, 0.0128)
        f = bm.faces.new([bm.verts.new(p) for p in ((r0 * ca - wd * sa, 0.0095, r0 * sa + wd * ca), (r0 * ca + wd * sa, 0.0095, r0 * sa - wd * ca), (r1 * ca + 0.45 * wd * sa, oy, r1 * sa - 0.45 * wd * ca), (r1 * ca - 0.45 * wd * sa, oy + 0.0005, r1 * sa + 0.45 * wd * ca))]); f.smooth, f.material_index = False, (0 if k % 4 == 0 else (3 if k % 4 == 1 else (5 if k % 4 == 2 else 1)))
    bm.normal_update(); bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0014); core = _bm_to_obj(bm, "P21_Single_BlowoutCore", col, [mats["pcb"], mats["polycarb"], mats["steel"], mats["copper"], mats["char"], mats["battery"]], parent=single_root)
    for fr, sc in ((228, 0.35), (240, 1.0), (362, 1.0), (496, 1.0), (508, 0.35), (510, 0.08)): core.scale = (sc, sc, sc); core.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(core, "BEZIER", handle_type="AUTO_CLAMPED"); shards, smats = [], (mats["polycarb"], mats["pcb"], mats["battery"], mats["copper"], mats["bezel"])
    for idx in range(18):
        bm_s = bmesh.new(); sx, sy, sz = rng.uniform(0.0024, 0.0068), rng.uniform(0.0009, 0.0024), rng.uniform(0.0026, 0.0072); vs = [bm_s.verts.new((rng.uniform(-sx, sx), rng.uniform(-sy, sy), rng.uniform(-sz, sz))) for _ in range(5)]
        for tri in ((0, 1, 2), (1, 3, 2), (3, 0, 2), (0, 4, 1), (1, 4, 3), (3, 4, 0)): bm_s.faces.new((vs[tri[0]], vs[tri[1]], vs[tri[2]])).smooth = False
        sh = _bm_to_obj(bm_s, f"P21_SingleShard_{idx + 1:02d}", col, [smats[idx % len(smats)]], parent=single_root); ang, sr, dy, rx, ry, rz = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.018, 0.085), rng.uniform(0.035, 0.220), rng.uniform(-6.0, 6.0), rng.uniform(-6.0, 6.0), rng.uniform(-6.0, 6.0)
        for fr, u in ((218, 0.0), (240, 0.38), (362, 0.88), (491, 1.0), (505, 0.42), (515, 0.0)): sh.location, sh.rotation_euler = (sr * u * math.cos(ang), 0.012 + dy * u, sr * u * math.sin(ang) - 0.022 * u * u), (rx * u, ry * u, rz * u); sh.keyframe_insert("location", frame=fr); sh.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(sh, "BEZIER", handle_type="AUTO_CLAMPED"); shards.append(sh)
    return core, shards
def _shell_bvh(shell: Any, sk_vals: dict[str, float] | None = None) -> Any:
    bm = bmesh.new(); bm.from_mesh(shell.data); bm.verts.ensure_lookup_table()
    if sk_vals and shell.data.shape_keys:
        base = shell.data.shape_keys.key_blocks[0]
        for kn, w in sk_vals.items():
            if (kb := shell.data.shape_keys.key_blocks.get(kn)) is not None:
                for v in bm.verts: v.co += (kb.data[v.index].co - base.data[v.index].co) * float(w)
    bm.normal_update(); bvh = BVHTree.FromBMesh(bm); bm.free(); return bvh
def _bvh_hit(bvh: Any, ro: Vector, rd: Vector, off: float, min_dot: float = 0.35, lcd_front: bool = False) -> tuple[Vector, Vector] | None:
    loc, nrm, _, _ = bvh.ray_cast(ro, rd)
    if loc is None or nrm.dot(-rd) < min_dot: return None
    p = loc + nrm * off
    if lcd_front and abs(p.x) < 0.0148 and 0.0046 <= p.z <= 0.0258: p.y = min(p.y, -0.00948 + 0.019 * (p.z - 0.0048))
    return p, nrm
def _add_bvh_crack(bm: Any, bvh: Any, pts: list[Vector], rd: Vector, w0: float, w1: float, off: float, mi: int, min_dot: float = 0.40, lcd_front: bool = False) -> None:
    hits = [h for ro in pts if (h := _bvh_hit(bvh, ro, rd, off, min_dot=min_dot, lcd_front=lcd_front)) is not None]
    if len(hits) < 2: return
    pairs, n = [], len(hits)
    for i, (p, nrm) in enumerate(hits):
        t = hits[min(i + 1, n - 1)][0] - hits[max(i - 1, 0)][0]; t = t.normalized() if t.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        bi = nrm.cross(t); bi = bi.normalized() if bi.length > 1e-6 else Vector((1.0, 0.0, 0.0)); w = w0 + (w1 - w0) * (float(i) / float(n - 1)); pairs.append((bm.verts.new(p - bi * w), bm.verts.new(p + bi * w)))
    for i in range(n - 1): f = bm.faces.new((pairs[i][0], pairs[i][1], pairs[i + 1][1], pairs[i + 1][0])); f.smooth, f.material_index = False, mi
def _add_bvh_patch(bm: Any, bvh: Any, ctr: tuple[float, float], radii: tuple[float, ...], rd: Vector, offs: tuple[float, ...], mis: tuple[int, ...], nu: int = 24, axis: str = "Y", scale_z: float = 1.0, min_dot: float = 0.45, lcd_front: bool = False, cap_center: Vector | None = None, seed: int = 1) -> None:
    rings: list[list[Any]] = []
    for ri, (rad, off) in enumerate(zip(radii, offs)):
        ring = []
        for k in range(nu):
            a = 2.0 * math.pi * k / nu; jit = 1.0 + 0.14 * math.sin(5.0 * a + seed) + 0.10 * math.cos(8.0 * a - 0.5 * seed) + 0.06 * math.sin(13.0 * a + ri)
            u, v = ctr[0] + rad * jit * math.cos(a), ctr[1] + rad * jit * scale_z * math.sin(a)
            ro = Vector((0.04 if rd.x < 0 else -0.04, max(-0.0096, min(0.0096, u)), v)) if axis == "X" else Vector((max(-0.0156, min(0.0156, u)), 0.04 if rd.y < 0 else -0.04, max(-0.0175, min(0.0252, v))))
            h = _bvh_hit(bvh, ro, rd, off, min_dot=min_dot, lcd_front=lcd_front); ring.append(bm.verts.new(h[0]) if h is not None else None)
        rings.append(ring)
    if cap_center is not None:
        vc = bm.verts.new(cap_center)
        for k in range(nu):
            if rings[0][k] and rings[0][(k + 1) % nu]: f = bm.faces.new((vc, rings[0][k], rings[0][(k + 1) % nu])); f.smooth, f.material_index = False, mis[0]
    for ri in range(len(rings) - 1):
        for k in range(nu):
            kn = (k + 1) % nu; v0, v1, v2, v3 = rings[ri][k], rings[ri][kn], rings[ri + 1][kn], rings[ri + 1][k]
            if v0 and v1 and v2 and v3: f = bm.faces.new((v0, v1, v2, v3)); f.smooth, f.material_index = False, mis[min(ri + (1 if cap_center is not None else 0), len(mis) - 1)]
def _build_p3_split_and_slug(phone3_root: Any, phone3_shell: Any, col: Any, C: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    bm, nu, nv = bmesh.new(), 32, 8; rs = [[bm.verts.new((r * (1.0 + 0.12 * math.cos(5 * a)) * math.cos(a), yy, r * (1.0 + 0.12 * math.cos(5 * a)) * math.sin(a))) for a in (2.0 * math.pi * k / nu for k in range(nu))] for iv in range(1, nv + 1) for th in (0.5 * math.pi * iv / float(nv),) for r in (0.0068 * (max(0.0, math.sin(th)) ** 0.48),) for yy in (0.0040 * (max(0.0, math.cos(th)) ** 1.15),)]
    cf, cb = bm.verts.new((0.0, 0.0040, 0.0)), bm.verts.new((0.0, -0.0036, 0.0))
    for k in range(nu):
        for vs, mi in (((cf, rs[0][k], rs[0][(k + 1) % nu]), 1), ((cb, rs[-1][(k + 1) % nu], rs[-1][k]), 2)): f = bm.faces.new(vs); f.smooth, f.material_index = True, mi
    for iv in range(nv - 1):
        for k in range(nu): kn = (k + 1) % nu; f = bm.faces.new((rs[iv][k], rs[iv + 1][k], rs[iv + 1][kn], rs[iv][kn])); f.smooth, f.material_index = True, (1 if iv < 2 else 0)
    slug = _bm_to_obj(bm, "P21_Phone3_WedgedSlug", col, [mats["copper"], mats["lead"], mats["char"]], parent=phone3_root, loc=(0.0, 0.0168, 0.0))
    for fr, sc in ((1036, 0.40), (1075, 0.85), (int(C.EV["bullet_stop"]), 1.0), (int(C.TOTAL_FRAMES), 1.0)): slug.scale = (sc, sc, sc); slug.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(slug, "BEZIER", handle_type="AUTO_CLAMPED"); bvh, rd, rng, bm_p = _shell_bvh(phone3_shell, {"RearDentBulge": 1.0}), Vector((0.0, -1.0, 0.0)), random.Random(2103), bmesh.new()
    _add_bvh_patch(bm_p, bvh, (0.0, 0.0), (0.0056, 0.0088, 0.0126), rd, (0.00058, 0.00040, 0.00025), (2, 1), nu=28, axis="Y", min_dot=0.26, seed=3)
    for k in range(9):
        ang = 2.0 * math.pi * k / 9.0 + rng.uniform(-0.18, 0.18); ca, sa = math.cos(ang), math.sin(ang); r0, r1, wd = 0.0054, rng.uniform(0.0076, 0.0098), rng.uniform(0.0009, 0.0017)
        h0, h1 = _bvh_hit(bvh, Vector((r0 * ca, 0.04, r0 * sa)), rd, 0.00055, min_dot=0.26), _bvh_hit(bvh, Vector((r1 * ca, 0.04, r1 * sa)), rd, 0.00145, min_dot=0.26)
        if h0 and h1: bi = Vector((-sa, 0.0, ca)) * wd; p0, p1 = h0[0], h1[0] + Vector((0.0, rng.uniform(0.0004, 0.0010), 0.0)); f = bm_p.faces.new([bm_p.verts.new(q) for q in (p0 - bi, p0 + bi, p1 + 0.45 * bi, p1 - 0.45 * bi)]); f.smooth, f.material_index = False, (2 if k % 2 == 0 else 1)
        r_end = rng.uniform(0.0138, 0.0176); _add_bvh_crack(bm_p, bvh, [Vector((max(-0.0168, min(0.0168, (0.0062 + (r_end - 0.0062) * s / 5.0) * math.cos(ang + (0.0 if s == 0 else rng.uniform(-0.16, 0.16))))), 0.04, max(-0.0185, min(0.0185, (0.0062 + (r_end - 0.0062) * s / 5.0) * math.sin(ang + (0.0 if s == 0 else rng.uniform(-0.16, 0.16))))))) for s in range(6)], rd, 0.00066, 0.00014, 0.00034, 2, min_dot=0.26)
        if k % 2 == 0: fa = ang + rng.choice((-0.46, 0.46)); _add_bvh_crack(bm_p, bvh, [Vector((max(-0.0168, min(0.0168, (0.0098 + 0.0016 * j) * math.cos(fa + 0.10 * j))), 0.04, max(-0.0185, min(0.0185, (0.0098 + 0.0016 * j) * math.sin(fa + 0.10 * j))))) for j in range(4)], rd, 0.00038, 0.00010, 0.00032, 1, min_dot=0.26)
    for v in bm_p.verts: v.co.y -= 0.0112
    split = _bm_to_obj(bm_p, "P21_Stack_P3_Split", col, [mats["polycarb"], mats["stress"], mats["char"]], parent=phone3_root, loc=(0.0, 0.0112, 0.0)); split.visible_shadow = False
    for fr in (1036, 1060, 1080, int(C.EV["bullet_stop"]), int(C.TOTAL_FRAMES)):
        d_f = float(C.phone3_dent_at(fr)); sc_xz = 0.42 + 0.58 * d_f; split.scale = (sc_xz, max(0.40, min(1.05, d_f + 0.10 if fr < int(C.EV["bullet_stop"]) else 1.0)), sc_xz); split.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(split, "BEZIER", handle_type="AUTO_CLAMPED"); return slug, split
def _build_beat6_stack_damage(phones: list[dict[str, Any]], col: Any, mats: dict[str, Any], f_b6: int, tf: int) -> list[Any]:
    """Beat 6 (f1147..1440) BVH-flush 9mm entry crater, spiderwebbed LCD, chipped bezel & side scorch on Phones #1-#3."""
    def _lcd_strip(bm: Any, x0: float, z0: float, x1: float, z1: float, w: float, mi: int = 0) -> None:
        dx, dz = x1 - x0, z1 - z0; ln = max(1e-5, math.hypot(dx, dz)); nx, nz = -dz / ln * w, dx / ln * w; y0, y1 = -0.00948 + 0.019 * (z0 - 0.0048), -0.00948 + 0.019 * (z1 - 0.0048)
        f = bm.faces.new([bm.verts.new(p) for p in ((x0 - nx, y0, z0 - nz), (x0 + nx, y0, z0 + nz), (x1 + nx, y1, z1 + nz), (x1 - nx, y1, z1 - nz))]); f.smooth, f.material_index = False, mi
    out_objs: list[Any] = []; bvh1, rdf, rdx, bm1, rng = _shell_bvh(phones[0]["shell"], {"EntryCrater": 1.0}), Vector((0.0, 1.0, 0.0)), Vector((-1.0, 0.0, 0.0)), bmesh.new(), random.Random(2601)
    _add_bvh_patch(bm1, bvh1, (0.0, 0.0005), (0.0066, 0.0102, 0.0140), rdf, (0.00038, 0.00030, 0.00022), (0, 0, 1), nu=24, axis="Y", min_dot=0.25, lcd_front=True, cap_center=Vector((0.0, -0.0022, 0.0005)), seed=11)
    for bx0, bz0, bx1, bz1 in ((-0.0108, 0.0034, -0.0042, 0.0056), (0.0040, 0.0032, 0.0112, 0.0058), (-0.0052, 0.0042, 0.0056, 0.0062)): _add_bvh_crack(bm1, bvh1, [Vector((bx0 + (bx1 - bx0) * t, -0.04, bz0 + (bz1 - bz0) * t)) for t in (0.0, 0.35, 0.7, 1.0)], rdf, 0.0014, 0.0009, 0.00038, 0, min_dot=0.25, lcd_front=True)
    for ang in (-2.55, -1.85, -1.05, -0.35, 0.30, 2.82): _add_bvh_crack(bm1, bvh1, [Vector((max(-0.0165, min(0.0165, (0.0062 + 0.0024 * j) * math.cos(ang + 0.09 * math.sin(j * 2.1)))), -0.04, (0.0005 + (0.0062 + 0.0024 * j) * math.sin(ang + 0.09 * math.sin(j * 2.1))))) for j in range(6)], rdf, 0.00080, 0.00022, 0.00032, 0, min_dot=0.28, lcd_front=True)
    ink_pts = [bm1.verts.new((0.0004 + (0.0072 + 0.0014 * math.sin(5 * a)) * math.cos(a), -0.00948 + 0.019 * max(0.0, 0.0074 + 0.0052 * math.sin(a) - 0.0048), max(0.0048, min(0.0138, 0.0074 + (0.0052 + 0.0010 * math.cos(4 * a)) * math.sin(a))))) for a in (2.0 * math.pi * k / 14.0 for k in range(14))]; vi_c = bm1.verts.new((0.0004, -0.00950 + 0.019 * 0.0026, 0.0074))
    for k in range(14): f = bm1.faces.new((vi_c, ink_pts[k], ink_pts[(k + 1) % 14])); f.smooth, f.material_index = False, 0
    for ex, ez in ((-0.0142, 0.0115), (-0.0138, 0.0225), (-0.0062, 0.0254), (0.0012, 0.0254), (0.0092, 0.0250), (0.0142, 0.0210), (0.0142, 0.0105)):
        mx, mz = 0.5 * ex + rng.uniform(-0.0018, 0.0018), 0.5 * (0.0052 + ez) + rng.uniform(-0.0012, 0.0012); _lcd_strip(bm1, 0.0, 0.0052, mx, mz, 0.00088, 0); _lcd_strip(bm1, mx, mz, ex, ez, 0.00048, 0)
    for rr in (0.0092, 0.0156):
        ring_p = [(max(-0.0142, min(0.0142, rr * math.cos(a))), max(0.0050, min(0.0252, 0.0052 + rr * math.sin(a)))) for a in (0.14 + 0.36 * j for j in range(9))]
        for j in range(len(ring_p) - 1): _lcd_strip(bm1, ring_p[j][0], ring_p[j][1], ring_p[j + 1][0], ring_p[j + 1][1], 0.00050, 0)
    for px, pz, rx, rz in ((-0.0065, 0.0135, 0.0042, 0.0046), (0.0058, 0.0162, 0.0045, 0.0042), (-0.0015, 0.0205, 0.0042, 0.0036), (0.0085, 0.0115, 0.0036, 0.0040)):
        yb = -0.00956 + 0.019 * (pz - 0.0048); f = bm1.faces.new([bm1.verts.new(p) for p in ((px - rx, yb, pz), (px + rx, yb - 0.0007, pz - 0.5 * rz), (px + 0.2 * rx, yb - 0.0004, pz + rz))]); f.smooth, f.material_index = False, 2
    _add_bvh_patch(bm1, bvh1, (0.0050, 0.0060), (0.0042, 0.0072), rdx, (0.00024, 0.00018), (0, 1), nu=18, axis="X", scale_z=1.75, min_dot=0.38, seed=21)
    o1 = _bm_to_obj(bm1, "P21_Stack_P1_BattleDamage", col, [mats["char"], mats["stress"], mats["lens"]], parent=phones[0]["root"]); o1.visible_shadow = False; SA.keyframe_visibility(o1, [(f_b6, tf)], total_frames=tf); out_objs.append(o1)
    for idx, cy_s, cz_s, sd in ((1, 0.000, 0.008, 2602), (2, -0.002, 0.006, 2603)):
        bvhs, bms, rngs = _shell_bvh(phones[idx]["shell"], None), bmesh.new(), random.Random(sd)
        _add_bvh_patch(bms, bvhs, (cy_s, cz_s), (0.0046, 0.0078), rdx, (0.00026, 0.00018), (0, 1), nu=20, axis="X", scale_z=1.85, min_dot=0.38, seed=sd)
        _add_bvh_patch(bms, bvhs, (cy_s - 0.003, 0.036), (0.0032, 0.0055), rdx, (0.00024, 0.00016), (0, 1), nu=16, axis="X", scale_z=1.40, min_dot=0.35, seed=sd + 7)
        for k in range(4): a = -0.9 + 1.1 * k + rngs.uniform(-0.18, 0.18); _add_bvh_crack(bms, bvhs, [Vector((0.04, max(-0.0094, min(0.0094, cy_s + (0.002 + 0.0022 * j) * math.cos(a + 0.12 * j))), cz_s + (0.004 + 0.0052 * j) * math.sin(a + 0.10 * j))) for j in range(5)], rdx, 0.00075, 0.00020, 0.00024, 0, min_dot=0.38)
        ob = _bm_to_obj(bms, f"P21_Stack_P{idx + 1}_BattleDamage", col, [mats["char"], mats["stress"]], parent=phones[idx]["root"]); ob.visible_shadow = False; SA.keyframe_visibility(ob, [(f_b6, tf)], total_frames=tf); out_objs.append(ob)
    return out_objs
def _build_bench_debris(stack_root: Any, col: Any, C: Any, mats: dict[str, Any]) -> Any:
    rng, bm = random.Random(2199), bmesh.new()
    for k in range(26):
        ang, rad = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.072, 0.165); cx, cy, cz = rad * math.cos(ang), rad * math.sin(ang) - 0.01, float(C.Z_BENCH) + 0.0020; sx, sy, sz = rng.uniform(0.0035, 0.0095), rng.uniform(0.0035, 0.0085), rng.uniform(0.0012, 0.0030); vs = [bm.verts.new((cx + rng.uniform(-sx, sx), cy + rng.uniform(-sy, sy), cz + (0.0 if j < 3 else sz))) for j in range(5)]
        for tri in ((0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0), (0, 4, 2), (2, 4, 1)): f = bm.faces.new((vs[tri[0]], vs[tri[1]], vs[tri[2]])); f.smooth, f.material_index = False, k % 5
    return _bm_to_obj(bm, "P21_Stack_BenchDebris", col, [mats["polycarb"], mats["pcb"], mats["char"], mats["copper"], mats["bezel"]], parent=stack_root)
def build_nokia_stack(col: Any, scene: Any = None, C: Any = None) -> dict[str, Any]:
    """Build Blendkit Nokia 3310 single cut-open shatter/rewind + battle-damaged 4-Nokia stack & glowing green Phone #4."""
    _ = scene; C = _C_DEFAULT if C is None else C; tf = int(C.TOTAL_FRAMES); p_idle, p_boot = generate_lcd_textures(_EP_SRC.parent / "assets"); img_idle, img_boot = _load_packed_img(p_idle, "P21_Nokia_LCD_Idle_2K"), _load_packed_img(p_boot, "P21_Nokia_LCD_Boot_2K")
    env_root = _mk_empty("P21_Nokia_TexRoot", col, loc=(0.0, 0.0, C.Z_NOKIA_CENTER)); mats = _build_materials(env_root, img_idle, img_boot, C); tpl_mesh, bk_mat = _load_blendkit_nokia_template(C)
    if bk_mat is not None: mats["nokia_bk"] = bk_mat
    single_root = _mk_empty("P21_Single_Nokia_Root", col); f_hit, f_rw_end = int(C.EV["single_nokia_hit"]), int(C.BEATS["3A_REWIND_TRACK"][1])
    single = _build_nokia_unit("P21_Single_Nokia", col, C, mats, mats["lcd_single"], single_root, (0.0, C.Y_SINGLE_NOKIA, C.Z_NOKIA_CENTER), tpl_mesh=tpl_mesh, subdiv_rear=True, exposed_single=True)
    single_blown = _build_blown_single_shell(single["shell"], single["root"], col); _add_crater_key(single["shell"], "EntryCrater", -1.0, 0.0175, 0.0085, 0.0032, [(1, 0.0), (f_hit - 1, 0.0), (f_hit, 0.42), (f_hit + 10, 1.0), (506, 1.0), (517, 0.0), (542, 0.0)], mode="crater")
    single_front = _build_front_shatter("P21_Single_FrontShatter", single["root"], col, mats, 2102, [(f_hit, 0.52), (f_hit + 10, 1.0), (498, 1.0), (515, 0.06)], include_lcd_cracks=True); single_core, single_shards = _build_single_blowout_and_shards(single["root"], col, mats)
    for o in [single_root, *single_root.children_recursive]: SA.keyframe_visibility(o, [(1, f_rw_end)], total_frames=tf)
    SA.keyframe_visibility(single["shell"], [(1, 227), (511, f_rw_end)], total_frames=tf); SA.keyframe_visibility(single_front, [(f_hit, 515)], total_frames=tf)
    for o in (single_blown, single_core, single["pcb"], single["battery"]): SA.keyframe_visibility(o, [(228, 510)], total_frames=tf)
    for sh in single_shards: sh.animation_data_clear(); sh.hide_render = sh.hide_viewport = True
    stack_root = _mk_empty("P21_Stack_Nokia_Root", col); f_st0, f_lift, f_b6 = int(C.BEATS["3B_FOUR_NOKIA_STACK"][0]), int(C.EV["phone4_lift"]), int(C.BEATS["6A_PHONE4_REVEAL"][0])
    kfs_sl = sorted({f_st0, *range(f_st0, int(C.EV["stack_lock"]) + 4, 2), int(C.EV["stack_lock"]) + 6, f_b6 - 1, f_b6, tf}); kfs_p4 = sorted(set(kfs_sl) | {988, 989} | set(range(f_lift, f_lift + 58, 3)) | {f_lift + 56, 1258, 1300, tf})
    def _p4_pose(fr: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        px, py, pz = C.stack_nokia_pos_at(3, fr); lf = float(C.phone4_lift_factor(fr)); return ((px, py + (_P4_B5_SPREAD_Y * (1.0 - lf) if float(fr) >= 989.0 else 0.0), pz), (math.radians(4.0 * lf), 0.0, math.radians(26.0 * lf)))
    phones: list[dict[str, Any]] = []
    for i in range(int(C.N_NOKIAS)):
        ph = _build_nokia_unit(f"P21_Stack_Nokia_{i + 1}", col, C, mats, (mats["lcd_hero"] if i == 3 else mats["lcd_stack"]), stack_root, C.stack_nokia_pos_at(i, f_st0), tpl_mesh=tpl_mesh, subdiv_rear=(i < 3))
        if i < 3: SA.animate_world_handoff(ph["root"], lambda fr, idx=i: C.stack_nokia_pos_at(idx, fr), kfs_sl, interp="BEZIER", total_frames=tf); SA.set_fcurve_interp(ph["root"], interp="CONSTANT", frames=(f_b6 - 1,))
        else: SA.animate_world_handoff(ph["root"], _p4_pose, kfs_p4, interp="BEZIER", total_frames=tf); SA.set_fcurve_interp(ph["root"], interp="CONSTANT", frames=(988, f_b6 - 1))
        phones.append(ph)
    _xf = lambda yt: next((f for f in range(710, 1111) if float(C.bullet_pos_at(f)[1]) >= yt), 1110); f_p1f, f_p1b, f_p2b = _xf(C.Y_STACK_FRONT), _xf(C.Y_STACK_FRONT + C.NOKIA_THICK), _xf(C.Y_PHONE3_FRONT)
    for sh_o, knm, ysd, r_, py_, wd_, f0_ in ((phones[0]["shell"], "EntryCrater", -1.0, 0.017, 0.0085, 0.0032, f_p1f), (phones[0]["shell"], "ExitCrater", 1.0, 0.018, 0.0022, 0.0030, f_p1b), (phones[1]["shell"], "EntryCrater", -1.0, 0.017, 0.0080, 0.0030, f_p1b), (phones[1]["shell"], "ExitCrater", 1.0, 0.018, 0.0022, 0.0030, f_p2b), (phones[2]["shell"], "EntryCrater", -1.0, 0.016, 0.0072, 0.0028, f_p2b)): _add_crater_key(sh_o, knm, ysd, r_, py_, wd_, [(f_st0, 0.0), (f0_ - 1, 0.0), (f0_ + 10, 1.0), (tf, 1.0)], mode="crater")
    dent_kfs = [(fr, float(C.phone3_dent_at(fr))) for fr in sorted({f_st0, 1018, *range(1020, int(C.EV["bullet_stop"]) + 2, 6), int(C.EV["bullet_stop"]), tf})]; p3_dent_sk = _add_crater_key(phones[2]["shell"], "RearDentBulge", 1.0, 0.0215, 0.0058, 0.0032, dent_kfs, mode="bulge")
    for poly in phones[2]["shell"].data.polygons:
        if poly.center.y > 0.004 and math.hypot(poly.center.x, poly.center.z) < 0.0058: poly.material_index = 2
    p1_dmg = _build_front_shatter("P21_Stack_P1_Damage", phones[0]["root"], col, mats, 2111, [(f_p1f, 0.10), (f_p1f + 12, 1.0), (f_b6 - 1, 1.0)], include_lcd_cracks=True); p2_dmg = _build_front_shatter("P21_Stack_P2_Damage", phones[1]["root"], col, mats, 2112, [(f_p1b, 0.10), (f_p1b + 12, 1.0), (f_b6 - 1, 1.0)], include_lcd_cracks=False)
    p3_slug, p3_split = _build_p3_split_and_slug(phones[2]["root"], phones[2]["shell"], col, C, mats); deb = _build_bench_debris(stack_root, col, C, mats); timed = {p1_dmg, p2_dmg, p3_slug, p3_split, deb}
    for o in [stack_root, *stack_root.children_recursive]:
        if o not in timed: SA.keyframe_visibility(o, [(f_st0, tf)], total_frames=tf)
    for o, f0, f1 in ((p1_dmg, f_p1f, f_b6 - 1), (p2_dmg, f_p1b, f_b6 - 1), (p3_slug, 1036, tf), (p3_split, 1036, tf), (deb, 740, tf)): SA.keyframe_visibility(o, [(f0, f1)], total_frames=tf)
    b6_dmg = _build_beat6_stack_damage(phones, col, mats, f_b6, tf)
    return {"tex_root": env_root, "single_root": single_root, "single_nokia": single, "single_shell_blown": single_blown, "single_front_shatter": single_front, "single_blowout": single_core, "single_shards": single_shards, "stack_root": stack_root, "stack_nokias": phones, "stack_roots": [p["root"] for p in phones], "shells": [p["shell"] for p in phones], "phone1": phones[0], "phone2": phones[1], "phone3": phones[2], "phone4": phones[3], "phone_1": phones[0], "phone_2": phones[1], "phone_3": phones[2], "phone_4": phones[3], "phone3_dent_sk": p3_dent_sk, "phone3_wedged_slug": p3_slug, "phone3_split": p3_split, "beat6_damage": b6_dmg, "bench_debris": deb, "phone4_lcd": phones[3]["lcd"], "phone4_lcd_mat": mats["lcd_hero"], "materials": mats, "textures": {"idle": str(p_idle), "boot": str(p_boot)}}
if __name__ == "__main__": p_i, p_b = generate_lcd_textures(force=True); print(f"[p21_nokia_stack] Generated 2K LCD textures: {p_i.name}, {p_b.name}")
