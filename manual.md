# Doomerfall player manual

What players need to know to play Doomerfall. Started 2026-11-25 with one fact; more will be added.

## Keys

These keys are set the first time you play with Daggerfall. A key you already bound to something else keeps it, and
an action you already gave a key keeps that key. Rebind any of them in Options, Customize Controls (the Daggerfall
actions are under **Doomerfall Controls**). Plain Doom games keep Doom's own keys.

| Keys | Does |
|---|---|
| W / A / S / D | Forward / left / back / right |
| Left Shift | Run |
| Caps Lock | Toggle always run |
| Space | Jump |
| Left Ctrl | Crouch, and hotkey modifier |
| X | Toggle crouch |
| 1 to 0 | Hotkeys 1 to 0 |
| Left Alt, Right Alt, Right Ctrl | Hotkey modifier (either Ctrl or either Alt picks the hotkey's Ctrl or Alt square) |
| Left / right / middle mouse | Fire / alt fire / zoom |
| Mouse wheel | Previous / next weapon |
| R | Reload |
| F | Kick |
| G | Cast spell |
| V | Change ammo |
| Q | Info |
| E | Interact (Use) |
| T | Fast travel |
| H | Transport |
| Z | Rest |
| N | Find NPC |
| Tab | Four-way menu (automap on plain Doom maps) |
| Y | Status |
| I | Inventory |
| J | Journal |
| K | Skills |
| L | DRLA PDA |
| C | Character sheet |
| B | Spellbook |
| M | Map |
| Esc / ` / Pause | Menu and close / console / pause |
| F1 / F2 / F3 / F4 | Help / save menu / load menu / options |
| F5 / F6 / F7 / F8 | Display options / quick save / end game / toggle messages |
| F9 / F10 / F11 / F12 | Quick load / quit / brightness / co-op view |
| - / = | Screen smaller / bigger |
| [ / ], wheel tilt | Previous / next Doom item |
| Enter | Use Doom item |
| \ | Scoreboard |

## The screen (HUD)

- **Top left:** the faces of people you are escorting or have rescued for a quest.
- **Top centre:** the compass. Under it, every message: Daggerfall's and pickup messages share one place.
- **Bottom left:** your portrait, Daggerfall's three bars (red health, green fatigue, blue magicka; a loss leaves a dark trail that drains away, a gain shows in a light colour while the bar rises into it) and beside them, in the same colours, current/maximum health, fatigue and magicka, top to bottom (such as 45/60).
- **Bottom centre:** your hotkeys 1 to 0, each number with one item: the item you hold if it came from that number,
  otherwise the number's first item, which is what pressing it draws. The number of the item in your hands is gold. A
  number with nothing usable (or only Ctrl/Alt hotkeys) shows no item. Press a number and, for a moment, all its items
  stand stacked above it, the first at the bottom and the one being drawn bigger. The row only shows your hotkeys; they
  work as before.
- **Bottom right:** your weapon's picture and name, the loaded ammo's name and icon, and the ammo counts. A gun with a
  magazine shows the rounds in the magazine above the rounds you carry; other guns show just what you carry. Fists and
  melee weapons show no ammo.

The HUD always looks the same: the screen size keys can shrink the view, but not change the HUD. The crosshair setting
works as usual. Design target: 1920x1080 and higher.

## Health

Your maximum HP comes from your Endurance and your level:

- You start with **50 + your Endurance** HP.
- Each level after the first adds **your Endurance / 15** HP.
- It always uses your current Endurance. Raising Endurance later counts for all your past levels too.
- When your maximum HP goes up (a level, more Endurance), your current HP goes up by the same amount. When it goes
  down, your current HP is lowered only if it is now above the new maximum.
- Spells and effects that fortify or drain Endurance count while they last: Fortify Endurance raises your maximum HP
  until it wears off, and Drain Endurance lowers it until it is healed.

**Healing restores three times as much HP as in Daggerfall**: resting, healing potions and spells, regeneration,
health transfer and vampiric effects, and tavern food and drink. Maximum HP does not change, and full heals (such as a
temple's free healing) are still full. Spell and potion descriptions still give Daggerfall's numbers.

Your class gives an **Endurance (and max Endurance) bonus**: it raises your starting Endurance and how high your
Endurance can go (past 100 for tough classes). A Barbarian gets +17, a Warrior +12, a Mage -2.

| Endurance | Level 1 | Level 10 | Level 20 |
|---|---|---|---|
| 30 | 80 | 98 | 118 |
| 50 | 100 | 130 | 163 |
| 75 | 125 | 170 | 220 |
| 100 | 150 | 210 | 277 |

### Extraction Playtest (special flag)

When the game starts, a **Special flags** window lets you tick **Extraction Playtest**. The flags you tick belong to the
next character you create: that character keeps them for good, in every save. Loading a save always uses that game's own
flags, whatever you ticked at startup. With Extraction Playtest on:

- Dying is a **blackout**. You wake up in the City of Daggerfall, or at your homebase, and every item you carried is
  destroyed for good: your gear and the gold you carry. Quest items stay with you. What you own but don't carry stays
  too: your bank gold, houses, ship, horse and wagon, and what's in the wagon. So do your skills, attributes and spells. Monsters you killed stay dead.
- **Set Homebase** (U by default) makes the spot you stand on your homebase. It only works outdoors in a town that is
  not hostile to you. If the town turns hostile later, it is still your homebase.
- You **cannot save or load** during play. Save Game opens a menu with **Save and Exit**, which saves and quits; load
  that save from the title to carry on. Autosaves are made as usual, and only the newest two are kept.

## Levelling up

Your level comes from your skills, as in Daggerfall. Not every skill can be trained by use yet:

- **Fighting trains the skill of the weapon you use.** Every 250 damage you deal with a weapon counts as one use of
  its skill (Shotguns, Automatics, Explosives, Pistols, Rifles, Energy Weapons, Melee, or Hand-to-Hand for your fists).
  Dodging and the magic schools do not improve from fighting yet.
- **Climbing** counts each climb, and so do **Running** and **Backstabbing** (see below). What you do in Daggerfall's own windows counts
  as in Daggerfall, such as **Etiquette** and **Streetwise** when talking to people, **Mercantile** when buying and
  selling, **Pickpocket**, **Medical** when resting, and **Lockpicking** (see Talking, trading and stealing).
- You can also **buy** skill points with **Skill XP** (see "Skill XP and the Skills menu"). Bought points count
  towards your level just like trained ones, and a level earned that way is granted straight away.

**Running** improves the more time you spend running, at half the rate it does in Daggerfall: about
1.5 practice uses per second of running. Running means holding **Run** (or having **Always Run** on) while you actually
move. Walking, standing still, holding Run without moving, or running straight into a wall does not count (sliding
along a wall does, because you are still moving). Time with the game paused never counts, and neither does time spent
with **Horse** or **Cart** chosen in the transport menu. Running does not make you faster in Doom yet.

**Backstabbing** makes your hits on enemies that have not noticed you hit harder: normal damage at skill 0, rising
evenly to **five times** the damage at skill 100 (three times at 50). It works with every weapon, guns included, and
stacks with your other damage bonuses (ammo and weapon material). An enemy has noticed you once it is after you, is
fighting anything else, or has heard you: any noise you made before this attack (an earlier shot, for example) puts it on
alert, even if it has not found you yet. Only the noise you make in the first second after you start the attack
does not count, and that second includes any spin-up: a weapon that spins up for most of a second gets only the rest
of that second of firing. Noise after that first second does count, even in the same held burst. A reload in the
middle of a burst is not a fresh start, and a new shot after your weapon is ready again is a new attack, so an enemy
that heard the earlier shot is alert. This way a loud gun can still land a sneak shot on an enemy that had not heard
you before. Your first hit wakes it up, so the bonus is for the opening hit: every pellet of one shotgun blast that lands together counts, the next
shot does not. Each such sneak hit also practises Backstabbing, ten times as much as a hit practises a weapon skill in Daggerfall.

A skill goes up **the moment** you have practised it enough, in the middle of a fight if that is when it happens. No
practice is wasted: practice beyond what the point needed counts toward the next point, and enough practice for two
points gives two.

When a skill goes up by a point, you hear Daggerfall's fanfare and the top of the screen says **"Your <skill> skill
has improved."** If several skills go up at once, the fanfare plays once and each skill gets its own message.

A new **level** waits until you **rest** (see Resting) or **fast travel**. Your skill points count toward it as soon as
you earn them, so nothing is lost however long you wait, and if you have earned more than one level by then, you get
every one of them at that rest, one after another.

When you have earned a level, Doom's HUD says **"You have reached level N"**, and Daggerfall's character sheet opens
by itself inside Doom (after you wake up, or when you arrive):

- Your level and maximum HP have already gone up.
- You get a few **bonus points** (usually 4 to 6) to add to your attributes. Click an attribute, then click the
  small **up arrow** to its right to add a point to it (the down arrow takes one back). The number between the
  arrows is how many points are left.
- Click **Exit** when all the points are spent. If you try to leave earlier, Daggerfall reminds you to spend them.

You are back in Doom with the new attributes in effect.

## Attributes

What your attributes do now. They use your current value, so spells and effects that fortify or drain an attribute
count while they last.

- **Strength:** your melee hits do more damage: +1% per point, so +50% at 50 and double damage at 100. Melee means
  your fists and kicks and weapons that use the Melee skill, such as the chainsaw, the Ripper and the Energysaw.
  Strength also changes the damage of shotguns, explosives and automatic weapons: 20% less at 0, normal at 50, 20%
  more at 100. Other guns don't get it. What counts is the weapon that made the attack, so a rocket you fired
  still counts as an explosive if it lands after you switch to your fists. Strength above 100 counts as 100.
- **Agility:** changes the damage of every gun: 10% less at 0, normal at 50, 10% more at 100. Rifles and pistols get
  that much again, so they range from 20% less to 20% more. Fists and melee weapons don't get it. You also reload and
  switch weapons faster: up to 40% faster at 100 (20% at 50). Agility does not let you dodge. Agility above 100
  counts as 100.
- **Speed:** how fast you walk, run and climb in Doom. 50 is normal speed; 0 is 25% slower and 100 is 25% faster.
  Climbing is a third of your walking or running speed (doubled by a Climbing effect). Speed does not change how high
  you jump. Speed above 100 counts as 100.
- **Endurance:** raises your maximum HP (see Health).
- **Willpower:** changes the damage you take in combat and from the environment (monsters, your own explosions,
  harmful floors, crushers, falls): 20% less at 100, normal at 50, 20% more at 0. It is applied last, after armor and
  resistances. Willpower above 100 counts as 100. It also affects your ability to cast spells.
- **Luck:** every monster or town guard that dies, whoever killed it, has a chance to drop ammo: half your Luck, in
  percent (25% at 50, 50% at 100; no chance at 0). The ammo is one small dropped pickup, of the usual materials for the
  area. Its type is random, never chosen for your gun: bullets are most common, then shells, rockets less often and
  cells rarely (the same mix as ammo lying in dungeons). Each monster's roll is fixed by the world, like the rest of its
  loot; guards called again to the same building are new guards with their own rolls, not a replay of the last ones.
  Loading a save does not reroll anything: the same kills after a load drop the same way. Summoned and revived monsters never drop anything. Luck never
  changes what else monsters drop.
  Above 50, Luck also gives you a chance for a super critical hit that does 5 times the damage: 0.1% per point
  above 50, so 5% at 100 and none at 50 or below. Each bullet, pellet, punch or projectile hit rolls once. An
  explosion rolls once, and a lucky explosion is critical on everything it hits. Burning and other damage over time
  is never critical. Luck above 100 counts as 100. Luck keeps all its usual Daggerfall effects too.
- **Intelligence** and **Personality:** each makes your gun enchantments stronger: the extra damage an enchanted gun
  deals (see Enchanted guns) is 25% less at 0, normal at 50 and 50% more at 100. The two multiply with each other and
  with everything else, so both at 100 deal 2.25 times the damage, and both at 0 a little over half. They are applied
  last, after every other bonus. Item info and the item maker show the damage at its base value, before these two. They cost nothing: the enchantment's pool drains and refills at the same rate and the
  gun wears just as fast, whatever your Intelligence and Personality. Values above 100 count as 100. Both also work as
  in Daggerfall (Intelligence sets your spell points; Personality helps when talking, trading and dealing with people).

On the character sheet (C), left-click an attribute to read Daggerfall's description followed by what it does in
Doomerfall: the rule, its formula, and what your current value gives you.

## Weapon skills

Doomerfall adds seven weapon skills to your character sheet: the gun skills **Shotguns**, **Automatics**,
**Explosives**, **Pistols** and **Rifles**, plus **Energy Weapons** and **Melee**. The monster languages (Orcish, Harpy, Giantish, Dragonish, Nymph, Daedric, Spriggan, Centaurian,
Impish) are gone: you can no longer calm monsters by speaking to them.

- Most weapons belong to one of these skills; a few belong to two (see "Weapons that belong to two skills"). Shotguns covers shotguns, Automatics covers chainguns, miniguns and
  other rapid-fire guns, including the Uzi and its variants (except the Plasma Uzi, which is still a Pistol and an Energy Weapon), the Assault Rifle Chaingun, Assault Rifle Minigun and Autocannon, Explosives covers rocket, missile and grenade launchers, and Pistols covers every pistol
  and revolver, including plasma pistols and pistols that fire shotgun shells. Rifles covers ballistic
  semi-automatic and single-shot rifles that are not explosives, energy weapons, shotguns or pistols.
- No rifle counts as a pistol.
- Governing attributes, as shown next to each skill on the character sheet: Shotguns, Explosives and Melee use
  Strength; Automatics, Pistols, Rifles and Energy Weapons use Agility. As in Daggerfall Unity, a skill's governing
  attribute is only shown there: raising the attribute does not make the skill advance faster.
- **Energy Weapons** covers guns that use cells (plasma rifles, lasers, railguns, BFGs) and energy guns that recharge
  instead of using cells (the nuclear plasma guns and BFGs), even when they fire like an automatic. Energy pistols and
  energy shotguns belong to two skills (below).
- **Melee** covers the chainsaw and other melee weapons, such as powered saws, the Ripper and the Dragonslayer sword. Your bare fists are not
  Melee: they use Hand-to-Hand, as in Daggerfall.
- Melee is a placeholder for now: it shows on the sheet, can be trained and is saved, but has no perks yet.
- The Fighters Guild trains all seven weapon skills.
- The item maker's Enhances Skill power can raise any of the seven weapon skills, like any other skill.
- Old powers that enhanced a monster language now enhance another skill instead, the same one every time: Orcish
  Medical, Harpy Jumping, Giantish Pistols, Dragonish Melee, Nymph Stealth, Daedric Backstabbing, Spriggan
  Restoration, Centaurian Thaumaturgy, Impish Hand-to-Hand. So a Fire or Frost Daedra soul bound into an item adds
  Enhances Backstabbing, and "of Venom Spitting" items enhance Melee.
- A character imported from a classic Daggerfall save starts the weapon skills untrained; their old language values
  and practice are not carried over.
- Automatics, Explosives, Shotguns and Pistols change how their guns behave (see "Automatics", "Explosives",
  "Shotguns" and "Pistols" below). The other gun skills do not yet.

### Class skills

Every class lists Doom weapon skills in place of Daggerfall's weapon skills. Each class has its own hand-made list,
with at least one gun skill and usually two or more chosen to fit it. A Warrior's primary skills are Shotguns,
Automatics and Melee, an Archer's primary skill is Rifles, and a Mage carries Pistols and Energy Weapons as minor skills.
Destruction, Hand-to-Hand and Dodging stay where they were. Critical Strike and the monster languages are gone from
every class, replaced by other skills, for example Running for the Assassin and the Monk.

- The custom class maker offers the seven Doom weapon skills instead of Short Blade, Long Blade, Axe, Blunt Weapon and
  Archery, and no longer offers Critical Strike.
- A custom class from an older save converts by a default rule: Short Blade becomes Pistols, Long Blade Automatics,
  Axe Shotguns, Blunt Weapon Melee and Archery Rifles. If the class already has that skill, it takes the first one it
  lacks of Pistols, Shotguns, Automatics, Rifles, Explosives, Energy Weapons and Melee. A language becomes Etiquette,
  Streetwise, Mercantile or Medical, and Critical Strike becomes a weapon skill or Running.
- An older save loads at the same level, with the same progress towards the next level. The class lists change to the
  new ones, but your skill values are kept as they were.

### Doomguy

When guns are in the game, the class list offers a 19th preset class, **Doomguy**, after the Knight and before Custom.

- Primary skills: Energy Weapons, Automatics, Explosives.
- Major skills: Shotguns, Pistols, Hauling.
- Minor skills: Rifles, Running, Jumping, Climbing, Swimming, Hand-to-Hand.
- 19 hit points per level, which gives +11 to Endurance and to its maximum, and the lowest magicka a class can have:
  spell points are half your Intelligence.
- Disadvantages: Forbidden material: Elven and Forbidden material: Mithril. As for any class with a forbidden material,
  Doomguy cannot equip Elven or Mithril weapons or plate armor.
- Advancement multiplier 0.77, so skills and levels advance at about the pace of the Warrior (0.75) and Knight (0.79).
- Starting attributes are the Warrior's. Doomguy has no special advantages and no other disadvantages.
- Doomguy's biography questions, starting sword and (lack of) starting spells are the Warrior's. The starting gun
  follows the usual rule below, so a Doomguy usually starts with a chaingun or a rocket launcher.

### No Doom class

Your Daggerfall class is your only class. New Game goes straight from Doom's menu to Daggerfall's character creation,
with no Doom Roguelike Arsenal class menu, and your Doom character has no DRLA class perk (no Marine Ammochain and the
like). You start with fists and a gun chosen by your best gun skill (below). Perks come from your skills.

### Your starting gun

When guns are in the game, a new character starts with the most basic gun of their highest gun skill, instead of the
pistol. The pistol's usual starting bullets (60 with the Doom Roguelike Arsenal, 50 without) set the ammo:

| Highest skill | Starting gun | Starting ammo |
|---|---|---|
| Pistols | Pistol | 60 bullets (50) |
| Rifles | Bolt-Action Rifle | 60 bullets (50) |
| Automatics | Chaingun | 60 bullets (50) |
| Shotguns | Shotgun | 20 shells (16) |
| Explosives | Rocket launcher | 12 rockets (10) |
| Melee | Chainsaw | none |
| Energy Weapons | Plasma Rifle | 30 energy cells (25) |

- With the Doom Roguelike Arsenal you get its version of the gun; without it, stock Doom's. The Bolt-Action Rifle is the
  same either way.
- Only these seven skills count. Hand-to-Hand and Daggerfall's old weapon skills don't.
- Your skill values decide, whether or not the skill is one of your class skills. A class with none of the six as a
  class skill gets the gun of whichever of them rolled highest.
- **A tie gives you every tied gun.** Ammo of one kind is not doubled: Pistols and Rifles tied at 30 give a pistol, a
  Bolt-Action Rifle and 60 bullets. The first gun in the table's order is in your hands; the others are on their number
  keys.
- Each starting gun goes on its usual number key (pistol 2, shotgun 3, chaingun and Bolt-Action Rifle 4, rocket launcher
  5, chainsaw on 1 after your fists, plasma rifle 6).

## Skill XP and the Skills menu

You earn **Skill XP** by hurting things in Doom: **1 Skill XP for every 100 damage** you deal, added up across
everything you hit. Monsters, guards and townspeople all count. Damage beyond what kills a target does not count, so
a rocket into a small monster is worth only that monster's health. Each target is worth its full health at most once,
even if it heals or is brought back to life. Your own allies are worth nothing.

Spend Skill XP in the **Skills menu**. Open it with **K** in Doom, or click **SKILLS** at the bottom of the
character sheet (C). Rebind the key in Options, Customize Controls, Doomerfall Controls, "Open Skills".

- The left side lists every skill you can raise, with its current value. Click one (or use the arrow keys).
- The right side shows that skill's **price for its next point**, the **BUY POINT** button, and all four of its
  **perks** (at 25, 50, 75 and 100). Perks you already have are marked with a star and shown in gold.
- Points get expensive. The price grows with the skill's value and your level, and depends on your class: classes
  that learn quickly in Daggerfall pay less. Every skill costs the same at the same value, whichever it is.
- Most of your growth still comes from using your skills. Skill XP adds about a quarter on top.
- A skill at 100 cannot be raised, and once any of your primary skills reaches 100, the others stop at 95, as in
  Daggerfall.
- If the points you buy earn a new level, you get it when you close the menu: the character sheet opens (or you
  return to it, if you opened the menu from there) and you assign your attribute points as usual.
- While a level-up is waiting for you to assign its attribute points, you cannot buy skill points. The SKILLS
  button on the sheet does not open the menu then. If you open the menu with its key, BUY POINT is greyed out until
  you assign the points on the character sheet.
- Your Skill XP is kept in your save.

## Perks

A skill earns a **perk** when it reaches 25, 50, 75 and 100. You can read every skill's perks in the Skills menu.

- When you earn a perk, the game pauses and a window tells you what the perk does. Click to close it, and play
  carries on.
- If the skill rises while a menu is open, for example while training or travelling, the window appears once
  you are back in the game. Several perks at once share one window.
- Loading a save does not show perks you already have.
- So far, Jumping and the gun skills (Shotguns, Automatics, Explosives and Pistols) have perks. The window says when a perk
  does not work yet.

**How damage bonuses stack.** Percentage damage bonuses from your attributes and skill perks add together, then
multiply your damage once: a shotgun at Shotguns 100 (+75%), Strength 100 (+20%) and Agility 100 (+10%) does
+105%, about 2 times the damage. A few bonuses multiply on their own instead: your weapon's and ammo's material,
Backstabbing, the Pistols fire-rate multipliers, Luck's 5x super critical hit, and the Rifles bonus damage and
cripple bonus. Flat extra damage that counts as the bullet's own (Automatics 50, Rifles 25) is raised by all of them;
the Pistols 100-damage bonus is always just 100.

### Automatics

Automatics covers chainguns, miniguns and other rapid-fire guns, such as the stock chaingun and the Battle Rifle. The
Uzi and its variants are Automatics too.

- **Damage:** automatic guns do more damage as the skill rises, up to 60% more at 100.
- **25, burst fire:** the first 3 shots of each burst do 30% more damage. Let go of the trigger, even for a moment,
  and the next 3 shots get the bonus again. Holding the trigger down never restarts it, however slowly the gun fires,
  so short bursts hit harder.
- **25, ammo:** every third shot uses no ammo. The count starts again when you put the gun away.
- **50:** every second shot uses no ammo (this replaces the 25 saving).
- **50, fire-rate bonus:** every automatic gun has a speed of its own, set by the time between its shots, and gets
  a bonus to match ("tics" are Doom's 1/35-second steps; the gun's own speed, without mods):
  - **Slow guns** (4 or more tics between shots, such as the Battle Rifle and the stock chaingun): each bullet does
    25 more damage and passes through one more enemy, hitting the next one behind with full damage. Each bullet also
    shows a small, quick fiery pop where it hits; it is only a look and does no extra damage.
  - **Medium guns** (3 tics, such as the Uzi): each bullet does 7 more damage and passes through one more enemy.
  - **Fast guns** (1-2 tics, such as the minigun and the Thompson): each shot has a 10% chance to fire one extra
    bullet for free, a copy of the shot's own bullet with the same damage and spread.
  - The extra damage counts as part of the bullet's own damage, so every percentage bonus increases it too.
  - A gun with firing modes counts at the speed of the mode you use: the Grammaton Cleric Beretta is a slow gun in
    single and full-auto fire and a fast gun in burst fire. An alternate fire that shoots has its own speed. A gun
    that spins up counts at full speed.
- **75:** each hit makes the enemy take 1% more damage from everything, yours and anyone else's, up to 15%. It never
  wears off for that enemy.
- **75, suppression:** each hit slows the enemy's movement by 5% more, up to 40%. Its attacks are not slowed. The
  slow fades away over 5 seconds after your last hit, and a new hit adds to what is left.
- **100:** automatic guns use only 1 ammo for every 4 shots. Each hit now makes the enemy take 2% more damage from
  everything, up to 30% in total.
- The bonuses add up: a burst shot at 100 does +60% +30% = 1.9 times the damage, before your other bonuses join in.
- Only hits from the automatic gun itself get these bonuses. A rocket, grenade or exploding barrel that goes off while
  you hold an automatic gets nothing. A shot from an automatic gun keeps its bonus even if you switch weapons, or
  save and load, before it lands, and so does anything the shot sets off (its explosion or fragments).
- These only work in the Daggerfall world. Your current skill counts, so an effect that lowers or raises the skill
  changes them too.

### Explosives

Explosives covers rocket, missile and grenade launchers, such as the stock rocket launcher and DRLA's Rocket Launcher.

- **Damage:** explosive weapons do more damage as the skill rises, up to 60% more at 100, both to the enemy a rocket
  hits and to everything its blast reaches.
- **25:** your own blasts hurt you 95% less.
- **50:** the enemy a rocket or grenade hits directly takes 50% more from that impact. The blast around it does not
  get this bonus.
- **75:** your own blasts hurt you 99% less.
- **100, Inpulsa's Broken Heart:** an enemy your explosives kill explodes for a quarter of its maximum health, hurting
  everything nearby (about a rocket blast's reach). Enemies killed by that blast explode too, each time at half the
  strength of the blast before. These blasts never hurt you, but they do hurt anyone else nearby, townspeople included.
  Big monsters make big blasts, so killing a large demon in a crowd can clear the crowd.
- In a big pack the blasts go off in quick succession over a few moments, not all at once.
- Only your explosive weapon's own shots count, including anything they break into, such as a cluster rocket's
  pieces. An exploding barrel or another gun's shot gets nothing. A rocket keeps its bonuses if you switch weapons
  before it lands.
- These only work in the Daggerfall world. Your current skill counts.

### Shotguns

Shotguns covers shotguns, such as the stock shotgun, the Double Shotgun, the Assault Shotgun and the Autoshotgun.

- **Damage:** every pellet does more damage as the skill rises, up to 75% more at 100.
- **25:** shotgun pellets spread 20% narrower, so more of each blast lands at range. This works for every shotgun,
  including those that fire energy balls.
- **50:** shotguns fire 50% more pellets.
- **75, knockback:** a shotgun blast staggers the enemy and shoves it away from you, on top of the push the pellets
  already give. A full Double Shotgun blast throws a man-sized enemy about 10 feet farther than its pellets alone
  would. Slow shotguns shove much harder than fast ones: what counts is how many shots the gun really gets off over
  time, counting its reloads, at its base speed (your reload perks do not lower the shove). The more pellets hit, the
  harder the shove, so it is strongest up close. Big, heavy enemies move less, and a light shove does not stagger. An
  enemy knocked into a wall takes up to 200 extra damage, more the faster it hits. This happens once per shot, not once
  per pellet.
- **100:** shotguns fire twice as many pellets and reload about 35% faster, and the knockback (about 20 extra feet
  from a full Double Shotgun blast) and wall damage are twice as strong (up to 400). For a shotgun that pumps or
  reloads after every shot, such as the stock shotgun, the faster reload is the pump after each shot, so it fires
  about a quarter faster.
- Only pellets from the shotgun itself count. These only work in the Daggerfall world, and your current skill counts.
- Shotguns that fire energy balls instead of pellets, such as the Plasma Shotgun, use Shotguns only when it is higher
  than your Energy Weapons skill. Then their balls get the damage bonus and the knockback, but you do not yet get more
  balls per shot at 50 and 100. A ball still counts if you switch guns before it lands.

### Energy Weapons

Energy Weapons covers plasma, laser and BFG guns, such as the stock Plasma Rifle and BFG9000.

- **Damage:** every hit does more damage as the skill rises, up to 50% more at 100.
- **25, plasma burn:** an enemy you hit directly burns for half the hit's damage over 3 seconds. Burn stacks without
  limit. Hits that do not explode also splash 20% of their damage onto enemies right beside the one you hit. Guns whose
  whole cone of fire is wider than 5 degrees, such as the BFGs and their tracer rays, the Blasters, the Tristar Blaster,
  the Laser Shotgun and the plasma shotguns, splash 10% of each hit instead. Every hit of a multi-hit shot splashes:
  pellets or rays that strike the same enemy together make one splash of their combined share, and the BFG's ball and
  its later rays each splash. A railgun beam splashes 20% around every enemy it passes through.
- **50:** burn rises to the hit's full damage. Each direct hit first takes 20% of the enemy's remaining burn. Half of
  that hits the enemy at once (this part sets no burn). The other half **explodes**: every enemy within two thirds of a
  rocket blast's radius that the enemy can see, the enemy itself included, takes that much damage and starts burning
  for 40% of it. The explosion never hurts you, and it never sets off another explosion: hit those enemies to make
  their burn explode in turn.
- **75:** burn rises to 125%, and each direct hit takes 40% of the burn: still half at once and half as the explosion.
- **100:** burn rises to 150%. A direct hit still takes 40% of the burn, and all of it goes into the explosion.
- For example, at 75 a direct hit on an enemy with 100 burn left takes 40: the enemy takes 20 at once and 20 from the
  explosion, and every enemy beside it takes 20 and starts burning for 8 (the enemy that was hit too).
- Energy projectiles fly 15% faster at each of 25, 50, 75 and 100.

### Pistols

Pistols covers pistols, such as the stock pistol, the Pistol, the Handcannon and the Marksman Pistol. Rifles never count.

- **25:** pistols deal more damage the faster they fire: x2.5 for the fastest pistols, down to x1.5 for the slowest.
  Pistols reload 20% faster.
- **50:** pistols reload 40% faster. **Overkill:** when a pistol shot kills an enemy, the damage left over goes on through
  the body into the next enemy behind it, and on again if that one dies too, until the damage runs out. **Bonus
  damage:** every pistol shot uses up a 100-damage bonus, added to its damage if it hits; a miss wastes it. The bonus
  refills in half a second, so a pistol that fires a little slower than that gets it on every shot.
- **75: Deadeye.** Pistols deal more damage the slower they fire: x1.5 for the fastest pistols, up to x3 for the
  slowest. This multiplies with the skill 25 bonus, but not with the 100-damage bonus, which is always just 100.
  Pistols reload 60% faster.
- **100: Shrapnel.** Every pistol hit, and every overkill hit, bursts into 3 fragments that fan out behind the enemy in a
  30-degree V, each doing a third of that hit's damage, however far they fly. A fragment never hurts the enemy it came
  out of, and fragments do not burst again or carry overkill. A fragment locks on to an enemy that is almost exactly in
  its path. Fragment hits make a smaller splash than a bullet, because they are weaker.
- **Fast and slow pistols** are the same as for the Doom Roguelike Arsenal's Scout class. The slowest are the stock
  pistol, the Pistol, the Handcannon, revolvers and most plasma and laser pistols; the Combat Pistol and Storm pistols
  are a little faster; the Shredder Pistol is in the middle; the Plasma Uzi is nearly the fastest; the Marksman Pistol
  counts as the fastest. The Grammaton Cleric Beretta depends on its fire mode: single shots count as slow, burst as a
  little faster than the Shredder Pistol, and full-auto as fast. With both multipliers, a slow pistol does x4.5 damage
  and the fastest do x3.75.
- Overkill and fragments fly level from where the shot hit, and stop at walls like bullets.
- The stock Doom pistol has no reload, so the faster reloads do nothing for it; everything else works with it.
- These only work in the Daggerfall world, and your current skill counts.

### Rifles

Rifles covers ballistic semi-automatic and single-shot rifles, such as the Bolt-Action, Infantry, Lever-Action and Hunting rifles and the Doom Roguelike
Arsenal's Marksman, Sniper and Anti-Materiel rifles.

- Rifle damage rises with your Rifles skill: up to 60% more at 100.
- **25:** every rifle shot does 30 extra damage, raised by your other bonuses. Rifles reload 20% faster.
  **Cripple:** your hits cripple enemies. Each hit adds as much cripple as the share of the enemy's health it took (a hit
  for a tenth of its health adds 10%), up to 75%. A crippled enemy walks and attacks that much slower, until it dies.
  Every 2 seconds your next hit also adds an extra 10%, however weak it is.
- **50:** rifles reload 40% faster. A shot goes through the first enemy and hits one more behind it.
  **Bonus damage:** you get +100 and up to +100% damage over 2 seconds (but not more than 500 over 2 seconds). The bonus
  builds back up after each shot, hit or miss: wait 2 seconds for all of it; after 1 second you get half.
- **75:** crippled enemies take 2% more damage for every 1% of cripple, up to 150% more. This counts for damage from
  anything, so you can cripple a big monster with a rifle and finish it with another gun.
- **100:** a shot passes through every enemy in its path. The first enemy behind the one you hit takes full damage, and
  each one after that takes three quarters as much as the one before.
- A rifle whose shot is several bullets at once, like the Anti-Materiel Rifle, gets the extra 30 and the bonus damage
  once per shot on each enemy it hits. A shot that hits several enemies gives each of them both, with up to 500 bonus
  damage each. Rifles that already shoot through enemies, like the Gauss Rifle, keep doing so in their own way.
- These only work in the Daggerfall world, and your current skill counts.

## Hauling and carry weight

**Hauling** is a skill (governed by Strength) that lets you carry more. It takes the place of the old Centaurian
language. The Barbarian has it as a major skill; the Warrior and the Knight have it as a minor skill instead of
Swimming, and the Burglar and the Thief instead of Jumping. The custom class maker offers it, and every guild that
trains Running also trains Hauling.

**How much you can carry** (kg), worked out in this order:

1. Strength x 2 (a flat 2 kg per point).
2. Willpower: from -20% at 0 to +20% at 100 (no change at 50). Spells and items that raise your weight allowance add
   to this.
3. Hauling: +1% per point, up to twice as much at 100.
4. At Hauling 100: another 30% more (x1.3).

For example, with Strength 60 and Willpower 50 you carry 120 kg at Hauling 0, 180 kg at Hauling 50 and 312 kg at
Hauling 100. The character sheet and the inventory show your current limit.

**Perks:**
- **25:** ammo (Doom ammo and arrows) weighs 25% less.
- **50:** ammo weighs 50% less (in total, not on top of the 25%).
- **75:** gold weighs nothing.
- **100:** you carry another 30% more (step 4 above).

**Training:** Hauling improves while you run carrying a load. A full pack trains it at twice the rate of Running, half
a pack at the same rate as Running, and an empty pack not at all. Carrying more than your limit counts as a full pack.

## Magic

Spells are Daggerfall's: its spellbook (B), its spellmaker at the Mages Guild, its spell point costs and its
school skills.

- **Casting:** pick a spell in the spellbook. A spell cast on yourself is cast at once, as in Daggerfall. Press
  **G** (Cast Spell, in Options, Customize Controls, Doomerfall Controls) to cast your last spell again. Each cast
  spends magicka and counts as a use of the spell's school, as in Daggerfall, and plays a flash and a sound.
- **Only spells cast on yourself, and the spells on enemies below, work for now.** Other touch, target and area spells
  are refused with a message and cost nothing.
- **Spells on enemies: Paralyze, Ranged Attack Suppression (Silence), Pacify and Charm.** Each one hits the **nearest
  monsters within a radius for some seconds**. There is no chance to fail and no saving throw. A spell cast on
  yourself centers on you. A touch spell centers on the monster you touch (one within a punch's reach in front of
  you), or, with none in reach, on the spot a punch's reach in front of you. A target (range) spell flies ahead and
  centers where it lands.
  - The spell reaches the monsters a rocket's blast from that spot would: walls and closed doors stop it, and a big
    monster counts once its edge is inside the radius.
  - In the spellmaker, the three rows are **Seconds**, **Enemies** (how many monsters) and **Radius** (in metres).
    Each is "base + plus per N levels", like Daggerfall's numbers. The most you can set is 100 enemies, a 20 m radius,
    and 60 seconds for Paralyze or 120 seconds for the others.
  - **Cost:** spells on enemies cost fractions of a point of magicka (such as 0.15), so your magicka can hold
    fractions. More enemies and more seconds cost more, but the price grows more slowly past 10 of each. Your skill in
    the spell's school (up to 100) cuts the cost by up to half. Daggerfall's 5-point minimum does not apply.
  - Pack leaders and bosses get half the seconds. Titans and Daggerfall's quest monsters are immune, and they do not
    use up one of your enemies.
  - **Paralyze:** the monster cannot move or attack. Hitting it does not end the spell.
  - **Silence:** the monster cannot use ranged attacks.
  - **Pacify:** the monster stands idle. It wakes only when you hit it, and the others stay calm.
  - **Charm:** the monster fights its own pack and never you. It ends when you hurt it.
  - **Soul Trap** works the same way (enemies, seconds, radius). A trapped monster that dies while the trap lasts, by
    any hand, fills an empty Azura's Star or soul gem with its soul. Every monster has a soul, the pack's small fry
    included, and the gem shows the monster's name, for example "Soul Trap (Former Human)". Stronger monsters have
    stronger souls, which give more points in the item maker (Soul Bound). With no empty gem the soul is lost.
  - Spells you already had (from an older save) and the guild's spells get standard settings for their effect,
    because Daggerfall's old Chance and Duration numbers do not translate.
- **Azura's Star:** while you wear it empty, every monster you kill fills it, with no spell. Use it to release the soul.
- **Detect Enemy, Treasure and Magic** put marks on your automap for things within 40 m of you while the spell lasts.
- **Mark and Recall (Teleport)** work as in Daggerfall. Casting a Teleport spell asks **Set Anchor** or **Teleport**.
  Set Anchor marks where you stand: in a town, the wilderness, a building or a dungeon. You have one anchor, and a new
  one replaces it. Teleport takes you back to the anchor from anywhere, and the anchor is used up, as in Daggerfall.
  The anchor is kept in your saves. If the teleport cannot finish, a message says where it left you (where you
  were, or outside the anchor's building or dungeon), and the anchor is kept.
- **What works:** Heal and Fortify attributes, Heal Health, Fatigue and Spell Points, Regenerate, the Cures,
  resistances, Spell Absorption, Dispel Magic, Identify and Create Item work as in Daggerfall. So do:
  - **Levitate:** you fly. Jump goes up, Crouch goes down. You fly at Daggerfall's levitation speed, a little slower
    than walking (running still speeds it up).
  - **Slowfall:** you fall slowly, and falls do not hurt.
  - **Jumping:** your jumps are higher.
  - **Invisibility, Chameleon and Shadow:** monsters aim badly at you. The True kinds make monsters unable to
    target you at all. The Normal kinds end when you hurt a monster.
  - **Light and Mage Light:** a light follows you (it needs dynamic lights on in the video options).
  - **Free Action, Water Breathing and Water Walking.**
  - **Shield:** absorbs damage from every hit until its pool runs out. While it lasts, a gold **Shield left/max** line
    shows above your health, fatigue and magicka numbers.
- **Enchanted items** work as in Daggerfall: Cast When Used (use it from the inventory), Cast When Held, and the stat
  and utility enchantments. So do artifacts such as the Masque of Clavicus and the Oghma Infinium.
- Monster fireballs and other monster attacks are not magic for now: Spell Resistance and Spell Absorption do not
  stop them, but your resistance to their element does.

## Falling and jumping

In Daggerfall's world, falls hurt:

- A fall is measured from where you left the ground to where you land. A fall up to **3 times your jump height** is
  free; every metre past that costs **5 HP**. The better you jump, the farther you can fall: the free fall is 3.6 m at
  Jumping 0, 5.2 m at 25 and 6.2 m at 50. A 9 metre drop costs 27 HP at Jumping 0 and 14 HP at 50. Armor does not
  help.
- From **Jumping 75** you take **no fall damage** at all, from any height.
- A jump that lands where it started never hurts, however high it goes, double and triple jumps included.
- Grabbing a wall while climbing starts the fall over from there.
- Landing outdoors on a sea or lake tile never hurts, as in Daggerfall.
- While a **Slowfall** spell is active, falls do not hurt. If it runs out in mid-air, only the part of the fall after
  it ran out counts. Slowfall also makes you fall slowly.

Your **Jumping** skill (the permanent value on your character sheet) changes how you jump:

- Every point of Jumping makes your jumps 1% higher, up to twice as high at 100.
- **25:** a sudden boost of 25% more height on top of that (so at 100 your jumps are 2.25 times as high).
- **50:** double jump. Press Jump again in mid-air to jump once more, as strong as a jump from the ground. You can
  also use it after walking off an edge.
- **75:** no fall damage, from any height.
- **100:** triple jump. You can jump twice in mid-air.

Below 75, higher jumps also mean longer safe falls (above). Every jump trains Jumping, as in Daggerfall: each jump from the
ground and each double or triple jump in mid-air counts once.

## Swimming outdoors

The sea and lakes outdoors work as in Daggerfall. Walk onto a water tile and you swim. The water's edge is
Daggerfall's own, in the wilderness and in towns.

- Your view drops to the water line, and you move at **25% of your speed, plus 1% for every 2 points of Swimming**
  (75% at Swimming 100).
- You cannot jump or rest while swimming. The transport menu works as on land.
- Every game minute of swimming practises Swimming. On a failed Swimming roll that minute costs four times the usual
  fatigue (never for Argonians), so swimming with a low Swimming skill tires you quickly.
- A class with **Regeneration: In Water** heals 1 health every 4 game minutes while swimming.
- You cannot dive outdoors, so you never run out of breath there, as in Daggerfall.
- With **Water Walking** you walk on the water at full speed. Shallow water and docks are walked on, not swum.

## Footsteps

Your footsteps sound like Daggerfall's: **stone** in dungeons, on town streets and on walls, docks and roofs, **wood**
in buildings, **grass** on open ground (**snow** in winter where it snows), and a **splash** in water. You take one step
for every 2.5 m you walk or run, none while standing still or in the air, and one when you land. Crouching halves
their volume. The footstep volume slider in Doom's sound options scales them.

## Weapons that belong to two skills

Some guns fit two weapon skills, for example a laser shotgun is both a Shotgun and an Energy Weapon. Such a gun uses
whichever of its skills is higher, never both at once.

- **Pistols and Energy Weapons:** energy pistols, both the cell-fed ones (plasma pistols, the Plasma Uzi, the Baron
  Blaster, the Neural Stunner) and the self-charging ones (blasters, nuclear plasma pistols and the nuclear plasma
  revolver).
- **Shotguns and Energy Weapons:** energy shotguns, such as the laser shotgun, plasma shotguns and the nuclear plasma
  shotgun.
- **Pistols and Automatics:** the Grammaton Cleric Beretta, dual pistols with single, burst and full-auto modes.
- No other pair counts: a pistol that fires shotgun shells is only a Pistol, and an automatic shotgun is only a
  Shotgun.
- If both skills are equal, the gun uses its main skill: Pistols for an energy pistol, Energy Weapons for an energy
  shotgun.

## Your fists

- You always have your fists. Press **1** to raise them, and they use your Hand-to-Hand skill.
- Fists are not an item, so they never show in your inventory and can't be dropped, sold or lost.
- Fists always take the first square of hotkey 1. You can't remove or replace them there. Key 1's other squares
  take items as usual, and pressing 1 again moves on to them.
- Raising your fists only lowers your gun. Press the gun's key to raise it again, with its magazine as you left it.
- **Kick** with **F** (rebind it in Options, Customize Controls, Doomerfall Controls) whatever you are holding. It is the
  fists' kick: the same damage, reach, fatigue and boot effects, using your Hand-to-Hand skill and Strength, never your
  gun's skill, material or enchantments. Your gun keeps firing and reloading while you kick.
- Punches and kicks cost your Daggerfall **fatigue**, the number on your character sheet. A punch costs 0.04 (25
  punches make 1 point), a combo uppercut 0.2 and a kick 0.4. Some gloves and boots make their moves cost more or less.
- DRLA's stamina and its bar are gone, so you are never too tired to kick and your punches never weaken. Pickups that
  refilled stamina do not restore fatigue; their other effects still work.
- If your fatigue reaches zero you collapse, as in Daggerfall.

### Seeing a gun's skills

Select **Info** on a gun in your inventory to see which weapon skills it counts as. The description starts with the
gun's name and its types, for example "Plasma Rifle. Type: Energy" or "Laser Shotgun. Types: Energy, Shotgun". A gun
with two types uses whichever of those skills is higher (above). Doom Roguelike Arsenal guns also show a short
description from the arsenal's own notes, and every gun shows its material and weight.

- The types are Pistol, Shotgun, Automatic, Explosive, Rifle, Energy, Melee and Hand-to-Hand, one for each weapon
  skill.
- "Types: none" means the gun belongs to no weapon skill yet.
- A gun's types appear once its picture has loaded in the inventory. Until then the description shows only its name.

### Weapon materials

Every Doom weapon you can carry is made of a Daggerfall material, from Iron up to Daedric, and its material changes
the damage it does: Iron -10%, Steel and Silver no change, up to Daedric +60%. This includes melee weapons such as a
chainsaw. Only your fists have no material.

- An Iron weapon goes by its plain name, such as "Pistol". Every other material comes first, such as "Steel Pistol".
  Info still shows "Material: Iron".
- The guns a new character starts with are always Iron, like Daggerfall's starting gear.

### Enchanted guns

A Mages Guild item maker can enchant a gun like a Daggerfall weapon of the same material. A gun takes the name you type
there, as any enchanted item does; leave the name as shown and it keeps its plain "<material> <gun>" name. A gun dropped
on the floor keeps its enchantments, condition and name, and aiming at it shows that name. An enchanted gun on the
floor glows with a soft violet light, so you can spot it without aiming at it. Enchanted guns are always identified:
their name and powers show at once, with no need for the identify service.

- **Cast When Strikes with a damage spell** (Wizard's Fire, Ice Bolt, Fire Storm and the like) adds that spell's damage
  to every direct hit: a bullet, pellet, projectile, BFG tracer or melee strike. Explosions, burn and other follow-up
  damage add nothing. The item maker and the gun's info show the damage each hit adds, which is three times the spell's
  damage on a sword, before Intelligence and Personality (see Attributes), which then scale what each hit deals but
  not what it takes from the pool. Fire is Thermal damage.
- Each such enchantment has a pool. A full pool lasts about 30 hits and refills from empty to full in 15 seconds. A
  fast-firing gun empties it in a second or two and then adds less; a slow gun never runs dry. A gun may carry several
  damage enchantments, each with its own pool. A put-away gun's pool waits where it was, and so does a dropped gun's:
  dropping a gun and taking it back does not refill it. A dropped gun also keeps the ammo tier it was loaded with.
- Guns have a condition, shown in their info. Enchantment damage wears the gun very slowly. At 0 the gun still fires,
  but its enchantments do nothing until it is repaired.
- The item maker does not offer a gun the weapon enchantments that do nothing on it yet: Potent Vs, Low Damage Vs,
  Vampiric when strikes, and Cast When Strikes with any spell but Wizard's Fire, Ice Bolt, Ice Storm and Fire Storm
  (Wildfire's damage over time does not work on guns either). Swords, armor and other items are offered the same
  enchantments as before. A gun that already has one keeps it, and its info still lists it.

## No shields (for now)

Shields are out of the game until they work in Doom's combat. Shops don't sell them, enemies and treasure don't
drop them, and no new character starts with one. A shield in an older save stays in your inventory, where you can
carry, drop or sell it, but you can't equip it ("Shields cannot be used."). If it was in your hand, loading the save
takes it off. A shield on a hotkey only shows the same message.

The two quest shields, Auriel's Shield and Spell Breaker, now come as legendary Doom guns that keep the shield's
name, material and enchantments (see "Every weapon is a Doom gun").

## Every weapon is a Doom gun

With guns on, you never find, buy or receive a Daggerfall weapon. Wherever Daggerfall would give you one (treasure, a
corpse, a shop shelf, a house's chest, a guild's magic items, the Create Item spell, your new character's starting
weapon) you get a Doom gun of the same material instead. Common guns are the most frequent and legendary ones the
rarest; a poor shop never stocks a gun rarer than its quality allows. A magic weapon's enchantments and name go with
the gun, a worn weapon becomes an equally worn gun, and an unidentified one stays unidentified. Arrows come as the same
number of bullets. Your character's starting weapon becomes a common gun beside the starting kit.

## Rifles

Doomerfall's own rifles are always in the game, fire one shot per trigger pull, load from bullets and reload with the
reload key (or by pulling the trigger on an empty magazine). They count for the Rifles skill.

| Rifle | Rarity | Magazine | Handling |
|---|---|---|---|
| Bolt-Action Rifle | common | 5 | Slowest shot, hardest hit, the most damage per bullet. Perfectly accurate. |
| Lever-Action Rifle | common | 10 | Between the two; reloads one round at a time. |
| Infantry Rifle | common | 8 | Fastest shot, lightest hit; reloads by itself after the last round. |
| Hunting Rifle | uncommon | 10 | 50% more damage than the common rifles. Alt fire (or zoom) toggles a 4x scope. |

The three common rifles deal about the same damage over time as the Doom Roguelike Arsenal's Battle Rifle, reloads
included. A character whose best gun skill is Rifles starts with the Bolt-Action Rifle.

With Schism installed, the rare **Heavy Rifle** can also appear in place of about a third of the Marksman Rifles: an
extremely powerful 11-round rifle whose rounds burst into flame and set monsters burning. Alt fire aims down the
sights (exact shots).

## Ammo pickups

Ammo comes in material tiers, from Regular through Steel, Silver and on up to Daedric. Higher tiers hit harder and
are rarer, but a pickup of any tier holds the same amount as a Regular one: a clip is 10 bullets, a box of bullets 50,
4 shells, a box of shells 20, 1 rocket, a box of rockets 5, a cell 20 and a cell pack 100. Ammo a monster drops holds
half (at least 1).

**Shops are where you buy ammo.** Every shop sells some, and restocks it every day. General stores are cheap and
basic: three or four kinds of Regular ammo, about 200 bullets, 80 shells, 20 rockets or 200 cells of each, and
sometimes a big stock of one Regular kind. Weapon smiths always have at least two kinds of
Regular ammo, but they deal mostly in higher tiers: lots of one material in several kinds (say Dwemer bullets, shells
and cells, about 200 bullets' worth each), and most have a specialty they carry a lot of, from 300 up to 2,000 bullets'
worth. Armorers are like weapon smiths, but most carry no Regular ammo at all. Other shops keep a small grab bag of a
few odd stacks, 30 to 50 bullets' worth each, of any kind and tier. Each shop has its own habits, which stay the same in
every game. Better shops stock more, bigger specialties and rarer tiers. Regular ammo costs 9 gold a bullet, 27 a shell,
90 a rocket and 90 a cell, before the shop's own prices. Energy cells are expensive on purpose. Higher tiers cost more per round. A cell or a rocket costs 90 gold at
Regular, 150 Steel, 210 Silver, 420 Moonstone, 450 Dwemer, 840 Adamantium, 960 Orichalcum, 1,200 Mithril, 1,350 Ebony and
2,250 Daedric. A bullet costs a tenth of that and a shell three tenths.

**Every shop has its own rhythm, the same in every game.** Some get a small delivery every few days; others get one
big delivery on a fixed day each week, fortnight or month, and their shelves thin out in between, so it pays to learn
when your favourite smith restocks. Shops other than pawn shops also have their own tastes in their regular goods:
specialists carry noticeably more of a few kinds (but never only those), generalists a bit of everything, and most of
those goods come from the shop's two or three regular suppliers, with a new one now and then. Pawn shops buy from
whoever comes through the door (estates, salvage, townsfolk), so they differ only in rhythm. Ammo is restocked every
day whatever the shop's delivery days. Goods nobody buys
stay on the shelf: cheap things sell to other customers within days, expensive pieces such as Daedric weapons can stay
for months.

**Every kind of ammo.** Regular ammo has no material, so it goes by its plain name: Bullets, Shells, Rockets, Energy Cells. Shells and bullets
of the other tiers each have a name of their own, below. Rockets and cells put the material first, such as Silver
Rockets. Every ammo's info in the inventory says what it does. Damage is compared with Regular ammo from the same gun,
and your gun's material, skills and attributes multiply it as usual.

**Shells**

| Tier | Name | What it does |
|---|---|---|
| Regular | Shells | Ordinary buckshot. |
| Steel | Steel Slugs | One heavy slug per barrel carries that barrel's whole blast, +20% damage. Much tighter spread, so it is accurate at range. |
| Silver | Silver Shells | Ordinary buckshot, +10% damage. |
| Moonstone | Fine Buckshot | Twice the pellets, each lighter: 30% more damage in total, at the gun's normal spread. |
| Dwemer | Dwemer Centurion Slugs | Two slugs per barrel, +35% damage in total. Tighter spread. |
| Adamantium | Adamantium Penetrators | Half the pellets, each far heavier, +20% damage in total. A little tighter, and every pellet passes into one more enemy behind, which takes full damage. |
| Orichalcum | Orichalcum Razor Buckshot | Ordinary damage, and every pellet that hits makes the enemy bleed for as much again over 3 seconds (200% in all). Bleeding stacks without limit. |
| Mithril | Mithril Buckshot | Ordinary buckshot, +40% damage, a tenth of the weight. |
| Ebony | Ebony Sand | Ten grains for every pellet, in a cloud twice as wide and tall as the gun's spread (at most 4.5 degrees wider each way). 400% damage up to 6 metres, then less: 300% at 12 m, 200% at 18 m, about 130% at 24 m, nothing from 36 m. |
| Daedric | Daedric Shells | +50% damage, every pellet passes into one more enemy, and every enemy hit burns for as much again over 3 seconds (300% in all). |

A Double or Quad Shotgun fires each barrel's slugs separately: both barrels of Steel Slugs are two slugs.

**Bullets**

| Tier | Name | What it does |
|---|---|---|
| Regular | Bullets | Ordinary rounds. |
| Steel | Steel Bullets | +20% damage. |
| Silver | Silver Bullets | +10% damage. |
| Moonstone | Gemini Rounds | Every round fires two bullets at 70% damage each (140% in all). The second flies a little wider than the gun's own spread, so the two can hit different enemies. |
| Dwemer | Dwemer Frag Rounds | +35% damage, and each hit throws three fragments behind the enemy, each worth a third of the hit. With Pistols 100 on a pistol, that makes six fragments. |
| Adamantium | Adamantium Bullets | +20% damage, and each bullet passes into one more enemy behind, which takes full damage. |
| Orichalcum | Orichalcum Small Gauge | Every round is a small shell of five pellets at 37% damage each (185% in all), spread like a shotgun's. The gun still counts as its own kind: a pistol is still a pistol. |
| Mithril | Mithril Bullets | +40% damage, a tenth of the weight. |
| Ebony | Ebony Black Powder | One bullet at 340% damage that passes into one more enemy, but the gun rests on its idle frame between shots, so it fires at half its normal speed. Reloading is not slowed. |
| Daedric | Daedric Bullets | +50% damage, each bullet passes into one more enemy, and every enemy hit burns for as much again over 3 seconds (300% in all). |

**Rockets and cells** add a plain damage bonus by material: Steel +20%, Silver +10%, Moonstone +35%, Dwemer +50%,
Adamantium +60%, Orichalcum +70%, Mithril +40%, Ebony and Daedric +100%.

**Weights.** Moonstone ammo weighs half as much as Regular, Mithril a tenth, and Dwemer and Ebony twice as much.

**How the effects add up.**

- Flat skill bonuses count once per shot: Gemini's two bullets and Small Gauge's five pellets share one.
- Passing through adds to the skills: with Automatics 50 or Rifles 50, an Adamantium bullet goes through two enemies
  instead of one.
- Daedric's burn is the same burn plasma sets, so plasma at Energy Weapons 50 or more can set it off.
- These effects come only from guns that fire bullets or pellets. A gun the ammo cannot change (one that fires
  projectiles or a rail, or a shotgun with a fixed pattern) gets the material's plain bonus above instead, with no
  other effect. Ebony Black Powder still makes such a gun fire at half speed.

**Changing ammo.** The **Change Ammo** control (**V**; Options, Customize Controls, Doomerfall Controls) loads the next tier
you carry for the gun in your hands. The gun reloads with it, and a notice such as "Loading Silver Bullets." shows at
the top of the screen. The HUD shows the loaded ammo's name and its icon, in its tier's colour, so you can always see
which ammo is in the gun.

Health, ammo and powerups lie around only in dungeons, about one or two per room. Houses, shops and other buildings
have none: rest to heal. Across all dungeons about 3 in 10 pickups are health, 3 in 10 bullets, a quarter shells, 1 in
10 rockets and a few energy cells, but each dungeon has its own leaning: some are full of shells or health and others short on health, a few are rocket or
cell caches. About 1 pickup in 50 is a powerup: Berserk, Partial Invisibility or a Light Amplification Visor, more
rarely a Soulsphere, and very rarely a Megasphere or Invulnerability. A dungeon's leaning is the same in every game.

Dungeons also hold Doom gear, in rooms and along long hallways, at about two thirds of the DRLA X rate (the rest of a
dungeon's loot is Daggerfall's): about one gun every twelve rooms, mostly common with an exotic now and then and the
rare tiers rarer still, plus weapon mod packs, extra powerups, backpacks, now and then a skull or a DRLA X item, and,
very rarely, a gizmo kit. Each lies on its own spot. Take them with Use.
Each dungeon leans toward one family of guns (pistols, shotguns, bullet guns, launchers, energy weapons or melee), and
a few are armories, where some health and ammo is a gun or mod pack instead. Shops are still the likeliest place to
find the rarest guns.

Pickups lying in a place are always the same ones each time you come. A pickup you take is gone for good: it does not
come back when you leave and return, or when you load a save.

## Gizmos

About 1 dungeon pickup in 50 is a packed DRLA X gizmo instead, and treasure piles sometimes hold one too. Most
dungeons have none, a few have many, and each favors one kind. Press Use to take one: it goes into your inventory.
Use it there to set the machine down in front of you. It stays where you put it, and once it has done its job it
stays used up. Shops do not sell gizmos.

- **Weapon Fabricator:** drop three Exotic or better weapons into it for a new Unique weapon.
- **Mod Pack Reviser:** drop four weapon mod packs into it for an Uncharged Mod Pack.
- **Mod Extractor:** drop a modded weapon into it to get its mod packs back. The weapon is destroyed.
- **Tome of Sins:** summons Corrupted Ones; kill them all for a reward.
- **Skull Shrine:** destroy corpses with Skulls to earn its rewards.

Drop items into a machine from your inventory while you stand next to it and face it.

## Selling Doom weapons

Every Doom weapon (DRLA, Doom, Heretic, Hexen and Schism) has a gold value and a weight. **Value** starts from the
Daggerfall weapon closest in role (a pistol is priced like a dagger, a shotgun like a broadsword, a rocket launcher
like a claymore, a BFG like a dai-katana), then goes up with the gun's material exactly as Daggerfall weapons do, and
with its rarity. A common gun is worth a fifth of that Daggerfall weapon in the same material, uncommon two fifths,
rare three fifths, very rare 1.2 times, and legendary twice: a Daedric legendary BFG is worth twice a Daedric
dai-katana. **Weight** depends on what the weapon is and how big it is: an Iron pistol about 1 kg, a shotgun 3 to 4
kg, a chaingun about 10 kg, a BFG 15 to 20 kg. Material changes it as it does Daggerfall weapons: Steel and Daedric
guns are a quarter heavier, Dwarven a quarter lighter, Ebony half the weight. Info on a gun shows its weight.

Weapon smiths, armorers, pawn shops and general stores buy Doom weapons, as they buy Daggerfall weapons. The gun you
are holding is not offered for sale; switch to another gun first if you want to sell it.

## Weapon mod packs

With DRLA, weapon mod packs are items you can buy, find and sell. **Common** packs (Power, Bulk, Agility, Technical)
are worth 600 gold; **rare** packs (Firestorm, Sniper, Nano, Onyx) 1,800. Each weighs 0.5 kg. They turn up only
where guns do, and rarely: about one pack for every 25 guns, and a rare pack about a third as often as a common one.
Shops that sell Doom guns sometimes have one, and a few shops (tinkerers) see them far more often than the rest. In
dungeons a pack sometimes lies beside a gun a monster dropped. The same shop day and the same kill give the same pack
in every game.

To fit one, hold the gun you want to mod and press the pack's hotkey, or Use it in the inventory (it is listed with
weapons; the inventory closes). It is fitted at once, with no second press, and the gun keeps the mod. If it cannot be
fitted (you have no gun in your hands, the gun can take no more mods, or that gun cannot take that pack), a message
says why and the pack stays in your inventory. Some combinations of mods let you assemble a different weapon, and the
game then asks: Fire confirms, AltFire declines.

The Onyx pack is for armor, not guns: it makes the Doom armor you are wearing indestructible. Doom armor cannot be worn
yet, so for now it can only be kept or sold. Info on a pack shows whether it is rare.

A pack you already had waiting in your combat inventory from an earlier version still works there: use it twice (the
first use asks, the second fits it).

## Light and darkness

- Dungeons are dark, as in Daggerfall: a dim glow everywhere, the dungeon's own torches and braziers, and a light you
  carry that reaches about 6 m around you. Monsters past your light and away from the dungeon's lights are hard to
  see. Muzzle flashes, explosions and the Light Amplification Visor still light things up.
- In dungeons, doors and other moving parts are as dark as the walls around them.
- Outdoors, trees, plants and monsters take the same daylight as the ground: they do not get darker with distance.
  At night and in snow everything outdoors is as dim as the ground.
- Outdoors at night (from when the town lights come on in the evening until they go out in the morning), in towns and
  in the wilderness, your carried light burns and lights the ground around you, as in Daggerfall. It does not burn
  inside buildings.

## Resting

Press **Z** (rebind it in Options, Customize Controls, Doomerfall Controls as **Rest**) to open Daggerfall's rest
window. Z is set for you only on a fresh install; if you played before resting existed, bind **Rest** there once.
It works as in Daggerfall:

- **Rest for a while**: rest for the number of hours you type.
- **Rest until healed**: rest until your health, fatigue and magicka are full.
- **Loiter**: pass the hours you type without recovering anything.
- Click **Stop**, or press the rest key again, to wake up early. Doom stays frozen while you rest; time passes in the world.
- **Resting restores HP three times as fast as in Daggerfall.** Fatigue and magicka come back at Daggerfall's rates.
  Resting also trains Medical.
- When you wake up, Daggerfall checks your skills, and you may level up (see Levelling up).
- People keep living while you rest or loiter. When the window closes, everyone is already where the new hour puts
  them, so nobody jumps to a new place after you look up.
- **Ambushes.** In a dungeon, a rest can be interrupted by an ambush, as in Daggerfall: it can only happen while
  monsters are on your trail (you were seen by a hunting monster, or tried to rest beside one, in the last 8 hours, and
  you have not killed one that was chasing you since). Daggerfall picks the enemy for the dungeon and its area level,
  and it arrives as a whole Doom pack near you. Its dead stay dead and its leader drops loot like any other.
  Ambushes are part of the world, not luck: resting in the same spot of the same dungeon at the same hour brings the
  same ambush, from the same place, even after you load a save.
  Outdoors there are no ambushes yet.

You cannot rest:

- with **hostile monsters nearby**: any monster that is after you and can see you, or any monster within about 12 metres, even one
  that has not noticed you. Hostile city guards count too. Daggerfall tells you enemies are nearby. Kill them or get away
  first: once the ones near you are dead, you can rest, even with more of the pack alive farther off.
- while **falling, climbing or swimming**.
- **outdoors inside a town's walls** (camping in town is a crime, and the guards come), or **inside a building**
  unless you rented a room there, own it, or belong to a guild that lets members rest in its hall.

## Character sheet and spellbook

**Tab** freezes the game under a four-way menu: Character (up), Magic (left), Inventory (right), Map (down); point and click, or press a direction twice (arrows or WASD), and Tab or Escape closes it or the window it opened.

Press **C** for Daggerfall's character sheet and **B** for your spellbook (rebind them in Options, Customize
Controls, Doomerfall Controls as **Open Character Sheet** and **Open Spellbook**). Doom stays frozen while either is
open.

- The character sheet works as in Daggerfall. Its **Spellbook**, **Inventory** and **Logbook** buttons open those windows
  on top of it, and closing them takes you back to the sheet.
- Clicking a quest's place in the logbook (from the sheet, from **J**, or from the sheet that opens when you level up)
  and answering Yes closes the menu and opens fast travel on that place, as if you had pressed the fast travel key.
  As with that key, you cannot travel from indoors. On a level-up sheet, spend your bonus points first.
- The spellbook works as in Daggerfall: browse your spells and their effects, sort, rename and delete them. B,
  Escape or **Exit** closes it.
- You need a spellbook in your inventory. Without one, you are told "You have no spellbook!"
- Choosing a spell cast on yourself casts it, as in Daggerfall. Spells cast on others (touch, target or area) and
  Teleport do not work yet: choosing one says so and costs nothing.

## Magic

Spells are Daggerfall's: make them at the spellmaker, keep them in your spellbook, and pay their magicka and skill
rules as in Daggerfall. Casting a spell trains its school (Restoration, Alteration and so on).

- **G** casts your last spell again (rebind it in Options, Customize Controls, Doomerfall Controls as **Cast Spell**).
  If a spell is waiting to be cast, such as one from a magic item, G casts that one. You need your spellbook to recast.
- For now only spells you cast on yourself work: healing, fortify and heal attributes, cures, resistances, spell
  absorption, regeneration, Shield, Dispel Magic, Identify, Create Item, Levitate, Slowfall, Jumping, Invisibility,
  Chameleon, Shadow, Light, Mage Light, Free Action, Water Breathing and Water Walking.
- **Levitate**: you fly. Look where you want to go; Jump and Crouch move you straight up and down. You fly at the same
  share of your speed as in Daggerfall, slower than you run.
- **Invisibility, Chameleon, Shadow**: monsters aim badly at you. The first time you hurt a monster, the normal kind
  ends. The **True** kind does not end that way, and monsters cannot target you at all; ones chasing you lose you.
- **Shield** absorbs damage from every hit until its pool runs out. The pool shows in gold above your health numbers.
- **Light** and **Mage Light** light up the area around you (needs dynamic lights on in the video options).
- **Jumping** makes you jump higher. **Slowfall** makes you fall slowly, and you take no falling damage.
- **Free Action** stops anything from freezing you. **Water Breathing** keeps you from drowning.
- Magic items work as in Daggerfall: equipped items that cast when held keep their spell on you, and using an item that
  casts when used casts its spell (one on yourself at once, others wait for G).
- Monster fireballs and other monster attacks are not magic for now: Spell Resistance and Spell Absorption do not stop
  them, though resistance to their element (fire, frost, shock, poison) still does.

## Status: where you are, the time and your health

Press **Y** for Daggerfall's status message, indoors or outdoors: where you are and the date and time, then, on the
next press, your health ("You are healthy.", or the diseases and poisons you suffer). Press Y or Enter, or click, to go
from the first message to the second and to close it; Escape closes it. Doom stays frozen while it is open.

Rebind it in Options, Customize Controls, Doomerfall Controls, **Status (location, time, health)**.

## Transport: foot, horse, cart, ship

Press **H** for Daggerfall's transport menu (rebind it in Options, Customize Controls, Doomerfall Controls as **Open
Transport**). Doom stays frozen while the menu is open. H, Escape or **Exit** closes it.

- It lists what you own as in Daggerfall: Horse, Cart and Ship are greyed out until you buy one.
- Choosing **Foot**, **Horse** or **Cart** works as in Daggerfall, and Daggerfall keeps the choice, in saves too.
  **Riding does not change how you move in Doom yet**, and Doom shows no horse or cart.
- **Ship** works as in Daggerfall: it takes you to your ship, and choosing it again on board takes you back to where
  you boarded.
- You can only open it outdoors, standing on the ground. Indoors you are told you cannot change transportation.

## Locked doors

Some dungeon doors are locked. Look at one: it reads **Locked.**, or "This is a magically held lock..." for a magic one.
A door you have picked open reads **Door**.

- Press **Use (E)** on a locked door while you carry **lockpicks** (shown in your inventory, 25 gold each at general
  stores and pawn shops on most days, now and then at weapon smiths and armorers, and sometimes in treasure or on
  enemies that carry gold, such as bandits, orcs and undead; every new character starts with a few) to start
  lockpicking. A ring shows 1 to 5 white marks: the harder the lock, the more marks (your skill does not change how
  many). Press **Use** or **Fire** when the gold chevron is over a white mark: it turns green. Turn every mark green to
  open the lock. Your Lockpicking skill and your level make the marks wider and the chevron slower, as Daggerfall's
  lockpicking chance would.
- While you pick, you cannot move, look around, shoot or do anything else, and the look label is hidden. Monsters keep
  coming and can hurt or kill you.
- A **miss** (pressing when the chevron is not over a white mark) costs a retry, and the ring flashes red. Lockpicking
  gives you retries before a pick breaks: none below 25, then one more at 25, 50, 75 and 100. With no retries left,
  the pick **breaks**: you lose it and start over with the next pick, every mark white again and in new places.
- A lock that opens keeps your pick. Each attempt (an opened lock or a broken pick) trains Lockpicking, and you may try
  again as often as you have picks.
- **Escape** stops picking for free. So does being pushed out of reach of the door.
- Without lockpicks, Use only tells you the door is locked. A **magically held** door cannot be picked.
- A door you picked open **stays unlocked**: after saving and loading, and after you leave the dungeon and come back.
- Levers and other switches in a dungeon can still lock, unlock, open and close doors, as in Daggerfall.

## Monsters in doorways

Monsters do not hold a doorway against you.

- A monster that stands in an open doorway while you are close is shoved out of it, away from you, after about half a
  second. If there is no room on the far side, it is shoved out on your side instead.
- A door that swings into a monster shoves it out of the way and keeps moving. A door that swings into you still waits
  for you to step clear. You are never shoved.

## Dungeon messages and riddles

- Some objects in the main quest's dungeons show a message when you touch or use them. Click to close it.
- A **riddle** asks you to type an answer. Type it and press Enter. A right answer opens the way, as in Daggerfall. A
  wrong answer only closes the box; use the object again to try once more.
- Objects that mark a main quest step (in Mantellan Crux and Lysandus' Tomb) record it in Daggerfall's quest state,
  and your saves keep it.

## Guards in castles

- Castle guards and other peaceful residents hold their posts and leave you alone. They fight monsters that come into
  view, and monsters attack them.
- They all turn on you at once if you hurt one (weapon or spell), fail to pickpocket one, open a castle door after it
  warned you away (where Daggerfall counts that as trespassing), or a quest turns them against you. A door's first use
  shows its warning and leaves it shut; using it again opens it.
- **Pickpocket:** crouch and press Use on a guard of a human class (knight, battlemage, archer). One try per guard.
- Hurting or killing a castle guard is no crime. Killing a town's city watch is **Murder**.

## City watch outdoors

- A crime in town (a failed pickpocket, a murder, attacking a watchman) calls the city watch, by Daggerfall's own rules
  for when they come and how many. Nearby watchmen and some townspeople become guards on the spot; if nobody is near,
  2 to 5 guards arrive a short way off, out of your view.
- The guards look like Daggerfall's city watch and fight like Doom players, each with a Doom weapon. They know where you
  are and come for you.
- Guard fire never hurts townspeople, so a guard's stray shot is never a murder charged to you. Only your own hits do.
- A watchman you shoot becomes a hostile guard on the spot. He leaves no body, as in Daggerfall.
- You cannot rest while a guard sees you or is within 12 m.
- The watch stays in town while you are in a building: step back out and they are still there, where you left them. They
  are gone once you travel away.
- A guard you kill leaves Daggerfall's guard body, and killing one is **Murder**.
- Guards do not offer you the chance to surrender yet, indoors or out. Kill them or leave town.

## Talking, trading and stealing

These skills work as in Daggerfall and improve as you use them:

- **Etiquette and Streetwise:** press **Use (E)** on a person to talk. Asking in the **polite** tone uses Etiquette and
  asking in the **blunt** tone uses Streetwise. A higher skill makes people more willing to answer in that tone.
- **Mercantile:** press Use on a shopkeeper to buy and sell. Your Mercantile skill (against the merchant's) sets the
  prices, and every completed trade trains it.
- **Pickpocket:** crouch (the screen shows **Sneaking**) and press Use on a person walking about town to try to pick
  their pocket. You get one try per person (the game may forget who you tried after you load a save or meet a great
  many people). If it works you may find a few gold pieces. If it fails, the game records it as a crime and the city
  watch comes after you (see City watch outdoors). Stealing from shop shelves and from containers in homes also uses Pickpocket.
- **Medical:** every hour you rest heals you more with a higher Medical skill, and trains it (see Resting).
- **Lockpicking:** see Locked doors. Doors of town buildings are never locked in Doomerfall yet.

Like every skill, these go up the moment you have practised them enough (see Levelling up).

### People your quests send you to

When a quest tells you to meet someone in a building or a dungeon, that person stands where the quest put them, as in
Daggerfall. Press **Use (E)** on them to talk, hand over quest items, or collect your reward. When the quest is done with
them, or sends them somewhere else, they disappear from that spot.

Someone a quest sends you to at their home (a friend to ask, an innkeeper in another town's tavern) is there when you
walk in, as in Daggerfall. A person you have rescued follows you as a face at the top left of the screen.

Quest givers stay at their spot day and night. Other people leave a shop or house when it closes, but the person who
gave you a quest is still there, so you can always hand it in.

Items a quest leaves lying in a building or a dungeon show where the quest put them. Stand close, look at the item and
press **Use (E)** to take it. It goes into your inventory, and it stays gone.

### Quest rewards

Gold and magic items a quest pays depend on the level of the place where you took the quest, not on your own level.
By that place's level, a gold quest pays about:

| Place level | Gold |
|---|---|
| 1 | 130 to 225 |
| 5 | 400 to 675 |
| 10 | 790 to 1,350 |
| 15 | 1,050 to 1,800 |
| 18 and up | 1,300 to 2,250 |

Within each range, the region's prices raise or lower it. Towns have minimum levels: a village is at least level 5, a
hamlet at least 10, a city at least 15 and a capital at least 20, but a town in dangerous country can be higher, and
then pays by its higher level. Temples, taverns and other places outside towns can be any level. Guild quests still
pay by your rank in the guild. For now, a quest that starts by itself (the next step of a longer quest, or one that
comes by letter) pays the top amount, as before.

**Weapons from quests are Doom guns.** When a quest would give you a Daggerfall weapon (as its reward, as a magic
item reward, or as a quest item you carry), you get a Doom gun instead, and the quest's text names the gun. The better
the weapon's material, the rarer the gun: Iron and Steel give common guns, Silver and Elven uncommon, Dwarven and
Mithril rare, Adamantium and Ebony very rare, and Orcish and Daedric legendary. The gun keeps the weapon's material, and
a magic weapon's enchantments and name go with it. A gun of the same kind is chosen when there is one (a longsword
becomes a rifle, a broadsword a shotgun, a katana an energy weapon). The same quest with the same weapon always gives
the same gun. An artifact weapon or shield becomes a legendary gun that keeps the artifact's name, material and
enchantments (its special power does not work on the gun yet). Arrows stay as they are, and in a game without guns
quest weapons stay Daggerfall weapons.

## Entering a place

- When you go through a door into or out of a dungeon or building, or walk out of a town, the game pauses until the
  new place is ready (and autosaved, if autosaves are on). A long wait shows **Loading...**. Nothing in the new place moves or
  attacks you until play resumes.
- The first time you open a dungeon's door, or start or load a game inside a dungeon you have not visited, the game
  builds that dungeon first. This can take from a few seconds to over a minute on a busy PC. The game shows
  **Loading...** and pauses until it is done: nothing in the place moves or attacks you, Use does nothing, and you
  cannot save. Daggerfall's clock stops too, so poison, disease and other timed effects do not run during the wait.
  The menu and console still work, so you can quit. A very large dungeon army can also show **Loading...** for a second or two as you enter.
- Fast travel to a town you have not visited works the same way: **Loading...** shows while the town is built, and
  Daggerfall's clock stays stopped until you arrive.
- **Pausing stops everything.** While the menu (Escape) or the console is open, or the game is paused with the Pause
  key, Daggerfall's clock stops too: poison, disease and other timed effects do not run, and nothing can hurt you.
- **A dungeon's way in is safe.** Around every entrance of a dungeon, up to about 500 units of walking (seven times
  your height) or the first door, monsters start out much weaker than the rest of the dungeon: at most a small group
  worth under a third of a normal one, and often nobody. The monsters that would have stood there are waiting further
  in instead, so the dungeon is no easier overall. Monsters that are already awake can still walk there to find you.
  A quest's foe is the exception: if a quest puts its target near the entrance, it is there with its whole pack. A
  very small dungeon with nowhere further in keeps the weaker monsters by the way in, so its army is smaller.
- **Some dungeons are at war with themselves.** About a third of dungeons hold two rival armies that fight each other
  on sight. Both are still your enemies: a monster from either side that sees or hears you comes for you, like any
  other monster. A monster busy fighting the other army may not turn on you until its fight is over, so a war can be a
  chance to slip past or let them thin each other out. Your gunfire wakes either army. When one army is wiped out, the
  survivors fight only you.

## Quest foes and ambushes

- A quest enemy is a pack, not a single monster. This is true in a dungeon, in a town building (such as the house
  where a contract target hides), and for an ambush a quest sends after you indoors. One monster in each pack is its
  leader: it stood on the spot where the pack appeared. Killing the leader counts for the quest. The rest of the pack
  does not count, but it fights on.
- Dead pack members stay dead when you leave and come back, and after a save and load. An ambush pack that you leave
  alive is still there when you come back.
- An ambush outdoors (in a street or the wilderness) is a pack too, for each enemy the quest sends. It appears on open
  ground near you, out of sight where it can. Its leader counts as that enemy. It leaves if its quest ends.
  If that enemy was carrying a quest item (for example, thieves who took what you were delivering), the first leader
  of it to die drops the item in a loot pile where it fell; press Use on the pile to take it. Later waves of the same
  enemy carry no copy.
- The same goes indoors and in dungeons: of all the packs and waves of one quest enemy, only the first leader whose
  loot you see carries the quest item. The others carry no copy.
- A quest leader stays out of other monsters' fights. Other monsters cannot hurt it, even with explosions, and it cannot
  hurt them. Neither turns on the other, and it never joins a side when a dungeon is at war with itself. It still
  fights you, so a quest kill is always yours.
- Hurting a quest leader for the first time counts too, for quests that react to it. When a quest takes an enemy away,
  its whole pack leaves.
- When a quest teleports you, "You are transported." appears once you arrive.
- A quest's messages after a kill now open and wait for you to close them.
- When a quest calms an enemy (a wounded monster gives up, or attackers are called off), you read "You calmed
  Spriggan." The monster and its whole pack stop where they stand and leave you alone, and looking at one up close shows
  "Calmed Spriggan (Punch to kill)". You can walk through them, and they do not stop you resting. Nothing harms them: not your guns, explosions or
  magic, and not other monsters, so they cannot die by accident. If you really want one dead, switch to your fists
  (**1**) and punch it: punches hurt and kill it as usual, and the quest counts the kill. Kicks do nothing. They stay calm after you
  leave, save or load.
- For now you cannot cast spells. A quest that asks you to cast a named spell (such as Sleep) counts it as cast when you
  reach that step: by hitting the target, using it, or arriving at the place.
- When a quest teleports you (for example, into a dungeon), the game loads that place and puts you where the quest
  sent you. Saving waits until you have arrived ("Cannot save during a teleport."). If the place cannot be reached,
  you can play and save again within a few seconds, and a message says where you are: "The teleport falls short. You
  are outside your destination." when you got to the place's location but not inside it, or "Teleport failed. This
  shouldn't happen, please report a bug." (followed by where to find the log file to upload) when you never left. The autosave for the teleport is made once it ends either way.
  If the quest needs a place you cannot travel to (Mantellan Crux), the teleport is tried again about 20 seconds later,
  until it works, so the quest can still be finished. A save made in between keeps that retry.
- An autosave that cannot be made says "Autosave skipped: the game was not ready to save."

## Random encounters outdoors

- The wilderness has roaming packs of Doom monsters. Each pack belongs to a place and wanders slowly with its herd
  (slower than a monster walks), so packs gather in clumps with quiet stretches between. The pack fits where it lives:
  its area level and its region's favourite monsters. A pack is the same kind of monster by day and by night.
- Packs never leave for good. A pack you kill stays dead forever, also after a save and load, so you can clear a
  region. Dead and hurt monsters stay dead and hurt when you leave and come back.
- **Corpses decay after 3 game days.** When you come back to a place more than 3 days after a kill, the bodies are
  gone, but the items they dropped still lie there and the monsters stay dead.
- Towns have their own packs, out only at night. At dawn they fade away and the next night the same packs return,
  with the ones you killed still dead and the ones you hurt still hurt. By day no pack is inside a town.
- A pack that wanders up to you wakes you if you are resting, but only if at least one of its monsters is still
  alive. A dead pack never does.
- Once a fight is over and a pack's survivors have lost you (out of sight and not close by for a few seconds), they go
  back to wandering with their herd. The hurt stay hurt.

## Town notice boards

Every walled town has a notice board beside each side of its gates, as in Daggerfall. Press Use (or Info) on one to
read the town's name and its news or rumors. You must be within about 6 m.

## Damage numbers

Turn on **Show damage numbers** in Options, HUD Options to see how much damage each of your hits does: a small gold
number rises over the monster you hit and fades in about a second. Hits that land together, such as shotgun pellets,
show as one number. It is off by default.

## Menu text and font mods

Daggerfall's menus mix two kinds of words: text (item names, the talk window, numbers, and labels such as Sell) and
words painted into the menu pictures (such as the character sheet's headings and the red EXIT buttons).

- The small popups for shopkeepers (Talk / Sell), guild halls (Join Guild / Talk / service), smiths (Repair Item /
  Talk / Sell) and witches (Talk / Daedra Summoning / Quest) draw all their row words as text, so a popup no longer
  mixes painted and text words in its rows. Their EXIT button stays a picture.
- A Daggerfall Unity font replacement changes text drawn in the font it replaces. A font named `FONT0003-SDF.ttf`
  (or `.otf`) in Daggerfall Unity's `StreamingAssets\Fonts` folder, or in a font mod, replaces the default font. Most
  menu text uses it, including the four popups. Daggerfall's other fonts are replaced separately by files named
  `FONT0000-SDF` (large font: quest journal, spell maker), `FONT0001-SDF` (titles), `FONT0002-SDF` (small font) and
  `FONT0004-SDF` (item stack counts). Painted words, including EXIT and the character sheet's headings, stay as
  they are.
- A Daggerfall Unity texture pack that replaces a menu picture shows as the pack made it. If it replaces one of the
  four popups' pictures, that popup keeps the pack's own painted row words instead of drawing them as text.

## Find NPC

Press **N** (rebind it in Options, Customize Controls, Doomerfall Controls as **Find NPC**) to find someone. The window opens listing the NPCs your active quests name: choose one with Up/Down and Enter, or click it. Or
type any part of a name (any word of it; small typos are fine) to narrow the list, closest matches first and your
quests' NPCs before anyone else; Backspace deletes, Esc closes.

A gold chevron then points at the door of the building they are in when you are outside, or at the person when you
share their building or dungeon, with the name and distance (at the screen edge when they are off screen). Someone in
another place is named in text with the place and building. The pointer clears when you change area (go through a
door, travel, load a save) or search again.

Find NPC only knows people you have a reason to look for: the NPCs your active quests name, wherever they are, and the
people of the town you are in. For anyone else it says that nobody matches. (Typing `dd_findnpc <name>` in the console
searches directly.)

## The dead stay dead

A townsperson you kill in town dies with Daggerfall's blood splash and, as in Daggerfall, leaves no body. They stay dead when you leave and come back and after you save and load, and killing one is still murder. (A town watchman is different: as in Daggerfall, attacking one is assault and turns them into a hostile city watch guard on that spot.) City guards who come into a building after you leave a body when killed, as in Daggerfall, and the body stays there when you leave and come back and after you save and load.
