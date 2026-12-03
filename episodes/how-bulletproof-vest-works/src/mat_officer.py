"""
mat_officer.py — Non-Destructive Blendkit PKO Officer 4K Material Polisher
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from mat_helpers import (  # noqa: E402
    _clamp_scalar_socket,
    _collect_mesh_descendants,
    _ensure_material_shadow_bypass,
    _find_principled_nodes,
    _get_bsdf_input,
    _insert_eye_iris_grade,
    _insert_skin_agx_grade,
    _insert_subtle_cycles_ao,
)

_EYE_SHADOW_TOKENS = ("eye", "cornea", "sclera", "iris", "lash", "eyelash", "ocular")
_LASH_TOKENS = ("lash", "eyelash")
_EYE_CATCHLIGHT_TOKENS = ("eye", "cornea", "sclera", "iris", "ocular")
_GLASS_TOKENS = ("glass", "goggle", "visor", "lens")
_SKIN_TOKENS = ("skin", "head", "face", "hand", "arm", "body", "neck", "ear", "human", "flesh")
_NON_SKIN_TOKENS = (
    "eye", "cornea", "sclera", "iris", "lash", "eyelash", "ocular",
    "tooth", "teeth", "mouth", "tongue", "gum",
    "hair", "beard", "brow", "mustache", "moustache",
    "vest", "plate", "helmet", "boot", "shoe", "glove", "cloth", "shirt", "pant",
    "trouser", "uniform", "glass", "goggle", "visor", "lens", "pouch", "belt",
    "strap", "gear", "gun", "rifle", "pistol", "holster", "badge", "patch",
    "armor", "tactical", "jacket", "sleeve", "collar", "metal", "buckle",
    "zipper", "cap", "hat", "cordura", "nylon", "kevlar", "fabric", "carrier",
    "webbing", "molle", "velcro", "police", "swat", "radio", "pack", "bag", "pad",
)
_HAIR_TEETH_TOKENS = ("hair", "beard", "brow", "mustache", "moustache", "tooth", "teeth", "mouth", "tongue", "gum")
_METAL_TOKENS = (
    "metal", "badge", "buckle", "zipper", "chrome", "steel", "brass", "iron",
    "gold", "silver", "gun", "rifle", "pistol", "emblem", "button", "clip", "ring", "pin",
)


def polish_pko_officer_materials(root_obj: Any) -> int:
    """
    Non-destructive AAA studio polish for the Blendkit PKO Officer (`b176584e-0412-4876-80b2-1143545e09b6`):
      - Walks all mesh descendants of `root_obj`
      - Keeps ALL real 4K artist albedo/normal/roughness/metallic textures 100% intact
      - Sets `visible_shadow = False` on eye/cornea/lash meshes + shadow bypass & crisp glossy catchlights
      - Tunes skin `Subsurface Weight = 0.22`, `Roughness <= 0.48`, plus AgX warm grade & subtle crevice AO
      - Keeps vest & uniform crisp matte dark (`Roughness >= 0.62`, `Sheen Weight <= 0.08`) under bright studio light

    Returns the count of unique materials polished.
    """
    meshes = _collect_mesh_descendants(root_obj)
    polished_ids: set[int] = set()

    for mesh_obj in meshes:
        obj_tag = mesh_obj.name.lower()
        slot_mats = [s.material for s in mesh_obj.material_slots if s.material is not None]
        is_eye_only_mesh = any(tok in obj_tag for tok in _EYE_SHADOW_TOKENS) or (
            bool(slot_mats)
            and all(any(tok in m.name.lower() for tok in _EYE_SHADOW_TOKENS) for m in slot_mats)
        )
        if is_eye_only_mesh:
            try:
                mesh_obj.visible_shadow = False
            except Exception:
                pass

        for slot in mesh_obj.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.node_tree is None:
                continue
            if id(mat) in polished_ids or mat.get("vest_pko_polished", False):
                continue

            polished_ids.add(id(mat))
            mat["vest_pko_polished"] = True

            nt = mat.node_tree
            mat_tag = mat.name.lower()
            tag = f"{obj_tag} {mat_tag}"
            bsdfs = _find_principled_nodes(nt)

            is_lash = any(tok in mat_tag for tok in _LASH_TOKENS) or (
                any(tok in obj_tag for tok in _LASH_TOKENS) and not any(tok in mat_tag for tok in _SKIN_TOKENS)
            )
            is_eye_catchlight = (
                not is_lash
                and (
                    any(tok in mat_tag for tok in _EYE_CATCHLIGHT_TOKENS)
                    or (
                        any(tok in obj_tag for tok in _EYE_CATCHLIGHT_TOKENS)
                        and not any(tok in mat_tag for tok in _NON_SKIN_TOKENS)
                    )
                )
            )
            is_glass = any(tok in tag for tok in _GLASS_TOKENS)
            if not is_glass:
                for _sub_nt, b in bsdfs:
                    tr_in = _get_bsdf_input(b, "Transmission Weight", "Transmission")
                    if tr_in is not None and not tr_in.is_linked and float(tr_in.default_value) > 0.35:
                        is_glass = True
                        break
                if any(n.type in ("BSDF_GLASS", "BSDF_REFRACTION") for n in nt.nodes):
                    is_glass = True

            # 1. Eyes & Cornea: shadow bypass + cornea catchlights vs deep contrast-graded inner iris/sclera
            if is_eye_catchlight:
                _ensure_material_shadow_bypass(nt)
                is_cornea = "cornea" in tag or "wet" in tag or "tear" in tag or is_glass
                for sub_nt, bsdf in bsdfs:
                    if is_cornea:
                        _clamp_scalar_socket(
                            sub_nt,
                            bsdf.inputs.get("Roughness"),
                            "MINIMUM",
                            0.03,
                            "VestPKO_EyeRoughMax",
                        )
                        coat_in = _get_bsdf_input(bsdf, "Coat Weight", "Clearcoat")
                        if coat_in is not None and not coat_in.is_linked:
                            coat_in.default_value = max(float(coat_in.default_value), 0.90)
                        coat_r = _get_bsdf_input(bsdf, "Coat Roughness", "Clearcoat Roughness")
                        if coat_r is not None and not coat_r.is_linked:
                            coat_r.default_value = min(float(coat_r.default_value), 0.02)
                        coat_ior = _get_bsdf_input(bsdf, "Coat IOR")
                        if coat_ior is not None and not coat_ior.is_linked:
                            coat_ior.default_value = 1.40
                        sp_in = _get_bsdf_input(bsdf, "Specular IOR Level", "Specular")
                        if sp_in is not None and not sp_in.is_linked:
                            sp_in.default_value = max(float(sp_in.default_value), 0.55)
                    else:
                        _insert_eye_iris_grade(sub_nt, bsdf)
                        _clamp_scalar_socket(
                            sub_nt,
                            bsdf.inputs.get("Roughness"),
                            "MAXIMUM",
                            0.15,
                            "VestPKO_EyeRoughMin",
                        )
                        _clamp_scalar_socket(
                            sub_nt,
                            bsdf.inputs.get("Roughness"),
                            "MINIMUM",
                            0.18,
                            "VestPKO_EyeRoughMax",
                        )
                        coat_in = _get_bsdf_input(bsdf, "Coat Weight", "Clearcoat")
                        if coat_in is not None and not coat_in.is_linked:
                            coat_in.default_value = 0.28
                        coat_r = _get_bsdf_input(bsdf, "Coat Roughness", "Clearcoat Roughness")
                        if coat_r is not None and not coat_r.is_linked:
                            coat_r.default_value = 0.04
                        coat_ior = _get_bsdf_input(bsdf, "Coat IOR")
                        if coat_ior is not None and not coat_ior.is_linked:
                            coat_ior.default_value = 1.40
                        sp_in = _get_bsdf_input(bsdf, "Specular IOR Level", "Specular")
                        if sp_in is not None and not sp_in.is_linked:
                            sp_in.default_value = 0.38
                continue

            # 2. Lashes / Glasses / Visors: clean shadow bypass without altering artist textures
            if is_lash or is_glass:
                _ensure_material_shadow_bypass(nt)
                continue

            # 3. Skin: preserve 4K pores + AgX warm grade + Subsurface Weight = 0.22 + Roughness <= 0.48
            is_skin = (
                (any(tok in mat_tag for tok in _SKIN_TOKENS) and not any(tok in mat_tag for tok in _NON_SKIN_TOKENS))
                or (
                    any(tok in obj_tag for tok in _SKIN_TOKENS)
                    and not any(tok in obj_tag for tok in _NON_SKIN_TOKENS)
                    and not any(tok in mat_tag for tok in _NON_SKIN_TOKENS)
                )
            )
            if is_skin:
                for sub_nt, bsdf in bsdfs:
                    if bsdf.inputs.get("Base Color") is not None:
                        _insert_skin_agx_grade(sub_nt, bsdf)
                        _insert_subtle_cycles_ao(sub_nt, bsdf, ao_fac=0.22, ao_dist=0.08)
                    if hasattr(bsdf, "subsurface_method"):
                        try:
                            bsdf.subsurface_method = "RANDOM_WALK_SKIN"
                        except Exception:
                            try:
                                bsdf.subsurface_method = "RANDOM_WALK"
                            except Exception:
                                pass
                    sss_in = _get_bsdf_input(bsdf, "Subsurface Weight", "Subsurface")
                    if sss_in is not None:
                        if not sss_in.is_linked:
                            sss_in.default_value = 0.22
                        elif not getattr(sss_in.links[0].from_node, "name", "").startswith("VestPKO_SkinSSS"):
                            src_link = sss_in.links[0]
                            src_sock = src_link.from_socket
                            sub_nt.links.remove(src_link)
                            m_sss = sub_nt.nodes.new("ShaderNodeMath")
                            m_sss.name = "VestPKO_SkinSSS_Scale"
                            m_sss.operation = "MULTIPLY"
                            m_sss.use_clamp = True
                            m_sss.location = (bsdf.location.x - 180, bsdf.location.y - 160)
                            m_sss.inputs[1].default_value = 0.22
                            sub_nt.links.new(src_sock, m_sss.inputs[0])
                            sub_nt.links.new(m_sss.outputs["Value"], sss_in)
                    sss_scale = _get_bsdf_input(bsdf, "Subsurface Scale")
                    if sss_scale is not None and not sss_scale.is_linked:
                        sss_scale.default_value = 0.008
                    sss_rad = _get_bsdf_input(bsdf, "Subsurface Radius")
                    if sss_rad is not None and not sss_rad.is_linked:
                        sss_rad.default_value = (1.0, 0.35, 0.20)
                    _clamp_scalar_socket(
                        sub_nt,
                        bsdf.inputs.get("Roughness"),
                        "MINIMUM",
                        0.48,
                        "VestPKO_SkinRoughMax",
                        unlinked_floor=0.36,
                    )
                    sp_in = _get_bsdf_input(bsdf, "Specular IOR Level", "Specular")
                    if sp_in is not None and not sp_in.is_linked:
                        sp_in.default_value = 0.42
                continue

            # 4. Hair / Beard / Teeth: keep real 4K artist maps intact, keep hair natural matte
            if any(tok in tag for tok in _HAIR_TEETH_TOKENS):
                is_hair = any(tok in tag for tok in ("hair", "beard", "brow", "mustache", "moustache"))
                if is_hair:
                    for sub_nt, bsdf in bsdfs:
                        _clamp_scalar_socket(sub_nt, bsdf.inputs.get("Roughness"), "MAXIMUM", 0.50, "VestPKO_HairRoughMin")
                        _clamp_scalar_socket(
                            sub_nt,
                            _get_bsdf_input(bsdf, "Sheen Weight", "Sheen"),
                            "MINIMUM",
                            0.10,
                            "VestPKO_HairSheenMax",
                        )
                continue

            # 5. Metallic Badges / Buckles / Hardware vs Crisp Matte Dark Vest & Uniform
            is_metal_hw = any(tok in mat_tag for tok in _METAL_TOKENS) or any(tok in obj_tag for tok in _METAL_TOKENS)
            for sub_nt, bsdf in bsdfs:
                met_in = bsdf.inputs.get("Metallic")
                is_metallic_bsdf = is_metal_hw or (
                    met_in is not None and not met_in.is_linked and float(met_in.default_value) > 0.55
                )
                if is_metallic_bsdf:
                    if bsdf.inputs.get("Base Color") is not None:
                        _insert_subtle_cycles_ao(sub_nt, bsdf, ao_fac=0.24, ao_dist=0.10)
                    continue

                # Vest, uniform, tactical fabric, pouches, straps, gloves: crisp matte dark + preserved 4K maps
                _clamp_scalar_socket(
                    sub_nt,
                    bsdf.inputs.get("Roughness"),
                    "MAXIMUM",
                    0.62,
                    "VestPKO_VestRoughMin",
                )
                _clamp_scalar_socket(
                    sub_nt,
                    _get_bsdf_input(bsdf, "Sheen Weight", "Sheen"),
                    "MINIMUM",
                    0.08,
                    "VestPKO_VestSheenMax",
                )
                coat_in = _get_bsdf_input(bsdf, "Coat Weight", "Clearcoat")
                if coat_in is not None and not coat_in.is_linked:
                    coat_in.default_value = 0.0
                sp_in = _get_bsdf_input(bsdf, "Specular IOR Level", "Specular")
                if sp_in is not None and not sp_in.is_linked:
                    sp_in.default_value = min(float(sp_in.default_value), 0.28)
                if bsdf.inputs.get("Base Color") is not None:
                    _insert_subtle_cycles_ao(sub_nt, bsdf, ao_fac=0.35, ao_dist=0.14)

    return len(polished_ids)
