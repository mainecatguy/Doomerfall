// Doomerfall: the skill purchase menu (owner, 2026-11-26). Opens from the "Skills" button on Daggerfall's character
// sheet, and from Doom's own key (DFB_UI_SKILLS). The left list holds every playable skill and its value; the right side
// shows the chosen skill's next point price in Skill XP, the Buy button, and its perks at 25, 50, 75 and 100 in full
// (owner, 2026-11-25: perks must be visible in game, not behind a right-click). Rules: DoomerfallSkillXp.
// A level-up earned by a bought point opens Daggerfall's character sheet for it as RaiseSkills does.
//
// Look (owner, 2026-12-06: "make this menu look like a daggerfall menu", character creation as inspiration): the
// creation screens' map (CHAR00I0) behind a stone slab cut from the custom class screen (CUST01I0), with Daggerfall's
// bevels: recessed boxes for the list, the skill and its perks, a recessed scroll column with arrow buttons, and red
// buttons with gold text like the creation screens' OK. All of it is cut from the player's Daggerfall art at run time.

using System.Collections.Generic;
using DaggerfallConnect;
using DaggerfallConnect.Utility;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    public sealed class DoomerfallSkillsWindow : DaggerfallPopupWindow
    {
        // Colours sampled from CHAR03I0 (stone bevels) and its OK button (red fill and inner line).
        static readonly Color32 Light = new Color32(150, 150, 150, 255), Dark = new Color32(36, 36, 36, 255),
            Black = new Color32(12, 12, 12, 255), StoneGrey = new Color32(87, 87, 87, 255), KnobGrey = new Color32(99, 99, 99, 255),
            RedFill = new Color32(102, 33, 1, 255), RedLine = new Color32(154, 24, 8, 255),
            OffFill = new Color32(60, 60, 60, 255), OffLine = new Color32(96, 96, 96, 255);
        static readonly Color Shade = new Color(0, 0, 0, 0.32f), Gold = DaggerfallUI.DaggerfallDefaultTextColor,
            Grey = DaggerfallUI.DaggerfallDisabledTextColor, Pale = new Color32(228, 228, 228, 255);

        const string BackdropImg = "CHAR00I0.IMG", StoneImg = "CUST01I0.IMG";
        static readonly Rect StoneCut = new Rect(7, 32, 154, 138); // blank stone inside CUST01I0's frame (a 168x198 picture)
        static readonly DFSize StoneSize = new DFSize(168, 198);

        // Native 320x200 layout. Left column: list and scroll column. Right column: the skill's box and its perks.
        const int ListX = 11, ListY = 21, ListW = 110, ListH = 152, Rows = 19, ScrollX = 124;
        const int InfoX = 143, InfoW = 164, ColumnX = 139, ColumnW = 172, PerkTop = 85, PerkBottom = 173, HelpW = 246;

        readonly List<DFCareer.Skills> skills = new List<DFCareer.Skills>();
        ListBox list;
        VerticalScrollBar scroll;
        Panel selectionBar;
        TextLabel poolLabel, nameLabel, valueLabel, priceLabel, statusLabel, helpLabel;
        readonly TextLabel[] perkLabels = new TextLabel[4];
        Button buyButton;
        Texture2D stone, buyOn, buyOff;

        public DoomerfallSkillsWindow(IUserInterfaceManager uiManager, IUserInterfaceWindow previous = null)
            : base(uiManager, previous)
        {
        }

        static PlayerEntity Player { get { return GameManager.Instance.PlayerEntity; } }

        internal const string LevelingText = "Assign your attribute points and close the sheet before buying skills.";
        internal const string PendingText = "Assign your new level's attribute points on the character sheet.";
        const string HelpText = "Damage enemies to earn Skill XP: 1 per 100 damage.";

        /// <summary>The character sheet's "Skills" button (one line in DaggerfallCharacterSheetWindow.Setup).
        /// Refused while the sheet is leveling: the attribute points being assigned live only in the sheet's stat
        /// rollout until it closes, and a second level-up from a purchase would re-roll them and lose them.</summary>
        public static void AddSheetButton(IUserInterfaceWindow sheet, Panel nativePanel, System.Func<bool> leveling)
        {
            DoomerfallSkillXp.AttributePointsPending = leveling; // the sheet is persistent; its latest Setup wins
            Button b = DaggerfallUI.AddButton(new Rect(92, 181, 42, 15), nativePanel);
            b.BackgroundTexture = ButtonTexture(42, 15, true);
            b.Label.Text = "SKILLS";
            b.Label.TextColor = Gold;
            b.OnMouseClick += (sender, position) =>
            {
                DaggerfallUI.Instance.PlayOneShot(SoundClips.ButtonClick);
                if (leveling())
                {
                    DaggerfallMessageBox box = new DaggerfallMessageBox(DaggerfallUI.UIManager, sheet);
                    box.SetText(LevelingText);
                    box.ClickAnywhereToClose = true;
                    box.Show();
                    return;
                }
                DaggerfallUI.UIManager.PushWindow(new DoomerfallSkillsWindow(DaggerfallUI.UIManager, sheet));
            };
        }

        protected override void Setup()
        {
            AllowCancel = true;
            ParentPanel.BackgroundColor = Color.black;
            Panel main = DaggerfallUI.AddPanel(new Rect(0, 0, 320, 200), NativePanel);
            main.BackgroundTexture = DaggerfallUI.GetTextureFromImg(BackdropImg);
            main.BackgroundTextureLayout = BackgroundLayout.StretchToFill;
            if (!main.BackgroundTexture)
                main.BackgroundColor = Black;
            Texture2D stoneArt = DaggerfallUI.GetTextureFromImg(StoneImg, TextureFormat.ARGB32, false); // readable
            stone = stoneArt ? ImageReader.GetSubTexture(stoneArt, StoneCut, StoneSize) : null;
            if (stone)
                stone.filterMode = DaggerfallUI.Instance.GlobalFilterMode;
            buyOn = ButtonTexture(56, 14, true);
            buyOff = ButtonTexture(56, 14, false);

            // The slab and its boxes.
            Slab(new Rect(4, 3, 312, 176), main);
            Recess(new Rect(9, 19, 114, 156), main);            // skill list
            Recess(new Rect(ScrollX, 19, 9, 156), main);        // scroll column
            Recess(new Rect(ColumnX, 19, ColumnW, 53), main);   // the chosen skill
            Recess(new Rect(ColumnX, 82, ColumnW, 93), main);   // its perks
            Slab(new Rect(4, 179, 258, 18), main);
            Recess(new Rect(7, 182, 252, 12), main);            // hint line

            Heading("SKILLS", 9, 114, 9, main);
            poolLabel = Heading("", ColumnX, ColumnW, 9, main);
            Heading("PERKS", ColumnX, ColumnW, 73, main);

            for (int i = 0; i < (int)DFCareer.Skills.Count; i++)
                if (DoomerfallSkillXp.Buyable((DFCareer.Skills)i))
                    skills.Add((DFCareer.Skills)i);
            skills.Sort((a, b) => string.CompareOrdinal(SkillName(a), SkillName(b)));

            selectionBar = DaggerfallUI.AddPanel(new Rect(ListX - 1, ListY, ListW + 1, 8), main);
            selectionBar.BackgroundColor = RedFill;
            list = new ListBox();
            list.Position = new Vector2(ListX, ListY);
            list.Size = new Vector2(ListW, ListH);
            list.RowsDisplayed = Rows;
            list.SelectedTextColor = Pale;
            list.AlwaysAcceptKeyboardInput = true;
            list.OnSelectItem += Refresh;
            list.OnScroll += () => { scroll.SetScrollIndexWithoutRaisingScrollEvent(list.ScrollIndex); PlaceSelectionBar(); };
            main.Components.Add(list);

            Button up = DaggerfallUI.AddButton(new Rect(ScrollX + 1, 20, 7, 7), main);
            up.BackgroundTexture = ArrowTexture(true);
            up.OnMouseClick += (sender, position) => list.SelectPrevious();
            Button down = DaggerfallUI.AddButton(new Rect(ScrollX + 1, 167, 7, 7), main);
            down.BackgroundTexture = ArrowTexture(false);
            down.OnMouseClick += (sender, position) => list.SelectNext();
            scroll = new VerticalScrollBar();
            scroll.Position = new Vector2(ScrollX + 2, 28);
            scroll.Size = new Vector2(5, 138);
            scroll.DisplayUnits = Rows;
            scroll.TotalUnits = skills.Count;
            scroll.OnScroll += () => { list.ScrollIndex = scroll.ScrollIndex; PlaceSelectionBar(); };
            main.Components.Add(scroll);

            nameLabel = DaggerfallUI.AddTextLabel(DaggerfallUI.DefaultFont, new Vector2(InfoX, 23), "", main);
            nameLabel.TextColor = Gold;
            valueLabel = DaggerfallUI.AddTextLabel(DaggerfallUI.DefaultFont, new Vector2(InfoX, 33), "", main);
            valueLabel.TextColor = Pale;
            priceLabel = DaggerfallUI.AddTextLabel(DaggerfallUI.DefaultFont, new Vector2(InfoX, 42), "", main);
            priceLabel.TextColor = Pale;
            buyButton = DaggerfallUI.AddButton(new Rect(InfoX, 54, 56, 14), main);
            buyButton.Label.Text = "BUY POINT";
            buyButton.OnMouseClick += (sender, position) => BuyClicked();
            statusLabel = DaggerfallUI.AddTextLabel(DaggerfallUI.DefaultFont, new Vector2(InfoX + 62, 58), "", main);
            statusLabel.TextColor = Grey;

            for (int i = 0; i < perkLabels.Length; i++)
            {
                TextLabel l = DaggerfallUI.AddTextLabel(DaggerfallUI.DefaultFont, new Vector2(InfoX, PerkTop), "", main);
                l.MaxWidth = InfoW;
                l.WrapText = true;
                l.WrapWords = true;
                perkLabels[i] = l;
            }

            helpLabel = DaggerfallUI.AddTextLabel(DaggerfallUI.DefaultFont, new Vector2(9, 186), HelpText, main);
            Button close = DaggerfallUI.AddButton(new Rect(262, 179, 54, 18), main);
            close.BackgroundTexture = ButtonTexture(54, 18, true);
            close.Label.Text = "CLOSE";
            close.Label.TextColor = Gold;
            close.OnMouseClick += (sender, position) => CloseWindow();

            Fill(0);
        }

        // A stone slab: Daggerfall's stone with a black edge and a raised bevel.
        void Slab(Rect r, Panel parent)
        {
            Panel p = DaggerfallUI.AddPanel(r, parent);
            p.BackgroundTexture = stone;
            p.BackgroundTextureLayout = BackgroundLayout.StretchToFill;
            if (!stone)
                p.BackgroundColor = StoneGrey;
            Edges(r, Black, Black, parent);
            Edges(new Rect(r.x + 1, r.y + 1, r.width - 2, r.height - 2), Light, Dark, parent);
        }

        // A box sunk into the stone: shaded, dark edge above and left, light edge below and right.
        static void Recess(Rect r, Panel parent)
        {
            DaggerfallUI.AddPanel(new Rect(r.x + 1, r.y + 1, r.width - 2, r.height - 2), parent).BackgroundColor = Shade;
            Edges(r, Dark, Light, parent);
        }

        static void Edges(Rect r, Color topLeft, Color bottomRight, Panel parent)
        {
            DaggerfallUI.AddPanel(new Rect(r.x, r.y, r.width, 1), parent).BackgroundColor = topLeft;
            DaggerfallUI.AddPanel(new Rect(r.x, r.y + 1, 1, r.height - 1), parent).BackgroundColor = topLeft;
            DaggerfallUI.AddPanel(new Rect(r.x + 1, r.yMax - 1, r.width - 1, 1), parent).BackgroundColor = bottomRight;
            DaggerfallUI.AddPanel(new Rect(r.xMax - 1, r.y + 1, 1, r.height - 2), parent).BackgroundColor = bottomRight;
        }

        static TextLabel Heading(string text, int x, int width, int y, Panel parent)
        {
            TextLabel l = DaggerfallUI.AddTextLabel(DaggerfallUI.DefaultFont, new Vector2(x, y), text, parent);
            l.TextColor = Gold;
            l.Tag = new Vector2(x, width);
            Center(l);
            return l;
        }

        static void Center(TextLabel l)
        {
            Vector2 column = (Vector2)l.Tag;
            l.Position = new Vector2(Mathf.Round(column.x + (column.y - l.Size.x) / 2), l.Position.y);
        }

        // A red button as the creation screens' OK (dark red, bright red inner line, black edge), or a grey one when off.
        static Texture2D ButtonTexture(int w, int h, bool on)
        {
            Color32 fill = on ? RedFill : OffFill, line = on ? RedLine : OffLine;
            var pixels = new Color32[w * h];
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    bool edge = x == 0 || y == 0 || x == w - 1 || y == h - 1;
                    bool inner = (x == 2 || x == w - 3) && y >= 2 && y <= h - 3 || (y == 2 || y == h - 3) && x >= 2 && x <= w - 3;
                    pixels[y * w + x] = edge ? Black : inner ? line : fill;
                }
            return Finish(pixels, w, h);
        }

        // A 7x7 raised grey knob with a gold arrow, for the scroll column's ends.
        static Texture2D ArrowTexture(bool up)
        {
            const int n = 7;
            var pixels = new Color32[n * n];
            Color32 gold = Gold;
            for (int row = 0; row < n; row++) // row 0 is the top
                for (int x = 0; x < n; x++)
                {
                    Color32 c = row == 0 || x == 0 ? Light : row == n - 1 || x == n - 1 ? Dark : KnobGrey;
                    int tip = up ? row - 2 : 4 - row; // arrow rows 2..4, one pixel wide at the tip
                    if (row >= 2 && row <= 4 && Mathf.Abs(x - 3) <= tip)
                        c = gold;
                    pixels[(n - 1 - row) * n + x] = c;
                }
            return Finish(pixels, n, n);
        }

        static Texture2D Finish(Color32[] pixels, int w, int h)
        {
            var t = new Texture2D(w, h, TextureFormat.RGBA32, false);
            t.SetPixels32(pixels);
            t.filterMode = FilterMode.Point;
            t.wrapMode = TextureWrapMode.Clamp;
            t.Apply(false, true);
            return t;
        }

        static string SkillName(DFCareer.Skills s)
        {
            return DaggerfallUnity.Instance.TextProvider.GetSkillName(s);
        }

        void Fill(int select)
        {
            int top = list.ScrollIndex;
            list.ClearItems();
            foreach (DFCareer.Skills s in skills)
                list.AddItem(string.Format("{0,3}  {1}", Player.Skills.GetPermanentSkillValue(s), SkillName(s)));
            list.ScrollIndex = top;
            list.SelectIndex(Mathf.Clamp(select, 0, skills.Count - 1));
            Refresh();
        }

        // The red bar behind the selected row, hidden while that row is scrolled out of view.
        void PlaceSelectionBar()
        {
            int row = list.SelectedIndex - list.ScrollIndex, height = DaggerfallUI.DefaultFont.GlyphHeight + list.RowSpacing;
            selectionBar.Enabled = row >= 0 && row < Rows;
            selectionBar.Position = new Vector2(ListX - 1, ListY + row * height - 1);
            selectionBar.Size = new Vector2(ListW + 1, height + 1);
        }

        void Refresh()
        {
            PlayerEntity p = Player;
            poolLabel.Text = string.Format("Skill XP: {0:N0}", p.SkillXp);
            Center(poolLabel);
            scroll.SetScrollIndexWithoutRaisingScrollEvent(list.ScrollIndex);
            PlaceSelectionBar();
            int index = list.SelectedIndex;
            if (index < 0 || index >= skills.Count)
                return;
            DFCareer.Skills s = skills[index];
            int value = p.Skills.GetPermanentSkillValue(s);
            nameLabel.Text = SkillName(s);
            valueLabel.Text = string.Format("Skill: {0}", value);
            string capped = DoomerfallSkillXp.Capped(p, s);
            int price = DoomerfallSkillXp.Price(p, s);
            priceLabel.Text = capped ?? string.Format("Next point: {0:N0} Skill XP", price);
            bool pending = DoomerfallSkillXp.AttributePointsPending();
            bool canBuy = capped == null && p.SkillXp >= price && !pending;
            buyButton.BackgroundTexture = canBuy ? buyOn : buyOff;
            buyButton.Label.TextColor = canBuy ? Gold : Grey;
            statusLabel.Text = pending ? "Level-up first" : capped == null && !canBuy ? "Not enough XP" : "";
            helpLabel.Text = pending ? PendingText : HelpText;
            helpLabel.TextColor = pending ? Gold : Pale;
            // Long lines drop to half size to stay inside the hint box, as the creation screen's attribute notes do.
            helpLabel.TextScale = 1;
            if (helpLabel.Size.x > HelpW)
                helpLabel.TextScale = 0.5f;
            helpLabel.Position = new Vector2(9, helpLabel.TextScale < 1 ? 187 : 186);

            // The four perks at full size when they fit the perk box, otherwise all at half size.
            for (int pass = 0; pass < 2; pass++)
            {
                float scale = pass == 0 ? 1 : 0.5f, gap = pass == 0 ? 3 : 2, y = PerkTop;
                for (int i = 0; i < perkLabels.Length; i++)
                {
                    int level = DoomerfallPerks.Thresholds[i];
                    string text = DoomerfallPerks.Describe(s, level) ?? "Not available yet.";
                    TextLabel l = perkLabels[i];
                    l.TextScale = scale;
                    l.Position = new Vector2(InfoX, y);
                    l.Text = string.Format("{0} {1}: {2}", value >= level ? "*" : "-", level, text);
                    l.TextColor = value >= level ? Gold : Pale;
                    y += l.Size.y + gap;
                }
                if (y - gap <= PerkBottom)
                    break;
            }
        }

        void BuyClicked()
        {
            int index = list.SelectedIndex;
            if (index < 0 || index >= skills.Count || !DoomerfallSkillXp.Buy(Player, skills[index]))
                return;
            DaggerfallUI.Instance.PlayOneShot(SoundClips.ButtonClick);
            Fill(index);
        }

        public override void OnPop()
        {
            base.OnPop();
            // As RaiseSkills: a level-up opens the character sheet, which runs it. The sheet itself runs it on return.
            if (Player.ReadyToLevelUp && !(PreviousWindow is DaggerfallCharacterSheetWindow))
                DaggerfallUI.PostMessage(DaggerfallUIMessages.dfuiOpenCharacterSheetWindow);
        }
    }
}
