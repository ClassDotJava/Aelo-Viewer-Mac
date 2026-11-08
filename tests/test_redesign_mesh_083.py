"""Creator upload UI, original stage code and native Windows file-drop fixture."""
from pathlib import Path
import os,unittest,xml.etree.ElementTree as E
from test_roleplay_stickers_083 import policy
from test_camera_mesh_083 import authored_collisions
R=Path(__file__).resolve().parents[1];N=R/'source/indra/newview'
class MeshStudio(unittest.TestCase):
 def test_stage_and_native_upload_consent(self):
  text=(N/'llaelobulkmeshqueue.cpp').read_text();a=text.index('F32 AeloBulkMeshQueue::stage(');code=text[a:]
  policy('#include "llaelobulkmeshpolicy.h"\n#include <cassert>\n#include <initializer_list>\nusing F32=float;namespace AeloBulkMeshQueue{F32 stage(AeloBulkMeshPolicy::State);}\n'+code+r'''
int main(){using namespace AeloBulkMeshPolicy;for(auto s:{State::Pending,State::Preparing,State::Ready,State::Uploading,State::Done,State::Failed,State::Uncertain,State::Cancelled})assert(AeloBulkMeshQueue::stage(s)>=0&&AeloBulkMeshQueue::stage(s)<=1);assert(AeloBulkMeshQueue::stage(State::Done)==1);assert(!canSend(State::Ready,true,true,true,false,false));assert(!canSend(State::Uncertain,true,true,true,true,false));}
''')
 def test_creator_tab_queue_and_results_have_no_control_collisions(self):
  root=E.parse(N/'skins/default/xui/en/floater_aurexa_creator.xml').getroot()
  self.assertIsNotNone(root.find('.//panel[@name="creator_mesh_tab"]'))
  queue=N/'skins/default/xui/en/panel_aelo_creator_mesh.xml'
  self.assertEqual(authored_collisions(queue),[])
  r=E.parse(queue).getroot()
  for name in ['cards_host','batch_progress','summary','buy_linden','name_pattern','results','retry_failed','export_report']:
   self.assertIsNotNone(r.find('.//*[@name="'+name+'"]'),name)
 @unittest.skipUnless(os.name=='nt','Native Windows shell fixture')
 def test_explorer_multiple_unicode_paths_are_preserved(self):
  text=(R/'source/indra/llwindow/lldragdropwin32.cpp').read_text();a=text.index('            FORMATETC fileFormat');code=text[a:text.index('            FORMATETC fmtetc',a)]
  policy(r'''
#define NOMINMAX
#include <windows.h>
#include <shellapi.h>
#include <shlobj.h>
#include <oleidl.h>
#include <string>
#include <algorithm>
#include <cassert>
#pragma comment(lib,"ole32.lib")
#pragma comment(lib,"shell32.lib")
#pragma comment(lib,"user32.lib")
template<class T>T llmin(T a,T b){return std::min(a,b);}
struct LLWindowCallbacks{enum DragNDropResult{DND_COPY};enum{DNDA_START_TRACKING};};
struct LLCoordWindow{LLCoordWindow(int,int){}int convert(){return 0;}};
struct Keyboard{int currentMask(bool){return 0;}}keyboard;Keyboard* gKeyboard=&keyboard;
struct LLWindowWin32{LLWindowCallbacks::DragNDropResult completeDragNDropRequest(int,int,int,const std::string&){return LLWindowCallbacks::DND_COPY;}};
struct Data{
 HRESULT GetData(FORMATETC*,STGMEDIUM* out){const wchar_t paths[]=L"C:\\meshes\\猫.dae\0C:\\meshes\\Folder\0\0";const SIZE_T bytes=sizeof(DROPFILES)+sizeof(paths);out->tymed=TYMED_HGLOBAL;out->hGlobal=GlobalAlloc(GHND,bytes);out->pUnkForRelease=nullptr;void* memory=GlobalLock(out->hGlobal);auto* drop=static_cast<DROPFILES*>(memory);drop->pFiles=sizeof(DROPFILES);drop->fWide=TRUE;memcpy(static_cast<char*>(memory)+sizeof(DROPFILES),paths,sizeof(paths));GlobalUnlock(out->hGlobal);return S_OK;}
};
struct Target{std::string mDropUrl;bool mAllowDrop=false,mIsSlurl=false;HWND mAppWindowHandle=nullptr;HRESULT enter(Data* pDataObject,POINTL pt,DWORD* pdwEffect){
'''+code+r'''
return E_FAIL;}};
int main(){Data data;Target target;DWORD effect=0;assert(target.enter(&data,POINTL{0,0},&effect)==S_OK);assert(target.mAllowDrop);assert(target.mDropUrl==u8"aelo-files-v1\nC:\\meshes\\猫.dae\nC:\\meshes\\Folder\n");}
''')
if __name__=='__main__':unittest.main()
