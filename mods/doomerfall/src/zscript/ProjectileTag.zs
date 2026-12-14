// Projectile tagging: which gun fired a shot, and with what. Self-contained and game-neutral, so any mod can take this
// one file: it names nothing outside stock UZDoom ZScript except two engine functions, Actor.GetSpawnParentSerial and
// Actor.GetSpawnSerial (UZDoom/src/playsim/p_spawnparent.cpp, which records which actor's action spawned which).
//
// Every projectile a player's gun fires gets a ProjectileTag in its inventory: the shooter, the gun, the gun's
// material, the ammo type and its material, the tic it was fired. Everything the shot spawns (its explosion actors,
// fragments, penetrating follow-up shots, and their own spawns in turn) gets a copy of the same tag, generation + 1. A
// rocket fired before a weapon switch keeps its launcher. Nothing is guessed from distance or timing: a tag is only
// ever passed from the exact actor the engine names as the spawner.
//
//   fired    spawned by the player's own action (a weapon state) while the gun fires: a projectile is the held gun's
//            shot (generation 0).
//   carrier  a puff, or any other non-projectile the player's action spawns while the gun fires (a launcher's helper
//            actor, recoil effects): not a shot itself (Tag and Find ignore it), it only passes the gun on to what it
//            spawns, whose projectiles are then generation 0 of that gun.
//   child    spawned by a tagged actor (alive, or destroyed this tic): copies its tag.
// The engine names no parent for blood or for anything spawned inside damage processing (an event handler's splash on
// a hit), so those are never a shot's child. Monsters, players and inventory items are never tagged.
//
// Use: register ProjectileTagger as a static event handler (MAPINFO GameInfo AddEventHandlers). Read a shot's tag with
// ProjectileTag.Of(actor), or the gun behind a hit with ProjectileTagger.Find. A mod that wants other facts on the tag
// (or a different rule for when the player fires) derives from ProjectileTagRules; the tagger uses the most derived
// rules class it finds, and the tag class those rules name. The tag is an inventory item, so Doom's saves keep it.
class ProjectileTag : Inventory
{
	Actor shooter;              // the player's body
	class<Weapon> gun;          // the gun that fired the shot
	Name gunMaterial;           // the gun's material when it fired ('None' when the game has none)
	class<Inventory> ammoType;  // the ammo it fired (by default the gun's AmmoType1)
	Name ammoMaterial;          // the ammo's material ('None' when the game has none)
	int fireTic;                // level.maptime of the shot
	int generation;             // 0: fired by the gun; 1: spawned by that shot; and so on
	bool carrier;               // not a shot: a puff or a gun's helper actor that only passes the gun on to its spawns
	transient int serial;       // the owner's spawn serial, its key in ProjectileTagger's lookup

	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}
	States { Spawn: TNT1 A -1; Stop; }

	clearscope static ProjectileTag Of(Actor a)
	{
		return a ? ProjectileTag(a.FindInventory("ProjectileTag", true)) : null;
	}

	// A copy of a parent's tag, one generation on. A derived tag copies its own fields too.
	virtual void CopyFrom(ProjectileTag t)
	{
		shooter = t.shooter;
		gun = t.gun;
		gunMaterial = t.gunMaterial;
		ammoType = t.ammoType;
		ammoMaterial = t.ammoMaterial;
		fireTic = t.fireTic;
		generation = t.generation + 1;
	}
}

// What a mod may change. The tagger makes one of the most derived class it finds (ProjectileTagger.Rules).
class ProjectileTagRules play
{
	// The class of every new tag: a mod's own ProjectileTag subclass for extra facts.
	virtual class<ProjectileTag> TagClass() { return "ProjectileTag"; }

	// Whether to tag anything now.
	virtual bool Enabled() { return true; }

	// The held gun is firing (trigger down, or the gun mid-fire).
	virtual bool Firing(PlayerInfo p)
	{
		return p.ReadyWeapon && (p.attackdown || ((p.cmd.buttons | p.oldbuttons) & (BT_ATTACK | BT_ALTATTACK))
			|| !(p.WeaponState & WF_WEAPONREADY));
	}

	// Fills a new generation-0 tag for gun w; shooter, gun, fireTic and generation are set already.
	virtual void Describe(ProjectileTag tag, Weapon w)
	{
		tag.ammoType = w.AmmoType1;
	}

	// Called for every new tag (for a mod's log). how: "fired", "child" or "carried".
	virtual void Tagged(Actor m, ProjectileTag tag, String how) {}
}

class ProjectileTagBucket play { Array<ProjectileTag> tags; }

