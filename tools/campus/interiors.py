"""Run on the saved pre-interiors checkpoint using Blender 5.2."""
import bpy, math, random
from pathlib import Path
from mathutils import Vector, Matrix
from math import pi, sin, cos
D=bpy.data
s=bpy.context.scene
root=Path(__file__).resolve().parents[3]
assets=root/'school-management-system/frontend/public/landscape'
assert D.collections.get('47 | Exterior viewpoints') and not D.collections.get('48 | Sports enclosures')
rng=random.Random(913)
def collection(name):
    c=D.collections.new(name)
    s.collection.children.link(c)
    return c
def obj(name,data,loc=(0,0,0)):
    o=D.objects.new(name,data)
    group.objects.link(o)
    o.location=loc
    return o
def rgb(h):
    return tuple((int(h[j:j+2],16)/255)**2.2 for j in (0,2,4))+(1,)
def finish(name,h,rough=.55,metal=0,texture=None,scale=.4,glow=0):
    m=D.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=rgb(h)
    nt=m.node_tree
    new=nt.nodes.new
    link=nt.links.new
    bs=nt.nodes.get('Principled BSDF')
    for key,val in [('Base Color',rgb(h)),('Roughness',rough),('Metallic',metal),('Emission Color',rgb(h)),('Emission Strength',glow)]:
        bs.inputs[key].default_value=val
    if texture:
        coord=new('ShaderNodeNewGeometry')
        mult=new('ShaderNodeVectorMath');mult.operation='SCALE'
        mult.inputs['Scale'].default_value=scale
        link(coord.outputs[0],mult.inputs[0])
        if texture=='noise':
            node=new('ShaderNodeTexNoise');node.inputs['Scale'].default_value=1
        else:
            node=new('ShaderNodeTexImage')
            node.image=D.images.load(str(assets/(texture+'.webp')),check_existing=True)
            if not node.image.packed_file:node.image.pack()
            node.projection='BOX';node.projection_blend=.15
        link(mult.outputs[0],node.inputs[0])
        mix=new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=.32 if texture!='oak_veneer_01' else .74
        mix.inputs[1].default_value=rgb(h)
        link(node.outputs[0],mix.inputs[2]);link(mix.outputs[0],bs.inputs[0])
        bump=new('ShaderNodeBump');bump.inputs['Strength'].default_value=.32
        bump.inputs['Distance'].default_value=.007
        link(node.outputs[0],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
    return m
def mesh(name,verts,faces,mat,loc=(0,0,0),bevel=0):
    data=D.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.materials.append(mat)
    o=obj(name,data,loc)
    if bevel:
        b=o.modifiers.new('Soft arris','BEVEL');b.width=bevel;b.segments=3;b.harden_normals=True
    return o
def box(name,x,y,z,w,d,h,m,b=0):
    v=[(i*w/2,j*d/2,k*h/2) for k in [-1,1] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    return mesh(name,v,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m,(x,y,z),b)
def tube(name,pts,r,m,closed=False):
    data=D.curves.new(name,'CURVE');data.dimensions='3D'
    data.bevel_depth=r;data.bevel_resolution=2;data.use_fill_caps=True
    sp=data.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,xyz in zip(sp.points,pts):p.co=(*xyz,1)
    sp.use_cyclic_u=closed
    data.materials.append(m)
    return obj(name,data)
def oval(x,y,z,rx,ry):
    return [(x+rx*cos(i*pi/80),y+ry*sin(i*pi/80),z) for i in range(160)]
def disc(name,x,y,z,a,b,m):
    return mesh(name,oval(x,y,z,a,b),[tuple(range(160))],m)
def label(t,x,y,z,w,m,italic=False,flat=False):
    data=D.curves.new('Lettering','FONT')
    data.font=D.fonts.load('C:/Windows/Fonts/georgia'+('i' if italic else '')+'.ttf',check_existing=True)
    data.body=t;data.align_x='CENTER';data.align_y='CENTER'
    data.extrude=.002 if flat else .023
    data.bevel_depth=0 if flat else .004
    data.resolution_u=10;data.materials.append(m)
    o=obj(t,data,(x,y,z));o.rotation_euler.x=0 if flat else pi/2
    letters.append((o,w))
    return o
letters=[]
def camera(name,loc,target,mm):
    c=D.cameras.new(name);c.lens=mm;c.clip_start=.052;c.clip_end=35000
    o=obj(name,c,loc);o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o

def mat(name):return D.materials[name]
green,brass,oak,white,iron,light,paving=[mat(n) for n in ['Bottle green enamel','Brass','Teak ceiling','Porcelain','Gate steel','Warm recessed LED','Pale granite paving']]
group=collection('48 | Sports enclosures')
# Move the entire wicket together. Only compress the rings to clear both sidelines.
for o in D.collections['44 | Cricket practice oval'].objects:
    if o.name.startswith(('Oval outfield','Cut outfield','Boundary rope')):
        o.matrix_world=Matrix.Translation((0,19.25,0))@Matrix.Diagonal((1,.94,1,1))@Matrix.Translation((0,-18,0))@o.matrix_world
    elif not o.name.startswith(('Teak bench','Pedestal')):o.location.y+=1.25
def fence(a,b,h):
    x,y=a;dx,dy=b[0]-x,b[1]-y
    L=math.hypot(dx,dy)
    ang=math.atan2(dy,dx)
    def rail(z,w,d,m):
        o=box('Sports rail',x+dx/2,y+dy/2,z,L,d,w,m)
        o.rotation_euler.z=ang
    rail(.105,.2,.12,green);rail(h,.072,.066,green)
    count=math.ceil(L/3.65)
    for j in range(count+1):
        box('Fence upright',x+dx*j/count,y+dy*j/count,h/2,.085,.085,h,green)
    # One mesh per side for the wire grid.
    verts=[];faces=[]
    def wire(t,z,w,d):
        i=len(verts)
        for u,v in [(t,z),(t+w,z),(t+w,z+d),(t,z+d)]:verts.append((x+dx*u/L,y+dy*u/L,v))
        faces.append((i,i+1,i+2,i+3))
    for j in range(1,int(L/.13)):wire(j*.13,.18,.009,h-.18)
    for j in range(2,int(h/.13)):wire(0,j*.13,L,.009)
    mesh('Powder coated mesh',verts,faces,iron)
def enclosure(name,x,y,u,v,cy,h):
    for a,b in [((x,y),(u,y)),((x,y),(x,v)),((x,v),(u,v)),((u,y),(u,cy-1.55)),((u,cy+1.55),(u,v))]:
        fence(a,b,h)
    for j in [-1,1]:box('Gateway',u,cy+j*1.55,1.66,.22,.22,3.32,green,.02)
    box('Sports portal',u,cy,3.12,.18,3.45,.49,green,.02)
    label(name,u+.111,cy,3.13,2.58,white).rotation_euler.z=pi/2
    box('Entrance pad',u+1.1,cy,.062,2.46,2.95,.102,paving)
enclosure('CRICKET',-132.45,.125,-79.45,38.4,7,2.32)
enclosure('FOOTBALL',-127,-45.51,-26, -.62,-23,2.75)
enclosure('ATHLETICS',-132.62,-56.42,-16.16,-46.17,-51,1.26)
box('Pitch access',-22.45,-23,.051,7.23,2.6,.096,paving)
box('Grounds path',-14.45,-45.52,.049,2.0,13.44,.095,paving)
box('Track access',-16.4,-39.8,.049,5.1,1.8,.095,paving)
box('South access',-14.45,-55.4,.048,2,9,.093,paving)
box('South turn',-16.5,-59,.047,4,1.99,.09,paving)
# Clear the ends of the track and lead the path around the new enclosure.
D.objects['Sports link'].location.y=-32.5;D.objects['Sports link'].dimensions.y=25
D.objects['Six lane straight'].dimensions.x=114
for o in D.collections['43 | Athletics - 100 m sprint straight'].objects:
    if o.name.startswith('Lane rule'):o.dimensions.x=114
for o in D.collections['46 | Greenfield - main entrance'].objects:
    if abs(o.location.x+15.4)<.05 and o.location.y<-55:o.location.x+=4.4
group=collection('49 | Reception and student services')
porcelain=finish('Honed warm terrazzo','cec6b5',.26,0,'brushed_concrete',.57)
wall=finish('Ivory limewash','f1eee4',.76,0,'plaster',.34)
walnut=finish('Quarter sawn oak','c28b52',.36,0,'oak_veneer_01',.61)
forest=finish('Deep teal lacquer','11443e',.38)
cloth=finish('Boucle moss','4a7363',.85,0,'noise',230)
leather=finish('Cognac hide','aa6139',.51,0,'noise',180)
ink=finish('Charcoal text','162629')
paper=finish('Cotton rag','faf3da',.75)
metal=finish('Satin champagne','ceab6b',.29,.78)
frost=finish('Opal diffuser','fff2d5',.32,0,glow=4)
neutral=finish('Task lighting','fff9ee',.4,0,glow=3.5)
screen=finish('Monitor black','121e2d',.32,0,glow=.44)
ocean=finish('Cyan text','5bdcda',glow=1.05)
ochre=finish('Pumpkin','e99d3d')
steel=finish('Satin stainless','a0a9aa',.21,.85)
def area(name,p,q,power,w,d,color):
    data=D.lights.new(name,'AREA');data.energy=power
    data.shape='RECTANGLE';data.size=w;data.size_y=d;data.color=color
    o=obj(name,data,p)
    o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    return o
warm=(1,.78,.55);cool=(.81,.91,1)
def text(t,x,y,z,w,m=white,angle=0):
    o=label(t,x,y,z,w,m)
    o.rotation_euler.z=angle
    o.data.extrude=.007;o.data.bevel_depth=.001
    return o
def turned(name,x,y,z,profile,m,n=24):
    verts=[(r*cos(i*2*pi/n),r*sin(i*2*pi/n),h) for h,r in profile for i in range(n)]
    faces=[(i+j*n,(i+1)%n+j*n,(i+1)%n+(j+1)*n,i+(j+1)*n) for j in range(len(profile)-1) for i in range(n)]
    o=mesh(name,verts,faces,m,(x,y,z))
    for p in o.data.polygons:p.use_smooth=True
    return o
def plant(x,y,z,k=1):
    pot=turned('Glazed ceramic',x,y,z,[(0,.165),(.03,.19),(.41,.24),(.435,.22),(.42,.2),(.36,.2),(.36,0)],porcelain)
    pot.scale*=k
    verts=[];faces=[]
    for i in range(27):
        a=i*2.4
        r=rng.uniform(.2,.49);h=rng.uniform(.47,1.26)
        for j in range(9):
            t=j/8
            for b in [-1,0,1]:
                v=r*t**1.25;w=b*.074*sin(pi*t)**.7
                verts.append((v*cos(a)-w*sin(a),v*sin(a)+w*cos(a),.36+h*t-.45*t**4*r-.025*abs(b)))
            q=len(verts)-3
            if j:
                for u in [q,q+1]:faces.append((u-3,u-2,u+1,u))
    o=mesh('Lance leaves',verts,faces,cloth,(x,y,z));o.scale*=k
    o.data.materials.append(green)
    for p in o.data.polygons:p.material_index=(p.index//16)%2;p.use_smooth=True
def change(o,m):
    if o.material_slots:
        o.material_slots[0].link='OBJECT';o.material_slots[0].material=m
def soften(o,w):
    if o.type!='MESH' or o.modifiers:return
    b=o.modifiers.new('Edge highlights','BEVEL');b.width=w;b.segments=3;b.harden_normals=True
for c in list(D.collections):
    if c.name[:2] not in ('11','12','13','14','15','25','26'):continue
    for o in c.objects:
        n=o.name.split('.')[0]
        if n in ['Ceiling','Lining','Partition','Hall partition','Rear wall','Corridor lintel']:change(o,wall)
        if n in ['Ground floor','Stone floor']:change(o,porcelain)
        if n in ['Work surface','Counter','Shelf','Wood slat','Door']:change(o,walnut)
        if n in ['Backrest','Back','Seat']:change(o,cloth);soften(o,.044)
        if n in ['Countertop','Work surface','Notebook','Keyboard','Monitor','Cabinet','Reception desk','Desk frame','Book']:soften(o,.012)
        if n in ['Light panel','LED']:change(o,neutral)
        if n=='Softbox':
            o.data.energy=63;o.data.color=(1,.92,.8);o.data.shape='RECTANGLE';o.data.size=1.61;o.data.size_y=.55
        if n=='Corridor downlight':o.data.energy=94;o.data.color=warm
        if n=='Reception light':o.data.energy=140;o.data.color=warm
        if n=='Rear panel':change(o,forest)
        if n=='Display':change(o,screen)
for x in [49,81]:
    for dx in [-1,1]:
        plant(x+dx*3.94,-46.7,.13,1.33)
        for j in range(16):
            box('Acoustic oak fin',x+dx*(2.55+j*.154),-45.38,2.025,.092,.18,3.78,walnut,.008)
        for j in range(3):
            box('Upholstered cushion',x+dx*3.88,-51.75+j,.702,.78,.966,.168,cloth,.065)
            pillow=box('Lounge pillow',x+dx*4.12,-51.75+j,1.05,.29,.78,.61,leather if j==1 else cloth,.095)
            pillow.rotation_euler.y=dx*.18
        turned('Cafe table',x+dx*2.82,-50.7,.13,[(0,.34),(.04,.35),(.065,.06),(.49,.05),(.52,.48),(.574,.48),(.574,0)],walnut)
        plant(x+dx*2.82,-50.7,.708,.28)
        for i in range(2):
            tube('Cable',[(x+dx*(1.6+i*.65),-48.5,3.95),(x+dx*(1.6+i*.65),-48.5,2.96-i*.25)],.01,iron)
            turned('Pendant',x+dx*(1.6+i*.65),-48.5,2.68-i*.25,[(0,.245),(.04,.245),(.25,.082),(.31,.05),(.31,0)],metal)
            disc('Pendant lens',x+dx*(1.6+i*.65),-48.5,2.679-i*.25,.23,.23,frost)
        area('Pendant pool',(x+dx*1.9,-48.5,2.38),(x+dx*1.9,-48.5,1),36,.85,.36,warm)
        area('Scallop',(x+dx*2.54,-46.09,3.7),(x+dx*2.54,-45.3,2),41,.65,.32,warm)
        for j in range(15):
            box('Wall batten',x+dx*4.864,-54.81+.156*j,2.01,.093,.105,3.73,walnut,.006)
    for i in range(9):
        for a,b,w,d in [(x-4+i,-50,.008,9.81),(x,-54+i,9.75,.008)]:
            box('Terrazzo inlay',a,b,.132,w,d,.002,metal)
    box('Desk kick light',x,-48.786,.225,5.36,.014,.036,light)
    box('Marble desk face',x,-48.82,.756,2.31,.09,.711,porcelain,.018)
    text('RECEPTION',x,-48.88,.76,1.47,green)
    box('Backlit reveal',x,-45.46,3.818,9.58,.088,.052,frost)
    area('Grazing light',(x,-45.68,3.77),(x,-45.28,2.47),91,4.8,.24,warm)
    for j in range(10):
        box('Timber raft',x,-47.08-j*.24,3.905,7.66,.14,.13,walnut,.008)
    area('Window bounce',(x,-54.77,2.53),(x,-49,1.41),165,4.6,2.1,cool)

group=collection('50 | Academic gallery')
box('Reception surround',56.18,6,2,.14,3.85,3.85,forest,.015)
text('GREENFIELD',56.27,6,2.68,2.81,white,pi/2)
text('STUDENT SERVICES',56.27,6,2.16,2.28,metal,pi/2)
box('Welcome desk',57.77,6,.694,.835,2.65,1.16,walnut,.06)
box('Solid surface',57.77,6,1.29,.91,2.76,.092,porcelain,.032)
for i in range(34):box('Reeded front',58.196,4.74+i*.076,.696,.068,.041,1.04,walnut,.007)
box('Desk plaque',58.243,6,.77,.045,1.68,.46,forest,.02)
text('RECEPTION',58.275,6,.78,1.32,white,pi/2)
box('Display stand',57.69,6.63,1.51,.115,.114,.345,steel)
box('Display back',57.69,6.63,1.77,.075,.81,.48,iron,.025)
plant(57.75,5.08,1.344,.345)
area('Welcome pool',(57.8,6,3.7),(56.31,6,1.73),99,2.25,.55,warm)
area('Desk light',(59.8,6,3.55),(57.61,6,.81),81,1.6,.65,warm)
for j in range(40):
    box('Floor seam',56+j,6,.112,.009,3.79,.002,metal)
    for y in [4.42,7.5]:box('Oak ceiling ribs',56.5+j,y,3.94,.963,.36,.133,walnut,.009)
for y in [4.67,7.26]:
    box('Linear light',76,y,3.948,39.78,.044,.082,frost)
    box('Border',76,y,.113,39.8,.052,.003,green)
for x in (64,74,84,94):
    for j in range(5):
        a=x-.88+j*.45
        box('Locker',a,7.657,1.142,.439,.38,2.04,forest if j!=2 else cloth,.019)
        box('Lock plate',a-.107,7.446,1.21,.072,.028,.134,metal,.009)
        for k in range(4):box('Vent',a,7.46,1.824+k*.044,.247,.029,.013,iron)
        text(str((x-64)//10*5+j+1).zfill(2),a,7.443,1.626,.117,white)
    area('Locker wash',(x,6.85,3.87),(x,7.57,1.2),49,1.8,.42,warm)
for x in (61,71,81,91):
    for dx in [-1,1]:box('Entrance lining',x+dx*1.04,7.812,1.485,.127,.207,2.77,walnut,.013)
    box('Backlit transom',x,7.788,2.782,2.21,.105,.037,light)
    tube('Bar handle',[(x-.906,8.97,1.01),(x-.805,8.97,1.01),(x-.805,9.32,1.01)],.018,steel)
    area('Clerestory bounce',(x,4.32,2.56),(x,8,1.64),101,3,2,cool)
for x in [66.21,76.16,86.25,95.29]:plant(x,7.24,.115,.8)
group=collection('51 | Studios and laboratories')
for j,x in enumerate((61,71,81,91)):
    rear=next(o for o in D.collections['11 | Student entrance'].objects if o.name.startswith('Rear wall') and abs(o.location.x-x)<.1)
    rear.hide_render=True;rear.hide_viewport=True
    box('Board bay',x,18,2.05,6.18,.21,4.1,wall)
    for side in [-1,1]:
        a=x+3.99*side
        for z,h in [(.901,1.807),(3.95,.27)]:box('Window apron',a,18,z,1.83,.215,h,wall)
        for dx in (-.9,.9,0):box('Mullion',a+dx,18,2.817,.064,.164,2.06,iron)
        box('Backing glass',a,18,2.817,1.746,.024,2.03,mat('Low iron glazing'))
        for z in [1.82,3.82,3.36]:box('Transom',a,18,z,1.805,.133,.063,iron)
        for k in range(7):box('Venetian blind',a,17.793,3.765-k*.092,1.79,.102,.02,walnut).rotation_euler.x=.32
        area('Diffuse daylight',(a,17.664,2.78),(a,13.2,1.17),152,1.68,1.8,cool)
        box('Side skirting',x+side*4.87,13,.214,.044,9.81,.195,forest)
        box('Ceiling channel',x+side*4.7,13,3.979,.45,9.89,.122,walnut,.011)
        box('Cove',x+side*4.42,13,3.954,.05,9.77,.035,frost)
        for row in range(3):
            a=x+side*2.49;y=10.5+row*2.05
            for dx in [a-.75,a+.75]:
                if j<2:
                    box('Notebook paper',dx,y,1.034,.392,.292,.009,paper)
                    for k in range(7):box('Ruled page',dx,y-.092+k*.033,1.04,.325,.002,.001,cloth)
                    box('Writing pen',dx+.255,y,.973,.014,.177,.014,forest,.005).rotation_euler.z=rng.uniform(-.41,.37)
                elif j==2:
                    box('Specimen stage',dx+.482,y,1.173,.19,.189,.027,iron,.006)
                    tube('Focus wheel',[(dx+.524,y-.053,1.29),(dx+.524,y+.06,1.29)],.042,ink)
                    for k in range(3):tube('Objective',[(dx+.405+k*.04,y,1.331),(dx+.405+k*.04,y,1.235)],.013,steel)
                    v=y-.245
                    turned('Measuring glass',dx,v,.962,[(0,.08),(.225,.08),(.233,.086),(.235,.073),(.016,.073)],mat('Guardhouse glazing'))
                    turned('Sample',dx,v,.974,[(0,.071),(.091,.071),(.092,0)],ochre if side==1 else ocean)
                    for step in range(5):box('Graduation',dx,v-.082,1.027+.03*step,.034,.004,.004,white)
                else:
                    for k,w in enumerate([.22,.44,.3,.38,.19,.14]):box('Code line',dx-.285+w*.5+(k%2)*.055,y+.104,1.461-.045*k,w,.008,.014,ocean if k%3 else ochre)
                    box('Mouse',dx+.33,y-.225,1.009,.098,.163,.07,iron,.032)
                    for k in range(4):box('Key row',dx,y-.267+.042*k,1.019,.446,.028,.015,steel,.004)
                    tube('Cord',[(dx+.33,y-.15,.99),(dx+.39,y+.26,.973),(dx+.23,y+.42,.967)],.006,iron)
    for k in range(9):
        box('Ceiling joint',x,9+k,4.034,8.42,.012,.012,mat('Brushed aluminium'))
        box('Tile joint',x,9+k,.112,9.77,.006,.002,metal)
        box('Tile joint',x-4+k,13,.112,.006,9.69,.002,metal)
    area('Board illumination',(x,16.61,3.769),(x,17.48,2.25),56,3.61,.21,warm)
    box('Wall washer',x,16.66,3.843,4.61,.17,.139,iron,.016)
    box('Board light',x,16.65,3.77,4.49,.118,.02,neutral)
    u=x+4.779
    tube('Clock bezel',[(u,12,2.71),(u+.08,12,2.71)],.324,iron)
    tube('Clock face',[(u-.01,12,2.71),(u,12,2.71)],.295,paper)
    for k in range(12):
        a=k*pi/6
        tube('Hour marker',[(u-.02,12+t*cos(a),2.71+t*sin(a)) for t in [.232,.272]],.009,iron)
    for a,l in [(2.64,.157),(.49,.22)]:tube('Clock hand',[(u-.031,12,2.71),(u-.031,12+l*cos(a),2.71+l*sin(a))],.012,iron)
    for k,t in enumerate([['VERSE','PROSE','DRAMA'],['ALGEBRA','GEOMETRY','NUMBER'],['OPTICS','BOTANY','ENERGY'],['LOGIC','DATA','SYSTEMS']][j]):
        text(t,x-4.737,10.4+k*2.6,2.283,.466,white,pi/2)
    if j==2:
        for n,(chem,symbol) in enumerate([('OXYGEN','O'),('CARBON','C'),('IRON','Fe'),('SODIUM','Na')]):
            y=10+n*1.52
            box('Element study',x+4.706,y,2.031,.058,1.21,1.44,forest if n%2 else cloth,.014)
            text(symbol,x+4.663,y,2.19,.42,white,-pi/2)
            text(chem,x+4.663,y,1.64,.685,white,-pi/2)
group=collection('52 | Interior photography')
def camera(name,loc,target,mm):
    c=D.cameras.new(name);c.lens=mm;c.clip_start=.052;c.clip_end=35000
    o=obj(name,c,loc);o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o

views=[('Reception',(49,-54.43,1.61),(49,-46.7,1.9),21),('Corridor',(59.33,5.44,1.69),(75,6.48,1.73),23),('Student services',(62.16,6,1.62),(56.64,6,1.98),23)]
for i,name in enumerate(['English','Mathematics','Science lab','Computing lab']):
    x=61+i*10
    views.append((name,(x+.39,9.10,1.84),(x-.29,15.93,1.55),16))
for n,p,q,f in views:camera('Interior - '+n,p,q,f)
bpy.context.view_layer.update()
for o,w in letters:o.scale*=w/max(o.dimensions.x,.01)
s.camera=D.objects['Interior - Reception']
s.render.filepath='//Greenfield-Interior-Render.png'
for scr in D.screens:
    for a in scr.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;v.camera=s.camera;v.region_3d.view_perspective='CAMERA'
            v.overlay.show_overlays=False;v.shading.type='SOLID';v.shading.color_type='MATERIAL'
            v.shading.show_cavity=True;v.shading.cavity_type='WORLD'
bpy.context.view_layer.update()
print('INTERIORS',len(s.objects),len(views),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Greenfield-Interiors.blend'),compress=True)
