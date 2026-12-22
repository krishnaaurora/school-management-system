"""Sample the Copernicus GLO-30 surface around the district origin. No runtime DEM access."""
from pathlib import Path
import zlib,math
import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter

root=Path(__file__).resolve().parents[3]
cache=root/'.cache'
assets=root/'school-management-system/frontend/public/landscape'
lat,lon=30.3375,78.059
# Columns at this latitude are 1 arcsecond wide. The COG is pixel-is-point.
def tile(east):
    src=cache/f'valley{east}.tif'
    if not src.exists():
        src=cache/f'Copernicus_DSM_COG_10_N30_00_E0{east}_00_DEM.tif'
    cols=[0,1] if east==78 else [2,3]
    with tifffile.TiffFile(src) as f:
        p=f.pages[0]
        assert p.shape==(3600,3600) and p.tilewidth==p.tilelength==1024
        assert tuple(p.tags[33922].value[3:5])==(east,31) and p.predictor==3
        def block(k):
            # TIFF floating-point horizontal differencing, most-significant plane first.
            f.filehandle.seek(p.dataoffsets[k])
            raw=zlib.decompress(f.filehandle.read(p.databytecounts[k]))
            planes=np.frombuffer(raw,dtype='u1').reshape(1024,4096).cumsum(1,dtype='u1')
            return planes.reshape(1024,4,1024).transpose(0,2,1).copy().view('>f4')[:,:,0]
        return np.block([[block(r*4+c) for c in cols] for r in (1,2,3)])[:2576,:2048 if east==78 else 1552]
dem=np.hstack([tile(77),tile(78)]).astype('f')
def sample(x,y):
    return map_coordinates(dem,[(31-lat-y/111100)*3600-1024,
        (lon-78+x/96000)*3600+1552],order=1,mode='nearest')
datum=float(np.median(sample(*np.meshgrid(np.arange(-90,91,30),np.arange(-90,91,30)))))
assert 500<datum<850
# Curved coordinate grid, increasingly wide spacing away from the city.
radii=np.r_[np.linspace(515,1800,19),np.linspace(2100,17100,51),np.linspace(18000,32000,15)]
az=np.arange(1024)*math.tau/1024
r=radii[:,None]
x,y=r*np.cos(az),r*np.sin(az)
z=sample(x,y)-datum
assert np.all(np.isfinite(z)) and z.max()<3100 and z.min()>-750
# Interpolate into the untouched campus. Smooth the city boundary but keep distant ridges.
blend=np.clip((r-620)/900,0,1)
blend=blend*blend*(3-2*blend)
z=blend*z-5*(1-blend)
# First 85 floats store the exact radial positions. Each height unit is 10 cm.
with (assets/'doon.bin').open('wb') as out:
    radii.astype('<f4').tofile(out)
    (z*10).round().astype('<i2').tofile(out)
# Use the DEM's full spatial detail to precompute slope, insolation, and local relief.
# This preserves fine shadow variation without a dense mesh or runtime terrain shadows.
ax=np.linspace(-32000,32000,2048,dtype='f')
e=sample(*np.meshgrid(ax,ax[::-1]))
smooth=gaussian_filter(e,.75)
south,east=np.gradient(smooth,64000/2047)
slope=np.hypot(south,east)
sun=(.82*east+.39*south+.43)/np.sqrt(1+slope**2)
relief=smooth-gaussian_filter(smooth,12)
shade=np.clip(.43+.78*sun+.0017*relief,.19,1.23)
stone=np.clip((slope-.43)*1.45,0,1)
# Three data channels for Blender and the browser, independent of colour management.
rgb=np.stack([shade/1.25,stone,np.clip(.5+relief/230,0,1)],axis=2)
Image.fromarray((255*rgb).astype('uint8')).save(assets/'doon-relief.webp',quality=91)
print('Datum, range, grid',datum,z.min(),z.max(),z.shape)
for a in [0,90,180,270]:
    k=int(a*1024/360)
    i=np.argmax(z[:,k]/radii)
    print('Bearing counterclockwise from east',a,'sightline',radii[i],z[i,k],math.degrees(math.atan(z[i,k]/radii[i])))

# Periodic, directional capillary ripples. Store the two slopes in linear RG.
rng=np.random.default_rng(701)
shape=(512,512)
waves=np.zeros(shape,dtype='f')
for sigma,weight in [((1.1,4.3),.27),((3,12),1.),((9,23),2.2)]:
    band=gaussian_filter(rng.standard_normal(shape),sigma,mode='wrap')
    waves+=weight*band/band.std()
slopes=[np.roll(waves,1,axis=i)-np.roll(waves,-1,axis=i) for i in (1,0)]
data=np.stack([s/s.std() for s in slopes]+[np.zeros(shape)],axis=2)
Image.fromarray(np.clip(128+38*data,0,255).astype('uint8')).save(assets/'pond-slopes.webp',quality=94)
