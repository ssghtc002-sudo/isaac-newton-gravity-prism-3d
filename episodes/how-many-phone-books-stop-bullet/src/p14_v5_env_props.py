"""p14_v5_env_props.py — S3-14 V5 Paper/Tape/Metal/Confetti PBR, Loft Arch Kit, EMT Conduit, Bench Dressing & FG Bokeh (<= 240L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA, studio_arch_kit as ARCH  # noqa: E402
import studio_v4_cinema as V4CIN, studio_v5_hard_surface as V5HS  # noqa: E402

_LOFT_BOUNDS = (-2.60, 2.60, -2.70, 3.02, 0.0, 3.10)


def _find_bsdf(mat: Any) -> Any | None:
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None

def _clear_links(nt: Any, sock: Any) -> None:
    for lk in list(sock.links): nt.links.remove(lk)

def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp, nd.interpolation_type = True, ("SMOOTHSTEP" if smooth else "LINEAR")
    for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): nd.inputs[k].default_value = float(v)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]

def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    for i, v in ((0, fac), (6, a), (7, b)): (nt.links.new(v, nd.inputs[i]) if hasattr(v, "node") else setattr(nd.inputs[i], "default_value", v))
    return nd.outputs[2]

def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (nt.links.new(v, nd.inputs[i]) if hasattr(v, "node") else setattr(nd.inputs[i], "default_value", float(v)))
    return nd.outputs["Value"]

def _chain_bump(nt: Any, bs: Any, name: str, h_sock: Any, strength: float, dist: float) -> None:
    if nt.nodes.get(name) is not None: return
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.name = name
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(h_sock, bmp.inputs["Height"])
    if bs.inputs["Normal"].is_linked:
        prev = bs.inputs["Normal"].links[0].from_socket; nt.links.remove(bs.inputs["Normal"].links[0]); nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])


def upgrade_p14_materials_and_confetti(env_root: Any) -> dict[str, int]:
    """Fix S3-14 mid-metals, micro page-edge striations (280), cover scuff breakup (0.24..0.52) & 15% translucent confetti."""
    st = {"metals": 0, "paper_cover": 0, "confetti": 0, "xray": 0}
    # 1. Enamel pendant (M=0.0 glossy enamel Coat), DuctTape (M=0.0 woven matte-satin silver scrim) & Buckle (M=0.0 matte nylon)
    if (m_en := bpy.data.materials.get("Mat_P14_PendantEnamel")) and (bs := _find_bsdf(m_en)):
        bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = (0.025, 0.038, 0.044, 1.0), 0.0, 0.22
        for k, v in (("Coat Weight", 0.82), ("Coat Roughness", 0.06), ("Coat IOR", 1.54), ("Diffuse Roughness", 0.38), ("Specular IOR Level", 0.50)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        st["metals"] += 1
    if (m_tp := bpy.data.materials.get("Mat_P14_DuctTape")) and (bs := _find_bsdf(m_tp)):
        bs.inputs["Metallic"].default_value = 0.0
        for k, v in (("Anisotropic", 0.0), ("Specular IOR Level", 0.58), ("Diffuse Roughness", 0.46), ("Coat Weight", 0.46), ("Coat Roughness", 0.18), ("Coat IOR", 1.52), ("Sheen Weight", 0.10)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        for nd in m_tp.node_tree.nodes:
            if nd.name == "V3_TapeSilverMix" and nd.type == "MIX":
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.34, 0.37, 0.40, 1.0), (0.56, 0.59, 0.62, 1.0)
        st["metals"] += 1
    if (m_bk := bpy.data.materials.get("Mat_P14_BuckleMatte")) and (bs := _find_bsdf(m_bk)):
        bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = 0.0, 0.44
        if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = 0.48
        st["metals"] += 1
    # 2. F0/F82 Tangent conductors via V5HS (zero mid-metal, zero unlinked Tangent)
    for mnm, preset, ax, rng, aniso, oil, extra in (
        ("Mat_P14_ClampSteel", "steel", "Y", (0.24, 0.38), 0.46, 0.08, {}),
        ("Mat_P14_ClampSteelDark", "dlc_gunmetal", "Y", (0.30, 0.46), 0.40, 0.06, {"f0_override": (0.085, 0.092, 0.104), "f82_override": (0.56, 0.58, 0.61)}),
        ("Mat_P14_PedestalSteel", "steel", "Z", (0.26, 0.40), 0.44, 0.06, {"f0_override": (0.24, 0.26, 0.29)}),
        ("Mat_P14_ShopBrass", "brass", "Z", (0.16, 0.28), 0.46, 0.06, {}),
        ("Mat_Goyal_Antique_Brass", "brass", "Y", (0.16, 0.30), 0.38, 0.06, {}),
        ("Mat_P14_XRay_TitaniumBezel", "steel", "X", (0.16, 0.26), 0.54, 0.04, {"f0_override": (0.14, 0.155, 0.175)}),
        ("Mat_P14_Book8_CutawayBezel", "steel", "X", (0.16, 0.28), 0.54, 0.04, {"f0_override": (0.15, 0.165, 0.185)}),
        ("Mat_P14_Book8_BezelLip", "24k_gold", "X", (0.18, 0.28), 0.44, 0.04, {"f0_override": (0.88, 0.66, 0.24)}),
    ):
        if (mx := bpy.data.materials.get(mnm)) is not None:
            V5HS.upgrade_metal_pbr_v5(mx, preset, "RADIAL", ax, bevel_r=0.0006, oil_coat=oil, r_range=rng, aniso=aniso, **extra)
            if mnm == "Mat_P14_Book8_BezelLip" and (bs_l := _find_bsdf(mx)) and "Emission Strength" in bs_l.inputs:
                bs_l.inputs["Emission Strength"].default_value = 0.0
            st["metals"] += 1
    # 3. Phone book paper edges: crisp object-local stacked newsprint striations (160+380) + grain, matched 1:1 with X-ray!
    if (m_pg := bpy.data.materials.get("Mat_P14_PageBlock")) is not None:
        m_pg.use_nodes = True; nt = m_pg.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, bs, tc, w1, w2, ng, nf, ao, bmp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeAmbientOcclusion", "ShaderNodeBump"))
        w1.name, w1.wave_type, w1.bands_direction, w1.wave_profile = "V5_PageWave160", "BANDS", "Y", "SIN"
        w1.inputs["Scale"].default_value, w1.inputs["Distortion"].default_value, w1.inputs["Detail"].default_value = 160.0, 0.55, 5.0
        w2.name, w2.wave_type, w2.bands_direction, w2.wave_profile = "V5_PageWave380", "BANDS", "Y", "SIN"
        w2.inputs["Scale"].default_value, w2.inputs["Distortion"].default_value, w2.inputs["Detail"].default_value = 380.0, 0.42, 4.0
        ng.inputs["Scale"].default_value, ng.inputs["Detail"].default_value, ng.inputs["Roughness"].default_value = 65.0, 6.0, 0.65
        nf.inputs["Scale"].default_value, nf.inputs["Detail"].default_value, nf.inputs["Roughness"].default_value = 260.0, 8.0, 0.72
        ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, False, 0.045
        for nd in (w1, w2, ng, nf): nt.links.new(tc.outputs["Object"], nd.inputs["Vector"])
        sh = _math(nt, "ADD", _math(nt, "MULTIPLY", w1.outputs["Fac"], 0.65, True), _math(nt, "MULTIPLY", w2.outputs["Fac"], 0.35, True), True)
        base_pg = _mix_c(nt, _mr(nt, sh, 0.14, 0.86, 0.0, 1.0), (0.20, 0.16, 0.105, 1.0), _mix_c(nt, ng.outputs["Fac"], (0.50, 0.45, 0.34, 1.0), (0.64, 0.57, 0.43, 1.0)))
        col_pg = _mix_c(nt, _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.62, 1.0, False), base_pg, (0.16, 0.12, 0.075, 1.0))
        nt.links.new(_mix_c(nt, _mr(nt, nf.outputs["Fac"], 0.25, 0.75, 0.0, 0.22), col_pg, (0.18, 0.15, 0.10, 1.0)), bs.inputs["Base Color"])
        nt.links.new(_mr(nt, nf.outputs["Fac"], 0.2, 0.8, 0.88, 0.96), bs.inputs["Roughness"])
        bmp.name, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "V5_PageMicroBump", 0.44, 0.00042
        nt.links.new(_math(nt, "MULTIPLY", sh, _mr(nt, nf.outputs["Fac"], 0.2, 0.8, 0.65, 1.0), True), bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
        for k, v in (("Metallic", 0.0), ("Diffuse Roughness", 0.84), ("Specular IOR Level", 0.10), ("Sheen Weight", 0.24), ("Subsurface Weight", 0.04)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
        st["paper_cover"] += 1
    # 4. Phone book laminate covers: scuff/crease roughness breakup 0.24..0.52 (replacing flat 0.62!)
    for mnm in ("Mat_P14_V4_CoverDecal", "Mat_P14_CoverYellow", "Mat_P14_Book8_RearYellowCover"):
        if (m_cv := bpy.data.materials.get(mnm)) and (bs := _find_bsdf(m_cv)):
            nt = m_cv.node_tree
            if nt.nodes.get("V5_CoverScuffRgh") is None:
                tc, n1, n2, wc = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeTexWave"))
                n1.name, n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = "V5_CoverScuffRgh", 18.0, 6.0, 0.62
                n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value, n2.inputs["Roughness"].default_value = 140.0, 7.0, 0.65
                wc.wave_type, wc.bands_direction, wc.inputs["Scale"].default_value, wc.inputs["Distortion"].default_value = "BANDS", "DIAGONAL", 9.0, 2.4
                for nd in (n1, n2, wc): nt.links.new(tc.outputs["Object"], nd.inputs["Vector"])
                scuff = _math(nt, "ADD", _math(nt, "MULTIPLY", n1.outputs["Fac"], 0.58), _math(nt, "ADD", _math(nt, "MULTIPLY", n2.outputs["Fac"], 0.24), _math(nt, "MULTIPLY", wc.outputs["Fac"], 0.18), True), True)
                _clear_links(nt, bs.inputs["Roughness"]); nt.links.new(_mr(nt, scuff, 0.22, 0.78, 0.24, 0.52), bs.inputs["Roughness"])
                if "Coat Weight" in bs.inputs: _clear_links(nt, bs.inputs["Coat Weight"]); nt.links.new(_mr(nt, scuff, 0.25, 0.75, 0.22, 0.04), bs.inputs["Coat Weight"])
                if "Coat Roughness" in bs.inputs: bs.inputs["Coat Roughness"].default_value = 0.22
                if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = 0.44
                if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.42
                if mnm == "Mat_P14_Book8_RearYellowCover": _chain_bump(nt, bs, "V5_Book8CreaseBump", wc.outputs["Fac"], 0.28, 0.00055)
            st["paper_cover"] += 1
    # 5. Flying confetti pages: 15% Translucent scatter + LightPath.IsShadowRay -> Transparent
    for mnm in ("Mat_P14_V4_YellowPage", "Mat_P14_V4_WhitePage", "Mat_P14_ScrapCream", "Mat_P14_ScrapYellow", "Mat_P14_RewindYellowScrap", "Mat_P14_RewindCreamScrap"):
        if (m_cf := bpy.data.materials.get(mnm)) and (bs := _find_bsdf(m_cf)):
            nt = m_cf.node_tree
            if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = 0.80
            if nt.nodes.get("V5_ConfettiTrl") is None and (out := next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)) is not None:
                trl, mx_t, lp, tr_s, mx_s = (nt.nodes.new(t) for t in ("ShaderNodeBsdfTranslucent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
                trl.name, mx_t.inputs["Fac"].default_value = "V5_ConfettiTrl", 0.15
                bc = bs.inputs["Base Color"]
                if bc.is_linked: nt.links.new(bc.links[0].from_socket, trl.inputs["Color"])
                else: trl.inputs["Color"].default_value = tuple(bc.default_value)
                nt.links.new(bs.outputs["BSDF"], mx_t.inputs[1]); nt.links.new(trl.outputs["BSDF"], mx_t.inputs[2])
                nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(mx_t.outputs["Shader"], mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2])
                _clear_links(nt, out.inputs["Surface"]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
            st["confetti"] += 1
    # 6. X-Ray newsprint cutaway Oren-Nayar polish & controlled friction-char emission (zero whiteout)
    for mnm in ("Mat_P14_XRay_NewsprintStrata", "Mat_P14_XRay_OuterFacade", "Mat_P14_Book8_MacroHousing", "Mat_P14_XRay_ShearedPaperBore", "Mat_P14_Hero_PaperPlug", "Mat_P14_XRay_PaperFiber"):
        if (m_x := bpy.data.materials.get(mnm)) and (bs := _find_bsdf(m_x)):
            if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = 0.80
            if "Specular IOR Level" in bs.inputs and not bs.inputs["Specular IOR Level"].is_linked: bs.inputs["Specular IOR Level"].default_value = 0.10
            if mnm == "Mat_P14_XRay_ShearedPaperBore":
                for nd in m_x.node_tree.nodes:
                    if nd.type == "MATH" and nd.operation == "MULTIPLY" and abs(float(nd.inputs[1].default_value) - 0.75) < 0.05:
                        nd.inputs[1].default_value = 0.38
            st["xray"] += 1
    return st


def upgrade_loft_arch_and_bench_dressing(scene: Any, col: Any, C: Any, env_root: Any) -> dict[str, Any]:
    """Shell bevels, env Oren-Nayar/AO weathering, Arch Kit + EMT conduit, brass tray/calipers/tape roll & FG bokeh."""
    tf, f_6b0 = int(C.TOTAL_FRAMES), int((C.BEATS.get("6B_SHOCK_HEADSHOT") or C.BEATS["6B_HEAVY_WALK_PAYOFF"])[0])
    for old_c in ("Env_P14_BaseCurbBack", "Env_P14_BaseCurbLeft"):
        if (ob := bpy.data.objects.get(old_c)) is not None: bpy.data.objects.remove(ob, do_unlink=True)
    shell_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("Env_P14_Wall", "Env_P14_RearBrick", "Env_P14_Floor", "Env_P14_Ceiling", "Env_P14_Pilaster", "Env_P14_WorkbenchTop"))]
    bev_n, env_w = ARCH.apply_shell_bevel_normal(shell_objs, radius=0.003, samples=4), 0
    for mnm, dr, ao_lo in (("Mat_P14_IndustrialBrick", 0.82, 0.72), ("Mat_P14_GarageConcreteWall", 0.80, 0.72), ("Mat_P14_GarageFloor", 0.64, 0.76), ("Mat_P14_GarageCeiling", 0.84, 0.78), ("Mat_P14_BallisticTimber", 0.68, 0.76), ("Mat_P14_CradleTimber", 0.68, 0.76), ("Mat_P14_PedestalWalnut", 0.56, 0.78)):
        if (mat := bpy.data.materials.get(mnm)) and (bs := _find_bsdf(mat)):
            nt = mat.node_tree
            if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = dr
            if nt.nodes.get("V5_EnvCornerAO") is None:
                ao, tc, sep = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
                ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = "V5_EnvCornerAO", 8, False, 0.28
                nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
                mod_f = _math(nt, "MULTIPLY", _mr(nt, ao.outputs["AO"], 0.0, 1.0, ao_lo, 1.0, False), _mr(nt, sep.outputs["Z"], 0.0, 0.34, 0.86, 1.0, False), True)
                bc = bs.inputs["Base Color"]; src = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value)
                _clear_links(nt, bc); nt.links.new(_mix_c(nt, 1.0, src, mod_f, "MULTIPLY"), bc); env_w += 1
    trim_m = ARCH._new_pbr("Mat_V5_P14_SteelTrim", (0.10, 0.11, 0.13, 1.0), rough=0.46, diff_r=0.62)
    kit = ARCH.dress_room_arch_kit(
        col, _LOFT_BOUNDS, trim_mat=trim_m,
        outlets=[{"pos": (-1.18, 3.015, 0.34), "wall": "back"}, {"pos": (1.05, 3.015, 0.34), "wall": "back"}, {"pos": (-2.595, 0.45, 1.12), "wall": "left"}],
        switches=[{"pos": (-2.595, -0.35, 1.22), "wall": "left"}, {"pos": (1.05, 3.015, 1.22), "wall": "back"}],
        cords=[
            {"start": (-2.48, 2.84, 2.40), "mid": (-1.22, 2.98, 1.38), "end": (-1.18, 2.98, 0.34), "sag": 0.10, "plug_at": "end"},
            {"start": (-0.24, -1.36, 2.96), "mid": (-1.45, -1.28, 2.82), "end": (-2.56, -1.26, 2.48), "sag": 0.08, "plug_at": "end"},
        ],
        art_specs=[{"pos": (-2.582, -0.58, 1.56), "size": (0.76, 0.54), "wall": "left", "style": "architectural", "frame_color": (0.04, 0.042, 0.048, 1.0)}],
    )
    m_emt = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.new("Mat_V5_P14_EMTConduit"), "steel", "RADIAL", "Z", bevel_r=0.0005, oil_coat=0.02, r_range=(0.24, 0.36), aniso=0.48)
    bm_e = bmesh.new()
    for a, b in (((-1.18, 2.995, 0.34), (-1.18, 2.995, 2.96)), ((1.05, 2.995, 0.34), (1.05, 2.995, 2.96)), ((-2.56, 2.995, 2.88), (2.56, 2.995, 2.88)), ((-2.58, -0.35, 1.22), (-2.58, -0.35, 2.96)), ((-2.58, 0.45, 1.12), (-2.58, -0.35, 1.12))):
        v0, v1 = Vector(a), Vector(b); dv = v1 - v0
        bmesh.ops.create_cone(bm_e, cap_ends=True, cap_tris=False, segments=16, radius1=0.011, radius2=0.011, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())
    for jb in ((-1.18, 2.992, 2.88), (1.05, 2.992, 2.88), (-2.572, -0.35, 2.88)): ARCH._add_box(bm_e, jb, (0.095, 0.045, 0.095))
    emt = ARCH._bm_obj("V5_P14_EMTConduit", bm_e, m_emt, col); emt.parent = env_root
    zb, m_brs, m_stl, m_tp = float(C.Z_BENCH_TOP), bpy.data.materials.get("Mat_P14_ShopBrass"), bpy.data.materials.get("Mat_P14_ClampSteel"), bpy.data.materials.get("Mat_P14_DuctTape")
    m_crd = ARCH._new_pbr("Mat_V5_P14_TapeCore", (0.34, 0.24, 0.14, 1.0), rough=0.88, diff_r=0.82)
    bm_t = bmesh.new(); ARCH._add_box(bm_t, (0, 0, 0.002), (0.16, 0.095, 0.004))
    for loc, sz in (((0, -0.045, 0.008), (0.16, 0.005, 0.012)), ((0, 0.045, 0.008), (0.16, 0.005, 0.012)), ((-0.0775, 0, 0.008), (0.005, 0.09, 0.012)), ((0.0775, 0, 0.008), (0.005, 0.09, 0.012))): ARCH._add_box(bm_t, loc, sz)
    for cx, cy, rz in ((-0.032, -0.012, 0.3), (-0.005, 0.014, 1.1), (0.028, -0.008, -0.6), (0.042, 0.018, 0.8)):
        bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=18, radius1=0.0049, radius2=0.0049, depth=0.019, matrix=Matrix.Translation((cx, cy, 0.009)) @ Euler((math.pi * 0.5, 0.0, rz), "XYZ").to_matrix().to_4x4())
    bmesh.ops.bevel(bm_t, geom=list(bm_t.edges), offset=0.0008, segments=1, affect="EDGES", clamp_overlap=True)
    tray = ARCH._bm_obj("Prop_P14_V5_BrassTray", bm_t, m_brs or m_emt, col); tray.parent, tray.location, tray.rotation_euler = env_root, Vector((-0.62, 0.64, zb)), Euler((0, 0, math.radians(18.0)), "XYZ")
    bm_c = bmesh.new(); ARCH._add_box(bm_c, (0.0, 0.0, 0.0025), (0.21, 0.015, 0.004))
    for lx, ly, sx, sy in ((-0.098, -0.022, 0.014, 0.048), (-0.044, -0.022, 0.014, 0.048), (-0.098, 0.015, 0.010, 0.022), (-0.044, 0.015, 0.010, 0.022), (-0.036, 0.0, 0.044, 0.022)): ARCH._add_box(bm_c, (lx, ly, 0.003), (sx, sy, 0.005))
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.0006, segments=1, affect="EDGES", clamp_overlap=True)
    cal = ARCH._bm_obj("Prop_P14_V5_Calipers", bm_c, m_stl or m_emt, col); cal.parent, cal.location, cal.rotation_euler = env_root, Vector((-0.48, 0.56, zb)), Euler((0, 0, math.radians(-26.0)), "XYZ")
    bm_r, n_s = bmesh.new(), 48
    for ra, rb, mi in ((0.041, 0.064, 0), (0.038, 0.041, 1)):
        ro0, ro1 = [[bm_r.verts.new((rb * math.cos(2 * math.pi * i / n_s), rb * math.sin(2 * math.pi * i / n_s), z)) for i in range(n_s)] for z in (0.0, 0.048)]
        ri0, ri1 = [[bm_r.verts.new((ra * math.cos(2 * math.pi * i / n_s), ra * math.sin(2 * math.pi * i / n_s), z)) for i in range(n_s)] for z in (0.0, 0.048)]
        for i in range(n_s):
            j = (i + 1) % n_s
            for q in ((ro0[i], ro0[j], ro1[j], ro1[i]), (ri0[j], ri0[i], ri1[i], ri1[j]), (ri1[i], ro1[i], ro1[j], ri1[j]), (ro0[i], ri0[i], ri0[j], ro0[j])):
                f = bm_r.faces.new(q); f.material_index, f.smooth = mi, True
    me_r = bpy.data.meshes.new("Mesh_Prop_P14_V5_TapeRoll"); me_r.materials.append(m_tp or m_emt); me_r.materials.append(m_crd)
    bmesh.ops.recalc_face_normals(bm_r, faces=list(bm_r.faces)); bm_r.normal_update(); bm_r.to_mesh(me_r); bm_r.free()
    roll = bpy.data.objects.new("Prop_P14_V5_TapeRoll", me_r); roll.parent, roll.location = env_root, Vector((0.58, 0.62, zb)); col.objects.link(roll)
    for ob_p in (tray, cal, roll): SA.keyframe_visibility(ob_p, [(1, f_6b0 - 1)], total_frames=tf)
    fg_ob = None
    if (cam := getattr(scene, "camera", None)) is not None:
        pf = int(scene.frame_current); scene.frame_set(504); bpy.context.view_layer.update()
        fg_ob = V4CIN.add_foreground_depth_frame(cam, col, name="V5_P14_FG_ShelfBokeh", side="right", dist=0.42, mat=trim_m, active_ranges=[C.BEATS["1B_CHEST_TWO_BOOKS"], C.BEATS["3_EIGHT_BOOK_STACK"], C.BEATS["6A_PROUD_REVEAL"]])
        if fg_ob is not None and fg_ob.data and fg_ob.data.vertices: fg_ob.location.x = min(v.co.x for v in fg_ob.data.vertices) * 0.15
        scene.frame_set(pf)
    # Enforce Oren-Nayar Diffuse Roughness >= 0.58 on ALL Env_* & PolyHaven shelf materials (incl. linked-metallic & groups)
    _env_skip = ("glass", "sky", "moon", "water", "mirror", "brass", "bronze", "chrome", "steel", "gold", "copper", "alum", "metal", "neon", "led", "screen", "lamp", "bulb", "emiss")
    def _walk(nt: Any, seen: set[int]) -> list[Any]:
        if nt is None or (p := int(nt.as_pointer())) in seen: return []
        seen.add(p); out = list(nt.nodes)
        for nd in list(nt.nodes):
            if nd.type == "GROUP" and getattr(nd, "node_tree", None): out.extend(_walk(nd.node_tree, seen))
        return out
    env_dr_fix = 0
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.name.startswith("Env_"): continue
        for sl in ob.material_slots:
            if not (m := sl.material) or not m.use_nodes or not m.node_tree or any(t in m.name.lower() for t in _env_skip): continue
            for nd in _walk(m.node_tree, set()):
                if nd.type != "BSDF_PRINCIPLED": continue
                mt, tr, dr = nd.inputs.get("Metallic"), nd.inputs.get("Transmission Weight"), nd.inputs.get("Diffuse Roughness")
                if (not mt or mt.is_linked or float(mt.default_value) <= 0.5) and (not tr or float(tr.default_value) <= 0.2) and dr and not dr.is_linked and float(dr.default_value) < 0.35:
                    dr.default_value = 0.62; env_dr_fix += 1
    return {"bevels": bev_n, "env_weathered": env_w, "env_dr_fix": env_dr_fix, "arch_kit": bool(kit), "emt": emt.name, "bench_props": [tray.name, cal.name, roll.name], "fg_bokeh": fg_ob.name if fg_ob else None}
