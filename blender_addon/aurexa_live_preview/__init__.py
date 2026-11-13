"""Unrigged local mesh preview for Aurexa Viewer 0.61+."""
bl_info={'name':'Aurexa Live Preview','author':'Aurexa','version':(0,3,0),'blender':(4,2,0),'location':'3D View > Sidebar > Aurexa','description':'Preview selected meshes locally in Aurexa Viewer','category':'3D View'}
import math,os,shutil,time,xml.etree.ElementTree as ET
from array import array
from pathlib import Path
from textwrap import wrap
import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty,StringProperty,FloatProperty,IntProperty,PointerProperty
from . import protocol,animation
_watched=[]
_origin=None
_scene=None
_dirty_at=None
_last_send=0.0
_last_status=0.0
_exporting=False
_session=False
_recent_revisions=[]
_texture_cache={}

def folder_for(scene):return Path(bpy.path.abspath(scene.aurexa_live.folder)).expanduser().resolve()

def material_data(material,uv_name=''):
    color=(.8,.8,.8,1.);image=None;warning=''
    if material:
        color=tuple(material.diffuse_color)
        if material.use_nodes and material.node_tree:
            output=next((n for n in material.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
            surface=output.inputs.get('Surface') if output else None
            bsdf=surface.links[0].from_node if surface and surface.is_linked else None
            if bsdf and bsdf.type=='BSDF_PRINCIPLED':
                socket=bsdf.inputs.get('Base Color');color=tuple(socket.default_value)
                if socket.is_linked:
                    node=socket.links[0].from_node;vector=node.inputs.get('Vector');direct=False
                    if vector:
                        if not vector.is_linked:direct=True
                        else:
                            source=vector.links[0].from_node
                            direct=(source.type=='UVMAP' and source.uv_map in {'',uv_name}) or (source.type=='TEX_COORD' and vector.links[0].from_socket.name=='UV')
                    if node.type=='TEX_IMAGE' and node.image and node.image.source in {'FILE','GENERATED'} and direct:image=node.image;color=(1.,1.,1.,1.)
                    else:warning='Procedural/mapped shader skipped; bake a base-color image.'
            else:warning='Non-Principled shader uses viewport color.'
    return tuple(max(0.,min(1.,float(c))) for c in color[:3])+(1.,),image,warning

def save_texture(image,path):
    if not image.has_data or min(image.size)<=0:raise ValueError('Texture has no loaded pixels: '+image.name)
    if max(image.size)>4096:raise ValueError('Source image exceeds 4096 px. Resize or bake a preview image: '+image.name)
    duplicate=image.copy()
    try:
        # Image.copy does not preserve current painted/generated pixel buffers.
        pixels=array('f',[0.])*len(image.pixels);image.pixels.foreach_get(pixels);duplicate.pixels.foreach_set(pixels);del pixels
        duplicate.update();w,h=duplicate.size;factor=min(1.,1024./max(w,h))
        if factor<1.:duplicate.scale(max(1,round(w*factor)),max(1,round(h*factor)))
        duplicate.filepath_raw=str(path);duplicate.file_format='PNG';duplicate.save()
    finally:bpy.data.images.remove(duplicate)

def export_objects(context,objects,origin,refresh_textures):
    scene=context.scene;folder=folder_for(scene);unit=float(scene.unit_settings.scale_length)
    if not math.isfinite(unit) or unit<=0:raise ValueError('Scene unit scale must be positive')
    for obj in objects:
        if obj.mode=='EDIT':obj.update_from_editmode()
    depsgraph=context.evaluated_depsgraph_get()
    batches=[];images=[];warnings=set();count=0
    for obj in objects:
        if obj.type!='MESH':continue
        if any(m.type=='ARMATURE' and m.show_viewport for m in obj.modifiers):raise ValueError('Unrigged meshes only. Apply an armature on a duplicate for a static preview.')
        evaluated=obj.evaluated_get(depsgraph);mesh=evaluated.to_mesh(preserve_all_data_layers=True,depsgraph=depsgraph)
        try:
            mesh.calc_loop_triangles();count+=len(mesh.loop_triangles)
            if count>scene.aurexa_live.triangle_limit:raise ValueError('Triangle limit exceeded. Reduce modifiers or raise the limit (maximum 200,000).')
            matrix=evaluated.matrix_world.copy();det=matrix.determinant()
            if abs(det)<1e-12:raise ValueError('Zero object scale: '+obj.name)
            normals=matrix.to_3x3().inverted().transposed();uv_layer=mesh.uv_layers.active;corners=mesh.corner_normals;groups={}
            for tri in mesh.loop_triangles:
                vertices=groups.setdefault(tri.material_index,[]);loops=list(tri.loops)
                if det<0:loops.reverse()
                for lid in loops:
                    vertex=mesh.vertices[mesh.loops[lid].vertex_index];pos=((matrix@vertex.co)-origin)*unit
                    normal=normals@(corners[lid].vector if len(corners) else vertex.normal)
                    if normal.length_squared<1e-12:normal=normals@tri.normal
                    normal.normalize();uv=uv_layer.data[lid].uv if uv_layer else (0.,0.)
                    vertices.append(tuple(pos)+tuple(normal)+tuple(uv))
            for index,vertices in groups.items():
                material=mesh.materials[index] if index<len(mesh.materials) else None
                color,image,warning=material_data(material,uv_layer.name if uv_layer else '')
                if warning:warnings.add(warning)
                texture=0xFFFFFFFF
                if image and scene.aurexa_live.textures:
                    if image not in images:
                        if len(images)>=protocol.MAX_TEXTURES:raise ValueError('Maximum 8 base-color images per preview')
                        images.append(image)
                    texture=images.index(image)
                for start in range(0,len(vertices),60000):batches.append((color,texture,vertices[start:start+60000]))
        finally:evaluated.to_mesh_clear()
    if not count:raise ValueError('No mesh triangles to send')
    revision,payload=protocol.encode(batches,len(images));folder.mkdir(parents=True,exist_ok=True);written=[]
    new_cache={}
    try:
        for index,image in enumerate(images):
            path=folder/f'tex_{revision}_{index}.png'
            written.append(path)
            previous=None if refresh_textures else _texture_cache.get(image)
            if previous and previous.parent==folder and previous.is_file():
                try:os.link(previous,path)
                except OSError:shutil.copyfile(previous,path)
            else:save_texture(image,path)
            new_cache[image]=path
        protocol.publish(folder,payload)
    except Exception:
        for path in written:
            try:path.unlink(missing_ok=True)
            except OSError:pass
        raise
    _texture_cache.clear()
    _texture_cache.update(new_cache)
    _recent_revisions.append(written)
    while len(_recent_revisions)>8:
        for path in _recent_revisions.pop(0):
            try:path.unlink(missing_ok=True)
            except OSError:pass
    return f'Sent {count:,} triangles. '+(' '.join(sorted(warnings)) if warnings else 'Ready for Aurexa.')

def send(context,recapture=False,automatic=False):
    global _watched,_origin,_scene,_dirty_at,_last_send,_exporting,_session
    _last_send=time.monotonic()
    _exporting=True
    try:
        if recapture:
            objects=[o for o in context.selected_objects if o.type=='MESH']
            if not objects:raise ValueError('Select at least one mesh object')
            active=context.view_layer.objects.active;anchor=active if active in objects else objects[0];origin=anchor.matrix_world.translation.copy()
        else:
            if context.scene!=_scene:raise ValueError('Send selected to start a preview for this scene')
            objects=[]
            for obj in _watched:
                try:
                    if obj and context.view_layer.objects.get(obj.name)==obj:objects.append(obj)
                except ReferenceError:continue
            origin=_origin
            if not objects or origin is None:raise ValueError('Click Send selected to start a new preview')
        status=export_objects(context,objects,origin,refresh_textures=not automatic)
        if recapture:_watched,_origin,_scene=objects,origin,context.scene
        _session=True;context.scene.aurexa_live.status=status;_dirty_at=None;ensure_timer();return True
    except Exception as exc:
        context.scene.aurexa_live.status='Not sent: '+str(exc)
        # Windows can briefly lock the published file while the viewer reads it.
        _dirty_at=time.monotonic() if automatic and isinstance(exc,PermissionError) else None
        return False
    finally:_exporting=False

def viewer_status(scene):
    try:
        path=folder_for(scene)/'viewer_status.xml'
        stat=path.stat()
        if time.time()-stat.st_mtime>5:return 'Viewer: not responding'
        if stat.st_size>16384:return 'Viewer: invalid status file'
        nodes=list(ET.parse(path).getroot().find('map'));values={nodes[i].text:nodes[i+1].text for i in range(0,len(nodes)-1,2)}
        state=values.get('state') or 'Unknown'
        message=values.get('message')
        return 'Viewer: '+state+('\n'+message if message else '')
    except (OSError,ET.ParseError,TypeError,ValueError):return 'Viewer: choose preview.aurx in Aurexa'

def tick():
    global _last_status
    scene=bpy.context.scene
    if not _session or not hasattr(scene,'aurexa_live'):return None
    if scene!=_scene:return .5
    props=scene.aurexa_live
    now=time.monotonic()
    if now-_last_status>=1.:
        _last_status=now
        status=viewer_status(scene)
        if props.viewer_status!=status:props.viewer_status=status
    if props.auto_update and _dirty_at is not None and now-_last_send>=props.delay:
        send(bpy.context,automatic=True)
    return .1 if props.auto_update else .5

def ensure_timer():
    if not bpy.app.timers.is_registered(tick):bpy.app.timers.register(tick,first_interval=.1)

@persistent
def changed(scene,depsgraph):
    global _dirty_at
    if _exporting or not _session or scene!=_scene:return
    watched=set()
    for obj in _watched:
        try:watched.update((obj.as_pointer(),obj.data.as_pointer()))
        except ReferenceError:continue
    for update in depsgraph.updates:
        original=update.id.original
        if isinstance(original,bpy.types.Image):
            if original not in _texture_cache:continue
            _texture_cache.pop(original)
        elif original.as_pointer() not in watched and not isinstance(original,(bpy.types.Material,bpy.types.NodeTree)):
            continue
        _dirty_at=time.monotonic()

@persistent
def loaded(_):
    global _session,_watched,_origin,_scene,_dirty_at,_last_status
    _session=False;_watched=[];_origin=None;_scene=None;_dirty_at=None;_last_status=0.0
    _texture_cache.clear()

def auto_changed(self,context):
    global _dirty_at
    if _session and context.scene==_scene:
        if self.auto_update:_dirty_at=time.monotonic()
        ensure_timer()

class AUREXALIVE_Settings(bpy.types.PropertyGroup):
    folder:StringProperty(name='Preview folder',subtype='DIR_PATH',default=str(Path.home()/'AurexaLivePreview'),update=auto_changed)
    auto_update:BoolProperty(name='Auto-update',default=True,update=auto_changed)
    textures:BoolProperty(name='Base-color images',default=True,update=auto_changed)
    delay:FloatProperty(name='Update interval',default=.25,min=.2,max=5.,subtype='TIME')
    triangle_limit:IntProperty(name='Triangle limit',default=100000,min=1,max=200000,update=auto_changed)
    status:StringProperty(default='Select mesh objects, then Send selected.')
    viewer_status:StringProperty(default='Viewer: not connected')

class AUREXALIVE_OT_send(bpy.types.Operator):
    bl_idname='aurexa_live.send';bl_label='Send selected to Aurexa';bl_description='Preview selected unrigged meshes locally; no upload or fee'
    def execute(self,context):
        ok=send(context,recapture=True);self.report({'INFO'} if ok else {'ERROR'},context.scene.aurexa_live.status);return {'FINISHED'} if ok else {'CANCELLED'}
class AUREXALIVE_OT_update(bpy.types.Operator):
    bl_idname='aurexa_live.update';bl_label='Update sent objects'
    def execute(self,context):
        ok=send(context);self.report({'INFO'} if ok else {'ERROR'},context.scene.aurexa_live.status);return {'FINISHED'} if ok else {'CANCELLED'}
class AUREXALIVE_OT_clear(bpy.types.Operator):
    bl_idname='aurexa_live.clear';bl_label='Clear preview'
    def execute(self,context):
        try:_,payload=protocol.encode([]);protocol.publish(folder_for(context.scene),payload)
        except OSError as exc:self.report({'ERROR'},str(exc));return {'CANCELLED'}
        if context.scene==_scene:loaded(None)
        context.scene.aurexa_live.status='Clear sent. A paused viewer clears when resumed.';return {'FINISHED'}
class AUREXALIVE_OT_folder(bpy.types.Operator):
    bl_idname='aurexa_live.folder';bl_label='Open preview folder'
    def execute(self,context):
        try:folder=folder_for(context.scene);folder.mkdir(parents=True,exist_ok=True);bpy.ops.wm.path_open(filepath=str(folder))
        except OSError as exc:self.report({'ERROR'},str(exc));return {'CANCELLED'}
        return {'FINISHED'}
class AUREXALIVE_PT_panel(bpy.types.Panel):
    bl_label='Aurexa Live Preview';bl_idname='AUREXALIVE_PT_panel';bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Aurexa'
    def draw(self,context):
        layout=self.layout;p=context.scene.aurexa_live
        animation.draw(layout,context)
        layout.label(text='Local only • No upload charge',icon='HIDE_OFF');layout.prop(p,'folder');layout.operator('aurexa_live.folder',icon='FILE_FOLDER')
        layout.separator();layout.operator('aurexa_live.send',icon='EXPORT');row=layout.row();row.prop(p,'auto_update',toggle=True);row.operator('aurexa_live.update',text='Update now')
        layout.prop(p,'delay');layout.prop(p,'textures');layout.prop(p,'triangle_limit');layout.operator('aurexa_live.clear',icon='X')
        box=layout.box()
        for message in (p.viewer_status,p.status):
            for paragraph in message.splitlines():
                for line in wrap(paragraph,width=42):box.label(text=line)
        box=layout.box();box.label(text='Aurexa: Me > Blender Live Preview');box.label(text='Choose preview.aurx in this folder.');box.label(text='Unrigged • Opaque base color • UVs');box.label(text='Studio lighting, not final SL materials.')
_CLASSES=(AUREXALIVE_Settings,AUREXALIVE_OT_send,AUREXALIVE_OT_update,AUREXALIVE_OT_clear,AUREXALIVE_OT_folder,AUREXALIVE_PT_panel)
def register():
    animation.register()
    for cls in _CLASSES:bpy.utils.register_class(cls)
    bpy.types.Scene.aurexa_live=PointerProperty(type=AUREXALIVE_Settings);bpy.app.handlers.depsgraph_update_post.append(changed);bpy.app.handlers.load_post.append(loaded)
def unregister():
    animation.unregister()
    loaded(None)
    if bpy.app.timers.is_registered(tick):bpy.app.timers.unregister(tick)
    for collection,callback in ((bpy.app.handlers.depsgraph_update_post,changed),(bpy.app.handlers.load_post,loaded)):
        if callback in collection:collection.remove(callback)
    if hasattr(bpy.types.Scene,'aurexa_live'):del bpy.types.Scene.aurexa_live
    for cls in reversed(_CLASSES):bpy.utils.unregister_class(cls)
