# Hermes Click

<div align="center">

## Read now or later.

**Give automatic Hermes alerts buttons in a private Telegram chat.**<br>
Mark one alert read, dismiss it, or get a fresh reminder in five minutes.

[Installation](#installation) · [Usage](#usage) · [Privacy](#privacy-and-disclosure) · [MIT](LICENSE)

</div>

### What Hermes Click does

```text
Alert · backup:weekly-12
Weekly backup finished. One folder was skipped.

Local choice only. No approval.
[ Mark read ] [ Remind in 5 min ] [ Dismiss ]
```

| You choose | What happens |
| :--- | :--- |
| Mark read | Click records a local receipt and tries to update the message. |
| Remind in 5 min | A second alert becomes due in five minutes, even across a restart. It offers Mark read only. |
| Dismiss | Close this alert locally. Later events still arrive. |

> [!IMPORTANT]
> A tap records a choice immediately. The popup and message edit are confirmations, not a second approval step. Buttons do not run commands, publish anything or authorize an agent.

## Installation

Use a single-user macOS or Linux profile with Hermes Agent 1.0.2 or later, Python 3.11+ and a working Telegram gateway. Start a private chat with your bot first.

1. Once listed, install with `hermes plugins install hermes-click --enable`. For local evaluation instead, copy this directory without Git metadata into the active profile’s `plugins/hermes-click` and run `hermes plugins enable hermes-click --no-allow-tool-override`.
2. Configure the recipient below. Use the numeric bot ID, **not** its token. Use your own Telegram user ID, not a group ID.
3. Enable the delivery route with `hermes config set platforms.hermesclick.enabled true`. Restart the gateway during a safe window so both registrations load.

## Configuration

Set `PROFILE` to your absolute, physical Hermes profile directory. It must belong to you and have mode `0700`. Replace the example numbers and job ID before running:

```sh
PROFILE="${HERMES_HOME:-$HOME/.hermes}"
CLICK="$PROFILE/plugins/hermes-click/__init__.py"
python3 "$CLICK" --home "$PROFILE" init --bot 51 --user 42 --job daily
python3 "$CLICK" --home "$PROFILE" status
```

Repeat `--job` for each existing cron job ID (1–48 ASCII letters, digits, underscores or hyphens). Omit it for local producers only. Initialization refuses to overwrite existing state.

Verify the heartbeat advances before changing any delivery target.

## Usage

**Hermes cron.** Set the selected job’s `deliver` field to `hermesclick:daily`, replacing `daily` with the exact job ID. Use short, text-only output and disable response wrapping. No other jobs are intercepted.

**Local automation.** A trusted process can submit a single JSON object on standard input. Use a unique event ID per occurrence. Repeating the same ID and summary returns `duplicate`; conflicting content fails.

```sh
printf '%s\n' '{"event":"backup:weekly-12","summary":"Weekly backup finished. One folder was skipped."}' |
  python3 "$CLICK" --home "$PROFILE" emit
```

Local event IDs use 1–96 ASCII letters, digits, dots, colons, underscores or hyphens. Start with a letter or digit.

Summaries must be nonblank, single-line text up to 500 characters. Both inputs reject Unicode line and paragraph separators (U+2028 and U+2029). Cron collapses ordinary whitespace first. Unicode category C characters are rejected after normalization.

> [!WARNING]
> Cron success means local queue acceptance, not Telegram delivery. The cron route requires a heartbeat within 20 seconds. Local submissions can queue offline. Neither path falls back to another destination.

<details><summary>Delivery, recovery and removal</summary>

- One worker checks about every four seconds. Backlogs, downtime and errors can delay reminders. A heartbeat does not verify connectivity.
- Cron IDs combine the job ID and a digest of its execution ID. A fresh execution is a new event.
- `status` shows Unix timestamps, message IDs and choices. `sent` means Telegram returned the expected message and keyboard, not that anyone read it.
- `uncertain` means a send started without verified completion. Check the chat before intentionally creating a new event. Click does not retry that send.
- Click first sends plain text, then saves the message binding before adding buttons. `attaching` means the keyboard edit is unconfirmed. The alert may remain text-only; any buttons already visible still work until expiry or use.
- `done` is durable even if the receipt edit fails. `edited` is 0 before the attempt, -1 if unconfirmed and 1 after success.
- Restore original cron destinations before disabling or removing the plugin. Stop the gateway before archiving `plugin-data/hermes-click` privately. Reinitialize to change identities or jobs; old buttons and pending reminders will not transfer.

</details>

## Privacy and disclosure

| Surface | Scope |
| :--- | :--- |
| Telegram | Your configured bot sends event IDs, text, buttons and receipts to one private chat. No groups, topics or inline messages. |
| Storage | `plugin-data/hermes-click/events.db` under the profile, plus SQLite’s temporary journal. Local plaintext, owner-only directory and database. |
| Retention | Event text, IDs, times, route, job list, choices and delivery metadata remain until you remove the state. Unused button hashes expire after seven days. |
| Gateway | In-process platform sender and Telegram handler, with a background task. No separate polling, token file access, subprocesses, model calls or telemetry by Click. |

Treat producers and the local OS account as trusted. Another process with your privileges can read or change state. Avoid secrets in alerts. Hermes and Telegram have their own retention policies.

## How it works

Each button has an independent random value. Click checks the bot, author, private chat, message, expiry and stored hash. One SQLite transaction consumes the choices and schedules any reminder.

Click does not mirror alerts into agent sessions, save drafts, observe replies or change upstream records. Ordinary Telegram replies still follow your gateway rules.

## Development

Use the Hermes Python environment with its Telegram dependencies:

```sh
python -m unittest discover -s tests -v
hermes plugins validate .
```

Tested locally on macOS with the Hermes loader, cron scheduler and simulated Telegram delivery. Live Telegram, Linux and catalog installation have not been verified for this release.

## Security and contributions

Report vulnerabilities privately to the maintainer. Do not include bot tokens, real alerts or databases. Include a synthetic regression test with behavioral changes.

## License

[MIT](LICENSE). The project maintainer defined the product and safety boundaries. An AI coding agent wrote implementation and tests.

Hermes Agent is a separate MIT-licensed project by Nous Research. Telegram and python-telegram-bot are separate projects. No host or SDK code is bundled. Independent project, not affiliated with or endorsed by those projects.
