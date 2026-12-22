"""Apply the sampled terrain, atmospheric perspective and pond garden to a scene copy."""
import bpy,bmesh,json,math,random,struct
from pathlib import Path
from mathutils import Vector
from math import cos,sin,pi,tau
root=Path(__file__).resolve().parents[3]
assets=root/'school-management-system/frontend/public/landscape'
scene=bpy.context.scene
group=bpy.data.collections.new('40 | Doon Valley and water garden')
scene.collection.children.link(group)
bpy.ops.object.select_all(action='DESELECT')
def mesh(name,points,faces,material):
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(points,[],faces)
    geo.update()
    geo.materials.append(material)
    ob=bpy.data.objects.new(name,geo)
    group.objects.link(ob)
    return ob

# Use exactly the same elevations, radius samples and handedness as the web viewer.
raw=(assets/'doon.bin').read_bytes()
radii=struct.unpack_from('<85f',raw)
heights=struct.unpack_from('<87040h',raw,340)
points,faces=[],[]
for i,h in enumerate(heights):
    row,col=divmod(i,1024)
    a=col*tau/1024
    points.append((radii[row]*cos(a),radii[row]*sin(a),h/10))
    if row<84:
        j=row*1024+(col+1)%1024
        faces.append((i,i+1024,j+1024,j))
belt=bpy.data.objects['Foothills']
belt.hide_set(True)
belt.hide_render=True
mat=bpy.data.materials['Rock and woodland'].copy()
mat.name='Doon forest • atmospheric perspective'
mountains=mesh('Dehradun DSM 32 km',points,faces,mat)
mountains.data.polygons.foreach_set('use_smooth',[True]*len(faces))
for camera in bpy.data.cameras:camera.clip_end=34000
nt=mat.node_tree
node=nt.nodes.new
link=nt.links.new
depth=node('ShaderNodeCameraData')
distance=node('ShaderNodeMapRange')
distance.inputs[1].default_value=500
distance.inputs[2].default_value=23000
distance.inputs[3].default_value=.09
distance.inputs[4].default_value=.9
link(depth.outputs['View Distance'],distance.inputs[0])
air=node('ShaderNodeEmission')
air.inputs[0].default_value=(.41,.56,.72,1)
mix=node('ShaderNodeMixShader')
link(distance.outputs[0],mix.inputs[0])
link(nt.nodes['Principled BSDF'].outputs[0],mix.inputs[1])
link(air.outputs[0],mix.inputs[2])
link(mix.outputs[0],nt.nodes['Material Output'].inputs[0])

# Retire only trees that were attached to the old synthetic mountain slopes.
wood=bpy.data.objects['Valley woodland']
bm=bmesh.new()
bm.from_mesh(wood.data)
bm.verts.ensure_lookup_table()
n=len(json.loads((assets/'groves.json').read_text()))*12
bmesh.ops.delete(bm,geom=list(bm.verts)[n:],context='VERTS')
bm.to_mesh(wood.data)
bm.free()
rng=random.Random(241)
pts,polys,coords=[],[],[]
for _ in range(3900):
    radial=1+rng.random()**1.65*10
    row,col=int(radial),rng.randrange(1024)
    index=row*1024+col
    nxt=row*1024+(col+1)%1024
    u,v=rng.random(),radial-row
    a,b,c,d=[Vector(points[k]) for k in (index,nxt,index+1024,nxt+1024)]
    x,y,z=a*(1-u-v)+b*u+c*v if u+v<1 else b*(1-v)+c*(1-u)+d*(u+v-1)
    h=rng.uniform(7,17)
    phase=rng.random()*pi
    for angle in (phase,phase+pi/2):
        j=len(pts)
        polys.append((j,j+1,j+2,j+3))
        for u,v in [(0,0),(1,0),(1,1),(0,1)]:
            dx=(u-.57)*h
            pts.append((x+dx*cos(angle),y+dx*sin(angle),z+h*(v-.16)))
            coords.append((u,v))
