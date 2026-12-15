# Setting up FlowCards

Draft of the setup guide for the FlowCards repo (`SETUP.md`, or the setup section of its README), from the owner's
wording, 2026-12-14. The FlowCards build card puts it in the repo.

---

## Setup

1. Clone FlowCards.
2. Tell your coding agent (for example Opus 5.5): **"Set up FlowCards for me and give me a link."**

That's it. Your agent does the rest and gives you a link to open FlowCards in your browser.

## What FlowCards needs from your project

To work well, FlowCards needs:

- **Each card is a Markdown (`.md`) file.**
- **Each state is a folder.** A card's state is the folder it is in, and a card changes state by moving its file to
  another folder.
- **Questions in a card are under a `Questions:` label,** so FlowCards can give each one an answer box.

Your agent connects FlowCards to your project with a small JSON settings file, a script that moves a card between
states, and a script that lists the cards in each state.

## Which setup is yours?

- **You already have lanes, agents and a similar setup:** tell your main agent to set up FlowCards and map it to your
  existing system.
- **You have a setup, but it doesn't match:** ask a worker to try a migration to this system for you on a branch, so you
  can try it out before you keep it.
- **You don't have lanes or agents:** ask your agent to set up FlowCards for you. It will ask which states you want to
  track and where, to get you going.
