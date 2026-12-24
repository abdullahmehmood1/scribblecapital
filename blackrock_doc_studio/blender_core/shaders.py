"""
"Paper Billions" 2.5D/3D Cel-Shaded Shader & Visual Effects Pipeline (`shaders.py`).

Implements:
  - Stepped 2–3 tone Cel-Shaded Toon BSDF (`Diffuse BSDF -> Shader to RGB -> Constant ColorRamp`
    for EEVEE + parallel stepped NPR `Toon BSDF` output for Cycles compatibility!)
  - Subtle procedural paper/ink grain bump
  - Inverted-hull `Solidify` crisp `#111318` ink-black outlines + optional Grease Pencil Line Art
  - Wet-floor reflective shaders, volumetric light shafts, emission tickers, and 3D particles
    (floating cash bills, rain streaks, glowing cyan data orbs, paycheck envelopes, sparks).
"""

import math
import random
import bpy
import bmesh
from mathutils import Euler, Vector


def hex_to_linear(hex_code: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = hex_code.lstrip("#")
    srgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (lin[0], lin[1], lin[2], alpha)


def _scale_rgba(rgba: tuple[float, float, float, float], factor: float, warm_shift: float = 0.0) -> tuple:
    return (
        min(1.0, rgba[0] * factor + warm_shift),
        min(1.0, rgba[1] * factor + warm_shift * 0.82),
        min(1.0, rgba[2] * factor + warm_shift * 0.45),
        rgba[3],
    )


def get_ink_outline_material(ink_hex: str = "#111318") -> bpy.types.Material:
    """Backface-culled unlit ink material that works identically in EEVEE and Cycles."""
    mat_name = f"PB_InkOutline_{ink_hex.lstrip('#')}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    if hasattr(mat, "use_backface_culling_shadow"):
        mat.use_backface_culling_shadow = True

    ink_col = hex_to_linear(ink_hex)
    mat.diffuse_color = ink_col

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    geom = nodes.new("ShaderNodeNewGeometry")
    emis = nodes.new("ShaderNodeEmission")
    emis.inputs["Color"].default_value = ink_col
    emis.inputs["Strength"].default_value = 1.0
    transp = nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nodes.new("ShaderNodeMixShader")

    # In inverted-hull solidify, outward faces are backfacing from camera's normal perspective:
    # For EEVEE `use_backface_culling` culls front faces of flipped normals; for Cycles we mix via Backfacing
    links.new(geom.outputs["Backfacing"], mix_sh.inputs["Fac"])
    links.new(emis.outputs["Emission"], mix_sh.inputs[1])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[2])

    out_eevee = nodes.new("ShaderNodeOutputMaterial")
    out_eevee.target = "EEVEE"
    out.target = "CYCLES"
    links.new(emis.outputs["Emission"], out_eevee.inputs["Surface"])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_cel_material(
    name: str,
    base_hex: str,
    shadow_factor: float = 0.36,
    highlight_boost: float = 1.24,
    paper_grain: float = 0.08,
    rim_hex: str | None = None,
) -> bpy.types.Material:
    """
    Signature 'Paper Billions' 3-tone stepped cel shader with procedural paper grain bump.
    Wires both EEVEE (`Diffuse BSDF -> Shader to RGB -> Constant ColorRamp`) and
    Cycles (`Toon BSDF` + Fresnel ink rim) outputs cleanly.
    """
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    base = hex_to_linear(base_hex)
    shadow_col = _scale_rgba(base, shadow_factor)
    mid_col = base
    hi_col = _scale_rgba(base, highlight_boost, warm_shift=0.04)
    mat.diffuse_color = base

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    # Procedural paper/ink micro-bump shared by both targets
    tc = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 46.0
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.65
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = paper_grain
    bump.inputs["Distance"].default_value = 0.015
    links.new(tc.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])

    # --- TARGET 1: EEVEE Authentic Shader-to-RGB Constant 3-Tone Cel Ramp ---
    diff = nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    links.new(bump.outputs["Normal"], diff.inputs["Normal"])

    s2rgb = nodes.new("ShaderNodeShaderToRGB")
    links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    el0 = ramp.color_ramp.elements[0]
    el0.position = 0.0
    el0.color = shadow_col
    el1 = ramp.color_ramp.elements[1]
    el1.position = 0.24
    el1.color = mid_col
    el2 = ramp.color_ramp.elements.new(0.68)
    el2.color = hi_col
    links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])

    # Optional crisp rim highlight
    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.22
    rim_ramp = nodes.new("ShaderNodeValToRGB")
    rim_ramp.color_ramp.interpolation = "CONSTANT"
    rim_ramp.color_ramp.elements[0].position = 0.0
    rim_ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    rim_ramp.color_ramp.elements[1].position = 0.72
    rim_ramp.color_ramp.elements[1].color = hex_to_linear(rim_hex) if rim_hex else _scale_rgba(hi_col, 1.15, 0.06)
    links.new(lw.outputs["Facing"], rim_ramp.inputs["Fac"])

    mix_rim = nodes.new("ShaderNodeMixRGB")
    mix_rim.blend_type = "SCREEN"
    mix_rim.inputs["Fac"].default_value = 0.45 if rim_hex else 0.18
    links.new(ramp.outputs["Color"], mix_rim.inputs["Color1"])
    links.new(rim_ramp.outputs["Color"], mix_rim.inputs["Color2"])

    eevee_emis = nodes.new("ShaderNodeEmission")
    eevee_emis.inputs["Strength"].default_value = 1.0
    links.new(mix_rim.outputs["Color"], eevee_emis.inputs["Color"])

    out_eevee = nodes.new("ShaderNodeOutputMaterial")
    out_eevee.target = "EEVEE"
    links.new(eevee_emis.outputs["Emission"], out_eevee.inputs["Surface"])

    # --- TARGET 2: CYCLES Parallel Stepped Toon BSDF Fallback ---
    toon_mid = nodes.new("ShaderNodeBsdfToon")
    toon_mid.component = "DIFFUSE"
    toon_mid.inputs["Color"].default_value = hi_col
    toon_mid.inputs["Size"].default_value = 0.62
    toon_mid.inputs["Smooth"].default_value = 0.03
    links.new(bump.outputs["Normal"], toon_mid.inputs["Normal"])

    amb_emis = nodes.new("ShaderNodeEmission")
    amb_emis.inputs["Color"].default_value = shadow_col
    amb_emis.inputs["Strength"].default_value = 0.55

    add_sh = nodes.new("ShaderNodeAddShader")
    links.new(toon_mid.outputs["BSDF"], add_sh.inputs[0])
    links.new(amb_emis.outputs["Emission"], add_sh.inputs[1])

    out_cycles = nodes.new("ShaderNodeOutputMaterial")
    out_cycles.target = "CYCLES"
    links.new(add_sh.outputs["Shader"], out_cycles.inputs["Surface"])

    return mat


