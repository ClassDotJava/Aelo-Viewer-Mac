// Focused pixel-helper test executable. Does not link or launch the viewer.
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include "llaelonativepixels.h"
#include "llaelonativemotion.h"

int main(int argc,char** argv)
{
    if(argc!=2)return 2;
    if(std::string(argv[1])=="--motion")
    {
        constexpr float tau=6.283185307179586f;
        for(const auto& profile:AeloNativeMotion::profiles)
        {
            float travel=0.f,lightRange=0.f,uv=0.f,seam=0.f,peak=0.f;
            for(int y=0;y<=8;++y)for(int x=0;x<=16;++x)
            {
                const float xx=float(x)/16.f,yy=float(y)/8.f;
                const auto first=AeloNativeMotion::sample(profile,0.f,xx,yy,1.25f);
                const auto last=AeloNativeMotion::sample(profile,tau,xx,yy,1.25f);
                seam=std::max(seam,std::abs(first.dx-last.dx)+std::abs(first.dy-last.dy)+std::abs(first.light-last.light));
                float minLight=2.f,maxLight=0.f;
                for(int step=0;step<=48;++step)
                {
                    const auto p=AeloNativeMotion::sample(profile,tau*float(step)/48.f,xx,yy,1.25f);
                    travel=std::max(travel,std::max(std::abs(p.dx-first.dx),std::abs(p.dy-first.dy)));
                    peak=std::max(peak,std::max(std::abs(p.dx),std::abs(p.dy)));
                    minLight=std::min(minLight,p.light);maxLight=std::max(maxLight,p.light);
                    uv=std::max(uv,std::max(std::abs(p.du-first.du),std::abs(p.dv-first.dv)));
                }
                lightRange=std::max(lightRange,maxLight-minLight);
            }
            std::cout<<profile.id<<' '<<travel<<' '<<lightRange<<' '<<uv<<' '<<seam<<' '<<peak<<'\n';
        }
        return 0;
    }
    std::ifstream manifest(argv[1]);
    std::string line;
    while(std::getline(manifest,line))
    {
        std::istringstream record(line);
        std::string id,path;int width=0,height=0,outWidth=0,outHeight=0;
        if(!(record>>std::quoted(id)>>std::quoted(path)>>width>>height>>outWidth>>outHeight))return 3;
        AeloNativePixels::Image input{width,height,{}};
        input.rgba.resize(size_t(width)*size_t(height)*4);
        std::ifstream data(path,std::ios::binary);
        if(!data.read(reinterpret_cast<char*>(input.rgba.data()),std::streamsize(input.rgba.size())))return 4;
        for(size_t pixel=0;pixel<input.rgba.size();pixel+=4)
            for(size_t c=0;c<3;++c)
                input.rgba[pixel+c]=static_cast<unsigned char>((unsigned(input.rgba[pixel+c])*input.rgba[pixel+3]+127u)/255u);
        const auto output=AeloNativePixels::resize(input,outWidth,outHeight,true);
        std::uint64_t alpha=0;
        for(size_t p=3;p<output.rgba.size();p+=4)alpha+=output.rgba[p];
        std::cout<<id<<' '<<output.width<<' '<<output.height<<' '<<output.rgba.size()<<' '<<alpha<<'\n';
    }
    return 0;
}
