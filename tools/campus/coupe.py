"""Prepare Khronos CarConcept for the full Blender file and a lightweight street LOD."""
import bpy, bmesh
from pathlib import Path
from mathutils import Vector, Matrix
from math import pi

cache=Path(__file__).resolve().parents[3]/'.cache'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(cache/'CarConcept.glb'))
# The presentation model steers 30 degrees. Align the wheels with the bays.
for name in ('WheelFrontL','WheelFrontR'):
    wheel=bpy.data.objects[name]
    pivot=wheel.matrix_world.translation
    wheel.matrix_world=Matrix.Translation(pivot) @ Matrix.Rotation(pi/6,4,'Z') @ Matrix.Translation(-pivot) @ wheel.matrix_world
bpy.context.view_layer.update()
parts=[o for o in scene.objects if o.type=='MESH']
corners=[o.matrix_world@Vector(v) for o in parts for v in o.bound_box]
lo=Vector(map(min,zip(*corners)))
hi=Vector(map(max,zip(*corners)))
print('Imported extents',lo,hi)
origin=(hi+lo)*.5
origin.z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
scale=Matrix.Diagonal((.83,1,1.1,1.))
frame=Matrix.Rotation(pi/2,4,'Z') @ scale @ Matrix.Translation(-origin)
world=[o.matrix_world.copy() for o in parts]
for o,m in zip(parts,world):
    o.parent=None
    o.matrix_world=frame@m
for o in list(scene.objects):
    if o.type!='MESH': bpy.data.objects.remove(o,do_unlink=True)
for image in bpy.data.images:
    if not image.packed_file and image.has_data: image.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(cache/'coupe.blend'),compress=True)

# The browser uses a tinted reflective cabin. Internal parts do not contribute.
palette={
    'Glass':('Glass','172e3e'), 'Tireside':('Rubber','262728'), 'Tiretread':('Rubber','1e1f1f'),
    'Rim1':('Alloy','c8cfce'), 'Rim2':('Alloy','646973'), 'Brake':('Alloy','b02c18'),
    'Disc':('Alloy','4a4a49'), 'Headlight':('Lens','ddf5ff'), 'Brakelight':('Lens','e4271a'),
    'Signallight':('Lens','e8a02f'), 'Mirror':('Alloy','acbfc8'), 'License':('Alloy','c6c3ac'),
    'Paint 1 Carmine':('Enamel','ac231d'), 'Paint 2 Carmine':('Enamel','38282d')}
materials={}
def finish(key):
    if key in materials: return materials[key]
    m=bpy.data.materials.new('Coupe '+key)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value={'Enamel':.24,'Glass':.105,'Alloy':.28,'Lens':.18}.get(key,.76)
    bs.inputs['Metallic'].default_value={'Enamel':.52,'Glass':.38,'Alloy':.78}.get(key,.05)
    materials[key]=m
    return m
bpy.ops.object.select_all(action='DESELECT')
kept=[]
for o in parts:
    if o.name.startswith(('Interior','Engine','BodyHoodInterior','BodyWindshieldWipers','Axles')): continue
    o.data=o.data.copy()
    bm=bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00025)
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    n=len(o.data.polygons)
    if n>240:
        dec=o.modifiers.new('Web silhouette','DECIMATE')
        dec.ratio=min(.68,max(135/n,.115 if n>3000 else .24))
    o.select_set(True)
    kept.append(o)
bpy.context.view_layer.objects.active=kept[0]
bpy.ops.object.convert(target='MESH')
for o in kept:
    geo=o.data
    attr=geo.color_attributes.new(name='Color',type='BYTE_COLOR',domain='CORNER')
    colors=[]
    for i,m in enumerate(list(geo.materials)):
        key,c=palette.get(m.name,('Rubber','202327'))
        colors.append(tuple((v/255)**2.2 for v in bytes.fromhex(c))+(1,))
        geo.materials[i]=finish(key)
    for p in geo.polygons:
        for j in p.loop_indices: attr.data[j].color=colors[p.material_index]
    geo.set_sharp_from_angle(angle=.73)
    for p in geo.polygons: p.use_smooth=True
bpy.ops.object.join()
car=bpy.context.object
car.name='Coupe'
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
print('Web coupe',car.dimensions,len(car.data.polygons))
bpy.ops.export_scene.gltf(filepath=str(cache/'coupe.glb'),use_selection=True,export_texcoords=False,
    export_vertex_color='ACTIVE',export_image_format='NONE')
