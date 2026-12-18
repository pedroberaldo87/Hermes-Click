"""Agent button round trip via the registered tool and PTB callback, off network."""

import asyncio
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

spec = importlib.util.spec_from_file_location(
    "click_under_test", Path(__file__).resolve().parents[1] / "__init__.py"
)
click = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = click
spec.loader.exec_module(click)


class Transport:
    id = 71

    def __init__(self):
        self.messages = []
        self.edit_message_text = AsyncMock()

    async def send_message(self, **kw):
        msg = NS(
            **kw,
            message_id=len(self.messages) + 1,
            chat=NS(type="private"),
            from_user=NS(id=self.id, is_bot=True),
            message_thread_id=None,
        )
        self.messages.append(msg)
        return msg

    async def edit_message_reply_markup(self, chat_id, message_id, reply_markup):
        msg = self.messages[message_id - 1]
        assert msg.chat_id == chat_id
        msg.reply_markup = reply_markup
        return msg


class Choices(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # A test run started inside a Hermes session inherits these; the plugin refuses them by design.
        clean = patch.dict(os.environ)
        clean.start()
        self.addCleanup(clean.stop)
        for name in [n for n in os.environ if n.startswith(("HERMES_SESSION_", "HERMES_CRON_AUTO_DELIVER_"))]:
            del os.environ[name]
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name).resolve() / "plugin-data" / "agent-plugin-click"
        self.bot = Transport()
        handlers = []
        self.app = NS(
            bot=self.bot,
            running=True,
            handlers={0: handlers},
            add_handler=handlers.append,
            remove_handler=handlers.remove,
        )
        self.ctx = NS(
            state=NS(data_dir=self.data),
            profile_name="sample",
            current_cron_execution=Mock(return_value=None),
            cron_delivery_platforms=Mock(return_value=("telegram",)),
            session_surface=Mock(return_value="telegram"),
            in_delegated_child=Mock(return_value=False),
            fork_origin=lambda: "",
            inject_message=Mock(return_value=True),
            register_platform=Mock(),
            on_unload=Mock(),
            register_tool=Mock(),
            register_hook=Mock(),
            register_system_prompt_section=Mock(),
            register_telegram_handler=Mock(),
        )
        self.env = {
            "HERMES_SESSION_" + k: v
            for k, v in dict(
                CHAT_ID="43",
                USER_ID="43",
                ACTOR_ID="43",
                CHAT_TYPE="dm",
                PLATFORM="telegram",
                PROFILE="sample",
                KEY="agent:sample:telegram:dm:43",
                ID="dialog",
                MESSAGE_ID="404",
            ).items()
        }
        click.register(self.ctx)
        self.addCleanup(self.ctx.on_unload.call_args.args[0])
        self.auth = Mock(return_value=True)
        self.ctx.register_telegram_handler.call_args.args[0](
            self.app, NS(_is_callback_user_authorized=self.auth)
        )

    async def test_complement_native_buttons(self):
        guide = self.ctx.register_system_prompt_section.call_args.args[1]({"platform": "telegram"})
        self.assertIn("Keep native clarify", guide)
        self.assertIn("instead of plain text", guide)
        self.assertIn("2–8", guide)
        self.assertIn("Never use both", guide)
        self.assertIn("Preserve every native confirmation", guide)
        self.assertNotIn("proactively use", guide)

    async def test_round_trip(self):
        self.ctx.register_tool.assert_called_once()
        tool = self.ctx.register_tool.call_args.kwargs
        self.assertEqual(tool["name"], "hermes_click")
        self.assertEqual(set(tool["default_platforms"]), {"telegram", "cron"})
        prompt = self.ctx.register_system_prompt_section.call_args.args[1]
        self.assertIn("hermes_click", prompt({"platform": "telegram"}))
        self.assertFalse(prompt({"platform": "desktop"}))
        args = {"question": "Qual formato?", "choices": ["Resumo", "Tabela", "Texto livre"]}
        with (
            patch.object(click.choices, "env", self.env.get),
            patch.object(click.choices, "permitted", return_value=True),
        ):
            result = json.loads(await asyncio.to_thread(tool["handler"], args))
            self.assertTrue(result.get("sent"), result)
            (msg,) = self.bot.messages
            self.assertEqual((msg.text, msg.chat_id), (args["question"], 43))
            keys = [b for row in msg.reply_markup.inline_keyboard for b in row]
            self.assertEqual([b.text for b in keys], args["choices"])
            self.assertTrue(all(len(b.callback_data.encode()) <= 64 for b in keys))
            self.assertNotIn("Tabela", keys[1].callback_data)
            await self.tap(msg, keys[1])
            self.ctx.inject_message.assert_called_once()
            call = self.ctx.inject_message.call_args
            self.assertEqual(call.kwargs["session_key"], self.env["HERMES_SESSION_KEY"])
            self.assertIn("Tabela", call.args[0])
            self.assertIn("Qual formato?", call.args[0])
            self.assertNotIn("Resumo", call.args[0])
            await self.tap(msg, keys[0])
            self.assertEqual(self.ctx.inject_message.call_count, 1)
            self.assertIsNone(self.bot.edit_message_text.call_args.kwargs["reply_markup"])

    async def tap(self, msg, key, user=43, data=None):
        q = NS(
            message=msg,
            inline_message_id=None,
            from_user=NS(id=user, is_bot=False),
            data=data or key.callback_data,
            answer=AsyncMock(),
        )
        (handler,) = [x for x in self.app.handlers[0] if x.pattern.match(q.data)]
        await handler.callback(NS(callback_query=q), NS(bot=self.bot))
        q.answer.assert_awaited_once()
        return q.answer.call_args.args[0]

    async def ask(self, **more):
        args = dict(question="Formato do teste?", choices=["Azul", "Verde"])
        args.update(more)
        tool = self.ctx.register_tool.call_args.kwargs["handler"]
        with (
            patch.object(click.choices, "env", self.env.get),
            patch.object(click.choices, "permitted", return_value=True),
        ):
            return json.loads(await asyncio.to_thread(tool, args))

    async def test_authorization_and_missing_context(self):
        self.auth.return_value = False
        self.assertFalse((await self.ask())["sent"])
        self.auth.return_value = True
        self.assertTrue((await self.ask())["sent"])
        (msg,) = self.bot.messages
        self.auth.return_value = False
        await self.tap(msg, msg.reply_markup.inline_keyboard[0][0])
        self.ctx.inject_message.assert_not_called()
        import os

        with patch.dict(os.environ, {"HERMES_SESSION_KEY": "ambient-key"}):
            self.assertEqual(click.choices.env("HERMES_SESSION_KEY"), "")

    async def test_human_turn_requires_a_visible_reply_not_a_silence_marker(self):
        prompt = self.ctx.register_system_prompt_section.call_args.args[1]
        result = await self.ask()
        self.assertTrue(result["sent"])
        for source in (prompt({"platform": "telegram"}), result["next"]):
            with self.subTest(source=source[:24]):
                self.assertNotIn("[SILENT]", source)
                self.assertIn("reply by typing", source)

    async def test_scheduled(self):
        self.ctx.current_cron_execution.return_value = NS(
            job_id="demo", execution_id="run", profile="sample"
        )
        self.ctx.session_surface.return_value = "cron"
        self.env = {
            "HERMES_CRON_AUTO_DELIVER_PLATFORM": "telegram",
            "HERMES_CRON_AUTO_DELIVER_CHAT_ID": "43",
        }
        snapshot = patch.object(click.choices, "single_target", create=True, return_value=False)
        one = snapshot.start()
        self.addCleanup(snapshot.stop)
        self.assertFalse((await self.ask())["sent"])
        one.return_value = True
        with patch.dict(self.env, {"HERMES_CRON_AUTO_DELIVER_THREAD_ID": "7"}):
            self.assertFalse((await self.ask())["sent"])
        result = await self.ask()
        self.assertTrue(result["sent"])
        self.assertIn("[SILENT]", result["next"])
        self.assertFalse((await self.ask())["sent"])
        (msg,) = self.bot.messages
        await self.tap(msg, msg.reply_markup.inline_keyboard[0][0])
        self.assertEqual(
            self.ctx.inject_message.call_args.kwargs["origin"],
            {"platform": "telegram", "chat_type": "dm", "user_id": "43", "chat_id": "43"},
        )
        prompt = self.ctx.register_system_prompt_section.call_args.args[1]
        with patch.object(click.choices, "env", self.env.get):
            self.assertIn("hermes_click", prompt({"platform": "cron"}))
            self.ctx.cron_delivery_platforms.return_value = ("telegram", "email")
            self.assertFalse(prompt({"platform": "cron"}))
        self.ctx.current_cron_execution.return_value.execution_id = "other"
        self.assertFalse((await self.ask())["sent"])

    async def test_bound_card(self):
        self.assertTrue((await self.ask())["sent"])
        (msg,) = self.bot.messages
        k = msg.reply_markup.inline_keyboard[0][1]
        await self.tap(msg, k, user=14)
        for change in [
            dict(chat_id=44),
            dict(message_id=82),
            dict(message_thread_id=2),
            dict(text="Changed"),
            dict(from_user=NS(is_bot=True, id=86)),
            dict(chat=NS(type="group")),
        ]:
            await self.tap(NS(**(vars(msg) | change)), k)
        await self.tap(msg, k, data="hc2:" + "f" * 32)
        self.ctx.inject_message.assert_not_called()
        await asyncio.gather(self.tap(msg, k), self.tap(msg, k))
        self.ctx.inject_message.assert_called_once()

    async def test_route_and_arguments(self):
        for change in [
            dict(chat_id="80"),
            dict(callback="ok"),
            dict(choices=["Yes", "YES"]),
            dict(choices=["/approve", "No"]),
            dict(choices=["Yes", "\u202eNo"]),
            dict(question=""),
            dict(choices=["a"]),
            dict(choices=["A", {"text": "B"}]),
        ]:
            self.assertFalse((await self.ask(**change))["sent"])
        for field, new_value in [
            ("PROFILE", "other"),
            ("ACTOR_ID", ""),
            ("THREAD_ID", "21"),
            ("USER_ID", "1"),
            ("KEY", ""),
            ("PLATFORM", "desktop"),
            ("CHAT_TYPE", "group"),
        ]:
            with patch.dict(self.env, {"HERMES_SESSION_" + field: new_value}):
                self.assertFalse((await self.ask())["sent"])
        self.ctx.in_delegated_child.return_value = True
        self.assertFalse((await self.ask())["sent"])
        self.ctx.in_delegated_child.return_value = False
        self.assertFalse(self.bot.messages)
        self.assertTrue((await self.ask())["sent"])

    async def test_reset_and_expiration(self):
        self.assertTrue((await self.ask())["sent"])
        reset = self.ctx.register_hook.call_args.args[1]
        reset(old_session_id=self.env["HERMES_SESSION_ID"], new_session_id="replacement")
        (msg,) = self.bot.messages
        await self.tap(msg, msg.reply_markup.inline_keyboard[0][0])
        self.assertTrue((await self.ask())["sent"])
        msg = self.bot.messages[-1]
        with patch("time.time", return_value=time.time() + 86401):
            await self.tap(msg, msg.reply_markup.inline_keyboard[0][0])
        self.ctx.inject_message.assert_not_called()

    async def test_denied_and_replay(self):
        self.assertTrue((await self.ask())["sent"])
        (msg,) = self.bot.messages
        k = msg.reply_markup.inline_keyboard[0][1]
        self.ctx.inject_message.return_value = False
        self.assertIn("not queued", await self.tap(msg, k))
        await self.tap(msg, k)
        self.ctx.inject_message.assert_called_once()
