// [Doomerfall] The engine's part of the Doomerfall HUD (cards hud, questfaces), drawn by the mod (DoomerfallHud.zs).
// In:  DFB_FACES_SLOT, which Daggerfall rewrites whenever the face list of its own HUD changes (DoomerfallFaces.cs),
//      and DFB_HUD_ART_SLOT, the character's portrait, Daggerfall's compass strip and vital bars (DoomerfallHudArt.cs).
// Out: those pictures as textures (DoomerfallFace1-3, DDHUDPortrait, DDHUDCompass, DDHUDBar0-2); whether the mod's HUD replaces
//      Doom's status bar (DD_HudState), which also gives the view the whole screen; Doom's messages for the mod's
//      notification area (DD_HudTakeNotify).
// Daggerfall owns the list, its saves, and its loads. Doom keeps no faces of its own: it shows exactly what the newest
// slot version holds, so a face Daggerfall drops (or a load does not have) disappears here too.

#include <cstring>

#include "../../bridge/doomerfall_bridge.h"
#include "bitmap.h"
#include "d_player.h"
#include "doomstat.h"
#include "events.h"
#include "gamestate.h"
#include "printf.h"
#include "texturemanager.h"
#include "textures.h"
#include "vm.h"

void DD_BridgeLog(const char *text);
bool DD_BridgeUiActive();
bool DD_BridgeHasSession();
const int32_t *DD_BridgeSheet();
bool DD_ItemsRules();
void R_SetViewSize(int blocks);
EXTERN_CVAR(Int, screenblocks)
void DD_FaceTestFrame(dfb_session *session, int count, uint32_t version); // dd_facetest.cpp, test only

namespace
{
class DDFaceTexture : public FTexture
{
	TArray<uint8_t> image;

public:
	void SetPixels(const uint8_t *bgra, int width, int height)
	{
		FTexture::SetSize(width, height);
		image.Resize(width * height * 4);
		memcpy(image.Data(), bgra, image.Size());
	}

