# Changing text to upper or lower case isn't safe on more than one thread

Priority: medium
Feature: unknown
From: refinement/archive/gunflash-04-gpu.md

`FString::MakeUpper` and `MakeLower` (`UZDoom/src/common/utility/zstring.cpp`) use one shared buffer (through `MakeUTF8` in `utf8.cpp`), so two threads calling them at once can mix up each other's text. It caused the rare wrong Judge of the Dead frame on the gun drawing branch. The gun drawing threads no longer call them. Other code that runs off the game thread was not searched. Confidence high on the cause.
