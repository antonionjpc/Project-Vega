"""Stub-based tests for revit.events.execute_in_revit_context."""

import pathlib
import sys
import types
import unittest
from unittest.mock import Mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / "pyrevitlib" / "pyrevit" / "revit" / "events.py"


class FakeRequest:
    Denied = "Denied"
    TimedOut = "TimedOut"
    Accepted = "Accepted"


class FakeExternalEvent:
    response = FakeRequest.Accepted
    handler = None

    @classmethod
    def Create(cls, handler):
        event = cls()
        event.handler = handler
        return event

    def Raise(self):
        return type(self).response


class NotSupported(Exception):
    pass


def load_events(ironpy):
    ui = types.SimpleNamespace(
        IExternalEventHandler=object,
        ExternalEvent=FakeExternalEvent,
        ExternalEventRequest=FakeRequest,
    )
    pyrevit = types.ModuleType("pyrevit")
    pyrevit.HOST_APP = Mock()
    pyrevit.EXEC_PARAMS = types.SimpleNamespace(exec_id="x")
    pyrevit.DB = Mock()
    pyrevit.UI = ui
    pyrevit.framework = Mock()
    pyrevit.compat = types.ModuleType("compat")
    pyrevit.compat.IRONPY = ironpy
    pyrevit.PyRevitCPythonNotSupported = NotSupported
    logger = types.ModuleType("pyrevit.coreutils.logger")
    logger.get_logger = lambda name: Mock()
    modules = {
        "pyrevit": pyrevit,
        "pyrevit.coreutils": types.ModuleType("pyrevit.coreutils"),
        "pyrevit.coreutils.logger": logger,
    }
    saved = {k: sys.modules.get(k) for k in modules}
    sys.modules.update(modules)
    try:
        namespace = {"__name__": "events_under_test"}
        exec(compile(SOURCE.read_text(encoding="utf-8"), str(SOURCE), "exec"), namespace)
    finally:
        for key, value in saved.items():
            if value is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = value
    return namespace


class ExecuteInRevitContextTests(unittest.TestCase):
    def setUp(self):
        FakeExternalEvent.response = FakeRequest.Accepted

    def test_non_ironpython_raises(self):
        ns = load_events(ironpy=False)
        with self.assertRaises(NotSupported):
            ns["execute_in_revit_context"](lambda: None)

    def test_scheduled_call_runs_with_args(self):
        ns = load_events(ironpy=True)
        calls = []
        ns["execute_in_revit_context"](lambda a, b=0: calls.append((a, b)), 1, b=2)
        self.assertEqual(calls, [])
        ns["_HANDLER"].Execute(None)
        self.assertEqual(calls, [(1, 2)])

    def test_denied_request_discards_callback(self):
        ns = load_events(ironpy=True)
        FakeExternalEvent.response = FakeRequest.Denied
        calls = []
        ns["execute_in_revit_context"](lambda: calls.append(1))
        ns["_HANDLER"].Execute(None)
        self.assertEqual(calls, [])

    def test_callback_error_does_not_stop_queue(self):
        ns = load_events(ironpy=True)
        calls = []

        def boom():
            raise ValueError("x")

        ns["execute_in_revit_context"](boom)
        ns["execute_in_revit_context"](lambda: calls.append(1))
        ns["_HANDLER"].Execute(None)
        self.assertEqual(calls, [1])


if __name__ == "__main__":
    unittest.main()
