"""Run once in a disposable copy of Greenfield-Dehradun.blend after district.py."""
import bpy, json, math, random, bmesh
from pathlib import Path

cache = Path(bpy.data.filepath).parent/'.cache'
blocks, trees = json.loads((cache/'district.json').read_text())
rng = random.Random(82)
old=[]
for c in bpy.data.collections:
    if c.name[:2] in ('28','29','30','17'):
        for obj in list(c.objects):
            if c.name[:2] in ('28','29') or obj.name.startswith(('Garden tree','Grove')):
                old.append(obj)
bpy.data.batch_remove(old)
district = bpy.data.collections.new('32 | Dehradun district')
bpy.context.scene.collection.children.link(district)

def add(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    district.objects.link(obj)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mesh.materials.append(mat)
    return mesh,mat.node_tree

# Ground with a cutout at Greenfield's perimeter. North is positive Blender Y.
verts,faces=[],[]
for x0,y0,x1,y1 in [(-450,76,450,450),(-450,-450,450,-87),
                     (-450,-87,-142,76),(121,-87,450,76)]:
    start=len(verts)
    verts.extend([(x0,y0,.031),(x1,y0,.031),(x1,y1,.031),(x0,y1,.031)])
    faces.append(tuple(range(start,start+4)))
ground,nt=add('District streets',verts,faces)
uv=ground.uv_layers.new()
for loop in ground.loops:
    x,y,_=verts[loop.vertex_index]
    uv.data[loop.index].uv=(.5+x/900,.5+y/900)
tex=nt.nodes.new('ShaderNodeTexImage')
tex.image=bpy.data.images.load(str(cache/'district.jpg'))
tex.image.pack()
nt.links.new(tex.outputs[0],nt.nodes.get('Principled BSDF').inputs[0])

verts,faces,tones=[],[],[]
def face(points,color):
    start=len(verts)
    verts.extend(points)
    faces.append(tuple(range(start,len(verts))))
    tones.extend([color]*len(points))
def prism(x,y,w,d,z,h,color,top):
    corners=[(x-w,y-d),(x+w,y-d),(x+w,y+d),(x-w,y+d)]
    for a,b in zip(corners,corners[1:]+corners[:1]):
        face([(*a,z),(*b,z),(*b,z+h),(*a,z+h)],color)
    face([(*a,z+h) for a in corners],top)
def finish(name):
    mesh,nt=add(name,verts,faces)
    attr=mesh.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
    palette={c:tuple((n/255)**2.2 for n in bytes.fromhex(c))+(1,) for c in set(tones)}
    attr.data.foreach_set('color',[v for c in tones for v in palette[c]])
    node=nt.nodes.new('ShaderNodeVertexColor')
    node.layer_name='Color'
    nt.links.new(node.outputs[0],nt.nodes.get('Principled BSDF').inputs[0])
    verts.clear()
    faces.clear()
    tones.clear()

for poly,floors,roof in blocks:
    h=floors*3.1
    wall=rng.choice('cbb59e bba38e a89583 b6aaa0 c9c3b6 d4bc92 abc0b7 c49172 b59a91 9d7662'.split())
    cap=rng.choice('948a7d 81776c a39684 998f84 746a62 865a49 657879'.split())
    if sum(x*b-y*a for (x,y),(a,b) in zip(poly,poly[1:]+poly[:1]))<0:
        poly.reverse()
    for tri in roof:
        a,b,c=tri
        if (b[0]-a[0])*(c[1]-a[1])<(b[1]-a[1])*(c[0]-a[0]):
            tri.reverse()
        face([(*p,h) for p in tri],cap)
    for a,b in zip(poly,poly[1:]+poly[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy)
        if length<.001:continue
        def point(t,z,s=0):
            return (a[0]+t*dx+s*dy/length,a[1]+t*dy-s*dx/length,z)
        face([point(0,0),point(1,0),point(1,h+.38),point(0,h+.38)],wall)
        face([point(0,h+.38),point(1,h+.38),point(1,h+.38,-.23),point(0,h+.38,-.23)],'c9bda6')
        face([point(1,h,-.23),point(0,h,-.23),point(0,h+.38,-.23),point(1,h+.38,-.23)],'655b50')
        bays=int(length/2.9)
        for f in range(floors):
            z=f*3.1+.82
            for i in range(bays):
                u,v=(i+.21)/bays,(i+.79)/bays
                tint=rng.choice(['344047','414748','606567','263035','414043'])
                face([point(u,z,.08),point(v,z,.08),point(v,z+1.56,.08),point(u,z+1.56,.08)],tint)
    # Place stairwell, water tank or solar panel inside the largest roof triangle.
    def area(t):
        a,b,c=t
        return abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
    t=max(roof,key=area)
    x,y=[sum(axis)/3 for axis in zip(*t)]
    r=min(1.32,min(abs((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/max(.001,math.dist(a,b)) for a,b in zip(t,t[1:]+t[:1]))*.68)
    if r>.46:
        if rng.random()<.32:
            prism(x,y,r,r*.72,h,.24,'4d5252','2b4150')
        else:
            prism(x,y,r,r,h,1.8,wall,'b5a795')
            if rng.random()<.68:
                prism(x,y,r*.54,r*.54,h+1.8,1.17,'282827','403f39')
finish('District buildings')

# Share a small crown template across trees and bake variations into one batch.
bm=bmesh.new()
bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1)
template=[[tuple(v.co) for v in f.verts] for f in bm.faces]
bm.free()
for x,y,r in trees:
    colors=rng.choice([['454f29','627039','788241'],['303e27','485832','5f7036'],['495126','697436','8b8f43']])
    for k in range(3):
        a=rng.uniform(0,6.28)
        cx,cy=x+math.cos(a)*r*.48,y+math.sin(a)*r*.48
        cz=r*(1.77-.38*k)
        for tri in template:
            face([(cx+i*r*.86,cy+j*r*.83,cz+l*r*1.09) for i,j,l in tri],
                 colors[max(0,min(2,round(1+sum(p[2] for p in tri)*.59+rng.uniform(-.55,.55))))])
finish('District woodland')
len(blocks),len(trees)
