// Extracted from Second Life llstring.h (LGPL-2.1-only).
// Copyright Linden Research, Inc. Source commit:
// 71fb6fddbdae0e10ecdef183f5e0120f62a50e4e
#pragma once
#include <string>
class LLStringExplicit : public std::string
{
public:
    explicit LLStringExplicit(const char* s) : std::string(s) {}
    LLStringExplicit(const std::string& s) : std::string(s) {}
    LLStringExplicit(const std::string& s, size_type pos, size_type n = std::string::npos) : std::string(s, pos, n) {}
};
