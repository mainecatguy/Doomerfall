// Doomerfall: spells in a bridge session (goal magic 1). Daggerfall owns them: the spellbook and spellmaker stay its
// windows, and its EntityEffectManager checks and spends magicka, tallies the school skills and runs every effect on its
// player, as it does without Doom. Doom sends the cast key (DFB_KIND_MAGIC, DFB_MAGIC_CAST) and the hits that end
// Normal concealment (DFB_MAGIC_HIT); it reads what it mirrors from the sheet (DFB_SHEET_SPELL_* and _MAGIC_*, filled
// here each frame) and plays the cast when DFB_SHEET_SPELL_CASTS rises (DoomerfallMagic.zs).
// Spells cast on the caster work from Doom, and so do Paralyze, Silence, Pacify and Charm on enemies (goal magic 6): those
// never reach Daggerfall's own cast (its missiles and touch rays need its 3D world). CastCrowd spends their fractional
// magicka (DoomerfallCrowdSpells), tallies the school skills and puts the cast on the sheet (DFB_SHEET_CROWD_*); Doom
// picks the monsters. Other touch, target and area spells are a later card, so they are refused with a message and cost
// nothing. Teleport (Mark and Recall) is Daggerfall's own: it asks
// Set Anchor or Teleport, and Doom follows a teleport as it follows a quest's (DoomerfallQuestStandIns, goal magic 2).
// Nothing here runs outside a bridge session.

