"""
heli_env.py — Moody Golden-Hour Sunset Skyline, Soft Translucent Atmospheric Haze &
Full-Scale 18 m Weathered Rooftop Helipad (V3 Pro) for Episode #5 (60 fps, 1800 frames).

Eliminates ALL cartoon artifacts completely:
  - ZERO solid opaque pancake clouds -> replaced by soft radial-feathered translucent sunset mist layers
    with genuine atmospheric depth separating near, mid, and distant skyline towers!
  - ZERO Voronoi polka-dot building facades -> replaced by crisp quantized rectangular glass curtain-wall
    grids (`ShaderNodeTexBrick` Color hashing -> WHOLE rectangular lit warm office windows + steel mullions!).
  - Full-scale `18 m` weathered concrete skyscraper rooftop helipad at exact `Z = 18.000 m` with perimeter
    safety netting, 12 emerald TLOF perimeter beacons, 4 white corner strobes, stairwell penthouse, radar
    mast, and dynamic rotor-downwash striped windsock!
  - Moody golden-hour sunset sun (`14 deg` warm key) + cool slate-cobalt sky rim fill (`AgX - Punchy`).
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import heli_contract as C
import heli_fuselage as HF
import heli_materials as M


def _build_golden_hour_world() -> None:
    """Rich moody golden-hour sunset sky gradient (warm amber-peach horizon -> deep dusk slate-cobalt zenith)."""
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("World_GoldenHour")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.15

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Vertical sunset sky ramp (`Z` = 0 horizon .. 1 zenith)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.08
    mr.inputs["From Max"].default_value = 0.65
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.00
    elts[0].color = (0.34, 0.16, 0.10, 1.0)  # Warm smoky dusk haze below horizon
    elts[1].position = 0.20
    elts[1].color = (0.94, 0.44, 0.16, 1.0)  # Glowing golden-amber sunset horizon band
    e2 = ramp.color_ramp.elements.new(0.45)
    e2.color = (0.42, 0.28, 0.34, 1.0)       # Soft violet-amber transition
    e3 = ramp.color_ramp.elements.new(0.75)
    e3.color = (0.10, 0.16, 0.28, 1.0)       # Deep moody slate-cobalt upper sky
    e4 = ramp.color_ramp.elements.new(1.00)
    e4.color = (0.04, 0.07, 0.15, 1.0)       # Dusk zenith
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _build_lighting(col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Moody golden-hour low-angle sunset key + cool dusk cobalt rim light (high-contrast H145 silhouette!)."""
    lights: list[bpy.types.Object] = []

    # 1. Warm Low-Angle Golden-Hour Sun Key (15 deg elevation from front-starboard sunset)
    sun_d = bpy.data.lights.new("Sun_GoldenHourKey", type="SUN")
    sun_d.energy = 4.6
    sun_d.color = (1.00, 0.72, 0.44)
    sun_d.angle = math.radians(2.2)
    sun_o = bpy.data.objects.new("Sun_GoldenHourKey", sun_d)
    sun_o.rotation_euler = Euler((math.radians(75.0), math.radians(14.0), math.radians(-38.0)), "XYZ")
    HF.link_obj(sun_o, col)
    lights.append(sun_o)

    # 2. Cool Dusk Cobalt Rim / Sky Fill Sun (carves crisp aviation highlights on matte red/white fuselage!)
    rim_d = bpy.data.lights.new("Sun_CoolCobaltRim", type="SUN")
    rim_d.energy = 1.65
    rim_d.color = (0.48, 0.70, 1.00)
    rim_d.angle = math.radians(8.0)
    rim_o = bpy.data.objects.new("Sun_CoolCobaltRim", rim_d)
    rim_o.rotation_euler = Euler((math.radians(52.0), math.radians(-18.0), math.radians(148.0)), "XYZ")
    HF.link_obj(rim_o, col)
    lights.append(rim_o)

    # 3. Soft Helipad Rooftop Uplight (illuminates belly & skids dramatically during Beat 5B/6 Flare & Touchdown!)
    pad_d = bpy.data.lights.new("Area_HelipadBounce", type="AREA")
    pad_d.shape = "DISK"
    pad_d.size = 11.0
    pad_d.energy = 1200.0
    pad_d.color = (1.00, 0.80, 0.56)
    pad_o = bpy.data.objects.new("Area_HelipadBounce", pad_d)
    pad_o.location = Vector((0.0, 0.0, C.STAGE["helipad_z"] + 0.35))
    pad_o.rotation_euler = Euler((math.radians(180.0), 0.0, 0.0), "XYZ")  # Points straight UP onto flaring chopper!
    HF.link_obj(pad_o, col)
    lights.append(pad_o)
    return lights


