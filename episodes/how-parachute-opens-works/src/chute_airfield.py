"""chute_airfield.py — Photoreal Dropzone Airfield, Poured Concrete Apron, True-Scale Cessna GA, FAA Runway & Woodland Groves (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import chute_mat_env as ME
import chute_mat_vfx as MV

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def build_airfield_materials(
    m_asph: dict[str, Path], m_met: dict[str, Path], env_r: Any, remap_roughness_fn: Any,
) -> dict[str, bpy.types.Material]:
    """Sunlit weathered asphalt, rubber touchdown skids, orthogonal poured concrete apron, steel hangars & woodland foliage."""
    m_rw, nt_r, bsdf_r, _ = ME._new_pbr_base("Mat_Env_AirfieldRunway", m_asph, scale=0.45, box=False, norm_str=0.88, coord_obj=env_r)
    v_rw = MV.obj_vec(nt_r, env_r, (0.025, 0.025, 0.025))
    col_r = ME._tint_desat_base(nt_r, bsdf_r, (0.056, 0.058, 0.062, 1.0), 0.65, 1.28)
    grime = MV.noise(nt_r, v_rw, 1.8, detail=7.0, rough=0.72).outputs["Fac"]
    patch = MV.noise(nt_r, v_rw, 0.55, detail=5.0, rough=0.65).outputs["Fac"]
    c_mix = MV.mix_n(nt_r, "RGBA", MV.map_range(nt_r, grime, 0.22, 0.78, 0.0, 0.48, "SMOOTHSTEP"), None, (0.088, 0.086, 0.082, 1.0), a_sock=col_r)
    nt_r.links.new(MV.mix_n(nt_r, "RGBA", MV.map_range(nt_r, patch, 0.30, 0.72, 0.0, 0.36, "SMOOTHSTEP"), None, (0.036, 0.038, 0.042, 1.0), a_sock=c_mix), bsdf_r.inputs["Base Color"])
    remap_roughness_fn(nt_r, bsdf_r, (0.76, 0.94), v_rw)
    MV.set_bsdf(bsdf_r, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Coat Weight",), 0.0)))

    m_mk, nt_m, bsdf_m, _ = MV.new_mat("Mat_Env_RunwayMarkings", principled=True)
    chip = MV.noise(nt_m, MV.obj_vec(nt_m, env_r, (0.12, 0.12, 0.12)), 2.2, detail=6.0, rough=0.70).outputs["Fac"]
    nt_m.links.new(MV.mix_n(nt_m, "RGBA", MV.map_range(nt_m, chip, 0.28, 0.76, 0.0, 1.0, "SMOOTHSTEP"), (0.44, 0.44, 0.42, 1.0), (0.74, 0.73, 0.69, 1.0)), bsdf_m.inputs["Base Color"])
    MV.set_bsdf(bsdf_m, ((("Roughness",), 0.88), (("Specular IOR Level", "Specular"), 0.08)))

    m_ty, nt_ty, bsdf_ty, _ = MV.new_mat("Mat_Env_TaxiYellow", principled=True)
    ty_n = MV.noise(nt_ty, MV.obj_vec(nt_ty, env_r, (0.14, 0.14, 0.14)), 2.5, detail=5.5, rough=0.68).outputs["Fac"]
    nt_ty.links.new(MV.mix_n(nt_ty, "RGBA", ty_n, (0.44, 0.30, 0.04, 1.0), (0.68, 0.48, 0.07, 1.0)), bsdf_ty.inputs["Base Color"])
    MV.set_bsdf(bsdf_ty, ((("Roughness",), 0.86), (("Specular IOR Level", "Specular"), 0.08)))

    # Feathered multi-streak dark rubber touchdown tire skids (organic soft blend onto weathered asphalt)
    m_sk, nt_sk, bsdf_sk, out_sk = MV.new_mat("Mat_Env_TireSkids", principled=True)
    tc_sk, sep_sk = nt_sk.nodes.new("ShaderNodeTexCoord"), nt_sk.nodes.new("ShaderNodeSeparateXYZ")
    nt_sk.links.new(tc_sk.outputs["UV"], sep_sk.inputs["Vector"])
    sk_w = nt_sk.nodes.new("ShaderNodeTexWave")
    sk_w.wave_type, sk_w.bands_direction, sk_w.wave_profile = "BANDS", "X", "SIN"
    sk_w.inputs["Scale"].default_value, sk_w.inputs["Distortion"].default_value = 7.5, 0.55
    nt_sk.links.new(tc_sk.outputs["UV"], sk_w.inputs["Vector"])
    u_env = MV.math_n(nt_sk, "MULTIPLY", MV.map_range(nt_sk, sep_sk.outputs["X"], 0.0, 0.24, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt_sk, sep_sk.outputs["X"], 0.76, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    v_env = MV.math_n(nt_sk, "MULTIPLY", MV.map_range(nt_sk, sep_sk.outputs["Y"], 0.0, 0.22, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt_sk, sep_sk.outputs["Y"], 0.65, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    sk_a = MV.math_n(nt_sk, "MULTIPLY", MV.math_n(nt_sk, "MULTIPLY", u_env, v_env, clamp=True), MV.map_range(nt_sk, sk_w.outputs["Fac"], 0.22, 0.88, 0.32, 0.88, "SMOOTHSTEP"), clamp=True)
    MV.set_bsdf(bsdf_sk, ((("Base Color",), (0.006, 0.007, 0.009, 1.0)), (("Roughness",), 0.94), (("Specular IOR Level", "Specular"), 0.04)))
    MV.mix_transparent(nt_sk, sk_a, bsdf_sk.outputs["BSDF"], out_sk)

    # Large-scale weathered poured concrete apron PBR (Val ~0.36-0.42, UV-orthogonal 13.5m slabs, ZERO diagonal checkerboard!)
    m_ap, nt_ap, bsdf_ap, _ = ME._new_pbr_base("Mat_Env_ConcreteApron", m_asph, scale=0.22, box=False, norm_str=0.42, coord_obj=env_r)
    v_ap = MV.obj_vec(nt_ap, env_r, (0.014, 0.014, 0.014))
    col_ap = ME._tint_desat_base(nt_ap, bsdf_ap, (0.118, 0.115, 0.109, 1.0), 0.82, 1.18)
    wear_lg = MV.noise(nt_ap, v_ap, 1.35, detail=6.0, rough=0.68).outputs["Fac"]
    stain_md = MV.noise(nt_ap, v_ap, 4.2, detail=6.5, rough=0.72).outputs["Fac"]
    c_ap1 = MV.mix_n(nt_ap, "RGBA", MV.map_range(nt_ap, wear_lg, 0.22, 0.78, 0.0, 0.55, "SMOOTHSTEP"), None, (0.148, 0.144, 0.136, 1.0), a_sock=col_ap)
    c_ap2 = MV.mix_n(nt_ap, "RGBA", MV.map_range(nt_ap, stain_md, 0.42, 0.78, 0.0, 0.48, "SMOOTHSTEP"), None, (0.066, 0.064, 0.060, 1.0), a_sock=c_ap1)
    # Orthogonal airfield-UV expansion joints (~13.5m poured slab grid aligned 100% with hangars & apron edges!)
    tc_ap, sep_ap = nt_ap.nodes.new("ShaderNodeTexCoord"), nt_ap.nodes.new("ShaderNodeSeparateXYZ")
    nt_ap.links.new(MV.vmath(nt_ap, "FRACTION", MV.vmath(nt_ap, "MULTIPLY", tc_ap.outputs["UV"], vec1=(1.85, 1.85, 1.0))), sep_ap.inputs["Vector"])
    jx = MV.math_n(nt_ap, "MAXIMUM", MV.map_range(nt_ap, sep_ap.outputs["X"], 0.0, 0.024, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt_ap, sep_ap.outputs["X"], 0.976, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    jy = MV.math_n(nt_ap, "MAXIMUM", MV.map_range(nt_ap, sep_ap.outputs["Y"], 0.0, 0.024, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt_ap, sep_ap.outputs["Y"], 0.976, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    jnt = MV.math_n(nt_ap, "MULTIPLY", MV.math_n(nt_ap, "MAXIMUM", jx, jy, clamp=True), v1=0.38, clamp=True)
    nt_ap.links.new(MV.mix_n(nt_ap, "RGBA", jnt, None, (0.052, 0.051, 0.048, 1.0), a_sock=c_ap2), bsdf_ap.inputs["Base Color"])
    remap_roughness_fn(nt_ap, bsdf_ap, (0.80, 0.94), v_ap)
    MV.set_bsdf(bsdf_ap, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.12), (("Coat Weight",), 0.0)))
    prev_ap_n = bsdf_ap.inputs["Normal"].links[0].from_socket if bsdf_ap.inputs["Normal"].is_linked else None
    MV.add_bump(nt_ap, MV.math_n(nt_ap, "SUBTRACT", stain_md, jnt), bsdf_ap, strength=0.18, distance=0.12, normal_in=prev_ap_n)

    # Soft dark gravel/earth perimeter skirt blending runway, taxiway & concrete apron organically into farmland
    m_sh, nt_sh, bsdf_sh, out_sh = MV.new_mat("Mat_Env_TarmacShoulder", principled=True)
    tc_sh, sep_sh = nt_sh.nodes.new("ShaderNodeTexCoord"), nt_sh.nodes.new("ShaderNodeSeparateXYZ")
    nt_sh.links.new(tc_sh.outputs["UV"], sep_sh.inputs["Vector"])
    sh_n = MV.noise(nt_sh, MV.obj_vec(nt_sh, env_r, (0.14, 0.14, 0.14)), 3.6, detail=7.5, rough=0.76).outputs["Fac"]
    nt_sh.links.new(MV.mix_n(nt_sh, "RGBA", sh_n, (0.056, 0.050, 0.038, 1.0), (0.098, 0.086, 0.064, 1.0)), bsdf_sh.inputs["Base Color"])
    MV.set_bsdf(bsdf_sh, ((("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.04)))
    edge_a = MV.map_range(nt_sh, MV.math_n(nt_sh, "ADD", sep_sh.outputs["X"], MV.math_n(nt_sh, "MULTIPLY", MV.math_n(nt_sh, "SUBTRACT", sh_n, v1=0.5), v1=0.45)), 0.08, 0.90, 0.88, 0.0, "SMOOTHSTEP")
    MV.mix_transparent(nt_sh, edge_a, bsdf_sh.outputs["BSDF"], out_sh)

    # Weathered corrugated standing-seam hangar steel roof w/ directional anisotropy & subtle rust streaks
    m_hg, nt_h, bsdf_h, _ = ME._new_pbr_base("Mat_Env_HangarRoof", m_met, scale=0.22, box=True, norm_str=0.58, coord_obj=env_r)
    v_h = MV.obj_vec(nt_h, env_r, (0.08, 0.08, 0.08))
    cor_w = nt_h.nodes.new("ShaderNodeTexWave")
    cor_w.wave_type, cor_w.bands_direction, cor_w.wave_profile = "BANDS", "Y", "SIN"
    cor_w.inputs["Scale"].default_value, cor_w.inputs["Distortion"].default_value = 2.25, 0.03
    nt_h.links.new(MV.obj_vec(nt_h, env_r, (0.32, 0.32, 0.32)), cor_w.inputs["Vector"])
    patina = MV.noise(nt_h, v_h, 1.5, detail=6.5, rough=0.70).outputs["Fac"]
    rust_n = MV.noise(nt_h, v_h, 3.4, detail=5.5, rough=0.68).outputs["Fac"]
    rib_col = MV.mix_n(nt_h, "RGBA", MV.map_range(nt_h, cor_w.outputs["Fac"], 0.14, 0.86, 0.0, 1.0, "SMOOTHSTEP"), (0.082, 0.095, 0.112, 1.0), (0.215, 0.232, 0.252, 1.0))
    c_h2 = MV.mix_n(nt_h, "RGBA", MV.map_range(nt_h, patina, 0.25, 0.78, 0.0, 0.45, "SMOOTHSTEP"), None, (0.062, 0.070, 0.078, 1.0), a_sock=rib_col)
    nt_h.links.new(MV.mix_n(nt_h, "RGBA", MV.map_range(nt_h, rust_n, 0.56, 0.82, 0.0, 0.52, "SMOOTHSTEP"), None, (0.185, 0.108, 0.062, 1.0), a_sock=c_h2), bsdf_h.inputs["Base Color"])
    remap_roughness_fn(nt_h, bsdf_h, (0.34, 0.58), v_h)
    MV.set_bsdf(bsdf_h, ((("Metallic",), 0.72), (("Anisotropic",), 0.54), (("Coat Weight",), 0.0)))
    MV.add_bump(nt_h, cor_w.outputs["Fac"], bsdf_h, strength=1.0, distance=0.35)

    m_hw, nt_w, bsdf_w, _ = ME._new_pbr_base("Mat_Env_HangarWall", m_met, scale=0.25, box=True, norm_str=0.52, coord_obj=env_r)
    ME._tint_desat_base(nt_w, bsdf_w, (0.165, 0.180, 0.200, 1.0), 0.64, 1.24)
    MV.set_bsdf(bsdf_w, ((("Metallic",), 0.44), (("Roughness",), 0.66)))
    m_hl, _, bsdf_hl, _ = MV.new_mat("Mat_Env_HangarLintel", principled=True)
    MV.set_bsdf(bsdf_hl, ((("Base Color",), (0.42, 0.44, 0.46, 1.0)), (("Metallic",), 0.78), (("Roughness",), 0.36)))
    m_dr, _, bsdf_d, _ = MV.new_mat("Mat_Env_HangarDoor", principled=True)
    MV.set_bsdf(bsdf_d, ((("Base Color",), (0.004, 0.005, 0.008, 1.0)), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.03)))

    # Multi-tone deciduous woodland foliage PBR
    m_tr, nt_t, bsdf_t, _ = MV.new_mat("Mat_Env_AirfieldFoliage", principled=True)
    v_tr = MV.obj_vec(nt_t, env_r, (0.28, 0.28, 0.28))
    leaf_n = MV.noise(nt_t, v_tr, 2.8, detail=8.5, rough=0.78).outputs["Fac"]
    clump_v = nt_t.nodes.new("ShaderNodeTexVoronoi")
    clump_v.inputs["Scale"].default_value = 1.65
    nt_t.links.new(v_tr, clump_v.inputs["Vector"])
    geom_t, sep_nt = nt_t.nodes.new("ShaderNodeNewGeometry"), nt_t.nodes.new("ShaderNodeSeparateXYZ")
    nt_t.links.new(geom_t.outputs["Normal"], sep_nt.inputs["Vector"])
    ao_t = nt_t.nodes.new("ShaderNodeAmbientOcclusion")
    ao_t.samples, ao_t.only_local, ao_t.inputs["Distance"].default_value = 8, True, 7.5
    sun_tip = MV.math_n(nt_t, "MULTIPLY", MV.map_range(nt_t, sep_nt.outputs["Z"], 0.10, 0.85, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt_t, leaf_n, 0.35, 0.78, 0.25, 1.0, "SMOOTHSTEP"), clamp=True)
    c_mid = MV.mix_n(nt_t, "RGBA", MV.map_range(nt_t, clump_v.outputs["Distance"], 0.12, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.014, 0.032, 0.011, 1.0), (0.044, 0.068, 0.022, 1.0))
    c_sun = MV.mix_n(nt_t, "RGBA", sun_tip, None, (0.092, 0.104, 0.032, 1.0), a_sock=c_mid)
    nt_t.links.new(MV.mix_n(nt_t, "RGBA", MV.map_range(nt_t, ao_t.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.008, 0.018, 0.007, 1.0), None, b_sock=c_sun), bsdf_t.inputs["Base Color"])
    MV.set_bsdf(bsdf_t, ((("Roughness",), 0.90), (("Specular IOR Level", "Specular"), 0.05)))
    MV.add_bump(nt_t, MV.math_n(nt_t, "ADD", leaf_n, MV.math_n(nt_t, "MULTIPLY", clump_v.outputs["Distance"], v1=0.65)), bsdf_t, strength=0.95, distance=1.45)
    return {
        "airfield_runway": m_rw, "airfield_markings": m_mk, "airfield_taxi_yellow": m_ty, "airfield_skids": m_sk,
        "airfield_apron": m_ap, "airfield_shoulder": m_sh, "airfield_hangar": m_hg, "airfield_hangar_wall": m_hw,
        "airfield_lintel": m_hl, "airfield_door": m_dr, "airfield_foliage": m_tr,
    }


def _add_box_mat(bm: Any, ctr: Vector, sx: float, sy: float, sz: float, m_idx: int, rot_z: float = 0.0) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0)
    vset = set(res["verts"])
    cz, sz_r = math.cos(rot_z), math.sin(rot_z)
    for v in res["verts"]:
        px, py, pz = v.co.x * sx, v.co.y * sy, v.co.z * sz
        v.co = ctr + Vector((px * cz - py * sz_r, px * sz_r + py * cz, pz))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = m_idx


def _stage_parked_cessnas(
    col: Any, mats: dict[str, Any], farm_root: Any, pt_fn: Any, ang_base: float,
    placements: tuple[tuple[float, float, float, float, float], ...],
) -> list[Any]:
    """Instance true-scale sculpted Cessna-172 GLBs (~1.85-1.92x, matching 0096 navy/orange livery + real shadows) on apron."""
    glb_path = ASSETS_DIR / "jump_plane_cessna172.glb"
    if not glb_path.is_file():
        return []
    tmpl_root = cc0.import_3d_asset(glb_path, root_name="Env_ParkedGA_Cessna_0", collection=col, ground_z0=True)
    tmpl_meshes: list[Any] = []
    for o in list(tmpl_root.children_recursive):
        if o.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(o, do_unlink=True)
        elif o.type == "MESH":
            low = o.name.lower()
            if "tire" in low: rep = mats.get("rubber_gasket")
            elif "glass" in low: rep = mats.get("aircraft_cockpit_glass")
            elif "engine" in low or "detail" in low: rep = mats.get("aircraft_metal_prop")
            else: rep = mats.get("aircraft_fuselage_white")
            if rep is not None:
                if not o.data.materials: o.data.materials.append(rep)
                else:
                    for i in range(len(o.data.materials)): o.data.materials[i] = rep
            o.visible_shadow = True
            tmpl_meshes.append(o)

    roots: list[Any] = []
    for idx, (lx, ly, yaw_deg, sc, z_fnd) in enumerate(placements):
        if idx == 0:
            p_root = tmpl_root
        else:
            p_root = bpy.data.objects.new(f"Env_ParkedGA_Cessna_{idx}", None)
            col.objects.link(p_root)
            for src_m in tmpl_meshes:
                dup = bpy.data.objects.new(f"{src_m.name}_GA{idx}", src_m.data)
                dup.matrix_local = src_m.matrix_local.copy()
                dup.visible_shadow = True
                col.objects.link(dup)
                dup.parent = p_root
        p_root.parent = farm_root
        p_root.location = pt_fn(lx, ly, 0.94, z_fnd)
        p_root.rotation_euler = Euler((0.0, 0.0, ang_base + math.radians(yaw_deg)), "XYZ")
        p_root.scale = (sc, sc, sc)
        roots.append(p_root)
    return roots


def _add_deciduous_tree_cluster(bm_t: Any, pt_fn: Any, lx: float, ly: float, base_r: float, base_h: float, seed: int) -> None:
    """Irregular multi-lobe sculpted deciduous woodland tree crown (5 overlapping gnarled sub-canopies)."""
    lobe_specs = (
        (0.00, 0.00, 0.68, 0.62, 0.56), (0.54, 0.26, 0.52, 0.48, 0.46), (-0.50, 0.34, 0.56, 0.50, 0.48),
        (0.24, -0.52, 0.48, 0.46, 0.44), (-0.36, -0.44, 0.44, 0.44, 0.42),
    )
    a0 = seed * 1.618
    ca0, sa0 = math.cos(a0), math.sin(a0)
    for li, (ox, oy, oz, rr_f, hz_f) in enumerate(lobe_specs):
        lc = pt_fn(lx + (ox * ca0 - oy * sa0) * base_r, ly + (ox * sa0 + oy * ca0) * base_r, base_h * oz)
        lr = base_r * rr_f * (0.86 + 0.26 * math.sin(seed * 2.3 + li * 1.9))
        lh = base_h * hz_f * (0.85 + 0.25 * math.cos(seed * 1.7 - li * 2.1))
        for v in bmesh.ops.create_icosphere(bm_t, subdivisions=2, radius=1.0)["verts"]:
            p = v.co
            wob = max(0.62, 1.0 + 0.26 * math.sin(p.x * 5.2 + seed + li) * math.cos(p.y * 4.8 - li * 1.3) + 0.18 * math.sin(p.z * 6.4 + p.x * 3.7 - seed * 0.7))
            v.co = lc + Vector((p.x * lr * wob, p.y * lr * 0.94 * wob, p.z * (1.0 if p.z >= 0.0 else 0.42) * lh * wob))


def build_dropzone_airfield(
    col: Any, mats: dict[str, Any], farm_root: Any, valley_height_fn: Any, finalize_bm_fn: Any,
) -> Any:
    """Photoreal dropzone airfield: FAA runway, poured concrete apron w/ gravel skirt, 3 parked Cessnas & dense woodland groves."""
    bm, bm_h, bm_t = bmesh.new(), bmesh.new(), bmesh.new()
    uv_r = bm.loops.layers.uv.new("UVMap")
    cx, cy, ang = -270.0, 550.0, math.radians(42.0)
    ca, sa = math.cos(ang), math.sin(ang)

    def _pt(lx: float, ly: float, dz: float, z_flat: float | None = None) -> Vector:
        wx, wy = cx + lx * ca - ly * sa, cy + lx * sa + ly * ca
        return Vector((wx, wy, (z_flat if z_flat is not None else valley_height_fn(wx, wy)) + dz))

    def _quad(b: Any, lx0: float, lx1: float, ly0: float, ly1: float, dz: float, m_idx: int, uvs: tuple[tuple[float, float], ...] | None = None) -> None:
        f = b.faces.new((b.verts.new(_pt(lx0, ly0, dz)), b.verts.new(_pt(lx1, ly0, dz)), b.verts.new(_pt(lx1, ly1, dz)), b.verts.new(_pt(lx0, ly1, dz))))
        f.material_index = m_idx
        if uvs is not None:
            for lp, uv_c in zip(f.loops, uvs):
                lp[uv_r].uv = uv_c

    def _uv_r(lx0: float, lx1: float, ly0: float, ly1: float) -> tuple[tuple[float, float], ...]:
        return ((lx0 * 0.04, ly0 * 0.04), (lx1 * 0.04, ly0 * 0.04), (lx1 * 0.04, ly1 * 0.04), (lx0 * 0.04, ly1 * 0.04))

    # Feathered dark compacted gravel/earth perimeter skirts around runway, taxiway & concrete apron (U=0 inner -> U=1 outer)
    for lx0, lx1, u0, u1 in ((-18.8, -15.8, 1.0, 0.0), (15.8, 18.8, 0.0, 1.0)):
        _quad(bm, lx0, lx1, -412.0, 412.0, 0.68, 4, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)))
    _quad(bm, 113.5, 119.5, -156.0, 102.0, 0.72, 4, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)))
    _quad(bm, 50.0, 114.0, -162.0, -155.5, 0.72, 4, ((1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.0, 0.0)))
    _quad(bm, 50.0, 114.0, 101.5, 108.0, 0.72, 4, ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)))
    for sy0, sy1 in ((-305.0, -156.0), (102.0, 305.0)):
        _quad(bm, 49.5, 53.5, sy0, sy1, 0.70, 4, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)))

    # 820m x 32m weathered asphalt runway + parallel taxiway + orthogonal poured concrete apron pad (mat 3)
    _quad(bm, -16.0, 16.0, -410.0, 410.0, 0.90, 0, _uv_r(-16.0, 16.0, -410.0, 410.0))
    _quad(bm, 38.0, 50.0, -305.0, 305.0, 0.90, 0, _uv_r(38.0, 50.0, -305.0, 305.0))
    for ty in (-275.0, -30.0, 265.0):
        _quad(bm, 16.0, 38.0, ty - 8.5, ty + 8.5, 0.90, 0, _uv_r(16.0, 38.0, ty - 8.5, ty + 8.5))
    _quad(bm, 50.0, 114.0, -156.0, 102.0, 0.92, 3, _uv_r(50.0, 114.0, -156.0, 102.0))

    # FAA-proportioned slimmer, more frequent centerline stripes (~0.45x width & length, 2x count) + edge lines + threshold keys
    for dy in range(-358, 358, 34):
        _quad(bm, -0.50, 0.50, float(dy), float(dy + 12.0), 1.30, 1)
    for ex0, ex1 in ((-15.15, -14.60), (14.60, 15.15)):
        _quad(bm, ex0, ex1, -404.0, 404.0, 1.28, 1)
    for end_y in (-396.0, 382.0):
        for bx in (-12.4, -8.4, -4.4, 4.4, 8.4, 12.4):
            _quad(bm, bx - 0.88, bx + 0.88, end_y, end_y + 14.0, 1.30, 1)
    for aim_y in (-332.0, 312.0):
        for ax in (-7.6, 7.6):
            _quad(bm, ax - 1.15, ax + 1.15, aim_y, aim_y + 20.0, 1.30, 1)
    # Feathered dark rubber touchdown skid marks at both runway ends + subtle centerline wheel-track wear
    for sy0, sy1 in ((-368.0, -242.0), (242.0, 368.0)):
        _quad(bm, -8.8, 8.8, sy0, sy1, 1.18, 2, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)))
    _quad(bm, -4.6, 4.6, -242.0, 242.0, 1.16, 2, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)))
    # Crisp painted yellow taxiway centerline & hangar apron lead-in stripes
    _quad(bm, 43.4, 44.6, -296.0, 296.0, 1.24, 5)
    for hy in (-108.0, -26.0, 56.0):
        _quad(bm, 44.0, 77.5, hy - 0.65, hy + 0.65, 1.26, 5)

    # 3 Photoreal corrugated steel hangars w/ 4.8m-deep open dark bays & true-scale parked Cessna-172 GA planes on ramp
    ga_placements: list[tuple[float, float, float, float, float]] = []
    for idx_h, (hy, hw, hl, h_eave, h_ridge, ga_yaw, ga_sc) in enumerate((
        (-108.0, 28.0, 38.0, 8.4, 13.0, -82.0, 1.86),
        (-26.0, 32.0, 44.0, 9.2, 14.2, -96.0, 1.92),
        (56.0, 26.0, 34.0, 8.0, 12.4, -85.0, 1.84),
    )):
        x0, x1, y0, y1, xm = 76.0, 76.0 + hw, hy - 0.5 * hl, hy + 0.5 * hl, 76.0 + 0.5 * hw
        z_fnd = valley_height_fn(cx + xm * ca - hy * sa, cy + xm * sa + hy * ca)
        b0, b1, b2, b3 = (bm_h.verts.new(_pt(px, py, 0.92, z_fnd)) for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
        e0, e1, e2, e3 = (bm_h.verts.new(_pt(px, py, h_eave, z_fnd)) for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
        r0, r1 = bm_h.verts.new(_pt(xm, y0, h_ridge, z_fnd)), bm_h.verts.new(_pt(xm, y1, h_ridge, z_fnd))
        ov_d, ov_b = 0.32, 1.05
        re0, re1, re2, re3 = (bm_h.verts.new(_pt(px, py, h_eave - 0.15, z_fnd)) for px, py in ((x0 - ov_d, y0 - ov_b), (x1 + ov_b, y0 - ov_b), (x1 + ov_b, y1 + ov_b), (x0 - ov_d, y1 + ov_b)))
        rr0, rr1 = bm_h.verts.new(_pt(xm, y0 - ov_b, h_ridge + 0.16, z_fnd)), bm_h.verts.new(_pt(xm, y1 + ov_b, h_ridge + 0.16, z_fnd))
        for vs, mi in (((b0, b1, e1, e0), 1), ((b1, b2, e2, e1), 1), ((b2, b3, e3, e2), 1), ((e0, e1, r0), 1), ((e2, e3, r1), 1), ((re0, rr0, rr1, re3), 0), ((rr0, re1, re2, rr1), 0)):
            bm_h.faces.new(vs).material_index = mi
        dy0, dy1, dz_h, xr = y0 + 3.4, y1 - 3.4, h_eave - 1.15, x0 + 4.8
        for vs_w, mi in (
            (((x0, y0, 0.92), (x0, dy0, 0.92), (x0, dy0, h_eave), (x0, y0, h_eave)), 1),
            (((x0, dy1, 0.92), (x0, y1, 0.92), (x0, y1, h_eave), (x0, dy1, h_eave)), 1),
            (((x0, dy0, dz_h), (x0, dy1, dz_h), (x0, dy1, h_eave), (x0, dy0, h_eave)), 3),
            (((xr, dy0, 0.94), (xr, dy1, 0.94), (xr, dy1, dz_h), (xr, dy0, dz_h)), 2),
            (((x0, dy0, 0.94), (xr, dy0, 0.94), (xr, dy0, dz_h), (x0, dy0, dz_h)), 2),
            (((xr, dy1, 0.94), (x0, dy1, 0.94), (x0, dy1, dz_h), (xr, dy1, dz_h)), 2),
            (((x0, dy0, 0.96), (xr, dy0, 0.96), (xr, dy1, 0.96), (x0, dy1, 0.96)), 2),
            (((x0, dy0, dz_h), (x0, dy1, dz_h), (xr, dy1, dz_h), (xr, dy0, dz_h)), 2),
        ):
            bm_h.faces.new(tuple(bm_h.verts.new(_pt(px, py, pz, z_fnd)) for px, py, pz in vs_w)).material_index = mi
        _add_box_mat(bm_h, _pt(x0 - 0.18, hy, dz_h + 0.42, z_fnd), 0.72, dy1 - dy0 + 1.2, 0.85, 3, ang)
        _add_box_mat(bm_h, _pt(xm, hy, h_ridge + 0.32, z_fnd), 0.85, hl + 2.0, 0.45, 3, ang)
        for vy_f, vsz in ((-0.28, 1.8), (0.0, 2.2), (0.28, 1.8)):
            _add_box_mat(bm_h, _pt(xm, hy + hl * vy_f, h_ridge + 0.75, z_fnd), vsz, vsz, 1.15, 1, ang)
        ga_placements.append((62.2 + (0.8 if idx_h == 1 else 0.0), hy + (2.0 if idx_h == 0 else (-2.0 if idx_h == 1 else -1.5)), ga_yaw, ga_sc, z_fnd))

    # Denser irregular deciduous woodland groves framing east hangar belt, south apron & west runway border
    groves = (
        (124, -148, 6.6, 11.0), (134, -134, 8.0, 12.8), (146, -120, 6.0, 9.6), (126, -110, 7.2, 11.6),
        (140, -98, 7.8, 12.4), (128, -86, 6.2, 10.2), (142, -74, 8.4, 13.4), (154, -60, 6.4, 10.4),
        (126, -50, 7.0, 11.2), (138, -36, 7.6, 12.2), (128, -22, 6.4, 10.5), (144, -10, 8.2, 13.0),
        (132, 6, 6.6, 10.6), (148, 22, 7.8, 12.4), (126, 36, 7.2, 11.4), (140, 52, 8.2, 13.0),
        (152, 68, 6.2, 10.0), (130, 82, 6.8, 11.0), (122, 102, 7.4, 11.8), (112, 118, 7.2, 11.6),
        (98, 128, 6.6, 10.6), (82, 132, 6.2, 10.0), (66, 124, 5.8, 9.4),
        (114, -168, 6.8, 11.0), (100, -176, 7.4, 11.8), (84, -184, 8.0, 12.6), (68, -178, 6.4, 10.2),
        (54, -182, 5.8, 9.4), (128, -162, 6.0, 9.8),
        (-50, -172, 7.4, 11.8), (-64, -156, 8.2, 13.0), (-46, -142, 6.2, 10.0), (-60, -126, 7.2, 11.4),
        (-74, -138, 6.8, 10.8), (-48, -110, 5.8, 9.2), (-62, -96, 6.6, 10.4),
        (-52, 116, 7.2, 11.6), (-68, 134, 8.4, 13.4), (-50, 150, 6.6, 10.4), (-64, 168, 7.6, 12.0),
        (-78, 152, 6.8, 10.8), (-54, 184, 6.2, 9.8), (-46, 32, 6.4, 10.2), (-58, 48, 7.4, 11.8),
    )
    for ti, (tx, ty, tr, th) in enumerate(groves):
        _add_deciduous_tree_cluster(bm_t, _pt, float(tx), float(ty), tr, th, ti + 1)

    for b in (bm, bm_h, bm_t):
        bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    bmesh.ops.split_edges(bm_h, edges=list(bm_h.edges))
    af = finalize_bm_fn(
        col, "Env_Dropzone_Airfield", bm,
        [mats.get("airfield_runway"), mats.get("airfield_markings"), mats.get("airfield_skids"), mats.get("airfield_apron"), mats.get("airfield_shoulder"), mats.get("airfield_taxi_yellow")],
        farm_root, smooth=False,
    )
    af.visible_shadow = False
    hg = finalize_bm_fn(
        col, "Env_Dropzone_Hangars3D", bm_h,
        [mats.get("airfield_hangar"), mats.get("airfield_hangar_wall"), mats.get("airfield_door"), mats.get("airfield_lintel")],
        farm_root, smooth=False,
    )
    hg.visible_shadow = True
    _stage_parked_cessnas(col, mats, farm_root, _pt, ang, tuple(ga_placements))
    tr = finalize_bm_fn(col, "Env_Dropzone_Trees3D", bm_t, mats.get("airfield_foliage"), farm_root, smooth=False)
    tr.visible_shadow = True
    return af

