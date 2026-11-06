/** Local Aelo audio. SPDX-License-Identifier: LGPL-2.1-only */
#include "llviewerprecompiledheaders.h"
#include "llaurexaaudio.h"
#include "llaurexathemeclicks.h"
#include "llaudioengine.h"
#include "llviewercontrol.h"
#include "llviewerwindow.h"
#include "llstartup.h"
#include "llframetimer.h"
#include "lldir.h"
#include "llfile.h"
#include <cmath>

namespace
{
const LLUUID clickID("e7219c1a-2abb-4c4b-b9ed-11e1f125d19c");
const LLUUID musicID("f3e277a8-8bd8-47f4-a7bf-33ec5aecc99f");
const LLUUID sourceID("39a1037f-c3e6-469b-b3e9-a9f747cc9271");
F32 unit(F32 value) { return std::isfinite(value) ? llclamp(value, 0.f, 1.f) : 0.f; }
bool install(const LLUUID& id, const char* filename)
{
    if (!gAudiop) return false;
    // These UUIDs identify bundled, original WAVs; they are never grid assets.
    // The native audio decoder already consumes PCM WAVs with a .dsf suffix.
    const std::string path = gDirUtilp->getExpandedFilename(LL_PATH_CACHE, id.asString() + ".dsf");
    const std::string bundled = gDirUtilp->getExpandedFilename(LL_PATH_APP_SETTINGS, "aurexa_audio", filename);
    if (!gDirUtilp->fileExists(path) &&
        (!gDirUtilp->fileExists(bundled) || !LLFile::copy(bundled, path))) return false;
    // A data record can survive a user clearing the sound cache.
    auto* data = gAudiop->getAudioData(id);
    data->setHasLocalData(true);
    data->setHasDecodedData(true);
    data->setHasCompletedDecode(true);
    return true;
}
}
bool AurexaAudio::prepareClick(const LLUUID& id)
{
    for (const auto& sound : AurexaThemeClicks::sounds)
        if (id == LLUUID(sound.uuid)) return install(id, sound.file);
    return id != clickID || install(clickID, "soft-pop.wav");
}
void AurexaAudio::updateLogin()
{
    if (!gAudiop) return;
    const bool login = LLStartUp::getStartupState() == STATE_LOGIN_WAIT;
    auto* source = gAudiop->findAudioSource(sourceID);
    const bool muted = gSavedSettings.getBOOL("MuteAudio") || gSavedSettings.getBOOL("MuteMusic") ||
        (gSavedSettings.getBOOL("MuteWhenMinimized") && gViewerWindow && !gViewerWindow->getActive());
    const bool play = login && !muted && gSavedSettings.getBOOL("AurexaLoginMusic");
    const F32 target = play ? unit(gSavedSettings.getF32("AurexaLoginMusicVolume")) *
        unit(gSavedSettings.getF32("AudioLevelMusic")) : 0.f;
    // Drop immediately on login, mute or disable. No music leaks into the world.
    if (!play || target == 0.f)
    {
        if (source) gAudiop->cleanupAudioSource(source);
    }
    else
    {
        static F64 retryAt = 0.;
        const F64 now = LLFrameTimer::getElapsedSeconds();
        if (!source && now >= retryAt)
        {
            retryAt = now + 5.; // Missing files never cause disk/network work each frame.
            if (install(musicID, "aurexa-dawn.wav"))
            {
                source = new LLAudioSource(sourceID, LLUUID::null, 0.f, LLAudioEngine::AUDIO_TYPE_NONE);
                source->setForcedPriority(true); // Listener-relative, no distance attenuation.
                source->setLoop(true);
                gAudiop->addAudioSource(source);
                source->play(musicID);
                retryAt = 0.;
            }
        }
        if (source)
        {
            const F32 step = llclamp(LLFrameTimer::getFrameDeltaTimeF32(), 0.f, .1f) * .30f;
            source->setGain(source->getGain() + llclamp(target - source->getGain(), -step, step));
        }
    }
    if (LLStartUp::getStartupState() < STATE_STARTED)
    {
        // Normal world audio updates do not run while idle_startup returns early.
        gAudiop->setMasterGain(unit(gSavedSettings.getF32("AudioLevelMaster")));
        gAudiop->setSecondaryGain(LLAudioEngine::AUDIO_TYPE_UI,
            gSavedSettings.getBOOL("MuteUI") ? 0.f : unit(gSavedSettings.getF32("AudioLevelUI")));
        gAudiop->setMuted(gSavedSettings.getBOOL("MuteAudio") ||
            (gSavedSettings.getBOOL("MuteWhenMinimized") && gViewerWindow && !gViewerWindow->getActive()));
        gAudiop->idle();
    }
}