class ProjectileTagger : StaticEventHandler
{
	// Tagged actors alive now, and tags of tagged actors destroyed this tic (detached from them so they outlive them,
	// for whatever the actor spawned as it died). Both rebuilt after a save loads.
	Array<Actor> tagged;
	Array<ProjectileTag> fallen;
	// Every live and fallen tag, by its owner's spawn serial.
	const BucketCount = 256;
	Array<ProjectileTagBucket> buckets;
	ProjectileTagRules ruleSet;

	static ProjectileTagger Get()
	{
		return ProjectileTagger(StaticEventHandler.Find("ProjectileTagger"));
	}

	// The rules: an instance of the most derived ProjectileTagRules class loaded.
	ProjectileTagRules Rules()
	{
		if (ruleSet) return ruleSet;
		class<ProjectileTagRules> pick = "ProjectileTagRules";
		for (int i = 0; i < AllClasses.Size(); i++)
		{
			let c = (class<ProjectileTagRules>)(AllClasses[i]);
			if (!c || c == pick) continue;
			// Take c if it derives from the current pick (so the most derived class wins).
			for (class<Object> up = c.GetParentClass(); up; up = up.GetParentClass())
				if (up == pick) { pick = c; break; }
		}
		ruleSet = ProjectileTagRules(new(pick));
		return ruleSet;
	}

	private ProjectileTagBucket BucketOf(int serial)
	{
		if (buckets.Size() != BucketCount)
		{
			buckets.Clear();
			for (int i = 0; i < BucketCount; i++) buckets.Push(new("ProjectileTagBucket"));
		}
		return buckets[serial & (BucketCount - 1)];
	}

	private ProjectileTag BySerial(int serial)
	{
		let b = BucketOf(serial);
		for (int i = b.tags.Size() - 1; i >= 0; i--)
		{
			let t = b.tags[i];
			if (!t) b.tags.Delete(i);
			else if (t.serial == serial) return t;
		}
		return null;
	}

	private void ClearSerials()
	{
		for (int i = 0; i < buckets.Size(); i++) buckets[i].tags.Clear();
	}

	// The gun behind damage this player deals through this inflictor. For a shot: its tag and gun. For a bullet's puff
	// (hitscan lands in the tic it is fired): the held gun, with no tag. False when neither applies (a barrel, a
	// monster's shot, a projectile nobody fired).
	static bool Find(Actor player, Actor inflictor, out class<Weapon> gun, out ProjectileTag tag)
	{
		gun = null;
		tag = null;
		if (!player || !player.player || !inflictor) return false;
		if (inflictor.bIsPuff)
		{
			let w = player.player.ReadyWeapon;
			if (!w) return false;
			gun = w.GetClass();
			return true;
		}
		if (inflictor == player) tag = Exploding(player); // a BFG ball's spray hits with the player as inflictor
		else
		{
			tag = ProjectileTag.Of(inflictor);
			// A shot that hit at point blank deals its damage inside the firing action, before its spawn event.
			if (!tag && inflictor.GetAge() == 0) tag = Tag(inflictor);
		}
		if (!tag || tag.carrier || tag.shooter != player) { tag = null; return false; }
		gun = tag.gun;
		return true;
	}

	// A_BFGSpray (and mods' sprays like it) damages with the player's body as the inflictor, from inside the ball's
	// death frame. The ball is the player's tagged projectile that has exploded (no longer a missile) and entered its
	// current frame this tic.
	private static ProjectileTag Exploding(Actor player)
	{
		let h = Get();
		if (!h) return null;
		for (int i = 0; i < h.tagged.Size(); i++)
		{
			let a = h.tagged[i];
			if (!a || a.bMissile || !a.default.bMissile || !a.CurState || a.tics != a.CurState.Tics) continue;
			let t = ProjectileTag.Of(a);
			if (t && !t.carrier && t.shooter == player) return t;
		}
		return null;
	}

	// The tag of a newly spawned actor, tagging it first if a rule above fits. Safe to call more than once. A carrier
	// is not a shot: null for it.
	static ProjectileTag Tag(Actor m)
	{
		if (!m) return null;
		let have = ProjectileTag.Of(m);
		if (have) return have.carrier ? null : have;
		if (m.bIsMonster || m.player || m is "Inventory") return null;
		let h = Get();
		if (!h || !h.Rules().Enabled()) return null;
		let t = h.Classify(m);
		return t && !t.carrier ? t : null;
	}

	// For a script that fires a shot on a gun's behalf outside any weapon action (an event handler, a deferred
	// script): tags shot as the shooter's held gun's shot (generation 0), unless it is tagged already. The engine names
	// no spawn parent for such a shot, so without this call it stays untagged.
	static ProjectileTag TagFired(Actor shot, Actor shooter)
	{
		if (!shot || !shooter || !shooter.player || shot.bIsMonster || shot.player || shot is "Inventory") return null;
		let have = ProjectileTag.Of(shot);
		if (have) return have.carrier ? null : have;
		let h = Get();
		if (!h || !h.Rules().Enabled()) return null;
		return h.NewTag(shot, null, shot.bIsPuff, "fired", 0, shooter); // a puff is a carrier, as in Classify
	}

