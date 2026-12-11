"""Render the v0.1 catalog from Franklin scenes with Blender in background mode.

    blender -b -t 6 --python-exit-code 1 -P scripts/render-hwr.py -- SCENES OUTPUT [SLUG...]

Draft envelope styling is representational. It does not alter the device package.
"""

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import bpy
from mathutils import Euler, Vector

ANGLES = {
    "wren-4": (1.4, -2.2, 1.8),
    "pinion-mini": (1.3, -2.0, 1.8),
    "actuator-bench": (1.08, -2.0, 1.05),
    "shared-arm": (1.02, -2.4, 1.55),
    "wheeled-dog": (1.38, -2.1, 1.33),
    "dog-with-arm": (1.42, -2.2, 1.26),
    "centaur": (1.44, -2.4, 1.16),
    "humanoid": (1.32, -2.2, 0.79),
}


def channel(v):
    v /= 255
    return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4


@lru_cache
def finish(name, color, metallic=.22, roughness=.32):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    rgba = [channel(int(color[i:i+2], 16)) for i in (0, 2, 4)] + [1]
    shader.inputs["Base Color"].default_value = rgba
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    mat.diffuse_color = rgba
    return mat


def metal():
    return finish("Machined aluminium", "a8b4c2", .78, .28)


def graphite():
    return finish("Textured graphite", "202a38", .32, .34)


def enamel():
    return finish("Warm ceramic coating", "e5e4df", .22, .28)


def orange():
    return finish("Amber powdercoat", "f27c43", .23, .32)


def bevel(obj, width):
    mod = obj.modifiers.new("Presentation edge radii", "BEVEL")
    mod.width = width
    mod.segments = 3
    normal = obj.modifiers.new("Weighted surface normals", "WEIGHTED_NORMAL")
    normal.keep_sharp = True


def cube(name, location, size, rot, mat, radius):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    # Apply dimensions directly to mesh so bevel widths are in scene units.
    for vertex in obj.data.vertices:
        vertex.co = Vector([vertex.co[i] * size[i] for i in range(3)])
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    bevel(obj, radius)
    return obj


def short_cylinder(name, p, axis, radius, thickness, mat, vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=thickness, location=p)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = Vector(axis).to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    bevel(obj, min(radius * .08, thickness * .14, .012))
    return obj


def draft_geometry(part, p, size, rot):
    name = part["instance_id"]
    sx, sy, sz = size
    rotm = rot.to_matrix()

    def at(x, y, z):
        return p + rotm @ Vector((x, y, z))

    if "wheel_envelope" in name:
        axis = rotm @ Vector((0, 1, 0))
        r = sz/2
        short_cylinder("Molded wheel envelope", p, axis, r, sy, finish("Rubber", "151c25", .03, .59))
        for side in (-1, 1):
            for inset, radius, mat in [
                (.497, .73, metal()), (.527, .59, graphite()), (.56, .30, orange())
            ]:
                short_cylinder("Wheel face", at(0, side*sy*inset, 0), axis, r*radius, sy*.095, mat)
            for i in range(6):
                angle = i * math.tau/6
                short_cylinder("Wheel face detail", at(r*.47*math.cos(angle),side*sy*.572,r*.47*math.sin(angle)),
                               axis, r*.052, sy*.085, metal(), 12)
        return

    housing = any(word in name for word in
                  ("shoulder_pitch", "motor_", "hip_roll", "ankle_pitch", "wrist_pitch", "actuator_envelope"))
    structure = any(word in name for word in ("thigh", "shin", "shank", "forearm", "upper_arm_roll", "elbow_pitch"))
    cover = any(word in name for word in ("dog_chassis", "torso_spine", "pelvis", "sensor_head", "core_frame"))
    deco = any(word in name for word in ("camera", "bench", "tote_capture_tool", "test_lever"))
    if housing:
        axis = rotm @ Vector((0, 1, 0))
        r = min(sx,sz)*.49
        short_cylinder(name, p, axis, r, sy*.92, graphite())
        for side in (-1,1):
            short_cylinder("Recessed drive cap", at(0,sy*.445*side,0),axis,r*.80,sy*.08,metal())
            short_cylinder("Drive center",at(0,sy*.48*side,0),axis,r*.32,sy*.04,orange())
        return
    mat = orange() if deco or "control_stack" in name else (
        enamel() if cover or structure else graphite()
    )
    cube(name,p,size,rot,mat,min(size)*(.21 if cover else .12))
    if structure and sx >= sy*1.25:
        # Side panel breaks the silhouette without changing link envelope.
        width = min(sy,sz)*.13
        for sign in (-1,1):
            cube("Link side insert", at(0,sign*(sy*.455),0), (sx*.70,width,sz*.50),
                 rot,graphite(),width*.33)
    if name == "sensor_head":
        cube("Sensor face",at(sx*.455,0,0),(.09*sx,sy*.78,sz*.53),
             rot,graphite(),min(size)*.055)
        for y in (-sy*.19,sy*.19):
            short_cylinder("Optical envelope",at(sx*.50,y,0),rotm@Vector((1,0,0)),
                           min(sy,sz)*.13,sx*.024,finish("Optics", "587f92",.55,.13),24)
    if name == "dog_chassis":
        cube("Top access panel",at(-sx*.09,0,sz*.486),(sx*.68,sy*.69,sz*.053),
             rot,graphite(),sz*.023)
        for i in range(6):
            cube("Panel relief",at(sx*(.07+.043*i),0,sz*.516),
                 (sx*.012,sy*.40,sz*.008),rot,metal(),sz*.003)
        for x in (-sx*.375,sx*.21):
            for y in (-sy*.28,sy*.28):
                short_cylinder("Panel locator",at(x,y,sz*.519),
                               rotm@Vector((0,0,1)),sz*.045,sz*.015,metal(),12)
        for sign in (-1,1):
            cube("Chassis trim inset",at(0,sign*sy*.50,0),(sx*.68,sy*.032,sz*.32),
                 rot,graphite(),sz*.065)
            for x in (-sx*.15,sx*.15):
                cube("Side panel marker",at(x,sign*sy*.52,0),
                     (sx*.17,sy*.01,sz*.038),rot,orange(),sz*.01)
    if "thigh" in name or "shin" in name or "shank" in name:
        axis = rotm @ Vector((0,1,0))
        collar = min(sz,sy)*.43
        for sign in (-1,1):
            short_cylinder("Joint cover",at(-sx*.36,sy*.51*sign,0),
                           axis,collar,sy*.08,graphite(),36)
            short_cylinder("Joint cover center",at(-sx*.36,sy*.56*sign,0),
                           axis,collar*.46,sy*.037,orange(),24)
    if name == "base_plate":
        for x in (-sx*.45,sx*.45):
            for y in (-sy*.42,sy*.42):
                short_cylinder("Fixture plate locator",at(x,y,sz*.50),
                               rotm@Vector((0,0,1)),sz*.16,sz*.085,metal(),12)
    if "prop_reference" in name:
        bpy.context.object.data.materials[0] = finish("Rotor envelope", "45566b", .12, .37)


