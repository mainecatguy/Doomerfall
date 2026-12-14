// [Doomerfall] Raw PNG pixels for the runtime material tint (dd_tint.cpp).
//
// The firing-frame method reads the colour of a sprite's fully transparent pixels: the Python reference loads each PNG
// with Pillow's convert('RGBA'), which keeps the palette or stored colour there, while UZDoom's bitmaps leave those
// pixels black. This decodes a sprite's PNG lump the way Pillow does (colour types 2, 3 and 6, the ones DRLA uses), so
// the firing frames get the same canvas as the reference.
#include <algorithm>
#include <cstring>
#include <vector>

#include "filesystem.h"
#include "m_png.h"

namespace
{
uint32_t Be32(const uint8_t *b) { return uint32_t(b[0]) << 24 | uint32_t(b[1]) << 16 | uint32_t(b[2]) << 8 | b[3]; }
}

static bool Decode(FileSys::FileReader &fr, int w, int h, std::vector<uint8_t> &rgba);

// RGBA (w*h*4) of the PNG in lump, as Pillow's convert('RGBA') gives it. False if the lump is not such a PNG of that size.
bool DD_TintRawPng(int lump, int w, int h, std::vector<uint8_t> &rgba)
{
	if (lump < 0) return false;
	FileSys::FileReader fr = fileSystem.OpenFileReader(lump);
	return Decode(fr, w, h, rgba);
}

// The same from the lump's bytes, read earlier on the game thread: safe on any thread (gunflash 04).
bool DD_TintPngBytes(const uint8_t *data, size_t n, int w, int h, std::vector<uint8_t> &rgba)
{
	FileSys::FileReader fr;
	return fr.OpenMemory(data, FileSys::FileReader::Size(n)) && Decode(fr, w, h, rgba);
}

static bool Decode(FileSys::FileReader &fr, int w, int h, std::vector<uint8_t> &rgba)
{
	uint8_t hd[13];
	if (fr.Read(hd, 8) != 8 || memcmp(hd, "\x89PNG\r\n\x1a\n", 8)) return false;
	int W = 0, H = 0, depth = 0, type = -1, interlace = 0, palN = 0;
	uint8_t pal[256][3] = {}, trns[256];
	memset(trns, 255, sizeof(trns));
	uint32_t key[3] = {};
	bool haveKey = false;
	uint32_t len = 0;
	for (;;)
	{
		if (fr.Read(hd, 8) != 8) return false;
		len = Be32(hd);
		const uint32_t id = Be32(hd + 4);
		long skip = long(len) + 4;	// data and CRC
		if (id == 0x49484452 && len >= 13)	// IHDR
		{
			if (fr.Read(hd, 13) != 13) return false;
			W = int(Be32(hd)); H = int(Be32(hd + 4)); depth = hd[8]; type = hd[9]; interlace = hd[12];
			skip -= 13;
		}
		else if (id == 0x504C5445)	// PLTE
		{
			palN = int(std::min<uint32_t>(len / 3, 256));
			if (fr.Read(pal, palN * 3) != palN * 3) return false;
			skip -= palN * 3;
		}
		else if (id == 0x74524E53)	// tRNS
		{
			if (type == 3)
			{
				const int n = int(std::min<uint32_t>(len, 256));
				if (fr.Read(trns, n) != n) return false;
				skip -= n;
			}
			else if (type == 2 && len >= 6)
			{
				if (fr.Read(hd, 6) != 6) return false;
				for (int k = 0; k < 3; k++) key[k] = uint32_t(hd[k * 2]) << 8 | hd[k * 2 + 1];
				haveKey = true;
				skip -= 6;
			}
		}
		else if (id == 0x49444154) break;	// IDAT: the reader stays at its data
		else if (id == 0x49454E44) return false;	// IEND before any IDAT
		fr.Seek(skip, FileSys::FileReader::SeekCur);
	}
	if (W != w || H != h || W <= 0 || H <= 0) return false;
	if (!(type == 3 || (depth == 8 && (type == 2 || type == 6)))) return false;
	const int bpp = type == 6 ? 4 : type == 2 ? 3 : 1;
	std::vector<uint8_t> px(size_t(W) * H * bpp);
	if (!M_ReadIDAT(fr, px.data(), W, H, W * bpp, uint8_t(depth), uint8_t(type), uint8_t(interlace), len)) return false;
	rgba.resize(size_t(W) * H * 4);
	for (size_t i = 0; i < size_t(W) * H; i++)
	{
		uint8_t *o = &rgba[i * 4];
		const uint8_t *p = &px[i * bpp];
		if (type == 3)
		{
			const int c = p[0];
			if (c < palN) { o[0] = pal[c][0]; o[1] = pal[c][1]; o[2] = pal[c][2]; }
			else o[0] = o[1] = o[2] = 0;
			o[3] = trns[c];
		}
		else
		{
			o[0] = p[0]; o[1] = p[1]; o[2] = p[2];
			o[3] = type == 6 ? p[3] : haveKey && p[0] == key[0] && p[1] == key[1] && p[2] == key[2] ? 0 : 255;
		}
	}
	return true;
}
