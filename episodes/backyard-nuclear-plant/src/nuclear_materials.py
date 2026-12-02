"""
nuclear_materials.py — Real CC0 2K PBR & Specialized Cycles Shader Library (Blender 5.3.0)
for "How a Hole in Your Yard Becomes a Nuclear Power Plant".

Uses `cc0_assets.fetch_polyhaven_pbr` + `cc0_assets.build_pbr_material` (Object-space Box
projection so solid cutaways, excavated soil, and curved concrete shells have ZERO UV stretching),
paired with physically plausible optical water/glass (LightPath.Is Shadow Ray bypass),
Cherenkov radiation emission, volumetric sunlit white steam, and animated power-grid shaders.
"""
from __future__ import annotations

from typing import Any
import bpy  # type: ignore[import-not-found]
import cc0_assets  # type: ignore[import-not-found]
import nuclear_contract as C


def _fetch_pbr_safe(asset_id: str, res: str = "2k") -> dict[str, Any]:
    """Fetch Poly Haven CC0 PBR maps with graceful fallback if offline."""
    try:
        return cc0_assets.fetch_polyhaven_pbr(asset_id, res=res)
    except Exception as exc:  # noqa: BLE001
        print(f"[nuclear_materials] WARN: CC0 PBR {asset_id!r} fetch failed ({exc}), using procedural fallback.")
        return {}


def _set_bsdf_input(bsdf: Any, names: tuple[str, ...], value: Any) -> None:
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return


def _key_value(sock: Any, frame: int, val: float) -> None:
    sock.default_value = float(val)
    sock.keyframe_insert("default_value", frame=int(frame))


