# Who owns ODM

The project lead runs the work. The user owns the goal and the money. Start each session at the local dashboard. Its [board data](../project/board.json) records the current decision, owner, next action and evidence. Older plans explain past choices.

## Assign work by the decision it changes

| Owner | Accountable for | Return to the lead |
| --- | --- | --- |
| Project lead | Choose the next question, assign one owner per item, resolve conflicts, maintain the board and report to the user | A recommendation, its limits and the next action |
| Fit & design | Describe the experience of putting it on and adjusting it over the 60–120 kg person range. Keep body dimensions, person mass and equipment mass separate. | Comparable concepts, what varies between users, and how to tell if the adjustment works |
| Evidence | Check which existing results apply to each concept. Run a new comparison only when the result could change the choice. | A reproducible result, assumptions, failure cases and what remains untested |
| Cost & sourcing | Compare reuse of owned Flipsky parts with alternatives on the same scope. Keep cash already spent, remaining cash and whole-project cost distinct. | Dated, sourced costs and explicit unknowns. Use the [current budget preferences](../project/budget-preferences.json). Prefer USD 2,000 or less including past spending. Show the added value of each increase and the room left to about USD 3,000 for unpriced work. Spending needs separate approval. |

These are responsibilities. One agent can cover several. The lead brings in a separate reviewer when a conclusion would commit money, discard a plausible alternative or expand a claim. The reviewer checks the source and strongest counterexample, then hands back the finding. An unresolved objection stays visible. Agents cannot approve human use or certify hardware.

Code, CAD, simulation, sourcing searches and UI work are assignments under those owners. Skip standing departments for individual tools, a second management layer and permanent agents for parked ideas. A workshop owner is needed when physical work is actually arranged. Leave that role unfilled until someone accepts it.

## One work cycle

1. **Plan the milestone.** Name the decision, the evidence that could change it and the longest dependency. Start that work first. In parallel, assign independent questions to specialists with separate files, agreed inputs and a stopping condition. A second team can prepare the next comparison or test an assumption while the first runs. The lead owns integration and the board. Reassign available agents to useful work as results arrive, without waiting for the next scheduled check.
2. **Check existing work first.** The [October comparison](contact-first-decision-2026-10-23.md) supports a conditional motion baseline. Its seven mass samples leave adjustment and body shape open. The [free-suspension investigation](n11-coupled-suspension.md) stays parked until a live choice depends on it. Preserve failed cases so they can rule out repeating a dead end.
3. **Stop when the decision is clear or blocked.** If an investigation hits its limit, record what remains unknown and the smallest useful check. Reopen it only with a changed assumption, new evidence or a changed goal. Keep [existing simulation time limits](engineering-model-reset.md) for exploratory runs.
4. **Close the loop.** The lead checks the evidence, updates the board and gives the user the change, next step and any decision needed. Ask only for consequential tradeoffs, external commitments or missing facts only the user can supply. Bundle requests and continue independent work.

Use the same short handoff on the work item each time. Link the supporting file instead of writing another status report.

- **Owner and decision**
- **Finding** with a source and its limit
- **Next action** with an owner and a stopping condition
- **User decision** only if needed, with a recommendation
