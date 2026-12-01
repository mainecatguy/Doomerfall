// Doomerfall test only, run by tools/perkpopups/perkpopups.py: -dfperkpopupstest <log>.
// In a -dfflow session loaded from a save, once Daggerfall is in play at the HUD, it buys points of the perk skill
// closest to its next perk level with the Skills menu's own purchase (DoomerfallSkillXp.Buy, with logged test XP)
// until that level is reached, then logs whether DoomerfallPerks opened its popup. Then it starts a new character
// whose skills are all 100, as Doom's New Game starts one in a flow session (held until Doom arrives), and logs
// whether any perk popup followed. (-dfperktest, DoomerfallPerksTest, sets one skill's value directly instead.)

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using DaggerfallConnect;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Player;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using DaggerfallWorkshop.Game.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallPerkPopupsTest : MonoBehaviour
    {
        string path;
        DoomerfallPositionSync sync;

        // DoomerfallBridge.Init. Does nothing without the flag.
        internal static void Attach(GameObject host, DoomerfallPositionSync positionSync, string[] args)
        {
            int i = Array.IndexOf(args, "-dfperkpopupstest");
            if (i < 0 || i + 1 >= args.Length)
                return;
            var t = host.AddComponent<DoomerfallPerkPopupsTest>();
            t.path = args[i + 1];
            t.sync = positionSync;
        }

        void Log(string s)
        {
            File.AppendAllText(path, string.Format("{0:F1} {1}\n", Time.realtimeSinceStartup, s));
        }

        static PlayerEntity P { get { return GameManager.Instance.PlayerEntity; } }
        static IUserInterfaceWindow Top { get { return DaggerfallUI.UIManager.TopWindow; } }

        bool AtHud()
        {
            return sync.InGame && sync.Phase == Dfb.DF_PHASE_PLAY && !sync.LoadRunning && GameManager.HasInstance && P != null &&
                DaggerfallUI.Instance && Top is DaggerfallHUD && !DoomerfallNewGame.HoldingCharacter;
        }

        IEnumerator Start()
        {
            Log("PKATTACHED flow " + DoomerfallNewGame.HoldsNewCharacter);
            while (!AtHud())
                yield return null;
            Log(string.Format("PKPLAY {0} level {1} flow {2} holding {3}", P.Name, P.Level, DoomerfallNewGame.HoldsNewCharacter, DoomerfallNewGame.HoldingCharacter));
            yield return new WaitForSecondsRealtime(4f); // DoomerfallPerks takes its baseline
            while (!AtHud())
                yield return null;

            // The perk skill nearest its next perk level.
            DFCareer.Skills skill = DFCareer.Skills.None;
            int target = 0;
            for (DFCareer.Skills s = 0; s < DFCareer.Skills.Count; s++)
            {
                if (!DoomerfallSkillXp.Buyable(s) || DoomerfallSkillXp.Capped(P, s) != null)
                    continue;
                int v = P.Skills.GetPermanentSkillValue(s);
                foreach (int t in DoomerfallPerks.Thresholds)
                    if (t > v && DoomerfallPerks.Describe(s, t) != null)
                    {
                        if (skill == DFCareer.Skills.None || t - v < target - P.Skills.GetPermanentSkillValue(skill))
                        {
                            skill = s;
                            target = t;
                        }
                        break;
                    }
            }
            if (skill == DFCareer.Skills.None)
            {
                Log("PKNOSKILL");
                Log("PKDONE");
                yield break;
            }
            int from = P.Skills.GetPermanentSkillValue(skill), grant = 0;
            while (P.Skills.GetPermanentSkillValue(skill) < target)
            {
                int need = DoomerfallSkillXp.Price(P, skill);
                if (P.SkillXp < need)
                {
                    grant += need - P.SkillXp;
                    P.SkillXp = need; // test grant
                }
                if (!DoomerfallSkillXp.Buy(P, skill))
                    break;
            }
            // Same frame as the purchases: a level-up the points earned would open the sheet over the HUD first.
            bool levelUp = P.ReadyToLevelUp;
            P.ReadyToLevelUp = false;
            Log(string.Format("PKBOUGHT {0} {1} -> {2} (perk at {3}), test grant {4} XP, level-up held back {5}", skill, from,
                P.Skills.GetPermanentSkillValue(skill), target, grant, levelUp));

            float until = Time.realtimeSinceStartup + 10;
            while (!(Top is DaggerfallMessageBox) && Time.realtimeSinceStartup < until)
                yield return null;
            var box = Top as DaggerfallMessageBox;
            Log("PKPOPUP " + (box != null) + " top " + Top.GetType().Name + (box != null ? " | " + Texts(box.NativePanel) : ""));
            if (box != null)
            {
                yield return new WaitForSecondsRealtime(2f);
                box.CloseWindow();
            }
            yield return new WaitForSecondsRealtime(2f);

            // A new character, as Doom's New Game makes one in a flow session: every skill at 100.
            var doc = new CharacterDocument();
            for (int i = 0; i < DaggerfallSkills.Count; i++)
                doc.workingSkills.SetPermanentSkillValue(i, 100);
            doc.name = "PerkTest";
            var start = FindObjectOfType<StartGameBehaviour>();
            start.CharacterDocument = doc;
            start.StartMethod = StartGameBehaviour.StartMethods.NewCharacter;
            until = Time.realtimeSinceStartup + 10;
            while (!DoomerfallNewGame.HoldingCharacter && Time.realtimeSinceStartup < until)
                yield return null;
            Log(string.Format("PKNEWCHAR held {0} name {1} jumping {2}", DoomerfallNewGame.HoldingCharacter, P.Name,
                P.Skills.GetPermanentSkillValue(DFCareer.Skills.Jumping)));
            until = Time.realtimeSinceStartup + 20;
            while (DoomerfallNewGame.HoldingCharacter && Time.realtimeSinceStartup < until)
                yield return null;
            bool arrived = !DoomerfallNewGame.HoldingCharacter;
            // Doom travels to a new start only from its own New Game menu, so here the test ends the hold as Doom's
            // arrival would (the starting gun, the clock, the quests and OnStartGame).
            if (!arrived)
                FindObjectOfType<DoomerfallNewGame>().OnArrived(true);
            Log(string.Format("PKARRIVED doom {0}, held now {1}", arrived, DoomerfallNewGame.HoldingCharacter));
            bool popup = false;
            until = Time.realtimeSinceStartup + 8;
            while (Time.realtimeSinceStartup < until)
            {
                if (Top is DaggerfallMessageBox && Texts(((DaggerfallMessageBox)Top).NativePanel).Contains("New perk"))
                    popup = true;
                yield return null;
            }
            Log(string.Format("PKNEWCHARPOPUP {0} top {1} phase {2}", popup, Top.GetType().Name, sync.Phase));
            Log("PKDONE");
        }

        static string Texts(BaseScreenComponent c)
        {
            var texts = new List<string>();
            Collect(c, texts);
            return string.Join(" / ", texts.ToArray());
        }

        static void Collect(BaseScreenComponent c, List<string> texts)
        {
            if (c is TextLabel && !string.IsNullOrEmpty(((TextLabel)c).Text))
                texts.Add(((TextLabel)c).Text.Replace("\n", " "));
            if (c is Panel)
                foreach (BaseScreenComponent child in ((Panel)c).Components)
                    Collect(child, texts);
        }
    }
}
