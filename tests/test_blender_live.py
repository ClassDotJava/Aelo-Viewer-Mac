from pathlib import Path
import sys,tempfile,struct,time
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'blender_addon'))
import bpy,bmesh
import aurexa_live_preview as a

def read(p):
 d=p.read_bytes();assert d[:8]==b'AURXLP01';count,textures=struct.unpack_from('<II',d,40);offset=48;out=[]
 for _ in range(count):
  color=struct.unpack_from('<4f',d,offset);texture,size=struct.unpack_from('<II',d,offset+16);offset+=24
  vertices=[struct.unpack_from('<8f',d,offset+i*32) for i in range(size)];offset+=size*32;out.append((color,texture,vertices))
 assert offset==len(d);return d[8:40],textures,out
bpy.ops.wm.read_factory_settings(use_empty=True);a.register()
try:
 with tempfile.TemporaryDirectory() as tmp:
  props=bpy.context.scene.aurexa_live;props.folder=tmp;bpy.ops.mesh.primitive_cube_add(size=1);obj=bpy.context.object
  assert a.send(bpy.context,True),props.status
  f=Path(tmp)/'preview.aurx';rev,tex,bs=read(f);assert sum(len(b[2]) for b in bs)==36 and tex==0;pos=bs[0][2][0]
  obj.location.x+=1;bpy.context.view_layer.update();assert a._dirty_at is not None;assert a.send(bpy.context),props.status
  new,_,bs=read(f);assert rev!=new and abs(bs[0][2][0][0]-pos[0]-1)<1e-6
  bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=4);assert a.send(bpy.context);assert sum(len(b[2]) for b in read(f)[2])==36
  mod=obj.modifiers.new('bevel','BEVEL');mod.width=.1;mod.segments=2;obj.scale=(-2,.5,1);bpy.context.view_layer.update();assert a.send(bpy.context),props.status;assert sum(len(b[2]) for b in read(f)[2])>36
  mat=bpy.data.materials.new('Test');mat.use_nodes=True;bsdf=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bsdf.inputs['Base Color'].default_value=(.2,.4,.6,1);obj.data.materials.append(mat);bpy.context.view_layer.update();assert a.send(bpy.context);assert abs(read(f)[2][0][0][1]-.4)<1e-6
  image=bpy.data.images.new('Pixels',width=4,height=4);image.pixels[:]=[.1,.8,.2,1]*16;node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=image;mat.node_tree.links.new(node.outputs['Color'],bsdf.inputs['Base Color']);bpy.context.view_layer.update();num=len(bpy.data.images)
  assert a.send(bpy.context),props.status
  rev,tex,bs=read(f);assert tex==1 and bs[0][1]==0;png=Path(tmp)/('tex_'+rev.decode()+'_0.png');assert png.read_bytes()[:8]==b'\x89PNG\r\n\x1a\n';assert len(bpy.data.images)==num
  sample=bpy.data.images.load(str(png));assert abs(sample.pixels[1]-.8)<.02;bpy.data.images.remove(sample)
  # A fresh dirty event during continuous edits must not postpone the next update.
  obj.location.y+=.1;bpy.context.view_layer.update();a._last_send=0.;assert a._dirty_at is not None
  save_texture=a.save_texture
  def unexpected_encode(*args):raise AssertionError('Transform update re-encoded an unchanged texture')
  a.save_texture=unexpected_encode
  try:
   a.tick();updated,_,_=read(f);assert updated!=rev,props.status
   cached=Path(tmp)/('tex_'+updated.decode()+'_0.png');assert cached.read_bytes()==png.read_bytes()
  finally:a.save_texture=save_texture
  image.pixels[:]=[.1,.3,.2,1]*16;image.update();image.update_tag();bpy.context.view_layer.update()
  assert a._dirty_at is not None;a._last_send=0.;a.tick();updated,_,_=read(f)
  sample=bpy.data.images.load(str(Path(tmp)/('tex_'+updated.decode()+'_0.png')))
  assert abs(sample.pixels[1]-.3)<.02;bpy.data.images.remove(sample)
  publish=a.protocol.publish
  def busy(*args):raise PermissionError('Preview file temporarily busy')
  a.protocol.publish=busy
  try:
   obj.location.z+=.1;bpy.context.view_layer.update();a._last_send=0.;a.tick()
   assert a._dirty_at is not None and read(f)[0]==updated
  finally:a.protocol.publish=publish
  a._last_send=0.;a.tick();assert a._dirty_at is None and read(f)[0]!=updated
  previous=f.read_bytes();arm=obj.modifiers.new('Armature','ARMATURE');assert not a.send(bpy.context);assert f.read_bytes()==previous;obj.modifiers.remove(arm);props.triangle_limit=1;assert not a.send(bpy.context);assert f.read_bytes()==previous
  props.triangle_limit=100000;props.auto_update=True;obj.location.y+=.25;bpy.context.view_layer.update();a._dirty_at=time.monotonic()-10;a._last_send=0;a.tick();assert f.read_bytes()!=previous
  bpy.ops.mesh.primitive_cube_add(size=1);obj=bpy.context.object
  assert a.send(bpy.context,True),props.status
  bpy.ops.object.mode_set(mode='EDIT')
  mesh=bmesh.from_edit_mesh(obj.data)
  for vertex in mesh.verts:vertex.co.x+=2.
  bmesh.update_edit_mesh(obj.data,loop_triangles=True,destructive=False);bpy.context.view_layer.update()
  assert a._dirty_at is not None;a._last_send=0.;a.tick()
  assert min(v[0] for batch in read(f)[2] for v in batch[2])>1.,props.status
  bpy.ops.object.mode_set(mode='OBJECT')
  bpy.ops.aurexa_live.clear();assert read(f)[2]==[] and not a._session
finally:
 a.unregister();assert a.changed not in bpy.app.handlers.depsgraph_update_post;assert not bpy.app.timers.is_registered(a.tick);assert not hasattr(bpy.types.Scene,'aurexa_live')
print('PASS Blender',bpy.app.version_string,': lifecycle, object/edit mode updates, modifiers, normals/UVs, texture reuse and refresh, stable selection, transient file-lock recovery, and clear.')
