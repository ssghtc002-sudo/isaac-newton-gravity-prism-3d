"""
hg_gunmetal.py — Non-destructive gunmetal contrast enrichment & sky-glare roughness floor
for 4K Blendkit P320 / Glock meshes in `how-bulletproof-vest-works`.
"""
from __future__ import annotations

from typing import Any

import bpy
import numpy as np

try:
    import numpy as np  # type: ignore[import-not-found]
except ImportError:
    np = None


def _node_tree_is_emissive(nt: Any, visited: set[int] | None = None) -> bool:
    """Return True if `nt` actively emits light (e.g. glowing tritium iron sights / optic reticle)."""
    if nt is None:
        return False
    if visited is None:
        visited = set()
    ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
    if ptr in visited:
        return False
    visited.add(ptr)
    for node in getattr(nt, "nodes", []):
        if node.type == "EMISSION":
            s_in = node.inputs.get("Strength")
            c_in = node.inputs.get("Color")
            s_on = s_in is not None and (s_in.is_linked or float(s_in.default_value) > 0.02)
            c_on = c_in is not None and (
                c_in.is_linked
                or max(float(c_in.default_value[0]), float(c_in.default_value[1]), float(c_in.default_value[2])) > 0.02
            )
            if s_on and c_on:
                return True
        elif node.type == "BSDF_PRINCIPLED":
            es_in = node.inputs.get("Emission Strength")
            ec_in = node.inputs.get("Emission Color") or node.inputs.get("Emission")
            s_on = es_in is not None and (es_in.is_linked or float(es_in.default_value) > 0.02)
            c_on = ec_in is not None and (
                ec_in.is_linked
                or max(float(ec_in.default_value[0]), float(ec_in.default_value[1]), float(ec_in.default_value[2])) > 0.02
            )
            if s_on and c_on:
                return True
        elif node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
            if _node_tree_is_emissive(node.node_tree, visited):
                return True
    return False


