# codex-ntfy-notifications

Mobile push notifications for OpenAI Codex via [ntfy](https://ntfy.sh/).
Get notified when Codex finishes a turn, waits for your input, or requests
permission to perform an action.

The integration uses only the Python standard library and supports Python 3.10
or newer. The configuration example below targets Linux paths.

## How it works

- Codex runs `turn_notify.py` through its `notify` setting after an agent turn
  completes. The script forwards the last assistant message to ntfy.
- Messages whose final non-empty paragraph looks like a question receive a
  higher-priority notification. Limiting the text-based heuristic to the
  conclusion avoids treating quoted questions in completion reports as input
  requests; this is still not a distinct Codex lifecycle event.
- Codex runs `permission_notify.py` through the `PermissionRequest` hook before
  showing an approval prompt. The hook sends the request details to ntfy but
  does not approve or deny the action; the normal Codex prompt remains in
  control.
- Codex runs `question_notify.py` through the `PreToolUse` hook when the
  `request_user_input` tool displays a structured question card. The
  notification includes only the project name and question count, not the
  question text or answer choices.

## Installation

Clone the repository and copy the notification scripts to your Codex directory:

```bash
git clone https://github.com/shcherbatkin-pavel/codex-ntfy-notifications.git
cd codex-ntfy-notifications
mkdir -p ~/.codex
install -m 755 \
  send_ntfy.py \
  turn_notify.py \
  permission_notify.py \
  question_notify.py \
  ~/.codex/
```

## Create an ntfy topic

Generate a long, random topic name:

```bash
python3 -c 'import secrets; print("codex-" + secrets.token_hex(16))'
```

Save the generated value and restrict access to the file:

```bash
printf '%s\n' '<generated-topic>' > ~/.codex/ntfy_topic
chmod 600 ~/.codex/ntfy_topic
```

Subscribe to the same topic in the ntfy mobile app.

## Configure Codex

Merge the following settings into `~/.codex/config.toml`. Replace `<username>`
with your Linux username. If your configuration already has a `[features]`
section, add `hooks = true` to that section instead of creating a duplicate.

```toml
notify = [
  "python3",
  "/home/<username>/.codex/turn_notify.py"
]

[features]
hooks = true

[[hooks.PermissionRequest]]
matcher = "*"

[[hooks.PermissionRequest.hooks]]
type = "command"
command = "/usr/bin/python3 /home/<username>/.codex/permission_notify.py"
timeout = 10
statusMessage = "Sending notification to phone"

[[hooks.PreToolUse]]
matcher = "^request_user_input$"

[[hooks.PreToolUse.hooks]]
type = "command"
command = "/usr/bin/python3 /home/<username>/.codex/question_notify.py"
timeout = 10
statusMessage = "Sending question notification to phone"
```

Restart Codex after changing the configuration. Run `/hooks`, review the new
hook, and trust it before relying on question notifications. Codex stores hook
trust separately and skips new or changed hooks until they are trusted.

## Test the notification

Send a notification manually before relying on the Codex hooks:

```bash
python3 ~/.codex/send_ntfy.py \
  "Codex test" \
  "Notifications are working" \
  3 \
  "white_check_mark,computer"
```

If the command succeeds but no notification arrives, confirm that the mobile
app is subscribed to the exact topic stored in `~/.codex/ntfy_topic`.

To exercise the question hook directly, run:

```bash
printf '%s' '{"hook_event_name":"PreToolUse","tool_name":"request_user_input","cwd":"/tmp/example","tool_input":{"questions":[{"id":"choice"}]}}' \
  | python3 ~/.codex/question_notify.py
```

## Privacy and security

This project sends project names, assistant messages, and permission-request
details, including commands, to the public `https://ntfy.sh/` service. Anyone
who knows the topic name can subscribe to it or publish messages to it.

Treat the topic name as a secret delivery address: generate a long random value,
keep `~/.codex/ntfy_topic` private, and never commit the real topic to Git.

## License

[MIT](LICENSE)
