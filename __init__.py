"""Hermes Click: profile-local event queue and Telegram receipts."""
import argparse
import asyncio
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
from html import escape
import json
import logging
import os
from pathlib import Path
import re
import secrets
import sqlite3
import stat
import sys
import threading
import time
import unicodedata

LABELS = {"read": "Mark read", "later": "Remind in 5 min", "dismiss": "Dismiss"}
WEEK = 7 * 86400
LOG = logging.getLogger(__name__)


def check(path, mode, directory=False):
    info = path.lstat()
    kind = stat.S_IFDIR if directory else stat.S_IFREG
    if (info.st_uid != os.getuid() or info.st_mode != (kind | mode)
            or (not directory and info.st_nlink != 1)):
        raise PermissionError("Unsafe owner, mode or link")


@contextmanager
def store(home, create=False):
    if home != home.resolve():
        raise PermissionError("Use the absolute, physical profile directory")
    if create:
        home.mkdir(mode=0o700, exist_ok=True)
    parent = home.lstat()
    if (not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid()
            or parent.st_mode & 0o022):
        raise PermissionError("Unsafe plugin-data directory")
    folder = home / "hermes-click"
    path = folder / "events.db"
    if create:
        folder.mkdir(mode=0o700)
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600))
    check(folder, 0o700, True)
    check(path, 0o600)
    for entry in folder.iterdir():
        if entry.name not in (path.name, path.name + "-journal"):
            raise PermissionError("Unexpected state file")
        try:
            check(entry, 0o600)
        except FileNotFoundError:
            if entry == path:
                raise
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=0.3)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    finally:
        db.close()


JOB = re.compile(r"[A-Za-z0-9_-]{1,48}")


def setup(home, bot, user, jobs=()):
    if not all(JOB.fullmatch(job) for job in jobs):
        raise ValueError("Invalid job ID")
    if any(type(i) is not int or not 0 < i < 2**52 for i in (bot, user)) or bot == user:
        raise ValueError("Expected distinct numeric bot and user IDs")
    with store(home, True) as db:
        db.execute("CREATE TABLE jobs(id TEXT PRIMARY KEY)")
        db.executemany("INSERT INTO jobs VALUES(?)", [(j,) for j in set(jobs)])
        db.execute("CREATE TABLE route(bot INTEGER, user INTEGER, heartbeat REAL)")
        db.execute("INSERT INTO route VALUES(?,?,0)", (bot, user))
        db.execute("""CREATE TABLE alerts(event TEXT, round INTEGER, summary TEXT,
            due REAL, phase TEXT, message INTEGER UNIQUE, expires REAL, action TEXT,
            receipt TEXT, edited INTEGER DEFAULT 0, PRIMARY KEY(event,round))""")
        db.execute("CREATE TABLE buttons(hash TEXT PRIMARY KEY, message INTEGER, action TEXT)")


def enqueue(home, event, summary):
    if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,95}", event)
            or not isinstance(summary, str) or not summary.strip() or len(summary) > 500
            or any(unicodedata.category(c).startswith("C") or c in "\u2028\u2029" for c in summary)):
        raise ValueError("Invalid event or summary")
    with store(home) as db:
        old = db.execute("SELECT summary FROM alerts WHERE event=? AND round=0", (event,)).fetchone()
        if old:
            if old[0] != summary:
                raise ValueError("Event ID already used for different content")
            return "duplicate"
        db.execute("INSERT INTO alerts(event,round,summary,due,phase) VALUES(?,0,?,?,'queued')",
                   (event, summary, time.time()))
    return "queued"


def digest(data):
    return hashlib.sha256(data.encode()).hexdigest()


def body(row):
    title = "Reminder" if row["round"] else "Alert"
    return (f"<b>{title}</b> · <code>{row['event']}</code>\n{escape(row['summary'])}"
            "\n\nLocal choice only. No approval.")


def valid_message(m, bot, user):
    return (m and m.chat.type == "private" and m.chat_id == user and m.message_id > 0
            and m.message_thread_id is None and m.from_user and m.from_user.is_bot
            and m.from_user.id == bot)


