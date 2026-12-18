# Who owns ODM

The project lead runs the work. The user owns the goal and the money. Start each session at the local dashboard. Its [board data](../project/board.json) records the current decision, owner, next action and evidence. Older plans explain past choices.

## Assign work by the decision it changes

| Owner | Accountable for | Return to the lead |
| --- | --- | --- |
| Project lead | Choose the next question, assign one owner per item, resolve conflicts, maintain the board and report to the user | A recommendation, its limits and the next action |
| Fit & design | Describe the experience of putting it on and adjusting it over the 60–120 kg person range. Keep body dimensions, person mass and equipment mass separate. | Comparable concepts, what varies between users, and how to tell if the adjustment works |
| Motion | Compare loaded virtual climbs and returns. | Contact, timing, force and energy records with paired controls, stops and numerical uncertainty |
| Systems integration | Check that the same equipment assumptions hold across departments. | One matched configuration or the specific differences that prevent joining results |
| Evidence | Check which existing results apply to each concept. Run a new comparison only when the result could change the choice. | A reproducible result, assumptions, failure cases and what remains untested |
| Cost & sourcing | Compare reuse of owned Flipsky parts with alternatives on the same scope. Keep cash already spent, remaining cash and whole-project cost distinct. | Dated, sourced costs and explicit unknowns. Use the [current budget preferences](../project/budget-preferences.json). Prefer USD 2,000 or less including past spending. Show the added value of each increase and the room left to about USD 3,000 for unpriced work. Spending needs separate approval. |

These are responsibilities. One agent can cover several. During scheduled work, flag consequential commitments and expanded claims for later independent review. Check the source and strongest counterexample before reporting any result. An unresolved objection stays visible. Agents cannot approve human use or certify hardware.

## One design at a time

[The assembly](assembly.md) is the working design. The lead owns integration, the board and public release. The roles above are areas of responsibility. Scheduled work uses a single agent and no departments running in parallel. Earlier research and unfinished experiments stay available for reference. Resume an experiment only when a specific assembly decision requires its result.

Each change must improve the same assembly, identify a conflict that rules something out, or resolve an important uncertainty about its equipment, mass or cost. A new simulation needs a named part or geometry change and a result that would reverse the decision. Stop once that question is answered.

## Bounded scheduled work

The current allocation is three daily attempts, one decision per attempt. No automatic extensions. The limit counts attempts. Credit use per attempt can vary. Keep to the first open question in [the plan](../cad/plan.json). The dashboard lists owners, not active agent counts.

1. Check for overlapping edits. Run `python -B cad/claim.py` once before doing scheduled work. A refusal means pause. A claim spends the attempt even if the process is interrupted. Never clear a claim or refill the plan automatically.
2. The scheduled owner may update the affected files in `cad/`, the assembly note and the corresponding dashboard entry. Use existing evidence. Avoid other worktrees, dependencies, extra searches and simulation batches. Aim for 8 minutes and 12 tool calls or fewer. Stop on a second failed check.
3. Mark the claimed milestone `done` or `blocked` and record the outcome with its attempt. Update the board, check affected exports and links and publish only reviewed changes. Leave the rest of the workspace alone.
4. Pause the automation on an interruption, missing evidence, blocked work, no gain, end of plan or the third attempt. Do not silently start a new design. Human use requires independent qualified engineering review and validation beyond these studies.
