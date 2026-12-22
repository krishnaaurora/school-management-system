"""Run against Greenfield-Infrastructure.blend, retaining all previous files."""
from pathlib import Path
import bpy, bmesh, json, math
from mathutils import Matrix, Vector

root=Path(__file__).resolve().parents[3]
cache=root/'.cache'
assets=root/'school-management-system/frontend/public/landscape'
scene=bpy.context.scene
detail=bpy.data.collections.new('38 | Market finishes')
scene.collection.children.link(detail)
street=bpy.data.collections['37 | City infrastructure']
def link(name,data):
    ob=bpy.data.objects.new(name,data)
    detail.objects.link(ob)
    return ob
def material(name,hexcolor,roughness,metal=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    bs=m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=tuple((x/255)**2.2 for x in bytes.fromhex(hexcolor))+(1,)
    bs.inputs['Roughness'].default_value=roughness
    bs.inputs['Metallic'].default_value=metal
    return m
def normal_map(mat,path,scale,uv=False):
    nt=mat.node_tree
    tex=nt.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(path),check_existing=True)
    tex.image.colorspace_settings.name='Non-Color'
    if not tex.image.packed_file: tex.image.pack()
    if not uv:
        existing=next((n for n in nt.nodes if n.type=='TEX_IMAGE' and n!=tex),None)
        if existing and existing.inputs[0].is_linked:
            nt.links.new(existing.inputs[0].links[0].from_socket,tex.inputs[0])
    n=nt.nodes.new('ShaderNodeNormalMap')
    n.inputs['Strength'].default_value=scale
    nt.links.new(tex.outputs[0],n.inputs['Color'])
    nt.links.new(n.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])

# The shaded road deck and its UVs are retained. Sweep rounded stone kerbs
# along the road union rather than laying straight segments across junctions.
profile=bpy.data.curves.new('Kerb cross section','CURVE')
profile.dimensions='2D'
section=[(-.133,-.08),(-.133,.055),(-.127,.074),(-.11,.084),
         (.11,.084),(.127,.074),(.133,.055),(.133,-.08)]
poly=profile.splines.new('POLY')
poly.points.add(len(section)-1)
for p,(x,y) in zip(poly.points,section):p.co=(x,y,0,1)
poly.use_cyclic_u=True
template=link('Rounded granite profile',profile)
template.hide_render=True
template.hide_set(True)
curve=bpy.data.curves.new('Street edge paths','CURVE')
curve.dimensions='3D'
curve.twist_mode='Z_UP'
curve.resolution_u=3
curve.bevel_mode='OBJECT'
curve.bevel_object=template
curve.use_fill_caps=True
for path in json.loads((cache/'kerbs.json').read_text()):
    closed=path[0]==path[-1]
    if closed:path.pop()
    spline=curve.splines.new('BEZIER')
    spline.bezier_points.add(len(path)-1)
    spline.use_cyclic_u=closed
    coords=[Vector((x,y,.164)) for x,y in path]
    for i,(p,v) in enumerate(zip(spline.bezier_points,coords)):
        p.co=v
        a=coords[i-1] if i or closed else v
        b=coords[(i+1)%len(coords)] if i+1<len(coords) or closed else v
        tangent=((v-a).normalized()+(b-v).normalized()).normalized()
        p.handle_left_type=p.handle_right_type='FREE'
        p.handle_left=v-tangent*min(.32,(v-a).length*.31)
        p.handle_right=v+tangent*min(.32,(b-v).length*.31)
kerb=link('Dressed kerbstones',curve)
curve.materials.append(material('Dressed kerbstone','bcb5a5',.82))

# Crown the OSM approach to Doon Market. The flat union remains underneath
# the curved wearing course, closing the ends and junction without cracks.
roadway=bpy.data.curves.new('Market road centreline','CURVE')
roadway.dimensions='3D'
roadway.twist_mode='Z_UP'
roadway.resolution_u=8
width,path=json.loads((cache/'district-lines.json').read_text())[30]
assert width==10 and path[0][0]==-147
sp=roadway.splines.new('BEZIER')
samples=path[1:6]
sp.bezier_points.add(len(samples)-1)
for i,(p,(x,y)) in enumerate(zip(sp.bezier_points,samples)):
    p.co=(x,y,.057 if i in (0,len(samples)-1) else .075)
    p.handle_left_type=p.handle_right_type='AUTO'
cross=bpy.data.curves.new('Asphalt camber','CURVE')
cross.dimensions='2D'
section=cross.splines.new('POLY')
section.points.add(6)
for p,u in zip(section.points,range(-3,4)):
    p.co=(u*(width/2-.65)/3,.005-.001*u*u,0,1)
