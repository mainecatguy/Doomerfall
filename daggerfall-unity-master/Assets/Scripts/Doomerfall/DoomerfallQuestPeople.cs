// Doomerfall: quest people keep their spot (owner, 2026-12-03: "Quest Givers should always stand in the same place ...
// they should ignore their schedule ... Quests need to always work and be completable").
//
// Daggerfall switches off the people of a closed shop or house at night (DaggerfallInterior.AddPeople). In Daggerfall the
// player cannot walk into a closed building without breaking in, but Doom does not lock building doors yet, so a player who
// walks in at night would find the quest giver gone and could not hand in or start the quest. In a bridge session an
// active quest's giver, and a named (individual) NPC a running quest uses who is not placed elsewhere, stay at their spot.
// Owned houses and everything else keep Daggerfall's rule.

using DaggerfallWorkshop.Game.Questing;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallQuestPeople
    {
        internal static bool KeepsSpot(StaticNPC.NPCData data, int factionID)
        {
            if (!DoomerfallBridge.SessionActive || !QuestMachine.HasInstance)
                return false;
            QuestMachine machine = QuestMachine.Instance;
            if (machine.ActiveQuestor(data) != null)
                return true;
            if (!machine.IsIndividualNPC(factionID) || machine.IsIndividualQuestNPCAtSiteLink(factionID))
                return false;
            Person[] persons = machine.ActiveFactionPersons(factionID);
            return persons != null && persons.Length > 0;
        }
    }
}