upland=mesh('Valley forest fringe',pts,polys,wood.data.materials[0])
uv=upland.data.uv_layers.new()
for loop in upland.data.loops:uv.data[loop.index].uv=coords[loop.vertex_index]
pond=bpy.data.materials['Pond']
nt=pond.node_tree
bs=nt.nodes['Principled BSDF']
for key,value in [('Base Color',(.014,.076,.058,1)),('IOR',1.333),('Roughness',.085),
                  ('Metallic',.075),('Coat Weight',.38),('Coat Roughness',.075)]:
    for edge in list(bs.inputs[key].links):nt.links.remove(edge)
    bs.inputs[key].default_value=value
noise=nt.nodes['Noise Texture']
noise.inputs['Scale'].default_value=5.3
noise.inputs['Detail'].default_value=3
geom=nt.nodes.new('ShaderNodeNewGeometry')
nt.links.new(geom.outputs['Position'],noise.inputs['Vector'])
bump=nt.nodes['Bump']
bump.inputs['Strength'].default_value=.23
bump.inputs['Distance'].default_value=.026
nt.links.new(noise.outputs[0],bump.inputs['Height'])
nt.links.new(bump.outputs[0],bs.inputs['Normal'])
# Plant marginal sedges, flowering lilies and rounded stone groups.
verts,faces,colors=[],[],[]
def point(p,c):
    verts.append(p)
    colors.append((*c,1))
    return len(verts)-1
def shade(c,f):
    return tuple(min(1,v*f) for v in c)
def tuft(x,y,z,h,n):
    for k in range(n):
        a=k*2.4+rng.random()
        ray=Vector((cos(a),sin(a),0))
        side=Vector((-ray.y,ray.x,0))*rng.uniform(.009,.03)
        base=Vector((x,y,z))+ray*rng.uniform(0,.18)
        reach=h*rng.uniform(.24,.78)
        ht=h*rng.uniform(.52,1.16)
        c=rng.choice([(.23,.33,.041),(.082,.18,.025),(.41,.37,.078),(.12,.25,.071)])
        j=point(base-side,shade(c,.16))
        point(base+side,shade(c,.21))
        mid=base+Vector((0,0,ht*.68))+ray*reach*.29
        point(mid+side*.71,c)
        point(mid-side*.71,shade(c,.86))
        point(base+ray*reach+Vector((0,0,ht)),shade(c,1.47))
        faces.extend([(j,j+1,j+2,j+3),(j+3,j+2,j+4)])
def stone(x,y,r):
    hue=rng.choice([(.21,.193,.156),(.25,.228,.197),(.118,.11,.085),(.16,.139,.11)])
    j=len(verts)
    for t,(width,z) in enumerate([(1,-.21),(.91,.23),(.61,.58)]):
        for k in range(9):
            a=k*tau/9
            b=r*width*rng.uniform(.88,1.14)
            point((x+b*cos(a),y+b*sin(a)*.81,.06+r*(z+rng.uniform(-.09,.09))),shade(hue,[.23,.56,1][t]))
            if t:
                u=j+(t-1)*9+k
                v=j+(t-1)*9+(k+1)%9
                faces.append((u,v,v+9,u+9))
    faces.append(tuple(range(j+18,j+27)))
for i in range(122):
    a=tau*i/122
    f=1+.019*sin(13*a)+.018*sin(9*a)
    x,y=4+7.86*f*cos(a),-12+5.19*f*sin(a)
    stone(x,y,rng.uniform(.16,.39))
    if i%5==0:
        tuft(x,y,.045,rng.uniform(.32,.71),19)
    if i%3==0:
        tuft(x+.21,y+.18,.035,.31,13)
