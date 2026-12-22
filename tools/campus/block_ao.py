"""Bake sky visibility at street and rooftop level from the district height field."""
from pathlib import Path
import json,math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
root=Path(__file__).resolve().parents[3]
cache=root/'.cache'
assets=root/'school-management-system/frontend/public/landscape'
blocks=json.loads((cache/'district.json').read_text())[0]
res=1536
scale=res/900
def raster(coords):
    return [((450+x)*scale,(450-y)*scale) for x,y,*_ in coords]
field=Image.new('F',(res,res))
draw=ImageDraw.Draw(field)
for poly,n,_ in sorted(blocks,key=lambda b:b[1]):
    draw.polygon(raster(poly),fill=n*3.1)
# Account for projecting shop roofs, stairwell roofs and tank lids.
layers=json.loads((cache/'city-architecture.json').read_text())
for key in ('Roof','Masonry','Solar'):
    for pts,c,uv in layers[key]:
        z=max(t[2] for t in pts)
        if z<2 or z-min(t[2] for t in pts)>.8: continue
        if max(t[0] for t in pts)-min(t[0] for t in pts)<.25:continue
        if max(t[1] for t in pts)-min(t[1] for t in pts)<.25:continue
        if z<4 and z!=3.08: continue
        draw.polygon(raster(pts),fill=z)
H=np.asarray(field)
# Sample horizon angles in twelve azimuths. The two maps keep tall objects
# from projecting their own ground shadows onto their roof surfaces.
street=np.zeros_like(H)
roof=np.zeros_like(H)
for i in range(12):
    angle=i*math.tau/12
    ground=np.zeros_like(H)
    top=np.zeros_like(H)
    for r in (1,2,4,7,12,20,32,54):
        a,b=round(math.sin(angle)*r),round(math.cos(angle)*r)
        s=np.roll(H,(a,b),axis=(0,1))
        if a>0:s[:a,:]=0
        if a<0:s[a:,:]=0
        if b>0:s[:,:b]=0
        if b<0:s[:,b:]=0
        np.maximum(ground,s*(scale/r),out=ground)
        np.maximum(top,(s-H)*(scale/r),out=top)
    for target,slopes in ((street,ground),(roof,top)):
        target+=slopes/np.sqrt(1+slopes**2)/12
contact=gaussian_filter((H>0).astype('f'),1.75)
channels=[1-.7*gaussian_filter(street,1.2)-.2*contact,1-.82*gaussian_filter(roof,1),1-.63*contact]
ao=np.clip(np.stack(channels,axis=2)*255,38,255).astype('uint8')
Image.fromarray(ao).save(assets/'district-ao.webp',quality=94,method=4)
print('Baked AO',len(blocks),ao.min(),ao.max())
