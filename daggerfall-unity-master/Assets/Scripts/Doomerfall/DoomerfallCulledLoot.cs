// Doomerfall: finds the loot of an indoor space that Daggerfall's object culling has moved out of it.
//
// CulledGameObjectManager parks every loot object more than a block from the player under a hidden parent outside the
// space (it reparents it; the world position stays). A search of the space's children then misses it, although the
// pile still exists and comes back when the player is near. Monster drops and player-dropped piles hang directly under
// the space, so a big dungeon's far piles were never listed to Doom on re-entry or after a load
// (work/notes/20261212-084900.md).

using System.Collections.Generic;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallCulledLoot
    {
        /// <summary>Adds to found every culled loot container whose parent before culling is inside space.</summary>
        internal static void AddCulled(Transform space, List<DaggerfallLoot> found)
        {
            CulledGameObjectManager culling = CulledGameObjectManager.Instance;
            if (!culling || !space)
                return;
            foreach (GameObject go in ActiveGameObjectDatabase.GetActiveLootObjects(true))
            {
                Transform parent = culling.CulledOriginalParent(go);
                if (!parent || !parent.IsChildOf(space))
                    continue;
                DaggerfallLoot loot = go.GetComponent<DaggerfallLoot>();
                if (loot)
                    found.Add(loot);
            }
        }
    }
}
