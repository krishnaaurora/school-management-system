"""Build district data and a ground atlas from the local Dehradun OSM extract."""
from pathlib import Path
import math, json, random
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely import box, Polygon, LineString, Point, STRtree, constrained_delaunay_triangles
from shapely.affinity import rotate, translate
from shapely.ops import nearest_points

root = Path(__file__).resolve().parents[3]
cache = root / '.cache'
public = root / 'school-management-system/frontend/public/landscape'
rng = random.Random(811)
osm = ET.parse(cache/'dehradun.osm')
nodes = {n.get('id'): (round((float(n.get('lon'))-78.059)*96000,2),
                       round((float(n.get('lat'))-30.3375)*111100,2)) for n in osm.findall('node')}
# Reserve the school, its perimeter streets and the existing row of villas.
campus = box(-147,-80,127,81).union(box(-117,-115,101,-79))
limit = Point(0,0).buffer(446)
streets, footprints = [], []
for w in osm.findall('way'):
    tags = {t.get('k'):t.get('v') for t in w.findall('tag')}
    coords = [nodes[t.get('ref')] for t in w.findall('nd')]
    if 'building' in tags and len(coords)>=4:
        p = Polygon(coords).buffer(0).simplify(.28)
        if p.geom_type=='Polygon' and limit.contains(p) and not campus.intersects(p) and p.area>14:
            footprints.append(p)
    if 'highway' in tags and len(coords)>1:
        width = {'primary':10,'tertiary':7,'service':3.6}.get(tags['highway'],4.7)
        road = LineString(coords).intersection(limit).difference(campus)
        for line in getattr(road,'geoms',[road]):
            if line.length>3:
                streets.append((width,line))

network = STRtree([s for _,s in streets])
for route in [[(-142,-73),(-158,-97),(-208,-143),(-251,-203)],[(121,-28),(144,-28),(170,-20)],
              [(122,76),(122,110),(118,135)],[(-2,-88),(-2,-126),(-14,-161)]]:
    end = Point(route[-1])
    target = nearest_points(end,network.geometries[network.nearest(end)])[1]
    streets.append((7,LineString(route+[target.coords[0]]).simplify(.2)))
# Extend routes cut at the campus boundary to meet the existing perimeter street.
mapped = len(streets)-4
for width,street in streets[:mapped]:
    for x,y in [street.coords[0],street.coords[-1]]:
        if abs(x+147)<.01 or abs(x-127)<.01:
            streets.append((width,LineString([(x,y),(-142 if x<0 else 121,y)])))
        elif abs(y-81)<.01:
            streets.append((width,LineString([(x,y),(x,76)])))
        elif abs(y+80)<.01 and x< -117:
            streets.append((width,LineString([(x,y),(x,-72)])))
