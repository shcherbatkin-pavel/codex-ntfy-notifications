# codex-ntfy-notifications

Mobile push notifications for OpenAI Codex via [ntfy](https://ntfy.sh/).
Get notified when Codex finishes a turn, waits for your input, or requests
permission to perform an action.

The integration uses only the Python standard library and supports Python 3.10
or newer. The configuration example below targets Linux paths.

## How it works

- Codex runs `turn_notify.py` through its `notify` setting after an agent turn
  completes. The script forwards the last assistant message to ntfy.
- Question-like messages receive a higher-priority notification. This is a
  text-based heuristic, not a distinct Codex lifecycle event.
- Codex runs `permission_notify.py` through the `PermissionRequest` hook before
  showing an approval prompt. The hook sends the request details to ntfy but
  does not approve or deny the action; the normal Codex prompt remains in
  control.

## Installation

Clone the repository and copy the notification scripts to your Codex directory:

```bash
git clone https://github.com/shcherbatkin-pavel/codex-ntfy-notifications.git
cd codex-ntfy-notifications
mkdir -p ~/.codex
install -m 755 send_ntfy.py turn_notify.py permission_notify.py ~/.codex/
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
```

Restart Codex after changing the configuration.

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

## Privacy and security

This project sends assistant messages and permission-request details, including
commands, to the public `https://ntfy.sh/` service. Anyone who knows the topic
name can subscribe to it or publish messages to it.

Treat the topic name as a secret delivery address: generate a long random value,
keep `~/.codex/ntfy_topic` private, and never commit the real topic to Git.

## License

[MIT](LICENSE)
