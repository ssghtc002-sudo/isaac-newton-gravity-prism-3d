"""p14_v3_loft_upgrade.py — V3 Hollywood Industrial Loft Props, Edison String Lights, Weathered Timber & Book/Tape Shaders (<= 220L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import studio_cinema_lookdev as V3LOOK  # noqa: E402

# Exact +Z shelf deck heights of `steel_frame_shelves_01` at target_max_dim_m=1.85 (verified via Blender mesh probe)
SHELF_Z_TIERS = (0.116, 0.553, 0.990, 1.428, 1.842)


def _find_principled(mat: Any) -> Any | None:
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None

def _splice_ao(nt: Any, bsdf: Any, tag: str, dist: float, strength: float) -> None:
    """Multiply crevice Ambient Occlusion into Principled Base Color (Blender 5.3 Mix RGBA indices 6/7 -> 2)."""
    if nt.nodes.get(tag): return
    bc, ao, mx = bsdf.inputs["Base Color"], nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeMix")
    ao.name, ao.samples, ao.inputs["Distance"].default_value = tag, 8, float(dist)
    mx.name, mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value = f"{tag}_Mix", "RGBA", "MULTIPLY", True, float(strength)
    if bc.is_linked:
        src = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src, mx.inputs[6])
    else: mx.inputs[6].default_value = tuple(bc.default_value)
    nt.links.new(ao.outputs["Color"], mx.inputs[7]); nt.links.new(mx.outputs[2], bc)

def _chain_bump(nt: Any, bsdf: Any, tag: str, height_sock: Any, strength: float, dist: float) -> None:
    """Chain a Bump node cleanly onto Principled Normal without overwriting existing normal maps."""
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.name = tag
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height_sock, bmp.inputs["Height"]); nrm = bsdf.inputs["Normal"]
    if nrm.is_linked:
        prev = nrm.links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], nrm)

def _local_tc(nt: Any, env_root: Any, tag: str) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.name = tag
    if env_root is not None: tc.object = env_root
    return tc

def _upgrade_workbench_timber(env_root: Any) -> int:
    """Add micro-grain wood bump, crevice AO & matte Rough~0.84 finish to workbench & cradle timber (zero cartoon knots)."""
    upgraded = 0
    for mat_name in ("Mat_P14_BallisticTimber", "Mat_P14_CradleTimber"):
        mat = bpy.data.materials.get(mat_name); bsdf = _find_principled(mat)
        if mat is None or bsdf is None or mat.node_tree.nodes.get("V3_WoodGrainWave"): continue
        nt = mat.node_tree; tc = _local_tc(nt, env_root, "V3_WoodTC")
        wv, ns, mx = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMix")
        wv.name, wv.wave_type, wv.bands_direction = "V3_WoodGrainWave", "BANDS", "Y"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 34.0, 5.2, 6.0
        ns.name = "V3_WoodMicroNoise"
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 165.0, 7.0, 0.68
        mx.data_type, mx.inputs[0].default_value = "FLOAT", 0.50
        for a, b in ((tc.outputs["Object"], wv.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]), (wv.outputs["Fac"], mx.inputs[2]), (ns.outputs["Fac"], mx.inputs[3])): nt.links.new(a, b)
        _chain_bump(nt, bsdf, "V3_WoodGrainBump", mx.outputs[0], 0.20, 0.0011)
        _splice_ao(nt, bsdf, "V3_WoodCreviceAO", dist=0.20, strength=0.38)
        if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.30
        if not bsdf.inputs["Roughness"].is_linked: bsdf.inputs["Roughness"].default_value = 0.84
        upgraded += 1
    return upgraded


def _upgrade_phonebooks_and_tape(env_root: Any) -> dict[str, bool]:
    """Upgrade Phone Book pages (fine Y-axis paper-sheet striations + warm cream variation) & woven silver Duct Tape."""
    res = {"pages": False, "cover": False, "tape": False}

    # 1. Phone Book Page Block: fine subtle Y-axis page-sheet striations (scale=680) + warm cream variation (NO coarse wooden slats!)
    if (pages := bpy.data.materials.get("Mat_P14_PageBlock")) and (bsdf := _find_principled(pages)):
        nt = pages.node_tree
        if not nt.nodes.get("V3_PageStriationY"):
            tc = _local_tc(nt, env_root, "V3_PageTC")
            wv_y = nt.nodes.new("ShaderNodeTexWave")
            wv_y.name, wv_y.wave_type, wv_y.bands_direction, wv_y.wave_profile = "V3_PageStriationY", "BANDS", "Y", "SIN"
            wv_y.inputs["Scale"].default_value, wv_y.inputs["Distortion"].default_value, wv_y.inputs["Detail"].default_value = 680.0, 0.38, 3.0
            ns_var = nt.nodes.new("ShaderNodeTexNoise")
            ns_var.name = "V3_PageCreamVar"
            ns_var.inputs["Scale"].default_value, ns_var.inputs["Detail"].default_value, ns_var.inputs["Roughness"].default_value = 32.0, 5.0, 0.55
            ns_fray = nt.nodes.new("ShaderNodeTexNoise")
            ns_fray.name = "V3_PageFrayNoise"
            ns_fray.inputs["Scale"].default_value, ns_fray.inputs["Detail"].default_value, ns_fray.inputs["Roughness"].default_value = 240.0, 6.0, 0.65
            nt.links.new(tc.outputs["Object"], wv_y.inputs["Vector"])
            nt.links.new(tc.outputs["Object"], ns_var.inputs["Vector"])
            nt.links.new(tc.outputs["Object"], ns_fray.inputs["Vector"])
            cr_mix = nt.nodes.new("ShaderNodeMix")
            cr_mix.data_type, cr_mix.clamp_factor = "RGBA", True
            cr_mix.inputs[6].default_value, cr_mix.inputs[7].default_value = (0.91, 0.86, 0.72, 1.0), (1.00, 0.96, 0.86, 1.0)
            nt.links.new(ns_var.outputs["Fac"], cr_mix.inputs[0])
            bc = bsdf.inputs["Base Color"]
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type, mul.blend_type, mul.clamp_factor, mul.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.34
            if bc.is_linked:
                prev_c = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(prev_c, mul.inputs[6])
            else:
                mul.inputs[6].default_value = tuple(bc.default_value)
            nt.links.new(cr_mix.outputs[2], mul.inputs[7]); nt.links.new(mul.outputs[2], bc)
            str_mul = nt.nodes.new("ShaderNodeMix")
            str_mul.data_type, str_mul.blend_type, str_mul.clamp_factor = "RGBA", "MULTIPLY", True
            str_mul.inputs[7].default_value = (0.90, 0.87, 0.76, 1.0)
            nt.links.new(wv_y.outputs["Fac"], str_mul.inputs[0])
            prev_c2 = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(prev_c2, str_mul.inputs[6]); nt.links.new(str_mul.outputs[2], bc)
            _chain_bump(nt, bsdf, "V3_PageYStriationBump", wv_y.outputs["Fac"], 0.18, 0.00018)
            _chain_bump(nt, bsdf, "V3_PageFrayBump", ns_fray.outputs["Fac"], 0.12, 0.00024)
            _splice_ao(nt, bsdf, "V3_PageCreviceAO", dist=0.045, strength=0.22)
            res["pages"] = True

    if (cov := bpy.data.materials.get("Mat_P14_CoverYellow")) and (bsdf_c := _find_principled(cov)):
        _splice_ao(cov.node_tree, bsdf_c, "V3_CoverCreviceAO", dist=0.07, strength=0.22)
        res["cover"] = True

    # 2. Angle-Independent Semi-Metallic Satin Silver-Grey Woven-Scrim Duct Tape (Met=0.34, 0.28..0.50, Rough=0.34..0.44, Coat=0.42/0.22)
    if (tape := bpy.data.materials.get("Mat_P14_DuctTape")) is not None:
        tape.use_nodes = True; nt = tape.node_tree; nt.nodes.clear()
        out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord"); tc.name = "V3_TapeTC"
        sep, add_xy, cmb = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeCombineXYZ")
        add_xy.operation = "ADD"
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["X"], add_xy.inputs[0]); nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
        nt.links.new(add_xy.outputs["Value"], cmb.inputs["X"]); nt.links.new(sep.outputs["Z"], cmb.inputs["Z"])
        wu, wv = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
        wu.name, wv.name = "V3_TapeWaveU", "V3_TapeWaveV"
        for w_nd, d_ax in ((wu, "X"), (wv, "Z")):
            w_nd.wave_type, w_nd.bands_direction, w_nd.wave_profile = "BANDS", d_ax, "SIN"
            w_nd.inputs["Scale"].default_value, w_nd.inputs["Distortion"].default_value, w_nd.inputs["Detail"].default_value = 85.0, 0.04, 1.5
            nt.links.new(cmb.outputs["Vector"], w_nd.inputs["Vector"])
        w_max, w_mul = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        w_max.operation, w_mul.operation = "MAXIMUM", "MULTIPLY"
        nt.links.new(wu.outputs["Fac"], w_max.inputs[0]); nt.links.new(wv.outputs["Fac"], w_max.inputs[1])
        nt.links.new(wu.outputs["Fac"], w_mul.inputs[0]); nt.links.new(wv.outputs["Fac"], w_mul.inputs[1])
        weave = nt.nodes.new("ShaderNodeMix"); weave.name, weave.data_type, weave.inputs[0].default_value = "V3_TapeCrosshatch", "FLOAT", 0.38
        nt.links.new(w_max.outputs["Value"], weave.inputs[2]); nt.links.new(w_mul.outputs["Value"], weave.inputs[3])
        w_con = nt.nodes.new("ShaderNodeMapRange"); w_con.name, w_con.clamp = "V3_TapeScrimContrast", True
        w_con.inputs["From Min"].default_value, w_con.inputs["From Max"].default_value = 0.16, 0.88
        nt.links.new(weave.outputs[0], w_con.inputs["Value"])
        crink = nt.nodes.new("ShaderNodeTexNoise"); crink.name = "V3_TapeCrinkleNoise"
        crink.inputs["Scale"].default_value, crink.inputs["Detail"].default_value, crink.inputs["Roughness"].default_value, crink.inputs["Distortion"].default_value = 22.0, 5.0, 0.54, 0.20
        nt.links.new(tc.outputs["Object"], crink.inputs["Vector"])
        col_m = nt.nodes.new("ShaderNodeMix"); col_m.name, col_m.data_type, col_m.clamp_factor = "V3_TapeSilverMix", "RGBA", True
        col_m.inputs[6].default_value, col_m.inputs[7].default_value = (0.28, 0.30, 0.33, 1.0), (0.44, 0.47, 0.50, 1.0)
        nt.links.new(w_con.outputs["Result"], col_m.inputs[0])
        w_inv = nt.nodes.new("ShaderNodeMath"); w_inv.operation = "SUBTRACT"; w_inv.inputs[0].default_value = 1.0
        nt.links.new(w_con.outputs["Result"], w_inv.inputs[1])
        rgh_src = nt.nodes.new("ShaderNodeMix"); rgh_src.data_type, rgh_src.clamp_factor, rgh_src.inputs[0].default_value = "FLOAT", True, 0.45
        nt.links.new(crink.outputs["Fac"], rgh_src.inputs[2]); nt.links.new(w_inv.outputs["Value"], rgh_src.inputs[3])
        rgh_m = nt.nodes.new("ShaderNodeMapRange"); rgh_m.name, rgh_m.clamp = "V3_TapeRoughMR", True
        rgh_m.inputs["From Min"].default_value, rgh_m.inputs["From Max"].default_value = 0.20, 0.80
        rgh_m.inputs["To Min"].default_value, rgh_m.inputs["To Max"].default_value = 0.34, 0.44
        nt.links.new(rgh_src.outputs[0], rgh_m.inputs["Value"])
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = (0.36, 0.385, 0.415, 1.0), 0.39, 0.34
        nt.links.new(col_m.outputs[2], bsdf.inputs["Base Color"]); nt.links.new(rgh_m.outputs["Result"], bsdf.inputs["Roughness"])
        for k, v in (("Specular IOR Level", 0.50), ("Coat Weight", 0.42), ("Coat Roughness", 0.22), ("Coat IOR", 1.48), ("Anisotropic", 0.15), ("Sheen Weight", 0.0)):
            if k in bsdf.inputs: bsdf.inputs[k].default_value = v
        _chain_bump(nt, bsdf, "V3_TapeWeaveBump", w_con.outputs["Result"], 0.52, 0.00060)
        _chain_bump(nt, bsdf, "V3_TapeCrinkleBump", crink.outputs["Fac"], 0.18, 0.00080)
        if "Coat Normal" in bsdf.inputs:
            cb = nt.nodes.new("ShaderNodeBump"); cb.name = "V3_TapeCoatCrinkleBump"
            cb.inputs["Strength"].default_value, cb.inputs["Distance"].default_value = 0.10, 0.00060
            nt.links.new(crink.outputs["Fac"], cb.inputs["Height"]); nt.links.new(cb.outputs["Normal"], bsdf.inputs["Coat Normal"])
        _splice_ao(nt, bsdf, "V3_TapeCreviceAO", dist=0.030, strength=0.12)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        res["tape"] = True
    return res


def _clone_hierarchy(src: Any, new_name: str, col: Any, parent: Any, loc: tuple[float, float, float], rot_z_deg: float, scale_fac: float = 1.0) -> Any:
    from mathutils import Matrix  # type: ignore[import-not-found]
    bpy.context.view_layer.update()
    t_src = Matrix.Translation(src.matrix_world.translation) @ src.matrix_world.to_quaternion().to_matrix().to_4x4()
    t_inv = t_src.inverted()
    dst = bpy.data.objects.new(new_name, None)
    dst.empty_display_type, dst.empty_display_size = "PLAIN_AXES", 0.05
    col.objects.link(dst); dst.parent = parent
    dst.location, dst.rotation_euler, dst.scale = Vector(loc), (0.0, 0.0, math.radians(rot_z_deg)), (scale_fac, scale_fac, scale_fac)
    for ch in src.children_recursive:
        if ch.type == "MESH":
            dup = ch.copy(); dup.data = ch.data; dup.name = f"{new_name}_{ch.name}"
            col.objects.link(dup); dup.parent = dst; dup.matrix_parent_inverse.identity(); dup.matrix_basis = t_inv @ ch.matrix_world
    return dst


def _populate_loft_shelves_and_lights(col: Any, env_root: Any, add_lights: bool = True) -> dict[str, int]:
    """Ground shelf books, add center-rear shelving unit, richly stock Tiers 1-4 behind hero & catenary Edison string lights."""
    for nm, z_exact in (("Env_P14_ShelfBooksL", SHELF_Z_TIERS[2]), ("Env_P14_ShelfBooksL2", SHELF_Z_TIERS[3]), ("Env_P14_ShelfBooksR", SHELF_Z_TIERS[2])):
        if (ob := bpy.data.objects.get(nm)) is not None:
            ob.location.z, ob.location.y = z_exact, 2.73

    prop_count = 0
    if bpy.data.objects.get("Env_P14_ShelvesCenter") is None:
        if (sh_src := bpy.data.objects.get("Env_P14_ShelvesLeft")) is not None:
            _clone_hierarchy(sh_src, "Env_P14_ShelvesCenter", col, env_root, (-0.68, 2.74, 0.0), 0.0); prop_count += 1
        else:
            try:
                sh_c = cc0_assets.load_polyhaven_model("steel_frame_shelves_01", res="2k", root_name="Env_P14_ShelvesCenter", collection=col, target_max_dim_m=1.85, ground_z0=True)
                sh_c.location, sh_c.parent = Vector((-0.68, 2.74, 0.0)), env_root; prop_count += 1
            except Exception:
                pass

    # Richly stock Center & Left shelving Tiers 1-4 (especially Tiers 2 & 3 behind hero in f1350!) with cached PolyHaven props
    z1, z2, z3, z4 = SHELF_Z_TIERS[1], SHELF_Z_TIERS[2], SHELF_Z_TIERS[3], SHELF_Z_TIERS[4]
    placements: dict[tuple[str, str, float], list[tuple[str, tuple[float, float, float], float]]] = {
        ("metal_toolbox", "1k", 0.38): [
            ("Env_P14_V3_ToolboxL3", (-1.56, 2.73, z3), 14.0), ("Env_P14_V3_ToolboxC4", (-0.88, 2.73, z4), -10.0),
            ("Env_P14_V3_ToolboxC1", (-0.56, 2.73, z1), 8.0),
        ],
        ("oil_tin", "1k", 0.22): [
            ("Env_P14_V3_OilTinL4", (-1.48, 2.72, z4), -22.0), ("Env_P14_V3_OilTinL2", (-1.96, 2.72, z2), 18.0),
            ("Env_P14_V3_OilTinL3", (-1.34, 2.72, z3), -12.0), ("Env_P14_V3_OilTinC4", (-0.46, 2.72, z4), 26.0),
            ("Env_P14_V3_OilTinC3", (-0.64, 2.72, z3), -16.0), ("Env_P14_V3_OilTinC2", (-0.67, 2.72, z2), 14.0),
            ("Env_P14_V3_OilTinR3", (1.76, 2.72, z3), 12.0),
        ],
        ("wooden_crate_01", "2k", 0.34): [
            ("Env_P14_V3_CrateL4", (-1.90, 2.74, z4), -6.0), ("Env_P14_V3_CrateL2", (-1.42, 2.73, z2), 6.0),
            ("Env_P14_V3_CrateL1", (-1.72, 2.74, z1), 4.0), ("Env_P14_V3_CrateC2", (-0.93, 2.73, z2), -7.0),
            ("Env_P14_V3_CrateC3", (-0.41, 2.73, z3), 8.0), ("Env_P14_V3_CrateR3", (1.36, 2.74, z3), 9.0),
        ],
        ("book_encyclopedia_set_01", "2k", 0.33): [
            ("Env_P14_V3_BooksC3", (-0.92, 2.73, z3), 6.0), ("Env_P14_V3_BooksC2", (-0.42, 2.73, z2), -5.0),
            ("Env_P14_V3_BooksC1", (-0.94, 2.73, z1), 4.0),
        ],
    }
    for (aid, res_tag, dim_m), items in placements.items():
        first_nm, first_loc, first_rz = items[0]
        try:
            base_ob = cc0_assets.load_polyhaven_model(aid, res=res_tag, root_name=first_nm, collection=col, target_max_dim_m=dim_m, ground_z0=True)
            base_ob.location, base_ob.rotation_euler, base_ob.parent = Vector(first_loc), (0.0, 0.0, math.radians(first_rz)), env_root
            prop_count += 1
            for nm, loc, rz in items[1:]:
                _clone_hierarchy(base_ob, nm, col, env_root, loc, rz); prop_count += 1
        except Exception:
            continue

    light_objs = 0
    if add_lights:
        for nm, p0, p1 in (("V3_P14_EdisonStringL", (-2.48, 2.84, 2.40), (-0.48, 2.84, 2.36)), ("V3_P14_EdisonStringR", (-0.48, 2.84, 2.36), (1.65, 2.84, 2.42))):
            objs = V3LOOK.add_cinema_string_lights(nm, p0, p1, count=7, sag=0.24, rgb=(1.0, 0.64, 0.22), energy=28.0)
            for ob in objs:
                if ob.type == "LIGHT" or "Bulb" in ob.name:
                    ob.visible_glossy = False
                    if ob.type == "LIGHT" and hasattr(ob.data, "specular_factor"): ob.data.specular_factor = 0.0
            light_objs += len(objs)
    return {"props": prop_count, "string_light_objs": light_objs}

def _add_tape_spec_glint_cards(col: Any, C: Any) -> list[Any]:
    """Beat-6B-ONLY soft warm-neutral fill cards light-linked strictly to P14_Stack8_ChestHarness (even front/side/strap silver)."""
    import studio_animation as SA
    tf, b6b = int(C.TOTAL_FRAMES), (C.BEATS.get("6B_SHOCK_HEADSHOT") or C.BEATS["6B_HEAVY_WALK_PAYOFF"])
    harness = bpy.data.objects.get("P14_Stack8_ChestHarness")
    if harness is None: return []
    ll_t = bpy.data.collections.get("LL_P14_TapeOnly") or bpy.data.collections.new("LL_P14_TapeOnly")
    if ll_t not in harness.users_collection: ll_t.objects.link(harness)
    cards: list[Any] = []
    for nm, loc, tgt, sx, sy, rgb, en, df, sf in (
        ("L_P14_TapeSpecFront", (-0.28, -0.32, 1.46), (0.00, 0.79, 1.18), 1.10, 0.80, (1.00, 0.94, 0.86), 4.8, 0.82, 0.24),
        ("L_P14_TapeSpecSide", (1.22, 1.08, 1.54), (0.11, 0.96, 1.18), 1.00, 0.72, (1.00, 0.93, 0.84), 4.2, 0.55, 0.20),
    ):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new(nm, type="AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", sx, sy, rgb, en
        for k, v in (("spread", math.radians(68.0)), ("diffuse_factor", df), ("specular_factor", sf)):
            if hasattr(ld, k): setattr(ld, k, v)
        lo = bpy.data.objects.new(nm, ld); lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera, lo.visible_glossy, lo.visible_diffuse = False, True, (df > 0.0)
        if hasattr(lo, "visible_transmission"): lo.visible_transmission = False
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_t
        col.objects.link(lo); SA.keyframe_visibility(lo, [(int(b6b[0]), int(b6b[1]))], total_frames=tf); cards.append(lo)
    return cards

def post_v3_lookdev_fix(v3_look: dict[str, Any], C: Any = None) -> None:
    """Mute crown glare on V3/hero-beat rim lights & overhead pendant bulb, soften 6B accent, and strip timber shirt match."""
    import studio_animation as SA
    for lk in ("rim", "accent"):
        if (lo := v3_look.get(lk)) is not None:
            lo.visible_camera = lo.visible_glossy = False
            if hasattr(lo.data, "specular_factor"): lo.data.specular_factor = 0.0
    if (pm := bpy.data.objects.get("Env_P14_ShopPendantMain")) is not None: pm.visible_glossy = False
    if C is not None:
        b = C.BEATS; b1b, b3, b6a0, b6b0 = b["1B_CHEST_TWO_BOOKS"], b["3_EIGHT_BOOK_STACK"], int(b["6A_PROUD_REVEAL"][0]), int((b.get("6B_SHOCK_HEADSHOT") or b["6B_HEAVY_WALK_PAYOFF"])[0])
        if (acc := v3_look.get("accent")) is not None:
            for fr, en in ((1, float(acc.data.energy)), (b6b0, 4.5)): acc.data.energy = en; acc.data.keyframe_insert("energy", frame=fr)
            SA.set_fcurve_interp(acc.data, "CONSTANT")
        for nm, sf_hi, e6b in (("L_P14_HeroRim", 0.55, 22.0), ("L_P14_SkylightRimCool", 0.55, None), ("L_P14_ShopPendantWarm", 0.30, None)):
            if (lo := bpy.data.objects.get(nm)) is None or lo.type != "LIGHT" or not hasattr(lo.data, "specular_factor"): continue
            for fr, sf in ((1, sf_hi), (int(b1b[0]), 0.0), (int(b1b[1]) + 1, sf_hi), (int(b3[0]), 0.0), (int(b3[1]) + 1, sf_hi), (b6a0, 0.0)):
                lo.data.specular_factor = sf; lo.data.keyframe_insert("specular_factor", frame=fr)
            if e6b is not None: lo.data.energy = e6b; lo.data.keyframe_insert("energy", frame=b6b0)
            SA.set_fcurve_interp(lo.data, "CONSTANT", data_paths=("specular_factor", "energy"))
    if (mat := bpy.data.materials.get("Mat_P14_BallisticTimber")) and (bsdf := _find_principled(mat)):
        nt = mat.node_tree
        if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.0
        nrm = bsdf.inputs["Normal"]
        if nrm.is_linked and nrm.links[0].from_node.type == "BUMP" and nt.nodes.get("V3_ShirtBump"):
            b_nd = nrm.links[0].from_node
            if b_nd.inputs["Normal"].is_linked:
                prev_n = b_nd.inputs["Normal"].links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev_n, nrm)
            nt.nodes.remove(b_nd)
        if (mx := nt.nodes.get("V3_CreviceAOMix")) is not None and mx.inputs[6].is_linked:
            src_c = mx.inputs[6].links[0].from_socket
            if bsdf.inputs["Base Color"].is_linked and bsdf.inputs["Base Color"].links[0].from_node == mx:
                nt.links.remove(bsdf.inputs["Base Color"].links[0]); nt.links.new(src_c, bsdf.inputs["Base Color"])
            nt.nodes.remove(mx)
        for nm in ("V3_ShirtBump", "V3_CreviceAO"):
            if (old := nt.nodes.get(nm)) is not None: nt.nodes.remove(old)

def apply_v3_loft_and_props(scene: Any, col: Any, C: Any, env_root: Any, animatic: bool = False) -> dict[str, Any]:
    """Run S3-14 V3 industrial loft props, Edison string lights, Beat-2 bounce, flush straps, silver duct tape & 6B tape glint."""
    import p14_v3_qa_details as V3QA
    loft_info, strap_info = _populate_loft_shelves_and_lights(col, env_root, add_lights=(not animatic)), V3QA.conform_harness_straps_to_shirt(scene)
    if animatic: return {"loft": loft_info, "straps": strap_info, "timber": 0, "books_tape": {}}
    V3QA.add_beat2_warm_wall_bounce(col, C); _add_tape_spec_glint_cards(col, C)
    return {"loft": loft_info, "straps": strap_info, "timber": _upgrade_workbench_timber(env_root), "books_tape": _upgrade_phonebooks_and_tape(env_root)}
