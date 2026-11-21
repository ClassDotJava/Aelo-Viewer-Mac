"""Verify hysteresis and CPU-bound handling before testing on live scenes."""
import unittest

from test_roleplay_stickers_083 import policy


class RealismGovernor(unittest.TestCase):
    def test_sustained_gpu_pressure_and_recovery(self):
        policy(r'''
#include "llaelorealism.h"
#include <cassert>
#include <limits>

int main()
{
    AeloRealism::Governor governor;
    governor.reset(0.);
    double now = 0.;
    auto sample = [&governor, &now](int ticks, float gpu, float cpu)
    {
        int stage = 0;
        for (int i = 0; i < ticks; ++i)
        {
            now += .05;
            stage = governor.update(now, gpu, cpu, 60);
        }
        return stage;
    };
    assert(sample(140, 8.f, 33.f) == 0);
    assert(sample(33, 26.f, 8.f) == 0);
    assert(sample(300, 8.f, 8.f) == 0);
    assert(sample(130, 23.f, 8.f) == 1);
    assert(sample(70, 23.f, 8.f) == 1);
    assert(sample(170, 23.f, 8.f) == 3);
    assert(sample(130, 8.f, 20.f) == 3);
    governor.resetSamples(now);
    assert(sample(230, 8.f, 8.f) == 3);
    assert(sample(40, 8.f, 8.f) == 2);
    assert(sample(520, 8.f, 8.f) == 0);
    assert(governor.update(now + 10., std::numeric_limits<float>::quiet_NaN(), 8.f, 60) == 0);

    governor.reset(0.);
    int step = 0;
    for (int i = 1; i <= 150; ++i)
        step = governor.update(.05 * i, 24.f, 6.f, 60, AeloRealism::shadows);
    assert(step == 2);
    for (int i = 151; i <= 400; ++i)
        step = governor.update(.05 * i, 24.f, 6.f, 60, AeloRealism::shadows);
    assert(step == 2);

    governor.reset(0.);
    for (int i = 1; i <= 400; ++i)
        step = governor.update(.05 * i, 25.f, 24.f, 60);
    assert(step == 0);
}
''')


if __name__ == '__main__':
    unittest.main()
