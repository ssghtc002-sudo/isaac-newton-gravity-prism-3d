"""studio_cinema_lookdev.py — V5 Hollywood Photoreal Look-Dev, Env Weathering, Anti-Clay Hero & Kelvin Rim Engine (Blender 5.3.0)."""
from __future__ import annotations

import math
from typing import Any

import bpy
from mathutils import Vector
import studio_compositor as SCOMP

_PRESETS: dict[str, dict[str, Any]] = {
    "study_noir": dict(lift=(0.958, 0.976, 1.010, 1.0), gain=(1.012, 1.004, 0.988, 1.0), glare_thr=1.45, glare_str=0.24, glare_sz=0.56, vig=0.20, rim_rgb=(0.38, 0.68, 1.00), rim_k=6500.0, rim_e=44.0, rim_spec=0.0, acc_rgb=(1.00, 0.66, 0.32), acc_k=2700.0, acc_e=18.0, acc_spec=0.06, look="AgX - Punchy"),
    "industrial_workshop": dict(lift=(0.956, 0.974, 1.010, 1.0), gain=(1.010, 1.002, 0.986, 1.0), glare_thr=1.45, glare_str=0.24, glare_sz=0.54, vig=0.19, rim_rgb=(0.38, 0.68, 1.00), rim_k=6200.0, rim_e=48.0, rim_spec=0.0, acc_rgb=(1.00, 0.64, 0.30), acc_k=2800.0, acc_e=20.0, acc_spec=0.06, look="AgX - Punchy"),
    "twilight_bedroom": dict(lift=(0.954, 0.972, 1.012, 1.0), gain=(1.008, 1.000, 0.986, 1.0), glare_thr=1.45, glare_str=0.22, glare_sz=0.55, vig=0.18, rim_rgb=(0.34, 0.62, 1.00), rim_k=6800.0, rim_e=36.0, rim_spec=0.0, acc_rgb=(1.00, 0.62, 0.28), acc_k=2600.0, acc_e=14.0, acc_spec=0.05, look="AgX - Punchy"),
    "golden_outdoor": dict(lift=(0.968, 0.982, 1.006, 1.0), gain=(1.018, 1.006, 0.984, 1.0), glare_thr=1.48, glare_str=0.22, glare_sz=0.54, vig=0.15, rim_rgb=(1.00, 0.74, 0.42), rim_k=3600.0, rim_e=46.0, rim_spec=0.0, acc_rgb=(0.48, 0.76, 1.00), acc_k=6800.0, acc_e=16.0, acc_spec=0.05, look="AgX - Medium High Contrast"),
    "gold_vault": dict(lift=(0.952, 0.970, 1.014, 1.0), gain=(1.016, 1.006, 0.982, 1.0), glare_thr=1.40, glare_str=0.26, glare_sz=0.58, vig=0.22, rim_rgb=(0.34, 0.66, 1.00), rim_k=6600.0, rim_e=62.0, rim_spec=0.0, acc_rgb=(1.00, 0.76, 0.32), acc_k=3000.0, acc_e=26.0, acc_spec=0.10, look="AgX - Punchy"),
    "neon_alley": dict(lift=(0.954, 0.970, 1.014, 1.0), gain=(1.014, 1.002, 0.990, 1.0), glare_thr=1.40, glare_str=0.28, glare_sz=0.58, vig=0.20, rim_rgb=(0.28, 0.78, 1.00), rim_k=7000.0, rim_e=58.0, rim_spec=0.0, acc_rgb=(1.00, 0.42, 0.68), acc_k=3200.0, acc_e=24.0, acc_spec=0.08, look="AgX - Punchy"),
    "vegas_poker": dict(lift=(0.956, 0.976, 1.008, 1.0), gain=(1.016, 1.006, 0.984, 1.0), glare_thr=1.42, glare_str=0.25, glare_sz=0.56, vig=0.20, rim_rgb=(0.34, 0.70, 1.00), rim_k=6200.0, rim_e=46.0, rim_spec=0.0, acc_rgb=(1.00, 0.72, 0.34), acc_k=2400.0, acc_e=20.0, acc_spec=0.08, look="AgX - Punchy"),
}

