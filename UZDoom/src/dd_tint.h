#pragma once
// [Doomerfall] Material tint at run time (dd_tint.cpp). A DRLA gun made of a tinted Daggerfall material (Silver to
// Daedric) is drawn with tinted copies of its frames. Nothing changes for an actor that carries no DoomerfallGunMaterial
// token, so stock UZDoom and standard WADs never reach the tint.
#include <cstdint>
#include <vector>
#include "textureid.h"

class AActor;
class DPSprite;
struct player_t;

// The texture to draw for a world sprite: patch itself, a tinted copy, or an invalid id to hide the item for now.
FTextureID DD_TintWorldSprite(AActor *thing, FTextureID patch);
// The texture to draw for one of the player's weapon sprites. Waits for the gun's whole tinted set when needed.
FTextureID DD_TintWeaponSprite(DPSprite *psp, player_t *player, FTextureID patch);
// Daggerfall's answer to a floor gun's material question (DFB_KIND_GUN_MATERIAL): the material, or -1.
void DD_TintMaterialReply(uint32_t request, int material);
// The ready gun's loaded ammo tier from Daggerfall (DFB_KIND_AMMO_LOADED), or -1: shell and bullet guns fire its flash.
void DD_TintLoadedAmmo(int tier);
// A gun's pickup sprite in this material, BGRA, for Daggerfall's inventory art. False when the material is not tinted.
bool DD_TintPickupArt(AActor *pickupDefaults, int material, FTextureID frame, std::vector<uint32_t> &bgra, int &w, int &h);

// Test support (dd_tint_test.cpp): converts the set now and returns the worker's time for it in ms (-1 on failure);
// frames is the set's frame count. Pixels returns the tinted canvas of one source texture in that set (BGRA). With an
// ammo (ddflash::Ammo), the set is the gun in hand with that ammo loaded: material 1 is then the gun's own look, and a
// firing frame's pixels are its whole flash canvas (ddtint::CanvasW x CanvasH).
double DD_TintTestConvert(const char *cls, int material, int &frames, int ammo = -1);
const uint32_t *DD_TintTestPixels(const char *cls, int material, FTextureID src, int &w, int &h, int ammo = -1);
// Deletes a converted set (as eviction does). Whether the gun in hand would show the loaded ammo's flash.
void DD_TintTestFree(const char *cls, int material, int ammo = -1);
bool DD_TintTestTakesFlashes(const char *cls);
// Deletes every set of this gun class and unloads its prepared frames, layers and files (-ddflashtime). The class must exist.
void DD_TintTestForget(const char *cls);
// -ddflashtime: the parts of what the gun drawing holds (dd_tint.cpp, Held), and a converted set's textures.
void DD_TintTestMemory(size_t (&parts)[6]);
void DD_TintTestTextures(const char *cls, int material, int ammo, std::vector<FTextureID> &ids);
// The pre-shot frame the set pairs with this firing frame (invalid for a normal frame).
FTextureID DD_TintTestPre(const char *cls, int material, FTextureID src);
