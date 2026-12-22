"""Author building-only additions from the district footprints, in local metres."""
from pathlib import Path
from collections import Counter, defaultdict
from math import cos, sin, pi, dist
import json
import random
from PIL import Image, ImageDraw, ImageFont
from shapely import Polygon, LineString, STRtree, orient_polygons

root=Path(__file__).resolve().parents[3]
cache=root/'.cache'
blocks=json.loads((cache/'district.json').read_text())[0]
lines=json.loads((cache/'district-lines.json').read_text())
network=STRtree([LineString(line) for _,line in lines])
rng=random.Random(20261)
layers=defaultdict(list)
stats=Counter()

# One atlas for shop fascia lettering and recessed retail interiors.
shops=[
    ('Doon Book House','BOOKS   /   STATIONERY','183c3c','f6dfb0','georgiab'),
    ('CEDAR COFFEE','R O A S T E R S','422b23','f6e4bf','arialbd'),
    ('Valley Bakehouse','BREAD    •    PASTRY','904231','fff0cf','georgiab'),
    ('HILL PHARMACY','HEALTH   +   WELLNESS','0d625e','eefbf4','arialbd'),
    ('PALTAN MARKET','FRESH   •   LOCAL','384a2a','f4db9c','arialbd'),
    ('Mussoorie Chai','TEA    /    SPICES','8e4522','fff0d1','georgiab'),
    ('Doon Optics','E Y E W E A R','253c56','f3ebd5','georgia'),
    ('KUMAON CRAFT','HANDMADE IN THE HILLS','4e2c3b','f5d59e','georgiab')]
atlas=Image.new('RGB',(1024,2048))
draw=ImageDraw.Draw(atlas)
for index,(title,sub,bg,ink,font) in enumerate(shops):
    y=index*256
    draw.rectangle((0,y,1023,y+127),'#'+bg)
    draw.rectangle((7,y+7,1016,y+120),outline='#'+ink,width=2)
    draw.text((511,y+50),title,font=ImageFont.truetype(font+'.ttf',73),fill='#'+ink,anchor='mm')
    draw.text((511,y+98),sub,font=ImageFont.truetype('arialbd.ttf',21),fill='#'+ink,anchor='mm')
    draw.rectangle((0,y+128,1023,y+255),'#211f1b')
    for bay in range(8):
        x=128*bay
        draw.rectangle((x+7,y+130,x+120,y+154),'#68513c')
        draw.line((x+26,y+139,x+102,y+139),'#ffe5a8',3)
        for row in range(4):
            base=y+170+20*row
            for j in range(16):
                col=rng.choice(['#ac6044','#c1a568','#79634a','#7d846a','#968f78','#463c32'])
                h=rng.randint(7,17)
                xx=x+10+j*7
                if index==0:
                    draw.rectangle((xx,base-h,xx+5,base),col)
                    draw.line((xx+1,base-h+2,xx+4,base-h+2),'#d2b689')
                elif index in (2,4) and j%4==0:
                    draw.ellipse((xx,base-12,xx+23,base),fill='#cf8946' if index==2 else col)
                    draw.arc((xx+3,base-10,xx+16,base-2),195,340,'#f4c278',2)
                elif index==3 and j%2==0:
                    draw.rectangle((xx,base-h,xx+11,base),'#bfc6bb')
                    draw.rectangle((xx,base-5,xx+11,base-3),'#437774')
                elif index==6 and j%4==0:
                    for s in (0,10):
                        draw.ellipse((xx+s,base-9,xx+s+10,base-2),fill='#262528',outline='#ac9061')
                elif index in (1,5,7) and j%3==0:
                    draw.polygon([(xx,base),(xx+1,base-13),(xx+4,base-16),
                                  (xx+12,base-16),(xx+15,base),(xx,base)],fill=col)
                    draw.rectangle((xx+4,base-10,xx+11,base-5),'#dfc6a4')
            draw.rectangle((x+6,base,x+122,base+3),'#493427')
        draw.rectangle((x+1,y+130,x+6,y+253),'#1d2220')
atlas.save(cache/'retail.png')

def face(vertices,color='ffffff',layer='Masonry',uv=None):
    layers[layer].append([[[round(v,3) for v in p] for p in vertices], color, uv])

def frame(a,b):
    length=dist(a,b)
    tx,ty=(b[0]-a[0])/length,(b[1]-a[1])/length
    def pt(x,d,z):
        return (a[0]+tx*x+ty*d,a[1]+ty*x-tx*d,z)
    def wall(l,r,d,z,h,c,layer='Masonry',uv=None):
        face([pt(l,d,z),pt(r,d,z),pt(r,d,h),pt(l,d,h)],c,layer,uv)
    def slab(l,r,d,e,z,c,layer='Masonry'):
        face([pt(l,e,z),pt(r,e,z),pt(r,d,z),pt(l,d,z)],c,layer)
    def box(l,r,d,e,z,h,c,layer='Masonry'):
        wall(l,r,e,z,h,c,layer)
        wall(r,l,d,z,h,c,layer)
        for x,u,v in [(l,d,e),(r,e,d)]:
            face([pt(x,u,z),pt(x,v,z),pt(x,v,h),pt(x,u,h)],c,layer)
        slab(l,r,d,e,h,c,layer)
    return pt,wall,slab,box

