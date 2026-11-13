#ifndef LL_AELO_BUILD_TOOLS_H
#define LL_AELO_BUILD_TOOLS_H

#include "llaeloformlayout.h"
#include "llbutton.h"
#include "llcheckboxctrl.h"
#include "llfloatertools.h"
#include "llkeyboard.h"
#include "llradiogroup.h"
#include "llselectmgr.h"
#include "lltabcontainer.h"
#include "lltexturectrl.h"
#include "lllineeditor.h"
#include "llrender2dutils.h"
#include "llspinctrl.h"
#include "lltextbox.h"
#include "lltextureentry.h"
#include "llviewerobject.h"
#include "llviewercontrol.h"
#include "llviewertexture.h"
#include "lluicolortable.h"
#include <array>
#include <string_view>

class LLAeloBuildTools final : public LLFloaterTools
{
public:
    explicit LLAeloBuildTools(const LLSD& key) : LLFloaterTools(key) {}

    bool postBuild() override
    {
        if (!LLFloaterTools::postBuild())
        {
            return false;
        }
        if (!gSavedSettings.getBOOL("AeloScrollableBuildTools") || !mTab)
        {
            return true;
        }

        // Keep the native tab instances and callbacks. The Studio adds a
        // search bar above them, rather than opening a second build toolset.
        constexpr S32 header = 34;
        const S32 nativeTop = mTab->getRect().mTop;
        auto* land = findChild<LLPanel>("land info panel");
        for (auto* child : *getChildList())
        {
            if (child == mTab || child == land ||
                (child->getRect().mTop <= nativeTop && (child->getFollows() & FOLLOWS_TOP)))
            {
                child->translate(0, -header);
            }
        }
        // The classic layout is deliberately sized to its minimum usable
        // width before enabling the scrollbar to avoid clipping right-edge fields.
        setTitle("Edit Studio");
        setShortTitle("EDIT STUDIO");
        addStudioHeader();
        for (S32 index = 0; index < mTab->getTabCount(); ++index)
        {
            if (auto* panel = mTab->getPanelByIndex(index))
            {
                if (panel->getName() == "Object") layoutTransforms(*panel);
                if (panel->getName() == "Texture") addTextureTools(*panel);
                if (auto* scroll = AeloFormLayout::makeScrollable(*panel, "build_panel"))
                {
                    scroll->setMouseOpaque(false);
                }
            }
        }
        if (land)
        {
            land->setFollows(FOLLOWS_ALL);
            AeloFormLayout::makeScrollable(*land, "build_panel");
        }
        mTab->setFollows(FOLLOWS_ALL);
        setCanResize(true);
        const S32 minWidth = llmax(320, mTab->getRect().getWidth() + AeloFormLayout::scrollbar_width + 6);
        const S32 width = llmax(minWidth, getRect().getWidth());
        setResizeLimits(minWidth, 412);
        reshape(width, getRect().getHeight() + header);
        return true;
    }

    void draw() override
    {
        if (mUndo)
        {
            auto& selection = LLSelectMgr::instance();
            mUndo->setEnabled(selection.canUndo());
            mRedo->setEnabled(selection.canRedo());
            if (mTexture && mTexture->isInVisibleChain())
            {
                updateFaceButtons();
            }
        }
        LLFloaterTools::draw();
    }

private:
    LLLineEditor* mFind = nullptr;
    LLButton* mUndo = nullptr;
    LLButton* mRedo = nullptr;
    LLPanel* mTexture = nullptr;
    LLButton* mTexturePicker = nullptr;
    LLTextBox* mFaceStatus = nullptr;
    std::array<LLButton*, 8> mFaces{};
    LLButton* mAllFaces = nullptr;
    LLButton* mInvertFaces = nullptr;
    S32 mFacePage = 0;
    LLUUID mFaceObject;
    class UVPreview final : public LLUICtrl
    {
    public:
        UVPreview(const LLUICtrl::Params& params, LLAeloBuildTools& studio)
            : LLUICtrl(params), mStudio(studio) {}

