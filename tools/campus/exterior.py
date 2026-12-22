"""Greenfield exterior pass. Run on a copy of Greenfield-City-Buildings.blend."""
import bpy,math,random,os
from pathlib import Path
from math import sin,cos,pi
from mathutils import Vector,Matrix
D=bpy.data
s=bpy.context.scene
root=Path(bpy.data.filepath).parent
assert Path(bpy.data.filepath).name=='Greenfield-City-Buildings.blend'
assets=root/'school-management-system/frontend/public/landscape'
rng=random.Random(121)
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
stone=finish('Pearl limestone','ebdeca',.54,0,'stone',.22)
tile=finish('Honed ashlar','c4b7a5',.51,0,'brushed_concrete',.36)
plaster=finish('Buff render','dfd1b6',.65,0,'plaster')
wood=finish('Teak ceiling','e3a66c',.43,0,'oak_veneer_01')
green=finish('Bottle green enamel','094534',.25,.27)
bronze=finish('Bronze fascia','866947',.33,.65)
iron=finish('Gate steel','272d32',.33,.63)
white=finish('Chalk white','fff9eb')
amber=finish('Safety amber','fdb22a')
glass=finish('Guardhouse glazing','abc4c4',.089,.085)
glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.87
lamp=finish('Warm recessed LED','ffdfaa',glow=9)
paving=finish('Pale granite paving','c6bdb1',.68,0,'rectangular_paving',.4)
grass=finish('Sports ryegrass','739441',.82,0,'leafy_grass',.26)
green2=finish('Mown stripe','65893a',.83,0,'leafy_grass',.26)
blue=finish('Blue EPDM','34699c',.78,0,'noise',110)
earth=finish('Rolled wicket','d3b681',.8,0,'noise',16)
red=finish('Corner pennants','e85623')
asphalt=finish('Gate drive','59575a',.85,0,'clean_asphalt',.3)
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
def archive(o):
    o.hide_render=True;o.hide_viewport=True
# Keep the original oval and conflicting paths recoverable.
for o in D.collections['08 | Athletics'].objects:
    if o.name.startswith(('Track','Lane')): archive(o)
    else:
        o.location.y-=9
        o.location.z+=.09
for name in ['West footpath','Walkway']:archive(D.objects[name])
for name in ['Street light.005','Street arm.005','LED fixture.005']:D.objects[name].location.x-=16
group=collection('42 | Football and west sports garden')
# Keep the original goals, nets and pitch dimensions.
D.objects['Line.001'].location.x-=2.15
for j in range(14):
    box('Mowing pass',-125.5+(j+.5)*96.7/14,-23,.115,96.7/14,44,.007,grass if j%2 else green2)
tube('Centre circle',oval(-77.15,-23,.135,7.2,7.2),.057,white,True)
disc('Kickoff',-77.15,-23,.14,.2,.2,white)
for x,sign in [(-123,1),(-31.3,-1)]:
    tube('Six yard box',[(x,-30,.14),(x+sign*5,-30,.14),(x+sign*5,-16,.14),(x,-16,.14)],.052,white)
    disc('Penalty spot',x+sign*8,-23,.14,.15,.15,white)
    for y in [-43,-3]:
        tube('Corner post',[(x,y,.12),(x,y,1.53)],.025,white)
        mesh('Flag',[(x,y,1.54),(x+.43,y+.1,1.39),(x,y,1.25)],[(0,1,2)],red)
box('West concourse',-76,-59,.048,115,2.4,.09,paving,.025)
box('Sports link',-18.6,-40,.047,2.3,40,.09,paving,.025)
box('Cricket approach',-66,7,.047,31,1.9,.09,paving,.018)
box('Garden path',-51,11,.047,1.8,10,.095,paving,.018)
group=collection('43 | Athletics - 100 m sprint straight')
box('Six lane straight',-75,-51,.065,116,8.2,.14,blue,.04)
for j in range(7):box('Lane rule',-75,-54.66+1.22*j,.14,115.8,.053,.008,white)
for x in [-126,-26]:box('Timing stripe',x,-51,.145,.085,7.32,.008,white)
for j in range(6):
    y=-54.05+j*1.22
    for x in [-127.2,-24.8]:label(str(j+1),x,y,.154,.59,white,flat=True).rotation_euler.z=-pi/2
    for k in range(1,10):box('Split mark',-126+k*10,y-.51,.146,.046,.2,.008,amber)
for y in [-55.3,-46.7]:
    tube('Finish sensor',[(-26,y,.1),(-26,y,1.18)],.044,iron)
    box('Photo finish',-26,y,1.15,.23,.18,.15,amber,.02)
