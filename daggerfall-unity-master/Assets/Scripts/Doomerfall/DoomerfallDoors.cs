// Doomerfall: Daggerfall's side of locked dungeon doors (bridge kinds DFB_KIND_DOOR_*). Runs only in a bridge session.
//
// Doom owns each live lock on the current map and runs Daggerfall's door order (door_objects.zs). Daggerfall owns the
// rules and the player: Doom asks here when the player uses a locked door, with the door's lock value, and this class
// answers with Daggerfall's chance (the minigame starts) or a refusal message (no picks, magically held). The
// minigame's result comes back for Daggerfall's bookkeeping (skill tally, broken pick, message).
//
// Doom starts each door at the converted map's starting lock. Every lock change since (picks, levers, relocks) is kept
// in the location record's door fact, which Doom reports on leaving and saving (door_objects.zs DFDoorHandler.Distill)
// and DoomerfallLocations keeps and saves. A saved game restores Doom's own live locks.

using System;
using DaggerfallWorkshop.Game.Serialization;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallDoors : MonoBehaviour
    {
        // Castle Daggerfall's magically held foyer doors (DaggerfallAction.CastleDaggerfallMagicDoorsSpecialOpenHack).
        const int CastleDaggerfallMapId = 1291010263;
        static readonly ulong[] CastleFoyerDoors = { 29331574, 29331622 };

        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        DoomerfallInfo info;
        ulong pickDoor; // the door the minigame runs on; only its result is accepted
        bool pickBuilding; // pickDoor is a building (DFB_DOOR_BUILDING), not a dungeon door

        internal void Init(DoomerfallBridge owner, DoomerfallPositionSync positionSync, DoomerfallInfo infoSender)
        {
            bridge = owner;
            sync = positionSync;
            info = infoSender;
            DaggerfallWorkshop.Game.Utility.StartGameBehaviour.OnStartGame += OnStartGame;
        }

        void OnDestroy()
        {
            DaggerfallWorkshop.Game.Utility.StartGameBehaviour.OnStartGame -= OnStartGame;
        }

        bool InGame
        {
            get { return !sync.LoadRunning && GameManager.HasInstance && sync.InGame; }
        }

        // Use on a shut door whose live lock (in Doom) is lockValue, or Doom asking to enter a building (DFB_DOOR_BUILDING).
        internal void OnUse(ulong id, uint lockValue, uint kind)
        {
            if (kind == Dfb.DOOR_BUILDING)
            {
                OnBuilding(id);
                return;
            }
            if (!InGame)
                return;
            int lockAt = (int)lockValue;
            int picks = DoomerfallLockpick.Count(GameManager.Instance.PlayerEntity.Items);
            bridge.LogLine(string.Format("doors: use {0} lock {1} picks {2}", id, lockAt, picks));
            if (lockAt <= 0)
                return;
            if (lockAt >= 20) // magically held: cannot be picked
            {
                Text(DoomerfallLocks.Label(lockAt));
                if (CastleFoyerOpens(id) || DoomerfallHeldDoorTest.Opens)   // Test only: -dfheldopenstest
                    Send(id, Dfb.DOOR_OPEN, 0, 0, picks);
                return;
            }
            if (picks <= 0)
            {
                Text(DoomerfallLocks.Label(lockAt)); // card 01: the locked message only
                return;
            }
            pickDoor = id;
            pickBuilding = false;
            Send(id, Dfb.DOOR_PICK, 0, DoomerfallLocks.Chance(lockAt), picks, Dfb.DOOR_DUNGEON, DoomerfallLocks.Targets(lockAt, false));
        }

        // Daggerfall Unity lets a player who teleported into Castle Daggerfall open its magically held foyer doors, so
        // they cannot be shut in the throne room. The player still sees the magically held message, then the door opens.
        static bool CastleFoyerOpens(ulong id)
        {
            PlayerEnterExit enterExit = GameManager.Instance.PlayerEnterExit;
            return enterExit.PlayerTeleportedIntoDungeon && enterExit.IsPlayerInsideDungeon &&
                GameManager.Instance.PlayerGPS.CurrentLocation.MapTableData.MapId == CastleDaggerfallMapId &&
                Array.IndexOf(CastleFoyerDoors, id) >= 0;
        }

        // The minigame's result for the door named in the last DFB_DOOR_PICK. A cancel costs nothing. Doom opens the door
        // itself on a hit, so Daggerfall only does its bookkeeping; the door's new lock reaches the location record.
        internal void OnLockpick(ulong id, uint result, uint kind)
        {
            bool building = kind == Dfb.DOOR_BUILDING;
            if (id != pickDoor || pickDoor == 0 || building != pickBuilding)
            {
                bridge.LogLine(string.Format("doors: ignored lockpick result {0} for {1} (expected {2})", result, id, pickDoor));
                if (building)
                    Send(id, 0, 0, 0, 0, Dfb.DOOR_BUILDING); // Doom stays out
                return;
            }
            if (result == Dfb.PICK_BREAK)
            {
                // A pick broke and the minigame goes on with the next one: its next result is for the same door.
                if (InGame)
                    DoomerfallLocks.ApplyAttempt(false);
                bridge.LogLine(string.Format("doors: lockpick on {0} broke a pick, picks {1}", id, DoomerfallLockpick.Count(GameManager.Instance.PlayerEntity.Items)));
                Text(TextManager.Instance.GetLocalizedText("lockpickingFailure"));
                return;
            }
            pickDoor = 0;
            if (result == Dfb.PICK_CANCEL || !InGame)
            {
                bridge.LogLine(string.Format("doors: lockpick on {0} cancelled", id));
                if (building)
                    Send(id, 0, 0, 0, 0, Dfb.DOOR_BUILDING);
                return;
            }
            bool hit = result == Dfb.PICK_HIT;
            DoomerfallLocks.ApplyAttempt(hit);
            bridge.LogLine(string.Format("doors: lockpick on {0} {1}, picks {2}", id, hit ? "hit" : "miss", DoomerfallLockpick.Count(GameManager.Instance.PlayerEntity.Items)));
            Text(TextManager.Instance.GetLocalizedText(hit ? "lockpickingSuccess" : "lockpickingFailure"));
            if (!building)
                return;
            // Daggerfall's bookkeeping for a picked building (PlayerActivate.ActivateStaticDoor). Entering it is breaking
            // in: the transition's greeting gets isBrokenIn from Daggerfall's lock rule (DoomerfallTransition.Greet).
            if (hit)
                GameManager.Instance.PlayerEntity.TallyCrimeGuildRequirements(true, 1);
            Send(id, hit ? Dfb.DOOR_OPEN : 0, 0, 0, 0, Dfb.DOOR_BUILDING);
        }

        // Doom asks to enter a town building through its street door. Daggerfall's lock rule answers: in, the minigame
        // (lockpicks held), or stay out with Daggerfall's "Locked." message.
        void OnBuilding(ulong id)
        {
            if (!InGame)
            {
                bridge.LogLine(string.Format("doors: building {0} asked outside a game; letting Doom in", id));
                Send(id, Dfb.DOOR_OPEN, 0, 0, 0, Dfb.DOOR_BUILDING);
                return;
            }
            int lockValue;
            string why;
            DoomerfallBuildingLocks.Verdict verdict = DoomerfallBuildingLocks.Check(id, out lockValue, out why);
            int picks = DoomerfallLockpick.Count(GameManager.Instance.PlayerEntity.Items);
            bridge.LogLine(string.Format("doors: building {0}: {1}: {2}, picks {3}", id, verdict, why, picks));
            if (verdict != DoomerfallBuildingLocks.Verdict.Locked)
            {
                // Unknown: Daggerfall cannot read the building here, so it keeps the earlier behaviour (Doom enters).
                Send(id, Dfb.DOOR_OPEN, 0, 0, 0, Dfb.DOOR_BUILDING);
                return;
            }
            if (picks <= 0)
            {
                Text(TextManager.Instance.GetLocalizedText("lockedExteriorDoor")); // as a dungeon door: the locked message only
                Send(id, 0, 0, 0, 0, Dfb.DOOR_BUILDING);
                return;
            }
            pickDoor = id;
            pickBuilding = true;
            Send(id, Dfb.DOOR_PICK, (uint)lockValue, DoomerfallBuildingLocks.Chance(lockValue), picks, Dfb.DOOR_BUILDING, DoomerfallLocks.Targets(lockValue, true));
        }

        // targets: the minigame's targets on a DOOR_PICK answer (its retries come from the player's skill).
        void Send(ulong id, uint flags, uint lockValue, int chance, int picks, uint kind = Dfb.DOOR_DUNGEON, int targets = 0)
        {
            DfbEvent e = default(DfbEvent);
            if ((flags & Dfb.DOOR_PICK) != 0)
            {
                e.door.targets = (ushort)targets;
                e.door.retries = (ushort)DoomerfallLocks.Retries();
            }
            e.kind = Dfb.KIND_DOOR_STATE;
            e.tic = (uint)Time.frameCount;
            e.door.id = id;
            e.door.kind = kind;
            e.door.state = lockValue;
            e.door.flags = flags;
            e.door.chance = chance;
            e.door.picks = picks;
            bridge.Send(ref e);
        }

        void Text(string text)
        {
            info.Send(0, text, false, Dfb.KIND_DOOR_TEXT);
        }

        // A new character, or a loaded game: no minigame result from before belongs to it.
        void OnStartGame(object sender, EventArgs e)
        {
            if (SaveLoadManager.Instance != null && SaveLoadManager.Instance.LoadInProgress)
                return;
            ForgetWorld();
        }

        internal void ForgetWorld()
        {
            pickDoor = 0;
            pickBuilding = false;
        }
    }
}
