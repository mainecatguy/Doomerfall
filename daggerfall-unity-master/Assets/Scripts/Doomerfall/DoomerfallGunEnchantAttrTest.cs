// Doomerfall test only (-dfgunenchattrtest <log file>, in a -dfflow session; tools/gunenchant/attr_paired.py).
// Intelligence and Personality scale gun enchantment damage (owner, 2026-11-27). Once Daggerfall holds an active gun, it
// enchants that gun with Wizard's Fire and Ice Bolt (Cast When Strikes), then sets Intelligence and Personality to each
// pair of Configs in turn, HoldSeconds each. Doom's harness (tools/gunenchant/attr_harness.zs, gea_spec 0) hits a dummy
// whenever the pair settles and prints what each pool spent and dealt; the wear Daggerfall takes from those spent points
// comes back through the normal path (df.log "gunmagic: ... spent"). Writes GEADONE at the end.
// Attached from DoomerfallGunEnchantsTest.Attach, so no game class carries a hook for it.

using System;
using System.IO;
using DaggerfallConnect;
using DaggerfallConnect.FallExe;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallGunEnchantAttrTest : MonoBehaviour
    {
        // Intelligence, Personality: tools/gunenchant/attr_paired.py PAIRED. 1 stands for 0, because Daggerfall kills a
        // player whose live attribute is 0 (EntityEffectManager); the fake-peer test (attr_test.py) covers exactly 0.
        internal static readonly int[,] Configs = { { 50, 50 }, { 1, 50 }, { 100, 50 }, { 50, 1 }, { 50, 100 }, { 1, 1 }, { 100, 100 }, { 25, 50 }, { 50, 75 } };
        const float HoldSeconds = 4f;

        DoomerfallHotkeys hotkeys;
        string path;
        float readySince = -1, nextStep = -1;
        int step = -1;
        DoomerfallDoomItem gun;

        internal static void Attach(GameObject host, DoomerfallHotkeys keys, string[] args)
        {
            int at = Array.IndexOf(args, "-dfgunenchattrtest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            var test = host.AddComponent<DoomerfallGunEnchantAttrTest>();
            test.hotkeys = keys;
            test.path = args[at + 1];
            File.WriteAllText(test.path, "");
        }

        void Log(string line) { File.AppendAllText(path, line + "\n"); }

        static EnchantmentSettings Strikes(short spell)
        {
            return new EnchantmentSettings { Version = 1, EffectKey = CastWhenStrikes.EffectKey, ClassicType = EnchantmentTypes.CastWhenStrikes, ClassicParam = spell, SecondaryDisplayName = TextManager.Instance.GetLocalizedSpellName(spell) };
        }

        void Update()
        {
            if (step < 0)
            {
                if (!GameManager.HasInstance || !GameManager.Instance.IsPlayingGame() || hotkeys.ActiveGun == null || hotkeys.SwapInFlight)
                {
                    readySince = -1;
                    return;
                }
                if (readySince < 0) readySince = Time.unscaledTime;
                if (Time.unscaledTime - readySince < 3f) return;
                gun = hotkeys.ActiveGun;
                gun.SetEnchantments(new[] { Strikes(7), Strikes(16) }, GameManager.Instance.PlayerEntity);
                Log(string.Format("GEAGUN \"{0}\" {1}", gun.ItemName, DoomerfallGunEnchants.Describe(gun)));
                step = 0;
                nextStep = Time.unscaledTime + HoldSeconds; // the first pair is set now, the harness measures it once Doom has the spec
                Set(0);
                return;
            }
            if (Time.unscaledTime < nextStep)
                return;
            step++;
            nextStep = Time.unscaledTime + HoldSeconds;
            if (step < Configs.GetLength(0))
            {
                Set(step);
                return;
            }
            Log(string.Format("GEADONE condition {0}/{1} magicka {2}", gun.currentCondition, gun.maxCondition, GameManager.Instance.PlayerEntity.CurrentMagicka));
            enabled = false;
        }

        void Set(int i)
        {
            var player = GameManager.Instance.PlayerEntity;
            player.Stats.SetPermanentStatValue(DFCareer.Stats.Intelligence, Configs[i, 0]);
            player.Stats.SetPermanentStatValue(DFCareer.Stats.Personality, Configs[i, 1]);
            Log(string.Format("GEASET {0} int {1} per {2} live {3} {4} condition {5}/{6} magicka {7}/{8}", i, Configs[i, 0], Configs[i, 1], player.Stats.LiveIntelligence,
                player.Stats.LivePersonality, gun.currentCondition, gun.maxCondition, player.CurrentMagicka, player.MaxMagicka));
        }
    }
}