using System;
using System.Reflection;
using DaggerfallConnect;
using DaggerfallConnect.Save;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallMagic
    {
        static readonly FieldInfo ShieldLeft = typeof(Shield).GetField("shieldRemaining", BindingFlags.NonPublic | BindingFlags.Instance);
        static readonly FieldInfo ShieldStart = typeof(Shield).GetField("startingShield", BindingFlags.NonPublic | BindingFlags.Instance);

        static DoomerfallBridge bridge;
        static EntityEffectManager watched;
        static LevitateMotor levitateMotor;
        static int casts, lastElement, crowdCasts, crowdAtRange;
        static readonly int[] crowd = new int[Dfb.CROWD_COUNT * 3];
        static EffectBundleSettings lastCrowd;
        static bool lastWasCrowd;

        /// <summary>True when this bundle can be cast from Doom; otherwise reason is the line to show.</summary>
        internal static bool CanCast(EffectBundleSettings settings, out string reason)
        {
            reason = null;
            int n = DoomerfallCrowdSpells.CrowdCount(settings.Effects);
            if (n > 0 && n < settings.Effects.Length)
                reason = "Spells that mix Paralyze, Silence, Pacify, Charm or Soul Trap with other effects do not work yet.";
            else if (n == 0 && settings.TargetType != TargetTypes.CasterOnly)
                reason = "Only spells cast on yourself, and Paralyze, Silence, Pacify, Charm and Soul Trap, work for now.";
            return reason == null;
        }

        /// <summary>DFB_KIND_MAGIC from Doom.</summary>
        internal static void OnEvent(DoomerfallBridge owner, uint request)
        {
            bridge = owner;
            EntityEffectManager manager = GameManager.HasInstance ? GameManager.Instance.PlayerEffectManager : null;
            owner.LogLine(string.Format("magic: event {0}, effect manager {1}", request, manager != null));
            if (manager == null)
                return;
            if (request == Dfb.MAGIC_HIT)
            {
                if (GameManager.Instance.PlayerEntity.IsMagicallyConcealedNormalPower)
                {
                    EntityEffectManager.BreakNormalPowerConcealmentEffects(GameManager.Instance.PlayerEntityBehaviour);
                    owner.LogLine("magic: a hit ended normal concealment");
                }
                return;
            }
            if (request != Dfb.MAGIC_CAST)
                return;
            string reason;
            if (manager.HasReadySpell)
            {
                // A spell from a Cast When Used item, or one Daggerfall did not cast at once.
                if (!CanCast(manager.ReadySpell.Settings, out reason))
                {
                    manager.AbortReadySpell();
                    DaggerfallUI.AddHUDText(reason);
                    owner.LogLine("magic: cast key refused the ready spell: " + reason);
                    return;
                }
                if (DoomerfallCrowdSpells.CrowdCount(manager.ReadySpell.Settings.Effects) > 0)
                {
                    // From a Cast When Used item: free, as Daggerfall's item casts are.
                    EffectBundleSettings item = manager.ReadySpell.Settings;
                    manager.AbortReadySpell();
                    CastCrowd(item, true);
                    return;
                }
                manager.CastReadySpell();
                owner.LogLine("magic: cast key cast the ready spell " + manager.ReadySpell.Settings.Name);
                return;
            }
            if (lastWasCrowd)
            {
                if (!GameManager.Instance.PlayerEntity.Items.Contains(ItemGroups.MiscItems, (int)MiscItems.Spellbook))
                {
                    DaggerfallUI.AddHUDText(TextManager.Instance.GetLocalizedText("noSpellbook"));
                    return;
                }
                CastCrowd(lastCrowd, false);
                return;
            }
            // Daggerfall's Recast: ready the last spell again; a caster-only spell is then cast at once by Daggerfall.
            EntityEffectBundle last = manager.LastSpell;
            if (last == null)
            {
                DaggerfallUI.AddHUDText("No spell is ready. Choose one in the spellbook.");
                owner.LogLine("magic: cast key with no spell");
                return;
            }
            if (!GameManager.Instance.PlayerEntity.Items.Contains(ItemGroups.MiscItems, (int)MiscItems.Spellbook))
            {
                DaggerfallUI.AddHUDText(TextManager.Instance.GetLocalizedText("noSpellbook"));
                owner.LogLine("magic: cast key without a spellbook");
                return;
            }
            if (GameManager.Instance.PlayerSpellCasting.IsPlayingAnim)
            {
                owner.LogLine("magic: cast key while a cast is playing");
                return;
            }
            if (!CanCast(last.Settings, out reason))
            {
                DaggerfallUI.AddHUDText(reason);
                return;
            }
            bool readied = manager.SetReadySpell(last);
            owner.LogLine(string.Format("magic: cast key readied {0}: {1}, magicka {2}", last.Settings.Name, readied,
                GameManager.Instance.PlayerEntity.CurrentMagicka));
        }

        /// <summary>The spellbook's choice (DoomerfallUi.HoldsSpellChoice): a spell on enemies is cast at once, as Daggerfall
        /// casts self spells, and the cast key casts it again. True when the choice was one.</summary>
        internal static bool TakesSpellChoice(EffectBundleSettings spell)
        {
            string reason;
            if (DoomerfallCrowdSpells.CrowdCount(spell.Effects) == 0 || !CanCast(spell, out reason))
                return false;
            CastCrowd(spell, false);
            DaggerfallUI.Instance.PopToHUD();
            return true;
        }

        /// <summary>Casts a spell of crowd effects: magicka (fractional, no minimum), school uses, the flash, and the cast on
        /// the sheet for Doom. Range spells center where they hit; caster spells on the caster; touch spells on what the
        /// caster touches (Doom's DoomerfallTouch).</summary>
        internal static bool CastCrowd(EffectBundleSettings spell, bool free)
        {
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            double cost = free ? 0 : DoomerfallCrowdSpells.BundleCost(spell.Effects, spell.TargetType);
            if (!free && DoomerfallCrowdSpells.Pool(player) < cost - 1e-9)
            {
                DaggerfallUI.AddHUDText(TextManager.Instance.GetLocalizedText("youDontHaveTheSpellPoints"));
                Log(string.Format("magic: crowd spell {0} refused, cost {1:0.000} over magicka {2:0.000}", spell.Name, cost, DoomerfallCrowdSpells.Pool(player)));
                return false;
            }
            DoomerfallCrowdSpells.Spend(player, cost);
            Array.Clear(crowd, 0, crowd.Length);
            var text = new System.Text.StringBuilder();
            foreach (EffectEntry e in spell.Effects)
            {
                int index = DoomerfallCrowdSpells.Index(e.Key);
                if (index < 0)
                    continue;
                DoomerfallCrowdSpells.Size size = DoomerfallCrowdSpells.SizeAt(e.Settings, index, player.Level);
                crowd[index * 3] = size.Enemies;
                crowd[index * 3 + 1] = size.Seconds;
                crowd[index * 3 + 2] = size.Radius;
                IEntityEffect template = GameManager.Instance.EntityEffectBroker.GetEffectTemplate(e.Key);
                if (template != null)
                    player.TallySkill((DFCareer.Skills)template.Properties.MagicSkill, 1);
                text.AppendFormat(" {0} {1} enemies {2} s {3} m", DoomerfallCrowdSpells.Name(index), size.Enemies, size.Seconds, size.Radius);
            }
            crowdAtRange = spell.TargetType == TargetTypes.SingleTargetAtRange || spell.TargetType == TargetTypes.AreaAtRange ? 1
                : spell.TargetType == TargetTypes.ByTouch ? 2 : 0;
            crowdCasts++;
            casts++;
            lastElement = (int)spell.ElementType;
            lastCrowd = spell;
            lastWasCrowd = true;
            Log(string.Format("magic: crowd cast {0} '{1}'{2}, {3}, cost {4:0.000}, magicka {5:0.000}", crowdCasts, spell.Name, text,
                crowdAtRange == 1 ? "at range" : crowdAtRange == 2 ? "by touch" : "around the caster", cost, DoomerfallCrowdSpells.Pool(player)));
            return true;
        }

        static void Log(string line)
        {
            if (bridge != null)
                bridge.LogLine(line);
        }

        static void OnCast(EntityEffectBundle spell)
        {
            lastWasCrowd = false;
            casts++;
            lastElement = spell != null ? (int)spell.Settings.ElementType : 0;
            if (bridge != null)
                bridge.LogLine(string.Format("magic: released {0} (cast {1}), magicka {2}", spell != null ? spell.Settings.Name : "?",
                    casts, GameManager.Instance.PlayerEntity.CurrentMagicka));
        }

        /// <summary>Fills the magic fields of the sheet. Runs every frame from DoomerfallSheet; allocates nothing without a shield.</summary>
        internal static void Fill(DoomerfallBridge owner, PlayerEntity player, int[] values)
        {
            bridge = owner;
            EntityEffectManager manager = GameManager.Instance.PlayerEffectManager;
            if (manager != watched)
            {
                if (watched != null) watched.OnCastReadySpell -= OnCast;
                watched = manager;
                if (manager != null) manager.OnCastReadySpell += OnCast;
            }
            values[Dfb.SHEET_SPELL_CASTS] = casts;
            values[Dfb.SHEET_SPELL_ELEMENT] = lastElement;
            values[Dfb.SHEET_CROWD_CASTS] = crowdCasts;
            values[Dfb.SHEET_CROWD_AT_RANGE] = crowdAtRange;
            Array.Copy(crowd, 0, values, Dfb.SHEET_CROWD_EFFECTS, crowd.Length);
            if (manager == null)
                return;

            int flags = 0;
            if (manager.FindIncumbentEffect<Levitate>() != null) flags |= Dfb.MAGIC_F_LEVITATE;
            if (player.IsSlowFalling) flags |= Dfb.MAGIC_F_SLOWFALL;
            if (player.IsMagicallyConcealed)
            {
                bool trueConceal = player.HasConcealment(MagicalConcealmentFlags.InvisibleTrue) ||
                    player.HasConcealment(MagicalConcealmentFlags.BlendingTrue) || player.HasConcealment(MagicalConcealmentFlags.ShadeTrue);
                flags |= trueConceal ? Dfb.MAGIC_F_CONCEAL_TRUE : Dfb.MAGIC_F_CONCEAL_NORMAL;
                if (player.IsInvisible) flags |= Dfb.MAGIC_F_INVISIBLE;
            }
            if (manager.FindIncumbentEffect<LightNormal>() != null) flags |= Dfb.MAGIC_F_LIGHT;
            if (manager.FindIncumbentEffect<MageLight>() != null) flags |= Dfb.MAGIC_F_MAGE_LIGHT;
            if (player.IsImmuneToParalysis) flags |= Dfb.MAGIC_F_FREE_ACTION;
            if (player.IsWaterBreathing) flags |= Dfb.MAGIC_F_WATER_BREATHING;
            if (player.IsWaterWalking) flags |= Dfb.MAGIC_F_WATER_WALKING;
            if (manager.FindIncumbentEffect<DetectEnemy>() != null) flags |= Dfb.MAGIC_F_DETECT_ENEMY;
            if (manager.FindIncumbentEffect<DetectTreasure>() != null) flags |= Dfb.MAGIC_F_DETECT_TREASURE;
            if (manager.FindIncumbentEffect<DetectMagic>() != null) flags |= Dfb.MAGIC_F_DETECT_MAGIC;
            if (DoomerfallSouls.StarWaiting(player)) flags |= Dfb.MAGIC_F_AZURAS_STAR;
            values[Dfb.SHEET_MAGIC_FLAGS] = flags;

            // Daggerfall flies at LevitateMoveSpeed whatever the player's speed; Doom keeps that share of its own speed.
            if ((flags & Dfb.MAGIC_F_LEVITATE) != 0)
            {
                if (levitateMotor == null && GameManager.Instance.PlayerObject != null)
                    levitateMotor = GameManager.Instance.PlayerObject.GetComponent<LevitateMotor>();
                PlayerSpeedChanger speed = GameManager.Instance.SpeedChanger;
                float walk = speed != null ? speed.GetWalkSpeed(player) : 0;
                float fly = levitateMotor != null ? levitateMotor.LevitateMoveSpeed : 4f;
                values[Dfb.SHEET_LEVITATE_SPEED_BP] = walk > 0 ? Mathf.RoundToInt(10000 * fly / walk) : 10000;
            }
            if (player.IsEnhancedJumping)
            {
                AcrobatMotor acrobat = GameManager.Instance.AcrobatMotor;
                values[Dfb.SHEET_JUMP_BONUS_BP] = Mathf.RoundToInt(10000 * (acrobat != null ? acrobat.jumpSpellMultiplier : 0.6f));
            }
            Shield shield = manager.FindIncumbentEffect<Shield>() as Shield;
            if (shield != null && ShieldLeft != null && ShieldStart != null)
            {
                values[Dfb.SHEET_SHIELD_LEFT] = Mathf.Max(0, (int)ShieldLeft.GetValue(shield));
                values[Dfb.SHEET_SHIELD_MAX] = (int)ShieldStart.GetValue(shield);
            }
        }
    }
}
