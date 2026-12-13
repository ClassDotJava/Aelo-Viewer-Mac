#include "llaeloframepolicy.h"
#include "llrphudlayout.h"

#include <cassert>
#include <string>

int main()
{
    using namespace AeloFramePolicy;
    Axis slim, wide;
    assert(sliceAxis(88, 12, 100, 128, 7, 11, slim));
    assert(sliceAxis(516, 24, 540, 128, 7, 11, wide));
    assert(slim.source == wide.source);
    assert(slim.destination[1] - slim.destination[0] == wide.destination[1] - wide.destination[0]);
    assert(slim.destination[3] - slim.destination[2] == wide.destination[3] - wide.destination[2]);
    assert(!sliceAxis(18, 0, 18, 128, 7, 11, slim));

    const std::string id = "31007a55-5267-4f9f-a4b0-cf94d35d85fe";
    const std::string line = id + " appeared in this region.";
    assert(containsID(line));
    assert(!containsID(systemDisplay(line)));
    assert(systemDisplay(line) == "Unknown appeared in this region.");
    assert(systemDisplay("At 6:30") == "At 6:30");
    const std::string action = "secondlife:///app/agent/" + id + "/about";
    assert(systemDisplay(action, true) == action);
    assert(!containsID(systemDisplay(action)));

    using namespace RPHudLayout;
    constexpr Bounds safe{8, 8, 1912, 1072};
    constexpr Bounds leftRail{8, 68, 57, 990};
    constexpr Bounds bottomDock{640, 8, 1290, 66};
    constexpr Bounds gauges{1843, 720, 1912, 1072};
    constexpr Bounds compass{786, 994, 1150, 1080};
    constexpr std::array obstacles{leftRail, bottomDock, gauges, compass};
    for (const Bounds target : {Bounds{8, 270, 57, 308}, Bounds{722, 8, 762, 54},
                                 Bounds{1864, 1006, 1912, 1054}})
    {
        const auto box = noticeBubble(safe, target, 186, 24, obstacles);
        assert(safe.contains(box) && box.width() == 186);
        for (const auto& obstacle : obstacles) assert(!box.overlaps(obstacle));
    }
    assert(noticeBubble(Bounds{0, 0, 24, 24}, leftRail, 30, 20, obstacles).width() == 0);
}