def consume(home, bot, query, now):
    if (query.inline_message_id or query.from_user.is_bot or not isinstance(query.data, str)
            or not re.fullmatch(r"hc1:[0-9a-f]{32}", query.data)):
        return "Rejected"
    with store(home) as db:
        expected, user, _ = db.execute("SELECT * FROM route").fetchone()
        if (expected != bot or user != query.from_user.id
                or not valid_message(query.message, bot, user)):
            return "Rejected"
        mid = query.message.message_id
        row = db.execute("""SELECT a.*, b.action AS choice FROM alerts a JOIN buttons b USING(message)
            WHERE message=? AND hash=? AND phase IN ('attaching','sent') AND expires>?""",
                         (mid, digest(query.data), now)).fetchone()
        if not row:
            return "Invalid, expired or already used"
        choice = row["choice"]
        if choice == "later" and row["round"] == 0:
            due = now + 300
            db.execute("INSERT INTO alerts(event,round,summary,due,phase) VALUES(?,1,?,?,'queued')",
                       (row["event"], row["summary"], due))
            stamp = datetime.fromtimestamp(due, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            receipt = "Reminder scheduled for " + stamp
        elif choice in ("read", "dismiss"):
            receipt = "Marked read" if choice == "read" else "Dismissed"
        else:
            return "Rejected"
        db.execute("DELETE FROM buttons WHERE message=?", (mid,))
        db.execute("UPDATE alerts SET phase='done', action=?, receipt=? WHERE message=?",
                   (choice, receipt, mid))
    return receipt


async def tick(home, bot, now):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    with store(home) as db:
        expected, user, _ = db.execute("SELECT * FROM route").fetchone()
        if bot.id != expected:
            return
        db.execute("UPDATE route SET heartbeat=?", (now,))
        db.execute("UPDATE alerts SET phase='expired' WHERE phase IN ('attaching','sent') AND expires<=?", (now,))
        db.execute("DELETE FROM buttons WHERE message IN (SELECT message FROM alerts WHERE phase='expired')")
        row = db.execute("SELECT * FROM alerts WHERE phase='queued' AND due<=? ORDER BY due LIMIT 1",
                         (now,)).fetchone()
        if row:
            # Commit before I/O: an interrupted send must not be retried blindly.
            db.execute("UPDATE alerts SET phase='uncertain' WHERE event=? AND round=?",
                       (row["event"], row["round"]))
    if row:
        actions = ["read"] if row["round"] else list(LABELS)
        keys = {action: "hc1:" + secrets.token_hex(16) for action in actions}
        kb = InlineKeyboardMarkup([[InlineKeyboardButton(LABELS[a], callback_data=keys[a])
                                    for a in actions]])
        m = await bot.send_message(chat_id=user, text=body(row), parse_mode="HTML",
                                   reply_markup=None, disable_web_page_preview=True)
        if not valid_message(m, expected, user) or m.reply_markup is not None:
            raise ValueError("Unverified delivery")
        with store(home) as db:
            db.execute("UPDATE alerts SET phase='attaching', message=?, expires=? WHERE event=? AND round=?",
                       (m.message_id, now + WEEK, row["event"], row["round"]))
            db.executemany("INSERT INTO buttons VALUES(?,?,?)",
                           [(digest(k), m.message_id, a) for a, k in keys.items()])
        # A callback can arrive before Telegram returns the edit response.
        # On timeout retain the binding, but never repeat the message.
        edited = await bot.edit_message_reply_markup(chat_id=user, message_id=m.message_id,
                                                     reply_markup=kb)
        if (not valid_message(edited, expected, user) or edited.message_id != m.message_id
                or edited.reply_markup != kb):
            raise ValueError("Unverified keyboard")
        with store(home) as db:
            db.execute("UPDATE alerts SET phase='sent' WHERE message=? AND phase='attaching'",
                       (m.message_id,))
    with store(home) as db:
        item = db.execute("SELECT * FROM alerts WHERE phase='done' AND edited=0 LIMIT 1").fetchone()
        if item:
            db.execute("UPDATE alerts SET edited=-1 WHERE message=?", (item["message"],))
    if item:
        await bot.edit_message_text(chat_id=user, message_id=item["message"], parse_mode="HTML",
                                    text=body(item) + "\n\n" + item["receipt"], reply_markup=None,
                                    disable_web_page_preview=True)
        with store(home) as db:
            db.execute("UPDATE alerts SET edited=1 WHERE message=?", (item["message"],))


def register(ctx):
    home = Path(ctx.state.data_dir).parent
    stopped = threading.Event()
    current = None
    replies = None
    if hasattr(ctx, 'register_tool'):
        from .choices import Replies
        replies = Replies(ctx, lambda: current)

    def detach():
        nonlocal current
        if current is not None:
            task, app, handler, _ = current
            current = None
            loop = task.get_loop()
            if not loop.is_closed():
                def retire():
                    task.cancel()
                    if handler in app.handlers.get(0, []):
                        app.remove_handler(handler)
                loop.call_soon_threadsafe(retire)

    def unload():
        stopped.set()
        detach()

    ctx.on_unload(unload)

    def attach(app, adapter):
        nonlocal current
        from telegram.ext import CallbackQueryHandler
        detach()
        if stopped.is_set():
            return

        def active():
            return not stopped.is_set() and current is not None and current[2] is handler

        async def clicked(update, context):
            q = update.callback_query
            answer = "Rejected"
            try:
                if active() and app.running and context.bot is app.bot:
                    if replies and isinstance(q.data, str) and q.data.startswith('hc2:'):
                        answer = await replies.clicked(q, app.bot)
                    else:
                        answer = consume(home, app.bot.id, q, time.time())
            except Exception:
                answer = "Choice not confirmed"
            try:
                await q.answer(answer)
            except Exception:
                LOG.warning("Click callback answer unavailable")

        handler = CallbackQueryHandler(clicked, pattern=r"^hc[12]:" if replies else r"^hc1:")
        app.add_handler(handler)

        async def worker():
            while active() and handler in app.handlers.get(0, []):
                try:
                    if app.running and (home / "hermes-click").exists():
                        await tick(home, app.bot, time.time())
                except Exception:
                    LOG.warning("Click worker paused; inspect local queue status")
                    await asyncio.sleep(30)
                await asyncio.sleep(4)

        task = asyncio.get_running_loop().create_task(worker())
        current = (task, app, handler, adapter)

    async def deliver(config, chat_id, text, thread_id=None, media_files=None, **kwargs):
        run = ctx.current_cron_execution()
        if (not run or not run.execution_id or not JOB.fullmatch(run.job_id)
                or str(chat_id) != run.job_id or thread_id is not None or media_files
                or not isinstance(text, str) or "\u2028" in text or "\u2029" in text):
            return {"error": "Expected configured text-only cron delivery"}
        try:
            with store(home) as db:
                if not db.execute("SELECT 1 FROM jobs WHERE id=?", (run.job_id,)).fetchone():
                    return {"error": "Job not configured"}
                heartbeat = db.execute("SELECT heartbeat FROM route").fetchone()[0]
                if not 0 <= time.time() - heartbeat <= 20:
                    return {"error": "No recent Telegram worker heartbeat"}
            event = f"cron:{run.job_id}:{digest(run.execution_id)[:32]}"
            result = enqueue(home, event, " ".join(text.split()))
            return {"success": True, "chat_id": chat_id, "queue": result}
        except (OSError, ValueError, sqlite3.Error):
            return {"error": "Event not accepted; check summary length and local state"}

    ctx.register_platform("hermesclick", "Hermes Click", lambda cfg: None, lambda: True,
                          is_connected=lambda cfg: False, max_message_length=0,
                          standalone_sender_fn=deliver)
    ctx.register_telegram_handler(attach)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init")
    init.add_argument("--bot", type=int, required=True)
    init.add_argument("--user", type=int, required=True)
    init.add_argument("--job", action="append", default=[])
    commands.add_parser("emit")
    commands.add_parser("status")
    args = parser.parse_args()
    try:
        check(args.home, 0o700, True)
        args.home = args.home / "plugin-data"
        if args.command == "init":
            setup(args.home, args.bot, args.user, args.job)
            print("Ready for local events")
        elif args.command == "emit":
            data = json.loads(sys.stdin.buffer.read(8193).decode("utf-8"))
            if set(data) != {"event", "summary"}:
                raise ValueError
            print(enqueue(args.home, data["event"], data["summary"]))
        else:
            with store(args.home) as db:
                print(json.dumps({"heartbeat": db.execute("SELECT heartbeat FROM route").fetchone()[0]}))
                for row in db.execute("SELECT event,round,due,phase,message,expires,action,edited FROM alerts ORDER BY due"):
                    print(json.dumps(dict(row)))
    except (OSError, sqlite3.Error, ValueError, TypeError, RecursionError):
        parser.exit(1, "Check profile permissions, setup, event format and ID conflicts.\n")


if __name__ == "__main__":
    main()