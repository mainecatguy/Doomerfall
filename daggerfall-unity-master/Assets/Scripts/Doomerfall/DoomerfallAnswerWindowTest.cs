// Doomerfall test only (-dfanswertest <file> answer|cancel|plain), read by tools/answer_windows. Starts itself from the flag; no
// game class calls it. Once Doom's menu has opened the character sheet (Doom's -dfuitest), puts a Yes/No box on top of it:
//   answer: as a quest's question (Daggerfall's Escape does nothing on it). Doom's close key must leave it open.
//   plain:  an ordinary box with buttons, not marked. Doom's close key must close everything.
//   cancel: as a question Daggerfall lets you cancel (AllowCancel true). Doom's close key must close everything.
//   court:  a real court window with a crime set (High_Treason, no gold, so the sentence is always prison days). Doom's close key
//           must leave the guilty question, must close a verdict text without skipping the sentence, and must not end the
//           prison countdown. Logs the crime, InPrison and days each time they change.
// Logs the top window each time it changes and the answer the box gives.

using System;
using System.IO;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallAnswerWindowTest : MonoBehaviour
    {
        string path, mode, last;
        bool pushed;
        DaggerfallCourtWindow court;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfanswertest");
            if (at < 0 || at + 2 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallAnswerWindowTest");
            DontDestroyOnLoad(host);
            DoomerfallAnswerWindowTest test = host.AddComponent<DoomerfallAnswerWindowTest>();
            test.path = args[at + 1];
            test.mode = args[at + 2];
            File.WriteAllText(test.path, "answertest: started " + test.mode + "\n");
        }

        void Write(string line)
        {
            File.AppendAllText(path, string.Format("{0:F2} {1}\n", Time.realtimeSinceStartup, line));
        }

        void LateUpdate()
        {
            IUserInterfaceWindow top = DaggerfallUI.UIManager.TopWindow;
            if (!pushed && top is DaggerfallCharacterSheetWindow && mode.StartsWith("court"))
            {
                pushed = true;
                var player = GameManager.Instance.PlayerEntity;
                player.DeductGoldAmount(player.GetGoldAmount());
                player.CrimeCommitted = PlayerEntity.Crimes.High_Treason;
                court = mode == "courtfound" ? new FoundGuiltyCourt(DaggerfallUI.UIManager, top) : new DaggerfallCourtWindow(DaggerfallUI.UIManager, top);
                DaggerfallUI.UIManager.PushWindow(court);
                Write("court pushed");
            }
            else if (!pushed && top is DaggerfallCharacterSheetWindow)
            {
                pushed = true;
                DaggerfallMessageBox box = new DaggerfallMessageBox(DaggerfallUI.UIManager, top);
                box.SetText("Answer test: yes or no?");
                box.AddButton(DaggerfallMessageBox.MessageBoxButtons.Yes);
                box.AddButton(DaggerfallMessageBox.MessageBoxButtons.No);
                if (mode == "cancel")
                    box.AllowCancel = true;
                if (mode == "answer")
                    box.DoomerfallMandatory = true; // as QuestMachine.CreateMessagePrompt marks a quest's question
                box.OnButtonClick += (sender, button) => { Write("answered " + button); sender.CloseWindow(); };
                box.Show();
                Write("pushed box, allow cancel " + box.AllowCancel);
            }
            string line = "top " + (top == null ? "none" : top.GetType().Name);
            if (court != null)
            {
                var p = GameManager.Instance.PlayerEntity;
                line += " crime=" + p.CrimeCommitted + " prison=" + p.InPrison + " days=" + court.DaysInPrison;
            }
            if (line == last)
                return;
            last = line;
            Write(line);
        }
    }

    // The failed-debate branch of the real court (state 2: the "found guilty" text, then the prison sentence), without the dice.
    internal sealed class FoundGuiltyCourt : DaggerfallCourtWindow
    {
        public FoundGuiltyCourt(IUserInterfaceManager ui, IUserInterfaceWindow previous) : base(ui, previous) { }

        protected override void DebateLie_OnButtonClick(DaggerfallMessageBox sender, DaggerfallMessageBox.MessageBoxButtons button)
        {
            sender.CloseWindow();
            state = 2;
        }
    }
}
