# Approved cards can go to todo without a lane: work/queue/unlaned

Priority: high
Feature: none
Summary: a new todo folder, `work/queue/unlaned/`, holds owner-approved cards that have no lane yet; FlowCards' Todo sends cards there, and the orchestrator picks each one's lane and model.

Model: opus. Lane: `tracking`.

Today a card can only enter todo already filed under a lane, with its model in the file name, so FlowCards' Todo button
refuses a card that doesn't name a lane. Instead, todo gets an "unlaned" folder. A card in it is approved by the owner
for work as is. Choosing its lane and model is the orchestrator's job, done as the last step before the card runs: the
orchestrator files it into a lane, and tells the worker it is ready. Anything left in an unlaned card that says it is
not ready (such as "not to be started now") is wrong, because the owner sent it to be worked on. Lanes keep their own
folders; "unlaned" is added beside them. The orchestrator is the "you" in the owner's words (said to the orchestrator).
It picks the model too, because each lane card's file name carries one (an inference).

Done when:
- Sending a card with no lane or model to Todo in FlowCards puts it in `work/queue/unlaned/`, with no refusal, and `work/todo.md` lists it.
- `scripts/tracking/tracking.py` can move an unlaned card into a lane (with its lane and model) as it moves cards today, and `tracking.py check` reports no problems for unlaned cards.
- `work/orchestrator.md` says that unlaned cards are approved as is, and that the orchestrator chooses their lane and model and tells the worker the card is ready.

Owner's words (2026-12-15):
- On FlowCards refusing to send a backlog card to Todo because it names no lane: "why are we blocked from moving cards to TODO without specifying a lane? is that correct? shouldn't you have the liberty to choose a lane and is that not our process?"
- "Why do lanes have separate folders? That seems like a problem with our process."
- "It seems like at least you should choose lanes as part of your job. So we could have a todo/default folder. Part of your job is if something gets there it means Owner has approved it for work as is. That also means that if it's there and it contains stuff saying it's NOT ready that stuff must be wrong and it actually is ready. You can clarify that to the agent and do that last mile as part of your process. If I send it to default, that means it's okay for you to work on."
- "maybe call it unlaned"

Links: `scripts/flowcards/move_card.py` `lane_name` (the refusal); `work/product-owner.md` (how cards are moved into todo today).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
