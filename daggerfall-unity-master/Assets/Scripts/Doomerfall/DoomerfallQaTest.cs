// Test only: the QA bot's Daggerfall half (tools/qa/qa.py). Starts itself from Daggerfall's own `-ddqa <folder>` flag; no
// game class calls it, and without the flag it does nothing. Reads commands from <folder>/df_inbox.txt ("<id> <verb> args")
// and appends one JSON reply per command to <folder>/df_outbox.jsonl, plus {"event":"window"} lines when the top window
// changes. Replies are kept short for a small model.
//   window                 the top window as {window, text, choices, input}. Choices are numbered from 1.
//   choose <n|label>       a button is clicked through Doom's forwarded input (DoomerfallInput, the path Doom's mouse
//                          takes) while Doom shows the window; a list row or inventory item is picked by calling the
//                          list's own select-and-use (no honest click for rows). Replies with the window afterwards.
//   choose right <item>    the inventory's right click on an item (Expanded Inventory: drops it to the ground).
//   type <text>            types into the text box through Doom's forwarded input, one character a frame, then Return.
//   press <key>            enter | escape | space | backspace | up | down | left | right | pageup | pagedown | a-z | 0-9.
//   quests | journal | inventory | stats   read-only state.
//   riddle [index]         setup: Daggerfall's real riddle box for action text 5400+index (default 6: 5406, "one"), as a
//                          type 12 dungeon record shows it. The answer is reported as {"event":"riddle"}.