def retail(a,b,idx):
    pt,wall,slab,box=frame(a,b)
    w=dist(a,b)
    bg,ink=shops[idx][2:4]
    # Stand clear of existing columns. The doors remain recessed under a projecting canopy.
    box(.23,w-.23,-.05,1.14,.13,3.03,bg)
    box(.19,w-.19,1.1,1.48,.11,.246,'b7aa95')
    wall(.32,w-.32,1.156,.26,2.34,'192424')
    mid=w/2
    for l,r in [(.44,mid-.88),(mid+.88,w-.44)]:
        n=max(1,round((r-l)/1.5))
        for i in range(n):
            x=l+i*(r-l)/n
            end=x+(r-l)/n
            wall(x,end,1.19,.42,2.29,'ffffff','Shopfront',[(i%8)*128+4,idx*256+132, (i%8)*128+124,idx*256+250])
            box(x-.046,x+.046,1.16,1.43,.26,2.36,'222a29')
            for z in [.71,1.01,1.31,1.61]:
                box(x,end,1.2,1.34,z,z+.035,'624632')
            box(x+.15,end-.15,1.275,1.345,2.19,2.24,'ffe2aa')
        wall(l,r,1.44,1.89,1.94,'222522')
        box(l,r,1.19,1.49,.23,.42,'463731')
    for x in [mid-.79,mid+.01]:
        wall(x,x+.78,1.185,.28,2.29,'3b4947','Glazing')
        box(x+.31,x+.35,1.19,1.246,.92,1.42,'e3c38b')
        box(x,x+.036,1.2,1.26,.28,2.29,'171a19')
        wall(x+.07,x+.71,1.205,.4,.49,'958374')
    box(.15,w-.15,.05,1.44,2.35,3.08,bg)
    width=min(5.9,w-.55)
    wall(mid-width/2,mid+width/2,1.468,2.38,3.05,'ffffff','Shopfront',[3,idx*256+3,1021,idx*256+125])
    for z in [2.34,3.06]:
        box(.12,w-.12,1.38,1.53,z,z+.046,ink)
    # Narrow vertical timber fins, stone thresholds and a separate canopy soffit.
    for edge in [.25,w-.43]:
        for j in range(3):
            x=edge+.071*j
            box(x,x+.046,1.145,1.38,.24,2.35,'92664a')
    for j in range(2):
        x=mid-width*.5 if j==0 else w-.2
        lo=.23 if j==0 else mid+width*.5
        if x>lo+.18:
            for k in range(1,6):
                pos=lo+(x-lo)*k/6
                wall(pos,pos+.021,1.46,2.42,3.01,'836d49')
    box(mid-1.06,mid+1.06,1.49,1.81,.09,.18,'b5a590')
    slab(.14,w-.14,1.16,1.53,2.344,'3b3129')
    if idx in (1,2,4,5):
        for j in range(18):
            l=.25+(w-.5)*j/18
            r=l+(w-.5)/18
            c=ink if j%2 else bg
            face([pt(l,1.38,2.34),pt(l,1.99,2.12),pt(r,1.99,2.12),pt(r,1.38,2.34)],c)
            wall(l,r,1.99,2.02,2.12,c)
    stats['shops']+=1

def services(a,b,h,index):
    pt,wall,slab,box=frame(a,b)
    w=dist(a,b)
    if w<5:return
    box(w-.32,w-.225,.16,.26,.25,h+.28,'524e46')
    for floor in range(round(h/3.1)):
        z=3.1*floor
        wall(w-.36,w-.18,.27,z+.91,z+.98,'bcb39e')
        if floor==0 or (index+floor)%3:continue
        center=w*.5 if int(w/2.9)%2==0 else w/int(w/2.9)
        box(center-.46,center+.46,.21,.56,z+.66,z+1.28,'c1bbac')
        wall(center-.425,center+.1,.58,z+.7,z+1.24,'554f45')
        for i in range(6):
            wall(center-.41,center+.09,.593,z+.74+i*.084,z+.763+i*.084,'a49f91')
        stats['condensers']+=1