def _is_linked_base_color_bright(bc_in: Any, bsdf_node: Any) -> bool:
    """Detect overly bright linked 4K albedo maps or procedural silver/grey metal graphs."""
    queue: list[Any] = [lk.from_node for lk in bc_in.links]
    seen_nodes: set[int] = set()
    tex_imgs: list[Any] = []
    has_bright_stop = False

    while queue and len(seen_nodes) < 28:
        cur = queue.pop(0)
        if cur is None:
            continue
        nid = cur.as_pointer() if hasattr(cur, "as_pointer") else id(cur)
        if nid in seen_nodes:
            continue
        seen_nodes.add(nid)
        if cur.type == "TEX_IMAGE" and getattr(cur, "image", None) is not None:
            tex_imgs.append(cur.image)
        elif cur.type == "VALTORGB" and getattr(cur, "color_ramp", None) is not None:
            for elem in cur.color_ramp.elements:
                if max(float(elem.color[0]), float(elem.color[1]), float(elem.color[2])) > 0.35:
                    has_bright_stop = True
        else:
            for inp in getattr(cur, "inputs", []):
                if not inp.is_linked and inp.type == "RGBA":
                    dv = inp.default_value
                    if max(float(dv[0]), float(dv[1]), float(dv[2])) > 0.35:
                        has_bright_stop = True
        for inp in getattr(cur, "inputs", []):
            for lk in inp.links:
                queue.append(lk.from_node)

    if tex_imgs:
        checked_any = False
        for img in tex_imgs:
            w, h = int(img.size[0]), int(img.size[1])
            ch = int(getattr(img, "channels", 4) or 4)
            if np is not None and 0 < w * h <= 4096 * 4096 and ch >= 3:
                try:
                    buf = np.empty(w * h * ch, dtype=np.float32)
                    img.pixels.foreach_get(buf)
                    rgb = buf.reshape((-1, ch))
                    sub = rgb[:: max(1, len(rgb) // 2048), :3]
                    mx_c = sub.max(axis=1)
                    act = mx_c[mx_c > 0.015]
                    mean_act = float(act.mean()) if len(act) > 0 else float(mx_c.mean())
                    checked_any = True
                    if mean_act > 0.18:
                        return True
                except Exception:  # noqa: BLE001
                    pass
        if checked_any:
            return False

    if has_bright_stop:
        return True
    met_in = bsdf_node.inputs.get("Metallic")
    if met_in is not None and (met_in.is_linked or float(met_in.default_value) > 0.35):
        return True
    return False


def _enrich_gunmetal_contrast(meshes: list[bpy.types.Object]) -> None:
    """
    Prevent sky-dome specular glare washout on tactical P320 dark nitride slide & matte charcoal frame:
      - Leaves emissive materials (glowing tritium sights / optic dots) 100% untouched.
      - Clamps `Roughness >= 0.34` (`MAXIMUM` math node when linked, floor when unlinked).
      - Multiplies unlinked light-grey (`> 0.35`) or overly bright linked `Base Color` by
        `(0.38, 0.40, 0.44, 1.0)` with idempotent `"VestGunmetal_Contrast"` node tag.
    """
    unique_mats: list[bpy.types.Material] = []
    seen_mat_ptrs: set[int] = set()
    for m in meshes:
        if m is None or m.type != "MESH" or not m.data:
            continue
        cand_mats = list(m.data.materials) + [s.material for s in getattr(m, "material_slots", [])]
        for mat in cand_mats:
            if mat is None or not getattr(mat, "use_nodes", False) or mat.node_tree is None:
                continue
            mp = mat.as_pointer() if hasattr(mat, "as_pointer") else id(mat)
            if mp not in seen_mat_ptrs:
                seen_mat_ptrs.add(mp)
                unique_mats.append(mat)

    adjusted_count = 0
    visited_trees: set[int] = set()

    def _polish_tree(nt: Any) -> bool:
        t_ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
        if t_ptr in visited_trees:
            return False
        visited_trees.add(t_ptr)
        changed = False

        for node in list(nt.nodes):
            if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                if _polish_tree(node.node_tree):
                    changed = True
            elif node.type == "BSDF_GLOSSY":
                r_g = node.inputs.get("Roughness")
                if r_g is not None and not r_g.is_linked and float(r_g.default_value) < 0.34:
                    r_g.default_value = 0.34
                    changed = True
            elif node.type == "BSDF_PRINCIPLED":
                # 1. Clamp Roughness floor >= 0.34 to stop sky-dome mirror washout
                r_in = node.inputs.get("Roughness")
                if r_in is not None:
                    if r_in.is_linked:
                        if not getattr(r_in.links[0].from_node, "name", "").startswith("VestGunmetal_RoughFloor"):
                            src_sock = r_in.links[0].from_socket
                            nt.links.remove(r_in.links[0])
                            rmax = nt.nodes.new("ShaderNodeMath")
                            rmax.name = f"VestGunmetal_RoughFloor_{node.name}"
                            rmax.operation = "MAXIMUM"
                            rmax.location = (node.location.x - 220, node.location.y - 140)
                            rmax.inputs[1].default_value = 0.34
                            nt.links.new(src_sock, rmax.inputs[0])
                            nt.links.new(rmax.outputs[0], r_in)
                            changed = True
                    elif float(r_in.default_value) < 0.34:
                        r_in.default_value = 0.34
                        changed = True

                cw_in = node.inputs.get("Coat Weight")
                cr_in = node.inputs.get("Coat Roughness")
                if cw_in is not None and cr_in is not None and (cw_in.is_linked or float(cw_in.default_value) > 0.05):
                    if not cr_in.is_linked and float(cr_in.default_value) < 0.32:
                        cr_in.default_value = 0.32
                        changed = True

                # 2. Darken unlinked light-grey (> 0.35) or overly bright Base Color -> dark gunmetal
                bc_in = node.inputs.get("Base Color")
                if bc_in is not None:
                    already_tagged = bc_in.is_linked and getattr(
                        bc_in.links[0].from_node, "name", ""
                    ).startswith("VestGunmetal_Contrast")
                    if not already_tagged:
                        if not bc_in.is_linked:
                            dv = bc_in.default_value
                            should_darken = max(float(dv[0]), float(dv[1]), float(dv[2])) > 0.35
                        else:
                            should_darken = _is_linked_base_color_bright(bc_in, node)

                        if should_darken:
                            mix = nt.nodes.new("ShaderNodeMix")
                            mix.name = f"VestGunmetal_Contrast_{node.name}"
                            mix.data_type = "RGBA"
                            mix.blend_type = "MULTIPLY"
                            mix.location = (node.location.x - 220, node.location.y + 80)
                            rgba_in = [s for s in mix.inputs[2:] if s.type == "RGBA"]
                            rgba_out = [s for s in mix.outputs if s.type == "RGBA"]
                            mix.inputs[0].default_value = 1.0
                            rgba_in[1].default_value = (0.38, 0.40, 0.44, 1.0)
                            if bc_in.is_linked:
                                src_link = bc_in.links[0]
                                src_sock = src_link.from_socket
                                nt.links.remove(src_link)
                                nt.links.new(src_sock, rgba_in[0])
                            else:
                                rgba_in[0].default_value = tuple(bc_in.default_value)
                            nt.links.new(rgba_out[0], bc_in)
                            changed = True
        return changed

    for mat in unique_mats:
        if _node_tree_is_emissive(mat.node_tree):
            continue
        if _polish_tree(mat.node_tree):
            adjusted_count += 1

    if adjusted_count > 0:
        print(
            f"[Hero Handgun] Enriched gunmetal contrast & roughness>=0.34 on "
            f"{adjusted_count}/{len(unique_mats)} non-emissive material(s)"
        )
