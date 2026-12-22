import bpy,mathutils
D=bpy.data
s=bpy.context.scene
print(s.render.engine,s.world.name,s.camera.name)
for c in D.collections:print(c.name,len(c.objects),[o.name for o in list(c.objects)[:3]])
with open('.cache/sitedata.txt','w',encoding='utf8') as f:
 for o in s.objects:
    if o.type not in {'MESH','CURVE','FONT','LIGHT','CAMERA'}:continue
    p=[o.matrix_world@mathutils.Vector(t) for t in o.bound_box]
    f.write(o.name+'|'+str([round(v,2) for a in zip(*p) for v in (min(a),max(a))])+'|'+str([m.name for m in getattr(o.data,'materials',[]) if m])+'\n')
print('WORLD',[(n.name,n.type) for n in s.world.node_tree.nodes])
print('LIGHTS',[(o.name,tuple(o.rotation_euler),o.data.energy) for o in s.objects if o.type=='LIGHT'][:6])