def _make_curtain_wall_mat(name: str, glass_rgb: tuple[float, float, float], lit_thresh: float = 0.072) -> bpy.types.Material:
    """
    True Architectural Rectangular Curtain-Wall Skyscraper Glass (ZERO Voronoi Polka Dots!):
      - `ShaderNodeTexBrick` (`Offset = 0.0`) creates uniform rectangular office panes separated by dark steel mullions.
      - Thresholding `Brick.Color.R` illuminates ENTIRE rectangular office windows cleanly in warm tungsten gold!
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Combine X+Y horizontally and Z vertically so ALL 4 building facades get crisp horizontal window grids!
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.squash = 1.0
    brick.inputs["Scale"].default_value = 0.36
    brick.inputs["Mortar Size"].default_value = 0.055
    brick.inputs["Mortar Smooth"].default_value = 0.04
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Brick Width"].default_value = 0.92
    brick.inputs["Row Height"].default_value = 1.18
    brick.inputs["Color1"].default_value = (*glass_rgb, 1.0)
    brick.inputs["Color2"].default_value = (glass_rgb[0] * 1.9, glass_rgb[1] * 1.9, glass_rgb[2] * 1.9, 1.0)
    brick.inputs["Mortar"].default_value = (0.014, 0.016, 0.020, 1.0)
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

    # Base color & metallic glass reflections (mullions matte dark steel, glass panes glossy reflective!)
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.14
    mr_r.inputs["To Max"].default_value = 0.62
    nt.links.new(brick.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.38

    # Whole-pane lit office windows: per-brick uniform Red channel > lit_thresh AND inside glass (1 - mortar Fac)
    sc = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(brick.outputs["Color"], sc.inputs["Color"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = lit_thresh
    nt.links.new(sc.outputs["Red"], gt.inputs[0])

    inv_m = nt.nodes.new("ShaderNodeMath")
    inv_m.operation = "SUBTRACT"
    inv_m.inputs[0].default_value = 1.0
    nt.links.new(brick.outputs["Fac"], inv_m.inputs[1])

    lit_mask = nt.nodes.new("ShaderNodeMath")
    lit_mask.operation = "MULTIPLY"
    nt.links.new(gt.outputs["Value"], lit_mask.inputs[0])
    nt.links.new(inv_m.outputs["Value"], lit_mask.inputs[1])

    em_str = nt.nodes.new("ShaderNodeMath")
    em_str.operation = "MULTIPLY"
    em_str.inputs[1].default_value = 1.05
    nt.links.new(lit_mask.outputs["Value"], em_str.inputs[0])

    bsdf.inputs["Emission Color"].default_value = (1.00, 0.72, 0.34, 1.0)  # Warm golden sunset office interiors
    nt.links.new(em_str.outputs["Value"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_weathered_concrete_mat(name: str) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.65
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    fc, ca, cb = C.get_mix_sockets(mix_c)
    ca.default_value = (0.125, 0.132, 0.140, 1.0)  # Weathered rooftop asphalt/concrete
    cb.default_value = (0.068, 0.072, 0.078, 1.0)  # Tire/skid oil grime streaks
    nt.links.new(n1.outputs["Fac"], fc)
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.84
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sunset_mist_mat(name: str, rgb: tuple[float, float, float], opacity: float = 0.13) -> bpy.types.Material:
    """
    Soft Alpha-Feathered Translucent Sunset Mist Layer (ZERO solid opaque pancakes!):
      - Uses radial + vertical soft feathering multiplied by 3D wispy noise and `Camera Ray`.
      - Completely invisible to shadow rays so sunlight illuminates the skyline and helicopter naturally!
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Soft radial distance from plane center (0.5, 0.5) -> fades smoothly to 0.0 at all edges!
    dx = nt.nodes.new("ShaderNodeMath")
    dx.operation = "SUBTRACT"
    dx.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], dx.inputs[0])
    dx2 = nt.nodes.new("ShaderNodeMath")
    dx2.operation = "MULTIPLY"
    nt.links.new(dx.outputs["Value"], dx2.inputs[0])
    nt.links.new(dx.outputs["Value"], dx2.inputs[1])

    dy = nt.nodes.new("ShaderNodeMath")
    dy.operation = "SUBTRACT"
    dy.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["Y"], dy.inputs[0])
    dy2 = nt.nodes.new("ShaderNodeMath")
    dy2.operation = "MULTIPLY"
    nt.links.new(dy.outputs["Value"], dy2.inputs[0])
    nt.links.new(dy.outputs["Value"], dy2.inputs[1])

    r2 = nt.nodes.new("ShaderNodeMath")
    r2.operation = "ADD"
    nt.links.new(dx2.outputs["Value"], r2.inputs[0])
    nt.links.new(dy2.outputs["Value"], r2.inputs[1])

    mr_edge = nt.nodes.new("ShaderNodeMapRange")
    mr_edge.clamp = True
    mr_edge.interpolation_type = "SMOOTHSTEP"
    mr_edge.inputs["From Min"].default_value = 0.04
    mr_edge.inputs["From Max"].default_value = 0.24
    mr_edge.inputs["To Min"].default_value = 1.0
    mr_edge.inputs["To Max"].default_value = 0.0
    nt.links.new(r2.outputs["Value"], mr_edge.inputs["Value"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(mr_edge.outputs["Result"], m1.inputs[0])
    nt.links.new(noise.outputs["Fac"], m1.inputs[1])

    lp = nt.nodes.new("ShaderNodeLightPath")
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    m2.inputs[1].default_value = opacity
    nt.links.new(m1.outputs["Value"], m2.inputs[0])

    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    nt.links.new(m2.outputs["Value"], m3.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], m3.inputs[1])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*rgb, 1.0)
    emit.inputs["Strength"].default_value = 0.92

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m3.outputs["Value"], mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_rooftop_helipad(col: bpy.types.Collection, total_frames: int) -> list[bpy.types.Object]:
    """
    Full-Scale 18 m Weathered Skyscraper Rooftop Helipad at EXACT `Z = 18.000 m`:
      - Weathered concrete roof deck (`26 x 26 m`), elevated hero skyscraper shaft below (`Z = -40 .. 18 m`).
      - Crisp golden-yellow ICAO aiming circle (`R = 8.4 m`) + bold `H` touchdown marking at `Z = 18.006 m`.
      - Galvanized perimeter safety netting, 12 emerald TLOF perimeter lights, 4 white corner strobes,
        rooftop stairwell penthouse + HVAC units + aviation mast, and dynamic striped windsock!
    """
    hz = float(C.STAGE["helipad_z"])  # 18.000 m
    mat_conc = _make_weathered_concrete_mat("Mat_Pad_WeatheredConcrete")
    mat_tower = _make_curtain_wall_mat("Mat_Pad_HeroTowerGlass", (0.045, 0.060, 0.082), lit_thresh=0.068)
    mat_yel = M.make_pbr("Mat_Pad_SafetyYellow", (0.86, 0.64, 0.08), roughness=0.62)
    mat_wht = M.make_pbr("Mat_Pad_LineWhite", (0.78, 0.80, 0.82), roughness=0.66)
    mat_steel = M.make_pbr("Mat_Pad_GalvSteel", (0.28, 0.31, 0.35), metallic=0.82, roughness=0.38)
    mat_green = M.make_pbr("Mat_Pad_TLOFGreen", (0.08, 0.95, 0.44), roughness=0.18, emit_rgb=(0.10, 1.00, 0.48), emit_str=1.75)
    mat_strobe = M.make_pbr("Mat_Pad_WhiteStrobe", (0.96, 0.98, 1.00), roughness=0.14, emit_rgb=(1.00, 0.98, 0.92), emit_str=1.85)
    mat_red = M.make_pbr("Mat_Pad_ObsRed", (0.95, 0.08, 0.05), roughness=0.18, emit_rgb=(1.00, 0.12, 0.05), emit_str=1.75)

    bm = bmesh.new()
    # 1. Hero Skyscraper Building Body below rooftop (`Z = -40 .. 17.5 m`) + Concrete Roof Deck (`top = exact 18.000 m`)
    HF.add_box(bm, (0.0, 0.0, -11.25), (24.5, 24.5, 57.5), mat_idx=1, bevel_w=0.12)
    HF.add_box(bm, (0.0, 0.0, hz - 0.30), (26.0, 26.0, 0.60), mat_idx=0, bevel_w=0.05)  # Top EXACTLY `hz = 18.000 m`!

    # 2. Raised Parapet Curbs + Angled Perimeter Safety Netting Frame (`X,Y = +/-13.0 m`)
    for s in (-1.0, +1.0):
        HF.add_box(bm, (0.0, s * 12.85, hz + 0.18), (26.0, 0.36, 0.36), mat_idx=0, bevel_w=0.03)
        HF.add_box(bm, (s * 12.85, 0.0, hz + 0.18), (0.36, 26.0, 0.36), mat_idx=0, bevel_w=0.03)
        # Galvanized canted safety net outriggers
        for k in range(-10, 11, 4):
            HF.add_strut(bm, Vector((k, s * 13.0, hz + 0.08)), Vector((k, s * 14.35, hz + 0.48)), 0.035, 0.035, mat_idx=4, segs=8)
            HF.add_strut(bm, Vector((s * 13.0, k, hz + 0.08)), Vector((s * 14.35, k, hz + 0.48)), 0.035, 0.035, mat_idx=4, segs=8)
        HF.add_strut(bm, Vector((-14.35, s * 14.35, hz + 0.48)), Vector((14.35, s * 14.35, hz + 0.48)), 0.04, 0.04, mat_idx=4, segs=8)
        HF.add_strut(bm, Vector((s * 14.35, -14.35, hz + 0.48)), Vector((s * 14.35, 14.35, hz + 0.48)), 0.04, 0.04, mat_idx=4, segs=8)

    # 3. Crisp ICAO Helipad Aiming Rings (`R = 8.4 m` yellow, `R = 9.4 m` white) + Bold Yellow `H` Marking!
    n_ring = 48
    for r_in, r_out, m_i in ((7.85, 8.45, 2), (9.15, 9.45, 3)):
        for i in range(n_ring):
            a0 = 2.0 * math.pi * i / n_ring
            a1 = 2.0 * math.pi * (i + 1) / n_ring
            v0 = bm.verts.new((r_in * math.cos(a0), r_in * math.sin(a0), hz + 0.006))
            v1 = bm.verts.new((r_out * math.cos(a0), r_out * math.sin(a0), hz + 0.006))
            v2 = bm.verts.new((r_out * math.cos(a1), r_out * math.sin(a1), hz + 0.006))
            v3 = bm.verts.new((r_in * math.cos(a1), r_in * math.sin(a1), hz + 0.006))
            f = bm.faces.new((v0, v1, v2, v3))
            f.material_index = m_i
    # Bold center `H` (`5.4 m` tall x `3.6 m` wide, painted crisp at `Z = 18.008 m`)
    HF.add_box(bm, (-1.65, 0.0, hz + 0.006), (0.62, 5.20, 0.012), mat_idx=2, bevel_w=0.0)
    HF.add_box(bm, (+1.65, 0.0, hz + 0.006), (0.62, 5.20, 0.012), mat_idx=2, bevel_w=0.0)
    HF.add_box(bm, (0.00, 0.0, hz + 0.006), (3.30, 0.68, 0.012), mat_idx=2, bevel_w=0.0)

    # 4. 12 Glowing Emerald TLOF Perimeter Beacons + 4 White Corner Approach Strobes
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        bx, by = 9.75 * math.cos(ang), 9.75 * math.sin(ang)
        HF.add_box(bm, (bx, by, hz + 0.08), (0.28, 0.28, 0.16), mat_idx=4, bevel_w=0.02)
        HF.add_box(bm, (bx, by, hz + 0.18), (0.18, 0.18, 0.10), mat_idx=5, bevel_w=0.02)
    for sx in (-11.2, +11.2):
        for sy in (-11.2, +11.2):
            HF.add_box(bm, (sx, sy, hz + 0.12), (0.36, 0.36, 0.24), mat_idx=4, bevel_w=0.02)
            HF.add_box(bm, (sx, sy, hz + 0.28), (0.24, 0.24, 0.12), mat_idx=6, bevel_w=0.02)

    # 5. Rooftop Stairwell Penthouse, HVAC Units & Aviation Mast (placed far back-left/right so sightlines stay wide open!)
    HF.add_box(bm, (-9.8, 9.6, hz + 1.85), (4.8, 4.4, 3.70), mat_idx=0, bevel_w=0.06)
    HF.add_box(bm, (-9.8, 9.6, hz + 3.85), (5.0, 4.6, 0.25), mat_idx=4, bevel_w=0.03)
    HF.add_box(bm, (9.6, 9.8, hz + 0.95), (3.6, 2.8, 1.90), mat_idx=4, bevel_w=0.05)
    # Windsock mast pole at `(-9.5, -9.2)`
    HF.add_strut(bm, Vector((-9.5, -9.2, hz)), Vector((-9.5, -9.2, hz + 4.2)), 0.065, 0.045, mat_idx=4, segs=10)
    HF.add_box(bm, (-9.5, -9.2, hz + 4.30), (0.16, 0.16, 0.16), mat_idx=7, bevel_w=0.03)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    pad_obj = HF.new_bmesh_obj(
        "Env_RooftopHelipad",
        bm,
        [mat_conc, mat_tower, mat_yel, mat_wht, mat_steel, mat_green, mat_strobe, mat_red],
        col,
        smooth=False,
    )

    # 6. Dynamic Striped Windsock whipping strongly in Beat 5B/6 rotor downwash!
    sock_piv = bpy.data.objects.new("Env_Windsock_Pivot", None)
    sock_piv.location = Vector((-9.5, -9.2, hz + 3.95))
    HF.link_obj(sock_piv, col)
    bm_ws = bmesh.new()
    for seg_i in range(5):
        x0 = 0.15 + seg_i * 0.34
        x1 = x0 + 0.34
        r0 = C.lerp(0.24, 0.11, seg_i / 5.0)
        r1 = C.lerp(0.24, 0.11, (seg_i + 1) / 5.0)
        HF.add_strut(bm_ws, Vector((x0, 0.0, 0.0)), Vector((x1, 0.0, 0.0)), r0, r1, mat_idx=(0 if seg_i % 2 == 0 else 1), segs=12)
    ws_obj = HF.new_bmesh_obj("Env_Windsock_Cone", bm_ws, [mat_red, mat_wht], col, parent=sock_piv, smooth=True)
    for f in range(1450, total_frames + 1, 6):
        whip = 18.0 * math.sin((f - 1450) * 0.32) if f < 1715 else 5.0 * math.sin((f - 1715) * 0.14)
        droop = -10.0 if f < 1715 else -32.0
        sock_piv.rotation_euler = Euler((0.0, math.radians(droop), math.radians(38.0 + whip)), "XYZ")
        sock_piv.keyframe_insert("rotation_euler", frame=f)

    return [pad_obj, ws_obj]