group=collection('44 | Cricket practice oval')
cx,cy=-106,18
disc('Oval outfield',cx,cy,.068,26,19.7,grass)
for j in range(10,0,-1):disc('Cut outfield',cx,cy,.08-j*.001,2.38*j,1.81*j,grass if j%2 else green2)
tube('Boundary rope',oval(cx,cy,.126,25.15,18.95),.069,white,True)
box('Cricket square',cx,cy,.09,5.6,23.5,.018,green2)
box('Rolled wicket',cx,cy,.104,3.05,22.56,.025,earth,.012)
for sign in [-1,1]:
    y=cy+sign*10.0584
    for dx in [-.102,0,.102]:
        tube('Ash stump',[(cx+dx,y,.12),(cx+dx,y,.831)],.018,amber)
    for dx in [-.052,.052]:tube('Bail',[(cx+dx-.05,y,.842),(cx+dx+.05,y,.842)],.012,wood)
    for dy,w in [(0,2.64),(-sign*1.22,3.66)]:box('Crease',cx,y+dy,.12,w,.047,.005,white)
    for dx in [-1.32,1.32]:box('Return crease',cx+dx,y-.25*sign,.12,.04,1.94,.006,white)
for j in range(4):
    x=-77+j*3.3
    for z,y in [(.47,11),( .47,11.21),(.86,11.38)]:box('Teak bench',x,y,z,2.8,.185,.094,wood,.018)
    for dx in [-1,1]:box('Pedestal',x+dx,11.2,.25,.22,.49,.5,iron,.018)
group=collection('45 | Campus perimeter')
def wall(x,y,X,Y):
    length=math.hypot(X-x,Y-y);count=math.ceil(length/4.6)
    dx,dy=(X-x)/length,(Y-y)/length
    def part(n,f,z,w,d,h,m):
        o=box(n,x+dx*f,y+dy*f,z,w,d,h,m)
        o.rotation_euler.z=math.atan2(dy,dx)
    part('Dado',length/2,.35,length,.31,.75,tile)
    part('Boundary render',length/2,1.03,length,.26,.65,plaster)
    part('Drip edge',length/2,1.38,length,.35,.095,stone)
    for z in [1.52,1.75,1.98]:part('Steel rail',length/2,z,length,.08,.067,iron)
    for i in range(count+1):
        part('Pier',i*length/count,1.06,.42,.43,2.12,stone)
        part('Cap',i*length/count,2.14,.51,.51,.095,bronze)
    for i in range(count*4):part('Intermediate upright',(i+.5)*length/(count*4),1.7,.05,.05,.61,iron)
gx=-3.3
wall(-133,-65,gx-9.8,-65)
wall(gx+11.65,-65,114,-65)
wall(114,-65,114,-33)
wall(114,-9,114,39.5)
wall(-133,39.5,114,39.5)
wall(-133,-65,-133,39.5)
group=collection('46 | Greenfield - main entrance')
def gate(n,x,y,z,w,d,h,m,b=.018):
    return box(n,gx+x,y-65,z,w,d,h,m,b)
gate('Entry apron',0,1,.086,9.2,12,.048,asphalt,.012)
for side in [-1,1]:
    gate('Pedestrian paving',side*8,.64,.136,6.8,6.48,.26,paving,.05)
    gate('Kerb',side*4.64,.64,.19,.26,6.55,.22,stone,.034)
    for i in range(5):
        gate('Threshold dash',side*4.23,-3.8+i*2.15,.117,.07,1.12,.009,white,0)
    for y in [-1.04,2.43]:
        gate('Canopy support',side*(8.47 if side<0 else 7.02),y,2.7,.76,.8,5.39,tile,.034)
        gate('Bronze edge',side*(8.47 if side<0 else 7.02)-.33*side,y-.409,2.7,.065,.047,5.29,bronze,.008)
    for i in range(16):
        gate('Sliding grille',side*(3.56+i*.217),-.13,1.21,.061,.105,2.13,iron,.008)
    for z in [.27,2.11,2.29]:
        gate('Gate stile',side*5.18,-.13,z,3.44,.17,.102,iron)
    for x in [3.49,6.87]:gate('Box section',side*x,-.13,1.24,.14,.19,2.25,iron)
    gate('Access motor',side*3.85,1.4,.586,.31,.46,.965,amber,.05)
    gate('Reader',side*3.85,1.4,1.096,.34,.46,.17,iron,.045)
    gate('Pass indicator',side*3.85,1.16,1.1,.18,.016,.042,lamp,.004)
    gate('Raised barrier',side*3.85,1.44,2.85,.08,.114,3.35,white)
    for j in range(5):gate('Safety band',side*3.85,1.44,1.52+j*.63,.085,.117,.19,red,.004)
