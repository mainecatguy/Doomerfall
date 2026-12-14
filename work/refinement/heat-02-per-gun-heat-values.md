# Heat 02: a heat personality for every gun (proposal)

Priority: unknown
Feature: Weapon heat

**Status:** proposal for the owner (2026-12-10), fourth revision. Nothing is built. Every value is Claude's proposal
unless it is marked "owner". Follows `work/backlog/weapon-heat-shimmer.md` and the 2026-12-09 build
(`work/notes/20261209-223238.md`, code `mods/doomerfall/src/zscript/DoomerfallHeat.zs`).

## 1. Owner's words (exact)

After playing the presets (2026-12-09/10):

> "1-hard-cap had good values for the minigun itself. given that, some guns should be hotter than others. I want a
> proposal that will do a few things:
> Shotguns have a thermal pulse and burn off heat faster: so it's like the barrel is almost ejecting a little hot gas.
> Many shotguns that have low fire rates otherwise don't overheat.
> Automatic weapons can overheat typically from 150%-300% (where 150% is 100% + the 50 baseline). Only very low ROF
> automatics could only heat to 70 perhaps. Semi Automatics would tend to heat from up to max 120%, I.e. 70% after 50
> limit with no heat. These would be max heat numbers. Shotguns would have a tendency to maybe not go hotter than 120%
> but also do a thermal pulse. Rockets and other weapons would have this thermal pulse on launch effect as well where
> they vent heat. The thermal pulse would maybe be a bit more strong near the center. But not significant. I would like
> a proposal with values for the guns, that would be the next step."

> "the 100 max was again good for the CHAINGUN not the minigun... similarly would be good for the battle rifle or so..."

> "Energy weapons also get hot"

> "Just take the chaingun to 150 max and then redo the numbers based on that also plasma weapons get as hot as
> automatics and BFG type weapons get very hot in a burst for a little when they fire"

> "go to chaingun 200 max"

> "1. yes try applying the physical logic there, to the extent the puff is meant to be sort of like the heat resulting
> from the shot. 2. The type of explosive owuld be the question, self propelled weapons don't overheat. Try applying a
> cinematic realism logic. If you disagree with me, push back, if you think I'm being done.
>
> In gneeral the peaks are too homogenized. THe battle rifle should probably get less hot than the minigun for example.
>
> Extremely high caliber objects should also offgas (as in the thermal release) a little e.g. perhap s the heavy
> autocannon thing or whtaever its called or the 50 cal. same with the handcannon things like that.
>
> But basically the existing proposal is too homogenized and lazy the only goal of this entire system is to give
> weapons more individual visual personality'"

> "it's not a "flash", it would be heat from the propulsion in a pulse, so they have a puilse, it also would look like
> the gas as well as the rocket exhaust a little"

> "okay look I misspoke a little here the rocket exhaust material isn't something we have a model for its more the heat
> and distortion that would be caused by the ehxdhaust..."

For grenade launchers and flamethrowers, the owner left the call to Claude.

## 2. Scale and anchors

- Heat is a plain number. The visible level is heat − 50, in percent (`DoomerfallHeat.Visible`). The owner's
  percentages are heat numbers: "150% is 100% + the 50 baseline".
- **Owner anchors:** Chaingun 200. Minigun and the top guns about 300. Very slow automatics about 70. Semi-automatics
  and shotguns at most about 120.
- Preset 1's hard cap and same-speed cooling stay as the base model (owner's preset choice).

## 3. A gun's heat personality: four numbers

Values come from each gun's character, not from a formula: calibre, barrel count, fire rate, weight, and DRLA's own
description (`language.weapons`). The measured fire rate is used only to work out heat per shot (below). It no longer
decides max heat.

| Field | Meaning | Range |
|---|---|---|
| **max** | heat the gun levels out at under its best sustained fire (the hard cap) | 0–300 |
| **τ** (s) | how fast it sheds heat. 2.5 for pulse guns (they "burn off heat faster"), 5 normal, 6–7 for guns that hold heat (suppressors, reactors, magnetic coils, the Flamethrower nozzle) | 2.5–7 |
| **pulse** | thermal pulse guns only: the size of the heat released by one shot, shown as a burst of shimmer at the muzzle. Units are visible %: a pulse of 30 looks like 30% visible for an instant. "–" means no pulse | 10–80 |
| **burst** | BFG-type only: the peak heat each shot jumps to, and how fast it fades | peak 260–350, fade 0.6–1.5 s |

