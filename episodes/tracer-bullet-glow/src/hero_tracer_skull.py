"""hero_tracer_skull.py — Real Sculpted Anatomical Skull/Brain GLB Loader & Zero-Volume @zackdfilms Beat 5 Shaders (<= 230 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import studio_animation as SA
import tracer_contract as C
import tracer_mat_vfx as MV

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def finish_mesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = False, subdiv: int = 0) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(me); bm.free(); me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    if subdiv > 0:
        mod = obj.modifiers.new("SmoothSubdiv", "SUBSURF")
        mod.levels, mod.render_levels = min(1, subdiv), subdiv
    col.objects.link(obj)
    return obj


def load_glb_meshes(filename: str, parent: Any, col: Any, cast_shadow: bool = False) -> list[Any]:
    """Import compact real 3D `.glb` mesh from `episodes/tracer-bullet-glow/assets/` and attach cleanly to `parent`."""
    path = ASSETS_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"Missing required real 3D asset: {path}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    added = [o for o in bpy.data.objects if o not in before]
    meshes: list[Any] = []
    for o in added:
        if o.name not in col.objects:
            col.objects.link(o)
        for oc in list(o.users_collection):
            if oc is not col:
                oc.objects.unlink(o)
        if o.parent is None:
            o.parent = parent
        if o.type == "MESH":
            o.rotation_mode = "XYZ"
            o.visible_shadow = bool(cast_shadow)
            for p in o.data.polygons:
                p.use_smooth = True
            meshes.append(o)
    return meshes


def _assign_mats(obj: Any, mats: list[Any]) -> None:
    if not obj.data.materials:
        for m in mats:
            obj.data.materials.append(m)
        return
    for i, m in enumerate(mats):
        if i < len(obj.data.materials):
            obj.data.materials[i] = m
        else:
            obj.data.materials.append(m)
    if len(mats) == 1:
        for i in range(1, len(obj.data.materials)):
            obj.data.materials[i] = mats[0]


def build_impact_materials(impact_root: Any) -> dict[str, Any]:
    """Build matte aged-ivory cortical bone, diploe cut edge, translucent brain, smooth Fresnel tunnel & zero-volume Mach shock."""
    # 1. Matte Aged-Ivory Dry Cortical Bone (albedo 0.44,0.37,0.29 + AO sepia 0.20,0.15,0.10 + Rough 0.58 + SSS 0.11 — ZERO pink!)
    m_bone, nt, out = MV._new_mat("Mat_Tracer_XRay_SkullBone")
    n1 = MV._noise(nt, MV._obj_vec(nt, impact_root), 48.0, detail=7.0, rough=0.64).outputs["Fac"]
    n2 = MV._noise(nt, MV._obj_vec(nt, impact_root), 215.0, detail=6.0, rough=0.62).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local = 8, True
    ao.inputs["Distance"].default_value = 0.042
    surf = MV._mix(nt, "RGBA", MV._map_range(nt, n1, 0.24, 0.78, 0.0, 1.0), (0.36, 0.30, 0.23, 1.0), (0.44, 0.37, 0.29, 1.0))
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(
        MV._mix(nt, "RGBA", MV._map_range(nt, ao.outputs["AO"], 0.20, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (0.20, 0.15, 0.10, 1.0), (0.44, 0.37, 0.29, 1.0), b_sock=surf),
        bsdf.inputs["Base Color"],
    )
    bsdf.inputs["Roughness"].default_value = 0.58
    for k, v in (("Specular IOR Level", 0.18), ("Coat Weight", 0.0), ("Subsurface Weight", 0.11), ("Subsurface Scale", 0.004), ("Subsurface Radius", (0.58, 0.44, 0.30))):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.24, 0.0005
    nt.links.new(MV._mix(nt, "FLOAT", 0.42, 0.0, 1.0, a_sock=n1, b_sock=n2), bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    MV._shadow_bypass(nt, bsdf.outputs["BSDF"], out)

    # 2. Sectioned Cranial Diploe Cutaway Rim (slightly darker porous trabecular bone cross-section)
    m_dip, nt_d, out_d = MV._new_mat("Mat_Tracer_XRay_SkullDiploe")
    nd = MV._noise(nt_d, MV._obj_vec(nt_d, impact_root), 340.0, detail=8.0, rough=0.72).outputs["Fac"]
    bd = nt_d.nodes.new("ShaderNodeBsdfPrincipled")
    nt_d.links.new(MV._mix(nt_d, "RGBA", MV._map_range(nt_d, nd, 0.25, 0.78, 0.0, 1.0), (0.22, 0.17, 0.12, 1.0), (0.34, 0.28, 0.21, 1.0)), bd.inputs["Base Color"])
    bd.inputs["Roughness"].default_value = 0.76
    if "Subsurface Weight" in bd.inputs:
        bd.inputs["Subsurface Weight"].default_value = 0.04
    bpd = nt_d.nodes.new("ShaderNodeBump"); bpd.inputs["Strength"].default_value, bpd.inputs["Distance"].default_value = 0.36, 0.0007
    nt_d.links.new(nd, bpd.inputs["Height"]); nt_d.links.new(bpd.outputs["Normal"], bd.inputs["Normal"])
    MV._shadow_bypass(nt_d, bd.outputs["BSDF"], out_d)

    # 3. YouTube-Safe Translucent Anatomical Brain Contour (crisp crimson-rose gyri/sulci convolutions readable at f=855..905!)
    m_br, nt_b, out_b = MV._new_mat("Mat_Tracer_XRay_Brain")
    lwb, gb, lpb = nt_b.nodes.new("ShaderNodeLayerWeight"), nt_b.nodes.new("ShaderNodeNewGeometry"), nt_b.nodes.new("ShaderNodeLightPath")
    lwb.inputs["Blend"].default_value = 0.45
    ao_b = nt_b.nodes.new("ShaderNodeAmbientOcclusion")
    ao_b.samples, ao_b.only_local, ao_b.inputs["Distance"].default_value = 8, True, 0.018
    fres_b = MV._math(nt_b, "POWER", lwb.outputs["Facing"], v1=2.05, clamp=True)
    gyri = MV._map_range(nt_b, ao_b.outputs["AO"], 0.25, 0.90, 0.42, 1.0, "SMOOTHSTEP")
    em_b = nt_b.nodes.new("ShaderNodeEmission")
    nt_b.links.new(MV._mix(nt_b, "RGBA", MV._math(nt_b, "MULTIPLY", fres_b, gyri, clamp=True), (0.24, 0.048, 0.068, 1.0), (0.50, 0.13, 0.15, 1.0)), em_b.inputs["Color"])
    nt_b.links.new(MV._math(nt_b, "MULTIPLY", MV._map_range(nt_b, fres_b, 0.0, 1.0, 0.22, 0.92), gyri), em_b.inputs["Strength"])
    tr_b, mx_b = nt_b.nodes.new("ShaderNodeBsdfTransparent"), nt_b.nodes.new("ShaderNodeMixShader")
    tr_b.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    op_b = MV._math(nt_b, "MULTIPLY", MV._map_range(nt_b, fres_b, 0.0, 1.0, 0.12, 0.42), MV._map_range(nt_b, gb.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.22), clamp=True)
    op_b_cam = MV._math(nt_b, "MULTIPLY", op_b, lpb.outputs["Is Camera Ray"], clamp=True)
    for a, b in ((op_b_cam, mx_b.inputs["Fac"]), (tr_b.outputs["BSDF"], mx_b.inputs[1]), (em_b.outputs["Emission"], mx_b.inputs[2])):
        nt_b.links.new(a, b)
    MV._shadow_bypass(nt_b, mx_b.outputs["Shader"], out_b)

    # 4. Smooth Organic Crimson Hydrodynamic Shock Tunnel (2-stage organic 3D Noise — crisp & transparent so brain stays sharp!)
    m_tun, nt_t, out_t = MV._new_mat("Mat_Tracer_Shock_Tunnel")
    vt = MV._obj_vec(nt_t, impact_root, (0.9, 3.2, 3.2))
    turb = MV._domain_warped_noise(nt_t, vt, 14.0, 0.014, 34.0, detail=6.0, rough=0.58, dist=0.95)
    lwt, gt = nt_t.nodes.new("ShaderNodeLayerWeight"), nt_t.nodes.new("ShaderNodeNewGeometry")
    lwt.inputs["Blend"].default_value = 0.48
    fres_t = MV._math(nt_t, "POWER", lwt.outputs["Facing"], v1=2.80, clamp=True)
    em_t = nt_t.nodes.new("ShaderNodeEmission")
    nt_t.links.new(MV._mix(nt_t, "RGBA", MV._map_range(nt_t, turb, 0.24, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.94, 0.04, 0.010, 1.0), (1.0, 0.28, 0.022, 1.0)), em_t.inputs["Color"])
    nt_t.links.new(MV._math(nt_t, "MULTIPLY", MV._map_range(nt_t, fres_t, 0.0, 1.0, 0.30, 2.75), MV._map_range(nt_t, turb, 0.18, 0.84, 0.72, 1.25)), em_t.inputs["Strength"])
    tr_t, mx_t = nt_t.nodes.new("ShaderNodeBsdfTransparent"), nt_t.nodes.new("ShaderNodeMixShader")
    tr_t.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    op_t = MV._math(nt_t, "MULTIPLY", MV._map_range(nt_t, fres_t, 0.0, 1.0, 0.03, 0.34), MV._map_range(nt_t, gt.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.16), clamp=True)
    for a, b in ((op_t, mx_t.inputs["Fac"]), (tr_t.outputs["BSDF"], mx_t.inputs[1]), (em_t.outputs["Emission"], mx_t.inputs[2])):
        nt_t.links.new(a, b)
    MV._shadow_bypass(nt_t, mx_t.outputs["Shader"], out_t)

    # 5. Razor-Thin Feathered Zero-Diffuse Supersonic Shock Ring / Mach Cone (pow(1-|N.V|, 3.5) * longitudinal_fade, max alpha <= 0.26!)
    m_ring, nt_r, out_r = MV._new_mat("Mat_Tracer_Impact_ShockRing")
    nr = MV._domain_warped_noise(nt_r, MV._obj_vec(nt_r, impact_root, (2.4, 2.4, 2.4)), 14.0, 0.012, 32.0, detail=5.0, rough=0.58, dist=0.85)
    lwr = nt_r.nodes.new("ShaderNodeLayerWeight"); lwr.inputs["Blend"].default_value = 0.50
    fres_r = MV._math(nt_r, "POWER", lwr.outputs["Facing"], v1=3.5, clamp=True)  # Facing = 1-|N.V| -> 0 center, razor-thin rim!
    tc_uv = nt_r.nodes.new("ShaderNodeTexCoord")
    sep_uv = nt_r.nodes.new("ShaderNodeSeparateXYZ")
    nt_r.links.new(tc_uv.outputs["UV"], sep_uv.inputs["Vector"])
    u_inv = MV._math(nt_r, "SUBTRACT", v0=1.0, s1=sep_uv.outputs["X"], clamp=True)
    u_arch = MV._math(nt_r, "MULTIPLY", MV._math(nt_r, "MULTIPLY", sep_uv.outputs["X"], u_inv), v1=4.0, clamp=True)
    long_fade = MV._math(nt_r, "POWER", u_arch, v1=1.55, clamp=True)
    em_r = nt_r.nodes.new("ShaderNodeEmission")
    nt_r.links.new(MV._mix(nt_r, "RGBA", MV._map_range(nt_r, nr, 0.22, 0.80, 0.0, 1.0), (1.0, 0.16, 0.02, 1.0), (1.0, 0.54, 0.08, 1.0)), em_r.inputs["Color"])
    nt_r.links.new(MV._math(nt_r, "MULTIPLY", MV._math(nt_r, "MULTIPLY", fres_r, long_fade), MV._map_range(nt_r, nr, 0.2, 0.8, 3.2, 7.6)), em_r.inputs["Strength"])
    tr_r, mx_r = nt_r.nodes.new("ShaderNodeBsdfTransparent"), nt_r.nodes.new("ShaderNodeMixShader")
    tr_r.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    alpha_r = MV._math(nt_r, "MULTIPLY", MV._math(nt_r, "MULTIPLY", fres_r, long_fade), MV._map_range(nt_r, nr, 0.22, 0.82, 0.14, 0.26), clamp=True)
    nt_r.links.new(alpha_r, mx_r.inputs["Fac"])
    nt_r.links.new(tr_r.outputs["BSDF"], mx_r.inputs[1]); nt_r.links.new(em_r.outputs["Emission"], mx_r.inputs[2])
    MV._shadow_bypass(nt_r, mx_r.outputs["Shader"], out_r)

    # 6. Molten Golden-White & Crimson Ballistic Sparks (AgX-calibrated — ZERO pink!)
    m_spk, nt_s, out_s = MV._new_mat("Mat_Tracer_Impact_Sparks")
    em_s = nt_s.nodes.new("ShaderNodeEmission")
    ns_s = MV._noise(nt_s, MV._obj_vec(nt_s, impact_root), 36.0, detail=4.0).outputs["Fac"]
    nt_s.links.new(MV._mix(nt_s, "RGBA", MV._map_range(nt_s, ns_s, 0.22, 0.78, 0.0, 1.0), (1.0, 0.16, 0.008, 1.0), (1.0, 0.72, 0.14, 1.0)), em_s.inputs["Color"])
    em_s.inputs["Strength"].default_value = 34.0
    MV._shadow_bypass(nt_s, em_s.outputs["Emission"], out_s)

    # 7. Matte Rough Dark Charcoal-OD Kevlar Helmet Shard + Subtle Warm Ember ONLY on ultra-thin sheared bevel rims
    m_sh, nt_sh, out_sh = MV._new_mat("Mat_Tracer_HelmetShard_Outer")
    bsh = nt_sh.nodes.new("ShaderNodeBsdfPrincipled")
    bsh.inputs["Base Color"].default_value, bsh.inputs["Roughness"].default_value = (0.016, 0.018, 0.016, 1.0), 0.72
    for k, v in (("Specular IOR Level", 0.18), ("Specular Tint", (0.20, 0.22, 0.20, 1.0)), ("Sheen Weight", 0.0)):
        if k in bsh.inputs:
            bsh.inputs[k].default_value = v
    nt_sh.links.new(bsh.outputs["BSDF"], out_sh.inputs["Surface"])

    m_she, nt_se, out_se = MV._new_mat("Mat_Tracer_HelmetShard_Edge")
    bse = nt_se.nodes.new("ShaderNodeBsdfPrincipled")
    bse.inputs["Base Color"].default_value, bse.inputs["Roughness"].default_value = (0.024, 0.018, 0.015, 1.0), 0.68
    bse.inputs["Emission Color"].default_value, bse.inputs["Emission Strength"].default_value = (1.0, 0.28, 0.018, 1.0), 1.6
    nt_se.links.new(bse.outputs["BSDF"], out_se.inputs["Surface"])

    return {
        "skull_bone": m_bone, "skull_diploe": m_dip, "brain_translucent": m_br,
        "shock_tunnel": m_tun, "shock_ring": m_ring, "impact_spark": m_spk,
        "helmet_shard": m_sh, "helmet_shard_edge": m_she,
    }


def build_skull_cutaway(col: Any, imats: dict[str, Any], skull_root: Any) -> dict[str, Any]:
    """Load real sculpted anatomical skull + C1-C6 cervical spine (`skull_real.glb`) & translucent brain (`brain_real.glb`)."""
    skull_meshes = load_glb_meshes("skull_real.glb", skull_root, col, cast_shadow=False)
    brain_meshes = load_glb_meshes("brain_real.glb", skull_root, col, cast_shadow=False)
    cranium = next((o for o in skull_meshes if "cranium" in o.name.lower()), max(skull_meshes, key=lambda o: len(o.data.polygons)))
    spine = next((o for o in skull_meshes if o is not cranium), None)
    brain = brain_meshes[0]

    # Assign matte dry aged-ivory cortical bone (slot 0) + diploe cut-edge bone (slot 1) on cranium cutaway!
    if len(cranium.data.materials) >= 2:
        cranium.data.materials[0] = imats["skull_bone"]
        cranium.data.materials[1] = imats["skull_diploe"]
    else:
        _assign_mats(cranium, [imats["skull_bone"], imats["skull_diploe"]])
    if spine is not None:
        _assign_mats(spine, [imats["skull_bone"]])
    _assign_mats(brain, [imats["brain_translucent"]])

    all_objs = [*skull_meshes, *brain_meshes]
    for obj in all_objs:
        SA.keyframe_visibility(obj, [(830, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"cranium": cranium, "spine": spine, "brain": brain, "all": all_objs}
