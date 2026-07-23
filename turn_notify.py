#!/usr/bin/env python3

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from send_ntfy import send_notification


MAX_MESSAGE_LENGTH = 700


def looks_like_question(message: str) -> bool:
    """Estimate whether Codex is waiting for a user response."""

    normalized = message.strip().lower()

    if not normalized:
        return False

    final_paragraph = re.split(r"\n\s*\n", normalized)[-1]

    question_markers = (
        "?",
        "уточните",
        "выберите",
        "подтвердите",
        "как поступить",
        "какой вариант",
        "могу продолжить",
        "продолжить?",
        "please clarify",
        "please choose",
        "please confirm",
        "how should i proceed",
        "which option",
        "may i continue",
        "continue?",
    )

    return any(marker in final_paragraph for marker in question_markers)


def project_name(cwd: str) -> str:
    if not cwd:
        return "unknown project"

    return Path(cwd).name or cwd


def main() -> int:
    if len(sys.argv) != 2:
        print(
            "Expected one JSON argument from Codex",
            file=sys.stderr,
        )
        return 2

    try:
        event = json.loads(sys.argv[1])
    except json.JSONDecodeError as error:
        print(f"Invalid JSON: {error}", file=sys.stderr)
        return 2

    if event.get("type") != "agent-turn-complete":
        return 0

    message = str(
        event.get("last-assistant-message")
        or "Codex completed the current turn."
    ).strip()

    cwd = str(event.get("cwd") or "")
    project = project_name(cwd)

    if looks_like_question(message):
        title = "Codex is waiting for input"
        priority = 4
        tags = ["question", "computer"]
    else:
        title = "Codex completed a turn"
        priority = 3
        tags = ["white_check_mark", "computer"]

    notification_text = (
        f"Project: {project}\n\n"
        f"{message[:MAX_MESSAGE_LENGTH]}"
    )

    try:
        send_notification(
            title=title,
            message=notification_text,
            priority=priority,
            tags=tags,
        )
    except (RuntimeError, ValueError) as error:
        # A notification failure must not interfere with Codex.
        print(
            f"Could not send Codex notification: {error}",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
