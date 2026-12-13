# Changelog

## 0.2.0

- Answer a question with 2–8 custom buttons in a private Telegram chat. Native Hermes choices remain available. You can still type your answer.
- A scheduled agent can ask one private recipient a question. Tapping an option starts a turn in that chat, not a second run of the job.
- Conversation buttons expire after 24 hours. The first valid tap consumes the options, even if queuing the reply fails. If Telegram reports that failure, type your answer.
- **Upgrade:** install `choices.py` alongside `__init__.py` and `plugin.yaml`. Conversational replies require explicit gateway injection permission. The question and chosen label can reach the model provider. Local alert receipts stay local.

See [setup and privacy](README.md#configuration) or [configuração e privacidade](README.pt-BR.md#configuração).

## 0.1.0

- Private Telegram alerts from selected jobs and local scripts, with read receipts, dismissal and a five-minute reminder.
