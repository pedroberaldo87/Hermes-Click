"""The session identity comes from the public seam and stays fail-closed (real host ContextVars)."""

import ast
import importlib.util
import os
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

from gateway.session_context import clear_session_vars, reset_session_vars, set_session_vars

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("click_seam_under_test", ROOT / "__init__.py")
click = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = click
spec.loader.exec_module(click)
choices = importlib.import_module(spec.name + ".choices")

DM = dict(
    platform="telegram", chat_type="dm", chat_id="43", user_id="43", actor_id="43",
    session_key="agent:sample:telegram:dm:43", session_id="dialog", message_id="404", profile="sample",
)
AMBIENT = {"HERMES_SESSION_" + k.upper(): v for k, v in DM.items() if k != "session_key"}
AMBIENT["HERMES_SESSION_KEY"] = DM["session_key"]


def ctx():
    return NS(
        profile_name="sample",
        in_delegated_child=lambda: False,
        fork_origin=lambda: "",
        current_cron_execution=lambda: None,
        session_surface=lambda: "telegram",
    )


class SessionSeam(unittest.TestCase):
    def setUp(self):
        clean = patch.dict(os.environ)
        clean.start()
        self.addCleanup(clean.stop)
        for name in [n for n in os.environ if n.startswith(("HERMES_SESSION_", "HERMES_CRON_AUTO_DELIVER_"))]:
            del os.environ[name]
        reset_session_vars()
        self.addCleanup(reset_session_vars)
        allowed = patch.object(choices, "permitted", return_value=True)
        allowed.start()
        self.addCleanup(allowed.stop)

    def test_only_the_public_session_name_is_imported(self):
        tree = ast.parse((ROOT / "choices.py").read_text())
        names = {
            (node.module, alias.name)
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("gateway")
            for alias in node.names
        }
        self.assertEqual(names, {("gateway.session_context", "get_session_env")})

    def test_bound_private_chat_is_accepted(self):
        set_session_vars(**DM)
        user, key, request, session = choices.route(ctx())
        self.assertEqual((user, key), (43, DM["session_key"]))
        self.assertTrue(request and session)

    def test_unbound_context_ignores_ambient_environment(self):
        with patch.dict(os.environ, AMBIENT):
            with self.assertRaises(ValueError):
                choices.route(ctx())
            for name in AMBIENT:
                if name != "HERMES_SESSION_ID":
                    self.assertEqual(choices.env(name), "", name)

    def test_cleared_context_ignores_ambient_environment(self):
        clear_session_vars(set_session_vars(**DM))
        with patch.dict(os.environ, AMBIENT):
            with self.assertRaises(ValueError):
                choices.route(ctx())

    def test_bound_context_refuses_a_name_the_process_environment_also_carries(self):
        set_session_vars(**DM)
        with patch.dict(os.environ, {"HERMES_SESSION_CHAT_ID": "99"}):
            self.assertEqual(choices.env("HERMES_SESSION_CHAT_ID"), "")
            with self.assertRaises(ValueError):
                choices.route(ctx())

    def test_ambient_empty_value_cannot_hide_a_refusal(self):
        for field, value in (("thread_id", "21"), ("profile", "other")):
            with self.subTest(field=field):
                set_session_vars(**(DM | {field: value}))
                with patch.dict(os.environ, {"HERMES_SESSION_" + field.upper(): ""}):
                    with self.assertRaises(ValueError):
                        choices.route(ctx())

    def test_session_id_mirror_in_environment_does_not_block_a_bound_chat(self):
        set_session_vars(**DM)
        with patch.dict(os.environ, {"HERMES_SESSION_ID": "dialog"}):
            self.assertEqual(choices.route(ctx())[0], 43)

    def test_unbound_cron_names_ignore_ambient_environment(self):
        ambient = {
            "HERMES_CRON_AUTO_DELIVER_PLATFORM": "telegram",
            "HERMES_CRON_AUTO_DELIVER_CHAT_ID": "43",
        }
        with patch.dict(os.environ, ambient):
            for name in ambient:
                self.assertEqual(choices.env(name), "", name)


if __name__ == "__main__":
    unittest.main()
