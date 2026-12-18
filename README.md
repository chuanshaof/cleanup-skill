# Moved to as a skill for Handyman plugin: https://github.com/chuanshaof/handyman

# cleanup

A Claude Code skill. Type `/cleanup` at the end of a session and Claude will,
in one pass:

1. Review the code this session committed for bugs, and check it does what you
   asked.
2. Remove redundancy: duplicated helpers, repeated logic, dead code, needless
   abstraction.
3. Update the docs (README, comments, docstrings, help text) to match.

It fixes what is worth fixing, showing each bug first (a failing case, a test
or a measurement), runs the repo's tests, and reports what it changed, what it
skipped and what was not tested. It only looks at this session's commits, one
by one, never a range that could hold another session's commits in between.
Uncommitted changes, and lines another session changed since (for example its
work in the same repo), are never reviewed or edited. It never commits or
pushes unless you ask, and it never runs automatically.

## Install

```bash
git clone https://github.com/chuanshaof/cleanup-skill.git
mkdir -p ~/.claude/skills
cp -r cleanup-skill/cleanup ~/.claude/skills/
```
