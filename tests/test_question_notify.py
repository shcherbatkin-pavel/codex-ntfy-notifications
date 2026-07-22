from __future__ import annotations

import io
import json
import unittest
from unittest.mock import patch

import question_notify


class QuestionNotifyTests(unittest.TestCase):
    def run_main(self, event: object) -> tuple[int, str]:
        stdin = io.StringIO(json.dumps(event))
        stderr = io.StringIO()

        with patch("sys.stdin", stdin), patch("sys.stderr", stderr):
            result = question_notify.main()

        return result, stderr.getvalue()

    @patch("question_notify.send_notification")
    def test_sends_notification_for_one_question(self, send_mock) -> None:
        event = {
            "hook_event_name": "PreToolUse",
            "tool_name": "request_user_input",
            "cwd": "/work/example-project",
            "tool_input": {
                "questions": [
                    {
                        "question": "Secret question text?",
                        "options": [{"label": "Secret answer"}],
                    }
                ]
            },
        }

        result, stderr = self.run_main(event)

        self.assertEqual(result, 0)
        self.assertEqual(stderr, "")
        send_mock.assert_called_once_with(
            title="Codex is waiting for input",
            message="Project: example-project\nQuestions: 1",
            priority=4,
            tags=["question", "computer"],
        )
        notification = repr(send_mock.call_args)
        self.assertNotIn("Secret question text", notification)
        self.assertNotIn("Secret answer", notification)

    @patch("question_notify.send_notification")
    def test_counts_three_questions(self, send_mock) -> None:
        event = {
            "hook_event_name": "PreToolUse",
            "tool_name": "request_user_input",
            "cwd": "/work/project",
            "tool_input": {
                "questions": [{"id": "one"}, {"id": "two"}, {"id": "three"}]
            },
        }

        result, _ = self.run_main(event)

        self.assertEqual(result, 0)
        self.assertEqual(
            send_mock.call_args.kwargs["message"],
            "Project: project\nQuestions: 3",
        )

    @patch("question_notify.send_notification")
    def test_ignores_other_events_and_tools(self, send_mock) -> None:
        events = (
            {
                "hook_event_name": "PostToolUse",
                "tool_name": "request_user_input",
            },
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "exec_command",
            },
        )

        for event in events:
            with self.subTest(event=event):
                result, _ = self.run_main(event)
                self.assertEqual(result, 0)

        send_mock.assert_not_called()

    @patch("question_notify.send_notification")
    def test_invalid_json_does_not_block_codex(self, send_mock) -> None:
        stderr = io.StringIO()

        with (
            patch("sys.stdin", io.StringIO("not-json")),
            patch("sys.stderr", stderr),
        ):
            result = question_notify.main()

        self.assertEqual(result, 0)
        self.assertIn("Could not read PreToolUse event", stderr.getvalue())
        send_mock.assert_not_called()

    @patch("question_notify.send_notification")
    def test_non_object_event_does_not_block_codex(self, send_mock) -> None:
        result, stderr = self.run_main(["not", "an", "event"])

        self.assertEqual(result, 0)
        self.assertIn("expected a JSON object", stderr)
        send_mock.assert_not_called()

    @patch(
        "question_notify.send_notification",
        side_effect=OSError("ntfy unavailable"),
    )
    def test_send_failure_does_not_block_codex(self, send_mock) -> None:
        event = {
            "hook_event_name": "PreToolUse",
            "tool_name": "request_user_input",
            "cwd": "",
            "tool_input": {"questions": [{"id": "one"}]},
        }

        result, stderr = self.run_main(event)

        self.assertEqual(result, 0)
        self.assertIn("Could not send request_user_input", stderr)
        send_mock.assert_called_once()

    def test_project_name(self) -> None:
        self.assertEqual(question_notify.project_name("/work/demo"), "demo")
        self.assertEqual(question_notify.project_name(""), "unknown project")


if __name__ == "__main__":
    unittest.main()
