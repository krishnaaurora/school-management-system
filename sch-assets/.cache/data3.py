import bpy
D=bpy.data
for name in ['Hornbeam','Bark0.030','Crown0.030','TerminalSprig.093','Garden hedges.001','Street Road','High street','Evening']:
 o=D.objects[name]
 print(name,o.hide_render,o.hide_viewport,tuple(o.location),tuple(o.dimensions))
for n in bpy.context.scene.world.node_tree.nodes: print(n.name,[(p.name,p.default_value if p.type=='VALUE' else p.type) for p in n.inputs if not p.is_linked],[(p.name,p.links[0].from_node.name) for p in n.inputs if p.is_linked])
for o in D.collections['20 | Students'].objects:
 if o.location.x<-26:print(o.name,tuple(round(v,1) for v in o.location))