        void draw() override
        {
            const LLRect box = getLocalRect();
            const auto& colors = LLUIColorTable::instance();
            const LLColor4 paper = colors.getColor("AurexaControl").get();
            const LLColor4 edge = colors.getColor("AurexaMuted").get();
            gl_rect_2d(box, paper);
            if (const auto* face = mStudio.previewFace())
            {
                if (face->getID() != mTextureID)
                {
                    mTextureID = face->getID();
                    mTexture = LLViewerTextureManager::getFetchedTexture(mTextureID);
                }
                if (mTexture && !mTexture->isMissingAsset())
                {
                    mTexture->addTextureStats(F32(box.getWidth() * box.getHeight()));
                    if (mTexture->getDiscardLevel() >= 0)
                    {
                        const F32 u = face->getOffsetS(), v = face->getOffsetT();
                        const F32 su = face->getScaleS() * .5f, sv = face->getScaleT() * .5f;
                        const F32 c = std::cos(face->getRotation()), s = std::sin(face->getRotation());
                        const std::array<F32, 4> x{-su, su, su, -su}, y{-sv, -sv, sv, sv};
                        const std::array<S32, 4> px{1, box.mRight - 1, box.mRight - 1, 1};
                        const std::array<S32, 4> py{1, 1, box.mTop - 1, box.mTop - 1};
                        auto* unit = gGL.getTexUnit(0);
                        if (unit->bind(mTexture.get()))
                        {
                            // Addressing belongs to the shared texture. Restore it after drawing this preview.
                            const auto address = mTexture->getAddressMode();
                            gGL.flush();
                            unit->setTextureAddressMode(LLTexUnit::TAM_WRAP);
                            gGL.color4f(1.f, 1.f, 1.f, 1.f);
                            gGL.begin(LLRender::TRIANGLES);
                            for (const size_t i : {0u, 1u, 2u, 0u, 2u, 3u})
                            {
                                gGL.texCoord2f(.5f + u + c * x[i] - s * y[i], .5f + v + s * x[i] + c * y[i]);
                                gGL.vertex2i(px[i], py[i]);
                            }
                            gGL.end();
                            gGL.flush();
                            unit->setTextureAddressMode(address);
                            unit->unbind(LLTexUnit::TT_TEXTURE);
                        }
                    }
                }
            }
            gl_rect_2d(box, edge, false);
        }

        bool handleMouseDown(S32 x, S32 y, MASK) override
        {
            const auto* face = mStudio.previewFace();
            auto* object = mStudio.faceObject();
            if (!face || !object) return false;
            mObject = object->getID();
            mFace = mStudio.previewFaceIndex();
            mX = x;
            mY = y;
            mU = face->getOffsetS();
            mV = face->getOffsetT();
            mLastUpdate = -1.;
            gFocusMgr.setMouseCapture(this);
            return true;
        }

        bool handleHover(S32 x, S32 y, MASK mask) override
        {
            if (!hasMouseCapture()) return LLUICtrl::handleHover(x, y, mask);
            apply(x, y, false);
            return true;
        }

        bool handleMouseUp(S32 x, S32 y, MASK) override
        {
            if (!hasMouseCapture()) return false;
            apply(x, y, true);
            gFocusMgr.setMouseCapture(nullptr);
            return true;
        }

