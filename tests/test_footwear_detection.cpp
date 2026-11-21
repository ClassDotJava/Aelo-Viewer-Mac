// SPDX-License-Identifier: LGPL-2.1-only
#include "../source/indra/newview/llaurexafootwear.h"
#include "../source/indra/newview/llaurexashoecontact.h"
#include <cassert>

using namespace AurexaFootwear;

Shape sole(std::size_t side, bool rigged, float base, float top, float heel, float shaft = 0.f)
{
    Shape shape;
    shape.rigged = rigged;
    shape.weighted[side] = rigged;
    shape.anchored[side] = !rigged;
    auto& points = shape.feet[side];
    for (int i = 0; i < 12; ++i)
    {
        const float cross = .02f * static_cast<float>(i) - .1f;
        points.push_back({.1f, cross, base});
        points.push_back({.1f, cross, heel});
        points.push_back({1.f, cross, base});
        points.push_back({1.f, cross, top});
        if (shaft > 0.f) points.push_back({.15f, cross, shaft});
    }
    return shape;
}

int main()
{
    for (bool rigged : {false, true})
    {
        Scan scan;
        scan.footLength = {.15f, .19f};
        scan.shapes.push_back(sole(0, rigged, -.28f, .05f, .51f));
        scan.shapes.push_back(sole(1, rigged, -.20f, .10f, .11f, 2.1f));
        const auto result = classify(scan);
        assert(result[0].kind == Kind::Heel && result[1].kind == Kind::Boot);
        assert(result[0].heel > .068f && result[0].heel < .070f);
        assert(result[1].shaft > .39f);
        assert(result[0].rigged == rigged && result[1].rigged == rigged);
        scan.footLength[0] = .08f;
        assert(classify(scan)[0].heel < result[0].heel);
        scan.shapes[0].outside = 1000;
        assert(classify(scan)[0].kind == Kind::Unknown);
        scan.partial = true;
        assert(classify(scan)[0].kind == Kind::Loading);
        assert(classify(scan)[1].kind == Kind::Boot);
        scan.systemShoes = true;
        assert(classify(scan)[0].kind == Kind::System);
    }

    Scan scan;
    scan.footLength = {.15f, .16f};
    scan.bareFeetVisible = true;
    assert(classify(scan)[0].kind == Kind::Barefoot);
    scan.shapes.push_back(sole(0, true, -.1f, 0.f, 0.f));
    assert(classify(scan)[0].kind == Kind::Sandal);
    scan.shapes[0] = sole(0, true, -.28f, .1f, .1f);
    assert(classify(scan)[0].kind == Kind::Sneaker);
    scan.shapes[0] = sole(0, true, -.1f, .09f, .12f);
    assert(classify(scan)[0].kind == Kind::Flat);
    scan.shapes[0].weighted[0] = false;
    scan.bareFeetVisible = false;
    assert(classify(scan)[0].kind == Kind::Unknown);
    assert(AurexaShoeContact::jointFoot("mToeLeft") == 0);
    assert(AurexaShoeContact::jointFoot("mAnkleRight") == 1);
}