	// The body of the player with this spawn serial, or null.
	private static Actor PlayerBySerial(int serial)
	{
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || !players[i].mo) continue;
			if (players[i].mo.GetSpawnSerial() == serial) return players[i].mo;
		}
		return null;
	}

	private ProjectileTag Classify(Actor m)
	{
		int from = m.GetSpawnParentSerial();
		if (!from) return null;
		// Spawned by a tagged shot or a carrier (live, or destroyed this tic): m is its child, whatever m's target is.
		// A puff stays a carrier; anything else becomes a real shot.
		let src = BySerial(from);
		if (src && src.shooter) return NewTag(m, src, m.bIsPuff, src.carrier ? "carried" : "child");

		// Spawned by a player's own action while the gun fires.
		let pmo = PlayerBySerial(from);
		if (!pmo || !Rules().Firing(pmo.player)) return null;
		if (m.bIsPuff) return NewTag(m, null, true, "fired", 0, pmo);
		// A projectile (one that hit at point blank has already exploded and lost its MISSILE flag, so its class
		// default counts) is the held gun's shot.
		if (m.bMissile || m.default.bMissile) return NewTag(m, null, false, "fired", 0, pmo);
		// Anything else is the gun's helper: it carries the held gun, so whatever it fires is that gun's shot
		// (generation 0).
		return NewTag(m, null, true, "fired", -1, pmo);
	}

	// Tags m: a copy of parent's tag (generation + 1), or with no parent the held gun of shooter (generation gen).
	private ProjectileTag NewTag(Actor m, ProjectileTag parent, bool carrier, String how, int gen = 0, Actor shooter = null)
	{
		Weapon w = null;
		if (!parent)
		{
			w = shooter.player.ReadyWeapon;
			if (!w) return null;
		}
		let tag = ProjectileTag(Actor.Spawn(Rules().TagClass()));
		if (!tag) return null;
		if (!parent)
		{
			tag.shooter = shooter;
			tag.gun = w.GetClass();
			tag.fireTic = level.maptime;
			tag.generation = gen;
			ruleSet.Describe(tag, w);
		}
		else
		{
			tag.CopyFrom(parent);
			if (tag.generation == 0) tag.fireTic = level.maptime; // fired through a helper: fired now
		}
		tag.carrier = carrier;
		tag.AttachToOwner(m);
		tag.serial = m.GetSpawnSerial();
		BucketOf(tag.serial).tags.Push(tag);
		tagged.Push(m);
		ruleSet.Tagged(m, tag, how);
		return tag;
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		Tag(e.Thing);
	}

	override void WorldThingDestroyed(WorldEvent e)
	{
		let a = e.Thing;
		if (!a || a is "Inventory") return;
		let t = ProjectileTag.Of(a);
		if (!t && a.GetAge() == 0) // gone before its spawn event (point blank, or into a wall)
		{
			Tag(a);
			t = ProjectileTag.Of(a);
		}
		if (!t) return;
		// Keep the tag (not the dying actor) until the next tic, for whatever the actor spawned as it died.
		a.RemoveInventory(t);
		t.SetXYZ(a.pos);
		fallen.Push(t);
	}

	override void WorldTick()
	{
		for (int i = 0; i < fallen.Size(); i++)
		{
			let t = fallen[i];
			if (!t) continue;
			let b = BucketOf(t.serial);
			int at = b.tags.Find(t);
			if (at < b.tags.Size()) b.tags.Delete(at);
			t.Destroy();
		}
		fallen.Clear();
		for (int i = tagged.Size() - 1; i >= 0; i--) if (!tagged[i]) tagged.Delete(i);
	}

	override void WorldLoaded(WorldEvent e)
	{
		tagged.Clear();
		fallen.Clear();
		ClearSerials();
		let it = ThinkerIterator.Create("ProjectileTag", Thinker.STAT_INVENTORY);
		ProjectileTag t;
		while (t = ProjectileTag(it.Next()))
		{
			if (!t.owner) { t.Destroy(); continue; } // a dead shot's tag saved mid-tic
			tagged.Push(t.owner);
			t.serial = t.owner.GetSpawnSerial(); // serials are not saved: a new one
			BucketOf(t.serial).tags.Push(t);
		}
	}

	override void WorldUnloaded(WorldEvent e)
	{
		tagged.Clear();
		fallen.Clear();
		ClearSerials();
	}
}