def make_emission_material(name: str, hex_color: str, strength: float = 4.5) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    col = hex_to_linear(hex_color)
    mat.diffuse_color = col
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emis = nodes.new("ShaderNodeEmission")
    emis.inputs["Color"].default_value = col
    emis.inputs["Strength"].default_value = strength
    links.new(emis.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_wet_floor_material(name: str, base_hex: str = "#141B29") -> bpy.types.Material:
    """Stylized rain-slicked Wall Street / studio floor with puddle roughness patches."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    col = hex_to_linear(base_hex)
    mat.diffuse_color = col

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Metallic"].default_value = 0.25

    tc = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 5.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = (0.06, 0.06, 0.06, 1.0)  # Mirror-wet puddle
    ramp.color_ramp.elements[1].position = 0.58
    ramp.color_ramp.elements[1].color = (0.48, 0.48, 0.48, 1.0)  # Damp asphalt/slate

    links.new(tc.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def apply_ink_outline(obj: bpy.types.Object, thickness: float = 0.014, ink_hex: str = "#111318") -> None:
    if obj.type != "MESH" or obj.data is None:
        return
    ink_mat = get_ink_outline_material(ink_hex)
    mat_names = [m.name for m in obj.data.materials if m is not None]
    if ink_mat.name not in mat_names:
        obj.data.materials.append(ink_mat)
    offset_idx = len(obj.data.materials) - 1

    mod = obj.modifiers.get("PB_InkOutline") or obj.modifiers.new("PB_InkOutline", "SOLIDIFY")
    mod.thickness = -abs(thickness)
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = offset_idx


def add_scene_grease_pencil_lineart(camera_obj: bpy.types.Object, thickness: int = 16) -> bpy.types.Object | None:
    """Adds a Grease Pencil Line Art modifier targeting the active scene collection when supported."""
    try:
        bpy.ops.object.gpencil_add(type="EMPTY", location=(0, 0, 0))
        gp_obj = bpy.context.active_object
        gp_obj.name = "PB_GreasePencil_LineArt"
        mod = gp_obj.grease_pencil_modifiers.new("LineArt", "GP_LINEART")
        mod.source_type = "SCENE"
        if gp_obj.data.layers:
            mod.target_layer = gp_obj.data.layers[0].info
        if gp_obj.data.materials:
            mod.target_material = gp_obj.data.materials[0]
        mod.thickness = thickness
        if hasattr(bpy.context.scene, "camera") and camera_obj is not None:
            bpy.context.scene.camera = camera_obj
        return gp_obj
    except Exception:
        return None


def set_stylized_world(top_hex: str = "#1C2536", bottom_hex: str = "#0E131D", strength: float = 0.85) -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("PB_World")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = hex_to_linear(bottom_hex)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = hex_to_linear(top_hex)

    links.new(tc.outputs["Window"], sep.inputs["Vector"])
    links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bg.inputs["Color"])
    links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_three_point_cel_lighting(
    key_hex: str = "#FFF6E5",
    rim_hex: str = "#00D4FF",
    key_energy: float = 3.2,
    rim_energy: float = 2.0,
) -> list[bpy.types.Object]:
    lights = []
    specs = [
        ("PB_KeySun", "SUN", (-3.5, -4.5, 6.5), (math.radians(48), math.radians(-18), math.radians(-32)), key_energy, key_hex),
        ("PB_RimSun", "SUN", (4.0, 4.5, 5.0), (math.radians(55), math.radians(15), math.radians(145)), rim_energy, rim_hex),
        ("PB_FillSun", "SUN", (3.5, -3.5, 3.0), (math.radians(65), 0.0, math.radians(42)), key_energy * 0.35, "#CBD5E1"),
    ]
    for lname, ltype, loc, rot, energy, hcol in specs:
        ldata = bpy.data.lights.new(lname, type=ltype)
        ldata.energy = energy
        c = hex_to_linear(hcol)
        ldata.color = (c[0], c[1], c[2])
        lobj = bpy.data.objects.new(lname, ldata)
        lobj.location = Vector(loc)
        lobj.rotation_euler = Euler(rot, "XYZ")
        bpy.context.scene.collection.objects.link(lobj)
        lights.append(lobj)
    return lights


def spawn_particle_field(
    kind: str,
    count: int,
    center: tuple[float, float, float],
    span: tuple[float, float, float],
    frame_start: int,
    frame_end: int,
    seed: int = 42,
) -> bpy.types.Object:
    """
    Deterministic keyframed 3D particle system (floating cash bills, rain streaks,
    glowing data orbs, golden paycheck envelopes, sparks).
    """
    rng = random.Random(seed)
    hub = bpy.data.objects.new(f"Particles_{kind}", None)
    bpy.context.scene.collection.objects.link(hub)

    if kind == "rain_streaks":
        mat = make_emission_material("PB_RainStreakMat", "#93C5FD", strength=1.8)
        sc = (0.008, 0.008, 0.22)
    elif kind == "floating_cash":
        mat = make_cel_material("PB_CashBillMat", "#1C7C54")
        sc = (0.14, 0.07, 0.008)
    elif kind == "paycheck_envelopes":
        mat = make_emission_material("PB_PaycheckGoldMat", "#E6B325", strength=3.2)
        sc = (0.13, 0.08, 0.014)
    elif kind == "crimson_loss_bills":
        mat = make_emission_material("PB_LossBillMat", "#D9383A", strength=2.6)
        sc = (0.14, 0.07, 0.008)
    else:  # cyan_data_orbs
        mat = make_emission_material("PB_DataOrbMat", "#00D4FF", strength=4.5)
        sc = (0.055, 0.055, 0.055)

    base_mesh = bpy.data.meshes.new(f"ParticleMesh_{kind}")
    bm = bmesh.new()
    if "orbs" in kind:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    else:
        bmesh.ops.create_cube(bm, size=2.0)
    for v in bm.verts:
        v.co.x *= sc[0]
        v.co.y *= sc[1]
        v.co.z *= sc[2]
    bm.to_mesh(base_mesh)
    bm.free()
    base_mesh.materials.append(mat)

    for i in range(count):
        px = center[0] + rng.uniform(-span[0], span[0])
        py = center[1] + rng.uniform(-span[1], span[1])
        pz = center[2] + rng.uniform(-span[2], span[2])

        p_obj = bpy.data.objects.new(f"{kind}_{i}", base_mesh)
        p_obj.parent = hub
        bpy.context.scene.collection.objects.link(p_obj)

        p_obj.location = Vector((px, py, pz))
        p_obj.rotation_euler = Euler((rng.uniform(0, 1.2), rng.uniform(0, 1.2), rng.uniform(0, 3.14)), "XYZ")
        p_obj.keyframe_insert(data_path="location", frame=frame_start)
        p_obj.keyframe_insert(data_path="rotation_euler", frame=frame_start)

        if kind == "rain_streaks":
            end_loc = (px - 0.35, py, pz - rng.uniform(3.2, 5.5))
            end_rot = p_obj.rotation_euler
        elif kind == "paycheck_envelopes":
            # Spiral inward toward gravity well center
            ang = math.atan2(py - center[1], px - center[0]) + 1.85
            rad = max(0.45, math.hypot(px - center[0], py - center[1]) * 0.35)
            end_loc = (center[0] + rad * math.cos(ang), center[1] + rad * math.sin(ang), center[2] + (pz - center[2]) * 0.3)
            end_rot = Euler((0.4, 0.3, ang), "XYZ")
        else:
            dz = -rng.uniform(1.2, 2.6) if "cash" in kind or "bills" in kind else rng.uniform(-0.6, 0.9)
            end_loc = (px + rng.uniform(-0.6, 0.6), py + rng.uniform(-0.5, 0.5), pz + dz)
            end_rot = Euler((rng.uniform(1.5, 4.0), rng.uniform(1.0, 3.5), rng.uniform(0, 6.28)), "XYZ")

        p_obj.location = Vector(end_loc)
        p_obj.rotation_euler = end_rot
        p_obj.keyframe_insert(data_path="location", frame=frame_end)
        p_obj.keyframe_insert(data_path="rotation_euler", frame=frame_end)

    return hub