def area(name, position, target, power, size, color, size_y=None):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = color
    data.shape = "DISK" if size_y is None else "RECTANGLE"
    data.size = size
    if size_y is not None:
        data.size_y = size_y
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def render(src, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    finish.cache_clear()
    data = json.loads(src.read_text())
    bounds = data["bounds_m"]
    lo,hi = Vector(bounds["minimum"]),Vector(bounds["maximum"])
    center = (lo+hi)/2
    unit = 2.45/max(hi-lo)
    for part in data["objects"]:
        spec = part.get("envelope_transform")
        size = part.get("envelope_size_m")
        if spec and size and part.get("envelope_shape") == "box":
            p = (Vector(spec["position_m"])-center)*unit
            draft_geometry(part,p,Vector(size)*unit,Euler(spec["rotation_euler_xyz_rad"],"XYZ"))
            continue
        mesh = bpy.data.meshes.new(part["instance_id"])
        mesh.from_pydata([(Vector(v)-center)*unit for v in part["vertices"]], [], part["triangles"])
        mesh.update()
        obj = bpy.data.objects.new(part["instance_id"],mesh)
        bpy.context.collection.objects.link(obj)
        color = part["color_hex"].lstrip("#")
        mat = part.get("material","").lower()
        aluminium = any(s in mat for s in ("alumin", "steel", "copper", "brass"))
        if "carbon" in mat:
            obj.data.materials.append(finish("Carbon composite", "283243", .25, .33))
        else:
            obj.data.materials.append(finish(mat or color,color,.65 if aluminium else .16,.32))
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 1200,750
    scene.render.resolution_percentage = 100
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 18
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("Blue-grey studio ambient")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.22,.29,.42,1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .22
    scene.world = world
    scene.view_settings.view_transform = "AgX"
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    scene.camera = camera
    camera.data.type = "ORTHO"
    direction = Vector(ANGLES[src.stem]).normalized()
    camera.location = direction*8
    camera.rotation_euler = (-direction).to_track_quat("-Z","Y").to_euler()
    # Fit all model geometry, then shift camera target to center the actual silhouette.
    points = [obj.matrix_world @ Vector(v) for obj in scene.objects if obj.type=="MESH"
              for v in obj.bound_box]
    view_inv = camera.rotation_euler.to_matrix().transposed()
    coords = [view_inv @ p for p in points]
    minx,maxx = min(p.x for p in coords),max(p.x for p in coords)
    miny,maxy = min(p.y for p in coords),max(p.y for p in coords)
    offset = camera.rotation_euler.to_matrix() @ Vector(((minx+maxx)/2,(miny+maxy)/2,0))
    camera.location += offset
    camera.data.ortho_scale = max((maxx-minx)/.80, (maxy-miny)/.79 * 1.6)
    ground = (lo.z-center.z)*unit-.016
    cube("Cyclorama",(0,0,ground-.05),(200,200,.1),Euler(),finish("Neutral dark cyclorama","354254",.05,.52),.01)
    area("Large key", (1.8,-3.1,4.6), (0,0,0), 560,3.8,(1,.88,.78),2.6)
    area("Soft cool fill", (-3,-2,2.3), (0,0,0), 300,3.4,(.68,.82,1))
    area("Edge light", (-.6,3.4,3.8), (0,0,0), 780,3.4,(.82,.91,1),1.15)
    area("Floor sweep", (2.0,2.5,3.9),(0,1,ground),115,2.5,(1,.79,.64))
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    values = sys.argv[sys.argv.index("--")+1:]
    scenes, output = (Path(x).resolve() for x in values[:2])
    output.mkdir(parents=True,exist_ok=True)
    for slug in values[2:] or ANGLES:
        render(scenes/f"{slug}.json", output/f"{slug}.png")
