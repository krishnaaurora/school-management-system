"""Run inside Blender against Greenfield-Interiors.blend after loading interior_tour.py."""
import bpy, math, runpy
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector

tour=runpy.run_path(str(Path(__file__).with_name("interior_tour.py")))
clear=tour["clear"]
travel=tour["travel"]
assert hasattr(bpy.types,'GREENFIELD_MT_inside')
assert len(bpy.data.collections['52 | Interior photography'].objects)==7
assert len([o for o in bpy.data.collections['48 | Sports enclosures'].objects if o.name.startswith('Sports portal')])==3
assert bpy.data.objects.get('Six lane straight')
assert bpy.data.objects.get('Oval outfield')
assert bpy.data.objects.get('Goal')
for name,(x,y,yaw) in tour["stops"].items():
    assert clear(x,y),name
    for mode in range(3):
        eye,d=tour['pose'](x,y,yaw,0,mode)
        assert .85<eye.z<3.5 and d.length>.2
        assert clear(eye.x,eye.y),(name,mode,eye)
        if mode:assert (eye-Vector((x,y,eye.z))).dot(Vector((math.sin(yaw),math.cos(yaw),0)))*(mode-1.5)>0
def arrive(x,y,ex,ey):
    px,py=travel(x,y,ex-x,ey-y)
    assert math.hypot(px-ex,py-ey)<.001,(x,y,ex,ey,px,py)
for x in [61,71,81,91]:
    arrive(59.4,6,x,6)
    arrive(x,6,x,16.1)
    arrive(x,16.1,x,6)
    assert travel(x,11,3,0)[0]<x+.63
    assert travel(x,11,-3,0)[0]>x-.63
    assert travel(x,16,0,3)[1]<17
arrive(75,-2,75,6)
arrive(49,-51,49,-61)
arrive(49,-61,81,-61)
arrive(81,-61,81,-51)
assert travel(62,6,-6,0)[0]>58.5
assert travel(49,-51,0,5)[1]<-49
visitor=tour["Walker"](bpy.context.scene)
for i in range(3):
    visitor.update(61,10,0,1.1,i!=0)
    assert visitor.obj.hide_get()==(i==0)
    eye,look=tour['pose'](61,10,0,0,i)
    space=SimpleNamespace(region_3d=SimpleNamespace())
    tour['orient'](space,eye,look)
    rv=space.region_3d
    assert (rv.view_location-(rv.view_rotation@Vector((0,0,-1.2)))-eye).length<.0001
visitor.dispose()
assert not bpy.data.objects.get("Tour visitor (temporary)")
print("PASS 9 locations, 27 poses, avatar, pathways, furniture collisions, three sports enclosures",flush=True)
