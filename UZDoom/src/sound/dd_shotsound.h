#pragma once
// [Doomerfall] The loaded ammo's change to the player's shot sound (dd_shotsound.cpp).

class AActor;

// Around one actor sound start: while it lives, the sound gets the shot's volume, pitch, bass and treble if the actor
// fired a toned shot this tic.
struct DDShotToneScope
{
	bool set = false;
	explicit DDShotToneScope(AActor *actor);
	~DDShotToneScope();
};
