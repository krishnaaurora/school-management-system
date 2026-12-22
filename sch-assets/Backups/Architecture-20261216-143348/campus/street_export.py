"""Run in a fresh copy of Greenfield-City.blend after streets.py."""
import bpy, json
from pathlib import Path

cache = Path(bpy.data.filepath).parent/'.cache'
layers = json.loads((cache/'street-mesh.json').read_text())
collection = bpy.data.collections.new('33 | Dehradun street detail')
bpy.context.scene.collection.children.link(collection)
old=[o for c in bpy.data.collections if c.name.startswith('30 |') for o in c.objects
     if o.name.split('.')[0] in ('Car body','Car roof','Windscreen','Headlight','Tyre','Cap')]
assert sum(o.name.startswith('Car body') for o in old)==14
bpy.data.batch_remove(old)
bpy.ops.object.select_all(action='DESELECT')
for key, polygons in layers.items():
    name = 'Street '+key
    verts, faces, colors = [], [], []
    palette = {}
    for color, points in polygons:
        if color not in palette:
            palette[color] = tuple((v/255)**2.2 for v in bytes.fromhex(color))+(1,)
        faces.append(tuple(range(len(verts),len(verts)+len(points))))
        verts.extend(points)
        colors.extend([palette[color]]*len(points))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    obj.select_set(not key.startswith('Campus '))
    attr=mesh.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
    attr.data.foreach_set('color',[v for c in colors for v in c])
    mat = bpy.data.materials.new(name)
    mesh.materials.append(mat)
    mat.use_nodes=True
    nt=mat.node_tree
    bsdf=nt.nodes.get('Principled BSDF')
    if key in ('Road','Pavers'):
        texture = nt.nodes.new('ShaderNodeTexImage')
        asset = 'clean_asphalt' if key=='Road' else 'rectangular_paving'
        texture.image=bpy.data.images.load(str(cache.parent/'school-management-system/frontend/public/landscape'/(asset+'.jpg')))
        texture.image.pack()
        uv=mesh.uv_layers.new()
        for loop in mesh.loops:
            x,y,_=verts[loop.vertex_index]
            uv.data[loop.index].uv=(x/5,y/5)
        nt.links.new(texture.outputs[0],bsdf.inputs[0])
    else:
        node=nt.nodes.new('ShaderNodeVertexColor')
        node.layer_name='Color'
        nt.links.new(node.outputs[0],bsdf.inputs[0])
    bsdf.inputs['Roughness'].default_value=.21 if key=='Glazing' else .88
    if key=='Glazing':
        bsdf.inputs['Metallic'].default_value=.53
    if key.endswith(('Auto glass','Bodywork')):
        bsdf.inputs['Roughness'].default_value=.15 if key.endswith('glass') else .29
        bsdf.inputs['Metallic'].default_value=.37
bpy.ops.wm.save_as_mainfile(filepath=str(cache.parent/'Greenfield-Avenue.blend'),compress=True)
# The browser already has the ground materials, skip redundant embedded images.
bpy.ops.export_scene.gltf(filepath=str(cache/'streets.glb'),use_selection=True,export_vertex_color='ACTIVE',export_image_format='NONE')
