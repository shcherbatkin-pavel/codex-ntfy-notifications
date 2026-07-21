#!/usr/bin/env python3

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from send_ntfy import send_notification


MAX_DETAILS_LENGTH = 500


def project_name(cwd: str) -> str:
    """Return the current project name."""

    if not cwd:
        return "unknown project"

    return Path(cwd).name or cwd


def format_tool_input(tool_input: Any) -> str:
    """Build a readable description of the requested action."""

    if isinstance(tool_input, dict):
        description = tool_input.get("description")
        command = tool_input.get("command")

        parts: list[str] = []

        if description:
            parts.append(f"Reason: {description}")

        if command:
            parts.append(f"Command: {command}")

        if parts:
            return "\n".join(parts)

    if tool_input:
        try:
            return json.dumps(
                tool_input,
                ensure_ascii=False,
                default=str,
            )
        except (TypeError, ValueError):
            return str(tool_input)

    return "No action details were provided."


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError) as error:
        print(
            f"Could not read PermissionRequest event: {error}",
            file=sys.stderr,
        )
        # A notification failure must not prevent Codex from showing the prompt.
        return 0

    if event.get("hook_event_name") != "PermissionRequest":
        return 0

    cwd = str(event.get("cwd") or "")
    tool_name = str(event.get("tool_name") or "unknown action")
    tool_input = event.get("tool_input")

    details = format_tool_input(tool_input)
    details = details[:MAX_DETAILS_LENGTH]

    message = (
        f"Project: {project_name(cwd)}\n"
        f"Action: {tool_name}\n\n"
        f"{details}"
    )

    try:
        send_notification(
            title="Codex is requesting permission",
            message=message,
            priority=5,
            tags=["lock", "computer"],
        )
    except (RuntimeError, ValueError) as error:
        print(
            f"Could not send PermissionRequest to ntfy: {error}",
            file=sys.stderr,
        )

    # Do not print to stdout or return allow/deny. Codex will continue waiting
    # for the user's decision as usual.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
