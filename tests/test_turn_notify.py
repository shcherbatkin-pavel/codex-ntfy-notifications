from __future__ import annotations

import json
import unittest
from unittest.mock import patch

import turn_notify


class LooksLikeQuestionTests(unittest.TestCase):
    def test_ignores_quoted_question_before_completion_summary(self) -> None:
        message = (
            "Переделал подтверждение:\n\n"
            "- короткий вопрос: «Удалить незавершённую попытку?»;\n"
            "- действия: «Удалить» и «Назад».\n\n"
            "Frontend-тесты и production-сборка прошли."
        )

        self.assertFalse(turn_notify.looks_like_question(message))

    def test_detects_direct_question_in_final_paragraph(self) -> None:
        message = (
            "Я проверил доступные варианты.\n\n"
            "Какой вариант вы хотите использовать?"
        )

        self.assertTrue(turn_notify.looks_like_question(message))

    def test_detects_question_with_options_in_same_paragraph(self) -> None:
        message = (
            "Какой вариант выбрать?\n"
            "- Сохранить текущие данные\n"
            "- Начать заново"
        )

        self.assertTrue(turn_notify.looks_like_question(message))

    def test_detects_request_markers_in_final_paragraph(self) -> None:
        markers = (
            "Уточните значение",
            "Выберите вариант",
            "Подтвердите действие",
        )

        for marker in markers:
            with self.subTest(marker=marker):
                self.assertTrue(
                    turn_notify.looks_like_question(
                        f"Подготовка завершена.\n\n{marker}"
                    )
                )


class TurnNotifyTests(unittest.TestCase):
    def run_main(self, event: object) -> int:
        with patch("sys.argv", ["turn_notify.py", json.dumps(event)]):
            return turn_notify.main()

    @patch("turn_notify.send_notification")
    def test_sends_completed_notification_for_completion_report(
        self,
        send_mock,
    ) -> None:
        event = {
            "type": "agent-turn-complete",
            "cwd": "/work/example-project",
            "last-assistant-message": (
                "Диалог спрашивает: «Удалить незавершённую попытку?»\n\n"
                "Frontend-тесты и production-сборка прошли."
            ),
        }

        result = self.run_main(event)

        self.assertEqual(result, 0)
        send_mock.assert_called_once_with(
            title="Codex completed a turn",
            message=(
                "Project: example-project\n\n"
                "Диалог спрашивает: «Удалить незавершённую попытку?»\n\n"
                "Frontend-тесты и production-сборка прошли."
            ),
            priority=3,
            tags=["white_check_mark", "computer"],
        )

    @patch("turn_notify.send_notification")
    def test_sends_waiting_notification_for_final_question(
        self,
        send_mock,
    ) -> None:
        event = {
            "type": "agent-turn-complete",
            "cwd": "/work/example-project",
            "last-assistant-message": (
                "Проверка завершена.\n\n"
                "Какой вариант выбрать?"
            ),
        }

        result = self.run_main(event)

        self.assertEqual(result, 0)
        send_mock.assert_called_once_with(
            title="Codex is waiting for input",
            message=(
                "Project: example-project\n\n"
                "Проверка завершена.\n\n"
                "Какой вариант выбрать?"
            ),
            priority=4,
            tags=["question", "computer"],
        )


if __name__ == "__main__":
    unittest.main()
