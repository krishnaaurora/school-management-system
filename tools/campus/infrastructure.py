"""Model roadside fittings in the existing Dehradun district's XY metre grid."""
import json
from collections import Counter, defaultdict
from math import cos, sin, pi, dist, atan2
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from shapely import LineString, Polygon, STRtree, orient_polygons, Point
from vehicles import vehicle

cache = Path(__file__).resolve().parents[3]/'.cache'
blocks, trees = json.loads((cache/'district.json').read_text())
lines = json.loads((cache/'district-lines.json').read_text())
network = STRtree([LineString(coords) for _,coords in lines])
layers = defaultdict(list)
counts = Counter()
steel, coal, ivory, gold = '465054','22292b','eee8d5','e9a733'

# One shared sheet for projecting shop signs, route boards and bus schedules.
labels = [
    ('BOOKS','DOON BOOK HOUSE','153d37'), ('COFFEE','CEDAR ROASTERS','512b21'),
    ('BAKERY','VALLEY BAKEHOUSE','944026'), ('+ PHARMACY','HILL HEALTH','086358'),
    ('MARKET','FRESH PRODUCE','334a28'), ('CHAI','MUSSOORIE','923315'),
    ('OPTICS','DOON OPTICS','233c5c'), ('CRAFT','KUMAON','532435'),
    ('07   Greenfield','WEST GATE     /     CITY BUS','075746'),
    ('14   Doon Market','MARKET ROAD     /     CITY BUS','164e6c'),
    ('P    PARKING','PUBLIC   /   2 HOURS','174683'),
    ('West Gate   →','GREENFIELD  SCHOOL','105544'),
    ('Doon Market   ←','MARKET ROAD','105544'),
    ('BUS   07','WEST GATE','105544'), ('BUS   14','DOON MARKET','164e6c'),
    ('CITY BUS','DEHRADUN','133e42')]
atlas=Image.new('RGB',(1024,2048),'white')
draw=ImageDraw.Draw(atlas)
def text(x,y,s,size,color='white'):
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',size)
    draw.text((x,y),s,font=font,fill=color,anchor='mm')
for i,(title,sub,bg) in enumerate(labels):
    x,y=i%2*512,i//2*192
    draw.rectangle((x,y,x+511,y+191),'#'+bg)
    draw.rounded_rectangle((x+8,y+8,x+503,y+183),12,outline='#fff4d6',width=4)
    text(x+256,y+78,title,min(80, int(665/len(title))))
    text(x+256,y+143,sub,23,'#ffe2a1')
for col in range(2):
    x=col*512
    draw.rectangle((x,1536,x+511,2047),'#f3ebd3')
    draw.rectangle((x,1536,x+511,1630),'#'+labels[8+col][2])
    text(x+256,1585,labels[8+col][0],44)
    draw.line((x+53,1675,x+53,1950),'#d57824',10)
    for j,stop in enumerate(['Clock Tower','Doon Market','West Gate','Rajpur Road','Valley Park']):
        y=1675+j*68
        draw.ellipse((x+41,y-12,x+65,y+12),'#134042')
        text(x+229,y,stop,32,'#133e42')
        text(x+424,y,f'{j*6:02d} min',25,'#455153')
    text(x+256,2011,'DAILY    06:00    —    21:00',25,'#123c45')
atlas.save(cache/'wayfinding.png')

def face(points,color,layer='Fixtures',uv=None):
    layers[layer].append([points,color,uv])

