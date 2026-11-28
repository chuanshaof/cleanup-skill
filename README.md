# cleanup

A Claude Code skill for the end of a session. It recovers what you actually
asked for from the session transcript, then reviews everything changed this
session against that intent at max effort, and proposes fixes.

- Reads only the current session's transcript (`~/.claude/projects/*/<session>.jsonl`).
- Proposes only: no edits until you approve, never commits or pushes.
- No network calls, no hooks, no dependencies beyond Python 3.

## Install

```bash
git clone https://github.com/chuanshaof/cleanup-skill.git
cp -r cleanup-skill/cleanup ~/.claude/skills/
```

Then type `/cleanup` at the end of a session.

## How it works

1. `scripts/intent.py` prints every message you typed, in order, plus the files
   Claude edited. The transcript is append-only, so original wording survives
   context compaction.
2. Claude builds an intent ledger: asked for, constraints, changed mind, open
   questions.
3. It reviews the change set: is each request done, partial or missing; any
   scope creep; are constraints respected; do chat claims match reality;
   leftovers. A separate agent searches the repo for redundancy (re-implemented
   helpers, duplication, code made dead by the change). It also runs the
   `code-review` skill at `max` for bugs.
4. It reports findings and applies only the fixes you pick.

Runs at max effort, so it is expensive. Use once per session.
