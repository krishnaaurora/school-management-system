"""Build a bent, individually UV-mapped leaf cluster. Bake its distant version in Cycles."""
from pathlib import Path
import bpy, math, random
from mathutils import Vector
root=Path(__file__).resolve().parents[3]
cache=root/'.cache'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
rng=random.Random(1889)
tex=bpy.data.images.load(str(cache/'tree/textures/tree_small_02_leaves_diff_1k.jpg'))
# UV anchors in the original Poly Haven Tree Small 02 diffuse atlas.
samples=[(169,214,40,278,30),(203,346,74,398,32),(160,499,69,523,23),
         (406,473,257,461,34),(415,589,275,597,36),(192,623,54,695,31),
         (419,831,279,803,31),(730,292,834,185,31),(729,423,863,384,29)]
verts,faces,uv=[],[],[]
def vertex(v,u):
    verts.append(v)
    uv.append((u[0]/1024,1-u[1]/1024))
    return len(verts)-1
def stem(a,b,r):
    t=(b-a).normalized()
    x=t.cross(Vector((0,0,1))).normalized()
    y=t.cross(x)
    for k in range(3):
        q=k*math.tau/3
        d=x*math.cos(q)+y*math.sin(q)
        u=(967,150)
        vertex(a+d*r,u)
        vertex(b+d*r*.65,u)
    start=len(verts)-6
    for i in range(3):
        a=start+2*i
        b=start+2*((i+1)%3)
        faces.append((a,b,b+1,a+1))
def leaf(p,angle,length):
    x,y,u,v,half=rng.choice(samples)
    axis=Vector((math.cos(angle),math.sin(angle),rng.uniform(-.49,.49))).normalized()
    side=Vector((-axis.y,axis.x,rng.uniform(-.78,.78))).normalized()
    normal=axis.cross(side).normalized()
    dx,dy=u-x,v-y
    mag=math.hypot(dx,dy)
    base=vertex(p,(x,y))
    prev=None
    for t,w in [(.22,.62),(.49,.92),(.76,.72)]:
        row=[]
        for k in [-1,0,1]:
            q=p+axis*t*length+side*k*w*length*.246+normal*(.084*math.sin(t*math.pi)-.047*abs(k))*length
            row.append(vertex(q,(x+dx*t-dy/mag*half*w*k,y+dy*t+dx/mag*half*w*k)))
        if prev:
            faces.extend([(prev[j],prev[j+1],row[j+1],row[j]) for j in [0,1]])
        else:
            faces.extend([(base,row[1],row[0]),(base,row[2],row[1])])
        prev=row
    tip=vertex(p+axis*length-normal*length*.055,(u,v))
    faces.extend([(prev[0],prev[1],tip),(prev[1],prev[2],tip)])

# X/Y is the capture plane. The branch extends from Y=0 to Y=1.
start=Vector((0,0,0))
for i in range(5):
    end=Vector((.023*math.sin(i*2),.13+i*.173,.03*math.sin(i)))
    stem(start,end,.008-.001*i)
    for sign in [-1,1]:
        direction=Vector((sign*(.292-.029*i),.19-.033*i,rng.uniform(-.1,.1)))
        point=end+direction
        stem(end,point,.004)
        for j in range(4):
            origin=end.lerp(point,.2+.24*j)
            a=math.atan2(direction.y,direction.x)
            leaf(origin,a+(-1 if j%2 else 1)*rng.uniform(.64,1.15),rng.uniform(.121,.203))
        leaf(point,a,rng.uniform(.115,.183))
    start=end
leaf(start,1.5,.157)
mesh=bpy.data.meshes.new('Leaf cluster')
mesh.from_pydata(verts,[],faces)
mesh.update()
layer=mesh.uv_layers.new()
for loop in mesh.loops:
    layer.data[loop.index].uv=uv[loop.vertex_index]
mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
obj=bpy.data.objects.new('TerminalSprig',mesh)
scene.collection.objects.link(obj)
obj.select_set(True)
mat=bpy.data.materials.new('Leaf veins')
mesh.materials.append(mat)
mat.use_nodes=True
nt=mat.node_tree
img=nt.nodes.new('ShaderNodeTexImage')
img.image=tex
bs=nt.nodes.get('Principled BSDF')
nt.links.new(img.outputs[0],bs.inputs[0])
bs.inputs['Roughness'].default_value=.71
bpy.ops.export_scene.gltf(filepath=str(cache/'sprig.glb'),use_selection=True,export_image_format='AUTO')
tex.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(cache/'sprig.blend'),compress=True)
scene.render.engine='CYCLES'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.film_transparent=True
scene.render.resolution_x=scene.render.resolution_y=768
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Diffuse')
scene.world.color=(1.04,1.05,1.08)
bpy.ops.object.light_add(type='SUN')
sun=bpy.context.object
sun.rotation_euler=Vector((.5,-.85,-.6)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=3.3
sun.data.angle=.24
bpy.ops.object.camera_add(location=(0,.5,3))
scene.camera=bpy.context.object
scene.camera.data.type='ORTHO'
scene.camera.data.ortho_scale=1.08
scene.render.filepath=str(cache/'twig.png')
bpy.ops.render.render(write_still=True)
