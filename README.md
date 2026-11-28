# cleanup

A Claude Code skill. Type `/cleanup` at the end of a session and Claude will,
in one pass:

1. Review the code this session committed for bugs, and check it does what you
   asked.
2. Remove redundancy: duplicated helpers, repeated logic, dead code, needless
   abstraction.
3. Update the docs (README, comments, docstrings, help text) to match.

It fixes what is worth fixing and reports what it changed. It only looks at
this session's commits: uncommitted changes (for example another session's
work in the same repo) are never reviewed or edited. It never commits or
pushes unless you ask, and it never runs automatically.

## Install

```bash
git clone https://github.com/chuanshaof/cleanup-skill.git
mkdir -p ~/.claude/skills
cp -r cleanup-skill/cleanup ~/.claude/skills/
```