    private:
        void apply(S32 x, S32 y, bool final)
        {
            const auto* object = mStudio.faceObject();
            if (!object || object->getID() != mObject || mStudio.previewFaceIndex() != mFace ||
                !mStudio.previewFace() || (x == mX && y == mY && mLastUpdate < 0.)) return;
            const F64 now = LLFrameTimer::getElapsedSeconds();
            if (!final && mLastUpdate >= 0. && now - mLastUpdate < .085) return;
            auto* u = mStudio.mTexture->findChild<LLSpinCtrl>("TexOffsetU");
            auto* v = mStudio.mTexture->findChild<LLSpinCtrl>("TexOffsetV");
            if (!u || !v || !u->isInEnabledChain() || !v->isInEnabledChain()) return;
            const F32 nextU = std::remainder(mU + F32(x - mX) / F32(getRect().getWidth()), 1.f);
            const F32 nextV = std::remainder(mV + F32(y - mY) / F32(getRect().getHeight()), 1.f);
            if (mLastUpdate >= 0. && nextU == mLastU && nextV == mLastV) return;
            u->forceSetValue(LLSD(nextU));
            v->forceSetValue(LLSD(nextV));
            u->onCommit(); // Native diffuse callback commits the UV fields together.
            mLastUpdate = now;
            mLastU = nextU;
            mLastV = nextV;
        }

        LLAeloBuildTools& mStudio;
        LLUUID mTextureID, mObject;
        LLPointer<LLViewerFetchedTexture> mTexture;
        S32 mFace = -1, mX = 0, mY = 0;
        F32 mU = 0.f, mV = 0.f, mLastU = 0.f, mLastV = 0.f;
        F64 mLastUpdate = -1.;
    };
    UVPreview* mUVPreview = nullptr;

    template<typename Callback>
    static LLButton* button(LLView& parent, const char* name, const std::string& label,
        const LLRect& rect, const char* hint, Callback callback)
    {
        LLButton::Params params;
        params.name(name);
        params.label(label);
        params.rect(rect);
        params.tool_tip(hint);
        params.hover_hand_cursor(true);
        auto* result = LLUICtrlFactory::create<LLButton>(params);
        result->setFollows(FOLLOWS_TOP | FOLLOWS_LEFT);
        result->setClickedCallback([callback](LLUICtrl*, const LLSD&) { callback(); });
        parent.addChild(result);
        return result;
    }

    void addStudioHeader()
    {
        const S32 y = mTab->getRect().mTop + 29;
        LLLineEditor::Params params;
        params.name("edit_studio_find");
        params.rect(LLRect(7, y, 132, y - 25));
        mFind = LLUICtrlFactory::create<LLLineEditor>(params);
        mFind->setLabel(LLStringExplicit("Find a property…"));
        mFind->setToolTip(LLStringExplicit("Find a build property. Ctrl+Shift+F while Edit Studio has focus."));
        mFind->setFollows(FOLLOWS_TOP | FOLLOWS_LEFT);
        mFind->setCommitCallback([this](LLUICtrl*, const LLSD&) { findProperty(); });
        addChild(mFind);
        mUndo = button(*this, "edit_studio_undo", "Undo", LLRect(138, y, 184, y - 25),
            "Undo the last object edit where the simulator supports it.", [] {
                auto& manager = LLSelectMgr::instance();
                if (manager.canUndo()) manager.undo();
            });
        mRedo = button(*this, "edit_studio_redo", "Redo", LLRect(189, y, 235, y - 25),
            "Redo the last undone object edit.", [] {
                auto& manager = LLSelectMgr::instance();
                if (manager.canRedo()) manager.redo();
            });
        button(*this, "edit_studio_classic", "Classic", LLRect(240, y, 303, y - 25),
            "Use Classic Build on the next viewer launch. You can turn Edit Studio back on from the Build menu.", [this] {
                gSavedSettings.setBOOL("AeloScrollableBuildTools", false);
                setTitle("Edit Studio · Classic on restart");
            });
    }

    bool handleKeyHere(KEY key, MASK mask) override
    {
        if (mFind && mFind->isInVisibleChain() && key == 'F' && mask == (MASK_CONTROL | MASK_SHIFT))
        {
            mFind->setFocus(true);
            return true;
        }
        return LLFloaterTools::handleKeyHere(key, mask);
    }

