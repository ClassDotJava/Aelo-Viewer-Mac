"""Power-of-two review upload; retains original PNG pixels. No viewer build."""
from pathlib import Path
import unittest
from test_roleplay_stickers_083 import policy

ROOT=Path(__file__).resolve().parents[1]
NV=ROOT/'source/indra/newview'


class PhotoPreviewUpload(unittest.TestCase):
    def test_preview_geometry_accepts_portrait_landscape_and_arbitrary_exports(self):
        policy(r'''
#include "llaelophotopolicy.h"
#include <cassert>
bool pot(int n){return n>0&&(n&(n-1))==0;}
int main(){using namespace AeloPhotoPolicy;
 for(int w=1;w<=4096;w+=37)for(int h=1;h<=4096;h+=41){
  const auto p=previewLayout(w,h);
  assert(p.width>0&&p.height>0&&p.width<=2048&&p.height<=2048);
  assert(pot(p.texture_width)&&pot(p.texture_height));
  assert(p.width<=p.texture_width&&p.height<=p.texture_height);
  assert(p.texture_width<=2048&&p.texture_height<=2048);
  assert(std::abs(p.aspect-double(w)/h)<1.e-9);
  assert(std::abs(double(p.width)/p.height-p.aspect)<p.aspect/p.height+1./p.height);
  const auto fit=frame(1000,800,p.aspect);
  assert(fit.left>=0&&fit.bottom>=0&&fit.left+fit.width<=1000&&fit.bottom+fit.height<=800);
 }
 auto p=previewLayout(2048,2560);assert(p.width==1638&&p.height==2048&&p.texture_width==2048&&p.texture_height==2048&&p.aspect==.8);
 p=previewLayout(2560,2048);assert(p.width==2048&&p.height==1638&&p.aspect==1.25);
 assert(!previewLayout(0,100).width&&!previewLayout(-1,100).width&&!previewLayout(5000,5000).width);
}
''')

    def test_actual_upload_helper_pads_separate_pixels_and_rejects_failed_gl_upload(self):
        text=(NV/'llaelophotostudio.cpp').read_text(encoding='utf-8')
        start=text.index('LLPointer<LLViewerTexture> photoPreviewTexture(')
        helper=text[start:text.index('LLSD scenes()',start)]
        policy(r'''
#include "llaelophotopolicy.h"
#include <cassert>
#include <vector>
#include <memory>
using U8=unsigned char;using U16=unsigned short;using S8=signed char;using F32=float;using F64=double;
struct LLRectf {float left,top,right,bottom;LLRectf(float l,float t,float r,float b):left(l),top(t),right(r),bottom(b){}};
template<class T>struct LLPointer {
 std::shared_ptr<T> value;LLPointer(T* p=nullptr):value(p){}T* operator->()const{return value.get();}T* get()const{return value.get();}
 bool isNull()const{return !value;}bool notNull()const{return bool(value);}
};
struct LLImageRaw {
 int w,h;S8 components;bool invalid=false;std::vector<U8> pixels;
 LLImageRaw(U16 width,U16 height,S8 channels):w(width),h(height),components(channels),pixels(size_t(w)*h*size_t(channels)){}
 bool isBufferInvalid()const{return invalid;}int getWidth()const{return w;}int getHeight()const{return h;}S8 getComponents()const{return components;}
 void copyScaled(const LLImageRaw* src){for(int y=0;y<h;++y)for(int x=0;x<w;++x)for(int c=0;c<components;++c)pixels[(size_t(y)*w+x)*components+c]=src->pixels[(size_t(y*src->h/h)*src->w+x*src->w/w)*components+c];}
 bool scale(int width,int height,bool resample){assert(!resample&&width>=w&&height>=h);std::vector<U8> pad(size_t(width)*height*size_t(components));for(int y=0;y<h;++y)std::copy_n(pixels.data()+size_t(y)*w*size_t(components),size_t(w)*components,pad.data()+size_t(y)*width*size_t(components));pixels.swap(pad);w=width;h=height;return true;}
};
struct LLTexUnit{enum{TAM_CLAMP,TFO_BILINEAR};};bool uploadSucceeds=true;
struct LLViewerTexture {
 LLImageRaw pixels;explicit LLViewerTexture(const LLImageRaw* p):pixels(*p){}
 bool hasGLTexture()const{return uploadSucceeds;}void setAddressMode(int){}void setFilteringOption(int){}
};
namespace LLViewerTextureManager {
LLPointer<LLViewerTexture> getLocalTexture(const LLImageRaw* raw,bool mip){assert(!mip);assert((raw->w&(raw->w-1))==0&&(raw->h&(raw->h-1))==0);return new LLViewerTexture(raw);}
}
'''+helper+r'''
int main(){for(S8 components:{S8(3),S8(4)}){
 LLImageRaw original(3,5,components);for(size_t i=0;i<original.pixels.size();++i)original.pixels[i]=U8(i*7);
 const auto before=original.pixels;LLRectf uv(0,1,1,0);double aspect=1.;
 auto preview=photoPreviewTexture(&original,uv,aspect);assert(preview.notNull());
 assert(original.w==3&&original.h==5&&original.pixels==before&&aspect==.6);
 assert(preview->pixels.w==4&&preview->pixels.h==8&&uv.right==.75f&&uv.top==.625f);
 for(int y=0;y<8;++y)for(int x=0;x<4;++x)for(int c=0;c<components;++c){
  const U8 expected=x<3&&y<5?before[(size_t(y)*3+x)*components+c]:0;
  assert(preview->pixels.pixels[(size_t(y)*4+x)*components+c]==expected);
 }
 uploadSucceeds=false;assert(photoPreviewTexture(&original,uv,aspect).isNull());uploadSucceeds=true;
 original.invalid=true;assert(photoPreviewTexture(&original,uv,aspect).isNull());
 assert(photoPreviewTexture(nullptr,uv,aspect).isNull());
 }
 LLImageRaw portrait(2048,2560,4);const auto before=portrait.pixels;
 LLRectf uv(0,1,1,0);double aspect=1.;auto preview=photoPreviewTexture(&portrait,uv,aspect);
 assert(preview.notNull()&&preview->pixels.w==2048&&preview->pixels.h==2048&&aspect==.8);
 assert(uv.right==1638.f/2048.f&&uv.top==1.f&&portrait.pixels==before);
}
''')

    def test_both_review_surfaces_use_original_aspect_and_cropped_uvs(self):
        host=(NV/'llaelophotostudio.cpp').read_text(encoding='utf-8')
        phone=(NV/'rpphotostudio/rpphotostudio.cpp').read_text(encoding='utf-8')
        for source in (host,phone):
            self.assertIn('aspect?aspect():',source)
            self.assertIn('region?region():LLRectf(',source)
            self.assertIn('return mPreviewAspect' if source==host else 'return mHost.mPreviewAspect',source)
            self.assertIn('return mPreviewUV' if source==host else 'return mHost.mPreviewUV',source)
        self.assertNotIn('getLocalTexture(mPhoto.get()',host)
        self.assertIn('!texture->hasGLTexture()',host)
        self.assertIn('Save PNG still saves the original image.',host)
        self.assertIn('png->encode(raw,0.f)',host)
        self.assertIn('const auto raw=mPhoto;',host)


if __name__=='__main__':unittest.main()