gate('Canopy',-.6,.5,5.271,21.6,5.5,.39,bronze,.052)
gate('Shadow line',-.6,.49,5.06,21.45,5.4,.09,iron)
for i in range(1,14):
    gate('Stone joint',-10.31+19.42*i/14,-1.676,6.03,.008,.003,1.16,tile,0)
for j in range(27):gate('Teak slat',-.6,-2.1+.201*j,4.99,21.32,.196,.094,wood,.006)
gate('Fascia',-.6,.53,6.03,19.42,4.41,1.17,stone,.04)
gate('Top coping',-.6,.53,6.65,19.51,4.49,.082,tile)
for x in [-8,-5,-2.5,0,2.5,5,8]:
    for y in [-1.45,1.88]:
        tube('Recessed trim',[(gx+x,y-65,4.924),(gx+x,y-65,4.962)],.119,iron)
        tube('Downlight',[(gx+x,y-65,4.914),(gx+x,y-65,4.932)],.084,lamp)
for x in [-6,0,6]:
    data=D.lights.new('Warm downwash','AREA');data.energy=155;data.shape='DISK';data.size=2.2;data.color=(1,.7,.42)
    obj('Downwash',data,(gx+x,-65.75,4.89))
gate('Guard post base',-7.68,.4,.73,4.03,3.58,1.22,stone,.031)
gate('Guard sill',-7.68,.4,1.36,4.13,3.67,.09,bronze)
gate('Glass corner',-7.68,-1.34,2.2,3.97,.039,1.64,glass,.002)
gate('Glass side',-5.72,.4,2.2,.039,3.47,1.64,glass,.002)
gate('Security rear',-7.68,2.14,2.18,4,.14,2.12,plaster)
gate('Watch desk',-7.68,-.47,1.44,3.7,1,.1,wood)
gate('Desk lamp',-7.17,-.5,2.98,.62,.28,.025,lamp,.005)
data=D.lights.new('Desk light','AREA');data.energy=48;data.size=1;data.color=(1,.74,.48)
obj('Watch house light',data,(gx-7.3,-65.3,2.89))
gate('Monitor',-7.13,-.55,1.76,.86,.115,.56,iron)
for j in range(5):gate('Mullion',-9.65+j*.984,-1.377,2.2,.057,.075,1.67,iron,.004)
for j in range(4):gate('Jamb',-5.69,-1.35+1.15*j,2.2,.06,.064,1.67,iron,.004)
gate('Guard post roof',-7.65,.32,3.16,4.96,4.52,.28,stone,.04)
gate('Clerestory',-7.65,.5,4.11,3.55,3.07,1.69,glass)
for j in range(5):gate('Upper mullion',-9.41+j*.88,-1.05,4.1,.062,.076,1.66,iron)
gate('Monument core',9.57,-.34,2.31,4.39,1.66,4.41,tile)
for i in range(4):
    for j in range(6):
        gate('Limestone panel',7.933+1.092*i,-1.2,.556+.72*j,1.084,.104,.714,stone,.005)
for i in range(7):gate('Sun fin',9.95+i*.253,.17,4.76,.105,.69,1.49,bronze,.012)
label('Greenfield International School',gx+.22,-66.739,6.026,14.85,green)
for t,z,w in [('Greenfield',2.48,3.04),('International School',1.95,3.65),('Learn • Grow • Belong',1.49,2.69)]:
    label(t,gx+9.57,-66.265,z,w,green,z<1.6)
def crest(x,y,z,k):
    def p(a,b):return (x+a*k,y,z+b*k)
    tube('Tree trunk',[p(0,-.48),p(0,.02),p(0,.31)],.041*k,green)
    for side in [-1,1]:
        tube('Bough',[p(0,-.32),p(.08*side,-.12),p(.31*side,.14)],.026*k,green)
        tube('Root',[p(0,-.435),p(.23*side,-.46)],.031*k,green)
    def leaf(a,b,ang,size):
        pts=[]
        for j in range(20):
            q=j*pi/10
            u,v=cos(q)*size,sin(q)*size*.44*(1-abs(cos(q))*.62)
            pts.append(p(a+u*sin(ang)+v*cos(ang),b+u*cos(ang)-v*sin(ang)))
        o=mesh('Laurel leaf',pts,[tuple(range(20))],green)
        o.modifiers.new('Cast leaf','SOLIDIFY').thickness=.027
        mod=o.modifiers.new('Enamel edge','BEVEL');mod.width=.008;mod.segments=2
    leaf(0,.446,0,.152)
    for side in [-1,1]:
        for a,b,ang in [(.135,.33,.38),(.29,.282,.8),(.427,.151,.92),(.455,-.015,1.3),(.399,-.16,1.57),(.302,-.276,1.82),(.165,.115,-.36),(.27,-.018,1.12)]:
            leaf(side*a,b,side*ang,.125)