using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQaTest : MonoBehaviour
    {
        const float ReplyDelay = 0.6f;
        const int TextLimit = 1500;

        string inbox, outbox;
        long readTo;
        float nextPoll;
        object lastTop;
        string pendingId;
        int replyFrame = -1, returnFrame = -1;
        float replyTime;
        bool pendingDirect;

        struct Choice
        {
            public string label;
            public Action act, right;
            public Button button;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-ddqa");
            if (at < 0 || at + 1 >= args.Length)
                return;
            var host = new GameObject("DoomerfallQaTest");
            DontDestroyOnLoad(host);
            var qa = host.AddComponent<DoomerfallQaTest>();
            Directory.CreateDirectory(args[at + 1]);
            qa.inbox = Path.Combine(args[at + 1], "df_inbox.txt");
            qa.outbox = Path.Combine(args[at + 1], "df_outbox.jsonl");
            if (File.Exists(qa.inbox))
                qa.readTo = new FileInfo(qa.inbox).Length; // commands from an earlier session are not run again
        }

        void Write(string json)
        {
            File.AppendAllText(outbox, json + "\n", new UTF8Encoding(false));
        }

        void Update()
        {
            if (!DaggerfallUI.Instance || !GameManager.HasInstance)
                return;
            IUserInterfaceWindow top = DaggerfallUI.UIManager.TopWindow;
            if (top != lastTop)
            {
                lastTop = top;
                Write("{\"event\":\"window\",\"window\":" + Q(Name(top)) + "}");
            }
            if (returnFrame >= 0 && Time.frameCount >= returnFrame)
            {
                returnFrame = -1;
                Key(0x0D);
            }
            if (pendingId != null)
            {
                if (Time.frameCount < replyFrame || Time.unscaledTime < replyTime || returnFrame >= 0)
                    return;
                string id = pendingId;
                pendingId = null;
                Write(Describe(id, pendingDirect ? ",\"direct\":true" : ""));
            }
            if (Time.unscaledTime < nextPoll)
                return;
            nextPoll = Time.unscaledTime + 0.05f;
            foreach (string line in ReadNew())
            {
                Run(line);
                if (pendingId != null)
                    break; // the rest waits for this command's reply (readTo stops after this line)
            }
        }

        List<string> ReadNew()
        {
            var got = new List<string>();
            if (!File.Exists(inbox))
                return got;
            using (var fs = new FileStream(inbox, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
            {
                if (fs.Length < readTo)
                    readTo = 0; // the bot emptied the file for a new session
                if (fs.Length == readTo)
                    return got;
                fs.Seek(readTo, SeekOrigin.Begin);
                var bytes = new byte[fs.Length - readTo];
                int n = fs.Read(bytes, 0, bytes.Length);
                int end = Array.LastIndexOf(bytes, (byte)'\n', n - 1);
                if (end < 0)
                    return got;
                // Only the first whole line: one command at a time, so a delayed reply keeps commands in order.
                int first = Array.IndexOf(bytes, (byte)'\n');
                readTo += first + 1;
                got.Add(Encoding.UTF8.GetString(bytes, 0, first).TrimEnd('\r'));
            }
            return got;
        }

        void Run(string line)
        {
            string[] w = line.Split(new[] { ' ' }, 3);
            if (w.Length < 2)
                return;
            string id = w[0], verb = w[1].ToLowerInvariant(), rest = w.Length > 2 ? w[2].Trim() : "";
            try
            {
                switch (verb)
                {
                    case "window": Write(Describe(id, "")); break;
                    case "choose": Choose(id, rest); break;
                    case "type": TypeText(id, rest); break;
                    case "press": Press(id, rest); break;
                    case "quests": Write(Reply(id, "\"quests\":" + Quests())); break;
                    case "journal": Write(Reply(id, "\"journal\":" + Journal())); break;
                    case "inventory": Write(Reply(id, "\"items\":" + Inventory())); break;
                    case "stats": Write(Reply(id, Stats())); break;
                    case "riddle": Riddle(id, rest); break;
                    case "power": Write(Reply(id, Power())); break;
                    case "quest": Write(Reply(id, QuestState(rest))); break;
                    default: Write(Fail(id, "unknown Daggerfall command " + verb)); break;
                }
            }
            catch (Exception e)
            {
                Write(Fail(id, e.GetType().Name + ": " + e.Message));
            }
        }

        // ---- windows ----

        static string Name(IUserInterfaceWindow w)
        {
            return w == null || w is DaggerfallHUD ? "none" : w.GetType().Name;
        }

        string Describe(string id, string extra)
        {
            IUserInterfaceWindow top = DaggerfallUI.UIManager.TopWindow;
            var sb = new StringBuilder("{\"id\":" + Q(id) + ",\"ok\":true,\"window\":" + Q(Name(top)));
            if (Name(top) != "none")
            {
                var text = new StringBuilder();
                var window = top as UserInterfaceWindow;
                if (window != null)
                    Collect(window.ParentPanel, text);
                string t = Squash(text.ToString());
                sb.Append(",\"text\":").Append(Q(t.Length > TextLimit ? t.Substring(0, TextLimit) + "..." : t));
                var labels = new List<string>();
                foreach (Choice c in Choices(top))
                    labels.Add(Q(c.label));
                sb.Append(",\"choices\":[").Append(string.Join(",", labels.ToArray())).Append("]");
                if (top is DaggerfallInputMessageBox)
                    sb.Append(",\"input\":true");
                if (!DoomerfallInput.Active)
                    sb.Append(",\"shown_in_doom\":false");
            }
            return sb.Append(extra).Append("}").ToString();
        }

        static void Collect(BaseScreenComponent c, StringBuilder text)
        {
            if (c == null || !c.Enabled)
                return;
            var multi = c as MultiFormatTextLabel;
            if (multi != null)
            {
                foreach (TextLabel l in multi.TextLabels)
                    if (!string.IsNullOrEmpty(l.Text))
                        text.Append(l.Text).Append('\n');
                return;
            }
            if (c is ListBox)
                return; // list rows are choices
            var label = c as TextLabel;
            if (label != null && !string.IsNullOrEmpty(label.Text))
                text.Append(label.Text).Append('\n');
            var box = c as TextBox;
            if (box != null)
                text.Append("[").Append(box.Text).Append("]\n");
            var panel = c as Panel;
            if (panel != null)
                foreach (BaseScreenComponent child in panel.Components)
                    Collect(child, text);
        }

        static string Squash(string s)
        {
            var lines = new List<string>();
            foreach (string l in s.Split('\n'))
            {
                string t = l.Trim();
                if (t.Length > 0 && (lines.Count == 0 || lines[lines.Count - 1] != t))
                    lines.Add(t);
            }
            return string.Join("\n", lines.ToArray());
        }

        // Every choice the window offers: message box buttons by their names; otherwise each Button field by its field
        // name (talkButton -> talk), then list rows, then inventory items.
        List<Choice> Choices(IUserInterfaceWindow top)
        {
            var list = new List<Choice>();
            var box = top as DaggerfallMessageBox;
            if (box != null)
            {
                var buttons = Field(box, "buttons") as List<Button>;
                if (buttons != null)
                    foreach (Button b in buttons)
                        AddButton(list, b, b.Tag != null ? b.Tag.ToString().ToLowerInvariant() : "button");
                if (list.Count == 0)
                    list.Add(new Choice { label = "close", act = () => box.CloseWindow() });
                return list;
            }
            if (top is DaggerfallInputMessageBox)
                return list;
            var seen = new HashSet<object>();
            for (Type t = top.GetType(); t != null && t != typeof(UserInterfaceWindow); t = t.BaseType)
                foreach (FieldInfo f in t.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly))
                {
                    object v = f.GetValue(top);
                    if (v == null || !seen.Add(v))
                        continue;
                    if (v is Button)
                        AddButton(list, (Button)v, ButtonName(f.Name));
                }
            seen.Clear();
            for (Type t = top.GetType(); t != null && t != typeof(UserInterfaceWindow); t = t.BaseType)
                foreach (FieldInfo f in t.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly))
                {
                    var lb = f.GetValue(top) as ListBox;
                    if (lb == null || !lb.Enabled || !seen.Add(lb))
                        continue;
                    for (int i = 0; i < lb.Count; i++)
                    {
                        int index = i;
                        ListBox.ListItem item = lb.GetItem(i);
                        string text = item.textLabel != null ? item.textLabel.Text : "";
                        if (string.IsNullOrEmpty(text))
                            continue;
                        list.Add(new Choice { label = Squash(text).Replace('\n', ' '), act = () => { lb.SelectedIndex = index; lb.UseSelectedItem(); } });
                    }
                }
            var inv = top as DaggerfallInventoryWindow;
            if (inv != null)
            {
                var scroller = Field(inv, "localItemListScroller") as ItemListScroller;
                MethodInfo click = typeof(DaggerfallInventoryWindow).GetMethod("LocalItemListScroller_OnItemLeftClick", BindingFlags.Instance | BindingFlags.NonPublic);
                MethodInfo rightClick = inv.GetType().GetMethod("LocalItemListScroller_OnItemRightClick", BindingFlags.Instance | BindingFlags.NonPublic);
                if (scroller != null && click != null)
                    foreach (DaggerfallUnityItem item in scroller.Items)
                    {
                        DaggerfallUnityItem it = item;
                        list.Add(new Choice { label = "item " + it.LongName + (it.stackCount > 1 ? " x" + it.stackCount : "") + (it.IsEquipped ? " (equipped)" : ""),
                            act = () => click.Invoke(inv, new object[] { it }),
                            right = rightClick == null ? null : (Action)(() => rightClick.Invoke(inv, new object[] { it })) });
                    }
            }
            return list;
        }

        static string ButtonName(string field)
        {
            string n = field.EndsWith("Button") ? field.Substring(0, field.Length - 6) : field;
            if (n.StartsWith("button") && n.Length > 6)
                n = n.Substring(6);
            return n.ToLowerInvariant();
        }

        static void AddButton(List<Choice> list, Button b, string name)
        {
            if (b == null || !b.Enabled || b.Parent == null || b.Rectangle.width <= 0)
                return;
            list.Add(new Choice { label = name, button = b });
        }

        static object Field(object o, string name)
        {
            for (Type t = o.GetType(); t != null; t = t.BaseType)
            {
                FieldInfo f = t.GetField(name, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly);
                if (f != null)
                    return f.GetValue(o);
            }
            return null;
        }

        void Choose(string id, string what)
        {
            IUserInterfaceWindow top = DaggerfallUI.UIManager.TopWindow;
            List<Choice> choices = Name(top) == "none" ? new List<Choice>() : Choices(top);
            bool right = what.StartsWith("right ", StringComparison.OrdinalIgnoreCase); // a right click: in the inventory, drops the item
            if (right)
                what = what.Substring(6).Trim();
            int pick = -1, n;
            if (int.TryParse(what, out n))
                pick = n - 1;
            else
            {
                string want = what.ToLowerInvariant();
                for (int pass = 0; pass < 3 && pick < 0; pass++)
                {
                    int found = -1, count = 0;
                    for (int i = 0; i < choices.Count; i++)
                    {
                        string l = choices[i].label.ToLowerInvariant();
                        if (pass == 0 ? l == want : pass == 1 ? l.StartsWith(want) : l.Contains(want))
                        {
                            if (found < 0) found = i;
                            count++;
                        }
                    }
                    if (count > 1)
                    {
                        Write(Fail(id, "\"" + what + "\" matches " + count + " choices; use the number"));
                        return;
                    }
                    pick = found;
                }
            }
            if (pick < 0 || pick >= choices.Count)
            {
                Write(Fail(id, "no choice \"" + what + "\" (" + choices.Count + " choices)"));
                return;
            }
            Choice c = choices[pick];
            pendingDirect = false;
            if (right && c.right == null)
            {
                Write(Fail(id, "no right click on \"" + c.label + "\""));
                return;
            }
            if (right)
            {
                c.right();
                pendingDirect = true;
            }
            else if (c.label == "close" && c.button == null && DoomerfallInput.Active && Click(new Vector2(Screen.width / 2f, Screen.height / 2f)))
            {
                // honest: a click anywhere closes a box with no buttons
            }
            else if (c.button != null && DoomerfallInput.Active && Click(c.button.Rectangle.center))
            {
                // honest: Doom's forwarded mouse
            }
            else if (c.button != null)
            {
                c.button.TriggerMouseClick();
                pendingDirect = true;
            }
            else
            {
                c.act();
                pendingDirect = c.label != "close";
            }
            Defer(id, 10);
        }

        void Defer(string id, int frames)
        {
            pendingId = id;
            replyFrame = Time.frameCount + frames;
            replyTime = Time.unscaledTime + ReplyDelay;
        }

        static bool Click(Vector2 screen)
        {
            var ui = typeof(DoomerfallUi).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic).GetValue(null);
            if (ui == null)
                return false;
            int sw = (int)typeof(DoomerfallUi).GetField("surfaceWidth", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(ui);
            int sh = (int)typeof(DoomerfallUi).GetField("surfaceHeight", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(ui);
            if (sw <= 0 || sh <= 0)
                return false;
            int x = (int)(screen.x * sw / Screen.width), y = (int)(screen.y * sh / Screen.height);
            long ns = DateTime.UtcNow.Ticks * 100;
            DoomerfallInput.Enqueue(Dfb.UI_INPUT_MOVE, x, y, ns);
            DoomerfallInput.Enqueue(Dfb.UI_INPUT_BUTTON_DOWN, 0, 0, ns);
            DoomerfallInput.Enqueue(Dfb.UI_INPUT_BUTTON_UP, 0, 0, ns);
            return true;
        }

        void TypeText(string id, string text)
        {
            if (!DoomerfallInput.Active)
            {
                Write(Fail(id, "no Daggerfall window is open in Doom"));
                return;
            }
            if (!(DaggerfallUI.UIManager.TopWindow is DaggerfallInputMessageBox))
            {
                Write(Fail(id, "the window has no text box"));
                return;
            }
            long ns = DateTime.UtcNow.Ticks * 100;
            foreach (char ch in text)
                DoomerfallInput.Enqueue(Dfb.UI_INPUT_CHAR, ch, 0, ns);
            returnFrame = Time.frameCount + text.Length + 3; // one character a frame, then Return
            pendingDirect = false;
            Defer(id, text.Length + 10);
        }

        static void Key(int vk)
        {
            long ns = DateTime.UtcNow.Ticks * 100;
            DoomerfallInput.Enqueue(Dfb.UI_INPUT_KEY_DOWN, vk, 0, ns);
            DoomerfallInput.Enqueue(Dfb.UI_INPUT_KEY_UP, vk, 0, ns);
        }

        void Press(string id, string key)
        {
            var names = new Dictionary<string, int> { { "enter", 0x0D }, { "return", 0x0D }, { "escape", 0x1B }, { "esc", 0x1B }, { "space", 0x20 },
                { "backspace", 0x08 }, { "tab", 0x09 }, { "pageup", 0x21 }, { "pagedown", 0x22 }, { "left", 0x25 }, { "up", 0x26 }, { "right", 0x27 }, { "down", 0x28 } };
            string k = key.ToLowerInvariant();
            int vk;
            if (!names.TryGetValue(k, out vk))
            {
                if (k.Length == 1 && k[0] >= 'a' && k[0] <= 'z') vk = 0x41 + (k[0] - 'a');
                else if (k.Length == 1 && k[0] >= '0' && k[0] <= '9') vk = 0x30 + (k[0] - '0');
                else { Write(Fail(id, "unknown key " + key)); return; }
            }
            if (!DoomerfallInput.Active)
            {
                Write(Fail(id, "no Daggerfall window is open in Doom"));
                return;
            }
            Key(vk);
            pendingDirect = false;
            Defer(id, 6);
        }

        void Riddle(string id, string rest)
        {
            int index;
            if (!int.TryParse(rest, out index))
                index = 6;
            var go = new GameObject("DoomerfallQaRiddle");
            try
            {
                DaggerfallAction action = go.AddComponent<DaggerfallAction>();
                action.Index = index;
                DaggerfallAction.ShowTextWithInput(go, action);
                var box = DaggerfallUI.UIManager.TopWindow as DaggerfallInputMessageBox;
                if (box == null)
                {
                    Write(Fail(id, "the riddle box did not open"));
                    return;
                }
                string[] answers = action.type12_answers;
                box.OnGotUserInput -= action.UserInputHandler; // no dungeon chain behind this stand-in
                box.OnGotUserInput += (sender, input) =>
                {
                    bool right = false;
                    if (answers != null)
                        foreach (string a in answers)
                            right |= string.Compare(input, a, true) == 0; // DaggerfallAction.UserInputHandler's test
                    Write("{\"event\":\"riddle\",\"answer\":" + Q(input) + ",\"right\":" + (right ? "true" : "false") + "}");
                };
            }
            finally
            {
                DestroyImmediate(go);
            }
            Defer(id, 10);
            pendingDirect = false;
            Write("{\"event\":\"setup\",\"what\":\"riddle " + index + "\"}");
        }

        // ---- state ----

        static string Quests()
        {
            var rows = new List<string>();
            foreach (ulong uid in QuestMachine.Instance.GetAllActiveQuests())
            {
                Quest q = QuestMachine.Instance.GetQuest(uid);
                if (q == null)
                    continue;
                rows.Add("{\"name\":" + Q(q.QuestName) + ",\"title\":" + Q(q.DisplayName) + (q.QuestComplete ? ",\"complete\":true" : "") + "}");
            }
            return "[" + string.Join(",", rows.ToArray()) + "]";
        }

        static string Journal()
        {
            var rows = new List<string>();
            foreach (Message m in QuestMachine.Instance.GetAllQuestLogMessages())
            {
                var sb = new StringBuilder();
                foreach (TextFile.Token tok in m.GetTextTokens())
                    if (!string.IsNullOrEmpty(tok.text))
                        sb.Append(tok.text).Append(' ');
                string t = sb.ToString().Trim();
                rows.Add("{\"quest\":" + Q(m.ParentQuest != null ? m.ParentQuest.QuestName : "") + ",\"text\":" + Q(t.Length > 400 ? t.Substring(0, 400) + "..." : t) + "}");
            }
            return "[" + string.Join(",", rows.ToArray()) + "]";
        }

        static string Inventory()
        {
            var rows = new List<string>();
            ItemCollection items = GameManager.Instance.PlayerEntity.Items;
            for (int i = 0; i < items.Count; i++)
            {
                DaggerfallUnityItem it = items.GetItem(i);
                rows.Add(Q(it.LongName + (it.stackCount > 1 ? " x" + it.stackCount : "") + (it.IsEquipped ? " (equipped)" : "")));
            }
            return "[" + string.Join(",", rows.ToArray()) + "]";
        }

        // Read-only: each running quest whose name contains `part` (all when empty): tasks set, people (placed at, hidden),
        // foes with each member's pack leader id as Doom's monster id (the bot's `reach <id>`), items (carried or not).
        static string QuestState(string part)
        {
            var rows = new List<string>();
            foreach (ulong uid in QuestMachine.Instance.GetAllActiveQuests())
            {
                Quest q = QuestMachine.Instance.GetQuest(uid);
                if (q == null || q.QuestTombstoned || q.QuestName.IndexOf(part, StringComparison.OrdinalIgnoreCase) < 0)
                    continue;
                var tasks = new List<string>();
                foreach (Quest.TaskState t in q.GetTaskStates())
                    if (t.set)
                        tasks.Add(Q(t.symbol.Name));
                var people = new List<string>();
                foreach (Person p in q.GetAllResources(typeof(Person)))
                {
                    Symbol at = p.GetAssignedPlaceSymbol();
                    people.Add(Q(p.Symbol.Original + " " + p.DisplayName + (at == null ? "" : " at " + at.Original) + (p.IsHidden ? " (hidden)" : "")));
                }
                var foes = new List<string>();
                foreach (Foe f in q.GetAllResources(typeof(Foe)))
                    for (int m = 0; m < Math.Max(1, f.SpawnCount); m++)
                        foes.Add(Q(string.Format("{0} {1} {2:x16}", f.Symbol.Original, f.FoeType,
                            DoomerfallMonsters.MakeId(DoomerfallMonsters.FoeMemberHash(DoomerfallMonsters.FoeHash(q.UID, f.Symbol.Name), m), 0))));
                var items = new List<string>();
                foreach (Item i in q.GetAllResources(typeof(Item)))
                    items.Add(Q(i.Symbol.Original + " " + (i.DaggerfallUnityItem != null ? i.DaggerfallUnityItem.LongName : "-") +
                        (i.DaggerfallUnityItem != null && GameManager.Instance.PlayerEntity.Items.Contains(i.DaggerfallUnityItem) ? " (carried)" : "")));
                rows.Add("{\"quest\":" + Q(q.QuestName) + ",\"title\":" + Q(q.DisplayName) + ",\"tasks_set\":[" + string.Join(",", tasks.ToArray()) +
                    "],\"people\":[" + string.Join(",", people.ToArray()) + "],\"foes\":[" + string.Join(",", foes.ToArray()) +
                    "],\"items\":[" + string.Join(",", items.ToArray()) + "]}");
            }
            return "\"running\":[" + string.Join(",", rows.ToArray()) + "]";
        }

        // Setup for the main quest dungeon saves (tools/mainquest/dungeon_saves.py): a very powerful character with
        // tools. Every attribute and skill 100, health, fatigue and magicka full, 50 lockpicks and 100,000 gold.
        static string Power()
        {
            var p = GameManager.Instance.PlayerEntity;
            for (int i = 0; i < Entity.DaggerfallStats.Count; i++)
                p.Stats.SetPermanentStatValue(i, 100);
            for (int i = 0; i < Entity.DaggerfallSkills.Count; i++)
                p.Skills.SetPermanentSkillValue(i, (short)100);
            if (DoomerfallLockpick.Count(p.Items) < 50)
                p.Items.AddItem(new DoomerfallLockpickItem(50 - DoomerfallLockpick.Count(p.Items)));
            p.GoldPieces = Math.Max(p.GoldPieces, 100000);
            p.CurrentHealth = p.MaxHealth;
            p.CurrentFatigue = p.MaxFatigue;
            p.CurrentMagicka = p.MaxMagicka;
            return Stats() + ",\"lockpicks\":" + DoomerfallLockpick.Count(p.Items);
        }

        static string Stats()
        {
            var p = GameManager.Instance.PlayerEntity;
            var gps = GameManager.Instance.PlayerGPS;
            var enter = GameManager.Instance.PlayerEnterExit;
            string where = enter.IsPlayerInsideDungeon ? "dungeon" : enter.IsPlayerInsideBuilding ? "building" : "outside";
            return string.Format("\"hp\":{0},\"max_hp\":{1},\"fatigue\":{2},\"magicka\":{3},\"level\":{4},\"gold\":{5},\"place\":{6},\"region\":{7},\"where\":\"{8}\",\"time\":{9}",
                p.CurrentHealth, p.MaxHealth, p.CurrentFatigue / 64, p.CurrentMagicka, p.Level, p.GetGoldAmount(),
                Q(gps.HasCurrentLocation ? gps.CurrentLocation.Name : ""), Q(gps.CurrentRegionName), where,
                Q(DaggerfallUnity.Instance.WorldTime.Now.MidDateTimeString()));
        }

        // ---- JSON ----

        static string Reply(string id, string body) { return "{\"id\":" + Q(id) + ",\"ok\":true," + body + "}"; }
        static string Fail(string id, string error) { return "{\"id\":" + Q(id) + ",\"ok\":false,\"error\":" + Q(error) + "}"; }

        static string Q(string s)
        {
            if (s == null)
                return "null";
            var sb = new StringBuilder("\"");
            foreach (char c in s)
            {
                if (c == '"' || c == '\\') sb.Append('\\').Append(c);
                else if (c == '\n') sb.Append("\\n");
                else if (c < 0x20) sb.Append(' ');
                else sb.Append(c);
            }
            return sb.Append('"').ToString();
        }
    }
}
