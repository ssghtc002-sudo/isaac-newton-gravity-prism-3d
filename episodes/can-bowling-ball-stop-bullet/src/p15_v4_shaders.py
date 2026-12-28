"""p15_v4_shaders.py — S3-15 V4.2 Anti-Glare Scoreboard, Dark Pit Curtain, Warm-Beige Resin Shards & Bowling Shirt Shaders (<= 160L)."""
from __future__ import annotations

from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Matrix  # type: ignore[import-not-found]

import studio_animation as SA  # noqa: E402

_EP_ROOT = Path(__file__).resolve().parents[1]
SCOREBOARD_ON_F = 1305
_GLARE_LIGHT_TOKS = ("lanechase", "pindeckrim", "maskingwash", "ceiltrackfill", "wallwash", "ballkey", "macrofill", "v3_cinema", "herocoolrim", "herokey", "herowrapfill")


def _nt(name: str, reuse: bool = False) -> tuple[bpy.types.Material, Any]:
    m = (bpy.data.materials.get(name) if reuse else None) or bpy.data.materials.new(name)
    m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree


def _set(nd: Any, pairs: tuple[tuple[str | int, Any], ...]) -> None:
    for k, v in pairs:
        if isinstance(k, int): nd.inputs[k].default_value = v
        elif k in nd.inputs: nd.inputs[k].default_value = v


def _ln(nt: Any, pairs: tuple[tuple[Any, Any], ...]) -> None:
    for a, b in pairs: nt.links.new(a, b)


