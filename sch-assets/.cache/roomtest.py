import bpy
s=bpy.context.scene
for c in bpy.data.collections:
    if c.name[:2] in ('28','29','30','32','33','34','35','36','37','38','39','40','41'):c.hide_render=True
s.render.threads_mode='FIXED';s.render.threads=5
s.render.resolution_percentage=60;s.cycles.samples=9;s.cycles.max_bounces=4
for i,name in enumerate(['Interior - Reception','Interior - Corridor','Interior - Student services','Interior - English','Interior - Science lab','Interior - Computing lab','Interior - Mathematics','02 - Sports grounds']):
    s.camera=bpy.data.objects[name]
    if i==7:
        bpy.data.collections['36 | Branching trees'].hide_render=False
        bpy.data.collections['32 | Dehradun district'].hide_render=False
        s.cycles.samples=5
    s.render.filepath=bpy.path.abspath('//Greenfield-'+name.replace(' ','-')+'.png')
    bpy.ops.render.render(write_still=True)
