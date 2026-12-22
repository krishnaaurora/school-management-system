"""Bake a transparent tree from Poly Haven tree_small_02 in an empty Blender session."""
import bpy, math
from mathutils import Vector
from pathlib import Path
root = Path(__file__).resolve().parents[3]
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(root/'.cache/tree/oak.gltf'))
s.render.engine='CYCLES'
s.cycles.samples=6
s.cycles.max_bounces=2
s.cycles.use_denoising=True
s.cycles.device='CPU'
s.render.film_transparent=True
s.render.resolution_x=s.render.resolution_y=768
s.render.resolution_percentage=100
s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='AgX'
s.view_settings.exposure=1.6
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Sky')
s.world.color=(.62,.73,.87)
bpy.ops.object.light_add(type='SUN',location=(4,-4,8))
sun=bpy.context.object
sun.rotation_euler=Vector((.6,.4,-.82)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=4.5
sun.data.angle=.15
bpy.ops.object.camera_add()
s.camera=bpy.context.object
s.camera.data.type='ORTHO'
s.camera.data.ortho_scale=5.1
for i,angle in enumerate([-.94,.2]):
    target=Vector((.08,-.75,2.25))
    s.camera.location=target+Vector((10*math.cos(angle),10*math.sin(angle),.55))
    s.camera.rotation_euler=(target-s.camera.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(root/'.cache'/f'crown{i}.png')
    bpy.ops.render.render(write_still=True)