def build_scoreboard_materials(C: Any) -> tuple[bpy.types.Material, bpy.types.Material]:
    """Matte anti-glare (R=0.55, Spec=0.04, Coat=0) 2K SPARE scoreboard (ON >= f1305) & pre-shot dark standby screen."""
    png = next((p for p in (_EP_ROOT / "assets" / "v4_alley_scoreboard.png", Path("/opt/newton_repo/episodes/can-bowling-ball-stop-bullet/assets/v4_alley_scoreboard.png")) if p.is_file()), None)
    if png is None: raise FileNotFoundError("Missing v4_alley_scoreboard.png")
    img = bpy.data.images.load(str(png), check_existing=True); img.colorspace_settings.name = "sRGB"
    try: img.pack()
    except Exception: pass

    mat, nt = _nt("Mat_V4_AlleyScoreboard")
    out, bsdf, tc, tex = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexImage"))
    tex.image, tex.extension = img, "CLIP"
    _set(bsdf, (("Roughness", 0.55), ("Specular IOR Level", 0.04), ("Coat Weight", 0.0), ("Coat Roughness", 0.55)))
    _ln(nt, ((tc.outputs["UV"], tex.inputs["Vector"]), (tex.outputs["Color"], bsdf.inputs["Base Color"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])))
    if "Emission Color" in bsdf.inputs: nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    if "Emission Strength" in bsdf.inputs:
        em_s, f_on, f_hit, f_sp, tf = bsdf.inputs["Emission Strength"], int(SCOREBOARD_ON_F), int(C.EV["pins_hit"]), int(C.EV["spare_glow"]), int(C.TOTAL_FRAMES)
        for fr, val in ((1, 0.0), (f_on - 1, 0.0), (f_on, 3.20), (f_hit, 3.55), (f_sp, 3.85), (f_sp + 12, 3.25), (tf, 3.35)):
            em_s.default_value = val; em_s.keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(nt, "CONSTANT", frames=(1, f_on - 1))

    st, snt = _nt("Mat_V4_AlleyScoreboard_Standby")
    so, sbs, stc, sw, smr, smx = (snt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeMapRange", "ShaderNodeMix"))
    sw.wave_type, sw.bands_direction, smr.clamp, smx.data_type, smx.clamp_factor = "BANDS", "Y", True, "RGBA", True
    _set(sw, (("Scale", 14.0), ("Distortion", 0.0))); _set(smr, (("To Min", 0.0), ("To Max", 0.35)))
    _set(smx, ((6, (0.006, 0.010, 0.022, 1.0)), (7, (0.016, 0.045, 0.088, 1.0))))
    _set(sbs, (("Roughness", 0.55), ("Specular IOR Level", 0.04), ("Coat Weight", 0.0), ("Emission Strength", 0.24)))
    _ln(snt, ((stc.outputs["UV"], sw.inputs["Vector"]), (sw.outputs["Fac"], smr.inputs["Value"]), (smr.outputs["Result"], smx.inputs[0]), (smx.outputs[2], sbs.inputs["Base Color"]), (sbs.outputs["BSDF"], so.inputs["Surface"])))
    if "Emission Color" in sbs.inputs: snt.links.new(smx.outputs[2], sbs.inputs["Emission Color"])
    return mat, st


def upgrade_pit_and_curtain(col: Any) -> str:
    """Darken pit backdrop to ribbed charcoal-black & add rubber pinsetter curtain bar + hanging shock flaps for depth."""
    sc_mat, nt = _nt("Mat_P15_SweepCurtain", reuse=True)
    out, bsdf, tc, wv, ns, mf, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump"))
    wv.wave_type, wv.bands_direction, mf.data_type = "BANDS", "X", "FLOAT"
    _set(wv, (("Scale", 22.0), ("Distortion", 0.4))); _set(ns, (("Scale", 48.0), ("Detail", 6.0)))
    _set(mf, ((0, 0.35),)); _set(bmp, (("Strength", 0.22), ("Distance", 0.003)))
    _set(bsdf, (("Base Color", (0.007, 0.008, 0.011, 1.0)), ("Roughness", 0.90), ("Specular IOR Level", 0.06), ("Sheen Weight", 0.06), ("Coat Weight", 0.0)))
    _ln(nt, ((tc.outputs["Object"], wv.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]), (wv.outputs["Fac"], mf.inputs[2]), (ns.outputs["Fac"], mf.inputs[3]), (mf.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])))

    bm = bmesh.new()
    specs = (
        ((0.0, 8.70, 0.875), (1.52, 0.065, 0.115)),  # Heavy dark rubber pinsetter curtain bar
        ((0.0, 8.664, 0.850), (1.44, 0.014, 0.022)),  # Front sweep bumper lip
        ((0.0, 9.04, -0.010), (1.52, 0.82, 0.024)),   # Recessed dark rubber pit floor mat
        *(((-0.64 + i * 0.16, 9.24, 0.46), (0.145, 0.026, 0.86)) for i in range(9)),  # Hanging shock flaps
    )
    for tr, sc in specs: bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(tr) @ Matrix.Diagonal((*sc, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
    for f in list(bm.faces): f.smooth = False
    me = bpy.data.meshes.new("Mesh_V4_PinsetterCurtainBar"); me.materials.append(sc_mat)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    bar = bpy.data.objects.new("V4_Pinsetter_CurtainBar", me); col.objects.link(bar); return bar.name


def build_shard_resin_inner_mat() -> bpy.types.Material:
    """Rough matte dark mineral cast-resin interior matching f0996 X-ray (kills pale beige/pink wedges!)."""
    mat, nt = _nt("Mat_V4_ShardResinInner")
    out, bsdf, tc, ns, mc, ao, ma, mr, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeBump"))
    mc.data_type, mc.clamp_factor, ao.samples, ao.only_local = "RGBA", True, 8, True
    ma.data_type, ma.blend_type, ma.clamp_factor, mr.clamp = "RGBA", "MULTIPLY", True, True
    _set(ns, (("Scale", 72.0), ("Detail", 10.0), ("Roughness", 0.74)))
    _set(mc, ((6, (0.26, 0.24, 0.21, 1.0)), (7, (0.145, 0.132, 0.118, 1.0))))
    _set(ao, (("Distance", 0.024),)); _set(ma, ((0, 0.52),))
    _set(mr, (("From Min", 0.22), ("From Max", 0.78), ("To Min", 0.84), ("To Max", 0.94)))
    _set(bmp, (("Strength", 0.80), ("Distance", 0.0024)))
    _set(bsdf, (("Metallic", 0.0), ("Specular IOR Level", 0.16), ("Coat Weight", 0.0)))
    _ln(nt, ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mc.inputs[0]), (mc.outputs[2], ma.inputs[6]), (ao.outputs["AO"], ma.inputs[7]), (ma.outputs[2], bsdf.inputs["Base Color"]), (ns.outputs["Fac"], mr.inputs["Value"]), (mr.outputs["Result"], bsdf.inputs["Roughness"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])))
    return mat


