"""Grow three reusable tree meshes, export the prototypes and link them into the scene."""
from pathlib import Path
from math import cos,sin,pi
import bpy,random,json
from mathutils import Vector
root=Path(__file__).resolve().parents[3]
assets=root/'school-management-system/frontend/public/landscape'
scene=bpy.context.scene
group=bpy.data.collections.new('36 | Branching trees')
scene.collection.children.link(group)
bpy.ops.object.select_all(action='DESELECT')
image=bpy.data.images.load(str(root/'.cache/twig.png'))
image.pack()
def material(name,leaf=False):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.91
    if leaf:
        img=nt.nodes.new('ShaderNodeTexImage')
        img.image=image
        nt.links.new(img.outputs['Color'],bs.inputs['Base Color'])
        nt.links.new(img.outputs['Alpha'],bs.inputs['Alpha'])
    else:
        img=nt.nodes.new('ShaderNodeTexImage')
        img.image=bpy.data.images.load(str(root/'.cache/tree/textures/tree_small_02_diff_1k.jpg'))
        img.image.pack()
        nt.links.new(img.outputs['Color'],bs.inputs['Base Color'])
    return m
bark=material('Ridge bark')
foliage=material('Leaf spray',True)
forks=[[],[],[]]
def create_tree(seed):
    rng=random.Random(178+seed*293)
    wood,faces,leaves,sprays,uv,tints=[],[],[],[],[],[]
    bark_uv=[]
    def limb(points,radii,n):
        previous=None
        guide=Vector((1,.21,0))
        for j,p in enumerate(points):
            d=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized()
            across=d.cross(guide).normalized()
            guide=across.cross(d).normalized()
            start=len(wood)
            for k in range(n):
                a=k*2*pi/n
                wood.append(p+radii[j]*(guide*cos(a)+across*sin(a)))
            if previous is not None:
                for k in range(n):
                    nxt=(k+1)%n
                    faces.append((previous+k,previous+nxt,start+nxt,start+k))
                    for u,v in ((k,j-1),(k+1,j-1),(k+1,j),(k,j)):
                        bark_uv.append((.063+.166*u/n,.074+.59*v/(len(points)-1)))
            previous=start
    def spray(p,angle,pitch,length):
        axis=Vector((cos(angle)*cos(pitch),sin(angle)*cos(pitch),sin(pitch)))
        side=Vector((-sin(angle),cos(angle),0))
        side=(side+axis.cross(side)*rng.uniform(-1.6,1.6)).normalized()
        bend=axis.cross(side)*rng.uniform(-.24,.24)
        width=length*rng.uniform(.72,1.04)
        shade=rng.uniform(.72,1.18)*min(1.12,.41+p.z*.69+p.xy.length*.47)
        if len(sprays)%14==0:
            forks[seed].append([round(v,5) for d in (p,side*width,axis*length) for v in (d.x,d.z,-d.y)])
        start=len(leaves)
        for v in (0,.53,1):
            for u in (0,1):
                leaves.append(p+length*(axis*v+bend*sin(v*pi))+side*width*(u-.5))
                uv.append((u,v))
                tints.append((min(1,shade*(.58+.58*v)),)*3+(1,))
        for j in (start,start+2):
            sprays.append((j,j+1,j+3,j+2))
    # Each limb forks away from a tapered, slightly leaning central leader.
    axis=Vector((rng.uniform(-.065,.065),rng.uniform(-.05,.05),1))
    def stem(h):
        return axis*h+Vector((.011*sin(13*h),.018*sin(9*h),0))
    limb([stem(h) for h in (-.025,.04,.19,.31,.46,.62,.74,.86)],
         [.037,.026,.021,.019,.015,.011,.007,.002],10)
    for i in range(21):
        t=i/21
        h=.265+.525*t+rng.uniform(-.035,.035)
        a=i*2.39996+rng.uniform(-.48,.48)
        reach=(.24,.196,.282)[seed]*rng.uniform(.71,1.22)*(.58+.48*sin(.45+pi*t))
        rise=(.205,.276,.163)[seed]*rng.uniform(.76,1.38)*(1-.48*t)
        origin=stem(h)
        ray=Vector((cos(a),sin(a),0))
        cross=Vector((-sin(a),cos(a),0))
        elbow=origin+ray*reach*.41+Vector((0,0,rise*.3))+cross*rng.uniform(-.035,.035)
        end=origin+ray*reach+Vector((0,0,rise))
        limb([origin,elbow,end],[.011*(1-.53*t),.006,.0015],5)
        for k in range(5):
            fork=elbow.lerp(end,.12+.2*k)
            az=a+(-1 if k%2 else 1)*rng.uniform(.42,1.42)
            reach2=rng.uniform(.045,.099)
            tip=fork+Vector((cos(az)*reach2,sin(az)*reach2,rng.uniform(.023,.091)))
            limb([fork,tip],[.0032,.001],3)
            for j in range(3):
                spray(fork.lerp(tip,.51+j*.21),az+j*2.094+rng.uniform(-.27,.27),
                      rng.uniform(-.72,1.32),rng.uniform(.115,.205))
    result=[]
    for kind,pts,polys,mat in [('Bark',wood,faces,bark),('Crown',leaves,sprays,foliage)]:
        name=kind+str(seed)
        geo=bpy.data.meshes.new(name)
        geo.from_pydata(pts,[],polys)
        geo.update()
        geo.materials.append(mat)
        if kind=='Crown':
            layer=geo.uv_layers.new()
            for loop in geo.loops:
                layer.data[loop.index].uv=uv[loop.vertex_index]
            c=geo.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
            c.data.foreach_set('color',[v for col in tints for v in col])
        else:
            geo.polygons.foreach_set('use_smooth',[True]*len(polys))
            layer=geo.uv_layers.new()
            for loop,coord in zip(layer.data,bark_uv):
                loop.uv=coord
        obj=bpy.data.objects.new(name,geo)
        group.objects.link(obj)
        obj.select_set(True)
        result.append(obj)
    return result