**Which guns pulse:** shotguns, rocket and missile launchers, the grenade launcher, heavy-calibre guns (the
Autocannon, the .50-class Anti-Materiel Rifle and Super Machinegun, hand cannons and magnum revolvers, the Elephant
Gun), heavy single-discharge energy guns, and BFG-type guns. Ordinary automatics, pistols, rifles and rapid energy guns
do not pulse. Their heat is the steady shimmer only.

**Heat per shot**, for every gun: q = max × (1 − e^(−1/(s × τ))), where s is shots/s (measured ammo rate ÷ ammo per
shot). This way the peak just after a shot under sustained fire equals max, at any τ. Half the fire rate still settles
near half the heat. A gun with max 0 builds no heat. It only pulses.

**The pulse, physically (owner: yes on a cold gun).** The pulse is the heat a shot releases: the shotgun's hot
propellant gas, or the rocket's propulsion. So it shows on every shot, even under 50 heat, sized by the gun's pulse
value. A self-propelled launcher has a pulse but no sustained barrel heat (max 0). Its pulse is only the heat
distortion its exhaust causes, drawn with the existing shimmer: no smoke and no exhaust graphics (owner).

**The pulse look:** each shot starts P = 1, which decays as e^(−t / 0.12 s) and is gone in about 0.4 s. For the
shimmer, the gun's visible level becomes v + pulse × P, and the existing shimmer function draws it: ripple, plume
height, and patchy coverage under 30%. So a pump shotgun throws a small blob of distortion that rises off the barrel,
and a rocket launch throws a bigger one. The heat buffer's injection also gets 1 + pulse/20 × P, so the blob rises
with the plume. For the owner's "a bit more strong near the center", the pulse part's warp gets an extra
× (1 + 0.25 × P × c), where c = clamp(1 − r / 0.35, 0, 1) and r is the distance from the screen centre in screen
heights. That averages about +3% over the screen.

