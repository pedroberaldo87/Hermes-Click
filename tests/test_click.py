import asyncio
import threading
import importlib.util
from pathlib import Path
from types import SimpleNamespace as Obj
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import AsyncMock

spec = importlib.util.spec_from_file_location("alerts", Path(__file__).resolve().parents[1] / "__init__.py")
click = importlib.util.module_from_spec(spec)
spec.loader.exec_module(click)


class Bot:
    id = 51

    def __init__(self):
        self.sent = []
        self.edit_message_text = AsyncMock()

    async def send_message(self, **args):
        message = Obj(**args, message_id=len(self.sent) + 1, chat=Obj(type="private"),
                      message_thread_id=None, from_user=Obj(is_bot=True, id=self.id))
        self.sent.append(message)
        return message

    async def edit_message_reply_markup(self, *, chat_id, message_id, reply_markup):
        message = self.sent[message_id - 1]
        assert message.chat_id == chat_id
        message.reply_markup = reply_markup
        return message


def callback(message, index):
    return Obj(message=message, from_user=Obj(id=42, is_bot=False), inline_message_id=None,
               data=message.reply_markup.inline_keyboard[0][index].callback_data)


class Alerts(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "plugin-data"
        click.setup(self.home, 51, 42, ["daily"])
        self.bot = Bot()
        self.path = self.home / "hermes-click/events.db"
        click.enqueue(self.home, "a", "<sample>")
        self.now = time.time() + 1

    async def tick(self, delay=0):
        await click.tick(self.home, self.bot, self.now + delay)

    def tap(self, query, delay=0):
        return click.consume(self.home, 51, query, self.now + delay)

    async def test_snooze_and_receipt(self):
        await self.tick()
        m = self.bot.sent[0]
        self.assertIn("&lt;sample&gt;", m.text)
        q = callback(m, 1)
        self.assertNotIn(q.data.encode(), self.path.read_bytes())
        self.assertIn("scheduled", self.tap(q))
        self.assertIn("Invalid", self.tap(callback(m, 0)))
        await self.tick(299)
        self.bot.edit_message_text.assert_awaited_once()
        self.assertEqual(len(self.bot.sent), 1)
        await self.tick(300)
        reminder = self.bot.sent[1]
        self.assertEqual(len(reminder.reply_markup.inline_keyboard[0]), 1)
        self.assertEqual(self.tap(callback(reminder, 0), 301), "Marked read")

    async def test_wrong_context(self):
        await self.tick()
        m = self.bot.sent[0]
        q = callback(m, 0)
        for obj, attr, bad in [(q, "inline_message_id", "inline"), (q.from_user, "id", 43),
                               (q.from_user, "is_bot", True), (m, "message_thread_id", 1),
                               (m, "chat_id", 43), (m.chat, "type", "group"), (m.from_user, "id", 52),
                               (m, "message_id", 2), (q, "data", "hc1:publish")]:
            old = getattr(obj, attr)
            setattr(obj, attr, bad)
            self.assertIn(self.tap(q), ("Rejected", "Invalid, expired or already used"))
            setattr(obj, attr, old)
        self.assertIn("expired", self.tap(q, click.WEEK))
        self.assertEqual(self.tap(q), "Marked read")

    async def test_event_binding_and_replay(self):
        click.enqueue(self.home, "b", "Another")
        await asyncio.gather(self.tick(), self.tick())
        first, second = self.bot.sent
        q = callback(first, 2)
        q.message = second
        self.assertIn("Invalid", self.tap(q))
        q.message = first
        self.assertEqual(self.tap(q), "Dismissed")
        self.assertIn("Invalid", self.tap(q))
        self.assertEqual(self.tap(callback(second, 0)), "Marked read")

    async def test_overlap_and_immediate_tap(self):
        started, resume = asyncio.Event(), asyncio.Event()
        visible, finish = asyncio.Event(), asyncio.Event()
        send = self.bot.send_message
        edit = self.bot.edit_message_reply_markup

        async def delayed_send(**args):
            message = await send(**args)
            started.set()
            await resume.wait()
            return message

        async def delayed_edit(**args):
            message = await edit(**args)
            visible.set()
            await finish.wait()
            return message

        self.bot.send_message = delayed_send
        self.bot.edit_message_reply_markup = delayed_edit
        pending = asyncio.create_task(self.tick())
        await asyncio.wait_for(started.wait(), 2)
        self.assertIsNone(self.bot.sent[0].reply_markup)
        await asyncio.wait_for(self.tick(), 2)
        self.assertEqual(len(self.bot.sent), 1)
        resume.set()
        await asyncio.wait_for(visible.wait(), 2)
        q = callback(self.bot.sent[0], 1)
        q.message = Obj(**{**vars(q.message), "message_id": 99})
        self.assertIn("Invalid", self.tap(q))
        self.assertIn("scheduled", self.tap(callback(self.bot.sent[0], 1)))
        finish.set()
        await pending
        with click.store(self.home) as db:
            self.assertEqual(db.execute("SELECT phase FROM alerts WHERE round=0").fetchone()[0], "done")
        self.bot.edit_message_text.assert_awaited_once()

    async def test_lost_edit_response_and_restart(self):
        edit = self.bot.edit_message_reply_markup

        async def timeout(**args):
            await edit(**args)
            raise TimeoutError

        self.bot.edit_message_reply_markup = timeout
        with self.assertRaises(TimeoutError):
            await self.tick()
        fresh = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fresh)
        await fresh.tick(self.home, self.bot, self.now + 1)
        self.assertEqual(len(self.bot.sent), 1)
        q = callback(self.bot.sent[0], 1)
        self.assertIn("scheduled", fresh.consume(self.home, 51, q, self.now + 2))
        self.assertIn("Invalid", self.tap(q))
        self.bot.edit_message_reply_markup = edit
        await click.tick(self.home, self.bot, self.now + 302)
        self.assertEqual(len(self.bot.sent), 2)

    async def test_concurrent_choices(self):
        await self.tick()
        barrier = threading.Barrier(2, timeout=3)

        def race(index):
            q = callback(self.bot.sent[0], index)
            barrier.wait()
            return self.tap(q)

        results = await asyncio.gather(*(asyncio.to_thread(race, i) for i in (0, 1)))
        self.assertEqual(results.count("Invalid, expired or already used"), 1)
        with click.store(self.home) as db:
            count = db.execute("SELECT count(*) FROM alerts WHERE round=1").fetchone()[0]
            self.assertEqual(count, int("Marked read" not in results))

    async def test_reconnect_cancels_inflight_worker(self):
        hooks = Obj()
        ctx = Obj(state=Obj(data_dir=self.home / "namespace"),
                  on_unload=lambda fn: setattr(hooks, "stop", fn),
                  register_platform=lambda *a, **kw: None,
                  register_telegram_handler=lambda fn: setattr(hooks, "attach", fn))
        click.register(ctx)
        started, cancelled = asyncio.Event(), asyncio.Event()

        async def hold(**args):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        def app(bot):
            handlers = []
            return Obj(bot=bot, running=True, handlers={0: handlers},
                       add_handler=handlers.append, remove_handler=handlers.remove)

        self.bot.send_message = hold
        old, new = app(self.bot), app(Bot())
        hooks.attach(old, None)
        await asyncio.wait_for(started.wait(), 2)
        old.running = False
        click.enqueue(self.home, "b", "New event")
        hooks.attach(new, None)
        await asyncio.wait_for(cancelled.wait(), 2)
        self.assertFalse(old.handlers[0])
        self.assertEqual(len(new.bot.sent), 1)
        self.assertIn("New event", new.bot.sent[0].text)
        hooks.stop()
        await asyncio.sleep(0)
        self.assertFalse(new.handlers[0])

    async def test_unknown_delivery(self):
        self.bot.send_message = AsyncMock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            await self.tick()
        await self.tick(40)
        self.bot.send_message.assert_awaited_once()
        with click.store(self.home) as db:
            self.assertEqual(db.execute("SELECT phase FROM alerts").fetchone()[0], "uncertain")

    async def test_edit_failure_preserves_choice(self):
        await self.tick()
        q = callback(self.bot.sent[0], 0)
        self.tap(q)
        self.bot.edit_message_text.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            await self.tick()
        self.assertIn("Invalid", self.tap(q))

    async def test_route_restrictions(self):
        routes = {}
        run = Obj(job_id="daily", execution_id="first")
        ctx = Obj(state=Obj(data_dir=self.home / "sample"),
                  on_unload=lambda fn: None, register_telegram_handler=lambda fn: None,
                  register_platform=lambda *args, **kw: routes.update(kw),
                  current_cron_execution=lambda: run)
        click.register(ctx)
        send = routes["standalone_sender_fn"]
        self.assertIn("error", await send(None, "daily", "text"))
        await click.tick(self.home, self.bot, time.time())
        for dest, kwargs in [("unknown", {}), ("daily", {"thread_id": 1}),
                             ("daily", {"media_files": ["attachment"]})]:
            self.assertIn("error", await send(None, dest, "text", **kwargs))
        for sep in ("\u2028", "\u2029"):
            self.assertIn("error", await send(None, "daily", "a" + sep + "b"))
            with self.assertRaises(ValueError):
                click.enqueue(self.home, "valid:id", "a" + sep + "b")
        self.assertEqual((await send(None, "daily", "text"))["queue"], "queued")
        self.assertEqual((await send(None, "daily", "text"))["queue"], "duplicate")
        self.assertIn("error", await send(None, "daily", "different"))
        run.job_id = "unknown"
        self.assertIn("error", await send(None, "unknown", "text"))
        run = None
        self.assertIn("error", await send(None, "daily", "text"))

    def test_private_state(self):
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.path.chmod(0o644)
        with self.assertRaises(PermissionError):
            click.enqueue(self.home, "b", "Private")
        self.path.chmod(0o600)
        target = self.home / "outside"
        self.path.rename(target)
        self.path.symlink_to(target)
        with self.assertRaises(PermissionError):
            click.enqueue(self.home, "b", "Private")

    def test_idempotence_and_bounds(self):
        self.assertEqual(click.enqueue(self.home, "a", "<sample>"), "duplicate")
        for event, text in [("a", "changed"), ("../file", "hi"), ("b", "x" * 501), ("b", "\x00")]:
            with self.assertRaises(ValueError):
                click.enqueue(self.home, event, text)
