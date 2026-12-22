"""Build street geometry in the original district's local metre coordinates."""
import json
import math
import random
from pathlib import Path
from collections import defaultdict
from vehicles import vehicle, campus_cars
from shapely import (Point, LineString, Polygon, box, union_all, STRtree,
                     constrained_delaunay_triangles, orient_polygons)

cache = Path(__file__).resolve().parents[3]/'.cache'
rng = random.Random(1234)
blocks, trees = json.loads((cache/'district.json').read_text())
lines = [(w, LineString(coords)) for w,coords in json.loads((cache/'district-lines.json').read_text())]
layers = defaultdict(list)
def face(points, color, layer='Details'):
    layers[layer].append([color,[[round(v,3) for v in point] for point in points]])

def surface(poly, height, color, layer):
    for triangle in constrained_delaunay_triangles(poly).geoms:
        face([(x,y,height) for x,y in list(orient_polygons(triangle).exterior.coords)[:3]],color,layer)

def frame(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy)
    dx,dy=dx/length,dy/length
    def pt(x,y,z):
        return (a[0]+x*dx+y*dy,a[1]+x*dy-y*dx,z)
    def panel(x1,x2,y,z1,z2,color,layer='Details'):
        face([pt(x1,y,z1),pt(x2,y,z1),pt(x2,y,z2),pt(x1,y,z2)],color,layer)
    def slab(x1,x2,y1,y2,z,color,layer='Details'):
        face([pt(x1,y2,z),pt(x2,y2,z),pt(x2,y1,z),pt(x1,y1,z)],color,layer)
    def block(x1,x2,y1,y2,z1,z2,color,layer='Details'):
        panel(x1,x2,y2,z1,z2,color,layer)
        panel(x2,x1,y1,z1,z2,color,layer)
        for x,lo,hi in [(x1,y1,y2),(x2,y2,y1)]:
            face([pt(x,lo,z1),pt(x,hi,z1),pt(x,hi,z2),pt(x,lo,z2)],color,layer)
        slab(x1,x2,y1,y2,z2,color,layer)
    return pt,panel,slab,block

# Union first so curbs never cross the centre of an intersection.
ring = LineString([(-142,-72),(-142,76),(121,76),(121,-27),(122,-72),(-142,-72)])
boundary = box(-282,-241,282,247)
network = [(w,line) for w,line in lines if boundary.intersects(line)]
road = union_all([line.buffer(w/2,quad_segs=4) for w,line in network]+[
    ring.buffer(4.3),LineString([(-2,-88),(-2,-72)]).buffer(3.5),
    LineString([(121,-27),(82,-27)]).buffer(4.45)])
# Leave existing painted crossings and school entrances unobstructed.
keep = box(-137.5,-67.5,116.5,71.5).union(box(-140,-76.4,119,-67))
area = boundary.difference(keep).difference(box(-123,-92,110,-81))
road = road.buffer(1.05).buffer(-1.05).simplify(.075)
# Trace the existing kerb around junctions. Leave the two parking entrances
# and tactile crossing strips free of the raised lip.
edges=road.buffer(.105).boundary.intersection(area).intersection(box(-222,-121,151,123))
for y in [61.5,-20.7]:
    edges=edges.difference(box(-148,y-7,-145,y+7))
for x,ys in [(-142,[22.8,48,-42,-11]),(121,[-19,20,54])]:
    for y in ys:
        edges=edges.difference(box(x-5,y-1.5,x+5,y+1.5))
for x in [-119,-54,16,102]:
    edges=edges.difference(box(x-1.5,71,x+1.5,81))
paths=[list(part.simplify(.06).coords) for part in edges.geoms if part.length>.6]
(cache/'kerbs.json').write_text(json.dumps(paths))
surface(road.intersection(area),.066,'ffffff','Road')
surface(road.difference(road.buffer(-.32)).intersection(area),.077,'484642','Trim')
surface(road.buffer(-.39).difference(road.buffer(-.5)).intersection(area),.084,'ddd8be','Trim')
paving = road.buffer(1.46).difference(road).intersection(area)
surface(paving,.215,'ffffff','Pavers')
surface(road.buffer(.23).difference(road).intersection(area),.232,'c4b9a3','Trim')
for edge in [road.boundary,road.buffer(1.46).boundary]:
    for part in edge.intersection(area).geoms:
        for a,b in zip(part.coords,list(part.coords)[1:]):
            face([(*a,.02),(*b,.02),(*b,.218),(*a,.218)],'81786b','Trim')