**BFG burst:** total heat = base heat (the normal model, with that gun's base max and τ) + burst. Each shot sets the
burst so that the total is exactly the gun's peak. Bursts do not stack. The burst fades as e^(−t / fade). The total is
clamped at the peak, and the pulse comes on top. Example: the DRLA BFG9000 (peak 300, base 120 at τ 2.5, fade 0.8 s),
one shot from cold, is 250% visible at once, 163% at 0.5 s, 78% at 1 s, 31% at 1.5 s and 4% at 2 s. Under sustained
fire it flares to 250% at every shot and sags to about 40% before the next.

## 4. Per-gun values

"Rate" is the measured ammo/s from `HEATRATE`. "–" means not measured yet; heat per shot needs that measurement, but
the max does not. Visible at max = max − 50.

### Stock Doom

| Gun | Rate | Max | τ | Pulse | Personality |
|---|---|---|---|---|---|
| Pistol | 2.57 | 100 | 5 | – | the baseline sidearm (owner: pistols about 100) |
| Shotgun | 1.01 | 80 | 2.5 | 30 | pump gun: a solid pulse per shell, never stays hot |
| SuperShotgun | – | 110 | 2.5 | 55 | two shells at once: a big pulse, vents fast |
| Chaingun | 8.82 | **200** | 5 | – | owner anchor |
| RocketLauncher | 1.82 | 0 | – | 45 | self-propelled: exhaust heat pulse, no barrel heat |
| PlasmaRifle | 11.73 | 230 | 5 | – | plasma as hot as automatics; faster than DRLA's, so hotter |
| BFG9000 | 37.7 cells | burst 300, base 120 | 2.5 | 60 | the BFG flare |
| Fist, Chainsaw | – | 0 | – | – | melee (owner) |

### DRLA bullet automatics

| Gun | Rate | Max | τ | Pulse | Personality |
|---|---|---|---|---|---|
| RLChaingun | 7.35 | **200** | 5 | – | owner anchor: the rotary workhorse |
| HighPower / DemolitionAmmo / NanoManufactureAmmo Chaingun | – | 215 / 210 / 225 | 5 | – | hotter loads / explosive rounds / never reloads |
| AssaultRifleChaingun | – | 240 | 5 | – | faster cyclic rate |
| BurstCannonChaingun | – | 230 | 5 | – | bursts |
| BulletstormChaingun | – | 250 | 5 | – | sequential magazines: no reload breaks |
| RLMinigun | 25.71 | **300** | 5 | – | top: six barrels and 25 small rounds a second |
| HighPower / DemolitionAmmo / NanoManufactureAmmo / AssaultRifle / BurstCannon Minigun | – | 300 | 5 | – | at the cap |
| GatlingGun | – | 260 | 5 | – | old rotary design with heavier rounds, below the Minigun |
| SuperMachinegun | – | 280 | 4 | 15 | tripod .50-class belt gun: a heavy-calibre pulse per round, but the belt keeps it hot |
| RLBattleRifle | 6.15 | **175** | 5 | – | officer's rifle: same cyclic rate as the Chaingun, but one barrel and short magazines; clearly below the Minigun |
| HighPower / DemolitionAmmo / NanoManufactureAmmo BattleRifle | – | 190 / 185 / 200 | 5 | – | |
| BurstCannonBattleRifle | – | 200 | 5 | – | bursts |
| BulletstormRifle | – | 225 | 5 | – | twin drums: no reload breaks |
| VanguardRifle, HighPowerVanguardRifle | – | 190 / 205 | 5 | – | the Battle Rifle's heavier-calibre replacement |
| ChameleonRifle | – | 180 | 5 | – | modern assault rifle |
| StealthRifle | – | 200 | **7** | – | suppressed: the can soaks heat and stays hot long after |
| MarathonAssaultRifle | – | 215 | 5 | – | alien rifle-and-launcher hybrid |
| Thompson, HighPowerThompson | – | 160 / 175 | 5 | – | heavy old .45 SMG, slow cyclic rate |
| Uzi | – | 150 | 5 | – | compact 9 mm: the light end of the automatics |
| HighPower / Storm / DemolitionAmmo / NanoManufactureAmmo Uzi | – | 165 / 170 / 160 / 175 | 5 | – | |
| AssaultRifleUzi, BurstCannonUzi | – | 185 / 175 | 5 | – | |
| RCP90, HighPowerRCP90 | – | 170 / 185 | 5 | – | small fast rounds |
| WidowmakerSMG | – | 185 | 5 | – | well-balanced SMG |
| Autocannon | – | **140** | 2.5 | **60** | single high-velocity heavy shells: a huge pulse per shot (owner) |

### DRLA pistols and semi-automatic rifles (cap 120)

| Gun | Max | τ | Pulse | Personality |
|---|---|---|---|---|
| RLPistol (1.83 measured) | **100** | 5 | – | 10 mm baseline |
| HighPower / DemolitionAmmo / NanoManufactureAmmo Pistol | 110 / 105 / 115 | 5 | – | |
| CombatPistol | 110 | 5 | – | tuned faster action |
| HighPower / DemolitionAmmo / NanoManufactureAmmo CombatPistol | 120 / 115 / 120 | 5 | – | |
| MarksmanPistol | 90 | 5 | – | slow, careful shots |
| HighPower / DemolitionAmmo / Nanomanufacture MarksmanPistol | 100 / 95 / 105 | 5 | – | |
| SilencedPistol | 110 | **7** | – | suppressor holds heat |
| SpeedloaderPistol | 80 | 5 | – | ancient revolver |
| PP7, HighPowerPP7 | 105 / 115 | 5 | – | |
| Handcannon | 90 | 2.5 | **30** | high-calibre pistol (owner) |
| HighPower / DemolitionAmmo / NanoManufactureAmmo Handcannon | 100 / 95 / 105 | 2.5 | 40 / 45 / 30 | |
| Storm Handcannon | 105 | 2.5 | 40 | several heavy shots per pull |
| HuntingRevolver, HighPowerHuntingRevolver | 80 / 90 | 2.5 | 30 / 40 | magnum revolver |
| Trigun | 95 | 2.5 | 40 | high-calibre revolver |
| MysteriousMagnum | 85 | 2.5 | **55** | DRLA: "strangely exaggerated muzzle", so an exaggerated pulse |
| Longhorn | 75 | 2.5 | **70** | "calibre too terrifying": the biggest pistol pulse |
| HellsingARMSCasull | 100 | 2.5 | 50 | giant explosive rounds |
| AntiFreakJackal | 95 | 2.5 | 50 | explosive rounds, wrist-breaking recoil |
| DeathsGaze | 110 | 2.5 | 45 | demonic magnum |
| ShredderPistol | 90 | 2.5 | 35 | fires a 12-gauge shell |
| Storm Pistol / CombatPistol / MarksmanPistol | 115 / 120 / 105 | 5 | – | several shots per pull |
| GrammatonClericBeretta | 120 | 5 | – | demonic dual pistols with full auto: at the semi cap |
| NeuralStunner | 100 | 5 | – | retro cell zapper |
| MiniMissilePistol | 0 | – | 12 | gyrojet, self-propelled: a small motor heat pulse |
| UnknownHerald | 0 | – | 25 | a fan of mini-missiles per shot |
| MarksmanRifle, HighPowerMarksmanRifle | 120 / 120 | 5 | – | fast semi-auto rifle at the cap |
| AssaultRifleBattleRifle | 120 | 5 | – | semi rifle at the cap |
| SniperRifle | 95 | 2.5 | 25 | full-power long-range round |
| AntiMaterielRifle | 85 | 2.5 | **60** | the .50 (owner): bolt action, few shots |
| ElephantGun | 80 | 2.5 | **65** | one giant slug per load |
| GaussRifle | 120 | **7** | – | magnetic, so no propellant gas; the coils hold their heat |
| NanomachicArmamentGenerator | 110 | 5 | – | shape-shifting nanite gun |
| Doomerfall Bolt Action / Lever Action / Infantry / Hunting / Heavy Rifle | 75 / 90 / 105 / 95 / 85 | 2.5 / 5 / 5 / 5 / 2.5 | 25 / – / – / – / 45 | by cartridge: the full-power bolt and heavy rifles pulse |

### DRLA energy pistols (cap 120)

| Gun | Max | τ | Pulse | Personality |
|---|---|---|---|---|
| Blaster | 90 | 5 | – | weak recharging shots |
| HighPower / Storm / NanoManufactureAmmo Blaster | 100 / 105 / 100 | 5 | – | |
| OverchargedBlaster | 120 | 5 | – | "the most powerful handgun possible" |
| HeavyPulseBlaster | 115 | 5 | – | |
| BaronBlaster | 120 | 2.5 | 40 | one huge piercing shot per charge: a heavy discharge |
| PlasmaPistol | 105 | 5 | – | slow, heavy plasma bolts |
| PlasmaCombatPistol, PlasmaMarksmanPistol | 115 / 100 | 5 | – | |
| PlasmaHandcannon | 120 | 2.5 | 30 | the energy hand cannon |
| PlasmaUzi | 120 | 5 | – | rapid plasma, no moving parts |
| NuclearPlasmaPistol, HighPower, Storm, Supercharged | 110 / 120 / 120 / 120 | 6 | – | the reactor keeps it warm |
| NuclearPlasmaRevolver | 115 | 6 | – | |

### DRLA shotguns (pulse; τ 2.5; cap 120)

| Gun | Rate | Max | Pulse | Personality |
|---|---|---|---|---|
| RLShotgun | 1.10 | 80 | 30 | long-barrel scattergun |
| RLCombatShotgun | 0.88 | 75 | 30 | slow pump: the coolest shotgun |
| RLDoubleShotgun | 1.34 | 105 | 55 | sawn-off doubles |
| SuperShotgun | – | 110 | 55 | |
| HuntingShotgun | – | 100 | 50 | longer barrels |
| FocusedDoubleShotgun | – | 105 | 50 | choked doubles |
| QuadShotgun | – | 120 | 70 | four barrels |
| TacticalShotgun | – | 90 | 30 | magazine pump |
| AssaultShotgun | – | 110 | 28 | drum-fed, fast |
| Autoshotgun | – | 120 | 25 | full auto |
| AutoDoubleShotgun | – | 120 | 45 | belt-fed full-auto doubles |
| Jackhammer | – | 115 | 28 | drum-fed |
| MegatonShotgun | – | 120 | 40 | triple barrel, nine shots |
| ConquerorShotgun | – | 115 | 35 | big magazine monster |
| FragShotgun | – | 95 | 20 | bullets broken into pellets: less gas |
| ShredderShotgun | – | 105 | 40 | |
| **ShrapnelCannon** | – | 120 | **80** | detonates rockets inside itself: the biggest shotgun pulse |
| SteelBeast | – | 100 | 60 | one shell, double-strength shrapnel cloud |
| MarathonShotguns | – | 120 | 45 | akimbo one-handed doubles (Pistol category, shotgun heat) |
| Heavy Shotgun / Combat / Double / Super / Hunting / Assault | – | 90 / 85 / 115 / 120 / 110 / 120 | 40 / 40 / 65 / 65 / 60 / 38 | heavier loads |
| NanoShrapnel Shotgun / Combat / Double / Super / Assault | – | 85 / 80 / 110 / 115 / 115 | as the base | |
| PlasmaticShrapnel Shotgun / Combat / Double / Super / Hunting / Assault | – | 95 / 90 / 120 / 120 / 115 / 120 | base + 5 | plasma-coated shot |
| PlasmaShotgun, PlasmaShotgunMkII, HeavyPlasmaShotgun | – | 115 / 120 / 120 | 20 / 22 / 28 | plasma spread |
| NanoShrapnel / PlasmaticShrapnel PlasmaShotgun | – | 120 / 120 | 20 / 25 | |
| NuclearPlasmaShotgun | – | 120 (τ 3.5) | 22 | the reactor slows its venting |
| LaserShotgun | – | 100 (τ 5) | – | lasers: no gas, so no pulse |
| HellsReign | – | 120 | 20 | demonic plasma cluster |

### DRLA explosives: by how they launch

| Gun | Max | τ | Pulse | Personality |
|---|---|---|---|---|
| RLRocketLauncher (0.556 measured), NanoManufactureAmmoRocketLauncher | 0 | – | 45 | exhaust heat pulse, cold tube (owner) |
| DirectHit | 0 | – | 60 | "incredibly fast" rockets: the strongest exhaust pulse |
| MissileLauncher, NanoManufactureAmmoMissileLauncher | 0 | – | 35 | smaller missiles |
| TacticalRocketLauncher | 0 | – | 40 | |
| MicroLauncher | 0 | – | 25 | compact rockets |
| RevenantsLauncher | 0 | – | 40 | twin shoulder missiles |
| TriadCannon | 0 | – | 70 | three launchers at once |
| MotherInLaw | 0 | – | 55 | |
| ClusterBombLauncher, NapalmLauncher (+ NanoManufacture), InfusionLauncher, IncinerationDeviceLauncher | 0 | – | 45 / 45 / 40 / 45 | rocket-carried payloads |
| LaserPulseLauncher | 0 | – | 30 | drone launcher spending rocket propellant |
| JudgeOfTheDead | 0 | – | 30 | twin mini-missiles (shotgun token, missile heat) |
| **HurricaneCannon** | **100** (push-back) | 2.5 | 25 | rapid rocket gatling whose fire rate climbs: scorched tubes |
| **MIRVLauncher** | **80** (push-back) | 2.5 | 30 | mech-ripped barrage launcher |
| GrenadeLauncher | 90 | 2.5 | 35 | my call: a propellant "thump" launcher, so the tube warms a little and pulses like a shotgun |
| **Flamethrower** | **260** | **6** | – | my call: no pulse, because it is a steady stream. The nozzle and igniter run very hot and keep shimmering after you stop |

### DRLA energy guns ("plasma as hot as automatics"; other energy by character)

| Gun | Max | τ | Pulse | Personality |
|---|---|---|---|---|
| RLPlasmaRifle (8.88 measured) | 210 | 5 | – | plasma bolts: a touch hotter than the Chaingun |
| HighPower / NanoManufactureAmmo PlasmaRifle | 225 / 235 | 5 | – | |
| AssaultRifle / BurstCannon PlasmaRifle | 250 / 240 | 5 | – | |
| PlasmaRifleMkII | 220 | 5 | – | slower, heavier bolts |
| HyperBlaster | 170 | 5 | – | DRLA: "doesn't require cooling", so it runs cool for a plasma gun |
| LaserRifle | 180 | 5 | – | lasers: emitter heat |
| HighPower / NanoManufacture / AssaultRifle / BurstCannon LaserRifle | 195 / 205 / 220 / 210 | 5 | – | |
| LaserMinigun | 290 | 5 | – | rotary laser |
| NuclearPlasmaRifle, MkII | 230 / 240 | 6 | – | the reactor keeps it warm and slow to cool |
| HighPower / AssaultRifle / BurstCannon NuclearPlasmaRifle | 245 / 265 / 255 | 6 | – | |
| NuclearOnslaught | **300** | 6 | – | two nuclear plasma rifles, a near-unbroken stream |
| Unmaker | 280 | 5 | – | demonic laser |
| SoulstormRifle | 230 | 5 | – | soul-powered rifle |
| SussGun | 270 | 5 | – | vehicle-class energy sprayer on a harness |
| BFG10K | 260 | 5 | – | four instant blasts per shot, rapid: no burst |
| TristarBlaster, HighPower, NanoManufacture | 150 / 165 / 165 | 2.5 | 35 / 45 / 35 | three exploding bolts per shot: a heavy discharge |
| PlasmaRefractor | 200 | 2.5 | 30 | splitting heavy beam |
| Railgun | 130 | **7** | 25 | each slug a pulse; the rails glow and hold heat |
| Voltgun | 190 | 5 | – | raw current |
| ParticleBeamCannon | 180 | 5 | – | guide stream, then the beam |
| PlasmaRedirectionCannon | 160 | 5 | – | homing bolts |
| NullPointer | 100 | 5 | – | weak paralysis fields |
| Duke2Rifle | 170 | 5 | – | alien energy rifle |
| **Lightweaver** | **70** | 5 | – | strips light from its surroundings: the one cold energy gun (see push-back) |

### BFG-type (burst, plus pulse)

| Gun | Peak | Base max / τ | Fade | Pulse | Personality |
|---|---|---|---|---|---|
| RLBFG9000 (21.43 cells measured) | 300 | 120 / 2.5 | 0.8 s | 60 | the classic flare |
| HighPowerBFG9000 | 320 | 120 / 2.5 | 0.8 s | 70 | |
| VBFG9000 | 310 | 120 / 2.5 | 0.7 s | 60 | sleeker: sharper, shorter flare |
| NuclearBFG9000, NuclearVBFG9000, HighPowerNuclearBFG9000 | 300 / 310 / 330 | 150 / 6 | 0.8 s | 60 | the reactor keeps a warm floor between shots |
| BFGInfinity | 300 | 200 / 6 | 1.2 s | 60 | perpetual motion: never really cools |
| BiggestFuckingGun, NuclearBiggestFuckingGun | **350** | 120 / 2.5 (nuclear: 150 / 6) | 1.0 s | 80 | the biggest single shot in the game |
| LuciferCannon | 300 | 120 / 3.5 | 0.8 s | 50 | |
| PlasmaCannon | 270 | 120 / 3.5 | 0.7 s | 45 | |
| ZeusCannon | 280 | 120 / 3.5 | 0.6 s | 40 | lightning: the fastest flare |
| TantrumCannon | 260 | 120 / 3.5 | 0.6 s | 40 | |
| RealityDistortionArray | 300 | 120 / 5 | **1.5 s** | 50 | the flare lingers, which suits the eerie gun |

### No heat

Fists (RLFist), Chainsaw, DoubleChainsaw, PiercingChainsaw, Ripper, Energysaw, DragonSlayer: 0 (owner: melee).
CombatTranslocator: 0 (a teleport tool).

Recharging energy guns use no ammo, so they get no heat yet (card item 3). Their values apply once they have a shot
signal.

### Worked examples (cap 1, cool 1)

| Gun | Sustained fire: visible peak ↔ trough | Below 50 after release |
|---|---|---|
| RLShotgun (max 80, τ 2.5, s 1.10) | 30% ↔ 6%, plus a 30 pulse per shell (cold or not) | 1.2 s |
| RLCombatShotgun (75, τ 2.5, s 0.88) | 25% ↔ 0%, plus a 30 pulse | 1.0 s |
| RLRocketLauncher (max 0) | no barrel heat; a 45 exhaust heat pulse per rocket | – |
| RLBattleRifle (175, τ 5) | levels out at 125% | 6.3 s |
| RLChaingun (200, τ 5) | levels out at 150% | 6.9 s |
| RLMinigun (300, τ 5) | levels out at 250% | 9.0 s |

## 5. Push-back and my own calls

- **Rapid multi-rocket launchers (push-back).** I agree that self-propelled weapons don't build barrel heat: every
  ordinary launcher here is 0 and only pulses. But for the Hurricane Cannon (rockets at a climbing gatling rate) and
  the MIRV Launcher (a mech-mounted barrage), cinematic realism says their own exhaust scorches the tubes. A shimmering
  launcher after a barrage is the iconic image. So I gave them a small barrel heat that sheds fast (100 and 80). If you
  want the rule kept strict, both go to 0 and keep only their pulses.
- **Grenade Launcher (my call).** DRLA's text calls its grenades "rocket-propelled". I treated it cinematically, as a
  propellant "thump" launcher: max 90 and a shotgun-like pulse.
- **Flamethrower (my call).** No pulse, because it fires a steady stream rather than discrete shots. It is one of the
  hottest guns (260) and holds its heat (τ 6), since the nozzle and igniter stay hot.
- **Character over the label.** "Energy weapons also get hot" has three exceptions I chose on purpose, from DRLA's own
  descriptions: the Lightweaver (70: it strips light, so it reads as a cold gun), the Hyper Blaster (170: "doesn't
  require cooling") and the Laser Shotgun (no gas, so no pulse). The suppressed guns and the Gauss Rifle hold heat
  longer instead of venting it.
- **BFG peaks above 300.** The Biggest Fucking Gun (350) and a few others pass the old top of about 300. Bursts are
  short, so this only means the look briefly runs above 200% visible, which is extrapolated today (card question 4).

## 6. For the owner to decide

1. Hurricane Cannon and MIRV Launcher: small barrel heat (100 / 80) as I propose, or strictly 0 with pulses only?
2. Lightweaver as a cold energy gun (70): keep it, or make it hot like the other energy guns?
3. BFG bursts above 300 (Biggest Fucking Gun 350): fine with the extrapolated look above 200%, or cap the bursts at 300?

Settled and not asked again: the Chaingun anchor (200), pulses on a cold gun (yes), explosives by launch type, and
pulses for heavy calibres.

## 7. What implementation changes

- **The per-gun table is the source of truth.** Add new hand-set lumps named `HEATGUNS`
  (`mods/doomerfall/src/HEATGUNS.txt` for stock Doom and the Doomerfall rifles, `mods/doomerfall/drla-src/HEATGUNS.txt`
  for DRLA). Each line is `<class> <max> <tau> <pulse> [<burst peak> <burst fade>]`, with pulse 0 meaning none,
  written from section 4.
  - The category cvars (`dd_heat_max_*`) remain only as the fallback for unlisted guns. Suggested: pistol 100;
    shotgun 90 with τ 2.5 and pulse 30; rifle 100; precision 100; explosive 0 with pulse 40; automatic 200;
    energy 200; other 100.
  - `dd_heat_overrides` stays for testing.
- **Measure:** run `tools/heat/run.py --calibrate` over every DRLA gun and the Super Shotgun (card item 3), plus ammo
  per shot. This is needed only for heat per shot, s.
- **`DoomerfallHeat.zs`:**
  - `RowOf` reads `HEATGUNS` and works out q with the per-shot formula and the gun's own τ.
  - `Advance` uses the row's τ (× `dd_heat_cool` after firing stops) and fades the burst.
  - `WorldTick` stamps the pulse time on every shot of a pulse gun, and resets the burst for BFG-type guns.
  - `RenderOverlay` shows v + pulse × P and sets `uInject` and the new `uPulse`. The shaders must also switch on for a
    pulse on a cold gun; today they run only when v > 0.
- **`CVARINFO.txt`:** add `dd_heat_pulse_time 0.12`, `dd_heat_pulse_inject 20` (the pulse/20 divisor),
  `dd_heat_pulse_centre 0.25`, `dd_heat_pulse_radius 0.35` and `dd_heat_pulse_scale 1` (a global look option, like
  `dd_heat_shift_scale`). `dd_heat_tau` stays only as the fallback τ.
- **Shaders:** in `heat_warp.fp` and `GLDEFS.txt`, add `uPulse` and the centre weight. `heat_buffer.fp` needs no change,
  because `uInject` already scales the injection. Nothing new is drawn for rockets: their pulse is the existing heat
  distortion.
- Delete the review presets once the values are set (card "What remains", item 1).

## Owner answers (2026-12-10)

Owner's words: "that's fine on hurricane cannon Lightweaver as cold energy fine. I guess biggest fucking gun can go to 350 that's fine. I think we have 350 because it's base + the 300. Well, either way it's fine."

- Hurricane Cannon and MIRV Launcher: small barrel heat as proposed (100 / 80).
- Lightweaver: stays the cold energy gun (70).
- Biggest Fucking Gun burst: 350 is fine.

Next (owner): a test batch with every weapon in the sample table plus a double shotgun and a heavy shotgun, plenty of ammo, these heat values implemented, for play-testing.
