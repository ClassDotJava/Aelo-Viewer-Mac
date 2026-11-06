/** Blender local preview. SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llaurexalivepreview.h"
#include "llaurexaliveprotocol.h"
#include "llaurexapose.h"
#include "llagent.h"
#include "llbutton.h"
#include "lllineeditor.h"
#include "llspinctrl.h"
#include "lltextbox.h"
#include "llfilepicker.h"
#include "llfile.h"
#include "lldir.h"
#include "llimage.h"
#include "llviewercontrol.h"
#include "llviewertexturelist.h"
#include "llviewershadermgr.h"
#include "llvertexbuffer.h"
#include "llrender.h"
#include "llsdserialize.h"
#include "pipeline.h"
#include <ctime>
extern bool gCubeSnapshot;
namespace {
struct Face {LLPointer<LLVertexBuffer> buffer;LLPointer<LLViewerTexture> texture;LLColor4 color;};
struct Scene {std::vector<Face> faces;LLVector3d anchor;LLVector3 offset;F32 scale=1.f,yaw=0.f;};
Scene& scene(){static Scene value;return value;}
LLPointer<LLViewerTexture> readTexture(const std::string& path){
 llstat stat;
 if(LLFile::stat(path,&stat)!=0||stat.st_size<=0||stat.st_size>8*1024*1024)return nullptr;
 LLPointer<LLImageFormatted> image=LLImageFormatted::createFromExtension("png");
 if(!image||!image->load(path)||image->getWidth()<=0||image->getHeight()<=0||image->getWidth()>1024||image->getHeight()>1024)return nullptr;
 LLPointer<LLImageRaw> raw=new LLImageRaw;if(!image->decode(raw,0.f))return nullptr;
 raw->biasedScaleToPowerOfTwo(1024);return LLViewerTextureManager::getLocalTexture(raw.get(),true);
}
}
void AurexaLivePreview::render(){
 auto& s=scene();
 if(s.faces.empty()||!gAgent.getRegion()||LLPipeline::sRenderingHUDs||LLPipeline::sReflectionRender||LLPipeline::sShadowRender||gCubeSnapshot)return;
 LLVector3 origin=gAgent.getPosAgentFromGlobal(s.anchor)+s.offset;
 LLGLDepthTest depth(GL_TRUE,GL_TRUE);LLGLDisable cull(GL_CULL_FACE);LLGLDisable blend(GL_BLEND);
 gGL.flush();gObjectPreviewProgram.bind();gPipeline.enableLightsPreview();
 gGL.matrixMode(LLRender::MM_MODELVIEW);gGL.pushMatrix();
 gGL.translatef(origin.mV[0],origin.mV[1],origin.mV[2]);gGL.rotatef(s.yaw,0.f,0.f,1.f);gGL.scalef(s.scale,s.scale,s.scale);
 gGL.matrixMode(LLRender::MM_TEXTURE);gGL.pushMatrix();gGL.loadIdentity();gGL.matrixMode(LLRender::MM_MODELVIEW);
 // Opaque studio-lit preview; not SL PBR material equivalence.
 for(auto& face:s.faces){
  gGL.getTexUnit(0)->bind(face.texture.notNull()?face.texture.get():LLViewerFetchedTexture::sWhiteImagep.get());
  gGL.getTexUnit(0)->setTextureAddressMode(LLTexUnit::TAM_WRAP);
  gGL.diffuseColor4fv(face.color.mV);face.buffer->setBuffer();face.buffer->drawArrays(LLRender::TRIANGLES,0,face.buffer->getNumVerts());
 }
 LLVertexBuffer::unbind();gGL.matrixMode(LLRender::MM_TEXTURE);gGL.popMatrix();gGL.matrixMode(LLRender::MM_MODELVIEW);gGL.popMatrix();
 gObjectPreviewProgram.unbind();gPipeline.setupHWLights();
}
LLFloaterAurexaLivePreview::~LLFloaterAurexaLivePreview(){clear();}
void LLFloaterAurexaLivePreview::clear(){if(mOwnPose&&mPoseGeneration==AurexaPose::session().generation&&AurexaPose::session().target==gAgent.getID())AurexaPose::stop();mOwnPose=false;mAnimation=false;scene().faces.clear();mConnected=false;mPaused=false;mRevision.clear();mStatus="Preview cleared. Choose Connect to receive again.";acknowledge();}
void LLFloaterAurexaLivePreview::onClose(bool){clear();}
void LLFloaterAurexaLivePreview::place(){scene().anchor=gAgent.getPositionGlobal()+LLVector3d(gAgent.getAtAxis()*2.f);}
void LLFloaterAurexaLivePreview::connect(){
 const std::string path=getChild<LLLineEditor>("path")->getText();
 const auto file=gDirUtilp->getBaseFileName(path);if(file!="preview.aurx"&&file!="animation.xml"){mStatus="Choose preview.aurx for meshes or animation.xml for bones.";return;}
 if(!gAgent.getRegion()){mStatus="Log into a region before connecting.";return;}
 if(mConnected&&path!=mPath)clear();
 if(mOwnPose)clear();
 mAnimation=file=="animation.xml";
 if(mAnimation){if(AurexaPose::session().target.notNull()){mStatus="End your current Pose Studio session before live animation.";mAnimation=false;return;}if(!AurexaPose::start(gAgent.getID())){mStatus="Wait for your avatar to finish loading.";mAnimation=false;return;}mOwnPose=true;mPoseGeneration=AurexaPose::session().generation;mLastAnimation=LLFrameTimer::getTotalSeconds();}
 mPath=path;mConnected=true;mPaused=false;mRevision.clear();place();
 gSavedSettings.setString("AurexaLivePreviewFile",path);
 const std::string settings=gSavedSettings.getString("ClientSettingsFile");if(!settings.empty())gSavedSettings.saveToFile(settings,true);
 poll();
}
void LLFloaterAurexaLivePreview::acknowledge(){
 if(mPath.empty())return;
 LLSD status;status["state"]=mConnected?(mPaused?"Paused":"Connected"):"Disconnected";status["message"]=mStatus;status["revision"]=mRevision;status["time"]=static_cast<F64>(std::time(nullptr));
 llofstream out(gDirUtilp->getDirName(mPath)+gDirUtilp->getDirDelimiter()+"viewer_status.xml",std::ios::binary|std::ios::trunc);
 if(out)LLSDSerialize::toPrettyXML(status,out);
}
void LLFloaterAurexaLivePreview::poll(){
 mPoll.reset();if(!mConnected)return;
 if(!gAgent.getRegion()){clear();return;}
 if(mPaused){mLastAnimation=LLFrameTimer::getTotalSeconds();acknowledge();return;}
 if(mAnimation){
  if(!mOwnPose||mPoseGeneration!=AurexaPose::session().generation||AurexaPose::session().target!=gAgent.getID()){clear();mStatus="Pose session ended. Reconnect to resume live animation.";return;}
  const F64 now=LLFrameTimer::getTotalSeconds();llstat st;
  if(now-mLastAnimation>10.){clear();mStatus="Animation stream timed out. Normal avatar animation restored.";return;}
  if(LLFile::stat(mPath,&st)!=0||st.st_size<=0||st.st_size>131072){mStatus="Waiting for a valid animation.xml (up to 128 KB).";return;}
  llifstream input(mPath,std::ios::binary);LLSD frame;
  if(LLSDSerialize::fromXML(frame,input)<=0){mStatus="Incomplete animation frame; previous frame retained.";return;}
  const auto revision=frame["revision"].asString();if(revision==mRevision)return;
  if(revision.empty()||revision.size()>80||!AurexaPose::stream(frame)){mStatus="Invalid or incompatible SL bone animation frame.";return;}
  mRevision=revision;mLastAnimation=now;mStatus="Live bones • local avatar only • movement locked. Pause to hold; Clear to restore.";acknowledge();return;
 }
 llstat stat;
 if(LLFile::stat(mPath,&stat)!=0){mStatus="Waiting for Blender to send preview.aurx…";acknowledge();return;}
 if(stat.st_size<48||static_cast<U64>(stat.st_size)>AurexaLiveProtocol::MAX_BYTES){mStatus="Preview exceeds 32 MB or is incomplete. Previous mesh retained.";acknowledge();return;}
 llifstream in(mPath,std::ios::binary);std::string revision;
 if(!AurexaLiveProtocol::revision(in,revision)){mStatus="Invalid preview header. Previous mesh retained.";acknowledge();return;}
 if(revision==mRevision){acknowledge();return;}
 in.seekg(0);AurexaLiveProtocol::Mesh mesh;std::string error;
 if(!AurexaLiveProtocol::read(in,mesh,error)){mStatus=error+" Previous mesh retained.";acknowledge();return;}
 const std::string folder=gDirUtilp->getDirName(mPath)+gDirUtilp->getDirDelimiter();
 std::vector<LLPointer<LLViewerTexture>> textures;
 for(U32 i=0;i<mesh.textures;++i){
  auto texture=readTexture(folder+"tex_"+mesh.revision+"_"+std::to_string(i)+".png");
  if(texture.isNull()){mStatus="Waiting for valid PNG textures (up to 1024 px). Previous mesh retained.";acknowledge();return;}textures.push_back(texture);
 }
 std::vector<Face> faces;
 for(const auto& batch:mesh.batches){
  Face face;face.color=LLColor4(batch.color.data());face.color.mV[3]=1.f;
  if(batch.texture!=0xffffffffu)face.texture=textures[batch.texture];
  face.buffer=new LLVertexBuffer(LLVertexBuffer::MAP_VERTEX|LLVertexBuffer::MAP_NORMAL|LLVertexBuffer::MAP_TEXCOORD0);
  const U32 count=static_cast<U32>(batch.vertices.size());
  if(!face.buffer->allocateBuffer(count,0)){mStatus="Not enough GPU memory. Previous mesh retained.";acknowledge();return;}
  LLStrider<LLVector3> pos,norm;LLStrider<LLVector2> uv;
  face.buffer->getVertexStrider(pos);face.buffer->getNormalStrider(norm);face.buffer->getTexCoord0Strider(uv);
  for(U32 i=0;i<count;++i){pos[i]=LLVector3(batch.vertices[i].position.data());norm[i]=LLVector3(batch.vertices[i].normal.data());uv[i]=LLVector2(batch.vertices[i].uv.data());}
  face.buffer->unmapBuffer();faces.push_back(face);
 }
 scene().faces.swap(faces);mRevision=mesh.revision;
 mStatus=mesh.vertices?"Live: "+std::to_string(mesh.vertices/3)+" triangles. Local only; studio lighting.":"Blender cleared the preview. Waiting for the next send.";acknowledge();
}
bool LLFloaterAurexaLivePreview::postBuild(){
 getChild<LLButton>("choose")->setClickedCallback([this](LLUICtrl*,const LLSD&){auto& picker=LLFilePicker::instance();if(picker.getOpenFile(LLFilePicker::FFLOAD_ALL)){getChild<LLLineEditor>("path")->setText(picker.getFirstFile());connect();}});
 getChild<LLButton>("connect")->setClickedCallback([this](LLUICtrl*,const LLSD&){connect();});
 getChild<LLButton>("pause")->setClickedCallback([this](LLUICtrl*,const LLSD&){mPaused=!mPaused;acknowledge();});
 getChild<LLButton>("clear")->setClickedCallback([this](LLUICtrl*,const LLSD&){clear();});
 getChild<LLButton>("place")->setClickedCallback([this](LLUICtrl*,const LLSD&){place();});
 for(const char* id:{"x","y","z","scale","yaw"})getChild<LLSpinCtrl>(id)->setCommitCallback([this](LLUICtrl*,const LLSD&){
  auto& s=scene();s.offset=LLVector3(static_cast<F32>(getChild<LLSpinCtrl>("x")->getValue().asReal()),static_cast<F32>(getChild<LLSpinCtrl>("y")->getValue().asReal()),static_cast<F32>(getChild<LLSpinCtrl>("z")->getValue().asReal()));
  s.scale=static_cast<F32>(getChild<LLSpinCtrl>("scale")->getValue().asReal());s.yaw=static_cast<F32>(getChild<LLSpinCtrl>("yaw")->getValue().asReal());
 });return true;
}
void LLFloaterAurexaLivePreview::onOpen(const LLSD&){getChild<LLLineEditor>("path")->setText(gSavedSettings.getString("AurexaLivePreviewFile"));if(gFloaterView)gFloaterView->adjustToFitScreen(this,false);}
void LLFloaterAurexaLivePreview::draw(){if(mPoll.getElapsedTimeF32()>=(mAnimation?.08f:.5f))poll();getChild<LLTextBox>("status")->setText(mStatus);getChild<LLButton>("pause")->setToggleState(mPaused);getChild<LLButton>("pause")->setEnabled(mConnected);LLFloater::draw();}
