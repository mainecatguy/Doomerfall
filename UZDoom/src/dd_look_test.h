#pragma once
// [Doomerfall] Test only: -ddlooktest <actors> (dd_look_test.cpp). Does nothing without the flag.
// Once the first label tic runs, fills the level with that many extra actors (a fifth of them Inventory items, a fifth
// dead monsters, the rest decorations), then logs the average and worst look work per tic every 200 tics.
#include <stdint.h>

struct DDLookProbe
{
	int64_t startNs = 0;
	bool on;
	DDLookProbe();
	~DDLookProbe();
};
