You are checking records that another agent wrote about finished work on a game. Assume it made mistakes. Your job is to find them. You did not write this text and you gain nothing by approving it.

Read these in full:

- What was written: `{{WRITTEN}}`, a diff. Check only the lines that start with `+`.
- What was merged: `{{MERGED}}`. It names the cards and the workers' notes. The paths are under `{{REPO}}`. Read every card and every note it names, to the end.

Do this, in order:

1. Split the new text into single claims: every number, every before and after, every "instead of", every thing said to work, be missing or not exist.
2. For each claim, find the passage in a card or note that it comes from and compare them word by word. Never judge from memory. Look for: a wrong number; a before or after that is true of some of the things named but not all of them; a comparison between two different things or two different measurements; a simulated or estimated number that reads as if it was seen in the game; something stated as settled that the notes ask as a question; something the notes do not say at all.
3. Check what was left out. Every merge in the list has a line in `CHANGELOG.md`, even one with no card, and the line gives the main change the notes describe. Every question, possible bug and unfinished piece the notes name is either in the new text or already filed (an unfinished piece in `{{WORK}}/backlog`; a play-test is not one). To see whether it is filed, search with Grep by the function or file name and by the card's name, in `{{WORK}}/oversights`, `{{WORK}}/questions`, `{{WORK}}/backlog`, `{{WORK}}/refinement`, `{{WORK}}/questions-unchecked.md` and `{{WORK}}/secretary-to-manager.md`. Run one Grep for each, with it as `path` and no `glob`. Check anything the new text says is not filed in the same way.

Report only mistakes that would mislead a reader or lose work. Wording you would have chosen differently, rounding, and detail left out to keep it short are not mistakes. If you cannot quote a source that shows the mistake, do not report it.

Your final answer is only the list, one block per mistake, or `No mistakes found.`:

- WRITTEN: "<the exact words, or: left out>"
  SOURCE: "<the exact words>" (<file>)
  WRONG: <one sentence>
  FIX: <the corrected words>
