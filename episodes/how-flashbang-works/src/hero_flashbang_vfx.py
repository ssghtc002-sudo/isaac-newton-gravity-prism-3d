"""hero_flashbang_vfx.py — 12-Port Feathered Incandescent Vent Jets, Mg-White Flash Core, Sparks & Smooth End Caps."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import flashbang_contract as C
import studio_animation as SA


def _bm_to_obj(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.update(); obj = bpy.data.objects.new(name, me); obj.location, obj.visible_shadow = loc, False
    if parent is not None: obj.parent = parent
    col.objects.link(obj); return obj


def _make_flame_plume_bm(seed: int, r0: float = 0.0044, r_max: float = 0.0195, length: float = 0.115, n_z: int = 24, n_a: int = 24) -> Any:
    """Violent wider-flaring feathered supersonic vent plume with turbulent Mach-diamond crown."""
    bm, rings = bmesh.new(), []
    for iz in range(n_z + 1):
        t = iz / n_z; z = t * length
        env = r0 + (r_max - r0) * (t ** 0.50) * (1.0 - 0.18 * (t ** 2.2))
        if t > 0.58:
            mt = (t - 0.58) / 0.42
            env += r_max * 0.34 * math.sin(math.pi * mt) * (1.0 - 0.28 * mt)
        if iz == n_z:
            env = r_max * 0.16
        row = []
        for ia in range(n_a):
            ang = 2.0 * math.pi * ia / n_a
            j1 = 0.26 * math.sin(ang * 3.0 + t * 13.0 + seed * 1.7) * math.cos(ang * 2.0 - t * 9.0 + seed)
            j2 = 0.15 * math.sin(ang * 5.0 - t * 18.0 + seed * 2.9)
            r = max(0.0010, env * (1.0 + (t ** 0.72) * (j1 + j2)))
            wob_x = 0.0032 * (t ** 1.25) * math.sin(t * 9.5 + seed * 2.1)
            wob_y = 0.0032 * (t ** 1.25) * math.cos(t * 8.0 + seed * 1.3)
            row.append(bm.verts.new((r * math.cos(ang) + wob_x, r * math.sin(ang) + wob_y, z)))
        rings.append(row)
    for iz in range(n_z):
        for ia in range(n_a):
            na = (ia + 1) % n_a
            bm.faces.new((rings[iz][ia], rings[iz][na], rings[iz + 1][na], rings[iz + 1][ia]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def build_beat4_post_smoke(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build ONE slender, graceful S-curve curling organic smoke wisp rising from the spent Beat-4 M84 (no V-fork!)."""
    bm, nz, na, rings = bmesh.new(), 32, 20, []
    r0, r1, ht, amp = 0.0045, 0.028, 0.44, 0.042
    for iz in range(nz + 1):
        t = iz / nz; z = t * ht
        rad = C.lerp(r0, r1, t ** 0.78) * (1.0 + 0.12 * math.sin(t * 10.0))
        cx = amp * math.sin(t * math.pi * 1.55 + 0.4) * (t ** 1.15)
        cy = 0.55 * amp * math.cos(t * math.pi * 1.35 + 1.1) * (t ** 1.2)
        rings.append([bm.verts.new((cx + rad * math.cos(2.0 * math.pi * ia / na), cy + rad * math.sin(2.0 * math.pi * ia / na), z)) for ia in range(na)])
    for iz in range(nz):
        for ia in range(na):
            na_n = (ia + 1) % na
            bm.faces.new((rings[iz][ia], rings[iz][na_n], rings[iz + 1][na_n], rings[iz + 1][ia]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    sm = _bm_to_obj("M84_PostBlast_Smoke_0", bm, mats["post_smoke"], col, loc=(C.M84_BEAT4_POS[0] - 0.004, C.M84_BEAT4_POS[1] + 0.002, C.M84_BEAT4_POS[2] + 0.016))
    for f in range(1651, C.TOTAL_FRAMES + 1, 12):
        u = (f - 1651.0) / 149.0
        sm.rotation_euler = Euler((0.0, 0.0, math.radians(24.0 * u)), "XYZ")
        sm.scale = (0.88 + 0.22 * u, 0.88 + 0.22 * u, 0.82 + 0.28 * u)
        sm.keyframe_insert("rotation_euler", frame=f); sm.keyframe_insert("scale", frame=f)
    SA.keyframe_visibility(sm, [(1651, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return [sm]


def _build_char_ear_ripples(col: Any, mats: dict[str, Any]) -> list[Any]:
    """3 ultra-thin concentric grazing-Fresnel acoustic pressure rings curving toward CHAR_EAR_R (f=1315..1430, zero tip clip!)."""
    waves: list[Any] = []
    ew_gain = mats["ear_wave_175db"].node_tree.nodes.get("EarWaveGain")
    for wi, rad in enumerate((0.042, 0.064, 0.088)):
        bm, nu, nv, grid = bmesh.new(), 28, 18, []
        for iv in range(nv + 1):
            th = C.lerp(-0.22 * math.pi, 0.22 * math.pi, iv / nv)
            row = []
            for iu in range(nu + 1):
                ph = C.lerp(-0.24 * math.pi, 0.24 * math.pi, iu / nu)
                x = rad * (math.cos(th) * math.cos(ph) - 1.0)
                y = rad * math.cos(th) * math.sin(ph)
                z = rad * math.sin(th)
                row.append(bm.verts.new((x, y, z)))
            grid.append(row)
        for iv in range(nv):
            for iu in range(nu):
                bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        wo = _bm_to_obj(f"Char_175dB_EarWave_{wi}", bm, mats["ear_wave_175db"], col, loc=(C.CHAR_EAR_R_POS[0] - 0.085, C.CHAR_EAR_R_POS[1], C.CHAR_EAR_R_POS[2]))
        wo.rotation_euler = Euler((0.0, 0.0, math.radians(-14.0)), "XYZ")
        for f in range(1315, 1431, 4):
            cyc = ((f - 1315 + wi * 12) % 36) / 35.0
            sc = 0.74 + 0.36 * cyc
            wo.location = (-0.188 + 0.056 * cyc, C.CHAR_EAR_R_POS[1] - 0.010 + 0.010 * cyc, C.CHAR_EAR_R_POS[2] + 0.002)
            wo.scale = (sc, sc, sc)
            wo.keyframe_insert("location", frame=f); wo.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(wo, [(1315, 1430)], total_frames=C.TOTAL_FRAMES)
        waves.append(wo)
    if ew_gain is not None:
        for f, gv in ((1, 0.0), (1314, 0.0), (1315, 0.90), (1378, 1.0), (1430, 0.86), (1431, 0.0), (C.TOTAL_FRAMES, 0.0)):
            ew_gain.outputs[0].default_value = float(gv); ew_gain.outputs[0].keyframe_insert("default_value", frame=f)
    return waves


def build_vent_jets_waves_sparks(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """12 violent feathered M84 port gas jets + clamped flash core + crisp sparks + subtle f=1378 ear ripples."""
    vfx_root = bpy.data.objects.new("Root_Flashbang_VFX", None); vfx_root.location = C.GRENADE_POS; col.objects.link(vfx_root)
    jets, sparks = [], []

    port_angles_deg = (15.0, 165.0, -25.0, -155.0)
    for ti, z_raw in enumerate(C.VENT_ROW_Z):
        z_off = min(float(z_raw), 0.022)
        for hi, base_deg in enumerate(port_angles_deg):
            idx_j = ti * 4 + hi
            yaw_jit = math.radians(8.0 * math.sin(idx_j * 2.37 + 0.5))
            pitch_jit = math.radians(9.0 * math.cos(idx_j * 1.91 + 0.9))
            ang = math.radians(base_deg) + yaw_jit
            dx, dy = math.cos(ang), math.sin(ang)
            j_len = C.lerp(0.075, 0.140, 0.5 + 0.5 * math.sin(idx_j * 1.73 + 0.4))
            j_rmax = C.lerp(0.0150, 0.0205, 0.5 + 0.5 * math.cos(idx_j * 2.11))
            bm = _make_flame_plume_bm(idx_j, r0=0.0044, r_max=j_rmax, length=j_len)
            obj = _bm_to_obj(f"M84_VentJet_{ti}_{hi}", bm, mats["vent_jet"], col, parent=vfx_root, loc=(dx * 0.0145, dy * 0.0145, z_off))
            d_vec = Vector((dx * math.cos(pitch_jit), dy * math.cos(pitch_jit), math.sin(pitch_jit))).normalized()
            obj.rotation_euler = d_vec.to_track_quat("Z", "Y").to_euler("XYZ"); jets.append(obj)

    vj_gain = mats["vent_jet"].node_tree.nodes.get("VentJetGain")
    for f in sorted(set([1, 801, 802, 806, 815, 835, 845, 870, 925, 965, 1005, 1033, 1034, C.TOTAL_FRAMES])):
        vs = C.vent_jet_scale(float(f))
        for idx, j in enumerate(jets):
            flk = 0.78 + 0.28 * abs(math.sin(f * 0.75 + idx * 1.27))
            w_sc = max(0.02, 0.78 + 0.30 * vs)
            j.scale = (w_sc, w_sc, max(0.01, vs * flk)); j.keyframe_insert("scale", frame=f)
        if vj_gain is not None: vj_gain.outputs[0].default_value = float(1.05 * vs if (802 <= f <= 1033) else 0.0); vj_gain.outputs[0].keyframe_insert("default_value", frame=f)
    for j in jets: SA.keyframe_visibility(j, [(802, 1033)], total_frames=C.TOTAL_FRAMES)

    # Tight clamped AgX flash core hugging the M84 vent ports (grenade body stays 100% readable at f=845!)
    bm_fl = bmesh.new(); bmesh.ops.create_icosphere(bm_fl, subdivisions=4, radius=0.016)
    for v in bm_fl.verts:
        v.co *= 1.0 + 0.16 * math.sin(v.co.x * 260.0 + v.co.z * 210.0) * math.cos(v.co.y * 230.0)
    b_flash = _bm_to_obj("M84_Blast_CentralFlash", bm_fl, mats["blast_flash"], col, parent=vfx_root)
    bf_gain = mats["blast_flash"].node_tree.nodes.get("BlastFlashGain")
    for f, sc, gn in ((1, 0.01, 0.0), (801, 0.01, 0.0), (802, 1.05, 0.92), (806, 1.15, 0.96), (820, 1.00, 0.82), (845, 0.92, 0.72), (875, 0.72, 0.45), (915, 0.38, 0.14), (955, 0.08, 0.0), (C.TOTAL_FRAMES, 0.01, 0.0)):
        b_flash.scale = (sc, sc, sc * 1.40); b_flash.keyframe_insert("scale", frame=f)
        if bf_gain is not None: bf_gain.outputs[0].default_value = float(gn); bf_gain.outputs[0].keyframe_insert("default_value", frame=f)
    SA.keyframe_visibility(b_flash, [(802, 955)], total_frames=C.TOTAL_FRAMES)

    for si in range(16):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0012)
        sp = _bm_to_obj(f"M84_FuseSpark_{si:02d}", bm, mats["fuse_spark"], col, parent=vfx_root); sparks.append(sp)
        ang = si * 2.39996; vx, vy, vz = 0.016 * math.cos(ang), -0.018 - 0.012 * abs(math.sin(ang)), 0.014 * math.sin(si * 1.7)
        for f in range(220, 380, 4):
            cyc = ((f - 220 + si * 3) % 16) / 15.0; ez = C.fuse_ember_z(float(f)) - C.GRENADE_POS[2]; sc = max(0.05, 1.0 - cyc)
            sp.location, sp.scale = (vx * cyc, -0.002 + vy * cyc, ez + vz * cyc - 0.018 * cyc * cyc), (sc, sc * 2.2, sc)
            sp.keyframe_insert("location", frame=f); sp.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(sp, [(220, 378)], total_frames=C.TOTAL_FRAMES)
    for bi in range(56):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.00105)
        bs = _bm_to_obj(f"M84_BlastSpark_{bi:02d}", bm, mats["fuse_spark"], col, parent=vfx_root); sparks.append(bs)
        row_i = bi % 3; z0 = min(float(C.VENT_ROW_Z[row_i]), 0.0215)
        ang = math.radians(port_angles_deg[bi % 4] + ((bi // 4) - 6.5) * 6.4); dx, dy = math.cos(ang), math.sin(ang)
        z_vel = 0.056 * math.sin(bi * 1.73 + 0.4)
        bs.rotation_euler = Vector((dx, dy, 0.24 * math.sin(bi * 1.73 + 0.4))).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
        for f in range(802, 1022, 4):
            cyc = ((f - 802 + bi * 3) % 20) / 19.0; dist = 0.022 + (0.18 + 0.11 * (bi % 3)) * cyc; sc = max(0.10, 1.25 - cyc)
            bs.location = (dx * dist, dy * dist, z0 + z_vel * cyc - 0.030 * cyc * cyc)
            bs.scale = (sc * 0.68, sc * 0.68, sc * 7.6)
            bs.keyframe_insert("location", frame=f); bs.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(bs, [(802, 1020)], total_frames=C.TOTAL_FRAMES)

    char_ear_waves = _build_char_ear_ripples(col, mats)
    return {"root": vfx_root, "vent_jets": jets, "sound_waves": [], "ear_waves": [], "char_ear_waves": char_ear_waves, "char_eye_beams": [], "sparks": sparks, "blast_flash": b_flash}


def build_smooth_caps_and_fasteners(root: Any, col: Any, mats: dict[str, Any]) -> list[Any]:
    """Smooth 56-seg beveled cylinder end caps (bevel 0.8mm, segs=3) + machined hex fasteners & collar seam."""
    objs: list[Any] = []
    for tag, zc in (("Top", 0.0445), ("Bot", -0.0445)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=56, radius1=0.0218, radius2=0.0218, depth=0.0075, matrix=Matrix.Translation((0.0, 0.0, zc)))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0008, segments=3, affect="EDGES")
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        obj = _bm_to_obj(f"M84_SmoothCap_{tag}", bm, mats["m84_steel"], col, parent=root)
        obj.visible_shadow = True
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT"); mod.use_edge_angle, mod.split_angle = True, math.radians(34.0)
        objs.append(obj)
    bm_f = bmesh.new()
    for zc in (0.0412, -0.0412):
        for fi in range(6):
            ang = math.radians(30.0 + fi * 60.0)
            m_pos = Matrix.Translation((0.0216 * math.cos(ang), 0.0216 * math.sin(ang), zc)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(math.radians(90.0), 4, "Y")
            bmesh.ops.create_cone(bm_f, cap_ends=True, cap_tris=False, segments=6, radius1=0.0014, radius2=0.0014, depth=0.0014, matrix=m_pos)
    bmesh.ops.recalc_face_normals(bm_f, faces=list(bm_f.faces))
    f_obj = _bm_to_obj("M84_Collar_Fasteners", bm_f, mats["m84_cut"], col, parent=root)
    f_obj.visible_shadow = True
    objs.append(f_obj)
    return objs
