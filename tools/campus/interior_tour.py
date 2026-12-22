"""Session-only Blender controls for Greenfield's interior tour."""
import bpy, math, time, runpy
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,hypot

stops={
    'Admissions':(49,-53.7,0),
    'Counselling':(81,-53.7,0),
    'Student reception':(62.1,6,-pi/2),
    'Corridor':(59.53,5.85,pi/2),
    'English':(61,9.22,0),
    'Mathematics':(71,9.22,0),
    'Science':(81,9.22,0),
    'Computing':(91,9.22,0),
    'Entrance':(75,-1.87,0),
}
modes=('First person','Follow','Front')
# Clearances include the body radius. Also limit the orbit along each camera boom.
def clear(x,y):
    if y<-40:
        if -62.35<y<-55.42 and 45.9<x<84.1:
            return not any(hypot(x-t,y+58)<.85 for t in (63,68)) and not (abs(x-54)<1.36 and abs(y+59.8)<.69 or abs(x-86)<1.36 and abs(y+61.8)<.69)
        for center in (49,81):
            d=abs(x-center)
            if -55.5<y<-54.54 and d<.8:return True
            if -54.65<y<-49.19 and d<3.01:
                return hypot(d-2.82,y+50.7)>.79
        return False
    if -6.5<y<4.55 and 74.4<x<76.54:return True
    if 4.4<y<7.55 and 58.67<x<95.55:
        if y>6.91 and any(abs(x-c)<1.48 for c in (64,74,84,94)):return False
        return not any(hypot(x-c,y-7.24)<.63 for c in (66.21,76.16,86.25,95.29))
    for c in (61,71,81,91):
        if 7.45<y<16.99 and abs(x-c)<.61:return True
        if abs(x-c)<4.39 and (15.45<y<16.36 or 8.48<y<9.06 and x>c-.56):return True
    return False

def travel(x,y,dx,dy):
    n=max(1,math.ceil(hypot(dx,dy)/.04))
    for _ in range(n):
        if clear(x+dx/n,y):x+=dx/n
        if clear(x,y+dy/n):y+=dy/n
    return x,y

def pose(x,y,yaw,pitch,mode):
    d=Vector((sin(yaw),cos(yaw),0))
    floor=.13 if y<-40 else .11
    origin=Vector((x,y,floor))
    if mode==0:
        return origin+Vector((0,0,1.61)),Vector((d.x*cos(pitch),d.y*cos(pitch),sin(pitch)))
    sign=1 if mode==2 else -1
    distance=0
    for i in range(1,59):
        t=.05*i
        if not clear(x+sign*d.x*t,y+sign*d.y*t):break
        distance=t
    distance=max(.32,distance)
    eye=origin+d*sign*distance+Vector((0,0,1.69+.11*distance-sin(pitch)*distance))
    target=origin+Vector((0,0,1.55-min(1,distance/2.4)*.45))
    return eye,target-eye

# The school model already contains a uniformed student. Animate a private
# copy of that mesh only while the operator is active.
class Walker:
    def __init__(self,scene):
        src=bpy.data.objects['Student']
        self.obj=src.copy()
        self.obj.data=src.data.copy()
        self.obj.name='Tour visitor (temporary)'
        self.obj.hide_render=True
        self.obj.hide_select=True
        scene.collection.objects.link(self.obj)
        bpy.context.view_layer.update()
        self.obj.hide_set(True)
        self.visible=False
        self.rest=[]
        for v in self.obj.data.vertices:
            x,y,z=v.co
            if z<.91:
                side=1 if x>0 else -1
                self.rest.append((v,x,y,z,side))
    def update(self,x,y,yaw,phase,visible):
        if self.visible!=visible:
            self.obj.hide_set(not visible);self.visible=visible
        if not visible:return
        self.obj.location=(x,y,(.13 if y<-40 else .11)-.049+.014*abs(sin(phase)))
        self.obj.rotation_euler.z=pi-yaw
        for v,a,b,c,side in self.rest:
            span=max(0,.905-c)
            # Shoes, knees and hems move together. Preserve the original hand pose.
            v.co=(a,b*.54+side*span*.33*sin(phase),c+span*.085*max(0,side*cos(phase)))
        self.obj.data.update()
    def dispose(self):
        mesh=self.obj.data
        bpy.data.objects.remove(self.obj,do_unlink=True)
        if not mesh.users:bpy.data.meshes.remove(mesh)

def orient(space,eye,look):
    rv=space.region_3d
    rv.view_perspective='PERSP'
    rv.view_rotation=look.to_track_quat('-Z','Y')
    rv.view_distance=1.2
    rv.view_location=eye+look.normalized()*1.2

