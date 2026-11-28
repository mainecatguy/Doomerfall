// [Doomerfall] Log-only load timing for profiling (work/notes/20261128-113243.md). Off unless launched with
// +dd_loadtiming 1; then each timed step writes a "DDLOADTIME" line to stdout and the log (dd_log.h rules).
#pragma once

#include <cstdint>

class DStaticEventHandler;

// 0 when dd_loadtiming is off, so the matching end call does nothing.
uint64_t DD_LoadTimingStart();
// Logs the time since start when it is at least min_ms.
void DD_LoadTimingEnd(uint64_t start, const char *what, double min_ms = 0);
// Logs one event handler's WorldLoaded time, by class name.
void DD_LoadTimingHandler(uint64_t start, DStaticEventHandler *handler);
