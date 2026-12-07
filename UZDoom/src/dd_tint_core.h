#pragma once
// [Doomerfall] Material tint F14 pixel maths (dd_tint_core.cpp). No engine types.
#include <cstdint>

namespace ddtint
{
enum { Silver, Elven, Dwarven, Mithril, Adamantium, Ebony, Orcish, Daedric, NMAT };	// Daggerfall material - 2
extern const char *const Names[NMAT];
// Builds the lookup tables once; false if the byte table disagrees with the sRGB formula.
bool Init();
// in/out: RGBA8, W*H*4. Returns false when nothing was tinted (out = in). Each calling thread keeps its own buffers.
bool Tint(const uint8_t *in, int W, int H, int mat, uint8_t *out);
}
