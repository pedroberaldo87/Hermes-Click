# Hermes Click

<div align="center">

# One click. No typing.

Which update would you like to see first?<br>Tap an option and Hermes picks up the conversation.

**Answer questions and manage alerts in a private Telegram chat with Hermes Click.**

**English** · [Português](README.pt-BR.md)

[![GitHub stars](https://img.shields.io/github/stars/pedroberaldo87/Hermes-Click?style=for-the-badge&logo=github)](https://github.com/pedroberaldo87/Hermes-Click/stargazers)
[![MIT](https://img.shields.io/badge/license-MIT-yellow?style=for-the-badge)](LICENSE)
![Hermes Agent ≥ 1.0.2](https://img.shields.io/badge/Hermes_Agent-%E2%89%A5_1.0.2-blueviolet?style=for-the-badge)
![Telegram](https://img.shields.io/badge/Telegram-private_chat-168ACD?style=for-the-badge)

[Features](#features) · [Installation](#installation) · [Usage](#usage) · [Privacy](#privacy-and-disclosure) · [How it works](#how-it-works)

**Star this repository to help others find Hermes Click.**

</div>

![Hermes taps a phone beside a blue notification bell and the words Hermes Click](docs/cover.jpg)

### What Hermes Click does

<table>
<tr>
<td width="50%" valign="top">
<ul><li><b>Choose which cron jobs send alerts</b></li><li><b>Send alerts from local scripts</b></li></ul>
</td>
<td width="50%" valign="top">
<ul><li><b>Get one reminder per alert</b></li><li><b>Save choices locally</b></li></ul>
</td>
</tr>
</table>

**Dismiss this alert without muting the next one.**

<p align="center"><sub>Answer in your language. Local alert controls are in English.</sub></p>

## About

| Click | Click does not |
| :--- | :--- |
| Receives selected cron output and local events | intercept all Hermes messages |
| Sends to one private chat | deliver to groups or topics |
| Saves your choice locally | update the source system |
| Schedules a reminder due in five minutes | guarantee an exact delivery time |

> [!WARNING]
> The first valid tap counts. A conversational choice acts like a message from you. A local alert button only records a choice or schedules a reminder. Neither replaces an approval.

> [!NOTE]
> See the [conversation tests](tests/test_choices.py) and [alert tests](tests/test_click.py).

## Features

### Choose what to read first

A real Telegram exchange with sample data. Tap **Project updates** to get the project news in the same chat.

<table><tr>
<td width="50%" valign="top"><img src="docs/choices.png" width="100%" alt="Daily briefing with two choices"></td>
<td width="50%" valign="top"><img src="docs/reply.png" width="100%" alt="Selected topic and reply from Hermes"></td>
</tr></table>

### Local alerts

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/alert.png" width="100%" alt="Telegram alert with three buttons">
<h3>Decide now or later</h3>
<p>Tap <b>Remind in 5 min</b> if you’re busy.</p>
<ul><li>Mark read records that you saw it</li><li>Dismiss closes this alert</li></ul>
<p><kbd>Telegram</kbd></p>
</td>
<td width="50%" valign="top">
<img src="docs/receipt.png" width="100%" alt="Reminder confirmation">
<h3>Check the time</h3>
<p>The receipt shows when your reminder is due.</p>
<ul><li>Time shown in UTC</li><li>Only Mark read on reminders</li></ul>
<p><kbd>Telegram</kbd></p>
</td>
</tr>
</table>

<details><summary>Features and test coverage</summary>

- Pending reminders survive gateway restarts.
- Click filters duplicate events and accepts only the jobs you select for cron delivery.
- Original alert testing:
  - Linux: Docker, Python 3.14, python-telegram-bot 22.6.
  - macOS: real Hermes 1.0.2 plugin loader and cron scheduler.
- Cases include competing taps, replay, restarts, lost edits, route checks and file permissions.
- In a live Telegram chat, a local alert arrived with three buttons. Tapping **Remind in 5 min** scheduled the reminder and updated the message. Catalog installation has not been tested.
- AI-assisted translation; no native-speaker review confirmed.

</details>

## Installation

**[What’s new in 0.2.1](CHANGELOG.md)** · Conversational replies use two internal Hermes interfaces: one confirms that a scheduled run has exactly one private recipient, the other asks the Telegram adapter who may tap a button. Chat identity comes from Hermes’s documented session reader. A Hermes update may break either check; the plugin then refuses to send. These instructions cover manual installation, not the catalog.

| You need | Notes |
| :--- | :--- |
| Hermes Agent 1.0.2+ | Single-user profile on macOS or Linux |
| Python 3.11+ | Hermes environment with Telegram dependencies |
| Telegram gateway | Start a private chat with your working bot first. |

1. Download and extract the repository. Open a terminal in its root folder.
2. Check that `HERMES_HOME` points to your active profile. The default is `~/.hermes`.
3. For a fresh install, run this block. Keep the terminal open for setup.

```sh
PROFILE=${HERMES_HOME:-$HOME/.hermes}
DIR="$PROFILE/plugins/hermes-click"
mkdir -p "$PROFILE/plugins" &&
  mkdir "$DIR" &&
  cp __init__.py choices.py plugin.yaml \
    "$DIR/" &&
  hermes plugins enable \
    hermes-click \
    --no-allow-tool-override
```

## Configuration

### Conversational replies (optional)

Versions 0.2.0 and later need all three files above. To upgrade a manual installation, back up the plugin folder and replace only those files. Keep your databases. Skip `init` if you only want conversational replies.

This permission lets the plugin submit your choice to the agent as a user message. Grant it only to a plugin you trust.

```sh
hermes config set \
  plugins.entries.hermes-click.allow_gateway_injection \
  true
```

Restart the gateway when safe and use a fresh conversation. Try “Ask me whether I want a summary or the full report.” Hermes can use native `clarify` buttons. Where the agent would otherwise list options in text, `hermes_click` offers 2–8 replies. The agent decides which format to use. You can still type. To revoke access, set the same key to `false` and restart the gateway.

An agent-run job can ask one private Telegram recipient a question. A tap starts a new turn in the chat, not a continuation of the job. Script output does not automatically become a question.

### Local alerts (optional)

- Use the absolute profile path without symlinks. You must own it, with mode `0700`.
- Replace both numeric IDs and `daily` with your own values. Use the bot ID, **never its token**.

For local alerts only, leave out `--job daily`.

```sh
click_alert() {
  python3 "$DIR/__init__.py" \
    --home "$PROFILE" "$@"
}
click_alert init \
  --bot 51 --user 42 --job daily
hermes config set \
  platforms.hermesclick.enabled \
  true
```

Restart the gateway when safe. Run this twice several seconds apart and check that `heartbeat` advances before routing a job.

```sh
click_alert status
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

### Local alerts

| Where | Try |
| :--- | :--- |
| Hermes cron | For job `daily`, set `deliver: hermesclick:daily` and `wrap_response: false`. Substitute the exact job ID. |
| Local script | Send one JSON object on standard input in the same shell. |

```sh
click_alert emit <<'JSON'
{
  "event": "backup:weekly-12",
  "summary": "Backup finished."
}
JSON
```

Try the same event again. You should see `duplicate` instead of a second alert.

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

Conversation buttons expire after 24 hours. The plugin stores session references, routing data and hashes in `replies/choices.sqlite` under its data directory. Expired rows are cleared on the next database access. This does not erase Telegram or Hermes history.

| Surface | In short |
| :--- | :--- |
| Telegram | Event ID, text, buttons, callback answers and receipts via the gateway bot |
| SQLite | Plaintext `plugin-data/hermes-click/events.db` and temporary journal under the profile |
| Agent | The question and selected label enter the conversation and may reach your model provider. Local alert receipts are not forwarded to the agent. |

<details><summary>Access and retention</summary>

- Event text, IDs, timestamps, job list, route, choices and delivery records remain until you remove the state.
- Click uses the gateway’s Telegram client. No separate polling, subprocesses, token file reads or telemetry by Click.
- Hermes and Telegram have separate retention policies.

</details>

> [!IMPORTANT]
> Trust only known producers. Processes running as you can read or change the database. Keep secrets out of alerts.

## How it works

| Hermes cron / CLI ⇄ SQLite ⇄ Gateway ⇄ Telegram |
| :--- |

- `register` connects the `hermesclick` sender and Telegram callback handler inside the gateway.
- `tick` checks about every four seconds, sends text and binds the message ID before adding buttons. Errors and backlogs can delay delivery.
- `consume` checks bot, user, chat, message, button hash and seven-day expiry. One transaction consumes all choices for that message and schedules any reminder.

<details><summary>Plugin files</summary>

[Implementation](__init__.py) · [Manifest](plugin.yaml)

</details>

## Development

From the repository root in the Hermes Python environment:

```sh
python -m unittest discover \
  -s tests -v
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