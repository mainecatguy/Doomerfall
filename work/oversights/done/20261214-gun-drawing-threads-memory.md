# Gun drawing threads keep about 70 MB of canvases

Priority: low
Feature: Gun materials
From: notes/20261214-025804.md
Closed: 2026-12-14, by 02.opus.gun-memory.md in lane guncache

Each tint thread in `UZDoom/src/dd_tint.cpp` now keeps about 5 MB of canvases between sets (the reused `Shot`, scratch and lit-gun base, plus the frame canvas): about 70 MB with 14 threads. Not checked against a memory limit.
