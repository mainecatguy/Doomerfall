// Where a touch spell lands (owner, 2026-12-09, gamedesign/decisions/20261206-crowd-spells-walls-and-choices-owner.md):
// on the monster the player touches, or right in front of the player. Touch reach is Doom's basic punch (A_Punch: the
// default melee range plus MELEEDELTA, 84 units), aimed as the punch aims. Every touch spell finds its point here.
class DoomerfallTouch play
{
	const Reach = DEFMELEERANGE + Actor.MELEEDELTA;

	// The touched monster's middle; with nothing in reach, the point at reach along the view (or where a wall or floor
	// stops it first).
	static Vector3 Center(PlayerPawn mo)
	{
		double z = mo.height / 2 + mo.AttackZOffset * (mo.player ? mo.player.crouchfactor : 1);
		FTranslatedLineTarget t;
		mo.AimLineAttack(mo.angle, Reach, t, 0., ALF_CHECK3D);
		let a = t.linetarget;
		if (a)
		{
			DDLog.Debug(String.Format("DFCC touch on %s tid %d dist %.0f", a.GetClassName(), a.tid, mo.Distance3D(a)));
			return a.pos + (0, 0, a.height / 2);
		}
		FLineTraceData data;
		mo.LineTrace(mo.angle, Reach, mo.pitch, TRF_THRUACTORS, z, 0, 0, data);
		double c = cos(mo.pitch);
		Vector3 dir = (c * cos(mo.angle), c * sin(mo.angle), -sin(mo.pitch));
		// A wall or floor hit stops just short of it, on the player's side, as a missile does (a point on a wall's line
		// may count as the far side's for the sight check in DoomerfallCrowdHold.Cast).
		Vector3 at = data.HitType != TRACE_HitNone ? data.HitLocation - dir * 2 : mo.Vec3Offset(dir.x * Reach, dir.y * Reach, z + dir.z * Reach);
		DDLog.Debug(String.Format("DFCC touch at reach %.0f,%.0f,%.0f dist %.0f hit %d", at.x, at.y, at.z, level.Vec3Diff(mo.pos + (0, 0, z), at).Length(), data.HitType));
		return at;
	}
}
