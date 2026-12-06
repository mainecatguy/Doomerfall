// Doomerfall: the corpses of Daggerfall guards killed in Doom, and of Daggerfall creatures (townspeople leave none, as in Daggerfall Unity). Runs only in a bridge session.
//
// Daggerfall keeps each corpse where the body fell, with the billboard image Daggerfall gives it, in the townspeople
// ledger, so it is still there after leaving and returning and after a save and load. DoomerfallTownspeople lists
// the ones in sight inside its townsfolk lists, and Doom draws them (UZDoom/src/dd_townsfolk.cpp).
//
// Corpses decay (owner, 2026-12-04): when the ledger is read for the corpses in sight, a corpse that died more than its
// type's lifetime ago (3 game days; never for the types in NeverDecays) is dropped. Only the body goes: the death
// stays in the townspeople ledger's dead list and the guards' and creatures' own records.

using System;
using System.Collections.Generic;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    [Serializable]
    public sealed class DoomerfallCorpse
    {
        public string id;
        public int mapId;           // the town
        public int building;        // 0 on the streets, else the building key
        public double x, y;         // streets: Daggerfall world units (x east, y north); inside: Doom map units
        public float z;             // inside: the Doom floor height
        public int archive, record;
        public ulong died;          // game seconds (DaggerfallDateTime.ToSeconds) at death; 0 in older saves, stamped when next read
        public int mobile = -1;     // a creature's MobileTypes value, -1 for a guard
    }

    internal static class DoomerfallCorpses
    {
        const ulong LifeSeconds = 3 * DaggerfallDateTime.SecondsPerDay;

        // Creatures whose bodies would not rot: metal, bare bone, or already preserved. Listed for the owner to check.
        static readonly HashSet<int> NeverDecays = new HashSet<int>
        {
            (int)MobileTypes.IronAtronach,      // metal
            (int)MobileTypes.SkeletalWarrior,   // bare bone
            (int)MobileTypes.Lich,              // a robed skeleton
            (int)MobileTypes.AncientLich,       // a robed skeleton
            (int)MobileTypes.Mummy,             // already preserved
        };

        // Drops the corpses that have decayed by game second `now`, and stamps any without a time of death.
        internal static int Decay(List<DoomerfallCorpse> corpses, ulong now)
        {
            int dropped = 0;
            for (int i = corpses.Count - 1; i >= 0; i--)
            {
                DoomerfallCorpse c = corpses[i];
                if (c.died == 0)
                    c.died = now;
                else if (now > c.died + LifeSeconds && !NeverDecays.Contains(c.mobile))
                {
                    corpses.RemoveAt(i);
                    dropped++;
                }
            }
            return dropped;
        }

        // A Daggerfall creature's corpse image, as EnemyDeath picks it (its male texture's corpse). False if no such type.
        internal static bool CreatureCorpse(int mobileType, out int archive, out int record)
        {
            archive = record = 0;
            foreach (MobileEnemy e in EnemyBasics.Enemies)
                if (e.ID == mobileType)
                {
                    EnemyBasics.ReverseCorpseTexture(e.CorpseTexture, out archive, out record);
                    return true;
                }
            return false;
        }

        internal static bool Has(List<DoomerfallCorpse> corpses, string id)
        {
            foreach (DoomerfallCorpse c in corpses)
                if (c.id == id)
                    return true;
            return false;
        }

        // The corpses on these streets within range of (px, pz), relative to the origin, or in this building.
        internal static void Select(List<DoomerfallCorpse> corpses, int mapId, int building, double originX, double originZ, double px, double pz, double range, List<DoomerfallCorpse> into)
        {
            into.Clear();
            Decay(corpses, DaggerfallUnity.Instance.WorldTime.Now.ToSeconds());
            foreach (DoomerfallCorpse c in corpses)
            {
                if (c.mapId != mapId || c.building != building)
                    continue;
                if (building == 0)
                {
                    double dx = c.x - originX - px, dz = c.y - originZ - pz;
                    if (dx * dx + dz * dz > range * range)
                        continue;
                }
                into.Add(c);
            }
        }
    }
}