    void findProperty()
    {
        std::string term = mFind->getText();
        LLStringUtil::toLower(term);
        LLStringUtil::trim(term);
        if (term.empty()) return;
        struct Search { const char* keys; const char* tab; const char* control; };
        static constexpr Search properties[] = {
            {"name|description|permissions|sale", "General", nullptr},
            {"position", "Object", "Pos X"}, {"size|scale", "Object", "Scale X"},
            {"rotation", "Object", "Rot X"}, {"physics|phantom", "Object", nullptr},
            {"light|flexible|features", "Features", nullptr},
            {"texture|material", "Texture", "combobox matmedia"},
            {"face", "Texture", "studio_face_0"}, {"glow", "Texture", "glow"},
            {"transparency", "Texture", "ColorTrans"}, {"repeats|tiling", "Texture", "rptctrl"},
            {"offset", "Texture", "TexOffsetU"}, {"alpha", "Texture", "combobox alphamode"},
            {"content|scripts|inventory", "Contents", nullptr},
        };
        for (const auto& property : properties)
        {
            if (std::string_view(property.keys).find(term) == std::string_view::npos) continue;
            if (mTab->selectTabByName(property.tab))
            {
                mFind->setToolTip(LLStringExplicit("Find a build property. Ctrl+Shift+F while Edit Studio has focus."));
                auto* panel = mTab->getCurrentPanel();
                auto* scroll = panel ? panel->findChild<LLScrollContainer>("build_panel_scroll") : nullptr;
                if (scroll)
                {
                    scroll->goToTop();
                    auto* control = property.control ? panel->findChild<LLUICtrl>(property.control) : nullptr;
                    if (control && control->isInVisibleChain() && control->getParent())
                    {
                        scroll->getVisibleContentRect();
                        scroll->scrollToShowRect(control->getRect());
                        if (control->isInEnabledChain()) control->setFocus(true);
                    }
                }
            }
            else mFind->setToolTip(LLStringExplicit("This property is unavailable for the current selection."));
            return;
        }
        mFind->setToolTip(LLStringExplicit("No matching property. Try texture, glow, position, permissions or content."));
    }

    void addTextureTools(LLPanel& panel)
    {
        mTexture = &panel;
        const S32 y = panel.getRect().getHeight() - 5;
        for (auto* child : *panel.getChildList()) child->translate(0, -194);
        mTexturePicker = button(panel, "studio_texture_picker", "Choose texture…",
            LLRect(8, y, 134, y - 24), "Open the picker for the active texture or PBR material channel.", [this] {
                if (auto* swatch = activeSwatch()) swatch->showPicker(true);
            });
        LLTextBox::Params status;
        status.name("studio_face_status");
        status.rect(LLRect(141, y - 2, 283, y - 24));
        status.text_color(LLUIColorTable::instance().getColor("AurexaText"));
        mFaceStatus = LLUICtrlFactory::create<LLTextBox>(status);
        mFaceStatus->setFollows(FOLLOWS_TOP | FOLLOWS_LEFT);
        mFaceStatus->setWordWrap(true);
        panel.addChild(mFaceStatus);
        for (S32 i = 0; i < S32(mFaces.size()); ++i)
        {
            const S32 left = 8 + i * 30;
            const std::string name = "studio_face_" + std::to_string(i);
            mFaces[i] = button(panel, name.c_str(), "", LLRect(left, y - 31, left + 28, y - 61),
                "Select face. Shift-click to add or remove it.", [this, i] { chooseFace(mFacePage * 8 + i); });
        }
        button(panel, "studio_faces_previous", "‹", LLRect(248, y - 31, 269, y - 61),
            "Previous eight faces.", [this] { mFacePage = llmax(0, mFacePage - 1); });
        button(panel, "studio_faces_next", "›", LLRect(272, y - 31, 293, y - 61),
            "Next eight faces.", [this] { ++mFacePage; });
        mAllFaces = button(panel, "studio_faces_all", "All faces", LLRect(8, y - 66, 90, y - 91),
            "Select every face on this object.", [this] { selectFaceSet(false); });
        mInvertFaces = button(panel, "studio_faces_invert", "Invert", LLRect(95, y - 66, 177, y - 91),
            "Select the faces not currently selected.", [this] { selectFaceSet(true); });
        LLUICtrl::Params preview;
        preview.name("studio_uv_preview");
        preview.rect(LLRect(8, y - 100, 293, y - 182));
        preview.tool_tip("Live UV preview for one legacy diffuse face. Drag to move the texture.");
        preview.mouse_opaque(false);
        mUVPreview = new UVPreview(preview, *this);
        mUVPreview->setFollows(FOLLOWS_TOP | FOLLOWS_LEFT);
        panel.addChild(mUVPreview);
    }

