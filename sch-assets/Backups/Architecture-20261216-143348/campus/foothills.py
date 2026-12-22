"""Generate a continuous mountain belt, sampled in polar coordinates in metres."""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import map_coordinates
root = Path(__file__).resolve().parents[3]
out = root/'school-management-system/frontend/public/landscape'
rng=np.random.default_rng(67)
radius=np.linspace(515,1250,74)[:,None]
angle=np.arange(1024)*np.pi/512
x=radius*np.cos(angle)
y=radius*np.sin(angle)

def field(scale,x=x,y=y):
    n=int(2800/scale)+16
    values=rng.uniform(-1,1,(n,n))
    return map_coordinates(values,[(x+1400)/scale,(y+1400)/scale],order=3,mode='reflect')

warp=field(141)*32+field(48)*14
r=radius+warp
def crest(center,span):
    return np.maximum(0,1-abs(r-center)/span)
# Overlapping spurs, with finer erosion features increasingly visible near the crest.
rough=sum((1-abs(field(s))-.54)*amp for s,amp in [(165,65),(85,39),(42,20),(21,11),(10,5)])
z=np.maximum.reduce([crest(685,160)*(92+field(132)*38),
                     crest(890,240)*(193+field(208)*65),
                     crest(1135,305)*(268+field(245)*80)])
roughness=np.clip((radius-523)/152,0,1)
# Erosion channels run down the slope with a smaller lateral meander.
direction=angle+field(83)*.012
channels=np.abs(field(36,np.cos(direction)*740,np.sin(direction)*740))
z+=(rough*1.12-25*np.exp(-channels*5))*roughness
z+=np.clip((radius-963)/135,0,1)*crest(1135,305)*22
z*=.88+.18*np.sin(angle)
z=np.clip(z,0,600)
z[0]=-5
z[-1]=-25
(z*50).round().astype('<i2').tofile(out/'foothills.bin')
trees=json.loads((root/'.cache/district.json').read_text())[1]
(out/'groves.json').write_text(json.dumps(trees,separators=(',',':')))
print(z.shape,z.max(),len(trees))
