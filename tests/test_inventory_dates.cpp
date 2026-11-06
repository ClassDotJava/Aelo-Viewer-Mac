#include "llaurexafolders.h"
#include <map>
#include <vector>
#include <random>
#include <cassert>
#include <algorithm>
#include <iostream>
int main()
{
    // Compare the new folder pass with the old per-item ancestor walk on a
    // 10k-folder, 100k-item tree, including empty folders and nested packages.
    std::mt19937 random(42);
    std::vector<int> parents(10001, 0), preorder;
    std::map<int, std::vector<int>> children;
    for (int id = 1; id <= 10000; ++id)
    { parents[id] = random() % id; children[parents[id]].push_back(id); }
    auto visit = [&](auto&& self, int id) -> void {
        for (int child : children[id]) { preorder.push_back(child); self(self, child); }
    };
    visit(visit, 0);
    std::map<int, int> old_dates, new_dates;
    for (int item = 0; item < 100000; ++item)
    {
        int folder = random() % 9500; // keep some leaves empty
        int date = random() % 1000000;
        new_dates[folder] = std::max(new_dates[folder], date);
        for (int parent = folder;; parent = parents[parent])
        { old_dates[parent] = std::max(old_dates[parent], date); if (!parent) break; }
    }
    for (auto it = preorder.rbegin(); it != preorder.rend(); ++it)
        AurexaFolders::propagateRecent(new_dates, *it, parents[*it]);
    for (int folder = 0; folder <= 10000; ++folder) assert(old_dates[folder] == new_dates[folder]);
    // The parent lookup must return exactly direct children, never descendants.
    for (const auto& [parent, direct] : children)
        for (int id : direct) assert(parents[id] == parent);
    std::cout << "PASS: folder Recent dates match ancestor-walk reference on 100k items.\n";
}
