#!/usr/bin/env python3

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from send_ntfy import send_notification


def project_name(cwd: str) -> str:
    """Return the current project name."""

    if not cwd:
        return "unknown project"

    return Path(cwd).name or cwd


def question_count(tool_input: Any) -> int:
    """Return the number of questions in a request_user_input call."""

    if not isinstance(tool_input, dict):
        return 0

    questions = tool_input.get("questions")

    if not isinstance(questions, list):
        return 0

    return len(questions)


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError) as error:
        print(
            f"Could not read PreToolUse event: {error}",
            file=sys.stderr,
        )
        return 0

    if not isinstance(event, dict):
        print(
            "Could not read PreToolUse event: expected a JSON object",
            file=sys.stderr,
        )
        return 0

    if event.get("hook_event_name") != "PreToolUse":
        return 0

    if event.get("tool_name") != "request_user_input":
        return 0

    cwd = str(event.get("cwd") or "")
    count = question_count(event.get("tool_input"))
    message = (
        f"Project: {project_name(cwd)}\n"
        f"Questions: {count}"
    )

    try:
        send_notification(
            title="Codex is waiting for input",
            message=message,
            priority=4,
            tags=["question", "computer"],
        )
    except (RuntimeError, ValueError, OSError) as error:
        # A notification failure must not prevent Codex from showing questions.
        print(
            f"Could not send request_user_input to ntfy: {error}",
            file=sys.stderr,
        )

    # Do not print to stdout. Codex will continue with the normal question UI.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
