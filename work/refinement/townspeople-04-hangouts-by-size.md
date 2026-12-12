# Townspeople hangouts include houses, weighted by building size

> **Sent back** by the manager, 2026-12-12. Branch `agent/townspeople-20261212-111907` (commit 0c83fb69), notes `work/notes/20261212-111907.md` on that branch. Not merged.
>
> Done on the branch: hangouts are drawn from every building with a street door, houses included, weighted by footprint and kind; people stand in couples and small circles at open spots near a building, facing each other. The final code has not been built or run.
>
> Why it stopped: the crowds at shop doors are mostly the shops' own workers (14 to 22 each in a big city, outside for 35 to 80% of the workday), not visitors. With hangouts alone the busiest building still has 13 to 18 people outside in Daggerfall, 16 to 24 in Wayrest and 14 to 27 in Sentinel (simulation).
>
> Needs the owner: where townspeople work, and how much of the workday they spend outside. The agent also tried letting workers be based at houses. In the simulation that left at most 6 buildings with 10 or more people outside, instead of up to 26. The verifier rejected it because the card did not ask for it, so it was reverted. The entry in `work/questions-unchecked.md` (20261212-111907) was written before that and describes it as built; it is not.
>
> The demo `D:\dev\DoomDaggerfall-loop\review\townspeople-hangouts\play.bat` has the rejected version, with workers based at houses, so it shows what that choice looks like.
>
> Also left out: a bug in `Townsfolk.cs` `Near` gives roamers 2 places instead of 3 and guards 2 patrol stops instead of 4 (`work/oversights/20261212-townsfolk-near-rng-by-value.md`). Fixing it changes every town's people.

Approved by the owner, 2026-12-10. **Priority:** high. **Model:** opus.

Owner (2026-12-10): because of sheer congestion, houses must be among the places townspeople loiter. A tavern or shop
can draw more, but not much more in proportion to its surface area; it can't be the only attractor. More people go to
shops and taverns, even per surface area, but not 20x more, which is a total mess.

Today a person's hangouts (called "haunts" in `Doomerfall/Townsfolk.cs`) come only from shops and taverns, so in big
cities about 17 people share each one and 20 to 30 crowd one door (`work/notes/20261210-townspeople-research.md`).

- Hangouts are picked from all buildings with a door, houses included, weighted by the building's footprint area.
- Shops and taverns draw somewhat more per surface area of the exterior making them  let's say 2-5x as crowded around their peripheral but not 20x. The agent picks the weights.
- How people stand around: owner (2026-12-10): if they're going to stand around outside, maybe they pick a spot and
  stand in a circle so it looks less dumb. Some would, some wouldn't; some go to "attractor points" near their stopping
  point where people organically stand around and visit, some stand in couples facing each other, stuff like that. Make their idle states look natural in terms of where people stop.
- The agent has creative liberty and judgement on the weights and the standing behaviour; it knows the system better
  than this card. It reports back what it did and why. 

Done when:
- The research's roster simulation (`sim.py`/`crowdsim.py`, in `C:\Users\Patrick\AppData\Local\Temp\claude\s\299702102122\scratchpad`; if gone, rebuild from the note) re-run with the change shows the busiest
  building in Daggerfall, Wayrest and Sentinel no longer crowded, with numbers before and after in the notes.
- A real run in Daggerfall city shows no crowd like the one the owner saw, and people standing around in groups,
  couples or at gathering spots rather than all facing random ways at a door (screenshots in the notes).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