def _build_skyline_and_mist(col: bpy.types.Collection) -> list[bpy.types.Object]:
    """
    Build moody golden-hour metropolitan skyline (42 staggered glass curtain-wall towers) +
    soft alpha-feathered translucent sunset mist layers (ZERO solid opaque cloud pancakes!).
    """
    mats_glass = [
        _make_curtain_wall_mat("Mat_City_GlassBlue", (0.042, 0.058, 0.088), lit_thresh=0.068),
        _make_curtain_wall_mat("Mat_City_GlassBronze", (0.062, 0.052, 0.046), lit_thresh=0.078),
        _make_curtain_wall_mat("Mat_City_GlassSlate", (0.048, 0.054, 0.064), lit_thresh=0.072),
    ]
    mat_roof = M.make_pbr("Mat_City_RoofDark", (0.045, 0.048, 0.055), roughness=0.78)
    mat_beacon = M.make_pbr("Mat_City_SpireRed", (0.98, 0.10, 0.05), roughness=0.20, emit_rgb=(1.0, 0.12, 0.05), emit_str=1.75)

    # Staggered architectural skyscrapers surrounding the hero helipad (clear flight corridor near X,Y in [-18, +18]!)
    towers: list[tuple[float, float, float, float, float, int]] = [
        # Near-mid backdrop ring (Y = +28 .. +68 m — visible behind chopper & cockpit!)
        (-36.0, 34.0, 14.0, 14.0, 56.0, 0), (-18.0, 38.0, 15.0, 14.0, 68.0, 1),
        (2.0, 42.0, 16.0, 15.0, 76.0, 2), (22.0, 38.0, 15.0, 14.0, 62.0, 0),
        (40.0, 32.0, 14.0, 14.0, 54.0, 1), (-46.0, 12.0, 16.0, 16.0, 64.0, 2),
        (46.0, 10.0, 15.0, 15.0, 60.0, 0), (-32.0, -24.0, 15.0, 15.0, 48.0, 1),
        (34.0, -24.0, 15.0, 14.0, 52.0, 2),
        # Mid-far skyline silhouette wall (Y = +58 .. +115 m, dramatic tiered heights!)
        (-58.0, 62.0, 18.0, 18.0, 84.0, 0), (-36.0, 66.0, 18.0, 16.0, 96.0, 2),
        (-12.0, 72.0, 20.0, 18.0, 112.0, 1), (14.0, 74.0, 19.0, 18.0, 104.0, 0),
        (38.0, 68.0, 18.0, 16.0, 92.0, 2), (62.0, 60.0, 18.0, 16.0, 78.0, 1),
        (-74.0, 38.0, 18.0, 18.0, 72.0, 1), (74.0, 36.0, 18.0, 18.0, 74.0, 0),
        # Far horizon skyline (`Y = +105 .. +145 m`, bathed in golden atmospheric haze!)
        (-68.0, 108.0, 22.0, 20.0, 126.0, 2), (-38.0, 116.0, 24.0, 20.0, 142.0, 0),
        (-6.0, 122.0, 24.0, 22.0, 154.0, 1), (26.0, 118.0, 22.0, 20.0, 138.0, 2),
        (58.0, 110.0, 22.0, 20.0, 122.0, 0),
        # Front-side flanking towers (behind exterior cameras, visible in cockpit rear windows & reflections!)
        (-42.0, -48.0, 18.0, 16.0, 72.0, 0), (-12.0, -56.0, 18.0, 16.0, 64.0, 2),
        (18.0, -54.0, 18.0, 16.0, 70.0, 1), (46.0, -44.0, 18.0, 16.0, 66.0, 0),
    ]

    bm = bmesh.new()
    for tx, ty, wx, wy, h_top, g_idx in towers:
        z_bot = -40.0
        h = h_top - z_bot
        HF.add_box(bm, (tx, ty, z_bot + 0.5 * h), (wx, wy, h), mat_idx=g_idx, bevel_w=0.08)
        # Architectural tiered penthouse crown + tall radio spire + red aviation obstruction beacon!
        HF.add_box(bm, (tx, ty, h_top + 1.4), (wx * 0.62, wy * 0.62, 2.8), mat_idx=3, bevel_w=0.05)
        if h_top > 62.0:
            spire_h = 8.0 + (h_top % 9.0)
            HF.add_strut(bm, Vector((tx, ty, h_top + 2.8)), Vector((tx, ty, h_top + 2.8 + spire_h)), 0.22, 0.05, mat_idx=3, segs=8)
            HF.add_box(bm, (tx, ty, h_top + 2.8 + spire_h), (0.55, 0.55, 0.55), mat_idx=4, bevel_w=0.08)

    # Dark urban street canyon floor far below (`Z = -40 m`)
    HF.add_box(bm, (0.0, 20.0, -40.5), (360.0, 360.0, 1.0), mat_idx=3, bevel_w=0.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    city_obj = HF.new_bmesh_obj("Env_GoldenHourSkyline", bm, mats_glass + [mat_roof, mat_beacon], col, smooth=False)

    # Soft Alpha-Feathered Translucent Sunset Mist Veil Layers (separating near/mid/far skyline depth — ZERO pancakes!)
    mist_specs = [
        ("Env_SunsetHaze_Near", (0.0, 48.0, 44.0), (190.0, 1.0, 74.0), (0.98, 0.56, 0.28), 0.09),
        ("Env_SunsetHaze_Mid", (0.0, 88.0, 56.0), (260.0, 1.0, 96.0), (0.96, 0.50, 0.24), 0.13),
        ("Env_SunsetHaze_Far", (0.0, 132.0, 70.0), (320.0, 1.0, 120.0), (0.94, 0.46, 0.22), 0.16),
        ("Env_ValleyMist_Low", (0.0, 24.0, 6.0), (240.0, 220.0, 1.0), (0.92, 0.52, 0.26), 0.14),
    ]
    mist_objs: list[bpy.types.Object] = []
    for m_name, loc, dims, rgb, op in mist_specs:
        bm_m = bmesh.new()
        if dims[1] < 2.0:
            # Vertical haze veil plane facing -Y
            hx, hz_v = dims[0] * 0.5, dims[2] * 0.5
            v0 = bm_m.verts.new((-hx, 0.0, -hz_v))
            v1 = bm_m.verts.new((+hx, 0.0, -hz_v))
            v2 = bm_m.verts.new((+hx, 0.0, +hz_v))
            v3 = bm_m.verts.new((-hx, 0.0, +hz_v))
        else:
            # Horizontal valley mist veil
            hx, hy_v = dims[0] * 0.5, dims[1] * 0.5
            v0 = bm_m.verts.new((-hx, -hy_v, 0.0))
            v1 = bm_m.verts.new((+hx, -hy_v, 0.0))
            v2 = bm_m.verts.new((+hx, +hy_v, 0.0))
            v3 = bm_m.verts.new((-hx, +hy_v, 0.0))
        bm_m.faces.new((v0, v1, v2, v3))
        mat_m = _make_sunset_mist_mat(f"Mat_{m_name}", rgb, opacity=op)
        mo = HF.new_bmesh_obj(m_name, bm_m, [mat_m], col, location=loc, smooth=False, no_shadow=True)
        mist_objs.append(mo)

    return [city_obj] + mist_objs


def build_environment(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Build moody golden-hour world, lighting, architectural skyline, soft mist & 18 m rooftop helipad."""
    _build_golden_hour_world()
    lights = _build_lighting(col)
    pad = _build_rooftop_helipad(col, total_frames)
    city = _build_skyline_and_mist(col)
    return {"lights": lights, "helipad": pad, "skyline": city}
