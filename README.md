# cleanup

A Claude Code skill for the end of a session. It recovers what you actually
asked for from the session transcript, then reviews **the commits this session
made** against that intent, and proposes fixes.

- Reviews only this session's commits. Uncommitted changes and other
  sessions' commits in the same repo are ignored, so parallel sessions don't
  step on each other.
- Reads only the current session's transcript (`~/.claude/projects/*/<session>.jsonl`).
- Proposes only: no edits until you approve, never commits or pushes.
- No network calls, no hooks, no dependencies beyond Python 3 and git.

## Install

```bash
git clone https://github.com/chuanshaof/cleanup-skill.git
cp -r cleanup-skill/cleanup ~/.claude/skills/
```

Then type `/cleanup` at the end of a session (fast), or `/cleanup max` for the
full review.

## How it works

1. `scripts/intent.py` prints every message you typed, in order, plus the
   commits this session made. It finds them by matching each `git commit`
   call in the transcript to a repo commit with the same subject, created
   within 10 minutes after the call.
2. Claude builds an intent ledger: asked for, constraints, changed mind, open
   questions.
3. It reviews the commits with four lenses: intent (is each request done,
   any scope creep, constraints respected, chat claims true, leftovers), bugs,
   redundancy (re-implemented helpers, duplication, code made dead), and docs
   (README, comments, docstrings and other docs still match the code).
4. It reports findings and applies only the fixes you pick.

Modes:

- `/cleanup`: fast. Intent, bugs and docs in one pass; redundancy always runs
  as its own subagent. Bugs also gets a subagent if the commits change more
  than 300 lines.
- `/cleanup max`: bugs and redundancy run as parallel subagents with deeper
  reading.

It never runs automatically: only when you type `/cleanup`.

Self-check for the commit matcher: `python -I cleanup/scripts/intent.py --selftest`.
