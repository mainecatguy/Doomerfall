# FlowCards: batch review of agent-written cards

Priority: high
Feature: none

Draft from the planning run, not approved. It waits on the owner's answers to questions 1 and 3 to 9 in
`work/notes/20261214-205304.md`, and on the `D:\dev\FlowCards` repo being created and linked (`mainecatguy/FlowCards`).
Lane: flowcards. **Model:** opus.

Build FlowCards in its own repo, `D:\dev\FlowCards`. It's a tool where the owner reads cards as a kanban board of one-line rows,
marks the whole card or single lines as read, sees deltas with a click, annotates (the default) or edits, types answers to a
card's `Questions:`, and sends cards to todo, planning or rejected, with an undo that expires. It reads and writes its own data in
`.flowcards/`, and moves and lists cards only through the project's two scripts. Its defaults are Doomerfall's layout, and every
path can be changed. The proposal in the notes linked below is a suggestion, not a spec. The owner's answers go here, quoted.

Description (owner): "FlowCards helps you batch review agent-written specifications and plans while managing their state with a
kanban board. Annotate, edit, give feedback and answer questions on individual cards, in large batches to waste less of your time
(and agent context), with deltas and read/unread markers."

Owner's words (2026-12-14):
- "I then using my fancy card reviewer tool asynchronously provide feedback for each, hit mark as viewed on changes that aren't wrong and didn't get marked up so they appear green (viewed) and I don't have to reread them next time I open the card and enter text into a box to answer questions. I tell Claude when I'm done so it goes to apply my feedback. Then I approve or apply more feedback again. I can also if there are no questions send to Todo. Regardless of if there are questions, I can reject or send to planning as buttons. I can also edit the button or apply annotations to the card that are my requested changes. I can do this for all cards in planning or refinement and then tell you to pull them and review all my feedback in one pass."
- "So the pojnt is were diffing the cards to see what didn't change and I already approved and making it easy to do feedback in huge batches"
- "I want this to be our own separate tool that's generalizable and has its own separate repo (at least if you're using our file structure I guess, you can provide different paths but ours will be defaults) this is to let me use it on future projects as well"
- "I can mark the whole card or individual lines as read."
- "I mean I can edit the card text with a button or I can annotate the cards default tool is annotate."
- "We want to be able to see deltas with a click as well"
- "architecturally, we should have a .flowcards folder that contains all our delta data perhaps.. we read and write that data mostly. If that doesn't work for some things we can review."
- "By default we don't see deltas, but we do see lines which are changed no longer as green (unread)."
- "Have them ask as many questions as they want, let's not put assumptions in the tool."
- "Yes add the fact that we see the cards as kanbans the users sets up what lanes they want to manage which are folders that's our workflow you move stuff between folders to use the tool and you create mdfiles for cards"
- "so the solution for people getting started would be: Tell your existing agent to set up: The states you manage. A script for moving cards between states, with the states you manage, which should be connected up. A script for one other thing (shoot what is it) Anyway yeah, questions would need to be labeled like: "Questions:""
- Asked whether the third thing is a script that lists the cards in each state: "Yes right that's the third thing."
- "The "Kanban board" Is fairly abstract in that we don't artificially boxify cards. Cards show their subject so they're really just one line of text. It's just cleaner that way. So they're "cards" but only conceptually. They're long and thin subject lines, more like emails. You can still drag them between states or view a single state and send things to another state. Sending states should also have an expiring undo button."
- "The point of knowing what's read is that then whenever you apply your changes I can see them as unhighlighted (no longer read) so I don't have to reread everything"

Done when:
- In a test project, after a card is edited outside FlowCards, only the changed lines show unread, and lines read before stay green.
- Annotations, answers, edits and button choices for many cards are saved in one file Claude can read in one pass.
- With fake list and move scripts, the buttons and drags move cards to todo, planning or rejected, undo cancels a send, and send
  to todo is refused while the card has open questions.

Links: `work/notes/20261214-205304.md` (proposal: script contract, `.flowcards/` layout, the read carry-over and undo design).
