"""Bake the three near-tree prototypes at three elevations in one CPU render."""
import math
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

cache = Path(__file__).resolve().parents[3] / '.cache'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(cache/'trees.glb'))
pitch = 1.32
for column in range(3):
    parts = [bpy.data.objects[key+str(column)] for key in ('Bark','Crown')]
    for part in parts:
        part.hide_render = True
        for row, elevation in enumerate((0, 37, 75)):
            obj = part.copy()
            obj.hide_render = False
            scene.collection.objects.link(obj)
            obj.matrix_world = (
                Matrix.Translation(((column-1)*pitch, (row-1)*pitch, 0))
                @ Matrix.Rotation(math.radians(elevation-90), 4, 'X')
                @ Matrix.Rotation(column*2.4, 4, 'Z')
                @ Matrix.Translation((0,0,-.52))
                @ part.matrix_world)
scene.render.engine = 'CYCLES'
scene.cycles.samples = 5
scene.cycles.max_bounces = 2
scene.cycles.transparent_max_bounces = 32
scene.cycles.use_denoising = True
scene.cycles.device = 'CPU'
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = 768
scene.render.resolution_percentage = 100
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = 1.05
scene.world = bpy.data.worlds.new('Sky')
scene.world.color = (.87,1.04,1.18)
bpy.ops.object.light_add(type='SUN')
sun = bpy.context.object
sun.rotation_euler = Vector((.56,-.74,-.68)).to_track_quat('-Z','Y').to_euler()
sun.data.energy = 5
sun.data.color = (1,.91,.69)
sun.data.angle = .20
bpy.ops.object.camera_add(location=(0,0,6))
scene.camera = bpy.context.object
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 3*pitch
scene.render.filepath = str(cache/'woodland.png')
bpy.ops.render.render(write_still=True)
