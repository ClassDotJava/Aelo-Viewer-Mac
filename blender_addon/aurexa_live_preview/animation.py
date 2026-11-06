"""Local SL-named bone rotation stream. No animation upload or retargeting."""
import math,os,uuid,xml.etree.ElementTree as ET
from pathlib import Path
import bpy
from bpy.props import BoolProperty
from bpy.app.handlers import persistent
_armature=None

def encode(bones):
    if not bones or len(bones)>512:raise ValueError('Use 1–512 SL named bones')
    root=ET.Element('llsd');m=ET.SubElement(root,'map')
    for key,tag,value in [('format','string','AurexaAnimation'),('version','integer','1'),('revision','string',uuid.uuid4().hex)]:
        ET.SubElement(m,'key').text=key;ET.SubElement(m,tag).text=value
    ET.SubElement(m,'key').text='bones';bm=ET.SubElement(m,'map')
    for name,values in bones.items():
        if len(values)!=4 or any(not math.isfinite(v) for v in values) or abs(sum(v*v for v in values)-1)>0.02:raise ValueError('Invalid rotation for '+name)
        ET.SubElement(bm,'key').text=name;a=ET.SubElement(bm,'array')
        for v in values:ET.SubElement(a,'real').text=format(v,'.9g')
    data=ET.tostring(root,encoding='utf-8',xml_declaration=True)
    if len(data)>131072:raise ValueError('Bone frame is too large')
    return data

def frame(armature,depsgraph):
    arm=armature.evaluated_get(depsgraph);world=arm.matrix_world.to_quaternion();deltas={};bones={}
    for pb in arm.pose.bones:
        rest=(world@pb.bone.matrix_local.to_quaternion()).normalized()
        pose=(world@pb.matrix.to_quaternion()).normalized()
        deltas[pb.name]=(pose@rest.inverted()).normalized()
    for pb in arm.pose.bones:
        if not pb.name.startswith('m'):continue
        delta=deltas[pb.name]
        if pb.parent:delta=deltas[pb.parent.name].inverted()@delta
        delta.normalize();bones[pb.name]=(delta.x,delta.y,delta.z,delta.w)
    return encode(bones)

def tick():
    global _armature
    try:
        if _armature is None or not bpy.context.scene.aurexa_animation:return None
        if _armature.name not in bpy.data.objects:raise ValueError('Armature was removed')
        folder=Path(bpy.path.abspath(bpy.context.scene.aurexa_live.folder)).expanduser().resolve();folder.mkdir(parents=True,exist_ok=True)
        data=frame(_armature,bpy.context.evaluated_depsgraph_get());temp=folder/'animation.tmp';temp.write_bytes(data);os.replace(temp,folder/'animation.xml')
        bpy.context.scene.aurexa_live.status='Streaming SL bone rotations. Choose animation.xml in Aurexa.'
    except Exception as exc:
        _armature=None
        if hasattr(bpy.context.scene,'aurexa_animation'):bpy.context.scene.aurexa_animation=False;bpy.context.scene.aurexa_live.status='Animation stopped: '+str(exc)
        return None
    return .1

@persistent
def stop(_=None):
    global _armature
    _armature=None
    if hasattr(bpy.context.scene,'aurexa_animation'):bpy.context.scene.aurexa_animation=False
    if bpy.app.timers.is_registered(tick):bpy.app.timers.unregister(tick)

class AUREXALIVE_OT_animation(bpy.types.Operator):
    bl_idname='aurexa_live.animation';bl_label='Start / stop live animation'
    def execute(self,context):
        global _armature
        if context.scene.aurexa_animation:stop();return {'FINISHED'}
        obj=context.object
        if not obj or obj.type!='ARMATURE':self.report({'ERROR'},'Select an SL-named armature first');return {'CANCELLED'}
        try:frame(obj,context.evaluated_depsgraph_get())
        except Exception as exc:self.report({'ERROR'},str(exc));return {'CANCELLED'}
        _armature=obj;context.scene.aurexa_animation=True;bpy.app.timers.register(tick,first_interval=.01);return {'FINISHED'}

def draw(layout,context):
    box=layout.box();box.label(text='Live SL animation',icon='ARMATURE_DATA');box.operator('aurexa_live.animation',text='Stop animation stream' if context.scene.aurexa_animation else 'Stream selected armature')
    for text in ['Choose animation.xml in Aurexa.','Scrub or play the Blender timeline.','SL mBone names; rotation only.','Keep rig axes aligned with SL.','Clear in viewer restores movement.']:box.label(text=text)

def register():
    bpy.utils.register_class(AUREXALIVE_OT_animation);bpy.types.Scene.aurexa_animation=BoolProperty(default=False,options={'SKIP_SAVE'});bpy.app.handlers.load_pre.append(stop)
def unregister():
    stop()
    if stop in bpy.app.handlers.load_pre:bpy.app.handlers.load_pre.remove(stop)
    del bpy.types.Scene.aurexa_animation;bpy.utils.unregister_class(AUREXALIVE_OT_animation)
