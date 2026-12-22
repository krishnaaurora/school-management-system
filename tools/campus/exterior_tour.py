"""Blender session menu for inspecting Greenfield. Loaded explicitly from the terminal."""
import bpy
from mathutils import Vector

class GREENFIELD_OT_view(bpy.types.Operator):
    bl_idname='greenfield.view'
    bl_label='Greenfield exterior'
    name:bpy.props.StringProperty()
    walk:bpy.props.BoolProperty(default=False)

    def execute(self,context):
        camera=bpy.data.objects.get(self.name)
        if not camera or context.area.type!='VIEW_3D':
            return {'CANCELLED'}
        space=context.space_data
        region=next(r for r in context.area.regions if r.type=='WINDOW')
        rv=space.region_3d
        # Copy the eye pose without moving the render camera.
        rv.view_perspective='PERSP'
        rv.view_rotation=camera.matrix_world.to_quaternion()
        rv.view_distance=2.0
        rv.view_location=camera.location+rv.view_rotation@Vector((0,0,-2.0))
        space.lens=2*camera.data.lens
        if self.walk:
            with context.temp_override(area=context.area,region=region):
                bpy.ops.view3d.walk('INVOKE_DEFAULT')
        return {'FINISHED'}

class GREENFIELD_MT_tour(bpy.types.Menu):
    bl_idname='GREENFIELD_MT_tour'
    bl_label='Greenfield'
    def draw(self,context):
        layout=self.layout
        layout.operator_context='EXEC_DEFAULT'
        start=layout.operator('greenfield.view',text='Walk from the gate',icon='PLAY')
        start.name='03 - Walk in'
        start.walk=True
        layout.separator()
        for camera in sorted(bpy.data.collections['47 | Exterior viewpoints'].objects,key=lambda o:o.name):
            layout.operator('greenfield.view',text=camera.name,icon='CAMERA_DATA').name=camera.name
        layout.separator()
        layout.label(text='WASD to move, mouse to look')
        layout.label(text='Enter to stop, Esc to return')

def menu(self,context):
    if bpy.data.collections.get('47 | Exterior viewpoints'):
        self.layout.menu('GREENFIELD_MT_tour',text='Greenfield')

for cls in (GREENFIELD_OT_view,GREENFIELD_MT_tour):
    bpy.utils.register_class(cls)
bpy.types.VIEW3D_MT_editor_menus.append(menu)
print('GREENFIELD ready',bpy.data.filepath, bpy.context.scene.camera.name,flush=True)
