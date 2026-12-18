# Changelog

## 0.2.1

- Conversation checks read the session through Hermes’s documented `get_session_env` instead of an internal function. Click still accepts only a chat that Hermes bound to this turn, and now refuses to run if the process environment carries any session name it reads.
- Two internal Hermes interfaces remain, because Hermes offers no public way to count a scheduled run’s recipients or to ask who may tap a button. If either breaks after a Hermes update, Click refuses to send.
- Tests that run inside a Hermes session no longer inherit its session variables.

## 0.2.0

- Answer a question with 2–8 custom buttons in a private Telegram chat. Native Hermes choices remain available. You can still type your answer.
- A scheduled agent can ask one private recipient a question. Tapping an option starts a turn in that chat, not a second run of the job.
- Conversation buttons expire after 24 hours. The first valid tap consumes the options, even if queuing the reply fails. If Telegram reports that failure, type your answer.
- **Upgrade:** install `choices.py` alongside `__init__.py` and `plugin.yaml`. Conversational replies require explicit gateway injection permission. The question and chosen label can reach the model provider. Local alert receipts stay local.

See [setup and privacy](README.md#configuration) or [configuração e privacidade](README.pt-BR.md#configuração).

## 0.1.0

- Private Telegram alerts from selected jobs and local scripts, with read receipts, dismissal and a five-minute reminder.
