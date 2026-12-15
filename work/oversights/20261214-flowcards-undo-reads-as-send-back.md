# FlowCards undo after a send to todo or planning reads as a real send-back

Priority: medium
Feature: none

Undoing a FlowCards send to todo or planning moves the card back through `tracking.py move`, which renames it
`<lane>-<NN>-<name>.md` and adds a "Sent back" line, as it does for any card leaving a lane. The card then reads as sent back
to the product owner and orchestrator, though the owner only undid a click.

Evidence: `scripts/flowcards/move_card.py`; `scripts/flowcards/test_flowcards_setup.py`, undo step; notes
`work/notes/20261214-215642.md`, "Known gaps". Confidence: high (the test shows it). Found by run 20261214-215642-r1-flowcards.