for theta in (.35,1.33,2.33,3.22,5.54):
    for i in range(13):
        a=theta+rng.uniform(-.21,.21)
        f=rng.uniform(.63,.895)
        x,y=4+7.9*f*cos(a),-12+5.24*f*sin(a)
        r=rng.uniform(.075,.175)
        c=rng.choice([(.095,.20,.03),(.124,.255,.04),(.072,.129,.013)])
        j=point((x,y,.076+i*.001),shade(c,.6))
        for k in range(13):
            b=i+k*.49
            point((x+r*cos(b),y+r*sin(b),.09+i*.001+.007*sin(4*b)),shade(c,1+.22*sin(b)))
            if k:faces.append((j,j+k,j+k+1))
        if i%6==1:
            for k in range(14):
                b=k*2.4
                u,v=cos(b),sin(b)
                q=.106-.003*k
                j=point((x,y,.119),(.91,.44,.09))
                for sign in (-1,1):
                    point((x+u*q*.54-sign*v*.024,y+v*q*.54+sign*u*.024,.148+k*.002),(.81,.39,.44))
                point((x+u*q,y+v*q,.16+.006*k),(1,.86,.77))
                faces.append((j,j+1,j+3,j+2))
garden=bpy.data.materials.new('Pond margins')
garden.use_nodes=True
nt=garden.node_tree
tint=nt.nodes.new('ShaderNodeVertexColor')
tint.layer_name='Color'
nt.links.new(tint.outputs[0],nt.nodes['Principled BSDF'].inputs[0])
edge=mesh('Flowering pond margins',verts,faces,garden)
attr=edge.data.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
attr.data.foreach_set('color',[v for col in colors for v in col])
edge.select_set(True)
# Linked leaf sprays and bent understory blades replace polygon hedge shells
# only in the new Blender file. The viewer builds these same borders locally.
bed_sites=[o for o in scene.objects if o.type=='MESH' and o.data.name.startswith('Leaf clusters')]
sprays,quads,texcoords=[],[],[]
for i in range(22):
    a=i*2.39996
    r=.18+.31*(i%6)/5
    h=1.09-r*.92+.095*sin(i*33)
    k=len(sprays)
    for u,v in [(0,0),(1,0),(1,1),(0,1)]:
        dx,dz=r*(.17+.95*v),(u-.5)*.59
        sprays.append((dx*cos(a)-dz*sin(a),-dx*sin(a)-dz*cos(a),v*h-.04+dz*.24))
        texcoords.append((u,v))
    quads.append((k,k+1,k+2,k+3))
hedge=mesh('Garden hedges',sprays,quads,bpy.data.materials['Leaf spray'])
uv=hedge.data.uv_layers.new()
for loop in hedge.data.loops:uv.data[loop.index].uv=texcoords[loop.vertex_index]
verts,faces,colors=[],[],[]
for j in range(3):
    tuft(.35*cos(j*tau/3),.35*sin(j*tau/3),0,.25,14)
grass=mesh('Garden understory',verts,faces,garden)
attr=grass.data.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
attr.data.foreach_set('color',[v for col in colors for v in col])
for i,old in enumerate(bed_sites):
    x,y,z=old.matrix_world.translation
    sx,sy,sz=old.matrix_world.to_scale()
    for src in (hedge,grass):
        if src==grass and z-sz>.22:continue
        clone=src.copy()
        group.objects.link(clone)
        clone.location=(x,y,z-sz if src==hedge else -.01)
        clone.scale=(2.75*sx,2.75*sy,2.04*sz if src==hedge else 1)
        clone.rotation_euler.z=i*2.4
    old.hide_set(True)
    old.hide_render=True
for src in (hedge,grass):bpy.data.objects.remove(src,do_unlink=True)
print('Linked garden sites',len(bed_sites))
for obj in list(bpy.context.selected_objects):obj.select_set(False)
edge.select_set(True)
credits=bpy.data.texts.get('Asset attribution')
credits.clear()
credits.write((assets/'credits.txt').read_text(encoding='utf8'))
bpy.ops.export_scene.gltf(filepath=str(root/'.cache/margins.glb'),use_selection=True,export_vertex_color='ACTIVE')
print('Terrain and shoreline',len(points),len(edge.data.vertices),len(edge.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Greenfield-Doon-Valley.blend'),compress=True)
