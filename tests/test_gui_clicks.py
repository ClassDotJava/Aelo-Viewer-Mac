"""Exercise the production shared UI router with callback/settings boundaries stubbed."""
from pathlib import Path
import subprocess,sys,tempfile
repo=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'source'
s=(repo/'indra/llui/llui.cpp').read_text()
body=s[s.index('namespace AurexaSound\n{'):s.index('LLUI::LLUI(')]
pre=r'''
#include <string>
#include <map>
#include <vector>
#include <cassert>
#include <iostream>
#include "llaurexasound.h"
struct Settings { std::map<std::string,std::string> s;bool soft=true;
 std::string getString(const char*n){return s[n];}bool getBOOL(const char*){return soft;}} settings;
struct LLUUID {std::string s;bool notNull(){return !s.empty() && s!="silent";}};
std::vector<std::string> played,deferred;
void play(const LLUUID&id){played.push_back(id.s);}void defer(const LLUUID&id){deferred.push_back(id.s);}
struct LLUI {std::map<std::string,Settings*>mSettingGroups{{"config",&settings}};
 void(*mAudioCallback)(const LLUUID&)=play;void(*mDeferredAudioCallback)(const LLUUID&)=defer;
 static LLUI*getInstance(){static LLUI instance;return &instance;}};
LLUUID find_ui_sound(const char*n){auto it=settings.s.find(n);return {it==settings.s.end()?n:it->second};}
void make_ui_sound(const char*);void make_ui_sound_deferred(const char*);
'''
post=r'''
int main(){
 using AurexaSound::ClickScope;
 // A field/list/scrollbar that consumes a press but never requests a sound.
 {ClickScope c(0,true);c.handledUI();}
 assert(played==std::vector<std::string>{"AurexaSoundSoftClick"});
 {ClickScope c(0,false);c.handledUI();make_ui_sound("UISndClickRelease");}
 assert(played.size()==1);
 // Slider/button down plus release plus commit cannot stack three clicks.
 {ClickScope c(0,true);make_ui_sound("UISndClick");make_ui_sound("AurexaSoundSoftClick");c.handledUI();}
 {ClickScope c(0,false);make_ui_sound("UISndClickRelease");make_ui_sound("UISndClick");c.handledUI();}
 assert(played.size()==2);
 // Menus activating on release and standalone keyboard activation use custom sound.
 settings.s["AurexaSoundButtons"]="my-pop";
 {ClickScope c(0,true);c.handledUI();}
 {ClickScope c(0,false);make_ui_sound("UISndClickRelease");}
 assert(played.back()=="my-pop" && played.size()==3);
 make_ui_sound("UISndClickRelease");assert(played.size()==4 && played.back()=="my-pop");
 // A specific button choice wins, including deliberate silence.
 settings.s["AurexaSoundAO"]="ao-pop";
 {ClickScope c(0,true);make_ui_sound("AurexaSoundAO");c.handledUI();}
 assert(played.size()==5 && played.back()=="ao-pop");
 settings.s["AurexaSoundAO"]="silent";
 {ClickScope c(0,true);make_ui_sound("AurexaSoundAO");c.handledUI();}
 assert(played.size()==5);
 settings.s["AurexaSoundButtons"]="silent";
 {ClickScope c(0,true);c.handledUI();}
 {ClickScope c(0,false);make_ui_sound("UISndClickRelease");}
 assert(played.size()==5);
 // Hover/world clicks do not get fallback; left and right gestures are independent.
 settings.s["AurexaSoundButtons"]="my-pop";
 {ClickScope c(0,true);}
 assert(played.size()==5);
 {ClickScope c(1,true);c.handledUI();}
 {ClickScope c(0,false);}
 assert(played.size()==6);
 // A deferred request has the same routing and gesture deduplication.
 {ClickScope c(0,true);make_ui_sound_deferred("UISndClick");c.handledUI();}
 assert(played.size()==6 && deferred==std::vector<std::string>{"my-pop"});
 // Old window effects do not play on top, but alerts, previews, and messages do.
 make_ui_sound("UISndWindowOpen");make_ui_sound("UISndWindowClose");assert(played.size()==6);
 make_ui_sound("UISndNewIncomingIMSession");make_ui_sound("UISndInvalidOp");make_ui_sound("AurexaSoundPreview");
 assert(played.size()==9 && played[6]=="UISndNewIncomingIMSession" && played[7]=="UISndInvalidOp" && played[8]=="AurexaSoundPreview");
 // Classic mode restores the original sounds and silent widgets remain silent.
 settings.s["AurexaSoundButtons"]="";settings.soft=false;
 {ClickScope c(0,true);make_ui_sound("UISndClick");c.handledUI();}
 {ClickScope c(0,false);make_ui_sound("UISndClickRelease");}
 assert(played.size()==11 && played[9]=="UISndClick" && played[10]=="UISndClickRelease");
 {ClickScope c(0,true);c.handledUI();}assert(played.size()==11);
 make_ui_sound("UISndWindowOpen");assert(played.size()==12);
 // A callback can be absent during init/teardown; no invalid call.
 LLUI::getInstance()->mAudioCallback=nullptr;make_ui_sound("UISndInvalidOp");
 LLUI::getInstance()->mDeferredAudioCallback=nullptr;make_ui_sound_deferred("UISndInvalidOp");
 std::cout<<"PASS shared GUI click routing, silent controls, gesture deduplication, keyboard, overrides, deferred playback, classic mode and unrelated alerts.\n";
}
'''
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'test.cpp').write_text(pre+body+post)
 subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(repo/'indra/llui'),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
