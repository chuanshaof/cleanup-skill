"""Print this session's user requests, the commits this session made, and files it edited.

Reads the session transcript JSONL (append-only, so original wording survives
context compaction) and runs read-only `git log` / `git show --numstat`.
Writes nothing, no network.

Usage: python -I intent.py [--session <id>] [--repo <dir>]
       python -I intent.py --selftest
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime

MAX_CHARS = 4000  # ponytail: per-message cap so huge pastes don't flood context; raise if intent gets cut
SKIP_PREFIXES = ("<system-reminder>", "<local-command", "<task-notification>")
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
# A commit belongs to a `git commit` call if its subject appears in the command and
# it was created in this window after the call.
# ponytail: subject+time match; misses commits whose message isn't in the command
# (editor, -F file) and amended/rebased commits made later. Upgrade: parse hashes
# from non -q output, or stamp a session trailer into commit messages.
WINDOW_BEFORE, WINDOW_AFTER = 5, 600
HASH_IN_OUTPUT = re.compile(r"^\[[^\]\s]+(?: \([^)]*\))? ([0-9a-f]{7,40})\]", re.M)


def find_transcript(session_id):
    root = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    hits = glob.glob(os.path.join(root, "projects", "*", f"{session_id}.jsonl"))
    if not hits:
        sys.exit(f"No transcript for session {session_id} under {root}/projects")
    return max(hits, key=os.path.getmtime)


def epoch(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def user_text(record):
    """Text the human typed, or None for tool results, meta and harness records."""
    if record.get("type") != "user" or record.get("isMeta") or record.get("isSidechain") \
            or record.get("isCompactSummary"):
        return None
    content = record.get("message", {}).get("content")
    if isinstance(content, list):
        content = "\n".join(b.get("text", "") for b in content if b.get("type") == "text")
    if not isinstance(content, str) or not content.strip() or content.lstrip().startswith(SKIP_PREFIXES):
        return None
    return content.strip()


def blocks(record, kind):
    content = record.get("message", {}).get("content")
    return [b for b in content if b.get("type") == kind] if isinstance(content, list) else []


def read_session(path):
    requests, files, calls, outputs, start = [], [], {}, {}, None
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue  # a partially written last line
            if r.get("isSidechain") or not r.get("timestamp"):
                continue  # subagent or non-message records
            start = start or epoch(r["timestamp"])
            text = user_text(r)
            if text:
                requests.append(text)
            for b in blocks(r, "tool_use"):
                inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                if b.get("name") in EDIT_TOOLS:
                    p = inp.get("file_path") or inp.get("notebook_path")
                    if p and p not in files:
                        files.append(p)
                if b.get("name") == "Bash" and "git commit" in str(inp.get("command", "")):
                    calls[b["id"]] = (epoch(r["timestamp"]), inp["command"])
            for b in blocks(r, "tool_result"):
                if b.get("tool_use_id") in calls:
                    outputs[b["tool_use_id"]] = str(b.get("content"))
    return requests, files, list(calls.items()), outputs, start


def match_commits(calls, outputs, repo_commits):
    """calls: [(id, (ts, command))]; repo_commits: [(sha, ct, subject)] -> shas made by this session."""
    printed = {h for out in outputs.values() for h in HASH_IN_OUTPUT.findall(out)}
    shas = []
    for sha, ct, subject in repo_commits:
        by_hash = any(sha.startswith(h) for h in printed)
        by_match = subject.strip() and any(
            ts - WINDOW_BEFORE <= ct <= ts + WINDOW_AFTER and subject in cmd for _, (ts, cmd) in calls)
        if by_hash or by_match:
            shas.append(sha)
    return shas


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", default=os.environ.get("CLAUDE_CODE_SESSION_ID"))
    ap.add_argument("--repo", default=".")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not args.session:
        sys.exit("No session id: pass --session or set CLAUDE_CODE_SESSION_ID")

    path = find_transcript(args.session)
    requests, files, calls, outputs, start = read_session(path)

    print(f"# Transcript: {path}\n\n## User messages ({len(requests)}), in order\n")
    for i, text in enumerate(requests, 1):
        cut = f"\n[... {len(text) - MAX_CHARS} more chars cut]" if len(text) > MAX_CHARS else ""
        print(f"### {i}\n{text[:MAX_CHARS]}{cut}\n")

    shas = []
    if calls and git(args.repo, "rev-parse", "--git-dir").strip():
        log = git(args.repo, "log", "--all", f"--since=@{int(start) - WINDOW_BEFORE}",
                  "--format=%H%x00%ct%x00%s")
        repo_commits = [(h, int(ct), s) for h, ct, s in
                        (l.split("\x00", 2) for l in log.splitlines() if l.count("\x00") == 2)]
        shas = list(reversed(match_commits(calls, outputs, repo_commits)))  # oldest first

    print(f"## Commits made by this session ({len(shas)}), oldest first\n")
    added = removed = 0
    for sha in shas:
        print(git(args.repo, "log", "-1", "--format=- %h %s", sha).rstrip())
        for l in git(args.repo, "show", "--numstat", "--format=", sha).splitlines():
            a, d, name = (l.split("\t", 2) + ["", ""])[:3]
            added += int(a) if a.isdigit() else 0
            removed += int(d) if d.isdigit() else 0
            print(f"    {a}+ {d}- {name}")
    if not shas:
        print("(none found)")
    print(f"\nTotal changed lines in session commits: {added + removed} (+{added} -{removed})\n")

    print(f"## Files edited with Edit/Write tools ({len(files)})\n")
    print("\n".join(f"- {p}" for p in files) or "(none)")


def selftest():
    calls = [("t1", (1000.0, "git commit -q -F - <<'EOF'\nFix parser\n\nbody\nEOF"))]
    outputs = {"t2": "[main (root-commit) abc1234] Seed repo"}
    commits = [
        ("aaa111", 1010, "Fix parser"),        # subject in command, inside window -> ours
        ("bbb222", 1010, "Other session"),      # subject not in command -> not ours
        ("ccc333", 5000, "Fix parser"),         # same subject, outside window -> not ours
        ("abc1234ff", 1, "Seed repo"),          # hash printed in output -> ours
    ]
    got = match_commits(calls, outputs, commits)
    assert got == ["aaa111", "abc1234ff"], got
    print("selftest ok")


if __name__ == "__main__":
    main()
