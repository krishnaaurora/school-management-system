"""Finish the existing market elevations without replacing their footprints."""
from math import sin,cos,pi,tau,dist
from pathlib import Path
from collections import defaultdict,Counter
from PIL import Image,ImageDraw
import json,random
import numpy as np
from shapely import orient_polygons,Polygon
root=Path(__file__).resolve().parents[3]
cache=root/'.cache'
rng=random.Random(212)
stats=Counter()
layers=defaultdict(list)
architecture=json.loads((cache/'city-architecture.json').read_text())
streets=json.loads((cache/'street-mesh.json').read_text())
# Sixteen interiors, with independent furniture, wall tone, light and drapery.
# Baked recess shading is concentrated under the lintel and inside each jamb.
rooms=Image.new('RGB',(1024,1024))
def rgb(c,s):
    return tuple(min(255,int(k*s)) for k in c)
for i in range(16):
    room=Image.new('RGB',(256,256))
    draw=ImageDraw.Draw(room)
    wall=rng.choice([(189,169,140),(132,150,153),(178,169,155),(155,158,138)])
    light=i in (1,5,6,11,13)
    for j in range(256):
        draw.line((0,j,255,j),rgb(wall,.55+.36*sin(j*pi/256)))
    draw.polygon([(0,0),(256,0),(211,37),(45,37)],'#655f54')
    draw.polygon([(0,0),(45,37),(45,210),(0,256)],'#67584a')
    draw.polygon([(256,0),(211,37),(211,210),(256,256)],'#776859')
    draw.polygon([(0,256),(45,210),(211,210),(256,256)],'#433930')
    if i%3:
        draw.rectangle((52,97,110,213),'#3c3029')
        for row in range(4):
            for col in range(8):
                x,y=55+col*6,120+row*27
                draw.rectangle((x,y-rng.randint(11,20),x+4,y),rng.choice(['#99524a','#73857f','#be965e','#dbc1a3']))
            draw.line((53,y+2,109,y+2),'#91745e',3)
    else:
        draw.rectangle((59,81,111,146),'#463b34')
        draw.rectangle((64,86,106,141),'#cab799')
        draw.ellipse((68,90,101,123),'#ab6246')
    draw.rectangle((135,78,186,130),'#533e32')
    draw.rectangle((140,83,181,125),'#7f999a')
    draw.polygon([(140,125),(166,91),(181,125)],'#435042')
    draw.line((125,28,125,66),'#362b23',3)
    draw.polygon([(114,63),(136,63),(146,82),(102,82)],'#f5ce88' if light else '#56483e')
    draw.ellipse((102,78,146,86),'#fff1c1' if light else '#8f7964')
    draw.rounded_rectangle((102,163,214,215),10,'#403e39')
    draw.rounded_rectangle((113,158,156,192),7,'#725745')
    draw.rounded_rectangle((159,158,193,192),7,'#786852')
    draw.rectangle((49,206,171,215),'#342421')
    for x in [55,162]: draw.rectangle((x,215,x+5,249),'#3b302a')
    drape=rng.choice([(218,203,174),(183,157,121),(151,172,168),(205,209,197)])
    for side in [0,1]:
        width=rng.randrange(24,89) if i%5 else 130
        for y in range(4,254,2):
            n=int(width*(.89+.11*cos(y*.019)))
            for x in range(n):
                a=x/(1+.05*sin(y*.018))
                value=.69+.23*cos(a*.39)+.06*sin(a*.88)
                xx=255-x if side else x
                draw.line((xx,y,xx,y+1),rgb(drape,value))
    if i%4==2:
        for y in range(8,100,9):draw.rectangle((2,y,253,y+5),'#756f61')
    y,x=np.indices((256,256))
    edge=np.minimum.reduce([x,255-x,y,255-y])
    sun=.56+.37*(1-np.exp(-edge/17))
    falloff=(.72+.28*np.minimum(1,y/65))*sun
    a=np.array(room)*falloff[:,:,None]
    if light:
        a+=np.exp(-((x-125)**2+(y-85)**2)/3200)[:,:,None]*[80,51,23]
    rooms.paste(Image.fromarray(np.clip(a,0,255).astype('uint8')),(i%4*256,i//4*256))
rooms.save(cache/'rooms.jpg',quality=94)

def face(pts,color,key='Hardware',uv=None):
    layers[key].append((pts,color,uv))
def frame(a,b):
    length=dist(a[:2],b[:2])
    x,y=(b[0]-a[0])/length,(b[1]-a[1])/length
    def p(u,v,h):return (a[0]+x*u+y*v,a[1]+y*u-x*v,h)
    def wall(l,r,v,z,h,c,key='Hardware',uv=None):
        face([p(l,v,z),p(r,v,z),p(r,v,h),p(l,v,h)],c,key,uv)
    def flat(l,r,v,d,z,c,key='Hardware'):
        face([p(l,d,z),p(r,d,z),p(r,v,z),p(l,v,z)],c,key)
    def box(l,r,v,d,z,h,c,key='Hardware'):
        wall(l,r,d,z,h,c,key)
        wall(r,l,v,z,h,c,key)
        for xx,top,base in [(l,d,v),(r,v,d)]:
            face([p(xx,base,z),p(xx,top,z),p(xx,top,h),p(xx,base,h)],c,key)
        flat(l,r,v,d,h,c,key)
        flat(l,r,d,v,z,'453d36',key)
    return p,wall,flat,box
def west(a):
    return -225<a[0]<-146 and -74<a[1]<90
for i,(color,corners) in enumerate(streets['Glazing']):
    a,b,c,d=corners
    z,h=a[2],c[2]
    if h-z<1.4:continue
    w=dist(a,b)
    pt,wall,flat,box=frame(a,b)
    ix=rng.randrange(16)
    u,v=ix%4*256,ix//4*256
    wall(0,w,.009,z,h,'ffffff','Rooms',[u+4,v+4,u+252,v+252])
    stats['rooms']+=1
    # A deep reveal on the visible market streets. The existing centre
    # mullion, operable vents and sill stay in their original positions.
    if not (west(a) or 127<a[0]<164 and abs(a[1])<68 or 84<a[1]<123 and abs(a[0])<118): continue
    for x,side in [(0,-1),(w,1)]:
        face([pt(x,.012,z),pt(x,.196,z),pt(x,.196,h),pt(x,.012,h)],'665c50')
        wall(min(x,x+.083*side),max(x,x+.083*side),.197,z,h,'c7b89f')
    flat(-.084,w+.084,.012,.196,h,'48413b')
    flat(-.084,w+.084,.012,.196,z,'ac9e89')
    wall(-.084,w+.084,.198,h,h+.075,'d4c7b6')
    wall(-.084,w+.084,.198,z-.074,z,'b4a691')
    stats['reveals']+=1
# Trace the balcony slabs authored by streets.py.
for col,quad in streets['Details']:
    if len(quad)!=4:continue
    a,b,c,d=quad
    if not west(a) or max(p[2] for p in quad)-min(p[2] for p in quad)>.001:continue
    if abs(dist(b,c)-.98)>.005 or a[2]<3.2 or dist(a,b)<1.8:continue
    if abs((a[2]-.2)/3.1-round((a[2]-.2)/3.1))>.005:continue
    w=dist(a,b)
    pt,wall,flat,box=frame(a,b)
    z=a[2]
    box(0,w,-.02,.045,z+.89,z+.96,'4a3930')
    for j in range(1,14):
        x=j*w/14
        wall(x-.012,x+.012,.012,z,z+.89,'404748')
    box(.06,.61,-.36,-.07,z,z+.27,'a65937')
    for j in range(16):
        x=rng.uniform(.05,.61)
        face([pt(x,-.2,z+.24),pt(x+.099,-.18,z+.25),pt(x+rng.uniform(-.155,.18),-.16,z+rng.uniform(.43,.73))],rng.choice(['547135','809046','364826']))
    stats['balconies']+=1

# Market display stands, woven canopy trim, recessed soffit lights and tiled plinths.
for corners,color,uv in architecture['Shopfront']:
    a,b,c,d=corners
    if a[2]<2.3:continue
    pt,wall,flat,box=frame(a,b)
    w=dist(a,b)
    idx=uv[1]//256
    if not west(a):continue
    for side in (-1,1):
        x=w/2+side*(w/2-.48)
        box(x-.27,x+.27,.061,.52,.22,.97,'6a513d')
        for k in range(4):
            wall(x-.275,x+.275,.53,.24+k*.18,.37+k*.18,'bb8452')
        for j in range(8):
            l=x-.23+j*.057
            h=.97+rng.uniform(.16,.38)
            box(l,l+.046,.21,.49,.97,h,rng.choice(['a13f30','31746b','d8b675','50637a','eee1b7']))
        box(x-.067,x+.067,.093,.28,2.261,2.32,'f6daa1','Shop light')
    for j in range(3):
        x=w/2+(j-1)*w*.34
        box(x-.024,x+.024,.119,.41,3.13,3.16,'343433')
        box(x-.17,x+.17,.3,.45,3.069,3.132,'282822')
        wall(x-.146,x+.146,.452,3.078,3.102,'ffe8ba','Shop light')
    if idx in (0,3,6):
        for j in range(20):
            l=w*j/20
            r=l+w/20
            col=('244e45' if idx==0 else '263947') if j%2 else 'e4d8b9'
            face([pt(l,0,2.33),pt(l,.69,2.15),pt(r,.69,2.15),pt(r,0,2.33)],col)
            wall(l,r,.69,2.065,2.15,col)
    stats['display fronts']+=1

# The original tank lids are exact anchors. Add ridged tanks, inlet plumbing,
# satellite dishes and ventilated cooling units on open flat roof strips.
for pts,_,_ in architecture['Masonry']:
    if len(pts)!=12:continue
    x,y,z=np.mean(pts,axis=0)
    if x*x+y*y>220**2 or z<4:continue
    pt,wall,flat,box=frame((x,y),(x+1,y))
    for dh in [-.24,-.48,-.72,-.96]:
        r=.64-.11*(dh+.1)+.025
        for k in range(12):
            u,v=(k*tau/12,(k+1)*tau/12)
            face([pt(r*cos(a),r*sin(a),z+dh+b) for a,b in [(u,0),(v,0),(v,.046),(u,.046)]],'484848')
    box(.2,.25,-.03,.03,z,z+.28,'9a9586')
    box(.21,.86,-.028,.028,z+.22,z+.274,'dfd9c9')
    box(.81,.863,-.028,.028,z-1.29,z+.23,'b4ac9c')
    stats['tank sets']+=1
blocks=json.loads((cache/'district.json').read_text())[0]
for i,(points,floors,_) in enumerate(blocks):
    if len(points)!=4 or i%5==0:continue
    p=orient_polygons(Polygon(points))
    a,b,c,d=list(p.exterior.coords)[:4]
    if not (west(a) or (-100<a[0]<110 and 81<a[1]<150)):continue
    if min(dist(a,b),dist(b,c))<9 or abs(p.area/(dist(a,b)*dist(b,c))-1)>.005:continue
    pt,wall,flat,box=frame(a,b)
    h=floors*3.1
    w=dist(a,b)
    x=w-2.28
    y=-dist(b,c)+1.46
    # Geometry contact strip joins underside of the condenser to the roof.
    flat(x-1.06,x+1.07,y-.71,y+.69,h+.012,'514e49')
    for u in [-.59,.59]:box(x+u-.06,x+u+.06,y-.41,y+.41,h,h+.22,'403e39')
    box(x-.78,x+.78,y-.48,y+.48,h+.21,h+1.09,'c7c6b9')
    for j in range(10):wall(x-.65,x+.65,y+.493,h+.29+j*.07,h+.33+j*.07,'534f45')
    for u in [x-.38,x+.38]:
        face([pt(u+.315*cos(tau*k/18),y+.315*sin(tau*k/18),h+1.102) for k in range(18)],'252928')
        for k in range(6):
            angle=k*pi/3
            face([pt(u+r*cos(angle+a),y+r*sin(angle+a),h+1.11) for r,a in [(.04,0),(.292,.26),(.26,.68),(.045,.44)]],'727971')
    if i%2:
        box(x-1.55,x-1.48,y-.04,y+.04,h,h+1.04,'4f4f4a')
        for k in range(18):
            face([pt(x-1.5,y,h+.99)]+[pt(x-1.5+.39*cos(t),y+.371*sin(t),h+1.115+.19*sin(t)) for t in (k*tau/18,(k+1)*tau/18)],'d0d1c6')
        box(x-1.54,x-1.49,y-.24,y-.19,h+1.06,h+1.47,'413932')
    stats['cooling units']+=1
print(stats)
(cache/'facades.json').write_text(json.dumps(layers,separators=(',',':')))