_ARCH_TOKENS = ("env_", "wall", "floor", "ceiling", "plaster", "drywall", "concrete", "brick", "stucco", "wainscot", "patio", "slab", "pillar", "column", "molding", "baseboard", "trim", "corridor", "room")
_ARCH_SKIP = ("glass", "mirror", "chrome", "steel", "brass", "gold", "neon", "bulb", "lamp", "screen", "monitor", "score", "art_", "print_", "water", "liquid", "vfx", "dust", "shaft")


def _find_principled(mat: Any) -> Any | None:
    if not mat or not mat.use_nodes or not mat.node_tree:
        return None
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _mr(nt: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR", name: str = "") -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange")
    if name:
        nd.name = name
    nd.interpolation_type, nd.clamp = interp, True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = f0, f1
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = t0, t1
    return nd


def _splice_ao_base(nt: Any, bsdf: Any, dist: float = 0.16, strength: float = 0.32, arch_weather: bool = False) -> None:
    """Multiply crevice AO into Base Color; if arch_weather=True, add AO(0.28m,s=8)*TexNoise grime + Z=0..0.32m floor scuff."""
    if nt.nodes.get("V3_CreviceAO"):
        return
    bc = bsdf.inputs["Base Color"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.name, ao.samples, ao.only_local = "V3_CreviceAO", 8, False
    ao.inputs["Distance"].default_value = float(0.28 if arch_weather else dist)
    if arch_weather:
        geo, ns, sep = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeSeparateXYZ")
        ns.name, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = "V5_ArchGrimeNoise", 9.0, 5.0, 0.62
        nt.links.new(geo.outputs["Position"], ns.inputs["Vector"])
        nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
        n_mr, z_mr = _mr(nt, 0.22, 0.78, 0.72, 1.0), _mr(nt, 0.0, 0.32, 0.80, 1.0, "SMOOTHERSTEP", "V5_FloorScuffZ")
        nt.links.new(ns.outputs["Fac"], n_mr.inputs["Value"])
        nt.links.new(sep.outputs["Z"], z_mr.inputs["Value"])
        ao_gr, comb = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        ao_gr.operation = comb.operation = "MULTIPLY"
        ao_gr.use_clamp = comb.use_clamp = True
        nt.links.new(ao.outputs["AO"], ao_gr.inputs[0]); nt.links.new(n_mr.outputs["Result"], ao_gr.inputs[1])
        nt.links.new(ao_gr.outputs["Value"], comb.inputs[0]); nt.links.new(z_mr.outputs["Result"], comb.inputs[1])
        ao_sock = comb.outputs["Value"]
        r_in = bsdf.inputs["Roughness"]
        if not r_in.is_linked:
            base_r = float(r_in.default_value)
            inv = nt.nodes.new("ShaderNodeMath")
            inv.operation, inv.use_clamp, inv.inputs[0].default_value = "SUBTRACT", True, 1.0
            nt.links.new(comb.outputs["Value"], inv.inputs[1])
            rm = _mr(nt, 0.0, 0.45, base_r, min(0.96, base_r + 0.08))
            nt.links.new(inv.outputs["Value"], rm.inputs["Value"]); nt.links.new(rm.outputs["Result"], r_in)
    else:
        ao_sock = ao.outputs["Color"]

    mix = nt.nodes.new("ShaderNodeMix")
    mix.name, mix.data_type, mix.blend_type = "V3_CreviceAOMix", "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = float(0.42 if arch_weather else strength)
    if bc.is_linked:
        src = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src, mix.inputs[6])
    else:
        mix.inputs[6].default_value = tuple(bc.default_value)
    nt.links.new(ao_sock, mix.inputs[7]); nt.links.new(mix.outputs[2], bc)