buildings = [Polygon(poly) for poly,_,_ in blocks]
obstacles = STRtree(buildings)
street_index = STRtree([line for w,line in network]+[ring])
def axes(line,d):
    a,b=line.interpolate(max(0,d-.5)),line.interpolate(d+.5)
    p=line.interpolate(d)
    return frame((p.x,p.y),(p.x+b.x-a.x,p.y+b.y-a.y))

for w,line in network+[(8.6,ring)]:
    for d in range(3,int(line.length)-2,7):
        if w<6 or not area.contains(line.interpolate(d)): continue
        pt,panel,slab,block=axes(line,d)
        slab(-1.55,1.55,-.075,.075,.09,'ece7cf','Trim')
    for d in range(12,int(line.length)-5,32):
        pt,panel,slab,block=axes(line,d)
        side = (-1 if d%64<32 else 1)
        offset = side*(w/2+.68)
        pos=Point(pt(0,offset,0)[:2])
        if not paving.contains(pos) or pos.distance(road) < .46:continue
        block(-.19,.19,offset-.19,offset+.19,.21,.75,'55534a')
        block(-.065,.065,offset-.065,offset+.065,.74,6.2,'343a3a')
        arm=offset-side*1.35
        block(-.05,.05,min(offset,arm),max(offset,arm),6.07,6.18,'393f42')
        block(-.19,.19,arm-.38,arm+.38,6.02,6.22,'414846')
        slab(-.16,.16,arm-.31,arm+.31,6,'f7ebbf')
        for j in range(7):
            t=side*(w/2-.17)
            slab(j*.09,j*.09+.055,t-.11,t+.11,.099,'242725')
    if w>=7 and line.length>32 and line is not ring:
        pt,panel,slab,block=axes(line,12)
        if area.contains(line.interpolate(12)):
            for j in range(-int(w/2)+1,int(w/2)):
                slab(-1.34,1.34,j-.24,j+.24,.105,'e4dfcb','Trim')
            slab(-2.7,-2.44,-w/2+.55,w/2-.55,.102,'dfd9c5','Trim')

cars=[]
for w,line in network:
    if w<7:continue
    for d in range(23,int(line.length)-6,27):
        pt,_,_,_=axes(line,d)
        for side in [1,-1]:
            offset=side*(w/2-1.33)
            center=Point(pt(0,offset,0)[:2])
            if not area.contains(center) or center.distance(keep)>95 or any(q.distance(center)<8 for q in cars):continue
            if any(not paving.contains(Point(pt(t,side*(w/2+.62),0)[:2])) for t in [-3,0,3]):continue
            vehicle(center.coords[0],pt(-side,offset,0)[:2],rng.choice(['d9d8cf','485b68','993c32','aab3b8','e5e3dc','304555']),len(cars),frame,face)
            cars.append(center)

