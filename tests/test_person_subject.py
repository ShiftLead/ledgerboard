"""The commit subject of a person's write (v4.0, SPEC *The commit subject of a person's write*): what
``person_subject()`` writes and refuses, and what ``person_subject_parts()`` reads back."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ledgerboard as L  # noqa: E402
from ledgerboard import Refused  # noqa: E402

NOTE = "2026-01-14-0123abcd"
OTHER = "2025-12-01-4567cdef"
# each action's args, as SPEC's table gives them
ARGS = {a: ["TD-001"] for a in ("answer", "ask", "step", "new", "left-answer", "done", "design", "archive")}
ARGS.update({"number": [f"TD-002={NOTE}", f"TD-003={OTHER}"], "check-build": ["TD-001", "TD-002"],
             "notes": [NOTE, OTHER]})


class PersonSubject(unittest.TestCase):
    def test_every_action_is_written_and_read_back(self):
        self.assertEqual(set(ARGS), set(L.PERSON_ACTIONS))
        for action, args in ARGS.items():
            with self.subTest(action=action):
                line = L.person_subject("shiftlead", action, args, "desk")
                self.assertEqual(line, f"shiftlead: person {action} {' '.join(args)} (session desk)")
                self.assertEqual(L.person_subject_parts(line),
                                 {"tool": "shiftlead", "action": action, "args": args, "session": "desk"})

    def test_no_session_is_na_and_one_arg_may_be_a_string(self):
        self.assertEqual(L.person_subject("shiftlead", "answer", "TD-001"),
                         "shiftlead: person answer TD-001 (session n/a)")

    def test_one_file_or_note_is_enough(self):
        for action in ("number", "notes"):
            with self.subTest(action=action):
                self.assertIsNotNone(L.person_subject("shiftlead", action, ARGS[action][:1]))

    def test_an_unknown_action(self):
        with self.assertRaisesRegex(Refused, "a person's write is one of"):
            L.person_subject("shiftlead", "tidy", ["TD-001"])
        self.assertIsNone(L.person_subject_parts("shiftlead: person tidy TD-001 (session n/a)"))

    # args that are another action's, too few or too many
    WRONG = [
        ("answer", []), ("answer", ["TD-001", "TD-002"]), ("answer", [NOTE]), ("answer", [f"TD-002={NOTE}"]),
        ("answer", ["TD-001x"]), ("check-build", ["TD-001"]), ("check-build", ["TD-001", "TD-002", "TD-003"]),
        ("check-build", ["TD-001", NOTE]), ("number", []), ("number", ["TD-001"]), ("number", [NOTE]),
        ("number", [f"TD-002={NOTE}", "TD-001"]), ("notes", []), ("notes", ["TD-001"]), ("notes", [NOTE, "TD-001"]),
    ]

    def test_args_that_are_not_the_actions_are_not_written(self):
        for action, args in [*self.WRONG, ("answer", [1])]:
            with self.subTest(action=action, args=args):
                with self.assertRaisesRegex(Refused, "subject does not name"):
                    L.person_subject("shiftlead", action, args)

    def test_args_that_are_not_the_actions_are_not_read(self):
        for action, args in self.WRONG:
            if args:  # a subject with no args is no line at all
                with self.subTest(action=action, args=args):
                    self.assertIsNone(
                        L.person_subject_parts(f"shiftlead: person {action} {' '.join(args)} (session n/a)"))

    def test_a_tool_or_session_that_is_no_token(self):
        for bad in ("", "a b", "desk)", "a\nb", 1):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(Refused, "the tool"):
                    L.person_subject(bad, "answer", "TD-001")  # pyright: ignore[reportArgumentType] 1 is refused
                with self.assertRaisesRegex(Refused, "the session"):
                    L.person_subject("shiftlead", "answer", "TD-001", bad)  # pyright: ignore[reportArgumentType] 1 is refused

    def test_a_line_that_is_more_than_the_subject_is_not_read(self):
        line = L.person_subject("shiftlead", "answer", "TD-001")
        for other in (line + " (#12)", " " + line, line + "\n", None):
            with self.subTest(other=other):
                self.assertIsNone(L.person_subject_parts(other))


if __name__ == "__main__":
    unittest.main()
