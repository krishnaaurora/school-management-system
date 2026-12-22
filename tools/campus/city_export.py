"""Export only the new architectural features and save the full scene separately."""
import bpy,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[3]
cache=root/'.cache'
fixtures='--infrastructure' in sys.argv
if fixtures:
    # The original west tree row predates the widened ring road and crossing.
    for obj in bpy.data.collections['36 | Branching trees'].objects:
        if -141 < obj.location.x < -138 and -73 < obj.location.y < 46:
            obj.location.x=-135.6
            if obj.location.y < -45:
                obj.location.y=-45+(obj.location.y+45)*.72
asset='infrastructure' if fixtures else 'architecture'
data=json.loads((cache/f'city-{asset}.json').read_text())
collection=bpy.data.collections.new('37 | City infrastructure' if fixtures else '35 | Dehradun architecture')
bpy.context.scene.collection.children.link(collection)
bpy.ops.object.select_all(action='DESELECT')
for key,polys in data.items():
    name='City '+key
    points,faces,colors,coords=[],[],[],[]
    for vertices,color,uv in polys:
        faces.append(tuple(range(len(points),len(points)+len(vertices))))
        points.extend(vertices)
        colors.extend([tuple((c/255)**2.2 for c in bytes.fromhex(color))+(1,)]*len(vertices))
        if uv:
            a,b,c,d=uv
            coords.extend([(x/1024,1-y/2048) for x,y in [(a,d),(c,d),(c,b),(a,b)]])
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(points,[],faces)
    geo.update()
    obj=bpy.data.objects.new(name,geo)
    collection.objects.link(obj)
    obj.select_set(True)
    mat=bpy.data.materials.new(name)
    geo.materials.append(mat)
    mat.use_nodes=True
    nt=mat.node_tree
    bsdf=nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value={'Solar':.24,'Glazing':.205,'Roof':.55}.get(key,.85)
    if key in ('Solar','Glazing'):
        bsdf.inputs['Metallic'].default_value=.38
    if coords:
        assert len(coords)==len(points)
        layer=geo.uv_layers.new()
        for loop in geo.loops:
            layer.data[loop.index].uv=coords[loop.vertex_index]
        tex=nt.nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(cache/('wayfinding.png' if fixtures else 'retail.png')))
        tex.image.pack()
        nt.links.new(tex.outputs[0],bsdf.inputs[0])
    else:
        attr=geo.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
        attr.data.foreach_set('color',[v for c in colors for v in c])
        node=nt.nodes.new('ShaderNodeVertexColor')
        node.layer_name='Color'
        nt.links.new(node.outputs[0],bsdf.inputs[0])
output='Greenfield-Infrastructure.blend' if fixtures else 'Greenfield-Cityscape.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(root/output),compress=True)
bpy.ops.export_scene.gltf(filepath=str(cache/f'{asset}.glb'),use_selection=True,export_vertex_color='ACTIVE',export_image_format='AUTO')