    LLTextureCtrl* activeSwatch() const
    {
        for (auto name : {"pbr_control", "texture control", "bumpytexture control", "shinytexture control"})
            if (auto* ctrl = mTexture->findChild<LLTextureCtrl>(name);
                ctrl && ctrl->isInVisibleChain() && ctrl->isInEnabledChain()) return ctrl;
        return nullptr;
    }

    LLViewerObject* faceObject() const
    {
        auto selection = LLSelectMgr::instance().getSelection();
        if (selection->getObjectCount() != 1 || !mRadioGroupEdit->isInVisibleChain()) return nullptr;
        auto* object = selection->getFirstObject();
        return object && !object->isDead() && object->getVolume() && object->permModify() ? object : nullptr;
    }

    S32 previewFaceIndex() const
    {
        auto* object = faceObject();
        if (!object || mRadioGroupEdit->getValue().asString() != "radio select face") return -1;
        auto selection = LLSelectMgr::instance().getSelection();
        auto* node = selection->findNode(object);
        if (!node) return -1;
        S32 index = -1;
        for (S32 face = 0; face < object->getNumTEs() && face < SELECT_MAX_TES; ++face)
        {
            if (!node->isTESelected(face)) continue;
            if (index != -1) return -1;
            index = face;
        }
        return index;
    }

    const LLTextureEntry* previewFace() const
    {
        const S32 face = previewFaceIndex();
        if (face < 0 || gSavedSettings.getBOOL("SyncMaterialSettings")) return nullptr;
        const auto* offset = mTexture->findChild<LLSpinCtrl>("TexOffsetU");
        if (!offset || !offset->isInVisibleChain() || !offset->isInEnabledChain()) return nullptr;
        const auto* entry = faceObject()->getTE(U8(face));
        return entry && !entry->getGLTFMaterial() && entry->getTexGen() == LLTextureEntry::TEX_GEN_DEFAULT ?
            entry : nullptr;
    }

    void updateFaceButtons()
    {
        mTexturePicker->setEnabled(activeSwatch() != nullptr);
        auto* object = faceObject();
        const LLUUID id = object ? object->getID() : LLUUID::null;
        if (id != mFaceObject)
        {
            mFaceObject = id;
            mFacePage = 0;
        }
        const S32 count = object ? llmin(S32(object->getNumTEs()), S32(SELECT_MAX_TES)) : 0;
        mFacePage = llclamp(mFacePage, 0, llmax(0, (count - 1) / 8));
        auto selection = LLSelectMgr::instance().getSelection();
        const bool faceMode = mRadioGroupEdit->getValue().asString() == "radio select face";
        for (S32 i = 0; i < S32(mFaces.size()); ++i)
        {
            const S32 face = mFacePage * 8 + i;
            mFaces[i]->setEnabled(face < count);
            mFaces[i]->setLabel(face < count ? std::to_string(face + 1) : "–");
            mFaces[i]->setToggleState(face < count && faceMode && selection->contains(object, face));
        }
        mTexture->getChild<LLButton>("studio_faces_previous")->setEnabled(mFacePage > 0);
        mTexture->getChild<LLButton>("studio_faces_next")->setEnabled((mFacePage + 1) * 8 < count);
        mAllFaces->setEnabled(count > 0);
        mInvertFaces->setEnabled(count > 0 && faceMode);
        mUVPreview->setVisible(previewFace() != nullptr);
        const std::string status = count ? std::to_string(count) + (count == 1 ? " face · pick to edit" : " faces · pick to edit") :
            "Select one editable object";
        if (mFaceStatus->getText() != status) mFaceStatus->setText(status);
    }

