# Starting a session on this repo

For anyone, or any AI session, picking up the work.

1. Read `CLAUDE.md` (rules and decisions), then `STATUS.md` (where things are, the open issue, next steps).
2. For a teaching or review session with Matt, read the teaching notes at the top of
   `circuit-design-learnings/razavi_progress.md` (private repo, cloned next to this one) first. Matt designs the
   blocks; the session asks questions and checks, it does not design for him unless asked.
3. Run everything from the repo root through `tools/osic-mac`. Check a run by its output and log tail, not its
   exit code. Anything over a minute: run it in the background (`tools/longrun`) and don't poll it.
4. Every new check goes in `docs/verification.md` with its command, output, result, date and run time. Results with
   figures go in the block's results doc (`docs/vco_results.md` for the VCO), decisions in `docs/history.md` and the
   `CLAUDE.md` decisions table, and `STATUS.md` stays short.
5. Done for a block means: the hand prediction written down, the simulation compared against it, and the result
   at ss / tt / ff and 1.14 / 1.26 V recorded, with any gap explained.