def override_bowling_shirt(shirt: Any) -> None:
    """Solid deep charcoal-burgundy woven bowling shirt + rest-pose Z-masked collar trim (ZERO sleeve stripe bleed!)."""
    if shirt is None or shirt.type != "MESH" or not shirt.data or not len(shirt.data.materials): return
    me = shirt.data; att = me.attributes.get("v4_collar_mask") or me.attributes.new("v4_collar_mask", "FLOAT", "POINT")
    co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    tz = np.clip((co[:, 2] - 1.428) / 0.022, 0.0, 1.0); tx = np.clip((np.abs(co[:, 0]) - 0.105) / 0.027, 0.0, 1.0)
    att.data.foreach_set("value", ((tz * tz * (3.0 - 2.0 * tz)) * (1.0 - tx * tx * (3.0 - 2.0 * tx))).astype(np.float32)); me.update()

    mat = me.materials[0]; mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, mp, w1, w2, ns, mf, mf2, bmp, cm, ao, aom, at, geo, bf, msh = (
        n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeAttribute", "ShaderNodeNewGeometry", "ShaderNodeBsdfPrincipled", "ShaderNodeMixShader")
    )
    w1.wave_type = w2.wave_type = "BANDS"; w1.bands_direction, w2.bands_direction, at.attribute_name = "X", "Y", "v4_collar_mask"
    mf.data_type = mf2.data_type = "FLOAT"; cm.data_type, cm.clamp_factor, ao.samples = "RGBA", True, 8
    aom.data_type, aom.blend_type, aom.clamp_factor = "RGBA", "MULTIPLY", True
    _set(mp, (("Scale", (24.0, 24.0, 24.0)),)); _set(w1, (("Scale", 44.0),)); _set(w2, (("Scale", 42.0),)); _set(ns, (("Scale", 18.0), ("Detail", 6.0)))
    _set(mf, ((0, 0.50),)); _set(mf2, ((0, 0.28),)); _set(bmp, (("Strength", 0.28), ("Distance", 0.0014)))
    _set(ao, (("Distance", 0.12),)); _set(aom, ((0, 0.48),))
    _set(cm, ((6, (0.044, 0.011, 0.016, 1.0)), (7, (0.011, 0.012, 0.015, 1.0))))
    _set(bsdf, (("Roughness", 0.86), ("Specular IOR Level", 0.06), ("Sheen Weight", 0.38), ("Sheen Roughness", 0.68), ("Sheen Tint", (0.28, 0.12, 0.14, 1.0)), ("Coat Weight", 0.0)))
    _set(bf, (("Base Color", (0.028, 0.008, 0.012, 1.0)), ("Roughness", 0.94), ("Specular IOR Level", 0.02)))
    _ln(nt, ((tc.outputs["UV"], mp.inputs["Vector"]), (mp.outputs["Vector"], w1.inputs["Vector"]), (mp.outputs["Vector"], w2.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (w1.outputs["Fac"], mf.inputs[2]), (w2.outputs["Fac"], mf.inputs[3]), (mf.outputs[0], mf2.inputs[2]), (ns.outputs["Fac"], mf2.inputs[3]), (mf2.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (at.outputs["Fac"], cm.inputs[0]), (cm.outputs[2], aom.inputs[6]), (ao.outputs["Color"], aom.inputs[7]), (aom.outputs[2], bsdf.inputs["Base Color"]), (geo.outputs["Backfacing"], msh.inputs[0]), (bsdf.outputs["BSDF"], msh.inputs[1]), (bf.outputs["BSDF"], msh.inputs[2]), (msh.outputs["Shader"], out.inputs["Surface"])))
    if (rm := bpy.data.materials.get("Mat_P15_CollarRim_Dark")) is not None and rm.node_tree:
        if (rb := next((x for x in rm.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
            _set(rb, (("Base Color", (0.008, 0.009, 0.012, 1.0)), ("Roughness", 0.96), ("Specular IOR Level", 0.02), ("Emission Strength", 0.0)))


def disable_overhead_glare_lights() -> int:
    """Set visible_glossy=False on all overhead alley & frontal AREA lights that cast glare bars on scoreboard/ball."""
    n = 0
    for ob in bpy.data.objects:
        if ob.type == "LIGHT" and ob.data.type == "AREA" and any(t in ob.name.lower() for t in _GLARE_LIGHT_TOKS):
            ob.visible_glossy = False; n += 1
            if "pindeckrim" in ob.name.lower(): ob.data.energy = min(float(ob.data.energy), 75.0)
    return n
