// Doomerfall: spells in a bridge session (goal magic 1). Daggerfall owns them: the spellbook and spellmaker stay its
// windows, and its EntityEffectManager checks and spends magicka, tallies the school skills and runs every effect on its
// player, as it does without Doom. Doom sends the cast key (DFB_KIND_MAGIC, DFB_MAGIC_CAST) and the hits that end
// Normal concealment (DFB_MAGIC_HIT); it reads what it mirrors from the sheet (DFB_SHEET_SPELL_* and _MAGIC_*, filled
// here each frame) and plays the cast when DFB_SHEET_SPELL_CASTS rises (DoomerfallMagic.zs).
// Only spells cast on the caster work from Doom for now: touch, target and area spells (effects on enemies) and
// Teleport are a later card, so they are refused with a message and cost nothing.
// Nothing here runs outside a bridge session.

using System.Reflection;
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
        static int casts, lastElement;

        /// <summary>True when this bundle can be cast from Doom; otherwise reason is the line to show.</summary>
        internal static bool CanCast(EffectBundleSettings settings, out string reason)
        {
            reason = null;
            if (settings.TargetType != TargetTypes.CasterOnly)
                reason = "Only spells cast on yourself work for now.";
            else if (settings.Effects != null)
                foreach (EffectEntry entry in settings.Effects)
                    if (entry.Key == Teleport.EffectKey)
                        reason = "Teleport does not work yet.";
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
                manager.CastReadySpell();
                owner.LogLine("magic: cast key cast the ready spell " + manager.ReadySpell.Settings.Name);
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

        static void OnCast(EntityEffectBundle spell)
        {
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
