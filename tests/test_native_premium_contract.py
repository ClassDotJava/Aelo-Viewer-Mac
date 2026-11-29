"""Resource and delivery contracts; never compiles or launches the viewer."""
from pathlib import Path
import hashlib
import json
import re
import struct
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
NV = ROOT/'source/indra/newview'
UI = ROOT/'source/indra/llui'
PROJECT = ROOT/'design/native-premium-2026'
ROSTER = json.loads((PROJECT/'roster.json').read_bytes())['themes']

class NativePremiumContracts(unittest.TestCase):
    def test_all_artwork_is_bundled_rgba_and_bounded(self):
        for theme in ROSTER:
            with self.subTest(theme=theme['id']):
                data = (NV/f'skins/default/textures/aurexa/native-premium-v1/{theme["id"]}.png').read_bytes()
                self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
                width, height, depth, color = struct.unpack('>IIBB', data[16:26])
                self.assertEqual(width, height)
                self.assertEqual((depth,color), (8,6))
                self.assertLessEqual(width,2048)
                self.assertLess(len(data), 8*1024*1024)

    def test_purchased_ids_are_retained_and_catalogs_agree(self):
        header = (UI/'llaelonativepremium.h').read_text()
        catalog = dict(re.findall(r'Theme\{"([a-z_]+)","[^"]+","([a-z_]+)"\}',header))
        self.assertEqual(set(catalog),{t['id'] for t in ROSTER})
        self.assertEqual(len(set(catalog.values())),23)
        migrated = {'arcade_cabinet','paper_district','sample_room','night_service','kitty_hotline',
                    'chromaforge','lumen_grove','sunstone_relay'}
        for id,product in catalog.items():
            self.assertEqual(product,'hudpack_'+id if id in migrated else id+'_theme')
        appearance = (UI/'llaeloappearance.h').read_text()
        collection = appearance.split('inline constexpr std::array collectionThemes{')[1].split('\n};')[0]
        self.assertEqual(set(re.findall(r'Theme\{"([a-z_]+)"',collection)),set(catalog))

    def test_manifests_resolve_all_posters(self):
        themes = json.loads((NV/'app_settings/aurexa_theme_manifests.json').read_bytes())['themes']
        textures = {n.get('name'):n.get('file_name') for n in ET.parse(NV/'skins/default/textures/textures.xml').getroot()}
        for theme in ROSTER:
            with self.subTest(theme=theme['id']):
                entry=themes[theme['id']]
                self.assertTrue(entry['premium'])
                path=textures[entry['login']['poster']]
                self.assertTrue((NV/'skins/default/textures'/path).is_file(),path)
                for token in ('surface','text','frame','accent','muted'):
                    self.assertEqual(len(entry['palette'][token]),4)

    def test_settings_have_unique_registered_keys(self):
        for file,required in [('settings.xml',{'AeloArchivedHudPack'}),
                              ('settings_per_account.xml',{'AeloNativeThemeSelection','AeloNativeThemeMigrated'})]:
            keys=[n.text for n in ET.parse(NV/'app_settings'/file).getroot().find('map').findall('key')]
            self.assertEqual(len(keys),len(set(keys)))
            self.assertTrue(required<=set(keys))

    def test_generated_masters_have_complete_provenance(self):
        records=json.loads((PROJECT/'artwork-provenance.json').read_bytes())
        self.assertEqual({r['id'] for r in records},{t['id'] for t in ROSTER})
        for record in records:
            self.assertEqual(record['tool'],'built-in image_gen')
            source=Path(record['source'])
            bundled=NV/f'skins/default/textures/aurexa/native-premium-v1/{record["id"]}.png'
            self.assertEqual(hashlib.sha256(bundled.read_bytes()).hexdigest(),record['sha256'])
            if source.is_file():
                self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),record['sha256'])
            self.assertTrue(record['source'])
            self.assertTrue(record['prompt'])

    def test_cursor_resources_cover_all_native_themes(self):
        header=(ROOT/'source/indra/llwindow/llaelocursors.h').read_text()
        registry=(NV/'res/aelo_theme_cursors.rc').read_text()
        for theme in ROSTER:
            id=theme['id']
            self.assertIn('"'+id+'"',header)
            for role in ('pointer','hand','grab','grabbing','text','sizewe','sizens','sizenwse','sizenesw'):
                self.assertIn('AELO_THEME_'+id.upper()+'_'+role.upper(),registry)
                self.assertTrue((NV/f'res/aelo_theme_{id}_{role}.cur').is_file())
                for size in (32,64,128):
                    self.assertTrue((NV/f'cursors_mac/aelo_{id}_{role}_{size}.png').is_file())

    def test_vault_entry_points_are_guarded(self):
        self.assertIn('onlinePacksEnabled() { return false; }',(NV/'llaelohudpack.h').read_text())
        code=(NV/'llaelohudpack.cpp').read_text()
        for signature in ('void scan()', 'void updateShop()', 'void refreshShop()',
                          'void download(const std::string& id)', 'void requestShopArtwork(const std::string& id, bool forPreview)'):
            start=code.index(signature+'\n{')
            self.assertIn('if (!onlinePacksEnabled()) return;',code[start:start+160])
        shop=(NV/'llaurexashop.cpp').read_text(encoding='utf-8')
        self.assertIn('native&&ownsTheme(native->id)',shop)
        self.assertIn('AeloNativePremium::migrated(local)&&ownsTheme(local)',shop)

    def test_loads_are_async_and_native_margins_preserve_centers(self):
        code=(NV/'llaelonativepremium.cpp').read_text()
        self.assertIn('postTo(worker',code)
        self.assertIn('expandToPowerOfTwo(512,false)',code)
        self.assertIn('for(S32 index=0;index<16;++index)',code)
        self.assertIn('source[src+3]>2?U32(source[src+3]):0u',code)
        self.assertIn('uploadsPerFrame=4',code)
        self.assertIn('LLFrameTimer::getFrameCount()',code)
        self.assertIn('current!=generation',code)
        self.assertNotIn('http',code.lower())
        drawing=(UI/'llaelonativepremium.h').read_text()
        self.assertIn('if(row==1&&column==1)continue',drawing)
        self.assertIn('LLRender::BF_ONE,LLRender::BF_ONE_MINUS_SOURCE_ALPHA',drawing)
        self.assertIn('std::array<Tile,16>',drawing)
        self.assertNotIn('constexpr F32 margin=.072f',drawing)
        self.assertIn('enum class Motion',drawing)
        self.assertIn('MotionScope motion(id,box,now,ready&&artwork.motion,animate',drawing)
        self.assertIn('AurexaReducedMotion',code)
        self.assertIn('llaelonativepremium.cpp',(NV/'CMakeLists.txt').read_text())

    def test_busy_cursor_and_live_theme_use_the_same_selection(self):
        cursor=(ROOT/'source/indra/llwindow/llaelocursors.h').read_text(encoding='utf-8')
        fallback=cursor.index('if (selected == Style::Viewer) return designCount;')
        busy=cursor.index('if(cursor==UI_CURSOR_WORKING)cursor=UI_CURSOR_ARROW;')
        self.assertLess(fallback,busy)
        palette=(NV/'llaurexathemepalette.cpp').read_text(encoding='utf-8')
        tick=palette.split('void AurexaThemePalette::updateEnvironment()',1)[1].split('void AurexaThemePalette::refresh()',1)[0]
        self.assertIn('AeloCursors::style=AeloCursors::select',tick)
        self.assertLess(tick.index('AeloCursors::style='),tick.index('if (nextEnvironmentCheck > now) return;'))

    def test_control_art_uses_dedicated_ui_sizes_without_idle_frame_stacking(self):
        loader=(NV/'llaelonativepremium.cpp').read_text(encoding='utf-8')
        self.assertIn('AeloNativePixels::resize(original,pixels,pixels,true)',loader)
        self.assertIn('const bool mipmap=part<16&&index>=4;',loader)
        self.assertIn('LLTexUnit::TFO_BILINEAR',loader)
        drawing=(UI/'llaelonativepremium.h').read_text(encoding='utf-8')
        self.assertIn('buttonSizes{24,32,40,48,56,64,80,96,112,128,160,192,256}',drawing)
        self.assertIn('bindCell(index,sourcePixels)',drawing)
        self.assertNotIn('artBox.stretch(3)',drawing)
        self.assertNotIn('border(1,artBox,cap,alpha*(.06f+.08f*pulse))',drawing)
        pixels=(NV/'llaelonativepixels.h').read_text(encoding='utf-8')
        self.assertIn('std::sin(pi*x)*std::sin(pi*x/3.)',pixels)
        self.assertIn('if(original[p+3]<160)continue',pixels)

    def test_generated_pointer_pixels_reach_both_native_platforms(self):
        loader=(NV/'llaelonativepremium.cpp').read_text(encoding='utf-8')
        self.assertIn('result.cursor=AeloNativePixels::cursors(cursor,id)',loader)
        self.assertIn('AeloCursors::publishGenerated(std::move(pending->decoded.cursor))',loader)
        cursors=(ROOT/'source/indra/llwindow/llaelocursors.h').read_text(encoding='utf-8')
        self.assertIn('selected!=select(0,generatedArtwork.theme)',cursors)
        for name in ('llwindowwin32.cpp','llwindowmacosx.cpp'):
            platform=(ROOT/'source/indra/llwindow'/name).read_text(encoding='utf-8')
            self.assertIn('AeloCursors::generatedFor(mNextCursor,lastStyle,size)',platform)
            self.assertIn('createAeloPixelCursor',platform)
            self.assertIn('AeloCursors::generatedRevision',platform)

    def test_cursor_tip_metadata_covers_the_actual_generated_art(self):
        helper=(NV/'llaelonativecursorpixels.h').read_text(encoding='utf-8')
        tips={id:(float(x),float(y)) for id,x,y in re.findall(r'Tip\{"([a-z_]+)",([.0-9]+),([.0-9]+)\}',helper)}
        self.assertEqual(set(tips),{theme['id'] for theme in ROSTER})
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('Pillow required for read-only cursor pixel inspection')
        for id,(tx,ty) in tips.items():
            with self.subTest(theme=id):
                self.assertTrue(0<=tx<=1 and 0<=ty<=1)
                image=Image.open(NV/f'skins/default/textures/aurexa/native-premium-v1/{id}.png')
                left=image.width*3//4;top=image.height-image.height//4
                width=image.width-left;height=image.height-top
                distance=min(((x-tx*width)**2+(y-ty*height)**2)**.5
                    for y in range(height) for x in range(width)
                    if image.getpixel((left+x,top+y))[3]>=(222 if id=='paper_district' else 96))
                self.assertLess(distance,max(width,height)*.06)

    def test_compass_has_fitted_theme_parts_and_a_separate_text_area(self):
        drawing=(UI/'llaelonativepremium.h').read_text(encoding='utf-8')
        profiles=re.findall(r'CompassSpec\{"([a-z_]+)",([.0-9f,]+)\}',drawing)
        self.assertEqual({id for id,_ in profiles},{t['id'] for t in ROSTER})
        for id,values in profiles:
            wings,wing_height,trim,crest,radius=map(float,values.replace('f','').split(','))
            with self.subTest(theme=id):
                self.assertTrue(.15<=wings<=.25 and 0<wing_height<1 and 0<trim<.15 and 0<crest<.3)
                for scale in (1,2):
                    for width,height in ((350,88),(400,120),(240,88),(400,32)):
                        w,h=width*scale,height*scale
                        unit=h/(32 if w>=h*7 else 88)
                        pad=max(2,round(6*unit));wing=min(round(w*wings),round(h*1.2))
                        self.assertGreater(w-2*(wing+pad),30*scale)
                        self.assertLess(2*round(h*trim)+2*pad,h)
        compass=drawing.split('else if(role==Surface::Compass)',1)[1].split('\n    else\n',1)[0]
        self.assertIn('picture(artwork.originals[0],layout.body',compass)
        self.assertIn('compassWarp=AeloNativeOriginals::find(id)',compass)
        self.assertIn('border(0,',compass)
        self.assertIn('motif(8,layout.leftWing',compass)
        self.assertIn('motif(10,layout.crest',compass)
        loader=(NV/'llaelonativepremium.cpp').read_text(encoding='utf-8')
        self.assertIn('AeloNativePixels::cleanOrnament(original)',loader)
        topbar=(NV/'llrptopbar.cpp').read_text(encoding='utf-8')
        self.assertIn('const bool nativeCompass=!pack&&nativeTheme;',topbar)
        self.assertIn('compassText.mTop-cp(authoredCompass?42:47)',topbar)

    def test_dock_backing_comes_from_the_artwork_outline(self):
        loader=(NV/'llaelonativepremium.cpp').read_text(encoding='utf-8')
        drawing=(UI/'llaelonativepremium.h').read_text(encoding='utf-8')
        self.assertIn('AeloNativePixels::outline(original)',loader)
        self.assertIn('controlBacking(state,well,surface%artworkAlpha,time)',drawing)
        self.assertIn('const auto& material=artwork.originals[1]',drawing)
        self.assertIn('widePicture(artwork.originals[2]',drawing)
        self.assertIn('frameCaps(box,corner)',drawing)
        self.assertIn('if(!dock)',drawing)
        pixels=(NV/'llaelonativepixels.h').read_text(encoding='utf-8')
        self.assertIn('if(queue.size()>largest.size())largest=queue;',pixels)

    def test_loading_never_falls_through_to_retired_native_artwork(self):
        drawing=(UI/'llaelonativepremium.h').read_text(encoding='utf-8')
        self.assertIn('if(artworkLoadFailed&&!window)',drawing)
        self.assertIn('AurexaProfileDraw::rounded(fallback,radius,surface%alpha,surface%alpha)',drawing)
        loader=(NV/'llaelonativepremium.cpp').read_text(encoding='utf-8')
        commit=loader.split('if(pending->next==uploadsTotal)',1)[1].split('\n}\n}',1)[0]
        self.assertIn('AeloCursors::publishGenerated',commit)
        self.assertIn('Resident previous;',loader)
        self.assertIn('if(previous.art.id==id)next=std::move(previous)',loader)
        buttons=(UI/'llbutton.cpp').read_text(encoding='utf-8')
        self.assertIn('(native_theme && styled_surface)',buttons)
        self.assertIn('if (!modern_ui && !native_theme && AurexaGlass::enabled(this))',buttons)
        for name in ('llwindowwin32.cpp','llwindowmacosx.cpp'):
            platform=(ROOT/'source/indra/llwindow'/name).read_text(encoding='utf-8')
            self.assertIn('!AeloCursors::waitingForGenerated(lastStyle)',platform)

    def test_paper_studio_matte_is_removed_before_geometry_and_sampling(self):
        loader=(NV/'llaelonativepremium.cpp').read_text(encoding='utf-8')
        matte=loader.index('U32 alpha=value<=16?0u:')
        self.assertLess(matte,loader.index('AeloNativePixels::bounds(original)'))
        self.assertIn('oldAlpha<=208?0u:',loader)
        self.assertIn('native-premium-gui-v2/',loader)
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('Pillow required for read-only matte inspection')
        image=Image.open(NV/'skins/default/textures/aurexa/native-premium-v1/paper_district.png')
        self.assertLess(max(image.getpixel((x,y))[3] for y in range(120,220) for x in range(100,220)),208)
        self.assertGreaterEqual(image.getpixel((280,250))[3],244)

    def test_original_artwork_is_bundled_and_crops_resolve(self):
        from PIL import Image
        binding=json.loads((PROJECT/'original-art-bindings.json').read_bytes())
        self.assertEqual({r['id'] for r in binding['themes']},{r['id'] for r in ROSTER})
        header=(UI/'llaelonativeoriginals.h').read_text(encoding='utf-8')
        self.assertEqual(set(re.findall(r'Art\{"([a-z_]+)"',header)),{r['id'] for r in ROSTER})
        for row in binding['themes']:
            with self.subTest(theme=row['id']):
                self.assertEqual(len(row['roof']),11);self.assertEqual(len(row['floor']),11)
                self.assertTrue(all(a<b for a,b in zip(row['roof'],row['floor'])))
                for role in ('material','dock'):
                    with Image.open(NV/'skins/default/textures'/row[role]) as image:
                        l,t,r,b=row[role+'_crop']
                        self.assertTrue(0<=l<r<=image.width and 0<=t<b<=image.height)
                        self.assertLessEqual(max(image.size),4096 if role=='dock' and row['integrated_dock'] else 2048)
                if row['compass']:
                    with Image.open(NV/'skins/default/textures'/row['compass']) as image:
                        l,t,r,b=row['compass_crop']
                        self.assertTrue(0<=l<r<=image.width and 0<=t<b<=image.height)
                        self.assertAlmostEqual(row['compass_aspect'],(r-l)/(b-t))
        for copy in binding['copies']:
            self.assertEqual(hashlib.sha256((ROOT/'source'/copy['target']).read_bytes()).hexdigest(),copy['sha256'])

    def test_large_controls_keep_the_full_source_frame(self):
        loader=(NV/'llaelonativepremium.cpp').read_text(encoding='utf-8')
        self.assertNotIn('tile=result.buttons[size_t(index)].back()',loader)
        self.assertIn('constexpr S32 extraSizes=S32(buttonSizes.size());',loader)
        self.assertIn('constexpr S32 uploadsTotal=atlasUploads+3+mapUploads;',loader)
        self.assertIn('readOriginal(original->material,original->materialCrop,true,result.error)',loader)
        self.assertIn('if(!AeloNativePixels::valid(image))return fail(',loader)
        self.assertIn('decoded->getComponents()!=3&&decoded->getComponents()!=4',loader)

    def test_restored_material_patches_preserve_default_text_contrast(self):
        from tools.audit_native_themes import contrast
        themes=json.loads((NV/'app_settings/aurexa_theme_manifests.json').read_bytes())['themes']
        for row in json.loads((PROJECT/'original-art-bindings.json').read_bytes())['themes']:
            with self.subTest(theme=row['id']):
                palette=themes[row['id']]['palette'];veil=.18
                def ratio():
                    return min(contrast(palette['text'],[value+(palette['surface'][i]-value)*veil
                        for i,value in enumerate(row[key])]) for key in ('dark_patch','light_patch'))
                while veil<1 and ratio()<4.5:veil=min(1,veil+.1)
                self.assertGreaterEqual(ratio(),4.5)
                self.assertLess(veil,1.,'Default artwork should remain visible beneath its text')

    def test_all_premium_artwork_has_material_motion_and_continuous_phases(self):
        header=(UI/'llaelonativemotion.h').read_text(encoding='utf-8')
        profiles=re.findall(r'Profile\{"([a-z_]+)",Kind::([A-Za-z]+),([.0-9]+)f,([.0-9]+)f\}',header)
        self.assertEqual({row[0] for row in profiles},{t['id'] for t in ROSTER})
        self.assertEqual(len(profiles),23)
        self.assertEqual({row[0]:row[1] for row in profiles}['contact_sheet'],'Paper')
        self.assertEqual({row[0]:row[1] for row in profiles}['sample_room'],'Cloth')
        self.assertEqual({row[0]:row[1] for row in profiles}['night_service'],'Transit')
        self.assertTrue(all(6<=float(row[2])<=15 and 0<float(row[3])<=3 for row in profiles))
        drawing=(UI/'llaelonativepremium.h').read_text(encoding='utf-8')
        self.assertIn('std::fmod(now,F64(profile->period))',drawing)
        self.assertNotIn('artwork.motion&&animate?',drawing)
        self.assertIn('MotionScope horizontalMotion',drawing)
        self.assertIn('artVertex(x,y,&motion)',drawing)
        self.assertIn('motionContext.stationary=true',drawing)

    def test_new_compasses_preserve_their_generated_pixels_and_crop_only_at_runtime(self):
        from PIL import Image
        records=json.loads((PROJECT/'compass-refinement-art.json').read_bytes())
        bindings={r['id']:r for r in json.loads((PROJECT/'original-art-bindings.json').read_bytes())['themes']}
        batch=json.loads((PROJECT/'compass-standard-batch.json').read_bytes())
        self.assertEqual({r['id'] for r in records},
            {'night_service','sample_room','contact_sheet'} | {r['id'] for r in batch})
        self.assertEqual(len(records),18)
        self.assertTrue(all(row['compass'] for row in bindings.values()))
        self.assertEqual(bindings['deep_current']['compass'],
            'aurexa/premium-refresh/deep_current/compass.png')
        for record in records:
            file=ROOT/record['target']
            self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(),record['sha256'])
            self.assertEqual(record['tool'],'built-in image_gen')
            self.assertEqual(bindings[record['id']]['compass'],file.relative_to(NV/'skins/default/textures').as_posix())
            with Image.open(file) as image:
                self.assertEqual(image.mode,'RGBA')
                self.assertGreaterEqual(image.width,2048)

    def test_integrated_docks_keep_their_generated_pixels_and_clear_outer_silhouette(self):
        from PIL import Image
        records=json.loads((PROJECT/'integrated-dock-provenance.json').read_bytes())
        bindings={r['id']:r for r in json.loads((PROJECT/'original-art-bindings.json').read_bytes())['themes']}
        self.assertEqual({r['id'] for r in records},{r['id'] for r in ROSTER})
        for record in records:
            with self.subTest(theme=record['id']):
                file=ROOT/record['target'];binding=bindings[record['id']]
                self.assertLessEqual(file.stat().st_size,16*1024*1024)
                self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(),record['sha256'])
                self.assertEqual(record['tool'],'built-in image_gen')
                self.assertTrue(binding['integrated_dock'])
                self.assertFalse(binding['dock_end_art'],'A complete object must not get pasted end sprites')
                self.assertEqual(binding['dock'],file.relative_to(NV/'skins/default/textures').as_posix())
                with Image.open(file) as image:
                    self.assertEqual(image.mode,'RGBA')
                    self.assertGreaterEqual(image.width,2048)
                    self.assertLessEqual(max(image.size),4096)
                    alpha=image.getchannel('A')
                    # Prevent a translucent studio rectangle around the artwork.
                    edge=[alpha.getpixel((x,y)) for x in range(0,image.width,8)
                        for y in (0,image.height-1)]
                    self.assertLess(sum(a>8 for a in edge),len(edge)*.05)

    def test_native_docks_reserve_space_for_their_end_artwork(self):
        drawing=(UI/'llaelonativepremium.h').read_text(encoding='utf-8')
        glass=(UI/'llaurexaglass.h').read_text(encoding='utf-8')
        topbar=(NV/'llrptopbar.cpp').read_text(encoding='utf-8')
        self.assertIn('dockEndGutter',drawing)
        self.assertIn('packBounds.mLeft-=end;packBounds.mRight+=end',glass)
        self.assertIn('fitActions(width-2*artworkEnds',topbar)
        bindings=json.loads((PROJECT/'original-art-bindings.json').read_bytes())['themes']
        self.assertTrue(all(.65<=row['dock_end_ratio']<=1.1 for row in bindings))
        self.assertGreater(len({row['dock_end_ratio'] for row in bindings}),3)

    def test_creator_tool_names_remain_while_the_pointer_is_on_the_tool(self):
        source=(NV/'rpcreatormode/llrpcreatormode.cpp').read_text(encoding='utf-8')
        self.assertIn('create<CreatorToolButton>',source)
        self.assertIn('.sticky_rect(calcScreenRect())',source)
        self.assertIn('.visible_time_near(std::numeric_limits<F32>::max())',source)
        self.assertIn('.visible_time_far(0.f)',source)

if __name__=='__main__':
    unittest.main()
