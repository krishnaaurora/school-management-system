"""Add the landscape to a fresh Greenfield-Streets.blend and save a separate copy."""
from pathlib import Path
import bpy, math, random, json, array
from mathutils import Vector

root=Path(__file__).resolve().parents[3]
assets=root/'school-management-system/frontend/public/landscape'
scene=bpy.context.scene
collection=bpy.data.collections.new('34 | Himalayan foothills')
scene.collection.children.link(collection)
for ob in scene.objects:
    if ob.name in ('Granite mountains','Forested ridge','Distant ridge','District woodland'):
        ob.hide_render=True
        ob.hide_set(True)
for camera in bpy.data.cameras:
    camera.clip_end=max(camera.clip_end,2100)

def material(name):
    mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    node=tree.nodes.new
    link=tree.links.new
    shader=node('ShaderNodeBsdfPrincipled')
    shader.inputs['Roughness'].default_value=.89
    link(shader.outputs[0],node('ShaderNodeOutputMaterial').inputs[0])
    return mat,node,link,shader

def mesh_object(name,points,faces,mat):
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(points,[],faces)
    geo.update()
    geo.materials.append(mat)
    obj=bpy.data.objects.new(name,geo)
    collection.objects.link(obj)
    return obj

def texture(node,name):
    tex=node('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(assets/(name+'.webp')),check_existing=True)
    if not tex.image.packed_file:
        tex.image.pack()
    tex.extension='MIRROR'
    return tex

def surface(name):
    mat,node,link,shader=material(name)
    geo=node('ShaderNodeNewGeometry')
    def projected(asset,scale,tint):
        coords=node('ShaderNodeVectorMath')
        coords.operation='SCALE'
        link(geo.outputs['Position'],coords.inputs[0])
        coords.inputs['Scale'].default_value=1/scale
        tex=texture(node,asset)
        tex.projection='BOX'
        tex.projection_blend=.35
        link(coords.outputs[0],tex.inputs[0])
        mul=node('ShaderNodeMixRGB')
        mul.blend_type='MULTIPLY'
        mul.inputs[0].default_value=1
        mul.inputs[2].default_value=(*tint,1)
        link(tex.outputs[0],mul.inputs[1])
        return mul.outputs[0]
    mix=node('ShaderNodeMixRGB')
    if name in ('Meadow','Turf'):
        noise=node('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=.17
        link(geo.outputs['Position'],noise.inputs[0])
        link(noise.outputs[0],mix.inputs[0])
        link(projected('grass_ground',3.3,(.85,1.62,.69)),mix.inputs[1])
        link(projected('grass_ground',9,(.38,1.18,.54)),mix.inputs[2])
    else:
        normal=node('ShaderNodeSeparateXYZ')
        link(geo.outputs['Normal'],normal.inputs[0])
        slope=node('ShaderNodeMapRange')
        slope.inputs[1].default_value=.33
        slope.inputs[2].default_value=.73
        link(normal.outputs['Z'],slope.inputs[0])
        link(slope.outputs[0],mix.inputs[0])
        link(projected('rock_face_03',42,(.6,.71,.9)),mix.inputs[1])
        link(projected('aerial_grass_rock',54,(.23,.48,.76)),mix.inputs[2])
    link(mix.outputs[0],shader.inputs['Base Color'])
    bump=node('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.25
    bump.inputs['Distance'].default_value=.025 if name in ('Meadow','Turf') else .9
    link(mix.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],shader.inputs['Normal'])
    return mat

for name in ['Meadow','Turf','Pasture']:
    surface(name)
points,faces=[],[]
heights=array.array('h',(assets/'foothills.bin').read_bytes())
for i,h in enumerate(heights):
    row,col=divmod(i,1024)
    radius=515+735*row/73
    angle=col*math.pi/512
    points.append((radius*math.cos(angle),radius*math.sin(angle),h/89))
    if row<73:
        j=row*1024+(col+1)%1024
        faces.append((i,i+1024,j+1024,j))
belt=mesh_object('Foothills',points,faces,surface('Rock and woodland'))
belt.data.polygons.foreach_set('use_smooth',[True]*len(faces))
mat,node,link,shader=material('Woodland canopy')
tex=texture(node,'canopy')
link(tex.outputs['Color'],shader.inputs['Base Color'])
link(tex.outputs['Alpha'],shader.inputs['Alpha'])
points,faces,uv=[],[],[]
rng=random.Random(47)
trees=[(x,y,0,2.75*r,3.1*r) for x,y,r in json.loads((assets/'groves.json').read_text())]
trees.extend((x,y,.18,h*.88,h) for x,y,h in json.loads((assets/'avenue.json').read_text()))
for _ in range(6800):
    row=rng.randrange(14,40)
    i=row*1024+rng.randrange(1024)
    x,y,z=belt.data.vertices[i].co
    if 18<z<105 and abs(heights[i+1024]-heights[i])<940:
        h=rng.uniform(6,18)
        trees.append((x,y,z-h*.28,h*.82,h))
for x,y,z,w,h in trees:
    rot=rng.random()*math.tau
    for k in range(3):
        a=rot+k*math.pi/3
        faces.append(tuple(range(len(points),len(points)+4)))
        for u,v in [(0,0),(1,0),(1,1),(0,1)]:
            dx=(u-.57)*1.14*w
            points.append((x+math.cos(a)*dx,y+math.sin(a)*dx,z+(v-.06)*1.13*h))
            uv.append((u,v))
forest=mesh_object('Valley woodland',points,faces,mat)
layer=forest.data.uv_layers.new()
for loop in forest.data.loops:
    layer.data[loop.index].uv=uv[loop.vertex_index]
print('Landscape:',len(trees),'trees',len(heights),'height samples')
for name in ['Street Road','Street Pavers','Asphalt']:
    nt=bpy.data.materials[name].node_tree
    inp=nt.nodes.get('Principled BSDF').inputs['Base Color']
    if not inp.is_linked:continue
    # The road mask is centred on the school, covering a 576 m square.
    scale=nt.nodes.new('ShaderNodeVectorMath')
    scale.operation='MULTIPLY_ADD'
    scale.inputs[1].default_value=(1/576,1/576,0)
    scale.inputs[2].default_value=(.5,.5,0)
    nt.links.new(nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'],scale.inputs[0])
    wear=texture(nt.nodes.new,'wear')
    wear.image.colorspace_settings.name='Non-Color'
    nt.links.new(scale.outputs[0],wear.inputs[0])
    mix=nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1
    nt.links.new(inp.links[0].from_socket,mix.inputs[1])
    nt.links.new(wear.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],inp)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Greenfield-Realism.blend'),compress=True)
