"""Print this session's user requests and the files Claude edited, from the transcript JSONL.

The transcript is append-only, so it still holds the original wording after a
context compaction. Read-only: opens one file, writes nothing, no network.

Usage: python -I intent.py [--session <id>]   (defaults to $CLAUDE_CODE_SESSION_ID)
"""
import argparse
import glob
import json
import os
import sys

MAX_CHARS = 4000  # ponytail: per-message cap so huge pastes don't flood context; raise if intent gets cut
SKIP_PREFIXES = ("<system-reminder>", "<local-command", "<task-notification>")
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def find_transcript(session_id):
    root = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    hits = glob.glob(os.path.join(root, "projects", "*", f"{session_id}.jsonl"))
    if not hits:
        sys.exit(f"No transcript for session {session_id} under {root}/projects")
    return max(hits, key=os.path.getmtime)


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


def edited_files(record):
    if record.get("type") != "assistant" or record.get("isSidechain"):
        return []
    content = record.get("message", {}).get("content")
    if not isinstance(content, list):
        return []
    return [b["input"].get("file_path") or b["input"].get("notebook_path")
            for b in content
            if b.get("type") == "tool_use" and b.get("name") in EDIT_TOOLS and isinstance(b.get("input"), dict)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", default=os.environ.get("CLAUDE_CODE_SESSION_ID"))
    args = ap.parse_args()
    if not args.session:
        sys.exit("No session id: pass --session or set CLAUDE_CODE_SESSION_ID")

    path = find_transcript(args.session)
    requests, files = [], []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue  # a partially written last line
            text = user_text(record)
            if text:
                requests.append(text)
            for p in edited_files(record):
                if p and p not in files:
                    files.append(p)

    print(f"# Transcript: {path}\n\n## User messages ({len(requests)}), in order\n")
    for i, text in enumerate(requests, 1):
        cut = f"\n[... {len(text) - MAX_CHARS} more chars cut]" if len(text) > MAX_CHARS else ""
        print(f"### {i}\n{text[:MAX_CHARS]}{cut}\n")
    print(f"## Files edited with Edit/Write tools ({len(files)})\n")
    print("\n".join(f"- {p}" for p in files) or "(none; check git status for edits made via shell)")


if __name__ == "__main__":
    main()
