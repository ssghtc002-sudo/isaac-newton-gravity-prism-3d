"""
mat_helpers.py — Shared Blender 5.3.0 Shader & Non-Destructive Node-Graph Helpers
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

from typing import Any
import bpy


def _set_bsdf(bsdf: Any, name: str | tuple[str, ...], val: Any) -> None:
    names = (name,) if isinstance(name, str) else name
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return


def _get_bsdf_input(bsdf: Any, *names: str) -> Any:
    for n in names:
        if n in bsdf.inputs:
            return bsdf.inputs[n]
    return None


def _new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _mix_rgba(
    nt: Any,
    fac_sock: Any,
    col_a: tuple[float, float, float, float],
    col_b: tuple[float, float, float, float],
    loc: tuple[float, float] = (0, 0),
    blend_type: str = "MIX",
    fac_val: float = 0.5,
) -> Any:
    """Blender 5.3.0 safe RGBA ShaderNodeMix (inputs[0]=Fac, [6]=A, [7]=B, outputs[2]=Result)."""
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = blend_type
    mix.clamp_factor = True
    mix.clamp_result = True
    mix.location = loc
    mix.inputs[0].default_value = float(fac_val)
    mix.inputs[6].default_value = col_a
    mix.inputs[7].default_value = col_b
    if fac_sock is not None:
        nt.links.new(fac_sock, mix.inputs[0])
    return mix


def _wrap_shadow_bypass(
    nt: Any,
    shader_sock: Any,
    out_node: Any,
    loc: tuple[float, float] = (460, 0),
    name: str = "Vest_ShadowBypass",
) -> Any:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` into `out_node.Surface`."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (loc[0] - 180, loc[1] + 160)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.location = (loc[0] - 180, loc[1] - 120)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.name = name
    mix.location = loc
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs[0])
    nt.links.new(shader_sock, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    for old_lk in list(out_node.inputs["Surface"].links):
        nt.links.remove(old_lk)
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])
    return mix


def _collect_mesh_descendants(root_obj: Any) -> list[Any]:
    """Walk and collect all MESH descendants under an Object, Collection, or iterable."""
    if root_obj is None:
        return []
    meshes: list[Any] = []
    seen: set[int] = set()

    def _visit(obj: Any) -> None:
        if obj is None or id(obj) in seen:
            return
        seen.add(id(obj))
        if hasattr(obj, "all_objects"):
            for child in obj.all_objects:
                _visit(child)
            return
        if isinstance(obj, (list, tuple, set)):
            for child in obj:
                _visit(child)
            return
        if getattr(obj, "type", None) == "MESH":
            meshes.append(obj)
        for child in getattr(obj, "children", ()):
            _visit(child)

    _visit(root_obj)
    return meshes


def _find_principled_nodes(nt: Any, visited: set[int] | None = None) -> list[tuple[Any, Any]]:
    """Recursively locate all Principled BSDF nodes, copying shared ShaderNodeGroups first."""
    if visited is None:
        visited = set()
    if nt is None or id(nt) in visited:
        return []
    visited.add(id(nt))
    found: list[tuple[Any, Any]] = []
    for node in list(nt.nodes):
        if node.type == "BSDF_PRINCIPLED":
            found.append((nt, node))
        elif node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
            if node.node_tree.users > 1:
                node.node_tree = node.node_tree.copy()
            found.extend(_find_principled_nodes(node.node_tree, visited))
    return found


def _clamp_scalar_socket(
    nt: Any,
    sock: Any,
    op: str,
    bound: float,
    tag: str,
    *,
    unlinked_floor: float | None = None,
) -> None:
    """
    Enforce a lower/upper bound on a scalar Principled BSDF input WITHOUT removing any 4K texture link.
      - `op="MINIMUM"` guarantees output `<= bound`
      - `op="MAXIMUM"` guarantees output `>= bound`
    """
    if sock is None:
        return
    if not sock.is_linked:
        cur = float(sock.default_value)
        val = min(cur, bound) if op == "MINIMUM" else max(cur, bound)
        if unlinked_floor is not None:
            val = max(val, unlinked_floor)
        sock.default_value = val
        return

    src_link = sock.links[0]
    if getattr(src_link.from_node, "name", "").startswith(tag):
        return
    src_sock = src_link.from_socket
    nt.links.remove(src_link)
    m_node = nt.nodes.new("ShaderNodeMath")
    m_node.name = f"{tag}_{sock.name}"
    m_node.operation = op
    m_node.use_clamp = True
    m_node.location = (sock.node.location.x - 180, sock.node.location.y - 80)
    m_node.inputs[1].default_value = float(bound)
    nt.links.new(src_sock, m_node.inputs[0])
    nt.links.new(m_node.outputs["Value"], sock)


def _insert_skin_agx_grade(nt: Any, bsdf: Any) -> None:
    """Insert AgX-safe warm skin grading (`Gamma 1.16 -> HSV(0.495, 1.16, 0.84)`) preserving 4K textures."""
    bc_in = bsdf.inputs.get("Base Color")
    if bc_in is None:
        return
    if bc_in.is_linked and getattr(bc_in.links[0].from_node, "name", "").startswith("VestPKO_Skin"):
        return

    gamma = nt.nodes.new("ShaderNodeGamma")
    gamma.name = "VestPKO_SkinGamma"
    gamma.location = (bsdf.location.x - 420, bsdf.location.y + 200)
    gamma.inputs["Gamma"].default_value = 1.16

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.name = "VestPKO_SkinHSV"
    hsv.location = (bsdf.location.x - 220, bsdf.location.y + 200)
    hsv.inputs["Hue"].default_value = 0.495
    hsv.inputs["Saturation"].default_value = 1.16
    hsv.inputs["Value"].default_value = 0.84

    if bc_in.is_linked:
        src_link = bc_in.links[0]
        src_sock = src_link.from_socket
        nt.links.remove(src_link)
        nt.links.new(src_sock, gamma.inputs["Color"])
    else:
        gamma.inputs["Color"].default_value = tuple(bc_in.default_value)

    nt.links.new(gamma.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bc_in)


def _insert_eye_iris_grade(nt: Any, bsdf: Any) -> None:
    """Insert non-destructive eye contrast grade (`Gamma 1.45 -> HSV(0.50, 0.78, 0.96)`) preserving pure white sclera & deep irises."""
    bc_in = bsdf.inputs.get("Base Color")
    if bc_in is None:
        return
    if bc_in.is_linked and getattr(bc_in.links[0].from_node, "name", "").startswith("VestPKO_EyeIrisGrade"):
        return

    gamma = nt.nodes.new("ShaderNodeGamma")
    gamma.name = "VestPKO_EyeIrisGrade_Gamma"
    gamma.location = (bsdf.location.x - 420, bsdf.location.y + 200)
    gamma.inputs["Gamma"].default_value = 1.45

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.name = "VestPKO_EyeIrisGrade_HSV"
    hsv.location = (bsdf.location.x - 220, bsdf.location.y + 200)
    hsv.inputs["Hue"].default_value = 0.50
    hsv.inputs["Saturation"].default_value = 0.78
    hsv.inputs["Value"].default_value = 0.96

    if bc_in.is_linked:
        src_link = bc_in.links[0]
        src_sock = src_link.from_socket
        nt.links.remove(src_link)
        nt.links.new(src_sock, gamma.inputs["Color"])
    else:
        gamma.inputs["Color"].default_value = tuple(bc_in.default_value)

    nt.links.new(gamma.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bc_in)


def _insert_subtle_cycles_ao(nt: Any, bsdf: Any, ao_fac: float = 0.34, ao_dist: float = 0.14) -> None:
    """Multiply subtle Cycles crevice AO into `Base Color`, keeping all 4K PBR image maps intact."""
    bc_in = bsdf.inputs.get("Base Color")
    if bc_in is None:
        return
    if bc_in.is_linked and getattr(bc_in.links[0].from_node, "name", "").startswith("VestPKO_CyclesAO"):
        return

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.name = "VestPKO_CyclesAO_Src"
    ao.samples = 8
    ao.location = (bsdf.location.x - 540, bsdf.location.y + 420)
    ao.inputs["Distance"].default_value = float(ao_dist)

    mr_ao = nt.nodes.new("ShaderNodeMapRange")
    mr_ao.name = "VestPKO_CyclesAO_Map"
    mr_ao.clamp = True
    mr_ao.location = (bsdf.location.x - 340, bsdf.location.y + 420)
    mr_ao.inputs["From Min"].default_value = 0.0
    mr_ao.inputs["From Max"].default_value = 1.0
    mr_ao.inputs["To Min"].default_value = 0.64
    mr_ao.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])

    mix = _mix_rgba(
        nt,
        fac_sock=None,
        col_a=(1.0, 1.0, 1.0, 1.0),
        col_b=(1.0, 1.0, 1.0, 1.0),
        loc=(bsdf.location.x - 140, bsdf.location.y + 340),
        blend_type="MULTIPLY",
        fac_val=ao_fac,
    )
    mix.name = "VestPKO_CyclesAO_Mult"

    if bc_in.is_linked:
        src_link = bc_in.links[0]
        src_sock = src_link.from_socket
        nt.links.remove(src_link)
        nt.links.new(src_sock, mix.inputs[6])
    else:
        mix.inputs[6].default_value = tuple(bc_in.default_value)

    nt.links.new(mr_ao.outputs["Result"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bc_in)


def _ensure_material_shadow_bypass(nt: Any) -> None:
    """Wrap the active Material Output surface with `LightPath.Is Shadow Ray -> Transparent BSDF`."""
    if nt.nodes.get("Vest_ShadowBypass") is not None:
        return
    out_node = next(
        (n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and getattr(n, "is_active_output", True)),
        None,
    ) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out_node is not None and out_node.inputs["Surface"].is_linked:
        lnk = out_node.inputs["Surface"].links[0]
        src = lnk.from_socket
        _wrap_shadow_bypass(nt, src, out_node, loc=(out_node.location.x + 180, out_node.location.y))
        out_node.location.x += 360