deck_profile=link('Market road section',cross)
deck_profile.hide_render=True
deck_profile.hide_set(True)
roadway.bevel_mode='OBJECT'
roadway.bevel_object=deck_profile
deck=link('Market asphalt wearing course',roadway)
asphalt=bpy.data.materials['Street Road'].copy()
asphalt.name='Market asphalt'
nt=asphalt.node_tree
project=nt.nodes.new('ShaderNodeVectorMath')
project.operation='SCALE'
project.inputs['Scale'].default_value=.2
nt.links.new(nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'],project.inputs[0])
for node in nt.nodes:
    if node.type=='TEX_IMAGE' and 'asphalt' in node.image.name:
        nt.links.new(project.outputs[0],node.inputs[0])
roadway.materials.append(asphalt)

# Add physical projecting faces to the otherwise flat glazing frames.
def trim(name,mat,sections,radius):
    vertices,faces=[],[]
    for origin,axis,depth,width,height in sections:
        v=Vector((axis.y,-axis.x,0))
        start=len(vertices)
        for h in (0,height):
            for a,b in ((0,0),(0,depth),(width,depth),(width,0)):
                vertices.append(origin+axis*a+v*b+Vector((0,0,h)))
        for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            faces.append(tuple(start+i for i in f))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    mesh.materials.append(mat)
    ob=link(name,mesh)
    bevel=ob.modifiers.new('Eased edges','BEVEL')
    bevel.width=radius
    bevel.segments=2
    bevel.harden_normals=True
    return ob
frames,ledges=[],[]
for _,corners in json.loads((cache/'street-mesh.json').read_text())['Glazing']:
    a,b,c,d=map(Vector,corners)
    if not (-202<a.x<-149 and -31<a.y<66 and a.z<10):continue
    axis=(b-a).normalized()
    v=Vector((axis.y,-axis.x,0))
    w,h=(b-a).length,c.z-b.z
    if w<.4:continue
    for point in (a-axis*.047,b):
        frames.append((point+v*.009,axis,.078,.047,h))
    frames.append((d+v*.009,axis,.095,w,.052))
    if a.z>.8 and h>1.2:
        ledges.append((a-axis*.11-Vector((0,0,.081)),axis,.235,w+.22,.082))
trim('Recessed window casings',material('Powder coated frames','3b4042',.41,.42),frames,.008)
trim('Drip edges',material('Limestone window ledges','bfb6a5',.78),ledges,.014)
# Use the real shop fascia positions to place rain hoods and bronze door rails.
rails,hoods=[],[]
for corners,_,uv in json.loads((cache/'city-architecture.json').read_text())['Shopfront']:
    a,b,c,d=map(Vector,corners)
    if a.z<2.3:continue
    axis=(b-a).normalized()
    out=Vector((axis.y,-axis.x,0))
    mid=(a+b)*.5
    hoods.append((d-.15*axis-.025*out+Vector((0,0,.065)),axis,.53,(b-a).length+.3,.085))
    for offset in (-.484,.316):
        rails.append((mid+axis*offset-out*.23-Vector((0,0,1.52)),axis,.052,.048,.67))
trim('Folded shop canopies',material('Bronze canopy','50473d',.38,.58),hoods,.017)
trim('Shop door pulls',material('Brass rails','d8b36e',.3,.75),rails,.01)

# Retain the main architecture and round only existing solid finish pieces.
count=0
for o in list(scene.objects):
    if o.type!='MESH' or not o.name.startswith(('Masonry','Sill','Oak liner','Parapet cap','Lobby wall')): continue
    if len(o.data.polygons)!=6 or any(m.type=='BEVEL' for m in o.modifiers): continue
    if min(o.dimensions)<.045:continue
    m=o.modifiers.new('Architectural arris','BEVEL')
    m.width=min(.019,min(o.dimensions)*.12)/max(.001,max(map(abs,o.scale)))
    m.segments=2
    m.harden_normals=True
    count+=1
print('Chamfered solids',count,'new frames',len(frames))
for name,asset in [('Street Road','clean_asphalt'),('Street Pavers','rectangular_paving')]:
    normal_map(bpy.data.materials[name],cache/(asset+'_nor.jpg') if (cache/(asset+'_nor.jpg')).exists() else assets/(asset+'-normal.webp'),.34,True)
normal_map(bpy.data.materials['Ridge bark'],cache/'tree/textures/tree_small_02_nor_gl_1k.jpg',.64,True)
sun=scene.objects['Evening']
sun.data.angle=.055
sun.data.color=(1,.855,.68)
sun.rotation_euler=Vector((103,49,-54)).to_track_quat('-Z','Y').to_euler()
env=next(n for n in scene.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT')
if not env.image: env.image=bpy.data.images.load(str(assets/'light.hdr'))
if not env.image.packed_file:env.image.pack()
print('HDR environment',env.image.name)
# Additional linked trees shelter the parking area and bus stop.
trees=bpy.data.collections['36 | Branching trees']
sites=[(-155,57,7.8),(-156,64,6.5),(-165,68,8.5),(-152,11,6.4),(-157,-22,8.1),(-159,-32,7.4)]
(assets/'market-trees.json').write_text(json.dumps(sites))
for i,(x,y,h) in enumerate(sites):
    for src in list(trees.objects)[(i%3)*3:(i%3)*3+3]:
        obj=src.copy()
        trees.objects.link(obj)
        obj.location=(x,y,0)
        obj.rotation_euler.z=i*2.39996
        obj.scale=(h*.94,h*.94,h)
# Replace two cars in the original merged lot without altering signage or paving.
slots=[(56.06,0),(61.50,math.pi)]
mesh=street.objects['City Fixtures'].data
bm=bmesh.new()
bm.from_mesh(mesh)
for y,_ in slots:
    faces=[f for f in bm.faces if all(-151.91<v.co.x<-146.98 and abs(v.co.y-y)<1.09 for v in f.verts)]
    assert len(faces)==311,len(faces)
    bmesh.ops.delete(bm,geom=faces,context='FACES')
bm.to_mesh(mesh)
bm.free()
# Preserve the low-cost traffic in the original district asset for aerial views.
# In the street layer only, remove the hatchback under the Street camera.
traffic=[]
for name,expected in [('Street Bodywork',289),('Street Auto glass',16)]:
    obj=bpy.data.objects[name]
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    faces=[f for f in bm.faces if all((v.co.x+163.11)**2+(v.co.y-14.66)**2<9 for v in f.verts)]
    assert len(faces)==expected,(name,len(faces))
    bmesh.ops.delete(bm,geom=faces,context='FACES')
    bm.to_mesh(obj.data)
    bm.free()
    traffic.append(obj)
placements=[((-149.37,y,.251),angle) for y,angle in slots]
placements.append(((-163.11,14.66,.077),-2.489))
vehicles=bpy.data.collections.new('39 | Car Concept • Eric Chadwick, DGG • CC BY 4.0')
scene.collection.children.link(vehicles)
with bpy.data.libraries.load(str(cache/'coupe.blend')) as (src,dest):
    dest.objects=src.objects
for obj in dest.objects:
    for i,(position,angle) in enumerate(placements):
        instance=obj if i==0 else obj.copy()
        vehicles.objects.link(instance)
        if i:
            for slot in instance.material_slots:
                if slot.material and slot.material.name.startswith('Paint 1 Carmine'):
                    slot.link='OBJECT'
                    name,paint=('Pearl blue','46778d') if i==1 else ('Champagne','d4c3a5')
                    slot.material=bpy.data.materials.get(name) or material(name,paint,.23,.55)
        if not i: original=obj.matrix_world.copy()
        instance.matrix_world=Matrix.Translation(position) @ Matrix.Rotation(angle,4,'Z') @ original
credits=bpy.data.texts.new('Asset attribution')
credits.write((assets/'credits.txt').read_text(encoding='utf8'))
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Greenfield-Street-Finish.blend'),compress=True)
# Only the four original street batches and these additions are exported.
# Full vehicle assets remain in the saved Blender file.
bpy.ops.object.select_all(action='DESELECT')
# Omit subpixel bevel segments in WebGL. Preserve projecting shapes and sills.
for o in detail.objects:
    if o.type=='MESH':o.modifiers.clear()
curve.resolution_u=2
roadway.materials[0]=material('Street wearing course','ffffff',.87)
bpy.ops.import_scene.gltf(filepath=str(cache/'coupe.glb'))
car=next(o for o in bpy.context.selected_objects if o.type=='MESH')
for i,(position,angle) in enumerate(placements):
    inst=car if not i else car.copy()
    if i:
        detail.objects.link(inst)
        inst.data=car.data.copy()
        colors=inst.data.color_attributes.active_color
        for p in inst.data.polygons:
            if inst.data.materials[p.material_index].name!='Coupe Enamel':continue
            for j in p.loop_indices:
                c=colors.data[j]
                if c.color[0]>.25:c.color=(.054,.18,.28,1) if i==1 else (.67,.55,.39,1)
    # The glTF importer uses quaternion mode. Match the full car's transform.
    inst.matrix_world=Matrix.Translation(position) @ Matrix.Rotation(angle,4,'Z')
    inst.select_set(True)
for o in [*street.objects,*detail.objects,*traffic]:
    if o not in (template,deck_profile):o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(cache/'finish.glb'),use_selection=True,export_apply=True,
    export_vertex_color='ACTIVE',export_image_format='AUTO')
