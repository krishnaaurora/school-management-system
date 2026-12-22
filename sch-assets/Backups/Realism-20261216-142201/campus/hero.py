"""Apply to a copy of Greenfield-Dehradun.blend. Keep all scene geometry in place."""
import bpy
from mathutils import Vector

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 48
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = .035
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.render.resolution_x = 1920
scene.render.resolution_y = 1072
scene.render.resolution_percentage = 100
scene.camera = scene.objects['Hero']
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = .18
sun = scene.objects['Evening']
sun.rotation_euler = Vector((1, .42, -.45)).to_track_quat('-Z', 'Y').to_euler()
sun.data.angle = .046
sun.data.energy = 6.3
sun.data.color = (1, .735, .43)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .65

for m in bpy.data.materials:
    if not m.node_tree:
        continue
    t = m.node_tree
    b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b:
        continue
    def node(kind):
        return t.nodes.new('ShaderNode' + kind)
    def link(src, out, dst, inp):
        t.links.new(src.outputs[out], dst.inputs[inp])

    if m.name in ('Meadow', 'Smoked brick', 'Fired clay', 'Board formed concrete',
                  'Oiled oak', 'Mineral roof', 'Sandstone', 'Asphalt'):
        # Box-projected meshes have no consistent tangent frame. Derive relief
        # from the luminance of the projected albedo instead of a UV normal map.
        images = [n for n in t.nodes if n.type == 'TEX_IMAGE']
        albedo = next(n for n in images if n.image.colorspace_settings.name != 'Non-Color')
        bump = node('Bump')
        bump.inputs['Strength'].default_value = .39
        bump.inputs['Distance'].default_value = .035 if 'brick' in m.name else .016
        link(albedo, 0, bump, 'Height')
        link(bump, 0, b, 'Normal')
        variation = node('TexNoise')
        variation.inputs['Scale'].default_value = .155 if m.name == 'Meadow' else .65
        variation.inputs['Detail'].default_value = 5
        link(node('TexCoord'), 'Object', variation, 0)
        roughness = node('MapRange')
        roughness.inputs[3].default_value = .39 if m.name == 'Oiled oak' else .56
        roughness.inputs[4].default_value = .89
        link(variation, 0, roughness, 0)
        link(roughness, 0, b, 'Roughness')
        mix = next(n for n in t.nodes if n.type == 'MIX_RGB')
        if m.name == 'Smoked brick':
            mix.inputs[2].default_value = (.83, 1.17, 1.65, 1)
        if m.name == 'Meadow':
            mix.inputs[2].default_value = (.49, 1.15, .26, 1)
            mod = node('MixRGB')
            mod.blend_type = 'MULTIPLY'
            mod.inputs[0].default_value = .48
            link(mix, 0, mod, 1)
            link(variation, 0, mod, 2)
            link(mod, 0, b, 'Base Color')
    if m.name in ('Solar glass','Atrium glass','Low iron glazing'):
        b.inputs['IOR'].default_value = 1.51
        b.inputs['Coat Weight'].default_value = .53
        b.inputs['Roughness'].default_value = .085
        b.inputs['Metallic'].default_value = .12
    if m.name.startswith(('Leaf ', 'tree_small_02_leaves','November')):
        scatter = node('BsdfTranslucent')
        mix = node('MixShader')
        color = b.inputs['Base Color']
        if color.is_linked:
            t.links.new(color.links[0].from_socket, scatter.inputs[0])
        else:
            scatter.inputs[0].default_value = color.default_value
        mix.inputs[0].default_value = .19
        link(b, 0, mix, 1)
        link(scatter, 0, mix, 2)
        link(mix, 0, next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'), 0)
    if m.name in ('Granite mountains', 'Distant ridge', 'Forested ridge', 'Pasture'):
        ramp = next(n for n in t.nodes if n.type == 'VALTORGB')
        haze = node('MixRGB')
        haze.inputs[0].default_value = .32 if m.name == 'Distant ridge' else .17
        haze.inputs[2].default_value = (.42, .41, .39, 1)
        link(ramp, 0, haze, 1)
        link(haze, 0, b, 'Base Color')
len(scene.objects)