def _splice_micro_bump(nt: Any, bsdf: Any, tag: str, scale_a: float, scale_b: float, strength: float, dist: float, wave: bool = False) -> None:
    """Append local-space procedural micro-texture bump onto Principled Normal (preserves existing normals)."""
    if nt.nodes.get(tag):
        return
    tc, n1, n2 = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexWave" if wave else "ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    n1.name = tag
    if wave:
        n1.wave_type, n1.bands_direction = "BANDS", "DIAGONAL"
        n1.inputs["Scale"].default_value, n1.inputs["Distortion"].default_value, n1.inputs["Detail"].default_value = float(scale_a), 2.4, 4.0
    else:
        n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = float(scale_a), 6.0, 0.62
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = float(scale_b), 5.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    m, bmp = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    m.data_type, m.inputs[0].default_value = "FLOAT", 0.45
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(n1.outputs["Fac"], m.inputs[2]); nt.links.new(n2.outputs["Fac"], m.inputs[3]); nt.links.new(m.outputs[0], bmp.inputs["Height"])
    nrm = bsdf.inputs["Normal"]
    if nrm.is_linked:
        prev = nrm.links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], nrm)


def _is_matte_arch(on: str, mn: str, bsdf: Any) -> bool:
    if any(k in on or k in mn for k in _ARCH_SKIP) or not (on.startswith("env_") or any(k in on or k in mn for k in _ARCH_TOKENS)):
        return False
    for sock_name, lim in (("Metallic", 0.45), ("Transmission Weight", 0.15), ("Emission Strength", 0.25)):
        s = bsdf.inputs.get(sock_name)
        if s and not s.is_linked and float(s.default_value) > lim:
            return False
    return True


def upgrade_hero_materials() -> dict[str, int]:
    """Upgrade hero skin/wardrobe AND matte architectural Env_* walls/floors (AO grime, Z-scuff, Oren-Nayar)."""
    counts = {"skin": 0, "shirt": 0, "pants": 0, "shoes": 0, "env": 0}
    seen: set[str] = set()
    for obj in bpy.data.objects:
        if obj.type != "MESH" or not obj.data or not obj.data.materials:
            continue
        on = obj.name.lower()
        for mat in obj.data.materials:
            if not mat or mat.name in seen:
                continue
            mn = mat.name.lower()
            if any(k in on or k in mn for k in ("hair", "scalp")) and mat.use_nodes and mat.node_tree:
                seen.add(mat.name)
                for hn in mat.node_tree.nodes:
                    if hn.type == "BSDF_HAIR_PRINCIPLED":
                        for k, cap in (("Reflection", 0.38), ("R", 0.38), ("Transmission", 0.14), ("TT", 0.14), ("Secondary Reflection", 0.28), ("TRT", 0.28), ("Coat", 0.0), ("IOR", 1.28)):
                            if k in hn.inputs and not hn.inputs[k].is_linked:
                                hn.inputs[k].default_value = min(float(hn.inputs[k].default_value), cap)
                continue
            bsdf = _find_principled(mat)
            if bsdf is None or any(k in on or k in mn for k in ("eye", "cornea", "iris", "pupil", "lash", "brow", "teeth", "tongue", "hair")):
                continue
            nt = mat.node_tree
            if any(k in on or k in mn for k in ("pant", "jean", "trouser", "denim")):
                seen.add(mat.name); _splice_micro_bump(nt, bsdf, "V3_TwillBump", 145.0, 52.0, 0.24, 0.0022, wave=True); _splice_ao_base(nt, bsdf, 0.20, 0.38)
                if not bsdf.inputs["Roughness"].is_linked: bsdf.inputs["Roughness"].default_value = max(0.84, float(bsdf.inputs["Roughness"].default_value))
                if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = max(0.36, float(bsdf.inputs["Sheen Weight"].default_value))
                if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = min(0.20, float(bsdf.inputs["Specular IOR Level"].default_value))
                counts["pants"] += 1
            elif any(k in on or k in mn for k in ("shoe", "footwear", "sneaker", "loafer", "boots")):
                seen.add(mat.name); _splice_micro_bump(nt, bsdf, "V3_LeatherBump", 240.0, 48.0, 0.20, 0.0018); _splice_ao_base(nt, bsdf, 0.14, 0.40)
                if not bsdf.inputs["Roughness"].is_linked: bsdf.inputs["Roughness"].default_value = 0.44
                if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.12
                counts["shoes"] += 1
            elif any(k in on or k in mn for k in ("shirt", "jacket", "hoodie", "polo", "sweater", "workshirt", "tshirt")):
                seen.add(mat.name); _splice_micro_bump(nt, bsdf, "V3_ShirtBump", 220.0, 72.0, 0.15, 0.0014, wave=True); _splice_ao_base(nt, bsdf, 0.14, 0.32)
                if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = max(0.38, float(bsdf.inputs["Sheen Weight"].default_value))
                counts["shirt"] += 1
            elif any(k in on or k in mn for k in ("hero_body", "human", "mpfb", "skin", "goyal_body")):
                seen.add(mat.name); _splice_micro_bump(nt, bsdf, "V3_SkinPoreBump", 380.0, 110.0, 0.048, 0.00045); _splice_ao_base(nt, bsdf, 0.06, 0.16)
                if not bsdf.inputs["Roughness"].is_linked:
                    tc, ns, mr = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), _mr(nt, 0.0, 1.0, 0.35, 0.48)
                    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 18.0, 4.0
                    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
                counts["skin"] += 1
            elif _is_matte_arch(on, mn, bsdf):
                seen.add(mat.name); _splice_ao_base(nt, bsdf, dist=0.28, strength=0.42, arch_weather=True)
                if "Diffuse Roughness" in bsdf.inputs and not bsdf.inputs["Diffuse Roughness"].is_linked:
                    target_dr = 0.84 if any(k in on or k in mn for k in ("concrete", "brick", "stucco", "plaster")) else 0.78
                    bsdf.inputs["Diffuse Roughness"].default_value = max(target_dr, min(0.85, float(bsdf.inputs["Diffuse Roughness"].default_value)))
                counts["env"] += 1
    return counts


