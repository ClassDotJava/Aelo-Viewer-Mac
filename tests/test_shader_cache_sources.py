"""Compile actual fingerprint helper with a recording hash and file I/O."""
from pathlib import Path
import tempfile,subprocess,sys
root=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)
 (p/'llfile.h').write_text('#pragma once\n#include <fstream>\nusing llifstream=std::ifstream;\n')
 (p/'test.cpp').write_text(r'''
#include "llaurexashadercache.h"
#include <filesystem>
#include <sstream>
#include <cassert>
struct RecordingHash {
 std::string data;
 void update(const std::string& s){data += s;}
 void update(std::istream& s){std::ostringstream out;out<<s.rdbuf();data+=out.str();}
};
int main(int argc,char** argv){
 assert(argc==2);std::string prefix=argv[1];
 const char* files[]={"1/deferred/aurexaGemF.glsl","3/deferred/softenLightF.glsl","3/deferred/materialF.glsl",
  "1/deferred/shadowUtil.glsl","1/deferred/aoUtil.glsl","1/deferred/blurLightF.glsl","1/deferred/deferredUtil.glsl",
  "3/deferred/pointLightF.glsl","3/deferred/multiPointLightF.glsl","3/deferred/spotLightF.glsl",
  "1/deferred/postDeferredVisualizeBuffers.glsl","1/deferred/postDeferredTonemap.glsl"};
 for(auto f:files){std::filesystem::create_directories(std::filesystem::path(prefix+f).parent_path());std::ofstream(prefix+f)<<"shader v1";}
 RecordingHash a,b;a.update("same viewer version");b.update("same viewer version");
 assert(AurexaShaderCache::appendFacetSources(a,prefix));
 assert(AurexaShaderCache::appendFacetSources(b,prefix));assert(a.data==b.data);
 for(auto f:files){
  std::ofstream(prefix+f)<<"shader v2";RecordingHash changed;changed.update("same viewer version");
  assert(AurexaShaderCache::appendFacetSources(changed,prefix));assert(changed.data!=a.data);
  std::ofstream(prefix+f)<<"shader v1";
 }
 std::filesystem::remove(prefix+files[1]);RecordingHash missing;
 assert(!AurexaShaderCache::appendFacetSources(missing,prefix));
}
''')
 subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(p),'-I'+str(root/'indra/newview'),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test'),str(p/'shaders/class')],check=True)
manager=(root/'indra/newview/llviewershadermgr.cpp').read_text()
assert manager.index('AurexaShaderCache::appendFacetSources')<manager.index('current_cache_version = hash_obj.digest()')
assert 'shader_cache_enabled && aurexa_sources_readable' in manager
workspace=(root/'indra/newview/llaurexaworkspace.cpp').read_text()
assert 'gDeferredSoftenProgram.getUniformLocation(facetUniform)' in workspace
print('Cache source fingerprint: stable same source, each edited shader changes key at unchanged viewer version, missing source disables cache; helper compiles with warnings as errors.')