crest(gx-8.32,-66.79,6.055,1.21)
crest(gx+9.57,-66.32,3.57,1.39)
for x in [-7.86,9.52]:
    gate('Planter',x,-1.94,.48,4.12,1.06,.49,tile,.041)
    gate('Topsoil',x,-1.94,.73,4.01,.965,.023,earth)
    for j in range(9):
        src=D.objects['Garden hedges.001']
        bush=src.copy();group.objects.link(bush)
        bush.location=(gx+x-1.78+.446*j,-66.94,.747)
        bush.scale*=rng.uniform(.39,.56)
        bush.rotation_euler.z=rng.random()*6.28
        bush.hide_render=False;bush.hide_viewport=False
for j in range(18):gate('Speed cushion',-4.25+.5*j,-2.86,.13,.495,.369,.068,amber if j%3==0 else iron,.03)
gate('Crosswalk pad',0,-6.88,.064,13.4,3.33,.083,asphalt,.036)
for j in range(13):gate('Pedestrian crossing',-5.4+.9*j,-6.88,.107,.48,2.7,.002,white,0)
for x,y,k,rot in [(-13,-66.6,1.34,.74),(14.2,-65.8,1.51,-1),(-10,-60,1.12,2),(10.8,-59,1.15,-2.3),(-12.1,-56.4,1.07,-.3),(-9.8,-78.8,1.32,-2.2),(10.3,-78.8,1.36,1.94)]:
    for src in D.collections['36 | Branching trees'].objects:
        if abs(src.location.x+135.6)<.03 and abs(src.location.y)<.03:
            branch=src.copy();group.objects.link(branch)
            branch.location=(gx+x,y,-.062)
            branch.rotation_euler.z+=rot;branch.scale*=k
for student in D.collections['20 | Students'].objects:
    if -125<student.location.x<-28 and -45<student.location.y<-1:student.location.z+=.11
sky=s.world.node_tree
sky.links.new(sky.nodes['Environment Texture'].outputs[0],sky.nodes['Background.001'].inputs[0])
sky.nodes['Background.001'].inputs[1].default_value=.83
bpy.context.view_layer.update()
for o,w in letters:o.scale*=w/max(o.dimensions.x if o.rotation_euler.z==0 else o.dimensions.y,.01)
group=collection('47 | Exterior viewpoints')
def camera(name,loc,target,mm):
    c=D.cameras.new(name);c.lens=mm;c.clip_start=.052;c.clip_end=35000
    o=obj(name,c,loc);o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o
gatecam=camera('01 - Main gate',(gx,-82.6,1.63),(gx,-65,3.18),22)
sportcam=camera('02 - Sports grounds',(-72,-90,133),(-73,-17,0),29)
walk=camera('03 - Walk in',(gx,-71,1.69),(gx,-44,1.76),23)
camera('04 - Cricket square',(-117,3,2.15),(-106,18,1.2),27)
camera('05 - Finish line',(-21,-56,1.75),(-48,-50,1.5),27)
s.camera=gatecam
s.render.filepath='//Greenfield-Entrance-Cycles.png'
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=48;s.cycles.use_denoising=True
s.cycles.preview_samples=8;s.cycles.max_bounces=5;s.cycles.transparent_max_bounces=8
s.render.resolution_x=1600;s.render.resolution_y=900;s.render.resolution_percentage=100
s.render.use_border=False;s.render.image_settings.file_format='PNG';s.render.use_simplify=True
s.render.simplify_subdivision=1
sun=D.objects['Evening'];sun.rotation_euler=Vector((.76,.81,-.65)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=4.35;sun.data.angle=.026
for screen in D.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            space=a.spaces.active
            space.clip_end=35000;space.clip_start=.05
            space.overlay.show_overlays=False
            space.shading.type='SOLID';space.shading.color_type='MATERIAL'
            space.shading.light='STUDIO'
            space.region_3d.view_perspective='CAMERA';space.region_3d.view_camera_zoom=8
            space.camera=gatecam
D.texts.new('Start here - Exterior').write('01 - Main gate is active. F12 renders in Cycles. Select any of the five cameras in collection 47 and use Ctrl Numpad 0. For a free walk leave camera view with Numpad 0 and run Walk Navigation from F3. WASD moves, mouse turns, Enter accepts. For a 1.69 m start choose 03 and use Camera to View only if you intend to move that camera. The cricket oval is a practice ground. Collection 08 retains the hidden original track.')
bpy.context.view_layer.update()
print('LABELS',[(o.name,tuple(o.dimensions)) for o,w in letters[-4:]],flush=True)
print('BUSH',tuple(bush.dimensions),tuple(bush.location),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Greenfield-Exterior.blend'),compress=True)

