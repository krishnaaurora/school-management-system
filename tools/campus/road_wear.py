"""Rasterize ambient shade, wheel paths and patch repairs from local map geometry."""
from pathlib import Path
import json,random
from PIL import Image, ImageDraw, ImageFilter
from shapely import LineString, Polygon, Point, STRtree, union_all
from shapely.ops import substring

root=Path(__file__).resolve().parents[3]
out=root/'school-management-system/frontend/public/landscape'
rng=random.Random(721)
im=Image.new('L',(2304,2304),227)
pen=ImageDraw.Draw(im)
def uv(points):
    return [(round(1152+x*4),round(1152-y*4)) for x,y in points]
def draw_line(geometry,color,size):
    for segment in getattr(geometry,'geoms',[geometry]):
        if segment.length>0:
            pen.line(uv(segment.coords),color,size)
lines=json.loads((root/'.cache/district-lines.json').read_text())
lines.extend([(8.6,[[-142,-72],[-142,76],[121,76],[121,-27],[122,-72],[-142,-72]]),
              (9,[[44,-27],[120,-27]])])
for width,coords in lines:
    path=LineString(coords)
    if path.length<9:continue
    for side in (-1,1):
        draw_line(path.offset_curve(side*(width/2-.22)),145,3)
        for distance in (-.78,.78):
            track=path.offset_curve(side*(width*.25+distance))
            if track.length>0:
                draw_line(track,rng.randint(162,199),2)
    for d in range(7,int(path.length)-5,19):
        if rng.random()>.48:continue
        repair=substring(path,d,d+rng.uniform(.6,4)).offset_curve(rng.uniform(-1,1))
        draw_line(repair,rng.randint(140,185),rng.randint(3,9))
im=im.filter(ImageFilter.GaussianBlur(.76))
blocks,trees=json.loads((root/'.cache/district.json').read_text())
mask=Image.new('L',im.size,255)
pen=ImageDraw.Draw(mask)
for poly,_,_ in blocks:
    pen.polygon(uv(Polygon(poly).buffer(.56).exterior.coords),83)
for x,y,r in trees:
    u,v=uv([(x,y)])[0]
    pen.ellipse((u-r*3,v-r*3,u+r*3,v+r*3),129)
# Check curb setbacks and sight lines against all nearby streets.
roads=union_all([LineString(c).buffer(w/2) for w,c in lines])
lots=STRtree([Polygon(p) for p,_,_ in blocks])
avenue=[]
for width,coords in lines[:-2]:
    if width<7:continue
    path=LineString(coords)
    for d in range(9,int(path.length)-6,17):
        a,b=path.interpolate(d-1),path.interpolate(d+1)
        t=path.interpolate(d)
        for s in [-1,1]:
            offset=s*(width/2+1.09)/max(.01,a.distance(b))
            x,y=t.x+(b.y-a.y)*offset,t.y-(b.x-a.x)*offset
            point=Point(x,y)
            if point.distance(Point(0,0))>265 or point.distance(roads)<.91:continue
            if len(lots.query(point,predicate='dwithin',distance=2.6)):continue
            if any((x-u)**2+(y-v)**2<9**2 for u,v,_ in avenue): continue
            avenue.append([round(x,2),round(y,2),round(rng.uniform(5.4,8.4),2)])
            u,v=uv([(x,y)])[0]
            pen.ellipse((u-4,v-4,u+4,v+4),60)
print('Avenue trees',len(avenue))
(out/'avenue.json').write_text(json.dumps(avenue,separators=(',',':')))
for key,items in json.loads((root/'.cache/street-mesh.json').read_text()).items():
    if key.endswith('Bodywork'):
        for color,verts in items:
            if color=='212124':
                pen.polygon(uv([(x,y) for x,y,_ in verts]),24)
from PIL import ImageChops
ImageChops.multiply(im,mask.filter(ImageFilter.GaussianBlur(3.2))).save(out/'wear.webp',quality=89)
