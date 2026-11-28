---
name: cleanup
description: Review the code this session committed, remove redundancy, and update the docs to match. One pass, fixes applied directly; never commits or pushes unless asked.
disable-model-invocation: true
---

# Cleanup

Review the code this session committed, remove redundancy, and update the
docs. One pass, no subagents, no approval round: fix what is worth fixing,
then report.

## Scope

- Only the commits made in this session. You made them, so take the hashes
  from the conversation. If you are unsure which commits are yours, show
  `git log --oneline -15` and ask; never guess.
- Never review uncommitted changes or other sessions' commits: another
  session may be working in the same repo.
- Read code at the commit (`git show <sha>`, `git show <sha>:<path>`) and
  search with `git grep -n <term> <sha>`, not the working tree.
- Never diff a range of commits (`git diff <first>^ <last>`): other sessions'
  commits may sit between yours, and a range pulls their work in. Review the
  net result instead: each file as of your last commit that touched it, not
  each commit in turn, as a later commit may have replaced an earlier one's
  code.

## Do

1. **Review:** real bugs (edge cases, error paths, broken callers), and
   whether the code does what the user asked for this session. Show each bug
   before fixing it (a failing case, a test or a measurement); one you cannot
   show goes in the report, not in the code.
2. **Redundancy:** remove code that duplicates an existing helper (search the
   repo), logic repeated within the change, dead code left behind, and
   needless abstraction. For each new function, `git grep -n` 2-3 distinctive
   terms from it (names, literals, call patterns) to find existing code that
   already does the same job.
3. **Docs:** update the README, comments, docstrings and help text that
   describe the changed behavior, including files the commits did not touch.
4. **Check:** after the fixes, run the repo's tests or self-checks (its README,
   CLAUDE.md or AGENTS.md says which). Nothing is committed, so no commit hook
   runs them for you.

## Rules

- Fix only real problems; skip nits and style preferences.
- Before editing a file, check `git status`. If it has uncommitted changes
  (possibly another session's work), do not touch it; list it as skipped.
- Also run `git diff <your last commit to it> HEAD -- <path>`. If a later
  commit changed the lines you would edit, leave them and list them as
  skipped; otherwise edit the current file, not your commit's copy.
- Do not commit or push unless the user asks.
- End with a short list: what you fixed (file:line, one line each), what you
  skipped and why, the checks you ran and their results, and what was not
  tested.
