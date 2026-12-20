"""gastank_mat_ballistic.py — Incandescent Ballistic Sparks, Pointed Mach Shock-Wave & Slipstream Wake Shaders (<= 175 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import gastank_contract as C  # noqa: E402


def _new_empty_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return mat, nt, out


def _obj_coord(nt: Any, root_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root_obj is not None:
        tc.object = root_obj
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _shadow_bypass(nt: Any, out: Any, surface_sock: Any) -> Any:
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(surface_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mx


def build_kinetic_spark_mat() -> Any:
    """Incandescent molten-amber / white-hot ballistic spark streaks (Emission 22, pure Emission+Transparent)."""
    mat, nt, out = _new_empty_mat("Mat_GT_Kinetic_Spark")
    vec = _obj_coord(nt, None, (1.0, 1.0, 1.0))
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(vec, ln.inputs[0])
    rad_t = nt.nodes.new("ShaderNodeMapRange")
    rad_t.interpolation_type, rad_t.clamp = "SMOOTHSTEP", True
    rad_t.inputs["From Min"].default_value, rad_t.inputs["From Max"].default_value = 0.008, 0.115
    nt.links.new(ln.outputs["Value"], rad_t.inputs["Value"])

    col = nt.nodes.new("ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (1.0, 0.90, 0.45, 1.0)  # White-hot ballistic core
    col.inputs[7].default_value = (1.0, 0.55, 0.06, 1.0)  # Molten-amber outer spark tips
    nt.links.new(rad_t.outputs["Result"], col.inputs[0])

    tip_op = nt.nodes.new("ShaderNodeMapRange")
    tip_op.interpolation_type, tip_op.clamp = "SMOOTHSTEP", True
    tip_op.inputs["From Min"].default_value, tip_op.inputs["From Max"].default_value = 0.095, 0.165
    tip_op.inputs["To Min"].default_value, tip_op.inputs["To Max"].default_value = 0.98, 0.22
    nt.links.new(ln.outputs["Value"], tip_op.inputs["Value"])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 22.0
    nt.links.new(col.outputs[2], em.inputs["Color"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tip_op.outputs["Result"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _shadow_bypass(nt, out, mx.outputs["Shader"])
    return mat


def build_mach_rim_and_wake_mats(wake_root: Any) -> tuple[Any, Any]:
    """Ultra-thin pointed feathered Mach shock-wave (alpha <= 0.09, ZERO milky fill!) + delicate slipstream wake."""
    m_mach, nt, out = _new_empty_mat("Mat_GT_Mach_Rim")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
    ab, inv, pw = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    ab.operation, inv.operation, inv.use_clamp = "ABSOLUTE", "SUBTRACT", True
    inv.inputs[0].default_value, pw.operation, pw.use_clamp, pw.inputs[1].default_value = 1.0, "POWER", True, 5.4
    nt.links.new(dot.outputs["Value"], ab.inputs[0])
    nt.links.new(ab.outputs["Value"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], pw.inputs[0])

    vec = _obj_coord(nt, wake_root, (1.0, 1.0, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    # Fade smoothly at exact apex (zero blunt hot spot) AND rear tail into open sky!
    tip_f = nt.nodes.new("ShaderNodeMapRange")
    tip_f.interpolation_type, tip_f.clamp = "SMOOTHSTEP", True
    tip_f.inputs["From Min"].default_value, tip_f.inputs["From Max"].default_value = -0.008, 0.0004
    tip_f.inputs["To Min"].default_value, tip_f.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(sep.outputs["X"], tip_f.inputs["Value"])

    ax_fade = nt.nodes.new("ShaderNodeMapRange")
    ax_fade.interpolation_type, ax_fade.clamp = "SMOOTHSTEP", True
    ax_fade.inputs["From Min"].default_value, ax_fade.inputs["From Max"].default_value = -0.130, -0.008
    ax_fade.inputs["To Min"].default_value, ax_fade.inputs["To Max"].default_value = 0.0, 0.090
    nt.links.new(sep.outputs["X"], ax_fade.inputs["Value"])

    nv = _obj_coord(nt, wake_root, (16.0, 26.0, 26.0))
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 2.8, 4.0
    nt.links.new(nv, ns.inputs["Vector"])
    n_mr = nt.nodes.new("ShaderNodeMapRange")
    n_mr.clamp = True
    n_mr.inputs["From Min"].default_value, n_mr.inputs["From Max"].default_value = 0.25, 0.85
    n_mr.inputs["To Min"].default_value, n_mr.inputs["To Max"].default_value = 0.55, 1.0
    nt.links.new(ns.outputs["Fac"], n_mr.inputs["Value"])

    m1, m2, m3 = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    m1.operation = m2.operation = m3.operation = "MULTIPLY"
    m3.use_clamp = True
    nt.links.new(pw.outputs["Value"], m1.inputs[0])
    nt.links.new(ax_fade.outputs["Result"], m1.inputs[1])
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(tip_f.outputs["Result"], m2.inputs[1])
    nt.links.new(m2.outputs["Value"], m3.inputs[0])
    nt.links.new(n_mr.outputs["Result"], m3.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.95, 0.97, 1.0, 1.0), 1.35
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m3.outputs["Value"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _shadow_bypass(nt, out, mx.outputs["Shader"])

    # Delicate wispy slipstream motion wake behind bullet base (Shot 1A)
    m_wake, ntw, outw = _new_empty_mat("Mat_GT_Muzzle_Wake")
    gw = ntw.nodes.new("ShaderNodeNewGeometry")
    dw = ntw.nodes.new("ShaderNodeVectorMath")
    dw.operation = "DOT_PRODUCT"
    ntw.links.new(gw.outputs["Normal"], dw.inputs[0])
    ntw.links.new(gw.outputs["Incoming"], dw.inputs[1])
    abw, pww = ntw.nodes.new("ShaderNodeMath"), ntw.nodes.new("ShaderNodeMath")
    abw.operation, pww.operation, pww.use_clamp, pww.inputs[1].default_value = "ABSOLUTE", "POWER", True, 2.8
    ntw.links.new(dw.outputs["Value"], abw.inputs[0])
    ntw.links.new(abw.outputs["Value"], pww.inputs[0])

    vw = _obj_coord(ntw, wake_root, (8.0, 42.0, 42.0))
    nw = ntw.nodes.new("ShaderNodeTexNoise")
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value, nw.inputs["Distortion"].default_value = 3.2, 5.0, 0.9
    ntw.links.new(vw, nw.inputs["Vector"])
    sepw = ntw.nodes.new("ShaderNodeSeparateXYZ")
    ntw.links.new(_obj_coord(ntw, wake_root, (1.0, 1.0, 1.0)), sepw.inputs["Vector"])
    xfw = ntw.nodes.new("ShaderNodeMapRange")
    xfw.interpolation_type, xfw.clamp = "SMOOTHSTEP", True
    xfw.inputs["From Min"].default_value, xfw.inputs["From Max"].default_value = -0.18, -C.BULLET_LEN - 0.002
    xfw.inputs["To Min"].default_value, xfw.inputs["To Max"].default_value = 0.0, 0.085
    ntw.links.new(sepw.outputs["X"], xfw.inputs["Value"])

    mw1, mw2 = ntw.nodes.new("ShaderNodeMath"), ntw.nodes.new("ShaderNodeMath")
    mw1.operation, mw2.operation, mw2.use_clamp = "MULTIPLY", "MULTIPLY", True
    ntw.links.new(pww.outputs["Value"], mw1.inputs[0])
    ntw.links.new(nw.outputs["Fac"], mw1.inputs[1])
    ntw.links.new(mw1.outputs["Value"], mw2.inputs[0])
    ntw.links.new(xfw.outputs["Result"], mw2.inputs[1])

    emw = ntw.nodes.new("ShaderNodeEmission")
    emw.inputs["Color"].default_value, emw.inputs["Strength"].default_value = (1.0, 0.84, 0.56, 1.0), 1.15
    trw, mxw = ntw.nodes.new("ShaderNodeBsdfTransparent"), ntw.nodes.new("ShaderNodeMixShader")
    ntw.links.new(mw2.outputs["Value"], mxw.inputs["Fac"])
    ntw.links.new(trw.outputs["BSDF"], mxw.inputs[1])
    ntw.links.new(emw.outputs["Emission"], mxw.inputs[2])
    _shadow_bypass(ntw, outw, mxw.outputs["Shader"])
    return m_mach, m_wake