# Match the exact bay spacing and winding used by city_blender.py.
count=0
setback = road.buffer(1.45)
for (poly,floors,_),building in zip(blocks,buildings):
    if building.distance(keep)>103:continue
    count+=1
    apron=building.buffer(2.35,join_style='mitre').difference(setback).intersection(area)
    if not apron.is_empty:
        surface(apron,.122,'c1beb5','Pavers')
    points=list(orient_polygons(building).exterior.coords)
    def distance(pt):
        return pt.distance(street_index.geometries[street_index.nearest(pt)])
    walls=[(a,b) for a,b in zip(points,points[1:]) if math.dist(a,b)>=2.9]
    if not walls:continue
    front=min(walls,key=lambda ab:distance(LineString(ab).centroid))
    trim=rng.choice(['d4c7b0','ada697','d6d2ca','a69581'])
    accent=rng.choice(['864931','27575a','584d42','8e6741','4b5451'])
    for a,b in walls:
        length=math.dist(a,b)
        n=int(length/2.9)
        bay=length/n
        pt,panel,slab,block=frame(a,b)
        primary=(a,b)==front
        if primary and length>5:
            # A narrow cladding strip and floor reveals distinguish neighbouring facades.
            for end in (0,length-.41):
                block(end,end+.41,-.015,.165,.34,3.1*floors+.26,
                      ['a16c50','b8aa92','d4c9b0','8d7b68'][count%4],'Cladding')
            if count%3==0:
                for f in range(floors):
                    panel(.42,length-.42,.074,3.1*f+.12,3.1*f+.66,'98684c','Cladding')
            if count%4==1:
                block(.4,length-.4,.03,1.08,2.77,2.91,accent)
                for j in range(1,n):
                    block(j*bay-.057,j*bay+.057,.93,1.04,.18,2.81,'484642')
        if primary and length>6:
            # Low planting boxes leave the centre of the frontage clear for doors.
            for mid in [.83,length-.83]:
                center=Point(pt(mid,.65,0)[:2])
                if center.distance(road)<1.5 or len(obstacles.query(center,predicate='dwithin',distance=.4)):continue
                block(mid-.61,mid+.61,.29,.98,.12,.52,'8b6855')
                for j in range(4):
                    cx=mid-.46+j*.31
                    h=rng.uniform(.8,1.31)
                    for k in range(5):
                        a1=k*math.tau/5
                        a2=(k+1)*math.tau/5
                        face([pt(cx+.31*math.cos(t),.62+.31*math.sin(t),.48) for t in (a1,a2)]+
                             [pt(cx+.13*math.cos(t),.62+.13*math.sin(t),h) for t in (a2,a1)],
                             rng.choice(['49572d','607534','637333','455e2d']))
                    face([pt(cx+.13*math.cos(k*math.tau/5),.62+.13*math.sin(k*math.tau/5),h) for k in range(5)],'728238')
        panel(0,length,.028,0,.54,'776e62')
        block(-.08,length+.08,-.03,.24,floors*3.1+.29,floors*3.1+.44,trim)
        for f in range(floors):
            z=f*3.1
            panel(0,length,.045,z+2.86,z+3.04,trim)
            for i in range(n):
                mid=(i+.5)*bay
                l,r=mid-.29*bay,mid+.29*bay
                if primary and i==n//2 and f==0:
                    panel(l-.13,r+.13,.108,.14,2.62,'392e25')
                    panel(l+.08,r-.08,.139,.18,2.42,'75513a')
                    panel(l+.19,r-.19,.16,1.24,2.27,'435456','Glazing')
                    panel(mid-.04,mid+.04,.19,.18,2.46,'362d27')
                    block(l-.28,r+.28,0,.68,.02,.245,'9e9383')
                    block(l-.35,r+.35,0,1.06,2.56,2.76,accent)
                    panel(l+.17,l+.21,.195,.96,1.33,'ba9868')
                    panel(r-.21,r-.17,.195,.96,1.33,'ba9868')
                    continue
                # Frame, reflective sash, central mullion and deep projected sill.
                panel(l-.072,r+.072,.121,z+.745,z+2.46,'302e2b')
                panel(l+.04,r-.04,.142,z+.87,z+2.32,rng.choice(['46575e','354752','526269']),'Glazing')
                panel(mid-.035,mid+.035,.172,z+.8,z+2.38,'292f30')
                panel(l,r,.17,z+1.96,z+2.02,'242c2d')
                if (count+i*7+f*5)%4==0:
                    panel(l+.08,mid-.16,.157,z+.9,z+2.3,'b6ad94')
                if (count+i+f)%5==1:
                    for j in range(4):
                        panel(l+.046,r-.046,.158,z+2.2-j*.105,z+2.28-j*.105,'837e70')
                panel(l-.11,r+.11,.24,z+.70,z+.82,trim)
                slab(l-.11,r+.11,0,.24,z+.82,trim)
                if primary and f>0 and (i+count)%2==0:
                    block(l-.32,r+.32,0,.98,z+.02,z+.2,trim)
                    for dz in [.47,.72,1.04]:
                        panel(l-.32,r+.32,.98,z+dz,z+dz+.052,'313432')
                    for x in [l-.29,mid,r+.29]:
                        panel(x-.036,x+.036,.98,z+.18,z+1.09,'292c2d')
                    for x in [l-.3,r+.3]:
                        face([pt(x,0,z+.2),pt(x,.98,z+.2),pt(x,.98,z+1.06),pt(x,0,z+1.06)],accent)
                elif primary:
                    block(l-.18,r+.18,0,.51,z+2.45,z+2.57,accent)

campus_cars(frame,face)
print(count,len(cars),{k:len(v) for k,v in layers.items()})
(cache/'street-mesh.json').write_text(json.dumps(layers,separators=(',',':')))