def upgrade_rewind_rings() -> int:
    """Convert flat/opaque RewindRing shaders into luminous feathered cyan Fresnel cinema energy rings."""
    n = 0
    for mat in bpy.data.materials:
        mn = mat.name.lower()
        if "rewind" not in mn or not any(k in mn for k in ("ring", "chevron", "vfx", "arc", "halo")):
            continue
        mat.use_nodes = True; nt = mat.node_tree
        if nt.nodes.get("V3_RewindFresnel"): continue
        nt.nodes.clear()
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.name, lw.inputs["Blend"].default_value = "V3_RewindFresnel", 0.36
        pw, sc = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        pw.operation, pw.inputs[1].default_value, sc.operation, sc.inputs[1].default_value = "POWER", 2.0, "MULTIPLY", 0.42
        nt.links.new(lw.outputs["Facing"], pw.inputs[0]); nt.links.new(pw.outputs["Value"], sc.inputs[0])
        lp, em, tr = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
        em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.04, 0.80, 1.00, 1.0), 4.2
        m1, m2, out = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(sc.outputs["Value"], m1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(em.outputs["Emission"], m1.inputs[2])
        nt.links.new(lp.outputs["Is Shadow Ray"], m2.inputs["Fac"]); nt.links.new(m1.outputs["Shader"], m2.inputs[1]); nt.links.new(tr.outputs["BSDF"], m2.inputs[2])
        nt.links.new(m2.outputs["Shader"], out.inputs["Surface"]); n += 1
    return n


def _aim_area(
    name: str, pos: tuple[float, float, float], tgt: tuple[float, float, float],
    rgb: tuple[float, float, float], energy: float, sx: float, sy: float,
    spec_fac: float = 0.0, spread_deg: float = 44.0, kelvin: float | None = None,
) -> Any:
    if (old := bpy.data.objects.get(name)) is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", float(sx), float(sy), float(energy)
    if kelvin is not None and hasattr(ld, "use_temperature"):
        ld.use_temperature, ld.temperature, ld.color = True, float(kelvin), (1.0, 1.0, 1.0)
    else:
        ld.color = rgb
    if hasattr(ld, "spread"): ld.spread = math.radians(float(spread_deg))
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(pos)
    obj.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    obj.visible_camera, obj.visible_glossy, obj.visible_transmission = False, (spec_fac > 0.05), False
    if hasattr(obj, "visible_volume_scatter"): obj.visible_volume_scatter = False
    return obj


def add_bokeh_practicals(points: list[tuple[float, float, float, float, tuple[float, float, float], float]], prefix: str = "V3_Bokeh") -> list[Any]:
    """Place glowing bulbs ONLY for physically mounted string lights (never bare floating mid-air dots!)."""
    if "bulb" not in prefix.lower():
        return []
    created: list[Any] = []
    for idx, (x, y, z, rad, rgb, energy) in enumerate(points):
        name = f"{prefix}_{idx:02d}"
        if bpy.data.objects.get(name): continue
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=float(rad), location=(x, y, z))
        ob = bpy.context.active_object; ob.name, ob.visible_shadow = name, False
        mat = bpy.data.materials.new(f"Mat_{name}"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (*rgb, 1.0), float(energy)
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"]); ob.data.materials.append(mat); created.append(ob)
    return created


def add_cinema_string_lights(name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], count: int = 9, sag: float = 0.22, rgb: tuple[float, float, float] = (1.0, 0.64, 0.24), energy: float = 28.0) -> list[Any]:
    """Add catenary Edison cafe string lights (wire + glowing warm bulbs + native 2600K point falloff)."""
    v0, v1, objs = Vector(p0), Vector(p1), []
    crv = bpy.data.curves.new(f"{name}_Wire", "CURVE")
    crv.dimensions, crv.bevel_depth, crv.bevel_resolution = "3D", 0.004, 2
    sp, steps = crv.splines.new("POLY"), max(12, count * 2); sp.points.add(steps)
    for i in range(steps + 1):
        t = i / steps; pt = v0.lerp(v1, t); pt.z -= sag * 4.0 * t * (1.0 - t)
        sp.points[i].co = (pt.x, pt.y, pt.z, 1.0)
    w_ob = bpy.data.objects.new(f"{name}_Wire", crv); bpy.context.scene.collection.objects.link(w_ob)
    w_mat = bpy.data.materials.new(f"Mat_{name}_Wire"); w_mat.use_nodes = True
    if (bsdf := _find_principled(w_mat)) is not None:
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.015, 0.015, 0.018, 1.0), 0.55
    w_ob.data.materials.append(w_mat); objs.append(w_ob)
    b_pts = [((pt := v0.lerp(v1, (k + 0.5) / count)).x, pt.y, pt.z - sag * 4.0 * ((k + 0.5) / count) * (1.0 - (k + 0.5) / count) - 0.032, 0.022, rgb, energy) for k in range(count)]
    objs.extend(add_bokeh_practicals(b_pts, prefix=f"{name}_Bulb"))
    mid = v0.lerp(v1, 0.5); mid.z -= sag + 0.12
    ld = bpy.data.lights.new(f"{name}_Glow", "POINT")
    if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature, ld.color = True, 2600.0, (1.0, 1.0, 1.0)
    else: ld.color = rgb
    ld.energy, ld.shadow_soft_size = 24.0, 0.45
    if hasattr(ld, "specular_factor"): ld.specular_factor = 0.18
    lob = bpy.data.objects.new(f"{name}_Glow", ld); bpy.context.scene.collection.objects.link(lob); lob.location = mid; objs.append(lob)
    return objs


