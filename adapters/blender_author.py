"""Blender-side authoring of editable layered, skinned game characters."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

source, output = map(Path, sys.argv[sys.argv.index("--")+1:])
spec = json.loads(source.read_text())
units = 0.01
fps = 60


def local_matrix(position, rotation):
    return (Matrix.Translation((position[0]*units, -position[1]*units, 0))
            @ Matrix.Rotation(-rotation, 4, "Z"))


def sample(keys, time, default):
    if not keys:
        return default
    if time <= keys[0][0]:
        return keys[0][1]
    for (left, a), (right, b) in zip(keys, keys[1:]):
        if time <= right:
            u = (time-left)/(right-left)
            if isinstance(a, list):
                return [x+(y-x)*u for x,y in zip(a,b)]
            return a+(b-a)*u
    return keys[-1][1]


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = fps
armature = bpy.data.armatures.new("Character skeleton")
rig = bpy.data.objects.new("Character skeleton", armature)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
rig.show_in_front = True
bpy.ops.object.mode_set(mode="EDIT")
rest_local = {}
rest_world = {}
for entry in spec["bones"]:
    name = entry["name"]
    parent = entry.get("parent")
    local = local_matrix(entry["position"], entry.get("rotation",0))
    world = rest_world[parent] @ local if parent else local
    rest_local[name] = local
    rest_world[name] = world
    bone = armature.edit_bones.new(name)
    bone.head = (0,0,0)
    bone.tail = (0,.20,0)
    if parent:
        bone.parent = armature.edit_bones[parent]
    bone.matrix = world
    child_distances = [math.hypot(*child["position"])*units for child in spec["bones"] if child.get("parent")==name]
    bone.length = max(.04, max(child_distances,default=.12))
bpy.ops.object.mode_set(mode="OBJECT")

for order, part in enumerate(spec["attachments"]):
    points = [(v["position"][0]*units, -v["position"][1]*units, order*.015) for v in part["vertices"]]
    mesh = bpy.data.meshes.new(part["name"])
    # Input winding follows screen coordinates; convert it to front-facing Blender XY.
    triangles=[]
    for triangle in part["triangles"]:
        a,b,c = (points[i] for i in triangle)
        area=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        triangles.append(triangle if area>0 else list(reversed(triangle)))
    mesh.from_pydata(points,[],triangles)
    mesh.update()
    obj = bpy.data.objects.new(part["name"],mesh)
    scene.collection.objects.link(obj)
    obj.parent = rig
    uv = mesh.uv_layers.new(name="Art UV")
    for loop in mesh.loops:
        u,v = part["vertices"][loop.vertex_index]["uv"]
        uv.data[loop.index].uv = (u,1-v)
    groups = {}
    for index, vertex in enumerate(part["vertices"]):
        for name, weight in vertex["weights"].items():
            if name not in groups:
                groups[name]=obj.vertex_groups.new(name=name)
            groups[name].add([index],weight,"REPLACE")
    modifier=obj.modifiers.new("Skin","ARMATURE")
    modifier.object=rig
    image=bpy.data.images.load(str(source.parent/part["image"]),check_existing=True)
    image.pack()
    material=bpy.data.materials.new(part["name"]+" painted material")
    material.use_nodes=True
    material.surface_render_method="DITHERED"
    nodes=material.node_tree.nodes
    shader=nodes.get("Principled BSDF")
    texture=nodes.new("ShaderNodeTexImage")
    texture.image=image
    links=material.node_tree.links
    links.new(texture.outputs["Color"],shader.inputs["Base Color"])
    links.new(texture.outputs["Color"],shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value=1
    links.new(texture.outputs["Alpha"],shader.inputs["Alpha"])
    shader.inputs["Roughness"].default_value=1
    mesh.materials.append(material)

rig.animation_data_create()
actions=[]
for name, clip in spec["clips"].items():
    action=bpy.data.actions.new(name)
    rig.animation_data.action=action
    for entry in spec["bones"]:
        bone=rig.pose.bones[entry["name"]]
        bone.rotation_mode="QUATERNION"
        track=clip["tracks"].get(entry["name"],{})
        times={0,clip["duration"]}
        for keys in track.values():
            times.update(key[0] for key in keys)
        for time in sorted(times):
            position=sample(track.get("position"),time,entry["position"])
            rotation=sample(track.get("rotation"),time,entry.get("rotation",0))
            basis=rest_local[entry["name"]].inverted() @ local_matrix(position,rotation)
            bone.location,bone.rotation_quaternion,bone.scale=basis.decompose()
            frame=1+time*fps
            bone.keyframe_insert(data_path="location",frame=frame,group=bone.name)
            bone.keyframe_insert(data_path="rotation_quaternion",frame=frame,group=bone.name)
            bone.keyframe_insert(data_path="scale",frame=frame,group=bone.name)
    # Each slot's keyframes are editable Bezier curves in the Graph Editor.
    for layer in action.layers:
        for strip in layer.strips:
            for channelbag in strip.channelbags:
                for curve in channelbag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation="BEZIER"
                        key.handle_left_type="AUTO_CLAMPED"
                        key.handle_right_type="AUTO_CLAMPED"
    for event in clip.get("events",[]):
        marker=action.pose_markers.new(event["name"])
        marker.frame=round(1+event["time"]*fps)
    actions.append(action)
    rig.animation_data.action=None
    track=rig.animation_data.nla_tracks.new()
    track.name=name
    track.strips.new(name,1,action)
    track.mute=True

scene.frame_start=1
scene.frame_end=round(1+max(c["duration"] for c in spec["clips"].values())*fps)
rig.animation_data.action=actions[0]
scene.frame_set(1)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(output/"character.blend"))
bpy.ops.export_scene.gltf(filepath=str(output/"character.glb"),export_format="GLB",
                          export_animations=True,export_skins=True,export_morph=True,
                          export_animation_mode="ACTIONS",export_force_sampling=True)
# Render a real authored pose for review with an orthographic camera. Use CPU Cycles.
camera_data=bpy.data.cameras.new("Review camera")
camera=bpy.data.objects.new("Review camera",camera_data)
scene.collection.objects.link(camera)
scene.camera=camera
points=[v["position"] for part in spec["attachments"] for v in part["vertices"]]
xs=[p[0]*units for p in points]
ys=[-p[1]*units for p in points]
camera.location=((min(xs)+max(xs))/2,(min(ys)+max(ys))/2,10)
camera_data.type="ORTHO"
camera_data.ortho_scale=max(max(xs)-min(xs),max(ys)-min(ys),.5)*1.6
camera_data.lens=50
scene.render.engine="CYCLES"
scene.cycles.samples=16
scene.cycles.device="CPU"
scene.render.resolution_x=540
scene.render.resolution_y=540
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.view_settings.view_transform="Standard"
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGBA"
scene.render.filepath=str(output/"character-preview.png")
scene.frame_set(round(1+spec["clips"][actions[0].name]["duration"]*fps/2))
bpy.ops.render.render(write_still=True)
