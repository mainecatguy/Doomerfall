// Doomerfall test only (-dfmenubackdroptest <folder>): in a bridge session, once Doom's test has opened the inventory,
// shows small and full-screen Daggerfall windows over it in turn (popups, message boxes, shop and guild windows, rest,
// makers, save/load, book, maps, court, a Daedra cutscene), and for each saves Daggerfall Unity's own render with its alpha channel
// (the UI render target Doom is sent) as <folder>/dfu-<name>.png, logging the pixel alpha counts to
// <folder>/dfu-steps.txt. Doom's test screenshots each window meanwhile, so the backdrop Doom shows can be checked.
// Starts itself; no hook in game classes. Used by tools/menu_text/menu_text.py --backdrop. If Doom opened the interior
// automap instead (tools/menu_text/interior_run.py), it captures only that.

using System;
using System.Collections;
using System.IO;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallMenuBackdropTest : MonoBehaviour
    {
        string folder;
        StaticNPC merchant;
        IUserInterfaceWindow inventory;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfmenubackdroptest");
            if (at < 0 || at + 1 >= args.Length || Array.IndexOf(args, "-dfbridge") < 0)
                return;
            GameObject host = new GameObject("DoomerfallMenuBackdropTest");
            DontDestroyOnLoad(host);
            host.AddComponent<DoomerfallMenuBackdropTest>().folder = args[at + 1];
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(folder);
            Step("started");
            // The popup reads only the faction of the NPC it serves. Inactive, so it never registers as a world NPC.
            var stand = new GameObject("DoomerfallMenuBackdropTestNpc");
            stand.SetActive(false);
            stand.transform.SetParent(transform, false);
            merchant = stand.AddComponent<StaticNPC>();
            while (GameObject.FindWithTag("Player") == null || DaggerfallUI.Instance == null || DaggerfallUI.UIManager == null
                || !(DaggerfallUI.UIManager.TopWindow is DaggerfallInventoryWindow || DaggerfallUI.UIManager.TopWindow is DaggerfallAutomapWindow))
                yield return null;
            IUserInterfaceManager ui = DaggerfallUI.UIManager;
            if (ui.TopWindow is DaggerfallAutomapWindow) // tools/menu_text/interior_run.py: Doom opened the map inside
            {
                yield return new WaitForSecondsRealtime(2f);
                yield return new WaitForEndOfFrame();
                Step(string.Format("automap-interior {0:HH:mm:ss.fff} top {1} {2}", DateTime.Now, ui.TopWindow.GetType().Name, Save("automap-interior")));
                Step("done");
                yield break;
            }
            inventory = ui.TopWindow;
            yield return Show("inventory", null);
            yield return Show("merchant", () => ui.PushWindow(new DaggerfallMerchantServicePopupWindow(ui, merchant, DaggerfallMerchantServicePopupWindow.Services.Sell)));
            yield return Show("messagebox", () => ui.PushWindow(Box(ui, null)));
            yield return Show("messagebox-dimmed", () => ui.PushWindow(Box(ui, DaggerfallUI.Instance.DaggerfallHUD)));
            yield return Show("pause", () => DaggerfallUI.PostMessage(DaggerfallUIMessages.dfuiOpenPauseOptionsDialog));
            yield return Show("spellbook-none", () => DaggerfallUI.PostMessage(DaggerfallUIMessages.dfuiOpenSpellBookWindow));
            GameManager.Instance.PlayerEntity.Items.AddItem(ItemBuilder.CreateItem(ItemGroups.MiscItems, (int)MiscItems.Spellbook));
            yield return Show("spellbook", () => DaggerfallUI.PostMessage(DaggerfallUIMessages.dfuiOpenSpellBookWindow));
            yield return Show("charactersheet", () => ui.PushWindow(new DaggerfallCharacterSheetWindow(ui)));
            yield return Show("talk", () => ui.PushWindow(new DaggerfallTalkWindow(ui)));
            // Outside a shop the trade window opens with a "no trade here" box over it (parentless, so it is a case of
            // its own); the second step closes the box to show the trade window itself.
            yield return Show("trade-refusal", () => ui.PushWindow(new DaggerfallTradeWindow(ui, null, DaggerfallTradeWindow.WindowModes.Sell)));
            yield return Show("trade", () => ui.PushWindow(new DaggerfallTradeWindow(ui, null, DaggerfallTradeWindow.WindowModes.Sell)), true);
            yield return Show("guildservice", () => ui.PushWindow(new DaggerfallGuildServicePopupWindow(ui, merchant, FactionFile.GuildGroups.MagesGuild, 40)));
            yield return Show("tavern", () => ui.PushWindow(new DaggerfallTavernWindow(ui, merchant)));
            yield return Show("banking", () => ui.PushWindow(new DaggerfallBankingWindow(ui)));
            yield return Show("rest", () => ui.PushWindow(new DaggerfallRestWindow(ui, true)));
            yield return Show("transport", () => ui.PushWindow(new DaggerfallTransportWindow(ui)));
            yield return Show("journal", () => ui.PushWindow(new DaggerfallQuestJournalWindow(ui)));
            yield return Show("useitem", () => ui.PushWindow(new DaggerfallUseMagicItemWindow(ui)));
            yield return Show("entrybox", () => ui.PushWindow(EntryBox(ui))); // as PlayerEnterExit's town entry text
            // Building entry popups as PlayerActivate opens them: shop quality text on entry (266) and the house
            // private property prompt (37), both HUD-parented in play.
            yield return Show("entry-shopquality", () => ui.PushWindow(TextBox(ui, 266, DaggerfallMessageBox.CommonMessageBoxButtons.Nothing)));
            yield return Show("entry-privateproperty", () => ui.PushWindow(TextBox(ui, 37, DaggerfallMessageBox.CommonMessageBoxButtons.YesNo)));
            yield return Show("spellmaker", () => ui.PushWindow(new DaggerfallSpellMakerWindow(ui)));
            yield return Show("potionmaker", () => ui.PushWindow(new DaggerfallPotionMakerWindow(ui)));
            yield return Show("itemmaker", () => ui.PushWindow(new DaggerfallItemMakerWindow(ui)));
            yield return Show("saveload-save", () => ui.PushWindow(new DaggerfallUnitySaveGameWindow(ui, DaggerfallUnitySaveGameWindow.Modes.SaveGame)));
            yield return Show("saveload-load", () => ui.PushWindow(new DaggerfallUnitySaveGameWindow(ui, DaggerfallUnitySaveGameWindow.Modes.LoadGame)));
            yield return Show("bookreader", () => { var book = new DaggerfallBookReaderWindow(ui); book.OpenBook(1); ui.PushWindow(book); });
            yield return Show("automap", () => DaggerfallUI.PostMessage(DaggerfallUIMessages.dfuiOpenAutomap));
            yield return Show("travelmap", () => DaggerfallUI.PostMessage(DaggerfallUIMessages.dfuiOpenTravelMapWindow));
            // A cutscene, like videos: expected to stay on black.
            yield return Show("video-daedra", () => ui.PushWindow(new DaggerfallDaedraSummonedWindow(ui, DaggerfallQuestPopupWindow.daedraData[1], 266, null)));
            // Last: the court sets its own punishment state.
            GameManager.Instance.PlayerEntity.CrimeCommitted = Entity.PlayerEntity.Crimes.Breaking_And_Entering;
            yield return Show("court", () => ui.PushWindow(new DaggerfallCourtWindow(ui)));
            GameManager.Instance.PlayerEntity.CrimeCommitted = Entity.PlayerEntity.Crimes.None;
            Step("done");
        }

        static DaggerfallMessageBox Box(IUserInterfaceManager ui, IUserInterfaceWindow previous)
        {
            var box = new DaggerfallMessageBox(ui, previous);
            box.SetText("The Doom view should show around this box.");
            box.ClickAnywhereToClose = true;
            return box;
        }

        static DaggerfallMessageBox TextBox(IUserInterfaceManager ui, int textId, DaggerfallMessageBox.CommonMessageBoxButtons buttons)
        {
            return new DaggerfallMessageBox(ui, buttons, textId, DaggerfallUI.Instance.DaggerfallHUD);
        }

        static DaggerfallMessageBox EntryBox(IUserInterfaceManager ui)
        {
            var box = new DaggerfallMessageBox(ui);
            box.SetText("Entry text: no parent window, clear background.");
            box.ClickAnywhereToClose = true;
            box.ParentPanel.BackgroundColor = Color.clear;
            return box;
        }

        IEnumerator Show(string name, Action open, bool closeBox = false)
        {
            if (open != null)
            {
                try
                {
                    open();
                }
                catch (Exception e)
                {
                    Step(name + " failed to open: " + e.Message);
                    yield break;
                }
            }
            if (closeBox)
            {
                yield return new WaitForSecondsRealtime(0.5f);
                if (DaggerfallUI.UIManager.TopWindow is DaggerfallMessageBox)
                    DaggerfallUI.UIManager.PopWindow();
            }
            yield return new WaitForSecondsRealtime(2f);
            yield return new WaitForEndOfFrame();
            IUserInterfaceWindow top = DaggerfallUI.UIManager.TopWindow;
            Step(string.Format("{0} {1:HH:mm:ss.fff} top {2} {3}", name, DateTime.Now, top == null ? "none" : top.GetType().Name, Save(name)));
            yield return new WaitForSecondsRealtime(2.5f); // Doom screenshots once a second
            while (DaggerfallUI.UIManager.TopWindow != inventory && DaggerfallUI.UIManager.TopWindow != null)
                DaggerfallUI.UIManager.PopWindow(); // the trade window is an inventory window too, so match the instance
            yield return new WaitForSecondsRealtime(1f);
        }

        string Save(string name)
        {
            UserInterfaceRenderTarget target = DaggerfallUI.Instance.CustomRenderTarget;
            RenderTexture texture = target ? target.TargetTexture : null;
            if (!texture)
                return "no render";
            RenderTexture previous = RenderTexture.active;
            RenderTexture.active = texture;
            var image = new Texture2D(texture.width, texture.height, TextureFormat.RGBA32, false);
            image.ReadPixels(new Rect(0, 0, texture.width, texture.height), 0, 0);
            RenderTexture.active = previous;
            File.WriteAllBytes(Path.Combine(folder, "dfu-" + name + ".png"), image.EncodeToPNG());
            int clear = 0, opaque = 0, partial = 0;
            foreach (Color32 c in image.GetPixels32())
            {
                if (c.a == 0) clear++;
                else if (c.a == 255) opaque++;
                else partial++;
            }
            Destroy(image);
            return string.Format("render {0}x{1} alpha: clear {2} opaque {3} partial {4}", texture.width, texture.height, clear, opaque, partial);
        }

        void Step(string line)
        {
            File.AppendAllText(Path.Combine(folder, "dfu-steps.txt"), line + Environment.NewLine);
        }
    }
}