def add_cinema_accent_bar(name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], radius: float = 0.012, rgb: tuple[float, float, float] = (0.18, 0.68, 1.0), energy: float = 16.0) -> Any:
    """Add architectural LED bias-light tube behind desks/shelves/vaults for edge separation & AgX bloom."""
    v0, v1 = Vector(p0), Vector(p1)
    crv = bpy.data.curves.new(name, "CURVE"); crv.dimensions, crv.bevel_depth, crv.bevel_resolution = "3D", float(radius), 3
    sp = crv.splines.new("POLY"); sp.points.add(1)
    sp.points[0].co, sp.points[1].co = (v0.x, v0.y, v0.z, 1.0), (v1.x, v1.y, v1.z, 1.0)
    ob = bpy.data.objects.new(name, crv); bpy.context.scene.collection.objects.link(ob); ob.visible_shadow = False
    mat = bpy.data.materials.new(f"Mat_{name}"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (*rgb, 1.0), float(energy)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"]); ob.data.materials.append(mat)
    return ob


def apply_v3_cinema_lookdev(
    scene: Any, preset: str = "study_noir", hero_pos: tuple[float, float, float] = (0.0, 0.0, 1.10),
    rim_offset: tuple[float, float, float] = (1.35, 1.25, 0.95), acc_offset: tuple[float, float, float] = (-1.45, 0.55, 0.65),
    rim_scale: float = 1.0, acc_scale: float = 1.0, exposure_delta: float = 0.0,
    bokeh_points: list[tuple[float, float, float, float, tuple[float, float, float], float]] | None = None,
) -> dict[str, Any]:
    """Master V5-upgraded Hollywood look-dev pass: Env weathering, anti-clay hero, 44-deg Kelvin rims & V5-safe compositor."""
    cfg = _PRESETS.get(preset, _PRESETS["study_noir"])
    c = scene.cycles
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 8, 4, 5, 8
    c.transparent_max_bounces = max(28, int(getattr(c, "transparent_max_bounces", 28)))
    if hasattr(c, "denoising_input_passes"): c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(c, "denoising_quality"): c.denoising_quality = "HIGH"
    if abs(exposure_delta) > 1e-4: scene.view_settings.exposure = float(scene.view_settings.exposure) + float(exposure_delta)
    if not scene.get("_v5_comp_locked"):
        SCOMP.setup_agx_compositor(
            scene=scene, mode="cinema", look=str(cfg.get("look", "AgX - Punchy")),
            glare_threshold=float(cfg["glare_thr"]), glare_size=float(cfg["glare_sz"]), glare_strength=float(cfg["glare_str"]),
            dispersion=0.0, vignette_factor=float(cfg["vig"]), shadow_lift_rgba=cfg["lift"], highlight_gain_rgba=cfg["gain"],
        )
    hero_counts, rw_count, hp = upgrade_hero_materials(), upgrade_rewind_rings(), Vector(hero_pos)
    rim_l = _aim_area("V3_CinemaCoolRim", tuple(hp + Vector(rim_offset)), hero_pos, cfg["rim_rgb"], float(cfg["rim_e"]) * float(rim_scale), 0.75, 1.25, spec_fac=float(cfg["rim_spec"]), spread_deg=44.0, kelvin=float(cfg["rim_k"])) if rim_scale > 0.0 else None
    acc_l = _aim_area("V3_CinemaWarmAccent", tuple(hp + Vector(acc_offset)), hero_pos, cfg["acc_rgb"], float(cfg["acc_e"]) * float(acc_scale), 0.85, 0.95, spec_fac=float(cfg["acc_spec"]), spread_deg=44.0, kelvin=float(cfg["acc_k"])) if acc_scale > 0.0 else None
    b_objs = add_bokeh_practicals(bokeh_points) if bokeh_points else []
    return {"preset": preset, "hero_upgraded": hero_counts, "rewind_upgraded": rw_count, "rim": rim_l, "accent": acc_l, "bokeh": len(b_objs)}
