exec(compile(open('school-management-system/tools/campus/exterior.py',encoding='utf8').read(),'exterior.py','exec'))
import bpy
from pathlib import Path
D=bpy.data;s=bpy.context.scene
root=Path(bpy.data.filepath).parent
for c in D.collections:
    if c.name[:2] in ['32','34','35','37','38','39','41']:c.hide_render=True
for o in D.collections['40 | Doon Valley and water garden'].objects:
    if o.name.startswith(('Dehradun','Valley')):o.hide_render=True
s.cycles.samples=12;s.cycles.max_bounces=3;s.cycles.use_denoising=True
s.render.resolution_percentage=80
s.render.threads_mode='FIXED';s.render.threads=5
for name,base in [('01 - Main gate','Greenfield-Main-Gate'),('02 - Sports grounds','Greenfield-Sports')]:
    s.camera=D.objects[name]
    if 'Sports' in name:s.cycles.samples=6;s.render.resolution_percentage=70
    s.render.filepath=str(root/(base+'.png'))
    bpy.ops.render.render(write_still=True)
