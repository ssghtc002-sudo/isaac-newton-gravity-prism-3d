"""hero_revolver_target_vfx.py — Forehead AgX Molten Bonk Sparks, Fresnel Shock Ring, Shimmer & Thud Dust (<= 175 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hero_revolver_target_lookdev as TL
import revolver_contract as C
import studio_animation as SA


def _build_fresnel_ring_mat(name: str, rgba: tuple[float, float, float, float], strength: float, blend: float, pwr: float = 2.6) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, em, tr, lp, lw, pw, mx1, mx2 = (
        nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeBsdfTransparent",
                                  "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMath",
                                  "ShaderNodeMixShader", "ShaderNodeMixShader")
    )
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, strength
    lw.inputs["Blend"].default_value = blend
    pw.operation, pw.use_clamp, pw.inputs[1].default_value = "POWER", True, pwr
    for a, b in (
        (lw.outputs["Facing"], pw.inputs[0]), (pw.outputs["Value"], mx1.inputs["Fac"]),
        (tr.outputs["BSDF"], mx1.inputs[1]), (em.outputs["Emission"], mx1.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]),
        (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    return mat


def _build_bullet_shimmer(col: Any, local_root: Any) -> Any:
    """Subtle translucent Fresnel aerodynamic shimmer strictly on Beat-5 incoming flight (f=876..896)."""
    m_sh = _build_fresnel_ring_mat("Mat_Beat5_BulletShimmer", (1.0, 0.84, 0.52, 1.0), 1.9, 0.28, pwr=2.2)
    bm, n_t, n_u, rings = bmesh.new(), 24, 12, []
    for iu in range(n_u):
        u = iu / float(n_u - 1)
        x = C.lerp(0.0115, -0.0260, u)
        rad = 0.0022 + 0.0115 * (u ** 0.72)
        rings.append([bm.verts.new((x, rad * math.cos(2.0 * math.pi * k / n_t), rad * math.sin(2.0 * math.pi * k / n_t))) for k in range(n_t)])
    for iu in range(n_u - 1):
        for k in range(n_t):
            bm.faces.new((rings[iu][k], rings[iu][(k + 1) % n_t], rings[iu + 1][(k + 1) % n_t], rings[iu + 1][k])).smooth = True
    sh = TL.finish_mesh("VFX_Bullet_Beat5_Shimmer", bm, m_sh, col, parent=local_root, shadow=False)
    for f in range(876, C.HEAD_IMPACT_FRAME + 1, 2):
        pos, _ = C.bullet_pos_rot_at(float(f))
        sh.location, sh.rotation_euler = pos, (0.35 * (f - 876), 0.0, 0.0)
        sh.keyframe_insert("location", frame=f)
        sh.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(sh, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(sh, [(876, C.HEAD_IMPACT_FRAME)], total_frames=C.TOTAL_FRAMES)
    return sh


def _build_ragdoll_dust_puff(col: Any, local_root: Any) -> Any:
    """Translucent warm desert-ochre sandy wisps on f=940 ground thud (alpha <= 0.28, feathered edge, ZERO white blobs!)."""
    mat = bpy.data.materials.new("Mat_Beat5_RagdollDust")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf, tr, lp, lw, tc, ns, mr, inv_f, pw, mul_a, mx_a, mx_sh = (
        nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent",
                                  "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeTexCoord",
                                  "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath",
                                  "ShaderNodeMath", "ShaderNodeMixShader", "ShaderNodeMixShader")
    )
    TL.set_bsdf(bsdf, (("Base Color", (0.42, 0.28, 0.14, 1.0)), ("Roughness", 0.98), ("Specular IOR Level", 0.02)))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 9.5, 8.0, 0.72
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.42, 0.78, 0.0, 0.26
    lw.inputs["Blend"].default_value = 0.55
    inv_f.operation, inv_f.use_clamp, inv_f.inputs[0].default_value = "SUBTRACT", True, 1.0
    pw.operation, pw.use_clamp, pw.inputs[1].default_value = "POWER", True, 2.6
    mul_a.operation, mul_a.use_clamp = "MULTIPLY", True
    for a, b in (
        (tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr.inputs["Value"]),
        (lw.outputs["Facing"], inv_f.inputs[1]), (inv_f.outputs["Value"], pw.inputs[0]),
        (mr.outputs["Result"], mul_a.inputs[0]), (pw.outputs["Value"], mul_a.inputs[1]),
        (mul_a.outputs["Value"], mx_a.inputs["Fac"]), (tr.outputs["BSDF"], mx_a.inputs[1]), (bsdf.outputs["BSDF"], mx_a.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_a.outputs["Shader"], mx_sh.inputs[1]), (tr.outputs["BSDF"], mx_sh.inputs[2]),
        (mx_sh.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    bm, rng = bmesh.new(), random.Random(94029)
    for idx in range(12):
        th = 2.0 * math.pi * idx / 12.0 + rng.uniform(-0.22, 0.22)
        rad = rng.uniform(0.18, 0.62)
        px, py, pz = math.cos(th) * rad * 1.35, math.sin(th) * rad * 0.75, rng.uniform(0.015, 0.055)
        rx, ry, rz = rng.uniform(0.16, 0.30), rng.uniform(0.09, 0.18), rng.uniform(0.022, 0.048)
        rot_z = Matrix.Rotation(th + rng.uniform(-0.4, 0.4), 4, "Z")
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0, matrix=Matrix.Translation((px, py, pz)) @ rot_z @ Matrix.Diagonal((rx, ry, rz, 1.0)))
    for v in bm.verts:
        w = 0.018 * math.sin(v.co.x * 11.0 + v.co.y * 9.0) + 0.012 * math.cos(v.co.y * 14.0 - v.co.z * 16.0)
        v.co += Vector((w, -0.7 * w, abs(w) * 0.4))
    puff = TL.finish_mesh("VFX_Ragdoll_DustPuff", bm, mat, col, parent=local_root, shadow=False)
    for f, sc, dz in ((940, 0.32, 0.0), (945, 0.85, 0.015), (952, 1.18, 0.035), (960, 1.36, 0.055)):
        puff.location, puff.scale = (1.72, 0.05, -1.715 + dz), (sc, sc, sc * 0.68)
        puff.keyframe_insert("location", frame=f)
        puff.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(puff, interp="LINEAR", data_paths=("location", "scale"))
    SA.keyframe_visibility(puff, [(940, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return puff


def _rot_from_fwd(fwd: Vector) -> tuple[float, float, float]:
    """Align local +X normal with world `fwd` vector."""
    fn = fwd.normalized() if fwd.length > 1e-6 else Vector((-1.0, 0.0, 0.0))
    return tuple(Vector((1.0, 0.0, 0.0)).rotation_difference(fn).to_euler("XYZ"))


def build_bonk_vfx_meshes(
    col: Any, local_root: Any, forehead_track: dict[int, Vector], forehead_axes: dict[int, tuple[Vector, Vector]] | None = None,
) -> dict[str, Any]:
    """World-space razor-thin golden-amber bonk sparks (ZERO rotation keyframes, ZERO ShockRing) + fast-fade core flash (hidden by f=902)."""
    tf = C.TOTAL_FRAMES
    hit0 = forehead_track.get(C.HEAD_IMPACT_FRAME, Vector((C.TARGET_FOREHEAD_X, C.TARGET_FOREHEAD_Y, C.TARGET_FOREHEAD_Z)))
    fwd0 = forehead_axes.get(C.HEAD_IMPACT_FRAME, (Vector((-0.86, -0.50, 0.06)), Vector((0.0, 0.0, 1.0))))[0] if forehead_axes else Vector((-0.86, -0.50, 0.06))
    rot0 = _rot_from_fwd(fwd0)

    # 1. Molten Amber-Gold Core Flash: peaks ONLY f=896..899, fades cleanly by f=901 & hidden at f=902 (skin & brows 100% crisp!)
    m_core = _build_fresnel_ring_mat("Mat_Bonk_CoreFlash", (1.0, 0.42, 0.012, 1.0), 18.0, 0.58, pwr=1.4)
    bm_c = bmesh.new()
    bmesh.ops.create_icosphere(bm_c, subdivisions=3, radius=0.0085)
    for v in bm_c.verts:
        d = 1.0 + 0.22 * math.sin(v.co.x * 260.0 + v.co.y * 220.0) * math.cos(v.co.z * 280.0)
        v.co *= d
    core = TL.finish_mesh("VFX_Bonk_CoreFlash", bm_c, m_core, col, parent=local_root, shadow=False)
    core.location, core.rotation_euler = tuple(hit0), rot0
    for f, sc in ((896, 1.00), (898, 0.92), (899, 0.62), (900, 0.28), (901, 0.08)):
        core.scale = (sc * 0.65, sc, sc)
        core.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(core, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(core, [(896, 901)], total_frames=tf)

    # 2. World-Space Decoupled Razor-Thin Golden-Amber Needles (ZERO rotation keyframes! Radial-only scale stretches lengthwise along velocity!)
    m_sp = bpy.data.materials.new("Mat_Bonk_Sparks")
    m_sp.use_nodes = True
    nt = m_sp.node_tree
    nt.nodes.clear()
    out, em, tr, lp, tc, ns, mr, val_f, mul_e, mx_sh = (
        nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeBsdfTransparent",
                                  "ShaderNodeLightPath", "ShaderNodeTexCoord", "ShaderNodeTexNoise",
                                  "ShaderNodeMapRange", "ShaderNodeValue", "ShaderNodeMath", "ShaderNodeMixShader")
    )
    em.inputs["Color"].default_value = (1.0, 0.42, 0.012, 1.0)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 34.0, 4.0
    mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 28.0, 38.0
    mul_e.operation = "MULTIPLY"
    for f, fv in ((896, 1.0), (902, 1.0), (906, 0.85), (911, 0.20), (914, 0.0)):
        val_f.outputs[0].default_value = fv
        val_f.outputs[0].keyframe_insert("default_value", frame=f)
    for a, b in (
        (tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr.inputs["Value"]),
        (mr.outputs["Result"], mul_e.inputs[0]), (val_f.outputs[0], mul_e.inputs[1]),
        (mul_e.outputs["Value"], em.inputs["Strength"]),
        (lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (em.outputs["Emission"], mx_sh.inputs[1]),
        (tr.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)

    rng, bm_sp, z_ax = random.Random(89634), bmesh.new(), Vector((0.0, 0.0, 1.0))
    for i in range(34):
        th = (2.0 * math.pi * i / 34.0) + rng.uniform(-0.12, 0.12)
        d = Vector((rng.uniform(0.18, 0.86), math.cos(th), math.sin(th))).normalized()
        sl = rng.uniform(0.016, 0.042)
        r0 = rng.uniform(0.030, 0.140)
        sr = rng.uniform(0.0004, 0.0007)
        bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=1.0, matrix=Matrix.Translation(d * r0) @ z_ax.rotation_difference(d).to_matrix().to_4x4() @ Matrix.Diagonal((sr, sr, sl * 0.5, 1.0)))
    sparks = TL.finish_mesh("VFX_Bonk_Sparks", bm_sp, m_sp, col, parent=local_root, shadow=False)
    sparks.location, sparks.rotation_euler = tuple(hit0), rot0
    for f in range(896, 915, 2):
        u = C.clamp((f - 896.0) / 18.0, 0.0, 1.0)
        sc = 0.14 + 1.86 * (u ** 0.70)  # Exact sc=1.00 at f=902 -> r0=0.03..0.14m, sr=0.0004..0.0007m, purely radial velocity!
        sparks.scale = (sc, sc, sc)
        sparks.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(sparks, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(sparks, [(896, 914)], total_frames=tf)

    return {
        "core_flash": core, "sparks": sparks, "shock_ring": None,
        "bullet_shimmer": _build_bullet_shimmer(col, local_root),
        "dust_puff": _build_ragdoll_dust_puff(col, local_root),
    }
