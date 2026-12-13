# Working on ODM

Read [the board](project/board.json) and [operating model](docs/operating-model.md) before planning work. Follow the user's latest direction. Use the October handoffs as history. The project lead owns priorities and keeps the board current.

- Choose work that changes the current decision. Assign a single accountable owner, a question, a stopping condition and the files the assignee owns. Use temporary specialists only where useful. Review claims against their source.
- Keep wearer mass, body measurements and equipment mass separate. The goal includes adjustment when putting the rig on. Preserve failures and missing data. Simulations and software tests cannot authorise human use.
- Treat Flipsky inventory as optional. Track additional cash and total cost separately in [budget.json](project/budget.json). The historical USD 2,000 is a comparison. Never count missing prices as free.
- Before handing back a project change, reread the board to preserve concurrent edits. Update affected tasks, findings, next steps, date and history. Keep the focus and summary consistent. Use the decision field only for a specific user choice with a recommendation. Keep supporting evidence in linked files and add new dashboard sources to the explicit allowlist in desk/server.py.
- Check [the desk](README.md) when changing it. Report the outcome, remaining uncertainty and next decision briefly. Leave earlier evidence and uncommitted work intact.
- GitHub is public. Keep private notes, credentials, raw receipts, downloaded manuals and scratch files out of commits. Review staged files and board history before publishing. Sync reviewed milestones on the current public history. Older local experiment branches predate the public import and contain private commit metadata. Port selected changes without merging those histories or pushing all refs.
