# Connect Doomerfall's cards to FlowCards

Priority: high
Feature: none

Draft from the planning run, not approved. It depends on the FlowCards tool card
(`work/notes/20261214-205304-flowcards-card-tool.md`) settling its script contract, and it waits on the owner's answers to
questions 1, 2, 3 and 9 in `work/notes/20261214-205304.md`. Lane: flowcards. **Model:** opus.

Give FlowCards the two scripts it needs for this project, and its config. One lists the cards in each state the owner manages,
and the other moves a card between states. In this project a move is `tracking.py move`, which also renames the card and
rebuilds the lists, and todo is several folders (`work/queue/<lane>/`), not one.

Owner's words (2026-12-14):
- "so the solution for people getting started would be: Tell your existing agent to set up: The states you manage. A script for moving cards between states, with the states you manage, which should be connected up. A script for one other thing (shoot what is it) Anyway yeah, questions would need to be labeled like: "Questions:""
- Asked whether the third thing is a script that lists the cards in each state: "Yes right that's the third thing."

Done when:
- FlowCards opened on `D:\dev\DoomDaggerfall` lists the cards in each managed state, with every todo lane shown as one todo state.
- A send from FlowCards to each state moves the card through `tracking.py`, so the lists are rebuilt and `tracking.py check`
  reports no new problems, and a move `tracking.py` refuses shows its reason.

Links: `work/notes/20261214-205304.md`.