roads = STRtree([line.buffer(w/2+.9) for w,line in streets])
lots = [p for p in footprints if not len(roads.query(p,predicate='intersects'))]
real = len(lots)
occupied = STRtree(lots+[campus])
grid = {}
def free(p):
    if not limit.contains(p) or len(roads.query(p,predicate='intersects')) or len(occupied.query(p,predicate='intersects')):
        return False
    x,y = p.centroid.coords[0]
    return not any(p.intersects(q) for i in range(int(x//24)-1,int(x//24)+2)
                   for j in range(int(y//24)-1,int(y//24)+2) for q in grid.get((i,j),[]))

for w,line in streets:
    for side in [-1,1]:
        d = rng.uniform(4,13)
        while d<line.length:
            a,b = line.interpolate(d-2),line.interpolate(d+2)
            angle = math.atan2(b.y-a.y,b.x-a.x)
            width,depth = rng.uniform(7,14),rng.uniform(8,16)
            offset = (w/2+depth/2+rng.uniform(2,6))*side
            pt = line.interpolate(d)
            x,y = pt.x-math.sin(angle)*offset,pt.y+math.cos(angle)*offset
            p = translate(rotate(box(-width/2,-depth/2,width/2,depth/2),angle,use_radians=True),x,y)
            if free(p.buffer(1.1)) and rng.random()<.84:
                grid.setdefault((int(x//24),int(y//24)),[]).append(p)
                lots.append(p)
            d += width+rng.uniform(2,6)

size = 3072
scale = size/900
def pixel(x,y):
    return (round((450+x)*scale),round((450-y)*scale))
def path(points):
    return [pixel(*p) for p in points]
im = Image.new('RGB',(size,size),'#677341')
draw = ImageDraw.Draw(im)
shadows = Image.new('L',im.size,255)
shade = ImageDraw.Draw(shadows)
buildings = []
def outline(p):
    return [[round(x,2),round(y,2)] for x,y in list(p.exterior.coords)[:-1]]
for p in lots:
    floors = rng.choices([1,2,3,4,5],[12,40,31,14,3])[0]
    h = floors*3.1
    plot = p.buffer(rng.uniform(2,5),join_style='mitre',mitre_limit=1.6)
    draw.polygon(path(plot.exterior.coords),rng.choice(['#948979','#b4a78b','#87866f','#978d7b','#807c69']),'#585a48',2)
    shadow = p.union(translate(p,h*1.9,h*.91)).convex_hull
    shade.polygon(path(shadow.exterior.coords),137)
    buildings.append([outline(p),floors,[outline(t) for t in constrained_delaunay_triangles(p).geoms]])
# Route the southern frontage between the pre-existing villas.
streets.extend((4.7,LineString(path)) for path in [
    [(-82.67,-115),(-93,-112),(-93,-87)],
    [(8.19,-115),(18,-113),(20.51,-115)],
    [(18,-113),(18,-87)],
    [(-141.16,-80),(-142,-72)],
])
# Draw by layer so the carriageway stays continuous at junctions.
(cache/'district-lines.json').write_text(json.dumps([[w,list(line.coords)] for w,line in streets]))
for extra,col in [(3.4,'#554f42'),(2.9,'#b4aa96'),(.7,'#ddd4ba'),(0,'#4b4946'),(-.65,'#5d5a55')]:
    for w,line in streets:
        draw.line(path(line.coords),col,max(1,round((w+extra)*scale)),joint='curve')
        for p in [line.coords[0],line.coords[-1]]:
            x,y=pixel(*p)
            radius=(w+extra)*scale*.5
            draw.ellipse((x-radius,y-radius,x+radius,y+radius),col)
for w,line in streets:
    if w>=7:
        for d in range(4,int(line.length)-4,7):
            draw.line(path([line.interpolate(k).coords[0] for k in [d,d+3]]),'#ded5b8',1)
trees = []
obstacles = STRtree(lots+[campus]+[line.buffer(w/2) for w,line in streets])
for i in range(4900):
    x,y = rng.uniform(-442,442),rng.uniform(-442,442)
    r = rng.uniform(1.8,4.8)
    if x*x+y*y>443**2 or len(obstacles.query(Point(x,y),predicate='dwithin',distance=r*.65)):
        continue
    trees.append([round(x,2),round(y,2),round(r,2)])
    sx,sy = x+3.7*r,y+1.75*r
    shade.ellipse([pixel(sx-r*1.45,sy+r),pixel(sx+r*1.45,sy-r)],145)
# Multi-scale variation keeps large areas from reading as a uniform lawn.
noise = np.random.default_rng(753)
light = np.asarray(shadows.filter(ImageFilter.GaussianBlur(2.1)),dtype='float32')/255
for res,amt in [(38,.115),(194,.07),(970,.055),(size,.043)]:
    light += np.asarray(Image.fromarray(noise.normal(0,amt,(res,res)).astype('float32')).resize(im.size,Image.Resampling.BILINEAR))
Image.fromarray(np.clip(np.asarray(im)*light[:,:,None],0,255).astype('uint8')).save(cache/'district.jpg',quality=88)
Image.open(cache/'district.jpg').save(cache/'district.webp',quality=78)
(cache/'district.json').write_text(json.dumps([buildings,trees]))
(public/'district-osm.json').write_text(json.dumps(dict(roads=[[w,list(line.coords)] for w,line in streets[:mapped]],footprints=[outline(p) for p in lots[:real]]),separators=(',',':')))
print(mapped,real,len(lots)-real,len(trees))