    void chooseFace(S32 face)
    {
        auto* object = faceObject();
        if (!object || face < 0 || face >= object->getNumTEs() || face >= SELECT_MAX_TES) return;
        auto& manager = LLSelectMgr::instance();
        if (mRadioGroupEdit->getValue().asString() == "radio select face" &&
            gKeyboard && (gKeyboard->currentMask(true) & MASK_SHIFT))
        {
            if (manager.getSelection()->contains(object, face)) manager.remove(object, face);
            else manager.addAsIndividual(object, face);
        }
        else
        {
            LLPointer<LLViewerObject> keepAlive(object);
            mRadioGroupEdit->setValue("radio select face");
            mRadioGroupEdit->onCommit();
            if (!keepAlive->isDead() && keepAlive->permModify() &&
                mRadioGroupEdit->getValue().asString() == "radio select face")
            {
                manager.deselectAll();
                manager.selectObjectOnly(keepAlive.get(), face);
            }
        }
        dirty();
    }

    void selectFaceSet(bool invert)
    {
        LLPointer<LLViewerObject> object(faceObject());
        if (!object) return;
        auto& manager = LLSelectMgr::instance();
        auto selection = manager.getSelection();
        std::array<S32, SELECT_MAX_TES> chosen{};
        S32 count = 0;
        for (S32 face = 0; face < object->getNumTEs() && face < SELECT_MAX_TES; ++face)
            if (!invert || !selection->contains(object.get(), face)) chosen[count++] = face;
        mRadioGroupEdit->setValue("radio select face");
        mRadioGroupEdit->onCommit();
        if (object->isDead() || !object->permModify() ||
            mRadioGroupEdit->getValue().asString() != "radio select face") return;
        manager.deselectAll();
        if (count)
        {
            manager.selectObjectOnly(object.get(), chosen[0]);
            if (manager.getSelection()->contains(object.get()))
                for (S32 i = 1; i < count; ++i) manager.addAsIndividual(object.get(), chosen[i]);
        }
        dirty();
    }

    static void layoutTransforms(LLPanel& panel)
    {
        struct Transform
        {
            const char* menu;
            const char* title;
            std::array<const char*, 3> fields;
        };
        static constexpr std::array<Transform, 3> groups{{
            {"clipboard_pos_btn", "label position", {"Pos X", "Pos Y", "Pos Z"}},
            {"clipboard_size_btn", "label size", {"Scale X", "Scale Y", "Scale Z"}},
            {"clipboard_rot_btn", "label rotation", {"Rot X", "Rot Y", "Rot Z"}},
        }};
        const auto* first = panel.findChild<LLView>(groups.front().menu);
        if (!first) return;
        S32 top = first->getRect().mTop;
        for (const auto& group : groups)
        {
            if (auto* title = panel.findChild<LLTextBox>(group.title))
            {
                title->setWordWrap(true);
                title->reshape(76, 16);
                const S32 height = llmax(16, title->getTextPixelHeight() + 2);
                title->setShape(LLRect(10, top, 86, top - height));
                if (auto* menu = panel.findChild<LLView>(group.menu))
                    menu->setShape(LLRect(92, top, 111, top - 12));
                top -= height + 4;
            }
            for (const auto* name : group.fields)
            {
                if (auto* field = panel.findChild<LLView>(name))
                {
                    if (auto* editor = field->findChild<LLLineEditor>("SpinCtrl Editor"))
                        editor->setFollows(FOLLOWS_LEFT | FOLLOWS_RIGHT | FOLLOWS_BOTTOM);
                    field->setShape(LLRect(10, top, 111, top - 20));
                    top -= 24;
                }
            }
            top -= 8;
        }
    }
};

#endif
