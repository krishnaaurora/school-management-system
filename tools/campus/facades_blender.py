"""Add layered facades and pack the edited scene without replacing its source."""
import bpy,json
from pathlib import Path
root=Path(__file__).resolve().parents[3]
cache=root/'.cache'
assets=root/'school-management-system/frontend/public/landscape'
scene=bpy.context.scene
old=bpy.data.collections['35 | Dehradun architecture']
group=bpy.data.collections.new('41 | Dehradun market facades')
scene.collection.children.link(group)
def image(path,data=False):
    im=bpy.data.images.load(str(path),check_existing=True)
    if data:im.colorspace_settings.name='Non-Color'
    if not im.packed_file:im.pack()
    return im

shop=bpy.data.materials['City Shopfront']
next(n for n in shop.node_tree.nodes if n.type=='TEX_IMAGE').image=image(cache/'market-hi.png')
for layer,polys in json.loads((cache/'facades.json').read_text()).items():
    name='Doon '+layer
    points,faces,colors,texcoords=[],[],[],[]
    for verts,col,rect in polys:
        i=len(points)
        points.extend(verts)
        faces.append(tuple(range(i,len(points))))
        if rect:
            a,b,c,d=rect
            texcoords.extend([(x/1024,1-y/1024) for x,y in [(a,d),(c,d),(c,b),(a,b)]])
        else:
            colors.extend([tuple((v/255)**2.2 for v in bytes.fromhex(col))+(1,)]*len(verts))
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(points,[],faces)
    geo.update()
    ob=bpy.data.objects.new(name,geo)
    group.objects.link(ob)
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    geo.materials.append(mat)
    nt=mat.node_tree
    bs=nt.nodes['Principled BSDF']
    if texcoords:
        uv=geo.uv_layers.new()
        for loop in geo.loops:uv.data[loop.index].uv=texcoords[loop.vertex_index]
        tex=nt.nodes.new('ShaderNodeTexImage')
        tex.image=image(cache/'rooms.jpg')
        nt.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
        bs.inputs['Metallic'].default_value=.21
        bs.inputs['Roughness'].default_value=.185
        bs.inputs['Coat Weight'].default_value=.27
    else:
        tint=geo.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
        tint.data.foreach_set('color',[v for color in colors for v in color])
        node=nt.nodes.new('ShaderNodeVertexColor')
        node.layer_name='Color'
        nt.links.new(node.outputs[0],bs.inputs[0])
        bs.inputs['Roughness'].default_value=.64
        if layer=='Shop light':
            bs.inputs['Emission Color'].default_value=(1,.72,.36,1)
            bs.inputs['Emission Strength'].default_value=1.6
    print(name,len(faces))

# Use the same metre projections on all joined city batches in Cycles.
for name,key,size in [('District buildings','plaster',4.4),('City Masonry','stone',3.4),
                      ('Street Cladding','brick_wall_001',2.85),('Street Details','brushed_concrete',3.2),
                      ('District streets',None,0),('Street Pavers',None,0),('Street Road',None,0)]:
    nt=bpy.data.materials[name].node_tree
    add,link=nt.nodes.new,nt.links.new
    bs=nt.nodes['Principled BSDF']
    base=bs.inputs[0].links[0].from_socket
    geometry=add('ShaderNodeNewGeometry')
    pos=geometry.outputs['Position']
    def product(a,b,strength):
        mix=add('ShaderNodeMixRGB')
        mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=strength
        link(a,mix.inputs[1]);link(b,mix.inputs[2])
        return mix.outputs[0]
    if key:
        scale=add('ShaderNodeVectorMath')
        scale.operation='SCALE'
        scale.inputs['Scale'].default_value=1/size
        link(pos,scale.inputs[0])
        def surface(suffix):
            tex=add('ShaderNodeTexImage')
            tex.image=image(assets/(key+suffix+'.webp'),bool(suffix))
            tex.projection='BOX'
            tex.projection_blend=.1
            link(scale.outputs[0],tex.inputs[0])
            return tex.outputs[0]
        base=product(base,surface(''),.47 if name!='City Masonry' else .23)
        bump=add('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.22
        bump.inputs['Distance'].default_value=.025
        channels=add('ShaderNodeSeparateColor')
        link(surface('-normal'),channels.inputs[0])
        link(channels.outputs[1],bump.inputs['Height'])
        link(bump.outputs[0],bs.inputs['Normal'])
    projection=add('ShaderNodeVectorMath')
    projection.operation='MULTIPLY_ADD'
    projection.inputs[1].default_value=(1/900,1/900,0)
    projection.inputs[2].default_value=(.5,.5,0)
    link(pos,projection.inputs[0])
    tex=add('ShaderNodeTexImage')
    tex.image=image(assets/'district-ao.webp',True)
    tex.extension='EXTEND'
    link(projection.outputs[0],tex.inputs[0])
    sep=add('ShaderNodeSeparateColor')
    link(tex.outputs[0],sep.inputs[0])
    height=add('ShaderNodeSeparateXYZ')
    link(pos,height.inputs[0])
    factor=add('ShaderNodeMapRange')
    factor.inputs[1].default_value=.24
    factor.inputs[2].default_value=5
    link(height.outputs[2],factor.inputs[0])
    ao=add('ShaderNodeMixRGB')
    link(factor.outputs[0],ao.inputs[0])
    link(sep.outputs[0],ao.inputs[1])
    link(sep.outputs[1],ao.inputs[2])
    link(product(base,ao.outputs[0],.7),bs.inputs[0])
credits=bpy.data.texts['Asset attribution']
credits.clear()
credits.write((assets/'credits.txt').read_text(encoding='utf8'))
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Greenfield-City-Buildings.blend'),compress=True)
# Linked maps are loaded independently in the browser.
nt=bpy.data.materials['City Masonry'].node_tree
nt.links.new(next(n for n in nt.nodes if n.type=='VERTEX_COLOR').outputs[0],nt.nodes['Principled BSDF'].inputs[0])
for edge in list(nt.nodes['Principled BSDF'].inputs['Normal'].links):nt.links.remove(edge)
bpy.ops.object.select_all(action='DESELECT')
for obj in [*old.objects,*group.objects]:obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(cache/'facades.glb'),use_selection=True,export_vertex_color='ACTIVE',export_image_format='AUTO')