	FBitmap GetBgraBitmap(const PalEntry *, int *) override
	{
		return FBitmap(image.Data(), Width * 4, Width, Height);
	}
};

struct Face
{
	FGameTexture *texture;
	DDFaceTexture *pixels;
};

Face faces[DFB_FACES_MAX];
int faceCount;
uint32_t slotVersion;
TArray<uint8_t> slot;

Face &EnsureTexture(Face &face, const char *name)
{
	FGameTexture *found = TexMan.FindGameTexture(name, ETextureType::Override);
	if (!found || found != face.texture)
	{
		face.pixels = new DDFaceTexture;
		face.texture = MakeGameTexture(face.pixels, name, ETextureType::Override);
		face.texture->SetUpscaleFlag(false, true);
		TexMan.AddGameTexture(face.texture);
	}
	return face;
}

void SetPicture(Face &face, const char *name, const uint8_t *bgra, int width, int height)
{
	EnsureTexture(face, name);
	face.pixels->SetPixels(bgra, width, height);
	face.texture->SetSize(width, height);
	face.texture->CleanHardwareData();
}

Face artFaces[DFB_HUD_ART_KINDS]; // By DFB_HUD_ART_*
uint32_t artVersion;
bool hudReplaces; // The mod's HUD stands in for Doom's status bar.

// The character's portrait, the compass strip and the vital bars. They stay until Daggerfall writes others.
void RefreshArt(dfb_session *session)
{
	static const char *const names[DFB_HUD_ART_KINDS] = { "DDHUDPortrait", "DDHUDCompass", "DDHUDBar0", "DDHUDBar1", "DDHUDBar2" };
	if (dfb_bulk_version(session, DFB_HUD_ART_SLOT) == artVersion) return;
	slot.Resize(DFB_BULK_BYTES);
	uint32_t size = 0, version = 0;
	if (dfb_bulk_read(session, DFB_HUD_ART_SLOT, slot.Data(), slot.Size(), &size, &version) != DFB_GOT) return; // Busy: next frame.
	artVersion = version;
	dfb_hud_art head;
	if (size < sizeof(head)) return;
	memcpy(&head, slot.Data(), sizeof(head));
	if (head.format != DFB_HUD_ART_FORMAT_VERSION) return;
	uint32_t at = sizeof(head);
	for (uint32_t i = 0; i < head.count; i++)
	{
		dfb_hud_picture picture;
		if (size - at < sizeof(picture)) break;
		memcpy(&picture, slot.Data() + at, sizeof(picture));
		at += sizeof(picture);
		if (!picture.width || !picture.height || picture.width > 1024 || picture.height > 1024) break;
		const uint32_t bytes = picture.width * picture.height * 4;
		if (size - at < bytes) break;
		if (picture.kind < DFB_HUD_ART_KINDS) SetPicture(artFaces[picture.kind], names[picture.kind], slot.Data() + at, picture.width, picture.height);
		at += bytes;
	}
	char line[64];
	snprintf(line, sizeof(line), "hud: read art v%u, %u picture(s)", version, head.count);
	DD_BridgeLog(line);
}

// Only on a generated Daggerfall map in a bridge session with a valid character and the mod loaded: plain Doom keeps
// its own HUD.
void UpdateHudState()
{
	const bool now = DD_BridgeHasSession() && DD_ItemsRules() && DD_BridgeSheet() && PClass::FindClass("DoomerfallHud");
	if (now == hudReplaces) return;
	hudReplaces = now;
	R_SetViewSize(screenblocks); // The view takes the status bar's room, or gives it back.
	DD_BridgeLog(now ? "hud: Doomerfall HUD on" : "hud: Doomerfall HUD off");
}

// Takes the newest slot version. A version that does not parse clears the row, because Doom must never show a face
// Daggerfall no longer has.
void Refresh(dfb_session *session)
{
	if (dfb_bulk_version(session, DFB_FACES_SLOT) == slotVersion) return;
	slot.Resize(DFB_BULK_BYTES);
	uint32_t size = 0, version = 0;
	if (dfb_bulk_read(session, DFB_FACES_SLOT, slot.Data(), slot.Size(), &size, &version) != DFB_GOT) return; // Busy: next frame.
	slotVersion = version;
	faceCount = 0;
	dfb_faces head;
	if (size < sizeof(head)) return;
	memcpy(&head, slot.Data(), sizeof(head));
	if (head.format != DFB_FACES_FORMAT_VERSION || head.count > DFB_FACES_MAX) return;
	uint32_t at = sizeof(head);
	for (uint32_t i = 0; i < head.count; i++)
	{
		dfb_face face;
		if (size - at < sizeof(face)) break;
		memcpy(&face, slot.Data() + at, sizeof(face));
		at += sizeof(face);
		const uint32_t bytes = face.width * face.height * 4;
		if (!face.width || !face.height || face.width > DFB_FACE_MAX_SIDE || face.height > DFB_FACE_MAX_SIDE || size - at < bytes) break;
		static const char *const names[DFB_FACES_MAX] = { "DoomerfallFace1", "DoomerfallFace2", "DoomerfallFace3" };
		SetPicture(faces[faceCount], names[faceCount], slot.Data() + at, face.width, face.height);
		at += bytes;
		faceCount++;
	}
	char line[96];
	snprintf(line, sizeof(line), "faces: read v%u, %d face(s)", version, faceCount);
	DD_BridgeLog(line);
}
}

void DD_FacesFrame(dfb_session *session)
{
	if (!session) return;
	Refresh(session);
	RefreshArt(session);
	UpdateHudState();
	DD_FaceTestFrame(session, faceCount, slotVersion);
}

bool DD_HudReplaces() { return hudReplaces && DD_BridgeHasSession() && gamestate == GS_LEVEL; }

// Doom's message lines go to the mod's notification area instead of Doom's corner.
bool DD_HudTakeNotify(const char *text)
{
	if (!DD_HudReplaces()) return false;
	FString line = text;
	line.StripRight();
	FString name;
	name.Format("dfhud_doom:%s", line.GetChars());
	staticEventManager.Console(-1, name, 0, 0, 0, false, true);
	return true;
}

// 0: Doom's own HUD. 1: the mod draws its HUD. 2: it replaces Doom's but is hidden behind a Daggerfall menu.
DEFINE_ACTION_FUNCTION(AActor, DD_HudState)
{
	PARAM_PROLOGUE;
	ACTION_RETURN_INT(!DD_HudReplaces() ? 0 : DD_BridgeUiActive() ? 2 : 1);
}

DEFINE_ACTION_FUNCTION(AActor, DD_HudFaces)
{
	PARAM_PROLOGUE;
	ACTION_RETURN_INT(DD_BridgeHasSession() ? faceCount : 0);
}
