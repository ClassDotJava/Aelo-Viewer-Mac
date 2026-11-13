/** Load bounded, local Orbit layouts and PNG artwork off the UI thread. */
#include "llviewerprecompiledheaders.h"
#include "llaelohudpack.h"
#include "llaurexashopaccount.h"
#include "llaurexashopapi.h"
#include "llaurexarp.h"
#include "llagent.h"
#include "llbase64.h"
#include "lldir.h"
#include "llfile.h"
#include "llframetimer.h"
#include "llimagepng.h"
#include "llsdutil.h"
#include "lluiimage.h"
#include "llaeloappearance.h"
#include "llaurexaglass.h"
#include "llviewercontrol.h"
#include "llviewertexture.h"
#include "lllocalcliprect.h"
#include "llrender2dutils.h"
#include "workqueue.h"

#include <filesystem>
#include <cmath>
#include <cstring>
#include <map>
#include <system_error>

namespace AeloHudPack
{
namespace
{
namespace fs = std::filesystem;
constexpr const char* setting = "AeloActiveHudPack";
constexpr const char* librarySetting = "AeloDownloadedHudPacks";
constexpr std::string_view shopPrefix = "shop:";
constexpr std::string_view listingPrefix = "hudpack_";
constexpr std::array roles{"dock", "button", "hover", "selected", "compass", "drawer", "status",
    "window", "wallpaper"};
constexpr size_t artCount = size_t(Art::Count);
constexpr size_t catalogLimit = 64;
constexpr int maxPngBytes = 4 * 1024 * 1024;
constexpr U32 maxPixels = 4 * 1024 * 1024;
constexpr U32 textureSide(U32 pixels)
{
    U32 side = 1;
    while (side < pixels) side *= 2;
    return side;
}
struct Entry
{
    Listing label;
    Design design;
    fs::path path;
    std::array<std::string, artCount> artwork;
};
std::map<std::string, Entry> entries;
std::vector<Listing> listings;
Entry selected;
std::string requested;
std::array<LLUIImagePtr, artCount> images;
std::array<LLPointer<LLImageRaw>, artCount> decoded;
bool ready = false, busy = false, scanning = false, scanned = false;
bool failed = false;
unsigned serial = 0, listSerial = 0, request = 0;
std::vector<ShopListing> shopListings;
std::string shopMessage, shopOrigin, shopToken;
std::string restoreToken, catalogToken;
LLUUID shopAgent, shopSession;
unsigned shopSerial = 0, shopRequest = 0, shopFetch = 0;
bool shopBusy = false, catalogBusy = false, restoreShop = false;
bool catalogRequested = false;
bool restoreAttempted = false;
F64 nextShopCheck = 0.;

bool shopID(std::string_view id)
{
    return id.starts_with(listingPrefix) && id.size() > listingPrefix.size() &&
        id.size() <= listingPrefix.size() + 48 &&
        id.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789_") == std::string_view::npos;
}

std::string listingID(std::string id)
{
    std::replace(id.begin(), id.end(), '-', '_');
    return std::string(listingPrefix) + id;
}

std::string utf8(const fs::path& path)
{
    const auto value = path.u8string();
    return {value.begin(), value.end()};
}

fs::path path(const std::string& value)
{
    return fs::path(std::u8string(value.begin(), value.end()));
}

bool token(std::string_view value)
{
    return !value.empty() && value.size() <= 48 &&
        std::all_of(value.begin(), value.end(), [](char c) {
            return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '-';
        });
}

bool plain(const fs::path& file, bool directory)
{
    std::error_code error;
    const auto status = fs::symlink_status(file, error);
    if (error || !(directory ? fs::is_directory(status) : fs::is_regular_file(status))) return false;
    // Windows junctions may be reported as directories by symlink_status.
    const auto actual = fs::canonical(file, error);
    if (error) return false;
    const auto expected = fs::canonical(file.parent_path(), error) / file.filename();
    return !error && actual == expected;
}

bool integer(const LLSD& map, const char* key, int& output, int lo, int hi)
{
    if (!map.has(key)) return true;
    const auto item = map[key];
    if (!item.isInteger() || item.asInteger() < lo || item.asInteger() > hi) return false;
    output = item.asInteger();
    return true;
}

bool color(const LLSD& value, LLColor4& result)
{
    if (!value.isArray() || value.size() != 3) return false;
    for (int i = 0; i < 3; ++i)
    {
        if (!value[i].isInteger() || value[i].asInteger() < 0 || value[i].asInteger() > 255) return false;
        result.mV[i] = F32(value[i].asInteger()) / 255.f;
    }
    result.mV[3] = 1.f;
    return true;
}

bool parseManifest(const LLSD& data, Entry& out)
{
    if (!data.isMap() || !data["schema"].isInteger() || data["schema"].asInteger() != 1) return false;
    const auto id = data["id"].asString(), name = data["name"].asString();
    if (!data["id"].isString() || !token(id) ||
        !data["name"].isString() || name.empty() || name.size() > 48 ||
        std::any_of(name.begin(), name.end(), [](unsigned char c) { return c < 32 || c == 127; })) return false;
    auto& d = out.design;
    const auto palette = data["palette"];
    if (!color(palette["surface"], d.surface) || !color(palette["raised"], d.raised) ||
        !color(palette["edge"], d.edge) || !color(palette["text"], d.text) ||
        !color(palette["accent"], d.accent)) return false;
    if (AeloAppearance::contrast(d.text, d.surface) < 4.5f ||
        AeloAppearance::contrast(d.text, d.raised) < 4.5f) return false;
    const auto shape = [](const LLSD& item, AurexaProfileDraw::Shape& result)
    {
        if (item.isUndefined()) return true;
        constexpr std::array<std::string_view, 10> names{
            "round", "capsule", "bevel", "blade", "shield", "ticket", "step", "stamp", "square", "oval"};
        const auto it = std::find(names.begin(), names.end(), item.asString());
        if (!item.isString() || it == names.end()) return false;
        result = static_cast<AurexaProfileDraw::Shape>(it - names.begin());
        return true;
    };
    const auto layout = data["layout"];
    const auto align = [](const LLSD& item, int& result)
    {
        if (item.isUndefined()) return true;
        const auto word = item.asString();
        if (!item.isString() || (word != "left" && word != "center" && word != "right")) return false;
        result = word == "left" ? -1 : word == "right" ? 1 : 0;
        return true;
    };
    if (!layout.isMap() || !align(layout["align"], d.align) ||
        !align(layout["compass_align"], d.compassAlign) || !integer(layout, "gap", d.gap, 4, 22) ||
        !integer(layout, "arc", d.arc, 0, 24) || !integer(layout, "split", d.split, 0, 46) ||
        !integer(layout, "inset", d.inset, 8, 36) || !integer(layout, "radius", d.radius, 4, 24) ||
        !shape(layout["button_shape"], d.button) || !shape(layout["dock_shape"], d.dock)) return false;
    const auto compass = data["compass"];
    if (!compass.isUndefined())
    {
        if (!compass.isMap() || !integer(compass, "width", d.compass.widthPercent, 84, 125)) return false;
        if (compass.has("track"))
        {
            constexpr std::array<std::string_view, 6> names{"straight", "arc", "steps", "dots", "split", "film"};
            const auto it = std::find(names.begin(), names.end(), compass["track"].asString());
            if (!compass["track"].isString() || it == names.end()) return false;
            d.compass.track = static_cast<RPCompassStyle::Track>(it - names.begin());
        }
        if (compass.has("roof") || compass.has("floor"))
        {
            const auto roof = compass["roof"], floor = compass["floor"];
            if (!roof.isArray() || !floor.isArray() || roof.size() != 11 || floor.size() != 11) return false;
            for (int i = 0; i < 11; ++i)
            {
                if (!roof[i].isInteger() || !floor[i].isInteger()) return false;
                const int a = roof[i].asInteger(), b = floor[i].asInteger();
                if (a < 0 || a > 23 || b < 80 || b > 100) return false;
                d.compass.roof[i] = a;
                d.compass.floor[i] = b;
            }
            if (compass.has("curved") && !compass["curved"].isBoolean()) return false;
            d.compass.curved = compass["curved"].asBoolean();
        }
    }
    const auto motion = data["motion"];
    if (!motion.isUndefined())
    {
        constexpr std::array<std::string_view, 4> names{"none", "glint", "embers", "ripple"};
        const auto it = std::find(names.begin(), names.end(), motion["style"].asString());
        if (!motion.isMap() || !motion["style"].isString() || it == names.end() ||
            !integer(motion, "period", d.period, 3, 15)) return false;
        d.motion = static_cast<Motion>(it - names.begin());
    }
    const auto artwork = data["artwork"];
    if (!artwork.isUndefined())
    {
        if (!artwork.isMap()) return false;
        for (auto it = artwork.beginMap(); it != artwork.endMap(); ++it)
        {
            const auto role = std::find(roles.begin(), roles.end(), it->first);
            const auto file = it->second.asString();
            if (role == roles.end() || !it->second.isString() || !file.ends_with(".png") ||
                !token(std::string_view(file).substr(0, file.size() - 4))) return false;
            out.artwork[size_t(role - roles.begin())] = file;
        }
    }
    out.label = {id, name};
    return true;
}

bool parse(const fs::path& dir, Entry& out)
{
    const auto manifest = dir / "theme.json";
    if (!plain(manifest, false) || !parseManifest(AurexaRP::readJSON(utf8(manifest), 24 * 1024), out) ||
        out.label.id != utf8(dir.filename())) return false;
    out.path = dir;
    return true;
}

struct Loaded
{
    bool valid = true;
    std::array<LLPointer<LLImageRaw>, artCount> artwork;
};

LLPointer<LLImageRaw> decodePng(std::string_view bytes, U32& used)
{
    constexpr std::array<unsigned char, 16> signature{137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82};
    if (bytes.size() < 24 || bytes.size() > maxPngBytes ||
        std::memcmp(bytes.data(), signature.data(), signature.size()) != 0) return {};
    const auto dimension = [&](size_t offset)
    {
        U32 result = 0;
        for (size_t i = offset; i < offset + 4; ++i) result = (result << 8) | U8(bytes[i]);
        return result;
    };
    const U32 width = dimension(16), height = dimension(20);
    if (!width || width > 2048 || !height || height > 2048) return {};
    const U32 texWidth = textureSide(width), texHeight = textureSide(height);
    used += texWidth * texHeight;
    if (used > maxPixels) return {};
    LLPointer<LLImagePNG> png = new LLImagePNG;
    auto* destination = png->allocateData(S32(bytes.size()));
    if (!destination) return {};
    std::memcpy(destination, bytes.data(), bytes.size());
    if (!png->updateData() || U32(png->getWidth()) != width || U32(png->getHeight()) != height) return {};
    LLPointer<LLImageRaw> raw = new LLImageRaw;
    if (!png->decode(raw.get(), 0.f) || (raw->getComponents() != 3 && raw->getComponents() != 4)) return {};
    if ((texWidth != width || texHeight != height) && !raw->scale(S32(texWidth), S32(texHeight))) return {};
    return raw;
}

Loaded readArtwork(const Entry& entry)
{
    Loaded result;
    U32 used = 0;
    for (size_t i = 0; i < artCount; ++i)
    {
        if (entry.artwork[i].empty()) continue;
        const auto file = entry.path / entry.artwork[i];
        std::error_code ec;
        if (!plain(entry.path.parent_path(), true) || !plain(entry.path, true) || !plain(file, false))
            return Loaded{false, {}};
        const auto size = fs::file_size(file, ec);
        if (ec || size < 24 || size > maxPngBytes) return Loaded{false, {}};
        llifstream input(file, std::ios::binary);
        std::string bytes(size_t(size), '\0');
        if (!input.read(bytes.data(), std::streamsize(size))) return Loaded{false, {}};
        result.artwork[i] = decodePng(bytes, used);
        if (!result.artwork[i]) return Loaded{false, {}};
    }
    return result;
}

Loaded shopArtwork(const Entry& entry, const LLSD& files)
{
    Loaded result;
    U32 used = 0;
    size_t total = 0;
    std::map<std::string, LLPointer<LLImageRaw>> byFile;
    for (size_t i = 0; i < artCount; ++i)
    {
        const auto& name = entry.artwork[i];
        if (name.empty()) continue;
        if (const auto existing = byFile.find(name); existing != byFile.end())
        {
            result.artwork[i] = existing->second;
            continue;
        }
        const auto file = files[name];
        const auto encoded = file.asString();
        total += encoded.size();
        if (!file.isString() || encoded.empty() || encoded.size() > (maxPngBytes * 4u + 2u) / 3u + 2u ||
            total > 12u * 1024u * 1024u) return Loaded{false, {}};
        result.artwork[i] = decodePng(LLBase64::decodeAsString(encoded), used);
        if (!result.artwork[i]) return Loaded{false, {}};
        byFile.emplace(name, result.artwork[i]);
    }
    return files.size() == S32(byFile.size()) ? result : Loaded{false, {}};
}

bool drawShared(AurexaGlass::PackSurface kind, const LLRect& box, F32 alpha)
{
    using Surface = AurexaGlass::PackSurface;
    const auto& d = selected.design;
    const bool window = kind == Surface::Window || kind == Surface::Panel;
    const auto art = window ? Art::Window :
        kind == Surface::Selected ? Art::Selected : kind == Surface::Hover ? Art::Hover :
        kind == Surface::Dock || kind == Surface::VerticalDock ? Art::Dock : Art::Button;
    if (box.getWidth() < 6 || box.getHeight() < 6 || selected.artwork[size_t(art)].empty()) return false;
    const F32 opacity = kind == Surface::Panel ? alpha * .86f : alpha;
    AurexaProfileDraw::silhouette(box, AurexaProfileDraw::Shape::Step, d.edge % opacity, d.edge % opacity, 7.f);
    LLRect inner(box);
    inner.stretch(-1);
    AurexaProfileDraw::silhouette(inner, AurexaProfileDraw::Shape::Step, d.raised % opacity, d.surface % opacity, 7.f);
    if (window || art == Art::Dock || inner.getWidth() < inner.getHeight() * 2 ||
        selected.artwork[size_t(Art::Drawer)].empty())
    {
        draw(art, inner, opacity, kind == Surface::VerticalDock);
        drawMotion(art, inner, motionPhase(), opacity, kind == Surface::VerticalDock);
    }
    else
    {
        draw(Art::Drawer, inner, opacity);
        drawMotion(Art::Drawer, inner, motionPhase(), opacity);
        const auto light = art == Art::Selected ? d.text : d.accent;
        gl_rect_2d(inner.mLeft + 4, inner.mBottom + 2, inner.mRight - 4, inner.mBottom + 1,
            light % (opacity * (art == Art::Selected ? .9f : art == Art::Hover ? .65f : .3f)));
    }
    return true;
}

void clearArtwork()
{
    ready = false;
    decoded = {};
    images = {};
    AurexaGlass::drawPackSurface = nullptr;
    ++serial;
}

void activate(const Entry& candidate, Loaded result)
{
    selected = candidate;
    decoded = std::move(result.artwork);
    images = {};
    ready = true;
    AurexaGlass::drawPackSurface = candidate.artwork[size_t(Art::Window)].empty() ? nullptr : drawShared;
    ++serial;
}

void load(const std::string& id)
{
    const auto found = entries.find(id);
    auto main = LL::WorkQueue::getInstance("mainloop"), worker = LL::WorkQueue::getInstance("General");
    const unsigned current = ++request;
    busy = false;
    failed = false;
    if (found == entries.end())
    {
        failed = !id.empty();
        clearArtwork();
        return;
    }
    if (!main || !worker)
    {
        failed = true;
        return;
    }
    const Entry candidate = found->second;
    busy = main->postTo(worker, [candidate] { return readArtwork(candidate); },
        [current, candidate](Loaded result)
        {
            if (current != request) return;
            busy = false;
            if (!result.valid)
            {
                failed = true;
                return; // Keep the last good theme if a replacement is corrupt.
            }
            activate(candidate, std::move(result));
        });
    if (!busy) failed = true;
}
}

std::string folder()
{
    return gDirUtilp->getExpandedFilename(LL_PATH_USER_SETTINGS, "aelo_hud_packs");
}

void scan()
{
    auto main = LL::WorkQueue::getInstance("mainloop"), worker = LL::WorkQueue::getInstance("General");
    if (scanning || !main || !worker) return;
    if (!scanned && !gSavedSettings.getString(setting).empty())
        requested = gSavedSettings.getString(setting);
    scanning = main->postTo(worker, [dir = path(folder())]
    {
        std::map<std::string, Entry> result;
        std::error_code ec;
        fs::create_directory(dir, ec);
        if (!plain(dir, true)) return result;
        size_t visited = 0;
        for (fs::directory_iterator it(dir, ec), end;
            !ec && it != end && visited++ < 512 && result.size() < catalogLimit; it.increment(ec))
        {
            if (!plain(it->path(), true)) continue;
            Entry entry;
            if (parse(it->path(), entry))
            {
                const auto id = entry.label.id;
                result.emplace(id, std::move(entry));
            }
        }
        return result;
    }, [](std::map<std::string, Entry> result)
    {
        scanned = true;
        scanning = false;
        entries = std::move(result);
        listings.clear();
        for (const auto& item : entries) listings.push_back(item.second.label);
        ++listSerial;
        if (!requested.starts_with(shopPrefix)) load(requested);
    });
}

bool loading() { return scanning || busy; }
unsigned catalogRevision() { return listSerial; }
const std::vector<Listing>& catalog() { return listings; }
const std::vector<ShopListing>& shopCatalog() { return shopListings; }
unsigned shopRevision() { return shopSerial; }
bool downloading() { return shopBusy || catalogBusy; }
bool canRemove() { return ready || busy || shopBusy || !gSavedSettings.getString(setting).empty(); }
bool downloaded(const std::string& id)
{
    if (shopAgent.isNull() || shopOrigin.empty() || !shopID(id)) return false;
    const LLSD library = gSavedPerAccountSettings.getLLSD(librarySetting);
    return library[shopOrigin][id].asBoolean();
}
std::string previewURL(const std::string& id)
{
    return shopOrigin.empty() || !shopID(id) ? std::string{} : shopOrigin + "/previews/" + id + ".png";
}
const std::string& selection() { return requested; }
std::string activeName() { return ready ? selected.label.name : std::string{}; }
std::string status()
{
    if (!shopMessage.empty()) return shopMessage;
    if (failed) return ready ? "Pack unavailable. Still using " + selected.label.name + "." :
        "Pack unavailable. Using your current theme.";
    if (ready) return "HUD: " + selected.label.name;
    return "Place a pack in user_settings/aelo_hud_packs, then refresh.";
}
void select(const std::string& id)
{
    if (!id.empty() && !entries.count(id)) return;
    ++shopRequest;
    shopBusy = false;
    restoreShop = false;
    restoreAttempted = false;
    shopMessage.clear();
    requested = id;
    gSavedSettings.setString(setting, id);
    if (id.empty())
    {
        ++request;
        busy = failed = false;
        clearArtwork();
        shopToken.clear();
        shopMessage = "Following your current theme.";
        ++listSerial;
    }
    else load(id);
}

void updateShop()
{
    const auto origin = AurexaShopAPI::endpoint();
    const auto agent = gAgent.getID(), session = gAgent.getSessionID();
    if (shopAgent == agent && shopSession == session && shopOrigin == origin) return;
    shopAgent = agent;
    shopSession = session;
    shopOrigin = origin;
    shopToken.clear();
    catalogToken.clear();
    catalogRequested = false;
    restoreToken.clear();
    restoreAttempted = false;
    nextShopCheck = 0.;
    shopBusy = catalogBusy = false;
    ++shopRequest;
    ++shopFetch;
    ++shopSerial;
    shopListings.clear();
    shopMessage.clear();
    const auto saved = gSavedSettings.getString(setting);
    restoreShop = saved.starts_with(shopPrefix);
    if (ready && selected.path.empty())
    {
        clearArtwork();
    }
    if (restoreShop) requested = saved;
}

void refreshShop()
{
    updateShop();
    if (catalogBusy || shopOrigin.empty() || shopAgent.isNull()) return;
    const auto origin = shopOrigin;
    const auto token = AurexaShopAccount::token();
    catalogToken = token;
    catalogRequested = true;
    const auto current = ++shopFetch;
    catalogBusy = true;
    if (!shopBusy) shopMessage.clear();
    AurexaShopAPI::request(origin, "/v1/hud-packs", token, LLSD(), [current, token](LLSD response)
    {
        updateShop();
        if (current != shopFetch) return;
        catalogBusy = false;
        if (token != AurexaShopAccount::token())
        {
            refreshShop();
            return;
        }
        if (!response["items"].isArray() || response["items"].size() > S32(catalogLimit))
        {
            if (!shopBusy) shopMessage = "Could not load the shop HUD packs.";
            return;
        }
        std::vector<ShopListing> next;
        for (const auto& row : llsd::inArray(response["items"]))
        {
            const auto id = row["id"].asString(), name = row["name"].asString();
            if (!shopID(id) || name.empty() || name.size() > 48 || !row["price"].isInteger() ||
                row["price"].asInteger() < 0 || row["price"].asInteger() > 100000) continue;
            next.push_back({id, name, row["price"].asInteger(), row["owned"].asBoolean()});
        }
        shopListings = std::move(next);
        ++shopSerial;
    });
}

void download(const std::string& id)
{
    updateShop();
    if (!shopID(id) || shopBusy || shopOrigin.empty() || shopAgent.isNull()) return;
    restoreShop = false;
    const auto current = ++shopRequest;
    const auto token = AurexaShopAccount::token();
    shopBusy = true;
    shopMessage = "Downloading HUD pack…";
    AurexaShopAPI::request(shopOrigin, "/v1/hud-packs/" + id + "?artwork=2", token, LLSD(), [current, id, token](LLSD response)
    {
        updateShop();
        if (current != shopRequest) return;
        const LLSD& value = response;
        Entry candidate;
        if (value["item"].asString() != id || !value["premium"].isBoolean() ||
            !parseManifest(value["manifest"], candidate) || listingID(candidate.label.id) != id ||
            !value["files"].isMap() || value["files"].size() > S32(artCount) ||
            (value["premium"].asBoolean() && token != AurexaShopAccount::token()))
        {
            shopBusy = false;
            shopMessage = value["error"].asString();
            if (shopMessage.empty()) shopMessage = "Could not download this HUD pack.";
            return;
        }
        auto main = LL::WorkQueue::getInstance("mainloop"), worker = LL::WorkQueue::getInstance("General");
        const bool premium = value["premium"].asBoolean();
        const auto files = value["files"];
        if (main && worker && main->postTo(worker, [candidate, files] { return shopArtwork(candidate, files); },
            [candidate, current, id, token, premium](Loaded result)
            {
                updateShop();
                if (current != shopRequest) return;
                shopBusy = false;
                if (!result.valid || (premium && token != AurexaShopAccount::token()))
                {
                    shopMessage = "Could not apply this HUD pack. Refresh and try again.";
                    return;
                }
                ++request;
                busy = false;
                failed = false;
                requested = std::string(shopPrefix) + id;
                gSavedSettings.setString(setting, requested);
                gSavedSettings.setBOOL("RPTopBarEnabled", true);
                activate(candidate, std::move(result));
                shopToken = premium ? token : std::string{};
                LLSD library = gSavedPerAccountSettings.getLLSD(librarySetting);
                if (library[shopOrigin].has(id) || library[shopOrigin].size() < S32(catalogLimit))
                {
                    library[shopOrigin][id] = true;
                    gSavedPerAccountSettings.setLLSD(librarySetting, library);
                }
                if (premium)
                    for (auto& listing : shopListings)
                        if (listing.id == id) listing.owned = true;
                ++shopSerial;
                shopMessage = "HUD: " + candidate.label.name;
                ++listSerial;
            })) return;
        shopBusy = false;
        shopMessage = "Could not prepare this HUD pack. Try again.";
    });
}

unsigned revision()
{
    if (const F64 now = LLFrameTimer::getElapsedSeconds(); now >= nextShopCheck)
    {
        updateShop();
        nextShopCheck = now + 1.;
        if (catalogRequested && !catalogBusy && catalogToken != AurexaShopAccount::token())
            refreshShop();
        const auto saved = gSavedSettings.getString(setting);
        if (saved.starts_with(shopPrefix) && !shopAgent.isNull())
        {
            const auto token = AurexaShopAccount::token();
            if (ready && selected.path.empty() && !shopToken.empty() && token != shopToken)
            {
                clearArtwork();
                shopToken.clear();
                restoreShop = true;
            }
            if (restoreShop && !shopBusy && !shopOrigin.empty() && (!restoreAttempted || restoreToken != token))
            {
                restoreAttempted = true;
                restoreToken = token;
                download(saved.substr(shopPrefix.size()));
                restoreShop = true; // Retry only if the shop connection changes.
            }
        }
    }
    if (!scanned && !scanning && !gSavedSettings.getString(setting).empty()) scan();
    return serial;
}
const Design* active() { return ready ? &selected.design : nullptr; }
bool arcadeCursor() { return ready && selected.label.id == "arcade_cabinet"; }

bool draw(Art role, const LLRect& box, F32 alpha, bool vertical)
{
    if (!ready || box.getWidth() < 1 || box.getHeight() < 1 || role == Art::Count) return false;
    const size_t index = size_t(role);
    auto& image = images[index];
    auto& raw = decoded[index];
    if (!image && raw)
    {
        auto texture = LLViewerTextureManager::getLocalTexture(raw.get(), false);
        if (texture && texture->hasGLTexture())
        {
            texture->setAddressMode(LLTexUnit::TAM_CLAMP);
            image = new LLUIImage(selected.artwork[index], LLPointer<LLTexture>(texture.get()));
            if (role == Art::Window)
                image->setScaleRegion(LLRectf(.06f, .88f, .94f, .08f));
        }
        raw = nullptr;
    }
    if (!image) return false;
    const auto tint = LLColor4::white % alpha;
    if (!vertical) image->draw(box, tint);
    else
    {
        gGL.pushMatrix();
        gGL.translatef(F32(box.mRight), F32(box.mBottom), 0.f);
        gGL.rotatef(90.f, 0.f, 0.f, 1.f);
        image->draw(0, 0, box.getHeight(), box.getWidth(), tint);
        gGL.popMatrix();
    }
    return true;
}

bool reduceDockMotion()
{
    static LLCachedControl<bool> reduced(gSavedSettings, "AurexaReducedMotion", false);
    static LLCachedControl<bool> overrideSystem(gSavedSettings, "AeloDockMotionOverride", false);
    return reduced || (AeloAppearance::tokens.reduceMotion && !overrideSystem) || !gFocusMgr.getAppHasFocus();
}

F32 motionPhase()
{
    static LLCachedControl<bool> motion(gSavedSettings, "AurexaPremiumMotion", true);
    if (!ready || selected.design.motion == Motion::None || !motion || reduceDockMotion()) return -1.f;
    return F32(std::fmod(LLFrameTimer::getElapsedSeconds(), F64(selected.design.period))) /
        F32(selected.design.period);
}

void drawMotion(Art role, const LLRect& box, F32 phase, F32 alpha, bool vertical, bool lightweight)
{
    if (!ready || phase < 0.f || alpha <= 0.f || box.getWidth() < 12 || box.getHeight() < 12) return;
    const auto& d = selected.design;
    if (role == Art::Wallpaper)
    {
        const S32 y = box.mTop - ll_round(F32(box.getHeight() - 1) * phase);
        gl_rect_2d(box.mLeft, y + 3, box.mRight, y - 3, d.accent % (alpha * .08f));
        gl_rect_2d(box.mLeft, y + 1, box.mRight, y - 1, d.accent % (alpha * .24f));
        return;
    }

    const bool longTrim = role == Art::Dock || role == Art::Compass ||
        role == Art::Drawer || role == Art::Window;
    const F32 length = F32(vertical ? box.getHeight() : box.getWidth());
    const F32 depth = F32(vertical ? box.getWidth() : box.getHeight());
    const F32 margin = llclamp(length * .13f, 3.f, 28.f);
    const F32 span = length - 2.f * margin;
    const F32 edge = llclamp(depth * .18f, 3.f, 10.f);
    const F32 trail = llclamp(span * .22f, 3.f, longTrim ? 48.f : 10.f);
    const LLColor4 alternate = arcadeCursor() ? LLColor4(.98f, .28f, .70f, 1.f) : d.text;
    const auto wave = [](F32 t) { return .5f - .5f * std::cos(t * 6.2831853f); };

    // Feathered quads keep the light sweep smooth between whole UI pixels.
    // Both dock orientations share the same math and use no extra textures.
    gGL.getTexUnit(0)->unbind(LLTexUnit::TT_TEXTURE);
    gGL.begin(LLRender::TRIANGLES);
    const auto vertex = [&](F32 along, F32 across, const LLColor4& color)
    {
        gGL.color4fv(color.mV);
        if (vertical) gGL.vertex2f(F32(box.mLeft) + across, F32(box.mBottom) + along);
        else gGL.vertex2f(F32(box.mLeft) + along, F32(box.mBottom) + across);
    };
    const auto band = [&](F32 start, F32 end, F32 across, F32 halfWidth, const LLColor4& from, const LLColor4& to)
    {
        vertex(start, across - halfWidth, from);
        vertex(end, across - halfWidth, to);
        vertex(end, across + halfWidth, to);
        vertex(start, across - halfWidth, from);
        vertex(end, across + halfWidth, to);
        vertex(start, across + halfWidth, from);
    };
    const auto sweep = [&](F32 p, F32 across, const LLColor4& color)
    {
        const F32 center = margin + p * span;
        const F32 strength = alpha * (.30f + .64f * wave(p));
        const F32 start = llmax(margin, center - trail), end = llmin(length - margin, center + trail);
        const F32 halfWidth = longTrim ? 1.6f : .9f;
        band(start, center, across, halfWidth, color % 0.f, color % strength);
        band(center, end, across, halfWidth, color % strength, color % 0.f);
    };
    if (d.motion == Motion::Embers)
    {
        for (int i = 0; i < (longTrim && !lightweight ? 4 : 2); ++i)
        {
            const F32 p = std::fmod(phase + .29f * F32(i), 1.f);
            const F32 x = margin + span * F32(i + 1) / 5.f;
            const auto color = d.accent % (alpha * wave(p));
            band(x - 1.5f, x + 1.5f, edge + p * 2.f, .9f, color, color);
        }
    }
    else
    {
        const F32 drift = d.motion == Motion::Ripple ? std::sin(phase * 6.2831853f) * 1.5f : 0.f;
        sweep(wave(phase), edge + drift, d.accent);
        if (!lightweight) sweep(1.f - wave(phase + .12f), depth - edge, alternate);
        if (longTrim && !lightweight && length >= 70.f)
            for (int i = 0; i < 5; ++i)
            {
                const F32 x = margin + span * F32(i + 1) / 6.f;
                const auto color = d.accent % (alpha * .72f * wave(phase - .11f * F32(i)));
                band(x - 2.f, x + 2.f, edge + 2.f, .85f, color, color);
            }
    }
    gGL.end();
    gGL.color4f(1.f, 1.f, 1.f, 1.f);
}

bool wallpaper(const LLRect& box, F32 alpha)
{
    if (!ready || selected.artwork[size_t(Art::Wallpaper)].empty() || box.isEmpty()) return false;
    const F32 width = F32(box.getWidth());
    const F32 height = F32(box.getHeight());
    const auto& image = images[size_t(Art::Wallpaper)];
    const auto& raw = decoded[size_t(Art::Wallpaper)];
    const F32 aspect = image ? F32(image->getWidth()) / llmax(1, image->getHeight()) :
        raw ? F32(raw->getWidth()) / llmax(1, raw->getHeight()) : 2.f;
    const S32 w = ll_round(llmax(width, height * aspect));
    const S32 h = ll_round(llmax(height, width / aspect));
    const LLLocalClipRect clip(box);
    const S32 x = box.getCenterX() - w / 2, y = box.getCenterY() - h / 2;
    if (!draw(Art::Wallpaper, LLRect(x, y + h, x + w, y), alpha)) return false;
    static LLCachedControl<bool> lowPower(gSavedSettings, "AurexaLoginLowPower", false);
    if (!lowPower) drawMotion(Art::Wallpaper, box, motionPhase(), alpha);
    return true;
}
}
