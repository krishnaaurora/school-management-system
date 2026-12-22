"""Run once in a disposable scene copy. Joining meshes destroys editability.
Export the GLB and discard the modified scene without saving it.
"""
import bpy,bmesh,math,random
from mathutils import Vector
s=bpy.context.scene
bpy.ops.object.select_all(action='DESELECT')
for m in bpy.data.materials:
 if m.name.startswith(('District ','Street Campus ')):continue
 if m.name in ['GIS official crest','Hero shield']:continue
 m.use_nodes=True
 t=m.node_tree;t.nodes.clear()
 b=t.nodes.new('ShaderNodeBsdfPrincipled');b.inputs[0].default_value=m.diffuse_color;b.inputs['Roughness'].default_value=.75
 if 'glass' in m.name.lower() or 'glazing' in m.name.lower():
  b.inputs['Roughness'].default_value=.22
  if 'glazing' in m.name.lower():
   b.inputs['Alpha'].default_value=.31;m.surface_render_method='BLENDED'
 if m.name=='Panel light':b.inputs['Emission Color'].default_value=(1,.99,.9,1);b.inputs['Emission Strength'].default_value=1
 t.links.new(b.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
root=bpy.data.objects.new('Planting',None);s.collection.objects.link(root)
rng=random.Random(48)
for d in bpy.data.meshes:
 if d.name.startswith('Leaf clusters'):
  bm=bmesh.new()
  for i in range(7):
   a=i*2.4
   center=Vector((.49*math.cos(a),.49*math.sin(a),.43*math.sin(i*3.9)))
   for v in bmesh.ops.create_icosphere(bm,subdivisions=1,radius=.58)['verts']:v.co=v.co*rng.uniform(.84,1.14)+center
  for f in bm.faces:f.smooth=True
  bm.to_mesh(d);bm.free()
for d in bpy.data.meshes:
 if d.name.startswith('Valley tree'):
  bm=bmesh.new();bm.from_mesh(d)
  # Keep one in four leaf pairs, larger to preserve the silhouette at browser scale.
  faces=[f for f in bm.faces if f.material_index==1]
  drop=[]
  for i in range(0,len(faces),2):
   if i%12:drop.extend(faces[i:i+2]);continue
   vs=set(v for f in faces[i:i+2] for v in f.verts)
   center=sum((v.co for v in vs),Vector())/len(vs)
   for v in vs:v.co=center+(v.co-center)*1.88
  bmesh.ops.delete(bm,geom=drop,context='FACES')
  bm.to_mesh(d);bm.free()

# Work only on a disposable copy. Keep the architecture and original transforms.
sets = {'Campus':[], 'Classrooms':[], 'Reception':[]}
furniture = {'Back','Brochure','Computer','Countertop','Screen','Seat','Reception desk','Wood slat'}
zones = {ob.name: c.name[:2] for c in bpy.data.collections for ob in c.objects}
for o in list(s.objects):
    if o.name.startswith(('District ','Street Campus ')):
        continue
    if o.name.startswith(('Granite mountains','Pasture','Distant ridge','Forested ridge')):
        o.modifiers.clear()
    if o.type not in ['MESH','FONT']:
        continue
    if o.data.name.startswith(('Leaf clusters','Valley tree','Pupil ')):
        o.parent=root
        continue
    if o.type=='MESH' and not o.data.uv_layers:
        o.data.uv_layers.new(name='UVMap')
    zone=zones.get(o.name)
    key='Campus'
    if zone in ('12','13','14','15'):
        key='Classrooms'
    elif zone in ('25','26') and o.name.split('.')[0] in furniture:
        key='Reception'
    sets[key].append(o)

for name, group in sets.items():
    bpy.ops.object.select_all(action='DESELECT')
    for ob in group:
        ob.select_set(True)
    bpy.context.view_layer.objects.active=s.objects['Ground'] if name=='Campus' else next(o for o in group if o.type=='MESH')
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    bpy.context.view_layer.objects.active.name = name
[(n,len(g)) for n,g in sets.items()]
