// Gunflash 04: the cost floor of drawing gun frames on the graphics card. A GPU version must send each firing frame's
// inputs to the card and read the redrawn frame back (the game reads it as CPU pixels, DDTintTexture::GetBgraBitmap).
// This times only that traffic, with no work done on the card: for `frames` 640x480 RGBA canvases, upload `inputs`
// canvases each (glTexSubImage2D) and read one back (glGetTexImage), glFinish per frame as a waiting game thread would.
// OpenGL 1.1 calls only (every driver). Opens a hidden window: run through quiet_run.py.
// Build: cl /O2 /EHsc gpu_roundtrip.cpp opengl32.lib user32.lib gdi32.lib
// usage: gpu_roundtrip [frames=106] [inputs=3] [repeats=5]
#define NOMINMAX
#include <windows.h>
#include <GL/gl.h>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <vector>

int main(int argc, char **argv)
{
	const int frames = argc > 1 ? atoi(argv[1]) : 106, inputs = argc > 2 ? atoi(argv[2]) : 3, repeats = argc > 3 ? atoi(argv[3]) : 5;
	const int W = 640, H = 480;
	WNDCLASSA wc{}; wc.lpfnWndProc = DefWindowProcA; wc.hInstance = GetModuleHandle(nullptr); wc.lpszClassName = "rt";
	RegisterClassA(&wc);
	HWND wnd = CreateWindowA("rt", "rt", WS_OVERLAPPEDWINDOW, 0, 0, 64, 64, nullptr, nullptr, wc.hInstance, nullptr);
	HDC dc = GetDC(wnd);
	PIXELFORMATDESCRIPTOR pfd{sizeof pfd, 1, PFD_DRAW_TO_WINDOW | PFD_SUPPORT_OPENGL | PFD_DOUBLEBUFFER, PFD_TYPE_RGBA, 32};
	SetPixelFormat(dc, ChoosePixelFormat(dc, &pfd), &pfd);
	HGLRC rc = wglCreateContext(dc);
	if (!rc || !wglMakeCurrent(dc, rc)) { printf("GPURT no GL context\n"); return 1; }
	printf("GPURT renderer: %s | %s\n", (const char *)glGetString(GL_RENDERER), (const char *)glGetString(GL_VERSION));
	std::vector<GLuint> tex(inputs + 1);
	glGenTextures(GLsizei(tex.size()), tex.data());
	std::vector<uint8_t> src(size_t(W) * H * 4), back(src.size());
	for (size_t i = 0; i < src.size(); i++) src[i] = uint8_t(i * 2654435761u >> 24);
	for (GLuint t : tex) { glBindTexture(GL_TEXTURE_2D, t); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, W, H, 0, GL_RGBA, GL_UNSIGNED_BYTE, src.data()); }
	glFinish();
	for (int r = 0; r < repeats; r++)
	{
		double worst = 0;
		const auto t0 = std::chrono::steady_clock::now();
		for (int f = 0; f < frames; f++)
		{
			const auto f0 = std::chrono::steady_clock::now();
			for (int k = 0; k < inputs; k++) { glBindTexture(GL_TEXTURE_2D, tex[k]); glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, src.data()); }
			glBindTexture(GL_TEXTURE_2D, tex[inputs]);
			glGetTexImage(GL_TEXTURE_2D, 0, GL_RGBA, GL_UNSIGNED_BYTE, back.data());
			glFinish();
			worst = std::max(worst, std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - f0).count());
		}
		const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
		printf("GPURT repeat %d: %d frames x (%d up + 1 back) = %.1f ms, %.3f ms per frame, worst frame %.3f ms\n", r, frames, inputs, ms, ms / frames, worst);
	}
	wglMakeCurrent(nullptr, nullptr); wglDeleteContext(rc); ReleaseDC(wnd, dc); DestroyWindow(wnd);
	return 0;
}
