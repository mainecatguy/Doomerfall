# On OpenGL, the game may crash at startup when the graphics card is out of memory

Priority: low
Feature: none
From: notes/20261214-110911.md

The 2026-11-28 OpenGL crash with DRLA no longer happens, even with the same build. Its likely cause, not proven: the graphics card was out of memory that day, and
UZDoom doesn't check for that. `GLBuffer::SetData` (`UZDoom/src/common/rendering/gl/gl_buffers.cpp`) asks for memory and never checks that it got any, and
`FFlatVertexBuffer::Copy` writes to it at once. A fix would only turn the crash into an error message. This is unchanged UZDoom code.

Not tested: playing on OpenGL by hand (moving, firing, looking at the picture). Only loading maps and letting them run was.

Confidence: high that the check is missing, low to medium that it caused the crash.