class Site:
    def __init__(self,x,y,angle=0):
        self.x,self.y,self.c,self.s=x,y,cos(angle),sin(angle)
    def p(self,x,y,z):
        return (self.x+x*self.c-y*self.s,self.y+x*self.s+y*self.c,z)
    def box(self,x,y,z,w,d,h,color,layer='Fixtures'):
        pts=[self.p(x+i*w/2,y+j*d/2,z+k*h) for k in (0,1)
             for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        for ids in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            face([pts[i] for i in ids],color,layer)
    def mark(self,x,y,z,w,d,color):
        face([self.p(x+i*w/2,y+j*d/2,z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],color,'Pavement')
    def sign(self,x,y,z,w,h,i):
        u,v=i%2*512,min(8,i//2)*192
        rect=[u+3,v+3,u+509,v+(509 if i>=16 else 189)]
        face([self.p(x+a*w/2,y,z+b*h) for a,b in [(-1,0),(1,0),(1,1),(-1,1)]],
             'ffffff','Wayfinding',rect)
    def disk(self,x,y,z,r,color,vertical=False,layer='Pavement'):
        points=[]
        for j in range(20):
            a=j*pi/10
            t=r*sin(a)
            points.append(self.p(x+r*cos(a),y if vertical else y+t,z+t if vertical else z))
        face(points,color,layer)

def pole_run(s,sites):
    for x in sites:
        counts['poles']+=1
        s.box(x,0,.21,.23,.24,8.4,'908d80')
        s.box(x,0,.21,.34,.33,.62,steel)
        for j in range(4):
            s.box(x,0,.84+.18*j,.245,.25,.18,gold if j%2 else coal)
        s.box(x,0,8.11,.13,1.74,.13,steel)
        s.box(x,0,6.85,.14,.72,.1,steel)
        for y in (-.73,0,.73):
            for h,r in [(8.24,.12),(8.31,.085),(8.38,.14)]:
                s.box(x,y,h,r,r,.07,'49584d')
    for left,right in zip(sites,sites[1:]):
        for y,z,sag in [(-.73,8.44,.65),(0,8.44,.65),(.73,8.44,.65),(.23,6.91,.93)]:
            # Triangular cable sections keep the silhouette visible from below.
            prev=None
            for j in range(11):
                t=j/10
                ring=[s.p(left+t*(right-left),y+.019*cos(a),z-4*sag*t*(1-t)+.019*sin(a))
                      for a in (0,2*pi/3,4*pi/3)]
                if prev:
                    for k in range(3):
                        face([prev[k-1],prev[k],ring[k],ring[k-1]],'212124')
                prev=ring
            counts['cables']+=1

pole_run(Site(-146.96,0,pi/2),[-65,-42,-11,7,21,46,70])
pole_run(Site(0,81.04),[-139,-111,-89,-63,-35,-9,18,42,68,93,116])
pole_run(Site(126.03,0,pi/2),[-65,-38,-14,11,36,60])
pole_run(Site(0,-77.04),[-132,-105,-79,-52,-27,-7,16,39,64,88,114])

def crossing(s,w=8.6):
    counts['crossings']+=1
    for j in range(-4,5):
        s.mark(j*.89,0,.119,.48,2.85,ivory)
    s.mark(-w/4,-2.38,.118,w/2-.45,.26,ivory)
    s.mark(w/4,2.38,.118,w/2-.45,.26,ivory)
    for side in (-1,1):
        for k in range(4):
            s.mark(side*(w/2+.44),k*.51-.765,.248,.39,.48,'d2a54e')

def signal(s,go,sign=None):
    counts['signals']+=1
    s.box(0,0,.22,.36,.36,.56,steel)
    s.box(0,0,.77,.15,.15,5.55,coal)
    for j in range(5):
        s.box(0,0,.8+.23*j,.16,.16,.13,gold)
    s.box(1.62,0,6.14,3.38,.14,.16,coal)
    for x,z in [(0,3.13),(3.06,5.53)]:
        s.box(x,0,z-.65,.56,.27,1.38,'151c1d')
        for j,color in enumerate(['ff2d16' if not go else '562428','5c4622','26ff95' if go else '103c32']):
            h=z+.43-.42*j
            s.disk(x,-.15,h,.158,color,True,'Lamps')
            s.box(x,-.24,h+.17,.39,.25,.045,coal)
    if sign is not None:
        s.box(1.37,0,5.25,2.06,.11,.79,'d4d8ce')
        s.sign(1.37,-.061,5.26,2.02,.76,sign)

for y in [22.8,48,-42,-11]:
    crossing(Site(-142,y))
for x in [-119,-54,16,102]:
    crossing(Site(x,76,pi/2))
for y in [-19,20,54]:
    crossing(Site(121,y))
signal(Site(-146.83,24.76),False,12)
signal(Site(-137.13,45.8,pi),False,11)
signal(Site(-155,40,-.92),True,11)
signal(Site(-125.2,71.08,pi/2),True,11)
signal(Site(-56.5,80.9,-pi/2),True,12)
signal(Site(116.1,-21),False,11)
signal(Site(125.87,22.1),True,12)

def shelter(s,route):
    counts['shelters']+=1
    s.box(0,0,.13,5.96,2.08,.12,'acaa9c')
    for x in (-2.67,2.67):
        for y in (-.58,.79):
            s.box(x,y,.24,.1,.1,2.55,steel)
    s.box(0,0,2.76,5.93,2.23,.15,'344746')
    s.box(0,0,2.94,5.99,2.28,.07,'adb0a8')
    s.box(0,-1.09,2.48,5.96,.18,.47,'0b4541')
    s.sign(-1.68,-1.19,2.51,2.35,.41,8+route)
    for i in range(4):
        s.box(1.87+.25*i,-1.20,2.59,.14,.05,.26,gold)
    s.box(0,.83,.53,5.36,.07,2.18,'517479')
    for x in (-1.82,1.49):
        s.box(x,.77,.45,.09,.12,2.32,steel)
    s.sign(2.04,.777,1.13,1.06,1.16,16+route)
    s.sign(-.18,.775,1.61,2.71,.76,8+route)
    for x in [-1.39,1.06]:
        s.box(x,0,.22,.115,.57,.45,steel)
    for j in range(5):
        s.box(-.15,-.26+j*.12,.67,3.18,.097,.055,'a65d32')
    for j in range(3):
        s.box(-.15,.32,.84+j*.14,3.18,.057,.116,'9f5734')
    s.box(3.46,-.48,.23,.072,.072,2.67,steel)
    s.box(3.46,-.48,2.39,1.1,.11,.57,'eff2eb')
    s.sign(3.46,-.54,2.42,1.05,.51,13+route)
    for j in range(7):
        s.mark(j*1.27-3.81,-1.77,.117,.86,.13,gold)

shelter(Site(-148.04,15.8,pi/2),0)
shelter(Site(-148.04,-33.4,pi/2),1)
shelter(Site(127.1,4,-pi/2),0)
shelter(Site(60,82.1),1)

def vehicle_frame(a,b):
    site=Site(*a,atan2(b[1]-a[1],b[0]-a[0]))
    return (lambda x,y,z:site.p(x,-y,z+.158)),None,None,None

def parking(s,n):
    counts['parking bays']+=n
    w=n*2.72
    s.box(0,0,.005,w+.32,5.71,.235,'63605b','Pavement')
    for j in range(n+1):
        x=j*2.72-w/2
        s.mark(x,0,.252,.09,5.47,ivory)
        if j==n:break
        x+=1.36
        s.box(x,2.23,.25,1.64,.23,.15,'cdaf65')
        if j%3!=1:
            vehicle(s.p(x,.1,0)[:2],s.p(x,-1,0)[:2],
                    ['b8c0c0','9d3c31','2e4150','d9d5cd'][j%4],j,vehicle_frame,
                    lambda pts,c,k:face(pts,c))
    s.box(w/2-.64,2.65,.24,.1,.1,2.82,steel)
    s.sign(w/2-.64,2.58,2.45,1.38,.56,10)
    s.box(w/2-.64,2.65,2.43,1.42,.12,.6,ivory)

parking(Site(-149.31,61.5,pi/2),5)
parking(Site(-149.31,-20.7,pi/2),5)

def drain(s):
    counts['drains']+=1
    s.mark(0,0,.113,.86,.36,coal)
    for j in range(9):
        s.mark(j*.095-.38,0,.12,.04,.315,'75756d')
    s.mark(0,0,.123,.86,.024,'858176')

def utility(s):
    counts['covers']+=1
    for r,z,c in [(.44,.11,'242928'),(.398,.115,'635e56'),(.335,.12,'393d39')]:
        s.disk(0,0,z,r,c)
    for j in range(-3,4):
        s.mark(j*.083,0,.126,.032,.58-.024*j*j,'747169')
    s.mark(0,0,.13,.46,.063,coal)

for x in (-142,121):
    for y in range(-62,70,14):
        for side in [-1,1]:
            drain(Site(x+side*4.07,y,pi/2))
        if y%28==-6%28: utility(Site(x+1.13,y-2.2))
for x in range(-131,116,12):
    drain(Site(x,80.07))
    if (x+131)%24==0:utility(Site(x,74.54))

# Supplement the existing alternating lamps with twin LED heads along the transit route.
for x,y,a in [(-137.1,13,pi),(-146.87,53.2,0),(-137.1,-27,pi),
              (-137.1,65,pi),(125.9,47,pi),(-31,80.93,-pi/2),(77,80.93,-pi/2)]:
    counts['lamps']+=1
    s=Site(x,y,a)
    s.box(0,0,.23,.32,.32,.57,steel)
    s.box(0,0,.8,.12,.12,6.2,steel)
    for side in [-1,1]:
        s.box(.83,.39*side,6.84,1.78,.078,.105,steel)
        s.box(1.64,.39*side,6.81,.8,.33,.135,'333c40')
        s.box(1.64,.39*side,6.784,.73,.29,.035,'ffe9b9','Lamps')

# Match the fascia names and nearest commercial frontage from city_detail.py.
west={412:0,413:2,425:3,426:1,427:5,423:7,424:6}
for i,(poly,_,_) in enumerate(blocks):
    pts=list(orient_polygons(Polygon(poly)).exterior.coords)
    candidates=[]
    for a,b in zip(pts,pts[1:]):
        if dist(a,b)<3: continue
        mid=LineString([a,b]).centroid
        k=network.nearest(mid)
        candidates.append((mid.distance(network.geometries[k]),a,b,lines[k][0]))
    if not candidates:continue
    d,a,b,width=min(candidates)
    if dist(a,b)<=6.8 or width<7 or not 2.35<d<13 or (i not in west and i%3==0):continue
    if abs(a[0])>221 or abs(a[1])>161:continue
    s=Site(*a,atan2(b[1]-a[1],b[0]-a[0]))
    idx=west.get(i,i%8)
    x=dist(a,b)-1.4
    s.box(x,-1.14,3.67,.097,2.34,.11,coal)
    s.box(x,-1.57,2.79,.16,1.49,.84,coal)
    for side in [-1,1]:
        badge=Site(*s.p(x+.09*side,-1.57,0)[:2],atan2(s.s,s.c)+side*pi/2)
        badge.sign(0,0,2.83,1.44,.75,idx)
    counts['blade signs']+=1

(cache/'city-infrastructure.json').write_text(json.dumps(layers,separators=(',',':')))
print(counts)
