# Hermes Click

<div align="center">

# Read now or later.

An alert arrives while you’re busy.<br>Get a reminder without typing a reply.

**Hermes Click puts three buttons on automatic alerts in your private Telegram chat.**

**English** · [Português](README.pt-BR.md)

[![MIT](https://img.shields.io/badge/license-MIT-yellow?style=for-the-badge)](LICENSE)
![Hermes Agent ≥ 1.0.2](https://img.shields.io/badge/Hermes_Agent-%E2%89%A5_1.0.2-blueviolet?style=for-the-badge)
![Telegram](https://img.shields.io/badge/Telegram-private_chat-168ACD?style=for-the-badge)

[Features](#features) · [Installation](#installation) · [Usage](#usage) · [Privacy](#privacy-and-disclosure) · [How it works](#how-it-works)

If Click helps you, star this repository to help others find it.

</div>

![Hermes taps a phone beside a blue notification bell and the words Hermes Click](docs/cover.jpg)

### What Hermes Click does

| Mark read | Remind in 5 min | Dismiss |
| :--- | :--- | :--- |
| Record that you read it. | Schedule one reminder. | Close just this alert. |

**You decide what needs another look without leaving Telegram.**

```text
Alert · backup:weekly-12
Backup finished.

Local choice only. No approval.
[ Mark read ] [ Remind in 5 min ] [ Dismiss ]
```

<sub>Text example, not a screenshot. Click’s interface is in English.</sub>

## About

| Click | Click does not |
| :--- | :--- |
| Receives selected cron output and local events | intercept all Hermes messages |
| Sends to one private chat | deliver to groups or topics |
| Saves your choice locally | update the source system |
| Schedules a reminder due in five minutes | guarantee an exact delivery time |

> [!WARNING]
> The first valid tap counts immediately. The popup and message edit are receipts. No button approves work, runs commands or asks an agent to act.

> [!NOTE]
> **Tested** on Linux and macOS with simulated Telegram. [Test cases](tests/test_click.py)

## Features

<table><tr>
<td width="50%" valign="top">
<h3>Come back to one alert</h3>
The reminder stays queued across restarts.
<ul><li>One reminder per alert</li><li>Only Mark read on reminders</li></ul>
<kbd>Telegram</kbd>
</td>
<td width="50%" valign="top">
<h3>Choose what reaches you</h3>
Route individual jobs or send local events.
<ul><li>Match jobs by ID</li><li>Skip duplicate events</li></ul>
<kbd>Hermes cron</kbd> <kbd>CLI</kbd>
</td></tr></table>

<details><summary>Coverage and limits</summary>

- **12 tests passed three times on each platform.**
  - Linux: Docker, Python 3.14, python-telegram-bot 22.6.
  - macOS: real Hermes 1.0.2 plugin loader and cron scheduler.
- Cases include competing taps, replay, restarts, lost edits, route checks and file permissions.
- No live Telegram or catalog installation test for this version.
- AI-assisted translation; no native-speaker review confirmed.

</details>

## Installation

| You need | Notes |
| :--- | :--- |
| Hermes Agent 1.0.2+ | Single-user profile on macOS or Linux |
| Python 3.11+ | Hermes environment with Telegram dependencies |
| Telegram gateway | Start a private chat with your working bot first. |

1. Copy the repository contents except `.git` to `plugins/hermes-click` under the active profile.
2. In that profile, run `hermes plugins enable hermes-click --no-allow-tool-override`.
3. Configure the recipient below before restarting the gateway.

## Configuration

- Use the absolute profile path without symlinks. You must own it, with mode `0700`.
- Replace both numeric IDs and `daily` with your own values. Use the bot ID, **never its token**.

```sh
PROFILE="${HERMES_HOME:-$HOME/.hermes}"
CLICK="$PROFILE/plugins/hermes-click/__init__.py"
python3 "$CLICK" --home "$PROFILE" init \
  --bot 51 --user 42 --job daily
hermes config set \
  platforms.hermesclick.enabled true
```

Restart the gateway when safe. Run this twice several seconds apart and check that `heartbeat` advances before routing a job.

```sh
python3 "$CLICK" --home "$PROFILE" status
```

<details><summary>Job selection, troubleshooting and removal</summary>

- Repeat `--job` for each existing ID or omit it for local events only.
- IDs accept 1–48 ASCII letters, digits, underscores or hyphens.
- If the heartbeat stalls, check the profile, bot ID, gateway and permissions.
- Restore previous cron destinations before disabling Click.
- Stop the gateway before moving `plugin-data/hermes-click` to a private backup.
- `init` refuses existing state. A new setup for another machine, user, bot or job list starts without old buttons or reminders.

</details>

## Usage

| Where | Try |
| :--- | :--- |
| Hermes cron | For job `daily`, set `deliver: hermesclick:daily` and `wrap_response: false`. Substitute the exact job ID. |
| Local script | Send one JSON object on standard input in the same shell. |

```sh
python3 "$CLICK" --home "$PROFILE" emit <<'JSON'
{
  "event": "backup:weekly-12",
  "summary": "Backup finished."
}
JSON
```

> [!WARNING]
> `queued` means local acceptance, not Telegram delivery. Cron needs a heartbeat at most 20 seconds old. Local events can queue offline. Click has no fallback destination.

<details><summary>Input limits and delivery status</summary>

- Use nonblank text only, one line, up to 500 characters. Cron collapses ordinary whitespace first.
- Both paths reject U+2028, U+2029 and remaining Unicode category C characters.
- Local IDs: 1–96 ASCII letters, digits or `_.:-`, starting with a letter or digit.
- Reusing an ID with the same text returns `duplicate`. Different text fails. Each new cron execution gets its own ID.
- `uncertain`: check the chat before sending a new event. Click does not retry an unverified send.
- `attaching`: buttons may be missing. Visible buttons can still work until used or expired.
- `sent`: Telegram returned the expected message and buttons, not proof of reading.
- `done`: choice saved. Receipt edit (`edited`): pending `0`, unconfirmed `-1`, successful `1`.

</details>

## Privacy and disclosure

| Surface | In short |
| :--- | :--- |
| Telegram | Event ID, text, buttons, callback answers and receipts via the gateway bot |
| SQLite | Plaintext `plugin-data/hermes-click/events.db` and temporary journal under the profile |
| Agent | Click does not forward choices to a model. Regular replies follow gateway rules. |

<details><summary>Access and retention</summary>

- Event text, IDs, timestamps, job list, route, choices and delivery records remain until you remove the state.
- Click uses the gateway’s Telegram client. No separate polling, subprocesses, token file reads or telemetry by Click.
- Hermes and Telegram have separate retention policies.

</details>

> [!IMPORTANT]
> Trust only known producers. Processes running as you can read or change the database. Keep secrets out of alerts.

## How it works

| Hermes cron / CLI ⇄ SQLite ⇄ Hermes gateway ⇄ Telegram |
| :--- |

- `register` connects the `hermesclick` sender and Telegram callback handler inside the gateway.
- `tick` checks about every four seconds, sends text and binds the message ID before adding buttons. Errors and backlogs can delay delivery.
- `consume` checks bot, user, chat, message, button hash and seven-day expiry. One transaction consumes all choices for that message and schedules any reminder.

[Implementation](__init__.py) · [Manifest](plugin.yaml)

## Development

From the repository root in the Hermes Python environment:

```sh
python -m unittest discover -s tests -v
hermes plugins validate .
```

## Security

Report vulnerabilities privately to the maintainer. Omit tokens, real alerts and databases.

## Contributing

Include a regression test with synthetic data for behavior changes.

## License

[MIT](LICENSE) · Hermes Click contributors

Independent project. Not affiliated with or endorsed by Nous Research, Telegram or python-telegram-bot.

<details><summary>Credits and notices</summary>

- The maintainer defined the product and safety boundaries. An AI coding agent wrote the implementation and tests.
- Hermes Agent is an MIT-licensed project by Nous Research. Click bundles no host or SDK code.

</details>