prototypes=[create_tree(s) for s in range(3)]
(assets/'tree-forks.json').write_text(json.dumps(forks,separators=(',',':')))
bpy.ops.export_scene.gltf(filepath=str(root/'.cache/trees.glb'),use_selection=True,
    export_vertex_color='ACTIVE',export_image_format='AUTO')
# Link the detailed leaves across all copies of a prototype in Blender.
with bpy.data.libraries.load(str(root/'.cache/sprig.blend')) as (_,dest):
    dest.objects=['TerminalSprig']
sprig=dest.objects[0]
from mathutils import Matrix
def xyz(v):
    return Vector((v[0],-v[2],v[1]))
for variant,sites in enumerate(forks):
    parts=[]
    bpy.ops.object.select_all(action='DESELECT')
    for site in sites:
        instance=sprig.copy()
        group.objects.link(instance)
        x,y=xyz(site[3:]),xyz(site[6:])
        transform=Matrix((x,y,x.cross(y).normalized()*x.length)).transposed().to_4x4()
        transform.translation=xyz(site)
        instance.matrix_world=transform
        instance.select_set(True)
        parts.append(instance)
    parts[0].data=sprig.data.copy()
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    prototypes[variant].append(parts[0])
bpy.data.objects.remove(sprig,do_unlink=True)
rng=random.Random(512)
def plant(x,y,z,height,width,i):
    angle=rng.random()*pi*2
    for obj in prototypes[i%3]:
        clone=obj.copy()
        group.objects.link(clone)
        clone.location=(x,y,z)
        clone.rotation_euler.z=angle
        clone.scale=(width,width,height)
old=[o for o in scene.objects if o.type=='MESH' and o.data.name.startswith('Valley tree')]
for i,o in enumerate(old):
    plant(*o.location,o.dimensions.z,o.dimensions.z*rng.uniform(.83,1.14),i)
    o.hide_render=True
    o.hide_set(True)
# Replace just the street cards inside the merged woodland, keeping the distant trees.
avenue=json.loads((assets/'avenue.json').read_text())
start=len(json.loads((assets/'groves.json').read_text()))*12
import bmesh
forest=bpy.data.objects['Valley woodland'].data
bm=bmesh.new()
bm.from_mesh(forest)
bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm,geom=list(bm.verts)[start:start+12*len(avenue)],context='VERTS')
bm.to_mesh(forest)
bm.free()
for i,(x,y,h) in enumerate(avenue):
    plant(x,y,.19,h,h*.95,i)
for pair in prototypes:
    for obj in pair:
        bpy.data.objects.remove(obj,do_unlink=True)
print('Trees replaced',len(old),len(avenue))
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Greenfield-Trees.blend'),compress=True)