class GREENFIELD_OT_inside(bpy.types.Operator):
    bl_idname='greenfield.inside'
    bl_label='Walk indoors'
    bl_options={'BLOCKING','GRAB_CURSOR'}
    stop:bpy.props.StringProperty(default='Student reception')
    angle:bpy.props.IntProperty(default=0,min=0,max=2)
    def goto(self):
        self.x,self.y,self.yaw=stops[self.stop]
        self.pitch=-.065
        self.phase=0
        self.refresh()
    def refresh(self):
        self.visitor.update(self.x,self.y,self.yaw,self.phase,self.angle!=0)
        orient(self.space,*pose(self.x,self.y,self.yaw,self.pitch,self.angle))
        self.area.header_text_set('Greenfield   |   '+modes[self.angle]+'     WASD move    Mouse look    1 Eye    2 Follow    3 Front    Tab Next room    Enter Stop    Esc Return')
        self.area.tag_redraw()
    def finish(self,ctx,restore):
        ctx.window_manager.event_timer_remove(self.timer)
        self.timer=None
        self.space.clip_end=self.previous_clip
        self.visitor.dispose()
        self.area.header_text_set(None)
        if restore:
            rv=self.space.region_3d
            rv.view_location,rv.view_rotation,rv.view_distance,self.space.lens,rv.view_perspective=self.previous
        self.area.tag_redraw()
    def invoke(self,ctx,event):
        if ctx.area.type!='VIEW_3D' or ctx.mode!='OBJECT':return {'CANCELLED'}
        self.space=ctx.space_data
        self.area=ctx.area
        rv=self.space.region_3d
        self.previous=(rv.view_location.copy(),rv.view_rotation.copy(),rv.view_distance,self.space.lens,rv.view_perspective)
        self.space.lens=37
        self.previous_clip=self.space.clip_end
        self.space.clip_end=80
        self.held=set()
        self.visitor=Walker(ctx.scene)
        self.goto()
        self.last=time.monotonic()
        self.timer=ctx.window_manager.event_timer_add(.033,window=ctx.window)
        ctx.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}
    def cancel(self,ctx):
        if getattr(self,'timer',None):self.finish(ctx,True)
    def modal(self,ctx,e):
        key=e.type
        if key in ('ESC','RET','NUMPAD_ENTER','WINDOW_DEACTIVATE','RIGHTMOUSE'):
            self.finish(ctx,key in ('ESC','RIGHTMOUSE'))
            return {'FINISHED'}
        if key=='MOUSEMOVE':
            self.yaw+=(e.mouse_x-e.mouse_prev_x)*.003
            self.pitch=max(-.83,min(.72,self.pitch+(e.mouse_y-e.mouse_prev_y)*.0026))
            self.refresh()
        elif key in ('W','A','S','D','LEFT_ARROW','RIGHT_ARROW'):
            if e.value=='PRESS':self.held.add(key)
            else:self.held.discard(key)
        elif key in ('ONE','TWO','THREE','V','TAB') and e.value=='PRESS':
            if key=='TAB':
                names=list(stops)
                self.stop=names[(names.index(self.stop)+(-1 if e.shift else 1))%len(names)]
                self.goto()
            else:
                self.angle={'ONE':0,'TWO':1,'THREE':2}.get(key,(self.angle+1)%3)
                self.refresh()
        elif key=='TIMER':
            now=time.monotonic();dt=min(.12,now-self.last);self.last=now
            if not self.held:return {'RUNNING_MODAL'}
            self.yaw+=dt*1.65*(('RIGHT_ARROW' in self.held)-('LEFT_ARROW' in self.held))
            f=('W' in self.held)-('S' in self.held)
            r=('D' in self.held)-('A' in self.held)
            step=dt*2.25/max(1,hypot(f,r))
            dx=step*(f*sin(self.yaw)+r*cos(self.yaw))
            dy=step*(f*cos(self.yaw)-r*sin(self.yaw))
            x,y=travel(self.x,self.y,dx,dy)
            self.phase+=hypot(x-self.x,y-self.y)*4.72
            self.x,self.y=x,y
            self.refresh()
        return {'RUNNING_MODAL'}

class GREENFIELD_MT_inside(bpy.types.Menu):
    bl_idname='GREENFIELD_MT_inside'
    bl_label='Interior walk'
    def draw(self,ctx):
        layout=self.layout;layout.operator_context='INVOKE_REGION_WIN'
        for i,name in enumerate(modes):
            op=layout.operator('greenfield.inside',text=name+'  /  Student reception',icon='PLAY')
            op.angle=i
        layout.separator()
        for stop in stops:
            op=layout.operator('greenfield.inside',text=stop)
            op.stop=stop
        layout.separator()
        layout.label(text='1 Eye    2 Follow    3 Front    Tab Next room')
        layout.label(text='WASD Move    Mouse Look    Esc Return')

def menu(self,ctx):
    if bpy.data.collections.get('52 | Interior photography'):
        self.layout.menu('GREENFIELD_MT_inside',text='Interior walk')

if __name__=='__main__':
    if not hasattr(bpy.types,'GREENFIELD_MT_tour'):
        runpy.run_path(str(Path(__file__).with_name('exterior_tour.py')))
    for cls in (GREENFIELD_OT_inside,GREENFIELD_MT_inside):
        bpy.utils.register_class(cls)
    bpy.types.VIEW3D_MT_editor_menus.append(menu)
    print('Interior walk ready',flush=True)