def roof(p,floors,i):
    # Only rectangular roofs with clear setbacks support the upper additions.
    if len(p)!=4:return
    a,b,c,d=p
    w,l=dist(a,b),dist(b,c)
    if min(w,l)<7 or max(w,l)>28:return
    if abs(Polygon(p).area/(w*l)-1)>.005:return
    pt,wall,slab,box=frame(a,b)
    h=floors*3.1
    x,y=Polygon(p).centroid.coords[0]
    near=x*x+y*y<225**2
    color=rng.choice(['b69f89','c7bfb1','b98263','d3be98','aba79e'])
    trim=rng.choice(['eee2c8','917362','766458'])
    # Selected apartment blocks have a setback penthouse enclosing the old roof core.
    if i%7 in (1,4) and min(w,l)>8 and not near:
        levels=1+(i%3==1)
        for k in range(levels):
            z=h+k*3.3
            box(.48,w-.48,-l+.48,-.48,z,z+3.24,color)
            box(.21,w-.21,-l+.21,-.21,z+3.12,z+3.36,trim)
            for side in (-.43,-l+.43):
                for j in range(int((w-1)/2.8)):
                    left=1.01+j*2.8
                    wall(left,left+1.75,side,z+.89,z+2.64,'405054','Glazing')
            for xx in (.43,w-.43):
                for j in range(int((l-1)/2.8)):
                    edge=-1.01-j*2.8
                    face([pt(xx,u,v) for u,v in [(edge,z+.89),(edge-1.75,z+.89),(edge-1.75,z+2.64),(edge,z+2.64)]],'405054','Glazing')
        h+=levels*3.3+.08
        stats['setbacks']+=1
    if i%5==0:
        # Hipped sheet roof with deep overhangs and a continuous ridge cap.
        # Clear the existing tank and stairwell with a ventilated attic.
        e=h+3.08
        top=h+4.92
        col=rng.choice(['6b7776','80574a','845347','637372','8e8173'])
        a1,b1,c1,d1=[pt(u,v,e) for u,v in [(-.22,.22),(w+.22,.22),(w+.22,-l-.22),(-.22,-l-.22)]]
        r1,r2=pt(w*.2,-l/2,top),pt(w*.8,-l/2,top)
        for polygon in [[a1,b1,r2,r1],[b1,c1,r2],[c1,d1,r1,r2],[d1,a1,r1]]:
            face(polygon,col,'Roof')
        box(.05,w-.05,-l+.05,-.05,h+.33,e,color)
        box(-.11,w+.11,-l-.11,.11,e-.16,e,'584e45')
        for k in range(int(w/2.5)):
            left=.6+k*2.5
            for side in [-.025,-l+.025]:
                wall(left,left+1.58,side,h+1.35,h+2.51,'43545b','Glazing')
                wall(left+.75,left+.8,side+.012,h+1.35,h+2.51,trim)
        for k in range(int(l/2.5)):
            edge=-.6-k*2.5
            for xx in [.021,w-.021]:
                face([pt(xx,u,v) for u,v in [(edge,h+1.35),(edge-1.58,h+1.35),
                      (edge-1.58,h+2.51),(edge,h+2.51)]],'48575b','Glazing')
        box(w*.2,w*.8,-l/2-.08,-l/2+.08,top-.05,top+.05,'ab9a86')
        stats['hipped roofs']+=1
    else:
        # Use the outer roof strip, away from the central staircase and existing tank.
        if i%3==0:
            for j in range(min(5,int((w-2)/1.15))):
                u=1+j*1.15
                face([pt(u,-.6,h+.48),pt(u+1.09,-.6,h+.48),pt(u+1.09,-2.18,h+.98),pt(u,-2.18,h+.98)],'324d61','Solar')
                wall(u,u+1.09,-2.18,h+.12,h+.98,'484d4e')
            stats['solar arrays']+=1
        else:
            x=w-1.48
            for z,r,col in [(h,.77,'373637'),(h+1.19,.64,'373637'),(h+1.29,.32,'282726')]:
                ring=[pt(x+r*cos(k*pi/6),-1.5+r*sin(k*pi/6),z) for k in range(12)]
                if z>h:
                    for k in range(12):
                        face([last[k-1],last[k],ring[k],ring[k-1]],col)
                last=ring
            face(ring,'474346')
            stats['tanks']+=1

shops_on_west={412:0,413:2,425:3,426:1,427:5,423:7,424:6}
for i,(poly,floors,_) in enumerate(blocks):
    shape=orient_polygons(Polygon(poly))
    vertices=list(shape.exterior.coords)
    roof(vertices[:-1],floors,i)
    if shape.distance(Polygon([(-137,-67),(116,-67),(116,71),(-137,71)]))>110:continue
    candidates=[]
    for a,b in zip(vertices,vertices[1:]):
        if dist(a,b)<3:continue
        services(a,b,floors*3.1,i)
        mid=LineString([a,b]).centroid
        k=network.nearest(mid)
        candidates.append((mid.distance(network.geometries[k]),a,b,lines[k][0]))
    if not candidates:continue
    distance,a,b,width=min(candidates)
    if dist(a,b)>6.8 and width>=7 and distance-width/2>2.35 and distance<13 and (i in shops_on_west or i%3!=0):
        retail(a,b,shops_on_west.get(i,i%8))
print(stats)
(cache/'city-architecture.json').write_text(json.dumps(layers,separators=(',',':')))
