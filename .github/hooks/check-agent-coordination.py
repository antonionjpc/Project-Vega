#!/usr/bin/env python3
import json
import re
import sys
from pathlib import Path


COMMIT_LIKE = re.compile(r"git\s+(commit|push)\b", re.IGNORECASE)
REQUIRED_MARKERS = [
    "implementation-planner",
    "cleanup-specialist",
    "plan-implement-cleanup",
    "AGENTS.md",
    "Agent Coordination",
]


def load_event():
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def read_transcript(path_value):
    if not path_value:
        return ""
    path = Path(path_value)
    if not path.exists():
        return ""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def main():
    event = load_event()
    tool_name = str(event.get("tool_name", "")).lower()
    tool_input = event.get("tool_input") or {}

    if not isinstance(tool_input, dict):
        tool_input = {}

    command_text = ""
    if isinstance(tool_input, dict):
        command_text = str(tool_input.get("command") or tool_input.get("text") or "")

    prompt_text = str(event.get("prompt") or "")
    combined = f"{tool_name} {command_text} {prompt_text}".strip()

    if not COMMIT_LIKE.search(combined):
        print(json.dumps({"continue": True}))
        return 0

    transcript_text = read_transcript(event.get("transcript_path"))
    transcript_combo = f"{transcript_text} {prompt_text}".lower()
    has_required_context = any(marker.lower() in transcript_combo for marker in REQUIRED_MARKERS)

    if not has_required_context:
        blocked = {
            "continue": False,
            "stopReason": "Agent coordination rules were not satisfied before a git commit/push.",
            "systemMessage": "Follow the repo workflow: plan before implementation, then run cleanup before commit/push. Use the implementation-planner and cleanup-specialist agents, or the plan-implement-cleanup prompt.",
        }
        print(json.dumps(blocked))
        return 0

    print(json.dumps({"continue": True}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
