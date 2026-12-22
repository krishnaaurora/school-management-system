import bpy
D=bpy.data
for name in ['Loop road','Kerbs','Road edge','West footpath','Walkway','Ground','Track','Field','High street','Hedge','Hedge.1041','Street light.005']:
 o=D.objects[name]
 print('SITE',name,o.type,tuple(o.location),o.hide_render,o.hide_viewport)
 if o.type=='MESH' and name in ['Loop road','Road edge','West footpath','Walkway']:print('PTS',[(round(p.x,1),round(p.y,1)) for p in [o.matrix_world@v.co for v in o.data.vertices] if p.y<-52 or name in ['Walkway','West footpath']][:24])
print('SITE',[(c.name,c.hide_viewport,c.hide_render) for c in D.collections if c.hide_viewport or c.hide_render])
print('SITE',bpy.context.scene.view_settings.look, bpy.context.scene.view_settings.exposure)
print('SITE',[(i.name,i.size[:]) for i in D.images if 'sky' in i.name or i.name.endswith('hdr')])
