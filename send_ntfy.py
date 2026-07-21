#!/usr/bin/env python3

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


NTFY_SERVER = "https://ntfy.sh/"
TOPIC_FILE = Path.home() / ".codex" / "ntfy_topic"


def load_topic() -> str:
    """Read the ntfy topic name from the local configuration file."""

    if not TOPIC_FILE.exists():
        raise RuntimeError(f"Topic file not found: {TOPIC_FILE}")

    topic = TOPIC_FILE.read_text(encoding="utf-8").strip()

    if not topic:
        raise RuntimeError(f"Topic file is empty: {TOPIC_FILE}")

    return topic


def send_notification(
    title: str,
    message: str,
    priority: int = 3,
    tags: list[str] | None = None,
) -> None:
    """Send a push notification through ntfy."""

    if priority not in range(1, 6):
        raise ValueError("priority must be a number from 1 to 5")

    payload: dict[str, object] = {
        "topic": load_topic(),
        "title": title[:100],
        "message": message[:1000],
        "priority": priority,
    }

    if tags:
        payload["tags"] = tags

    request = Request(
        url=NTFY_SERVER,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=10) as response:
            if response.status >= 300:
                raise RuntimeError(
                    f"ntfy returned HTTP status {response.status}"
                )

    except HTTPError as error:
        raise RuntimeError(
            f"ntfy error: HTTP {error.code} {error.reason}"
        ) from error

    except URLError as error:
        raise RuntimeError(
            f"Could not connect to ntfy: {error.reason}"
        ) from error


def main() -> int:
    if len(sys.argv) < 3:
        print(
            "Usage:\n"
            "  send_ntfy.py <title> <message> [priority] [tags]",
            file=sys.stderr,
        )
        return 2

    title = sys.argv[1]
    message = sys.argv[2]

    tags = None
    if len(sys.argv) >= 5:
        tags = [
            tag.strip()
            for tag in sys.argv[4].split(",")
            if tag.strip()
        ]

    try:
        priority = int(sys.argv[3]) if len(sys.argv) >= 4 else 3
    except ValueError:
        print(
            "Could not send notification: priority must be an integer "
            "from 1 to 5",
            file=sys.stderr,
        )
        return 1

    try:
        send_notification(
            title=title,
            message=message,
            priority=priority,
            tags=tags,
        )
    except (RuntimeError, ValueError) as error:
        print(f"Could not send notification: {error}", file=sys.stderr)
        return 1

    print("Notification sent successfully")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