def _add_shadow_bypass(nt: Any, shader_sock: Any, out_node: Any) -> None:
    """Route `LightPath.Is Shadow Ray` -> `Transparent BSDF` so optical glass/water casts clean light."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(shader_sock, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])


def _make_striped_lawn_mat() -> Any:
    """Real CC0 `leafy_grass` 2K PBR modulated with crisp suburban mowed-lawn stripes."""
    maps = _fetch_pbr_safe("leafy_grass", res="2k")
    mat = cc0_assets.build_pbr_material(
        "Mat_Suburban_Lawn",
        maps=maps,
        scale=0.38,
        box_projection=True,
        box_blend=0.25,
        normal_strength=0.95,
        roughness_mult=1.08,
        tint_rgba=(0.24, 0.78, 0.14, 1.0),
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    _set_bsdf_input(bsdf, ("Sheen Weight", "Sheen"), 0.25)

    # Overlay subtle mowed stripes along X using Object-space Wave texture
    bc_in = bsdf.inputs["Base Color"]
    if bc_in.is_linked:
        prev_sock = bc_in.links[0].from_socket
        nt.links.remove(bc_in.links[0])
    else:
        prev_sock = None

    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 0.24
    wave.inputs["Distortion"].default_value = 0.08
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    # Map wave [0..1] -> stripe brightness multiplier [0.76..1.14]
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.78
    mr.inputs["To Max"].default_value = 1.15
    nt.links.new(wave.outputs["Fac"], mr.inputs["Value"])

    # Blender 5.3 safe ShaderNodeMix RGBA (inputs[6], inputs[7])
    mix_stripe = nt.nodes.new("ShaderNodeMix")
    mix_stripe.data_type = "RGBA"
    mix_stripe.blend_type = "MULTIPLY"
    mix_stripe.inputs[0].default_value = 0.85
    if prev_sock is not None:
        nt.links.new(prev_sock, mix_stripe.inputs[6])
    else:
        mix_stripe.inputs[6].default_value = (0.12, 0.34, 0.08, 1.0)
    nt.links.new(mr.outputs["Result"], mix_stripe.inputs[7])
    nt.links.new(mix_stripe.outputs[2], bc_in)
    return mat


def _make_dirt_strata_mat() -> Any:
    """Excavated soil cross-section using CC0 `brown_mud_03` + horizontal geological strata."""
    maps = _fetch_pbr_safe("brown_mud_03", res="2k")
    mat = cc0_assets.build_pbr_material(
        "Mat_Excavated_Dirt",
        maps=maps,
        scale=0.45,
        box_projection=True,
        box_blend=0.30,
        normal_strength=1.35,
        roughness_mult=1.05,
        tint_rgba=(0.76, 0.56, 0.38, 1.0),
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bc_in = bsdf.inputs["Base Color"]
    prev_sock = bc_in.links[0].from_socket if bc_in.is_linked else None
    if bc_in.is_linked:
        nt.links.remove(bc_in.links[0])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 0.55
    wave.inputs["Distortion"].default_value = 3.2
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.62
    mr.inputs["To Max"].default_value = 1.08
    nt.links.new(wave.outputs["Fac"], mr.inputs["Value"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.75
    if prev_sock is not None:
        nt.links.new(prev_sock, mix.inputs[6])
    else:
        mix.inputs[6].default_value = (0.28, 0.16, 0.09, 1.0)
    nt.links.new(mr.outputs["Result"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bc_in)
    return mat


def _make_simple_principled(
    name: str,
    color: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.45,
    coat: float = 0.0,
    emission_color: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
    bump_scale: float = 0.0,
    bump_strength: float = 0.08,
) -> Any:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), coat)
    if emission_color is not None and emission_strength > 0.0:
        _set_bsdf_input(bsdf, ("Emission Color", "Emission"), emission_color)
        _set_bsdf_input(bsdf, ("Emission Strength",), emission_strength)

    if bump_scale > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_optical_glass(name: str, tint: tuple[float, float, float, float] = (0.90, 0.96, 1.0, 1.0), ior: float = 1.48, roughness: float = 0.035) -> Any:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    _set_bsdf_input(bsdf, ("Transmission Weight", "Transmission"), 0.94)
    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.35)
    _add_shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _make_cherenkov_water_mat() -> Any:
    """Deep crystal-clear cobalt-blue water with hypnotic Cherenkov absorption (zero milky white washout)."""
    mat = bpy.data.materials.new(name="Mat_Cherenkov_Water")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.34, 0.96, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.333
    _set_bsdf_input(bsdf, ("Transmission Weight", "Transmission"), 0.96)
    _set_bsdf_input(bsdf, ("Emission Color", "Emission"), (0.01, 0.20, 0.95, 1.0))
    _set_bsdf_input(bsdf, ("Emission Strength",), 0.12)

    # Subtle water surface ripple bump
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 5.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _add_shadow_bypass(nt, bsdf.outputs["BSDF"], out)

    # Pure deep cobalt-blue volume absorption + gentle scatter so submerged rods glow vividly!
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.01, 0.22, 0.95, 1.0)
    vol.inputs["Density"].default_value = 0.028
    vol.inputs["Anisotropy"].default_value = 0.65
    if "Absorption Color" in vol.inputs:
        vol.inputs["Absorption Color"].default_value = (0.02, 0.26, 0.98, 1.0)
    _set_bsdf_input(vol, ("Emission Color",), (0.008, 0.26, 1.0, 1.0))
    em_sock = vol.inputs.get("Emission Strength")
    if em_sock is not None:
        for f in (1, 340, 380, 425, 465, 525, 900):
            _key_value(em_sock, f, 0.015 + 0.012 * C.cherenkov_strength_at(f))
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _make_volume_cloud_mat(
    name: str,
    color: tuple[float, float, float, float],
    density: float,
    emission_color: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
    noise_scale: float = 1.8,
) -> Any:
    """Soft turbulent billowing volumetric steam/vapor cloud with strong 3D noise erosion."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = color
    vol.inputs["Anisotropy"].default_value = 0.42
    if emission_color is not None and emission_strength > 0.0:
        _set_bsdf_input(vol, ("Emission Color",), emission_color)
        _set_bsdf_input(vol, ("Emission Strength",), emission_strength)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.68
    noise.inputs["Distortion"].default_value = 1.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Carve crisp billowy edges so spheres never look smooth/geometric
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.34
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])

    mul1 = nt.nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    nt.links.new(grad.outputs["Fac"], mul1.inputs[0])
    nt.links.new(mr.outputs["Result"], mul1.inputs[1])

    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.inputs[1].default_value = float(density)
    nt.links.new(mul1.outputs["Value"], mul2.inputs[0])
    nt.links.new(mul2.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _make_reactor_core_mat() -> Any:
    """Glowing UO2 uranium fuel core with animated thermal-emerald/amber intensity."""
    mat = _make_simple_principled(
        "Mat_Uranium_Core",
        color=(0.14, 0.85, 0.32, 1.0),
        metallic=0.35,
        roughness=0.22,
        emission_color=(0.16, 1.0, 0.36, 1.0),
        emission_strength=4.5,
        bump_scale=18.0,
        bump_strength=0.06,
    )
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    em_sock = bsdf.inputs.get("Emission Strength")
    if em_sock is not None:
        for f in range(1, C.TOTAL_FRAMES + 1, 15):
            _key_value(em_sock, f, C.core_emission_at(f))
    return mat


def _make_cherenkov_fuel_rack_mat() -> Any:
    """Submerged spent fuel rods radiating rich electric cobalt-cyan Cherenkov light (zero white blow-out)."""
    mat = _make_simple_principled(
        "Mat_Cherenkov_Fuel",
        color=(0.04, 0.36, 1.0, 1.0),
        metallic=0.55,
        roughness=0.20,
        emission_color=(0.015, 0.34, 1.0, 1.0),
        emission_strength=4.5,
    )
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    em_sock = bsdf.inputs.get("Emission Strength")
    if em_sock is not None:
        for f in range(1, C.TOTAL_FRAMES + 1, 15):
            _key_value(em_sock, f, 2.4 + 0.55 * C.cherenkov_strength_at(f))
    return mat


def _make_town_window_mat() -> Any:
    """Suburban house windows that switch from daylight reflective glass to warm golden glow at f=818."""
    mat = _make_simple_principled(
        "Mat_Town_Windows",
        color=(0.08, 0.14, 0.22, 1.0),
        metallic=0.10,
        roughness=0.06,
        coat=0.90,
        emission_color=(1.0, 0.72, 0.26, 1.0),
        emission_strength=0.05,
    )
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    em_sock = bsdf.inputs.get("Emission Strength")
    if em_sock is not None:
        for f in (1, 800, 816, 822, 835, 855, 900):
            _key_value(em_sock, f, C.town_window_emission_at(f))
    return mat


def build_all_materials() -> dict[str, Any]:
    """Build and cache every CC0 2K PBR and specialized shader used across the episode."""
    concrete_maps = _fetch_pbr_safe("concrete_floor_worn_001", res="2k")
    concrete_layers_maps = _fetch_pbr_safe("concrete_layers_02", res="2k")
    metal_maps = _fetch_pbr_safe("metal_plate", res="2k")
    roof_maps = _fetch_pbr_safe("roof_09", res="2k")
    wood_maps = _fetch_pbr_safe("wood_table_worn", res="2k")

    mats: dict[str, Any] = {}

    # Real CC0 2K Box-Projected PBR Materials
    mats["lawn"] = _make_striped_lawn_mat()
    mats["dirt"] = _make_dirt_strata_mat()
    mats["concrete_dome"] = cc0_assets.build_pbr_material(
        "Mat_Concrete_Dome",
        maps=concrete_layers_maps or concrete_maps,
        scale=0.32,
        box_projection=True,
        box_blend=0.25,
        normal_strength=1.15,
        roughness_mult=1.0,
        tint_rgba=(0.86, 0.85, 0.82, 1.0),
    )
    mats["concrete_tower"] = cc0_assets.build_pbr_material(
        "Mat_Concrete_Tower",
        maps=concrete_maps,
        scale=0.22,
        box_projection=True,
        box_blend=0.25,
        normal_strength=0.95,
        roughness_mult=1.05,
        tint_rgba=(0.90, 0.89, 0.87, 1.0),
    )
    mats["concrete_cut"] = cc0_assets.build_pbr_material(
        "Mat_Concrete_Cutaway",
        maps=concrete_maps,
        scale=0.65,
        box_projection=True,
        box_blend=0.20,
        normal_strength=1.2,
        roughness_mult=1.1,
        tint_rgba=(0.66, 0.65, 0.63, 1.0),
    )
    mats["reactor_steel"] = cc0_assets.build_pbr_material(
        "Mat_Reactor_Steel",
        maps=metal_maps,
        scale=0.60,
        box_projection=True,
        box_blend=0.20,
        normal_strength=0.85,
        roughness_mult=0.72,
        tint_rgba=(0.72, 0.76, 0.82, 1.0),
    )
    mats["house_roof"] = cc0_assets.build_pbr_material(
        "Mat_House_Roof",
        maps=roof_maps,
        scale=0.55,
        box_projection=True,
        box_blend=0.20,
        normal_strength=1.15,
        roughness_mult=0.95,
        tint_rgba=(0.96, 0.62, 0.44, 1.0),
    )
    mats["wood_fence"] = cc0_assets.build_pbr_material(
        "Mat_Wood_Fence",
        maps=wood_maps,
        scale=0.50,
        box_projection=True,
        box_blend=0.25,
        normal_strength=1.0,
        roughness_mult=1.05,
        tint_rgba=(0.74, 0.56, 0.38, 1.0),
    )

    # Specialized Hard-Surface Engineering & Diegetic Shaders
    mats["steel_machined"] = _make_simple_principled(
        "Mat_Steel_Machined",
        color=(0.74, 0.77, 0.82, 1.0),
        metallic=0.94,
        roughness=0.22,
        coat=0.15,
        bump_scale=60.0,
        bump_strength=0.04,
    )
    mats["steel_dark"] = _make_simple_principled(
        "Mat_Steel_Dark",
        color=(0.14, 0.16, 0.19, 1.0),
        metallic=0.88,
        roughness=0.34,
        bump_scale=45.0,
        bump_strength=0.06,
    )
    mats["rebar_copper"] = _make_simple_principled(
        "Mat_Rebar_Steel",
        color=(0.45, 0.32, 0.24, 1.0),
        metallic=0.90,
        roughness=0.38,
    )
    mats["pipe_clean_white"] = _make_simple_principled(
        "Mat_Pipe_CleanSteam",
        color=(0.92, 0.94, 0.96, 1.0),
        metallic=0.18,
        roughness=0.24,
        coat=0.45,
        bump_scale=35.0,
        bump_strength=0.03,
    )
    mats["pump_crimson"] = _make_simple_principled(
        "Mat_Pump_Crimson",
        color=(0.78, 0.09, 0.08, 1.0),
        metallic=0.35,
        roughness=0.26,
        coat=0.65,
    )
    mats["generator_blue"] = _make_simple_principled(
        "Mat_Generator_Blue",
        color=(0.07, 0.28, 0.62, 1.0),
        metallic=0.55,
        roughness=0.28,
        coat=0.55,
    )
    mats["diesel_yellow"] = _make_simple_principled(
        "Mat_Diesel_Yellow",
        color=(0.92, 0.66, 0.06, 1.0),
        metallic=0.25,
        roughness=0.32,
        coat=0.45,
    )
    mats["control_rod_tip"] = _make_simple_principled(
        "Mat_ControlRod_RedTip",
        color=(0.88, 0.07, 0.06, 1.0),
        metallic=0.20,
        roughness=0.20,
        coat=0.75,
        emission_color=(1.0, 0.15, 0.08, 1.0),
        emission_strength=1.2,
    )
    mats["utube_glow"] = _make_simple_principled(
        "Mat_UTube_Thermal",
        color=(0.24, 0.95, 0.34, 1.0),
        metallic=0.30,
        roughness=0.18,
        emission_color=(0.22, 1.0, 0.34, 1.0),
        emission_strength=5.8,
    )
    mats["uranium_core"] = _make_reactor_core_mat()
    mats["pellet_uo2"] = _make_simple_principled(
        "Mat_UO2_Pellet",
        color=(0.12, 0.14, 0.13, 1.0),
        metallic=0.82,
        roughness=0.16,
        emission_color=(0.18, 1.0, 0.44, 1.0),
        emission_strength=6.5,
    )
    mats["pellet_halo"] = _make_simple_principled(
        "Mat_Pellet_Halo",
        color=(0.22, 1.0, 0.48, 1.0),
        roughness=0.15,
        emission_color=(0.18, 1.0, 0.46, 1.0),
        emission_strength=14.0,
    )
    mats["coal_matte"] = _make_simple_principled(
        "Mat_Coal_Chunk",
        color=(0.028, 0.030, 0.034, 1.0),
        metallic=0.05,
        roughness=0.42,
        coat=0.22,
        bump_scale=28.0,
        bump_strength=0.28,
    )

    # Optical Water, Glass & Volumetric Clouds
    mats["pool_concrete_dark"] = _make_simple_principled(
        "Mat_Pool_DarkConcrete",
        color=(0.04, 0.07, 0.14, 1.0),
        metallic=0.05,
        roughness=0.38,
        coat=0.30,
        bump_scale=18.0,
        bump_strength=0.12,
    )
    mats["pool_glass"] = _make_optical_glass("Mat_Pool_CutawayGlass", tint=(0.92, 0.97, 1.0, 1.0), ior=1.48, roughness=0.025)
    mats["steam_water"] = _make_optical_glass("Mat_SteamGen_Water", tint=(0.55, 0.88, 1.0, 1.0), ior=1.333, roughness=0.06)
    mats["cherenkov_water"] = _make_cherenkov_water_mat()
    mats["cherenkov_fuel"] = _make_cherenkov_fuel_rack_mat()
    mats["bubble"] = _make_simple_principled(
        "Mat_Water_Bubble",
        color=(0.82, 0.96, 1.0, 1.0),
        roughness=0.05,
        coat=0.90,
        emission_color=(0.35, 0.82, 1.0, 1.0),
        emission_strength=2.2,
    )
    # V16 Rule: Desaturated sage vapor (Sat <= 22-35% look, crisp backlit cloud, never garish flat card)
    mats["vapor_burst"] = _make_volume_cloud_mat(
        "Mat_Vapor_Burst",
        color=(0.68, 0.88, 0.66, 1.0),
        density=3.2,
        emission_color=(0.38, 0.86, 0.36, 1.0),
        emission_strength=0.95,
        noise_scale=2.2,
    )
    mats["steam_white"] = _make_volume_cloud_mat(
        "Mat_Steam_WhitePlume",
        color=(0.98, 0.99, 1.0, 1.0),
        density=1.85,
        emission_color=(0.95, 0.97, 1.0, 1.0),
        emission_strength=0.22,
        noise_scale=1.35,
    )
    mats["dust_ring"] = _make_volume_cloud_mat(
        "Mat_Impact_Dust",
        color=(0.74, 0.66, 0.56, 1.0),
        density=2.2,
        noise_scale=2.6,
    )

    # Suburban Houses & Town Power Grid
    mats["house_siding_cream"] = _make_simple_principled(
        "Mat_House_SidingCream",
        color=(0.84, 0.81, 0.74, 1.0),
        roughness=0.68,
        bump_scale=40.0,
        bump_strength=0.05,
    )
    mats["house_siding_slate"] = _make_simple_principled(
        "Mat_House_SidingSlate",
        color=(0.56, 0.63, 0.70, 1.0),
        roughness=0.66,
        bump_scale=40.0,
        bump_strength=0.05,
    )
    mats["house_trim"] = _make_simple_principled(
        "Mat_House_TrimWhite",
        color=(0.93, 0.93, 0.92, 1.0),
        roughness=0.45,
    )
    mats["town_window"] = _make_town_window_mat()
    mats["power_pulse"] = _make_simple_principled(
        "Mat_Power_Pulse",
        color=(1.0, 0.82, 0.25, 1.0),
        roughness=0.10,
        emission_color=(1.0, 0.74, 0.14, 1.0),
        emission_strength=24.0,
    )
    mats["beacon_amber"] = _make_simple_principled(
        "Mat_Beacon_Amber",
        color=(1.0, 0.55, 0.05, 1.0),
        roughness=0.15,
        emission_color=(1.0, 0.45, 0.02, 1.0),
        emission_strength=10.0,
    )

    return mats
